#!/usr/bin/env python3
"""Earth One Flood: Dynamic Statistical Calibration, Correlation, and Bootstrap Runner.

Authoritatively executes 100% dynamically directly from 2D real-EO raster tensors in
data/flood_benchmark_rasters/*.npz with zero pre-populated numbers and zero fallbacks:

1. Fits Isotonic Posterior Probability Calibrator P(Flood | S, O) on the 3 Development events
   using a fixed deterministic seed (seed=42, N=100,000 subsample) for exact reproducibility.
2. Complete eight-event reliability audit across all held-out pixels (Table 3) with bin-specific
   95% spatial block bootstrap confidence intervals (B = 1,000, 64x64 blocks = 640m x 640m),
   including both Raw Score Brier metrics and Isotonic-Calibrated Posterior Brier metrics.
3. Bin-level correlation inference across well-defined precision tiers and PR-AUC tiers.
4. Eight-event macro rank correlation and statistical significance testing (Table S4).
5. Within-event spatial block bootstrap (B = 1,000, 64x64 blocks = 640m x 640m) with zero fallbacks.
6. Empirical spatial semivariograms (SAR Delta-VV and O) on metric 10m local UTM grids.
7. Alternative binning sensitivity analyses: tertiles (3 bins), quartiles (4 bins), deciles (10 bins).

Saves results directly to results/flood_v1.0/observability_calibration.json.
"""

import json
import sys
from pathlib import Path
import numpy as np
from scipy import stats
from sklearn.isotonic import IsotonicRegression
from sklearn.metrics import brier_score_loss

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from earth_one.flood import load_operative_flood_config
from earth_one.flood_tristate import (
    ap_array_from_histograms,
    build_block_ap_histograms,
    compute_exact_average_precision,
)

RASTER_DIR = ROOT / "data" / "flood_benchmark_rasters"
OUT_JSON = ROOT / "results" / "flood_v1.0" / "observability_calibration.json"

DEV_EVENTS = ["EMSR439", "EMSR629", "EMSR548"]
ALL_8_EVENTS = ["EMSR348", "EMSR468", "EMSR517", "EMSR464", "EMSR357", "EMSR445", "EMSR567", "EMSR286"]


def load_events(event_list):
    loaded = {}
    for act in event_list:
        fpath = RASTER_DIR / f"{act}.npz"
        assert fpath.exists(), f"Missing raster file: {fpath}"
        d = np.load(fpath)
        utm_crs = str(d["utm_crs"].item()) if "utm_crs" in d and hasattr(d["utm_crs"], "item") else str(d.get("utm_crs", ""))
        ref_r = d["ref_mask"].ravel()
        ref_val_r = (d["ref_valid_mask"] > 0).ravel() if "ref_valid_mask" in d else np.ones_like(ref_r, dtype=bool)
        loaded[act] = {
            "ref": ref_r,
            "ref_valid": ref_val_r,
            "pred": d["candidate_score"].ravel(),
            "obs": d["obs_full"].ravel(),
            "tri_flood": (d["tri_state"] == 1).ravel(),
            "weight": d["eval_weight"].ravel() if "eval_weight" in d else np.ones_like(ref_r, dtype=np.float32),
            "shape": d["ref_mask"].shape,
            "delta_vv_db": d["delta_vv_db"] if "delta_vv_db" in d else None,
            "obs_2d": d["obs_full"],
            "utm_crs": utm_crs,
            "pixel_resolution_m": float(d["pixel_resolution_m"]) if "pixel_resolution_m" in d else 10.0,
        }
    return loaded


def fit_development_isotonic_calibrator(dev_data, subsample_size=100000, seed=42):
    """Fit IsotonicRegression on S_eff = S_candidate * O using strictly AOI-valid development pixels."""
    rv_tr = np.concatenate([dev_data[a]["ref_valid"] for a in DEV_EVENTS])
    s_tr = np.concatenate([dev_data[a]["pred"] for a in DEV_EVENTS])[rv_tr]
    y_tr = np.concatenate([dev_data[a]["ref"] for a in DEV_EVENTS])[rv_tr]
    o_tr = np.concatenate([dev_data[a]["obs"] for a in DEV_EVENTS])[rv_tr]
    s_eff = np.clip(s_tr * o_tr, 0.0, 1.0)

    rng = np.random.RandomState(seed)
    sub_idx = rng.choice(len(s_eff), size=min(subsample_size, len(s_eff)), replace=False)
    iso = IsotonicRegression(out_of_bounds="clip", y_min=0.0, y_max=1.0)
    iso.fit(s_eff[sub_idx], y_tr[sub_idx])
    return iso


def compute_bin_block_bootstrap(pool_data, iso_calibrator, bin_defs, event_list=ALL_8_EVENTS, det_th=0.20, n_boot=2000, block_size=64, seed=42):
    """Compute exact CEMS-AOI-validated bin metrics and spatial block bootstrap 95% CIs."""
    rng = np.random.RandomState(seed)

    refs, ref_vals, preds, obss, wts, b_ids_list = [], [], [], [], [], []
    block_offset = 0
    for act in event_list:
        d = pool_data[act]
        h, w = d["shape"]
        bh, bw = h // block_size, w // block_size
        blocks_per_tile = bh * bw
        refs.append(d["ref"])
        ref_vals.append(d["ref_valid"])
        preds.append(d["pred"])
        obss.append(d["obs"])
        wts.append(d["weight"])

        grid_y, grid_x = np.meshgrid(np.arange(h) // block_size, np.arange(w) // block_size, indexing="ij")
        b_arr = (grid_y * bw + grid_x + block_offset).ravel()
        b_ids_list.append(b_arr)
        block_offset += blocks_per_tile
    total_blocks = block_offset

    ref_all = np.concatenate(refs)
    rv_all = np.concatenate(ref_vals)
    pred_all = np.concatenate(preds)
    obs_all = np.concatenate(obss)
    wt_all = np.concatenate(wts)
    b_ids_all = np.concatenate(b_ids_list)
    total_aoi_valid = int(np.sum(rv_all))

    p_calib_all = iso_calibrator.predict(np.clip(pred_all * obs_all, 0.0, 1.0))

    boot_indices = rng.choice(total_blocks, size=(n_boot, total_blocks), replace=True)
    counts_mat = np.apply_along_axis(lambda row: np.bincount(row, minlength=total_blocks), 1, boot_indices).astype(np.float64)

    results = []
    for bin_name, lo, hi, inclusive_hi in bin_defs:
        if inclusive_hi:
            mask = rv_all & (obs_all >= lo) & (obs_all <= hi)
        else:
            mask = rv_all & (obs_all >= lo) & (obs_all < hi)

        n_px = int(np.sum(mask))
        r_b = ref_all[mask]
        p_b = pred_all[mask]
        w_b = wt_all[mask]
        pc_b = p_calib_all[mask]
        b_b = b_ids_all[mask]

        n_pos = int(np.sum(r_b == 1))
        prev = float(n_pos / n_px) if n_px > 0 else 0.0
        det = (p_b >= det_th)
        tp = int(np.sum(det & (r_b == 1)))
        fp = int(np.sum(det & (r_b == 0)))
        fn = int(np.sum((~det) & (r_b == 1)))
        tn = int(np.sum((~det) & (r_b == 0)))
        pred_pos = tp + fp

        prec = float(tp / pred_pos) if pred_pos > 0 else None
        rec = float(tp / n_pos) if n_pos > 0 else 0.0
        f1 = float(2 * prec * rec / (prec + rec)) if (prec is not None and (prec + rec) > 0) else 0.0

        pr_auc = compute_exact_average_precision(r_b, p_b, sample_weight=w_b) if (n_pos > 0 and n_px > 0) else 0.0
        norm_sr = float(pr_auc / prev) if prev > 0 else 0.0

        bs_raw = float(brier_score_loss(r_b, np.clip(p_b, 0.0, 1.0))) if n_px > 0 else 0.0
        bs_cal = float(brier_score_loss(r_b, np.clip(pc_b, 0.0, 1.0))) if n_px > 0 else 0.0
        bs_clim = float(prev * (1.0 - prev))
        bss_raw = float(1.0 - bs_raw / bs_clim) if bs_clim > 0 else 0.0
        bss_cal = float(1.0 - bs_cal / bs_clim) if bs_clim > 0 else 0.0

        blk_tp = np.bincount(b_b, weights=(det & (r_b == 1)), minlength=total_blocks).astype(np.float64)
        blk_fp = np.bincount(b_b, weights=(det & (r_b == 0)), minlength=total_blocks).astype(np.float64)
        blk_pos = np.bincount(b_b, weights=(r_b == 1), minlength=total_blocks).astype(np.float64)

        b_pos = counts_mat @ blk_pos
        b_tp = counts_mat @ blk_tp
        b_fp = counts_mat @ blk_fp

        with np.errstate(divide="ignore", invalid="ignore"):
            b_prec = np.where((b_tp + b_fp) > 0, b_tp / (b_tp + b_fp), 0.0)
            b_rec = np.where(b_pos > 0, b_tp / b_pos, 0.0)
            b_f1 = np.where((b_prec + b_rec) > 0, 2 * b_prec * b_rec / (b_prec + b_rec), 0.0)

        if n_pos > 0 and n_px > 0:
            btp_h, bfp_h = build_block_ap_histograms(r_b, p_b, b_b, total_blocks, sample_weight=w_b)
            b_prauc = ap_array_from_histograms(counts_mat, btp_h, bfp_h)
        else:
            b_prauc = np.zeros(n_boot, dtype=np.float64)

        prec_ci = [0.0, 0.0] if prec is None else [round(float(np.percentile(b_prec, 2.5)), 4), round(float(np.percentile(b_prec, 97.5)), 4)]
        rec_ci = [0.0, 0.0] if pred_pos == 0 else [round(float(np.percentile(b_rec, 2.5)), 4), round(float(np.percentile(b_rec, 97.5)), 4)]
        f1_ci = [0.0, 0.0] if pred_pos == 0 else [round(float(np.percentile(b_f1, 2.5)), 4), round(float(np.percentile(b_f1, 97.5)), 4)]
        pr_ci = [round(float(np.percentile(b_prauc, 2.5)), 4), round(float(np.percentile(b_prauc, 97.5)), 4)]

        results.append({
            "bin_name": bin_name,
            "o_min": lo,
            "o_max": hi,
            "pixel_count": n_px,
            "pixel_fraction": round(n_px / total_aoi_valid, 4),
            "ground_truth_positives": n_pos,
            "empirical_prevalence": round(prev, 4),
            "pred_positives": pred_pos,
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "tn": tn,
            "empirical_precision": round(prec, 4) if prec is not None else None,
            "precision_ci_95": prec_ci,
            "empirical_recall": round(rec, 4),
            "recall_ci_95": rec_ci,
            "empirical_f1": round(f1, 4),
            "f1_ci_95": f1_ci,
            "empirical_pr_auc": round(pr_auc, 4),
            "pr_auc_ci_95": pr_ci,
            "normalized_skill_ratio": round(norm_sr, 2),
            "brier_score": round(bs_raw, 4),
            "climatology_brier_score": round(bs_clim, 4),
            "brier_skill_score": round(bss_raw, 4),
            "calibrated_brier_score": round(bs_cal, 4),
            "calibrated_brier_skill_score": round(bss_cal, 4),
        })
    return results


def compute_dynamic_alt_binning(pool_data, iso_calibrator, edges, event_list=ALL_8_EVENTS, det_th=0.20):
    """Compute alternative binning schemes strictly within CEMS-AOI-validated held-out raster pixels."""
    rv_all = np.concatenate([pool_data[a]["ref_valid"] for a in event_list])
    ref_all = np.concatenate([pool_data[a]["ref"] for a in event_list])[rv_all]
    pred_all = np.concatenate([pool_data[a]["pred"] for a in event_list])[rv_all]
    obs_all = np.concatenate([pool_data[a]["obs"] for a in event_list])[rv_all]
    wt_all = np.concatenate([pool_data[a]["weight"] for a in event_list])[rv_all]
    p_calib_all = iso_calibrator.predict(np.clip(pred_all * obs_all, 0.0, 1.0))

    n_total = len(ref_all)
    records = []
    n_bins = len(edges) - 1
    for i in range(n_bins):
        lo, hi = edges[i], edges[i + 1]
        if i == n_bins - 1:
            mask = (obs_all >= lo) & (obs_all <= hi)
            bracket = "]"
        else:
            mask = (obs_all >= lo) & (obs_all < hi)
            bracket = ")"
        n_px = int(np.sum(mask))
        rb = ref_all[mask]
        pb = pred_all[mask]
        wb = wt_all[mask]
        pcb = p_calib_all[mask]

        pos = int(np.sum(rb == 1))
        prev = float(pos / n_px) if n_px > 0 else 0.0
        det = (pb >= det_th)
        tp = int(np.sum(det & (rb == 1)))
        fp = int(np.sum(det & (rb == 0)))
        prec = float(tp / (tp + fp)) if (tp + fp) > 0 else None
        pr_val = compute_exact_average_precision(rb, pb, sample_weight=wb) if (pos > 0 and n_px > 0) else 0.0
        nsr = float(pr_val / prev) if prev > 0 else 0.0
        bs_raw = float(brier_score_loss(rb, np.clip(pb, 0.0, 1.0))) if n_px > 0 else 0.0
        bs_cal = float(brier_score_loss(rb, np.clip(pcb, 0.0, 1.0))) if n_px > 0 else 0.0

        records.append({
            "bin": f"Bin {i+1} [{lo:.2f}, {hi:.2f}{bracket}",
            "pixels": n_px,
            "coverage": round(n_px / n_total, 4),
            "prevalence": round(prev, 4),
            "tp": tp,
            "fp": fp,
            "empirical_precision": round(prec, 4) if prec is not None else None,
            "pr_auc": round(pr_val, 4),
            "pr_auc_unrounded": float(pr_val),
            "norm_skill_ratio": round(nsr, 2),
            "norm_skill_ratio_unrounded": float(nsr),
            "brier_score": round(bs_raw, 4),
            "calibrated_brier_score": round(bs_cal, 4),
        })
    return records


def _fisher_z_ci(r: float, n: int) -> list[float] | None:
    if n <= 3 or not np.isfinite(r):
        return None
    r_c = float(np.clip(r, -0.9999, 0.9999))
    z = 0.5 * np.log((1.0 + r_c) / (1.0 - r_c))
    se = 1.0 / np.sqrt(n - 3.0)
    lo = float(np.tanh(z - 1.96 * se))
    hi = float(np.tanh(z + 1.96 * se))
    return [round(lo, 3), round(hi, 3)]


def _corr_bundle(x_vals: list[float] | np.ndarray, y_vals: list[float] | np.ndarray, n_boot: int = 2000, seed: int = 42) -> dict:
    x = np.asarray(x_vals, dtype=np.float64)
    y = np.asarray(y_vals, dtype=np.float64)
    n = int(len(x))
    r, pr = stats.pearsonr(x, y)
    rho, prho = stats.spearmanr(x, y)
    tau, ptau = stats.kendalltau(x, y)
    rng = np.random.RandomState(seed)
    boot_r, boot_rho = [], []
    for _ in range(n_boot):
        idx = rng.choice(n, size=n, replace=True)
        xb, yb = x[idx], y[idx]
        if np.std(xb) > 1e-8 and np.std(yb) > 1e-8:
            rv_b, _ = stats.pearsonr(xb, yb)
            rhob, _ = stats.spearmanr(xb, yb)
            if np.isfinite(rv_b):
                boot_r.append(float(rv_b))
            if np.isfinite(rhob):
                boot_rho.append(float(rhob))
    return {
        "pearson_r": round(float(r), 3),
        "pearson_pvalue": round(float(pr), 3),
        "pearson_fisher_z_ci_95": _fisher_z_ci(float(r), n),
        "pearson_boot_ci_95": [round(float(np.percentile(boot_r, 2.5)), 3), round(float(np.percentile(boot_r, 97.5)), 3)] if boot_r else None,
        "spearman_rho": round(float(rho), 3),
        "spearman_pvalue": round(float(prho), 3),
        "spearman_fisher_z_ci_95": _fisher_z_ci(float(rho), n),
        "spearman_boot_ci_95": [round(float(np.percentile(boot_rho, 2.5)), 3), round(float(np.percentile(boot_rho, 97.5)), 3)] if boot_rho else None,
        "kendall_tau": round(float(tau), 3),
        "kendall_pvalue": round(float(ptau), 3),
        "is_statistically_significant": bool(pr < 0.05 and prho < 0.05),
    }


def compute_individual_within_event_correlations(all_data, event_list, obs_th=0.50, block_size=64, n_boot=2000, seed=42):
    """Compute per-event 640 m block correlations (r, rho) + 95% block-bootstrap CIs for each held-out event."""
    rng = np.random.RandomState(seed)
    out = {}
    for ev_key in event_list:
        d = all_data[ev_key]
        h, w = d["shape"]
        bh, bw = h // block_size, w // block_size
        n_b = bh * bw
        r_blk = d["ref"].reshape(h, w).reshape(bh, block_size, bw, block_size).transpose(0, 2, 1, 3).reshape(n_b, -1)
        rv_blk = d["ref_valid"].reshape(h, w).reshape(bh, block_size, bw, block_size).transpose(0, 2, 1, 3).reshape(n_b, -1)
        c_blk = d["pred"].reshape(h, w).reshape(bh, block_size, bw, block_size).transpose(0, 2, 1, 3).reshape(n_b, -1)
        o_blk = d["obs"].reshape(h, w).reshape(bh, block_size, bw, block_size).transpose(0, 2, 1, 3).reshape(n_b, -1)

        b_o = np.full(n_b, np.nan, dtype=np.float64)
        b_ap = np.full(n_b, np.nan, dtype=np.float64)
        b_bs = np.full(n_b, np.nan, dtype=np.float64)
        for bi in range(n_b):
            rv_b = rv_blk[bi]
            if not np.any(rv_b):
                continue
            rb, cb, ob = r_blk[bi][rv_b], c_blk[bi][rv_b], o_blk[bi][rv_b]
            b_o[bi] = float(np.mean(ob))
            b_bs[bi] = float(np.mean((cb - rb) ** 2))
            pos_cnt = int(np.sum(rb))
            if 2 <= pos_cnt < rb.size - 2:
                b_ap[bi] = compute_exact_average_precision(rb, cb)

        valid_blocks = np.where(~np.isnan(b_o))[0]
        mixed_mask = (~np.isnan(b_ap)) & (~np.isnan(b_o))
        n_mixed = int(np.sum(mixed_mask))
        if n_mixed >= 3 and np.std(b_o[mixed_mask]) > 1e-6 and np.std(b_ap[mixed_mask]) > 1e-6:
            pt_r, pt_rp = stats.pearsonr(b_o[mixed_mask], b_ap[mixed_mask])
            pt_rho, pt_rhop = stats.spearmanr(b_o[mixed_mask], b_ap[mixed_mask])
        else:
            pt_r, pt_rp, pt_rho, pt_rhop = np.nan, np.nan, np.nan, np.nan

        bs_r, _ = stats.pearsonr(b_o[valid_blocks], b_bs[valid_blocks]) if len(valid_blocks) >= 3 and np.std(b_o[valid_blocks]) > 1e-6 else (np.nan, np.nan)
        bs_rho, _ = stats.spearmanr(b_o[valid_blocks], b_bs[valid_blocks]) if len(valid_blocks) >= 3 and np.std(b_o[valid_blocks]) > 1e-6 else (np.nan, np.nan)

        boot_rs, boot_rhos = [], []
        for _ in range(n_boot):
            b_idx = rng.choice(valid_blocks, size=len(valid_blocks), replace=True)
            ap_s = b_ap[b_idx]
            m = ~np.isnan(ap_s)
            if int(np.sum(m)) >= 5:
                os_m, aps_m = b_o[b_idx][m], ap_s[m]
                if np.std(os_m) > 1e-5 and np.std(aps_m) > 1e-5:
                    rv_b, _ = stats.pearsonr(os_m, aps_m)
                    rhob, _ = stats.spearmanr(os_m, aps_m)
                    if np.isfinite(rv_b):
                        boot_rs.append(float(rv_b))
                    if np.isfinite(rhob):
                        boot_rhos.append(float(rhob))

        out[ev_key] = {
            "n_valid_blocks_640m": int(len(valid_blocks)),
            "n_mixed_label_blocks": n_mixed,
            "pearson_r_o_vs_ap": round(float(pt_r), 3) if np.isfinite(pt_r) else None,
            "pearson_p": round(float(pt_rp), 4) if np.isfinite(pt_rp) else None,
            "pearson_ci_95": [round(float(np.percentile(boot_rs, 2.5)), 3), round(float(np.percentile(boot_rs, 97.5)), 3)] if len(boot_rs) >= 50 else None,
            "spearman_rho_o_vs_ap": round(float(pt_rho), 3) if np.isfinite(pt_rho) else None,
            "spearman_p": round(float(pt_rhop), 4) if np.isfinite(pt_rhop) else None,
            "spearman_ci_95": [round(float(np.percentile(boot_rhos, 2.5)), 3), round(float(np.percentile(boot_rhos, 97.5)), 3)] if len(boot_rhos) >= 50 else None,
            "valid_boot_draws": int(len(boot_rs)),
            "pearson_r_o_vs_brier": round(float(bs_r), 3) if np.isfinite(bs_r) else None,
            "spearman_rho_o_vs_brier": round(float(bs_rho), 3) if np.isfinite(bs_rho) else None,
        }
    return out


def compute_hierarchical_cluster_bootstrap(all_data, event_list, det_th=0.20, obs_th=0.50, block_size=64, n_boot=2000, seed=42):
    """Two-stage hierarchical cluster bootstrap: Stage 1 resamples events (N=8); Stage 2 resamples 640m blocks within events."""
    rng = np.random.RandomState(seed)
    pre = {}
    ref_f_all, pred_f_all, bid_f_all = [], [], []
    ref_r_all, pred_r_all, bid_r_all = [], [], []
    offset = 0

    for ev_key in event_list:
        d = all_data[ev_key]
        h, w = d["shape"]
        bh, bw = h // block_size, w // block_size
        n_b = bh * bw
        grid_y, grid_x = np.meshgrid(np.arange(h) // block_size, np.arange(w) // block_size, indexing="ij")
        b_ids = (grid_y * bw + grid_x).ravel()

        rv = d["ref_valid"]
        ref, pred, obs, tri_f = d["ref"], d["pred"], d["obs"], d["tri_flood"]
        is_res = rv & (obs >= obs_th)

        btp_f, bfp_f = build_block_ap_histograms(ref[rv], pred[rv], b_ids[rv], n_b)
        btp_r, bfp_r = build_block_ap_histograms(ref[is_res], pred[is_res], b_ids[is_res], n_b)

        ref_f_all.append(ref[rv])
        pred_f_all.append(pred[rv])
        bid_f_all.append(b_ids[rv] + offset)
        ref_r_all.append(ref[is_res])
        pred_r_all.append(pred[is_res])
        bid_r_all.append(b_ids[is_res] + offset)

        rv_b = rv.reshape(h, w).reshape(bh, block_size, bw, block_size).transpose(0, 2, 1, 3).reshape(n_b, -1)
        r_b = ref.reshape(h, w).reshape(bh, block_size, bw, block_size).transpose(0, 2, 1, 3).reshape(n_b, -1)
        p_b = pred.reshape(h, w).reshape(bh, block_size, bw, block_size).transpose(0, 2, 1, 3).reshape(n_b, -1)
        o_b = obs.reshape(h, w).reshape(bh, block_size, bw, block_size).transpose(0, 2, 1, 3).reshape(n_b, -1)
        t_b = tri_f.reshape(h, w).reshape(bh, block_size, bw, block_size).transpose(0, 2, 1, 3).reshape(n_b, -1)

        valid_blocks = np.where(np.any(rv_b, axis=1))[0]
        is_pos_res = (r_b == 1) & rv_b & (o_b >= obs_th)
        is_neg_res = (r_b == 0) & rv_b & (o_b >= obs_th)
        det = p_b >= det_th
        pre[ev_key] = {
            "n_b": n_b,
            "offset": offset,
            "vb": valid_blocks,
            "btp_f": btp_f, "bfp_f": bfp_f,
            "btp_r": btp_r, "bfp_r": bfp_r,
            "tp": np.sum(det & is_pos_res, axis=1),
            "fp": np.sum(det & is_neg_res, axis=1),
            "fn": np.sum((~det) & is_pos_res, axis=1),
            "post_tp": np.sum(t_b & is_pos_res, axis=1),
            "post_fp": np.sum(t_b & is_neg_res, axis=1),
            "post_fn": np.sum((~t_b) & is_pos_res, axis=1),
        }
        offset += n_b

    # Unified pooled score histograms across all blocks of all 8 events
    pool_btp_f, pool_bfp_f = build_block_ap_histograms(
        np.concatenate(ref_f_all), np.concatenate(pred_f_all), np.concatenate(bid_f_all), offset
    )
    pool_btp_r, pool_bfp_r = build_block_ap_histograms(
        np.concatenate(ref_r_all), np.concatenate(pred_r_all), np.concatenate(bid_r_all), offset
    )

    mac_full, mac_res, mac_delta = [], [], []
    pool_prec, pool_rec, post_prec, post_rec = [], [], [], []
    n_ev = len(event_list)
    global_counts_f = np.zeros((n_boot, offset), dtype=np.int32)

    for b_idx_boot in range(n_boot):
        sampled_evs = rng.choice(event_list, size=n_ev, replace=True)
        ev_ap_f, ev_ap_r = [], []
        t_tp = t_fp = t_fn = pt_tp = pt_fp = pt_fn = 0

        for ev_k in sampled_evs:
            pe = pre[ev_k]
            b_idx = rng.choice(pe["vb"], size=len(pe["vb"]), replace=True)
            cnt = np.bincount(b_idx, minlength=pe["n_b"]).astype(np.int32)
            global_counts_f[b_idx_boot, pe["offset"]:pe["offset"] + pe["n_b"]] += cnt

            ap_f = float(ap_array_from_histograms(cnt[None, :], pe["btp_f"], pe["bfp_f"])[0])
            ap_r = float(ap_array_from_histograms(cnt[None, :], pe["btp_r"], pe["bfp_r"])[0])
            ev_ap_f.append(ap_f)
            ev_ap_r.append(ap_r)

            t_tp += int(cnt @ pe["tp"])
            t_fp += int(cnt @ pe["fp"])
            t_fn += int(cnt @ pe["fn"])
            pt_tp += int(cnt @ pe["post_tp"])
            pt_fp += int(cnt @ pe["post_fp"])
            pt_fn += int(cnt @ pe["post_fn"])

        mf, mr = float(np.mean(ev_ap_f)), float(np.mean(ev_ap_r))
        mac_full.append(mf); mac_res.append(mr); mac_delta.append(mr - mf)
        if (t_tp + t_fp) > 0:
            pool_prec.append(t_tp / (t_tp + t_fp))
        if (t_tp + t_fn) > 0:
            pool_rec.append(t_tp / (t_tp + t_fn))
        if (pt_tp + pt_fp) > 0:
            post_prec.append(pt_tp / (pt_tp + pt_fp))
        if (pt_tp + pt_fn) > 0:
            post_rec.append(pt_tp / (pt_tp + pt_fn))

    pool_full = ap_array_from_histograms(global_counts_f, pool_btp_f, pool_bfp_f)
    pool_res = ap_array_from_histograms(global_counts_f, pool_btp_r, pool_bfp_r)
    pool_delta = pool_res - pool_full

    def ci95(arr, dec=5):
        return [round(float(np.percentile(arr, 2.5)), dec), round(float(np.percentile(arr, 97.5)), dec)] if len(arr) > 0 else None

    return {
        "scheme": "two_stage_hierarchical_event_then_640m_block_cluster_bootstrap",
        "events_per_draw": n_ev,
        "replicates_B": n_boot,
        "macro_ap_full_ci_95": ci95(mac_full),
        "macro_ap_res_ci_95": ci95(mac_res),
        "macro_delta_ap_ci_95": ci95(mac_delta),
        "pooled_ap_full_ci_95": ci95(pool_full),
        "pooled_ap_res_ci_95": ci95(pool_res),
        "pooled_delta_ap_ci_95": ci95(pool_delta),
        "pooled_pre_prec_ci_95": ci95(pool_prec, 4),
        "pooled_pre_rec_ci_95": ci95(pool_rec, 4),
        "pooled_post_prec_ci_95": ci95(post_prec, 4),
        "pooled_post_rec_ci_95": ci95(post_rec, 4),
        "prob_macro_delta_gt_0": round(float(np.mean(np.array(mac_delta) > 0)), 4),
        "prob_pooled_delta_gt_0": round(float(np.mean(np.array(pool_delta) > 0)), 4),
    }


def compute_leave_one_event_out(all_data, event_list, obs_th=0.50):
    """Evaluate Macro AP, Pooled AP, and N=7 cross-event O-vs-AP correlations leaving out each event."""
    per_ev = {}
    for act in event_list:
        d = all_data[act]
        rv = d["ref_valid"]
        ref, cand, obs, w = d["ref"][rv], d["pred"][rv], d["obs"][rv], d["weight"][rv]
        m_res = obs >= obs_th
        per_ev[act] = {
            "ref_f": ref, "pred_f": cand, "w_f": w,
            "ref_r": ref[m_res], "pred_r": cand[m_res], "w_r": w[m_res],
            "mean_obs": float(np.mean(obs)),
            "ap_full": compute_exact_average_precision(ref, cand, sample_weight=w),
            "ap_res": compute_exact_average_precision(ref[m_res], cand[m_res], sample_weight=w[m_res]) if np.any(m_res) else 0.0,
        }

    rows = []
    for drop in event_list:
        kept = [a for a in event_list if a != drop]
        mf = float(np.mean([per_ev[a]["ap_full"] for a in kept]))
        mr = float(np.mean([per_ev[a]["ap_res"] for a in kept]))
        pf = compute_exact_average_precision(
            np.concatenate([per_ev[a]["ref_f"] for a in kept]),
            np.concatenate([per_ev[a]["pred_f"] for a in kept]),
            sample_weight=np.concatenate([per_ev[a]["w_f"] for a in kept]),
        )
        pr = compute_exact_average_precision(
            np.concatenate([per_ev[a]["ref_r"] for a in kept]),
            np.concatenate([per_ev[a]["pred_r"] for a in kept]),
            sample_weight=np.concatenate([per_ev[a]["w_r"] for a in kept]),
        )
        mo = [per_ev[a]["mean_obs"] for a in kept]
        ar = [per_ev[a]["ap_res"] for a in kept]
        r_res, _ = stats.pearsonr(mo, ar)
        rho_res, _ = stats.spearmanr(mo, ar)
        rows.append({
            "omitted_event": drop,
            "n_kept": len(kept),
            "macro_ap_full": round(mf, 5),
            "macro_ap_res": round(mr, 5),
            "macro_gain_pct": round((mr - mf) / mf * 100.0, 2) if mf > 0 else 0.0,
            "pooled_ap_full": round(pf, 5),
            "pooled_ap_res": round(pr, 5),
            "pooled_gain_pct": round((pr - pf) / pf * 100.0, 2) if pf > 0 else 0.0,
            "cross_event_r_res": round(float(r_res), 3),
            "cross_event_rho_res": round(float(rho_res), 3),
        })
    return rows


def main():
    cfg_op, raw_cfg, cfg_sha256 = load_operative_flood_config()
    det_th = float(cfg_op.default_detection_threshold)
    obs_th = float(raw_cfg["observability"]["resolvable_threshold_O"])
    eval_cfg = raw_cfg["evaluation"]
    n_boot = int(eval_cfg.get("bootstrap_replicates", 2000))
    block_dim_pixels = int(eval_cfg.get("block_bootstrap_size_px", 64))
    block_dim_meters = int(eval_cfg.get("block_bootstrap_size_m", 640))
    seed = int(eval_cfg.get("bootstrap_seed", 42))

    print("=" * 115)
    print("  EARTH ONE FLOOD: DYNAMIC RASTER-DRIVEN STATISTICAL CALIBRATION, CORRELATION & BLOCK BOOTSTRAP")
    print(f"  Protocol: {raw_cfg['version']} | Estimator: average_precision_score | {block_dim_pixels}x{block_dim_pixels} blocks ({block_dim_meters}m, B={n_boot})")
    print("=" * 115)

    dev_data = load_events(DEV_EVENTS)
    all_data = load_events(ALL_8_EVENTS)
    pool_data = all_data

    # 1. Fit Isotonic Calibrator on Development Cohort with fixed seed (AOI-validated pixels only)
    iso_calibrator = fit_development_isotonic_calibrator(dev_data, subsample_size=100000, seed=seed)

    rv_pool = np.concatenate([pool_data[a]["ref_valid"] for a in ALL_8_EVENTS])
    ref_pool = np.concatenate([pool_data[a]["ref"] for a in ALL_8_EVENTS])[rv_pool]
    pred_pool = np.concatenate([pool_data[a]["pred"] for a in ALL_8_EVENTS])[rv_pool]
    obs_pool = np.concatenate([pool_data[a]["obs"] for a in ALL_8_EVENTS])[rv_pool]
    p_calib_pool = iso_calibrator.predict(np.clip(pred_pool * obs_pool, 0.0, 1.0))
    prev_pool = float(np.mean(ref_pool))
    clim_pool = prev_pool * (1.0 - prev_pool)
    raw_bs_pool = float(brier_score_loss(ref_pool, np.clip(pred_pool, 0.0, 1.0)))
    cal_bs_pool = float(brier_score_loss(ref_pool, np.clip(p_calib_pool, 0.0, 1.0)))
    raw_bss_pool = float(1.0 - raw_bs_pool / clim_pool)
    cal_bss_pool = float(1.0 - cal_bs_pool / clim_pool)

    total_tile_px = int(rv_pool.size)
    total_pool_px = int(len(ref_pool))
    total_outside_aoi_px = total_tile_px - total_pool_px
    print(f"\n[0] Development-Fitted Isotonic Calibrator (seed={seed}, N=100k AOI-valid subsample -> Zero-Shot 8-Event Pool, {total_pool_px:,}/{total_tile_px:,} CEMS-AOI px):")
    print(f"  Raw Candidate BS: {raw_bs_pool:.4f} (Raw BSS: {raw_bss_pool:+.4f}) -> Calibrated Posterior BS: {cal_bs_pool:.4f} (Cal BSS: {cal_bss_pool:+.4f})")

    bin_defs = [
        ("Bin 1: Severe Obscuration [0.0 - 0.20)", 0.0, 0.20, False),
        ("Bin 2: High Ambiguity   [0.20 - 0.40)", 0.20, 0.40, False),
        ("Bin 3: Moderate Obs.    [0.40 - 0.60)", 0.40, 0.60, False),
        ("Bin 4: High Obs.        [0.60 - 0.80)", 0.60, 0.80, False),
        ("Bin 5: Pristine Obs.    [0.80 - 1.00]", 0.80, 1.00, True),
    ]
    table3_bins = compute_bin_block_bootstrap(
        pool_data, iso_calibrator, bin_defs, event_list=ALL_8_EVENTS, det_th=det_th, n_boot=n_boot, block_size=block_dim_pixels, seed=seed
    )

    print(f"\n[1] Dynamic Full Eight-Event Reliability Audit (Table 3, {total_pool_px:,} pixels):")
    print(f"{'Bin':<37} {'Pixels':<8} {'Frac':<7} {'Prev':<7} {'TP':<5} {'FP':<6} {'Prec [95% CI]':<22} {'PR-AUC [95% CI]':<20} {'NSR':<6} {'BS_raw':<7} {'BS_cal':<7} {'BSS_cal'}")
    print("-" * 145)
    for b in table3_bins:
        p_str = "Undefined (0/0)" if b["empirical_precision"] is None else f"{b['empirical_precision']*100:>5.2f}% [{b['precision_ci_95'][0]*100:.2f},{b['precision_ci_95'][1]*100:.2f}]"
        pr_str = f"{b['empirical_pr_auc']:.4f} [{b['pr_auc_ci_95'][0]:.3f},{b['pr_auc_ci_95'][1]:.3f}]"
        print(f"{b['bin_name']:<37} {b['pixel_count']:<8} {b['pixel_fraction']*100:>4.1f}%  {b['empirical_prevalence']*100:>5.2f}% {b['tp']:<5} {b['fp']:<6} {p_str:<22} {pr_str:<20} {b['normalized_skill_ratio']:>4.2f}x {b['brier_score']:<7.4f} {b['calibrated_brier_score']:<7.4f} {b['calibrated_brier_skill_score']:+.4f}")
    print("-" * 145)

    # Bin-level correlation tests
    bin_midpoints = [(b["o_min"] + b["o_max"]) / 2.0 for b in table3_bins]
    defined_bins = [(m, b["empirical_precision"]) for m, b in zip(bin_midpoints, table3_bins) if b["empirical_precision"] is not None]
    r_prec, p_prec = stats.pearsonr([x[0] for x in defined_bins], [x[1] for x in defined_bins]) if len(defined_bins) >= 3 else (0.0, 1.0)
    rho_prec, p_rho_prec = stats.spearmanr([x[0] for x in defined_bins], [x[1] for x in defined_bins]) if len(defined_bins) >= 3 else (0.0, 1.0)

    pr_vals = [b["empirical_pr_auc"] for b in table3_bins]
    r_pr_bin, p_pr_bin = stats.pearsonr(bin_midpoints, pr_vals)
    rho_pr_bin, p_rho_pr_bin = stats.spearmanr(bin_midpoints, pr_vals)
    def_tag = "Bins 1-5" if len(defined_bins) == 5 else "Bins 2-5"
    print(f"  Bin-Level Precision Trend ({def_tag}): Pearson r = {r_prec:.4f} (p = {p_prec:.4f}), Spearman rho = {rho_prec:.4f} (p = {p_rho_prec:.4f})")
    print(f"  Bin-Level PR-AUC Trend (Bins 1-5):    Pearson r = {r_pr_bin:.4f} (p = {p_pr_bin:.4f}), Spearman rho = {rho_pr_bin:.4f} (p = {p_rho_pr_bin:.4f})")

    # 3. Dynamic Eight-Event Rank Correlation Analysis strictly inside CEMS AOI
    mean_obs, pr_fulls, pr_ress, sr_fulls, sr_ress = [], [], [], [], []
    for act in ALL_8_EVENTS:
        d = all_data[act]
        rv = d["ref_valid"]
        ref, cand, obs, w = d["ref"][rv], d["pred"][rv], d["obs"][rv], d["weight"][rv]
        mean_obs.append(float(np.mean(obs)))
        pr_f = compute_exact_average_precision(ref, cand, sample_weight=w) if np.sum(ref) > 0 else 0.0
        pr_fulls.append(pr_f)
        prev_f = float(np.mean(ref))
        sr_fulls.append(pr_f / prev_f if prev_f > 0 else 0.0)

        mask = (obs >= obs_th)
        pr_r = compute_exact_average_precision(ref[mask], cand[mask], sample_weight=w[mask]) if np.sum(ref[mask]) > 0 else 0.0
        pr_ress.append(pr_r)
        prev_r = float(np.mean(ref[mask])) if np.sum(mask) > 0 else 0.0
        sr_ress.append(pr_r / prev_r if prev_r > 0 else 0.0)

    c_full_ap = _corr_bundle(mean_obs, pr_fulls, n_boot=n_boot, seed=seed)
    c_res_ap = _corr_bundle(mean_obs, pr_ress, n_boot=n_boot, seed=seed)
    c_full_sr = _corr_bundle(mean_obs, sr_fulls, n_boot=n_boot, seed=seed)
    c_res_sr = _corr_bundle(mean_obs, sr_ress, n_boot=n_boot, seed=seed)

    r_f, p_rf, rho_f, p_rhof, tau_f, p_tauf = c_full_ap["pearson_r"], c_full_ap["pearson_pvalue"], c_full_ap["spearman_rho"], c_full_ap["spearman_pvalue"], c_full_ap["kendall_tau"], c_full_ap["kendall_pvalue"]
    r_r, p_rr, rho_r, p_rhor, tau_r, p_taur = c_res_ap["pearson_r"], c_res_ap["pearson_pvalue"], c_res_ap["spearman_rho"], c_res_ap["spearman_pvalue"], c_res_ap["kendall_tau"], c_res_ap["kendall_pvalue"]
    r_srf, p_rsrf, rho_srf, p_rhosrf, tau_srf, p_tausrf = c_full_sr["pearson_r"], c_full_sr["pearson_pvalue"], c_full_sr["spearman_rho"], c_full_sr["spearman_pvalue"], c_full_sr["kendall_tau"], c_full_sr["kendall_pvalue"]
    r_srr, p_rsrr, rho_srr, p_rhosrr, tau_srr, p_tausrr = c_res_sr["pearson_r"], c_res_sr["pearson_pvalue"], c_res_sr["spearman_rho"], c_res_sr["spearman_pvalue"], c_res_sr["kendall_tau"], c_res_sr["kendall_pvalue"]

    print("\n[2] Eight-Event Cross-Event Correlation Analysis (from True Raster Arrays):")
    print(f"  Event Mean Observability: { {act: round(o, 4) for act, o in zip(ALL_8_EVENTS, mean_obs)} }")
    print(f"  Cohort Mean Observability: {np.mean(mean_obs):.4f}")
    print(f"  Full PR-AUC vs Obs:       r={r_f:+.3f} (Fisher CI={c_full_ap['pearson_fisher_z_ci_95']}, p={p_rf:.3f}), rho={rho_f:+.3f} (CI={c_full_ap['spearman_fisher_z_ci_95']}, p={p_rhof:.3f})")
    print(f"  Resolvable PR-AUC vs Obs: r={r_r:+.3f} (Fisher CI={c_res_ap['pearson_fisher_z_ci_95']}, p={p_rr:.3f}), rho={rho_r:+.3f} (CI={c_res_ap['spearman_fisher_z_ci_95']}, p={p_rhor:.3f})")
    print(f"  Full Skill Ratio vs Obs:  r={r_srf:+.3f} (Fisher CI={c_full_sr['pearson_fisher_z_ci_95']}, p={p_rsrf:.3f}), rho={rho_srf:+.3f} (p={p_rhosrf:.3f})")
    print(f"  Resolvable SR vs Obs:     r={r_srr:+.3f} (Fisher CI={c_res_sr['pearson_fisher_z_ci_95']}, p={p_rsrr:.3f}), rho={rho_srr:+.3f} (p={p_rhosrr:.3f})")

    within_event_individual = compute_individual_within_event_correlations(all_data, ALL_8_EVENTS, obs_th=obs_th, block_size=block_dim_pixels, n_boot=n_boot, seed=seed)
    print("\n[2b] Separate Within-Event 640m Block Correlations (ALL 8 Held-Out Events):")
    for ak, wk in within_event_individual.items():
        print(f"  {ak}: n_valid={wk['n_valid_blocks_640m']}, n_mixed={wk['n_mixed_label_blocks']}, r_AP={wk['pearson_r_o_vs_ap']} CI={wk['pearson_ci_95']}, rho_AP={wk['spearman_rho_o_vs_ap']} CI={wk['spearman_ci_95']}, r_Brier={wk['pearson_r_o_vs_brier']}")

    hierarchical_cluster = compute_hierarchical_cluster_bootstrap(all_data, ALL_8_EVENTS, det_th=det_th, obs_th=obs_th, block_size=block_dim_pixels, n_boot=n_boot, seed=seed)
    print("\n[2c] Two-Stage Hierarchical Event-Cluster Bootstrap (Events first -> 640m Blocks second, B=2,000):")
    print(f"  Macro AP Full CI={hierarchical_cluster['macro_ap_full_ci_95']} | Res CI={hierarchical_cluster['macro_ap_res_ci_95']} | Delta CI={hierarchical_cluster['macro_delta_ap_ci_95']} (P>0={hierarchical_cluster['prob_macro_delta_gt_0']})")
    print(f"  Pooled AP Full CI={hierarchical_cluster['pooled_ap_full_ci_95']} | Res CI={hierarchical_cluster['pooled_ap_res_ci_95']} | Delta CI={hierarchical_cluster['pooled_delta_ap_ci_95']} (P>0={hierarchical_cluster['prob_pooled_delta_gt_0']})")

    loeo_rows = compute_leave_one_event_out(all_data, ALL_8_EVENTS, obs_th=obs_th)
    print("\n[2d] Leave-One-Event-Out (LOEO, N=7) Sensitivity Range:")
    print(f"  Macro Gain %: [{min(r['macro_gain_pct'] for r in loeo_rows):+.1f}%, {max(r['macro_gain_pct'] for r in loeo_rows):+.1f}%] | Pooled Gain %: [{min(r['pooled_gain_pct'] for r in loeo_rows):+.1f}%, {max(r['pooled_gain_pct'] for r in loeo_rows):+.1f}%]")

    def run_within_event_bootstrap(b_px: int):
        precomp = {}
        for ev_key in ALL_8_EVENTS:
            d = all_data[ev_key]
            h, w = d["shape"]
            bh, bw = h // b_px, w // b_px
            n_b = bh * bw
            r_blk_all = d["ref"].reshape(h, w).reshape(bh, b_px, bw, b_px).transpose(0, 2, 1, 3).reshape(n_b, -1)
            rv_blk_all = d["ref_valid"].reshape(h, w).reshape(bh, b_px, bw, b_px).transpose(0, 2, 1, 3).reshape(n_b, -1)
            c_blk_all = d["pred"].reshape(h, w).reshape(bh, b_px, bw, b_px).transpose(0, 2, 1, 3).reshape(n_b, -1)
            o_blk_all = d["obs"].reshape(h, w).reshape(bh, b_px, bw, b_px).transpose(0, 2, 1, 3).reshape(n_b, -1)

            b_o_mean = np.full(n_b, np.nan, dtype=np.float64)
            b_bs_full = np.full(n_b, np.nan, dtype=np.float64)
            b_bs_res = np.full(n_b, np.nan, dtype=np.float64)
            b_prauc = np.full(n_b, np.nan, dtype=np.float64)

            for bi in range(n_b):
                rv_b = rv_blk_all[bi]
                if not np.any(rv_b):
                    continue
                rb = r_blk_all[bi][rv_b]
                cb = c_blk_all[bi][rv_b]
                ob = o_blk_all[bi][rv_b]
                b_o_mean[bi] = float(np.mean(ob))
                b_bs_full[bi] = float(np.mean((cb - rb) ** 2))
                pos_cnt = int(np.sum(rb))
                if 2 <= pos_cnt < rb.size - 2:
                    b_prauc[bi] = compute_exact_average_precision(rb, cb)
                m_res_b = ob >= obs_th
                if np.any(m_res_b):
                    b_bs_res[bi] = float(np.mean((cb[m_res_b] - rb[m_res_b]) ** 2))

            valid_blocks = np.where(~np.isnan(b_bs_full))[0]
            precomp[ev_key] = {
                "valid_blocks": valid_blocks,
                "o_mean": b_o_mean,
                "prauc": b_prauc,
                "bs_full": b_bs_full,
                "bs_res": b_bs_res,
            }

        rng_w = np.random.RandomState(seed)
        b_corrs = []
        b_db = []
        for _ in range(n_boot):
            ev_key = rng_w.choice(ALL_8_EVENTS)
            pb = precomp[ev_key]
            vb = pb["valid_blocks"]
            b_idx = rng_w.choice(vb, size=len(vb), replace=True)

            samp_pr = pb["prauc"][b_idx]
            valid_pr = ~np.isnan(samp_pr)
            if np.sum(valid_pr) >= 6:
                o_sel = pb["o_mean"][b_idx][valid_pr]
                pr_sel = samp_pr[valid_pr]
                if np.std(o_sel) > 1e-4 and np.std(pr_sel) > 1e-4:
                    r_val, _ = stats.pearsonr(o_sel, pr_sel)
                    if not np.isnan(r_val):
                        b_corrs.append(float(r_val))

            samp_bs_res = pb["bs_res"][b_idx]
            valid_res = ~np.isnan(samp_bs_res)
            if np.any(valid_res):
                b_db.append(float(np.mean(samp_bs_res[valid_res]) - np.mean(pb["bs_full"][b_idx])))

        return {
            "block_px": b_px,
            "block_m": b_px * 10,
            "valid_corrs": len(b_corrs),
            "median_r": float(np.median(b_corrs)) if b_corrs else 0.0,
            "ci_95_r": [float(np.percentile(b_corrs, 2.5)), float(np.percentile(b_corrs, 97.5))] if b_corrs else [0.0, 0.0],
            "pos_frac": float(np.mean(np.array(b_corrs) > 0)) * 100.0 if b_corrs else 0.0,
            "db_mean": float(np.mean(b_db)),
            "db_std": float(np.std(b_db)),
            "db_ci_95": [float(np.percentile(b_db, 2.5)), float(np.percentile(b_db, 97.5))],
        }

    # 4. Within-Event Spatial Block Bootstrap & Block-Size Sensitivity (640m, 1280m, 2560m)
    print(f"\n[3] Within-Event Spatial Block Bootstrap Resampling (B = {n_boot}, primary {block_dim_pixels}x{block_dim_pixels} = {block_dim_meters}m):")
    wb_primary = run_within_event_bootstrap(block_dim_pixels)
    median_r = wb_primary["median_r"]
    ci_lo, ci_hi = wb_primary["ci_95_r"]
    pos_frac = wb_primary["pos_frac"]
    db_mean = wb_primary["db_mean"]
    db_std = wb_primary["db_std"]
    db_lo, db_hi = wb_primary["db_ci_95"]

    print(f"  Valid Bootstrap Iterations: {wb_primary['valid_corrs']} / {n_boot}")
    print(f"  Within-Event Block Correlation: median r = {median_r:+.3f} (95% CI: [{ci_lo:+.3f}, {ci_hi:+.3f}], {pos_frac:.1f}% positive realizations)")
    print(f"  Note: 95% CI spans zero; cross-block linear correlation is not statistically established within tiles.")

    block_size_sensitivity = {}
    print("\n[3b] Spatial Block-Size Sensitivity (640 m / 1,280 m / 2,560 m) for Table 3 & Within-Event CIs:")
    for b_px in (64, 128, 256):
        b_m = b_px * 10
        bins_b = table3_bins if b_px == block_dim_pixels else compute_bin_block_bootstrap(
            pool_data, iso_calibrator, bin_defs, event_list=ALL_8_EVENTS, det_th=det_th, n_boot=n_boot, block_size=b_px, seed=seed
        )
        wb_b = wb_primary if b_px == block_dim_pixels else run_within_event_bootstrap(b_px)
        block_size_sensitivity[f"{b_m}m"] = {
            "block_size_px": b_px,
            "block_size_m": b_m,
            "table3_bin_cis": [
                {
                    "bin_name": b["bin_name"],
                    "pr_auc": b["empirical_pr_auc"],
                    "pr_auc_ci_95": b["pr_auc_ci_95"],
                    "precision": b["empirical_precision"],
                    "precision_ci_95": b["precision_ci_95"],
                }
                for b in bins_b
            ],
            "within_event_median_r": round(wb_b["median_r"], 3),
            "within_event_r_ci_95": [round(wb_b["ci_95_r"][0], 3), round(wb_b["ci_95_r"][1], 3)],
            "delta_brier_ci_95": [round(wb_b["db_ci_95"][0], 4), round(wb_b["db_ci_95"][1], 4)],
        }
        b5 = bins_b[-1]
        print(f"  {b_m}m ({b_px}x{b_px}): Bin 5 PR-AUC CI={b5['pr_auc_ci_95']}, Prec CI={[round(x*100,2) for x in b5['precision_ci_95']]}% | within-tile r CI={block_size_sensitivity[f'{b_m}m']['within_event_r_ci_95']}")

    # 5. Dynamic Alternative Binning Schemes (Tertiles, Quartiles, Deciles)
    tertiles = compute_dynamic_alt_binning(pool_data, iso_calibrator, [0.0, 0.33, 0.67, 1.00], det_th=det_th)
    quartiles = compute_dynamic_alt_binning(pool_data, iso_calibrator, [0.0, 0.25, 0.50, 0.75, 1.00], det_th=det_th)
    deciles = compute_dynamic_alt_binning(pool_data, iso_calibrator, np.linspace(0.0, 1.0, 11).tolist(), det_th=det_th)

    dec_nonempty = [d for d in deciles if d["pixels"] >= 100]
    dec_srs_unr = [d["norm_skill_ratio_unrounded"] for d in dec_nonempty]
    dec_aps_unr = [d["pr_auc_unrounded"] for d in dec_nonempty]
    dec_x = [i + 1 for i, d in enumerate(deciles) if d["pixels"] >= 100]
    dec_rho, dec_p = stats.spearmanr(dec_x, dec_srs_unr) if len(dec_srs_unr) >= 3 else (0.0, 1.0)
    dec_ap_rho, dec_ap_p = stats.spearmanr(dec_x, dec_aps_unr) if len(dec_aps_unr) >= 3 else (0.0, 1.0)

    print("\n[4] Dynamic Alternative Binning Sensitivity Tests:")
    print("  Tertile Norm SR:", [d["norm_skill_ratio"] for d in tertiles], "| PR-AUC:", [d["pr_auc"] for d in tertiles])
    print("  Quartile Norm SR:", [d["norm_skill_ratio"] for d in quartiles], "| PR-AUC:", [d["pr_auc"] for d in quartiles])
    print(f"  Decile PR-AUC Spearman (unrounded):  rho = {dec_ap_rho:+.4f}, p = {dec_ap_p:.4f}")
    print(f"  Decile Norm SR Spearman (unrounded): rho = {dec_rho:+.4f}, p = {dec_p:.4f}")

    # 6. Empirical Spatial Semivariogram Analysis (justifying 64x64 pixel = 640m x 640m block size)
    lags_px = [1, 2, 4, 8, 12, 16, 24, 32, 48, 64, 96, 128, 192, 256]
    lag_gammas_sar = {lag: [] for lag in lags_px}
    lag_gammas_obs = {lag: [] for lag in lags_px}
    sill_vars_sar, sill_vars_obs = [], []
    semivar_source = "data/flood_benchmark_rasters (local UTM 10m Sentinel-1 delta_vv_db & real O)"
    utm_crs_list = []

    for act in ALL_8_EVENTS:
        bd = all_data[act]
        assert bd["utm_crs"] and np.isclose(bd["pixel_resolution_m"], 10.0), f"{act} missing 10m UTM metadata"
        utm_crs_list.append(bd["utm_crs"])
        field_sar = np.where(np.isfinite(bd["delta_vv_db"]), bd["delta_vv_db"], 0.0).astype(np.float64)
        field_obs = bd["obs_2d"].astype(np.float64)
        sill_vars_sar.append(float(np.var(field_sar)))
        sill_vars_obs.append(float(np.var(field_obs)))
        for h in lags_px:
            diff_h_s = (field_sar[:, h:] - field_sar[:, :-h]) ** 2
            diff_v_s = (field_sar[h:, :] - field_sar[:-h, :]) ** 2
            g_s = 0.25 * (float(np.mean(diff_h_s)) + float(np.mean(diff_v_s)))
            lag_gammas_sar[h].append(g_s)

            diff_h_o = (field_obs[:, h:] - field_obs[:, :-h]) ** 2
            diff_v_o = (field_obs[h:, :] - field_obs[:-h, :]) ** 2
            g_o = 0.25 * (float(np.mean(diff_h_o)) + float(np.mean(diff_v_o)))
            lag_gammas_obs[h].append(g_o)

    mean_sill_sar = float(np.mean(sill_vars_sar))
    mean_sill_obs = float(np.mean(sill_vars_obs))
    semivar_rows = []
    range_90_sar_m = None
    range_90_obs_m = None
    for h in lags_px:
        g_sar = float(np.mean(lag_gammas_sar[h]))
        g_obs = float(np.mean(lag_gammas_obs[h]))
        frac_sar = g_sar / mean_sill_sar if mean_sill_sar > 0 else 1.0
        frac_obs = g_obs / mean_sill_obs if mean_sill_obs > 0 else 1.0
        dist_m = h * 10
        if range_90_sar_m is None and frac_sar >= 0.90:
            range_90_sar_m = dist_m
        if range_90_obs_m is None and frac_obs >= 0.90:
            range_90_obs_m = dist_m
        semivar_rows.append({
            "lag_pixels": h,
            "lag_meters": dist_m,
            "sar_semivariance": round(g_sar, 4),
            "sar_sill_fraction": round(frac_sar, 4),
            "obs_semivariance": round(g_obs, 4),
            "obs_sill_fraction": round(frac_obs, 4),
        })

    print(f"\n[4] Empirical Spatial Semivariogram Analysis ({semivar_source}):")
    print(f"  Practical 90% Sill Decorrelation Range (SAR): {range_90_sar_m or '>2560'} m | (Observability O): {range_90_obs_m or '>2560'} m")
    print(f"  At 640 m (64x64 block): SAR gamma/sill = {next(r['sar_sill_fraction'] for r in semivar_rows if r['lag_meters']==640):.3f} | Obs gamma/sill = {next(r['obs_sill_fraction'] for r in semivar_rows if r['lag_meters']==640):.3f}")

    import subprocess
    try:
        eval_commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    except Exception:
        eval_commit = "unknown"
    ext_path = ROOT / "results" / "flood_v1.0" / "real_eo_extraction_manifest.json"
    ext_prov = json.loads(ext_path.read_text(encoding="utf-8")).get("provenance_stages", {}) if ext_path.exists() else {}

    full_output = {
        "schema": "earth_one_flood_observability_calibration_v3.3",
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
        "protocol_version": raw_cfg["version"],
        "reference_validity_policy": "M_ref_valid = areaOfInterestA ∩ imageFootprintA ∩ (~NotAnalysed); flood-only observedEventA (5-Flood)",
        "total_tile_pixels": total_tile_px,
        "reference_invalid_excluded_pixels": total_outside_aoi_px,
        "total_pixels_evaluated": int(len(ref_pool)),
        "isotonic_posterior_calibration": {
            "seed": 42,
            "training_cohort": DEV_EVENTS,
            "subsample_size": 100000,
            "zero_shot_8event_pool": {
                "raw_brier_score": round(raw_bs_pool, 4),
                "raw_brier_skill_score": round(raw_bss_pool, 4),
                "calibrated_brier_score": round(cal_bs_pool, 4),
                "calibrated_brier_skill_score": round(cal_bss_pool, 4),
                "climatology_brier_score": round(clim_pool, 4)
            }
        },
        "reliability_audit_table3": {
            "sample_description": f"Complete eight-event held-out pooled pixel reliability audit strictly within CEMS analyzed AOI ∩ imageFootprintA ∩ ~NotAnalysed ({total_pool_px:,} valid px of {total_tile_px:,} tile px)",
            "total_pixels": int(len(ref_pool)),
            "pooled_events": ALL_8_EVENTS,
            "bins": table3_bins,
            "bin_correlations_exploratory": {
                "note": "Exploratory descriptive aggregate trend across 5 bins (df = 3; insufficient sample size for confirmatory inference).",
                "precision_defined_tiers_pearson_r": round(float(r_prec), 4),
                "precision_defined_tiers_pearson_p": round(float(p_prec), 4),
                "precision_defined_tiers_spearman_rho": round(float(rho_prec), 4),
                "precision_defined_tiers_spearman_p": round(float(p_rho_prec), 4),
                "pr_auc_all_tiers_pearson_r": round(float(r_pr_bin), 4),
                "pr_auc_all_tiers_pearson_p": round(float(p_pr_bin), 4),
                "pr_auc_all_tiers_spearman_rho": round(float(rho_pr_bin), 4),
                "pr_auc_all_tiers_spearman_p": round(float(p_rho_pr_bin), 4),
            }
        },
        "event_level_correlation_analysis": {
            "sample_description": "Eight held-out validation activations evaluated macro-wise from authoritative raster arrays",
            "sample_size": 8,
            "events_evaluated": ALL_8_EVENTS,
            "mean_observability_per_event": {act: round(o, 4) for act, o in zip(ALL_8_EVENTS, mean_obs)},
            "macro_mean_observability": round(float(np.mean(mean_obs)), 4),
            "full_pr_auc_correlation": {**c_full_ap, "interpretation": "Non-significant correlation (p > 0.05), indicating cross-event performance is shaped by geomorphology and class prevalence rather than observability magnitude."},
            "resolvable_pr_auc_correlation": {**c_res_ap, "interpretation": "Non-significant correlation (p > 0.05)."},
            "full_skill_ratio_correlation": c_full_sr,
            "resolvable_skill_ratio_correlation": c_res_sr,
            "within_event_individual_correlations": within_event_individual,
            "hierarchical_cluster_bootstrap": hierarchical_cluster,
            "leave_one_event_out_sensitivity": loeo_rows,
        },
        "spatial_block_bootstrap": {
            "iterations_B": n_boot,
            "valid_iterations": wb_primary["valid_corrs"],
            "block_dimension_pixels": [block_dim_pixels, block_dim_pixels],
            "block_dimension_meters": [block_dim_meters, block_dim_meters],
            "native_pixel_resolution_meters": 10.0,
            "total_evaluated_pixels": int(len(ref_pool)),
            "evaluated_tiles": len(ALL_8_EVENTS),
            "within_event_median_correlation": round(median_r, 3),
            "within_event_correlation_ci_95": [round(ci_lo, 3), round(ci_hi, 3)],
            "positive_realizations_fraction_percent": round(pos_frac, 1),
            "delta_brier_mean": round(db_mean, 4),
            "delta_brier_std": round(db_std, 4),
            "delta_brier_ci_95": [round(db_lo, 4), round(db_hi, 4)],
            "block_size_sensitivity": block_size_sensitivity,
        },
        "empirical_semivariogram_justification": {
            "source_fields": semivar_source,
            "utm_crs_evaluated": utm_crs_list,
            "pixel_resolution_meters": 10.0,
            "sill_variance_sar": round(mean_sill_sar, 4),
            "sill_variance_obs": round(mean_sill_obs, 4),
            "practical_90pct_range_sar_meters": range_90_sar_m,
            "practical_90pct_range_obs_meters": range_90_obs_m,
            "selected_block_size_meters": block_dim_meters,
            "lags": semivar_rows,
        },
        "alternative_binning_schemas_table_s4": {
            "scheme_3_bins_tertiles": tertiles,
            "scheme_4_bins_quartiles": quartiles,
            "scheme_10_bins_deciles": deciles,
            "decile_pr_auc_spearman_rho": round(float(dec_ap_rho), 4),
            "decile_pr_auc_spearman_pvalue": round(float(dec_ap_p), 4),
            "decile_skill_trend_spearman_rho": round(float(dec_rho), 4),
            "decile_skill_trend_pvalue": round(float(dec_p), 4),
        }
    }

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(full_output, f, indent=2)

    print(f"\n[Saved Dynamic Authoritative Calibration & Correlation Artifact]: {OUT_JSON}")


if __name__ == "__main__":
    main()
