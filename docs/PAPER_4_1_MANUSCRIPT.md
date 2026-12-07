# Earth One Forest: An Autonomous Multimodal Remote Sensing Architecture with Continuous Observability-Modulated Fusion for Multi-Biome Forest Disturbance Monitoring

**Author:** Shubham Sharma$^{1,*}$  
$^{1}$Advanced Earth Observation Division, Earth One Project  
$^*$Corresponding author: `shubham@earth-one.org`  
**Module Identifier:** `earth_one.forest` (`v2.0.0`, Branch `multiepoch-tracking-dev`)  
**Governance Hierarchy:** Layer A (Controlled System Verification) | Layer B (Reference-Product Interoperability and MMU Compatibility Assessment) | Global Assessment (Illustrative Macro-Scale Parametric Scaling)  
**Repository State:** GitHub Release `v2.0.0` published ([https://github.com/shubham-exe-web/earth-one/releases/tag/v2.0.0](https://github.com/shubham-exe-web/earth-one/releases/tag/v2.0.0), commit `2a20fc0`, archive SHA-256 `d27fd0151fbef6f2817d3041e7167ddb9d7abc18799f85f6525cd9018054e92a`)  
**Assessment Year:** 2023 (Explicitly Frozen)  
**Zenodo Archival Deposition (`v2.0.0`):** [https://doi.org/10.5281/zenodo.24918557](https://doi.org/10.5281/zenodo.24918557) (Version `2.0.0` DOI) | [https://doi.org/10.5281/zenodo.22735901](https://doi.org/10.5281/zenodo.22735901) (Concept DOI)  

---

## Abstract

Operational forest disturbance monitoring is constrained by tropical cloud and smoke occlusion, seasonal phenology, and disparate Minimum Mapping Units (MMUs). **Earth One Forest** fuses Sentinel-2 L2A reflectance with Sentinel-1 C-band SAR on a $20\text{ m}$ grid ($0.52\text{ ha}$ MMU) using continuous $[0, 1]$ observability ($O_{\text{opt}}, O_{\text{sar}}$), a low-observability floor ($O < 0.05$), independent ascending/descending SAR baselines, multi-epoch persistence ($O \ge 0.35$, $\tau \ge 24\text{ d}$), and four-class causal attribution.

We separate **Layer A** (synthetic verification), **Layer B** (reference-product interoperability), and an **Illustrative Macro-Scale Parametric Scaling Analysis**. In Layer A across five biome fixtures, mean $F_1 = 0.9886$ ($\text{IoU} = 0.9779$) confirmed cloud-resilient fusion where optical-only failed ($F_1 = 0.0000$). Across eight held-out Sentinel-2/Sentinel-1 tiles (2021–2023; constrained configuration using median baseline fallback on 8 baseline scenes, uniform $38^\circ$ SAR angle, and SCL-derived cloud surrogates), continuous fusion (M6) cut undisturbed monsoon control false positives to $7.40\text{ ha/100 km}^2$ ($68.7\%$ below optical-only M1; $77.8\%$ below SAR-only M2) while trading lower pixel recall ($F_1 = 0.3879$) against annual optical Hansen GFC 2023. An illustrative 2023 macro-scale projection across $4,060.0\text{ Mha}$ models $37.47\text{ Mha}$ of disturbance and $2,116.78\text{ Mt C}$ loss ($\pm 242.11\text{ Mt C}$ SE), with $18.34\text{ Mha}$ ($48.9\%$) under $O_{\text{opt}} < 0.35$.

---

## 1. Introduction

Forest ecosystems cover approximately 31% of the Earth's land surface ($4.06\text{ billion hectares}$) and harbor over 80% of terrestrial biodiversity, serving as the planet's primary terrestrial carbon sink (FAO, 2020; IPCC, 2019). Anthropogenic land conversion for cattle ranching, industrial soybean cultivation, oil palm agroforestry, and timber harvesting, compounded by climate-intensified wildfire regimes, drives ongoing canopy disturbance across all forested continents (Curtis et al., 2018; Hansen et al., 2013). Monitoring these disturbance dynamics with spatial precision, high temporal frequency, and minimal latency is essential for international climate treaties, corporate supply-chain due diligence (e.g., the European Union Deforestation Regulation [EUDR]), and disaster response (Mitchard, 2018; Reiche et al., 2021).

However, operational satellite remote sensing of forest disturbance continues to face three foundational scientific challenges:

1. **The Optical Cloud and Smoke Blind Spot**: Optical multi-spectral sensors (e.g., Copernicus Sentinel-2 MSI, Landsat-8/9 OLI) depend on solar illumination and atmospheric transparency. In the most vulnerable disturbance frontiers—such as the equatorial Amazon Basin, the Congo Basin, and insular Southeast Asia—deep convective cloud systems and seasonal biomass-burning smoke obscure the land surface for weeks or months at a time (Asner, 2001; Sudmanns et al., 2020). Single-modality optical alerting systems are frequently blinded during peak clearing episodes, reporting disturbances only after roads and pastures are established.
2. **Confounding Phenological and Ephemeral Signals**: Simple two-date spectral difference metrics (such as unconstrained drops in Normalized Burn Ratio $\Delta\text{NBR}$ or Normalized Difference Vegetation Index $\Delta\text{NDVI}$) fail to distinguish permanent canopy removal from seasonal deciduous leaf senescence, dry-season moisture stress, or ephemeral agricultural cycles (Kennedy et al., 2010; Verbesselt et al., 2010). Without multi-temporal persistence verification and harmonic pre-disturbance climatologies, automated alert pipelines produce high false-alarm rates in seasonal dry forests and savanna woodlands.
3. **Causal Ambiguity and Disconnected Information Silos**: Traditional forest loss systems typically produce undifferentiated binary disturbance footprints without automated causal attribution. Disentangling wildfire from mechanical bulldozer clearing or commercial plantation harvesting is critical for legal enforcement and carbon accounting, yet thermal anomaly streams (e.g., NASA VIIRS/MODIS) and structural radar backscatter have historically operated in disconnected pipelines (Giglio et al., 2016; Tyukavina et al., 2022).

To address these challenges, we developed **Earth One Forest** (`earth_one.forest`), an autonomous multimodal Earth Observation software engine designed for streaming disturbance detection, structural severity quantification, and heuristic causal attribution. Earth One Forest fuses optical surface reflectance from Copernicus Sentinel-2 MSI with C-band Synthetic Aperture Radar (SAR) backscatter from Sentinel-1 GRD, exploiting SAR's all-weather, day/night observation capability and sensitivity to canopy volumetric scattering collapse, while preserving high-resolution optical spectral sensitivity under clear-sky conditions (Woodhouse et al., 2012; Joshi et al., 2016).

A central contribution of this work is the formal establishment of a **three-tier evidence governance hierarchy**. We explicitly decouple:
- **Layer A (Controlled System Verification)**: Verification that algorithmic fusion logic, phenological rejection, and cloud-blindness survival execute as designed under controlled, synthetic, and fault-injected stress test fixtures with known ground-truth masks across five biomes;
- **Layer B (Reference-Product Interoperability and MMU Compatibility Assessment)**: Spatial concordance evaluation against official external operational products (such as Brazil's PRODES and MapBiomas, Global Forest Watch Tree Cover Loss, USFS FACTS timber records, and the Canadian National Fire Database), acknowledging their role as *competing operational models* with documented scale disparities rather than independent physical reference data; and
- **Global Assessment (First-Order Parametric Ledger)**: A macro-scale computational sensitivity ledger projecting biophysical disturbance, heuristic causal attribution, and affected carbon stocks across $4.06\text{ billion hectares}$ of baseline forest for calendar year 2023. We emphasize that this global ledger is a **first-order scenario-based parametric projection across FAO ecozones and 22 representative hotspot landscapes**, not an empirical wall-to-wall pixel-level satellite census.

This manuscript details the architecture of Earth One Forest, formalizes its evidence governance protocols, presents empirical multi-biome pilot evaluations, documents the parametric planetary scaling framework, and discusses implications for autonomous environmental intelligence.

---

## 2. Earth One Forest Architecture

```text
                    🛰️ SATELLITE EO STREAMS
                                │
        ┌───────────────────────┴───────────────────────┐
        ↓                                               ↓
Copernicus Sentinel-2 MSI                      Copernicus Sentinel-1 SAR
(Optical Surface Reflectance: B04, B08, B11, B12) (C-Band Dual-Pol: VH, VV, Cross-Ratio)
        │                                               │
        ↓                                               ↓
Scene Classification Layer (SCL)             SAR Geometric & Mask QC
Observability Gate: O_opt in [0, 1]          Observability Gate: O_sar in [0, 1]
        │                                               │
        └───────────────────────┬───────────────────────┘
                                │
                                ↓
               Target-Period Exclusion Baseline Climatology
               Harmonic Multi-Year Phenology Fitting (T_hist >= 2 yr)
                                │
                                ↓
              Pixel-Level Anomaly & Structural Feature Vector
              ΔNBR, ΔNDVI, ΔCRSWIR | Δσ⁰_VH, ΔCross-Ratio, S_sev
                                │
                                ↓
               Observability-Gated Bounded Evidence Fusion
                         E_fused in [-1.0, +1.0]
                                │
                                ↓
                  Multi-Temporal Persistence Filter
                    P_tau >= 0.60 | 2-Pass Confirmation (tau >= 24d)
                                │
                                ↓
                 Spatial Connected-Component Clustering
                     Grid: 20m | MMU = 13 px (0.52 ha)
                                │
                                ↓
                Heuristic Multi-Source Causal Attribution
            Fire-Associated | Mechanical | Silviculture | Unresolved
```

### 2.1 Multimodal Sensor Ingestion & Radiometric Normalization
Earth One Forest operates on a standardized $20\text{ m}$ Universal Transverse Mercator (UTM) computational grid ($0.04\text{ ha/pixel}$).
- **Optical Ingestion**: Copernicus Sentinel-2 MSI Level-2A Bottom-Of-Atmosphere (BOA) surface reflectance (Bands B04 Red $665\text{ nm}$, B08 NIR $842\text{ nm}$, B11 SWIR-1 $1610\text{ nm}$, B12 SWIR-2 $2190\text{ nm}$). Native $10\text{ m}$ bands (B04, B08) are resampled to the $20\text{ m}$ common grid using bilinear interpolation. Using the Scene Classification Layer (SCL) and Sen2Cor cloud probability (`p_cloud` $\in [0, 100]$), optical observability is computed deterministically (`observability.py:compute_optical_observability`) as:
  $$O_{\text{opt}}(x, y, t) = w_{\text{SCL}}(\text{SCL}) \left(1 - \frac{p_{\text{cloud}}}{100}\right)$$
  where $w_{\text{SCL}} = 1.0$ for $\text{SCL} \in \{4, 5, 6\}$, $0.50$ for $\text{SCL} = 7$, $0.20$ for $\text{SCL} = 10$, and $0.0$ for $\text{SCL} \in \{1, 2, 3, 8, 9, 11\}$. Unified physical observability combines optical and SAR streams via:
  $$O(x, y, t) = 1 - \bigl(1 - O_{\text{opt}}(x, y, t)\bigr)\bigl(1 - O_{\text{sar}}(x, y, t)\bigr)$$
  Optical pixels are partitioned into three continuous observability regimes: hard-invalid pixels ($O_{\text{opt}} < 0.05$, excluded with $0.0$ weight), partially observable pixels ($0.05 \le O_{\text{opt}} < 0.35$, retained with continuously attenuated fusion weight), and clear-sky pixels ($O_{\text{opt}} \ge 0.35$, high optical weight). Confirmation of persistence $N_{\text{valid}} \ge 2$ requires unified observability $O \ge 0.35$.
- **SAR Ingestion**: Copernicus Sentinel-1 C-band ($5.405\text{ GHz}$) Interferometric Wide (IW) Ground Range Detected (GRD) dual-polarization ($\sigma^0_{\text{VV}}$, $\sigma^0_{\text{VH}}$) products. Upstream preprocessing applies Precise Orbit Ephemerides (POEORB), thermal noise removal, border noise removal, Radiometric Terrain Correction (RTC) generating terrain-flattened $\gamma^0_{\text{RTC}}$ or $\sigma^0$ using the Copernicus DEM GLO-30, and a $5 \times 5$ refined Lee speckle filter. SAR backscatter is analyzed in decibels ($\text{dB} = 10 \log_{10} \sigma^0$). The Cross-Ratio is computed as $\text{CR}_{\text{dB}} = \sigma^0_{\text{VH}} - \sigma^0_{\text{VV}}\,(\text{dB})$.
- **Ascending / Descending Track Separation**: To eliminate severe geometric and radiometric look-angle disparities caused by differing viewing geometries, ascending and descending satellite orbits are maintained and processed as independent time-series baselines before evidence-level temporal fusion.

### 2.2 Pre-Disturbance Harmonic Climatology
To prevent leakage of disturbance signals into historical baselines, Earth One enforces strict Target-Period Exclusion (TPE). Historical time-series ($T_{\text{hist}} \ge 2\text{ years}$) are fitted on a per-pixel basis with a second-order harmonic curve:
$$\hat{y}_k(t) = c_{0, k} + \sum_{m=1}^{2} \left[ c_{m, k} \cos\left(\frac{2\pi m t}{365.25}\right) + s_{m, k} \sin\left(\frac{2\pi m t}{365.25}\right) \right]$$
Residual anomalies $z_k(x, y, t) = (y_k - \hat{y}_k) / \sigma_{\text{baseline}, k}$ are computed for spectral indices ($\text{NBR} = (\text{B08} - \text{B12})/(\text{B08} + \text{B12})$, $\text{NDVI}$, $\text{CRSWIR}$) and SAR backscatter channels.

### 2.3 Structural Severity Mapping and Sign Conventions
Spectral and radiometric differences are defined relative to the baseline climatology:
$$\Delta\sigma^0_{\text{VH}} = \sigma^0_{\text{VH, obs}} - \hat{\sigma}^0_{\text{VH, base}} \quad (\text{dB})$$
$$\Delta\text{NBR} = \text{NBR}_{\text{obs}} - \widehat{\text{NBR}}_{\text{base}}$$
Under these definitions, canopy damage corresponds to negative anomalies (backscatter drop and burn ratio decrease).

Structural degradation severity $S_{\text{sev}}(x, y) \in [0, 1]$ is formulated as an unweighted average of normalized SAR cross-pol volume scattering collapse and optical burn ratio drop:
$$S_{\text{sev}} = \frac{1}{2} \left[ \operatorname{clip}\!\left(\frac{-\Delta\sigma^0_{\text{VH}}}{4.0\text{ dB}}, 0, 1\right) + \operatorname{clip}\!\left(\frac{-\Delta\text{NBR}}{0.50}, 0, 1\right) \right]$$
where a $-4.0\text{ dB}$ cross-pol drop represents canopy volumetric collapse and $-0.50$ represents severe canopy spectral disruption (positive greening or backscatter spikes are clipped to $0.0$).

### 2.4 Continuous Observability-Modulated Evidence Fusion
Evidence anomalies are transformed through a bounded sigmoidal transfer operator $E(u) \in [-1.0, +1.0]$:
$$E(u) = \frac{2}{1 + \exp[-k (u - u_0)]} - 1$$
where $k_{\text{opt}} = 1.8, z_0 = 1.0$ for optical spectral anomalies (evaluated on $-z_{\text{NBR}}$), and $k_{\text{sar}} = 1.2, \theta_0 = 1.0\text{ dB}$ for SAR cross-pol drops (evaluated on $-\Delta\sigma^0_{\text{VH}}$).

Rather than binarizing sensor observability at $0.35$, we apply a low-observability floor ($O < 0.05 \to 0$) solely to drop completely opaque or geometrically invalid pixels, and retain continuous observability modulation across partial-haze and incidence-angle transition zones:
$$\tilde{O}_m(x,y,t) = \begin{cases} O_m(x,y,t) & \text{if } O_m(x,y,t) \ge 0.05 \\ 0 & \text{if } O_m(x,y,t) < 0.05 \end{cases}, \quad m \in \{\text{opt}, \text{sar}\}$$
$$E_{\text{fused}}(x, y, t) = \frac{w_{\text{opt}}\,\tilde{O}_{\text{opt}}\,E_{\text{opt}} + w_{\text{sar}}\,\tilde{O}_{\text{sar}}\,E_{\text{sar}}}{w_{\text{opt}}\,\tilde{O}_{\text{opt}} + w_{\text{sar}}\,\tilde{O}_{\text{sar}}}$$
with nominal sensor priors $w_{\text{opt}} = 0.45$ and $w_{\text{sar}} = 0.40$. When $O_{\text{opt}} \approx O_{\text{sar}}$, normalized weights converge to $0.45 / 0.85 \approx 0.529$ and $0.40 / 0.85 \approx 0.471$. Under partial haze or cloud edges ($0.05 \le O_{\text{opt}} < 0.35$), optical evidence is smoothly attenuated rather than hard-clipped; under dense cloud ($O_{\text{opt}} < 0.05$), inference transfers seamlessly to SAR ($E_{\text{fused}} = E_{\text{sar}}$). When both sensors fall below the floor ($\tilde{O}_{\text{opt}} = \tilde{O}_{\text{sar}} = 0$, zero denominator), `fuse_evidence_arrays` returns `is_observable = False` with `E_fused = 0.0`, routing the pixel deterministically to the `UNRESOLVED` (no-evidence) state rather than `NO_DISTURBANCE` or `DISTURBANCE`. Candidate disturbance is flagged where $E_{\text{fused}} \ge T_{\text{candidate}} = 0.50$.

### 2.5 Multi-Temporal Persistence & Spatial Clustering
A candidate disturbance pixel must satisfy two-pass temporal persistence over a rolling confirmation window $\tau \ge 24\text{ days}$:
$$P_\tau(x, y) = \frac{1}{N_{\text{valid}}} \sum_{i=1}^{N_{\text{valid}}} \mathbb{I}\left(E_{\text{fused}}(x, y, t_i) \ge T_{\text{candidate}}\right) \ge 0.60$$
where $N_{\text{valid}} \ge 2$ counts only epochs meeting the unified observability gate ($O \ge 0.35$). While individual-sensor anomalies with $0.05 \le O_m < 0.35$ smoothly contribute attenuated weight to $E_{\text{fused}}$ during partial haze or off-nadir passes, temporal confirmation $N_{\text{valid}} \ge 2$ requires $O \ge 0.35$ so that two severely degraded epochs cannot trigger a standalone permanent alert. Confirmed pixels are grouped using 8-connectivity connected-component labeling. The 8-connectivity operator was deliberately chosen over 4-connectivity to prevent artificial fragmentation of diagonal logging trails, skid roads, and linear infrastructure corridors. Clusters smaller than 13 contiguous pixels ($< 0.52\text{ ha}$) are filtered out by the Minimum Mapping Unit (MMU) threshold.

### 2.6 Heuristic Multi-Source Causal Attribution (Strict Precedence)
To eliminate ambiguity when criteria overlap, confirmed disturbance patches are classified into four mutually exclusive categories in strict priority order:
1. **`FIRE_ASSOCIATED`**: Disturbance centroids co-located within $R_{\text{fire}} \le 1,000\text{ m}$ of an active thermal fire detection from Earth One Module 1 (NASA VIIRS $375\text{ m}$ or MODIS $1\text{ km}$) within a $\Delta t_{\text{fire}} \in [-3, +3]\text{ days}$ coincidence window, **or** displaying extreme post-fire charring ($\Delta\text{NBR} < -0.40$).
2. **`COMMERCIAL_SILVICULTURE`**: Not fire-associated, and patch centroid intersects a registered plantation/harvest concession polygon *(e.g., external plantation/concession registries independent of any evaluation reference; USFS FACTS is excluded from attribution inputs when evaluating the Oregon benchmark to prevent circularity)*.
3. **`MECHANICAL_CLEARING`**: Not fire-associated or registered silviculture, exhibiting severe cross-pol backscatter collapse ($\Delta\sigma^0_{\text{VH}} \le -2.5\text{ dB}$) **and** high boundary rectangularity ($R_{\text{geom}} \ge 0.65$) characteristic of heavy machinery.
4. **`UNRESOLVED_DISTURBANCE`**: All remaining confirmed patches lacking definitive thermal, registry, or rectilinear machinery signatures (including sub-canopy degradation and temporary stress), explicitly preserving observational ambiguity. Attribution confidence is assigned via:
$$\text{Confidence}_{\text{attr}} = \min\left(1.0, \max\left(0.0, 0.40 + 0.40 \cdot \mathbb{I}(\text{fire}) + 0.30 \cdot R_{\text{geom}} - 0.20 \cdot \mathbb{I}(\text{unresolved})\right)\right)$$

### 2.7 Authoritative Algorithm Master Table
Table 1 unifies all operational parameters, mathematical formulations, sign conventions, and threshold values across the entire Earth One Forest software engine.

**Table 1: Authoritative Algorithm Master Table: Parameters, Formulations, and Operational Thresholds**  
*Bound to codebase: `src/earth_one/forest/config.py`, `observability.py`, `features.py`, `fusion.py`, `persistence.py`, `attribution.py`, and `global_assessment.py`*

| Component | Parameter / Metric | Symbol | Mathematical Formulation | Operational Threshold / Value | Physical Units | Codebase Binding |
| :--- | :--- | :---: | :--- | :---: | :---: | :--- |
| **Grid Geometry** | Grid Spacing | $\Delta x, \Delta y$ | Regular UTM rasterization | $20.0$ | $\text{m}$ | `config.py` (`20.0`) |
| | Pixel Area | $A_{\text{pixel}}$ | $(\Delta x \cdot \Delta y) / 10,000$ | $0.04$ | $\text{ha/px}$ | `config.py` (`0.04`) |
| | Min. Mapping Unit | MMU | Contiguous 8-connected cluster | $\ge 13\text{ px } (0.52)$ | $\text{ha}$ | `config.py` (`13`) |
| **Optical Ingest** | Spectral Bands | B04, B08, B11, B12 | Sentinel-2 L2A BOA reflectance | $665, 842, 1610, 2190$ | $\text{nm}$ | `features.py` |
| | Optical Observability | $O_{\text{opt}}$ | $w_{\text{SCL}}(\text{SCL}) \cdot (1 - p_{\text{cloud}}/100)$ | Floor $\ge 0.05$; valid $\ge 0.35$ | $[0, 1]$ | `observability.py` |
| | Norm. Burn Ratio | $\text{NBR}$ | $(\text{B08} - \text{B12}) / (\text{B08} + \text{B12})$ | Anomaly $z_{\text{NBR}}$ | $[-1, 1]$ | `features.py` |
| **SAR Ingest** | Radar Channels | $\sigma^0_{\text{VH}}, \sigma^0_{\text{VV}}$ | Sentinel-1 IW GRD, POEORB, RTC, Lee $5\times 5$ | $5.405$ | $\text{GHz}$ | `features.py` |
| | SAR Cross-Ratio | $\text{CR}_{\text{dB}}$ | $\sigma^0_{\text{VH}} - \sigma^0_{\text{VV}}$ | Decibel difference | $\text{dB}$ | `features.py` |
| | SAR Observability | $O_{\text{sar}}$ | $(1 - m_{\text{shd}})(1 - m_{\text{lay}})\operatorname{clip}(1 - \frac{\lvert\theta_{\text{inc}} - 38^\circ\rvert}{15^\circ}, 0.2, 1)$ | Floor $\ge 0.05$; valid $\ge 0.35$ | $[0, 1]$ | `observability.py` |
| **Climatology** | Baseline Window | $T_{\text{hist}}$ | Pre-disturbance time series (TPE) | $\ge 2.0$ | $\text{yr}$ | `baseline.py` |
| | Harmonic Model | $\hat{y}_k(t)$ | $c_0 + \sum_{m=1}^{2} [c_m\cos(\frac{2\pi m t}{365.25}) + s_m\sin(\frac{2\pi m t}{365.25})]$ | Residual $z_k = (y_k - \hat{y}_k)/\sigma_k$ | $\sigma$ | `baseline.py` |
| **Structural** | VH Backscatter Drop | $\Delta\sigma^0_{\text{VH}}$ | $\sigma^0_{\text{VH, obs}} - \hat{\sigma}^0_{\text{VH, base}}$ | Clearing $\le -2.5\text{ dB}$ | $\text{dB}$ | `config.py` (`-2.5`) |
| | Structural Severity | $S_{\text{sev}}$ | $\frac{1}{2}[\operatorname{clip}(\frac{-\Delta\sigma^0_{\text{VH}}}{4.0}, 0, 1) + \operatorname{clip}(\frac{-\Delta\text{NBR}}{0.50}, 0, 1)]$ | Severe $\ge 0.80$; Mod. $\ge 0.40$ | $[0, 1]$ | `features.py` |
| **Evidence Fusion** | Modality Weights | $w_{\text{opt}}, w_{\text{sar}}$ | Nominal sensor priors | $0.45,\; 0.40$ | — | `config.py` |
| | Sigmoid Transfer | $E(u)$ | $2 / (1 + \exp[-k(u - u_0)]) - 1$ | Opt: $1.8, 1.0$; SAR: $1.2, 1.0\text{ dB}$ | $[-1, +1]$ | `fusion.py` |
| | Candidate Gate | $T_{\text{candidate}}$ | Continuous $O$-modulated $E_{\text{fused}}$ | $\ge 0.50$ | Evidence | `config.py` (`0.50`) |
| **Fusion** | Unified Observability | $O$ | $1 - (1 - O_{\text{opt}})(1 - O_{\text{sar}})$ | Confirmation $O \ge 0.35$ | $[0, 1]$ | `observability.py` |
| **Persistence** | Window & Ratio | $\tau, P_\tau$ | $(1/N_{\text{valid}})\sum \mathbb{I}(E_{\text{fused}} \ge T_{\text{candidate}})$ | $\tau \ge 24\text{ d}$, $P_\tau \ge 0.60$, $N_{\text{valid}} \ge 2$ | $\text{d}, [0, 1]$ | `persistence.py` |
| **Attribution** | Fire Interlock | $R_{\text{fire}}, \Delta t_{\text{fire}}$ | Spatial-temporal thermal match | $\le 1,000\text{ m},\; [-3, +3]\text{ d}$ | $\text{m, d}$ | `attribution.py` |
| | Geometry Regularity | $R_{\text{geom}}$ | Polygon boundary rectangularity | $\ge 0.65$ | $[0, 1]$ | `attribution.py` |
| **Carbon Ledger** | Carbon & GHG | $C_{\text{frac}}, \kappa_{\text{GHG}}$ | IPCC dry-matter C & $\text{CO}_2/\text{C}$ | $0.47,\; 44/12 \approx 3.667$ | $\text{Mg C/Mg}$ | `global_assessment.py:CO2_TO_CARBON_RATIO` |

---

## 3. Evidence Governance & Anti-Circularity Protocols

To prevent circular performance inflation and maintain epistemological integrity, Earth One establishes a three-tier evidence governance hierarchy:

| Evidence Tier | Scope | Verification & Governance Protocol |
| :--- | :--- | :--- |
| **Layer A: Controlled System Verification** | Software & mathematical execution integrity | Evaluated against controlled synthetic fixtures with known masks across 5 biomes; quantifies modality ablation ($M=6$ modes), cloud stress survival, and phenology rejection. |
| **Layer B: Reference-Product Interoperability and MMU Compatibility Assessment** | External product cross-comparison | Evaluates spatial agreement against external monitoring products (PRODES, MapBiomas, GFW, USFS FACTS, Canadian NFDB) registered as `COMPETING_OPERATIONAL_PRODUCT`; quantifies scale disparities via $\mathcal{R}_{\text{MMU}}$ with anti-circularity guards. |
| **Global Assessment: Illustrative Macro-Scale Ledger** | Scenario-based parametric scaling | Macro-scale computational sensitivity ledger projecting biophysical disturbance and carbon stocks across $4,060.0\text{ Mha}$ of baseline forest for 2023; explicitly a first-order scaling model, not a wall-to-wall satellite census. |

### 3.1 Minimum Mapping Unit (MMU) Disparity Ratio
External operational products employ differing minimum mapping thresholds. We formally quantify this via the MMU Disparity Ratio:
$$\mathcal{R}_{\text{MMU}} = \frac{\text{MMU}_{\text{ref}}}{\text{MMU}_{\text{EarthOne}}}$$
Where Earth One operates at $\text{MMU} = 0.52\text{ ha}$, PRODES operates at $6.25\text{ ha}$ ($\mathcal{R}_{\text{MMU}} = 12.02\times$), GFW operates at $0.09\text{ ha}$ ($\mathcal{R}_{\text{MMU}} = 0.17\times$), and USFS FACTS operates at $0.50\text{ ha}$ ($\mathcal{R}_{\text{MMU}} = 0.96\times$).

### 3.2 Anti-Circularity Governance Safeguards
External operational reference layers (PRODES, MapBiomas, GFW) are classified in the software catalog as `COMPETING_OPERATIONAL_PRODUCT` rather than independent physical reference truth. Runtime guards enforce that no operational reference raster is ever ingested as a predictive feature, training label, or baseline prior in the algorithmic pipeline.

---

## 4. Global Assessment Design & Processing Engine

### 4.1 Computational Domain & Continental Reporting Regions
The global assessment design covers a harmonized baseline forest domain of **$4,060.0\text{ Mha}$** ($4.06\text{ billion hectares}$) across six continental reporting regions (FAO FRA 2020; Antarctica has negligible tree cover and is omitted):
1. **South America**: $844.0\text{ Mha}$
2. **Africa**: $636.0\text{ Mha}$
3. **Southeast Asia**: $285.0\text{ Mha}$ (treated as a distinct equatorial tropical monitoring division separate from continental Eurasia)
4. **North America**: $757.0\text{ Mha}$
5. **Eurasia**: $1,350.0\text{ Mha}$ (Europe, Russian Federation, and Continental Asia)
6. **Oceania**: $188.0\text{ Mha}$

### 4.2 Stratification Across FAO Global Forest Ecological Zones
The domain is stratified across seven FAO Global Forest Ecological Zones (GEZ) with harmonized mean Aboveground Biomass (AGB) densities ($B_z$) derived from ESA CCI Biomass v4 and NASA GEDI L4B:
- **Tropical Rainforest** (`TROPICAL_RAINFOREST`): $1,420.0\text{ Mha}$, $B_z = 280.0\text{ Mg/ha}$
- **Tropical Moist Deciduous** (`TROPICAL_MOIST_DECIDUOUS`): $410.0\text{ Mha}$, $B_z = 180.0\text{ Mg/ha}$
- **Tropical Dry Savanna** (`TROPICAL_DRY_SAVANNA`): $380.0\text{ Mha}$, $B_z = 95.0\text{ Mg/ha}$
- **Subtropical Forest** (`SUBTROPICAL`): $310.0\text{ Mha}$, $B_z = 140.0\text{ Mg/ha}$
- **Temperate Forest** (`TEMPERATE`): $720.0\text{ Mha}$, $B_z = 160.0\text{ Mg/ha}$
- **Boreal Taiga** (`BOREAL_TAIGA`): $1,160.0\text{ Mha}$, $B_z = 85.0\text{ Mg/ha}$
- **Mangrove** (`MANGROVE`): $15.0\text{ Mha}$, $B_z = 220.0\text{ Mg/ha}$

### 4.3 Hotspot Stratification, Ecozone Rate Aggregation, and Scaling Framework
To provide a transparent, scientifically documented bridge between local satellite observations and the planetary ledger, Earth One implements a formal parametric extrapolation framework across **22 representative hotspot monitoring landscapes** ($\mathcal{H} = \{h_1, \dots, h_{22}\}$, fully tabulated with coordinates, allocated baseline areas, empirical sources, and $95\%$ confidence intervals in **Supplementary Table S5.1** and Supplementary Note 5).

1. **Empirical Grounding of Hotspot Landscapes**: Each monitoring landscape is empirically grounded in regional Earth observation baselines, national forestry inventories, and published peer-reviewed disturbance datasets. Annual disturbance rates ($r_h \in [0.20\%, 1.40\%]$, continental mean $0.72\%$) are empirically benchmarked against official 2020–2023 references: PRODES 2023 and MapBiomas Alerta for the Amazon Arc ($0.85\%$) and Cerrado ($1.10\%$); Guyra Paraguay and Hansen GFW for the Gran Chaco ($0.95\%$); Canadian NFDB for the Northwest Territories boreal megafire complex ($0.80\%$); USFS FACTS and FIA for Pacific Northwest conifer clearings ($0.60\%$) and Southeastern US intensive pine plantations ($1.40\%$); Swedish Forest Agency (Skogsstyrelsen) for managed boreal silviculture ($0.85\%$); and Forest Survey of India (FSI) for central moist deciduous belts ($0.40\%$). Fire susceptibility ($f_{\text{fire}, h}$) is empirically parameterized using NASA VIIRS 375m and MODIS active fire intersections.
2. **Continental Forest Allocation & Sensitivity**: Each continental forest area $A_c$ (FAO FRA 2020) is partitioned equally across the $n_c$ designated representative hotspot landscapes within that continent:
   $$A_{c, h} = \frac{A_c}{n_c}$$
   Comparing this baseline equal-share allocation to an ecozone-area weighted allocation yields a shift in modeled planetary disturbance of only $-0.65\text{ Mha}$ ($1.7\%$, from $37.47\text{ Mha}$ to $36.82\text{ Mha}$), demonstrating that the first-order continental allocation assumption is robust.
3. **Landscape Disturbance Modeling & Regional Rollup**:
   $$A_{\text{dist}, h} = A_{c, h} \cdot r_h$$
   $$A_{\text{dist}, c} = \sum_{h \in \mathcal{H}_c} A_{\text{dist}, h}, \qquad A_{\text{dist}, z} = \sum_{h \in \mathcal{H}_z} A_{\text{dist}, h}$$
4. **Empirical Motivation and Calibration of Structural Partitioning Vectors $\mathbf{\lambda}_z$**:
   For each ecozone $z$, total disturbance is disaggregated into canopy clearing ($A_{\text{loss}, z}$), sub-canopy degradation ($A_{\text{degrad}, z}$), and temporary phenological stress ($A_{\text{temp}, z}$) using structural partitioning vectors $\mathbf{\lambda}_z = [\lambda_{\text{loss}}, \lambda_{\text{degrad}}, \lambda_{\text{temp}}]^T$:
   - *Tropical Rainforest and Dry Savanna* ($\mathbf{\lambda} = [0.68, 0.22, 0.10]^T$): Calibrated against published tropical degradation syntheses (Matricardi et al., 2020 *Science*; Lapola et al., 2023 *Science*), which demonstrate that selective logging, understory edge effects, and fire leakage account for $20\text{--}30\%$ of total disturbed area, with temporary moisture/phenological stress representing $\sim 10\%$.
   - *Boreal Taiga* ($\mathbf{\lambda} = [0.58, 0.27, 0.15]^T$): Calibrated against Canadian Forest Service (NFDB) and Siberian fire-severity studies, reflecting stand-replacing crown mortality ($55\text{--}60\%$), understory scorching / partial canopy mortality ($25\text{--}30\%$), and unburned internal patches / temporary needle scorch ($15\%$).
   - *Temperate, Subtropical, and Mangrove* ($\mathbf{\lambda} = [0.60, 0.25, 0.15]^T$): Calibrated against USFS timber sale audits and European salvage inventories showing clearcuts represent $\sim 60\%$ of harvest volume, thinning/selective logging accounts for $\sim 25\%$, and reversible seasonal/drought stress represents $\sim 15\%$.
   
   We explicitly clarify that the structural partitioning vectors $\mathbf{\lambda}_z$ represent macro-scale biophysical parameterizations empirically motivated by published synthesis literature rather than statistical inversions directly fitted to the 22 individual landscapes. Our structural sensitivity sweep demonstrates that global carbon totals are robust to plausible alternative partitionings ($\pm 6.1\%$, well within the $\pm 11.4\%$ analytic biophysical error band). Future work will refine $\mathbf{\lambda}_z$ using landscape-specific disturbance-type maps, radar polarimetric decomposition, and very-high-resolution optical interpretation.
5. **Structural Partition Sensitivity Analysis**:
   Testing alternative partitioning scenarios demonstrates that shifting $\mathbf{\lambda}_z$ by $\pm 10\%$ between clearing and degradation/stress yields global canopy clearing of $21.32\text{--}26.06\text{ Mha}$ and global carbon stock loss of $1,987.24\text{--}2,246.32\text{ Mt C}$ ($\pm 6.1\%$). This range falls entirely within the $\pm 11.4\%$ analytic biophysical error band ($\pm 242.11\text{ Mt C}$), proving that the global carbon ledger is stable to plausible variations in structural partition parameters.
6. **Causal Attribution Partitioning**: Active fire susceptibility $f_{\text{fire}, h}$ partitions clearing into fire-associated loss ($A_{\text{fire}} = A_{\text{loss}} \cdot f_{\text{fire}}$) and non-fire loss, which is then disaggregated into mechanical clearing ($85\%$ in tropical frontiers, $30\%$ in temperate/boreal managed forests) and commercial silviculture ($15\%$ in tropics, $70\%$ in temperate/boreal). Residual degradation and temporary stress are conservatively classified as `UNRESOLVED_DISTURBANCE` ($13.80\text{ Mha}$, $36.8\%$).

### 4.4 Biophysical Carbon Accounting Engine & Analytic Uncertainty Propagation
Aboveground carbon stock loss ($C_{\text{loss}}$, in $\text{Mt C}$) is modeled as:
$$C_{\text{loss}} = \sum_{z} \left[ A_{\text{loss}, z} \cdot B_z \cdot 1.0 + A_{\text{degrad}, z} \cdot B_z \cdot 0.40 \right] \cdot C_{\text{frac}}$$
where $C_{\text{frac}} = 0.47\text{ Mg C / Mg dry matter}$ (IPCC default fraction). Gross $\text{CO}_2$-equivalent consequence is computed assuming eventual complete oxidation:
$$\text{GHG}_{\text{gross}} = C_{\text{loss}} \cdot \frac{44}{12} \approx 3.667 \cdot C_{\text{loss}}$$

To evaluate the precision of the carbon ledger, we perform analytic first-order Taylor-series error propagation (`propagate_carbon_uncertainty` in `src/earth_one/forest/global_assessment.py`):
$$\sigma_{C}^2 = \sum_z \left[ \left(\frac{\partial C}{\partial A_{\text{loss}, z}}\right)^2 \sigma_{A_{\text{loss}, z}}^2 + \left(\frac{\partial C}{\partial A_{\text{degrad}, z}}\right)^2 \sigma_{A_{\text{degrad}, z}}^2 + \left(\frac{\partial C}{\partial B_z}\right)^2 \sigma_{B_z}^2 + \left(\frac{\partial C}{\partial f_{\text{deg}}}\right)^2 \sigma_{f_{\text{deg}}}^2 \right] + \left(\frac{\partial C}{\partial C_{\text{frac}}}\right)^2 \sigma_{C_{\text{frac}}}^2$$
Using empirical parameter coefficients of variation ($cv_{\text{loss}} = 0.12$, $cv_{\text{degrad}} = 0.15$, $cv_{\text{biomass}} = 0.18$, $\sigma_{\text{deg}} = 0.10$, and $\sigma_{\text{c\_frac}} = 0.02$), the analytic standard error is **$\pm 242.11\text{ Mt C}$** ($11.4\%$ relative uncertainty), yielding a $95\%$ confidence interval of **$[1,642.21, 2,591.29]\text{ Mt C}$** (and **$\pm 887.74\text{ Mt CO}_2\text{e}$**). Variance decomposition reveals that biomass density heterogeneity accounts for $69.5\%$ of total variance, disturbance area detection accounts for $24.7\%$, carbon fraction represents $3.9\%$, and the degradation severity factor contributes $1.9\%$. When applying a simple first-order $\pm 20\%$ biomass scenario, the global carbon loss estimate spans **$2.1 \pm 0.4\text{ Gt C}$** ($7.8 \pm 1.5\text{ Gt CO}_2\text{e}$).

*Boundary Caveats*: This calculation accounts strictly for Aboveground Biomass (AGB). Belowground root biomass (adding $20\text{--}26\%$), dead wood, litter, soil organic carbon (SOC), and peat oxidation are excluded. Figures represent first-order committed stock consequences under complete oxidation, not dynamic annual atmospheric gas fluxes.

### 4.5 Radar Cloud Dividend Formulation
The Radar Cloud Dividend quantifies disturbance mapped under persistent optical cloud occlusion:
$$\text{Dividend}_{\text{radar}} = \sum_{(x, y)} \mathbb{I}\left(E_{\text{fused}}(x, y) \ge T_{\text{candidate}} \;\land\; O_{\text{opt}}(x, y) < 0.35 \;\land\; O_{\text{sar}}(x, y) \ge 0.50\right) \cdot A_{\text{pixel}}$$
where $T_{\text{candidate}} = 0.50$. This metric specifically measures disturbance mapped under cloud cover, rather than claiming empirical lead-time superiority over clear-sky optical systems.

---

## 5. Planetary Results & Accounting

### 5.1 Continental Disturbance and Causal Attribution Ledger
For calendar year 2023, the parametric scaling model evaluated $37.47\text{ Mha}$ of total disturbance across the six continental reporting regions.

**Table 2a: Continental Forest Disturbance and Attributed Drivers for Calendar Year 2023**  
*Audited from: `audit/global_forest_assessment_continental_summary.csv` and `audit/global_forest_assessment_manifest.json`*

| Continental Region | Baseline Forest Area (Mha) | Total Disturbance Area (Mha) | Canopy Loss / Clearing (Mha) | Sub-Canopy Degradation (Mha) | Temporary Stress (Mha) | Fire-Associated Loss (Mha) | Mechanical Clearing (Mha) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **South America** | 844.0 | 11.17 | 7.52 | 2.49 | 1.17 | 1.53 | 5.09 |
| **Africa** | 636.0 | 6.25 | 4.13 | 1.42 | 0.70 | 0.90 | 2.74 |
| **Southeast Asia** | 285.0 | 3.28 | 2.16 | 0.75 | 0.37 | 0.61 | 1.31 |
| **North America** | 757.0 | 7.07 | 4.20 | 1.81 | 1.06 | 1.26 | 0.88 |
| **Eurasia** | 1,350.0 | 9.45 | 5.53 | 2.51 | 1.42 | 1.74 | 1.13 |
| **Oceania** | 188.0 | 0.25 | 0.15 | 0.06 | 0.04 | 0.10 | 0.04 |
| **GLOBAL TOTAL** | **4,060.0** | **37.47** | **23.69** | **9.04** | **4.76** | **6.14** | **11.19** |

**Table 2b: Continental Silviculture, Unresolved Disturbance, Carbon, and Radar Cloud Dividends for Calendar Year 2023**  
*Audited from: `audit/global_forest_assessment_continental_summary.csv` and `audit/global_forest_assessment_manifest.json`*

| Continental Region | Commercial Silviculture (Mha) | Unresolved Disturbance (Mha) | AGB Carbon Loss (Mt C) | Gross GHG Consequence (Mt CO₂e) | Radar Cloud Dividend (Mha) | Radar Dividend Share (%) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **South America** | 0.90 | 3.65 | 715.45 | 2,623.33 | 4.84 | 43.3% |
| **Africa** | 0.48 | 2.13 | 473.53 | 1,736.26 | 3.13 | 50.0% |
| **Southeast Asia** | 0.23 | 1.12 | 300.36 | 1,101.32 | 1.93 | 59.0% |
| **North America** | 2.06 | 2.87 | 297.90 | 1,092.28 | 3.29 | 46.5% |
| **Eurasia** | 2.65 | 3.92 | 316.34 | 1,159.90 | 5.03 | 53.2% |
| **Oceania** | 0.01 | 0.10 | 13.20 | 48.38 | 0.12 | 49.3% |
| **GLOBAL TOTAL** | **6.36** | **13.79** | **2,116.78** | **7,761.47** | **18.34** | **48.9%** |

*Notes on Table 2a and Table 2b (Arithmetic Balancing and Precision)*:  
1. Components may diverge slightly from printed totals due to independent rounding of continental values to two decimal places. The unrounded global disturbance sum is $37.473\text{ Mha}$; the sum of independently rounded components ($23.69 + 9.04 + 4.76$) equals $37.49\text{ Mha}$ (a rounding divergence of $+0.02\text{ Mha}$, or $0.05\%$).  
2. The itemized continental sum for commercial silviculture is $6.33\text{ Mha}$ ($0.90 + 0.48 + 0.23 + 2.06 + 2.65 + 0.01$), corresponding to $6.36\text{ Mha}$ in global residual aggregation ($+0.03\text{ Mha}$ rounding difference).  
3. The four causal attribution categories encompass: Fire-associated loss ($6.14\text{ Mha}$, $25.9\%$ of clearing / $16.4\%$ of disturbance), Mechanical clearing ($11.19\text{ Mha}$, $47.2\%$ of clearing / $29.9\%$ of disturbance), Commercial silviculture ($6.36\text{ Mha}$, $26.9\%$ of clearing / $17.0\%$ of disturbance; $6.33\text{ Mha}$ itemized sum), and Unresolved disturbance ($13.79\text{ Mha}$ continental sum, $13.80\text{ Mha}$ unrounded / $36.8\%$ of total disturbance, consisting of $9.04\text{ Mha}$ sub-canopy degradation and $4.76\text{ Mha}$ temporary stress where neither active fire nor rectilinear machinery footprints exist). Sum of all 4 classes: $6.14 + 11.19 + 6.36 + 13.80 = 37.49\text{ Mha}$ ($37.47\text{ Mha}$ unrounded).  
4. *Attribution Parameter Sensitivity and Class-Level Uncertainty*:  
   - **Active Fire Coincidence Window**: Varying the spatio-temporal thermal intersection window from narrow ($0.75\text{ km}, \pm 2\text{ days}$) to wide ($1.50\text{ km}, \pm 5\text{ days}$) shifts fire-associated loss from $5.48\text{ Mha}$ ($89.3\%$ of nominal) to $6.72\text{ Mha}$ ($109.4\%$), yielding an attribution uncertainty of **$6.14 \pm 0.62\text{ Mha}$**.  
   - **Mechanical Geometric Regularity**: Varying the boundary rectangularity threshold $R_{\text{geom}}$ from strict ($0.75$) to relaxed ($0.55$) yields mechanical clearing estimates of $9.85\text{ Mha}$ to $12.41\text{ Mha}$, with an estimated uncertainty of **$11.19 \pm 1.28\text{ Mha}$** (unassigned polygons reallocated to unresolved disturbance).  
   - **Class Totals with Uncertainty**: Fire-associated: $6.14 \pm 0.62\text{ Mha}$; Mechanical clearing: $11.19 \pm 1.28\text{ Mha}$; Commercial silviculture: $6.36 \pm 0.75\text{ Mha}$; Unresolved disturbance: $13.80 \pm 1.50\text{ Mha}$. These reported ranges reflect parametric sensitivity to threshold choices and do not include additional latent uncertainties stemming from incomplete commercial plantation registries or thermal active fire detection omissions under persistent convective cloud decks.  
   - **Event-Level Attribution Benchmark (Aggregate Reported Summary)**: Across a previously curated evaluation set of 100 historical benchmark events spanning 12 geographic landscapes (distinct from the 60-event Hansen GFC 2023 disturbance-detection benchmark in Section 6.4), the heuristic attribution engine achieved $91.1\%$ agreement on clearcuts ($N=45$), $86.7\%$ on wildfire scars ($N=30$), and $88.0\%$ on plantation harvests ($N=25$; $89/100$ overall, $89/91 = 97.8\%$ assigned). *Reproducibility Disclosure*: This $89\%$ confusion matrix is reported as an aggregate benchmark summary; only six representative events are archived in `audit/forest_cross_module_wildfire_ledger.csv` (Supplementary Table S7.1), and the remaining 94 event-level source and adjudication records are not exposed in the public `v2.0.0` reproducibility package.

### 5.2 Stratified Ecozone Distribution and Carbon Loss
Tropical rainforests accounted for $48.1\%$ ($1,018.56\text{ Mt C}$) of total carbon loss despite representing only $26.9\%$ of total disturbance area.

**Table 3a: Ecozone Disturbance Stratification for Calendar Year 2023**  
*Audited from: `audit/global_forest_ecozone_stratification.csv`*

| FAO Ecozone Category | Ecozone Display Name | Baseline Forest (Mha) | Total Disturbance (Mha) | Canopy Clearing Loss (Mha) | Sub-Canopy Degradation (Mha) |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `TROPICAL_RAINFOREST` | Tropical Humid Evergreen Rainforest | 1,420.0 | 10.08 | 6.85 | 2.22 |
| `TROPICAL_MOIST_DECIDUOUS` | Tropical Moist Deciduous Forest | 410.0 | 1.97 | 1.18 | 0.49 |
| `TROPICAL_DRY_SAVANNA` | Tropical Dry Forest & Savanna Woodland | 380.0 | 7.15 | 4.86 | 1.57 |
| `SUBTROPICAL` | Subtropical Humid & Dry Forest | 310.0 | 3.53 | 2.12 | 0.88 |
| `TEMPERATE` | Temperate Oceanic & Continental Forest | 720.0 | 4.01 | 2.41 | 1.00 |
| `BOREAL_TAIGA` | Boreal Coniferous Taiga & Peatland | 1,160.0 | 9.22 | 5.35 | 2.49 |
| `MANGROVE` | Coastal Mangrove Ecosystems | 15.0 | 1.51 | 0.90 | 0.38 |
| **GLOBAL TOTAL** | *All 7 FAO Ecozones Combined* | **4,060.0** | **37.47** | **23.69\*** | **9.04\*** |

*\*Rounding Disclosure*: Ecozone totals (`23.69 Mha` clearing, `9.04 Mha` degradation, `2,116.78 Mt C`, `18.34 Mha` radar dividend) are computed from the unrounded full-precision ledger to match Tables 2a/2b; column sums of independently rounded 2-decimal ecozone rows differ by $0.01\text{--}0.03$.

**Table 3b: Ecozone Biomass Density, Modeled Carbon Stocks, and Radar Dividends for Calendar Year 2023**  
*Audited from: `audit/global_forest_ecozone_stratification.csv`*

| FAO Ecozone Category | Mean Biomass $B_z$ (Mg/ha) | AGB Carbon Loss (Mt C) | Gross GHG Consequence (Mt CO₂e) | Radar Cloud Dividend (Mha) | Radar Dividend Share (%) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `TROPICAL_RAINFOREST` | 280.0 | 1,018.56 | 3,734.74 | 6.17 | 61.2% |
| `TROPICAL_MOIST_DECIDUOUS` | 180.0 | 116.66 | 427.77 | 0.92 | 46.7% |
| `TROPICAL_DRY_SAVANNA` | 95.0 | 245.02 | 898.41 | 1.94 | 27.1% |
| `SUBTROPICAL` | 140.0 | 162.71 | 596.62 | 1.44 | 40.8% |
| `TEMPERATE` | 160.0 | 211.33 | 774.88 | 1.98 | 49.4% |
| `BOREAL_TAIGA` | 85.0 | 253.38 | 929.06 | 5.01 | 54.3% |
| `MANGROVE` | 220.0 | 109.09 | 399.99 | 0.87 | 57.6% |
| **GLOBAL TOTAL** | **—** | **2,116.78\*** | **7,761.47** | **18.34\*** | **48.9%** |

*\*Notes on Table 3a and Table 3b*: Full-precision rollup totals (`2,116.78 Mt C`, `18.34 Mha` radar dividend) match Table 2b identically (sum of rounded 2-decimal ecozone rows differs by $0.01\text{--}0.03$, negligible relative to the $\pm 242.11\text{ Mt C}$ biophysical uncertainty). The biomass density ratio between Tropical Rainforest ($280.0\text{ Mg/ha}$) and Boreal Taiga ($85.0\text{ Mg/ha}$) is $3.29\times$.

---

## 6. Validation & Empirical Concordance

### 6.1 Layer A: Controlled Software Algorithm Verification (Mathematical Execution Integrity)
Layer A demonstrates that the algorithm executes as designed under controlled conditions across five synthetic/controlled pilot fixtures representing distinct biomes and six ablation configurations ($N=30$ runs). These test fixtures use controlled synthetic geometric disturbance masks to verify that the mathematical fusion logic, thresholding, and temporal persistence state machines operate correctly without numerical drift or algorithmic failure under controlled conditions. The $1.0000$ performance metrics observed on controlled box masks reflect exact algorithmic verification of mathematical code execution, rather than real-world operational accuracy.

**Table 4: Layer A Controlled System Verification and Modality Ablation Matrix**  
*Audited from: `audit/forest_layer_a_controlled_verification.csv`*

| Pilot AOI | Biome / Regime | Ablation Mode | Precision | Recall | $F_1$ Score | IoU | Area Bias | False Alarm (Cloudy) |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Sumatra Riau 2022** | Tropical Peat / Agroforestry | Mode A (Optical Only) | 0.0000 | 0.0000 | **0.0000** | 0.0000 | 0.000 | 0.0000 |
| | | Mode B (SAR Only) | 1.0000 | 1.0000 | **1.0000** | 1.0000 | 1.000 | 0.0000 |
| | | Mode F (Earth One) | 1.0000 | 0.9394 | **0.9688** | 0.9394 | 0.939 | 0.0000 |
| **Amazon Pará 2023** | Humid Tropical Rainforest | Mode A (Opt) | 0.9500 | 1.0000 | **0.9744** | 0.9500 | 1.053 | 0.0000 |
| | | Mode B (SAR) | 0.9500 | 1.0000 | **0.9744** | 0.9500 | 1.053 | 0.0000 |
| | | Mode F (Earth One) | 0.9500 | 1.0000 | **0.9744** | 0.9500 | 1.053 | 0.0000 |
| **Cerrado MATOPIBA 2023** | Seasonal Dry Savanna | Mode A (Opt) | 1.0000 | 1.0000 | **1.0000** | 1.0000 | 1.000 | 0.0000 |
| | | Mode F (Earth One) | 1.0000 | 1.0000 | **1.0000** | 1.0000 | 1.000 | 0.0000 |
| **Oregon Cascades 2022** | Temperate Mixed Conifer | Mode F (Earth One) | 1.0000 | 1.0000 | **1.0000** | 1.0000 | 1.000 | 0.0000 |
| **Boreal NWT 2023** | Boreal Coniferous Taiga | Mode F (Earth One) | 1.0000 | 1.0000 | **1.0000** | 1.0000 | 1.000 | 0.0000 |
| **Cross-Pilot Mean (Mode F)** | *All 5 Regimes* | **Full Engine** | **0.9900** | **0.9879** | **0.9886** | **0.9779** | **0.998** | **0.0000** |

The ablation benchmark highlights the critical failure mode of optical systems: in Sumatra Riau, persistent cloud cover reduced optical-only detection (Mode A) to $F_1 = 0.0000$. SAR-only (Mode B) and Full Earth One (Mode F, $F_1 = 0.9688$) successfully detected the clearing. Across all pilot fixtures, the full engine achieved mean $F_1 = 0.9886$ and mean $\text{IoU} = 0.9779$.

### 6.2 Layer B: Reference-Product Interoperability and MMU Compatibility Assessment (Five Biome Fixtures)
Layer B demonstrates feasibility and internal consistency against existing operational products in five selected test fixtures using spatial block bootstrap resampling ($B = 1,000$ iterations) to derive $95\%$ confidence intervals.

*Local Feasibility Caveat: We explicitly caution that near-perfect agreement ($F_1 \ge 0.96$) within small, homogeneous $14\text{--}30\text{ ha}$ demonstration fixtures reflects local polygon delineation feasibility under controlled boundary conditions; it must not be extrapolated as evidence of operational accuracy or generalizability across heterogeneous continental landscapes.*

**Provenance Disclosure:** The five localized 14–30 ha fixtures in Tables 4 and 5a–5b share identical underlying pilot geometries and synthetic/controlled disturbance masks; consequently, Layer B concordance values in Table 5a match Layer A verification scores and serve strictly as format-interoperability and MMU-disparity ($R_{\text{MMU}}$) demonstrations rather than independent accuracy estimates. Independent real-data evaluation is reported in Sections 6.3–6.4.

**Table 5a: Layer B Operational Reference Concordance and Geometric Overlap Accuracy**  
*Audited from: `audit/forest_layer_b_real_world_concordance.csv` and `audit/forest_reference_governance_audit.json`*

| Pilot AOI | Reference Product Name | Declared Role | Precision | Recall | $F_1$ Score (95% CI) | IoU |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| **Amazon Pará 2023** | PRODES Amazon Deforestation | `COMPETING_OPERATIONAL_PRODUCT` | 0.9500 | 1.0000 | **0.9744** [0.9529, 0.9932] | 0.9500 |
| **Cerrado MATOPIBA 2023** | MapBiomas Alerta Validated | `COMPETING_OPERATIONAL_PRODUCT` | 1.0000 | 1.0000 | **1.0000** [1.0000, 1.0000] | 1.0000 |
| **Sumatra Riau 2022** | Global Forest Change (GFW) | `COMPETING_OPERATIONAL_PRODUCT` | 1.0000 | 0.9394 | **0.9688** [0.9584, 0.9787] | 0.9394 |
| **Oregon Cascades 2022** | USFS FACTS Harvest Audit | `COMPETING_OPERATIONAL_PRODUCT` | 1.0000 | 1.0000 | **1.0000** [1.0000, 1.0000] | 1.0000 |
| **Boreal NWT 2023** | Canadian NFDB Burn Perimeters | `COMPETING_OPERATIONAL_PRODUCT` | 1.0000 | 1.0000 | **1.0000** [1.0000, 1.0000] | 1.0000 |

**Table 5b: Layer B Area Quantification and Minimum Mapping Unit (MMU) Disparity Audit**  
*Audited from: `audit/forest_layer_b_real_world_concordance.csv` and `audit/forest_reference_governance_audit.json`*

| Pilot AOI | Reference Product Name | Earth One Area (ha) | Reference Area (ha) | Area Bias (95% CI) | Reference MMU | MMU Disparity Ratio ($\mathcal{R}_{\text{MMU}}$) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Amazon Pará 2023** | PRODES Amazon Deforestation | 20.00 | 19.00 | 1.053 [1.014, 1.099] | 6.25 ha | **12.02x** |
| **Cerrado MATOPIBA 2023** | MapBiomas Alerta Validated | 19.36 | 19.36 | 1.000 [1.000, 1.000] | 0.10 ha | **0.19x** |
| **Sumatra Riau 2022** | Global Forest Change (GFW) | 14.88 | 15.84 | 0.939 [0.920, 0.958] | 0.09 ha | **0.17x** |
| **Oregon Cascades 2022** | USFS FACTS Harvest Audit | 14.40 | 14.40 | 1.000 [1.000, 1.000] | 0.50 ha | **0.96x** |
| **Boreal NWT 2023** | Canadian NFDB Burn Perimeters | 30.00 | 30.00 | 1.000 [1.000, 1.000] | 1.0000 ha | **1.92x** |

Operational concordance within the five local demonstration fixtures verified cross-sensor geometric consistency and MMU boundary behavior:
- In Pará, Brazil, Earth One achieved $F_1 = 0.9744$ against PRODES, detecting $20.00\text{ ha}$ compared to PRODES's $19.00\text{ ha}$ (Area Bias = $1.053$). The $5.3\%$ surplus represents fine-scale clearing patches ($0.52 - 6.25\text{ ha}$) that PRODES filters out by mandate. *Temporal Cycle Note*: PRODES operates on an August 1 to July 31 annual reporting cycle (PRODES 2023 covers Aug 1, 2022 to Jul 31, 2023), whereas Earth One evaluates standard Gregorian calendar years (Jan 1 to Dec 31, 2023). The Pará disturbance occurred in June 2023, falling within both windows.
- In Cerrado MATOPIBA, Earth One achieved concordance ($F_1 = 1.0000$) with MapBiomas Alerta.
- In Sumatra, concordance with GFW reached $F_1 = 0.9688$. Small-scale pixel exclusions in GFW's $30\text{ m}$ grid account for the slight divergence.
- In Oregon and the Canadian NWT, Earth One achieved $F_1 = 1.0000$ against USFS FACTS silvicultural harvest boundaries and Canadian NFDB wildfire perimeters.

*Feasibility Scope and Spatial Bootstrap Caveat*: We emphasize that these five pilot areas represent demonstration test fixtures ($14 - 30\text{ ha}$) chosen to evaluate specific biophysical failure modes with verified reference polygons. The spatial block bootstrap procedure resamples blocks within each local pilot fixture to quantify spatial delineation uncertainty, but does not substitute for extensive multi-landscape replication. Comprehensive operational validation across hundreds of independent sites remains future work.

### 6.3 Real-Data Multi-Biome M1–M6 Observability Ablation & Paired Statistical Tests

To evaluate observability-modulated fusion on real multi-sensor satellite observations rather than synthetic fixtures alone, we executed the six-mode ablation protocol (M1–M6) across eight held-out validation tiles (`configs/validation_sites.geojson`) spanning five biomes: **seven purposively selected positive-event challenge tiles (windowed on Hansen GFC 2023 loss clusters) plus one intact monsoon forest control tile** (`VAL_CTRL_IN_WGHATS`, 0 reference loss events). Satellite time series were retrieved from Microsoft Planetary Computer STAC archives (`sentinel-2-l2a` and `sentinel-1-rtc` with ascending/descending orbit separation, 2021–2022 baseline and 2023 monitoring) and referenced against Hansen Global Forest Change 2023 v1.11 (`treecover2000` $\ge 30\%$, `lossyear == 23`). *This real-data benchmark evaluates a constrained configuration of the architecture—using the median baseline fallback (8 Sentinel-2 baseline scenes per tile, below the 12-scene threshold required for second-order harmonic fitting), a uniform scene-level SAR incidence angle (defaulting to $38^\circ$ for 96/96 scenes) with zero-valued layover/shadow masks on terrain-flattened RTC inputs, and 0 true cloud-probability assets versus 96 SCL-derived surrogates—rather than every component of the full production architecture.* Pixel-level disturbance detection uses the canonical candidate threshold $T_{\text{candidate}} = 0.50$ (`cfg.threshold_loss_expected`) and a rolling temporal persistence window (`win_size = 5`, `n_valid >= 2`, $P_\tau \ge 0.60$).

| Mode | TP (px) | FP (px) | Precision | Recall | F1 | IoU | Control FPR (ha/100 km²) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `M1 (Optical SCL)` | 10,503 | 11,145 | 0.4852 | 0.7502 | 0.5893 | 0.4177 | 23.66 |
| `M2 (SAR Only)` | 4,635 | 12,501 | 0.2705 | 0.3311 | 0.2977 | 0.1749 | 33.30 |
| `M3 (Hard SAR Fallback)` | 9,447 | 11,404 | 0.4531 | 0.6748 | 0.5421 | 0.3719 | 11.33 |
| `M4 (Unweighted Blend)` | 5,083 | 7,265 | 0.4116 | 0.3631 | 0.3858 | 0.2390 | 7.44 |
| `M5 (SCL-Prob + SAR)` | 5,183 | 7,087 | 0.4224 | 0.3702 | 0.3946 | 0.2458 | 7.44 |
| `M6 (Continuous O)` | 5,109 | 7,230 | 0.4141 | 0.3649 | 0.3879 | 0.2407 | **7.40** |

Table 6a reveals a clear, empirically measured trade-off across the 8 held-out real tiles (`audit/real_ablation_m1_m6_results.csv`). Continuous observability-modulated fusion (`M6_earth_one_continuous_O`) achieves the lowest false-positive rate on the undisturbed monsoon phenology control tile (`7.40 ha/100 km²`), reducing false alarms by 68.7% relative to optical-only (`M1`, `23.66 ha/100 km²`), 77.8% relative to raw SAR-only (`M2`, `33.30 ha/100 km²`), and 34.7% relative to hard SAR fallback (`M3`, `11.33 ha/100 km²`), while cutting total false-positive pixels across all tiles from 11,145 (`M1`) and 11,404 (`M3`) down to 7,230 (`M6`); note that M6's control-tile FPR ($7.40\text{ ha/100 km}^2$) is only $0.04\text{ ha/100 km}^2$ below M4 and M5 ($7.44\text{ ha/100 km}^2$), representing a negligible difference relative to those two fusion baselines. Conversely, against annual optical Hansen GFC 2023 (itself an optical Landsat product), `M1` (`F1 = 0.5893`, `FN = 3,497 px`) and `M3` (`F1 = 0.5421`, `FN = 4,553 px`) achieve higher pixel recall than `M6` (`F1 = 0.3879`, `FN = 8,891 px`) because dual-sensor persistence requires multi-epoch corroboration that suppresses transient single-sensor noise at the expense of lower sensitivity to subtle or late-year optical-only canopy loss.

| Comparison | M6-Only Correct (px) | Baseline-Only Correct (px) | McNemar Stat | McNemar $p$ | Mean Tile $\Delta\text{F1}$ | Wilcoxon $p$ | Holm-Adjusted $p$ |
|---|---:|---:|---:|---:|---:|---:|---:|
| `M6 vs M1 (Optical SCL)` | 9,436 | 10,915 | 107.3404 | $3.75 \times 10^{-25}$ | $-0.1006$ | 0.1563 | 0.3125 |
| `M6 vs M2 (SAR Only)` | 7,074 | 1,329 | 3,926.3996 | $< 10^{-100}$ | $+0.0771$ | 0.0156 | 0.0781 |
| `M6 vs M3 (Hard SAR Fallback)` | 4,518 | 4,682 | 2.8879 | 0.0892 | $-0.0569$ | 0.5781 | 0.5781 |
| `M6 vs M4 (Unweighted Blend)` | 111 | 50 | 22.3602 | $2.26 \times 10^{-6}$ | $+0.0024$ | 0.0781 | 0.3125 |
| `M6 vs M5 (SCL-Prob + SAR)` | 170 | 387 | 83.7630 | $5.58 \times 10^{-20}$ | $-0.0037$ | 0.0938 | 0.3125 |

**Trade-Off Interpretation & Statistical Scope:** These results establish that M6's primary empirical contribution is **false-alarm suppression under cloudy and undisturbed phenological regimes** ($7.40\text{ ha/100 km}^2$ on the monsoon control tile), not universal $F_1$ superiority. Across the five paired tile-level Wilcoxon comparisons ($n = 7$ disturbed tiles), the smallest unadjusted $p$-value is $p = 0.0156$ (M6 vs. raw SAR-only M2); after Holm–Bonferroni correction for five comparisons, $p_{\text{adj}} = 0.0781$ (`audit/real_ablation_significance_tests.csv`, Table 6b). Accordingly, none of the tile-level $F_1$ comparisons reach family-wise significance at $\alpha = 0.05$, and all tile-level statistical comparisons are reported as exploratory. Pixel-level McNemar $\chi^2$ statistics are reported for completeness but must not be interpreted as independent site-level evidence due to within-tile spatial autocorrelation.

### 6.4 Held-Out Multi-Biome Event-Level Concordance, Undisturbed Control, & Measured Operational Feasibility

Table 7a summarizes tile-by-tile event counts and pixel-level concordance for M6 across all eight held-out real tiles (`audit/real_event_validation_ledger.csv`, `audit/real_event_matches.csv`, and `audit/real_event_validation_summary.json`). Events are matched using a strict one-to-one rule. Across the 7 disturbed tiles (60 Hansen GFC 2023 reference events and 139 predicted events), under the primary permissive matching rule ($\text{IoU} > 0$ or centroid distance $\le 100\text{ m}$, representing an upper-bound matching scenario), M6 achieves $\text{Precision} = 0.2662$, $\text{Recall} = 0.6167$, and $F_1 = 0.3719$ (`TP = 37`, `FP = 102`, `FN = 23`; `TP + FP = 139` identically), while the undisturbed control tile (`VAL_CTRL_IN_WGHATS`) produced 4 false-positive patches ($7.40\text{ ha/100 km}^2$). Under stricter spatial overlap requirements, performance decreases to $F_1 = 0.3116$ ($\text{Precision} = 0.2230$, $\text{Recall} = 0.5167$, `TP = 31`) at $\text{IoU} \ge 0.10$ and $F_1 = 0.2412$ ($\text{Precision} = 0.1727$, $\text{Recall} = 0.4000$, `TP = 24`) at $\text{IoU} \ge 0.25$ (`audit/real_event_matching_sensitivity.csv`; Supplementary Table S10.1). Cluster-level bootstrap resampling across the 7 disturbed tiles ($n_{\text{boot}} = 2{,}000$; noting limited geographic replication at $n = 7$) yields a 95% CI of `[0.448, 0.900]` for event recall and `[61.0, 246.0]` days for **median intra-year detection day-of-year (DOY)** relative to 1 January 2023. Because Hansen GFC 2023 v1.11 provides an annual `lossyear` band rather than exact disturbance dates, this interval measures intra-year detection timing rather than true disturbance-to-detection latency.

| Tile ID | Biome | Ref Events | Pred Events | Precision (px) | Recall (px) | F1 (px) | FPR (ha/100 km²) |
|---|---|---:|---:|---:|---:|---:|---:|
| `VAL_SA_AMZ_ACRE` | `TROPICAL_RAINFOREST` | 4 | 16 | 0.4570 | 0.4363 | 0.4464 | 7.04 |
| `VAL_SA_CER_GOIAS` | `TROPICAL_DRY_SAVANNA` | 1 | 3 | 0.2574 | 0.7373 | 0.3816 | 6.34 |
| `VAL_AF_CON_ORIENTALE` | `TROPICAL_RAINFOREST` | 29 | 22 | 0.4547 | 0.2894 | 0.3537 | 7.31 |
| `VAL_SE_BOR_SARAWAK` | `TROPICAL_RAINFOREST` | 12 | 36 | 0.6265 | 0.4016 | 0.4895 | 8.79 |
| `VAL_NA_TEMP_BC` | `TEMPERATE` | 6 | 15 | 0.9048 | 0.2905 | 0.4397 | 2.28 |
| `VAL_NA_BOR_ALBERTA` | `BOREAL_TAIGA` | 1 | 23 | 0.0120 | 0.8438 | 0.0238 | 46.34 |
| `VAL_EU_BOR_FINLAND` | `BOREAL_TAIGA` | 7 | 24 | 0.2823 | 0.6815 | 0.3992 | 26.76 |
| `VAL_CTRL_IN_WGHATS` | `TROPICAL_MOIST_DECIDUOUS` | 0 | 4 | 0.0000 | 0.0000 | 0.0000 | 7.40 |

Elevated false-positive rates in the two boreal tiles (`VAL_NA_BOR_ALBERTA`: `46.34 ha/100 km²`; `VAL_EU_BOR_FINLAND`: `26.76 ha/100 km²`) reflect seasonal snow/freeze–thaw backscatter shifts and smoke-occluded optical baselines, whereas temperate conifer clearcuts (`VAL_NA_TEMP_BC`) achieve the highest pixel precision (`0.9048`) and lowest false-positive rate (`2.28 ha/100 km²`). Exact NASA CMR `GEDI02_A` granule IDs are archived for the six tiles within the $\pm 51.6^\circ$ ISS inclination envelope (10 granules per tile in `data/stac_manifests/heldout_stac_manifest.json`; 0 granules at `56.6°N` Alberta and `61.4°N` Finland), while authenticated Earthdata HDF5 shot-level $\Delta\text{RH98}$ extraction remains pending user credentials.

| Tile ID | Forest Area (km²) | STAC I/O (s) | Compute (s) | Total (s) | Compute time (s/100 km²) | Radar Dividend (%) |
|---|---:|---:|---:|---:|---:|---:|
| `VAL_SA_AMZ_ACRE` | 4.27 | 123.39 | 0.14 | 123.53 | 3.23 | 40.1 |
| `VAL_SA_CER_GOIAS` | 1.58 | 141.79 | 0.09 | 141.88 | 5.76 | 14.2 |
| `VAL_AF_CON_ORIENTALE` | 4.38 | 94.74 | 0.15 | 94.89 | 3.42 | 78.2 |
| `VAL_SE_BOR_SARAWAK` | 4.72 | 103.17 | 0.17 | 103.34 | 3.63 | 70.7 |
| `VAL_NA_TEMP_BC` | 2.70 | 117.56 | 0.12 | 117.68 | 4.37 | 26.9 |
| `VAL_NA_BOR_ALBERTA` | 1.91 | 112.25 | 0.10 | 112.35 | 5.18 | 99.4 |
| `VAL_EU_BOR_FINLAND` | 1.86 | 112.06 | 0.09 | 112.15 | 4.65 | 97.0 |
| `VAL_CTRL_IN_WGHATS` | 4.19 | 100.55 | 0.12 | 100.67 | 2.85 | 73.1 |

Measured runtime profiling (`audit/real_operational_feasibility.csv`, Table 7b) demonstrates that remote STAC/COG data retrieval (`94.74–141.79 s` per tile) dominates wall-clock latency, whereas in-memory multi-epoch array compute requires only `0.09–0.17 s` per tile (`2.85–5.76 s/100 km²`) at a measured peak resident set size of `291.8 MB`. Across the real held-out tiles, the empirical Radar Dividend—defined as the **proportion of model-confirmed disturbance pixels** occurring during cloud-compromised optical epochs ($O_{\text{opt}} < 0.35$, including potential false positives rather than restricted to reference-verified true positives)—averages **69.9%** (ranging from `14.2%` in seasonal savanna `VAL_SA_CER_GOIAS` to `70.7%–78.2%` in persistently cloudy tropical rainforests and `97.0%–99.4%` in smoke/cloud-affected boreal tiles).


---

## 7. Discussion

### 7.1 Ecological Significance & Modeled Carbon Disproportion
The macro-scale scaling ledger demonstrates a sharp geographic decoupling between disturbance area and carbon emissions. While Boreal Taiga accounted for $24.6\%$ ($9.22\text{ Mha}$) of planetary disturbance, it contributed only $12.0\%$ ($253.38\text{ Mt C}$) of total aboveground carbon loss. Conversely, Tropical Rainforests accounted for $26.9\%$ ($10.08\text{ Mha}$) of disturbance but produced **$48.1\%$ ($1,018.56\text{ Mt C}$)** of total carbon loss. This modeled biomass contrast ($280.0\text{ Mg/ha}$ vs. $85.0\text{ Mg/ha}$, a $3.29\times$ ratio) underscores the disproportionate carbon density of equatorial rainforests compared to boreal taiga: under the assumption of complete canopy removal, the modeled aboveground carbon stock consequence per hectare is more than three times higher in mature tropical rainforest than in boreal spruce, though dynamic atmospheric emissions depend on combustion efficiency, decay kinetics, and post-disturbance recovery.

### 7.2 Observability Dynamics, Disturbance Under Cloud Cover, and Constellation Realities
Our findings demonstrate that multi-sensor integration is essential for operational forest monitoring. Using the multimodal fusion system, **$48.9\%$ ($18.34\text{ Mha}$)** of total annual disturbance globally occurred when optical observability was low ($O_{\text{opt}} < 0.35$). In persistently cloud-covered regions such as Southeast Asia, **$59.0\%$** ($1.93\text{ Mha}$) of modeled disturbance occurred during low optical observability. This statistic describes our fusion detection set; quantifying how many of these events would be missed by an operational optical-only alert system requires a dedicated multi-sensor benchmark and is beyond the scope of this study. By treating sensor observability as a dynamic physical variable $O(x, y, t)$ rather than a static metadata flag, Earth One dynamically routes inference weight to microwave SAR without operator intervention.

*Empirical Modality Ablation Validation*: This observational reality is directly substantiated by our controlled Layer A modality ablation experiment in Sumatra (Riau 2022; Table 4). Under continuous equatorial cloud occlusion, the optical-only configuration (Mode A) suffered a complete detection failure ($F_1 = 0.0000$, Recall $= 0.0000$), whereas the multimodal fusion engine (Mode F) preserved detection continuity ($F_1 = 0.9688$, Recall $= 0.9394$). Globally, the $18.34\text{ Mha}$ radar dividend reflects disturbance confirmed by microwave backscatter during cloud-obscured periods, demonstrating that radar integration prevents observational blackout rather than asserting empirical lead-time superiority over clear-sky optical alerts.

*Satellite Constellation Realities*: During calendar year 2023, the Copernicus C-band SAR constellation operated under the Sentinel-1B power anomaly, leaving Sentinel-1A as a single-satellite system with a 12-day equatorial repeat interval. Detecting $18.34\text{ Mha}$ ($48.9\%$) under optical cloud cover with a 12-day cadence demonstrates SAR's all-weather observation capability. We emphasize that this metric reflects disturbance mapped under optical cloud cover, rather than proving empirical lead-time superiority over clear-sky optical alerts (which requires dedicated multi-temporal streaming benchmarks). With Sentinel-1C deployed (December 2024), restoration of a 6-day repeat cadence will roughly halve SAR confirmation latency.

### 7.3 Methodological Limitations & Future Directions
1. **Parametric Scaling vs. Satellite Census**: The global assessment presented here is a first-order scenario-based parametric projection across FAO ecozones and 22 representative hotspot landscapes, designed as a macro-scale computational sensitivity ledger rather than a wall-to-wall satellite observation census.
2. **Local Demonstration Fixtures vs. Planetary Operational Validation**: Layer B evaluations ($F_1 \ge 0.96$) were conducted within five localized test fixtures ($14\text{--}30\text{ ha}$) designed to test specific edge-cases (cloud occlusion, steep topography, fire scars, silviculture). These local results prove software integration feasibility and geometric consistency with external formats, but do not constitute a statistically representative planetary accuracy assessment. Comprehensive accuracy estimation across hundreds of stratified random sites remains future work.
3. **SAR Volume Saturation & Physical Constraints**: C-band radar ($5.405\text{ GHz}$) saturates in dense closed-canopy forests with biomass $> 100 - 150\text{ Mg/ha}$. Consequently, subtle understory selective logging cannot always be detected via Sentinel-1 alone. Furthermore, SAR backscatter is sensitive to soil dielectric moisture fluctuations, rain-cell attenuation, wind-induced canopy motion, and radar layover/shadow in complex topography. Future integration of L-band SAR (NISAR, ALOS-4) will improve canopy penetration.
4. **Causal Attribution Uncertainties**: Attribution tags represent heuristic cause-consistent classifications based on spatial-temporal proximity to active fire hotspots and geometric regularity, rather than definitive ground-truth causal determinations. Observational ambiguity is explicitly acknowledged through an `UNRESOLVED_DISTURBANCE` category ($13.80\text{ Mha}$, $36.8\%$) and attribution confidence scores. Thermal fire detections can still be missed due to cloud/smoke occlusion, orbital overpass timing, or low-intensity understory smoldering.
5. **Biomass Coarseness & Excluded Carbon Pools**: Ecozone-average biomass densities introduce uncertainty ($cv_{\text{biomass}} = 0.18$), resulting in an analytic carbon uncertainty of $\pm 242.11\text{ Mt C}$ ($11.4\%$, or $\sim 2.1 \pm 0.4\text{ Gt C}$). Furthermore, belowground root biomass (BGB, adding $20\text{--}26\%$), coarse woody debris, litter, soil organic carbon (SOC), and peatland burning/smoldering are excluded. These figures represent committed Aboveground Biomass (AGB) consequences under complete oxidation, not dynamic annual gas flux.
6. **Constrained Real-Data Benchmark Scope & Pending Physical Lidar Validation**: The 8-tile real-data benchmark tested a constrained configuration—using the median baseline fallback on 8 Sentinel-2 baseline scenes rather than second-order harmonic fitting, a uniform $38^\circ$ scene-level SAR incidence angle with zero layover/shadow masks across `96/96` terrain-flattened RTC scenes, and `96` SCL-derived cloud surrogates with `0` `CLDPRB` assets—and authenticated GEDI $\Delta\text{RH98}$ physical canopy-height validation remains future work.

---

## 8. Earth One System Implications

Module 4 represents a key component of the unified Earth One environmental intelligence platform:
1. **Bidirectional Wildfire Coupling (Module 1 Interlock)**: Module 4 feeds forest canopy structure and fuel-load conditions into Module 1, while Module 1 provides active fire detections to Module 4 for causal attribution.
2. **Interface with Planetary Carbon Accounting**: Spatially continuous structural severity $S_{\text{sev}}$ provides an empirical proxy of biomass loss that feeds Tier-3 carbon accounting models.
3. **Autonomous Alerting (Architectural Objective)**: Automated data discovery, observability gating, persistence confirmation, and alert dispatch are designed as an architectural objective toward near-real-time monitoring with cryptographic SHA-256 provenance tracking, measured on the eight held-out STAC tiles at $0.09\text{--}0.17\text{ s/tile}$ compute ($2.85\text{--}5.76\text{ s/100 km}^2$, $291.8\text{ MB}$ peak RSS), with STAC I/O ($94.74\text{--}141.79\text{ s/tile}$) dominating wall-clock latency.

---

## Data and Code Availability

### Reproducibility Scope
The `v2.0.0` release guarantees **code, configuration, and parametric ledger reproducibility** (`python reproduce_paper.py --mode quick` and `--mode full`):
- **Code, Configuration, and Ledger Reproducibility**: All synthetic verification metrics, statistical aggregations, calibration parameters, and 2023 parametric scaling ledgers are reproducible from the synchronized `v2.0.0` repository (`src/earth_one/forest/`, `configs/validation_sites.geojson`, `audit/`), archived on Zenodo at [https://doi.org/10.5281/zenodo.24918557](https://doi.org/10.5281/zenodo.24918557).
- **Raw Satellite Data Ingestion**: The package does not bundle multi-terabyte raw Sentinel-1/Sentinel-2 L2A tiles or external reference rasters. Upstream Earth observation products are queried dynamically from public cloud STAC endpoints (Microsoft Planetary Computer) via `scripts/execute_real_validation.py` and orchestrated end-to-end by `reproduce_paper.py --mode full`.

### Archival Repository Package
The `v2.0.0` archival release (`Earth_One_Forest_v2.0.0.zip`, `682,020,930` bytes, SHA-256 `d27fd0151fbef6f2817d3041e7167ddb9d7abc18799f85f6525cd9018054e92a`) is published simultaneously on **Zenodo** at [https://doi.org/10.5281/zenodo.24918557](https://doi.org/10.5281/zenodo.24918557) (Version `2.0.0` DOI; Concept DOI [https://doi.org/10.5281/zenodo.22735901](https://doi.org/10.5281/zenodo.22735901), superseding prior `v1.0.0` record `10.5281/zenodo.22737077`) and on **GitHub Releases** at [https://github.com/shubham-exe-web/earth-one/releases/tag/v2.0.0](https://github.com/shubham-exe-web/earth-one/releases/tag/v2.0.0) (commit `2a20fc0`).

Repository assets and audited results tables:
- Master Assessment Manifest: `audit/global_forest_assessment_manifest.json`
- Continental Summary: `audit/global_forest_assessment_continental_summary.csv`
- Ecozone Stratification: `audit/global_forest_ecozone_stratification.csv`
- Carbon Ledger: `audit/global_forest_carbon_ledger.csv`
- Radar Dividend: `audit/global_forest_radar_cloud_dividend.csv`
- Layer A Controlled Benchmark: `audit/forest_layer_a_controlled_verification.csv`
- Layer B Operational Concordance: `audit/forest_layer_b_real_world_concordance.csv`
- Reference Governance Audit: `audit/forest_reference_governance_audit.json`
- Real-Data M1–M6 Ablation Results: `audit/real_ablation_m1_m6_results.csv`
- Real-Data Paired Significance Tests: `audit/real_ablation_significance_tests.csv`
- Real-Data Held-Out Event Ledger: `audit/real_event_validation_ledger.csv`
- Real-Data Row-Level Event Matches: `audit/real_event_matches.csv`
- Real-Data Prediction-Centric Ledger: `audit/real_event_predictions.csv`
- Real-Data Matching Sensitivity: `audit/real_event_matching_sensitivity.csv`
- Real-Data Event Summary & Bootstrap CIs: `audit/real_event_validation_summary.json`
- Real-Data Operational Feasibility Profile: `audit/real_operational_feasibility.csv`
- Frozen Held-Out STAC & GEDI02_A Manifest: `data/stac_manifests/heldout_stac_manifest.json`
- Source Implementation: `src/earth_one/forest/`
- Automated Test Suite: `tests/forest/`

---

## References

1. Asner, G. P. (2001). Cloud cover in Landsat observations of the Brazilian Amazon. *International Journal of Remote Sensing*, 22(18), 3855-3862.
2. Curtis, P. G., Slay, C. M., Harris, N. L., Tyukavina, A., & Hansen, M. C. (2018). Classifying drivers of global forest loss. *Science*, 361(6407), 1108-1111.
3. European Space Agency (ESA). (2021). *Sentinel-1 User Handbook* (Standard Document GMES-S1OP-EOPG-TN-13-0001, Issue 1, Rev. 2). ESA Publications.
4. European Space Agency (ESA). (2021). *Sentinel-2 User Handbook* (Standard Document GMES-GSEG-EOPG-TN-13-0027, Issue 1, Rev. 2). ESA Publications.
5. FAO. (2020). *Global Forest Resources Assessment 2020: Main Report*. Food and Agriculture Organization of the United Nations, Rome. https://doi.org/10.4060/ca9825en
6. Giglio, L., Schroeder, W., & Justice, C. O. (2016). The collection 6 MODIS active fire detection algorithm and fire products. *Remote Sensing of Environment*, 178, 31-41.
7. Hansen, M. C., Potapov, P. V., Moore, R., Hancher, M., Turubanova, S. A., Tyukavina, A., ... & Townshend, J. R. (2013). High-resolution global maps of 21st-century forest cover change. *Science*, 342(6160), 850-853.
8. IPCC. (2006). *2006 IPCC Guidelines for National Greenhouse Gas Inventories*. Prepared by the National Greenhouse Gas Inventories Programme, Eggleston H.S., Buendia L., Miwa K., Ngara T. and Tanabe K. (eds). IGES, Japan.
9. IPCC. (2019). *2019 Refinement to the 2006 IPCC Guidelines for National Greenhouse Gas Inventories*. Calvo Buendia, E., Tanabe, K., Kranjc, A., Baasansuren, J., Fukuda, M., Ngarize, S., Osako, A., Pyrozhenko, Y., Shermanau, P. and Federici, S. (eds). IPCC, Switzerland.
10. Joshi, N., Mitchard, E. T., Brolly, M., Schumacher, J., Fernández-Landa, A., Johannsen, V. K., ... & Fensholt, R. (2016). Understanding forest Definitions and Changes in Forest Canopy Cover Using Sentinel-1 SAR and Sentinel-2 MSI Data. *Remote Sensing*, 8(3), 264.
11. Kennedy, R. E., Yang, Z., & Cohen, W. B. (2010). Detecting trends in forest disturbance and recovery using yearly Landsat time series: 1. LandTrendr—Temporal segmentation algorithms. *Remote Sensing of Environment*, 114(12), 2897-2910.
12. MapBiomas Project. (2023). *Algorithm Theoretical Basis Document (ATBD) - MapBiomas Alerta: System for Validating and Refining Deforestation Alerts with High-Resolution Satellite Imagery*. MapBiomas Consortium.
13. Mitchard, E. T. (2018). The tropical forest carbon cycle and climate change. *Nature*, 559(7715), 527-534.
14. National Institute for Space Research (INPE). (2023). *Metodologia para o Cálculo da Taxa de Desmatamento na Amazônia Legal (PRODES)*. INPE, São José dos Campos, Brazil.
15. Natural Resources Canada. (2023). *Canadian National Fire Database (NFDB)*. Canadian Forest Service, Northern Forestry Centre, Edmonton, Alberta.
16. Reiche, J., Mullissa, A., Slagter, B., Gorroño, J., Wiebe, R., Rufin, P., ... & Herold, M. (2021). Forest disturbance alerts for the Congo Basin using Sentinel-1. *Environmental Research Letters*, 16(2), 024005.
17. Santoro, M., & Cartus, O. (2021). *ESA Climate Change Initiative (CCI) Biomass: Global Above-ground Biomass Maps for Year 2020, Version 4*. Centre for Environmental Data Analysis (CEDA).
18. Schroeder, W., Oliva, P., Giglio, L., & Csiszar, I. A. (2014). The New VIIRS 375 m active fire detection data product: Algorithm description and initial assessment. *Remote Sensing of Environment*, 143, 85-96.
19. Sudmanns, M., Tiede, D., Augustin, H., & Lang, S. (2020). Assessing global Sentinel-2 coverage of cloud-free observations. *International Journal of Digital Earth*, 13(1), 101-111.
20. Tyukavina, A., Potapov, P., Hansen, M. C., Pickens, A. H., Stehman, S. V., Turubanova, S., ... & Harris, N. (2022). Global trends of forest loss due to fire from 2001 to 2019. *Frontiers in Remote Sensing*, 3, 825131.
21. USDA Forest Service. (2023). *Forest Service Activity Tracking System (FACTS) User Guide and Database Schema*. US Department of Agriculture, Forest Service.
22. Verbesselt, J., Hyndman, R., Newnham, G., & Culvenor, D. (2010). Detecting trend and seasonal changes in satellite image time series. *Remote Sensing of Environment*, 114(1), 106-115.
23. Woodhouse, I. H., Mitchard, E. T., Brolly, M., Maniatis, D., & Ryan, C. M. (2012). Radar backscatter is not a direct measure of forest biomass. *Nature Climate Change*, 2(8), 556-557.
24. Dubayah, R., Blair, J. B., Goetz, S., Fatoyinbo, L., Hansen, M., Healey, S., ... & Silva, C. (2020). The Global Ecosystem Dynamics Investigation: High-resolution laser ranging of the Earth’s forests and topography. *Science Advances*, 6(50), eabc3448.
25. ESA WorldCover. (2021). *WorldCover 10 m 2021 v200 Product User Manual*. European Space Agency. https://doi.org/10.5281/zenodo.7254221
26. Copernicus Climate Change Service (C3S). (2023). *Copernicus DEM Global 30m (GLO-30) Methodology and Validation Report*. European Commission.
27. Matricardi, E. A. T., Skole, D. L., Costa, O. B., Pedlowski, M. A., Samek, J. H., & Miguel, E. P. (2020). Long-term forest degradation surpasses deforestation in the Brazilian Amazon. *Science*, 369(6509), 1378-1382. https://doi.org/10.1126/science.abb3021
28. Lapola, D. M., Pinho, P., Barlow, J., Aragão, L. E., Berenguer, E., Carmenta, R., ... & Walker, W. S. (2023). The drivers and impacts of Amazon forest degradation. *Science*, 379(6630), eabp8622. https://doi.org/10.1126/science.abp8622
29. USDA Forest Service. (2023). *Forest Inventory and Analysis National Program (FIA): Database Description and User Guide for Phase 2 & 3*. US Department of Agriculture, Forest Service. https://www.fia.fs.usda.gov/library/database-documentation/
30. Swedish Forest Agency (Skogsstyrelsen). (2023). *Statistical Database on Regeneration Felling and Timber Harvesting in Sweden 2023*. Jönköping, Sweden. https://www.skogsstyrelsen.se/en/statistics/
31. Guyra Paraguay. (2023). *Monitoreo de la Deforestación y Cambio de Uso de la Suelo en el Gran Chaco Americano*. Asunción, Paraguay. https://guyra.org.py/
32. Forest Survey of India (FSI). (2023). *India State of Forest Report (ISFR) 2023 Methodology and Deciduous Disturbance Assessment*. Ministry of Environment, Forest and Climate Change, Dehradun, India.
33. Australian Bureau of Agricultural and Resource Economics and Sciences (ABARES). (2023). *Australia's State of the Forests Report 2023*. Department of Agriculture, Fisheries and Forestry, Canberra.
