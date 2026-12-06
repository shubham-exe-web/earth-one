from __future__ import annotations

import numpy as np
from earth_one.forest.fusion import TriStateForestDecision
from earth_one.forest.observability import evaluate_forest_observability
from earth_one.forest.events import extract_forest_events
from earth_one.forest.tracking import ForestEventTracker
from earth_one.forest.alerting import ForestAlertDispatcher, AlertSeverity, AlertAction


def test_idempotent_alerting_and_deduplication():
    tracker = ForestEventTracker()
    dispatcher = ForestAlertDispatcher()
    H, W = 32, 32
    scl = np.full((H, W), 4, dtype=np.int32)
    obs = evaluate_forest_observability(scl=scl, shape=(H, W))

    # Large event: 30x30 = 900 pixels * 0.04 ha = 36 ha -> AlertSeverity.WARNING
    mask = np.zeros((H, W), dtype=bool)
    mask[1:31, 1:31] = True
    fused = np.where(mask, 0.80, 0.0).astype(np.float32)
    dec = TriStateForestDecision(
        label_raster=np.where(mask, 2, 1).astype(np.int8),
        is_disturbance=mask,
        is_no_disturbance=~mask,
        is_unresolved=np.zeros((H, W), dtype=bool),
        disturbance_pixel_count=900,
        no_disturbance_pixel_count=(H * W) - 900,
        unresolved_pixel_count=0,
        provenance_hash="alert_p1",
    )
    seg = extract_forest_events(decision=dec, fused_evidence=fused, observability=obs)
    tracks = tracker.update(seg, "2023-02-01T00:00:00")
    assert len(tracks) == 1

    # First evaluation: must emit NEW alert
    alert1 = dispatcher.evaluate_alert(tracks[0], "2023-02-01T00:00:00")
    assert alert1 is not None
    assert alert1.action == AlertAction.NEW.value
    assert alert1.severity == AlertSeverity.WARNING.value
    assert len(alert1.payload_signature_sha256) == 64

    # Duplicate execution with identical data: must return None (idempotent deduplication)
    alert2 = dispatcher.evaluate_alert(tracks[0], "2023-02-01T00:00:00")
    assert alert2 is None
