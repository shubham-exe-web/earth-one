from __future__ import annotations

"""Forest Disturbance Module 4: Ontology & Taxonomy Definitions.

Strictly enforces biophysical distinctions between permanent forest loss / clearing,
canopy degradation, temporary phenological or moisture disturbance, non-forest change,
and unresolved / unobserved states.
"""

from enum import Enum
from typing import Literal


class ForestDisturbanceClass(str, Enum):
    """Primary disturbance classification states."""
    FOREST_LOSS_CLEARING = "FOREST_LOSS_CLEARING"
    FOREST_DEGRADATION = "FOREST_DEGRADATION"
    TEMPORARY_DISTURBANCE = "TEMPORARY_DISTURBANCE"
    NON_FOREST_CHANGE = "NON_FOREST_CHANGE"
    UNRESOLVED = "UNRESOLVED"
    RECOVERY = "RECOVERY"


class TriStateForestLabel(str, Enum):
    """Core tri-state inference label separating lack of evidence from absence of disturbance."""
    DISTURBANCE = "DISTURBANCE"
    NO_DISTURBANCE = "NO_DISTURBANCE"
    UNRESOLVED = "UNRESOLVED"


class DisturbanceLifecycleState(str, Enum):
    """Lifecycle progression of a tracked forest disturbance event object."""
    CANDIDATE = "CANDIDATE"
    EMERGING = "EMERGING"
    CONFIRMED = "CONFIRMED"
    EXPANDING = "EXPANDING"
    STABILIZED = "STABILIZED"
    CLOSED = "CLOSED"


class DisturbanceAttributionTag(str, Enum):
    """Causal attribution category derived from cross-module evidence and spectral signatures."""
    FIRE_ASSOCIATED = "FIRE_ASSOCIATED"
    COMMERCIAL_SILVICULTURE = "COMMERCIAL_SILVICULTURE"
    MECHANICAL_CLEARING = "MECHANICAL_CLEARING"
    LOGGING_INFRASTRUCTURE = "LOGGING_INFRASTRUCTURE"
    AGRICULTURAL_CONVERSION = "AGRICULTURAL_CONVERSION"
    NATURAL_DISTURBANCE = "NATURAL_DISTURBANCE"
    UNRESOLVED_DISTURBANCE = "UNRESOLVED_DISTURBANCE"
    UNATTRIBUTED = "UNATTRIBUTED"


ForestRegimeType = Literal[
    "TROPICAL_HUMID_RAINFOREST",
    "SEASONAL_TROPICAL_DRY_FOREST",
    "TEMPERATE_MIXED_CONIFEROUS",
    "BOREAL_TAIGA",
    "PLANTATION_AGROFORESTRY",
    "MANGROVE_COASTAL",
    "MIXED_UNCERTAIN",
]
