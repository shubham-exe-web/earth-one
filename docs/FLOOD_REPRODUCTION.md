# Earth One Flood Module: Reproduction & Benchmark Execution Guide (`v2.3.1-publication`)

This guide details how to reproduce all `v2.3.1-publication` benchmarks, manifests, statistical tests, and figures reported in *Pure and Applied Geophysics* directly from genuine five-channel $1536 \times 1536$ UTM $10.0\text{ m}$ Earth observation tensors.

## 1. Quick Reproduction

```bash
git clone https://github.com/shubham-exe-web/earth-one.git
cd earth-one
git checkout v2.3.1-publication
pip install -e .

# Verify automated test suite
python -m pytest -q

# Rebuild label-blind 1536x1536 UTM 10.0m stacks (or --refresh-ref-masks from Stage-1 caches + bundled CEMS imageFootprintA/AOI vectors)
python scripts/extract_real_eo_validation_stacks.py --refresh-ref-masks

# Calibration, Baselines (Table 4A), LOCO Ablation (48.69%, Table 4C), Held-Out Validation (Tables 2a/2b/4B/5), Stats (Table 3)
python scripts/calibrate_development_thresholds.py
python scripts/evaluate_panel_a_baselines.py
python scripts/run_loco_ablation.py
python scripts/evaluate_held_out_validation.py
python scripts/run_statistical_tests.py
python scripts/evaluate_raster_masks.py

# Regenerate Fig. 1 (.png + .svg), Fig. 2, Figs. 3–6, and Supplementary Figs. S1–S2
python scripts/generate_reconciled_figures.py
```

---

## 2. Authoritative Configuration & Output Manifests

- **Operative 10 m Configuration (incl. `regime_router` v0.2 presets):** `configs/flood/v2.3_operative_utm10m/operative_config.json` (SHA-256 `6e374d9e76d10d1d2b9f396f7eb907279f0bb7935c7ab746db15c3ff331d53d8`, preserving historical `configs/flood/frozen_v1.0/*` untouched; branch-selection logic & confidence formulas reside in `classify_biophysical_regime()` inside `src/earth_one/regime_router.py`).
- **Extraction & Validation Manifests (Four-Stage Provenance):**
  - `results/flood_v1.0/real_eo_extraction_manifest.json` (Stage-1 STAC extraction commit `ab9d2ed5`, Stage-2 bundled CEMS shapefile commit `ed607cc7` with per-file SHA-256 checksums, Stage-3 `--refresh-ref-masks` with `eo_tensor_sha256_before == eo_tensor_sha256_after` disk-reload assertion, and `reference_invalid_excluded_pixels`)
  - `results/flood_v1.0/validation_manifest_1536_utm10m.json`
- **Dynamic Result Ledgers:**
  - `results/flood_v1.0/development_calibration_sweep.json`
  - `results/flood_v1.0/panel_a_baselines.json`
  - `results/flood_v1.0/ablation_results.json`
  - `results/flood_v1.0/held_out_evaluation_summary.json` (`<=24h N=4`, `<=48h N=5`, `<=72h N=7`, `all_8` sensitivity cohorts + Tables 2a/2b pre- & post-morphology /4A–C/5 + `640 / 1,280 / 2,560 m` block CIs + 4-stage provenance)
  - `results/flood_v1.0/observability_calibration.json` (Table 3 5-bin audit across `9,727,871` combined CEMS-validated px / `2,515` `640 m` blocks, multi-scale `640 / 1,280 / 2,560 m` CIs, semivariograms, tertiles/quartiles/deciles, and correlations)

## 3. Cohort Summary
- **Development Cohort ($N = 3$):** `EMSR439` (Bangladesh), `EMSR629` (Pakistan), `EMSR548` (Italy Catania).
- **Held-Out Validation Pool ($N = 8$, `9,727,871` CEMS `M_AOI ∩ M_ImageFootprint ∩ ~M_NotAnalysed` px out of `18,874,368` tile px):** `EMSR348` (Mozambique), `EMSR468` (Italy Tanaro), `EMSR517` (Germany Moselle), `EMSR464` (Vietnam), `EMSR357` (India Mahanadi), `EMSR445` (Ukraine Prut), `EMSR567` (Australia Mary, `>72h*` temporal sensitivity flag), `EMSR286` (Colombia Cauca, `'5-Flood'` records only).
