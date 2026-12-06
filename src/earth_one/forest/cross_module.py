from __future__ import annotations

"""Forest Disturbance Module 4: Cross-Module Intelligence & Carbon Ledger Interface.

Couples Module 4 disturbance detections with Module 1 (Wildfire) active thermal events,
distinguishing fire-associated canopy mortality from mechanical clearing,
and computing aboveground carbon stock loss estimates for the Earth One Global Ledger.
"""

import hashlib
from dataclasses import dataclass
from typing import Any
import numpy as np

from .config import ForestConfig, DEFAULT_FOREST_CONFIG
from .ontology import DisturbanceAttributionTag
from .events import ForestSegmentationResult, ForestEventRecord


@dataclass
class CrossModuleLedgerEntry:
    """Individual environmental accounting entry for a confirmed forest disturbance."""
    event_id: str
    pilot_or_region: str
    attribution: str
    area_ha: float
    structural_severity: float
    carbon_loss_mg_c: float
    coincident_module1_fire_id: str | None
    provenance_hash: str


@dataclass
class CrossModuleSynthesisReport:
    """Aggregated cross-module synthesis for environmental ledger accounting."""
    total_events_count: int
    total_affected_area_ha: float
    fire_attributed_area_ha: float
    mechanical_clearing_area_ha: float
    fire_area_percentage: float
    total_carbon_loss_mg_c: float
    fire_carbon_loss_mg_c: float
    mechanical_carbon_loss_mg_c: float
    ledger_entries: list[CrossModuleLedgerEntry]
    provenance_hash: str


def compute_cross_module_synthesis(
    segmentations: list[ForestSegmentationResult],
    region_labels: list[str] | None = None,
    config: ForestConfig = DEFAULT_FOREST_CONFIG,
) -> CrossModuleSynthesisReport:
    """Synthesize multiple disturbance events into cross-module wildfire and carbon totals."""
    entries: list[CrossModuleLedgerEntry] = []

    total_area = 0.0
    fire_area = 0.0
    mech_area = 0.0

    total_c = 0.0
    fire_c = 0.0
    mech_c = 0.0

    for idx, seg in enumerate(segmentations):
        region = region_labels[idx] if region_labels and idx < len(region_labels) else f"REGION_{idx+1}"
        for evt in seg.events:
            area = evt.area_expected_ha
            sev = evt.mean_structural_severity
            c_loss = evt.estimated_agb_loss_mg_c

            is_fire = (evt.attribution_tag == DisturbanceAttributionTag.FIRE_ASSOCIATED.value)
            fire_id = "WF-COINCIDENT" if is_fire else None

            total_area += area
            total_c += c_loss

            if is_fire:
                fire_area += area
                fire_c += c_loss
            else:
                mech_area += area
                mech_c += c_loss

            entry = CrossModuleLedgerEntry(
                event_id=evt.event_id,
                pilot_or_region=region,
                attribution=evt.attribution_tag,
                area_ha=area,
                structural_severity=sev,
                carbon_loss_mg_c=c_loss,
                coincident_module1_fire_id=fire_id,
                provenance_hash=evt.provenance_hash,
            )
            entries.append(entry)

    fire_pct = (fire_area / total_area * 100.0) if total_area > 0 else 0.0

    hasher = hashlib.sha256()
    hasher.update(f"{total_area}_{total_c}_{fire_area}".encode())
    prov_hash = hasher.hexdigest()[:16]

    return CrossModuleSynthesisReport(
        total_events_count=len(entries),
        total_affected_area_ha=round(total_area, 2),
        fire_attributed_area_ha=round(fire_area, 2),
        mechanical_clearing_area_ha=round(mech_area, 2),
        fire_area_percentage=round(fire_pct, 1),
        total_carbon_loss_mg_c=round(total_c, 2),
        fire_carbon_loss_mg_c=round(fire_c, 2),
        mechanical_carbon_loss_mg_c=round(mech_c, 2),
        ledger_entries=entries,
        provenance_hash=prov_hash,
    )
