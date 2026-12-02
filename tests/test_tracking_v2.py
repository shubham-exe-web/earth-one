import pytest
from shapely.geometry import box

from earth_one.tracking_association import AssociationParams, Epoch, link_epochs
from earth_one.tracking_validation import (
    area_trajectory_metrics,
    track_identity_metrics,
    track_precision_recall,
)

P = AssociationParams(max_centroid_distance_m=50.0)


def _ep(date, polys, observed=True):
    return Epoch(date, observed, polys)


def test_one_to_one_assignment_no_accidental_merge():
    e1 = _ep("2022-08-18", {"a": box(0, 0, 100, 100), "b": box(200, 0, 300, 100)})
    e2 = _ep("2022-08-30", {"x": box(5, 0, 105, 100), "y": box(205, 0, 305, 100)})
    out = link_epochs([e1, e2], P)
    assert len(out["tracks"]) == 2
    assert all(len(t["history"]) == 2 for t in out["tracks"].values())
    assert out["lineage_edges"] == []


def test_split_records_parent_child():
    e1 = _ep("d1", {"a": box(0, 0, 200, 100)})
    e2 = _ep("d2", {"x": box(0, 0, 100, 100), "y": box(100, 0, 200, 100)})
    out = link_epochs([e1, e2], P)
    assert [e["type"] for e in out["lineage_edges"]] == ["split"]
    assert len(out["tracks"]) == 2


def test_merge_records_lineage():
    e1 = _ep("d1", {"a": box(0, 0, 100, 100), "b": box(100, 0, 200, 100)})
    e2 = _ep("d2", {"x": box(0, 0, 200, 100)})
    out = link_epochs([e1, e2], P)
    assert any(e["type"] == "merge" for e in out["lineage_edges"])
    assert sum(t["state"] == "MERGED" for t in out["tracks"].values()) == 1


def test_unobserved_epoch_never_resolves():
    e1 = _ep("d1", {"a": box(0, 0, 100, 100)})
    e2 = _ep("d2", {}, observed=False)
    e3 = _ep("d3", {"x": box(0, 0, 100, 100)})
    out = link_epochs([e1, e2, e3], P)
    assert len(out["tracks"]) == 1
    assert list(out["tracks"].values())[0]["state"] == "ACTIVE"


def test_resolved_only_after_enough_clear_epochs():
    e1 = _ep("d1", {"a": box(0, 0, 100, 100)})
    one = link_epochs([e1, _ep("d2", {})], P)
    two = link_epochs([e1, _ep("d2", {}), _ep("d3", {})], P)
    assert list(one["tracks"].values())[0]["state"] == "ACTIVE"
    assert list(two["tracks"].values())[0]["state"] == "RESOLVED"


def test_area_trajectory_metrics():
    m = area_trajectory_metrics([1, 3, 2], [1, 2, 2])
    assert m["mae"] == pytest.approx(1 / 3)
    assert m["peak_epoch_error"] == 0


def test_identity_metrics_perfect_and_switch():
    perfect = [(1, "R1", "P1"), (2, "R1", "P1")]
    assert track_identity_metrics(perfect, 2, 2)["idf1"] == 1.0
    sw = [(1, "R1", "P1"), (2, "R1", "P2")]
    m = track_identity_metrics(sw, 2, 2)
    assert m["id_switches"] == 1 and m["fragmented_reference_tracks"] == 1


def test_track_precision_recall():
    m = track_precision_recall(10, 7, 8, 6)
    assert m["track_precision"] == 0.7 and m["missed_event_rate"] == pytest.approx(0.25)


def test_synthetic_scenarios_all_pass():
    import importlib.util
    from pathlib import Path

    spec = importlib.util.spec_from_file_location(
        "synthetic_tracking_validation",
        Path(__file__).resolve().parent.parent / "scripts" / "synthetic_tracking_validation.py",
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for name, fn in mod.SCENARIOS.items():
        _out, _metrics, ok = fn()
        assert ok, name
