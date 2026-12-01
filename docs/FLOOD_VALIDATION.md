# Earth One Flood Module: Global Empirical Validation Ledger (Version 14)

This ledger summarizes exact Version 14 empirical metrics computed dynamically across all 11 global CEMS activations on `1536 x 1536` UTM $10.0\text{ m}$ real-EO stacks (`operative_config.json`, unified exact `average_precision_score`, paired `64x64` block bootstrap $B=2,000$).

---

## 1. Master Validation Ledger across 11 Global Activations

```text
┌──────────┬─────────┬──────────────────────────┬────────────┬──────────┬──────────┬──────────┬──────────────┐
│ Event ID │ dt (h)  │ Country & Regime         │ Full AP    │ Res. AP  │ dAP Gain │ Res. SR  │ Unresolved % │
├──────────┼─────────┼──────────────────────────┼────────────┼──────────┼──────────┼──────────┼──────────────┤
│ Development Cohort (N = 3, 1536x1536 UTM 10m; Calibration Only):                                           │
│ EMSR439  │  -4.79h │ Bangladesh (Estuary)     │  0.00675   │ 0.02100  │ +0.01425 │  16.67x  │   15.43%     │
│ EMSR629  │  -6.32h │ Pakistan (Indus Mega)    │  0.84205   │ 0.84624  │ +0.00419 │   1.87x  │    2.32%     │
│ EMSR548  │ -17.30h │ Italy Catania (Pluvial)  │  0.01840   │ 0.02023  │ +0.00183 │   6.31x  │   33.03%     │
├──────────┼─────────┼──────────────────────────┼────────────┼──────────┼──────────┼──────────┼──────────────┤
│ Held-Out Validation Pool (N = 8, 1536x1536 UTM 10m; 18,874,368 Pixels):                                    │
│ EMSR348  │  -5.62h │ Mozambique (Estuary)     │  0.15911   │ 0.16005  │ +0.00095 │   3.11x  │   17.07%     │
│ EMSR468  │ -17.11h │ Italy Tanaro (Alpine)    │  0.12505   │ 0.15365  │ +0.02861 │   2.84x  │   96.70%     │
│ EMSR517  │  -5.40h │ Germany Moselle (Fluv.)  │  0.03375   │ 0.04079  │ +0.00704 │  71.62x  │   57.51%     │
│ EMSR464  │ -40.24h │ Vietnam (Monsoon Coastal)│  0.00822   │ 0.00838  │ +0.00016 │   1.85x  │   12.62%     │
│ EMSR357  │ +54.34h │ India Mahanadi (Delta)   │  0.12134   │ 0.18508  │ +0.06374 │   3.00x  │   62.18%     │
│ EMSR445  │  -4.16h │ Ukraine Prut (Fluvial)   │  0.51972   │ 0.54075  │ +0.02103 │  40.25x  │   32.67%     │
│ EMSR567* │-109.96h │ Australia Mary (>72h*)   │  0.16956   │ 0.18729  │ +0.01773 │   2.67x  │   53.65%     │
│ EMSR286  │ +67.33h │ Colombia Cauca (Canyon)  │  0.01354   │ 0.15863  │ +0.14508 │   5.84x  │   99.06%     │
├──────────┴─────────┴──────────────────────────┴────────────┴──────────┴──────────┴──────────┴──────────────┤
│ Validation Summary (N = 8 Held-Out Events, 18,874,368 Pixels; 46.07% Resolvable = 8,695,125 px):           │
│   Macro AP:  0.14379 -> 0.17933 (+24.7%) | Mean Event Skill Ratio: 28.80x -> 16.40x (all 8/8 > chance)     │
│   Pooled AP: 0.05083 -> 0.05623 (+10.6%) | Pooled Skill Ratio:      2.53x -> 1.82x                         │
│   Primary <=24h Subset (N = 4): Macro AP 0.20941 -> 0.22381 (+6.9%) | Pooled AP 0.16146 -> 0.17819         │
│   Sensitivity <=72h (N = 7, excl. EMSR567): Macro AP 0.14010 -> 0.17819 (+27.2%) | Pooled 0.04537->0.05232 │
└────────────────────────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Reliability Audit (`18,874,368` Held-Out Pixels, $B = 2,000$)

```text
┌────────────────────────────────────────┬──────────┬────────────────────────┬────────────────────────┬─────────┐
│ Observability Bin (O)                  │ Pixels % │ Precision [95% CI]     │ PR-AUC [95% CI]        │ Norm SR │
├────────────────────────────────────────┼──────────┼────────────────────────┼────────────────────────┼─────────┤
│ Bin 1: Severe Obscuration [0.0 - 0.20) │  37.1%   │  1.15% [ 0.39,  2.61]  │ 0.0090 [0.007, 0.011]  │  1.17x  │
│ Bin 2: High Ambiguity   [0.20 - 0.40)  │  11.6%   │  8.02% [ 6.16,  9.99]  │ 0.0706 [0.052, 0.091]  │  3.35x  │
│ Bin 3: Moderate Obs.    [0.40 - 0.60)  │  11.8%   │ 10.36% [ 7.62, 13.02]  │ 0.0554 [0.039, 0.073]  │  4.90x  │
│ Bin 4: High Obs.        [0.60 - 0.80)  │   8.9%   │  5.78% [ 4.11,  7.60]  │ 0.0330 [0.024, 0.044]  │  2.26x  │
│ Bin 5: Pristine Obs.    [0.80 - 1.00]  │  30.7%   │  7.80% [ 6.56,  9.21]  │ 0.0600 [0.051, 0.070]  │  1.51x  │
└────────────────────────────────────────┴──────────┴────────────────────────┴────────────────────────┴─────────┘
```

- **False-Alarm Reduction vs. Baselines:** `Mode B + O >= 0.50` produces `1,445,569` FPs (`-91.6%` vs. additive Mode A `17,118,330` FP; `-78.4%` vs. unconstrained Otsu `6,682,209` FP; `-70.1%` vs. Otsu Top-$k$ `4,831,741` FP; `-56.8%` vs. Otsu+$O\ge 0.50$ `3,348,005` FP), while Otsu maintains higher overall pooled AP (`0.06520–0.08589` vs. `0.05623`) and recall (`71.47%–87.98%` vs. `45.08%`).
- **Temporal Generalization (Table 5):** Modern (`2020–2022`, $N=5$) Macro AP $0.17126 \rightarrow 0.18617$ ($+8.7\%$), Pooled AP $0.02729 \rightarrow 0.02785$; Historical (`2018–2019`, $N=3$) Macro AP $0.09800 \rightarrow 0.16792$ ($+71.4\%$), Pooled AP $0.13145 \rightarrow 0.16437$.
