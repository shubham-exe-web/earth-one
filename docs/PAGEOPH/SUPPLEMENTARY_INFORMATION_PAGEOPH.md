# Supplementary Information

**Journal:** *Pure and Applied Geophysics* (Springer Nature)  
**Article Title:** Observability-Aware Satellite Flood Inundation Mapping: Quantifying Multi-Modal Evidence Fusion, Physical Ambiguity, and Abstention Across Multi-Continent Regimes  
**Author:** Shubham Sharma  
**Affiliation:** School of Studies in Environmental Science, Pt. Ravishankar Shukla University, Raipur, Chhattisgarh, 492010, India  
**Corresponding Author Email:** ss677997@gmail.com  

---

### Table S1 Mathematical specification of evidence fusion and observability components (v2.3.1)
| Component | Physical Meaning | Input Datasets | Mathematical Formulation | Output Range | Resolution | Missing Data Handling |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| $S_{\mathrm{SAR}}$ | SAR Water Evidence | Sentinel-1 RTC ($\sigma^0_{\mathrm{VV}}, \sigma^0_{\mathrm{VH}}$) | $0.55 S_{\mathrm{SAR, VV}} + 0.45 S_{\mathrm{SAR, VH}}$; each $0.60 s_\Delta + 0.40 s_{\mathrm{abs}}$ | $[0.0, 1.0]$ | $10\text{ m}$ | Falls back to $S_{\mathrm{opt}}$ where SAR is masked |
| $S_{\mathrm{opt}}$ | Optical Water Evidence | Sentinel-2 L2A (B03, B08, B11, SCL) | $0.40 s_{\mathrm{NDWI}} + 0.60 s_{\mathrm{MNDWI}}$ where $\text{SCL} \in \{4, 5, 6\}$ | $[0.0, 1.0]$ | $10\text{ m}$ | Cloud/shadow masked; falls back smoothly to SAR |
| $S_{\mathrm{water}}$ | Primary Inundation Signal | $S_{\mathrm{SAR}}$, $S_{\mathrm{opt}}$, validity masks | $(w_{\mathrm{SAR}} S_{\mathrm{SAR}} + w_{\mathrm{opt}} S_{\mathrm{opt}})/(w_{\mathrm{SAR}} + w_{\mathrm{opt}})$ (Table S6 weights) | $[0.0, 1.0]$ | $10\text{ m}$ | Single-sensor fallback without penalty |
| $M_{\mathrm{novelty}}$ | Hydrologic Novelty Gate | JRC GSW (38-yr occurrence) | $\mathrm{clip}(1.0 - f_{\mathrm{perm}}/f_{\mathrm{max}}, 0, 1)$ ($f_{\mathrm{max}} \in \{0.60, 0.75, 0.80\}$) | $[0.0, 1.0]$ | $10\text{ m}$ | Neutral ($1.0$) if missing |
| $M_{\mathrm{terrain}}$ | Topographic Plausibility | Copernicus DEM GLO-30 ($\theta$) | $1$ ($\theta \le \theta_{\mathrm{flat}}$), linear ramp to $0$ ($\theta > \theta_{\mathrm{cut}}$) | $[0.0, 1.0]$ | $10\text{ m}$ | Bilinear resampling to $10\text{ m}$ UTM |
| $M_{\mathrm{rain}}$ | Antecedent Rainfall Gate | Open-Meteo ERA5 (centroid hourly; 1991–2020 daily-aligned clim.) | $M_{\mathrm{rain}} = 0.70 + 0.30 S_{\mathrm{rain}}$, $S_{\mathrm{rain}} = 0.05$ if $P_{72\mathrm{h}} < 15\text{ mm}$, else $\mathrm{clip}(0.60 P_{72\mathrm{h}}/100 + 0.40 (Z_{\mathrm{rain}}+1)/4, 0, 1) D_{\mathrm{peak}}$ | $[0.715, 1.00]$ | Tile scalar (centroid ERA5) | Positive floor ($0.715$), never suppresses floods |
| $S_{\mathrm{candidate}}$ | Gated Candidate Score | $S_{\mathrm{water}}, M_{\mathrm{novelty}}, M_{\mathrm{terrain}}, M_{\mathrm{rain}}$ | $S_{\mathrm{water}} \cdot M_{\mathrm{novelty}} \cdot M_{\mathrm{terrain}} \cdot M_{\mathrm{rain}}$ | $[0.0, 1.0]$ | $10\text{ m}$ | Multiplicative physical gating before observability |
| $D_{\mathrm{validity}}$ | Telemetry & DEM Validity | S1, S2 SCL, DEM | $(D_{\mathrm{SAR}} \lor D_{\mathrm{opt}}) \land D_{\mathrm{DEM}}$ | $\{0.0, 1.0\}$ | $10\text{ m}$ | $D=0 \implies O=0 \implies \mathrm{UNRESOLVED}$ |
| $T_{\mathrm{terrain}}$ | Slope Observability Penalty | DEM slope ($\theta$) | $\mathrm{clip}(1.0 - \theta/15.0^\circ, 0, 1)$ | $[0.0, 1.0]$ | $10\text{ m}$ | Penalizes foreshortening & steep shadow |
| $G_{\mathrm{geom}}$ | Radar Relief Roughness | DEM ($5 \times 5$ px $= 50\text{ m} \times 50\text{ m}$) | $\mathrm{clip}(1.0 - \Delta h_{50\mathrm{m}}/150.0\text{ m}, 0, 1)$ | $[0.0, 1.0]$ | $10\text{ m}$ | Layover & shadow susceptibility |
| $W_{\mathrm{water}}$ | Intertidal Ambiguity | DEM ($h$) & JRC ($f_{\mathrm{perm}}$) | $0.35$ if $h \le 2.5\text{ m} \land 0.10 \le f_{\mathrm{perm}} < 0.70$, else $1.0$ | $\{0.35, 1.0\}$ | $10\text{ m}$ | Attenuates periodic tidal flats |
| $S_{\mathrm{scale}}$ | Corridor Inradius Proxy | Distance inside $V=(\theta\le 5^\circ)\lor(f_{\mathrm{perm}}>0)$ | $\mathrm{clip}(d_{\mathrm{valley}}/20.0\text{ m}, 0.50, 1.0)$ if $V$ else $1.0$ | $[0.50, 1.0]$ | $10\text{ m}$ | Potential-valley boundary proximity ($20\text{ m}$ proxy cutoff) |
| $O$ | Continuous Observability | $D \cdot T \cdot G \cdot W \cdot S$ | Multiplicative product of five factors | $[0.0, 1.0]$ | $10\text{ m}$ | $O < 0.50 \implies \mathrm{UNRESOLVED}$ abstention |

### Table S2 Earth observation data sources and reprojection contract
| Dataset | Collection / API | Native Spacing | Target $10.0\text{ m}$ UTM Processing | Operative Notes |
| :--- | :--- | :--- | :--- | :--- |
| Sentinel-1 SAR RTC | Planetary Computer sentinel-1-rtc | $10\text{ m}$ GRD RTC | Reprojected to local UTM bilinear; same-orbit/pass $6\text{–}24\text{ d}$ pre-event repeat | Exact transformed UTM tile polygon overlap checked |
| Sentinel-2 MSI L2A | Planetary Computer sentinel-2-l2a | $10\text{ m}$ (B03/08), $20\text{ m}$ (B11/SCL) | Strictly causal $0 \le t_{\mathrm{S1}} - t_{\mathrm{S2}} \le 8\text{ d}$; bilinear reflectance, nearest SCL | Clear classes strictly $\{4, 5, 6\}$ |
| Copernicus DEM GLO-30 | Planetary Computer cop-dem-glo-30 | $30\text{ m}$ | Bilinear to $10.0\text{ m}$ metric UTM prior to slope & $50\text{ m}$ relief | Valid DEM fraction $1.0000$ on all 11 events |
| JRC Surface Water | Planetary Computer jrc-gsw | $30\text{ m}$ | Nearest-neighbor resampling of 38-yr occurrence to $10.0\text{ m}$ UTM | Valid JRC fraction $1.0000$ on all 11 events |
| ERA5 Precip. & Climatology | Open-Meteo Historical Weather API | Hourly event / Daily 30-yr clim. | Hourly sum $\sum_{h=t-72}^{t-1} P_h$ plus 1991–2020 rolling 3-day daily precipitation_sum baseline | Daily-aligned 72-h baseline climatology |

### Table S3 CEMS activation master manifest, reference sensors, and measured Sentinel-1-to-reference separation
| Activation | Region & Country | Cohort Role | CEMS Reference Platform | Reference Resolution | $\Delta t = t_{\mathrm{S1}} - t_{\mathrm{ref}}$ | Bundled Shapefile Reference (data/cems_reference_vectors/) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| EMSR439 | Bangladesh (Meghna Estuary) | Development | Pléiades-1A/1B VHR Optical | $0.5\text{ m}$ | $-4.79\text{ h}$ | EMSR439 AOI, footprint & observed-event vectors |
| EMSR629 | Pakistan (Sindh Indus Basin) | Development | SPOT-6/7 VHR Optical | $1.5\text{ m}$ | $-6.32\text{ h}$ | EMSR629 AOI, footprint & observed-event vectors |
| EMSR548 | Italy (Catania Plain, Sicily) | Development | Pléiades-1A/1B VHR Optical | $0.5\text{ m}$ | $-17.30\text{ h}$ | EMSR548 AOI, footprint & observed-event vectors |
| EMSR348 | Mozambique (Quelimane) | Held-Out ($H$) | WorldView-2 VHR Optical | $0.5\text{ m}$ | $-5.62\text{ h}$ | EMSR348 AOI, footprint & observed-event vectors |
| EMSR468 | Italy (Tanaro Valley) | Held-Out ($M$) | SPOT-7 + Aerial Orthophotos | $1.5\text{ m} / 0.2\text{ m}$ | $-17.11\text{ h}$ | EMSR468 AOI, footprint & observed-event vectors |
| EMSR517 | Germany (Moselle Valley) | Held-Out ($M$) | Pléiades + DLR Aerial Survey | $0.5\text{ m} / 0.2\text{ m}$ | $-5.40\text{ h}$ | EMSR517 AOI, footprint & observed-event vectors |
| EMSR464 | Vietnam (Ha Tinh)‡ | Held-Out ($M$) | Sentinel-2 L2A & SPOT-6 | $10\text{ m} / 1.5\text{ m}$ | $-40.24\text{ h}$ | EMSR464 AOI, footprint & observed-event vectors |
| EMSR357 | India (Mahanadi Delta) | Held-Out ($H$) | Cartosat-2 / WorldView-3 Optical | $0.3\text{–}0.8\text{ m}$ | $+54.34\text{ h}$ | EMSR357 AOI, footprint & observed-event vectors |
| EMSR445 | Ukraine (Prut River) | Held-Out ($M$) | SPOT-6/7 VHR Optical | $1.5\text{ m}$ | $-4.16\text{ h}$ | EMSR445 AOI, footprint & observed-event vectors |
| EMSR567 | Australia (Mary River)§* | Held-Out ($M$) | RADARSAT-2 & SPOT-7 | $3.0\text{ m} / 1.5\text{ m}$ | $-109.96\text{ h}$ | EMSR567 AOI, footprint & observed-event vectors |
| EMSR286 | Colombia (Cauca Canyon) | Held-Out ($H$) | Pléiades-1A VHR Optical | $0.5\text{ m}$ | $+67.33\text{ h}$ | EMSR286 AOI, footprint & observed-event vectors |

‡ Mixed optical reference provenance (Sentinel-2 + SPOT-6); § mixed radar/optical reference provenance (RADARSAT-2 + SPOT-7); * out-of-window ($> 72\text{ h}$) S1–reference offset excluded from the $\le 72\text{ h}$ sensitivity subset (Section 3.1b).

### Table S4 CEMS-validated event-level observability factors ($S, W, G, T, D$), prevalence, AP, and skill ratios
| Activation | Mean $\bar{O}$ | $f_{\mathrm{res}}$ (%) | $\bar{S}_{\mathrm{scale}}$ | $\bar{W}_{\mathrm{water}}$ | $\bar{G}_{\mathrm{geom}}$ | $\bar{T}_{\mathrm{slope}}$ | $\bar{D}_{\mathrm{valid}}$ | Full AP | Res. AP | Full Skill | Res. Skill |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| EMSR348 (Mozambique) | $0.7948$ | $82.97\%$ | $0.9709$ | $0.9772$ | $0.9915$ | $0.9015$ | $0.9212$ | $0.15990$ | $0.16086$ | $3.03\times$ | $3.10\times$ |
| EMSR468 (Italy Tanaro) | $0.0567$ | $3.45\%$ | $0.9928$ | $1.0000$ | $0.8580$ | $0.0651$ | $1.0000$ | $0.15435$ | $0.20273$ | $31.65\times$ | $3.05\times$ |
| EMSR517 (Germany Moselle) | $0.3673$ | $36.55\%$ | $0.9517$ | $1.0000$ | $0.9296$ | $0.4133$ | $1.0000$ | $0.11169$ | $0.14028$ | $152.43\times$ | $75.26\times$ |
| EMSR464 (Vietnam) | $0.8624$ | $92.31\%$ | $0.9803$ | $0.9754$ | $0.9920$ | $0.9062$ | $1.0000$ | $0.03256$ | $0.03287$ | $1.93\times$ | $1.94\times$ |
| EMSR357 (India Mahanadi) | $0.3710$ | $37.82\%$ | $0.9461$ | $0.9934$ | $0.9861$ | $0.8384$ | $0.4823$ | $0.12134$ | $0.18508$ | $3.15\times$ | $3.00\times$ |
| EMSR445 (Ukraine Prut) | $0.5994$ | $62.84\%$ | $0.9401$ | $1.0000$ | $0.9691$ | $0.6574$ | $1.0000$ | $0.54279$ | $0.56233$ | $20.44\times$ | $14.22\times$ |
| EMSR567 (Australia Mary) | $0.5334$ | $55.03\%$ | $0.9050$ | $1.0000$ | $0.9655$ | $0.6191$ | $1.0000$ | $0.34912$ | $0.38316$ | $2.57\times$ | $2.19\times$ |
| EMSR286 (Colombia Cauca) | $0.0299$ | $2.59\%$ | $0.9916$ | $1.0000$ | $0.7920$ | $0.0320$ | $1.0000$ | $0.15208$ | $0.40700$ | $1.10\times$ | $1.79\times$ |
| Held-Out Macro Mean ($N=8$) | **$0.4519$** | **$46.70\%$** | **$0.9598$** | **$0.9933$** | **$0.9355$** | **$0.5541$** | **$0.9254$** | **$0.20298$** | **$0.25929$** | **$27.04\times$** | **$13.07\times$** |

*Cross-Event Correlations ($N=8$, combined CEMS-validated):* $\bar{O}$ vs. Full AP ($r=+0.092, p=0.829$; $\rho=+0.071, p=0.867$), Res. AP ($r=-0.255, p=0.542$; $\rho=-0.381, p=0.352$), Full SR ($r=-0.189, p=0.655$; $\rho=-0.190, p=0.651$), Res. SR ($r=-0.081, p=0.849$; $\rho=+0.095, p=0.823$).

### Table S5 Complete Sentinel-1 repeat pair, causal Sentinel-2 acquisition, and antecedent ERA5 ledger across 11 activations
| Activation | S1 Pre-Event Time (UTC, Cycle) | S1 Post Time (UTC) | S2 L2A Causal Time (UTC) | S1–S2 Gap (h) | S2 Clear Frac. ($\mathrm{SCL} \in \{4,5,6\}$) | SAR-Only Fallback | ERA5 $72\text{ h}$ Antecedent Hourly Window | $P_{72\mathrm{h}}$ (mm) | Daily-Aligned Clim. Mean $\pm$ SD | $Z_{\mathrm{rain}}$ |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| EMSR439 (Dev) | 2020-04-29 23:48:31 (24 d) | 2020-05-23 23:48:32 | 2020-05-16 04:27:11 | $187.36\text{ h}$ | $33.32\%$ | No | 2020-05-20T23 to 2020-05-23T23 | $18.4$ | $32.60 \pm 48.88$ | $-0.29$ |
| EMSR629 (Dev) | 2022-08-18 01:26:03 (12 d) | 2022-08-30 01:26:03 | 2022-08-26 05:56:39 | $91.49\text{ h}$ | $26.50\%$ | No | 2022-08-27T01 to 2022-08-30T01 | $0.5$ | $4.82 \pm 13.23$ | $-0.33$ |
| EMSR548 (Dev) | 2021-10-19 16:56:41 (6 d) | 2021-10-25 16:55:57 | 2021-10-24 09:51:01 | $31.08\text{ h}$ | $0.00\%$ | Yes (100% cloud) | 2021-10-22T16 to 2021-10-25T16 | $32.6$ | $6.49 \pm 12.63$ | $+2.07$ |
| EMSR348 | 2019-03-14 03:08:27 (6 d) | 2019-03-20 03:08:01 | 2019-03-12 07:30:19 | $187.63\text{ h}$ | $0.01\%$ | No (partial edge) | 2019-03-17T03 to 2019-03-20T03 | $43.9$ | $15.69 \pm 26.44$ | $+1.07$ |
| EMSR468 | 2020-09-21 17:23:24 (12 d) | 2020-10-03 17:23:24 | 2020-09-28 10:20:31 | $127.05\text{ h}$ | $99.44\%$ | No | 2020-09-30T17 to 2020-10-03T17 | $87.8$ | $13.47 \pm 23.63$ | $+3.15$ |
| EMSR517 | 2021-07-09 05:50:13 (6 d) | 2021-07-15 05:51:04 | 2021-07-11 10:40:31 | $91.18\text{ h}$ | $10.75\%$ | No | 2021-07-12T05 to 2021-07-15T05 | $78.6$ | $6.80 \pm 7.98$ | $+8.99$ |
| EMSR464 | 2020-10-06 11:05:44 (12 d) | 2020-10-18 11:05:44 | 2020-10-17 03:17:29 | $31.80\text{ h}$ | $0.48\%$ | No | 2020-10-15T11 to 2020-10-18T11 | $564.2$ | $52.62 \pm 92.05$ | $+5.56$ |
| EMSR357 | 2019-04-24 12:20:16 (12 d) | 2019-05-06 12:20:16 | 2019-05-03 04:47:09 | $79.55\text{ h}$ | $0.00\%$ | Yes (100% cloud) | 2019-05-03T12 to 2019-05-06T12 | $7.8$ | $5.13 \pm 18.80$ | $+0.14$ |
| EMSR445 | 2020-06-19 04:20:55 (6 d) | 2020-06-25 04:20:22 | 2020-06-19 09:06:01 | $139.24\text{ h}$ | $87.17\%$ | No | 2020-06-22T04 to 2020-06-25T04 | $30.6$ | $7.96 \pm 10.22$ | $+2.22$ |
| EMSR567 | 2022-02-11 19:14:07 (12 d) | 2022-02-23 19:14:07 | 2022-02-18 00:02:41 | $139.19\text{ h}$ | $99.12\%$ | No | 2022-02-20T19 to 2022-02-23T19 | $21.7$ | $14.11 \pm 27.83$ | $+0.27$ |
| EMSR286 | 2018-05-09 10:49:45 (12 d) | 2018-05-21 10:49:46 | 2018-05-17 15:36:19 | $91.22\text{ h}$ | $55.88\%$ | No | 2018-05-18T10 to 2018-05-21T10 | $40.8$ | $47.52 \pm 27.72$ | $-0.24$ |

*Note:* Event $P_{72\mathrm{h}}$ accumulates strictly antecedent hourly ERA5 precipitation over $[t_{\mathrm{hour}} - 72\text{ h}, t_{\mathrm{hour}})$; climatological means and standard deviations (1991–2020) are computed from rolling 3-day sums of daily ERA5 precipitation totals.

### Table S6 Regime-specific evidence-fusion parameters (regime_router v0.2 in operative_config.json)
| Regime Branch | Activation Rule Summary | $w_{\mathrm{SAR}}$ | $w_{\mathrm{opt}}$ | Linear Weights ($w_{\mathrm{nov}}, w_{\mathrm{rain}}, w_{\mathrm{terr}}$)* | $\Delta\sigma^0_{\mathrm{thresh}}$ | $f_{\mathrm{max}}$ | Slope Transition ($\theta_{\mathrm{flat}} \to \theta_{\mathrm{cut}}$) | Events Assigned in Study |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Global Baseline | Default / blended baseline ($1 - C$) | $0.35$ | $0.25$ | $0.20, 0.10, 0.10$ | $-2.0\text{ dB}$ | $0.80$ | $8.0^\circ \to 15.0^\circ$ | Fallback for all scenes |
| INLAND_RIVERINE_PLUVIAL | Relief $>60\text{ m}$ or steep $>10\%$ or (elev $>50\text{ m}$ & steep $>5\%$) | $0.35$ | $0.25$ | $0.20, 0.10, 0.10$ | $-2.0\text{ dB}$ | $0.80$ | **$6.0^\circ \to 12.0^\circ$** | 548, 468, 517, 445, 567, 286 |
| COASTAL_ESTUARINE_TIDAL | Coastal AOI & (marine $>4\%$ or mudflat $>3\%$ or $P_{10} \le 3\text{ m}$) | **$0.32$** | **$0.28$** | $0.25, 0.08, 0.07$ | **$-2.2\text{ dB}$** | **$0.75$** | $8.0^\circ \to 15.0^\circ$ | 439, 348, 464, 357 |
| INLAND_RIVERINE_MEGA | Flat $\ge 65\%$, relief $\le 60\text{ m}$, dry land $\ge 65\%$ | **$0.40$** | $0.25$ | $0.20, 0.10, 0.05$ | $-2.0\text{ dB}$ | $0.80$ | $8.0^\circ \to 15.0^\circ$ | 629 |
| WETLAND_SEASONAL | Seasonal water $\ge 20\%$ (outside preceding branches) | **$0.30$** | **$0.30$** | $0.30, 0.05, 0.05$ | $-2.0\text{ dB}$ | **$0.60$** | $8.0^\circ \to 15.0^\circ$ | None (0 / 11 in cohort) |
| MIXED_UNCERTAIN | Fallback or router confidence $C < 0.60$ ($C \to 0$) | $0.35$ | $0.25$ | $0.20, 0.10, 0.10$ | $-2.0\text{ dB}$ | $0.80$ | $8.0^\circ \to 15.0^\circ$ | None (0 / 11 in cohort) |

*Note:* Under gated physics fusion, $w_{\mathrm{SAR}}$ and $w_{\mathrm{opt}}$ combine valid SAR and optical water layers, whereas linear weights apply only in legacy linear blending. Numeric presets are stored in configs/flood/v2.3_operative_utm10m/operative_config.json (release v2.3.1-publication) and loaded via load_regime_router_config(), whereas branch-selection rules and confidence formulas ($C$) reside in classify_biophysical_regime() inside src/earth_one/regime_router.py. All regimes apply $2 \times 2$ morphological opening and detection threshold $T_{\mathrm{det}} = 0.20$.

---

![Fig. S1 Validation maps part 1](../figures/figure_s2_validation_maps_part1.png)
**Fig. S1** Real five-channel Earth observation diagnostic comparisons on $10.0\text{ m}$ local UTM grids ($15.36\text{ km} \times 15.36\text{ km}$): EMSR348 Mozambique (EPSG:32737), EMSR517 Germany Moselle (EPSG:32632), EMSR464 Vietnam Ha Tinh (EPSG:32648, showing the CEMS analyzed footprint teal dashed boundary masking non-analyzed western slopes), and EMSR357 India Mahanadi (EPSG:32645, showing the eastern ascending Sentinel-1 orbit 85 boundary with western margin assigned as UNRESOLVED)

![Fig. S2 Validation maps part 2](../figures/figure_s3_validation_maps_part2.png)
**Fig. S2** Real five-channel Earth observation diagnostic comparisons on $10.0\text{ m}$ local UTM grids with CEMS assessed footprint boundaries (teal dashed): EMSR445 Ukraine Prut (EPSG:32635), EMSR286 Colombia Cauca (EPSG:32618, flood-only reference inside the canyon footprint excluding Not Analysed and mass-movement zones), EMSR439 Bangladesh Development (EPSG:32646), and EMSR548 Italy Catania Development (EPSG:32633)
