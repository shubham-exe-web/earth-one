#!/usr/bin/env python3
"""Link PREDICTED flood polygons across epochs with tracker v2 and freeze the prediction tracks.

Reads  data/multiepoch_flood/pakistan_indus_2022/predictions/<date>/{event_polygons.geojson,meta.json}
Writes results/multiepoch_tracking/{prediction_tracks.geojson, track_lineage.json,
        association_costs.csv, provenance_manifest.json}

This script NEVER reads reference_masks/. Reference matching happens only in
evaluate_track_accuracy.py, after prediction_tracks.geojson has been frozen (hash recorded here).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path

from shapely.geometry import mapping, shape

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from earth_one.tracking_association import INELIGIBLE, AssociationParams, Epoch, _cost, _pair_stats, link_epochs  # noqa: E402

BASE = ROOT / "data" / "multiepoch_flood" / "pakistan_indus_2022"
OUT = ROOT / "results" / "multiepoch_tracking"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--params-json", default=None, help="frozen AssociationParams (calibrated on development data only)")
    args = ap.parse_args()
    params = AssociationParams(**json.loads(Path(args.params_json).read_text())) if args.params_json else AssociationParams()

    dates = sorted(p.name for p in (BASE / "predictions").iterdir() if (p / "meta.json").exists())
    if len(dates) < 2:
        print("ERROR: need >= 2 processed epochs (run run_multiepoch_flood.py)")
        return 2
    epochs, metas, polys = [], {}, {}
    for d in dates:
        meta = json.loads((BASE / "predictions" / d / "meta.json").read_text())
        gj = json.loads((BASE / "predictions" / d / "event_polygons.geojson").read_text())
        geoms = {f"{d}:{f['properties']['event_id']}": shape(f["geometry"]) for f in gj["features"]}
        epochs.append(Epoch(d, bool(meta["epoch_observed"]), geoms))
        metas[d], polys[d] = meta, geoms

    lineage = link_epochs(epochs, params)
    OUT.mkdir(parents=True, exist_ok=True)

    # association costs (all candidate pairs between consecutive observed epochs; audit trail)
    with open(OUT / "association_costs.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date_prev", "date_cur", "polygon_prev", "polygon_cur", "iou", "ios", "centroid_dist_m", "cost", "eligible"])
        obs = [e for e in epochs if e.observed]
        for a, b in zip(obs, obs[1:]):
            for pa, ga in a.polygons.items():
                for pb, gb in b.polygons.items():
                    iou, ios, dist = _pair_stats(ga, gb)
                    c = _cost(ga, gb, params)
                    if c < INELIGIBLE or iou > 0 or ios > 0:
                        w.writerow([a.date, b.date, pa, pb, f"{iou:.4f}", f"{ios:.4f}", f"{dist:.1f}", f"{c:.4f}", c < INELIGIBLE])

    crs = metas[dates[0]]["crs"]
    feats = []
    for tid, t in lineage["tracks"].items():
        for h in t["history"]:
            feats.append({"type": "Feature", "geometry": mapping(polys[h["date"]][h["polygon_id"]]),
                          "properties": {"track_id": tid, "date": h["date"], "polygon_id": h["polygon_id"],
                                         "area_m2": h["area_m2"], "track_state_final": t["state"]}})
    (OUT / "prediction_tracks.geojson").write_text(json.dumps({
        "type": "FeatureCollection", "crs": {"type": "name", "properties": {"name": crs}}, "features": feats}))
    (OUT / "track_lineage.json").write_text(json.dumps(lineage, indent=2))

    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    except Exception:
        commit = "unknown"
    manifest = {
        "schema": "earth_one_multiepoch_provenance_v1",
        "git_commit": commit, "tracker_version": lineage["tracker_version"], "association_params": params.__dict__,
        "epochs": [{"date": d, "observed": metas[d]["epoch_observed"], "valid_fraction": metas[d]["valid_fraction"],
                    "s1_item_ids": metas[d]["s1_item_ids"], "baseline_item_ids": metas[d]["baseline_item_ids"],
                    "relative_orbit": metas[d]["s1_relative_orbit"], "orbit_state": metas[d]["s1_orbit_state"],
                    "crs": metas[d]["crs"], "grid_bounds_m": metas[d]["grid_bounds_m"],
                    "operative_config_sha256": metas[d]["operative_config_sha256"],
                    "prediction_npz_sha256": metas[d]["prediction_npz_sha256"],
                    "event_polygons_sha256": metas[d]["event_polygons_sha256"]} for d in dates],
        "outputs_sha256": {n: _sha(OUT / n) for n in ("prediction_tracks.geojson", "track_lineage.json", "association_costs.csv")},
        "reference_masks_accessed": False,
        "note": "Prediction tracks are frozen at this hash BEFORE any reference trajectory is loaded.",
    }
    (OUT / "provenance_manifest.json").write_text(json.dumps(manifest, indent=2))
    n_edges = {k: sum(1 for e in lineage["lineage_edges"] if e["type"] == k) for k in ("split", "merge", "reappear")}
    print(f"Linked {len(dates)} epochs -> {len(lineage['tracks'])} predicted tracks; lineage edges {n_edges}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
