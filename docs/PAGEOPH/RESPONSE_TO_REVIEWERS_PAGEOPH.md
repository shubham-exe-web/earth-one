# Point-by-Point Response to Editor and Reviewer Comments

**Manuscript Title:** Observability-Aware Satellite Flood Inundation Mapping: Quantifying Multi-Modal Evidence Fusion, Physical Ambiguity, and Abstention Across Multi-Continent Regimes  
*(Formerly: "Earth One Flood: Autonomous Multimodal Flood Detection with Physics-Gated Evidence Fusion and Observability-Aware Uncertainty")*  
**Authors:** Shubham Sharma (Sole Author)  
**Journal:** *Pure and Applied Geophysics* (Springer Nature)  
**Tracking Number / Decision:** Revise and Resubmit (Major Revision)  

---

## Executive Response to Editor Alexander Rabinovich and Guest Editor Rana Muhammad Adnan Ikram

Dear Dr. Alexander Rabinovich and Dr. Rana Muhammad Adnan Ikram,

We express our sincere gratitude to the Editorial Board, reviewers, and technical auditors for their incisive scientific scrutiny. Following the latest comprehensive technical audit of our acquisition timing, meteorology, configuration management, PR-AUC estimator symmetry, and baseline matching, we have executed all seven recommended scientific corrections directly in the repository pipeline before revising the manuscript prose and tables:

1. **Sentinel-1 Acquisition Timing, Strict Orbit/Pass Repeat Matching & Polygon Overlap (`scripts/extract_real_eo_validation_stacks.py`, Table 1):**  
   - Post-event Sentinel-1 RTC scenes are now anchored strictly to each CEMS `reference_datetime` (rather than nominal date strings), requiring identical `sat:relative_orbit`, identical `sat:orbit_state` (`ascending`/`descending`), a $5.5\text{–}24.5\text{ d}$ repeat-pass baseline (`6/12/24 d`), and Shapely true footprint polygon intersection (`pair_geom_cov >= 0.80` preferred within $72\text{ h}$; `0.45` floor to avoid slivers like `EMSR357` orbit 48 at $2.6\%$ overlap while retaining `EMSR357` orbit 85 at $48.09\%$).  
   - Exact signed ($\Delta t = t_{\text{S1}} - t_{\text{ref}}$) and absolute ($|\Delta t|$) time offsets are now reported from UTC metadata in Table 1 (`-4.79 h` EMSR439, `-6.32 h` EMSR629, `-17.30 h` EMSR548, `-5.62 h` EMSR348, `-17.11 h` EMSR468, `-5.40 h` EMSR517, `-40.24 h` EMSR464, `+54.34 h` EMSR357, `-4.16 h` EMSR445, `-109.96 h` EMSR567, `+67.33 h` EMSR286).  
   - Explicit pre-specified temporal sensitivity cohorts are evaluated in Section 3.1b (`<=24h` primary $N=4$: Macro AP $0.20941 \rightarrow 0.22381$, Pooled AP $0.16146 \rightarrow 0.17819$; `<=48h` $N=5$: $0.16917 \rightarrow 0.18073$; `<=72h` $N=7$ excluding out-of-window `EMSR567`: $0.14010 \rightarrow 0.17819$ [$+27.2\%$]; complete 8-event pool: $0.14379 \rightarrow 0.17933$ [$+24.7\%$]).

2. **Causal Sentinel-2 Lookback & Strictly Antecedent Hourly ERA5 Precipitation (`Table S5`, Section 2.2):**  
   - Fixed Sentinel-2 retrieval strictly to causal lookback $0 \le t_{\text{S1, post}} - t_{\text{S2}} \le 8\text{ days}$ relative to the selected S1 post-event timestamp (`19.33 h` to `187.63 h`), flagging zero-clear-sky scenes (`EMSR629`, `EMSR548`, `EMSR357`) for deterministic SAR-only fallback.  
   - Fixed precipitation retrieval strictly to antecedent hourly Open-Meteo ERA5 sums $P_{72\text{h}}(t) = \sum_{h=t-72}^{t-1} P_h$ ending before the S1 acquisition hour (updating Vietnam `EMSR464` to `$564.2\text{ mm}$`, $Z_{\text{rain}} = +5.558$), clarified live Open-Meteo ERA5 API provenance vs. optional CDS/IMERG adapters (`src/earth_one/flood_rainfall.py`), and added **Supplementary Table S5** logging S1 post, S2 causal time, gap, clear fraction, and ERA5 windows across all 11 events.

3. **Operative 10 m Configuration Reconciliation (`configs/flood/v2.3_operative_utm10m/operative_config.json`, `validation_manifest_1536_utm10m.json`):**  
   - Preserved legacy `v1.0` freeze metadata untouched (`configs/flood/frozen_v1.0/*`, `flood_engine_frozen_v1.0_manifest.json`), created one shared `10.0 m` / `1536 x 1536` operative configuration (`configs/flood/v2.3_operative_utm10m/operative_config.json`, SHA-256 `0135143b...`, loaded via `load_operative_flood_config()`), and emitted `results/flood_v1.0/validation_manifest_1536_utm10m.json` with git commit, config SHA-256, and UTC timestamps.

4. **Clearer Skill-Ratio Definitions:**  
   - Explicitly separated **Pooled Skill Ratio** ($SR_{\text{pool}} = \text{AP}_{\text{pool}} / \pi_{\text{pool}}$: $2.53\times$ full / $1.82\times$ resolvable) from **Mean Event-Level Skill Ratio** ($\overline{SR}_{\text{event}} = \frac{1}{N}\sum \text{AP}_i/\pi_i$: $28.80\times$ full / $16.40\times$ resolvable) and direct ratio $\text{AP}_{\text{macro}} / \bar{\pi}$ ($7.16\times$ / $5.07\times$).

5. **Unified PR-AUC Estimator (`sklearn.metrics.average_precision_score`) & Paired Block-Bootstrap Convergence ($B = 2,000$):**  
   - Unified all point estimates and bootstrap replicates on exact stepwise `average_precision_score` (`compute_exact_average_precision` & `build_block_ap_histograms` verified to $1.11 \times 10^{-16}$ against scikit-learn), eliminating the binary-curve trapezoidal inflation on Otsu and fixing `EMSR464`'s CI centering (`+0.00016 [+0.0000, +0.0003]`).  
   - Verified bootstrap convergence across $B \in \{500, 1000, 2000\}$ ($64 \times 64$ blocks $= 640\text{ m} \times 640\text{ m}$ matching the $90.73\%$ sill SAR decorrelation range at $640\text{ m}$) using identical resampled blocks for full vs. resolvable domains.

6. **Fair Matched-Coverage Otsu Controls (`Table 4B`):**  
   - Added `Otsu Score Top-k Retention` ($0.09511$ macro / $0.08429$ pooled AP, $5.03\%$ prec., $87.98\%$ rec., `4,831,741` FP, `17.51x` bias) and `Otsu + Observability Mask (O >= 0.50)` ($0.11365$ macro / $0.08589$ pooled AP, $5.94\%$ prec., $78.70\%$ rec., `3,348,005` FP, `13.25x` bias) directly in Table 4B alongside Precision & Recall.

7. **Balanced Claims & Discussion Revisions:**  
   - Reframed Abstract, Section 1, Section 4.1, and Conclusions around **selective mapping, event-level Macro AP gain ($+24.7\%$: $0.14379 \rightarrow 0.17933$), and $56.8\%\text{–}91.6\%$ false-alarm reduction (`1,445,569` px vs. `3.35M`–`6.68M` Otsu and `17.12M` Mode A)**, while transparently highlighting that: (a) Otsu maintains higher pooled PR-AUC (`0.06520–0.08589`) and recall (`71.47%–87.98%` vs. `45.08%`), whereas on $\le 24\text{ h}$ pairs (`N=4`) `Mode B + O >= 0.50` leads on *both* Macro (`0.22381`) and Pooled AP (`0.17819`); (b) terrain slope/relief drives ranking lift while `S_scale`/`W_water` act as conservative abstention safeguards; (c) cross-event $\bar{O}$ does not correlate linearly with performance ($p \ge 0.531$); (d) `EMSR464` contributes `68.3%` (`987,985`) of held-out FPs; and (e) cohort-level generalization remains bounded by $N=8$ events.

---

### Summary Responses to Original Reviewer Points (Updated for Version 14 Numbers)

- **Reviewer 1 (Prose, Math, Maps):** All 11 events have exact UTC timing (`Table 1`, `Table S5`), causal equations (`Section 2.2–2.5`, `Table S1`), and 4-panel maps (`Figures 3, S2, S3`), including updated Eastern ascending swath boundaries for `EMSR357` (`orb=85`, $48.23\%$ valid SAR).
- **Reviewer 2 Major 1–13 (Skill, BSS, CIs, Circularity, Cohort Split, Baselines, Abstention Cost, Provenance, Software Separation):**
  - **Table 2a (`18,874,368` px, `8` held-out events):** Full Macro AP $= 0.14379$ ($\overline{SR}_{\text{event}} = 28.80\times$), Pooled AP $= 0.05083$ ($SR_{\text{pool}} = 2.53\times$). Resolvable ($O \ge 0.50$, $46.07\%$, `8,695,125` px): Macro AP $= \mathbf{0.17933}$ ($+24.7\%$, $\overline{SR}_{\text{event}} = 16.40\times$, $8/8$ events above chance `1.85x–71.62x`), Pooled AP $= \mathbf{0.05623}$ ($+10.6\%$, $SR_{\text{pool}} = 1.82\times$).
  - **Table 2b:** Resolvable $TP = 121,072$, $FP = 1,445,569$, $FN_{\text{res}} = 147,529$, $TN_{\text{res}} = 6,980,955$ ($7.73\%$ prec., $45.08\%$ rec., $F_1 = 0.1319$, $\text{IoU} = 0.0706$, $5.83\times$ bias). Unresolved ($O < 0.50$, `10,179,243` px = $53.93\%$): $FN_{\text{unres}} = 110,562$ ($29.16\%$ of reference flood extent), $TN_{\text{unres}} = 10,068,681$ (zero discrepancy).
  - **Table 3 & Figure 4 (`18,874,368` px, $B=2,000$):** Precision separates from $1.15\%$ (Bin 1, AP $0.0090$, $1.17\times$) to $8.02\%\text{–}10.36\%$ (Bins 2–3, AP $0.0554\text{–}0.0706$) and $7.80\%$ (Bin 5, AP $0.0600$, $1.51\times$); exploratory Bin 1–5 $r = 0.5050$ ($p = 0.3855$); within-tile block correlation median $r = +0.210$ [$95\%$ CI $-0.301, +0.902$]; cross-event $p \ge 0.531$; isotonic calibration $BSS_{\text{cal}} = -2.1206$ (`BS_raw = 0.0418`).
  - **Tables 4A–4C ($46.07\%$ coverage):** Mode B + $O \ge 0.50$ (`0.17933` Macro AP, `1,445,569` FP) beats Mode A (`0.15686`, `17,118,330` FP), unconstrained Otsu (`0.08789`, `6,682,209` FP), matched Otsu Top-$k$ (`0.09511`, `4,831,741` FP), matched Otsu + $O \ge 0.50$ (`0.11365`, `3,348,005` FP), random retention (`0.14474`), water-only (`0.07715`), scale-only (`0.08498`), and validity-only (`0.15037`).
  - **Table 5 (Modern `N=5` vs Historical `N=3`):** Modern Macro AP $0.17126 \rightarrow 0.18617$ ($+8.7\%$), Pooled AP $0.02729 \rightarrow 0.02785$; Historical Macro AP $0.09800 \rightarrow 0.16792$ ($+71.4\%$), Pooled AP $0.13145 \rightarrow 0.16437$.
  - **Development Calibration (`N=3`):** $(0.20, 0.50)$ yields Macro $F_1 = 0.2705$, Pooled $F_1 = 0.7450$, `374,094` FP ($-4.8\%$ vs. `393,059`), $BSS(<0.50) = +0.04$ vs. $BSS(\ge 0.50) = +0.47$.
- **Reviewer 2 Minor (1–11) & Reviewer 3 Minor (1–11):** Sole authorship (`Shubham Sharma`), single operative config `operative_config.json`, GitHub repo [https://github.com/shubham-exe-web/earth-one](https://github.com/shubham-exe-web/earth-one) (`v2.3.0-publication`), native Word superscripts/hyperlinks, all metrics derived dynamically with zero synthetic arrays.

---

Sincerely,  
**Shubham Sharma** *(Sole & Corresponding Author)*  
School of Studies in Environmental Science, Pt. Ravishankar Shukla University, Raipur, India  
Email: `ss677997@gmail.com`
