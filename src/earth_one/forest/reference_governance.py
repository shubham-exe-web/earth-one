from __future__ import annotations

"""Forest Disturbance Module 4: Reference Governance & Anti-Circularity Engine.

Enforces strict programmatic governance rules over external reference datasets
(e.g. PRODES, MapBiomas Alerta, GFW Hansen Loss, USFS, CFS), preventing circular validation,
false claims of ground truth, and unmanaged scale disparities.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Sequence


class ForestReferenceRole(str, Enum):
    """Scientific taxonomy of reference dataset usage roles."""
    COMPETING_OPERATIONAL_PRODUCT = "COMPETING_OPERATIONAL_PRODUCT"
    INDEPENDENT_PHYSICAL_VALIDATION = "INDEPENDENT_PHYSICAL_VALIDATION"
    IMPACT_CORROBORATION = "IMPACT_CORROBORATION"
    DEVELOPMENT_CONTEXT = "DEVELOPMENT_CONTEXT"


@dataclass(frozen=True)
class ForestReferenceTarget:
    """Standardized metadata container describing an external reference product."""
    name: str
    provider: str
    role: ForestReferenceRole
    native_spatial_resolution_m: float
    minimum_mapping_unit_ha: float
    primary_sensors: list[str]
    update_frequency: str
    is_spatially_harmonized: bool
    overlapping_forcing_modalities: list[str]


@dataclass
class ReferenceGovernanceAudit:
    """Audit outcome verifying independence and usage legitimacy."""
    reference_name: str
    declared_role: str
    is_independent_physical_truth: bool
    is_pixel_truth_allowed: bool
    circular_leakage_risk_detected: bool
    spatial_resolution_disparity_ratio: float
    mmu_disparity_ratio: float
    scientific_reporting_disclaimer: str


# Standard registry of official external forest reference targets
OFFICIAL_FOREST_REFERENCES: dict[str, ForestReferenceTarget] = {
    "PRODES_AMAZON": ForestReferenceTarget(
        name="PRODES Amazon Deforestation",
        provider="INPE (Instituto Nacional de Pesquisas Espaciais)",
        role=ForestReferenceRole.COMPETING_OPERATIONAL_PRODUCT,
        native_spatial_resolution_m=20.0,
        minimum_mapping_unit_ha=6.25,  # Official PRODES MMU is 6.25 ha
        primary_sensors=["Landsat-8/9", "Sentinel-2", "CBERS-4"],
        update_frequency="Annual",
        is_spatially_harmonized=True,
        overlapping_forcing_modalities=["Optical_SWIR", "Optical_NIR"],
    ),
    "MAPBIOMAS_ALERTA": ForestReferenceTarget(
        name="MapBiomas Alerta Validated Deforestation",
        provider="MapBiomas Network",
        role=ForestReferenceRole.COMPETING_OPERATIONAL_PRODUCT,
        native_spatial_resolution_m=3.0,  # PlanetScope 3m validated
        minimum_mapping_unit_ha=0.10,
        primary_sensors=["PlanetScope", "Sentinel-2"],
        update_frequency="Event_Rapid_Response",
        is_spatially_harmonized=True,
        overlapping_forcing_modalities=["Optical_Spectral"],
    ),
    "GFW_HANSEN_LOSS": ForestReferenceTarget(
        name="Global Forest Change Tree Cover Loss",
        provider="Hansen/UMD/Google",
        role=ForestReferenceRole.COMPETING_OPERATIONAL_PRODUCT,
        native_spatial_resolution_m=30.0,
        minimum_mapping_unit_ha=0.09,
        primary_sensors=["Landsat-7/8/9"],
        update_frequency="Annual",
        is_spatially_harmonized=True,
        overlapping_forcing_modalities=["Optical_Multispectral"],
    ),
    "USFS_CLEARING_AUDIT": ForestReferenceTarget(
        name="USFS FACTS Timber Harvest & LandTrendr Clearing Audit",
        provider="USDA Forest Service",
        role=ForestReferenceRole.COMPETING_OPERATIONAL_PRODUCT,
        native_spatial_resolution_m=30.0,
        minimum_mapping_unit_ha=0.50,
        primary_sensors=["Landsat", "Aerial_Surveys"],
        update_frequency="Annual",
        is_spatially_harmonized=True,
        overlapping_forcing_modalities=["Optical_Historical"],
    ),
    "CANADIAN_FOREST_SERVICE_FIRE": ForestReferenceTarget(
        name="Canadian National Fire Database (NFDB) Burn Perimeters",
        provider="Canadian Forest Service (NRCan)",
        role=ForestReferenceRole.COMPETING_OPERATIONAL_PRODUCT,
        native_spatial_resolution_m=30.0,
        minimum_mapping_unit_ha=1.00,
        primary_sensors=["Landsat", "MODIS", "Provincial_GPS"],
        update_frequency="Annual",
        is_spatially_harmonized=True,
        overlapping_forcing_modalities=["Thermal_Fire", "Optical_Char"],
    ),
    "GEDI_L2A_CANOPY_DROP": ForestReferenceTarget(
        name="GEDI L2A/L4A Relative Canopy Height Profiles",
        provider="NASA / UMD",
        role=ForestReferenceRole.INDEPENDENT_PHYSICAL_VALIDATION,
        native_spatial_resolution_m=25.0,  # 25m footprint
        minimum_mapping_unit_ha=0.05,
        primary_sensors=["GEDI_Spaceborne_Lidar"],
        update_frequency="Sub-orbit_shot",
        is_spatially_harmonized=False,
        overlapping_forcing_modalities=[],
    ),
}


def audit_reference_governance(
    reference: ForestReferenceTarget,
    candidate_feature_sources: Sequence[str] | None = None,
    earth_one_grid_resolution_m: float = 20.0,
    earth_one_mmu_ha: float = 0.52,
) -> ReferenceGovernanceAudit:
    """Audit programmatic governance rules and enforce anti-leakage guards."""
    role = reference.role
    features = list(candidate_feature_sources) if candidate_feature_sources else []

    # Token-based leakage detection
    has_leakage = False
    name_tokens = [t.lower() for t in reference.name.replace("_", " ").split() if len(t) >= 4]
    provider_tokens = [t.lower() for t in reference.provider.replace("_", " ").split() if len(t) >= 4]
    check_tokens = set(name_tokens + provider_tokens)

    for f in features:
        f_norm = f.lower().replace("_", " ")
        if any(tok in f_norm for tok in check_tokens):
            has_leakage = True

    res_disparity = reference.native_spatial_resolution_m / earth_one_grid_resolution_m
    mmu_disparity = reference.minimum_mapping_unit_ha / earth_one_mmu_ha

    if role == ForestReferenceRole.COMPETING_OPERATIONAL_PRODUCT:
        is_physical_truth = False
        pixel_allowed = True
        disclaimer = (
            f"Reference '{reference.name}' is an operational reference (Role: {role.value}). "
            f"Agreement represents OPERATIONAL CONCORDANCE, not direct in-situ physical ground truth. "
            f"Notice MMU disparity: Reference MMU is {reference.minimum_mapping_unit_ha:.2f} ha vs "
            f"Earth One MMU of {earth_one_mmu_ha:.2f} ha (Ratio: {mmu_disparity:.2f}x)."
        )

    elif role == ForestReferenceRole.INDEPENDENT_PHYSICAL_VALIDATION:
        is_physical_truth = True
        pixel_allowed = True
        disclaimer = (
            f"Reference '{reference.name}' is an INDEPENDENT PHYSICAL VALIDATION metric. "
            f"Provides direct physical canopy structural measurement (GEDI Lidar)."
        )

    elif role == ForestReferenceRole.IMPACT_CORROBORATION:
        is_physical_truth = True
        pixel_allowed = False
        disclaimer = (
            f"Reference '{reference.name}' is an IMPACT CORROBORATION metric. "
            f"Must be evaluated at aggregate regional / carbon ledger scales."
        )

    else:
        is_physical_truth = False
        pixel_allowed = True
        disclaimer = "Reference designated for development context only."

    return ReferenceGovernanceAudit(
        reference_name=reference.name,
        declared_role=role.value,
        is_independent_physical_truth=is_physical_truth,
        is_pixel_truth_allowed=pixel_allowed,
        circular_leakage_risk_detected=has_leakage,
        spatial_resolution_disparity_ratio=round(res_disparity, 2),
        mmu_disparity_ratio=round(mmu_disparity, 2),
        scientific_reporting_disclaimer=disclaimer,
    )
