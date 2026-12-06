from __future__ import annotations

import pytest
import numpy as np
from earth_one.forest.baseline import (
    verify_target_period_exclusion,
    fit_harmonic_phenology,
    predict_harmonic_baseline,
    build_forest_baseline,
)


def test_leakage_guard_catches_target_overlap():
    baseline_dates = ["2021-01-01", "2022-01-01", "2023-01-05"]
    target_start = "2023-01-01"
    target_end = "2023-01-20"

    with pytest.raises(ValueError, match="Target period leakage detected"):
        verify_target_period_exclusion(
            baseline_dates=baseline_dates,
            target_start_date=target_start,
            target_end_date=target_end,
            guard_days=30,
        )


def test_leakage_guard_passes_safe_dates():
    baseline_dates = ["2020-01-01", "2021-01-01", "2022-01-01"]
    target_start = "2023-05-01"
    target_end = "2023-05-20"
    assert verify_target_period_exclusion(
        baseline_dates=baseline_dates,
        target_start_date=target_start,
        target_end_date=target_end,
        guard_days=30,
    )


def test_harmonic_phenology_fit_and_predict():
    T = 12
    H, W = 4, 4
    doy_series = np.linspace(15, 345, T, dtype=np.float32)

    # Synthetic annual curve: y = 0.5 + 0.2*cos(w*t)
    w = 2.0 * np.pi / 365.25
    clean_curve = 0.5 + 0.2 * np.cos(w * doy_series)
    value_stack = np.tile(clean_curve[:, np.newaxis, np.newaxis], (1, H, W))

    coeffs = fit_harmonic_phenology(doy_series, value_stack)
    pred_midyear = predict_harmonic_baseline(180.0, coeffs)

    expected = 0.5 + 0.2 * np.cos(w * 180.0)
    assert np.allclose(pred_midyear, expected, atol=1e-3)


def test_build_forest_baseline():
    T = 4
    H, W = 8, 8
    nbr_stack = np.full((T, H, W), 0.60, dtype=np.float32)
    sar_stack = np.full((T, H, W), -13.5, dtype=np.float32)
    tree_cover = np.full((H, W), 85.0, dtype=np.float32)
    tree_cover[0, 0] = 5.0  # Non-forest pixel

    res = build_forest_baseline(
        historical_nbr_stack=nbr_stack,
        historical_sar_vh_stack=sar_stack,
        tree_cover_prior_pct=tree_cover,
        baseline_dates=["2020-01-01", "2021-01-01", "2022-01-01"],
        target_start_date="2023-01-01",
        target_end_date="2023-01-20",
    )

    assert res.target_period_excluded is True
    assert res.is_forest_prior[4, 4] == True
    assert res.is_forest_prior[0, 0] == False
    assert np.isclose(res.baseline_nbr_mean[4, 4], 0.60)
    assert np.isclose(res.baseline_sar_vh_mean_db[4, 4], -13.5)
