#!/usr/bin/env python3
"""Acquire and verify the multi-epoch Sentinel-1 scene inventory (Pakistan Indus 2022).

Searches Planetary Computer sentinel-1-rtc for every target epoch on a FIXED 10 m UTM grid
(1536 x 1536, centred on the existing replay AOI), enforces one relative orbit + pass for all
epochs and the baseline, and writes:

  data/multiepoch_flood/pakistan_indus_2022/scene_inventory.csv   (selected scenes)
  data/multiepoch_flood/pakistan_indus_2022/acquisition_qc.csv    (every candidate + flags)
  data/multiepoch_flood/pakistan_indus_2022/grid.json             (CRS, bounds, transform)

No reference/flood labels are accessed. Nothing is assumed about orbit 78: the script reports
whether it (or any orbit) covers all epochs, and exits non-zero if no orbit does.
"""

from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import sys
from datetime import timedelta
from pathlib import Path

from rasterio.warp import transform_bounds, transform_geom
from shapely.geometry import box, mapping, shape

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data" / "multiepoch_flood" / "pakistan_indus_2022"

# Replay AOI bbox (src/earth_one/flood_replay.py, Sindh Indus basin) -> grid centre only.
REPLAY_BBOX = (68.0727, 27.4560, 68.4402, 27.6986)
DEFAULT_TARGETS = ["2022-08-18", "2022-08-30", "2022-09-11", "2022-09-23"]


def _load_extract_module():
    spec = importlib.util.spec_from_file_location("extract_stacks", ROOT / "scripts" / "extract_real_eo_validation_stacks.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["extract_stacks"] = mod
    spec.loader.exec_module(mod)
    return mod


def make_grid(ex, size=1536, res=10.0):
    clon = 0.5 * (REPLAY_BBOX[0] + REPLAY_BBOX[2])
    clat = 0.5 * (REPLAY_BBOX[1] + REPLAY_BBOX[3])
    crs = ex.utm_epsg_for_point(clon, clat)
    pt = transform_geom("EPSG:4326", crs, {"type": "Point", "coordinates": (clon, clat)})
    cx, cy = pt["coordinates"]
    half = size * res / 2.0
    x0 = round((cx - half) / res) * res
    y0 = round((cy - half) / res) * res
    bounds = [x0, y0, x0 + size * res, y0 + size * res]
    bbox = [float(v) for v in transform_bounds(crs, "EPSG:4326", *bounds)]
    poly = shape(transform_geom(crs, "EPSG:4326", mapping(box(*bounds))))
    return {"crs": crs, "bounds_m": bounds, "bbox_wgs84": bbox, "size": size, "res_m": res}, poly


def group_scenes(items):
    groups = {}
    for it in items:
        p = it["properties"]
        key = (p["datetime"][:13], p.get("sat:relative_orbit"), p.get("sat:orbit_state"))
        groups.setdefault(key, []).append(it)
    return groups


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--targets", nargs="+", default=DEFAULT_TARGETS)
    ap.add_argument("--window-days", type=float, default=3.0, help="search +/- days around each target date")
    ap.add_argument("--orbit", type=int, default=None, help="force relative orbit (default: auto, reported)")
    ap.add_argument("--min-coverage", type=float, default=0.98)
    ap.add_argument("--baseline-before", default="2022-08-06", help="baseline = latest same-orbit scene on/before this date")
    ap.add_argument("--baseline-search-days", type=int, default=60)
    args = ap.parse_args()

    ex = _load_extract_module()
    grid, tile = make_grid(ex)
    bbox = grid["bbox_wgs84"]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "grid.json").write_text(json.dumps(grid, indent=2))

    qc_rows, per_epoch = [], {}
    for tgt in args.targets:
        t0 = ex._parse_utc(tgt + "T12:00:00Z")
        rng = f"{(t0 - timedelta(days=args.window_days)):%Y-%m-%d}T00:00:00Z/{(t0 + timedelta(days=args.window_days)):%Y-%m-%d}T23:59:59Z"
        items = ex.search_stac("sentinel-1-rtc", bbox, rng, limit=100)
        cands = []
        for (_h, orb, state), grp in group_scenes(items).items():
            cov = ex.geom_overlap_frac(grp, tile)
            t = ex._parse_utc(grp[0]["properties"]["datetime"])
            row = {
                "target_date": tgt, "kind": "epoch", "datetime_utc": grp[0]["properties"]["datetime"],
                "relative_orbit": orb, "orbit_state": state, "tile_coverage": round(cov, 4),
                "offset_days_from_target": round((t - t0).total_seconds() / 86400.0, 2),
                "n_items": len(grp), "item_ids": ";".join(g["id"] for g in grp),
                "meets_coverage": cov >= args.min_coverage,
            }
            qc_rows.append(row)
            cands.append((row, grp))
        per_epoch[tgt] = cands
        print(f"[{tgt}] {len(cands)} candidate scene groups: " + ", ".join(
            f"orb{r['relative_orbit']}/{r['orbit_state']}@{r['datetime_utc'][:10]} cov={r['tile_coverage']}" for r, _ in cands))

    # Orbit/pass that covers every epoch with sufficient coverage
    def keyset(tgt):
        return {(r["relative_orbit"], r["orbit_state"]) for r, _ in per_epoch[tgt] if r["meets_coverage"]}

    common = set.intersection(*(keyset(t) for t in args.targets)) if args.targets else set()
    if args.orbit is not None:
        common = {k for k in common if k[0] == args.orbit}
    print(f"Orbit/pass combinations covering ALL epochs at >= {args.min_coverage:.0%}: {sorted(common) or 'NONE'}")
    status_rows = [{"target_date": "ALL", "kind": "orbit_summary", "relative_orbit": k[0], "orbit_state": k[1],
                    "meets_coverage": True} for k in sorted(common)]
    if not common:
        _write_csv(OUT_DIR / "acquisition_qc.csv", qc_rows + [{"target_date": "ALL", "kind": "orbit_summary",
                   "meets_coverage": False, "item_ids": "NO common orbit/pass covers all epochs"}])
        print("ERROR: no common orbit/pass; inventory NOT written. Adjust --targets/--window-days/--orbit.")
        return 2
    orbit, state = sorted(common)[0]

    inv = []
    for tgt in args.targets:
        ok = [(r, g) for r, g in per_epoch[tgt] if (r["relative_orbit"], r["orbit_state"]) == (orbit, state) and r["meets_coverage"]]
        r, g = min(ok, key=lambda rg: abs(rg[0]["offset_days_from_target"]))
        inv.append({"epoch_id": f"E{len(inv)+1}", "target_date": tgt, "datetime_utc": r["datetime_utc"],
                    "relative_orbit": orbit, "orbit_state": state, "tile_coverage": r["tile_coverage"],
                    "offset_days_from_target": r["offset_days_from_target"], "item_ids": r["item_ids"]})

    # Fixed baseline: same orbit/pass, latest scene on/before --baseline-before
    b_end = ex._parse_utc(args.baseline_before + "T23:59:59Z")
    b_rng = f"{(b_end - timedelta(days=args.baseline_search_days)):%Y-%m-%d}T00:00:00Z/{b_end:%Y-%m-%dT%H:%M:%SZ}"
    b_items = [i for i in ex.search_stac("sentinel-1-rtc", bbox, b_rng, limit=100)
               if i["properties"].get("sat:relative_orbit") == orbit and i["properties"].get("sat:orbit_state") == state]
    b_groups = []
    for _k, grp in group_scenes(b_items).items():
        cov = ex.geom_overlap_frac(grp, tile)
        b_groups.append((grp[0]["properties"]["datetime"], cov, grp))
        qc_rows.append({"target_date": args.baseline_before, "kind": "baseline_candidate",
                        "datetime_utc": grp[0]["properties"]["datetime"], "relative_orbit": orbit, "orbit_state": state,
                        "tile_coverage": round(cov, 4), "n_items": len(grp), "item_ids": ";".join(g["id"] for g in grp),
                        "meets_coverage": cov >= args.min_coverage})
    good = sorted([b for b in b_groups if b[1] >= args.min_coverage], key=lambda b: b[0])
    if not good:
        _write_csv(OUT_DIR / "acquisition_qc.csv", qc_rows)
        print("ERROR: no baseline scene with sufficient coverage")
        return 3
    b_dt, b_cov, b_grp = good[-1]
    for row in inv:
        row.update({
            "baseline_datetime_utc": b_dt, "baseline_item_ids": ";".join(g["id"] for g in b_grp),
            "baseline_tile_coverage": round(b_cov, 4),
            "baseline_gap_days": round((ex._parse_utc(row["datetime_utc"]) - ex._parse_utc(b_dt)).total_seconds() / 86400.0, 2),
            "crs": grid["crs"], "grid_shape": f"{grid['size']}x{grid['size']}", "pixel_res_m": grid["res_m"],
            "grid_bounds_m": ";".join(str(v) for v in grid["bounds_m"]),
            "baseline_review_flag": "MANUAL_REVIEW: confirm baseline is not already inundated (Indus monsoon rains began mid-June)",
        })
    _write_csv(OUT_DIR / "scene_inventory.csv", inv)
    _write_csv(OUT_DIR / "acquisition_qc.csv", qc_rows + status_rows)
    print(f"Selected orbit {orbit} {state}; baseline {b_dt}; wrote scene_inventory.csv + acquisition_qc.csv")
    return 0


def _write_csv(path: Path, rows: list[dict]) -> None:
    fields = []
    for r in rows:
        for k in r:
            if k not in fields:
                fields.append(k)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    raise SystemExit(main())
