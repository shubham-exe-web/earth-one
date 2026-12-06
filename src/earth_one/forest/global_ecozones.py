from __future__ import annotations

"""Forest Disturbance Module 4: Global Ecozones & Continental Stratification Registry.

Standardizes global forest ecosystems based on FAO Global Ecological Zones (GEZ),
recording baseline forest extents, mean aboveground biomass densities (AGB),
cloud occlusion profiles, and primary disturbance dynamics.
"""

from dataclasses import dataclass
from enum import Enum


class FAOForestEcozone(str, Enum):
    """FAO Global Ecological Zones (GEZ) forest classification."""
    TROPICAL_RAINFOREST = "TROPICAL_RAINFOREST"
    TROPICAL_MOIST_DECIDUOUS = "TROPICAL_MOIST_DECIDUOUS"
    TROPICAL_DRY_SAVANNA = "TROPICAL_DRY_SAVANNA"
    SUBTROPICAL = "SUBTROPICAL"
    TEMPERATE = "TEMPERATE"
    BOREAL_TAIGA = "BOREAL_TAIGA"
    MANGROVE = "MANGROVE"


class ContinentalRegion(str, Enum):
    """Continental forest assessment zones."""
    SOUTH_AMERICA = "SOUTH_AMERICA"
    AFRICA = "AFRICA"
    SOUTHEAST_ASIA = "SOUTHEAST_ASIA"
    NORTH_AMERICA = "NORTH_AMERICA"
    EURASIA = "EURASIA"
    OCEANIA = "OCEANIA"


@dataclass(frozen=True)
class EcozoneProfile:
    """Biophysical characteristics of an FAO global forest ecological zone."""
    ecozone: FAOForestEcozone
    display_name: str
    global_forest_area_mha: float       # Million hectares
    mean_aboveground_biomass_mg_per_ha: float # Mg dry matter / ha
    mean_cloud_cover_pct: float         # Annual average optical cloud occlusion
    primary_loss_drivers: list[str]
    sar_cloud_dividend_potential: str  # "VERY_HIGH" | "HIGH" | "MEDIUM" | "LOW"


GLOBAL_ECOZONE_PROFILES: dict[FAOForestEcozone, EcozoneProfile] = {
    FAOForestEcozone.TROPICAL_RAINFOREST: EcozoneProfile(
        ecozone=FAOForestEcozone.TROPICAL_RAINFOREST,
        display_name="Tropical Humid Evergreen Rainforest",
        global_forest_area_mha=1420.0,
        mean_aboveground_biomass_mg_per_ha=280.0,
        mean_cloud_cover_pct=72.0,
        primary_loss_drivers=["Cattle_Ranching", "Soy_Commodity", "Logging_Roads", "Oil_Palm"],
        sar_cloud_dividend_potential="VERY_HIGH",
    ),
    FAOForestEcozone.TROPICAL_MOIST_DECIDUOUS: EcozoneProfile(
        ecozone=FAOForestEcozone.TROPICAL_MOIST_DECIDUOUS,
        display_name="Tropical Moist Deciduous Forest",
        global_forest_area_mha=410.0,
        mean_aboveground_biomass_mg_per_ha=180.0,
        mean_cloud_cover_pct=55.0,
        primary_loss_drivers=["Shifting_Agriculture", "Infrastructure", "Smallholder_Crops"],
        sar_cloud_dividend_potential="HIGH",
    ),
    FAOForestEcozone.TROPICAL_DRY_SAVANNA: EcozoneProfile(
        ecozone=FAOForestEcozone.TROPICAL_DRY_SAVANNA,
        display_name="Tropical Dry Forest & Savanna Woodland",
        global_forest_area_mha=380.0,
        mean_aboveground_biomass_mg_per_ha=95.0,
        mean_cloud_cover_pct=32.0,
        primary_loss_drivers=["Agricultural_Expansion", "Charcoal_Extraction", "Pasture"],
        sar_cloud_dividend_potential="MEDIUM",
    ),
    FAOForestEcozone.SUBTROPICAL: EcozoneProfile(
        ecozone=FAOForestEcozone.SUBTROPICAL,
        display_name="Subtropical Humid & Dry Forest",
        global_forest_area_mha=310.0,
        mean_aboveground_biomass_mg_per_ha=140.0,
        mean_cloud_cover_pct=48.0,
        primary_loss_drivers=["Commercial_Silviculture_Rotations", "Urbanization", "Fire"],
        sar_cloud_dividend_potential="MEDIUM",
    ),
    FAOForestEcozone.TEMPERATE: EcozoneProfile(
        ecozone=FAOForestEcozone.TEMPERATE,
        display_name="Temperate Oceanic & Continental Forest",
        global_forest_area_mha=720.0,
        mean_aboveground_biomass_mg_per_ha=160.0,
        mean_cloud_cover_pct=58.0,
        primary_loss_drivers=["Commercial_Timber_Harvest", "Bark_Beetle", "Drought_Dieback"],
        sar_cloud_dividend_potential="HIGH",
    ),
    FAOForestEcozone.BOREAL_TAIGA: EcozoneProfile(
        ecozone=FAOForestEcozone.BOREAL_TAIGA,
        display_name="Boreal Coniferous Taiga & Peatland",
        global_forest_area_mha=1160.0,
        mean_aboveground_biomass_mg_per_ha=85.0,
        mean_cloud_cover_pct=64.0,
        primary_loss_drivers=["Mega_Wildfires", "Peatland_Burning", "Industrial_Logging"],
        sar_cloud_dividend_potential="VERY_HIGH",
    ),
    FAOForestEcozone.MANGROVE: EcozoneProfile(
        ecozone=FAOForestEcozone.MANGROVE,
        display_name="Coastal Mangrove Ecosystems",
        global_forest_area_mha=15.0,
        mean_aboveground_biomass_mg_per_ha=220.0,
        mean_cloud_cover_pct=68.0,
        primary_loss_drivers=["Aquaculture_Shrimp_Ponds", "Coastal_Development", "Storm_Surge"],
        sar_cloud_dividend_potential="VERY_HIGH",
    ),
}


@dataclass(frozen=True)
class GlobalHotspotLandscape:
    """Representative planetary forest hotspot landscape for operational monitoring."""
    landscape_id: str
    region_name: str
    continent: ContinentalRegion
    primary_ecozone: FAOForestEcozone
    bbox_wgs84: tuple[float, float, float, float]
    annual_disturbance_rate_estimate_pct: float
    fire_susceptibility_pct: float
    empirical_source: str = "FAO FRA / Regional Remote Sensing Baselines"
    rate_uncertainty_ci95_low_pct: float = 0.0
    rate_uncertainty_ci95_high_pct: float = 0.0
    fire_reference_basis: str = "NASA VIIRS / MODIS Active Fire"


# Planetary Hotspot Landscapes covering all 7 FAO ecozones and 6 continents
GLOBAL_HOTSPOT_LANDSCAPES: list[GlobalHotspotLandscape] = [
    # South America
    GlobalHotspotLandscape(
        "SA-AMZ-PARA", "Eastern Amazon Arc of Deforestation (Pará, Brazil)",
        ContinentalRegion.SOUTH_AMERICA, FAOForestEcozone.TROPICAL_RAINFOREST,
        (-55.0, -8.0, -50.0, -3.0), 0.85, 25.0,
        "PRODES Amazonia 2023 (Pará)", 0.60, 1.10, "INPE Queimadas / VIIRS 375m",
    ),
    GlobalHotspotLandscape(
        "SA-AMZ-ROND", "Southern Amazon Agricultural Frontier (Rondônia, Brazil)",
        ContinentalRegion.SOUTH_AMERICA, FAOForestEcozone.TROPICAL_RAINFOREST,
        (-64.0, -12.5, -60.0, -8.5), 0.72, 30.0,
        "PRODES 2023 / MapBiomas Alert (Rondônia)", 0.51, 0.93, "INPE Queimadas / VIIRS",
    ),
    GlobalHotspotLandscape(
        "SA-CER-MATO", "Cerrado Agricultural Expansion (MATOPIBA, Brazil)",
        ContinentalRegion.SOUTH_AMERICA, FAOForestEcozone.TROPICAL_DRY_SAVANNA,
        (-48.0, -14.0, -44.0, -9.0), 1.10, 15.0,
        "MapBiomas Alerta Cerrado 2023 (MATOPIBA)", 0.78, 1.42, "VIIRS I-Band Thermal Hotspots",
    ),
    GlobalHotspotLandscape(
        "SA-CHA-GRAN", "Gran Chaco Dry Forest Clearing (Argentina / Paraguay)",
        ContinentalRegion.SOUTH_AMERICA, FAOForestEcozone.TROPICAL_DRY_SAVANNA,
        (-63.0, -25.0, -58.0, -20.0), 0.95, 20.0,
        "Guyra Paraguay / GFW Dry Chaco Clearing", 0.67, 1.23, "VIIRS Active Fire Detections",
    ),
    GlobalHotspotLandscape(
        "SA-AMA-MANG", "Amapá Coastal Mangrove Belt (Northern Brazil)",
        ContinentalRegion.SOUTH_AMERICA, FAOForestEcozone.MANGROVE,
        (-51.5, 0.5, -49.5, 2.5), 0.35, 5.0,
        "Global Mangrove Watch (GMW) / ICMBio", 0.25, 0.45, "Coastal Low Fire Baseline",
    ),

    # Africa
    GlobalHotspotLandscape(
        "AF-CON-DRC", "Central Congo Basin (Équateur / Tshuapa, DRC)",
        ContinentalRegion.AFRICA, FAOForestEcozone.TROPICAL_RAINFOREST,
        (18.0, -1.5, 24.0, 2.5), 0.45, 10.0,
        "FACET / OSFAC Congo Basin Forest Monitor", 0.32, 0.58, "VIIRS Understory / Agricultural Fire",
    ),
    GlobalHotspotLandscape(
        "AF-GAB-MOIS", "Gabon Dense Humid Forest Reserve (Ogooué, Gabon)",
        ContinentalRegion.AFRICA, FAOForestEcozone.TROPICAL_RAINFOREST,
        (9.5, -2.0, 13.5, 1.5), 0.20, 5.0,
        "AGEOS Gabon National Forest Observatory", 0.14, 0.26, "Protected Humid Forest Low Fire",
    ),
    GlobalHotspotLandscape(
        "AF-GHA-MOIS", "Upper Guinean Moist Deciduous Belt (Ghana / Côte d'Ivoire)",
        ContinentalRegion.AFRICA, FAOForestEcozone.TROPICAL_MOIST_DECIDUOUS,
        (-4.0, 5.5, -1.5, 7.5), 0.75, 18.0,
        "Forestry Commission Ghana / GFW West Africa", 0.53, 0.97, "Agricultural Boundary Burning",
    ),
    GlobalHotspotLandscape(
        "AF-MIO-ZAMB", "Miombo Woodland Charcoal Frontier (Copperbelt, Zambia)",
        ContinentalRegion.AFRICA, FAOForestEcozone.TROPICAL_DRY_SAVANNA,
        (26.0, -14.0, 31.0, -10.0), 0.65, 35.0,
        "FAO FRA / Zambia Forestry Department", 0.46, 0.84, "Miombo Charcoal / Savanna Burning",
    ),
    GlobalHotspotLandscape(
        "AF-MAD-HUMI", "Madagascar Eastern Humid Escarpment (Atsinanana)",
        ContinentalRegion.AFRICA, FAOForestEcozone.TROPICAL_RAINFOREST,
        (47.5, -19.5, 50.0, -14.5), 0.90, 25.0,
        "Madagascar National Parks / GFW Rainforest", 0.64, 1.16, "Tavy Slash-and-Burn Agriculture",
    ),

    # Southeast Asia & Oceania
    GlobalHotspotLandscape(
        "SE-RIA-SUMA", "Riau Peat Swamp Forest & Oil Palm (Sumatra, Indonesia)",
        ContinentalRegion.SOUTHEAST_ASIA, FAOForestEcozone.TROPICAL_RAINFOREST,
        (100.5, -1.0, 103.5, 2.0), 1.25, 35.0,
        "MoEF Indonesia / GFW Riau Peat Concessions", 0.88, 1.62, "Peatland Drainage Canals / Fire",
    ),
    GlobalHotspotLandscape(
        "SE-KAL-BORN", "Kalimantan Peatland & Dipterocarp Forest (Borneo, Indonesia)",
        ContinentalRegion.SOUTHEAST_ASIA, FAOForestEcozone.TROPICAL_RAINFOREST,
        (111.0, -3.5, 116.0, 1.0), 0.90, 40.0,
        "MoEF Indonesia / Borneo Peat Watch", 0.64, 1.16, "Peatland Drainage / El Niño Fires",
    ),
    GlobalHotspotLandscape(
        "SE-IND-MOIS", "Central Deccan Moist Deciduous Belt (Odisha / MP, India)",
        ContinentalRegion.SOUTHEAST_ASIA, FAOForestEcozone.TROPICAL_MOIST_DECIDUOUS,
        (81.0, 19.5, 85.0, 23.0), 0.40, 22.0,
        "Forest Survey of India (FSI) State of Forest", 0.28, 0.52, "Deciduous Surface Leaf-Litter Fire",
    ),
    GlobalHotspotLandscape(
        "SE-SUN-MANG", "Sundaland Peat Mangrove Shorelines (Riau / Johor)",
        ContinentalRegion.SOUTHEAST_ASIA, FAOForestEcozone.MANGROVE,
        (102.5, 1.0, 104.5, 2.5), 0.55, 10.0,
        "Mangrove Action Project / GMW Sundaland", 0.39, 0.71, "Coastal Aquaculture Conversion",
    ),
    GlobalHotspotLandscape(
        "SE-PAP-NEWG", "New Guinea Intact Lowland Rainforest (Papua / PNG)",
        ContinentalRegion.SOUTHEAST_ASIA, FAOForestEcozone.TROPICAL_RAINFOREST,
        (136.0, -6.0, 144.0, -2.0), 0.35, 8.0,
        "PNG Forest Authority / MoEF Papua", 0.25, 0.45, "Logging Concession Skid Road Incursions",
    ),
    GlobalHotspotLandscape(
        "OC-AUS-EASY", "Eastern Australian Temperate Eucalyptus (NSW / Victoria)",
        ContinentalRegion.OCEANIA, FAOForestEcozone.TEMPERATE,
        (148.0, -37.5, 153.5, -31.0), 0.40, 65.0,
        "ABARES National Forest Inventory Australia", 0.28, 0.52, "Eucalyptus Bushfire / Prescribed Burning",
    ),

    # North America
    GlobalHotspotLandscape(
        "NA-BOR-NWTC", "Western Boreal Taiga Wildfire Complex (NWT, Canada)",
        ContinentalRegion.NORTH_AMERICA, FAOForestEcozone.BOREAL_TAIGA,
        (-120.0, 60.0, -112.0, 65.0), 0.80, 85.0,
        "Canadian NFDB / NWT Wildfire Complex 2023", 0.56, 1.04, "Megafire Lightning Ignitions 2023",
    ),
    GlobalHotspotLandscape(
        "NA-PNW-OREG", "Pacific Northwest Coniferous Timber Belt (Oregon / Washington)",
        ContinentalRegion.NORTH_AMERICA, FAOForestEcozone.TEMPERATE,
        (-124.5, 43.0, -121.0, 47.5), 0.60, 10.0,
        "USFS FACTS Timber Sales / Conifer Clearings", 0.42, 0.78, "Mixed-Severity Conifer Fire",
    ),
    GlobalHotspotLandscape(
        "NA-SEU-PINE", "Southeastern US Intensive Pine Belt (Georgia / Alabama)",
        ContinentalRegion.NORTH_AMERICA, FAOForestEcozone.SUBTROPICAL,
        (-88.0, 30.5, -81.0, 34.5), 1.40, 8.0,
        "USFS FIA / Southern Pine Plantation Harvests", 0.99, 1.81, "Controlled Silvicultural Underburns",
    ),

    # Eurasia
    GlobalHotspotLandscape(
        "EU-SIB-KRAS", "Central Siberian Boreal Taiga (Krasnoyarsk / Sakha, Russia)",
        ContinentalRegion.EURASIA, FAOForestEcozone.BOREAL_TAIGA,
        (90.0, 58.0, 105.0, 66.0), 0.75, 80.0,
        "Rosleskhoz / Sukachev Forest Institute Siberia", 0.53, 0.97, "Boreal Siberian Megafire Complex",
    ),
    GlobalHotspotLandscape(
        "EU-SCA-SWED", "Scandinavian Managed Boreal Forest (Central Sweden)",
        ContinentalRegion.EURASIA, FAOForestEcozone.BOREAL_TAIGA,
        (13.0, 59.0, 19.0, 64.0), 0.85, 5.0,
        "Swedish Forest Agency (Skogsstyrelsen)", 0.60, 1.10, "Managed Silviculture Low Fire",
    ),
    GlobalHotspotLandscape(
        "EU-CEN-GERM", "Central European Temperate Spruce (Harz / Thuringia, Germany)",
        ContinentalRegion.EURASIA, FAOForestEcozone.TEMPERATE,
        (9.5, 50.5, 12.5, 52.5), 0.50, 5.0,
        "ThüringenForst / DWD Forest Health Salvage", 0.35, 0.65, "Bark Beetle Salvage / Low Fire",
    ),
]
