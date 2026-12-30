"""The Italy files for the web app: plain input names, and one rank per cell where two models overlap. Made-up data."""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd
import pytest

from earthmine import config

sys.path.insert(0, str(config.ROOT / "scripts"))
import italy_app as app  # noqa: E402


@pytest.mark.parametrize(("name", "words"), [
    ("s100_dist_fault_certain", "Distance to a certain fault in m (1:100k map)"),
    ("g100_frac_dyke_vein", "Share of dykes and veins (1:100k map)"),
    ("struct_trend_nw_5000", "Faults running north-west within 5 km (1:1M map)"),
    ("reg_fault_density_1500", "Density of faults within 1.5 km (regional map)"),
    ("g100_classes_2500", "Number of rock types within 2.5 km (1:100k map)"),
    ("geo_cycle_hercynian", "Share of Hercynian (old) rock cycle (1:1M map)"),
    ("n500_dist_grade_low", "Distance to lightly metamorphosed rock in m (1:500k map)"),
    ("tect_domain_03", "Share of plutonic rocks (1:1M map)"), ("terrain_slope", "Slope")])
def test_inputs_have_plain_names(name, words):
    assert app.describe(name) == words
    assert name.split("_")[0] in app.GROUP


def test_regional_faults_count_as_structure_not_rock():
    assert app.group_of("reg_dist_low_angle") == app.group_of("reg_fault_density_1500") == "structure"
    assert app.group_of("reg_dist_black_shale") == app.group_of("reg_frac_basement") == "geology"


def test_area_note_says_when_the_model_lost_to_the_simple_rule():
    def result(ai, rule):
        return {"chosen_learner": "a", "chosen_inputs": "b", "test": {
            "a | b": {"systems_in_best_10pct": ai, "systems": 23}, "geology rule": {"systems_in_best_10pct": rule,
                                                                                  "systems": 23}}}
    assert "AI 2 of 23, rule 5 of 23" in app.unseen({"m": result(2, 5)}, ("m",))
    assert "not spots" in app.unseen({"m": result(2, 5)}, ("m",))
    assert "not spots" not in app.unseen({"m": result(6, 1)}, ("m",))


def test_overlapping_models_give_one_rank_per_cell(tmp_path, monkeypatch):
    def part(model, cells, best_first):
        n = len(cells)
        return pd.DataFrame({"x": np.array(cells) * 500.0, "y": 0.0, "lon": 9.0, "lat": 40.0, "model": model,
                             "score": 1 - np.array(best_first) / n, "rank": np.array(best_first) / n},
                            index=pd.Index(cells, name="cell"))
    p = pd.concat([part("sardinia_variscan", range(0, 100), range(1, 101)),
                   part("sardinia_epithermal", range(50, 150), range(1, 101)),  # cells 50 to 99 are in both
                   part("alps_orogenic", range(200, 210), range(1, 11)),
                   part("tuscany_antimony", range(300, 310), range(1, 11))])
    p.to_parquet(tmp_path / "p.parquet")
    monkeypatch.setattr(app, "PREDICTIONS", tmp_path / "p.parquet")
    monkeypatch.setattr(app, "EXPLAIN", tmp_path / "none")
    got, why = app.scores()
    assert why is None and not got.cell.duplicated().any() and len(got) == 170
    s = got[got.area == "sardinia"].set_index("cell")
    assert len(s) == 150 and (s.score >= 0.9).mean() == pytest.approx(0.1, abs=0.01)  # best 10% is 10% of the land
    assert s.model[60] == "sardinia_epithermal" and s.model[10] == "sardinia_variscan"
    assert s.score[0] > s.score[49] and s.score[50] > s.score[149]
    assert got[got.area == "alps"].score.between(0, 1).all()


def test_advice_never_points_to_drill_results_that_are_not_public():
    assert "only their positions are public" in app.advice("sardinia", "extension", 3)
    for holes in (0, None):
        assert "antimony" in app.advice("tuscany", "extension", holes)
        assert "antimony" not in app.advice("alps", "greenfield", holes)
