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

    # Complement-union invariant: O_opt = 0.0, O_sar = 0.8 -> O = 0.8 (not 0.4)
    scl_cloud = np.full((4, 4), 9, dtype=np.int32)  # O_opt = 0.0
    sar_valid = np.full((4, 4), -14.0, dtype=np.float32)
    inc_deg = np.full((4, 4), 35.0, dtype=np.float32)  # |35-38|/15 = 0.2 -> O_sar = 0.8
    res_union = evaluate_forest_observability(scl=scl_cloud, sar_vh_db=sar_valid, incidence_angle_deg=inc_deg)
    assert np.allclose(res_union.optical_observability, 0.0)
    assert np.allclose(res_union.sar_observability, 0.8)
    assert np.allclose(res_union.composite_observability, 0.8)
