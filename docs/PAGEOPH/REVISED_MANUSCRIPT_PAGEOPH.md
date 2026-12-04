# Observability-Aware Satellite Flood Inundation Mapping: Feasibility Assessment of Multi-Modal Evidence Fusion, Physical Ambiguity, and Abstention Across Multi-Continent Regimes

**Shubham Sharma$^{1,*}$**  
$^{1}$ School of Studies in Environmental Science, Pt. Ravishankar Shukla University, Raipur, Chhattisgarh, 492010, India  
$^*$ Corresponding author: Shubham Sharma (ss677997@gmail.com); ORCID: [0009-0009-2451-3461](https://orcid.org/0009-0009-2451-3461)

## Acknowledgements
The author acknowledges the European Space Agency and the European Commission for Copernicus Sentinel-1, Sentinel-2, Copernicus DEM, and Emergency Management Service Rapid Mapping products, the European Commission Joint Research Centre for Global Surface Water records, the European Centre for Medium-Range Weather Forecasts and Open-Meteo for ERA5 historical reanalysis archives, and Microsoft Planetary Computer for cloud-hosted Earth observation access.

---

## Abstract
Automated satellite flood mapping typically classifies every pixel as flooded or dry despite physical sensor limitations, including radar layover and shadow in steep terrain, tidal mudflat dynamics, and narrow valleys below spatial resolution. Here we evaluate Earth One Flood, a physics-constrained five-channel framework integrating Sentinel-1 backscatter, causal Sentinel-2 multispectral imagery, 38-year surface-water baselines, Copernicus Digital Elevation Model (DEM) topography, and antecedent ERA5 precipitation with an explicit Continuous Observability Index ($O \in [0,1]$) and a tri-state decision contract (FLOOD, NO_FLOOD, or UNRESOLVED for $O < 0.50$). Rather than claiming universal ranking superiority over unsupervised SAR heuristics, we test whether physical observability gating provides objective selective mapping and false-alarm suppression without post-hoc calibration.

Evaluation spans 11 Copernicus Emergency Management Service (CEMS) activations across five continents on $10.0\text{ m}$ UTM grids (3 development, 8 held-out). Quantitative validation was restricted to the analyzed area of interest and image footprint excluding Not Analysed sectors, yielding $9,727,871$ held-out pixels ($9,146,497$ excluded), with unmapped pixels inside this domain treated as reference-background pixels. Gating to $O \ge 0.50$ ($48.69\%$ coverage) increased held-out macro Precision-Recall Area Under the Curve (PR-AUC) by $+27.7\%$ ($0.20298$ to $0.25929$) and pooled PR-AUC by $+12.1\%$ ($0.10999$ to $0.12326$), providing a $6.7\%$ incremental pre-morphology false-positive (FP) reduction over unconstrained multiplicative Mode B ($662,317$ to $618,138\text{ px}$) alongside a $92.3\%$ FP cut versus linear blending and $77.9\%$ versus unconstrained Otsu thresholding while abstaining on $29.01\%$ of reference flood pixels. While Otsu achieves higher pooled PR-AUC ($0.14109\text{–}0.17041$) and recall under saturated tropical croplands and score-confidence ranking achieves higher macro PR-AUC ($0.30804$) at the cost of pooled PR-AUC collapse ($0.09385$), observability gating isolates radar blind spots and curtails non-physical upland false alarms.

**Keywords:** Flood inundation mapping; Sentinel-1 SAR; Earth observation; Observability; Selective classification; Copernicus EMS

---

## 1. Introduction

Satellite remote sensing provides indispensable synoptic capability for rapid disaster assessment during extreme flood events (Schumann et al., 2018; DeVries et al., 2020). Spaceborne synthetic aperture radar (SAR), particularly the European Space Agency’s (ESA) Copernicus Sentinel-1 C-band constellation, represents the primary operational data source for flood delineation because microwave signals penetrate cloud decks and operate independently of solar illumination (Torres et al., 2012; Twele et al., 2016). When specular reflection off smooth, standing water surfaces scatters radar pulses away from the side-looking antenna, open floodwater appears as distinct dark regions with low backscatter coefficients ($\sigma^0_{\mathrm{VV}} < -14\text{ dB}$, $\Delta\sigma^0_{\mathrm{VV}} \le -2\text{ dB}$) (Boni et al., 2016; Giustarini et al., 2016). Complementary multispectral optical observations from Sentinel-2 MSI offer higher spatial resolution ($10\text{–}20\text{ m}$) and diagnostic water absorption indices, such as the Normalized Difference Water Index (NDWI; McFeeters, 1996) and Modified Normalized Difference Water Index (MNDWI; Xu, 2006), though their operational utility is frequently curtailed by persistent storm clouds during monsoon depressions and cyclones (Drusch et al., 2012; Pekel et al., 2016).

Despite the proliferation of multi-modal machine learning algorithms and deep convolutional neural networks for flood detection (e.g., Bonafilia et al., 2020; Mateo-Garcia et al., 2021; Rahnemoonfar et al., 2021), standard evaluation protocols almost universally frame flood delineation as an unconstrained, binary pixel-level classification task: assigning every pixel to either FLOOD (1) or NO_FLOOD (0). This formulation rests on an implicit, physically untenable assumption: that every geographic pixel within a satellite scene is equally observable and physically interpretable.

Physically, this assumption breaks down across numerous real-world landscapes:
1. **Side-Looking Radar Geometry:** In steep alpine valleys and dissected topography, radar foreshortening, layover, and shadow obscure narrow river channels, creating geometric blind spots where backscatter is uninformative or permanently suppressed (Bauer-Marschallinger et al., 2022; Shen et al., 2019).
2. **Narrow Potential-Valley Corridor Proxy ($S_{\mathrm{scale}}$):** In narrow incised river valleys and fragmented drainage corridors whose geometric corridor inradius falls below a $20\text{ m}$ (2-pixel) proximity cutoff, mixed pixels yield attenuated backscatter contrast against adjacent bank vegetation or steep margins (DeVries et al., 2020).
3. **Dynamic Intertidal Ambiguity:** In low-lying coastal deltas, regular tidal fluctuations, intertidal mudflats, and aquaculture ponds exhibit backscatter characteristics that mirror anomalous floodwaters, confounding simple change detection against single pre-event scenes (Pekel et al., 2016; Bioresita et al., 2018).
4. **Permanent vs. Novel Inundation:** Natural seasonal water bodies, reservoirs, and perennial river channels naturally exhibit specular radar reflection; classifying them as floods introduces large false positive biases unless gated by multi-decadal hydrological water occurrence climatologies.

When an automated model evaluates a satellite scene over such unobservable terrain, an algorithm forced into a binary classification choice encounters fundamental physical limitations: it must either produce a false alarm (e.g., mistaking a radar shadow on a mountain slope for standing water) or emit a false negative (failing to detect water in a narrow, shadowed gorge), declaring dry land when the sensor was effectively blind. Operational disaster mapping systems have increasingly recognized this challenge. A prominent milestone is the European Commission’s Copernicus Global Flood Monitoring (GFM) framework (Bauer-Marschallinger et al., 2022), which integrates ensemble backscatter likelihoods alongside static and dynamic advisory masks for radar shadow, layover, low-backscatter sand/asphalt, and permanent water. The scientific focus of the present work lies in explicitly separating *algorithmic flood evidence* from *physical sensor observability*: the Earth One Observability Index ($O$) parameterizes the electromagnetic and geometric capacity of spaceborne instruments to resolve surface inundation without ambiguity (integrating slope distortion, $50\text{ m} \times 50\text{ m}$ local relief roughness, coastal intertidal dynamics, potential-valley corridor inradius scaling relative to a $20\text{ m}$ proxy threshold, and sensor/DEM validity) and formalizes that observability into a mutually exclusive tri-state decision contract (FLOOD, NO_FLOOD, UNRESOLVED).

### The Present Study & Testable Hypothesis
To evaluate observability-aware mapping rigorously as a multi-continent feasibility study without synthetic calibration or post-hoc threshold overfitting, Earth One Flood (EO1-Flood) combines physics-constrained evidence fusion ($S_{\mathrm{cand}}$), regime-routed weighting, an explicit Continuous Observability Index ($O \in [0.0, 1.0]$), and a Resolution-Aware Tri-State Interpretation Contract:
$$\text{Decision}(p) = \begin{cases} \text{FLOOD} & \text{if } O(p) \ge 0.50 \land S(p) \ge 0.20 \\ \text{NO\_FLOOD} & \text{if } O(p) \ge 0.50 \land S(p) < 0.20 \\ \text{UNRESOLVED} & \text{if } O(p) < 0.50 \end{cases}$$
The state UNRESOLVED explicitly denotes an *observational limitation of the remote sensing system*, refusing to convert a sensor blind spot or missing swath edge into a misleading non-flood assertion.

We frame this feasibility assessment around **one testable scientific hypothesis** (distinguishing physical observability validation from engineering software telemetry):
> In satellite remote sensing of flood inundation, multiplicative physical evidence gating combined with an explicit Continuous Observability Index ($O \ge 0.50$) functions as a feasible selective-mapping and false-alarm-suppression filter—isolating sensor blind spots, improving event-level ranking fidelity (macro PR-AUC), and curtailing upland and radar-shadow false alarms compared to additive blending and unconstrained SAR thresholding across diverse basins—while openly quantifying abstention recall losses and cross-event generalization limits.

---

## 2. Materials and Methods

### 2.1 External Earth Observation Data, Master Cohort Specification, and Operative Configuration
All satellite Earth observation layers were queried programmatically via SpatioTemporal Asset Catalog (STAC) interfaces (Microsoft Planetary Computer STAC API; Microsoft Open Source et al., 2022) and reprojected onto the exact local Universal Transverse Mercator (UTM / WGS 84 datum) coordinate reference system of each Copernicus Emergency Management Service activation centroid (Copernicus Emergency Management Service, 2025; Table 1; Zones EPSG:32618 through EPSG:32756).

To prevent window-selection leakage, target evaluation windows were defined strictly label-blind via the unbiased grid selector in the extraction pipeline: each tile is centered deterministically on the geometric centroid of the pre-delineation Copernicus Emergency Management Service operational request boundary (areaOfInterestA), without inspecting flood polygons (observedEventA). Each tile was snapped to $10.0\text{ m}$ metric UTM coordinates on an integer-snapped $1536 \times 1536$ pixel grid ($15.36\text{ km} \times 15.36\text{ km} = 235.93\text{ km}^2$ per activation; $2,359,296$ pixels per activation) prior to computing metric slopes, $5 \times 5$ ($50\text{ m} \times 50\text{ m}$) local relief, potential-valley Euclidean corridor distances, model evidence scores, and spatial semivariograms.

Copernicus Rapid Mapping analysts delineate flood extent strictly within analyzed image footprints inside each activation’s declared areaOfInterestA boundary. Areas of a fixed $15.36\text{ km} \times 15.36\text{ km}$ UTM tile falling outside areaOfInterestA (such as peripheral hills in EMSR464 Vietnam [25.25% AOI], EMSR445 Ukraine [36.40%], EMSR567 Australia [33.76%], or EMSR286 Colombia) or designated as Not Analysed or Not Analysed - No data inside imageFootprintA (sensor_metadata_a in EMSR286) were never assessed by CEMS analysts and cannot serve in quantitative validation. Accordingly, the reference-mask builder constructs an explicit combined CEMS Reference-Validity Mask:
$$M_{\mathrm{ref\text{-}valid}} = M_{\mathrm{AOI}} \cap M_{\mathrm{ImageFootprint}} \cap \neg M_{\mathrm{NotAnalysed}}$$
treating pixels outside this intersection as reference NoData across all metric, confusion-matrix, baseline, ablation, calibration, and bootstrap pipelines (logged explicitly under reference_invalid_excluded_pixels). Pixels without a mapped 5-Flood polygon within this CEMS-assessed domain are treated conservatively as reference-background pixels rather than independently verified dry land. Intersecting $M_{\mathrm{AOI}}$ with analysed footprints excludes internal Not Analysed sectors in four activations (EMSR629: $-10,721$ px; EMSR348: $-16,317$ px, clipping $18$ border flood pixels; EMSR468: $-7,161$ px; EMSR286: $-10,581$ px [$9.85\%$ of its AOI], clipping $58$ border flood pixels) and excludes all $6$ non-flood mass-movement polygons ($792$ non-overlapping px) in EMSR286 so only 5-Flood reference records are scored. Across the eight held-out activations, this yields $9,727,871$ CEMS-assessed pixels ($51.54\%$ of $18,874,368$ raw tile pixels, with $9,146,497$ unanalyzed pixels excluded) containing $614$ to $123,642$ ($378,295$ total) held-out flood reference pixels, alongside $4,739,897$ CEMS-assessed development pixels.

![Fig. 1 Architecture and component dependency diagram](../figures/figure_1_architecture.png)
**Fig. 1** End-to-end architectural workflow and component dependency diagram for Earth One Flood, illustrating dual-branch separation between Gated Evidence Fusion ($S_{\mathrm{cand}}$) and Continuous Observability ($O$) before intersecting exclusively at the Tri-State Decision Contract

![Fig. 2 Global study site distribution](../figures/figure_2_global_study_sites.png)
**Fig. 2** Global geographic distribution of all 11 Copernicus EMS Rapid Mapping activations across five continents, showing the three-event development cohort (orange squares: EMSR439, EMSR629, EMSR548) and the eight-event held-out validation pool evaluated zero-shot without parameter tuning (teal circles)

#### Operative 10 m Configuration Reconciliation and Four-Stage Archive Provenance
To maintain complete reproducibility without overwriting historical release provenance, legacy v1.0 freeze metadata (commit 1079e36) and the legacy $512 \times 512$ cohort archive are preserved untouched, while all $1536 \times 1536$ UTM $10.0\text{ m}$ pipelines follow an explicit **four-stage provenance separation** recorded inside the extraction manifest (real_eo_extraction_manifest.json) and evaluation ledgers:
1. **Stage 1 — Original Sensor-Stack Extraction & Inference (commit ab9d2ed5, manifest parent 3a501bc3, resumed_from_cache = false):** Initial full STAC (sentinel-1-rtc, sentinel-2-l2a, cop-dem-glo-30, jrc-gsw) and Open-Meteo ERA5 retrieval plus zero-shot v2.3.1-publication model inference. Original archive SHA-256 digests and EO tensor digests are preserved intact.
2. **Stage 2 — Bundled CEMS Source Vectors (commit ed607cc7):** Original areaOfInterestA, imageFootprintA (sensor_metadata_a in EMSR286), and observedEventA shapefiles were bundled inside the repository with per-file SHA-256 checksums recorded across all 11 activations.
3. **Stage 3 — Reference-Mask Refresh (--refresh-ref-masks):** Recomputes solely ref_mask and ref_valid_mask under $M_{\mathrm{ref\text{-}valid}}$ without modifying any satellite observation or model output array. Before rewriting each archive, the script computes the immutable EO tensor checksum ($H_{\mathrm{EO, before}}$), rewrites the compressed archive, reloads it from disk, computes $H_{\mathrm{EO, after}}$, and enforces $H_{\mathrm{EO, before}} = H_{\mathrm{EO, after}}$ across all 11 activations.
4. **Stage 4 — Authoritative Operative Evaluation Contract (v2.3.1-publication):** Unified execution reading the single operative configuration file (SHA-256 6e374d9e76d10d1d2b9f396f7eb907279f0bb7935c7ab746db15c3ff331d53d8), logging the evaluation Git commit and exact reference-invalid pixel exclusions across all output manifests.

#### Sentinel-1 Timing Anchoring, Strict Orbit Matching, and Exact Transformed UTM Polygon Intersection
In automated STAC retrieval, matching post-event SAR solely by nominal calendar date or rectangular WGS84 bounding boxes creates two pitfalls: non-optimal temporal gaps relative to the CEMS reference acquisition ($t_{\mathrm{ref}}$), and false full-coverage acceptance for tilted ascending/descending SAR swaths (for example, India EMSR357 orbit 48 had $98.6\%$ rectangular bounding-box overlap but only $2.6\%$ true footprint intersection). To eliminate both artifacts, the extraction pipeline transforms the exact local metric UTM $15.36\text{ km} \times 15.36\text{ km}$ square polygon directly into WGS 84 and enforces three rules:
1. **CEMS Reference Anchoring:** All post-event Sentinel-1 RTC candidates within $t_{\mathrm{ref}} \pm 10\text{ d}$ are ranked by absolute time offset $|\Delta t| = |t_{\mathrm{S1, post}} - t_{\mathrm{ref}}|$ computed directly from UTC timestamps recorded in frozen_cohort_manifest.json.
2. **Exact Transformed UTM Polygon Intersection:** Footprint coverage is evaluated via Shapely polygon union intersection against the transformed UTM tile polygon ($\ge 80\%$ pair overlap preferred within $|\Delta t| \le 72\text{ h}$; $\ge 45\%$ floor to retain legitimate half-swath coastal scenes such as EMSR357 orbit 85 at $48.10\%$ pair overlap).
3. **Strict Repeat-Pass Pairing:** Every candidate post-event overpass must be paired with a pre-event Sentinel-1 baseline scene acquired on the identical relative orbit and pass state (ascending or descending) strictly $5.5\text{–}24.5\text{ days}$ ($6$, $12$, or $24\text{ d}$ repeat cycle) prior to $t_{\mathrm{S1, post}}$, separating pre-event baselines cleanly from flood-peak imagery.

We pre-specified explicit temporal sensitivity windows: Primary Window ($|\Delta t| \le 24\text{ h}$, $N=4$ held-out events), Sensitivity Windows ($|\Delta t| \le 48\text{ h}$, $N=5$; $|\Delta t| \le 72\text{ h}$, $N=7$), and an Out-of-Window Sensitivity Flag ($|\Delta t| > 72\text{ h}$: Australia EMSR567, $\Delta t = -109.96\text{ h}$ prior to the Feb 28 RADARSAT-2/CEMS timestamp, retained in the eight-event master validation table while evaluated separately in Section 3.1b). Furthermore, forensic audit of the official CEMS product attribute tables (source.dbf and dmg_src_id; Supplementary Tables S3a–S3b) confirms both non-Sentinel commercial/optical references (EMSR357, EMSR567, EMSR286, EMSR464) and Sentinel-derived CEMS products (EMSR348, EMSR468, EMSR445, and same-pass EMSR517), motivating explicit provenance sensitivity subsets in Section 3.1b and governance separation in Supplementary Table S3a. Concise cohort specifications appear in **Table 1**, with complete S1 pre-event timestamps, repeat cycles, causal S2 gaps, CEMS product IDs, and ERA5 windows detailed in **Supplementary Tables S3a, S3b, and S5**.

<!-- landscape -->
**Table 1** Master cohort summary across 11 Copernicus EMS activations ($1536 \times 1536$ local UTM at $10.0\text{ m}$, combined CEMS assessed reference)
| Activation & Country | Hydrologic Regime | UTM CRS | Manifest Anchor UTC & Nominal Sensor | S1 Post Time UTC & Orbit | Δt = t_S1 − t_ref | Temporal Tier | Valid Pixels (%) | Flood Pixels (π_valid) | Role |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| EMSR439 Bangladesh | Coastal Estuary / Tidal | EPSG:32646 | 2020-05-24 04:36 (COSMO-SkyMed 1m) | 2020-05-23 23:48 (77 Desc) | −4.79 h | ≤24 h Primary | 102,236 (4.33%) | 2,707 (2.65%) | Dev |
| EMSR629 Pakistan | Inland Riverine Mega | EPSG:32642 | 2022-08-30 07:45 (SPOT-6/7 6.0m) | 2022-08-30 01:26 (78 Desc) | −6.32 h | ≤24 h Primary | 2,348,575 (99.55%) | 1,053,337 (44.85%) | Dev |
| EMSR548 Italy (Catania) | Inland Riverine Pluvial | EPSG:32633 | 2021-10-26 10:14 (SPOT-6/7 + S1) | 2021-10-25 16:55 (44 Asc) | −17.30 h | ≤24 h Primary | 2,289,086 (97.02%) | 5,688 (0.25%) | Dev |
| EMSR348 Mozambique | Coastal Estuarine Tidal | EPSG:32737 | 2019-03-20 08:45 (S1 2019-03-15) | 2019-03-20 03:08 (6 Desc) | −5.62 h | ≤24 h Primary | 2,342,979 (99.31%) | 123,642 (5.28%) | Test (H) |
| EMSR468 Italy (Tanaro) | Steep Alpine Pluvial | EPSG:32632 | 2020-10-04 10:30 (S2 2020-10-03) | 2020-10-03 17:23 (88 Asc) | −17.11 h | ≤24 h Primary | 1,839,857 (77.98%) | 8,973 (0.49%) | Test (M) |
| EMSR517 Germany (Moselle) | Temperate Fluvial Basin | EPSG:32632 | 2021-07-15 11:15 (Same-pass S1) | 2021-07-15 05:51 (37 Desc) | −5.40 h | ≤24 h Primary | 837,973 (35.52%) | 614 (0.07%) | Test (M) |
| EMSR464 Vietnam | Tropical Monsoon Pluvial | EPSG:32648 | 2020-10-20 03:20 (CSK Sept 18*) | 2020-10-18 11:05 (128 Asc) | −40.24 h | ≤48 h Sens. | 595,702 (25.25%) | 10,067 (1.69%) | Test (M) |
| EMSR357 India (Mahanadi) | Coastal / Riverine Delta | EPSG:32645 | 2019-05-04 06:00 (TSX / CSK) | 2019-05-06 12:20 (85 Asc) | +54.34 h | ≤72 h Sens. | 2,359,296 (100.00%) | 90,804 (3.85%) | Test (H) |
| EMSR445 Ukraine (Prut) | Fluvial Valley | EPSG:32635 | 2020-06-25 08:30 (S1 2020-06-26) | 2020-06-25 04:20 (109 Desc) | −4.16 h | ≤24 h Primary | 858,795 (36.40%) | 22,805 (2.66%) | Test (M) |
| EMSR567 Australia (Mary) | Inland Fluvial Basin | EPSG:32756 | 2022-02-28 09:12 (RADARSAT-2 3m) | 2022-02-23 19:14 (147 Desc) | −109.96 h | >72 h (excl. from ≤72 h)* | 796,419 (33.76%) | 108,001 (13.56%) | Test (M) |
| EMSR286 Colombia (Cauca) | Dissected Alpine Valley | EPSG:32618 | 2018-05-18 15:30 (Pléiades 0.5–1.5m) | 2018-05-21 10:49 (142 Desc) | +67.33 h | ≤72 h Sens. | 96,850 (4.11%) | 13,389 (13.82%) | Test (H) |

*Notes:* Held-out activations ($N=8$) divide chronologically into Modern ($M$, 2020–2022, $N=5$) and Historical ($H$, 2018–2019, $N=3$). Official CEMS source.dbf imagery attribution and provenance classifications appear in Supplementary Table S3b; complete pre-event timestamps, repeat cycles (6–24 d), causal S2 gaps, and ERA5 windows appear in Supplementary Table S5.
<!-- portrait -->

---

### 2.2 Satellite Preprocessing Workflows and Causal Constraints
1. **Sentinel-1 SAR RTC:** Radiometrically Terrain Corrected (sentinel-1-rtc) dual-polarization (VV and VH) Interferometric Wide products at $10.0\text{ m}$ local UTM linear $\sigma^0$ were paired under identical relative orbit and orbit pass state (6–24 d pre-event cycle). Linear power validity ($\sigma^0_{\mathrm{linear}} > 0$) was verified pixel-wise before logarithmic conversion to dB.
2. **Causal Sentinel-2 MSI L2A ($0 \le t_{\mathrm{S1}} - t_{\mathrm{S2}} \le 8\text{ days}$):** Bottom-Of-Atmosphere (sentinel-2-l2a) tiles were restricted strictly causally to $[t_{\mathrm{S1, post}} - 8\text{ d},\, t_{\mathrm{S1, post}}]$ relative to the selected Sentinel-1 post-event timestamp ($t_{\mathrm{S1, post}}$). Pixel-wise Scene Classification Layer (SCL) filtering admitted strictly clear surface classes $\{4\text{ [vegetation]}, 5\text{ [bare soil]}, 6\text{ [water]}\}$, masking classes $\{0, 1, 2, 3, 7, 8, 9, 10, 11\}$ so completely overcast scenes (s2_clear_fraction = 0.0000 in Catania EMSR548 and India EMSR357) fall back deterministically to Sentinel-1 SAR without penalizing flood scores (full S1–S2 gaps $31.08\text{–}187.63\text{ h}$ logged in Supplementary Table S5).
3. **Topography (Copernicus DEM GLO-30):** Bilinearly resampled onto the exact $10.0\text{ m}$ UTM grid; slope $\theta$ (degrees) was computed at $10.0\text{ m}$ metric spacing and local relief roughness $\Delta h_{50\mathrm{m}} = \max(h) - \min(h)$ was computed over a $5 \times 5$ pixel window ($50\text{ m} \times 50\text{ m}$).
4. **Permanent Water Prior (JRC Global Surface Water v1.3):** Nearest-neighbor resampled to $10.0\text{ m}$ local UTM (38-year occurrence $f_{\mathrm{perm}} \in [0, 1]$; Pekel et al., 2016).
5. **Antecedent Hourly Event Rainfall and Spatially Uniform Centroid Prior (Open-Meteo ERA5 API):** For every activation, event total precipitation was queried via the Open-Meteo Historical Weather Archive API (underlying ECMWF ERA5 reanalysis; Muñoz-Sabater et al., 2021) at the single tile-centroid coordinate using strictly antecedent hourly precipitation over the $72\text{ h}$ window ending prior to the truncated UTC Sentinel-1 acquisition hour ($[t_{\mathrm{hour}} - 72\text{ h},\, t_{\mathrm{hour}})$):
   $$P_{72\mathrm{h}}(t_{\mathrm{S1}}) = Σ_{h = t_{\mathrm{hour}} - 72}^{t_{\mathrm{hour}} - 1} P_h$$
   Site-specific standardized anomalies ($Z_{\mathrm{rain}}$) compare $P_{72\mathrm{h}}$ against the 1991–2020 same-calendar-month baseline computed from rolling 3-day sums of daily ERA5 precipitation totals retrieved at the same tile centroid—forming an approximate daily-aligned $72\text{ h}$ climatology rather than a full 30-year hourly climatology (Supplementary Table S5). Crucially, the resulting meteorological corroboration factor ($M_{\mathrm{rain}}$) is broadcast as a spatially uniform scalar field across each $15.36\text{ km} \times 15.36\text{ km}$ tile, representing macro-synoptic storm wetness across events while capturing zero intra-tile rainfall gradients. Optional offline adapters for local CDS ERA5-Land NetCDF files and GPM IMERG were not invoked in the 11-event validation pipeline.

---

### 2.3 Gated Physical Evidence Fusion Formulation
Unlike unconstrained additive models that permit false alarms in physically impossible locations, Earth One adopts **Gated Physical Evidence Fusion**:
$$S_{\mathrm{cand}} = S_{\mathrm{water}} \cdot M_{\mathrm{novelty}} \cdot M_{\mathrm{terrain}} \cdot M_{\mathrm{rain}}$$

In traditional additive linear blending (Mode A: $S = w_1 S_{\mathrm{SAR}} + w_2 S_{\mathrm{opt}} + w_3 M_{\mathrm{novelty}} + w_4 M_{\mathrm{terrain}} + w_5 M_{\mathrm{rain}}$), static terrain and novelty terms mathematically overwhelm $T_{\mathrm{det}} = 0.20$ even on dry uplands, generating $7,976,907$ false positive pixels ($21.99\times$ area bias across $9,727,871$ CEMS-assessed pixels in Table 4a), compared to $662,317$ false positives ($2.10\times$ area bias, $-91.7\%$ FP reduction) under unconstrained multiplicative Mode B. Under gated physics fusion, weights $w_{\mathrm{SAR}}$ and $w_{\mathrm{opt}}$ govern conditional water fusion whenever both SAR and optical observations are valid (Section 2.4 / Supplementary Table S6), while linear novelty, rainfall, and terrain weights enter solely under legacy linear blending.

#### 1. Direct Water Evidence ($S_{\mathrm{water}} \in [0.0, 1.0]$)
For Sentinel-1 backscatter (global baseline $\Delta\sigma^0_{\mathrm{thresh}} = -2.0\text{ dB}$; regime-routed thresholds in Supplementary Table S6):
$$\Delta\sigma^0_{\mathrm{VV}} = \sigma^0_{\mathrm{VV, event}} - \sigma^0_{\mathrm{VV, before}} \quad (\text{dB})$$
$$S_{\Delta, \mathrm{VV}} = \mathrm{clip}\left(\frac{-\Delta\sigma^0_{\mathrm{VV}} + \Delta\sigma^0_{\mathrm{thresh}}}{4.0}, 0.0, 1.0\right), \quad S_{\mathrm{abs, VV}} = \mathrm{clip}\left(\frac{-14.0 - \sigma^0_{\mathrm{VV, event}}}{8.0} + 0.5, 0.0, 1.0\right)$$
$$S_{\mathrm{SAR, VV}} = 0.60 S_{\Delta, \mathrm{VV}} + 0.40 S_{\mathrm{abs, VV}}$$
With cross-polarization VH ($S_{\Delta, \mathrm{VH}}$ matching $\Delta\sigma^0_{\mathrm{thresh}} = -2.0\text{ dB}$, $S_{\mathrm{abs, VH}}$ ceiling $-20.0\text{ dB}$):
$$S_{\mathrm{SAR}} = 0.55 S_{\mathrm{SAR, VV}} + 0.45 S_{\mathrm{SAR, VH}}$$
For clear optical Sentinel-2 pixels ($\mathrm{SCL} \in \{4, 5, 6\}$), combining Normalized Difference Water Index (NDWI; McFeeters, 1996) and Modified NDWI (MNDWI; Xu, 2006):
$$S_{\mathrm{opt}} = 0.40\,\mathrm{clip}(2.0 \cdot \mathrm{NDWI} + 0.50, 0, 1) + 0.60\,\mathrm{clip}(2.0 \cdot \mathrm{MNDWI} + 0.50, 0, 1)$$
$$S_{\mathrm{water}} = \begin{cases} \frac{w_{\mathrm{SAR}} S_{\mathrm{SAR}} + w_{\mathrm{opt}} S_{\mathrm{opt}}}{w_{\mathrm{SAR}} + w_{\mathrm{opt}}} & \text{if both valid } (\text{global: } w_{\mathrm{SAR}}=0.35,\, w_{\mathrm{opt}}=0.25) \\ S_{\mathrm{SAR}} & \text{if only SAR valid} \\ S_{\mathrm{opt}} & \text{if only optical valid} \end{cases}$$

#### 2. Hydrological Novelty Gate ($M_{\mathrm{novelty}} \in [0.0, 1.0]$)
$$M_{\mathrm{novelty}} = \mathrm{clip}\left(1.0 - \frac{f_{\mathrm{perm}}}{f_{\mathrm{max}}}, 0.0, 1.0\right)$$
where global $f_{\mathrm{max}} = 0.80$ (regime-routed overrides: $0.75$ Coastal, $0.60$ Wetland; Supplementary Table S6), defaulting to $1.0$ when JRC validity is absent.

#### 3. Topographic Plausibility Gate ($M_{\mathrm{terrain}} \in [0.0, 1.0]$)
$$M_{\mathrm{terrain}} = \begin{cases} 1.0 & \text{if } \theta \le \theta_{\mathrm{flat}} \\ \mathrm{clip}\left(1.0 - \frac{\theta - \theta_{\mathrm{flat}}}{\theta_{\mathrm{cut}} - \theta_{\mathrm{flat}}}, 0.0, 1.0\right) & \text{if } \theta_{\mathrm{flat}} < \theta \le \theta_{\mathrm{cut}} \\ 0.0 & \text{if } \theta > \theta_{\mathrm{cut}} \end{cases}$$
where global $(\theta_{\mathrm{flat}}, \theta_{\mathrm{cut}}) = (8.0^\circ, 15.0^\circ)$ and INLAND_RIVERINE_PLUVIAL tightens the ramp to $(6.0^\circ, 12.0^\circ)$ (Supplementary Table S6).

#### 4. Meteorological Corroboration Gate ($M_{\mathrm{rain}} \in [0.715, 1.00]$)
In compute_rainfall_context(), low antecedent rainfall below $15.0\text{ mm}$ defaults to a constant background score $0.05$ so dry-weather upstream surge or snowmelt floods are never suppressed:
$$S_{\mathrm{rain}} = \begin{cases} 0.05, & P_{72\mathrm{h}} < 15\text{ mm} \\ \mathrm{clip}\left(0.60 \frac{P_{72\mathrm{h}}}{100\text{ mm}} + 0.40 \frac{Z_{\mathrm{rain}} + 1.0}{4.0}, 0.0, 1.0\right) \cdot D_{\mathrm{peak}}, & P_{72\mathrm{h}} \ge 15\text{ mm} \end{cases}$$
where temporal peak decay $D_{\mathrm{peak}} = 0.50 + 0.50 e^{-\Delta t_{\mathrm{peak}} / 72\text{ h}}$ and the final gating factor is:
$$M_{\mathrm{rain}} = 0.70 + 0.30\,S_{\mathrm{rain}}$$

#### Mathematical Justification of Multiplicative Physical Gating and Parameter Selection
Multiplication of bounded physical scores in $[0, 1]$ acts as a continuous soft **AND** intersection (product T-norm) requiring joint corroboration across observable water signal, hydrological novelty, and terrain plausibility. Unlike additive linear blending—where static high terrain or novelty scores override near-zero water signal—multiplicative gating enforces asymmetric physical vetoes while separating three mathematically distinct zero or floor states:
1. **Physically Implausible Zero (Intentional Veto):** Setting $M_{\mathrm{terrain}} = 0$ where local slope $\theta > \theta_{\mathrm{cut}}$ ($15.0^\circ$ global; $12.0^\circ$ pluvial) or $M_{\mathrm{novelty}} = 0$ where perennial water exceeds $f_{\mathrm{perm}} \ge f_{\mathrm{max}}$ forces $S_{\mathrm{cand}} = 0$ directly on mountain slopes and permanent river channels.
2. **Missing or Invalid Telemetry Zero (Routed to Abstention):** When both Sentinel-1 backscatter and clear Sentinel-2 pixels are invalid ($D_{\mathrm{SAR}} = 0 \land D_{\mathrm{opt}} = 0$) or DEM elevation is absent ($D_{\mathrm{DEM}} = 0$), $D_{\mathrm{validity}} = 0$ forces $O = 0 < 0.50$, mapping those pixels exclusively into UNRESOLVED rather than NO_FLOOD.
3. **Neutral Fallbacks When Auxiliary Layers Are Unavailable:** Missing JRC GSW tiles default $M_{\mathrm{novelty}} = 1.0$, missing precipitation defaults $M_{\mathrm{rain}} = 1.0$, dry-antecedent periods retain the floor $M_{\mathrm{rain}} \ge 0.715$ (preventing upstream surge suppression), and single-sensor SAR/optical outages fall back to the valid water channel without zeroing $S_{\mathrm{water}}$.

All thresholds and ranges reflect physical bounds fixed prior to held-out testing (Supplementary Tables S1 and S6): $\Delta\sigma^0_{\mathrm{thresh}} = -2.0\text{ dB}$ ($-2.2\text{ dB}$ coastal) captures specular C-band backscatter drops above $1\text{–}1.5\text{ dB}$ speckle noise, $-14.0\text{ dB}$ VV and $-20.0\text{ dB}$ VH reflect smooth open-water ceilings, $f_{\mathrm{max}} \in \{0.60, 0.75, 0.80\}$ suppresses perennial rivers, $\theta_{\mathrm{cut}} = 15^\circ$ aligns with C-band grazing foreshortening/shadow onset, and $\Delta h_{50\mathrm{m}}/150\text{ m}$ and $d_{\mathrm{valley}}/20\text{ m}$ encode local relief roughness and 2-pixel bank edge mixing. Section 3.3 (Table 4d) tests this multiplicative form directly against additive blending, unweighted geometric mean, weighted geometric mean, and minimum T-norm alternatives.

---

### 2.4 Biophysical Regime Routing and Configuration Parameters
Pre-event DEM elevation, slope, and JRC water occurrence descriptors computed over each $1536 \times 1536$ tile deterministically classify each AOI (version 0.2):
- **Separation of Config-Driven Presets vs. Branch-Selection Rules:** Numeric fusion parameter presets for all five branches ($w_{\mathrm{SAR}}$, $w_{\mathrm{opt}}$, linear weights, $\Delta\sigma^0_{\mathrm{thresh}}$, $f_{\mathrm{max}}$, and slope transition angles) are stored declaratively in operative_config.json and loaded via load_regime_router_config() (Supplementary Table S6). Conversely, the biophysical branch-selection thresholds (e.g., tile relief $P_{90} - P_{10} > 60\text{ m}$, steep fraction $> 10\%$, coastal marine fraction $> 4\%$, elevation percentiles) and linear confidence formulas ($C$) remain encoded programmatically inside classify_biophysical_regime().
- **INLAND_RIVERINE_PLUVIAL** (EMSR548, EMSR468, EMSR517, EMSR445, EMSR567, EMSR286): $w_{\mathrm{SAR}}=0.35$, $w_{\mathrm{opt}}=0.25$, tightened slope ramp $6^\circ\text{–}12^\circ$.
- **COASTAL_ESTUARINE_TIDAL** (EMSR439, EMSR348, EMSR464, EMSR357): $w_{\mathrm{SAR}}=0.32$, $w_{\mathrm{opt}}=0.28$, stricter backscatter change threshold $\Delta\sigma^0_{\mathrm{VV}} \le -2.2\text{ dB}$, permanent water cap $f_{\mathrm{max}} = 0.75$.
- **INLAND_RIVERINE_MEGA** (EMSR629): $w_{\mathrm{SAR}}=0.40$, $w_{\mathrm{opt}}=0.25$, global slope $8^\circ\text{–}15^\circ$ and $f_{\mathrm{max}} = 0.80$.
- **WETLAND_SEASONAL** (seasonal water $\ge 0.20$): $w_{\mathrm{SAR}}=0.30$, $w_{\mathrm{opt}}=0.30$, strict novelty cap $f_{\mathrm{max}} = 0.60$.
- **MIXED_UNCERTAIN** ($C < 0.60$): sets $C = 0.0$ and falls back purely to $S_{\mathrm{global}}$.

Final evidence blends global and routed hypotheses via $S_{\mathrm{final}} = (1 - C) S_{\mathrm{global}} + C S_{\mathrm{regime}}$.

---

### 2.5 Continuous Observability Index ($O$) and Resolution-Aware Contract
The Continuous Observability Index $O \in [0.0, 1.0]$ decomposes observational quality into five multiplicative factors:
$$O = S_{\mathrm{scale}} \times W_{\mathrm{water}} \times G_{\mathrm{geom}} \times T_{\mathrm{terrain}} \times D_{\mathrm{validity}}$$
1. **Sensor and DEM Validity Indicator ($D_{\mathrm{validity}} \in \{0, 1\}$):** $D_{\mathrm{validity}} = (D_{\mathrm{SAR}} \lor D_{\mathrm{opt}}) \land D_{\mathrm{DEM}}$. Across the 11 extractions, DEM validity and JRC validity equal $1.0000$ everywhere, while SAR validity equals $1.0000$ on 9 of 11 tiles, $0.9203$ on Mozambique EMSR348, and $0.4823$ on India EMSR357 (eastern ascending swath edge).
2. **Topographic Slope Penalty ($T_{\mathrm{terrain}}$):** $T_{\mathrm{terrain}} = \mathrm{clip}(1.0 - \theta / 15.0^\circ, 0.0, 1.0)$.
3. **Radar Relief Roughness ($G_{\mathrm{geom}}$):** $G_{\mathrm{geom}} = \mathrm{clip}(1.0 - \Delta h_{50\mathrm{m}} / 150.0\text{ m}, 0.0, 1.0)$ over $5 \times 5$ ($50\text{ m} \times 50\text{ m}$) DEM relief.
4. **Intertidal Ambiguity Attenuation ($W_{\mathrm{water}}$):** $W_{\mathrm{water}} = 0.35$ if $h \le 2.5\text{ m} \land 0.10 \le f_{\mathrm{perm}} < 0.70$, else $1.0$.
5. **Potential-Valley Corridor Inradius Proxy ($S_{\mathrm{scale}}$):** Rather than measuring hydraulic channel cross-sections directly, we define a binary potential-valley mask $V = (\theta \le 5.0^\circ) \lor (f_{\mathrm{perm}} > 0)$ and compute the exact 2D Euclidean distance transform $d_{\mathrm{valley}}$ from each pixel inside $V$ to the nearest non-valley boundary ($\neg V$), yielding $S_{\mathrm{scale}} = \mathrm{clip}(d_{\mathrm{valley}} / 20.0\text{ m}, 0.50, 1.00)$ inside $V$ (and $1.0$ outside $V$). Physically, $d_{\mathrm{valley}}$ acts as a conservative potential-valley half-width (inradius) proxy identifying narrow corridor strips within $20\text{ m}$ ($2$ pixels at $10\text{ m}$ spacing) of valley walls or upland margins where mixed-pixel radar attenuation is more likely.

#### Development Calibration Sweep ($T_{\mathrm{det}} = 0.20, O \ge 0.50$)
Executed strictly across the CEMS-assessed pixels ($M_{\mathrm{ref\text{-}valid}}$) of the three development events (EMSR439 $102,236$ px, EMSR629 $2,348,575$ px, EMSR548 $2,289,086$ px; $4,739,897$ total valid px), the pre-frozen operating point $(T_{\mathrm{det}} = 0.20, O \ge 0.50)$ yielded development macro $F_1 = 0.2722$ and pooled $F_1 = 0.7491$ (EMSR439: $F_1 = 0.0000$, $60$ FP; EMSR629: Precision $69.77\%$, Recall $84.07\%$, $F_1 = 0.7626$, $380,672$ FP; EMSR548: Precision $3.08\%$, Recall $22.28\%$, $F_1 = 0.0541$, $35,516$ FP), reducing development false positives by $4.3\%$ ($434,843$ to $416,248$ px) and separating raw ranking Brier Skill Score from $+0.12$ ($O < 0.50$) to $+0.43$ ($O \ge 0.50$). Although the empirical development discrete maximum lay at $(0.25, 0.70)$ (macro $F_1 = 0.2812$, pooled $F_1 = 0.7653$), $(0.20, 0.50)$ was retained zero-shot prior to held-out evaluation.

| Threshold Pair (T_det, O_thresh) | Dev Macro F1 | Dev Pooled F1 | Dev FP Pixels | Raw FP Suppression vs. O ≥ 0 |
| :--- | :--- | :--- | :--- | :--- |
| (0.18, 0.50) | 0.2693 | 0.7423 | 471,402 | −8.41% (more FPs) |
| **(0.20, 0.50) Frozen** | **0.2722** | **0.7491** | **416,248** | **+4.28%** (434,843 to 416,248) |
| (0.22, 0.50) | 0.2741 | 0.7538 | 366,374 | +15.75% |
| (0.25, 0.70) Empirical Max | 0.2812 | 0.7653 | 274,852 | +36.79% |

#### Physical Variable Sharing and Partial Non-Circularity
The dependency audit in Table 1b distinguishes direct evidence-fusion inputs from variables used in observability assessment and regime routing across three explicit dependency categories: (1) variables directly shared between evidence fusion and observability, (2) structural descriptors used in observability without directly entering global evidence fusion—although contributing to regime routing or auxiliary masks—and (3) indicators exclusive to observability that enter neither evidence fusion nor regime routing. Topographic slope ($\theta$), historical water occurrence ($f_{\mathrm{perm}}$), and coastal elevation ($h$) are shared physical predictors, while local $50\text{ m}$ DEM relief ($\Delta h_{50\mathrm{m}}$), potential-valley corridor inradius ($d_{\mathrm{valley}}$), and binary sensor-availability completeness ($D_{\mathrm{validity}}$) contribute to observability without directly entering the continuous global flood-evidence formula.

However, the absence of a direct evidence-fusion term does not establish complete statistical independence, because scene-level elevation relief ($P_{90} - P_{10}$) influences regime selection in classify_biophysical_regime(), potential-valley mask $V$ references $\theta \le 5^\circ \lor f_{\mathrm{perm}} > 0$, and coastal intertidal pre-masking uses DEM elevation and JRC occurrence on coastal tiles. Even when regime assignments are held fixed to the unrouted Global Baseline ($C = 0$, removing regime-router dependencies; Section 3.3), retaining only $G_{\mathrm{geom}} \cdot S_{\mathrm{scale}} \cdot D_{\mathrm{validity}}$ ($0.25866$ Macro AP) or strictly $G_{\mathrm{geom}} \cdot D_{\mathrm{validity}}$ ($0.26250$ Macro AP vs. $0.20437$ full / $0.20596$ random) preserves the ranking lift, yet underlying terrain morphology remains physically coupled across landforms. We therefore interpret the disjoint-component and unrouted experiments strictly as a **partial non-circularity assessment** rather than proof of complete independence between the two branches. The reference-validity mask ($M_{\mathrm{ref\text{-}valid}}$) remains separately derived from external CEMS analyst-defined boundaries and does not use model-predicted flood labels.

<!-- landscape -->
**Table 1b** Input-variable dependency audit across Evidence Fusion ($S_{\mathrm{cand}}$), Regime Routing, Continuous Observability ($O$), and Reference Validity ($M_{\mathrm{ref\text{-}valid}}$)
| Input Variable / Layer | Source Dataset | Evidence Fusion (S_cand) | Regime Router (v0.2) | Observability Index (O) | Reference Mask (M_ref-valid) | Three-Category Dependency Classification |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Backscatter σ⁰_VV, σ⁰_VH | Sentinel-1 RTC | Continuous S_SAR amplitude & change | Not used | Binary swath validity D_SAR only | Not used | Continuous value in S_cand; Cat. 3 binary availability in O |
| Reflectance B03/B08/B11 & SCL | Sentinel-2 L2A | Continuous S_opt (clear SCL 4,5,6) | Not used | Binary clear-sky flag D_opt only | Not used | Continuous reflectance in S_cand; Cat. 3 binary flag in O |
| Antecedent ERA5 P_72h, Z_rain | Open-Meteo ERA5 | Uniform tile scalar gate M_rain | Not used | Not used | Not used | Exclusive to evidence fusion S_cand (not in O or routing) |
| Local DEM slope θ (deg) | Copernicus DEM | Plausibility ramp M_terrain | Steep/flat branch fractions | Slope gate T_terrain & mask V | Not used | **Category 1:** Directly shared between fusion, routing, and O |
| Historical occurrence f_perm | JRC GSW v1.3 | Novelty gate M_novelty | Coastal/wetland/dry shares | Intertidal W_water & mask V | Not used | **Category 1:** Directly shared between fusion, routing, and O |
| DEM elevation h (m) | Copernicus DEM | Coastal M_intertidal mask only | Mean, P_10, & P_90−P_10 relief | Coastal intertidal W_water (h ≤ 2.5 m) | Not used | **Category 1:** Shared in coastal fusion, routing, and W_water |
| Local 50 m relief Δh_50m | Copernicus DEM | Not in direct fusion formula | Related via P_90−P_10 scene relief | Radar relief G_geom (1 − Δh_50m/150) | Not used | **Category 2:** In O (not direct fusion), but relief used in routing |
| Valley corridor inradius d_valley | DEM + JRC | Not in direct fusion formula | Not used in regime router | Corridor proxy S_scale (d_valley/20 m) | Not used | **Category 2:** In O (not fusion/routing); mask V uses θ and f_perm |
| Combined validity D_validity | S1 + S2 + DEM | Single-sensor fallback in S_water | Finite raster check only | Abstention gate (D_SAR ∨ D_opt) ∧ D_DEM | Not used | **Category 3:** Exclusive to O as binary abstention indicator |
| CEMS AOI & footprint polygons | Copernicus EMS | Not used (label-blind) | Not used | Not used | M_AOI ∩ M_Footprint ∩ ¬M_NotAnalysed | **External reference only:** Zero model or physical sharing |
<!-- portrait -->

The tri-state partition ($F \cup N \cup U = \Omega$) guarantees zero affirmative false positives inside $O < 0.50$, and in discrete delivery applies deterministic $2 \times 2$ morphological opening; Section 3.1 reconciles both pre-morphology ($S_{\mathrm{cand}} \ge 0.20$) and post-morphology discrete outputs explicitly.

---

### 2.6 Unified PR-AUC Estimator, Area Bias, and Spatial vs. Hierarchical Uncertainty
1. **Single Authoritative PR-AUC Estimator & Undefined-Precision Rule:** Both point metrics (Tables 2a, 3, 4a–d, 5) and all bootstrap resamples use exact stepwise Average Precision (matching a cumulative block-histogram solver verified to $1.11 \times 10^{-16}$ machine epsilon). No-skill PR-AUC equals positive-class prevalence ($\pi$). Precision is defined strictly when $TP + FP > 0$ and reported as NA whenever $TP + FP = 0$. Area Bias is defined explicitly as predicted-to-reference extent ratio $(TP + FP)/(TP + FN_{\mathrm{res}})$ (equivalent to $1 + \Delta A / A_{\mathrm{ref}}$, where $\Delta A / A_{\mathrm{ref}}$ is the relative predicted-versus-reference area difference).
2. **Explicit Separation of Pooled Skill Ratio vs. Mean Event-Level Skill Ratio:**
   $$\text{Pooled Skill Ratio } (SR_{\mathrm{pool}}) = \frac{\mathrm{AP}_{\mathrm{pool}}}{\pi_{\mathrm{pool}}}, \qquad \text{Mean Event-Level Skill Ratio } (\overline{SR}_{\mathrm{event}}) = \frac{1}{N}\sum_{i=1}^N \frac{\mathrm{AP}_i}{\pi_i}$$
   alongside direct ratio $\mathrm{AP}_{\mathrm{macro}} / \bar{\pi}$ ($3.92\times$ full, $3.24\times$ resolvable).
3. **Semivariogram-Informed Spatial Block Size & Two-Stage Hierarchical Event-Cluster Bootstrap:** Empirical Matheron semivariograms computed on exact $10.0\text{ m}$ local UTM Sentinel-1 $\Delta\sigma^0_{\mathrm{VV}}$ fields reach $88.42\%$ of sill variance at $480\text{ m}$ and cross the $90\%$ practical decorrelation threshold at $640\text{ m}$ ($90.29\%$ of sill), whereas $O$ reaches $54.26\%$ of sill at $640\text{ m}$ and exceeds $2,560\text{ m}$ due to kilometer-scale basin topography. Accordingly, $640\text{ m}$ is retained as the primary within-event block size because it matches the dynamic $\Delta\sigma^0_{\mathrm{VV}}$ decorrelation scale of flood-backscatter errors, while kilometer-scale static autocorrelation in $O$ ($>2,560\text{ m}$) is explicitly accounted for via multi-scale $1,280\text{–}2,560\text{ m}$ block sensitivity (Table 3b) and two-stage event-cluster bootstrapping (Table 3c). This motivates three nested uncertainty checks ($B=2,000$, seed 42):
   - **Within-Event & Pooled Spatial Block CIs ($640\text{ m}$ + Multi-Scale $1,280\text{–}2,560\text{ m}$):** Non-overlapping $64 \times 64$ blocks ($640\text{ m}$) intersecting $M_{\mathrm{ref\text{-}valid}}$ ($36$ blocks in EMSR286 to $576$ in EMSR348/357; $2,515$ total AOI blocks) quantify spatial sampling uncertainty within each fixed disaster tile and across pooled multi-scale blocks ($1,280\text{ m}$: $662$ blocks; $2,560\text{ m}$: $178$ blocks).
   - **Two-Stage Hierarchical Event-Cluster Bootstrap ($N=8$ Events First $\to$ Blocks Second):** To account for event-level clustering across only $N=8$ disasters, Stage 1 resamples eight events with replacement and Stage 2 resamples AOI-intersecting $640\text{ m}$ blocks within each selected event. Because $N=8$ represents a small sample of global flood basins, cluster-bootstrap CIs remain substantially wider than fixed-tile spatial CIs and cross-event inference remains limited.
   - **Leave-One-Event-Out (LOEO) Sensitivity ($N=7$ Folds):** Evaluates sensitivity of macro AP, pooled AP, and cross-event correlations when omitting each held-out event in turn.

---

## 3. Results

### 3.1 Multi-Regime Held-Out Evaluation and Temporal-Matching Sensitivity
Across all eight held-out unseen validation events ($9,727,871$ CEMS-assessed pixels inside $M_{\mathrm{AOI}} \cap M_{\mathrm{ImageFootprint}} \cap \neg M_{\mathrm{NotAnalysed}}$ out of $18,874,368$ tile pixels; $9,146,497$ unanalyzed pixels excluded under reference_invalid_excluded_pixels), unconstrained multi-modal fusion (Mode B) achieved a macro PR-AUC of $0.20298$ ($\overline{SR}_{\mathrm{event}} = 27.04\times$; direct $\mathrm{AP}_{\mathrm{macro}}/\bar{\pi} = 3.92\times$) and a concatenated pixel-pooled PR-AUC of $0.10999$ ($SR_{\mathrm{pool}} = 2.83\times$ against $\pi_{\mathrm{pool}} = 3.89\%$). Restricting evaluation to the physically resolvable domain ($O \ge 0.50$, $48.69\%$ coverage, $4,736,281$ pixels) increased macro PR-AUC by $+27.7\%$ to $0.25929$ ($\overline{SR}_{\mathrm{event}} = 13.07\times$; direct $\mathrm{AP}_{\mathrm{macro}}/\bar{\pi} = 3.24\times$, with all $8$ of $8$ held-out events exceeding random chance, range $1.79\times\text{–}75.26\times$) and increased concatenated pixel-pooled PR-AUC by $+12.1\%$ to $0.12326$ ($SR_{\mathrm{pool}} = 2.17\times$ against $\pi_{\mathrm{pool, res}} = 5.67\%$) (Table 2a, Fig. 3, Supplementary Figs. S1–S2):
- In **Ukraine Prut** (EMSR445, $\Delta t = -4.16\text{ h}$), excluding outside-AOI hillsides left $858,795$ valid pixels where AP reached $0.54279$ full ($20.44\times$ chance) and $0.56233$ resolvable ($14.22\times$; $\Delta\mathrm{AP} = +0.01954$, 95% CI $+0.0121$ to $+0.0296$; pre-morphology precision $36.36\%$, recall $96.84\%$, $F_1 = 0.5287$; post-$2 \times 2$-opening precision $42.29\%$, $F_1 = 0.5859$).
- In **Italy Tanaro** (EMSR468, $\Delta t = -17.11\text{ h}$), abstaining on $96.55\%$ steep alpine terrain ($1,776,411 / 1,839,857$ valid px) lifted AP from $0.15435$ to $0.20273$ ($\Delta\mathrm{AP} = +0.04838$, 95% CI $+0.0244$ to $+0.0797$; pre-morph precision $28.37\%$; post-morph precision $49.14\%$).
- In **India Mahanadi** (EMSR357, $\Delta t = +54.34\text{ h}$, orbit 85 ascending), excluding coastal mudflats and the missing western Sentinel-1 swath edge ($D_{\mathrm{SAR}} = 0.4823$) lifted AP from $0.12134$ to $0.18508$ ($\Delta\mathrm{AP} = +0.06374$, 95% CI $+0.0506$ to $+0.0791$; precision $18.85\%$, post-morph $21.51\%$).
- In **Colombia Cauca** (EMSR286, $\Delta t = +67.33\text{ h}$, flood-only), evaluating strictly within its $96,850$-px analyzed canyon footprint (excluding $10,581$ Not Analysed - No data pixels) lifted AP from $0.15208$ to $0.40700$ ($\Delta\mathrm{AP} = +0.25492$, 95% CI $+0.0971$ to $+0.4655$; post-morph precision $28.74\%$, recall $87.57\%$).

<!-- landscape -->
**Table 2a** Event-level ranking performance across held-out validation ($N = 8$) and development ($N = 3$) activations ($64 \times 64$ pixel / $640\text{ m}$ spatial block bootstrap, $B = 2,000$)

**Panel A: Full-domain ranking**
| Event | Δt (h) & Tier | Valid pixels | Prevalence | Prevalence 95% CI | Full AP | Full AP 95% CI | Full skill ratio |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Held-out validation pool (N = 8)** | | | | | | | |
| EMSR348 (Mozambique) | -5.62 (≤24 h) | 2,342,979 | 5.28% | 4.10% to 6.51% | 0.15990 | 0.1254 to 0.1973 | 3.03× |
| EMSR468 (Italy Tanaro) | -17.11 (≤24 h) | 1,839,857 | 0.49% | 0.30% to 0.71% | 0.15435 | 0.0734 to 0.2431 | 31.65× |
| EMSR517 (Germany Moselle) | -5.40 (≤24 h) | 837,973 | 0.07% | 0.00% to 0.18% | 0.11169 | 0.0000 to 0.3073 | 152.43× |
| EMSR464 (Vietnam) | -40.24 (≤48 h) | 595,702 | 1.69% | 1.16% to 2.27% | 0.03256 | 0.0198 to 0.0493 | 1.93× |
| EMSR357 (India Mahanadi) | +54.34 (≤72 h) | 2,359,296 | 3.85% | 3.15% to 4.63% | 0.12134 | 0.0891 to 0.1538 | 3.15× |
| EMSR445 (Ukraine Prut) | -4.16 (≤24 h) | 858,795 | 2.66% | 1.59% to 3.82% | 0.54279 | 0.4117 to 0.6578 | 20.44× |
| EMSR567 (Australia Mary)* | -109.96 (>72 h*) | 796,419 | 13.56% | 10.51% to 16.67% | 0.34912 | 0.2836 to 0.4096 | 2.57× |
| EMSR286 (Colombia Cauca) | +67.33 (≤72 h) | 96,850 | 13.82% | 5.66% to 23.13% | 0.15208 | 0.0736 to 0.2422 | 1.10× |
| **Validation Macro (Mean/Ev)†** | — | **1,215,984** | **5.18%** | — | **0.20298** | **0.1022 to 0.3236** | **27.04×** |
| **Validation Pool (Total Px)‡** | — | **9,727,871** | **3.89%** | — | **0.10999** | **0.0938 to 0.1265** | **2.83×** |
| *Development cohort (N = 3, reference only)§* | | | | | | | |
| EMSR439 (Bangladesh)§ | -4.79 (≤24 h) | 102,236 | 2.65% | 1.56% to 3.89% | 0.03797 | 0.0214 to 0.0588 | 1.43× |
| EMSR629 (Pakistan)§ | -6.32 (≤24 h) | 2,348,575 | 44.85% | 42.11% to 47.49% | 0.85381 | 0.8363 to 0.8691 | 1.90× |
| EMSR548 (Italy Catania)§ | -17.30 (≤24 h) | 2,289,086 | 0.25% | 0.11% to 0.41% | 0.01901 | 0.0045 to 0.0436 | 7.65× |
| *Development Macro (Mean/Ev)* | — | *1,579,966* | *15.92%* | — | *0.30360* | — | *3.66×* |

**Panel B: Resolvable-domain performance (O ≥ 0.50)**
| Event | Resolvable pixels | Coverage | Unresolved % (95% CI) | Resolvable AP | Resolvable AP 95% CI | AP difference | AP diff. 95% CI | Res. skill ratio |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Held-out validation pool (N = 8)** | | | | | | | | |
| EMSR348 (Mozambique) | 1,943,888 | 82.97% | 17.03%<br>(14.92% to 19.10%) | 0.16086 | 0.1242 to 0.2003 | +0.00097 | -0.0056 to +0.0058 | 3.10× |
| EMSR468 (Italy Tanaro) | 63,446 | 3.45% | 96.55%<br>(95.62% to 97.40%) | 0.20273 | 0.1049 to 0.3019 | +0.04838 | +0.0244 to +0.0797 | 3.05× |
| EMSR517 (Germany Moselle) | 306,321 | 36.55% | 63.45%<br>(60.08% to 66.72%) | 0.14028 | 0.0000 to 0.3504 | +0.02860 | +0.0000 to +0.0519 | 75.26× |
| EMSR464 (Vietnam) | 549,911 | 92.31% | 7.69%<br>(6.46% to 9.02%) | 0.03287 | 0.0198 to 0.0503 | +0.00030 | -0.0002 to +0.0010 | 1.94× |
| EMSR357 (India Mahanadi) | 892,262 | 37.82% | 62.18%<br>(59.06% to 65.57%) | 0.18508 | 0.1445 to 0.2249 | +0.06374 | +0.0506 to +0.0791 | 3.00× |
| EMSR445 (Ukraine Prut) | 539,658 | 62.84% | 37.16%<br>(34.46% to 39.94%) | 0.56233 | 0.4292 to 0.6799 | +0.01954 | +0.0121 to +0.0296 | 14.22× |
| EMSR567 (Australia Mary)* | 438,283 | 55.03% | 44.97%<br>(43.00% to 47.17%) | 0.38316 | 0.3095 to 0.4517 | +0.03404 | +0.0210 to +0.0459 | 2.19× |
| EMSR286 (Colombia Cauca) | 2,512 | 2.59% | 97.41%<br>(95.72% to 98.91%) | 0.40700 | 0.2358 to 0.6160 | +0.25492 | +0.0971 to +0.4655 | 1.79× |
| **Validation Macro (Mean/Ev)†** | **592,035** | **46.70%** | **53.30%** | **0.25929** | **0.1404 to 0.3894** | **+0.05631 (+27.7%)** | **+0.0157 to +0.1297** | **13.07×** |
| **Validation Pool (Total Px)‡** | **4,736,281** | **48.69%** | **51.31%** | **0.12326** | **0.1052 to 0.1422** | **+0.01327 (+12.1%)** | **+0.0087 to +0.0181** | **2.17×** |
| *Development cohort (N = 3, reference only)§* | | | | | | | | |
| EMSR439 (Bangladesh)§ | 92,548 | 90.52% | 9.48%<br>(5.40% to 15.37%) | 0.04186 | 0.0231 to 0.0654 | +0.00389 | -0.0028 to +0.0108 | 1.54× |
| EMSR629 (Pakistan)§ | 2,294,246 | 97.69% | 2.31%<br>(2.06% to 2.56%) | 0.85751 | 0.8401 to 0.8725 | +0.00370 | +0.0032 to +0.0043 | 1.88× |
| EMSR548 (Italy Catania)§ | 1,520,656 | 66.43% | 33.57%<br>(31.61% to 35.45%) | 0.02090 | 0.0048 to 0.0486 | +0.00188 | -0.0009 to +0.0053 | 6.28× |
| *Development Macro (Mean/Ev)* | *1,302,483* | *84.88%* | *15.12%* | *0.30676* | — | *+0.00316* | — | *3.23×* |

*Notes:* † Validation Macro 95% CIs come from two-stage hierarchical event-cluster bootstrapping ($N=8$, $B=2,000$; Table 3c); ‡ Validation Pool 95% CIs come from paired $640\text{ m}$ pooled block bootstrapping ($2,515$ AOI blocks, $B=2,000$; Table 3b); § Development activations are excluded from held-out summaries (favorable Pakistan EMSR629 is a development calibration site rather than representative held-out terrain); * EMSR567 exceeds the $72\text{ h}$ window ($\Delta t = -109.96\text{ h}$). Direct $\mathrm{AP}_{\mathrm{macro}}/\bar{\pi}$ equals $3.92\times$ (full) and $3.24\times$ (resolvable).
<!-- portrait -->

#### 3.1b Temporal-Matching and CEMS Reference-Provenance Sensitivity
Stratifying the CEMS-assessed held-out pool both by Sentinel-1-to-reference temporal offset and by official CEMS source-sensor provenance (Supplementary Table S3b) confirms consistent observability gains:
- **Primary $\le 24\text{ h}$ Cohort ($N=4$: EMSR348, EMSR468, EMSR517, EMSR445; $5,879,604$ valid px, $48.53\%$ coverage):** Mode B Macro AP climbs $0.24218$ to $0.26655$ ($+10.1\%$) and Pooled AP climbs $0.18963$ to $0.20474$ (pre-morph precision $21.10\%$, recall $57.50\%$, $272,784$ FP; post-morph precision $26.83\%$, $187,133$ FP), outperforming unconstrained S1 Otsu ($0.13683$ / $0.15433$), SAR Change ($0.19684$ / $0.18938$), and Mode A ($0.25139$ / $0.18393$).
- **Sensitivity $\le 48\text{ h}$ ($N=5$, adding EMSR464) & $\le 72\text{ h}$ ($N=7$, excluding EMSR567):** Macro AP rises $0.20026$ to $0.21981$ ($+9.8\%$) and $0.18210$ to $0.24159$ ($+32.7\%$); Pooled AP rises $0.10886$ to $0.11036$ and $0.10024$ to $0.11839$.
- **CEMS Reference-Source Provenance Subsets:** Auditing CEMS source.dbf metadata reveals four held-out events mapped exclusively with non-Sentinel commercial sensors (EMSR357 TerraSAR-X/COSMO-SkyMed, EMSR464 COSMO-SkyMed, EMSR567 RADARSAT-2, EMSR286 Pléiades) and four with Sentinel-derived CEMS products (EMSR348, EMSR468, EMSR445, plus same-minute S1 overlap in EMSR517). On strictly **non-Sentinel references ($N=4$)**, $O \ge 0.50$ lifts Macro AP by $+53.9\%$ ($0.16378$ to $0.25203$) and Pooled AP from $0.08760$ to $0.09688$; excluding EMSR464 (**non-Sentinel date-matched $N=3$: EMSR357, EMSR567, EMSR286**), Macro AP lifts by $+56.7\%$ ($0.20751$ to $0.32508$, Pooled AP $0.16019$ to $0.20130$, precision $26.21\%$). A sensitivity analysis excluding the same-pass Sentinel-1 reference event EMSR517 and the temporally mismatched reference event EMSR464 was additionally conducted ($N=6$: EMSR348, EMSR468, EMSR357, EMSR445, EMSR567, EMSR286; Macro AP $0.24660$ to $0.31686$, $+28.5\%$; Pooled AP $0.16790$ to $0.19697$; precision $23.44\%$). EMSR517 shares the Sentinel-1 acquisition used as model input, whereas EMSR464 relies on a COSMO-SkyMed reference product acquired approximately 30 days before the October 2020 Sentinel-1 model acquisition. This analysis therefore evaluates sensitivity to two distinct reference-provenance limitations rather than treating both cases as same-pass observations.

#### Tri-State Operational Confusion Matrix: Pre- vs. Post-Morphology Reconciliation (Table 2b)
To separate raw confusion counts cleanly from classification metrics and $640\text{ m}$ spatial block-bootstrap $95\%$ confidence intervals ($B = 2,000$), Table 2b presents pre-morphology resolvable confusion counts (**Panel A**) and classification performance (**Panel B**) for $S_{\mathrm{cand}} \ge 0.20 \land O \ge 0.50$, deterministic post-$2 \times 2$-opening confusion counts (**Panel C**) and classification performance (**Panel D**, removing $127,739$ [$20.7\%$] isolated false-alarm pixels while trading $9,982$ [$8.2\%$] true positives), and unresolved-domain abstention accounting (**Panel E**). Precision is defined strictly when $TP + FP > 0$ (reported as NA otherwise).

<!-- landscape -->
**Table 2b** Tri-state operational confusion matrices and classification performance inside CEMS assessed footprint $M_{\mathrm{AOI}} \cap M_{\mathrm{ImageFootprint}} \cap \neg M_{\mathrm{NotAnalysed}}$ ($9,727,871$ validated pixels; $640\text{ m}$ block-bootstrap $95\%$ CIs in parentheses underneath estimates)

**Panel A: Pre-morphology confusion matrix (resolvable domain: S_cand ≥ 0.20 and O ≥ 0.50, 4,736,281 pixels)**
| Event | Resolvable pixels | TP | FP | FN | TN |
| :--- | :--- | :--- | :--- | :--- | :--- |
| EMSR348 (Mozambique) | 1,943,888 | 51,089 | 217,216 | 49,632 | 1,625,951 |
| EMSR468 (Italy Tanaro) | 63,446 | 756 | 1,909 | 3,459 | 57,322 |
| EMSR517 (Germany Moselle) | 306,321 | 424 | 17,480 | 147 | 288,270 |
| EMSR464 (Vietnam) | 549,911 | 7,374 | 230,659 | 1,952 | 309,926 |
| EMSR357 (India Mahanadi) | 892,262 | 25,251 | 108,724 | 29,769 | 728,518 |
| EMSR445 (Ukraine Prut) | 539,658 | 20,668 | 36,179 | 675 | 482,136 |
| EMSR567 (Australia Mary) | 438,283 | 14,964 | 4,590 | 61,820 | 356,909 |
| EMSR286 (Colombia Cauca) | 2,512 | 531 | 1,381 | 40 | 560 |
| **Pre-morphology total** | **4,736,281** | **121,057** | **618,138** | **147,494** | **3,849,592** |

**Panel B: Pre-morphology classification performance (with 640 m block-bootstrap 95% CIs)**
| Event | Precision (95% CI) | Recall (95% CI) | F1 (95% CI) | IoU (95% CI) | Area bias (95% CI) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| EMSR348 (Mozambique) | 19.04%<br>(14.71% to 23.66%) | 50.72%<br>(45.23% to 55.86%) | 0.2769<br>(0.224 to 0.328) | 0.1607<br>(0.126 to 0.196) | 2.66×<br>(2.22× to 3.31×) |
| EMSR468 (Italy Tanaro) | 28.37%<br>(14.78% to 42.25%) | 17.94%<br>(10.88% to 24.61%) | 0.2198<br>(0.129 to 0.301) | 0.1234<br>(0.069 to 0.177) | 0.63×<br>(0.45× to 0.99×) |
| EMSR517 (Germany Moselle) | 2.37%<br>(0.00% to 5.91%) | 74.26%<br>(53.65% to 85.53%) | 0.0459<br>(0.006 to 0.111) | 0.0235<br>(0.000 to 0.058) | 31.36×<br>(13.18× to 253.7×) |
| EMSR464 (Vietnam) | 3.10%<br>(2.07% to 4.22%) | 79.07%<br>(72.12% to 85.04%) | 0.0596<br>(0.040 to 0.080) | 0.0307<br>(0.021 to 0.042) | 25.52×<br>(19.08× to 37.24×) |
| EMSR357 (India Mahanadi) | 18.85%<br>(14.94% to 22.42%) | 45.89%<br>(40.12% to 51.83%) | 0.2672<br>(0.221 to 0.307) | 0.1542<br>(0.124 to 0.182) | 2.44×<br>(2.02× to 3.02×) |
| EMSR445 (Ukraine Prut) | 36.36%<br>(26.05% to 45.67%) | 96.84%<br>(92.50% to 98.79%) | 0.5287<br>(0.410 to 0.622) | 0.3593<br>(0.258 to 0.452) | 2.66×<br>(2.12× to 3.72×) |
| EMSR567 (Australia Mary) | 76.53%<br>(68.44% to 82.02%) | 19.49%<br>(14.61% to 24.49%) | 0.3107<br>(0.242 to 0.375) | 0.1839<br>(0.138 to 0.231) | 0.25×<br>(0.20× to 0.31×) |
| EMSR286 (Colombia Cauca) | 27.77%<br>(9.11% to 51.72%) | 92.99%<br>(78.99% to 100.00%) | 0.4277<br>(0.164 to 0.666) | 0.2720<br>(0.089 to 0.499) | 3.35×<br>(1.78× to 10.04×) |
| **Pre-morphology pooled** | **16.38%** | **45.08%** | **0.2403** | **0.1365** | **2.75× (+175.3%)** |

**Panel C: Post-morphology confusion matrix (discrete FLOOD after 2 × 2 opening, 4,736,281 pixels)**
| Event | TP (post) | FP (post) | FN (post) | TN (post) | FP removed vs. pre-morphology |
| :--- | :--- | :--- | :--- | :--- | :--- |
| EMSR348 (Mozambique) | 47,528 | 150,466 | 53,193 | 1,692,701 | -66,750 (-30.7%) |
| EMSR468 (Italy Tanaro) | 342 | 354 | 3,873 | 58,877 | -1,555 (-81.5%) |
| EMSR517 (Germany Moselle) | 402 | 8,555 | 169 | 297,195 | -8,925 (-51.1%) |
| EMSR464 (Vietnam) | 7,156 | 216,016 | 2,170 | 324,569 | -14,643 (-6.3%) |
| EMSR357 (India Mahanadi) | 23,282 | 84,935 | 31,738 | 752,307 | -23,789 (-21.9%) |
| EMSR445 (Ukraine Prut) | 20,342 | 27,758 | 1,001 | 490,557 | -8,421 (-23.3%) |
| EMSR567 (Australia Mary) | 11,523 | 1,075 | 65,261 | 360,424 | -3,515 (-76.6%) |
| EMSR286 (Colombia Cauca) | 500 | 1,240 | 71 | 701 | -141 (-10.2%) |
| **Post-morphology total** | **111,075** | **490,399** | **157,476** | **3,977,331** | **-127,739 (-20.7%)** |

**Panel D: Post-morphology classification performance (with 640 m block-bootstrap 95% CIs)**
| Event | Precision (95% CI) | Recall (95% CI) | F1 (95% CI) | IoU (95% CI) | Area bias (95% CI) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| EMSR348 (Mozambique) | 24.00%<br>(18.69% to 29.60%) | 47.19%<br>(41.42% to 52.59%) | 0.3182<br>(0.262 to 0.372) | 0.1892<br>(0.151 to 0.229) | 1.97×<br>(1.64× to 2.43×) |
| EMSR468 (Italy Tanaro) | 49.14%<br>(21.63% to 69.66%) | 8.11%<br>(3.33% to 12.80%) | 0.1393<br>(0.058 to 0.212) | 0.0749<br>(0.030 to 0.119) | 0.17×<br>(0.11× to 0.24×) |
| EMSR517 (Germany Moselle) | 4.49%<br>(0.00% to 11.04%) | 70.40%<br>(46.35% to 83.92%) | 0.0844<br>(0.012 to 0.195) | 0.0440<br>(0.000 to 0.107) | 15.69×<br>(6.78× to 122.8×) |
| EMSR464 (Vietnam) | 3.21%<br>(2.12% to 4.38%) | 76.73%<br>(68.96% to 83.38%) | 0.0616<br>(0.041 to 0.083) | 0.0318<br>(0.021 to 0.043) | 23.93×<br>(17.87× to 35.01×) |
| EMSR357 (India Mahanadi) | 21.51%<br>(17.27% to 25.54%) | 42.32%<br>(36.24% to 48.51%) | 0.2853<br>(0.238 to 0.324) | 0.1664<br>(0.135 to 0.194) | 1.97×<br>(1.62× to 2.41×) |
| EMSR445 (Ukraine Prut) | 42.29%<br>(30.97% to 53.24%) | 95.31%<br>(90.47% to 97.74%) | 0.5859<br>(0.465 to 0.683) | 0.4143<br>(0.303 to 0.519) | 2.25×<br>(1.80× to 3.04×) |
| EMSR567 (Australia Mary) | 91.47%<br>(86.86% to 94.42%) | 15.01%<br>(10.56% to 19.51%) | 0.2578<br>(0.189 to 0.323) | 0.1480<br>(0.104 to 0.192) | 0.16×<br>(0.12× to 0.21×) |
| EMSR286 (Colombia Cauca) | 28.74%<br>(8.23% to 55.00%) | 87.57%<br>(62.48% to 94.91%) | 0.4327<br>(0.148 to 0.678) | 0.2761<br>(0.080 to 0.513) | 3.05×<br>(1.62× to 8.88×) |
| **Post-morphology pooled** | **18.47%** | **41.36%** | **0.2553** | **0.1464** | **2.24× (+124.0%)** |

**Panel E: Unresolved-domain abstention accounting (O < 0.50, 4,991,590 validated pixels)**
| Event | Unresolved pixels | Unresolved % (95% CI) | Withheld flood (FN_unres) | Withheld background (TN_unres) | Withheld flood % (95% CI) | Primary physical driver |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| EMSR348 (Mozambique) | 399,091 | 17.03%<br>(14.92% to 19.10%) | 22,921 | 376,170 | 18.54%<br>(11.34% to 26.24%) | Intertidal mudflats and partial S1 swath edge (D_SAR = 0.9203) |
| EMSR468 (Italy Tanaro) | 1,776,411 | 96.55%<br>(95.62% to 97.40%) | 4,758 | 1,771,653 | 53.03%<br>(46.07% to 62.50%) | Severe alpine radar shadow and steep relief (slope > 15 deg) |
| EMSR517 (Germany Moselle) | 531,652 | 63.45%<br>(60.08% to 66.72%) | 43 | 531,609 | 7.00%<br>(4.89% to 10.28%) | Dissected Moselle gorge slopes and narrow valley corridors |
| EMSR464 (Vietnam) | 45,791 | 7.69%<br>(6.46% to 9.02%) | 741 | 45,050 | 7.36%<br>(3.67% to 12.75%) | Upland hillslopes along western AOI boundary |
| EMSR357 (India Mahanadi) | 1,467,034 | 62.18%<br>(59.06% to 65.57%) | 35,784 | 1,431,250 | 39.41%<br>(30.91% to 49.24%) | Western S1 swath edge (D_SAR = 0.4823) and coastal tidal flats |
| EMSR445 (Ukraine Prut) | 319,137 | 37.16%<br>(34.46% to 39.94%) | 1,462 | 317,675 | 6.41%<br>(3.90% to 10.50%) | Valley hillslopes and dissected foothill relief |
| EMSR567 (Australia Mary) | 358,136 | 44.97%<br>(43.00% to 47.17%) | 31,217 | 326,919 | 28.90%<br>(25.59% to 32.80%) | Dissected ridges and narrow creek corridors inside buffered AOI |
| EMSR286 (Colombia Cauca) | 94,338 | 97.41%<br>(95.72% to 98.91%) | 12,818 | 81,520 | 95.74%<br>(91.51% to 98.66%) | Extreme canyon slopes (slope > 25 deg), layover, and shadow |
| **Validation pooled total** | **4,991,590** | **51.31%** | **109,744** | **4,881,846** | **29.01%** | **Missing swath, steep shadow, and tidal flats** |

*Notes:* Full CEMS-assessed reconciled totals equal $9,727,871$ pixels (pre-morphology $TP = 121,057$, $FP = 618,138$, $FN = 257,238$, $TN = 8,731,438$; post-morphology $TP = 111,075$, $FP = 490,399$, $FN = 267,220$, $TN = 8,859,177$; plus $9,146,497$ excluded reference-invalid pixels $= 18,874,368$ tile sum). Complete development-cohort confusion counts and CIs appear in Supplementary Table S4a.
<!-- portrait -->

![Fig. 3 Spatial diagnostic comparisons on 10 m UTM grids](../figures/figure_3_spatial_prediction_vs_reference.png)
**Fig. 3** Georeferenced five-channel real Earth observation spatial comparisons on label-blind $10.0\text{ m}$ local UTM grids ($15.36\text{ km} \times 15.36\text{ km}$): (Row 1) EMSR629 Pakistan Indus alluvial mega-flood (EPSG:32642); (Row 2) EMSR468 Italy Tanaro alpine gorge (EPSG:32632); (Row 3) EMSR567 Australia Mary River basin (EPSG:32756). Columns: (a) Sentinel-1 $\Delta\sigma^0_{\mathrm{VV}}$ (dB); (b) Continuous Observability Index $O$; (c) Tri-state output (FLOOD cyan, NO_FLOOD slate gray, UNRESOLVED orange); (d) CEMS Rapid Mapping vector flood boundaries (red) within the assessed footprint (teal dashed boundary; excluded unanalyzed areas shaded light gray)

---

### 3.2 Observability-Bin Reliability Audit and Spatial Block-Size Sensitivity ($9,727,871$ Valid Pixels)
Pooling all $9,727,871$ CEMS-assessed pixels across the eight held-out tiles into five observability tiers and resampling across all $2,515$ AOI-intersecting $64 \times 64$ blocks ($640\text{ m} \times 640\text{ m}$, $B = 2,000$) quantifies bin-level precision, PR-AUC, and calibration (Table 3, Fig. 4; full 40-row Event × Observability-bin confusion counts in Supplementary Table S4d):

<!-- landscape -->
**Table 3** Eight-event CEMS-assessed observability-bin reliability audit ($9,727,871$ pixels across $2,515$ pooled $640\text{ m}$ blocks; $B = 2,000$)
| Observability bin (O) | Valid pixels | Share | Ref. flood (π_i) | TP | FP | Precision (95% CI) | Recall | PR-AUC (95% CI) | Norm. skill | BS_raw / BS_cal | BSS_cal |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Bin 1: 0.00 to <0.20 | 3,603,239 | 37.0% | 53,059 (1.47%) | 11 | 271 | 3.90%<br>(1.25% to 7.39%) | 0.02% | 0.0171<br>(0.0137 to 0.0209) | 1.16× | 0.0147 / 0.0145 | -0.0024 |
| Bin 2: 0.20 to <0.40 | 968,027 | 10.0% | 46,078 (4.76%) | 6,417 | 33,001 | 16.28%<br>(12.89% to 19.77%) | 13.93% | 0.1420<br>(0.1087 to 0.1779) | 2.98× | 0.0439 / 0.0434 | +0.0427 |
| Bin 3: 0.40 to <0.60 | 968,086 | 10.0% | 25,091 (2.59%) | 6,319 | 28,409 | 18.20%<br>(13.81% to 22.33%) | 25.18% | 0.1066<br>(0.0782 to 0.1344) | 4.11× | 0.0259 / 0.0254 | -0.0069 |
| Bin 4: 0.60 to <0.80 | 728,646 | 7.5% | 24,477 (3.36%) | 4,923 | 36,320 | 11.94%<br>(8.76% to 15.40%) | 20.11% | 0.0750<br>(0.0554 to 0.0980) | 2.23× | 0.0365 / 0.0394 | -0.2144 |
| Bin 5: 0.80 to 1.00 | 3,459,873 | 35.6% | 229,590 (6.64%) | 112,633 | 564,316 | 16.64%<br>(14.24% to 19.39%) | 49.06% | 0.1304<br>(0.1114 to 0.1531) | 1.96× | 0.0873 / 0.1225 | -0.9777 |
<!-- portrait -->

![Fig. 4 Observability-bin reliability audit](../figures/figure_4_observability_calibration.png)
**Fig. 4** Complete observability-bin reliability audit across 9,727,871 CEMS-assessed pixels (2,515 pooled 64 × 64 blocks across all eight held-out events; B = 2,000). Precision rises from 3.90% in Bin 1 (282 raw detections total) to 11.94–18.20% across Bins 2–5, while PR-AUC rises from near-chance 0.0171 (1.16×) in Bin 1 to 0.0750–0.1420 across Bins 2–5

Key empirical takeaways from Table 3 and the comprehensive statistical audit (Tables 3b–3c):
1. **Bottom-Tier Blind-Spot Isolation:** In Bin 1 (O < 0.20, 37.0% of valid pixels), only 282 raw detections occur across 3.60M pixels (11 TP, precision 3.90%, PR-AUC 0.0171, 1.16× chance—near random noise). Moving into O ≥ 0.20 restores signal separation, with precision reaching 11.94–18.20% and PR-AUC reaching 0.0750–0.1420 across Bins 2–5.
2. **Non-Monotonicity, Event-Cluster Bootstrap, and Individual Within-Event Correlations (Table 3c):** Across Bins 1–5 (df = 3), precision yields Pearson r = 0.5770 (p = 0.3084) and Spearman ρ = 0.5000 (p = 0.3910), while PR-AUC yields r = 0.5031 (p = 0.3875) and ρ = 0.3000 (p = 0.6238). At event scale (N = 8), Fisher-z and bootstrap CIs span wide intervals across zero for both Full AP (r = +0.092, 95% CI −0.655 to +0.748; ρ = +0.071, 95% CI −0.667 to +0.739) and Resolvable AP (r = −0.255, 95% CI −0.814 to +0.548; ρ = −0.381, 95% CI −0.856 to +0.443). Computing 640 m block correlations separately for all eight events reveals positive within-tile association strictly in heterogeneous relief or partial-swath tiles (EMSR357 r = +0.426, EMSR286 r = +0.486, EMSR468 r = +0.356, EMSR567 r = +0.202), null trends in flat floodplains (EMSR348, EMSR445, EMSR464), and degenerate sampling in EMSR517 (3 mixed flood blocks). Critically, under **two-stage hierarchical event-cluster bootstrapping** (resampling N = 8 events first and 640 m blocks second, B = 2,000), **Macro ΔAP stays strictly positive** (+0.0157 to +0.1297, P>0 = 1.000; LOEO gain +13.29% to +39.86%), whereas **Pooled ΔAP widens across zero** (−0.0027 to +0.0819, P>0 = 0.9235), demonstrating directly that cross-event inference remains limited by N = 8 event clustering. Re-binning into tertiles, quartiles, and deciles confirms non-monotonic skill peaking in moderate-observability plains (Supplementary Table S4b).
3. **Raw vs. Isotonic Probability Calibration:** Across all 9,727,871 held-out pixels, the raw candidate Brier score was BS_raw = 0.0462 (BSS_raw = −0.2362), whereas development-fitted isotonic calibration yielded BS_cal = 0.0588 (BSS_cal = −0.5724), degrading in Bin 5 due to prevalence shift (44.85% development vs. 3.89% held-out). Consequently, scores act strictly as ordinal evidence rather than calibrated probabilities.
4. **Spatial Block-Size Sensitivity (640 m to 2,560 m, Table 3b):** Because empirical semivariograms of O exceed 2,560 m, we repeated fixed-event pooled block resampling at 1,280 m (662 blocks) and 2,560 m (178 blocks). Fixed-event pooled ΔAP CIs remain strictly positive at all three spatial scales (Table 3b), though cluster-level CIs (Table 3c) provide the conservative bound for generalizing across unseen disaster campaigns.

<!-- landscape -->
**Table 3b** Fixed-event spatial block-size sensitivity across $640\text{ m}$, $1,280\text{ m}$, and $2,560\text{ m}$ scales ($B = 2,000$ paired resamples)
| Block scale | AOI blocks | Pooled Full AP 95% CI | Pooled Res. AP 95% CI | Pooled ΔAP 95% CI | Bin 5 PR-AUC 95% CI | Bin 5 Precision 95% CI | Within-tile r (95% CI) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 640 m (64 × 64 px) | 2,515 | 0.0938 to 0.1265 | 0.1052 to 0.1422 | **+0.0087 to +0.0181** | 0.1114 to 0.1531 | 14.24% to 19.39% | +0.189 (-0.331 to +0.713) |
| 1,280 m (128 × 128 px) | 662 | 0.0853 to 0.1398 | 0.0963 to 0.1570 | **+0.0068 to +0.0209** | 0.0990 to 0.1642 | 12.67% to 20.74% | +0.171 (-0.511 to +0.747) |
| 2,560 m (256 × 256 px) | 178 | 0.0743 to 0.1568 | 0.0844 to 0.1753 | **+0.0035 to +0.0254** | 0.0880 to 0.1824 | 11.21% to 22.87% | +0.267 (-0.571 to +0.881) |

**Table 3c** Statistical support summary: cross-event correlations ($N=8$), individual within-event $640\text{ m}$ block correlations, two-stage hierarchical event-cluster bootstrap ($B=2,000$), and LOEO range ($N=7$)
| Analysis level / Event | Sample scope | Pearson r (95% CI) | Spearman ρ (95% CI) | Hierarchical cluster / LOEO summary |
| :--- | :--- | :--- | :--- | :--- |
| Cross-event (O_mean vs. Full AP) | N = 8 events | +0.092 (−0.655 to +0.748, p = 0.829) | +0.071 (−0.667 to +0.739, p = 0.867) | Bootstrap r CI: −0.491 to +0.949; null cross-event linear trend |
| Cross-event (O_mean vs. Res. AP) | N = 8 events | −0.255 (−0.814 to +0.548, p = 0.542) | −0.381 (−0.856 to +0.443, p = 0.352) | Bootstrap ρ CI: −0.852 to +0.340; LOEO ρ: −0.643 to −0.071 |
| **Two-stage cluster bootstrap** | N = 8 events → 640 m blocks | — | — | Macro ΔAP: +0.0157 to +0.1297 (P>0 = 1.00); Pooled ΔAP: −0.0027 to +0.0819 (P>0 = 0.924) |
| **Leave-one-event-out range** | 8 folds (N = 7 kept) | — | — | Macro gain: +13.29% to +39.86%; Pooled gain: +3.52% to +22.10% |
| EMSR348 within-event | 576 AOI (133 mixed blocks) | −0.037 (−0.220 to +0.159) | +0.080 (−0.091 to +0.257) | Null linear block trend inside flat delta |
| EMSR468 within-event | 459 AOI (54 mixed blocks) | +0.356 (+0.097 to +0.611) | +0.246 (−0.034 to +0.497) | Positive within-tile relief effect (r_Brier = +0.633) |
| EMSR517 within-event | 245 AOI (3 mixed blocks) | −0.965 (−1.000 to +1.000) | −0.500 (−1.000 to +1.000) | Uninformative (only 3 mixed flood blocks) |
| EMSR464 within-event | 173 AOI (66 mixed blocks) | −0.110 (−0.361 to +0.125) | −0.143 (−0.389 to +0.110) | Null within-tile slope trend on flat coastal plain |
| EMSR357 within-event | 576 AOI (220 mixed blocks) | +0.426 (+0.321 to +0.524) | +0.399 (+0.269 to +0.518) | Positive within-tile swath-edge separation (p < 1e-9) |
| EMSR445 within-event | 226 AOI (42 mixed blocks) | −0.072 (−0.408 to +0.273) | −0.040 (−0.386 to +0.315) | Null within-tile correlation inside floodplain valley |
| EMSR567 within-event | 224 AOI (94 mixed blocks) | +0.202 (+0.000 to +0.378) | +0.174 (−0.042 to +0.377) | Weakly positive within-tile separation (r_Brier = +0.314) |
| EMSR286 within-event | 36 AOI (18 mixed blocks) | +0.486 (+0.157 to +0.855) | +0.472 (+0.029 to +0.768) | Positive canyon-wall vs. channel separation |
<!-- portrait -->

---

### 3.3 Unified Baselines, Matched-Coverage Controls, Fusion Formulations, and Partial Non-Circularity Tests
Evaluated identically with unified Average Precision strictly inside the $9,727,871$ CEMS-assessed held-out pixels (Tables 4a–4e, Figs. 5–6):

<!-- landscape -->
**Table 4a** Five-channel real-EO baselines ($9,727,871$ CEMS-assessed held-out pixels; unified exact Average Precision)
| Baseline / Configuration | Coverage | Prevalence (π_pool) | Macro PR-AUC | Pooled PR-AUC | Pooled skill (SR_pool) | Mean event skill | False positive pixels | Area bias | Physical behavior |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Single-channel SAR Otsu (S1) | 100.0% | 3.89% | 0.17921 | 0.14109 | 3.63× | 4.39× | 2,803,199 | 8.13× | Highest FP burden (8.80% prec., 71.50% rec.) |
| SAR amplitude change (Δσ⁰) | 100.0% | 3.89% | 0.23521 | 0.14891 | 3.83× | 17.88× | 1,325,936 | 4.02× | Dual-pol change cuts clutter (12.89% prec., 51.87% rec.) |
| Additive linear blend (Mode A) | 100.0% | 3.89% | 0.26453 | 0.09697 | 2.49× | 27.56× | 7,976,907 | 21.99× | Static terms flood uplands (82.0% domain FP, 4.13% prec.) |
| Unconstrained Mode B (O ≥ 0) | 100.0% | 3.89% | 0.20298 | 0.10999 | 2.83× | 27.04× | 662,317 | 2.10× | Multiplicative gating cuts FPs −91.7% vs. Mode A |
| **Mode B + Observability (O ≥ 0.50)** | **48.69%** | **5.67%** | **0.25929** | **0.12326** | **2.17×** | **13.07×** | **618,138 (pre)**<br>**490,399 (post)** | **2.75× (pre)**<br>**2.24× (post)** | **+27.7% Macro AP gain & lowest FPs (16.38% / 18.47% prec.)** |

**Table 4b** Matched-coverage single-factor, cloud/confidence, and Otsu controls ($48.69\%$ valid coverage; $4,736,281$ retained pixels)
| Control method | Macro AP | Pooled AP | SR_pool | Mean event SR | Precision | Recall | FP pixels | Area bias | Key trade-off |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Candidate + Random retention | 0.20766 | 0.10811 | 2.32× | 29.91× | 14.74% | 38.65% | 493,884 | 2.62× | Unselective baseline (0.20766 macro, 0.10811 pooled) |
| Candidate + Cloud-coverage control | 0.19420 | 0.11012 | 2.34× | 32.66× | 15.09% | 39.25% | 491,236 | 2.60× | Clear S2 priority drops cloudy SAR flood cores & hills alike |
| Candidate + Model confidence (abs(S − 0.20)) | 0.30804 | 0.09385 | 2.69× | 38.42× | 15.59% | 44.06% | 394,259 | 2.83× | Collapses Pooled AP to 0.09385 by pruning marginal floods |
| Candidate + Geometric relief (G_geom) | 0.25757 | 0.12782 | 1.95× | 10.87× | 17.16% | 38.68% | 579,143 | 2.25× | Strong terrain-shadow ranking isolation |
| Candidate + Slope filter (T_terrain) | 0.25821 | 0.12736 | 1.98× | 11.06× | 17.11% | 38.92% | 575,304 | 2.27× | Removes steep hillsides; preserves recall on flats |
| Candidate + Low-lying intermittent/intertidal water (W_water) | 0.20278 | 0.10056 | 2.25× | 22.03× | 14.43% | 39.29% | 493,729 | 2.72× | Excludes low-lying intertidal flats (h ≤ 2.5 m, 0.10 ≤ f_perm < 0.70); keeps ridges |
| Candidate + Permanent-water baseline (1 − f_perm) | 0.17250 | 0.07682 | 2.21× | 21.74× | 11.50% | 36.83% | 466,824 | 3.20× | Standalone JRC GSW baseline; retains dry uplands while dropping river margins |
| Candidate + Corridor inradius (S_scale) | 0.21658 | 0.11216 | 2.12× | 22.97× | 15.13% | 35.86% | 503,252 | 2.37× | Excludes narrow corridor margins |
| Candidate + Validity mask (D_validity) | 0.20956 | 0.11741 | 2.91× | 27.08× | 16.44% | 37.91% | 662,317 | 2.31× | Drops blank swath edges without slope gating |
| Candidate + Score Top-k ranking | 0.26824 | 0.13034 | 2.08× | 11.21× | 16.44% | 43.86% | 662,317 | 2.67× | Retains 100% of FPs (662,317 px, zero suppression) |
| Otsu Score Top-k retention | 0.21596 | 0.16904 | 2.69× | 2.77× | 11.45% | 86.45% | 1,988,284 | 7.55× | High pooled AP & recall, 3.22× more FPs |
| Otsu + Observability mask (O ≥ 0.50) | 0.18464 | 0.17041 | 3.01× | 3.27× | 12.60% | 78.70% | 1,466,639 | 6.25× | Weak Macro AP (0.18464), 2.37× more FPs |
| **Full observability engine (O ≥ 0.50)** | **0.25929** | **0.12326** | **2.17×** | **13.07×** | **16.38%** | **45.08%** | **618,138** | **2.75×** | **Simultaneous +27.7% Macro / +12.1% Pool gain & FP cut** |

*Note on Table 4b:* Planetary Computer sentinel-1-rtc STAC assets do not distribute per-pixel layover/shadow masks; accordingly, G_geom (50 m relief) and T_terrain (DEM slope) serve as DEM-derived proxies for SAR geometry rather than direct layover/shadow measurements. W_water tests the low-lying intermittent/intertidal water penalty (h ≤ 2.5 m, 0.10 ≤ f_perm < 0.70), whereas (1 − f_perm) provides a standalone JRC GSW permanent-water baseline.

**Table 4c** Leave-one-component-out (LOCO) and partial non-circularity observability ablations at matched $48.69\%$ valid coverage ($4,736,281$ pixels)
| Configuration | Score branch & retained O components | Macro AP | Pooled AP | SR_pool | Mean event SR | FP pixels | Effect relative to full / random baseline |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **O_full (Full Engine)** | Routed S_cand; S · W · G · T · D ≥ 0.50 | **0.25929** | **0.12326** | 2.17× | 13.07× | **618,138** | Reference (0.0% FP change) |
| O_no-scale | Routed S_cand; W · G · T · D (drop inradius) | 0.25954 | 0.12434 | 2.15× | 11.16× | 623,497 | +0.9% FP inflation |
| O_no-water | Routed S_cand; S · G · T · D (drop water) | 0.26011 | 0.12791 | 2.08× | 13.00× | 622,672 | +0.7% FP inflation |
| O_no-geom | Routed S_cand; S · W · T · D (drop relief) | 0.25909 | 0.12327 | 2.18× | 13.12× | 618,063 | 0.0% FP change |
| O_no-slope | Routed S_cand; S · W · G · D (drop slope) | 0.25555 | 0.12318 | 2.18× | 14.12× | 613,874 | −0.7% FP (−0.00374 Macro AP drop) |
| O_no-validity | Routed S_cand; S · W · G · T (drop validity) | 0.25731 | 0.12047 | 2.06× | 12.99× | 571,275 | −7.6% FP (−0.00198 Macro AP drop) |
| O_exclusive (Routed S_cand) | Routed S_cand; G_geom · S_scale · D_validity | 0.25634 | 0.12781 | 2.08× | 14.06× | 619,061 | +0.04868 Macro AP over routed random (0.20766) |
| Unrouted Global (C = 0) + O_exclusive | Fixed Global S_global (C = 0); G · S · D | 0.25866 | 0.13339 | — | — | 666,487 | +0.05270 over C=0 random (0.20596; full 0.20437) |
| Unrouted Global (C = 0) + O_strict | Fixed Global S_global (C = 0); G_geom · D_validity | 0.26250 | 0.13430 | — | — | 671,619 | Removes regime router & S_scale valley mask V |
| O_random | Routed S_cand; uniform 48.69% random retention | 0.20766 | 0.10811 | 2.32× | 29.91× | 493,884 | Collapses −0.05163 Macro AP vs. O_full |

**Table 4d** Evidence-fusion formulation sensitivity on $9,727,871$ held-out pixels (soft-AND Mode B vs. additive, geometric-mean, and minimum T-norm variants)
| Fusion formulation | Cutoff T_det | Macro PR-AUC | Pooled PR-AUC | Precision | Recall | F1 | False positives | Area bias |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Additive linear blending (Mode A) | 0.20 | 0.26453 | 0.09697 | 4.13% | 90.78% | 0.0790 | 7,976,907 | 21.99× |
| Unweighted geometric mean (S_cand^(1/4)) | 0.20 | 0.20561 | 0.11452 | 8.58% | 74.02% | 0.1538 | 2,982,845 | 8.63× |
| Unweighted geometric mean (rescaled) | 0.6687 (0.20^(1/4)) | 0.20561 | 0.11452 | 17.81% | 40.54% | 0.2474 | 707,770 | 2.28× |
| Weighted geometric mean (0.6/0.2/0.1/0.1) | 0.20 | 0.20296 | 0.11952 | 11.42% | 59.48% | 0.1917 | 1,744,466 | 5.21× |
| Minimum (Gödel) T-norm | 0.20 | 0.20153 | 0.12088 | 16.94% | 47.20% | 0.2493 | 875,695 | 2.79× |
| **Multiplicative gating (Mode B, O ≥ 0)** | 0.20 | 0.20298 | 0.10999 | 16.44% | 34.44% | 0.2226 | **662,317** | **2.10×** |
| **Multiplicative gating + O ≥ 0.50** | 0.20 | **0.25929** | **0.12326** | 16.38% | 45.08% | 0.2403 | **618,138** | 2.75× |

**Table 4e** Score-stratified conditional circularity control across predicted positives ($S_{\mathrm{cand}} \ge 0.20$, $N = 792,620$ pixels across $32$ Event × Candidate-score strata)

**Panel A: Pooled 2 × 2 contingency counts across candidate-score strata (aggregated from 32 Event × Score tables)**
| Candidate-score stratum (S_cand) | Resolvable flood (a_i) | Resolvable background (b_i) | Resolvable precision | Unresolvable flood (c_i) | Unresolvable background (d_i) | Unresolvable precision |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 0.20 to <0.30 | 38,728 | 205,284 | 15.87% | 4,637 | 30,151 | 13.33% |
| 0.30 to <0.45 | 40,875 | 173,495 | 19.07% | 3,583 | 10,162 | 26.07% |
| 0.45 to <0.65 | 33,593 | 115,712 | 22.50% | 901 | 2,925 | 23.55% |
| 0.65 to 1.00 | 7,861 | 123,647 | 5.98% | 125 | 941 | 11.73% |
| **All predicted positives (≥0.20)** | **121,057** | **618,138** | **16.38%** | **9,246** | **44,179** | **17.31%** |

**Panel B: Event × candidate-score Mantel–Haenszel common odds ratio and significance tests**
| Statistic | Result |
| :--- | :--- |
| Unadjusted marginal odds ratio (pooled 2 × 2 across all events) | 0.9358 (resolvable precision 16.38% vs. unresolvable 17.31%; confounded by cross-event composition) |
| Event-stratified Mantel–Haenszel odds ratio (8 event strata) | 2.2971 |
| Adjusted Mantel–Haenszel common odds ratio (OR_MH, 32 Event × Score strata) | **1.9693** (1.969 at 3 d.p.; Σ a_i d_i / n_i = 6,558.89, Σ b_i c_i / n_i = 3,330.59; Table S4c) |
| Analytical 95% CI (Robins–Breslow–Greenland) | 1.9093 to 2.0311 |
| Spatial 640 m block-bootstrap 95% CI (B = 2,000) | 1.4890 to 2.5449 (two-sided bootstrap p < 0.001) |
| Two-stage hierarchical event-cluster 95% CI (B = 2,000) | 1.0815 to 3.6455 |
| Cochran–Mantel–Haenszel statistic & p-value (df = 1) | χ²_CMH = 1,879.42 (continuity-corrected; uncorrected 1,880.01), p < 1e-99 |
| Sample size & informative strata | 792,620 predicted-positive pixels across 8 events; 32 of 32 non-empty informative Event × Candidate-score strata (Supplementary Table S4c) |

**Panel C: Event-level partial correlation between observability O and binary false-positive outcome controlling for candidate score**
| Event | Detection blocks (mixed blocks) | Predicted-positive pixels | Partial correlation r_part | Block-cluster 95% CI | Raw p | BH-adjusted q | Inferential interpretation |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| EMSR348 (Mozambique) | 539 (131 mixed) | 287,391 | -0.1290 | -0.1658 to -0.0889 | 1.33e-10 | 5.31e-10 | Significant negative O–FP association (q < 0.05) |
| EMSR468 (Italy Tanaro) | 282 (30 mixed) | 4,145 | +0.0403 | -0.0756 to +0.1268 | 0.4331 | 0.5644 | Null conditional association (q ≥ 0.05) |
| EMSR517 (Germany Moselle) | 229 (3 mixed) | 23,986 | -0.1024 | -0.1455 to -0.0390 | 0.0006 | 0.0013 | Excluded from inference (only 3 mixed blocks) |
| EMSR464 (Vietnam) | 172 (67 mixed) | 242,873 | +0.0068 | -0.0106 to +0.0284 | 0.4938 | 0.5644 | Null conditional association (q ≥ 0.05) |
| EMSR357 (India Mahanadi) | 291 (92 mixed) | 142,144 | -0.1367 | -0.1579 to -0.1162 | 1.64e-37 | 1.31e-36 | Significant negative O–FP association (q < 0.05) |
| EMSR445 (Ukraine Prut) | 219 (41 mixed) | 61,984 | -0.0761 | -0.1386 to -0.0101 | 0.0220 | 0.0353 | Significant negative O–FP association (q < 0.05) |
| EMSR567 (Australia Mary) | 207 (75 mixed) | 27,958 | -0.1331 | -0.1809 to -0.0763 | 8.01e-07 | 2.13e-06 | Significant negative O–FP association (q < 0.05) |
| EMSR286 (Colombia Cauca) | 12 (8 mixed) | 2,139 | +0.0230 | -0.1270 to +0.2571 | 0.8040 | 0.8040 | Null conditional association (q ≥ 0.05) |

*Notes:* In Panel B, OR_MH = (Σ_i a_i d_i / n_i) / (Σ_i b_i c_i / n_i) = 6,558.89 / 3,330.59 = 1.9693 is computed strictly across all 32 disjoint Event × Candidate-score strata (reported individually in Supplementary Table S4c and archived in results/flood_v1.0/table_4e_32_strata_2x2.csv) rather than pooling across events; OR_MH > 1 indicates higher odds that a predicted candidate corresponds to CEMS reference flood inside O ≥ 0.50 conditional on event and score stratum. In Panel C, binary false-positive outcome FP = I(ref = 0 | S_cand ≥ 0.20) is conditioned on (S_cand, S_cand²) via quadratic binomial logistic regression (probability-scale residuals) and continuous O via quadratic OLS, refitted inside each 640 m spatial block-cluster bootstrap replicate (B = 2,000), with Benjamini–Hochberg (BH) false-discovery-rate adjustment across all eight events. EMSR517 contains only 3 mixed flood-containing detection blocks out of 229 and is excluded from inferential claims.
<!-- portrait -->

**Reconciling Marginal vs. Stratified Odds Ratios (Event-Composition / Simpson-Type Reversal):** In Table 4e Panel A, unadjusted marginal pooling across all eight events yields slightly lower precision in the resolvable domain (16.38%, 121,057 / 739,195 px) than in the unresolvable domain (17.31%, 9,246 / 53,425 px; marginal unadjusted OR = 0.9358), whereas the Event × Candidate-score Mantel–Haenszel common odds ratio exceeds unity (OR_MH = 1.9693; Table S4c). This sign reversal is a classic cross-event composition (Simpson-type) effect driven by uneven allocation of predicted positives across events with sharply different baseline flood prevalences: temporally mismatched, low-precision Vietnam EMSR464 (3.10% resolvable vs. 3.43% unresolvable precision) contributes 32.2% (238,033 / 739,195 px) of all resolvable detections—including 90.3% (116,658 / 131,508 px) of the top 0.65 to 1.00 resolvable score stratum—but only 9.1% (4,840 / 53,425 px) of unresolvable detections. Conversely, high-prevalence Australia EMSR567, where resolvable precision exceeds unresolvable precision by +10.80 percentage points (76.53% [14,964 / 19,554] vs. 65.73% [5,524 / 8,404], within-event OR = 1.700), contributes 59.7% (5,524 / 9,246 px) of all unresolvable true-flood pixels while representing only 2.6% of resolvable detections. Within individual activations, resolvable precision exceeds unresolvable precision in five of the eight held-out events (EMSR348: 19.04% vs. 10.06%, OR = 2.103; EMSR517: 2.37% vs. 0.20%, OR = 12.270; EMSR357: 18.85% vs. 1.59%, OR = 14.362; EMSR445: 36.36% vs. 17.81%, OR = 2.636; EMSR567: 76.53% vs. 65.73%, OR = 1.700). Stratifying by event alone reverses the pooled odds ratio from 0.9358 to 2.2971, and stratifying jointly by Event and Candidate-score tier across all 32 strata (Supplementary Table S4c) yields OR_MH = 1.9693.

![Fig. 5 Risk-coverage curves across held-out pool](../figures/figure_5_risk_coverage_curves.png)
**Fig. 5** Risk-coverage curves across the CEMS-assessed held-out pool ($9,727,871$ pixels): (a) macro PR-AUC and concatenated pixel-pooled PR-AUC vs. domain coverage fraction; (b) false positive area reduction (%) vs. coverage. The operating point ($O \ge 0.50$, $48.69\%$ coverage) yields $0.25929$ Macro AP ($+27.7\%$), $0.12326$ Pooled AP ($+12.1\%$), and $6.7\%$ additional pre-morphology FP reduction ($662,317$ to $618,138$ px; $490,399$ px post-$2 \times 2$ opening) beyond unconstrained Mode B

![Fig. 6 Chronological cohort comparison and LOCO ablation](../figures/figure_6_temporal_shift_and_ablation.png)
**Fig. 6** (a) Chronological cross-event cohort comparison (Table 5) across Modern (2020–2022, $N=5$) and Historical (2018–2019, $N=3$) campaigns; (b) matched-coverage ($48.69\%$) leave-one-component-out component ablation (Table 4c)

---

### 3.4 Chronological Cross-Event Cohort Comparison (2018–2022)
<!-- landscape -->
**Table 5** Chronological cross-event cohort comparison ($9,727,871$ CEMS-assessed held-out pixels)
| Cohort & activations | Events (N) | Full pool prev. | Full AP (Macro / Pool) | Full skill (MeanEv / Pool) | Res. pool prev. | Res. AP (Macro / Pool) | Res. skill (MeanEv / Pool) | Macro gain |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Modern (2020–2022): 445, 464, 468, 517, 567 | 5 | 3.05% | 0.23810 / 0.08695 | 41.80× / 2.85× | 5.91% | 0.26427 / 0.09231 | 19.33× / 1.56× | +11.0% |
| Historical (2018–2019): 286, 348, 357 | 3 | 4.75% | 0.14444 / 0.13774 | 2.43× / 2.90× | 5.51% | 0.25098 / 0.16636 | 2.63× / 3.02× | +73.8% |
| **Full held-out cohort** | **8** | **3.89%** | **0.20298 / 0.10999** | **27.04× / 2.83×** | **5.67%** | **0.25929 / 0.12326** | **13.07× / 2.17×** | **+27.7%** |
<!-- portrait -->

Both chronological cohorts gain simultaneously in Macro AP ($+11.0\%$ Modern, $+73.8\%$ Historical) and Pooled AP ($0.08695$ to $0.09231$ Modern, $0.13774$ to $0.16636$ Historical) under $O \ge 0.50$.

---

### 3.5 Software-Level Execution Telemetry vs. Unseen Multi-Epoch Stress Test (EMSR446)
The present study evaluates single-epoch inundation mapping feasibility alongside both software-level execution reliability and an unseen 36-day multi-epoch external stress test (Table 6). Deterministic replay and fault-injection suites (operational_replay_results.json, alert_reliability_results.json, fault_injection_results.json) verify pipeline execution behavior: $3/3$ historical Pakistan (EMSR629) replay epochs ($512 \times 512$ tiles) completed in $67.4\text{ s}$ mean per-scene compute latency excluding STAC I/O, $6/6$ synthetic alert-lifecycle state transitions passed with $0.0\%$ internal hysteresis duplicates ($0.051\text{ ms}$), and $7/7$ injected telemetry corruptions transitioned deterministically to DATA_BLACKOUT_HOLD. An object-level multi-epoch tracker (tracker v2.0.0; IoU ≥ 0.20, IoS ≥ 0.50, maximum centroid distance 2,000 m, resolution after 2 epochs, reappearance window 3 epochs) also passed $7/7$ synthetic trajectory-lifecycle and topology scenarios (Supplementary Table S7 Panel A).

#### Unseen Multi-Epoch Evaluation on Slow-Draining Floodplains (EMSR446 Uganda, 36 Days)
To test multi-epoch tracking without cohort leakage or manual digitization bias, we evaluated the frozen v2.3.1-publication pipeline and tracker v2.0.0 zero-shot against three sequential, non-Sentinel-1 Copernicus EMS products on Lake Kyoga, Uganda (EMSR446 AOI01: DEL_MONIT01 2020-07-27 SPOT-6/7 6.0 m, DEL_MONIT02 2020-08-08 Sentinel-2 10.0 m, DEL_MONIT07 2020-09-01 Sentinel-2 10.0 m), paired within $|\Delta t| \le 19.5\text{ h}$ to three same-orbit Sentinel-1B passes (Relative Orbit 50 descending: 2020-07-27 03:27Z, 2020-08-08 03:27Z, 2020-09-01 03:27Z) on a label-blind $15.36\text{ km} \times 15.36\text{ km}$ EPSG:32636 grid centered on the common areaOfInterestA centroid (484360, 146950). The terrain router assigned EMSR446 AOI01 to INLAND_RIVERINE_MEGA ($C = 0.946$; $w_{\mathrm{SAR}} = 0.40$, $w_{\mathrm{opt}} = 0.25$) because surrounding dry-land flatness exceeded the 0.65 threshold prior to the WETLAND_SEASONAL branch. Resolvable coverage remained $86.7\%\text{–}90.5\%$ across $1,811,044$ CEMS-assessed pixels per epoch ($8.62\%\text{–}13.52\%$ flood prevalence). Because Lake Kyoga flooding began in September 2019, the standard rolling 12-day baseline was already flooded ($\Delta\sigma^0 \approx 0\text{ dB}$), suppressing per-epoch precision ($9.47\%\text{–}20.67\%$) and recall ($4.46\%\text{–}6.76\%$). Switching to a fixed dry-season pre-flood Orbit 50 baseline (2019-05-10T03:27Z) roughly doubled pixel precision ($18.96\%\text{–}38.85\%$ fused; $19.44\%\text{–}37.90\%$ SAR-only, confirming no Epoch 2 Sentinel-2 circularity, with Epoch 3's +4.5 h S2 scene excluded by the causal cutoff), yet recall remained low ($7.45\%\text{–}10.26\%$) over emergent wetland vegetation. Consequently, large reference flood bodies underwent severe spatial polygon fragmentation into $74\text{–}218$ small predicted patches under rolling 12-day baselines ($203, 75, 110$ fused; $218, 74, 142$ SAR-only) and $126\text{–}183$ patches under dry-season 2019 baselines ($177, 178, 128$ fused; $183, 183, 126$ SAR-only) versus $9, 15, 28$ CEMS reference objects, causing object-level tracking to collapse (track precision $0.00\%\text{–}0.53\%$, track recall $3.33\%\text{–}13.33\%$, IDF1 $0.0041\text{–}0.0150$, false-track rate $99.47\%\text{–}100.0\%$; Table 6 and Supplementary Table S7 Panel B). In evaluate_track_accuracy.py, temporal track fragmentation rate is defined as fragmented reference tracks divided by total reference tracks ($N_{\mathrm{ref}} = 30$) and temporal merge rate as merged predicted tracks divided by total predicted tracks; temporal fragmentation remained $0.00\%$ because almost no predicted tracks matched a reference track across epochs, even as spatial inundation broke into disconnected patches.

**Table 6** Software execution telemetry and unseen 36-day multi-epoch external tracking evaluation (EMSR446 Lake Kyoga, Orbit 50)
| Evaluation category & metric | Status | Measured value / Scope | Diagnostic / Limitation |
| :--- | :--- | :--- | :--- |
| **A. Pipeline software & fault telemetry** | | | |
| Multi-epoch replay cycle completion | Verified (software) | 3/3 passes (Pakistan EMSR629, 512 × 512) | Mean 67.4 s compute latency excl. STAC I/O |
| Synthetic alert state-machine lifecycle | Verified (unit/lifecycle) | 6/6 passes; 0.0% internal hysteresis duplicates (0.051 ms) | Tested against synthetic sequence fixture only |
| Fault-injection blackout hold | Verified (fault tests) | 7/7 injected corruptions → DATA_BLACKOUT_HOLD | Deterministic schema and missingness checks |
| Synthetic multi-epoch tracker lifecycle (v2.0.0) | Verified (synthetic) | 7/7 synthetic scenarios passed (Supplementary Table S7A) | Algorithmic topology checks only; NOT real-world accuracy |
| **B. Unseen single-basin wetland stress test (EMSR446 AOI01)** | | | |
| Track precision (rolling 12d / dry-2019 fused) | **Evaluated (stress test)** | 0.46% / 0.53% (0.00% SAR-only) | Low per-epoch recall fragments wetland flood bodies |
| Track recall (rolling 12d / dry-2019 fused) | **Evaluated (stress test)** | 10.00% / 13.33% (3.33%–6.67% SAR-only) | Emergent wetland double-bounce limits C-band recall |
| IDF1 (rolling 12d / dry-2019 fused) | **Evaluated (stress test)** | 0.0136 / 0.0150 (0.0041–0.0074 SAR-only) | Spatial fragmentation: 74–218 (rolling) / 126–183 (dry-2019) patches vs. 9–28 ref objects |
| Temporal fragmentation & merge rates (dry-2019 fused) | **Evaluated (stress test)** | Temporal frag. 0.00% (0/30 ref tracks); Merge 0.53% (1/189 pred tracks) | Temporal frag. is 0.00% due to near-zero matched tracks |
| Missed-event & false-track rates (dry-2019 fused) | **Evaluated (stress test)** | Missed-event 86.67%; False-track 99.47% | Demonstrates need for L-band SAR or optical-dominant wetland fusion |
| Multi-basin open-water tracking, duplicate alerts & onset delay | **Not Evaluated** | NA | Lake Kyoga flood began ~10 months prior to MONIT01; multi-basin open-water tracking remains future work |

*Note on Table 6B:* In evaluate_track_accuracy.py, a matched pair $(i, j)$ increments Track Recall when $\mathrm{matched\_epochs} / |\mathrm{ref}_i| \ge 0.50$ and increments Track Precision when $\mathrm{matched\_epochs} / |\mathrm{pred}_j| \ge 0.50$; thus a 3-epoch predicted track matching a 1-epoch reference track on 1 epoch counts toward Track Recall ($1/1 = 1.00 \ge 0.50$) and IDF1 without counting toward Track Precision ($1/3 = 0.33 < 0.50$).

---

## 4. Discussion and Limitations

### 4.1 Selective Mapping vs. Ranking Trade-Offs and Partial Non-Circularity
Re-evaluating all five baselines strictly within the $9,727,871$ CEMS-assessed pixels under unified exact Average Precision clarifies where multiplicative gating plus physical observability shows feasibility and where it faces clear operational limits:
1. **Selective Precision and False-Alarm Suppression vs. Otsu & Quality Controls:** Unconstrained Sentinel-1 Otsu achieves higher overall pooled PR-AUC ($0.14109$ full; $0.16904$ Top-$k$; $0.17041$ with $O \ge 0.50$) and higher recall ($71.50\%\text{–}86.45\%$) than Mode B with $O \ge 0.50$ ($0.12326$ pooled AP, $45.08\%$ pre-morph recall), because Otsu liberally flags dark backscatter expanses in high-prevalence events like EMSR348 and EMSR567. However, Otsu incurs $2.37\times\text{–}4.53\times$ more pre-morphology false alarms ($1,466,639\text{–}2,803,199$ FP px vs. $618,138$ px, or $490,399$ px post-opening). At identical $48.69\%$ coverage (Table 4b), Sentinel-2 cloud-free filtering degrades Macro AP to $0.19420$ (worse than random $0.20766$), and decision-margin confidence ranking ($\lvert S - 0.20\rvert$) elevates Macro AP ($0.30804$) only by collapsing Pooled AP to $0.09385$ via retention of extreme background/flood margins and removal of transitional floods.
2. **Terrain-Driven Gain, Soft-AND Fusion Advantage & Partial Non-Circularity:** Topographic slope ($T_{\mathrm{terrain}}$) and $50\text{ m}$ relief roughness ($G_{\mathrm{geom}}$) drive most ranking gains ($0.25757\text{–}0.25821$ Macro AP alone; Table 4b–c). Retaining observability descriptors omitted from direct fusion ($O_{\mathrm{exclusive}} = G_{\mathrm{geom}} \cdot S_{\mathrm{scale}} \cdot D_{\mathrm{validity}}$) recovers $0.25634$ Macro AP ($0.12781$ Pooled AP), and holding regime assignments fixed to the unrouted Global Baseline ($C = 0$) recovers $0.25866$ Macro AP under $O_{\mathrm{exclusive}}$ and $0.26250$ under $G_{\mathrm{geom}} \cdot D_{\mathrm{validity}}$ (vs. $0.20437$ full / $0.20596$ random; Table 4c)—providing evidence of **partial non-circularity**, though not complete statistical independence given shared basin geomorphology and coastal pre-masking (Section 2.5). Across the $32$ Event × Candidate-score strata ($N = 792,620$ predicted-positive pixels; Table 4e and Supplementary Table S4c), adjusting for cross-event composition reverses the confounded marginal odds ratio ($0.9358$; $16.38\%$ resolvable vs. $17.31\%$ unresolvable precision, driven by low-precision EMSR464 dominating resolvable volume while high-prevalence EMSR567 dominates unresolvable flood counts) to an event-stratified odds ratio of $2.2971$ and an Event × Score Mantel–Haenszel odds ratio of $\mathrm{OR}_{\mathrm{MH}} = 1.9693$ (1.969 at 3 d.p.; analytical RBG 95% CI 1.9093 to 2.0311, χ²_CMH = 1,879.42, p < 1e-99; 640 m block-bootstrap 95% CI 1.4890 to 2.5449, p < 0.001; event-cluster 95% CI 1.0815 to 3.6455). At the individual event level under quadratic binomial-logit conditioning and $640\text{ m}$ block-cluster bootstrapping with Benjamini–Hochberg correction across all eight tests, **four of the seven inferentially evaluable events** (EMSR348, EMSR357, EMSR445, and EMSR567; BH $q < 0.05$) show significant negative $O$–FP partial correlations, three (EMSR468, EMSR464, EMSR286; $q \ge 0.56$) are null, and EMSR517 ($3$ mixed detection blocks out of $229$) provides insufficient positive block support for inference. Multiplicative gating likewise curtails false alarms relative to additive blending ($7.98\text{M}$ FPs), geometric mean ($2.98\text{M}$ FPs at $T=0.20$; $1.74\text{M}$ weighted), and minimum T-norm ($875,695$ FPs; Table 4d).
3. **Lack of Linear Observability Correlation & Hierarchical Event Uncertainty ($N=8$):** Both cross-event ($r = +0.092$, 95% CI $-0.655$ to $+0.748$; $\rho = +0.071$, 95% CI $-0.667$ to $+0.739$) and pooled within-tile correlations ($r = +0.189$, 95% CI $-0.331$ to $+0.713$) span zero, with positive intra-tile $O$–AP correlations restricted to steep-terrain or swath-limited sites (EMSR357, EMSR468, EMSR286, EMSR567; Table 3c). Furthermore, two-stage hierarchical event-cluster bootstrapping ($N=8$ events first $\to 640\text{ m}$ blocks second) shows strictly positive Macro $\Delta\mathrm{AP}$ ($+0.0157$ to $+0.1297$) alongside zero-spanning Pooled $\Delta\mathrm{AP}$ ($-0.0027$ to $+0.0819$), confirming that $N=8$ event clustering leaves population generalization uncertain.
4. **Tropical Cropland Wetness & EMSR464 Delimitation Mismatch:** In Vietnam EMSR464, extreme antecedent hourly rainfall ($P_{72\mathrm{h}} = 564.2\text{ mm}$, $Z_{\mathrm{rain}} = +5.56$) combined with an approximate 30-day temporal mismatch between the October 2020 Sentinel-1 model scene and the bundled September 18 COSMO-SkyMed delineation package (Table S3b) produces $230,659$ pre-morph FPs ($3.10\%$ precision). Intra-tile rainfall fields and InSAR coherence (Chini et al., 2019) remain essential future improvements.

### 4.2 Operational Cost of Abstention
Abstaining on $O < 0.50$ withholds $29.01\%$ ($109,744 / 378,295$ px) of held-out CEMS flood pixels as UNRESOLVED: $6.41\%\text{–}18.54\%$ in flatter/mixed basins (EMSR445, EMSR464, EMSR348), $28.90\%$ in EMSR567, $39.41\%$ in EMSR357 (primarily due to the missing western Sentinel-1 ascending swath), and $53.03\%\text{–}95.74\%$ in extreme gorges (EMSR468, EMSR286; Table 2b Panel E). In emergency triage, UNRESOLVED directs relief teams toward secondary reconnaissance rather than asserting non-flood status inside radar blind spots.

### 4.3 Reference Sensor Provenance, Acquisition Lags, and Meteorological Products
#### Sentinel-1-to-Reference Temporal Offsets Across Tiers
Relative to frozen manifest anchors, seven events (three development and four held-out) had absolute Sentinel-1 offsets within $24\text{ h}$ ($4.16\text{–}17.30\text{ h}$), qualifying four held-out sites for the primary $24\text{ h}$ subset (Section 3.1b), with EMSR464 at $-40.24\text{ h}$, EMSR357 at $+54.34\text{ h}$, EMSR286 at $+67.33\text{ h}$, and EMSR567 at $-109.96\text{ h}$ (excluded from $\le 72\text{ h}$).

#### CEMS Reference Sensor Provenance and Qualification of Independence
Direct auditing of the original CEMS source attribution tables (source.dbf and dmg_src_id; Supplementary Table S3b) requires explicitly qualifying "independent reference" status:
- **Non-Sentinel Held-Out References ($N=4$):** EMSR357 India (TerraSAR-X $18.5\text{ m}$ / COSMO-SkyMed $15.0\text{ m}$), EMSR567 Australia (RADARSAT-2 $3.0\text{ m}$), EMSR286 Colombia (Pléiades-1A/1B $0.5\text{–}1.5\text{ m}$), and EMSR464 Vietnam (COSMO-SkyMed 2020-09-18 10:28Z in DEL_PRODUCT_r1_RTP01_v1, acquired approximately 30 days prior to the October 2020 Sentinel-1 model overpass), alongside development sites EMSR439 (COSMO-SkyMed $1.0\text{ m}$) and EMSR629 (SPOT-6/7 $6.0\text{ m}$).
- **Sentinel-Derived CEMS References ($N=4$ held-out, $1$ dev):** EMSR517 Germany (dmg_src_id=3) relied directly on the identical 2021-07-15 05:50Z Sentinel-1 overpass used as model input; EMSR348 Mozambique (2019-03-15 S1 vs. 2019-03-20 model S1) and EMSR445 Ukraine (2020-06-26 S1 vs. 2020-06-25 model S1) used different Sentinel-1 passes; EMSR468 Italy used post-event Sentinel-2 (2020-10-03 10:17Z, distinct from pre-event 2020-09-28 model S2); and dev EMSR548 combined SPOT-6/7 and Sentinel-1. Provenance-stratified sensitivity sweeps (Section 3.1b) confirm observability gains persist both in strictly non-Sentinel events ($+53.9\%$ Macro AP; $+56.7\%$ date-matched) and when excluding both same-pass EMSR517 and temporally mismatched EMSR464 ($+28.5\%$ Macro AP).

#### Meteorological Product Clarification
All event precipitation accumulations ($P_{72\mathrm{h}}$) come from Open-Meteo ERA5 hourly totals sampled at each tile centroid strictly across $[t_{\mathrm{hour}} - 72\text{ h},\, t_{\mathrm{hour}})$, standardized against a daily-aligned 1991–2020 rolling 3-day ERA5 baseline and broadcast uniformly as $M_{\mathrm{rain}}$.

### 4.4 Probability Calibration and Uncertainty Representation
Zero-shot isotonic regression fitted on CEMS-assessed development pixels fails under cross-basin prevalence shift ($BSS_{\mathrm{cal}} = -0.5724$ overall, $-0.9777$ in Bin 5), restricting scores to ordinal ranking paired with spatial and cluster-bootstrap CIs.

---

## 5. Conclusions
Evaluated across $9,727,871$ CEMS-assessed flood-only pixels on $10.0\text{ m}$ UTM stacks governed by pre-frozen operative_config.json (version 2.3.1-publication), this multi-event feasibility study supports four conclusions:
1. Gating to the resolvable domain ($O \ge 0.50$, $48.69\%$ coverage) elevates held-out Macro PR-AUC by $+27.7\%$ ($0.20298$ to $0.25929$; cluster-bootstrap $95\%$ CI $+0.0157$ to $+0.1297$; LOEO range $+13.3\%$ to $+39.9\%$) and Pooled PR-AUC by $+12.1\%$ ($0.10999$ to $0.12326$; fixed-tile $640\text{ m}$–$2,560\text{ m}$ CIs $>0$, cluster CI $-0.0027$ to $+0.0819$), retaining positive lift in strictly non-Sentinel CEMS references ($+53.9\%$ Macro AP; $+56.7\%$ date-matched). Post-$2 \times 2$ opening raises resolvable precision from $16.38\%$ to $18.47\%$.
2. At identical $48.69\%$ coverage, multiplicative gating with $O \ge 0.50$ yields a $6.7\%$ incremental pre-morphology FP reduction over unconstrained Mode B ($662,317$ to $618,138\text{ px}$; $490,399\text{ px}$ post-opening), alongside $92.3\%$ fewer pre-morphology FPs than additive linear blending Mode A ($7,976,907\text{ px}$), $77.9\%$ fewer than unconstrained S1 Otsu ($2,803,199\text{ px}$), and $57.9\%\text{–}68.9\%$ fewer than matched Otsu controls ($1,466,639\text{–}1,988,284\text{ px}$), while avoiding the Pooled AP collapse of score-confidence selection ($0.09385$ vs. $0.30804$ Macro AP) and weak Macro AP of S2 cloud selection ($0.19420$). Otsu retains higher recall ($71.50\%\text{–}86.45\%$) and overall Pooled AP ($0.14109\text{–}0.17041$).
3. Disjoint and unrouted ($C = 0$) observability ablations ($0.25634\text{–}0.26250$ Macro AP) alongside Event × Candidate-score Mantel–Haenszel testing ($\mathrm{OR}_{\mathrm{MH}} = 1.9693$, reversing the composition-confounded marginal odds ratio of $0.9358$; $640\text{ m}$ block-bootstrap 95% CI $1.4890$ to $2.5449$; BH-significant negative $O$–FP partial correlation in four of seven inferentially evaluable events) provide evidence of partial non-circularity, without claiming complete statistical independence across shared landform descriptors.
4. Software replay, fault-injection, and synthetic tracker-lifecycle tests (7/7 scenarios) confirm deterministic pipeline execution, whereas an unseen 36-day same-orbit external stress test on Lake Kyoga (EMSR446, Uganda; 2020-07-27 to 2020-09-01) demonstrates that persistent baseline flooding and low C-band recall over vegetated wetlands (7.45%–10.26% even with a dry-season 2019-05-10 baseline, though precision doubles to 18.96%–38.85%) fragment flood bodies and cause object-level tracking to fail (IDF1 0.0041–0.0150, track recall 3.33%–13.33%); onset alert delay and open-floodplain trajectory accuracy remain future work.

---

## References

Bauer-Marschallinger, B., Cao, S., Tupas, M. E., Roth, F., Navacchi, C., Melzer, T., Freeman, V., & Wagner, W. (2022). Satellite-based flood mapping through Bayesian inference from a Sentinel-1 SAR datacube. *Remote Sensing*, 14(15), 3673. https://doi.org/10.3390/rs14153673

Bioresita, F., Puissant, A., Stumpf, A., & Malet, J.-P. (2018). A method for automatic and rapid mapping of water surfaces from Sentinel-1 imagery. *Remote Sensing*, 10(2), 217. https://doi.org/10.3390/rs10020217

Bonafilia, D., Tellman, B., Anderson, T., & Issenberg, E. (2020). Sen1Floods11: A georeferenced dataset to train and test deep learning flood algorithms for Sentinel-1. In *Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition Workshops (CVPRW)* (pp. 210–211). https://doi.org/10.1109/CVPRW50498.2020.00113

Boni, G., Ferraris, L., Pulvirenti, L., Squicciarino, G., Pierdicca, N., Candela, L., Pisani, A. R., Zoffoli, S., Onori, R., Proietti, C., & Pagliara, P. (2016). A prototype system for flood monitoring based on flood forecast combined with COSMO-SkyMed and Sentinel-1 data. *IEEE Journal of Selected Topics in Applied Earth Observations and Remote Sensing*, 9(6), 2794–2805. https://doi.org/10.1109/JSTARS.2016.2514402

Chini, M., Pelich, R., Pulvirenti, L., Pierdicca, N., Hostache, R., & Matgen, P. (2019). Sentinel-1 InSAR coherence to detect floodwater in urban areas: Houston and Hurricane Harvey as a test case. *Remote Sensing*, 11(2), 107. https://doi.org/10.3390/rs11020107

Copernicus Emergency Management Service. (2025). *Rapid Mapping: Product overview & resources*. European Commission. https://mapping.emergency.copernicus.eu/resources/

DeVries, B., Huang, C., Armston, J., Huang, W., Jones, J. W., & Lang, M. W. (2020). Rapid and robust monitoring of flood events using Sentinel-1 and Landsat data on the Google Earth Engine. *Remote Sensing of Environment*, 240, 111664. https://doi.org/10.1016/j.rse.2020.111664

Drusch, M., Del Bello, U., Carlier, S., Colin, O., Fernandez, V., Gascon, F., Hoersch, B., Isola, C., Laberinti, P., Martimort, P., Meygret, A., Spoto, F., Sy, O., Marchese, F., & Bargellini, P. (2012). Sentinel-2: ESA’s optical high-resolution mission for GMES operational services. *Remote Sensing of Environment*, 120, 25–36. https://doi.org/10.1016/j.rse.2011.11.026

Giustarini, L., Hostache, R., Kavetski, D., Chini, M., Corato, G., Schlaffer, S., & Matgen, P. (2016). Probabilistic flood mapping using synthetic aperture radar data. *IEEE Transactions on Geoscience and Remote Sensing*, 54(12), 6958–6969. https://doi.org/10.1109/TGRS.2016.2592951

Mateo-Garcia, G., Veitch-Michaelis, J., Smith, L., Oprea, S. V., Schumann, G., Gal, Y., Baydin, A. G., & Backes, D. (2021). Towards global flood mapping onboard low cost satellites with machine learning. *Scientific Reports*, 11(1), 7249. https://doi.org/10.1038/s41598-021-86650-z

McFeeters, S. K. (1996). The use of the Normalized Difference Water Index (NDWI) in the delineation of open water features. *International Journal of Remote Sensing*, 17(7), 1425–1432. https://doi.org/10.1080/01431169608948714

Microsoft Open Source, McFarland, M., Emanuele, R., Morris, D., & Augspurger, T. (2022). *Microsoft/PlanetaryComputer* [Computer software]. Zenodo. https://doi.org/10.5281/zenodo.7261897

Muñoz-Sabater, J., Dutra, E., Agustí-Panareda, A., Albergel, C., Arduini, G., Balsamo, G., Boussetta, S., Choulga, M., Harrigan, S., Hersbach, H., Martens, B., Miralles, D. G., Piles, M., Rodríguez-Fernández, N. J., Zsoter, E., Buontempo, C., & Thépaut, J.-N. (2021). ERA5-Land: A state-of-the-art global reanalysis dataset for land applications. *Earth System Science Data*, 13(9), 4349–4383. https://doi.org/10.5194/essd-13-4349-2021

Pekel, J.-F., Cottam, A., Gorelick, N., & Belward, A. S. (2016). High-resolution mapping of global surface water and its long-term changes. *Nature*, 540(7633), 418–422. https://doi.org/10.1038/nature20584

Rahnemoonfar, M., Chowdhury, T., Sarkar, A., Varshney, D., Yari, M., & Murphy, R. R. (2021). FloodNet: A high resolution aerial imagery dataset for post flood scene understanding. *IEEE Access*, 9, 89644–89654. https://doi.org/10.1109/ACCESS.2021.3090981

Schumann, G. J. P., Brakenridge, G. R., Kettner, A. J., Kashif, R., & Niebuhr, E. (2018). Assisting flood disaster response with earth observation data and products: A critical assessment. *Remote Sensing*, 10(8), 1230. https://doi.org/10.3390/rs10081230

Shen, X., Wang, D., Mao, K., Anagnostou, E., & Hong, Y. (2019). Inundation extent mapping by synthetic aperture radar: A review. *Remote Sensing*, 11(7), 879. https://doi.org/10.3390/rs11070879

Torres, R., Snoeij, P., Geudtner, D., Bibby, D., Davidson, M., Attema, E., Potin, P., Rommen, B., Floury, N., Brown, M., Navas Traver, I., Deghaye, P., Duesmann, B., Rosich, B., Miranda, N., Bruno, C., L’Abbate, M., Croci, R., Pietropaolo, A., ... Rostan, F. (2012). GMES Sentinel-1 mission. *Remote Sensing of Environment*, 120, 9–24. https://doi.org/10.1016/j.rse.2011.05.028

Twele, A., Cao, W., Plank, S., & Martinis, S. (2016). Sentinel-1-based flood mapping: A fully automated processing chain. *International Journal of Remote Sensing*, 37(13), 2990–3004. https://doi.org/10.1080/01431161.2016.1192304

Xu, H. (2006). Modification of normalised difference water index (NDWI) to enhance open water features in remotely sensed imagery. *International Journal of Remote Sensing*, 27(14), 3025–3033. https://doi.org/10.1080/01431160600589179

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
Raw upstream satellite and reanalysis observations are distributed under their respective open data licenses via Microsoft Planetary Computer STAC (sentinel-1-rtc, sentinel-2-l2a, cop-dem-glo-30, jrc-gsw; [https://planetarycomputer.microsoft.com](https://planetarycomputer.microsoft.com)), the Open-Meteo Historical Weather Archive API ([https://archive-api.open-meteo.com/v1/archive](https://archive-api.open-meteo.com/v1/archive)), and Copernicus Emergency Management Service Rapid Mapping ([https://emergency.copernicus.eu](https://emergency.copernicus.eu)). All derived analytical artifacts for the 11-event single-epoch benchmark—including the 11 georeferenced 1536 × 1536 UTM 10.0 m validation stacks (candidate score, observability components, tri-state mask, flood mask, and reference-validity mask), bundled Copernicus EMS shapefiles, frozen operative configuration (configs/flood/v2.3_operative_utm10m/operative_config.json), tabular cohort and provenance manifest (results/flood_v1.0/event_manifest.csv), complete event-level metrics ledger (results/flood_v1.0/metrics.csv), complete bootstrap and Cochran–Mantel–Haenszel confidence-interval ledger (results/flood_v1.0/bootstrap_results.csv), all 32 Event × Candidate-score 2 × 2 contingency tables (results/flood_v1.0/table_4e_32_strata_2x2.csv), four-stage JSON provenance manifests, and full SHA-256 file integrity manifest (SHA256SUMS.txt)—are publicly archived under the versioned Git tag v2.3.1-publication at [https://github.com/shubham-exe-web/earth-one/tree/v2.3.1-publication](https://github.com/shubham-exe-web/earth-one/tree/v2.3.1-publication). The unseen 36-day EMSR446 multi-epoch stress-test grid (data/multiepoch_flood/uganda_kyoga_2020/grid.json) and four-way sensitivity outputs (results/multiepoch_emsr446/) are archived on the multiepoch-tracking-dev branch at [https://github.com/shubham-exe-web/earth-one/tree/multiepoch-tracking-dev](https://github.com/shubham-exe-web/earth-one/tree/multiepoch-tracking-dev).

### Code Availability
Complete source code, locked cross-platform Python package manifests (requirements-lock.txt, environment.yml, and ENVIRONMENT_PUBLICATION.txt), automated regression suites, extraction and mask-refresh workflows, statistical and circularity verification scripts, and step-by-step reproduction instructions (REPRODUCE.md) for the 11-event single-epoch study are publicly accessible under the versioned Git tag v2.3.1-publication at [https://github.com/shubham-exe-web/earth-one/tree/v2.3.1-publication](https://github.com/shubham-exe-web/earth-one/tree/v2.3.1-publication), and the unseen EMSR446 multi-epoch stress-test runner (scripts/run_emsr446_multiepoch_validation.py) is archived on multiepoch-tracking-dev at [https://github.com/shubham-exe-web/earth-one/tree/multiepoch-tracking-dev](https://github.com/shubham-exe-web/earth-one/tree/multiepoch-tracking-dev):

```bash
git clone https://github.com/shubham-exe-web/earth-one.git
cd earth-one
git checkout v2.3.1-publication
pip install -r requirements-lock.txt
pip install -e .
shasum -a 256 -c SHA256SUMS.txt
python -m pytest -q
python scripts/extract_real_eo_validation_stacks.py --refresh-ref-masks
python scripts/calibrate_development_thresholds.py
python scripts/evaluate_panel_a_baselines.py
python scripts/run_loco_ablation.py
python scripts/run_added_value_and_circularity_tests.py
python scripts/evaluate_held_out_validation.py
python scripts/run_statistical_tests.py
python scripts/evaluate_raster_masks.py
python scripts/export_reproducibility_package.py
python scripts/generate_reconciled_figures.py
git checkout multiepoch-tracking-dev
python scripts/run_emsr446_multiepoch_validation.py
```
