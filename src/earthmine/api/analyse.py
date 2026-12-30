"""Analyse a file the user uploads: read it, find its locations or areas, and report what the model says there.

Accepted: a CSV or text table with latitude and longitude (or MGA easting and northing), GeoJSON, or a zipped
shapefile / GeoPackage / KML. Points get the score of the 500 m cell they fall in. Areas get a summary of the
cells inside them. Number columns in a table (assays, for example) are compared with the model's rank.

The prediction comes from the model's map. Uploaded values are compared with it; they are not model inputs, and
nothing uploaded is saved on the server.
"""
from __future__ import annotations

import io
import json
import re
from typing import Any

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely
from fastapi import HTTPException
from pyproj import Transformer
from scipy.spatial import cKDTree
from scipy.stats import spearmanr
from shapely.geometry import shape

from earthmine.api.regions import HOME, Region
from earthmine.api.store import CELL_M, Store, column, commodity_mask, py

MAX_BYTES = 25 * 1024 * 1024
MAX_POINTS, MAX_AREAS, MAX_SENT = 200_000, 300, 20_000
LINE_BUFFER_M = 250.0
TOPS = (1, 5, 10, 20)
LAT = ("lat", "latitude", "lat_dd", "y_lat", "dlat", "gda_lat", "lat_gda94", "lat_gda2020", "latitude_dd")
LON = ("lon", "long", "lng", "longitude", "lon_dd", "x_lon", "dlong", "gda_long", "long_gda94", "long_gda2020",
       "longitude_dd")
EAST = ("easting", "east", "mga_e", "mga_east", "mga_easting", "x", "e", "gda_e", "eastings")
NORTH = ("northing", "north", "mga_n", "mga_north", "mga_northing", "y", "n", "gda_n", "northings")
NAMES = ("name", "id", "sample_id", "sampleid", "sample", "hole_id", "holeid", "site", "label", "title",
         "target", "tenement", "tenid", "fmt_tenid")


def bad(message: str) -> HTTPException:
    return HTTPException(422, detail=message)


def key(name: Any) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(name).strip().lower()).strip("_")


def find(columns: list[str], wanted: tuple[str, ...]) -> str | None:
    keys = {key(c): c for c in columns}
    return next((keys[w] for w in wanted if w in keys), None)


# ---------------------------------------------------------------------------------------------------------------
# Reading the file


def read_table(body: bytes) -> pd.DataFrame:
    for enc in ("utf-8-sig", "latin-1"):
        try:
            text = body.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    try:
        df = pd.read_csv(io.StringIO(text), sep=None, engine="python", skip_blank_lines=True)
    except Exception as e:
        raise bad(f"The table could not be read ({type(e).__name__}). Save it as CSV with one header row.") from e
    if df.empty or len(df.columns) < 2:
        raise bad("The table has no rows, or only one column. It needs a header row and at least two columns.")
    return df


def numbers(s: pd.Series) -> np.ndarray:
    return pd.to_numeric(s, errors="coerce").to_numpy(dtype="float64")


def table_points(df: pd.DataFrame, box: list[float] | None, notes: list[str], region: Region = HOME):
    """Longitude and latitude of each row, and which rows have a usable position."""
    cols = [str(c) for c in df.columns]
    df.columns = cols
    grid, zone_crs = region.zone_name, {int(k): v for k, v in region.zones.items()}
    lat_c, lon_c = find(cols, LAT), find(cols, LON)
    if lat_c and lon_c:
        lat, lon = numbers(df[lat_c]), numbers(df[lon_c])
        ok = np.isfinite(lat) & np.isfinite(lon)
        if ok.any() and np.nanmax(np.abs(lat[ok])) > 90 >= np.nanmax(np.abs(lon[ok])):
            lat, lon = lon, lat
            notes.append(f"Columns '{lat_c}' and '{lon_c}' looked swapped, so they were switched.")
        if ok.any() and (lat[ok] > 0).all() and box is not None and box[3] < 0:
            lat = -lat
            notes.append(f"Latitudes were positive. {region.name} is south of the equator, so they were "
                         "read as south.")
        ok &= (np.abs(lat) <= 90) & (np.abs(lon) <= 180)
        return lon, lat, ok, [lat_c, lon_c], f"latitude '{lat_c}' and longitude '{lon_c}'"
    e_c, n_c = find(cols, EAST), find(cols, NORTH)
    if e_c and n_c:
        e, n = numbers(df[e_c]), numbers(df[n_c])
        ok = np.isfinite(e) & np.isfinite(n)
        if ok.any() and np.nanmax(np.abs(e[ok])) <= 180 and np.nanmax(np.abs(n[ok])) <= 90:
            return e, n, ok, [e_c, n_c], f"longitude '{e_c}' and latitude '{n_c}'"
        ok &= (e > 100_000) & (e < 900_000) & (n > 1_000_000) & (n < 10_000_000)
        if not ok.any():
            raise bad(f"Columns '{e_c}' and '{n_c}' do not look like {grid} eastings and northings in metres.")
        zone_c = find(cols, ("zone", "mga_zone", "utm_zone", "grid_zone"))
        best, zones = None, list(zone_crs)
        if zone_c is not None:
            z = pd.to_numeric(df[zone_c].astype(str).str.extract(r"(\d+)")[0], errors="coerce")
            if z.notna().any() and int(z.mode().iloc[0]) in zone_crs:
                zones = [int(z.mode().iloc[0])]
        for zone in zones:
            lon, lat = Transformer.from_crs(zone_crs[zone], 4326, always_xy=True).transform(e, n)
            inside = int((ok & (lon >= box[0]) & (lon <= box[2]) & (lat >= box[1]) & (lat <= box[3])).sum()) \
                if box is not None else 0
            if best is None or inside > best[0]:
                best = (inside, zone, lon, lat)
        _, zone, lon, lat = best
        notes.append(f"Coordinates were read as {grid} zone {zone} eastings and northings"
                     + ("." if len(zones) == 1 else ", the zone that puts the most rows on the scored land."))
        return lon, lat, ok, [e_c, n_c], f"easting '{e_c}' and northing '{n_c}' ({grid} zone {zone})"
    raise bad("No coordinate columns were found. Name them latitude and longitude (decimal degrees), or easting "
              f"and northing ({grid} metres). Columns in the file: {', '.join(cols[:20])}.")


def read_shapes(body: bytes, filename: str) -> gpd.GeoDataFrame:
    low = filename.lower()
    try:
        if low.endswith((".geojson", ".json")):
            raw = json.loads(body.decode("utf-8-sig"))
            if raw.get("type") == "FeatureCollection":
                feats = raw.get("features") or []
            elif raw.get("type") == "Feature":
                feats = [raw]
            else:
                feats = [{"type": "Feature", "geometry": raw, "properties": {}}]
            rows = [(shape(f["geometry"]), f.get("properties") or {}) for f in feats if f.get("geometry")]
            g = gpd.GeoDataFrame([p for _, p in rows], geometry=[s for s, _ in rows], crs="EPSG:4326")
        else:
            g = gpd.read_file(io.BytesIO(body))
            if g.crs is None:
                raise bad("The file does not say which coordinate system it uses. Add its .prj file to the zip.")
            g = g.to_crs(4326)
    except HTTPException:
        raise
    except Exception as e:
        raise bad(f"The file could not be read as map data ({type(e).__name__}). Use GeoJSON, a zipped "
                  "shapefile, a GeoPackage or KML.") from e
    g = g[g.geometry.notna() & ~g.geometry.is_empty].reset_index(drop=True)
    if g.empty:
        raise bad("The file holds no shapes.")
    return g.explode(index_parts=False).reset_index(drop=True)


def labels(df: pd.DataFrame, n: int) -> list[str]:
    c = find([str(x) for x in df.columns], NAMES)
    if c is None:
        return [f"Row {i + 1}" for i in range(n)]
    return [f"Row {i + 1}" if v is None or v != v or str(v).strip() == "" else str(v)[:80]
            for i, v in enumerate(df[c].tolist())]


# ---------------------------------------------------------------------------------------------------------------
# What the model and the public records say


def cell_index(store: Store):
    def build():
        c = store.cells()
        x, y = c.xy(np.arange(len(c.df)))
        k = (np.floor(x / CELL_M).astype(np.int64) << 32) | np.floor(y / CELL_M).astype(np.int64)
        order = np.argsort(k, kind="stable")
        return k[order], order, np.asarray(x, dtype="float64"), np.asarray(y, dtype="float64")
    return store.memo("analyse_cells", ["predictions"], build)


def cell_rows(store: Store, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Row of the scored cell each point falls in, or -1 where the land was not scored."""
    keys, order, _, _ = cell_index(store)
    ok = np.isfinite(x) & np.isfinite(y)
    k = (np.floor(np.where(ok, x, 0) / CELL_M).astype(np.int64) << 32) | np.floor(np.where(ok, y, 0) / CELL_M).astype(
        np.int64)
    i = np.minimum(np.searchsorted(keys, k), len(keys) - 1)
    return np.where(ok & (keys[i] == k), order[i], -1)


def target_index(store: Store):
    def build():
        t = store.targets()
        feats = [f for f in t.features if f.get("geometry")]
        geoms = np.array([shape(f["geometry"]) for f in feats], dtype=object)
        on_grid = shapely.transform(geoms, lambda c: np.column_stack(store.to_grid.transform(c[:, 0], c[:, 1])))
        return shapely.STRtree(on_grid), on_grid, [str(f["properties"].get("target_id")) for f in feats]
    try:
        return store.memo("analyse_targets", ["targets"], build)
    except HTTPException:
        return None


def gold_index(store: Store):
    def build():
        d = store.points("deposits")
        m = commodity_mask(d, "GOLD")
        x, y = store.to_grid.transform(d.lon[m], d.lat[m])
        return cKDTree(np.column_stack([x, y])) if m.any() else None, d.lon[m], d.lat[m]
    try:
        return store.memo("analyse_gold", ["deposits"], build)
    except HTTPException:
        return None


def band(score: float | None) -> str:
    if score is None or not np.isfinite(score):
        return "not scored"
    top = (1 - score) * 100
    return "very high" if top <= 2 else "high" if top <= 10 else "moderate" if top <= 30 else "low"


def shares(score: np.ndarray) -> dict[str, float | None]:
    s = score[np.isfinite(score)]
    return {f"top_{t}": (round(float((s >= 1 - t / 100).mean()), 4) if len(s) else None) for t in TOPS}


def compare_columns(df: pd.DataFrame, skip: list[str], score: np.ndarray) -> list[dict]:
    """Number columns of the upload (assays, for example) against the model's rank at the same place."""
    out = []
    for c in df.columns:
        if c in skip or key(c) in NAMES or key(c) in ("zone", "mga_zone", "utm_zone", "grid_zone"):
            continue
        v = numbers(df[c])
        ok = np.isfinite(v)
        if not ok.any() or ok.mean() < 0.2:  # mostly text or empty: not a number column
            continue
        both = ok & np.isfinite(score)
        row: dict[str, Any] = {"column": str(c), "n": int(ok.sum()), "median": float(np.median(v[ok])),
                               "max": float(v[ok].max()), "n_on_scored_land": int(both.sum()), "spearman": None,
                               "reading": "Too few values on scored land to compare with the model."}
        if both.sum() >= 10 and np.ptp(v[both]) > 0 and np.ptp(score[both]) > 0:
            rho, p = spearmanr(v[both], score[both])
            row["spearman"] = round(float(rho), 3)
            if p < 0.05 and rho >= 0.15:
                row["reading"] = "Higher where the model ranks the land higher."
            elif p < 0.05 and rho <= -0.15:
                row["reading"] = "Lower where the model ranks the land higher."
            else:
                row["reading"] = "No clear link with the model's rank."
        out.append(row)
        if len(out) == 12:
            break
    return out


def analyse_points(store: Store, lon: np.ndarray, lat: np.ndarray, names: list[str]) -> tuple[dict, np.ndarray]:
    c = store.cells()
    x, y = store.to_grid.transform(lon, lat)
    rows = cell_rows(store, np.asarray(x), np.asarray(y))
    hit = rows >= 0
    safe = np.where(hit, rows, 0)

    def take(a: np.ndarray) -> np.ndarray:
        return np.where(hit, a[safe], np.nan)

    score = take(c.score)
    props: dict[str, list] = {
        "name": names, "scored": hit.tolist(),
        "cell_id": [int(v) if h else None for v, h in zip(c.df["cell_id"].to_numpy()[safe], hit, strict=True)],
        "score": column(score, 4), "top_percent": column((1 - score) * 100, 2),
        "band": [band(s) for s in score.tolist()],
        "uncertainty": column(take(c.uncertainty), 4), "coverage": column(take(c.coverage), 3),
        "outside_training_range": column(take(c.ood_share), 3),
    }
    t = target_index(store)
    if t is not None and len(t[2]):
        tree, geoms, ids = t
        pts = shapely.points(np.column_stack([x, y]))
        near = tree.nearest(pts)
        dist = shapely.distance(pts, geoms[near])
        props["nearest_target"] = [ids[i] for i in near.tolist()]
        props["nearest_target_km"] = column(dist / 1000, 2)
        props["inside_target"] = (dist == 0).tolist()
    g = gold_index(store)
    if g is not None and g[0] is not None:
        props["nearest_known_gold_km"] = column(g[0].query(np.column_stack([x, y]))[0] / 1000, 2)
    return props, score


def analyse_areas(store: Store, g: gpd.GeoDataFrame) -> tuple[list[str], dict[str, list], np.ndarray, list[dict]]:
    c = store.cells()
    _, _, cx, cy = cell_index(store)
    t, gold = target_index(store), gold_index(store)
    names = labels(pd.DataFrame(g.drop(columns=g.geometry.name)), len(g))
    geoms, keep = [], []
    props: dict[str, list] = {k: [] for k in (
        "name", "area_km2", "cells_scored", "share_scored", "score_mean", "score_max", "band", "top_1", "top_5",
        "top_10", "top_20", "targets", "known_gold_inside", "best_lon", "best_lat", "best_cell_id")}
    all_scores, best_cells = [], []
    for name, wgs in zip(names, g.geometry.to_numpy(), strict=True):
        on_grid = shapely.transform(wgs, lambda p: np.column_stack(store.to_grid.transform(p[:, 0], p[:, 1])))
        if on_grid.geom_type in ("LineString", "MultiLineString"):
            on_grid = on_grid.buffer(LINE_BUFFER_M)
            wgs = shapely.transform(on_grid, lambda p: np.column_stack(store.to_wgs.transform(p[:, 0], p[:, 1])))
        if on_grid.is_empty or on_grid.area <= 0:
            continue
        if not on_grid.is_valid:
            on_grid = on_grid.buffer(0)
        w, s, e, n = on_grid.bounds
        near = np.flatnonzero((cx >= w) & (cx <= e) & (cy >= s) & (cy <= n))
        rows = near[shapely.contains_xy(on_grid, cx[near], cy[near])]
        if len(rows) == 0:  # smaller than a cell: use the cell under its centre
            p = on_grid.representative_point()
            r = cell_rows(store, np.array([p.x]), np.array([p.y]))
            rows = r[r >= 0]
        sc = c.score[rows]
        sc_ok = sc[np.isfinite(sc)]
        area = on_grid.area / 1e6
        top = shares(sc)
        best = int(rows[int(np.nanargmax(sc))]) if len(sc_ok) else None
        ids = []
        if t is not None and len(t[2]):
            ids = [t[2][i] for i in sorted(t[0].query(on_grid, predicate="intersects").tolist())]
        inside = 0
        if gold is not None and len(gold[1]):
            ww, ss, ee, nn = wgs.bounds
            m = (gold[1] >= ww) & (gold[1] <= ee) & (gold[2] >= ss) & (gold[2] <= nn)
            inside = int(shapely.contains_xy(wgs, gold[1][m], gold[2][m]).sum())
        geoms.append(shapely.to_geojson(shapely.transform(wgs, lambda p: np.round(p, 6))))
        keep.append(name)
        mean = float(sc_ok.mean()) if len(sc_ok) else None
        row = [name, round(area, 3), len(sc_ok), round(min(1.0, len(sc_ok) * (CELL_M / 1000) ** 2 / area), 3),
               None if mean is None else round(mean, 4), round(float(sc_ok.max()), 4) if len(sc_ok) else None,
               band(mean), top["top_1"], top["top_5"], top["top_10"],
               top["top_20"], ids[:25], inside,
               py(c.lon[best]) if best is not None else None, py(c.lat[best]) if best is not None else None,
               int(c.df["cell_id"].to_numpy()[best]) if best is not None else None]
        for k, v in zip(props, row, strict=True):
            props[k].append(v)
        all_scores.append(sc_ok)
        if best is not None:
            best_cells.append({"name": name, "lon": py(c.lon[best]), "lat": py(c.lat[best]),
                               "score": round(float(c.score[best]), 4)})
    return geoms, props, (np.concatenate(all_scores) if all_scores else np.array([])), best_cells


def reading(kind: str, n: int, scored: int, score: np.ndarray) -> str:
    what = "locations" if kind == "points" else "cells inside your areas"
    if scored == 0:
        return ("None of this data is on land the model has scored, so there is no prediction for it yet. "
                "The scored land is shown on the map.")
    top = shares(score)
    hit = int(round(top["top_10"] * scored))
    text = (f"{scored:,} of {n:,} {what} are on scored land. " if kind == "points"
            else f"Your areas hold {scored:,} scored cells. ")
    text += (f"{hit:,} of them ({top['top_10']:.0%}) are in the best 10% of land; picking land at random would "
             f"give about {max(1, round(scored * 0.1)):,}. ")
    best = float(np.nanmax(score))
    text += f"The best one ranks in the top {max(0.01, (1 - best) * 100):.2g}% of all scored land."
    return text


def run(store: Store, body: bytes, filename: str) -> dict:
    if not body:
        raise bad("The file is empty.")
    if len(body) > MAX_BYTES:
        raise bad(f"The file is larger than {MAX_BYTES // (1024 * 1024)} MB. Split it and upload the parts.")
    c = store.cells()  # a clear 503 when there is no model output yet
    notes: list[str] = []
    name = re.sub(r"[^\w .()-]", "_", filename)[-120:] or "upload"
    out: dict[str, Any] = {"name": name, "model_version": c.model_version, "disclaimer": store.region.disclaimer,
                           "points": None, "areas": None, "columns": [], "best_cells": []}
    low = name.lower()
    if low.endswith((".csv", ".txt", ".tsv", ".tab", ".dat")):
        df = read_table(body)
        lon, lat, ok, used, how = table_points(df, c.bbox, notes, store.region)
        if len(df) > MAX_POINTS:
            raise bad(f"The table has {len(df):,} rows. The limit is {MAX_POINTS:,}; split it and upload the parts.")
        if (~ok).any():
            notes.append(f"{int((~ok).sum()):,} rows had no usable position and were left out.")
        if not ok.any():
            raise bad("No row has a usable position.")
        df, lon, lat = df[ok].reset_index(drop=True), lon[ok], lat[ok]
        notes.insert(0, f"Positions were read from {how}.")
        props, score = analyse_points(store, lon, lat, labels(df, len(df)))
        out["columns"] = compare_columns(df, used, score)
        for col in out["columns"]:
            props[col["column"]] = column(numbers(df[col["column"]]))
        kind, n, shapes_xy = "points", len(df), (lon, lat)
    else:
        g = read_shapes(body, name)
        is_point = g.geometry.geom_type.isin(["Point"]).to_numpy()
        kind, n, score, shapes_xy, props = "areas", 0, np.array([]), None, None
        if is_point.any():
            p = g[is_point].reset_index(drop=True)
            if len(p) > MAX_POINTS:
                raise bad(f"The file has {len(p):,} points. The limit is {MAX_POINTS:,}.")
            lon, lat = p.geometry.x.to_numpy(), p.geometry.y.to_numpy()
            attrs = pd.DataFrame(p.drop(columns=p.geometry.name))
            props, score = analyse_points(store, lon, lat, labels(attrs, len(p)))
            out["columns"] = compare_columns(attrs, [], score)
            for col in out["columns"]:
                props[col["column"]] = column(numbers(attrs[col["column"]]))
            kind, n, shapes_xy = "points", len(p), (lon, lat)
        if (~is_point).any():
            a = g[~is_point].reset_index(drop=True)
            if len(a) > MAX_AREAS:
                raise bad(f"The file has {len(a):,} areas or lines. The limit is {MAX_AREAS}.")
            geoms, aprops, ascore, out["best_cells"] = analyse_areas(store, a)
            if geoms:
                out["areas"] = {"type": "FeatureCollection", "features": [
                    {"type": "Feature", "geometry": json.loads(gj), "properties": {k: v[i] for k, v in aprops.items()}}
                    for i, gj in enumerate(geoms)]}
            if any(t in ("LineString", "MultiLineString") for t in a.geometry.geom_type):
                notes.append(f"Lines were widened by {LINE_BUFFER_M:.0f} m on each side and treated as areas.")
            if not is_point.any():
                kind, n, score = "areas", len(geoms), ascore
            else:
                kind = "mixed"
    if props is not None:
        lon, lat = shapes_xy
        order = np.argsort(-np.nan_to_num(score, nan=-1.0), kind="stable")
        sent = order[:MAX_SENT]
        if len(order) > MAX_SENT:
            notes.append(f"The {MAX_SENT:,} best-ranked rows are listed and drawn. The summary counts every row.")
        out["points"] = {"type": "FeatureCollection", "features": [
            {"type": "Feature", "geometry": {"type": "Point", "coordinates": [round(float(lon[i]), 6),
                                                                              round(float(lat[i]), 6)]},
             "properties": {k: v[i] for k, v in props.items()}} for i in sent.tolist()]}
    scored = int(np.isfinite(score).sum())
    out |= {"kind": kind, "notes": notes,
            "summary": {"items": n, "scored": scored, "not_scored": (n - scored) if kind != "areas" else None,
                        "score_median": round(float(np.nanmedian(score)), 4) if scored else None,
                        "score_max": round(float(np.nanmax(score)), 4) if scored else None,
                        **shares(score),
                        "reading": reading("points" if kind != "areas" else "areas", n, scored, score)}}
    for item in (out["summary"], *out["columns"]):
        item["reading"] = item["reading"].replace("the model", store.region.scorer).replace(
            "all scored land", store.region.compared_with)
    return py(out)
