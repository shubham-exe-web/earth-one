"""Unit tests for raster mask processing and tri-state confusion matrix decomposition."""

import numpy as np
import pytest
from scripts.evaluate_raster_masks import evaluate_raster_arrays, create_synthetic_event_raster


def test_raster_mask_boolean_logic():
    """Verifies that 2D array mask logic accurately decomposes pixels into resolvable and unresolved domains."""
    shape = (100, 100)
    ref, pred, obs = create_synthetic_event_raster(
        shape=shape,
        ref_pos=500,
        tp=100,
        fp=200,
        unres_total=4000,
        ref_in_unres=150,
        seed=123,
    )
    counts = evaluate_raster_arrays(ref, pred, obs, obs_threshold=0.50)

    assert counts["tp"] == 100
    assert counts["fp"] == 200
    assert counts["fn_unres"] == 150
    assert counts["n_unresolved"] == 4000
    assert counts["n_total"] == 10000

    # Resolvable sum
    assert counts["tp"] + counts["fp"] + counts["fn_res"] + counts["tn_res"] == 6000
    # Unresolved sum
    assert counts["fn_unres"] + counts["tn_unres"] == 4000
    # Total sum
    assert counts["tp"] + counts["fp"] + counts["fn_total"] + counts["tn_total"] == 10000


def test_full_validation_eight_event_reconciliation():
    """Verifies exact 8-event CEMS-AOI-validated tri-state partition (pre- and post-morphology) across 1536x1536 rasters."""
    from pathlib import Path
    raster_dir = Path(__file__).resolve().parent.parent / "data" / "flood_benchmark_rasters"
    events = ["EMSR348", "EMSR468", "EMSR517", "EMSR464", "EMSR357", "EMSR445", "EMSR567", "EMSR286"]

    total_tp = total_fp = total_fn_res = total_tn_res = total_fn_unres = total_tn_unres = total_px = total_out = 0
    for act in events:
        d = np.load(raster_dir / f"{act}.npz")
        ref_arr = d["ref_mask"]
        rv_arr = d["ref_valid_mask"]
        raw_pred_arr = (d["candidate_score"] >= 0.20).astype(np.uint8)
        tri_flood_arr = (d["tri_state"] == 1).astype(np.uint8)
        obs_arr = d["obs_full"]
        counts = evaluate_raster_arrays(ref_arr, raw_pred_arr, obs_arr, obs_threshold=0.50, ref_valid_mask=rv_arr)
        tri_counts = evaluate_raster_arrays(ref_arr, tri_flood_arr, obs_arr, obs_threshold=0.50, ref_valid_mask=rv_arr)

        assert counts["n_total"] + counts["n_outside_aoi"] == ref_arr.size == 1536 * 1536
        # Post-2x2-opening tri_state == 1 inside AOI is always a spatial subset of (candidate_score >= 0.20) & (obs_full >= 0.50)
        assert tri_counts["tp"] + tri_counts["fp"] == int(np.sum((d["tri_state"] == 1) & (rv_arr > 0)))
        assert tri_counts["tp"] + tri_counts["fp"] <= counts["tp"] + counts["fp"]
        assert counts["n_unresolved"] == int(np.sum((d["tri_state"] == 2) & (rv_arr > 0)))

        total_tp += counts["tp"]
        total_fp += counts["fp"]
        total_fn_res += counts["fn_res"]
        total_tn_res += counts["tn_res"]
        total_fn_unres += counts["fn_unres"]
        total_tn_unres += counts["tn_unres"]
        total_px += counts["n_total"]
        total_out += counts["n_outside_aoi"]

    assert total_px + total_out == 8 * 1536 * 1536 == 18874368
    assert total_px == 9727871
    assert total_out == 9146497
    assert total_tp == 121057
    assert total_fp == 618138
    assert total_fn_unres == 109744
    assert total_tp + total_fp + total_fn_res + total_tn_res + total_fn_unres + total_tn_unres == total_px
