from __future__ import annotations

"""Forest Disturbance Module 4: Master Execution Pipeline & Orchestrator.

Couples multi-sensor ingestion, observability gating, evidence fusion, persistence filtering,
causal attribution, spatial event segmentation, tracking, and autonomous alerting into a single
deterministic, reproducible execution cycle.
"""

from dataclasses import dataclass
from typing import Any
import numpy as np

from .config import ForestConfig, DEFAULT_FOREST_CONFIG
from .observability import evaluate_forest_observability, ForestObservabilityResult
from .baseline import ForestBaselineResult
from .features import extract_forest_features, ForestFeatureStack
from .fusion import fuse_forest_evidence, ForestFusionResult
from .persistence import evaluate_temporal_persistence, ForestPersistenceResult
from .attribution import attribute_forest_disturbance, DisturbanceAttributionResult
from .events import extract_forest_events, ForestSegmentationResult
from .tracking import ForestEventTracker, TrackedForestEvent
from .alerting import ForestAlertDispatcher, ForestAlertPayload
from .validation_hierarchy import (
    evaluate_tier_b_operational,
    evaluate_tier_c_impacts,
    ValidationHierarchyReport,
)


@dataclass
class ForestPipelineResult:
    """Complete outputs of a single Earth One Forest disturbance monitoring cycle."""
    observability: ForestObservabilityResult
    features: ForestFeatureStack
    fusion: ForestFusionResult
    persistence: ForestPersistenceResult
    attribution: DisturbanceAttributionResult
    segmentation: ForestSegmentationResult
    active_tracks: list[TrackedForestEvent]
    emitted_alerts: list[ForestAlertPayload]
    validation_report: ValidationHierarchyReport | None


class ForestPipeline:
    """Master orchestrator for Earth One Forest Disturbance (Module 4)."""

    def __init__(
        self,
        config: ForestConfig = DEFAULT_FOREST_CONFIG,
        tracker: ForestEventTracker | None = None,
        dispatcher: ForestAlertDispatcher | None = None,
    ):
        self.config = config
        self.tracker = tracker or ForestEventTracker()
        self.dispatcher = dispatcher or ForestAlertDispatcher()
        self._disturbance_history: list[np.ndarray] = []
        self._observability_history: list[np.ndarray] = []

    def execute_cycle(
        self,
        baseline: ForestBaselineResult,
        observation: dict[str, Any],
        epoch_timestamp: str,
        operational_reference_mask: np.ndarray | None = None,
        reference_source_name: str = "PRODES_AMAZON",
    ) -> ForestPipelineResult:
        """Execute a full monitoring cycle for a target spatial scene and timestamp."""
        grid_shape = baseline.is_forest_prior.shape

        # 1. Observability
        obs_res = evaluate_forest_observability(
            scl=observation.get("scl"),
            cloud_prob=observation.get("cloud_prob"),
            sar_vh_db=observation.get("sar_vh_db"),
            incidence_angle_deg=observation.get("incidence_angle_deg"),
            layover_shadow_mask=observation.get("layover_shadow_mask"),
            config=self.config,
            grid_shape=grid_shape,
        )

        # 2. Multimodal Feature Extraction
        feats = extract_forest_features(
            b04=observation.get("b04"),
            b08=observation.get("b08"),
            b11=observation.get("b11"),
            b12=observation.get("b12"),
            baseline_nbr=baseline.baseline_nbr_mean,
            sar_vv_db=observation.get("sar_vv_db"),
            sar_vh_db=observation.get("sar_vh_db"),
            baseline_sar_vh_db=baseline.baseline_sar_vh_mean_db,
            baseline_sar_vv_db=None,
            config=self.config,
            grid_shape=grid_shape,
        )

        # 3. Evidence Fusion & Tri-State Inference
        fusion_res = fuse_forest_evidence(
            features=feats,
            baseline=baseline,
            observability=obs_res,
            config=self.config,
        )

        # 4. Multi-Temporal Persistence
        self._disturbance_history.append(fusion_res.decision.is_disturbance)
        self._observability_history.append(obs_res.is_well_observed)

        pers_res = evaluate_temporal_persistence(
            disturbance_history=self._disturbance_history,
            observability_history=self._observability_history,
            config=self.config,
        )

        # 5. Causal Attribution & Confounder Filtering
        attrib_res = attribute_forest_disturbance(
            disturbance_mask=pers_res.is_persistent,
            fire_hotspot_mask=observation.get("fire_hotspots"),
            burn_scar_mask=observation.get("burn_scars"),
            active_fire_event_ids=observation.get("active_fire_ids"),
            config=self.config,
        )

        # 6. Spatial Event Segmentation & Sensitivity Bounds
        seg_res = extract_forest_events(
            decision=fusion_res.decision,
            fused_evidence=fusion_res.fused_evidence,
            observability=obs_res,
            persistence=pers_res,
            attribution=attrib_res,
            baseline_agb_mg_per_ha=observation.get("baseline_agb_mg_per_ha"),
            structural_severity=feats.structural_severity,
            config=self.config,
        )

        # 7. Spatio-Temporal Event Tracking
        active_tracks = self.tracker.update(seg_res, epoch_timestamp)

        # 8. Idempotent Alert Evaluation
        emitted_alerts: list[ForestAlertPayload] = []
        for track in active_tracks:
            alert = self.dispatcher.evaluate_alert(track, epoch_timestamp)
            if alert is not None:
                emitted_alerts.append(alert)

        # 9. Independent Validation (if reference supplied)
        val_report = None
        if operational_reference_mask is not None:
            tier_b = evaluate_tier_b_operational(
                detected_mask=pers_res.is_persistent,
                reference_mask=operational_reference_mask,
                reference_source=reference_source_name,
            )
            tier_c = evaluate_tier_c_impacts(seg_res)
            val_report = ValidationHierarchyReport(
                tier_a=None,
                tier_b=tier_b,
                tier_c=tier_c,
                audit_passed=tier_b.leakage_check_passed and (tier_b.f1_score >= 0.70 or tier_b.precision >= 0.70),
                provenance_hash=f"{tier_b.provenance_hash}_{tier_c.provenance_hash}"[:16],
            )

        return ForestPipelineResult(
            observability=obs_res,
            features=feats,
            fusion=fusion_res,
            persistence=pers_res,
            attribution=attrib_res,
            segmentation=seg_res,
            active_tracks=active_tracks,
            emitted_alerts=emitted_alerts,
            validation_report=val_report,
        )
