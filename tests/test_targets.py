"""Target areas from score grids. Every score grid, gold site, drill collar and tenement here is synthetic."""
import importlib.util
import json
import re

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
import shapely
from scipy import ndimage as ndi

from earthmine import config
from earthmine.geospatial.grid import Grid, to_lonlat
from earthmine.inference import targets as T

G = Grid(x0=300_000.0, y1=6_700_000.0, cell=500, fine=125, nrow=40, ncol=50, crs="EPSG:7851")
CONTRACT = {
    "target_id": str, "rank": int, "kind": str, "score_max": float, "score_mean": float, "n_cells": int,
    "area_km2": float, "lon": float, "lat": float, "bbox": list, "uncertainty": float, "ood_share": float,
    "coverage": float, "data_quality": str, "known_gold_inside": int, "nearest_known_gold_km": float,
    "drillholes_within_2km": int, "tenements": list, "evidence": list, "recommended_next_step": str,
    "model_version": str,
}


def flat(fill: float = 0.5) -> np.ndarray:
    return np.full((G.nrow, G.ncol), fill)


def table(score: np.ndarray, grid: Grid = G, **cols) -> pd.DataFrame:
    """Synthetic cell table in the contract layout. Cells with a NaN score are not land and get no row."""
    X, Y = grid.centres()
    d = pd.DataFrame({"cell_id": np.arange(score.size), "x": X.ravel(), "y": Y.ravel()})
    d["lon"], d["lat"] = to_lonlat(d.x.to_numpy(), d.y.to_numpy(), grid.crs)
    d = d.assign(score=score.ravel(), bag_rank_std=0.05, ood_share=0.0, coverage=1.0, model="synthetic",
                 model_version="synthetic-1")
    for k, v in cols.items():
        d[k] = np.asarray(v).ravel()
    return d[np.isfinite(d.score)].reset_index(drop=True)


def xy(row: float, col: float, grid: Grid = G) -> tuple[float, float]:
    """Map position in cell units: whole numbers are cell edges, halves are cell centres."""
    return grid.x0 + col * grid.cell, grid.y1 - row * grid.cell


def points(*rc) -> gpd.GeoDataFrame:
    return gpd.GeoDataFrame(geometry=gpd.points_from_xy(*zip(*[xy(r, c) for r, c in rc], strict=True)), crs=G.crs)


def by_cell(t: gpd.GeoDataFrame, row: int, col: int) -> pd.Series:
    """The target whose best cell is (row, col)."""
    return t.set_index("best_cell_id").loc[row * G.ncol + col]


def test_touching_cells_form_one_group():
    s = flat()
    s[5:7, 5:8] = 0.99  # a block of six
    s[20, 20] = s[21, 21] = 0.99  # touch at a corner only
    s[30, 10] = s[30, 12] = 0.99  # one cell apart: the closing fills the gap
    s[10:12, 40] = s[10:12, 44] = 0.99  # three cells apart: stay two groups
    lab = T.find_groups(s)
    assert lab.max() == 5
    assert len(set(lab[5:7, 5:8].ravel())) == 1 and lab[5, 5] > 0
    assert lab[20, 20] == lab[21, 21] > 0
    assert lab[30, 10] == lab[30, 11] == lab[30, 12] > 0
    assert 0 < lab[10, 40] != lab[10, 44] > 0
    assert (lab > 0).sum() == 6 + 2 + 3 + 2 + 2
    assert T.find_groups(s, closing=0)[30, 10:13].tolist() == [0, 0, 0]  # no closing: two lone cells, both dropped
    t = T.build_targets(table(s), G)
    assert sorted(t.n_cells) == [2, 2, 2, 3, 6]
    assert by_cell(t, 30, 10).score_mean == pytest.approx((0.99 + 0.5 + 0.99) / 3, abs=1e-4)  # the gap cell counts


def test_closing_never_adds_cells_without_a_score():
    s = flat()
    s[30, 10] = s[30, 12] = 0.99
    s[30, 11] = np.nan
    s[0, 0] = s[0, 1] = 0.99  # at the edge of the grid
    lab = T.find_groups(s)
    assert lab[30, 10:13].tolist() == [0, 0, 0]
    assert (lab > 0).sum() == 2 and lab[0, 0] == lab[0, 1] > 0


def test_small_groups_are_dropped():
    s = flat()
    s[5, 5] = 0.99
    s[20, 20:23] = 0.99
    assert (T.find_groups(s) > 0).sum() == 3
    assert (T.find_groups(s, min_cells=1) > 0).sum() == 4
    assert (T.find_groups(s, min_cells=4) > 0).sum() == 0
    assert T.build_targets(table(s), G).n_cells.tolist() == [3]


def test_oversized_group_is_split_at_its_saddle():
    r, c = np.mgrid[0:G.nrow, 0:G.ncol]
    hill_a = np.exp(-((r - 20) ** 2 + (c - 15) ** 2) / 32)
    hill_b = 0.95 * np.exp(-((r - 20) ** 2 + (c - 25) ** 2) / 32)
    s = 0.97 + 0.029 * np.maximum(hill_a, hill_b)  # two hills joined by a saddle that is above the threshold
    assert T.find_groups(s, max_cells=10_000).max() == 1  # one sprawling group when nothing limits its size
    whole = T.build_targets(table(s), G, max_cells=10_000, closing=0)
    assert whole.n_cells.tolist() == [(s >= 0.98).sum()] and whole.n_cells[0] > 150
    t = T.build_targets(table(s), G)
    assert len(t) == 2 and (t.n_cells <= 60).all() and (t.n_cells >= 40).all()
    assert set(t.best_cell_id) == {20 * G.ncol + 15, 20 * G.ncol + 25}  # each hill keeps its own top
    a, b = t.to_crs(G.crs).geometry
    assert a.distance(b) > G.cell / 2  # the pieces do not touch: the saddle cells between them are left out
    assert T.build_targets(table(s), G, max_cells=25).n_cells.max() <= 25


def test_split_equals_raising_the_threshold_inside_the_group():
    """Slow, obvious reference: lower the threshold step by step and keep each group at its largest allowed size."""
    eight = np.ones((3, 3))
    s = ndi.gaussian_filter(np.random.default_rng(3).random((30, 30)), 2.0)
    s = (s - s.min()) / (s.max() - s.min())
    thr, cap = np.quantile(s, 0.5), 15
    want = np.zeros(s.shape, int)
    for level in np.unique(s[s >= thr]):  # lowest threshold first, so the largest allowed groups win
        lab, n = ndi.label(s >= level, structure=eight)
        for i in range(1, n + 1):
            if (lab == i).sum() <= cap and not want[lab == i].any():
                want[lab == i] = want.max() + 1
    got = T.find_groups(s, thr, min_cells=1, max_cells=cap, closing=0)
    assert got.max() == want.max() > 5 and ndi.label(s >= thr, structure=eight)[1] < got.max()
    assert np.array_equal(got > 0, want > 0)
    pairs = set(zip(got[got > 0].tolist(), want[got > 0].tolist(), strict=True))
    assert len(pairs) == got.max()  # the same cells are grouped the same way


def test_flat_oversized_group_is_still_cut_down_and_repeatable():
    s = flat()
    s[10:22, 10:22] = 0.99  # 144 equal cells: no saddle to split at
    lab = T.find_groups(s)
    assert 2 <= (lab > 0).sum() <= 60 and lab.max() == 1
    assert np.array_equal(lab, T.find_groups(s))


def test_extension_needs_known_gold_inside_or_within_one_km():
    s = flat()
    s[10:12, 10:12] = 0.99
    s[10:12, 30:32] = 0.985
    s[30:32, 10:12] = 0.984
    gold = points((11.0, 13.6),  # 0.8 km east of the first target's edge
                  (11.0, 35.0),  # 1.5 km east of the second target's edge
                  (30.5, 10.5))  # inside the third target
    t = T.build_targets(table(s), G, gold=gold)
    near, far, inside = by_cell(t, 10, 10), by_cell(t, 10, 30), by_cell(t, 30, 10)
    assert (near.kind, near.known_gold_inside, near.nearest_known_gold_km) == ("extension", 0, 0.8)
    assert (far.kind, far.known_gold_inside, far.nearest_known_gold_km) == ("greenfield", 0, 1.5)
    assert (inside.kind, inside.known_gold_inside, inside.nearest_known_gold_km) == ("extension", 1, 0.0)
    assert "drill" in far.recommended_next_step  # collars were not given, so drilling is not ruled out
    wider = T.build_targets(table(s), G, gold=gold, extension_km=2.0)
    assert by_cell(wider, 10, 30).kind == "extension"
    unknown = T.build_targets(table(s), G)  # no gold table: nothing is claimed
    assert set(unknown.kind) == {"greenfield"}
    assert unknown.known_gold_inside.isna().all() and unknown.nearest_known_gold_km.isna().all()


def test_ranked_by_best_score_then_mean_score():
    s = flat()
    s[5, 5:8] = [0.985, 0.999, 0.985]  # highest best cell
    s[15, 5:7] = [0.995, 0.990]  # same best cell as the next one, higher mean
    s[25, 5:8] = [0.995, 0.980, 0.980]
    s[35, 5:7] = [0.990, 0.990]
    t = T.build_targets(table(s), G, gold=points((15.5, 5.5), (35.5, 5.5)))
    assert (t.best_cell_id // G.ncol).tolist() == [5, 15, 25, 35]
    assert t["rank"].tolist() == [1, 2, 3, 4]
    assert t.target_id.tolist() == ["EM-T0001", "EM-T0002", "EM-T0003", "EM-T0004"]
    assert t.kind.tolist() == ["greenfield", "extension", "greenfield", "extension"]
    assert t.rank_in_kind.tolist() == [1, 1, 2, 2]
    assert t.score_max.tolist() == [0.999, 0.995, 0.995, 0.99]


def shapes() -> np.ndarray:
    s = flat()
    s[3:6, 3] = s[5, 3:7] = 0.99  # an L
    s[10, 10] = s[11, 11] = s[12, 12] = 0.985  # a diagonal chain: squares that meet only at corners
    s[20:25, 20:25] = 0.99
    s[21:24, 21:24] = 0.5  # a ring around a hole of nine cells, too wide for the closing to fill
    s[30:32, 40:47] = 0.995
    return s


def test_polygon_area_is_cell_count_times_cell_area():
    t = T.build_targets(table(shapes()), G)
    assert sorted(t.n_cells) == [3, 6, 14, 16]
    assert t.to_crs(G.crs).area.to_numpy() == pytest.approx(t.n_cells.to_numpy() * G.cell**2, rel=1e-6)
    assert t.area_km2.tolist() == (t.n_cells * 0.25).tolist()
    assert len(by_cell(t, 20, 20).geometry.interiors) == 1


def test_geometry_is_valid_wgs84():
    t = T.build_targets(table(shapes()), G)
    assert t.crs.to_epsg() == 4326 and t.is_valid.all() and not t.is_empty.any()
    assert set(t.geom_type) == {"Polygon", "MultiPolygon"}
    corners = np.array([to_lonlat(*xy(r, c), G.crs) for r, c in ((0, 0), (0, G.ncol), (G.nrow, 0), (G.nrow, G.ncol))])
    west, south, east, north = *corners.min(0), *corners.max(0)
    for row in t.itertuples():
        w, s, e, n = row.bbox
        assert west <= w < e <= east and south <= s < n <= north
        assert row.bbox == pytest.approx(row.geometry.bounds, abs=1e-6)
        assert w <= row.lon <= e and s <= row.lat <= n  # the best cell lies in the target
        parts = getattr(row.geometry, "geoms", [row.geometry])
        assert all(p.exterior.is_ccw for p in parts)  # ring direction GeoJSON asks for
    back = t.to_crs(G.crs)
    block = shapely.box(*xy(32, 40), *xy(30, 47))  # the best target, back in metres
    assert back.geometry.iloc[0].symmetric_difference(block).area < 1.0


@pytest.fixture
def full():
    """Targets built with every optional table."""
    s = flat()
    s[10:12, 10:12] = [[0.99, 0.985], [0.985, 0.985]]
    s[30:32, 30:33] = 0.983
    cov = np.ones_like(s)
    cov[30:32, 30:33] = 0.5
    cells = [10 * G.ncol + 10, 10 * G.ncol + 11, 11 * G.ncol + 10, 11 * G.ncol + 11]
    feats = {f"f{i}": c for i, c in enumerate([0.8, -0.6, 0.4, -0.3, 0.2, 0.1, 0.05, -0.01])}
    ev = pd.DataFrame([dict(cell_id=k, feature=f, label=f"Label {f}", group="synthetic", value=10.0 * j + n,
                            contribution=c * (1 + j)) for j, k in enumerate(cells)
                       for n, (f, c) in enumerate(feats.items())])
    ev.loc[len(ev)] = dict(cell_id=cells[0], feature="rare", label="Label rare", group="synthetic", value=7.0,
                           contribution=4.4)  # stored for one cell only
    ten = gpd.GeoDataFrame({"fmt_tenid": ["E 99/2", "E 99/1", "M 99/3", None]}, crs=G.crs, geometry=[
        shapely.box(*xy(11.5, 9), *xy(9, 10.5)), shapely.box(*xy(12, 11.5), *xy(11.5, 14)),
        shapely.box(*xy(25, 40), *xy(20, 45)), shapely.box(*xy(12, 10), *xy(10, 12))])
    drill = np.array([xy(10.5, 10.5), xy(11.0, 15.8), xy(11.0, 16.2), xy(14.9, 14.9), xy(20.0, 40.0)])
    return T.build_targets(table(s, coverage=cov), G, ev, points((10.5, 10.5)), drill, ten)


def test_drillholes_are_counted_within_two_km_of_the_edge(full):
    # inside, 1.9 km east: counted. 2.1 km east, 2.05 km off the corner, far away: not counted.
    assert by_cell(full, 10, 10).drillholes_within_2km == 2
    assert by_cell(full, 30, 30).drillholes_within_2km == 0
    s = flat()
    s[10:12, 10:12] = 0.99
    assert T.build_targets(table(s), G).drillholes_within_2km.isna().all()  # not given: unknown, not zero
    assert T.build_targets(table(s), G, drill_xy=np.empty((0, 2))).drillholes_within_2km.tolist() == [0]


def test_tenements_that_touch_the_target_are_listed(full):
    assert by_cell(full, 10, 10).tenements == ["E 99/1", "E 99/2"]  # sorted, the unnamed one left out
    assert by_cell(full, 30, 30).tenements == []
    s = flat()
    s[10:12, 10:12] = 0.99
    nameless = gpd.GeoDataFrame({"holder": ["x"]}, geometry=[shapely.box(*xy(12, 10), *xy(10, 12))], crs=G.crs)
    with pytest.raises(ValueError, match="No tenement name column"):
        T.build_targets(table(s), G, tenements=nameless)
    assert T.build_targets(table(s), G, tenements=nameless, tenement_col="holder").tenements[0] == ["x"]


def test_evidence_is_the_six_strongest_mean_contributions(full):
    ev = by_cell(full, 10, 10).evidence
    assert [e["feature"] for e in ev] == ["f0", "f1", "rare", "f2", "f3", "f4"]  # by size, either sign
    assert [set(e) for e in ev] == [set(T.EVIDENCE_KEYS)] * 6
    assert ev[0] == dict(feature="f0", label="Label f0", group="synthetic", value=15.0, contribution=2.0)
    assert (ev[1]["contribution"], ev[1]["value"]) == (-1.5, 16.0)  # mean over the four cells
    assert (ev[2]["contribution"], ev[2]["value"]) == (1.1, 7.0)  # a cell with no row for a feature counts as zero
    assert by_cell(full, 30, 30).evidence == []  # no evidence rows for these cells


def test_data_quality_and_next_step_rules(full):
    q = T.data_quality([1.0, 0.95, 0.5, 1.0, np.nan], [0.0, 0.02, 0.0, 0.2, 0.0], [0.01, 0.09, 0.01, 0.01, 0.01], 0.05)
    assert q.tolist() == ["good", "fair", "poor", "poor", "fair"]
    thin = by_cell(full, 30, 30)
    assert thin.coverage == 0.5 and thin.data_quality == "poor"
    assert thin.recommended_next_step.startswith("Fill data gaps first")
    assert by_cell(full, 10, 10).recommended_next_step == "Review existing drill results along strike before new work."
    assert T.next_step("greenfield", "good", 0) == ("Desk review of open-file reports, then surface geochemistry "
                                                    "(soil or auger) across the structure.")
    texts = {T.next_step(k, q, d) for k in ("greenfield", "extension") for q in ("good", "fair") for d in (None, 0, 3)}
    assert len(texts) == 6 and all(x.endswith(".") for x in texts)
    s = flat()
    s[10:12, 10:12] = 0.99
    low = np.full(s.shape, 0.05)
    low[10:12, 10:12] = 0.01  # the bags agree better here than on typical land
    assert T.build_targets(table(s, bag_rank_std=low), G).data_quality.tolist() == ["good"]
    assert T.build_targets(table(s), G).data_quality.tolist() == ["fair"]  # no better than typical land


def test_contract_property_names_and_types(full):
    fc = T.to_feature_collection(full)
    json.dumps(fc, allow_nan=False)
    assert fc["type"] == "FeatureCollection" and len(fc["features"]) == 2
    for f in fc["features"]:
        p = f["properties"]
        assert f["type"] == "Feature" and f["geometry"]["type"] in ("Polygon", "MultiPolygon")
        assert set(CONTRACT) <= set(p)
        assert {k: type(p[k]) for k in CONTRACT} == CONTRACT
        assert re.fullmatch(r"EM-T\d{4}", p["target_id"]) and f["id"] == p["target_id"]
        assert p["kind"] in ("greenfield", "extension") and p["data_quality"] in ("good", "fair", "poor")
        assert len(p["bbox"]) == 4 and all(type(v) is float for v in p["bbox"]) and f["bbox"] == p["bbox"]
        assert all(type(v) is str for v in p["tenements"])
        assert len(p["evidence"]) <= 6 and all(list(e) == list(T.EVIDENCE_KEYS) for e in p["evidence"])
        assert p["recommended_next_step"] and p["model_version"] == "synthetic-1"
        assert type(p["rank_in_kind"]) is int and 0 <= p["score_mean"] <= p["score_max"] <= 1
    first = fc["features"][0]["properties"]
    assert (first["rank"], first["kind"], first["known_gold_inside"], first["n_cells"]) == (1, "extension", 1, 4)
    bare = T.to_feature_collection(T.build_targets(table(flat(0.99))[["cell_id", "score"]], G))
    p = bare["features"][0]["properties"]  # unknown values are null, never NaN or a made-up zero
    assert [p[k] for k in ("uncertainty", "coverage", "known_gold_inside", "nearest_known_gold_km",
                           "drillholes_within_2km")] == [None] * 5
    assert p["model_version"] == "unknown" and p["data_quality"] == "fair"


def test_nothing_passes_gives_empty_outputs(tmp_path, full):
    t = T.build_targets(table(flat()), G)
    assert len(t) == 0 and list(t.columns) == list(full.columns) and t.crs.to_epsg() == 4326
    assert T.to_feature_collection(t)["features"] == []
    paths = T.write_targets(t, tmp_path)
    assert json.loads(paths["geojson"].read_text())["features"] == []
    assert len(pd.read_csv(paths["csv"])) == 0
    back = gpd.read_parquet(paths["parquet"])
    assert len(back) == 0 and list(back.columns) == list(t.columns)


def test_files_round_trip(tmp_path, full):
    paths = T.write_targets(full, tmp_path / "targets")
    assert sorted(p.name for p in paths.values()) == ["targets.csv", "targets.geojson", "targets.parquet"]
    fc = json.loads(paths["geojson"].read_text())
    assert fc == T.to_feature_collection(full) and "Not a probability of discovery" in fc["disclaimer"]
    back = gpd.read_parquet(paths["parquet"])
    assert back.crs.to_epsg() == 4326 and back.target_id.tolist() == full.target_id.tolist()
    assert back.geometry.geom_equals(full.geometry).all()
    assert dict(back.evidence[0][0]) == full.evidence[0][0] and list(back.tenements[0]) == ["E 99/1", "E 99/2"]
    assert list(back.bbox[0]) == full.bbox[0]
    csv = pd.read_csv(paths["csv"])
    assert csv.target_id.tolist() == full.target_id.tolist() and csv.tenements[0] == "E 99/1; E 99/2"
    assert csv.evidence[0].startswith("Label f0 (+2); Label f1 (-1.5); Label rare (+1.1)")
    assert shapely.from_wkt(csv.geometry_wkt[0]).equals_exact(full.geometry[0], 1e-6)
    assert csv[["bbox_w", "bbox_s", "bbox_e", "bbox_n"]].iloc[0].tolist() == full.bbox[0]


def test_table_from_another_grid_is_refused():
    s = flat()
    s[10:12, 10:12] = 0.99
    d = table(s)
    with pytest.raises(ValueError, match="outside the grid"):
        T.build_targets(d.assign(cell_id=d.cell_id + G.nrow * G.ncol), G)
    with pytest.raises(ValueError, match="do not match cell_id"):
        T.build_targets(d.assign(x=d.x + G.cell), G)
    with pytest.raises(ValueError, match="repeated"):
        T.build_targets(pd.concat([d, d.head(1)]), G)
    with pytest.raises(ValueError, match="no column"):
        T.build_targets(d.drop(columns="score"), G)
    lean = T.build_targets(d[["cell_id", "score"]], G)  # positions are then worked out from the grid
    assert (lean.lon[0], lean.lat[0]) == pytest.approx((T.build_targets(d, G).lon[0], T.build_targets(d, G).lat[0]))


@pytest.fixture
def script():
    spec = importlib.util.spec_from_file_location("make_targets", config.ROOT / "scripts" / "make_targets.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_script_says_clearly_when_predictions_are_missing(script, tmp_path):
    with pytest.raises(SystemExit, match="No predictions at"):
        script.main(["--predictions", str(tmp_path / "missing.parquet"), "--out", str(tmp_path / "out")])
    assert not (tmp_path / "out").exists()


def test_script_end_to_end_on_synthetic_tables(script, tmp_path, monkeypatch, capsys):
    from earthmine.features.build import union_grid

    g = union_grid()  # the script works on the one grid that covers every study area
    s = np.full((g.nrow, g.ncol), np.nan)
    s[100:200, 100:200] = 0.5
    s[150:152, 150:153] = 0.99  # one target with gold in it
    s[120:122, 120:122] = 0.985  # one target far from gold
    pred = tmp_path / "prospectivity_500m.parquet"
    table(s, g).to_parquet(pred)
    proc = tmp_path / "processed"
    proc.mkdir()
    monkeypatch.setattr(config, "PROCESSED", proc)
    gold = gpd.GeoDataFrame({"site_code": ["S1"], "site_type": ["Mine"], "site_subtype": ["Openpit"],
                             "target_commodity": ["GOLD"]}, crs=g.crs,
                            geometry=gpd.points_from_xy(*zip(xy(150.5, 150.5, g), strict=True)))
    with pytest.raises(SystemExit, match="No known-gold table"):
        script.main(["--predictions", str(pred), "--out", str(tmp_path / "out")])
    gold.to_crs(4326).to_parquet(proc / "mineral_deposits.parquet")
    holes = np.array([xy(151.0, 151.0, g), xy(151.0, 155.0, g), xy(121.0, 130.0, g)])
    collars = gpd.GeoDataFrame({"collarid": [1, 2, 3]}, geometry=gpd.points_from_xy(*holes.T), crs=g.crs).to_crs(4326)
    collars.to_parquet(proc / "drillhole_collars.parquet")
    plain = pd.DataFrame({"lon": collars.geometry.x, "lat": collars.geometry.y})
    plain.to_parquet(tmp_path / "plain.parquet")  # a table with lon/lat columns and no shapes
    assert script.collar_xy(tmp_path / "plain.parquet", g.crs) == pytest.approx(holes, abs=0.01)
    assert script.collar_xy(proc / "drillhole_collars.parquet", g.crs) == pytest.approx(holes, abs=0.01)

    best, other = 150 * g.ncol + 150, 100 * g.ncol + 100  # evidence for a target cell and for a cell in no target
    pd.DataFrame({"cell_id": [best, best, other], "feature": ["dist_fault", "frac_mafic", "dist_fault"],
                  "label": ["Distance to fault", "Mafic rock share", "Distance to fault"],
                  "group": ["structure", "geology", "structure"], "value": [250.0, 0.6, 9000.0],
                  "contribution": [0.3, 0.5, -0.9]}).to_parquet(tmp_path / "evidence.parquet")
    out_dir = tmp_path / "out"
    script.main(["--predictions", str(pred), "--evidence", str(tmp_path / "evidence.parquet"), "--out", str(out_dir)])
    out = capsys.readouterr().out
    assert "Targets: 2 (greenfield 1, extension 1)" in out and "Not a probability of discovery" in out
    fc = json.loads((out_dir / "targets.geojson").read_text())
    a, b = (f["properties"] for f in fc["features"])
    assert (a["kind"], a["known_gold_inside"], a["drillholes_within_2km"], a["n_cells"]) == ("extension", 1, 2, 6)
    assert (b["kind"], b["known_gold_inside"], b["drillholes_within_2km"], b["n_cells"]) == ("greenfield", 0, 0, 4)
    assert b["nearest_known_gold_km"] > 10 and a["tenements"] == [] and b["evidence"] == []
    assert [(e["feature"], e["contribution"]) for e in a["evidence"]] == [("frac_mafic", 0.5), ("dist_fault", 0.3)]
    assert len(gpd.read_parquet(out_dir / "targets.parquet")) == 2
    assert len(pd.read_csv(out_dir / "targets.csv")) == 2
