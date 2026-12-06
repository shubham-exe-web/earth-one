from __future__ import annotations

"""Forest Disturbance Module 4: Feature Extraction & Change Transforms.

Extracts spectral vegetation indices (NBR, NDVI, CRSWIR), SAR structural backscatter
attenuation metrics, and structural severity proxies.
"""

import hashlib
from dataclasses import dataclass
import numpy as np

from .config import ForestConfig, DEFAULT_FOREST_CONFIG


@dataclass
class ForestFeatureStack:
    """Standardized multimodal feature stack for forest disturbance inference."""
    nbr: np.ndarray | None
    ndvi: np.ndarray | None
    delta_nbr: np.ndarray | None
    delta_ndvi: np.ndarray | None
    delta_sar_vh_db: np.ndarray | None
    delta_sar_cr_db: np.ndarray | None
    structural_severity: np.ndarray
    provenance_hash: str


def compute_normalized_ratio(band1: np.ndarray, band2: np.ndarray, eps: float = 1e-6) -> np.ndarray:
    """Compute (band1 - band2) / (band1 + band2)."""
    denom = band1 + band2
    denom = np.where(np.abs(denom) < eps, eps, denom)
    ratio = (band1 - band2) / denom
    return np.clip(ratio, -1.0, 1.0).astype(np.float32)


def compute_crswir(b08: np.ndarray, b11: np.ndarray, b12: np.ndarray, eps: float = 1e-6) -> np.ndarray:
    """Compute Canopy Ratio Shortwave Infrared index: B11 / (B08 + B12)."""
    denom = b08 + b12
    denom = np.where(denom < eps, eps, denom)
    return (b11 / denom).astype(np.float32)


def extract_forest_features(
    b04: np.ndarray | None = None,
    b08: np.ndarray | None = None,
    b11: np.ndarray | None = None,
    b12: np.ndarray | None = None,
    baseline_nbr: np.ndarray | None = None,
    sar_vv_db: np.ndarray | None = None,
    sar_vh_db: np.ndarray | None = None,
    baseline_sar_vh_db: np.ndarray | None = None,
    baseline_sar_vv_db: np.ndarray | None = None,
    config: ForestConfig = DEFAULT_FOREST_CONFIG,
    grid_shape: tuple[int, int] | None = None,
    shape: tuple[int, int] | None = None,
) -> ForestFeatureStack:
    """Extract full multimodal optical and SAR change features."""
    target_shape = grid_shape if grid_shape is not None else shape
    if target_shape is None:
        if b08 is not None:
            target_shape = b08.shape
        elif sar_vh_db is not None:
            target_shape = sar_vh_db.shape
        else:
            raise ValueError("Target spatial shape cannot be determined.")

    # Optical features
    nbr = None
    ndvi = None
    delta_nbr = None
    delta_ndvi = None

    if b08 is not None and b12 is not None:
        nbr = compute_normalized_ratio(b08, b12)
        if baseline_nbr is not None:
            delta_nbr = (nbr - baseline_nbr).astype(np.float32)

    if b08 is not None and b04 is not None:
        ndvi = compute_normalized_ratio(b08, b04)

    # SAR structural features
    delta_sar_vh_db = None
    delta_sar_cr_db = None

    if sar_vh_db is not None and baseline_sar_vh_db is not None:
        delta_sar_vh_db = (sar_vh_db - baseline_sar_vh_db).astype(np.float32)

    if sar_vv_db is not None and sar_vh_db is not None:
        event_cr = sar_vv_db - sar_vh_db
        if baseline_sar_vv_db is not None and baseline_sar_vh_db is not None:
            base_cr = baseline_sar_vv_db - baseline_sar_vh_db
            delta_sar_cr_db = (event_cr - base_cr).astype(np.float32)

    # Structural severity proxy S_sev in [0, 1]
    sev = np.zeros(target_shape, dtype=np.float32)
    components = []

    if delta_sar_vh_db is not None:
        # -4.0 dB drop represents ~100% canopy structure loss
        sar_sev = np.clip(-delta_sar_vh_db / 4.0, 0.0, 1.0)
        components.append(sar_sev)

    if delta_nbr is not None:
        # -0.50 NBR drop represents catastrophic burn/clearing
        opt_sev = np.clip(-delta_nbr / 0.50, 0.0, 1.0)
        components.append(opt_sev)

    if components:
        sev = np.mean(components, axis=0).astype(np.float32)

    # Provenance hash
    hasher = hashlib.sha256()
    if delta_nbr is not None:
        hasher.update(delta_nbr.tobytes()[:256])
    if delta_sar_vh_db is not None:
        hasher.update(delta_sar_vh_db.tobytes()[:256])
    prov_hash = hasher.hexdigest()[:16]

    return ForestFeatureStack(
        nbr=nbr,
        ndvi=ndvi,
        delta_nbr=delta_nbr,
        delta_ndvi=delta_ndvi,
        delta_sar_vh_db=delta_sar_vh_db,
        delta_sar_cr_db=delta_sar_cr_db,
        structural_severity=sev,
        provenance_hash=prov_hash,
    )
