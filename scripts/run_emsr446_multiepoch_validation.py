#!/usr/bin/env python3
"""Unseen slow-draining alluvial flood validation on EMSR446_AOI01 (Lake Kyoga, Uganda, 2020).

Guards against all three methodological landmines:
1. Pre-event SAR baseline contamination (persistent 10-month flood since Sept 2019):
   Evaluates BOTH standard rolling 12-day Orbit 50 baseline AND fixed dry-season 2019-05-10 Orbit 50 baseline.
2. Label-blind tile centering:
   Centers the 15.36 km x 15.36 km (1536x1536, 10 m, EPSG:32636) tile strictly on the
   geometric centroid of the common areaOfInterestA intersection (MONIT01 ∩ MONIT02 ∩ MONIT07),
   without inspecting observedEventA.
3. Sentinel-2 circularity on Epoch 2 (MONIT02 uses 2020-08-07 S2 inside causal window):
   Runs BOTH fused (S1+S2) and SAR-only (S2 ablated) configurations, and logs causal S2
   timestamps to verify Epoch 3's +4.5 h post-S1 S2 scene (2020-09-01T07:56Z) is excluded.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import os
import sys
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
import shapefile
from pyproj import Transformer
from rasterio.features import rasterize, shapes
from rasterio.transform import from_bounds
from rasterio.warp import Resampling, transform_geom
from scipy import ndimage as ndi
from shapely.geometry import box, mapping, shape
from shapely.ops import transform, unary_union

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from earth_one.tracking_association import AssociationParams, Epoch, link_epochs  # noqa: E402
import evaluate_track_accuracy as eta  # noqa: E402

BASE = ROOT / "data" / "multiepoch_flood" / "uganda_kyoga_2020"
OUT_ROOT = ROOT / "results" / "multiepoch_emsr446"

CEMS_BASE = "https://cems-mapping-website.s3.eu-west-1.amazonaws.com/static/activations/EMSR446/"
EPOCHS = [
    {
        "epoch_id": "E1",
        "date": "2020-07-27",
        "cems_zip": "EMSR446_AOI01_DEL_MONIT01_r1_RTP01_v2_vector.zip",
        "cems_sensor": "SPOT-6/7 (6.0 m)",
        "cems_utc": "2020-07-27T07:58:26Z",
        "s1_post_id": "S1B_IW_GRDH_1SDV_20200727T032718_20200727T032743_022651_02AFE0_rtc",
        "s1_rolling_pre_id": "S1B_IW_GRDH_1SDV_20200715T032717_20200715T032742_022476_02AA8B_rtc",
    },
    {
        "epoch_id": "E2",
        "date": "2020-08-08",
        "cems_zip": "EMSR446_AOI01_DEL_MONIT02_r1_VECTORS_v1_vector.zip",
        "cems_sensor": "Sentinel-2 (10.0 m)",
        "cems_utc": "2020-08-07T07:56:21Z",
        "s1_post_id": "S1B_IW_GRDH_1SDV_20200808T032719_20200808T032744_022826_02B52B_rtc",
        "s1_rolling_pre_id": "S1B_IW_GRDH_1SDV_20200727T032718_20200727T032743_022651_02AFE0_rtc",
    },
    {
        "epoch_id": "E3",
        "date": "2020-09-01",
        "cems_zip": "EMSR446_AOI01_DEL_MONIT07_r1_RTP01_v1_vector.zip",
        "cems_sensor": "Sentinel-2 (10.0 m)",
        "cems_utc": "2020-09-01T07:56:09Z",
        "s1_post_id": "S1B_IW_GRDH_1SDV_20200901T032720_20200901T032745_023176_02C01B_rtc",
        "s1_rolling_pre_id": "S1B_IW_GRDH_1SDV_20200820T032719_20200820T032744_023001_02BA9D_rtc",
    },
]
DRY_SEASON_PRE_ID = "S1B_IW_GRDH_1SDV_20190510T032707_20190510T032732_016176_01E701_rtc"
CRS = "EPSG:32636"
SIZE = 1536
RES_M = 10.0


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_ex():
    spec = importlib.util.spec_from_file_location("extract_stacks", ROOT / "scripts" / "extract_real_eo_validation_stacks.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["extract_stacks"] = mod
    spec.loader.exec_module(mod)
    return mod


def _download_and_extract_cems() -> dict[str, Path]:
    vec_dir = BASE / "cems_vectors"
    vec_dir.mkdir(parents=True, exist_ok=True)
    dirs = {}
    for ep in EPOCHS:
        zname = ep["cems_zip"]
        zpath = vec_dir / zname
        if not zpath.exists():
            print(f"Downloading {zname}...")
            data = urllib.request.urlopen(CEMS_BASE + zname, timeout=60).read()
            zpath.write_bytes(data)
        edir = vec_dir / ep["date"]
        if not edir.exists():
            edir.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(zpath) as zf:
                zf.extractall(edir)
        dirs[ep["date"]] = edir
    return dirs


def _find_shp(edir: Path, token: str) -> Path | None:
    matches = [p for p in edir.rglob("*.shp") if token in p.name.lower()]
    return matches[0] if matches else None


def _read_utm_geom(shp_path: Path, tr: Transformer, filter_fn=None):
    sf = shapefile.Reader(str(shp_path))
    fields = [f[0] for f in sf.fields[1:]]
    geoms = []
    for sr in sf.shapeRecords():
        rec = dict(zip(fields, sr.record))
        if filter_fn is not None and not filter_fn(rec):
            continue
        g = transform(tr.transform, shape(sr.shape.__geo_interface__))
        if not g.is_empty:
            geoms.append(g)
    return unary_union(geoms) if geoms else None


def _build_label_blind_grid(cems_dirs: dict[str, Path]) -> dict:
    tr = Transformer.from_crs("EPSG:4326", CRS, always_xy=True)
    aoi_geoms = []
    for ep in EPOCHS:
        p = _find_shp(cems_dirs[ep["date"]], "areaofinteresta") or _find_shp(cems_dirs[ep["date"]], "area_of_interest_a")
        g = _read_utm_geom(p, tr)
        aoi_geoms.append(g)
    common_aoi = aoi_geoms[0]
    for g in aoi_geoms[1:]:
        common_aoi = common_aoi.intersection(g)
    cen = common_aoi.centroid
    cx = round(cen.x / RES_M) * RES_M
    cy = round(cen.y / RES_M) * RES_M
    half = (SIZE * RES_M) / 2.0
    bounds = [cx - half, cy - half, cx + half, cy + half]
    tr_inv = Transformer.from_crs(CRS, "EPSG:4326", always_xy=True)
    w, s = tr_inv.transform(bounds[0], bounds[1])
    e, n = tr_inv.transform(bounds[2], bounds[3])
    grid = {
        "crs": CRS,
        "size": SIZE,
        "res_m": RES_M,
        "bounds_m": bounds,
        "bbox_wgs84": [w, s, e, n],
        "centroid_utm": [cx, cy],
        "common_aoi_area_km2": round(common_aoi.area / 1e6, 2),
        "centering_rule": "Label-blind geometric centroid of common areaOfInterestA (MONIT01 ∩ MONIT02 ∩ MONIT07)",
    }
    (BASE / "grid.json").write_text(json.dumps(grid, indent=2))
    print(f"Label-blind grid: centroid=({cx:.1f}, {cy:.1f}) {CRS}, bounds={bounds}, common_aoi={grid['common_aoi_area_km2']} km2")
    return grid


def _build_cems_references(cems_dirs: dict[str, Path], grid: dict) -> None:
    ref_root = BASE / "reference_masks"
    ref_root.mkdir(parents=True, exist_ok=True)
    tr = Transformer.from_crs("EPSG:4326", CRS, always_xy=True)
    tf = from_bounds(*grid["bounds_m"], SIZE, SIZE)
    tile_poly = box(*grid["bounds_m"])
    per_epoch_feats = {}

    for ep in EPOCHS:
        d = ep["date"]
        edir = cems_dirs[d]
        out_dir = ref_root / d
        out_dir.mkdir(parents=True, exist_ok=True)

        aoi_shp = _find_shp(edir, "areaofinteresta") or _find_shp(edir, "area_of_interest_a")
        obs_shp = _find_shp(edir, "observedeventa") or _find_shp(edir, "observed_event_a")
        fp_shp = _find_shp(edir, "imagefootprinta") or _find_shp(edir, "image_footprint_a")

        aoi_geom = _read_utm_geom(aoi_shp, tr)
        valid_geom = aoi_geom.intersection(tile_poly)
        if fp_shp is not None:
            analysed_geom = _read_utm_geom(
                fp_shp,
                tr,
                lambda r: "not analysed" not in str(r.get("obj_type") or r.get("OBJ_TYPE") or "").lower(),
            )
            if analysed_geom is not None:
                valid_geom = valid_geom.intersection(analysed_geom)

        flood_geom = _read_utm_geom(obs_shp, tr)
        if flood_geom is not None:
            flood_geom = flood_geom.intersection(valid_geom)

        valid_mask = rasterize([(valid_geom, 1)], out_shape=(SIZE, SIZE), transform=tf, fill=0, dtype=np.uint8)
        flood_mask = (
            rasterize([(flood_geom, 1)], out_shape=(SIZE, SIZE), transform=tf, fill=0, dtype=np.uint8)
            if flood_geom is not None and not flood_geom.is_empty
            else np.zeros((SIZE, SIZE), dtype=np.uint8)
        )
        ref_mask = np.where(valid_mask == 1, np.where(flood_mask == 1, 1, 0), 255).astype(np.uint8)
        np.savez_compressed(
            out_dir / "reference_mask.npz",
            ref_mask=ref_mask,
            crs=np.array(CRS),
            utm_bounds_m=np.array(grid["bounds_m"], dtype=np.float64),
            pixel_resolution_m=np.array(RES_M, dtype=np.float64),
        )

        # Extract connected reference flood objects (>= 50 px, matching evaluate_track_accuracy.py)
        lbl, n_comp = ndi.label(ref_mask == 1, structure=np.ones((3, 3), dtype=int))
        counts = np.bincount(lbl.ravel())
        feats = []
        keep_idx = 0
        for cid in range(1, n_comp + 1):
            if counts[cid] < 50:
                continue
            keep_idx += 1
            oid = f"ref_{d}_{keep_idx:04d}"
            polys = [shape(g) for g, v in shapes((lbl == cid).astype(np.uint8), mask=(lbl == cid), transform=tf) if v == 1]
            geom = unary_union(polys)
            feats.append({
                "type": "Feature",
                "geometry": mapping(geom),
                "properties": {"object_id": oid, "date": d, "area_m2": float(counts[cid] * RES_M * RES_M)},
            })
        (out_dir / "reference_objects.geojson").write_text(json.dumps({
            "type": "FeatureCollection",
            "crs": {"type": "name", "properties": {"name": CRS}},
            "features": feats,
        }))
        per_epoch_feats[d] = feats
        n_valid = int((ref_mask != 255).sum())
        n_flood = int((ref_mask == 1).sum())
        print(f"Ref {d} ({ep['cems_sensor']}): valid_px={n_valid}, flood_px={n_flood} ({100*n_flood/max(n_valid,1):.2f}%), objects(>=50px)={len(feats)}")

    # Link reference objects across epochs using spatial overlap / proximity to form reference_lineage.json
    ref_epochs = [
        Epoch(ep["date"], True, {f["properties"]["object_id"]: shape(f["geometry"]) for f in per_epoch_feats[ep["date"]]})
        for ep in EPOCHS
    ]
    ref_lineage = link_epochs(ref_epochs, AssociationParams())
    ref_lineage["schema"] = "earth_one_reference_lineage_v1"
    ref_lineage["note"] = "Constructed from sequential official CEMS DEL_MONIT01/02/07 observedEventA polygons."
    (ref_root / "reference_lineage.json").write_text(json.dumps(ref_lineage, indent=2))
    print(f"Reference lineage tracks: {len(ref_lineage['tracks'])}")


def _items_by_id(ex, collection: str, ids: list[str]):
    resp = ex.SESSION.post(ex.STAC_SEARCH_URL, json={"collections": [collection], "ids": ids, "limit": len(ids) + 5}, timeout=60)
    resp.raise_for_status()
    feats = resp.json().get("features", [])
    if len(feats) != len(ids):
        raise RuntimeError(f"Expected {len(ids)} items, got {len(feats)} for {ids}")
    return feats


def _run_config(ex, grid: dict, cfg_global, raw_cfg: dict, run_name: str, baseline_mode: str, sar_only: bool) -> Path:
    pred_root = BASE / "predictions" / run_name
    out_dir = OUT_ROOT / run_name
    out_dir.mkdir(parents=True, exist_ok=True)
    tf = from_bounds(*grid["bounds_m"], SIZE, SIZE)
    bbox = grid["bbox_wgs84"]
    tile_poly = shape(transform_geom(CRS, "EPSG:4326", mapping(box(*grid["bounds_m"]))))
    search_bbox = [bbox[0] - 0.02, bbox[1] - 0.02, bbox[2] + 0.02, bbox[3] + 0.02]

    obs_cfg = raw_cfg["observability"]
    temp_cfg = raw_cfg["temporal_matching"]
    det_th = float(cfg_global.default_detection_threshold)
    obs_th = float(obs_cfg["resolvable_threshold_O"])

    # Static terrain & permanent water (shared across epochs)
    dem_items = ex.search_stac("cop-dem-glo-30", search_bbox, limit=12)
    elev_raw = ex.mosaic_reproject(dem_items, "data", (SIZE, SIZE), tf, CRS, resampling=Resampling.bilinear)
    slope, dem_valid = ex.compute_utm_slope_deg(elev_raw, pixel_res_m=RES_M)
    elev = np.where(dem_valid, elev_raw, float(np.nanmedian(elev_raw)) if dem_valid.any() else np.nan).astype(np.float32)

    jrc_items = ex.search_stac("jrc-gsw", search_bbox, limit=8)
    jrc_raw = ex.mosaic_reproject(jrc_items, "occurrence", (SIZE, SIZE), tf, CRS, resampling=Resampling.nearest)
    jrc_valid = np.isfinite(jrc_raw) & (jrc_raw >= 0) & (jrc_raw <= 100)
    jrc = np.where(jrc_valid, jrc_raw / 100.0, 0.0).astype(np.float32)

    cen_lon, cen_lat = 0.5 * (bbox[0] + bbox[2]), 0.5 * (bbox[1] + bbox[3])
    regime = ex.classify_biophysical_regime(jrc, elev, slope, centroid_lat=cen_lat, centroid_lon=cen_lon)
    cfg_r = regime.recommended_config
    cfg_r.sar_input_units = cfg_global.sar_input_units
    cfg_r.pixel_resolution_m = RES_M

    track_epochs = []
    polys_by_date = {}
    metas = {}

    for ep in EPOCHS:
        d = ep["date"]
        ep_dir = pred_root / d
        ep_dir.mkdir(parents=True, exist_ok=True)
        if (ep_dir / "meta.json").exists() and (ep_dir / "event_polygons.geojson").exists():
            meta = json.loads((ep_dir / "meta.json").read_text())
            gj = json.loads((ep_dir / "event_polygons.geojson").read_text())
            geoms = {f"{d}:{f['properties']['event_id']}": shape(f["geometry"]) for f in gj["features"]}
            metas[d] = meta
            polys_by_date[d] = geoms
            track_epochs.append(Epoch(d, meta["epoch_observed"], geoms))
            print(f"[{run_name}] {d}: [CACHED] resolvable={meta['resolvable_fraction']*100:.2f}%, pred_flood_px={meta['pred_flood_px']}, objs={meta['pred_objects']}")
            continue
        pre_id = DRY_SEASON_PRE_ID if baseline_mode == "dry_season_2019" else ep["s1_rolling_pre_id"]

        post_grp = _items_by_id(ex, "sentinel-1-rtc", [ep["s1_post_id"]])
        pre_grp = _items_by_id(ex, "sentinel-1-rtc", [pre_id])
        s1_dt = post_grp[0]["properties"]["datetime"]

        vv_b = ex.mosaic_reproject(pre_grp, "vv", (SIZE, SIZE), tf, CRS, valid_positive_only=True)
        vv_a = ex.mosaic_reproject(post_grp, "vv", (SIZE, SIZE), tf, CRS, valid_positive_only=True)
        vh_b = ex.mosaic_reproject(pre_grp, "vh", (SIZE, SIZE), tf, CRS, valid_positive_only=True)
        vh_a = ex.mosaic_reproject(post_grp, "vh", (SIZE, SIZE), tf, CRS, valid_positive_only=True)
        vh_bi = vh_b if np.isfinite(vh_b).any() else None
        vh_ai = vh_a if np.isfinite(vh_a).any() else None

        sar_g, sar_vg = ex.compute_sar_water_evidence(vv_b, vv_a, vh_bi, vh_ai, config=cfg_global)
        sar_r, sar_vr = ex.compute_sar_water_evidence(vv_b, vv_a, vh_bi, vh_ai, config=cfg_r)

        opt_g = opt_r = None
        opt_valid = np.zeros((SIZE, SIZE), bool)
        s2_clear = 0.0
        s2_ids = []
        s1s2_gap = None
        if not sar_only:
            s2_grp, s1s2_gap = ex.select_best_s2_group(
                bbox, s1_dt, lookback_days=float(temp_cfg.get("s2_causal_lookback_days_max", 8.0)), tile_poly=tile_poly
            )
            if s2_grp:
                s2_ids = [f["id"] for f in s2_grp]
                try:
                    b03 = ex.mosaic_reproject(s2_grp, "B03", (SIZE, SIZE), tf, CRS, resampling=Resampling.bilinear) / 1e4
                    b08 = ex.mosaic_reproject(s2_grp, "B08", (SIZE, SIZE), tf, CRS, resampling=Resampling.bilinear) / 1e4
                    b11 = ex.mosaic_reproject(s2_grp, "B11", (SIZE, SIZE), tf, CRS, resampling=Resampling.bilinear) / 1e4
                    scl_raw = ex.mosaic_reproject(s2_grp, "SCL", (SIZE, SIZE), tf, CRS, resampling=Resampling.nearest)
                    scl = np.where(np.isfinite(scl_raw), scl_raw, 0).astype(np.int32)
                    opt_g, ov = ex.compute_optical_water_evidence(b03, b08, b11, scl_mask=scl, config=cfg_global)
                    opt_r, _ = ex.compute_optical_water_evidence(b03, b08, b11, scl_mask=scl, config=cfg_r)
                    s2_clear = float(np.mean(ov))
                    if ov.any():
                        opt_valid = ov
                    else:
                        opt_g = opt_r = None
                except Exception as exc:
                    print(f"[{run_name} {d}] S2 failed ({exc}), using SAR-only fallback")
                    opt_g = opt_r = None

        rain = ex.fetch_live_era5_rainfall(cen_lat, cen_lon, s1_dt, antecedent_hours=int(temp_cfg.get("era5_antecedent_hours", 72)))
        rs_g = ex.compute_rainfall_context(rain["p72h_mm"], rain["z_rain"], rain["hours_since_peak"], config=cfg_global)
        rs_r = ex.compute_rainfall_context(rain["p72h_mm"], rain["z_rain"], rain["hours_since_peak"], config=cfg_r)

        nov_g = np.where(jrc_valid, np.clip(1.0 - jrc / cfg_global.permanent_water_max_freq, 0, 1), 1.0).astype(np.float32)
        nov_r = np.where(jrc_valid, np.clip(1.0 - jrc / cfg_r.permanent_water_max_freq, 0, 1), 1.0).astype(np.float32)
        if regime.regime == "COASTAL_ESTUARINE_TIDAL":
            m_int, _ = ex.compute_intertidal_suppression_mask(jrc, elev, slope, min_multiplier_floor=float(obs_cfg["intertidal_floor"]))
            nov_r = (nov_r * m_int).astype(np.float32)
        tg, tvg = ex.compute_terrain_plausibility(slope, elev, config=cfg_global)
        tr_p, tvr = ex.compute_terrain_plausibility(slope, elev, config=cfg_r)
        tvg &= dem_valid
        tvr &= dem_valid

        ov_arg = opt_valid if opt_g is not None else None
        det_g = ex.fuse_flood_evidence(
            sar_evidence=sar_g, sar_valid=sar_vg, optical_evidence=opt_g, optical_valid=ov_arg,
            novelty_evidence=nov_g, novelty_valid=jrc_valid, terrain_plausibility=tg,
            terrain_valid=tvg, rainfall_score=rs_g, config=cfg_global,
        )
        ov_arg_r = opt_valid if opt_r is not None else None
        det_r = ex.fuse_flood_evidence(
            sar_evidence=sar_r, sar_valid=sar_vr, optical_evidence=opt_r, optical_valid=ov_arg_r,
            novelty_evidence=nov_r, novelty_valid=jrc_valid, terrain_plausibility=tr_p,
            terrain_valid=tvr, rainfall_score=rs_r, config=cfg_r,
        )
        C = regime.confidence if regime.regime != "MIXED_UNCERTAIN" else 0.0
        cand = np.round(((1 - C) * det_g.flood_score + C * det_r.flood_score), 4).astype(np.float32)

        eo_valid = (sar_vg | opt_valid) & dem_valid
        obs_full, _ = ex.compute_observability_component_arrays(
            valid_mask=eo_valid, slope_deg=slope, elevation_m=elev, jrc_occurrence=jrc, pixel_resolution_m=RES_M,
            slope_max_deg=float(obs_cfg["slope_max_deg"]), relief_max_m=float(obs_cfg["relief_max_m"]),
        )
        obs_q = np.round(obs_full, 4).astype(np.float32)
        res_m = (obs_q >= obs_th) & eo_valid
        flood_m = res_m & (cand >= det_th)
        if flood_m.any():
            flood_m = ndi.binary_opening(flood_m, structure=np.ones((2, 2), bool)) & res_m
        tri = np.full((SIZE, SIZE), 2, dtype=np.uint8)
        tri[res_m & ~flood_m] = 0
        tri[flood_m] = 1
        obs_full = obs_q
        valid_mask = eo_valid

        np.savez_compressed(
            ep_dir / "prediction.npz",
            candidate_score=cand,
            obs_full=obs_full,
            tri_state=tri,
            valid_mask=valid_mask.astype(np.uint8),
            crs=np.array(CRS),
            utm_bounds_m=np.array(grid["bounds_m"], dtype=np.float64),
            pixel_resolution_m=np.array(RES_M, dtype=np.float64),
        )

        lbl, n_comp = ndi.label(tri == 1, structure=np.ones((3, 3), dtype=int))
        counts = np.bincount(lbl.ravel())
        feats = []
        geoms = {}
        keep = 0
        for cid in range(1, n_comp + 1):
            if counts[cid] < 50:
                continue
            keep += 1
            eid = f"ev_{keep:04d}"
            polys = [shape(g) for g, v in shapes((lbl == cid).astype(np.uint8), mask=(lbl == cid), transform=tf) if v == 1]
            geom = unary_union(polys)
            pid = f"{d}:{eid}"
            geoms[pid] = geom
            feats.append({
                "type": "Feature",
                "geometry": mapping(geom),
                "properties": {"event_id": eid, "date": d, "area_m2": float(counts[cid] * RES_M * RES_M), "mean_score": float(np.nanmean(cand[lbl == cid]))},
            })
        (ep_dir / "event_polygons.geojson").write_text(json.dumps({
            "type": "FeatureCollection",
            "crs": {"type": "name", "properties": {"name": CRS}},
            "features": feats,
        }))

        meta = {
            "date": d,
            "run_name": run_name,
            "baseline_mode": baseline_mode,
            "sar_only": sar_only,
            "s1_post_id": ep["s1_post_id"],
            "s1_pre_id": pre_id,
            "s1_datetime": s1_dt,
            "s2_causal_ids": s2_ids,
            "s1_s2_gap_hours": s1s2_gap,
            "s2_clear_frac": s2_clear,
            "regime": regime.regime,
            "regime_confidence": float(C),
            "resolvable_fraction": float((tri != 2).mean()),
            "pred_flood_px": int((tri == 1).sum()),
            "pred_objects": len(feats),
            "epoch_observed": float(valid_mask.mean()) >= 0.90,
        }
        (ep_dir / "meta.json").write_text(json.dumps(meta, indent=2))
        metas[d] = meta
        polys_by_date[d] = geoms
        track_epochs.append(Epoch(d, meta["epoch_observed"], geoms))
        print(f"[{run_name}] {d}: resolvable={meta['resolvable_fraction']*100:.2f}%, pred_flood_px={meta['pred_flood_px']}, objs={len(feats)}, s2_ids={s2_ids}, s1s2_gap={s1s2_gap}")

    # Link tracks
    lineage = link_epochs(track_epochs, AssociationParams())
    track_feats = []
    for tid, t in lineage["tracks"].items():
        for h in t["history"]:
            track_feats.append({
                "type": "Feature",
                "geometry": mapping(polys_by_date[h["date"]][h["polygon_id"]]),
                "properties": {"track_id": tid, "date": h["date"], "polygon_id": h["polygon_id"], "area_m2": h["area_m2"], "track_state_final": t["state"]},
            })
    tracks_gj = out_dir / "prediction_tracks.geojson"
    lineage_js = out_dir / "track_lineage.json"
    prov_js = out_dir / "provenance_manifest.json"
    tracks_gj.write_text(json.dumps({"type": "FeatureCollection", "crs": {"type": "name", "properties": {"name": CRS}}, "features": track_feats}))
    lineage_js.write_text(json.dumps(lineage, indent=2))
    prov_js.write_text(json.dumps({
        "schema": "earth_one_multiepoch_provenance_v1",
        "tracker_version": lineage["tracker_version"],
        "epochs": [{"date": ep["date"], "observed": metas[ep["date"]]["epoch_observed"]} for ep in EPOCHS],
        "outputs_sha256": {
            "prediction_tracks.geojson": _sha256(tracks_gj),
            "track_lineage.json": _sha256(lineage_js),
        },
    }, indent=2))

    # Evaluate against CEMS reference using frozen evaluate_track_accuracy.py
    summary = eta.evaluate_against_reference(
        prov_path=prov_js,
        pred_tracks_path=tracks_gj,
        pred_dir=pred_root,
        ref_dir=BASE / "reference_masks",
        out_dir=out_dir,
        grid_path=BASE / "grid.json",
    )
    (out_dir / "run_summary.json").write_text(json.dumps({
        "run_name": run_name,
        "baseline_mode": baseline_mode,
        "sar_only": sar_only,
        "epochs": metas,
        "evaluator_summary": summary,
    }, indent=2))
    return out_dir


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-cems", action="store_true")
    args = ap.parse_args()

    BASE.mkdir(parents=True, exist_ok=True)
    OUT_ROOT.mkdir(parents=True, exist_ok=True)

    cems_dirs = _download_and_extract_cems()
    grid = _build_label_blind_grid(cems_dirs)
    if not args.skip_cems:
        _build_cems_references(cems_dirs, grid)

    ex = _load_ex()
    cfg_global, raw_cfg, _ = ex.load_operative_flood_config()

    configs = [
        ("rolling_12d_fused", "rolling_12d", False),
        ("rolling_12d_sar_only", "rolling_12d", True),
        ("dry_season_2019_fused", "dry_season_2019", False),
        ("dry_season_2019_sar_only", "dry_season_2019", True),
    ]
    for run_name, b_mode, sar_only in configs:
        _run_config(ex, grid, cfg_global, raw_cfg, run_name, b_mode, sar_only)

    print("Completed all 4 EMSR446 sensitivity configurations.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
