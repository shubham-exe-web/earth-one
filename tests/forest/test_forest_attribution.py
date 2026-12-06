from __future__ import annotations

import numpy as np
from earth_one.forest.attribution import attribute_forest_disturbance


def test_fire_attribution_intersection():
    H, W = 8, 8
    dist_mask = np.zeros((H, W), dtype=bool)
    dist_mask[2:6, 2:6] = True  # 16 disturbance pixels

    fire_mask = np.zeros((H, W), dtype=int)
    fire_mask[2:4, 2:6] = 1     # 8 pixels coincide with active fire

    attrib_res = attribute_forest_disturbance(
        disturbance_mask=dist_mask,
        fire_hotspot_mask=fire_mask,
        active_fire_event_ids=["WF-2026-AMZ-001"],
    )

    assert attrib_res.fire_coincident_fraction == 0.50
    assert attrib_res.mechanical_fraction == 0.50
    assert "WF-2026-AMZ-001" in attrib_res.linked_module1_fire_events
    assert attrib_res.is_fire_associated[2, 2] == True
    assert attrib_res.is_mechanical_clearing[5, 5] == True


def test_unresolved_and_confidence_scoring():
    H, W = 8, 8
    dist_mask = np.zeros((H, W), dtype=bool)
    dist_mask[2:6, 2:6] = True  # 16 pixels
    
    # Delta SAR VH with mild drop (not severe mechanical, no fire)
    delta_sar = np.full((H, W), -1.2, dtype=float)
    
    attrib_res = attribute_forest_disturbance(
        disturbance_mask=dist_mask,
        fire_hotspot_mask=None,
        delta_sar_vh_db=delta_sar,
    )
    
    # All 16 pixels should be unresolved (not severe enough for mechanical, no fire)
    assert attrib_res.unresolved_fraction == 1.0
    assert attrib_res.mechanical_fraction == 0.0
    assert attrib_res.fire_coincident_fraction == 0.0
    assert attrib_res.attribution_confidence == 0.40
    assert attrib_res.is_unresolved[3, 3] == True

