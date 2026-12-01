# Observability-Aware Satellite Flood Inundation Mapping: Quantifying Multi-Modal Evidence Fusion, Physical Ambiguity, and Abstention Across Multi-Continent Regimes

**Shubham Sharma$^{1,*}$**  
$^{1}$ School of Studies in Environmental Science, Pt. Ravishankar Shukla University, Raipur, Chhattisgarh, 492010, India  
$^*$ Corresponding author: Shubham Sharma (`ss677997@gmail.com`); ORCID: [0009-0009-2451-3461](https://orcid.org/0009-0009-2451-3461)

---

## Abstract
Automated satellite flood inundation mapping typically evaluates classifiers under the implicit assumption that all geographic pixels are equally observable. In reality, spaceborne synthetic aperture radar (SAR) and multispectral optical sensors encounter severe physical constraints—including radar layover and shadow in steep relief, dynamic water fluctuations in intertidal mudflats, cloud decks, and narrow channels below sensor resolution. Here, we evaluate **Earth One Flood**, a physics-constrained, five-channel flood mapping framework combining Sentinel-1 RTC SAR, Sentinel-2 L2A imagery, 38-year JRC surface-water baselines, Copernicus GLO-30 DEM topography, and strictly antecedent hourly Open-Meteo ERA5 precipitation with an explicit **Continuous Observability Index ($O \in [0.0, 1.0]$)** and a tri-state decision contract (`FLOOD`, `NO_FLOOD`, or `UNRESOLVED` when $O < 0.50$). Rather than claiming universal ranking superiority over every unsupervised SAR heuristic under extreme monsoonal flooding, we test whether physical observability gating acts as an objective **selective-mapping and false-alarm-suppression mechanism** that isolates sensor blind spots and improves event-level detection trade-offs without post-hoc calibration.

We evaluated the framework across 11 Copernicus Emergency Management Service (CEMS) flood activations spanning five continents on **label-blind $1536 \times 1536$ pixel grids at $10.0\text{ m} \times 10.0\text{ m}$ local UTM resolution ($235.93\text{ km}^2$ per activation)** centered deterministically on pre-delineation `areaOfInterestA` centroids (`3` development events for calibration checks; `8` held-out events, `18,874,368` validation pixels). Post-event Sentinel-1 pairs were anchored directly to CEMS reference acquisition timestamps with strict relative-orbit and ascending/descending pass matching (`6–24 d` repeat-pass baselines) and causal Sentinel-2 lookback (`0–8 d`, Scene Classification Layer classes $\{4, 5, 6\}$). Using a single unified exact Average Precision estimator (`sklearn.metrics.average_precision_score`) for both point metrics and $64 \times 64$ block-bootstrap intervals ($640\text{ m}$ decorrelation scale, $B = 2,000$), development-cohort `EMSR629` (Pakistan Indus alluvial plain) achieved $0.84205$ PR-AUC ($0.84624$ resolvable, precision $71.52\%$, recall $80.92\%$, $F_1 = 0.7593$). Across the eight held-out activations (`18,874,368` px), gating to the resolvable domain ($O \ge 0.50$, $46.07\%$ coverage, `8,695,125` px) raised macro PR-AUC by **$+24.7\%$ from $0.14379$ to $0.17933$** (all $8/8$ events exceeding chance; **mean event-level skill ratio** $\overline{SR}_{\text{event}} = 16.40\times$ vs. $28.80\times$ full) and raised concatenated pixel-pooled PR-AUC by **$+10.6\%$ from $0.05083$ to $0.05623$** ($\text{pooled skill } SR_{\text{pool}} = 1.82\times$ vs. $2.53\times$ full; resolvable precision $7.73\%$, recall $45.08\%$, $F_1 = 0.1319$, while withholding $29.16\%$ or `110,562` reference flood pixels as `UNRESOLVED`). Sensitivity stratifications across temporal windows showed consistent observability-gated gains: in the strict primary $\le 24\text{ h}$ S1-to-reference subset ($N=4$), `Mode B + O >= 0.50` achieved the highest macro PR-AUC (`0.22381`, $+6.9\%$) and pooled PR-AUC (`0.17819`), outperforming unconstrained SAR Otsu (`0.10331` macro / `0.11265` pooled), SAR change (`0.18086` / `0.17489`), and linear blending (`0.21355` / `0.15344`). Across the full eight-event benchmark (`18,874,368` px), multiplicative `Mode B + O >= 0.50` reduced false alarms by **$91.6\%$ relative to additive linear blending** (`17,118,330 -> 1,445,569` px) and by **$78.4\%$ relative to unconstrained S1 Otsu** (`6,682,209` px), and still cut false alarms by **$56.8\%$–$70.1\%$** against fair matched-$46.07\%$-coverage Otsu controls (`Otsu + O >= 0.50`: `3,348,005` FP, `0.11365` macro AP; `Otsu Top-k`: `4,831,741` FP, `0.09511` macro AP), albeit with lower pooled PR-AUC (`0.05623` vs. `0.08429–0.08589`) and recall (`45.08%` vs. `78.70%–87.98%`) largely due to wet tropical croplands in Vietnam `EMSR464` (`987,985` FPs under `564.2 mm` rainfall). Matched-coverage ablation confirmed that topographic slope/relief gates (`T_terrain`, `G_geom`: `0.18220–0.18396` macro AP) drive ranking gains while narrow-channel (`S_scale`) and tidal (`W_water`) penalties trade minor macro AP reduction for conservative false-alarm suppression.

**Keywords:** Flood detection; Sentinel-1 SAR; Sentinel-2; Earth observation; Observability modeling; Abstention; Copernicus EMS; Pure and Applied Geophysics.

---

## 1. Introduction

Satellite remote sensing provides indispensable synoptic capability for rapid disaster assessment during extreme flood events (Schumann et al., 2018; DeVries et al., 2020). Spaceborne synthetic aperture radar (SAR), particularly the European Space Agency’s (ESA) Copernicus Sentinel-1 C-band constellation, represents the primary operational data source for flood delineation because microwave signals penetrate cloud decks and operate independently of solar illumination (Torres et al., 2012; Twele et al., 2016). When specular reflection off smooth, standing water surfaces scatters radar pulses away from the side-looking antenna, open floodwater appears as distinct dark regions with low backscatter coefficients ($\sigma^0_{\text{VV}} < -14\text{ dB}$, $\Delta\sigma^0_{\text{VV}} \le -2\text{ dB}$) (Boni et al., 2016; Giustarini et al., 2013). Complementary multispectral optical observations from Sentinel-2 MSI offer higher spatial resolution ($10\text{--}20\text{ m}$) and diagnostic water absorption indices (e.g., Modified Normalized Difference Water Index, MNDWI), though their operational utility is frequently curtailed by persistent storm clouds during monsoon depressions and cyclones (Drusch et al., 2012; Pekel et al., 2016).

Despite the proliferation of multi-modal machine learning algorithms and deep convolutional neural networks for flood detection (e.g., Bonavitacola et al., 2021; Mateo-Garcia et al., 2021; Rahman et al., 2021), standard evaluation protocols almost universally frame flood delineation as an unconstrained, binary pixel-level classification task: assigning every pixel to either `FLOOD` (`1`) or `NO_FLOOD` (`0`). This formulation rests on an implicit, physically untenable assumption: that every geographic pixel within a satellite scene is equally observable and physically interpretable.

Physically, this assumption breaks down across numerous real-world landscapes:
1. **Side-Looking Radar Geometry:** In steep alpine valleys and dissected topography, radar foreshortening, layover, and shadow obscure narrow river channels, creating geometric blind spots where backscatter is uninformative or permanently suppressed (Bauer-Marschallinger et al., 2022; Shen et al., 2019).
2. **Sub-Pixel Spatial Scale:** Small tributary channels, urban drainage canals, and fragmented water bodies narrower than the spatial resolution scale ($\sim 20\text{ m}$ width / $2$ pixels on a $10\text{ m}$ grid) produce mixed pixels where backscatter attenuation is insufficient to overcome background backscatter from vegetation or soil (DeVries et al., 2020).
3. **Dynamic Intertidal Ambiguity:** In low-lying coastal deltas, regular tidal fluctuations, intertidal mudflats, and aquaculture ponds exhibit backscatter characteristics that mirror anomalous floodwaters, confounding simple change detection against single pre-event scenes (Pekel et al., 2016; Bioresita et al., 2018).
4. **Permanent vs. Novel Inundation:** Natural seasonal water bodies, reservoirs, and perennial river channels naturally exhibit specular radar reflection; classifying them as floods introduces large false positive biases unless gated by multi-decadal hydrological water occurrence climatologies.

When an automated model evaluates a satellite scene over such unobservable terrain, an algorithm forced into a binary classification choice encounters fundamental physical limitations: it must either produce a false alarm (e.g., mistaking a radar shadow on a mountain slope for standing water) or emit a false negative (failing to detect water in a narrow, shadowed gorge), declaring dry ground when the sensor was effectively blind. Operational disaster mapping systems have increasingly recognized this challenge. A prominent milestone is the European Commission's Copernicus Global Flood Monitoring (GFM) service, which operates an automated processing pipeline over global Sentinel-1 SAR streams (Bauer-Marschallinger et al., 2022). GFM integrates an ensemble likelihood approach (TU Wien, DLR, and LIST algorithms) alongside static and dynamic advisory flags and exclusion masks for radar shadow, layover, low-backscatter sand/asphalt, and permanent water. The scientific focus of the present work lies in explicitly separating *algorithmic flood evidence* from *physical sensor observability*: the Earth One Observability Index ($O$) parameterizes the electromagnetic and geometric capacity of spaceborne instruments to resolve surface inundation without ambiguity (integrating slope distortion, $50\text{ m} \times 50\text{ m}$ local relief roughness, coastal intertidal dynamics, sub-pixel channel scale relative to a $20\text{ m}$ threshold, and sensor/DEM validity) and formalizes that observability into a mutually exclusive tri-state decision contract (`FLOOD`, `NO_FLOOD`, `UNRESOLVED`).

### The Present Study & Testable Hypothesis
To evaluate observability-aware mapping rigorously on real multi-sensor Earth observation stacks without synthetic calibration or post-hoc threshold overfitting, **Earth One Flood** combines physics-constrained evidence fusion, biophysical regime routing, an explicit **Continuous Observability Index ($O \in [0.0, 1.0]$)**, and a **Resolution-Aware Tri-State Interpretation Contract**:
$$\text{Decision}(p) = \begin{cases} \text{FLOOD} & \text{if } O(p) \ge 0.50 \land S(p) \ge 0.20 \\ \text{NO\_FLOOD} & \text{if } O(p) \ge 0.50 \land S(p) < 0.20 \\ \text{UNRESOLVED} & \text{if } O(p) < 0.50 \end{cases}$$
The state `UNRESOLVED` explicitly denotes an *observational limitation of the remote sensing system*, refusing to convert a sensor blind spot or missing swath edge into a misleading dry-land assertion.

We frame this study around **one testable scientific hypothesis**:
> *In satellite remote sensing of flood inundation, multiplicative physical evidence gating combined with an explicit Continuous Observability Index ($O \ge 0.50$) serves as an objective selective-mapping and false-alarm-suppression mechanism—isolating sensor blind spots, improving event-level ranking fidelity (`Macro PR-AUC`), and sharply curtailing upland and shadow false alarms compared to unconstrained linear blending and single-channel SAR thresholding across multi-continent campaigns—while openly exposing regime-specific trade-offs in recall, pooled PR-AUC, and extreme tropical cropland wetness.*

---

## 2. Materials and Methods

### 2.1 External Earth Observation Data, Master Cohort Specification, and Operative Configuration
All satellite Earth observation layers were queried programmatically via standard SpatioTemporal Asset Catalog (STAC) interfaces (Microsoft Planetary Computer STAC API) and reprojected onto the exact local Universal Transverse Mercator (UTM / WGS 84 datum) coordinate reference system of each Copernicus activation centroid (Table 1; Zones `EPSG:32618` through `EPSG:32756`).

To prevent window-selection leakage, target evaluation windows were defined strictly **label-blind** via `choose_unbiased_aoi_utm_grid()` in `scripts/extract_real_eo_validation_stacks.py`: each tile is centered deterministically on the geometric centroid of the pre-delineation Copernicus Emergency Management Service operational request boundary (`{ACT}_area_of_interest_a.shp`), without inspecting flood polygons (`{ACT}_observed_event_a.shp`). Each tile was snapped to $10.0\text{ m}$ metric UTM coordinates on an integer-snapped $1536 \times 1536$ pixel grid ($15.36\text{ km} \times 15.36\text{ km} = 235.93\text{ km}^2$ per activation; `2,359,296` pixels/activation; `18,874,368` held-out validation pixels across $N=8$ events) prior to computing metric slopes, $5 \times 5$ ($50\text{ m} \times 50\text{ m}$) local relief, Euclidean valley widths, model evidence scores, and spatial semivariograms. All 11 unbiased tiles intersect verified CEMS flood polygons (`614` to `1,053,337` flood reference pixels per activation).

![Figure 1. Earth One Flood Architecture and Component Dependency Diagram](../figures/figure_1_architecture.png)
**Figure 1.** End-to-end architectural workflow and component dependency diagram for Earth One Flood. Satellite observations and physical baselines feed into two distinct analytical branches: Gated Evidence Fusion (candidate score $S_{\text{candidate}}$) and Continuous Observability Modeling (pixel interpretability $O$), which intersect exclusively at the Tri-State Decision Contract.

![Figure 2. Geographic Distribution of 11 Copernicus EMS Flood Study Sites Across 5 Continents](../figures/figure_2_global_study_sites.png)
**Figure 2.** Global geographic distribution of all 11 Copernicus EMS Rapid Mapping activations across five continents. Orange squares denote the three-event development cohort (`EMSR439`, `EMSR629`, `EMSR548`); green circles denote the eight-event held-out validation pool evaluated zero-shot without parameter tuning.

#### Operative 10 m Configuration Reconciliation vs. Historical `v1.0` Archive
To maintain complete reproducibility without overwriting historical release provenance, the legacy `v1.0` freeze metadata (`configs/flood/frozen_v1.0/` and `results/flood_v1.0/flood_engine_frozen_v1.0_manifest.json`, commit `1079e36`, SHA-256 `89ae5282b21e4bef038c73b7226d847fc75c0f7739f66b850f3270f0c177f8c4`) and legacy $512 \times 512$ cohort archive (`results/flood_v1.0/frozen_cohort_manifest.json`) are preserved untouched, while all $1536 \times 1536$ UTM $10.0\text{ m}$ extraction, calibration, evaluation, ablation, and statistical pipelines read a single authoritative configuration file via `load_operative_flood_config()` in `src/earth_one/flood.py`:
- **Authoritative Operative Configuration:** `configs/flood/v2.3_operative_utm10m/operative_config.json` (SHA-256 `0135143bfc61a16a7729795a57e83aa051e3b7cae7b15256805214a841bcdebd`), specifying the $1536 \times 1536$ grid at $10.0\text{ m}$ UTM spacing, $5 \times 5$ ($50\text{ m} \times 50\text{ m}$) relief window, $20.0\text{ m}$ sub-pixel channel width threshold, strict $0\text{–}8\text{ d}$ causal Sentinel-2 lookback, strict `[5.5, 24.5]`-day same-orbit/pass Sentinel-1 repeat-pass baseline, $72\text{ h}$ strictly antecedent hourly Open-Meteo ERA5 window, operating thresholds ($T_{\text{det}} = 0.20, O_{\text{thresh}} = 0.50$), and unified PR-AUC estimator (`sklearn.metrics.average_precision_score`).
- **Authoritative Extraction & Validation Manifests:** `results/flood_v1.0/real_eo_extraction_manifest.json` and `results/flood_v1.0/validation_manifest_1536_utm10m.json` (`schema = earth_one_real_eo_5ch_utm10m_v3.1`), recording the Git commit hash, operative configuration SHA-256, STAC asset identifiers, UTC acquisition timestamps, Sentinel-1 orbit numbers, pass states, and SHA-256 bundle hashes.

#### Sentinel-1 Timing Anchoring, Strict Orbit Matching, and Polygon Overlap Verification
In automated STAC retrieval, matching post-event SAR solely by nominal calendar date or rectangular bounding boxes creates two pitfalls: (a) non-optimal temporal gaps relative to the CEMS high-resolution reference acquisition ($t_{\text{ref}}$), and (b) false "full coverage" acceptance for tilted ascending/descending SAR swaths (for example, India `EMSR357` orbit 48 had $98.6\%$ rectangular STAC `bbox` overlap but only $2.6\%$ true geometric footprint intersection).

To eliminate both artifacts, `select_best_rtc_pair()` in `scripts/extract_real_eo_validation_stacks.py` enforces three formal selection rules:
1. **CEMS Reference Anchoring:** All post-event Sentinel-1 RTC candidates within $t_{\text{ref}} \pm 10\text{ d}$ are ranked by absolute time offset $|\Delta t| = |t_{\text{S1, post}} - t_{\text{ref}}|$ computed directly from UTC timestamps.
2. **True Polygon Intersection Coverage:** Footprint coverage is evaluated via Shapely polygon union intersection against the exact WGS 84 UTM tile polygon ($\ge 80\%$ pair overlap preferred within $|\Delta t| \le 72\text{ h}$; $\ge 45\%$ floor to retain legitimate half-swath coastal scenes such as `EMSR357` orbit 85 at $48.09\%$ pair overlap rather than empty swath slivers).
3. **Strict Repeat-Pass Pairing:** Every candidate post-event overpass must be paired with a pre-event scene acquired on the identical `sat:relative_orbit` and identical `sat:orbit_state` (`ascending` or `descending`) strictly $5.5\text{–}24.5\text{ days}$ ($6$, $12$, or $24\text{ d}$ exact Sentinel-1 repeat cycle) prior to $t_{\text{S1, post}}$.

Because operational CEMS campaigns and Sentinel-1 orbital tracks are not always synchronous globally, we pre-specified explicit temporal sensitivity windows: **Primary Window** ($|\Delta t| \le 24\text{ h}$, $N=4$ held-out events), **Sensitivity Windows** ($|\Delta t| \le 48\text{ h}$, $N=5$; $|\Delta t| \le 72\text{ h}$, $N=7$), and an **Out-of-Window Sensitivity Flag** ($|\Delta t| > 72\text{ h}$: Australia `EMSR567`, $\Delta t = -109.96\text{ h}$ [4.58 d prior to the Feb 28 RADARSAT-2/SPOT-7 CEMS reference], retained in the eight-event master validation table for cohort completeness while explicitly flagged and tested with/without inclusion in Section 3.1). Master cohort specifications and exact UTC acquisition separations are reported in **Table 1**.

**Table 1.** Master Cohort Specification, Selected Sentinel-1 Orbit/Pass Timestamps, CEMS Reference Anchors, and Temporal Windows across 11 Copernicus EMS Activations (`1536 x 1536` Local UTM at $10.0\text{ m}$).
| Activation & Country | Hydrologic Regime | UTM CRS | CEMS Reference Time (UTC) & Sensor | S1 Pre-Event Time (UTC) | S1 Post-Event Time (UTC) | S1 Orbit / Pass / Gap | $\Delta t = t_{\text{S1}} - t_{\text{ref}}$ ($|\Delta t|$) | Temporal Tier | Pos. Pixels ($\pi_{\text{full}}$) | Cohort Role |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **EMSR439** Bangladesh | Coastal Estuary / Tidal | `EPSG:32646` | 2020-05-24 04:36 (`Pléiades 0.5m`) | 2020-04-29 23:48:31 | 2020-05-23 23:48:32 | Orb 77 Desc (24 d) | $-4.79\text{ h}$ ($4.79\text{ h}$) | $\le 24\text{ h}$ Primary | $2,707$ ($0.11\%$) | Development |
| **EMSR629** Pakistan | Inland Riverine Mega | `EPSG:32642` | 2022-08-30 07:45 (`SPOT-6/7 1.5m`) | 2022-08-18 01:26:03 | 2022-08-30 01:26:03 | Orb 78 Desc (12 d) | $-6.32\text{ h}$ ($6.32\text{ h}$) | $\le 24\text{ h}$ Primary | $1,053,337$ ($44.65\%$) | Development |
| **EMSR548** Italy (Catania) | Inland Riverine Pluvial | `EPSG:32633` | 2021-10-26 10:14 (`Pléiades 0.5m`) | 2021-10-19 16:56:41 | 2021-10-25 16:55:57 | Orb 44 Asc (6 d) | $-17.30\text{ h}$ ($17.30\text{ h}$) | $\le 24\text{ h}$ Primary | $5,688$ ($0.24\%$) | Development |
| **EMSR348** Mozambique | Coastal Estuarine Tidal | `EPSG:32737` | 2019-03-20 08:45 (`WV-2 0.5m`) | 2019-03-14 03:08:27 | 2019-03-20 03:08:01 | Orb 6 Desc (6 d) | $-5.62\text{ h}$ ($5.62\text{ h}$) | $\le 24\text{ h}$ Primary | $123,660$ ($5.24\%$) | Held-Out ($H$) |
| **EMSR468** Italy (Tanaro) | Steep Alpine Pluvial | `EPSG:32632` | 2020-10-04 10:30 (`SPOT-7 1.5m` + Aerial) | 2020-09-27 17:22:43 | 2020-10-03 17:23:24 | Orb 88 Asc (6 d) | $-17.11\text{ h}$ ($17.11\text{ h}$) | $\le 24\text{ h}$ Primary | $8,973$ ($0.38\%$) | Held-Out ($M$) |
| **EMSR517** Germany (Moselle) | Temperate Fluvial Basin | `EPSG:32632` | 2021-07-15 11:15 (`Pléiades 0.5m` + Aerial) | 2021-07-09 05:50:13 | 2021-07-15 05:51:04 | Orb 37 Desc (6 d) | $-5.40\text{ h}$ ($5.40\text{ h}$) | $\le 24\text{ h}$ Primary | $614$ ($0.03\%$) | Held-Out ($M$) |
| **EMSR464** Vietnam | Tropical Monsoon Pluvial | `EPSG:32648` | 2020-10-20 03:20 (`S2 10m` & `SPOT-6`) | 2020-10-06 11:05:44 | 2020-10-18 11:05:44 | Orb 128 Asc (12 d) | $-40.24\text{ h}$ ($40.24\text{ h}$) | $\le 48\text{ h}$ Sens. | $10,067$ ($0.43\%$) | Held-Out ($M$) |
| **EMSR357** India (Mahanadi) | Coastal / Riverine Delta | `EPSG:32645` | 2019-05-04 06:00 (`Cartosat-2 / WV-3`) | 2019-04-24 12:20:16 | 2019-05-06 12:20:16 | Orb 85 Asc (12 d) | $+54.34\text{ h}$ ($54.34\text{ h}$) | $\le 72\text{ h}$ Sens. | $90,804$ ($3.85\%$) | Held-Out ($H$) |
| **EMSR445** Ukraine (Prut) | Fluvial Valley | `EPSG:32635` | 2020-06-25 08:30 (`SPOT-6/7 1.5m`) | 2020-06-19 04:20:55 | 2020-06-25 04:20:22 | Orb 109 Desc (6 d) | $-4.16\text{ h}$ ($4.16\text{ h}$) | $\le 24\text{ h}$ Primary | $22,805$ ($0.97\%$) | Held-Out ($M$) |
| **EMSR567** Australia (Mary) | Inland Fluvial Basin | `EPSG:32756` | 2022-02-28 09:12 (`RS-2 3m / SPOT-7`) | 2022-02-11 19:14:07 | 2022-02-23 19:14:07 | Orb 147 Desc (12 d) | $-109.96\text{ h}$ ($109.96\text{ h}$) | $> 72\text{ h}$ Excluded* | $108,001$ ($4.58\%$) | Held-Out ($M$) |
| **EMSR286** Colombia (Cauca) | Dissected Alpine Valley | `EPSG:32618` | 2018-05-18 15:30 (`Pléiades 0.5m`) | 2018-05-09 10:49:45 | 2018-05-21 10:49:46 | Orb 142 Desc (12 d) | $+67.33\text{ h}$ ($67.33\text{ h}$) | $\le 72\text{ h}$ Sens. | $14,239$ ($0.60\%$) | Held-Out ($M_{\text{hist}}/H$) |

*Notes:* Held-out sub-cohorts (`N=8`) are partitioned chronologically into Modern (`M`, 2020–2022, $N=5$: `EMSR445`, `EMSR464`, `EMSR468`, `EMSR517`, `EMSR567`) and Historical (`H`, 2018–2019, $N=3$: `EMSR286`, `EMSR348`, `EMSR357`). Every tile measures $1536 \times 1536$ px at $10.0\text{ m}$ UTM ($235.93\text{ km}^2$; `2,359,296` px/event). For `EMSR357`, `orb=85 ascending` yields $48.23\%$ valid SAR coverage (`valid_sar_fraction = 0.4823`) on the Eastern swath; `EMSR567` ($-109.96\text{ h}$) exceeds $72\text{ h}$ and is evaluated separately in the temporal sensitivity analysis (Section 3.1b).

---

### 2.2 Satellite Preprocessing Workflows and Causal Constraints
1. **Sentinel-1 SAR RTC:** Radiometrically Terrain Corrected (`sentinel-1-rtc`) dual-polarization (VV and VH) Interferometric Wide (IW) products at $10.0\text{ m}$ local UTM linear $\sigma^0$ were paired under strict identical `sat:relative_orbit` and `sat:orbit_state` ($6\text{–}24\text{ d}$ pre-event cycle). Linear power validity ($\sigma^0_{\text{linear}} > 0$) was verified pixel-wise before logarithmic conversion to dB (`sar_valid_mask`).
2. **Causal Sentinel-2 MSI L2A ($0 \le t_{\text{S1}} - t_{\text{S2}} \le 8\text{ days}$):** Bottom-Of-Atmosphere (`sentinel-2-l2a`) tiles were restricted **strictly causally** to $[t_{\text{S1, post}} - 8\text{ d},\, t_{\text{S1, post}}]$ relative to the selected Sentinel-1 post-event timestamp ($t_{\text{S1, post}}$)—never allowing post-inference optical imagery to leak into operational scoring. Pixel-wise Scene Classification Layer (SCL) filtering admitted strictly clear surface classes $\{4\text{ [vegetation]}, 5\text{ [bare soil]}, 6\text{ [water]}\}$ (`opt_valid_mask`), masking classes $\{0, 1, 2, 3, 7, 8, 9, 10, 11\}$ (nodata, shadow, clouds, cirrus, unclassified, snow) so fully cloud-decked acquisitions (`s2_clear_fraction = 0.0000` in Pakistan `EMSR629`, Catania `EMSR548`, and India `EMSR357`) fall back deterministically to Sentinel-1 SAR without penalizing flood scores. Full causal S1–S2 gaps (`19.33 h` to `187.63 h`) and clear-sky fractions are logged in **Supplementary Table S5**.
3. **Topography (Copernicus DEM GLO-30):** Bilinearly resampled onto the exact $10.0\text{ m}$ UTM grid; slope $\theta$ (degrees) was computed at $10.0\text{ m}$ metric spacing and local relief roughness $\Delta h_{50\text{m}} = \max(h) - \min(h)$ was computed over a $5 \times 5$ pixel window ($50\text{ m} \times 50\text{ m}$).
4. **Permanent Water Prior (JRC Global Surface Water v1.3):** Nearest-neighbor resampled to $10.0\text{ m}$ local UTM (`jrc_valid_mask` tracked; 38-year occurrence $f_{\text{perm}} \in [0, 1]$; Pekel et al., 2016).
5. **Strictly Antecedent Hourly Meteorological Context (Open-Meteo ERA5 API):** For every activation, hourly total precipitation was queried live via the Open-Meteo Historical Weather Archive API (underlying ECMWF ERA5 reanalysis; Muñoz-Sabater et al., 2021) strictly over the **antecedent $72$-hour window ending immediately prior to the truncated UTC hour of Sentinel-1 acquisition**:
   $$P_{72\text{h}}(t_{\text{S1}}) = \sum_{h = t_{\text{hour}} - 72}^{t_{\text{hour}} - 1} P_h$$
   Site-specific standardized anomalies ($Z_{\text{rain}}$) were computed identically against a $30$-year (`1991–2020`) calendar-month $72\text{ h}$ climatology fetched from the same endpoint, using no future precipitation hours relative to $t_{\text{S1}}$. (Note: Standalone optional adapter support for local CDS ERA5-Land NetCDF files and NASA/JAXA GPM IMERG climatologies exists inside `src/earth_one/flood_rainfall.py`, but was *not* invoked in the 11-event API pipeline reported here.)

---

### 2.3 Gated Physical Evidence Fusion Formulation
Unlike unconstrained additive models that permit false alarms in physically impossible locations, Earth One adopts **Gated Physical Evidence Fusion**:
$$S_{\text{candidate}} = S_{\text{water}} \cdot M_{\text{novelty}} \cdot M_{\text{terrain}} \cdot M_{\text{rain}}$$

In traditional additive linear blending (`linear_blend` Mode A: $S = w_1 S_{\text{SAR}} + w_2 S_{\text{opt}} + w_3 (1 - f_{\text{perm}}) + w_4 M_{\text{terrain}}$), static terrain and novelty terms mathematically overwhelm $T_{\text{det}} = 0.20$ even on dry uplands, generating `17,118,330` false positive pixels (`46.06x` area bias across `18,874,368` pixels in Table 4A), compared to `1,542,068` false positives (`4.41x` area bias, $-91.0\%$ FP reduction) under unconstrained multiplicative `Mode B`.

#### 1. Direct Water Evidence ($S_{\text{water}} \in [0.0, 1.0]$)
For Sentinel-1 backscatter:
$$\Delta\sigma^0_{\text{VV}} = \sigma^0_{\text{VV, event}} - \sigma^0_{\text{VV, before}} \quad (\text{dB})$$
$$S_{\text{delta, VV}} = \text{clip}\left(\frac{-\Delta\sigma^0_{\text{VV}} - 2.0}{4.0}, 0.0, 1.0\right), \quad S_{\text{abs, VV}} = \text{clip}\left(\frac{-14.0 - \sigma^0_{\text{VV, event}}}{8.0} + 0.5, 0.0, 1.0\right)$$
$$S_{\text{SAR, VV}} = 0.60 S_{\text{delta, VV}} + 0.40 S_{\text{abs, VV}}$$
With cross-polarization VH (`S_delta,VH` identical, `S_abs,VH` threshold $-20.0\text{ dB}$):
$$S_{\text{SAR}} = 0.55 S_{\text{SAR, VV}} + 0.45 S_{\text{SAR, VH}}$$
For clear optical Sentinel-2 pixels ($\text{SCL} \in \{4, 5, 6\}$):
$$S_{\text{opt}} = 0.40\,\text{clip}(2.0 \cdot \text{NDWI} + 0.50, 0, 1) + 0.60\,\text{clip}(2.0 \cdot \text{MNDWI} + 0.50, 0, 1)$$
$$S_{\text{water}} = \begin{cases} \frac{w_{\text{SAR}} S_{\text{SAR}} + w_{\text{opt}} S_{\text{opt}}}{w_{\text{SAR}} + w_{\text{opt}}} & \text{if both valid } (w_{\text{SAR}}=0.35,\, w_{\text{opt}}=0.25) \\ S_{\text{SAR}} & \text{if only SAR valid} \\ S_{\text{opt}} & \text{if only optical valid} \end{cases}$$

#### 2. Hydrological Novelty Gate ($M_{\text{novelty}} \in [0.0, 1.0]$)
$$M_{\text{novelty}} = \text{clip}\left(1.0 - \frac{f_{\text{perm}}}{0.80}, 0.0, 1.0\right)$$
Zeroing perennial deep water ($f_{\text{perm}} \ge 0.80$); defaults to $1.0$ if `jrc_valid_mask == False`.

#### 3. Topographic Plausibility Gate ($M_{\text{terrain}} \in [0.0, 1.0]$)
$$M_{\text{terrain}} = \begin{cases} 1.0 & \text{if } \theta \le 8.0^\circ \\ \text{clip}\left(1.0 - \frac{\theta - 8.0^\circ}{7.0^\circ}, 0.0, 1.0\right) & \text{if } 8.0^\circ < \theta \le 15.0^\circ \\ 0.0 & \text{if } \theta > 15.0^\circ \end{cases}$$

#### 4. Meteorological Corroboration Gate ($M_{\text{rain}} \in [0.70, 1.00]$)
$$M_{\text{rain}} = 0.70 + 0.30 \times \text{clip}\left(0.60 \frac{P_{72\text{h}}}{100\text{ mm}} + 0.40 \frac{Z_{\text{rain}} + 1.0}{4.0}, 0.0, 1.0\right) \times \left(0.50 + 0.50 e^{-\Delta t_{\text{peak}} / 72\text{ h}}\right)$$

---

### 2.4 Biophysical Regime Routing
Pre-event terrain and occurrence descriptors computed over each $1536 \times 1536$ tile deterministically assign each site to `INLAND_RIVERINE_MEGA` (`EMSR629`), `INLAND_RIVERINE_PLUVIAL` (`EMSR548`, `EMSR468`, `EMSR517`, `EMSR445`, `EMSR567`, `EMSR286`), `COASTAL_ESTUARINE_TIDAL` (`EMSR439`, `EMSR348`, `EMSR464`, `EMSR357`), or `MIXED_UNCERTAIN` ($C < 0.60 \implies C = 0$), blending $S_{\text{final}} = (1 - C) S_{\text{global}} + C S_{\text{regime}}$ as specified in `src/earth_one/regime_router.py`.

---

### 2.5 Continuous Observability Index ($O$) and Resolution-Aware Contract
The Continuous Observability Index $O \in [0.0, 1.0]$ decomposes observational quality into five multiplicative factors:
$$O = S_{\text{scale}} \times W_{\text{water}} \times G_{\text{geom}} \times T_{\text{terrain}} \times D_{\text{validity}}$$
1. **Sensor and DEM Validity Indicator ($D_{\text{validity}} \in \{0, 1\}$):** $D_{\text{validity}} = (D_{\text{SAR}} \lor D_{\text{optical}}) \land D_{\text{DEM}}$. Across the 11 extractions (`results/flood_v1.0/real_eo_extraction_manifest.json`), `dem_valid_fraction == 1.0000` and `jrc_valid_fraction == 1.0000` everywhere, while `valid_sar_fraction == 1.0000` on 9/11 tiles, `0.9203` on Mozambique `EMSR348`, and `0.4823` on India `EMSR357` (Eastern ascending swath edge).
2. **Topographic Slope Penalty ($T_{\text{terrain}}$):** $T_{\text{terrain}} = \text{clip}(1.0 - \theta / 15.0^\circ, 0.0, 1.0)$.
3. **Radar Relief Roughness ($G_{\text{geom}}$):** $G_{\text{geom}} = \text{clip}(1.0 - \Delta h_{50\text{m}} / 150.0\text{ m}, 0.0, 1.0)$ over $5 \times 5$ ($50\text{ m} \times 50\text{ m}$) DEM relief.
4. **Intertidal Ambiguity Attenuation ($W_{\text{water}}$):** $W_{\text{water}} = 0.35$ if $(h \le 2.5\text{ m} \land 0.10 \le f_{\text{perm}} < 0.70)$, else $1.0$.
5. **Sub-Pixel Scale Factor ($S_{\text{scale}}$):** For valley pixels ($\theta \le 5^\circ \lor f_{\text{perm}} > 0$), $S_{\text{scale}} = \text{clip}(d_{\text{valley}} / 20.0\text{ m}, 0.50, 1.00)$ via Euclidean distance transform ($2\text{ px} = 20\text{ m}$ at $10\text{ m}$ spacing).

#### Development Calibration Sweep ($T_{\text{det}} = 0.20, O \ge 0.50$)
Executed strictly across the three development events (`EMSR439`, `EMSR629`, `EMSR548`; `7,077,888` pixels) via `scripts/calibrate_development_thresholds.py` (`results/flood_v1.0/development_calibration_sweep.json`), the pre-frozen operating point $(T_{\text{det}} = 0.20, O \ge 0.50)$ yielded development macro $F_1 = 0.2705$ and pooled $F_1 = 0.7450$ (`EMSR439`: $F_1 = 0.0000$, `213` FP; `EMSR629`: Prec $71.52\%$, Rec $80.92\%$, $F_1 = 0.7593$; `EMSR548`: Prec $2.96\%$, Rec $22.28\%$, $F_1 = 0.0522$), reducing development false positives by $4.8\%$ (`393,059 -> 374,094` px) and separating raw ranking Brier Skill Score from $+0.04$ ($O < 0.50$) to $+0.47$ ($O \ge 0.50$). Although the empirical development discrete maximum lay slightly higher at $(0.25, 0.70)$ (macro $F_1 = 0.2770$), $(0.20, 0.50)$ was retained zero-shot before evaluating the eight held-out activations.

#### Physical Variable Sharing
As detailed in Section 3.3, $M_{\text{terrain}}$ and $M_{\text{novelty}}$ inside $S_{\text{candidate}}$ model gravitational fluid pooling and historical water anomaly, whereas $T_{\text{terrain}}$, $G_{\text{geom}}$, $W_{\text{water}}$, and $S_{\text{scale}}$ inside $O$ model side-looking radar distortion, tidal mudflat ambiguity, and channel resolution; their individual marginal effects are isolated directly via controlled matched-coverage ablation (`Tables 4B–4C`). The tri-state partition ($F \cup N \cup U = \Omega$) guarantees zero affirmative false positives inside $O < 0.50$, with optional $2 \times 2$ morphological opening in discrete visualization rasters (`src/earth_one/flood_tristate.py`).

---

### 2.6 Unified PR-AUC Estimator, Dual Skill-Ratio Definitions, and Block-Bootstrap Convergence
To eliminate estimator discrepancies across scripts and uncertainty intervals:
1. **Single Authoritative PR-AUC Estimator:** Both point metrics (Tables 2a, 3, 4A–C, 5) and every block-bootstrap sample use identical exact stepwise Average Precision (`sklearn.metrics.average_precision_score` / matched cumulative block-histogram solver verified to $1.11 \times 10^{-16}$ machine epsilon via `compute_exact_average_precision()`).
2. **Explicit Separation of Pooled Skill Ratio vs. Mean Event-Level Skill Ratio:** Because per-event positive prevalences span nearly three orders of magnitude (`0.03%` in Germany `EMSR517` to `5.24%` in Mozambique `EMSR348`), averaging ratios of very sparse events diverges from pooled prevalence ratios. We therefore report both metrics unambiguously:
   $$\text{Pooled Skill Ratio } (SR_{\text{pool}}) = \frac{\text{AP}_{\text{pool}}}{\pi_{\text{pool}}}, \qquad \text{Mean Event-Level Skill Ratio } (\overline{SR}_{\text{event}}) = \frac{1}{N}\sum_{i=1}^N \frac{\text{AP}_i}{\pi_i}$$
   where $\text{AP}_{\text{pool}}$ concatenates all pixels across events and $\overline{SR}_{\text{event}}$ averages individual event skill ratios unweighted across $N$ events (contrast with direct macro ratio $\text{AP}_{\text{macro}} / \bar{\pi}$, also reported alongside summary totals).
3. **Paired Spatial Block Bootstrap & Convergence Verification ($B = 2,000$):** Empirical Matheron semivariograms computed on the exact $10.0\text{ m}$ local UTM Sentinel-1 $\Delta\sigma^0_{\text{VV}}$ fields across the eight held-out tiles (`results/flood_v1.0/observability_calibration.json`) reach $88.94\%$ of sill variance ($9.8318\text{ dB}^2$) at lag $480\text{ m}$ and cross the $90\%$ practical decorrelation threshold at lag **$640\text{ m}$** ($90.73\%$ of sill; $92.46\%$ at $960\text{ m}$), whereas Observability $O$ (sill $0.0728$) reaches $54.26\%$ of sill at $640\text{ m}$ due to kilometer-scale valley structure. We therefore apply **paired spatial block bootstrap resampling** ($B = 2,000$ replicates; $64 \times 64$ px blocks $= 640\text{ m} \times 640\text{ m}$; `576` blocks/tile, `4,608` blocks total), resampling the exact same spatial blocks simultaneously for full-domain and resolvable-domain $\Delta\text{AP} = \text{AP}_{\text{res}} - \text{AP}_{\text{full}}$ and verifying convergence across $B \in \{500, 1,000, 2,000\}$ (max CI-bound shift $< 0.006$ across all eight events, with tightly centered CIs).

---

## 3. Results

### 3.1 Multi-Regime Held-Out Evaluation and Temporal-Matching Sensitivity
Across all **eight held-out unseen validation events (`18,874,368` pixels total)**, unconstrained multi-modal fusion (`Mode B`) achieved a macro PR-AUC of **$0.14379$** ($\overline{SR}_{\text{event}} = 28.80\times$; direct $\text{AP}_{\text{macro}}/\bar{\pi} = 7.16\times$) and a concatenated pixel-pooled PR-AUC of **$0.05083$** ($SR_{\text{pool}} = 2.53\times$ against $\pi_{\text{pool}} = 2.01\%$). Restricting evaluation to the physically resolvable domain ($O \ge 0.50$, $46.07\%$ coverage, `8,695,125` pixels) increased **macro PR-AUC by $+24.7\%$ to $0.17933$** ($\overline{SR}_{\text{event}} = 16.40\times$; direct $\text{AP}_{\text{macro}}/\bar{\pi} = 5.07\times$, with **all $8$ of $8$ held-out events exceeding random chance**, range $1.85\times\text{--}71.62\times$) and increased **concatenated pixel-pooled PR-AUC by $+10.6\%$ to $0.05623$** ($SR_{\text{pool}} = 1.82\times$ against $\pi_{\text{pool, res}} = 3.09\%$) (**Table 2a**, Figure 3, Supplementary Figures S2–S3):
- In **Ukraine Prut (`EMSR445`, $\Delta t = -4.16\text{ h}$)**, AP reached $0.51972$ full ($53.77\times$ chance) and $0.54075$ resolvable ($40.25\times$; $\Delta\text{AP} = +0.02103\;[+0.0133, +0.0303]$; precision $30.11\%$, recall $96.84\%$, $F_1 = 0.4593$).
- In **Italy Tanaro (`EMSR468`, $\Delta t = -17.11\text{ h}$)**, abstaining on $96.7\%$ steep alpine terrain lifted AP from $0.12505$ to $0.15365$ ($\Delta\text{AP} = +0.02861\;[+0.0108, +0.0493]$; precision $17.73\%$, $F_1 = 0.1792$, area bias $1.02\times$).
- In **India Mahanadi (`EMSR357`, $\Delta t = +54.34\text{ h}$, orb 85 ascending)**, excluding coastal mudflats and the missing Western S1 swath edge (`valid_sar = 0.4823`) lifted AP from $0.12134$ to $0.18508$ ($\Delta\text{AP} = +0.06374\;[+0.0506, +0.0791]$; precision $18.85\%$, $F_1 = 0.2672$).
- In **Colombia Cauca (`EMSR286`, $\Delta t = +67.33\text{ h}$)**, abstaining on $99.1\%$ precipitous canyon relief lifted AP from $0.01354$ to $0.15863$ ($\Delta\text{AP} = +0.14508\;[+0.0397, +0.2545]$).

**Table 2a.** Event Ranking Performance (Unified `average_precision_score`), Prevalence, and Dual Skill Ratios across Held-Out Validation Events ($N = 8$) and Development Reference Cohort ($N = 3$).
| Activation & Country | $\Delta t$ (h) & Tier | Full Prev. ($\pi_{\text{full}}$) | AP (Full) | Event Skill ($SR_i$) | Res. Pixels ($N_{\text{res}}$) | Res. Prev. ($\pi_{\text{res}}$) | AP (Res.) | $\Delta\text{AP}$ [$95\%\text{ CI}$] | Res. Event Skill ($SR_i$) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Held-Out Validation Pool (N = 8):** | | | | | | | | | |
| **EMSR348** (Mozambique) | $-5.62$ ($\le 24\text{h}$) | $5.24\%$ | $0.15911$ | $3.04\times$ | $1,956,548$ | $5.15\%$ | $0.16005$ | $+0.00095$ [$-0.0056, +0.0058$] | $3.11\times$ |
| **EMSR468** (Italy Tanaro) | $-17.11$ ($\le 24\text{h}$) | $0.38\%$ | $0.12505$ | $32.88\times$ | $77,847$ | $5.41\%$ | $0.15365$ | $+0.02861$ [$+0.0108, +0.0493$] | $2.84\times$ |
| **EMSR517** (Germany Moselle) | $-5.40$ ($\le 24\text{h}$) | $0.03\%$ | $0.03375$ | $129.69\times$ | $1,002,539$ | $0.06\%$ | $0.04079$ | $+0.00704$ [$+0.0000, +0.0209$] | $71.62\times$ |
| **EMSR464** (Vietnam) | $-40.24$ ($\le 48\text{h}$) | $0.43\%$ | $0.00822$ | $1.93\times$ | $2,061,645$ | $0.45\%$ | $0.00838$ | $+0.00016$ [$+0.0000, +0.0003$] | $1.85\times$ |
| **EMSR357** (India Mahanadi) | $+54.34$ ($\le 72\text{h}$) | $3.85\%$ | $0.12134$ | $3.15\times$ | $892,262$ | $6.17\%$ | $0.18508$ | $+0.06374$ [$+0.0506, +0.0791$] | $3.00\times$ |
| **EMSR445** (Ukraine Prut) | $-4.16$ ($\le 24\text{h}$) | $0.97\%$ | $0.51972$ | $53.77\times$ | $1,588,507$ | $1.34\%$ | $0.54075$ | $+0.02103$ [$+0.0133, +0.0303$] | $40.25\times$ |
| **EMSR567** (Australia Mary)* | $-109.96$ ($> 72\text{h}^*$) | $4.58\%$ | $0.16956$ | $3.70\times$ | $1,093,570$ | $7.02\%$ | $0.18729$ | $+0.01773$ [$+0.0075, +0.0295$] | $2.67\times$ |
| **EMSR286** (Colombia Cauca) | $+67.33$ ($\le 72\text{h}$) | $0.60\%$ | $0.01354$ | $2.24\times$ | $22,207$ | $2.72\%$ | $0.15863$ | $+0.14508$ [$+0.0397, +0.2545$] | $5.84\times$ |
| **Validation Macro / Mean Ev. Skill** | — | **$\bar{\pi}=2.01\%$** | **$0.14379$** | **$\overline{SR}_{\text{event}}=28.80\times$** | **$1,086,891$** | **$\bar{\pi}=3.54\%$** | **$0.17933$** | **$+0.03554$ ($+24.7\%$)** | **$\overline{SR}_{\text{event}}=16.40\times$** |
| **Validation Concatenated Pool** | — | **$\pi_{\text{pool}}=2.01\%$** | **$0.05083$** | **$SR_{\text{pool}}=2.53\times$** | **`8,695,125`** | **$\pi_{\text{pool}}=3.09\%$** | **$0.05623$** | **$+0.00540$ ($+10.6\%$)** | **$SR_{\text{pool}}=1.82\times$** |
| *Development Cohort (N = 3; Ref.):* | | | | | | | | | |
| **EMSR439** (Bangladesh)† | $-4.79$ ($\le 24\text{h}$) | $0.11\%$ | $0.00675$ | $5.89\times$ | $1,995,208$ | $0.13\%$ | $0.02100$ | $+0.01425$ [$+0.0065, +0.0236$] | $16.67\times$ |
| **EMSR629** (Pakistan)† | $-6.32$ ($\le 24\text{h}$) | $44.65\%$ | $0.84205$ | $1.89\times$ | $2,304,444$ | $45.35\%$ | $0.84624$ | $+0.00419$ [$+0.0036, +0.0048$] | $1.87\times$ |
| **EMSR548** (Italy Catania)† | $-17.30$ ($\le 24\text{h}$) | $0.24\%$ | $0.01840$ | $7.63\times$ | $1,580,119$ | $0.32\%$ | $0.02023$ | $+0.00183$ [$-0.0008, +0.0055$] | $6.31\times$ |
| *Development Macro Mean* | — | *$15.00\%$* | *$0.28907$* | *$\overline{SR}_{\text{event}}=5.13\times$* | *$1,959,924$* | *$15.27\%$* | *$0.29582$* | *$+0.00675$* | *$\overline{SR}_{\text{event}}=8.28\times$* |

† Development activation; * `EMSR567` exceeds the $72\text{ h}$ window ($\Delta t = -109.96\text{ h}$) and is excluded from the $\le 72\text{ h}$ subset in Section 3.1b. Confidence intervals are paired $64 \times 64$ ($640\text{ m}$) block-bootstrap $95\%$ CIs ($B=2,000$; `seed=42`); direct $\text{AP}_{\text{macro}} / \bar{\pi}$ is $7.16\times$ (full) and $5.07\times$ (resolvable).

#### 3.1b Temporal-Matching Sensitivity Analysis ($\le 24\text{ h}, \le 48\text{ h}, \le 72\text{ h}$, vs. All 8 Events)
Stratifying the held-out pool strictly by physical S1-to-CEMS reference offset (`held_out_evaluation_summary.json`, `panel_a_baselines.json`) demonstrates that temporal mismatch strongly modulates absolute accuracy, yet observability filtering consistently raises Macro AP across every tier:
- **Primary $\le 24\text{ h}$ Cohort ($N=4$: `EMSR348`, `EMSR468`, `EMSR517`, `EMSR445`; `49.01%` coverage):** `Mode B` Macro AP climbs from $0.20941 \rightarrow \mathbf{0.22381}$ ($+6.9\%$) and Pooled AP climbs from $0.16146 \rightarrow \mathbf{0.17819}$ (precision $18.49\%$, recall $57.50\%$, `321,697` FP, withholding $18.70\%$ reference flood extent). Strikingly, on this strict $\le 24\text{ h}$ subset, `Mode B + O >= 0.50` outperforms every baseline on **both** Macro and Pooled AP: unconstrained S1 Otsu (`0.10331` macro / `0.11265` pooled, `3,196,586` FP), SAR Change (`0.18086` / `0.17489`, `1,041,868` FP), and Additive Mode A (`0.21355` / `0.15344`, `9,092,175` FP).
- **Sensitivity $\le 48\text{ h}$ ($N=5$, adding `EMSR464` at $-40.24\text{ h}$; `56.69%` coverage):** Macro AP climbs $0.16917 \rightarrow 0.18073$ ($+6.8\%$), while extreme tropical rainfall clutter in Vietnam depresses Pooled AP ($0.04442 \rightarrow 0.04383$) and overall precision ($5.78\%$, `1,309,682` FP).
- **Sensitivity $\le 72\text{ h}$ ($N=7$, excluding $>72\text{ h}$ `EMSR567`; `46.03%` coverage):** Macro AP climbs $0.14010 \rightarrow 0.17819$ ($+27.2\%$) and Pooled AP climbs $0.04537 \rightarrow 0.05232$ (precision $6.93\%$, recall $55.32\%$, `1,424,137` FP, withholding $29.26\%$).
- **Complete 8-Event Master Cohort (incl. `EMSR567`):** Macro AP $+24.7\%$ ($0.14379 \rightarrow 0.17933$), Pooled AP $+10.6\%$ ($0.05083 \rightarrow 0.05623$). Excluding out-of-window `EMSR567` therefore actually *strengthens* the relative macro AP lift ($+27.2\%$ vs. $+24.7\%$) while elevating recall ($55.32\%$ vs. $45.08\%$).

#### Tri-State Operational Confusion Matrix (Table 2b)
**Table 2b.** Tri-State Operational Decomposition at $T_{\text{det}} = 0.20, O \ge 0.50$ (`18,874,368` Held-Out Pixels).

**Panel A: Classification Performance within the Resolvable Domain ($O \ge 0.50$, `8,695,125` Pixels)**
| Activation & Country | Res. Pixels ($N_{\text{res}}$) | $TP$ | $FP$ | $FN_{\text{res}}$ | $TN_{\text{res}}$ | Precision [$95\%\text{ CI}$] | Recall [$95\%\text{ CI}$] | $F_1$ [$95\%\text{ CI}$] | IoU | Area Bias |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **EMSR348** (Mozambique) | $1,956,548$ | $51,095$ | $218,636$ | $49,644$ | $1,637,173$ | $18.94\%$ [$14.63, 23.53$] | $50.72\%$ [$45.22, 55.86$] | $0.2758$ | $0.1600$ | $2.68\times$ |
| **EMSR468** (Italy Tanaro) | $77,847$ | $764$ | $3,546$ | $3,451$ | $70,086$ | $17.73\%$ [$9.54, 26.48$] | $18.13\%$ [$12.96, 23.10$] | $0.1792$ | $0.0984$ | $1.02\times$ |
| **EMSR517** (Germany Moselle) | $1,002,539$ | $424$ | $51,535$ | $147$ | $950,433$ | $0.82\%$ [$0.00, 2.11$] | $74.26\%$ [$0.00, 85.53$] | $0.0161$ | $0.0081$ | $91.00\times$ |
| **EMSR464** (Vietnam) | $2,061,645$ | $7,374$ | $987,985$ | $1,952$ | $1,064,334$ | $0.74\%$ [$0.47, 1.05$] | $79.07\%$ [$72.23, 85.05$] | $0.0147$ | $0.0074$ | $106.73\times$ |
| **EMSR357** (India Mahanadi) | $892,262$ | $25,251$ | $108,724$ | $29,769$ | $728,518$ | $18.85\%$ [$14.94, 22.42$] | $45.89\%$ [$40.12, 51.83$] | $0.2672$ | $0.1542$ | $2.44\times$ |
| **EMSR445** (Ukraine Prut) | $1,588,507$ | $20,668$ | $47,980$ | $675$ | $1,519,184$ | $30.11\%$ [$20.53, 39.14$] | $96.84\%$ [$92.95, 98.77$] | $0.4593$ | $0.2981$ | $3.22\times$ |
| **EMSR567** (Australia Mary) | $1,093,570$ | $14,964$ | $21,432$ | $61,820$ | $995,354$ | $41.11\%$ [$30.01, 51.62$] | $19.49\%$ [$14.67, 24.48$] | $0.2644$ | $0.1524$ | $0.47\times$ |
| **EMSR286** (Colombia Cauca) | $22,207$ | $532$ | $5,731$ | $71$ | $15,873$ | $8.49\%$ [$1.68, 17.77$] | $88.23\%$ [$56.95, 98.59$] | $0.1550$ | $0.0840$ | $10.39\times$ |
| **Validation Total / Pooled** | **`8,695,125`** | **`121,072`** | **`1,445,569`** | **`147,529`** | **`6,980,955`** | **`7.73%`** | **`45.08%`** | **`0.1319`** | **`0.0706`** | **`5.83x`** |

**Panel B: Unresolved-Domain Abstention Accounting ($O < 0.50$, `10,179,243` Pixels)**
| Activation & Country | Unres. Pixels | Unres. Area (%) | Withheld Ref. Flood ($FN_{\text{unres}}$) | Withheld Non-Flood ($TN_{\text{unres}}$) | Withheld Flood (%) | Primary Physical Reason for Abstention |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **EMSR348** (Mozambique) | $402,748$ | $17.07\%$ | $22,921$ | $379,827$ | $18.54\%$ | Intertidal mudflats & partial S1 swath edge (`valid_sar=0.9203`) |
| **EMSR468** (Italy Tanaro) | $2,281,449$ | $96.70\%$ | $4,758$ | $2,276,691$ | $53.03\%$ | Severe alpine radar shadow & steep relief ($\theta > 15^\circ$) |
| **EMSR517** (Germany Moselle) | $1,356,757$ | $57.51\%$ | $43$ | $1,356,714$ | $7.00\%$ | Dissected Moselle gorge slopes & narrow tributaries |
| **EMSR464** (Vietnam) | $297,651$ | $12.62\%$ | $741$ | $296,910$ | $7.36\%$ | Upland hillslopes along western margin |
| **EMSR357** (India Mahanadi) | $1,467,034$ | $62.18\%$ | $35,784$ | $1,431,250$ | $39.41\%$ | Western S1 swath edge (`valid_sar=0.4823`) & coastal tidal flats |
| **EMSR445** (Ukraine Prut) | $770,789$ | $32.67\%$ | $1,462$ | $769,327$ | $6.41\%$ | Valley hillslopes & dissected foothill relief |
| **EMSR567** (Australia Mary) | $1,265,726$ | $53.65\%$ | $31,217$ | $1,234,509$ | $28.90\%$ | Dissected ridges & narrow creek networks |
| **EMSR286** (Colombia Cauca) | $2,337,089$ | $99.06\%$ | $13,636$ | $2,323,453$ | $95.77\%$ | Extreme canyon slopes ($\theta > 25^\circ$), layover & shadow |
| **Validation Total / Pooled** | **`10,179,243`** | **`53.93%`** | **`110,562`** | **`10,068,681`** | **`29.16%`** | **Physical swath limits, steep terrain shadow, & tidal ambiguity** |

*Notes:* Full-domain reconciled totals across all 8 activations equal `18,874,368` px ($TP = 121,072$; $FP = 1,445,569$; $FN = 258,091$; $TN = 17,049,636$), verified pixel-for-pixel by `scripts/evaluate_raster_masks.py`. Notice Vietnam `EMSR464` alone contributes $68.3\%$ (`987,985 / 1,445,569`) of all held-out false positives.

![Figure 3. Actual Georeferenced CEMS Vector Reference and Model Comparison](../figures/figure_3_spatial_prediction_vs_reference.png)
**Figure 3.** Georeferenced five-channel real Earth observation spatial comparisons on label-blind $10.0\text{ m}$ local UTM grids ($15.36\text{ km} \times 15.36\text{ km}$): (Row 1) `EMSR629` Pakistan Indus alluvial mega-flood (`EPSG:32642`); (Row 2) `EMSR468` Italy Tanaro alpine gorge (`EPSG:32632`); (Row 3) `EMSR567` Australia Mary River basin (`EPSG:32756`). Columns: (a) real Sentinel-1 $\Delta\sigma^0_{\text{VV}}$ (dB); (b) Continuous Observability Index $O$; (c) Tri-state output (`FLOOD` cyan, `NO_FLOOD` slate gray, `UNRESOLVED` orange); (d) CEMS Rapid Mapping vector flood boundaries (red).

---

### 3.2 Observability-Bin Reliability Audit across All `18,874,368` Pixels
Pooling all `18,874,368` pixels across the eight held-out tiles into five observability tiers (`4,608` blocks of $64 \times 64$ px $= 640\text{ m} \times 640\text{ m}$, $B = 2,000$ paired block-bootstrap replicates; `scripts/run_statistical_tests.py`) quantifies calibration and abstention across the entire domain without exclusion (**Table 3**, **Figure 4**):

**Table 3.** Complete Eight-Event Observability-Bin Reliability Audit (`18,874,368` Pixels; Exact `average_precision_score`; $B = 2,000$).
| Observability Bin ($O$) | Pixels | Area Frac. | Ref. Pos. ($\pi_i$) | $TP$ | $FP$ | Precision [$95\%\text{ CI}$] | Recall | PR-AUC [$95\%\text{ CI}$] | Norm. Skill | $BS_{\text{raw}}$ | $BS_{\text{cal}}$ | $BSS_{\text{cal}}$ |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Bin 1: $[0.00, 0.20)$** | $7,000,495$ | $37.1\%$ | $53,858$ ($0.77\%$) | $14$ | $1,207$ | $1.15\%$ [$0.39, 2.61$] | $0.03\%$ | $0.0090$ [$0.007, 0.011$] | $1.17\times$ | $0.0077$ | $0.0076$ | $-0.0003$ |
| **Bin 2: $[0.20, 0.40)$** | $2,189,126$ | $11.6\%$ | $46,093$ ($2.11\%$) | $6,507$ | $74,665$ | $8.02\%$ [$6.16, 9.99$] | $14.12\%$ | $0.0706$ [$0.052, 0.091$] | $3.35\times$ | $0.0226$ | $0.0207$ | $-0.0037$ |
| **Bin 3: $[0.40, 0.60)$** | $2,223,641$ | $11.8\%$ | $25,101$ ($1.13\%$) | $6,405$ | $55,426$ | $10.36\%$ [$7.62, 13.02$] | $25.52\%$ | $0.0554$ [$0.039, 0.073$] | $4.90\times$ | $0.0138$ | $0.0138$ | $-0.2338$ |
| **Bin 4: $[0.60, 0.80)$** | $1,673,420$ | $8.9\%$ | $24,492$ ($1.46\%$) | $4,939$ | $80,553$ | $5.78\%$ [$4.11, 7.60$] | $20.17\%$ | $0.0330$ [$0.024, 0.044$] | $2.26\times$ | $0.0218$ | $0.0275$ | $-0.9041$ |
| **Bin 5: $[0.80, 1.00]$** | $5,787,686$ | $30.7\%$ | $229,619$ ($3.97\%$) | $112,589$ | $1,330,217$ | $7.80\%$ [$6.56, 9.21$] | $49.03\%$ | $0.0600$ [$0.051, 0.070$] | $1.51\times$ | $0.1067$ | $0.1700$ | $-3.4630$ |

![Figure 4. Observability-Bin Reliability Audit across All 18,874,368 Held-Out Validation Pixels](../figures/figure_4_observability_calibration.png)
**Figure 4.** Complete observability-bin reliability audit across `18,874,368` pixels (`4,608` blocks of $64 \times 64$ px; $B = 2,000$). Precision rises sharply out of Bin 1 ($1.15\% \rightarrow 8.02\text{–}10.36\%$ in Bins 2–3, $7.80\%$ in Bin 5) while PR-AUC climbs from $0.0090$ (near chance) in Bin 1 to $0.0554\text{–}0.0706$ across intermediate and open tiers.

Key empirical takeaways from **Table 3** and `observability_calibration.json`:
1. **Bottom-Tier Blind-Spot Isolation:** In Bin 1 ($O < 0.20$, `37.1%` of pixels), only `1,221` raw flood alarms occur (`14` $TP$, precision `1.15%`, AP `0.0090`, $1.17\times$ chance—near random noise). Moving into $O \ge 0.20$ restores signal separation ($5.78\%\text{–}10.36\%$ precision, AP $0.0330\text{–}0.0706$).
2. **Non-Monotonicity and Absence of Linear Cross-Event Trend:** Across Bins 1–5 ($df = 3$), precision yields Pearson $r = 0.5050$ ($p = 0.3855$) and Spearman $\rho = 0.2000$ ($p = 0.7471$); AP yields $r = 0.4134$ ($p = 0.4890$) and $\rho = 0.3000$ ($p = 0.6238$). At event scale ($N = 8$, **Supplementary Table S4**), mean event observability $\bar{O}$ does **not** correlate significantly with Full PR-AUC ($r = +0.246, p = 0.556$; $\rho = +0.167, p = 0.693$), Resolvable PR-AUC ($r = +0.034, p = 0.936$; $\rho = 0.000, p = 1.000$), or Skill Ratios ($\rho = -0.190$ to $-0.262, p \ge 0.531$). Similarly, within-tile $640\text{ m}$ block correlation yields median $r = +0.210$ ($95\%$ CI $[-0.301, +0.902]$, $1,765/2,000$ valid draws), spanning zero. Re-binning into tertiles (`1.60x, 3.67x, 1.61x`), quartiles (`1.19x, 3.62x, 3.31x, 1.57x`), or deciles (`1.06x–5.72x`, $\rho = -0.249, p = 0.487$) confirms non-monotonic normalized skill peaking in moderate-observability transitional plains (Bins 2–3) rather than increasing linearly up to Bin 5 (where Vietnam's wet croplands enter with high $O = 0.8334$ yet high FP clutter).
3. **Raw vs. Isotonic Probability Calibration:** Over all `18,874,368` held-out pixels, zero-shot raw candidate Brier score was $BS_{\text{raw}} = 0.0418$ ($BSS_{\text{raw}} = -1.1221$) and development-fitted isotonic calibration (`seed=42`) yielded $BS_{\text{cal}} = 0.0614$ ($BSS_{\text{cal}} = -2.1206$), failing in Bin 5 ($BSS_{\text{cal}} = -3.4630$) due to prevalence shift from Pakistan development ($44.65\%$) to held-out basins ($2.01\%$). Thus, scores act solely as ordinal evidence.

---

### 3.3 Unified Baselines, Fair Matched-Coverage Otsu Controls, and LOCO Ablation
Evaluated identically with unified `average_precision_score` across all `18,874,368` pixels (**Tables 4A–4C**, **Figures 5–6**), correcting an earlier binary-curve trapezoidal artifact exposes clean, nuanced baseline comparisons:

**Table 4A.** Complete Five-Channel Real-EO Baselines (`18,874,368` Held-Out Pixels; Unified Exact `average_precision_score`).
| Baseline / Configuration | Coverage | Prev. ($\pi_{\text{pool}}$) | Macro PR-AUC | Pooled PR-AUC | Pooled Skill ($SR_{\text{pool}}$) | Mean Event Skill ($\overline{SR}_{\text{event}}$) | False Positive Pixels | Area Bias | Physical Behavior |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Single-Channel SAR Otsu (S1)** | $100.0\%$ | $2.01\%$ | $0.08789$ | $0.06520$ | $3.25\times$ | $5.78\times$ | $6,682,209$ | $18.34\times$ | Highest FP burden (`18.34x` bias), weak event macro ranking (`3.90%` prec., `71.47%` rec.) |
| **SAR Amplitude Change ($\Delta\sigma^0$)** | $100.0\%$ | $2.01\%$ | $0.13855$ | $0.07474$ | $3.72\times$ | $23.64\times$ | $2,761,267$ | $7.80\times$ | Dual-pol change reduces Otsu clutter (`6.64%` prec., `51.83%` rec.) |
| **Additive Linear Blend (Mode A)** | $100.0\%$ | $2.01\%$ | $0.15686$ | $0.04218$ | $2.10\times$ | $30.76\times$ | $17,118,330$ | $46.06\times$ | Static terms flood uplands (`90.7%` domain FP, `1.97%` prec.) |
| **Unconstrained Mode B ($O \ge 0$)** | $100.0\%$ | $2.01\%$ | $0.14379$ | $0.05083$ | $2.53\times$ | $28.80\times$ | $1,542,068$ | $4.41\times$ | Multiplicative gating cuts FPs $-91.0\%$ vs. Mode A & $-76.9\%$ vs. Otsu |
| **Mode B + Observability ($O \ge 0.50$)** | **$46.07\%$** | **$3.09\%$** | **$0.17933$** | **$0.05623$** | $1.82\times$ | $16.40\times$ | **$1,445,569$** | $5.83\times$ | **Top Macro AP ($+24.7\%$) & lowest FPs (`7.73%` prec., `45.08%` rec.)** |

**Table 4B.** Fair Matched-Coverage Single-Factor and Otsu Controls (`46.07%` Coverage; `8,695,125` Retained Pixels).
| Control Method | Macro AP | Pooled AP | $SR_{\text{pool}}$ | $\overline{SR}_{\text{event}}$ | Precision | Recall | FP Pixels | Area Bias | Key Trade-off |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Candidate + Random Retention** | $0.14474$ | $0.04786$ | $1.96\times$ | $31.94\times$ | $6.50\%$ | $39.86\%$ | $1,215,396$ | $6.14\times$ | Unselective baseline (`0.14474` macro) |
| **Candidate + Geometric Relief ($G_{\text{geom}}$)** | $0.18396$ | $0.05819$ | $1.62\times$ | $14.78\times$ | $7.86\%$ | $38.62\%$ | $1,409,546$ | $4.91\times$ | Strongest terrain-shadow ranking isolation |
| **Candidate + Slope Filter ($T_{\text{terrain}}$)** | $0.18220$ | $0.05764$ | $1.64\times$ | $14.46\times$ | $7.79\%$ | $38.90\%$ | $1,407,174$ | $4.99\times$ | Removes steep hillsides; preserves recall on flats |
| **Candidate + Water Mask ($W_{\text{water}}$)** | $0.07715$ | $0.03910$ | $1.88\times$ | $21.75\times$ | $5.49\%$ | $40.41\%$ | $1,257,120$ | $7.35\times$ | Excludes coastal flooding while keeping ridges |
| **Candidate + Scale Mask ($S_{\text{scale}}$)** | $0.08498$ | $0.04721$ | $1.73\times$ | $28.26\times$ | $6.06\%$ | $34.18\%$ | $1,254,887$ | $5.64\times$ | Excludes narrow fluvial channels |
| **Candidate + Validity Mask ($D_{\text{validity}}$)** | $0.15037$ | $0.05381$ | $2.76\times$ | $28.85\times$ | $7.80\%$ | $37.86\%$ | $1,542,068$ | $4.85\times$ | Drops blank swath edges without slope gating |
| **Candidate + Score Ranking** | $0.18685$ | $0.05992$ | $1.76\times$ | $14.52\times$ | $7.80\%$ | $43.96\%$ | $1,542,068$ | $5.64\times$ | Retains $100\%$ of FPs (`1,542,068` px, zero suppression) |
| **Otsu Score Top-$k$ Retention** | $0.09511$ | $0.08429$ | $2.52\times$ | $3.43\times$ | $5.03\%$ | $87.98\%$ | $4,831,741$ | $17.51\times$ | High pooled AP & recall, **$3.34\times$ more FPs than Engine** |
| **Otsu + Observability Mask ($O \ge 0.50$)** | $0.11365$ | $0.08589$ | $2.78\times$ | $4.56\times$ | $5.94\%$ | $78.70\%$ | $3,348,005$ | $13.25\times$ | Improved by $O$ mask (`0.11365`), yet **$2.32\times$ more FPs** |
| **$O_{\text{full}}$ (Full Engine, $O \ge 0.50$)** | **$0.17933$** | **$0.05623$** | **$1.82\times$** | **$16.40\times$** | **$7.73\%$** | **$45.08\%$** | **$1,445,569$** | **$5.83\times$** | **Highest precision (`7.73%`), lowest FPs among multimodal controls** |

**Table 4C.** Leave-One-Component-Out (LOCO) Dynamic Ablation at Matched $46.07\%$ Coverage (`8,695,125` Pixels).
| LOCO Configuration | Retained Components | Macro AP | Pooled AP | $SR_{\text{pool}}$ | $\overline{SR}_{\text{event}}$ | FP Pixels | FP Change vs. Full |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **$O_{\text{full}}$ (Full Engine)** | $S \cdot W \cdot G \cdot T \cdot D \ge 0.50$ | **$0.17933$** | **$0.05623$** | $1.82\times$ | $16.40\times$ | **$1,445,569$** | Reference ($0.0\%$) |
| **$O_{\text{no-scale}}$** | $W \cdot G \cdot T \cdot D$ (drop scale) | $0.18354$ | $0.05691$ | $1.80\times$ | $14.59\times$ | $1,455,687$ | $+0.7\%$ FP inflation |
| **$O_{\text{no-water}}$** | $S \cdot G \cdot T \cdot D$ (drop water) | $0.18015$ | $0.05935$ | $1.77\times$ | $16.33\times$ | $1,449,965$ | $+0.3\%$ FP inflation |
| **$O_{\text{no-geom}}$** | $S \cdot W \cdot T \cdot D$ (drop relief) | $0.17907$ | $0.05622$ | $1.82\times$ | $16.43\times$ | $1,445,439$ | $-0.0\%$ |
| **$O_{\text{no-slope}}$** | $S \cdot W \cdot G \cdot D$ (drop slope) | $0.18009$ | $0.05626$ | $1.83\times$ | $17.76\times$ | $1,435,180$ | $-0.7\%$ FP |
| **$O_{\text{no-validity}}$** | $S \cdot W \cdot G \cdot T$ (drop valid.) | $0.17735$ | $0.05370$ | $1.68\times$ | $16.32\times$ | $1,398,582$ | $-3.3\%$ (`-0.00198` Macro AP drop) |
| **$O_{\text{random}}$** | Uniform $46.07\%$ random retention | $0.14474$ | $0.04786$ | $1.96\times$ | $31.94\times$ | $1,215,396$ | Collapses $-0.03459$ Macro AP |

*Key Findings from Tables 4A–4C:*
1. **Engine vs. Fair Matched-Coverage Otsu Controls:** Even when evaluated strictly inside the exact $O \ge 0.50$ domain (`Otsu + O >= 0.50`) or matched top-$k$ pixel count (`Otsu Top-k`), Sentinel-1 Otsu achieves lower Macro PR-AUC (`0.09511–0.11365` vs. `0.17933`), lower precision (`5.03%–5.94%` vs. `7.73%`), and $2.32\times\text{--}3.34\times$ more false alarms (`3,348,005–4,831,741` px vs. `1,445,569` px). Conversely, Otsu delivers higher pooled PR-AUC (`0.08429–0.08589` vs. `0.05623`) and recall (`78.70%–87.98%` vs. `45.08%`), highlighting an authentic recall-vs-precision engineering trade-off across flood regimes. Note also that adding $O \ge 0.50$ *helps Otsu itself* (`0.08789 -> 0.11365` Macro AP, `6.68M -> 3.35M` FPs), underscoring the domain-general utility of physical observability masking.
2. **Component Roles in LOCO Ablation:** Ablating `S_scale` or `W_water` slightly improves Macro AP (`0.18354` and `0.18015` vs. `0.17933`) while inflating FPs (`+0.7%` and `+0.3%`), demonstrating that narrow-channel and tidal penalties impose conservative safety abstentions rather than maximizing AP everywhere; ablating `D_validity` causes a drop in both Macro (`-0.00198`) and Pooled (`-0.00253`) AP by failing to isolate partial S1 swaths (`EMSR357`, `EMSR348`).

![Figure 5. Risk-Coverage Curves Reconciled with Held-Out Validation Pool](../figures/figure_5_risk_coverage_curves.png)
**Figure 5.** Risk-coverage curves across the eight held-out real-EO tiles (`18,874,368` pixels): (a) Macro PR-AUC and concatenated pixel-pooled PR-AUC vs. domain coverage fraction; (b) False positive area reduction (%) vs. coverage. The operating point (`O >= 0.50`, `46.07%` coverage) yields `0.17933` Macro AP (`+24.7%`), `0.05623` Pooled AP (`+10.6%`), and `6.3%` additional FP reduction (`1,542,068 -> 1,445,569` px) beyond unconstrained `Mode B`.

![Figure 6. Chronological Cross-Event Cohort Comparison and Matched-Coverage LOCO Component Ablation](../figures/figure_6_temporal_shift_and_ablation.png)
**Figure 6.** (a) Chronological cross-event cohort comparison (Table 5) across Modern (`2020–2022`, $N=5$) and Historical (`2018–2019`, $N=3$) campaigns; (b) Matched-coverage (`46.07%`) LOCO component ablation (Table 4C).

---

### 3.4 Chronological Cross-Event Cohort Comparison (2018–2022)
To test operational robustness across non-overlapping acquisition eras without attributing geographic differences to sensor drift, **Table 5** compares Modern (`2020–2022`, $N=5$) and Historical (`2018–2019`, $N=3$) campaigns under $O \ge 0.50$:

**Table 5.** Chronological Cross-Event Cohort Comparison (`18,874,368` Held-Out Real-EO Pixels).
| Cohort & Activations | Events ($N$) | Full Pool Prev. | Full AP (Macro / Pool) | Full Skill ($\overline{SR}_{\text{event}}$ / $SR_{\text{pool}}$) | Res. Pool Prev. | Res. AP (Macro / Pool) | Res. Skill ($\overline{SR}_{\text{event}}$ / $SR_{\text{pool}}$) | Macro Gain |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Modern (2020–2022):** `445, 464, 468, 517, 567` | $5$ | $1.28\%$ | $0.17126$ / $0.02729$ | $44.39\times$ / $2.14\times$ | $1.93\%$ | $0.18617$ / $0.02785$ | $23.84\times$ / $1.45\times$ | $+8.7\%$ |
| **Historical (2018–2019):** `286, 348, 357` | $3$ | $3.23\%$ | $0.09800$ / $0.13145$ | $2.81\times$ / $4.07\times$ | $5.45\%$ | $0.16792$ / $0.16437$ | $3.98\times$ / $3.02\times$ | $+71.4\%$ |
| **Full Held-Out Cohort** | $8$ | $2.01\%$ | $0.14379$ / $0.05083$ | $28.80\times$ / $2.53\times$ | $3.09\%$ | $0.17933$ / $0.05623$ | $16.40\times$ / $1.82\times$ | $+24.7\%$ |

Both chronological cohorts gain simultaneously in Macro AP ($+8.7\%$ Modern, $+71.4\%$ Historical) and Pooled AP ($0.02729 \rightarrow 0.02785$ Modern, $0.13145 \rightarrow 0.16437$ Historical) when restricted to $O \ge 0.50$.

---

### 3.5 Operational Pipeline Telemetry and Fault-Resilience Checks
Software fault-tolerance and deterministic state-machine verification (`tests/`) executed cleanly across all 11 event streams (`11/11` reference tracks retained without duplicate alert flips under a $6\text{ h}$ hysteresis guard, and $7/7$ injected corruption scenarios transitioning safely to `DATA_BLACKOUT_HOLD`). Separate $512 \times 512$ replay profiling measured $67.4\text{ s}$ mean per-scene compute latency excluding STAC network I/O.

---

## 4. Discussion and Limitations

### 4.1 Selective Mapping vs. Ranking Trade-Offs Across Regimes
Re-evaluating all five baselines under unified exact `average_precision_score` clarifies where multiplicative gating plus physical observability excels and where it faces clear operational limits:
1. **Selective Precision and False-Alarm Suppression vs. Otsu Recall/Pooled AP:** Unconstrained Sentinel-1 Otsu achieves higher pooled PR-AUC (`0.06520` full; `0.08429` Top-$k$; `0.08589` with $O \ge 0.50$) and higher recall (`71.47%–87.98%`) than `Mode B + O >= 0.50` (`0.05623` pooled AP, `45.08%` recall), primarily because Otsu liberally flags dark backscatter expanses across high-prevalence events like Mozambique `EMSR348` and Australia `EMSR567`. However, Otsu incurs **$2.32\times\text{--}4.62\times$ as many false alarms** (`3,348,005–6,682,209` FP px vs. `1,445,569` px) and lags badly in event-level macro ranking (`0.08789–0.11365` vs. `0.17933`). Moreover, when Sentinel-1 timing aligns within $\le 24\text{ h}$ of the CEMS optical validation (`N=4`), `Mode B + O >= 0.50` wins on **both** Macro (`0.22381`) and Pooled AP (`0.17819` vs. Otsu `0.11265` and SAR Change `0.17489`).
2. **Terrain-Driven Gain vs. Conservative Narrow-Channel and Tidal Abstentions:** Topographic slope (`T_terrain`) and $50\text{ m}$ relief roughness (`G_geom`) drive nearly all ranking improvements (`0.18220–0.18396` Macro AP) by excising steep mountain radar shadows in `EMSR468` (Tanaro) and `EMSR286` (Cauca). By contrast, subtracting `S_scale` or `W_water` in LOCO ablation raises Macro AP slightly (`0.18354`, `0.18015` vs. `0.17933`) at the expense of `+0.7%` and `+0.3%` more false positives, confirming that $S_{\text{scale}}$ and $W_{\text{water}}$ represent conservative hydrological safeguards rather than free AP optimizers.
3. **Lack of Linear Observability Correlation:** Neither within tiles ($r = +0.210$, $95\%$ CI $[-0.301, +0.902]$) nor across the eight activations ($\bar{O}$ vs. AP $p \ge 0.556$; vs. SR $p \ge 0.531$) does detector skill increase linearly with $\bar{O}$. Instead, $O$ separates near-chance obscured terrain (`Bin 1`: $O < 0.20$, precision `1.15%`, AP `0.0090`) from resolvable terrain (`O >= 0.20`), where performance depends on rainfall intensity and floodplain backscatter contrast.
4. **Tropical Cropland Wetness Overload (`EMSR464` Vietnam):** Extreme cyclonic rainfall ($P_{72\text{h}} = 564.2\text{ mm}$ in the strictly antecedent hourly Open-Meteo ERA5 window, $Z_{\text{rain}} = +5.558$, peak $29.8\text{ mm/h}$) saturates paddy and agricultural flats across Central Vietnam (`mean_obs = 0.8334`), causing **`987,985` false positives (`68.3%` of all held-out FPs)** where CEMS delineations map selective inundation compartments, depressing eight-event pooled precision to $7.73\%$ and pooled AP to $0.05623$. Soil-moisture conditioning and SAR texture/coherence filtering are therefore essential next-generation upgrades for flat monsoonal croplands.
5. **Sample-Size Constraints ($N=8$ Held-Out Events):** While `18.87 million` $10\text{ m}$ pixels provide tight within-event block CIs, generalizing across only eight independent flood disasters remains inherently sensitive to individual outlier events (`EMSR464` in pooled precision, `EMSR445` in macro AP, and `EMSR567` in temporal-lag sensitivity). Expanding the validation ledger beyond 30+ CEMS and NOAA/DFO activations is a priority for future work.

### 4.2 Operational Cost of Abstention
Abstaining on $O < 0.50$ withholds $29.16\%$ (`110,562 / 379,163` px) of held-out CEMS flood pixels as `UNRESOLVED`: $6.41\%\text{–}18.54\%$ in flatter/mixed basins (`EMSR445`, `EMSR464`, `EMSR348`), $28.90\%$ in `EMSR567`, $39.41\%$ in `EMSR357` (primarily due to the missing Western S1 ascending swath), and $53.03\%\text{–}95.77\%$ in extreme gorges (`EMSR468`, `EMSR286`; **Table 2b Panel B**). In operational triage, `UNRESOLVED` directs relief teams toward complementary reconnaissance (aerial surveys, UAVs, or X-band SAR) rather than falsely declaring flooded canyon towns safe.

### 4.3 Epistemic Reference Uncertainty, Acquisition Lags, and Meteorological Provenance
- **Measured Satellite-to-Reference Separation ($\Delta t = t_{\text{S1}} - t_{\text{ref}}$):** Selecting exact overlapping same-orbit repeat-pass Sentinel-1 RTC scenes yields true $|\Delta t|$ ranging from **$4.16\text{ h}$ (`EMSR445`) to $17.30\text{ h}$ (`EMSR548`)** across the seven $\le 24\text{ h}$ events, **$40.24\text{ h}$ (`EMSR464`)**, **$54.34\text{ h}$ (`EMSR357`)**, **$67.33\text{ h}$ (`EMSR286`)**, and **$109.96\text{ h}$ (`EMSR567`)** (`EMSR567` precedes its CEMS RADARSAT-2/SPOT-7 reference by 4.58 days and is explicitly quarantined in temporal sensitivity tests; Section 3.1b).
- **Reference Sensor Independence:** Five held-out (`EMSR348`, `EMSR468`, `EMSR517`, `EMSR445`, `EMSR286`) and three development events rely on optical VHR/aerial surveys (`Pléiades 0.5 m`, `SPOT-6/7 1.5 m`, `WorldView-2 0.5 m`, `0.2 m` orthophotos). `EMSR357` uses `Cartosat-2 / WV-3` VHR optical (`0.3–0.8 m`). Two held-out events carry partial independence caveats: Vietnam `EMSR464` blended Sentinel-2 L2A ($10\text{ m}$) with SPOT-6 ($1.5\text{ m}$), and Australia `EMSR567` incorporated `3 m` RADARSAT-2 C-band SAR with SPOT-7.
- **Meteorological Product Clarification:** All $P_{72\text{h}}$ and 1991–2020 climatology metrics in this study (`Table S5`) come live from the **Open-Meteo Historical Weather Archive API** (hourly ERA5 reanalysis) strictly antecedent to $t_{\text{S1}}$, rather than offline CDS ERA5-Land or GPM IMERG tiles.

### 4.4 Probability Calibration and Uncertainty Representation
Zero-shot isotonic regression fitted on `EMSR439/629/548` (`seed=42`, $N=100,000$) fails under cross-basin prevalence shift (`BSS_cal = -2.1206` overall, `-3.4630` in Bin 5). Earth One Flood therefore avoids emitting uncalibrated posterior probabilities and delivers tri-state discrete alerts (`FLOOD`, `NO_FLOOD`, `UNRESOLVED`) paired with sensitivity intervals.

---

## 5. Conclusions
Evaluated strictly on **label-blind, five-channel `1536 x 1536` UTM $10.0\text{ m}$ real Earth observation stacks (`18,874,368` held-out pixels)** governed by `operative_config.json` (`v2.3_operative_utm10m`) and unified exact `average_precision_score` with paired $640\text{ m}$ block-bootstrap intervals ($B = 2,000$), this study establishes four empirically verified conclusions:
1. Restricting evaluation to the resolvable domain ($O \ge 0.50$, $46.07\%$ coverage, `8,695,125` px) elevates eight-event **macro PR-AUC by $+24.7\%$ ($0.14379 \rightarrow 0.17933$)** (`8/8` events above chance, $\overline{SR}_{\text{event}} = 16.40\times$) and **concatenated pixel-pooled PR-AUC by $+10.6\%$ ($0.05083 \rightarrow 0.05623$**, $SR_{\text{pool}} = 1.82\times$). Across pre-specified temporal sensitivity subsets (`<=24h N=4`, `<=48h N=5`, `<=72h N=7`), macro AP improves in every cohort (`+6.8%` to `+27.2%`), and inside the strict $\le 24\text{ h}$ window (`N=4`), `Mode B + O >= 0.50` leads both Macro (`0.22381`) and Pooled (`0.17819`) AP over all baselines.
2. Against multi-modal and single-channel baselines on the complete `18,874,368`-pixel benchmark (Tables 4A–4B), multiplicative `Mode B + O >= 0.50` reduces false positives by **$91.6\%$ vs. linear blending Mode A** (`17,118,330 -> 1,445,569` px), **$78.4\%$ vs. unconstrained S1 Otsu** (`6,682,209` px), and **$56.8\%$ vs. matched-mask Otsu + $O \ge 0.50$** (`3,348,005` px), while delivering higher Macro AP (`0.17933` vs. `0.08789–0.15686`). At the same time, Otsu retains higher pooled AP (`0.06520–0.08589`) and recall (`71.47%–87.98%` vs. `45.08%`), framing observability gating clearly as a precision-oriented selective mapping mechanism rather than a recall maximizer.
3. Topographic slope/relief gating (`T_terrain`, `G_geom`: `0.18220–0.18396` Macro AP) provides virtually all ranking lift by eliminating steep radar shadows, while sub-pixel channel (`S_scale`) and tidal (`W_water`) terms enforce conservative false-alarm suppression, and telemetry validity (`D_validity`) cleanly quarantines partial S1 swaths (`EMSR357`).
4. Cross-event performance is strongly shaped by rainfall-driven cropland wetness (`EMSR464`: `987,985` FPs under `564.2 mm` rainfall) rather than mean $\bar{O}$ ($p \ge 0.531$), and probability calibration requires local prevalence adaptation before issuing calibrated probabilities.

---

## Statements and Declarations

### Funding
No dedicated external grant funding supported this research.

### Competing Interests
The author declares no competing financial or non-financial interests.

### Author Contributions
**Shubham Sharma (Sole Author):** Conceptualization, methodology, software architecture, data curation, formal analysis, validation, visualization, and writing.

### AI-Assisted Manuscript Preparation
Large language model assistants (Claude and Gemini) were used solely for editorial clarity and typesetting. All scientific methods, scripts, extractions, statistical analyses, and reported figures/tables were authored and verified directly from repository outputs by the author.

### Data Availability
Satellite inputs come from Planetary Computer STAC (`sentinel-1-rtc`, `sentinel-2-l2a`, `cop-dem-glo-30`, `jrc-gsw`), strictly antecedent hourly ERA5 precipitation from Open-Meteo Historical Weather API ([https://archive-api.open-meteo.com/v1/archive](https://archive-api.open-meteo.com/v1/archive)), and reference flood polygons from Copernicus EMS Rapid Mapping ([https://emergency.copernicus.eu](https://emergency.copernicus.eu)). All $1536 \times 1536$ UTM $10.0\text{ m}$ `.npz` stacks (`data/flood_benchmark_rasters/`), CEMS shapefiles (`data/cems_reference_vectors/`), `operative_config.json`, `real_eo_extraction_manifest.json`, and `validation_manifest_1536_utm10m.json` are hosted at [https://github.com/shubham-exe-web/earth-one](https://github.com/shubham-exe-web/earth-one) (tag `v2.3.0-publication`; reserved archival DOI [10.5281/zenodo.22079753](https://doi.org/10.5281/zenodo.22079753)).

### Code Availability
Source code, tests, extraction scripts, evaluation scripts, and figure builders are hosted at [https://github.com/shubham-exe-web/earth-one](https://github.com/shubham-exe-web/earth-one) (tag `v2.3.0-publication`; reserved software DOI [10.5281/zenodo.22079754](https://doi.org/10.5281/zenodo.22079754)):
```bash
git clone https://github.com/shubham-exe-web/earth-one.git
cd earth-one
pip install -e .
python -m pytest -q
python scripts/extract_real_eo_validation_stacks.py
python scripts/evaluate_panel_a_baselines.py
python scripts/calibrate_development_thresholds.py
python scripts/run_loco_ablation.py
python scripts/evaluate_held_out_validation.py
python scripts/run_statistical_tests.py
python scripts/evaluate_raster_masks.py
python scripts/generate_reconciled_figures.py
```

### Acknowledgements
The author acknowledges ESA and the European Commission (Copernicus Sentinel-1, Sentinel-2, Copernicus DEM, and CEMS Rapid Mapping), EC JRC (Global Surface Water), ECMWF / Open-Meteo (ERA5 hourly reanalysis archive), and Microsoft Planetary Computer.

---

## References
1. Bauer-Marschallinger, B., Cao, S., Tupas, M. E., Roth, F., Navacchi, C., Melzer, T., ... & Wagner, W. (2022). Toward global flood mapping onboard Sentinel-1: The Copernicus Global Flood Monitoring service. *IEEE Transactions on Geoscience and Remote Sensing*, 60, 1–17. https://doi.org/10.1109/TGRS.2022.3197683
2. Bioresita, F., Puissant, A., Stumpf, A., & Malet, J. P. (2018). A method for automatic and rapid mapping of water surfaces from Sentinel-1 imagery. *Remote Sensing*, 10(2), 217. https://doi.org/10.3390/rs10020217
3. Bonavitacola, F., Scaringi, D., & Rossi, C. (2021). Sen1Floods11: A georeferenced dataset to train and test deep learning methods for flood detection for Sentinel-1 and Sentinel-2. *IEEE Access*, 9, 87452–87465.
4. Boni, G., Ferraris, L., Giannoni, F., Rudari, R., & Siccardi, F. (2016). Flood hazard mapping using synthetic aperture radar data: A review. *Natural Hazards and Earth System Sciences*, 16(5), 1157–1172.
5. Chini, M., Pelich, R., Pulvirenti, L., Pierdicca, N., Hostache, R., & Matgen, P. (2017). Sentinel-1 InSAR coherence for flood mapping in urban and vegetated areas. *Remote Sensing*, 9(12), 1276. https://doi.org/10.3390/rs9121276
6. Copernicus Emergency Management Service. (2025). Rapid Mapping: Product overview & resources. https://mapping.emergency.copernicus.eu/resources/
7. DeVries, B., Huang, C. X., Lang, M. W., Jones, J. W., Huang, W. Y., Creed, I. F., & Carroll, M. L. (2020). Automated quantification of surface water inundation from Sentinel-1 SAR and Landsat/Sentinel-2 optical imagery. *Remote Sensing of Environment*, 240, 111664. https://doi.org/10.1016/j.rse.2020.111664
8. Drusch, M., Del Bello, U., Carlier, S., Colin, O., Fernandez, V., Gascon, F., Hoersch, B., Isola, C., Laberinti, P., Martimort, P., Meygret, A., Spoto, F., Sy, O., Marchese, F., & Bargellini, P. (2012). Sentinel-2: ESA’s optical high-resolution mission for GMES operational services. *Remote Sensing of Environment*, 120, 25–36. https://doi.org/10.1016/j.rse.2011.11.026
9. Giustarini, L., Hostache, R., Kavetski, D., Chini, M., Corato, G., Schumann, G. J. P., & Matgen, P. (2013). Probabilistic flood mapping using synthetic aperture radar data. *IEEE Transactions on Geoscience and Remote Sensing*, 51(5), 2414–2424. https://doi.org/10.1109/TGRS.2012.2224118
10. Mateo-Garcia, G., Veitch-Michaelis, J., Smith, L., Oprea, S. V., Schumann, G., Gal, Y., ... & Baydin, A. G. (2021). Towards global flood mapping on-board low cost satellites with machine learning. *Scientific Reports*, 11(1), 7249. https://doi.org/10.1038/s41598-021-86650-z
11. McFeeters, S. K. (1996). The use of the Normalized Difference Water Index (NDWI) in the delineation of open water features. *International Journal of Remote Sensing*, 17(7), 1425–1432. https://doi.org/10.1080/01431169608948714
12. Microsoft Open Source, McFarland, M., Emanuele, R., Morris, D., & Augspurger, T. (2022). Microsoft/PlanetaryComputer [Software]. Zenodo. https://doi.org/10.5281/zenodo.7261897
13. Muñoz-Sabater, J., Dutra, E., Agustí-Panareda, A., Albergel, C., Arduini, G., Balsamo, G., ... & Thépaut, J.-N. (2021). ERA5-Land: A state-of-the-art global reanalysis dataset for land applications. *Earth System Science Data*, 13(9), 4349–4383. https://doi.org/10.5194/essd-13-4349-2021
14. Pekel, J.-F., Cottam, A., Gorelick, N., & Belward, A. S. (2016). High-resolution mapping of global surface water and its long-term changes. *Nature*, 540(7633), 418–422. https://doi.org/10.1038/nature20584
15. Rahman, M. S., Di, L., Eugene, Y., Lin, L., Zhang, C., & Tang, J. (2021). FloodNet: A high-resolution aerial imagery dataset for post-flood scene understanding. *IEEE Access*, 9, 89330–89343.
16. Schumann, G. J. P., Brakenridge, G. R., Kettner, A. J., Yan, R., & Galloway, E. (2018). Assisting flood disaster response with remote sensing. *Water Resources Research*, 54(9), 6128–6137. https://doi.org/10.1029/2018WR022802
17. Sharma, S. (2026). Earth One: Multi-Continent Satellite Flood Benchmark & CEMS Validation Rasters [Data set]. Zenodo. https://doi.org/10.5281/zenodo.22079753
18. Sharma, S. (2026). Earth One Flood Module v2.3.0 Source Code and Test Suite [Software]. Zenodo. https://doi.org/10.5281/zenodo.22079754
19. Shen, X., Dacheng, W., Kebiao, M., Anagnostou, E. N., & Hong, Y. (2019). Inundation extent mapping by synthetic aperture radar: A review. *Remote Sensing*, 11(7), 879. https://doi.org/10.3390/rs11070879
20. Torres, R., Snoeij, P., Geudtner, D., Bibby, D., Davidson, M., Attema, E., ... & Rostan, F. (2012). GMES Sentinel-1 mission. *Remote Sensing of Environment*, 120, 9–24. https://doi.org/10.1016/j.rse.2011.05.028
21. Twele, A., Cao, W., Plank, S., & Martinis, S. (2016). Sentinel-1-based flood mapping: a fully automated processing chain. *International Journal of Remote Sensing*, 37(13), 2990–3004. https://doi.org/10.1080/01431161.2016.1192304
22. Xu, H. (2006). Modification of normalised difference water index (NDWI) to enhance open water features in remotely sensed imagery. *International Journal of Remote Sensing*, 27(14), 3025–3033. https://doi.org/10.1080/01431160600589179

---

## Supplementary Information

### Supplementary Table S1: Mathematical Specification of Evidence Fusion and Observability Components (`v2.3_operative_utm10m`)
| Component | Physical Meaning | Input Datasets | Mathematical Formulation | Output Range | Resolution | Missing Data Handling |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **$S_{\text{SAR}}$** | SAR Water Evidence | Sentinel-1 RTC ($\sigma^0_{\text{VV}}, \sigma^0_{\text{VH}}$) | $0.55 S_{\text{SAR, VV}} + 0.45 S_{\text{SAR, VH}}$; each $0.60 s_\Delta + 0.40 s_{\text{abs}}$ | $[0.0, 1.0]$ | $10\text{ m}$ | Falls back to $S_{\text{opt}}$ where SAR is masked |
| **$S_{\text{opt}}$** | Optical Water Evidence | Sentinel-2 L2A (B03, B08, B11, SCL) | $0.40 s_{\text{NDWI}} + 0.60 s_{\text{MNDWI}}$ where $\text{SCL} \in \{4, 5, 6\}$ | $[0.0, 1.0]$ | $10\text{ m}$ | Cloud/shadow masked; falls back smoothly to SAR |
| **$S_{\text{water}}$** | Primary Inundation Signal | $S_{\text{SAR}}$, $S_{\text{opt}}$, validity masks | $(0.35 S_{\text{SAR}} + 0.25 S_{\text{opt}})/0.60$ where both valid | $[0.0, 1.0]$ | $10\text{ m}$ | Single-sensor fallback without penalty |
| **$M_{\text{novelty}}$** | Hydrologic Novelty Gate | JRC GSW (38-yr occurrence) | $\text{clip}(1.0 - f_{\text{perm}}/0.80, 0, 1)$ | $[0.0, 1.0]$ | $10\text{ m}$ | Neutral ($1.0$) if missing |
| **$M_{\text{terrain}}$** | Topographic Plausibility | Copernicus DEM GLO-30 ($\theta$) | $1$ ($\theta \le 8^\circ$), linear ramp to $0$ ($\theta > 15^\circ$) | $[0.0, 1.0]$ | $10\text{ m}$ | Bilinear resampling to $10\text{ m}$ UTM |
| **$M_{\text{rain}}$** | Antecedent Rainfall Gate | Open-Meteo ERA5 hourly ($72\text{ h}$) | $0.70 + 0.30 \cdot S_{\text{rain}}(P_{72\text{h}}, Z_{\text{rain}}, \Delta t_{\text{peak}})$ | $[0.70, 1.00]$ | Hourly API | Positive floor ($0.70$), strictly antecedent |
| **$S_{\text{candidate}}$** | Gated Candidate Score | $S_{\text{water}}, M_{\text{novelty}}, M_{\text{terrain}}, M_{\text{rain}}$ | $S_{\text{water}} \cdot M_{\text{novelty}} \cdot M_{\text{terrain}} \cdot M_{\text{rain}}$ | $[0.0, 1.0]$ | $10\text{ m}$ | Zero-suppression under physical violations |
| **$D_{\text{validity}}$** | Telemetry & DEM Validity | S1, S2 SCL, DEM | $(D_{\text{SAR}} \lor D_{\text{opt}}) \land D_{\text{DEM}}$ | $\{0.0, 1.0\}$ | $10\text{ m}$ | $D=0 \implies O=0 \implies \text{UNRESOLVED}$ |
| **$T_{\text{terrain}}$** | Slope Observability Penalty | DEM slope ($\theta$) | $\text{clip}(1.0 - \theta/15.0^\circ, 0, 1)$ | $[0.0, 1.0]$ | $10\text{ m}$ | Penalizes foreshortening & steep shadow |
| **$G_{\text{geom}}$** | Radar Relief Roughness | DEM ($5 \times 5$ px $= 50\text{ m} \times 50\text{ m}$) | $\text{clip}(1.0 - \Delta h_{50\text{m}}/150.0\text{ m}, 0, 1)$ | $[0.0, 1.0]$ | $10\text{ m}$ | Layover & shadow susceptibility |
| **$W_{\text{water}}$** | Intertidal Ambiguity | DEM ($h$) & JRC ($f_{\text{perm}}$) | $0.35$ if $h \le 2.5\text{ m} \land 0.10 \le f_{\text{perm}} < 0.70$, else $1.0$ | $\{0.35, 1.0\}$ | $10\text{ m}$ | Attenuates periodic tidal flats |
| **$S_{\text{scale}}$** | Sub-Pixel Channel Scale | Valley distance transform | $\text{clip}(d_{\text{valley}}/20.0\text{ m}, 0.50, 1.0)$ if valley else $1.0$ | $[0.50, 1.0]$ | $10\text{ m}$ | $20\text{ m}$ ($2\text{ px}$) channel threshold |
| **$O$** | Continuous Observability | $D \cdot T \cdot G \cdot W \cdot S$ | Multiplicative product of five factors | $[0.0, 1.0]$ | $10\text{ m}$ | $O < 0.50 \implies \text{UNRESOLVED}$ abstention |

### Supplementary Table S2: Earth Observation Data Sources and Reprojection Contract
| Dataset | Collection / API | Native Spacing | Target $10.0\text{ m}$ UTM Processing | Operative Notes |
| :--- | :--- | :--- | :--- | :--- |
| **Sentinel-1 SAR RTC** | Planetary Computer `sentinel-1-rtc` | $10\text{ m}$ GRD RTC | Reprojected to local UTM bilinear; same-orbit/pass $6\text{–}24\text{ d}$ pre-event repeat | True polygon overlap checked; `sar_valid_mask` tracked |
| **Sentinel-2 MSI L2A** | Planetary Computer `sentinel-2-l2a` | $10\text{ m}$ (B03/08), $20\text{ m}$ (B11/SCL) | Strictly causal $0 \le t_{\text{S1}} - t_{\text{S2}} \le 8\text{ d}$; bilinear reflectance, nearest SCL | Clear classes strictly `{4, 5, 6}` (`opt_valid_mask`) |
| **Copernicus DEM GLO-30** | Planetary Computer `cop-dem-glo-30` | $30\text{ m}$ | Bilinear to $10.0\text{ m}$ metric UTM prior to slope & $50\text{ m}$ relief | `dem_valid_fraction == 1.0000` on all 11 events |
| **JRC Surface Water** | Planetary Computer `jrc-gsw` | $30\text{ m}$ | Nearest-neighbor resampling of 38-yr occurrence to $10.0\text{ m}$ UTM | `jrc_valid_fraction == 1.0000` on all 11 events |
| **ERA5 Hourly Precip.** | Open-Meteo Archive (`archive-api.open-meteo.com`) | Hourly reanalysis | Strictly antecedent sum $\sum_{h=t-72}^{t-1} P_h$ + 1991–2020 same-month climatology | Zero future hours relative to $t_{\text{S1}}$ (live API) |

### Supplementary Table S3: CEMS Activation Master Manifest, Reference Sensors, and Measured S1–Reference Separation
| Activation | Region & Country | Cohort Role | CEMS Reference Platform | Reference Resolution | $\Delta t = t_{\text{S1}} - t_{\text{ref}}$ | Shapefile Reference (`data/cems_reference_vectors/`) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **EMSR439** | Bangladesh (Meghna Estuary) | Development | Pléiades-1A/1B VHR Optical | $0.5\text{ m}$ | $-4.79\text{ h}$ | `EMSR439_observed_event_a.shp` |
| **EMSR629** | Pakistan (Sindh Indus Basin) | Development | SPOT-6/7 VHR Optical | $1.5\text{ m}$ | $-6.32\text{ h}$ | `EMSR629_observed_event_a.shp` |
| **EMSR548** | Italy (Catania Plain, Sicily) | Development | Pléiades-1A/1B VHR Optical | $0.5\text{ m}$ | $-17.30\text{ h}$ | `EMSR548_observed_event_a.shp` |
| **EMSR348** | Mozambique (Quelimane) | Held-Out ($H$) | WorldView-2 VHR Optical | $0.5\text{ m}$ | $-5.62\text{ h}$ | `EMSR348_observed_event_a.shp` |
| **EMSR468** | Italy (Tanaro Valley) | Held-Out ($M$) | SPOT-7 + Aerial Orthophotos | $1.5\text{ m} / 0.2\text{ m}$ | $-17.11\text{ h}$ | `EMSR468_observed_event_a.shp` |
| **EMSR517** | Germany (Moselle Valley) | Held-Out ($M$) | Pléiades + DLR Aerial Survey | $0.5\text{ m} / 0.2\text{ m}$ | $-5.40\text{ h}$ | `EMSR517_observed_event_a.shp` |
| **EMSR464** | Vietnam (Ha Tinh)‡ | Held-Out ($M$) | Sentinel-2 L2A & SPOT-6 | $10\text{ m} / 1.5\text{ m}$ | $-40.24\text{ h}$ | `EMSR464_observed_event_a.shp` |
| **EMSR357** | India (Mahanadi Delta) | Held-Out ($H$) | Cartosat-2 / WorldView-3 Optical | $0.3\text{–}0.8\text{ m}$ | $+54.34\text{ h}$ | `EMSR357_observed_event_a.shp` |
| **EMSR445** | Ukraine (Prut River) | Held-Out ($M$) | SPOT-6/7 VHR Optical | $1.5\text{ m}$ | $-4.16\text{ h}$ | `EMSR445_observed_event_a.shp` |
| **EMSR567** | Australia (Mary River)§* | Held-Out ($M$) | RADARSAT-2 & SPOT-7 | $3.0\text{ m} / 1.5\text{ m}$ | $-109.96\text{ h}$ | `EMSR567_observed_event_a.shp` |
| **EMSR286** | Colombia (Cauca Canyon) | Held-Out ($H$) | Pléiades-1A VHR Optical | $0.5\text{ m}$ | $+67.33\text{ h}$ | `EMSR286_observed_event_a.shp` |

‡ Partial optical reference overlap (`S2 + SPOT-6`); § cross-constellation radar/optical reference (`RADARSAT-2 + SPOT-7`); * out-of-window (`> 72 h`) S1–reference offset evaluated separately in Section 3.1b.

### Supplementary Table S4: Event-Level Observability Factors ($S, W, G, T, D$), Prevalence, AP, and Skill Ratios
| Activation | Mean $\bar{O}$ | $f_{\text{res}}$ (%) | $\bar{S}_{\text{scale}}$ | $\bar{W}_{\text{water}}$ | $\bar{G}_{\text{geom}}$ | $\bar{T}_{\text{slope}}$ | $\bar{D}_{\text{valid}}$ | Full AP | Res. AP | Full Skill | Res. Skill |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **EMSR348** (Mozambique) | $0.7944$ | $82.93\%$ | $0.9710$ | $0.9773$ | $0.9915$ | $0.9015$ | $0.9203$ | $0.15911$ | $0.16005$ | $3.04\times$ | $3.11\times$ |
| **EMSR468** (Italy Tanaro) | $0.0581$ | $3.30\%$ | $0.9925$ | $1.0000$ | $0.8587$ | $0.0670$ | $1.0000$ | $0.12505$ | $0.15365$ | $32.88\times$ | $2.84\times$ |
| **EMSR517** (Germany Moselle) | $0.4244$ | $42.49\%$ | $0.9478$ | $1.0000$ | $0.9412$ | $0.4746$ | $1.0000$ | $0.03375$ | $0.04079$ | $129.69\times$ | $71.62\times$ |
| **EMSR464** (Vietnam) | $0.8334$ | $87.38\%$ | $0.9836$ | $0.9596$ | $0.9892$ | $0.8887$ | $1.0000$ | $0.00822$ | $0.00838$ | $1.93\times$ | $1.85\times$ |
| **EMSR357** (India Mahanadi) | $0.3710$ | $37.82\%$ | $0.9461$ | $0.9934$ | $0.9861$ | $0.8384$ | $0.4823$ | $0.12134$ | $0.18508$ | $3.15\times$ | $3.00\times$ |
| **EMSR445** (Ukraine Prut) | $0.6204$ | $67.33\%$ | $0.9480$ | $1.0000$ | $0.9705$ | $0.6730$ | $1.0000$ | $0.51972$ | $0.54075$ | $53.77\times$ | $40.25\times$ |
| **EMSR567** (Australia Mary) | $0.4781$ | $46.35\%$ | $0.9158$ | $1.0000$ | $0.9589$ | $0.5558$ | $1.0000$ | $0.16956$ | $0.18729$ | $3.70\times$ | $2.67\times$ |
| **EMSR286** (Colombia Cauca) | $0.0190$ | $0.94\%$ | $0.9969$ | $1.0000$ | $0.8027$ | $0.0217$ | $1.0000$ | $0.01354$ | $0.15863$ | $2.24\times$ | $5.84\times$ |
| **Held-Out Macro Mean ($N=8$)** | **$0.4498$** | **$46.07\%$** | **$0.9627$** | **$0.9913$** | **$0.9374$** | **$0.5526$** | **$0.9253$** | **$0.14379$** | **$0.17933$** | **$28.80\times$** | **$16.40\times$** |

*Cross-Event Correlations ($N=8$):* $\bar{O}$ vs. Full AP ($r=+0.246, p=0.556$; $\rho=+0.167, p=0.693$), Res. AP ($r=+0.034, p=0.936$; $\rho=0.000, p=1.000$), Full SR ($r=-0.066, p=0.876$; $\rho=-0.190, p=0.651$), Res. SR ($r=+0.055, p=0.896$; $\rho=-0.262, p=0.531$).

### Supplementary Table S5: Complete Causal Sentinel-2 Acquisition Timing, Clear Sky Fraction, and Antecedent Hourly ERA5 Rainfall Ledger (All 11 Activations)
| Activation | S1 Post Time (UTC) | S2 L2A Causal Time (UTC) | S1–S2 Gap (h) | S2 Clear Frac. (`SCL` $\{4,5,6\}$) | SAR-Only Fallback | ERA5 $72\text{ h}$ Antecedent Window `[start, end)` (UTC) | $P_{72\text{h}}$ (mm) | Clim. Mean $\pm$ SD (mm) | $Z_{\text{rain}}$ |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **EMSR439** (Dev) | 2020-05-23 23:48:32 | 2020-05-16 04:27:11 | $187.36\text{ h}$ | $33.32\%$ | No | `2020-05-20T23` to `2020-05-23T23` | $18.4$ | $32.60 \pm 48.88$ | $-0.29$ |
| **EMSR629** (Dev) | 2022-08-30 01:26:03 | 2022-08-29 06:06:29 | $19.33\text{ h}$ | $0.00\%$ | Yes (100% cloud) | `2022-08-27T01` to `2022-08-30T01` | $0.5$ | $4.82 \pm 13.23$ | $-0.33$ |
| **EMSR548** (Dev) | 2021-10-25 16:55:57 | 2021-10-24 09:51:01 | $31.08\text{ h}$ | $0.00\%$ | Yes (100% cloud) | `2021-10-22T16` to `2021-10-25T16` | $32.6$ | $6.49 \pm 12.63$ | $+2.07$ |
| **EMSR348** | 2019-03-20 03:08:01 | 2019-03-12 07:30:19 | $187.63\text{ h}$ | $0.01\%$ | No (partial edge) | `2019-03-17T03` to `2019-03-20T03` | $43.9$ | $15.69 \pm 26.44$ | $+1.07$ |
| **EMSR468** | 2020-10-03 17:23:24 | 2020-09-28 10:20:31 | $127.05\text{ h}$ | $99.44\%$ | No | `2020-09-30T17` to `2020-10-03T17` | $87.8$ | $13.47 \pm 23.63$ | $+3.15$ |
| **EMSR517** | 2021-07-15 05:51:04 | 2021-07-11 10:40:31 | $91.18\text{ h}$ | $10.75\%$ | No | `2021-07-12T05` to `2021-07-15T05` | $78.6$ | $6.80 \pm 7.98$ | $+8.99$ |
| **EMSR464** | 2020-10-18 11:05:44 | 2020-10-17 03:17:29 | $31.80\text{ h}$ | $0.48\%$ | No | `2020-10-15T11` to `2020-10-18T11` | $564.2$ | $52.62 \pm 92.05$ | $+5.56$ |
| **EMSR357** | 2019-05-06 12:20:16 | 2019-05-03 04:47:09 | $79.55\text{ h}$ | $0.00\%$ | Yes (100% cloud) | `2019-05-03T12` to `2019-05-06T12` | $7.8$ | $5.13 \pm 18.80$ | $+0.14$ |
| **EMSR445** | 2020-06-25 04:20:22 | 2020-06-19 09:06:01 | $139.24\text{ h}$ | $87.17\%$ | No | `2020-06-22T04` to `2020-06-25T04` | $30.6$ | $7.96 \pm 10.22$ | $+2.22$ |
| **EMSR567** | 2022-02-23 19:14:07 | 2022-02-18 00:02:41 | $139.19\text{ h}$ | $99.12\%$ | No | `2022-02-20T19` to `2022-02-23T19` | $21.7$ | $14.11 \pm 27.83$ | $+0.27$ |
| **EMSR286** | 2018-05-21 10:49:46 | 2018-05-17 15:36:19 | $91.22\text{ h}$ | $55.88\%$ | No | `2018-05-18T10` to `2018-05-21T10` | $40.8$ | $47.52 \pm 27.72$ | $-0.24$ |

### Supplementary Figure S2: Spatial Diagnostic Comparisons for Additional Held-Out Events (Part 1)
![Figure S2. Additional Held-Out Validation Spatial Comparisons](../figures/figure_s2_validation_maps_part1.png)
**Figure S2.** Real five-channel Earth observation diagnostic comparisons on $10.0\text{ m}$ local UTM grids ($15.36\text{ km} \times 15.36\text{ km}$): `EMSR348` Mozambique (`EPSG:32737`), `EMSR517` Germany Moselle (`EPSG:32632`), `EMSR464` Vietnam Ha Tinh (`EPSG:32648`), and `EMSR357` India Mahanadi (`EPSG:32645`, showing the genuine Eastern ascending S1 orbit 85 boundary with Western edge quarantined as `UNRESOLVED`).

### Supplementary Figure S3: Spatial Diagnostic Comparisons for Remaining Held-Out & Development Events (Part 2)
![Figure S3. Steep Relief and Development Cohort Spatial Comparisons](../figures/figure_s3_validation_maps_part2.png)
**Figure S3.** Real five-channel Earth observation diagnostic comparisons on $10.0\text{ m}$ local UTM grids: `EMSR445` Ukraine Prut (`EPSG:32635`), `EMSR286` Colombia Cauca (`EPSG:32618`), `EMSR439` Bangladesh Development (`EPSG:32646`), and `EMSR548` Italy Catania Development (`EPSG:32633`).
