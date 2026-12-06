from __future__ import annotations

from earth_one.forest.real_data_spec import REAL_FOREST_AOIS, build_stac_search_payload


def test_real_forest_aois_specification():
    assert len(REAL_FOREST_AOIS) == 5
    expected_keys = {
        "PARÁ_AMAZON",
        "CERRADO_MATOPIBA",
        "SUMATRA_RIAU",
        "OREGON_CASCADES",
        "BOREAL_NWT",
    }
    assert set(REAL_FOREST_AOIS.keys()) == expected_keys

    for aoi_id, spec in REAL_FOREST_AOIS.items():
        assert spec.aoi_id == aoi_id
        assert len(spec.bbox_wgs84) == 4
        assert spec.bbox_wgs84[0] < spec.bbox_wgs84[2]  # min_lon < max_lon
        assert spec.bbox_wgs84[1] < spec.bbox_wgs84[3]  # min_lat < max_lat
        assert spec.target_epsg > 30000  # Valid UTM zone EPSG
        assert spec.baseline_window[1] < spec.target_eval_window[0]  # Baseline strictly precedes target


def test_build_stac_search_payload():
    para_spec = REAL_FOREST_AOIS["PARÁ_AMAZON"]

    # Target S2 query
    s2_payload = build_stac_search_payload(para_spec, collection="sentinel-2-l2a", is_target_period=True)
    assert s2_payload["collections"] == ["sentinel-2-l2a"]
    assert "2023-08-01" in s2_payload["datetime"]
    assert s2_payload["query"]["eo:cloud_cover"]["lte"] == 40.0

    # Baseline S1 query
    s1_payload = build_stac_search_payload(para_spec, collection="sentinel-1-grd", is_target_period=False)
    assert s1_payload["collections"] == ["sentinel-1-grd"]
    assert "2020-07-01" in s1_payload["datetime"]
    assert s1_payload["query"]["sat:relative_orbit"]["eq"] == 38
