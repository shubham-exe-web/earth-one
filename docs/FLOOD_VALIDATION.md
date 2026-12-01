# Earth One Flood Module: Global Empirical Validation Ledger & Scientific Analysis

This document compiles the authoritative empirical validation results, multi-continent holdouts, spatial-block bootstrap calibration, and failure-mode decompositions for the Earth One Flood Monitoring Framework across 11 global flood activations spanning 5 continents, evaluated for *Pure and Applied Geophysics* (PAGEOPH).

---

## 1. Master Validation Ledger across 11 Global Activations

The evaluation architecture is strictly partitioned into a 3-event Development Cohort (used for heuristic parameter tuning) and an 8-event Held-Out Validation Pool (evaluated zero-shot with frozen parameters):

```text
┌──────────┬──────┬─────────────────────────┬─────────────────────────┬──────────────┬──────────────┬──────────────┬──────────────┐
│ Event ID │ Year │ Country & Region        │ Biophysical Regime      │ PR-AUC (Full)│ PR-AUC (Res.)│ Resolv. Gain │ Unresolved % │
├──────────┼──────┼─────────────────────────┼─────────────────────────┼──────────────┼──────────────┼──────────────┼──────────────┤
│ Development Cohort (N = 3, 1536x1536 UTM 10m):                                                                             │
│ EMSR439  │ 2020 │ Bangladesh (Bhasan)     │ COASTAL_ESTUARINE_TIDAL │    0.0067    │    0.0170    │   +0.0102    │    15.4%     │
│ EMSR629  │ 2022 │ Pakistan (Indus Basin)  │ INLAND_RIVERINE_MEGA    │    0.8915    │    0.8942    │   +0.0028    │     2.3%     │
│ EMSR548  │ 2021 │ Italy (Catania Plain)   │ INLAND_RIVERINE_PLUVIAL │    0.0434    │    0.0471    │   +0.0036    │    33.0%     │
├──────────┼──────┼─────────────────────────┼─────────────────────────┼──────────────┼──────────────┼──────────────┼──────────────┤
│ Held-Out Validation Pool (N = 8, 1536x1536 UTM 10m):                                                                       │
│ EMSR348  │ 2019 │ Mozambique (Quelimane)  │ COASTAL_ESTUARINE_TIDAL │    0.1623    │    0.1605    │   -0.0018    │    13.1%     │
│ EMSR468  │ 2020 │ Italy (Tanaro Valley)   │ INLAND_RIVERINE_PLUVIAL │    0.2784    │    0.3214    │   +0.0429    │    96.7%     │
│ EMSR517  │ 2021 │ Germany (Moselle Valley)│ INLAND_RIVERINE_PLUVIAL │    0.0129    │    0.0162    │   +0.0033    │    57.5%     │
│ EMSR464  │ 2020 │ Vietnam (Ha Tinh)       │ COASTAL_ESTUARINE_TIDAL │    0.0113    │    0.0117    │   +0.0004    │    12.6%     │
│ EMSR357  │ 2019 │ India (Odisha Delta)    │ COASTAL_ESTUARINE_TIDAL │    0.1329    │    0.1855    │   +0.0526    │    56.6%     │
│ EMSR445  │ 2020 │ Ukraine (Prut Valley)   │ INLAND_RIVERINE_PLUVIAL │    0.6966    │    0.7320    │   +0.0354    │    32.7%     │
│ EMSR567  │ 2022 │ Australia (Mary River)  │ INLAND_RIVERINE_PLUVIAL │    0.0548    │    0.0716    │   +0.0169    │    53.6%     │
│ EMSR286  │ 2018 │ Colombia (Cauca River)  │ INLAND_RIVERINE_PLUVIAL │    0.0160    │    0.1572    │   +0.1412    │    99.1%     │
├──────────┴──────┴─────────────────────────┴─────────────────────────┴──────────────┴──────────────┴──────────────┴──────────────┤
│ Validation Summary (N = 8 Held-Out Events, 18,874,368 Pixels):                                                             │
│ Macro PR-AUC:  Full = 0.17064  ──>  Resolvable = 0.20702 (+21.3% relative gain, +0.03638 absolute gain)                    │
│ Pooled PR-AUC: Full = 0.05026  ──>  Resolvable = 0.05532 (+10.1% relative gain across concatenated pixels)                 │
│ Dual Skill Ratios:                                                                                                         │
│   Full Domain (pi_pool = 2.01%, pi_macro = 2.01%):       Macro Event SR = 25.99x |  Pooled SR = 2.50x                      │
│   Resolvable Domain (pi_pool = 3.04%, pi_macro = 3.44%): Macro Event SR = 13.11x |  Pooled SR = 1.82x                      │
└────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Statistical Calibration of the Observability Index ($O$)

Evaluated over **all `18,874,368` held-out validation pixels across all 8 test events (`4,608` spatial blocks of $64 \times 64\text{ px} = 640 \times 640\text{ m}$; zero exclusions)**:

```text
┌────────────────────────────────────────┬─────────────────────┬────────────────────────┬────────────────────────┬──────────────┐
│ Observability Bin (O)                  │ Pixel Fraction (%)  │ Empirical Precision    │ Empirical PR-AUC       │ Normalized SR│
│                                        │                     │ [95% Bootstrap CI]     │ [95% Bootstrap CI]     │ (PR-AUC / pi)│
├────────────────────────────────────────┼─────────────────────┼────────────────────────┼────────────────────────┼──────────────┤
│ Bin 1: Severe Obscuration [0.0 - 0.20) │        35.5%        │   1.01% [ 0.29,  2.27] │  0.0077 [0.006, 0.010] │    1.01x     │
│ Bin 2: High Ambiguity   [0.20 - 0.40)  │        11.9%        │   5.76% [ 4.00,  8.13] │  0.0521 [0.036, 0.072] │    2.52x     │
│ Bin 3: Moderate Obs.    [0.40 - 0.60)  │        12.0%        │   4.54% [ 3.60,  5.58] │  0.0239 [0.019, 0.029] │    2.16x     │
│ Bin 4: High Obs.        [0.60 - 0.80)  │         9.0%        │   3.73% [ 2.95,  4.50] │  0.0267 [0.021, 0.032] │    1.86x     │
│ Bin 5: Pristine Obs.    [0.80 - 1.00]  │        31.5%        │   6.89% [ 5.81,  8.18] │  0.0606 [0.052, 0.070] │    1.56x     │
└────────────────────────────────────────┴─────────────────────┴────────────────────────┴────────────────────────┴──────────────┘
```

### Key Statistical Inferences
- **Prevalence-Normalized Boundedness**: Across all five observability bins, the Normalized Skill Ratio remains bounded ($1.01\times\text{--}2.52\times$). This confirms that the Observability Index operates as an objective risk-coverage filter partitioning terrain by intrinsic imaging ambiguity rather than artificially inflating classifier skill.
- **False-Positive Reduction**: Filtering unresolvable terrain ($O < 0.50$) reduces unconstrained candidate false alarms by $6.9\%$ across the held-out cohort (`1,480,369 -> 1,378,331` pixels; while multiplicative physics fusion eliminates $91.5\%$ of additive linear-blend false positives `17,414,988 -> 1,480,369`).

---

## 3. Scientific Inferences across Biophysical Regimes

1. **Alluvial & Fluvial Plain Inundation**: In broad alluvial basins (Pakistan Indus EMSR629: $97.7\%$ resolvable, $\bar{O} = 0.9132$, PR-AUC $= 0.8915$, $F_1 = 0.7975$) and temperate fluvial corridors (Ukraine Prut EMSR445: PR-AUC $= 0.7320$ resolvable, $F_1 = 0.6646$), C-band SAR + optical MNDWI achieve strong detection fidelity.
2. **Alpine and Dissected Topography**: In steep mountainous terrain (Italy Tanaro EMSR468: $96.7\%$ unresolvable; Colombia Cauca EMSR286: $99.1\%$ unresolvable), geometric distortion (radar shadow and layover) degrades SAR backscatter, and observability filtering increases PR-AUC by $+0.0429$ and $+0.1412$ respectively.
3. **Chronological Cross-Event Cohort Comparison**: Comparing modern ($2020\text{--}2022$, $N=5$) and historical ($2018\text{--}2019$, $N=3$) held-out flood campaigns confirms positive PR-AUC improvements under observability gating in both cohorts (modern resolvable macro PR-AUC $0.23059$, $+9.4\%$; historical resolvable macro PR-AUC $0.16774$, $+61.8\%$).
