#!/usr/bin/env python3
"""Extract real Planetary Computer STAC multi-sensor EO stacks + live ERA5 precipitation
onto unbiased, pre-defined CEMS areaOfInterestA-centered local UTM 10 m x 10 m grids
(1536 x 1536 pixels = 15.36 km x 15.36 km = 235.9296 km^2) across all 11 activations,
and execute the complete frozen Earth One Flood 5-channel framework end-to-end.

Scientific & Geometric Guarantees:
1. Unbiased spatial window selection: each event tile is centered strictly on the
   geometric polygon centroid of the pre-delineation CEMS `areaOfInterestA` polygon
   (never inspecting `observedEventA` flood labels).
2. True metric UTM 10.0 m x 10.0 m coordinates (`EPSG:326xx/327xx`, snapped to integer
   10 m bounds) before computing DEM slopes, 5 x 5 (50 m x 50 m) local relief,
   Euclidean valley widths, and spatial semivariograms.
3. Full five-channel genuine model execution:
   - Channel A: `sentinel-1-rtc` dual-pol VV + VH (linear gamma0 backscatter)
   - Channel B: `sentinel-2-l2a` B03, B08, B11, SCL (clear classes strictly {4, 5, 6})
   - Channel C: `jrc-gsw` 38-year surface water occurrence novelty (`jrc_valid_mask` tracked)
   - Channel D: Live ERA5 reanalysis 72-h precipitation + 1991-2020 same-month climatology
     via Open-Meteo Historical Weather API
   - Channel E: `cop-dem-glo-30` metric UTM elevation & slope (`dem_valid_mask` tracked)
   - Frozen `classify_biophysical_regime` (v0.2), coastal intertidal suppression, blended
     gated physics fusion, additive Mode A / SAR / Otsu baselines, and tri-state partition.
4. Zero synthetic data generation and zero post-hoc score calibration.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote, urlparse

import numpy as np
import rasterio
from rasterio.features import rasterize
from rasterio.transform import from_bounds
from rasterio.warp import Resampling, reproject, transform as rio_transform, transform_bounds, transform_geom
import requests
import shapefile
from shapely.geometry import box, mapping, shape
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from earth_one.coastal_context import compute_intertidal_suppression_mask
from earth_one.flood import (
    DEFAULT_OPERATIVE_CONFIG_PATH,
    FloodEvidenceConfig,
    compute_optical_water_evidence,
    compute_rainfall_context,
    compute_sar_water_evidence,
    compute_terrain_plausibility,
    fuse_flood_evidence,
    load_operative_flood_config,
)
from earth_one.flood_tristate import (
    compute_observability_component_arrays,
    compute_tristate_flood_decision,
)
from earth_one.regime_router import classify_biophysical_regime

STAC_SEARCH_URL = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
SAS_SIGN_URL = "https://planetarycomputer.microsoft.com/api/sas/v1/sign?href="
OPEN_METEO_ARCHIVE = "https://archive-api.open-meteo.com/v1/archive"

MANIFEST_PATH = ROOT / "results" / "flood_v1.0" / "frozen_cohort_manifest.json"
CEMS_REPO_DIR = ROOT / "data" / "cems_reference_vectors"
OUT_BENCHMARK_DIR = ROOT / "data" / "flood_benchmark_rasters"
FIG3_NPZ_PATH = OUT_BENCHMARK_DIR / "fig3_real_eo_rasters.npz"
OUT_MANIFEST_PATH = ROOT / "results" / "flood_v1.0" / "real_eo_extraction_manifest.json"
VAL_MANIFEST_PATH = ROOT / "results" / "flood_v1.0" / "validation_manifest_1536_utm10m.json"

SESSION = requests.Session()
_SAS_CACHE: dict[str, str] = {}


def sign_asset(href: str) -> str:
    """Sign a Planetary Computer blob href with container-level SAS caching and 429 backoff."""
    parsed = urlparse(href)
    container_key = f"{parsed.netloc}/{parsed.path.lstrip('/').split('/')[0]}"
    if container_key in _SAS_CACHE:
        sep = "&" if "?" in href else "?"
        return f"{href}{sep}{_SAS_CACHE[container_key]}"

    for attempt in range(6):
        resp = SESSION.get(SAS_SIGN_URL + quote(href, safe=""), timeout=30)
        if resp.status_code == 429 or resp.status_code >= 500:
            time.sleep(min(30, 2 ** (attempt + 1)))
            continue
        resp.raise_for_status()
        signed = resp.json()["href"]
        if "?" in signed:
            _SAS_CACHE[container_key] = signed.split("?", 1)[1]
        return signed
    resp.raise_for_status()
    return href


def search_stac(
    collection: str,
    bbox_wgs84: list[float],
    datetime_range: str | None = None,
    limit: int = 30,
) -> list[dict]:
    payload: dict = {"collections": [collection], "bbox": bbox_wgs84, "limit": limit}
    if datetime_range:
        payload["datetime"] = datetime_range
    for attempt in range(6):
        resp = SESSION.post(STAC_SEARCH_URL, json=payload, timeout=30)
        if resp.status_code == 429 or resp.status_code >= 500:
            time.sleep(min(25, 2 ** (attempt + 1)))
            continue
        resp.raise_for_status()
        return resp.json().get("features", [])
    resp.raise_for_status()
    return []


def bbox_overlap_frac(item_bbox: list[float], target_bbox: list[float]) -> float:
    ix0 = max(item_bbox[0], target_bbox[0])
    iy0 = max(item_bbox[1], target_bbox[1])
    ix1 = min(item_bbox[2], target_bbox[2])
    iy1 = min(item_bbox[3], target_bbox[3])
    if ix1 <= ix0 or iy1 <= iy0:
        return 0.0
    area_t = max(1e-12, (target_bbox[2] - target_bbox[0]) * (target_bbox[3] - target_bbox[1]))
    return ((ix1 - ix0) * (iy1 - iy0)) / area_t


def _parse_utc(dt_str: str) -> datetime:
    s = dt_str.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _items_geom_union(items: list[dict]):
    geoms = [shape(g["geometry"]) for g in items if g.get("geometry")]
    if not geoms:
        return None
    return unary_union(geoms)


def geom_overlap_frac(items: list[dict], tile_poly) -> float:
    u = _items_geom_union(items)
    if u is None or tile_poly.area <= 0:
        return 0.0
    return float(u.intersection(tile_poly).area / tile_poly.area)


def pair_geom_overlap_frac(grp_post: list[dict], grp_pre: list[dict], tile_poly) -> tuple[float, float, float]:
    u_post = _items_geom_union(grp_post)
    u_pre = _items_geom_union(grp_pre)
    if u_post is None or u_pre is None or tile_poly.area <= 0:
        return 0.0, 0.0, 0.0
    post_cov = float(u_post.intersection(tile_poly).area / tile_poly.area)
    pre_cov = float(u_pre.intersection(tile_poly).area / tile_poly.area)
    pair_cov = float(u_post.intersection(u_pre).intersection(tile_poly).area / tile_poly.area)
    return post_cov, pre_cov, pair_cov


def select_best_rtc_pair(
    bbox_wgs84: list[float],
    ref_datetime_str: str,
    temporal_cfg: dict,
    tile_poly=None,
) -> tuple[list[dict], list[dict], dict]:
    """Select CEMS-reference-anchored post-event S1 RTC and strict same-orbit/pass repeat pre-event scene."""
    ref_dt = _parse_utc(ref_datetime_str)
    if tile_poly is None:
        tile_poly = box(*bbox_wgs84)
    min_cov = float(temporal_cfg.get("s1_min_bbox_coverage", 0.80))
    partial_min_cov = 0.45
    pre_min_d = float(temporal_cfg.get("s1_pre_interval_days_min", 5.5))
    pre_max_d = float(temporal_cfg.get("s1_pre_interval_days_max", 24.5))

    post_start = (ref_dt - timedelta(days=10)).strftime("%Y-%m-%dT00:00:00Z")
    post_end = (ref_dt + timedelta(days=10)).strftime("%Y-%m-%dT23:59:59Z")
    post_items = search_stac("sentinel-1-rtc", bbox_wgs84, f"{post_start}/{post_end}", limit=80)
    if not post_items:
        raise RuntimeError(f"Missing sentinel-1-rtc post items around ref={ref_datetime_str} bbox={bbox_wgs84}")

    post_groups: dict[tuple[str, int | None, str | None], list[dict]] = {}
    for it in post_items:
        p = it["properties"]
        key = (p["datetime"][:13], p.get("sat:relative_orbit"), p.get("sat:orbit_state"))
        post_groups.setdefault(key, []).append(it)

    candidates = []
    for (_hour_key, orb_post, pass_post), grp_post in post_groups.items():
        if orb_post is None or pass_post is None:
            continue
        post_cov_geom = geom_overlap_frac(grp_post, tile_poly)
        if post_cov_geom < partial_min_cov:
            continue
        t_post = _parse_utc(grp_post[0]["properties"]["datetime"])
        dt_signed_h = (t_post - ref_dt).total_seconds() / 3600.0
        dt_abs_h = abs(dt_signed_h)

        # Strict repeat-pass search in [pre_min_d, pre_max_d] prior to the selected post scene
        pre_start = (t_post - timedelta(days=26)).strftime("%Y-%m-%dT00:00:00Z")
        pre_end = (t_post - timedelta(days=5)).strftime("%Y-%m-%dT23:59:59Z")
        pre_items = search_stac("sentinel-1-rtc", bbox_wgs84, f"{pre_start}/{pre_end}", limit=60)
        pre_groups: dict[str, list[dict]] = {}
        for pit in pre_items:
            pp = pit["properties"]
            if pp.get("sat:relative_orbit") != orb_post or pp.get("sat:orbit_state") != pass_post:
                continue
            t_pre = _parse_utc(pp["datetime"])
            gap_d = (t_post - t_pre).total_seconds() / 86400.0
            if pre_min_d <= gap_d <= pre_max_d:
                pre_groups.setdefault(pp["datetime"][:13], []).append(pit)

        best_pre = None
        best_pre_rank = None
        for grp_pre in pre_groups.values():
            _, pre_cov_geom, pair_cov_geom = pair_geom_overlap_frac(grp_post, grp_pre, tile_poly)
            if pair_cov_geom < partial_min_cov:
                continue
            t_pre = _parse_utc(grp_pre[0]["properties"]["datetime"])
            gap_d = (t_post - t_pre).total_seconds() / 86400.0
            rank = (1 if pair_cov_geom >= 0.98 else 0, round(pair_cov_geom, 3), -gap_d)
            if best_pre_rank is None or rank > best_pre_rank:
                best_pre_rank = rank
                best_pre = (grp_pre, pre_cov_geom, pair_cov_geom, gap_d, t_pre)

        if best_pre is None:
            continue

        grp_pre, pre_cov_geom, pair_cov_geom, gap_d, t_pre = best_pre
        if pair_cov_geom >= min_cov and dt_abs_h <= 72.0:
            sel_bucket = 0
        elif pair_cov_geom >= partial_min_cov and dt_abs_h <= 72.0:
            sel_bucket = 1
        elif pair_cov_geom >= min_cov:
            sel_bucket = 2
        else:
            sel_bucket = 3
        candidates.append((sel_bucket, round(dt_abs_h, 2), -round(pair_cov_geom, 3), dt_signed_h, t_post, grp_post, post_cov_geom, t_pre, grp_pre, pre_cov_geom, pair_cov_geom, gap_d, orb_post, pass_post))

    if not candidates:
        raise RuntimeError(f"No same-orbit/pass repeat-pass sentinel-1-rtc pair found for ref={ref_datetime_str}")

    candidates.sort(key=lambda x: (x[0], x[1], x[2]))
    _bucket, dt_abs_h, _cov_neg, dt_signed_h, t_post, grp_post, post_cov, t_pre, grp_pre, pre_cov, pair_cov, gap_d, orb, o_state = candidates[0]

    qualifies_24h = dt_abs_h <= 24.0
    qualifies_48h = dt_abs_h <= 48.0
    qualifies_72h = dt_abs_h <= 72.0
    if qualifies_24h:
        tier = "<=24h_primary"
    elif qualifies_48h:
        tier = "<=48h_sensitivity"
    elif qualifies_72h:
        tier = "<=72h_sensitivity"
    else:
        tier = ">72h_out_of_window_excluded"

    timing = {
        "reference_datetime_utc": ref_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "s1_relative_orbit": int(orb),
        "s1_orbit_state": str(o_state),
        "s1_post_bbox_coverage": round(float(post_cov), 4),
        "s1_pre_bbox_coverage": round(float(pre_cov), 4),
        "s1_pair_geom_coverage": round(float(pair_cov), 4),
        "s1_repeat_interval_days": round(float(gap_d), 2),
        "delta_t_signed_hours": round(float(dt_signed_h), 2),
        "delta_t_abs_hours": round(float(dt_abs_h), 2),
        "qualifies_24h": bool(qualifies_24h),
        "qualifies_48h": bool(qualifies_48h),
        "qualifies_72h": bool(qualifies_72h),
        "temporal_window_tier": tier,
    }
    return grp_pre, grp_post, timing


def select_best_s2_group(
    bbox_wgs84: list[float],
    t_inference_str: str,
    lookback_days: float = 8.0,
    tile_poly=None,
) -> tuple[list[dict], float | None]:
    """Select clearest Sentinel-2 L2A mosaic strictly in [t_inf - lookback_days, t_inf] (0 <= t_inf - t_S2 <= 8d)."""
    t_inf = _parse_utc(t_inference_str)
    if tile_poly is None:
        tile_poly = box(*bbox_wgs84)
    start = (t_inf - timedelta(days=lookback_days + 1.0)).strftime("%Y-%m-%dT00:00:00Z")
    end = t_inf.strftime("%Y-%m-%dT%H:%M:%SZ")
    items = search_stac("sentinel-2-l2a", bbox_wgs84, f"{start}/{end}", limit=50)
    if not items:
        return [], None

    buckets: dict[str, list[dict]] = {}
    for it in items:
        t_s2 = _parse_utc(it["properties"]["datetime"])
        gap_days = (t_inf - t_s2).total_seconds() / 86400.0
        if 0.0 <= gap_days <= lookback_days:
            day = it["properties"]["datetime"][:10]
            buckets.setdefault(day, []).append(it)

    if not buckets:
        return [], None

    scored = []
    for _day, grp in buckets.items():
        cov = geom_overlap_frac(grp, tile_poly)
        cloud = float(np.mean([g["properties"].get("eo:cloud_cover", 100.0) for g in grp]))
        t_s2 = _parse_utc(grp[0]["properties"]["datetime"])
        gap_days = (t_inf - t_s2).total_seconds() / 86400.0
        gap_hours = (t_inf - t_s2).total_seconds() / 3600.0
        score = cov * 100.0 - cloud * 0.8 - gap_days * 0.5
        scored.append((score, gap_hours, grp))
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[0][2], round(float(scored[0][1]), 2)


def _http_get_with_retry(url: str, params: dict, timeout: int = 30) -> requests.Response:
    for attempt in range(6):
        try:
            resp = requests.get(url, params=params, timeout=timeout, headers={"Connection": "close"})
            if resp.status_code == 429 or resp.status_code >= 500:
                time.sleep(min(25, 2 ** (attempt + 1)))
                continue
            resp.raise_for_status()
            return resp
        except Exception:
            if attempt == 5:
                raise
            time.sleep(min(20, 2 ** (attempt + 1)))
    raise RuntimeError(f"Failed GET {url}")


def fetch_live_era5_rainfall(
    lat: float,
    lon: float,
    t_inference_str: str,
    antecedent_hours: int = 72,
) -> dict:
    """Query strictly antecedent hourly ERA5 precipitation sum_{h=t-72}^{t-1} P_h + 1991-2020 climatology."""
    t_inf = _parse_utc(t_inference_str)
    t_inf_hour = t_inf.replace(minute=0, second=0, microsecond=0)
    win_start = t_inf_hour - timedelta(hours=antecedent_hours)
    start_evt = win_start.strftime("%Y-%m-%d")
    end_evt = t_inf_hour.strftime("%Y-%m-%d")

    r_evt = _http_get_with_retry(
        OPEN_METEO_ARCHIVE,
        params={
            "latitude": round(lat, 4),
            "longitude": round(lon, 4),
            "start_date": start_evt,
            "end_date": end_evt,
            "hourly": "precipitation",
            "timezone": "UTC",
        },
        timeout=30,
    )
    evt_hourly = r_evt.json()["hourly"]
    pairs = [
        (datetime.fromisoformat(ts).replace(tzinfo=timezone.utc), 0.0 if v is None else float(v))
        for ts, v in zip(evt_hourly["time"], evt_hourly["precipitation"])
    ]
    strict_rows = [(ts, v) for ts, v in pairs if win_start <= ts < t_inf_hour]
    if len(strict_rows) != antecedent_hours:
        raise RuntimeError(
            f"Expected {antecedent_hours} hourly ERA5 steps in [{win_start}, {t_inf_hour}), got {len(strict_rows)}"
        )

    vals_h = [v for _, v in strict_rows]
    p72h_mm = float(sum(vals_h))
    max_hr_mm = float(max(vals_h)) if vals_h else 0.0
    if max_hr_mm > 0.0:
        peak_idx = max(i for i, v in enumerate(vals_h) if v == max_hr_mm)
        peak_ts = strict_rows[peak_idx][0]
        hours_since_peak = max(1.0, (t_inf - peak_ts).total_seconds() / 3600.0)
    else:
        hours_since_peak = float(antecedent_hours)

    # 30-year 1991-2020 same-calendar-month baseline for 3-day (72h) accumulations
    r_clim = _http_get_with_retry(
        OPEN_METEO_ARCHIVE,
        params={
            "latitude": round(lat, 4),
            "longitude": round(lon, 4),
            "start_date": "1991-01-01",
            "end_date": "2020-12-31",
            "daily": "precipitation_sum",
            "timezone": "UTC",
        },
        timeout=45,
    )
    c_daily = r_clim.json()["daily"]
    c_dates = c_daily["time"]
    c_vals = np.array([0.0 if v is None else float(v) for v in c_daily["precipitation_sum"]], dtype=np.float32)

    target_month = t_inf.month
    roll3 = c_vals[:-2] + c_vals[1:-1] + c_vals[2:]
    month_mask = np.array([int(d[5:7]) == target_month for d in c_dates[2:]], dtype=bool)
    clim_3d = roll3[month_mask]
    clim_mean = float(np.mean(clim_3d))
    clim_std = max(1.0, float(np.std(clim_3d)))
    z_rain = float((p72h_mm - clim_mean) / clim_std)

    return {
        "source": "Open-Meteo_Historical_Weather_API_ERA5_Hourly",
        "window_start_utc": win_start.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "window_end_exclusive_utc": t_inf_hour.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "n_hours": int(len(strict_rows)),
        "p72h_mm": round(p72h_mm, 2),
        "max_hourly_mm": round(max_hr_mm, 2),
        "climatology_method": "rolling_3day_sum_of_daily_precipitation_sum_1991_2020",
        "climatology_1991_2020_mean_72h_mm": round(clim_mean, 2),
        "climatology_1991_2020_std_72h_mm": round(clim_std, 2),
        "z_rain": round(z_rain, 3),
        "hours_since_peak": round(hours_since_peak, 1),
    }


def mosaic_reproject(
    items: list[dict],
    asset_key: str,
    dst_shape: tuple[int, int],
    dst_tf,
    dst_crs: str,
    resampling=Resampling.bilinear,
    valid_positive_only: bool = False,
) -> np.ndarray:
    """Reproject one or more STAC COG items onto a metric UTM destination grid."""
    out = np.full(dst_shape, np.nan, dtype=np.float32)
    for it in items:
        if asset_key not in it["assets"]:
            continue
        href = sign_asset(it["assets"][asset_key]["href"])
        buf = np.full(dst_shape, np.nan, dtype=np.float32)
        with rasterio.open(href) as src:
            reproject(
                source=rasterio.band(src, 1),
                destination=buf,
                dst_transform=dst_tf,
                dst_crs=dst_crs,
                dst_nodata=np.nan,
                resampling=resampling,
            )
        if valid_positive_only:
            buf = np.where(np.isfinite(buf) & (buf > 0.0), buf, np.nan)
        fill_mask = np.isnan(out) & np.isfinite(buf)
        out[fill_mask] = buf[fill_mask]
    return out


def compute_utm_slope_deg(elev_m: np.ndarray, pixel_res_m: float = 10.0) -> tuple[np.ndarray, np.ndarray]:
    """Compute metric terrain slope in degrees on a 10m UTM grid and track DEM validity."""
    dem_valid = np.isfinite(elev_m)
    if not dem_valid.any():
        return np.zeros_like(elev_m, dtype=np.float32), dem_valid
    fill_val = float(np.nanmedian(elev_m))
    elev_filled = np.where(dem_valid, elev_m, fill_val).astype(np.float32)
    dz_dy, dz_dx = np.gradient(elev_filled, pixel_res_m, pixel_res_m)
    slope_deg = np.degrees(np.arctan(np.hypot(dz_dx, dz_dy))).astype(np.float32)
    return slope_deg, dem_valid


def utm_epsg_for_point(lon: float, lat: float) -> str:
    zone = int((lon + 180.0) // 6.0) + 1
    code = (32600 + zone) if lat >= 0.0 else (32700 + zone)
    return f"EPSG:{code}"


def choose_unbiased_aoi_utm_grid(
    act: str,
    size: int = 1536,
    pixel_res_m: float = 10.0,
) -> tuple[str, list[float], list[float], float, float]:
    """Select metric UTM 10m grid centered strictly on the pre-delineation CEMS areaOfInterestA polygon.

    Zero access to `observedEventA` flood polygons during window placement.
    """
    aoi_shp = CEMS_REPO_DIR / act / f"{act}_area_of_interest_a.shp"
    assert aoi_shp.exists(), f"Missing bundled CEMS areaOfInterestA shapefile: {aoi_shp}"
    sf_a = shapefile.Reader(str(aoi_shp))
    g_wgs = shape(sf_a.shapes()[0])
    clon_wgs, clat_wgs = float(g_wgs.centroid.x), float(g_wgs.centroid.y)
    utm_crs = utm_epsg_for_point(clon_wgs, clat_wgs)

    g_utm = shape(transform_geom("EPSG:4326", utm_crs, sf_a.shapes()[0].__geo_interface__))
    cx, cy = float(g_utm.centroid.x), float(g_utm.centroid.y)

    span_m = size * pixel_res_m  # 15360.0 m
    half_m = span_m / 2.0
    x0 = round((cx - half_m) / pixel_res_m) * pixel_res_m
    y0 = round((cy - half_m) / pixel_res_m) * pixel_res_m
    utm_bounds = [x0, y0, x0 + span_m, y0 + span_m]
    bbox_wgs84 = [float(x) for x in transform_bounds(utm_crs, "EPSG:4326", *utm_bounds)]
    cen_lon = 0.5 * (bbox_wgs84[0] + bbox_wgs84[2])
    cen_lat = 0.5 * (bbox_wgs84[1] + bbox_wgs84[3])
    return utm_crs, utm_bounds, bbox_wgs84, cen_lat, cen_lon


def otsu_threshold(values: np.ndarray, nbins: int = 256) -> float:
    """Deterministic NumPy Otsu threshold maximization for scalar arrays."""
    v = values[np.isfinite(values)]
    if v.size == 0:
        return 0.0
    hist, bin_edges = np.histogram(v, bins=nbins)
    bin_centers = 0.5 * (bin_edges[:-1] + bin_edges[1:])
    weight1 = np.cumsum(hist).astype(np.float64)
    weight2 = np.cumsum(hist[::-1])[::-1].astype(np.float64)
    mean1 = np.cumsum(hist * bin_centers) / np.maximum(weight1, 1e-9)
    mean2 = (np.cumsum((hist * bin_centers)[::-1]) / np.maximum(weight2[::-1], 1e-9))[::-1]
    var_between = weight1[:-1] * weight2[1:] * (mean1[:-1] - mean2[1:]) ** 2
    idx = int(np.argmax(var_between))
    return float(bin_centers[idx])


ORIGINAL_SENSOR_STACK_COMMIT = "ab9d2ed5ef55ab4bbe2aa59f6c5e635988d4c627"
ORIGINAL_SENSOR_MANIFEST_PARENT_COMMIT = "3a501bc37d07f3753b49da7316e029f251588db6"
SOURCE_VECTORS_COMMIT = "ed607cc7a6e052d161f534e5a7475b00ac87f9aa"
ORIGINAL_SENSOR_NPZ_SHA256 = {
    "EMSR439": "b92194216698f2b8d1d707e5a25cebb75562445e5c3dc883e9a1d4db87a1db39",
    "EMSR629": "f12c7f6642ccf7ee29aa8c5c51df37f670f22755d11cef7c20ebb44fb284bdf7",
    "EMSR548": "b146fc9b6719ec90d9a3b13af4d4ad217fc7216b637513e5e746e7d7d901708d",
    "EMSR348": "1bf90c62d14fb503bb9ef00b059480ded196d5b11eee823a87e858677bb31dd0",
    "EMSR468": "cf60110ba82578debc702b0f9a8d1b4385ce8e6a9b723390fc7e60e8a1ff1c79",
    "EMSR517": "7b33a8ce1a0c0a2b7958bc2561ac4f8023aefe7528797141428578ce42cfe85e",
    "EMSR464": "6f722a47c3f9f02b2ddb1cbdf707709000664ce478f2749186fb0e6bed11ccc2",
    "EMSR357": "d2241b29e0a200da71bce6dc9bef3e648fc80ebdb3bef9194fb5e7eef903ce95",
    "EMSR445": "d6cf88c1798d910af4ddb941121f55583829c4cbb37af06359109fc78305736e",
    "EMSR567": "7cf0a6e44d758cc0e69cd86fbb84ab20ad34feb144b256d23bc57008732de762",
    "EMSR286": "b197a865baf9cb73c13ac296871a40a3ff12c802d53aafee3dc1875e1394c00b",
}


def compute_source_vector_sha256(act: str) -> dict[str, str]:
    """Compute SHA-256 digests of all bundled CEMS AOI, imageFootprintA, and observedEventA vector files."""
    vec_dir = CEMS_REPO_DIR / act
    hashes: dict[str, str] = {}
    for stem in (f"{act}_area_of_interest_a", f"{act}_image_footprint_a", f"{act}_observed_event_a"):
        for p in sorted(vec_dir.glob(f"{stem}.*")):
            hashes[p.name] = file_sha256(p)
    return hashes


def compute_eo_tensor_sha256(mapping_like: dict[str, np.ndarray]) -> str:
    """Deterministic hash of the immutable EO + model output tensors inside a benchmark stack."""
    h = hashlib.sha256()
    for key in (
        "candidate_score",
        "mode_a_score",
        "sar_score",
        "otsu_score",
        "obs_full",
        "delta_vv_db",
        "tri_state",
        "valid_mask",
    ):
        arr = np.ascontiguousarray(mapping_like[key])
        h.update(key.encode("utf-8"))
        h.update(arr.tobytes())
    return h.hexdigest()


def rasterize_cems_reference_masks(
    act: str, utm_crs: str, dst_tf, size: int
) -> tuple[np.ndarray, np.ndarray, dict[str, int | str]]:
    """Rasterize CEMS areaOfInterestA ∩ imageFootprintA ∩ (~NotAnalysed) validity and 5-Flood masks."""
    aoi_shp = CEMS_REPO_DIR / act / f"{act}_area_of_interest_a.shp"
    fp_shp = CEMS_REPO_DIR / act / f"{act}_image_footprint_a.shp"
    obs_shp = CEMS_REPO_DIR / act / f"{act}_observed_event_a.shp"
    assert aoi_shp.exists(), f"Missing bundled CEMS areaOfInterestA shapefile: {aoi_shp}"
    assert fp_shp.exists(), f"Missing bundled CEMS imageFootprintA shapefile: {fp_shp}"
    assert obs_shp.exists(), f"Missing bundled CEMS observedEventA shapefile: {obs_shp}"

    aoi_geoms = [
        transform_geom("EPSG:4326", utm_crs, s.__geo_interface__)
        for s in shapefile.Reader(str(aoi_shp)).shapes()
    ]
    aoi_mask = rasterize(
        [(g, 1) for g in aoi_geoms], out_shape=(size, size), transform=dst_tf, fill=0, dtype=np.uint8
    )

    fp_sf = shapefile.Reader(str(fp_shp))
    fp_fields = [f[0] for f in fp_sf.fields[1:]]
    inc_geoms, exc_geoms = [], []
    for sr in fp_sf.shapeRecords():
        obj_type = str(sr.record["obj_type"]).strip() if "obj_type" in fp_fields else "Image Footprint"
        low = obj_type.lower()
        g_utm = transform_geom("EPSG:4326", utm_crs, sr.shape.__geo_interface__)
        if ("not analysed" in low) or ("no data" in low) or ("cloud" in low):
            exc_geoms.append(g_utm)
        else:
            inc_geoms.append(g_utm)

    img_mask = (
        rasterize([(g, 1) for g in inc_geoms], out_shape=(size, size), transform=dst_tf, fill=0, dtype=np.uint8)
        if inc_geoms
        else np.ones((size, size), dtype=np.uint8)
    )
    not_analysed_mask = (
        rasterize([(g, 1) for g in exc_geoms], out_shape=(size, size), transform=dst_tf, fill=0, dtype=np.uint8)
        if exc_geoms
        else np.zeros((size, size), dtype=np.uint8)
    )
    ref_valid_mask = (aoi_mask & img_mask & (not_analysed_mask == 0)).astype(np.uint8)

    obs_sf = shapefile.Reader(str(obs_shp))
    field_names = [f[0] for f in obs_sf.fields[1:]]
    has_event_type = "event_type" in field_names
    flood_geoms = []
    excluded_non_flood = 0
    for sr in obs_sf.shapeRecords():
        if has_event_type and str(sr.record["event_type"]).strip() != "5-Flood":
            excluded_non_flood += 1
            continue
        flood_geoms.append(transform_geom("EPSG:4326", utm_crs, sr.shape.__geo_interface__))

    raw_ref_mask = rasterize(
        [(g, 1) for g in flood_geoms], out_shape=(size, size), transform=dst_tf, fill=0, dtype=np.uint8
    )
    outside_aoi = int(np.sum(raw_ref_mask[aoi_mask == 0] == 1))
    assert outside_aoi == 0, f"{act}: {outside_aoi} flood reference pixels fall outside areaOfInterestA"
    clipped_not_analysed = int(np.sum((raw_ref_mask == 1) & (ref_valid_mask == 0)))
    ref_mask = (raw_ref_mask & ref_valid_mask).astype(np.uint8)

    info: dict[str, int | str] = {
        "included_flood_polygons": len(flood_geoms),
        "excluded_non_flood_polygons": excluded_non_flood,
        "aoi_only_pixels": int(np.sum(aoi_mask == 1)),
        "not_analysed_in_aoi_pixels": int(np.sum((aoi_mask == 1) & ((img_mask == 0) | (not_analysed_mask == 1)))),
        "not_analysed_polygon_count": len(exc_geoms),
        "clipped_ref_in_not_analysed": clipped_not_analysed,
        "ref_valid_pixels": int(np.sum(ref_valid_mask == 1)),
        "ref_flood_pixels": int(np.sum(ref_mask == 1)),
        "ref_mask_sha256": hashlib.sha256(np.ascontiguousarray(ref_mask).tobytes()).hexdigest(),
        "ref_valid_mask_sha256": hashlib.sha256(np.ascontiguousarray(ref_valid_mask).tobytes()).hexdigest(),
    }
    return ref_mask, ref_valid_mask, info


def refresh_cached_reference_masks(
    ev: dict,
    cfg_sha256: str,
    git_commit: str,
) -> dict:
    """Re-rasterize flood-only ref_mask and CEMS AOI ∩ imageFootprintA ref_valid_mask without STAC re-download."""
    act = ev["activation"]
    out_path = OUT_BENCHMARK_DIR / f"{act}.npz"
    assert out_path.exists(), f"Missing cached raster stack: {out_path}"

    raw = np.load(out_path)
    payload = {k: raw[k] for k in raw.files}
    raw.close()

    eo_sha_before = compute_eo_tensor_sha256(payload)
    vector_hashes = compute_source_vector_sha256(act)

    utm_crs = str(payload["utm_crs"].item()) if hasattr(payload["utm_crs"], "item") else str(payload["utm_crs"])
    utm_bounds = tuple(float(x) for x in payload["utm_bounds_m"])
    size = int(payload["candidate_score"].shape[0])
    dst_tf = from_bounds(*utm_bounds, size, size)

    ref_mask, ref_valid_mask, ref_info = rasterize_cems_reference_masks(act, utm_crs, dst_tf, size)
    payload["ref_mask"] = ref_mask.astype(np.uint8)
    payload["ref_valid_mask"] = ref_valid_mask.astype(np.uint8)

    meta = json.loads(str(payload["meta_json"].item()))
    meta["operative_config_sha256"] = cfg_sha256
    meta["image_footprint_shapefile"] = f"data/cems_reference_vectors/{act}/{act}_image_footprint_a.shp"
    meta["excluded_non_flood_polygons"] = ref_info["excluded_non_flood_polygons"]
    meta["included_flood_polygons"] = ref_info["included_flood_polygons"]
    meta["aoi_only_pixels"] = ref_info["aoi_only_pixels"]
    meta["not_analysed_in_aoi_pixels"] = ref_info["not_analysed_in_aoi_pixels"]
    meta["not_analysed_polygon_count"] = ref_info["not_analysed_polygon_count"]
    meta["clipped_ref_in_not_analysed"] = ref_info["clipped_ref_in_not_analysed"]
    meta["ref_valid_pixels"] = ref_info["ref_valid_pixels"]
    meta["reference_invalid_excluded_pixels"] = int(size * size - int(ref_info["ref_valid_pixels"]))
    meta["ref_valid_fraction"] = round(int(ref_info["ref_valid_pixels"]) / float(size * size), 4)
    meta["ref_flood_pixels"] = ref_info["ref_flood_pixels"]
    meta["flood_pred_pixels_pre_morph"] = int(np.sum((payload["candidate_score"] >= 0.20) & (payload["obs_full"] >= 0.50)))
    meta["flood_pred_pixels_pre_morph_in_aoi"] = int(np.sum((payload["candidate_score"] >= 0.20) & (payload["obs_full"] >= 0.50) & (ref_valid_mask == 1)))
    meta["flood_pred_pixels_in_aoi"] = int(np.sum((payload["tri_state"] == 1) & (ref_valid_mask == 1)))
    meta["provenance"] = {
        "original_sensor_stack_commit": ORIGINAL_SENSOR_STACK_COMMIT,
        "original_sensor_manifest_parent_commit": ORIGINAL_SENSOR_MANIFEST_PARENT_COMMIT,
        "original_sensor_npz_sha256": ORIGINAL_SENSOR_NPZ_SHA256.get(act),
        "source_vectors_commit": SOURCE_VECTORS_COMMIT,
        "source_vector_sha256": vector_hashes,
        "eo_tensor_sha256_before": eo_sha_before,
        "eo_tensor_sha256": eo_sha_before,
        "reference_mask_refresh_commit": git_commit,
        "reference_mask_sha256": ref_info["ref_mask_sha256"],
        "reference_valid_mask_sha256": ref_info["ref_valid_mask_sha256"],
        "operative_config_sha256": cfg_sha256,
    }
    payload["meta_json"] = np.array(json.dumps(meta))

    np.savez_compressed(out_path, **payload)
    verify = np.load(out_path)
    eo_sha_after = compute_eo_tensor_sha256({k: verify[k] for k in verify.files})
    verify.close()
    assert eo_sha_before == eo_sha_after, (
        f"{act}: EO tensor hash changed during reference-mask refresh! "
        f"before={eo_sha_before} after={eo_sha_after}"
    )
    meta["provenance"]["eo_tensor_sha256_after"] = eo_sha_after
    meta["provenance"]["eo_tensors_verified_identical"] = True
    payload["meta_json"] = np.array(json.dumps(meta))
    np.savez_compressed(out_path, **payload)

    meta["npz_sha256"] = file_sha256(out_path)
    meta["resumed_from_cache"] = True
    print(
        f"[REF-MASK] {act:<8} ({utm_crs}) | AOI={ref_info['aoi_only_pixels']:,} -> Valid={meta['ref_valid_pixels']:,} "
        f"(not_analysed={ref_info['not_analysed_in_aoi_pixels']:,}) | eo_sha_equal=True",
        flush=True,
    )
    return meta


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def extract_event(
    ev: dict,
    cfg_global: FloodEvidenceConfig,
    raw_cfg: dict,
    cfg_sha256: str,
    force: bool = False,
) -> dict:
    act = ev["activation"]
    obs_shp = CEMS_REPO_DIR / act / f"{act}_observed_event_a.shp"
    assert obs_shp.exists(), f"Missing bundled CEMS observedEventA shapefile: {obs_shp}"
    out_path = OUT_BENCHMARK_DIR / f"{act}.npz"

    grid_cfg = raw_cfg["grid_contract"]
    obs_cfg = raw_cfg["observability"]
    temp_cfg = raw_cfg["temporal_matching"]
    size = int(grid_cfg["grid_shape"][0])
    pixel_res_m = float(grid_cfg["pixel_resolution_m"])
    det_th = float(cfg_global.default_detection_threshold)
    obs_th = float(obs_cfg["resolvable_threshold_O"])

    if out_path.exists() and not force:
        d = np.load(out_path)
        if (
            "meta_json" in d
            and "schema_version" in d
            and str(d["schema_version"].item()) == "real_eo_5ch_utm10m_v3.1"
        ):
            meta = json.loads(str(d["meta_json"].item()))
            if meta.get("operative_config_sha256") == cfg_sha256:
                meta["resumed_from_cache"] = True
                meta["npz_sha256"] = file_sha256(out_path)
                print(
                    f"[CACHED] {act:<8} ({meta['utm_crs']}, {size}x{size}@10m) | dt={meta['delta_t_signed_hours']:+.1f}h "
                    f"[{meta['temporal_window_tier']}] | s2_clr={meta['s2_clear_fraction']:.3f} | "
                    f"rain72h={meta['rainfall']['p72h_mm']:>6.1f}mm | flood_px={meta['flood_pred_pixels']}",
                    flush=True,
                )
                return meta

    # 1. Unbiased pre-delineation AOI centroid window selection & exact transformed UTM tile polygon
    utm_crs, utm_bounds, bbox_wgs84, cen_lat, cen_lon = choose_unbiased_aoi_utm_grid(
        act, size=size, pixel_res_m=pixel_res_m
    )
    utm_poly_wgs84 = shape(transform_geom(utm_crs, "EPSG:4326", mapping(box(*utm_bounds))))
    dst_tf = from_bounds(*utm_bounds, size, size)
    search_bbox = [bbox_wgs84[0] - 0.02, bbox_wgs84[1] - 0.02, bbox_wgs84[2] + 0.02, bbox_wgs84[3] + 0.02]

    # 2. Channel A: Sentinel-1 RTC VV+VH (anchored to CEMS reference_datetime, strict same relative-orbit + pass)
    pre_grp, post_grp, s1_timing = select_best_rtc_pair(
        bbox_wgs84, ev["reference_datetime"], temp_cfg, tile_poly=utm_poly_wgs84
    )
    s1_event_dt = post_grp[0]["properties"]["datetime"]
    s1_before_dt = pre_grp[0]["properties"]["datetime"]

    vv_before = mosaic_reproject(pre_grp, "vv", (size, size), dst_tf, utm_crs, valid_positive_only=True)
    vv_after = mosaic_reproject(post_grp, "vv", (size, size), dst_tf, utm_crs, valid_positive_only=True)
    vh_before = mosaic_reproject(pre_grp, "vh", (size, size), dst_tf, utm_crs, valid_positive_only=True)
    vh_after = mosaic_reproject(post_grp, "vh", (size, size), dst_tf, utm_crs, valid_positive_only=True)

    # 3. Channel E: Copernicus GLO-30 DEM
    dem_items = search_stac("cop-dem-glo-30", search_bbox, limit=12)
    elev_m_raw = mosaic_reproject(dem_items, "data", (size, size), dst_tf, utm_crs, resampling=Resampling.bilinear)
    slope_deg, dem_valid = compute_utm_slope_deg(elev_m_raw, pixel_res_m=pixel_res_m)
    elev_m = np.where(dem_valid, elev_m_raw, float(np.nanmedian(elev_m_raw)) if dem_valid.any() else np.nan).astype(np.float32)

    # 4. Channel C: JRC Global Surface Water occurrence
    jrc_items = search_stac("jrc-gsw", search_bbox, limit=8)
    jrc_raw = mosaic_reproject(jrc_items, "occurrence", (size, size), dst_tf, utm_crs, resampling=Resampling.nearest)
    jrc_valid = np.isfinite(jrc_raw) & (jrc_raw >= 0.0) & (jrc_raw <= 100.0)
    jrc_occ = np.where(jrc_valid, jrc_raw / 100.0, 0.0).astype(np.float32)

    # 5. Zero-leakage Autonomous Biophysical Regime Router v0.2
    regime_res = classify_biophysical_regime(
        jrc_occ, elev_m, slope_deg, centroid_lat=cen_lat, centroid_lon=cen_lon
    )
    cfg_regime = regime_res.recommended_config
    cfg_regime.sar_input_units = cfg_global.sar_input_units
    cfg_regime.pixel_resolution_m = pixel_res_m

    # SAR evidence under global & regime configs
    vh_b_in = vh_before if np.isfinite(vh_before).any() else None
    vh_e_in = vh_after if np.isfinite(vh_after).any() else None
    sar_g, sar_v_g = compute_sar_water_evidence(vv_before, vv_after, vh_b_in, vh_e_in, config=cfg_global)
    sar_r, sar_v_r = compute_sar_water_evidence(vv_before, vv_after, vh_b_in, vh_e_in, config=cfg_regime)

    # 6. Channel B: Sentinel-2 MSI L2A (causal 0 <= t_inf - t_S2 <= 8d; SCL strictly {4,5,6})
    s2_grp, s1_s2_gap_h = select_best_s2_group(
        bbox_wgs84, s1_event_dt, lookback_days=float(temp_cfg.get("s2_causal_lookback_days_max", 8.0)), tile_poly=utm_poly_wgs84
    )
    opt_g = opt_r = None
    opt_valid = np.zeros((size, size), dtype=bool)
    s2_clear_fraction = 0.0
    if s2_grp:
        try:
            b03 = mosaic_reproject(s2_grp, "B03", (size, size), dst_tf, utm_crs, resampling=Resampling.bilinear) / 10000.0
            b08 = mosaic_reproject(s2_grp, "B08", (size, size), dst_tf, utm_crs, resampling=Resampling.bilinear) / 10000.0
            b11 = mosaic_reproject(s2_grp, "B11", (size, size), dst_tf, utm_crs, resampling=Resampling.bilinear) / 10000.0
            scl_raw = mosaic_reproject(s2_grp, "SCL", (size, size), dst_tf, utm_crs, resampling=Resampling.nearest)
            scl = np.where(np.isfinite(scl_raw), scl_raw, 0).astype(np.int32)
            opt_g, opt_v_tmp = compute_optical_water_evidence(b03, b08, b11, scl_mask=scl, config=cfg_global)
            opt_r, _ = compute_optical_water_evidence(b03, b08, b11, scl_mask=scl, config=cfg_regime)
            s2_clear_fraction = float(np.mean(opt_v_tmp))
            if opt_v_tmp.any():
                opt_valid = opt_v_tmp
            else:
                opt_g = opt_r = None
        except Exception as exc:
            print(f"  [WARN] {act} S2 optical fallback to SAR ({exc})", flush=True)
            opt_g = opt_r = None

    # 7. Channel D: Live ERA5 hourly strictly antecedent precipitation + 1991-2020 climatology
    rain_info = fetch_live_era5_rainfall(
        cen_lat, cen_lon, s1_event_dt, antecedent_hours=int(temp_cfg.get("era5_antecedent_hours", 72))
    )
    rain_sc_g = compute_rainfall_context(
        rain_info["p72h_mm"], rain_info["z_rain"], rain_info["hours_since_peak"], config=cfg_global
    )
    rain_sc_r = compute_rainfall_context(
        rain_info["p72h_mm"], rain_info["z_rain"], rain_info["hours_since_peak"], config=cfg_regime
    )

    # 8. Novelty & Terrain & Coastal Intertidal gating
    m_nov_g = np.where(jrc_valid, np.clip(1.0 - (jrc_occ / cfg_global.permanent_water_max_freq), 0.0, 1.0), 1.0).astype(np.float32)
    m_nov_r = np.where(jrc_valid, np.clip(1.0 - (jrc_occ / cfg_regime.permanent_water_max_freq), 0.0, 1.0), 1.0).astype(np.float32)
    if regime_res.regime == "COASTAL_ESTUARINE_TIDAL":
        m_int, _ = compute_intertidal_suppression_mask(
            jrc_occ, elev_m, slope_deg, min_multiplier_floor=float(obs_cfg["intertidal_floor"])
        )
        m_nov_r = (m_nov_r * m_int).astype(np.float32)

    terr_g, terr_vg = compute_terrain_plausibility(slope_deg, elev_m, config=cfg_global)
    terr_r, terr_vr = compute_terrain_plausibility(slope_deg, elev_m, config=cfg_regime)
    terr_vg = terr_vg & dem_valid
    terr_vr = terr_vr & dem_valid

    # 9. Evidence Fusion (Global vs Routed Blended = candidate_score; Additive Mode A = mode_a_score)
    det_global = fuse_flood_evidence(
        sar_evidence=sar_g, sar_valid=sar_v_g,
        optical_evidence=opt_g, optical_valid=opt_valid if opt_g is not None else None,
        novelty_evidence=m_nov_g, novelty_valid=jrc_valid,
        terrain_plausibility=terr_g, terrain_valid=terr_vg,
        rainfall_score=rain_sc_g, config=cfg_global,
    )
    det_regime = fuse_flood_evidence(
        sar_evidence=sar_r, sar_valid=sar_v_r,
        optical_evidence=opt_r, optical_valid=opt_valid if opt_r is not None else None,
        novelty_evidence=m_nov_r, novelty_valid=jrc_valid,
        terrain_plausibility=terr_r, terrain_valid=terr_vr,
        rainfall_score=rain_sc_r, config=cfg_regime,
    )
    C = regime_res.confidence if regime_res.regime != "MIXED_UNCERTAIN" else 0.0
    candidate_score = ((1.0 - C) * det_global.flood_score + C * det_regime.flood_score).astype(np.float32)

    cfg_mode_a = FloodEvidenceConfig(
        **{
            **cfg_global.__dict__,
            "fusion_strategy": "linear_blend",
        }
    )
    mode_a = fuse_flood_evidence(
        sar_evidence=sar_g, sar_valid=sar_v_g,
        optical_evidence=opt_g, optical_valid=opt_valid if opt_g is not None else None,
        novelty_evidence=m_nov_g, novelty_valid=jrc_valid,
        terrain_plausibility=terr_g, terrain_valid=terr_vg,
        rainfall_score=rain_sc_g, config=cfg_mode_a,
    )

    # Single-channel S1 VV Otsu baseline
    vv_ok = np.isfinite(vv_after) & (vv_after > 0) & dem_valid
    vv_db = np.where(vv_ok, 10.0 * np.log10(np.clip(vv_after, 1e-7, 10.0)), 0.0)
    otsu_db = otsu_threshold(vv_db[vv_ok]) if vv_ok.any() else -14.0
    otsu_score = np.where(vv_ok, np.clip((otsu_db - vv_db) / 8.0 + 0.5, 0.0, 1.0), 0.0).astype(np.float32)
    otsu_mask = (vv_ok & (vv_db <= otsu_db)).astype(np.uint8)

    # 10. Rasterize authoritative CEMS areaOfInterestA validity & flood-only observedEventA polygons
    ref_mask, ref_valid_mask, ref_info = rasterize_cems_reference_masks(act, utm_crs, dst_tf, size)

    # 11. Continuous Observability & Tri-State Contract (single shared source of truth)
    eo_valid = (sar_v_g | opt_valid) & dem_valid
    obs_full, comp_arrays = compute_observability_component_arrays(
        valid_mask=eo_valid,
        slope_deg=slope_deg,
        elevation_m=elev_m,
        jrc_occurrence=jrc_occ,
        pixel_resolution_m=pixel_res_m,
        slope_max_deg=float(obs_cfg["slope_max_deg"]),
        relief_max_m=float(obs_cfg["relief_max_m"]),
    )
    cand_q = np.round(candidate_score, 4).astype(np.float32)
    obs_q = np.round(obs_full, 4).astype(np.float32)
    _ = compute_tristate_flood_decision(
        flood_score=cand_q,
        valid_mask=eo_valid,
        slope_deg=slope_deg,
        elevation_m=elev_m,
        jrc_occurrence=jrc_occ,
        detection_threshold=det_th,
        observability_threshold=obs_th,
        pixel_resolution_m=pixel_res_m,
        cems_reference_mask=ref_mask,
    )

    from scipy import ndimage as _ndi
    res_q = (obs_q >= obs_th) & eo_valid
    flood_q = res_q & (cand_q >= det_th)
    if flood_q.any():
        flood_q = _ndi.binary_opening(flood_q, structure=np.ones((2, 2), dtype=bool)) & res_q
    dry_q = res_q & (~flood_q)

    tri_code = np.full((size, size), 2, dtype=np.uint8)
    tri_code[dry_q] = 0
    tri_code[flood_q] = 1
    assert np.all((tri_code == 2) == (~res_q))

    valid_vv = np.isfinite(vv_before) & np.isfinite(vv_after) & (vv_before > 0) & (vv_after > 0)
    delta_vv_db = np.where(
        valid_vv,
        10.0 * np.log10(np.clip(vv_after, 1e-7, 10.0) / np.clip(vv_before, 1e-7, 10.0)),
        np.nan,
    ).astype(np.float32)

    meta = {
        "activation": act,
        "country": ev["country"],
        "cohort_role": "development" if act in ("EMSR439", "EMSR629", "EMSR548") else "held_out_validation",
        "window_selection": "unbiased_pre_delineation_CEMS_areaOfInterestA_polygon_centroid",
        "operative_config_path": str(DEFAULT_OPERATIVE_CONFIG_PATH.relative_to(ROOT)),
        "operative_config_sha256": cfg_sha256,
        "utm_crs": utm_crs,
        "utm_bounds_m": [round(float(x), 2) for x in utm_bounds],
        "pixel_resolution_m": pixel_res_m,
        "grid_shape": [size, size],
        "bbox_wgs84": [round(float(x), 5) for x in bbox_wgs84],
        "classified_regime": regime_res.regime,
        "router_confidence": round(float(C), 4),
        "reference_datetime": s1_timing["reference_datetime_utc"],
        "reference_sensor": ev.get("reference_sensor", ""),
        "s1_rtc_before_items": [g["id"] for g in pre_grp],
        "s1_rtc_before_datetime": s1_before_dt,
        "s1_rtc_event_items": [g["id"] for g in post_grp],
        "s1_rtc_event_datetime": s1_event_dt,
        **s1_timing,
        "s2_l2a_items": [g["id"] for g in s2_grp],
        "s2_l2a_datetime": s2_grp[0]["properties"]["datetime"] if s2_grp else None,
        "s1_s2_gap_hours": s1_s2_gap_h,
        "s2_clear_fraction": round(s2_clear_fraction, 4),
        "s2_fallback_sar_only": bool(opt_g is None),
        "dem_items": [d["id"] for d in dem_items],
        "jrc_items": [j["id"] for j in jrc_items],
        "rainfall": rain_info,
        "rainfall_score_global": round(float(rain_sc_g), 4),
        "aoi_shapefile": f"data/cems_reference_vectors/{act}/{act}_area_of_interest_a.shp",
        "image_footprint_shapefile": f"data/cems_reference_vectors/{act}/{act}_image_footprint_a.shp",
        "obs_shapefile": f"data/cems_reference_vectors/{act}/{act}_observed_event_a.shp",
        "valid_sar_fraction": round(float(np.mean(sar_v_g)), 4),
        "dem_valid_fraction": round(float(np.mean(dem_valid)), 4),
        "jrc_valid_fraction": round(float(np.mean(jrc_valid)), 4),
        "overall_valid_fraction": round(float(np.mean(eo_valid)), 4),
        "mean_obs": round(float(np.mean(obs_q)), 4),
        "resolvable_fraction": round(float(np.mean(res_q)), 4),
        "included_flood_polygons": ref_info["included_flood_polygons"],
        "excluded_non_flood_polygons": ref_info["excluded_non_flood_polygons"],
        "aoi_only_pixels": ref_info["aoi_only_pixels"],
        "not_analysed_in_aoi_pixels": ref_info["not_analysed_in_aoi_pixels"],
        "not_analysed_polygon_count": ref_info["not_analysed_polygon_count"],
        "clipped_ref_in_not_analysed": ref_info["clipped_ref_in_not_analysed"],
        "ref_valid_pixels": ref_info["ref_valid_pixels"],
        "ref_valid_fraction": round(int(ref_info["ref_valid_pixels"]) / float(size * size), 4),
        "ref_flood_pixels": ref_info["ref_flood_pixels"],
        "flood_pred_pixels_pre_morph": int(np.sum((cand_q >= det_th) & (obs_q >= obs_th))),
        "flood_pred_pixels_pre_morph_in_aoi": int(np.sum((cand_q >= det_th) & (obs_q >= obs_th) & (ref_valid_mask == 1))),
        "flood_pred_pixels_in_aoi": int(np.sum((tri_code == 1) & (ref_valid_mask == 1))),
        "flood_pred_pixels": int(np.sum(tri_code == 1)),
        "no_flood_pred_pixels": int(np.sum(tri_code == 0)),
        "unresolved_pixels": int(np.sum(tri_code == 2)),
        "otsu_threshold_db": round(float(otsu_db), 3),
        "npz_path": str(out_path.relative_to(ROOT)),
        "resumed_from_cache": False,
    }

    OUT_BENCHMARK_DIR.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        out_path,
        schema_version=np.array("real_eo_5ch_utm10m_v3.1"),
        ref_mask=ref_mask.astype(np.uint8),
        ref_valid_mask=ref_valid_mask.astype(np.uint8),
        candidate_score=cand_q,
        mode_a_score=np.round(mode_a.flood_score, 4).astype(np.float32),
        sar_score=np.round(sar_g, 4).astype(np.float32),
        otsu_score=np.round(otsu_score, 4).astype(np.float32),
        otsu_mask=otsu_mask,
        obs_full=obs_q,
        obs_scale=np.round(comp_arrays["obs_scale"], 4).astype(np.float32),
        obs_water=np.round(comp_arrays["obs_water"], 4).astype(np.float32),
        obs_geom=np.round(comp_arrays["obs_geom"], 4).astype(np.float32),
        obs_slope=np.round(comp_arrays["obs_slope"], 4).astype(np.float32),
        obs_validity=comp_arrays["obs_validity"].astype(np.uint8),
        delta_vv_db=np.round(delta_vv_db, 3).astype(np.float32),
        tri_state=tri_code.astype(np.uint8),
        valid_mask=eo_valid.astype(np.uint8),
        dem_valid_mask=dem_valid.astype(np.uint8),
        jrc_valid_mask=jrc_valid.astype(np.uint8),
        opt_valid_mask=opt_valid.astype(np.uint8),
        sar_valid_mask=sar_v_g.astype(np.uint8),
        bbox_wgs84=np.array(bbox_wgs84, dtype=np.float64),
        utm_crs=np.array(utm_crs),
        utm_bounds_m=np.array(utm_bounds, dtype=np.float64),
        pixel_resolution_m=np.array(pixel_res_m, dtype=np.float32),
        meta_json=np.array(json.dumps(meta)),
    )
    meta["npz_sha256"] = file_sha256(out_path)
    size_mb = out_path.stat().st_size / 1e6
    print(
        f"[OK] {act:<8} ({utm_crs}, {size}x{size}@10m, {size_mb:.1f}MB) | dt={meta['delta_t_signed_hours']:+.1f}h "
        f"orb={meta['s1_relative_orbit']} {meta['s1_orbit_state']} [{meta['temporal_window_tier']}] | "
        f"s2_clr={s2_clear_fraction:.3f} | rain72h={rain_info['p72h_mm']:>5.1f}mm (Z={rain_info['z_rain']:+.2f}) | "
        f"ref_px={meta['ref_flood_pixels']:<7} | flood_px={meta['flood_pred_pixels']}",
        flush=True,
    )
    return meta


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract full 5-channel real EO UTM 10m stacks for Earth One Flood.")
    parser.add_argument("--force", action="store_true", help="Re-download and re-extract even if v3.1 cache exists.")
    parser.add_argument("--refresh-ref-masks", action="store_true", help="Re-rasterize flood-only ref_mask and CEMS areaOfInterestA ref_valid_mask locally without STAC re-download.")
    parser.add_argument("--only", nargs="+", default=None, help="Optional subset of activation IDs to run.")
    args = parser.parse_args()

    cfg_global, raw_cfg, cfg_sha256 = load_operative_flood_config()
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    all_events = manifest["development_cohort"] + manifest["unseen_spatial_holdout_cohort"]
    if args.only:
        wanted = set(args.only)
        all_events = [ev for ev in all_events if ev["activation"] in wanted]

    try:
        git_commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    except Exception:
        git_commit = "unknown"

    if args.refresh_ref_masks:
        extracted_meta = [
            refresh_cached_reference_masks(ev, cfg_sha256=cfg_sha256, git_commit=git_commit)
            for ev in all_events
        ]
    else:
        extracted_meta = [
            extract_event(ev, cfg_global=cfg_global, raw_cfg=raw_cfg, cfg_sha256=cfg_sha256, force=args.force)
            for ev in all_events
        ]

    if args.only is None:
        fig3_payload = {}
        for act in ("EMSR629", "EMSR468", "EMSR567"):
            d = np.load(OUT_BENCHMARK_DIR / f"{act}.npz")
            fig3_payload[f"{act}_delta_vv_db"] = d["delta_vv_db"]
            fig3_payload[f"{act}_obs"] = d["obs_full"]
            fig3_payload[f"{act}_fused"] = d["candidate_score"]
            fig3_payload[f"{act}_tristate"] = d["tri_state"]
            fig3_payload[f"{act}_ref"] = d["ref_mask"]
            fig3_payload[f"{act}_ref_valid"] = d["ref_valid_mask"]
            fig3_payload[f"{act}_bbox"] = d["bbox_wgs84"]
            fig3_payload[f"{act}_utm_crs"] = d["utm_crs"]
            fig3_payload[f"{act}_utm_bounds_m"] = d["utm_bounds_m"]

        np.savez_compressed(FIG3_NPZ_PATH, **fig3_payload)
        fig3_sha = file_sha256(FIG3_NPZ_PATH)

        payload_manifest = {
            "schema": "earth_one_real_eo_5ch_utm10m_v3.2",
            "extraction_script": "scripts/extract_real_eo_validation_stacks.py",
            "git_commit_at_execution": git_commit,
            "provenance_stages": {
                "1_sensor_stack_extraction": {
                    "commit": ORIGINAL_SENSOR_STACK_COMMIT,
                    "manifest_parent_commit": ORIGINAL_SENSOR_MANIFEST_PARENT_COMMIT,
                    "resumed_from_cache": False,
                    "description": "Original full 1536x1536 UTM 10m STAC (S1/S2/DEM/JRC) and Open-Meteo ERA5 extraction + model inference",
                    "original_npz_sha256_by_activation": ORIGINAL_SENSOR_NPZ_SHA256,
                },
                "2_cems_source_vectors": {
                    "commit": SOURCE_VECTORS_COMMIT,
                    "description": "Bundled CEMS areaOfInterestA, imageFootprintA / sensor_metadata_a, and observedEventA shapefiles",
                    "vector_file_sha256_by_activation": {
                        e["activation"]: (e.get("provenance") or {}).get("source_vector_sha256")
                        for e in extracted_meta
                    },
                },
                "3_reference_mask_refresh": {
                    "commit_at_refresh": git_commit,
                    "ref_refresh_mode": bool(args.refresh_ref_masks),
                    "validity_formula": "M_ref_valid = areaOfInterestA ∩ imageFootprintA ∩ (~NotAnalysed); observedEventA filtered to event_type == '5-Flood'",
                    "eo_tensors_verified_identical": all(
                        (e.get("provenance") or {}).get("eo_tensors_verified_identical", False)
                        for e in extracted_meta
                    ),
                    "reference_mask_hashes_by_activation": {
                        e["activation"]: {
                            "ref_mask_sha256": (e.get("provenance") or {}).get("reference_mask_sha256"),
                            "ref_valid_mask_sha256": (e.get("provenance") or {}).get("reference_valid_mask_sha256"),
                            "eo_tensor_sha256_before": (e.get("provenance") or {}).get("eo_tensor_sha256_before"),
                            "eo_tensor_sha256_after": (e.get("provenance") or {}).get("eo_tensor_sha256_after"),
                        }
                        for e in extracted_meta
                    },
                },
                "4_operative_evaluation_contract": {
                    "operative_config_path": str(DEFAULT_OPERATIVE_CONFIG_PATH.relative_to(ROOT)),
                    "operative_config_sha256": cfg_sha256,
                    "protocol_version": raw_cfg["version"],
                },
            },
            "operative_config_path": str(DEFAULT_OPERATIVE_CONFIG_PATH.relative_to(ROOT)),
            "operative_config_sha256": cfg_sha256,
            "legacy_frozen_v1_0_archive_preserved": "results/flood_v1.0/flood_engine_frozen_v1.0_manifest.json",
            "legacy_cohort_512_archive_preserved": "results/flood_v1.0/frozen_cohort_manifest.json",
            "window_selection_policy": "Pre-delineation CEMS areaOfInterestA geometric polygon centroid (zero flood-label inspection)",
            "reference_validity_policy": "M_ref_valid = areaOfInterestA ∩ imageFootprintA ∩ (~NotAnalysed); flood-only observedEventA (5-Flood)",
            "temporal_matching_policy": raw_cfg["temporal_matching"],
            "grid_contract": raw_cfg["grid_contract"],
            "stac_endpoint": STAC_SEARCH_URL,
            "meteorology_endpoint": OPEN_METEO_ARCHIVE,
            "collections": ["sentinel-1-rtc", "sentinel-2-l2a", "cop-dem-glo-30", "jrc-gsw"],
            "fig3_bundle_sha256": fig3_sha,
            "events": extracted_meta,
        }
        OUT_MANIFEST_PATH.write_text(json.dumps(payload_manifest, indent=2), encoding="utf-8")
        VAL_MANIFEST_PATH.write_text(json.dumps(payload_manifest, indent=2), encoding="utf-8")
        print(f"\n[Saved] {FIG3_NPZ_PATH}")
        print(f"[Saved] {OUT_MANIFEST_PATH}")
        print(f"[Saved] {VAL_MANIFEST_PATH}")


if __name__ == "__main__":
    main()
