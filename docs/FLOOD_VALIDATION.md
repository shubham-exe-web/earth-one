# Earth One Flood Module: Global Empirical Validation Ledger (`v2.3.1-publication`)

This ledger summarizes exact empirical metrics computed dynamically across all 11 global CEMS activations strictly inside `areaOfInterestA` (`ref_valid_mask == 1`, flood-only `'5-Flood'`) on `1536 x 1536` UTM $10.0\text{ m}$ real-EO stacks (`operative_config.json`, unified `average_precision_score`, paired block bootstrap $B=2,000$ across `640 / 1,280 / 2,560 m`).

---

## 1. Master Validation Ledger across 11 Global Activations (CEMS AOI-Validated)

```text
┌──────────┬─────────┬──────────────────────────┬────────────┬──────────┬──────────┬──────────┬──────────────┐
│ Event ID │ dt (h)  │ Country & Regime         │ Full AP    │ Res. AP  │ dAP Gain │ Res. SR  │ Unresolved % │
├──────────┼─────────┼──────────────────────────┼────────────┼──────────┼──────────┼──────────┼──────────────┤
│ Development Cohort (N = 3, CEMS AOI-validated; Calibration Only):                                          │
│ EMSR439  │  -4.79h │ Bangladesh (Estuary)     │  0.03797   │ 0.04186  │ +0.00389 │   1.54x  │    9.48%     │
│ EMSR629  │  -6.32h │ Pakistan (Indus Mega)    │  0.85277   │ 0.85649  │ +0.00372 │   1.89x  │    2.32%     │
│ EMSR548  │ -17.30h │ Italy Catania (Pluvial)  │  0.01901   │ 0.02090  │ +0.00188 │   6.28x  │   33.57%     │
├──────────┼─────────┼──────────────────────────┼────────────┼──────────┼──────────┼──────────┼──────────────┤
│ Held-Out Validation Pool (N = 8, 9,761,930 CEMS-AOI Valid Pixels of 18,874,368 Tile Pixels):                │
│ EMSR348  │  -5.62h │ Mozambique (Estuary)     │  0.15911   │ 0.16005  │ +0.00095 │   3.11x  │   17.07%     │
│ EMSR468  │ -17.11h │ Italy Tanaro (Alpine)    │  0.15405   │ 0.20235  │ +0.04831 │   3.05x  │   96.55%     │
│ EMSR517  │  -5.40h │ Germany Moselle (Fluv.)  │  0.11169   │ 0.14028  │ +0.02860 │  75.26x  │   63.45%     │
│ EMSR464  │ -40.24h │ Vietnam (Monsoon Coastal)│  0.03256   │ 0.03287  │ +0.00030 │   1.94x  │    7.69%     │
│ EMSR357  │ +54.34h │ India Mahanadi (Delta)   │  0.12134   │ 0.18508  │ +0.06374 │   3.00x  │   62.18%     │
│ EMSR445  │  -4.16h │ Ukraine Prut (Fluvial)   │  0.54279   │ 0.56233  │ +0.01954 │  14.22x  │   37.16%     │
│ EMSR567* │-109.96h │ Australia Mary (>72h*)   │  0.34912   │ 0.38316  │ +0.03404 │   2.19x  │   44.97%     │
│ EMSR286  │ +67.33h │ Colombia Cauca (Canyon)  │  0.13945   │ 0.40484  │ +0.26539 │   1.81x  │   97.62%     │
├──────────┴─────────┴──────────────────────────┴────────────┴──────────┴──────────┴──────────┴──────────────┤
│ Validation Summary (N = 8 Held-Out Events, 9,761,930 AOI Pixels; 48.65% Resolvable = 4,749,168 px):       │
│   Macro AP:  0.20126 -> 0.25887 (+28.6%) | Mean Event Skill Ratio: 27.05x -> 13.07x (all 8/8 > chance)     │
│   Pooled AP: 0.10979 -> 0.12305 (+12.1%) | Pooled Skill Ratio:      2.83x -> 2.18x                         │
│   Primary <=24h Subset (N = 4): Macro AP 0.24191 -> 0.26625 (+10.1%) | Pooled AP 0.18901 -> 0.20404         │
│   Sensitivity <=72h (N = 7, excl. EMSR567): Macro AP 0.18014 -> 0.24111 (+33.9%) | Pooled 0.10004->0.11820 │
└────────────────────────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Reliability Audit (`9,761,930` AOI Pixels, `2,515` Pooled `640 m` AOI Blocks, $B = 2,000$)

```text
┌────────────────────────────────────────┬──────────┬────────────────────────┬────────────────────────┬─────────┐
│ Observability Bin (O)                  │ Pixels % │ Precision [95% CI]     │ PR-AUC [95% CI]        │ Norm SR │
├────────────────────────────────────────┼──────────┼────────────────────────┼────────────────────────┼─────────┤
│ Bin 1: Severe Obscuration [0.0 - 0.20) │  37.1%   │  3.90% [ 1.25,  7.39]  │ 0.0170 [0.014, 0.021]  │  1.16x  │
│ Bin 2: High Ambiguity   [0.20 - 0.40)  │   9.9%   │ 16.26% [12.88, 19.75]  │ 0.1419 [0.109, 0.178]  │  2.98x  │
│ Bin 3: Moderate Obs.    [0.40 - 0.60)  │   9.9%   │ 18.18% [13.80, 22.30]  │ 0.1065 [0.078, 0.134]  │  4.11x  │
│ Bin 4: High Obs.        [0.60 - 0.80)  │   7.5%   │ 11.93% [ 8.76, 15.39]  │ 0.0749 [0.055, 0.098]  │  2.23x  │
│ Bin 5: Pristine Obs.    [0.80 - 1.00]  │  35.6%   │ 16.60% [14.21, 19.34]  │ 0.1301 [0.111, 0.153]  │  1.97x  │
└────────────────────────────────────────┴──────────┴────────────────────────┴────────────────────────┴─────────┘
```

- **Pre- vs. Post-Morphology & Baselines:** Pre-morphology (`S >= 0.20`) yields `TP=121,063`, `FP=619,590` (`16.35%` prec., `45.08%` rec., $F_1 = 0.2399$, `-92.3%` FPs vs. Mode A `8,007,543` FP; `-78.0%` vs. unconstrained Otsu `2,812,851` FP; `-68.9%` vs. Otsu Top-$k$ `1,990,246` FP; `-57.8%` vs. Otsu+$O\ge 0.50$ `1,468,400` FP). Post-$2 \times 2$-opening (`tri_state == 1`) yields `TP=111,079`, `FP=491,291` (`18.44%` prec., `41.36%` rec., $F_1 = 0.2551$, `-93.9%` vs. Mode A).
- **Temporal Generalization (Table 5):** Modern (`2020–2022`, $N=5$) Macro AP $0.23804 \rightarrow 0.26420$ ($+11.0\%$), Pooled AP $0.08694 \rightarrow 0.09231$; Historical (`2018–2019`, $N=3$) Macro AP $0.13996 \rightarrow 0.24999$ ($+78.6\%$), Pooled AP $0.13726 \rightarrow 0.16582$.
