from __future__ import annotations

import pytest
from earth_one.forest.ontology import (
    ForestDisturbanceClass,
    TriStateForestLabel,
    DisturbanceLifecycleState,
    DisturbanceAttributionTag,
)


def test_ontology_classes():
    expected_classes = {
        "FOREST_LOSS_CLEARING",
        "FOREST_DEGRADATION",
        "TEMPORARY_DISTURBANCE",
        "NON_FOREST_CHANGE",
        "UNRESOLVED",
        "RECOVERY",
    }
    actual_classes = {c.value for c in ForestDisturbanceClass}
    assert expected_classes == actual_classes


def test_tristate_labels():
    labels = {l.value for l in TriStateForestLabel}
    assert labels == {"DISTURBANCE", "NO_DISTURBANCE", "UNRESOLVED"}


def test_lifecycle_states():
    states = {s.value for s in DisturbanceLifecycleState}
    assert "EMERGING" in states
    assert "CONFIRMED" in states
    assert "EXPANDING" in states
    assert "STABILIZED" in states
    assert "CLOSED" in states


def test_attribution_tags():
    tags = {t.value for t in DisturbanceAttributionTag}
    assert "FIRE_ASSOCIATED" in tags
    assert "MECHANICAL_CLEARING" in tags
    assert "LOGGING_INFRASTRUCTURE" in tags
    assert "AGRICULTURAL_CONVERSION" in tags
