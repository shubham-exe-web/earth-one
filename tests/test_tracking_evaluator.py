import csv
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np
from shapely.geometry import box, mapping


def _load_eval():
    spec = importlib.util.spec_from_file_location(
        "evaluate_track_accuracy",
        Path(__file__).resolve().parent.parent / "scripts" / "evaluate_track_accuracy.py",
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_evaluator_end_to_end_with_synthetic_reference(tmp_path):
    ev = _load_eval()
    dates = ["2022-08-18", "2022-08-30", "2022-09-11"]
    pred_dir = tmp_path / "predictions"
    ref_dir = tmp_path / "reference_masks"
    out_dir = tmp_path / "results"
    out_dir.mkdir(parents=True)

    # Write grid.json + 3 synthetic prediction/reference pairs (100x100 at 10 m)
    (tmp_path / "grid.json").write_text(json.dumps({
        "crs": "EPSG:32642", "bounds_m": [0.0, 0.0, 1000.0, 1000.0], "size": 100, "res_m": 10.0,
    }))
    feats = []
    for idx, d in enumerate(dates):
        (pred_dir / d).mkdir(parents=True)
        (ref_dir / d).mkdir(parents=True)
        tri = np.zeros((100, 100), dtype=np.uint8)
        ref = np.zeros((100, 100), dtype=np.uint8)
        # Flood box grows then recedes; mark top strip 255 NoData in ref
        x1 = 30 if idx == 1 else 20
        tri[10:30, 10:x1] = 1
        ref[10:30, 10:x1] = 1
        ref[0:5, :] = 255
        np.savez_compressed(pred_dir / d / "prediction.npz", tri_state=tri, pixel_resolution_m=np.array(10.0))
        np.savez_compressed(ref_dir / d / "reference_mask.npz", ref_mask=ref, crs=np.array("EPSG:32642"))
        geom = mapping(box(100.0, 700.0, x1 * 10.0, 900.0))
        feats.append({"type": "Feature", "geometry": geom, "properties": {"date": d, "track_id": "EO2-000001", "polygon_id": f"{d}:1"}})

    pred_gj = out_dir / "prediction_tracks.geojson"
    pred_gj.write_text(json.dumps({"type": "FeatureCollection", "features": feats}))
    prov = {
        "epochs": [{"date": d, "crs": "EPSG:32642"} for d in dates],
        "outputs_sha256": {"prediction_tracks.geojson": hashlib.sha256(pred_gj.read_bytes()).hexdigest()},
    }
    prov_path = out_dir / "provenance_manifest.json"
    prov_path.write_text(json.dumps(prov))

    res = ev.evaluate_against_reference(prov_path, pred_gj, pred_dir, ref_dir, out_dir)
    assert res["status"] == "EVALUATED"
    s = res["summary"]
    assert s["track_precision"] == 1.0
    assert s["track_recall"] == 1.0
    assert s["idf1"] == 1.0
    assert s["id_switches"] == 0
    assert s["area_mae_ha"] == 0.0
    assert s["onset_date_error_days"] == 0
    assert s["peak_date_error_days"] == 0
    rows = list(csv.DictReader(open(out_dir / "tracking_metrics.csv")))
    assert any(r["metric"] == "idf1" and r["status"] == "EVALUATED" for r in rows)
