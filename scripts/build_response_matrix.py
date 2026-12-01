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
    unres_cm = h["reconciled_confusion_matrix"]["unresolved"]
    res_px = res_cm["tp"] + res_cm["fp"] + res_cm["fn_res"] + res_cm["tn_res"]
    tot_ref = res_cm["tp"] + res_cm["fn_res"] + unres_cm["fn_unres"]
    sens = h["temporal_matching_sensitivity"]
    p24 = sens["primary_24h"]
    p72 = sens["sensitivity_72h"]
    dev_f = dev["operating_knee_point"]
    bins = o["reliability_audit_table3"]["bins"]
    iso = o["isotonic_posterior_calibration"]["zero_shot_8event_pool"]
    wb = o["spatial_block_bootstrap"]
    semi = o["empirical_semivariogram_justification"]

    pa_map = {m["name"]: m for m in h["table_4_panel_a_real_eo_baselines"]}
    pb_map = {m["name"]: m for m in h["table_4_panel_b_controls"]}

    t2a_lines = []
    for r in h["table_2a_events"]:
        t2a_lines.append(
            f"{r['act']} ($\\Delta t={r['delta_t_signed_hours']:+.2f}$ h): AP ${r['pr_full']:.5f} \\to {r['pr_res']:.5f}$ ($\\Delta={r['delta_pr']:+.5f}$ [${r['ci_lo']:+.4f}, {r['ci_hi']:+.4f}$])"
        )

    matrix_content = f"""# Point-by-Point Response-to-Reviewers & Scientific Revision Matrix (Version 15)

**Journal:** *Pure and Applied Geophysics* (PAGEOPH), Springer Nature  
**Manuscript No.:** PAGEOPH-D-24-00842  
**Title:** *Observability-Aware Satellite Flood Inundation Mapping: Quantifying Multi-Modal Evidence Fusion, Physical Ambiguity, and Abstention Across Multi-Continent Regimes*  
**Author:** Shubham Sharma (Sole Author)  
**Corresponding Author:** Shubham Sharma (`ss677997@gmail.com`)  
**Software Release & Git Archive:** `v1.0.0-frozen-publication` (historical baseline metadata), `v2.3.1-publication` (authoritative real-EO benchmark release) | [https://github.com/shubham-exe-web/earth-one](https://github.com/shubham-exe-web/earth-one)  
**Operative 10 m Configuration:** `configs/flood/v2.3_operative_utm10m/operative_config.json` (`SHA-256: {ext['operative_config_sha256']}`)  
**Zenodo Open Reproducibility Package:** `10.5281/zenodo.22079754` (Software) & `10.5281/zenodo.22079753` (Data), Deposition `22065695` (reserved for post-acceptance publication)  

---

## Executive Summary of Version 15 & Earlier Scientific Corrections (Reconciled Dynamic Outputs)

1. **Regime-Specific Parameters Centralized & Documented (`operative_config.json`, `regime_router.py`, Table S6):**  
   Moved all five `regime_router` v0.2 presets (`INLAND_RIVERINE_PLUVIAL`, `COASTAL_ESTUARINE_TIDAL`, `INLAND_RIVERINE_MEGA`, `WETLAND_SEASONAL`, `MIXED_UNCERTAIN`) from hardcoded branches in `src/earth_one/regime_router.py` into `configs/flood/v2.3_operative_utm10m/operative_config.json`, documented `gated_physics` vs. `linear_blend` weight semantics in Section 2.3/2.4, and added **Supplementary Table S6**.
2. **Piecewise Rainfall Equation & Daily-Aligned Climatology Clarification (Section 2.2/2.3, Tables S1/S2/S5):**  
   Specified piecewise $S_{{\\text{{rain}}}} = 0.05$ for $P_{{72\\text{{h}}}} < 15\\text{{ mm}}$ and $M_{{\\text{{rain}}}} = 0.70 + 0.30 S_{{\\text{{rain}}}}$, and clarified that event $P_{{72\\text{{h}}}}$ uses strictly antecedent hourly ERA5 sums while the `1991–2020` climatology uses rolling 3-day sums of daily `precipitation_sum`.
3. **Exact Transformed UTM Tile Polygon Intersection (`extract_real_eo_validation_stacks.py`, Section 2.1):**  
   Updated `select_best_rtc_pair()` and `select_best_s2_group()` to intersect the exact metric UTM square transformed to WGS 84 (`transform_geom`), re-running all 11 stacks and evaluations (`EMSR357` orb=85 `+54.34 h` ascending at `48.23%` valid SAR coverage).
4. **Reference-Sensor Count & Temporal-Window Text (Section 4.3) + Figure 4 Caption & Release Tag (`v2.3.1-publication`):**  
   Corrected reference count (`6` held-out + `3` dev high-res optical/aerial, `2` mixed `EMSR464`/`EMSR567`), clarified `7/11` overall vs. `4/8` held-out $\\le 24\\text{{ h}}$ events, documented non-monotonic Bins 2–5 (`0.0331–0.0703`) in Figure 4, unified version identity on `v2.3.1-publication`, explicitly separated `576`-block per-event vs. `4,608`-block pooled bootstrap targets, and streamlined Table 1.
5. **Sentinel-1 Timing Anchoring, Sensitivity Windows & Fair Otsu Controls:**  
   `<=24h` ($N=4$): Macro AP ${p24['macro_ap_full']:.5f} \\to {p24['macro_ap_res']:.5f}$, Pooled AP ${p24['pooled_ap_full']:.5f} \\to {p24['pooled_ap_res']:.5f}$; `<=72h` ($N=7$ excl. `EMSR567`): Macro AP ${p72['macro_ap_full']:.5f} \\to {p72['macro_ap_res']:.5f}$, Pooled AP ${p72['pooled_ap_full']:.5f} \\to {p72['pooled_ap_res']:.5f}$. Table 4B `Otsu Score Top-k Retention` (Macro `{pb_map['Otsu Score Top-k Retention']['macro_pr_auc']:.5f}`, Pooled `{pb_map['Otsu Score Top-k Retention']['pooled_pr_auc']:.5f}`, FP `{pb_map['Otsu Score Top-k Retention']['fp_pixels']:,}`) and `Otsu + Observability Mask (O>=0.50)` (Macro `{pb_map['Otsu + Observability Mask (O>=0.50)']['macro_pr_auc']:.5f}`, Pooled `{pb_map['Otsu + Observability Mask (O>=0.50)']['pooled_pr_auc']:.5f}`, FP `{pb_map['Otsu + Observability Mask (O>=0.50)']['fp_pixels']:,}`).

---

## Reconciled Core Results Mapping Across Sections A–G

- **Table 2a (`18,874,368` px, $N=8$):**  
  - Full Macro AP $= {mm['full_domain_macro_pr_auc']:.5f}$ ($\\overline{{SR}}_{{\\text{{event}}}} = {mm['full_domain_macro_skill_ratio']:.2f}\\times$), Pooled AP $= {mm['full_domain_pooled_pr_auc']:.5f}$ ($SR_{{\\text{{pool}}}} = {mm['full_domain_pooled_skill_ratio']:.2f}\\times$, $\\pi_{{\\text{{pool}}}} = 2.01\\%$).  
  - Resolvable ($O \\ge 0.50$, `{res_cm['pixel_coverage_pct']:.2f}%`, `{res_px:,}` px): Macro AP $= {mm['resolvable_macro_pr_auc']:.5f}$ (`+24.7%`, $\\overline{{SR}}_{{\\text{{event}}}} = {mm['resolvable_macro_skill_ratio']:.2f}\\times$, $8/8 >$ chance), Pooled AP $= {mm['resolvable_pooled_pr_auc']:.5f}$ (`+10.6%`, $SR_{{\\text{{pool}}}} = {mm['resolvable_pooled_skill_ratio']:.2f}\\times$).  
  - Events: {" | ".join(t2a_lines)}.
- **Table 2b Tri-State Totals:** $TP = {res_cm['tp']:,}$, $FP = {res_cm['fp']:,}$, $FN_{{\\text{{res}}}} = {res_cm['fn_res']:,}$, $TN_{{\\text{{res}}}} = {res_cm['tn_res']:,}$ (`Prec = {res_cm['precision']*100:.2f}%`, `Rec = {res_cm['recall']*100:.2f}%`, `F1 = {res_cm['f1']:.4f}`, `IoU = {res_cm['iou']:.4f}`); $FN_{{\\text{{unres}}}} = {unres_cm['fn_unres']:,}$ (`{unres_cm['withheld_reference_flood_fraction']*100:.2f}%` of `{tot_ref:,}` ref px), $TN_{{\\text{{unres}}}} = {unres_cm['tn_unres']:,}$.
- **Table 3 Reliability Audit (`18,874,368` px, $B=2,000$):**  
  - Bin 1: Prec `{bins[0]['empirical_precision']*100:.2f}%`, AP `{bins[0]['empirical_pr_auc']:.4f}`, NSR `{bins[0]['normalized_skill_ratio']:.2f}x`; Bin 5: Prec `{bins[4]['empirical_precision']*100:.2f}%`, AP `{bins[4]['empirical_pr_auc']:.4f}`, NSR `{bins[4]['normalized_skill_ratio']:.2f}x`.  
  - Isotonic BSS: `BS_raw = {iso['raw_brier_score']:.4f}`, `BSS_cal = {iso['calibrated_brier_skill_score']:.4f}`. Within-event block correlation median $r = {wb['within_event_median_correlation']:+.3f}$ ($95\\%$ CI `[{wb['within_event_correlation_ci_95'][0]:+.3f}, {wb['within_event_correlation_ci_95'][1]:+.3f}]`, `{wb['valid_iterations']}/{wb['iterations_B']}` valid).
- **LOCO Ablation (`Table 4C`, `46.07%` coverage):** {" | ".join(f"{k}: {v['macro_pr_auc']:.5f} (FP {v['false_positive_pixels']:,})" for k, v in ab['configurations'].items())}.
- **Dev Sweep (`Table S1 / Sec 2.5`, $N=3$):** Frozen `(0.20, 0.50)` Macro $F_1 = {dev_f['macro_f1']:.4f}$, Pooled $F_1 = {dev_f['pooled_f1']:.4f}$, FP `{dev_f['total_false_positive_pixels']:,}` (`-{dev_f['fp_reduction_vs_raw_percent']:.2f}%` vs unconstrained), BSS `<0.50 = {dev_f['bss_below_threshold']:+.4f}` vs `>=0.50 = {dev_f['bss_above_threshold']:+.4f}`.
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
