import numpy as np
import pandas as pd
import pytest

from earthmine.geospatial.grid import Grid, to_lonlat
from earthmine.preprocessing.coords import coordinate_flags
from earthmine.preprocessing.geology import CLASSES, lithology_class
from earthmine.preprocessing.units import decode_censored, substitute_half_limit, to_ppm

BBOX = (120.3, -31.6, 122.9, -28.1)


def test_units():
    assert to_ppm(1, "g/t") == to_ppm(1, "ppm") == pytest.approx(to_ppm(1000, "ppb"))
    assert to_ppm(1, "%") == 10_000
    with pytest.raises(ValueError):
        to_ppm(1, "oz/t")


def test_censoring_keeps_missing_missing():
    d = decode_censored(pd.Series([2.5, -0.001, -9999.0, 0.0, None]))
    assert d.qualifier.fillna("NA").tolist() == ["=", "<", "NA", "NA", "NA"]
    assert d.detection_limit[1] == 0.001 and np.isnan(d.value[1])
    s = substitute_half_limit(d)
    assert s[1] == 0.0005 and s[2:].isna().all()


def test_coordinate_flags():
    f = coordinate_flags([121.5, -30.7, 100, np.nan, 999], [-30.7, 121.5, -30, 1, 1], BBOX)
    assert f.tolist() == ["ok", "swapped", "outside_region", "missing", "invalid"]


def test_grid_nesting_and_roundtrip():
    grids = [Grid.from_bbox(BBOX, "EPSG:7851", c, 125) for c in (250, 500, 1000)]
    assert len({(g.x0, g.y1) for g in grids}) == 1
    g = grids[1]
    X, Y = g.centres()
    assert (g.index(X.ravel(), Y.ravel()) == np.arange(g.nrow * g.ncol)).all()
    assert g.index([g.x0 - 1], [g.y1 - 1])[0] == -1
    lon, lat = to_lonlat(X[0, 0], Y[0, 0], g.crs)
    assert 120 < lon < 120.4 and -28.2 < lat < -28
    fine = np.repeat(np.repeat(np.arange(g.nrow * g.ncol).reshape(g.nrow, g.ncol), g.k, 0), g.k, 1)
    assert (g.blocks(fine).mean(-1) == np.arange(g.nrow * g.ncol).reshape(g.nrow, g.ncol)).all()


EGS = "Eastern Goldfields Superterrane greenstones"


@pytest.mark.parametrize("code,unit,desc,want", [
    ("A-uk-YEG", EGS, "Komatiite and komatiite flow units", "ultramafic"),
    ("A-b-YEG", EGS, "Fine to very fine grained mafic rock", "mafic_volcanic"),
    ("A-od-YEG", EGS, "Dolerite; minor basalt", "mafic_intrusive"),
    ("A-gy-Y", "Yilgarn Craton granites", "Syenite and alkali feldspar syenite", "syenite"),
    ("A-gm-Y", "Yilgarn Craton granites", "Monzogranite; minor granodiorite and syenogranite", "granite"),
    ("A-b-YYO", "Youanmi Terrane greenstones",
     "Mafic volcanic rock with minor mafic and ultramafic intrusive rocks",
     "mafic_volcanic"),
    ("A-_kw-s", "Kurrawang Formation", "Conglomerate, sandy conglomerate", "late_basin"),
    ("P_-WI-o", "Widgiemooltha Supersuite", "Dolerite and gabbro", "dyke_proterozoic"),
])
def test_lithology(code, unit, desc, want):
    assert lithology_class(code, unit, desc) == want and want in CLASSES


def test_lithology_uses_the_description_when_the_unit_has_a_local_name():
    from earthmine.preprocessing.geology import lithology_class as f

    assert f("A-NO-b", "Norie Group", "Basaltic volcanic rocks") == "mafic_volcanic"
    assert f("A-ANwi-am", "Windimurra Igneous Complex", "Magnetitite, with recrystallized gabbro") == "mafic_intrusive"
    assert f("A-_rt-uk", "Roundtop Komatiite", "Komatiite with local olivine spinifex texture") == "ultramafic"
    assert f("A-BRG-gm", "Bald Rock Supersuite", "Monzogranite, locally porphyritic") == "granite"
    assert f("P_-YWj-s", "Juderina Formation", "Quartz sandstone; local conglomerate") == "cover_other"
    assert f("P_-RE-xmgn-mg", "Recherche Supersuite", "Granitic gneiss and metagranite; gabbro lenses") == "cover_other"
    assert f("P_-WI-o", "Widgiemooltha Dolerite", "Dolerite and gabbro; in dykes") == "dyke_proterozoic"


def test_gocad_outlines(tmp_path):
    from earthmine.preprocessing.gocad import read_outlines

    p = tmp_path / "a.pl"
    p.write_text("GOCAD PLine 1\nILINE\nPVRTX 1 0 0 0 5\nPVRTX 2 10 0 0 5\nVRTX 3 10 10 0\nSEG 1 2\nILINE\n"
                 "VRTX 4 50 50 0\nVRTX 5 60 50 0\nVRTX 6 60 60 0\nVRTX 7 50 60 0\nEND\n")
    assert [r.area for r in read_outlines(p)] == [50.0, 100.0]


def test_poor_detection_limit_is_not_an_anomaly():
    """'Below 4 ppm' must not become 2 ppm when most detected values are far lower."""
    import pandas as pd

    from earthmine.preprocessing.units import censor_to_common_level, substitute_half_limit
    d = pd.DataFrame({"value": [0.1, 0.2, 0.4, 0.8, 5.0, None, None, None],
                      "detection_limit": [None, None, None, None, None, 0.05, 4.0, None]})
    old, new = substitute_half_limit(d), censor_to_common_level(d)
    assert old[6] == 2.0  # the earlier rule: second-highest value in the table
    assert pd.isna(new[6])  # now: no usable information
    level = d.value.quantile(0.25)
    assert new[5] == level / 2 and new[0] == level / 2  # a good limit and a low detected value share one floor
    assert new[4] == 5.0 and pd.isna(new[7])


def test_rock_class_survives_missing_text():
    from earthmine.preprocessing.geology import lithology_class
    assert isinstance(lithology_class(float("nan"), float("nan"), float("nan")), str)


def test_feature_names_read_as_plain_words():
    from earthmine.features.names import describe
    assert describe("dist_fault") == "Distance to the nearest fault or shear zone"
    assert describe("fault_density_2500").endswith("within 2500 m")
    assert "_" not in describe("tmi_rtp_1vd_std_1000")
