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
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import quote, urlparse

import numpy as np
import rasterio
from rasterio.features import rasterize
from rasterio.transform import from_bounds
from rasterio.warp import Resampling, reproject, transform as rio_transform, transform_bounds, transform_geom
import requests
import shapefile
from shapely.geometry import shape

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from earth_one.coastal_context import compute_intertidal_suppression_mask
from earth_one.flood import (
    FloodEvidenceConfig,
    compute_optical_water_evidence,
    compute_rainfall_context,
    compute_sar_water_evidence,
    compute_terrain_plausibility,
    fuse_flood_evidence,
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


def select_best_rtc_pair(
    bbox_wgs84: list[float],
    dt_before_str: str,
    dt_event_str: str,
) -> tuple[list[dict], list[dict]]:
    """Select pre-event and post-event Sentinel-1 RTC slices from matching orbits when available."""
    db = datetime.fromisoformat(dt_before_str[:10])
    de = datetime.fromisoformat(dt_event_str[:10])

    pre_start = (db - timedelta(days=20)).strftime("%Y-%m-%dT00:00:00Z")
    pre_end = (db + timedelta(days=4)).strftime("%Y-%m-%dT23:59:59Z")
    post_start = (de - timedelta(days=3)).strftime("%Y-%m-%dT00:00:00Z")
    post_end = (de + timedelta(days=16)).strftime("%Y-%m-%dT23:59:59Z")

    pre_items = search_stac("sentinel-1-rtc", bbox_wgs84, f"{pre_start}/{pre_end}", limit=30)
    post_items = search_stac("sentinel-1-rtc", bbox_wgs84, f"{post_start}/{post_end}", limit=30)
    if not pre_items or not post_items:
        raise RuntimeError(f"Missing sentinel-1-rtc items for bbox={bbox_wgs84} pre={len(pre_items)} post={len(post_items)}")

    def group_by_date_orbit(items: list[dict], target_dt: datetime) -> list[tuple[float, list[dict]]]:
        buckets: dict[tuple[str, int | None], list[dict]] = {}
        for it in items:
            day = it["properties"]["datetime"][:10]
            orb = it["properties"].get("sat:relative_orbit")
            buckets.setdefault((day, orb), []).append(it)
        scored = []
        for (day, _orb), grp in buckets.items():
            cov = min(1.0, sum(bbox_overlap_frac(g["bbox"], bbox_wgs84) for g in grp))
            dt_diff = abs((datetime.fromisoformat(day) - target_dt).days)
            score = cov * 100.0 - dt_diff * 0.5
            scored.append((score, grp))
        scored.sort(key=lambda x: x[0], reverse=True)
        return scored

    pre_groups = group_by_date_orbit(pre_items, db)
    post_groups = group_by_date_orbit(post_items, de)

    best_pair = None
    best_score = -1e9
    for s_pre, g_pre in pre_groups[:6]:
        orb_pre = g_pre[0]["properties"].get("sat:relative_orbit")
        for s_post, g_post in post_groups[:6]:
            orb_post = g_post[0]["properties"].get("sat:relative_orbit")
            same_orb_bonus = 25.0 if (orb_pre is not None and orb_pre == orb_post) else 0.0
            pair_score = s_pre + s_post + same_orb_bonus
            if pair_score > best_score:
                best_score = pair_score
                best_pair = (g_pre, g_post)
    assert best_pair is not None
    return best_pair


def select_best_s2_group(bbox_wgs84: list[float], dt_event_str: str) -> list[dict]:
    """Select the clearest Sentinel-2 L2A date-mosaic within [-3, +12] days of S1 event overpass."""
    de = datetime.fromisoformat(dt_event_str[:10])
    start = (de - timedelta(days=3)).strftime("%Y-%m-%dT00:00:00Z")
    end = (de + timedelta(days=12)).strftime("%Y-%m-%dT23:59:59Z")
    items = search_stac("sentinel-2-l2a", bbox_wgs84, f"{start}/{end}", limit=30)
    if not items:
        return []

    buckets: dict[str, list[dict]] = {}
    for it in items:
        day = it["properties"]["datetime"][:10]
        buckets.setdefault(day, []).append(it)

    scored = []
    for day, grp in buckets.items():
        cov = min(1.0, sum(bbox_overlap_frac(g["bbox"], bbox_wgs84) for g in grp))
        cloud = float(np.mean([g["properties"].get("eo:cloud_cover", 100.0) for g in grp]))
        dt_diff = abs((datetime.fromisoformat(day) - de).days)
        score = cov * 100.0 - cloud * 0.8 - dt_diff * 0.5
        scored.append((score, cloud, grp))
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[0][2] if scored else []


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
    event_date_str: str,
) -> dict:
    """Query live ERA5 reanalysis daily precipitation + 1991-2020 same-month 3-day climatology."""
    de = datetime.fromisoformat(event_date_str[:10])
    start_evt = (de - timedelta(days=6)).strftime("%Y-%m-%d")
    end_evt = de.strftime("%Y-%m-%d")

    r_evt = _http_get_with_retry(
        OPEN_METEO_ARCHIVE,
        params={
            "latitude": round(lat, 4),
            "longitude": round(lon, 4),
            "start_date": start_evt,
            "end_date": end_evt,
            "daily": "precipitation_sum",
            "timezone": "UTC",
        },
        timeout=30,
    )
    evt_daily = r_evt.json()["daily"]
    vals = [0.0 if v is None else float(v) for v in evt_daily["precipitation_sum"]]
    p72h_mm = float(sum(vals[-3:]))
    peak_idx = int(np.argmax(vals))
    hours_since_peak = float((len(vals) - 1 - peak_idx) * 24.0)

    # 30-year 1991-2020 same-calendar-month baseline for 3-day accumulations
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

    target_month = de.month
    roll3 = c_vals[:-2] + c_vals[1:-1] + c_vals[2:]
    month_mask = np.array([int(d[5:7]) == target_month for d in c_dates[2:]], dtype=bool)
    clim_3d = roll3[month_mask]
    clim_mean = float(np.mean(clim_3d))
    clim_std = max(1.0, float(np.std(clim_3d)))
    z_rain = float((p72h_mm - clim_mean) / clim_std)

    return {
        "source": "ERA5_OpenMeteo_Archive",
        "start_date": start_evt,
        "end_date": end_evt,
        "daily_7d_mm": [round(x, 2) for x in vals],
        "p72h_mm": round(p72h_mm, 2),
        "climatology_1991_2020_mean_3d_mm": round(clim_mean, 2),
        "climatology_1991_2020_std_3d_mm": round(clim_std, 2),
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


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def extract_event(ev: dict, size: int = 1536, pixel_res_m: float = 10.0, force: bool = False) -> dict:
    act = ev["activation"]
    obs_shp = CEMS_REPO_DIR / act / f"{act}_observed_event_a.shp"
    assert obs_shp.exists(), f"Missing bundled CEMS observedEventA shapefile: {obs_shp}"
    out_path = OUT_BENCHMARK_DIR / f"{act}.npz"

    if out_path.exists() and not force:
        d = np.load(out_path)
        if "meta_json" in d and "schema_version" in d and str(d["schema_version"].item()) == "real_eo_5ch_utm10m_v3.0":
            meta = json.loads(str(d["meta_json"].item()))
            meta["resumed_from_cache"] = True
            meta["npz_sha256"] = file_sha256(out_path)
            print(
                f"[CACHED] {act:<8} ({meta['utm_crs']}, {size}x{size}@10m) | regime={meta['classified_regime']:<23} | "
                f"s2_clr={meta['s2_clear_fraction']:.3f} | rain72h={meta['rainfall']['p72h_mm']:>6.1f}mm | "
                f"mean_O={meta['mean_obs']:.3f} | ref_px={meta['ref_flood_pixels']:<7} | flood_px={meta['flood_pred_pixels']}",
                flush=True,
            )
            return meta

    # 1. Unbiased pre-delineation AOI centroid window selection
    utm_crs, utm_bounds, bbox_wgs84, cen_lat, cen_lon = choose_unbiased_aoi_utm_grid(
        act, size=size, pixel_res_m=pixel_res_m
    )
    dst_tf = from_bounds(*utm_bounds, size, size)
    search_bbox = [bbox_wgs84[0] - 0.02, bbox_wgs84[1] - 0.02, bbox_wgs84[2] + 0.02, bbox_wgs84[3] + 0.02]

    # 2. Channel A: Sentinel-1 RTC VV+VH
    pre_grp, post_grp = select_best_rtc_pair(search_bbox, ev["s1_before_datetime"], ev["s1_event_datetime"])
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
    cfg_regime.sar_input_units = "linear"
    cfg_regime.pixel_resolution_m = pixel_res_m
    cfg_global = FloodEvidenceConfig(fusion_strategy="gated_physics", sar_input_units="linear", pixel_resolution_m=pixel_res_m)

    # SAR evidence under global & regime configs
    vh_b_in = vh_before if np.isfinite(vh_before).any() else None
    vh_e_in = vh_after if np.isfinite(vh_after).any() else None
    sar_g, sar_v_g = compute_sar_water_evidence(vv_before, vv_after, vh_b_in, vh_e_in, config=cfg_global)
    sar_r, sar_v_r = compute_sar_water_evidence(vv_before, vv_after, vh_b_in, vh_e_in, config=cfg_regime)

    # 6. Channel B: Sentinel-2 MSI L2A (B03, B08, B11, SCL strictly {4,5,6})
    s2_grp = select_best_s2_group(search_bbox, ev["s1_event_datetime"])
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

    # 7. Channel D: Live ERA5 reanalysis antecedent precipitation + 1991-2020 climatology
    rain_info = fetch_live_era5_rainfall(cen_lat, cen_lon, ev["s1_event_datetime"])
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
        m_int, _ = compute_intertidal_suppression_mask(jrc_occ, elev_m, slope_deg, min_multiplier_floor=0.35)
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
        fusion_strategy="linear_blend", sar_input_units="linear", pixel_resolution_m=pixel_res_m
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

    # 10. Rasterize authoritative CEMS observedEventA polygons strictly AFTER grid selection & model inference
    geoms_utm = [
        transform_geom("EPSG:4326", utm_crs, s.__geo_interface__)
        for s in shapefile.Reader(str(obs_shp)).shapes()
    ]
    ref_mask = rasterize(
        [(g, 1) for g in geoms_utm], out_shape=(size, size), transform=dst_tf, fill=0, dtype=np.uint8
    )

    # 11. Continuous Observability & Tri-State Contract (single shared source of truth)
    eo_valid = (sar_v_g | opt_valid) & dem_valid
    obs_full, comp_arrays = compute_observability_component_arrays(
        valid_mask=eo_valid,
        slope_deg=slope_deg,
        elevation_m=elev_m,
        jrc_occurrence=jrc_occ,
        pixel_resolution_m=pixel_res_m,
    )
    # Round floating-point evidence/observability scores to 4 decimals before float32 serialization
    # and derive tri_state on those exact quantized arrays so saved .npz files have zero boundary drift.
    cand_q = np.round(candidate_score, 4).astype(np.float32)
    obs_q = np.round(obs_full, 4).astype(np.float32)
    tristate = compute_tristate_flood_decision(
        flood_score=cand_q,
        valid_mask=eo_valid,
        slope_deg=slope_deg,
        elevation_m=elev_m,
        jrc_occurrence=jrc_occ,
        detection_threshold=0.20,
        observability_threshold=0.50,
        pixel_resolution_m=pixel_res_m,
        cems_reference_mask=ref_mask,
    )

    from scipy import ndimage as _ndi
    res_q = (obs_q >= 0.50) & eo_valid
    flood_q = res_q & (cand_q >= 0.20)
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
        "window_selection": "unbiased_pre_delineation_CEMS_areaOfInterestA_polygon_centroid",
        "utm_crs": utm_crs,
        "utm_bounds_m": [round(float(x), 2) for x in utm_bounds],
        "pixel_resolution_m": pixel_res_m,
        "grid_shape": [size, size],
        "bbox_wgs84": [round(float(x), 5) for x in bbox_wgs84],
        "classified_regime": regime_res.regime,
        "router_confidence": round(float(C), 4),
        "s1_rtc_before_items": [g["id"] for g in pre_grp],
        "s1_rtc_before_datetime": pre_grp[0]["properties"]["datetime"],
        "s1_rtc_event_items": [g["id"] for g in post_grp],
        "s1_rtc_event_datetime": post_grp[0]["properties"]["datetime"],
        "s2_l2a_items": [g["id"] for g in s2_grp],
        "s2_l2a_datetime": s2_grp[0]["properties"]["datetime"] if s2_grp else None,
        "s2_clear_fraction": round(s2_clear_fraction, 4),
        "dem_items": [d["id"] for d in dem_items],
        "jrc_items": [j["id"] for j in jrc_items],
        "rainfall": rain_info,
        "rainfall_score_global": round(float(rain_sc_g), 4),
        "aoi_shapefile": f"data/cems_reference_vectors/{act}/{act}_area_of_interest_a.shp",
        "obs_shapefile": f"data/cems_reference_vectors/{act}/{act}_observed_event_a.shp",
        "valid_sar_fraction": round(float(np.mean(sar_v_g)), 4),
        "dem_valid_fraction": round(float(np.mean(dem_valid)), 4),
        "jrc_valid_fraction": round(float(np.mean(jrc_valid)), 4),
        "overall_valid_fraction": round(float(np.mean(eo_valid)), 4),
        "mean_obs": round(float(np.mean(obs_q)), 4),
        "resolvable_fraction": round(float(np.mean(res_q)), 4),
        "ref_flood_pixels": int(np.sum(ref_mask == 1)),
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
        schema_version=np.array("real_eo_5ch_utm10m_v3.0"),
        ref_mask=ref_mask.astype(np.uint8),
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
        f"[OK] {act:<8} ({utm_crs}, {size}x{size}@10m, {size_mb:.1f}MB) | {regime_res.regime:<23} | "
        f"s2_clr={s2_clear_fraction:.3f} | rain72h={rain_info['p72h_mm']:>5.1f}mm (Z={rain_info['z_rain']:+.2f}) | "
        f"mean_O={meta['mean_obs']:.3f} | ref_px={meta['ref_flood_pixels']:<7} | flood_px={meta['flood_pred_pixels']}",
        flush=True,
    )
    return meta


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract full 5-channel real EO UTM 10m stacks for Earth One Flood.")
    parser.add_argument("--force", action="store_true", help="Re-download and re-extract even if v3.0 cache exists.")
    parser.add_argument("--only", nargs="+", default=None, help="Optional subset of activation IDs to run.")
    args = parser.parse_args()

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    all_events = manifest["development_cohort"] + manifest["unseen_spatial_holdout_cohort"]
    if args.only:
        wanted = set(args.only)
        all_events = [ev for ev in all_events if ev["activation"] in wanted]

    extracted_meta = [extract_event(ev, size=1536, pixel_res_m=10.0, force=args.force) for ev in all_events]

    if args.only is None:
        fig3_payload = {}
        for act in ("EMSR629", "EMSR468", "EMSR567"):
            d = np.load(OUT_BENCHMARK_DIR / f"{act}.npz")
            fig3_payload[f"{act}_delta_vv_db"] = d["delta_vv_db"]
            fig3_payload[f"{act}_obs"] = d["obs_full"]
            fig3_payload[f"{act}_fused"] = d["candidate_score"]
            fig3_payload[f"{act}_tristate"] = d["tri_state"]
            fig3_payload[f"{act}_ref"] = d["ref_mask"]
            fig3_payload[f"{act}_bbox"] = d["bbox_wgs84"]
            fig3_payload[f"{act}_utm_crs"] = d["utm_crs"]
            fig3_payload[f"{act}_utm_bounds_m"] = d["utm_bounds_m"]

        np.savez_compressed(FIG3_NPZ_PATH, **fig3_payload)
        OUT_MANIFEST_PATH.write_text(
            json.dumps(
                {
                    "schema": "earth_one_real_eo_5ch_utm10m_v3.0",
                    "window_selection_policy": "Pre-delineation CEMS areaOfInterestA geometric polygon centroid (zero flood-label inspection)",
                    "stac_endpoint": STAC_SEARCH_URL,
                    "meteorology_endpoint": OPEN_METEO_ARCHIVE,
                    "collections": ["sentinel-1-rtc", "sentinel-2-l2a", "cop-dem-glo-30", "jrc-gsw"],
                    "grid_contract": "1536 x 1536 pixels at exact 10.0 m x 10.0 m local UTM (15.36 km x 15.36 km = 235.9296 km^2)",
                    "fig3_bundle_sha256": file_sha256(FIG3_NPZ_PATH),
                    "events": extracted_meta,
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        print(f"\n[Saved] {FIG3_NPZ_PATH}")
        print(f"[Saved] {OUT_MANIFEST_PATH}")


if __name__ == "__main__":
    main()
