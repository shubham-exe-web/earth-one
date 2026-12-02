import importlib.util
from pathlib import Path

import numpy as np
import pytest


def _load_mod():
    spec = importlib.util.spec_from_file_location(
        "compute_annotator_agreement",
        Path(__file__).resolve().parent.parent / "scripts" / "compute_annotator_agreement.py",
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_agreement_matrix_kappa_and_zero_denom_na():
    mod = _load_mod()
    # 2x2: a=2, b=1, c=1, d=4, plus two 255 NoData pixels excluded
    m1 = np.array([1, 1, 1, 0, 0, 0, 0, 0, 255, 1], dtype=np.uint8)
    m2 = np.array([1, 1, 0, 1, 0, 0, 0, 0, 1, 255], dtype=np.uint8)
    r = mod.compute_pair_agreement(m1, m2)
    assert r["common_observable_pixels"] == 8
    assert (r["a"], r["b"], r["c"], r["d"]) == (2, 1, 1, 4)
    assert r["p_flood"] == pytest.approx(4 / 6, abs=1e-5)
    assert r["p_non_flood"] == pytest.approx(8 / 10, abs=1e-5)
    assert r["cohens_kappa"] is not None

    # All non-flood -> 2a + b + c == 0 -> p_flood is None (NA)
    dry = np.zeros((4, 4), dtype=np.uint8)
    r_dry = mod.compute_pair_agreement(dry, dry)
    assert r_dry["p_flood"] is None
    assert r_dry["p_non_flood"] == 1.0
