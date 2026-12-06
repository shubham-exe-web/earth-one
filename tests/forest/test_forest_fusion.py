from __future__ import annotations

import numpy as np
from earth_one.forest.config import DEFAULT_FOREST_CONFIG
from earth_one.forest.observability import evaluate_forest_observability
from earth_one.forest.baseline import build_forest_baseline
from earth_one.forest.features import extract_forest_features
from earth_one.forest.fusion import fuse_forest_evidence, bounded_sigmoid_evidence


def test_bounded_sigmoid():
    x = np.array([-5.0, 0.0, 5.0], dtype=np.float32)
    ev = bounded_sigmoid_evidence(x, k=1.0, center=0.0)
    assert -1.0 <= ev[0] <= 1.0
    assert np.isclose(ev[1], 0.0, atol=1e-3)
    assert ev[2] > 0.90
    assert ev[0] < -0.90


def test_multimodal_fusion_and_tristate_decision():
    H, W = 8, 8
    # Baseline
    nbr_base = np.full((H, W), 0.60, dtype=np.float32)
    sar_base = np.full((H, W), -13.0, dtype=np.float32)
    tree_cover = np.full((H, W), 90.0, dtype=np.float32)

    base_res = build_forest_baseline(
        historical_nbr_stack=np.repeat(nbr_base[np.newaxis, ...], 3, axis=0),
        historical_sar_vh_stack=np.repeat(sar_base[np.newaxis, ...], 3, axis=0),
        tree_cover_prior_pct=tree_cover,
        baseline_dates=["2021-01-01", "2021-06-01", "2022-01-01"],
        target_start_date="2023-01-01",
        target_end_date="2023-01-15",
    )

    # Event observation: top-half clear disturbance, bottom-half clear intact
    scl = np.full((H, W), 4, dtype=np.int32)
    sar_vh = np.full((H, W), -13.0, dtype=np.float32)
    sar_vh[:4, :] = -17.5  # -4.5 dB severe drop

    b08 = np.full((H, W), 3200.0, dtype=np.float32)
    b12 = np.full((H, W), 800.0, dtype=np.float32)
    # Top-half: sharp optical collapse (NBR ~ -0.43)
    b08[:4, :] = 1000.0
    b12[:4, :] = 2500.0

    obs_res = evaluate_forest_observability(scl=scl, sar_vh_db=sar_vh)
    feats = extract_forest_features(
        b08=b08,
        b12=b12,
        baseline_nbr=nbr_base,
        sar_vh_db=sar_vh,
        baseline_sar_vh_db=sar_base,
    )

    fusion_res = fuse_forest_evidence(
        features=feats,
        baseline=base_res,
        observability=obs_res,
    )

    dec = fusion_res.decision
    assert dec.disturbance_pixel_count == 32  # Top half (4 * 8)
    assert dec.no_disturbance_pixel_count == 32  # Bottom half (4 * 8)
    assert dec.unresolved_pixel_count == 0


def test_cloudy_pixel_is_unresolved_not_nodisturbance():
    H, W = 4, 4
    nbr_base = np.full((H, W), 0.60, dtype=np.float32)
    sar_base = np.full((H, W), -13.0, dtype=np.float32)
    tree_cover = np.full((H, W), 90.0, dtype=np.float32)

    base_res = build_forest_baseline(
        historical_nbr_stack=np.repeat(nbr_base[np.newaxis, ...], 3, axis=0),
        historical_sar_vh_stack=np.repeat(sar_base[np.newaxis, ...], 3, axis=0),
        tree_cover_prior_pct=tree_cover,
        baseline_dates=["2021-01-01", "2021-06-01", "2022-01-01"],
        target_start_date="2023-01-01",
        target_end_date="2023-01-15",
    )

    # Completely cloudy (SCL=9) and no SAR
    scl = np.full((H, W), 9, dtype=np.int32)
    obs_res = evaluate_forest_observability(scl=scl, shape=(H, W))
    feats = extract_forest_features(grid_shape=(H, W))

    fusion_res = fuse_forest_evidence(
        features=feats,
        baseline=base_res,
        observability=obs_res,
    )

    dec = fusion_res.decision
    assert dec.unresolved_pixel_count == 16
    assert dec.disturbance_pixel_count == 0
    assert dec.no_disturbance_pixel_count == 0


def test_continuous_observability_modulated_fusion():
    """Verify continuous O weighting under partial haze (0.05 <= O_opt < 0.35) and floor < 0.05."""
    H, W = 2, 2
    nbr_base = np.full((H, W), 0.60, dtype=np.float32)
    sar_base = np.full((H, W), -13.0, dtype=np.float32)
    tree_cover = np.full((H, W), 90.0, dtype=np.float32)

    base_res = build_forest_baseline(
        historical_nbr_stack=np.repeat(nbr_base[np.newaxis, ...], 3, axis=0),
        historical_sar_vh_stack=np.repeat(sar_base[np.newaxis, ...], 3, axis=0),
        tree_cover_prior_pct=tree_cover,
        baseline_dates=["2021-01-01", "2021-06-01", "2022-01-01"],
        target_start_date="2023-01-01",
        target_end_date="2023-01-15",
    )

    # Strong optical anomaly, neutral SAR anomaly
    b08 = np.full((H, W), 0.15, dtype=np.float32)
    b12 = np.full((H, W), 0.25, dtype=np.float32)
    sar_vh = np.full((H, W), -13.0, dtype=np.float32)
    feats = extract_forest_features(
        b08=b08,
        b12=b12,
        baseline_nbr=nbr_base,
        sar_vh_db=sar_vh,
        baseline_sar_vh_db=sar_base,
    )

    # Pixel (0,0): clear optical (O_opt=1.0), Pixel (0,1): thin cirrus (O_opt=0.20),
    # Pixel (1,0): below floor (O_opt=0.02), Pixel (1,1): opaque cloud (O_opt=0.0)
    scl = np.array([[4, 10], [4, 9]], dtype=np.int32)
    cloud_prob = np.array([[0.0, 0.0], [98.0, 100.0]], dtype=np.float32)
    obs_res = evaluate_forest_observability(scl=scl, cloud_prob=cloud_prob, sar_vh_db=sar_vh)

    fusion_res = fuse_forest_evidence(
        features=feats,
        baseline=base_res,
        observability=obs_res,
    )

    ev = fusion_res.fused_evidence
    sar_only = float(fusion_res.sar_evidence[0, 0])
    # Partial haze (O_opt=0.20 < 0.35) should smoothly blend optical & SAR rather than dropping to SAR-only
    assert ev[0, 0] > ev[0, 1] > sar_only
    # Below floor (0.02 < 0.05) and opaque (0.0) should fall back cleanly to SAR-only
    assert np.isclose(ev[1, 0], sar_only, atol=1e-5)
    assert np.isclose(ev[1, 1], sar_only, atol=1e-5)
