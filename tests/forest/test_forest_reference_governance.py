from __future__ import annotations

from earth_one.forest.reference_governance import (
    OFFICIAL_FOREST_REFERENCES,
    ForestReferenceRole,
    audit_reference_governance,
)


def test_official_references_roles():
    prodes = OFFICIAL_FOREST_REFERENCES["PRODES_AMAZON"]
    assert prodes.role == ForestReferenceRole.COMPETING_OPERATIONAL_PRODUCT
    assert prodes.minimum_mapping_unit_ha == 6.25

    gedi = OFFICIAL_FOREST_REFERENCES["GEDI_L2A_CANOPY_DROP"]
    assert gedi.role == ForestReferenceRole.INDEPENDENT_PHYSICAL_VALIDATION


def test_reference_governance_leakage_detection():
    prodes = OFFICIAL_FOREST_REFERENCES["PRODES_AMAZON"]

    # Safe: no overlap in input features
    safe_audit = audit_reference_governance(
        reference=prodes,
        candidate_feature_sources=["Sentinel-2_MSI", "Sentinel-1_SAR"],
    )
    assert safe_audit.circular_leakage_risk_detected is False
    assert safe_audit.is_independent_physical_truth is False
    assert "OPERATIONAL CONCORDANCE" in safe_audit.scientific_reporting_disclaimer

    # Leaked: model inadvertently ingesting PRODES as a feature
    leaked_audit = audit_reference_governance(
        reference=prodes,
        candidate_feature_sources=["Sentinel-2_MSI", "PRODES_AMAZON_PRIOR"],
    )
    assert leaked_audit.circular_leakage_risk_detected is True
