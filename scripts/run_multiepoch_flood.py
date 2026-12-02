#!/usr/bin/env python3
"""Run the FROZEN Earth One Flood operative configuration independently at every epoch of the
multi-epoch Pakistan Indus experiment, on one fixed 10 m UTM grid and one fixed baseline scene.

Reads  data/multiepoch_flood/pakistan_indus_2022/scene_inventory.csv  (acquire_multiepoch_scenes.py)
Writes data/multiepoch_flood/pakistan_indus_2022/predictions/<date>/
          prediction.npz   candidate_score, obs_full, tri_state, valid_mask (+ grid metadata)
          event_polygons.geojson   FLOOD components (UTM CRS, area_m2, mean_score)
          meta.json        scene ids, config sha256, grid, observed flag, checksums

No reference labels are read. Thresholds come only from operative_config.json (v2.3.1).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from rasterio.features import shapes
from rasterio.transform import from_bounds
from rasterio.warp import Resampling, transform_geom
from scipy import ndimage as ndi
from shapely.geometry import box, mapping, shape

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "data" / "multiepoch_flood" / "pakistan_indus_2022"
MIN_OBSERVED_FRACTION = 0.90  # epoch counts as OBSERVED only if >= 90% of tile has valid EO


def _load_ex():
    spec = importlib.util.spec_from_file_location("extract_stacks", ROOT / "scripts" / "extract_real_eo_validation_stacks.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["extract_stacks"] = mod
    spec.loader.exec_module(mod)
    return mod


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def _items_by_id(ex, collection, ids, bbox):
    payload = {"collections": [collection], "ids": ids, "limit": len(ids) + 5}
    resp = ex.SESSION.post(ex.STAC_SEARCH_URL, json=payload, timeout=60)
    resp.raise_for_status()
    feats = resp.json().get("features", [])
    if len(feats) != len(ids):
        raise RuntimeError(f"Expected {len(ids)} {collection} items, got {len(feats)}: {ids}")
    return feats


def run_epoch(ex, row, grid, cfg_global, raw_cfg, cfg_sha, min_polygon_px, force):
    date = row["target_date"]
    out_dir = BASE / "predictions" / date
    if (out_dir / "meta.json").exists() and not force:
        print(f"[CACHED] {date}")
        return json.loads((out_dir / "meta.json").read_text())
    out_dir.mkdir(parents=True, exist_ok=True)

    size, res, crs = grid["size"], grid["res_m"], grid["crs"]
    bounds = grid["bounds_m"]
    dst_tf = from_bounds(*bounds, size, size)
    bbox = grid["bbox_wgs84"]
    tile = shape(transform_geom(crs, "EPSG:4326", mapping(box(*bounds))))
    search_bbox = [bbox[0] - 0.02, bbox[1] - 0.02, bbox[2] + 0.02, bbox[3] + 0.02]
    obs_cfg = raw_cfg["observability"]
    temp_cfg = raw_cfg["temporal_matching"]
    det_th = float(cfg_global.default_detection_threshold)
    obs_th = float(obs_cfg["resolvable_threshold_O"])

    post_grp = _items_by_id(ex, "sentinel-1-rtc", row["item_ids"].split(";"), bbox)
    pre_grp = _items_by_id(ex, "sentinel-1-rtc", row["baseline_item_ids"].split(";"), bbox)
    s1_dt = post_grp[0]["properties"]["datetime"]

    vv_b = ex.mosaic_reproject(pre_grp, "vv", (size, size), dst_tf, crs, valid_positive_only=True)
    vv_a = ex.mosaic_reproject(post_grp, "vv", (size, size), dst_tf, crs, valid_positive_only=True)
    vh_b = ex.mosaic_reproject(pre_grp, "vh", (size, size), dst_tf, crs, valid_positive_only=True)
    vh_a = ex.mosaic_reproject(post_grp, "vh", (size, size), dst_tf, crs, valid_positive_only=True)

    dem_items = ex.search_stac("cop-dem-glo-30", search_bbox, limit=12)
    elev_raw = ex.mosaic_reproject(dem_items, "data", (size, size), dst_tf, crs, resampling=Resampling.bilinear)
    slope, dem_valid = ex.compute_utm_slope_deg(elev_raw, pixel_res_m=res)
    elev = np.where(dem_valid, elev_raw, float(np.nanmedian(elev_raw)) if dem_valid.any() else np.nan).astype(np.float32)
    jrc_items = ex.search_stac("jrc-gsw", search_bbox, limit=8)
    jrc_raw = ex.mosaic_reproject(jrc_items, "occurrence", (size, size), dst_tf, crs, resampling=Resampling.nearest)
    jrc_valid = np.isfinite(jrc_raw) & (jrc_raw >= 0) & (jrc_raw <= 100)
    jrc = np.where(jrc_valid, jrc_raw / 100.0, 0.0).astype(np.float32)

    cen_lon, cen_lat = 0.5 * (bbox[0] + bbox[2]), 0.5 * (bbox[1] + bbox[3])
    regime = ex.classify_biophysical_regime(jrc, elev, slope, centroid_lat=cen_lat, centroid_lon=cen_lon)
    cfg_r = regime.recommended_config
    cfg_r.sar_input_units = cfg_global.sar_input_units
    cfg_r.pixel_resolution_m = res

    vh_bi = vh_b if np.isfinite(vh_b).any() else None
    vh_ai = vh_a if np.isfinite(vh_a).any() else None
    sar_g, sar_vg = ex.compute_sar_water_evidence(vv_b, vv_a, vh_bi, vh_ai, config=cfg_global)
    sar_r, sar_vr = ex.compute_sar_water_evidence(vv_b, vv_a, vh_bi, vh_ai, config=cfg_r)

    s2_grp, s1s2_gap = ex.select_best_s2_group(bbox, s1_dt, lookback_days=float(temp_cfg.get("s2_causal_lookback_days_max", 8.0)), tile_poly=tile)
    opt_g = opt_r = None
    opt_valid = np.zeros((size, size), bool)
    s2_clear = 0.0
    if s2_grp:
        try:
            b03 = ex.mosaic_reproject(s2_grp, "B03", (size, size), dst_tf, crs, resampling=Resampling.bilinear) / 1e4
            b08 = ex.mosaic_reproject(s2_grp, "B08", (size, size), dst_tf, crs, resampling=Resampling.bilinear) / 1e4
            b11 = ex.mosaic_reproject(s2_grp, "B11", (size, size), dst_tf, crs, resampling=Resampling.bilinear) / 1e4
            scl_raw = ex.mosaic_reproject(s2_grp, "SCL", (size, size), dst_tf, crs, resampling=Resampling.nearest)
            scl = np.where(np.isfinite(scl_raw), scl_raw, 0).astype(np.int32)
            opt_g, ov = ex.compute_optical_water_evidence(b03, b08, b11, scl_mask=scl, config=cfg_global)
            opt_r, _ = ex.compute_optical_water_evidence(b03, b08, b11, scl_mask=scl, config=cfg_r)
            s2_clear = float(np.mean(ov))
            if ov.any():
                opt_valid = ov
            else:
                opt_g = opt_r = None
        except Exception as exc:  # fall back to SAR-only, recorded in meta
            print(f"  [WARN] {date} S2 fallback to SAR ({exc})", flush=True)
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
    tr, tvr = ex.compute_terrain_plausibility(slope, elev, config=cfg_r)
    tvg &= dem_valid
    tvr &= dem_valid

    ov_arg = opt_valid if opt_g is not None else None
    det_g = ex.fuse_flood_evidence(sar_evidence=sar_g, sar_valid=sar_vg, optical_evidence=opt_g, optical_valid=ov_arg,
                                   novelty_evidence=nov_g, novelty_valid=jrc_valid, terrain_plausibility=tg,
                                   terrain_valid=tvg, rainfall_score=rs_g, config=cfg_global)
    ov_arg_r = opt_valid if opt_r is not None else None
    det_r = ex.fuse_flood_evidence(sar_evidence=sar_r, sar_valid=sar_vr, optical_evidence=opt_r, optical_valid=ov_arg_r,
                                   novelty_evidence=nov_r, novelty_valid=jrc_valid, terrain_plausibility=tr,
                                   terrain_valid=tvr, rainfall_score=rs_r, config=cfg_r)
    C = regime.confidence if regime.regime != "MIXED_UNCERTAIN" else 0.0
    cand = np.round(((1 - C) * det_g.flood_score + C * det_r.flood_score), 4).astype(np.float32)

    eo_valid = (sar_vg | opt_valid) & dem_valid
    obs_full, _ = ex.compute_observability_component_arrays(
        valid_mask=eo_valid, slope_deg=slope, elevation_m=elev, jrc_occurrence=jrc, pixel_resolution_m=res,
        slope_max_deg=float(obs_cfg["slope_max_deg"]), relief_max_m=float(obs_cfg["relief_max_m"]))
    obs_q = np.round(obs_full, 4).astype(np.float32)

    res_q = (obs_q >= obs_th) & eo_valid
    flood_q = res_q & (cand >= det_th)
    if flood_q.any():
        flood_q = ndi.binary_opening(flood_q, structure=np.ones((2, 2), bool)) & res_q
    tri = np.full((size, size), 2, np.uint8)
    tri[res_q & ~flood_q] = 0
    tri[flood_q] = 1

    # Event polygons (8-connected FLOOD components, UTM metres)
    lab, n = ndi.label(flood_q, structure=np.ones((3, 3), int))
    sizes = ndi.sum(flood_q, lab, index=np.arange(1, n + 1)) if n else []
    keep = np.isin(lab, [i + 1 for i, s in enumerate(sizes) if s >= min_polygon_px])
    feats = []
    for k, (geom, val) in enumerate(shapes(lab.astype(np.int32), mask=keep, transform=dst_tf, connectivity=8), 1):
        m = lab == int(val)
        feats.append({"type": "Feature", "geometry": geom, "properties": {
            "event_id": int(val), "date": date, "area_m2": float(m.sum() * res * res),
            "area_ha": float(m.sum() * res * res / 1e4), "mean_score": float(cand[m].mean())}})
    (out_dir / "event_polygons.geojson").write_text(json.dumps({
        "type": "FeatureCollection", "observation_date": date,
        "crs": {"type": "name", "properties": {"name": crs}}, "features": feats}))

    np.savez_compressed(out_dir / "prediction.npz", candidate_score=cand, obs_full=obs_q, tri_state=tri,
                        valid_mask=eo_valid.astype(np.uint8), utm_crs=np.array(crs),
                        utm_bounds_m=np.array(bounds), pixel_resolution_m=np.array(res, np.float32))
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    except Exception:
        commit = "unknown"
    valid_frac = float(np.mean(eo_valid))
    meta = {
        "epoch_id": row["epoch_id"], "target_date": date, "s1_datetime_utc": s1_dt,
        "s1_relative_orbit": int(row["relative_orbit"]), "s1_orbit_state": row["orbit_state"],
        "s1_item_ids": [g["id"] for g in post_grp], "baseline_item_ids": [g["id"] for g in pre_grp],
        "baseline_datetime_utc": row["baseline_datetime_utc"], "s2_item_ids": [g["id"] for g in s2_grp],
        "s2_clear_fraction": round(s2_clear, 4), "s2_gap_hours": s1s2_gap, "sar_only": opt_g is None,
        "regime": regime.regime, "router_confidence": round(float(C), 4), "rainfall": rain,
        "crs": crs, "grid_bounds_m": bounds, "grid_shape": [size, size], "pixel_res_m": res,
        "operative_config_sha256": cfg_sha, "git_commit": commit,
        "valid_fraction": round(valid_frac, 4), "epoch_observed": bool(valid_frac >= MIN_OBSERVED_FRACTION),
        "resolvable_fraction": round(float(np.mean(res_q)), 4),
        "flood_pixels": int(flood_q.sum()), "flood_area_ha": float(flood_q.sum() * res * res / 1e4),
        "n_event_polygons": len(feats), "min_polygon_px": min_polygon_px,
        "prediction_npz_sha256": _sha(out_dir / "prediction.npz"),
        "event_polygons_sha256": _sha(out_dir / "event_polygons.geojson"),
        "reference_labels_accessed": False,
    }
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2))
    print(f"[OK] {date} orb{meta['s1_relative_orbit']} flood={meta['flood_area_ha']:.0f} ha polys={len(feats)} "
          f"valid={valid_frac:.3f} regime={regime.regime}", flush=True)
    return meta


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--min-polygon-px", type=int, default=50, help="min component size in pixels (50 px = 0.5 ha)")
    ap.add_argument("--only", nargs="+", default=None)
    args = ap.parse_args()

    ex = _load_ex()
    cfg_global, raw_cfg, cfg_sha = ex_cfg = ex.load_operative_flood_config()
    grid = json.loads((BASE / "grid.json").read_text())
    rows = list(csv.DictReader(open(BASE / "scene_inventory.csv", encoding="utf-8")))
    if args.only:
        rows = [r for r in rows if r["target_date"] in set(args.only)]
    metas = [run_epoch(ex, r, grid, cfg_global, raw_cfg, cfg_sha, args.min_polygon_px, args.force) for r in rows]
    print(f"Completed {len(metas)} epochs; reference labels accessed: False")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
