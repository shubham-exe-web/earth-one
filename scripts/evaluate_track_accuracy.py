#!/usr/bin/env python3
"""Evaluate frozen multi-epoch predicted tracks against independently prepared reference masks
and reference lineage.

Design guarantees:
1. Verifies SHA-256 of frozen `prediction_tracks.geojson` against `provenance_manifest.json`
   before inspecting any reference mask or reference lineage.
2. Enforces exact grid alignment (`crs`, `utm_bounds_m`, `pixel_resolution_m`, `shape`) against
   `grid.json` on every reference mask (`1=Flood, 0=Non-flood, 255=Unobservable/NoData`).
3. Distinguishes prediction NoData (`tri_state == 2` or `valid_mask == 0`) from non-flood:
   pixel classification metrics are computed strictly on `joint_valid = (ref != 255) & (tri != 2) & (pred_valid == 1)`,
   while prediction coverage and reference-flood pixels unobservable to the model are reported separately.
4. Independence guarantee: NEVER links reference components with Earth One's own tracker.
   - Binary reference masks support pixel-level metrics and per-epoch object-detection metrics.
   - Temporal identity metrics (`track_precision`, `track_recall`, `idf1`, `id_switches`,
     `fragmentation_rate`, `merge_rate`, `missed_event_rate`, `false_track_rate`) remain `NA`
     unless independently annotated `reference_objects.geojson` and `reference_lineage.json` exist.
5. Temporal window honesty: reports `first_observed_epoch_diff_days` and
   `last_observed_epoch_diff_days` (not true onset/recession when the series does not bracket the full event).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi
from scipy.optimize import linear_sum_assignment
from shapely.geometry import shape

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from earth_one.tracking_validation import (  # noqa: E402
    area_trajectory_metrics,
    track_identity_metrics,
    track_precision_recall,
)

BASE = ROOT / "data" / "multiepoch_flood" / "pakistan_indus_2022"
REF_DIR = BASE / "reference_masks"
PRED_DIR = BASE / "predictions"
OUT_DIR = ROOT / "results" / "multiepoch_tracking"

IDENTITY_METRICS = [
    "track_precision",
    "track_recall",
    "idf1",
    "id_switches",
    "fragmentation_rate",
    "merge_rate",
    "missed_event_rate",
    "false_track_rate",
]

TEMPORAL_AND_AREA_METRICS = [
    "first_observed_epoch_diff_days",
    "last_observed_epoch_diff_days",
    "peak_date_error_days",
    "joint_valid_area_mae_ha",
    "joint_valid_area_rmse_ha",
    "joint_valid_area_correlation",
]


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _parse_date(s: str) -> datetime:
    return datetime.strptime(s[:10], "%Y-%m-%d")


def _load_ref_mask(path: Path, grid: dict) -> np.ndarray:
    """Load and strictly validate reference mask shape, label codes, CRS, bounds, and resolution."""
    d = np.load(path)
    for req in ("ref_mask", "crs", "utm_bounds_m", "pixel_resolution_m"):
        if req not in d:
            raise ValueError(f"{path} missing required grid metadata '{req}'")

    if str(d["crs"].item()) != str(grid["crs"]):
        raise ValueError(f"{path} CRS {d['crs'].item()} != expected {grid['crs']}")
    if not np.allclose(d["utm_bounds_m"].astype(float), np.array(grid["bounds_m"], dtype=float), atol=1e-6):
        raise ValueError(f"{path} utm_bounds_m {d['utm_bounds_m'].tolist()} != expected {grid['bounds_m']}")
    if abs(float(d["pixel_resolution_m"].item()) - float(grid["res_m"])) > 1e-6:
        raise ValueError(f"{path} pixel_resolution_m {d['pixel_resolution_m'].item()} != expected {grid['res_m']}")

    arr = d["ref_mask"].astype(np.uint8)
    expected_shape = (int(grid["size"]), int(grid["size"]))
    if arr.shape != expected_shape:
        raise ValueError(f"{path} shape {arr.shape} != expected {expected_shape}")
    invalid_vals = set(np.unique(arr).tolist()) - {0, 1, 255}
    if invalid_vals:
        raise ValueError(f"{path} has invalid label codes {sorted(invalid_vals)} (allowed: 0, 1, 255)")
    return arr


def _load_reference_objects_geojson(path: Path, expected_crs: str) -> dict[str, object]:
    """Load reference_objects.geojson, enforcing explicit CRS, unique IDs, and valid geometries."""
    gj = json.loads(path.read_text(encoding="utf-8"))
    crs_name = gj.get("crs", {}).get("properties", {}).get("name")
    if crs_name != expected_crs:
        raise ValueError(f"{path} CRS '{crs_name}' != expected '{expected_crs}'")

    objs: dict[str, object] = {}
    for feat in gj.get("features", []):
        props = feat.get("properties", {})
        if "object_id" not in props:
            raise ValueError(f"{path} feature missing 'object_id'")
        oid = str(props["object_id"])
        if oid in objs:
            raise ValueError(f"{path} contains duplicate object_id '{oid}'")
        geom = shape(feat["geometry"])
        if geom.is_empty or geom.area <= 0 or not geom.is_valid:
            raise ValueError(f"{path} object '{oid}' has invalid or empty geometry")
        objs[oid] = geom
    return objs


def _validate_reference_lineage(
    dates: list[str],
    lin: dict,
    ref_geoms_by_date: dict[str, dict[str, object]],
) -> None:
    """Enforce strict completeness and referential integrity on reference_lineage.json."""
    if "tracks" not in lin or not isinstance(lin["tracks"], dict) or not lin["tracks"]:
        raise ValueError("reference_lineage.json must contain a non-empty 'tracks' mapping")

    seen_objs: dict[tuple[str, str], str] = {}
    for rtid, rt in lin["tracks"].items():
        hist = rt.get("history", [])
        if not hist:
            raise ValueError(f"Reference track '{rtid}' has empty history")
        hist_dates = [str(h["date"]) for h in hist]
        if hist_dates != sorted(hist_dates) or len(hist_dates) != len(set(hist_dates)):
            raise ValueError(f"Reference track '{rtid}' history dates must be strictly increasing without duplicates: {hist_dates}")
        for h in hist:
            d, pid = str(h["date"]), str(h["polygon_id"])
            if d not in ref_geoms_by_date:
                raise ValueError(f"Reference track '{rtid}' references unknown date '{d}'")
            if pid not in ref_geoms_by_date[d]:
                raise ValueError(f"Reference track '{rtid}' references missing object '{pid}' on {d}")
            if (d, pid) in seen_objs:
                raise ValueError(
                    f"Duplicate assignment: object ({d}, '{pid}') appears in both '{seen_objs[(d, pid)]}' and '{rtid}'"
                )
            seen_objs[(d, pid)] = rtid

    # Strict completeness: {objects in GeoJSON for each date} == {objects assigned in lineage}
    for d in dates:
        geojson_ids = set(ref_geoms_by_date.get(d, {}).keys())
        assigned_ids = {pid for (dt, pid) in seen_objs if dt == d}
        unassigned = sorted(geojson_ids - assigned_ids)
        if unassigned:
            raise ValueError(f"Unassigned reference objects on {d} missing from reference_lineage.json: {unassigned}")

    if dates != sorted(dates) or len(dates) != len(set(dates)):
        raise ValueError(f"Epoch dates must be unique and chronologically ordered: {dates}")

    valid_edge_types = {"split", "merge", "reappear"}
    date_idx = {d: i for i, d in enumerate(dates)}
    split_groups: dict[tuple[str, str], list[str]] = {}
    merge_groups: dict[tuple[str, str], list[str]] = {}

    for edge in lin.get("lineage_edges", []):
        etype = edge.get("type")
        if etype not in valid_edge_types:
            raise ValueError(f"Invalid reference lineage edge type '{etype}' (allowed: {sorted(valid_edge_types)})")
        edate = str(edge.get("date", ""))
        if edate not in date_idx:
            raise ValueError(f"Reference lineage edge references unknown date '{edate}'")
        e_i = date_idx[edate]
        parent, child = edge.get("parent"), edge.get("child")
        for role, tid in (("parent", parent), ("child", child)):
            if tid not in lin["tracks"]:
                raise ValueError(f"Reference lineage edge references unknown {role} track '{tid}'")

        p_dates = [str(h["date"]) for h in lin["tracks"][parent]["history"]]
        c_dates = [str(h["date"]) for h in lin["tracks"][child]["history"]]

        if etype == "reappear":
            if parent != child:
                raise ValueError(f"Lineage edge (reappear on {edate}): parent '{parent}' must equal child '{child}'")
            if edate not in p_dates:
                raise ValueError(f"Lineage edge (reappear on {edate}): track '{parent}' has no observation on {edate}")
            prev_obs = [d for d in p_dates if d < edate]
            if not prev_obs or (e_i - date_idx[prev_obs[-1]]) < 2:
                raise ValueError(f"Lineage edge (reappear on {edate}): track '{parent}' lacks an intervening gap before {edate}")
            if "gap_status" not in edge:
                raise ValueError(f"Lineage edge (reappear on {edate}): missing required 'gap_status'")
            gap_status = edge["gap_status"]
            valid_gap_statuses = {"observable_absence", "unobservable", "unknown"}
            if gap_status not in valid_gap_statuses:
                raise ValueError(
                    f"Lineage edge (reappear on {edate}): invalid gap_status '{gap_status}' (allowed: {sorted(valid_gap_statuses)})"
                )
            continue

        if parent == child:
            raise ValueError(f"Self-referential {etype} edge on {edate} ('{parent}' -> '{child}') is not allowed")
        if e_i == 0:
            raise ValueError(f"Lineage edge ({etype} on {edate}): parent '{parent}' has no observation before {edate}")
        prev_epoch = dates[e_i - 1]
        if prev_epoch not in p_dates:
            raise ValueError(f"Lineage edge ({etype} on {edate}): parent '{parent}' was not observed at immediately preceding epoch {prev_epoch}")
        if edate not in c_dates:
            raise ValueError(f"Lineage edge ({etype} on {edate}): child '{child}' has no observation on {edate}")

        if etype == "split":
            if c_dates[0] != edate:
                raise ValueError(f"Lineage edge (split on {edate}): split child '{child}' first appears on {c_dates[0]}, expected {edate}")
            split_groups.setdefault((edate, parent), []).append(child)
        elif etype == "merge":
            if p_dates[-1] >= edate:
                raise ValueError(f"Lineage edge (merge on {edate}): merged parent '{parent}' continues on/after {edate}")
            merge_groups.setdefault((edate, child), []).append(parent)

    for (edate, parent), children in split_groups.items():
        p_dates = [str(h["date"]) for h in lin["tracks"][parent]["history"]]
        n_branches = len(set(children)) + (1 if edate in p_dates else 0)
        if n_branches < 2:
            raise ValueError(f"Split on {edate} from '{parent}' has only {n_branches} branch(es); expected >= 2")

    for (edate, child), parents in merge_groups.items():
        c_dates = [str(h["date"]) for h in lin["tracks"][child]["history"]]
        prev_epoch = dates[date_idx[edate] - 1]
        n_sources = len(set(parents)) + (1 if prev_epoch in c_dates else 0)
        if n_sources < 2:
            raise ValueError(f"Merge on {edate} into '{child}' has only {n_sources} source(s) at {prev_epoch}; expected >= 2")


def _extract_per_epoch_ref_components(rmask: np.ndarray, grid: dict, min_px: int = 50) -> dict[str, object]:
    """Extract per-epoch 8-connected components on `rmask == 1` (for per-epoch object metrics only)."""
    from rasterio.features import shapes
    from rasterio.transform import from_bounds

    tf = from_bounds(*grid["bounds_m"], int(grid["size"]), int(grid["size"]))
    mask = rmask == 1
    lab, n = ndi.label(mask, structure=np.ones((3, 3), int))
    sizes = ndi.sum(mask, lab, index=np.arange(1, n + 1)) if n else []
    keep = np.isin(lab, [i + 1 for i, s in enumerate(sizes) if s >= min_px])
    geoms = {}
    for geom, val in shapes(lab.astype(np.int32), mask=keep, transform=tf, connectivity=8):
        geoms[f"cc:{int(val)}"] = shape(geom)
    return geoms


def _match_epoch_objects(
    ref_geoms: dict[str, object],
    pred_geoms: dict[str, tuple[str, object]],
    min_match_iou: float,
) -> list[tuple[str, str]]:
    """Hungarian matching of reference vs predicted objects within one epoch -> [(ref_pid, pred_tid)]."""
    r_items = list(ref_geoms.items())
    p_items = list(pred_geoms.items())
    if not r_items or not p_items:
        return []
    cost = np.ones((len(r_items), len(p_items)))
    for i, (_rpid, rg) in enumerate(r_items):
        for j, (_ppid, (_ptid, pg)) in enumerate(p_items):
            inter = rg.intersection(pg).area
            union = rg.area + pg.area - inter
            cost[i, j] = 1.0 - (inter / union if union else 0.0)
    rows, cols = linear_sum_assignment(cost)
    matched = []
    for i, j in zip(rows, cols):
        if (1.0 - cost[i, j]) >= min_match_iou:
            matched.append((r_items[i][0], p_items[j][1][0]))
    return matched


def evaluate_against_reference(
    prov_path: Path,
    pred_tracks_path: Path,
    pred_dir: Path,
    ref_dir: Path,
    out_dir: Path,
    grid_path: Path | None = None,
    min_match_iou: float = 0.10,
    min_track_overlap_fraction: float = 0.50,
) -> dict:
    prov = json.loads(prov_path.read_text(encoding="utf-8"))
    expected_sha = prov["outputs_sha256"]["prediction_tracks.geojson"]
    actual_sha = _sha256(pred_tracks_path)
    if expected_sha != actual_sha:
        raise RuntimeError("prediction_tracks.geojson hash mismatch vs frozen provenance_manifest.json!")

    dates = [e["date"] for e in prov["epochs"]]
    if dates != sorted(dates) or len(dates) != len(set(dates)):
        raise ValueError(f"Epoch dates must be unique and chronologically ordered: {dates}")
    ref_files = [ref_dir / d / "reference_mask.npz" for d in dates]
    missing = [str(p) for p in ref_files if not p.exists()]
    if missing:
        metrics_csv = out_dir / "tracking_metrics.csv"
        out_dir.mkdir(parents=True, exist_ok=True)
        with open(metrics_csv, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["metric", "value", "status", "note"])
            for m in IDENTITY_METRICS + TEMPORAL_AND_AREA_METRICS:
                w.writerow([
                    m,
                    "NA",
                    "NOT_EVALUATED_PENDING_INDEPENDENT_REFERENCE",
                    f"Frozen prediction_tracks.geojson sha256={actual_sha[:12]}; missing {len(missing)}/{len(dates)} independent reference masks.",
                ])
        return {"status": "NOT_EVALUATED_PENDING_INDEPENDENT_REFERENCE", "missing": missing}

    if grid_path is None:
        grid_path = ref_dir.parent / "grid.json"
    grid = json.loads(grid_path.read_text(encoding="utf-8"))
    res_m = float(grid["res_m"])
    px_ha = res_m * res_m / 1e4

    per_epoch_rows = []
    pred_area_ha, ref_area_ha = [], []
    ref_masks = {}
    for ep in prov["epochs"]:
        d = ep["date"]
        pred_npz = np.load(pred_dir / d / "prediction.npz")
        tri = pred_npz["tri_state"]
        pred_valid = pred_npz["valid_mask"].astype(bool) if "valid_mask" in pred_npz else np.ones_like(tri, dtype=bool)
        rmask = _load_ref_mask(ref_dir / d / "reference_mask.npz", grid)
        ref_masks[d] = rmask

        ref_valid = rmask != 255
        pred_resolvable = (tri != 2) & pred_valid
        joint_valid = ref_valid & pred_resolvable

        p_pos = (tri == 1) & joint_valid
        r_pos = (rmask == 1) & joint_valid
        tp = int(np.sum(p_pos & r_pos))
        fp = int(np.sum(p_pos & ~r_pos))
        fn = int(np.sum(~p_pos & r_pos))

        unobs_ref_flood_px = int(np.sum((rmask == 1) & ref_valid & (~pred_resolvable)))
        total_ref_flood_px = int(np.sum((rmask == 1) & ref_valid))
        pred_cov = float(joint_valid.sum() / ref_valid.sum()) if ref_valid.any() else 0.0

        prec = tp / (tp + fp) if (tp + fp) else None
        rec = tp / (tp + fn) if (tp + fn) else None
        f1 = 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else None
        iou = tp / (tp + fp + fn) if (tp + fp + fn) else None
        bias = (tp + fp) / (tp + fn) if (tp + fn) else None

        p_ha, r_ha = float(p_pos.sum() * px_ha), float(r_pos.sum() * px_ha)
        pred_area_ha.append(p_ha)
        ref_area_ha.append(r_ha)
        per_epoch_rows.append({
            "date": d,
            "ref_valid_pixels": int(ref_valid.sum()),
            "joint_valid_pixels": int(joint_valid.sum()),
            "pred_resolvable_coverage": round(pred_cov, 4),
            "unobservable_ref_flood_px": unobs_ref_flood_px,
            "unobservable_ref_flood_frac": round(unobs_ref_flood_px / total_ref_flood_px, 4) if total_ref_flood_px else "NA",
            "tp": tp,
            "fp": fp,
            "fn_joint_valid": fn,
            "precision": round(prec, 4) if prec is not None else "NA",
            "recall": round(rec, 4) if rec is not None else "NA",
            "f1": round(f1, 4) if f1 is not None else "NA",
            "iou": round(iou, 4) if iou is not None else "NA",
            "area_bias": round(bias, 4) if bias is not None else "NA",
            "joint_valid_pred_area_ha": round(p_ha, 2),
            "joint_valid_ref_area_ha": round(r_ha, 2),
        })

    # Load frozen prediction tracks
    pred_gj = json.loads(pred_tracks_path.read_text(encoding="utf-8"))
    pred_geoms_by_date: dict[str, dict[str, tuple[str, object]]] = {d: {} for d in dates}
    pred_track_dates: dict[str, list[str]] = {}
    for feat in pred_gj["features"]:
        pr = feat["properties"]
        d, tid, pid = pr["date"], pr["track_id"], str(pr["polygon_id"])
        pred_geoms_by_date.setdefault(d, {})[pid] = (tid, shape(feat["geometry"]))
        pred_track_dates.setdefault(tid, []).append(d)

    # Check whether independent annotator objects + lineage exist
    lin_path = ref_dir / "reference_lineage.json"
    has_independent_lineage = lin_path.exists() and all((ref_dir / d / "reference_objects.geojson").exists() for d in dates)

    if has_independent_lineage:
        lin = json.loads(lin_path.read_text(encoding="utf-8"))
        ref_geoms_by_date: dict[str, dict[str, object]] = {}
        for d in dates:
            ref_geoms_by_date[d] = _load_reference_objects_geojson(ref_dir / d / "reference_objects.geojson", str(grid["crs"]))
        _validate_reference_lineage(dates, lin, ref_geoms_by_date)
        ref_tracks = lin["tracks"]
        ref_obj_to_tid = {(h["date"], str(h["polygon_id"])): rtid for rtid, rt in ref_tracks.items() for h in rt["history"]}

        matches = []
        for idx, d in enumerate(dates):
            ep_matches = _match_epoch_objects(ref_geoms_by_date[d], pred_geoms_by_date[d], min_match_iou)
            per_epoch_rows[idx]["ref_objects"] = len(ref_geoms_by_date[d])
            per_epoch_rows[idx]["pred_objects"] = len(pred_geoms_by_date[d])
            per_epoch_rows[idx]["matched_objects"] = len(ep_matches)
            for rpid, ptid in ep_matches:
                matches.append((d, ref_obj_to_tid.get((d, rpid), rpid), ptid))

        n_ref_dets = sum(len(v) for v in ref_geoms_by_date.values())
        n_pred_dets = sum(len(v) for v in pred_geoms_by_date.values())
        idm = track_identity_metrics(matches, n_ref_dets, n_pred_dets)

        # Require predeclared temporal-overlap fraction (>= min_track_overlap_fraction)
        # under optimal one-to-one track pairing before counting a track as recovered/correct.
        ref_ids = sorted(ref_tracks.keys())
        pred_ids = sorted(pred_track_dates.keys())
        n_ref_recovered = 0
        n_pred_correct = 0
        if ref_ids and pred_ids and matches:
            co = np.zeros((len(ref_ids), len(pred_ids)), dtype=float)
            for _d, rtid, ptid in matches:
                if rtid in ref_tracks and ptid in pred_track_dates:
                    co[ref_ids.index(rtid), pred_ids.index(ptid)] += 1.0
            rows_idx, cols_idx = linear_sum_assignment(-co)
            for i, j in zip(rows_idx, cols_idx):
                cnt = co[i, j]
                if cnt <= 0:
                    continue
                r_len = max(1, len(ref_tracks[ref_ids[i]]["history"]))
                p_len = max(1, len(pred_track_dates[pred_ids[j]]))
                if (cnt / r_len) >= min_track_overlap_fraction:
                    n_ref_recovered += 1
                if (cnt / p_len) >= min_track_overlap_fraction:
                    n_pred_correct += 1

        n_ref_tr, n_pred_tr = len(ref_tracks), len(pred_track_dates)
        tpr = track_precision_recall(n_pred_tr, n_pred_correct, n_ref_tr, n_ref_recovered)
        id_summary = {
            **tpr,
            "idf1": idm["idf1"],
            "id_switches": idm["id_switches"],
            "fragmentation_rate": idm["fragmented_reference_tracks"] / n_ref_tr if n_ref_tr else None,
            "merge_rate": idm["merged_predicted_tracks"] / n_pred_tr if n_pred_tr else None,
        }
        id_status = "EVALUATED"
    else:
        # Per-epoch connected-component object detection only; NO temporal identity metrics!
        for idx, d in enumerate(dates):
            cc_geoms = _extract_per_epoch_ref_components(ref_masks[d], grid)
            ep_matches = _match_epoch_objects(cc_geoms, pred_geoms_by_date[d], min_match_iou)
            per_epoch_rows[idx]["ref_objects"] = len(cc_geoms)
            per_epoch_rows[idx]["pred_objects"] = len(pred_geoms_by_date[d])
            per_epoch_rows[idx]["matched_objects"] = len(ep_matches)
        id_summary = {k: None for k in IDENTITY_METRICS}
        id_status = "NOT_EVALUATED_MISSING_INDEPENDENT_LINEAGE"

    area_m = area_trajectory_metrics(pred_area_ha, ref_area_ha)
    p_arr, r_arr = np.array(pred_area_ha), np.array(ref_area_ha)
    p_nz = [i for i, a in enumerate(p_arr) if a > 0]
    r_nz = [i for i, a in enumerate(r_arr) if a > 0]
    first_diff = (_parse_date(dates[p_nz[0]]) - _parse_date(dates[r_nz[0]])).days if (p_nz and r_nz) else None
    last_diff = (_parse_date(dates[p_nz[-1]]) - _parse_date(dates[r_nz[-1]])).days if (p_nz and r_nz) else None
    peak_err = (_parse_date(dates[int(np.argmax(p_arr))]) - _parse_date(dates[int(np.argmax(r_arr))])).days

    summary = {
        "status": "EVALUATED" if has_independent_lineage else "PARTIAL_PIXEL_AND_PER_EPOCH_ONLY",
        "identity_status": id_status,
        "prediction_tracks_sha256": actual_sha,
        "crs": str(grid["crs"]),
        **id_summary,
        "first_observed_epoch_diff_days": first_diff,
        "last_observed_epoch_diff_days": last_diff,
        "peak_date_error_days": peak_err,
        "joint_valid_area_mae_ha": area_m["mae"],
        "joint_valid_area_rmse_ha": area_m["rmse"],
        "joint_valid_area_correlation": area_m["correlation"],
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / "tracking_metrics.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["metric", "value", "status", "note"])
        for k in IDENTITY_METRICS:
            v = summary[k]
            note = f"sha256={actual_sha[:12]}" if has_independent_lineage else "Requires independent reference_lineage.json + reference_objects.geojson"
            w.writerow([k, v if v is not None else "NA", id_status, note])
        for k in TEMPORAL_AND_AREA_METRICS:
            v = summary[k]
            note = "Windowed 4-epoch span (does not bracket true pre-flood onset or full recession)" if "epoch_diff" in k else f"sha256={actual_sha[:12]}"
            w.writerow([k, v if v is not None else "NA", "EVALUATED", note])

    with open(out_dir / "event_metrics.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(per_epoch_rows[0].keys()))
        w.writeheader()
        w.writerows(per_epoch_rows)

    return {"status": summary["status"], "summary": summary, "per_epoch": per_epoch_rows}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict", action="store_true", help="Exit non-zero if independent reference masks are missing.")
    args = ap.parse_args()

    prov_path = OUT_DIR / "provenance_manifest.json"
    if not prov_path.exists():
        print("ERROR: missing provenance_manifest.json; run scripts/link_flood_tracks.py first.")
        return 2
    res = evaluate_against_reference(
        prov_path=prov_path,
        pred_tracks_path=OUT_DIR / "prediction_tracks.geojson",
        pred_dir=PRED_DIR,
        ref_dir=REF_DIR,
        out_dir=OUT_DIR,
    )
    if res["status"] == "NOT_EVALUATED_PENDING_INDEPENDENT_REFERENCE":
        print(f"Wrote {OUT_DIR / 'tracking_metrics.csv'} with NA (missing {len(res['missing'])} independent reference masks).")
        return 4 if args.strict else 0
    print(f"Evaluated tracking accuracy ({res['status']}): {res['summary']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
