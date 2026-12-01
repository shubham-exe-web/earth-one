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
```

All operative $10.0\text{ m}$ rules—including `regime_router` overrides—are centralized in `configs/flood/v2.3_operative_utm10m/operative_config.json` (SHA-256 `6e374d9e76d10d1d2b9f396f7eb907279f0bb7935c7ab746db15c3ff331d53d8`) and loaded via `load_operative_flood_config()` / `load_regime_router_config()`, while historical `v1.0` freeze metadata (`configs/flood/frozen_v1.0/*`) remains preserved untouched.

---

## 2. Automated Regression Test Suite

```bash
python -m pytest -q
```

---

## 3. Complete Flood Pipeline & Table Reproduction

All metrics use a single unified exact Average Precision estimator (`sklearn.metrics.average_precision_score` / matched spatial block-histogram solver), evaluate strictly inside CEMS **`areaOfInterestA`** (`ref_valid_mask == 1`: `9,761,930` validated held-out pixels, flood-only `'5-Flood'`, excluding `9,112,438` non-analyzed outside-AOI pixels as `NoData`), and compute paired block-bootstrap intervals across **`640 m`**, **`1,280 m`**, and **`2,560 m`** blocks ($B = 2,000$):

```bash
# 1. Extract / verify 1536x1536 UTM 10.0 m STAC (exact transformed UTM polygon) + causal S2 + hourly Open-Meteo ERA5 + ref_valid_mask
python scripts/extract_real_eo_validation_stacks.py

# 2. Development cohort calibration sweep (Section 2.5)
python scripts/calibrate_development_thresholds.py

# 3. Executable Table 4A baselines (Otsu, SAR Change, Mode A, Mode B, Mode B + O >= 0.50; all 8 & <=24h primary)
python scripts/evaluate_panel_a_baselines.py

# 4. Matched-coverage (48.65%) leave-one-component-out (LOCO) ablation (Table 4C)
python scripts/run_loco_ablation.py

# 5. Held-out validation, temporal sensitivity windows, Table 2a, Table 2b (pre & post morphology), Table 4B, Table 5, and block-size CIs
python scripts/evaluate_held_out_validation.py

# 6. Complete 8-event (9,761,930 AOI px, 2,515 640m AOI blocks) Table 3 audit, block-size sensitivity, isotonic BSS, semivariograms & correlations
python scripts/run_statistical_tests.py

# 7. Exact pixel-level tri-state tensor reconciliation check (pre & post morphology inside CEMS AOI)
python scripts/evaluate_raster_masks.py

# 8. Regenerate Figures 3, 4, 5, 6 and Supplementary Figures S2, S3
python scripts/generate_reconciled_figures.py
```

---

## 4. Cohort Partitioning & Authoritative `v2.3.1-publication` Summary (`9,761,930` CEMS-AOI-Validated Held-Out Pixels)

- **Development Cohort ($N = 3$; calibration & isotonic fit only):** `EMSR439` (Bangladesh, $\Delta t = -4.79\text{ h}$), `EMSR629` (Pakistan, $-6.32\text{ h}$), `EMSR548` (Italy Catania, $-17.30\text{ h}$).
- **Held-Out Validation Pool ($N = 8$; zero-shot):** `EMSR348` (Mozambique, $-5.62\text{ h}$), `EMSR468` (Italy Tanaro, $-17.11\text{ h}$), `EMSR517` (Germany Moselle, $-5.40\text{ h}$), `EMSR464` (Vietnam, $-40.24\text{ h}$), `EMSR357` (India Mahanadi, $+54.34\text{ h}$), `EMSR445` (Ukraine Prut, $-4.16\text{ h}$), `EMSR567` (Australia Mary, $-109.96\text{ h}$ `$>72\text{ h}^*$` sensitivity flag), `EMSR286` (Colombia Cauca, $+67.33\text{ h}$).

### Key Summary Numbers
- **Full-AOI Domain (`100%` AOI coverage, `9,761,930` px):** Macro AP $= 0.20126$ ($\overline{SR}_{\text{event}} = 27.05\times$) | Pooled AP $= 0.10979$ ($SR_{\text{pool}} = 2.83\times$, $\pi_{\text{pool}} = 3.88\%$) | FPs $= 663,844$.
- **Resolvable Domain ($O \ge 0.50$, `48.65%` AOI coverage, `4,749,168` px):** Macro AP $= \mathbf{0.25887}$ ($+28.6\%$, $\overline{SR}_{\text{event}} = 13.07\times$) | Pooled AP $= \mathbf{0.12305}$ ($+12.1\%$, $SR_{\text{pool}} = 2.18\times$, $\pi_{\text{pool}} = 5.66\%$) | Pre-morphology ($S \ge 0.20$) Precision $= 16.35\%$, Recall $= 45.08\%$, $F_1 = 0.2399$, FPs $= 619,590$ (`-92.3%` vs. Mode A's `8,007,543` FP; `-78.0%` vs. unconstrained Otsu's `2,812,851` FP; `-57.8%` vs. Otsu+$O\ge 0.50$'s `1,468,400` FP); Post-morphology (`tri_state == 1`, `2x2` opening) Precision $= 18.44\%$, Recall $= 41.36\%$, $F_1 = 0.2551$, FPs $= 491,291$ | Withheld flood $= 29.02\%$ (`109,802 / 378,371` px).
- **Strict Primary $\le 24\text{ h}$ Window (`N = 4`: EMSR348, 468, 517, 445):** Macro AP $0.24191 \rightarrow \mathbf{0.26625}$ ($+10.1\%$), Pooled AP $0.18901 \rightarrow \mathbf{0.20404}$ (Precision `21.01%` pre-morph / `26.74%` post-morph, Recall `57.50%`, FPs $= 274,212$ / `188,013`).
