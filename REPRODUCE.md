# Earth One: Master Reproduction Guide

This guide provides end-to-end instructions for reproducing all versioned Git tag **`v2.3.1-publication`** ([https://github.com/shubham-exe-web/earth-one/tree/v2.3.1-publication](https://github.com/shubham-exe-web/earth-one/tree/v2.3.1-publication)) results, tables, benchmarks, statistical confidence intervals, and regression suites reported in *Pure and Applied Geophysics* from genuine label-blind $1536 \times 1536$ UTM $10.0\text{ m}$ stacks.

---

## 1. Locked Environment & Archival Manifests

| File or Resource | Description |
| :--- | :--- |
| `requirements-lock.txt` | Exact locked cross-platform Python package versions (`pip install -r requirements-lock.txt`) |
| `environment.yml` | Conda/Mamba Python 3.13 + geospatial dependency specification |
| `ENVIRONMENT_PUBLICATION.txt` | Complete runtime and platform provenance ledger |
| `configs/flood/v2.3_operative_utm10m/operative_config.json` | Frozen operative model parameters and regime presets (`SHA-256: 6e374d9e...`) |
| `results/flood_v1.0/event_manifest.csv` | Tabular cohort, sensor timing, CEMS `source.dbf` provenance, and ERA5 manifest (11 events) |
| `results/flood_v1.0/metrics.csv` | Event-level and cohort-summary point estimates and confusion counts |
| `results/flood_v1.0/bootstrap_results.csv` | Complete 640 m / 1,280 m / 2,560 m block, cluster, and Cochran–Mantel–Haenszel 95% CIs |
| `results/flood_v1.0/table_4e_32_strata_2x2.csv` | All 32 Event × Candidate-score $2 \times 2$ contingency tables and Mantel–Haenszel weights for Table 4e |
| `SHA256SUMS.txt` | Cryptographic SHA-256 integrity checks across all rasters, vectors, configs, JSONs, CSVs, and scripts |

```bash
git clone https://github.com/shubham-exe-web/earth-one.git
cd earth-one
git checkout v2.3.1-publication

python -m venv .venv
source .venv/bin/activate
pip install -r requirements-lock.txt
pip install -e .

# Verify SHA-256 integrity across all benchmark rasters, vectors, configs, and ledgers
shasum -a 256 -c SHA256SUMS.txt
```

---

## 2. Automated Regression Test Suite

```bash
python -m pytest -q
```

---

## 3. Complete Flood Pipeline & Table Reproduction

All metrics use a single unified exact Average Precision estimator (`sklearn.metrics.average_precision_score` / matched spatial block-histogram solver), evaluate strictly inside CEMS **`areaOfInterestA ∩ imageFootprintA ∩ (~NotAnalysed)`** (`ref_valid_mask == 1`: `9,727,871` validated held-out pixels, flood-only `'5-Flood'`, excluding `9,146,497` non-analyzed pixels logged under `reference_invalid_excluded_pixels` as `NoData`), and compute paired block-bootstrap intervals across **`640 m`**, **`1,280 m`**, and **`2,560 m`** blocks ($B = 2,000$) plus two-stage hierarchical event-cluster intervals:

```bash
# 1. Stage-3 reference-mask refresh from bundled Stage-2 CEMS vectors with pre/post EO hash assertion
python scripts/extract_real_eo_validation_stacks.py --refresh-ref-masks

# 2. Development cohort calibration sweep (Section 2.5)
python scripts/calibrate_development_thresholds.py

# 3. Executable Table 4a baselines (Otsu, SAR Change, Mode A, Mode B, Mode B + O >= 0.50)
python scripts/evaluate_panel_a_baselines.py

# 4. Matched-coverage (48.69%) leave-one-component-out (LOCO) ablation (Table 4c)
python scripts/run_loco_ablation.py

# 5. Fusion formulation sensitivity, Mantel-Haenszel CMH/RBG/block CIs, BH-adjusted event partial correlations & unrouted C=0 check (Table 4c-e)
python scripts/run_added_value_and_circularity_tests.py

# 6. Held-out validation, temporal & provenance sensitivity windows, Table 2a, Table 2b, Table 4b, Table 5, and block-size CIs
python scripts/evaluate_held_out_validation.py

# 7. Complete 8-event Table 3 audit, block-size sensitivity, hierarchical event-cluster bootstrap, isotonic BSS, semivariograms & LOEO
python scripts/run_statistical_tests.py

# 8. Exact pixel-level tri-state tensor reconciliation check (pre & post morphology inside CEMS valid mask)
python scripts/evaluate_raster_masks.py

# 9. Export tabular CSVs (event_manifest.csv, metrics.csv, bootstrap_results.csv), lockfiles, and SHA256SUMS.txt
python scripts/export_reproducibility_package.py

# 10. Regenerate Figs. 1–6 and Supplementary Figs. S1–S2, and compile PAGEOPH DOCX package
python scripts/generate_reconciled_figures.py
python scripts/rebuild_pageoph_v20_docs.py
python scripts/compile_pageoph_package.py
```

---

## 4. Authoritative `v2.3.1-publication` Summary (`9,727,871` Combined CEMS-Validated Held-Out Pixels)

- **Development Cohort ($N = 3$; calibration & isotonic fit only):** `EMSR439` (Bangladesh, $-4.79\text{ h}$), `EMSR629` (Pakistan, $-6.32\text{ h}$), `EMSR548` (Italy Catania, $-17.30\text{ h}$).
- **Held-Out Validation Pool ($N = 8$; zero-shot):** `EMSR348` (Mozambique, $-5.62\text{ h}$), `EMSR468` (Italy Tanaro, $-17.11\text{ h}$), `EMSR517` (Germany Moselle, $-5.40\text{ h}$), `EMSR464` (Vietnam, $-40.24\text{ h}$), `EMSR357` (India Mahanadi, $+54.34\text{ h}$), `EMSR445` (Ukraine Prut, $-4.16\text{ h}$), `EMSR567` (Australia Mary, $-109.96\text{ h}$ `$>72\text{ h}^*$` sensitivity flag), `EMSR286` (Colombia Cauca, $+67.33\text{ h}$).
- **Full-Valid Domain (`100%` valid coverage, `9,727,871` px):** Macro AP $= 0.20298$ ($\overline{SR}_{\text{event}} = 27.04\times$) | Pooled AP $= 0.10999$ ($SR_{\text{pool}} = 2.83\times$, $\pi_{\text{pool}} = 3.89\%$) | FPs $= 662,317$.
- **Resolvable Domain ($O \ge 0.50$, `48.69%` valid coverage, `4,736,281` px):** Macro AP $= \mathbf{0.25929}$ ($+27.7\%$, cluster $95\%$ CI `$+0.0157$ to $+0.1297$`) | Pooled AP $= \mathbf{0.12326}$ ($+12.1\%$, 640 m block $95\%$ CI `$+0.0087$ to $+0.0181$`, cluster $95\%$ CI `$-0.0027$ to $+0.0819$`) | Pre-morphology Precision $= 16.38\%$, Recall $= 45.08\%$, FPs $= 618,138$; Post-morphology Precision $= 18.47\%$, Recall $= 41.36\%$, FPs $= 490,399$ | Withheld flood $= 29.01\%$ (`109,744 / 378,295` px).
- **Conditional Circularity Control (Table 4e & Table S4c, `N = 792,620` predicted-positive px, `32` Event × Score strata):** Unadjusted marginal pooling gives `16.38%` resolvable vs. `17.31%` unresolvable precision (`OR_marginal = 0.9358`) due to cross-event Simpson-type composition confounding (`EMSR464` contributes `32.2%` of resolvable predictions at `3.10%` precision vs. `9.1%` of unresolvable predictions, whereas `EMSR567` [`76.53%` vs. `65.73%`, within-event `OR = 1.700`] contributes `59.7%` of unresolvable true floods); stratifying by event alone yields `OR_MH,event = 2.2971`, and joint Event × Candidate-score stratification across all `32` strata (`results/flood_v1.0/table_4e_32_strata_2x2.csv`) yields $\mathrm{OR}_{\mathrm{MH}} = \mathbf{1.9693}$ (`1.969` at 3 d.p.; analytical RBG $95\%$ CI `1.9093 to 2.0311`, $\chi^2_{\mathrm{CMH}} = 1,879.42, p < 10^{-99}$; 640 m block-bootstrap $95\%$ CI `1.4890 to 2.5449`, $p < 0.001$; event-cluster $95\%$ CI `1.0815 to 3.6455`); BH-significant negative $O$–FP partial correlation holds in `4` of `7` inferentially evaluable events (`EMSR348, EMSR357, EMSR445, EMSR567`, `q < 0.05`).
