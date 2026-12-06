from __future__ import annotations

import numpy as np
from earth_one.forest.pilots import generate_pilot_activation, PILOT_REGISTRY


def test_pilot_activations():
    for pid in PILOT_REGISTRY:
        activation = generate_pilot_activation(pilot_id=pid, shape=(32, 32))
        assert activation.pilot_id == pid
        assert activation.baseline.target_period_excluded is True
        assert activation.tier_b_result.f1_score >= 0.70
        assert activation.segmentation.event_count >= 1
        assert activation.segmentation.total_disturbance_area_ha > 0.0
        assert len(activation.provenance_hash) > 0
