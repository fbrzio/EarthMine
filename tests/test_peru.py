"""Peru study: the cleaning rules and safeguards that would fail silently if they broke."""
import sys

import numpy as np
import pandas as pd
import pytest
from shapely.geometry import LineString

from earthmine import config

sys.path.insert(0, str(config.ROOT / "scripts"))
import ingest_peru  # noqa: E402
import peru_build as build  # noqa: E402
import peru_train as train  # noqa: E402


def test_assay_text_becomes_numbers():
    v = build.number(pd.Series(["<5", "-5", "10", "0,5", ">100", "N.R", None, "-999", "0"])).tolist()
    assert v[:5] == [2.5, 2.5, 10, 0.5, 100]
    assert np.isnan(v[5:]).all()


def test_whole_number_column_can_be_halved():
    assert build.number(pd.Series(["<5", "10"])).tolist() == [2.5, 10]


@pytest.mark.parametrize("end,way", [((0, 1), "ns"), ((1, 1), "ne"), ((1, 0), "ew"), ((-1, 1), "nw"), ((1, -1), "nw")])
def test_fault_direction(end, way):
    assert build.bearing(LineString([(0, 0), end])) == way


def test_spelling_variants_match():
    assert build.norm("  Plut\u00f3nica ") == "plutonica" and build.norm(None) == ""
    assert build.KIND_OF[build.norm("Volc\u00e1nica")] == "volcanic"


@pytest.mark.parametrize("module", [ingest_peru, build])
def test_people_columns_are_dropped(module):
    for c in ("M_RUC", "NOMBRE_MIN", "TIT_CONCES", "CREATOR", "RESPONSABLE", "TITULARDM"):
        assert module.personal(c), c
    for c in ("UNIDAD", "ELE_PRINC", "ST_YACIM", "AU_PPB", "TIPO_UNIDAD"):
        assert not module.personal(c), c


def test_greenfield_model_has_no_activity_or_chemistry():
    assert not {"bias", "geochem"} & (set(train.GREENFIELD) | set(train.EXTRA))


def test_layer_that_needs_permission_is_not_listed():
    assert 2 not in ingest_peru.CFG["ingemmet"]["services"]["occurrences"]["layers"]


def test_locked_district_is_scored_once(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "REPORTS", tmp_path)
    (tmp_path / "results_peru_test.json").write_text("{}")
    with pytest.raises(SystemExit, match="once"):
        train.main("test")
