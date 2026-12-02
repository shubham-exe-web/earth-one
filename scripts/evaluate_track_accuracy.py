#!/usr/bin/env python3
"""Evaluate frozen multi-epoch predicted tracks against independently prepared reference tracks.

Design guarantees:
1. Verifies SHA-256 of frozen `prediction_tracks.geojson` against `provenance_manifest.json`
   before inspecting any reference mask or reference lineage.
2. Refuses to fabricate real-world accuracy if independent reference masks are absent; writes
   `results/multiepoch_tracking/tracking_metrics.csv` with `NOT_EVALUATED_PENDING_INDEPENDENT_REFERENCE`.
3. When independent reference masks (`1=Flood, 0=Non-flood, 255=Unobservable/NoData`) exist:
   - Validates dimensions, CRS, and date alignment against `grid.json` and `provenance_manifest.json`.
   - Extracts or loads independently identified reference objects & reference tracks (from
     `reference_masks/<date>/reference_objects.geojson` + `reference_lineage.json` if provided,
     or connected components linked independently on reference masks alone).
   - Computes per-epoch spatial detection metrics (Precision, Recall, F1, IoU, Area Bias on `ref != 255`),
     object-level Hungarian matching per epoch, IDF1, ID switches, Track Precision/Recall,
     Fragmentation/Merge/Missed/False-track rates, Onset/Peak/Recession date errors, and
     Area Trajectory MAE, RMSE, and correlation.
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

from earth_one.tracking_association import Epoch, link_epochs  # noqa: E402
from earth_one.tracking_validation import (  # noqa: E402
    area_trajectory_metrics,
    track_identity_metrics,
    track_precision_recall,
)

BASE = ROOT / "data" / "multiepoch_flood" / "pakistan_indus_2022"
REF_DIR = BASE / "reference_masks"
PRED_DIR = BASE / "predictions"
OUT_DIR = ROOT / "results" / "multiepoch_tracking"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _parse_date(s: str) -> datetime:
    return datetime.strptime(s[:10], "%Y-%m-%d")


def _load_ref_mask(path: Path, expected_shape: tuple[int, int], expected_crs: str) -> np.ndarray:
    d = np.load(path)
    if "ref_mask" not in d:
        raise ValueError(f"{path} missing 'ref_mask' array")
    if "crs" in d and str(d["crs"].item()) != expected_crs:
        raise ValueError(f"{path} CRS {d['crs'].item()} != expected {expected_crs}")
    arr = d["ref_mask"].astype(np.uint8)
    if arr.shape != expected_shape:
        raise ValueError(f"{path} shape {arr.shape} != expected {expected_shape}")
    invalid_vals = set(np.unique(arr).tolist()) - {0, 1, 255}
    if invalid_vals:
        raise ValueError(f"{path} has invalid label codes {sorted(invalid_vals)} (allowed: 0, 1, 255)")
    return arr


def _extract_ref_objects_and_tracks(
    dates: list[str],
    ref_masks: dict[str, np.ndarray],
    ref_dir: Path,
    res_m: float,
    min_px: int = 50,
) -> tuple[dict[str, dict[str, object]], dict[str, list[dict]]]:
    """Return (per_date_geoms, ref_tracks_by_id).

    Prefers explicit annotator `reference_objects.geojson` + `reference_lineage.json`;
    falls back to 8-connected components on `ref_mask == 1` linked via `link_epochs`.
    """
    lin_path = ref_dir / "reference_lineage.json"
    if lin_path.exists():
        lin = json.loads(lin_path.read_text(encoding="utf-8"))
        per_date_geoms: dict[str, dict[str, object]] = {}
        for d in dates:
            gj = json.loads((ref_dir / d / "reference_objects.geojson").read_text(encoding="utf-8"))
            per_date_geoms[d] = {str(f["properties"]["object_id"]): shape(f["geometry"]) for f in gj["features"]}
        return per_date_geoms, lin["tracks"]

    from rasterio.features import shapes
    from rasterio.transform import from_bounds

    grid = json.loads((ref_dir.parent / "grid.json").read_text(encoding="utf-8"))
    tf = from_bounds(*grid["bounds_m"], grid["size"], grid["size"])
    epochs = []
    per_date_geoms = {}
    for d in dates:
        mask = ref_masks[d] == 1
        observed = bool(np.mean(ref_masks[d] != 255) >= 0.50)
        lab, n = ndi.label(mask, structure=np.ones((3, 3), int))
        sizes = ndi.sum(mask, lab, index=np.arange(1, n + 1)) if n else []
        keep = np.isin(lab, [i + 1 for i, s in enumerate(sizes) if s >= min_px])
        geoms = {}
        for geom, val in shapes(lab.astype(np.int32), mask=keep, transform=tf, connectivity=8):
            geoms[f"ref:{d}:{int(val)}"] = shape(geom)
        per_date_geoms[d] = geoms
        epochs.append(Epoch(d, observed, geoms))
    lin = link_epochs(epochs)
    return per_date_geoms, lin["tracks"]


def evaluate_against_reference(
    prov_path: Path,
    pred_tracks_path: Path,
    pred_dir: Path,
    ref_dir: Path,
    out_dir: Path,
    min_match_iou: float = 0.10,
) -> dict:
    prov = json.loads(prov_path.read_text(encoding="utf-8"))
    expected_sha = prov["outputs_sha256"]["prediction_tracks.geojson"]
    actual_sha = _sha256(pred_tracks_path)
    if expected_sha != actual_sha:
        raise RuntimeError("prediction_tracks.geojson hash mismatch vs frozen provenance_manifest.json!")

    dates = [e["date"] for e in prov["epochs"]]
    ref_files = [ref_dir / d / "reference_mask.npz" for d in dates]
    missing = [str(p) for p in ref_files if not p.exists()]
    if missing:
        metrics_csv = out_dir / "tracking_metrics.csv"
        out_dir.mkdir(parents=True, exist_ok=True)
        with open(metrics_csv, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["metric", "value", "status", "note"])
            for m in [
                "track_precision", "track_recall", "idf1", "id_switches",
                "fragmentation_rate", "merge_rate", "missed_event_rate", "false_track_rate",
                "onset_date_error_days", "peak_date_error_days", "recession_date_error_days",
                "area_mae_ha", "area_rmse_ha", "area_correlation",
            ]:
                w.writerow([m, "NA", "NOT_EVALUATED_PENDING_INDEPENDENT_REFERENCE",
                            f"Frozen prediction_tracks.geojson sha256={actual_sha[:12]}; missing {len(missing)}/{len(dates)} independent reference masks."])
        return {"status": "NOT_EVALUATED_PENDING_INDEPENDENT_REFERENCE", "missing": missing}

    crs0 = prov["epochs"][0]["crs"]
    ref_masks = {}
    per_epoch_rows = []
    pred_area_ha, ref_area_ha = [], []

    for ep in prov["epochs"]:
        d = ep["date"]
        pred_npz = np.load(pred_dir / d / "prediction.npz")
        tri = pred_npz["tri_state"]
        res_m = float(pred_npz["pixel_resolution_m"].item())
        rmask = _load_ref_mask(ref_dir / d / "reference_mask.npz", tri.shape, ep["crs"])
        ref_masks[d] = rmask

        valid = rmask != 255
        p_pos = (tri == 1) & valid
        r_pos = (rmask == 1) & valid
        tp = int(np.sum(p_pos & r_pos))
        fp = int(np.sum(p_pos & ~r_pos))
        fn = int(np.sum(~p_pos & r_pos))
        prec = tp / (tp + fp) if (tp + fp) else None
        rec = tp / (tp + fn) if (tp + fn) else None
        f1 = 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else None
        iou = tp / (tp + fp + fn) if (tp + fp + fn) else None
        bias = (tp + fp) / (tp + fn) if (tp + fn) else None
        px_ha = res_m * res_m / 1e4
        p_ha, r_ha = float(p_pos.sum() * px_ha), float(r_pos.sum() * px_ha)
        pred_area_ha.append(p_ha)
        ref_area_ha.append(r_ha)
        per_epoch_rows.append({
            "date": d, "valid_ref_pixels": int(valid.sum()), "tp": tp, "fp": fp, "fn": fn,
            "precision": round(prec, 4) if prec is not None else "NA",
            "recall": round(rec, 4) if rec is not None else "NA",
            "f1": round(f1, 4) if f1 is not None else "NA",
            "iou": round(iou, 4) if iou is not None else "NA",
            "area_bias": round(bias, 4) if bias is not None else "NA",
            "pred_area_ha": round(p_ha, 2), "ref_area_ha": round(r_ha, 2),
        })

    pred_gj = json.loads(pred_tracks_path.read_text(encoding="utf-8"))
    pred_geoms_by_date: dict[str, dict[str, tuple[str, object]]] = {d: {} for d in dates}
    pred_track_dates: dict[str, list[str]] = {}
    for feat in pred_gj["features"]:
        pr = feat["properties"]
        d, tid, pid = pr["date"], pr["track_id"], str(pr["polygon_id"])
        pred_geoms_by_date.setdefault(d, {})[pid] = (tid, shape(feat["geometry"]))
        pred_track_dates.setdefault(tid, []).append(d)

    ref_geoms_by_date, ref_tracks = _extract_ref_objects_and_tracks(dates, ref_masks, ref_dir, res_m)
    ref_obj_to_tid: dict[tuple[str, str], str] = {}
    for rtid, rt in ref_tracks.items():
        for h in rt["history"]:
            ref_obj_to_tid[(h["date"], str(h["polygon_id"]))] = rtid

    matches = []
    n_ref_dets = sum(len(v) for v in ref_geoms_by_date.values())
    n_pred_dets = sum(len(v) for v in pred_geoms_by_date.values())
    for d in dates:
        r_items = list(ref_geoms_by_date.get(d, {}).items())
        p_items = list(pred_geoms_by_date.get(d, {}).items())
        if not r_items or not p_items:
            continue
        cost = np.ones((len(r_items), len(p_items)))
        for i, (_rpid, rg) in enumerate(r_items):
            for j, (_ppid, (_ptid, pg)) in enumerate(p_items):
                inter = rg.intersection(pg).area
                union = rg.area + pg.area - inter
                iou = inter / union if union else 0.0
                cost[i, j] = 1.0 - iou
        rows, cols = linear_sum_assignment(cost)
        for i, j in zip(rows, cols):
            iou = 1.0 - cost[i, j]
            if iou >= min_match_iou:
                rtid = ref_obj_to_tid.get((d, r_items[i][0]), r_items[i][0])
                ptid = p_items[j][1][0]
                matches.append((d, rtid, ptid))

    idm = track_identity_metrics(matches, n_ref_dets, n_pred_dets)
    matched_ref = {m[1] for m in matches}
    matched_pred = {m[2] for m in matches}
    n_ref_tr = len(ref_tracks)
    n_pred_tr = len(pred_track_dates)
    tpr = track_precision_recall(n_pred_tr, len(matched_pred), n_ref_tr, len(matched_ref))
    frag_rate = idm["fragmented_reference_tracks"] / n_ref_tr if n_ref_tr else None
    merge_rate = idm["merged_predicted_tracks"] / n_pred_tr if n_pred_tr else None
    area_m = area_trajectory_metrics(pred_area_ha, ref_area_ha)

    p_arr, r_arr = np.array(pred_area_ha), np.array(ref_area_ha)
    p_nz = [i for i, a in enumerate(p_arr) if a > 0]
    r_nz = [i for i, a in enumerate(r_arr) if a > 0]
    onset_err = (_parse_date(dates[p_nz[0]]) - _parse_date(dates[r_nz[0]])).days if (p_nz and r_nz) else None
    peak_err = (_parse_date(dates[int(np.argmax(p_arr))]) - _parse_date(dates[int(np.argmax(r_arr))])).days
    rec_err = (_parse_date(dates[p_nz[-1]]) - _parse_date(dates[r_nz[-1]])).days if (p_nz and r_nz) else None

    summary = {
        "status": "EVALUATED",
        "prediction_tracks_sha256": actual_sha,
        "crs": crs0,
        **tpr,
        "idf1": idm["idf1"],
        "id_switches": idm["id_switches"],
        "fragmentation_rate": frag_rate,
        "merge_rate": merge_rate,
        "onset_date_error_days": onset_err,
        "peak_date_error_days": peak_err,
        "recession_date_error_days": rec_err,
        "area_mae_ha": area_m["mae"],
        "area_rmse_ha": area_m["rmse"],
        "area_correlation": area_m["correlation"],
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / "tracking_metrics.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["metric", "value", "status", "note"])
        for k, v in summary.items():
            if k in ("status", "prediction_tracks_sha256", "crs"):
                continue
            w.writerow([k, v if v is not None else "NA", "EVALUATED", f"sha256={actual_sha[:12]}"])

    with open(out_dir / "event_metrics.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(per_epoch_rows[0].keys()))
        w.writeheader()
        w.writerows(per_epoch_rows)

    return {"status": "EVALUATED", "summary": summary, "per_epoch": per_epoch_rows}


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
    if res["status"] != "EVALUATED":
        print(f"Wrote {OUT_DIR / 'tracking_metrics.csv'} with NA (missing {len(res['missing'])} independent reference masks).")
        return 4 if args.strict else 0
    print(f"Evaluated tracking accuracy: {res['summary']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
