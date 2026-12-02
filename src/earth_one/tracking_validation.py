"""Track-accuracy metrics for multi-epoch flood tracking.

Inputs are *independent* reference tracks and predicted tracks expressed as
per-epoch detections. Nothing here may be run on prediction-vs-prediction data
and reported as accuracy.
"""

from __future__ import annotations

import numpy as np
from scipy.optimize import linear_sum_assignment


def area_trajectory_metrics(pred_area, ref_area) -> dict:
    pred, ref = np.asarray(pred_area, float), np.asarray(ref_area, float)
    if pred.shape != ref.shape or pred.size == 0:
        raise ValueError("pred_area and ref_area must be equal-length, non-empty")
    err = pred - ref
    corr = float(np.corrcoef(pred, ref)[0, 1]) if pred.size > 2 and pred.std() > 0 and ref.std() > 0 else None
    return {
        "mae": float(np.mean(np.abs(err))),
        "rmse": float(np.sqrt(np.mean(err**2))),
        "correlation": corr,
        "peak_area_error_pct": float((pred.max() - ref.max()) / ref.max() * 100) if ref.max() else None,
        "peak_epoch_error": int(pred.argmax() - ref.argmax()),
    }


def track_identity_metrics(matches, n_ref_dets: int, n_pred_dets: int) -> dict:
    """matches: iterable of (epoch, ref_track_id, pred_track_id) for spatially matched detections.

    IDF1 uses the optimal one-to-one ref<->pred track assignment.
    Fragmentation/merge counts are computed from the many-to-one structure of the matches.
    """
    matches = list(matches)
    refs = sorted({m[1] for m in matches})
    preds = sorted({m[2] for m in matches})
    idtp = 0
    if refs and preds:
        co = np.zeros((len(refs), len(preds)))
        for _, r, q in matches:
            co[refs.index(r), preds.index(q)] += 1
        rows, cols = linear_sum_assignment(-co)
        idtp = int(co[rows, cols].sum())
    denom = n_ref_dets + n_pred_dets
    ref_to_pred, pred_to_ref = {}, {}
    for _, r, q in matches:
        ref_to_pred.setdefault(r, set()).add(q)
        pred_to_ref.setdefault(q, set()).add(r)
    # ID switches: change of predicted id along each reference track over time
    switches = 0
    by_ref = {}
    for e, r, q in sorted(matches, key=lambda m: m[0]):
        by_ref.setdefault(r, []).append(q)
    for seq in by_ref.values():
        switches += sum(1 for a, b in zip(seq, seq[1:]) if a != b)
    return {
        "idf1": float(2 * idtp / denom) if denom else None,
        "id_switches": switches,
        "fragmented_reference_tracks": sum(1 for v in ref_to_pred.values() if len(v) > 1),
        "merged_predicted_tracks": sum(1 for v in pred_to_ref.values() if len(v) > 1),
        "n_reference_tracks_matched": len(refs),
        "n_predicted_tracks_matched": len(preds),
    }


def track_precision_recall(n_pred_tracks: int, n_pred_correct: int, n_ref_tracks: int, n_ref_recovered: int) -> dict:
    return {
        "track_precision": n_pred_correct / n_pred_tracks if n_pred_tracks else None,
        "track_recall": n_ref_recovered / n_ref_tracks if n_ref_tracks else None,
        "false_track_rate": 1 - n_pred_correct / n_pred_tracks if n_pred_tracks else None,
        "missed_event_rate": 1 - n_ref_recovered / n_ref_tracks if n_ref_tracks else None,
    }
