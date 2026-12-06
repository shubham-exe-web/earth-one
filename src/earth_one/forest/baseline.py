from __future__ import annotations

"""Forest Disturbance Module 4: Dynamic Forest Baseline & Phenology Guard.

Constructs multi-year historical baselines with target-period exclusion,
seasonal harmonic trajectory modeling to isolate deciduous foliage loss from clearing,
and baseline tree-cover prior verification.
"""

import hashlib
from dataclasses import dataclass
from datetime import datetime
import numpy as np

from .config import ForestConfig, DEFAULT_FOREST_CONFIG


@dataclass
class ForestBaselineResult:
    """Historical forest baseline surfaces and phenology reference."""
    baseline_nbr_mean: np.ndarray
    baseline_nbr_std: np.ndarray
    baseline_sar_vh_mean_db: np.ndarray
    baseline_sar_vh_std_db: np.ndarray
    tree_cover_prior_pct: np.ndarray
    is_forest_prior: np.ndarray            # tree_cover >= baseline_tree_cover_min_pct
    target_period_excluded: bool
    baseline_years_count: int
    provenance_hash: str


def verify_target_period_exclusion(
    baseline_dates: list[str],
    target_start_date: str,
    target_end_date: str,
    guard_days: int = 30,
) -> bool:
    """Strict semantic guard ensuring the target candidate event period is omitted from baseline."""
    t_start = datetime.fromisoformat(target_start_date)
    t_end = datetime.fromisoformat(target_end_date)

    for d_str in baseline_dates:
        d = datetime.fromisoformat(d_str)
        # Check if date falls in [t_start - guard_days, t_end + guard_days]
        delta_start = (t_start - d).total_seconds() / 86400.0
        delta_end = (d - t_end).total_seconds() / 86400.0
        if delta_start < guard_days and delta_end < guard_days:
            raise ValueError(
                f"Target period leakage detected! Baseline observation {d_str} is within "
                f"{guard_days} days of candidate target window [{target_start_date}, {target_end_date}]."
            )
    return True


def fit_harmonic_phenology(
    doy_series: np.ndarray,      # 1D array of day-of-year [1, 365]
    value_stack: np.ndarray,     # 3D array (T, H, W) of cloud-free historical observations
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Fit 2-term seasonal harmonic regression across multi-year pixel stack.

    Model: y(t) = a0 + a1*cos(w*t) + b1*sin(w*t) + a2*cos(2w*t) + b2*sin(2w*t)
    where w = 2*pi / 365.25.
    Returns: (a0, a1, b1, a2, b2) parameter surfaces.
    """
    T, H, W = value_stack.shape
    w = 2.0 * np.pi / 365.25
    t = doy_series

    # Design matrix (T, 5)
    X = np.column_stack([
        np.ones(T, dtype=np.float32),
        np.cos(w * t).astype(np.float32),
        np.sin(w * t).astype(np.float32),
        np.cos(2 * w * t).astype(np.float32),
        np.sin(2 * w * t).astype(np.float32),
    ])

    # Solve least squares for each pixel: X @ beta = Y
    Y_flat = value_stack.reshape(T, H * W)
    # Use pseudo-inverse for fast vectorized inversion
    X_pinv = np.linalg.pinv(X)  # (5, T)
    beta = X_pinv @ Y_flat      # (5, H*W)

    a0 = beta[0].reshape(H, W)
    a1 = beta[1].reshape(H, W)
    b1 = beta[2].reshape(H, W)
    a2 = beta[3].reshape(H, W)
    b2 = beta[4].reshape(H, W)

    return a0, a1, b1, a2, b2


def predict_harmonic_baseline(
    target_doy: float,
    coeffs: tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray],
) -> np.ndarray:
    """Predict expected seasonal baseline index value for a specific target day-of-year."""
    a0, a1, b1, a2, b2 = coeffs
    w = 2.0 * np.pi / 365.25
    t = target_doy
    return (
        a0
        + a1 * np.cos(w * t)
        + b1 * np.sin(w * t)
        + a2 * np.cos(2 * w * t)
        + b2 * np.sin(2 * w * t)
    )


def build_forest_baseline(
    historical_nbr_stack: np.ndarray,        # (T_opt, H, W)
    historical_sar_vh_stack: np.ndarray,     # (T_sar, H, W) in dB
    tree_cover_prior_pct: np.ndarray,        # (H, W) [0, 100]
    baseline_dates: list[str],
    target_start_date: str,
    target_end_date: str,
    config: ForestConfig = DEFAULT_FOREST_CONFIG,
) -> ForestBaselineResult:
    """Build multi-year historical forest baseline with leak prevention and prior masking."""
    # Enforce leak prevention guard
    is_safe = verify_target_period_exclusion(
        baseline_dates=baseline_dates,
        target_start_date=target_start_date,
        target_end_date=target_end_date,
    )

    # Compute historical statistics
    nbr_mean = np.nanmean(historical_nbr_stack, axis=0).astype(np.float32)
    nbr_std = np.nanstd(historical_nbr_stack, axis=0).astype(np.float32)
    # Floor standard deviation to avoid divide-by-zero
    nbr_std = np.maximum(nbr_std, 0.05).astype(np.float32)

    sar_mean = np.nanmean(historical_sar_vh_stack, axis=0).astype(np.float32)
    sar_std = np.nanstd(historical_sar_vh_stack, axis=0).astype(np.float32)
    sar_std = np.maximum(sar_std, 0.5).astype(np.float32)

    is_forest_prior = tree_cover_prior_pct >= config.baseline_tree_cover_min_pct

    # Provenance
    hasher = hashlib.sha256()
    hasher.update(nbr_mean.tobytes()[:256])
    hasher.update(sar_mean.tobytes()[:256])
    hasher.update(target_start_date.encode())
    hasher.update(target_end_date.encode())
    prov_hash = hasher.hexdigest()[:16]

    return ForestBaselineResult(
        baseline_nbr_mean=nbr_mean,
        baseline_nbr_std=nbr_std,
        baseline_sar_vh_mean_db=sar_mean,
        baseline_sar_vh_std_db=sar_std,
        tree_cover_prior_pct=tree_cover_prior_pct,
        is_forest_prior=is_forest_prior,
        target_period_excluded=is_safe,
        baseline_years_count=len(baseline_dates),
        provenance_hash=prov_hash,
    )
