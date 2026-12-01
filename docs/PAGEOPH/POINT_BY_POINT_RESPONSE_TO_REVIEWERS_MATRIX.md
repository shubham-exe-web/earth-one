# Point-by-Point Response-to-Reviewers & Scientific Revision Matrix (Version 15)

**Journal:** *Pure and Applied Geophysics* (PAGEOPH), Springer Nature  
**Manuscript No.:** PAGEOPH-D-24-00842  
**Title:** *Observability-Aware Satellite Flood Inundation Mapping: Quantifying Multi-Modal Evidence Fusion, Physical Ambiguity, and Abstention Across Multi-Continent Regimes*  
**Author:** Shubham Sharma (Sole Author)  
**Corresponding Author:** Shubham Sharma (`ss677997@gmail.com`)  
**Software Release & Git Archive:** `v1.0.0-frozen-publication` (historical baseline metadata), `v2.3.1-publication` (authoritative real-EO benchmark release) | [https://github.com/shubham-exe-web/earth-one](https://github.com/shubham-exe-web/earth-one)  
**Operative 10 m Configuration:** `configs/flood/v2.3_operative_utm10m/operative_config.json` (`SHA-256: 6e374d9e76d10d1d2b9f396f7eb907279f0bb7935c7ab746db15c3ff331d53d8`)  
**Zenodo Open Reproducibility Package:** `10.5281/zenodo.22079754` (Software) & `10.5281/zenodo.22079753` (Data), Deposition `22065695` (reserved for post-acceptance publication)  

---

## Executive Summary of Version 15 & Earlier Scientific Corrections (Reconciled Dynamic Outputs)

1. **Regime-Specific Parameters Centralized & Documented (`operative_config.json`, `regime_router.py`, Table S6):**  
   Moved all five `regime_router` v0.2 presets (`INLAND_RIVERINE_PLUVIAL`, `COASTAL_ESTUARINE_TIDAL`, `INLAND_RIVERINE_MEGA`, `WETLAND_SEASONAL`, `MIXED_UNCERTAIN`) from hardcoded branches in `src/earth_one/regime_router.py` into `configs/flood/v2.3_operative_utm10m/operative_config.json`, documented `gated_physics` vs. `linear_blend` weight semantics in Section 2.3/2.4, and added **Supplementary Table S6**.
2. **Piecewise Rainfall Equation & Daily-Aligned Climatology Clarification (Section 2.2/2.3, Tables S1/S2/S5):**  
   Specified piecewise $S_{\text{rain}} = 0.05$ for $P_{72\text{h}} < 15\text{ mm}$ and $M_{\text{rain}} = 0.70 + 0.30 S_{\text{rain}}$, and clarified that event $P_{72\text{h}}$ uses strictly antecedent hourly ERA5 sums while the `1991–2020` climatology uses rolling 3-day sums of daily `precipitation_sum`.
3. **Exact Transformed UTM Tile Polygon Intersection (`extract_real_eo_validation_stacks.py`, Section 2.1):**  
   Updated `select_best_rtc_pair()` and `select_best_s2_group()` to intersect the exact metric UTM square transformed to WGS 84 (`transform_geom`), re-running all 11 stacks and evaluations (`EMSR357` orb=85 `+54.34 h` ascending at `48.23%` valid SAR coverage).
4. **Reference-Sensor Count & Temporal-Window Text (Section 4.3) + Figure 4 Caption & Release Tag (`v2.3.1-publication`):**  
   Corrected reference count (`6` held-out + `3` dev high-res optical/aerial, `2` mixed `EMSR464`/`EMSR567`), clarified `7/11` overall vs. `4/8` held-out $\le 24\text{ h}$ events, documented non-monotonic Bins 2–5 (`0.0331–0.0703`) in Figure 4, unified version identity on `v2.3.1-publication`, explicitly separated `576`-block per-event vs. `4,608`-block pooled bootstrap targets, and streamlined Table 1.
5. **Sentinel-1 Timing Anchoring, Sensitivity Windows & Fair Otsu Controls:**  
   `<=24h` ($N=4$): Macro AP $0.21318 \to 0.23191$, Pooled AP $0.16154 \to 0.17848$; `<=72h` ($N=7$ excl. `EMSR567`): Macro AP $0.14226 \to 0.18282$, Pooled AP $0.04537 \to 0.05233$. Table 4B `Otsu Score Top-k Retention` (Macro `0.09511`, Pooled `0.08429`, FP `4,831,741`) and `Otsu + Observability Mask (O>=0.50)` (Macro `0.11365`, Pooled `0.08589`, FP `3,348,005`).

---

## Reconciled Core Results Mapping Across Sections A–G

- **Table 2a (`18,874,368` px, $N=8$):**  
  - Full Macro AP $= 0.14567$ ($\overline{SR}_{\text{event}} = 29.30\times$), Pooled AP $= 0.05082$ ($SR_{\text{pool}} = 2.53\times$, $\pi_{\text{pool}} = 2.01\%$).  
  - Resolvable ($O \ge 0.50$, `46.07%`, `8,695,125` px): Macro AP $= 0.18338$ (`+24.7%`, $\overline{SR}_{\text{event}} = 16.47\times$, $8/8 >$ chance), Pooled AP $= 0.05624$ (`+10.6%`, $SR_{\text{pool}} = 1.82\times$).  
  - Events: EMSR348 ($\Delta t=-5.62$ h): AP $0.15911 \to 0.16005$ ($\Delta=+0.00095$ [$-0.0056, +0.0058$]) | EMSR468 ($\Delta t=-17.11$ h): AP $0.14013 \to 0.18606$ ($\Delta=+0.04593$ [$+0.0234, +0.0732$]) | EMSR517 ($\Delta t=-5.40$ h): AP $0.03375 \to 0.04079$ ($\Delta=+0.00704$ [$+0.0000, +0.0209$]) | EMSR464 ($\Delta t=-40.24$ h): AP $0.00822 \to 0.00838$ ($\Delta=+0.00016$ [$+0.0000, +0.0003$]) | EMSR357 ($\Delta t=+54.34$ h): AP $0.12134 \to 0.18508$ ($\Delta=+0.06374$ [$+0.0506, +0.0791$]) | EMSR445 ($\Delta t=-4.16$ h): AP $0.51972 \to 0.54075$ ($\Delta=+0.02103$ [$+0.0133, +0.0303$]) | EMSR567 ($\Delta t=-109.96$ h): AP $0.16956 \to 0.18729$ ($\Delta=+0.01773$ [$+0.0075, +0.0295$]) | EMSR286 ($\Delta t=+67.33$ h): AP $0.01354 \to 0.15863$ ($\Delta=+0.14508$ [$+0.0397, +0.2545$]).
- **Table 2b Tri-State Totals:** $TP = 121,064$, $FP = 1,444,198$, $FN_{\text{res}} = 147,537$, $TN_{\text{res}} = 6,982,326$ (`Prec = 7.73%`, `Rec = 45.07%`, `F1 = 0.1320`, `IoU = 0.0707`); $FN_{\text{unres}} = 110,562$ (`29.16%` of `379,163` ref px), $TN_{\text{unres}} = 10,068,681$.
- **Table 3 Reliability Audit (`18,874,368` px, $B=2,000$):**  
  - Bin 1: Prec `0.90%`, AP `0.0090`, NSR `1.16x`; Bin 5: Prec `7.81%`, AP `0.0600`, NSR `1.51x`.  
  - Isotonic BSS: `BS_raw = 0.0418`, `BSS_cal = -2.0522`. Within-event block correlation median $r = +0.210$ ($95\%$ CI `[-0.301, +0.902]`, `1765/2000` valid).
- **LOCO Ablation (`Table 4C`, `46.07%` coverage):** O_full: 0.18338 (FP 1,444,198) | O_no_scale: 0.18682 (FP 1,454,360) | O_no_water: 0.18420 (FP 1,448,594) | O_no_geom: 0.18317 (FP 1,444,074) | O_no_slope: 0.18406 (FP 1,433,911) | O_no_validity: 0.18140 (FP 1,397,211) | O_random: 0.15172 (FP 1,215,335).
- **Dev Sweep (`Table S1 / Sec 2.5`, $N=3$):** Frozen `(0.20, 0.50)` Macro $F_1 = 0.2712$, Pooled $F_1 = 0.7475$, FP `421,270` (`-4.42%` vs unconstrained), BSS `<0.50 = +0.0671` vs `>=0.50 = +0.4909`.
