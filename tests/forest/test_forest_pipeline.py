from __future__ import annotations

import numpy as np
from earth_one.forest.pipeline import ForestPipeline
from earth_one.forest.baseline import build_forest_baseline
from earth_one.forest.replay import run_operational_replay


def test_full_pipeline_cycle_execution():
    pipeline = ForestPipeline()
    H, W = 32, 32

    # Baseline
    nbr_base = np.full((H, W), 0.65, dtype=np.float32)
    sar_base = np.full((H, W), -13.0, dtype=np.float32)
    tree_cover = np.full((H, W), 90.0, dtype=np.float32)

    baseline = build_forest_baseline(
        historical_nbr_stack=np.repeat(nbr_base[np.newaxis, ...], 3, axis=0),
        historical_sar_vh_stack=np.repeat(sar_base[np.newaxis, ...], 3, axis=0),
        tree_cover_prior_pct=tree_cover,
        baseline_dates=["2021-01-01", "2021-06-01", "2022-01-01"],
        target_start_date="2023-01-01",
        target_end_date="2023-01-15",
    )

    # Disturbance observation in center (10x10 = 100 px = 4 ha)
    scl = np.full((H, W), 4, dtype=np.int32)
    b08 = np.full((H, W), 3000.0, dtype=np.float32)
    b12 = np.full((H, W), 1000.0, dtype=np.float32)
    sar_vh = np.full((H, W), -13.0, dtype=np.float32)

    b08[10:20, 10:20] = 1100.0
    b12[10:20, 10:20] = 2600.0
    sar_vh[10:20, 10:20] = -17.5

    obs_dict = {
        "scl": scl,
        "b08": b08,
        "b12": b12,
        "sar_vh_db": sar_vh,
    }

    # Pass 1
    res1 = pipeline.execute_cycle(
        baseline=baseline,
        observation=obs_dict,
        epoch_timestamp="2023-01-05T10:00:00",
    )

    assert res1.observability.well_observed_fraction == 1.0
    assert res1.fusion.decision.disturbance_pixel_count == 100
    assert len(res1.active_tracks) == 1
    assert len(res1.emitted_alerts) == 1
    assert res1.emitted_alerts[0].action == "NEW"

    # Pass 2: persistent disturbance confirmed
    res2 = pipeline.execute_cycle(
        baseline=baseline,
        observation=obs_dict,
        epoch_timestamp="2023-01-17T10:00:00",
    )
    assert res2.persistence.persistent_pixel_count == 100
    assert len(res2.active_tracks) == 1


def test_operational_replay():
    H, W = 16, 16
    nbr_base = np.full((H, W), 0.60, dtype=np.float32)
    sar_base = np.full((H, W), -13.0, dtype=np.float32)
    tree_cover = np.full((H, W), 90.0, dtype=np.float32)

    baseline = build_forest_baseline(
        historical_nbr_stack=np.repeat(nbr_base[np.newaxis, ...], 3, axis=0),
        historical_sar_vh_stack=np.repeat(sar_base[np.newaxis, ...], 3, axis=0),
        tree_cover_prior_pct=tree_cover,
        baseline_dates=["2021-01-01", "2021-06-01", "2022-01-01"],
        target_start_date="2023-01-01",
        target_end_date="2023-01-15",
    )

    # 3-step sequence
    series = []
    for ep in ["2023-01-01T00:00:00", "2023-01-12T00:00:00", "2023-01-24T00:00:00"]:
        sar_vh = np.full((H, W), -13.0, dtype=np.float32)
        sar_vh[4:10, 4:10] = -17.0  # 36 pixels disturbance
        series.append({
            "timestamp": ep,
            "sar_vh_db": sar_vh,
            "scl": np.full((H, W), 4, dtype=np.int32),
        })

    summary = run_operational_replay(series, baseline=baseline)
    assert summary.total_epochs == 3
    assert summary.total_alerts_emitted >= 1
    assert summary.final_detected_area_ha > 0.0
