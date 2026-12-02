"""Multi-epoch flood-object association (tracker v2.0.0, development only).

Differences from tracking.py v1.0.0:
  * global one-to-one assignment (Hungarian) instead of greedy per-polygon choice
  * explicit parent/child lineage for splits and merges
  * UNOBSERVED epochs (cloud / missing imagery) never resolve or terminate a track
  * a track is RESOLVED only after ``resolve_after`` consecutive *observed* epochs without a match

All geometries must already be in a metric CRS (e.g. the 10 m UTM grid CRS).
Cost: C_ij = w1 (1 - IoU) + w2 d / d_max + w3 |ln(A_j / A_i)|.
Weights and thresholds must be calibrated on development events and frozen
before any held-out evaluation.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import math

import numpy as np
from scipy.optimize import linear_sum_assignment

INELIGIBLE = 1e6


@dataclass(frozen=True)
class AssociationParams:
    iou_threshold: float = 0.20
    ios_threshold: float = 0.50  # intersection over smaller area (split/merge evidence)
    max_centroid_distance_m: float = 2000.0
    w_iou: float = 1.0
    w_dist: float = 0.5
    w_area: float = 0.25
    resolve_after: int = 2
    recession_area_drop: float = 0.10  # RECESSION if area fell >= 10% vs previous observation
    reappear_max_epochs: int = 3  # RESOLVED tracks may reappear for this many observed epochs


@dataclass
class Epoch:
    date: str
    observed: bool
    polygons: dict  # polygon_id -> shapely geometry (metric CRS)


@dataclass
class Track:
    track_id: str
    first_date: str
    state: str = "ACTIVE"  # ACTIVE | UNOBSERVED | RECESSION | RESOLVED | REAPPEARED | MERGED
    resolved_epochs_ago: int = 0
    parents: list = field(default_factory=list)  # [(parent_track_id, "split")]
    merged_into: str | None = None
    history: list = field(default_factory=list)  # [{date, polygon_id, area_m2}]
    missed: int = 0


def _pair_stats(a, b):
    inter = a.intersection(b).area
    union = a.area + b.area - inter
    iou = inter / union if union else 0.0
    ios = inter / min(a.area, b.area) if min(a.area, b.area) else 0.0
    dist = a.centroid.distance(b.centroid)
    return iou, ios, dist


def _cost(prev, cur, p: AssociationParams):
    iou, ios, dist = _pair_stats(prev, cur)
    eligible = iou >= p.iou_threshold or dist <= p.max_centroid_distance_m
    if not eligible:
        return INELIGIBLE
    area_term = abs(math.log(cur.area / prev.area)) if prev.area > 0 and cur.area > 0 else 0.0
    return p.w_iou * (1 - iou) + p.w_dist * min(dist / p.max_centroid_distance_m, 1.0) + p.w_area * area_term


def link_epochs(epochs: list[Epoch], params: AssociationParams | None = None) -> dict:
    p = params or AssociationParams()
    epochs = sorted(epochs, key=lambda e: e.date)
    tracks: dict[str, Track] = {}
    last_geom: dict[str, object] = {}  # track_id -> latest geometry
    edges: list[dict] = []
    n = 0

    def new_track(date):
        nonlocal n
        n += 1
        tid = f"EO2-{n:06d}"
        tracks[tid] = Track(track_id=tid, first_date=date)
        return tid

    for ep in epochs:
        live = [t for t, tr in tracks.items() if tr.state in ("ACTIVE", "UNOBSERVED", "RECESSION", "REAPPEARED")]
        if not ep.observed:
            for t in live:
                tracks[t].state = "UNOBSERVED"
            continue

        pids = list(ep.polygons)
        assigned: dict[str, str] = {}  # polygon_id -> track_id
        if live and pids:
            cost = np.full((len(live), len(pids)), INELIGIBLE)
            for i, t in enumerate(live):
                for j, pid in enumerate(pids):
                    cost[i, j] = _cost(last_geom[t], ep.polygons[pid], p)
            rows, cols = linear_sum_assignment(cost)
            for i, j in zip(rows, cols):
                if cost[i, j] < INELIGIBLE:
                    assigned[pids[j]] = live[i]

        matched_tracks = set(assigned.values())

        # Unassigned polygons: (1) reappearance of a recently RESOLVED track, (2) split child, (3) new track.
        resolved = [t for t, tr in tracks.items() if tr.state == "RESOLVED" and tr.resolved_epochs_ago <= p.reappear_max_epochs]
        reappeared = set()
        for pid in pids:
            if pid in assigned:
                continue
            geom = ep.polygons[pid]
            cands = [(_cost(last_geom[t], geom, p), t) for t in resolved if t not in reappeared]
            cands = [c for c in cands if c[0] < INELIGIBLE]
            if cands:
                _, t = min(cands)
                reappeared.add(t)
                assigned[pid] = t
                edges.append({"date": ep.date, "type": "reappear", "parent": t, "child": t})
                continue
            parent, best = None, 0.0
            for t in live:
                _, ios, _ = _pair_stats(last_geom[t], geom)
                if ios >= p.ios_threshold and ios > best:
                    parent, best = t, ios
            tid = new_track(ep.date)
            if parent is not None:
                tracks[tid].parents.append((parent, "split"))
                edges.append({"date": ep.date, "type": "split", "parent": parent, "child": tid})
            assigned[pid] = tid

        # Unmatched previous tracks overlapping an already-assigned polygon: merge.
        merged = set()
        for t in live:
            if t in matched_tracks:
                continue
            for pid, tid in assigned.items():
                if tid == t or tracks[tid].first_date == ep.date and tracks[tid].parents:
                    continue
                _, ios, _ = _pair_stats(last_geom[t], ep.polygons[pid])
                if ios >= p.ios_threshold:
                    tracks[t].state, tracks[t].merged_into = "MERGED", tid
                    edges.append({"date": ep.date, "type": "merge", "parent": t, "child": tid})
                    merged.add(t)
                    break

        for pid, tid in assigned.items():
            tr = tracks[tid]
            area = float(ep.polygons[pid].area)
            prev_area = tr.history[-1]["area_m2"] if tr.history else None
            if tid in reappeared:
                tr.state = "REAPPEARED"
            elif prev_area and area <= prev_area * (1 - p.recession_area_drop):
                tr.state = "RECESSION"
            else:
                tr.state = "ACTIVE"
            tr.missed, tr.resolved_epochs_ago = 0, 0
            tr.history.append({"date": ep.date, "polygon_id": pid, "area_m2": float(ep.polygons[pid].area)})
            last_geom[tid] = ep.polygons[pid]

        # Observed epoch without a match: count misses; resolve only after enough clear misses.
        for t in live:
            if t in matched_tracks or t in merged:
                continue
            tracks[t].missed += 1
            tracks[t].resolved_epochs_ago = 0
            if tracks[t].missed >= p.resolve_after:
                tracks[t].state = "RESOLVED"
        for t, tr in tracks.items():
            if tr.state == "RESOLVED" and t not in matched_tracks:
                tr.resolved_epochs_ago += 1

    return {
        "schema": "earth_one_event_lineage_v2.0",
        "tracker_version": "2.0.0",
        "parameters": p.__dict__,
        "tracks": {k: v.__dict__ for k, v in tracks.items()},
        "lineage_edges": edges,
    }
