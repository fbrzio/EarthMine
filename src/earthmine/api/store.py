"""Where the API finds its files, and readers that load each file once and again only when it changes.

Nothing here writes data. A missing or broken file becomes a 503 answer in plain words, never a crash.
"""
from __future__ import annotations

import json
import logging
import math
import threading
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field, fields
from datetime import date, datetime
from pathlib import Path
from typing import Any

import duckdb
import geopandas as gpd
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import shapely
from fastapi import HTTPException
from pyproj import Transformer

from earthmine import config
from earthmine.api import regions

log = logging.getLogger(__name__)

NAME = "Earthmine"
DISCLAIMER = regions.HOME.disclaimer
CELL_M = 500
GRID_CRS = regions.HOME.crs  # the first region's grid and GeoTIFFs. Everything the API sends out is WGS84 lon/lat.
LAYER_IDS = ("prospectivity", "uncertainty", "out_of_distribution", "coverage", "ai_model")
DEPOSIT_CLASSES = frozenset({"mine", "confirmed_deposit"})
BAD_COORDS = ("swapped", "missing", "invalid")  # coord_flag values from preprocessing: the position is wrong
# Columns kept in memory. None keeps every column. Drillholes are 1.18 million rows, so only what is served.
POINT_COLUMNS: dict[str, tuple[str, ...] | None] = {"drillholes": ("collarid", "holetype", "maxdepth")}
SHAPE_COLUMNS: dict[str, tuple[str, ...] | None] = {"geology_units": ("code", "unitname", "lith_class"),
                                                    "geology_faults": ("feature", "name", "structure_class")}
Bbox = tuple[float, float, float, float]  # west, south, east, north in degrees

# key -> (folder attribute of Paths, file name, plain name used in messages)
FILES: dict[str, tuple[str, str, str]] = {
    "predictions": ("predictions", "prospectivity_500m.parquet", "Model scores"),
    "evidence": ("predictions", "evidence_500m.parquet", "Evidence behind each score"),
    "targets": ("targets", "targets.geojson", "Targets"),
    "deposits": ("processed", "mineral_deposits.parquet", "Known mines and deposits"),
    "occurrences": ("processed", "mineral_occurrences.parquet", "Known mineral occurrences"),
    "geochem": ("processed", "surface_geochemistry.parquet", "Surface geochemistry"),
    "drillholes": ("processed", "drillhole_collars.parquet", "Drillhole collars"),
    "geology_units": ("processed", "geological_units.parquet", "Geological units"),
    "geology_faults": ("processed", "geological_faults.parquet", "Faults and folds"),
    "tenements": ("processed", "mining_tenements.parquet", "Mining tenements"),
    **{k: ("maps", f"{k}_500m.tif", f"Map layer '{k}'") for k in LAYER_IDS},
}


@dataclass(frozen=True)
class Paths:
    """Folders the API reads from. Tests point these at a temporary folder."""
    predictions: Path = field(default_factory=lambda: config.ROOT / "outputs" / "predictions")
    targets: Path = field(default_factory=lambda: config.ROOT / "outputs" / "targets")
    maps: Path = field(default_factory=lambda: config.MAPS)
    # Tables stacked over every study area (scripts/build_app_tables.py), or the original region's own tables.
    processed: Path = field(default_factory=lambda: (
        config.PROCESSED / "app" if (config.PROCESSED / "app").is_dir() else config.PROCESSED))
    frontend: Path = field(default_factory=lambda: config.ROOT / "frontend" / "dist")
    regions: Path = field(default_factory=lambda: config.DATA_DIR / "regions")  # other countries, one folder each

    @classmethod
    def coerce(cls, paths: Paths | Mapping[str, str | Path] | None) -> Paths:
        if isinstance(paths, Paths):
            return paths
        given = dict(paths or {})
        unknown = set(given) - {f.name for f in fields(cls)}
        if unknown:
            raise ValueError(f"unknown path override: {sorted(unknown)}")
        return cls(**{k: Path(v) for k, v in given.items()})


class Malformed(ValueError):
    """The file opened but does not follow the agreed format."""


def unavailable(key: str, why: str) -> HTTPException:
    """A 503 that names the missing file. Only the file name is sent out, not the folder on this machine."""
    _, name, label = FILES[key]
    return HTTPException(503, detail=f"{label}: not available. The file {name} {why}.")


def py(v: Any) -> Any:
    """Make a value safe for JSON: NumPy and pandas types become plain Python, missing numbers become None."""
    if v is None or v is pd.NA or v is pd.NaT:
        return None
    if isinstance(v, (bool, np.bool_)):
        return bool(v)
    if isinstance(v, (int, np.integer)):
        return int(v)
    if isinstance(v, (float, np.floating)):
        return float(v) if math.isfinite(v) else None
    if isinstance(v, (datetime, date)):
        return v.isoformat()
    if isinstance(v, dict):
        return {str(k): py(x) for k, x in v.items()}
    if isinstance(v, (list, tuple, np.ndarray)):
        return [py(x) for x in v]
    return v if isinstance(v, str) else str(v)


def column(values: pd.Series | np.ndarray, digits: int | None = None) -> list:
    """A whole column as a JSON-safe list. Plain number arrays take a fast path."""
    a = values.to_numpy() if isinstance(values, pd.Series) else np.asarray(values)
    if a.dtype.kind == "f":
        out = (a if digits is None else np.round(a, digits)).tolist()
        for i in np.flatnonzero(~np.isfinite(a)):
            out[i] = None
        return out
    if a.dtype.kind in "iub":
        return a.tolist()
    if a.dtype.kind == "M":
        return [None if pd.isna(t) else pd.Timestamp(t).isoformat() for t in a]
    return [v if type(v) is str else py(v) for v in a.tolist()]  # text columns are nearly all plain strings


def inside(lon: np.ndarray, lat: np.ndarray, box: Bbox | None) -> np.ndarray:
    if box is None:
        return np.ones(len(lon), dtype=bool)
    w, s, e, n = box
    return (lon >= w) & (lon <= e) & (lat >= s) & (lat <= n)


@dataclass(frozen=True)
class Points:
    """A point table without its geometry column, with lon and lat as arrays for fast box filters."""
    df: pd.DataFrame
    lon: np.ndarray
    lat: np.ndarray

    def mask(self, box: Bbox | None) -> np.ndarray:
        return inside(self.lon, self.lat, box)


@dataclass(frozen=True)
class Cells:
    """The scored grid cells. `order` lists row numbers from the highest score down."""
    df: pd.DataFrame
    lon: np.ndarray
    lat: np.ndarray
    score: np.ndarray
    uncertainty: np.ndarray
    ood_share: np.ndarray
    coverage: np.ndarray
    order: np.ndarray
    ids: np.ndarray
    ids_order: np.ndarray
    model_version: str | None
    bbox: list[float] | None
    ai_score: np.ndarray | None = None  # the AI model's rank, when the main score comes from something else
    crs: str = GRID_CRS

    def mask(self, box: Bbox | None) -> np.ndarray:
        return inside(self.lon, self.lat, box)

    def row(self, cell_id: int) -> int | None:
        i = int(np.searchsorted(self.ids, cell_id))
        return int(self.ids_order[i]) if i < len(self.ids) and self.ids[i] == cell_id else None

    def xy(self, rows: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Cell centres in metres on the model grid."""
        if {"x", "y"} <= set(self.df.columns):
            return self.df["x"].to_numpy(float)[rows], self.df["y"].to_numpy(float)[rows]
        return Transformer.from_crs(4326, self.crs, always_xy=True).transform(self.lon[rows], self.lat[rows])


@dataclass(frozen=True)
class Targets:
    """The targets file, best rank first. `boxes` holds each target's west, south, east, north."""
    features: list[dict]
    boxes: list[Bbox | None]
    by_id: dict[str, dict]
    model_version: str | None

    def select(self, box: Bbox | None = None, min_score: float | None = None,
               max_uncertainty: float | None = None, kind: str | None = None) -> list[dict]:
        out = []
        for f, b in zip(self.features, self.boxes, strict=True):
            p = f["properties"]
            if box is not None and (b is None or b[0] > box[2] or b[2] < box[0] or b[1] > box[3] or b[3] < box[1]):
                continue
            if min_score is not None and not (_is_num(p.get("score_max")) and p["score_max"] >= min_score):
                continue
            if max_uncertainty is not None and not (_is_num(p.get("uncertainty"))
                                                    and p["uncertainty"] <= max_uncertainty):
                continue
            if kind is not None and p.get("kind") != kind:
                continue
            out.append(f)
        return out


@dataclass(frozen=True)
class Shapes:
    """Polygons or lines in WGS84. `size` (area or length) decides what is kept when a reply is cut short."""
    df: pd.DataFrame  # attributes only
    geoms: np.ndarray  # shapely geometries, coordinates rounded to 6 decimals (about 0.1 m)
    bounds: np.ndarray
    size: np.ndarray

    def mask(self, box: Bbox | None) -> np.ndarray:
        if box is None:
            return np.ones(len(self.df), dtype=bool)
        w, s, e, n = box
        b = self.bounds
        return (b[:, 0] <= e) & (b[:, 2] >= w) & (b[:, 1] <= n) & (b[:, 3] >= s)


def _is_num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _coords(c: Any) -> Iterator[tuple[float, float]]:
    if isinstance(c, list) and len(c) >= 2 and _is_num(c[0]):
        yield c[0], c[1]
    elif isinstance(c, list):
        for part in c:
            yield from _coords(part)


def _feature_box(f: dict) -> Bbox | None:
    p = f["properties"]
    b = p.get("bbox")
    if isinstance(b, list) and len(b) == 4 and all(_is_num(v) for v in b):
        return b[0], b[1], b[2], b[3]
    pts = list(_coords((f.get("geometry") or {}).get("coordinates")))
    if pts:
        xs, ys = zip(*pts, strict=True)
        return min(xs), min(ys), max(xs), max(ys)
    if _is_num(p.get("lon")) and _is_num(p.get("lat")):
        return p["lon"], p["lat"], p["lon"], p["lat"]
    return None


def read_cells(path: Path, crs: str = GRID_CRS) -> Cells:
    names = set(pq.read_schema(path).names)
    missing = {"cell_id", "score"} - names
    if not ({"lon", "lat"} <= names or {"x", "y"} <= names):
        missing |= {"lon", "lat"}
    if missing:
        raise Malformed(f"missing columns: {', '.join(sorted(missing))}")
    keep = ("cell_id", "x", "y", "lon", "lat", "score", "bag_rank_std", "ood_share", "coverage", "model",
            "model_version", "ai_score")
    df = pd.read_parquet(path, columns=[c for c in keep if c in names])
    if not {"lon", "lat"} <= names:
        to_wgs = Transformer.from_crs(crs, 4326, always_xy=True)
        df["lon"], df["lat"] = to_wgs.transform(df["x"].to_numpy(float), df["y"].to_numpy(float))

    def num(name: str) -> np.ndarray:
        if name not in df.columns:
            return np.full(len(df), np.nan)
        return df[name].to_numpy(dtype="float64", na_value=np.nan)

    lon, lat, score = num("lon"), num("lat"), num("score")
    ids = df["cell_id"].to_numpy(dtype="int64")
    ids_order = np.argsort(ids, kind="stable")
    version = str(df["model_version"].iloc[0]) if "model_version" in df.columns and len(df) else None
    ok = np.isfinite(lon) & np.isfinite(lat)
    bbox = None
    if ok.any():
        bbox = [round(float(v), 6) for v in (lon[ok].min(), lat[ok].min(), lon[ok].max(), lat[ok].max())]
    return Cells(df=df, lon=lon, lat=lat, score=score, uncertainty=num("bag_rank_std"), ood_share=num("ood_share"),
                 coverage=num("coverage"), order=np.argsort(-np.nan_to_num(score, nan=-np.inf), kind="stable"),
                 ids=ids[ids_order], ids_order=ids_order, model_version=version, bbox=bbox,
                 ai_score=num("ai_score") if "ai_score" in df.columns else None, crs=crs)


def read_targets(path: Path) -> Targets:
    raw = py(json.loads(path.read_text(encoding="utf-8")))
    if not isinstance(raw, dict) or not isinstance(raw.get("features"), list):
        raise Malformed("it is not a GeoJSON FeatureCollection")
    feats = []
    for f in raw["features"]:
        if not isinstance(f, dict):
            raise Malformed("a feature is not an object")
        props = f.get("properties") if isinstance(f.get("properties"), dict) else {}
        keep = {k: f[k] for k in ("id", "bbox") if k in f}  # optional GeoJSON members pass through untouched
        feats.append({"type": "Feature", **keep, "geometry": f.get("geometry"), "properties": props})
    feats.sort(key=lambda f: (not _is_num(f["properties"].get("rank")), f["properties"].get("rank") or 0))
    versions = [f["properties"].get("model_version") for f in feats if f["properties"].get("model_version")]
    return Targets(features=feats, boxes=[_feature_box(f) for f in feats],
                   by_id={str(f["properties"].get("target_id")): f for f in feats},
                   model_version=str(versions[0]) if versions else None)


def read_points(path: Path, want: Sequence[str] | None = None) -> Points:
    """Read only the columns needed. The geometry column is skipped when lon and lat columns exist."""
    names = pq.read_schema(path).names
    keep = None if want is None else {*want, "lon", "lat", "coord_flag"}
    if {"lon", "lat"} <= set(names):
        df = pd.read_parquet(path, columns=[c for c in names if c != "geometry" and (keep is None or c in keep)])
    else:
        g = gpd.read_parquet(path)
        if g.crs is not None and g.crs.to_epsg() != 4326:
            g = g.to_crs(4326)
        df = pd.DataFrame(g.drop(columns=g.geometry.name)).assign(lon=g.geometry.x, lat=g.geometry.y)
        df = df[[c for c in df.columns if keep is None or c in keep]]
    lon = df["lon"].to_numpy(dtype="float64", na_value=np.nan)
    lat = df["lat"].to_numpy(dtype="float64", na_value=np.nan)
    ok = np.isfinite(lon) & np.isfinite(lat)  # a point without a position cannot be drawn
    if "coord_flag" in df.columns:  # nor one whose position was flagged as wrong
        ok &= ~df["coord_flag"].isin(BAD_COORDS).to_numpy(dtype=bool)
        if want is not None and "coord_flag" not in want:
            df = df.drop(columns="coord_flag")
    return Points(df=df[ok].reset_index(drop=True), lon=lon[ok], lat=lat[ok])


def read_shapes(path: Path, want: Sequence[str] | None = None) -> Shapes:
    names = pq.read_schema(path).names
    cols = None if want is None else [c for c in want if c in names] + ["geometry"]
    g = gpd.read_parquet(path, columns=cols)
    g = g[g.geometry.notna() & ~g.geometry.is_empty]
    if g.crs is not None and g.crs.to_epsg() != 4326:
        g = g.to_crs(4326)
    geoms = shapely.transform(g.geometry.to_numpy(), lambda c: np.round(c, 6))  # smaller replies, same picture
    area = shapely.area(geoms)
    return Shapes(df=pd.DataFrame(g.drop(columns=g.geometry.name)).reset_index(drop=True), geoms=geoms,
                  bounds=shapely.bounds(geoms).reshape(-1, 4), size=np.where(area > 0, area, shapely.length(geoms)))


class Store:
    """Lazy, cached access to every file the API serves. A file is read again when its time stamp changes."""

    def __init__(self, paths: Paths, region: regions.Region = regions.HOME):
        self.paths = paths
        self.region = region
        self.to_grid = Transformer.from_crs(4326, region.crs, always_xy=True)
        self.to_wgs = Transformer.from_crs(region.crs, 4326, always_xy=True)
        self._cache: dict[str, tuple[Any, Any]] = {}
        self._locks: dict[str, threading.Lock] = {}
        self._guard = threading.Lock()

    def path(self, key: str) -> Path:
        folder, name, _ = FILES[key]
        return getattr(self.paths, folder) / name

    def exists(self, key: str) -> bool:
        return self.path(key).is_file()

    def stamp(self, key: str) -> tuple[int, int] | None:
        try:
            st = self.path(key).stat()
        except OSError:
            return None
        return st.st_mtime_ns, st.st_size

    def memo(self, name: str, keys: Sequence[str], build: Callable[[], Any]) -> Any:
        """Run build() once for each version of the files it depends on."""
        stamp = tuple(self.stamp(k) for k in keys)
        with self._guard:
            lock = self._locks.setdefault(name, threading.Lock())
        with lock:
            hit = self._cache.get(name)
            if hit is not None and hit[0] == stamp:
                return hit[1]
            value = build()
            self._cache[name] = (stamp, value)
            return value

    def load(self, key: str, reader: Callable[[Path], Any]) -> Any:
        """Read one file, or raise a 503 that says in plain words what is wrong with it."""
        path = self.path(key)
        if not path.is_file():
            raise unavailable(key, "has not been produced yet")

        def build() -> Any:
            try:
                return reader(path)
            except Malformed as e:
                log.warning("%s does not follow the agreed format: %s", path, e)
                raise unavailable(key, f"does not follow the agreed format ({e})") from e
            except HTTPException:
                raise
            except Exception as e:  # a half-written or damaged file must not take the server down
                log.exception("could not read %s", path)
                raise unavailable(key, f"could not be read ({type(e).__name__}). It may still be being written") from e

        return self.memo(key, [key], build)

    def cells(self) -> Cells:
        return self.load("predictions", lambda p: read_cells(p, self.region.crs))

    def targets(self) -> Targets:
        return self.load("targets", read_targets)

    def points(self, key: str) -> Points:
        return self.load(key, lambda p: read_points(p, POINT_COLUMNS.get(key)))

    def shapes(self, key: str) -> Shapes:
        return self.load(key, lambda p: read_shapes(p, SHAPE_COLUMNS.get(key)))

    def evidence(self, cell_id: int) -> list[dict]:
        """Evidence rows for one cell, strongest first. Empty when the optional evidence file is absent."""
        path = self.path("evidence")
        if not path.is_file():
            return []
        try:
            with duckdb.connect() as con:  # reads only the matching rows; the file can hold millions
                cur = con.execute("SELECT * FROM read_parquet(?) WHERE cell_id = ?", [str(path), int(cell_id)])
                names = [d[0] for d in cur.description]
                rows = [dict(zip(names, r, strict=True)) for r in cur.fetchall()]
        except Exception:
            log.exception("could not read %s", path)
            return []
        return evidence_rows(rows)


def evidence_rows(rows: Sequence[Mapping[str, Any]]) -> list[dict]:
    out = [{"feature": py(r.get("feature")), "label": py(r.get("label") or r.get("feature")),
            "group": py(r.get("group")), "value": py(r.get("value")), "contribution": py(r.get("contribution"))}
           for r in rows]
    return sorted(out, key=lambda r: -abs(r["contribution"] or 0.0))


def commodity_mask(t: Points, commodity: str) -> np.ndarray:
    """Rows whose target commodity matches. "all" keeps every row."""
    if commodity.strip().lower() == "all":
        return np.ones(len(t.df), dtype=bool)
    if "target_commodity" not in t.df.columns:
        raise unavailable("deposits", "does not follow the agreed format (no target_commodity column)")
    same = t.df["target_commodity"].str.upper() == commodity.strip().upper()
    return same.fillna(False).to_numpy(dtype=bool)
