# Point-by-Point Response to Editor and Reviewer 1

**Manuscript Title:** Observability-Aware Satellite Flood Inundation Mapping: Feasibility Assessment of Multi-Modal Evidence Fusion, Physical Ambiguity, and Abstention Across Multi-Continent Regimes  
*(Formerly: "Earth One Flood: Autonomous Multimodal Flood Detection with Physics-Gated Evidence Fusion and Observability-Aware Uncertainty")*  
**Author:** Shubham Sharma (Sole Author)  
**Journal:** *Pure and Applied Geophysics* (Springer Nature)  
**Tracking Number / Decision:** Revise and Resubmit (Major Revision)  

---

# Response to Reviewer 1

We thank Reviewer 1 and the Editorial Board for a rigorous, constructive methodological review. Rather than performing superficial text edits, we treated this revision as a complete empirical validation and reproducibility overhaul across $1536 \times 1536$ ($10.0\text{ m}$ metric UTM) Earth observation stacks masked strictly inside the Copernicus EMS assessed domain ($M_{\mathrm{ref\text{-}valid}} = M_{\mathrm{AOI}} \cap M_{\mathrm{ImageFootprint}} \cap \neg M_{\mathrm{NotAnalysed}}$, yielding $9,727,871$ held-out pixels and excluding $9,146,497$ unanalyzed pixels). Below we respond point-by-point to all 10 Major Comments and all 11 Minor Comments using verified repository metrics and exact section, table, figure, and source-line references.

---

## Major Comments

**Comment 1: Scientific contribution**

**Reviewer comment:**
The manuscript combines flood detection, observability assessment, abstention, regime routing, and event tracking without clearly identifying its primary contribution. Please state one testable hypothesis and clarify whether the study validates an observability model or presents an engineering framework for abstention. The title, abstract, and conclusions must reflect this distinction.

**Response:**
We thank the reviewer for identifying this critical framing issue. We have reframed the entire study cleanly as an **observability-aware selective flood-mapping feasibility assessment** validating whether physical observability gating provides an objective selective-mapping and false-alarm-suppression filter across diverse landscapes, explicitly separated from unvalidated engineering pipeline telemetry.

**Changes made:**
- Revised the manuscript title to explicitly frame the study as a "Feasibility Assessment of Multi-Modal Evidence Fusion, Physical Ambiguity, and Abstention Across Multi-Continent Regimes".
- Condensed and refocused the Abstract ($231$ words) around testing selective mapping ($O \ge 0.50$) and abstention ($O < 0.50 \implies \mathrm{UNRESOLVED}$) without post-hoc overfitting.
- Formulated **one explicit testable scientific hypothesis** in Section 1 distinguishing physical observability evaluation from software telemetry, and aligned Section 5 conclusions to strictly reflect verified feasibility results while demoting multi-epoch trajectory tracking to unvalidated software telemetry.

**Location:** Title (line 1), Abstract (lines 12–16), Section 1 "The Present Study & Testable Hypothesis" (lines 35–42), Section 3.5 (lines 425–442), Section 5 (lines 474–480).

---

**Comment 2: Added value of observability**

**Reviewer comment:**
Restricting evaluation to $O \ge 0.50$ yields modest improvements and low overall operational scores. Compare the observability index with valid-data masks, SAR geometry, terrain slope, permanent water, cloud coverage, model confidence, and random retention at equal coverage. Risk–coverage curves are required.

**Response:**
We agree that observability must demonstrate added value strictly at identical pixel coverage. In addition to risk–coverage curves across $9,727,871$ held-out pixels (Fig. 5), we executed a complete twelve-way matched-coverage experiment ($48.69\%$ per-event coverage, $4,736,281$ pixels) in scripts/run_loco_ablation.py and scripts/evaluate_held_out_validation.py comparing $O \ge 0.50$ directly against random retention, Sentinel-2 cloud coverage, model decision-margin confidence ($\lvert S_{\mathrm{cand}} - 0.20\rvert$), candidate score ranking, single physical factors ($G_{\mathrm{geom}}, T_{\mathrm{terrain}}, W_{\mathrm{water}}, S_{\mathrm{scale}}, D_{\mathrm{validity}}$), and Otsu controls.

**Changes made:**
- Added **Candidate + Cloud-Coverage Control** ($48.69\%$ coverage prioritizing Sentinel-2 clear-sky opt_valid_mask): yields Macro AP $0.19420$ (worse than $0.20766$ random retention), Pooled AP $0.11012$, and Precision $15.09\%$ vs. $O_{\mathrm{full}}$ ($0.25929$ Macro / $0.12326$ Pooled / $16.38\%$ Precision), because cloud cover is orthogonal to mountain radar blind spots while penalizing cloudy SAR flood cores.
- Added **Candidate + Model Confidence ($\lvert S - 0.20\rvert$)** ($48.69\%$ coverage): elevates Macro AP to $0.30804$ by retaining extreme background/flood margins, **but collapses Pooled AP to $0.09385$** ($-23.9\%$ below full-domain Mode B $0.10999$), with Precision $15.59\%$ and Area Bias $2.83\times$ (worse than $O_{\mathrm{full}}$ Precision $16.38\%$ and Bias $2.75\times$).
- Quantified all single-factor and Otsu equal-coverage controls side-by-side: $O_{\mathrm{full}}$ simultaneously maintains $+27.7\%$ Macro AP and $+12.1\%$ Pooled AP gains while cutting false alarms by $77.9\%$ vs. unconstrained Otsu ($2,803,199 \to 618,138$ pre-morph FP; $490,399$ post-opening) and $57.9\%\text{–}68.9\%$ vs. matched Otsu controls ($1,466,639\text{–}1,988,284$ FP).

**Location:** Section 3.3, Table 4a (lines 349–356), Table 4b (lines 358–372), Fig. 5 (lines 405–408), Section 4.1 (line 449).

---

**Comment 3: Method definition and multiplicative formulation**

**Reviewer comment:**
The evidence-fusion equation and its components are not reproducibly defined. Provide every formula, range, input, preprocessing step, resolution, missing-data rule, parameter-selection method, and mathematical justification for multiplicative gating and zero suppression. Test alternative formulations.

**Response:**
We expanded both Section 2.3 and Supplementary Table S1 to provide full reproducibility of every sub-component and executed dynamic formulation experiments comparing multiplicative soft-AND gating against additive linear blending, unweighted geometric mean (at raw $T_{\mathrm{det}}=0.20$ and rescaled $0.6687$), weighted geometric mean, and minimum T-norm across all $9,727,871$ held-out pixels via scripts/run_added_value_and_circularity_tests.py.

**Changes made:**
- Added subsection "Mathematical Justification of Multiplicative Physical Gating and Parameter Selection" in Section 2.3 formally defining multiplication as a product T-norm soft **AND** and explicitly separating (1) **physically implausible zeros** ($M_{\mathrm{terrain}}=0$ on slopes $> \theta_{\mathrm{cut}}$, $M_{\mathrm{novelty}}=0$ on permanent rivers), (2) **invalid-telemetry zeros** ($D_{\mathrm{validity}}=0 \implies O=0 \implies \mathrm{UNRESOLVED}$), and (3) **neutral fallbacks** (JRC missing $\to 1.0$, single-sensor SAR/S2 fallback without penalty, dry rainfall floor $M_{\mathrm{rain}} \ge 0.715$).
- Added **Table 4d** comparing formulations empirically: Additive Mode A produces $7,976,907$ FPs ($21.99\times$ bias, $4.13\%$ prec.); Unweighted Geometric Mean $S_{\mathrm{cand}}^{1/4}$ at $T_{\mathrm{det}}=0.20$ inflates FPs to $2,982,845$ ($8.63\times$ bias, since $0.20^4 = 0.0016$); Weighted Geometric Mean ($0.60/0.20/0.10/0.10$) inflates FPs to $1,744,466$ ($5.21\times$); Minimum T-Norm produces $875,695$ FPs ($2.79\times$); whereas Multiplicative Mode B achieves the lowest unconstrained false-positive count ($662,317$, $2.10\times$) and with $O \ge 0.50$ lifts Macro AP to $0.25929$ and Pooled AP to $0.12326$ ($618,138$ FPs).
- Rebuilt Supplementary Table S1 with explicit 7-column coverage including Parameter Selection Method.

**Location:** Section 2.3 (lines 107–146), Section 3.3 Table 4d (lines 386–395), Supplementary Table S1 (lines 11–27).

---

**Comment 4: Independent validation**

**Reviewer comment:**
Provide a cohort table identifying every event used for development, calibration, threshold selection, and final testing. State when all thresholds and routing rules were fixed and provide the corresponding software version.

**Response:**
We added explicit cohort governance documentation and configuration/commit freezing verification separating the three development calibration sites (EMSR439, EMSR629, EMSR548) from all eight unseen held-out test activations evaluated zero-shot.

**Changes made:**
- Added **Supplementary Table S3a** documenting per event: exact cohort split, calibration sweep use ($T_{\mathrm{det}}=0.20, O \ge 0.50$), isotonic fitting use ($100\text{k}$ development subsample only), pre-frozen regime_router v0.2 rule usage, operative configuration SHA-256 (6e374d9e76d10d1d2b9f396f7eb907279f0bb7935c7ab746db15c3ff331d53d8), Stage-1 extraction commit (ab9d2ed5), Stage-2 source-vector commit (ed607cc7), and Stage-3/4 verification.
- Documented the four-stage provenance architecture in Section 2.1 proving that eo_tensor_sha256_before == eo_tensor_sha256_after remained identical before and after reference-mask refreshes across all 11 activations.

**Location:** Section 2.1 (lines 62–68), Table 1 (lines 77–92), Supplementary Table S3a (lines 43–59).

---

**Comment 5: Reference data**

**Reviewer comment:**
Provide CEMS product identifiers, mapping dates, source imagery, model-input dates, and temporal separation. Because CEMS products may use related Sentinel observations, qualify the meaning of "independent reference" and test sensitivity excluding mixed/Sentinel products.

**Response:**
We thank the reviewer for catching this critical attribution point. Direct forensic auditing of the bundled CEMS *source*.dbf and observedEventA dmg_src_id tables revealed that earlier metadata summaries overstated optical independence: four held-out CEMS products actually used Copernicus Sentinel-1 or Sentinel-2 imagery (EMSR517 sharing the exact 2021-07-15 05:50Z Sentinel-1 overpass), and Vietnam EMSR464’s bundled DEL_PRODUCT_r1_RTP01_v1 referenced a September 18, 2020 COSMO-SkyMed scene (Storm Noul) 30 days prior to the October 18 model S1 acquisition.

**Changes made:**
- Created **Supplementary Table S3b** listing exact CEMS product package identifiers, XML mapping/publication dates, official post-event source.dbf sensor(s) and acquisition timestamps, manifest reference anchors, model Sentinel-1/Sentinel-2 dates, and explicit Sentinel-independence flags across all 11 activations.
- Executed CEMS provenance-stratified sensitivity analyses in scripts/evaluate_held_out_validation.py (Section 3.1b): strictly **non-Sentinel commercial/optical references ($N=4$: EMSR357, EMSR464, EMSR567, EMSR286)** still gain $+53.9\%$ Macro AP ($0.16378 \to 0.25203$) and Pooled AP $0.08760 \to 0.09688$; **non-Sentinel date-matched ($N=3$, excluding EMSR464)** gains $+56.7\%$ Macro AP ($0.20751 \to 0.32508$, Pooled AP $0.16019 \to 0.20130$, Prec $26.21\%$); and **excluding both same-pass EMSR517 and EMSR464 ($N=6$)** gains $+28.5\%$ Macro AP ($0.24660 \to 0.31686$, Pooled AP $0.16790 \to 0.19697$).
- Rewrote Section 4.3 explicitly qualifying "independent reference" status across non-Sentinel vs. Sentinel-derived CEMS products and transparently disclosing the EMSR517 and EMSR464 findings.

**Location:** Section 2.1 (lines 70–76), Section 3.1b (lines 243–248), Section 4.3 (lines 457–468), Supplementary Tables S3b & S5 (lines 62–76, 125–138).

---

**Comment 6: Event-level results**

**Reviewer comment:**
Report flood prevalence (no-skill PR-AUC), PR-AUC, precision, recall, F1, IoU, area bias, unresolved fraction, and confidence intervals for every event, without treating Pakistan as representative. Define precision as NA when no positive prediction is made.

**Response:**
We expanded scripts/evaluate_held_out_validation.py to compute $640\text{ m}$ spatial block-bootstrap $95\%$ CIs ($B=2,000$) for **every individual metric on every event**—including no-skill prevalence, Full PR-AUC, Resolvable PR-AUC, $\Delta\mathrm{AP}$, Unresolved Fraction, and both Pre-Morphology and Post-Morphology Precision, Recall, $F_1$, IoU, and Area Bias (predicted-to-reference extent ratio alongside relative area difference $\Delta A / A_{\mathrm{ref}}$)—while reporting Precision strictly as NA whenever $TP + FP = 0$.

**Changes made:**
- Upgraded **Table 2a** and **Table 2b (Panels A–C)** to report full event-level point estimates, raw confusion counts ($TP, FP, FN_{\mathrm{res}}, TN_{\mathrm{res}}, FN_{\mathrm{unres}}, TN_{\mathrm{unres}}$), and $95\%$ spatial block-bootstrap CIs across all 8 held-out activations, and explicitly noted in Table 2a footnotes that favorable Pakistan EMSR629 is solely a development calibration event rather than representative held-out terrain.
- Added **Supplementary Table S4a** consolidating every requested metric, CI, and development reference row in one self-contained table.

**Location:** Section 2.6 (line 201), Section 3.1 Table 2a (lines 221–241), Table 2b (lines 252–294), Supplementary Table S4a (lines 79–97).

---

**Comment 7: Statistical support**

**Reviewer comment:**
The reported correlation is based on only five aggregated and non-monotonic bins. Provide event-level and within-event analyses, Pearson and Spearman CIs, alternative binning tests, cluster-bootstrap accounting for events, leave-one-event-out results, and semivariogram justification of block size.

**Response:**
We expanded scripts/run_statistical_tests.py to compute all six statistical diagnostics directly from the $9,727,871$-pixel CEMS-assessed tensors, replacing any claim of linear correlation with a cautious, explicit non-linear interpretation supported by hierarchical event-cluster intervals.

**Changes made:**
- Computed **Fisher-$z$ and bootstrap $95\%$ CIs** for cross-event correlations ($N=8$): Full AP ($r = +0.092$ [$-0.655, +0.748$], $\rho = +0.071$ [$-0.667, +0.739$]) and Resolvable AP ($r = -0.255$ [$-0.814, +0.548$], $\rho = -0.381$ [$-0.856, +0.443$]).
- Computed **separate within-event $640\text{ m}$ block correlations for all 8 held-out events individually** (Table 3c): significant positive within-tile association appears strictly in steep-terrain or swath-edge tiles (EMSR357 $r=+0.426$, EMSR286 $r=+0.486$, EMSR468 $r=+0.356$, EMSR567 $r=+0.202$), whereas flat basins show null trends (EMSR348, EMSR445, EMSR464) and EMSR517 has only $n_{\mathrm{mixed}} = 3$ blocks.
- Implemented **Two-Stage Hierarchical Event-Cluster Bootstrapping** (Stage 1: sample 8 events with replacement; Stage 2: sample $640\text{ m}$ blocks within events, $B=2,000$): Macro $\Delta\mathrm{AP}$ CI stays strictly positive ($[+0.01566, +0.12974]$, $P>0 = 1.000$), whereas Pooled $\Delta\mathrm{AP}$ spans zero ($[-0.00273, +0.08191]$, $P>0 = 0.9235$), openly highlighting cross-event sample-size constraints ($N=8$).
- Added **Leave-One-Event-Out (LOEO, $N=7$) sensitivity** (Macro gain $+13.29\%\text{ to }+39.86\%$, Pooled gain $+3.52\%\text{ to }+22.10\%$), **tertiles/quartiles/deciles binning** (Supplementary Table S4b), **multi-scale $640\text{–}2,560\text{ m}$ block sensitivity** (Table 3b), and **Matheron semivariogram justification** ($90.29\%$ of SAR $\Delta\sigma^0_{\mathrm{VV}}$ sill reached at $640\text{ m}$, vs. $>2,560\text{ m}$ for $O$).

**Location:** Section 2.6 (lines 200–209), Section 3.2 Tables 3–3c (lines 300–345), Section 4.1 (line 451), Supplementary Table S4b (lines 100–122).

---

**Comment 8: Potential circularity**

**Reviewer comment:**
Several variables appear in the flood score, observability index, routing, and resolvable domain. Provide a dependency diagram/table and component-level ablation experiments to demonstrate observability adds value rather than reproducing predefined exclusions.

**Response:**
We added a complete input-variable dependency table separating shared variables from observability-exclusive variables and conducted both a disjoint-component ablation and a candidate-score-stratified conditional error analysis.

**Changes made:**
- Added **Table 1b (Section 2.5)** mapping every input variable across $S_{\mathrm{cand}}$, Regime Routing, $O$, and $M_{\mathrm{ref\text{-}valid}}$, identifying four inputs entering $O$ without entering $S_{\mathrm{cand}}$: $\Delta h_{50\mathrm{m}}$ ($G_{\mathrm{geom}}$), valley inradius $d_{\mathrm{valley}}$ ($S_{\mathrm{scale}}$), coastal elevation $h \le 2.5\text{ m}$ ($W_{\mathrm{water}}$), and binary telemetry flags ($D_{\mathrm{SAR}}, D_{\mathrm{opt}}$).
- Added **Disjoint Exclusive Observability ($O_{\mathrm{exclusive}} = G_{\mathrm{geom}} \cdot S_{\mathrm{scale}} \cdot D_{\mathrm{validity}}$)** excluding BOTH slope $T_{\mathrm{terrain}}$ and water $W_{\mathrm{water}}$ in **Table 4c**: at identical $48.69\%$ coverage, $O_{\mathrm{exclusive}}$ achieves $0.25634$ Macro AP ($+0.04868$ over $0.20766$ random retention) and $0.12781$ Pooled AP.
- Executed a **Score-Stratified Conditional Circularity Control (Table 4e)** across all $792,620$ predicted-positive pixels ($S_{\mathrm{cand}} \ge 0.20$): controlling jointly for Event ID and $S_{\mathrm{cand}}$ score stratum gives a Mantel–Haenszel odds ratio $\mathrm{OR}_{\mathrm{MH}} = 1.969$ (higher true-flood odds in $O \ge 0.50$), with significant negative within-event $O$–FP partial correlation in 5 of 8 events ($p \le 10^{-60}$).

**Location:** Section 2.5 Table 1b (lines 180–196), Section 3.3 Tables 4c & 4e (lines 374–404), Section 4.1 (line 450).

---

**Comment 9: Operational claims**

**Reviewer comment:**
Replay completion, track maintenance, and duplicate-alert suppression demonstrate software behavior, not flood-detection or tracking accuracy. Evaluate track precision/recall, fragmentation, merge, missed events, false tracks, duplicate alerts, and alert delay, or narrow claims without inventing tracking metrics.

**Response:**
Because the Copernicus EMS validation cohort consists of single-epoch peak-delineation snapshots rather than multi-epoch labeled inundation trajectories, external tracking metrics cannot be evaluated empirically without inventing labels. We therefore eliminated all unsupported operational-tracking claims, corrected earlier wording referencing "11/11 tracks", and added a strict two-part separation table in Section 3.5.

**Changes made:**
- Replaced Section 3.5 with **Table 6** separating (A) **Verified Software & Fault-Resilience Telemetry** ($3/3$ Pakistan replay epochs at $67.4\text{ s}$ compute latency, $6/6$ synthetic alert lifecycle transitions with $0.0\%$ hysteresis duplicates, $7/7$ blackout fault holds, $245$ unlabeled algorithmic links) from (B) **External Multi-Epoch Event-Tracking Validation**, explicitly reporting Track Precision, Track Recall, Fragmentation Rate, Merge Rate, Missed-Event Rate, False-Track Rate, True Duplicate-Alert Rate, and True Alert Delay as **Not Evaluated (NA)** and stating explicitly that trajectory tracking accuracy has not been independently validated.

**Location:** Section 3.5 Table 6 (lines 425–442), Section 5 Conclusion 4 (line 480).

---

**Comment 10: Reproducibility and scope**

**Reviewer comment:**
Provide event manifests, configuration files, prediction and reference masks, observability rasters, processing logs, software-environment details, and scripts for reproducing every result. Publish archival dataset and software records rather than leaving DOIs reserved, and reframe the manuscript as a feasibility assessment.

**Response:**
We have assembled the complete end-to-end reproducibility archive publicly on GitHub under release tag v2.3.1-publication, added a pinned software environment lock file (ENVIRONMENT_PUBLICATION.txt), reframed the entire manuscript strictly as a feasibility study, and explicitly stated the pre-publication archival status of the Zenodo DOIs.

**Changes made:**
- Exported complete package-pin and runtime provenance (ENVIRONMENT_PUBLICATION.txt, Python 3.13, exact package versions), alongside all 11 benchmark .npz stacks (candidate_score, obs_full, factor arrays, tri_state, ref_mask, ref_valid_mask), operative_config.json, four-stage extraction manifests with pre/post eo_tensor_sha256 verification, bundled CEMS vectors, and reproduction scripts under GitHub release tag v2.3.1-publication.
- Kept Zenodo DOIs 10.5281/zenodo.22079753 and 10.5281/zenodo.22079754 transparently documented solely in Data Availability as reserved pre-publication deposits rather than published citations, pending final archival minting upon journal acceptance.

**Location:** Title & Abstract (lines 1, 12–16), Data & Code Availability (lines 541–563), ENVIRONMENT_PUBLICATION.txt.

---

## Minor Comments

**Minor Comment 1: Correct the duplicated Section 2.5.**
**Reviewer comment:** Correct the duplicated Section 2.5.
**Response & Changes made:** Verified sequential heading hierarchy throughout Section 2 (Sections 2.1 through 2.6, with zero duplicate section numbers). **Location:** Sections 2.1–2.6 (lines 47–209).

**Minor Comment 2: Define all abbreviations at first use.**
**Reviewer comment:** Define all abbreviations at first use.
**Response & Changes made:** Defined SAR, DEM, CEMS, PR-AUC, AP, IoU, NDWI, MNDWI, ERA5, STAC, UTM, RTC, SCL, JRC GSW, LOCO, LOEO, CI, and TP/FP/FN/TN at first appearance in the manuscript and Table captions. **Location:** Abstract & Sections 1–2 (lines 12–210).

**Minor Comment 3: Use consistent terminology for the model and operational system.**
**Reviewer comment:** Use consistent terminology for the model and operational system.
**Response & Changes made:** Standardized naming consistently to **Earth One Flood (EO1-Flood)** for the framework, **Candidate Score ($S_{\mathrm{cand}}$)** for gated continuous fusion output, **Continuous Observability Index ($O$)** for physical observability, and **Resolvable / Unresolved** for the tri-state operational partition. **Location:** Throughout Sections 1–5 (lines 1–480).

**Minor Comment 4: Document Sentinel-1 and Sentinel-2 preprocessing workflows.**
**Reviewer comment:** Document the complete Sentinel-1 and Sentinel-2 preprocessing workflows.
**Response & Changes made:** Detailed linear-power positivity filtering ($\sigma^0_{\mathrm{linear}} > 0$) before dB conversion, strict same-orbit/pass repeat-pair rules ($5.5\text{–}24.5\text{ d}$), causal $0\text{–}8\text{ d}$ Sentinel-2 selection, and SCL clear-class gating ($\{4,5,6\}$ only) in Section 2.2 and Supplementary Table S2. **Location:** Section 2.2 (lines 96–105), Supplementary Table S2 (lines 31–40).

**Minor Comment 5: Explain co-registration and resampling across all input datasets.**
**Reviewer comment:** Explain co-registration and resampling among all input datasets.
**Response & Changes made:** Documented bilinear vs. nearest-neighbor resampling rules, integer-snapped $1536 \times 1536$ $10.0\text{ m}$ metric UTM grid alignment (EPSG:32618–EPSG:32756), and categorical mask handling across all six datasets in Section 2.2 and Supplementary Table S2. **Location:** Section 2.2 (lines 96–105), Supplementary Table S2 (lines 31–40).

**Minor Comment 6: Define pre-event baseline and flood-peak reference periods.**
**Reviewer comment:** Define the pre-event baseline and flood-peak reference period separately.
**Response & Changes made:** Explicitly separated pre-event S1 repeat baselines ($5.5\text{–}24.5\text{ d}$ prior) and 1991–2020 daily-aligned rainfall baselines from post-event S1/S2 flood-peak windows and CEMS reference image dates in Section 2.1, Section 4.3, and Supplementary Tables S3b & S5. **Location:** Section 2.1 (line 73), Supplementary Tables S3b & S5.

**Minor Comment 7: Clarify the three-, five-, and seven-event cohorts.**
**Reviewer comment:** Clarify the three-, five-, and seven-event cohorts.
**Response & Changes made:** Standardized naming for the $N=3$ development cohort, $N=8$ held-out pool, $N=5$ Modern (2020–2022) and $N=3$ Historical (2018–2019) chronological splits, and explicit temporal/provenance sensitivity subsets ($N=4$ $\le 24\text{ h}$, $N=5$ $\le 48\text{ h}$, $N=7$ $\le 72\text{ h}$, and $N=4/3/6$ provenance subsets). **Location:** Section 3.1b (lines 243–248), Table 5 (lines 414–420), Supplementary Table S3a.

**Minor Comment 8: Report confusion-matrix counts for each event and observability bin.**
**Reviewer comment:** Report confusion-matrix counts for each event and observability bin.
**Response & Changes made:** Explicitly reported $TP, FP, FN_{\mathrm{res}}, TN_{\mathrm{res}}$ (both pre-morphology and post-$2 \times 2$-opening) plus $FN_{\mathrm{unres}}, TN_{\mathrm{unres}}$ for every held-out event in Table 2b / Supplementary Table S4a and per-bin $TP, FP$ counts in Table 3. **Location:** Table 2b (lines 252–294), Table 3 (lines 303–312), Supplementary Table S4a (lines 79–97).

**Minor Comment 9: Report precision as undefined when no positive prediction is made.**
**Reviewer comment:** Report precision as undefined when no positive prediction is made.
**Response & Changes made:** Implemented NA precision handling whenever $TP + FP = 0$ in scripts/evaluate_held_out_validation.py, Section 2.6, Decile Bin 1 (NA for $0/0$), and Supplementary Table S4a/b notes. **Location:** Section 2.6 (line 201), Supplementary Tables S4a–S4b (lines 96, 121).

**Minor Comment 10: Verify equations, citations, DOI links, numerical results, and supplementary records.**
**Reviewer comment:** Verify the equations, citations, DOI links, numerical results, and supplementary records.
**Response & Changes made:** Upgraded scripts/compile_pageoph_package.py to compile all equations cleanly as native Word OpenXML OMML equations (1,079 <m:oMath> / 14 <m:oMathPara> in main DOCX; 485 <m:oMath> in SI DOCX, $0$ literal LaTeX/backtick hits), verified all 20 alphabetical APA 7 References and DOIs 1-to-1 against in-text citations, and rebuilt Supplementary Tables S1–S6 and Figs. S1–S2 directly from repository JSONs and CEMS .dbf files. **Location:** Entire manuscript & SUPPLEMENTARY_INFORMATION_PAGEOPH.docx.

**Minor Comment 11: Remove repetitive and promotional wording.**
**Reviewer comment:** Remove repetitive and promotional wording such as "safe", "independent", "defendable", and "autonomous" unless directly supported.
**Response & Changes made:** Removed promotional terms (autonomous, safe/safely, unqualified independent, defendable) across the Title, Abstract, Section 3.5, Section 4.3, and Conclusions, replacing them with measured empirical descriptions and qualified CEMS provenance statements. **Location:** Title, Abstract, Sections 3.5, 4.3, and 5.

---

Sincerely,  
**Shubham Sharma** *(Sole & Corresponding Author)*  
School of Studies in Environmental Science, Pt. Ravishankar Shukla University, Raipur, India  
Email: ss677997@gmail.com