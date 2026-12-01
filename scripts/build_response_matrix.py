import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    parser = argparse.ArgumentParser(description="Build PAGEOPH Point-by-Point Response-to-Reviewers Matrix.")
    parser.add_argument("--extra-dir", type=Path, default=None, help="Optional extra output directory.")
    args, _ = parser.parse_known_args()

    res_dir = ROOT / "results" / "flood_v1.0"
    ext = json.loads((res_dir / "real_eo_extraction_manifest.json").read_text())
    h = json.loads((res_dir / "held_out_evaluation_summary.json").read_text())
    o = json.loads((res_dir / "observability_calibration.json").read_text())
    ab = json.loads((res_dir / "ablation_results.json").read_text())
    dev = json.loads((res_dir / "development_calibration_sweep.json").read_text())

    mm = h["macro_metrics"]
    res_cm = h["reconciled_confusion_matrix"]["resolvable"]
    post_cm = res_cm["post_morphology_tri_state"]
    unres_cm = h["reconciled_confusion_matrix"]["unresolved"]
    res_px = res_cm["tp"] + res_cm["fp"] + res_cm["fn_res"] + res_cm["tn_res"]
    tot_ref = res_cm["tp"] + res_cm["fn_res"] + unres_cm["fn_unres"]
    tot_aoi = h["total_held_out_pixels"]
    tot_out = h["total_outside_cems_aoi_pixels"]
    sens = h["temporal_matching_sensitivity"]
    p24 = sens["primary_24h"]
    p72 = sens["sensitivity_72h"]
    dev_f = dev["operating_knee_point"]
    bins = o["reliability_audit_table3"]["bins"]
    iso = o["isotonic_posterior_calibration"]["zero_shot_8event_pool"]
    wb = o["spatial_block_bootstrap"]
    bs = h["block_size_sensitivity"]
    obs_bs = wb["block_size_sensitivity"]

    pa_map = {m["name"]: m for m in h["table_4_panel_a_real_eo_baselines"]}
    pb_map = {m["name"]: m for m in h["table_4_panel_b_controls"]}

    t2a_lines = []
    for r in h["table_2a_events"]:
        t2a_lines.append(
            f"{r['act']} ($\\Delta t={r['delta_t_signed_hours']:+.2f}$ h, AOI `{r['aoi_valid_pixels']:,}`): AP ${r['pr_full']:.5f} \\to {r['pr_res']:.5f}$ ($\\Delta={r['delta_pr']:+.5f}$ [${r['ci_lo']:+.4f}, {r['ci_hi']:+.4f}$])"
        )

    matrix_content = f"""# Point-by-Point Response-to-Reviewers & Scientific Revision Matrix (Version 16)

**Journal:** *Pure and Applied Geophysics* (PAGEOPH), Springer Nature  
**Manuscript No.:** PAGEOPH-D-24-00842  
**Title:** *Observability-Aware Satellite Flood Inundation Mapping: Quantifying Multi-Modal Evidence Fusion, Physical Ambiguity, and Abstention Across Multi-Continent Regimes*  
**Author:** Shubham Sharma (Sole Author)  
**Corresponding Author:** Shubham Sharma (`ss677997@gmail.com`)  
**Software Release & Git Archive:** `v1.0.0-frozen-publication` (historical baseline metadata), `v2.3.1-publication` (authoritative real-EO benchmark release) | [https://github.com/shubham-exe-web/earth-one](https://github.com/shubham-exe-web/earth-one)  
**Operative 10 m Configuration:** `configs/flood/v2.3_operative_utm10m/operative_config.json` (`SHA-256: {ext['operative_config_sha256']}`)  
**Zenodo Open Reproducibility Package:** `10.5281/zenodo.22079754` (Software) & `10.5281/zenodo.22079753` (Data), Deposition `22065695` (reserved for post-acceptance publication)  

---

## Executive Summary of Version 16 Scientific Revisions (Reconciled Dynamic Outputs)

1. **Issue A — CEMS Reference-Validity Mask (`areaOfInterestA`) & Flood-Only Polygons (`extract_real_eo_validation_stacks.py`, All Evaluators):**  
   Rasterized `{{ACT}}_area_of_interest_a.shp` into `ref_valid_mask` (`1` inside CEMS AOI, `0` outside as `NoData`) and excluded non-flood `'6-Mass Movement'` polygons in `EMSR286` (`6` records; `14,239 -> 13,447` px), evaluating strictly over **`{tot_aoi:,}` CEMS-AOI-validated held-out pixels** (`{tot_out:,}` unanalyzed outside-AOI pixels excluded).
2. **Issue B — Pre- vs. Post-Morphology Table 2b Reconciliation (`evaluate_held_out_validation.py`, `evaluate_raster_masks.py`):**  
   Pre-morphology ($S \\ge 0.20$): `TP={res_cm['tp']:,}`, `FP={res_cm['fp']:,}`, Prec `{res_cm['precision']*100:.2f}%`, Rec `{res_cm['recall']*100:.2f}%`, $F_1={res_cm['f1']:.4f}$, Bias `{res_cm['area_bias']:.2f}x`; Post-morphology ($2 \\times 2$ opening `tri_state == 1`): `TP={post_cm['tp']:,}`, `FP={post_cm['fp']:,}`, Prec `{post_cm['precision']*100:.2f}%`, Rec `{post_cm['recall']*100:.2f}%`, $F_1={post_cm['f1']:.4f}$, Bias `{post_cm['area_bias']:.2f}x`.
3. **Issue C — `S_scale` Corridor-Inradius Framing (Sections 1, 2.5, Table S1, Discussion, Conclusions):**  
   Reframed $S_{{\\text{{scale}}}}$ accurately as a potential-valley corridor inradius proxy (`d_valley` inside $V = (\\theta \\le 5^\\circ) \\lor (f_{{\\text{{perm}}}} > 0)$ relative to $20\\text{{ m}}$) rather than hydraulic channel width.
4. **Issue D — Multi-Scale Spatial Block Sensitivity (`640 / 1,280 / 2,560 m`) & Spatial vs. Cross-Event Uncertainty:**  
   Pooled $\\Delta\\text{{AP}}_{{\\text{{pool}}}}$ 95% CIs remain strictly positive at **`640 m`**: `[{bs['640m']['pooled_delta_ap_ci_95'][0]:+.5f}, {bs['640m']['pooled_delta_ap_ci_95'][1]:+.5f}]`, **`1,280 m`**: `[{bs['1280m']['pooled_delta_ap_ci_95'][0]:+.5f}, {bs['1280m']['pooled_delta_ap_ci_95'][1]:+.5f}]`, and **`2,560 m`**: `[{bs['2560m']['pooled_delta_ap_ci_95'][0]:+.5f}, {bs['2560m']['pooled_delta_ap_ci_95'][1]:+.5f}]`; Bin 5 PR-AUC CI widens from `{obs_bs['640m']['table3_bin_cis'][-1]['pr_auc_ci_95']}` (`640 m`) to `{obs_bs['2560m']['table3_bin_cis'][-1]['pr_auc_ci_95']}` (`2,560 m`).
5. **Issue E & Minor Corrections:** Disclosed tile-centroid scalar ERA5 prior (`Section 2.2`), corrected S1–S2 lag text (`31.08–187.63 h`), clarified config presets vs. hardcoded `regime_router.py` branch rules, and fixed Page 6/Table 1 raw pipe rendering (`\\lvert \\Delta t \\rvert`).

---

## Reconciled Core Version 16 Results Mapping (`{tot_aoi:,}` AOI Pixels)

- **Table 2a (`{tot_aoi:,}` px, $N=8$):**  
  - Full Macro AP $= {mm['full_domain_macro_pr_auc']:.5f}$ ($\\overline{{SR}}_{{\\text{{event}}}} = {mm['full_domain_macro_skill_ratio']:.2f}\\times$), Pooled AP $= {mm['full_domain_pooled_pr_auc']:.5f}$ ($SR_{{\\text{{pool}}}} = {mm['full_domain_pooled_skill_ratio']:.2f}\\times$, $\\pi_{{\\text{{pool}}}} = {mm['full_domain_pooled_prev']*100:.2f}\\%$).  
  - Resolvable ($O \\ge 0.50$, `{res_cm['pixel_coverage_pct']:.2f}%`, `{res_px:,}` px): Macro AP $= {mm['resolvable_macro_pr_auc']:.5f}$ (`+{mm['relative_gain_percent']:.1f}%`, $\\overline{{SR}}_{{\\text{{event}}}} = {mm['resolvable_macro_skill_ratio']:.2f}\\times$, $8/8 >$ chance), Pooled AP $= {mm['resolvable_pooled_pr_auc']:.5f}$ (`+{mm['pooled_relative_gain_percent']:.1f}%`, $SR_{{\\text{{pool}}}} = {mm['resolvable_pooled_skill_ratio']:.2f}\\times$).  
  - Events: {" | ".join(t2a_lines)}.
- **Temporal Sensitivity (`Section 3.1b`):** `<=24h` ($N=4$): Macro `{p24['macro_ap_full']:.5f} -> {p24['macro_ap_res']:.5f}`, Pooled `{p24['pooled_ap_full']:.5f} -> {p24['pooled_ap_res']:.5f}`; `<=72h` ($N=7$): Macro `{p72['macro_ap_full']:.5f} -> {p72['macro_ap_res']:.5f}`, Pooled `{p72['pooled_ap_full']:.5f} -> {p72['pooled_ap_res']:.5f}`.
- **Unresolved Abstention (`Table 2b Panel C`):** $FN_{{\\text{{unres}}}} = {unres_cm['fn_unres']:,}$ (`{unres_cm['withheld_reference_flood_fraction']*100:.2f}%` of `{tot_ref:,}` ref px), $TN_{{\\text{{unres}}}} = {unres_cm['tn_unres']:,}$.
- **Table 3 Reliability Audit (`{tot_aoi:,}` px, $B=2,000$):**  
  - Bin 1: Prec `{bins[0]['empirical_precision']*100:.2f}%`, AP `{bins[0]['empirical_pr_auc']:.4f}`, NSR `{bins[0]['normalized_skill_ratio']:.2f}x`; Bin 5: Prec `{bins[4]['empirical_precision']*100:.2f}%`, AP `{bins[4]['empirical_pr_auc']:.4f}`, NSR `{bins[4]['normalized_skill_ratio']:.2f}x`.  
  - Isotonic BSS: `BS_raw = {iso['raw_brier_score']:.4f}`, `BSS_cal = {iso['calibrated_brier_skill_score']:.4f}`. Within-event block correlation median $r = {wb['within_event_median_correlation']:+.3f}$ ($95\\%$ CI `[{wb['within_event_correlation_ci_95'][0]:+.3f}, {wb['within_event_correlation_ci_95'][1]:+.3f}]`, `{wb['valid_iterations']}/{wb['iterations_B']}` valid).
- **LOCO Ablation (`Table 4C`, `48.65%` coverage):** {" | ".join(f"{k}: {v['macro_pr_auc']:.5f} (FP {v['false_positive_pixels']:,})" for k, v in ab['configurations'].items())}.
- **Dev Sweep (`Section 2.5`, $N=3$):** Frozen `(0.20, 0.50)` Macro $F_1 = {dev_f['macro_f1']:.4f}$, Pooled $F_1 = {dev_f['pooled_f1']:.4f}$, FP `{dev_f['total_false_positive_pixels']:,}` (`-{dev_f['fp_reduction_vs_raw_percent']:.2f}%` vs unconstrained), BSS `<0.50 = {dev_f['bss_below_threshold']:+.4f}` vs `>=0.50 = {dev_f['bss_above_threshold']:+.4f}`.
"""

    out_repo = ROOT / "docs" / "PAGEOPH" / "POINT_BY_POINT_RESPONSE_TO_REVIEWERS_MATRIX.md"
    out_repo.write_text(matrix_content, encoding="utf-8")
    print(f"Generated {out_repo} ({len(matrix_content)} chars)")
    if args.extra_dir is not None:
        args.extra_dir.mkdir(parents=True, exist_ok=True)
        out_extra = args.extra_dir / "POINT_BY_POINT_RESPONSE_TO_REVIEWERS_MATRIX.md"
        out_extra.write_text(matrix_content, encoding="utf-8")
        print(f"Generated {out_extra} ({len(matrix_content)} chars)")


if __name__ == "__main__":
    main()
