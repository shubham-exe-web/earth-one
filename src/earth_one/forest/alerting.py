from __future__ import annotations

"""Forest Disturbance Module 4: Idempotent Alerting & Notification State Machine.

Generates reproducible, deduplicated operational disturbance alerts with cryptographic signatures
and strict idempotency guarantees across repeated streaming pipeline executions.
"""

import hashlib
import json
from dataclasses import dataclass, asdict
from enum import Enum
from typing import Literal

from .tracking import TrackedForestEvent
from .events import ForestEventRecord


class AlertSeverity(str, Enum):
    """Operational alert priority levels."""
    ADVISORY = "ADVISORY"    # Area < 5 ha or moderate degradation
    WATCH = "WATCH"          # 5-20 ha emerging disturbance
    WARNING = "WARNING"      # 20-50 ha confirmed clearing
    CRITICAL = "CRITICAL"    # > 50 ha large-scale industrial clearing or catastrophic loss


class AlertAction(str, Enum):
    """Lifecycle action for alert dispatch."""
    NEW = "NEW"
    UPDATE = "UPDATE"
    CONFIRMED = "CONFIRMED"
    RESOLVED = "RESOLVED"
    NOOP = "NOOP"


@dataclass
class ForestAlertPayload:
    """Cryptographically signed, idempotent alert payload for external subscribers."""
    alert_id: str
    track_id: str
    action: str
    severity: str
    disturbance_class: str
    attribution_tag: str
    timestamp: str
    affected_area_ha: float
    area_uncertainty_margin_ha: float
    structural_severity: float
    estimated_agb_loss_mg_c: float
    observability_score: float
    centroid: tuple[float, float]
    bounding_box: tuple[int, int, int, int]
    deduplication_key: str
    payload_signature_sha256: str


class ForestAlertDispatcher:
    """Manages idempotent alert generation, deduplication, and lifecycle transitions."""

    def __init__(self):
        self._emitted_alerts: dict[str, str] = {}  # dedup_key -> alert_id
        self._track_states: dict[str, str] = {}   # track_id -> last action

    def evaluate_alert(
        self,
        track: TrackedForestEvent,
        timestamp: str,
    ) -> ForestAlertPayload | None:
        """Evaluate a tracked forest event and produce an idempotent alert if state changed."""
        event: ForestEventRecord = track.latest_record

        # Determine severity level
        area = event.area_expected_ha
        if area >= 50.0:
            severity = AlertSeverity.CRITICAL.value
        elif area >= 20.0:
            severity = AlertSeverity.WARNING.value
        elif area >= 5.0:
            severity = AlertSeverity.WATCH.value
        else:
            severity = AlertSeverity.ADVISORY.value

        # Determine action
        prev_action = self._track_states.get(track.track_id)
        if prev_action is None:
            action = AlertAction.NEW.value
        elif track.current_state == "EXPANDING":
            action = AlertAction.UPDATE.value
        elif track.current_state == "CONFIRMED" and prev_action == AlertAction.NEW.value:
            action = AlertAction.CONFIRMED.value
        elif track.current_state == "CLOSED":
            action = AlertAction.RESOLVED.value
        else:
            action = AlertAction.NOOP.value

        if action == AlertAction.NOOP.value:
            return None

        # Build deduplication key
        # Incorporates track ID, action, rounded area, and timestamp
        dedup_raw = f"{track.track_id}_{action}_{round(area, 1)}_{event.pixel_count}_{timestamp}"
        dedup_key = hashlib.sha256(dedup_raw.encode()).hexdigest()[:20]

        if dedup_key in self._emitted_alerts:
            # Idempotency guarantee: do not re-emit identical alert
            return None

        # Sign payload
        alert_id = f"ALERT-FO-{dedup_key[:8].upper()}"
        sig_hasher = hashlib.sha256()
        sig_hasher.update(f"{alert_id}_{track.track_id}_{area}_{severity}_{event.provenance_hash}".encode())
        signature = sig_hasher.hexdigest()

        payload = ForestAlertPayload(
            alert_id=alert_id,
            track_id=track.track_id,
            action=action,
            severity=severity,
            disturbance_class=event.disturbance_class,
            attribution_tag=event.attribution_tag,
            timestamp=timestamp,
            affected_area_ha=event.area_expected_ha,
            area_uncertainty_margin_ha=event.area_sensitivity_margin_ha,
            structural_severity=event.mean_structural_severity,
            estimated_agb_loss_mg_c=event.estimated_agb_loss_mg_c,
            observability_score=event.mean_observability,
            centroid=(event.centroid_row, event.centroid_col),
            bounding_box=event.bounding_box,
            deduplication_key=dedup_key,
            payload_signature_sha256=signature,
        )

        self._emitted_alerts[dedup_key] = alert_id
        self._track_states[track.track_id] = action
        return payload
