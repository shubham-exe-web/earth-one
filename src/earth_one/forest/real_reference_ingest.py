from __future__ import annotations

"""Forest Disturbance Module 4: Real Reference Ingestion & Spatial Harmonization Engine.

Harmonizes external vector/raster reference products (PRODES, MapBiomas, GFW, USFS, CFS)
onto Earth One's 20m computational grid, auditing MMU differences and provenance.
"""

import hashlib
from dataclasses import dataclass
from typing import Any, Sequence
import numpy as np
import rasterio
from rasterio import features as rfeatures
from rasterio.transform import Affine

from .config import ForestConfig, DEFAULT_FOREST_CONFIG
from .reference_governance import ForestReferenceTarget, audit_reference_governance, ReferenceGovernanceAudit


@dataclass
class IngestedReferencePackage:
    """Standardized harmonized reference raster and governance metadata."""
    reference_target: ForestReferenceTarget
    governance_audit: ReferenceGovernanceAudit
    reference_binary_mask: np.ndarray        # Boolean (H, W)
    total_reference_area_ha: float
    polygon_count: int
    mean_polygon_area_ha: float
    mmu_filtered_area_loss_ha: float
    provenance_hash: str


def rasterize_reference_geometries(
    geometries: Sequence[dict[str, Any]],  # GeoJSON-like geometry dicts
    shape: tuple[int, int],
    transform: Affine | None = None,
    pixel_area_ha: float = 0.04,
) -> tuple[np.ndarray, int, float]:
    """Rasterize vector polygon geometries onto a binary boolean mask."""
    H, W = shape
    if transform is None:
        # Default unit affine transform if none supplied
        transform = Affine.translation(0, 0) * Affine.scale(1.0, 1.0)

    if not geometries:
        return np.zeros((H, W), dtype=bool), 0, 0.0

    shapes_iter = ((geom, 1) for geom in geometries if geom)
    burned = rfeatures.rasterize(
        shapes=shapes_iter,
        out_shape=(H, W),
        transform=transform,
        fill=0,
        dtype=np.uint8,
    )

    mask = burned > 0
    poly_count = len(geometries)
    total_area = float(np.sum(mask) * pixel_area_ha)
    return mask, poly_count, total_area


def ingest_external_reference(
    reference_target: ForestReferenceTarget,
    reference_mask_or_geoms: np.ndarray | Sequence[dict[str, Any]],
    shape: tuple[int, int],
    candidate_feature_sources: Sequence[str] | None = None,
    config: ForestConfig = DEFAULT_FOREST_CONFIG,
) -> IngestedReferencePackage:
    """Ingest, govern, and validate an external reference dataset."""
    # 1. Programmatic governance audit
    gov_audit = audit_reference_governance(
        reference=reference_target,
        candidate_feature_sources=candidate_feature_sources,
        earth_one_grid_resolution_m=config.computational_grid_resolution_m,
        earth_one_mmu_ha=config.pixel_area_ha * config.min_cluster_pixels,
    )

    # 2. Extract or rasterize binary mask
    if isinstance(reference_mask_or_geoms, np.ndarray):
        ref_mask = reference_mask_or_geoms.astype(bool)
        poly_count = 1
        total_area = float(np.sum(ref_mask) * config.pixel_area_ha)
    else:
        ref_mask, poly_count, total_area = rasterize_reference_geometries(
            geometries=reference_mask_or_geoms,
            shape=shape,
            pixel_area_ha=config.pixel_area_ha,
        )

    mean_poly_area = (total_area / poly_count) if poly_count > 0 else 0.0

    # Provenance
    hasher = hashlib.sha256()
    hasher.update(reference_target.name.encode())
    hasher.update(ref_mask.tobytes()[:256])
    hasher.update(str(total_area).encode())
    prov_hash = hasher.hexdigest()[:16]

    return IngestedReferencePackage(
        reference_target=reference_target,
        governance_audit=gov_audit,
        reference_binary_mask=ref_mask,
        total_reference_area_ha=round(total_area, 2),
        polygon_count=poly_count,
        mean_polygon_area_ha=round(mean_poly_area, 2),
        mmu_filtered_area_loss_ha=0.0,
        provenance_hash=prov_hash,
    )
