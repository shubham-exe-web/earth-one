from __future__ import annotations

import numpy as np
from earth_one.forest.reference_governance import OFFICIAL_FOREST_REFERENCES
from earth_one.forest.real_reference_ingest import ingest_external_reference, rasterize_reference_geometries
from earth_one.forest.real_evaluation import evaluate_layer_b_concordance
from earth_one.forest.pilots import generate_pilot_activation


def test_rasterize_reference_geometries():
    shape = (32, 32)
    # Define a simple polygon in pixel coordinates
    polygon_geom = {
        "type": "Polygon",
        "coordinates": [[[5, 5], [15, 5], [15, 15], [5, 15], [5, 5]]]
    }

    mask, count, area_ha = rasterize_reference_geometries([polygon_geom], shape=shape)
    assert count == 1
    assert mask.shape == shape
    assert np.sum(mask) > 50
    assert area_ha > 0.0


def test_ingest_external_reference_and_layer_b_eval():
    pilot = generate_pilot_activation(pilot_id="AMAZON_PARA_2023", shape=(32, 32))
    ref_target = OFFICIAL_FOREST_REFERENCES["PRODES_AMAZON"]

    ref_pkg = ingest_external_reference(
        reference_target=ref_target,
        reference_mask_or_geoms=pilot.reference_mask,
        shape=pilot.shape,
    )

    assert ref_pkg.total_reference_area_ha > 0.0
    assert ref_pkg.governance_audit.circular_leakage_risk_detected is False

    eval_res = evaluate_layer_b_concordance(
        aoi_id="AMAZON_PARA_2023",
        segmentation=pilot.segmentation,
        reference_package=ref_pkg,
    )

    assert eval_res.precision > 0.80
    assert eval_res.recall > 0.80
    assert eval_res.f1_score > 0.80
    assert eval_res.f1_ci_95[0] <= eval_res.f1_score <= eval_res.f1_ci_95[1]
    assert eval_res.governance_audit_passed is True
    assert "PRODES" in eval_res.mmu_scale_sensitivity_note
