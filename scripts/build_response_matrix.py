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
    tot_out = h["reference_invalid_excluded_pixels"]
    sens = h["temporal_matching_sensitivity"]
    p24 = sens["primary_24h"]
    p72 = sens["sensitivity_72h"]
    dev_f = dev["operating_knee_point"]
    bins = o["reliability_audit_table3"]["bins"]
    iso = o["isotonic_posterior_calibration"]["zero_shot_8event_pool"]
    wb = o["spatial_block_bootstrap"]
    bs = h["block_size_sensitivity"]
    obs_bs = wb["block_size_sensitivity"]

    prov_stages = ext.get("provenance_stages", {})
    st1 = prov_stages.get("1_sensor_stack_extraction", {})
    st2 = prov_stages.get("2_cems_source_vectors", {})
    st3 = prov_stages.get("3_reference_mask_refresh", {})
    eval_prov = h.get("provenance", {})

    pa_map = {m["name"]: m for m in h["table_4_panel_a_real_eo_baselines"]}
    pb_map = {m["name"]: m for m in h["table_4_panel_b_controls"]}

    t2a_lines = []
    for r in h["table_2a_events"]:
        t2a_lines.append(
            f"{r['act']} ($\\Delta t={r['delta_t_signed_hours']:+.2f}$ h, valid `{r['reference_valid_pixels']:,}`): AP ${r['pr_full']:.5f} \\to {r['pr_res']:.5f}$ ($\\Delta={r['delta_pr']:+.5f}$ [${r['ci_lo']:+.4f}, {r['ci_hi']:+.4f}$])"
        )

    matrix_content = f"""# Point-by-Point Response-to-Reviewers & Scientific Revision Matrix (Version 17)

**Journal:** *Pure and Applied Geophysics* (PAGEOPH), Springer Nature  
**Manuscript No.:** PAGEOPH-D-24-00842  
**Title:** *Observability-Aware Satellite Flood Inundation Mapping: Quantifying Multi-Modal Evidence Fusion, Physical Ambiguity, and Abstention Across Multi-Continent Regimes*  
**Author:** Shubham Sharma (Sole Author)  
**Corresponding Author:** Shubham Sharma (`ss677997@gmail.com`)  
**Software Release & Git Archive:** `v1.0.0-frozen-publication` (historical baseline metadata), `v2.3.1-publication` (authoritative real-EO benchmark release) | [https://github.com/shubham-exe-web/earth-one](https://github.com/shubham-exe-web/earth-one)  
**Four-Stage Provenance:** Stage 1 EO extraction `{st1.get('commit', 'ab9d2ed')[:8]}` (`eo_tensor_sha256` immutable) | Stage 2 source-vectors `{st2.get('commit', 'ed607cc')[:8]}` | Stage 3 `M_ref-valid` refresh `{st3.get('commit_at_refresh', 'pending')[:8]}` (`eo_tensors_verified_identical={st3.get('eo_tensors_verified_identical')}`) | Stage 4 evaluation `{eval_prov.get('evaluation_git_commit', 'pending')[:8]}` (`operative_config.json` `SHA-256: {ext['operative_config_sha256']}`)  
**Zenodo Open Reproducibility Package (Staged Drafts):** `10.5281/zenodo.22079754` (Software) & `10.5281/zenodo.22079753` (Data), Deposition `22065695` (reserved for post-acceptance publication; live code/data hosted at GitHub `v2.3.1-publication`)  

---

## Executive Summary of Version 18 Scientific, Provenance & PAGEOPH Journal Compliance Revisions

1. **Combined CEMS Reference Validity ($M_{{\\text{{ref-valid}}}} = M_{{\\text{{AOI}}}} \\cap M_{{\\text{{ImageFootprint}}}} \\cap \\neg M_{{\\text{{NotAnalysed}}}}$):**  
   Bundled all 11 `{{ACT}}_image_footprint_a.shp` (`sensor_metadata_a` in `EMSR286`) files into `data/cems_reference_vectors/` and updated `rasterize_cems_reference_masks()` to exclude internal `'Not Analysed'` sectors, evaluating strictly over **`{tot_aoi:,}` CEMS-assessed held-out pixels** (`{tot_out:,}` `reference_invalid_excluded_pixels`). Unmapped pixels inside this assessed domain are treated conservatively as **reference-background pixels** (rather than asserting physical dryness independently).
2. **Pre-/Post-Refresh EO Tensor Identity Assertion & Vector SHA-256 Provenance (`extract_real_eo_validation_stacks.py`, Evaluation JSONs):**  
   `--refresh-ref-masks` now records source vector SHA-256 digests (`vector_file_sha256_by_activation`), computes `eo_tensor_sha256_before` and `eo_tensor_sha256_after`, asserts `eo_sha_before == eo_sha_after`, and logs separated commit IDs across Stages 1–4.
3. **Full *Pure and Applied Geophysics* Formatting Compliance:**  
   Shortened Abstract to 220–240 words and Keywords to 6; converted equations to native Word OMML (`m:oMath` / `m:oMathPara`) and removed all raw LaTeX/backticks; reordered backmatter (`References` alphabetical unnumbered APA 7 $\\to$ `Statements and Declarations`, Acknowledgements on Title Page); split Supplementary Information into standalone `SUPPLEMENTARY_INFORMATION_PAGEOPH.docx`; removed embedded figure artwork titles, enlarged diagram/axis fonts, fixed Figure 2 label overlaps, and applied `Fig. N` no-period caption formatting.

---

## Reconciled Core Version 17 Results Mapping (`{tot_aoi:,}` Combined CEMS-Validated Pixels)

- **Table 2a (`{tot_aoi:,}` px, $N=8$):**  
  - Full Macro AP $= {mm['full_domain_macro_pr_auc']:.5f}$ ($\\overline{{SR}}_{{\\text{{event}}}} = {mm['full_domain_macro_skill_ratio']:.2f}\\times$), Pooled AP $= {mm['full_domain_pooled_pr_auc']:.5f}$ ($SR_{{\\text{{pool}}}} = {mm['full_domain_pooled_skill_ratio']:.2f}\\times$, $\\pi_{{\\text{{pool}}}} = {mm['full_domain_pooled_prev']*100:.2f}\\%$).  
  - Resolvable ($O \\ge 0.50$, `{res_cm['pixel_coverage_pct']:.2f}%`, `{res_px:,}` px): Macro AP $= {mm['resolvable_macro_pr_auc']:.5f}$ (`+{mm['relative_gain_percent']:.1f}%`, $\\overline{{SR}}_{{\\text{{event}}}} = {mm['resolvable_macro_skill_ratio']:.2f}\\times$, $8/8 >$ chance), Pooled AP $= {mm['resolvable_pooled_pr_auc']:.5f}$ (`+{mm['pooled_relative_gain_percent']:.1f}%`, $SR_{{\\text{{pool}}}} = {mm['resolvable_pooled_skill_ratio']:.2f}\\times$).  
  - Events: {" | ".join(t2a_lines)}.
- **Temporal Sensitivity (`Section 3.1b`):** `<=24h` ($N=4$): Macro `{p24['macro_ap_full']:.5f} -> {p24['macro_ap_res']:.5f}`, Pooled `{p24['pooled_ap_full']:.5f} -> {p24['pooled_ap_res']:.5f}`; `<=72h` ($N=7$): Macro `{p72['macro_ap_full']:.5f} -> {p72['macro_ap_res']:.5f}`, Pooled `{p72['pooled_ap_full']:.5f} -> {p72['pooled_ap_res']:.5f}`.
- **Unresolved Abstention (`Table 2b Panel C`):** $FN_{{\\text{{unres}}}} = {unres_cm['fn_unres']:,}$ (`{unres_cm['withheld_reference_flood_fraction']*100:.2f}%` of `{tot_ref:,}` ref px), $TN_{{\\text{{unres}}}} = {unres_cm['tn_unres']:,}$.
- **Table 3 Reliability Audit (`{tot_aoi:,}` px, $B=2,000$):**  
  - Bin 1: Prec `{bins[0]['empirical_precision']*100:.2f}%`, AP `{bins[0]['empirical_pr_auc']:.4f}`, NSR `{bins[0]['normalized_skill_ratio']:.2f}x`; Bin 5: Prec `{bins[4]['empirical_precision']*100:.2f}%`, AP `{bins[4]['empirical_pr_auc']:.4f}`, NSR `{bins[4]['normalized_skill_ratio']:.2f}x`.  
  - Isotonic BSS: `BS_raw = {iso['raw_brier_score']:.4f}`, `BSS_cal = {iso['calibrated_brier_skill_score']:.4f}`. Within-event block correlation median $r = {wb['within_event_median_correlation']:+.3f}$ ($95\\%$ CI `[{wb['within_event_correlation_ci_95'][0]:+.3f}, {wb['within_event_correlation_ci_95'][1]:+.3f}]`, `{wb['valid_iterations']}/{wb['iterations_B']}` valid).
- **LOCO Ablation (`Table 4C`, `{res_cm['pixel_coverage_pct']:.2f}%` coverage):** {" | ".join(f"{k}: {v['macro_pr_auc']:.5f} (FP {v['false_positive_pixels']:,})" for k, v in ab['configurations'].items())}.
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
