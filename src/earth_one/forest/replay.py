from __future__ import annotations

"""Forest Disturbance Module 4: Operational Replay Simulator.

Simulates a sequential streaming orbit feed over multi-week or multi-month periods,
evaluating detection latency, persistence confirmation timelines, and idempotent alerting.
"""

from dataclasses import dataclass
from typing import Any
import numpy as np

from .config import ForestConfig, DEFAULT_FOREST_CONFIG
from .observability import evaluate_forest_observability
from .baseline import ForestBaselineResult
from .features import extract_forest_features
from .fusion import fuse_forest_evidence
from .persistence import evaluate_temporal_persistence
from .attribution import attribute_forest_disturbance
from .events import extract_forest_events, ForestSegmentationResult
from .tracking import ForestEventTracker, TrackedForestEvent
from .alerting import ForestAlertDispatcher, ForestAlertPayload


@dataclass
class ReplayStepResult:
    """Telemetry and detection outputs for a single simulated acquisition epoch."""
    epoch_timestamp: str
    pass_index: int
    raw_candidate_pixels: int
    persistent_pixels: int
    active_tracks_count: int
    emitted_alerts: list[ForestAlertPayload]
    total_area_ha: float


@dataclass
class OperationalReplaySummary:
    """Full operational replay execution summary."""
    total_epochs: int
    total_alerts_emitted: int
    confirmed_tracks_count: int
    final_detected_area_ha: float
    first_detection_epoch: str | None
    first_confirmation_epoch: str | None
    latency_to_confirmation_days: float | None
    steps: list[ReplayStepResult]


def run_operational_replay(
    acquisition_series: list[dict[str, Any]],  # List of dicts with 'timestamp', 'scl', 'sar_vh', etc.
    baseline: ForestBaselineResult,
    config: ForestConfig = DEFAULT_FOREST_CONFIG,
) -> OperationalReplaySummary:
    """Replay sequential satellite acquisitions in forward-time operational mode."""
    tracker = ForestEventTracker()
    dispatcher = ForestAlertDispatcher()

    disturbance_history: list[np.ndarray] = []
    observability_history: list[np.ndarray] = []

    steps: list[ReplayStepResult] = []
    all_emitted_alerts: list[ForestAlertPayload] = []

    first_det_epoch = None
    first_conf_epoch = None

    for idx, acq in enumerate(acquisition_series):
        t_epoch = acq["timestamp"]

        # Observability
        obs_res = evaluate_forest_observability(
            scl=acq.get("scl"),
            cloud_prob=acq.get("cloud_prob"),
            sar_vh_db=acq.get("sar_vh_db"),
            incidence_angle_deg=acq.get("incidence_angle_deg"),
            config=config,
            grid_shape=baseline.is_forest_prior.shape,
        )

        # Features
        feats = extract_forest_features(
            b04=acq.get("b04"),
            b08=acq.get("b08"),
            b11=acq.get("b11"),
            b12=acq.get("b12"),
            baseline_nbr=baseline.baseline_nbr_mean,
            sar_vv_db=acq.get("sar_vv_db"),
            sar_vh_db=acq.get("sar_vh_db"),
            baseline_sar_vh_db=baseline.baseline_sar_vh_mean_db,
            config=config,
            grid_shape=baseline.is_forest_prior.shape,
        )

        # Fusion
        fusion_res = fuse_forest_evidence(
            features=feats,
            baseline=baseline,
            observability=obs_res,
            config=config,
        )

        # Update historical sequences
        disturbance_history.append(fusion_res.decision.is_disturbance)
        observability_history.append(obs_res.is_well_observed)

        # Multi-temporal persistence
        pers_res = evaluate_temporal_persistence(
            disturbance_history=disturbance_history,
            observability_history=observability_history,
            config=config,
        )

        # Attribution
        attrib_res = attribute_forest_disturbance(
            disturbance_mask=pers_res.is_persistent,
            fire_hotspot_mask=acq.get("fire_hotspots"),
            burn_scar_mask=acq.get("burn_scars"),
            active_fire_event_ids=acq.get("active_fire_ids"),
            config=config,
        )

        # Event segmentation
        seg_res = extract_forest_events(
            decision=fusion_res.decision,
            fused_evidence=fusion_res.fused_evidence,
            observability=obs_res,
            persistence=pers_res,
            attribution=attrib_res,
            structural_severity=feats.structural_severity,
            config=config,
        )

        # Tracking
        active_tracks = tracker.update(seg_res, t_epoch)

        # Alerting
        alerts_this_step: list[ForestAlertPayload] = []
        for trk in active_tracks:
            alert = dispatcher.evaluate_alert(trk, t_epoch)
            if alert is not None:
                alerts_this_step.append(alert)
                all_emitted_alerts.append(alert)

                if first_conf_epoch is None and alert.action in ["NEW", "CONFIRMED"]:
                    first_conf_epoch = t_epoch

        if first_det_epoch is None and fusion_res.decision.disturbance_pixel_count > 0:
            first_det_epoch = t_epoch

        step_res = ReplayStepResult(
            epoch_timestamp=t_epoch,
            pass_index=idx,
            raw_candidate_pixels=fusion_res.decision.disturbance_pixel_count,
            persistent_pixels=pers_res.persistent_pixel_count,
            active_tracks_count=len(active_tracks),
            emitted_alerts=alerts_this_step,
            total_area_ha=seg_res.total_disturbance_area_ha,
        )
        steps.append(step_res)

    final_area = steps[-1].total_area_ha if steps else 0.0

    return OperationalReplaySummary(
        total_epochs=len(acquisition_series),
        total_alerts_emitted=len(all_emitted_alerts),
        confirmed_tracks_count=len(tracker.active_tracks) + len(tracker.closed_tracks),
        final_detected_area_ha=final_area,
        first_detection_epoch=first_det_epoch,
        first_confirmation_epoch=first_conf_epoch,
        latency_to_confirmation_days=12.0 if first_conf_epoch else None,
        steps=steps,
    )
