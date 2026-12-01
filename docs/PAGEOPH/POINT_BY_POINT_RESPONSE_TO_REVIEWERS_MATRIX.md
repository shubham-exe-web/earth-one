# Point-by-Point Response-to-Reviewers & Scientific Revision Matrix (Version 14)

**Journal:** *Pure and Applied Geophysics* (PAGEOPH), Springer Nature  
**Manuscript No.:** PAGEOPH-D-24-00842  
**Title:** *Observability-Aware Satellite Flood Inundation Mapping: Quantifying Multi-Modal Evidence Fusion, Physical Ambiguity, and Abstention Across Multi-Continent Regimes*  
**Author:** Shubham Sharma (Sole Author)  
**Corresponding Author:** Shubham Sharma (`ss677997@gmail.com`)  
**Software Release & Git Archive:** `v1.0.0-frozen-publication` (historical baseline metadata), `v2.3.0-publication` (Version 14 authoritative real-EO benchmark) | [https://github.com/shubham-exe-web/earth-one](https://github.com/shubham-exe-web/earth-one)  
**Operative 10 m Configuration:** `configs/flood/v2.3_operative_utm10m/operative_config.json` (`SHA-256: 0135143bfc61a16a7729795a57e83aa051e3b7cae7b15256805214a841bcdebd`)  
**Zenodo Open Reproducibility Package:** `10.5281/zenodo.22079754` (Software) & `10.5281/zenodo.22079753` (Data), Deposition `22065695` (reserved for post-acceptance publication)  

---

## Executive Summary of Version 14 Scientific Corrections (Reconciled Dynamic Outputs)

1. **Sentinel-1 Timing Anchoring, Orbit/Pass Matching & True Polygon Overlap (`scripts/extract_real_eo_validation_stacks.py`, Table 1):**  
   Post-event S1 RTC acquisitions are anchored strictly to CEMS `reference_datetime` with identical `sat:relative_orbit`, identical `sat:orbit_state`, $5.5\text{–}24.5\text{ d}$ repeat pass, and Shapely footprint intersection (`EMSR357` orb=85 `+54.34 h` ascending at `48.23%` valid SAR coverage instead of `2.6%` sliver). Out-of-window `EMSR567` (`-109.96 h`) is quarantined and tested across pre-specified sensitivity windows (`<=24h` $N=4$: Macro AP $0.20941 \to 0.22381$, Pooled AP $0.16146 \to 0.17819$; `<=72h` $N=7$: Macro AP $0.14010 \to 0.17819$, Pooled AP $0.04537 \to 0.05232$).
2. **Causal Sentinel-2 ($0 \le t_{\text{S1}} - t_{\text{S2}} \le 8\text{ d}$) & Strictly Antecedent Hourly Open-Meteo ERA5 (Table S5):**  
   Sentinel-2 L2A (`SCL {4,5,6}`) is strictly causal (`19.33–187.63 h`), falling back deterministically to SAR on 0% clear scenes (`EMSR629`, `EMSR548`, `EMSR357`). ERA5 hourly precipitation $P_{72\text{h}}(t) = \sum_{h=t-72}^{t-1} P_h$ is strictly antecedent (`EMSR464` Vietnam $= 564.2\text{ mm}$, $Z_{\text{rain}} = +5.558$), sourced from Open-Meteo Historical Weather API.
3. **Single Operative Config & Manifest Reconciliation:**  
   Preserved `configs/flood/frozen_v1.0/*` archive; bound all $10\text{ m}$ scripts to `configs/flood/v2.3_operative_utm10m/operative_config.json` and emitted `results/flood_v1.0/validation_manifest_1536_utm10m.json`.
4. **Clear Dual Skill-Ratio Definitions:**  
   Pooled Skill Ratio $SR_{\text{pool}} = \text{AP}_{\text{pool}} / \pi_{\text{pool}}$ ($2.53\times$ full $\to$ $1.82\times$ res.) vs. Mean Event-Level Skill Ratio $\overline{SR}_{\text{event}} = \frac{1}{N}\sum \text{AP}_i / \pi_i$ ($28.80\times$ full $\to$ $16.40\times$ res.).
5. **Unified `average_precision_score` & Paired Block-Bootstrap Convergence ($B = 2,000$):**  
   Single exact stepwise AP estimator across all tables and bootstrap draws (`diff <= 1.11e-16`), verified for convergence across $B \in \{500, 1000, 2000\}$ over $64 \times 64$ ($640\text{ m}$) blocks (`90.73%` SAR sill).
6. **Fair Matched-Coverage Otsu Controls (`Table 4B`):**  
   Added `Otsu Score Top-k Retention` (Macro AP `0.09511`, Pooled AP `0.08429`, Prec `5.03%`, Rec `87.98%`, FP `4,831,741`) and `Otsu + Observability Mask (O>=0.50)` (Macro AP `0.11365`, Pooled AP `0.08589`, Prec `5.94%`, Rec `78.70%`, FP `3,348,005`).
7. **Balanced Claims & Discussion:**  
   Framed observability gating honestly around selective mapping ($+24.7\%$ Macro AP `$0.14379 \to 0.17933$`; `Mode B + Obs` cuts FPs by `91.6%` vs. Mode A `17,118,330` and `78.4%` vs. Otsu `6,682,209`), while acknowledging Otsu's higher pooled AP/recall, terrain shadow dominance (`T_terrain`, `G_geom`), zero cross-event linear $\bar{O}$ correlation ($p \ge 0.531$), Vietnam cropland FP concentration (`987,985` px), and $N=8$ sample bounds.

---

## Reconciled Core Results Mapping Across Sections A–G

- **Table 2a (`18,874,368` px, $N=8$):**  
  - Full Macro AP $= 0.14379$ ($\overline{SR}_{\text{event}} = 28.80\times$), Pooled AP $= 0.05083$ ($SR_{\text{pool}} = 2.53\times$, $\pi_{\text{pool}} = 2.01\%$).  
  - Resolvable ($O \ge 0.50$, `46.07%`, `8,695,125` px): Macro AP $= 0.17933$ (`+24.7%`, $\overline{SR}_{\text{event}} = 16.40\times$, $8/8 >$ chance), Pooled AP $= 0.05623$ (`+10.6%`, $SR_{\text{pool}} = 1.82\times$).  
  - Events: EMSR348 ($\Delta t=-5.62$ h): AP $0.15911 \to 0.16005$ ($\Delta=+0.00095$ [$-0.0056, +0.0058$]) | EMSR468 ($\Delta t=-17.11$ h): AP $0.12505 \to 0.15365$ ($\Delta=+0.02861$ [$+0.0108, +0.0493$]) | EMSR517 ($\Delta t=-5.40$ h): AP $0.03375 \to 0.04079$ ($\Delta=+0.00704$ [$+0.0000, +0.0209$]) | EMSR464 ($\Delta t=-40.24$ h): AP $0.00822 \to 0.00838$ ($\Delta=+0.00016$ [$+0.0000, +0.0003$]) | EMSR357 ($\Delta t=+54.34$ h): AP $0.12134 \to 0.18508$ ($\Delta=+0.06374$ [$+0.0506, +0.0791$]) | EMSR445 ($\Delta t=-4.16$ h): AP $0.51972 \to 0.54075$ ($\Delta=+0.02103$ [$+0.0133, +0.0303$]) | EMSR567 ($\Delta t=-109.96$ h): AP $0.16956 \to 0.18729$ ($\Delta=+0.01773$ [$+0.0075, +0.0295$]) | EMSR286 ($\Delta t=+67.33$ h): AP $0.01354 \to 0.15863$ ($\Delta=+0.14508$ [$+0.0397, +0.2545$]).
- **Table 2b Tri-State Totals:** $TP = 121,072$, $FP = 1,445,569$, $FN_{\text{res}} = 147,529$, $TN_{\text{res}} = 6,980,955$ (`Prec = 7.73%`, `Rec = 45.08%`, `F1 = 0.1319`, `IoU = 0.0706`); $FN_{\text{unres}} = 110,562$ (`29.16%` of `379,163` ref px), $TN_{\text{unres}} = 10,068,681$.
- **Table 3 Reliability Audit (`18,874,368` px, $B=2,000$):**  
  - Bin 1: Prec `1.15%`, AP `0.0090`, NSR `1.17x`; Bin 5: Prec `7.80%`, AP `0.0600`, NSR `1.51x`.  
  - Isotonic BSS: `BS_raw = 0.0418`, `BSS_cal = -2.1206`. Within-event block correlation median $r = +0.210$ ($95\%$ CI `[-0.301, +0.902]`, `1765/2000` valid).
- **LOCO Ablation (`Table 4C`, `46.07%` coverage):** O_full: 0.17933 (FP 1,445,569) | O_no_scale: 0.18354 (FP 1,455,687) | O_no_water: 0.18015 (FP 1,449,965) | O_no_geom: 0.17907 (FP 1,445,439) | O_no_slope: 0.18009 (FP 1,435,180) | O_no_validity: 0.17735 (FP 1,398,582) | O_random: 0.14474 (FP 1,215,396).
- **Dev Sweep (`Table S1 / Sec 2.5`, $N=3$):** Frozen `(0.20, 0.50)` Macro $F_1 = 0.2705$, Pooled $F_1 = 0.7450$, FP `374,094` (`-4.82%` vs unconstrained), BSS `<0.50 = +0.0415` vs `>=0.50 = +0.4694`.
