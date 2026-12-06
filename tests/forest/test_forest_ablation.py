from __future__ import annotations

from earth_one.forest.pilots import generate_pilot_activation
from earth_one.forest.ablation import run_full_ablation_suite, ForestAblationMode


def test_ablation_suite_execution():
    pilot = generate_pilot_activation(pilot_id="AMAZON_PARA_2023", shape=(32, 32))
    results = run_full_ablation_suite(pilot=pilot)

    assert len(results) == len(ForestAblationMode)
    mode_map = {r.mode: r for r in results}

    # Full Earth One (Mode F) should have higher F1 than naive optical alone (Mode A) in cloudy tropical rainforest
    mode_f = mode_map[ForestAblationMode.MODE_F_FULL_EARTH_ONE.value]
    mode_a = mode_map[ForestAblationMode.MODE_A_OPTICAL_ONLY.value]

    assert mode_f.f1_score >= mode_a.f1_score
    assert mode_f.detected_area_ha > 0.0
