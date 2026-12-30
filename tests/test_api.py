"""API tests.

Every data file used here is a small SYNTHETIC TEST FIXTURE, made up by `build_synthetic` and written only to
pytest's temporary folder. Nothing is read from or written to outputs/ or D:/earthmine_data, and no number in
this file is a real model result.
"""
from __future__ import annotations

import csv
import io
import json
import os
import warnings
from pathlib import Path

import geopandas as gpd
import matplotlib
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import pytest
import rasterio
import shapely
from affine import Affine
from matplotlib.image import imread
from pyproj import Transformer
from shapely.geometry import LineString, Point, box

from earthmine.api.app import create_app
from earthmine.api.store import DISCLAIMER, Paths

with warnings.catch_warnings():  # Starlette suggests the httpx2 package; httpx is what is installed and it works
    warnings.simplefilter("ignore")
    from fastapi.testclient import TestClient

NCOL, NROW, CELL, X0, Y1 = 40, 30, 500, 350_000, 6_600_000  # a made-up 20 km x 15 km grid in EPSG:7851
EMPTY_ROWS = 2  # the two northern rows have no score, like sea or missing land
HOT = (12, 11)  # row, column of the made-up best cell
VERSION = "synthetic-test-fixture-0"
TO_WGS = Transformer.from_crs("EPSG:7851", 4326, always_xy=True)
EVIDENCE = (("dist_fault_m", "Distance to the nearest fault", "structure", 420.0, 0.30),
            ("mag_tilt", "Magnetic tilt angle", "geophysics", 0.8, -0.12),
            ("mafic_share", "Share of mafic rock", "geology", 0.6, 0.05))
CONTRACT_PROPS = {"target_id", "rank", "kind", "score_max", "score_mean", "n_cells", "area_km2", "lon", "lat",
                  "bbox", "uncertainty", "ood_share", "coverage", "data_quality", "known_gold_inside",
                  "nearest_known_gold_km", "drillholes_within_2km", "tenements", "evidence",
                  "recommended_next_step", "model_version"}


def cell_lonlat(r: int, c: int) -> tuple[float, float]:
    return TO_WGS.transform(X0 + (c + 0.5) * CELL, Y1 - (r + 0.5) * CELL)


def block_bbox(r0: int, r1: int, c0: int, c1: int) -> list[float]:
    """West, south, east, north of a block of cells (rows r0..r1 and columns c0..c1, both ends included)."""
    xs, ys = [X0 + c0 * CELL, X0 + (c1 + 1) * CELL], [Y1 - (r1 + 1) * CELL, Y1 - r0 * CELL]
    lon, lat = TO_WGS.transform([xs[0], xs[1], xs[0], xs[1]], [ys[0], ys[0], ys[1], ys[1]])
    return [min(lon), min(lat), max(lon), max(lat)]


def synthetic_cells(version: str = VERSION) -> pd.DataFrame:
    r, c = np.divmod(np.arange(NROW * NCOL), NCOL)
    keep = r >= EMPTY_ROWS
    r, c = r[keep], c[keep]
    x, y = X0 + (c + 0.5) * CELL, Y1 - (r + 0.5) * CELL
    lon, lat = TO_WGS.transform(x, y)
    near = -np.hypot(r - HOT[0], c - HOT[1])  # closer to the made-up hot spot = higher rank
    score = pd.Series(near).rank(method="first").to_numpy() - 1
    rng = np.random.default_rng(0)
    return pd.DataFrame({
        "cell_id": r * NCOL + c, "x": x, "y": y, "lon": lon, "lat": lat, "score": score / (len(r) - 1),
        "bag_rank_std": rng.uniform(0, 0.3, len(r)), "ood_share": rng.uniform(0, 0.2, len(r)),
        "coverage": rng.uniform(0.5, 1, len(r)), "model": "synthetic", "model_version": version})


def synthetic_target(cells: pd.DataFrame, n: int, kind: str, rows: tuple[int, int], cols: tuple[int, int],
                     uncertainty: float, **over) -> dict:
    r, c = np.divmod(cells.cell_id.to_numpy(), NCOL)
    inside = cells[(r >= rows[0]) & (r <= rows[1]) & (c >= cols[0]) & (c <= cols[1])]
    best = inside.sort_values("score").iloc[-1]
    b = block_bbox(*rows, *cols)
    props = {
        "target_id": f"EM-T{n:04d}", "rank": n, "kind": kind, "score_max": float(inside.score.max()),
        "score_mean": float(inside.score.mean()), "n_cells": len(inside), "area_km2": len(inside) * 0.25,
        "lon": float(best.lon), "lat": float(best.lat), "bbox": b, "uncertainty": uncertainty,
        "ood_share": 0.04, "coverage": 0.9, "data_quality": "good", "known_gold_inside": 0,
        "nearest_known_gold_km": 3.5, "drillholes_within_2km": 12, "tenements": ["E 00/0001 (synthetic)"],
        "evidence": [dict(feature=f, label=lab, group=g, value=v, contribution=k) for f, lab, g, v, k in EVIDENCE],
        "recommended_next_step": "SYNTHETIC TEST FIXTURE. Not a real recommendation.", "model_version": VERSION,
    } | over
    return {"type": "Feature", "id": props["target_id"], "properties": props,
            "geometry": json.loads(gpd.GeoSeries([box(*b)]).to_json())["features"][0]["geometry"]}


def write_raster(path: Path, cells: pd.DataFrame, col: str) -> None:
    a = np.full(NROW * NCOL, np.nan, dtype="float32")
    a[cells.cell_id.to_numpy()] = cells[col].to_numpy()
    with rasterio.open(path, "w", driver="GTiff", height=NROW, width=NCOL, count=1, dtype="float32", crs="EPSG:7851",
                       transform=Affine(CELL, 0, X0, 0, -CELL, Y1), nodata=np.nan) as dst:
        dst.write(a.reshape(NROW, NCOL), 1)


def points(rows: list[dict]) -> gpd.GeoDataFrame:
    d = pd.DataFrame(rows)
    return gpd.GeoDataFrame(d, geometry=[Point(xy) for xy in zip(d.lon, d.lat, strict=True)], crs=4326)


def build_synthetic(root: Path) -> dict:
    """Write one small synthetic file for every item of the contract. Returns what the tests need to know."""
    paths = {k: root / k for k in ("predictions", "targets", "maps", "processed")} | {
        "frontend": root / "dist", "regions": root / "regions"}
    for k in ("predictions", "targets", "maps", "processed"):
        paths[k].mkdir(parents=True)
    cells = synthetic_cells()
    cells.to_parquet(paths["predictions"] / "prospectivity_500m.parquet", index=False)
    top = cells.sort_values("score", ascending=False).head(50)
    ev = pd.DataFrame([dict(cell_id=int(i), feature=f, label=lab, group=g, value=v, contribution=k)
                       for i in top.cell_id for f, lab, g, v, k in EVIDENCE])
    ev.to_parquet(paths["predictions"] / "evidence_500m.parquet", index=False)
    for name, col in (("prospectivity", "score"), ("uncertainty", "bag_rank_std"),
                      ("out_of_distribution", "ood_share"), ("coverage", "coverage")):
        write_raster(paths["maps"] / f"{name}_500m.tif", cells, col)

    targets = [
        synthetic_target(cells, 1, "greenfield", (11, 13), (10, 12), 0.05),
        synthetic_target(cells, 2, "extension", (20, 22), (30, 33), 0.12, known_gold_inside=1,
                         nearest_known_gold_km=0.0, data_quality="fair"),
        synthetic_target(cells, 3, "greenfield", (5, 6), (2, 3), 0.31, tenements=[], evidence=[],
                         nearest_known_gold_km=float("nan"), data_quality="poor"),
    ]
    assert targets[0]["properties"]["score_max"] == 1.0 and all(t["properties"]["score_max"] < 0.9 for t in targets[1:])
    (paths["targets"] / "targets.geojson").write_text(json.dumps(  # NaN on purpose: the API must send null
        {"type": "FeatureCollection", "note": "SYNTHETIC TEST FIXTURE", "features": targets[::-1]}))

    gx, gy = cell_lonlat(21, 31)  # inside target 2
    ax, ay = cell_lonlat(3, 20)
    site = dict(site_type="Mine", site_subtype="Openpit", target_commodity="GOLD", record_class="mine", coord_flag="ok")
    deposits = points([
        site | dict(site_code="SYN001", site_title="Synthetic Pit One", lon=gx, lat=gy),
        site | dict(site_code="SYN002", site_title="Synthetic Pit Two", lon=ax, lat=ay),
        site | dict(site_code="SYN003", site_title="Synthetic Deposit", lon=ax + 0.01, lat=ay, site_type="Deposit",
                    site_subtype="Unspecified", record_class="confirmed_deposit"),
        site | dict(site_code="SYN004", site_title="Synthetic Nickel", lon=ax, lat=ay - 0.01,
                    target_commodity="NICKEL"),
        site | dict(site_code="SYN005", site_title="Synthetic Far Away", lon=118.0, lat=-27.0),
    ])
    deposits.to_parquet(paths["processed"] / "mineral_deposits.parquet")
    points([
        site | dict(site_code="SYN101", site_title="Synthetic Prospect", lon=ax - 0.01, lat=ay, site_type="Prospect",
                    record_class="occurrence_or_prospect"),
        site | dict(site_code="SYN102", site_title="Synthetic Tailings", lon=ax - 0.02, lat=ay,
                    site_type="Infrastructure", record_class="infrastructure_or_surface_working"),
    ]).to_parquet(paths["processed"] / "mineral_occurrences.parquet")

    geochem = points([dict(sampleid=f"SYN-G{i}", sampletype="Soil", lon=cell_lonlat(8 + i, 8 + i)[0],
                           lat=cell_lonlat(8 + i, 8 + i)[1], coord_flag="ok") for i in range(5)])
    geochem["au_ppm"], geochem["au_dl_ppm"] = [0.5, np.nan, np.nan, 2.0, 0.01], [np.nan, 0.001, np.nan, np.nan, np.nan]
    geochem["au_qualifier"] = pd.array(["=", "<", None, "=", "="], dtype="string")
    geochem["as_ppm"], geochem["as_dl_ppm"] = [10.0, 20.0, np.nan, np.nan, 5.0], [np.nan] * 5
    geochem["as_qualifier"] = pd.array(["=", "=", None, None, "="], dtype="string")
    geochem.to_parquet(paths["processed"] / "surface_geochemistry.parquet")

    rng = np.random.default_rng(1)
    w, s, e, n = block_bbox(EMPTY_ROWS, NROW - 1, 0, NCOL - 1)
    holes = points([dict(collarid=i + 1, holetype="RC" if i % 2 else "RAB", maxdepth=float(20 + i),
                         lon=rng.uniform(w, e), lat=rng.uniform(s, n), coord_flag="ok") for i in range(200)])
    holes.loc[0, "coord_flag"] = "swapped"  # a flagged position must never be drawn
    holes.to_parquet(paths["processed"] / "drillhole_collars.parquet")

    units = gpd.GeoDataFrame(
        dict(code=["SYN-b", "SYN-g", "SYN-far"], unitname=["Synthetic greenstone", "Synthetic granite", "Far away"],
             lith_class=["mafic_volcanic", "granite", "sedimentary"], descriptn=["made up"] * 3),
        geometry=[box(*block_bbox(2, 29, 0, 19)), box(*block_bbox(2, 29, 20, 39)), box(117.0, -27.5, 117.5, -27.0)],
        crs=4326)
    units.to_parquet(paths["processed"] / "geological_units.parquet")
    faults = gpd.GeoDataFrame(
        dict(feature=["Fault or shear zone", "Fold axis"], structure_class=["fault", "fold"]),
        geometry=[LineString([cell_lonlat(5, 5), cell_lonlat(25, 35)]), LineString([(117.0, -27.0), (117.2, -27.2)])],
        crs=4326)
    faults.to_parquet(paths["processed"] / "geological_faults.parquet")
    return dict(paths=paths, cells=cells, targets=targets, grid_bbox=[w, s, e, n])


@pytest.fixture(scope="module")
def data(tmp_path_factory) -> dict:
    return build_synthetic(tmp_path_factory.mktemp("synthetic_fixture"))


@pytest.fixture(scope="module")
def client(data) -> TestClient:
    return TestClient(create_app(data["paths"]))


def bbox_str(b) -> str:
    return ",".join(f"{v:.6f}" for v in b)


def feature_ids(r, key: str) -> list:
    assert r.status_code == 200, r.text
    return [f["properties"][key] for f in r.json()["features"]]


# ---- overview ----------------------------------------------------------------------------------------------------

def test_meta(client, data):
    m = client.get("/api/meta").json()
    assert m["name"] == "Earthmine" and m["cell_m"] == 500 and m["crs"] == "EPSG:7851"
    assert m["disclaimer"] == ("Relative prospectivity ranking for research. Not a probability of discovery, "
                               "a resource estimate or drilling advice.")
    assert m["model_version"] == VERSION
    assert m["counts"] == {"cells": len(data["cells"]), "targets": 3, "deposits": 4}  # 4 gold sites; nickel left out
    assert m["bbox"] == pytest.approx([data["cells"].lon.min(), data["cells"].lat.min(), data["cells"].lon.max(),
                                       data["cells"].lat.max()], abs=1e-5)
    a = m["available"]
    assert all(isinstance(v, bool) for v in a.values())
    assert a["predictions"] and a["targets"] and a["deposits"] and a["evidence"] and a["prospectivity"]
    assert a["tenements"] is False


def test_layers_and_png(client, data):
    listed = client.get("/api/layers").json()
    assert [x["id"] for x in listed] == ["prospectivity", "uncertainty", "out_of_distribution", "coverage"]
    w, s, e, n = block_bbox(0, NROW - 1, 0, NCOL - 1)
    for layer in listed:
        tl, tr, br, bl = layer["bounds"]
        assert tl[0] == bl[0] < tr[0] == br[0] and bl[1] == br[1] < tl[1] == tr[1]  # TL, TR, BR, BL
        assert tl[0] <= w + 1e-4 and br[0] >= e - 1e-4 and br[1] <= s + 1e-4 and tl[1] >= n - 1e-4
        assert tl[0] > w - 0.02 and br[0] < e + 0.02  # and it hugs the raster
        leg = layer["legend"]
        assert leg["min"] < leg["max"] and leg["label"] and len(leg["colors"]) >= 5
        assert all(c.startswith("#") and len(c) == 7 for c in leg["colors"])
        assert layer["title"] and layer["description"]
        r = client.get(f"/api/layers/{layer['id']}/image.png")
        assert r.status_code == 200 and r.headers["content-type"] == "image/png"
        assert r.content[:8] == b"\x89PNG\r\n\x1a\n"
        assert client.get(layer["image"]).content == r.content
    assert listed[0]["legend"]["min"] == 0 and listed[0]["legend"]["max"] == 1
    assert listed[1]["legend"]["max"] <= 0.3  # scaled to the data, not to the full 0 to 0.5 range


def test_png_colours_sit_in_the_right_place(client, data):
    layer = client.get("/api/layers").json()[0]
    img = imread(io.BytesIO(client.get("/api/layers/prospectivity/image.png").content), format="png")
    assert img.shape[2] == 4 and set(np.unique(img[..., 3])) == {0.0, 1.0}
    merc = Transformer.from_crs(4326, 3857, always_xy=True)
    (x0, y1), (x1, y0) = merc.transform(*layer["bounds"][0]), merc.transform(*layer["bounds"][2])

    def pixel(lon, lat):
        x, y = merc.transform(lon, lat)
        return img[int((y1 - y) / (y1 - y0) * img.shape[0]), int((x - x0) / (x1 - x0) * img.shape[1])]

    cells = data["cells"].sort_values("score")
    viridis = matplotlib.colormaps["viridis"]
    best, worst = pixel(cells.lon.iloc[-1], cells.lat.iloc[-1]), pixel(cells.lon.iloc[0], cells.lat.iloc[0])
    assert best[3] == 1 and np.allclose(best[:3], viridis(1.0)[:3], atol=0.02)  # yellow at the hot spot
    assert worst[3] == 1 and np.allclose(worst[:3], viridis(0.0)[:3], atol=0.02)  # dark purple far from it
    assert pixel(*cell_lonlat(0, 20))[3] == 0  # see-through where the raster has no data


def test_png_is_cached_and_unknown_layer_is_404(client):
    r = client.get("/api/layers/prospectivity/image.png")
    for sent in (r.headers["etag"], "W/" + r.headers["etag"]):
        again = client.get("/api/layers/prospectivity/image.png", headers={"If-None-Match": sent})
        assert again.status_code == 304 and again.content == b""
    assert client.get("/api/layers/prospectivity/image.png", headers={"If-None-Match": '"old"'}).status_code == 200
    r = client.get("/api/layers/gold_fever/image.png")
    assert r.status_code == 404 and "gold_fever" in r.json()["detail"]


# ---- model output ------------------------------------------------------------------------------------------------

def test_cells_default_order_and_properties(client, data):
    j = client.get("/api/cells").json()
    assert j["type"] == "FeatureCollection" and j["truncated"] is False
    assert len(j["features"]) == len(data["cells"]) == j["matched"]
    scores = [f["properties"]["score"] for f in j["features"]]
    assert scores == sorted(scores, reverse=True) and scores[0] == 1.0
    f = j["features"][0]
    assert set(f["properties"]) == {"cell_id", "score", "uncertainty", "ood_share", "coverage"}
    assert f["properties"]["cell_id"] == HOT[0] * NCOL + HOT[1]
    assert f["geometry"]["coordinates"] == pytest.approx(cell_lonlat(*HOT), abs=1e-6)
    row = data["cells"].set_index("cell_id").loc[f["properties"]["cell_id"]]
    assert f["properties"]["uncertainty"] == pytest.approx(row.bag_rank_std, abs=1e-6)


def test_cells_filters_and_truncation(client, data):
    cells = data["cells"]
    j = client.get("/api/cells", params={"limit": 7}).json()
    assert len(j["features"]) == 7 and j["truncated"] is True and j["matched"] == len(cells)
    assert [f["properties"]["score"] for f in j["features"]] == pytest.approx(
        cells.score.sort_values(ascending=False).head(7).tolist(), abs=1e-6)

    ids = feature_ids(client.get("/api/cells", params={"min_score": 0.95}), "cell_id")
    assert sorted(ids) == sorted(cells[cells.score >= 0.95].cell_id)

    ids = feature_ids(client.get("/api/cells", params={"max_uncertainty": 0.1}), "cell_id")
    assert sorted(ids) == sorted(cells[cells.bag_rank_std <= 0.1].cell_id) and 0 < len(ids) < len(cells)

    b = block_bbox(10, 14, 9, 13)
    ids = feature_ids(client.get("/api/cells", params={"bbox": bbox_str(b), "min_score": 0.5}), "cell_id")
    want = cells[(cells.lon >= b[0]) & (cells.lon <= b[2]) & (cells.lat >= b[1]) & (cells.lat <= b[3])
                 & (cells.score >= 0.5)]
    assert sorted(ids) == sorted(want.cell_id) and len(ids) == 25


@pytest.mark.parametrize("query", ["bbox=1,2,3", "bbox=a,b,c,d", "bbox=122,-30,121,-31", "bbox=0,0,0,95",
                                   "min_score=2", "max_uncertainty=-1", "limit=0", "limit=10000000"])
def test_cells_bad_input_is_422(client, query):
    r = client.get(f"/api/cells?{query}")
    assert r.status_code == 422 and isinstance(r.json()["detail"], str)


def test_one_cell_with_evidence(client, data):
    best = HOT[0] * NCOL + HOT[1]
    j = client.get(f"/api/cells/{best}").json()
    assert set(j) == {"cell_id", "lon", "lat", "score", "uncertainty", "ood_share", "coverage", "evidence"}
    assert j["cell_id"] == best and j["score"] == 1.0
    assert (j["lon"], j["lat"]) == pytest.approx(cell_lonlat(*HOT), abs=1e-9)
    assert [e["feature"] for e in j["evidence"]] == ["dist_fault_m", "mag_tilt", "mafic_share"]  # strongest first
    assert j["evidence"][0] == {"feature": "dist_fault_m", "label": "Distance to the nearest fault",
                                "group": "structure", "value": 420.0, "contribution": 0.30}
    worst = int(data["cells"].sort_values("score").cell_id.iloc[0])
    assert client.get(f"/api/cells/{worst}").json()["evidence"] == []  # no evidence rows for this cell
    r = client.get("/api/cells/5")  # an empty cell of the grid
    assert r.status_code == 404 and "5" in r.json()["detail"]
    assert client.get("/api/cells/not-a-number").status_code == 422


def test_targets_list_and_filters(client, data):
    j = client.get("/api/targets").json()
    assert j["type"] == "FeatureCollection"
    assert [f["properties"]["target_id"] for f in j["features"]] == ["EM-T0001", "EM-T0002", "EM-T0003"]
    for f in j["features"]:
        assert set(f["properties"]) == CONTRACT_PROPS and f["geometry"]["type"] == "Polygon"
    assert j["features"][2]["properties"]["nearest_known_gold_km"] is None  # NaN in the file comes out as null

    assert feature_ids(client.get("/api/targets?kind=extension"), "target_id") == ["EM-T0002"]
    assert feature_ids(client.get("/api/targets?kind=greenfield"), "target_id") == ["EM-T0001", "EM-T0003"]
    assert feature_ids(client.get("/api/targets?min_score=0.9"), "target_id") == ["EM-T0001"]
    assert feature_ids(client.get("/api/targets?max_uncertainty=0.2"), "target_id") == ["EM-T0001", "EM-T0002"]
    assert feature_ids(client.get("/api/targets?max_uncertainty=0.2&kind=extension&min_score=0.9"), "target_id") == []
    around_2 = bbox_str(block_bbox(19, 23, 29, 34))
    assert feature_ids(client.get("/api/targets", params={"bbox": around_2}), "target_id") == ["EM-T0002"]
    r = client.get("/api/targets?kind=brownfield")
    assert r.status_code == 422 and "greenfield" in r.json()["detail"]
    assert client.get("/api/targets?bbox=nonsense").status_code == 422


def test_one_target(client, data):
    f = client.get("/api/targets/EM-T0002").json()
    assert f["type"] == "Feature" and f["properties"]["kind"] == "extension" and f["properties"]["rank"] == 2
    assert f["id"] == "EM-T0002" and f["geometry"]["type"] == "Polygon"
    assert f["properties"]["evidence"][0]["label"] == "Distance to the nearest fault"
    r = client.get("/api/targets/EM-T9999")
    assert r.status_code == 404 and "EM-T9999" in r.json()["detail"]


# ---- public records ----------------------------------------------------------------------------------------------

def test_deposits_gold_by_default_and_never_mixed_with_targets(client):
    j = client.get("/api/deposits").json()
    assert sorted(f["properties"]["site_code"] for f in j["features"]) == ["SYN001", "SYN002", "SYN003", "SYN005"]
    assert j["truncated"] is False
    for f in j["features"]:
        assert set(f["properties"]) == {"site_code", "name", "site_type", "site_subtype", "record_class", "commodity"}
        assert f["properties"]["commodity"] == "GOLD" and f["geometry"]["type"] == "Point"
    one = next(f for f in j["features"] if f["properties"]["site_code"] == "SYN003")
    assert one["properties"] == {"site_code": "SYN003", "name": "Synthetic Deposit", "site_type": "Deposit",
                                 "site_subtype": "Unspecified", "record_class": "confirmed_deposit",
                                 "commodity": "GOLD"}
    target_ids = feature_ids(client.get("/api/targets"), "target_id")
    assert all("target_id" not in f["properties"] for f in j["features"])
    assert not set(target_ids) & {f["properties"]["site_code"] for f in j["features"]}
    assert all("site_code" not in f["properties"] for f in client.get("/api/targets").json()["features"])


def test_deposits_filters(client, data):
    codes = feature_ids(client.get("/api/deposits?commodity=all"), "site_code")
    assert sorted(codes) == ["SYN001", "SYN002", "SYN003", "SYN004", "SYN005"]
    assert feature_ids(client.get("/api/deposits?commodity=nickel"), "site_code") == ["SYN004"]
    assert feature_ids(client.get("/api/deposits?record_class=confirmed_deposit"), "site_code") == ["SYN003"]
    codes = feature_ids(client.get("/api/deposits?record_class=mine,confirmed_deposit"), "site_code")
    assert sorted(codes) == ["SYN001", "SYN002", "SYN003", "SYN005"]
    assert feature_ids(client.get("/api/deposits?record_class=occurrence_or_prospect"), "site_code") == ["SYN101"]
    assert len(feature_ids(client.get("/api/deposits?record_class=all"), "site_code")) == 6
    codes = feature_ids(client.get("/api/deposits", params={"bbox": bbox_str(data["grid_bbox"])}), "site_code")
    assert sorted(codes) == ["SYN001", "SYN002", "SYN003"]  # the far-away site is outside the box
    j = client.get("/api/deposits?limit=2").json()
    assert len(j["features"]) == 2 and j["truncated"] is True and j["matched"] == 4


def test_geochem(client, data):
    j = client.get("/api/geochem").json()
    assert j["element"] == "au" and j["truncated"] is False
    props = [f["properties"] for f in j["features"]]
    assert [p["sampleid"] for p in props] == ["SYN-G3", "SYN-G0", "SYN-G4", "SYN-G1"]  # highest first; G2 untested
    assert [p["value_ppm"] for p in props] == [2.0, 0.5, 0.01, None]
    assert [p["qualifier"] for p in props] == ["=", "=", "=", "<"]
    assert props[-1]["detection_limit_ppm"] == 0.001 and props[0]["sampletype"] == "Soil"
    assert {"sampleid", "sampletype", "value_ppm", "qualifier"} <= set(props[0])

    arsenic = client.get("/api/geochem?element=AS").json()
    assert [f["properties"]["value_ppm"] for f in arsenic["features"]] == [20.0, 10.0, 5.0]
    near = bbox_str([*cell_lonlat(9, 8), *cell_lonlat(7, 10)])
    one = client.get("/api/geochem", params={"bbox": near})
    assert feature_ids(one, "sampleid") == ["SYN-G0"]
    r = client.get("/api/geochem?element=unobtainium")
    assert r.status_code == 422 and "au" in r.json()["detail"]
    j = client.get("/api/geochem?limit=1").json()
    assert len(j["features"]) == 1 and j["truncated"] is True


def test_drillholes_need_a_bbox_and_respect_the_limit(client, data):
    r = client.get("/api/drillholes")
    assert r.status_code == 422 and "bbox" in r.json()["detail"]
    everything = bbox_str([d + pad for d, pad in zip(data["grid_bbox"], (-1, -1, 1, 1), strict=True)])
    j = client.get("/api/drillholes", params={"bbox": everything}).json()
    assert len(j["features"]) == 199 and j["truncated"] is False  # 200 made, one has a flagged position
    assert 1 not in [f["properties"]["collarid"] for f in j["features"]]
    assert set(j["features"][0]["properties"]) == {"collarid", "holetype", "maxdepth"}
    assert j["features"][0]["properties"] == {"collarid": 2, "holetype": "RC", "maxdepth": 21.0}
    j = client.get("/api/drillholes", params={"bbox": everything, "limit": 20}).json()
    assert len(j["features"]) == 20 and j["truncated"] is True and j["matched"] == 199
    w, s, e, n = data["grid_bbox"]
    half = client.get("/api/drillholes", params={"bbox": bbox_str([w, s, (w + e) / 2, n])}).json()
    assert 0 < len(half["features"]) < 199
    assert all(f["geometry"]["coordinates"][0] <= (w + e) / 2 for f in half["features"])


def test_geology(client, data):
    r = client.get("/api/geology?layer=units")
    assert r.status_code == 422 and "bbox" in r.json()["detail"]
    grid = bbox_str(data["grid_bbox"])
    j = client.get("/api/geology", params={"layer": "units", "bbox": grid}).json()
    assert sorted(f["properties"]["code"] for f in j["features"]) == ["SYN-b", "SYN-g"]
    assert set(j["features"][0]["properties"]) == {"code", "unitname", "lith_class"}
    assert all(f["geometry"]["type"] == "Polygon" for f in j["features"]) and j["truncated"] is False
    west = bbox_str(block_bbox(10, 12, 2, 4))
    assert feature_ids(client.get("/api/geology", params={"bbox": west}), "lith_class") == ["mafic_volcanic"]
    j = client.get("/api/geology", params={"layer": "units", "bbox": "116,-32,123,-26", "limit": 1}).json()
    assert j["truncated"] is True and j["matched"] == 3  # over the limit, the largest shape is kept
    assert [f["properties"]["code"] for f in j["features"]] == ["SYN-far"]

    j = client.get("/api/geology", params={"layer": "faults", "bbox": grid}).json()
    assert [f["properties"] for f in j["features"]] == [{"feature": "Fault or shear zone", "structure_class": "fault"}]
    assert j["features"][0]["geometry"]["type"] == "LineString"
    r = client.get("/api/geology", params={"layer": "dykes", "bbox": grid})
    assert r.status_code == 422 and "units" in r.json()["detail"]


def test_tenements_empty_until_ingested(tmp_path):
    d = build_synthetic(tmp_path / "fx")
    c = TestClient(create_app(d["paths"]))
    j = c.get("/api/tenements").json()
    assert j == {"type": "FeatureCollection", "available": False, "truncated": False, "matched": 0, "returned": 0,
                 "features": []}
    table = d["paths"]["processed"] / "mining_tenements.parquet"
    pd.DataFrame({"tenement_id": pd.Series([], dtype="str")}).to_parquet(table)  # a table with no shapes yet
    assert c.get("/api/tenements").json()["features"] == []
    gpd.GeoDataFrame(dict(tenement_id=["E 00/0001 (synthetic)", "M 00/0002 (synthetic)"]),
                     geometry=[box(*block_bbox(10, 14, 9, 13)), box(117.0, -27.5, 117.5, -27.0)],
                     crs=4326).to_parquet(table)
    j = c.get("/api/tenements").json()
    assert j["available"] is True and len(j["features"]) == 2
    j = c.get("/api/tenements", params={"bbox": bbox_str(d["grid_bbox"])}).json()
    assert [f["properties"]["tenement_id"] for f in j["features"]] == ["E 00/0001 (synthetic)"]
    assert c.get("/api/meta").json()["available"]["tenements"] is True


# ---- exports -----------------------------------------------------------------------------------------------------

def test_export_csv(client):
    r = client.get("/api/export/targets.csv")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    assert "earthmine_targets.csv" in r.headers["content-disposition"]
    rows = list(csv.DictReader(io.StringIO(r.content.decode("utf-8"))))
    assert [x["target_id"] for x in rows] == ["EM-T0001", "EM-T0002", "EM-T0003"]
    assert float(rows[0]["score_max"]) == 1.0 and rows[1]["kind"] == "extension" and rows[0]["rank"] == "1"
    assert float(rows[0]["bbox_west"]) < float(rows[0]["bbox_east"])
    assert rows[0]["tenements"] == "E 00/0001 (synthetic)" and rows[2]["tenements"] == ""
    assert rows[0]["evidence"].startswith("Distance to the nearest fault (+0.300)")
    assert rows[2]["nearest_known_gold_km"] == "" and all(x["disclaimer"] == DISCLAIMER for x in rows)
    table = pd.read_csv(io.BytesIO(r.content))
    assert len(table) == 3 and table.score_max.dtype == float
    only = list(csv.DictReader(io.StringIO(client.get("/api/export/targets.csv?kind=extension").text)))
    assert [x["target_id"] for x in only] == ["EM-T0002"]


def test_export_geojson(client):
    r = client.get("/api/export/targets.geojson")
    assert r.status_code == 200 and "earthmine_targets.geojson" in r.headers["content-disposition"]
    j = json.loads(r.content)
    assert j["type"] == "FeatureCollection" and len(j["features"]) == 3 and j["disclaimer"] == DISCLAIMER
    g = gpd.read_file(io.BytesIO(r.content))
    assert len(g) == 3 and g.crs.to_epsg() == 4326 and (g.geom_type == "Polygon").all()


def test_export_geoparquet(client):
    r = client.get("/api/export/targets.parquet")
    assert r.status_code == 200 and "earthmine_targets.parquet" in r.headers["content-disposition"]
    g = gpd.read_parquet(io.BytesIO(r.content))
    assert len(g) == 3 and g.crs.to_epsg() == 4326 and (g.geom_type == "Polygon").all()
    assert CONTRACT_PROPS <= set(g.columns)
    assert g.target_id.tolist() == ["EM-T0001", "EM-T0002", "EM-T0003"] and g.score_max.iloc[0] == 1.0
    assert list(g.tenements.iloc[0]) == ["E 00/0001 (synthetic)"] and len(g.tenements.iloc[2]) == 0
    assert json.loads(g.evidence.iloc[0])[0]["feature"] == "dist_fault_m"
    assert pd.isna(g.nearest_known_gold_km.iloc[2])
    meta = pq.read_schema(io.BytesIO(r.content)).metadata
    assert meta[b"earthmine_disclaimer"].decode() == DISCLAIMER and b"geo" in meta
    none = client.get("/api/export/targets.parquet?kind=extension&min_score=0.99")
    assert none.status_code == 200 and len(gpd.read_parquet(io.BytesIO(none.content))) == 0


def test_export_tif(client, data):
    r = client.get("/api/export/prospectivity.tif")
    assert r.status_code == 200 and r.headers["content-type"] == "image/tiff"
    with rasterio.MemoryFile(r.content) as mem, mem.open() as src:
        assert src.crs.to_epsg() == 7851 and (src.height, src.width) == (NROW, NCOL) and src.dtypes[0] == "float32"
        a = src.read(1)
    assert np.isnan(a[:EMPTY_ROWS]).all() and np.nanmax(a) == 1.0 and a[HOT] == 1.0


def test_export_pdfs(client):
    r = client.get("/api/export/report.pdf")
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf"
    assert r.content[:5] == b"%PDF-" and b"%%EOF" in r.content[-64:] and b"/Count 2" in r.content  # two pages
    assert client.get("/api/export/report.pdf").content == r.content  # served from the cache the second time
    for tid in ("EM-T0001", "EM-T0003"):  # the third has no evidence, no tenements and a missing number
        r = client.get(f"/api/export/targets/{tid}.pdf")
        assert r.status_code == 200 and r.headers["content-type"] == "application/pdf"
        assert r.content[:5] == b"%PDF-" and b"/Count 1" in r.content and tid in r.headers["content-disposition"]
    r = client.get("/api/export/targets/EM-T9999.pdf")
    assert r.status_code == 404 and "EM-T9999" in r.json()["detail"]


def test_pdfs_still_work_with_only_the_targets_file(tmp_path):
    d = build_synthetic(tmp_path / "fx")
    for folder in ("predictions", "maps", "processed"):
        for f in d["paths"][folder].iterdir():
            f.unlink()
    c = TestClient(create_app(d["paths"]))
    assert c.get("/api/export/report.pdf").content[:5] == b"%PDF-"
    assert c.get("/api/export/targets/EM-T0002.pdf").content[:5] == b"%PDF-"


# ---- missing, broken and changing files --------------------------------------------------------------------------

def test_missing_files_give_503_and_meta_still_answers(tmp_path):
    empty = {k: tmp_path / k for k in ("predictions", "targets", "maps", "processed", "frontend")}
    c = TestClient(create_app(empty))
    box_q = "bbox=121,-31,122,-30"
    for url in ("/api/cells", "/api/cells/1", "/api/targets", "/api/targets/EM-T0001", "/api/deposits",
                "/api/geochem", f"/api/drillholes?{box_q}", f"/api/geology?{box_q}",
                f"/api/geology?layer=faults&{box_q}", "/api/layers/prospectivity/image.png",
                "/api/export/targets.csv", "/api/export/targets.geojson", "/api/export/targets.parquet",
                "/api/export/prospectivity.tif", "/api/export/report.pdf", "/api/export/targets/EM-T0001.pdf"):
        r = c.get(url)
        assert r.status_code == 503, url
        detail = r.json()["detail"]
        assert "not available" in detail and ("has not been produced yet" in detail), url
        assert str(tmp_path) not in detail  # folder names on this machine stay private
    m = c.get("/api/meta")
    assert m.status_code == 200
    m = m.json()
    assert m["disclaimer"] == DISCLAIMER and m["counts"] == {"cells": 0, "targets": 0, "deposits": 0}
    assert not any(m["available"].values()) and m["model_version"] is None
    assert c.get("/api/layers").json() == []
    assert c.get("/api/tenements").json()["features"] == []
    assert c.get("/").json()["meta"] == "/api/meta"  # no built web page: a pointer to the API instead


def test_broken_files_give_503_not_a_crash(tmp_path):
    d = build_synthetic(tmp_path / "fx")
    c = TestClient(create_app(d["paths"]))
    scores = d["paths"]["predictions"] / "prospectivity_500m.parquet"
    scores.write_bytes(b"this is not a parquet file")
    r = c.get("/api/cells")
    assert r.status_code == 503 and "could not be read" in r.json()["detail"]
    d["cells"].drop(columns="score").to_parquet(scores, index=False)
    r = c.get("/api/cells")
    assert r.status_code == 503 and "missing columns: score" in r.json()["detail"]
    (d["paths"]["targets"] / "targets.geojson").write_text('{"type": "FeatureCollection", "features": [')
    assert c.get("/api/targets").status_code == 503
    (d["paths"]["maps"] / "uncertainty_500m.tif").write_bytes(b"not a tiff")
    assert c.get("/api/layers/uncertainty/image.png").status_code == 503
    assert [x["id"] for x in c.get("/api/layers").json()] == ["prospectivity", "out_of_distribution", "coverage"]
    m = c.get("/api/meta").json()
    assert m["available"]["predictions"] is False and m["available"]["targets"] is False
    assert c.get("/api/deposits").status_code == 200  # the rest keeps working


def test_files_are_read_again_when_they_change(tmp_path):
    d = build_synthetic(tmp_path / "fx")
    c = TestClient(create_app(d["paths"]))
    assert c.get("/api/meta").json()["model_version"] == VERSION
    first_png = c.get("/api/layers/coverage/image.png")
    scores = d["paths"]["predictions"] / "prospectivity_500m.parquet"
    smaller = synthetic_cells("synthetic-test-fixture-1").head(100)
    smaller.to_parquet(scores, index=False)
    m = c.get("/api/meta").json()
    assert m["model_version"] == "synthetic-test-fixture-1" and m["counts"]["cells"] == 100
    assert len(c.get("/api/cells").json()["features"]) == 100
    tif = d["paths"]["maps"] / "coverage_500m.tif"
    write_raster(tif, d["cells"].assign(coverage=0.25), "coverage")
    os.utime(tif, ns=(tif.stat().st_atime_ns, tif.stat().st_mtime_ns + 5_000_000_000))
    second_png = c.get("/api/layers/coverage/image.png")
    assert second_png.headers["etag"] != first_png.headers["etag"] and second_png.content != first_png.content


# ---- app wiring --------------------------------------------------------------------------------------------------

def test_cors_for_the_dev_frontend(client):
    r = client.get("/api/meta", headers={"Origin": "http://localhost:5173"})
    assert r.headers["access-control-allow-origin"] == "http://localhost:5173"
    r = client.get("/api/meta", headers={"Origin": "http://evil.example"})
    assert "access-control-allow-origin" not in r.headers
    pre = client.options("/api/cells", headers={"Origin": "http://localhost:5173",
                                                "Access-Control-Request-Method": "GET"})
    assert pre.status_code == 200 and pre.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_built_frontend_is_served_at_root(tmp_path):
    d = build_synthetic(tmp_path / "fx")
    dist = d["paths"]["frontend"]
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<html><body>SYNTHETIC FRONTEND</body></html>")
    (dist / "assets" / "app.js").write_text("console.log('synthetic')")
    c = TestClient(create_app(d["paths"]))
    assert "SYNTHETIC FRONTEND" in c.get("/").text
    assert "synthetic" in c.get("/assets/app.js").text
    assert "SYNTHETIC FRONTEND" in c.get("/targets/EM-T0001").text  # page routes fall back to index.html
    assert c.get("/assets/missing.js").status_code == 404  # a missing file is not answered with the page
    assert c.get("/api/meta").json()["counts"]["targets"] == 3  # the API still wins over the page
    r = c.get("/api/does-not-exist")
    assert r.status_code == 404 and "SYNTHETIC" not in r.text


def test_unknown_api_path_is_404_and_docs_exist(client):
    assert client.get("/api/does-not-exist").status_code == 404
    paths = client.get("/openapi.json").json()["paths"]
    for p in ("/api/meta", "/api/layers", "/api/layers/{layer_id}/image.png", "/api/cells", "/api/cells/{cell_id}",
              "/api/targets", "/api/targets/{target_id}", "/api/deposits", "/api/geochem", "/api/drillholes",
              "/api/geology", "/api/tenements", "/api/export/targets.csv", "/api/export/targets.geojson",
              "/api/export/targets.parquet", "/api/export/prospectivity.tif", "/api/export/report.pdf",
              "/api/export/targets/{target_id}.pdf"):
        assert p in paths, p


def test_path_overrides():
    assert Paths.coerce({"processed": "some/folder"}).processed == Path("some/folder")
    assert Paths.coerce(None).maps.name == "maps"
    with pytest.raises(ValueError, match="unknown path override"):
        Paths.coerce({"nowhere": "x"})


# ---- the user's own data: POST /api/analyse (same synthetic fixture) ------------------------------------------


def upload(client, name: str, body: bytes | str):
    return client.post("/api/analyse", params={"filename": name}, content=body if isinstance(body, bytes)
                       else body.encode())


def test_analyse_table_of_points(client, data):
    hot, cold, off = cell_lonlat(*HOT), cell_lonlat(28, 38), (118.0, -27.0)
    rows = ["Sample ID,Latitude,Longitude,Au_ppm", f"S1,{hot[1]},{hot[0]},2.5", f"S2,{cold[1]},{cold[0]},0.01",
            f"S3,{off[1]},{off[0]},0.2", "S4,,,0.3"]
    r = upload(client, "my samples.csv", "\n".join(rows))
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["kind"] == "points" and out["disclaimer"] == DISCLAIMER and out["model_version"] == VERSION
    assert out["summary"]["items"] == 3 and out["summary"]["scored"] == 2 and out["summary"]["not_scored"] == 1
    assert any("1 rows had no usable position" in n for n in out["notes"])
    by = {f["properties"]["name"]: f["properties"] for f in out["points"]["features"]}
    assert by["S1"]["score"] == 1.0 and by["S1"]["band"] == "very high" and by["S1"]["inside_target"] is True
    assert by["S1"]["nearest_target"] == "EM-T0001" and by["S1"]["cell_id"] == HOT[0] * NCOL + HOT[1]
    assert by["S2"]["score"] < 0.2 and by["S2"]["band"] == "low" and by["S2"]["inside_target"] is False
    assert by["S3"]["scored"] is False and by["S3"]["score"] is None and by["S3"]["band"] == "not scored"
    assert by["S1"]["Au_ppm"] == 2.5 and by["S1"]["nearest_known_gold_km"] > 0
    assert out["points"]["features"][0]["properties"]["name"] == "S1"  # best rank first


def test_analyse_reads_mga_and_swapped_columns(client):
    r, c = 15, 20
    x, y = X0 + (c + 0.5) * CELL, Y1 - (r + 0.5) * CELL
    out = upload(client, "grid.csv", f"hole,easting,northing\nH1,{x},{y}\n").json()
    assert out["points"]["features"][0]["properties"]["cell_id"] == r * NCOL + c
    assert any("MGA zone 51" in n for n in out["notes"])
    lon, lat = cell_lonlat(r, c)
    out = upload(client, "swapped.csv", f"id,lat,lon\nA,{lon},{lat}\n").json()  # the two columns the wrong way round
    assert out["points"]["features"][0]["properties"]["cell_id"] == r * NCOL + c
    assert any("swapped" in n for n in out["notes"])


def test_analyse_compares_number_columns_with_the_model(client, data):
    cells = data["cells"].sample(60, random_state=0)
    lines = ["lat,lon,as_ppm"] + [f"{la},{lo},{round(100 * s, 3)}"
                                  for la, lo, s in zip(cells.lat, cells.lon, cells.score, strict=True)]
    out = upload(client, "assays.csv", "\n".join(lines)).json()
    col = out["columns"][0]
    assert col["column"] == "as_ppm" and col["n"] == 60 and col["spearman"] > 0.99
    assert "Higher where the model ranks the land higher" in col["reading"]


def test_analyse_area(client, data):
    b = block_bbox(11, 13, 10, 12)  # the block of target 1: nine cells, the best cell among them
    gj = {"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {"name": "My lease"}, "geometry": {"type": "Polygon", "coordinates": [[
            [b[0], b[1]], [b[2], b[1]], [b[2], b[3]], [b[0], b[3]], [b[0], b[1]]]]}}]}
    r = upload(client, "lease.geojson", json.dumps(gj))
    assert r.status_code == 200, r.text
    out = r.json()
    p = out["areas"]["features"][0]["properties"]
    assert out["kind"] == "areas" and p["name"] == "My lease" and p["cells_scored"] == 9 and p["score_max"] == 1.0
    assert "EM-T0001" in p["targets"] and p["best_cell_id"] == HOT[0] * NCOL + HOT[1] and p["top_10"] == 1.0
    assert out["summary"]["scored"] == 9 and out["best_cells"][0]["name"] == "My lease"


@pytest.mark.parametrize("name,body,words", [
    ("empty.csv", "", "empty"),
    ("no_coords.csv", "a,b\n1,2\n", "No coordinate columns"),
    ("bad.geojson", "{not json", "could not be read"),
    ("far.csv", "lat,lon\nabc,def\n", "No row has a usable position"),
])
def test_analyse_bad_files_get_a_plain_message(client, name, body, words):
    r = upload(client, name, body)
    assert r.status_code == 422 and words in r.json()["detail"]


def test_built_files_are_cached_for_good_and_the_page_is_not(tmp_path):
    d = build_synthetic(tmp_path)
    (d["paths"]["frontend"] / "assets").mkdir(parents=True)
    (d["paths"]["frontend"] / "index.html").write_text("<html>synthetic</html>")
    (d["paths"]["frontend"] / "assets" / "app-abc123.js").write_text("console.log(1)")
    c = TestClient(create_app(d["paths"]))
    assert "immutable" in c.get("/assets/app-abc123.js").headers["cache-control"]
    assert c.get("/").headers["cache-control"] == "no-cache"
    link = c.get("/api/layers").json()[0]["image"]
    assert "immutable" in c.get(link).headers["cache-control"]
    assert c.get(link.split("?")[0]).headers["cache-control"] == "no-cache"


# ---- speed: thinner shapes when zoomed out, and answers that are built once ---------------------------------------

def vertices(collection: dict) -> int:
    def count(c) -> int:
        return 1 if c and isinstance(c[0], (int, float)) else sum(count(x) for x in c)
    return sum(count(f["geometry"]["coordinates"]) for f in collection["features"])


def test_geology_sends_less_detail_when_zoomed_out(client, data):
    grid = bbox_str(data["grid_bbox"])
    full = client.get("/api/geology", params={"layer": "units", "bbox": grid}).json()
    close = client.get("/api/geology", params={"layer": "units", "bbox": grid, "zoom": 14.6}).json()
    assert close == full  # close in, shapes come as mapped
    mid = client.get("/api/geology", params={"layer": "units", "bbox": grid, "zoom": 9.4}).json()
    assert sorted(f["properties"]["code"] for f in mid["features"]) == ["SYN-b", "SYN-g"]
    assert all(f["geometry"]["type"] == "Polygon" for f in mid["features"])
    assert vertices(mid) <= vertices(full) and mid["matched"] == full["matched"]
    for layer in ("units", "faults"):
        j = client.get("/api/geology", params={"layer": layer, "bbox": grid, "zoom": 8}).json()
        assert j["layer"] == layer and j["truncated"] is False and j["returned"] == len(j["features"])
    r = client.get("/api/geology", params={"layer": "units", "bbox": grid, "zoom": -1})
    assert r.status_code == 422


def test_thinning_drops_points_that_cannot_be_seen():
    from earthmine.api.app import detail_zoom, thin
    wiggle = np.column_stack([np.linspace(120, 121, 2001), -30 + 1e-5 * np.sin(np.arange(2001))])
    line = shapely.linestrings(wiggle)
    speck = shapely.box(120, -30, 120.00001, -29.99999)
    out = thin(np.array([line, speck], dtype=object), 8)
    assert shapely.get_num_coordinates(out[0]) < 20 and shapely.is_empty(out[1])
    assert shapely.hausdorff_distance(out[0], line) < 360 / (512 * 2 ** 8)  # moved by less than one pixel
    assert detail_zoom(None) is None and detail_zoom(13) is None and detail_zoom(9.9) == 9 and detail_zoom(1) == 4


def test_all_known_gold_is_built_once_and_follows_the_file(client, data):
    first = client.get("/api/deposits")
    again = client.get("/api/deposits")
    assert first.content == again.content and len(first.json()["features"]) == 4
    store = client.app.state.store
    assert "deposits|gold|all" in store._cache
    boxed = client.get("/api/deposits", params={"bbox": bbox_str(data["grid_bbox"])}).json()
    assert len(boxed["features"]) == 3  # a box is still answered fresh


def test_point_lists_keep_six_decimals_and_missing_values(client):
    j = client.get("/api/cells?limit=5").json()
    for f in j["features"]:
        lon, lat = f["geometry"]["coordinates"]
        assert round(lon, 6) == lon and round(lat, 6) == lat
    props = [f["properties"] for f in client.get("/api/geochem").json()["features"]]
    assert props[-1]["value_ppm"] is None


# ---- more countries: folders with a region.json (same synthetic fixture, copied into one flat folder) ----------

REGION = {"id": "testland", "name": "Testland", "crs": "EPSG:7851", "disclaimer": "Synthetic test region.",
          "method": "rule", "method_name": "geology rule", "register": "a made-up register", "zone_name": "UTM",
          "zones": {"51": 7851}, "layers": {"prospectivity": {"title": "Rule ranking", "label": "Rule rank"}},
          "areas": [{"id": "a", "name": "A", "note": None, "bbox": [1, 2, 3, 4], "known_systems": 1, "cells": 1,
                     "scores": []}]}


@pytest.fixture()
def two_countries(tmp_path):
    d = build_synthetic(tmp_path)
    home = tmp_path / "regions" / "testland"
    home.mkdir(parents=True)
    for k in ("predictions", "targets", "maps", "processed"):
        for f in d["paths"][k].iterdir():
            (home / f.name).write_bytes(f.read_bytes())
    cells = pd.read_parquet(home / "prospectivity_500m.parquet")
    cells.assign(ai_score=1 - cells.score).to_parquet(home / "prospectivity_500m.parquet", index=False)
    (home / "region.json").write_text(json.dumps(REGION), encoding="utf-8")
    broken = tmp_path / "regions" / "broken"
    broken.mkdir()
    (broken / "region.json").write_text('{"id": "broken"}', encoding="utf-8")
    dist = tmp_path / "dist"
    dist.mkdir(exist_ok=True)
    (dist / "index.html").write_text("<html>SYNTHETIC FRONTEND</html>")
    return TestClient(create_app(d["paths"])), home


def test_a_second_country_is_listed_and_a_broken_one_is_left_out(two_countries):
    c, _ = two_countries
    listed = c.get("/api/regions").json()
    assert [r["id"] for r in listed] == ["wa", "testland"]
    assert listed[0]["api"] == "/api" and listed[1]["api"] == "/regions/testland/api"
    assert listed[1]["areas"] == REGION["areas"] and listed[1]["method"] == "rule"
    assert c.get("/regions/broken/api/meta").status_code == 404  # not answered with the web page


def test_ranks_are_counted_inside_a_study_area_when_there_are_several():
    from earthmine.api.regions import HOME, Region
    from earthmine.api.reports import _rank_text
    two = Region(areas=({"name": "West", "bbox": [0, 0, 1, 1]}, {"name": "East", "bbox": [1, 0, 2, 1]},
                        {"name": "No box"}))
    feats = [{"properties": {"rank": r, "lon": x, "lat": 0.5}} for r, x in ((1, 0.2), (2, 0.4), (1, 1.0))]
    assert _rank_text(two, feats[1]["properties"], feats) == "Rank 2 of 2 in West"
    assert _rank_text(two, feats[2]["properties"], feats) == "Rank 1 of 1 in East"  # a shared edge counts once
    assert _rank_text(HOME, feats[1]["properties"], feats) == "Rank 2 of 3"
    assert _rank_text(two, {"rank": 1}, feats) == "Rank 1 of 3"
    assert "own study area" in two.compared_with and HOME.compared_with == "all scored land"


def test_a_second_country_answers_every_call_with_its_own_words(two_countries):
    c, _ = two_countries
    api = "/regions/testland/api"
    assert c.get(f"{api}/meta").json()["disclaimer"] == "Synthetic test region."
    assert c.get("/api/meta").json()["disclaimer"] == DISCLAIMER
    layer = c.get(f"{api}/layers").json()[0]
    assert layer["title"] == "Rule ranking" and layer["legend"]["label"] == "Rule rank"
    assert layer["image"].startswith(f"{api}/layers/") and c.get(layer["image"]).status_code == 200
    best = HOT[0] * NCOL + HOT[1]
    cell = c.get(f"{api}/cells/{best}").json()
    assert cell["ai_score"] == pytest.approx(1 - cell["score"])
    assert "ai_score" not in c.get(f"/api/cells/{best}").json()
    for path in ("targets", "deposits", "export/targets.csv", "export/targets.geojson", "export/targets/EM-T0001.pdf"):
        assert c.get(f"{api}/{path}").status_code == 200, path
    assert "Synthetic test region." in c.get(f"{api}/export/targets.csv").text
    lon, lat = cell_lonlat(*HOT)
    x, y = Transformer.from_crs(4326, 7851, always_xy=True).transform(lon, lat)
    r = c.post(f"{api}/analyse", params={"filename": "a.csv"}, content=f"easting,northing\n{x},{y}\n".encode()).json()
    assert r["summary"]["scored"] == 1 and "UTM zone 51" in " ".join(r["notes"])
    assert "the model" not in r["summary"]["reading"]


@pytest.mark.parametrize("change", [{"id": "wa"}, {"id": "../x"}, {"method": "magic"}, {"crs": "EPSG:4326"},
                                    {"surprise": 1}])
def test_a_bad_region_file_never_stops_the_app(two_countries, change):
    _, home = two_countries
    from earthmine.api import regions
    (home / "region.json").write_text(json.dumps(REGION | change), encoding="utf-8")
    assert regions.find(home.parent) == []
