#!/usr/bin/env python3
"""Synthetic validation of tracker v2 (known ground-truth identities).

Tests BOTH unit-scale (`max_centroid_distance_m=50`) and production-scale
(`max_centroid_distance_m=2000`, matching `provenance_manifest.json`) configurations,
including false-association stress tests at the 2 km scale.

THESE ARE SOFTWARE-CORRECTNESS CHECKS ONLY. They are not, and must never be reported as,
real-world track precision / recall. Output: results/multiepoch_tracking/synthetic_validation_results.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from shapely.geometry import box

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from earth_one.tracking_association import AssociationParams, Epoch, link_epochs  # noqa: E402
from earth_one.tracking_validation import track_identity_metrics, track_precision_recall  # noqa: E402

P_UNIT = AssociationParams(max_centroid_distance_m=50.0)
P_PROD = AssociationParams()  # production defaults: 2000.0 m max centroid distance


def E(d, polys, obs=True):
    return Epoch(d, obs, polys)


def _states(out):
    return {k: v["state"] for k, v in out["tracks"].items()}


def _identity(out, truth):
    """truth: {epoch_date: {polygon_id: true_id}} -> identity metrics + track precision/recall."""
    pid_to_track = {(h["date"], h["polygon_id"]): tid for tid, t in out["tracks"].items() for h in t["history"]}
    matches, n_ref = [], 0
    for d, m in truth.items():
        for pid, true_id in m.items():
            n_ref += 1
            tid = pid_to_track.get((d, pid))
            if tid:
                matches.append((d, true_id, tid))
    n_pred = sum(len(t["history"]) for t in out["tracks"].values())
    idm = track_identity_metrics(matches, n_ref, n_pred)
    true_tracks = {m[1] for m in matches}
    all_true = {tid for m in truth.values() for tid in m.values()}
    correct_pred = {m[2] for m in matches}
    pr = track_precision_recall(len(out["tracks"]), len(correct_pred), len(all_true), len(true_tracks))
    return {**idm, **pr}


def scenario_continuation():
    eps = [E("d1", {"a": box(0, 0, 100, 100), "b": box(300, 0, 400, 100)}),
           E("d2", {"a": box(10, 0, 110, 100), "b": box(305, 0, 405, 100)}),
           E("d3", {"a": box(20, 0, 120, 100), "b": box(310, 0, 410, 100)})]
    out = link_epochs(eps, P_UNIT)
    truth = {d: {"a": "A", "b": "B"} for d in ("d1", "d2", "d3")}
    m = _identity(out, truth)
    return out, m, m["idf1"] == 1.0 and m["id_switches"] == 0 and not out["lineage_edges"]


def scenario_split_merge():
    out = link_epochs([E("d1", {"a": box(0, 0, 200, 100)}),
                       E("d2", {"x": box(0, 0, 90, 100), "y": box(110, 0, 200, 100)}),
                       E("d3", {"z": box(0, 0, 200, 100)})], P_UNIT)
    types = [e["type"] for e in out["lineage_edges"]]
    return out, {"edges": types}, types.count("split") == 1 and types.count("merge") >= 1


def scenario_disappearance_and_reappearance():
    eps = [E("d1", {"a": box(0, 0, 100, 100)}), E("d2", {}), E("d3", {}),
           E("d4", {"a": box(0, 0, 100, 100)})]
    out = link_epochs(eps, P_UNIT)
    tr = list(out["tracks"].values())
    ok = len(tr) == 1 and tr[0]["state"] == "REAPPEARED" and any(e["type"] == "reappear" for e in out["lineage_edges"])
    return out, {"final_state": tr[0]["state"] if tr else None}, ok


def scenario_blackout_not_resolution():
    eps = [E("d1", {"a": box(0, 0, 100, 100)}), E("d2", {}, obs=False), E("d3", {}, obs=False),
           E("d4", {"a": box(0, 0, 100, 100)})]
    out = link_epochs(eps, P_UNIT)
    tr = list(out["tracks"].values())
    return out, {"n_tracks": len(tr), "state": tr[0]["state"]}, len(tr) == 1 and tr[0]["state"] == "ACTIVE" and len(tr[0]["history"]) == 2


def scenario_recession_state():
    eps = [E("d1", {"a": box(0, 0, 200, 100)}), E("d2", {"a": box(0, 0, 150, 100)})]
    out = link_epochs(eps, P_UNIT)
    s = list(_states(out).values())[0]
    return out, {"state": s}, s == "RECESSION"


def scenario_false_detections():
    """Persistent real event + isolated one-epoch noise polygons: noise must not link to the real track."""
    eps = [E("d1", {"a": box(0, 0, 100, 100), "n1": box(5000, 5000, 5020, 5020)}),
           E("d2", {"a": box(5, 0, 105, 100), "n2": box(9000, 100, 9020, 120)}),
           E("d3", {"a": box(10, 0, 110, 100)})]
    out = link_epochs(eps, P_UNIT)
    truth = {"d1": {"a": "A"}, "d2": {"a": "A"}, "d3": {"a": "A"}}
    m = _identity(out, truth)
    n_single = sum(1 for t in out["tracks"].values() if len(t["history"]) == 1)
    return out, {**m, "single_epoch_false_tracks": n_single}, m["id_switches"] == 0 and n_single == 2


def scenario_prod_2km_continuation_and_isolation():
    """Production 2,000 m config: two basins 4 km apart stay isolated; within 1.5 km drift links cleanly."""
    eps = [E("d1", {"a": box(0, 0, 500, 500), "b": box(4500, 0, 5000, 500)}),
           E("d2", {"a": box(300, 0, 800, 500), "b": box(4400, 0, 4900, 500)}),
           E("d3", {"a": box(350, 0, 850, 500), "b": box(4450, 0, 4950, 500)})]
    out = link_epochs(eps, P_PROD)
    truth = {d: {"a": "A", "b": "B"} for d in ("d1", "d2", "d3")}
    m = _identity(out, truth)
    return out, m, m["idf1"] == 1.0 and m["id_switches"] == 0 and len(out["tracks"]) == 2


def scenario_prod_2km_false_association_guard():
    """Production 2,000 m config: disjoint polygon > 2,000 m away must NOT be linked to an unrelated track."""
    eps = [E("d1", {"a": box(0, 0, 400, 400)}),
           E("d2", {"noise": box(2600, 0, 3000, 400)})]  # centroid dist = 2,600 m > 2,000 m
    out = link_epochs(eps, P_PROD)
    ok = len(out["tracks"]) == 2 and all(len(t["history"]) == 1 for t in out["tracks"].values())
    return out, {"n_tracks": len(out["tracks"])}, ok


SCENARIOS = {
    "continuation_two_events": scenario_continuation,
    "split_then_merge": scenario_split_merge,
    "disappearance_then_reappearance": scenario_disappearance_and_reappearance,
    "satellite_blackout_not_resolution": scenario_blackout_not_resolution,
    "recession_state": scenario_recession_state,
    "false_detections_isolated": scenario_false_detections,
    "prod_2km_continuation_and_isolation": scenario_prod_2km_continuation_and_isolation,
    "prod_2km_false_association_guard": scenario_prod_2km_false_association_guard,
}


def main() -> int:
    results = {}
    for name, fn in SCENARIOS.items():
        _out, metrics, ok = fn()
        results[name] = {"passed": bool(ok), "metrics": metrics}
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {metrics}")
    payload = {
        "schema": "earth_one_tracker_synthetic_validation_v2",
        "tracker_version": "2.0.0",
        "warning": "Synthetic software-correctness checks only; NOT real-world tracking accuracy.",
        "unit_parameters": P_UNIT.__dict__,
        "production_parameters": P_PROD.__dict__,
        "all_passed": all(r["passed"] for r in results.values()),
        "scenarios": results,
    }
    out_path = ROOT / "results" / "multiepoch_tracking" / "synthetic_validation_results.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2))
    return 0 if payload["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
