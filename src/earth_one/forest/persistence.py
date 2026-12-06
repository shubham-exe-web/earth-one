from __future__ import annotations

"""Forest Disturbance Module 4: Multi-Temporal Persistence Verification.

Distinguishes persistent physical canopy destruction from ephemeral spectral dips,
cloud shadow contamination, or seasonal defoliation via multi-pass verification.
"""

import hashlib
from dataclasses import dataclass
import numpy as np

from .config import ForestConfig, DEFAULT_FOREST_CONFIG


@dataclass
class ForestPersistenceResult:
    """Temporal persistence metrics and verified disturbance candidate raster."""
    persistence_score: np.ndarray       # Float [0, 1] per pixel
    is_persistent: np.ndarray           # Boolean mask (score >= gate)
    consecutive_passes_count: np.ndarray # Integer count of consecutive disturbance observations
    persistent_pixel_count: int
    mean_persistence_score: float
    provenance_hash: str


def evaluate_temporal_persistence(
    disturbance_history: list[np.ndarray],  # Sequence of boolean masks over consecutive passes
    observability_history: list[np.ndarray], # Sequence of boolean well-observed masks
    config: ForestConfig = DEFAULT_FOREST_CONFIG,
) -> ForestPersistenceResult:
    """Compute multi-pass temporal persistence score across sequential satellite observations."""
    if not disturbance_history:
        raise ValueError("disturbance_history cannot be empty.")

    T = len(disturbance_history)
    shape = disturbance_history[0].shape

    # Stack observations (T, H, W)
    dist_stack = np.stack(disturbance_history, axis=0)  # (T, H, W) bool
    obs_stack = np.stack(observability_history, axis=0)   # (T, H, W) bool

    # Total observed opportunities per pixel
    obs_count = np.sum(obs_stack, axis=0).astype(np.float32)
    # Total disturbance detections when observed
    dist_count = np.sum(dist_stack & obs_stack, axis=0).astype(np.float32)

    # Persistence score = detections / observed opportunities
    persistence_score = np.zeros(shape, dtype=np.float32)
    valid_obs = obs_count > 0
    persistence_score[valid_obs] = dist_count[valid_obs] / obs_count[valid_obs]

    # Consecutive disturbance count ending at most recent pass
    consecutive = np.zeros(shape, dtype=np.int32)
    active_streak = np.ones(shape, dtype=bool)

    for t in reversed(range(T)):
        observed = obs_stack[t]
        dist = dist_stack[t] & observed
        consecutive = np.where(active_streak & dist, consecutive + 1, consecutive)
        # If observed and not disturbance, streak is broken
        active_streak = active_streak & (~(observed & (~dist)))

    # Pixel is persistent if score >= persistence_gate AND consecutive passes >= min_consecutive_passes (or single pass if T=1)
    if T >= config.min_consecutive_passes:
        is_persistent = (persistence_score >= config.persistence_gate) & (consecutive >= config.min_consecutive_passes)
    else:
        # Initial pass candidate stage
        is_persistent = (persistence_score >= config.persistence_gate)

    # Provenance hash
    hasher = hashlib.sha256()
    hasher.update(persistence_score.tobytes()[:256])
    hasher.update(str(T).encode())
    prov_hash = hasher.hexdigest()[:16]

    return ForestPersistenceResult(
        persistence_score=persistence_score,
        is_persistent=is_persistent,
        consecutive_passes_count=consecutive,
        persistent_pixel_count=int(np.sum(is_persistent)),
        mean_persistence_score=float(np.mean(persistence_score)),
        provenance_hash=prov_hash,
    )
