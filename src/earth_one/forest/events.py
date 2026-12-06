from __future__ import annotations

"""Forest Disturbance Module 4: Spatial Event Segmentation & Sensitivity-Bounded Objects.

Segments confirmed pixel-level disturbance rasters into discrete spatio-temporal event objects,
computes sensitivity-bounded area uncertainty intervals [A_low, A_expected, A_high],
and links structural severity to aboveground carbon loss.
"""

import hashlib
from dataclasses import dataclass
import numpy as np
from scipy import ndimage

from .config import ForestConfig, DEFAULT_FOREST_CONFIG
from .ontology import ForestDisturbanceClass, DisturbanceLifecycleState, DisturbanceAttributionTag
from .fusion import TriStateForestDecision
from .observability import ForestObservabilityResult
from .persistence import ForestPersistenceResult
from .attribution import DisturbanceAttributionResult


@dataclass
class ForestEventRecord:
    """Discrete tracked spatial forest disturbance event with sensitivity bounds."""
    event_id: str
    lifecycle_state: str
    disturbance_class: str
    attribution_tag: str

    # Area metrics (ha)
    area_expected_ha: float
    area_sensitivity_low_ha: float
    area_sensitivity_high_ha: float
    area_sensitivity_margin_ha: float
    area_sensitivity_pct: float
    pixel_count: int

    # Severity & persistence
    mean_structural_severity: float
    peak_structural_severity: float
    mean_persistence_score: float
    mean_observability: float
    is_well_observed: bool

    # Spatial geometry
    centroid_row: float
    centroid_col: float
    bounding_box: tuple[int, int, int, int]  # (min_row, min_col, max_row, max_col)

    # Carbon / Biomass impact linkage (Mg C)
    estimated_agb_loss_mg_c: float

    # Provenance
    provenance_hash: str


@dataclass
class ForestSegmentationResult:
    """Collection of segmented disturbance event objects and spatial label raster."""
    event_count: int
    total_disturbance_area_ha: float
    events: list[ForestEventRecord]
    labeled_event_raster: np.ndarray
    pixel_area_ha: float
    provenance_hash: str


def extract_forest_events(
    decision: TriStateForestDecision,
    fused_evidence: np.ndarray,
    observability: ForestObservabilityResult,
    persistence: ForestPersistenceResult | None = None,
    attribution: DisturbanceAttributionResult | None = None,
    baseline_agb_mg_per_ha: np.ndarray | None = None,
    structural_severity: np.ndarray | None = None,
    config: ForestConfig = DEFAULT_FOREST_CONFIG,
    event_id_prefix: str = "FO",
) -> ForestSegmentationResult:
    """Extract discrete spatial disturbance event objects from continuous evidence."""
    pixel_area_ha = config.pixel_area_ha

    # Base disturbance mask (filtered by persistence if provided)
    if persistence is not None:
        active_mask = decision.is_disturbance & persistence.is_persistent
    else:
        active_mask = decision.is_disturbance

    # Connected component labeling (8-connectivity)
    structure = np.ones((3, 3), dtype=int)
    labeled_raster, num_features = ndimage.label(active_mask, structure=structure)

    events: list[ForestEventRecord] = []
    total_area_ha = 0.0

    for feat_id in range(1, num_features + 1):
        obj_mask = (labeled_raster == feat_id)
        pixel_count = int(np.sum(obj_mask))

        # Enforce Minimum Mapping Unit (MMU)
        if pixel_count < config.min_cluster_pixels:
            labeled_raster[obj_mask] = 0
            continue

        area_expected = pixel_count * pixel_area_ha

        # Sensitivity bounds evaluated across different evidence thresholds
        # Low area (conservative threshold T=0.60)
        low_mask = obj_mask & (fused_evidence >= config.threshold_loss_conservative)
        area_low = float(np.sum(low_mask) * pixel_area_ha)

        # High area (sensitive threshold T=0.25)
        high_mask = obj_mask & (fused_evidence >= config.threshold_loss_sensitive)
        area_high = float(np.sum(high_mask) * pixel_area_ha)

        # Ensure high >= expected >= low monotonicity
        area_high = max(area_high, area_expected)
        area_low = min(area_low, area_expected)

        margin = area_high - area_low
        margin_pct = (margin / area_expected * 100.0) if area_expected > 0 else 0.0

        # Severity metrics
        if structural_severity is not None:
            mean_sev = float(np.mean(structural_severity[obj_mask]))
            peak_sev = float(np.max(structural_severity[obj_mask]))
        else:
            mean_sev = float(np.mean(fused_evidence[obj_mask]))
            peak_sev = float(np.max(fused_evidence[obj_mask]))

        # Observability & persistence metrics
        mean_obs = float(np.mean(observability.composite_observability[obj_mask]))
        well_obs = mean_obs >= config.observability_gate

        mean_pers = float(np.mean(persistence.persistence_score[obj_mask])) if persistence is not None else 1.0

        # Spatial geometry
        rows, cols = np.where(obj_mask)
        min_r, max_r = int(np.min(rows)), int(np.max(rows))
        min_c, max_c = int(np.min(cols)), int(np.max(cols))
        c_row = float(np.mean(rows))
        c_col = float(np.mean(cols))

        # Disturbance classification (Loss vs Degradation)
        if mean_sev >= 0.65:
            dist_class = ForestDisturbanceClass.FOREST_LOSS_CLEARING.value
        else:
            dist_class = ForestDisturbanceClass.FOREST_DEGRADATION.value

        # Attribution tag
        if attribution is not None:
            fire_pixels = np.sum(attribution.is_fire_associated[obj_mask])
            if fire_pixels > (0.30 * pixel_count):
                attrib_tag = DisturbanceAttributionTag.FIRE_ASSOCIATED.value
            else:
                attrib_tag = DisturbanceAttributionTag.MECHANICAL_CLEARING.value
        else:
            attrib_tag = DisturbanceAttributionTag.UNATTRIBUTED.value

        # Carbon impact estimation (Aboveground Biomass Loss in Mg C)
        if baseline_agb_mg_per_ha is not None:
            mean_agb = float(np.mean(baseline_agb_mg_per_ha[obj_mask]))
            agb_loss_mg_c = area_expected * mean_agb * mean_sev * config.carbon_fraction
        else:
            # Default generic tropical benchmark: 250 Mg/ha biomass
            agb_loss_mg_c = area_expected * 250.0 * mean_sev * config.carbon_fraction

        # Event ID & Hash
        hasher = hashlib.sha256()
        hasher.update(f"{event_id_prefix}_{feat_id}_{c_row}_{c_col}_{area_expected}".encode())
        evt_hash = hasher.hexdigest()[:12]
        event_id = f"{event_id_prefix}-{evt_hash.upper()}"

        record = ForestEventRecord(
            event_id=event_id,
            lifecycle_state=DisturbanceLifecycleState.CONFIRMED.value,
            disturbance_class=dist_class,
            attribution_tag=attrib_tag,
            area_expected_ha=round(area_expected, 3),
            area_sensitivity_low_ha=round(area_low, 3),
            area_sensitivity_high_ha=round(area_high, 3),
            area_sensitivity_margin_ha=round(margin, 3),
            area_sensitivity_pct=round(margin_pct, 1),
            pixel_count=pixel_count,
            mean_structural_severity=round(mean_sev, 3),
            peak_structural_severity=round(peak_sev, 3),
            mean_persistence_score=round(mean_pers, 3),
            mean_observability=round(mean_obs, 3),
            is_well_observed=well_obs,
            centroid_row=round(c_row, 2),
            centroid_col=round(c_col, 2),
            bounding_box=(min_r, min_c, max_r, max_c),
            estimated_agb_loss_mg_c=round(agb_loss_mg_c, 2),
            provenance_hash=evt_hash,
        )
        events.append(record)
        total_area_ha += area_expected

    # Segment result hash
    hasher = hashlib.sha256()
    hasher.update(labeled_raster.tobytes()[:256])
    hasher.update(str(len(events)).encode())
    res_hash = hasher.hexdigest()[:16]

    return ForestSegmentationResult(
        event_count=len(events),
        total_disturbance_area_ha=round(total_area_ha, 3),
        events=events,
        labeled_event_raster=labeled_raster,
        pixel_area_ha=pixel_area_ha,
        provenance_hash=res_hash,
    )
