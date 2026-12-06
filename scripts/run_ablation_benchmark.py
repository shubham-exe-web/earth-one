"""
Execute M1-M6 ablation benchmark on real S1+S2 validation chips and run
paired McNemar's test (classification) and Wilcoxon signed-rank test (latency/F1).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon
from statsmodels.stats.contingency_tables import mcnemar

from earth_one.forest.config import DEFAULT_FOREST_CONFIG, ForestConfig
from earth_one.forest.fusion import fuse_evidence_arrays


def fuse_ablation_mode(
    mode: str,
    e_opt: np.ndarray,
    e_sar: np.ndarray,
    o_opt: np.ndarray,
    o_sar: np.ndarray,
    scl_valid: np.ndarray,
    sar_geom_valid: np.ndarray,
    p_cloud: np.ndarray,
    cfg: ForestConfig = DEFAULT_FOREST_CONFIG,
) -> tuple[np.ndarray, np.ndarray]:
    """Dispatch M1-M6 fusion rules on identical per-epoch evidence arrays."""
    if mode == "M1_optical_binary_scl":
        return np.where(scl_valid, e_opt, 0.0).astype(np.float32), scl_valid

    if mode == "M2_sar_only_raw":
        return e_sar.astype(np.float32), np.ones_like(e_sar, dtype=bool)

    if mode == "M3_binary_scl_hard_sar_fallback":
        use_opt = scl_valid
        use_sar = (~scl_valid) & sar_geom_valid
        e_out = np.where(use_opt, e_opt, np.where(use_sar, e_sar, 0.0)).astype(np.float32)
        return e_out, (use_opt | use_sar)

    if mode == "M4_binary_scl_unweighted_blend":
        both = scl_valid & sar_geom_valid
        e_out = np.where(
            both,
            0.5 * (e_opt + e_sar),
            np.where(scl_valid, e_opt, np.where(sar_geom_valid, e_sar, 0.0)),
        ).astype(np.float32)
        return e_out, (scl_valid | sar_geom_valid)

    if mode == "M5_s2cloudless_threshold_sar":
        opt_ok = p_cloud <= 0.30
        w_o = np.where(opt_ok, cfg.weights.optical, 0.0).astype(np.float32)
        w_s = np.where(sar_geom_valid, cfg.weights.sar, 0.0).astype(np.float32)
        denom = w_o + w_s
        valid = denom > 0.0
        e_out = np.zeros_like(e_opt, dtype=np.float32)
        np.divide(w_o * e_opt + w_s * e_sar, denom, out=e_out, where=valid)
        return e_out, valid

    if mode == "M6_earth_one_continuous_O":
        return fuse_evidence_arrays(
            e_opt=e_opt,
            e_sar=e_sar,
            o_opt=o_opt,
            o_sar=o_sar,
            config=cfg,
        )

    raise ValueError(f"Unknown ablation mode: {mode}")


def run_paired_significance_tests(
    y_true: np.ndarray,
    preds_by_mode: dict[str, np.ndarray],
    latencies_by_mode: dict[str, np.ndarray],
    baseline_modes: list[str],
    proposed_mode: str = "M6_earth_one_continuous_O",
) -> pd.DataFrame:
    """Paired McNemar (accuracy) and Wilcoxon signed-rank (event latency) tests."""
    rows = []
    m6_correct = preds_by_mode[proposed_mode] == y_true
    m6_lat = latencies_by_mode[proposed_mode]

    for base in baseline_modes:
        base_correct = preds_by_mode[base] == y_true
        b_cnt = int(np.sum(m6_correct & ~base_correct))  # M6 right, baseline wrong
        c_cnt = int(np.sum(~m6_correct & base_correct))  # M6 wrong, baseline right
        table = [
            [int(np.sum(m6_correct & base_correct)), b_cnt],
            [c_cnt, int(np.sum(~m6_correct & ~base_correct))],
        ]
        mc = mcnemar(table, exact=(b_cnt + c_cnt) < 25, correction=True)

        # Paired latency comparison on jointly detected events
        base_lat = latencies_by_mode[base]
        joint = np.isfinite(m6_lat) & np.isfinite(base_lat)
        if np.sum(joint) >= 5 and not np.allclose(m6_lat[joint], base_lat[joint]):
            w_stat, w_pval = wilcoxon(base_lat[joint] - m6_lat[joint], alternative="greater")
            med_delta_days = float(np.median(base_lat[joint] - m6_lat[joint]))
        else:
            w_stat, w_pval, med_delta_days = np.nan, np.nan, np.nan

        rows.append({
            "comparison": f"{proposed_mode} vs {base}",
            "m6_only_correct": b_cnt,
            "baseline_only_correct": c_cnt,
            "mcnemar_stat": float(mc.statistic),
            "mcnemar_p_value": float(mc.pvalue),
            "median_latency_reduction_days": med_delta_days,
            "wilcoxon_stat": float(w_stat) if np.isfinite(w_stat) else None,
            "wilcoxon_p_value": float(w_pval) if np.isfinite(w_pval) else None,
        })

    return pd.DataFrame(rows)
