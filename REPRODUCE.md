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

All metrics use a single unified exact Average Precision estimator (`sklearn.metrics.average_precision_score` / matched `64 x 64` block-histogram solver) and paired block-bootstrap resampling ($640\text{ m} \times 640\text{ m}$, $B = 2,000$; `576` blocks within each tile for event CIs and `4,608` pooled blocks for Table 3 reliability CIs):

```bash
# 1. Extract / verify 1536x1536 UTM 10.0 m STAC (exact transformed UTM polygon) + causal S2 + hourly Open-Meteo ERA5
python scripts/extract_real_eo_validation_stacks.py

# 2. Development cohort calibration sweep (Section 2.5)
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

## 4. Cohort Partitioning & Authoritative `v2.3.1-publication` Summary (`18,874,368` Held-Out Pixels)

- **Development Cohort ($N = 3$; calibration & isotonic fit only):** `EMSR439` (Bangladesh, $\Delta t = -4.79\text{ h}$), `EMSR629` (Pakistan, $-6.32\text{ h}$), `EMSR548` (Italy Catania, $-17.30\text{ h}$).
- **Held-Out Validation Pool ($N = 8$; zero-shot):** `EMSR348` (Mozambique, $-5.62\text{ h}$), `EMSR468` (Italy Tanaro, $-17.11\text{ h}$), `EMSR517` (Germany Moselle, $-5.40\text{ h}$), `EMSR464` (Vietnam, $-40.24\text{ h}$), `EMSR357` (India Mahanadi, $+54.34\text{ h}$), `EMSR445` (Ukraine Prut, $-4.16\text{ h}$), `EMSR567` (Australia Mary, $-109.96\text{ h}$ `$>72\text{ h}^*$` sensitivity flag), `EMSR286` (Colombia Cauca, $+67.33\text{ h}$).

### Key Summary Numbers
- **Full-Domain (`100%` coverage):** Macro AP $= 0.14567$ ($\overline{SR}_{\text{event}} = 29.30\times$) | Pooled AP $= 0.05082$ ($SR_{\text{pool}} = 2.53\times$, $\pi_{\text{pool}} = 2.01\%$) | FPs $= 1,539,969$.
- **Resolvable Domain ($O \ge 0.50$, `46.07%` coverage, `8,695,125` px):** Macro AP $= \mathbf{0.18338}$ ($+25.9\%$, $\overline{SR}_{\text{event}} = 16.47\times$) | Pooled AP $= \mathbf{0.05624}$ ($+10.7\%$, $SR_{\text{pool}} = 1.82\times$, $\pi_{\text{pool}} = 3.09\%$) | Precision $= 7.73\%$, Recall $= 45.07\%$, $F_1 = 0.1320$, FPs $= 1,444,198$ (`-91.6%` vs. Mode A's `17,118,330` FP; `-78.4%` vs. unconstrained Otsu's `6,682,209` FP; `-56.9%` vs. Otsu+$O\ge 0.50$'s `3,348,005` FP) | Withheld flood $= 29.16\%$ (`110,562 / 379,163` px).
- **Strict Primary $\le 24\text{ h}$ Window (`N = 4`: EMSR348, 468, 517, 445):** Macro AP $0.21318 \rightarrow \mathbf{0.23191}$ ($+8.8\%$), Pooled AP $0.16154 \rightarrow \mathbf{0.17848}$ (Precision $18.55\%$, Recall $57.50\%$, FPs $= 320,326$).
