"""Italy scripts: tile list, grid helpers, the 1:100,000 map reader, rock and age tables, feature sets."""
import importlib.util
import sys
import zipfile

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
import shapely

from earthmine import config

SCRIPTS = config.ROOT / "scripts"


def script(name):
    if str(SCRIPTS) not in sys.path:  # the Italy scripts import italy_lib from their own folder
        sys.path.insert(0, str(SCRIPTS))
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_dem_tiles_keep_only_published_tiles_inside_the_box():
    m = script("ingest_italy")
    names = {"Copernicus_DSM_COG_10_N45_00_E007_00_DEM", "Copernicus_DSM_COG_10_N45_00_E030_00_DEM"}
    assert m.dem_tiles(names) == ["Copernicus_DSM_COG_10_N45_00_E007_00_DEM"]


def test_cell_stat_and_box_mean_ignore_missing_pixels():
    lib = script("italy_lib")
    g = lib.grid(500, 250)
    fine = np.full(g.fine_shape, np.nan, "float32")
    fine[0, 0], fine[0, 1] = 2.0, 4.0  # two of the four pixels of the first cell
    out = lib.cell_stat(fine, g, "mean")
    assert out[0] == pytest.approx(3.0) and np.isnan(out[1])
    a = np.array([[1.0, np.nan, 3.0]], "float32")
    assert lib.box_mean(a, 3)[0, 1] == pytest.approx(2.0)


def test_grid_cells_are_500_m_in_an_equal_area_projection():
    g = script("italy_lib").grid()
    assert (g.crs, g.cell, g.fine) == ("EPSG:3035", 500, 100)
    assert g.nrow * g.ncol == 5_967_360


GML = """<?xml version="1.0"?>
<gml:FeatureCollection xmlns:gml="http://www.opengis.net/gml/3.2"
 xmlns:ge="http://inspire.ec.europa.eu/schemas/ge-core/4.0" xmlns:xlink="http://www.w3.org/1999/xlink">
 <gml:featureMember><ge:MappedFeature gml:id="MF_1"><ge:shape><gml:Polygon>
  <gml:exterior><gml:LinearRing><gml:posList>45 8 45 9 46 9 46 8 45 8</gml:posList></gml:LinearRing></gml:exterior>
  <gml:interior><gml:LinearRing><gml:posList>45.4 8.4 45.4 8.6 45.6 8.6 45.6 8.4 45.4 8.4</gml:posList>
  </gml:LinearRing></gml:interior></gml:Polygon></ge:shape>
  <ge:specification xlink:href="#GU_1"/></ge:MappedFeature></gml:featureMember>
 <gml:featureMember><ge:GeologicUnit gml:id="GU_1"><gml:name> gneiss minuti </gml:name>
  <ge:geologicHistory><ge:GeologicEvent>
   <ge:eventEnvironment xlink:title="earthInteriorSetting"/><ge:eventProcess xlink:title="metamorphicProcess"/>
   <ge:olderNamedAge xlink:title="Permian"/><ge:youngerNamedAge xlink:title="Carboniferous"/>
  </ge:GeologicEvent></ge:geologicHistory>
  <ge:composition><ge:CompositionPart><ge:material/></ge:CompositionPart></ge:composition>
  <ge:composition><ge:CompositionPart><ge:material xlink:title="metamorphicRock"/></ge:CompositionPart></ge:composition>
  <ge:composition><ge:CompositionPart><ge:material xlink:title="gneiss"/></ge:CompositionPart></ge:composition>
 </ge:GeologicUnit></gml:featureMember>
</gml:FeatureCollection>"""


def test_geology_reader_swaps_latitude_first_and_takes_the_most_specific_rock(tmp_path):
    m = script("convert_italy_geology100k")
    z = tmp_path / "part.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("part.gml", GML)
    g = m.read(z, "test")
    assert len(g) == 1 and g.crs.to_epsg() == 4258
    row = g.iloc[0]
    assert row.geometry.bounds == (8.0, 45.0, 9.0, 46.0)  # longitude first after the swap
    assert len(row.geometry.interiors) == 1
    assert (row.unit, row.unit_name, row.lith1, row.lith2) == ("GU_1", "gneiss minuti", "gneiss", "metamorphicRock")
    assert (row.process, row.older, row.younger) == ("metamorphicProcess", "Permian", "Carboniferous")


def test_geology_reader_refuses_coordinates_outside_italy(tmp_path):
    m = script("convert_italy_geology100k")
    z = tmp_path / "part.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("part.gml", GML.replace("45 8 45 9 46 9 46 8 45 8", "8 45 9 45 9 46 8 46 8 45"))
    with pytest.raises(ValueError, match="outside Italy"):
        m.read(z, "test")


def test_rock_and_age_tables_are_consistent():
    m = script("build_italy_features")
    names = [n for group in m.ROCK100.values() for n in group]
    assert len(names) == len(set(names))  # no rock type in two groups
    assert {x for members in m.ROCK100_GROUPS.values() for x in members} <= set(m.ROCK100)
    assert all(start >= end for start, end in m.AGES.values())
    ages = pd.Series(["Upper Cretaceous", "UpperCretaceous", "tortonian", "Unknown", None])
    np.testing.assert_allclose(m.age_ma(ages, 0), [100.5, 100.5, 11.63, np.nan, np.nan])
    np.testing.assert_allclose(m.age_ma(ages, 1), [66.0, 66.0, 7.25, np.nan, np.nan])
    with pytest.raises(ValueError, match="not in the table"):
        m.age_ma(pd.Series(["Atlantean"]), 0)


def test_fault_segments_are_sorted_by_strike():
    m = script("build_italy_features")
    lines = gpd.GeoSeries([shapely.LineString([(0, 0), (1000, 0)]),
                           shapely.LineString([(0, 0), (0, 1000), (10, 2000)])])
    got = {k: len(v) for k, v in m.segments_by_trend(lines).items()}
    assert got == {"nw": 0, "ne": 0, "ew": 1, "ns": 2}


def test_feature_sets_differ_only_by_the_new_groups():
    m = script("train_italy")
    df = pd.DataFrame({"terrain_slope": [1.0, 2.0], "geo_frac_gneiss": [0.0, 1.0], "g100_frac_gneiss": [0.0, 0.5],
                       "s100_dist_fault": [5.0, 9.0], "grav_bouguer": [np.nan, np.nan], "lon": [8.0, 9.0],
                       "geo_constant": [1.0, 1.0]})
    df = pd.concat([df, df, df], ignore_index=True)
    df["grav_gradient"] = [1.0, 2.0, np.nan, np.nan, np.nan, np.nan]  # a value on a third of the cells only
    old, new, full = (m.features_of(df, groups) for groups in m.SETS.values())
    assert old == ["terrain_slope", "geo_frac_gneiss"]           # constant and non-feature columns dropped
    assert new == [*old, "g100_frac_gneiss", "s100_dist_fault"]  # empty and mostly empty columns dropped
    assert full == new  # nothing from the regional groups in this table
    assert set(m.RULES) == set(config.load("italy.yaml")["models"])


def test_best_first_gives_the_highest_score_rank_one():
    m = script("train_italy")
    r = m.best_first(np.array([0.1, 0.9, 0.5]))
    assert r.argmax() == 1 and r.argmin() == 0


def test_evidence_columns_never_enter_the_main_model():
    m = script("train_italy")
    df = pd.DataFrame({"terrain_slope": [1.0, 2.0], "ev_dist_drill_collar": [1.0, 2.0], "reg_dist_fault": [1.0, 2.0]})
    assert all("ev_dist_drill_collar" not in m.features_of(df, g) for g in m.SETS.values())
    assert m.features_of(df, m.EVIDENCE) == ["terrain_slope", "ev_dist_drill_collar", "reg_dist_fault"]


def test_sardinian_rock_groups():
    f = script("build_italy_regional").sardinia_group
    assert f("B221", "ANDESITI DI OSILO. Andesiti porfiriche") == "tertiary_andesite"
    assert f("B242", "Ignimbriti riolitiche con lenti andesitiche") == "tertiary_felsic"
    assert f("E224", "SCISTI NERI: metapeliti carboniose a graptoliti") == "black_shale"
    assert f("E224", "Metarenarie micacee") == "low_grade"
    assert f("A222", "Ghiaie") == "cover"
    assert f("D100", "Filoni idrotermali a prevalente quarzo, spesso mineralizzati a barite") is None
    assert f(None, "Laghi") is None


def test_window_cells_keep_their_national_ids():
    m = script("build_italy_regional")
    g = m.grid()
    w, ids = m.window((g.x0 + 50_000, g.y1 - 90_000, g.x0 + 60_000, g.y1 - 80_000), pad=1000)
    xx, yy = w.centres()
    np.testing.assert_array_equal(g.index(xx.ravel(), yy.ravel()), ids)


def test_direction_spread_is_zero_for_parallel_beds_and_high_for_mixed():
    m = script("build_italy_regional")
    pts = gpd.GeoDataFrame(geometry=gpd.points_from_xy([0, 1, 2, 3], [0, 0, 0, 0]))
    dip = pd.Series([10.0, 20.0, 30.0, 40.0])
    xy = np.array([[0.0, 0.0], [9e5, 9e5]])
    same, mean_dip = m.direction_spread(pts, pd.Series([90.0] * 4), dip, xy, 100, least=4)
    mixed, _ = m.direction_spread(pts, pd.Series([0.0, 90, 180, 270]), dip, xy, 100, least=4)
    assert same[0] == pytest.approx(0) and mixed[0] == pytest.approx(1) and mean_dip[0] == 25
    assert np.isnan(same[1])  # too few measurements nearby


def test_a_region_limit_keeps_only_that_region(tmp_path, monkeypatch):
    m = script("train_italy")
    monkeypatch.setattr(m, "PROCESSED", tmp_path)
    (tmp_path / "regions.json").write_text('{"9": "Toscana", "12": "Lazio"}', encoding="utf-8")
    pd.DataFrame({"lon": [11.0, 11.5, 20.0], "lat": [43.0] * 3, "italy_fraction": [1.0] * 3,
                  "region": [9, 12, 9]}).to_parquet(tmp_path / "cells.parquet")
    empty = pd.DataFrame({"x_a": [1.0]}, index=[99])
    for part in ("terrain", "geology", "magnetics", "geology100k", "gravity", "sardinia25k", "tuscany10k",
                 "national2", "evidence"):
        empty.to_parquet(tmp_path / f"features_{part}.parquet")
    box = [10, 42, 12, 44]
    assert list(m.cells_in(box, 0.5).index) == [0, 1]
    assert list(m.cells_in(box, 0.5, "Toscana").index) == [0]
    with pytest.raises(ValueError, match="not in regions"):
        m.cells_in(box, 0.5, "Atlantis")
