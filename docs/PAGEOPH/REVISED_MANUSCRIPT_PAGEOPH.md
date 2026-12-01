# Observability-Aware Satellite Flood Inundation Mapping: Quantifying Multi-Modal Evidence Fusion, Physical Ambiguity, and Abstention Across Multi-Continent Regimes

**Shubham Sharma$^{1,*}$**  
$^{1}$ School of Studies in Environmental Science, Pt. Ravishankar Shukla University, Raipur, Chhattisgarh, 492010, India  
$^*$ Corresponding author: Shubham Sharma (`ss677997@gmail.com`); ORCID: [0009-0009-2451-3461](https://orcid.org/0009-0009-2451-3461)

---

## Abstract
Automated satellite flood inundation mapping typically evaluates classifiers under the implicit assumption that all geographic pixels are equally observable. In reality, spaceborne synthetic aperture radar (SAR) and multispectral optical sensors encounter severe physical constraints—including radar layover and shadow in steep relief, dynamic water fluctuations in intertidal mudflats, cloud decks, and narrow channels below sensor resolution. Here, we evaluate **Earth One Flood**, a physics-constrained, five-channel flood mapping framework combining Sentinel-1 RTC SAR, Sentinel-2 L2A imagery, 38-year JRC surface-water baselines, Copernicus GLO-30 DEM topography, and antecedent hourly Open-Meteo ERA5 precipitation with an explicit **Continuous Observability Index ($O \in [0.0, 1.0]$)** and a tri-state decision contract (`FLOOD`, `NO_FLOOD`, or `UNRESOLVED` when $O < 0.50$). Rather than claiming universal ranking superiority over unsupervised SAR heuristics under extreme monsoonal flooding, we test whether physical observability gating acts as an objective **selective-mapping and false-alarm-suppression mechanism** that isolates sensor blind spots and improves event-level detection trade-offs without post-hoc calibration.

We evaluated the framework across 11 Copernicus Emergency Management Service (CEMS) flood activations spanning five continents on **label-blind $1536 \times 1536$ pixel grids at $10.0\text{ m} \times 10.0\text{ m}$ local UTM resolution ($235.93\text{ km}^2$ per activation)** centered deterministically on pre-delineation `areaOfInterestA` centroids (`3` development events; `8` held-out events). Crucially, to ensure confirmed non-flood ground truth, quantitative validation is masked strictly to the **CEMS analyzed footprint ($M_{\text{ref-valid}} = M_{\text{AOI}} \cap M_{\text{ImageFootprint}} \cap \neg M_{\text{NotAnalysed}}$: `9,727,871` held-out pixels verified inside analyzed CEMS polygons, excluding `9,146,497` unanalyzed outside-AOI or `Not Analysed` pixels as `NoData`)**, and non-flood hazard polygons (`6` mass-movement polygons in `EMSR286`) are excluded so only `'5-Flood'` reference extents are scored. Post-event Sentinel-1 pairs were anchored directly to CEMS reference acquisition timestamps with strict relative-orbit, orbit-pass, and repeat-cycle (`6–24 d`) matching validated via true transformed UTM-tile footprint intersection, paired with causal Sentinel-2 lookback (`0–8 d`, Scene Classification Layer classes $\{4, 5, 6\}$). Physical observability gating uses a potential-valley corridor inradius proxy ($S_{\text{scale}}$) rather than a hydraulic channel-width measurement, and antecedent ERA5 precipitation is applied as a tile-centroid scalar prior ($M_{\text{rain}}$). Using one unified exact Average Precision estimator (`sklearn.metrics.average_precision_score`) across both point metrics and spatial block-bootstrap intervals ($640\text{ m}$, $1,280\text{ m}$, and $2,560\text{ m}$ blocks, $B = 2,000$), development-cohort `EMSR629` achieved $0.85381$ PR-AUC ($0.85751$ resolvable, precision $69.77\%$, recall $84.07\%$, $F_1 = 0.7626$). Across the CEMS-validated held-out pool (`9,727,871` px), gating to the resolvable domain ($O \ge 0.50$, $48.69\%$ coverage, `4,736,281` px) raised macro PR-AUC by **$+27.7\%$ from $0.20298$ to $0.25929$** (all $8/8$ events exceeding chance `1.79x–75.26x`; $\overline{SR}_{\text{event}} = 13.07\times$ vs. $27.04\times$ full) and raised concatenated pixel-pooled PR-AUC by **$+12.1\%$ from $0.10999$ to $0.12326$** ($\text{pooled } SR_{\text{pool}} = 2.17\times$ vs. $2.83\times$ full; pooled $\Delta\text{AP}$ $95\%$ CI remains strictly positive across `640 m` [`+0.00874, +0.01808`], `1,280 m` [`+0.00680, +0.02088`], and `2,560 m` [`+0.00349, +0.02544`] blocks). Reconciling both operational thresholds inside the resolvable domain shows `16.38%` precision / `45.08%` recall ($F_1 = 0.2403$, `618,138` FP) at the raw pre-morphology score cutoff ($S \ge 0.20$) and `18.47%` precision / `41.36%` recall ($F_1 = 0.2553$, `490,399` FP, `−20.7%` FPs) in the post-$2 \times 2$-opening `tri_state == 1` output, while abstaining on `29.01%` (`109,744` px) of reference flood pixels as `UNRESOLVED`. In the strict primary $\le 24\text{ h}$ subset ($N=4$), `Mode B + O >= 0.50` led all baselines in both Macro (`0.26655`, $+10.1\%$) and Pooled PR-AUC (`0.20474`), while across all eight events cutting false positives by **$92.3\%$ vs. Mode A** (`7,976,907 -> 618,138` FP), **$77.9\%$ vs. unconstrained Otsu** (`2,803,199` FP), and **$57.9\%$–$68.9\%$ vs. matched-$48.69\%$-coverage Otsu controls** (`Otsu Top-k`: `1,988,284` FP, `0.21596` macro / `0.16904` pooled AP; `Otsu + O >= 0.50`: `1,466,639` FP, `0.18464` macro / `0.17041` pooled AP), though Otsu retains higher overall pooled AP and recall (`78.70%–86.45%`). Matched-coverage ablation confirmed that topographic slope/relief gates ($T_{\text{terrain}}, G_{\text{geom}}$) drive ranking gains while corridor-inradius ($S_{\text{scale}}$) and tidal ($W_{\text{water}}$) penalties trade minor AP variation for conservative false-alarm suppression.

**Keywords:** Flood detection; Sentinel-1 SAR; Sentinel-2; Earth observation; Observability modeling; Abstention; Copernicus EMS; Pure and Applied Geophysics.

---

## 1. Introduction

Satellite remote sensing provides indispensable synoptic capability for rapid disaster assessment during extreme flood events (Schumann et al., 2018; DeVries et al., 2020). Spaceborne synthetic aperture radar (SAR), particularly the European Space Agency’s (ESA) Copernicus Sentinel-1 C-band constellation, represents the primary operational data source for flood delineation because microwave signals penetrate cloud decks and operate independently of solar illumination (Torres et al., 2012; Twele et al., 2016). When specular reflection off smooth, standing water surfaces scatters radar pulses away from the side-looking antenna, open floodwater appears as distinct dark regions with low backscatter coefficients ($\sigma^0_{\text{VV}} < -14\text{ dB}$, $\Delta\sigma^0_{\text{VV}} \le -2\text{ dB}$) (Boni et al., 2016; Giustarini et al., 2013). Complementary multispectral optical observations from Sentinel-2 MSI offer higher spatial resolution ($10\text{--}20\text{ m}$) and diagnostic water absorption indices (e.g., Modified Normalized Difference Water Index, MNDWI), though their operational utility is frequently curtailed by persistent storm clouds during monsoon depressions and cyclones (Drusch et al., 2012; Pekel et al., 2016).

Despite the proliferation of multi-modal machine learning algorithms and deep convolutional neural networks for flood detection (e.g., Bonavitacola et al., 2021; Mateo-Garcia et al., 2021; Rahman et al., 2021), standard evaluation protocols almost universally frame flood delineation as an unconstrained, binary pixel-level classification task: assigning every pixel to either `FLOOD` (`1`) or `NO_FLOOD` (`0`). This formulation rests on an implicit, physically untenable assumption: that every geographic pixel within a satellite scene is equally observable and physically interpretable.

Physically, this assumption breaks down across numerous real-world landscapes:
1. **Side-Looking Radar Geometry:** In steep alpine valleys and dissected topography, radar foreshortening, layover, and shadow obscure narrow river channels, creating geometric blind spots where backscatter is uninformative or permanently suppressed (Bauer-Marschallinger et al., 2022; Shen et al., 2019).
2. **Narrow Potential-Valley Corridor Proxy ($S_{\text{scale}}$):** In narrow incised river valleys and fragmented drainage corridors whose geometric corridor inradius falls below a $20\text{ m}$ ($2$-pixel) proximity cutoff, mixed pixels yield attenuated backscatter contrast against adjacent bank vegetation or steep margins (DeVries et al., 2020).
3. **Dynamic Intertidal Ambiguity:** In low-lying coastal deltas, regular tidal fluctuations, intertidal mudflats, and aquaculture ponds exhibit backscatter characteristics that mirror anomalous floodwaters, confounding simple change detection against single pre-event scenes (Pekel et al., 2016; Bioresita et al., 2018).
4. **Permanent vs. Novel Inundation:** Natural seasonal water bodies, reservoirs, and perennial river channels naturally exhibit specular radar reflection; classifying them as floods introduces large false positive biases unless gated by multi-decadal hydrological water occurrence climatologies.

When an automated model evaluates a satellite scene over such unobservable terrain, an algorithm forced into a binary classification choice encounters fundamental physical limitations: it must either produce a false alarm (e.g., mistaking a radar shadow on a mountain slope for standing water) or emit a false negative (failing to detect water in a narrow, shadowed gorge), declaring dry ground when the sensor was effectively blind. Operational disaster mapping systems have increasingly recognized this challenge. A prominent milestone is the European Commission's Copernicus Global Flood Monitoring (GFM) service, which operates an automated processing pipeline over global Sentinel-1 SAR streams (Bauer-Marschallinger et al., 2022). GFM integrates an ensemble likelihood approach (TU Wien, DLR, and LIST algorithms) alongside static and dynamic advisory flags and exclusion masks for radar shadow, layover, low-backscatter sand/asphalt, and permanent water. The scientific focus of the present work lies in explicitly separating *algorithmic flood evidence* from *physical sensor observability*: the Earth One Observability Index ($O$) parameterizes the electromagnetic and geometric capacity of spaceborne instruments to resolve surface inundation without ambiguity (integrating slope distortion, $50\text{ m} \times 50\text{ m}$ local relief roughness, coastal intertidal dynamics, potential-valley corridor inradius scaling relative to a $20\text{ m}$ proxy threshold, and sensor/DEM validity) and formalizes that observability into a mutually exclusive tri-state decision contract (`FLOOD`, `NO_FLOOD`, `UNRESOLVED`).

### The Present Study & Testable Hypothesis
To evaluate observability-aware mapping rigorously on real multi-sensor Earth observation stacks without synthetic calibration or post-hoc threshold overfitting, **Earth One Flood** combines physics-constrained evidence fusion, regime-routed sensitivity weighting, an explicit **Continuous Observability Index ($O \in [0.0, 1.0]$)**, and a **Resolution-Aware Tri-State Interpretation Contract**:
$$\text{Decision}(p) = \begin{cases} \text{FLOOD} & \text{if } O(p) \ge 0.50 \land S(p) \ge 0.20 \\ \text{NO\_FLOOD} & \text{if } O(p) \ge 0.50 \land S(p) < 0.20 \\ \text{UNRESOLVED} & \text{if } O(p) < 0.50 \end{cases}$$
The state `UNRESOLVED` explicitly denotes an *observational limitation of the remote sensing system*, refusing to convert a sensor blind spot or missing swath edge into a misleading dry-land assertion.

We frame this study around **one testable scientific hypothesis**:
> *In satellite remote sensing of flood inundation, multiplicative physical evidence gating combined with an explicit Continuous Observability Index ($O \ge 0.50$) serves as an objective selective-mapping and false-alarm-suppression mechanism—isolating sensor blind spots, improving event-level ranking fidelity (`Macro PR-AUC`), and sharply curtailing upland and shadow false alarms compared to unconstrained linear blending and single-channel SAR thresholding across multi-continent campaigns—while openly exposing regime-specific trade-offs in recall, pooled PR-AUC, and extreme tropical cropland wetness.*

---

## 2. Materials and Methods

### 2.1 External Earth Observation Data, Master Cohort Specification, and Operative Configuration
All satellite Earth observation layers were queried programmatically via standard SpatioTemporal Asset Catalog (STAC) interfaces (Microsoft Planetary Computer STAC API) and reprojected onto the exact local Universal Transverse Mercator (UTM / WGS 84 datum) coordinate reference system of each Copernicus activation centroid (Table 1; Zones `EPSG:32618` through `EPSG:32756`).

To prevent window-selection leakage, target evaluation windows were defined strictly **label-blind** via `choose_unbiased_aoi_utm_grid()` in `scripts/extract_real_eo_validation_stacks.py`: each tile is centered deterministically on the geometric centroid of the pre-delineation Copernicus Emergency Management Service operational request boundary (`{ACT}_area_of_interest_a.shp`), without inspecting flood polygons (`{ACT}_observed_event_a.shp`). Each tile was snapped to $10.0\text{ m}$ metric UTM coordinates on an integer-snapped $1536 \times 1536$ pixel grid ($15.36\text{ km} \times 15.36\text{ km} = 235.93\text{ km}^2$ per activation; `2,359,296` pixels/activation) prior to computing metric slopes, $5 \times 5$ ($50\text{ m} \times 50\text{ m}$) local relief, potential-valley Euclidean corridor distances, model evidence scores, and spatial semivariograms.

Crucially, Copernicus Rapid Mapping analysts only inspect and delineate flood extent strictly *within* analyzed image footprints inside each activation's declared `{ACT}_area_of_interest_a.shp` boundary—areas of a fixed $15.36\text{ km} \times 15.36\text{ km}$ UTM tile falling outside `areaOfInterestA` (such as peripheral hills in `EMSR464` Vietnam [`25.25%` AOI], `EMSR445` Ukraine [`36.40%`], `EMSR567` Australia [`33.76%`], or `EMSR286` Colombia) or explicitly flagged as `'Not Analysed'` / `'Not Analysed - No data'` inside `{ACT}_image_footprint_a.shp` (`sensor_metadata_a` in `EMSR286`) were never analyzed by CEMS and cannot serve as confirmed dry ground. Accordingly, `rasterize_cems_reference_masks()` constructs an explicit combined **CEMS Reference-Validity Mask ($M_{\text{ref-valid}} = M_{\text{AOI}} \cap M_{\text{ImageFootprint}} \cap \neg M_{\text{NotAnalysed}}$)** from `{ACT}_area_of_interest_a.shp` and `{ACT}_image_footprint_a.shp` (`1` = analyzed and cloud-free/mapped within CEMS AOI & footprint; `0` = outside AOI, outside footprint, or flagged `Not Analysed`, treated as reference `NoData` across all metric, confusion-matrix, baseline, ablation, calibration, and bootstrap scripts). This intersection excludes `Not Analysed` internal sectors in four activations (`EMSR629`: `-10,721` px; `EMSR348`: `-16,317` px, clipping `18` border flood pixels; `EMSR468`: `-7,161` px; `EMSR286`: `-10,581` px [`9.85%` of its AOI], clipping `58` border flood pixels) and excludes all `6` `'6-Mass Movement'` (`Landslide` / rocky-deposit, `792` non-overlapping px) features in `EMSR286` so only `'5-Flood'` reference records are scored. Across the eight held-out activations, this yields **`9,727,871` CEMS-validated held-out pixels** (`51.54%` of `18,874,368` raw tile pixels, with `9,146,497` outside-AOI / `Not Analysed` pixels excluded cleanly) containing **`614` to `123,642` (`378,295` total) held-out flood reference pixels** (and `4,739,897` validated development pixels).

![Figure 1. Earth One Flood Architecture and Component Dependency Diagram](../figures/figure_1_architecture.png)
**Figure 1.** End-to-end architectural workflow and component dependency diagram for Earth One Flood (`v2.3.1-publication`, regenerated at $600\text{ DPI}$ with vector `.svg` source from `scripts/generate_reconciled_figures.py`). Satellite observations (including combined reference validity $M_{\text{ref-valid}}$) and physical priors feed into two distinct analytical branches: Gated Evidence Fusion (candidate score $S_{\text{cand}}$ with `classify_biophysical_regime()`) and Continuous Observability Modeling (pixel interpretability $O$), which intersect exclusively at the Tri-State Decision Contract.

![Figure 2. Geographic Distribution of 11 Copernicus EMS Flood Study Sites Across 5 Continents](../figures/figure_2_global_study_sites.png)
**Figure 2.** Global geographic distribution of all 11 Copernicus EMS Rapid Mapping activations across five continents. Orange squares denote the three-event development cohort (`EMSR439`, `EMSR629`, `EMSR548`); green circles denote the eight-event held-out validation pool evaluated zero-shot without parameter tuning.

#### Operative 10 m Configuration Reconciliation and Three-Stage Archive Provenance
To maintain complete reproducibility without overwriting historical release provenance, legacy `v1.0` freeze metadata (`configs/flood/frozen_v1.0/` and `results/flood_v1.0/flood_engine_frozen_v1.0_manifest.json`, commit `1079e36`, SHA-256 `89ae5282b21e4bef038c73b7226d847fc75c0f7739f66b850f3270f0c177f8c4`) and the legacy $512 \times 512$ cohort archive (`results/flood_v1.0/frozen_cohort_manifest.json`) are preserved untouched, while all $1536 \times 1536$ UTM $10.0\text{ m}$ pipelines follow a **strict three-stage provenance separation** recorded explicitly inside `results/flood_v1.0/real_eo_extraction_manifest.json`, `held_out_evaluation_summary.json`, and `observability_calibration.json`:
1. **Stage 1 — Original Sensor-Stack Extraction & Inference (`ab9d2ed5`, manifest parent `3a501bc`, `resumed_from_cache = false`):** Initial full STAC (`sentinel-1-rtc`, `sentinel-2-l2a`, `cop-dem-glo-30`, `jrc-gsw`) and Open-Meteo ERA5 retrieval plus zero-shot `v2.3.1-publication` model inference (`cand_score`, `obs_index`, `tri_state`). All 11 `.npz` EO feature/score tensors (`eo_tensor_sha256`) and original archive SHA-256 digests are preserved bit-for-bit untouched.
2. **Stage 2 — Reference-Mask Refresh (`--refresh-ref-masks` under `M_ref-valid`):** Executed deterministically on the Stage-1 `.npz` archives via bundled `{ACT}_area_of_interest_a.shp`, `{ACT}_image_footprint_a.shp`, and `'5-Flood'` `observed_event_a.shp` shapefiles (`data/cems_reference_vectors/`), recomputing solely `ref_mask` (`ref_mask_sha256`) and `ref_valid_mask` (`ref_valid_mask_sha256`) without altering any satellite observation or model prediction array (verified against `eo_tensor_sha256`).
3. **Stage 3 — Authoritative Operative Evaluation Contract (`v2.3.1-publication`):** Single unified configuration via `load_operative_flood_config()` and `load_regime_router_config()` in `src/earth_one/flood.py`:
- **Authoritative Operative Configuration:** `configs/flood/v2.3_operative_utm10m/operative_config.json` (SHA-256 `6e374d9e76d10d1d2b9f396f7eb907279f0bb7935c7ab746db15c3ff331d53d8`), specifying the $1536 \times 1536$ grid at $10.0\text{ m}$ UTM spacing, $5 \times 5$ ($50\text{ m} \times 50\text{ m}$) relief window, $20.0\text{ m}$ sub-pixel corridor inradius proxy threshold, strict $0\text{–}8\text{ d}$ causal Sentinel-2 lookback, strict `[5.5, 24.5]`-day same-orbit/pass Sentinel-1 repeat-pass baseline, $72\text{ h}$ strictly antecedent hourly Open-Meteo ERA5 accumulation paired with rolling 3-day daily `1991–2020` climatology, **all five regime-router override presets (`regime_router` v0.2)**, operating thresholds ($T_{\text{det}} = 0.20, O_{\text{thresh}} = 0.50$), and unified PR-AUC estimator (`sklearn.metrics.average_precision_score`).
- **Authoritative Extraction & Validation Manifests:** `results/flood_v1.0/real_eo_extraction_manifest.json` and `results/flood_v1.0/validation_manifest_1536_utm10m.json` (`schema = earth_one_real_eo_5ch_utm10m_v3.1`), logging stage-specific Git commit hashes, `operative_config_sha256`, STAC asset IDs, UTC acquisition timestamps, Sentinel-1 orbit/pass metadata, and immutable tensor/mask SHA-256 checksums.

#### Sentinel-1 Timing Anchoring, Strict Orbit Matching, and Exact Transformed UTM Polygon Intersection
In automated STAC retrieval, matching post-event SAR solely by nominal calendar date or rectangular WGS84 bounding boxes creates two pitfalls: (a) non-optimal temporal gaps relative to the CEMS high-resolution reference acquisition ($t_{\text{ref}}$), and (b) false "full coverage" acceptance for tilted ascending/descending SAR swaths (for example, India `EMSR357` orbit 48 had $98.6\%$ rectangular STAC `bbox` overlap but only $2.6\%$ true footprint intersection).

To eliminate both artifacts, `select_best_rtc_pair()` and `select_best_s2_group()` in `scripts/extract_real_eo_validation_stacks.py` transform the exact local metric UTM $15.36\text{ km} \times 15.36\text{ km}$ square polygon directly into WGS 84 (`utm_poly_wgs84 = shape(transform_geom(utm_crs, "EPSG:4326", mapping(box(*utm_bounds))))`) and enforce three formal selection rules:
1. **CEMS Reference Anchoring:** All post-event Sentinel-1 RTC candidates within $t_{\text{ref}} \pm 10\text{ d}$ are ranked by absolute time offset $\lvert \Delta t \rvert = \lvert t_{\text{S1, post}} - t_{\text{ref}} \rvert$ computed directly from UTC timestamps.
2. **Exact Transformed UTM Polygon Intersection:** Footprint coverage is evaluated via Shapely polygon union intersection against `utm_poly_wgs84` ($\ge 80\%$ pair overlap preferred within $\lvert \Delta t \rvert \le 72\text{ h}$; $\ge 45\%$ floor to retain legitimate half-swath coastal scenes such as `EMSR357` orbit 85 at $48.10\%$ pair overlap rather than empty swath slivers).
3. **Strict Repeat-Pass Pairing:** Every candidate post-event overpass must be paired with a pre-event scene acquired on the identical `sat:relative_orbit` and identical `sat:orbit_state` (`ascending` or `descending`) strictly $5.5\text{–}24.5\text{ days}$ ($6$, $12$, or $24\text{ d}$ exact Sentinel-1 repeat cycle) prior to $t_{\text{S1, post}}$.

We pre-specified explicit temporal sensitivity windows: **Primary Window** ($\lvert \Delta t \rvert \le 24\text{ h}$, $N=4$ held-out events), **Sensitivity Windows** ($\lvert \Delta t \rvert \le 48\text{ h}$, $N=5$; $\lvert \Delta t \rvert \le 72\text{ h}$, $N=7$), and an **Out-of-Window Sensitivity Flag** ($\lvert \Delta t \rvert > 72\text{ h}$: Australia `EMSR567`, $\Delta t = -109.96\text{ h}$ [4.58 d prior to the Feb 28 RADARSAT-2/SPOT-7 CEMS reference], retained in the eight-event master validation table for cohort completeness while evaluated separately in Section 3.1b). Concise cohort specifications appear in **Table 1**, with complete S1 pre-event timestamps, repeat cycle intervals, causal S2 gaps, and ERA5 windows detailed in **Supplementary Tables S3 and S5**.

**Table 1.** Master Cohort Summary across 11 Copernicus EMS Activations (`1536 x 1536` Local UTM at $10.0\text{ m}$, Combined CEMS `areaOfInterestA ∩ imageFootprintA ∩ (~NotAnalysed)` `5-Flood` Reference).
| Activation & Country | Hydrologic Regime | UTM CRS | CEMS Reference Time (UTC) & Sensor | S1 Post Time (UTC) & Orbit | $\Delta t = t_{\text{S1}} - t_{\text{ref}}$ ($\lvert \Delta t \rvert$) | Temporal Tier | Valid Pixels (%) | Flood Px ($\pi_{\text{valid}}$) | Role |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **EMSR439** Bangladesh | Coastal Estuary / Tidal | `EPSG:32646` | 2020-05-24 04:36 (`Pléiades 0.5m`) | 2020-05-23 23:48 (`77 Desc`) | $-4.79\text{ h}$ ($4.79\text{ h}$) | $\le 24\text{ h}$ Primary | $102,236$ ($4.33\%$) | $2,707$ ($2.65\%$) | Dev |
| **EMSR629** Pakistan | Inland Riverine Mega | `EPSG:32642` | 2022-08-30 07:45 (`SPOT-6/7 1.5m`) | 2022-08-30 01:26 (`78 Desc`) | $-6.32\text{ h}$ ($6.32\text{ h}$) | $\le 24\text{ h}$ Primary | $2,348,575$ ($99.55\%$) | $1,053,337$ ($44.85\%$) | Dev |
| **EMSR548** Italy (Catania) | Inland Riverine Pluvial | `EPSG:32633` | 2021-10-26 10:14 (`Pléiades 0.5m`) | 2021-10-25 16:55 (`44 Asc`) | $-17.30\text{ h}$ ($17.30\text{ h}$) | $\le 24\text{ h}$ Primary | $2,289,086$ ($97.02\%$) | $5,688$ ($0.25\%$) | Dev |
| **EMSR348** Mozambique | Coastal Estuarine Tidal | `EPSG:32737` | 2019-03-20 08:45 (`WV-2 0.5m`) | 2019-03-20 03:08 (`6 Desc`) | $-5.62\text{ h}$ ($5.62\text{ h}$) | $\le 24\text{ h}$ Primary | $2,342,979$ ($99.31\%$) | $123,642$ ($5.28\%$) | Test ($H$) |
| **EMSR468** Italy (Tanaro) | Steep Alpine Pluvial | `EPSG:32632` | 2020-10-04 10:30 (`SPOT-7`+Aerial) | 2020-10-03 17:23 (`88 Asc`) | $-17.11\text{ h}$ ($17.11\text{ h}$) | $\le 24\text{ h}$ Primary | $1,839,857$ ($77.98\%$) | $8,973$ ($0.49\%$) | Test ($M$) |
| **EMSR517** Germany (Moselle) | Temperate Fluvial Basin | `EPSG:32632` | 2021-07-15 11:15 (`Pléiades`+Aerial) | 2021-07-15 05:51 (`37 Desc`) | $-5.40\text{ h}$ ($5.40\text{ h}$) | $\le 24\text{ h}$ Primary | $837,973$ ($35.52\%$) | $614$ ($0.07\%$) | Test ($M$) |
| **EMSR464** Vietnam | Tropical Monsoon Pluvial | `EPSG:32648` | 2020-10-20 03:20 (`S2` & `SPOT-6`) | 2020-10-18 11:05 (`128 Asc`) | $-40.24\text{ h}$ ($40.24\text{ h}$) | $\le 48\text{ h}$ Sens. | $595,702$ ($25.25\%$) | $10,067$ ($1.69\%$) | Test ($M$) |
| **EMSR357** India (Mahanadi) | Coastal / Riverine Delta | `EPSG:32645` | 2019-05-04 06:00 (`Cartosat-2/WV-3`) | 2019-05-06 12:20 (`85 Asc`) | $+54.34\text{ h}$ ($54.34\text{ h}$) | $\le 72\text{ h}$ Sens. | $2,359,296$ ($100.00\%$) | $90,804$ ($3.85\%$) | Test ($H$) |
| **EMSR445** Ukraine (Prut) | Fluvial Valley | `EPSG:32635` | 2020-06-25 08:30 (`SPOT-6/7 1.5m`) | 2020-06-25 04:20 (`109 Desc`) | $-4.16\text{ h}$ ($4.16\text{ h}$) | $\le 24\text{ h}$ Primary | $858,795$ ($36.40\%$) | $22,805$ ($2.66\%$) | Test ($M$) |
| **EMSR567** Australia (Mary) | Inland Fluvial Basin | `EPSG:32756` | 2022-02-28 09:12 (`RS-2 3m/SPOT-7`) | 2022-02-23 19:14 (`147 Desc`) | $-109.96\text{ h}$ ($109.96\text{ h}$) | $> 72\text{ h}$ Excluded* | $796,419$ ($33.76\%$) | $108,001$ ($13.56\%$) | Test ($M$) |
| **EMSR286** Colombia (Cauca) | Dissected Alpine Valley | `EPSG:32618` | 2018-05-18 15:30 (`Pléiades 0.5m`) | 2018-05-21 10:49 (`142 Desc`) | $+67.33\text{ h}$ ($67.33\text{ h}$) | $\le 72\text{ h}$ Sens. | $96,850$ ($4.11\%$) | $13,389$ ($13.82\%$) | Test ($H$) |

*Notes:* Held-out activations (`N=8`) divide chronologically into Modern (`M`, 2020–2022, $N=5$) and Historical (`H`, 2018–2019, $N=3$). Full S1 pre-event timestamps, repeat cycles (`6–24 d`), S2 causal timestamps, and ERA5 windows appear in Supplementary Table S5.

---

### 2.2 Satellite Preprocessing Workflows and Causal Constraints
1. **Sentinel-1 SAR RTC:** Radiometrically Terrain Corrected (`sentinel-1-rtc`) dual-polarization (VV and VH) Interferometric Wide (IW) products at $10.0\text{ m}$ local UTM linear $\sigma^0$ were paired under strict identical `sat:relative_orbit` and `sat:orbit_state` ($6\text{–}24\text{ d}$ pre-event cycle). Linear power validity ($\sigma^0_{\text{linear}} > 0$) was verified pixel-wise before logarithmic conversion to dB (`sar_valid_mask`).
2. **Causal Sentinel-2 MSI L2A ($0 \le t_{\text{S1}} - t_{\text{S2}} \le 8\text{ days}$):** Bottom-Of-Atmosphere (`sentinel-2-l2a`) tiles were restricted **strictly causally** to $[t_{\text{S1, post}} - 8\text{ d},\, t_{\text{S1, post}}]$ relative to the selected Sentinel-1 post-event timestamp ($t_{\text{S1, post}}$). Pixel-wise Scene Classification Layer (SCL) filtering admitted strictly clear surface classes $\{4\text{ [vegetation]}, 5\text{ [bare soil]}, 6\text{ [water]}\}$ (`opt_valid_mask`), masking classes $\{0, 1, 2, 3, 7, 8, 9, 10, 11\}$ so completely overcast scenes (`s2_clear_fraction = 0.0000` in Catania `EMSR548` and India `EMSR357`) fall back deterministically to Sentinel-1 SAR without penalizing flood scores (full S1–S2 gaps **`31.08–187.63 h`** logged in **Supplementary Table S5**).
3. **Topography (Copernicus DEM GLO-30):** Bilinearly resampled onto the exact $10.0\text{ m}$ UTM grid; slope $\theta$ (degrees) was computed at $10.0\text{ m}$ metric spacing and local relief roughness $\Delta h_{50\text{m}} = \max(h) - \min(h)$ was computed over a $5 \times 5$ pixel window ($50\text{ m} \times 50\text{ m}$).
4. **Permanent Water Prior (JRC Global Surface Water v1.3):** Nearest-neighbor resampled to $10.0\text{ m}$ local UTM (`jrc_valid_mask` tracked; 38-year occurrence $f_{\text{perm}} \in [0, 1]$; Pekel et al., 2016).
5. **Antecedent Hourly Event Rainfall & Spatially Uniform Centroid Prior (Open-Meteo ERA5 API):** For every activation, event total precipitation was queried live via the Open-Meteo Historical Weather Archive API (underlying ECMWF ERA5 reanalysis; Muñoz-Sabater et al., 2021) at the **single tile-centroid coordinate (`cen_lat`, `cen_lon`)** using strictly antecedent **hourly** precipitation over the $72\text{ h}$ window ending prior to the truncated UTC Sentinel-1 acquisition hour ($[t_{\text{hour}} - 72\text{ h},\, t_{\text{hour}})$):
   $$P_{72\text{h}}(t_{\text{S1}}) = \sum_{h = t_{\text{hour}} - 72}^{t_{\text{hour}} - 1} P_h$$
   Site-specific standardized anomalies ($Z_{\text{rain}}$) compare $P_{72\text{h}}$ against the `1991–2020` same-calendar-month baseline computed from **rolling 3-day sums of daily ERA5 precipitation totals (`precipitation_sum`)** retrieved at the same tile centroid—forming an approximate daily-aligned $72\text{ h}$ climatology rather than a full $30$-year hourly climatology (`Table S5`). Crucially, the resulting meteorological corroboration score (`M_rain`) is broadcast as a **spatially uniform scalar field across each $15.36\text{ km} \times 15.36\text{ km}$ tile**, representing macro-synoptic storm wetness across events while capturing **zero intra-tile rainfall gradients**. Optional offline adapters for local CDS ERA5-Land NetCDF files and GPM IMERG (`src/earth_one/flood_rainfall.py`) were not invoked in the 11-event validation pipeline.

---

### 2.3 Gated Physical Evidence Fusion Formulation
Unlike unconstrained additive models that permit false alarms in physically impossible locations, Earth One adopts **Gated Physical Evidence Fusion**:
$$S_{\text{candidate}} = S_{\text{water}} \cdot M_{\text{novelty}} \cdot M_{\text{terrain}} \cdot M_{\text{rain}}$$

In traditional additive linear blending (`linear_blend` Mode A: $S = w_1 S_{\text{SAR}} + w_2 S_{\text{opt}} + w_3 M_{\text{novelty}} + w_4 M_{\text{terrain}} + w_5 M_{\text{rain}}$), static terrain and novelty terms mathematically overwhelm $T_{\text{det}} = 0.20$ even on dry uplands, generating `7,976,907` false positive pixels (`21.99x` area bias across `9,727,871` CEMS-validated pixels in Table 4A), compared to `662,317` false positives (`2.10x` area bias, $-91.7\%$ FP reduction) under unconstrained multiplicative `Mode B`. Under `gated_physics`, weights `weight_sar` and `weight_optical` govern conditional water fusion whenever both SAR and optical observations are valid (Section 2.4 / Supplementary Table S6), while `weight_novelty`, `weight_rain`, and `weight_terrain` enter solely under legacy `linear_blend`.

#### 1. Direct Water Evidence ($S_{\text{water}} \in [0.0, 1.0]$)
For Sentinel-1 backscatter (global baseline $\Delta\sigma^0_{\text{thresh}} = -2.0\text{ dB}$; regime-routed thresholds in **Table S6**):
$$\Delta\sigma^0_{\text{VV}} = \sigma^0_{\text{VV, event}} - \sigma^0_{\text{VV, before}} \quad (\text{dB})$$
$$S_{\text{delta, VV}} = \text{clip}\left(\frac{-\Delta\sigma^0_{\text{VV}} + \Delta\sigma^0_{\text{thresh}}}{4.0}, 0.0, 1.0\right), \quad S_{\text{abs, VV}} = \text{clip}\left(\frac{-14.0 - \sigma^0_{\text{VV, event}}}{8.0} + 0.5, 0.0, 1.0\right)$$
$$S_{\text{SAR, VV}} = 0.60 S_{\text{delta, VV}} + 0.40 S_{\text{abs, VV}}$$
With cross-polarization VH (`S_delta,VH` matching $\Delta\sigma^0_{\text{thresh}} = -2.0\text{ dB}$, `S_abs,VH` ceiling $-20.0\text{ dB}$):
$$S_{\text{SAR}} = 0.55 S_{\text{SAR, VV}} + 0.45 S_{\text{SAR, VH}}$$
For clear optical Sentinel-2 pixels ($\text{SCL} \in \{4, 5, 6\}$):
$$S_{\text{opt}} = 0.40\,\text{clip}(2.0 \cdot \text{NDWI} + 0.50, 0, 1) + 0.60\,\text{clip}(2.0 \cdot \text{MNDWI} + 0.50, 0, 1)$$
$$S_{\text{water}} = \begin{cases} \frac{w_{\text{SAR}} S_{\text{SAR}} + w_{\text{opt}} S_{\text{opt}}}{w_{\text{SAR}} + w_{\text{opt}}} & \text{if both valid } (\text{global: } w_{\text{SAR}}=0.35,\, w_{\text{opt}}=0.25) \\ S_{\text{SAR}} & \text{if only SAR valid} \\ S_{\text{opt}} & \text{if only optical valid} \end{cases}$$

#### 2. Hydrological Novelty Gate ($M_{\text{novelty}} \in [0.0, 1.0]$)
$$M_{\text{novelty}} = \text{clip}\left(1.0 - \frac{f_{\text{perm}}}{f_{\text{max}}}, 0.0, 1.0\right)$$
where global $f_{\text{max}} = 0.80$ (regime-routed overrides: `0.75` Coastal, `0.60` Wetland; Table S6); defaults to $1.0$ if `jrc_valid_mask == False`.

#### 3. Topographic Plausibility Gate ($M_{\text{terrain}} \in [0.0, 1.0]$)
$$M_{\text{terrain}} = \begin{cases} 1.0 & \text{if } \theta \le \theta_{\text{flat}} \\ \text{clip}\left(1.0 - \frac{\theta - \theta_{\text{flat}}}{\theta_{\text{cut}} - \theta_{\text{flat}}}, 0.0, 1.0\right) & \text{if } \theta_{\text{flat}} < \theta \le \theta_{\text{cut}} \\ 0.0 & \text{if } \theta > \theta_{\text{cut}} \end{cases}$$
where global $(\theta_{\text{flat}}, \theta_{\text{cut}}) = (8.0^\circ, 15.0^\circ)$ and `INLAND_RIVERINE_PLUVIAL` tightens the ramp to $(6.0^\circ, 12.0^\circ)$ (Table S6).

#### 4. Meteorological Corroboration Gate ($M_{\text{rain}} \in [0.715, 1.00]$)
In `compute_rainfall_context()` (`src/earth_one/flood.py`), low antecedent rainfall below `15.0 mm` defaults to a constant background score `0.05` so dry-weather upstream surge/snowmelt floods are never suppressed:
$$S_{\text{rain}} = \begin{cases} 0.05, & P_{72\text{h}} < 15\text{ mm} \\ \text{clip}\left(0.60 \frac{P_{72\text{h}}}{100\text{ mm}} + 0.40 \frac{Z_{\text{rain}} + 1.0}{4.0}, 0.0, 1.0\right) \cdot D_{\text{peak}}, & P_{72\text{h}} \ge 15\text{ mm} \end{cases}$$
where temporal peak decay $D_{\text{peak}} = 0.50 + 0.50 e^{-\Delta t_{\text{peak}} / 72\text{ h}}$ and the final gating factor is:
$$M_{\text{rain}} = 0.70 + 0.30\,S_{\text{rain}}$$

---

### 2.4 Biophysical Regime Routing and Configuration Parameters
Pre-event DEM elevation, slope, and JRC water occurrence descriptors computed over each $1536 \times 1536$ tile deterministically classify each AOI (`src/earth_one/regime_router.py`, version `0.2`):
- **Separation of Config-Driven Presets vs. Branch-Selection Rules:** Numeric fusion parameter presets for all five branches (`weight_sar`, `weight_optical`, linear weights, `sar_delta_vv_thresh_db`, `permanent_water_max_freq`, and slope transition angles) are stored declaratively in `configs/flood/v2.3_operative_utm10m/operative_config.json` under `regime_router` and loaded via `load_regime_router_config()` (**Supplementary Table S6**). Conversely, the biophysical branch-selection thresholds (e.g., relief $> 60\text{ m}$, steep $> 10\%$, coastal/marine $> 4\%$, elevation percentiles) and linear confidence formulas ($C$) remain encoded programmatically inside `classify_biophysical_regime()` in `src/earth_one/regime_router.py`.
- `INLAND_RIVERINE_PLUVIAL` (`EMSR548`, `EMSR468`, `EMSR517`, `EMSR445`, `EMSR567`, `EMSR286`): $w_{\text{SAR}}=0.35, w_{\text{opt}}=0.25$, tightened slope ramp $6^\circ\text{–}12^\circ$.
- `COASTAL_ESTUARINE_TIDAL` (`EMSR439`, `EMSR348`, `EMSR464`, `EMSR357`): $w_{\text{SAR}}=0.32, w_{\text{opt}}=0.28$, stricter backscatter change threshold $\Delta\sigma^0_{\text{VV}} \le -2.2\text{ dB}$, permanent water cap $f_{\text{max}} = 0.75$.
- `INLAND_RIVERINE_MEGA` (`EMSR629`): $w_{\text{SAR}}=0.40, w_{\text{opt}}=0.25$, global slope $8^\circ\text{–}15^\circ$ and $f_{\text{max}} = 0.80$.
- `WETLAND_SEASONAL` (seasonal water $\ge 0.20$): $w_{\text{SAR}}=0.30, w_{\text{opt}}=0.30$, strict novelty cap $f_{\text{max}} = 0.60$.
- `MIXED_UNCERTAIN` ($C < 0.60$): sets $C = 0.0$ and falls back purely to $S_{\text{global}}$.

Final evidence blends global and routed hypotheses via $S_{\text{final}} = (1 - C) S_{\text{global}} + C S_{\text{regime}}$.

---

### 2.5 Continuous Observability Index ($O$) and Resolution-Aware Contract
The Continuous Observability Index $O \in [0.0, 1.0]$ decomposes observational quality into five multiplicative factors:
$$O = S_{\text{scale}} \times W_{\text{water}} \times G_{\text{geom}} \times T_{\text{terrain}} \times D_{\text{validity}}$$
1. **Sensor and DEM Validity Indicator ($D_{\text{validity}} \in \{0, 1\}$):** $D_{\text{validity}} = (D_{\text{SAR}} \lor D_{\text{optical}}) \land D_{\text{DEM}}$. Across the 11 extractions (`results/flood_v1.0/real_eo_extraction_manifest.json`), `dem_valid_fraction == 1.0000` and `jrc_valid_fraction == 1.0000` everywhere, while `valid_sar_fraction == 1.0000` on 9/11 tiles, `0.9203` on Mozambique `EMSR348`, and `0.4823` on India `EMSR357` (Eastern ascending swath edge).
2. **Topographic Slope Penalty ($T_{\text{terrain}}$):** $T_{\text{terrain}} = \text{clip}(1.0 - \theta / 15.0^\circ, 0.0, 1.0)$.
3. **Radar Relief Roughness ($G_{\text{geom}}$):** $G_{\text{geom}} = \text{clip}(1.0 - \Delta h_{50\text{m}} / 150.0\text{ m}, 0.0, 1.0)$ over $5 \times 5$ ($50\text{ m} \times 50\text{ m}$) DEM relief.
4. **Intertidal Ambiguity Attenuation ($W_{\text{water}}$):** $W_{\text{water}} = 0.35$ if $(h \le 2.5\text{ m} \land 0.10 \le f_{\text{perm}} < 0.70)$, else $1.0$.
5. **Potential-Valley Corridor Inradius Proxy ($S_{\text{scale}}$):** Rather than measuring hydraulic channel cross-sections directly, we define a binary potential-valley mask $V = (\theta \le 5.0^\circ) \lor (f_{\text{perm}} > 0)$ and compute the exact 2D Euclidean distance transform $d_{\text{valley}}$ from each pixel inside $V$ to the nearest non-valley boundary ($\neg V$), yielding $S_{\text{scale}} = \text{clip}(d_{\text{valley}} / 20.0\text{ m}, 0.50, 1.00)$ inside $V$ (and $1.0$ outside $V$). Physically, $d_{\text{valley}}$ acts as a conservative potential-valley half-width (inradius) proxy identifying narrow corridor strips within $20\text{ m}$ ($2$ pixels at $10\text{ m}$ spacing) of valley walls or upland margins where mixed-pixel radar attenuation is more likely.

#### Development Calibration Sweep ($T_{\text{det}} = 0.20, O \ge 0.50$)
Executed strictly across the CEMS-validated pixels ($M_{\text{ref-valid}}$) of the three development events (`EMSR439` `102,236` px, `EMSR629` `2,348,575` px, `EMSR548` `2,289,086` px; `4,739,897` total valid px) via `scripts/calibrate_development_thresholds.py` (`results/flood_v1.0/development_calibration_sweep.json`), the pre-frozen operating point $(T_{\text{det}} = 0.20, O \ge 0.50)$ yielded development macro $F_1 = 0.2722$ and pooled $F_1 = 0.7491$ (`EMSR439`: $F_1 = 0.0000$, `60` FP; `EMSR629`: Prec $69.77\%$, Rec $84.07\%$, $F_1 = 0.7626$, `380,672` FP; `EMSR548`: Prec $3.08\%$, Rec $22.28\%$, $F_1 = 0.0541$, `35,516` FP), reducing development false positives by $4.3\%$ (`434,843 -> 416,248` px) and separating raw ranking Brier Skill Score from $+0.12$ ($O < 0.50$) to $+0.43$ ($O \ge 0.50$). Although the empirical development discrete maximum lay at $(0.25, 0.70)$ (macro $F_1 = 0.2812$, pooled $F_1 = 0.7653$), $(0.20, 0.50)$ was retained zero-shot prior to held-out evaluation.

| $(T_{\text{det}}, O_{\text{thresh}})$ | Dev Macro $F_1$ | Dev Pooled $F_1$ | Dev FP Pixels | Raw FP Suppression vs. $O \ge 0$ |
| :--- | :--- | :--- | :--- | :--- |
| `(0.18, 0.50)` | $0.2693$ | $0.7423$ | $471,402$ | $-8.41\%$ (more FPs) |
| **`(0.20, 0.50)` Frozen** | **`0.2722`** | **`0.7491`** | **`416,248`** | **`+4.28%`** (`434,843 -> 416,248`) |
| `(0.22, 0.50)` | $0.2741$ | $0.7538$ | $366,374$ | $+15.75\%$ |
| `(0.25, 0.70)` Empirical Max | $0.2812$ | $0.7653$ | $274,852$ | $+36.79\%$ |

#### Physical Variable Sharing
As verified via controlled matched-coverage ablation (`Tables 4B–4C`), $M_{\text{terrain}}$ and $M_{\text{novelty}}$ inside $S_{\text{candidate}}$ model gravitational fluid pooling and historical water anomaly, whereas $T_{\text{terrain}}$, $G_{\text{geom}}$, $W_{\text{water}}$, and $S_{\text{scale}}$ inside $O$ model side-looking radar distortion, tidal mudflat ambiguity, and corridor-inradius edge mixing. The tri-state partition ($F \cup N \cup U = \Omega$) guarantees zero affirmative false positives inside $O < 0.50$, and in operational discrete classification (`tri_state == 1`) applies a deterministic $2 \times 2$ binary morphological opening (`src/earth_one/flood_tristate.py`) to suppress single-pixel radar speckles; Section 3.1 reconciles both pre-morphology (`S >= 0.20`) and post-morphology (`tri_state == 1`) outputs explicitly.

---

### 2.6 Unified PR-AUC Estimator, Dual Skill Ratios, and Spatial vs. Cross-Event Uncertainty
1. **Single Authoritative PR-AUC Estimator:** Both point metrics (Tables 2a, 3, 4A–C, 5) and every block-bootstrap sample use exact stepwise Average Precision (`sklearn.metrics.average_precision_score` / matched cumulative block-histogram solver verified to $1.11 \times 10^{-16}$ machine epsilon via `compute_exact_average_precision()`).
2. **Explicit Separation of Pooled Skill Ratio vs. Mean Event-Level Skill Ratio:**
   $$\text{Pooled Skill Ratio } (SR_{\text{pool}}) = \frac{\text{AP}_{\text{pool}}}{\pi_{\text{pool}}}, \qquad \text{Mean Event-Level Skill Ratio } (\overline{SR}_{\text{event}}) = \frac{1}{N}\sum_{i=1}^N \frac{\text{AP}_i}{\pi_i}$$
   alongside direct $\text{AP}_{\text{macro}} / \bar{\pi}$ (`3.92x` full, `3.24x` resolvable).
3. **Spatial Block-Bootstrap Design ($640\text{ m}$ Primary & $640\text{–}2,560\text{ m}$ Multi-Scale Sensitivity) vs. Cross-Event Uncertainty:** Empirical Matheron semivariograms computed on the exact $10.0\text{ m}$ local UTM Sentinel-1 $\Delta\sigma^0_{\text{VV}}$ fields across the eight held-out tiles (`results/flood_v1.0/observability_calibration.json`) reach $88.42\%$ of sill variance at $480\text{ m}$ and cross the $90\%$ practical decorrelation threshold at **$640\text{ m}$ ($90.29\%$ of sill)**, whereas $O$ reaches $54.26\%$ of sill at $640\text{ m}$ and exceeds $> 2,560\text{ m}$ due to kilometer-scale valley topology. To match inferential targets without distorting partial-AOI tiles:
   - **Per-Event Spatial Confidence Intervals (Tables 2a–2b):** Paired bootstrap replicates resample non-overlapping **`64 x 64` blocks (`640 m`) intersecting each event's CEMS AOI** (`36` blocks in `EMSR286` to `576` blocks in `EMSR348`/`EMSR357`), evaluating identical block indices simultaneously on full and resolvable pixels for $\Delta\text{AP} = \text{AP}_{\text{res}} - \text{AP}_{\text{full}}$ ($B=2,000$).
   - **Pooled Eight-Event Spatial CIs & Block-Size Sensitivity ($640\text{ m}, 1,280\text{ m}, 2,560\text{ m}$):** Pooled reliability CIs resample jointly across **`2,515` AOI-intersecting `640 m` blocks** across all eight events, with executable sensitivity sweeps verified at **`1,280 m` (`662` AOI blocks)** and **`2,560 m` (`178` AOI blocks)** (`Section 3.2`).
   - **Distinction Between Spatial Uncertainty and Cross-Event Generalization:** Block-bootstrap CIs quantify **within-tile and pooled spatial sampling uncertainty** given this eight-disaster sample; they do **not** estimate **cross-event population variance across unseen future disasters ($N=8$)**, where cross-basin generalization limits remain governed by sample size (`N = 8`) and regime heterogeneity (`Section 4.1`).

---

## 3. Results

### 3.1 Multi-Regime Held-Out Evaluation and Temporal-Matching Sensitivity
Across all **eight held-out unseen validation events (`9,727,871` CEMS-validated pixels inside $M_{\text{AOI}} \cap M_{\text{ImageFootprint}} \cap \neg M_{\text{NotAnalysed}}$ out of `18,874,368` tile pixels; `9,146,497` unanalyzed outside-AOI or `Not Analysed` pixels excluded as `NoData`)**, unconstrained multi-modal fusion (`Mode B`) achieved a macro PR-AUC of **$0.20298$** ($\overline{SR}_{\text{event}} = 27.04\times$; direct $\text{AP}_{\text{macro}}/\bar{\pi} = 3.92\times$) and a concatenated pixel-pooled PR-AUC of **$0.10999$** ($SR_{\text{pool}} = 2.83\times$ against $\pi_{\text{pool}} = 3.89\%$). Restricting evaluation to the physically resolvable domain ($O \ge 0.50$, $48.69\%$ coverage, `4,736,281` pixels) increased **macro PR-AUC by $+27.7\%$ to $0.25929$** ($\overline{SR}_{\text{event}} = 13.07\times$; direct $\text{AP}_{\text{macro}}/\bar{\pi} = 3.24\times$, with **all $8$ of $8$ held-out events exceeding random chance**, range $1.79\times\text{--}75.26\times$) and increased **concatenated pixel-pooled PR-AUC by $+12.1\%$ to $0.12326$** ($SR_{\text{pool}} = 2.17\times$ against $\pi_{\text{pool, res}} = 5.67\%$) (**Table 2a**, Figure 3, Supplementary Figures S2–S3):
- In **Ukraine Prut (`EMSR445`, $\Delta t = -4.16\text{ h}$)**, excluding outside-AOI hillsides left `858,795` valid pixels where AP reached $0.54279$ full ($20.44\times$ chance) and $0.56233$ resolvable ($14.22\times$; $\Delta\text{AP} = +0.01954\;[+0.0121, +0.0296]$; pre-morphology precision $36.36\%$, recall $96.84\%$, $F_1 = 0.5287$; post-$2 \times 2$-opening precision $42.29\%$, $F_1 = 0.5859$).
- In **Italy Tanaro (`EMSR468`, $\Delta t = -17.11\text{ h}$)**, abstaining on $96.55\%$ steep alpine terrain (`1,776,411 / 1,839,857` valid px) lifted AP from $0.15435$ to $0.20273$ ($\Delta\text{AP} = +0.04838\;[+0.0244, +0.0797]$; pre-morph precision $28.37\%$; post-morph precision $49.14\%$).
- In **India Mahanadi (`EMSR357`, $\Delta t = +54.34\text{ h}$, orb 85 ascending)**, excluding coastal mudflats and the missing Western S1 swath edge (`valid_sar = 0.4823`) lifted AP from $0.12134$ to $0.18508$ ($\Delta\text{AP} = +0.06374\;[+0.0506, +0.0791]$; precision $18.85\%$, post-morph $21.51\%$).
- In **Colombia Cauca (`EMSR286`, $\Delta t = +67.33\text{ h}$, `'5-Flood'` only)**, evaluating strictly within its `96,850`-px analyzed canyon footprint (`areaOfInterestA` minus `-10,581` `Not Analysed - No data` pixels) lifted AP from $0.15208$ to $0.40700$ ($\Delta\text{AP} = +0.25492\;[+0.0971, +0.4655]$; post-morph precision $28.74\%$, recall $87.57\%$).

**Table 2a.** Event Ranking Performance (Unified `average_precision_score`), Combined CEMS-Validated Prevalence, and Dual Skill Ratios across Held-Out Events ($N = 8$, AOI-intersecting $64 \times 64$ blocks, $B=2,000$) and Development Cohort ($N = 3$).
| Activation & Country | $\Delta t$ (h) & Tier | Valid Pixels ($N_{\text{valid}}$) | Full Prev. ($\pi_{\text{full}}$) | AP (Full) | Event Skill ($SR_i$) | Res. Pixels ($N_{\text{res}}$) | Res. Prev. ($\pi_{\text{res}}$) | AP (Res.) | $\Delta\text{AP}$ [$95\%\text{ CI}$] | Res. Event Skill ($SR_i$) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Held-Out Validation Pool (N = 8):** | | | | | | | | | | |
| **EMSR348** (Mozambique) | $-5.62$ ($\le 24\text{h}$) | $2,342,979$ | $5.28\%$ | $0.15990$ | $3.03\times$ | $1,943,888$ | $5.18\%$ | $0.16086$ | $+0.00097$ [$-0.0056, +0.0058$] | $3.10\times$ |
| **EMSR468** (Italy Tanaro) | $-17.11$ ($\le 24\text{h}$) | $1,839,857$ | $0.49\%$ | $0.15435$ | $31.65\times$ | $63,446$ | $6.64\%$ | $0.20273$ | $+0.04838$ [$+0.0244, +0.0797$] | $3.05\times$ |
| **EMSR517** (Germany Moselle) | $-5.40$ ($\le 24\text{h}$) | $837,973$ | $0.07\%$ | $0.11169$ | $152.43\times$ | $306,321$ | $0.19\%$ | $0.14028$ | $+0.02860$ [$+0.0000, +0.0519$] | $75.26\times$ |
| **EMSR464** (Vietnam) | $-40.24$ ($\le 48\text{h}$) | $595,702$ | $1.69\%$ | $0.03256$ | $1.93\times$ | $549,911$ | $1.70\%$ | $0.03287$ | $+0.00030$ [$-0.0002, +0.0010$] | $1.94\times$ |
| **EMSR357** (India Mahanadi) | $+54.34$ ($\le 72\text{h}$) | $2,359,296$ | $3.85\%$ | $0.12134$ | $3.15\times$ | $892,262$ | $6.17\%$ | $0.18508$ | $+0.06374$ [$+0.0506, +0.0791$] | $3.00\times$ |
| **EMSR445** (Ukraine Prut) | $-4.16$ ($\le 24\text{h}$) | $858,795$ | $2.66\%$ | $0.54279$ | $20.44\times$ | $539,658$ | $3.95\%$ | $0.56233$ | $+0.01954$ [$+0.0121, +0.0296$] | $14.22\times$ |
| **EMSR567** (Australia Mary)* | $-109.96$ ($> 72\text{h}^*$) | $796,419$ | $13.56\%$ | $0.34912$ | $2.57\times$ | $438,283$ | $17.52\%$ | $0.38316$ | $+0.03404$ [$+0.0210, +0.0459$] | $2.19\times$ |
| **EMSR286** (Colombia Cauca) | $+67.33$ ($\le 72\text{h}$) | $96,850$ | $13.82\%$ | $0.15208$ | $1.10\times$ | $2,512$ | $22.73\%$ | $0.40700$ | $+0.25492$ [$+0.0971, +0.4655$] | $1.79\times$ |
| **Validation Macro (Mean Valid Px/Ev)** | — | **`1,215,984`** | **$\bar{\pi}=5.18\%$** | **$0.20298$** | **$\overline{SR}_{\text{event}}=27.04\times$** | **`592,035`** | **$\bar{\pi}=8.01\%$** | **$0.25929$** | **$+0.05631$ ($+27.7\%$)** | **$\overline{SR}_{\text{event}}=13.07\times$** |
| **Validation Concatenated Pool (Total Px)** | — | **`9,727,871`** | **$\pi_{\text{pool}}=3.89\%$** | **$0.10999$** | **$SR_{\text{pool}}=2.83\times$** | **`4,736,281`** | **$\pi_{\text{pool}}=5.67\%$** | **$0.12326$** | **$+0.01327$ ($+12.1\%$)** | **$SR_{\text{pool}}=2.17\times$** |
| *Development Cohort (N = 3; Ref.):* | | | | | | | | | | |
| **EMSR439** (Bangladesh)† | $-4.79$ ($\le 24\text{h}$) | $102,236$ | $2.65\%$ | $0.03797$ | $1.43\times$ | $92,548$ | $2.72\%$ | $0.04186$ | $+0.00389$ [$-0.0028, +0.0108$] | $1.54\times$ |
| **EMSR629** (Pakistan)† | $-6.32$ ($\le 24\text{h}$) | $2,348,575$ | $44.85\%$ | $0.85381$ | $1.90\times$ | $2,294,246$ | $45.56\%$ | $0.85751$ | $+0.00370$ [$+0.0032, +0.0043$] | $1.88\times$ |
| **EMSR548** (Italy Catania)† | $-17.30$ ($\le 24\text{h}$) | $2,289,086$ | $0.25\%$ | $0.01901$ | $7.65\times$ | $1,520,656$ | $0.33\%$ | $0.02090$ | $+0.00188$ [$-0.0009, +0.0053$] | $6.28\times$ |
| *Development Macro (Mean Px/Ev)* | — | *$1,579,966$* | *$15.92\%$* | *$0.30360$* | *$\overline{SR}_{\text{event}}=3.66\times$* | *$1,302,483$* | *$16.20\%$* | *$0.30676$* | *$+0.00316$* | *$\overline{SR}_{\text{event}}=3.23\times$* |

† Development activation; * `EMSR567` exceeds the $72\text{ h}$ window ($\Delta t = -109.96\text{ h}$) and is excluded from the $\le 72\text{ h}$ subset in Section 3.1b. In `Validation Macro` and `Development Macro`, pixel columns list mean validated/resolvable pixels per event (`1,215,984` and `592,035` held-out; `9,727,871 / 8 = 1,215,983.88`), whereas `Validation Concatenated Pool` lists total pooled pixels (`9,727,871` and `4,736,281`). Confidence intervals resample AOI-intersecting $64 \times 64$ blocks ($640\text{ m}$, $B=2,000$, `seed=42`; `36` blocks in `EMSR286` to `576` blocks in `EMSR348`/`EMSR357`); direct $\text{AP}_{\text{macro}} / \bar{\pi}$ is $3.92\times$ (full) and $3.24\times$ (resolvable).

#### 3.1b Temporal-Matching Sensitivity Analysis ($\le 24\text{ h}, \le 48\text{ h}, \le 72\text{ h}$, vs. All 8 Events)
Stratifying the CEMS-validated held-out pool strictly by S1-to-reference temporal separation (`held_out_evaluation_summary.json`, `panel_a_baselines.json`) confirms observability-gated Macro and Pooled AP improvements across every tier:
- **Primary $\le 24\text{ h}$ Cohort ($N=4$: `EMSR348`, `EMSR468`, `EMSR517`, `EMSR445`; `5,879,604` valid px, `48.53%` coverage):** `Mode B` Macro AP climbs from $0.24218 \rightarrow \mathbf{0.26655}$ ($+10.1\%$) and Pooled AP climbs from $0.18963 \rightarrow \mathbf{0.20474}$ (pre-morph precision $21.10\%$, recall $57.50\%$, `272,784` FP; post-$2 \times 2$-opening precision $26.83\%$, `187,133` FP). On this strict $\le 24\text{ h}$ subset, `Mode B + O >= 0.50` leads every tested baseline on **both** Macro and Pooled AP: unconstrained S1 Otsu (`0.13683` macro / `0.15433` pooled, `1,855,199` FP), SAR Change (`0.19684` / `0.18938`, `857,169` FP), and Additive Mode A (`0.25139` / `0.18393`, `5,538,015` FP).
- **Sensitivity $\le 48\text{ h}$ ($N=5$, adding `EMSR464` at $-40.24\text{ h}$; `52.56%` coverage):** Macro AP climbs $0.20026 \rightarrow 0.21981$ ($+9.8\%$) and Pooled AP climbs $0.10886 \rightarrow 0.11036$ (pre-morph precision $13.76\%$, `503,443` FP; post-morph $15.82\%$, `403,149` FP).
- **Sensitivity $\le 72\text{ h}$ ($N=7$, excluding $>72\text{ h}$ `EMSR567`; `48.12%` coverage):** Macro AP climbs $0.18210 \rightarrow 0.24159$ ($+32.7\%$) and Pooled AP climbs $0.10024 \rightarrow 0.11839$ (pre-morph precision $14.74\%$, `613,548` FP; post-morph $16.91\%$, `489,324` FP).
- **Complete 8-Event Master Cohort (incl. `EMSR567`):** Macro AP $+27.7\%$ ($0.20298 \rightarrow 0.25929$), Pooled AP $+12.1\%$ ($0.10999 \rightarrow 0.12326$).

#### Tri-State Operational Confusion Matrix: Pre- vs. Post-Morphology Reconciliation (Table 2b)
To ensure full transparency between continuous-score thresholding and discrete raster delivery, **Table 2b** reports both the raw pre-morphology resolvable classifier (**Panel A:** $S_{\text{candidate}} \ge 0.20 \land O \ge 0.50$, yielding `121,057` $TP$, `618,138` $FP$, `16.38%` precision, `45.08%` recall, $F_1 = 0.2403$) and the deterministic post-$2 \times 2$-opening `tri_state == 1` operational raster output (**Panel B:** `111,075` $TP$, `490,399` $FP$, `18.47%` precision, `41.36%` recall, $F_1 = 0.2553$, pruning `127,739` (`20.7%`) isolated speckle false alarms while trading `9,982` (`8.2%`) true positive pixels), alongside unresolved abstention (**Panel C**).

**Table 2b.** Tri-State Operational Decomposition inside CEMS Validated Footprint $M_{\text{AOI}} \cap M_{\text{ImageFootprint}} \cap \neg M_{\text{NotAnalysed}}$ (`9,727,871` Validated Pixels; excluding `9,146,497` unanalyzed pixels).

**Panel A: Pre-Morphology Classifier within the Resolvable Domain ($S_{\text{candidate}} \ge 0.20 \land O \ge 0.50$, `4,736,281` Pixels)**
| Activation & Country | Res. Pixels ($N_{\text{res}}$) | $TP$ | $FP$ | $FN_{\text{res}}$ | $TN_{\text{res}}$ | Precision [$95\%\text{ CI}$] | Recall [$95\%\text{ CI}$] | $F_1$ | IoU | Area Bias |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **EMSR348** (Mozambique) | $1,943,888$ | $51,089$ | $217,216$ | $49,632$ | $1,625,951$ | $19.04\%$ [$14.71, 23.66$] | $50.72\%$ [$45.23, 55.86$] | $0.2769$ | $0.1607$ | $2.66\times$ |
| **EMSR468** (Italy Tanaro) | $63,446$ | $756$ | $1,909$ | $3,459$ | $57,322$ | $28.37\%$ [$14.78, 42.25$] | $17.94\%$ [$10.88, 24.61$] | $0.2198$ | $0.1234$ | $0.63\times$ |
| **EMSR517** (Germany Moselle) | $306,321$ | $424$ | $17,480$ | $147$ | $288,270$ | $2.37\%$ [$0.00, 5.91$] | $74.26\%$ [$0.00, 85.53$] | $0.0459$ | $0.0235$ | $31.36\times$ |
| **EMSR464** (Vietnam) | $549,911$ | $7,374$ | $230,659$ | $1,952$ | $309,926$ | $3.10\%$ [$2.07, 4.22$] | $79.07\%$ [$72.12, 85.04$] | $0.0596$ | $0.0307$ | $25.52\times$ |
| **EMSR357** (India Mahanadi) | $892,262$ | $25,251$ | $108,724$ | $29,769$ | $728,518$ | $18.85\%$ [$14.94, 22.42$] | $45.89\%$ [$40.12, 51.83$] | $0.2672$ | $0.1542$ | $2.44\times$ |
| **EMSR445** (Ukraine Prut) | $539,658$ | $20,668$ | $36,179$ | $675$ | $482,136$ | $36.36\%$ [$26.05, 45.67$] | $96.84\%$ [$92.50, 98.79$] | $0.5287$ | $0.3593$ | $2.66\times$ |
| **EMSR567** (Australia Mary) | $438,283$ | $14,964$ | $4,590$ | $61,820$ | $356,909$ | $76.53\%$ [$68.44, 82.02$] | $19.49\%$ [$14.61, 24.49$] | $0.3107$ | $0.1839$ | $0.25\times$ |
| **EMSR286** (Colombia Cauca) | $2,512$ | $531$ | $1,381$ | $40$ | $560$ | $27.77\%$ [$9.11, 51.72$] | $92.99\%$ [$78.99, 100.00$] | $0.4277$ | $0.2720$ | $3.35\times$ |
| **Pre-Morphology Total** | **`4,736,281`** | **`121,057`** | **`618,138`** | **`147,494`** | **`3,849,592`** | **`16.38%`** | **`45.08%`** | **`0.2403`** | **`0.1365`** | **`2.75x`** |

**Panel B: Post-Morphology Operational Output (`tri_state == 1` after $2 \times 2$ Opening, `4,736,281` Pixels)**
| Activation & Country | $TP_{\text{post}}$ | $FP_{\text{post}}$ | $FN_{\text{post}}$ | $TN_{\text{post}}$ | Precision | Recall | $F_1$ | IoU | Area Bias | FP Removed vs. Panel A |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **EMSR348** (Mozambique) | $47,528$ | $150,466$ | $53,193$ | $1,692,701$ | $24.00\%$ | $47.19\%$ | $0.3182$ | $0.1892$ | $1.97\times$ | $-66,750$ ($-30.7\%$) |
| **EMSR468** (Italy Tanaro) | $342$ | $354$ | $3,873$ | $58,877$ | $49.14\%$ | $8.11\%$ | $0.1393$ | $0.0749$ | $0.17\times$ | $-1,555$ ($-81.5\%$) |
| **EMSR517** (Germany Moselle) | $402$ | $8,555$ | $169$ | $297,195$ | $4.49\%$ | $70.40\%$ | $0.0844$ | $0.0440$ | $15.69\times$ | $-8,925$ ($-51.1\%$) |
| **EMSR464** (Vietnam) | $7,156$ | $216,016$ | $2,170$ | $324,569$ | $3.21\%$ | $76.73\%$ | $0.0616$ | $0.0318$ | $23.93\times$ | $-14,643$ ($-6.3\%$) |
| **EMSR357** (India Mahanadi) | $23,282$ | $84,935$ | $31,738$ | $752,307$ | $21.51\%$ | $42.32\%$ | $0.2853$ | $0.1664$ | $1.97\times$ | $-23,789$ ($-21.9\%$) |
| **EMSR445** (Ukraine Prut) | $20,342$ | $27,758$ | $1,001$ | $490,557$ | $42.29\%$ | $95.31\%$ | $0.5859$ | $0.4143$ | $2.25\times$ | $-8,421$ ($-23.3\%$) |
| **EMSR567** (Australia Mary) | $11,523$ | $1,075$ | $65,261$ | $360,424$ | $91.47\%$ | $15.01\%$ | $0.2578$ | $0.1480$ | $0.16\times$ | $-3,515$ ($-76.6\%$) |
| **EMSR286** (Colombia Cauca) | $500$ | $1,240$ | $71$ | $701$ | $28.74\%$ | $87.57\%$ | $0.4327$ | $0.2761$ | $3.05\times$ | $-141$ ($-10.2\%$) |
| **Post-Morphology Total** | **`111,075`** | **`490,399`** | **`157,476`** | **`3,977,331`** | **`18.47%`** | **`41.36%`** | **`0.2553`** | **`0.1464`** | **`2.24x`** | **`-127,739` (`-20.7%`)** |

**Panel C: Unresolved-Domain Abstention Accounting ($O < 0.50$, `4,991,590` Validated Pixels)**
| Activation & Country | Unres. Valid Pixels | Unres. Valid (%) | Withheld Ref. Flood ($FN_{\text{unres}}$) | Withheld Non-Flood ($TN_{\text{unres}}$) | Withheld Flood (%) | Primary Physical Reason for Abstention |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **EMSR348** (Mozambique) | $399,091$ | $17.03\%$ | $22,921$ | $376,170$ | $18.54\%$ | Intertidal mudflats & partial S1 swath edge (`valid_sar=0.9212`) |
| **EMSR468** (Italy Tanaro) | $1,776,411$ | $96.55\%$ | $4,758$ | $1,771,653$ | $53.03\%$ | Severe alpine radar shadow & steep relief ($\theta > 15^\circ$) |
| **EMSR517** (Germany Moselle) | $531,652$ | $63.45\%$ | $43$ | $531,609$ | $7.00\%$ | Dissected Moselle gorge slopes & narrow valley corridors |
| **EMSR464** (Vietnam) | $45,791$ | $7.69\%$ | $741$ | $45,050$ | $7.36\%$ | Upland hillslopes along western AOI boundary |
| **EMSR357** (India Mahanadi) | $1,467,034$ | $62.18\%$ | $35,784$ | $1,431,250$ | $39.41\%$ | Western S1 swath edge (`valid_sar=0.4823`) & coastal tidal flats |
| **EMSR445** (Ukraine Prut) | $319,137$ | $37.16\%$ | $1,462$ | $317,675$ | $6.41\%$ | Valley hillslopes & dissected foothill relief |
| **EMSR567** (Australia Mary) | $358,136$ | $44.97\%$ | $31,217$ | $326,919$ | $28.90\%$ | Dissected ridges & narrow creek corridors inside buffered AOI |
| **EMSR286** (Colombia Cauca) | $94,338$ | $97.41\%$ | $12,818$ | $81,520$ | $95.74\%$ | Extreme canyon slopes ($\theta > 25^\circ$), layover & shadow |
| **Validation Total / Pooled** | **`4,991,590`** | **`51.31%`** | **`109,744`** | **`4,881,846`** | **`29.01%`** | **Physical swath limits, steep terrain shadow, & tidal ambiguity** |

*Notes:* Full-validated reconciled totals equal `9,727,871` pixels (pre-morphology $TP = 121,057$, $FP = 618,138$, $FN = 257,238$, $TN = 8,731,438$; post-morphology $TP = 111,075$, $FP = 490,399$, $FN = 267,220$, $TN = 8,859,177$; plus `9,146,497` excluded outside-AOI / `Not Analysed` pixels $= 18,874,368$ tile sum), verified pixel-for-pixel by `scripts/evaluate_raster_masks.py`. Vietnam `EMSR464` drops from `987,985` to **`230,659`** pre-morph (`216,016` post-morph) false positives once unanalyzed outside-AOI slopes are masked cleanly—yet still accounts for `37.3%` of pre-morph (`44.0%` of post-morph) held-out FPs.

![Figure 3. Actual Georeferenced CEMS Vector Reference and Model Comparison](../figures/figure_3_spatial_prediction_vs_reference.png)
**Figure 3.** Georeferenced five-channel real Earth observation spatial comparisons on label-blind $10.0\text{ m}$ local UTM grids ($15.36\text{ km} \times 15.36\text{ km}$): (Row 1) `EMSR629` Pakistan Indus alluvial mega-flood (`EPSG:32642`); (Row 2) `EMSR468` Italy Tanaro alpine gorge (`EPSG:32632`); (Row 3) `EMSR567` Australia Mary River basin (`EPSG:32756`). Columns: (a) real Sentinel-1 $\Delta\sigma^0_{\text{VV}}$ (dB); (b) Continuous Observability Index $O$; (c) Tri-state output (`FLOOD` cyan, `NO_FLOOD` slate gray, `UNRESOLVED` orange); (d) CEMS Rapid Mapping vector flood boundaries (red) within the analyzed `areaOfInterestA` footprint (teal dashed boundary; non-analyzed outside areas shaded light gray).

---

### 3.2 Observability-Bin Reliability Audit and Spatial Block-Size Sensitivity (`9,727,871` Valid Pixels)
Pooling all `9,727,871` CEMS-validated pixels across the eight held-out tiles into five observability tiers and resampling across all **`2,515` AOI-intersecting $64 \times 64$ blocks ($640\text{ m} \times 640\text{ m}$, $B = 2,000$)** quantifies bin-level precision, PR-AUC, and calibration (**Table 3**, **Figure 4**):

**Table 3.** Complete Eight-Event CEMS-Validated Observability-Bin Reliability Audit (`9,727,871` Pixels across `2,515` Pooled `640 m` AOI Blocks; $B = 2,000$).
| Observability Bin ($O$) | Valid Pixels | Frac. | Ref. Pos. ($\pi_i$) | $TP$ | $FP$ | Precision [$95\%\text{ CI}$] | Recall | PR-AUC [$95\%\text{ CI}$] | Norm. Skill | $BS_{\text{raw}}$ | $BS_{\text{cal}}$ | $BSS_{\text{cal}}$ |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Bin 1: $[0.00, 0.20)$** | $3,603,239$ | $37.0\%$ | $53,059$ ($1.47\%$) | $11$ | $271$ | $3.90\%$ [$1.25, 7.39$] | $0.02\%$ | $0.0171$ [$0.014, 0.021$] | $1.16\times$ | $0.0147$ | $0.0145$ | $-0.0024$ |
| **Bin 2: $[0.20, 0.40)$** | $968,027$ | $10.0\%$ | $46,078$ ($4.76\%$) | $6,417$ | $33,001$ | $16.28\%$ [$12.89, 19.77$] | $13.93\%$ | $0.1420$ [$0.109, 0.178$] | $2.98\times$ | $0.0439$ | $0.0434$ | $+0.0427$ |
| **Bin 3: $[0.40, 0.60)$** | $968,086$ | $10.0\%$ | $25,091$ ($2.59\%$) | $6,319$ | $28,409$ | $18.20\%$ [$13.81, 22.33$] | $25.18\%$ | $0.1066$ [$0.078, 0.134$] | $4.11\times$ | $0.0259$ | $0.0254$ | $-0.0069$ |
| **Bin 4: $[0.60, 0.80)$** | $728,646$ | $7.5\%$ | $24,477$ ($3.36\%$) | $4,923$ | $36,320$ | $11.94\%$ [$8.76, 15.40$] | $20.11\%$ | $0.0750$ [$0.055, 0.098$] | $2.23\times$ | $0.0365$ | $0.0394$ | $-0.2144$ |
| **Bin 5: $[0.80, 1.00]$** | $3,459,873$ | $35.6\%$ | $229,590$ ($6.64\%$) | $112,633$ | $564,316$ | $16.64\%$ [$14.24, 19.39$] | $49.06\%$ | $0.1304$ [$0.111, 0.153$] | $1.96\times$ | $0.0873$ | $0.1225$ | $-0.9777$ |

![Figure 4. Observability-Bin Reliability Audit across All 9,727,871 CEMS-Validated Held-Out Pixels](../figures/figure_4_observability_calibration.png)
**Figure 4.** Complete observability-bin reliability audit across `9,727,871` CEMS-validated pixels (`2,515` pooled $64 \times 64$ blocks across all eight held-out events; $B = 2,000$). Precision rises from $3.90\%$ in Bin 1 (`282` raw detections total) to $11.94\%\text{–}18.20\%$ across Bins 2–5. PR-AUC rises from near-chance $0.0171$ ($1.16\times$) in severely obscured Bin 1 to a **non-monotonic range of $0.0750\text{–}0.1420$ across Bins 2–5** (`0.1420` in Bin 2, `0.1066` in Bin 3, `0.0750` in Bin 4, `0.1304` in Bin 5).

Key empirical takeaways from **Table 3** and `observability_calibration.json`:
1. **Bottom-Tier Blind-Spot Isolation:** In Bin 1 ($O < 0.20$, `37.0%` of valid pixels), only `282` raw detections occur across `3.60M` pixels (`11` $TP$, precision `3.90%`, AP `0.0171`, $1.16\times$ chance—near random noise). Moving into $O \ge 0.20$ restores signal separation ($11.94\%\text{–}18.20\%$ precision, AP $0.0750\text{–}0.1420$).
2. **Non-Monotonicity and Absence of Linear Cross-Event Trend:** Across Bins 1–5 ($df = 3$), precision yields Pearson $r = 0.5770$ ($p = 0.3084$) and Spearman $\rho = 0.5000$ ($p = 0.3910$); AP yields $r = 0.5031$ ($p = 0.3875$) and $\rho = 0.3000$ ($p = 0.6238$). At event scale ($N = 8$, **Supplementary Table S4**), mean event observability $\bar{O}$ does **not** correlate significantly with Full PR-AUC ($r = +0.092, p = 0.829$; $\rho = +0.071, p = 0.867$), Resolvable PR-AUC ($r = -0.255, p = 0.542$; $\rho = -0.381, p = 0.352$), or Skill Ratios ($\rho = -0.190$ to $+0.095, p \ge 0.651$). Within-tile $640\text{ m}$ block correlation yields median $r = +0.189$ ($95\%$ CI $[-0.331, +0.713]$, $1,779/2,000$ valid draws), spanning zero. Re-binning into tertiles (`1.72x, 3.25x, 2.01x`), quartiles (`1.19x, 3.17x, 3.11x, 1.99x`), or deciles (`1.06x–4.50x`, $\rho = -0.195, p = 0.590$) confirms non-monotonic normalized skill peaking in moderate-observability transitional plains rather than rising monotonically through Bin 5.
3. **Raw vs. Isotonic Probability Calibration:** Across all `9,727,871` CEMS-validated held-out pixels, zero-shot raw candidate Brier score was $BS_{\text{raw}} = 0.0462$ ($BSS_{\text{raw}} = -0.2362$) and development-fitted isotonic calibration (`seed=42`) yielded $BS_{\text{cal}} = 0.0588$ ($BSS_{\text{cal}} = -0.5724$), degrading in Bin 5 ($BSS_{\text{cal}} = -0.9777$) due to prevalence shift from Pakistan development ($44.85\%$) to held-out basins ($3.89\%$). Thus, scores act strictly as ordinal evidence.
4. **Spatial Block-Size Sensitivity ($640\text{ m} \rightarrow 1,280\text{ m} \rightarrow 2,560\text{ m}$, Table 3b):** Because empirical semivariograms of $O$ exceed $2,560\text{ m}$ practical range, we re-executed all pooled spatial block-bootstrap intervals at $1,280\text{ m}$ ($128 \times 128$ px, `662` AOI blocks) and $2,560\text{ m}$ ($256 \times 256$ px, `178` AOI blocks). As block size quadruples in side length, pooled PR-AUC CIs widen smoothly by $\sim 2.4\times$, yet the **paired pooled observability gain $\Delta\text{AP}_{\text{pool}} = +0.01327$ remains strictly positive at all three scales** (`[+0.00874, +0.01808]` at `640 m`; `[+0.00680, +0.02088]` at `1,280 m`; `[+0.00349, +0.02544]` at `2,560 m`), confirming that within-sample spatial ranking lift is not an artifact of $640\text{ m}$ block sizing—while cross-event disaster generalization ($N=8$) remains distinct from within-scene spatial uncertainty.

**Table 3b.** Executable Spatial Block-Size Sensitivity ($640\text{ m}$, $1,280\text{ m}$, $2,560\text{ m}$; $B = 2,000$ paired resamples).
| Block Scale | AOI Blocks | Pooled Full AP [$95\%$ CI] | Pooled Res. AP [$95\%$ CI] | Pooled $\Delta\text{AP}$ [$95\%$ CI] | Bin 5 PR-AUC [$95\%$ CI] | Bin 5 Prec. [$95\%$ CI] | Within-Tile $r$ [$95\%$ CI] |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`640 m` ($64 \times 64$)** | `2,515` | [$0.09378, 0.12649$] | [$0.10520, 0.14219$] | **[+$0.00874$, +$0.01808$]** | [$0.1114, 0.1531$] | [$14.24\%, 19.39\%$] | $+0.189$ [$-0.331, +0.713$] |
| **`1,280 m` ($128 \times 128$)** | `662` | [$0.08529, 0.13980$] | [$0.09626, 0.15696$] | **[+$0.00680$, +$0.02088$]** | [$0.0990, 0.1642$] | [$12.67\%, 20.74\%$] | $+0.171$ [$-0.511, +0.747$] |
| **`2,560 m` ($256 \times 256$)** | `178` | [$0.07435, 0.15677$] | [$0.08441, 0.17532$] | **[+$0.00349$, +$0.02544$]** | [$0.0880, 0.1824$] | [$11.21\%, 22.87\%$] | $+0.267$ [$-0.571, +0.881$] |

---

### 3.3 Unified Baselines, Fair Matched-Coverage Otsu Controls, and LOCO Ablation
Evaluated identically with unified `average_precision_score` strictly inside the `9,727,871` CEMS-validated held-out pixels (**Tables 4A–4C**, **Figures 5–6**):

**Table 4A.** Complete Five-Channel Real-EO Baselines (`9,727,871` CEMS-Validated Held-Out Pixels; Unified Exact `average_precision_score`).
| Baseline / Configuration | Coverage | Prev. ($\pi_{\text{pool}}$) | Macro PR-AUC | Pooled PR-AUC | Pooled Skill ($SR_{\text{pool}}$) | Mean Event Skill ($\overline{SR}_{\text{event}}$) | False Positive Pixels | Area Bias | Physical Behavior |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Single-Channel SAR Otsu (S1)** | $100.0\%$ | $3.89\%$ | $0.17921$ | $0.14109$ | $3.63\times$ | $4.39\times$ | $2,803,199$ | $8.13\times$ | Highest FP burden (`8.13x` bias), weak macro ranking (`8.80%` prec., `71.50%` rec.) |
| **SAR Amplitude Change ($\Delta\sigma^0$)** | $100.0\%$ | $3.89\%$ | $0.23521$ | $0.14891$ | $3.83\times$ | $17.88\times$ | $1,325,936$ | $4.02\times$ | Dual-pol change reduces Otsu clutter (`12.89%` prec., `51.87%` rec.) |
| **Additive Linear Blend (Mode A)** | $100.0\%$ | $3.89\%$ | $0.26453$ | $0.09697$ | $2.49\times$ | $27.56\times$ | $7,976,907$ | $21.99\times$ | Static terms flood uplands (`82.0%` domain FP, `4.13%` prec.) |
| **Unconstrained Mode B ($O \ge 0$)** | $100.0\%$ | $3.89\%$ | $0.20298$ | $0.10999$ | $2.83\times$ | $27.04\times$ | $662,317$ | $2.10\times$ | Multiplicative gating cuts FPs $-91.7\%$ vs. Mode A & $-76.4\%$ vs. Otsu |
| **Mode B + Observability ($O \ge 0.50$)** | **$48.69\%$** | **$5.67\%$** | **$0.25929$** | **$0.12326$** | $2.17\times$ | $13.07\times$ | **$618,138$** *(pre) / `490,399` (post)* | $2.75\times$ *(pre) / `2.24x` (post)* | **Top Macro AP gain ($+27.7\%$) & lowest FPs (`16.38%`/`18.47%` prec.)** |

**Table 4B.** Fair Matched-Coverage Single-Factor and Otsu Controls (`48.69%` Valid Coverage; `4,736,281` Retained Pixels).
| Control Method | Macro AP | Pooled AP | $SR_{\text{pool}}$ | $\overline{SR}_{\text{event}}$ | Precision | Recall | FP Pixels | Area Bias | Key Trade-off |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Candidate + Random Retention** | $0.20766$ | $0.10811$ | $2.32\times$ | $29.91\times$ | $14.74\%$ | $38.65\%$ | $493,884$ | $2.62\times$ | Unselective baseline (`0.20766` macro, `0.10811` pooled) |
| **Candidate + Geometric Relief ($G_{\text{geom}}$)** | $0.25757$ | $0.12782$ | $1.95\times$ | $10.87\times$ | $17.16\%$ | $38.68\%$ | $579,143$ | $2.25\times$ | Strong terrain-shadow ranking isolation |
| **Candidate + Slope Filter ($T_{\text{terrain}}$)** | $0.25821$ | $0.12736$ | $1.98\times$ | $11.06\times$ | $17.11\%$ | $38.92\%$ | $575,304$ | $2.27\times$ | Removes steep hillsides; preserves recall on flats |
| **Candidate + Water Mask ($W_{\text{water}}$)** | $0.20278$ | $0.10056$ | $2.25\times$ | $22.03\times$ | $14.43\%$ | $39.29\%$ | $493,729$ | $2.72\times$ | Excludes intertidal ambiguity zones while keeping ridges |
| **Candidate + Corridor Inradius ($S_{\text{scale}}$)** | $0.21658$ | $0.11216$ | $2.12\times$ | $22.97\times$ | $15.13\%$ | $35.86\%$ | $503,252$ | $2.37\times$ | Excludes narrow corridor margins |
| **Candidate + Validity Mask ($D_{\text{validity}}$)** | $0.20956$ | $0.11741$ | $2.91\times$ | $27.08\times$ | $16.44\%$ | $37.91\%$ | $662,317$ | $2.31\times$ | Drops blank swath edges without slope gating |
| **Candidate + Score Ranking** | $0.26824$ | $0.13034$ | $2.08\times$ | $11.21\times$ | $16.44\%$ | $43.86\%$ | $662,317$ | $2.67\times$ | Retains $100\%$ of FPs (`662,317` px, zero suppression) |
| **Otsu Score Top-$k$ Retention** | $0.21596$ | $0.16904$ | $2.69\times$ | $2.77\times$ | $11.45\%$ | $86.45\%$ | $1,988,284$ | $7.55\times$ | High pooled AP & recall, **$3.22\times$ more FPs** |
| **Otsu + Observability Mask ($O \ge 0.50$)** | $0.18464$ | $0.17041$ | $3.01\times$ | $3.27\times$ | $12.60\%$ | $78.70\%$ | $1,466,639$ | $6.25\times$ | Weak Macro AP (`0.18464`), **$2.37\times$ more FPs** |
| **$O_{\text{full}}$ (Full Engine, $O \ge 0.50$)** | **$0.25929$** | **$0.12326$** | **$2.17\times$** | **$13.07\times$** | **$16.38\%$** | **$45.08\%$** | **$618,138$** | **$2.75\times$** | **Balanced selective gating & FP suppression (`+27.7%` Macro / `+12.1%` Pool)** |

**Table 4C.** Leave-One-Component-Out (LOCO) Dynamic Ablation at Matched $48.69\%$ Valid Coverage (`4,736,281` Pixels).
| LOCO Configuration | Retained Components | Macro AP | Pooled AP | $SR_{\text{pool}}$ | $\overline{SR}_{\text{event}}$ | FP Pixels | FP Change vs. Full |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **$O_{\text{full}}$ (Full Engine)** | $S \cdot W \cdot G \cdot T \cdot D \ge 0.50$ | **$0.25929$** | **$0.12326$** | $2.17\times$ | $13.07\times$ | **$618,138$** | Reference ($0.0\%$) |
| **$O_{\text{no-scale}}$** | $W \cdot G \cdot T \cdot D$ (drop inradius) | $0.25954$ | $0.12434$ | $2.15\times$ | $11.16\times$ | $623,497$ | $+0.9\%$ FP inflation |
| **$O_{\text{no-water}}$** | $S \cdot G \cdot T \cdot D$ (drop water) | $0.26011$ | $0.12791$ | $2.08\times$ | $13.00\times$ | $622,672$ | $+0.7\%$ FP inflation |
| **$O_{\text{no-geom}}$** | $S \cdot W \cdot T \cdot D$ (drop relief) | $0.25909$ | $0.12327$ | $2.18\times$ | $13.12\times$ | $618,063$ | $-0.0\%$ |
| **$O_{\text{no-slope}}$** | $S \cdot W \cdot G \cdot D$ (drop slope) | $0.25555$ | $0.12318$ | $2.18\times$ | $14.12\times$ | $613,874$ | $-0.7\%$ (`-0.00374` Macro AP drop) |
| **$O_{\text{no-validity}}$** | $S \cdot W \cdot G \cdot T$ (drop valid.) | $0.25731$ | $0.12047$ | $2.06\times$ | $12.99\times$ | $571,275$ | $-7.6\%$ (`-0.00198` Macro AP drop) |
| **$O_{\text{random}}$** | Uniform $48.69\%$ random retention | $0.20766$ | $0.10811$ | $2.32\times$ | $29.91\times$ | $493,884$ | Collapses $-0.05163$ Macro AP |

![Figure 5. Risk-Coverage Curves Reconciled with Held-Out Validation Pool](../figures/figure_5_risk_coverage_curves.png)
**Figure 5.** Risk-coverage curves across the CEMS-validated held-out pool (`9,727,871` pixels): (a) Macro PR-AUC and concatenated pixel-pooled PR-AUC vs. domain coverage fraction; (b) False positive area reduction (%) vs. coverage. The operating point (`O >= 0.50`, `48.69%` coverage) yields `0.25929` Macro AP (`+27.7%`), `0.12326` Pooled AP (`+12.1%`), and `6.7%` additional pre-morphology FP reduction (`662,317 -> 618,138` px; `490,399` px post-$2 \times 2$ opening) beyond unconstrained `Mode B`.

![Figure 6. Chronological Cross-Event Cohort Comparison and Matched-Coverage LOCO Component Ablation](../figures/figure_6_temporal_shift_and_ablation.png)
**Figure 6.** (a) Chronological cross-event cohort comparison (Table 5) across Modern (`2020–2022`, $N=5$) and Historical (`2018–2019`, $N=3$) campaigns; (b) Matched-coverage (`48.69%`) LOCO component ablation (Table 4C).

---

### 3.4 Chronological Cross-Event Cohort Comparison (2018–2022)
**Table 5.** Chronological Cross-Event Cohort Comparison (`9,727,871` CEMS-Validated Held-Out Pixels).
| Cohort & Activations | Events ($N$) | Full Pool Prev. | Full AP (Macro / Pool) | Full Skill ($\overline{SR}_{\text{event}}$ / $SR_{\text{pool}}$) | Res. Pool Prev. | Res. AP (Macro / Pool) | Res. Skill ($\overline{SR}_{\text{event}}$ / $SR_{\text{pool}}$) | Macro Gain |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Modern (2020–2022):** `445, 464, 468, 517, 567` | $5$ | $3.05\%$ | $0.23810$ / $0.08695$ | $41.80\times$ / $2.85\times$ | $5.91\%$ | $0.26427$ / $0.09231$ | $19.33\times$ / $1.56\times$ | $+11.0\%$ |
| **Historical (2018–2019):** `286, 348, 357` | $3$ | $4.75\%$ | $0.14444$ / $0.13774$ | $2.43\times$ / $2.90\times$ | $5.51\%$ | $0.25098$ / $0.16636$ | $2.63\times$ / $3.02\times$ | $+73.8\%$ |
| **Full Held-Out Cohort** | $8$ | $3.89\%$ | $0.20298$ / $0.10999$ | $27.04\times$ / $2.83\times$ | $5.67\%$ | $0.25929$ / $0.12326$ | $13.07\times$ / $2.17\times$ | $+27.7\%$ |

Both chronological cohorts gain simultaneously in Macro AP ($+11.0\%$ Modern, $+73.8\%$ Historical) and Pooled AP ($0.08695 \rightarrow 0.09231$ Modern, $0.13774 \rightarrow 0.16636$ Historical) under $O \ge 0.50$.

---

### 3.5 Operational Pipeline Telemetry and Fault-Resilience Checks
Deterministic state-machine verification (`tests/`) passed cleanly (`11/11` reference tracks retained without duplicate alerts under a $6\text{ h}$ hysteresis guard, and $7/7$ injected corruption scenarios transitioning safely to `DATA_BLACKOUT_HOLD`). Standalone $512 \times 512$ replay profiling measured $67.4\text{ s}$ mean per-scene compute latency excluding STAC network I/O.

---

## 4. Discussion and Limitations

### 4.1 Selective Mapping vs. Ranking Trade-Offs Across Regimes
Re-evaluating all five baselines strictly within the `9,727,871` CEMS-validated pixels under unified exact `average_precision_score` clarifies where multiplicative gating plus physical observability excels and where it faces clear operational limits:
1. **Selective Precision and False-Alarm Suppression vs. Otsu Recall/Pooled AP:** Unconstrained Sentinel-1 Otsu achieves higher overall pooled PR-AUC (`0.14109` full; `0.16904` Top-$k$; `0.17041` with $O \ge 0.50$) and higher recall (`71.50%–86.45%`) than `Mode B + O >= 0.50` (`0.12326` pooled AP, `45.08%` pre-morph recall), primarily because Otsu liberally flags dark backscatter expanses across high-prevalence events like Mozambique `EMSR348` and Australia `EMSR567`. However, Otsu incurs **$2.37\times\text{--}4.53\times$ as many pre-morphology false alarms** (`1,466,639–2,803,199` FP px vs. `618,138` px, or `490,399` px post-$2 \times 2$ opening) and trails sharply in event-level macro ranking (`0.17921–0.21596` vs. `0.25929`). Moreover, when Sentinel-1 timing aligns within $\le 24\text{ h}$ of CEMS reference validation (`N=4`), `Mode B + O >= 0.50` leads on **both** Macro (`0.26655`) and Pooled AP (`0.20474` vs. Otsu `0.15433` and SAR Change `0.18938`).
2. **Terrain-Driven Gain vs. Conservative Corridor-Inradius and Tidal Abstentions:** Topographic slope (`T_terrain`) and $50\text{ m}$ relief roughness (`G_geom`) drive nearly all ranking improvements (`0.25757–0.25821` Macro AP alone; ablating `T_terrain` causes the largest physical component drop `-0.00374` to `0.25555`) by excising steep mountain radar shadows in `EMSR468` (Tanaro) and `EMSR286` (Cauca). Subtracting the potential-valley corridor inradius proxy `S_scale` or tidal gate `W_water` in LOCO ablation inflates false positives (`+0.9%` to `623,497` px; `+0.7%` to `622,672` px), confirming that $S_{\text{scale}}$ and $W_{\text{water}}$ act as conservative hydrological safeguards rather than unconstrained AP maximizers.
3. **Lack of Linear Observability Correlation:** Neither within tiles ($r = +0.189$, $95\%$ CI $[-0.331, +0.713]$ at `640 m`; zero-spanning across all three block scales up to `2,560 m`) nor across the eight activations ($\bar{O}$ vs. AP $p \ge 0.542$; vs. SR $p \ge 0.651$) does detector skill increase linearly with $\bar{O}$. Instead, $O$ acts as a structural validity threshold isolating near-chance obscured terrain (`Bin 1`: $O < 0.20$, `3.90%` prec., `0.0171` AP) from resolvable terrain (`O >= 0.20`).
4. **Tropical Cropland Wetness Overload (`EMSR464` Vietnam):** Masking non-analyzed hillside areas outside Vietnam's `areaOfInterestA` reduces `EMSR464` false positives from `987,985` to **`230,659` px pre-morph (`216,016` px post-morph)** (`25.25%` AOI coverage), yet extreme cyclonic rainfall ($P_{72\text{h}} = 564.2\text{ mm}$ antecedent hourly ERA5 at the tile centroid, $Z_{\text{rain}} = +5.558$, peak $29.8\text{ mm/h}$) still saturates flat paddy soils (`mean_obs = 0.8624` in AOI), leaving Vietnam as **`37.3%` of all pre-morph (`44.0%` post-morph) held-out FPs**. Intra-tile rainfall fields, soil-moisture conditioning, and SAR interferometric coherence filtering remain key priorities for flat monsoonal croplands.
5. **Cross-Event Sample-Size Constraints vs. Spatial Block Uncertainty ($N=8$ Events):** Spatial block-bootstrap CIs (`640–2,560 m`) quantify sampling variance over fixed tiles (`pooled` $\Delta\text{AP} > 0$ at every scale), but they cannot measure generalization uncertainty across unseen future flood regimes. Expanding evaluation beyond eight CEMS activations—particularly where small AOIs (`EMSR286`: `96,850` valid px, `36` blocks) create wide within-event intervals—remains essential.

### 4.2 Operational Cost of Abstention
Abstaining on $O < 0.50$ withholds $29.01\%$ (`109,744 / 378,295` px) of held-out CEMS flood pixels as `UNRESOLVED`: $6.41\%\text{–}18.54\%$ in flatter/mixed basins (`EMSR445`, `EMSR464`, `EMSR348`), $28.90\%$ in `EMSR567`, $39.41\%$ in `EMSR357` (primarily due to the missing Western S1 ascending swath), and $53.03\%\text{–}95.74\%$ in extreme gorges (`EMSR468`, `EMSR286`; **Table 2b Panel C**). In emergency triage, `UNRESOLVED` directs relief teams toward secondary reconnaissance rather than asserting safe/dry ground inside radar blind spots.

### 4.3 Reference Sensor Provenance, Acquisition Lags, and Meteorological Products
#### Sentinel-1-to-Reference Temporal Offsets Across Tiers
Across all 11 activations, **seven events (three development and four held-out) had absolute Sentinel-1-to-reference acquisition offsets within $24\text{ h}$**, ranging from $4.16$ to $17.30\text{ h}$ (`EMSR439 -4.79h`, `EMSR629 -6.32h`, `EMSR548 -17.30h`; held-out `EMSR348 -5.62h`, `EMSR468 -17.11h`, `EMSR517 -5.40h`, `EMSR445 -4.16h`). Within the held-out cohort, those **four events** qualified for the primary $24\text{ h}$ temporal-matching analysis (`Section 3.1b`). `EMSR464` ($-40.24\text{ h}$) fell within $48\text{ h}$, `EMSR357` ($+54.34\text{ h}$) and `EMSR286` ($+67.33\text{ h}$) within $72\text{ h}$, while `EMSR567` ($-109.96\text{ h}$, 4.58 days prior to reference) exceeded $72\text{ h}$ and was excluded from the $\le 72\text{ h}$ sensitivity subset.

#### CEMS Reference Sensor Provenance and Independence
**Six held-out events (`EMSR348`, `EMSR468`, `EMSR517`, `EMSR357`, `EMSR445`, and `EMSR286`) and all three development events (`EMSR439`, `EMSR629`, `EMSR548`)** use high-resolution optical or aerial reference imagery (`Pléiades 0.5 m`, `SPOT-6/7 1.5 m`, `WorldView-2/3 0.5 m`, `Cartosat-2 0.8 m`, and `0.2 m` orthophotos; Supplementary Table S3), providing independent non-microwave flood reference boundaries. **Two additional held-out events have mixed reference provenance:** `EMSR464` (Vietnam) combines Sentinel-2 L2A ($10\text{ m}$) with SPOT-6 ($1.5\text{ m}$), while `EMSR567` (Australia) combines fine-beam RADARSAT-2 C-band SAR ($3.0\text{ m}$) with SPOT-7 ($1.5\text{ m}$). All evaluations restrict ground truth strictly to analyzed pixels inside $M_{\text{AOI}} \cap M_{\text{ImageFootprint}} \cap \neg M_{\text{NotAnalysed}}$ and `'5-Flood'` records.

#### Meteorological Product Clarification
All event precipitation accumulations ($P_{72\text{h}}$) in this study come live from the **Open-Meteo Historical Weather Archive API** (hourly ERA5 totals sampled at each tile's centroid `(cen_lat, cen_lon)` and summed strictly across `[t_hour - 72h, t_hour)` prior to Sentinel-1 acquisition), standardized against a **daily-aligned $1991\text{–}2020$ rolling 3-day climatology** derived from Open-Meteo ERA5 daily `precipitation_sum`, and applied uniformly as a tile-level scalar `M_rain` across each scene rather than spatially distributed radar/gauge rainfall or offline CDS ERA5-Land / NASA GPM IMERG products.

### 4.4 Probability Calibration and Uncertainty Representation
Zero-shot isotonic regression fitted on CEMS-validated development pixels (`EMSR439/629/548`, `seed=42`, $N=100,000$) fails under cross-basin prevalence shift (`BSS_cal = -0.5724` overall, `-0.9777` in Bin 5). Earth One Flood therefore avoids emitting uncalibrated posterior probabilities and delivers tri-state discrete alerts (`FLOOD`, `NO_FLOOD`, `UNRESOLVED`) paired with multi-scale spatial block sensitivity intervals.

---

## 5. Conclusions
Evaluated strictly within **combined CEMS-validated ($M_{\text{AOI}} \cap M_{\text{ImageFootprint}} \cap \neg M_{\text{NotAnalysed}}$), flood-only (`5-Flood`) pixels across label-blind `1536 x 1536` UTM $10.0\text{ m}$ stacks (`9,727,871` validated held-out pixels, excluding `9,146,497` unanalyzed pixels)** governed uniformly by `operative_config.json` (`v2.3.1-publication`), unified `average_precision_score`, and multi-scale paired spatial block bootstrap (`640 m / 1,280 m / 2,560 m`, $B = 2,000$), this study establishes four empirically verified conclusions:
1. Restricting evaluation to the resolvable domain ($O \ge 0.50$, $48.69\%$ coverage, `4,736,281` px) elevates eight-event **macro PR-AUC by $+27.7\%$ ($0.20298 \rightarrow 0.25929$)** (`8/8` events above chance, $\overline{SR}_{\text{event}} = 13.07\times$) and **concatenated pixel-pooled PR-AUC by $+12.1\%$ ($0.10999 \rightarrow 0.12326$**, $SR_{\text{pool}} = 2.17\times$), with strictly positive paired $\Delta\text{AP}_{\text{pool}}$ $95\%$ CIs across `640 m`, `1,280 m`, and `2,560 m` block sizes. Post-$2 \times 2$ opening (`tri_state == 1`) sharpens resolvable precision from `16.38%` to **`18.47%`** ($F_1 = 0.2403 \rightarrow 0.2553$, removing `20.7%` of pre-morph false positives), while inside the strict $\le 24\text{ h}$ window (`N=4`), `Mode B + O >= 0.50` leads both Macro (`0.26655`) and Pooled (`0.20474`) AP over all baselines.
2. Against multi-modal and single-channel baselines on `9,727,871` valid pixels (Tables 4A–4B), multiplicative `Mode B + O >= 0.50` reduces pre-morph false positives by **$92.3\%$ vs. linear blending Mode A** (`7,976,907 -> 618,138` px; `93.9%` post-morph to `490,399` px), **$77.9\%$ vs. unconstrained S1 Otsu** (`2,803,199` px), and **$57.9\%$–$68.9\%$ vs. matched-coverage Otsu controls** (`1,466,639–1,988,284` px), while delivering higher Macro AP (`0.25929` vs. `0.17921–0.21596`); Otsu retains higher pooled AP (`0.14109–0.17041`) and recall (`71.50%–86.45%` vs. `45.08%`).
3. Topographic slope/relief gating (`T_terrain`, `G_geom`) provides the dominant ranking lift (`0.25757–0.25821` Macro AP) by eliminating steep radar shadows, while corridor-inradius (`S_scale`, proxy for narrow $20\text{ m}$ valley edges) and tidal (`W_water`) terms enforce conservative false-alarm suppression, and telemetry validity (`D_validity`) cleanly quarantines partial S1 swaths (`EMSR357`).
4. Eliminating outside-AOI and `Not Analysed` false positives confirms that residual false alarms remain concentrated in saturated flat agricultural plains under extreme tropical cyclones (`EMSR464`: `230,659` pre-morph FPs under centroid-uniform `564.2 mm` ERA5 rainfall), motivating spatially resolved rainfall/soil-moisture priors and interferometric coherence features in future work.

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
Satellite inputs come from Planetary Computer STAC (`sentinel-1-rtc`, `sentinel-2-l2a`, `cop-dem-glo-30`, `jrc-gsw`), antecedent hourly event rainfall and daily-aligned 1991–2020 climatology from Open-Meteo Historical Weather API ([https://archive-api.open-meteo.com/v1/archive](https://archive-api.open-meteo.com/v1/archive)), and reference flood polygons from Copernicus EMS Rapid Mapping ([https://emergency.copernicus.eu](https://emergency.copernicus.eu)). All $1536 \times 1536$ UTM $10.0\text{ m}$ `.npz` stacks (`data/flood_benchmark_rasters/`), bundled CEMS `areaOfInterestA`, `imageFootprintA`/`sensor_metadata_a`, and `observedEventA` shapefiles (`data/cems_reference_vectors/`), `operative_config.json`, `real_eo_extraction_manifest.json` (recording three-stage extraction commit `ab9d2ed5`, immutable `eo_tensor_sha256` digests, and reference-mask refresh hashes), and `validation_manifest_1536_utm10m.json` are live and publicly accessible under GitHub release tag **`v2.3.1-publication`** at [https://github.com/shubham-exe-web/earth-one](https://github.com/shubham-exe-web/earth-one). Archival Zenodo DOIs [10.5281/zenodo.22079753](https://doi.org/10.5281/zenodo.22079753) (dataset) and [10.5281/zenodo.22079754](https://doi.org/10.5281/zenodo.22079754) (software) have been reserved as staged drafts to be published upon final acceptance so live resolution matches the accepted `v2.3.1-publication` tag.

### Code Availability
Source code, tests, extraction scripts (including `--refresh-ref-masks`), evaluation scripts, and figure builders are hosted live at [https://github.com/shubham-exe-web/earth-one](https://github.com/shubham-exe-web/earth-one) (release tag **`v2.3.1-publication`**; staged archival DOI [10.5281/zenodo.22079754](https://doi.org/10.5281/zenodo.22079754) reserved for final publication):
```bash
git clone https://github.com/shubham-exe-web/earth-one.git
cd earth-one
pip install -e .
python -m pytest -q
python scripts/extract_real_eo_validation_stacks.py --refresh-ref-masks  # Stage-2 ref-mask refresh (or omit flag for full Stage-1 STAC extraction)
python scripts/evaluate_panel_a_baselines.py
python scripts/calibrate_development_thresholds.py
python scripts/run_loco_ablation.py
python scripts/evaluate_held_out_validation.py
python scripts/run_statistical_tests.py
python scripts/evaluate_raster_masks.py
python scripts/generate_reconciled_figures.py
```

### Acknowledgements
The author acknowledges ESA and the European Commission (Copernicus Sentinel-1, Sentinel-2, Copernicus DEM, and CEMS Rapid Mapping), EC JRC (Global Surface Water), ECMWF / Open-Meteo (ERA5 historical weather archive), and Microsoft Planetary Computer.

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
17. Sharma, S. (2026). Earth One: Multi-Continent Satellite Flood Benchmark & CEMS Validation Rasters (`v2.3.1-publication`) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.22079753
18. Sharma, S. (2026). Earth One Flood Module `v2.3.1-publication` Source Code and Test Suite [Software]. Zenodo. https://doi.org/10.5281/zenodo.22079754
19. Shen, X., Dacheng, W., Kebiao, M., Anagnostou, E. N., & Hong, Y. (2019). Inundation extent mapping by synthetic aperture radar: A review. *Remote Sensing*, 11(7), 879. https://doi.org/10.3390/rs11070879
20. Torres, R., Snoeij, P., Geudtner, D., Bibby, D., Davidson, M., Attema, E., ... & Rostan, F. (2012). GMES Sentinel-1 mission. *Remote Sensing of Environment*, 120, 9–24. https://doi.org/10.1016/j.rse.2011.05.028
21. Twele, A., Cao, W., Plank, S., & Martinis, S. (2016). Sentinel-1-based flood mapping: a fully automated processing chain. *International Journal of Remote Sensing*, 37(13), 2990–3004. https://doi.org/10.1080/01431161.2016.1192304
22. Xu, H. (2006). Modification of normalised difference water index (NDWI) to enhance open water features in remotely sensed imagery. *International Journal of Remote Sensing*, 27(14), 3025–3033. https://doi.org/10.1080/01431160600589179

---

## Supplementary Information

### Supplementary Table S1: Mathematical Specification of Evidence Fusion and Observability Components (`v2.3.1-publication`)
| Component | Physical Meaning | Input Datasets | Mathematical Formulation | Output Range | Resolution | Missing Data Handling |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **$S_{\text{SAR}}$** | SAR Water Evidence | Sentinel-1 RTC ($\sigma^0_{\text{VV}}, \sigma^0_{\text{VH}}$) | $0.55 S_{\text{SAR, VV}} + 0.45 S_{\text{SAR, VH}}$; each $0.60 s_\Delta + 0.40 s_{\text{abs}}$ | $[0.0, 1.0]$ | $10\text{ m}$ | Falls back to $S_{\text{opt}}$ where SAR is masked |
| **$S_{\text{opt}}$** | Optical Water Evidence | Sentinel-2 L2A (B03, B08, B11, SCL) | $0.40 s_{\text{NDWI}} + 0.60 s_{\text{MNDWI}}$ where $\text{SCL} \in \{4, 5, 6\}$ | $[0.0, 1.0]$ | $10\text{ m}$ | Cloud/shadow masked; falls back smoothly to SAR |
| **$S_{\text{water}}$** | Primary Inundation Signal | $S_{\text{SAR}}$, $S_{\text{opt}}$, validity masks | $(w_{\text{SAR}} S_{\text{SAR}} + w_{\text{opt}} S_{\text{opt}})/(w_{\text{SAR}} + w_{\text{opt}})$ (Table S6 weights) | $[0.0, 1.0]$ | $10\text{ m}$ | Single-sensor fallback without penalty |
| **$M_{\text{novelty}}$** | Hydrologic Novelty Gate | JRC GSW (38-yr occurrence) | $\text{clip}(1.0 - f_{\text{perm}}/f_{\text{max}}, 0, 1)$ ($f_{\text{max}} \in \{0.60, 0.75, 0.80\}$) | $[0.0, 1.0]$ | $10\text{ m}$ | Neutral ($1.0$) if missing |
| **$M_{\text{terrain}}$** | Topographic Plausibility | Copernicus DEM GLO-30 ($\theta$) | $1$ ($\theta \le \theta_{\text{flat}}$), linear ramp to $0$ ($\theta > \theta_{\text{cut}}$) | $[0.0, 1.0]$ | $10\text{ m}$ | Bilinear resampling to $10\text{ m}$ UTM |
| **$M_{\text{rain}}$** | Antecedent Rainfall Gate | Open-Meteo ERA5 (centroid hourly; 1991–2020 daily-aligned clim.) | $M_{\text{rain}} = 0.70 + 0.30 S_{\text{rain}}$, where $S_{\text{rain}} = 0.05$ if $P_{72\text{h}} < 15\text{ mm}$, else $\text{clip}(0.60 \frac{P_{72\text{h}}}{100} + 0.40 \frac{Z_{\text{rain}}+1}{4}, 0, 1) D_{\text{peak}}$ | $[0.715, 1.00]$ | Tile scalar (centroid ERA5) | Positive floor ($0.715$), never suppresses floods |
| **$S_{\text{candidate}}$** | Gated Candidate Score | $S_{\text{water}}, M_{\text{novelty}}, M_{\text{terrain}}, M_{\text{rain}}$ | $S_{\text{water}} \cdot M_{\text{novelty}} \cdot M_{\text{terrain}} \cdot M_{\text{rain}}$ | $[0.0, 1.0]$ | $10\text{ m}$ | Multiplicative physical gating before observability |
| **$D_{\text{validity}}$** | Telemetry & DEM Validity | S1, S2 SCL, DEM | $(D_{\text{SAR}} \lor D_{\text{opt}}) \land D_{\text{DEM}}$ | $\{0.0, 1.0\}$ | $10\text{ m}$ | $D=0 \implies O=0 \implies \text{UNRESOLVED}$ |
| **$T_{\text{terrain}}$** | Slope Observability Penalty | DEM slope ($\theta$) | $\text{clip}(1.0 - \theta/15.0^\circ, 0, 1)$ | $[0.0, 1.0]$ | $10\text{ m}$ | Penalizes foreshortening & steep shadow |
| **$G_{\text{geom}}$** | Radar Relief Roughness | DEM ($5 \times 5$ px $= 50\text{ m} \times 50\text{ m}$) | $\text{clip}(1.0 - \Delta h_{50\text{m}}/150.0\text{ m}, 0, 1)$ | $[0.0, 1.0]$ | $10\text{ m}$ | Layover & shadow susceptibility |
| **$W_{\text{water}}$** | Intertidal Ambiguity | DEM ($h$) & JRC ($f_{\text{perm}}$) | $0.35$ if $h \le 2.5\text{ m} \land 0.10 \le f_{\text{perm}} < 0.70$, else $1.0$ | $\{0.35, 1.0\}$ | $10\text{ m}$ | Attenuates periodic tidal flats |
| **$S_{\text{scale}}$** | Corridor Inradius Proxy | Distance inside $V=(\theta\le 5^\circ)\lor(f_{\text{perm}}>0)$ | $\text{clip}(d_{\text{valley}}/20.0\text{ m}, 0.50, 1.0)$ if $V$ else $1.0$ | $[0.50, 1.0]$ | $10\text{ m}$ | Potential-valley boundary proximity ($20\text{ m}$ proxy cutoff) |
| **$O$** | Continuous Observability | $D \cdot T \cdot G \cdot W \cdot S$ | Multiplicative product of five factors | $[0.0, 1.0]$ | $10\text{ m}$ | $O < 0.50 \implies \text{UNRESOLVED}$ abstention |

### Supplementary Table S2: Earth Observation Data Sources and Reprojection Contract
| Dataset | Collection / API | Native Spacing | Target $10.0\text{ m}$ UTM Processing | Operative Notes |
| :--- | :--- | :--- | :--- | :--- |
| **Sentinel-1 SAR RTC** | Planetary Computer `sentinel-1-rtc` | $10\text{ m}$ GRD RTC | Reprojected to local UTM bilinear; same-orbit/pass $6\text{–}24\text{ d}$ pre-event repeat | Exact transformed UTM tile polygon overlap checked |
| **Sentinel-2 MSI L2A** | Planetary Computer `sentinel-2-l2a` | $10\text{ m}$ (B03/08), $20\text{ m}$ (B11/SCL) | Strictly causal $0 \le t_{\text{S1}} - t_{\text{S2}} \le 8\text{ d}$; bilinear reflectance, nearest SCL | Clear classes strictly `{4, 5, 6}` (`opt_valid_mask`) |
| **Copernicus DEM GLO-30** | Planetary Computer `cop-dem-glo-30` | $30\text{ m}$ | Bilinear to $10.0\text{ m}$ metric UTM prior to slope & $50\text{ m}$ relief | `dem_valid_fraction == 1.0000` on all 11 events |
| **JRC Surface Water** | Planetary Computer `jrc-gsw` | $30\text{ m}$ | Nearest-neighbor resampling of 38-yr occurrence to $10.0\text{ m}$ UTM | `jrc_valid_fraction == 1.0000` on all 11 events |
| **ERA5 Precip. & Climatology** | Open-Meteo Archive (`archive-api.open-meteo.com`) | Hourly event / Daily 30-yr clim. | Hourly sum $\sum_{h=t-72}^{t-1} P_h$ + 1991–2020 rolling 3-day daily `precipitation_sum` baseline | Daily-aligned 72-h baseline climatology |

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

‡ Mixed optical reference provenance (`S2 + SPOT-6`); § mixed radar/optical reference provenance (`RADARSAT-2 + SPOT-7`); * out-of-window (`> 72 h`) S1–reference offset excluded from the $\le 72\text{ h}$ sensitivity subset (Section 3.1b).

### Supplementary Table S4: CEMS-Validated Event-Level Observability Factors ($S, W, G, T, D$), Prevalence, AP, and Skill Ratios
| Activation | Mean $\bar{O}$ | $f_{\text{res}}$ (%) | $\bar{S}_{\text{scale}}$ | $\bar{W}_{\text{water}}$ | $\bar{G}_{\text{geom}}$ | $\bar{T}_{\text{slope}}$ | $\bar{D}_{\text{valid}}$ | Full AP | Res. AP | Full Skill | Res. Skill |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **EMSR348** (Mozambique) | $0.7948$ | $82.97\%$ | $0.9709$ | $0.9772$ | $0.9915$ | $0.9015$ | $0.9212$ | $0.15990$ | $0.16086$ | $3.03\times$ | $3.10\times$ |
| **EMSR468** (Italy Tanaro) | $0.0567$ | $3.45\%$ | $0.9928$ | $1.0000$ | $0.8580$ | $0.0651$ | $1.0000$ | $0.15435$ | $0.20273$ | $31.65\times$ | $3.05\times$ |
| **EMSR517** (Germany Moselle) | $0.3673$ | $36.55\%$ | $0.9517$ | $1.0000$ | $0.9296$ | $0.4133$ | $1.0000$ | $0.11169$ | $0.14028$ | $152.43\times$ | $75.26\times$ |
| **EMSR464** (Vietnam) | $0.8624$ | $92.31\%$ | $0.9803$ | $0.9754$ | $0.9920$ | $0.9062$ | $1.0000$ | $0.03256$ | $0.03287$ | $1.93\times$ | $1.94\times$ |
| **EMSR357** (India Mahanadi) | $0.3710$ | $37.82\%$ | $0.9461$ | $0.9934$ | $0.9861$ | $0.8384$ | $0.4823$ | $0.12134$ | $0.18508$ | $3.15\times$ | $3.00\times$ |
| **EMSR445** (Ukraine Prut) | $0.5994$ | $62.84\%$ | $0.9401$ | $1.0000$ | $0.9691$ | $0.6574$ | $1.0000$ | $0.54279$ | $0.56233$ | $20.44\times$ | $14.22\times$ |
| **EMSR567** (Australia Mary) | $0.5334$ | $55.03\%$ | $0.9050$ | $1.0000$ | $0.9655$ | $0.6191$ | $1.0000$ | $0.34912$ | $0.38316$ | $2.57\times$ | $2.19\times$ |
| **EMSR286** (Colombia Cauca) | $0.0299$ | $2.59\%$ | $0.9916$ | $1.0000$ | $0.7920$ | $0.0320$ | $1.0000$ | $0.15208$ | $0.40700$ | $1.10\times$ | $1.79\times$ |
| **Held-Out Macro Mean ($N=8$)** | **$0.4519$** | **$46.70\%$** | **$0.9598$** | **$0.9933$** | **$0.9355$** | **$0.5541$** | **$0.9254$** | **$0.20298$** | **$0.25929$** | **$27.04\times$** | **$13.07\times$** |

*Cross-Event Correlations ($N=8$, combined CEMS-validated):* $\bar{O}$ vs. Full AP ($r=+0.092, p=0.829$; $\rho=+0.071, p=0.867$), Res. AP ($r=-0.255, p=0.542$; $\rho=-0.381, p=0.352$), Full SR ($r=-0.189, p=0.655$; $\rho=-0.190, p=0.651$), Res. SR ($r=-0.081, p=0.849$; $\rho=+0.095, p=0.823$).

### Supplementary Table S5: Complete Sentinel-1 Repeat Pair, Causal Sentinel-2 Acquisition, and Antecedent ERA5 Ledger (All 11 Activations)
| Activation | S1 Pre-Event Time (UTC, Cycle) | S1 Post Time (UTC) | S2 L2A Causal Time (UTC) | S1–S2 Gap (h) | S2 Clear Frac. (`SCL` $\{4,5,6\}$) | SAR-Only Fallback | ERA5 $72\text{ h}$ Antecedent Hourly Window `[start, end)` | $P_{72\text{h}}$ (mm) | Daily-Aligned Clim. Mean $\pm$ SD | $Z_{\text{rain}}$ |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **EMSR439** (Dev) | 2020-04-29 23:48:31 (`24 d`) | 2020-05-23 23:48:32 | 2020-05-16 04:27:11 | $187.36\text{ h}$ | $33.32\%$ | No | `2020-05-20T23`–`2020-05-23T23` | $18.4$ | $32.60 \pm 48.88$ | $-0.29$ |
| **EMSR629** (Dev) | 2022-08-18 01:26:03 (`12 d`) | 2022-08-30 01:26:03 | 2022-08-26 05:56:39 | $91.49\text{ h}$ | $26.50\%$ | No | `2022-08-27T01`–`2022-08-30T01` | $0.5$ | $4.82 \pm 13.23$ | $-0.33$ |
| **EMSR548** (Dev) | 2021-10-19 16:56:41 (`6 d`) | 2021-10-25 16:55:57 | 2021-10-24 09:51:01 | $31.08\text{ h}$ | $0.00\%$ | Yes (100% cloud) | `2021-10-22T16`–`2021-10-25T16` | $32.6$ | $6.49 \pm 12.63$ | $+2.07$ |
| **EMSR348** | 2019-03-14 03:08:27 (`6 d`) | 2019-03-20 03:08:01 | 2019-03-12 07:30:19 | $187.63\text{ h}$ | $0.01\%$ | No (partial edge) | `2019-03-17T03`–`2019-03-20T03` | $43.9$ | $15.69 \pm 26.44$ | $+1.07$ |
| **EMSR468** | 2020-09-21 17:23:24 (`12 d`) | 2020-10-03 17:23:24 | 2020-09-28 10:20:31 | $127.05\text{ h}$ | $99.44\%$ | No | `2020-09-30T17`–`2020-10-03T17` | $87.8$ | $13.47 \pm 23.63$ | $+3.15$ |
| **EMSR517** | 2021-07-09 05:50:13 (`6 d`) | 2021-07-15 05:51:04 | 2021-07-11 10:40:31 | $91.18\text{ h}$ | $10.75\%$ | No | `2021-07-12T05`–`2021-07-15T05` | $78.6$ | $6.80 \pm 7.98$ | $+8.99$ |
| **EMSR464** | 2020-10-06 11:05:44 (`12 d`) | 2020-10-18 11:05:44 | 2020-10-17 03:17:29 | $31.80\text{ h}$ | $0.48\%$ | No | `2020-10-15T11`–`2020-10-18T11` | $564.2$ | $52.62 \pm 92.05$ | $+5.56$ |
| **EMSR357** | 2019-04-24 12:20:16 (`12 d`) | 2019-05-06 12:20:16 | 2019-05-03 04:47:09 | $79.55\text{ h}$ | $0.00\%$ | Yes (100% cloud) | `2019-05-03T12`–`2019-05-06T12` | $7.8$ | $5.13 \pm 18.80$ | $+0.14$ |
| **EMSR445** | 2020-06-19 04:20:55 (`6 d`) | 2020-06-25 04:20:22 | 2020-06-19 09:06:01 | $139.24\text{ h}$ | $87.17\%$ | No | `2020-06-22T04`–`2020-06-25T04` | $30.6$ | $7.96 \pm 10.22$ | $+2.22$ |
| **EMSR567** | 2022-02-11 19:14:07 (`12 d`) | 2022-02-23 19:14:07 | 2022-02-18 00:02:41 | $139.19\text{ h}$ | $99.12\%$ | No | `2022-02-20T19`–`2022-02-23T19` | $21.7$ | $14.11 \pm 27.83$ | $+0.27$ |
| **EMSR286** | 2018-05-09 10:49:45 (`12 d`) | 2018-05-21 10:49:46 | 2018-05-17 15:36:19 | $91.22\text{ h}$ | $55.88\%$ | No | `2018-05-18T10`–`2018-05-21T10` | $40.8$ | $47.52 \pm 27.72$ | $-0.24$ |

*Note:* Event $P_{72\text{h}}$ accumulates strictly antecedent **hourly** ERA5 precipitation over `[t_hour - 72h, t_hour)`; climatological means and standard deviations (`1991–2020`) are computed from rolling 3-day sums of daily ERA5 `precipitation_sum` (daily-aligned 72-h baseline).

### Supplementary Table S6: Regime-Specific Evidence-Fusion Parameters (`operative_config.json` -> `regime_router` v0.2)
| Regime Branch | Activation Rule Summary | `weight_sar` | `weight_optical` | Linear Weights (`nov, rain, terr`)* | `sar_delta_vv_thresh_db` | `permanent_water_max_freq` | Slope Transition ($\theta_{\text{flat}} \rightarrow \theta_{\text{cut}}$) | Events Assigned in Study |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Global Baseline (`evidence_fusion`)** | Default / blended baseline ($1 - C$) | $0.35$ | $0.25$ | $0.20, 0.10, 0.10$ | $-2.0\text{ dB}$ | $0.80$ | $8.0^\circ \rightarrow 15.0^\circ$ | Fallback for all scenes |
| **`INLAND_RIVERINE_PLUVIAL`** | Relief $>60\text{ m}$ or steep $>10\%$ or (elev $>50\text{ m}$ & steep $>5\%$) | $0.35$ | $0.25$ | $0.20, 0.10, 0.10$ | $-2.0\text{ dB}$ | $0.80$ | **$6.0^\circ \rightarrow 12.0^\circ$** | `548, 468, 517, 445, 567, 286` |
| **`COASTAL_ESTUARINE_TIDAL`** | Coastal AOI & (marine $>4\%$ or mudflat $>3\%$ or $P_{10} \le 3\text{ m}$) | **$0.32$** | **$0.28$** | $0.25, 0.08, 0.07$ | **$-2.2\text{ dB}$** | **$0.75$** | $8.0^\circ \rightarrow 15.0^\circ$ | `439, 348, 464, 357` |
| **`INLAND_RIVERINE_MEGA`** | Flat $\ge 65\%$, relief $\le 60\text{ m}$, dry land $\ge 65\%$ | **$0.40$** | $0.25$ | $0.20, 0.10, 0.05$ | $-2.0\text{ dB}$ | $0.80$ | $8.0^\circ \rightarrow 15.0^\circ$ | `629` |
| **`WETLAND_SEASONAL`** | Seasonal water $\ge 20\%$ (outside preceding branches) | **$0.30$** | **$0.30$** | $0.30, 0.05, 0.05$ | $-2.0\text{ dB}$ | **$0.60$** | $8.0^\circ \rightarrow 15.0^\circ$ | None (0 / 11 in cohort) |
| **`MIXED_UNCERTAIN`** | Fallback or router confidence $C < 0.60$ ($C \rightarrow 0$) | $0.35$ | $0.25$ | $0.20, 0.10, 0.10$ | $-2.0\text{ dB}$ | $0.80$ | $8.0^\circ \rightarrow 15.0^\circ$ | None (0 / 11 in cohort) |

*Note:* Under `gated_physics`, `weight_sar` and `weight_optical` combine valid SAR and optical water layers, while linear weights (`weight_novelty`, `weight_rain`, `weight_terrain`) apply only in legacy `linear_blend`. Numeric fusion parameter presets above are stored declaratively in `configs/flood/v2.3_operative_utm10m/operative_config.json` (release **`v2.3.1-publication`**) and loaded via `load_regime_router_config()`, whereas the branch-selection conditions and confidence formulas ($C$) reside programmatically in `classify_biophysical_regime()` in `src/earth_one/regime_router.py`. All regimes use `apply_morphological_opening = True`, `morphology_kernel_size = 2`, and `default_detection_threshold = 0.20`.

### Supplementary Figure S2: Spatial Diagnostic Comparisons for Additional Held-Out Events (Part 1)
![Figure S2. Additional Held-Out Validation Spatial Comparisons](../figures/figure_s2_validation_maps_part1.png)
**Figure S2.** Real five-channel Earth observation diagnostic comparisons on $10.0\text{ m}$ local UTM grids ($15.36\text{ km} \times 15.36\text{ km}$): `EMSR348` Mozambique (`EPSG:32737`), `EMSR517` Germany Moselle (`EPSG:32632`), `EMSR464` Vietnam Ha Tinh (`EPSG:32648`, showing CEMS `areaOfInterestA` teal dashed boundary masking out unanalyzed western slopes), and `EMSR357` India Mahanadi (`EPSG:32645`, showing the genuine Eastern ascending S1 orbit 85 boundary with Western edge quarantined as `UNRESOLVED`).

### Supplementary Figure S3: Spatial Diagnostic Comparisons for Remaining Held-Out & Development Events (Part 2)
![Figure S3. Steep Relief and Development Cohort Spatial Comparisons](../figures/figure_s3_validation_maps_part2.png)
**Figure S3.** Real five-channel Earth observation diagnostic comparisons on $10.0\text{ m}$ local UTM grids with CEMS `areaOfInterestA` boundaries (teal dashed): `EMSR445` Ukraine Prut (`EPSG:32635`), `EMSR286` Colombia Cauca (`EPSG:32618`, `'5-Flood'` reference inside canyon AOI), `EMSR439` Bangladesh Development (`EPSG:32646`), and `EMSR548` Italy Catania Development (`EPSG:32633`).
