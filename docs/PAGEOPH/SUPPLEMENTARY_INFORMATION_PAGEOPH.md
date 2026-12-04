<!-- landscape -->
# Supplementary Information

**Journal:** *Pure and Applied Geophysics* (Springer Nature)  
**Article Title:** Observability-Aware Satellite Flood Inundation Mapping: Feasibility Assessment of Multi-Modal Evidence Fusion, Physical Ambiguity, and Abstention Across Multi-Continent Regimes  
**Author:** Shubham Sharma  
**Affiliation:** School of Studies in Environmental Science, Pt. Ravishankar Shukla University, Raipur, Chhattisgarh, 492010, India  
**Corresponding Author Email:** ss677997@gmail.com  

---

### Table S1 Complete mathematical specification, inputs, resolution, missing-data rules, and parameter selection of evidence-fusion and observability components (v2.3.1-publication)
| Component | Full mathematical formulation | Output range | Input data & preprocessing | Resolution | Missing-data rule | Parameter-selection method |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| S_Δ,VV, S_abs,VV | S_Δ,VV = clip((−Δσ⁰_VV + Δσ⁰_thresh)/4.0, 0, 1); S_abs,VV = clip((−14.0 − σ⁰_VV,event)/8.0 + 0.5, 0, 1) | 0.0 to 1.0 | Sentinel-1 RTC linear σ⁰_VV > 0 converted to dB (Δσ⁰_VV = σ⁰_event − σ⁰_before) | 10.0 m UTM | Masked invalid where pre or post linear σ⁰ ≤ 0 | Physical C-band specular-drop prior (Δσ⁰_thresh = −2.0 dB global, −2.2 dB coastal; −14 dB VV water ceiling) |
| S_SAR | S_SAR = 0.55 S_SAR,VV + 0.45 S_SAR,VH, where each polarization is 0.60 S_Δ + 0.40 S_abs (VH ceiling −20.0 dB) | 0.0 to 1.0 | Sentinel-1 RTC VV & VH pre/post same-orbit repeat pairs (bilinear UTM 10.0 m) | 10.0 m UTM | If SAR invalid (D_SAR = 0), falls back cleanly to S_opt without penalty | Pre-frozen global weights favoring co-pol change (0.55) and change-over-absolute contrast (0.60 / 0.40) |
| S_opt | S_opt = 0.40 clip(2.0 NDWI + 0.50, 0, 1) + 0.60 clip(2.0 MNDWI + 0.50, 0, 1) on clear SCL ∈ {4,5,6} | 0.0 to 1.0 | Sentinel-2 MSI L2A B03 (10 m), B08 (10 m), B11 (20 m bilinear), SCL (20 m nearest) | 10.0 m UTM | Cloud/shadow/ambiguous SCL classes set D_opt = 0; falls back to S_SAR | Centered around zero-threshold NDWI/MNDWI transition; MNDWI weighted 0.60 for turbidity resilience |
| S_water | (w_SAR S_SAR + w_opt S_opt) / (w_SAR + w_opt) if both valid; else valid single sensor | 0.0 to 1.0 | S_SAR, S_opt, and binary validity masks D_SAR, D_opt | 10.0 m UTM | 0.0 only when both D_SAR = 0 and D_opt = 0 (routed to UNRESOLVED via D_validity = 0) | Pre-frozen regime-specific weights (w_SAR: 0.30 to 0.40, w_opt: 0.25 to 0.30; Table S6) |
| M_novelty | M_novelty = clip(1.0 − f_perm / f_max, 0.0, 1.0) (multiplied by M_intertidal on coastal AOIs) | 0.0 to 1.0 | JRC Global Surface Water v1.3 38-year occurrence f_perm ∈ [0, 1] (nearest to 10.0 m) | 10.0 m UTM | Neutral fallback M_novelty = 1.0 if JRC missing | Pre-frozen domain cap f_max ∈ {0.60, 0.75, 0.80} (Table S6); zero suppresses perennial channels |
| M_terrain | 1.0 (θ ≤ θ_flat); clip(1.0 − (θ − θ_flat)/(θ_cut − θ_flat), 0, 1) (θ_flat < θ ≤ θ_cut); 0.0 (θ > θ_cut) | 0.0 to 1.0 | Copernicus DEM GLO-30 (30 m bilinear to 10.0 m UTM prior to metric gradient slope θ) | 10.0 m UTM | Neutral fallback 1.0 if DEM invalid (D_DEM = 1.000 on all 11 tiles) | Hydrologic pooling limits (8° to 15° global; 6° to 12° pluvial); zero vetoes steep hillslopes |
| S_rain, M_rain | S_rain = 0.05 if P_72h < 15 mm, else clip(0.60 P_72h/100 + 0.40(Z_rain + 1)/4, 0, 1) D_peak; M_rain = 0.70 + 0.30 S_rain | 0.715 to 1.00 | Open-Meteo ERA5 hourly rainfall over [t_hour − 72 h, t_hour) + 1991–2020 daily-aligned baseline | Tile scalar | Neutral prior 1.0 if meteorology unavailable; floor 0.715 when P_72h < 15 mm | Pre-frozen 0.70 floor ensures upstream surge or snowmelt floods are never suppressed |
| S_cand | S_cand = S_water · M_novelty · M_terrain · M_rain; blended via S_final = (1 − C) S_global + C S_regime | 0.0 to 1.0 | Direct water, novelty, terrain, rainfall gates, and router confidence C | 10.0 m UTM | Invalid sensor pixels isolated via O = 0 → UNRESOLVED | Soft-AND product T-norm; T_det = 0.20 calibrated strictly on development cohort (EMSR439/629/548) |
| D_validity | D_validity = (D_SAR ∨ D_opt) ∧ D_DEM | {0.0, 1.0} | Sentinel-1 backscatter validity, Sentinel-2 clear SCL mask, DEM validity mask | 10.0 m UTM | Missing both sensors or DEM forces D_validity = 0 and O = 0 | Hard physical telemetry completeness requirement prior to binary decision |
| T_terrain | T_terrain = clip(1.0 − θ / 15.0°, 0.0, 1.0) | 0.0 to 1.0 | Copernicus DEM slope θ (degrees) on 10.0 m metric UTM grid | 10.0 m UTM | Defaults to 1.0 outside DEM gate; D_DEM = 1.000 across all 11 events | Linear degradation to 0 at 15.0° C-band foreshortening/shadow limit |
| G_geom | G_geom = clip(1.0 − Δh_50m / 150.0 m, 0.0, 1.0) | 0.0 to 1.0 | 5 × 5 pixel (50 m × 50 m) max-minus-min local DEM relief Δh_50m | 10.0 m UTM | Masked invalid only if DEM absent | Local layover/foreshortening relief scale (150.0 m ceiling per 50 m window) |
| W_water | W_water = 0.35 if (h ≤ 2.5 m) ∧ (0.10 ≤ f_perm < 0.70), else 1.0 | {0.35, 1.0} | Copernicus DEM elevation h (m) + JRC permanent occurrence f_perm | 10.0 m UTM | Defaults to 1.0 if DEM or JRC absent | Low-lying (h ≤ 2.5 m) intermittent-water (10% to <70%) intertidal mudflat ambiguity penalty |
| S_scale | S_scale = clip(d_valley / 20.0 m, 0.50, 1.00) inside V, else 1.0; V = (θ ≤ 5°) ∨ (f_perm > 0) | 0.50 to 1.0 | Exact 2D Euclidean distance d_valley inside potential-valley mask V on 10.0 m grid | 10.0 m UTM | Unconstrained (1.0) outside V | Conservative 2-pixel (20.0 m) potential-valley boundary inradius proxy for mixed bank pixels |
| O | O = S_scale · W_water · G_geom · T_terrain · D_validity; resolvable if O ≥ 0.50 | 0.0 to 1.0 | Product of the five physical observability components | 10.0 m UTM | O < 0.50 abstains as UNRESOLVED (neither FLOOD nor NO_FLOOD) | Cutoff O ≥ 0.50 pre-frozen prior to held-out evaluation alongside T_det = 0.20 |

---

### Table S2 Earth observation data sources, coordinate co-registration, resampling, and categorical-mask contract
| Dataset / Source | Collection / API | Native resolution | Resampling & alignment to 10.0 m metric UTM | Categorical-mask & validity-mask rules |
| :--- | :--- | :--- | :--- | :--- |
| Sentinel-1 SAR RTC | Planetary Computer sentinel-1-rtc | 10 m GRD RTC | Reprojected via rasterio.warp.reproject (bilinear) onto integer-snapped 1536 × 1536 10.0 m local UTM grid centered on AOI centroid; strict same-orbit/pass 6–24 d repeat pair verified via Shapely polygon intersection | Linear backscatter σ⁰_linear > 0 required in pre and post scenes before dB conversion (10 log10 σ⁰); D_SAR = 0 outside swath |
| Sentinel-2 MSI L2A | Planetary Computer sentinel-2-l2a | 10 m (B03/B08), 20 m (B11/SCL) | Bilinear resampling for continuous reflectances (B03, B08, B11) and nearest-neighbor resampling for categorical Scene Classification Layer (SCL) onto exact 10.0 m grid; causal lag 0 ≤ t_S1 − t_S2 ≤ 8 d | Strictly clear classes SCL ∈ {4 (vegetation), 5 (bare soil), 6 (water)} set D_opt = 1; clouds/shadows/snow/unclassified ({0,1,2,3,7,8,9,10,11}) masked as D_opt = 0 without score penalty |
| Copernicus DEM GLO-30 | Planetary Computer cop-dem-glo-30 | 30 m | Bilinear resampling to 10.0 m local metric UTM prior to gradient slope (θ), 5 × 5 (50 m) relief (Δh_50m), and valley inradius (d_valley) | Finite elevation values required (D_DEM = 1.0000 across all 11 events) |
| JRC Global Surface Water v1.3 | Planetary Computer jrc-gsw | 30 m | Nearest-neighbor resampling of discrete 0–100% occurrence percentages onto 10.0 m UTM grid and scaling to f_perm ∈ [0, 1] | Valid range 0 ≤ occ ≤ 100 (D_JRC = 1.0000 across all 11 events); missing tiles default novelty to 1.0 |
| CEMS Reference Polygons | Copernicus EMS Rapid Mapping | Vector polygons | Reprojected via Shapely/Rasterio to exact 10.0 m UTM tile bounds (M_ref-valid = M_AOI ∩ M_ImageFootprint ∩ ¬M_NotAnalysed) | Strictly 5-Flood records inside M_ref-valid set ref_mask == 1; non-flood mass movements (EMSR286) and outside-AOI / Not Analysed zones excluded as NoData |
| ERA5 Precipitation & Climatology | Open-Meteo Historical Archive API | 0.25° ERA5 hourly / daily | Sampled deterministically at tile centroid; strictly antecedent hourly sum over [t_hour − 72 h, t_hour) + 1991–2020 daily-aligned rolling 3-day baseline | Broadcast as spatially uniform scalar gate M_rain across tile (P_72h < 15 mm receives 0.715 floor) |

---

### Table S3a Master cohort governance, calibration role separation, configuration freeze, and four-stage software provenance
| Activation | Region & Country | Cohort split | Calibration & T_det / O tuning use | Isotonic fitting use | Routing rule version (v0.2) | Operative config hash & four-stage provenance |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| EMSR439 | Bangladesh (Meghna) | Development | Yes (threshold grid sweep, T_det = 0.20, O ≥ 0.50) | Yes (100k dev subsample) | Pre-frozen classify_biophysical_regime() | Config SHA-256 6e374d9e...; Stage-1 ab9d2ed5 |
| EMSR629 | Pakistan (Sindh Indus) | Development | Yes (threshold grid sweep) | Yes (100k dev subsample) | Pre-frozen classify_biophysical_regime() | Config SHA-256 6e374d9e...; Stage-1 ab9d2ed5 |
| EMSR548 | Italy (Catania Sicily) | Development | Yes (threshold grid sweep) | Yes (100k dev subsample) | Pre-frozen classify_biophysical_regime() | Config SHA-256 6e374d9e...; Stage-1 ab9d2ed5 |
| EMSR348 | Mozambique (Quelimane) | Held-Out (H) | Zero (unseen test only) | Zero (evaluated zero-shot) | Pre-frozen zero-shot | Stage-1 ab9d2ed5; Stage-2 vectors ed607cc7; Stage-3 EO hash verified |
| EMSR468 | Italy (Tanaro) | Held-Out (M) | Zero (unseen test only) | Zero (evaluated zero-shot) | Pre-frozen zero-shot | Stage-1 ab9d2ed5; Stage-2 vectors ed607cc7; Stage-3 EO hash verified |
| EMSR517 | Germany (Moselle) | Held-Out (M) | Zero (unseen test only) | Zero (evaluated zero-shot) | Pre-frozen zero-shot | Stage-1 ab9d2ed5; Stage-2 vectors ed607cc7; Stage-3 EO hash verified |
| EMSR464 | Vietnam (Ha Tinh) | Held-Out (M) | Zero (unseen test only) | Zero (evaluated zero-shot) | Pre-frozen zero-shot | Stage-1 ab9d2ed5; Stage-2 vectors ed607cc7; Stage-3 EO hash verified |
| EMSR357 | India (Mahanadi) | Held-Out (H) | Zero (unseen test only) | Zero (evaluated zero-shot) | Pre-frozen zero-shot | Stage-1 ab9d2ed5; Stage-2 vectors ed607cc7; Stage-3 EO hash verified |
| EMSR445 | Ukraine (Prut) | Held-Out (M) | Zero (unseen test only) | Zero (evaluated zero-shot) | Pre-frozen zero-shot | Stage-1 ab9d2ed5; Stage-2 vectors ed607cc7; Stage-3 EO hash verified |
| EMSR567 | Australia (Mary River) | Held-Out (M) | Zero (unseen test only) | Zero (evaluated zero-shot) | Pre-frozen zero-shot | Stage-1 ab9d2ed5; Stage-2 vectors ed607cc7; Stage-3 EO hash verified |
| EMSR286 | Colombia (Cauca) | Held-Out (H) | Zero (unseen test only) | Zero (evaluated zero-shot) | Pre-frozen zero-shot | Stage-1 ab9d2ed5; Stage-2 vectors ed607cc7; Stage-3 EO hash verified |

*Note:* Stage-1 sensor extraction and inference (commit ab9d2ed5) ran strictly read-only relative to reference flood polygons after pre-freezing operative_config.json (SHA-256 6e374d9e76d10d1d2b9f396f7eb907279f0bb7935c7ab746db15c3ff331d53d8). Stage-2 bundled CEMS vectors (commit ed607cc7) and Stage-3 --refresh-ref-masks modified solely ref_mask and ref_valid_mask, asserting exact equality eo_tensor_sha256_before == eo_tensor_sha256_after across all 11 events.

---

### Table S3b Authoritative CEMS product identifiers, mapping dates, source.dbf imagery vs. model-input dates, and Sentinel independence audit
| Activation | Exact CEMS product package identifier | CEMS XML map / pub date | Official post-event CEMS source.dbf sensor(s) & acquisition UTC | Manifest reference anchor UTC | Model S1 post input UTC & lag vs. manifest | Provenance independence classification |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **EMSR439** (Dev) | EMSR439_AOI01_DEL_PRODUCT_r1_VECTORS_v1 | 2020-05-22 | COSMO-SkyMed (1.0 m, 2020-05-21 11:34Z) | 2020-05-24 04:36 | 2020-05-23 23:48 (−4.79 h) | Non-Sentinel commercial X-band SAR |
| **EMSR629** (Dev) | EMSR629_AOI01_DEL_PRODUCT_r1_RTP01_v2 | 2022-08-30 | SPOT-6/7 (6.0 m, 2022-08-30 05:44:37Z) | 2022-08-30 07:45 | 2022-08-30 01:26 (−6.32 h) | Non-Sentinel optical reference |
| **EMSR548** (Dev) | EMSR548_AOI01_DEL_MONIT03_r1_RTP01_v3 | 2021-11-05 | SPOT-6/7 (1.5 m, 2021-10-30 09:39Z) + Sentinel-1 (10 m, 2021-10-31 05:04Z) | 2021-10-26 10:14 | 2021-10-25 16:55 (−17.30 h) | Sentinel-derived mixed (different S1 acquisition) |
| **EMSR348** | EMSR348_01QUELIMANE_01DELINEATION_MAP_v2 | N/R in XML | Sentinel-1 (10 m, 2019-03-15 15:59:52Z; dmg_src_id=2) | 2019-03-20 08:45 | 2019-03-20 03:08 (−5.62 h) | **Sentinel-derived** (earlier S1 pass +107.1 h prior) |
| **EMSR468** | EMSR468_AOI02_DEL_PRODUCT_r1_RTP01_v1 | 2020-10-06 | Sentinel-2 (10 m, 2020-10-03 10:17:59Z; dmg_src_id=2) | 2020-10-04 10:30 | 2020-10-03 17:23 (−17.11 h) | **Sentinel-derived** (post-event S2; model S2 pre-event 09-28) |
| **EMSR517** | EMSR517_AOI01_DEL_PRODUCT_r1_RTP01_v1 | 2021-07-15 | Sentinel-1 (10 m, 2021-07-15 05:50:52Z; dmg_src_id=3) [+ RS-2 07-14] | 2021-07-15 11:15 | 2021-07-15 05:51 (−5.40 h) | **Same-pass Sentinel-1** (0.003 h exact scene match) |
| **EMSR464** | EMSR464_AOI01_DEL_PRODUCT_r1_RTP01_v1 | N/R in XML | COSMO-SkyMed (2020-09-18 10:28:00Z, Storm Noul; dmg_src_id=2) | 2020-10-20 03:20 | 2020-10-18 11:05 (−40.24 h) | **Non-Sentinel** (Sept 18 CSK product vs. Oct 18 S1 temporal mismatch) |
| **EMSR357** | EMSR357_AOI01_DEL_PRODUCT_r1_VECTORS_v4 | N/R in XML | TerraSAR-X (18.5 m, 2019-05-04 12:25Z) + COSMO-SkyMed (15 m, 05-04/05) | 2019-05-04 06:00 | 2019-05-06 12:20 (+54.34 h) | **Non-Sentinel** commercial X-band SAR |
| **EMSR445** | EMSR445_AOI01_DEL_PRODUCT_r1_RTP01_v1 | 2020-06-26 | Sentinel-1 (10 m, 2020-06-26 16:09:00Z post; pre-event S2 05-13) | 2020-06-25 08:30 | 2020-06-25 04:20 (−4.16 h) | **Sentinel-derived** (CEMS S1 pass +35.8 h later) |
| **EMSR567** | EMSR567_AOI01_DEL_PRODUCT_r1_RTP01_v1 | 2022-02-28 | RADARSAT-2 (3.0 m, 2022-02-27 19:01:18Z; dmg_src_id=2) | 2022-02-28 09:12 | 2022-02-23 19:14 (−109.96 h) | **Non-Sentinel** commercial C-band SAR |
| **EMSR286** | EMSR286_01ITUANGODAM_01DELINEATION_MONIT01_v1 | N/R in XML | Pléiades-1A/1B (1.5 m 2018-05-29; 0.5 m 2018-06-02; dmg_src_id=2,3) | 2018-05-18 15:30 | 2018-05-21 10:49 (+67.33 h) | **Non-Sentinel** VHR optical reference |

---

### Table S4a Complete event-level ranking, abstention, confusion counts, and classification performance with 640 m spatial block-bootstrap 95% CIs (B = 2,000)

**Panel A: Event-level ranking, prevalence, and abstention metrics (95% CIs in parentheses)**
| Event (Country & Split) | Valid pixels | Prevalence (95% CI) | Full AP (95% CI) | Unresolved % (95% CI) | Resolvable AP (95% CI) | ΔAP (95% CI) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **EMSR348** (Mozambique) | 2,342,979 | 5.28%<br>(4.10% to 6.51%) | 0.15990<br>(0.1254 to 0.1973) | 17.03%<br>(14.92% to 19.10%) | 0.16086<br>(0.1242 to 0.2003) | +0.00097<br>(-0.0056 to +0.0058) |
| **EMSR468** (Italy Tanaro) | 1,839,857 | 0.49%<br>(0.30% to 0.71%) | 0.15435<br>(0.0734 to 0.2431) | 96.55%<br>(95.62% to 97.40%) | 0.20273<br>(0.1049 to 0.3019) | +0.04838<br>(+0.0244 to +0.0797) |
| **EMSR517** (Germany Moselle) | 837,973 | 0.07%<br>(0.00% to 0.18%) | 0.11169<br>(0.0000 to 0.3073) | 63.45%<br>(60.08% to 66.72%) | 0.14028<br>(0.0000 to 0.3504) | +0.02860<br>(+0.0000 to +0.0519) |
| **EMSR464** (Vietnam) | 595,702 | 1.69%<br>(1.16% to 2.27%) | 0.03256<br>(0.0198 to 0.0493) | 7.69%<br>(6.46% to 9.02%) | 0.03287<br>(0.0198 to 0.0503) | +0.00030<br>(-0.0002 to +0.0010) |
| **EMSR357** (India Mahanadi) | 2,359,296 | 3.85%<br>(3.15% to 4.63%) | 0.12134<br>(0.0891 to 0.1538) | 62.18%<br>(59.06% to 65.57%) | 0.18508<br>(0.1445 to 0.2249) | +0.06374<br>(+0.0506 to +0.0791) |
| **EMSR445** (Ukraine Prut) | 858,795 | 2.66%<br>(1.59% to 3.82%) | 0.54279<br>(0.4117 to 0.6578) | 37.16%<br>(34.46% to 39.94%) | 0.56233<br>(0.4292 to 0.6799) | +0.01954<br>(+0.0121 to +0.0296) |
| **EMSR567** (Australia Mary) | 796,419 | 13.56%<br>(10.51% to 16.67%) | 0.34912<br>(0.2836 to 0.4096) | 44.97%<br>(43.00% to 47.17%) | 0.38316<br>(0.3095 to 0.4517) | +0.03404<br>(+0.0210 to +0.0459) |
| **EMSR286** (Colombia Cauca) | 96,850 | 13.82%<br>(5.66% to 23.13%) | 0.15208<br>(0.0736 to 0.2422) | 97.41%<br>(95.72% to 98.91%) | 0.40700<br>(0.2358 to 0.6160) | +0.25492<br>(+0.0971 to +0.4655) |
| **Held-Out Pooled (N=8)** | 9,727,871 | 3.89% | 0.10999<br>(0.0938 to 0.1265) | 51.31% | 0.12326<br>(0.1052 to 0.1422) | +0.01327<br>(+0.0087 to +0.0181) |
| **Held-Out Macro (N=8)†** | 1,215,984/ev | 5.18% | 0.20298<br>(0.1022 to 0.3236) | 53.30% | 0.25929<br>(0.1404 to 0.3894) | +0.05631<br>(+0.0157 to +0.1297) |
| EMSR439 (Bangladesh, Dev) | 102,236 | 2.65%<br>(1.56% to 3.89%) | 0.03797<br>(0.0214 to 0.0588) | 9.48%<br>(5.40% to 15.37%) | 0.04186<br>(0.0231 to 0.0654) | +0.00389<br>(-0.0028 to +0.0108) |
| EMSR629 (Pakistan, Dev) | 2,348,575 | 44.85%<br>(42.11% to 47.49%) | 0.85381<br>(0.8363 to 0.8691) | 2.31%<br>(2.06% to 2.56%) | 0.85751<br>(0.8401 to 0.8725) | +0.00370<br>(+0.0032 to +0.0043) |
| EMSR548 (Italy Catania, Dev) | 2,289,086 | 0.25%<br>(0.11% to 0.41%) | 0.01901<br>(0.0045 to 0.0436) | 33.57%<br>(31.61% to 35.45%) | 0.02090<br>(0.0048 to 0.0486) | +0.00188<br>(-0.0009 to +0.0053) |

**Panel B: Pre- and post-morphology resolvable confusion-matrix counts (O ≥ 0.50)**
| Event | Resolvable pixels (Coverage) | Pre TP | Pre FP | Pre FN_res | Pre TN_res | Post TP | Post FP | Post FN_res | Post TN_res |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **EMSR348** (Mozambique) | 1,943,888 (82.97%) | 51,089 | 217,216 | 49,632 | 1,625,951 | 47,528 | 150,466 | 53,193 | 1,692,701 |
| **EMSR468** (Italy Tanaro) | 63,446 (3.45%) | 756 | 1,909 | 3,459 | 57,322 | 342 | 354 | 3,873 | 58,877 |
| **EMSR517** (Germany Moselle) | 306,321 (36.55%) | 424 | 17,480 | 147 | 288,270 | 402 | 8,555 | 169 | 297,195 |
| **EMSR464** (Vietnam) | 549,911 (92.31%) | 7,374 | 230,659 | 1,952 | 309,926 | 7,156 | 216,016 | 2,170 | 324,569 |
| **EMSR357** (India Mahanadi) | 892,262 (37.82%) | 25,251 | 108,724 | 29,769 | 728,518 | 23,282 | 84,935 | 31,738 | 752,307 |
| **EMSR445** (Ukraine Prut) | 539,658 (62.84%) | 20,668 | 36,179 | 675 | 482,136 | 20,342 | 27,758 | 1,001 | 490,557 |
| **EMSR567** (Australia Mary) | 438,283 (55.03%) | 14,964 | 4,590 | 61,820 | 356,909 | 11,523 | 1,075 | 65,261 | 360,424 |
| **EMSR286** (Colombia Cauca) | 2,512 (2.59%) | 531 | 1,381 | 40 | 560 | 500 | 1,240 | 71 | 701 |
| **Held-Out Pooled (N=8)** | **4,736,281 (48.69%)** | **121,057** | **618,138** | **147,494** | **3,849,592** | **111,075** | **490,399** | **157,476** | **3,977,331** |
| EMSR439 (Bangladesh, Dev) | 92,548 (90.52%) | 0 | 60 | 2,513 | 89,975 | 0 | 11 | 2,513 | 90,024 |
| EMSR629 (Pakistan, Dev) | 2,294,246 (97.69%) | 878,644 | 380,672 | 166,509 | 868,421 | 863,258 | 324,292 | 181,895 | 924,801 |
| EMSR548 (Italy Catania, Dev) | 1,520,656 (66.43%) | 1,128 | 35,516 | 3,934 | 1,480,078 | 859 | 14,162 | 4,203 | 1,501,432 |

**Panel C: Pre-morphology classification performance (S_cand ≥ 0.20 and O ≥ 0.50; 95% CIs in parentheses)**
| Event | Precision (95% CI) | Recall (95% CI) | F1 (95% CI) | IoU (95% CI) | Area bias (95% CI) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **EMSR348** (Mozambique) | 19.04%<br>(14.71% to 23.66%) | 50.72%<br>(45.23% to 55.86%) | 0.2769<br>(0.224 to 0.328) | 0.1607<br>(0.126 to 0.196) | 2.66×<br>(2.22× to 3.31×) |
| **EMSR468** (Italy Tanaro) | 28.37%<br>(14.78% to 42.25%) | 17.94%<br>(10.88% to 24.61%) | 0.2198<br>(0.129 to 0.301) | 0.1234<br>(0.069 to 0.177) | 0.63×<br>(0.45× to 0.99×) |
| **EMSR517** (Germany Moselle) | 2.37%<br>(0.00% to 5.91%) | 74.26%<br>(53.65% to 85.53%) | 0.0459<br>(0.006 to 0.111) | 0.0235<br>(0.000 to 0.058) | 31.36×<br>(13.18× to 253.7×) |
| **EMSR464** (Vietnam) | 3.10%<br>(2.07% to 4.22%) | 79.07%<br>(72.12% to 85.04%) | 0.0596<br>(0.040 to 0.080) | 0.0307<br>(0.021 to 0.042) | 25.52×<br>(19.08× to 37.24×) |
| **EMSR357** (India Mahanadi) | 18.85%<br>(14.94% to 22.42%) | 45.89%<br>(40.12% to 51.83%) | 0.2672<br>(0.221 to 0.307) | 0.1542<br>(0.124 to 0.182) | 2.44×<br>(2.02× to 3.02×) |
| **EMSR445** (Ukraine Prut) | 36.36%<br>(26.05% to 45.67%) | 96.84%<br>(92.50% to 98.79%) | 0.5287<br>(0.410 to 0.622) | 0.3593<br>(0.258 to 0.452) | 2.66×<br>(2.12× to 3.72×) |
| **EMSR567** (Australia Mary) | 76.53%<br>(68.44% to 82.02%) | 19.49%<br>(14.61% to 24.49%) | 0.3107<br>(0.242 to 0.375) | 0.1839<br>(0.138 to 0.231) | 0.25×<br>(0.20× to 0.31×) |
| **EMSR286** (Colombia Cauca) | 27.77%<br>(9.11% to 51.72%) | 92.99%<br>(78.99% to 100.00%) | 0.4277<br>(0.164 to 0.666) | 0.2720<br>(0.089 to 0.499) | 3.35×<br>(1.78× to 10.04×) |
| **Held-Out Pooled (N=8)** | **16.38%** | **45.08%** | **0.2403** | **0.1365** | **2.75×** |
| **Held-Out Macro (N=8)** | **26.55%** | **59.65%** | **0.2671** | **0.1635** | — |
| EMSR439 (Bangladesh, Dev) | 0.00%<br>(0.00% to 0.00%) | 0.00%<br>(0.00% to 0.00%) | 0.0000<br>(0.000 to 0.000) | 0.0000<br>(0.000 to 0.000) | 0.02×<br>(0.01× to 0.06×) |
| EMSR629 (Pakistan, Dev) | 69.77%<br>(66.94% to 72.43%) | 84.07%<br>(82.72% to 85.32%) | 0.7626<br>(0.742 to 0.781) | 0.6162<br>(0.590 to 0.640) | 1.20×<br>(1.16× to 1.25×) |
| EMSR548 (Italy Catania, Dev) | 3.08%<br>(0.91% to 5.78%) | 22.28%<br>(13.13% to 29.83%) | 0.0541<br>(0.017 to 0.096) | 0.0278<br>(0.009 to 0.050) | 7.24×<br>(4.40× to 16.09×) |

**Panel D: Post-morphology classification performance (discrete FLOOD after 2 × 2 opening; 95% CIs in parentheses)**
| Event | Precision (95% CI) | Recall (95% CI) | F1 (95% CI) | IoU (95% CI) | Area bias (95% CI) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **EMSR348** (Mozambique) | 24.00%<br>(18.69% to 29.60%) | 47.19%<br>(41.42% to 52.59%) | 0.3182<br>(0.262 to 0.372) | 0.1892<br>(0.151 to 0.229) | 1.97×<br>(1.64× to 2.43×) |
| **EMSR468** (Italy Tanaro) | 49.14%<br>(21.63% to 69.66%) | 8.11%<br>(3.33% to 12.80%) | 0.1393<br>(0.058 to 0.212) | 0.0749<br>(0.030 to 0.119) | 0.17×<br>(0.11× to 0.24×) |
| **EMSR517** (Germany Moselle) | 4.49%<br>(0.00% to 11.04%) | 70.40%<br>(46.35% to 83.92%) | 0.0844<br>(0.012 to 0.195) | 0.0440<br>(0.000 to 0.107) | 15.69×<br>(6.78× to 122.8×) |
| **EMSR464** (Vietnam) | 3.21%<br>(2.12% to 4.38%) | 76.73%<br>(68.96% to 83.38%) | 0.0616<br>(0.041 to 0.083) | 0.0318<br>(0.021 to 0.043) | 23.93×<br>(17.87× to 35.01×) |
| **EMSR357** (India Mahanadi) | 21.51%<br>(17.27% to 25.54%) | 42.32%<br>(36.24% to 48.51%) | 0.2853<br>(0.238 to 0.324) | 0.1664<br>(0.135 to 0.194) | 1.97×<br>(1.62× to 2.41×) |
| **EMSR445** (Ukraine Prut) | 42.29%<br>(30.97% to 53.24%) | 95.31%<br>(90.47% to 97.74%) | 0.5859<br>(0.465 to 0.683) | 0.4143<br>(0.303 to 0.519) | 2.25×<br>(1.80× to 3.04×) |
| **EMSR567** (Australia Mary) | 91.47%<br>(86.86% to 94.42%) | 15.01%<br>(10.56% to 19.51%) | 0.2578<br>(0.189 to 0.323) | 0.1480<br>(0.104 to 0.192) | 0.16×<br>(0.12× to 0.21×) |
| **EMSR286** (Colombia Cauca) | 28.74%<br>(8.23% to 55.00%) | 87.57%<br>(62.48% to 94.91%) | 0.4327<br>(0.148 to 0.678) | 0.2761<br>(0.080 to 0.513) | 3.05×<br>(1.62× to 8.88×) |
| **Held-Out Pooled (N=8)** | **18.47%** | **41.36%** | **0.2553** | **0.1464** | **2.24×** |
| **Held-Out Macro (N=8)** | **33.11%** | **55.33%** | **0.2706** | **0.1681** | — |
| EMSR439 (Bangladesh, Dev) | 0.00%<br>(0.00% to 0.00%) | 0.00%<br>(0.00% to 0.00%) | 0.0000<br>(0.000 to 0.000) | 0.0000<br>(0.000 to 0.000) | 0.00×<br>(0.00× to 0.01×) |
| EMSR629 (Pakistan, Dev) | 72.69%<br>(69.90% to 75.33%) | 82.60%<br>(81.15% to 83.97%) | 0.7733<br>(0.754 to 0.791) | 0.6304<br>(0.605 to 0.654) | 1.14×<br>(1.10× to 1.18×) |
| EMSR548 (Italy Catania, Dev) | 5.72%<br>(1.53% to 11.22%) | 16.97%<br>(8.12% to 24.28%) | 0.0855<br>(0.026 to 0.147) | 0.0447<br>(0.013 to 0.079) | 2.97×<br>(1.76× to 6.68×) |

*Notes:* † Macro summary 95% CIs come from two-stage hierarchical event-cluster bootstrapping ($N=8$, $B=2,000$); individual event rows report $640\text{ m}$ within-event spatial block-bootstrap CIs ($B=2,000$). When $TP + FP = 0$ in a bootstrap draw or cell, precision is treated strictly as undefined (NA; note EMSR439 point precision is $0/60 = 0.00\%$ pre-morphology and $0/11 = 0.00\%$ post-morphology because $FP > 0$). Area bias equals $(TP + FP)/(TP + FN_{\mathrm{res}})$.

---

### Table S4b Event-level observability factors, leave-one-event-out (LOEO) sensitivity, and alternative binning schemas

**Panel A: Event-level observability factor means and ranking performance (N = 8 held-out activations)**
| Event | Mean O | Resolvable % | Mean S_scale | Mean W_water | Mean G_geom | Mean T_terrain | Mean D_validity | Full AP → Res. AP | Skill ratio (Full → Res.) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| EMSR348 (Mozambique) | 0.7948 | 82.97% | 0.9709 | 0.9772 | 0.9915 | 0.9015 | 0.9212 | 0.15990 → 0.16086 | 3.03× → 3.10× |
| EMSR468 (Italy Tanaro) | 0.0567 | 3.45% | 0.9928 | 1.0000 | 0.8580 | 0.0651 | 1.0000 | 0.15435 → 0.20273 | 31.65× → 3.05× |
| EMSR517 (Germany Moselle) | 0.3673 | 36.55% | 0.9517 | 1.0000 | 0.9296 | 0.4133 | 1.0000 | 0.11169 → 0.14028 | 152.43× → 75.26× |
| EMSR464 (Vietnam) | 0.8624 | 92.31% | 0.9803 | 0.9754 | 0.9920 | 0.9062 | 1.0000 | 0.03256 → 0.03287 | 1.93× → 1.94× |
| EMSR357 (India Mahanadi) | 0.3710 | 37.82% | 0.9461 | 0.9934 | 0.9861 | 0.8384 | 0.4823 | 0.12134 → 0.18508 | 3.15× → 3.00× |
| EMSR445 (Ukraine Prut) | 0.5994 | 62.84% | 0.9401 | 1.0000 | 0.9691 | 0.6574 | 1.0000 | 0.54279 → 0.56233 | 20.44× → 14.22× |
| EMSR567 (Australia Mary) | 0.5334 | 55.03% | 0.9050 | 1.0000 | 0.9655 | 0.6191 | 1.0000 | 0.34912 → 0.38316 | 2.57× → 2.19× |
| EMSR286 (Colombia Cauca) | 0.0299 | 2.59% | 0.9916 | 1.0000 | 0.7920 | 0.0320 | 1.0000 | 0.15208 → 0.40700 | 1.10× → 1.79× |

**Panel B: Leave-one-event-out (LOEO) sensitivity folds (N = 7 held-out events retained per fold)**
| Omitted event (N = 7 kept) | Macro Full AP | Macro Res. AP | Macro relative gain | Pooled Full AP | Pooled Res. AP | Pooled relative gain | Cross-event r (O vs. Res. AP) | Cross-event ρ |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Omit EMSR348 | 0.20913 | 0.27335 | +30.71% | 0.08794 | 0.10738 | +22.10% | -0.175 | -0.214 |
| Omit EMSR468 | 0.20992 | 0.26737 | +27.36% | 0.11211 | 0.12324 | +9.93% | -0.381 | -0.357 |
| Omit EMSR517 | 0.21602 | 0.27629 | +27.90% | 0.11402 | 0.12632 | +10.78% | -0.299 | -0.536 |
| Omit EMSR464 | 0.22732 | 0.29163 | +28.29% | 0.16071 | 0.19084 | +18.75% | +0.039 | -0.071 |
| Omit EMSR357 | 0.21464 | 0.26989 | +25.74% | 0.11281 | 0.11678 | +3.52% | -0.279 | -0.429 |
| Omit EMSR445 | 0.15443 | 0.21600 | +39.86% | 0.10011 | 0.11044 | +10.33% | -0.560 | -0.643 |
| Omit EMSR567 | 0.18210 | 0.24159 | +32.67% | 0.10024 | 0.11839 | +18.12% | -0.300 | -0.500 |
| Omit EMSR286 | 0.21025 | 0.23819 | +13.29% | 0.11194 | 0.12298 | +9.86% | -0.084 | -0.250 |

**Panel C: Alternative observability binning sensitivity (Tertiles, Quartiles, and Deciles across 9,727,871 pixels)**
| Binning schema | Bin index & interval | Valid pixels | Prevalence | Precision | PR-AUC | Normalized skill ratio |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Tertiles (3 bins) | Bin 1: 0.00 to <0.33 | 3,942,121 | 1.57% | 11.18% | 0.0270 | 1.72× |
|  | Bin 2: 0.33 to <0.67 | 1,886,195 | 3.75% | 17.41% | 0.1219 | 3.25× |
|  | Bin 3: 0.67 to ≤1.00 | 3,899,555 | 6.30% | 16.39% | 0.1267 | 2.01× |
| Quartiles (4 bins) | Bin 1: 0.00 to <0.25 | 3,690,426 | 1.48% | 4.29% | 0.0176 | 1.19× |
|  | Bin 2: 0.25 to <0.50 | 1,301,164 | 4.24% | 17.50% | 0.1343 | 3.17× |
|  | Bin 3: 0.50 to <0.75 | 1,031,259 | 2.88% | 14.62% | 0.0897 | 3.11× |
|  | Bin 4: 0.75 to ≤1.00 | 3,705,022 | 6.45% | 16.49% | 0.1283 | 1.99× |
| Deciles (10 bins) | Bin 1: 0.00 to <0.10 | 3,446,428 | 1.48% | 0.00% | 0.0157 | 1.06× |
|  | Bin 2: 0.10 to <0.20 | 156,811 | 1.37% | 4.23% | 0.0553 | 4.05× |
|  | Bin 3: 0.20 to <0.30 | 190,091 | 1.82% | 3.57% | 0.0503 | 2.77× |
|  | Bin 4: 0.30 to <0.40 | 777,936 | 5.48% | 17.16% | 0.1520 | 2.77× |
|  | Bin 5: 0.40 to <0.50 | 420,324 | 2.52% | 20.53% | 0.1135 | 4.50× |
|  | Bin 6: 0.50 to <0.60 | 547,762 | 2.64% | 16.67% | 0.1030 | 3.90× |
|  | Bin 7: 0.60 to <0.70 | 332,995 | 3.02% | 14.59% | 0.0940 | 3.11× |
|  | Bin 8: 0.70 to <0.80 | 395,651 | 3.64% | 10.24% | 0.0664 | 1.82× |
|  | Bin 9: 0.80 to <0.90 | 779,002 | 4.08% | 12.46% | 0.0877 | 2.15× |
|  | Bin 10: 0.90 to ≤1.00 | 2,680,871 | 7.38% | 17.14% | 0.1370 | 1.86× |

*Note:* Computed from the unrounded decile statistics (10 bins of width 0.10 in observability_calibration.json), Spearman rank correlation between bin midpoint and PR-AUC is ρ = +0.5030 (p = 0.1383), and Spearman rank correlation between bin midpoint and Normalized Skill Ratio is ρ = -0.1879 (p = 0.6032)—both statistically non-significant and non-monotonic across moderate-to-high observability bins. Decile Bin 1 (0.00 to <0.10) records TP = 0, FP = 22 (0.00% precision); whenever TP + FP = 0 in any cell or bootstrap replicate, precision is treated strictly as undefined (NA).

---

### Table S4c Complete 32 Event × Candidate-score 2 × 2 contingency tables and Mantel–Haenszel weights underlying Table 4e (N = 792,620 predicted-positive pixels)
| Stratum & Event | Score interval (S_cand) | a_i (Res. TP) | b_i (Res. FP) | Res. prec. | c_i (Unres. TP) | d_i (Unres. FP) | Unres. prec. | Total n_i | a_i d_i / n_i | b_i c_i / n_i |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1: EMSR348 | 0.20 to <0.30 | 26,457 | 105,812 | 20.00% | 1,804 | 13,567 | 11.74% | 147,640 | 2,431.1983 | 1,292.9074 |
| 2: EMSR348 | 0.30 to <0.45 | 16,784 | 69,902 | 19.36% | 112 | 2,981 | 3.62% | 89,779 | 557.2918 | 87.2033 |
| 3: EMSR348 | 0.45 to <0.65 | 6,952 | 34,048 | 16.96% | 3 | 554 | 0.54% | 41,557 | 92.6777 | 2.4579 |
| 4: EMSR348 | 0.65 to 1.00 | 896 | 7,454 | 10.73% | 1 | 64 | 1.54% | 8,415 | 6.8145 | 0.8858 |
| 5: EMSR468 | 0.20 to <0.30 | 311 | 1,555 | 16.67% | 228 | 816 | 21.84% | 2,910 | 87.2082 | 121.8351 |
| 6: EMSR468 | 0.30 to <0.45 | 267 | 320 | 45.49% | 158 | 139 | 53.20% | 884 | 41.9830 | 57.1946 |
| 7: EMSR468 | 0.45 to <0.65 | 127 | 31 | 80.38% | 92 | 10 | 90.20% | 260 | 4.8846 | 10.9692 |
| 8: EMSR468 | 0.65 to 1.00 | 51 | 3 | 94.44% | 36 | 1 | 97.30% | 91 | 0.5604 | 1.1868 |
| 9: EMSR517 | 0.20 to <0.30 | 72 | 9,967 | 0.72% | 4 | 3,746 | 0.11% | 13,789 | 19.5599 | 2.8913 |
| 10: EMSR517 | 0.30 to <0.45 | 78 | 5,107 | 1.50% | 5 | 1,694 | 0.29% | 6,884 | 19.1941 | 3.7093 |
| 11: EMSR517 | 0.45 to <0.65 | 108 | 1,686 | 6.02% | 3 | 465 | 0.64% | 2,262 | 22.2016 | 2.2361 |
| 12: EMSR517 | 0.65 to 1.00 | 166 | 720 | 18.74% | 0 | 165 | 0.00% | 1,051 | 26.0609 | 0.0000 |
| 13: EMSR464 | 0.20 to <0.30 | 630 | 28,003 | 2.20% | 69 | 2,306 | 2.91% | 31,008 | 46.8518 | 62.3132 |
| 14: EMSR464 | 0.30 to <0.45 | 1,142 | 46,652 | 2.39% | 57 | 1,399 | 3.91% | 49,250 | 32.4398 | 53.9932 |
| 15: EMSR464 | 0.45 to <0.65 | 1,381 | 43,567 | 3.07% | 13 | 488 | 2.59% | 45,449 | 14.8282 | 12.4617 |
| 16: EMSR464 | 0.65 to 1.00 | 4,221 | 112,437 | 3.62% | 27 | 481 | 5.31% | 117,166 | 17.3284 | 25.9102 |
| 17: EMSR357 | 0.20 to <0.30 | 6,759 | 44,410 | 13.21% | 60 | 5,512 | 1.08% | 56,741 | 656.5906 | 46.9608 |
| 18: EMSR357 | 0.30 to <0.45 | 9,233 | 38,783 | 19.23% | 44 | 1,990 | 2.16% | 50,050 | 367.1063 | 34.0949 |
| 19: EMSR357 | 0.45 to <0.65 | 7,829 | 23,099 | 25.31% | 24 | 511 | 4.49% | 31,463 | 127.1531 | 17.6199 |
| 20: EMSR357 | 0.65 to 1.00 | 1,430 | 2,432 | 37.03% | 2 | 26 | 7.14% | 3,890 | 9.5578 | 1.2504 |
| 21: EMSR445 | 0.20 to <0.30 | 366 | 11,628 | 3.05% | 205 | 2,423 | 7.80% | 14,622 | 60.6496 | 163.0242 |
| 22: EMSR445 | 0.30 to <0.45 | 3,753 | 11,196 | 25.11% | 391 | 1,244 | 23.91% | 16,584 | 281.5203 | 263.9674 |
| 23: EMSR445 | 0.45 to <0.65 | 15,491 | 12,850 | 54.66% | 286 | 485 | 37.09% | 29,112 | 258.0769 | 126.2400 |
| 24: EMSR445 | 0.65 to 1.00 | 1,058 | 505 | 67.69% | 33 | 70 | 32.04% | 1,666 | 44.4538 | 10.0030 |
| 25: EMSR567 | 0.20 to <0.30 | 4,024 | 3,452 | 53.83% | 2,237 | 1,688 | 56.99% | 11,401 | 595.7821 | 677.3199 |
| 26: EMSR567 | 0.30 to <0.45 | 9,337 | 781 | 92.28% | 2,794 | 664 | 80.80% | 13,576 | 456.6712 | 160.7332 |
| 27: EMSR567 | 0.45 to <0.65 | 1,574 | 263 | 85.68% | 474 | 398 | 54.36% | 2,709 | 231.2484 | 46.0177 |
| 28: EMSR567 | 0.65 to 1.00 | 29 | 94 | 23.58% | 19 | 130 | 12.75% | 272 | 13.8603 | 6.5662 |
| 29: EMSR286 | 0.20 to <0.30 | 109 | 457 | 19.26% | 30 | 93 | 24.39% | 689 | 14.7126 | 19.8984 |
| 30: EMSR286 | 0.30 to <0.45 | 281 | 754 | 27.15% | 22 | 51 | 30.14% | 1,108 | 12.9341 | 14.9711 |
| 31: EMSR286 | 0.45 to <0.65 | 131 | 168 | 43.81% | 6 | 14 | 30.00% | 319 | 5.7492 | 3.1599 |
| 32: EMSR286 | 0.65 to 1.00 | 10 | 2 | 83.33% | 7 | 4 | 63.64% | 23 | 1.7391 | 0.6087 |
| **Total / MH sum (32)** | **≥0.20** | **121,057** | **618,138** | **16.38%** | **9,246** | **44,179** | **17.31%** | **792,620** | **6,558.8889** | **3,330.5908** |

*Notes:* Exact Mantel–Haenszel common odds ratio across all 32 disjoint Event × Candidate-score strata equals OR_MH = (Σ_i a_i d_i / n_i) / (Σ_i b_i c_i / n_i) = 6,558.888903 / 3,330.590823 = 1.9693 (1.969 at 3 d.p.; Robins–Breslow–Greenland 95% CI: 1.9093 to 2.0311; continuity-corrected χ²_CMH = 1,879.42, p < 1e-99; 640 m spatial block-bootstrap 95% CI: 1.4890 to 2.5449, p < 0.001; two-stage hierarchical event-cluster 95% CI: 1.0815 to 3.6455). Unadjusted marginal pooling across all events yields OR_marginal = (121,057 × 44,179) / (618,138 × 9,246) = 0.9358 (16.38% vs. 17.31% precision) due to event-composition (Simpson-type) confounding: temporally mismatched low-precision Vietnam EMSR464 (3.10% resolvable precision) contributes 32.2% (238,033 / 739,195) of all resolvable predictions versus 9.1% (4,840 / 53,425) of unresolvable predictions, whereas high-prevalence Australia EMSR567 (76.53% resolvable vs. 65.73% unresolvable precision; within-event OR = 1.700) contributes 59.7% (5,524 / 9,246) of all unresolvable flood pixels. Stratifying by event alone yields OR_MH,event = 2.2971, and joint Event × Candidate-score stratification yields OR_MH = 1.9693. Machine-readable counts are archived in results/flood_v1.0/table_4e_32_strata_2x2.csv and results/flood_v1.0/added_value_circularity_results.json.

---

### Table S4d Event × Observability-bin pre-morphology confusion counts across all eight held-out activations (40 cells; 9,727,871 CEMS-assessed pixels)
| Event | Observability bin (O) | Valid pixels | TP | FP | FN | TN | Precision |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| EMSR348 (Mozambique) | Bin 1 [0.0, 0.2) | 189,391 | 1 | 177 | 35 | 189,178 | 0.56% |
| EMSR348 (Mozambique) | Bin 2 [0.2, 0.4) | 170,095 | 1,918 | 14,707 | 20,950 | 132,520 | 11.54% |
| EMSR348 (Mozambique) | Bin 3 [0.4, 0.6) | 107,383 | 9 | 6,215 | 54 | 101,105 | 0.14% |
| EMSR348 (Mozambique) | Bin 4 [0.6, 0.8) | 142,346 | 47 | 11,521 | 175 | 130,603 | 0.41% |
| EMSR348 (Mozambique) | Bin 5 [0.8, 1.0] | 1,733,764 | 51,034 | 201,762 | 49,419 | 1,431,549 | 20.19% |
| EMSR468 (Italy) | Bin 1 [0.0, 0.2) | 1,636,871 | 2 | 0 | 1,387 | 1,635,482 | 100.00% |
| EMSR468 (Italy) | Bin 2 [0.2, 0.4) | 106,903 | 323 | 635 | 1,925 | 104,020 | 33.72% |
| EMSR468 (Italy) | Bin 3 [0.4, 0.6) | 58,813 | 406 | 1,011 | 1,845 | 55,551 | 28.65% |
| EMSR468 (Italy) | Bin 4 [0.6, 0.8) | 17,611 | 267 | 524 | 1,043 | 15,777 | 33.75% |
| EMSR468 (Italy) | Bin 5 [0.8, 1.0] | 19,659 | 272 | 705 | 1,503 | 17,179 | 27.84% |
| EMSR517 (Germany) | Bin 1 [0.0, 0.2) | 325,434 | 0 | 3 | 0 | 325,431 | 0.00% |
| EMSR517 (Germany) | Bin 2 [0.2, 0.4) | 140,040 | 9 | 4,054 | 20 | 135,957 | 0.22% |
| EMSR517 (Germany) | Bin 3 [0.4, 0.6) | 148,222 | 8 | 5,714 | 20 | 142,480 | 0.14% |
| EMSR517 (Germany) | Bin 4 [0.6, 0.8) | 107,997 | 46 | 5,475 | 32 | 102,444 | 0.83% |
| EMSR517 (Germany) | Bin 5 [0.8, 1.0] | 116,280 | 373 | 8,304 | 106 | 107,497 | 4.30% |
| EMSR464 (Vietnam) | Bin 1 [0.0, 0.2) | 827 | 2 | 36 | 8 | 781 | 5.26% |
| EMSR464 (Vietnam) | Bin 2 [0.2, 0.4) | 39,335 | 141 | 4,047 | 547 | 34,600 | 3.37% |
| EMSR464 (Vietnam) | Bin 3 [0.4, 0.6) | 17,741 | 76 | 2,054 | 73 | 15,538 | 3.57% |
| EMSR464 (Vietnam) | Bin 4 [0.6, 0.8) | 55,379 | 149 | 7,708 | 265 | 47,257 | 1.90% |
| EMSR464 (Vietnam) | Bin 5 [0.8, 1.0] | 482,420 | 7,172 | 221,488 | 1,634 | 252,126 | 3.14% |
| EMSR357 (India) | Bin 1 [0.0, 0.2) | 1,248,385 | 0 | 44 | 34,667 | 1,213,674 | 0.00% |
| EMSR357 (India) | Bin 2 [0.2, 0.4) | 146,272 | 73 | 4,980 | 709 | 140,510 | 1.44% |
| EMSR357 (India) | Bin 3 [0.4, 0.6) | 161,939 | 114 | 6,834 | 700 | 154,291 | 1.64% |
| EMSR357 (India) | Bin 4 [0.6, 0.8) | 94,095 | 74 | 4,359 | 622 | 89,040 | 1.67% |
| EMSR357 (India) | Bin 5 [0.8, 1.0] | 708,605 | 25,120 | 100,546 | 28,725 | 554,214 | 19.99% |
| EMSR445 (Ukraine) | Bin 1 [0.0, 0.2) | 51,863 | 4 | 6 | 230 | 51,623 | 40.00% |
| EMSR445 (Ukraine) | Bin 2 [0.2, 0.4) | 166,858 | 592 | 2,706 | 262 | 163,298 | 17.95% |
| EMSR445 (Ukraine) | Bin 3 [0.4, 0.6) | 223,517 | 650 | 4,006 | 99 | 218,762 | 13.96% |
| EMSR445 (Ukraine) | Bin 4 [0.6, 0.8) | 158,203 | 504 | 4,835 | 104 | 152,760 | 9.44% |
| EMSR445 (Ukraine) | Bin 5 [0.8, 1.0] | 258,354 | 19,833 | 28,848 | 527 | 209,146 | 40.74% |
| EMSR567 (Australia) | Bin 1 [0.0, 0.2) | 57,620 | 2 | 5 | 4,062 | 53,551 | 28.57% |
| EMSR567 (Australia) | Bin 2 [0.2, 0.4) | 197,419 | 3,339 | 1,806 | 15,159 | 177,115 | 64.90% |
| EMSR567 (Australia) | Bin 3 [0.4, 0.6) | 249,845 | 4,983 | 2,405 | 15,975 | 226,482 | 67.45% |
| EMSR567 (Australia) | Bin 4 [0.6, 0.8) | 152,650 | 3,757 | 1,711 | 17,313 | 129,869 | 68.71% |
| EMSR567 (Australia) | Bin 5 [0.8, 1.0] | 138,885 | 8,407 | 1,543 | 35,004 | 93,931 | 84.49% |
| EMSR286 (Colombia) | Bin 1 [0.0, 0.2) | 92,848 | 0 | 0 | 12,659 | 80,189 | NA |
| EMSR286 (Colombia) | Bin 2 [0.2, 0.4) | 1,105 | 22 | 66 | 89 | 928 | 25.00% |
| EMSR286 (Colombia) | Bin 3 [0.4, 0.6) | 626 | 73 | 170 | 6 | 377 | 30.04% |
| EMSR286 (Colombia) | Bin 4 [0.6, 0.8) | 365 | 79 | 187 | 0 | 99 | 29.70% |
| EMSR286 (Colombia) | Bin 5 [0.8, 1.0] | 1,906 | 422 | 1,120 | 39 | 325 | 27.37% |

---

### Table S5 Complete Sentinel-1 repeat-pair timing, causal Sentinel-2 acquisition, and antecedent ERA5 precipitation ledger across 11 activations

**Panel A: Satellite acquisition timing, repeat cycles, causal Sentinel-2 lags, and clear-sky fractions**
| Activation & Split | S1 Pre-event UTC (Repeat cycle) | S1 Post-event UTC (Orbit) | Causal S2 L2A UTC | S1–S2 lag (h) | S2 clear-sky fraction (SCL 4,5,6) | SAR-only fallback |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| EMSR439 (Bangladesh, Dev) | 2020-04-29 23:48:31 (24 d) | 2020-05-23 23:48:32 (77 Desc) | 2020-05-16 04:27:11 | 187.36 h | 33.32% | No |
| EMSR629 (Pakistan, Dev) | 2022-08-18 01:26:03 (12 d) | 2022-08-30 01:26:03 (78 Desc) | 2022-08-26 05:56:39 | 91.49 h | 26.50% | No |
| EMSR548 (Italy, Dev) | 2021-10-19 16:56:41 (6 d) | 2021-10-25 16:55:57 (44 Asc) | 2021-10-24 09:51:01 | 31.08 h | 0.00% | Yes (100% cloud) |
| EMSR348 (Mozambique, Held-out) | 2019-03-14 03:08:27 (6 d) | 2019-03-20 03:08:01 (6 Desc) | 2019-03-12 07:30:19 | 187.63 h | 0.01% | No |
| EMSR468 (Italy, Held-out) | 2020-09-21 17:23:24 (12 d) | 2020-10-03 17:23:24 (88 Asc) | 2020-09-28 10:20:31 | 127.05 h | 99.44% | No |
| EMSR517 (Germany, Held-out) | 2021-07-09 05:50:13 (6 d) | 2021-07-15 05:51:04 (37 Desc) | 2021-07-11 10:40:31 | 91.18 h | 10.75% | No |
| EMSR464 (Vietnam, Held-out) | 2020-10-06 11:05:44 (12 d) | 2020-10-18 11:05:44 (128 Asc) | 2020-10-17 03:17:29 | 31.80 h | 0.48% | No |
| EMSR357 (India, Held-out) | 2019-04-24 12:20:16 (12 d) | 2019-05-06 12:20:16 (85 Asc) | 2019-05-03 04:47:09 | 79.55 h | 0.00% | Yes (100% cloud) |
| EMSR445 (Ukraine, Held-out) | 2020-06-19 04:20:55 (6 d) | 2020-06-25 04:20:22 (109 Desc) | 2020-06-19 09:06:01 | 139.24 h | 87.17% | No |
| EMSR567 (Australia, Held-out) | 2022-02-11 19:14:07 (12 d) | 2022-02-23 19:14:07 (147 Desc) | 2022-02-18 00:02:41 | 139.19 h | 99.12% | No |
| EMSR286 (Colombia, Held-out) | 2018-05-09 10:49:45 (12 d) | 2018-05-21 10:49:46 (142 Desc) | 2018-05-17 15:36:19 | 91.22 h | 55.88% | No |

**Panel B: Antecedent 72-hour ERA5 hourly precipitation, 1991–2020 daily-aligned climatology, standardized anomaly, and M_rain gate**
| Activation & Split | Antecedent 72 h ERA5 UTC window | P_72h total (mm) | 1991–2020 daily-aligned 3-day mean ± SD (mm) | Anomaly Z_rain | S_rain score | Uniform tile gate M_rain |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| EMSR439 (Bangladesh, Dev) | 2020-05-20T23 to 2020-05-23T23Z | 18.4 | 32.60 ± 48.88 | -0.29 | 0.124 | 0.7373 |
| EMSR629 (Pakistan, Dev) | 2022-08-27T01 to 2022-08-30T01Z | 0.5 | 4.82 ± 13.23 | -0.33 | 0.050 | 0.7150 |
| EMSR548 (Italy, Dev) | 2021-10-22T16 to 2021-10-25T16Z | 32.6 | 6.49 ± 12.63 | +2.07 | 0.424 | 0.8272 |
| EMSR348 (Mozambique, Held-out) | 2019-03-17T03 to 2019-03-20T03Z | 43.9 | 15.69 ± 26.44 | +1.07 | 0.454 | 0.8362 |
| EMSR468 (Italy, Held-out) | 2020-09-30T17 to 2020-10-03T17Z | 87.8 | 13.47 ± 23.63 | +3.15 | 0.798 | 0.9395 |
| EMSR517 (Germany, Held-out) | 2021-07-12T05 to 2021-07-15T05Z | 78.6 | 6.80 ± 7.98 | +8.99 | 0.776 | 0.9327 |
| EMSR464 (Vietnam, Held-out) | 2020-10-15T11 to 2020-10-18T11Z | 564.2 | 52.62 ± 92.05 | +5.56 | 0.953 | 0.9859 |
| EMSR357 (India, Held-out) | 2019-05-03T12 to 2019-05-06T12Z | 7.8 | 5.13 ± 18.80 | +0.14 | 0.050 | 0.7150 |
| EMSR445 (Ukraine, Held-out) | 2020-06-22T04 to 2020-06-25T04Z | 30.6 | 7.96 ± 10.22 | +2.21 | 0.356 | 0.8068 |
| EMSR567 (Australia, Held-out) | 2022-02-20T19 to 2022-02-23T19Z | 21.7 | 14.11 ± 27.83 | +0.27 | 0.252 | 0.7756 |
| EMSR286 (Colombia, Held-out) | 2018-05-18T10 to 2018-05-21T10Z | 40.8 | 47.52 ± 27.72 | -0.24 | 0.259 | 0.7778 |

---

### Table S6 Regime-specific evidence-fusion presets, exact branch-selection rules, and physical parameter justification (operative_config.json & classify_biophysical_regime v0.2)
| Regime branch | Exact programmatic branch rule & confidence C (classify_biophysical_regime) | w_SAR / w_opt | Δσ⁰_thresh | f_max | Slope ramp (θ_flat → θ_cut) | Physical rationale & activations assigned |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Global Baseline | Default baseline blended with weight (1 − C) across every tile | 0.35 / 0.25 | −2.0 dB | 0.80 | 8.0° → 15.0° | Balanced SAR-prioritized fusion and conservative DEM pooling limit |
| INLAND_RIVERINE_PLUVIAL | (P_90 − P_10 relief > 60.0 m) or (steep fraction [θ > 8.0°] > 0.10) or (mean elev > 50.0 m and steep fraction > 0.05); C = clip(0.70 + 0.30 min(1, relief/200), 0.70, 0.95) | 0.35 / 0.25 | −2.0 dB | 0.80 | 6.0° → 12.0° | Tightened slope cutoff suppresses steep valley-wall runoff false positives (EMSR548, 468, 517, 445, 567, 286) |
| COASTAL_ESTUARINE_TIDAL | Else if is_coastal_aoi and (marine fraction > 0.04 or intertidal mudflat fraction > 0.03 or P_10 elev ≤ 3.0 m), where is_coastal_aoi = (marine > 0.05) or (mudflat > 0.035) or (P_10 ≤ 2.5 m and marine + mudflat > 0.03); C = clip(0.70 + 0.30(marine + mudflat), 0.70, 0.95) | 0.32 / 0.28 | −2.2 dB | 0.75 | 8.0° → 15.0° | Stricter backscatter drop and novelty cap suppress routine tidal mudflat wetting (EMSR439, 348, 464, 357) |
| INLAND_RIVERINE_MEGA | Else if flat fraction [θ ≤ 2.0°] ≥ 0.65 and (P_90 − P_10 relief ≤ 60.0 m) and dry-land fraction [f_perm < 0.10] ≥ 0.65; C = clip(0.75 + 0.25 flat_frac, 0.75, 0.98) | 0.40 / 0.25 | −2.0 dB | 0.80 | 8.0° → 15.0° | Upweights cloud-penetrating SAR across expansive flat alluvial floodplains (EMSR629; also triggered by unseen stress test EMSR446 AOI01 at C = 0.946) |
| WETLAND_SEASONAL | Else if seasonal-water fraction [0.10 ≤ f_perm < 0.80] ≥ 0.20; C = 0.75 | 0.30 / 0.30 | −2.0 dB | 0.60 | 8.0° → 15.0° | Equal optical-SAR weighting and strict permanent-water cap for vegetated wetlands (0/11 in cohort) |
| MIXED_UNCERTAIN | Fallback else branch or whenever C < 0.60 (sets blending weight to 0 so S_final = S_global) | 0.35 / 0.25 | −2.0 dB | 0.80 | 8.0° → 15.0° | Zero-override fallback to global physical parameters (0/11 in cohort) |
<!-- portrait -->

---

![Fig. S1 Validation maps part 1](../figures/figure_s2_validation_maps_part1.png)
**Fig. S1** Real five-channel Earth observation diagnostic comparisons on $10.0\text{ m}$ local UTM grids ($15.36\text{ km} \times 15.36\text{ km}$): EMSR348 Mozambique (EPSG:32737), EMSR517 Germany Moselle (EPSG:32632), EMSR464 Vietnam Ha Tinh (EPSG:32648, showing the CEMS analyzed footprint teal dashed boundary masking non-analyzed western slopes), and EMSR357 India Mahanadi (EPSG:32645, showing the eastern ascending Sentinel-1 orbit 85 boundary with western margin assigned as UNRESOLVED)

![Fig. S2 Validation maps part 2](../figures/figure_s3_validation_maps_part2.png)
**Fig. S2** Real five-channel Earth observation diagnostic comparisons on $10.0\text{ m}$ local UTM grids with CEMS assessed footprint boundaries (teal dashed): EMSR445 Ukraine Prut (EPSG:32635), EMSR286 Colombia Cauca (EPSG:32618, flood-only reference inside the canyon footprint excluding Not Analysed and mass-movement zones), EMSR439 Bangladesh Development (EPSG:32646), and EMSR548 Italy Catania Development (EPSG:32633)

---

### Table S7 Multi-epoch object-tracking software verification (Panel A) and unseen 36-day external wetland stress test on EMSR446 AOI01 Lake Kyoga, Uganda (Panel B)

**Panel A: Synthetic trajectory-lifecycle verification (tracker v2.0.0; IoU ≥ 0.20, IoS ≥ 0.50, max centroid distance 2,000 m, resolve_after = 2, reappear_max_epochs = 3)**
| Synthetic scenario | Verification scope | Key verified assertion | Real-world accuracy status |
| :--- | :--- | :--- | :--- |
| continuation_two_events | Multi-epoch identity persistence | IDF1 = 1.0, 0 ID switches, 2/2 matched tracks | Software check only (synthetic) |
| split_then_merge | Lineage topology transitions | Exact split and merge lineage edges recorded | Software check only (synthetic) |
| disappearance_then_reappearance | Gap-bridging state machine | Final state = REAPPEARED within 3-epoch window | Software check only (synthetic) |
| satellite_blackout_not_resolution | Observability blackout handling | 1 track retained in ACTIVE state during blackout | Software check only (synthetic) |
| recession_state | Area-drop hysteresis | Transitions to RECESSION when area drop ≥ 10% | Software check only (synthetic) |
| false_detections_isolated | Single-epoch clutter isolation | 2 isolated single-epoch detections separated (IDF1 = 0.75) | Software check only (synthetic) |
| prod_2km_continuation_and_isolation | Production 2,000 m matching radius | IDF1 = 1.0, 0 ID switches, 2/2 matched tracks | Software check only (synthetic) |

<!-- landscape -->

**Panel B: Unseen 36-day multi-epoch external stress test on EMSR446 AOI01 (Lake Kyoga, Uganda; 2020-07-27, 2020-08-08, 2020-09-01; label-blind areaOfInterestA centroid (484360, 146950) EPSG:32636, 1,811,044 valid ref px/epoch, prevalence 8.80% / 8.62% / 13.52%)**
| Configuration (S1B Orbit 50 Desc) | Track Precision | Track Recall | IDF1 | Missed-Event Rate | False-Track Rate | Per-Epoch Precision Range | Per-Epoch Recall Range | Per-Epoch F1 Range |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| rolling_12d_fused (operative baseline + causal S2) | 0.46% | 10.00% | 0.0136 | 90.00% | 99.54% | 9.47%–20.67% | 4.46%–6.76% | 0.0717–0.0854 |
| rolling_12d_sar_only (S2 ablated) | 0.00% | 3.33% | 0.0041 | 96.67% | 100.00% | 9.41%–17.66% | 5.73%–6.76% | 0.0787–0.0977 |
| dry_season_2019_fused (2019-05-10 pre-flood + causal S2) | 0.53% | 13.33% | 0.0150 | 86.67% | 99.47% | 18.96%–38.85% | 7.45%–9.85% | 0.1203–0.1427 |
| dry_season_2019_sar_only (2019-05-10 pre-flood, S2 ablated) | 0.00% | 6.67% | 0.0074 | 93.33% | 100.00% | 19.44%–37.90% | 8.82%–10.26% | 0.1213–0.1517 |

*Note:* Per-epoch predicted patch counts were 203, 75, 110 (rolling_12d_fused), 218, 74, 142 (rolling_12d_sar_only), 177, 178, 128 (dry_season_2019_fused), and 183, 183, 126 (dry_season_2019_sar_only) versus 9, 15, 28 CEMS reference objects. Temporal track fragmentation rate (fragmented reference tracks / 30 reference tracks) was 0.00% across all runs due to near-zero matched tracks. Track Recall and Track Precision use symmetric 0.50 epoch-overlap thresholds normalized by each track's own length ($\mathrm{matched\_epochs} / |\mathrm{ref}_i| \ge 0.50$ vs. $\mathrm{matched\_epochs} / |\mathrm{pred}_j| \ge 0.50$); consequently, when a 3-epoch predicted track matches a 1-epoch reference track on 1 epoch, it increments Track Recall and IDF1 while Track Precision remains 0.00%.

<!-- portrait -->
