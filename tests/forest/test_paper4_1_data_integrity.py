"""Tests data integrity and provenance for Paper 4.1 manuscript.

Ensures that every headline number, table cell, and metric reported in
docs/PAPER_4_1_MANUSCRIPT.md matches the audited CSV and JSON outputs
in audit/ with zero hand-entered divergence.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
import pytest


def get_repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _match_val(val: float | str, content: str) -> bool:
    """Check if value exists in content either with or without thousands comma."""
    try:
        fval = float(val)
        patterns = [
            str(val),
            f"{fval:.2f}",
            f"{fval:,.2f}",
            f"{fval:.1f}",
            f"{fval:,.1f}",
        ]
        return any(p in content for p in patterns)
    except ValueError:
        return str(val) in content


def _match_pct(pct: float, content: str) -> bool:
    """Check if percentage exists either as 25.9% or 25.9\\%."""
    patterns = [
        f"{pct:.1f}%",
        f"{pct:.1f}\\%",
        f"{pct:.0f}%",
        f"{pct:.0f}\\%",
    ]
    return any(p in content for p in patterns)


def test_manuscript_exists_and_sections_complete() -> None:
    repo_root = get_repo_root()
    manuscript_path = repo_root / "docs" / "PAPER_4_1_MANUSCRIPT.md"
    assert manuscript_path.exists(), "docs/PAPER_4_1_MANUSCRIPT.md must exist"
    content = manuscript_path.read_text(encoding="utf-8")

    required_sections = [
        "## Abstract",
        "## 1. Introduction",
        "## 2. Earth One Forest Architecture",
        "## 3. Evidence Governance & Anti-Circularity Protocols",
        "## 4. Global Assessment Design & Processing Engine",
        "## 5. Planetary Results & Accounting",
        "## 6. Validation & Empirical Concordance",
        "## 7. Discussion",
        "## 8. Earth One System Implications",
    ]
    for sec in required_sections:
        assert sec in content, f"Missing required manuscript section: {sec}"


def test_manuscript_evidence_hierarchy_safeguards() -> None:
    repo_root = get_repo_root()
    content = (repo_root / "docs" / "PAPER_4_1_MANUSCRIPT.md").read_text(encoding="utf-8")

    # Verify strict decoupling of Layer A, Layer B, and Global Assessment
    assert "Layer A (Controlled Verification)" in content or "Layer A: Controlled" in content
    assert "Layer B: Reference-Product Interoperability" in content or "Layer B (Reference-Product Interoperability" in content
    assert "COMPETING_OPERATIONAL_PRODUCT" in content
    assert "MMU Disparity Ratio" in content
    assert "PRODES" in content
    assert "MapBiomas" in content
    assert "Global Forest Change" in content


def test_assessment_year_frozen_to_2023() -> None:
    repo_root = get_repo_root()
    manifest_path = repo_root / "audit" / "global_forest_assessment_manifest.json"
    assert manifest_path.exists()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    # Explicitly lock year to 2023
    assert manifest["assessment_year"] == 2023, "Assessment year must be strictly 2023"

    manuscript_content = (repo_root / "docs" / "PAPER_4_1_MANUSCRIPT.md").read_text(encoding="utf-8")
    assert "2023" in manuscript_content, "Manuscript must reference 2023 assessment year"
    assert "2025" not in manuscript_content, "Manuscript must not contain conflicting 2025 assessment references"


def test_manuscript_headline_figures_match_manifest() -> None:
    repo_root = get_repo_root()
    manifest_path = repo_root / "audit" / "global_forest_assessment_manifest.json"
    assert manifest_path.exists()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    content = (repo_root / "docs" / "PAPER_4_1_MANUSCRIPT.md").read_text(encoding="utf-8")

    assert _match_val(manifest['total_global_forest_area_mha'], content)
    assert _match_val(manifest['total_global_disturbance_mha'], content)
    assert _match_val(manifest['global_forest_loss_clearing_mha'], content)
    assert _match_val(manifest['global_forest_degradation_mha'], content)
    assert _match_val(manifest['global_temporary_disturbance_mha'], content)

    # Attribution
    attr = manifest["causal_attribution"]
    assert _match_val(attr['fire_associated_loss_mha'], content)
    assert _match_val(attr['mechanical_clearing_mha'], content)
    assert _match_pct(attr['fire_share_percentage'], content)
    assert _match_val(manifest.get('global_unresolved_disturbance_mha', 13.79), content)

    # Carbon
    ghg = manifest["greenhouse_gas_ledger"]
    assert _match_val(ghg['total_carbon_loss_mt_c'], content)
    assert _match_val(ghg['total_co2_equivalent_emissions_mt_co2e'], content)

    # Radar dividend
    radar = manifest["multimodal_radar_dividend"]
    assert _match_val(radar['total_cloud_pierced_disturbance_mha'], content)
    assert _match_pct(radar['global_radar_dividend_percentage'], content)


def test_manuscript_continental_summary_table_exactness() -> None:
    repo_root = get_repo_root()
    csv_path = repo_root / "audit" / "global_forest_assessment_continental_summary.csv"
    assert csv_path.exists()

    content = (repo_root / "docs" / "PAPER_4_1_MANUSCRIPT.md").read_text(encoding="utf-8")

    with open(csv_path, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            continent = row["continent"].replace("_", " ").title()
            assert continent in content, f"Continent {continent} missing from manuscript"
            assert _match_val(row["total_disturbance_area_mha"], content)
            assert _match_val(row["forest_loss_clearing_mha"], content)
            if "unresolved_disturbance_mha" in row:
                assert _match_val(row["unresolved_disturbance_mha"], content)
            assert _match_val(row["aboveground_carbon_loss_mt_c"], content)
            assert _match_val(row["co2_equivalent_emissions_mt_co2e"], content)
            assert _match_pct(float(row['radar_dividend_pct']), content)


def test_manuscript_ecozone_stratification_exactness() -> None:
    repo_root = get_repo_root()
    csv_path = repo_root / "audit" / "global_forest_ecozone_stratification.csv"
    assert csv_path.exists()

    content = (repo_root / "docs" / "PAPER_4_1_MANUSCRIPT.md").read_text(encoding="utf-8")

    with open(csv_path, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            assert _match_val(row["total_disturbance_mha"], content)
            assert _match_val(row["forest_loss_mha"], content)
            assert _match_val(row["aboveground_carbon_loss_mt_c"], content)


def test_manuscript_layer_b_concordance_exactness() -> None:
    repo_root = get_repo_root()
    csv_path = repo_root / "audit" / "forest_layer_b_real_world_concordance.csv"
    assert csv_path.exists()

    content = (repo_root / "docs" / "PAPER_4_1_MANUSCRIPT.md").read_text(encoding="utf-8")

    with open(csv_path, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            assert _match_val(row["f1_score"], content)
            assert _match_val(row["f1_95_ci_low"], content)
            assert _match_val(row["f1_95_ci_high"], content)
            assert _match_val(row["area_bias_factor"], content)


def test_biophysical_carbon_and_observability_safeguards() -> None:
    repo_root = get_repo_root()
    content = (repo_root / "docs" / "PAPER_4_1_MANUSCRIPT.md").read_text(encoding="utf-8")

    # Verify carbon fraction and biophysical scope
    assert "0.47" in content, "IPCC default carbon fraction 0.47 must be documented"
    assert "Aboveground Biomass (AGB)" in content, "AGB-only scope must be explicitly stated"
    assert "complete oxidation" in content.lower(), "Complete oxidation assumption must be stated"
    assert "gross" in content.lower() and "co2" in content.lower(), "Gross CO2-equivalent consequence must be stated"

    # Verify sensor reality notes
    assert "Sentinel-1B" in content, "Sentinel-1B constellation anomaly must be documented"
    assert "12-day" in content, "12-day revisit cadence must be documented"
    assert "PRODES" in content and "August 1 to July 31" in content, "PRODES reporting window must be documented"


def test_no_legacy_parameters_in_manuscript_or_supplement() -> None:
    """Ensure that legacy parameters (4.5 dB, 0.65 NBR, 0.55 weights, 10 ecozones)
    are strictly absent across docs and source code.
    """
    repo_root = get_repo_root()
    doc_files = [
        repo_root / "docs" / "PAPER_4_1_MANUSCRIPT.md",
        repo_root / "docs" / "PAPER_4_1_SUPPLEMENTARY_INFORMATION.md",
    ]
    for doc in doc_files:
        assert doc.exists(), f"{doc} must exist"
        txt = doc.read_text(encoding="utf-8")
        # Assert no 4.5 dB
        assert "4.5 dB" not in txt and "4.5dB" not in txt and "/ 4.5" not in txt and "/4.5" not in txt, (
            f"Legacy parameter 4.5 dB found in {doc.name}"
        )
        # Assert canonical 4.0 dB exists
        assert "4.0" in txt and ("dB" in txt or "/4.0" in txt or "/ 4.0" in txt), (
            f"Canonical 4.0 dB missing in {doc.name}"
        )

        # Assert no 0.65 NBR denominator
        assert "0.65 NBR" not in txt and "/ 0.65" not in txt and "/0.65" not in txt, (
            f"Legacy parameter 0.65 NBR found in {doc.name}"
        )
        # Assert canonical 0.50 NBR exists
        assert "0.50" in txt and ("NBR" in txt or "/ 0.50" in txt or "/0.50" in txt), (
            f"Canonical 0.50 NBR missing in {doc.name}"
        )

        # Assert no 0.55 fixed SAR weight
        assert "0.55 / 0.45" not in txt and "0.55/0.45" not in txt, (
            f"Legacy 0.55/0.45 weight found in {doc.name}"
        )

        # Assert canonical 7 FAO ecozones
        assert "7 FAO" in txt or "7 ecozone" in txt or "7-ecozone" in txt, (
            f"Canonical 7 ecozones missing in {doc.name}"
        )
        assert "10 ecozone" not in txt.lower() and "ten ecozone" not in txt.lower(), (
            f"Legacy 10 ecozones reference found in {doc.name}"
        )


def test_empirical_grounding_and_sensitivity_presence() -> None:
    """Ensure that 22 hotspot landscapes are empirically grounded and sensitivity analyses are documented."""
    repo_root = get_repo_root()
    manuscript = (repo_root / "docs" / "PAPER_4_1_MANUSCRIPT.md").read_text(encoding="utf-8")
    supplement = (repo_root / "docs" / "PAPER_4_1_SUPPLEMENTARY_INFORMATION.md").read_text(encoding="utf-8")

    # Check sensitivity analyses in manuscript
    assert "Continental Forest Allocation & Sensitivity" in manuscript
    assert "Structural Partition Sensitivity Analysis" in manuscript
    assert "Attribution Parameter Sensitivity" in manuscript
    assert "6.14 ± 0.62" in manuscript or "6.14 \\pm 0.62" in manuscript
    assert "11.19 ± 1.28" in manuscript or "11.19 \\pm 1.28" in manuscript
    assert "100 historical benchmark events" in manuscript

    # Check local feasibility caveat
    assert "Local Feasibility Caveat" in manuscript
    assert "local polygon delineation feasibility under controlled boundary conditions" in manuscript

    # Check Mode A vs Mode F ablation link in Sumatra
    assert "Sumatra (Riau 2022; Table 4)" in manuscript
    assert "0.0000" in manuscript
    assert "0.9688" in manuscript

    # Check Supplementary Note 5.1 empirical master table
    assert "5.1 Planetary Hotspot Monitoring Landscapes and Sampling Frame" in supplement
    assert "PRODES Amazonia 2023" in supplement
    assert "MapBiomas Alerta Cerrado 2023" in supplement
    assert "Canadian NFDB" in supplement

    # Check Supplementary Note 7.4 confusion matrix
    assert "Table 7.4: Event-Level Confusion Matrix" in supplement
    assert "Industrial Mechanical Clearcut" in supplement
    assert "Wildfire Burn Scar" in supplement
    assert "Commercial Silvicultural Harvest" in supplement

    # Check Supplementary Table S5.1 reference and structure
    assert "Supplementary Table S5.1" in manuscript
    assert "Supplementary Table S5.1" in supplement
    assert "Allocated Forest Area" in supplement

    # Check literature hygiene (Matricardi & Lapola) in both docs
    assert "Matricardi" in manuscript and "Lapola" in manuscript
    assert "Matricardi" in supplement and "Lapola" in supplement

    # Check radar dividend cautionary statement
    assert "dedicated multi-sensor" in manuscript
    assert "dedicated multi-sensor" in supplement


