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

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from earth_one.flood import load_operative_flood_config
from earth_one.flood_tristate import (
    ap_array_from_histograms,
    build_block_ap_histograms,
    compute_exact_average_precision,
)

RASTER_DIR = ROOT / "data" / "flood_benchmark_rasters"
MANIFEST_PATH = ROOT / "results" / "flood_v1.0" / "real_eo_extraction_manifest.json"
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
    ref_valid = (data["ref_valid_mask"] > 0).ravel() if "ref_valid_mask" in data else np.ones_like(ref, dtype=bool)
    tri_flood = (data["tri_state"] == 1).ravel()
    pred = data["candidate_score"].ravel()
    obs = data["obs_full"].ravel()
    weight = data["eval_weight"].ravel() if "eval_weight" in data else np.ones_like(ref, dtype=np.float32)
    return {
        "ref": ref,
        "ref_valid": ref_valid,
        "tri_flood": tri_flood,
        "pred": pred,
        "obs": obs,
        "weight": weight,
        "shape": data["ref_mask"].shape,
        "raw": data
    }


def _safe_prec(tp: int | np.ndarray, fp: int | np.ndarray):
    denom = tp + fp
    if np.ndim(denom) == 0:
        return (float(tp) / float(denom)) if int(denom) > 0 else None
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(denom > 0, tp / denom, np.nan)


def _boot_ci_nan_aware(arr: np.ndarray):
    valid = arr[np.isfinite(arr)]
    if valid.size == 0:
        return None
    return [float(np.percentile(valid, 2.5)), float(np.percentile(valid, 97.5))]


def compute_fast_block_bootstrap_ci(
    ref,
    pred,
    obs,
    shape,
    ref_valid=None,
    tri_flood=None,
    det_th=0.20,
    obs_th=0.50,
    n_boot=2000,
    block_size=64,
    seed=42,
):
    """Compute paired exact average_precision_score & confusion-metric 95% CIs over spatial blocks strictly inside CEMS AOI."""
    rng = np.random.RandomState(seed)
    h, w = shape
    bh, bw = h // block_size, w // block_size
    n_blocks = bh * bw

    ref_2d = ref.reshape(h, w)
    pred_2d = pred.reshape(h, w)
    obs_2d = obs.reshape(h, w)
    rv_2d = np.ones((h, w), dtype=bool) if ref_valid is None else ref_valid.reshape(h, w).astype(bool)
    tri_2d = np.zeros((h, w), dtype=bool) if tri_flood is None else tri_flood.reshape(h, w).astype(bool)
    rv_flat = rv_2d.ravel()

    grid_y, grid_x = np.meshgrid(np.arange(h) // block_size, np.arange(w) // block_size, indexing="ij")
    b_ids_full = (grid_y * bw + grid_x).ravel()

    is_res_full = rv_flat & (obs.ravel() >= obs_th)
    btp_full, bfp_full = build_block_ap_histograms(ref[rv_flat], pred[rv_flat], b_ids_full[rv_flat], n_blocks)
    btp_res, bfp_res = build_block_ap_histograms(
        ref[is_res_full], pred[is_res_full], b_ids_full[is_res_full], n_blocks
    )

    ref_b = ref_2d.reshape(bh, block_size, bw, block_size).transpose(0, 2, 1, 3).reshape(n_blocks, -1)
    pred_b = pred_2d.reshape(bh, block_size, bw, block_size).transpose(0, 2, 1, 3).reshape(n_blocks, -1)
    obs_b = obs_2d.reshape(bh, block_size, bw, block_size).transpose(0, 2, 1, 3).reshape(n_blocks, -1)
    rv_b = rv_2d.reshape(bh, block_size, bw, block_size).transpose(0, 2, 1, 3).reshape(n_blocks, -1)
    tri_b = tri_2d.reshape(bh, block_size, bw, block_size).transpose(0, 2, 1, 3).reshape(n_blocks, -1)

    valid_block_ids = np.where(np.any(rv_b, axis=1))[0]
    n_valid_blocks = int(len(valid_block_ids))

    is_pos_full = (ref_b == 1) & rv_b
    is_neg_full = (ref_b == 0) & rv_b
    is_res = (obs_b >= obs_th) & rv_b
    is_unres = (~is_res) & rv_b
    is_pos_res = is_pos_full & is_res
    pred_det_b = pred_b >= det_th

    b_valid_cnt = np.sum(rv_b, axis=1)
    b_pos_cnt = np.sum(is_pos_full, axis=1)
    b_res_cnt = np.sum(is_res, axis=1)
    b_unres_cnt = np.sum(is_unres, axis=1)
    b_pos_res_cnt = np.sum(is_pos_res, axis=1)
    b_pos_unres_cnt = np.sum(is_pos_full & is_unres, axis=1)

    b_tp_cnt = np.sum(pred_det_b & is_pos_res, axis=1)
    b_fp_cnt = np.sum(pred_det_b & is_neg_full & is_res, axis=1)
    b_fn_cnt = np.sum((~pred_det_b) & is_pos_res, axis=1)

    b_post_tp_cnt = np.sum(tri_b & is_pos_res, axis=1)
    b_post_fp_cnt = np.sum(tri_b & is_neg_full & is_res, axis=1)
    b_post_fn_cnt = np.sum((~tri_b) & is_pos_res, axis=1)

    boot_idx = rng.choice(valid_block_ids, size=(n_boot, n_valid_blocks), replace=True)
    counts_mat = np.apply_along_axis(lambda row: np.bincount(row, minlength=n_blocks), 1, boot_idx).astype(np.int32)

    ap_full = ap_array_from_histograms(counts_mat, btp_full, bfp_full)
    ap_res = ap_array_from_histograms(counts_mat, btp_res, bfp_res)
    deltas = ap_res - ap_full

    ci_lo = float(np.percentile(deltas, 2.5))
    ci_hi = float(np.percentile(deltas, 97.5))
    delta_conv = {
        str(k): [round(float(np.percentile(deltas[:k], 2.5)), 5), round(float(np.percentile(deltas[:k], 97.5)), 5)]
        for k in (500, 1000, n_boot)
        if k <= n_boot
    }

    s_valid = counts_mat @ b_valid_cnt
    s_pos = counts_mat @ b_pos_cnt
    s_res = counts_mat @ b_res_cnt
    s_unres = counts_mat @ b_unres_cnt
    s_pos_res = counts_mat @ b_pos_res_cnt
    s_pos_unres = counts_mat @ b_pos_unres_cnt

    def _conf_cis(tp_vec, fp_vec, fn_vec):
        s_tp = counts_mat @ tp_vec
        s_fp = counts_mat @ fp_vec
        s_fn = counts_mat @ fn_vec
        with np.errstate(divide="ignore", invalid="ignore"):
            b_prec = np.where((s_tp + s_fp) > 0, s_tp / (s_tp + s_fp), np.nan)
            b_rec = np.where((s_tp + s_fn) > 0, s_tp / (s_tp + s_fn), np.nan)
            b_f1 = np.where((b_prec + b_rec) > 0, 2.0 * b_prec * b_rec / (b_prec + b_rec), np.where((s_tp == 0) & ((s_tp + s_fp) > 0) & ((s_tp + s_fn) > 0), 0.0, np.nan))
            b_iou = np.where((s_tp + s_fp + s_fn) > 0, s_tp / (s_tp + s_fp + s_fn), np.nan)
            b_bias = np.where((s_tp + s_fn) > 0, (s_tp + s_fp) / (s_tp + s_fn), np.nan)
        return {
            "prec_ci": _boot_ci_nan_aware(b_prec),
            "rec_ci": _boot_ci_nan_aware(b_rec),
            "f1_ci": _boot_ci_nan_aware(b_f1),
            "iou_ci": _boot_ci_nan_aware(b_iou),
            "bias_ci": _boot_ci_nan_aware(b_bias),
            "prec_defined_draws": int(np.sum(np.isfinite(b_prec))),
        }

    pre_cis = _conf_cis(b_tp_cnt, b_fp_cnt, b_fn_cnt)
    post_cis = _conf_cis(b_post_tp_cnt, b_post_fp_cnt, b_post_fn_cnt)

    with np.errstate(divide="ignore", invalid="ignore"):
        b_full_prev = np.where(s_valid > 0, s_pos / s_valid, np.nan)
        b_res_prev = np.where(s_res > 0, s_pos_res / s_res, np.nan)
        b_unres_frac = np.where(s_valid > 0, s_unres / s_valid, np.nan)
        b_withheld_frac = np.where(s_pos > 0, s_pos_unres / s_pos, np.nan)

    return {
        "delta_ci": (ci_lo, ci_hi),
        "pr_full_ci": [float(np.percentile(ap_full, 2.5)), float(np.percentile(ap_full, 97.5))],
        "pr_res_ci": [float(np.percentile(ap_res, 2.5)), float(np.percentile(ap_res, 97.5))],
        "full_prev_ci": _boot_ci_nan_aware(b_full_prev),
        "res_prev_ci": _boot_ci_nan_aware(b_res_prev),
        "unres_frac_ci": _boot_ci_nan_aware(b_unres_frac),
        "withheld_flood_frac_ci": _boot_ci_nan_aware(b_withheld_frac),
        "delta_ci_convergence": delta_conv,
        "valid_blocks": n_valid_blocks,
        "prec_ci": pre_cis["prec_ci"],
        "rec_ci": pre_cis["rec_ci"],
        "f1_ci": pre_cis["f1_ci"],
        "iou_ci": pre_cis["iou_ci"],
        "bias_ci": pre_cis["bias_ci"],
        "prec_defined_draws": pre_cis["prec_defined_draws"],
        "post_prec_ci": post_cis["prec_ci"],
        "post_rec_ci": post_cis["rec_ci"],
        "post_f1_ci": post_cis["f1_ci"],
        "post_iou_ci": post_cis["iou_ci"],
        "post_bias_ci": post_cis["bias_ci"],
        "post_prec_defined_draws": post_cis["prec_defined_draws"],
    }


def compute_pooled_block_size_sensitivity(
    loaded_rasters, acts_list, obs_th=0.50, n_boot=2000, seed=42, block_sizes=(64, 128, 256)
):
    """Evaluate pooled PR-AUC and delta-AP 95% CIs across multiple spatial block scales (640m, 1280m, 2560m)."""
    out = {}
    for b_px in block_sizes:
        rng = np.random.RandomState(seed)
        ref_f_l, pred_f_l, bid_f_l = [], [], []
        ref_r_l, pred_r_l, bid_r_l = [], [], []
        valid_blocks = []
        offset = 0
        for a in acts_list:
            d = loaded_rasters[a]
            h, w = d["shape"]
            bh, bw = h // b_px, w // b_px
            n_b = bh * bw
            rv_2d = d["ref_valid"].reshape(h, w)
            rv_b = rv_2d.reshape(bh, b_px, bw, b_px).transpose(0, 2, 1, 3).reshape(n_b, -1)
            vb = np.where(np.any(rv_b, axis=1))[0] + offset
            valid_blocks.append(vb)

            gy, gx = np.meshgrid(np.arange(h) // b_px, np.arange(w) // b_px, indexing="ij")
            b_arr = (gy * bw + gx + offset).ravel()
            rv = d["ref_valid"]
            is_r = rv & (d["obs"] >= obs_th)
            ref_f_l.append(d["ref"][rv])
            pred_f_l.append(d["pred"][rv])
            bid_f_l.append(b_arr[rv])
            ref_r_l.append(d["ref"][is_r])
            pred_r_l.append(d["pred"][is_r])
            bid_r_l.append(b_arr[is_r])
            offset += n_b

        vb_all = np.concatenate(valid_blocks)
        btp_f, bfp_f = build_block_ap_histograms(
            np.concatenate(ref_f_l), np.concatenate(pred_f_l), np.concatenate(bid_f_l), offset
        )
        btp_r, bfp_r = build_block_ap_histograms(
            np.concatenate(ref_r_l), np.concatenate(pred_r_l), np.concatenate(bid_r_l), offset
        )
        boot_idx = rng.choice(vb_all, size=(n_boot, len(vb_all)), replace=True)
        counts_mat = np.apply_along_axis(lambda row: np.bincount(row, minlength=offset), 1, boot_idx).astype(np.int32)
        ap_f = ap_array_from_histograms(counts_mat, btp_f, bfp_f)
        ap_r = ap_array_from_histograms(counts_mat, btp_r, bfp_r)
        d_ap = ap_r - ap_f
        b_m = b_px * 10
        out[f"{b_m}m"] = {
            "block_size_px": b_px,
            "block_size_m": b_m,
            "valid_spatial_blocks": int(len(vb_all)),
            "pooled_full_ap_ci_95": [round(float(np.percentile(ap_f, 2.5)), 5), round(float(np.percentile(ap_f, 97.5)), 5)],
            "pooled_res_ap_ci_95": [round(float(np.percentile(ap_r, 2.5)), 5), round(float(np.percentile(ap_r, 97.5)), 5)],
            "pooled_delta_ap_ci_95": [round(float(np.percentile(d_ap, 2.5)), 5), round(float(np.percentile(d_ap, 97.5)), 5)],
        }
    return out


def _compute_subset_summary(acts_list, loaded_rasters, det_th=0.20, obs_th=0.50):
    """Compute exact macro/pooled AP, MeanEvSR, PoolSR, and pre/post-morphology stats strictly inside CEMS AOI."""
    ev_rows = []
    for a in acts_list:
        r = loaded_rasters[a]
        rv = r["ref_valid"]
        ref, pred, obs, w, tri_f = r["ref"][rv], r["pred"][rv], r["obs"][rv], r["weight"][rv], r["tri_flood"][rv]
        is_pos = (ref == 1)
        is_res = (obs >= obs_th)
        f_prev = float(np.mean(is_pos))
        r_prev = float(np.mean(is_pos[is_res])) if np.any(is_res) else 0.0
        ap_f = compute_exact_average_precision(ref, pred, sample_weight=w)
        ap_r = compute_exact_average_precision(ref[is_res], pred[is_res], sample_weight=w[is_res]) if np.any(is_res) else 0.0
        det = (pred >= det_th) & is_res
        tp = int(np.sum(det & is_pos))
        fp = int(np.sum(det & (~is_pos)))
        fn_res = int(np.sum((~det) & is_pos & is_res))
        fn_unres = int(np.sum(is_pos & (~is_res)))
        post_tp = int(np.sum(tri_f & is_pos & is_res))
        post_fp = int(np.sum(tri_f & (~is_pos) & is_res))
        ev_rows.append({
            "act": a, "ap_f": ap_f, "ap_r": ap_r, "f_prev": f_prev, "r_prev": r_prev,
            "sr_f": ap_f / f_prev if f_prev > 0 else 0.0,
            "sr_r": ap_r / r_prev if r_prev > 0 else 0.0,
            "tp": tp, "fp": fp, "fn_res": fn_res, "fn_unres": fn_unres,
            "post_tp": post_tp, "post_fp": post_fp,
            "n_res": int(np.sum(is_res)), "n_tot": len(ref),
        })

    cf_r = np.concatenate([loaded_rasters[a]["ref"][loaded_rasters[a]["ref_valid"]] for a in acts_list])
    cf_p = np.concatenate([loaded_rasters[a]["pred"][loaded_rasters[a]["ref_valid"]] for a in acts_list])
    cf_w = np.concatenate([loaded_rasters[a]["weight"][loaded_rasters[a]["ref_valid"]] for a in acts_list])
    pool_ap_f = compute_exact_average_precision(cf_r, cf_p, sample_weight=cf_w)
    pool_prev_f = float(np.mean(cf_r == 1))

    cr_r = np.concatenate([loaded_rasters[a]["ref"][loaded_rasters[a]["ref_valid"] & (loaded_rasters[a]["obs"] >= obs_th)] for a in acts_list])
    cr_p = np.concatenate([loaded_rasters[a]["pred"][loaded_rasters[a]["ref_valid"] & (loaded_rasters[a]["obs"] >= obs_th)] for a in acts_list])
    cr_w = np.concatenate([loaded_rasters[a]["weight"][loaded_rasters[a]["ref_valid"] & (loaded_rasters[a]["obs"] >= obs_th)] for a in acts_list])
    pool_ap_r = compute_exact_average_precision(cr_r, cr_p, sample_weight=cr_w)
    pool_prev_r = float(np.mean(cr_r == 1))

    mac_ap_f = float(np.mean([x["ap_f"] for x in ev_rows]))
    mac_ap_r = float(np.mean([x["ap_r"] for x in ev_rows]))
    tot_tp = sum(x["tp"] for x in ev_rows)
    tot_fp = sum(x["fp"] for x in ev_rows)
    tot_post_tp = sum(x["post_tp"] for x in ev_rows)
    tot_post_fp = sum(x["post_fp"] for x in ev_rows)
    tot_fn_r = sum(x["fn_res"] for x in ev_rows)
    tot_fn_u = sum(x["fn_unres"] for x in ev_rows)
    tot_res = sum(x["n_res"] for x in ev_rows)
    tot_n = sum(x["n_tot"] for x in ev_rows)
    prec = tot_tp / (tot_tp + tot_fp) if (tot_tp + tot_fp) > 0 else 0.0
    rec = tot_tp / (tot_tp + tot_fn_r) if (tot_tp + tot_fn_r) > 0 else 0.0
    post_prec = tot_post_tp / (tot_post_tp + tot_post_fp) if (tot_post_tp + tot_post_fp) > 0 else 0.0
    return {
        "n_events": len(acts_list),
        "activations": list(acts_list),
        "total_pixels": tot_n,
        "resolvable_pixels": tot_res,
        "coverage_pct": round(tot_res / tot_n * 100.0, 2) if tot_n > 0 else 0.0,
        "macro_ap_full": round(mac_ap_f, 5),
        "macro_ap_res": round(mac_ap_r, 5),
        "relative_macro_gain_pct": round((mac_ap_r - mac_ap_f) / mac_ap_f * 100.0, 2) if mac_ap_f > 0 else 0.0,
        "mean_event_sr_full": round(float(np.mean([x["sr_f"] for x in ev_rows])), 2),
        "mean_event_sr_res": round(float(np.mean([x["sr_r"] for x in ev_rows])), 2),
        "pooled_ap_full": round(pool_ap_f, 5),
        "pooled_ap_res": round(pool_ap_r, 5),
        "pooled_prev_full": round(pool_prev_f, 5),
        "pooled_prev_res": round(pool_prev_r, 5),
        "pooled_sr_full": round(pool_ap_f / pool_prev_f, 2) if pool_prev_f > 0 else 0.0,
        "pooled_sr_res": round(pool_ap_r / pool_prev_r, 2) if pool_prev_r > 0 else 0.0,
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "tp": tot_tp,
        "fp": tot_fp,
        "post_morph_tp": tot_post_tp,
        "post_morph_fp": tot_post_fp,
        "post_morph_precision": round(post_prec, 4),
        "withheld_ref_pct": round(tot_fn_u / (tot_tp + tot_fn_r + tot_fn_u) * 100.0, 2) if (tot_tp + tot_fn_r + tot_fn_u) > 0 else 0.0,
    }


def main():
    cfg_op, raw_cfg, cfg_sha256 = load_operative_flood_config()
    det_th = float(cfg_op.default_detection_threshold)
    obs_th = float(raw_cfg["observability"]["resolvable_threshold_O"])
    eval_cfg = raw_cfg["evaluation"]
    n_boot = int(eval_cfg.get("bootstrap_replicates", 2000))
    block_size = int(eval_cfg.get("block_bootstrap_size_px", 64))
    seed = int(eval_cfg.get("bootstrap_seed", 42))

    manifest_timing = {}
    if MANIFEST_PATH.exists():
        m_json = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        manifest_timing = {e["activation"]: e for e in m_json.get("events", [])}

    print("=" * 134)
    print("  EARTH ONE FLOOD: DYNAMIC RASTER-DRIVEN HELD-OUT VALIDATION & BENCHMARK EVALUATOR")
    print(f"  Protocol: {raw_cfg['version']} | Estimator: average_precision_score | Spatial Block Bootstrap: {block_size}x{block_size} px ({block_size*10}m, B={n_boot})")
    print("=" * 134)
    print(f"Raster Data Directory: {RASTER_DIR}")

    event_records = []
    loaded_rasters = {}

    for act, country, era in HELD_OUT_ACTIVATIONS:
        r = load_raster(act)
        loaded_rasters[act] = r
        ref, rv, pred, obs, weight, tri_f = r["ref"], r["ref_valid"], r["pred"], r["obs"], r["weight"], r["tri_flood"]
        ref_v, pred_v, obs_v, weight_v, tri_v = ref[rv], pred[rv], obs[rv], weight[rv], tri_f[rv]

        n_tile_px = len(ref)
        n_pixels = len(ref_v)
        n_outside_aoi = n_tile_px - n_pixels
        is_pos = (ref_v == 1)
        ref_pos_count = int(np.sum(is_pos))
        full_prev = ref_pos_count / n_pixels if n_pixels > 0 else 0.0

        is_res = (obs_v >= obs_th)
        is_unres = ~is_res
        n_res = int(np.sum(is_res))
        n_unres = int(np.sum(is_unres))

        res_ref_pos = int(np.sum(is_pos & is_res))
        res_prev = res_ref_pos / n_res if n_res > 0 else 0.0
        ref_in_unres = int(np.sum(is_pos & is_unres))

        # Pre-morphology threshold classifier: candidate_score >= det_th inside resolvable domain
        is_pred_pos = (pred_v >= det_th)
        tp = int(np.sum(is_pred_pos & is_pos & is_res))
        fp = int(np.sum(is_pred_pos & (~is_pos) & is_res))
        fn_res = int(np.sum((~is_pred_pos) & is_pos & is_res))
        tn_res = int(np.sum((~is_pred_pos) & (~is_pos) & is_res))

        # Post-morphology operational output: stored tri_state == 1 (after 2x2 morphological opening)
        post_tp = int(np.sum(tri_v & is_pos & is_res))
        post_fp = int(np.sum(tri_v & (~is_pos) & is_res))
        post_fn_res = int(np.sum((~tri_v) & is_pos & is_res))
        post_tn_res = int(np.sum((~tri_v) & (~is_pos) & is_res))

        fn_unres = ref_in_unres
        tn_unres = n_unres - ref_in_unres

        prec = _safe_prec(tp, fp)
        rec = tp / (tp + fn_res) if (tp + fn_res) > 0 else None
        f1 = (2 * prec * rec) / (prec + rec) if (prec is not None and rec is not None and (prec + rec) > 0) else (0.0 if (prec is not None and rec is not None) else None)
        iou = tp / (tp + fp + fn_res) if (tp + fp + fn_res) > 0 else None
        area_bias = (tp + fp) / (tp + fn_res) if (tp + fn_res) > 0 else None
        rel_area_diff_pct = ((tp + fp) - (tp + fn_res)) / (tp + fn_res) * 100.0 if (tp + fn_res) > 0 else None

        post_prec = _safe_prec(post_tp, post_fp)
        post_rec = post_tp / (post_tp + post_fn_res) if (post_tp + post_fn_res) > 0 else None
        post_f1 = (2 * post_prec * post_rec) / (post_prec + post_rec) if (post_prec is not None and post_rec is not None and (post_prec + post_rec) > 0) else (0.0 if (post_prec is not None and post_rec is not None) else None)
        post_iou = post_tp / (post_tp + post_fp + post_fn_res) if (post_tp + post_fp + post_fn_res) > 0 else None
        post_area_bias = (post_tp + post_fp) / (post_tp + post_fn_res) if (post_tp + post_fn_res) > 0 else None
        post_rel_area_diff_pct = ((post_tp + post_fp) - (post_tp + post_fn_res)) / (post_tp + post_fn_res) * 100.0 if (post_tp + post_fn_res) > 0 else None

        unres_frac = n_unres / n_pixels if n_pixels > 0 else 0.0
        withheld_flood_frac = ref_in_unres / ref_pos_count if ref_pos_count > 0 else 0.0
        pr_full = compute_exact_average_precision(ref_v, pred_v, sample_weight=weight_v)
        pr_res = compute_exact_average_precision(ref_v[is_res], pred_v[is_res], sample_weight=weight_v[is_res]) if n_res > 0 else 0.0

        delta_pr = pr_res - pr_full
        sr_full = pr_full / full_prev if full_prev > 0 else 0.0
        sr_res = pr_res / res_prev if res_prev > 0 else 0.0

        boot_ci = compute_fast_block_bootstrap_ci(
            ref, pred, obs, shape=r["shape"], ref_valid=rv, tri_flood=tri_f, det_th=det_th, obs_th=obs_th, n_boot=n_boot, block_size=block_size, seed=seed
        )
        t_info = manifest_timing.get(act, {})

        event_records.append({
            "act": act, "country": country, "era": era,
            "temporal_window_tier": t_info.get("temporal_window_tier", "unknown"),
            "delta_t_signed_hours": t_info.get("delta_t_signed_hours"),
            "delta_t_abs_hours": t_info.get("delta_t_abs_hours"),
            "qualifies_24h": t_info.get("qualifies_24h", True),
            "qualifies_48h": t_info.get("qualifies_48h", True),
            "qualifies_72h": t_info.get("qualifies_72h", True),
            "reference_valid_pixels": n_pixels, "reference_invalid_excluded_pixels": n_outside_aoi,
            "reference_valid_fraction": round(n_pixels / n_tile_px, 4),
            "full_prev": full_prev, "full_prev_ci": boot_ci["full_prev_ci"],
            "pr_full": pr_full, "pr_full_ci": boot_ci["pr_full_ci"], "sr_full": sr_full,
            "n_res": n_res, "res_prev": res_prev, "res_prev_ci": boot_ci["res_prev_ci"],
            "pr_res": pr_res, "pr_res_ci": boot_ci["pr_res_ci"], "sr_res": sr_res,
            "delta_pr": delta_pr, "ci_lo": boot_ci["delta_ci"][0], "ci_hi": boot_ci["delta_ci"][1],
            "delta_ci_convergence": boot_ci["delta_ci_convergence"],
            "valid_spatial_blocks": boot_ci["valid_blocks"],
            "tp": tp, "fp": fp, "fn_res": fn_res, "tn_res": tn_res,
            "post_tp": post_tp, "post_fp": post_fp, "post_fn_res": post_fn_res, "post_tn_res": post_tn_res,
            "fn_unres": fn_unres, "tn_unres": tn_unres,
            "fn_total": fn_res + fn_unres, "tn_total": tn_res + tn_unres,
            "prec": prec, "rec": rec, "f1": f1, "iou": iou, "area_bias": area_bias,
            "rel_area_diff_pct": rel_area_diff_pct,
            "pred_area_km2": round((tp + fp) * 0.0001, 4),
            "ref_res_area_km2": round((tp + fn_res) * 0.0001, 4),
            "post_prec": post_prec, "post_rec": post_rec, "post_f1": post_f1, "post_iou": post_iou,
            "post_area_bias": post_area_bias, "post_rel_area_diff_pct": post_rel_area_diff_pct,
            "post_pred_area_km2": round((post_tp + post_fp) * 0.0001, 4),
            "prec_ci": boot_ci["prec_ci"], "rec_ci": boot_ci["rec_ci"],
            "f1_ci": boot_ci["f1_ci"], "iou_ci": boot_ci["iou_ci"], "bias_ci": boot_ci["bias_ci"],
            "post_prec_ci": boot_ci["post_prec_ci"], "post_rec_ci": boot_ci["post_rec_ci"],
            "post_f1_ci": boot_ci["post_f1_ci"], "post_iou_ci": boot_ci["post_iou_ci"], "post_bias_ci": boot_ci["post_bias_ci"],
            "unresolved_fraction": unres_frac, "unres_frac_ci": boot_ci["unres_frac_ci"],
            "withheld_flood_fraction": withheld_flood_frac, "withheld_flood_frac_ci": boot_ci["withheld_flood_frac_ci"],
            "n_unres": n_unres, "ref_in_unres": ref_in_unres, "ref_pos": ref_pos_count
        })

    # --- TABLE 2a: EVENT RANKING & DUAL SKILL RATIOS ---
    print("\n--- TABLE 2a: EVENT RANKING, PREVALENCE & MEAN EVENT-LEVEL SKILL RATIO (FULL VS RESOLVABLE) ---")
    print(f"{'Activation':<10} {'Country':<15} {'dt(h)':>6} {'FullPrev':<9} {'AP Full':<9} {'EvSR Full':<10} {'Res Pixels':<10} {'ResPrev':<9} {'AP Res':<9} {'EvSR Res':<9} {'Delta AP [95% CI]'}")
    print("-" * 134)
    for e in event_records:
        dt_s = f"{e['delta_t_signed_hours']:>+5.1f}" if e["delta_t_signed_hours"] is not None else "  n/a"
        flag = "" if e["qualifies_72h"] else " (>72h*)"
        ci_str = f"{e['delta_pr']:+.5f} [{e['ci_lo']:+.4f}, {e['ci_hi']:+.4f}]"
        print(f"{e['act']:<10} {e['country']:<15} {dt_s:>6} {e['full_prev']*100:>6.2f}%  {e['pr_full']:<9.5f} {e['sr_full']:>6.2f}x    {e['n_res']:<10} {e['res_prev']*100:>6.2f}%  {e['pr_res']:<9.5f} {e['sr_res']:>6.2f}x  {ci_str}{flag}")
    print("-" * 134)

    macro_full_prev = float(np.mean([e["full_prev"] for e in event_records]))
    macro_full_pr = float(np.mean([e["pr_full"] for e in event_records]))
    macro_sr_full = float(np.mean([e["sr_full"] for e in event_records]))

    cat_full_ref = np.concatenate([loaded_rasters[a]["ref"][loaded_rasters[a]["ref_valid"]] for a, _, _ in HELD_OUT_ACTIVATIONS])
    cat_full_pred = np.concatenate([loaded_rasters[a]["pred"][loaded_rasters[a]["ref_valid"]] for a, _, _ in HELD_OUT_ACTIVATIONS])
    cat_full_w = np.concatenate([loaded_rasters[a]["weight"][loaded_rasters[a]["ref_valid"]] for a, _, _ in HELD_OUT_ACTIVATIONS])
    pooled_full_pr = compute_exact_average_precision(cat_full_ref, cat_full_pred, sample_weight=cat_full_w)
    pooled_full_prev = float(np.mean(cat_full_ref == 1))
    pooled_sr_full = pooled_full_pr / pooled_full_prev if pooled_full_prev > 0 else 0.0

    macro_res_prev = float(np.mean([e["res_prev"] for e in event_records]))
    macro_res_pr = float(np.mean([e["pr_res"] for e in event_records]))
    macro_sr_res = float(np.mean([e["sr_res"] for e in event_records]))

    res_masks_8 = [loaded_rasters[a]["ref_valid"] & (loaded_rasters[a]["obs"] >= obs_th) for a, _, _ in HELD_OUT_ACTIVATIONS]
    cat_res_ref = np.concatenate([loaded_rasters[a]["ref"][m] for (a, _, _), m in zip(HELD_OUT_ACTIVATIONS, res_masks_8)])
    cat_res_pred = np.concatenate([loaded_rasters[a]["pred"][m] for (a, _, _), m in zip(HELD_OUT_ACTIVATIONS, res_masks_8)])
    cat_res_w = np.concatenate([loaded_rasters[a]["weight"][m] for (a, _, _), m in zip(HELD_OUT_ACTIVATIONS, res_masks_8)])
    pooled_res_pr = compute_exact_average_precision(cat_res_ref, cat_res_pred, sample_weight=cat_res_w)
    pooled_res_prev = float(np.mean(cat_res_ref == 1))
    pooled_sr_res = pooled_res_pr / pooled_res_prev if pooled_res_prev > 0 else 0.0
    macro_delta_pr = macro_res_pr - macro_full_pr

    print(f"{'VALIDATION SUMMARY (N=8)':<33} {macro_full_prev*100:>6.2f}%  {macro_full_pr:<9.5f} {macro_sr_full:>6.2f}x (MeanEv) / {pooled_sr_full:>4.2f}x (Pool) | {macro_res_prev*100:>5.2f}%  {macro_res_pr:<9.5f} {macro_sr_res:>6.2f}x (MeanEv) / {pooled_sr_res:>4.2f}x (Pool) | {macro_delta_pr:+.5f}")
    print("Dual Skill Ratios:")
    print(f"  Full Domain:       Macro AP={macro_full_pr:.5f} (MeanEvSR={macro_sr_full:.2f}x; direct AP_mac/mean_prev={macro_full_pr/macro_full_prev:.2f}x) | Pooled AP={pooled_full_pr:.5f}, Prev={pooled_full_prev*100:.2f}% (Pooled SR={pooled_sr_full:.2f}x)")
    print(f"  Resolvable Domain: Macro AP={macro_res_pr:.5f} (MeanEvSR={macro_sr_res:.2f}x; direct AP_mac/mean_prev={macro_res_pr/macro_res_prev:.2f}x) | Pooled AP={pooled_res_pr:.5f}, Prev={pooled_res_prev*100:.2f}% (Pooled SR={pooled_sr_res:.2f}x)")
    print(f"  Relative AP Gain:  Macro {(macro_res_pr - macro_full_pr) / macro_full_pr * 100:+.2f}% | Pooled {(pooled_res_pr - pooled_full_pr) / pooled_full_pr * 100:+.2f}%")

    # Temporal-matching sensitivity cohorts
    acts_24h = [e["act"] for e in event_records if e["qualifies_24h"]]
    acts_48h = [e["act"] for e in event_records if e["qualifies_48h"]]
    acts_72h = [e["act"] for e in event_records if e["qualifies_72h"]]
    acts_all = [e["act"] for e in event_records]
    temporal_cohorts = {}
    print("\n--- TEMPORAL-MATCHING SENSITIVITY WINDOWS (STRICT SAME-ORBIT/PASS S1 RELATIVE TO CEMS REF) ---")
    for label, subset in [("primary_24h", acts_24h), ("sensitivity_48h", acts_48h), ("sensitivity_72h", acts_72h), ("all_8_master", acts_all)]:
        if subset:
            s = _compute_subset_summary(subset, loaded_rasters, det_th=det_th, obs_th=obs_th)
            temporal_cohorts[label] = s
            print(f"  {label:<16} (N={s['n_events']}): MacroAP {s['macro_ap_full']:.5f}->{s['macro_ap_res']:.5f} ({s['relative_macro_gain_pct']:+.1f}%), PoolAP {s['pooled_ap_full']:.5f}->{s['pooled_ap_res']:.5f}, Cov={s['coverage_pct']:.2f}%, FP={s['fp']:,}, Prec={s['precision']*100:.2f}%")

    # CEMS reference-source provenance sensitivity (Major Comment 5)
    provenance_subsets = [
        ("non_sentinel_all_4", ["EMSR357", "EMSR464", "EMSR567", "EMSR286"]),
        ("non_sentinel_date_matched_3", ["EMSR357", "EMSR567", "EMSR286"]),
        ("sentinel_derived_4", ["EMSR348", "EMSR468", "EMSR517", "EMSR445"]),
        ("excl_samepass_s1_517_and_date_mismatch_464", ["EMSR348", "EMSR468", "EMSR357", "EMSR445", "EMSR567", "EMSR286"]),
    ]
    provenance_sensitivity = {}
    print("\n--- CEMS REFERENCE-SOURCE PROVENANCE SENSITIVITY (COMMENT 5) ---")
    for label, subset in provenance_subsets:
        s = _compute_subset_summary(subset, loaded_rasters, det_th=det_th, obs_th=obs_th)
        provenance_sensitivity[label] = s
        print(f"  {label:<44} (N={s['n_events']}): MacroAP {s['macro_ap_full']:.5f}->{s['macro_ap_res']:.5f} ({s['relative_macro_gain_pct']:+.1f}%), PoolAP {s['pooled_ap_full']:.5f}->{s['pooled_ap_res']:.5f}, Prec={s['precision']*100:.2f}%")

    # Evaluate Development Cohort (full confusion counts & block CIs too)
    print("\n--- DEVELOPMENT COHORT (N=3; REFERENCE ONLY) ---")
    dev_records = []
    for act, country in DEV_ACTIVATIONS:
        r = load_raster(act)
        loaded_rasters[act] = r
        ref, rv, pred, obs, weight, tri_f = r["ref"], r["ref_valid"], r["pred"], r["obs"], r["weight"], r["tri_flood"]
        ref_v, pred_v, obs_v, weight_v, tri_v = ref[rv], pred[rv], obs[rv], weight[rv], tri_f[rv]
        n_pixels = len(ref_v)
        is_pos = (ref_v == 1)
        full_prev = int(np.sum(is_pos)) / n_pixels
        is_res = (obs_v >= obs_th)
        n_res = int(np.sum(is_res))
        n_unres = n_pixels - n_res
        res_prev = int(np.sum(is_pos & is_res)) / n_res if n_res > 0 else 0.0

        is_pred_pos = pred_v >= det_th
        tp = int(np.sum(is_pred_pos & is_pos & is_res))
        fp = int(np.sum(is_pred_pos & (~is_pos) & is_res))
        fn_res = int(np.sum((~is_pred_pos) & is_pos & is_res))
        tn_res = int(np.sum((~is_pred_pos) & (~is_pos) & is_res))
        post_tp = int(np.sum(tri_v & is_pos & is_res))
        post_fp = int(np.sum(tri_v & (~is_pos) & is_res))
        post_fn_res = int(np.sum((~tri_v) & is_pos & is_res))
        post_tn_res = int(np.sum((~tri_v) & (~is_pos) & is_res))

        fn_unres = int(np.sum(is_pos & (~is_res)))
        tn_unres = int(np.sum((~is_pos) & (~is_res)))
        tot_dev_pos = int(np.sum(is_pos))

        prec = _safe_prec(tp, fp)
        rec = tp / (tp + fn_res) if (tp + fn_res) > 0 else None
        f1 = (2 * prec * rec) / (prec + rec) if (prec is not None and rec is not None and (prec + rec) > 0) else (0.0 if prec == 0.0 or rec == 0.0 else None)
        iou = tp / (tp + fp + fn_res) if (tp + fp + fn_res) > 0 else None
        area_bias = (tp + fp) / (tp + fn_res) if (tp + fn_res) > 0 else None
        post_prec = _safe_prec(post_tp, post_fp)
        post_rec = post_tp / (post_tp + post_fn_res) if (post_tp + post_fn_res) > 0 else None
        post_f1 = (2 * post_prec * post_rec) / (post_prec + post_rec) if (post_prec is not None and post_rec is not None and (post_prec + post_rec) > 0) else (0.0 if post_prec == 0.0 or post_rec == 0.0 else None)
        post_iou = post_tp / (post_tp + post_fp + post_fn_res) if (post_tp + post_fp + post_fn_res) > 0 else None
        post_area_bias = (post_tp + post_fp) / (post_tp + post_fn_res) if (post_tp + post_fn_res) > 0 else None

        pr_full = compute_exact_average_precision(ref_v, pred_v, sample_weight=weight_v)
        pr_res = compute_exact_average_precision(ref_v[is_res], pred_v[is_res], sample_weight=weight_v[is_res]) if n_res > 0 else 0.0
        delta_pr = pr_res - pr_full
        sr_full = pr_full / full_prev if full_prev > 0 else 0.0
        sr_res = pr_res / res_prev if res_prev > 0 else 0.0

        boot_ci = compute_fast_block_bootstrap_ci(
            ref, pred, obs, shape=r["shape"], ref_valid=rv, tri_flood=tri_f, det_th=det_th, obs_th=obs_th, n_boot=n_boot, block_size=block_size, seed=seed
        )
        ci_str = f"{delta_pr:+.5f} [{boot_ci['delta_ci'][0]:+.4f}, {boot_ci['delta_ci'][1]:+.4f}]"
        print(f"{act:<10} {country:<23} {full_prev*100:>6.2f}%  {pr_full:<9.5f} {sr_full:>6.2f}x    {n_res:<10} {res_prev*100:>6.2f}%  {pr_res:<9.5f} {sr_res:>6.2f}x  {ci_str}")
        dev_records.append({
            "act": act, "country": country,
            "reference_valid_pixels": n_pixels, "n_res": n_res, "n_unres": n_unres,
            "unresolved_fraction": n_unres / n_pixels if n_pixels > 0 else 0.0,
            "unres_frac_ci": boot_ci["unres_frac_ci"],
            "withheld_flood_fraction": fn_unres / tot_dev_pos if tot_dev_pos > 0 else 0.0,
            "withheld_flood_frac_ci": boot_ci["withheld_flood_frac_ci"],
            "full_prev": full_prev, "full_prev_ci": boot_ci["full_prev_ci"],
            "pr_full": pr_full, "pr_full_ci": boot_ci["pr_full_ci"], "sr_full": sr_full,
            "res_prev": res_prev, "res_prev_ci": boot_ci["res_prev_ci"],
            "pr_res": pr_res, "pr_res_ci": boot_ci["pr_res_ci"], "sr_res": sr_res,
            "delta_pr": delta_pr, "ci_lo": boot_ci["delta_ci"][0], "ci_hi": boot_ci["delta_ci"][1],
            "tp": tp, "fp": fp, "fn_res": fn_res, "tn_res": tn_res,
            "post_tp": post_tp, "post_fp": post_fp, "post_fn_res": post_fn_res, "post_tn_res": post_tn_res,
            "fn_unres": fn_unres, "tn_unres": tn_unres,
            "prec": prec, "rec": rec, "f1": f1, "iou": iou, "area_bias": area_bias,
            "prec_ci": boot_ci["prec_ci"], "rec_ci": boot_ci["rec_ci"],
            "f1_ci": boot_ci["f1_ci"], "iou_ci": boot_ci["iou_ci"], "bias_ci": boot_ci["bias_ci"],
            "post_prec": post_prec, "post_rec": post_rec, "post_f1": post_f1, "post_iou": post_iou, "post_area_bias": post_area_bias,
            "post_prec_ci": boot_ci["post_prec_ci"], "post_rec_ci": boot_ci["post_rec_ci"],
            "post_f1_ci": boot_ci["post_f1_ci"], "post_iou_ci": boot_ci["post_iou_ci"], "post_bias_ci": boot_ci["post_bias_ci"],
        })

    dev_macro_full_pr = np.mean([e["pr_full"] for e in dev_records])
    dev_macro_res_pr = np.mean([e["pr_res"] for e in dev_records])
    print(f"{'DEVELOPMENT MEAN (N=3)':<33} {np.mean([e['full_prev'] for e in dev_records])*100:>6.2f}%  {dev_macro_full_pr:<9.5f} {np.mean([e['sr_full'] for e in dev_records]):>6.2f}x (MeanEv) | {np.mean([e['res_prev'] for e in dev_records])*100:>5.2f}%  {dev_macro_res_pr:<9.5f} {np.mean([e['sr_res'] for e in dev_records]):>6.2f}x (MeanEv)")

    # --- TABLE 2b: FULL-DOMAIN TRI-STATE OPERATIONAL CONFUSION MATRICES ---
    print(f"\n--- TABLE 2b: OPERATIONAL TRI-STATE CONFUSION MATRICES (T_det = {det_th:.2f}, O >= {obs_th:.2f}) ---")
    print(f"{'Activation':<10} {'TP':<7} {'FP':<8} {'FN_res':<8} {'TN_res':<9} {'Precision [95% CI]':<26} {'Recall [95% CI]':<22} {'F1-Score':<10} {'IoU':<8} {'Area Bias'}")
    print("-" * 128)
    def _fmt_pct_ci(val, ci):
        if val is None or ci is None:
            return "NA"
        return f"{val*100:>5.2f}% [{ci[0]*100:>4.2f}%, {ci[1]*100:>4.2f}%]"

    for e in event_records:
        p_str = _fmt_pct_ci(e["prec"], e["prec_ci"])
        r_str = _fmt_pct_ci(e["rec"], e["rec_ci"])
        f1_s = f"{e['f1']:.4f}" if e["f1"] is not None else "NA"
        iou_s = f"{e['iou']:.4f}" if e["iou"] is not None else "NA"
        bias_s = f"{e['area_bias']:.2f}x" if e["area_bias"] is not None else "NA"
        print(f"{e['act']:<10} {e['tp']:<7} {e['fp']:<8} {e['fn_res']:<8} {e['tn_res']:<9} {p_str:<26} {r_str:<22} {f1_s:<10} {iou_s:<8} {bias_s}")
    print("-" * 128)

    tot_tp = sum(e["tp"] for e in event_records)
    tot_fp = sum(e["fp"] for e in event_records)
    tot_fn_res = sum(e["fn_res"] for e in event_records)
    tot_tn_res = sum(e["tn_res"] for e in event_records)
    tot_post_tp = sum(e["post_tp"] for e in event_records)
    tot_post_fp = sum(e["post_fp"] for e in event_records)
    tot_post_fn_res = sum(e["post_fn_res"] for e in event_records)
    tot_post_tn_res = sum(e["post_tn_res"] for e in event_records)
    tot_fn_unres = sum(e["fn_unres"] for e in event_records)
    tot_tn_unres = sum(e["tn_unres"] for e in event_records)
    tot_fn = tot_fn_res + tot_fn_unres
    tot_tn = tot_tn_res + tot_tn_unres
    tot_post_fn = tot_post_fn_res + tot_fn_unres
    tot_post_tn = tot_post_tn_res + tot_tn_unres
    tot_unres = sum(e["n_unres"] for e in event_records)
    tot_ref_unres = sum(e["ref_in_unres"] for e in event_records)
    tot_ref_pos = sum(e["ref_pos"] for e in event_records)
    tot_outside_aoi = sum(e["reference_invalid_excluded_pixels"] for e in event_records)

    overall_prec = tot_tp / (tot_tp + tot_fp) if (tot_tp + tot_fp) > 0 else 0.0
    overall_rec = tot_tp / (tot_tp + tot_fn_res) if (tot_tp + tot_fn_res) > 0 else 0.0
    overall_f1 = (2 * overall_prec * overall_rec) / (overall_prec + overall_rec) if (overall_prec + overall_rec) > 0 else 0.0
    overall_iou = tot_tp / (tot_tp + tot_fp + tot_fn_res) if (tot_tp + tot_fp + tot_fn_res) > 0 else 0.0
    overall_res_bias = (tot_tp + tot_fp) / (tot_tp + tot_fn_res) if (tot_tp + tot_fn_res) > 0 else 0.0
    overall_full_bias = (tot_tp + tot_fp) / (tot_tp + tot_fn) if (tot_tp + tot_fn) > 0 else 0.0

    post_prec = tot_post_tp / (tot_post_tp + tot_post_fp) if (tot_post_tp + tot_post_fp) > 0 else 0.0
    post_rec = tot_post_tp / (tot_post_tp + tot_post_fn_res) if (tot_post_tp + tot_post_fn_res) > 0 else 0.0
    post_f1 = (2 * post_prec * post_rec) / (post_prec + post_rec) if (post_prec + post_rec) > 0 else 0.0
    post_iou = tot_post_tp / (tot_post_tp + tot_post_fp + tot_post_fn_res) if (tot_post_tp + tot_post_fp + tot_post_fn_res) > 0 else 0.0
    post_res_bias = (tot_post_tp + tot_post_fp) / (tot_post_tp + tot_post_fn_res) if (tot_post_tp + tot_post_fn_res) > 0 else 0.0
    post_full_bias = (tot_post_tp + tot_post_fp) / (tot_post_tp + tot_post_fn) if (tot_post_tp + tot_post_fn) > 0 else 0.0

    print(f"{'TOTAL Pre-Morph':<10} {tot_tp:<7} {tot_fp:<8} {tot_fn_res:<8} {tot_tn_res:<9} {overall_prec*100:>5.2f}%                    {overall_rec*100:>5.2f}%                 {overall_f1:<10.4f} {overall_iou:<8.4f} {overall_res_bias:>5.2f}x")
    print(f"{'TOTAL Post-Morph':<10} {tot_post_tp:<7} {tot_post_fp:<8} {tot_post_fn_res:<8} {tot_post_tn_res:<9} {post_prec*100:>5.2f}%                    {post_rec*100:>5.2f}%                 {post_f1:<10.4f} {post_iou:<8.4f} {post_res_bias:>5.2f}x")
    print("-" * 128)
    print("\n--- TABLE 2b-POST: POST-MORPHOLOGY OPERATIONAL TRI-STATE OUTPUT (tri_state == 1, 2x2 OPENING) ---")
    print(f"{'Activation':<10} {'TP':<7} {'FP':<8} {'FN_res':<8} {'TN_res':<9} {'Precision':<12} {'Recall':<12} {'F1-Score':<10} {'IoU':<8} {'Area Bias'}")
    print("-" * 105)
    for e in event_records:
        pp_s = f"{e['post_prec']*100:>6.2f}%" if e["post_prec"] is not None else "    NA "
        pr_s = f"{e['post_rec']*100:>6.2f}%" if e["post_rec"] is not None else "    NA "
        pf1_s = f"{e['post_f1']:.4f}" if e["post_f1"] is not None else "NA"
        piou_s = f"{e['post_iou']:.4f}" if e["post_iou"] is not None else "NA"
        pb_s = f"{e['post_area_bias']:.2f}x" if e["post_area_bias"] is not None else "NA"
        print(f"{e['act']:<10} {e['post_tp']:<7} {e['post_fp']:<8} {e['post_fn_res']:<8} {e['post_tn_res']:<9} {pp_s:<12} {pr_s:<12} {pf1_s:<10} {piou_s:<8} {pb_s}")
    print("-" * 105)
    print(f"{'TOTAL':<10} {tot_post_tp:<7} {tot_post_fp:<8} {tot_post_fn_res:<8} {tot_post_tn_res:<9} {post_prec*100:>6.2f}%     {post_rec*100:>6.2f}%     {post_f1:<10.4f} {post_iou:<8.4f} {post_res_bias:>5.2f}x")

    tot_res_all = tot_tp + tot_fp + tot_fn_res + tot_tn_res
    tot_all_px = tot_tp + tot_fp + tot_fn + tot_tn
    res_cov_pct = tot_res_all / tot_all_px * 100.0
    unres_cov_pct = tot_unres / tot_all_px * 100.0

    print("\nRECONCILED RESOLVABLE VS UNRESOLVED TOTALS (STRICTLY INSIDE CEMS AREA OF INTEREST):")
    print(f"  Resolvable Pre-Morphology  (S>={det_th:.2f}): TP={tot_tp:,}, FP={tot_fp:,}, FN_res={tot_fn_res:,}, TN_res={tot_tn_res:,} ({res_cov_pct:.2f}% AOI coverage)")
    print(f"  Resolvable Post-Morphology (tri==1):   TP={tot_post_tp:,}, FP={tot_post_fp:,}, FN_res={tot_post_fn_res:,}, TN_res={tot_post_tn_res:,}")
    print(f"  Unresolved Domain (O < {obs_th:.2f}):         FN_unres={tot_fn_unres:,}, TN_unres={tot_tn_unres:,} (Sum = {tot_unres:,} / {unres_cov_pct:.2f}% AOI coverage)")
    print(f"  Outside CEMS AOI Excluded (NoData):    {tot_outside_aoi:,} px (Tile sum: {tot_all_px + tot_outside_aoi:,})")
    print(f"  Withheld Reference Flood Extent:       {tot_ref_unres:,} / {tot_ref_pos:,} pixels ({tot_ref_unres/tot_ref_pos*100:.2f}%)")
    print(f"  Full-AOI Pre-Morph Reconciled Totals:  TP={tot_tp:,}, FP={tot_fp:,}, FN={tot_fn:,}, TN={tot_tn:,} (Sum = {tot_all_px:,})")

    block_size_sensitivity = compute_pooled_block_size_sensitivity(
        loaded_rasters, [e["act"] for e in event_records], obs_th=obs_th, n_boot=n_boot, seed=seed, block_sizes=(64, 128, 256)
    )
    print("\n--- POOLED SPATIAL BLOCK-SIZE SENSITIVITY (640 m / 1,280 m / 2,560 m) ---")
    for k, bs_row in block_size_sensitivity.items():
        print(
            f"  {k:<6} ({bs_row['valid_spatial_blocks']:>4} AOI blocks): Full AP CI={bs_row['pooled_full_ap_ci_95']} | "
            f"Res AP CI={bs_row['pooled_res_ap_ci_95']} | Delta AP CI={bs_row['pooled_delta_ap_ci_95']}"
        )

    # --- TABLE 5: PRIMARY INDEPENDENT TEMPORAL GENERALIZATION DESIGN ---
    print("\n--- TABLE 5: TEMPORAL GENERALIZATION DESIGN (DUAL SKILL RATIOS) ---")
    modern = [e for e in event_records if e["era"] == "Modern"]
    historical = [e for e in event_records if e["era"] == "Historical"]

    def pooled_metrics_for_subset(sub_records):
        acts = [e["act"] for e in sub_records]
        cf_r = np.concatenate([loaded_rasters[a]["ref"][loaded_rasters[a]["ref_valid"]] for a in acts])
        cf_p = np.concatenate([loaded_rasters[a]["pred"][loaded_rasters[a]["ref_valid"]] for a in acts])
        cf_w = np.concatenate([loaded_rasters[a]["weight"][loaded_rasters[a]["ref_valid"]] for a in acts])
        p_pr_f = compute_exact_average_precision(cf_r, cf_p, sample_weight=cf_w)
        p_prev_f = float(np.mean(cf_r == 1))

        cr_r = np.concatenate([loaded_rasters[a]["ref"][loaded_rasters[a]["ref_valid"] & (loaded_rasters[a]["obs"] >= obs_th)] for a in acts])
        cr_p = np.concatenate([loaded_rasters[a]["pred"][loaded_rasters[a]["ref_valid"] & (loaded_rasters[a]["obs"] >= obs_th)] for a in acts])
        cr_w = np.concatenate([loaded_rasters[a]["weight"][loaded_rasters[a]["ref_valid"] & (loaded_rasters[a]["obs"] >= obs_th)] for a in acts])
        p_pr_r = compute_exact_average_precision(cr_r, cr_p, sample_weight=cr_w)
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

    print(f"{'Cohort':<26} {'N':<3} {'PoolPrev':<9} {'PoolAP':<8} {'MacroAP':<8} {'PoolSR':<8} {'MeanEvSR':<9} {'ResPrev':<8} {'ResPoolAP':<10} {'ResMacAP':<9} {'ResPoolSR':<10} {'ResEvSR':<9} {'MacroGain'}")
    print("-" * 138)
    print(f"{'Modern Era (2020-2022)':<26} {len(modern):<3} {mod_pool_prev_full*100:>5.2f}%    {mod_pool_pr_full:<8.5f} {mod_full_pr:<8.5f} {mod_pool_sr_full:>5.2f}x   {mod_macro_sr_full:>5.2f}x    {mod_pool_prev_res*100:>5.2f}%   {mod_pool_pr_res:<10.5f} {mod_res_pr:<9.5f} {mod_pool_sr_res:>5.2f}x     {mod_macro_sr_res:>5.2f}x   {(mod_res_pr-mod_full_pr)/mod_full_pr*100:+.1f}%")
    print(f"{'Historical Era (2018-2019)':<26} {len(historical):<3} {hist_pool_prev_full*100:>5.2f}%    {hist_pool_pr_full:<8.5f} {hist_full_pr:<8.5f} {hist_pool_sr_full:>5.2f}x   {hist_macro_sr_full:>5.2f}x    {hist_pool_prev_res*100:>5.2f}%   {hist_pool_pr_res:<10.5f} {hist_res_pr:<9.5f} {hist_pool_sr_res:>5.2f}x     {hist_macro_sr_res:>5.2f}x   {(hist_res_pr-hist_full_pr)/hist_full_pr*100:+.1f}%")
    print(f"{'Full Held-Out Cohort':<26} {len(event_records):<3} {pooled_full_prev*100:>5.2f}%    {pooled_full_pr:<8.5f} {macro_full_pr:<8.5f} {pooled_sr_full:>5.2f}x   {macro_sr_full:>5.2f}x    {pooled_res_prev*100:>5.2f}%   {pooled_res_pr:<10.5f} {macro_res_pr:<9.5f} {pooled_sr_res:>5.2f}x     {macro_sr_res:>5.2f}x   {(macro_res_pr-macro_full_pr)/macro_full_pr*100:+.1f}%")

    # --- TABLE 4: REAL-EO MULTI-MODAL BENCHMARK BASELINES (4A), SINGLE-FACTOR & OTSU CONTROLS (4B), LOCO ABLATION (4C) ---
    print(f"\n--- TABLE 4A: REAL-EO MULTI-MODAL BASELINES (LOCAL UTM 10m GRIDS, {tot_all_px:,} PX) ---")
    print("  Source: Planetary Computer Sentinel-1 RTC + Sentinel-2 L2A + GLO-30 DEM + JRC GSW + Live ERA5 hourly climatology")
    print(f"{'Method / Configuration':<44} {'MacroAP':<9} {'PoolAP':<9} {'SR_pool':<9} {'MeanEvSR':<9} {'FP Pixels':<11} {'Area Bias':<10} {'Notes'}")
    print("-" * 138)
    panel_a_json_path = ROOT / "results" / "flood_v1.0" / "panel_a_baselines.json"
    panel_a_summary = []
    if panel_a_json_path.exists():
        with open(panel_a_json_path, "r", encoding="utf-8") as f:
            for m_row in json.load(f).get("methods", []):
                ev_sr = m_row.get("mean_event_skill_ratio", m_row.get("sr_macro", 0.0))
                print(
                    f"{m_row['name']:<44} {m_row['macro_pr_auc']:<9.5f} {m_row['pooled_pr_auc']:<9.5f} "
                    f"{m_row['sr_pool']:>5.2f}x   {ev_sr:>5.2f}x    {m_row['fp_pixels']:<11,} {m_row['area_bias']:>5.2f}x     {m_row['note']}"
                )
                panel_a_summary.append(m_row)

    print(f"\n--- TABLE 4B: MATCHED-COVERAGE SINGLE-FACTOR & OTSU CONTROLS ({tot_all_px:,} -> {tot_res_all:,} PX) ---")
    unres_cand_fp = sum(int(np.sum(loaded_rasters[a]["ref_valid"] & (loaded_rasters[a]["pred"] >= det_th) & (loaded_rasters[a]["ref"] == 0))) for a, _, _ in HELD_OUT_ACTIVATIONS)
    unres_cand_tp = sum(int(np.sum(loaded_rasters[a]["ref_valid"] & (loaded_rasters[a]["pred"] >= det_th) & (loaded_rasters[a]["ref"] == 1))) for a, _, _ in HELD_OUT_ACTIVATIONS)
    unres_area_bias = (unres_cand_tp + unres_cand_fp) / tot_ref_pos
    print(f"  Unconstrained Frozen Benchmark Reference (O >= 0.00): MacroAP={macro_full_pr:.5f}, PoolAP={pooled_full_pr:.5f}, SR_pool={pooled_sr_full:.2f}x, MeanEvSR={macro_sr_full:.2f}x, FP={unres_cand_fp:,}, Bias={unres_area_bias:.2f}x")
    print(f"{'Method / Configuration':<36} {'MacroAP':<9} {'PoolAP':<9} {'SR_pool':<9} {'MeanEvSR':<9} {'Prec':<8} {'Rec':<8} {'FP Pixels':<11} {'Area Bias':<10} {'Notes'}")
    print("-" * 150)

    from scripts.run_loco_ablation import load_all_events, evaluate_configuration
    loco_events = load_all_events()
    rng_cloud = np.random.RandomState(seed + 101)
    cloud_jitter = [ev["opt_valid"] + rng_cloud.uniform(0.0, 1e-5, size=ev["opt_valid"].size) for ev in loco_events]
    panel_b_specs = [
        ("Candidate + Random Retention", None, True, "pred", False, "Uniform per-event matched random control"),
        ("Candidate + Cloud-Coverage Control", lambda ev, cj={e["act"]: j for e, j in zip(loco_events, cloud_jitter)}: cj[ev["act"]], False, "pred", False, "Sentinel-2 clear-sky mask priority (opt_valid) at matched coverage"),
        ("Candidate + Model Confidence (|S-0.20|)", lambda ev: np.abs(ev["pred"] - det_th), False, "pred", False, "Decision-margin confidence ranking around T_det=0.20"),
        ("Candidate + Geometric Relief Mask", lambda ev: ev["geom"], False, "pred", False, "SAR layover / shadow mask only (G_geom)"),
        ("Candidate + Slope-Only Filter", lambda ev: ev["slope"], False, "pred", False, "DEM slope gate only (T_terrain)"),
        ("Candidate + Permanent Water Mask", lambda ev: ev["water"], False, "pred", False, "Intertidal / permanent water only (W_water)"),
        ("Candidate + Scale Degradation Mask", lambda ev: ev["scale"], False, "pred", False, "Sub-pixel scale filter only (S_scale)"),
        ("Candidate + Validity Mask Only", lambda ev: ev["valid"], False, "pred", False, "Telemetry & cloud validity only (D_validity)"),
        ("Candidate + Score Top-k Ranking", lambda ev: ev["pred"], False, "pred", False, "Unmodified candidate score top-k thresholding"),
        ("Otsu Score Top-k Retention", lambda ev: ev["otsu_score"], False, "otsu_score", True, "Matched pixel count ranked by S1 Otsu score"),
        ("Otsu + Observability Mask (O>=0.50)", None, False, "otsu_score", True, "S1 Otsu evaluated on exact O >= 0.50 mask"),
        ("Full Observability Engine", lambda ev: ev["obs_full"], False, "pred", False, "Complete five-factor physical gates (O >= 0.50)"),
    ]
    panel_b_summary = []
    for name, fn, is_rand, sc_key, use_otsu_bin, note in panel_b_specs:
        res_b = evaluate_configuration(
            loco_events, fn, is_random=is_rand, seed=seed, score_key=sc_key, det_th=det_th, obs_th=obs_th, use_otsu_binary=use_otsu_bin
        )
        print(
            f"{name:<36} {res_b['macro_pr_auc']:<9.5f} {res_b['pooled_pr_auc']:<9.5f} {res_b['pooled_skill_ratio']:>5.2f}x   "
            f"{res_b['macro_skill_ratio']:>5.2f}x    {res_b['precision']*100:>5.2f}%  {res_b['recall']*100:>5.2f}%  "
            f"{res_b['false_positive_pixels']:<11,} {res_b['area_bias']:>5.2f}x     {note}"
        )
        panel_b_summary.append({
            "name": name,
            "macro_pr_auc": round(res_b["macro_pr_auc"], 5),
            "pooled_pr_auc": round(res_b["pooled_pr_auc"], 5),
            "pr_auc": round(res_b["macro_pr_auc"], 5),
            "pooled_prevalence": round(res_b["pooled_prevalence"], 5),
            "sr_pool": round(res_b["pooled_skill_ratio"], 2),
            "sr_macro": round(res_b["macro_skill_ratio"], 2),
            "mean_event_skill_ratio": round(res_b["macro_skill_ratio"], 2),
            "precision": round(res_b["precision"], 4),
            "recall": round(res_b["recall"], 4),
            "fp_pixels": res_b["false_positive_pixels"],
            "tp_pixels": res_b["true_positive_pixels"],
            "fn_pixels": res_b["false_negative_pixels"],
            "area_bias": round(res_b["area_bias"], 2),
            "note": note,
        })

    print("\nPanel C: Leave-One-Observability-Component-Out Dynamic Ablation:")
    print(f"{'Ablated Configuration':<38} {'MacroAP':<9} {'PoolAP':<9} {'SR_pool':<9} {'MeanEvSR':<9} {'FP Pixels':<11} {'FP Inflation vs Full Engine'}")
    print("-" * 138)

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

    import subprocess
    try:
        eval_commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    except Exception:
        eval_commit = "unknown"
    ext_prov = json.loads(MANIFEST_PATH.read_text(encoding="utf-8")).get("provenance_stages", {}) if MANIFEST_PATH.exists() else {}

    # Save Authoritative JSON Summary
    summary = {
        "protocol_version": raw_cfg["version"],
        "operative_config_sha256": cfg_sha256,
        "provenance": {
            "sensor_stack_extraction_commit": (ext_prov.get("1_sensor_stack_extraction") or {}).get("commit"),
            "cems_source_vectors_commit": (ext_prov.get("2_cems_source_vectors") or {}).get("commit"),
            "reference_mask_refresh_commit": (ext_prov.get("3_reference_mask_refresh") or {}).get("commit_at_refresh"),
            "eo_tensors_verified_identical": (ext_prov.get("3_reference_mask_refresh") or {}).get("eo_tensors_verified_identical"),
            "evaluation_git_commit": eval_commit,
            "operative_config_sha256": cfg_sha256,
        },
        "pr_auc_estimator": "sklearn.metrics.average_precision_score",
        "bootstrap_replicates": n_boot,
        "held_out_cohort_size": len(event_records),
        "reference_validity_policy": "M_ref_valid = areaOfInterestA ∩ imageFootprintA ∩ (~NotAnalysed); flood-only observedEventA (5-Flood)",
        "total_held_out_pixels": tot_all_px,
        "total_tile_pixels": tot_all_px + tot_outside_aoi,
        "reference_invalid_excluded_pixels": tot_outside_aoi,
        "block_size_sensitivity": block_size_sensitivity,
        "temporal_matching_sensitivity": temporal_cohorts,
        "provenance_sensitivity": provenance_sensitivity,
        "table_2a_events": event_records,
        "dev_cohort_events": dev_records,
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
                "pixel_coverage_pct": round(res_cov_pct, 2),
                "post_morphology_tri_state": {
                    "tp": tot_post_tp,
                    "fp": tot_post_fp,
                    "fn_res": tot_post_fn_res,
                    "tn_res": tot_post_tn_res,
                    "precision": post_prec,
                    "recall": post_rec,
                    "f1": post_f1,
                    "iou": post_iou,
                    "area_bias": post_res_bias,
                },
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
                "post_morph_tp": tot_post_tp,
                "post_morph_fp": tot_post_fp,
                "post_morph_fn": tot_post_fn,
                "post_morph_tn": tot_post_tn,
                "post_morph_area_bias": post_full_bias,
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
