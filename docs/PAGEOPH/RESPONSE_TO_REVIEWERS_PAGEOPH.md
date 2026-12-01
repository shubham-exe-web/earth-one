# Point-by-Point Response to Editor and Reviewer Comments

**Manuscript Title:** Observability-Aware Satellite Flood Inundation Mapping: Quantifying Multi-Modal Evidence Fusion, Physical Ambiguity, and Abstention Across Multi-Continent Regimes  
*(Formerly: "Earth One Flood: Autonomous Multimodal Flood Detection with Physics-Gated Evidence Fusion and Observability-Aware Uncertainty")*  
**Author:** Shubham Sharma (Sole Author)  
**Journal:** *Pure and Applied Geophysics* (Springer Nature)  
**Tracking Number / Decision:** Revise and Resubmit (Major Revision)  

---

## Executive Response to Editor Alexander Rabinovich and Guest Editor Rana Muhammad Adnan Ikram

Dear Dr. Alexander Rabinovich and Dr. Rana Muhammad Adnan Ikram,

We thank the Editorial Board and reviewers for the thorough Version 17 audit confirming that the combined CEMS Reference-Validity Mask ($M_{\mathrm{ref\text{-}valid}} = M_{\mathrm{AOI}} \cap M_{\mathrm{ImageFootprint}} \cap \neg M_{\mathrm{NotAnalysed}}$, yielding $9,727,871$ validated held-out pixels and excluding $9,146,497$ unanalyzed pixels), headline PR-AUC gains (Macro $+27.7\%$: $0.20298 \to 0.25929$; Pooled $+12.1\%$: $0.10999 \to 0.12326$), pre- and post-morphology confusion matrices, and multi-scale block-bootstrap sensitivity ($640\text{ m}$, $1,280\text{ m}$, $2,560\text{ m}$) are scientifically reconciled and match repository outputs. Every remaining Version 18 journal-formatting, figure-presentation, and provenance-verification requirement has now been resolved cleanly across the manuscript, standalone supplementary file, scripts, and DOCX submission package:

1. **Abstract, Keywords, and Non-Flood Label Precision (Audit Sections 2A, 2B, 5A):**
   - **Abstract Compliance:** Condensed the Abstract from ~712 words to **231 words** (strictly within the 150–250 word *Pure and Applied Geophysics* limit), retaining scientific purpose, five-channel methodology, cohort scope, headline metrics, and operational limitations while leaving mask-intersection, confidence-interval, and ablation details in Sections 2 and 3.
   - **Keywords Compliance:** Standardized to six journal-compliant keywords: Flood inundation mapping; Sentinel-1 SAR; Earth observation; Observability; Selective classification; Copernicus EMS.
   - **Reference-Background Phrasing:** Replaced ambiguous phrasing suggesting independently confirmed dry ground with precise reference-background wording across the Abstract, Section 2.1, Section 4.1, and Section 5, clarifying that unmapped pixels inside the CEMS-assessed domain ($M_{\mathrm{ref\text{-}valid}}$) are treated conservatively as reference-background pixels rather than independently verified non-flood terrain.

2. **Native Microsoft Word OMML Equations and Elimination of Backticks (Audit Section 2C):**
   - Upgraded scripts/compile_pageoph_package.py with a dedicated OpenXML math (OMML) compiler emitting native Word Equation objects (<m:oMathPara> and <m:oMath>) for every display equation and symbolic/operator inline formula across prose and tables (fractions, piecewise cases, summations, overbars, subscripts, superscripts, Greek symbols, and logical/set operators).
   - Verified zero raw LaTeX delimiters or literal Markdown backticks remain in any manuscript or supplementary paragraph, heading, caption, or table cell.

3. **PAGEOPH Manuscript Order, APA 7 References, and Separate Supplementary File (Audit Sections 3A–3C):**
   - Reordered backmatter strictly per PAGEOPH guidelines: Title Page with Acknowledgements moved directly to the title page -> Abstract & Keywords -> Sections 1–5 -> unnumbered alphabetical APA 7 References -> Statements and Declarations.
   - Reformatted all 20 References to unnumbered alphabetical APA 7 style with expanded author lists, verified DOIs, and exact 1-to-1 correspondence with in-text citations; excluded pre-publication reserved Zenodo drafts from References while documenting their staged deposition status honestly in Data Availability.
   - Moved Supplementary Tables S1–S6 and Supplementary Figs. S1–S2 into a separate standalone file (SUPPLEMENTARY_INFORMATION_PAGEOPH.docx) carrying full journal, article title, author, affiliation, and corresponding-author email metadata.

4. **Figure Typography, Artwork Cleanup, and Caption Styling (Audit Section 4):**
   - Removed all embedded chart/panel titles from Figs. 1–6 and Figs. S1–S2 artwork via updated scripts/generate_reconciled_figures.py.
   - Enlarged internal lettering in the Fig. 1 workflow diagram and removed implementation-specific SVG metadata from its caption.
   - Redrew Fig. 2 against bundled Natural Earth vector coastlines (data/basemaps/ne_110m.geojson) with repositioned callout boxes and leader lines eliminating all Europe and South/Southeast Asia label overlap.
   - Enlarged axis tick, legend, and category labels in Figs. 5 and 6; improved Word table cell padding and readability without shrinking content; standardized all captions and in-text figure citations to PAGEOPH style (Fig. 1, Fig. S1, with no period after the number and no trailing period).

5. **Four-Stage Provenance Verification & Immutable EO Checksum Assertion (Audit Section 5B):**
   - Upgraded --refresh-ref-masks in scripts/extract_real_eo_validation_stacks.py to compute eo_tensor_sha256_before before rewriting masks, reload the written .npz stack from disk, compute eo_tensor_sha256_after, and explicitly assert identity across all 11 activations.
   - Recorded Stage-1 extraction commit (ab9d2ed5), Stage-2 bundled CEMS source-vector commit (ed607cc7) with individual SHA-256 checksums for every areaOfInterestA, imageFootprintA/sensor_metadata_a, and observedEventA shapefile (.shp/.dbf/.shx/.prj), Stage-3 mask refresh metadata, and Stage-4 evaluation commit and operative_config.json SHA-256 cleanly across manifests and evaluation outputs.
   - Renamed combined exclusion counters across scripts, JSON manifests, and manuscript text from outside-AOI naming to reference_invalid_excluded_pixels alongside reference_valid_pixels.

---

### Summary of Authoritative Version 18 Metrics (9,727,871 Validated Held-Out Pixels, Unchanged from Verified V17 Re-Runs)

- **Held-Out Summary (N = 8, 48.69% resolvable = 4,736,281 px; 9,146,497 excluded px; all 11 eo_tensor_sha256_before == eo_tensor_sha256_after assertions verified):**
  - Macro PR-AUC: $0.20298 \to 0.25929$ ($+27.7\%$; $\overline{SR}_{\mathrm{event}} = 27.04\times \to 13.07\times$; all 8/8 events exceeding chance $1.79\times$–$75.26\times$).
  - Pooled PR-AUC: $0.10999 \to 0.12326$ ($+12.1\%$; $SR_{\mathrm{pool}} = 2.83\times \to 2.17\times$; pooled $\Delta\mathrm{AP} = +0.01327$, strictly positive at $640\text{ m}$, $1,280\text{ m}$, and $2,560\text{ m}$ blocks).
  - Pre- vs. Post-Morphology (Table 2b): Pre-morph ($S \ge 0.20$) TP = 121,057, FP = 618,138, Precision = 16.38%, Recall = 45.08%, $F_1 = 0.2403$; Post-morph (2x2 opening) TP = 111,075, FP = 490,399, Precision = 18.47%, Recall = 41.36%, $F_1 = 0.2553$; Unresolved FN = 109,744 (29.01% of 378,295 flood px), TN = 4,881,846.
- **Temporal Sensitivity (Section 3.1b):** Under $\le 24\text{ h}$ ($N = 4$), Macro AP improves $0.24218 \to 0.26655$ ($+10.1\%$) and Pooled AP $0.18963 \to 0.20474$ (leading all baselines).
- **Baselines and Fair Otsu Controls (Tables 4A–4C):** Mode B + $O \ge 0.50$ reduces pre-morphology false positives by 92.3% (93.9% post) vs. Mode A (7,976,907 FP), 77.9% vs. unconstrained Otsu (2,803,199 FP), 68.9% vs. Otsu Top-k (1,988,284 FP), and 57.9% vs. Otsu + $O \ge 0.50$ (1,466,639 FP), while outperforming matched random-coverage abstention (0.20766 Macro / 0.10811 Pooled AP).

---

Sincerely,  
**Shubham Sharma** *(Sole & Corresponding Author)*  
School of Studies in Environmental Science, Pt. Ravishankar Shukla University, Raipur, India  
Email: ss677997@gmail.com