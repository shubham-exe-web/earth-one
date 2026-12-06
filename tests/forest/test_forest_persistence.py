from __future__ import annotations

import numpy as np
from earth_one.forest.persistence import evaluate_temporal_persistence


def test_persistence_verification():
    H, W = 4, 4
    # Pixel (0, 0): persistent disturbance across 3 passes
    # Pixel (0, 1): transient disturbance only in pass 0
    # Pixel (3, 3): no disturbance in any pass

    pass0_dist = np.zeros((H, W), dtype=bool)
    pass0_dist[0, 0] = True
    pass0_dist[0, 1] = True

    pass1_dist = np.zeros((H, W), dtype=bool)
    pass1_dist[0, 0] = True

    pass2_dist = np.zeros((H, W), dtype=bool)
    pass2_dist[0, 0] = True

    obs_mask = np.ones((H, W), dtype=bool)

    pers_res = evaluate_temporal_persistence(
        disturbance_history=[pass0_dist, pass1_dist, pass2_dist],
        observability_history=[obs_mask, obs_mask, obs_mask],
    )

    assert pers_res.is_persistent[0, 0] == True
    assert pers_res.is_persistent[0, 1] == False  # Transient rejected
    assert pers_res.is_persistent[3, 3] == False
    assert pers_res.consecutive_passes_count[0, 0] == 3
    assert pers_res.consecutive_passes_count[0, 1] == 0
