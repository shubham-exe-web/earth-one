from __future__ import annotations

import numpy as np
from earth_one.forest.global_ecozones import (
    FAOForestEcozone,
    ContinentalRegion,
    GLOBAL_ECOZONE_PROFILES,
    GLOBAL_HOTSPOT_LANDSCAPES,
)
from earth_one.forest.global_assessment import (
    execute_planetary_forest_assessment,
    GlobalForestAssessmentResult,
)


def test_global_ecozone_profiles_completeness():
    assert len(GLOBAL_ECOZONE_PROFILES) == 7
    total_area_mha = sum(p.global_forest_area_mha for p in GLOBAL_ECOZONE_PROFILES.values())
    assert total_area_mha >= 4000.0  # Planetary forest area is ~4.06 billion ha

    for eco, profile in GLOBAL_ECOZONE_PROFILES.items():
        assert profile.mean_aboveground_biomass_mg_per_ha > 0.0
        assert 0.0 <= profile.mean_cloud_cover_pct <= 100.0
        assert len(profile.primary_loss_drivers) > 0


def test_global_hotspot_landscapes():
    assert len(GLOBAL_HOTSPOT_LANDSCAPES) == 22
    continents_present = {h.continent for h in GLOBAL_HOTSPOT_LANDSCAPES}
    assert len(continents_present) == 6  # All 6 inhabited continental regions represented

    ecozones_present = {h.primary_ecozone for h in GLOBAL_HOTSPOT_LANDSCAPES}
    assert len(ecozones_present) == 7   # All 7 FAO ecozones represented

    for h in GLOBAL_HOTSPOT_LANDSCAPES:
        assert h.annual_disturbance_rate_estimate_pct > 0.0
        assert 0.0 <= h.fire_susceptibility_pct <= 100.0


def test_execute_planetary_forest_assessment():
    res: GlobalForestAssessmentResult = execute_planetary_forest_assessment(assessment_year=2023)

    assert res.assessment_year == 2023
    assert res.total_global_forest_area_mha == 4060.0
    assert res.total_global_disturbance_mha > 15.0  # Planetary annual disturbance is typically 20-30 Mha
    assert res.global_forest_loss_clearing_mha > 0.0
    assert res.global_forest_degradation_mha > 0.0
    assert res.global_temporary_disturbance_mha > 0.0

    # Sum of components must match total disturbance
    component_sum = (
        res.global_forest_loss_clearing_mha
        + res.global_forest_degradation_mha
        + res.global_temporary_disturbance_mha
    )
    assert np.isclose(res.total_global_disturbance_mha, component_sum, atol=0.1)

    # Carbon and CO2e conversion check
    expected_co2 = res.total_carbon_loss_mt_c * (44.0 / 12.0)
    assert np.isclose(res.total_co2_equivalent_emissions_mt_co2e, expected_co2, atol=0.2)

    # Radar dividend bounds
    assert 0.0 < res.total_radar_dividend_mha <= res.total_global_disturbance_mha
    assert 30.0 <= res.mean_global_radar_dividend_pct <= 80.0

    # Continental ledgers
    assert len(res.continental_ledgers) == 6
    for c in res.continental_ledgers:
        assert c.total_disturbance_area_mha > 0.0
        assert c.aboveground_carbon_loss_mt_c > 0.0

    # Ecozone ledgers
    assert len(res.ecozone_ledgers) == 7
    for e in res.ecozone_ledgers:
        assert e.total_disturbance_mha > 0.0
        assert e.aboveground_carbon_loss_mt_c > 0.0


def test_propagate_carbon_uncertainty():
    from earth_one.forest.global_assessment import propagate_carbon_uncertainty, CarbonUncertaintyEstimate

    res = execute_planetary_forest_assessment(assessment_year=2023)
    unc: CarbonUncertaintyEstimate = propagate_carbon_uncertainty(res.ecozone_ledgers)

    assert unc.carbon_loss_uncertainty_mt_c > 0.0
    assert 5.0 <= unc.relative_uncertainty_pct <= 25.0
    assert unc.carbon_loss_ci95_low_mt_c < res.total_carbon_loss_mt_c < unc.carbon_loss_ci95_high_mt_c
    assert unc.co2_uncertainty_mt_co2e > 0.0
    # Variance shares must sum to ~1.0
    total_var_share = (
        unc.area_variance_fraction
        + unc.biomass_variance_fraction
        + unc.degradation_factor_variance_fraction
        + unc.carbon_fraction_variance_fraction
    )
    assert np.isclose(total_var_share, 1.0, atol=0.01)
    assert unc.biomass_variance_fraction > unc.area_variance_fraction


def test_propagate_carbon_uncertainty_monte_carlo():
    from earth_one.forest.global_assessment import propagate_carbon_uncertainty_monte_carlo

    res = execute_planetary_forest_assessment(assessment_year=2023)
    mc_uncorr = propagate_carbon_uncertainty_monte_carlo(res.ecozone_ledgers, n_draws=2000, area_biomass_corr=0.0)
    mc_corr = propagate_carbon_uncertainty_monte_carlo(res.ecozone_ledgers, n_draws=2000, area_biomass_corr=0.30)

    assert np.isclose(mc_uncorr["mc_mean_mt_c"], res.total_carbon_loss_mt_c, rtol=0.05)
    assert mc_uncorr["mc_sd_mt_c"] > 200.0
    assert mc_corr["mc_sd_mt_c"] > mc_uncorr["mc_sd_mt_c"]
