# Point-by-Point Response to Editor and Reviewer Comments

**Manuscript Title:** Observability-Aware Satellite Flood Inundation Mapping: Quantifying Multi-Modal Evidence Fusion, Physical Ambiguity, and Abstention Across Multi-Continent Regimes  
*(Formerly: "Earth One Flood: Autonomous Multimodal Flood Detection with Physics-Gated Evidence Fusion and Observability-Aware Uncertainty")*  
**Authors:** Shubham Sharma (Sole Author)  
**Journal:** *Pure and Applied Geophysics* (Springer Nature)  
**Tracking Number / Decision:** Revise and Resubmit (Major Revision)  

---

## Executive Response to Editor Alexander Rabinovich and Guest Editor Rana Muhammad Adnan Ikram

Dear Dr. Alexander Rabinovich and Dr. Rana Muhammad Adnan Ikram,

We thank the Editorial Board and reviewers for the insightful Version 15 scientific audit confirming our Version 14–15 fixes and identifying five final scientific improvements plus three focused clarifications (**Issues A–E** and minor corrections). We have implemented and re-executed every pipeline stage before final submission:

1. **Issue A — CEMS Reference-Validity Mask (`areaOfInterestA`) & Flood-Only Polygons (`extract_real_eo_validation_stacks.py`, All Evaluators, Section 2.1, Tables 1–5, S4):**  
   - Constructed an explicit **`ref_valid_mask`** from each activation's `{ACT}_area_of_interest_a.shp` (`1` = analyzed within CEMS AOI; `0` = outside AOI, treated as reference `NoData`) and confirmed $100\%$ of CEMS flood polygons lie inside `areaOfInterestA` (`0` pixels outside). Further filtered `observed_event_a.shp` strictly to `'5-Flood'` records (excluding `6` `'6-Mass Movement'` landslide/rocky-deposit polygons in `EMSR286`: `14,239 -> 13,447` px).  
   - Re-executed ALL downstream pipelines (`calibrate_development_thresholds.py`, `evaluate_panel_a_baselines.py`, `run_loco_ablation.py`, `evaluate_held_out_validation.py`, `run_statistical_tests.py`, `evaluate_raster_masks.py`, `generate_reconciled_figures.py`) strictly over the **`9,761,930` CEMS-AOI-validated held-out pixels** (`9,112,438` non-analyzed outside-AOI pixels excluded cleanly; Table 1 & Figure 3/S2/S3 updated with dashed teal AOI boundaries). Excluding non-analyzed hillsides in Vietnam (`EMSR464`, `25.25%` AOI) and Colombia (`EMSR286`, `4.55%` AOI) cuts pre-morphology false positives from `1,444,198 -> 619,590` px (`491,291` px post-morphology) and lifts held-out Macro AP from $0.20126 \rightarrow \mathbf{0.25887}$ (`+28.6%`) and Pooled AP from $0.10979 \rightarrow \mathbf{0.12305}$ (`+12.1%`).

2. **Issue B — Table 2b Pre-Morphology vs. Post-Morphology Reconciliation (`evaluate_held_out_validation.py`, Section 3.1, Table 2b):**  
   - Expanded **Table 2b** and `evaluate_raster_masks.py` to report both the raw resolvable score threshold (**Panel A, Pre-Morphology $S_{\text{candidate}} \ge 0.20 \land O \ge 0.50$:** `TP = 121,063`, `FP = 619,590`, Precision `16.35%`, Recall `45.08%`, $F_1 = 0.2399$, IoU `0.1363`, Bias `2.76x`) and the discrete operational output (**Panel B, Post-Morphology `tri_state == 1` after $2 \times 2$ opening:** `TP = 111,079`, `FP = 491,291`, Precision `18.44%`, Recall `41.36%`, $F_1 = 0.2551$, IoU `0.1462`, Bias `2.24x`, removing `20.7%` [`128,299`] speckle FPs while trading `9,984` TPs), alongside unresolved abstention (**Panel C:** `5,012,762` px = `51.35%` AOI, withholding `109,802 / 378,371` = `29.02%` ref. px).

3. **Issue C — Reframed `S_scale` Physical Meaning (Abstract, Introduction, Section 2.5, Table S1, Discussion, Conclusions):**  
   - Reframed $S_{\text{scale}}$ everywhere from "channel width" to its exact geometric definition: a **potential-valley corridor inradius proxy** computed from the 2D Euclidean distance $d_{\text{valley}}$ inside binary valley mask $V = (\theta \le 5^\circ) \lor (f_{\text{perm}} > 0)$ relative to a $20.0\text{ m}$ ($2$-pixel) wall-proximity cutoff.

4. **Issue D — Multi-Scale Spatial Block-Size Sensitivity (`640 m / 1,280 m / 2,560 m`) & Spatial vs. Cross-Event Uncertainty (`run_statistical_tests.py`, `evaluate_held_out_validation.py`, Section 2.6 & Table 3b):**  
   - Added executable `640 m`, `1,280 m`, and `2,560 m` block-bootstrap sensitivity runs: pooled $\Delta\text{AP}_{\text{pool}} = +0.01326$ stays strictly positive across all three scales (`[+0.00874, +0.01808]` at `640 m` [`2,515` AOI blocks]; `[+0.00681, +0.02092]` at `1,280 m` [`662` blocks]; `[+0.00351, +0.02540]` at `2,560 m` [`178` blocks]), while explicitly distinguishing within-tile spatial uncertainty from $N=8$ cross-event disaster generalization uncertainty (`Sections 2.6, 3.2, 4.1`).

5. **Issue E — Spatially Uniform Centroid Rainfall Prior Disclosure (Section 2.2, Table S1, Section 4.3):**  
   - Explicitly disclosed that Open-Meteo ERA5 hourly event rainfall and `1991–2020` daily-aligned climatology are sampled at each tile's single centroid coordinate `(cen_lat, cen_lon)` and broadcast as a spatially uniform scalar $M_{\text{rain}}$ across all $1536 \times 1536$ pixels, capturing zero intra-tile precipitation gradients.

6. **Three Focused Textual & Formatting Fixes (Sections 2.1, 2.2, 2.4, Table 1, Table S6):**  
   - Fixed the S1–S2 lag range in Section 2.2(2) from `19.33–187.63 h` to **`31.08–187.63 h`** matching Supplementary Table S5.  
   - Clarified in Section 2.4 and Table S6 that **numeric fusion presets** reside in `operative_config.json`, whereas **branch-selection thresholds and confidence formulas ($C$)** reside programmatically in `classify_aoi_regime()` in `src/earth_one/regime_router.py`.  
   - Fixed raw `|\Delta t|` pipe characters on Page 6 / Table 1 (plus hardened `scripts/compile_pageoph_package.py` to detect tables only when lines start with `|`) and reformatted the Development Threshold Sweep as a clean compact 5-column table in Section 2.5.

---

### Summary of Authoritative Version 16 Metrics (`9,761,930` CEMS-AOI-Validated Held-Out Pixels, Full Re-Run)

- **Held-Out Summary (`N = 8`, `48.65%` resolvable AOI = `4,749,168` px; `9,112,438` outside-AOI px excluded):**
  - Macro PR-AUC: $0.20126 \rightarrow \mathbf{0.25887}$ ($+28.6\%$; $\overline{SR}_{\text{event}} = 27.05\times \rightarrow 13.07\times$; all $8/8$ events exceeding chance `1.81x–75.26x`).
  - Pooled PR-AUC: $0.10979 \rightarrow \mathbf{0.12305}$ ($+12.1\%$; $SR_{\text{pool}} = 2.83\times \rightarrow 2.18\times$; pooled $\Delta\text{AP} > 0$ at `640 m`, `1,280 m`, and `2,560 m`).
  - Pre- vs. Post-Morphology (`Table 2b`): Pre-morph (`S>=0.20`) `TP=121,063`, `FP=619,590`, Prec `16.35%`, Rec `45.08%`, $F_1 = 0.2399$, Bias `2.76x`; Post-morph (`tri_state==1`, `2x2` opening) `TP=111,079`, `FP=491,291`, Prec `18.44%`, Rec `41.36%`, $F_1 = 0.2551$, Bias `2.24x`; Unresolved `FN_unres=109,802` (`29.02%` of `378,371` px), `TN_unres=4,902,960`.
- **Temporal Sensitivity (`Section 3.1b`):**
  - `<=24 h` (`N=4`): Macro AP $0.24191 \rightarrow \mathbf{0.26625}$ ($+10.1\%$), Pooled AP $0.18901 \rightarrow \mathbf{0.20404}$ (`21.01%` pre-morph / `26.74%` post-morph prec., `274,212` / `188,013` FP)—leading **all baselines** on both Macro & Pooled AP.
  - `<=48 h` (`N=5`): Macro AP $0.20004 \rightarrow 0.21958$ ($+9.8\%$), Pooled AP $0.10864 \rightarrow 0.11014$.
  - `<=72 h` (`N=7`, excl. `EMSR567`): Macro AP $0.18014 \rightarrow 0.24111$ ($+33.9\%$), Pooled AP $0.10004 \rightarrow 0.11820$.
- **Baselines, Otsu Controls & LOCO Ablation (`Tables 4A–4C`, `48.65%` AOI coverage):**
  - `Mode B + O >= 0.50` (`0.25887` Macro AP, `619,590` pre / `491,291` post FP) cuts pre-morph false positives by `92.3%` (`93.9%` post) vs. Mode A (`8,007,543` FP), `78.0%` vs. unconstrained Otsu (`2,812,851` FP), `68.9%` vs. `Otsu Top-k` (`1,990,246` FP, `0.21521` Macro / `0.16892` Pooled AP), and `57.8%` vs. `Otsu + O >= 0.50` (`1,468,400` FP, `0.18418` Macro / `0.17030` Pooled AP), while beating matched `O_random` (`0.20321` Macro / `0.10816` Pooled AP).

---

Sincerely,  
**Shubham Sharma** *(Sole & Corresponding Author)*  
School of Studies in Environmental Science, Pt. Ravishankar Shukla University, Raipur, India  
Email: `ss677997@gmail.com`
