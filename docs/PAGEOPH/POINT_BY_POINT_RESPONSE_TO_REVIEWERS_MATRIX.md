# Point-by-Point Response-to-Reviewers & Scientific Revision Matrix (Version 17)

**Journal:** *Pure and Applied Geophysics* (PAGEOPH), Springer Nature  
**Manuscript No.:** PAGEOPH-D-24-00842  
**Title:** *Observability-Aware Satellite Flood Inundation Mapping: Quantifying Multi-Modal Evidence Fusion, Physical Ambiguity, and Abstention Across Multi-Continent Regimes*  
**Author:** Shubham Sharma (Sole Author)  
**Corresponding Author:** Shubham Sharma (`ss677997@gmail.com`)  
**Software Release & Git Archive:** `v1.0.0-frozen-publication` (historical baseline metadata), `v2.3.1-publication` (authoritative real-EO benchmark release) | [https://github.com/shubham-exe-web/earth-one](https://github.com/shubham-exe-web/earth-one)  
**Four-Stage Provenance:** Stage 1 EO extraction `ab9d2ed5` (`eo_tensor_sha256` immutable) | Stage 2 source-vectors `ed607cc7` | Stage 3 `M_ref-valid` refresh `ed607cc7` (`eo_tensors_verified_identical=True`) | Stage 4 evaluation `a4070c8b` (`operative_config.json` `SHA-256: 6e374d9e76d10d1d2b9f396f7eb907279f0bb7935c7ab746db15c3ff331d53d8`)  
**Zenodo Open Reproducibility Package (Staged Drafts):** `10.5281/zenodo.22079754` (Software) & `10.5281/zenodo.22079753` (Data), Deposition `22065695` (reserved for post-acceptance publication; live code/data hosted at GitHub `v2.3.1-publication`)  

---

## Executive Summary of Version 18 Scientific, Provenance & PAGEOPH Journal Compliance Revisions

1. **Combined CEMS Reference Validity ($M_{\text{ref-valid}} = M_{\text{AOI}} \cap M_{\text{ImageFootprint}} \cap \neg M_{\text{NotAnalysed}}$):**  
   Bundled all 11 `{ACT}_image_footprint_a.shp` (`sensor_metadata_a` in `EMSR286`) files into `data/cems_reference_vectors/` and updated `rasterize_cems_reference_masks()` to exclude internal `'Not Analysed'` sectors, evaluating strictly over **`9,727,871` CEMS-assessed held-out pixels** (`9,146,497` `reference_invalid_excluded_pixels`). Unmapped pixels inside this assessed domain are treated conservatively as **reference-background pixels** (rather than asserting physical dryness independently).
2. **Pre-/Post-Refresh EO Tensor Identity Assertion & Vector SHA-256 Provenance (`extract_real_eo_validation_stacks.py`, Evaluation JSONs):**  
   `--refresh-ref-masks` now records source vector SHA-256 digests (`vector_file_sha256_by_activation`), computes `eo_tensor_sha256_before` and `eo_tensor_sha256_after`, asserts `eo_sha_before == eo_sha_after`, and logs separated commit IDs across Stages 1–4.
3. **Full *Pure and Applied Geophysics* Formatting Compliance:**  
   Shortened Abstract to 220–240 words and Keywords to 6; converted equations to native Word OMML (`m:oMath` / `m:oMathPara`) and removed all raw LaTeX/backticks; reordered backmatter (`References` alphabetical unnumbered APA 7 $\to$ `Statements and Declarations`, Acknowledgements on Title Page); split Supplementary Information into standalone `SUPPLEMENTARY_INFORMATION_PAGEOPH.docx`; removed embedded figure artwork titles, enlarged diagram/axis fonts, fixed Figure 2 label overlaps, and applied `Fig. N` no-period caption formatting.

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
- **LOCO Ablation (`Table 4C`, `48.69%` coverage):** O_full: 0.25929 (FP 618,138) | O_no_scale: 0.25954 (FP 623,497) | O_no_water: 0.26011 (FP 622,672) | O_no_geom: 0.25909 (FP 618,063) | O_no_slope: 0.25555 (FP 613,874) | O_no_validity: 0.25731 (FP 571,275) | O_exclusive: 0.25634 (FP 619,061) | O_random: 0.20766 (FP 493,884).
- **Dev Sweep (`Section 2.5`, $N=3$):** Frozen `(0.20, 0.50)` Macro $F_1 = 0.2722$, Pooled $F_1 = 0.7491$, FP `416,248` (`-4.28%` vs unconstrained), BSS `<0.50 = +0.1154` vs `>=0.50 = +0.4290`.
