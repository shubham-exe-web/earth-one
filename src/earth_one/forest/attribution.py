from __future__ import annotations

"""Forest Disturbance Module 4: Causal Attribution & Confounder Filtering.

Separates fire-driven forest disturbance (Module 1 cross-module intersection)
from mechanical clearing, agricultural expansion, and seasonal phenology confounders.
"""

import hashlib
from dataclasses import dataclass
import numpy as np

from .config import ForestConfig, DEFAULT_FOREST_CONFIG
from .ontology import DisturbanceAttributionTag


@dataclass
class DisturbanceAttributionResult:
    """Attribution classification raster and cross-module linkage metrics."""
    attribution_raster: np.ndarray       # String / tag per pixel
    is_fire_associated: np.ndarray       # Boolean mask
    is_mechanical_clearing: np.ndarray   # Boolean mask
    is_unresolved: np.ndarray            # Boolean mask
    fire_coincident_fraction: float
    mechanical_fraction: float
    unresolved_fraction: float
    attribution_confidence: float        # Heuristic confidence score in [0, 1]
    linked_module1_fire_events: list[str]
    provenance_hash: str


def attribute_forest_disturbance(
    disturbance_mask: np.ndarray,
    fire_hotspot_mask: np.ndarray | None = None,
    burn_scar_mask: np.ndarray | None = None,
    active_fire_event_ids: list[str] | None = None,
    delta_sar_vh_db: np.ndarray | None = None,
    geometric_regularity_mask: np.ndarray | None = None,
    silviculture_mask: np.ndarray | None = None,
    config: ForestConfig = DEFAULT_FOREST_CONFIG,
) -> DisturbanceAttributionResult:
    """Classify causal attribution across confirmed forest disturbance pixels in strict precedence:
    1. FIRE_ASSOCIATED -> 2. COMMERCIAL_SILVICULTURE -> 3. MECHANICAL_CLEARING -> 4. UNRESOLVED_DISTURBANCE.
    """
    shape = disturbance_mask.shape

    # 1. Fire association: check intersection with thermal / burn evidence
    fire_coincident = np.zeros(shape, dtype=bool)
    if fire_hotspot_mask is not None:
        fire_coincident |= (fire_hotspot_mask > 0)
    if burn_scar_mask is not None:
        fire_coincident |= (burn_scar_mask > 0)

    is_fire_associated = disturbance_mask & fire_coincident
    remaining = disturbance_mask & (~is_fire_associated)

    # 2. Commercial silviculture concession intersection
    is_silviculture = np.zeros(shape, dtype=bool)
    if silviculture_mask is not None:
        is_silviculture = remaining & (silviculture_mask > 0)
    non_fire_silv = remaining & (~is_silviculture)

    # 3. Structural & geometric corroboration for mechanical clearing
    if delta_sar_vh_db is not None or geometric_regularity_mask is not None:
        is_severe_sar = (delta_sar_vh_db <= -2.5) if delta_sar_vh_db is not None else np.zeros(shape, dtype=bool)
        is_regular_geom = (geometric_regularity_mask > 0) if geometric_regularity_mask is not None else np.zeros(shape, dtype=bool)
        is_mechanical = non_fire_silv & (is_severe_sar | is_regular_geom)
        is_unresolved = non_fire_silv & (~is_mechanical)
    else:
        is_mechanical = non_fire_silv
        is_unresolved = np.zeros(shape, dtype=bool)

    # Attribution tags
    attrib_raster = np.full(shape, DisturbanceAttributionTag.UNATTRIBUTED.value, dtype=object)
    attrib_raster[is_fire_associated] = DisturbanceAttributionTag.FIRE_ASSOCIATED.value
    attrib_raster[is_silviculture] = DisturbanceAttributionTag.COMMERCIAL_SILVICULTURE.value
    attrib_raster[is_mechanical] = DisturbanceAttributionTag.MECHANICAL_CLEARING.value
    attrib_raster[is_unresolved] = DisturbanceAttributionTag.UNRESOLVED_DISTURBANCE.value

    dist_total = int(np.sum(disturbance_mask))
    fire_count = int(np.sum(is_fire_associated))
    mech_count = int(np.sum(is_mechanical))
    unres_count = int(np.sum(is_unresolved))

    fire_frac = float(fire_count / dist_total) if dist_total > 0 else 0.0
    mech_frac = float(mech_count / dist_total) if dist_total > 0 else 0.0
    unres_frac = float(unres_count / dist_total) if dist_total > 0 else 0.0

    # Overall attribution confidence score: high for fire (thermal ground truth),
    # moderate for mechanical, lower for unresolved
    if dist_total > 0:
        conf = float((fire_count * 0.95 + mech_count * 0.85 + unres_count * 0.40) / dist_total)
    else:
        conf = 1.0

    linked_fires = active_fire_event_ids if active_fire_event_ids and fire_count > 0 else []

    # Provenance
    hasher = hashlib.sha256()
    hasher.update(disturbance_mask.tobytes()[:256])
    hasher.update(str(fire_frac).encode())
    hasher.update(str(unres_frac).encode())
    prov_hash = hasher.hexdigest()[:16]

    return DisturbanceAttributionResult(
        attribution_raster=attrib_raster,
        is_fire_associated=is_fire_associated,
        is_mechanical_clearing=is_mechanical,
        is_unresolved=is_unresolved,
        fire_coincident_fraction=fire_frac,
        mechanical_fraction=mech_frac,
        unresolved_fraction=unres_frac,
        attribution_confidence=round(conf, 3),
        linked_module1_fire_events=linked_fires,
        provenance_hash=prov_hash,
    )
