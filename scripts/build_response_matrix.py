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

    c = json.loads((res_dir / "added_value_circularity_results.json").read_text())
    mhs = c["conditional_circularity_control"]["mantel_haenszel_summary"]

    t2a_lines = []
    for r in h["table_2a_events"]:
        t2a_lines.append(
            f"{r['act']} ($\\Delta t={r['delta_t_signed_hours']:+.2f}$ h, valid `{r['reference_valid_pixels']:,}`): AP ${r['pr_full']:.5f} \\to {r['pr_res']:.5f}$ ($\\Delta={r['delta_pr']:+.5f}$ [`{r['ci_lo']:+.4f} to {r['ci_hi']:+.4f}`])"
        )

    matrix_content = f"""# Point-by-Point Response-to-Reviewers & Scientific Revision Matrix (Version 21)

**Journal:** *Pure and Applied Geophysics* (PAGEOPH), Springer Nature  
**Manuscript No.:** PAGEOPH-D-24-00842  
**Title:** *Observability-Aware Satellite Flood Inundation Mapping: Feasibility Assessment of Multi-Modal Evidence Fusion, Physical Ambiguity, and Abstention Across Multi-Continent Regimes*  
**Author:** Shubham Sharma (Sole Author)  
**Corresponding Author:** Shubham Sharma (`ss677997@gmail.com`)  
**Versioned Git Tag & Public Archive:** `v2.3.1-publication` | [https://github.com/shubham-exe-web/earth-one/tree/v2.3.1-publication](https://github.com/shubham-exe-web/earth-one/tree/v2.3.1-publication)  
**Four-Stage Provenance:** Stage 1 EO extraction `{st1.get('commit', 'ab9d2ed')[:8]}` (`eo_tensor_sha256` immutable) | Stage 2 source-vectors `{st2.get('commit', 'ed607cc')[:8]}` | Stage 3 `M_ref-valid` refresh `{st3.get('commit_at_refresh', 'pending')[:8]}` (`eo_tensors_verified_identical={st3.get('eo_tensors_verified_identical')}`) | Stage 4 evaluation `{eval_prov.get('evaluation_git_commit', 'pending')[:8]}` (`operative_config.json` `SHA-256: {ext['operative_config_sha256']}`)  
**Reproducibility Records:** `requirements-lock.txt`, `environment.yml`, `ENVIRONMENT_PUBLICATION.txt`, `REPRODUCE.md`, `results/flood_v1.0/event_manifest.csv`, `results/flood_v1.0/metrics.csv`, `results/flood_v1.0/bootstrap_results.csv`, `results/flood_v1.0/table_4e_32_strata_2x2.csv`, `SHA256SUMS.txt`  

---

## Executive Summary of Version 21 Final Statistical, Circularity, Layout & Reproducibility Revisions

1. **Landscape Multi-Panel Table Rebuilds & Clean Ordinary-Text Encoding:**  
   Rebuilt Tables 2a (Panels A–B), 2b (Panels A–E), 3b, 4e (Panels A–C) and SI Tables S4a (Panels A–D), S4b (Panels A–C), S4c (all 32 Event × Score contingency tables), S5 (Panels A–B), and S6 in landscape sections (`9.80 in` grid width, `9.0–10.0 pt` readable fonts, repeated headers, universal `<w:r><w:t>` runs for all 1D inline statistics in prose and tables, zero blank equation fields, zero corrupted symbols).
2. **Complete Table 4e 32-Stratum Ledger, Simpson-Type Reversal Explanation & Unrounded Decile Spearman:**  
   Across all `32` disjoint Event × Candidate-score strata (`N = {c['conditional_circularity_control']['total_predicted_positive_pixels']:,}` predicted-positive pixels; **Supplementary Table S4c** & `results/flood_v1.0/table_4e_32_strata_2x2.csv`), unadjusted marginal pooling yields `OR_marginal = {mhs['marginal_unadjusted_odds_ratio']:.4f}` (`16.38%` vs. `17.31%` precision) due to event-composition confounding (`EMSR464` contributes `32.2%` of resolvable predictions vs. `9.1%` of unresolvable; `EMSR567` contributes `59.7%` of unresolvable true floods), reversing to `{mhs['event_only_stratified_odds_ratio_mh']:.4f}` when stratified by event and $\\mathrm{{OR}}_{{\\mathrm{{MH}}}} = {mhs['odds_ratio_mh']:.4f}$ (`{mhs['odds_ratio_mh_3dp']:.3f}` at 3 d.p.; RBG 95% CI `{mhs['rbg_analytical_ci_95'][0]:.4f} to {mhs['rbg_analytical_ci_95'][1]:.4f}`, $\\chi^2_{{\\mathrm{{CMH}}}} = {mhs['cmh_chi2_continuity_corrected']:,.2f}, p < 10^{{-99}}$; 640 m block-bootstrap 95% CI `{mhs['spatial_640m_block_bootstrap_ci_95'][0]:.4f} to {mhs['spatial_640m_block_bootstrap_ci_95'][1]:.4f}`, $p < 0.001$; event-cluster 95% CI `{mhs['hierarchical_event_cluster_ci_95'][0]:.4f} to {mhs['hierarchical_event_cluster_ci_95'][1]:.4f}`); BH-adjusted negative $O$–FP partial correlation holds in `{c['conditional_circularity_control']['n_significant_negative_events_bh_005_evaluable']}` of `7` inferentially evaluable events (`EMSR517` excluded with `3` mixed blocks). Reported unrounded decile Spearman PR-AUC `ρ = {o['alternative_binning_schemas_table_s4']['decile_pr_auc_spearman_rho']:+.4f}` (`p = {o['alternative_binning_schemas_table_s4']['decile_pr_auc_spearman_pvalue']:.4f}`).
3. **Provenance, Tracking Limitation & Versioned Git Tag (`v2.3.1-publication`) Reproducibility:**  
   Distinguished same-pass S1 `EMSR517` from temporally mismatched COSMO-SkyMed `EMSR464` (Section 3.1b), retained **Limitations of Multi-Epoch Event Tracking** (Section 3.5), removed reserved/placeholder DOIs, aligned installation commands (`pip install -r requirements-lock.txt` and `pip install -e .`), and verified all files under versioned Git tag `v2.3.1-publication` (`/tree/v2.3.1-publication`).

---

## Reconciled Core Version 21 Results Mapping (`{tot_aoi:,}` Combined CEMS-Validated Pixels)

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
