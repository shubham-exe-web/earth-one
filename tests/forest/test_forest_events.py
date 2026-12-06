from __future__ import annotations

import numpy as np
from earth_one.forest.config import DEFAULT_FOREST_CONFIG
from earth_one.forest.fusion import TriStateForestDecision
from earth_one.forest.observability import evaluate_forest_observability
from earth_one.forest.events import extract_forest_events


def test_event_segmentation_and_area_bounds():
    H, W = 32, 32
    dist_mask = np.zeros((H, W), dtype=bool)
    # Create cluster of 25 pixels (5x5) -> satisfies MMU (min 13)
    dist_mask[5:10, 5:10] = True

    # Create small noise cluster of 4 pixels (2x2) -> below MMU, must be filtered out
    dist_mask[20:22, 20:22] = True

    fused_evidence = np.zeros((H, W), dtype=np.float32)
    fused_evidence[5:10, 5:10] = 0.70  # Strong evidence
    fused_evidence[20:22, 20:22] = 0.50

    decision = TriStateForestDecision(
        label_raster=np.where(dist_mask, 2, 1).astype(np.int8),
        is_disturbance=dist_mask,
        is_no_disturbance=~dist_mask,
        is_unresolved=np.zeros((H, W), dtype=bool),
        disturbance_pixel_count=29,
        no_disturbance_pixel_count=(H * W) - 29,
        unresolved_pixel_count=0,
        provenance_hash="dummy_prov",
    )

    scl = np.full((H, W), 4, dtype=np.int32)
    obs = evaluate_forest_observability(scl=scl, shape=(H, W))

    seg_res = extract_forest_events(
        decision=decision,
        fused_evidence=fused_evidence,
        observability=obs,
    )

    # MMU filtering: exactly 1 event should survive
    assert seg_res.event_count == 1
    evt = seg_res.events[0]
    assert evt.pixel_count == 25
    assert np.isclose(evt.area_expected_ha, 25 * 0.04)  # 1.0 ha
    # Check sensitivity interval monotonicity
    assert evt.area_sensitivity_low_ha <= evt.area_expected_ha <= evt.area_sensitivity_high_ha
    assert evt.area_sensitivity_margin_ha >= 0.0
    assert evt.estimated_agb_loss_mg_c > 0.0
