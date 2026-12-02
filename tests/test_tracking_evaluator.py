import csv
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np
import pytest
from shapely.geometry import box, mapping


def _load_eval():
    spec = importlib.util.spec_from_file_location(
        "evaluate_track_accuracy",
        Path(__file__).resolve().parent.parent / "scripts" / "evaluate_track_accuracy.py",
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _setup_fixture(tmp_path, *, include_lineage=True, shift_ref_bounds=0.0, pred_nodata_on_flood=False):
    dates = ["2022-08-18", "2022-08-30", "2022-09-11"]
    pred_dir = tmp_path / "predictions"
    ref_dir = tmp_path / "reference_masks"
    out_dir = tmp_path / "results"
    out_dir.mkdir(parents=True)

    grid_path = tmp_path / "grid.json"
    grid_path.write_text(json.dumps({
        "crs": "EPSG:32642", "bounds_m": [0.0, 0.0, 1000.0, 1000.0], "size": 100, "res_m": 10.0,
    }))
    feats = []
    ref_hist = []
    for idx, d in enumerate(dates):
        (pred_dir / d).mkdir(parents=True)
        (ref_dir / d).mkdir(parents=True)
        tri = np.zeros((100, 100), dtype=np.uint8)
        pvalid = np.ones((100, 100), dtype=np.uint8)
        ref = np.zeros((100, 100), dtype=np.uint8)
        x1 = 30 if idx == 1 else 20
        tri[10:30, 10:x1] = 1
        ref[10:30, 10:x1] = 1
        ref[0:5, :] = 255  # reference NoData outside flood
        if pred_nodata_on_flood:
            # Half of the reference flood is UNRESOLVED (tri == 2) in prediction!
            tri[10:20, 10:x1] = 2
            pvalid[10:20, 10:x1] = 0

        np.savez_compressed(pred_dir / d / "prediction.npz", tri_state=tri, valid_mask=pvalid, pixel_resolution_m=np.array(10.0))
        np.savez_compressed(
            ref_dir / d / "reference_mask.npz",
            ref_mask=ref,
            crs=np.array("EPSG:32642"),
            utm_bounds_m=np.array([0.0 + shift_ref_bounds, 0.0, 1000.0 + shift_ref_bounds, 1000.0]),
            pixel_resolution_m=np.array(10.0),
        )
        geom = mapping(box(100.0, 700.0, x1 * 10.0, 900.0))
        feats.append({"type": "Feature", "geometry": geom, "properties": {"date": d, "track_id": "EO2-000001", "polygon_id": f"{d}:1"}})
        if include_lineage:
            (ref_dir / d / "reference_objects.geojson").write_text(json.dumps({
                "type": "FeatureCollection",
                "crs": {"type": "name", "properties": {"name": "EPSG:32642"}},
                "features": [{"type": "Feature", "geometry": geom, "properties": {"object_id": f"R-{d}-1"}}],
            }))
            ref_hist.append({"date": d, "polygon_id": f"R-{d}-1"})

    if include_lineage:
        (ref_dir / "reference_lineage.json").write_text(json.dumps({"tracks": {"REF-1": {"history": ref_hist}}}))

    pred_gj = out_dir / "prediction_tracks.geojson"
    pred_gj.write_text(json.dumps({"type": "FeatureCollection", "features": feats}))
    prov = {
        "epochs": [{"date": d, "crs": "EPSG:32642"} for d in dates],
        "outputs_sha256": {"prediction_tracks.geojson": hashlib.sha256(pred_gj.read_bytes()).hexdigest()},
    }
    prov_path = out_dir / "provenance_manifest.json"
    prov_path.write_text(json.dumps(prov))
    return prov_path, pred_gj, pred_dir, ref_dir, out_dir, grid_path


def test_evaluator_with_independent_lineage(tmp_path):
    ev = _load_eval()
    args = _setup_fixture(tmp_path, include_lineage=True)
    res = ev.evaluate_against_reference(*args)
    assert res["status"] == "EVALUATED"
    s = res["summary"]
    assert s["track_precision"] == 1.0 and s["track_recall"] == 1.0 and s["idf1"] == 1.0
    assert s["id_switches"] == 0 and s["joint_valid_area_mae_ha"] == 0.0
    assert s["first_observed_epoch_diff_days"] == 0 and s["last_observed_epoch_diff_days"] == 0


def test_evaluator_missing_lineage_keeps_identity_metrics_na(tmp_path):
    ev = _load_eval()
    args = _setup_fixture(tmp_path, include_lineage=False)
    res = ev.evaluate_against_reference(*args)
    assert res["status"] == "PARTIAL_PIXEL_AND_PER_EPOCH_ONLY"
    assert res["summary"]["idf1"] is None
    assert res["summary"]["track_precision"] is None
    rows = {r["metric"]: r for r in csv.DictReader(open(args[4] / "tracking_metrics.csv"))}
    assert rows["idf1"]["value"] == "NA"
    assert rows["idf1"]["status"] == "NOT_EVALUATED_MISSING_INDEPENDENT_LINEAGE"
    assert res["per_epoch"][0]["matched_objects"] == 1


def test_evaluator_rejects_shifted_reference_grid(tmp_path):
    ev = _load_eval()
    args = _setup_fixture(tmp_path, shift_ref_bounds=10.0)
    with pytest.raises(ValueError, match="utm_bounds_m"):
        ev.evaluate_against_reference(*args)


def test_evaluator_excludes_prediction_nodata_from_false_negatives(tmp_path):
    ev = _load_eval()
    args = _setup_fixture(tmp_path, include_lineage=True, pred_nodata_on_flood=True)
    res = ev.evaluate_against_reference(*args)
    ep0 = res["per_epoch"][0]
    # Half of 200 flood pixels are tri_state == 2 -> unobservable_ref_flood_px == 100, fn_joint_valid == 0, recall == 1.0!
    assert ep0["unobservable_ref_flood_px"] == 100
    assert ep0["fn_joint_valid"] == 0
    assert ep0["recall"] == 1.0
    assert ep0["pred_resolvable_coverage"] < 1.0


def test_evaluator_requires_temporal_overlap_for_track_recovery(tmp_path):
    """A track with only 1/3 matched epochs (0.33 < 0.50) must NOT count as recovered/correct."""
    ev = _load_eval()
    args = _setup_fixture(tmp_path, include_lineage=True)
    # Remove prediction from epochs 1 and 2 so pred track only matches 1 of 3 ref epochs
    pred_gj_path = args[1]
    gj = json.loads(pred_gj_path.read_text())
    gj["features"] = gj["features"][:1]
    pred_gj_path.write_text(json.dumps(gj))
    prov = json.loads(args[0].read_text())
    prov["outputs_sha256"]["prediction_tracks.geojson"] = hashlib.sha256(pred_gj_path.read_bytes()).hexdigest()
    args[0].write_text(json.dumps(prov))

    res = ev.evaluate_against_reference(*args, min_track_overlap_fraction=0.50)
    s = res["summary"]
    # Ref track has 3 epochs, only 1 matched (0.33 < 0.50) -> track_recall == 0.0; pred track has 1/1 -> track_precision == 1.0
    assert s["track_recall"] == 0.0
    assert s["track_precision"] == 1.0


def test_evaluator_rejects_dangling_and_duplicate_reference_lineage(tmp_path):
    ev = _load_eval()
    args = _setup_fixture(tmp_path, include_lineage=True)
    lin_path = args[3] / "reference_lineage.json"

    # 1. Dangling object_id
    bad_lin = {"tracks": {"REF-1": {"history": [{"date": "2022-08-18", "polygon_id": "NONEXISTENT"}]}}}
    lin_path.write_text(json.dumps(bad_lin))
    with pytest.raises(ValueError, match="missing object"):
        ev.evaluate_against_reference(*args)

    # 2. Duplicate (date, object_id) across two tracks
    dup_lin = {
        "tracks": {
            "REF-1": {"history": [{"date": "2022-08-18", "polygon_id": "R-2022-08-18-1"}]},
            "REF-2": {"history": [{"date": "2022-08-18", "polygon_id": "R-2022-08-18-1"}]},
        }
    }
    lin_path.write_text(json.dumps(dup_lin))
    with pytest.raises(ValueError, match="Duplicate assignment"):
        ev.evaluate_against_reference(*args)


def test_evaluator_rejects_unassigned_duplicate_id_and_bad_crs(tmp_path):
    ev = _load_eval()
    # 1. Unassigned object in reference_objects.geojson
    args = _setup_fixture(tmp_path / "unassigned", include_lineage=True)
    gj_p = args[3] / "2022-08-18" / "reference_objects.geojson"
    gj = json.loads(gj_p.read_text())
    gj["features"].append({"type": "Feature", "geometry": mapping(box(10, 10, 50, 50)), "properties": {"object_id": "ORPHAN-1"}})
    gj_p.write_text(json.dumps(gj))
    with pytest.raises(ValueError, match="Unassigned reference objects"):
        ev.evaluate_against_reference(*args)

    # 2. Duplicate object_id in GeoJSON
    args2 = _setup_fixture(tmp_path / "dupid", include_lineage=True)
    gj_p2 = args2[3] / "2022-08-18" / "reference_objects.geojson"
    gj2 = json.loads(gj_p2.read_text())
    gj2["features"].append(gj2["features"][0])
    gj_p2.write_text(json.dumps(gj2))
    with pytest.raises(ValueError, match="duplicate object_id"):
        ev.evaluate_against_reference(*args2)

    # 3. Missing / mismatched CRS on reference_objects.geojson
    args3 = _setup_fixture(tmp_path / "badcrs", include_lineage=True)
    gj_p3 = args3[3] / "2022-08-18" / "reference_objects.geojson"
    gj3 = json.loads(gj_p3.read_text())
    gj3["crs"] = {"type": "name", "properties": {"name": "EPSG:4326"}}
    gj_p3.write_text(json.dumps(gj3))
    with pytest.raises(ValueError, match="CRS"):
        ev.evaluate_against_reference(*args3)


def test_evaluator_rejects_invalid_edge_type_and_temporal_order(tmp_path):
    ev = _load_eval()
    args = _setup_fixture(tmp_path, include_lineage=True)
    lin_path = args[3] / "reference_lineage.json"
    lin = json.loads(lin_path.read_text())

    # 1. Invalid lineage edge type
    lin_bad_type = {**lin, "lineage_edges": [{"date": "2022-08-30", "type": "unknown_op", "parent": "REF-1", "child": "REF-1"}]}
    lin_path.write_text(json.dumps(lin_bad_type))
    with pytest.raises(ValueError, match="Invalid reference lineage edge type"):
        ev.evaluate_against_reference(*args)

    # 2. Self-referential split edge
    lin_self = {**lin, "lineage_edges": [{"date": "2022-08-30", "type": "split", "parent": "REF-1", "child": "REF-1"}]}
    lin_path.write_text(json.dumps(lin_self))
    with pytest.raises(ValueError, match="Self-referential"):
        ev.evaluate_against_reference(*args)

    # 3. Degenerate 1-to-1 split (parent stops, only 1 child -> < 2 branches)
    lin_deg_split = {
        "tracks": {
            "REF-1": {"history": [{"date": "2022-08-18", "polygon_id": "R-2022-08-18-1"}]},
            "REF-2": {"history": [{"date": "2022-08-30", "polygon_id": "R-2022-08-30-1"}, {"date": "2022-09-11", "polygon_id": "R-2022-09-11-1"}]},
        },
        "lineage_edges": [{"date": "2022-08-30", "type": "split", "parent": "REF-1", "child": "REF-2"}],
    }
    lin_path.write_text(json.dumps(lin_deg_split))
    with pytest.raises(ValueError, match="expected >= 2"):
        ev.evaluate_against_reference(*args)

    # 4. Invalid reappear without intervening gap
    lin_bad_reapp = {**lin, "lineage_edges": [{"date": "2022-09-11", "type": "reappear", "parent": "REF-1", "child": "REF-1"}]}
    lin_path.write_text(json.dumps(lin_bad_reapp))
    with pytest.raises(ValueError, match="intervening gap"):
        ev.evaluate_against_reference(*args)


def test_invalid_non_self_referential_event_on_first_epoch(tmp_path):
    ev = _load_eval()
    args = _setup_fixture(tmp_path, include_lineage=True)
    (args[3] / "reference_lineage.json").write_text(json.dumps({
        "tracks": {
            "REF-1": {"history": [{"date": "2022-08-18", "polygon_id": "R-2022-08-18-1"}]},
            "REF-2": {"history": [{"date": "2022-08-30", "polygon_id": "R-2022-08-30-1"}, {"date": "2022-09-11", "polygon_id": "R-2022-09-11-1"}]},
        },
        "lineage_edges": [{"date": "2022-08-18", "type": "split", "parent": "REF-1", "child": "REF-2"}],
    }))
    with pytest.raises(ValueError, match="no observation before"):
        ev.evaluate_against_reference(*args)


def _add_second_ref_obj(ref_dir, d, oid):
    gj_p = ref_dir / d / "reference_objects.geojson"
    gj = json.loads(gj_p.read_text())
    gj["features"].append({
        "type": "Feature",
        "geometry": mapping(box(400.0, 700.0, 500.0, 800.0)),
        "properties": {"object_id": oid},
    })
    gj_p.write_text(json.dumps(gj))


def test_valid_two_child_split(tmp_path):
    ev = _load_eval()
    args = _setup_fixture(tmp_path, include_lineage=True)
    _add_second_ref_obj(args[3], "2022-08-30", "R-2022-08-30-2")
    _add_second_ref_obj(args[3], "2022-09-11", "R-2022-09-11-2")
    (args[3] / "reference_lineage.json").write_text(json.dumps({
        "tracks": {
            "REF-1": {"history": [{"date": "2022-08-18", "polygon_id": "R-2022-08-18-1"}]},
            "REF-2": {"history": [{"date": "2022-08-30", "polygon_id": "R-2022-08-30-1"}, {"date": "2022-09-11", "polygon_id": "R-2022-09-11-1"}]},
            "REF-3": {"history": [{"date": "2022-08-30", "polygon_id": "R-2022-08-30-2"}, {"date": "2022-09-11", "polygon_id": "R-2022-09-11-2"}]},
        },
        "lineage_edges": [
            {"date": "2022-08-30", "type": "split", "parent": "REF-1", "child": "REF-2"},
            {"date": "2022-08-30", "type": "split", "parent": "REF-1", "child": "REF-3"},
        ],
    }))
    res = ev.evaluate_against_reference(*args)
    assert res["status"] == "EVALUATED"


def test_valid_split_with_continuing_parent(tmp_path):
    ev = _load_eval()
    args = _setup_fixture(tmp_path, include_lineage=True)
    _add_second_ref_obj(args[3], "2022-08-30", "R-2022-08-30-2")
    _add_second_ref_obj(args[3], "2022-09-11", "R-2022-09-11-2")
    (args[3] / "reference_lineage.json").write_text(json.dumps({
        "tracks": {
            "REF-1": {"history": [{"date": "2022-08-18", "polygon_id": "R-2022-08-18-1"}, {"date": "2022-08-30", "polygon_id": "R-2022-08-30-1"}, {"date": "2022-09-11", "polygon_id": "R-2022-09-11-1"}]},
            "REF-2": {"history": [{"date": "2022-08-30", "polygon_id": "R-2022-08-30-2"}, {"date": "2022-09-11", "polygon_id": "R-2022-09-11-2"}]},
        },
        "lineage_edges": [{"date": "2022-08-30", "type": "split", "parent": "REF-1", "child": "REF-2"}],
    }))
    res = ev.evaluate_against_reference(*args)
    assert res["status"] == "EVALUATED"


def test_valid_two_parent_merge(tmp_path):
    ev = _load_eval()
    args = _setup_fixture(tmp_path, include_lineage=True)
    _add_second_ref_obj(args[3], "2022-08-18", "R-2022-08-18-2")
    _add_second_ref_obj(args[3], "2022-08-30", "R-2022-08-30-2")
    (args[3] / "reference_lineage.json").write_text(json.dumps({
        "tracks": {
            "REF-1": {"history": [{"date": "2022-08-18", "polygon_id": "R-2022-08-18-1"}, {"date": "2022-08-30", "polygon_id": "R-2022-08-30-1"}]},
            "REF-2": {"history": [{"date": "2022-08-18", "polygon_id": "R-2022-08-18-2"}, {"date": "2022-08-30", "polygon_id": "R-2022-08-30-2"}]},
            "REF-3": {"history": [{"date": "2022-09-11", "polygon_id": "R-2022-09-11-1"}]},
        },
        "lineage_edges": [
            {"date": "2022-09-11", "type": "merge", "parent": "REF-1", "child": "REF-3"},
            {"date": "2022-09-11", "type": "merge", "parent": "REF-2", "child": "REF-3"},
        ],
    }))
    res = ev.evaluate_against_reference(*args)
    assert res["status"] == "EVALUATED"


def test_invalid_one_parent_merge_and_stale_child(tmp_path):
    ev = _load_eval()
    # 1. One-parent merge into brand-new child -> rejected
    args = _setup_fixture(tmp_path / "one_p", include_lineage=True)
    _add_second_ref_obj(args[3], "2022-08-18", "R-2022-08-18-2")
    (args[3] / "reference_lineage.json").write_text(json.dumps({
        "tracks": {
            "REF-1": {"history": [{"date": "2022-08-18", "polygon_id": "R-2022-08-18-1"}]},
            "REF-2": {"history": [{"date": "2022-08-18", "polygon_id": "R-2022-08-18-2"}, {"date": "2022-08-30", "polygon_id": "R-2022-08-30-1"}]},
            "REF-3": {"history": [{"date": "2022-09-11", "polygon_id": "R-2022-09-11-1"}]},
        },
        "lineage_edges": [{"date": "2022-09-11", "type": "merge", "parent": "REF-2", "child": "REF-3"}],
    }))
    with pytest.raises(ValueError, match="expected >= 2"):
        ev.evaluate_against_reference(*args)

    # 2. Merge child observed at E1, absent at E2, observed at E3 -> stale E1 must NOT count as incoming source
    args2 = _setup_fixture(tmp_path / "stale_c", include_lineage=True)
    _add_second_ref_obj(args2[3], "2022-08-18", "R-2022-08-18-2")
    (args2[3] / "reference_lineage.json").write_text(json.dumps({
        "tracks": {
            "REF-A": {"history": [{"date": "2022-08-18", "polygon_id": "R-2022-08-18-1"}, {"date": "2022-08-30", "polygon_id": "R-2022-08-30-1"}]},
            "REF-B": {"history": [{"date": "2022-08-18", "polygon_id": "R-2022-08-18-2"}, {"date": "2022-09-11", "polygon_id": "R-2022-09-11-1"}]},
        },
        "lineage_edges": [{"date": "2022-09-11", "type": "merge", "parent": "REF-A", "child": "REF-B"}],
    }))
    with pytest.raises(ValueError, match="expected >= 2"):
        ev.evaluate_against_reference(*args2)


def test_valid_reappearance_after_genuine_gap_and_gap_status(tmp_path):
    ev = _load_eval()
    # 1. observable_absence: E2 reference_mask is explicitly 0 (dry, observable) and E2 objects empty
    args = _setup_fixture(tmp_path / "obs_abs", include_lineage=True)
    np.savez_compressed(
        args[3] / "2022-08-30" / "reference_mask.npz",
        ref_mask=np.zeros((100, 100), dtype=np.uint8),
        crs=np.array("EPSG:32642"),
        utm_bounds_m=np.array([0.0, 0.0, 1000.0, 1000.0]),
        pixel_resolution_m=np.array(10.0),
    )
    gj_e2 = args[3] / "2022-08-30" / "reference_objects.geojson"
    gj = json.loads(gj_e2.read_text())
    gj["features"] = []
    gj_e2.write_text(json.dumps(gj))

    lin_p = args[3] / "reference_lineage.json"
    lin_p.write_text(json.dumps({
        "tracks": {
            "REF-1": {"history": [{"date": "2022-08-18", "polygon_id": "R-2022-08-18-1"}, {"date": "2022-09-11", "polygon_id": "R-2022-09-11-1"}]},
        },
        "lineage_edges": [{"date": "2022-09-11", "type": "reappear", "parent": "REF-1", "child": "REF-1", "gap_status": "observable_absence"}],
    }))
    assert ev.evaluate_against_reference(*args)["status"] == "EVALUATED"

    # 2. unobservable: E2 reference_mask is explicitly 255 (NoData/cloud) and E2 objects empty
    args_unobs = _setup_fixture(tmp_path / "unobs", include_lineage=True)
    np.savez_compressed(
        args_unobs[3] / "2022-08-30" / "reference_mask.npz",
        ref_mask=np.full((100, 100), 255, dtype=np.uint8),
        crs=np.array("EPSG:32642"),
        utm_bounds_m=np.array([0.0, 0.0, 1000.0, 1000.0]),
        pixel_resolution_m=np.array(10.0),
    )
    gj_u2 = args_unobs[3] / "2022-08-30" / "reference_objects.geojson"
    gj_u = json.loads(gj_u2.read_text())
    gj_u["features"] = []
    gj_u2.write_text(json.dumps(gj_u))
    (args_unobs[3] / "reference_lineage.json").write_text(json.dumps({
        "tracks": {
            "REF-1": {"history": [{"date": "2022-08-18", "polygon_id": "R-2022-08-18-1"}, {"date": "2022-09-11", "polygon_id": "R-2022-09-11-1"}]},
        },
        "lineage_edges": [{"date": "2022-09-11", "type": "reappear", "parent": "REF-1", "child": "REF-1", "gap_status": "unobservable"}],
    }))
    assert ev.evaluate_against_reference(*args_unobs)["status"] == "EVALUATED"

    # 3. Missing or invalid gap_status rejected
    for bad_edge in (
        {"date": "2022-09-11", "type": "reappear", "parent": "REF-1", "child": "REF-1"},
        {"date": "2022-09-11", "type": "reappear", "parent": "REF-1", "child": "REF-1", "gap_status": "bad_flag"},
    ):
        lin_p.write_text(json.dumps({
            "tracks": {
                "REF-1": {"history": [{"date": "2022-08-18", "polygon_id": "R-2022-08-18-1"}, {"date": "2022-09-11", "polygon_id": "R-2022-09-11-1"}]},
            },
            "lineage_edges": [bad_edge],
        }))
        with pytest.raises(ValueError, match="gap_status"):
            ev.evaluate_against_reference(*args)


def test_invalid_unsorted_or_duplicate_epoch_dates(tmp_path):
    ev = _load_eval()
    # 1. Unsorted epoch dates (even without lineage)
    args = _setup_fixture(tmp_path / "unsorted", include_lineage=False)
    prov = json.loads(args[0].read_text())
    orig = list(prov["epochs"])
    prov["epochs"] = [orig[1], orig[0], orig[2]]
    args[0].write_text(json.dumps(prov))
    with pytest.raises(ValueError, match="chronologically ordered"):
        ev.evaluate_against_reference(*args)

    # 2. Duplicate epoch dates
    args2 = _setup_fixture(tmp_path / "dup_date", include_lineage=False)
    prov2 = json.loads(args2[0].read_text())
    orig2 = list(prov2["epochs"])
    prov2["epochs"] = [orig2[0], orig2[1], orig2[1]]
    args2[0].write_text(json.dumps(prov2))
    with pytest.raises(ValueError, match="unique and chronologically ordered"):
        ev.evaluate_against_reference(*args2)
