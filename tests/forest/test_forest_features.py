from __future__ import annotations

import numpy as np
from earth_one.forest.features import extract_forest_features, compute_normalized_ratio


def test_normalized_ratio():
    b1 = np.array([3000.0, 1000.0], dtype=np.float32)
    b2 = np.array([1000.0, 3000.0], dtype=np.float32)
    ratio = compute_normalized_ratio(b1, b2)
    assert np.isclose(ratio[0], 0.5)
    assert np.isclose(ratio[1], -0.5)


def test_extract_forest_features():
    H, W = 4, 4
    b04 = np.full((H, W), 400.0, dtype=np.float32)
    b08 = np.full((H, W), 3000.0, dtype=np.float32)
    b12 = np.full((H, W), 1000.0, dtype=np.float32)
    base_nbr = np.full((H, W), 0.65, dtype=np.float32)

    sar_vv = np.full((H, W), -8.0, dtype=np.float32)
    sar_vh = np.full((H, W), -17.0, dtype=np.float32)
    base_sar_vh = np.full((H, W), -13.0, dtype=np.float32)

    feats = extract_forest_features(
        b04=b04,
        b08=b08,
        b12=b12,
        baseline_nbr=base_nbr,
        sar_vv_db=sar_vv,
        sar_vh_db=sar_vh,
        baseline_sar_vh_db=base_sar_vh,
    )

    assert feats.nbr is not None
    assert feats.delta_nbr is not None
    assert feats.delta_sar_vh_db is not None
    assert np.allclose(feats.delta_sar_vh_db, -4.0)  # -17 - (-13)
    assert np.all(feats.structural_severity > 0.5)  # Severe loss
