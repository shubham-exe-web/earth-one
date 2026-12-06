from __future__ import annotations

import numpy as np
from earth_one.forest.fusion import TriStateForestDecision
from earth_one.forest.observability import evaluate_forest_observability
from earth_one.forest.events import extract_forest_events
from earth_one.forest.tracking import ForestEventTracker


def test_event_tracking_lifecycle():
    tracker = ForestEventTracker(iou_match_threshold=0.10)
    H, W = 32, 32
    scl = np.full((H, W), 4, dtype=np.int32)
    obs = evaluate_forest_observability(scl=scl, shape=(H, W))

    # Epoch 1: 5x5 cluster
    mask1 = np.zeros((H, W), dtype=bool)
    mask1[5:10, 5:10] = True
    fused1 = np.where(mask1, 0.70, 0.0).astype(np.float32)
    dec1 = TriStateForestDecision(
        label_raster=np.where(mask1, 2, 1).astype(np.int8),
        is_disturbance=mask1,
        is_no_disturbance=~mask1,
        is_unresolved=np.zeros((H, W), dtype=bool),
        disturbance_pixel_count=25,
        no_disturbance_pixel_count=(H * W) - 25,
        unresolved_pixel_count=0,
        provenance_hash="p1",
    )
    seg1 = extract_forest_events(decision=dec1, fused_evidence=fused1, observability=obs)
    tracks_t1 = tracker.update(seg1, "2023-01-01T00:00:00")
    assert len(tracks_t1) == 1
    assert tracks_t1[0].current_state == "EMERGING"

    # Epoch 2: cluster expands to 8x8 (64 pixels > 25 * 1.15)
    mask2 = np.zeros((H, W), dtype=bool)
    mask2[5:13, 5:13] = True
    fused2 = np.where(mask2, 0.75, 0.0).astype(np.float32)
    dec2 = TriStateForestDecision(
        label_raster=np.where(mask2, 2, 1).astype(np.int8),
        is_disturbance=mask2,
        is_no_disturbance=~mask2,
        is_unresolved=np.zeros((H, W), dtype=bool),
        disturbance_pixel_count=64,
        no_disturbance_pixel_count=(H * W) - 64,
        unresolved_pixel_count=0,
        provenance_hash="p2",
    )
    seg2 = extract_forest_events(decision=dec2, fused_evidence=fused2, observability=obs)
    tracks_t2 = tracker.update(seg2, "2023-01-12T00:00:00")
    assert len(tracks_t2) == 1
    assert tracks_t2[0].track_id == tracks_t1[0].track_id  # Matched
    assert tracks_t2[0].current_state == "EXPANDING"
    assert tracks_t2[0].timesteps_active == 2
