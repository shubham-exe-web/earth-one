# Earth One: Master Reproduction Guide

This guide provides end-to-end instructions for reproducing all Version 14 results, tables, benchmarks, and regression suites reported in the *Pure and Applied Geophysics* manuscript from genuine label-blind $1536 \times 1536$ UTM $10.0\text{ m}$ stacks.

---

## 1. Environment Setup

```bash
git clone https://github.com/shubham-exe-web/earth-one.git
cd earth-one

python -m venv .venv
source .venv/bin/activate
pip install -e .
```

All operative $10.0\text{ m}$ benchmark rules (`configs/flood/v2.3_operative_utm10m/operative_config.json`, SHA-256 `0135143bfc61a16a7729795a57e83aa051e3b7cae7b15256805214a841bcdebd`) are loaded consistently via `load_operative_flood_config()`, while historical `v1.0` freeze metadata (`configs/flood/frozen_v1.0/*`) remains preserved untouched.

---

## 2. Automated Regression Test Suite

```bash
python -m pytest -q
```

---

## 3. Complete Flood Pipeline & Table Reproduction

All metrics use a single unified exact Average Precision estimator (`sklearn.metrics.average_precision_score` / matched `64 x 64` block-histogram solver) and paired block-bootstrap resampling ($640\text{ m} \times 640\text{ m}$, $B = 2,000$):

```bash
# 1. Extract / verify 1536x1536 UTM 10.0 m STAC + causal S2 + antecedent hourly Open-Meteo ERA5 stacks
python scripts/extract_real_eo_validation_stacks.py

# 2. Development cohort calibration sweep (Table S1 / Section 2.5)
python scripts/calibrate_development_thresholds.py

# 3. Executable Table 4A baselines (Otsu, SAR Change, Mode A, Mode B, Mode B + O >= 0.50; all 8 & <=24h primary)
python scripts/evaluate_panel_a_baselines.py

# 4. Matched-coverage (46.07%) leave-one-component-out (LOCO) ablation (Table 4C)
python scripts/run_loco_ablation.py

# 5. Held-out validation, temporal sensitivity windows, Table 2a, 2b, 4B (incl. Otsu controls), and Table 5
python scripts/evaluate_held_out_validation.py

# 6. Complete 8-event (18,874,368 px, 4,608 blocks) Table 3 audit, isotonic BSS, semivariogram & correlations
python scripts/run_statistical_tests.py

# 7. Exact pixel-level tri-state tensor reconciliation check
python scripts/evaluate_raster_masks.py

# 8. Regenerate Figures 3, 4, 5, 6 and Supplementary Figures S2, S3
python scripts/generate_reconciled_figures.py
```

---

## 4. Cohort Partitioning & Authoritative V14 Summary (`18,874,368` Held-Out Pixels)

- **Development Cohort ($N = 3$; calibration & isotonic fit only):** `EMSR439` (Bangladesh, $\Delta t = -4.79\text{ h}$), `EMSR629` (Pakistan, $-6.32\text{ h}$), `EMSR548` (Italy Catania, $-17.30\text{ h}$).
- **Held-Out Validation Pool ($N = 8$; zero-shot):** `EMSR348` (Mozambique, $-5.62\text{ h}$), `EMSR468` (Italy Tanaro, $-17.11\text{ h}$), `EMSR517` (Germany Moselle, $-5.40\text{ h}$), `EMSR464` (Vietnam, $-40.24\text{ h}$), `EMSR357` (India Mahanadi, $+54.34\text{ h}$), `EMSR445` (Ukraine Prut, $-4.16\text{ h}$), `EMSR567` (Australia Mary, $-109.96\text{ h}$ `$>72\text{ h}^*$` sensitivity flag), `EMSR286` (Colombia Cauca, $+67.33\text{ h}$).

### Key Summary Numbers
- **Full-Domain (`100%` coverage):** Macro AP $= 0.14379$ ($\overline{SR}_{\text{event}} = 28.80\times$) | Pooled AP $= 0.05083$ ($SR_{\text{pool}} = 2.53\times$, $\pi_{\text{pool}} = 2.01\%$) | FPs $= 1,542,068$.
- **Resolvable Domain ($O \ge 0.50$, `46.07%` coverage, `8,695,125` px):** Macro AP $= \mathbf{0.17933}$ ($+24.7\%$, $\overline{SR}_{\text{event}} = 16.40\times$) | Pooled AP $= \mathbf{0.05623}$ ($+10.6\%$, $SR_{\text{pool}} = 1.82\times$, $\pi_{\text{pool}} = 3.09\%$) | Precision $= 7.73\%$, Recall $= 45.08\%$, $F_1 = 0.1319$, FPs $= 1,445,569$ (`-91.6%` vs. Mode A's `17,118,330` FP; `-78.4%` vs. unconstrained Otsu's `6,682,209` FP; `-56.8%` vs. Otsu+$O\ge 0.50$'s `3,348,005` FP) | Withheld flood $= 29.16\%$ (`110,562 / 379,163` px).
- **Strict Primary $\le 24\text{ h}$ Window (`N = 4`: EMSR348, 468, 517, 445):** Macro AP $0.20941 \rightarrow \mathbf{0.22381}$ ($+6.9\%$), Pooled AP $0.16146 \rightarrow \mathbf{0.17819}$ (Precision $18.49\%$, Recall $57.50\%$, FPs $= 321,697$).
