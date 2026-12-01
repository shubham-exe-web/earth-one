# Point-by-Point Response-to-Reviewers & Scientific Revision Matrix (Version 16)

**Journal:** *Pure and Applied Geophysics* (PAGEOPH), Springer Nature  
**Manuscript No.:** PAGEOPH-D-24-00842  
**Title:** *Observability-Aware Satellite Flood Inundation Mapping: Quantifying Multi-Modal Evidence Fusion, Physical Ambiguity, and Abstention Across Multi-Continent Regimes*  
**Author:** Shubham Sharma (Sole Author)  
**Corresponding Author:** Shubham Sharma (`ss677997@gmail.com`)  
**Software Release & Git Archive:** `v1.0.0-frozen-publication` (historical baseline metadata), `v2.3.1-publication` (authoritative real-EO benchmark release) | [https://github.com/shubham-exe-web/earth-one](https://github.com/shubham-exe-web/earth-one)  
**Operative 10 m Configuration:** `configs/flood/v2.3_operative_utm10m/operative_config.json` (`SHA-256: 6e374d9e76d10d1d2b9f396f7eb907279f0bb7935c7ab746db15c3ff331d53d8`)  
**Zenodo Open Reproducibility Package:** `10.5281/zenodo.22079754` (Software) & `10.5281/zenodo.22079753` (Data), Deposition `22065695` (reserved for post-acceptance publication)  

---

## Executive Summary of Version 16 Scientific Revisions (Reconciled Dynamic Outputs)

1. **Issue A — CEMS Reference-Validity Mask (`areaOfInterestA`) & Flood-Only Polygons (`extract_real_eo_validation_stacks.py`, All Evaluators):**  
   Rasterized `{ACT}_area_of_interest_a.shp` into `ref_valid_mask` (`1` inside CEMS AOI, `0` outside as `NoData`) and excluded non-flood `'6-Mass Movement'` polygons in `EMSR286` (`6` records; `14,239 -> 13,447` px), evaluating strictly over **`9,761,930` CEMS-AOI-validated held-out pixels** (`9,112,438` unanalyzed outside-AOI pixels excluded).
2. **Issue B — Pre- vs. Post-Morphology Table 2b Reconciliation (`evaluate_held_out_validation.py`, `evaluate_raster_masks.py`):**  
   Pre-morphology ($S \ge 0.20$): `TP=121,063`, `FP=619,590`, Prec `16.35%`, Rec `45.08%`, $F_1=0.2399$, Bias `2.76x`; Post-morphology ($2 \times 2$ opening `tri_state == 1`): `TP=111,079`, `FP=491,291`, Prec `18.44%`, Rec `41.36%`, $F_1=0.2551$, Bias `2.24x`.
3. **Issue C — `S_scale` Corridor-Inradius Framing (Sections 1, 2.5, Table S1, Discussion, Conclusions):**  
   Reframed $S_{\text{scale}}$ accurately as a potential-valley corridor inradius proxy (`d_valley` inside $V = (\theta \le 5^\circ) \lor (f_{\text{perm}} > 0)$ relative to $20\text{ m}$) rather than hydraulic channel width.
4. **Issue D — Multi-Scale Spatial Block Sensitivity (`640 / 1,280 / 2,560 m`) & Spatial vs. Cross-Event Uncertainty:**  
   Pooled $\Delta\text{AP}_{\text{pool}}$ 95% CIs remain strictly positive at **`640 m`**: `[+0.00874, +0.01808]`, **`1,280 m`**: `[+0.00681, +0.02092]`, and **`2,560 m`**: `[+0.00351, +0.02540]`; Bin 5 PR-AUC CI widens from `[0.1111, 0.1527]` (`640 m`) to `[0.0877, 0.1823]` (`2,560 m`).
5. **Issue E & Minor Corrections:** Disclosed tile-centroid scalar ERA5 prior (`Section 2.2`), corrected S1–S2 lag text (`31.08–187.63 h`), clarified config presets vs. hardcoded `regime_router.py` branch rules, and fixed Page 6/Table 1 raw pipe rendering (`\lvert \Delta t \rvert`).

---

## Reconciled Core Version 16 Results Mapping (`9,761,930` AOI Pixels)

- **Table 2a (`9,761,930` px, $N=8$):**  
  - Full Macro AP $= 0.20126$ ($\overline{SR}_{\text{event}} = 27.05\times$), Pooled AP $= 0.10979$ ($SR_{\text{pool}} = 2.83\times$, $\pi_{\text{pool}} = 3.88\%$).  
  - Resolvable ($O \ge 0.50$, `48.65%`, `4,749,168` px): Macro AP $= 0.25887$ (`+28.6%`, $\overline{SR}_{\text{event}} = 13.07\times$, $8/8 >$ chance), Pooled AP $= 0.12305$ (`+12.1%`, $SR_{\text{pool}} = 2.18\times$).  
  - Events: EMSR348 ($\Delta t=-5.62$ h, AOI `2,359,296`): AP $0.15911 \to 0.16005$ ($\Delta=+0.00095$ [$-0.0056, +0.0058$]) | EMSR468 ($\Delta t=-17.11$ h, AOI `1,847,018`): AP $0.15405 \to 0.20235$ ($\Delta=+0.04831$ [$+0.0243, +0.0795$]) | EMSR517 ($\Delta t=-5.40$ h, AOI `837,973`): AP $0.11169 \to 0.14028$ ($\Delta=+0.02860$ [$+0.0000, +0.0519$]) | EMSR464 ($\Delta t=-40.24$ h, AOI `595,702`): AP $0.03256 \to 0.03287$ ($\Delta=+0.00030$ [$-0.0002, +0.0010$]) | EMSR357 ($\Delta t=+54.34$ h, AOI `2,359,296`): AP $0.12134 \to 0.18508$ ($\Delta=+0.06374$ [$+0.0506, +0.0791$]) | EMSR445 ($\Delta t=-4.16$ h, AOI `858,795`): AP $0.54279 \to 0.56233$ ($\Delta=+0.01954$ [$+0.0121, +0.0296$]) | EMSR567 ($\Delta t=-109.96$ h, AOI `796,419`): AP $0.34912 \to 0.38316$ ($\Delta=+0.03404$ [$+0.0210, +0.0459$]) | EMSR286 ($\Delta t=+67.33$ h, AOI `107,431`): AP $0.13945 \to 0.40484$ ($\Delta=+0.26539$ [$+0.1144, +0.4654$]).
- **Temporal Sensitivity (`Section 3.1b`):** `<=24h` ($N=4$): Macro `0.24191 -> 0.26625`, Pooled `0.18901 -> 0.20404`; `<=72h` ($N=7$): Macro `0.18014 -> 0.24111`, Pooled `0.10004 -> 0.11820`.
- **Unresolved Abstention (`Table 2b Panel C`):** $FN_{\text{unres}} = 109,802$ (`29.02%` of `378,371` ref px), $TN_{\text{unres}} = 4,902,960$.
- **Table 3 Reliability Audit (`9,761,930` px, $B=2,000$):**  
  - Bin 1: Prec `3.90%`, AP `0.0170`, NSR `1.16x`; Bin 5: Prec `16.60%`, AP `0.1301`, NSR `1.97x`.  
  - Isotonic BSS: `BS_raw = 0.0461`, `BSS_cal = -0.5541`. Within-event block correlation median $r = +0.195$ ($95\%$ CI `[-0.332, +0.853]`, `1779/2000` valid).
- **LOCO Ablation (`Table 4C`, `48.65%` coverage):** O_full: 0.25887 (FP 619,590) | O_no_scale: 0.25864 (FP 624,951) | O_no_water: 0.25969 (FP 624,156) | O_no_geom: 0.25871 (FP 619,515) | O_no_slope: 0.25520 (FP 615,319) | O_no_validity: 0.25690 (FP 572,602) | O_random: 0.20321 (FP 495,425).
- **Dev Sweep (`Section 2.5`, $N=3$):** Frozen `(0.20, 0.50)` Macro $F_1 = 0.2718$, Pooled $F_1 = 0.7481$, FP `419,627` (`-4.28%` vs unconstrained), BSS `<0.50 = +0.1132` vs `>=0.50 = +0.4289`.
