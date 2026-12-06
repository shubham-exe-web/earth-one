from __future__ import annotations

"""Forest Disturbance Module 4: Real Data Specifications & STAC Query Generator.

Formulates concrete geographical coordinates, projected coordinate reference systems (CRS),
acquisition epoch windows, and STAC search payloads for 5 representative global forest AOIs.
"""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ForestAOISpec:
    """Rigorous geospatial and temporal specification for a real-world evaluation AOI."""
    aoi_id: str
    region_name: str
    biome_regime: str
    bbox_wgs84: tuple[float, float, float, float]  # (min_lon, min_lat, max_lon, max_lat)
    target_epsg: int                               # Projected UTM CRS EPSG code
    sentinel2_tile_id: str                         # MGRS Tile ID
    sentinel1_relative_orbit: int                  # S1 Relative Orbit number
    target_eval_window: tuple[str, str]            # (start_iso, end_iso)
    baseline_window: tuple[str, str]               # (start_iso, end_iso) - strictly excludes target year
    primary_reference_target: str                  # Key into OFFICIAL_FOREST_REFERENCES


REAL_FOREST_AOIS: dict[str, ForestAOISpec] = {
    "PARÁ_AMAZON": ForestAOISpec(
        aoi_id="PARÁ_AMAZON",
        region_name="São Félix do Xingu, Pará, Brazil",
        biome_regime="TROPICAL_HUMID_RAINFOREST",
        bbox_wgs84=(-52.80, -6.90, -52.40, -6.50),
        target_epsg=32722,  # WGS 84 / UTM zone 22S
        sentinel2_tile_id="T22MET",
        sentinel1_relative_orbit=38,
        target_eval_window=("2023-08-01", "2023-09-30"),
        baseline_window=("2020-07-01", "2022-08-30"),
        primary_reference_target="PRODES_AMAZON",
    ),
    "CERRADO_MATOPIBA": ForestAOISpec(
        aoi_id="CERRADO_MATOPIBA",
        region_name="Western Bahia, MATOPIBA, Brazil",
        biome_regime="SEASONAL_TROPICAL_DRY_FOREST",
        bbox_wgs84=(-45.80, -12.40, -45.40, -12.00),
        target_epsg=32723,  # WGS 84 / UTM zone 23S
        sentinel2_tile_id="T23LMC",
        sentinel1_relative_orbit=82,
        target_eval_window=("2023-07-01", "2023-08-31"),
        baseline_window=("2020-06-01", "2022-07-31"),
        primary_reference_target="MAPBIOMAS_ALERTA",
    ),
    "SUMATRA_RIAU": ForestAOISpec(
        aoi_id="SUMATRA_RIAU",
        region_name="Riau Province, Sumatra, Indonesia",
        biome_regime="PLANTATION_AGROFORESTRY",
        bbox_wgs84=(101.40, 0.60, 101.80, 1.00),
        target_epsg=32647,  # WGS 84 / UTM zone 47N
        sentinel2_tile_id="T47NPD",
        sentinel1_relative_orbit=98,
        target_eval_window=("2022-08-01", "2022-09-30"),
        baseline_window=("2019-08-01", "2021-08-31"),
        primary_reference_target="GFW_HANSEN_LOSS",
    ),
    "OREGON_CASCADES": ForestAOISpec(
        aoi_id="OREGON_CASCADES",
        region_name="Willamette National Forest, Oregon, USA",
        biome_regime="TEMPERATE_MIXED_CONIFEROUS",
        bbox_wgs84=(-122.30, 44.10, -121.90, 44.50),
        target_epsg=32610,  # WGS 84 / UTM zone 10N
        sentinel2_tile_id="T10TER",
        sentinel1_relative_orbit=115,
        target_eval_window=("2022-07-01", "2022-08-31"),
        baseline_window=("2019-07-01", "2021-07-31"),
        primary_reference_target="USFS_CLEARING_AUDIT",
    ),
    "BOREAL_NWT": ForestAOISpec(
        aoi_id="BOREAL_NWT",
        region_name="South Slave / Great Slave Lake, NWT, Canada",
        biome_regime="BOREAL_TAIGA",
        bbox_wgs84=(-116.20, 61.10, -115.80, 61.50),
        target_epsg=32611,  # WGS 84 / UTM zone 11N
        sentinel2_tile_id="T11VME",
        sentinel1_relative_orbit=128,
        target_eval_window=("2023-08-01", "2023-08-31"),
        baseline_window=("2020-07-01", "2022-07-31"),
        primary_reference_target="CANADIAN_FOREST_SERVICE_FIRE",
    ),
}


def build_stac_search_payload(
    aoi_spec: ForestAOISpec,
    collection: str = "sentinel-2-l2a",
    is_target_period: bool = True,
    max_cloud_cover_pct: float = 40.0,
) -> dict[str, Any]:
    """Generate deterministic STAC search request for Copernicus Data Space Ecosystem."""
    time_window = aoi_spec.target_eval_window if is_target_period else aoi_spec.baseline_window
    datetime_query = f"{time_window[0]}T00:00:00Z/{time_window[1]}T23:59:59Z"

    payload: dict[str, Any] = {
        "collections": [collection],
        "bbox": list(aoi_spec.bbox_wgs84),
        "datetime": datetime_query,
        "limit": 50,
    }

    if "sentinel-2" in collection:
        payload["query"] = {
            "eo:cloud_cover": {"lte": max_cloud_cover_pct}
        }
    elif "sentinel-1" in collection:
        payload["query"] = {
            "sat:relative_orbit": {"eq": aoi_spec.sentinel1_relative_orbit},
            "sar:polarizations": {"contains": ["VV", "VH"]},
            "sar:instrument_mode": {"eq": "IW"},
        }

    return payload
