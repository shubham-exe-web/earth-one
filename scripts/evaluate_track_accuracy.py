#!/usr/bin/env python3
"""Evaluate frozen multi-epoch predicted tracks against independently prepared reference tracks.

Design guarantees:
1. Reads frozen `results/multiepoch_tracking/provenance_manifest.json` and verifies SHA-256 of
   `prediction_tracks.geojson` before touching any reference file.
2. Refuses to fabricate real-world accuracy if independent reference masks are absent; writes
   `results/multiepoch_tracking/tracking_metrics.csv` with `NOT_EVALUATED_PENDING_INDEPENDENT_REFERENCE`.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REF_DIR = ROOT / "data" / "multiepoch_flood" / "pakistan_indus_2022" / "reference_masks"
OUT_DIR = ROOT / "results" / "multiepoch_tracking"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict", action="store_true", help="Exit non-zero if independent reference masks are missing.")
    args = ap.parse_args()

    prov_path = OUT_DIR / "provenance_manifest.json"
    if not prov_path.exists():
        print("ERROR: missing provenance_manifest.json; run scripts/link_flood_tracks.py first.")
        return 2

    prov = json.loads(prov_path.read_text(encoding="utf-8"))
    expected_sha = prov["outputs_sha256"]["prediction_tracks.geojson"]
    actual_sha = _sha256(OUT_DIR / "prediction_tracks.geojson")
    if expected_sha != actual_sha:
        print("ERROR: prediction_tracks.geojson hash mismatch vs frozen provenance_manifest.json!")
        return 3

    dates = [e["date"] for e in prov["epochs"]]
    ref_files = [REF_DIR / d / "reference_mask.npz" for d in dates]
    missing = [str(p.relative_to(ROOT)) for p in ref_files if not p.exists()]

    if missing:
        metrics_csv = OUT_DIR / "tracking_metrics.csv"
        with open(metrics_csv, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["metric", "value", "status", "note"])
            for m in [
                "track_precision",
                "track_recall",
                "idf1",
                "id_switches",
                "fragmentation_rate",
                "merge_rate",
                "missed_event_rate",
                "false_track_rate",
                "onset_date_error_days",
                "peak_date_error_days",
                "recession_date_error_days",
                "area_mae_ha",
                "area_rmse_ha",
                "area_correlation",
            ]:
                w.writerow([
                    m,
                    "NA",
                    "NOT_EVALUATED_PENDING_INDEPENDENT_REFERENCE",
                    f"Frozen prediction_tracks.geojson sha256={actual_sha[:12]}; missing {len(missing)}/{len(dates)} independent reference masks.",
                ])
        print(f"Wrote {metrics_csv} with NA (missing {len(missing)}/{len(dates)} independent reference masks).")
        return 4 if args.strict else 0

    print("All reference masks present; ready for independent reference-vs-prediction evaluation.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
