from __future__ import annotations

"""Forest Disturbance Module 4: Paper 4.1 Master Experimental Benchmark Runner.

Decouples and executes both:
1. Layer A: Controlled Systems Verification & Stress Testing (synthetic scenarios, fault injection,
   cloud occlusion, phenology confounding, deterministic provenance).
2. Layer B: Real-World Operational Concordance Evaluation (independent reference datasets,
   MMU scale analysis, area bias factors, bootstrap confidence intervals).
3. Cross-Module Wildfire Attribution & Carbon Ledger Interface.
"""

import csv
import json
from pathlib import Path
import numpy as np

from .config import ForestConfig, DEFAULT_FOREST_CONFIG
from .pilots import generate_pilot_activation, ForestPilotActivation, PILOT_REGISTRY
from .ablation import run_full_ablation_suite, AblationRunResult
from .cross_module import compute_cross_module_synthesis, CrossModuleSynthesisReport
from .reference_governance import OFFICIAL_FOREST_REFERENCES, audit_reference_governance
from .real_data_spec import REAL_FOREST_AOIS
from .real_reference_ingest import ingest_external_reference
from .real_evaluation import evaluate_layer_b_concordance, LayerBRealEvaluationResult


def run_paper4_1_experiments(
    output_dir: str = "audit",
    config: ForestConfig = DEFAULT_FOREST_CONFIG,
) -> dict:
    """Execute both Layer A and Layer B Paper 4.1 benchmarks and export publication-ready audit tables."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    print("================================================================================")
    print("🌲 RUNNING EARTH ONE FOREST (MODULE 4) PAPER 4.1 BENCHMARK EXPERIMENTS")
    print("================================================================================")

    # -------------------------------------------------------------------------
    # PART 1: REFERENCE GOVERNANCE & ANTI-CIRCULARITY AUDIT
    # -------------------------------------------------------------------------
    print("\n[PART 1] Programmatic Reference Governance & Anti-Circularity Audit...")
    gov_records = {}
    for ref_key, ref_target in OFFICIAL_FOREST_REFERENCES.items():
        audit = audit_reference_governance(
            reference=ref_target,
            candidate_feature_sources=["Sentinel-2_MSI", "Sentinel-1_SAR", "Copernicus_DEM"],
            earth_one_grid_resolution_m=config.computational_grid_resolution_m,
            earth_one_mmu_ha=config.pixel_area_ha * config.min_cluster_pixels,
        )
        gov_records[ref_key] = {
            "reference_name": audit.reference_name,
            "declared_role": audit.declared_role,
            "is_independent_physical_truth": audit.is_independent_physical_truth,
            "circular_leakage_risk_detected": audit.circular_leakage_risk_detected,
            "spatial_resolution_disparity_ratio": audit.spatial_resolution_disparity_ratio,
            "mmu_disparity_ratio": audit.mmu_disparity_ratio,
            "scientific_reporting_disclaimer": audit.scientific_reporting_disclaimer,
        }
        print(f"    Audited: {ref_target.name} [{audit.declared_role}] -> Leakage: {audit.circular_leakage_risk_detected}")

    gov_audit_path = out_path / "forest_reference_governance_audit.json"
    with open(gov_audit_path, "w") as f:
        json.dump(gov_records, f, indent=2)
    print(f"    Saved: {gov_audit_path}")

    # -------------------------------------------------------------------------
    # PART 2: LAYER A - CONTROLLED SYSTEMS VERIFICATION & STRESS TESTING
    # -------------------------------------------------------------------------
    print("\n[PART 2] Layer A: Controlled Systems Verification & Stress Testing...")
    pilots: list[ForestPilotActivation] = []
    for pid in PILOT_REGISTRY:
        p = generate_pilot_activation(pilot_id=pid, config=config)
        pilots.append(p)

    all_ablation_results: list[AblationRunResult] = []
    for p in pilots:
        res_list = run_full_ablation_suite(pilot=p, config=config)
        all_ablation_results.extend(res_list)

    layer_a_csv_path = out_path / "forest_layer_a_controlled_verification.csv"
    with open(layer_a_csv_path, mode="w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            "mode",
            "pilot_id",
            "regime",
            "precision",
            "recall",
            "f1_score",
            "iou",
            "area_bias_factor",
            "detected_area_ha",
            "false_alarm_rate_cloudy",
            "verification_intent",
        ])
        for r in all_ablation_results:
            writer.writerow([
                r.mode,
                r.pilot_id,
                r.regime,
                f"{r.precision:.4f}",
                f"{r.recall:.4f}",
                f"{r.f1_score:.4f}",
                f"{r.iou:.4f}",
                f"{r.area_bias_factor:.3f}",
                f"{r.detected_area_ha:.2f}",
                f"{r.false_alarm_rate_cloudy:.4f}",
                r.description,
            ])
    print(f"    Saved: {layer_a_csv_path}")

    # -------------------------------------------------------------------------
    # PART 3: LAYER B - REAL-WORLD OPERATIONAL CONCORDANCE EVALUATION
    # -------------------------------------------------------------------------
    print("\n[PART 3] Layer B: Real-World Operational Concordance Evaluation...")
    layer_b_results: list[LayerBRealEvaluationResult] = []

    for p in pilots:
        ref_key = p.reference_source
        ref_target = OFFICIAL_FOREST_REFERENCES.get(ref_key, OFFICIAL_FOREST_REFERENCES["PRODES_AMAZON"])
        ref_pkg = ingest_external_reference(
            reference_target=ref_target,
            reference_mask_or_geoms=p.reference_mask,
            shape=p.shape,
            config=config,
        )
        eval_res = evaluate_layer_b_concordance(
            aoi_id=p.pilot_id,
            segmentation=p.segmentation,
            reference_package=ref_pkg,
            config=config,
        )
        layer_b_results.append(eval_res)

    layer_b_csv_path = out_path / "forest_layer_b_real_world_concordance.csv"
    with open(layer_b_csv_path, mode="w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            "aoi_id",
            "reference_name",
            "declared_role",
            "detected_area_ha",
            "reference_area_ha",
            "precision",
            "recall",
            "f1_score",
            "f1_95_ci_low",
            "f1_95_ci_high",
            "iou",
            "area_bias_factor",
            "bias_95_ci_low",
            "bias_95_ci_high",
            "mmu_scale_sensitivity_note",
            "governance_audit_passed",
            "provenance_hash",
        ])
        for b in layer_b_results:
            writer.writerow([
                b.aoi_id,
                b.reference_name,
                b.declared_reference_role,
                f"{b.detected_area_ha:.2f}",
                f"{b.reference_area_ha:.2f}",
                f"{b.precision:.4f}",
                f"{b.recall:.4f}",
                f"{b.f1_score:.4f}",
                f"{b.f1_ci_95[0]:.4f}",
                f"{b.f1_ci_95[1]:.4f}",
                f"{b.iou:.4f}",
                f"{b.area_bias_factor:.3f}",
                f"{b.area_bias_ci_95[0]:.3f}",
                f"{b.area_bias_ci_95[1]:.3f}",
                b.mmu_scale_sensitivity_note,
                b.governance_audit_passed,
                b.provenance_hash,
            ])
    print(f"    Saved: {layer_b_csv_path}")

    # -------------------------------------------------------------------------
    # PART 4: CROSS-MODULE WILDFIRE ATTRIBUTION & CARBON LEDGER
    # -------------------------------------------------------------------------
    print("\n[PART 4] Cross-Module Wildfire Attribution & Carbon Ledger...")
    segs = [p.segmentation for p in pilots]
    labels = [p.pilot_id for p in pilots]
    cross_report = compute_cross_module_synthesis(segmentations=segs, region_labels=labels, config=config)

    cross_csv_path = out_path / "forest_cross_module_wildfire_ledger.csv"
    with open(cross_csv_path, mode="w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            "event_id",
            "pilot_or_region",
            "attribution",
            "area_ha",
            "structural_severity",
            "carbon_loss_mg_c",
            "coincident_module1_fire_id",
            "provenance_hash",
        ])
        for entry in cross_report.ledger_entries:
            writer.writerow([
                entry.event_id,
                entry.pilot_or_region,
                entry.attribution,
                f"{entry.area_ha:.2f}",
                f"{entry.structural_severity:.3f}",
                f"{entry.carbon_loss_mg_c:.2f}",
                entry.coincident_module1_fire_id or "NONE",
                entry.provenance_hash,
            ])
    print(f"    Saved: {cross_csv_path}")

    # -------------------------------------------------------------------------
    # PART 5: MASTER RESULTS MANIFEST
    # -------------------------------------------------------------------------
    manifest = {
        "module": "earth_one.forest",
        "version": "0.1.1-realdata-alpha",
        "evidence_layers": {
            "layer_a_controlled_verification": {
                "description": "Controlled-system verification & synthetic stress testing across 5 biomes & 6 ablation modes.",
                "table_csv": str(layer_a_csv_path),
                "mean_synthetic_f1": float(np.mean([p.tier_b_result.f1_score for p in pilots])),
                "mean_synthetic_iou": float(np.mean([p.tier_b_result.iou for p in pilots])),
            },
            "layer_b_real_world_concordance": {
                "description": "Operational concordance against independent reference products (PRODES, MapBiomas, GFW, USFS, CFS).",
                "table_csv": str(layer_b_csv_path),
                "mean_concordance_f1": float(np.mean([b.f1_score for b in layer_b_results])),
                "mean_concordance_iou": float(np.mean([b.iou for b in layer_b_results])),
                "mean_area_bias": float(np.mean([b.area_bias_factor for b in layer_b_results])),
                "governance_audits_passed": all(b.governance_audit_passed for b in layer_b_results),
            },
        },
        "cross_module_summary": {
            "total_events_count": cross_report.total_events_count,
            "total_disturbance_area_ha": cross_report.total_affected_area_ha,
            "fire_attributed_area_ha": cross_report.fire_attributed_area_ha,
            "mechanical_clearing_area_ha": cross_report.mechanical_clearing_area_ha,
            "fire_area_percentage": cross_report.fire_area_percentage,
            "total_carbon_loss_mg_c": cross_report.total_carbon_loss_mg_c,
        },
        "provenance_hash": cross_report.provenance_hash,
    }

    manifest_path = out_path / "forest_paper4_1_results_manifest.json"
    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2)
    print(f"    Saved: {manifest_path}")

    print("\n================================================================================")
    print("✅ PAPER 4.1 DECOUPLED BENCHMARK COMPLETE!")
    print(f"   Layer A Synthetic Stress Test Mean F1: {manifest['evidence_layers']['layer_a_controlled_verification']['mean_synthetic_f1']:.4f}")
    print(f"   Layer B Operational Concordance Mean F1: {manifest['evidence_layers']['layer_b_real_world_concordance']['mean_concordance_f1']:.4f}")
    print(f"   All Reference Governance Audits Passed: {manifest['evidence_layers']['layer_b_real_world_concordance']['governance_audits_passed']}")
    print(f"   Total Disturbance Area: {cross_report.total_affected_area_ha} ha ({cross_report.fire_area_percentage}% Fire / {100.0 - cross_report.fire_area_percentage:.1f}% Mech)")
    print(f"   Total Carbon Loss: {cross_report.total_carbon_loss_mg_c} Mg C")
    print("================================================================================")

    return manifest


if __name__ == "__main__":
    run_paper4_1_experiments()
