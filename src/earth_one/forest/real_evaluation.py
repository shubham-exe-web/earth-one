from __future__ import annotations

"""Forest Disturbance Module 4: Layer B Real-World Scientific Evaluation Engine.

Computes empirical operational concordance against independent reference products,
scale/MMU sensitivity breakdowns, area bias factors, and bootstrap confidence intervals.
"""

import hashlib
from dataclasses import dataclass
import numpy as np

from .config import ForestConfig, DEFAULT_FOREST_CONFIG
from .events import ForestSegmentationResult
from .real_reference_ingest import IngestedReferencePackage


@dataclass
class LayerBRealEvaluationResult:
    """Rigorous Layer B operational concordance evaluation metrics."""
    aoi_id: str
    reference_name: str
    declared_reference_role: str
    detected_area_ha: float
    reference_area_ha: float
    true_positive_pixels: int
    false_positive_pixels: int
    false_negative_pixels: int
    precision: float
    recall: float
    f1_score: float
    f1_ci_95: tuple[float, float]
    iou: float
    area_bias_factor: float
    area_bias_ci_95: tuple[float, float]
    mmu_scale_sensitivity_note: str
    governance_audit_passed: bool
    provenance_hash: str


def compute_bootstrap_ci(
    det: np.ndarray,
    ref: np.ndarray,
    n_bootstraps: int = 100,
    seed: int = 42,
) -> tuple[tuple[float, float], tuple[float, float]]:
    """Compute 95% bootstrap confidence intervals for F1 and Area Bias using spatial blocks."""
    rng = np.random.default_rng(seed)
    H, W = det.shape
    block_size = 8
    n_blocks_r = H // block_size
    n_blocks_c = W // block_size

    if n_blocks_r == 0 or n_blocks_c == 0:
        return (0.0, 0.0), (1.0, 1.0)

    f1_list = []
    bias_list = []

    blocks_det = []
    blocks_ref = []
    for r in range(n_blocks_r):
        for c in range(n_blocks_c):
            bd = det[r*block_size:(r+1)*block_size, c*block_size:(c+1)*block_size]
            br = ref[r*block_size:(r+1)*block_size, c*block_size:(c+1)*block_size]
            blocks_det.append(bd)
            blocks_ref.append(br)

    n_b = len(blocks_det)
    for _ in range(n_bootstraps):
        idx = rng.choice(n_b, size=n_b, replace=True)
        sample_det = np.concatenate([blocks_det[i].ravel() for i in idx])
        sample_ref = np.concatenate([blocks_ref[i].ravel() for i in idx])

        tp = np.sum(sample_det & sample_ref)
        fp = np.sum(sample_det & (~sample_ref))
        fn = np.sum((~sample_det) & sample_ref)

        p = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        r = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * p * r / (p + r)) if (p + r) > 0 else 0.0

        ref_px = tp + fn
        det_px = tp + fp
        bias = (det_px / ref_px) if ref_px > 0 else 1.0

        f1_list.append(f1)
        bias_list.append(bias)

    f1_ci = (float(np.percentile(f1_list, 2.5)), float(np.percentile(f1_list, 97.5)))
    bias_ci = (float(np.percentile(bias_list, 2.5)), float(np.percentile(bias_list, 97.5)))
    return f1_ci, bias_ci


def evaluate_layer_b_concordance(
    aoi_id: str,
    segmentation: ForestSegmentationResult,
    reference_package: IngestedReferencePackage,
    config: ForestConfig = DEFAULT_FOREST_CONFIG,
) -> LayerBRealEvaluationResult:
    """Execute Layer B empirical evaluation against an ingested external reference product."""
    H, W = reference_package.reference_binary_mask.shape
    det_mask = np.zeros((H, W), dtype=bool)

    for evt in segmentation.events:
        min_r, min_c, max_r, max_c = evt.bounding_box
        sub = segmentation.labeled_event_raster[min_r:max_r+1, min_c:max_c+1]
        det_mask[min_r:max_r+1, min_c:max_c+1] |= (sub > 0)

    ref_mask = reference_package.reference_binary_mask

    tp = int(np.sum(det_mask & ref_mask))
    fp = int(np.sum(det_mask & (~ref_mask)))
    fn = int(np.sum((~det_mask) & ref_mask))

    precision = float(tp / (tp + fp)) if (tp + fp) > 0 else 0.0
    recall = float(tp / (tp + fn)) if (tp + fn) > 0 else 0.0
    f1 = float(2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    union = tp + fp + fn
    iou = float(tp / union) if union > 0 else 0.0

    ref_area = reference_package.total_reference_area_ha
    det_area = segmentation.total_disturbance_area_ha
    area_bias = float(det_area / ref_area) if ref_area > 0 else 1.0

    f1_ci, bias_ci = compute_bootstrap_ci(det_mask, ref_mask)

    ref_target = reference_package.reference_target
    mmu_note = (
        f"Reference '{ref_target.name}' MMU is {ref_target.minimum_mapping_unit_ha} ha; "
        f"Earth One MMU is {config.pixel_area_ha * config.min_cluster_pixels:.2f} ha. "
        f"Small-scale clearing detections (< {ref_target.minimum_mapping_unit_ha} ha) "
        f"are omitted from reference by design."
    )

    hasher = hashlib.sha256()
    hasher.update(f"{aoi_id}_{ref_target.name}_{f1}_{det_area}_{ref_area}".encode())
    prov_hash = hasher.hexdigest()[:16]

    return LayerBRealEvaluationResult(
        aoi_id=aoi_id,
        reference_name=ref_target.name,
        declared_reference_role=ref_target.role.value,
        detected_area_ha=round(det_area, 2),
        reference_area_ha=round(ref_area, 2),
        true_positive_pixels=tp,
        false_positive_pixels=fp,
        false_negative_pixels=fn,
        precision=round(precision, 4),
        recall=round(recall, 4),
        f1_score=round(f1, 4),
        f1_ci_95=(round(f1_ci[0], 4), round(f1_ci[1], 4)),
        iou=round(iou, 4),
        area_bias_factor=round(area_bias, 3),
        area_bias_ci_95=(round(bias_ci[0], 3), round(bias_ci[1], 3)),
        mmu_scale_sensitivity_note=mmu_note,
        governance_audit_passed=not reference_package.governance_audit.circular_leakage_risk_detected,
        provenance_hash=prov_hash,
    )
