#!/usr/bin/env python3
"""Earth One Flood: Dynamic Leave-One-Observability-Component-Out (LOCO) Ablation Runner.

Directly loads 2D raster tensors from data/flood_benchmark_rasters/ across all 8
held-out validation activations, dynamically computes each ablated observability configuration
from the real EO arrays at strict MATCHED COVERAGE per event (O_full >= 0.50).

Generates results/flood_v1.0/ablation_results.json directly from the experimental tensors.
"""

import json
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from earth_one.flood import load_operative_flood_config
from earth_one.flood_tristate import compute_exact_average_precision

RASTER_DIR = ROOT / "data" / "flood_benchmark_rasters"
MANIFEST_PATH = ROOT / "results" / "flood_v1.0" / "real_eo_extraction_manifest.json"
OUT_JSON = ROOT / "results" / "flood_v1.0" / "ablation_results.json"

HELD_OUT_ACTIVATIONS = [
    ("EMSR348", "Mozambique"),
    ("EMSR468", "Italy Tanaro"),
    ("EMSR517", "Germany Moselle"),
    ("EMSR464", "Vietnam"),
    ("EMSR357", "India Mahanadi"),
    ("EMSR445", "Ukraine Prut"),
    ("EMSR567", "Australia Mary"),
    ("EMSR286", "Colombia Cauca"),
]


def _select_top_k_mask(scores: np.ndarray, target_n: int) -> np.ndarray:
    """Select exact top-k pixels in O(N) time with deterministic tie-breaking."""
    n = scores.size
    if target_n <= 0:
        return np.zeros(n, dtype=bool)
    if target_n >= n:
        return np.ones(n, dtype=bool)
    # kth largest element using partition on negated array
    cut = -float(np.partition(-scores, target_n - 1)[target_n - 1])
    res_mask = scores >= cut
    n_sel = int(np.sum(res_mask))
    if n_sel > target_n:
        excess = n_sel - target_n
        tie_indices = np.where(scores == cut)[0]
        res_mask[tie_indices[:excess]] = False
    return res_mask


def load_all_events():
    events = []
    for act, country in HELD_OUT_ACTIVATIONS:
        fpath = RASTER_DIR / f"{act}.npz"
        assert fpath.exists(), f"Missing raster file: {fpath}"
        d = np.load(fpath)
        rv = (d["ref_valid_mask"] > 0).ravel() if "ref_valid_mask" in d else np.ones(d["ref_mask"].size, dtype=bool)
        events.append({
            "act": act,
            "country": country,
            "ref": d["ref_mask"].ravel()[rv],
            "pred": d["candidate_score"].ravel()[rv],
            "scale": d["obs_scale"].ravel()[rv],
            "water": d["obs_water"].ravel()[rv],
            "geom": d["obs_geom"].ravel()[rv],
            "slope": d["obs_slope"].ravel()[rv],
            "valid": d["obs_validity"].ravel()[rv],
            "obs_full": d["obs_full"].ravel()[rv],
            "otsu_score": d["otsu_score"].ravel()[rv],
            "otsu_mask": d["otsu_mask"].ravel()[rv],
            "valid_mask": d["valid_mask"].ravel()[rv],
            "opt_valid": d["opt_valid_mask"].ravel()[rv].astype(np.float32),
            "sar_valid": d["sar_valid_mask"].ravel()[rv].astype(np.float32),
            "weight": (d["eval_weight"].ravel() if "eval_weight" in d else np.ones(d["ref_mask"].size, dtype=np.float32))[rv],
        })
    return events


def evaluate_configuration(
    events,
    obs_fn,
    is_random=False,
    seed=42,
    score_key="pred",
    det_th=0.20,
    obs_th=0.50,
    use_otsu_binary=False,
):
    """Dynamically evaluates AP, skill ratios, precision, recall, and FP across events at exact matched coverage."""
    rng = np.random.RandomState(seed)
    event_metrics = []
    pooled_refs = []
    pooled_preds = []
    pooled_weights = []
    total_fp = 0
    total_tp = 0
    total_fn = 0
    total_res_pixels = 0
    total_res_pos = 0

    for ev in events:
        ref = ev["ref"]
        pred = ev[score_key]
        weight = ev["weight"]
        target_n = int(np.sum(ev["obs_full"] >= obs_th))

        if is_random:
            rand_scores = rng.uniform(0.0, 1.0, size=ref.shape)
            res_mask = _select_top_k_mask(rand_scores, target_n)
        elif obs_fn is None:
            res_mask = (ev["obs_full"] >= obs_th)
        else:
            obs = obs_fn(ev)
            res_mask = _select_top_k_mask(obs, target_n)

        n_res = int(np.sum(res_mask))
        ref_res = ref[res_mask]
        pred_res = pred[res_mask]
        weight_res = weight[res_mask]
        n_pos_res = int(np.sum(ref_res == 1))
        pooled_refs.append(ref_res)
        pooled_preds.append(pred_res)
        pooled_weights.append(weight_res)

        if use_otsu_binary:
            det_res = (ev["otsu_mask"][res_mask] > 0) & (ev["valid_mask"][res_mask] > 0)
        else:
            det_res = (pred_res >= det_th)
        tp = int(np.sum(det_res & (ref_res == 1)))
        fp = int(np.sum(det_res & (ref_res == 0)))
        fn = int(np.sum((~det_res) & (ref_res == 1)))

        total_tp += tp
        total_fp += fp
        total_fn += fn
        total_res_pixels += n_res
        total_res_pos += n_pos_res

        if n_pos_res == 0 or n_res == 0:
            pr_val = 0.0
            prev_val = 0.0
            sr_val = 0.0
        else:
            pr_val = compute_exact_average_precision(ref_res, pred_res, sample_weight=weight_res)
            prev_val = n_pos_res / n_res
            sr_val = pr_val / prev_val if prev_val > 0 else 0.0

        event_metrics.append({
            "act": ev["act"],
            "country": ev["country"],
            "res_pixels": n_res,
            "res_pos": n_pos_res,
            "res_prev": round(prev_val, 4),
            "pr_auc": round(pr_val, 5),
            "skill_ratio": round(sr_val, 2),
            "tp": tp,
            "fp": fp,
            "fn": fn
        })

    macro_pr_auc = float(np.mean([m["pr_auc"] for m in event_metrics]))
    macro_prev = float(np.mean([n_pos / n_r for n_pos, n_r in [(m["res_pos"], m["res_pixels"]) for m in event_metrics] if n_r > 0]))
    macro_skill_ratio = float(np.mean([m["skill_ratio"] for m in event_metrics]))
    pooled_prev = total_res_pos / total_res_pixels if total_res_pixels > 0 else 0.0
    if pooled_refs and total_res_pos > 0:
        cat_ref = np.concatenate(pooled_refs)
        cat_pred = np.concatenate(pooled_preds)
        cat_weight = np.concatenate(pooled_weights)
        pooled_pr_auc = compute_exact_average_precision(cat_ref, cat_pred, sample_weight=cat_weight)
    else:
        pooled_pr_auc = 0.0
    pooled_skill_ratio = pooled_pr_auc / pooled_prev if pooled_prev > 0 else 0.0
    prec = total_tp / (total_tp + total_fp) if (total_tp + total_fp) > 0 else 0.0
    rec = total_tp / (total_tp + total_fn) if (total_tp + total_fn) > 0 else 0.0
    area_bias = (total_tp + total_fp) / (total_tp + total_fn) if (total_tp + total_fn) > 0 else 0.0

    total_domain_pixels = sum(int(e["ref"].size) for e in events)

    return {
        "macro_pr_auc": macro_pr_auc,
        "macro_prevalence": macro_prev,
        "pooled_pr_auc": pooled_pr_auc,
        "pooled_prevalence": pooled_prev,
        "pooled_skill_ratio": pooled_skill_ratio,
        "macro_skill_ratio": macro_skill_ratio,
        "precision": prec,
        "recall": rec,
        "retained_pixels": total_res_pixels,
        "coverage_fraction": total_res_pixels / total_domain_pixels if total_domain_pixels > 0 else 0.0,
        "false_positive_pixels": total_fp,
        "true_positive_pixels": total_tp,
        "false_negative_pixels": total_fn,
        "area_bias": area_bias,
        "event_metrics": event_metrics
    }


def main():
    cfg_op, raw_cfg, cfg_sha256 = load_operative_flood_config()
    det_th = float(cfg_op.default_detection_threshold)
    obs_th = float(raw_cfg["observability"]["resolvable_threshold_O"])
    events = load_all_events()
    total_domain_pixels = sum(int(e["ref"].size) for e in events)
    matched_pixels = sum(int(np.sum(e["obs_full"] >= obs_th)) for e in events)
    matched_frac = matched_pixels / total_domain_pixels if total_domain_pixels > 0 else 0.0
    cov_tag = f"{matched_frac * 100.0:.2f}%"

    print("=" * 110)
    print(f"  EARTH ONE FLOOD: DYNAMIC RASTER-DRIVEN LOCO ABLATION RUNNER (EXACT MATCHED COVERAGE = {cov_tag})")
    print(f"  Evaluating directly from 2D real-EO tensors across 8 held-out activations ({matched_pixels:,} / {total_domain_pixels:,} pixels)")
    print("=" * 110)

    print(f"Loaded {len(events)} held-out activations ({total_domain_pixels:,} pixels)")

    unconstrained_fp = sum(int(np.sum((e["pred"] >= det_th) & (e["ref"] == 0))) for e in events)
    print(f"Dynamic Unconstrained Candidate False Positives across 8 Held-Out Events: {unconstrained_fp:,} pixels")

    configs = [
        ("O_full", "Full Multiplicative Observability Engine", f"O = S_scale * W_water * G_geom * T_terrain * D_validity >= {obs_th:.2f} ({cov_tag})",
         lambda ev: ev["obs_full"], False),
        ("O_no_scale", "Ablate Scale Degradation (O_no-scale)", f"O_no-scale = W_water * G_geom * T_terrain * D_validity (Matched {cov_tag})",
         lambda ev: ev["water"] * ev["geom"] * ev["slope"] * ev["valid"], False),
        ("O_no_water", "Ablate Water Masking (O_no-water)", f"O_no-water = S_scale * G_geom * T_terrain * D_validity (Matched {cov_tag})",
         lambda ev: ev["scale"] * ev["geom"] * ev["slope"] * ev["valid"], False),
        ("O_no_geom", "Ablate Geometric Relief Masking (O_no-geom)", f"O_no-geom = S_scale * W_water * T_terrain * D_validity (Matched {cov_tag})",
         lambda ev: ev["scale"] * ev["water"] * ev["slope"] * ev["valid"], False),
        ("O_no_slope", "Ablate Slope Gating (O_no-slope)", f"O_no-slope = S_scale * W_water * G_geom * D_validity (Matched {cov_tag})",
         lambda ev: ev["scale"] * ev["water"] * ev["geom"] * ev["valid"], False),
        ("O_no_validity", "Ablate Validity Checks (O_no-validity)", f"O_no-validity = S_scale * W_water * G_geom * T_terrain (Matched {cov_tag})",
         lambda ev: ev["scale"] * ev["water"] * ev["geom"] * ev["slope"], False),
        ("O_exclusive", "Exclusive Factors Only (O_excl)", f"O_excl = G_geom * S_scale * D_validity (No shared slope/water, Matched {cov_tag})",
         lambda ev: ev["geom"] * ev["scale"] * ev["valid"], False),
        ("O_random", "Random Pixel Retention Baseline", f"Uniform random retention matching {cov_tag} ({matched_pixels:,} px)",
         None, True),
    ]

    results_dict = {
        "schema": "earth_one_flood_loco_ablation_v3.1",
        "operative_config_sha256": cfg_sha256,
        "pr_auc_estimator": "sklearn.metrics.average_precision_score",
        "protocol_version": raw_cfg["version"],
        "description": f"Dynamic leave-one-observability-component-out ablation across 8 held-out activations evaluated from real-EO raster arrays at matched {cov_tag} coverage ({matched_pixels:,} pixels)",
        "evaluated_events": [e[0] for e in HELD_OUT_ACTIVATIONS],
        "total_domain_pixels": total_domain_pixels,
        "matched_coverage_pixels": matched_pixels,
        "matched_coverage_fraction": round(matched_frac, 4),
        "unconstrained_candidate_false_positives": unconstrained_fp,
        "configurations": {}
    }

    full_fp = None
    print(f"\n{'Config':<15} {'Formulation':<52} {'Coverage':<9} {'Macro AP':<9} {'SR_pool':<9} {'MeanEvSR':<9} {'FP Pixels':<11} {'FP vs Full'}")
    print("-" * 135)

    for key, name, formula, obs_fn, is_rnd in configs:
        res = evaluate_configuration(events, obs_fn, is_random=is_rnd, det_th=det_th, obs_th=obs_th)

        if key == "O_full":
            full_fp = res["false_positive_pixels"]
            fp_inflation_vs_full = 0.0
        else:
            fp_inflation_vs_full = ((res["false_positive_pixels"] - full_fp) / full_fp) * 100.0 if full_fp > 0 else 0.0

        fp_reduction_vs_unconstrained = ((unconstrained_fp - res["false_positive_pixels"]) / unconstrained_fp) * 100.0 if unconstrained_fp > 0 else 0.0

        results_dict["configurations"][key] = {
            "name": name,
            "formulation": formula,
            "macro_pr_auc": round(res["macro_pr_auc"], 5),
            "macro_prevalence": round(res["macro_prevalence"], 5),
            "pooled_pr_auc": round(res["pooled_pr_auc"], 5),
            "pooled_prevalence": round(res["pooled_prevalence"], 5),
            "pooled_skill_ratio": round(res["pooled_skill_ratio"], 2),
            "macro_skill_ratio": round(res["macro_skill_ratio"], 2),
            "mean_event_skill_ratio": round(res["macro_skill_ratio"], 2),
            "precision": round(res["precision"], 4),
            "recall": round(res["recall"], 4),
            "retained_pixels": res["retained_pixels"],
            "coverage_percent": round(res["coverage_fraction"] * 100.0, 2),
            "false_positive_pixels": res["false_positive_pixels"],
            "true_positive_pixels": res["true_positive_pixels"],
            "false_negative_pixels": res["false_negative_pixels"],
            "area_bias": round(res["area_bias"], 2),
            "fp_inflation_vs_full_engine_percent": round(fp_inflation_vs_full, 1),
            "fp_reduction_vs_unconstrained_percent": round(fp_reduction_vs_unconstrained, 1),
            "event_breakdown": res["event_metrics"]
        }

        sign_str = f"{fp_inflation_vs_full:+.1f}%" if key != "O_full" else "Reference (0.0%)"
        cov_str = f"{res['coverage_fraction']*100.0:.2f}%"
        print(f"{key:<15} {formula:<52} {cov_str:<9} {res['macro_pr_auc']:<9.5f} {res['pooled_skill_ratio']:>5.2f}x     {res['macro_skill_ratio']:>5.2f}x     {res['false_positive_pixels']:<11} {sign_str}")

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(results_dict, f, indent=2)

    print("-" * 135)
    print(f"[Saved Dynamic Matched-Coverage LOCO Ablation Results]: {OUT_JSON}")


if __name__ == "__main__":
    main()
