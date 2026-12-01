# Point-by-Point Response to Editor and Reviewer Comments

**Manuscript Title:** Observability-Aware Satellite Flood Inundation Mapping: Quantifying Multi-Modal Evidence Fusion, Physical Ambiguity, and Abstention Across Multi-Continent Regimes  
*(Formerly: "Earth One Flood: Autonomous Multimodal Flood Detection with Physics-Gated Evidence Fusion and Observability-Aware Uncertainty")*  
**Authors:** Shubham Sharma (Sole Author)  
**Journal:** *Pure and Applied Geophysics* (Springer Nature)  
**Tracking Number / Decision:** Revise and Resubmit (Major Revision)  

---

## Executive Response to Editor Alexander Rabinovich and Guest Editor Rana Muhammad Adnan Ikram

Dear Dr. Alexander Rabinovich and Dr. Rana Muhammad Adnan Ikram,

We thank the Editorial Board and reviewers for the Version 16 scientific audit confirming our AOI-validity, pre-/post-morphology reconciliation, corridor-inradius framing, multi-scale block sensitivity, and centroid rainfall clarifications while identifying one critical CEMS validity omission, one reproducibility provenance ambiguity, and four smaller presentation corrections. Every Version 17 correction has been implemented and re-executed cleanly end-to-end before submission:

1. **Critical Scientific Fix — Combined CEMS Reference Validity ($M_{\text{ref-valid}} = M_{\text{AOI}} \cap M_{\text{ImageFootprint}} \cap \neg M_{\text{NotAnalysed}}$; Sections 2.1, 3.1–5, Tables 1–5, S4):**  
   - Audited and bundled all 11 activations' original `{ACT}_image_footprint_a.shp` (`sensor_metadata_a` in `EMSR286`) files into `data/cems_reference_vectors/` and updated `rasterize_cems_reference_masks()` in `scripts/extract_real_eo_validation_stacks.py` to intersect `areaOfInterestA` with analysed `imageFootprintA` polygons while excluding `'Not Analysed'` / `'Not Analysed - No data'` / `'Cloud'` sectors.  
   - Executing `--refresh-ref-masks` excluded unanalyzed internal AOI polygons across four events (`EMSR629`: `-10,721` px; `EMSR348`: `-16,317` px, clipping `18` border flood px; `EMSR468`: `-7,161` px; `EMSR286`: `-10,581` px [`9.85%` of AOI], clipping `58` border flood px), yielding **`9,727,871` validated held-out pixels** (`9,146,497` unanalyzed pixels excluded out of `18,874,368` tile pixels) and **`378,295` held-out flood reference pixels**.  
   - Re-executed **all seven downstream scripts** (`calibrate_development_thresholds.py`, `evaluate_panel_a_baselines.py`, `run_loco_ablation.py`, `evaluate_held_out_validation.py`, `run_statistical_tests.py`, `evaluate_raster_masks.py`, `generate_reconciled_figures.py`): gating to $O \ge 0.50$ (`48.69%` coverage, `4,736,281` px) lifts **Macro AP $+27.7\%$ ($0.20298 \rightarrow 0.25929$)** and **Pooled AP $+12.1\%$ ($0.10999 \rightarrow 0.12326$)**, with strictly positive pooled $\Delta\text{AP}$ across all block scales (`640 m`, `1,280 m`, `2,560 m`) and pre-/post-morphology FP reductions of `92.3%–93.9%` vs. Mode A and `77.9%–82.5%` vs. unconstrained Otsu.

2. **Reproducibility & Provenance — Explicit Three-Stage Separation (`real_eo_extraction_manifest.json`, Evaluation JSONs, Section 2.1, Data/Code Availability, `REPRODUCE.md`):**  
   - Explicitly recorded three separated provenance stages across extraction and evaluation manifests: **(Stage 1)** original full $1536 \times 1536$ STAC + Open-Meteo ERA5 sensor-stack extraction & model inference commit (`ab9d2ed5`, parent `3a501bc`, `resumed_from_cache = false`), original `.npz` hashes, and bit-for-bit immutable `eo_tensor_sha256` tensor digests; **(Stage 2)** deterministic reference-mask refresh (`--refresh-ref-masks` under $M_{\text{ref-valid}}$) commit (`3afb2b1b`) and per-activation `ref_mask_sha256` / `ref_valid_mask_sha256`; and **(Stage 3)** authoritative evaluation commit and `operative_config.json` SHA-256 (`6e374d9e76d10d1d2b9f396f7eb907279f0bb7935c7ab746db15c3ff331d53d8`).

3. **Four Targeted Presentation & Symbol Fixes:**  
   - **Router Function Name (Section 2.4, Table S6, Figure 1):** Corrected `classify_aoi_regime()` $\rightarrow$ **`classify_biophysical_regime()`** matching `src/earth_one/regime_router.py`.  
   - **Table 2a Macro Row Sample Size Label:** Relabeled `Validation Macro` pixel columns explicitly as **Mean Valid Px/Ev (`1,215,984` and `592,035`)** alongside **`9,727,871`** (`4,736,281`) for `Validation Concatenated Pool (Total Px)`.  
   - **Figure 1 Architecture Diagram (`docs/figures/figure_1_architecture.png` + `.svg`):** Replaced the outdated schematic with a programmatic $600\text{ DPI}$ PNG + vector SVG figure matching `v2.3.1-publication` formulas, `classify_biophysical_regime()`, and $M_{\text{ref-valid}} = M_{\text{AOI}} \cap M_{\text{ImageFootprint}} \cap (\neg M_{\text{NotAnalysed}})$.  
   - **Zenodo Archival Status (Data/Code Availability):** Stated transparently that Zenodo records (`10.5281/zenodo.22079753`, `22079754`, deposition `22065695`) are reserved staged drafts for post-acceptance publication alongside live GitHub tag `v2.3.1-publication`.

---

### Summary of Authoritative Version 17 Metrics (`9,727,871` Combined CEMS-Validated Held-Out Pixels, Full Re-Run)

- **Held-Out Summary (`N = 8`, `48.69%` resolvable = `4,736,281` px; `9,146,497` unanalyzed px excluded):**
  - Macro PR-AUC: $0.20298 \rightarrow \mathbf{0.25929}$ ($+27.7\%$; $\overline{SR}_{\text{event}} = 27.04\times \rightarrow 13.07\times$; all $8/8$ events exceeding chance `1.79x–75.26x`).
  - Pooled PR-AUC: $0.10999 \rightarrow \mathbf{0.12326}$ ($+12.1\%$; $SR_{\text{pool}} = 2.83\times \rightarrow 2.17\times$; pooled $\Delta\text{AP} = +0.01327$, strictly positive at `640 m` [`+0.00874, +0.01808`], `1,280 m` [`+0.00680, +0.02088`], and `2,560 m` [`+0.00349, +0.02544`]).
  - Pre- vs. Post-Morphology (`Table 2b`): Pre-morph (`S>=0.20`) `TP=121,057`, `FP=618,138`, Prec `16.38%`, Rec `45.08%`, $F_1 = 0.2403$, Bias `2.75x`; Post-morph (`tri_state==1`, `2x2` opening) `TP=111,075`, `FP=490,399`, Prec `18.47%`, Rec `41.36%`, $F_1 = 0.2553$, Bias `2.24x`; Unresolved `FN_unres=109,744` (`29.01%` of `378,295` px), `TN_unres=4,881,846`.
- **Temporal Sensitivity (`Section 3.1b`):**
  - `<=24 h` (`N=4`): Macro AP $0.24218 \rightarrow \mathbf{0.26655}$ ($+10.1\%$), Pooled AP $0.18963 \rightarrow \mathbf{0.20474}$ (`21.10%` pre-morph / `26.83%` post-morph prec., `272,784` / `187,133` FP)—leading **all baselines** on both Macro & Pooled AP.
  - `<=48 h` (`N=5`): Macro AP $0.20026 \rightarrow 0.21981$ ($+9.8\%$), Pooled AP $0.10886 \rightarrow 0.11036$.
  - `<=72 h` (`N=7`, excl. `EMSR567`): Macro AP $0.18210 \rightarrow 0.24159$ ($+32.7\%$), Pooled AP $0.10024 \rightarrow 0.11839$.
- **Baselines, Otsu Controls & LOCO Ablation (`Tables 4A–4C`, `48.69%` valid coverage):**
  - `Mode B + O >= 0.50` (`0.25929` Macro AP, `618,138` pre / `490,399` post FP) cuts pre-morph false positives by `92.3%` (`93.9%` post) vs. Mode A (`7,976,907` FP), `77.9%` vs. unconstrained Otsu (`2,803,199` FP), `68.9%` vs. `Otsu Top-k` (`1,988,284` FP, `0.21596` Macro / `0.16904` Pooled AP), and `57.9%` vs. `Otsu + O >= 0.50` (`1,466,639` FP, `0.18464` Macro / `0.17041` Pooled AP), while beating matched `O_random` (`0.20766` Macro / `0.10811` Pooled AP).

---

Sincerely,  
**Shubham Sharma** *(Sole & Corresponding Author)*  
School of Studies in Environmental Science, Pt. Ravishankar Shukla University, Raipur, India  
Email: `ss677997@gmail.com`
