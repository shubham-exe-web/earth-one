from __future__ import annotations

from earth_one.forest.pilots import generate_pilot_activation
from earth_one.forest.cross_module import compute_cross_module_synthesis


def test_cross_module_synthesis():
    # Ingest boreal wildfire pilot and amazon mechanical clearing pilot
    boreal = generate_pilot_activation(pilot_id="BOREAL_NWT_2023", shape=(32, 32))
    amazon = generate_pilot_activation(pilot_id="AMAZON_PARA_2023", shape=(32, 32))

    report = compute_cross_module_synthesis(
        segmentations=[boreal.segmentation, amazon.segmentation],
        region_labels=["BOREAL_NWT", "AMAZON_PARA"],
    )

    assert report.total_events_count >= 2
    assert report.fire_attributed_area_ha > 0.0
    assert report.mechanical_clearing_area_ha > 0.0
    assert report.total_carbon_loss_mg_c > 0.0
    assert 0.0 < report.fire_area_percentage < 100.0
