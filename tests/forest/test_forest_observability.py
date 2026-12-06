from __future__ import annotations

import numpy as np
from earth_one.forest.observability import (
    compute_optical_observability,
    compute_sar_observability,
    evaluate_forest_observability,
)


def test_optical_observability_scl():
    # SCL array with clear, cloudy, and shadow classes
    scl = np.array([[4, 5], [9, 3]], dtype=np.int32)
    obs = compute_optical_observability(scl=scl)
    assert obs[0, 0] == 1.0  # Class 4: Vegetation
    assert obs[0, 1] == 1.0  # Class 5: Bare soil
    assert obs[1, 0] == 0.0  # Class 9: High cloud
    assert obs[1, 1] == 0.0  # Class 3: Cloud shadow


def test_sar_observability():
    sar_vh = np.array([[-15.0, -50.0], [np.nan, 2.0]], dtype=np.float32)
    obs = compute_sar_observability(sar_vh_db=sar_vh)
    assert obs[0, 0] == 1.0
    assert obs[0, 1] == 0.0  # -50 dB unphysical
    assert obs[1, 0] == 0.0  # NaN
    assert obs[1, 1] == 1.0  # 2 dB valid range


def test_composite_observability():
    scl = np.full((10, 10), 4, dtype=np.int32)  # 100% clear
    sar_vh = np.full((10, 10), -14.0, dtype=np.float32)
    res = evaluate_forest_observability(scl=scl, sar_vh_db=sar_vh)
    assert res.well_observed_fraction == 1.0
    assert res.mean_composite_observability == 1.0
    assert len(res.provenance_hash) > 0
