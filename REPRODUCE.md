# Earth One: Master Reproduction Guide

This guide provides end-to-end instructions for reproducing all results, tables, benchmarks, and regression suites reported in the Earth One publications (*Pure and Applied Geophysics*).

---

## 1. Environment Setup

```bash
git clone https://github.com/shubham-exe-web/earth-one.git
cd earth-one

python -m venv .venv
source .venv/bin/activate
pip install -e .
```

---

## 2. Automated Regression Test Suite (10 / 10 Passing)

To verify complete repository and scientific integrity:

```bash
python -m pytest tests/test_physics_gates.py tests/test_abstention.py tests/test_raster_confusion_matrix.py
```
Expected output:
```text
tests/test_physics_gates.py .....          [ 50%]
tests/test_abstention.py ...               [ 80%]
tests/test_raster_confusion_matrix.py ..   [100%]
============================== 10 passed in ~2.1s ===============================
```

---

## 3. Flood Module Benchmark Execution & Table Reproduction

All experimental benchmarks and tables can be reproduced directly from the frozen benchmark tensors in `data/flood_benchmark_rasters/` and bundled CEMS vectors in `data/cems_reference_vectors/`:

```bash
# 1. Extract real Planetary Computer STAC + Open-Meteo ERA5 stacks (label-blind 1536x1536 UTM 10.0 m)
python scripts/extract_real_eo_validation_stacks.py

# 2. Evaluate Table 4A real-EO baselines (Otsu, Change Detection, Mode A, Mode B) on unified 1536x1536 UTM grids
python scripts/evaluate_panel_a_baselines.py

# 3. Evaluate Held-Out Multi-Regime Validation (Tables 2a, 2b, 4B, 4C, 5)
# Dynamically loads 1536x1536 real-EO raster tensors and derives macro & concatenated pooled PR-AUC and dual skill ratios
python scripts/evaluate_held_out_validation.py

# 4. Leave-One-Observability-Component-Out (LOCO) Ablation (Table 4C)
# Evaluates 5 component ablations and random retention control under matched coverage (47.26%)
python scripts/run_loco_ablation.py

# 5. Complete 8-Event Statistical Reliability Audit, Empirical UTM Semivariogram, Correlation & Bootstrap (Tables 3, S4)
# Computes 8-event (18,874,368 px, 4,608 blocks) pooled reliability audit, empirical semivariogram range, and 95% bootstrap CIs
python scripts/run_statistical_tests.py

# 6. Regenerate Publication Figures 3, 4, 5, 6 and Supplementary Figures S2, S3
python scripts/generate_reconciled_figures.py
```

---

## 4. Cohort Partitioning & Experimental Architecture

The evaluation architecture is strictly partitioned into:
- **Development Cohort ($N = 3$ activations; reference only):**
  - EMSR439 (Bangladesh, Cyclone Amphan)
  - EMSR629 (Pakistan, Indus Mega-Flood)
  - EMSR548 (Italy, Catania Pluvial Flood)
- **Held-Out Validation Pool ($N = 8$ activations; zero-shot evaluated):**
  - EMSR348 (Mozambique, Cyclone Idai)
  - EMSR468 (Italy, Tanaro Alpine Flood)
  - EMSR517 (Germany, Moselle Valley Flash Flood)
  - EMSR464 (Vietnam, Ha Tinh Monsoon Flood)
  - EMSR357 (India, Mahanadi Delta Flood)
  - EMSR445 (Ukraine, Prut River Flood)
  - EMSR567 (Australia, Mary River Flood)
  - EMSR286 (Colombia, Cauca River Flood)

### Summary Metrics across 8 Held-Out Activations (`18,874,368` pixels, `1536 x 1536` UTM $10.0\text{ m}$):
- **Full-Domain PR-AUC:** Macro $= 0.17064$ | Pooled $= 0.05026$ | Class Prevalence $= 2.01\%$
  - Dual Skill Ratios: **Macro Event SR $= 25.99\times$** | **Pooled SR $= 2.50\times$**
- **Resolvable Domain PR-AUC ($O \ge 0.50$, $47.26\%$ operating coverage):** Macro $= 0.20702$ ($\bar{\pi}_{\text{res}} = 3.44\%$) | Pooled $= 0.05532$ ($\pi_{\text{pool, res}} = 3.04\%$)
  - Dual Skill Ratios: **Macro Event SR $= 13.11\times$** | **Pooled SR $= 1.82\times$**
  - Relative PR-AUC Gain: **$+21.3\%$** (macro) / **$+10.1\%$** (pooled)
- **False Alarm Footprint Reduction:** **$-6.9\%$** ($1,480,369 \rightarrow 1,378,331$ false-positive pixels; `91.5%` reduction vs additive Mode A's `17,414,988` FP).
