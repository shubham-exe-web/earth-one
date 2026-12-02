# Earth One: Master Reproduction Guide

This guide provides end-to-end instructions for reproducing all release **`v2.3.1-publication`** results, tables, benchmarks, and regression suites reported in *Pure and Applied Geophysics* from genuine label-blind $1536 \times 1536$ UTM $10.0\text{ m}$ stacks.

---

## 1. Environment Setup

```bash
git clone https://github.com/shubham-exe-web/earth-one.git
cd earth-one
git checkout v2.3.1-publication

python -m venv .venv
source .venv/bin/activate
pip install -e .
# Or inspect exact pinned publication dependencies: ENVIRONMENT_PUBLICATION.txt
```

All operative $10.0\text{ m}$ rules—including `regime_router` overrides—are centralized in `configs/flood/v2.3_operative_utm10m/operative_config.json` (SHA-256 `6e374d9e76d10d1d2b9f396f7eb907279f0bb7935c7ab746db15c3ff331d53d8`) and loaded via `load_operative_flood_config()` / `load_regime_router_config()`, while historical `v1.0` freeze metadata (`configs/flood/frozen_v1.0/*`) remains preserved untouched.

---

## 2. Automated Regression Test Suite

```bash
python -m pytest -q
```

---

## 3. Complete Flood Pipeline & Table Reproduction

All metrics use a single unified exact Average Precision estimator (`sklearn.metrics.average_precision_score` / matched spatial block-histogram solver), evaluate strictly inside CEMS **`areaOfInterestA ∩ imageFootprintA ∩ (~NotAnalysed)`** (`ref_valid_mask == 1`: `9,727,871` validated held-out pixels, flood-only `'5-Flood'`, excluding `9,146,497` non-analyzed pixels logged under `reference_invalid_excluded_pixels` as `NoData`), and compute paired block-bootstrap intervals across **`640 m`**, **`1,280 m`**, and **`2,560 m`** blocks ($B = 2,000$). Four-stage provenance (Stage-1 EO tensor extraction commit `ab9d2ed5` with immutable `eo_tensor_sha256`, Stage-2 bundled CEMS source-vector commit `ed607cc7` with shapefile SHA-256 digests, Stage-3 `--refresh-ref-masks` asserting `eo_tensor_sha256_before == eo_tensor_sha256_after` after disk reload, and Stage-4 evaluation commit + `operative_config_sha256`) is logged directly in `results/flood_v1.0/real_eo_extraction_manifest.json` and evaluation JSON outputs:

```bash
# 1. Stage-3 reference-mask refresh from bundled Stage-2 CEMS vectors with pre/post EO hash assertion (or omit flag for full Stage-1 STAC extraction)
python scripts/extract_real_eo_validation_stacks.py --refresh-ref-masks

# 2. Development cohort calibration sweep (Section 2.5)
python scripts/calibrate_development_thresholds.py

# 3. Executable Table 4A baselines (Otsu, SAR Change, Mode A, Mode B, Mode B + O >= 0.50; all 8 & <=24h primary)
python scripts/evaluate_panel_a_baselines.py

# 4. Matched-coverage (48.69%) leave-one-component-out (LOCO) ablation (Table 4C)
python scripts/run_loco_ablation.py

# 5. Held-out validation, temporal sensitivity windows, Table 2a, Table 2b (pre & post morphology), Table 4B, Table 5, and block-size CIs
python scripts/evaluate_held_out_validation.py

# 6. Complete 8-event (9,727,871 valid px, 2,515 640m AOI blocks) Table 3 audit, block-size sensitivity, hierarchical cluster bootstrap, isotonic BSS, semivariograms & correlations
python scripts/run_statistical_tests.py

# 7. Fusion mathematical formulation comparisons & observability-circularity controls (Table 4d, Table 4e)
python scripts/run_added_value_and_circularity_tests.py

# 8. Exact pixel-level tri-state tensor reconciliation check (pre & post morphology inside CEMS valid mask)
python scripts/evaluate_raster_masks.py

# 9. Regenerate Fig. 1 (.png + .svg), Fig. 2 (Natural Earth map), Figs. 3–6, and Supplementary Figs. S1–S2
python scripts/generate_reconciled_figures.py
```

---

## 4. Cohort Partitioning & Authoritative `v2.3.1-publication` Summary (`9,727,871` Combined CEMS-Validated Held-Out Pixels)

- **Development Cohort ($N = 3$; calibration & isotonic fit only):** `EMSR439` (Bangladesh, $\Delta t = -4.79\text{ h}$), `EMSR629` (Pakistan, $-6.32\text{ h}$), `EMSR548` (Italy Catania, $-17.30\text{ h}$).
- **Held-Out Validation Pool ($N = 8$; zero-shot):** `EMSR348` (Mozambique, $-5.62\text{ h}$), `EMSR468` (Italy Tanaro, $-17.11\text{ h}$), `EMSR517` (Germany Moselle, $-5.40\text{ h}$), `EMSR464` (Vietnam, $-40.24\text{ h}$), `EMSR357` (India Mahanadi, $+54.34\text{ h}$), `EMSR445` (Ukraine Prut, $-4.16\text{ h}$), `EMSR567` (Australia Mary, $-109.96\text{ h}$ `$>72\text{ h}^*$` sensitivity flag), `EMSR286` (Colombia Cauca, $+67.33\text{ h}$).

### Key Summary Numbers
- **Full-Valid Domain (`100%` valid coverage, `9,727,871` px):** Macro AP $= 0.20298$ ($\overline{SR}_{\text{event}} = 27.04\times$) | Pooled AP $= 0.10999$ ($SR_{\text{pool}} = 2.83\times$, $\pi_{\text{pool}} = 3.89\%$) | FPs $= 662,317$.
- **Resolvable Domain ($O \ge 0.50$, `48.69%` valid coverage, `4,736,281` px):** Macro AP $= \mathbf{0.25929}$ ($+27.7\%$, $\overline{SR}_{\text{event}} = 13.07\times$) | Pooled AP $= \mathbf{0.12326}$ ($+12.1\%$, $SR_{\text{pool}} = 2.17\times$, $\pi_{\text{pool}} = 5.67\%$) | Pre-morphology ($S \ge 0.20$) Precision $= 16.38\%$, Recall $= 45.08\%$, $F_1 = 0.2403$, FPs $= 618,138$ (`-92.3%` vs. Mode A's `7,976,907` FP; `-77.9%` vs. unconstrained Otsu's `2,803,199` FP; `-57.9%` vs. Otsu+$O\ge 0.50$'s `1,466,639` FP); Post-morphology (`tri_state == 1`, `2x2` opening) Precision $= 18.47\%$, Recall $= 41.36\%$, $F_1 = 0.2553$, FPs $= 490,399$ | Withheld flood $= 29.01\%$ (`109,744 / 378,295` px).
- **Strict Primary $\le 24\text{ h}$ Window (`N = 4`: EMSR348, 468, 517, 445):** Macro AP $0.24218 \rightarrow \mathbf{0.26655}$ ($+10.1\%$), Pooled AP $0.18963 \rightarrow \mathbf{0.20474}$ (Precision `21.10%` pre-morph / `26.83%` post-morph, Recall `57.50%`, FPs $= 272,784$ / `187,133`).
