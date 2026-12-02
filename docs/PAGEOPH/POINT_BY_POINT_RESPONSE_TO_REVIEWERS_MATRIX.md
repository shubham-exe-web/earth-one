# Point-by-Point Response-to-Reviewers & Scientific Revision Matrix (Version 21)

**Journal:** *Pure and Applied Geophysics* (PAGEOPH), Springer Nature  
**Manuscript No.:** PAGEOPH-D-24-00842  
**Title:** *Observability-Aware Satellite Flood Inundation Mapping: Feasibility Assessment of Multi-Modal Evidence Fusion, Physical Ambiguity, and Abstention Across Multi-Continent Regimes*  
**Author:** Shubham Sharma (Sole Author)  
**Corresponding Author:** Shubham Sharma (`ss677997@gmail.com`)  
**Versioned Git Tag & Public Archive:** `v2.3.1-publication` | [https://github.com/shubham-exe-web/earth-one/tree/v2.3.1-publication](https://github.com/shubham-exe-web/earth-one/tree/v2.3.1-publication)  
**Four-Stage Provenance:** Stage 1 EO extraction `ab9d2ed5` (`eo_tensor_sha256` immutable) | Stage 2 source-vectors `ed607cc7` | Stage 3 `M_ref-valid` refresh `ed607cc7` (`eo_tensors_verified_identical=True`) | Stage 4 evaluation `d54585cb` (`operative_config.json` `SHA-256: 6e374d9e76d10d1d2b9f396f7eb907279f0bb7935c7ab746db15c3ff331d53d8`)  
**Reproducibility Records:** `requirements-lock.txt`, `environment.yml`, `ENVIRONMENT_PUBLICATION.txt`, `REPRODUCE.md`, `results/flood_v1.0/event_manifest.csv`, `results/flood_v1.0/metrics.csv`, `results/flood_v1.0/bootstrap_results.csv`, `results/flood_v1.0/table_4e_32_strata_2x2.csv`, `SHA256SUMS.txt`  

---

## Executive Summary of Version 21 Final Statistical, Circularity, Layout & Reproducibility Revisions

1. **Landscape Multi-Panel Table Rebuilds & Clean Ordinary-Text Encoding:**  
   Rebuilt Tables 2a (Panels A–B), 2b (Panels A–E), 3b, 4e (Panels A–C) and SI Tables S4a (Panels A–D), S4b (Panels A–C), S4c (all 32 Event × Score contingency tables), S5 (Panels A–B), and S6 in landscape sections (`9.80 in` grid width, `9.0–10.0 pt` readable fonts, repeated headers, universal `<w:r><w:t>` runs for all 1D inline statistics in prose and tables, zero blank equation fields, zero corrupted symbols).
2. **Complete Table 4e 32-Stratum Ledger, Simpson-Type Reversal Explanation & Unrounded Decile Spearman:**  
   Across all `32` disjoint Event × Candidate-score strata (`N = 792,620` predicted-positive pixels; **Supplementary Table S4c** & `results/flood_v1.0/table_4e_32_strata_2x2.csv`), unadjusted marginal pooling yields `OR_marginal = 0.9358` (`16.38%` vs. `17.31%` precision) due to event-composition confounding (`EMSR464` contributes `32.2%` of resolvable predictions vs. `9.1%` of unresolvable; `EMSR567` contributes `59.7%` of unresolvable true floods), reversing to `2.2971` when stratified by event and $\mathrm{OR}_{\mathrm{MH}} = 1.9693$ (`1.969` at 3 d.p.; RBG 95% CI `1.9093 to 2.0311`, $\chi^2_{\mathrm{CMH}} = 1,879.42, p < 10^{-99}$; 640 m block-bootstrap 95% CI `1.4890 to 2.5449`, $p < 0.001$; event-cluster 95% CI `1.0815 to 3.6455`); BH-adjusted negative $O$–FP partial correlation holds in `4` of `7` inferentially evaluable events (`EMSR517` excluded with `3` mixed blocks). Reported unrounded decile Spearman PR-AUC `ρ = +0.5030` (`p = 0.1383`).
3. **Provenance, Tracking Limitation & Versioned Git Tag (`v2.3.1-publication`) Reproducibility:**  
   Distinguished same-pass S1 `EMSR517` from temporally mismatched COSMO-SkyMed `EMSR464` (Section 3.1b), retained **Limitations of Multi-Epoch Event Tracking** (Section 3.5), removed reserved/placeholder DOIs, aligned installation commands (`pip install -r requirements-lock.txt` and `pip install -e .`), and verified all files under versioned Git tag `v2.3.1-publication` (`/tree/v2.3.1-publication`).

---

## Reconciled Core Version 21 Results Mapping (`9,727,871` Combined CEMS-Validated Pixels)

- **Table 2a (`9,727,871` px, $N=8$):**  
  - Full Macro AP $= 0.20298$ ($\overline{SR}_{\text{event}} = 27.04\times$), Pooled AP $= 0.10999$ ($SR_{\text{pool}} = 2.83\times$, $\pi_{\text{pool}} = 3.89\%$).  
  - Resolvable ($O \ge 0.50$, `48.69%`, `4,736,281` px): Macro AP $= 0.25929$ (`+27.7%`, $\overline{SR}_{\text{event}} = 13.07\times$, $8/8 >$ chance), Pooled AP $= 0.12326$ (`+12.1%`, $SR_{\text{pool}} = 2.17\times$).  
  - Events: EMSR348 ($\Delta t=-5.62$ h, valid `2,342,979`): AP $0.15990 \to 0.16086$ ($\Delta=+0.00097$ [`-0.0056 to +0.0058`]) | EMSR468 ($\Delta t=-17.11$ h, valid `1,839,857`): AP $0.15435 \to 0.20273$ ($\Delta=+0.04838$ [`+0.0244 to +0.0797`]) | EMSR517 ($\Delta t=-5.40$ h, valid `837,973`): AP $0.11169 \to 0.14028$ ($\Delta=+0.02860$ [`+0.0000 to +0.0519`]) | EMSR464 ($\Delta t=-40.24$ h, valid `595,702`): AP $0.03256 \to 0.03287$ ($\Delta=+0.00030$ [`-0.0002 to +0.0010`]) | EMSR357 ($\Delta t=+54.34$ h, valid `2,359,296`): AP $0.12134 \to 0.18508$ ($\Delta=+0.06374$ [`+0.0506 to +0.0791`]) | EMSR445 ($\Delta t=-4.16$ h, valid `858,795`): AP $0.54279 \to 0.56233$ ($\Delta=+0.01954$ [`+0.0121 to +0.0296`]) | EMSR567 ($\Delta t=-109.96$ h, valid `796,419`): AP $0.34912 \to 0.38316$ ($\Delta=+0.03404$ [`+0.0210 to +0.0459`]) | EMSR286 ($\Delta t=+67.33$ h, valid `96,850`): AP $0.15208 \to 0.40700$ ($\Delta=+0.25492$ [`+0.0971 to +0.4655`]).
- **Temporal Sensitivity (`Section 3.1b`):** `<=24h` ($N=4$): Macro `0.24218 -> 0.26655`, Pooled `0.18963 -> 0.20474`; `<=72h` ($N=7$): Macro `0.18210 -> 0.24159`, Pooled `0.10024 -> 0.11839`.
- **Unresolved Abstention (`Table 2b Panel C`):** $FN_{\text{unres}} = 109,744$ (`29.01%` of `378,295` ref px), $TN_{\text{unres}} = 4,881,846$.
- **Table 3 Reliability Audit (`9,727,871` px, $B=2,000$):**  
  - Bin 1: Prec `3.90%`, AP `0.0171`, NSR `1.16x`; Bin 5: Prec `16.64%`, AP `0.1304`, NSR `1.96x`.  
  - Isotonic BSS: `BS_raw = 0.0462`, `BSS_cal = -0.5724`. Within-event block correlation median $r = +0.189$ ($95\%$ CI `[-0.331, +0.713]`, `1779/2000` valid).
- **LOCO Ablation (`Table 4C`, `48.69%` coverage):** O_full: 0.25929 (FP 618,138) | O_no_scale: 0.25954 (FP 623,497) | O_no_water: 0.26011 (FP 622,672) | O_no_geom: 0.25909 (FP 618,063) | O_no_slope: 0.25555 (FP 613,874) | O_no_validity: 0.25731 (FP 571,275) | O_exclusive: 0.25634 (FP 619,061) | O_random: 0.20766 (FP 493,884).
- **Dev Sweep (`Section 2.5`, $N=3$):** Frozen `(0.20, 0.50)` Macro $F_1 = 0.2722$, Pooled $F_1 = 0.7491$, FP `416,248` (`-4.28%` vs unconstrained), BSS `<0.50 = +0.1154` vs `>=0.50 = +0.4290`.
