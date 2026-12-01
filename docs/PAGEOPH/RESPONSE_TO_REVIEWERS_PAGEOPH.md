# Point-by-Point Response to Editor and Reviewer Comments

**Manuscript Title:** Observability-Aware Satellite Flood Inundation Mapping: Quantifying Multi-Modal Evidence Fusion, Physical Ambiguity, and Abstention Across Multi-Continent Regimes  
*(Formerly: "Earth One Flood: Autonomous Multimodal Flood Detection with Physics-Gated Evidence Fusion and Observability-Aware Uncertainty")*  
**Authors:** Shubham Sharma (Sole Author)  
**Journal:** *Pure and Applied Geophysics* (Springer Nature)  
**Tracking Number / Decision:** Revise and Resubmit (Major Revision)  

---

## Executive Response to Editor Alexander Rabinovich and Guest Editor Rana Muhammad Adnan Ikram

Dear Dr. Alexander Rabinovich and Dr. Rana Muhammad Adnan Ikram,

We thank the Editorial Board and reviewers for the Version 14–15 follow-up review confirming our timing, orbital-matching, rainfall-causality, unified-PR-AUC, and matched-coverage Otsu fixes. In response to the seven remaining items (**Items A–G**) and presentation/statistical checks highlighted in the latest review, we have completed all code, configuration, extraction, evaluation, and manuscript updates before final submission:

1. **Item A — Regime-Specific Evidence-Fusion Parameters Documented & Centralized (`operative_config.json`, `regime_router.py`, Section 2.4, New Supplementary Table S6):**  
   - Moved all five regime-specific parameter presets (`INLAND_RIVERINE_PLUVIAL`, `COASTAL_ESTUARINE_TIDAL`, `INLAND_RIVERINE_MEGA`, `WETLAND_SEASONAL`, `MIXED_UNCERTAIN`) out of hardcoded branches in `src/earth_one/regime_router.py` into `configs/flood/v2.3_operative_utm10m/operative_config.json` (`"regime_router"` v0.2), loaded via `load_regime_router_config()`.  
   - Clarified in Section 2.3/2.4 how `weight_sar` and `weight_optical` combine valid water layers under `gated_physics` while linear weights apply strictly under legacy `linear_blend`, and added **Supplementary Table S6** detailing every regime weight, SAR change threshold ($\Delta\sigma^0_{\text{VV}}$), permanent-water cutoff ($f_{\text{max}}$), and slope transition ($\theta_{\text{flat}} \rightarrow \theta_{\text{cut}}$).

2. **Item B — Piecewise Rainfall Formulation & Daily-Aligned Climatology Provenance (Section 2.2, Section 2.3, Tables S1, S2, S5):**  
   - Added the exact piecewise $S_{\text{rain}}$ specification matching `compute_rainfall_context()`: $S_{\text{rain}} = 0.05$ when $P_{72\text{h}} < 15\text{ mm}$, and $\text{clip}(0.60 \frac{P_{72\text{h}}}{100} + 0.40 \frac{Z_{\text{rain}}+1}{4}, 0, 1)\cdot D_{\text{peak}}$ when $P_{72\text{h}} \ge 15\text{ mm}$, where $D_{\text{peak}} = 0.50 + 0.50 e^{-\Delta t_{\text{peak}}/72\text{h}}$ and $M_{\text{rain}} = 0.70 + 0.30 S_{\text{rain}} \in [0.715, 1.00]$.  
   - Stated explicitly in Section 2.2(5), Table S2, and Table S5 that while event precipitation $P_{72\text{h}}$ accumulates strictly antecedent **hourly** ERA5 values (`[t_hour - 72h, t_hour)`), the `1991–2020` baseline uses rolling 3-day sums of daily ERA5 `precipitation_sum` (a daily-aligned 72-h climatology).

3. **Item C — Exact Transformed UTM Tile Polygon Intersection (`extract_real_eo_validation_stacks.py`, Section 2.1):**  
   - Updated `select_best_rtc_pair()` and `select_best_s2_group()` to construct and intersect the exact metric UTM square transformed into WGS 84 (`utm_poly_wgs84 = shape(transform_geom(utm_crs, "EPSG:4326", mapping(box(*utm_bounds))))`) rather than `box(*bbox_wgs84)`, and re-ran full extraction and downstream evaluations cleanly (`EMSR357` exact UTM pair overlap $= 0.4810$; 9/11 events $0.9996\text{–}1.0000$).

4. **Item D — Corrected Reference-Sensor Count (Section 4.3):**  
   - Corrected the count to **six held-out events (`EMSR348`, `EMSR468`, `EMSR517`, `EMSR357`, `EMSR445`, `EMSR286`) and all three development events (`EMSR439`, `EMSR629`, `EMSR548`)** using high-resolution optical/aerial reference imagery, and two held-out events with mixed provenance (`EMSR464`: Sentinel-2 + SPOT-6; `EMSR567`: RADARSAT-2 + SPOT-7).

5. **Item E — Clarified 11-Event vs. Held-Out Temporal-Matching Counts (Section 4.3):**  
   - Clearly delineated that **7 of 11 total activations** (`3` development + `4` held-out: `4.16–17.30 h`) fall within $\le 24\text{ h}$, while inside the **held-out cohort (`N=8`)**, `4` events (`EMSR348`, `468`, `517`, `445`) qualify for $\le 24\text{ h}$ primary analysis, `EMSR464` ($-40.24\text{ h}$) enters $\le 48\text{ h}$, `EMSR357` ($+54.34\text{ h}$) and `EMSR286` ($+67.33\text{ h}$) enter $\le 72\text{ h}$, and `EMSR567` ($-109.96\text{ h}$) exceeds $72\text{ h}$.

6. **Item F — Corrected Non-Monotonic Figure 4 Caption (Figure 4 & Section 3.2):**  
   - Updated the Figure 4 caption to state accurately that PR-AUC rises from $0.0090$ (Bin 1) to a **non-monotonic range of $0.0331\text{–}0.0703$ across Bins 2–5** (`0.0703` Bin 2, `0.0548` Bin 3, `0.0331` Bin 4, `0.0600` Bin 5).

7. **Item G — Unified Release Version (`v2.3.1-publication`) & Presentation/Bootstrap Clarifications:**  
   - Harmonized configuration `"version"`, evaluation protocol tags, GitHub release tag, manifests, Zenodo descriptions, manuscript, and docs onto **`v2.3.1-publication`**.  
   - Explicitly stated in Section 2.6 that per-event CIs resample `576` blocks within each activation tile whereas pooled Table 3 / Figure 4 CIs resample jointly across `4,608` blocks pooling all eight events.  
   - Streamlined Table 1 cleanly by relocating repeat-pass pre-event timestamps, S2 causal lags, and ERA5 windows to Supplementary Table S5, and formatted Section 4.3 with clear subheadings.

---

### Summary of Authoritative Version 15 Metrics (`18,874,368` Held-Out Pixels, Full Re-Run)

- **Held-Out Summary (`N = 8`, `46.07%` resolvable = `8,695,125` px):**
  - Macro PR-AUC: $0.14567 \rightarrow \mathbf{0.18338}$ ($+25.9\%$; $\overline{SR}_{\text{event}} = 29.30\times \rightarrow 16.47\times$; $8/8$ events exceeding chance `1.85x–71.62x`).
  - Pooled PR-AUC: $0.05082 \rightarrow \mathbf{0.05624}$ ($+10.7\%$; $SR_{\text{pool}} = 2.53\times \rightarrow 1.82\times$).
  - Tri-State Matrix (`Table 2b`): Resolvable $TP = 121,064$, $FP = 1,444,198$, $FN_{\text{res}} = 147,537$, $TN_{\text{res}} = 6,982,326$ ($7.73\%$ prec., $45.07\%$ rec., $F_1 = 0.1320$, $\text{IoU} = 0.0707$, bias $5.83\times$); unresolved $FN_{\text{unres}} = 110,562$ ($29.16\%$ of `379,163` px), $TN_{\text{unres}} = 10,068,681$ (`18,874,368` px exact reconciliation).
- **Temporal Sensitivity (`Section 3.1b`):**
  - `<=24 h` (`N=4`): Macro AP $0.21318 \rightarrow \mathbf{0.23191}$ ($+8.8\%$), Pooled AP $0.16154 \rightarrow \mathbf{0.17848}$ (`18.55%` prec., `57.50%` rec., `320,326` FP).
  - `<=48 h` (`N=5`): Macro AP $0.17219 \rightarrow 0.18721$ ($+8.7\%$), Pooled AP $0.04441 \rightarrow 0.04384$.
  - `<=72 h` (`N=7`, excl. `EMSR567`): Macro AP $0.14226 \rightarrow 0.18282$ ($+28.5\%$), Pooled AP $0.04537 \rightarrow 0.05233$.
- **Baselines, Otsu Controls & LOCO Ablation (`Tables 4A–4C`, `46.07%` coverage):**
  - `Mode B + O >= 0.50` (`0.18338` Macro AP, `1,444,198` FP) reduces false positives by `91.6%` vs. Mode A (`17,118,330` FP), `78.4%` vs. unconstrained S1 Otsu (`6,682,209` FP), `70.1%` vs. `Otsu Top-k` (`4,831,741` FP, `0.09511` Macro / `0.08429` Pooled AP), and `56.9%` vs. `Otsu + O >= 0.50` (`3,348,005` FP, `0.11365` Macro / `0.08589` Pooled AP).

---

Sincerely,  
**Shubham Sharma** *(Sole & Corresponding Author)*  
School of Studies in Environmental Science, Pt. Ravishankar Shukla University, Raipur, India  
Email: `ss677997@gmail.com`
