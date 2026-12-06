from __future__ import annotations

from earth_one.forest.config import ForestConfig, DEFAULT_FOREST_CONFIG


def test_default_config_parameters():
    cfg = DEFAULT_FOREST_CONFIG
    assert cfg.computational_grid_resolution_m == 20.0
    assert cfg.pixel_area_ha == 0.04
    assert cfg.min_cluster_pixels == 13
    assert cfg.baseline_tree_cover_min_pct == 20.0
    assert cfg.threshold_loss_expected == 0.50
    assert cfg.threshold_no_disturbance == -0.10
    assert cfg.observability_gate == 0.35
    assert cfg.persistence_gate == 0.60
    assert cfg.weights.optical == 0.45
    assert cfg.weights.sar == 0.40
    assert cfg.weights.historical == 0.15
