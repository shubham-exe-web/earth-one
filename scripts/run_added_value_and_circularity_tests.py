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
2. Conditional Circularity Control (Major Comment 8):
   - Fixed Candidate-Score Stratification across predicted positives (S_cand >= 0.20):
     compares empirical precision & false-positive rate between O >= 0.50 and O < 0.50
     within matched S_cand strata [0.20, 0.30), [0.30, 0.45), [0.45, 0.65), [0.65, 1.00],
     computing the pooled Mantel-Haenszel odds ratio and within-event logistic/OLS regression
     controlling for event fixed effects and candidate score.
"""

from __future__ import annotations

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
        K = np.where(m_terr > 1e-6, cand / (m_terr * m_rain), 0.0)
        disc = np.maximum(0.0, L * L - 4.0 * w_water * 0.20 * K)
        u1 = (L - np.sqrt(disc)) / 2.0
        u2 = (L + np.sqrt(disc)) / 2.0
        n1, n2 = u1 / 0.20, u2 / 0.20
        s1 = np.where(w_water > 0, (L - u1) / w_water, 0.0)
        s2 = np.where(w_water > 0, (L - u2) / w_water, 0.0)
        v1 = (n1 >= -1e-4) & (n1 <= 1.001) & (s1 >= -1e-4) & (s1 <= 1.001)
        v2 = (n2 >= -1e-4) & (n2 <= 1.001) & (s2 >= -1e-4) & (s2 <= 1.001)
        # Prefer root yielding M_nov closest to 1.0 (physical background prevalence ~95%) if both roots valid
        pick1 = v1 & ((~v2) | (np.abs(n1 - 1.0) <= np.abs(n2 - 1.0)))
        n_opt = np.where(pick1, n1, n2)
        s_opt = np.where(pick1, s1, s2)
        sar_nov = np.clip((L - 0.35 * sar) / 0.20, 0.0, 1.0)
        m_nov = np.where(opt_v, np.clip(n_opt, 0.0, 1.0), sar_nov)
        s_water = np.where(opt_v, np.clip(s_opt, 0.0, 1.0), np.where(sar_v, sar, 0.0))
    else:
        # In coastal events here, opt_valid is <= 0.48%; where sar valid use sar, with fallback on remaining rare opt pixels
        sar_only_w = np.where(sar_v, sar, 0.0)
        m_nov = np.clip((L - 0.35 * sar_only_w) / 0.20, 0.0, 1.0)
        denom = m_nov * m_terr * m_rain
        s_water = np.where(opt_v & (denom > 1e-6), np.clip(cand / denom, 0.0, 1.0), sar_only_w)

    return s_water, m_nov, m_terr, m_rain


def evaluate_fusion_sensitivity(det_th: float = 0.20, obs_th: float = 0.50) -> list[dict]:
    """Compare Multiplicative Gating vs Additive Linear, Geometric Mean (raw & rescaled), Weighted GMean & Min T-Norm."""
    stacks = {}
    for act, country in HELD_OUT:
        d = np.load(RASTER_DIR / f"{act}.npz")
        rv = (d["ref_valid_mask"] > 0).ravel()
        ref = d["ref_mask"].ravel()[rv]
        cand = d["candidate_score"].ravel()[rv].astype(np.float64)
        modea = d["mode_a_score"].ravel()[rv].astype(np.float64)
        obs = d["obs_full"].ravel()[rv].astype(np.float64)
        s_w, m_n, m_t, m_r = _recover_fusion_components(d, (d["ref_valid_mask"] > 0))
        s_w, m_n, m_t, m_r = s_w.ravel(), m_n.ravel(), m_t.ravel(), m_r.ravel()

        gmean = np.power(np.clip(s_w * m_n * m_t * m_r, 0.0, 1.0), 0.25)
        wgmean = (np.power(np.clip(s_w, 0.0, 1.0), 0.60) * np.power(np.clip(m_n, 0.0, 1.0), 0.20)
                  * np.power(np.clip(m_t, 0.0, 1.0), 0.10) * np.power(np.clip(m_r, 0.0, 1.0), 0.10))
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
        ev_aps_f, ev_aps_r = [], []
        pool_ref, pool_sc = [], []
        tp = fp = fn = 0
        n_pos_tot = 0
        for act, _ in HELD_OUT:
            st = stacks[act]
            mask = (st["obs"] >= obs_th) if use_obs_gate else np.ones_like(st["ref"], dtype=bool)
            ref = st["ref"][mask]
            sc = st[key][mask]
            ap = compute_exact_average_precision(ref, sc)
            ev_aps_f.append(ap)
            pool_ref.append(ref)
            pool_sc.append(sc)
            det = sc >= th
            is_pos = ref == 1
            tp += int(np.sum(det & is_pos))
            fp += int(np.sum(det & (~is_pos)))
            fn += int(np.sum((~det) & is_pos))
            n_pos_tot += int(np.sum(is_pos))

        pooled_ap = compute_exact_average_precision(np.concatenate(pool_ref), np.concatenate(pool_sc))
        macro_ap = float(np.mean(ev_aps_f))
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


def evaluate_conditional_circularity_control(det_th: float = 0.20, obs_th: float = 0.50) -> dict:
    """Test whether O >= 0.50 suppresses FPs and raises precision WITHIN identical S_cand strata and fixed event IDs."""
    strata = [(0.20, 0.30), (0.30, 0.45), (0.45, 0.65), (0.65, 1.01)]
    strata_counts = {s: {"res_tp": 0, "res_fp": 0, "unres_tp": 0, "unres_fp": 0} for s in strata}

    # For within-event partial correlation of O with correctness among predicted positives (S >= 0.20)
    ev_rows = []
    mh_num = 0.0
    mh_den = 0.0
    total_det_pixels = 0

    for act, country in HELD_OUT:
        d = np.load(RASTER_DIR / f"{act}.npz")
        rv = (d["ref_valid_mask"] > 0).ravel()
        ref = d["ref_mask"].ravel()[rv]
        cand = d["candidate_score"].ravel()[rv]
        obs = d["obs_full"].ravel()[rv]

        det = cand >= det_th
        ref_d = ref[det]
        cand_d = cand[det]
        obs_d = obs[det]
        total_det_pixels += int(np.sum(det))

        # Per-event stratum accumulation (Mantel-Haenszel across event x score stratum!)
        ev_res = obs_d >= obs_th
        for (lo, hi) in strata:
            in_s = (cand_d >= lo) & (cand_d < hi)
            r_tp = int(np.sum(in_s & ev_res & (ref_d == 1)))
            r_fp = int(np.sum(in_s & ev_res & (ref_d == 0)))
            u_tp = int(np.sum(in_s & (~ev_res) & (ref_d == 1)))
            u_fp = int(np.sum(in_s & (~ev_res) & (ref_d == 0)))
            strata_counts[(lo, hi)]["res_tp"] += r_tp
            strata_counts[(lo, hi)]["res_fp"] += r_fp
            strata_counts[(lo, hi)]["unres_tp"] += u_tp
            strata_counts[(lo, hi)]["unres_fp"] += u_fp

            N_k = r_tp + r_fp + u_tp + u_fp
            if N_k > 0 and (r_tp + r_fp) > 0 and (u_tp + u_fp) > 0:
                mh_num += (r_tp * u_fp) / N_k
                mh_den += (u_tp * r_fp) / N_k

        # Within-event correlation of continuous O with FP indicator (controlling for S_cand via residualization)
        if np.sum(det) >= 50 and np.std(obs_d) > 1e-6 and np.std(cand_d) > 1e-6 and np.std(ref_d) > 1e-6:
            fp_ind = (ref_d == 0).astype(np.float64)
            # OLS residualize fp_ind and obs_d on linear+quadratic cand_d
            X = np.column_stack([np.ones_like(cand_d), cand_d, cand_d ** 2])
            beta_fp, *_ = np.linalg.lstsq(X, fp_ind, rcond=None)
            beta_obs, *_ = np.linalg.lstsq(X, obs_d, rcond=None)
            res_fp = fp_ind - X @ beta_fp
            res_obs = obs_d - X @ beta_obs
            part_r, part_p = stats.pearsonr(res_obs, res_fp)
            ev_rows.append({
                "act": act,
                "country": country,
                "det_pixels": int(np.sum(det)),
                "partial_r_obs_vs_fp_given_cand": round(float(part_r), 4),
                "partial_p": float(part_p),
            })

    strata_summary = []
    for (lo, hi) in strata:
        c = strata_counts[(lo, hi)]
        r_tot = c["res_tp"] + c["res_fp"]
        u_tot = c["unres_tp"] + c["unres_fp"]
        r_prec = c["res_tp"] / r_tot if r_tot > 0 else None
        u_prec = c["unres_tp"] / u_tot if u_tot > 0 else None
        r_fpr = c["res_fp"] / r_tot if r_tot > 0 else None
        u_fpr = c["unres_fp"] / u_tot if u_tot > 0 else None
        strata_summary.append({
            "cand_stratum": f"[{lo:.2f}, {min(hi, 1.0):.2f}{']' if hi > 1.0 else ')'}",
            "res_total_det": r_tot,
            "res_tp": c["res_tp"],
            "res_fp": c["res_fp"],
            "res_precision": round(r_prec, 4) if r_prec is not None else None,
            "res_fp_fraction": round(r_fpr, 4) if r_fpr is not None else None,
            "unres_total_det": u_tot,
            "unres_tp": c["unres_tp"],
            "unres_fp": c["unres_fp"],
            "unres_precision": round(u_prec, 4) if u_prec is not None else None,
            "unres_fp_fraction": round(u_fpr, 4) if u_fpr is not None else None,
        })

    mh_or = (mh_num / mh_den) if mh_den > 0 else None
    return {
        "total_predicted_positive_pixels": total_det_pixels,
        "mantel_haenszel_odds_ratio_tp_given_event_and_score": round(float(mh_or), 3) if mh_or is not None else None,
        "stratified_by_candidate_score": strata_summary,
        "within_event_partial_corr_obs_vs_fp_controlling_score": ev_rows,
    }


def main() -> None:
    cfg_op, raw_cfg, cfg_sha256 = load_operative_flood_config()
    det_th = float(cfg_op.default_detection_threshold)
    obs_th = float(raw_cfg["observability"]["resolvable_threshold_O"])

    print("=" * 115)
    print("  EARTH ONE FLOOD: FUSION FORMULATION SENSITIVITY & CONDITIONAL CIRCULARITY CONTROL")
    print("=" * 115)
    fusion_rows = evaluate_fusion_sensitivity(det_th=det_th, obs_th=obs_th)
    print("\n[1] Alternative Evidence Fusion Formulations (9,727,871 Held-Out CEMS-Valid Pixels):")
    print(f"{'Formulation':<44} {'MacroAP':<9} {'PoolAP':<9} {'Prec':<8} {'Rec':<8} {'F1':<8} {'FP Pixels':<11} {'Bias'}")
    print("-" * 115)
    for r in fusion_rows:
        ps = "NA" if r["precision"] is None else f"{r['precision']*100:>5.2f}%"
        print(f"{r['formulation']:<44} {r['macro_pr_auc']:<9.5f} {r['pooled_pr_auc']:<9.5f} {ps:<8} {r['recall']*100:>5.2f}%  {r['f1']:<8.4f} {r['fp']:<11,} {r['area_bias']:>5.2f}x")

    circ = evaluate_conditional_circularity_control(det_th=det_th, obs_th=obs_th)
    print("\n[2] Conditional Circularity Test Within Fixed S_cand Strata (S >= 0.20, Stratified across Events & Score):")
    print(f"  Mantel-Haenszel Odds Ratio (True Flood vs FP for O >= 0.50 vs O < 0.50, stratified by Event x Score): {circ['mantel_haenszel_odds_ratio_tp_given_event_and_score']}")
    for s in circ["stratified_by_candidate_score"]:
        rp = "NA" if s["res_precision"] is None else f"{s['res_precision']*100:.2f}%"
        up = "NA" if s["unres_precision"] is None else f"{s['unres_precision']*100:.2f}%"
        print(f"  {s['cand_stratum']:<14} | O>=0.50: det={s['res_total_det']:<7,} Prec={rp:<7} | O<0.50: det={s['unres_total_det']:<7,} Prec={up}")
    print("\n  Within-Event Partial Corr(O, FP | S_cand, S_cand^2) among predicted positives:")
    for w in circ["within_event_partial_corr_obs_vs_fp_controlling_score"]:
        print(f"    {w['act']} ({w['country']}): det={w['det_pixels']:,}, partial_r(O, FP | S_cand) = {w['partial_r_obs_vs_fp_given_cand']:+.4f} (p={w['partial_p']:.2e})")

    out = {
        "schema": "earth_one_flood_fusion_circularity_v1.0",
        "operative_config_sha256": cfg_sha256,
        "fusion_formulation_sensitivity": fusion_rows,
        "conditional_circularity_control": circ,
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\n[Saved]: {OUT_JSON}")


if __name__ == "__main__":
    main()
