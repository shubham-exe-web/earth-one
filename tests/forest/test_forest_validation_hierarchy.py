from __future__ import annotations

import numpy as np
from earth_one.forest.validation_hierarchy import (
    evaluate_tier_a_structural,
    evaluate_tier_b_operational,
    evaluate_tier_c_impacts,
)
from earth_one.forest.events import ForestSegmentationResult, ForestEventRecord


def test_tier_a_gedi_validation():
    N = 100
    det_mask = np.zeros(N, dtype=bool)
    sev = np.zeros(N, dtype=np.float32)

    # 40 shots experienced severe physical drop (>8m)
    gedi_base = np.full(N, 25.0, dtype=np.float32)
    gedi_event = np.full(N, 25.0, dtype=np.float32)

    gedi_event[:40] = 5.0  # 20m loss
    det_mask[:38] = True   # 38 of 40 detected
    sev[:40] = 0.85

    sample_mask = np.ones(N, dtype=bool)

    res = evaluate_tier_a_structural(
        detected_mask=det_mask,
        structural_severity=sev,
        gedi_rh98_baseline_m=gedi_base,
        gedi_rh98_event_m=gedi_event,
        sample_mask=sample_mask,
    )

    assert res.gedi_shot_count == 100
    assert res.physical_detection_sensitivity >= 0.95  # 38/40 = 0.95
    assert res.structural_concordance_corr > 0.80


def test_tier_b_operational_concordance():
    H, W = 10, 10
    detected = np.zeros((H, W), dtype=bool)
    reference = np.zeros((H, W), dtype=bool)

    # Overlap of 20 pixels
    detected[:4, :5] = True   # 20 pixels
    reference[:4, :5] = True  # 20 pixels
    # 5 False positives
    detected[5, :5] = True
    # 5 False negatives
    reference[6, :5] = True

    res = evaluate_tier_b_operational(
        detected_mask=detected,
        reference_mask=reference,
        reference_source="PRODES_TEST",
        verify_no_leakage=True,
    )

    assert res.true_positive_pixels == 20
    assert res.false_positive_pixels == 5
    assert res.false_negative_pixels == 5
    assert res.precision == 0.80  # 20 / 25
    assert res.recall == 0.80     # 20 / 25
    assert res.f1_score == 0.80
    assert np.isclose(res.iou, 20 / 30, atol=1e-4)
    assert res.leakage_check_passed is True
