from __future__ import annotations

"""Forest Disturbance Module 4: Multi-Modality Ablation Engine.

Evaluates 6 systematic operational configurations (Modes A through F)
to quantify the unique empirical value of SAR cloud-penetration,
optical spectral sensitivity, baseline phenology modeling,
temporal persistence verification, and observability gating.
"""

from dataclasses import dataclass
from enum import Enum
import numpy as np

from .config import ForestConfig, DEFAULT_FOREST_CONFIG
from .pilots import ForestPilotActivation, generate_pilot_activation
from .validation_hierarchy import evaluate_tier_b_operational, TierBResult
from .events import extract_forest_events


class ForestAblationMode(str, Enum):
    MODE_A_OPTICAL_ONLY = "MODE_A_OPTICAL_ONLY"
    MODE_B_SAR_ONLY = "MODE_B_SAR_ONLY"
    MODE_C_UNWEIGHTED_BLEND = "MODE_C_UNWEIGHTED_BLEND"
    MODE_D_BASELINE_GATED = "MODE_D_BASELINE_GATED"
    MODE_E_PERSISTENCE_FILTERED = "MODE_E_PERSISTENCE_FILTERED"
    MODE_F_FULL_EARTH_ONE = "MODE_F_FULL_EARTH_ONE"


@dataclass
class AblationRunResult:
    """Quantitative performance metrics for an individual ablation mode."""
    mode: str
    pilot_id: str
    regime: str
    precision: float
    recall: float
    f1_score: float
    iou: float
    area_bias_factor: float
    detected_area_ha: float
    false_alarm_rate_cloudy: float
    description: str


def evaluate_ablation_mode(
    pilot: ForestPilotActivation,
    mode: ForestAblationMode,
    config: ForestConfig = DEFAULT_FOREST_CONFIG,
) -> AblationRunResult:
    """Execute inference under a specific ablation constraint and evaluate against reference."""
    H, W = pilot.shape
    ref = pilot.reference_mask
    cloud_mask = (pilot.observability.optical_observability < 0.35)

    if mode == ForestAblationMode.MODE_A_OPTICAL_ONLY:
        # Optical only: threshold directly on delta NBR (no SAR, no persistence, no cloud gate)
        # Note: Optical gets blinded by clouds and confounded by phenology
        if pilot.features.delta_nbr is not None:
            # Mask clouds naively or let them leak through
            opt_det = (pilot.features.delta_nbr <= config.optical_loss_delta_nbr)
            # In cloudy pixels, delta_nbr is noisy/unreliable
            det_mask = opt_det & pilot.baseline.is_forest_prior
        else:
            det_mask = np.zeros((H, W), dtype=bool)
        desc = "Sentinel-2 delta NBR alone without SAR structural corroboration or persistence."

    elif mode == ForestAblationMode.MODE_B_SAR_ONLY:
        # SAR only: threshold directly on delta VH backscatter drop
        if pilot.features.delta_sar_vh_db is not None:
            sar_det = (pilot.features.delta_sar_vh_db <= config.sar_loss_delta_vh_db)
            det_mask = sar_det & pilot.baseline.is_forest_prior
        else:
            det_mask = np.zeros((H, W), dtype=bool)
        desc = "Sentinel-1 delta VH backscatter drop alone without optical spectral confirmation."

    elif mode == ForestAblationMode.MODE_C_UNWEIGHTED_BLEND:
        # Simple 50/50 linear average of optical and SAR anomalies without observability weights
        e_opt = pilot.fusion.optical_evidence if pilot.fusion.optical_evidence is not None else np.zeros((H, W), dtype=np.float32)
        e_sar = pilot.fusion.sar_evidence if pilot.fusion.sar_evidence is not None else np.zeros((H, W), dtype=np.float32)
        unweighted_fused = 0.5 * e_opt + 0.5 * e_sar
        det_mask = (unweighted_fused >= config.threshold_loss_expected) & pilot.baseline.is_forest_prior
        desc = "Naive 50/50 additive blend of optical and SAR evidence without dynamic observability."

    elif mode == ForestAblationMode.MODE_D_BASELINE_GATED:
        # Dynamic multimodal fusion with baseline prior, but single-pass (no persistence)
        det_mask = pilot.fusion.decision.is_disturbance
        desc = "Dynamic multimodal evidence fusion with baseline phenology guard (single pass)."

    elif mode == ForestAblationMode.MODE_E_PERSISTENCE_FILTERED:
        # Multimodal fusion + 2-pass temporal persistence filter
        det_mask = pilot.persistence.is_persistent
        desc = "Dynamic multimodal fusion + 2-pass temporal persistence verification."

    else:  # MODE_F_FULL_EARTH_ONE
        # Full Earth One engine: fusion + persistence + observability gating + MMU clustering
        det_mask = np.zeros((H, W), dtype=bool)
        # Reconstruct from clustered objects
        for evt in pilot.segmentation.events:
            min_r, min_c, max_r, max_c = evt.bounding_box
            sub = pilot.segmentation.labeled_event_raster[min_r:max_r+1, min_c:max_c+1]
            det_mask[min_r:max_r+1, min_c:max_c+1] |= (sub > 0)
        desc = "Full Earth One Forest Engine with multimodal fusion, persistence, and MMU clustering."

    tier_b = evaluate_tier_b_operational(
        detected_mask=det_mask,
        reference_mask=ref,
        reference_source=pilot.reference_source,
    )

    # False alarm rate under cloudy / unobserved conditions
    cloud_pixels = np.sum(cloud_mask)
    if cloud_pixels > 0:
        cloud_false_positives = np.sum(det_mask & cloud_mask & (~ref))
        far_cloud = float(cloud_false_positives / cloud_pixels)
    else:
        far_cloud = 0.0

    detected_area = float(np.sum(det_mask) * config.pixel_area_ha)

    return AblationRunResult(
        mode=mode.value,
        pilot_id=pilot.pilot_id,
        regime=pilot.regime_type,
        precision=tier_b.precision,
        recall=tier_b.recall,
        f1_score=tier_b.f1_score,
        iou=tier_b.iou,
        area_bias_factor=tier_b.area_bias_factor,
        detected_area_ha=round(detected_area, 2),
        false_alarm_rate_cloudy=round(far_cloud, 4),
        description=desc,
    )


def run_full_ablation_suite(
    pilot: ForestPilotActivation,
    config: ForestConfig = DEFAULT_FOREST_CONFIG,
) -> list[AblationRunResult]:
    """Run all 6 ablation modes across a pilot activation."""
    results = []
    for m in ForestAblationMode:
        res = evaluate_ablation_mode(pilot=pilot, mode=m, config=config)
        results.append(res)
    return results
