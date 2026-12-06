from __future__ import annotations

"""Forest Disturbance Module 4: Multimodal Evidence Fusion & Tri-State Decision Logic.

Implements bounded sigmoid evidence normalization, dynamic physics/modality weighting,
and deterministic tri-state classification separating lack of evidence from absence of disturbance.
"""

import hashlib
from dataclasses import dataclass
import numpy as np

from .config import ForestConfig, DEFAULT_FOREST_CONFIG
from .ontology import TriStateForestLabel
from .observability import ForestObservabilityResult
from .baseline import ForestBaselineResult
from .features import ForestFeatureStack


@dataclass
class TriStateForestDecision:
    """Pixel-level tri-state spatial decision classification and masks."""
    label_raster: np.ndarray             # String array or integer encoded [0: UNRESOLVED, 1: NO_DISTURBANCE, 2: DISTURBANCE]
    is_disturbance: np.ndarray           # Boolean mask
    is_no_disturbance: np.ndarray        # Boolean mask
    is_unresolved: np.ndarray            # Boolean mask
    disturbance_pixel_count: int
    no_disturbance_pixel_count: int
    unresolved_pixel_count: int
    provenance_hash: str


@dataclass
class ForestFusionResult:
    """Fused multi-sensor continuous evidence surfaces and intermediate terms."""
    optical_evidence: np.ndarray | None  # Bounded [-1, 1]
    sar_evidence: np.ndarray | None      # Bounded [-1, 1]
    fused_evidence: np.ndarray           # Bounded [-1, 1]
    decision: TriStateForestDecision
    provenance_hash: str


def bounded_sigmoid_evidence(
    anomaly: np.ndarray,
    k: float = 1.5,
    center: float = 0.0,
) -> np.ndarray:
    """Transform continuous anomaly into bounded evidence in [-1.0, +1.0].

    E(x) = 2.0 / (1.0 + exp(-k * (x - center))) - 1.0.
    Positive values denote evidence of disturbance.
    """
    arg = np.clip(-k * (anomaly - center), -15.0, 15.0)
    sig = 2.0 / (1.0 + np.exp(arg)) - 1.0
    return np.clip(sig, -1.0, 1.0).astype(np.float32)


def fuse_evidence_arrays(
    e_opt: np.ndarray | None,
    e_sar: np.ndarray | None,
    o_opt: np.ndarray,
    o_sar: np.ndarray,
    config: ForestConfig = DEFAULT_FOREST_CONFIG,
) -> tuple[np.ndarray, np.ndarray]:
    """Continuous observability-modulated multimodal evidence fusion on precomputed arrays.

    Returns (fused_evidence, is_observable) where fused_evidence is bounded in [-1, +1].
    """
    grid_shape = o_opt.shape
    numerator = np.zeros(grid_shape, dtype=np.float32)
    denominator = np.zeros(grid_shape, dtype=np.float32)

    if e_opt is not None:
        opt_obs_eff = np.where(o_opt >= config.observability_floor, o_opt, 0.0).astype(np.float32)
        numerator += config.weights.optical * opt_obs_eff * e_opt
        denominator += config.weights.optical * opt_obs_eff

    if e_sar is not None:
        sar_obs_eff = np.where(o_sar >= config.observability_floor, o_sar, 0.0).astype(np.float32)
        numerator += config.weights.sar * sar_obs_eff * e_sar
        denominator += config.weights.sar * sar_obs_eff

    fused_evidence = np.zeros(grid_shape, dtype=np.float32)
    is_observable = denominator > 0.0
    np.divide(numerator, denominator, out=fused_evidence, where=is_observable)
    return np.clip(fused_evidence, -1.0, 1.0).astype(np.float32), is_observable


def fuse_forest_evidence(
    features: ForestFeatureStack,
    baseline: ForestBaselineResult,
    observability: ForestObservabilityResult,
    config: ForestConfig = DEFAULT_FOREST_CONFIG,
) -> ForestFusionResult:
    """Fuse multimodal optical and SAR evidence with observability gating."""
    grid_shape = baseline.is_forest_prior.shape

    # 1. Optical Evidence Channel
    e_opt = None
    if features.delta_nbr is not None:
        z_opt = features.delta_nbr / baseline.baseline_nbr_std
        e_opt = bounded_sigmoid_evidence(
            anomaly=-z_opt,
            k=config.optical_sigmoid_k,
            center=config.optical_sigmoid_z0,
        )
        e_opt = np.where(observability.optical_observability >= config.observability_floor, e_opt, 0.0)

    # 2. SAR Structural Evidence Channel
    e_sar = None
    if features.delta_sar_vh_db is not None:
        e_sar = bounded_sigmoid_evidence(
            anomaly=-features.delta_sar_vh_db,
            k=config.sar_sigmoid_k,
            center=-config.sar_sigmoid_theta,
        )
        e_sar = np.where(observability.sar_observability >= config.observability_floor, e_sar, 0.0)

    # 3. Continuous Observability-Modulated Dynamic Weighting
    fused_evidence, _ = fuse_evidence_arrays(
        e_opt=e_opt,
        e_sar=e_sar,
        o_opt=observability.optical_observability,
        o_sar=observability.sar_observability,
        config=config,
    )

    # 4. Tri-State Decision Logic
    is_forest = baseline.is_forest_prior
    well_observed = observability.is_well_observed

    # Disturbance requires:
    # - Baseline is prior forest
    # - Observability meets minimum gate
    # - Fused evidence exceeds detection threshold
    is_disturbance = (
        is_forest
        & well_observed
        & (fused_evidence >= config.threshold_loss_expected)
    )

    # No disturbance requires:
    # - Observability meets minimum gate
    # - Fused evidence is safely negative/neutral
    is_no_disturbance = (
        is_forest
        & well_observed
        & (fused_evidence <= config.threshold_no_disturbance)
    )

    # Everything else is unresolved (clouds, non-forest, uncertain margin)
    is_unresolved = ~(is_disturbance | is_no_disturbance)

    # Encoded raster: 0=UNRESOLVED, 1=NO_DISTURBANCE, 2=DISTURBANCE
    label_raster = np.zeros(grid_shape, dtype=np.int8)
    label_raster[is_no_disturbance] = 1
    label_raster[is_disturbance] = 2

    # Decision provenance
    hasher = hashlib.sha256()
    hasher.update(label_raster.tobytes()[:256])
    hasher.update(fused_evidence.tobytes()[:256])
    prov_hash = hasher.hexdigest()[:16]

    decision = TriStateForestDecision(
        label_raster=label_raster,
        is_disturbance=is_disturbance,
        is_no_disturbance=is_no_disturbance,
        is_unresolved=is_unresolved,
        disturbance_pixel_count=int(np.sum(is_disturbance)),
        no_disturbance_pixel_count=int(np.sum(is_no_disturbance)),
        unresolved_pixel_count=int(np.sum(is_unresolved)),
        provenance_hash=prov_hash,
    )

    return ForestFusionResult(
        optical_evidence=e_opt,
        sar_evidence=e_sar,
        fused_evidence=fused_evidence,
        decision=decision,
        provenance_hash=prov_hash,
    )
