"""Unit tests for Piece 2 ablation benchmark and independent event validation scripts."""
from __future__ import annotations

import sys
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
from shapely.geometry import box

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.run_ablation_benchmark import (  # noqa: E402
    fuse_ablation_mode,
    run_paired_significance_tests,
)
from scripts.run_event_validation import (  # noqa: E402
    cluster_bootstrap_ci,
    match_events,
    match_events_one_to_one,
    validate_gedi_canopy_drop,
)
from earth_one.forest.config import DEFAULT_FOREST_CONFIG  # noqa: E402


def test_fuse_ablation_modes_m1_to_m6() -> None:
    e_opt = np.array([[0.8, 0.8]], dtype=np.float32)
    e_sar = np.array([[0.2, 0.2]], dtype=np.float32)
    # Pixel 0: clear optical (1.0); Pixel 1: thin cirrus (0.20, < 0.35 SCL gate but >= 0.05 floor)
    o_opt = np.array([[1.0, 0.20]], dtype=np.float32)
    o_sar = np.array([[0.9, 0.90]], dtype=np.float32)
    scl_valid = np.array([[True, False]])
    sar_geom_valid = np.array([[True, True]])
    p_cloud = np.array([[0.05, 0.80]], dtype=np.float32)

    m1, m1_valid = fuse_ablation_mode("M1_optical_binary_scl", e_opt, e_sar, o_opt, o_sar, scl_valid, sar_geom_valid, p_cloud, DEFAULT_FOREST_CONFIG)
    assert m1_valid[0, 0] and not m1_valid[0, 1]
    assert np.isclose(m1[0, 1], 0.0)

    m3, _ = fuse_ablation_mode("M3_binary_scl_hard_sar_fallback", e_opt, e_sar, o_opt, o_sar, scl_valid, sar_geom_valid, p_cloud, DEFAULT_FOREST_CONFIG)
    assert np.isclose(m3[0, 0], 0.8)
    assert np.isclose(m3[0, 1], 0.2)  # Hard fallback ignores thin-cirrus optical

    m5, _ = fuse_ablation_mode("M5_scl_prob_surrogate_sar", e_opt, e_sar, o_opt, o_sar, scl_valid, sar_geom_valid, p_cloud, DEFAULT_FOREST_CONFIG)
    assert np.isclose(m5[0, 1], 0.2)  # Drops optical since p_cloud > 0.30

    m6, m6_valid = fuse_ablation_mode("M6_earth_one_continuous_O", e_opt, e_sar, o_opt, o_sar, scl_valid, sar_geom_valid, p_cloud, DEFAULT_FOREST_CONFIG)
    assert m6_valid.all()
    assert m6[0, 0] > m6[0, 1] > m3[0, 1]  # Continuous O smoothly retains partial optical signal

    with pytest.raises(ValueError, match="Unknown ablation mode"):
        fuse_ablation_mode("M99_invalid", e_opt, e_sar, o_opt, o_sar, scl_valid, sar_geom_valid, p_cloud, DEFAULT_FOREST_CONFIG)


def test_run_paired_significance_tests() -> None:
    y_true = np.array([1, 1, 1, 1, 1, 1, 0, 0, 0, 0])
    preds = {
        "M6_earth_one_continuous_O": np.array([1, 1, 1, 1, 1, 1, 0, 0, 0, 0]),
        "M3_binary_scl_hard_sar_fallback": np.array([1, 0, 1, 0, 1, 1, 1, 0, 0, 0]),
    }
    lats = {
        "M6_earth_one_continuous_O": np.array([12.0, np.nan, 10.0, np.nan, 14.0, 11.0, 8.0, 9.0, np.nan, np.nan]),
        "M3_binary_scl_hard_sar_fallback": np.array([24.0, np.nan, 22.0, np.nan, 30.0, 18.0, 20.0, 15.0, np.nan, np.nan]),
    }

    df = run_paired_significance_tests(
        y_true=y_true,
        preds_by_mode=preds,
        latencies_by_mode=lats,
        baseline_modes=["M3_binary_scl_hard_sar_fallback"],
    )
    assert len(df) == 1
    row = df.iloc[0]
    assert row["m6_only_correct"] == 3
    assert row["baseline_only_correct"] == 0
    assert row["median_latency_reduction_days"] > 0.0
    assert 0.0 <= row["wilcoxon_p_value"] < 0.05


def test_match_events_bootstrap_and_gedi_validation() -> None:
    ref_df = pd.DataFrame([
        {"tile_id": "T1", "event_id": "E1", "biome": "tropical", "cloud_regime": "occluded", "onset_date": "2023-05-01", "area_ha": 4.0, "geometry": box(0, 0, 2, 2)},
        {"tile_id": "T2", "event_id": "E2", "biome": "boreal", "cloud_regime": "clear", "onset_date": "2023-06-01", "area_ha": 4.0, "geometry": box(10, 10, 12, 12)},
        {"tile_id": "T3", "event_id": "E3", "biome": "savanna", "cloud_regime": "partial", "onset_date": "2023-07-01", "area_ha": 4.0, "geometry": box(20, 20, 22, 22)},
    ])
    pred_df = pd.DataFrame([
        {"confirm_date": "2023-05-15", "area_ha": 3.8, "geometry": box(0, 0, 1.9, 2.0)},  # Matches E1 (14d)
        {"confirm_date": "2023-06-25", "area_ha": 4.0, "geometry": box(10, 10, 12, 12)},  # Matches E2 (24d)
        {"confirm_date": "2023-11-15", "area_ha": 4.0, "geometry": box(20, 20, 22, 22)},  # Too late (>90d) for E3 -> FP
    ])

    ev_df, summary = match_events(pred_df, ref_df)
    assert summary["tp"] == 2
    assert summary["fn"] == 1
    assert summary["fp"] == 1
    assert np.isclose(summary["precision"], 2 / 3)
    assert np.isclose(summary["recall"], 2 / 3)

    ci = cluster_bootstrap_ci(ev_df, n_boot=200, seed=7)
    assert ci["event_recall_95ci"][0] < ci["event_recall_95ci"][1]
    assert ci["median_detection_doy_2023_95ci"][0] <= ci["median_detection_doy_2023_95ci"][1]

    # Verify strict 1-to-1 mask+centroid matcher invariant (TP + FP == Pred, TP + FN == Ref)
    m_ref = np.zeros((10, 10), dtype=bool)
    m_ref[1:4, 1:4] = True
    m_pred1 = np.zeros((10, 10), dtype=bool)
    m_pred1[1:4, 1:4] = True
    m_pred2 = np.zeros((10, 10), dtype=bool)
    m_pred2[2:4, 2:4] = True
    res_1to1 = match_events_one_to_one(
        [{"mask": m_ref, "cx": 2.0, "cy": 2.0}],
        [{"mask": m_pred1, "cx": 2.0, "cy": 2.0}, {"mask": m_pred2, "cx": 2.5, "cy": 2.5}],
    )
    assert res_1to1["tp"] == 1 and res_1to1["fp"] == 1 and res_1to1["fn"] == 0

    gedi_df = pd.DataFrame([
        {"lon": 1.0, "lat": 1.0, "rh98_pre_m": 28.0, "rh98_post_m": 6.0, "is_control": False},   # Inside pred E1
        {"lon": 11.0, "lat": 11.0, "rh98_pre_m": 22.0, "rh98_post_m": 5.0, "is_control": False}, # Inside pred E2
        {"lon": 50.0, "lat": 50.0, "rh98_pre_m": 25.0, "rh98_post_m": 24.8, "is_control": True}, # Control outside
    ])
    gedi_stats = validate_gedi_canopy_drop(pred_df, gedi_df)
    assert gedi_stats["n_footprints_detected"] == 2
    assert gedi_stats["pct_confirmed_canopy_drop"] == 100.0
    assert gedi_stats["median_delta_rh98_detected_m"] < -15.0
    assert gedi_stats["n_footprints_control"] == 1
    assert np.isclose(gedi_stats["median_delta_rh98_control_m"], -0.2)


def test_process_tile_fresh_vs_cached_parity(tmp_path, monkeypatch) -> None:
    """Full process_tile() integration test verifying fresh STAC fetch == NPZ-cached run."""
    from datetime import datetime, timezone
    from types import SimpleNamespace
    import scripts.execute_real_validation as erv

    class FakeAsset:
        def __init__(self, href: str) -> None:
            self.href = href

    class FakeItem:
        def __init__(self, item_id: str, dt_str: str, assets: dict, props: dict) -> None:
            self.id = item_id
            self.datetime = datetime.fromisoformat(dt_str).replace(tzinfo=timezone.utc)
            self.assets = {k: FakeAsset(v) for k, v in assets.items()}
            self.properties = props

    s2_base = [FakeItem(f"S2B_{i}", f"2022-0{i+1}-15", {"B08": "b08", "B12": "b12", "SCL": "scl"}, {}) for i in range(4)]
    s2_tgt = [FakeItem(f"S2T_{i}", f"2023-0{i+1}-15", {"B08": "b08", "B12": "b12", "SCL": "scl"}, {}) for i in range(3)]
    s1_base = [FakeItem(f"S1B_{i}", f"2022-0{i+1}-10", {"vh": "vh"}, {"sat:orbit_state": "descending"}) for i in range(4)]
    s1_tgt = [FakeItem(f"S1T_{i}", f"2023-0{i+1}-10", {"vh": "vh"}, {"sat:orbit_state": "descending"}) for i in range(3)]

    class FakeSearch:
        def __init__(self, items):
            self._items = items
        def items(self):
            return self._items

    class FakeCatalog:
        def search(self, collections=None, datetime=None, **kwargs):
            col = collections[0]
            if col == "sentinel-2-l2a":
                return FakeSearch(s2_base if "2021" in (datetime or "") else s2_tgt)
            return FakeSearch(s1_base if "2021" in (datetime or "") else s1_tgt)

    def fake_read_cog(href, dst_shape, dst_transform, dst_crs, resampling=None):
        h, w = dst_shape
        if "treecover2000" in href:
            return np.full((h, w), 80.0, dtype=np.float32)
        if "lossyear" in href:
            arr = np.zeros((h, w), dtype=np.float32)
            arr[2:6, 2:6] = 23.0
            return arr
        if href == "b08":
            return np.full((h, w), 3500.0, dtype=np.float32)
        if href == "b12":
            return np.full((h, w), 1200.0, dtype=np.float32)
        if href == "scl":
            return np.full((h, w), 4.0, dtype=np.float32)
        return np.full((h, w), 0.04, dtype=np.float32)

    monkeypatch.setattr(erv, "select_subchip_bbox", lambda tile_bbox, is_control=False: ([-68.39, -10.11, -68.37, -10.09], "10S_070W"))
    monkeypatch.setattr(erv, "read_reprojected_cog", fake_read_cog)

    feat = {
        "type": "Feature",
        "properties": {
            "tile_id": "TEST_PARITY_TILE",
            "biome": "TROPICAL_RAINFOREST",
            "cloud_regime": "persistent_cloud",
            "primary_driver": "AGRICULTURAL_EXPANSION",
            "epsg": 32719,
        },
        "geometry": {
            "type": "Polygon",
            "coordinates": [[[-68.40, -10.12], [-68.36, -10.12], [-68.36, -10.08], [-68.40, -10.08], [-68.40, -10.12]]],
        },
    }

    res_fresh = erv.process_tile(feat, FakeCatalog(), cache_dir=tmp_path, force_refresh=True)

    # Assert cached path loads strictly from NPZ without calling STAC or COGs
    class FailCatalog:
        def search(self, *args, **kwargs):
            raise AssertionError("Cache missed: STAC search called on cached run")

    monkeypatch.setattr(erv, "read_reprojected_cog", lambda *a, **k: (_ for _ in ()).throw(AssertionError("Cache missed: COG read called")))
    res_cached = erv.process_tile(feat, FailCatalog(), cache_dir=tmp_path, force_refresh=False)

    np.testing.assert_allclose(res_fresh["o_opt"], res_cached["o_opt"], atol=1e-6)
    np.testing.assert_allclose(res_fresh["o_sar"], res_cached["o_sar"], atol=1e-6)
    np.testing.assert_allclose(res_fresh["e_fused"], res_cached["e_fused"], atol=1e-6)
    np.testing.assert_array_equal(res_fresh["confirmed_mask"], res_cached["confirmed_mask"])
    assert res_fresh["pred_events"] == res_cached["pred_events"]
