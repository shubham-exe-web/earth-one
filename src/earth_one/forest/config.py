from __future__ import annotations

"""Forest Disturbance Module 4: Configuration & Frozen Parameter Specifications."""

from dataclasses import dataclass, field
from typing import Dict
from .ontology import ForestRegimeType


@dataclass(frozen=True)
class ForestModalityWeights:
    """Multi-modal evidence fusion weighting coefficients."""
    optical: float = 0.45
    sar: float = 0.40
    historical: float = 0.15


@dataclass(frozen=True)
class ObservabilityWeights:
    """Weights for sensor observability fusion."""
    optical: float = 0.50
    sar: float = 0.50


@dataclass(frozen=True)
class ForestConfig:
    """Master configuration parameters for Earth One Forest Disturbance (Module 4)."""
    # Grid resolution & geometry
    computational_grid_resolution_m: float = 20.0
    pixel_area_ha: float = 0.04  # (20m * 20m) / 10000 m^2/ha
    min_cluster_pixels: int = 13  # MMU ~ 0.52 ha (13 * 0.04 ha)

    # Baseline forest mask threshold
    baseline_tree_cover_min_pct: float = 20.0

    # Optical disturbance thresholds
    optical_loss_delta_nbr: float = -0.35
    optical_degrad_delta_nbr: float = -0.15
    optical_sigmoid_k: float = 1.8
    optical_sigmoid_z0: float = 1.0

    # SAR backscatter disturbance thresholds (dB)
    sar_loss_delta_vh_db: float = -2.5
    sar_degrad_delta_vh_db: float = -1.0
    sar_sigmoid_k: float = 1.2
    sar_sigmoid_theta: float = -1.0

    # Fused evidence thresholds
    threshold_loss_expected: float = 0.50
    threshold_degradation: float = 0.20
    threshold_no_disturbance: float = -0.10

    # Sensitivity analysis thresholds (area bounds)
    threshold_loss_conservative: float = 0.60
    threshold_loss_sensitive: float = 0.25

    # Gating parameters
    observability_floor: float = 0.05
    observability_gate: float = 0.35
    persistence_gate: float = 0.60
    attribution_ambiguity_gate: float = 0.50

    # SAR incidence angle observability parameters
    sar_inc_optimal_deg: float = 38.0
    sar_inc_scale_deg: float = 15.0
    sar_inc_min_weight: float = 0.20

    # Temporal persistence requirements
    min_consecutive_passes: int = 2
    min_persistence_days: int = 24

    # Biomass & Carbon conversion
    carbon_fraction: float = 0.47

    # Default weights
    weights: ForestModalityWeights = field(default_factory=ForestModalityWeights)
    obs_weights: ObservabilityWeights = field(default_factory=ObservabilityWeights)


# Standard frozen instance
DEFAULT_FOREST_CONFIG = ForestConfig()
