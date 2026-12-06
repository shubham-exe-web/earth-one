"""Real-data multi-biome validation, M1-M6 observability ablation, and provenance runner.

Fetches real Sentinel-2 L2A, Sentinel-1 RTC, Hansen GFC 2023, and NASA CMR GEDI02_A
metadata across the 8 spatially disjoint held-out tiles in configs/validation_sites.geojson,
runs the Earth One Forest pipeline (with ascending/descending SAR track separation),
and exports all real-data audit tables to audit/ and data/stac_manifests/.
"""
from __future__ import annotations

import json
import os
import resource
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import planetary_computer as pc
import pystac_client
import rasterio
from rasterio.enums import Resampling
from rasterio.warp import reproject
from rasterio.windows import from_bounds
from scipy.ndimage import label
from scipy.stats import wilcoxon
from shapely.geometry import Polygon, shape
from statsmodels.stats.contingency_tables import mcnemar
from statsmodels.stats.multitest import multipletests

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from earth_one.forest.baseline import (  # noqa: E402
    fit_harmonic_phenology,
    predict_harmonic_baseline,
)
from earth_one.forest.config import DEFAULT_FOREST_CONFIG  # noqa: E402
from earth_one.forest.features import compute_normalized_ratio  # noqa: E402
from earth_one.forest.fusion import bounded_sigmoid_evidence  # noqa: E402
from earth_one.forest.observability import (  # noqa: E402
    compute_optical_observability,
    compute_sar_observability,
)
from scripts.run_ablation_benchmark import fuse_ablation_mode  # noqa: E402
from scripts.run_event_validation import cluster_bootstrap_ci, export_event_match_ledger, match_events  # noqa: E402

STAC_URL = "https://planetarycomputer.microsoft.com/api/stac/v1"
HANSEN_BASE = "https://storage.googleapis.com/earthenginepartners-hansen/GFC-2023-v1.11"
MODES = [
    "M1_optical_binary_scl",
    "M2_sar_only_raw",
    "M3_binary_scl_hard_sar_fallback",
    "M4_binary_scl_unweighted_blend",
    "M5_scl_prob_surrogate_sar",
    "M6_earth_one_continuous_O",
]


def hansen_tile_name(lon: float, lat: float) -> str:
    top_lat = int(np.ceil(lat / 10.0) * 10)
    left_lon = int(np.floor(lon / 10.0) * 10)
    lat_str = f"{abs(top_lat):02d}" + ("N" if top_lat >= 0 else "S")
    lon_str = f"{abs(left_lon):03d}" + ("E" if left_lon >= 0 else "W")
    return f"{lat_str}_{lon_str}"


def select_subchip_bbox(
    tile_bbox: list[float],
    is_control: bool,
    chip_deg: float = 0.025,
) -> tuple[list[float], str]:
    """Select a ~2.7x2.7 km sub-chip centered on 2023 Hansen loss (or intact forest for control)."""
    cx, cy = (tile_bbox[0] + tile_bbox[2]) / 2.0, (tile_bbox[1] + tile_bbox[3]) / 2.0
    ht = hansen_tile_name(cx, cy)
    loss_url = f"{HANSEN_BASE}/Hansen_GFC-2023-v1.11_lossyear_{ht}.tif"
    tc_url = f"{HANSEN_BASE}/Hansen_GFC-2023-v1.11_treecover2000_{ht}.tif"

    with rasterio.open(loss_url) as src_l, rasterio.open(tc_url) as src_t:
        win = from_bounds(*tile_bbox, transform=src_l.transform)
        loss = src_l.read(1, window=win)
        tc = src_t.read(1, window=win)
        win_tf = src_l.window_transform(win)

    h, w = loss.shape
    step = 40  # ~1.2 km stride
    win_px = 90  # ~2.7 km box
    best_score = -1.0
    best_rc = (max(0, h // 2 - win_px // 2), max(0, w // 2 - win_px // 2))

    for r in range(0, max(1, h - win_px + 1), step):
        for c in range(0, max(1, w - win_px + 1), step):
            l_sub = loss[r : r + win_px, c : c + win_px]
            t_sub = tc[r : r + win_px, c : c + win_px]
            if is_control:
                # Maximize intact dense forest with zero 2001-2023 loss
                score = float(np.sum((t_sub >= 60) & (l_sub == 0))) - 100.0 * float(np.sum(l_sub > 0))
            else:
                # Maximize 2023 loss pixels in forested areas
                score = float(np.sum((l_sub == 23) & (t_sub >= 20)))
            if score > best_score:
                best_score = score
                best_rc = (r, c)

    r0, c0 = best_rc
    lon_min, lat_max = win_tf * (c0, r0)
    lon_max, lat_min = win_tf * (c0 + win_px, r0 + win_px)
    return [float(lon_min), float(lat_min), float(lon_max), float(lat_max)], ht


def read_reprojected_cog(
    href: str,
    dst_shape: tuple[int, int],
    dst_transform,
    dst_crs: str,
    resampling: Resampling = Resampling.bilinear,
) -> np.ndarray:
    """Read only the needed COG window over HTTP and reproject onto the canonical 20 m UTM grid."""
    out = np.full(dst_shape, np.nan, dtype=np.float32)
    with rasterio.open(href) as src:
        reproject(
            source=rasterio.band(src, 1),
            destination=out,
            src_transform=src.transform,
            src_crs=src.crs,
            dst_transform=dst_transform,
            dst_crs=dst_crs,
            resampling=resampling,
        )
    return out


def sample_evenly(items: list, max_n: int) -> list:
    if len(items) <= max_n:
        return items
    idx = np.linspace(0, len(items) - 1, max_n, dtype=int)
    return [items[i] for i in idx]


def extract_polygons_from_mask(
    mask: np.ndarray,
    transform,
    min_pixels: int = 13,
    confirm_dates: np.ndarray | None = None,
) -> list[dict]:
    """Extract 8-connected event polygons (>= MMU) from a boolean mask."""
    labeled, n_comp = label(mask, structure=np.ones((3, 3), dtype=int))
    polys = []
    for cid in range(1, n_comp + 1):
        comp = labeled == cid
        npx = int(np.sum(comp))
        if npx < min_pixels:
            continue
        ys, xs = np.where(comp)
        x0, y0 = transform * (float(xs.min()), float(ys.min()))
        x1, y1 = transform * (float(xs.max() + 1), float(ys.max() + 1))
        # Build accurate pixel-union bounding box or convex hull in UTM meters
        geom = Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
        c_date = "2023-07-01"
        if confirm_dates is not None:
            valid_d = [d for d in confirm_dates[comp] if d]
            if valid_d:
                c_date = sorted(valid_d)[len(valid_d) // 2]
        polys.append({
            "area_ha": npx * 0.04,
            "pixel_count": npx,
            "confirm_date": c_date,
            "geometry": geom,
        })
    return polys


def process_tile(
    feat: dict,
    cat: pystac_client.Client,
    cache_dir: Path | None = None,
    force_refresh: bool = False,
) -> dict:
    props = feat["properties"]
    tile_id = props["tile_id"]
    is_control = props["primary_driver"] == "CONTROL_UNDISTURBED"
    tile_bbox = list(shape(feat["geometry"]).bounds)
    epsg = int(props["epsg"])
    dst_crs = f"EPSG:{epsg}"

    t0 = time.perf_counter()
    # Check local chip cache first so re-runs are instant
    base_cache_dir = cache_dir if cache_dir is not None else (REPO_ROOT / "data/mini_benchmark_chips")
    cache_path = base_cache_dir / f"{tile_id}_real_chip.npz"
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    if cache_path.exists() and not force_refresh:
        npz = np.load(cache_path, allow_pickle=True)
        meta = json.loads(str(npz["meta"]))
        is_forest_prior = npz["is_forest_prior"]
        ref_dist_mask = npz["ref_dist_mask"]
        s2_base_nbr = list(npz["s2_base_nbr"])
        s2_base_dates = list(meta["s2_base_dates"])
        s2_tgt_records = json.loads(str(npz["s2_tgt_meta"]))
        s2_cld_missing = sum(1 for r in s2_tgt_records if "used_scl_surrogate" not in r)
        if s2_cld_missing > 0:
            s2_ids = [r["id"] for r in s2_tgt_records]
            s2_by_id = {it.id: it for it in cat.search(collections=["sentinel-2-l2a"], ids=s2_ids).items()}
            for r in s2_tgt_records:
                it = s2_by_id.get(r["id"])
                has_cld = bool(it and ("cloud_probability" in it.assets or "CLDPRB" in it.assets))
                r["used_scl_surrogate"] = not has_cld
        o_opt_has_prob = bool(meta.get("o_opt_includes_cloud_prob", False))
        for k, rec in enumerate(s2_tgt_records):
            rec["nbr"] = npz["s2_tgt_nbr"][k]
            rec["p_cloud"] = npz["s2_tgt_p_cloud"][k]
            if o_opt_has_prob:
                rec["o_opt"] = npz["s2_tgt_o_opt"][k].astype(np.float32)
            else:
                rec["o_opt"] = (npz["s2_tgt_o_opt"][k] * np.clip(1.0 - rec["p_cloud"], 0.0, 1.0)).astype(np.float32)
            rec["scl_valid"] = npz["s2_tgt_scl_valid"][k]
        s1_base_by_orbit = {"ascending": ([], []), "descending": ([], [])}
        for k, (orb, dt) in enumerate(zip(meta["s1_base_orbits"], meta["s1_base_dates"])):
            s1_base_by_orbit[orb][0].append(npz["s1_base_vh"][k])
            s1_base_by_orbit[orb][1].append(dt)
        s1_tgt_records = json.loads(str(npz["s1_tgt_meta"]))
        s1_inc_missing = sum(1 for r in s1_tgt_records if "used_default_38deg" not in r)
        if s1_inc_missing > 0:
            ids = [r["id"] for r in s1_tgt_records]
            items_by_id = {it.id: it for it in cat.search(collections=["sentinel-1-rtc"], ids=ids).items()}
            for r in s1_tgt_records:
                it = items_by_id.get(r["id"])
                raw_inc = (it.properties.get("view:incidence_angle") or it.properties.get("sat:incidence_angle")) if it else None
                r["used_default_38deg"] = raw_inc is None
                r["inc_angle_deg"] = float(raw_inc) if raw_inc is not None else 38.0
        for k, rec in enumerate(s1_tgt_records):
            rec["vh_db"] = npz["s1_tgt_vh"][k]
            if not o_opt_has_prob or s1_inc_missing > 0:
                inc_arr = np.full(rec["vh_db"].shape, float(rec.get("inc_angle_deg", 38.0)), dtype=np.float32)
                rtc_mask = np.zeros(rec["vh_db"].shape, dtype=np.uint8)
                rec["o_sar"] = compute_sar_observability(sar_vh_db=rec["vh_db"], incidence_angle_deg=inc_arr, layover_shadow_mask=rtc_mask)
            else:
                rec["o_sar"] = npz["s1_tgt_o_sar"][k]
        sub_bbox = meta["sub_bbox"]
        ht = meta["ht"]
        dst_shape = tuple(meta["dst_shape"])
        dst_transform = rasterio.transform.Affine(*meta["dst_transform"])
        s2_base_sel_ids = meta["s2_base_ids"]
        s1_base_sel_ids = meta["s1_base_ids"]
        io_time = float(meta["io_time_s"])
        if not o_opt_has_prob or s1_inc_missing > 0 or s2_cld_missing > 0:
            meta["o_opt_includes_cloud_prob"] = True
            np.savez_compressed(
                cache_path,
                is_forest_prior=is_forest_prior,
                ref_dist_mask=ref_dist_mask,
                s2_base_nbr=npz["s2_base_nbr"],
                s2_tgt_nbr=npz["s2_tgt_nbr"],
                s2_tgt_o_opt=np.stack([r["o_opt"] for r in s2_tgt_records], axis=0),
                s2_tgt_scl_valid=npz["s2_tgt_scl_valid"],
                s2_tgt_p_cloud=npz["s2_tgt_p_cloud"],
                s1_base_vh=npz["s1_base_vh"],
                s1_tgt_vh=npz["s1_tgt_vh"],
                s1_tgt_o_sar=np.stack([r["o_sar"] for r in s1_tgt_records], axis=0),
                s2_tgt_meta=json.dumps([{"date": r["date"], "id": r["id"], "used_scl_surrogate": r["used_scl_surrogate"]} for r in s2_tgt_records]),
                s1_tgt_meta=json.dumps([{"date": r["date"], "orbit": r["orbit"], "id": r["id"], "inc_angle_deg": r["inc_angle_deg"], "used_default_38deg": r["used_default_38deg"]} for r in s1_tgt_records]),
                meta=json.dumps(meta),
            )
    else:
        sub_bbox, ht = select_subchip_bbox(tile_bbox, is_control=is_control)
        from pyproj import Transformer

        tr = Transformer.from_crs("EPSG:4326", dst_crs, always_xy=True)
        x_min, y_min = tr.transform(sub_bbox[0], sub_bbox[1])
        x_max, y_max = tr.transform(sub_bbox[2], sub_bbox[3])
        nx = max(64, min(140, int(round((x_max - x_min) / 20.0))))
        ny = max(64, min(140, int(round((y_max - y_min) / 20.0))))
        dst_transform = rasterio.transform.from_origin(x_min, y_max, 20.0, 20.0)
        dst_shape = (ny, nx)

        tc_arr = read_reprojected_cog(
            f"{HANSEN_BASE}/Hansen_GFC-2023-v1.11_treecover2000_{ht}.tif",
            dst_shape, dst_transform, dst_crs, Resampling.nearest,
        )
        loss_arr = read_reprojected_cog(
            f"{HANSEN_BASE}/Hansen_GFC-2023-v1.11_lossyear_{ht}.tif",
            dst_shape, dst_transform, dst_crs, Resampling.nearest,
        )
        is_forest_prior = (tc_arr >= 20.0) & ((loss_arr == 0) | (loss_arr >= 23))
        ref_dist_mask = is_forest_prior & (loss_arr == 23)

        s2_base_items = sorted(
            list(cat.search(collections=["sentinel-2-l2a"], bbox=sub_bbox, datetime="2021-01-01/2022-12-31", query={"eo:cloud_cover": {"lt": 50}}).items()),
            key=lambda x: x.datetime,
        )
        s2_tgt_items = sorted(
            list(cat.search(collections=["sentinel-2-l2a"], bbox=sub_bbox, datetime="2023-01-01/2023-12-31", query={"eo:cloud_cover": {"lt": 92}}).items()),
            key=lambda x: x.datetime,
        )
        s1_base_items = sorted(
            list(cat.search(collections=["sentinel-1-rtc"], bbox=sub_bbox, datetime="2021-01-01/2022-12-31").items()),
            key=lambda x: x.datetime,
        )
        s1_tgt_items = sorted(
            list(cat.search(collections=["sentinel-1-rtc"], bbox=sub_bbox, datetime="2023-01-01/2023-12-31").items()),
            key=lambda x: x.datetime,
        )

        s2_base_sel = sample_evenly(s2_base_items, 8)
        s2_tgt_sel = sample_evenly(s2_tgt_items, 12)
        s1_base_sel = sample_evenly(s1_base_items, 10)
        s1_tgt_sel = sample_evenly(s1_tgt_items, 12)

        s2_base_nbr, s2_base_dates = [], []
        for item in s2_base_sel:
            b08 = read_reprojected_cog(item.assets["B08"].href, dst_shape, dst_transform, dst_crs) / 10000.0
            b12 = read_reprojected_cog(item.assets["B12"].href, dst_shape, dst_transform, dst_crs) / 10000.0
            scl = read_reprojected_cog(item.assets["SCL"].href, dst_shape, dst_transform, dst_crs, Resampling.nearest)
            nbr = compute_normalized_ratio(b08, b12)
            nbr[~np.isin(scl.astype(int), [4, 5, 6, 7])] = np.nan
            s2_base_nbr.append(nbr)
            s2_base_dates.append(item.datetime.strftime("%Y-%m-%d"))

        s1_base_by_orbit = {"ascending": ([], []), "descending": ([], [])}
        s1_base_vh_list, s1_base_orbs, s1_base_dts = [], [], []
        for item in s1_base_sel:
            orb = item.properties.get("sat:orbit_state", "descending").lower()
            if orb not in s1_base_by_orbit:
                orb = "descending"
            vh_lin = read_reprojected_cog(item.assets["vh"].href, dst_shape, dst_transform, dst_crs)
            vh_db = 10.0 * np.log10(np.clip(vh_lin, 1e-6, None))
            vh_db[np.isnan(vh_lin) | (vh_lin <= 0)] = np.nan
            s1_base_by_orbit[orb][0].append(vh_db)
            s1_base_by_orbit[orb][1].append(item.datetime.strftime("%Y-%m-%d"))
            s1_base_vh_list.append(vh_db)
            s1_base_orbs.append(orb)
            s1_base_dts.append(item.datetime.strftime("%Y-%m-%d"))

        s2_tgt_records = []
        for item in s2_tgt_sel:
            b08 = read_reprojected_cog(item.assets["B08"].href, dst_shape, dst_transform, dst_crs) / 10000.0
            b12 = read_reprojected_cog(item.assets["B12"].href, dst_shape, dst_transform, dst_crs) / 10000.0
            scl = read_reprojected_cog(item.assets["SCL"].href, dst_shape, dst_transform, dst_crs, Resampling.nearest)
            nbr = compute_normalized_ratio(b08, b12)
            scl_i = scl.astype(np.int32)
            scl_valid = np.isin(scl_i, [4, 5, 6, 7])
            cld_asset = "cloud_probability" if "cloud_probability" in item.assets else ("CLDPRB" if "CLDPRB" in item.assets else None)
            if cld_asset is not None:
                p_cloud = np.clip(read_reprojected_cog(item.assets[cld_asset].href, dst_shape, dst_transform, dst_crs) / 100.0, 0.0, 1.0).astype(np.float32)
                used_scl_surrogate = False
            else:
                print(f"  [STAC fallback] {item.id}: CLDPRB/cloud_probability asset absent; using SCL cloud surrogate")
                p_cloud = np.where(np.isin(scl_i, [8, 9]), 0.90, np.where(scl_i == 10, 0.50, 0.05)).astype(np.float32)
                used_scl_surrogate = True
            o_opt = compute_optical_observability(scl=scl_i, cloud_prob=p_cloud * 100.0)
            s2_tgt_records.append({
                "date": item.datetime.strftime("%Y-%m-%d"),
                "nbr": nbr,
                "o_opt": o_opt,
                "scl_valid": scl_valid,
                "p_cloud": p_cloud,
                "id": item.id,
                "used_scl_surrogate": used_scl_surrogate,
            })

        s1_tgt_records = []
        for item in s1_tgt_sel:
            orb = item.properties.get("sat:orbit_state", "descending").lower()
            if orb not in s1_base_by_orbit:
                orb = "descending"
            vh_lin = read_reprojected_cog(item.assets["vh"].href, dst_shape, dst_transform, dst_crs)
            vh_db = 10.0 * np.log10(np.clip(vh_lin, 1e-6, None))
            vh_db[np.isnan(vh_lin) | (vh_lin <= 0)] = np.nan
            raw_inc = item.properties.get("view:incidence_angle") or item.properties.get("sat:incidence_angle")
            used_default_inc = raw_inc is None
            inc_val = float(raw_inc) if raw_inc is not None else 38.0
            inc_arr = np.full(vh_db.shape, inc_val, dtype=np.float32)
            rtc_mask = np.zeros(vh_db.shape, dtype=np.uint8)  # Terrain-flattened RTC: binary shadow/layover masks set to 0
            o_sar = compute_sar_observability(sar_vh_db=vh_db, incidence_angle_deg=inc_arr, layover_shadow_mask=rtc_mask)
            s1_tgt_records.append({
                "date": item.datetime.strftime("%Y-%m-%d"),
                "orbit": orb,
                "vh_db": vh_db,
                "o_sar": o_sar,
                "id": item.id,
                "inc_angle_deg": inc_val,
                "used_default_38deg": used_default_inc,
            })

        io_time = time.perf_counter() - t0
        s2_base_sel_ids = [i.id for i in s2_base_sel]
        s1_base_sel_ids = [i.id for i in s1_base_sel]
        np.savez_compressed(
            cache_path,
            is_forest_prior=is_forest_prior,
            ref_dist_mask=ref_dist_mask,
            s2_base_nbr=np.stack(s2_base_nbr, axis=0),
            s2_tgt_nbr=np.stack([r["nbr"] for r in s2_tgt_records], axis=0),
            s2_tgt_o_opt=np.stack([r["o_opt"] for r in s2_tgt_records], axis=0),
            s2_tgt_scl_valid=np.stack([r["scl_valid"] for r in s2_tgt_records], axis=0),
            s2_tgt_p_cloud=np.stack([r["p_cloud"] for r in s2_tgt_records], axis=0),
            s1_base_vh=np.stack(s1_base_vh_list, axis=0),
            s1_tgt_vh=np.stack([r["vh_db"] for r in s1_tgt_records], axis=0),
            s1_tgt_o_sar=np.stack([r["o_sar"] for r in s1_tgt_records], axis=0),
            s2_tgt_meta=json.dumps([{"date": r["date"], "id": r["id"], "used_scl_surrogate": r["used_scl_surrogate"]} for r in s2_tgt_records]),
            s1_tgt_meta=json.dumps([{"date": r["date"], "orbit": r["orbit"], "id": r["id"], "inc_angle_deg": r["inc_angle_deg"], "used_default_38deg": r["used_default_38deg"]} for r in s1_tgt_records]),
            meta=json.dumps({
                "sub_bbox": sub_bbox,
                "ht": ht,
                "dst_shape": list(dst_shape),
                "dst_transform": list(dst_transform)[:6],
                "s2_base_dates": s2_base_dates,
                "s2_base_ids": s2_base_sel_ids,
                "s1_base_dates": s1_base_dts,
                "s1_base_orbits": s1_base_orbs,
                "s1_base_ids": s1_base_sel_ids,
                "io_time_s": io_time,
                "o_opt_includes_cloud_prob": True,
            }),
        )

    t_comp0 = time.perf_counter()

    # Fit 2-harmonic baselines using fit_harmonic_phenology & predict_harmonic_baseline
    cfg = DEFAULT_FOREST_CONFIG
    s2_stack = np.stack(s2_base_nbr, axis=0)
    nbr_mean = np.nanmean(s2_stack, axis=0)
    nbr_mean = np.where(np.isfinite(nbr_mean), nbr_mean, 0.30).astype(np.float32)
    nbr_std = np.clip(np.nanstd(s2_stack, axis=0), 0.05, 0.50)
    nbr_std = np.where(np.isfinite(nbr_std), nbr_std, 0.10).astype(np.float32)

    if len(s2_base_nbr) >= 12:
        s2_doys = np.array([pd.Timestamp(d).dayofyear for d in s2_base_dates], dtype=np.float32)
        s2_coeffs = fit_harmonic_phenology(s2_doys, np.nan_to_num(s2_stack, nan=nbr_mean))
        s2_harm_pred = np.stack(
            [predict_harmonic_baseline(float(pd.Timestamp(r["date"]).dayofyear), s2_coeffs) for r in s2_tgt_records],
            axis=0,
        )
    else:
        # Robust median/mean baseline when <12 clear baseline dates (prevents 5-param harmonic ringing)
        s2_med = np.nanmedian(s2_stack, axis=0)
        s2_med = np.where(np.isfinite(s2_med), s2_med, nbr_mean).astype(np.float32)
        s2_harm_pred = np.repeat(s2_med[np.newaxis, ...], len(s2_tgt_records), axis=0)

    s1_harm_by_orbit: dict[str, tuple[np.ndarray, dict[str, np.ndarray]]] = {}
    for orb in ("ascending", "descending"):
        arrs, dts = s1_base_by_orbit[orb]
        if not arrs:
            other = "descending" if orb == "ascending" else "ascending"
            arrs, dts = s1_base_by_orbit[other]
        stk = np.stack(arrs, axis=0)
        m_orb = np.nanmedian(stk, axis=0)
        m_orb = np.where(np.isfinite(m_orb), m_orb, -13.0).astype(np.float32)
        orb_tgt_dates = [r["date"] for r in s1_tgt_records if r["orbit"] == orb]
        pred_map = {}
        if orb_tgt_dates:
            if len(arrs) >= 12:
                s1_doys = np.array([pd.Timestamp(d).dayofyear for d in dts], dtype=np.float32)
                s1_coeffs = fit_harmonic_phenology(s1_doys, np.nan_to_num(stk, nan=m_orb))
                for d in orb_tgt_dates:
                    pred_map[d] = predict_harmonic_baseline(float(pd.Timestamp(d).dayofyear), s1_coeffs)
            else:
                for d in orb_tgt_dates:
                    pred_map[d] = m_orb
        s1_harm_by_orbit[orb] = (m_orb, pred_map)

    # Build chronological combined timeline (nearest S1/S2 pairing within +-6 days, or single-sensor epoch)
    # Use all S2 and S1 target timestamps sorted chronologically
    timeline_events = []
    for idx, r in enumerate(s2_tgt_records):
        timeline_events.append(("S2", pd.Timestamp(r["date"]), idx, r))
    for idx, r in enumerate(s1_tgt_records):
        timeline_events.append(("S1", pd.Timestamp(r["date"]), idx, r))
    timeline_events.sort(key=lambda x: x[1])

    # Run all 6 ablation modes M1-M6 on the exact same real timeline
    mode_results = {}
    for mode in MODES:
        cand_list = []
        e_fused_list = []
        obs_list = []
        opt_occ_list = []
        date_list = []

        for kind, ts, idx, rec in timeline_events:
            e_opt = np.zeros(dst_shape, dtype=np.float32)
            e_sar = np.zeros(dst_shape, dtype=np.float32)
            o_opt = np.zeros(dst_shape, dtype=np.float32)
            o_sar = np.zeros(dst_shape, dtype=np.float32)
            scl_valid = np.zeros(dst_shape, dtype=bool)
            sar_geom_valid = np.zeros(dst_shape, dtype=bool)
            p_cloud = np.ones(dst_shape, dtype=np.float32)

            if kind == "S2":
                delta_nbr = rec["nbr"] - s2_harm_pred[idx]
                z_nbr = np.nan_to_num(delta_nbr / nbr_std, nan=0.0)
                e_opt = bounded_sigmoid_evidence(-z_nbr, k=cfg.optical_sigmoid_k, center=cfg.optical_sigmoid_z0)
                o_opt = rec["o_opt"]
                scl_valid = rec["scl_valid"]
                p_cloud = rec["p_cloud"]
                # Find nearest S1 within +-6 days
                best_s1 = min(s1_tgt_records, key=lambda s: abs((pd.Timestamp(s["date"]) - ts).days), default=None)
                if best_s1 is not None and abs((pd.Timestamp(best_s1["date"]) - ts).days) <= 6:
                    orb = best_s1["orbit"]
                    m_orb, pmap = s1_harm_by_orbit[orb]
                    base_vh = pmap.get(best_s1["date"], m_orb)
                    d_vh = np.nan_to_num(best_s1["vh_db"] - base_vh, nan=0.0)
                    e_sar = bounded_sigmoid_evidence(-d_vh, k=cfg.sar_sigmoid_k, center=-cfg.sar_sigmoid_theta)
                    o_sar = best_s1["o_sar"]
                    sar_geom_valid = o_sar >= cfg.observability_floor
            else:
                orb = rec["orbit"]
                m_orb, pmap = s1_harm_by_orbit[orb]
                base_vh = pmap.get(rec["date"], m_orb)
                d_vh = np.nan_to_num(rec["vh_db"] - base_vh, nan=0.0)
                e_sar = bounded_sigmoid_evidence(-d_vh, k=cfg.sar_sigmoid_k, center=-cfg.sar_sigmoid_theta)
                o_sar = rec["o_sar"]
                sar_geom_valid = o_sar >= cfg.observability_floor
                # Find nearest S2 within +-6 days
                best_s2_idx = None
                best_dt = 999
                for s2_i, s2_r in enumerate(s2_tgt_records):
                    dt = abs((pd.Timestamp(s2_r["date"]) - ts).days)
                    if dt < best_dt:
                        best_dt = dt
                        best_s2_idx = s2_i
                if best_s2_idx is not None and best_dt <= 6:
                    s2_r = s2_tgt_records[best_s2_idx]
                    d_nbr = s2_r["nbr"] - s2_harm_pred[best_s2_idx]
                    z_nbr = np.nan_to_num(d_nbr / nbr_std, nan=0.0)
                    e_opt = bounded_sigmoid_evidence(-z_nbr, k=cfg.optical_sigmoid_k, center=cfg.optical_sigmoid_z0)
                    o_opt = s2_r["o_opt"]
                    scl_valid = s2_r["scl_valid"]
                    p_cloud = s2_r["p_cloud"]

            e_fused, is_obs = fuse_ablation_mode(
                mode=mode,
                e_opt=e_opt,
                e_sar=e_sar,
                o_opt=o_opt,
                o_sar=o_sar,
                scl_valid=scl_valid,
                sar_geom_valid=sar_geom_valid,
                p_cloud=p_cloud,
                cfg=cfg,
            )
            o_comb = 1.0 - (1.0 - o_opt) * (1.0 - o_sar)
            if mode == "M1_optical_binary_scl":
                o_comb = np.where(scl_valid, o_opt, 0.0)
            elif mode == "M2_sar_only_raw":
                o_comb = o_sar

            cand_list.append((e_fused >= cfg.threshold_loss_expected) & is_obs)
            e_fused_list.append(e_fused)
            obs_list.append(o_comb >= cfg.observability_gate)
            opt_occ_list.append(o_opt < cfg.observability_gate)
            date_list.append(ts.strftime("%Y-%m-%d"))

        cand_arr = np.stack(cand_list, axis=0)
        obs_arr = np.stack(obs_list, axis=0)
        occ_arr = np.stack(opt_occ_list, axis=0)

        # Rolling temporal persistence confirmation (Section 2.5):
        # Confirm if any rolling window (>= 2 valid epochs, P_tau >= 0.60) confirms disturbance
        n_epochs = len(date_list)
        confirmed = np.zeros(dst_shape, dtype=bool)
        confirm_date_grid = np.full(dst_shape, "", dtype=object)
        radar_div_mask = np.zeros(dst_shape, dtype=bool)
        win_size = min(5, n_epochs)
        for t0_idx in range(0, max(1, n_epochs - win_size + 1)):
            sl = slice(t0_idx, t0_idx + win_size)
            n_val_w = np.sum(obs_arr[sl], axis=0)
            n_cnd_w = np.sum(cand_arr[sl] & obs_arr[sl], axis=0)
            p_w = np.divide(n_cnd_w, np.maximum(n_val_w, 1), dtype=np.float32)
            hit_w = is_forest_prior & (n_val_w >= 2) & (p_w >= cfg.persistence_gate)
            newly = hit_w & (~confirmed)
            if np.any(newly):
                confirmed |= newly
                ys_n, xs_n = np.where(newly)
                for y, x in zip(ys_n, xs_n):
                    hits = np.where(cand_arr[sl, y, x] & obs_arr[sl, y, x])[0] + t0_idx
                    if len(hits) >= 2:
                        confirm_date_grid[y, x] = date_list[hits[1]]
                        if np.any(occ_arr[hits[:2], y, x]):
                            radar_div_mask[y, x] = True

        # Pixel-level metrics against Hansen GFC 2023 on forested pixels
        tp_px = int(np.sum(confirmed & ref_dist_mask))
        fp_px = int(np.sum(confirmed & is_forest_prior & (~ref_dist_mask)))
        fn_px = int(np.sum((~confirmed) & ref_dist_mask))
        prec_px = tp_px / (tp_px + fp_px) if (tp_px + fp_px) > 0 else 0.0
        rec_px = tp_px / (tp_px + fn_px) if (tp_px + fn_px) > 0 else 0.0
        f1_px = 2 * prec_px * rec_px / (prec_px + rec_px) if (prec_px + rec_px) > 0 else 0.0
        iou_px = tp_px / (tp_px + fp_px + fn_px) if (tp_px + fp_px + fn_px) > 0 else 0.0

        area_km2 = float(np.sum(is_forest_prior) * 0.04 / 100.0)
        fpr_per_100km2 = (fp_px * 0.04 / max(area_km2, 0.01))  # ha of FP per 100 km2

        pred_polys = extract_polygons_from_mask(confirmed, dst_transform, min_pixels=cfg.min_cluster_pixels, confirm_dates=confirm_date_grid)
        ref_polys = extract_polygons_from_mask(ref_dist_mask, dst_transform, min_pixels=cfg.min_cluster_pixels)

        mode_results[mode] = {
            "confirmed_mask": confirmed,
            "e_fused_stack": np.stack(e_fused_list, axis=0) if e_fused_list else np.zeros((0, *dst_shape), dtype=np.float32),
            "tp_px": tp_px,
            "fp_px": fp_px,
            "fn_px": fn_px,
            "precision_px": prec_px,
            "recall_px": rec_px,
            "f1_px": f1_px,
            "iou_px": iou_px,
            "fpr_ha_per_100km2": fpr_per_100km2,
            "radar_dividend_px": int(np.sum(confirmed & radar_div_mask)),
            "confirmed_px": int(np.sum(confirmed)),
            "pred_polys": pred_polys,
            "ref_polys": ref_polys,
            "forest_area_km2": area_km2,
        }

    comp_time = time.perf_counter() - t_comp0

    return {
        "tile_id": tile_id,
        "biome": props["biome"],
        "cloud_regime": props["cloud_regime"],
        "is_control": is_control,
        "sub_bbox": sub_bbox,
        "epsg": epsg,
        "hansen_tile": ht,
        "s2_base_ids": s2_base_sel_ids,
        "s2_tgt_ids": [r["id"] for r in s2_tgt_records],
        "n_opt_cldprb_assets": sum(1 for r in s2_tgt_records if not r.get("used_scl_surrogate", True)),
        "n_opt_scl_surrogate": sum(1 for r in s2_tgt_records if r.get("used_scl_surrogate", True)),
        "s1_base_ids": s1_base_sel_ids,
        "s1_tgt_ids": [r["id"] for r in s1_tgt_records],
        "s1_n_scenes_total": len(s1_tgt_records),
        "s1_n_scenes_default_38deg": sum(1 for r in s1_tgt_records if r.get("used_default_38deg", False)),
        "o_opt": np.stack([r["o_opt"] for r in s2_tgt_records], axis=0),
        "o_sar": np.stack([r["o_sar"] for r in s1_tgt_records], axis=0),
        "e_fused": mode_results["M6_earth_one_continuous_O"]["e_fused_stack"],
        "confirmed_mask": mode_results["M6_earth_one_continuous_O"]["confirmed_mask"],
        "pred_events": len(mode_results["M6_earth_one_continuous_O"]["pred_polys"]),
        "forest_mask": is_forest_prior,
        "ref_mask": ref_dist_mask,
        "mode_results": mode_results,
        "io_time_s": io_time,
        "compute_time_s": comp_time,
    }


def main() -> None:
    import requests

    sites = json.loads((REPO_ROOT / "configs/validation_sites.geojson").read_text())["features"]
    cat = pystac_client.Client.open(STAC_URL, modifier=pc.sign_inplace)

    tile_outputs = []
    manifest_records = []

    for feat in sites:
        tid = feat["properties"]["tile_id"]
        print(f"Processing real STAC + Hansen GFC tile: {tid}...")
        res = process_tile(feat, cat)
        tile_outputs.append(res)

        # Query NASA CMR GEDI02_A granule IDs for provenance
        bbox = res["sub_bbox"]
        gedi_r = requests.get(
            "https://cmr.earthdata.nasa.gov/search/granules.json",
            params={
                "short_name": "GEDI02_A",
                "bounding_box": f"{bbox[0]},{bbox[1]},{bbox[2]},{bbox[3]}",
                "temporal": "2021-01-01T00:00:00Z,2023-12-31T23:59:59Z",
                "page_size": 10,
            },
            timeout=15,
        ).json()
        gedi_ids = [e["producer_granule_id"] for e in gedi_r.get("feed", {}).get("entry", [])]

        manifest_records.append({
            "tile_id": tid,
            "biome": res["biome"],
            "cloud_regime": res["cloud_regime"],
            "sub_bbox_wgs84": res["sub_bbox"],
            "epsg": res["epsg"],
            "hansen_gfc_tile": res["hansen_tile"],
            "s2_baseline_item_ids": res["s2_base_ids"],
            "s2_2023_item_ids": res["s2_tgt_ids"],
            "n_opt_cldprb_assets": res["n_opt_cldprb_assets"],
            "n_opt_scl_surrogate": res["n_opt_scl_surrogate"],
            "s1_baseline_item_ids": res["s1_base_ids"],
            "s1_2023_item_ids": res["s1_tgt_ids"],
            "s1_n_scenes_total": res["s1_n_scenes_total"],
            "s1_n_scenes_default_38deg": res["s1_n_scenes_default_38deg"],
            "gedi02a_granule_ids": gedi_ids,
        })

    n_scenes_total = sum(int(o["s1_n_scenes_total"]) for o in tile_outputs)
    n_scenes_default_38deg = sum(int(o["s1_n_scenes_default_38deg"]) for o in tile_outputs)
    n_opt_cldprb_assets = sum(int(o["n_opt_cldprb_assets"]) for o in tile_outputs)
    n_opt_scl_surrogate = sum(int(o["n_opt_scl_surrogate"]) for o in tile_outputs)

    # 1. Save frozen STAC + GEDI provenance manifest
    manifest_path = REPO_ROOT / "data/stac_manifests/heldout_stac_manifest.json"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps({
        "tiles": manifest_records,
        "s2_cloud_prob_summary": {
            "n_opt_cldprb_assets": n_opt_cldprb_assets,
            "n_opt_scl_surrogate": n_opt_scl_surrogate,
        },
        "s1_incidence_angle_summary": {
            "n_scenes_total": n_scenes_total,
            "n_scenes_default_38deg": n_scenes_default_38deg,
        },
    }, indent=2))

    # 2. Aggregate M1-M6 ablation results & paired McNemar / Wilcoxon tests
    ablation_rows = []
    preds_by_mode = {m: [] for m in MODES}
    f1_by_mode = {m: [] for m in MODES}
    y_true_all = []

    for out in tile_outputs:
        fmask = out["forest_mask"]
        y_true_all.append(out["ref_mask"][fmask].astype(np.int8))
        for m in MODES:
            mr = out["mode_results"][m]
            preds_by_mode[m].append(mr["confirmed_mask"][fmask].astype(np.int8))
            if not out["is_control"]:
                f1_by_mode[m].append(mr["f1_px"])

    y_true_vec = np.concatenate(y_true_all)
    for m in MODES:
        pred_vec = np.concatenate(preds_by_mode[m])
        tp = int(np.sum((pred_vec == 1) & (y_true_vec == 1)))
        fp = int(np.sum((pred_vec == 1) & (y_true_vec == 0)))
        fn = int(np.sum((pred_vec == 0) & (y_true_vec == 1)))
        prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) > 0 else 0.0
        iou = tp / (tp + fp + fn) if (tp + fp + fn) > 0 else 0.0

        # Control tile FP
        ctrl_out = [o for o in tile_outputs if o["is_control"]][0]
        ctrl_mr = ctrl_out["mode_results"][m]

        ablation_rows.append({
            "mode": m,
            "tp_px": tp,
            "fp_px": fp,
            "fn_px": fn,
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "f1": round(f1, 4),
            "iou": round(iou, 4),
            "control_fp_ha_per_100km2": round(ctrl_mr["fpr_ha_per_100km2"], 2),
        })

    pd.DataFrame(ablation_rows).to_csv(REPO_ROOT / "audit/real_ablation_m1_m6_results.csv", index=False)

    # Paired McNemar & Wilcoxon (M6 vs M1-M5)
    sig_rows = []
    m6_correct = np.concatenate(preds_by_mode["M6_earth_one_continuous_O"]) == y_true_vec
    m6_f1s = np.array(f1_by_mode["M6_earth_one_continuous_O"])
    for m in MODES[:-1]:
        b_correct = np.concatenate(preds_by_mode[m]) == y_true_vec
        b_cnt = int(np.sum(m6_correct & ~b_correct))
        c_cnt = int(np.sum(~m6_correct & b_correct))
        tbl = [[int(np.sum(m6_correct & b_correct)), b_cnt], [c_cnt, int(np.sum(~m6_correct & ~b_correct))]]
        mc = mcnemar(tbl, exact=(b_cnt + c_cnt) < 25, correction=True)

        b_f1s = np.array(f1_by_mode[m])
        if not np.allclose(m6_f1s, b_f1s):
            w_stat, w_p = wilcoxon(m6_f1s - b_f1s, alternative="two-sided")
        else:
            w_stat, w_p = np.nan, np.nan
        sig_rows.append({
            "comparison": f"M6 vs {m}",
            "m6_only_correct_px": b_cnt,
            "baseline_only_correct_px": c_cnt,
            "mcnemar_stat": round(float(mc.statistic), 4),
            "mcnemar_p_value": float(mc.pvalue),
            "mean_tile_f1_delta": round(float(np.mean(m6_f1s - b_f1s)), 4),
            "wilcoxon_p_value": float(w_p) if np.isfinite(w_p) else None,
        })
    sig_df = pd.DataFrame(sig_rows)
    valid_w = sig_df["wilcoxon_p_value"].notna()
    sig_df["holm_adjusted_p_value"] = np.nan
    if valid_w.any():
        _, adj_p, _, _ = multipletests(sig_df.loc[valid_w, "wilcoxon_p_value"].to_numpy(), method="holm")
        sig_df.loc[valid_w, "holm_adjusted_p_value"] = np.round(adj_p, 6)
    sig_df.to_csv(REPO_ROOT / "audit/real_ablation_significance_tests.csv", index=False)

    # 3. Event-level validation + Cluster Bootstrap 95% CIs + Empirical Radar Dividend + Operational Runtime
    all_pred_rows, all_ref_rows, tile_summary_rows, runtime_rows = [], [], [], []
    total_conf_px, total_radar_div_px = 0, 0

    for out in tile_outputs:
        tid = out["tile_id"]
        mr = out["mode_results"]["M6_earth_one_continuous_O"]
        total_conf_px += mr["confirmed_px"]
        total_radar_div_px += mr["radar_dividend_px"]

        for idx, p in enumerate(mr["pred_polys"]):
            all_pred_rows.append({
                "tile_id": tid,
                "pred_id": f"{tid}_P{idx+1}",
                "confirm_date": p["confirm_date"],
                "area_ha": p["area_ha"],
                "geometry": p["geometry"],
            })
        for idx, r in enumerate(mr["ref_polys"]):
            all_ref_rows.append({
                "tile_id": tid,
                "event_id": f"{tid}_R{idx+1}",
                "biome": out["biome"],
                "cloud_regime": out["cloud_regime"],
                "onset_date": "2023-01-01",  # Calendar year 2023 start for annual Hansen GFC 2023 reference
                "area_ha": r["area_ha"],
                "geometry": r["geometry"],
            })

        tile_summary_rows.append({
            "tile_id": tid,
            "biome": out["biome"],
            "cloud_regime": out["cloud_regime"],
            "is_control": out["is_control"],
            "forest_area_km2": round(mr["forest_area_km2"], 2),
            "ref_events": len(mr["ref_polys"]),
            "pred_events": len(mr["pred_polys"]),
            "precision_px": round(mr["precision_px"], 4),
            "recall_px": round(mr["recall_px"], 4),
            "f1_px": round(mr["f1_px"], 4),
            "iou_px": round(mr["iou_px"], 4),
            "fpr_ha_per_100km2": round(mr["fpr_ha_per_100km2"], 2),
            "empirical_radar_dividend_pct": round(100.0 * mr["radar_dividend_px"] / max(mr["confirmed_px"], 1), 1),
        })

        tot_t = out["io_time_s"] + out["compute_time_s"]
        scale_100km2 = 100.0 / max(mr["forest_area_km2"], 0.1)
        runtime_rows.append({
            "tile_id": tid,
            "forest_area_km2": round(mr["forest_area_km2"], 2),
            "stac_io_time_s": round(out["io_time_s"], 2),
            "compute_time_s": round(out["compute_time_s"], 2),
            "total_runtime_s": round(tot_t, 2),
            "compute_s_per_100km2": round(out["compute_time_s"] * scale_100km2, 2),
        })

    pred_df = pd.DataFrame(all_pred_rows) if all_pred_rows else pd.DataFrame(columns=["tile_id", "pred_id", "confirm_date", "area_ha", "geometry"])
    ref_df = pd.DataFrame(all_ref_rows) if all_ref_rows else pd.DataFrame(columns=["tile_id", "event_id", "biome", "cloud_regime", "onset_date", "area_ha", "geometry"])
    ev_parts = []
    tot_tp, tot_fp, tot_fn = 0, 0, 0
    control_fp_patches = 0
    for out in tile_outputs:
        tid = out["tile_id"]
        sub_p = pred_df[pred_df["tile_id"] == tid]
        sub_r = ref_df[ref_df["tile_id"] == tid]
        if len(sub_r) == 0:
            control_fp_patches += len(sub_p)
            continue
        part_df, part_sum = match_events(
            sub_p,
            sub_r,
            min_iou=0.0,
            min_overlap_frac=0.0,
            max_centroid_dist_m=100.0,
            max_latency_days=365,
        )
        ev_parts.append(part_df)
        tot_tp += part_sum["tp"]
        tot_fp += part_sum["fp"]
        tot_fn += part_sum["fn"]

    ev_df = pd.concat(ev_parts, ignore_index=True) if ev_parts else pd.DataFrame(columns=["tile_id", "detected", "detection_doy_2023"])
    ev_prec = tot_tp / (tot_tp + tot_fp) if (tot_tp + tot_fp) > 0 else 0.0
    ev_rec = tot_tp / (tot_tp + tot_fn) if (tot_tp + tot_fn) > 0 else 0.0
    ev_f1 = 2 * ev_prec * ev_rec / (ev_prec + ev_rec) if (ev_prec + ev_rec) > 0 else 0.0
    ev_summary = {
        "tp": tot_tp,
        "fp": tot_fp,
        "fn": tot_fn,
        "precision": round(ev_prec, 4),
        "recall": round(ev_rec, 4),
        "f1": round(ev_f1, 4),
        "control_fp_patches": control_fp_patches,
    }
    ci = cluster_bootstrap_ci(ev_df, cluster_col="tile_id", n_boot=2000, seed=42) if len(ev_df) > 0 else {}

    peak_ram_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1024 * 1024)
    emp_radar_pct = round(100.0 * total_radar_div_px / max(total_conf_px, 1), 1)

    pd.DataFrame(tile_summary_rows).to_csv(REPO_ROOT / "audit/real_event_validation_ledger.csv", index=False)
    pd.DataFrame(runtime_rows).to_csv(REPO_ROOT / "audit/real_operational_feasibility.csv", index=False)
    _, sens_df = export_event_match_ledger(
        pred_df,
        ref_df,
        str(REPO_ROOT / "audit/real_event_matches.csv"),
        str(REPO_ROOT / "audit/real_event_matching_sensitivity.csv"),
        str(REPO_ROOT / "audit/real_event_predictions.csv"),
    )
    (REPO_ROOT / "audit/real_event_validation_summary.json").write_text(json.dumps({
        "event_matching_summary": ev_summary,
        "cluster_bootstrap_95ci": ci,
        "matching_sensitivity": sens_df.to_dict(orient="records"),
        "s2_cloud_prob_summary": {
            "n_opt_cldprb_assets": n_opt_cldprb_assets,
            "n_opt_scl_surrogate": n_opt_scl_surrogate,
        },
        "s1_incidence_angle_summary": {
            "n_scenes_total": n_scenes_total,
            "n_scenes_default_38deg": n_scenes_default_38deg,
        },
        "empirical_radar_dividend_pct": emp_radar_pct,
        "peak_rss_mb": round(peak_ram_mb, 1),
    }, indent=2))

    print("\n=== REAL-DATA VALIDATION COMPLETE ===")
    print("Ablation M1-M6:\n", pd.DataFrame(ablation_rows).to_string(index=False))
    print("\nPaired Significance:\n", sig_df.to_string(index=False))
    print("\nEvent Summary:", ev_summary)
    print("Cluster Bootstrap 95% CI:", ci)
    print(f"Empirical Radar Dividend: {emp_radar_pct}% | Peak RSS: {peak_ram_mb:.1f} MB")


if __name__ == "__main__":
    main()
