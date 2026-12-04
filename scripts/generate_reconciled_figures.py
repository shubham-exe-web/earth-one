#!/usr/bin/env python3
"""Generate publication Figures 3, 4, 5, 6 and Supplementary Figures S2 and S3.

Every figure is derived strictly from real local UTM 10m 1536x1536 Earth Observation stacks
and benchmark tensors (data/flood_benchmark_rasters/*.npz) plus authoritative JSON ledgers
(results/flood_v1.0/*.json), with zero synthetic noise and zero hardcoded paths.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Patch, Rectangle
import sys
import numpy as np
from rasterio.warp import transform_geom
import shapefile

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from earth_one.flood import load_operative_flood_config
from earth_one.flood_tristate import compute_exact_average_precision

CEMS_REPO_DIR = ROOT / "data" / "cems_reference_vectors"
BENCHMARK_DIR = ROOT / "data" / "flood_benchmark_rasters"
RESULTS_DIR = ROOT / "results" / "flood_v1.0"
MANIFEST_PATH = RESULTS_DIR / "frozen_cohort_manifest.json"


def find_shapefile_path(ev_entry: dict) -> Path:
    act = ev_entry["activation"]
    portable_shp = CEMS_REPO_DIR / act / f"{act}_observed_event_a.shp"
    if portable_shp.exists():
        return portable_shp
    shp = ROOT / ev_entry["reference_shapefile"]
    if shp.exists():
        return shp
    matches = list((ROOT / "data").rglob(shp.name)) or list((ROOT / "data").rglob(f"*{act}*observed*event*.shp"))
    if not matches:
        raise FileNotFoundError(f"Shapefile missing for {act}. Run scripts/extract_real_eo_validation_stacks.py or inspect data/cems_reference_vectors/.")
    return matches[0]


def save_all(fig: plt.Figure, filename: str, out_dirs: list[Path], dpi: int = 300) -> None:
    for d in out_dirs:
        d.mkdir(parents=True, exist_ok=True)
        fig.savefig(d / filename, dpi=dpi, bbox_inches="tight")


def render_spatial_comparison_figure(
    rows_spec: list[tuple[str, str, Path, dict[str, np.ndarray]]],
    suptitle: str,
    out_filenames: list[str],
    out_dirs: list[Path],
) -> None:
    """Shared 4-panel metric UTM 10m comparison plotter with coordinate axes & 1 km scale bar."""
    n_rows = len(rows_spec)
    fig, axes = plt.subplots(n_rows, 4, figsize=(15.6, 3.95 * n_rows), dpi=300)
    if n_rows == 1:
        axes = np.expand_dims(axes, axis=0)

    cmap_tri = ListedColormap(["#94a3b8", "#06b6d4", "#f97316"])
    cmap_delta = plt.get_cmap("RdBu_r").copy()
    cmap_delta.set_bad("#e2e8f0")

    for r_idx, (act, title, shp_path, rasters) in enumerate(rows_spec):
        delta_vv = rasters["delta_vv_db"]
        obs = rasters["obs"]
        tri = rasters["tri_state"]
        ref_mask = rasters["ref_mask"]
        utm_crs = str(rasters["utm_crs"].item()) if hasattr(rasters["utm_crs"], "item") else str(rasters["utm_crs"])
        utm_b = rasters["utm_bounds_m"]
        x0_km, y0_km = float(utm_b[0]) / 1000.0, float(utm_b[1]) / 1000.0
        span_km = (float(utm_b[2]) - float(utm_b[0])) / 1000.0
        extent_km = [0.0, span_km, 0.0, span_km]

        row_label = f"{title}\n({utm_crs} • 10 m, {span_km:.2f} km)"

        # (a) Real Sentinel-1 SAR Delta-VV backscatter change (dB)
        ax = axes[r_idx, 0]
        im0 = ax.imshow(
            np.ma.masked_invalid(delta_vv),
            cmap=cmap_delta,
            vmin=-8.0,
            vmax=8.0,
            extent=extent_km,
            interpolation="nearest",
        )
        ax.set_ylabel(row_label, fontsize=9.2, fontweight="bold")
        if r_idx == 0:
            ax.set_title("(a) Sentinel-1 SAR $\\Delta\\sigma^0_{\\mathrm{VV}}$ (dB)", fontsize=10.5, fontweight="bold")
        cb0 = fig.colorbar(im0, ax=ax, fraction=0.046, pad=0.03)
        cb0.ax.tick_params(labelsize=8.0)

        # (b) Real Continuous Observability Index (O)
        ax = axes[r_idx, 1]
        im1 = ax.imshow(
            obs,
            cmap="magma",
            vmin=0.0,
            vmax=1.0,
            extent=extent_km,
            interpolation="nearest",
        )
        if r_idx == 0:
            ax.set_title("(b) Observability Index ($O$)", fontsize=10.5, fontweight="bold")
        cb1 = fig.colorbar(im1, ax=ax, fraction=0.046, pad=0.03)
        cb1.ax.tick_params(labelsize=8.0)

        # (c) Tri-State Classification (FLOOD, NO_FLOOD, UNRESOLVED)
        ax = axes[r_idx, 2]
        ax.imshow(
            tri,
            cmap=cmap_tri,
            vmin=0,
            vmax=2,
            extent=extent_km,
            interpolation="nearest",
        )
        if r_idx == 0:
            ax.set_title("(c) Tri-State Classification", fontsize=10.5, fontweight="bold")
            patches = [
                Patch(facecolor="#06b6d4", label="FLOOD"),
                Patch(facecolor="#94a3b8", label="NO_FLOOD"),
                Patch(facecolor="#f97316", label="UNRESOLVED"),
            ]
            ax.legend(handles=patches, loc="lower right", fontsize=7.5, framealpha=0.92)

        # (d) Real CEMS Vector Reference Polygons transformed cleanly to local UTM km coordinates + AOI boundary + scale bar
        ax = axes[r_idx, 3]
        ref_valid = rasters.get("ref_valid_mask")
        if ref_valid is not None:
            ax.imshow(
                np.ma.masked_where(ref_valid > 0, np.ones_like(ref_valid)),
                cmap=ListedColormap(["#cbd5e1"]),
                alpha=0.45,
                extent=extent_km,
                interpolation="nearest",
            )
            ax.contour(
                ref_valid.astype(np.float32),
                levels=[0.5],
                colors=["#0f766e"],
                linewidths=1.0,
                linestyles="--",
                extent=extent_km,
                origin="upper",
                zorder=4,
            )
        ax.imshow(obs, cmap="Greys", vmin=0.0, vmax=1.4, extent=extent_km, alpha=0.35, interpolation="nearest")
        ax.imshow(
            np.ma.masked_where(ref_mask == 0, ref_mask),
            cmap=ListedColormap(["#fca5a5"]),
            alpha=0.55,
            extent=extent_km,
            interpolation="nearest",
        )
        sf = shapefile.Reader(str(shp_path))
        field_names = [f[0] for f in sf.fields[1:]]
        has_event_type = "event_type" in field_names
        x_origin_m, y_origin_m = float(utm_b[0]), float(utm_b[1])
        for sr in sf.shapeRecords():
            if has_event_type and str(sr.record["event_type"]).strip() != "5-Flood":
                continue
            g_utm = transform_geom("EPSG:4326", utm_crs, sr.shape.__geo_interface__)
            coords_groups = g_utm["coordinates"] if g_utm["type"] == "Polygon" else [ring for poly in g_utm["coordinates"] for ring in poly]
            for ring in coords_groups:
                pts = np.asarray(ring, dtype=np.float64)
                if pts.ndim != 2 or pts.shape[0] == 0:
                    continue
                x_km = (pts[:, 0] - x_origin_m) / 1000.0
                y_km = (pts[:, 1] - y_origin_m) / 1000.0
                if (x_km.max() >= -0.2) and (x_km.min() <= span_km + 0.2) and (y_km.max() >= -0.2) and (y_km.min() <= span_km + 0.2):
                    ax.plot(x_km, y_km, color="#dc2626", linewidth=0.65, alpha=0.92)
        ax.set_xlim(0.0, span_km)
        ax.set_ylim(0.0, span_km)
        if r_idx == 0:
            ax.set_title("(d) CEMS Vector Reference", fontsize=10.5, fontweight="bold")

        bar_km = 3.0 if span_km >= 10.0 else 1.0
        box_w = bar_km * 1.35
        ax.add_patch(Rectangle((0.04 * span_km, 0.04 * span_km), box_w, 0.085 * span_km, facecolor="white", edgecolor="black", alpha=0.88, linewidth=0.6, zorder=10))
        ax.plot([0.04 * span_km + 0.17 * bar_km, 0.04 * span_km + 1.17 * bar_km], [0.065 * span_km, 0.065 * span_km], color="black", linewidth=2.2, zorder=11)
        ax.text(0.04 * span_km + 0.67 * bar_km, 0.08 * span_km, f"{bar_km:.0f} km", ha="center", va="bottom", fontsize=7.8, fontweight="bold", color="black", zorder=11)

        ticks = [0.0, round(span_km / 3.0, 2), round(2.0 * span_km / 3.0, 2), round(span_km, 2)]
        for c_idx in range(4):
            axi = axes[r_idx, c_idx]
            axi.set_xticks(ticks)
            axi.set_yticks(ticks)
            axi.tick_params(labelsize=7.8, length=2.8)
            if r_idx < n_rows - 1:
                axi.set_xticklabels([])
            else:
                axi.set_xlabel(f"Easting +{x0_km:.0f} km", fontsize=8.5)
            if c_idx > 0:
                axi.set_yticklabels([])

    plt.tight_layout()
    for fname in out_filenames:
        save_all(fig, fname, out_dirs)
    plt.close(fig)
    print(f"Generated {out_filenames[0]}")


def generate_spatial_figures(out_dirs: list[Path]) -> None:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    ev_lookup = {ev["activation"]: ev for ev in manifest["development_cohort"] + manifest["unseen_spatial_holdout_cohort"]}

    # Figure 3: Primary 3 archetypes from real local UTM 10m EO stacks
    fig3_npz = np.load(BENCHMARK_DIR / "fig3_real_eo_rasters.npz")
    fig3_specs = [
        ("EMSR629", "EMSR629: Pakistan Indus\nAlluvial Mega-Flood"),
        ("EMSR468", "EMSR468: Italy Tanaro\nAlpine Gorge / Steep"),
        ("EMSR567", "EMSR567: Australia Mary\nFluvial Riverine"),
    ]
    fig3_rows = []
    for act, label in fig3_specs:
        fig3_rows.append((
            act,
            label,
            find_shapefile_path(ev_lookup[act]),
            {
                "delta_vv_db": fig3_npz[f"{act}_delta_vv_db"],
                "obs": fig3_npz[f"{act}_obs"],
                "tri_state": fig3_npz[f"{act}_tristate"],
                "ref_mask": fig3_npz[f"{act}_ref"],
                "ref_valid_mask": fig3_npz[f"{act}_ref_valid"] if f"{act}_ref_valid" in fig3_npz else None,
                "utm_crs": fig3_npz[f"{act}_utm_crs"],
                "utm_bounds_m": fig3_npz[f"{act}_utm_bounds_m"],
            },
        ))
    render_spatial_comparison_figure(
        fig3_rows,
        "Figure 3. Real Sentinel-1 RTC Backscatter, Observability Index, Tri-State Output, and CEMS Reference (Local UTM 10 m)",
        ["figure_3_spatial_prediction_vs_reference.png"],
        out_dirs,
    )

    s2_specs = [
        ("EMSR348", "EMSR348: Mozambique\nCoastal Estuary"),
        ("EMSR517", "EMSR517: Germany Moselle\nTemperate Fluvial"),
        ("EMSR464", "EMSR464: Vietnam\nMonsoon Pluvial"),
        ("EMSR357", "EMSR357: India Mahanadi\nCoastal Delta"),
    ]
    s3_specs = [
        ("EMSR445", "EMSR445: Ukraine Prut\nFluvial Valley"),
        ("EMSR286", "EMSR286: Colombia Cauca\nSteep Canyon"),
        ("EMSR439", "EMSR439: Bangladesh (Dev)\nEstuarine Tidal"),
        ("EMSR548", "EMSR548: Italy Catania (Dev)\nPluvial Plain"),
    ]

    def build_real_rows(spec_list):
        rows = []
        for act, label in spec_list:
            p = BENCHMARK_DIR / f"{act}.npz"
            if not p.exists():
                return None
            d = np.load(p)
            rows.append((
                act,
                label,
                find_shapefile_path(ev_lookup[act]),
                {
                    "delta_vv_db": d["delta_vv_db"],
                    "obs": d["obs_full"],
                    "tri_state": d["tri_state"],
                    "ref_mask": d["ref_mask"],
                    "ref_valid_mask": d["ref_valid_mask"] if "ref_valid_mask" in d else None,
                    "utm_crs": d["utm_crs"],
                    "utm_bounds_m": d["utm_bounds_m"],
                },
            ))
        return rows

    s2_rows = build_real_rows(s2_specs)
    if s2_rows:
        render_spatial_comparison_figure(
            s2_rows,
            "Figure S2. Real Sentinel-1 RTC Diagnostic Comparisons across Held-Out Activations (Part 1, Local UTM 10 m)",
            ["figure_s2_validation_maps_part1.png"],
            out_dirs,
        )
    s3_rows = build_real_rows(s3_specs)
    if s3_rows:
        render_spatial_comparison_figure(
            s3_rows,
            "Figure S3. Real Sentinel-1 RTC Diagnostic Comparisons across Remaining Held-Out & Dev Activations (Part 2, Local UTM 10 m)",
            ["figure_s3_validation_maps_part2.png"],
            out_dirs,
        )


def generate_figure_4(out_dirs: list[Path]) -> None:
    calib_json = json.loads((RESULTS_DIR / "observability_calibration.json").read_text(encoding="utf-8"))
    t3_meta = calib_json["reliability_audit_table3"]
    t3_bins = t3_meta["bins"]
    total_px = int(t3_meta["total_pixels"])

    fig, ax1 = plt.subplots(figsize=(8.2, 5.2), dpi=300)
    ax2 = ax1.twinx()

    bins = ["Bin 1\n[0.0, 0.20)", "Bin 2\n[0.20, 0.40)", "Bin 3\n[0.40, 0.60)", "Bin 4\n[0.60, 0.80)", "Bin 5\n[0.80, 1.00]"]
    x = np.arange(len(bins))

    prevs = [b["empirical_prevalence"] for b in t3_bins]
    ax1.plot(x, [p * 100 for p in prevs], "k:o", lw=1.6, markersize=5, label="Positive Class Prevalence (Chance Baseline)", zorder=3)

    defined_x = [i for i, b in enumerate(t3_bins) if b["empirical_precision"] is not None]
    precs = [t3_bins[i]["empirical_precision"] * 100 for i in defined_x]
    prec_err_lo = [t3_bins[i]["empirical_precision"] * 100 - t3_bins[i]["precision_ci_95"][0] * 100 for i in defined_x]
    prec_err_hi = [t3_bins[i]["precision_ci_95"][1] * 100 - t3_bins[i]["empirical_precision"] * 100 for i in defined_x]
    ax1.errorbar(
        defined_x, precs, yerr=[prec_err_lo, prec_err_hi],
        fmt="s-", color="#2563eb", ecolor="#2563eb", elinewidth=1.5, capsize=4, capthick=1.5,
        lw=2.0, markersize=7, label="Empirical Precision (95% Block Bootstrap CI)", zorder=4,
    )
    if t3_bins[0]["empirical_precision"] is None:
        ax1.text(
            0, 1.8, "Undefined\n(0 / 0)", ha="center", va="center", fontsize=8.5, fontweight="bold",
            color="#dc2626", bbox=dict(boxstyle="round,pad=0.3", fc="#fef2f2", ec="#dc2626", lw=1.0),
        )

    praucs = [b["empirical_pr_auc"] for b in t3_bins]
    pr_err_lo = [b["empirical_pr_auc"] - b["pr_auc_ci_95"][0] for b in t3_bins]
    pr_err_hi = [b["pr_auc_ci_95"][1] - b["empirical_pr_auc"] for b in t3_bins]
    ax2.errorbar(
        x, praucs, yerr=[pr_err_lo, pr_err_hi],
        fmt="o--", color="#ea580c", ecolor="#ea580c", elinewidth=1.5, capsize=4, capthick=1.5,
        lw=2.0, markersize=7, label="Empirical PR-AUC (95% Block Bootstrap CI)", zorder=5,
    )

    ax1.set_xlabel("Observability Tier ($O$)", fontsize=11.5, fontweight="bold")
    ax1.set_ylabel("Empirical Precision & Prevalence (%)", fontsize=11.5, fontweight="bold", color="#1e3a8a")
    ax2.set_ylabel("Empirical PR-AUC", fontsize=11.5, fontweight="bold", color="#c2410c")
    ax1.set_xticks(x)
    ax1.set_xticklabels(bins, fontsize=10.5, fontweight="bold")
    hi_prec = max([t3_bins[i]["precision_ci_95"][1] * 100 for i in defined_x] + [p * 100 for p in prevs], default=12.0)
    ax1.set_ylim(0, max(16.0, hi_prec * 1.28))
    ax2.set_ylim(0, max(0.12, max([b["pr_auc_ci_95"][1] for b in t3_bins]) * 1.35))
    ax1.tick_params(axis="y", labelcolor="#1e3a8a", labelsize=10.0)
    ax2.tick_params(axis="y", labelcolor="#c2410c", labelsize=10.0)
    ax1.grid(True, linestyle="--", alpha=0.4)

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left", fontsize=9.8, framealpha=0.94)

    plt.tight_layout()
    save_all(fig, "figure_4_observability_calibration.png", out_dirs, dpi=600)
    plt.close(fig)
    print("Generated Figure 4: figure_4_observability_calibration.png (no embedded title)")


def generate_figure_5(out_dirs: list[Path]) -> None:
    """Dynamically compute Risk-Coverage curves across CEMS-AOI-validated held-out pixels using unified AP."""
    cfg_op, raw_cfg, _ = load_operative_flood_config()
    det_th = float(cfg_op.default_detection_threshold)
    obs_th = float(raw_cfg["observability"]["resolvable_threshold_O"])
    acts = ["EMSR348", "EMSR468", "EMSR517", "EMSR464", "EMSR357", "EMSR445", "EMSR567", "EMSR286"]
    rasters = {a: np.load(BENCHMARK_DIR / f"{a}.npz") for a in acts}
    rv_map = {
        a: (rasters[a]["ref_valid_mask"] > 0).ravel() if "ref_valid_mask" in rasters[a] else np.ones(rasters[a]["ref_mask"].size, dtype=bool)
        for a in acts
    }
    total_px = sum(int(rv_map[a].sum()) for a in acts)
    unconstrained_fp = sum(
        int(((rasters[a]["candidate_score"].ravel() >= det_th) & (rasters[a]["ref_mask"].ravel() == 0) & rv_map[a]).sum())
        for a in acts
    )

    taus = [0.90, 0.85, 0.82, 0.80, 0.75, obs_th, 0.42, 0.35, 0.25, 0.15, 0.00]
    covs, macro_prs, pooled_prs, fp_reds, fp_counts = [], [], [], [], []

    for tau in taus:
        retained = 0
        fp_sum = 0
        ev_prs = []
        p_refs, p_preds, p_ws = [], [], []
        for a in acts:
            d = rasters[a]
            m = rv_map[a] & (d["obs_full"].ravel() >= tau)
            ref = d["ref_mask"].ravel()[m]
            pred = d["candidate_score"].ravel()[m]
            w = d["eval_weight"].ravel()[m] if "eval_weight" in d else np.ones(ref.size, dtype=np.float32)
            retained += int(m.sum())
            fp_sum += int(((pred >= det_th) & (ref == 0)).sum())
            ev_prs.append(compute_exact_average_precision(ref, pred, sample_weight=w) if ref.sum() > 0 else 0.0)
            p_refs.append(ref)
            p_preds.append(pred)
            p_ws.append(w)

        covs.append(retained / total_px * 100.0)
        macro_prs.append(float(np.mean(ev_prs)))
        pooled_prs.append(compute_exact_average_precision(np.concatenate(p_refs), np.concatenate(p_preds), sample_weight=np.concatenate(p_ws)))
        fp_counts.append(fp_sum)
        fp_reds.append((unconstrained_fp - fp_sum) / unconstrained_fp * 100.0 if unconstrained_fp > 0 else 0.0)

    op_idx = taus.index(obs_th)
    op_cov = covs[op_idx]
    op_mpr = macro_prs[op_idx]
    op_ppr = pooled_prs[op_idx]
    op_fp = fp_counts[op_idx]
    op_fpr = fp_reds[op_idx]
    gain_pct = (op_mpr - macro_prs[-1]) / macro_prs[-1] * 100.0 if macro_prs[-1] > 0 else 0.0

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 5.3), dpi=300)

    ax1.plot(covs, macro_prs, "o-", color="#1e3a8a", lw=2.3, markersize=5.5, label="Macro PR-AUC (8 Events)")
    ax1.plot(covs, pooled_prs, "s--", color="#0284c7", lw=2.0, markersize=5.0, label="Pooled PR-AUC (Concatenated Pixels)")
    ax1.axvline(op_cov, color="#dc2626", linestyle="--", lw=1.6, label=f"Operating Point ($O \\geq 0.50$, Cov = {op_cov:.2f}%)")
    ax1.scatter([op_cov], [op_mpr], color="#dc2626", s=95, zorder=5)
    y_max_pr = max(max(macro_prs), max(pooled_prs))
    ax1.set_ylim(0.0, y_max_pr * 1.28)
    ax1.annotate(
        f"Operating Point:\nCoverage = {op_cov:.2f}%\nMacro PR-AUC = {op_mpr:.5f} ({gain_pct:+.1f}%)\nPooled PR-AUC = {op_ppr:.5f}",
        xy=(op_cov, op_mpr), xytext=(min(op_cov + 12, 68), y_max_pr * 0.96),
        arrowprops=dict(facecolor="#dc2626", shrink=0.06, width=1.2, headwidth=6),
        fontsize=9.2, fontweight="bold", bbox=dict(boxstyle="round,pad=0.35", fc="#fef2f2", ec="#dc2626", lw=1.1),
    )
    ax1.set_xlabel("Domain Coverage Fraction (%)", fontsize=11.5, fontweight="bold")
    ax1.set_ylabel("PR-AUC", fontsize=11.5, fontweight="bold")
    ax1.set_title("(a) Macro & Pooled PR-AUC vs Domain Coverage", fontsize=11.5, fontweight="bold")
    ax1.tick_params(labelsize=10.0)
    ax1.grid(True, linestyle="--", alpha=0.5)
    ax1.legend(loc="center right", bbox_to_anchor=(0.985, 0.44), fontsize=9.0, framealpha=0.95)

    ax2.plot(covs, fp_reds, "s-", color="#16a34a", lw=2.3, markersize=5.5, label="Empirical FP Area Reduction (%)")
    ax2.axvline(op_cov, color="#dc2626", linestyle="--", lw=1.6, label=f"Operating Point ($O \\geq 0.50$, Cov = {op_cov:.2f}%)")
    ax2.scatter([op_cov], [op_fpr], color="#dc2626", s=95, zorder=5)
    ax2.annotate(
        f"Operating Point:\nFP Reduction = {op_fpr:.1f}%\n({unconstrained_fp:,} to {op_fp:,} px)",
        xy=(op_cov, op_fpr), xytext=(min(op_cov + 10, 66), max(12.0, op_fpr * 0.65)),
        arrowprops=dict(facecolor="#dc2626", shrink=0.06, width=1.2, headwidth=6),
        fontsize=9.2, fontweight="bold", bbox=dict(boxstyle="round,pad=0.35", fc="#f0fdf4", ec="#16a34a", lw=1.1),
    )
    ax2.set_xlabel("Domain Coverage Fraction (%)", fontsize=11.5, fontweight="bold")
    ax2.set_ylabel("False Positive Area Reduction (%)", fontsize=11.5, fontweight="bold")
    ax2.set_title("(b) False Positive Suppression vs Coverage", fontsize=11.5, fontweight="bold")
    ax2.tick_params(labelsize=10.0)
    ax2.grid(True, linestyle="--", alpha=0.5)
    ax2.legend(loc="upper right", fontsize=9.2)

    plt.tight_layout()
    save_all(fig, "figure_5_risk_coverage_curves.png", out_dirs, dpi=600)
    save_all(fig, "figure_4_risk_coverage_curves.png", out_dirs, dpi=600)
    plt.close(fig)
    print("Generated Figure 5: figure_5_risk_coverage_curves.png")


def generate_figure_6(out_dirs: list[Path]) -> None:
    """Dynamically plot Table 5 Chronological Cohort Comparison & Table 4C LOCO Ablation from JSON."""
    summary_json = json.loads((RESULTS_DIR / "held_out_evaluation_summary.json").read_text(encoding="utf-8"))
    ablation_json = json.loads((RESULTS_DIR / "ablation_results.json").read_text(encoding="utf-8"))["configurations"]

    t5 = summary_json["table_5_temporal_generalization"]
    mod = t5["modern_era_2020_2022"]
    hist = t5["historical_era_2018_2019"]
    macro_base = summary_json["macro_metrics"]["full_domain_macro_pr_auc"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.0, 6.0), dpi=300)

    eras = ["Modern Campaign (2020–2022)\n(N = 5 Held-Out Events)", "Historical Campaign (2018–2019)\n(N = 3 Held-Out Events)"]
    full_domain = [mod["full_pr_auc"], hist["full_pr_auc"]]
    resolvable = [mod["res_pr_auc"], hist["res_pr_auc"]]
    full_pool_prev = [mod["full_pool_prev"], hist["full_pool_prev"]]
    sr_mac_full = [mod["full_macro_sr"], hist["full_macro_sr"]]
    sr_mac_res = [mod["res_macro_sr"], hist["res_macro_sr"]]
    sr_pool_full = [mod["full_pool_sr"], hist["full_pool_sr"]]
    sr_pool_res = [mod["res_pool_sr"], hist["res_pool_sr"]]

    x = np.arange(len(eras))
    width = 0.30
    ax1.bar(x - width / 2, full_domain, width, label="Full Domain (Unconstrained)", color="#94a3b8", edgecolor="black", lw=1.1)
    ax1.bar(x + width / 2, resolvable, width, label="Resolvable Domain ($O \\geq 0.50$)", color="#2563eb", edgecolor="black", lw=1.1)

    cov_pct = summary_json["reconciled_confusion_matrix"]["resolvable"]["pixel_coverage_pct"]
    ax1.set_ylabel("Macro PR-AUC", fontsize=11.5, fontweight="bold")
    ax1.set_title("(a) Chronological Cohort Comparison (Table 5)", fontsize=11.5, fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels(eras, fontsize=10.5, fontweight="bold")
    ax1.tick_params(axis="y", labelsize=10.0)
    max_t5 = max(full_domain + resolvable + full_pool_prev)
    ax1.set_ylim(0, max_t5 * 1.40)
    ax1.grid(True, linestyle="--", alpha=0.4, axis="y")

    for idx, p_base in enumerate(full_pool_prev):
        ax1.plot([x[idx] - width * 1.1, x[idx] - width * 0.1], [p_base, p_base], color="#dc2626", linestyle=":", lw=1.5)
        ax1.text(x[idx] - width * 0.6, p_base + max_t5 * 0.015, f"$\\pi_{{\\mathrm{{pool}}}}={p_base*100:.2f}\\%$", color="#b91c1c", fontsize=8.8, ha="center", fontweight="bold")

        ax1.text(
            x[idx] - width / 2, full_domain[idx] + max_t5 * 0.018,
            f"{full_domain[idx]:.4f}\n$SR_m$={sr_mac_full[idx]:.2f}x\n$SR_p$={sr_pool_full[idx]:.2f}x",
            ha="center", va="bottom", fontsize=8.5,
        )
        gain = ((resolvable[idx] - full_domain[idx]) / full_domain[idx]) * 100.0
        ax1.text(
            x[idx] + width / 2, resolvable[idx] + max_t5 * 0.018,
            f"{resolvable[idx]:.4f} ({gain:+.1f}%)\n$SR_m$={sr_mac_res[idx]:.2f}x\n$SR_p$={sr_pool_res[idx]:.2f}x",
            ha="center", va="bottom", fontsize=8.5, fontweight="bold", color="#1d4ed8",
        )

    ax1.legend(loc="upper left", fontsize=9.8)

    loco_order = [
        ("O_random", "Random\nRetention"),
        ("O_no_slope", "Ablate Slope\n($O_{\\mathrm{no-slope}}$)"),
        ("O_no_geom", "Ablate Geom.\n($O_{\\mathrm{no-geom}}$)"),
        ("O_no_validity", "Ablate Valid.\n($O_{\\mathrm{no-valid}}$)"),
        ("O_no_water", "Ablate Water\n($O_{\\mathrm{no-water}}$)"),
        ("O_no_scale", "Ablate Scale\n($O_{\\mathrm{no-scale}}$)"),
        ("O_full", "Full Engine\n($O_{\\mathrm{full}} \\geq 0.50$)"),
    ]
    modes = [label for _, label in loco_order]
    scores = [ablation_json[key]["macro_pr_auc"] for key, _ in loco_order]
    bar_cols = ["#94a3b8", "#7dd3fc", "#38bdf8", "#0ea5e9", "#0284c7", "#0369a1", "#1e3a8a"]

    bars = ax2.bar(range(len(modes)), scores, color=bar_cols, width=0.58, edgecolor="black", linewidth=1.1)
    ax2.axhline(macro_base, color="#dc2626", linestyle="--", lw=1.4, label=f"Unconstrained Candidate Baseline ({macro_base:.4f})")
    ax2.set_ylabel(f"Macro PR-AUC at {cov_pct:.2f}% Coverage", fontsize=11.5, fontweight="bold")
    ax2.set_title(f"(b) LOCO Ablation at {cov_pct:.2f}% Coverage (Table 4C)", fontsize=11.5, fontweight="bold")
    ax2.set_xticks(range(len(modes)))
    ax2.set_xticklabels(modes, rotation=24, ha="right", fontsize=10.2, fontweight="bold")
    ax2.tick_params(axis="y", labelsize=10.0)
    max_loco = max(scores + [macro_base])
    ax2.set_ylim(0, max_loco * 1.34)
    ax2.grid(True, linestyle="--", alpha=0.4, axis="y")
    ax2.legend(loc="upper left", fontsize=9.8)

    for bar in bars:
        yval = bar.get_height()
        delta = yval - macro_base
        ax2.text(
            bar.get_x() + bar.get_width() / 2.0, yval + max_loco * 0.015,
            f"{yval:.4f}\n({delta:+.4f})", ha="center", va="bottom", fontsize=8.6, fontweight="bold",
        )

    plt.tight_layout()
    save_all(fig, "figure_6_temporal_shift_and_ablation.png", out_dirs)
    plt.close(fig)
    print("Generated Figure 6: figure_6_temporal_shift_and_ablation.png")


def generate_figure_1(out_dirs: list[Path]) -> None:
    """Generate clean high-DPI + vector SVG Figure 1 architecture diagram (no embedded title)."""
    fig, ax = plt.subplots(figsize=(14.0, 6.9), dpi=300)
    ax.set_xlim(0.0, 14.0)
    ax.set_ylim(0.25, 7.15)
    ax.axis("off")

    def draw_box(x, y, w, h, fc, ec, title_color, title, lines):
        box = FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.12,rounding_size=0.18",
            facecolor=fc, edgecolor=ec, linewidth=2.2, zorder=2,
        )
        ax.add_patch(box)
        ax.text(
            x + w / 2.0, y + h - 0.30, title,
            ha="center", va="top", fontsize=12.2, fontweight="bold", color=title_color, zorder=3,
        )
        ax.text(
            x + w / 2.0, y + (h - 0.62) / 2.0, "\n".join(lines),
            ha="center", va="center", fontsize=11.2, linespacing=1.45, color="#1e293b", zorder=3,
        )

    # Column 1: Inputs (x = 0.30..4.05)
    draw_box(
        0.30, 4.05, 3.75, 2.85, "#eff6ff", "#2563eb", "#1e3a8a",
        "1. Satellite Observations (10 m UTM)",
        [
            "• Sentinel-1 RTC (VV + VH, same orbit/pass)",
            "• Causal Sentinel-2 L2A (0–8 d, SCL {4,5,6})",
            "• CEMS Assessed Domain:",
            "  $M_{\\mathrm{AOI}} \\cap M_{\\mathrm{ImageFootprint}} \\cap (\\neg M_{\\mathrm{NotAnalysed}})$",
        ],
    )
    draw_box(
        0.30, 0.60, 3.75, 2.95, "#f8fafc", "#475569", "#334155",
        "2. Physical, Hydro & Meteo Priors",
        [
            "• Copernicus GLO-30 DEM (10 m slope $\\theta$,",
            "  50 m $\\times$ 50 m relief roughness $\\Delta h_{50\\mathrm{m}}$)",
            "• JRC Surface Water (38-yr $f_{\\mathrm{perm}}$)",
            "• Open-Meteo ERA5 (centroid 72 h $P_{72\\mathrm{h}}$,",
            "  $Z_{\\mathrm{rain}}$ vs. daily-aligned 1991–2020)",
        ],
    )

    # Column 2: Dual Branches (x = 4.90..9.20)
    draw_box(
        4.90, 4.05, 4.30, 2.85, "#ecfdf5", "#059669", "#065f46",
        "3. Gated Evidence Fusion ($S_{\\mathrm{cand}}$)",
        [
            "$S_{\\mathrm{water}}$ = weighted SAR + optical fusion",
            "$M_{\\mathrm{nov}} = \\mathrm{clip}(1 - f_{\\mathrm{perm}} / f_{\\mathrm{max}}, 0, 1)$",
            "$M_{\\mathrm{terr}}$ = linear ramp ($\\theta_{\\mathrm{flat}} \\to \\theta_{\\mathrm{cut}}$)",
            "$M_{\\mathrm{rain}} = 0.70 + 0.30\\,S_{\\mathrm{rain}}$ (tile scalar)",
            "Router: classify_biophysical_regime()",
            "$S_{\\mathrm{cand}} = S_{\\mathrm{water}} \\cdot M_{\\mathrm{nov}} \\cdot M_{\\mathrm{terr}} \\cdot M_{\\mathrm{rain}}$",
        ],
    )
    draw_box(
        4.90, 0.60, 4.30, 2.95, "#fffbeb", "#d97706", "#92400e",
        "4. Continuous Observability ($O$)",
        [
            "$D_{\\mathrm{valid}} = (D_{\\mathrm{SAR}} \\vee D_{\\mathrm{opt}}) \\wedge D_{\\mathrm{DEM}} \\in \\{0, 1\\}$",
            "$T_{\\mathrm{terr}} = \\mathrm{clip}(1 - \\theta / 15^\\circ, 0, 1)$",
            "$G_{\\mathrm{geom}} = \\mathrm{clip}(1 - \\Delta h_{50\\mathrm{m}} / 150\\ \\mathrm{m}, 0, 1)$",
            "$W_{\\mathrm{water}} \\in \\{0.35, 1.0\\}$ (intertidal flats)",
            "$S_{\\mathrm{scale}} = \\mathrm{clip}(d_{\\mathrm{valley}} / 20\\ \\mathrm{m}, 0.50, 1.0)$",
            "$O = S_{\\mathrm{scale}} \\cdot W_{\\mathrm{water}} \\cdot G_{\\mathrm{geom}} \\cdot T_{\\mathrm{terr}} \\cdot D_{\\mathrm{valid}}$",
        ],
    )

    # Column 3: Decision Contract (x = 9.95..13.70)
    draw_box(
        9.95, 1.95, 3.75, 3.60, "#f5f3ff", "#7c3aed", "#4c1d95",
        "5. Tri-State Decision Contract",
        [
            "Operating Cutoffs: $O \\geq 0.50$, $T_{\\mathrm{det}} = 0.20$",
            "",
            "• FLOOD:  $O \\geq 0.50 \\wedge S \\geq 0.20$",
            "  (2×2 opening → discrete FLOOD)",
            "• NO_FLOOD:  $O \\geq 0.50 \\wedge S < 0.20$",
            "• UNRESOLVED:  $O < 0.50$",
            "  (Sensor blind spot; zero flood claim)",
        ],
    )

    arrow_kw = dict(arrowstyle="-|>,head_length=0.65,head_width=0.40", lw=2.5, zorder=10, mutation_scale=12)
    ax.add_patch(FancyArrowPatch((4.19, 5.45), (4.76, 5.45), color="#1d4ed8", **arrow_kw))
    ax.add_patch(FancyArrowPatch((4.19, 2.05), (4.76, 2.05), color="#334155", **arrow_kw))
    ax.add_patch(FancyArrowPatch((4.19, 4.75), (4.76, 2.85), connectionstyle="arc3,rad=0.10", color="#1d4ed8", **arrow_kw))
    ax.add_patch(FancyArrowPatch((4.19, 2.85), (4.76, 4.75), connectionstyle="arc3,rad=-0.10", color="#334155", **arrow_kw))
    ax.add_patch(FancyArrowPatch((9.34, 5.20), (9.81, 4.20), color="#047857", **arrow_kw))
    ax.add_patch(FancyArrowPatch((9.34, 2.25), (9.81, 3.30), color="#b45309", **arrow_kw))

    plt.tight_layout()
    for d in out_dirs:
        d.mkdir(parents=True, exist_ok=True)
        fig.savefig(d / "figure_1_architecture.png", dpi=600, bbox_inches="tight")
        fig.savefig(d / "figure_1_architecture.svg", bbox_inches="tight")
    plt.close(fig)
    print("Generated Figure 1: figure_1_architecture.png (600 DPI) + .svg (no embedded title)")


def generate_figure_2(out_dirs: list[Path]) -> None:
    """Generate clean global study-site distribution map from bundled Natural Earth vectors & extraction manifest."""
    ne_path = ROOT / "data" / "basemaps" / "ne_110m.geojson"
    manifest_json = json.loads((RESULTS_DIR / "real_eo_extraction_manifest.json").read_text(encoding="utf-8"))
    from matplotlib.collections import PatchCollection
    from matplotlib.patches import Polygon as MplPolygon

    fig, ax = plt.subplots(figsize=(13.5, 6.6), dpi=300)
    ax.set_facecolor("#f0f7ff")

    if ne_path.exists():
        world = json.loads(ne_path.read_text(encoding="utf-8"))
        patches = []
        for feat in world.get("features", []):
            geom = feat.get("geometry") or {}
            gtype = geom.get("type")
            coords = geom.get("coordinates") or []
            if gtype == "Polygon":
                patches.append(MplPolygon(coords[0], closed=True))
            elif gtype == "MultiPolygon":
                for poly in coords:
                    patches.append(MplPolygon(poly[0], closed=True))
        pc = PatchCollection(patches, facecolor="#e2e8f0", edgecolor="#94a3b8", linewidths=0.55, zorder=1)
        ax.add_collection(pc)

    # Non-overlapping label offsets (text_lon, text_lat, ha) tuned per continent cluster
    label_specs = {
        "EMSR286": ("EMSR286: Colombia (Cauca)", -108.0, 22.0, "left"),
        "EMSR517": ("EMSR517: Germany (Moselle)", -46.0, 58.0, "left"),
        "EMSR468": ("EMSR468: Italy (Tanaro)", -48.0, 44.0, "left"),
        "EMSR445": ("EMSR445: Ukraine (Prut)", 40.0, 58.0, "left"),
        "EMSR548": ("EMSR548: Italy (Catania)", -26.0, 27.0, "left"),
        "EMSR348": ("EMSR348: Mozambique", 46.0, -29.0, "left"),
        "EMSR629": ("EMSR629: Pakistan (Indus)", 58.0, 42.0, "center"),
        "EMSR357": ("EMSR357: India (Mahanadi)", 62.0, 2.0, "center"),
        "EMSR439": ("EMSR439: Bangladesh", 104.0, 39.0, "left"),
        "EMSR464": ("EMSR464: Vietnam (Ha Tinh)", 118.0, 20.0, "left"),
        "EMSR567": ("EMSR567: Australia (Mary)", 132.0, -37.5, "center"),
    }

    dev_plotted = False
    test_plotted = False
    for ev in manifest_json["events"]:
        act = ev["activation"]
        b = ev["bbox_wgs84"]
        lon = 0.5 * (float(b[0]) + float(b[2]))
        lat = 0.5 * (float(b[1]) + float(b[3]))
        is_dev = ev["cohort_role"] == "development"
        if is_dev:
            lbl = "Development Cohort (N = 3; Calibration Only)" if not dev_plotted else None
            dev_plotted = True
            ax.scatter([lon], [lat], s=140, marker="s", facecolor="#ea580c", edgecolor="#0f172a", linewidth=1.3, zorder=5, label=lbl)
            ec_col = "#c2410c"
        else:
            lbl = "Held-Out Validation Pool (N = 8; Zero-Shot Evaluation)" if not test_plotted else None
            test_plotted = True
            ax.scatter([lon], [lat], s=140, marker="o", facecolor="#0d9488", edgecolor="#0f172a", linewidth=1.3, zorder=5, label=lbl)
            ec_col = "#0f766e"

        text, tx, ty, ha = label_specs[act]
        ax.annotate(
            text, xy=(lon, lat), xytext=(tx, ty), ha=ha, va="center",
            fontsize=9.3, fontweight="bold", color="#0f172a",
            bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=ec_col, lw=1.0, alpha=0.94),
            arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.25", color="#334155", lw=1.1, connectionstyle="arc3,rad=0.08", shrinkA=2, shrinkB=5),
            zorder=6,
        )

    ax.set_xlim(-115, 172)
    ax.set_ylim(-44, 66)
    ax.set_xticks([-90, -60, -30, 0, 30, 60, 90, 120, 150])
    ax.set_yticks([-30, -15, 0, 15, 30, 45, 60])
    ax.tick_params(labelsize=10.0)
    ax.set_xlabel("Longitude (°E)", fontsize=11.5, fontweight="bold")
    ax.set_ylabel("Latitude (°N)", fontsize=11.5, fontweight="bold")
    ax.grid(True, linestyle="--", alpha=0.45, color="#94a3b8", zorder=0)
    ax.legend(loc="lower left", fontsize=10.0, framealpha=0.96, edgecolor="#64748b")

    plt.tight_layout()
    save_all(fig, "figure_2_global_study_sites.png", out_dirs)
    plt.close(fig)
    print("Generated Figure 2: figure_2_global_study_sites.png (no embedded title, clear labels)")


def main() -> None:
    parser = argparse.ArgumentParser(description="Regenerate reconciled PAGEOPH Figures 1-6 and Supplementary Figures.")
    parser.add_argument("--out-dir", type=Path, default=ROOT / "docs" / "figures", help="Primary figure output directory.")
    parser.add_argument("--extra-out-dir", type=Path, default=None, help="Optional secondary figure output directory.")
    args = parser.parse_args()

    out_dirs = [args.out_dir] + ([args.extra_out_dir] if args.extra_out_dir is not None else [])
    generate_figure_1(out_dirs)
    generate_figure_2(out_dirs)
    generate_spatial_figures(out_dirs)
    generate_figure_4(out_dirs)
    generate_figure_5(out_dirs)
    generate_figure_6(out_dirs)


if __name__ == "__main__":
    main()
