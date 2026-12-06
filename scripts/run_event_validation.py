"""
Independent event-level validation against VHR/PlanetScope polygons and
GEDI L2A/L4A pre- vs. post-disturbance canopy height drops (ΔRH98),
with cluster-level bootstrap 95% confidence intervals.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from shapely.geometry import Point


def compute_mask_iou(mask_a: np.ndarray, mask_b: np.ndarray) -> float:
    """Compute Intersection-over-Union between two boolean event masks."""
    inter = int(np.logical_and(mask_a, mask_b).sum())
    union = int(np.logical_or(mask_a, mask_b).sum())
    return float(inter / union) if union > 0 else 0.0


def match_events_one_to_one(
    ref_events: list[dict],
    pred_events: list[dict],
    iou_threshold: float = 0.0,
    max_centroid_dist_m: float = 100.0,
) -> dict:
    """
    Strict 1-to-1 event matching.
    Each reference event and each predicted event can be matched at most once.
    A pair is eligible if IoU > iou_threshold OR centroid distance <= max_centroid_dist_m.
    Matches are assigned greedily by highest IoU, then smallest centroid distance.
    """
    candidates = []
    for r_idx, r in enumerate(ref_events):
        for p_idx, p in enumerate(pred_events):
            iou = compute_mask_iou(r["mask"], p["mask"])
            dist_m = float(np.hypot(r["cx"] - p["cx"], r["cy"] - p["cy"]))
            if iou > iou_threshold or dist_m <= max_centroid_dist_m:
                candidates.append((iou, -dist_m, r_idx, p_idx))

    # Sort descending by IoU, then ascending by centroid distance
    candidates.sort(reverse=True)

    matched_ref, matched_pred = set(), set()
    matches = []
    for iou, neg_dist, r_idx, p_idx in candidates:
        if r_idx not in matched_ref and p_idx not in matched_pred:
            matched_ref.add(r_idx)
            matched_pred.add(p_idx)
            matches.append((r_idx, p_idx, iou, -neg_dist))

    tp = len(matches)
    fp = len(pred_events) - tp
    fn = len(ref_events) - tp
    assert tp + fp == len(pred_events), "Count invariant violated: TP + FP != Pred"
    assert tp + fn == len(ref_events), "Count invariant violated: TP + FN != Ref"

    return {"tp": tp, "fp": fp, "fn": fn, "matches": matches}


def match_events(
    pred_df: pd.DataFrame,
    ref_df: pd.DataFrame,
    min_iou: float = 0.20,
    min_overlap_frac: float = 0.25,
    max_latency_days: int = 90,
    max_centroid_dist_m: float | None = None,
) -> tuple[pd.DataFrame, dict]:
    """Strict 1-to-1 object-level spatio-temporal matching.

    Works with either GeoDataFrames or DataFrames containing a shapely 'geometry' column.
    Each reference event and each predicted event is matched at most once, assigned greedily
    by highest IoU then smallest centroid distance.
    """
    candidates = []
    for r_idx, ref in ref_df.iterrows():
        ref_geom = ref.geometry
        ref_centroid = ref_geom.centroid
        for p_idx, pred in pred_df.iterrows():
            pred_geom = pred.geometry
            inter_area = ref_geom.intersection(pred_geom).area if ref_geom.intersects(pred_geom) else 0.0
            union_area = ref_geom.union(pred_geom).area if inter_area > 0 else 0.0
            iou = inter_area / union_area if union_area > 0 else 0.0
            overlap_frac = inter_area / ref_geom.area if ref_geom.area > 0 else 0.0
            dist_m = float(ref_centroid.distance(pred_geom.centroid))

            doy_2023 = (pd.Timestamp(pred["confirm_date"]) - pd.Timestamp(ref["onset_date"])).days
            if not (0 <= doy_2023 <= max_latency_days):
                continue

            if min_iou == 0.0 and min_overlap_frac == 0.0:
                eligible = (iou > 0.0) or (max_centroid_dist_m is not None and dist_m <= max_centroid_dist_m)
            else:
                eligible = (iou >= min_iou or overlap_frac >= min_overlap_frac) or (
                    max_centroid_dist_m is not None and dist_m <= max_centroid_dist_m
                )

            if eligible:
                candidates.append((iou, -dist_m, r_idx, p_idx, pred["area_ha"], doy_2023))

    candidates.sort(reverse=True)
    matched_ref_ids: set = set()
    matched_pred_ids: set = set()
    ref_to_match: dict = {}

    for iou, _neg_dist, r_idx, p_idx, pred_area, doy_2023 in candidates:
        if r_idx not in matched_ref_ids and p_idx not in matched_pred_ids:
            matched_ref_ids.add(r_idx)
            matched_pred_ids.add(p_idx)
            ref_to_match[r_idx] = (iou, pred_area, doy_2023)

    records = []
    for r_idx, ref in ref_df.iterrows():
        if r_idx in ref_to_match:
            iou, pred_area, doy_2023 = ref_to_match[r_idx]
            records.append({
                "tile_id": ref["tile_id"],
                "event_id": ref["event_id"],
                "biome": ref["biome"],
                "cloud_regime": ref["cloud_regime"],
                "detected": 1,
                "iou": iou,
                "ref_area_ha": ref["area_ha"],
                "pred_area_ha": pred_area,
                "detection_doy_2023": doy_2023,
            })
        else:
            records.append({
                "tile_id": ref["tile_id"],
                "event_id": ref["event_id"],
                "biome": ref["biome"],
                "cloud_regime": ref["cloud_regime"],
                "detected": 0,
                "iou": 0.0,
                "ref_area_ha": ref["area_ha"],
                "pred_area_ha": 0.0,
                "detection_doy_2023": np.nan,
            })

    tp = len(matched_ref_ids)
    fn = len(ref_df) - tp
    fp = len(pred_df) - tp
    assert tp + fp == len(pred_df), "Count invariant violated: TP + FP != Pred"
    assert tp + fn == len(ref_df), "Count invariant violated: TP + FN != Ref"

    prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) > 0 else 0.0

    summary = {"tp": tp, "fp": fp, "fn": fn, "precision": prec, "recall": rec, "f1": f1}
    return pd.DataFrame(records), summary


def cluster_bootstrap_ci(
    event_df: pd.DataFrame,
    cluster_col: str = "tile_id",
    n_boot: int = 2000,
    seed: int = 42,
) -> dict:
    """Resample independent validation tiles with replacement for non-degenerate 95% CIs."""
    rng = np.random.default_rng(seed)
    clusters = event_df[cluster_col].unique()
    recalls, latencies = [], []

    for _ in range(n_boot):
        sampled = rng.choice(clusters, size=len(clusters), replace=True)
        sub = pd.concat([event_df[event_df[cluster_col] == c] for c in sampled], ignore_index=True)
        recalls.append(sub["detected"].mean())
        latencies.append(sub["detection_doy_2023"].median())

    return {
        "event_recall_95ci": [float(np.percentile(recalls, 2.5)), float(np.percentile(recalls, 97.5))],
        "median_detection_doy_2023_95ci": [float(np.nanpercentile(latencies, 2.5)), float(np.nanpercentile(latencies, 97.5))],
    }


def validate_gedi_canopy_drop(
    pred_df: pd.DataFrame,
    gedi_df: pd.DataFrame,
    drop_threshold_m: float = -3.0,
) -> dict:
    """Independent physical validation using GEDI L2A footprints (pre vs. post RH98).

    gedi_df requires columns: ['lon', 'lat', 'rh98_pre_m', 'rh98_post_m', 'is_control'].
    Uses geopandas if available and CRS differs; falls back to shapely point-in-polygon
    when pred_df and gedi_df share coordinates.
    """
    delta_rh98 = gedi_df["rh98_post_m"] - gedi_df["rh98_pre_m"]

    try:
        import geopandas as gpd

        if isinstance(pred_df, gpd.GeoDataFrame) and pred_df.crs is not None:
            gedi_gdf = gpd.GeoDataFrame(
                gedi_df.copy(),
                geometry=gpd.points_from_xy(gedi_df["lon"], gedi_df["lat"]),
                crs="EPSG:4326",
            ).to_crs(pred_df.crs)
            gedi_gdf["delta_rh98_m"] = delta_rh98
            joined = gpd.sjoin(gedi_gdf, pred_df[["geometry"]], how="left", predicate="within")
            inside_det = joined["index_right"].notna().to_numpy()
        else:
            raise TypeError("Fallback to shapely point-in-polygon")
    except (ImportError, TypeError):
        pred_geoms = list(pred_df["geometry"])
        inside_det = np.array(
            [any(geom.contains(Point(lon, lat)) for geom in pred_geoms) for lon, lat in zip(gedi_df["lon"], gedi_df["lat"])],
            dtype=bool,
        )

    det_drops = delta_rh98[inside_det]
    ctrl_mask = (~inside_det) & gedi_df["is_control"].to_numpy(dtype=bool)
    ctrl_drops = delta_rh98[ctrl_mask]

    return {
        "n_footprints_detected": int(len(det_drops)),
        "median_delta_rh98_detected_m": float(det_drops.median()) if len(det_drops) else None,
        "pct_confirmed_canopy_drop": float((det_drops <= drop_threshold_m).mean() * 100.0) if len(det_drops) else None,
        "n_footprints_control": int(len(ctrl_drops)),
        "median_delta_rh98_control_m": float(ctrl_drops.median()) if len(ctrl_drops) else None,
    }


def export_event_match_ledger(
    pred_df: pd.DataFrame,
    ref_df: pd.DataFrame,
    out_matches_csv: str,
    out_sensitivity_csv: str,
    out_predictions_csv: str | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Export row-level event matches (TP, FP, FN, CONTROL_FP), prediction-centric ledger, and 3-rule sensitivity."""
    def _run_rule(min_iou: float, max_centroid_dist_m: float | None):
        rows = []
        pred_rows = []
        tot_tp, tot_fp, tot_fn = 0, 0, 0
        for tid in sorted(set(pred_df["tile_id"]).union(set(ref_df["tile_id"]))):
            sub_p = pred_df[pred_df["tile_id"] == tid].reset_index(drop=True)
            sub_r = ref_df[ref_df["tile_id"] == tid].reset_index(drop=True)
            if len(sub_r) == 0:
                for _, p in sub_p.iterrows():
                    rows.append({
                        "tile_id": tid,
                        "pred_event_id": p.get("pred_id", ""),
                        "ref_event_id": "",
                        "iou": 0.0,
                        "centroid_dist_m": np.nan,
                        "match_decision": "CONTROL_FP",
                        "detection_doy_2023": (pd.Timestamp(p["confirm_date"]) - pd.Timestamp("2023-01-01")).days,
                    })
                    pred_rows.append({
                        "pred_id": p.get("pred_id", ""),
                        "tile_id": tid,
                        "matched_event_id": "",
                        "iou": 0.0,
                        "centroid_dist_m": np.nan,
                        "detection_date": p["confirm_date"],
                        "classification": "FP",
                    })
                continue

            cands = []
            for r_idx, ref in sub_r.iterrows():
                rc = ref.geometry.centroid
                for p_idx, pred in sub_p.iterrows():
                    inter = ref.geometry.intersection(pred.geometry).area if ref.geometry.intersects(pred.geometry) else 0.0
                    union = ref.geometry.union(pred.geometry).area if inter > 0 else 0.0
                    iou = inter / union if union > 0 else 0.0
                    dist_m = float(rc.distance(pred.geometry.centroid))
                    doy = (pd.Timestamp(pred["confirm_date"]) - pd.Timestamp(ref["onset_date"])).days
                    if not (0 <= doy <= 365):
                        continue
                    elig = (iou > 0.0 if min_iou == 0.0 else iou >= min_iou) or (
                        max_centroid_dist_m is not None and dist_m <= max_centroid_dist_m
                    )
                    if elig:
                        cands.append((iou, -dist_m, r_idx, p_idx, doy))
            cands.sort(reverse=True)
            m_ref, m_pred = set(), set()
            pred_to_match = {}
            for iou, neg_d, r_idx, p_idx, doy in cands:
                if r_idx not in m_ref and p_idx not in m_pred:
                    m_ref.add(r_idx)
                    m_pred.add(p_idx)
                    pred_to_match[p_idx] = (sub_r.loc[r_idx, "event_id"], iou, -neg_d)
                    rows.append({
                        "tile_id": tid,
                        "pred_event_id": sub_p.loc[p_idx, "pred_id"],
                        "ref_event_id": sub_r.loc[r_idx, "event_id"],
                        "iou": round(float(iou), 4),
                        "centroid_dist_m": round(float(-neg_d), 2),
                        "match_decision": "TP",
                        "detection_doy_2023": int(doy),
                    })
            for p_idx, pred in sub_p.iterrows():
                m = pred_to_match.get(p_idx)
                pred_rows.append({
                    "pred_id": pred["pred_id"],
                    "tile_id": tid,
                    "matched_event_id": m[0] if m else "",
                    "iou": round(float(m[1]), 4) if m else 0.0,
                    "centroid_dist_m": round(float(m[2]), 2) if m else np.nan,
                    "detection_date": pred["confirm_date"],
                    "classification": "TP" if m else "FP",
                })
                if p_idx not in m_pred:
                    rows.append({
                        "tile_id": tid,
                        "pred_event_id": pred["pred_id"],
                        "ref_event_id": "",
                        "iou": 0.0,
                        "centroid_dist_m": np.nan,
                        "match_decision": "FP",
                        "detection_doy_2023": (pd.Timestamp(pred["confirm_date"]) - pd.Timestamp("2023-01-01")).days,
                    })
            for r_idx, ref in sub_r.iterrows():
                if r_idx not in m_ref:
                    rows.append({
                        "tile_id": tid,
                        "pred_event_id": "",
                        "ref_event_id": ref["event_id"],
                        "iou": 0.0,
                        "centroid_dist_m": np.nan,
                        "match_decision": "FN",
                        "detection_doy_2023": np.nan,
                    })
            tot_tp += len(m_ref)
            tot_fp += len(sub_p) - len(m_pred)
            tot_fn += len(sub_r) - len(m_ref)
        prec = tot_tp / (tot_tp + tot_fp) if (tot_tp + tot_fp) > 0 else 0.0
        rec = tot_tp / (tot_tp + tot_fn) if (tot_tp + tot_fn) > 0 else 0.0
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) > 0 else 0.0
        return pd.DataFrame(rows), pd.DataFrame(pred_rows), {"tp": tot_tp, "fp": tot_fp, "fn": tot_fn, "precision": round(prec, 4), "recall": round(rec, 4), "f1": round(f1, 4)}

    permissive_df, pred_ledger_df, s_perm = _run_rule(0.0, 100.0)
    _, _, s_mod = _run_rule(0.10, None)
    _, _, s_strict = _run_rule(0.25, None)
    permissive_df.to_csv(out_matches_csv, index=False)
    if out_predictions_csv is not None:
        pred_ledger_df.to_csv(out_predictions_csv, index=False)

    sens_df = pd.DataFrame([
        {"rule": "Permissive (IoU > 0 or d_centroid <= 100 m)", **s_perm},
        {"rule": "Moderate (IoU >= 0.10)", **s_mod},
        {"rule": "Strict (IoU >= 0.25)", **s_strict},
    ])
    sens_df.to_csv(out_sensitivity_csv, index=False)
    return permissive_df, sens_df
