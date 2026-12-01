# Earth One Flood Module: Global Empirical Validation Ledger (`v2.3.1-publication`)

This ledger summarizes exact empirical metrics computed dynamically across all 11 global CEMS activations strictly inside `M_AOI ∩ M_ImageFootprint ∩ (~M_NotAnalysed)` (`ref_valid_mask == 1`, flood-only `'5-Flood'`) on `1536 x 1536` UTM $10.0\text{ m}$ real-EO stacks (`operative_config.json`, unified `average_precision_score`, paired block bootstrap $B=2,000$ across `640 / 1,280 / 2,560 m`).

---

## 1. Master Validation Ledger across 11 Global Activations (Combined CEMS-Validated)

```text
┌──────────┬─────────┬──────────────────────────┬────────────┬──────────┬──────────┬──────────┬──────────────┐
│ Event ID │ dt (h)  │ Country & Regime         │ Full AP    │ Res. AP  │ dAP Gain │ Res. SR  │ Unresolved % │
├──────────┼─────────┼──────────────────────────┼────────────┼──────────┼──────────┼──────────┼──────────────┤
│ Development Cohort (N = 3, Combined CEMS-validated; Calibration Only):                                     │
│ EMSR439  │  -4.79h │ Bangladesh (Estuary)     │  0.03797   │ 0.04186  │ +0.00389 │   1.54x  │    9.48%     │
│ EMSR629  │  -6.32h │ Pakistan (Indus Mega)    │  0.85381   │ 0.85751  │ +0.00370 │   1.88x  │    2.31%     │
│ EMSR548  │ -17.30h │ Italy Catania (Pluvial)  │  0.01901   │ 0.02090  │ +0.00188 │   6.28x  │   33.57%     │
├──────────┼─────────┼──────────────────────────┼────────────┼──────────┼──────────┼──────────┼──────────────┤
│ Held-Out Validation Pool (N = 8, 9,727,871 CEMS-Validated Pixels of 18,874,368 Tile Pixels):                │
│ EMSR348  │  -5.62h │ Mozambique (Estuary)     │  0.15990   │ 0.16086  │ +0.00097 │   3.10x  │   17.03%     │
│ EMSR468  │ -17.11h │ Italy Tanaro (Alpine)    │  0.15435   │ 0.20273  │ +0.04838 │   3.05x  │   96.55%     │
│ EMSR517  │  -5.40h │ Germany Moselle (Fluv.)  │  0.11169   │ 0.14028  │ +0.02860 │  75.26x  │   63.45%     │
│ EMSR464  │ -40.24h │ Vietnam (Monsoon Coastal)│  0.03256   │ 0.03287  │ +0.00030 │   1.94x  │    7.69%     │
│ EMSR357  │ +54.34h │ India Mahanadi (Delta)   │  0.12134   │ 0.18508  │ +0.06374 │   3.00x  │   62.18%     │
│ EMSR445  │  -4.16h │ Ukraine Prut (Fluvial)   │  0.54279   │ 0.56233  │ +0.01954 │  14.22x  │   37.16%     │
│ EMSR567* │-109.96h │ Australia Mary (>72h*)   │  0.34912   │ 0.38316  │ +0.03404 │   2.19x  │   44.97%     │
│ EMSR286  │ +67.33h │ Colombia Cauca (Canyon)  │  0.15208   │ 0.40700  │ +0.25492 │   1.79x  │   97.41%     │
├──────────┴─────────┴──────────────────────────┴────────────┴──────────┴──────────┴──────────┴──────────────┤
│ Validation Summary (N = 8 Held-Out Events, 9,727,871 Valid Px; 48.69% Resolvable = 4,736,281 px):          │
│   Macro AP:  0.20298 -> 0.25929 (+27.7%) | Mean Event Skill Ratio: 27.04x -> 13.07x (all 8/8 > chance)     │
│   Pooled AP: 0.10999 -> 0.12326 (+12.1%) | Pooled Skill Ratio:      2.83x -> 2.17x                         │
│   Primary <=24h Subset (N = 4): Macro AP 0.24218 -> 0.26655 (+10.1%) | Pooled AP 0.18963 -> 0.20474         │
│   Sensitivity <=72h (N = 7, excl. EMSR567): Macro AP 0.18210 -> 0.24159 (+32.7%) | Pooled 0.10024->0.11839 │
└────────────────────────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Reliability Audit (`9,727,871` Valid Pixels, `2,515` Pooled `640 m` AOI Blocks, $B = 2,000$)

```text
┌────────────────────────────────────────┬──────────┬────────────────────────┬────────────────────────┬─────────┐
│ Observability Bin (O)                  │ Pixels % │ Precision [95% CI]     │ PR-AUC [95% CI]        │ Norm SR │
├────────────────────────────────────────┼──────────┼────────────────────────┼────────────────────────┼─────────┤
│ Bin 1: Severe Obscuration [0.0 - 0.20) │  37.0%   │  3.90% [ 1.25,  7.39]  │ 0.0171 [0.014, 0.021]  │  1.16x  │
│ Bin 2: High Ambiguity   [0.20 - 0.40)  │  10.0%   │ 16.28% [12.89, 19.77]  │ 0.1420 [0.109, 0.178]  │  2.98x  │
│ Bin 3: Moderate Obs.    [0.40 - 0.60)  │  10.0%   │ 18.20% [13.81, 22.33]  │ 0.1066 [0.078, 0.134]  │  4.11x  │
│ Bin 4: High Obs.        [0.60 - 0.80)  │   7.5%   │ 11.94% [ 8.76, 15.40]  │ 0.0750 [0.055, 0.098]  │  2.23x  │
│ Bin 5: Pristine Obs.    [0.80 - 1.00]  │  35.6%   │ 16.64% [14.24, 19.39]  │ 0.1304 [0.111, 0.153]  │  1.96x  │
└────────────────────────────────────────┴──────────┴────────────────────────┴────────────────────────┴─────────┘
```

- **Pre- vs. Post-Morphology & Baselines:** Pre-morphology (`S >= 0.20`) yields `TP=121,057`, `FP=618,138` (`16.38%` prec., `45.08%` rec., $F_1 = 0.2403$, `-92.3%` FPs vs. Mode A `7,976,907` FP; `-77.9%` vs. unconstrained Otsu `2,803,199` FP; `-68.9%` vs. Otsu Top-$k$ `1,988,284` FP; `-57.9%` vs. Otsu+$O\ge 0.50$ `1,466,639` FP). Post-$2 \times 2$-opening (`tri_state == 1`) yields `TP=111,075`, `FP=490,399` (`18.47%` prec., `41.36%` rec., $F_1 = 0.2553$, `-93.9%` vs. Mode A).
- **Temporal Generalization (Table 5):** Modern (`2020–2022`, $N=5$) Macro AP $0.23810 \rightarrow 0.26427$ ($+11.0\%$), Pooled AP $0.08695 \rightarrow 0.09231$; Historical (`2018–2019`, $N=3$) Macro AP $0.14444 \rightarrow 0.25098$ ($+73.8\%$), Pooled AP $0.13774 \rightarrow 0.16636$.
