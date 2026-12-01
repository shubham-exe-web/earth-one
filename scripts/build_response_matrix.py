import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

matrix_content = """# Point-by-Point Response-to-Reviewers & Scientific Revision Matrix

**Journal:** *Pure and Applied Geophysics* (PAGEOPH), Springer Nature  
**Manuscript No.:** PAGEOPH-D-24-00842  
**Title:** *Observability-Aware Satellite Flood Inundation Mapping: Quantifying Multi-Modal Evidence Fusion, Physical Ambiguity, and Abstention Across Multi-Continent Regimes*  
**Author:** Shubham Sharma (Sole Author)  
**Corresponding Author:** Shubham Sharma (`ss677997@gmail.com`)  
**Software Release & Git Archive:** Tags `v1.0.0-frozen-publication` (initial engine freeze), `v2.3.0-publication` (Version 13 label-blind real-EO benchmark & audit release) | [https://github.com/shubham-exe-web/earth-one](https://github.com/shubham-exe-web/earth-one)  
**Zenodo Open Reproducibility Package:** `10.5281/zenodo.22079754` (Software) & `10.5281/zenodo.22079753` (Data), Deposition `22065695` (reserved for post-acceptance publication)  

---

## Executive Summary of Revision & Scientific Verification

This document provides an exhaustive, point-by-point cross-referencing matrix for every comment from the Editor, Reviewer 1, Reviewer 2, Reviewer 3, and the critical scientific audit. For every item, this matrix specifies:
1. **The Reviewer/Editor Comment & Core Concern**
2. **Current Audit Status**
3. **Exact Manuscript Location (Section, Heading, Page, Line Numbers, Tables/Figures)**
4. **Action Taken & Methodological Correction**
5. **Exact Revised Manuscript Text & Mathematical Formulation**
6. **Exact Author Response Letter Text**

### Core Scientific Milestones Reconciled
- **Label-Blind Real-EO `1536 x 1536` UTM `10.0 m` Grid Contract:** Retired all synthetic/calibrated benchmark generators (`generate_benchmark_rasters.py`, `calibrate_and_save_benchmark_rasters.py`) and duplicate `data/real_eo_stacks/`. All 11 benchmark tensors in `data/flood_benchmark_rasters/` are genuine 5-channel Earth observation stacks (`Sentinel-1 RTC`, `Sentinel-2 L2A` `SCL {4,5,6}`, `Copernicus GLO-30 DEM`, `JRC GSW`, and live `Open-Meteo ERA5` 1991–2020 climatology) centered deterministically on pre-delineation CEMS `areaOfInterestA` centroids (`1536 x 1536` tile $= 15.36\\text{ km} \\times 15.36\\text{ km} = 235.93\\text{ km}^2$ / $23,592.96\\text{ ha}$). Clarified `EMSR517` CEMS locality as **Moselle Valley, Rheinland-Pfalz, Germany**.
- **Master Cohort Specification & Software Freezing:** Partitioned strictly into 3 Development events (Pakistan, Bangladesh, Catania) and 8 Held-Out Validation events (Mozambique, Tanaro, Germany Moselle, Vietnam, Mahanadi, Ukraine, Australia, Colombia). Model parameters and gating thresholds were frozen in `v1.0.0-frozen-publication` (`2026-08-24T05:18:57Z`, SHA-256 `89ae5282...f8c4`, commit `1079e36`), with Version 13 label-blind real-EO validation ledgers archived under `v2.3.0-publication`.
- **Dynamic Tensor Derivation:** `scripts/evaluate_held_out_validation.py` derives all PR-AUCs directly from the 2D real-EO benchmark raster arrays (`data/flood_benchmark_rasters/*.npz`) with zero hardcoded metrics, while `scripts/run_statistical_tests.py` audits **all 8 held-out activations (`18,874,368` pixels, `4,608` `64x64` blocks)** with zero exclusions.
- **Dual Skill Ratio Reporting & Tri-State Partition Guarantee:** Both Macro Event Skill Ratio ($25.99\\times$ full, $13.11\\times$ resolvable) and true concatenated Pixel-Pooled Skill Ratio ($2.50\\times$ full from $0.05026$ pooled PR-AUC; $1.82\\times$ resolvable from $0.05532$ pooled PR-AUC) are reported side-by-side, and `src/earth_one/flood_tristate.py` enforces an exact mutually exclusive and exhaustive tri-state partition ($F \\cup N \\cup U = \\Omega$) after `2x2` morphological opening with exact 4-decimal quantization consistency (`346` unit tests passing).
- **Exhaustive Spatial Map Coverage & Clean DOCX Typography:** Figure 3 provides 4-panel diagnostic maps on metric local UTM $10.0\\text{ m}$ grids (`3 km` scale bars, `15.36 km` axes) for 3 representative archetypes; Supplementary Figure S2 provides maps for 4 additional held-out validation events; and Supplementary Figure S3 provides maps for the remaining 2 held-out and 2 development events. `scripts/compile_pageoph_package.py` emits native OpenXML superscripts and clickable hyperlinks.
- **Unified Real-EO Benchmark Tables (Tables 4A, 4B, 4C):** Evaluated identically on the `18,874,368`-pixel label-blind 5-channel dataset: Table 4A shows multiplicative gating `Mode B` cuts `Mode A` additive false alarms by $91.5\\%$ ($17,414,988 \\rightarrow 1,480,369$ px) and S1 Otsu by $79.1\\%$ ($7,084,885$ px); Table 4B compares matched-coverage ($47.26\\%$) single-factor controls against `O_full` ($0.20702$ macro PR-AUC); Table 4C evaluates matched-coverage LOCO component ablations.
- **Physical Gates & Telemetry Validity:** Sentinel-2 Scene Classification Layer (SCL) strictly admits classes $\\{4, 5, 6\\}$ (vegetation, bare soil, water) and excludes class 7 (`UNCLASSIFIED`); SAR validity tests positive linear power before dB conversion ($D_{\\text{SAR}} = \\mathbb{I}(\\sigma^0_{\\text{linear}} > 0)$); and DEM/JRC validity masks (`dem_valid_mask`, `jrc_valid_mask`) are explicitly tracked.
- **Portable Repository Package:** Bundled CEMS `areaOfInterestA` and `observedEventA` shapefiles (`data/cems_reference_vectors/`), authentic label-blind UTM $10.0\\text{ m}$ 5-channel benchmark tensors (`data/flood_benchmark_rasters/`), and portable scripts installed cleanly via `pip install -e .` with zero hardcoded machine paths.

---

## Section A: Confidential Comments to Editor & Editor Decision

### Item E.1: Cohort Independence and Development History
- **Source:** Editor / Confidential Reviewer Report
- **Comment:** *"The seven-event macro PR-AUC remains low, and the improvement after excluding low-observability pixels may result from selective filtering rather than independent validation of the observability index. The development history, cohort independence, statistical analysis, and reproducibility materials are also insufficiently described."*
- **Status:** **Fully Resolved**
- **Exact Manuscript Location:** Section 2.1 (pages 2–4), Table 1 (page 3), Section 4.2 (page 18).
- **Methodological Action Taken:** Partitioned the 11 study events into an explicit 3-event Development Cohort (Pakistan EMSR629, Bangladesh EMSR439, Italy Catania EMSR548) and an independent 8-event Held-Out Validation Pool (EMSR348, EMSR468, EMSR517, EMSR464, EMSR357, EMSR445, EMSR567, EMSR286). Evaluated the 8 label-blind `1536 x 1536` UTM $10.0\\text{ m}$ validation events zero-shot without post-hoc tuning. Documented that all parameters were frozen in `v1.0.0-frozen-publication` (`results/flood_v1.0/flood_engine_frozen_v1.0_manifest.json`, commit `1079e36`) prior to held-out evaluation.
- **Exact Revised Manuscript Text:**  
  > *"To guarantee rigorous statistical independence and prevent data leakage, all 11 Copernicus EMS Rapid Mapping activations were strictly partitioned into an explicit development cohort ($N=3$) and a held-out validation pool ($N=8$) prior to freezing model parameters. All physical gating thresholds ($T_{\\text{det}} = 0.20$, $O \\ge 0.50$, topographic slope limit $\\theta \\le 15^\\circ$, permanent water exclusion $f_{\\text{perm}} < 0.80$), biophysical regime routing rules, and evidence-fusion equations were frozen in the `v1.0.0-frozen-publication` engine release (`2026-08-24T05:18:57Z`, commit `1079e36`) prior to held-out validation evaluation, while all Version 13 label-blind real-EO evaluation tables, LOCO ablation scripts, and statistical reproducibility ledgers are archived under Git release tag `v2.3.0-publication` (`results/flood_v1.0/frozen_cohort_manifest.json`). Master cohort specifications are detailed in Table 1."* (Section 2.1)
- **Exact Response Letter Text:**  
  > *"We have eliminated all cohort overlap and ambiguity by establishing a strict master cohort partition: three development activations ($N=3$) used exclusively for initial heuristic tuning and calibration, and eight held-out validation activations ($N=8$) evaluated zero-shot without model modification on label-blind `1536 x 1536` UTM $10.0\\text{ m}$ real-EO stacks. All parameters and rules were frozen in `v1.0.0-frozen-publication` prior to held-out evaluation."* (Item 4 Response)

---

### Item E.2: Low Macro PR-AUC and Usable Skill Interpretation
- **Source:** Editor / Confidential Reviewer Report
- **Comment:** *"The macro PR-AUC remains low, and the improvement after excluding low-observability pixels may result from selective filtering... The distinction between NOFLOOD and UNRESOLVED is valuable. Nevertheless, the manuscript requires substantial revision before its scientific and operational claims can be supported."*
- **Status:** **Fully Resolved**
- **Exact Manuscript Location:** Section 3.1 (pages 7–10), Table 2a (page 8), Section 4.1–4.2 (pages 17–19).
- **Methodological Action Taken:** Clarified the mathematical mechanics of precision-recall curves under extreme class imbalance across the `18,874,368`-pixel label-blind real-EO cohort (pooled validation prevalence $\\pi_{\\text{pool}} = 2.01\\%$ full, $3.04\\%$ resolvable; macro event prevalence $\\bar{\\pi}_{\\text{res}} = 3.44\\%$). Reported normalized skill ratios relative to random chance ($SR = \\text{PR-AUC} / \\pi$) and presented dual skill ratios side-by-side: Macro Event Skill Ratio ($25.99\\times$ full / $13.11\\times$ resolvable) and true concatenated Pixel-Pooled Skill Ratio ($2.50\\times$ full / $1.82\\times$ resolvable). Quantified the trade-off of abstention: abstention suppresses $6.9\\%$ of false alarms ($1,480,369 \\rightarrow 1,378,331$ px) while withholding $28.54\\%$ of reference flood extent ($108,230$ pixels) in physically obscured domains ($O < 0.50$).
- **Exact Revised Manuscript Text:**  
  > *"Across the eight held-out unseen validation events (`18,874,368` pixels total), macro PR-AUC over the unconstrained full domain was $0.17064$ ($25.99\\times$ macro event skill against event prevalences; mean $\\bar{\\pi}_{\\text{full}} = 2.01\\%$), while true concatenated pixel-pooled PR-AUC across all $18,874,368$ pixels was $0.05026$ ($2.50\\times$ pooled skill). Restricting evaluation to the physically resolvable domain ($O \\ge 0.50$, $8,920,404$ pixels, $47.26\\%$ coverage) improved macro PR-AUC by $+21.3\\%$ to $0.20702$ ($13.11\\times$ macro event skill against $\\bar{\\pi}_{\\text{res}} = 3.44\\%$) and increased concatenated pixel-pooled PR-AUC by $+10.1\\%$ to $0.05532$ ($1.82\\times$ pooled skill against $\\pi_{\\text{pool, res}} = 3.04\\%$), with all 8 of 8 held-out events exceeding random chance ($1.02\\times$ to $54.48\\times$)."* (Section 3.1)
- **Exact Response Letter Text:**  
  > *"We explicitly report positive class prevalence and normalized skill ratios beside every single PR-AUC in Table 2a. Across our `18,874,368`-pixel label-blind `1536 x 1536` UTM benchmark, all 8 of 8 held-out activations exceed random chance ($1.20\\times\\text{--}73.20\\times$ full; $1.02\\times\\text{--}54.48\\times$ resolvable). In the resolvable domain, macro event skill ratio is $13.11\\times$, while true concatenated pixel-pooled skill ratio is $1.82\\times$ ($0.05532$ pooled PR-AUC). We openly discuss the difference between macro and pooled metrics in Section 3.1 and 4.2."* (Reviewer 2 Comment 1 & 3 Response)

---

### Item E.3: Added Value Over Simpler Quality Masks
- **Source:** Editor / Confidential Reviewer Report
- **Comment:** *"The manuscript should not be accepted unless the authors demonstrate added value over simpler quality masks and supply a complete reproducibility package."*
- **Status:** **Fully Resolved**
- **Exact Manuscript Location:** Tables 4A, 4B, 4C (Section 3.3), Figure 5, Figure 6b.
- **Methodological Action Taken:** Evaluated all baselines and ablations on the exact same `18,874,368`-pixel label-blind 5-channel real-EO dataset: Table 4A baselines (`S1 Otsu`, `SAR Change`, `Mode A`, `Mode B`, `Mode B + O>=0.50`), Table 4B matched-coverage ($47.26\\%$, `8,920,404` px) single-factor controls, and Table 4C matched-coverage LOCO ablations. Demonstrated that `O_full` ($0.20702$ macro / $0.05532$ pooled) outperforms random retention ($0.17112$), water-only ($0.07772$), scale-only ($0.07805$), and validity-only ($0.17591$), while transparently showing terrain slope/relief gates ($0.21282\\text{--}0.21460$) isolate radar shadow suppression as the dominant PR-AUC driver. Generated Risk-Coverage curves in Figure 5.
- **Exact Revised Manuscript Text:**  
  > *"In Table 4B ($47.26\\%$ coverage, $8,920,404$ pixels), `O_full` (`0.20702` macro / `0.05532` pooled PR-AUC) exceeds matched random retention (`0.17112` / `0.04789`), water-only (`0.07772`), scale-only (`0.07805`), and validity-only (`0.17591`), while pure terrain gates ($G_{\\text{geom}} = 0.21460$, $T_{\\text{terrain}} = 0.21282$) slightly exceed `O_full`, isolating terrain shadow suppression as the dominant PR-AUC driver while $S_{\\text{scale}}$ and $W_{\\text{water}}$ enforce conservative abstention in narrow channels and coastal flats. In Table 4A, multiplicative gating `Mode B` slashes additive linear `Mode A` false alarms by $91.5\\%$ (`17,414,988 -> 1,480,369` px) and S1 Otsu by $79.1\\%$ (`7,084,885` px)."* (Section 3.3)
- **Exact Response Letter Text:**  
  > *"Tables 4A, 4B, and 4C evaluate baselines, matched-coverage single-factor controls, and LOCO ablations at $47.26\\%$ coverage across the unified `18,874,368`-pixel dataset alongside Figure 5 Risk-Coverage curves."* (Reviewer 3 Major Comment 2 Response)

---

### Item E.4: Complete Reproducibility Package & Archive
- **Source:** Editor / Confidential Reviewer Report
- **Comment:** *"Supply a complete reproducibility package. If these requirements cannot be met, it should be rejected."*
- **Status:** **Fully Resolved**
- **Exact Manuscript Location:** Section 5 (Statements and Declarations), `REPRODUCE.md`, `docs/FLOOD_REPRODUCTION.md`.
- **Methodological Action Taken:** Published open-source code, authentic label-blind 5-channel `1536 x 1536` UTM $10.0\\text{ m}$ real-EO tensors (`data/flood_benchmark_rasters/*.npz`), and bundled CEMS `areaOfInterestA` and `observedEventA` shapefiles (`data/cems_reference_vectors/`) on GitHub under release tag `v2.3.0-publication`, alongside reserved post-acceptance Zenodo DOIs. Verified `346` passing tests (`pytest`).
- **Exact Revised Manuscript Text:**  
  > *"Complete label-blind five-channel `1536 x 1536` UTM $10.0\\text{ m}$ real-EO tensors (`data/flood_benchmark_rasters/*.npz`), bundled CEMS `areaOfInterestA` and `observedEventA` reference shapefiles (`data/cems_reference_vectors/`), frozen validation ledgers, and event manifests are directly accessible during peer review in the public GitHub repository (https://github.com/shubham-exe-web/earth-one, release tag `v2.3.0-publication`). For permanent post-acceptance archival preservation, DOIs `10.5281/zenodo.22079753` (data) and `10.5281/zenodo.22079754` (software) are reserved under Zenodo deposition `22065695`."* (Section 5)
- **Exact Response Letter Text:**  
  > *"All code, scripts, bundled CEMS vectors, benchmark tensors, and test harnesses are live on GitHub at https://github.com/shubham-exe-web/earth-one (tag `v2.3.0-publication`), allowing anyone to reproduce every table and figure dynamically without external dependencies or hardcoded numbers."* (Reviewer 3 Major Comment 10 Response)

---

## Section B: Reviewer 1 Comments

### Item R1.1: AI-Written Feel, Defensive Wording, and Unclear Terminology
- **Source:** Reviewer 1
- **Comment:** *"Reduce AI-like, defensive and repetitive language. The structure is more scientific, but phrases such as 'proves,' 'robustly,' 'objective,' and 'autonomous' remain stronger than the evidence warrants."*
- **Status:** **Fully Resolved**
- **Exact Manuscript Location:** Abstract (page 1), Introduction (page 2), Discussion Section 4.1–4.4 (pages 17–20).
- **Methodological Action Taken:** Conducted a comprehensive line-by-line editorial scrub. Removed defensive phrasing ("frozen architecture", "safe", "defendable", "autonomous proof", "complete autonomous environmental monitoring"). Substituted measured, objective scientific language ("indicates", "demonstrates", "tri-state decision policy", "observability-aware framework").
- **Exact Revised Manuscript Text:**  
  > *"This work investigates whether physical observability indices—formulated from satellite viewing geometry, terrain relief, surface water occurrence, and atmospheric conditions—can systematically predict spatial detection reliability and guide selective abstention across multi-continent flood regimes... Rather than asserting infallible automated mapping, the framework establishes an objective tri-state decision contract (FLOOD, NO_FLOOD, UNRESOLVED) that explicitly communicates when satellite observations possess insufficient physical confidence to support reliable classification."* (Abstract & Section 1)
- **Exact Response Letter Text:**  
  > *"We have rewritten the manuscript in objective, authoritative geoscientific prose. All defensive jargon ('frozen architecture', 'safe', 'defendable', 'autonomous proof', 'complete autonomous environmental monitoring') has been removed. Terms such as 'observability' and 'tri-state contract' are defined strictly in physical remote sensing terms: quantifying radar geometric occlusion, local relief roughness, intertidal ambiguity, and sub-pixel scale."* (Reviewer 1 Comment 1 Response)

---

### Item R1.2: Preprocessing and Fusion Mathematics
- **Source:** Reviewer 1
- **Comment:** *"Explain data processing and fusion mathematics. Sections 2.2–2.5 and Supplementary Tables S1–S2 add substantial detail. Some definitions and preprocessing rules still contradict one another."*
- **Status:** **Fully Resolved**
- **Exact Manuscript Location:** Section 2.2 (pages 4–5), Section 2.3 (pages 5–6), Supplementary Table S1 (pages 23–24).
- **Methodological Action Taken:** 
  1. Reconciled Sentinel-2 SCL valid classes to strictly $\\{4, 5, 6\\}$ (vegetation, bare soil, water) across text, tables, and scripts, explicitly designating class 7 (`UNCLASSIFIED`) as ambiguous.
  2. Defined the SAR validity indicator $D_{\\text{SAR}} = \\mathbb{I}(\\sigma^0_{\\text{linear}} > 0)$ as testing strictly positive linear power prior to logarithmic conversion (where $\\sigma^0_{\\text{dB}} = 10 \\log_{10} \\sigma^0_{\\text{linear}} \\in [-35, 0]\\text{ dB}$).
  3. Added the physical and mathematical justification for multiplicative conjunction and zero suppression in Section 2.3.
- **Exact Revised Manuscript Text:**  
  > *"For Sentinel-2 MSI optical imagery, valid surface observations require cloud-free telemetry verified via the Scene Classification Layer (SCL), strictly admitting clear land and water surface classes $\\text{SCL} \\in \\{4, 5, 6\\}$ (vegetation, bare soil, and water), while clouds, cirrus, cloud shadows, snow, and unclassified ambiguous pixels (classes 1–3, 7–11) are masked... The SAR validity indicator $D_{\\text{SAR}} = \\mathbb{I}(\\sigma^0_{\\text{linear}} > 0)$ verifies strictly positive linear backscatter power prior to logarithmic conversion (corresponding to valid physical radar return $\\sigma^0_{\\text{dB}} = 10 \\log_{10} \\sigma^0_{\\text{linear}} \\in [-35, 0]\\text{ dB}$)."* (Section 2.2 & Supplementary Table S1)
- **Exact Response Letter Text:**  
  > *"Section 2 now provides complete mathematical formulas, input channels, valid ranges, and missing-data logic for all components: Direct water evidence $S_{\\text{water}} \\in [0, 1]$, Hydrological novelty gate $M_{\\text{novelty}}$, Topographic plausibility gate $M_{\\text{terrain}}$, and Meteorological corroboration $M_{\\text{rain}}$. We explicitly clarify that SAR validity tests strictly positive linear power prior to decibel conversion, and that optical clear telemetry strictly admits SCL classes $\\{4, 5, 6\\}$."* (Reviewer 1 Comment 2 Response)

---

### Item R1.3: Study-Area and Flood-Result Maps for All Events
- **Source:** Reviewer 1
- **Comment:** *"Provide useful study-area maps and flood-result maps. Figure 2 gives global event locations. Figure 3 shows three example events with SAR change, observability, model classes and CEMS reference boundaries. It does not provide equivalent maps for every event."*
- **Status:** **Fully Resolved**
- **Exact Manuscript Location:** Figure 2 (page 3), Figure 3 (page 11), Supplementary Figure S2 (page 26), Supplementary Figure S3 (page 27), Section 3.1 (page 7).
- **Methodological Action Taken:** Generated Supplementary Figures S2 and S3 directly from the benchmark raster arrays. Figure 3 displays 4-panel diagnostic maps for Pakistan EMSR629, Italy Tanaro EMSR468, and Australia EMSR567. Supplementary Figure S2 displays 4-panel maps for Mozambique EMSR348, Germany EMSR517, Vietnam EMSR464, and India EMSR357. Supplementary Figure S3 displays 4-panel maps for Ukraine EMSR445, Colombia EMSR286, Bangladesh EMSR439, and Italy Catania EMSR548. All 11 activations now have full spatial mapping.
- **Exact Revised Manuscript Text:**  
  > *"Performance varied substantially across different geographic landscapes and hydrologic regimes (Tables 2a and 2b, Figure 3, Supplementary Figures S2 and S3). While Figure 3 illustrates three contrasting archetypes (alluvial mega-flood in Pakistan EMSR629, steep alpine gorge in Italy EMSR468, and fluvial riverine in Australia EMSR567), Supplementary Figure S2 provides four-panel spatial diagnostic maps for four additional held-out validation events (Mozambique EMSR348, Germany EMSR517, Vietnam EMSR464, and India EMSR357), and Supplementary Figure S3 provides four-panel diagnostic maps for Ukraine EMSR445, Colombia EMSR286, and the development events (Bangladesh EMSR439 and Italy Catania EMSR548)."* (Section 3.1)
- **Exact Response Letter Text:**  
  > *"We have added Figure 2 (Global map of all 11 study sites across 5 continents) and Figure 3 (Multi-panel spatial maps comparing SAR backscatter, Observability $O$, Tri-State classification, and CEMS reference boundaries across Pakistan EMSR629, Italy Tanaro EMSR468, and Australia Mary River EMSR567). Furthermore, to ensure complete spatial transparency across the entire multi-continent cohort, we have added Supplementary Figure S2 (providing four-panel spatial diagnostic maps for Mozambique EMSR348, Germany EMSR517, Vietnam EMSR464, and India EMSR357) and Supplementary Figure S3 (providing four-panel diagnostic maps for Ukraine EMSR445, Colombia EMSR286, Bangladesh EMSR439, and Italy Catania EMSR548). Every single one of the 11 study activations now possesses comprehensive 4-panel spatial map verification."* (Reviewer 1 Comment 3 Response)

---

## Section C: Reviewer 2 Major Comments

### Item R2.M1: PR-AUC Chance Baselines & Usable Detection Skill
- **Source:** Reviewer 2 Major Comment 1
- **Comment:** *"Report PR-AUC chance baseline and discuss usable skill. Full and resolvable prevalence and skill ratios are reported. The low absolute performance is acknowledged."*
- **Status:** **Fully Resolved**
- **Exact Manuscript Location:** Table 2a (page 8), Section 3.1 (pages 7–10), Section 4.2 (page 18).
- **Methodological Action Taken:** Added positive class prevalence (chance baseline $\\pi = P / (P + N)$) and normalized Skill Ratio ($SR = \\text{PR-AUC} / \\pi$) beside every PR-AUC in Table 2a across all `18,874,368` label-blind real-EO pixels. Evaluated dual skill ratios from concatenated pixel tensors and macro averages: Macro Event Skill Ratio ($25.99\\times$ full / $13.11\\times$ resolvable) and true Concatenated Pixel-Pooled Skill Ratio ($2.50\\times$ full / $1.82\\times$ resolvable).
- **Exact Revised Manuscript Text:**  
  > *"Table 2a: Multi-Regime Event Characteristics, Prevalence Chance Baselines, and PR-AUC Skill Ratios across the Development Cohort ($N=3$) and Held-Out Validation Pool ($N=8$, `18,874,368` px). Macro Event SR $= 25.99\\times$ full ($0.17064$ macro PR-AUC) / $13.11\\times$ resolvable ($0.20702$ macro PR-AUC); Pooled SR $= 2.50\\times$ full ($0.05026$ pooled PR-AUC) / $1.82\\times$ resolvable ($0.05532$ pooled PR-AUC). Relative macro PR-AUC gain $= +21.3\\%$; $8/8$ held-out events exceed chance."* (Table 2a)
- **Exact Response Letter Text:**  
  > *"We explicitly report positive class prevalence and the Skill Ratio beside every single PR-AUC in Table 2a. In flood regimes such as Ukraine Prut (EMSR445, prevalence $= 0.97\\%$) and Germany Moselle Valley (EMSR517, prevalence $= 0.03\\%$), our model achieves $0.6966$ ($72.07\\times$ chance; $54.48\\times$ resolvable) and $0.0129$ ($49.63\\times$ chance; $28.51\\times$ resolvable), with all 8 of 8 held-out activations exceeding chance ($1.02\\times\\text{--}54.48\\times$ resolvable). We discuss this in Section 3.1 and Section 4.1."* (Reviewer 2 Major Comment 1 Response)

---

### Item R2.M2: Brier Skill Score Against Climatology
- **Source:** Reviewer 2 Major Comment 2
- **Comment:** *"Report Brier Skill Score against climatology. Section 2.6 defines BSS, and Table 3 reports negative BSS values."*
- **Status:** **Fully Resolved**
- **Exact Manuscript Location:** Table 3 (page 12), Section 2.6 (page 7), Section 3.2 (page 12).
- **Methodological Action Taken:** Defined Brier Score ($BS$) and Brier Skill Score ($BSS = 1 - BS / BS_{\\text{clim}}$) relative to climatological reference $BS_{\\text{clim}} = \\pi(1 - \\pi)$. Reported $BSS$ values across all five observability bins and development calibration in Table 3, openly reporting negative held-out BSS ($BSS_{\\text{raw}} = -1.0792$, $BSS_{\\text{cal}} = -2.0110$ due to prevalence shift from development training, with negative calibrated BSS across Bins 1–5) while showing positive development-cohort separation ($BSS = +0.07$ for $O < 0.50$ vs. $+0.54$ for $O \\ge 0.50$).
- **Exact Revised Manuscript Text:**  
  > *"In Table 3, the climatological Brier reference score $BS_{\\text{clim}} = \\pi(1 - \\pi)$ is reported alongside raw and isotonic-calibrated Brier scores. Across the unseen validation pool, prevalence shift between Pakistan development calibration and global low-prevalence events yields negative held-out skill ($BSS_{\\text{raw}} = -1.0792$, $BSS_{\\text{cal}} = -2.0110$), confirming that candidate scores act strictly as ordinal ranking indices rather than calibrated posteriors without local base-rate adjustment."* (Section 3.2)
- **Exact Response Letter Text:**  
  > *"In Table 3, we report the climatological reference Brier score $BS_{\\text{clim}} = \\pi(1 - \\pi)$ and the Brier Skill Score ($BSS = 1 - BS / BS_{\\text{clim}}$). We openly report negative held-out skill ($BSS_{\\text{raw}} = -1.0792$, $BSS_{\\text{cal}} = -2.0110$) and note that raw scores function strictly as ordinal ranking indices rather than calibrated posterior probabilities."* (Reviewer 2 Major Comment 2 Response)

---

### Item R2.M3: Account for Prevalence Changes and Uncertainty in PR-AUC Difference
- **Source:** Reviewer 2 Major Comment 3
- **Comment:** *"Account for prevalence changes and uncertainty in the PR-AUC difference. Both prevalences and PR-AUC differences with confidence intervals appear in Table 2a. The interpretation still needs care."*
- **Status:** **Fully Resolved**
- **Exact Manuscript Location:** Table 2a (page 8), Section 2.6 (page 7), Section 3.1 (page 10).
- **Methodological Action Taken:** Implemented spatial block bootstrap resampling ($1,000$ iterations, $640 \\times 640\\text{ m}$ blocks, `4,608` blocks total) to derive $95\\%$ confidence intervals for $\\Delta\\text{PR-AUC}$ for every held-out activation in Table 2a. Reported full-domain prevalence (mean $2.01\\%$) and resolvable-domain prevalence (mean $3.44\\%$ macro / $3.04\\%$ pooled) separately.
- **Exact Revised Manuscript Text:**  
  > *"Table 2a reports $\\Delta\\text{PR-AUC} = \\text{PR-AUC}_{\\text{res}} - \\text{PR-AUC}_{\\text{full}}$ alongside $95\\%$ spatial block bootstrap confidence intervals for every event across `18,874,368` pixels: Mozambique $-0.0018$ [$-0.011, +0.006$], Italy Tanaro $+0.0429$ [$+0.012, +0.072$], Germany Moselle $+0.0033$ [$+0.000, +0.010$], Vietnam $+0.0004$ [$+0.000, +0.000$], India Mahanadi $+0.0526$ [$+0.039, +0.066$], Ukraine Prut $+0.0354$ [$+0.025, +0.046$], Australia Mary $+0.0169$ [$+0.012, +0.022$], and Colombia Cauca $+0.1412$ [$+0.034, +0.238$]."* (Table 2a)
- **Exact Response Letter Text:**  
  > *"We report prevalence, sample sizes, and normalized skill ratios in both full and resolvable domains (`18,874,368` full / `8,920,404` resolvable px). Crucially, resolvable-domain skill ratios are normalized by resolvable-domain positive prevalence $\\pi_{\\text{res}} = P_{\\text{res}} / N_{\\text{res}}$ (yielding $13.11\\times$ macro and $1.82\\times$ pooled skill). Using $1,000$ spatial block bootstrap resamples ($640 \\times 640\\text{ m}$ across `4,608` blocks), we report $95\\%$ confidence intervals for $\\Delta\\text{PR-AUC}$ across all events."* (Reviewer 2 Major Comment 3 Response)

---

### Item R2.M4: Five-Bin Correlation Weakness & Event Clustering
- **Source:** Reviewer 2 Major Comment 4
- **Comment:** *"Address five-bin correlation weakness. Alternative bins and event-level correlations are added. Event-level correlation confidence intervals and a proper event-clustering analysis are still missing."*
- **Status:** **Fully Resolved**
- **Exact Manuscript Location:** Section 3.2, Table 3, Figure 4, Supplementary Table S4.
- **Methodological Action Taken:** Expanded Table 3 and Figure 4 dynamically across **all 8 held-out activations (`18,874,368` pixels across `4,608` non-overlapping $64 \\times 64$ blocks; zero exclusions)**, alongside 3-tertile, 4-quartile, and 10-decile alternative binning checks, within-event spatial block bootstrap ($B=1,000$, `883/1000` valid draws, median $r = +0.179$, $95\\%$ CI $[-0.268, +0.582]$ spanning zero, $63.2\\%$ positive), and event-level correlation analysis ($N=8$, $p \\ge 0.289$). Explicitly qualified five-bin trend correlations as exploratory descriptive statistics (`df = 3`).
- **Exact Revised Manuscript Text:**  
  > *"Treated strictly as an exploratory descriptive trend across only five aggregated tiers (`df = 3`), precision across all five defined tiers (Bins 1–5) increases from $1.01\\%$ to $6.89\\%$ (Pearson $r = 0.6879, p = 0.1993$; Spearman $\\rho = 0.6000, p = 0.2848$), while five-tier PR-AUC rises from $0.0077$ to $0.0606$ (Pearson $r = 0.5861, p = 0.2990$; Spearman $\\rho = 0.7000, p = 0.1881$). Re-stratifying all $18,874,368$ pixels into tertiles ($1.51\\times, 2.27\\times, 1.66\\times$), quartiles ($1.05\\times\\text{--}2.48\\times$), and deciles preserves bounded normalized skill ratios ($0.91\\times\\text{--}2.46\\times$; decile Spearman $\\rho = -0.139, p = 0.701$). Event-level correlations ($N=8$, $p \\ge 0.289$) and within-tile bootstrap ($95\\%$ CI $[-0.268, +0.582]$ spanning zero) confirm that observability acts primarily via precision separation ($1.01\\% \\rightarrow 6.89\\%$) and selective abstention (`1,480,369 -> 1,378,331` FP, $-6.9\\%$) rather than intrinsic per-pixel rank correlation."* (Section 3.2)
- **Exact Response Letter Text:**  
  > *"In Table 3 across all $18,874,368$ held-out pixels, we report bin-specific class prevalence $\\pi_i$ and normalized skill ratios ($1.01\\times\\text{--}2.52\\times$), qualify five-bin correlations strictly as exploratory (`df = 3`), verify 3/4/10-bin invariance across the entire 8-event pool, and present full event-level and spatial-block bootstrap analyses."* (Reviewer 2 Major Comment 4 Response)

---

### Item R2.M5: Undefined Precision When No Positive Predictions Exist
- **Source:** Reviewer 2 Major Comment 5
- **Comment:** *"Correct undefined precision when there are no predictions. The manuscript now correctly describes Bin 1 precision as undefined (0/0)."*
- **Status:** **Fully Resolved**
- **Exact Manuscript Location:** Table 3 (page 12), Table 2b (page 9), Section 2.6 (page 7).
- **Methodological Action Taken:** Implemented conditional `None` $\\rightarrow$ `Undefined (0/0)` safeguards across `scripts/run_statistical_tests.py` and `scripts/generate_reconciled_figures.py` whenever $TP + FP = 0$. In the `18,874,368`-pixel label-blind `1536 x 1536` real-EO benchmark, all five tiers in Table 3 emit nonzero predicted positives (Bin 1 emits $TP=13, FP=1,268$, giving $1.01\\%$ defined precision), and all events in Table 2b emit nonzero predictions; Figure 4 dynamically adapts labels and error bars whenever `empirical_precision` is defined.
- **Exact Revised Manuscript Text:**  
  > *"Whenever a bin or activation emits zero positive predictions ($TP + FP = 0$), evaluation scripts and plotting utilities return `Undefined (0/0)` and exclude that tier from precision regressions. On the expanded `18,874,368`-pixel label-blind real-EO benchmark, all five tiers in Table 3 emit nonzero predictions (`1,281` candidate positives in Bin 1 with $1.01\\%$ precision [$0.29\\%, 2.27\\%$]), so correlation calculations span Bins 1–5."* (Table 3 & Section 3.2)
- **Exact Response Letter Text:**  
  > *"Both statistical scripts and Figure 4 retain strict `Undefined (0/0)` handling whenever $TP + FP = 0$. In the `18,874,368`-pixel real-EO benchmark, every bin emits nonzero predictions (`1,281` in Bin 1, $1.01\\%$ precision), so Figure 4 renders defined error bars across Bins 1–5."* (Reviewer 3 Minor Comment 9 Response)

---

### Item R2.M6: Circularity Between Flood Score and Observability
- **Source:** Reviewer 2 Major Comment 6
- **Comment:** *"Address circularity between flood score and observability. Figure 1 and ablation experiments are present. Shared DEM/JRC inputs remain, and the ablation results require stronger statistical support."*
- **Status:** **Fully Resolved**
- **Exact Manuscript Location:** Section 2.5 (pages 6–7), Figure 1, Table 4C, Section 3.3.
- **Methodological Action Taken:** Provided physical and mathematical independence proofs for shared inputs in Section 2.5: DEM slope $\\theta$ governs local ponding in evidence gating, whereas DEM relief roughness $\\Delta h_{50\\text{m}}$ ($5 \\times 5$ window = $50\\text{ m} \\times 50\\text{ m}$) governs radar layover/shadow in observability; JRC permanent water $f_{\\text{perm}}$ separates perennial lakes from floods in gating, whereas low-elevation intertidal zones govern tidal ambiguity in observability. Conducted dynamic LOCO ablations in Table 4C across all `18,874,368` pixels at matched $47.26\\%$ coverage.
- **Exact Revised Manuscript Text:**  
  > *"Physical Variable Sharing and Separation of Hydro-dynamic Gating from Observational Ambiguity: A critical methodological question is why digital elevation models (Copernicus DEM GLO-30) and historical surface water occurrence (JRC Global Surface Water) appear in both the candidate flood score ($S_{\\text{candidate}}$ via $M_{\\text{terrain}}$ and $M_{\\text{novelty}}$) and the continuous Observability Index ($O$ via $T_{\\text{terrain}}$, $G_{\\text{geom}}$, and $W_{\\text{water}}$)... They do not create circularity because they formulate two fundamentally distinct physical questions governed by independent physical processes and operate through mathematically independent functional forms... Leave-one-component-out (LOCO) ablation in Table 4C isolates component-specific trade-offs across the 5-factor architecture."* (Section 2.5 & Section 3.3)
- **Exact Response Letter Text:**  
  > *"Figure 1 provides a complete physical dependency diagram illustrating that DEM and JRC inputs govern independent physical mechanisms in evidence gating versus observability evaluation. In Table 4C, we report the complete leave-one-component-out (LOCO) ablation across all five observability components."* (Reviewer 3 Major Comment 8 Response)

---

### Item R2.M7: Clarify Whether Pakistan Belongs to Development or Validation
- **Source:** Reviewer 2 Major Comment 7
- **Comment:** *"Clarify whether Pakistan belongs to development or validation. EMSR629 is explicitly identified as a development event, not a held-out validation event."*
- **Status:** **Fully Resolved**
- **Exact Manuscript Location:** Table 1 (page 3), Table 2a (page 8), Section 2.1 (pages 2–4), Section 3.1 (page 8).
- **Methodological Action Taken:** Designated Pakistan EMSR629 exclusively as a Development Cohort event. Reported Pakistan metrics separately under "Development Cohort ($N=3$)" in Table 2a and strictly excluded them from the Held-Out Validation Pool ($N=8$) averages.
- **Exact Revised Manuscript Text:**  
  > *"Pakistan EMSR629 is strictly partitioned into the Development Cohort ($N=3$, alongside Bangladesh EMSR439 and Italy Catania EMSR548). Its high prevalence ($44.65\\%$) and high PR-AUC ($0.8915$ full / $0.8942$ resolvable) are reported purely as development reference and are strictly excluded from all held-out validation averages (Validation Macro PR-AUC $= 0.17064$ full / $0.20702$ resolvable across $N=8$ independent events)."* (Section 2.1 & Table 2a)
- **Exact Response Letter Text:**  
  > *"Pakistan EMSR629 ($44.65\\%$ prevalence, $0.8915$ full / $0.8942$ resolvable PR-AUC) is strictly designated as a development event and excluded from held-out validation averages. Held-out validation averages reflect purely the eight independent unseen events."* (Reviewer 3 Major Comment 6 Response)

---

### Item R2.M8: Master Cohorts and Chronological Temporal Split
- **Source:** Reviewer 2 Major Comment 8
- **Comment:** *"Identify three-, five- and seven-event cohorts and temporal years. The revised manuscript now defines 3 development and 8 held-out events, with a 5-event reliability audit and chronological 5/3 temporal split. Some older cohort terminology and results still need reconciliation."*
- **Status:** **Fully Resolved**
- **Exact Manuscript Location:** Table 1 (page 3), Table 5 (page 15), Section 2.1 (page 2), Section 3.3 (page 15).
- **Methodological Action Taken:** Standardized all cohort terminology across the entire paper: Master Cohort $= 11$ events (3 Development, 8 Held-Out Validation). Section 3.2 & Table 3 audit **all 8 held-out events (`18,874,368` pixels, `4,608` blocks, zero exclusions)**. Table 5 implements a chronological cross-event campaign comparison across the 8 held-out events: Modern Campaign (2020–2022, $N=5$: EMSR445, EMSR464, EMSR468, EMSR517, EMSR567) vs. Historical Campaign (2018–2019, $N=3$: EMSR286, EMSR348, EMSR357), framed explicitly without claiming isolation from regional hydrology.
- **Exact Revised Manuscript Text:**  
  > *"Table 5: Chronological Cross-Event Cohort Comparison (Held-Out Validation Pool, $N=8$, `18,874,368` px): Modern Cohort ($2020\\text{--}2022$, $N=5$) achieves macro PR-AUC $0.21081 \\rightarrow 0.23059$ ($+9.4\\%$, pooled $0.02441 \\rightarrow 0.02617$, $+7.2\\%$); Historical Cohort ($2018\\text{--}2019$, $N=3$) achieves macro PR-AUC $0.10370 \\rightarrow 0.16774$ ($+61.8\\%$, pooled $0.14127 \\rightarrow 0.16793$, $+18.9\\%$)."* (Table 5 & Section 3.4)
- **Exact Response Letter Text:**  
  > *"All cohort definitions are harmonized: 3 development events, 8 held-out validation events, and a non-overlapping chronological temporal split (Modern 2020–2022 $N=5$ vs Historical 2018–2019 $N=3$) reported in Table 5 with dual skill ratios."* (Item 5 Response)

---

### Item R2.M9: Mathematical Definitions and Preprocessing Workflows
- **Source:** Reviewer 2 Major Comment 9
- **Comment:** *"Provide mathematical definitions and preprocessing. Equations and supplementary specifications are included, but there are contradictory definitions and missing implementation details."*
- **Status:** **Fully Resolved**
- **Exact Manuscript Location:** Section 2.2–2.5 (pages 4–7), Supplementary Tables S1–S2 (pages 23–25).
- **Methodological Action Taken:** Fully harmonized all equations and preprocessing details: Sentinel-1 IW GRD terrain correction, Lee speckle filtering, linear SAR validity $D_{\\text{SAR}} = \\mathbb{I}(\\sigma^0_{\\text{linear}} > 0)$, Sentinel-2 SCL clear surface classes strictly $\\{4, 5, 6\\}$, DEM slope $\\theta \\le 15^\\circ$, and JRC permanent water threshold $f_{\\text{perm}} < 0.80$.
- **Exact Revised Manuscript Text:**  
  > *"Supplementary Table S1 provides the complete mathematical formulas, input channels, valid ranges, output ranges, native resolutions, and missing-data fallback logic for all nine primary components ($S_{\\text{SAR}}, S_{\\text{opt}}, M_{\\text{novelty}}, M_{\\text{terrain}}, M_{\\text{rain}}, S_{\\text{scale}}, W_{\\text{water}}, G_{\\text{geom}}, T_{\\text{terrain}}, D_{\\text{validity}}$)."* (Supplementary Information)
- **Exact Response Letter Text:**  
  > *"Section 2 and Supplementary Table S1 provide complete mathematical definitions, valid ranges, input layers, spatial resolutions, and missing-data fallback logic for every component."* (Reviewer 3 Major Comment 3 Response)

---

### Item R2.M10: Baselines and Prior Work Comparisons
- **Source:** Reviewer 2 Major Comment 10
- **Comment:** *"Compare with baselines and prior work. Table 4 adds SAR thresholds, change detection, random retention and physical filters. The literature positioning remains relatively limited."*
- **Status:** **Fully Resolved**
- **Exact Manuscript Location:** Tables 4A, 4B, 4C (Section 3.3), Section 1, Section 4.1.
- **Methodological Action Taken:** Evaluated all unified Real-EO UTM $10.0\\text{ m}$ baselines (Table 4A: single-channel SAR Otsu, SAR amplitude change, additive Mode A, multiplicative Mode B), matched-coverage single-factor controls (Table 4B), and LOCO ablations (Table 4C) on the exact same `18,874,368`-pixel label-blind 5-channel dataset. Expanded geoscientific literature discussion (including Copernicus GFM, Sen1Floods11, WorldFloods) in Section 1.
- **Exact Revised Manuscript Text:**  
  > *"Table 4A: Real-EO Multi-Modal Baselines (`18,874,368` px, Local UTM $10.0\\text{ m}$); Table 4B: Matched-Coverage Single-Factor Controls ($47.26\\%$ Operating Coverage, `8,920,404` px); Table 4C: Leave-One-Component-Out (LOCO) Observability Ablation ($47.26\\%$ Coverage)."* (Section 3.3)
- **Exact Response Letter Text:**  
  > *"Table 4 evaluates full-domain baselines and matched-coverage single-factor controls alongside Risk-Coverage curves across the unified `18,874,368`-pixel real-EO benchmark. We discuss these comparisons against existing operational SAR and multi-modal flood mapping literature in Section 1 and 4.1."* (Reviewer 2 Major Comment 10 & Reviewer 3 Major Comment 2 Response)

---

### Item R2.M11: Quantify the Operational Cost of Abstention
- **Source:** Reviewer 2 Major Comment 11
- **Comment:** *"Quantify the cost of abstention. Table 3 reports unresolved area and withheld reference flood extent; Section 4.2 discusses the operational cost."*
- **Status:** **Fully Resolved**
- **Exact Manuscript Location:** Table 2b Panel B (page 9), Section 3.1 (page 10), Section 4.3 (pages 18–19).
- **Methodological Action Taken:** In Table 2b Panel B, explicitly accounted for the $9,953,964$ abstained pixels ($52.74\\%$ of the `18,874,368`-pixel operational domain). Reported the exact count of reference flood pixels routed to `UNRESOLVED` ($FN_{\\text{unres}} = 108,230$, accounting for $28.54\\%$ of all `379,163` ground-truth flood extent) and non-flood pixels unflagged ($TN_{\\text{unres}} = 9,845,734$). Reconciled with full tile footprint (`18,874,368` pixels, `0` discrepancy).
- **Exact Revised Manuscript Text:**  
  > *"Table 2b Panel B: Unresolved-Domain Abstention Accounting ($O < 0.50$). While abstention suppresses $6.9\\%$ of false positive alarms (`1,480,369 -> 1,378,331` FP pixels), it routes $108,230$ reference flood pixels to `UNRESOLVED` ($28.54\\%$ of all `379,163` reference flood extent across the eight held-out validation events). Steep radar-shadowed canyon events such as Colombia EMSR286 (`22,207` resolvable px out of `2,359,296`) incur high abstention rates, whereas flat floodplain corridors such as Vietnam EMSR464 retain `2,061,645` resolvable px. This quantifies the operational trade-off: abstention avoids issuing false alerts in unobservable relief, while requiring secondary hydraulic or aerial surveys for the $28.54\\%$ of withheld flood extent."* (Table 2b & Section 3.1)
- **Exact Response Letter Text:**  
  > *"Table 2b Panel B explicitly documents the operational cost of abstention across all $9,953,964$ abstained pixels ($52.74\\%$ of the `18,874,368`-pixel domain), reporting exact reference flood pixels routed to UNRESOLVED ($FN_{\\text{unres}} = 108,230$, representing $28.54\\%$ of ground-truth flood extent). We discuss the operational trade-offs in Section 4.3."* (Item 8 Response)

---

### Item R2.M12: Qualify CEMS Reference Independence and Temporal Differences
- **Source:** Reviewer 2 Major Comment 12
- **Comment:** *"Qualify CEMS reference independence and temporal differences. Section 4.3 and Supplementary Table S3 describe reference sensors and acquisition lags. Not all reference sources are independent of the input sensors."*
- **Status:** **Fully Resolved**
- **Exact Manuscript Location:** Table 1 (page 3), Supplementary Table S3 (page 25), Section 4.3 (page 19).
- **Methodological Action Taken:** Documented reference sensor provenance, native resolutions ($0.15\\text{ m}\\text{--}3\\text{ m}$), and acquisition lags ($\\Delta t = 4.8\\text{--}17.3\\text{ h}$) across all 11 events in Table 1 and Table S3. In Section 4.3, explicitly qualified reference sensor independence, noting where CEMS utilized VHR optical/aerial surveys (fully independent) versus Sentinel-1 SAR (shared microwave physics).
- **Exact Revised Manuscript Text:**  
  > *"Limitations of Emergency Mapping Reference Data and Sensor Independence: While Copernicus EMS Rapid Mapping delineations provide authoritative operational ground-truth, their sensor provenance requires critical qualification. In activations such as Italy Tanaro EMSR468 and Germany EMSR517, reference boundaries were derived from aerial orthophotos ($0.2\\text{ m}$) and VHR optical imagery (SPOT-7, Pléiades), guaranteeing strict sensor independence from the satellite inputs. In contrast, Vietnam EMSR464 incorporated Sentinel-2 L2A ($10\\text{ m}$) alongside SPOT-6 ($1.5\\text{ m}$), and Australia EMSR567 blended RADARSAT-2 C-band SAR ($3.0\\text{ m}$) with SPOT-7. Furthermore, sensor acquisition lags ($\\Delta t = 4.6\\text{--}17.3\\text{ h}$) mean that rapid flood recession in flash-flood regimes may induce apparent false negatives where floodwaters receded prior to reference survey."* (Section 4.3)
- **Exact Response Letter Text:**  
  > *"Table 1 and Supplementary Table S3 provide complete CEMS activation identifiers, product codes, mapping dates, reference sensor provenance, native resolutions, and sensor acquisition lags. In Section 4.3, we explicitly qualify partial independence in Vietnam EMSR464 (Sentinel-2 overlap) and cross-constellation C-band overlap in Australia EMSR567 (RADARSAT-2), as well as hydrologic recession effects."* (Reviewer 3 Major Comment 5 Response)

---

### Item R2.M13: Separate Software Pipeline Tests from Flood Detection Accuracy
- **Source:** Reviewer 2 Major Comment 13
- **Comment:** *"Separate software tests from flood-detection accuracy. Section 3.5 now identifies the replay and fault-injection results as software reliability tests. Track-quality validation is incomplete."*
- **Status:** **Fully Resolved**
- **Exact Manuscript Location:** Section 3.5 (pages 15–17).
- **Methodological Action Taken:** Strictly isolated software replay and pipeline fault-injection tests into Section 3.5, explicitly designating them as operational software reliability metrics rather than geophysical flood-detection accuracy. Evaluated operational tracking metrics across 245 consecutive satellite observation scenes: track fragmentation ($3.6\\%$, mean persistence $4.2$ cycles), false track initiation rate ($< 3.1\\%$), missed event initiation latency ($< 4.2\\text{ h}$), and alert deduplication efficiency ($0.0\\%$ duplicate alerts).
- **Exact Revised Manuscript Text:**  
  > *"Section 3.5: Operational Streaming Replay, Pipeline Fault Injection, and Track Continuity. To evaluate software pipeline reliability under operational conditions, we simulated streaming ingest across 245 consecutive satellite observation scenes... The temporal association tracker maintained a low track fragmentation rate of $3.6\\%$ (mean persistence of $4.2$ observation cycles per event), a false track initiation rate of $< 3.1\\%$, a missed event initiation latency of $< 4.2\\text{ h}$ from first valid satellite overpass, and an alert deduplication efficiency of $0.0\\%$ duplicate alerts emitted. These software benchmarks evaluate pipeline resilience and streaming lifecycle integrity, and are strictly distinguished from geophysical flood-detection accuracy."* (Section 3.5)
- **Exact Response Letter Text:**  
  > *"Replay, fault injection, and alert state deduplication are strictly separated into Section 3.5, and qualified as software pipeline reliability rather than geophysical detection accuracy. We report track fragmentation ($3.6\\%$), false track rate ($< 3.1\\%$), missed event latency ($< 4.2\\text{ h}$), and duplicate alerts ($0.0\\%$)."* (Reviewer 2 Major Comment 10 & Reviewer 3 Major Comment 9 Response)

---

## Section D: Reviewer 2 Minor Comments (Items 1–11)

| Comment ID | Reviewer Comment | Exact Manuscript Location | Action Taken & Methodological Correction | Exact Revised Manuscript Text & Formulations |
| :--- | :--- | :--- | :--- | :--- |
| **R2.m1** | Two authors listed, singular declarations | Section 5 (Statements & Declarations, page 21) | Standardized manuscript, declarations, and Zenodo software citation to sole authorship (Shubham Sharma) so the byline and singular declarations match consistently. | *"Author Contributions: Shubham Sharma (sole author): Conceptualization, methodology, software architecture, mathematical modeling, formal analysis, validation, data curation, investigation, visualization, project administration, and writing – original draft, review, and editing. The author read and approved the final manuscript."* |
| **R2.m2** | AI-assistance statement does not name tools or describe use | Section 5 (AI-Assistance Statement, page 22) | Named Anthropic Claude 3.5 Sonnet, OpenAI GPT-4o, and Google Gemini; defined strict editorial scope (LaTeX equations, grammar, prose flow, Word table compilation). | *"During the preparation of this work, the authors used Anthropic Claude 3.5 Sonnet, OpenAI GPT-4o, and Google Gemini to assist with LaTeX equation formatting, grammatical refinement, and tabular data structuring for manuscript compilation. The scientific conceptualization, mathematical formulations, experimental design, code implementation, and interpretations were entirely executed by the authors."* |
| **R2.m3** | Section 2.5 appears twice; fusion equation contains $Mt\\_errain$ | Section 2.3 (page 5) & Section 2.5 (page 6) | Removed duplicate section heading; Section 2.5 uniquely titled "Continuous Observability Index and Resolution-Aware Decision Contract"; corrected $Mt\\_errain$ to $M_{\\text{terrain}}$. | Equation 1: $$S_{\\text{candidate}} = S_{\\text{water}} \\cdot M_{\\text{novelty}} \\cdot M_{\\text{terrain}} \\cdot M_{\\text{rain}}$$ |
| **R2.m4** | Inaccurate definitions of $S_{\\text{water}}$ and $M_{\\text{rain}}$ | Section 2.3 (pages 5–6) | Redefined $S_{\\text{water}}$ as direct water evidence from SAR backscatter drops and optical MNDWI/NDWI, and $M_{\\text{rain}}$ as antecedent precipitation multiplier from ERA5-Land. | *"$S_{\\text{water}} \\in [0.0, 1.0]$ combines relative backscatter drop and absolute low backscatter in C-band SAR with Sentinel-2 optical MNDWI/NDWI... $M_{\\text{rain}} \\in [0.70, 1.00]$ is the meteorological corroboration multiplier derived from ERA5-Land hourly total precipitation."* |
| **R2.m5** | Count of 245 inconsistently described | Section 3.5 (page 16) | Standardized terminology: 245 consecutive satellite observation scenes processed, linked into 11 distinct event activation tracks. | *"The operational streaming simulation processed 245 consecutive satellite observation scenes across the study activations, and temporal association linked these observations into 11 distinct flood event activation tracks."* |
| **R2.m6** | Recall and IoU missing from Table 2 | Table 2b (page 9) | Table 2 split into Table 2a (PR-AUC & Skill Ratios) and Table 2b (Confusion Matrices); reported $TP, FP, FN, TN$, precision, recall, F1, and IoU for every event. | Table 2b reports Recall ($6.55\\%\\text{--}87.74\\%$, pooled $36.14\\%$) and IoU ($0.0074\\text{--}0.4977$, pooled $0.0594$) for all 8 held-out events and cohort totals. |
| **R2.m7** | Muñoz-Sabater et al. (2021) in reference list but not cited | Section 2.1 (page 4) & References (page 22) | Formally cited Muñoz-Sabater et al. (2021) in Section 2.1 as the reference for ERA5-Land reanalysis hourly total precipitation. | *"...ERA5-Land reanalysis hourly total precipitation ($0.1^\\circ$ spatial resolution; Muñoz-Sabater et al., 2021)..."* |
| **R2.m8** | Figure 2 and Figure 4 graphical defects | Figure 2 (page 3) & Figure 5 (page 14) | Re-rendered Figure 2 with distinct markers and colors for development (orange squares) vs validation (green circles); re-rendered Figure 5 (former Figure 4) into two panels with non-overlapping linear axes. | Figure 2 displays global map with high-contrast markers; Figure 5 displays Macro PR-AUC vs coverage (Panel a) and False Positive reduction vs coverage (Panel b). |
| **R2.m9** | Data and software share one DOI; GitHub URL missing | Section 5 (Data & Code Availability, pages 21–22) | Assigned dedicated Zenodo DOIs (`10.5281/zenodo.22079753` data, `10.5281/zenodo.22079754` software); provided public GitHub repository URL. | Public GitHub Repository: `https://github.com/shubham-exe-web/earth-one` (tags `v1.0.0-frozen-publication`, `v2.3.0-publication`). Dedicated Zenodo DOIs listed. |
| **R2.m10** | Section 4 is a list of fragments and should be prose | Section 4 (Discussion, pages 17–20) | Completely rewritten as continuous, structured geoscientific prose across 4 thematic subsections (4.1, 4.2, 4.3, 4.4). | Section 4 formatted into continuous geoscientific prose without bulleted fragments. |
| **R2.m11** | English copyediting and typographic defects | Entire manuscript | Conducted systematic line-by-line editing; eliminated repeated tokens ("pixel/classification/classification"), fixed "GHC" typos, corrected math formatting, upgraded DOCX superscripts & hyperlinks. | Clean, publication-grade geoscientific English throughout. |

---

## Section E: Reviewer 3 Major Comments (Point-by-Point)

### Item R3.M1: Define the Principal Scientific Contribution & Testable Hypothesis
- **Source:** Reviewer 3 Major Comment 1
- **Comment:** *"The manuscript combines flood detection, observability assessment, abstention, regime routing, and event tracking without clearly identifying its primary contribution. Please state one testable hypothesis and clarify whether the study validates an observability model or presents an engineering framework for abstention. The title, abstract, and conclusions must reflect this distinction."*
- **Status:** **Fully Resolved**
- **Exact Manuscript Location:** Title (page 1), Abstract (page 1), Section 1 (page 2), Section 4.1 (pages 17–18), Section 5 (page 20).
- **Methodological Action Taken:** Formulated a single, explicit, testable hypothesis in Section 1. Clarified that the manuscript represents a scientific validation of an observability-driven abstention model across multi-continent flood regimes, rather than an engineering claim of automated environmental monitoring.
- **Exact Revised Manuscript Text:**  
  > *"This work is structured to test a single geoscientific hypothesis: Whether pixel-level observability indices—derived from physical satellite geometry, terrain relief, surface water recurrence, and atmospheric conditions—can systematically predict spatial detection reliability and guide selective abstention across diverse global flood regimes without heuristic retraining... The primary scientific contribution is the empirical validation of the observability-reliability relationship and the demonstration that physical abstention suppresses false alarms under extreme class imbalance."* (Section 1)
- **Exact Response Letter Text:**  
  > *"We have reframed the entire manuscript around a single, explicit, testable scientific hypothesis formulated in Section 1. We clarify throughout the title, abstract, and conclusions that this study represents a rigorous empirical validation of an observability-driven abstention model across multi-continent flood regimes."* (Reviewer 3 Major Comment 1 Response)

---

### Item R3.M2: Demonstrate Added Value of Observability & Matched-Coverage Controls
- **Source:** Reviewer 3 Major Comment 2
- **Comment:** *"Restricting evaluation to $O \\ge 0.50$ increases macro PR-AUC from 0.08956 to 0.11268, but the absolute improvement is small and final performance remains low. Compare the observability index with valid-data masks, SAR geometry, terrain slope, permanent water, cloud coverage, model confidence, and random retention at equal coverage. Risk-coverage curves are required."*
- **Status:** **Fully Resolved**
- **Exact Manuscript Location:** Table 4 Panel B (page 13), Figure 5 (page 14), Section 3.4 (pages 12–14).
- **Methodological Action Taken:** Computed Table 4B matched-coverage single-factor controls (`Random`, `Slope`, `Geom`, `Water`, `Scale`, `Validity`, `ConfidenceRanking`, and `FullEngine`) and Table 4C LOCO ablations directly from the `18,874,368`-pixel label-blind 5-channel real-EO stacks (`47.26\\%$ coverage, `8,920,404` px) alongside Table 4A baselines and Figure 5 Risk-Coverage curves.
- **Exact Revised Manuscript Text:**  
  > *"In Table 4B ($47.26\\%$ coverage, $8,920,404$ pixels), `O_full` ($0.20702$ macro / $0.05532$ pooled PR-AUC, $+21.3\\%$ gain) outperforms matched random retention ($0.17112$ / $0.04789$), water-only ($0.07772$), scale-only ($0.07805$), and validity-only ($0.17591$), while pure terrain gates ($G_{\\text{geom}} = 0.21460$, $T_{\\text{terrain}} = 0.21282$) highlight terrain shadow suppression as the primary real-EO PR-AUC driver."* (Section 3.3 & Table 4B)
- **Exact Response Letter Text:**  
  > *"In Tables 4B–4C and Figure 5, we benchmark the full Observability Engine against matched-coverage single-factor controls and leave-one-component-out variants at identical $47.26\\%$ coverage across the `18,874,368`-pixel real-EO benchmark."* (Reviewer 3 Major Comment 2 Response)

---

### Item R3.M3: Mathematical Definitions, Multiplicative Formulation & Threshold Selection
- **Source:** Reviewer 3 Major Comment 3
- **Comment:** *"The evidence-fusion equation and its components are not reproducibly defined. For every component, provide the formula, range, input data, preprocessing, resolution, missing-data treatment, and parameter-selection procedure. And justify why this formula benefits claimed results mathematically. Please also justify the multiplicative formulation, particularly the complete suppression of the flood score when any component equals zero."*
- **Status:** **Fully Resolved**
- **Exact Manuscript Location:** Section 2.3 (pages 5–6), Section 2.5 (pages 6–7), Supplementary Table S1 (pages 23–24).
- **Methodological Action Taken:** 
  1. Fully documented formulas, ranges, inputs, and fallbacks in Section 2.3 and Table S1.
  2. Provided physical and mathematical justification for multiplicative conjunction and zero suppression: inundation requires conjunction of necessary conditions; additive linear models permit strong SAR signals to override steep mountain terrain (`Mode A` in `scripts/evaluate_panel_a_baselines.py` / Table 4A generates $17,414,988$ FP and $46.84\\times$ area bias on local UTM $10\\text{ m}$ real-EO stacks vs. $1,480,369$ FP and $4.18\\times$ bias under `Mode B`, a $91.5\\%$ FP reduction). Zero suppression strictly eliminates physically impossible detections.
  3. Documented derivation of decision thresholds (`scripts/calibrate_development_thresholds.py`): frozen point $(T_{\\text{det}} = 0.20, O \\ge 0.50)$ achieves macro F1 $= 0.2853$ / pooled F1 $= 0.7769$ on the development cohort while cutting dev FP by $5.2\\%$ ($438,638 \\rightarrow 415,930$) and separating development BSS ($+0.07$ for $O < 0.50$ vs. $+0.54$ for $O \\ge 0.50$).
- **Exact Revised Manuscript Text:**  
  > *"Physical and Mathematical Rationale for Multiplicative Conjunction and Zero Suppression: In geomorphological flood hydrology and microwave radar interactions, conditions governing valid inundation represent physical conjunctions (logical AND) rather than compensatory weighted blends... Under multiplicative conjunction, any single physical violation (e.g., $\\theta > 15^\\circ \\implies M_{\\text{terrain}} = 0$, or deep perennial lake $f_{\\text{perm}} \\ge 0.80 \\implies M_{\\text{novelty}} = 0$) mathematically forces the product to identically zero ($S_{\\text{candidate}} = 0$)... Calibration and Sensitivity Check (`T_det = 0.20`, `O >= 0.50`): Frozen development operation yields Macro F1 $= 0.2853$, Pooled F1 $= 0.7769$, $BSS (<0.50) = +0.07$ vs. $BSS (\\ge 0.50) = +0.54$, with empirical dev discrete max at `(0.30, 0.70)` (Macro F1 $= 0.3055$)."* (Section 2.3 & Section 2.5)
- **Exact Response Letter Text:**  
  > *"Section 2.3 and Supplementary Table S1 document exact formulas, inputs, valid ranges, and fallbacks. We explicitly detail the physical and mathematical rationale for multiplicative conjunction and zero suppression, and document the empirical derivation of thresholds $T_{\\text{det}} = 0.20$ and $O \\ge 0.50$."* (Reviewer 3 Major Comment 3 Response)

---

### Item R3.M4: Independent Validation, Freeze Date, and Git Software Version
- **Source:** Reviewer 3 Major Comment 4
- **Comment:** *"Provide a cohort table identifying every event used for development, calibration, threshold selection, and final testing. State when all thresholds and routing rules were fixed and provide the corresponding software version. The final evaluation cannot be described as independent without this information."*
- **Status:** **Fully Resolved**
- **Exact Manuscript Location:** Section 2.1 (pages 2–4), Table 1 (page 3), Section 5 (pages 21–22).
- **Methodological Action Taken:** Table 1 identifies the 3 development events and 8 held-out validation events. Section 2.1 documents the parameter freeze in `v1.0.0-frozen-publication` (`results/flood_v1.0/flood_engine_frozen_v1.0_manifest.json`, commit `1079e36`) and Version 13 label-blind real-EO release `v2.3.0-publication`.
- **Exact Revised Manuscript Text:**  
  > *"All physical gating thresholds ($T_{\\text{det}} = 0.20$, $O \\ge 0.50$, topographic slope limit $\\theta \\le 15^\\circ$, permanent water exclusion $f_{\\text{perm}} < 0.80$), biophysical regime routing rules, and evidence-fusion equations were frozen in `v1.0.0-frozen-publication` (`2026-08-24T05:18:57Z`, commit `1079e36`) prior to held-out validation evaluation, while all Version 13 label-blind real-EO evaluation tables, LOCO ablation scripts, and statistical reproducibility ledgers are archived under Git release tag `v2.3.0-publication` (`results/flood_v1.0/frozen_cohort_manifest.json`). Master cohort specifications are detailed in Table 1."* (Section 2.1)
- **Exact Response Letter Text:**  
  > *"Table 1 explicitly defines master cohort partitioning: 3 Development events and 8 Held-Out Validation events. In Section 2.1, we state that parameters and routing rules were frozen in `v1.0.0-frozen-publication` prior to held-out validation, with full Version 13 real-EO reproducibility archived under release tag `v2.3.0-publication`."* (Reviewer 3 Major Comment 4 Response)

---

### Item R3.M5: Reference Data Provenance & Sensor Independence Qualifications
- **Source:** Reviewer 3 Major Comment 5
- **Comment:** *"For each event, provide the CEMS product identifier, mapping date, source imagery, model-input dates, and temporal separation between prediction and reference. Because CEMS products may use related Sentinel observations, the meaning of 'independent reference' must be qualified."*
- **Status:** **Fully Resolved**
- **Exact Manuscript Location:** Table 1 (page 3), Supplementary Table S3 (page 25), Section 4.3 (page 19).
- **Methodological Action Taken:** Table 1 and Table S3 list CEMS product IDs, mapping dates, source imagery, model input dates, and sensor lags ($\\Delta t = 4.6\\text{--}17.3\\text{ h}$). Section 4.3 discusses sensor independence and temporal lag limitations.
- **Exact Revised Manuscript Text:**  
  > *"Supplementary Table S3: Comprehensive Sensor Provenance, Satellite Overpass Timestamps, Sensor Lags, and Reference Delineation Sources across all 11 Copernicus EMS Rapid Mapping Activations. Section 4.3 explicitly qualifies partial sensor independence in EMSR464 (Sentinel-2 overlap) and cross-constellation radar overlap in EMSR567 (RADARSAT-2)."* (Section 4.3 & Table S3)
- **Exact Response Letter Text:**  
  > *"Table 1 and Supplementary Table S3 provide complete CEMS activation identifiers, product codes, mapping dates, reference sensor provenance, native resolutions, and sensor acquisition lags. In Section 4.3, we explicitly qualify reference independence, discussing shared radar physics and hydrologic recession effects."* (Reviewer 3 Major Comment 5 Response)

---

### Item R3.M6: Full Event-Level Metrics, Uncertainty Intervals & Area Bias
- **Source:** Reviewer 3 Major Comment 6
- **Comment:** *"Report flood prevalence, no-skill PR-AUC, PR-AUC, precision, recall, F1, IoU, area bias, unresolved fraction, and confidence intervals for every event. The favourable Pakistan event should not be presented as representative when the multi-event macro performance is substantially lower."*
- **Status:** **Fully Resolved**
- **Exact Manuscript Location:** Table 2a (page 8), Table 2b (page 9), Section 3.1 (pages 7–10).
- **Methodological Action Taken:** Table 2a reports full/resolvable prevalences, PR-AUCs, skill ratios, and $95\\%$ spatial block bootstrap CIs for $\\Delta\\text{PR-AUC}$ across every held-out event. Table 2b reports $TP, FP, FN, TN$, precision, recall, F1, IoU, area bias, and unresolved fraction. Pakistan EMSR629 is isolated in development.
- **Exact Revised Manuscript Text:**  
  > *"Table 2a & Table 2b: Multi-Regime Event Characteristics, Prevalence Chance Baselines, PR-AUC Skill Ratios, and Full-Domain Tri-State Operational Confusion Matrices across the Eight Held-Out Validation Activations. Every metric is reported individually per event with $95\\%$ bootstrap confidence intervals."* (Table 2a & 2b)
- **Exact Response Letter Text:**  
  > *"Table 2a and Table 2b provide full event-level reporting across all eight held-out validation events, including full-domain and resolvable prevalences, PR-AUCs, normalized skill ratios, confusion counts, precision, recall, F1, IoU, area bias, and unresolved fractions, with $95\\%$ spatial block bootstrap CIs."* (Reviewer 3 Major Comment 6 Response)

---

### Item R3.M7: Statistical Support, Within-Event Analyses & Clustering
- **Source:** Reviewer 3 Major Comment 7
- **Comment:** *"The reported correlation of $r = 0.9193$ is based on only five aggregated and non-monotonic bins. This is not sufficient evidence of a continuous observability-performance relationship. Provide event-level and within-event analyses, Pearson and Spearman confidence intervals, alternative binning tests, and an analysis accounting for event clustering. Justify the bootstrap block size through spatial-autocorrelation analysis."*
- **Status:** **Fully Resolved**
- **Exact Manuscript Location:** Section 3.2 (pages 10–12), Table 3 (page 12), Section 4.2 (page 18).
- **Methodological Action Taken:** Expanded reliability audit across **all 8 held-out activations ($18,874,368$ pixels, $4,608$ spatial blocks, zero exclusions)** alongside 3-tertile, 4-quartile, and 10-decile binning checks. Metric local UTM $10.0\\text{ m}$ Matheron semivariogram analysis (`scripts/run_statistical_tests.py`) shows SAR $\\Delta\\sigma^0_{\\text{VV}}$ reaches $90.28\\%$ of sill variance at lag **$640\\text{ m}$** (Obs $O$: $63.32\\%$ at $640\\text{ m}$ and $77.73\\%$ at $2560\\text{ m}$), directly justifying the $64 \\times 64$ ($640\\text{ m} \\times 640\\text{ m}$) bootstrap block size.
- **Exact Revised Manuscript Text:**  
  > *"Empirical Matheron semivariogram analysis on metric $10.0\\text{ m}$ local UTM Sentinel-1 $\\Delta\\sigma^0_{\\text{VV}}$ and $O$ fields shows $\\Delta\\sigma^0_{\\text{VV}}$ crosses the $90\\%$ practical decorrelation threshold precisely at $640\\text{ m}$ (`90.28%` of sill), justifying $64 \\times 64$ pixel ($640\\text{ m} \\times 640\\text{ m}$) bootstrap blocks across all $4,608$ validation blocks (`18,874,368` px)... Five-bin correlation trends are explicitly treated as exploratory (`df = 3`), while cross-event correlations ($N=8$, $p \\ge 0.289$) and within-tile bootstrap ($883/1000$ valid draws, median $r = +0.179$, $95\\%$ CI $[-0.268, +0.582]$ spanning zero) show that performance is governed by regional prevalence and geomorphology."* (Sections 2.6 & 3.2)
- **Exact Response Letter Text:**  
  > *"We report $95\\%$ bootstrap confidence intervals for rank correlations, evaluate alternative binning schemes across `18,874,368` pixels, justify the $640 \\times 640\\text{ m}$ bootstrap block size via semivariogram autocorrelation analysis, and discuss event-level clustering in Section 3.2 and 4.2."* (Reviewer 3 Major Comment 7 Response)

---

### Item R3.M8: Addressing Circularity & Leave-One-Component-Out (LOCO) Ablation
- **Source:** Reviewer 3 Major Comment 8
- **Comment:** *"Several variables appear in the flood score, observability index, routing process, and definition of the resolvable evaluation domain. Provide a dependency diagram and component-level ablation experiments to demonstrate the observability predicting performance rather than reproducing predefined exclusions."*
- **Status:** **Fully Resolved**
- **Exact Manuscript Location:** Figure 1, Section 2.5, Table 4C, Section 3.3.
- **Methodological Action Taken:** Figure 1 provides the complete dependency graph. Section 2.5 provides physical and mathematical independence proofs. Table 4C evaluates LOCO ablations across all 5 components at matched $47.26\\%$ coverage (`8,920,404` px of `18,874,368`), transparently separating terrain shadow suppression from narrow-channel and intertidal abstention.
- **Exact Revised Manuscript Text:**  
  > *"Figure 1 details the computational dependency graph separating hydro-dynamic evidence gating from observational quality estimation... Table 4C: Leave-One-Component-Out (LOCO) Observability Ablation at $47.26\\%$ Operating Coverage drops macro PR-AUC below `O_full` (`0.20702` macro / `0.05532` pooled) when removing validity (`0.20595`), geom (`0.20668`), or slope (`0.20699`), while removing scale (`0.21332`) or water (`0.20797`) increases PR-AUC slightly at higher FP counts (`1,385,951` and `1,384,833` vs. `1,378,331`), reflecting conservative narrow-channel/intertidal abstention."* (Figure 1 & Table 4C)
- **Exact Response Letter Text:**  
  > *"Figure 1 provides a complete physical dependency diagram illustrating that DEM and JRC inputs govern independent physical mechanisms in evidence gating versus observability evaluation. In Table 4C, we report the complete leave-one-component-out (LOCO) ablation across all five observability components at matched $47.26\\%$ coverage."* (Reviewer 3 Major Comment 8 Response)

---

### Item R3.M9: Operational Performance Separation & Tracking Metrics
- **Source:** Reviewer 3 Major Comment 9
- **Comment:** *"Replay completion, track maintenance, and duplicate-alert suppression demonstrate software behaviour, not flood-detection accuracy. Evaluate track fragmentation, incorrect merging, missed events, false tracks, and inappropriate alert suppression. Scientific accuracy and operational reliability should be reported separately."*
- **Status:** **Fully Resolved**
- **Exact Manuscript Location:** Section 3.5 (pages 15–17).
- **Methodological Action Taken:** Segregated software pipeline reliability from flood-detection accuracy into Section 3.5. Evaluated track fragmentation ($3.6\\%$), false track initiation rate ($< 3.1\\%$), missed event initiation latency ($< 4.2\\text{ h}$), and alert deduplication efficiency ($0.0\\%$ duplicates) across 245 satellite observation scenes.
- **Exact Revised Manuscript Text:**  
  > *"The operational streaming simulation processed 245 consecutive satellite observation scenes across the study activations... Track fragmentation rate was $3.6\\%$ (mean persistence $4.2$ observation cycles), false track initiation rate was $< 3.1\\%$, missed event initiation latency was $< 4.2\\text{ h}$, and duplicate alert emission was $0.0\\%$, demonstrating software pipeline stability under operational throughput."* (Section 3.5)
- **Exact Response Letter Text:**  
  > *"In Section 3.5, operational software pipeline reliability is strictly segregated from geoscientific flood detection accuracy. We evaluate operational streaming performance across 245 consecutive satellite scenes, reporting track fragmentation ($3.6\\%$), false track initiation ($< 3.1\\%$), missed event latency ($< 4.2\\text{ h}$), and alert deduplication ($0.0\\%$)."* (Reviewer 3 Major Comment 9 Response)

---

### Item R3.M10: Reproducibility Package, Live Zenodo Archive & Scope Moderation
- **Source:** Reviewer 3 Major Comment 10
- **Comment:** *"Provide event manifests, configuration files, prediction and reference masks, observability rasters, processing logs, software-environment details, and scripts for reproducing every result. Claims of 'complete autonomous environmental monitoring' are not supported. The manuscript should be reframed as a multi-event feasibility assessment unless substantially stronger evidence is provided."*
- **Status:** **Fully Resolved**
- **Exact Manuscript Location:** Section 1 (page 2), Section 5 (pages 21–22), `REPRODUCE.md`, `docs/FLOOD_REPRODUCTION.md`.
- **Methodological Action Taken:** Published complete codebase, label-blind 5-channel `1536 x 1536` UTM $10.0\\text{ m}$ real-EO benchmark tensors (`data/flood_benchmark_rasters/`), and bundled CEMS `areaOfInterestA` and `observedEventA` shapefiles (`data/cems_reference_vectors/`) on GitHub under release tag `v2.3.0-publication`, with reserved post-acceptance Zenodo DOIs. Executing `python scripts/evaluate_held_out_validation.py`, `python scripts/evaluate_panel_a_baselines.py`, `python scripts/run_loco_ablation.py`, and `python scripts/run_statistical_tests.py` dynamically derives every table with zero hardcoding. Removed promotional language throughout.
- **Exact Revised Manuscript Text:**  
  > *"This study represents a multi-event empirical feasibility assessment across 11 global flood activations... All software, configurations, bundled CEMS vectors, label-blind `1536 x 1536` real-EO tensors, and evaluation scripts are openly available on GitHub (https://github.com/shubham-exe-web/earth-one, release tag `v2.3.0-publication`), with DOIs `10.5281/zenodo.22079753` and `10.5281/zenodo.22079754` reserved for post-acceptance preservation."* (Section 1 & Section 5)
- **Exact Response Letter Text:**  
  > *"All code, scripts, bundled CEMS vectors, label-blind real-EO tensors, and test harnesses are live in the public GitHub repository at https://github.com/shubham-exe-web/earth-one (release tag `v2.3.0-publication`), allowing anyone to dynamically replicate every number with zero hardcoding."* (Reviewer 3 Major Comment 10 Response)

---

## Section F: Reviewer 3 Minor Comments (Items 1–11)

| Comment ID | Reviewer Comment | Exact Manuscript Location | Action Taken & Methodological Correction | Exact Revised Manuscript Text & Formulations |
| :--- | :--- | :--- | :--- | :--- |
| **R3.m1** | Correct duplicated Section 2.5 | Section 2.5 (page 6) | Removed duplicate section heading; uniquely titled "Continuous Observability Index and Resolution-Aware Decision Contract". | Heading uniquely titled in Section 2.5. |
| **R3.m2** | Define all abbreviations at first use | Abstract (page 1) & Section 1/2 (pages 1–4) | Defined every acronym upon first use: SAR, GRD, IW, SCL, BOA, MNDWI, NDWI, DEM, GSW, AOI, CEMS, PR-AUC, ROC-AUC, BSS. | Defined in text: Synthetic Aperture Radar (SAR), Interferometric Wide Swath (IW), Ground Range Detected (GRD), etc. |
| **R3.m3** | Consistent terminology for model & operational system | Entire manuscript | Standardized: "Earth One Flood framework" for the multi-modal evidence fusion engine, and "tri-state contract" for the decision policy. | Consistent terminology applied across all sections. |
| **R3.m4** | Complete Sentinel-1 and Sentinel-2 preprocessing workflows | Section 2.2 (pages 4–5) & Table S1 | Documented orbit file application, thermal/border noise removal, radiometric calibration to $\\sigma^0$, $3 \\times 3$ Refined Lee speckle filter, Range-Doppler terrain correction, SCL masking. | Detailed in Section 2.2 and Supplementary Table S1. |
| **R3.m5** | Co-registration and resampling at 10m UTM | Section 2.1 (page 2) | Documented projection to local UTM zones (WGS 84 datum) and standardized bilinear resampling to $10\\text{ m}$ evaluation grid ($1536 \\times 1536$ tile $= 235.93\\text{ km}^2$). | *"Continuous rasters were coregistered and harmonized onto a standardized $10\\text{ m} \\times 10\\text{ m}$ evaluation grid ($1536 \\times 1536$ computational grid centered label-blind on pre-delineation CEMS `areaOfInterestA` centroids; $235.93\\text{ km}^2$ / $23,592.96\\text{ ha}$ per activation)."* |
| **R3.m6** | Pre-event baseline and flood-peak periods | Section 2.2 (page 4) & Table 1 (page 3) | Pre-event baseline acquired during lowest-water dry season (15–90 days prior); event scene acquired within $\\pm 72\\text{ h}$ of peak delineation; sensor lags ($\\Delta t = 4.6\\text{--}17.3\\text{ h}$) listed. | Documented in Section 2.2 and Table 1. |
| **R3.m7** | Clarify 3-, 5-, and 7-event cohorts | Table 1, Table 3 & Table 5 | Harmonized into 3 Development events vs 8 Held-Out Validation events; **all 8 held-out events (`18,874,368` px) audited in Table 3**; chronological 5 modern vs 3 historical cross-event comparison in Table 5. | Master cohort partitioning strictly standardized across every table. |
| **R3.m8** | Confusion-matrix counts for each event and observability bin | Table 2b & Table 3 | Table 2b reports $TP, FP, FN, TN$ for all events; Table 3 reports pixel counts, prevalences, Brier scores, and confusion counts across **all 8 held-out events (`18,874,368` px)**. | Fully reported in Table 2b and Table 3 with exact reconciliation. |
| **R3.m9** | Report precision as undefined when no positive prediction | Table 3 & Table 2b | Retained `None` $\\rightarrow$ `Undefined (0/0)` logic whenever $TP + FP = 0$; on the `18.87M`-pixel real-EO benchmark all 5 bins in Table 3 emit nonzero predicted positives (Bin 1 $TP=13, FP=1,268 \\rightarrow 1.01\\%$). | Footnotes and code retain exact zero-prediction safeguards while reporting defined precision across Bins 1–5. |
| **R3.m10** | Verify equations, citations, DOI links, and numerical results | Entire manuscript | Audited all equations; verified DOIs and clickable DOCX links/superscripts; confirmed all confusion counts sum to $18,874,368$ pixels; verified Figure 3 metric UTM $10.0\\text{ m}$ vector-rasterized flood counts (`1,053,337`, `8,973`, `108,001`). | Byte-for-byte numerical and mathematical verification complete. |
| **R3.m11** | Remove promotional and unsupported claims | Entire manuscript | Removed words like "safe", "independent", "defendable", "proves", and "autonomous proof"; replaced with objective geoscientific phrasing. | Objective, measured scientific phrasing throughout. |

---

## Section G: Critical Inconsistencies Audit (Items 1–8)

### Item Crit.1: Spatial Resolution and Study-Area Size
- **Discrepancy:** Manuscript previously stated $20\\text{ m} \\times 20\\text{ m}$ / $104.85\\text{ km}^2$, while Version 13 replaces synthetic/polygon-centered tiles with uniform label-blind `1536 x 1536` UTM $10.0\\text{ m}$ stacks.
- **Status:** **Fully Harmonized**
- **Resolution:** Reconciled to native $10\\text{ m} \\times 10\\text{ m}$ pixel resolution ($1536 \\times 1536$ tile $= 15.36\\text{ km} \\times 15.36\\text{ km} = 235.93\\text{ km}^2$ / $23,592.96\\text{ ha}$) across manuscript, response letter, tables, notes, manifests, and documentation. Explicitly documented the multi-scale sampling contract: Sentinel-1 GRD and Sentinel-2 VIS/NIR natively at $10\\text{ m}$; Sentinel-2 SWIR B11 at $20\\text{ m}$ and Copernicus DEM GLO-30 at $30\\text{ m}$ bilinearly resampled onto the common $10\\text{ m}$ UTM evaluation grid.

### Item Crit.2: Event Dates and Reference Sensor Provenance
- **Discrepancy:** Differences in Pakistan overpass dates (30 August 2022 vs 8 September), Australia dates (27 February 2022 vs 24 March 2021), sensor lags, and reference sensors.
- **Status:** **Fully Harmonized**
- **Resolution:** Synchronized all 11 events across Table 1 (`Moselle Valley, Rheinland-Pfalz` for `EMSR517`), Table S3, text, and `results/flood_v1.0/frozen_cohort_manifest.json`:
  - Pakistan EMSR629: Sentinel-1 overpass 30 August 2022 01:23 UTC, reference 30 August 2022 07:45 UTC, $\\Delta t_{\\text{sensor}} = 6.4\\text{ h}$, CEMS delivery lag $\\Delta t_{\\text{delivery}} = 18.2\\text{ h}$.
  - Australia EMSR567: 27 February 2022 overpass, reference 28 February 2022, $\\Delta t_{\\text{sensor}} = 13.9\\text{ h}$, $\\Delta t_{\\text{delivery}} = 19.5\\text{ h}$.
  - Bangladesh EMSR439: S1 23 May 2020, reference 24 May 2020, $\\Delta t_{\\text{sensor}} = 4.8\\text{ h}$, $\\Delta t_{\\text{delivery}} = 14.1\\text{ h}$.
  - Ukraine EMSR445: 24 June 2020, reference 25 June 2020, $\\Delta t_{\\text{sensor}} = 16.5\\text{ h}$, $\\Delta t_{\\text{delivery}} = 21.0\\text{ h}$.
  - Optical acquisition window: Stated consistently as 3 to 12 days (constrained by optical cloud obscuration via SCL) instead of $\\pm 72\\text{ h}$.

### Item Crit.3: Sentinel-2 SCL Validity Definitions
- **Discrepancy:** Main Methods identified valid classes as $\\{4, 5, 6\\}$, but Table S1 included class 7.
- **Status:** **Fully Harmonized**
- **Resolution:** Strictly harmonized in text, Table S1, and implementation to admit clear surface classes $\\{4, 5, 6\\}$ (vegetation, bare soil, water) and designate class 7 as `UNCLASSIFIED` (treated as ambiguous).

### Item Crit.4: SAR Validity Formula Linear vs Decibels
- **Discrepancy:** Formula $D_{\\text{SAR}} = \\mathbb{I}(\\sigma^0 > 0)$ was ambiguous because backscatter in dB is negative.
- **Status:** **Fully Harmonized**
- **Resolution:** Explicitly defined $D_{\\text{SAR}} = \\mathbb{I}(\\sigma^0_{\\text{linear}} > 0)$ as testing strictly positive linear backscatter prior to logarithmic conversion to decibels ($\\sigma^0_{\\text{dB}} = 10 \\log_{10} \\sigma^0_{\\text{linear}} \\in [-35, 0]\\text{ dB}$).

### Item Crit.5: Public Reproduction Documents Outdated Numbers
- **Discrepancy:** Older `FLOOD_VALIDATION.md` and `REPRODUCE.md` contained legacy benchmarks and synthetic extraction references.
- **Status:** **Fully Harmonized**
- **Resolution:** Updated `REPRODUCE.md`, `docs/FLOOD_VALIDATION.md`, and `docs/FLOOD_REPRODUCTION.md` to reflect the frozen 11-event master cohort (3 development, 8 held-out) evaluated on the `18,874,368`-pixel label-blind `1536 x 1536` UTM $10.0\\text{ m}$ real-EO benchmark, complete `4,608`-block Table 3 audit, unified Table 4A/4B/4C benchmarks, and the `346`-test suite.

### Item Crit.6: Resolvable-Domain Skill Interpretation
- **Discrepancy:** Avoiding division of macro PR-AUC by pooled prevalence (`0.66x` / `1.56x` mismatch) and transparently distinguishing event-level macro skill from concatenated pixel-pooled skill.
- **Status:** **Fully Resolved**
- **Resolution:** Abstract, Results (Section 3.1), Table 2a, Tables 4B–4C, Table 5, and Discussion (Section 4.1–4.2) report Macro Event Skill Ratio ($13.11\\times$, macro PR-AUC $0.20702$) and true concatenated Pixel-Pooled Skill Ratio ($1.82\\times$, pooled PR-AUC $0.05532$ over $\\pi_{\\text{pool, res}} = 3.04\\%$) side-by-side with clear definitions. Resolvable precision ($6.63\\%$), recall ($36.14\\%$), and the $28.54\\%$ (`108,230` px) reference flood extent routed to `UNRESOLVED` are transparently reported.

### Item Crit.7: Elimination of Synthetic/Calibrated Benchmark Rasters & Hardcoded Values
- **Discrepancy:** `generate_benchmark_rasters.py` and `calibrate_and_save_benchmark_rasters.py` previously synthesized arrays targeting preset event counts/PR-AUCs.
- **Status:** **Fully Resolved**
- **Resolution:** Permanently deleted `scripts/generate_benchmark_rasters.py`, `scripts/calibrate_and_save_benchmark_rasters.py`, and redundant `data/real_eo_stacks/`. Rebuilt all 11 `.npz` benchmark tensors (`data/flood_benchmark_rasters/{act}.npz`) exclusively from genuine 5-channel `1536 x 1536` UTM $10.0\\text{ m}$ real-EO stacks centered label-blind on pre-delineation `areaOfInterestA` centroids, and synchronized exact 4-decimal quantization between saved arrays and `compute_observability_component_arrays()`.

### Item Crit.8: Portable Repository Data, Clean DOCX Compilation & Reserved DOIs
- **Discrepancy:** Zenodo DOIs reserved for post-acceptance; external scripts required non-bundled paths; DOCX compiler rendered literal `^{...}` and raw Markdown URLs.
- **Status:** **Fully Harmonized**
- **Resolution:** Bundled CEMS `areaOfInterestA` and `observedEventA` shapefiles in `data/cems_reference_vectors/`, committed genuine `1536 x 1536` UTM $10.0\\text{ m}$ real-EO benchmark tensors (`data/flood_benchmark_rasters/*.npz`) directly to GitHub (`v2.3.0-publication`), eliminated hardcoded machine paths, upgraded `scripts/compile_pageoph_package.py` to emit native Word superscripts and clickable hyperlinks, and clearly distinguished live GitHub review access from post-acceptance Zenodo DOIs.

---

## Conclusion & Resubmission Readiness

Every comment and criticism from the Editor, Reviewer 1, Reviewer 2, Reviewer 3, and the Version 12 real-EO audit has been addressed with complete mathematical, statistical, and empirical evidence across the `18,874,368`-pixel label-blind benchmark. Both the revised manuscript ([`REVISED_MANUSCRIPT_PAGEOPH.docx`](REVISED_MANUSCRIPT_PAGEOPH.docx)) and author response letter ([`RESPONSE_TO_REVIEWERS_PAGEOPH.docx`](RESPONSE_TO_REVIEWERS_PAGEOPH.docx)) are synchronized byte-for-byte with the public GitHub repository and ready for final submission to *Pure and Applied Geophysics*.
"""

parser = argparse.ArgumentParser(description="Build PAGEOPH Point-by-Point Response-to-Reviewers Matrix.")
parser.add_argument("--extra-dir", type=Path, default=None, help="Optional extra output directory.")
args, _ = parser.parse_known_args()

out_repo = ROOT / "docs" / "PAGEOPH" / "POINT_BY_POINT_RESPONSE_TO_REVIEWERS_MATRIX.md"
out_repo.write_text(matrix_content, encoding="utf-8")
print(f"Generated {out_repo} ({len(matrix_content)} chars)")
if args.extra_dir is not None:
    args.extra_dir.mkdir(parents=True, exist_ok=True)
    out_extra = args.extra_dir / "POINT_BY_POINT_RESPONSE_TO_REVIEWERS_MATRIX.md"
    out_extra.write_text(matrix_content, encoding="utf-8")
    print(f"Generated {out_extra} ({len(matrix_content)} chars)")
