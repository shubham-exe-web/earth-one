from __future__ import annotations

"""Forest Disturbance Module 4: Observability Formulation & Uncertainty Gating.

Quantifies the epistemic quality of multi-sensor observations at every pixel,
accounting for cloud cover, cirrus, cloud shadows, radar layover/shadow,
and temporal sampling gaps.
"""

import hashlib
from dataclasses import dataclass
import numpy as np

from .config import ForestConfig, DEFAULT_FOREST_CONFIG


@dataclass
class ForestObservabilityResult:
    """Standardized multi-sensor observability surfaces and statistics."""
    optical_observability: np.ndarray       # Float [0, 1]
    sar_observability: np.ndarray           # Float [0, 1]
    composite_observability: np.ndarray     # Float [0, 1]
    is_well_observed: np.ndarray            # Boolean (composite >= gate)
    mean_composite_observability: float
    well_observed_fraction: float
    optical_clear_sky_fraction: float
    sar_valid_fraction: float
    provenance_hash: str


def compute_optical_observability(
    scl: np.ndarray | None = None,
    cloud_prob: np.ndarray | None = None,
    shape: tuple[int, int] | None = None,
) -> np.ndarray:
    """Compute optical observation quality raster [0, 1].

    SCL valid classes:
      4: Vegetation
      5: Bare soil
      6: Water
      7: Unclassified / low confidence clear
    SCL masked / occluded classes:
      1: Saturated/defective
      2: Dark features / cast shadows
      3: Cloud shadows
      8: Cloud medium probability
      9: Cloud high probability
      10: Thin cirrus
      11: Snow/ice
    """
    if scl is not None:
        obs = np.zeros(scl.shape, dtype=np.float32)
        clear_mask = np.isin(scl, [4, 5, 6])
        unclass_mask = (scl == 7)
        obs[clear_mask] = 1.0
        obs[unclass_mask] = 0.50

        cirrus_mask = (scl == 10)
        obs[cirrus_mask] = 0.20

        if cloud_prob is not None:
            prob_factor = np.clip(1.0 - (cloud_prob / 100.0), 0.0, 1.0)
            obs = obs * prob_factor
        return obs
    elif cloud_prob is not None:
        return np.clip(1.0 - (cloud_prob / 100.0), 0.0, 1.0).astype(np.float32)
    elif shape is not None:
        return np.zeros(shape, dtype=np.float32)
    else:
        raise ValueError("Either SCL, cloud_prob, or shape must be provided.")


def compute_sar_observability(
    sar_vh_db: np.ndarray | None = None,
    incidence_angle_deg: np.ndarray | None = None,
    layover_shadow_mask: np.ndarray | None = None,
    shape: tuple[int, int] | None = None,
    config: ForestConfig = DEFAULT_FOREST_CONFIG,
) -> np.ndarray:
    """Compute continuous SAR structural observation quality raster [0, 1]."""
    if sar_vh_db is not None:
        obs = np.ones(sar_vh_db.shape, dtype=np.float32)
        invalid_radiometry = np.isnan(sar_vh_db) | (sar_vh_db < -45.0) | (sar_vh_db > 10.0)
        obs[invalid_radiometry] = 0.0

        if incidence_angle_deg is not None:
            angle_weight = np.clip(
                1.0 - np.abs(incidence_angle_deg - config.sar_inc_optimal_deg) / config.sar_inc_scale_deg,
                config.sar_inc_min_weight,
                1.0,
            )
            obs = obs * angle_weight

        if layover_shadow_mask is not None:
            obs[layover_shadow_mask > 0] = 0.0

        return np.clip(obs, 0.0, 1.0).astype(np.float32)
    elif shape is not None:
        return np.zeros(shape, dtype=np.float32)
    else:
        raise ValueError("Either sar_vh_db or shape must be provided.")


def evaluate_forest_observability(
    scl: np.ndarray | None = None,
    cloud_prob: np.ndarray | None = None,
    sar_vh_db: np.ndarray | None = None,
    incidence_angle_deg: np.ndarray | None = None,
    layover_shadow_mask: np.ndarray | None = None,
    config: ForestConfig = DEFAULT_FOREST_CONFIG,
    grid_shape: tuple[int, int] | None = None,
    shape: tuple[int, int] | None = None,
) -> ForestObservabilityResult:
    """Evaluate multi-sensor observability and produce deterministic gating raster."""
    target_shape = grid_shape if grid_shape is not None else shape
    if target_shape is None:
        if scl is not None:
            target_shape = scl.shape
        elif sar_vh_db is not None:
            target_shape = sar_vh_db.shape
        else:
            raise ValueError("Cannot determine spatial grid shape for observability.")

    opt_obs = compute_optical_observability(scl=scl, cloud_prob=cloud_prob, shape=target_shape)
    sar_obs = compute_sar_observability(
        sar_vh_db=sar_vh_db,
        incidence_angle_deg=incidence_angle_deg,
        layover_shadow_mask=layover_shadow_mask,
        shape=target_shape,
        config=config,
    )

    has_opt = np.any(opt_obs > 0.0)
    has_sar = np.any(sar_obs > 0.0)

    if has_opt and has_sar:
        w_opt = config.obs_weights.optical
        w_sar = config.obs_weights.sar
        composite = (w_opt * opt_obs + w_sar * sar_obs) / (w_opt + w_sar)
    elif has_opt:
        composite = opt_obs
    elif has_sar:
        composite = sar_obs
    else:
        composite = np.zeros(target_shape, dtype=np.float32)

    is_well_observed = composite >= config.observability_gate

    hasher = hashlib.sha256()
    hasher.update(opt_obs.tobytes()[:256])
    hasher.update(sar_obs.tobytes()[:256])
    hasher.update(str(config.observability_gate).encode())
    prov_hash = hasher.hexdigest()[:16]

    return ForestObservabilityResult(
        optical_observability=opt_obs,
        sar_observability=sar_obs,
        composite_observability=composite,
        is_well_observed=is_well_observed,
        mean_composite_observability=float(np.mean(composite)),
        well_observed_fraction=float(np.mean(is_well_observed)),
        optical_clear_sky_fraction=float(np.mean(opt_obs >= 0.50)),
        sar_valid_fraction=float(np.mean(sar_obs >= 0.50)),
        provenance_hash=prov_hash,
    )
