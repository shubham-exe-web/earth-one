# Point-by-Point Response-to-Reviewers & Scientific Revision Matrix (Version 17)

**Journal:** *Pure and Applied Geophysics* (PAGEOPH), Springer Nature  
**Manuscript No.:** PAGEOPH-D-24-00842  
**Title:** *Observability-Aware Satellite Flood Inundation Mapping: Quantifying Multi-Modal Evidence Fusion, Physical Ambiguity, and Abstention Across Multi-Continent Regimes*  
**Author:** Shubham Sharma (Sole Author)  
**Corresponding Author:** Shubham Sharma (`ss677997@gmail.com`)  
**Software Release & Git Archive:** `v1.0.0-frozen-publication` (historical baseline metadata), `v2.3.1-publication` (authoritative real-EO benchmark release) | [https://github.com/shubham-exe-web/earth-one](https://github.com/shubham-exe-web/earth-one)  
**Three-Stage Provenance:** Stage 1 EO extraction `ab9d2ed5` (`eo_tensor_sha256` immutable) | Stage 2 `M_ref-valid` refresh `3afb2b1b` | Stage 3 evaluation `3afb2b1b` (`operative_config.json` `SHA-256: 6e374d9e76d10d1d2b9f396f7eb907279f0bb7935c7ab746db15c3ff331d53d8`)  
**Zenodo Open Reproducibility Package (Staged Drafts):** `10.5281/zenodo.22079754` (Software) & `10.5281/zenodo.22079753` (Data), Deposition `22065695` (reserved for post-acceptance publication; live code/data hosted at GitHub `v2.3.1-publication`)  

---

## Executive Summary of Version 17 Scientific & Provenance Revisions (Reconciled Dynamic Outputs)

1. **Blocker Fixed — Combined CEMS Reference Validity ($M_{\text{ref-valid}} = M_{\text{AOI}} \cap M_{\text{ImageFootprint}} \cap \neg M_{\text{NotAnalysed}}$):**  
   Bundled all 11 `{ACT}_image_footprint_a.shp` (`sensor_metadata_a` in `EMSR286`) files into `data/cems_reference_vectors/` and updated `rasterize_cems_reference_masks()` to exclude internal `'Not Analysed'` / `'Not Analysed - No data'` polygons (`EMSR629`: `-10,721` px; `EMSR348`: `-16,317` px [`-18` flood]; `EMSR468`: `-7,161` px; `EMSR286`: `-10,581` px [`-58` flood]), evaluating strictly over **`9,727,871` CEMS-validated held-out pixels** (`9,146,497` unanalyzed pixels excluded).
2. **Three-Stage Provenance Separation (`real_eo_extraction_manifest.json`, `held_out_evaluation_summary.json`, `observability_calibration.json`):**  
   Recorded Stage 1 EO extraction commit (`ab9d2ed5ef55ab4bbe2aa59f6c5e635988d4c627`, parent `3a501bc37d07f3753b49da7316e029f251588db6`, `resumed_from_cache=false`) + immutable `eo_tensor_sha256`, Stage 2 `M_ref-valid` refresh hashes (`ref_mask_sha256`, `ref_valid_mask_sha256`), and Stage 3 evaluation commit + `operative_config_sha256`.
3. **Router Symbol, Table 2a Label, High-DPI Figure 1 & Honest Zenodo Status:**  
   Corrected `classify_aoi_regime()` $\to$ `classify_biophysical_regime()` (`src/earth_one/regime_router.py`); clarified Table 2a Macro row reports Mean Valid Px/Event (`1,215,984`) alongside Concatenated Pool (`9,727,871`); regenerated 600 DPI PNG + vector SVG Figure 1 (`generate_reconciled_figures.py`); clarified reserved/staged status of Zenodo DOIs.

---

## Reconciled Core Version 17 Results Mapping (`9,727,871` Combined CEMS-Validated Pixels)

- **Table 2a (`9,727,871` px, $N=8$):**  
  - Full Macro AP $= 0.20298$ ($\overline{SR}_{\text{event}} = 27.04\times$), Pooled AP $= 0.10999$ ($SR_{\text{pool}} = 2.83\times$, $\pi_{\text{pool}} = 3.89\%$).  
  - Resolvable ($O \ge 0.50$, `48.69%`, `4,736,281` px): Macro AP $= 0.25929$ (`+27.7%`, $\overline{SR}_{\text{event}} = 13.07\times$, $8/8 >$ chance), Pooled AP $= 0.12326$ (`+12.1%`, $SR_{\text{pool}} = 2.17\times$).  
  - Events: EMSR348 ($\Delta t=-5.62$ h, valid `2,342,979`): AP $0.15990 \to 0.16086$ ($\Delta=+0.00097$ [$-0.0056, +0.0058$]) | EMSR468 ($\Delta t=-17.11$ h, valid `1,839,857`): AP $0.15435 \to 0.20273$ ($\Delta=+0.04838$ [$+0.0244, +0.0797$]) | EMSR517 ($\Delta t=-5.40$ h, valid `837,973`): AP $0.11169 \to 0.14028$ ($\Delta=+0.02860$ [$+0.0000, +0.0519$]) | EMSR464 ($\Delta t=-40.24$ h, valid `595,702`): AP $0.03256 \to 0.03287$ ($\Delta=+0.00030$ [$-0.0002, +0.0010$]) | EMSR357 ($\Delta t=+54.34$ h, valid `2,359,296`): AP $0.12134 \to 0.18508$ ($\Delta=+0.06374$ [$+0.0506, +0.0791$]) | EMSR445 ($\Delta t=-4.16$ h, valid `858,795`): AP $0.54279 \to 0.56233$ ($\Delta=+0.01954$ [$+0.0121, +0.0296$]) | EMSR567 ($\Delta t=-109.96$ h, valid `796,419`): AP $0.34912 \to 0.38316$ ($\Delta=+0.03404$ [$+0.0210, +0.0459$]) | EMSR286 ($\Delta t=+67.33$ h, valid `96,850`): AP $0.15208 \to 0.40700$ ($\Delta=+0.25492$ [$+0.0971, +0.4655$]).
- **Temporal Sensitivity (`Section 3.1b`):** `<=24h` ($N=4$): Macro `0.24218 -> 0.26655`, Pooled `0.18963 -> 0.20474`; `<=72h` ($N=7$): Macro `0.18210 -> 0.24159`, Pooled `0.10024 -> 0.11839`.
- **Unresolved Abstention (`Table 2b Panel C`):** $FN_{\text{unres}} = 109,744$ (`29.01%` of `378,295` ref px), $TN_{\text{unres}} = 4,881,846$.
- **Table 3 Reliability Audit (`9,727,871` px, $B=2,000$):**  
  - Bin 1: Prec `3.90%`, AP `0.0171`, NSR `1.16x`; Bin 5: Prec `16.64%`, AP `0.1304`, NSR `1.96x`.  
  - Isotonic BSS: `BS_raw = 0.0462`, `BSS_cal = -0.5724`. Within-event block correlation median $r = +0.189$ ($95\%$ CI `[-0.331, +0.713]`, `1779/2000` valid).
- **LOCO Ablation (`Table 4C`, `48.69%` coverage):** O_full: 0.25929 (FP 618,138) | O_no_scale: 0.25954 (FP 623,497) | O_no_water: 0.26011 (FP 622,672) | O_no_geom: 0.25909 (FP 618,063) | O_no_slope: 0.25555 (FP 613,874) | O_no_validity: 0.25731 (FP 571,275) | O_random: 0.20766 (FP 493,884).
- **Dev Sweep (`Section 2.5`, $N=3$):** Frozen `(0.20, 0.50)` Macro $F_1 = 0.2722$, Pooled $F_1 = 0.7491$, FP `416,248` (`-4.28%` vs unconstrained), BSS `<0.50 = +0.1154` vs `>=0.50 = +0.4290`.
