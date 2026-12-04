# Point-by-Point Response to Editor and Reviewer 1

**Manuscript Title:** Observability-Aware Satellite Flood Inundation Mapping: Feasibility Assessment of Multi-Modal Evidence Fusion, Physical Ambiguity, and Abstention Across Multi-Continent Regimes  
*(Formerly: "Earth One Flood: Autonomous Multimodal Flood Detection with Physics-Gated Evidence Fusion and Observability-Aware Uncertainty")*  
**Author:** Shubham Sharma (Sole Author)  
**Journal:** *Pure and Applied Geophysics* (Springer Nature)  
**Decision:** Revise and Resubmit (Major Revision)  

---

# Response to Reviewer 1

We thank Reviewer 1 and the Editorial Board for a rigorous, constructive methodological review. We treated this revision as a complete empirical validation, statistical auditing, and reproducibility overhaul across $1536 \times 1536$ ($10.0\text{ m}$ metric UTM) Earth observation stacks masked strictly inside the Copernicus EMS assessed domain ($M_{\mathrm{ref\text{-}valid}} = M_{\mathrm{AOI}} \cap M_{\mathrm{ImageFootprint}} \cap \neg M_{\mathrm{NotAnalysed}}$, yielding $9,727,871$ held-out pixels and excluding $9,146,497$ unanalyzed pixels). Below we respond point-by-point to all 10 Major Comments and all 11 Minor Comments using verified repository outputs and exact section, table, figure, and source-line references.

---

## Major Comments

**Comment 1: Scientific contribution**

**Reviewer comment:**
The manuscript combines flood detection, observability assessment, abstention, regime routing, and event tracking without clearly identifying its primary contribution. Please state one testable hypothesis and clarify whether the study validates an observability model or presents an engineering framework for abstention. The title, abstract, and conclusions must reflect this distinction.

**Response:**
We thank the reviewer for identifying this framing issue. We have reframed the entire manuscript strictly as an **observability-aware selective flood-mapping feasibility assessment** testing whether physical observability gating provides an objective selective-mapping and false-alarm-suppression filter across diverse landscapes, explicitly separated from software execution telemetry.

**Changes made:**
- Revised the manuscript title to explicitly frame the study as a "Feasibility Assessment of Multi-Modal Evidence Fusion, Physical Ambiguity, and Abstention Across Multi-Continent Regimes".
- Refocused the Abstract around testing selective mapping ($O \ge 0.50$) and abstention ($O < 0.50 \implies \mathrm{UNRESOLVED}$) without post-hoc calibration.
- Formulated **one explicit testable scientific hypothesis** in Section 1 distinguishing physical observability evaluation from software telemetry, and aligned Section 5 conclusions to reflect verified single-epoch feasibility results alongside an unseen single-basin failure-mode stress test (EMSR446 Lake Kyoga) while noting that multi-basin open-water trajectory tracking remains future work.

**Location:** Title (line 1), Abstract (lines 12–16), Section 1 "The Present Study & Testable Hypothesis" (lines 35–42), Section 3.5 (lines 525–545), Section 5 (lines 577–583).

---

**Comment 2: Added value of observability**

**Reviewer comment:**
Restricting evaluation to $O \ge 0.50$ yields modest improvements and low overall operational scores. Compare the observability index with valid-data masks, SAR geometry, terrain slope, permanent water, cloud coverage, model confidence, and random retention at equal coverage. Risk–coverage curves are required.

**Response:**
We agree that observability must be evaluated strictly at identical pixel coverage. Alongside risk–coverage curves across all $9,727,871$ held-out pixels (Fig. 5), we executed a thirteen-way matched-coverage comparison ($48.69\%$ per-event coverage, $4,736,281$ pixels) in scripts/run_loco_ablation.py and scripts/evaluate_held_out_validation.py comparing $O \ge 0.50$ against random retention, Sentinel-2 cloud coverage, model decision-margin confidence, candidate score ranking, a standalone JRC GSW permanent-water baseline ($1 - f_{\mathrm{perm}}$: Macro AP $0.17250$, Pooled AP $0.07682$), single physical factors ($G_{\mathrm{geom}}, T_{\mathrm{terrain}}, W_{\mathrm{water}}$ [low-lying intermittent/intertidal water penalty], $S_{\mathrm{scale}}, D_{\mathrm{validity}}$), and Otsu controls, while explicitly noting in Section 3.3 and Table 4b that Planetary Computer `sentinel-1-rtc` assets do not distribute per-pixel layover/shadow masks so $G_{\mathrm{geom}}$ and $T_{\mathrm{terrain}}$ serve as DEM-derived proxies for SAR geometry rather than direct layover/shadow measurements. We also explicitly separate the $6.7\%$ incremental FP reduction over unconstrained Mode B ($662,317$ to $618,138\text{ px}$) from the $92.3\%$ FP cut versus additive Mode A.

**Changes made:**
- Added **Candidate + Cloud-coverage control** ($48.69\%$ coverage prioritizing clear-sky Sentinel-2 pixels): yields Macro AP $0.19420$ (worse than $0.20766$ random retention), Pooled AP $0.11012$, and precision $15.09\%$ vs. $O_{\mathrm{full}}$ ($0.25929$ Macro / $0.12326$ Pooled / $16.38\%$ precision).
- Added **Candidate + Model confidence ($\lvert S - 0.20\rvert$)** ($48.69\%$ coverage): increases Macro AP to $0.30804$ by retaining extreme background/flood margins, **but collapses Pooled AP to $0.09385$** ($-23.9\%$ below full-domain Mode B $0.10999$), with precision $15.59\%$ and area bias $2.83\times$.
- Quantified all single-factor and Otsu equal-coverage controls side-by-side: $O_{\mathrm{full}}$ simultaneously achieves $+27.7\%$ Macro AP and $+12.1\%$ Pooled AP gains while cutting false positives by $77.9\%$ vs. unconstrained Otsu ($2,803,199$ to $618,138$ pre-morphology FP; $490,399$ post-opening) and $57.9\%\text{–}68.9\%$ vs. matched Otsu controls ($1,466,639\text{–}1,988,284$ FP).

**Location:** Section 3.3, Table 4a (lines 413–420), Table 4b (lines 422–436), Fig. 5 (lines 503–504), Section 4.1 (line 552).

---

**Comment 3: Method definition and multiplicative formulation**

**Reviewer comment:**
The evidence-fusion equation and its components are not reproducibly defined. Provide every formula, range, input, preprocessing step, resolution, missing-data rule, parameter-selection method, and mathematical justification for multiplicative gating and zero suppression. Test alternative formulations.

**Response:**
We expanded Section 2.3 and Supplementary Table S1 to provide complete mathematical specifications for every component and executed formulation sensitivity experiments comparing multiplicative soft-AND gating against additive linear blending, unweighted geometric mean (at raw $T_{\mathrm{det}}=0.20$ and rescaled $0.6687$), weighted geometric mean, and minimum T-norm across all $9,727,871$ held-out pixels via scripts/run_added_value_and_circularity_tests.py.

**Changes made:**
- Added subsection "Mathematical Justification of Multiplicative Physical Gating and Parameter Selection" in Section 2.3 defining multiplication as a product T-norm soft **AND** and separating (1) **physically implausible zeros** ($M_{\mathrm{terrain}}=0$ on slopes $> \theta_{\mathrm{cut}}$, $M_{\mathrm{novelty}}=0$ on permanent channels), (2) **invalid-telemetry zeros** ($D_{\mathrm{validity}}=0 \implies O=0 \implies \mathrm{UNRESOLVED}$), and (3) **neutral fallbacks** (JRC missing $\to 1.0$, single-sensor SAR/S2 fallback without penalty, dry rainfall floor $M_{\mathrm{rain}} \ge 0.715$).
- Added **Table 4d** comparing formulations empirically: Additive Mode A produces $7,976,907$ FPs ($21.99\times$ bias, $4.13\%$ precision); Unweighted Geometric Mean at $T_{\mathrm{det}}=0.20$ inflates FPs to $2,982,845$ ($8.63\times$ bias); Weighted Geometric Mean ($0.60/0.20/0.10/0.10$) yields $1,744,466$ FPs ($5.21\times$); Minimum T-Norm yields $875,695$ FPs ($2.79\times$); whereas Multiplicative Mode B achieves the lowest unconstrained FP count ($662,317$, $2.10\times$) and with $O \ge 0.50$ reaches $0.25929$ Macro AP and $0.12326$ Pooled AP ($618,138$ FPs).
- Rebuilt landscape **Supplementary Table S1** with explicit 7-column coverage including Parameter-Selection Method.

**Location:** Section 2.3 (lines 109–147), Section 3.3 Table 4d (lines 452–461), Supplementary Table S1 (lines 12–28).

---

**Comment 4: Independent validation**

**Reviewer comment:**
Provide a cohort table identifying every event used for development, calibration, threshold selection, and final testing. State when all thresholds and routing rules were fixed and provide the corresponding software version.

**Response:**
We added explicit cohort governance documentation and configuration/commit provenance separating the three development calibration activations (EMSR439, EMSR629, EMSR548) from all eight unseen held-out test activations evaluated zero-shot.

**Changes made:**
- Added **Supplementary Table S3a** and exported results/flood_v1.0/event_manifest.csv documenting per activation: cohort split, calibration sweep use ($T_{\mathrm{det}}=0.20, O \ge 0.50$), isotonic fitting use ($100\text{k}$ development subsample only), pre-frozen classify_biophysical_regime() v0.2 routing usage, operative configuration SHA-256 (6e374d9e76d10d1d2b9f396f7eb907279f0bb7935c7ab746db15c3ff331d53d8), Stage-1 extraction commit (ab9d2ed5), Stage-2 source-vector commit (ed607cc7), and Stage-3/4 verification.
- Documented the four-stage provenance contract in Section 2.1 proving exact equality of pre- and post-refresh EO tensor SHA-256 checksums across all 11 activations.

**Location:** Section 2.1 (lines 62–68), Table 1 (lines 78–94), Supplementary Table S3a (lines 44–60), results/flood_v1.0/event_manifest.csv.

---

**Comment 5: Reference data**

**Reviewer comment:**
Provide CEMS product identifiers, mapping dates, source imagery, model-input dates, and temporal separation. Because CEMS products may use related Sentinel observations, qualify the meaning of "independent reference" and test sensitivity excluding mixed/Sentinel products.

**Response:**
We thank the reviewer for raising this crucial attribution point. Forensic inspection of the bundled CEMS source.dbf and observedEventA dmg_src_id tables revealed that four held-out CEMS products used Copernicus Sentinel-1 or Sentinel-2 imagery (with EMSR517 sharing the exact 2021-07-15 05:50Z Sentinel-1 overpass used as model input), whereas Vietnam EMSR464’s bundled DEL_PRODUCT_r1_RTP01_v1 relied on a COSMO-SkyMed scene acquired on 2020-09-18 (approximately 30 days prior to the October 2020 Sentinel-1 model acquisition).

**Changes made:**
- Created **Supplementary Table S3b** listing exact CEMS product package identifiers, XML mapping/publication dates, official post-event source.dbf sensor(s) and UTC timestamps, manifest reference anchors, model Sentinel-1 inputs, and explicit provenance classifications across all 11 activations.
- Executed CEMS provenance-stratified sensitivity sweeps in scripts/evaluate_held_out_validation.py (Section 3.1b): strictly **non-Sentinel commercial/optical references ($N=4$: EMSR357, EMSR464, EMSR567, EMSR286)** lift Macro AP by $+53.9\%$ ($0.16378$ to $0.25203$) and Pooled AP from $0.08760$ to $0.09688$; **non-Sentinel date-matched ($N=3$: EMSR357, EMSR567, EMSR286)** lifts Macro AP by $+56.7\%$ ($0.20751$ to $0.32508$, Pooled AP $0.16019$ to $0.20130$, precision $26.21\%$); and excluding both the **same-pass Sentinel-1 reference event EMSR517 and the temporally mismatched COSMO-SkyMed reference event EMSR464 ($N=6$)** lifts Macro AP by $+28.5\%$ ($0.24660$ to $0.31686$, Pooled AP $0.16790$ to $0.19697$, precision $23.44\%$), explicitly distinguishing these two separate provenance limitations.
- Rewrote Section 4.3 qualifying "independent reference" status across non-Sentinel vs. Sentinel-derived CEMS products.

**Location:** Section 2.1 (line 75), Section 3.1b (lines 274–278), Section 4.3 (lines 564–568), Supplementary Tables S3b & S5 (lines 63–77, 245–276).

---

**Comment 6: Event-level results**

**Reviewer comment:**
Report flood prevalence (no-skill PR-AUC), PR-AUC, precision, recall, F1, IoU, area bias, unresolved fraction, and confidence intervals for every event, without treating Pakistan as representative. Define precision as NA when no positive prediction is made.

**Response:**
We expanded scripts/evaluate_held_out_validation.py to compute $640\text{ m}$ spatial block-bootstrap $95\%$ CIs ($B=2,000$) for every metric across all 11 activations—retaining exact bootstrap outputs in results/flood_v1.0/bootstrap_results.csv—and rebuilt **Table 2a**, **Table 2b**, and **Supplementary Table S4a** in landscape multi-panel layouts so every point estimate, confusion count, and ordinary-text confidence interval renders without crowding or overlap, while reporting Precision strictly as NA whenever $TP + FP = 0$.

**Changes made:**
- Rebuilt **Table 2a** in landscape orientation divided into **Panel A (Full-domain ranking)** and **Panel B (Resolvable-domain performance)** across all 8 held-out events, Macro/Pooled summaries, and all 3 development events, explicitly noting that favorable Pakistan EMSR629 is a development calibration site rather than representative held-out terrain.
- Rebuilt **Table 2b** into five clean panels separating confusion counts (**Panels A & C**) from classification performance and $640\text{ m}$ block-bootstrap $95\%$ CIs (**Panels B & D**, for both pre-morphology and post-$2 \times 2$-opening outputs) and unresolved abstention accounting (**Panel E**).
- Rebuilt **Supplementary Table S4a** into four clean landscape panels (**Panels A–D**) consolidating all 11 events and summaries.

**Location:** Section 2.6 (line 208), Section 3.1 Table 2a (lines 229–271), Table 2b (lines 284–352), Supplementary Table S4a (lines 80–150), results/flood_v1.0/metrics.csv, results/flood_v1.0/bootstrap_results.csv.

---

**Comment 7: Statistical support**

**Reviewer comment:**
The reported correlation is based on only five aggregated and non-monotonic bins. Provide event-level and within-event analyses, Pearson and Spearman CIs, alternative binning tests, cluster-bootstrap accounting for events, leave-one-event-out results, and semivariogram justification of block size.

**Response:**
We expanded scripts/run_statistical_tests.py to compute all six statistical diagnostics directly from the $9,727,871$-pixel CEMS-assessed tensors, replacing any claim of linear observability correlation with cautious non-linear interpretation bounded by two-stage hierarchical event-cluster intervals, and explicitly explaining in Section 2.6 why $640\text{ m}$ matches dynamic $\Delta\sigma^0_{\mathrm{VV}}$ decorrelation while kilometer-scale static autocorrelation in $O$ ($>2,560\text{ m}$) is addressed via $1,280\text{–}2,560\text{ m}$ block sensitivity (Table 3b) and event-cluster bootstrapping (Table 3c).

**Changes made:**
- Computed **Fisher-$z$ and bootstrap $95\%$ CIs** for cross-event correlations ($N=8$): Full AP ($r = +0.092$, 95% CI $-0.655$ to $+0.748$; $\rho = +0.071$, 95% CI $-0.667$ to $+0.739$) and Resolvable AP ($r = -0.255$, 95% CI $-0.814$ to $+0.548$; $\rho = -0.381$, 95% CI $-0.856$ to $+0.443$).
- Computed **individual within-event $640\text{ m}$ block correlations for all 8 held-out events** (Table 3c): positive within-tile association occurs strictly in steep-terrain or partial-swath tiles (EMSR357 $r=+0.426$, EMSR286 $r=+0.486$, EMSR468 $r=+0.356$, EMSR567 $r=+0.202$), null trends occur in flat basins (EMSR348, EMSR445, EMSR464), and EMSR517 has only $3$ mixed flood blocks.
- Implemented **Two-Stage Hierarchical Event-Cluster Bootstrapping** ($N=8$ events first $\to 640\text{ m}$ blocks second, $B=2,000$): Macro $\Delta\mathrm{AP}$ CI stays strictly positive ($+0.0157$ to $+0.1297$, $P>0 = 1.000$), whereas Pooled $\Delta\mathrm{AP}$ spans zero ($-0.0027$ to $+0.0819$, $P>0 = 0.9235$).
- Added **Leave-One-Event-Out (LOEO, N = 7) sensitivity** (Macro gain +13.29% to +39.86%; Pooled gain +3.52% to +22.10%), **tertiles/quartiles/deciles binning** in rebuilt three-panel **Supplementary Table S4b** (reporting exact unrounded decile Spearman correlations between bin midpoint and PR-AUC, ρ = +0.5030, p = 0.1383, and Normalized Skill Ratio, ρ = −0.1879, p = 0.6032), **multi-scale 640–2,560 m block sensitivity** (Table 3b), and **Matheron semivariogram justification** (90.29% of SAR Δσ⁰_VV sill reached at 640 m).

**Location:** Section 2.6 (lines 207–216), Section 3.2 Tables 3, 3b, & 3c (lines 359–405), Section 4.1 (line 554), Supplementary Table S4b (lines 153–201).

---

**Comment 8: Potential circularity between evidence fusion and observability**

**Reviewer comment:**
Several variables appear in the flood score, observability index, routing, and resolvable domain. Provide a dependency diagram/table and component-level ablation experiments to demonstrate observability adds value rather than reproducing predefined exclusions.

**Response:**
We thank the reviewer for highlighting the possibility of shared physical dependencies between the evidence-fusion and observability components. We have expanded the dependency analysis and clarified the distinction between direct evidence-fusion inputs, regime-routing variables, and observability-specific descriptors across three explicit categories in **Table 1b**, executed an additional fixed-regime unrouted ($C = 0$) ablation removing regime-router dependencies, and completed full stratified Cochran–Mantel–Haenszel and Benjamini–Hochberg event-level partial-correlation tests in **Table 4e**. We have also qualified the interpretation of the disjoint-component and unrouted experiments as evidence of **partial non-circularity** rather than complete statistical independence.

**Changes made:**
- Classified every pipeline variable in **Section 2.5 ("Physical Variable Sharing and Partial Non-Circularity") and Table 1b** into three categories: (1) directly shared between evidence fusion and observability ($\theta$, $f_{\mathrm{perm}}$, coastal $h$), (2) used in observability without directly entering global fusion, although used in regime routing or auxiliary masks ($\Delta h_{50\mathrm{m}}$ via scene relief $P_{90}-P_{10}$; $d_{\mathrm{valley}}$ whose valley mask $V$ references $\theta$ and $f_{\mathrm{perm}}$), and (3) exclusive to observability as a binary abstention gate ($D_{\mathrm{validity}}$), while $M_{\mathrm{ref\text{-}valid}}$ derives solely from external CEMS analyst boundaries.
- Added **unrouted fixed-regime ($C = 0$) sensitivity experiments** in **Table 4c** (scripts/run_added_value_and_circularity_tests.py): holding regime assignments fixed to the unrouted Global Baseline ($C = 0$) yields $0.25866$ Macro AP ($0.13339$ Pooled AP) under $O_{\mathrm{exclusive}} = G_{\mathrm{geom}} \cdot S_{\mathrm{scale}} \cdot D_{\mathrm{validity}}$ and $0.26250$ Macro AP ($0.13430$ Pooled AP) under $G_{\mathrm{geom}} \cdot D_{\mathrm{validity}}$ (vs. $0.20437$ full / $0.20596$ random), interpreted cautiously as partial non-circularity.
- Rebuilt **Table 4e (Panels A–C)** and added **Supplementary Table S4c** (plus standalone machine-readable results/flood_v1.0/table_4e_32_strata_2x2.csv) reporting all 32 disjoint Event × Candidate-score 2 × 2 contingency tables (N = 792,620 predicted-positive pixels): Σ a_i d_i / n_i = 6,558.8889, Σ b_i c_i / n_i = 3,330.5908, OR_MH = 1.9693 (1.969 at 3 d.p.), analytical Robins–Breslow–Greenland 95% CI (1.9093 to 2.0311), Cochran–Mantel–Haenszel χ²_CMH = 1,879.42 (df = 1, p < 1e-99), 640 m block-bootstrap 95% CI (1.4890 to 2.5449, p < 0.001), and hierarchical event-cluster 95% CI (1.0815 to 3.6455). We also explicitly explain the cross-event composition (Simpson-type) reversal between the unadjusted marginal precision (16.38% resolvable vs. 17.31% unresolvable; marginal OR = 0.9358—confounded because temporally mismatched low-precision EMSR464 contributes 32.2% of resolvable detections vs. 9.1% of unresolvable detections while high-prevalence EMSR567 contributes 59.7% of unresolvable flood pixels) and the stratified odds ratios (2.2971 event-stratified; 1.9693 across all 32 Event × Score strata). For event-level partial correlations conditioning binary FP via quadratic binomial logistic regression inside 640 m block-cluster bootstrapping (B = 2,000) with Benjamini–Hochberg FDR correction across all eight tests, **four of the seven inferentially evaluable events** (EMSR348, EMSR357, EMSR445, EMSR567; BH q < 0.05) show significant negative O–FP correlations, three (EMSR468, EMSR464, EMSR286) are null, and EMSR517 (3 mixed blocks out of 229) is explicitly excluded from inferential claims.

**Location:** Section 2.5 ("Physical Variable Sharing and Partial Non-Circularity", lines 182–203; Table 1b, lines 188–200), Section 3.3 Tables 4c & 4e and Simpson-reversal analysis (lines 438–501), Section 4.1 (line 553), Supplementary Table S4c (lines 204–242), and results/flood_v1.0/table_4e_32_strata_2x2.csv.

---

**Comment 9: Independent validation of event tracking**

**Reviewer comment:**
Replay completion, track maintenance, and duplicate-alert suppression demonstrate software behavior, not flood-detection or tracking accuracy. Evaluate track precision/recall, fragmentation, merge, missed events, false tracks, duplicate alerts, and alert delay, or narrow claims without inventing tracking metrics.

**Response:**
We agree that software-level replay and alert-lifecycle tests do not establish independent event-tracking accuracy. Accordingly, we narrowed the primary scientific scope of the study to single-epoch inundation mapping feasibility, explicitly separated software execution telemetry from external trajectory evaluation in **Section 3.5 and Table 6**, and added an unseen 36-day same-orbit external **failure-mode stress test** on Lake Kyoga, Uganda (**EMSR446 AOI01**: `DEL_MONIT01` 2020-07-27, `DEL_MONIT02` 2020-08-08, `DEL_MONIT07` 2020-09-01; Sentinel-1B Orbit 50 descending, label-blind `areaOfInterestA` centroid `(484360, 146950)` EPSG:32636). Rather than claiming operational tracker validation, this unseen stress test transparently demonstrates why multi-epoch object tracking collapses (`IDF1 = 0.0041–0.0150`, `Track Recall = 3.33%–13.33%`, `Track Precision = 0.00%–0.53%`) over emergent wetland vegetation—even after replacing the flood-contaminated 12-day rolling baseline with a dry-season `2019-05-10` baseline (which doubles pixel precision to `18.96%–38.85%` but leaves C-band pixel recall at `7.45%–10.26%`)—highlighting the need for L-band SAR or optical-dominant wetland fusion in future work.

**Changes made:**
- Structured **Section 3.5, Table 6, and Supplementary Table S7** to separate (A) verified software execution, fault-handling, and synthetic tracker-lifecycle telemetry (3/3 Pakistan replay passes at 67.4 s, 6/6 synthetic alert-state transitions, 7/7 blackout holds, 7/7 synthetic tracker-lifecycle scenarios) from (B) the unseen `EMSR446 AOI01` single-basin wetland failure-mode stress test (with 4-way rolling-12d vs. dry-season-2019 and fused vs. SAR-only sensitivity), while explicitly leaving multi-basin open-water tracking, duplicate-alert rate, and onset alert delay as **Not Evaluated** (future work).

**Location:** Section 3.5 (lines 525–545), Table 6 (lines 531–545), and Section 5 Conclusion 4 (line 582).

---

**Comment 10: Reproducibility and data availability**

**Reviewer comment:**
Provide event manifests, configuration files, prediction and reference masks, observability rasters, processing logs, software-environment details, and scripts for reproducing every result. Publish archival dataset and software records rather than leaving DOIs reserved, and reframe the manuscript as a feasibility assessment.

**Response:**
We have expanded and verified the repository reproducibility records by archiving the exact software code, frozen operative configuration, tabular event manifests, 32-stratum Mantel–Haenszel contingency tables, analytical scripts, cross-platform locked dependency manifests, cryptographic SHA-256 checksums, and statistical outputs under the publicly accessible versioned Git tag v2.3.1-publication ([https://github.com/shubham-exe-web/earth-one/tree/v2.3.1-publication](https://github.com/shubham-exe-web/earth-one/tree/v2.3.1-publication)). The supplementary information provides acquisition, reference-provenance, contingency-stratum, and preprocessing details across multi-panel landscape tables. All unpublished reserved placeholder DOIs have been removed from the manuscript, and the installation instructions in Code Availability and REPRODUCE.md have been aligned identically.

**Changes made:**
- Generated and archived complete machine-readable reproducibility files via scripts/export_reproducibility_package.py under versioned Git tag v2.3.1-publication ([https://github.com/shubham-exe-web/earth-one/tree/v2.3.1-publication](https://github.com/shubham-exe-web/earth-one/tree/v2.3.1-publication)): requirements-lock.txt, environment.yml, ENVIRONMENT_PUBLICATION.txt, REPRODUCE.md, configs/flood/v2.3_operative_utm10m/operative_config.json, results/flood_v1.0/event_manifest.csv, results/flood_v1.0/metrics.csv, results/flood_v1.0/bootstrap_results.csv, results/flood_v1.0/table_4e_32_strata_2x2.csv, and SHA256SUMS.txt (verifying all rasters, vectors, configs, JSONs, CSVs, and scripts).
- Removed unpublished/reserved Zenodo placeholder DOIs and aligned Code Availability and REPRODUCE.md to reference the live versioned Git tag v2.3.1-publication and unified installation workflow (pip install -r requirements-lock.txt followed by pip install -e .).

**Location:** Data Availability (lines 644–645), Code Availability (lines 647–668), REPRODUCE.md, SHA256SUMS.txt, and Supplementary Tables S2–S6 (lines 32–288).

---

## Minor Comments

**Minor Comment 1: Correct the duplicated Section 2.5.**
**Response & Changes made:** Verified sequential heading numbering throughout Section 2 (Sections 2.1 through 2.6, with zero duplicate section numbers). **Location:** Sections 2.1–2.6 (lines 47–216).

**Minor Comment 2: Define all abbreviations at first use.**
**Response & Changes made:** Defined SAR, DEM, CEMS, PR-AUC, AP, IoU, NDWI, MNDWI, ERA5, STAC, UTM, RTC, SCL, JRC GSW, LOCO, LOEO, CMH, RBG, BH, CI, and TP/FP/FN/TN at first use. **Location:** Abstract & Sections 1–3.

**Minor Comment 3: Use consistent terminology for the model and operational system.**
**Response & Changes made:** Standardized terminology to **Earth One Flood (EO1-Flood)**, **Candidate Score ($S_{\mathrm{cand}}$)**, **Continuous Observability Index ($O$)**, and **Resolvable / Unresolved** across all sections and tables. **Location:** Sections 1–5.

**Minor Comment 4: Document Sentinel-1 and Sentinel-2 preprocessing workflows.**
**Response & Changes made:** Documented linear-power positivity checks ($\sigma^0_{\mathrm{linear}} > 0$) before dB conversion, strict same-orbit/pass repeat-pair rules ($5.5\text{–}24.5\text{ d}$), causal $0\text{–}8\text{ d}$ Sentinel-2 selection, and SCL clear-class gating ($\{4,5,6\}$) in Section 2.2 and Supplementary Table S2. **Location:** Section 2.2 (lines 98–104), Supplementary Table S2 (lines 32–41).

**Minor Comment 5: Explain co-registration and resampling across all input datasets.**
**Response & Changes made:** Detailed bilinear vs. nearest-neighbor resampling rules, integer-snapped $1536 \times 1536$ $10.0\text{ m}$ metric UTM alignment (EPSG:32618–EPSG:32756), and categorical mask rules in Section 2.2 and Supplementary Table S2. **Location:** Section 2.2 (lines 98–104), Supplementary Table S2 (lines 32–41).

**Minor Comment 6: Define pre-event baseline and flood-peak reference periods.**
**Response & Changes made:** Explicitly separated pre-event Sentinel-1 repeat baselines ($5.5\text{–}24.5\text{ d}$ prior) and 1991–2020 daily-aligned rainfall baselines from post-event Sentinel-1/Sentinel-2 flood-peak windows and CEMS reference image dates in Section 2.1, Section 4.3, Supplementary Table S3b, and two-panel Supplementary Table S5. **Location:** Section 2.1 (line 73), Supplementary Tables S3b & S5 (lines 63–77, 245–276).

**Minor Comment 7: Clarify the three-, five-, and seven-event cohorts.**
**Response & Changes made:** Standardized definitions for the $N=3$ development cohort, $N=8$ held-out pool, $N=5$ Modern (2020–2022) and $N=3$ Historical (2018–2019) chronological splits, temporal sensitivity subsets ($N=4$ $\le 24\text{ h}$, $N=5$ $\le 48\text{ h}$, $N=7$ $\le 72\text{ h}$), and CEMS provenance subsets ($N=4, 3, 6$). **Location:** Section 3.1b (lines 274–278), Table 5 (lines 513–519), Supplementary Table S3a.

**Minor Comment 8: Report confusion-matrix counts for each event and observability bin.**
**Response & Changes made:** Reported complete pre-morphology and post-$2 \times 2$-opening confusion counts ($TP, FP, FN_{\mathrm{res}}, TN_{\mathrm{res}}$) plus $FN_{\mathrm{unres}}, TN_{\mathrm{unres}}$ in Table 2b (Panels A, C, E) and Supplementary Table S4a (Panel B), per-bin $TP, FP$ counts in Table 3, and the complete 40-row **Event × Observability-bin confusion table (`TP, FP, FN, TN, Valid Pixels, Precision`)** across all 8 held-out events × 5 observability bins in **Supplementary Table S4d**. **Location:** Table 2b (lines 284–352), Table 3 (lines 360–371), Supplementary Table S4a (lines 99–113), Supplementary Table S4d.

**Minor Comment 9: Report precision as undefined when no positive prediction is made.**
**Response & Changes made:** Enforced NA precision whenever $TP + FP = 0$ in scripts/evaluate_held_out_validation.py, Section 2.6, and Supplementary Tables S4a–S4b, and verified exact Decile Bin 1 counts ($TP = 0, FP = 22$, yielding $0.00\%$ precision). **Location:** Section 2.6 (line 208), Supplementary Tables S4a & S4b (lines 150, 201).

**Minor Comment 10: Verify equations, citations, DOI links, numerical results, and supplementary records.**
**Response & Changes made:** Rebuilt scripts/compile_pageoph_package.py with landscape table sections ($9.80\text{ in}$ printable width, $9.0\text{–}10.0\text{ pt}$ readable fonts, repeated headers, ordinary-text confidence intervals and operators, zero embedded equation boxes in narrow cells, and zero corrupted symbols), verified all 20 APA 7 References and DOIs, and rebuilt Supplementary Tables S1–S6 (checking every operator in Table S6 directly against operative_config.json and classify_biophysical_regime()). **Location:** Entire manuscript & SUPPLEMENTARY_INFORMATION_PAGEOPH.docx.

**Minor Comment 11: Remove repetitive and promotional wording.**
**Response & Changes made:** Removed promotional terms ("autonomous", "safe", unqualified "independent", "defendable") across the Title, Abstract, Sections 3.5, 4.3, and 5, replacing them with measured empirical descriptions and qualified provenance statements. **Location:** Title, Abstract, Sections 3.5, 4.3, and 5.

---

Sincerely,  
**Shubham Sharma** *(Sole & Corresponding Author)*  
School of Studies in Environmental Science, Pt. Ravishankar Shukla University, Raipur, India  
Email: ss677997@gmail.com
