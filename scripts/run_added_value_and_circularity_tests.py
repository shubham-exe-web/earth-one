#!/usr/bin/env python3
"""Earth One Flood: Mathematical Fusion Formulation & Circularity-Control Experiments.

Addresses Major Comments 3 & 8 on the exact 8 held-out CEMS-assessed UTM 10 m stacks
(9,727,871 pixels strictly inside M_ref-valid = areaOfInterestA ∩ imageFootprintA ∩ ~NotAnalysed):

1. Alternative Evidence Fusion Formulations (Major Comment 3):
   - Multiplicative Gating (Mode B): S_water * M_nov * M_terr * M_rain
   - Additive Linear Blending (Mode A): weighted sum baseline
   - Unweighted Geometric Mean: (S_water * M_nov * M_terr * M_rain)^(1/4) (at T_det=0.20 & rescaled 0.20^0.25)
   - Weighted Geometric Mean: S_water^0.60 * M_nov^0.20 * M_terr^0.10 * M_rain^0.10
   - Minimum (Godel) T-Norm: min(S_water, M_nov, M_terr, M_rain)
2. Conditional Circularity Control (Major Comment 8, Table 4e):
   - Stratified 2 x 2 Mantel-Haenszel analysis across all 32 Event x Candidate-Score strata
     ([0.20, 0.30), [0.30, 0.45), [0.45, 0.65), [0.65, 1.00], N = 792,620 predicted-positive pixels):
     common odds ratio OR_MH, Robins-Breslow-Greenland analytical 95% CI, Cochran-Mantel-Haenszel
     chi-squared statistic & p-value, 640 m spatial block-bootstrap 95% CI, and two-stage cluster CI.
   - Event-level partial correlation between continuous observability O and binary false-positive
     outcome FP = I(ref == 0 | S_cand >= 0.20), conditioning binary FP via quadratic binomial
     logistic regression logit P(FP=1 | S_cand) = b0 + b1*S_cand + b2*S_cand^2 (probability-scale
     residuals) and continuous O via quadratic OLS on (1, S_cand, S_cand^2), refitted inside each
     640 m spatial block-cluster bootstrap replicate (B = 2,000), with two-sided block-cluster
     raw p-values and Benjamini-Hochberg FDR-adjusted q-values across events.
3. Unrouted Global-Baseline (C = 0) Partial Non-Circularity Sensitivity:
   - Holds regime assignment fixed to the unrouted Global Baseline (C = 0) to remove regime-router
     terrain/JRC dependencies when evaluating O_exclusive (G_geom * S_scale * D_validity) and
     O_strict (G_geom * D_validity) at matched 48.69% coverage.
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from earth_one.flood import load_operative_flood_config
from earth_one.flood_tristate import compute_exact_average_precision

RASTER_DIR = ROOT / "data" / "flood_benchmark_rasters"
OUT_JSON = ROOT / "results" / "flood_v1.0" / "added_value_circularity_results.json"

HELD_OUT = [
    ("EMSR348", "Mozambique"),
    ("EMSR468", "Italy Tanaro"),
    ("EMSR517", "Germany Moselle"),
    ("EMSR464", "Vietnam"),
    ("EMSR357", "India Mahanadi"),
    ("EMSR445", "Ukraine Prut"),
    ("EMSR567", "Australia Mary"),
    ("EMSR286", "Colombia Cauca"),
]


def _benjamini_hochberg(pvals: list[float] | np.ndarray) -> np.ndarray:
    """Compute Benjamini-Hochberg FDR-adjusted q-values preserving input order."""
    p = np.asarray(pvals, dtype=np.float64)
    q = np.full(len(p), np.nan, dtype=np.float64)
    valid = np.isfinite(p)
    pv = p[valid]
    m = len(pv)
    if m == 0:
        return q
    order = np.argsort(pv)
    qv = np.empty(m, dtype=np.float64)
    prev = 1.0
    for rank in range(m - 1, -1, -1):
        idx = order[rank]
        prev = min(prev, pv[idx] * m / (rank + 1))
        qv[idx] = prev
    q[valid] = qv
    return q


def _fit_binomial_logit_weighted(X: np.ndarray, y_sum: np.ndarray, n_cnt: np.ndarray) -> np.ndarray:
    """Newton-Raphson IRLS for weighted/grouped binomial logistic regression returning beta."""
    beta = np.zeros(X.shape[1], dtype=np.float64)
    tot_n = float(np.sum(n_cnt))
    if tot_n <= 0:
        return beta
    p_bar = float(np.clip(np.sum(y_sum) / tot_n, 1e-6, 1.0 - 1e-6))
    beta[0] = np.log(p_bar / (1.0 - p_bar))
    active = n_cnt > 0
    Xa = X[active]
    ya = y_sum[active]
    na = n_cnt[active]
    eye = 1e-8 * np.eye(X.shape[1], dtype=np.float64)
    for _ in range(25):
        eta = np.clip(Xa @ beta, -30.0, 30.0)
        p = 1.0 / (1.0 + np.exp(-eta))
        w = na * np.maximum(p * (1.0 - p), 1e-9)
        grad = Xa.T @ (ya - na * p)
        H = (Xa.T * w) @ Xa + eye
        step = np.linalg.solve(H, grad)
        beta += step
        if float(np.max(np.abs(step))) < 1e-7:
            break
    return beta


def _recover_fusion_components(d: np.lib.npyio.NpzFile, rv: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Recover pixel-wise (S_water, M_nov, M_terr, M_rain) inside ref_valid_mask from stored EO layers."""
    meta = json.loads(str(d["meta_json"]))
    cand = d["candidate_score"][rv].astype(np.float64)
    modea = d["mode_a_score"][rv].astype(np.float64)
    sar = d["sar_score"][rv].astype(np.float64)
    obs_slope = d["obs_slope"][rv].astype(np.float64)
    sar_v = d["sar_valid_mask"][rv] > 0
    opt_v = d["opt_valid_mask"][rv] > 0

    rain_sc = float(meta["rainfall_score_global"])
    m_rain_val = float(0.70 + 0.30 * rain_sc)
    m_rain = np.full(cand.shape, m_rain_val, dtype=np.float64)

    C = float(meta["router_confidence"]) if meta["classified_regime"] != "MIXED_UNCERTAIN" else 0.0
    theta = (1.0 - obs_slope) * 15.0
    m_terr_g = np.where(obs_slope == 0.0, 0.0, np.clip(1.0 - np.maximum(0.0, theta - 8.0) / 7.0, 0.0, 1.0))
    if meta["classified_regime"] == "INLAND_RIVERINE_PLUVIAL":
        m_terr_r = np.where(obs_slope == 0.0, 0.0, np.clip(1.0 - np.maximum(0.0, theta - 6.0) / 6.0, 0.0, 1.0))
        m_terr = (1.0 - C) * m_terr_g + C * m_terr_r
    else:
        m_terr = m_terr_g

    w_water = np.where(sar_v & opt_v, 0.60, np.where(sar_v, 0.35, np.where(opt_v, 0.25, 0.0)))
    w_sum = w_water + 0.40  # JRC & DEM validity == 1.0 everywhere
    lin_known = 0.10 * m_terr_g + 0.10 * rain_sc
    L = np.maximum(0.0, modea * w_sum - lin_known)

    if meta["classified_regime"] == "INLAND_RIVERINE_PLUVIAL":
        denom_tr = m_terr * m_rain
        K = np.zeros_like(cand)
        np.divide(cand, denom_tr, out=K, where=denom_tr > 1e-6)
        disc = np.maximum(0.0, L * L - 4.0 * w_water * 0.20 * K)
        u1 = (L - np.sqrt(disc)) / 2.0
        u2 = (L + np.sqrt(disc)) / 2.0
        n1, n2 = u1 / 0.20, u2 / 0.20
        s1 = np.zeros_like(L)
        s2 = np.zeros_like(L)
        np.divide(L - u1, w_water, out=s1, where=w_water > 0)
        np.divide(L - u2, w_water, out=s2, where=w_water > 0)
        v1 = (n1 >= -1e-4) & (n1 <= 1.001) & (s1 >= -1e-4) & (s1 <= 1.001)
        v2 = (n2 >= -1e-4) & (n2 <= 1.001) & (s2 >= -1e-4) & (s2 <= 1.001)
        pick1 = v1 & ((~v2) | (np.abs(n1 - 1.0) <= np.abs(n2 - 1.0)))
        n_opt = np.where(pick1, n1, n2)
        s_opt = np.where(pick1, s1, s2)
        sar_nov = np.clip((L - 0.35 * sar) / 0.20, 0.0, 1.0)
        m_nov = np.where(opt_v, np.clip(n_opt, 0.0, 1.0), sar_nov)
        s_water = np.where(opt_v, np.clip(s_opt, 0.0, 1.0), np.where(sar_v, sar, 0.0))
    else:
        sar_only_w = np.where(sar_v, sar, 0.0)
        m_nov = np.clip((L - 0.35 * sar_only_w) / 0.20, 0.0, 1.0)
        denom = m_nov * m_terr * m_rain
        ratio = np.zeros_like(cand)
        np.divide(cand, denom, out=ratio, where=opt_v & (denom > 1e-6))
        s_water = np.where(opt_v & (denom > 1e-6), np.clip(ratio, 0.0, 1.0), sar_only_w)

    return s_water, m_nov, m_terr, m_rain


def evaluate_fusion_sensitivity(det_th: float = 0.20, obs_th: float = 0.50) -> list[dict]:
    """Compare Multiplicative Gating vs Additive Linear, Geometric Mean (raw & rescaled), Weighted GMean & Min T-Norm."""
    stacks = {}
    for act, country in HELD_OUT:
        d = np.load(RASTER_DIR / f"{act}.npz")
        rv2d = d["ref_valid_mask"] > 0
        rv = rv2d.ravel()
        ref = d["ref_mask"].ravel()[rv]
        cand = d["candidate_score"].ravel()[rv].astype(np.float64)
        modea = d["mode_a_score"].ravel()[rv].astype(np.float64)
        obs = d["obs_full"].ravel()[rv].astype(np.float64)
        s_w, m_n, m_t, m_r = _recover_fusion_components(d, rv2d)
        s_w, m_n, m_t, m_r = s_w.ravel(), m_n.ravel(), m_t.ravel(), m_r.ravel()

        gmean = np.power(np.clip(s_w * m_n * m_t * m_r, 0.0, 1.0), 0.25)
        wgmean = (
            np.power(np.clip(s_w, 0.0, 1.0), 0.60)
            * np.power(np.clip(m_n, 0.0, 1.0), 0.20)
            * np.power(np.clip(m_t, 0.0, 1.0), 0.10)
            * np.power(np.clip(m_r, 0.0, 1.0), 0.10)
        )
        min_tnorm = np.minimum(np.minimum(s_w, m_n), np.minimum(m_t, m_r))

        stacks[act] = {
            "country": country,
            "ref": ref,
            "obs": obs,
            "mode_b": cand,
            "mode_a": modea,
            "gmean": gmean,
            "wgmean": wgmean,
            "min_tnorm": min_tnorm,
        }

    specs = [
        ("Additive Linear Blending (Mode A)", "mode_a", det_th, False, "Linear weighted sum (static terms lift scores)"),
        ("Unweighted Geometric Mean (T=0.20)", "gmean", det_th, False, "(S_water * M_nov * M_terr * M_rain)^(1/4) thresholded at 0.20 (equiv. S_cand >= 0.0016)"),
        ("Unweighted Geometric Mean (T=0.6687)", "gmean", det_th ** 0.25, False, "Monotone rescaled cutoff (0.20^(1/4) = 0.6687) matching Mode B mask"),
        ("Weighted Geometric Mean (0.60/0.20/0.10/0.10)", "wgmean", det_th, False, "Mode-A-exponent weighted product S_w^0.6 M_nov^0.2 M_terr^0.1 M_rain^0.1"),
        ("Minimum (Godel) T-Norm", "min_tnorm", det_th, False, "Hard min(S_water, M_nov, M_terr, M_rain)"),
        ("Multiplicative Gating (Mode B, O>=0)", "mode_b", det_th, False, "Baseline soft-AND physical product S_water * M_nov * M_terr * M_rain"),
        ("Multiplicative Gating + O >= 0.50", "mode_b", det_th, True, "Operative selective fusion within resolvable domain O >= 0.50 (48.69%)"),
    ]

    results = []
    for label, key, th, use_obs_gate, note in specs:
        ev_aps = []
        pool_ref, pool_sc = [], []
        tp = fp = fn = 0
        for act, _ in HELD_OUT:
            st = stacks[act]
            mask = (st["obs"] >= obs_th) if use_obs_gate else np.ones_like(st["ref"], dtype=bool)
            ref = st["ref"][mask]
            sc = st[key][mask]
            ev_aps.append(compute_exact_average_precision(ref, sc))
            pool_ref.append(ref)
            pool_sc.append(sc)
            det = sc >= th
            is_pos = ref == 1
            tp += int(np.sum(det & is_pos))
            fp += int(np.sum(det & (~is_pos)))
            fn += int(np.sum((~det) & is_pos))

        pooled_ap = compute_exact_average_precision(np.concatenate(pool_ref), np.concatenate(pool_sc))
        macro_ap = float(np.mean(ev_aps))
        prec = tp / (tp + fp) if (tp + fp) > 0 else None
        rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * prec * rec) / (prec + rec) if (prec is not None and (prec + rec) > 0) else 0.0
        bias = (tp + fp) / (tp + fn) if (tp + fn) > 0 else 0.0
        results.append({
            "formulation": label,
            "score_key": key,
            "threshold": round(th, 4),
            "obs_gated": use_obs_gate,
            "macro_pr_auc": round(macro_ap, 5),
            "pooled_pr_auc": round(pooled_ap, 5),
            "precision": round(prec, 4) if prec is not None else None,
            "recall": round(rec, 4),
            "f1": round(f1, 4),
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "area_bias": round(bias, 2),
            "note": note,
        })
    return results


def evaluate_conditional_circularity_control(
    det_th: float = 0.20,
    obs_th: float = 0.50,
    block_size_px: int = 64,
    n_boot: int = 2000,
    seed: int = 42,
) -> dict:
    """Stratified 2x2 Mantel-Haenszel + block-clustered logistic-residual partial correlations."""
    strata = [(0.20, 0.30), (0.30, 0.45), (0.45, 0.65), (0.65, 1.01)]
    strata_labels = ["0.20 to <0.30", "0.30 to <0.45", "0.45 to <0.65", "0.65 to 1.00"]
    strata_counts = {si: {"a_res_tp": 0, "b_res_fp": 0, "c_unres_tp": 0, "d_unres_fp": 0} for si in range(len(strata))}

    event_strata_2x2: list[dict] = []
    event_block_2x2: dict[str, np.ndarray] = {}
    ev_corr_raw: list[dict] = []
    total_det_pixels = 0

    # Fine discretization grid on [0.20, 1.00] (801 bins, width 0.001) for exact weighted IRLS inside bootstrap
    n_sbins = 801
    s_grid = np.linspace(0.20, 1.00, n_sbins, dtype=np.float64)
    X_grid = np.column_stack([np.ones(n_sbins, dtype=np.float64), s_grid, s_grid * s_grid])

    rng_mh = np.random.default_rng(seed)
    rng_cl = np.random.default_rng(seed + 101)
    rng_ev = np.random.default_rng(seed + 202)

    for act, country in HELD_OUT:
        d = np.load(RASTER_DIR / f"{act}.npz")
        rv2d = d["ref_valid_mask"] > 0
        ref2d = d["ref_mask"]
        cand2d = d["candidate_score"]
        obs2d = d["obs_full"]
        H, W = rv2d.shape

        blk_2x2_list = []
        blk_bin_n = []
        blk_bin_fp = []
        blk_xtx = []
        blk_xto = []
        blk_sum_o2 = []
        blk_bin_fo = []  # per block, per s-bin sum of fp*o and n*o to compute exact residual covariance!
        blk_bin_o = []

        fp_full_list, s_full_list, o_full_list = [], [], []
        n_aoi_blocks = 0
        n_det_blocks = 0
        n_mixed_det_blocks = 0

        for r0 in range(0, H, block_size_px):
            for c0 in range(0, W, block_size_px):
                m = rv2d[r0 : r0 + block_size_px, c0 : c0 + block_size_px]
                if not np.any(m):
                    continue
                n_aoi_blocks += 1
                rf = ref2d[r0 : r0 + block_size_px, c0 : c0 + block_size_px][m]
                cd = cand2d[r0 : r0 + block_size_px, c0 : c0 + block_size_px][m]
                ob = obs2d[r0 : r0 + block_size_px, c0 : c0 + block_size_px][m]
                det = cd >= det_th

                row_2x2 = np.zeros((len(strata), 4), dtype=np.int64)
                if np.any(det):
                    n_det_blocks += 1
                    rf_d = rf[det]
                    cd_d = cd[det].astype(np.float64)
                    ob_d = ob[det].astype(np.float64)
                    fp_d = (rf_d == 0).astype(np.float64)
                    if np.any(fp_d == 0.0) and np.any(fp_d == 1.0):
                        n_mixed_det_blocks += 1

                    ev_res = ob_d >= obs_th
                    for si, (lo, hi) in enumerate(strata):
                        ins = (cd_d >= lo) & (cd_d < hi)
                        if np.any(ins):
                            row_2x2[si, 0] = int(np.sum(ins & ev_res & (rf_d == 1)))
                            row_2x2[si, 1] = int(np.sum(ins & ev_res & (rf_d == 0)))
                            row_2x2[si, 2] = int(np.sum(ins & (~ev_res) & (rf_d == 1)))
                            row_2x2[si, 3] = int(np.sum(ins & (~ev_res) & (rf_d == 0)))

                    fp_full_list.append(fp_d)
                    s_full_list.append(cd_d)
                    o_full_list.append(ob_d)

                    b_idx = np.clip(np.rint((cd_d - 0.20) * 1000.0).astype(np.int32), 0, n_sbins - 1)
                    blk_bin_n.append(np.bincount(b_idx, minlength=n_sbins).astype(np.float64))
                    blk_bin_fp.append(np.bincount(b_idx, weights=fp_d, minlength=n_sbins))
                    blk_bin_o.append(np.bincount(b_idx, weights=ob_d, minlength=n_sbins))
                    blk_bin_fo.append(np.bincount(b_idx, weights=fp_d * ob_d, minlength=n_sbins))
                    Xb = np.column_stack([np.ones_like(cd_d), cd_d, cd_d * cd_d])
                    blk_xtx.append(Xb.T @ Xb)
                    blk_xto.append(Xb.T @ ob_d)
                    blk_sum_o2.append(float(np.dot(ob_d, ob_d)))

                blk_2x2_list.append(row_2x2)

        arr_2x2 = np.stack(blk_2x2_list, axis=0)
        event_block_2x2[act] = arr_2x2
        ev_sum_2x2 = arr_2x2.sum(axis=0)

        for si, (lo, hi) in enumerate(strata):
            a, b, c, dd = [int(x) for x in ev_sum_2x2[si]]
            strata_counts[si]["a_res_tp"] += a
            strata_counts[si]["b_res_fp"] += b
            strata_counts[si]["c_unres_tp"] += c
            strata_counts[si]["d_unres_fp"] += dd
            event_strata_2x2.append({
                "act": act,
                "cand_stratum": strata_labels[si],
                "a_res_tp": a,
                "b_res_fp": b,
                "c_unres_tp": c,
                "d_unres_fp": dd,
                "n_stratum": a + b + c + dd,
            })

        # Exact pixel-level point estimate using quadratic binomial logistic regression on binary FP
        fp_all = np.concatenate(fp_full_list)
        s_all = np.concatenate(s_full_list)
        o_all = np.concatenate(o_full_list)
        n_ev_det_px = int(len(fp_all))
        total_det_pixels += n_ev_det_px

        X_px = np.column_stack([np.ones_like(s_all), s_all, s_all * s_all])
        beta_fp_pt = _fit_binomial_logit_weighted(X_px, fp_all, np.ones_like(fp_all))
        p_hat_pt = 1.0 / (1.0 + np.exp(-np.clip(X_px @ beta_fp_pt, -30.0, 30.0)))
        res_fp_pt = fp_all - p_hat_pt
        beta_o_pt, *_ = np.linalg.lstsq(X_px, o_all, rcond=None)
        res_o_pt = o_all - X_px @ beta_o_pt
        r_pt = float(np.corrcoef(res_o_pt, res_fp_pt)[0, 1])

        # Also record OLS quadratic-residual partial r for direct traceability to V19 point estimates
        beta_fp_ols, *_ = np.linalg.lstsq(X_px, fp_all, rcond=None)
        r_ols_pt = float(np.corrcoef(res_o_pt, fp_all - X_px @ beta_fp_ols)[0, 1])

        # Refitted 640 m block-cluster bootstrap (B = 2,000) via block multiplicity weights
        M_n = np.stack(blk_bin_n, axis=0)      # (n_det_blocks, 801)
        M_fp = np.stack(blk_bin_fp, axis=0)    # (n_det_blocks, 801)
        M_o = np.stack(blk_bin_o, axis=0)      # (n_det_blocks, 801)
        M_fo = np.stack(blk_bin_fo, axis=0)    # (n_det_blocks, 801)
        M_xtx = np.stack(blk_xtx, axis=0)      # (n_det_blocks, 3, 3)
        M_xto = np.stack(blk_xto, axis=0)      # (n_det_blocks, 3)
        v_o2 = np.array(blk_sum_o2, dtype=np.float64)

        boot_rs = []
        for _ in range(n_boot):
            idx = rng_ev.integers(0, n_det_blocks, size=n_det_blocks)
            wb = np.bincount(idx, minlength=n_det_blocks).astype(np.float64)
            bn = wb @ M_n
            bfp = wb @ M_fp
            tot_fp = float(np.sum(bfp))
            tot_n = float(np.sum(bn))
            if tot_n < 10 or tot_fp <= 0.0 or tot_fp >= tot_n:
                continue
            # Refit binomial logit on resampled blocks
            b_log = _fit_binomial_logit_weighted(X_grid, bfp, bn)
            p_g = 1.0 / (1.0 + np.exp(-np.clip(X_grid @ b_log, -30.0, 30.0)))
            # Refit O regression on resampled blocks
            XtX_b = np.tensordot(wb, M_xtx, axes=(0, 0))
            Xto_b = wb @ M_xto
            bo_b, *_ = np.linalg.lstsq(XtX_b, Xto_b, rcond=None)
            o_hat_g = X_grid @ bo_b

            bo = wb @ M_o
            bfo = wb @ M_fo
            sum_o2_b = float(wb @ v_o2)

            # Exact residual moments across resampled pixels (up to 5e-4 s_grid quantization)
            # res_fp = fp - p_g; res_o = o - o_hat_g
            mean_rf = float(np.sum(bfp - bn * p_g) / tot_n)
            mean_ro = float(np.sum(bo - bn * o_hat_g) / tot_n)
            # sum((fp - p_g)^2) = sum(fp*(1 - 2*p_g) + n*p_g^2) since fp in {0,1} => fp^2 == fp
            sum_rf2 = float(np.sum(bfp * (1.0 - 2.0 * p_g) + bn * p_g * p_g))
            sum_ro2 = float(sum_o2_b - np.dot(Xto_b, bo_b))
            sum_rf_ro = float(np.sum(bfo - bo * p_g - bfp * o_hat_g + bn * p_g * o_hat_g))

            var_rf = sum_rf2 - tot_n * mean_rf * mean_rf
            var_ro = sum_ro2 - tot_n * mean_ro * mean_ro
            cov_r = sum_rf_ro - tot_n * mean_rf * mean_ro
            if var_rf > 1e-12 and var_ro > 1e-12:
                boot_rs.append(float(np.clip(cov_r / np.sqrt(var_rf * var_ro), -1.0, 1.0)))

        boot_arr = np.asarray(boot_rs, dtype=np.float64)
        ci_lo, ci_hi = [float(x) for x in np.percentile(boot_arr, [2.5, 97.5])]
        z_boot = np.arctanh(np.clip(boot_arr, -0.999999, 0.999999))
        se_z = float(np.std(z_boot, ddof=1))
        z_pt = float(np.arctanh(np.clip(r_pt, -0.999999, 0.999999)))
        raw_p = float(2.0 * stats.norm.sf(abs(z_pt / se_z))) if se_z > 0 else 1.0
        emp_p = float(min(1.0, 2.0 * min(np.mean(boot_arr <= 0.0), np.mean(boot_arr >= 0.0))))

        ev_corr_raw.append({
            "act": act,
            "country": country,
            "aoi_blocks_640m": n_aoi_blocks,
            "det_blocks_640m": n_det_blocks,
            "mixed_det_blocks_640m": n_mixed_det_blocks,
            "det_pixels": n_ev_det_px,
            "valid_bootstrap_replicates": int(len(boot_arr)),
            "inferentially_evaluable": bool(n_mixed_det_blocks >= 5),
            "partial_r_logit_prob_residual": round(r_pt, 4),
            "partial_r_ols_residual": round(r_ols_pt, 4),
            "ci_95_lo": round(ci_lo, 4),
            "ci_95_hi": round(ci_hi, 4),
            "raw_p_block_cluster": raw_p,
            "empirical_boot_p": emp_p,
        })

    # Apply Benjamini-Hochberg across all 8 events AND across the 7 inferentially evaluable events (excl. EMSR517 n_mixed=3)
    all_raw_p = [r["raw_p_block_cluster"] for r in ev_corr_raw]
    q_all_8 = _benjamini_hochberg(all_raw_p)
    eval_p = [r["raw_p_block_cluster"] if r["inferentially_evaluable"] else np.nan for r in ev_corr_raw]
    q_evaluable_7 = _benjamini_hochberg(eval_p)

    for idx_r, row in enumerate(ev_corr_raw):
        row["bh_q_all_8"] = float(q_all_8[idx_r])
        row["bh_q_evaluable_7"] = float(q_evaluable_7[idx_r]) if np.isfinite(q_evaluable_7[idx_r]) else None
        row["significant_bh_005_evaluable"] = bool(
            row["inferentially_evaluable"]
            and row["partial_r_logit_prob_residual"] < 0
            and row["bh_q_all_8"] < 0.05
            and (row["bh_q_evaluable_7"] is not None and row["bh_q_evaluable_7"] < 0.05)
        )

    # Analytical Mantel-Haenszel OR, Robins-Breslow-Greenland 95% CI, and Cochran-Mantel-Haenszel test across 32 strata
    R = S = 0.0
    term_P_ad = term_PQ = term_Q_bc = 0.0
    cmh_diff = cmh_var = 0.0
    n_nonempty = n_informative = 0
    for st in event_strata_2x2:
        a, b, c, dd = st["a_res_tp"], st["b_res_fp"], st["c_unres_tp"], st["d_unres_fp"]
        n = a + b + c + dd
        if n > 0:
            n_nonempty += 1
        r1, r2 = a + b, c + dd
        c1, c2 = a + c, b + dd
        if n > 0 and r1 > 0 and r2 > 0:
            ad_n = (a * dd) / n
            bc_n = (b * c) / n
            st["ad_over_n"] = round(ad_n, 6)
            st["bc_over_n"] = round(bc_n, 6)
            P = (a + dd) / n
            Q = (b + c) / n
            R += ad_n
            S += bc_n
            term_P_ad += P * ad_n
            term_PQ += P * bc_n + Q * ad_n
            term_Q_bc += Q * bc_n
        else:
            st["ad_over_n"] = 0.0
            st["bc_over_n"] = 0.0
        if n > 1 and r1 > 0 and r2 > 0 and c1 > 0 and c2 > 0:
            n_informative += 1
            cmh_diff += a - (r1 * c1) / n
            cmh_var += (r1 * r2 * c1 * c2) / (n * n * (n - 1.0))

    or_mh = R / S
    var_ln_or = term_P_ad / (2.0 * R * R) + term_PQ / (2.0 * R * S) + term_Q_bc / (2.0 * S * S)
    se_ln_or = float(np.sqrt(var_ln_or))
    rbg_ci_lo = float(np.exp(np.log(or_mh) - 1.96 * se_ln_or))
    rbg_ci_hi = float(np.exp(np.log(or_mh) + 1.96 * se_ln_or))
    cmh_chi2_cc = float((max(0.0, abs(cmh_diff) - 0.5) ** 2) / cmh_var)
    cmh_chi2_uncorr = float((cmh_diff ** 2) / cmh_var)
    cmh_p_cc = float(stats.chi2.sf(cmh_chi2_cc, df=1))
    cmh_p_uncorr = float(stats.chi2.sf(cmh_chi2_uncorr, df=1))

    # Spatial 640 m block-bootstrap CI & two-stage event-cluster bootstrap CI for OR_MH
    boot_mh_block = []
    for _ in range(n_boot):
        Rb = Sb = 0.0
        for act, _ in HELD_OUT:
            arr = event_block_2x2[act]
            ii = rng_mh.integers(0, len(arr), size=len(arr))
            ts = arr[ii].sum(axis=0).astype(np.float64)
            for si in range(len(strata)):
                a, b, c, dd = ts[si]
                n = a + b + c + dd
                if n > 0 and (a + b) > 0 and (c + dd) > 0:
                    Rb += (a * dd) / n
                    Sb += (b * c) / n
        if Sb > 0:
            boot_mh_block.append(Rb / Sb)
    boot_mh_block_arr = np.asarray(boot_mh_block, dtype=np.float64)
    mh_blk_lo, mh_blk_hi = [float(x) for x in np.percentile(boot_mh_block_arr, [2.5, 97.5])]
    mh_blk_p = float(min(1.0, 2.0 * min(np.mean(boot_mh_block_arr <= 1.0), np.mean(boot_mh_block_arr >= 1.0))))

    ev_keys = [act for act, _ in HELD_OUT]
    boot_mh_cluster = []
    for _ in range(n_boot):
        Rb = Sb = 0.0
        picked_evs = rng_cl.integers(0, len(ev_keys), size=len(ev_keys))
        for ei in picked_evs:
            arr = event_block_2x2[ev_keys[ei]]
            ii = rng_cl.integers(0, len(arr), size=len(arr))
            ts = arr[ii].sum(axis=0).astype(np.float64)
            for si in range(len(strata)):
                a, b, c, dd = ts[si]
                n = a + b + c + dd
                if n > 0 and (a + b) > 0 and (c + dd) > 0:
                    Rb += (a * dd) / n
                    Sb += (b * c) / n
        if Sb > 0:
            boot_mh_cluster.append(Rb / Sb)
    boot_mh_cluster_arr = np.asarray(boot_mh_cluster, dtype=np.float64)
    mh_cl_lo, mh_cl_hi = [float(x) for x in np.percentile(boot_mh_cluster_arr, [2.5, 97.5])]

    strata_summary = []
    for si, label in enumerate(strata_labels):
        c = strata_counts[si]
        a, b, cc, dd = c["a_res_tp"], c["b_res_fp"], c["c_unres_tp"], c["d_unres_fp"]
        r_tot = a + b
        u_tot = cc + dd
        r_prec = a / r_tot if r_tot > 0 else None
        u_prec = cc / u_tot if u_tot > 0 else None
        strata_summary.append({
            "cand_stratum": label,
            "res_total_det": r_tot,
            "a_res_tp": a,
            "b_res_fp": b,
            "res_precision": round(r_prec, 4) if r_prec is not None else None,
            "unres_total_det": u_tot,
            "c_unres_tp": cc,
            "d_unres_fp": dd,
            "unres_precision": round(u_prec, 4) if u_prec is not None else None,
            "stratum_total_n": r_tot + u_tot,
        })

    tot_a = sum(st["a_res_tp"] for st in event_strata_2x2)
    tot_b = sum(st["b_res_fp"] for st in event_strata_2x2)
    tot_c = sum(st["c_unres_tp"] for st in event_strata_2x2)
    tot_d = sum(st["d_unres_fp"] for st in event_strata_2x2)
    marginal_or = float((tot_a * tot_d) / (tot_b * tot_c)) if (tot_b * tot_c) > 0 else 0.0
    ev_R = ev_S = 0.0
    for act_k, _ in HELD_OUT:
        ev_sub = [st for st in event_strata_2x2 if st["act"] == act_k]
        ea = sum(x["a_res_tp"] for x in ev_sub)
        eb = sum(x["b_res_fp"] for x in ev_sub)
        ec = sum(x["c_unres_tp"] for x in ev_sub)
        ed = sum(x["d_unres_fp"] for x in ev_sub)
        en = ea + eb + ec + ed
        if en > 0 and (ea + eb) > 0 and (ec + ed) > 0:
            ev_R += (ea * ed) / en
            ev_S += (eb * ec) / en
    ev_only_or_mh = float(ev_R / ev_S) if ev_S > 0 else 0.0

    n_sig = sum(1 for r in ev_corr_raw if r["significant_bh_005_evaluable"])
    return {
        "total_predicted_positive_pixels": total_det_pixels,
        "mantel_haenszel_summary": {
            "odds_ratio_mh": round(float(or_mh), 4),
            "odds_ratio_mh_exact": float(or_mh),
            "odds_ratio_mh_3dp": round(float(or_mh), 3),
            "mh_numerator_sum_ad_over_n": round(float(R), 6),
            "mh_denominator_sum_bc_over_n": round(float(S), 6),
            "marginal_unadjusted_odds_ratio": round(marginal_or, 4),
            "event_only_stratified_odds_ratio_mh": round(ev_only_or_mh, 4),
            "rbg_analytical_ci_95": [round(rbg_ci_lo, 4), round(rbg_ci_hi, 4)],
            "spatial_640m_block_bootstrap_ci_95": [round(mh_blk_lo, 4), round(mh_blk_hi, 4)],
            "spatial_640m_block_bootstrap_two_sided_p": mh_blk_p,
            "hierarchical_event_cluster_ci_95": [round(mh_cl_lo, 4), round(mh_cl_hi, 4)],
            "cmh_chi2_continuity_corrected": round(cmh_chi2_cc, 2),
            "cmh_p_value_continuity_corrected": cmh_p_cc,
            "cmh_chi2_uncorrected": round(cmh_chi2_uncorr, 2),
            "cmh_p_value_uncorrected": cmh_p_uncorr,
            "n_events": len(HELD_OUT),
            "n_candidate_score_bins": len(strata),
            "total_strata_possible": len(HELD_OUT) * len(strata),
            "nonempty_strata": n_nonempty,
            "informative_cmh_strata": n_informative,
            "stratification": "Event (8) x Candidate-score stratum (4) = 32 strata",
        },
        "mantel_haenszel_odds_ratio_tp_given_event_and_score": round(float(or_mh), 3),
        "stratified_by_candidate_score": strata_summary,
        "event_x_score_strata_2x2": event_strata_2x2,
        "conditioning_method": (
            "Quadratic binomial logistic regression logit P(FP=1 | S_cand) = b0 + b1*S_cand + b2*S_cand^2 "
            "(probability-scale residual FP - p_hat) paired with quadratic OLS residualization of continuous O on "
            "(1, S_cand, S_cand^2), refitted inside each 640 m spatial block-cluster bootstrap replicate (B = 2,000), "
            "with Fisher-z block-cluster two-sided p-values and Benjamini-Hochberg FDR adjustment."
        ),
        "n_significant_negative_events_bh_005_evaluable": n_sig,
        "within_event_partial_corr_obs_vs_fp_controlling_score": ev_corr_raw,
    }


def evaluate_unrouted_partial_noncircularity(det_th: float = 0.20, obs_th: float = 0.50, seed: int = 42) -> list[dict]:
    """Evaluate holding regime routing fixed to Global Baseline (C=0) vs routed S_cand under disjoint O masks."""
    rng = np.random.default_rng(seed)
    ev_data = {}
    for act, _ in HELD_OUT:
        d = np.load(RASTER_DIR / f"{act}.npz")
        rv = d["ref_valid_mask"] > 0
        ref = d["ref_mask"][rv]
        cand = d["candidate_score"][rv].astype(np.float64)
        obs_full = d["obs_full"][rv].astype(np.float64)
        obs_g = d["obs_geom"][rv].astype(np.float64)
        obs_s = d["obs_scale"][rv].astype(np.float64)
        obs_d = d["obs_validity"][rv].astype(np.float64)
        obs_slope = d["obs_slope"][rv].astype(np.float64)

        s_w, m_n, _, m_r = _recover_fusion_components(d, rv)
        theta = (1.0 - obs_slope) * 15.0
        m_terr_global = np.where(obs_slope == 0.0, 0.0, np.clip(1.0 - np.maximum(0.0, theta - 8.0) / 7.0, 0.0, 1.0))
        s_global = np.clip(s_w * m_n * m_terr_global * m_r, 0.0, 1.0)

        ev_data[act] = {
            "ref": ref,
            "routed_cand": cand,
            "unrouted_global": s_global,
            "obs_full": obs_full,
            "o_exclusive_gsd": obs_g * obs_s * obs_d,
            "o_strict_gd": obs_g * obs_d,
            "k": int(np.sum(obs_full >= obs_th)),
        }

    combos = [
        ("Routed S_cand + Full Domain (100%)", "routed_cand", "all"),
        ("Routed S_cand + O_full >= 0.50 (48.69%)", "routed_cand", "obs_full"),
        ("Routed S_cand + O_exclusive (G*S*D, 48.69%)", "routed_cand", "o_exclusive_gsd"),
        ("Unrouted Global (C=0) + Full Domain (100%)", "unrouted_global", "all"),
        ("Unrouted Global (C=0) + Random (48.69%)", "unrouted_global", "random"),
        ("Unrouted Global (C=0) + O_exclusive (G*S*D, 48.69%)", "unrouted_global", "o_exclusive_gsd"),
        ("Unrouted Global (C=0) + O_strict (G*D only, 48.69%)", "unrouted_global", "o_strict_gd"),
    ]
    rows = []
    for label, sk, gm in combos:
        aps = []
        p_ref, p_sc = [], []
        tp = fp = fn = 0
        for act, _ in HELD_OUT:
            ed = ev_data[act]
            ref = ed["ref"]
            sc = ed[sk]
            k = ed["k"]
            if gm == "all":
                mask = np.ones(len(ref), dtype=bool)
            elif gm == "obs_full":
                mask = ed["obs_full"] >= obs_th
            elif gm == "random":
                idx = rng.choice(len(ref), size=k, replace=False)
                mask = np.zeros(len(ref), dtype=bool)
                mask[idx] = True
            else:
                order = np.argsort(-ed[gm], kind="mergesort")
                mask = np.zeros(len(ref), dtype=bool)
                mask[order[:k]] = True
            rm, sm = ref[mask], sc[mask]
            aps.append(compute_exact_average_precision(rm, sm))
            p_ref.append(rm)
            p_sc.append(sm)
            det = sm >= det_th
            tp += int(np.sum(det & (rm == 1)))
            fp += int(np.sum(det & (rm == 0)))
            fn += int(np.sum((~det) & (rm == 1)))
        rows.append({
            "configuration": label,
            "score_mode": sk,
            "gate_mode": gm,
            "macro_pr_auc": round(float(np.mean(aps)), 5),
            "pooled_pr_auc": round(float(compute_exact_average_precision(np.concatenate(p_ref), np.concatenate(p_sc))), 5),
            "tp": tp,
            "fp": fp,
            "fn": fn,
        })
    return rows


def main() -> None:
    cfg_op, raw_cfg, cfg_sha256 = load_operative_flood_config()
    det_th = float(cfg_op.default_detection_threshold)
    obs_th = float(raw_cfg["observability"]["resolvable_threshold_O"])

    print("=" * 118)
    print("  EARTH ONE FLOOD: FUSION FORMULATION SENSITIVITY, CMH STATS & PARTIAL NON-CIRCULARITY CONTROLS")
    print("=" * 118)
    fusion_rows = evaluate_fusion_sensitivity(det_th=det_th, obs_th=obs_th)
    print("\n[1] Alternative Evidence Fusion Formulations (9,727,871 Held-Out CEMS-Valid Pixels):")
    for r in fusion_rows:
        ps = "NA" if r["precision"] is None else f"{r['precision']*100:>5.2f}%"
        print(f"  {r['formulation']:<44} Macro={r['macro_pr_auc']:.5f} Pool={r['pooled_pr_auc']:.5f} Prec={ps} FP={r['fp']:,}")

    circ = evaluate_conditional_circularity_control(det_th=det_th, obs_th=obs_th)
    mhs = circ["mantel_haenszel_summary"]
    print("\n[2] Stratified 2x2 Mantel-Haenszel Analysis (32 Event x Score Strata, N=792,620 px):")
    print(f"  OR_MH = {mhs['odds_ratio_mh']:.4f} (RBG 95% CI: {mhs['rbg_analytical_ci_95']}; 640m Block-Boot 95% CI: {mhs['spatial_640m_block_bootstrap_ci_95']}; Event-Cluster 95% CI: {mhs['hierarchical_event_cluster_ci_95']})")
    print(f"  CMH chi2 (cc) = {mhs['cmh_chi2_continuity_corrected']:.2f} (p = {mhs['cmh_p_value_continuity_corrected']:.3e}); Block-boot two-sided p = {mhs['spatial_640m_block_bootstrap_two_sided_p']:.4f}")
    print(f"  Informative strata: {mhs['informative_cmh_strata']}/{mhs['total_strata_possible']}")
    for s in circ["stratified_by_candidate_score"]:
        print(f"  Stratum {s['cand_stratum']:<14}: Res a={s['a_res_tp']:,}, b={s['b_res_fp']:,} ({s['res_precision']*100:.2f}%) | Unres c={s['c_unres_tp']:,}, d={s['d_unres_fp']:,} ({s['unres_precision']*100:.2f}%)")

    print(f"\n[3] Event-Level Block-Clustered Partial Correlation (Sig Evaluable Events BH q<0.05: {circ['n_significant_negative_events_bh_005_evaluable']}):")
    for w in circ["within_event_partial_corr_obs_vs_fp_controlling_score"]:
        print(
            f"  {w['act']:<8} det_blk={w['det_blocks_640m']:>3d} (mix={w['mixed_det_blocks_640m']:>3d}) | "
            f"r={w['partial_r_logit_prob_residual']:+.4f} [{w['ci_95_lo']:+.4f}, {w['ci_95_hi']:+.4f}] | "
            f"raw_p={w['raw_p_block_cluster']:.3e} | BH_q8={w['bh_q_all_8']:.3e} | eval={w['inferentially_evaluable']} sig={w['significant_bh_005_evaluable']}"
        )

    unrouted = evaluate_unrouted_partial_noncircularity(det_th=det_th, obs_th=obs_th)
    print("\n[4] Unrouted Global-Baseline (C=0) Partial Non-Circularity Sensitivity:")
    for u in unrouted:
        print(f"  {u['configuration']:<54} Macro={u['macro_pr_auc']:.5f} Pool={u['pooled_pr_auc']:.5f} FP={u['fp']:,}")

    out = {
        "schema": "earth_one_flood_fusion_circularity_v1.1",
        "operative_config_sha256": cfg_sha256,
        "fusion_formulation_sensitivity": fusion_rows,
        "conditional_circularity_control": circ,
        "unrouted_partial_noncircularity_sensitivity": unrouted,
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\n[Saved]: {OUT_JSON}")

    csv_32_path = OUT_JSON.parent / "table_4e_32_strata_2x2.csv"
    with open(csv_32_path, "w", newline="", encoding="utf-8") as cf:
        writer = csv.DictWriter(
            cf,
            fieldnames=[
                "stratum_id",
                "event",
                "candidate_score_stratum",
                "a_resolvable_flood",
                "b_resolvable_background",
                "resolvable_precision",
                "c_unresolvable_flood",
                "d_unresolvable_background",
                "unresolvable_precision",
                "n_stratum",
                "mh_numerator_ad_over_n",
                "mh_denominator_bc_over_n",
            ],
        )
        writer.writeheader()
        for idx_s, st in enumerate(circ["event_x_score_strata_2x2"], 1):
            a, b, c_u, d_u, n_s = st["a_res_tp"], st["b_res_fp"], st["c_unres_tp"], st["d_unres_fp"], st["n_stratum"]
            writer.writerow({
                "stratum_id": idx_s,
                "event": st["act"],
                "candidate_score_stratum": st["cand_stratum"],
                "a_resolvable_flood": a,
                "b_resolvable_background": b,
                "resolvable_precision": f"{a/(a+b):.6f}" if (a + b) > 0 else "NA",
                "c_unresolvable_flood": c_u,
                "d_unresolvable_background": d_u,
                "unresolvable_precision": f"{c_u/(c_u+d_u):.6f}" if (c_u + d_u) > 0 else "NA",
                "n_stratum": n_s,
                "mh_numerator_ad_over_n": f"{st['ad_over_n']:.6f}",
                "mh_denominator_bc_over_n": f"{st['bc_over_n']:.6f}",
            })
    print(f"[Saved]: {csv_32_path}")


if __name__ == "__main__":
    main()
