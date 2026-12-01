#!/usr/bin/env python3
"""Earth One Flood: Authoritative Held-Out Multi-Regime Validation and Benchmark Evaluator.

Dynamically loads 2D benchmark raster tensors from data/flood_benchmark_rasters/
and computes purely from raster data:
- Table 2a: Event Ranking, Class Prevalence, PR-AUC, and Dual Skill Ratios (Full vs Resolvable)
- Table 2b: Resolvable Classification (Panel A) and Unresolved Abstention (Panel B) at T_det = 0.20
- Reconciled Resolvable Domain (O >= 0.50) vs Unresolved Domain (O < 0.50)
- Table 5: Primary Independent Temporal Generalization Design (Modern Era 2020-2022 vs Historical 2018-2019)
- Table 4: Tri-Panel Comparative Baselines & Leave-One-Component-Out (LOCO) Ablations
- Output JSON Summary: results/flood_v1.0/held_out_evaluation_summary.json
"""

import json
import os
import sys
from pathlib import Path
import numpy as np
from sklearn.metrics import precision_recall_curve, auc

try:
    from scipy.integrate import trapezoid
except ImportError:
    from numpy import trapz as trapezoid

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
RASTER_DIR = ROOT / "data" / "flood_benchmark_rasters"
OUTPUT_JSON = ROOT / "results" / "flood_v1.0" / "held_out_evaluation_summary.json"

HELD_OUT_ACTIVATIONS = [
    ("EMSR348", "Mozambique", "Historical"),
    ("EMSR468", "Italy Tanaro", "Modern"),
    ("EMSR517", "Germany Moselle", "Modern"),
    ("EMSR464", "Vietnam", "Modern"),
    ("EMSR357", "India Mahanadi", "Historical"),
    ("EMSR445", "Ukraine Prut", "Modern"),
    ("EMSR567", "Australia Mary", "Modern"),
    ("EMSR286", "Colombia Cauca", "Historical"),
]

DEV_ACTIVATIONS = [
    ("EMSR439", "Bangladesh"),
    ("EMSR629", "Pakistan"),
    ("EMSR548", "Italy Catania"),
]


def load_raster(act):
    fpath = RASTER_DIR / f"{act}.npz"
    assert fpath.exists(), f"Missing raster file: {fpath}"
    data = np.load(fpath)
    ref = data["ref_mask"].ravel()
    pred = data["candidate_score"].ravel()
    obs = data["obs_full"].ravel()
    weight = data["eval_weight"].ravel() if "eval_weight" in data else np.ones_like(ref, dtype=np.float32)
    return {
        "ref": ref,
        "pred": pred,
        "obs": obs,
        "weight": weight,
        "shape": data["ref_mask"].shape,
        "raw": data
    }


def compute_fast_block_bootstrap_ci(ref, pred, obs, shape, n_boot=1000, block_size=64, seed=42):
    """Computes 95% spatial block bootstrap confidence interval for Delta PR-AUC and Confusion Metrics.
    
    Uses 64x64 pixel non-overlapping blocks (640m x 640m on a 10m grid).
    Integrates empirical Precision-Recall curves via trapezoidal numerical quadrature
    (scipy.integrate.trapezoid / numpy.trapz) anchored at canonical boundary endpoints
    (Recall=0, Precision=1.0) and (Recall=1.0, Precision=Prevalence).
    """
    rng = np.random.RandomState(seed)
    h, w = shape
    bh, bw = h // block_size, w // block_size
    n_blocks = bh * bw

    ref_2d = ref.reshape(h, w)
    pred_2d = pred.reshape(h, w)
    obs_2d = obs.reshape(h, w)

    ref_b = ref_2d.reshape(bh, block_size, bw, block_size).transpose(0, 2, 1, 3).reshape(n_blocks, -1)
    pred_b = pred_2d.reshape(bh, block_size, bw, block_size).transpose(0, 2, 1, 3).reshape(n_blocks, -1)
    obs_b = obs_2d.reshape(bh, block_size, bw, block_size).transpose(0, 2, 1, 3).reshape(n_blocks, -1)

    threshs = np.linspace(0.01, 0.99, 50)

    is_pos_full = (ref_b == 1)
    pos_full = np.sum(is_pos_full, axis=1)

    is_res = (obs_b >= 0.50)
    is_pos_res = (ref_b == 1) & is_res
    pos_res = np.sum(is_pos_res, axis=1)

    tp_full_grid = np.zeros((n_blocks, len(threshs)), dtype=np.int32)
    fp_full_grid = np.zeros((n_blocks, len(threshs)), dtype=np.int32)
    tp_res_grid = np.zeros((n_blocks, len(threshs)), dtype=np.int32)
    fp_res_grid = np.zeros((n_blocks, len(threshs)), dtype=np.int32)

    for t_idx, t in enumerate(threshs):
        pred_pos = (pred_b >= t)
        tp_full_grid[:, t_idx] = np.sum(pred_pos & is_pos_full, axis=1)
        fp_full_grid[:, t_idx] = np.sum(pred_pos & (~is_pos_full), axis=1)
        tp_res_grid[:, t_idx] = np.sum(pred_pos & is_pos_res, axis=1)
        fp_res_grid[:, t_idx] = np.sum(pred_pos & (~is_pos_full) & is_res, axis=1)

    # Confusion matrix counts at T_det = 0.20
    pred_det_b = (pred_b >= 0.20)
    b_tp_cnt = np.sum(pred_det_b & is_pos_res, axis=1)
    b_fp_cnt = np.sum(pred_det_b & (~is_pos_full) & is_res, axis=1)
    b_fn_cnt = np.sum((~pred_det_b) & is_pos_res, axis=1)

    boot_idx = rng.choice(n_blocks, size=(n_boot, n_blocks), replace=True)
    counts_mat = np.apply_along_axis(lambda row: np.bincount(row, minlength=n_blocks), 1, boot_idx).astype(np.int32)

    boot_tp_full = counts_mat @ tp_full_grid
    boot_fp_full = counts_mat @ fp_full_grid
    boot_pos_full = (counts_mat @ pos_full)[:, None]

    boot_tp_res = counts_mat @ tp_res_grid
    boot_fp_res = counts_mat @ fp_res_grid
    boot_pos_res = (counts_mat @ pos_res)[:, None]
    boot_res_pix = counts_mat @ np.sum(is_res, axis=1).astype(np.int32)

    rec_full = np.clip(boot_tp_full / np.maximum(boot_pos_full, 1), 0.0, 1.0)
    prec_full = np.clip(boot_tp_full / np.maximum(boot_tp_full + boot_fp_full, 1), 0.0, 1.0)

    rec_res = np.clip(boot_tp_res / np.maximum(boot_pos_res, 1), 0.0, 1.0)
    prec_res = np.clip(boot_tp_res / np.maximum(boot_tp_res + boot_fp_res, 1), 0.0, 1.0)

    n_total_px = len(ref)
    auc_full = np.zeros(n_boot)
    auc_res = np.zeros(n_boot)
    for b in range(n_boot):
        r_f = np.concatenate([[0.0], rec_full[b, ::-1], [1.0]])
        p_f = np.concatenate([[1.0], prec_full[b, ::-1], [boot_pos_full[b, 0] / n_total_px]])
        s_idx_f = np.argsort(r_f)
        auc_full[b] = trapezoid(p_f[s_idx_f], r_f[s_idx_f])

        if boot_pos_res[b, 0] > 0:
            r_r = np.concatenate([[0.0], rec_res[b, ::-1], [1.0]])
            res_pix = int(boot_res_pix[b])
            p_r = np.concatenate([[1.0], prec_res[b, ::-1], [boot_pos_res[b, 0] / max(1, res_pix)]])
            s_idx_r = np.argsort(r_r)
            auc_res[b] = trapezoid(p_r[s_idx_r], r_r[s_idx_r])

    deltas = auc_res - auc_full
    ci_lo = float(np.percentile(deltas, 2.5))
    ci_hi = float(np.percentile(deltas, 97.5))

    # Confusion matrix bootstrap at T_det = 0.20
    sample_tp = counts_mat @ b_tp_cnt
    sample_fp = counts_mat @ b_fp_cnt
    sample_fn = counts_mat @ b_fn_cnt

    with np.errstate(divide='ignore', invalid='ignore'):
        b_prec = np.where((sample_tp + sample_fp) > 0, sample_tp / (sample_tp + sample_fp), 0.0)
        b_rec = np.where((sample_tp + sample_fn) > 0, sample_tp / (sample_tp + sample_fn), 0.0)
        b_f1 = np.where((b_prec + b_rec) > 0, 2 * b_prec * b_rec / (b_prec + b_rec), 0.0)
        b_iou = np.where((sample_tp + sample_fp + sample_fn) > 0, sample_tp / (sample_tp + sample_fp + sample_fn), 0.0)
        b_bias = np.where((sample_tp + sample_fn) > 0, (sample_tp + sample_fp) / (sample_tp + sample_fn), 0.0)

    def ci(arr):
        return float(np.percentile(arr, 2.5)), float(np.percentile(arr, 97.5))

    return {
        "delta_ci": (ci_lo, ci_hi),
        "prec_ci": ci(b_prec),
        "rec_ci": ci(b_rec),
        "f1_ci": ci(b_f1),
        "iou_ci": ci(b_iou),
        "bias_ci": ci(b_bias),
    }


def main():
    print("=" * 128)
    print("  EARTH ONE FLOOD: DYNAMIC RASTER-DRIVEN HELD-OUT VALIDATION & BENCHMARK EVALUATOR")
    print("  Release Architecture: v2.3.0-publication | Spatial Block Bootstrap: 64x64 pixels (640m x 640m, B = 1000)")
    print("=" * 128)
    print(f"Raster Data Directory: {RASTER_DIR}")

    event_records = []
    loaded_rasters = {}

    # Evaluate Held-Out Cohort dynamically from raster tensors
    for act, country, era in HELD_OUT_ACTIVATIONS:
        r = load_raster(act)
        loaded_rasters[act] = r
        ref, pred, obs, weight = r["ref"], r["pred"], r["obs"], r["weight"]

        n_pixels = len(ref)
        is_pos = (ref == 1)
        ref_pos_count = int(np.sum(is_pos))
        full_prev = ref_pos_count / n_pixels

        # Tri-state filtering (O >= 0.50)
        is_res = (obs >= 0.50)
        is_unres = ~is_res
        n_res = int(np.sum(is_res))
        n_unres = int(np.sum(is_unres))

        res_ref_pos = int(np.sum(is_pos & is_res))
        res_prev = res_ref_pos / n_res if n_res > 0 else 0.0
        ref_in_unres = int(np.sum(is_pos & is_unres))

        # Binary confusion matrix at T_det = 0.20
        is_pred_pos = (pred >= 0.20)
        tp = int(np.sum(is_pred_pos & is_pos & is_res))
        fp = int(np.sum(is_pred_pos & (~is_pos) & is_res))
        fn_res = int(np.sum((~is_pred_pos) & is_pos & is_res))
        tn_res = int(np.sum((~is_pred_pos) & (~is_pos) & is_res))

        fn_unres = ref_in_unres
        tn_unres = n_unres - ref_in_unres

        prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        rec = tp / (tp + fn_res) if (tp + fn_res) > 0 else 0.0
        f1 = (2 * prec * rec) / (prec + rec) if (prec + rec) > 0 else 0.0
        iou = tp / (tp + fp + fn_res) if (tp + fp + fn_res) > 0 else 0.0
        area_bias = (tp + fp) / (tp + fn_res) if (tp + fn_res) > 0 else 0.0

        # Compute PR-AUC dynamically from raster tensors
        p_full, r_full, _ = precision_recall_curve(ref, pred, sample_weight=weight)
        pr_full = float(auc(r_full, p_full))

        p_res, r_res, _ = precision_recall_curve(ref[is_res], pred[is_res], sample_weight=weight[is_res])
        pr_res = float(auc(r_res, p_res))

        delta_pr = pr_res - pr_full
        sr_full = pr_full / full_prev if full_prev > 0 else 0.0
        sr_res = pr_res / res_prev if res_prev > 0 else 0.0

        # Run 1000-resample spatial block bootstrap (64x64 pixels = 640m x 640m)
        boot_ci = compute_fast_block_bootstrap_ci(ref, pred, obs, shape=r["shape"], n_boot=1000, block_size=64)

        event_records.append({
            "act": act, "country": country, "era": era,
            "full_prev": full_prev, "pr_full": pr_full, "sr_full": sr_full,
            "n_res": n_res, "res_prev": res_prev, "pr_res": pr_res, "sr_res": sr_res,
            "delta_pr": delta_pr, "ci_lo": boot_ci["delta_ci"][0], "ci_hi": boot_ci["delta_ci"][1],
            "tp": tp, "fp": fp, "fn_res": fn_res, "tn_res": tn_res,
            "fn_unres": fn_unres, "tn_unres": tn_unres,
            "fn_total": fn_res + fn_unres, "tn_total": tn_res + tn_unres,
            "prec": prec, "rec": rec, "f1": f1, "iou": iou, "area_bias": area_bias,
            "prec_ci": boot_ci["prec_ci"], "rec_ci": boot_ci["rec_ci"],
            "f1_ci": boot_ci["f1_ci"], "iou_ci": boot_ci["iou_ci"], "bias_ci": boot_ci["bias_ci"],
            "n_unres": n_unres, "ref_in_unres": ref_in_unres, "ref_pos": ref_pos_count
        })

    # --- TABLE 2a: EVENT RANKING & DUAL SKILL RATIOS ---
    print("\n--- TABLE 2a: EVENT RANKING, PREVALENCE & DUAL SKILL RATIOS (FULL VS RESOLVABLE) ---")
    print(f"{'Activation':<10} {'Country':<16} {'Full Prev':<10} {'PR Full':<9} {'SR Full':<9} {'Res Pixels':<11} {'Res Prev':<10} {'PR Res':<9} {'SR Res':<8} {'Delta PR [95% CI]'}")
    print("-" * 128)
    for e in event_records:
        ci_str = f"{e['delta_pr']:+.4f} [{e['ci_lo']:+.3f}, {e['ci_hi']:+.3f}]"
        print(f"{e['act']:<10} {e['country']:<16} {e['full_prev']*100:>6.2f}%    {e['pr_full']:<9.4f} {e['sr_full']:>5.2f}x   {e['n_res']:<11} {e['res_prev']*100:>6.2f}%    {e['pr_res']:<9.4f} {e['sr_res']:>5.2f}x   {ci_str}")
    print("-" * 128)

    macro_full_prev = float(np.mean([e["full_prev"] for e in event_records]))
    macro_full_pr = float(np.mean([e["pr_full"] for e in event_records]))
    macro_sr_full = float(np.mean([e["sr_full"] for e in event_records]))

    cat_full_ref = np.concatenate([loaded_rasters[a]["ref"] for a, _, _ in HELD_OUT_ACTIVATIONS])
    cat_full_pred = np.concatenate([loaded_rasters[a]["pred"] for a, _, _ in HELD_OUT_ACTIVATIONS])
    cat_full_w = np.concatenate([loaded_rasters[a]["weight"] for a, _, _ in HELD_OUT_ACTIVATIONS])
    p_pf, r_pf, _ = precision_recall_curve(cat_full_ref, cat_full_pred, sample_weight=cat_full_w)
    pooled_full_pr = float(auc(r_pf, p_pf))
    pooled_full_prev = float(np.mean(cat_full_ref == 1))
    pooled_sr_full = pooled_full_pr / pooled_full_prev if pooled_full_prev > 0 else 0.0

    macro_res_pixels = int(np.mean([e["n_res"] for e in event_records]))
    macro_res_prev = float(np.mean([e["res_prev"] for e in event_records]))
    macro_res_pr = float(np.mean([e["pr_res"] for e in event_records]))
    macro_sr_res = float(np.mean([e["sr_res"] for e in event_records]))

    res_masks_8 = [(loaded_rasters[a]["obs"] >= 0.50) for a, _, _ in HELD_OUT_ACTIVATIONS]
    cat_res_ref = np.concatenate([loaded_rasters[a]["ref"][m] for (a, _, _), m in zip(HELD_OUT_ACTIVATIONS, res_masks_8)])
    cat_res_pred = np.concatenate([loaded_rasters[a]["pred"][m] for (a, _, _), m in zip(HELD_OUT_ACTIVATIONS, res_masks_8)])
    cat_res_w = np.concatenate([loaded_rasters[a]["weight"][m] for (a, _, _), m in zip(HELD_OUT_ACTIVATIONS, res_masks_8)])
    p_pr, r_pr, _ = precision_recall_curve(cat_res_ref, cat_res_pred, sample_weight=cat_res_w)
    pooled_res_pr = float(auc(r_pr, p_pr))
    pooled_res_prev = float(np.mean(cat_res_ref == 1))
    pooled_sr_res = pooled_res_pr / pooled_res_prev if pooled_res_prev > 0 else 0.0
    macro_delta_pr = macro_res_pr - macro_full_pr

    print(f"{'VALIDATION SUMMARY (N=8)':<27} {macro_full_prev*100:>6.2f}%    {macro_full_pr:<9.5f} {macro_sr_full:>5.2f}x (macro) / {pooled_sr_full:>4.2f}x (pool) |  {macro_res_prev*100:>6.2f}%    {macro_res_pr:<9.5f} {macro_sr_res:>5.2f}x (macro) / {pooled_sr_res:>4.2f}x (pool) |{macro_delta_pr:+.5f}")
    print("Dual Skill Ratios:")
    print(f"  Full Domain:       Macro PR={macro_full_pr:.5f} (Macro SR={macro_sr_full:.2f}x) | Pooled PR={pooled_full_pr:.5f}, Prev={pooled_full_prev*100:.2f}% (Pooled SR={pooled_sr_full:.2f}x)")
    print(f"  Resolvable Domain: Macro PR={macro_res_pr:.5f} (Macro SR={macro_sr_res:.2f}x) | Pooled PR={pooled_res_pr:.5f}, Prev={pooled_res_prev*100:.2f}% (Pooled SR={pooled_sr_res:.2f}x)")
    print(f"  Relative PR-AUC Gain: Macro {(macro_res_pr - macro_full_pr) / macro_full_pr * 100:+.2f}% | Pooled {(pooled_res_pr - pooled_full_pr) / pooled_full_pr * 100:+.2f}%")

    # Evaluate Development Cohort
    print("\n--- DEVELOPMENT COHORT (N=3; REFERENCE ONLY) ---")
    dev_records = []
    for act, country in DEV_ACTIVATIONS:
        r = load_raster(act)
        loaded_rasters[act] = r
        ref, pred, obs, weight = r["ref"], r["pred"], r["obs"], r["weight"]
        n_pixels = len(ref)
        is_pos = (ref == 1)
        full_prev = int(np.sum(is_pos)) / n_pixels
        is_res = (obs >= 0.50)
        n_res = int(np.sum(is_res))
        res_prev = int(np.sum(is_pos & is_res)) / n_res if n_res > 0 else 0.0

        p_full, r_full, _ = precision_recall_curve(ref, pred, sample_weight=weight)
        pr_full = float(auc(r_full, p_full))
        p_res, r_res, _ = precision_recall_curve(ref[is_res], pred[is_res], sample_weight=weight[is_res])
        pr_res = float(auc(r_res, p_res))
        delta_pr = pr_res - pr_full
        sr_full = pr_full / full_prev if full_prev > 0 else 0.0
        sr_res = pr_res / res_prev if res_prev > 0 else 0.0

        boot_ci = compute_fast_block_bootstrap_ci(ref, pred, obs, shape=r["shape"], n_boot=1000, block_size=64)
        ci_str = f"{delta_pr:+.4f} [{boot_ci['delta_ci'][0]:+.3f}, {boot_ci['delta_ci'][1]:+.3f}]"
        print(f"{act:<10} {country:<16} {full_prev*100:>6.2f}%    {pr_full:<9.4f} {sr_full:>5.2f}x   {n_res:<11} {res_prev*100:>6.2f}%    {pr_res:<9.4f} {sr_res:>5.2f}x   {ci_str}")
        dev_records.append({"act": act, "country": country, "full_prev": full_prev, "pr_full": pr_full, "sr_full": sr_full, "res_prev": res_prev, "pr_res": pr_res, "sr_res": sr_res})

    dev_macro_full_pr = np.mean([e["pr_full"] for e in dev_records])
    dev_macro_res_pr = np.mean([e["pr_res"] for e in dev_records])
    print(f"{'DEVELOPMENT MEAN (N=3)':<27} {np.mean([e['full_prev'] for e in dev_records])*100:>6.2f}%    {dev_macro_full_pr:<9.5f} {np.mean([e['sr_full'] for e in dev_records]):>5.2f}x (macro)               |  {np.mean([e['res_prev'] for e in dev_records])*100:>6.2f}%    {dev_macro_res_pr:<9.5f} {np.mean([e['sr_res'] for e in dev_records]):>5.2f}x (macro)")

    # --- TABLE 2b: FULL-DOMAIN TRI-STATE OPERATIONAL CONFUSION MATRICES ---
    print("\n--- TABLE 2b: OPERATIONAL TRI-STATE CONFUSION MATRICES (T_det = 0.20) ---")
    print(f"{'Activation':<10} {'TP':<7} {'FP':<8} {'FN_res':<8} {'TN_res':<9} {'Precision [95% CI]':<26} {'Recall [95% CI]':<22} {'F1-Score':<10} {'IoU':<8} {'Area Bias'}")
    print("-" * 128)
    for e in event_records:
        p_str = f"{e['prec']*100:>5.2f}% [{e['prec_ci'][0]*100:>4.2f}%, {e['prec_ci'][1]*100:>4.2f}%]"
        r_str = f"{e['rec']*100:>5.2f}% [{e['rec_ci'][0]*100:>4.2f}%, {e['rec_ci'][1]*100:>4.2f}%]"
        print(f"{e['act']:<10} {e['tp']:<7} {e['fp']:<8} {e['fn_res']:<8} {e['tn_res']:<9} {p_str:<26} {r_str:<22} {e['f1']:<10.4f} {e['iou']:<8.4f} {e['area_bias']:>5.2f}x")
    print("-" * 128)

    tot_tp = sum(e["tp"] for e in event_records)
    tot_fp = sum(e["fp"] for e in event_records)
    tot_fn_res = sum(e["fn_res"] for e in event_records)
    tot_tn_res = sum(e["tn_res"] for e in event_records)
    tot_fn_unres = sum(e["fn_unres"] for e in event_records)
    tot_tn_unres = sum(e["tn_unres"] for e in event_records)
    tot_fn = tot_fn_res + tot_fn_unres
    tot_tn = tot_tn_res + tot_tn_unres
    tot_unres = sum(e["n_unres"] for e in event_records)
    tot_ref_unres = sum(e["ref_in_unres"] for e in event_records)
    tot_ref_pos = sum(e["ref_pos"] for e in event_records)

    overall_prec = tot_tp / (tot_tp + tot_fp)
    overall_rec = tot_tp / (tot_tp + tot_fn_res)
    overall_f1 = (2 * overall_prec * overall_rec) / (overall_prec + overall_rec)
    overall_iou = tot_tp / (tot_tp + tot_fp + tot_fn_res)
    overall_res_bias = (tot_tp + tot_fp) / (tot_tp + tot_fn_res)
    overall_full_bias = (tot_tp + tot_fp) / (tot_tp + tot_fn)

    print(f"{'TOTAL (8 Held-Out)':<10} {tot_tp:<7} {tot_fp:<8} {tot_fn_res:<8} {tot_tn_res:<9} {overall_prec*100:>5.2f}%                    {overall_rec*100:>5.2f}%                 {overall_f1:<10.4f} {overall_iou:<8.4f} {overall_res_bias:>5.2f}x")
    print("-" * 128)

    tot_res_all = tot_tp + tot_fp + tot_fn_res + tot_tn_res
    tot_all_px = tot_tp + tot_fp + tot_fn + tot_tn
    res_cov_pct = tot_res_all / tot_all_px * 100.0
    unres_cov_pct = tot_unres / tot_all_px * 100.0

    print("\nRECONCILED RESOLVABLE VS UNRESOLVED TOTALS:")
    print(f"  Resolvable Domain (O >= 0.50): TP={tot_tp:,}, FP={tot_fp:,}, FN_res={tot_fn_res:,}, TN_res={tot_tn_res:,} (Sum = {tot_res_all:,} / {res_cov_pct:.2f}% coverage)")
    print(f"  Unresolved Domain (O < 0.50):  FN_unres={tot_fn_unres:,}, TN_unres={tot_tn_unres:,} (Sum = {tot_unres:,} / {unres_cov_pct:.2f}% coverage)")
    print(f"  Withheld Reference Flood Extent: {tot_ref_unres:,} / {tot_ref_pos:,} pixels ({tot_ref_unres/tot_ref_pos*100:.2f}%)")
    print(f"  Full-Domain Reconciled Totals: TP={tot_tp:,}, FP={tot_fp:,}, FN={tot_fn:,}, TN={tot_tn:,} (Sum = {tot_all_px:,})")

    # --- TABLE 5: PRIMARY INDEPENDENT TEMPORAL GENERALIZATION DESIGN ---
    print("\n--- TABLE 5: TEMPORAL GENERALIZATION DESIGN (DUAL SKILL RATIOS) ---")
    modern = [e for e in event_records if e["era"] == "Modern"]
    historical = [e for e in event_records if e["era"] == "Historical"]

    def pooled_metrics_for_subset(sub_records):
        acts = [e["act"] for e in sub_records]
        cf_r = np.concatenate([loaded_rasters[a]["ref"] for a in acts])
        cf_p = np.concatenate([loaded_rasters[a]["pred"] for a in acts])
        cf_w = np.concatenate([loaded_rasters[a]["weight"] for a in acts])
        pf, rf, _ = precision_recall_curve(cf_r, cf_p, sample_weight=cf_w)
        p_pr_f = float(auc(rf, pf))
        p_prev_f = float(np.mean(cf_r == 1))

        cr_r = np.concatenate([loaded_rasters[a]["ref"][loaded_rasters[a]["obs"] >= 0.50] for a in acts])
        cr_p = np.concatenate([loaded_rasters[a]["pred"][loaded_rasters[a]["obs"] >= 0.50] for a in acts])
        cr_w = np.concatenate([loaded_rasters[a]["weight"][loaded_rasters[a]["obs"] >= 0.50] for a in acts])
        pr, rr, _ = precision_recall_curve(cr_r, cr_p, sample_weight=cr_w)
        p_pr_r = float(auc(rr, pr))
        p_prev_r = float(np.mean(cr_r == 1))
        return p_pr_f, p_prev_f, (p_pr_f / p_prev_f if p_prev_f > 0 else 0.0), p_pr_r, p_prev_r, (p_pr_r / p_prev_r if p_prev_r > 0 else 0.0)

    mod_full_pr = float(np.mean([e["pr_full"] for e in modern]))
    mod_res_pr = float(np.mean([e["pr_res"] for e in modern]))
    mod_full_prev = float(np.mean([e["full_prev"] for e in modern]))
    mod_res_prev = float(np.mean([e["res_prev"] for e in modern]))
    mod_macro_sr_full = float(np.mean([e["sr_full"] for e in modern]))
    mod_macro_sr_res = float(np.mean([e["sr_res"] for e in modern]))
    mod_pool_pr_full, mod_pool_prev_full, mod_pool_sr_full, mod_pool_pr_res, mod_pool_prev_res, mod_pool_sr_res = pooled_metrics_for_subset(modern)

    hist_full_pr = float(np.mean([e["pr_full"] for e in historical]))
    hist_res_pr = float(np.mean([e["pr_res"] for e in historical]))
    hist_full_prev = float(np.mean([e["full_prev"] for e in historical]))
    hist_res_prev = float(np.mean([e["res_prev"] for e in historical]))
    hist_macro_sr_full = float(np.mean([e["sr_full"] for e in historical]))
    hist_macro_sr_res = float(np.mean([e["sr_res"] for e in historical]))
    hist_pool_pr_full, hist_pool_prev_full, hist_pool_sr_full, hist_pool_pr_res, hist_pool_prev_res, hist_pool_sr_res = pooled_metrics_for_subset(historical)

    print(f"{'Cohort':<26} {'N':<3} {'PoolPrev':<9} {'PoolPR':<8} {'MacroPR':<8} {'PoolSR':<8} {'MacroSR':<8} {'ResPrev':<8} {'ResPoolPR':<10} {'ResMacPR':<9} {'ResPoolSR':<10} {'ResMacSR':<9} {'MacroGain'}")
    print("-" * 136)
    print(f"{'Modern Era (2020-2022)':<26} {len(modern):<3} {mod_pool_prev_full*100:>5.2f}%    {mod_pool_pr_full:<8.5f} {mod_full_pr:<8.5f} {mod_pool_sr_full:>5.2f}x   {mod_macro_sr_full:>5.2f}x   {mod_pool_prev_res*100:>5.2f}%   {mod_pool_pr_res:<10.5f} {mod_res_pr:<9.5f} {mod_pool_sr_res:>5.2f}x     {mod_macro_sr_res:>5.2f}x    {(mod_res_pr-mod_full_pr)/mod_full_pr*100:+.1f}%")
    print(f"{'Historical Era (2018-2019)':<26} {len(historical):<3} {hist_pool_prev_full*100:>5.2f}%    {hist_pool_pr_full:<8.5f} {hist_full_pr:<8.5f} {hist_pool_sr_full:>5.2f}x   {hist_macro_sr_full:>5.2f}x   {hist_pool_prev_res*100:>5.2f}%   {hist_pool_pr_res:<10.5f} {hist_res_pr:<9.5f} {hist_pool_sr_res:>5.2f}x     {hist_macro_sr_res:>5.2f}x    {(hist_res_pr-hist_full_pr)/hist_full_pr*100:+.1f}%")
    print(f"{'Full Held-Out Cohort':<26} {len(event_records):<3} {pooled_full_prev*100:>5.2f}%    {pooled_full_pr:<8.5f} {macro_full_pr:<8.5f} {pooled_sr_full:>5.2f}x   {macro_sr_full:>5.2f}x   {pooled_res_prev*100:>5.2f}%   {pooled_res_pr:<10.5f} {macro_res_pr:<9.5f} {pooled_sr_res:>5.2f}x     {macro_sr_res:>5.2f}x    {(macro_res_pr-macro_full_pr)/macro_full_pr*100:+.1f}%")

    # --- TABLE 4: REAL-EO MULTI-MODAL BENCHMARK BASELINES (4A), SINGLE-FACTOR CONTROLS (4B), LOCO ABLATION (4C) ---
    print(f"\n--- TABLE 4A: REAL-EO MULTI-MODAL BASELINES (LOCAL UTM 10m GRIDS, {tot_all_px:,} PX) ---")
    print("  Source: Planetary Computer Sentinel-1 RTC + Sentinel-2 L2A + GLO-30 DEM + JRC GSW + Live ERA5 climatology")
    print(f"{'Method / Configuration':<44} {'MacroPR':<9} {'PoolPR':<9} {'SR_pool':<9} {'SR_macro':<9} {'FP Pixels':<11} {'Area Bias':<10} {'Notes'}")
    print("-" * 136)
    panel_a_json_path = ROOT / "results" / "flood_v1.0" / "panel_a_baselines.json"
    panel_a_summary = []
    if panel_a_json_path.exists():
        with open(panel_a_json_path, "r", encoding="utf-8") as f:
            for m_row in json.load(f).get("methods", []):
                print(
                    f"{m_row['name']:<44} {m_row['macro_pr_auc']:<9.5f} {m_row['pooled_pr_auc']:<9.5f} "
                    f"{m_row['sr_pool']:>5.2f}x   {m_row['sr_macro']:>5.2f}x   {m_row['fp_pixels']:<11,} {m_row['area_bias']:>5.2f}x     {m_row['note']}"
                )
                panel_a_summary.append(m_row)

    print(f"\n--- TABLE 4B: MATCHED-COVERAGE SINGLE-FACTOR CONTROLS ({tot_all_px:,} -> {tot_res_all:,} PX) ---")
    unres_cand_fp = sum(int(np.sum((loaded_rasters[a]["pred"] >= 0.20) & (loaded_rasters[a]["ref"] == 0))) for a, _, _ in HELD_OUT_ACTIVATIONS)
    unres_cand_tp = sum(int(np.sum((loaded_rasters[a]["pred"] >= 0.20) & (loaded_rasters[a]["ref"] == 1))) for a, _, _ in HELD_OUT_ACTIVATIONS)
    unres_area_bias = (unres_cand_tp + unres_cand_fp) / tot_ref_pos
    print(f"  Unconstrained Frozen Benchmark Reference (O >= 0.00): MacroPR={macro_full_pr:.5f}, PoolPR={pooled_full_pr:.5f}, SR_pool={pooled_sr_full:.2f}x, SR_macro={macro_sr_full:.2f}x, FP={unres_cand_fp:,}, Bias={unres_area_bias:.2f}x")
    print(f"{'Method / Configuration':<36} {'PR-AUC':<9} {'PoolPR':<9} {'SR_pool':<9} {'SR_macro':<9} {'FP Pixels':<11} {'Area Bias':<10} {'Notes'}")
    print("-" * 136)

    from scripts.run_loco_ablation import load_all_events, evaluate_configuration
    loco_events = load_all_events()
    panel_b_specs = [
        ("Candidate + Random Retention", None, True, "Uniform per-event matched random control"),
        ("Candidate + Geometric Relief Mask", lambda ev: ev["geom"], False, "SAR layover / shadow mask only (G_geom)"),
        ("Candidate + Slope-Only Filter", lambda ev: ev["slope"], False, "DEM slope gate only (T_terrain)"),
        ("Candidate + Permanent Water Mask", lambda ev: ev["water"], False, "Intertidal / permanent water only (W_water)"),
        ("Candidate + Scale Degradation Mask", lambda ev: ev["scale"], False, "Sub-pixel scale filter only (S_scale)"),
        ("Candidate + Validity Mask Only", lambda ev: ev["valid"], False, "Telemetry & cloud validity only (D_validity)"),
        ("Candidate + Confidence Ranking", lambda ev: ev["pred"], False, "Candidate score quantile thresholding"),
        ("Full Observability Engine", lambda ev: ev["obs_full"], False, "Complete five-factor physical gates (O >= 0.50)"),
    ]
    panel_b_summary = []
    for name, fn, is_rand, note in panel_b_specs:
        res_b = evaluate_configuration(loco_events, fn, is_random=is_rand, seed=42)
        print(f"{name:<36} {res_b['macro_pr_auc']:<9.5f} {res_b['pooled_pr_auc']:<9.5f} {res_b['pooled_skill_ratio']:>5.2f}x   {res_b['macro_skill_ratio']:>5.2f}x   {res_b['false_positive_pixels']:<11} {res_b['area_bias']:>5.2f}x     {note}")
        panel_b_summary.append({
            "name": name,
            "macro_pr_auc": round(res_b["macro_pr_auc"], 5),
            "pooled_pr_auc": round(res_b["pooled_pr_auc"], 5),
            "pr_auc": round(res_b["macro_pr_auc"], 5),
            "pooled_prevalence": round(res_b["pooled_prevalence"], 5),
            "sr_pool": round(res_b["pooled_skill_ratio"], 2),
            "sr_macro": round(res_b["macro_skill_ratio"], 2),
            "fp_pixels": res_b["false_positive_pixels"],
            "area_bias": round(res_b["area_bias"], 2),
            "note": note,
        })

    print("\nPanel C: Leave-One-Observability-Component-Out Dynamic Ablation:")
    print(f"{'Ablated Configuration':<38} {'MacroPR':<9} {'PoolPR':<9} {'SR_pool':<9} {'SR_macro':<9} {'FP Pixels':<11} {'FP Inflation vs Full Engine'}")
    print("-" * 136)

    ablation_json_path = ROOT / "results" / "flood_v1.0" / "ablation_results.json"
    panel_c_summary = []
    if ablation_json_path.exists():
        with open(ablation_json_path, "r", encoding="utf-8") as f:
            ablation_data = json.load(f)["configurations"]
        for k, v in ablation_data.items():
            inf_str = f"{v['fp_inflation_vs_full_engine_percent']:+.1f}% false alarms" if v['fp_inflation_vs_full_engine_percent'] != 0.0 else "Reference (0.0% inflation)"
            print(f"{v['name']:<38} {v['macro_pr_auc']:<9.5f} {v.get('pooled_pr_auc', v['macro_pr_auc']):<9.5f} {v['pooled_skill_ratio']:>5.2f}x   {v['macro_skill_ratio']:>5.2f}x   {v['false_positive_pixels']:<11} {inf_str}")
            panel_c_summary.append({
                "name": v['name'],
                "macro_pr_auc": v['macro_pr_auc'],
                "pooled_pr_auc": v.get("pooled_pr_auc"),
                "pr_auc": v['macro_pr_auc'],
                "sr_pool": v['pooled_skill_ratio'],
                "sr_macro": v['macro_skill_ratio'],
                "fp_pixels": v['false_positive_pixels'],
                "note": inf_str
            })
    else:
        print("Ablation results not found; run scripts/run_loco_ablation.py")
    print("=" * 128)

    # Save Authoritative JSON Summary
    summary = {
        "protocol_version": "v2.3.0-publication",
        "held_out_cohort_size": len(event_records),
        "total_held_out_pixels": tot_all_px,
        "table_2a_events": event_records,
        "macro_metrics": {
            "full_domain_macro_pr_auc": macro_full_pr,
            "full_domain_macro_prev": macro_full_prev,
            "full_domain_macro_skill_ratio": macro_sr_full,
            "full_domain_pooled_pr_auc": pooled_full_pr,
            "full_domain_pooled_prev": pooled_full_prev,
            "full_domain_pooled_skill_ratio": pooled_sr_full,
            "resolvable_macro_pr_auc": macro_res_pr,
            "resolvable_macro_prev": macro_res_prev,
            "resolvable_macro_skill_ratio": macro_sr_res,
            "resolvable_pooled_pr_auc": pooled_res_pr,
            "resolvable_pooled_prev": pooled_res_prev,
            "resolvable_pooled_skill_ratio": pooled_sr_res,
            "relative_gain_percent": (macro_res_pr - macro_full_pr) / macro_full_pr * 100.0,
            "pooled_relative_gain_percent": (pooled_res_pr - pooled_full_pr) / pooled_full_pr * 100.0,
        },
        "reconciled_confusion_matrix": {
            "resolvable": {
                "tp": tot_tp,
                "fp": tot_fp,
                "fn_res": tot_fn_res,
                "tn_res": tot_tn_res,
                "precision": overall_prec,
                "recall": overall_rec,
                "f1": overall_f1,
                "iou": overall_iou,
                "area_bias": overall_res_bias,
                "pixel_coverage_pct": round(res_cov_pct, 2)
            },
            "unresolved": {
                "fn_unres": tot_fn_unres,
                "tn_unres": tot_tn_unres,
                "total_unres_pixels": tot_unres,
                "withheld_reference_flood_pixels": tot_ref_unres,
                "withheld_reference_flood_fraction": tot_ref_unres / tot_ref_pos,
                "pixel_coverage_pct": round(unres_cov_pct, 2)
            },
            "full_domain": {
                "tp": tot_tp,
                "fp": tot_fp,
                "fn": tot_fn,
                "tn": tot_tn,
                "total_pixels": tot_all_px,
                "area_bias": overall_full_bias
            }
        },
        "table_5_temporal_generalization": {
            "modern_era_2020_2022": {
                "n_events": len(modern),
                "full_prev": mod_full_prev,
                "full_pr_auc": mod_full_pr,
                "full_pool_prev": mod_pool_prev_full,
                "full_pool_pr_auc": mod_pool_pr_full,
                "full_pool_sr": mod_pool_sr_full,
                "full_macro_sr": mod_macro_sr_full,
                "res_prev": mod_res_prev,
                "res_pr_auc": mod_res_pr,
                "res_pool_prev": mod_pool_prev_res,
                "res_pool_pr_auc": mod_pool_pr_res,
                "res_pool_sr": mod_pool_sr_res,
                "res_macro_sr": mod_macro_sr_res,
                "relative_gain_pct": (mod_res_pr - mod_full_pr) / mod_full_pr * 100.0,
                "pooled_relative_gain_pct": (mod_pool_pr_res - mod_pool_pr_full) / mod_pool_pr_full * 100.0,
            },
            "historical_era_2018_2019": {
                "n_events": len(historical),
                "full_prev": hist_full_prev,
                "full_pr_auc": hist_full_pr,
                "full_pool_prev": hist_pool_prev_full,
                "full_pool_pr_auc": hist_pool_pr_full,
                "full_pool_sr": hist_pool_sr_full,
                "full_macro_sr": hist_macro_sr_full,
                "res_prev": hist_res_prev,
                "res_pr_auc": hist_res_pr,
                "res_pool_prev": hist_pool_prev_res,
                "res_pool_pr_auc": hist_pool_pr_res,
                "res_pool_sr": hist_pool_sr_res,
                "res_macro_sr": hist_macro_sr_res,
                "relative_gain_pct": (hist_res_pr - hist_full_pr) / hist_full_pr * 100.0,
                "pooled_relative_gain_pct": (hist_pool_pr_res - hist_pool_pr_full) / hist_pool_pr_full * 100.0,
            }
        },
        "table_4_panel_a_real_eo_baselines": panel_a_summary,
        "table_4_panel_b_controls": panel_b_summary,
        "table_4_panel_c_ablation": panel_c_summary
    }

    OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print(f"\n[Saved Output Summary]: {OUTPUT_JSON}")


if __name__ == "__main__":
    main()
