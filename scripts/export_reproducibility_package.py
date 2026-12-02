#!/usr/bin/env python3
"""Export complete archival reproducibility records for Earth One Flood (v2.3.1-publication).

Generates directly from authoritative JSON/NPZ/environment artifacts (zero manual typing):
  - requirements-lock.txt
  - environment.yml
  - results/flood_v1.0/event_manifest.csv
  - results/flood_v1.0/metrics.csv
  - results/flood_v1.0/bootstrap_results.csv
  - SHA256SUMS.txt
"""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RES_DIR = ROOT / "results" / "flood_v1.0"

# Verified CEMS source.dbf & XML attribution metadata audited in Stage 1 / Table S3b
CEMS_PROVENANCE_META: dict[str, dict[str, str]] = {
    "EMSR439": {
        "cems_product_id": "EMSR439_AOI01_DEL_PRODUCT_r1_VECTORS_v1",
        "cems_map_pub_date": "2020-05-22",
        "cems_source_dbf_sensor": "COSMO-SkyMed (1.0 m, 2020-05-21 11:34Z)",
        "provenance_class": "Non-Sentinel commercial X-band SAR",
    },
    "EMSR629": {
        "cems_product_id": "EMSR629_AOI01_DEL_PRODUCT_r1_RTP01_v2",
        "cems_map_pub_date": "2022-08-30",
        "cems_source_dbf_sensor": "SPOT-6/7 (6.0 m, 2022-08-30 05:44:37Z)",
        "provenance_class": "Non-Sentinel optical reference",
    },
    "EMSR548": {
        "cems_product_id": "EMSR548_AOI01_DEL_MONIT03_r1_RTP01_v3",
        "cems_map_pub_date": "2021-11-05",
        "cems_source_dbf_sensor": "SPOT-6/7 (1.5 m, 2021-10-30 09:39Z) + Sentinel-1 (10 m, 2021-10-31 05:04Z)",
        "provenance_class": "Sentinel-derived mixed (different S1 acquisition)",
    },
    "EMSR348": {
        "cems_product_id": "EMSR348_01QUELIMANE_01DELINEATION_MAP_v2",
        "cems_map_pub_date": "N/R in XML",
        "cems_source_dbf_sensor": "Sentinel-1 (10 m, 2019-03-15 15:59:52Z; dmg_src_id=2)",
        "provenance_class": "Sentinel-derived (earlier S1 pass +107.1 h prior)",
    },
    "EMSR468": {
        "cems_product_id": "EMSR468_AOI02_DEL_PRODUCT_r1_RTP01_v1",
        "cems_map_pub_date": "2020-10-06",
        "cems_source_dbf_sensor": "Sentinel-2 (10 m, 2020-10-03 10:17:59Z; dmg_src_id=2)",
        "provenance_class": "Sentinel-derived (post-event S2; model S2 pre-event 2020-09-28)",
    },
    "EMSR517": {
        "cems_product_id": "EMSR517_AOI01_DEL_PRODUCT_r1_RTP01_v1",
        "cems_map_pub_date": "2021-07-15",
        "cems_source_dbf_sensor": "Sentinel-1 (10 m, 2021-07-15 05:50:52Z; dmg_src_id=3) [+ RADARSAT-2 07-14]",
        "provenance_class": "Same-pass Sentinel-1 (0.003 h exact scene match)",
    },
    "EMSR464": {
        "cems_product_id": "EMSR464_AOI01_DEL_PRODUCT_r1_RTP01_v1",
        "cems_map_pub_date": "N/R in XML",
        "cems_source_dbf_sensor": "COSMO-SkyMed (2020-09-18 10:28:00Z, Storm Noul; dmg_src_id=2)",
        "provenance_class": "Non-Sentinel (Sept 18 COSMO-SkyMed reference vs Oct 18 S1 temporal mismatch)",
    },
    "EMSR357": {
        "cems_product_id": "EMSR357_AOI01_DEL_PRODUCT_r1_VECTORS_v4",
        "cems_map_pub_date": "N/R in XML",
        "cems_source_dbf_sensor": "TerraSAR-X (18.5 m, 2019-05-04 12:25Z) + COSMO-SkyMed (15 m, 05-04/05)",
        "provenance_class": "Non-Sentinel commercial X-band SAR",
    },
    "EMSR445": {
        "cems_product_id": "EMSR445_AOI01_DEL_PRODUCT_r1_RTP01_v1",
        "cems_map_pub_date": "2020-06-26",
        "cems_source_dbf_sensor": "Sentinel-1 (10 m, 2020-06-26 16:09:00Z post; pre-event S2 05-13)",
        "provenance_class": "Sentinel-derived (different S1 pass +35.8 h later)",
    },
    "EMSR567": {
        "cems_product_id": "EMSR567_AOI01_DEL_PRODUCT_r1_RTP01_v1",
        "cems_map_pub_date": "2022-02-28",
        "cems_source_dbf_sensor": "RADARSAT-2 (3.0 m, 2022-02-27 19:01:18Z; dmg_src_id=2)",
        "provenance_class": "Non-Sentinel commercial C-band SAR",
    },
    "EMSR286": {
        "cems_product_id": "EMSR286_01ITUANGODAM_01DELINEATION_MONIT01_v1",
        "cems_map_pub_date": "N/R in XML",
        "cems_source_dbf_sensor": "Pleiades-1A/1B (1.5 m 2018-05-29; 0.5 m 2018-06-02; dmg_src_id=2,3)",
        "provenance_class": "Non-Sentinel VHR optical reference",
    },
}


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_environment_files() -> None:
    env_pub = (ROOT / "ENVIRONMENT_PUBLICATION.txt").read_text(encoding="utf-8").splitlines()
    macos_gui_only = {"appscript", "docx2pdf"}
    pins = [
        ln.strip()
        for ln in env_pub
        if "==" in ln
        and not ln.strip().startswith("#")
        and not ln.strip().startswith("-e")
        and ln.strip().split("==", 1)[0].lower() not in macos_gui_only
    ]
    pins_sorted = sorted(pins, key=lambda s: s.lower())

    req_lock = ROOT / "requirements-lock.txt"
    req_lines = [
        "# Earth One Flood (v2.3.1-publication) Locked Python Package Versions",
        "# Python runtime: 3.13.15",
        "# Install locked dependencies and package via: pip install -r requirements-lock.txt && pip install -e .",
        *pins_sorted,
        "",
    ]
    req_lock.write_text("\n".join(req_lines), encoding="utf-8")

    pin_map = dict(p.split("==", 1) for p in pins_sorted)
    conda_core = [
        "numpy",
        "scipy",
        "scikit-learn",
        "rasterio",
        "shapely",
        "pyproj",
        "pandas",
        "matplotlib",
        "pillow",
        "requests",
        "PyYAML",
        "lxml",
        "statsmodels",
        "pytest",
    ]
    pip_only = [
        "python-dotenv",
        "python-docx",
        "pyshp",
        "pypdf",
    ]
    env_yml = ROOT / "environment.yml"
    yml_lines = [
        "name: earth-one-flood-v2.3.1",
        "channels:",
        "  - conda-forge",
        "dependencies:",
        "  - python=3.13",
        "  - pip",
    ]
    for k in conda_core:
        if k in pin_map:
            yml_lines.append(f"  - {k.lower()}={pin_map[k]}")
    yml_lines.append("  - pip:")
    for k in pip_only:
        if k in pin_map:
            yml_lines.append(f"      - {k}=={pin_map[k]}")
    yml_lines.append("      - -e .")
    yml_lines.append("")
    env_yml.write_text("\n".join(yml_lines), encoding="utf-8")


def write_event_manifest_csv() -> None:
    ext = json.loads((RES_DIR / "real_eo_extraction_manifest.json").read_text(encoding="utf-8"))
    out_csv = RES_DIR / "event_manifest.csv"
    fieldnames = [
        "activation",
        "country",
        "cohort_role",
        "classified_regime",
        "router_confidence",
        "utm_crs",
        "pixel_resolution_m",
        "grid_shape",
        "cems_product_id",
        "cems_map_pub_date",
        "cems_source_dbf_sensor",
        "provenance_independence_class",
        "manifest_reference_datetime_utc",
        "s1_pre_datetime_utc",
        "s1_post_datetime_utc",
        "s1_relative_orbit",
        "s1_orbit_state",
        "s1_repeat_interval_days",
        "delta_t_signed_hours",
        "temporal_window_tier",
        "s2_l2a_datetime_utc",
        "s1_s2_gap_hours",
        "s2_clear_fraction",
        "s2_sar_only_fallback",
        "era5_72h_precip_mm",
        "era5_clim_mean_mm",
        "era5_clim_std_mm",
        "era5_z_score",
        "rainfall_score_global",
        "ref_valid_pixels",
        "reference_invalid_excluded_pixels",
        "ref_flood_pixels",
        "resolvable_fraction",
        "eo_tensor_sha256",
    ]
    events_raw = ext.get("activations") or ext.get("events")
    events_dict = {e["activation"]: e for e in events_raw} if isinstance(events_raw, list) else events_raw
    order = ["EMSR348", "EMSR468", "EMSR517", "EMSR464", "EMSR357", "EMSR445", "EMSR567", "EMSR286", "EMSR439", "EMSR629", "EMSR548"]
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for act in order:
            ev = events_dict[act]
            rain = ev.get("rainfall", {})
            prov = ev.get("provenance", {})
            cmeta = CEMS_PROVENANCE_META[act]
            w.writerow({
                "activation": act,
                "country": ev["country"],
                "cohort_role": ev["cohort_role"],
                "classified_regime": ev["classified_regime"],
                "router_confidence": ev["router_confidence"],
                "utm_crs": ev["utm_crs"],
                "pixel_resolution_m": ev["pixel_resolution_m"],
                "grid_shape": "x".join(str(x) for x in ev["grid_shape"]),
                "cems_product_id": cmeta["cems_product_id"],
                "cems_map_pub_date": cmeta["cems_map_pub_date"],
                "cems_source_dbf_sensor": cmeta["cems_source_dbf_sensor"],
                "provenance_independence_class": cmeta["provenance_class"],
                "manifest_reference_datetime_utc": ev["reference_datetime_utc"],
                "s1_pre_datetime_utc": ev["s1_rtc_before_datetime"],
                "s1_post_datetime_utc": ev["s1_rtc_event_datetime"],
                "s1_relative_orbit": ev["s1_relative_orbit"],
                "s1_orbit_state": ev["s1_orbit_state"],
                "s1_repeat_interval_days": ev["s1_repeat_interval_days"],
                "delta_t_signed_hours": ev["delta_t_signed_hours"],
                "temporal_window_tier": ev["temporal_window_tier"],
                "s2_l2a_datetime_utc": ev["s2_l2a_datetime"],
                "s1_s2_gap_hours": ev["s1_s2_gap_hours"],
                "s2_clear_fraction": ev["s2_clear_fraction"],
                "s2_sar_only_fallback": ev["s2_fallback_sar_only"],
                "era5_72h_precip_mm": rain.get("p72h_mm"),
                "era5_clim_mean_mm": rain.get("climatology_1991_2020_mean_72h_mm"),
                "era5_clim_std_mm": rain.get("climatology_1991_2020_std_72h_mm"),
                "era5_z_score": rain.get("z_rain"),
                "rainfall_score_global": ev["rainfall_score_global"],
                "ref_valid_pixels": ev["ref_valid_pixels"],
                "reference_invalid_excluded_pixels": ev["reference_invalid_excluded_pixels"],
                "ref_flood_pixels": ev["ref_flood_pixels"],
                "resolvable_fraction": ev["resolvable_fraction"],
                "eo_tensor_sha256": prov.get("eo_tensor_sha256_after") or prov.get("eo_tensor_sha256"),
            })


def write_metrics_and_bootstrap_csvs() -> None:
    h = json.loads((RES_DIR / "held_out_evaluation_summary.json").read_text(encoding="utf-8"))
    o = json.loads((RES_DIR / "observability_calibration.json").read_text(encoding="utf-8"))
    c = json.loads((RES_DIR / "added_value_circularity_results.json").read_text(encoding="utf-8"))

    metrics_csv = RES_DIR / "metrics.csv"
    m_fields = [
        "event_or_summary",
        "country",
        "cohort_split",
        "delta_t_signed_hours",
        "valid_pixels",
        "resolvable_pixels",
        "coverage_fraction",
        "unresolved_pixels",
        "unresolved_fraction",
        "withheld_flood_pixels",
        "withheld_flood_fraction",
        "full_prevalence",
        "full_pr_auc",
        "full_skill_ratio",
        "resolvable_prevalence",
        "resolvable_pr_auc",
        "resolvable_skill_ratio",
        "delta_pr_auc",
        "pre_tp",
        "pre_fp",
        "pre_fn_res",
        "pre_tn_res",
        "pre_precision",
        "pre_recall",
        "pre_f1",
        "pre_iou",
        "pre_area_bias",
        "post_tp",
        "post_fp",
        "post_fn_res",
        "post_tn_res",
        "post_precision",
        "post_recall",
        "post_f1",
        "post_iou",
        "post_area_bias",
    ]

    def _fmt(v, nd=6):
        if v is None:
            return "NA"
        return f"{v:.{nd}f}"

    with open(metrics_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=m_fields)
        w.writeheader()
        for e in h["table_2a_events"]:
            n_val = e["reference_valid_pixels"]
            n_res = e["n_res"]
            w.writerow({
                "event_or_summary": e["act"],
                "country": e["country"],
                "cohort_split": "held_out_validation",
                "delta_t_signed_hours": e["delta_t_signed_hours"],
                "valid_pixels": n_val,
                "resolvable_pixels": n_res,
                "coverage_fraction": _fmt(n_res / n_val),
                "unresolved_pixels": e["n_unres"],
                "unresolved_fraction": _fmt(e["unresolved_fraction"]),
                "withheld_flood_pixels": e["fn_unres"],
                "withheld_flood_fraction": _fmt(e["withheld_flood_fraction"]),
                "full_prevalence": _fmt(e["full_prev"]),
                "full_pr_auc": _fmt(e["pr_full"]),
                "full_skill_ratio": _fmt(e["sr_full"], 4),
                "resolvable_prevalence": _fmt(e["res_prev"]),
                "resolvable_pr_auc": _fmt(e["pr_res"]),
                "resolvable_skill_ratio": _fmt(e["sr_res"], 4),
                "delta_pr_auc": _fmt(e["delta_pr"]),
                "pre_tp": e["tp"],
                "pre_fp": e["fp"],
                "pre_fn_res": e["fn_res"],
                "pre_tn_res": e["tn_res"],
                "pre_precision": _fmt(e["prec"]),
                "pre_recall": _fmt(e["rec"]),
                "pre_f1": _fmt(e["f1"]),
                "pre_iou": _fmt(e["iou"]),
                "pre_area_bias": _fmt(e["area_bias"], 4),
                "post_tp": e["post_tp"],
                "post_fp": e["post_fp"],
                "post_fn_res": e["post_fn_res"],
                "post_tn_res": e["post_tn_res"],
                "post_precision": _fmt(e["post_prec"]),
                "post_recall": _fmt(e["post_rec"]),
                "post_f1": _fmt(e["post_f1"]),
                "post_iou": _fmt(e["post_iou"]),
                "post_area_bias": _fmt(e["post_area_bias"], 4),
            })

        mm = h["macro_metrics"]
        rc = h["reconciled_confusion_matrix"]["resolvable"]
        pc = rc["post_morphology_tri_state"]
        uc = h["reconciled_confusion_matrix"]["unresolved"]
        w.writerow({
            "event_or_summary": "HELD_OUT_MACRO_MEAN_N8",
            "country": "8-event mean",
            "cohort_split": "summary_macro",
            "delta_t_signed_hours": "NA",
            "valid_pixels": round(h["total_held_out_pixels"] / 8),
            "resolvable_pixels": round((rc["tp"] + rc["fp"] + rc["fn_res"] + rc["tn_res"]) / 8),
            "coverage_fraction": _fmt(1.0 - sum(x["unresolved_fraction"] for x in h["table_2a_events"]) / 8.0),
            "unresolved_pixels": round(uc["total_unres_pixels"] / 8),
            "unresolved_fraction": _fmt(sum(x["unresolved_fraction"] for x in h["table_2a_events"]) / 8.0),
            "withheld_flood_pixels": "NA",
            "withheld_flood_fraction": "NA",
            "full_prevalence": _fmt(mm["full_domain_macro_prev"]),
            "full_pr_auc": _fmt(mm["full_domain_macro_pr_auc"]),
            "full_skill_ratio": _fmt(mm["full_domain_macro_skill_ratio"], 4),
            "resolvable_prevalence": _fmt(mm["resolvable_macro_prev"]),
            "resolvable_pr_auc": _fmt(mm["resolvable_macro_pr_auc"]),
            "resolvable_skill_ratio": _fmt(mm["resolvable_macro_skill_ratio"], 4),
            "delta_pr_auc": _fmt(mm["resolvable_macro_pr_auc"] - mm["full_domain_macro_pr_auc"]),
            "pre_tp": "NA",
            "pre_fp": "NA",
            "pre_fn_res": "NA",
            "pre_tn_res": "NA",
            "pre_precision": _fmt(sum(x["prec"] for x in h["table_2a_events"]) / 8.0),
            "pre_recall": _fmt(sum(x["rec"] for x in h["table_2a_events"]) / 8.0),
            "pre_f1": _fmt(sum(x["f1"] for x in h["table_2a_events"]) / 8.0),
            "pre_iou": _fmt(sum(x["iou"] for x in h["table_2a_events"]) / 8.0),
            "pre_area_bias": "NA",
            "post_tp": "NA",
            "post_fp": "NA",
            "post_fn_res": "NA",
            "post_tn_res": "NA",
            "post_precision": _fmt(sum(x["post_prec"] for x in h["table_2a_events"]) / 8.0),
            "post_recall": _fmt(sum(x["post_rec"] for x in h["table_2a_events"]) / 8.0),
            "post_f1": _fmt(sum(x["post_f1"] for x in h["table_2a_events"]) / 8.0),
            "post_iou": _fmt(sum(x["post_iou"] for x in h["table_2a_events"]) / 8.0),
            "post_area_bias": "NA",
        })
        res_tot_px = rc["tp"] + rc["fp"] + rc["fn_res"] + rc["tn_res"]
        w.writerow({
            "event_or_summary": "HELD_OUT_POOLED_TOTAL_N8",
            "country": "8-event pooled",
            "cohort_split": "summary_pooled",
            "delta_t_signed_hours": "NA",
            "valid_pixels": h["total_held_out_pixels"],
            "resolvable_pixels": res_tot_px,
            "coverage_fraction": _fmt(res_tot_px / h["total_held_out_pixels"]),
            "unresolved_pixels": uc["total_unres_pixels"],
            "unresolved_fraction": _fmt(uc["total_unres_pixels"] / h["total_held_out_pixels"]),
            "withheld_flood_pixels": uc["fn_unres"],
            "withheld_flood_fraction": _fmt(uc["withheld_reference_flood_fraction"]),
            "full_prevalence": _fmt(mm["full_domain_pooled_prev"]),
            "full_pr_auc": _fmt(mm["full_domain_pooled_pr_auc"]),
            "full_skill_ratio": _fmt(mm["full_domain_pooled_skill_ratio"], 4),
            "resolvable_prevalence": _fmt(mm["resolvable_pooled_prev"]),
            "resolvable_pr_auc": _fmt(mm["resolvable_pooled_pr_auc"]),
            "resolvable_skill_ratio": _fmt(mm["resolvable_pooled_skill_ratio"], 4),
            "delta_pr_auc": _fmt(mm["resolvable_pooled_pr_auc"] - mm["full_domain_pooled_pr_auc"]),
            "pre_tp": rc["tp"],
            "pre_fp": rc["fp"],
            "pre_fn_res": rc["fn_res"],
            "pre_tn_res": rc["tn_res"],
            "pre_precision": _fmt(rc["precision"]),
            "pre_recall": _fmt(rc["recall"]),
            "pre_f1": _fmt(rc["f1"]),
            "pre_iou": _fmt(rc["iou"]),
            "pre_area_bias": _fmt(rc["area_bias"], 4),
            "post_tp": pc["tp"],
            "post_fp": pc["fp"],
            "post_fn_res": pc["fn_res"],
            "post_tn_res": pc["tn_res"],
            "post_precision": _fmt(pc["precision"]),
            "post_recall": _fmt(pc["recall"]),
            "post_f1": _fmt(pc["f1"]),
            "post_iou": _fmt(pc["iou"]),
            "post_area_bias": _fmt(pc["area_bias"], 4),
        })

        ext_events = json.loads((RES_DIR / "real_eo_extraction_manifest.json").read_text(encoding="utf-8"))
        ext_raw = ext_events.get("activations") or ext_events.get("events")
        ext_map = {e["activation"]: e for e in ext_raw} if isinstance(ext_raw, list) else ext_raw
        for d_ev in h["dev_cohort_events"]:
            n_val = d_ev["reference_valid_pixels"]
            n_res = d_ev["n_res"]
            w.writerow({
                "event_or_summary": d_ev["act"],
                "country": d_ev["country"],
                "cohort_split": "development_calibration",
                "delta_t_signed_hours": ext_map[d_ev["act"]]["delta_t_signed_hours"],
                "valid_pixels": n_val,
                "resolvable_pixels": n_res,
                "coverage_fraction": _fmt(n_res / n_val),
                "unresolved_pixels": d_ev["n_unres"],
                "unresolved_fraction": _fmt(d_ev["unresolved_fraction"]),
                "withheld_flood_pixels": d_ev["fn_unres"],
                "withheld_flood_fraction": _fmt(d_ev["withheld_flood_fraction"]),
                "full_prevalence": _fmt(d_ev["full_prev"]),
                "full_pr_auc": _fmt(d_ev["pr_full"]),
                "full_skill_ratio": _fmt(d_ev["sr_full"], 4),
                "resolvable_prevalence": _fmt(d_ev["res_prev"]),
                "resolvable_pr_auc": _fmt(d_ev["pr_res"]),
                "resolvable_skill_ratio": _fmt(d_ev["sr_res"], 4),
                "delta_pr_auc": _fmt(d_ev["delta_pr"]),
                "pre_tp": d_ev["tp"],
                "pre_fp": d_ev["fp"],
                "pre_fn_res": d_ev["fn_res"],
                "pre_tn_res": d_ev["tn_res"],
                "pre_precision": _fmt(d_ev["prec"]),
                "pre_recall": _fmt(d_ev["rec"]),
                "pre_f1": _fmt(d_ev["f1"]),
                "pre_iou": _fmt(d_ev["iou"]),
                "pre_area_bias": _fmt(d_ev["area_bias"], 4),
                "post_tp": d_ev["post_tp"],
                "post_fp": d_ev["post_fp"],
                "post_fn_res": d_ev["post_fn_res"],
                "post_tn_res": d_ev["post_tn_res"],
                "post_precision": _fmt(d_ev["post_prec"]),
                "post_recall": _fmt(d_ev["post_rec"]),
                "post_f1": _fmt(d_ev["post_f1"]),
                "post_iou": _fmt(d_ev["post_iou"]),
                "post_area_bias": _fmt(d_ev["post_area_bias"], 4),
            })

    # Write bootstrap_results.csv
    boot_csv = RES_DIR / "bootstrap_results.csv"
    b_fields = [
        "analysis_group",
        "entity",
        "metric",
        "method",
        "point_estimate",
        "ci_95_low",
        "ci_95_high",
        "p_value",
        "bh_q_value",
        "sample_units",
    ]
    with open(boot_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=b_fields)
        w.writeheader()

        metric_specs = [
            ("full_prevalence", "full_prev", "full_prev_ci"),
            ("full_pr_auc", "pr_full", "pr_full_ci"),
            ("resolvable_prevalence", "res_prev", "res_prev_ci"),
            ("resolvable_pr_auc", "pr_res", "pr_res_ci"),
            ("unresolved_fraction", "unresolved_fraction", "unres_frac_ci"),
            ("withheld_flood_fraction", "withheld_flood_fraction", "withheld_flood_frac_ci"),
            ("pre_precision", "prec", "prec_ci"),
            ("pre_recall", "rec", "rec_ci"),
            ("pre_f1", "f1", "f1_ci"),
            ("pre_iou", "iou", "iou_ci"),
            ("pre_area_bias", "area_bias", "bias_ci"),
            ("post_precision", "post_prec", "post_prec_ci"),
            ("post_recall", "post_rec", "post_rec_ci"),
            ("post_f1", "post_f1", "post_f1_ci"),
            ("post_iou", "post_iou", "post_iou_ci"),
            ("post_area_bias", "post_area_bias", "post_bias_ci"),
        ]
        for grp_name, ev_list in [("held_out_640m_block", h["table_2a_events"]), ("dev_640m_block", h["dev_cohort_events"])]:
            for ev in ev_list:
                n_blk = ev.get("valid_spatial_blocks", "640m_blocks")
                w.writerow({
                    "analysis_group": grp_name,
                    "entity": ev["act"],
                    "metric": "delta_pr_auc",
                    "method": "640m_spatial_block_bootstrap_B2000",
                    "point_estimate": _fmt(ev["delta_pr"]),
                    "ci_95_low": _fmt(ev["ci_lo"]),
                    "ci_95_high": _fmt(ev["ci_hi"]),
                    "p_value": "NA",
                    "bh_q_value": "NA",
                    "sample_units": f"blocks={n_blk}",
                })
                for m_label, pt_key, ci_key in metric_specs:
                    ci = ev.get(ci_key)
                    pt = ev.get(pt_key)
                    w.writerow({
                        "analysis_group": grp_name,
                        "entity": ev["act"],
                        "metric": m_label,
                        "method": "640m_spatial_block_bootstrap_B2000",
                        "point_estimate": _fmt(pt),
                        "ci_95_low": _fmt(ci[0]) if ci and ci[0] is not None else "NA",
                        "ci_95_high": _fmt(ci[1]) if ci and ci[1] is not None else "NA",
                        "p_value": "NA",
                        "bh_q_value": "NA",
                        "sample_units": f"blocks={n_blk}",
                    })

        # Pooled multi-scale CIs (Table 3b)
        for scale_k, bsr in h["block_size_sensitivity"].items():
            for m_label, pt_v, ci_v in [
                ("pooled_full_pr_auc", h["macro_metrics"]["full_domain_pooled_pr_auc"], bsr["pooled_full_ap_ci_95"]),
                ("pooled_resolvable_pr_auc", h["macro_metrics"]["resolvable_pooled_pr_auc"], bsr["pooled_res_ap_ci_95"]),
                ("pooled_delta_pr_auc", h["macro_metrics"]["resolvable_pooled_pr_auc"] - h["macro_metrics"]["full_domain_pooled_pr_auc"], bsr["pooled_delta_ap_ci_95"]),
            ]:
                w.writerow({
                    "analysis_group": "table_3b_block_scale_sensitivity",
                    "entity": scale_k,
                    "metric": m_label,
                    "method": f"{scale_k}_paired_block_bootstrap_B2000",
                    "point_estimate": _fmt(pt_v),
                    "ci_95_low": _fmt(ci_v[0]),
                    "ci_95_high": _fmt(ci_v[1]),
                    "p_value": "NA",
                    "bh_q_value": "NA",
                    "sample_units": f"blocks={bsr['valid_spatial_blocks']}",
                })

        # Two-stage hierarchical event-cluster bootstrap (Table 3c)
        cl = o["event_level_correlation_analysis"]["hierarchical_cluster_bootstrap"]
        for m_label, pt_v, ci_key in [
            ("macro_full_pr_auc", h["macro_metrics"]["full_domain_macro_pr_auc"], "macro_ap_full_ci_95"),
            ("macro_resolvable_pr_auc", h["macro_metrics"]["resolvable_macro_pr_auc"], "macro_ap_res_ci_95"),
            ("macro_delta_pr_auc", h["macro_metrics"]["resolvable_macro_pr_auc"] - h["macro_metrics"]["full_domain_macro_pr_auc"], "macro_delta_ap_ci_95"),
            ("pooled_full_pr_auc", h["macro_metrics"]["full_domain_pooled_pr_auc"], "pooled_ap_full_ci_95"),
            ("pooled_resolvable_pr_auc", h["macro_metrics"]["resolvable_pooled_pr_auc"], "pooled_ap_res_ci_95"),
            ("pooled_delta_pr_auc", h["macro_metrics"]["resolvable_pooled_pr_auc"] - h["macro_metrics"]["full_domain_pooled_pr_auc"], "pooled_delta_ap_ci_95"),
        ]:
            if ci_key in cl:
                w.writerow({
                    "analysis_group": "table_3c_hierarchical_cluster",
                    "entity": "N8_events_x_640m_blocks",
                    "metric": m_label,
                    "method": "two_stage_event_cluster_bootstrap_B2000",
                    "point_estimate": _fmt(pt_v),
                    "ci_95_low": _fmt(cl[ci_key][0]),
                    "ci_95_high": _fmt(cl[ci_key][1]),
                    "p_value": "NA",
                    "bh_q_value": "NA",
                    "sample_units": "events=8,B=2000",
                })

        # Table 4e Mantel-Haenszel & Event-level partial correlations
        mhs = c["conditional_circularity_control"]["mantel_haenszel_summary"]
        for m_method, ci_pair, pv in [
            ("Robins_Breslow_Greenland_CMH", mhs["rbg_analytical_ci_95"], mhs["cmh_p_value_continuity_corrected"]),
            ("spatial_640m_block_bootstrap_B2000", mhs["spatial_640m_block_bootstrap_ci_95"], mhs["spatial_640m_block_bootstrap_two_sided_p"]),
            ("two_stage_event_cluster_bootstrap_B2000", mhs["hierarchical_event_cluster_ci_95"], None),
        ]:
            w.writerow({
                "analysis_group": "table_4e_mantel_haenszel",
                "entity": "32_event_x_score_strata",
                "metric": "odds_ratio_mh",
                "method": m_method,
                "point_estimate": _fmt(mhs["odds_ratio_mh"], 4),
                "ci_95_low": _fmt(ci_pair[0], 4),
                "ci_95_high": _fmt(ci_pair[1], 4),
                "p_value": f"{pv:.6e}" if pv is not None else "NA",
                "bh_q_value": "NA",
                "sample_units": f"pixels={c['conditional_circularity_control']['total_predicted_positive_pixels']},strata={mhs['informative_cmh_strata']}",
            })

        for evc in c["conditional_circularity_control"]["within_event_partial_corr_obs_vs_fp_controlling_score"]:
            w.writerow({
                "analysis_group": "table_4e_event_partial_correlation",
                "entity": evc["act"],
                "metric": "partial_r_obs_vs_fp_given_score",
                "method": "binomial_logit_residual_640m_block_cluster_bootstrap_B2000",
                "point_estimate": _fmt(evc["partial_r_logit_prob_residual"], 4),
                "ci_95_low": _fmt(evc["ci_95_lo"], 4),
                "ci_95_high": _fmt(evc["ci_95_hi"], 4),
                "p_value": f"{evc['raw_p_block_cluster']:.6e}",
                "bh_q_value": f"{evc['bh_q_all_8']:.6e}",
                "sample_units": f"det_blocks={evc['det_blocks_640m']},mixed_blocks={evc['mixed_det_blocks_640m']},pixels={evc['det_pixels']}",
            })


def write_sha256sums() -> None:
    targets: list[Path] = [
        ROOT / "configs" / "flood" / "v2.3_operative_utm10m" / "operative_config.json",
        ROOT / "requirements-lock.txt",
        ROOT / "environment.yml",
        ROOT / "ENVIRONMENT_PUBLICATION.txt",
        ROOT / "REPRODUCE.md",
    ]
    targets.extend(sorted((ROOT / "data" / "flood_benchmark_rasters").glob("*.npz")))
    targets.extend(sorted(p for p in (ROOT / "data" / "cems_reference_vectors").rglob("*") if p.is_file()))
    targets.extend(sorted(p for p in RES_DIR.glob("*.json") if p.is_file()))
    targets.extend(sorted(p for p in RES_DIR.glob("*.csv") if p.is_file()))
    script_names = [
        "extract_real_eo_validation_stacks.py",
        "calibrate_development_thresholds.py",
        "evaluate_panel_a_baselines.py",
        "run_loco_ablation.py",
        "run_added_value_and_circularity_tests.py",
        "evaluate_held_out_validation.py",
        "run_statistical_tests.py",
        "evaluate_raster_masks.py",
        "generate_reconciled_figures.py",
        "rebuild_pageoph_v20_docs.py",
        "build_response_matrix.py",
        "compile_pageoph_package.py",
        "export_reproducibility_package.py",
    ]
    for sn in script_names:
        sp = ROOT / "scripts" / sn
        if sp.exists():
            targets.append(sp)

    lines = []
    for p in targets:
        rel = p.relative_to(ROOT).as_posix()
        lines.append(f"{_sha256(p)}  {rel}")
    out_sha = ROOT / "SHA256SUMS.txt"
    out_sha.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {len(lines)} checksums to {out_sha}")


def main() -> None:
    write_environment_files()
    write_event_manifest_csv()
    write_metrics_and_bootstrap_csvs()
    write_sha256sums()
    print("Exported requirements-lock.txt, environment.yml, event_manifest.csv, metrics.csv, bootstrap_results.csv, and SHA256SUMS.txt")


if __name__ == "__main__":
    main()
