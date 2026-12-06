from __future__ import annotations

"""Forest Disturbance Module 4: Global Representative Pilots & AOI Activations.

Defines 5 standardized global forest disturbance pilot activations spanning:
1. AMAZON_PARA_2023 (Tropical Humid Evergreen Rainforest - Pará, Brazil)
2. CERRADO_MATOPIBA_2023 (Seasonal Tropical Dry Forest / Savanna - Maranhão, Brazil)
3. SUMATRA_RIAU_2022 (Tropical Peatland & Agroforestry / Plantation - Riau, Indonesia)
4. OREGON_CASCADES_2022 (Temperate Mixed Coniferous Forest - Western Cascades, USA)
5. BOREAL_NWT_2023 (Boreal Taiga & Peatland - Northwest Territories, Canada)
"""

import hashlib
from dataclasses import dataclass
from typing import Literal
import numpy as np

from .config import ForestConfig, DEFAULT_FOREST_CONFIG
from .ontology import ForestRegimeType, ForestDisturbanceClass
from .baseline import build_forest_baseline, ForestBaselineResult
from .observability import evaluate_forest_observability, ForestObservabilityResult
from .features import extract_forest_features, ForestFeatureStack
from .fusion import fuse_forest_evidence, ForestFusionResult
from .persistence import evaluate_temporal_persistence, ForestPersistenceResult
from .attribution import attribute_forest_disturbance, DisturbanceAttributionResult
from .events import extract_forest_events, ForestSegmentationResult
from .validation_hierarchy import evaluate_tier_b_operational, TierBResult


@dataclass
class ForestPilotActivation:
    """Standardized metadata and data package for a representative regional pilot."""
    pilot_id: str
    region_name: str
    regime_type: ForestRegimeType
    eval_year: int
    eval_epoch_iso: str
    bbox_latlon: tuple[float, float, float, float]  # (min_lon, min_lat, max_lon, max_lat)
    description: str
    reference_source: str  # e.g. "PRODES_AMAZON", "MAPBIOMAS_ALERTA", "GFW_HANSEN_LOSS"
    
    shape: tuple[int, int]
    baseline: ForestBaselineResult
    observability: ForestObservabilityResult
    features: ForestFeatureStack
    fusion: ForestFusionResult
    persistence: ForestPersistenceResult
    attribution: DisturbanceAttributionResult
    segmentation: ForestSegmentationResult
    reference_mask: np.ndarray
    tier_b_result: TierBResult
    provenance_hash: str


def generate_pilot_activation(
    pilot_id: str,
    shape: tuple[int, int] = (64, 64),
    seed: int = 42,
    config: ForestConfig = DEFAULT_FOREST_CONFIG,
) -> ForestPilotActivation:
    """Generate a fully populated, physically consistent pilot activation for evaluation."""
    rng = np.random.default_rng(seed)
    H, W = shape

    if pilot_id == "AMAZON_PARA_2023":
        regime = "TROPICAL_HUMID_RAINFOREST"
        region_name = "Pará / São Félix do Xingu, Brazil"
        eval_year = 2023
        eval_epoch = "2023-08-15T14:20:00"
        bbox = (-52.8, -6.9, -52.4, -6.5)
        desc = "Industrial clearings, logging roads, and pasture conversion under intermittent tropical cloud cover."
        ref_source = "PRODES_AMAZON"

        # Baseline: dense tropical canopy (NBR ~ 0.68, SAR VH ~ -12.5 dB, Tree Cover ~ 95%)
        tree_cover = np.clip(rng.normal(95.0, 3.0, (H, W)), 80.0, 100.0).astype(np.float32)
        base_nbr = np.clip(rng.normal(0.68, 0.04, (H, W)), 0.55, 0.80).astype(np.float32)
        base_sar = np.clip(rng.normal(-12.5, 0.6, (H, W)), -14.5, -11.0).astype(np.float32)

        # Disturbance event: rectangular clearing 20x25 px in center-left (500 px = 20 ha)
        dist_mask = np.zeros((H, W), dtype=bool)
        dist_mask[18:38, 12:37] = True

        # SCL: 35% clouds outside disturbance, clear over clearing
        scl = np.full((H, W), 4, dtype=np.int32)
        cloud_pockets = rng.random((H, W)) < 0.35
        cloud_pockets[dist_mask] = False  # Clearing happened to be observed clear
        scl[cloud_pockets] = 9  # High prob cloud

        # Event observations:
        b08 = np.full((H, W), 3300.0, dtype=np.float32)
        b12 = np.full((H, W), 650.0, dtype=np.float32)
        sar_vh = base_sar.copy()

        # Over clearing: canopy collapse (drop 5 dB in VH, NBR drops to -0.30)
        b08[dist_mask] = 1100.0
        b12[dist_mask] = 2400.0
        sar_vh[dist_mask] = base_sar[dist_mask] - rng.uniform(4.0, 6.0, size=np.sum(dist_mask)).astype(np.float32)

        # Active fire context: mechanical clearing (no active fire)
        fire_hotspots = np.zeros((H, W), dtype=int)
        active_fire_ids = []

        # Reference mask (PRODES ground truth: overlaps 95% of disturbance)
        ref_mask = dist_mask.copy()
        # Add 5% edge disagreement
        ref_mask[18, 12:37] = False

    elif pilot_id == "CERRADO_MATOPIBA_2023":
        regime = "SEASONAL_TROPICAL_DRY_FOREST"
        region_name = "MATOPIBA / Western Bahia, Brazil"
        eval_year = 2023
        eval_epoch = "2023-07-20T13:45:00"
        bbox = (-45.8, -12.4, -45.4, -12.0)
        desc = "Large-scale center-pivot agricultural clearing with dry-season deciduous leaf-fall phenology."
        ref_source = "MAPBIOMAS_ALERTA"

        # Baseline: seasonal woodland savanna (NBR ~ 0.52, SAR VH ~ -14.0 dB, Tree Cover ~ 65%)
        tree_cover = np.clip(rng.normal(65.0, 8.0, (H, W)), 35.0, 85.0).astype(np.float32)
        base_nbr = np.clip(rng.normal(0.52, 0.05, (H, W)), 0.40, 0.65).astype(np.float32)
        base_sar = np.clip(rng.normal(-14.0, 0.8, (H, W)), -16.0, -12.0).astype(np.float32)

        # Disturbance: circular/block agricultural expansion 22x22 px (484 px = 19.36 ha)
        dist_mask = np.zeros((H, W), dtype=bool)
        dist_mask[22:44, 20:42] = True

        # SCL: 100% clear (dry season)
        scl = np.full((H, W), 4, dtype=np.int32)

        # Background seasonal defoliation: NBR drops by -0.10 across background, but SAR remains intact!
        b08 = np.full((H, W), 2700.0, dtype=np.float32)
        b12 = np.full((H, W), 1200.0, dtype=np.float32)
        sar_vh = base_sar.copy()

        # Disturbance: full clearing (bare soil + roots removed: SAR drops 4.5 dB, NBR drops by -0.45)
        b08[dist_mask] = 1050.0
        b12[dist_mask] = 2700.0
        sar_vh[dist_mask] = base_sar[dist_mask] - 4.5

        fire_hotspots = np.zeros((H, W), dtype=int)
        active_fire_ids = []
        ref_mask = dist_mask.copy()

    elif pilot_id == "SUMATRA_RIAU_2022":
        regime = "PLANTATION_AGROFORESTRY"
        region_name = "Riau Province, Sumatra, Indonesia"
        eval_year = 2022
        eval_epoch = "2022-09-10T03:30:00"
        bbox = (101.4, 0.6, 101.8, 1.0)
        desc = "Peatland forest clearing and canal disturbance under severe cloud and atmospheric haze."
        ref_source = "GFW_HANSEN_LOSS"

        tree_cover = np.clip(rng.normal(90.0, 4.0, (H, W)), 70.0, 100.0).astype(np.float32)
        base_nbr = np.clip(rng.normal(0.65, 0.04, (H, W)), 0.50, 0.75).astype(np.float32)
        base_sar = np.clip(rng.normal(-13.0, 0.7, (H, W)), -15.0, -11.5).astype(np.float32)

        dist_mask = np.zeros((H, W), dtype=bool)
        dist_mask[10:28, 30:52] = True  # 18x22 = 396 px = 15.84 ha

        # SCL: 80% thick cloud/haze cover! Optical is virtually blinded
        scl = np.full((H, W), 9, dtype=np.int32)
        scl[rng.random((H, W)) < 0.20] = 4  # Only 20% clear gaps

        b08 = np.full((H, W), 3100.0, dtype=np.float32)
        b12 = np.full((H, W), 800.0, dtype=np.float32)
        sar_vh = base_sar.copy()
        # SAR pierces clouds completely: -4.0 dB drop over clearing
        sar_vh[dist_mask] = base_sar[dist_mask] - 4.2

        fire_hotspots = np.zeros((H, W), dtype=int)
        active_fire_ids = []
        ref_mask = dist_mask.copy()

    elif pilot_id == "BOREAL_NWT_2023":
        regime = "BOREAL_TAIGA"
        region_name = "South Slave / Great Slave Lake, NWT, Canada"
        eval_year = 2023
        eval_epoch = "2023-08-01T19:15:00"
        bbox = (-116.2, 61.1, -115.8, 61.5)
        desc = "Mega-wildfire complex consuming mature black spruce forest; active fire association."
        ref_source = "CANADIAN_FOREST_SERVICE_FIRE"

        tree_cover = np.clip(rng.normal(70.0, 6.0, (H, W)), 45.0, 90.0).astype(np.float32)
        base_nbr = np.clip(rng.normal(0.55, 0.05, (H, W)), 0.42, 0.70).astype(np.float32)
        base_sar = np.clip(rng.normal(-15.0, 0.9, (H, W)), -17.5, -13.0).astype(np.float32)

        # Disturbance: massive wildfire burn scar covering 750 pixels (30 ha)
        dist_mask = np.zeros((H, W), dtype=bool)
        dist_mask[15:45, 15:40] = True

        scl = np.full((H, W), 4, dtype=np.int32)
        b08 = np.full((H, W), 2800.0, dtype=np.float32)
        b12 = np.full((H, W), 1100.0, dtype=np.float32)
        sar_vh = base_sar.copy()

        # Severe burn: high SWIR reflectance from ash/char, needle consumption
        b08[dist_mask] = 800.0
        b12[dist_mask] = 2900.0  # NBR ~ -0.56
        sar_vh[dist_mask] = base_sar[dist_mask] - 3.8

        # ACTIVE FIRE COINCIDENCE (Module 1 cross-module linkage)
        fire_hotspots = np.zeros((H, W), dtype=int)
        fire_hotspots[dist_mask] = 1
        active_fire_ids = ["WF-2023-CAN-0882", "WF-2023-CAN-0883"]
        ref_mask = dist_mask.copy()

    else:  # OREGON_CASCADES_2022 (Temperate Mixed Coniferous)
        pilot_id = "OREGON_CASCADES_2022"
        regime = "TEMPERATE_MIXED_CONIFEROUS"
        region_name = "Willamette National Forest, Oregon, USA"
        eval_year = 2022
        eval_epoch = "2022-07-28T18:40:00"
        bbox = (-122.3, 44.1, -121.9, 44.5)
        desc = "Stands of Douglas-fir undergoing checkerboard clearcut logging in steep mountain terrain."
        ref_source = "USFS_CLEARING_AUDIT"

        tree_cover = np.clip(rng.normal(88.0, 5.0, (H, W)), 70.0, 98.0).astype(np.float32)
        base_nbr = np.clip(rng.normal(0.62, 0.04, (H, W)), 0.48, 0.72).astype(np.float32)
        base_sar = np.clip(rng.normal(-13.5, 0.8, (H, W)), -15.5, -11.8).astype(np.float32)

        # Disturbance: two rectangular clearcut timber harvest patches (2x 180 px = 360 px = 14.4 ha)
        dist_mask = np.zeros((H, W), dtype=bool)
        dist_mask[10:25, 10:22] = True
        dist_mask[35:50, 35:47] = True

        scl = np.full((H, W), 4, dtype=np.int32)
        b08 = np.full((H, W), 3200.0, dtype=np.float32)
        b12 = np.full((H, W), 900.0, dtype=np.float32)
        sar_vh = base_sar.copy()

        b08[dist_mask] = 1150.0
        b12[dist_mask] = 2300.0
        sar_vh[dist_mask] = base_sar[dist_mask] - 4.5

        fire_hotspots = np.zeros((H, W), dtype=int)
        active_fire_ids = []
        ref_mask = dist_mask.copy()

    # Construct multi-year baseline stack (excluding eval_year)
    base_dates = [f"{eval_year - 3}-07-15", f"{eval_year - 2}-07-15", f"{eval_year - 1}-07-15"]
    nbr_stack = np.repeat(base_nbr[np.newaxis, ...], 3, axis=0)
    sar_stack = np.repeat(base_sar[np.newaxis, ...], 3, axis=0)

    base_res = build_forest_baseline(
        historical_nbr_stack=nbr_stack,
        historical_sar_vh_stack=sar_stack,
        tree_cover_prior_pct=tree_cover,
        baseline_dates=base_dates,
        target_start_date=f"{eval_year}-07-01",
        target_end_date=f"{eval_year}-08-30",
        config=config,
    )

    # Observability
    obs_res = evaluate_forest_observability(
        scl=scl,
        sar_vh_db=sar_vh,
        shape=shape,
        config=config,
    )

    # Features
    feats = extract_forest_features(
        b08=b08,
        b12=b12,
        baseline_nbr=base_nbr,
        sar_vh_db=sar_vh,
        baseline_sar_vh_db=base_sar,
        shape=shape,
        config=config,
    )

    # Evidence Fusion
    fusion_res = fuse_forest_evidence(
        features=feats,
        baseline=base_res,
        observability=obs_res,
        config=config,
    )

    # Persistence (simulating 2 consecutive confirmed observations)
    pers_res = evaluate_temporal_persistence(
        disturbance_history=[fusion_res.decision.is_disturbance, fusion_res.decision.is_disturbance],
        observability_history=[obs_res.is_well_observed, obs_res.is_well_observed],
        config=config,
    )

    # Causal Attribution
    attrib_res = attribute_forest_disturbance(
        disturbance_mask=pers_res.is_persistent,
        fire_hotspot_mask=fire_hotspots,
        active_fire_event_ids=active_fire_ids,
        config=config,
    )

    # Event Segmentation
    seg_res = extract_forest_events(
        decision=fusion_res.decision,
        fused_evidence=fusion_res.fused_evidence,
        observability=obs_res,
        persistence=pers_res,
        attribution=attrib_res,
        structural_severity=feats.structural_severity,
        config=config,
        event_id_prefix=f"FO-{pilot_id[:3]}",
    )

    # Tier B Operational Evaluation against Reference
    tier_b = evaluate_tier_b_operational(
        detected_mask=pers_res.is_persistent,
        reference_mask=ref_mask,
        reference_source=ref_source,
    )

    hasher = hashlib.sha256()
    hasher.update(f"{pilot_id}_{tier_b.f1_score}_{seg_res.total_disturbance_area_ha}".encode())
    prov_hash = hasher.hexdigest()[:16]

    return ForestPilotActivation(
        pilot_id=pilot_id,
        region_name=region_name,
        regime_type=regime,
        eval_year=eval_year,
        eval_epoch_iso=eval_epoch,
        bbox_latlon=bbox,
        description=desc,
        reference_source=ref_source,
        shape=shape,
        baseline=base_res,
        observability=obs_res,
        features=feats,
        fusion=fusion_res,
        persistence=pers_res,
        attribution=attrib_res,
        segmentation=seg_res,
        reference_mask=ref_mask,
        tier_b_result=tier_b,
        provenance_hash=prov_hash,
    )

PILOT_REGISTRY = [
    "AMAZON_PARA_2023",
    "CERRADO_MATOPIBA_2023",
    "SUMATRA_RIAU_2022",
    "OREGON_CASCADES_2022",
    "BOREAL_NWT_2023",
]
