#!/usr/bin/env python3
"""Executable Table 4A Real-EO Multi-Modal Baseline Evaluator (Unbiased Local UTM 10 m 1536x1536 Grids).

Evaluates unconstrained baselines (Single-Channel SAR Otsu, SAR Amplitude Change Detection,
Additive Linear Blending Mode A, Unconstrained Multiplicative Mode B) and Mode B + Observability Filter
(O >= 0.50) across the 8 held-out activations projected onto label-blind 1536 x 1536 local UTM 10 m grids
centered on pre-delineation CEMS areaOfInterestA polygons (data/flood_benchmark_rasters/{act}.npz).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Callable

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from earth_one.flood import load_operative_flood_config
from earth_one.flood_tristate import compute_exact_average_precision

RASTER_DIR = ROOT / "data" / "flood_benchmark_rasters"
MANIFEST_PATH = ROOT / "results" / "flood_v1.0" / "real_eo_extraction_manifest.json"
OUT_JSON = ROOT / "results" / "flood_v1.0" / "panel_a_baselines.json"

HELD_OUT_EVENTS = [
    ("EMSR348", "Mozambique"),
    ("EMSR468", "Italy Tanaro"),
    ("EMSR517", "Germany Moselle"),
    ("EMSR464", "Vietnam"),
    ("EMSR357", "India Mahanadi"),
    ("EMSR445", "Ukraine Prut"),
    ("EMSR567", "Australia Mary"),
    ("EMSR286", "Colombia Cauca"),
]


def compute_otsu_score_and_mask(d: dict) -> tuple[np.ndarray, np.ndarray]:
    """Single-channel Sentinel-1 VV post-event dark-water Otsu score & binary mask."""
    score = d["otsu_score"].astype(np.float32)
    mask = (d["valid_mask"] > 0) & (d["otsu_mask"] > 0)
    return score, mask


def compute_sar_change_score_and_mask(d: dict) -> tuple[np.ndarray, np.ndarray]:
    """Unconstrained SAR amplitude backscatter drop (Sentinel-1 VV+VH), ignoring DEM, optical & JRC."""
    sar_ev = d["sar_score"].astype(np.float32)
    sar_valid = d["sar_valid_mask"] > 0
    return sar_ev, sar_valid & (sar_ev >= 0.20)


def evaluate_method(
    stacks: dict[str, dict],
    events_subset: list[tuple[str, str]],
    name: str,
    extractor: Callable[[dict], tuple[np.ndarray, np.ndarray, np.ndarray]],
    note: str,
) -> dict:
    """Evaluate macro AP, true concatenated pixel-pooled AP, precision, recall, FP, and dual SRs."""
    event_rows = []
    pool_refs, pool_scores = [], []
    tot_tp = tot_fp = tot_fn = tot_n = tot_ref_pos = 0

    for act, country in events_subset:
        d = stacks[act]
        ref, score, pred_mask = extractor(d)
        ref_flat = ref.ravel().astype(np.uint8)
        sc_flat = score.ravel().astype(np.float32)
        pred_flat = pred_mask.ravel().astype(bool)

        n_px = ref_flat.size
        pos_px = int(np.sum(ref_flat == 1))
        prev = pos_px / n_px if n_px > 0 else 0.0

        tp = int(np.sum(pred_flat & (ref_flat == 1)))
        fp = int(np.sum(pred_flat & (ref_flat == 0)))
        fn = int(np.sum((~pred_flat) & (ref_flat == 1)))

        if 0 < pos_px < n_px:
            pr_val = compute_exact_average_precision(ref_flat, sc_flat)
        else:
            pr_val = 0.0
        sr_val = pr_val / prev if prev > 0 else 0.0

        pool_refs.append(ref_flat)
        pool_scores.append(sc_flat)

        tot_tp += tp
        tot_fp += fp
        tot_fn += fn
        tot_n += n_px
        tot_ref_pos += pos_px

        event_rows.append({
            "act": act,
            "country": country,
            "n_pixels": n_px,
            "ref_pos": pos_px,
            "prevalence": round(prev, 5),
            "pr_auc": round(pr_val, 5),
            "skill_ratio": round(sr_val, 2),
            "tp": tp,
            "fp": fp,
            "fn": fn,
        })

    cat_ref = np.concatenate(pool_refs)
    cat_sc = np.concatenate(pool_scores)
    pooled_prev = tot_ref_pos / tot_n if tot_n > 0 else 0.0
    pooled_pr = compute_exact_average_precision(cat_ref, cat_sc) if tot_ref_pos > 0 else 0.0

    macro_pr = float(np.mean([e["pr_auc"] for e in event_rows])) if event_rows else 0.0
    macro_sr = float(np.mean([e["skill_ratio"] for e in event_rows])) if event_rows else 0.0
    pooled_sr = pooled_pr / pooled_prev if pooled_prev > 0 else 0.0
    prec = tot_tp / (tot_tp + tot_fp) if (tot_tp + tot_fp) > 0 else 0.0
    rec = tot_tp / tot_ref_pos if tot_ref_pos > 0 else 0.0
    area_bias = (tot_tp + tot_fp) / tot_ref_pos if tot_ref_pos > 0 else 0.0

    return {
        "name": name,
        "macro_pr_auc": round(macro_pr, 5),
        "pooled_pr_auc": round(pooled_pr, 5),
        "pooled_prevalence": round(pooled_prev, 5),
        "sr_pool": round(pooled_sr, 2),
        "sr_macro": round(macro_sr, 2),
        "mean_event_skill_ratio": round(macro_sr, 2),
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "tp_pixels": tot_tp,
        "fp_pixels": tot_fp,
        "fn_pixels": tot_fn,
        "evaluated_pixels": tot_n,
        "area_bias": round(area_bias, 2),
        "note": note,
        "events": event_rows,
    }


def main() -> None:
    cfg_op, raw_cfg, cfg_sha256 = load_operative_flood_config()
    det_th = float(cfg_op.default_detection_threshold)
    obs_th = float(raw_cfg["observability"]["resolvable_threshold_O"])
    px_res = float(raw_cfg["grid_contract"]["pixel_resolution_m"])

    stacks: dict[str, dict] = {}
    for act, _ in HELD_OUT_EVENTS:
        p = RASTER_DIR / f"{act}.npz"
        if not p.exists():
            raise FileNotFoundError(
                f"Missing benchmark stack {p}. Run `python scripts/extract_real_eo_validation_stacks.py` first."
            )
        d = dict(np.load(p))
        assert "utm_crs" in d and "pixel_resolution_m" in d and np.isclose(float(d["pixel_resolution_m"]), px_res), (
            f"{p} is not on a local UTM {px_res}m grid. Re-run `python scripts/extract_real_eo_validation_stacks.py --force`."
        )
        stacks[act] = d

    total_domain_px = sum(
        int(np.sum(stacks[act]["ref_valid_mask"] > 0)) if "ref_valid_mask" in stacks[act] else int(stacks[act]["ref_mask"].size)
        for act, _ in HELD_OUT_EVENTS
    )

    def _rv(d: dict) -> np.ndarray:
        return (d["ref_valid_mask"] > 0) if "ref_valid_mask" in d else np.ones_like(d["ref_mask"], dtype=bool)

    def ext_otsu(d: dict):
        rv = _rv(d)
        sc, mk = compute_otsu_score_and_mask(d)
        return d["ref_mask"][rv], sc[rv], mk[rv]

    def ext_sar_chg(d: dict):
        rv = _rv(d)
        sar_ev = d["sar_score"].astype(np.float32)
        sar_valid = d["sar_valid_mask"] > 0
        return d["ref_mask"][rv], sar_ev[rv], (sar_valid & (sar_ev >= det_th))[rv]

    def ext_mode_a(d: dict):
        rv = _rv(d)
        sc = d["mode_a_score"].astype(np.float32)
        mk = (d["valid_mask"] > 0) & (sc >= det_th)
        return d["ref_mask"][rv], sc[rv], mk[rv]

    def ext_mode_b_full(d: dict):
        rv = _rv(d)
        sc = d["candidate_score"].astype(np.float32)
        mk = (d["valid_mask"] > 0) & (sc >= det_th)
        return d["ref_mask"][rv], sc[rv], mk[rv]

    def ext_mode_b_obs(d: dict):
        rv = _rv(d)
        is_res = rv & (d["obs_full"] >= obs_th)
        sc = d["candidate_score"][is_res].astype(np.float32)
        mk = sc >= det_th
        return d["ref_mask"][is_res], sc, mk

    specs = [
        ("Single-Channel SAR Otsu (S1)", ext_otsu, "Unconstrained S1 VV post-event Otsu threshold"),
        ("SAR Amplitude Change Detection", ext_sar_chg, "Unconstrained dual-pol delta-sigma0 change score"),
        ("Additive Linear Blending (Mode A)", ext_mode_a, "Weighted additive linear combination (slope penalty bypassed)"),
        ("Unconstrained Multi-Modal Fusion (Mode B)", ext_mode_b_full, "Gated 5-channel fusion without observability filtering (O >= 0.00)"),
        ("Mode B + Observability Filter (O >= 0.50)", ext_mode_b_obs, "Gated 5-channel fusion evaluated strictly in resolvable domain"),
    ]
    rows = [evaluate_method(stacks, HELD_OUT_EVENTS, n, fn, nt) for n, fn, nt in specs]

    primary_24h_rows = []
    primary_24h_acts = []
    if MANIFEST_PATH.exists():
        m_ev = {e["activation"]: e for e in json.loads(MANIFEST_PATH.read_text(encoding="utf-8")).get("events", [])}
        primary_24h_acts = [(a, c) for a, c in HELD_OUT_EVENTS if m_ev.get(a, {}).get("qualifies_24h", False)]
        if primary_24h_acts:
            primary_24h_rows = [evaluate_method(stacks, primary_24h_acts, n, fn, nt) for n, fn, nt in specs]

    print("=" * 128)
    print(f"  EARTH ONE FLOOD: REAL EO TABLE 4 PANEL A BASELINE BENCHMARK (N = 8 HELD-OUT EVENTS, {total_domain_px:,} PX)")
    print("  PR-AUC Estimator: exact average_precision_score")
    print("=" * 128)
    print(f"{'Method':<43} {'Macro AP':<10} {'Pool AP':<10} {'SR_pool':<9} {'MeanEvSR':<9} {'FP Pixels':<11} {'Area Bias':<10} {'Coverage'}")
    print("-" * 128)
    for r in rows:
        cov = r["evaluated_pixels"] / total_domain_px * 100.0
        print(
            f"{r['name']:<43} {r['macro_pr_auc']:<10.5f} {r['pooled_pr_auc']:<10.5f} "
            f"{r['sr_pool']:>5.2f}x   {r['mean_event_skill_ratio']:>5.2f}x   {r['fp_pixels']:<11,} "
            f"{r['area_bias']:>5.2f}x     {cov:>5.1f}%"
        )

    sample_shape = stacks[HELD_OUT_EVENTS[0][0]]["ref_mask"].shape
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(
        json.dumps(
            {
                "schema": "earth_one_panel_a_real_eo_utm10m_v3.1",
                "operative_config_sha256": cfg_sha256,
                "pr_auc_estimator": "sklearn.metrics.average_precision_score",
                "sensor_modalities": "Sentinel-1 RTC (VV+VH) + Sentinel-2 L2A (SCL {4,5,6} MNDWI/NDWI) + Copernicus GLO-30 DEM + JRC GSW + Live Open-Meteo ERA5 hourly climatology",
                "grid_contract": f"{sample_shape[0]} x {sample_shape[1]} pixels at {px_res} m x {px_res} m in activation local UTM CRS centered on CEMS areaOfInterestA",
                "total_domain_pixels": total_domain_px,
                "source_stacks": str(RASTER_DIR.relative_to(ROOT)),
                "methods": rows,
                "primary_24h_activations": [a for a, _ in primary_24h_acts],
                "primary_24h_methods": primary_24h_rows,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"\n[Saved] {OUT_JSON}")


if __name__ == "__main__":
    main()
