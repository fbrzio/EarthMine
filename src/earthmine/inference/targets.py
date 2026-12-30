"""Turn a per-cell score table into ranked exploration target areas.

A target is a small connected group of the highest-scoring cells, with the facts a geologist needs to judge
it: how sure the model is, how good the input data is, how close known gold and past drilling are, and what
drove the score. Targets are places to look at first. They are not drill targets or chances of discovery.
"""
from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely
from scipy import ndimage as ndi
from shapely.geometry import mapping
from shapely.ops import orient

from earthmine.geospatial.grid import Grid, to_lonlat

DISCLAIMER = ("Relative prospectivity ranking for research. Not a probability of discovery, a resource estimate "
              "or drilling advice.")
EIGHT = np.ones((3, 3), bool)  # cells that touch at a side or a corner are neighbours
TENEMENT_COLUMNS = ("tenement_id", "fmt_tenid", "tenid")
EVIDENCE_KEYS = ("feature", "label", "group", "value", "contribution")
# Output columns in contract order, then the extras. Counts that may be unknown use a nullable integer.
DTYPES = {
    "target_id": "object", "rank": "int64", "kind": "object", "score_max": "float64", "score_mean": "float64",
    "n_cells": "int64", "area_km2": "float64", "lon": "float64", "lat": "float64", "bbox": "object",
    "uncertainty": "float64", "ood_share": "float64", "coverage": "float64", "data_quality": "object",
    "known_gold_inside": "Int64", "nearest_known_gold_km": "float64", "drillholes_within_2km": "Int64",
    "tenements": "object", "evidence": "object", "recommended_next_step": "object", "model_version": "object",
    "rank_in_kind": "int64", "best_cell_id": "int64",
}
ROUND = {"score_max": 4, "score_mean": 4, "area_km2": 2, "lon": 6, "lat": 6, "uncertainty": 4, "ood_share": 4,
         "coverage": 4, "nearest_known_gold_km": 2}


def check_cells(preds: pd.DataFrame, grid: Grid) -> None:
    """Fail early, in plain words, if the score table does not belong to this grid."""
    missing = {"cell_id", "score"} - set(preds.columns)
    if missing:
        raise ValueError(f"The predictions table has no column {sorted(missing)}.")
    ids = preds["cell_id"].to_numpy()
    if not np.issubdtype(ids.dtype, np.integer):
        raise ValueError("cell_id must hold whole numbers.")
    if len(ids) and (ids.min() < 0 or ids.max() >= grid.nrow * grid.ncol):
        raise ValueError(f"cell_id runs outside the grid of {grid.nrow} x {grid.ncol} cells: wrong grid or cell size.")
    if len(np.unique(ids)) != len(ids):
        raise ValueError("cell_id is repeated in the predictions table.")
    if {"x", "y"} <= set(preds.columns) and not np.array_equal(grid.index(preds["x"], preds["y"]), ids):
        raise ValueError("The x, y columns do not match cell_id on this grid: wrong grid or cell size.")


def to_grid(preds: pd.DataFrame, grid: Grid, col: str) -> np.ndarray:
    """One column of the cell table as an image (nrow, ncol). NaN where there is no cell or no such column."""
    im = np.full(grid.nrow * grid.ncol, np.nan)
    if col in preds.columns:
        im[preds["cell_id"].to_numpy()] = preds[col].to_numpy(float)
    return im.reshape(grid.nrow, grid.ncol)


def find_groups(score: np.ndarray, threshold: float = 0.98, min_cells: int = 2, max_cells: int = 60,
                closing: int = 1) -> np.ndarray:
    """Label image of target groups: 0 = not in a target, 1..n = group number.

    Cells at or above the threshold join when they touch, also at a corner. A small closing first fills gaps
    one or two cells wide, using scored land cells only. Groups over max_cells are cut down to their
    best-scoring cores. Groups under min_cells are dropped.
    """
    land = np.isfinite(score)
    high = land & (np.where(land, score, -np.inf) >= threshold)
    if closing > 0 and high.any():
        padded = np.pad(high, closing)  # so the closing behaves the same at the edge of the grid
        high |= ndi.binary_closing(padded, EIGHT, iterations=closing)[closing:-closing, closing:-closing] & land
    lab, n = ndi.label(high, structure=EIGHT)
    big = np.flatnonzero(np.bincount(lab.ravel(), minlength=n + 1) > max_cells)
    if len(big[big > 0]):
        lab = _split(score, lab, big[big > 0], max_cells)
    size = np.bincount(lab.ravel())
    keep = np.flatnonzero(size >= max(min_cells, 1))
    keep = keep[keep > 0]
    new = np.zeros(len(size), int)
    new[keep] = np.arange(1, len(keep) + 1)
    return new[lab]


def _split(score: np.ndarray, lab: np.ndarray, big: np.ndarray, max_cells: int) -> np.ndarray:
    """Cut oversized groups down to cores of at most max_cells.

    Cells are added from the highest score down, and touching cells merge. A merge that would pass max_cells
    is refused: the groups involved stay as they are and the cell between them is left out, as is every later
    cell that touches them. This equals raising the threshold inside the group until each piece is small
    enough, so two cores from one group never touch.
    """
    rr, cc = np.nonzero(np.isin(lab, big))
    n = len(rr)
    where = np.full(lab.shape, -1)
    where[rr, cc] = np.arange(n)
    where = np.pad(where, 1, constant_values=-1)  # neighbours can be read without edge checks
    parent, size = np.arange(n), np.ones(n, int)
    state = np.zeros(n, "int8")  # 0 = not added yet, 1 = in a group, 2 = left out
    frozen = np.zeros(n, bool)  # by group root: no more cells may join

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return int(i)

    for i in np.argsort(-score[rr, cc], kind="stable"):  # ties keep map order, so the result is repeatable
        near = where[rr[i]:rr[i] + 3, cc[i]:cc[i] + 3].ravel()
        near = near[near >= 0]
        roots = {find(j) for j in near[state[near] == 1]}
        blocked = bool((state[near] == 2).any()) or any(frozen[r] for r in roots)
        if blocked or 1 + sum(size[r] for r in roots) > max_cells:
            for r in roots:
                frozen[r] = True
            state[i] = 2
            continue
        state[i] = 1
        for r in roots:
            parent[r] = i
            size[i] += size[r]
    out = lab.copy()
    out[rr, cc] = 0
    kept = np.flatnonzero(state == 1)
    out[rr[kept], cc[kept]] = lab.max() + 1 + np.array([find(i) for i in kept], int)
    return out


def data_quality(coverage, ood_share, uncertainty, land_median_uncertainty: float) -> np.ndarray:
    """good: full data, inputs like the training areas, and bags that agree better than on typical land.
    poor: thin data or inputs unlike training. Everything else, including unknown values, is fair."""
    coverage, ood_share, uncertainty = (np.asarray(v, float) for v in (coverage, ood_share, uncertainty))
    with np.errstate(invalid="ignore"):
        good = (coverage >= 0.9) & (ood_share < 0.05) & (uncertainty < land_median_uncertainty)
        poor = (coverage < 0.6) | (ood_share > 0.15)
    return np.where(poor, "poor", np.where(good, "good", "fair")).astype(object)


def next_step(kind: str, quality: str, drillholes: int | None) -> str:
    """Plain rule-based advice on the next piece of desk or field work. drillholes None = not known."""
    if quality == "poor":
        return ("Fill data gaps first: the input data here is thin or unlike the training areas, so check it "
                "before trusting this score.")
    if kind == "extension":
        if drillholes is None:
            return "Review reports and any drilling on the nearby known gold before new work."
        if drillholes > 0:
            return "Review existing drill results along strike before new work."
        return "Compile reports on the nearby known gold, then map and sample along strike."
    if drillholes is None:
        return ("Desk review of open-file reports and any past drilling, then surface geochemistry (soil or "
                "auger) across the structure.")
    if drillholes > 0:
        return ("Review the open-file drilling nearby: check hole depths and whether fresh rock was reached, "
                "then surface geochemistry (soil or auger) over untested ground.")
    return "Desk review of open-file reports, then surface geochemistry (soil or auger) across the structure."


def summarise_evidence(evidence: pd.DataFrame, cells: pd.DataFrame, top: int = 6) -> dict[int, list[dict]]:
    """Strongest drivers per target. `cells` has cell_id and target (the group number).

    contribution is the mean over the target's cells that have evidence (a missing row counts as zero), value
    is the mean feature value. Sorted by the size of the contribution, largest first.
    """
    e = evidence.merge(cells[["cell_id", "target"]], on="cell_id")
    e = e[np.isfinite(e["contribution"].to_numpy(float))]
    if e.empty:
        return {}
    for col in ("label", "group"):
        if col not in e.columns:
            e[col] = e["feature"] if col == "label" else None
    n = e.groupby("target")["cell_id"].nunique()
    a = e.groupby(["target", "feature"], sort=False).agg(
        label=("label", "first"), group=("group", "first"), value=("value", "mean"),
        contribution=("contribution", "sum")).reset_index()
    a["contribution"] = a["contribution"] / a["target"].map(n)
    a["size"] = a["contribution"].abs()
    a = a.sort_values(["target", "size", "feature"], ascending=[True, False, True]).groupby("target").head(top)
    for k in ("value", "contribution"):  # four significant figures: values range from fractions to metres
        a[k] = [float(f"{v:.4g}") if np.isfinite(v) else np.nan for v in a[k].to_numpy(float)]
    return {int(t): [{k: _plain(r[k]) for k in EVIDENCE_KEYS} for r in d.to_dict("records")]
            for t, d in a.groupby("target")}


def empty_targets() -> gpd.GeoDataFrame:
    t = pd.DataFrame({c: pd.Series(dtype=d) for c, d in DTYPES.items()})
    return gpd.GeoDataFrame(t, geometry=gpd.GeoSeries([], crs=4326))


def build_targets(preds: pd.DataFrame, grid: Grid, evidence: pd.DataFrame | None = None,
                  gold: gpd.GeoDataFrame | None = None, drill_xy: np.ndarray | None = None,
                  tenements: gpd.GeoDataFrame | None = None, *, threshold: float = 0.98, min_cells: int = 2,
                  max_cells: int = 60, closing: int = 1, extension_km: float = 1.0, drill_km: float = 2.0,
                  top_evidence: int = 6, tenement_col: str | None = None) -> gpd.GeoDataFrame:
    """Ranked target areas as WGS84 polygons, best first.

    preds: one row per cell (cell_id, score; optional x, y, lon, lat, bag_rank_std, ood_share, coverage,
    model_version). gold and tenements: GeoDataFrames (reprojected to the grid if they carry a CRS, else taken
    as grid coordinates). drill_xy: (n, 2) collar coordinates in the grid CRS. Distances are measured from the
    edge of the target polygon. A table that is not given leaves its columns empty rather than zero, and
    without a gold table nothing can be called an extension. Numbers are rounded for reading.
    """
    check_cells(preds, grid)
    score = to_grid(preds, grid, "score")
    lab = find_groups(score, threshold, min_cells, max_cells, closing)
    flat = lab.ravel()
    ids = np.flatnonzero(flat)
    if not len(ids):
        return empty_targets()
    c = pd.DataFrame({"cell_id": ids, "target": flat[ids], "score": score.ravel()[ids]})
    for col, name in (("bag_rank_std", "uncertainty"), ("ood_share", "ood_share"), ("coverage", "coverage")):
        c[name] = to_grid(preds, grid, col).ravel()[ids]
    row, col = np.divmod(ids, grid.ncol)
    t = c.groupby("target").agg(score_max=("score", "max"), score_mean=("score", "mean"), n_cells=("score", "size"),
                                uncertainty=("uncertainty", "mean"), ood_share=("ood_share", "mean"),
                                coverage=("coverage", "mean"))
    t["best_cell_id"] = c.loc[c.groupby("target")["score"].idxmax(), "cell_id"].to_numpy()
    t["area_km2"] = t["n_cells"] * grid.cell**2 / 1e6
    X, Y = grid.centres()
    if {"lon", "lat"} <= set(preds.columns):
        t["lon"], t["lat"] = (to_grid(preds, grid, k).ravel()[t["best_cell_id"]] for k in ("lon", "lat"))
    else:
        t["lon"], t["lat"] = to_lonlat(X.ravel()[t["best_cell_id"]], Y.ravel()[t["best_cell_id"]], grid.crs)

    # Polygon = the target's cell squares merged, built in metres and then moved to WGS84.
    x0, y1 = grid.x0 + col * grid.cell, grid.y1 - row * grid.cell
    squares = gpd.GeoDataFrame({"target": c["target"]}, geometry=shapely.box(x0, y1 - grid.cell, x0 + grid.cell, y1),
                               crs=grid.crs)
    poly = squares.dissolve("target").geometry.reindex(t.index)
    shapes = poly.to_numpy()
    wgs = poly.to_crs(4326).map(lambda g: orient(g, 1.0))  # outer rings anticlockwise, as GeoJSON asks
    t["bbox"] = _lists([[round(float(v), 6) for v in b] for b in wgs.bounds.to_numpy()])

    med = np.nan  # typical disagreement between model bags over all scored land
    if "bag_rank_std" in preds.columns:
        u = preds["bag_rank_std"].to_numpy(float)[np.isfinite(preds["score"].to_numpy(float))]
        med = np.nanmedian(u) if np.isfinite(u).any() else np.nan
    t["data_quality"] = data_quality(t["coverage"], t["ood_share"], t["uncertainty"], med)

    inside, near_km = None, np.full(len(t), np.nan)
    if gold is not None:
        pts = _in_grid_crs(gold, grid).geometry.to_numpy()
        pts = pts[~(shapely.is_missing(pts) | shapely.is_empty(pts))]
        hit = grid.index(shapely.get_x(pts), shapely.get_y(pts))
        hit = flat[hit[hit >= 0]]
        inside = np.bincount(hit, minlength=lab.max() + 1)[t.index]
        if len(pts):
            (i, _), d = shapely.STRtree(pts).query_nearest(shapes, return_distance=True, all_matches=False)
            near_km[i] = d / 1000
    t["known_gold_inside"] = pd.array(inside, dtype="Int64") if inside is not None else pd.NA
    t["nearest_known_gold_km"] = near_km
    with np.errstate(invalid="ignore"):
        is_ext = near_km <= extension_km  # false where the distance is unknown
    if inside is not None:
        is_ext |= inside > 0
    t["kind"] = np.where(is_ext, "extension", "greenfield").astype(object)

    drilled = None
    if drill_xy is not None:
        xy = np.asarray(drill_xy, float).reshape(-1, 2)
        xy = xy[np.isfinite(xy).all(1)]
        reach = int(np.ceil(drill_km * 1000 / grid.cell)) + 1  # cells: a wider square than the search circle
        zone = ndi.binary_dilation(lab > 0, EIGHT, iterations=reach).ravel()
        i = grid.index(xy[:, 0], xy[:, 1])
        xy = xy[(i < 0) | zone[i]]  # most collars are far from every target: skip them cheaply
        if len(xy):
            pairs = shapely.STRtree(shapely.points(xy)).query(shapes, predicate="dwithin", distance=drill_km * 1000)
            drilled = np.bincount(pairs[0], minlength=len(t))
        else:
            drilled = np.zeros(len(t), int)
    t["drillholes_within_2km"] = pd.array(drilled, dtype="Int64") if drilled is not None else pd.NA

    names: list[list[str]] = [[] for _ in range(len(t))]
    if tenements is not None and len(tenements):
        ten = _in_grid_crs(tenements, grid)
        key = tenement_col or next((k for k in TENEMENT_COLUMNS if k in ten.columns), None)
        if key not in ten.columns:
            raise ValueError(f"No tenement name column found (looked for {tenement_col or TENEMENT_COLUMNS}). "
                             f"Columns are: {list(ten.columns)}.")
        pi, ti = ten.sindex.query(shapes, predicate="intersects")
        label = ten[key].to_numpy()
        for p, k in zip(pi, ti, strict=True):
            if pd.notna(label[k]):
                names[p].append(str(label[k]))
    t["tenements"] = _lists([sorted(set(v)) for v in names])

    ev = summarise_evidence(evidence, c, top_evidence) if evidence is not None and len(evidence) else {}
    t["evidence"] = _lists([ev.get(int(k), []) for k in t.index])
    drill_list = [None if pd.isna(v) else int(v) for v in t["drillholes_within_2km"]]
    t["recommended_next_step"] = [next_step(k, q, d) for k, q, d in
                                  zip(t["kind"], t["data_quality"], drill_list, strict=True)]
    t["model_version"] = (str(preds["model_version"].mode().iloc[0])
                          if "model_version" in preds.columns and preds["model_version"].notna().any() else "unknown")

    t["geometry"] = wgs
    t = t.sort_values(["score_max", "score_mean", "n_cells", "best_cell_id"], ascending=[False, False, False, True])
    t["rank"] = np.arange(1, len(t) + 1)
    t["rank_in_kind"] = t.groupby("kind").cumcount() + 1
    t["target_id"] = [f"EM-T{r:04d}" for r in t["rank"]]
    t = t.round(ROUND).reset_index(drop=True)
    return gpd.GeoDataFrame(t[[*DTYPES, "geometry"]].astype(DTYPES), geometry="geometry", crs=4326)


def to_feature_collection(targets: gpd.GeoDataFrame) -> dict:
    """GeoJSON FeatureCollection (WGS84) with plain JSON values: lists stay lists, unknown values are null."""
    feats = []
    for geom, props in zip(targets.geometry, targets.drop(columns=targets.geometry.name).to_dict("records"),
                           strict=True):
        props = {k: _plain(v) for k, v in props.items()}
        feats.append({"type": "Feature", "id": props["target_id"], "bbox": props["bbox"],
                      "geometry": _plain(mapping(geom), places=6), "properties": props})
    return {"type": "FeatureCollection", "name": "earthmine_targets", "disclaimer": DISCLAIMER, "features": feats}


def to_flat_table(targets: gpd.GeoDataFrame) -> pd.DataFrame:
    """One plain row per target for a spreadsheet: lists become text and the shape becomes WKT."""
    t = pd.DataFrame(targets.drop(columns=targets.geometry.name))
    box = np.array(t["bbox"].tolist(), float).reshape(-1, 4)
    for k, name in enumerate(("bbox_w", "bbox_s", "bbox_e", "bbox_n")):
        t.insert(t.columns.get_loc("bbox") + k, name, box[:, k])
    t["tenements"] = ["; ".join(v) for v in t["tenements"]]
    t["evidence"] = ["; ".join(f"{e.get('label') or e['feature']} ({e['contribution']:+.4g})" for e in v)
                     for v in t["evidence"]]
    t["geometry_wkt"] = shapely.to_wkt(targets.geometry.to_numpy(), rounding_precision=6)
    return t.drop(columns="bbox")


def write_targets(targets: gpd.GeoDataFrame, out_dir: Path) -> dict[str, Path]:
    """Write targets.geojson, targets.csv and targets.parquet (GeoParquet) into out_dir."""
    import pyarrow as pa
    import pyarrow.parquet as pq

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = {k: out_dir / f"targets.{k}" for k in ("geojson", "csv", "parquet")}
    paths["geojson"].write_text(json.dumps(to_feature_collection(targets), allow_nan=False) + "\n", encoding="utf-8")
    to_flat_table(targets).to_csv(paths["csv"], index=False, encoding="utf-8")
    # Every column gets a fixed type, so an empty list, an unknown count or an empty table still writes the
    # same schema.
    kinds = {"int64": pa.int64(), "Int64": pa.int64(), "float64": pa.float64(), "object": pa.string()}
    types = {c: kinds[d] for c, d in DTYPES.items()} | {
        "bbox": pa.list_(pa.float64()), "tenements": pa.list_(pa.string()),
        "evidence": pa.list_(pa.struct([(k, pa.float64() if k in ("value", "contribution") else pa.string())
                                        for k in EVIDENCE_KEYS]))}
    p = targets.copy()
    for col, kind in types.items():
        p[col] = pd.arrays.ArrowExtensionArray(pa.array([_plain(v) for v in p[col]], type=kind))
    p.to_parquet(paths["parquet"], index=False)
    # pandas cannot read back its own note about list columns, so that note is removed. The GeoParquet "geo"
    # note stays, and the file opens in geopandas, DuckDB and QGIS.
    table = pq.read_table(paths["parquet"])
    keep = {k: v for k, v in table.schema.metadata.items() if k != b"pandas"}
    pq.write_table(table.replace_schema_metadata(keep), paths["parquet"])
    return paths


def _in_grid_crs(g: gpd.GeoDataFrame, grid: Grid) -> gpd.GeoDataFrame:
    return g.to_crs(grid.crs) if g.crs is not None else g


def _lists(values: list[list]) -> np.ndarray:
    """One list per row, whatever their lengths (a plain list of equal-length lists could be read as a table)."""
    out = np.empty(len(values), object)
    for i, v in enumerate(values):
        out[i] = v
    return out


def _plain(v, places: int | None = None):
    """Numpy and pandas values as plain JSON values. Unknown numbers become None. places rounds floats."""
    if isinstance(v, dict):
        return {k: _plain(x, places) for k, x in v.items()}
    if isinstance(v, (list, tuple, np.ndarray)):
        return [_plain(x, places) for x in v]
    if v is None or v is pd.NA:
        return None
    if isinstance(v, (bool, np.bool_)):
        return bool(v)
    if isinstance(v, (int, np.integer)):
        return int(v)
    if isinstance(v, (float, np.floating)):
        if not np.isfinite(v):
            return None
        return float(v) if places is None else round(float(v), places)
    return v
