#!/usr/bin/env python3
"""Audit candidate pre-flood Sentinel-1 orbit-78 descending baselines (June–August 2022)
on the fixed Pakistan Indus 10 m UTM grid (EPSG:32642, 1536 x 1536), and run a
baseline-sensitivity comparison (2022-08-06 vs. earliest verified pre-monsoon 2022-06-07)
across the four evaluation epochs (2022-08-18, 2022-08-30, 2022-09-11, 2022-09-23).

Outputs:
  results/multiepoch_tracking/baseline_audit.csv
  results/multiepoch_tracking/baseline_sensitivity.json
"""

from __future__ import annotations

import csv
import importlib.util
import json
import sys
from datetime import timedelta
from pathlib import Path

import numpy as np
from rasterio.transform import from_bounds
from rasterio.warp import Resampling, transform_geom
from scipy import ndimage as ndi
from shapely.geometry import box, mapping, shape

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "data" / "multiepoch_flood" / "pakistan_indus_2022"
OUT = ROOT / "results" / "multiepoch_tracking"

CANDIDATE_DATES = [
    "2022-06-07",
    "2022-06-19",
    "2022-07-01",
    "2022-07-13",
    "2022-07-25",
    "2022-08-06",
]


def _load_ex():
    spec = importlib.util.spec_from_file_location("extract_stacks", ROOT / "scripts" / "extract_real_eo_validation_stacks.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["extract_stacks"] = mod
    spec.loader.exec_module(mod)
    return mod


def _load_run():
    spec = importlib.util.spec_from_file_location("run_me", ROOT / "scripts" / "run_multiepoch_flood.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["run_me"] = mod
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    ex = _load_ex()
    rme = _load_run()
    grid = json.loads((BASE / "grid.json").read_text())
    size, res, crs, bounds, bbox = grid["size"], grid["res_m"], grid["crs"], grid["bounds_m"], grid["bbox_wgs84"]
    dst_tf = from_bounds(*bounds, size, size)
    tile = shape(transform_geom(crs, "EPSG:4326", mapping(box(*bounds))))
    search_bbox = [bbox[0] - 0.02, bbox[1] - 0.02, bbox[2] + 0.02, bbox[3] + 0.02]
    cen_lon, cen_lat = 0.5 * (bbox[0] + bbox[2]), 0.5 * (bbox[1] + bbox[3])

    # Static terrain & JRC water
    dem_items = ex.search_stac("cop-dem-glo-30", search_bbox, limit=12)
    elev_raw = ex.mosaic_reproject(dem_items, "data", (size, size), dst_tf, crs, resampling=Resampling.bilinear)
    slope, dem_valid = ex.compute_utm_slope_deg(elev_raw, pixel_res_m=res)
    elev = np.where(dem_valid, elev_raw, float(np.nanmedian(elev_raw))).astype(np.float32)

    jrc_items = ex.search_stac("jrc-gsw", search_bbox, limit=8)
    jrc_raw = ex.mosaic_reproject(jrc_items, "occurrence", (size, size), dst_tf, crs, resampling=Resampling.nearest)
    jrc_valid = np.isfinite(jrc_raw) & (jrc_raw >= 0) & (jrc_raw <= 100)
    jrc = np.where(jrc_valid, jrc_raw / 100.0, 0.0).astype(np.float32)
    non_perm = dem_valid & (~jrc_valid | (jrc < 0.10))

    audit_rows = []
    vv_by_date = {}
    vh_by_date = {}
    items_by_date = {}

    for d_str in CANDIDATE_DATES:
        t0 = ex._parse_utc(d_str + "T12:00:00Z")
        rng = f"{(t0 - timedelta(days=1)):%Y-%m-%d}T00:00:00Z/{(t0 + timedelta(days=1)):%Y-%m-%d}T23:59:59Z"
        items = [
            it for it in ex.search_stac("sentinel-1-rtc", bbox, rng, limit=40)
            if it["properties"].get("sat:relative_orbit") == 78 and it["properties"].get("sat:orbit_state") == "descending"
        ]
        if not items:
            print(f"[MISS] {d_str}: no orb78 descending scene")
            audit_rows.append({"date": d_str, "available": False})
            continue

        cov = ex.geom_overlap_frac(items, tile)
        dt_utc = items[0]["properties"]["datetime"]
        vv = ex.mosaic_reproject(items, "vv", (size, size), dst_tf, crs, valid_positive_only=True)
        vh = ex.mosaic_reproject(items, "vh", (size, size), dst_tf, crs, valid_positive_only=True)
        vv_ok = np.isfinite(vv) & (vv > 0) & non_perm
        vv_db = np.where(vv_ok, 10.0 * np.log10(np.clip(vv, 1e-7, 10.0)), np.nan)
        dark_frac = float(np.mean(vv_db[vv_ok] < -14.0)) if vv_ok.any() else np.nan
        med_vv_db = float(np.nanmedian(vv_db[vv_ok])) if vv_ok.any() else np.nan

        rain = ex.fetch_live_era5_rainfall(cen_lat, cen_lon, dt_utc, antecedent_hours=72)
        vv_by_date[d_str] = vv
        vh_by_date[d_str] = vh
        items_by_date[d_str] = items

        # Compare dark expansion relative to 2022-06-07 if already loaded
        drop_vs_jun07_frac = np.nan
        if "2022-06-07" in vv_by_date and d_str != "2022-06-07":
            v0 = vv_by_date["2022-06-07"]
            both = vv_ok & np.isfinite(v0) & (v0 > 0)
            dvv = np.where(both, 10.0 * np.log10(np.clip(vv, 1e-7, 10.0) / np.clip(v0, 1e-7, 10.0)), np.nan)
            drop_vs_jun07_frac = float(np.mean((dvv[both] <= -2.0) & (vv_db[both] < -14.0)))

        row = {
            "date": d_str,
            "available": True,
            "datetime_utc": dt_utc,
            "tile_coverage": round(cov, 4),
            "item_ids": ";".join(i["id"] for i in items),
            "non_perm_median_vv_db": round(med_vv_db, 3),
            "non_perm_dark_lt_m14db_pct": round(dark_frac * 100.0, 2),
            "dark_drop_vs_jun07_pct": round(drop_vs_jun07_frac * 100.0, 2) if np.isfinite(drop_vs_jun07_frac) else "NA",
            "era5_p72h_mm": rain["p72h_mm"],
            "era5_z_rain": rain["z_rain"],
        }
        audit_rows.append(row)
        print(f"[AUDIT] {d_str} cov={cov:.3f} med_VV={med_vv_db:.2f}dB dark<-14dB={dark_frac*100:.2f}% "
              f"drop_vs_jun07={row['dark_drop_vs_jun07_pct']}% p72h={rain['p72h_mm']}mm (Z={rain['z_rain']:+.2f})")

    OUT.mkdir(parents=True, exist_ok=True)
    fields = []
    for r in audit_rows:
        for k in r:
            if k not in fields:
                fields.append(k)
    with open(OUT / "baseline_audit.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(audit_rows)

    # Sensitivity: compare 2022-06-07 baseline vs frozen 2022-08-06 baseline across the 4 epochs
    if "2022-06-07" not in vv_by_date:
        print("ERROR: 2022-06-07 baseline missing; cannot run sensitivity.")
        return 2

    cfg_global, raw_cfg, cfg_sha = ex.load_operative_flood_config()
    obs_cfg = raw_cfg["observability"]
    det_th = float(cfg_global.default_detection_threshold)
    obs_th = float(obs_cfg["resolvable_threshold_O"])
    regime = ex.classify_biophysical_regime(jrc, elev, slope, centroid_lat=cen_lat, centroid_lon=cen_lon)
    cfg_r = regime.recommended_config
    cfg_r.sar_input_units = cfg_global.sar_input_units
    cfg_r.pixel_resolution_m = res
    C = regime.confidence if regime.regime != "MIXED_UNCERTAIN" else 0.0

    nov_g = np.where(jrc_valid, np.clip(1.0 - jrc / cfg_global.permanent_water_max_freq, 0, 1), 1.0).astype(np.float32)
    nov_r = np.where(jrc_valid, np.clip(1.0 - jrc / cfg_r.permanent_water_max_freq, 0, 1), 1.0).astype(np.float32)
    tg, tvg = ex.compute_terrain_plausibility(slope, elev, config=cfg_global)
    tr, tvr = ex.compute_terrain_plausibility(slope, elev, config=cfg_r)
    tvg &= dem_valid
    tvr &= dem_valid

    vv_jun = vv_by_date["2022-06-07"]
    vh_jun = vh_by_date["2022-06-07"] if np.isfinite(vh_by_date["2022-06-07"]).any() else None

    inv = list(csv.DictReader(open(BASE / "scene_inventory.csv", encoding="utf-8")))
    sens_epochs = []
    for row in inv:
        d = row["target_date"]
        meta = json.loads((BASE / "predictions" / d / "meta.json").read_text())
        pred_aug = np.load(BASE / "predictions" / d / "prediction.npz")["tri_state"] == 1
        post_grp = rme._items_by_id(ex, "sentinel-1-rtc", row["item_ids"].split(";"), bbox)
        vv_a = ex.mosaic_reproject(post_grp, "vv", (size, size), dst_tf, crs, valid_positive_only=True)
        vh_a = ex.mosaic_reproject(post_grp, "vh", (size, size), dst_tf, crs, valid_positive_only=True)
        vh_ai = vh_a if np.isfinite(vh_a).any() else None

        sar_g, sar_vg = ex.compute_sar_water_evidence(vv_jun, vv_a, vh_jun, vh_ai, config=cfg_global)
        sar_r, sar_vr = ex.compute_sar_water_evidence(vv_jun, vv_a, vh_jun, vh_ai, config=cfg_r)
        # Keep identical S2 / rainfall inputs by using SAR-only vs S2 from meta if present; here compare full pipeline with June baseline
        s2_ids = meta.get("s2_item_ids", [])
        opt_g = opt_r = None
        opt_valid = np.zeros((size, size), bool)
        if s2_ids and not meta.get("sar_only", True):
            s2_grp = rme._items_by_id(ex, "sentinel-2-l2a", s2_ids, bbox)
            b03 = ex.mosaic_reproject(s2_grp, "B03", (size, size), dst_tf, crs, resampling=Resampling.bilinear) / 1e4
            b08 = ex.mosaic_reproject(s2_grp, "B08", (size, size), dst_tf, crs, resampling=Resampling.bilinear) / 1e4
            b11 = ex.mosaic_reproject(s2_grp, "B11", (size, size), dst_tf, crs, resampling=Resampling.bilinear) / 1e4
            scl_raw = ex.mosaic_reproject(s2_grp, "SCL", (size, size), dst_tf, crs, resampling=Resampling.nearest)
            scl = np.where(np.isfinite(scl_raw), scl_raw, 0).astype(np.int32)
            opt_g, opt_valid = ex.compute_optical_water_evidence(b03, b08, b11, scl_mask=scl, config=cfg_global)
            opt_r, _ = ex.compute_optical_water_evidence(b03, b08, b11, scl_mask=scl, config=cfg_r)

        rain = meta["rainfall"]
        rs_g = ex.compute_rainfall_context(rain["p72h_mm"], rain["z_rain"], rain["hours_since_peak"], config=cfg_global)
        rs_r = ex.compute_rainfall_context(rain["p72h_mm"], rain["z_rain"], rain["hours_since_peak"], config=cfg_r)
        ov_arg = opt_valid if opt_g is not None else None
        det_g = ex.fuse_flood_evidence(sar_evidence=sar_g, sar_valid=sar_vg, optical_evidence=opt_g, optical_valid=ov_arg,
                                       novelty_evidence=nov_g, novelty_valid=jrc_valid, terrain_plausibility=tg,
                                       terrain_valid=tvg, rainfall_score=rs_g, config=cfg_global)
        ov_arg_r = opt_valid if opt_r is not None else None
        det_r = ex.fuse_flood_evidence(sar_evidence=sar_r, sar_valid=sar_vr, optical_evidence=opt_r, optical_valid=ov_arg_r,
                                       novelty_evidence=nov_r, novelty_valid=jrc_valid, terrain_plausibility=tr,
                                       terrain_valid=tvr, rainfall_score=rs_r, config=cfg_r)
        cand = np.round(((1 - C) * det_g.flood_score + C * det_r.flood_score), 4).astype(np.float32)
        eo_valid = (sar_vg | opt_valid) & dem_valid
        obs_full, _ = ex.compute_observability_component_arrays(
            valid_mask=eo_valid, slope_deg=slope, elevation_m=elev, jrc_occurrence=jrc, pixel_resolution_m=res,
            slope_max_deg=float(obs_cfg["slope_max_deg"]), relief_max_m=float(obs_cfg["relief_max_m"]))
        res_q = (np.round(obs_full, 4) >= obs_th) & eo_valid
        flood_jun = res_q & (cand >= det_th)
        if flood_jun.any():
            flood_jun = ndi.binary_opening(flood_jun, structure=np.ones((2, 2), bool)) & res_q

        ha_aug = float(pred_aug.sum() * res * res / 1e4)
        ha_jun = float(flood_jun.sum() * res * res / 1e4)
        inter = int(np.sum(pred_aug & flood_jun))
        union = int(np.sum(pred_aug | flood_jun))
        iou = inter / union if union else 1.0
        sens_epochs.append({
            "date": d,
            "flood_ha_aug06_baseline": round(ha_aug, 2),
            "flood_ha_jun07_baseline": round(ha_jun, 2),
            "delta_ha_jun07_minus_aug06": round(ha_jun - ha_aug, 2),
            "rel_change_pct": round((ha_jun - ha_aug) / ha_aug * 100.0, 2) if ha_aug else None,
            "mask_iou_aug06_vs_jun07": round(iou, 4),
        })
        print(f"[SENS] {d}: Aug06={ha_aug:.0f} ha vs Jun07={ha_jun:.0f} ha (delta={ha_jun-ha_aug:+.0f} ha, IoU={iou:.3f})")

    (OUT / "baseline_sensitivity.json").write_text(json.dumps({
        "schema": "earth_one_baseline_sensitivity_v1",
        "baseline_a": "2022-08-06",
        "baseline_b": "2022-06-07",
        "audit_rows": audit_rows,
        "epochs": sens_epochs,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
