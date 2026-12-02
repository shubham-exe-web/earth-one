#!/usr/bin/env python3
"""Compute pre-adjudication inter-annotator agreement across frozen annotator_1 & annotator_2 masks.

Implements the exact protocol in `reference_masks/README.md`:
  - Evaluates strictly on pixels where both annotators assigned {0, 1} (excluding 255 NoData).
  - Confusion matrix orientation: Rows = Annotator 1, Columns = Annotator 2, ordered [Flood, Non-flood].
  - Reports Cohen's kappa, P_flood = 2a / (2a + b + c), and P_non-flood = 2d / (2d + b + c),
    returning None (NA) whenever a denominator is zero.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
REF_DIR = ROOT / "data" / "multiepoch_flood" / "pakistan_indus_2022" / "reference_masks"


def compute_pair_agreement(m1: np.ndarray, m2: np.ndarray) -> dict:
    if m1.shape != m2.shape:
        raise ValueError(f"Mask shape mismatch: {m1.shape} vs {m2.shape}")
    common = np.isin(m1, [0, 1]) & np.isin(m2, [0, 1])
    n = int(common.sum())
    if n == 0:
        return {"common_observable_pixels": 0, "a": 0, "b": 0, "c": 0, "d": 0,
                "cohens_kappa": None, "p_flood": None, "p_non_flood": None}

    a1, a2 = m1[common] == 1, m2[common] == 1
    a = int(np.sum(a1 & a2))
    b = int(np.sum(a1 & ~a2))
    c = int(np.sum(~a1 & a2))
    d = int(np.sum(~a1 & ~a2))

    po = (a + d) / n
    pe = ((a + b) * (a + c) + (c + d) * (b + d)) / (n * n)
    kappa = (po - pe) / (1.0 - pe) if (1.0 - pe) > 0 else None
    p_flood = (2.0 * a) / (2 * a + b + c) if (2 * a + b + c) > 0 else None
    p_non = (2.0 * d) / (2 * d + b + c) if (2 * d + b + c) > 0 else None
    return {
        "common_observable_pixels": n,
        "a": a, "b": b, "c": c, "d": d,
        "cohens_kappa": round(float(kappa), 6) if kappa is not None else None,
        "p_flood": round(float(p_flood), 6) if p_flood is not None else None,
        "p_non_flood": round(float(p_non), 6) if p_non is not None else None,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref-dir", type=Path, default=REF_DIR)
    ap.add_argument("--dates", nargs="+", default=["2022-08-18", "2022-08-30", "2022-09-11", "2022-09-23"])
    args = ap.parse_args()

    rows = []
    for d in args.dates:
        p1 = args.ref_dir / "annotator_1" / d / "reference_mask.npz"
        p2 = args.ref_dir / "annotator_2" / d / "reference_mask.npz"
        if not (p1.exists() and p2.exists()):
            rows.append({"date": d, "status": "PENDING_ANNOTATOR_MASKS", "common_observable_pixels": 0,
                         "a": "NA", "b": "NA", "c": "NA", "d": "NA",
                         "cohens_kappa": "NA", "p_flood": "NA", "p_non_flood": "NA"})
            continue
        m1 = np.load(p1)["ref_mask"]
        m2 = np.load(p2)["ref_mask"]
        res = compute_pair_agreement(m1, m2)
        rows.append({"date": d, "status": "COMPUTED", **{k: ("NA" if v is None else v) for k, v in res.items()}})

    out_csv = args.ref_dir / "inter_annotator_agreement.csv"
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote {out_csv} ({len(rows)} epochs)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
