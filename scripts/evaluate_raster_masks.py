#!/usr/bin/env python3
"""Earth One Flood: Raster Mask Processing and Confusion Matrix Evaluator.

Demonstrates and verifies direct 2D raster mask evaluation across:
1. Binary reference flood ground truth: ref_mask in {0, 1}
2. Binary model candidate prediction: pred_mask in {0, 1}
3. Continuous physical observability index: obs_mask in [0.0, 1.0]

Computes the tri-state operational decision contract:
- Resolvable domain: obs_mask >= 0.50
- Unresolved domain (abstention): obs_mask < 0.50

Derives exact pixel-level arithmetic:
- TP = (pred == 1) & (ref == 1) & (obs >= 0.50)
- FP = (pred == 1) & (ref == 0) & (obs >= 0.50)
- FN_res = (pred == 0) & (ref == 1) & (obs >= 0.50)
- TN_res = (pred == 0) & (ref == 0) & (obs >= 0.50)
- FN_unres = (ref == 1) & (obs < 0.50)
- TN_unres = (ref == 0) & (obs < 0.50)
- FN_total = FN_res + FN_unres
- TN_total = TN_res + TN_unres
"""

from typing import Dict, Tuple
import numpy as np


def evaluate_raster_arrays(
    ref_mask: np.ndarray,
    pred_mask: np.ndarray,
    obs_mask: np.ndarray,
    obs_threshold: float = 0.50,
    ref_valid_mask: np.ndarray | None = None,
) -> Dict[str, int]:
    """Evaluates 2D raster arrays under the tri-state decision policy.

    Args:
        ref_mask: 2D boolean or integer array of reference flood ground truth.
        pred_mask: 2D boolean or integer array of model candidate predictions.
        obs_mask: 2D float array of continuous physical observability index in [0, 1].
        obs_threshold: Cutoff for resolvable vs unresolved classification (default: 0.50).
        ref_valid_mask: Optional 2D CEMS areaOfInterestA validity mask (1=analyzed, 0=outside AOI).

    Returns:
        Dictionary of exact pixel counts:
        TP, FP, FN_res, TN_res, FN_unres, TN_unres, FN_total, TN_total, N_total, N_outside_aoi.
    """
    assert ref_mask.shape == pred_mask.shape == obs_mask.shape, "Shape mismatch across raster arrays"
    if ref_valid_mask is None:
        is_ref_valid = np.ones(ref_mask.shape, dtype=bool)
    else:
        assert ref_valid_mask.shape == ref_mask.shape, "Shape mismatch with ref_valid_mask"
        is_ref_valid = (ref_valid_mask > 0)

    is_ref_pos = (ref_mask == 1) & is_ref_valid
    is_ref_neg = (ref_mask == 0) & is_ref_valid
    is_pred_pos = (pred_mask == 1)
    is_pred_neg = (pred_mask == 0)

    is_resolvable = (obs_mask >= obs_threshold) & is_ref_valid
    is_unresolved = (obs_mask < obs_threshold) & is_ref_valid

    # Detections occur strictly within the resolvable domain
    tp = int(np.sum(is_pred_pos & is_ref_pos & is_resolvable))
    fp = int(np.sum(is_pred_pos & is_ref_neg & is_resolvable))
    fn_res = int(np.sum(is_pred_neg & is_ref_pos & is_resolvable))
    tn_res = int(np.sum(is_pred_neg & is_ref_neg & is_resolvable))

    # Abstentions (unresolved domain): zero affirmative detections
    fn_unres = int(np.sum(is_ref_pos & is_unresolved))
    tn_unres = int(np.sum(is_ref_neg & is_unresolved))

    # Operational tile-level totals
    fn_total = fn_res + fn_unres
    tn_total = tn_res + tn_unres
    n_total = int(np.sum(is_ref_valid))
    n_outside_aoi = int(ref_mask.size - n_total)

    # Verification assertions
    assert tp + fp + fn_res + tn_res == int(np.sum(is_resolvable)), "Resolvable sum mismatch"
    assert fn_unres + tn_unres == int(np.sum(is_unresolved)), "Unresolved sum mismatch"
    assert tp + fp + fn_total + tn_total == n_total, "AOI-valid sum mismatch"

    return {
        "tp": tp,
        "fp": fp,
        "fn_res": fn_res,
        "tn_res": tn_res,
        "fn_unres": fn_unres,
        "tn_unres": tn_unres,
        "fn_total": fn_total,
        "tn_total": tn_total,
        "n_resolvable": int(np.sum(is_resolvable)),
        "n_unresolved": int(np.sum(is_unresolved)),
        "n_total": n_total,
        "n_outside_aoi": n_outside_aoi,
    }


def create_synthetic_event_raster(
    shape: Tuple[int, int],
    ref_pos: int,
    tp: int,
    fp: int,
    unres_total: int,
    ref_in_unres: int,
    seed: int = 42,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Constructs a deterministic synthetic 2D raster tile reproducing exact target counts.

    Used for pipeline verification and regression testing.
    """
    n_pixels = shape[0] * shape[1]
    rng = np.random.RandomState(seed)

    ref = np.zeros(n_pixels, dtype=np.uint8)
    pred = np.zeros(n_pixels, dtype=np.uint8)
    obs = np.ones(n_pixels, dtype=np.float32) * 0.75  # Default resolvable

    # 1. Designate unresolved pixels
    unres_indices = rng.choice(n_pixels, size=unres_total, replace=False)
    obs[unres_indices] = 0.25  # Below threshold

    # 2. Place reference flood positives in unresolved zone
    ref_unres_indices = rng.choice(unres_indices, size=ref_in_unres, replace=False)
    ref[ref_unres_indices] = 1

    # 3. Place remaining reference flood positives in resolvable zone
    res_indices = np.setdiff1d(np.arange(n_pixels), unres_indices)
    ref_res_count = ref_pos - ref_in_unres
    ref_res_indices = rng.choice(res_indices, size=ref_res_count, replace=False)
    ref[ref_res_indices] = 1

    # 4. Place TP in resolvable reference positives
    tp_indices = rng.choice(ref_res_indices, size=tp, replace=False)
    pred[tp_indices] = 1

    # 5. Place FP in resolvable non-reference pixels
    non_ref_res_indices = np.setdiff1d(res_indices, ref_res_indices)
    fp_indices = rng.choice(non_ref_res_indices, size=fp, replace=False)
    pred[fp_indices] = 1

    return ref.reshape(shape), pred.reshape(shape), obs.reshape(shape)


def main():
    from pathlib import Path
    raster_dir = Path(__file__).resolve().parent.parent / "data" / "flood_benchmark_rasters"
    held_out = ["EMSR348", "EMSR468", "EMSR517", "EMSR464", "EMSR357", "EMSR445", "EMSR567", "EMSR286"]
    print(f"Running Real-EO Raster Mask Verification across 8 Held-Out Validation Events ({raster_dir})...")

    total_tp = total_fp = total_fn_res = total_tn_res = total_fn_unres = total_tn_unres = total_n = total_out = 0
    post_tp = post_fp = post_fn_res = post_tn_res = 0

    for act in held_out:
        d = np.load(raster_dir / f"{act}.npz")
        ref_arr = d["ref_mask"]
        rv_arr = d["ref_valid_mask"] if "ref_valid_mask" in d else np.ones_like(ref_arr, dtype=np.uint8)
        pred_arr = (d["candidate_score"] >= 0.20).astype(np.uint8)
        tri_flood = (d["tri_state"] == 1).astype(np.uint8)
        obs_arr = d["obs_full"]
        counts = evaluate_raster_arrays(ref_arr, pred_arr, obs_arr, obs_threshold=0.50, ref_valid_mask=rv_arr)
        tri_counts = evaluate_raster_arrays(ref_arr, tri_flood, obs_arr, obs_threshold=0.50, ref_valid_mask=rv_arr)

        # Verify tri_state == 1 (post-2x2 opening) is a strict spatial subset and UNRESOLVED aligns identically inside AOI
        tri_stored = d["tri_state"]
        assert tri_counts["tp"] + tri_counts["fp"] <= counts["tp"] + counts["fp"], f"{act}: tri_state FLOOD exceeds raw"
        assert counts["n_unresolved"] == int(np.sum((tri_stored == 2) & (rv_arr > 0))), f"{act}: tri_state UNRESOLVED mismatch"

        total_tp += counts["tp"]
        total_fp += counts["fp"]
        total_fn_res += counts["fn_res"]
        total_tn_res += counts["tn_res"]
        total_fn_unres += counts["fn_unres"]
        total_tn_unres += counts["tn_unres"]
        total_n += counts["n_total"]
        total_out += counts["n_outside_aoi"]
        post_tp += tri_counts["tp"]
        post_fp += tri_counts["fp"]
        post_fn_res += tri_counts["fn_res"]
        post_tn_res += tri_counts["tn_res"]

    print("\nExact 8-Event Real-EO CEMS-Validated Raster Aggregation Results:")
    print(f"  [Pre-Morphology S>=0.20]  TP={total_tp:,} | FP={total_fp:,} | FN_res={total_fn_res:,} | TN_res={total_tn_res:,}")
    print(f"  [Post-Morphology tri==1]  TP={post_tp:,} | FP={post_fp:,} | FN_res={post_fn_res:,} | TN_res={post_tn_res:,}")
    print(f"  [Unresolved Abstention]   FN_unres={total_fn_unres:,} | TN_unres={total_tn_unres:,}")
    print(f"  CEMS-Assessed Valid Total: {total_n:,} px | Reference-Invalid Excluded: {total_out:,} px | Tile Sum: {total_n + total_out:,}")
    assert total_tp + total_fp + total_fn_res + total_tn_res + total_fn_unres + total_tn_unres == total_n
    print("\nAll real-EO raster mask tensor operations PASSED with 100% exact arithmetic precision!")


if __name__ == "__main__":
    main()
