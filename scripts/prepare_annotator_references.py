#!/usr/bin/env python3
"""Scaffold, rasterize, and validate independent annotator reference masks and lineage.

Supports the two-annotator blinded workflow under:
  data/multiepoch_flood/pakistan_indus_2022/reference_masks/

Subcommands:
  scaffold   Create annotator_1/ and annotator_2/ epoch directories (and optional empty templates).
  rasterize  Burn reference_objects.geojson (1) and optional unobservable polygons (255) onto the
             exact grid.json raster and write compressed reference_mask.npz.
  validate   Verify reference_mask.npz, reference_objects.geojson, and reference_lineage.json
             against grid.json and scripts/evaluate_track_accuracy.py rules.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from rasterio.features import rasterize as rio_rasterize
from rasterio.transform import from_bounds

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATASET_DIR = ROOT / "data" / "multiepoch_flood" / "pakistan_indus_2022"
DEFAULT_EPOCHS = ["2022-08-18", "2022-08-30", "2022-09-11", "2022-09-23"]
DEFAULT_ANNOTATORS = ["annotator_1", "annotator_2"]

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evaluate_track_accuracy import (  # noqa: E402
    _load_ref_mask,
    _load_reference_objects_geojson,
    _validate_reference_lineage,
)


def _load_grid(dataset_dir: Path) -> dict:
    grid_path = dataset_dir / "grid.json"
    if not grid_path.exists():
        raise FileNotFoundError(f"Missing grid.json at {grid_path}")
    return json.loads(grid_path.read_text(encoding="utf-8"))


def _resolve_target_dir(ref_dir: Path, annotator: str) -> Path:
    if annotator == "adjudicated":
        return ref_dir
    return ref_dir / annotator


def _empty_geojson(crs_name: str) -> dict:
    return {
        "type": "FeatureCollection",
        "crs": {"type": "name", "properties": {"name": crs_name}},
        "features": [],
    }


def _write_json(path: Path, payload: dict, overwrite: bool) -> bool:
    if path.exists() and not overwrite:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return True


def cmd_scaffold(args: argparse.Namespace) -> int:
    grid = _load_grid(args.dataset_dir)
    ref_dir = args.dataset_dir / "reference_masks"
    crs_name = str(grid["crs"])

    created_dirs = 0
    created_files = 0
    for ann in args.annotators:
        ann_dir = _resolve_target_dir(ref_dir, ann)
        for epoch in args.dates:
            epoch_dir = ann_dir / epoch
            if not epoch_dir.exists():
                epoch_dir.mkdir(parents=True, exist_ok=True)
                created_dirs += 1
            if args.with_templates:
                if _write_json(epoch_dir / "reference_objects.geojson", _empty_geojson(crs_name), args.overwrite):
                    created_files += 1
        if args.with_templates:
            if _write_json(
                ann_dir / "reference_lineage.json",
                {"tracks": {}, "lineage_edges": []},
                args.overwrite,
            ):
                created_files += 1

    print(
        f"Scaffolded {len(args.annotators)} target(s) across {len(args.dates)} epochs "
        f"(new dirs: {created_dirs}, new template files: {created_files})."
    )
    return 0


def _rasterize_epoch(
    epoch_dir: Path,
    grid: dict,
    unobservable_path: Path | None = None,
    all_touched: bool = False,
) -> dict:
    geojson_path = epoch_dir / "reference_objects.geojson"
    if not geojson_path.exists():
        raise FileNotFoundError(f"Missing {geojson_path}")

    crs_name = str(grid["crs"])
    bounds = [float(x) for x in grid["bounds_m"]]
    size = int(grid["size"])
    res_m = float(grid["res_m"])

    flood_objs = _load_reference_objects_geojson(geojson_path, crs_name)
    transform = from_bounds(*bounds, width=size, height=size)

    mask = np.zeros((size, size), dtype=np.uint8)
    if flood_objs:
        flood_shapes = [(geom, 1) for geom in flood_objs.values()]
        mask = rio_rasterize(
            flood_shapes,
            out_shape=(size, size),
            transform=transform,
            fill=0,
            all_touched=all_touched,
            dtype=np.uint8,
        )

    unobs_candidates = []
    if unobservable_path is not None:
        unobs_candidates.append(unobservable_path)
    else:
        default_unobs = epoch_dir / "unobservable.geojson"
        if default_unobs.exists():
            unobs_candidates.append(default_unobs)

    unobs_count = 0
    for u_path in unobs_candidates:
        if not u_path.exists():
            raise FileNotFoundError(f"Missing unobservable GeoJSON: {u_path}")
        ugj = json.loads(u_path.read_text(encoding="utf-8"))
        u_crs = ugj.get("crs", {}).get("properties", {}).get("name")
        if u_crs != crs_name:
            raise ValueError(f"{u_path} CRS '{u_crs}' != expected '{crs_name}'")
        from shapely.geometry import shape  # local import to keep startup light

        u_shapes = []
        for feat in ugj.get("features", []):
            geom = shape(feat["geometry"])
            if geom.is_empty or geom.area <= 0 or not geom.is_valid:
                raise ValueError(f"{u_path} contains invalid or empty geometry")
            u_shapes.append((geom, 255))
        unobs_count += len(u_shapes)
        if u_shapes:
            u_arr = rio_rasterize(
                u_shapes,
                out_shape=(size, size),
                transform=transform,
                fill=0,
                all_touched=all_touched,
                dtype=np.uint8,
            )
            mask[u_arr == 255] = 255

    out_npz = epoch_dir / "reference_mask.npz"
    np.savez_compressed(
        out_npz,
        ref_mask=mask,
        crs=np.array(crs_name),
        utm_bounds_m=np.array(bounds, dtype=np.float64),
        pixel_resolution_m=np.array(res_m),
    )

    # Round-trip verify with evaluate_track_accuracy._load_ref_mask
    _load_ref_mask(out_npz, grid)

    return {
        "out_npz": str(out_npz),
        "flood_objects": len(flood_objs),
        "unobservable_polygons": unobs_count,
        "flood_px": int((mask == 1).sum()),
        "non_flood_px": int((mask == 0).sum()),
        "unobservable_px": int((mask == 255).sum()),
    }


def cmd_rasterize(args: argparse.Namespace) -> int:
    grid = _load_grid(args.dataset_dir)
    ref_dir = args.dataset_dir / "reference_masks"
    target_dir = _resolve_target_dir(ref_dir, args.annotator)

    if args.unobservable_geojson is not None and len(args.dates) != 1:
        raise ValueError("--unobservable-geojson can only be used with a single --dates value")

    for epoch in args.dates:
        epoch_dir = target_dir / epoch
        stats = _rasterize_epoch(
            epoch_dir=epoch_dir,
            grid=grid,
            unobservable_path=args.unobservable_geojson,
            all_touched=args.all_touched,
        )
        print(
            f"[{args.annotator} {epoch}] wrote {stats['out_npz']} "
            f"(objects={stats['flood_objects']}, flood_px={stats['flood_px']}, "
            f"non_flood_px={stats['non_flood_px']}, unobservable_px={stats['unobservable_px']})"
        )
    return 0


def _validate_target(
    target_dir: Path,
    label: str,
    dates: list[str],
    grid: dict,
    allow_empty_lineage: bool = False,
) -> list[str]:
    errors: list[str] = []
    crs_name = str(grid["crs"])
    geoms_by_date: dict[str, dict[str, object]] = {}

    for epoch in dates:
        epoch_dir = target_dir / epoch
        mask_path = epoch_dir / "reference_mask.npz"
        gj_path = epoch_dir / "reference_objects.geojson"

        if not mask_path.exists():
            errors.append(f"[{label} {epoch}] missing {mask_path}")
        else:
            try:
                _load_ref_mask(mask_path, grid)
            except Exception as exc:
                errors.append(f"[{label} {epoch}] invalid reference_mask.npz: {exc}")

        if not gj_path.exists():
            errors.append(f"[{label} {epoch}] missing {gj_path}")
            geoms_by_date[epoch] = {}
        else:
            try:
                geoms_by_date[epoch] = _load_reference_objects_geojson(gj_path, crs_name)
            except Exception as exc:
                errors.append(f"[{label} {epoch}] invalid reference_objects.geojson: {exc}")
                geoms_by_date[epoch] = {}

    lin_path = target_dir / "reference_lineage.json"
    if not lin_path.exists():
        errors.append(f"[{label}] missing {lin_path}")
    else:
        try:
            lin = json.loads(lin_path.read_text(encoding="utf-8"))
            if allow_empty_lineage and not lin.get("tracks") and all(not v for v in geoms_by_date.values()):
                pass
            else:
                _validate_reference_lineage(dates, lin, geoms_by_date)
        except Exception as exc:
            errors.append(f"[{label}] invalid reference_lineage.json: {exc}")

    return errors


def cmd_validate(args: argparse.Namespace) -> int:
    grid = _load_grid(args.dataset_dir)
    ref_dir = args.dataset_dir / "reference_masks"

    all_errors: list[str] = []
    for ann in args.annotators:
        target_dir = _resolve_target_dir(ref_dir, ann)
        errs = _validate_target(
            target_dir=target_dir,
            label=ann,
            dates=args.dates,
            grid=grid,
            allow_empty_lineage=args.allow_empty_lineage,
        )
        if errs:
            all_errors.extend(errs)
        else:
            print(f"[{ann}] VALID across {len(args.dates)} epochs.")

    if all_errors:
        for err in all_errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dataset-dir", type=Path, default=DEFAULT_DATASET_DIR)
    ap.add_argument("--dates", nargs="+", default=DEFAULT_EPOCHS)

    sub = ap.add_subparsers(dest="command", required=True)

    p_scaf = sub.add_parser("scaffold", help="Create annotator_1/ and annotator_2/ directories.")
    p_scaf.add_argument("--annotators", nargs="+", default=DEFAULT_ANNOTATORS)
    p_scaf.add_argument("--with-templates", action="store_true", help="Write empty GeoJSON and lineage JSON templates.")
    p_scaf.add_argument("--overwrite", action="store_true", help="Overwrite existing template files.")
    p_scaf.set_defaults(func=cmd_scaffold)

    p_rast = sub.add_parser("rasterize", help="Rasterize reference_objects.geojson into reference_mask.npz.")
    p_rast.add_argument("--annotator", required=True, choices=["annotator_1", "annotator_2", "adjudicated"])
    p_rast.add_argument("--unobservable-geojson", type=Path, default=None, help="Optional polygon GeoJSON for 255 NoData.")
    p_rast.add_argument("--all-touched", action="store_true", help="Burn all pixels touched by polygons (default: pixel center).")
    p_rast.set_defaults(func=cmd_rasterize)

    p_val = sub.add_parser("validate", help="Validate masks, object GeoJSONs, and reference_lineage.json.")
    p_val.add_argument("--annotators", nargs="+", default=DEFAULT_ANNOTATORS)
    p_val.add_argument("--allow-empty-lineage", action="store_true", help="Allow empty tracks when all epochs are empty.")
    p_val.set_defaults(func=cmd_validate)

    return ap


def main() -> int:
    ap = build_parser()
    args = ap.parse_args()
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
