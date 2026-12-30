"""Earthmine HTTP API: model scores, AI targets, known deposits and map layers for the web app.

Run it:

    python -m uvicorn earthmine.api.app:app --port 8000

Then open http://localhost:8000/api/meta, or http://localhost:8000/docs for a page listing every endpoint.

- All coordinates sent out are WGS84 longitude and latitude. A bbox is "west,south,east,north".
- Files are read on first use and again when they change, so new model output shows up without a restart.
- A file that is missing or still being written gives a 503 with a plain message. The server keeps running.
- Known deposits (/api/deposits) and AI targets (/api/targets) are separate endpoints and are never mixed.
- Other countries (folders under <data>/regions) answer the same calls under /regions/<id>/api. /api/regions lists them.
- When frontend/dist exists the same app serves the built web page at "/".

Scores are a relative ranking for research. The disclaimer is in /api/meta and in every export.
"""
from __future__ import annotations

import csv
import io
import json
import logging
import mimetypes
import re
import threading
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

import geopandas as gpd
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import shapely
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from shapely.geometry import shape
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException as StarletteHTTPException

from earthmine import config
from earthmine.api import analyse, layers, regions, reports
from earthmine.api.store import (
    CELL_M,
    DEPOSIT_CLASSES,
    DISCLAIMER,
    FILES,
    LAYER_IDS,
    NAME,
    Bbox,
    Paths,
    Shapes,
    Store,
    column,
    commodity_mask,
    py,
    unavailable,
)

log = logging.getLogger(__name__)
BBOX_HELP = ("bbox must be four numbers 'west,south,east,north' in degrees with west < east and south < north, "
             "for example 120.3,-31.6,122.9,-28.1")
KINDS = ("greenfield", "extension")
GEOLOGY = {"units": "geology_units", "faults": "geology_faults"}
CSV_COLUMNS = ("target_id", "rank", "kind", "score_max", "score_mean", "n_cells", "area_km2", "lon", "lat",
               "bbox_west", "bbox_south", "bbox_east", "bbox_north", "uncertainty", "ood_share", "coverage",
               "data_quality", "known_gold_inside", "nearest_known_gold_km", "drillholes_within_2km", "tenements",
               "evidence", "recommended_next_step", "model_version")


def parse_bbox(text: str | None, required: bool = False) -> Bbox | None:
    if text is None or not text.strip():
        if required:
            raise HTTPException(422, detail="This endpoint needs a bbox. " + BBOX_HELP)
        return None
    try:
        w, s, e, n = (float(v) for v in text.split(","))
    except ValueError:
        raise HTTPException(422, detail=BBOX_HELP) from None
    if not (-180 <= w < e <= 180 and -90 <= s < n <= 90):  # also false for NaN
        raise HTTPException(422, detail=BBOX_HELP)
    return w, s, e, n


COMPACT = (",", ":")
FULL_DETAIL_ZOOM = 13  # from this map zoom on, shapes are sent as mapped
DEPOSIT_LIMIT = 20000


def points_collection(lon: np.ndarray, lat: np.ndarray, props: Mapping[str, list], **extra: Any) -> Response:
    """A GeoJSON FeatureCollection of points, written out in one pass (one encoder call, not one per point)."""
    keys = list(props)
    xy = np.round(np.column_stack([lon, lat]), 6).tolist()
    rows = zip(*props.values(), strict=True) if keys else [()] * len(xy)
    feats = [{"type": "Feature", "geometry": {"type": "Point", "coordinates": c},
              "properties": dict(zip(keys, r, strict=True))} for c, r in zip(xy, rows, strict=True)]
    body = json.dumps({"type": "FeatureCollection", **extra, "features": feats}, allow_nan=False,
                      separators=COMPACT)  # NaN is not JSON; column() sends None
    return Response(body, media_type="application/json")


def detail_zoom(zoom: float | None) -> int | None:
    """The whole zoom level shapes are thinned for. None means full detail (no zoom given, or close in)."""
    if zoom is None or zoom >= FULL_DETAIL_ZOOM:
        return None
    return max(4, int(zoom))


def thin(geoms: np.ndarray, zoom: int) -> np.ndarray:
    """Drop the detail that is smaller than about one screen pixel at this zoom. The picture stays the same."""
    pixel = 360.0 / (512 * 2 ** zoom)  # degrees across one pixel
    out = shapely.simplify(geoms, 0.75 * pixel, preserve_topology=False)
    return shapely.transform(out, lambda c: np.round(c, 5 if zoom >= 10 else 4))


def shape_features(store: Store, key: str, t: Shapes, zoom: int | None) -> tuple[np.ndarray, np.ndarray]:
    """Every shape of a table as ready GeoJSON feature text for one zoom, and which rows still have a shape.

    Built once for each zoom and kept, so a request only picks rows and joins text.
    """
    def build() -> tuple[np.ndarray, np.ndarray]:
        geoms = t.geoms if zoom is None else thin(t.geoms, zoom)
        keep = ~(shapely.is_missing(geoms) | shapely.is_empty(geoms))  # tiny shapes vanish when thinned
        cols = [column(t.df[c]) for c in t.df.columns]
        rows = zip(*cols, strict=True) if cols else [()] * len(geoms)
        names = list(t.df.columns)
        text = np.empty(len(geoms), dtype=object)
        for i, (g, r) in enumerate(zip(shapely.to_geojson(geoms).tolist(), rows, strict=True)):
            p = json.dumps(dict(zip(names, r, strict=True)), allow_nan=False, separators=COMPACT)
            text[i] = f'{{"type":"Feature","geometry":{g},"properties":{p}}}'
        return text, keep
    return store.memo(f"{key}|features|{zoom}", [key], build)


def shapes_collection(store: Store, key: str, box: Bbox | None, limit: int, zoom: int | None = None,
                      **extra: Any) -> Response:
    """Shapes touching a box. Over the limit the largest are kept and "truncated" is true."""
    t = store.shapes(key)
    text, keep = shape_features(store, key, t, zoom)
    rows = np.flatnonzero(t.mask(box) & keep)
    kept = keep_largest(t, rows, limit)
    head = json.dumps({"type": "FeatureCollection", **extra, "truncated": len(rows) > len(kept),
                       "matched": len(rows), "returned": len(kept)}, allow_nan=False, separators=COMPACT)[:-1]
    return Response(f'{head},"features":[{",".join(text[kept].tolist())}]}}', media_type="application/json")


def keep_largest(t: Shapes, rows: np.ndarray, limit: int) -> np.ndarray:
    return rows if len(rows) <= limit else np.sort(rows[np.argsort(-t.size[rows], kind="stable")[:limit]])


def download(body: bytes, media_type: str, filename: str, inline: bool = False) -> Response:
    how = "inline" if inline else "attachment"
    return Response(body, media_type=media_type, headers={"Content-Disposition": f'{how}; filename="{filename}"'})


def targets_csv(features: list[dict], disclaimer: str = DISCLAIMER) -> bytes:
    """One row per target for a spreadsheet. Lists become readable text, and every row carries the disclaimer."""
    extra = [k for k in dict.fromkeys(k for f in features for k in f["properties"])
             if k not in CSV_COLUMNS and k != "bbox"]
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow([*CSV_COLUMNS, *extra, "disclaimer"])
    for f in features:
        p = dict(f["properties"])
        b = p.get("bbox") if isinstance(p.get("bbox"), list) and len(p["bbox"]) == 4 else [None] * 4
        p |= dict(zip(("bbox_west", "bbox_south", "bbox_east", "bbox_north"), b, strict=True))
        if isinstance(p.get("tenements"), list):
            p["tenements"] = "; ".join(str(x) for x in p["tenements"])
        if isinstance(p.get("evidence"), list):
            p["evidence"] = "; ".join(
                f"{e.get('label') or e.get('feature')} ({e['contribution']:+.3f})"
                if isinstance(e.get("contribution"), (int, float)) else str(e.get("label") or e.get("feature"))
                for e in p["evidence"] if isinstance(e, dict))
        row = [p.get(k) for k in (*CSV_COLUMNS, *extra)]
        w.writerow(["" if v is None else json.dumps(v) if isinstance(v, (list, dict)) else v for v in row]
                   + [disclaimer])
    return out.getvalue().encode("utf-8")


def targets_geoparquet(features: list[dict], disclaimer: str = DISCLAIMER) -> bytes:
    """GeoParquet (WGS84). Evidence is kept as JSON text so any reader can open the file."""
    rows = [f["properties"] for f in features]
    cols: dict[str, pa.Array] = {}
    for k in dict.fromkeys(k for r in rows for k in r if k != "geometry"):
        vals = [r.get(k) for r in rows]
        if k == "tenements":
            arr = pa.array([[str(x) for x in v] if isinstance(v, list) else None for v in vals], pa.list_(pa.string()))
        elif k == "bbox":
            arr = pa.array([[float(x) for x in v] if isinstance(v, list) else None for v in vals],
                           pa.list_(pa.float64()))
        elif any(isinstance(v, (list, dict)) for v in vals):
            arr = pa.array([None if v is None else json.dumps(v) for v in vals], pa.string())
        else:
            try:
                arr = pa.array(vals)
            except (pa.ArrowInvalid, pa.ArrowTypeError):  # mixed types in one property
                arr = pa.array([None if v is None else str(v) for v in vals], pa.string())
            if pa.types.is_null(arr.type):
                arr = arr.cast(pa.string())
        cols[k] = arr
    # geopandas writes the geometry column and the "geo" metadata; the attribute columns are added beside it.
    geoms = [shape(f["geometry"]) if f.get("geometry") else None for f in features]
    first = io.BytesIO()
    gpd.GeoDataFrame(geometry=geoms, crs="EPSG:4326").to_parquet(first, index=False)
    geo = pq.read_table(io.BytesIO(first.getvalue()))
    fields = [pa.field(k, a.type) for k, a in cols.items()] + [geo.schema.field("geometry")]
    meta = {b"geo": geo.schema.metadata[b"geo"], b"earthmine_disclaimer": disclaimer.encode()}
    table = pa.Table.from_arrays([*cols.values(), geo.column("geometry")], schema=pa.schema(fields, metadata=meta))
    out = io.BytesIO()
    pq.write_table(table, out)
    return out.getvalue()


# Windows can report script files as plain text, and a browser then refuses to run the map worker.
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("text/javascript", ".mjs")


class _Frontend(StaticFiles):
    """The built web page. Unknown page paths fall back to index.html; unknown /api paths and files stay a 404."""

    async def get_response(self, path: str, scope: Any) -> Response:
        try:
            return await super().get_response(path, scope)
        except StarletteHTTPException as e:
            route = path.replace("\\", "/")
            if e.status_code != 404 or route.startswith(("api", "regions/")) or "." in route.rsplit("/", 1)[-1]:
                raise
            return await super().get_response("index.html", scope)


YEAR = "public, max-age=31536000, immutable"


def create_app(paths: Paths | Mapping[str, str | Path] | None = None, warm: bool = False,
               region: regions.Region = regions.HOME) -> FastAPI:
    """Build the app. `paths` overrides the folders it reads (a Paths, or a dict such as {"processed": some_dir}).

    warm=True reads the files the first page needs in the background, so the first visitor does not wait for them.
    region is another country served inside the main app; it shares the main app's compression and headers.
    """
    store = Store(Paths.coerce(paths), region)
    main = region is regions.HOME
    others = regions.find(store.paths.regions) if main else []
    app = FastAPI(title=f"{NAME} API", version="0.1.0", description=region.disclaimer)
    app.state.store = store
    if main:
        app.add_middleware(GZipMiddleware, minimum_size=2048, compresslevel=5)
        app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                           allow_methods=["GET", "POST"], allow_headers=["*"],
                           expose_headers=["Content-Disposition", "ETag"])

    @app.middleware("http")
    async def cache_built_files(request: Request, call_next: Callable) -> Response:
        """Built script and style files carry a fingerprint in their name, so a browser may keep them for good."""
        response = await call_next(request)
        if request.url.path.startswith("/assets/") and response.status_code == 200:
            response.headers["Cache-Control"] = YEAR
        elif request.url.path in ("/", "/index.html"):
            response.headers["Cache-Control"] = "no-cache"
        return response

    @app.exception_handler(RequestValidationError)
    async def bad_request(request: Request, exc: RequestValidationError) -> JSONResponse:
        parts = [f"{'.'.join(str(x) for x in e.get('loc', ())[1:]) or 'request'}: {e.get('msg', 'not valid')}"
                 for e in exc.errors()]
        return JSONResponse({"detail": "The request is not valid. " + "; ".join(parts)}, status_code=422)

    @app.exception_handler(Exception)
    async def crashed(request: Request, exc: Exception) -> JSONResponse:
        log.exception("unhandled error on %s", request.url.path)
        return JSONResponse({"detail": "The server hit an unexpected error. It is logged on the server."},
                            status_code=500)

    def attempt(fn: Callable[[], Any]) -> Any:
        try:
            return fn()
        except HTTPException:
            return None

    def picture(layer_id: str) -> layers.Picture:
        def read(path: Path) -> layers.Picture:
            st = path.stat()
            return layers.render(path, layer_id, etag=f'"{layer_id}-{st.st_mtime_ns:x}-{st.st_size:x}"')
        return store.load(layer_id, read)

    def target_filter(bbox: str | None, min_score: float | None, max_uncertainty: float | None,
                      kind: str | None) -> list[dict]:
        if kind is not None and kind not in KINDS:
            raise HTTPException(422, detail=f"kind must be one of: {', '.join(KINDS)}")
        return store.targets().select(parse_bbox(bbox), min_score, max_uncertainty, kind)

    def one_target(target_id: str) -> dict:
        f = store.targets().by_id.get(target_id)
        if f is None:
            raise HTTPException(404, detail=f"No target with id '{target_id}'.")
        return f

    # ---- countries -------------------------------------------------------------------------------------------

    @app.get("/api/regions")
    def region_list() -> list[dict]:
        """The countries this server holds. "api" is the start of the address of every call for that country."""
        return [r.public() for r in (region, *(r for r, _ in others))]

    # ---- overview -------------------------------------------------------------------------------------------

    @app.get("/api/meta")
    def meta() -> dict:
        """What this server holds, the disclaimer, and which data files are present."""
        cells, targets = attempt(store.cells), attempt(store.targets)
        deposits = attempt(lambda: store.points("deposits"))
        available = {k: store.exists(k) for k in FILES}
        available |= {"predictions": cells is not None, "targets": targets is not None,
                      "deposits": deposits is not None}
        gold = attempt(lambda: int(commodity_mask(deposits, "GOLD").sum())) if deposits is not None else 0
        bbox = cells.bbox if cells is not None else None
        boxes = [b for b in targets.boxes if b is not None] if targets is not None else []
        if bbox is None and boxes:
            bbox = [min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes),
                    max(b[3] for b in boxes)]
        if bbox is None and main:  # nothing produced yet: fall back to the study region in configs/pilot.yaml
            bbox = attempt_any(lambda: [float(v) for v in config.areas()["main"]])
        version = (cells.model_version if cells is not None else None) or \
            (targets.model_version if targets is not None else None)
        return {"name": NAME, "disclaimer": region.disclaimer, "cell_m": CELL_M, "crs": region.crs,
                "api_crs": "EPSG:4326", "model_version": version, "bbox": bbox,
                "counts": {"cells": len(cells.df) if cells is not None else 0,
                           "targets": len(targets.features) if targets is not None else 0,
                           "deposits": gold if gold is not None else len(deposits.df)},
                "available": available}

    @app.get("/api/layers")
    def layer_list() -> list[dict]:
        """The map layers whose GeoTIFF exists, with picture corners (TL, TR, BR, BL) and a colour legend."""
        out = []
        for lid in LAYER_IDS:
            pic = attempt(lambda lid=lid: picture(lid)) if store.exists(lid) else None
            if pic is None:
                continue
            spec = layers.SPECS[lid] | dict(region.layers.get(lid, {}))  # a country may name its maps itself
            out.append({"id": lid, "title": spec["title"], "description": spec["description"], "bounds": pic.bounds,
                        "legend": layers.legend(lid, pic) | {"label": spec["label"]},
                        "image": f"{region.public()['api']}/layers/{lid}/image.png?v={pic.etag.strip(chr(34))}"})
        return out

    @app.get("/api/layers/{layer_id}/image.png")
    def layer_image(layer_id: str, request: Request) -> Response:
        """RGBA PNG in Web Mercator (EPSG:3857), see-through where there is no data."""
        if layer_id not in layers.SPECS:
            raise HTTPException(404, detail=f"No layer called '{layer_id}'. Layers: {', '.join(LAYER_IDS)}.")
        pic = picture(layer_id)
        # /api/layers hands out the address with the picture's version in it: that copy never changes, so the
        # browser may keep it. Without the version the browser keeps it but checks it is current.
        versioned = request.query_params.get("v") == pic.etag.strip('"')
        headers = {"ETag": pic.etag, "Cache-Control": YEAR if versioned else "no-cache"}
        sent = [t.strip().removeprefix("W/") for t in request.headers.get("if-none-match", "").split(",")]
        if pic.etag in sent:
            return Response(status_code=304, headers=headers)
        return Response(pic.png, media_type="image/png", headers=headers)

    # ---- model output ---------------------------------------------------------------------------------------

    @app.get("/api/cells")
    def cells(bbox: str | None = None, min_score: float | None = Query(None, ge=0, le=1),
              max_uncertainty: float | None = Query(None, ge=0),
              limit: int = Query(20000, ge=1, le=100000)) -> Response:
        """Scored cells as points, highest score first. "truncated" is true when the limit cut the list."""
        c = store.cells()
        m = c.mask(parse_bbox(bbox))
        if min_score is not None:
            m &= c.score >= min_score
        if max_uncertainty is not None:
            m &= c.uncertainty <= max_uncertainty
        rows = c.order[m[c.order]]
        matched, rows = len(rows), rows[:limit]
        props = {"cell_id": c.df["cell_id"].to_numpy()[rows].tolist(), "score": column(c.score[rows], 6),
                 "uncertainty": column(c.uncertainty[rows], 6), "ood_share": column(c.ood_share[rows], 6),
                 "coverage": column(c.coverage[rows], 6)}
        return points_collection(c.lon[rows], c.lat[rows], props, truncated=matched > len(rows),
                                 matched=matched, returned=len(rows))

    @app.get("/api/cells/{cell_id}")
    def cell(cell_id: int) -> dict:
        """One cell with its evidence list (empty when the optional evidence file is absent)."""
        c = store.cells()
        i = c.row(cell_id)
        if i is None:
            raise HTTPException(404, detail=f"No cell with id {cell_id}.")
        ai = {} if c.ai_score is None else {"ai_score": py(c.ai_score[i])}
        return {"cell_id": cell_id, "lon": py(c.lon[i]), "lat": py(c.lat[i]), "score": py(c.score[i]),
                "uncertainty": py(c.uncertainty[i]), "ood_share": py(c.ood_share[i]), "coverage": py(c.coverage[i]),
                **ai, "evidence": store.evidence(cell_id)}

    @app.get("/api/targets")
    def targets(bbox: str | None = None, min_score: float | None = Query(None, ge=0, le=1),
                max_uncertainty: float | None = Query(None, ge=0), kind: str | None = None) -> dict:
        """AI targets (model output), best rank first. min_score compares with each target's best cell."""
        return {"type": "FeatureCollection", "features": target_filter(bbox, min_score, max_uncertainty, kind)}

    @app.get("/api/targets/{target_id}")
    def target(target_id: str) -> dict:
        return one_target(target_id)

    # ---- public records, shown for context ------------------------------------------------------------------

    @app.get("/api/deposits")
    def deposits(bbox: str | None = None, record_class: str | None = None, commodity: str = "GOLD",
                 limit: int = Query(DEPOSIT_LIMIT, ge=1, le=100000)) -> Response:
        """Known mines and deposits from public records. Gold only unless commodity=all (or another commodity).

        record_class takes one or more classes separated by commas. Mines and confirmed deposits are the default.
        Naming another class (for example occurrence_or_prospect), or "all", also reads the occurrences table.
        """
        box = parse_bbox(bbox)
        want = {c.strip() for c in (record_class or "").split(",") if c.strip()}

        def build() -> bytes:
            tables = [store.points("deposits")]
            if ("all" in want or want - DEPOSIT_CLASSES) and store.exists("occurrences"):
                tables.append(store.points("occurrences"))
            lon: list[np.ndarray] = []
            lat: list[np.ndarray] = []
            props: dict[str, list] = {k: [] for k in ("site_code", "name", "site_type", "site_subtype",
                                                      "record_class", "commodity")}
            matched = sent = 0
            for t in tables:
                m = t.mask(box) & commodity_mask(t, commodity)
                if want and "all" not in want:
                    if "record_class" not in t.df.columns:
                        raise unavailable("deposits", "does not follow the agreed format (no record_class column)")
                    m &= t.df["record_class"].isin(want).to_numpy(dtype=bool)
                rows = np.flatnonzero(m)
                matched += len(rows)
                rows = rows[:max(0, limit - sent)]
                sent += len(rows)
                part = t.df.iloc[rows]
                lon.append(t.lon[rows])
                lat.append(t.lat[rows])
                name = next((c for c in ("site_title", "title", "site_name", "name") if c in part.columns), None)
                for key, col in (("site_code", "site_code"), ("name", name), ("site_type", "site_type"),
                                 ("site_subtype", "site_subtype"), ("record_class", "record_class"),
                                 ("commodity", "target_commodity")):
                    props[key] += column(part[col]) if col in part.columns else [None] * len(part)
            return points_collection(np.concatenate(lon), np.concatenate(lat), props, truncated=matched > sent,
                                     matched=matched, returned=sent).body

        # The page asks for all known gold once, with no box. That answer is built once and kept.
        whole_map = box is None and not want and commodity.strip().upper() == "GOLD" and limit == DEPOSIT_LIMIT
        body = store.memo("deposits|gold|all", ["deposits"], build) if whole_map else build()
        return Response(body, media_type="application/json")

    @app.get("/api/geochem")
    def geochem(bbox: str | None = None, element: str = "au", limit: int = Query(20000, ge=1, le=100000)) -> Response:
        """Surface samples that were tested for one element, highest value first. Below-detection results have
        qualifier "<", no value, and the detection limit."""
        box = parse_bbox(bbox)
        t = store.points("geochem")
        el = element.strip().lower()
        known = sorted(c[:-4] for c in t.df.columns if c.endswith("_ppm") and not c.endswith("_dl_ppm"))
        if el not in known:
            raise HTTPException(422, detail=f"No element '{element}'. Elements in the data: {', '.join(known)}.")
        value = t.df[f"{el}_ppm"].to_numpy(dtype="float64", na_value=np.nan)
        qual = t.df[f"{el}_qualifier"] if f"{el}_qualifier" in t.df.columns else None
        tested = qual.notna().to_numpy(dtype=bool) if qual is not None else np.isfinite(value)
        rows = np.flatnonzero(t.mask(box) & tested)
        rows = rows[np.argsort(-np.nan_to_num(value[rows], nan=-np.inf), kind="stable")]
        matched, rows = len(rows), rows[:limit]
        part = t.df.iloc[rows]
        props = {"sampleid": column(part["sampleid"]) if "sampleid" in part.columns else [None] * len(part),
                 "sampletype": column(part["sampletype"]) if "sampletype" in part.columns else [None] * len(part),
                 "value_ppm": column(value[rows]),
                 "qualifier": column(part[f"{el}_qualifier"]) if qual is not None else ["="] * len(part)}
        if f"{el}_dl_ppm" in part.columns:
            props["detection_limit_ppm"] = column(part[f"{el}_dl_ppm"])
        return points_collection(t.lon[rows], t.lat[rows], props, element=el, truncated=matched > len(rows),
                                 matched=matched, returned=len(rows))

    @app.get("/api/drillholes")
    def drillholes(bbox: str | None = None, limit: int = Query(5000, ge=1, le=50000)) -> Response:
        """Drillhole collars inside a bbox (required). Over the limit, an even sample across the box is sent."""
        box = parse_bbox(bbox, required=True)
        t = store.points("drillholes")
        rows = np.flatnonzero(t.mask(box))
        matched = len(rows)
        if matched > limit:
            rows = rows[np.linspace(0, matched - 1, limit).astype(np.int64)]
        part = t.df.iloc[rows]
        props = {k: column(part[k]) if k in part.columns else [None] * len(part)
                 for k in ("collarid", "holetype", "maxdepth")}
        return points_collection(t.lon[rows], t.lat[rows], props, truncated=matched > len(rows),
                                 matched=matched, returned=len(rows))

    @app.get("/api/geology")
    def geology(layer: str = "units", bbox: str | None = None, limit: int = Query(5000, ge=1, le=20000),
                zoom: float | None = Query(None, ge=0, le=30)) -> Response:
        """Mapped rock units (polygons) or faults and folds (lines) that touch a bbox (required).

        Give the map zoom to get shapes without the detail that is too small to see at that zoom: the reply is
        several times smaller. Without it, or from zoom 13 on, shapes come as mapped.
        Over the limit, the largest shapes are kept and "truncated" is true.
        """
        if layer not in GEOLOGY:
            raise HTTPException(422, detail=f"layer must be one of: {', '.join(GEOLOGY)}")
        box = parse_bbox(bbox, required=True)
        return shapes_collection(store, GEOLOGY[layer], box, limit, detail_zoom(zoom), layer=layer)

    @app.get("/api/tenements")
    def tenements(bbox: str | None = None, limit: int = Query(2000, ge=1, le=20000),
                  zoom: float | None = Query(None, ge=0, le=30)) -> Response:
        """Mining tenements. An empty collection with available=false when they have not been ingested."""
        box = parse_bbox(bbox)
        if not store.exists("tenements") or attempt(lambda: store.shapes("tenements")) is None:
            return points_collection(np.empty(0), np.empty(0), {}, available=False, truncated=False, matched=0,
                                     returned=0)  # not ingested, or a table without shapes
        return shapes_collection(store, "tenements", box, limit, detail_zoom(zoom), available=True)

    # ---- the user's own data --------------------------------------------------------------------------------

    @app.post("/api/analyse")
    async def analyse_upload(request: Request, filename: str = Query("upload.csv", max_length=200)) -> dict:
        """Send a file as the request body: a table with coordinates, GeoJSON, or a zipped shapefile.

        Points get the model's score where they fall; areas get a summary of the cells inside them. Number
        columns in a table are compared with the model's rank. Nothing is saved on the server.
        """
        size = request.headers.get("content-length", "")
        if size.isdigit() and int(size) > analyse.MAX_BYTES:
            raise HTTPException(413, detail=f"The file is larger than {analyse.MAX_BYTES // (1024 * 1024)} MB.")
        body = await request.body()
        return await run_in_threadpool(analyse.run, store, body, filename)

    # ---- exports --------------------------------------------------------------------------------------------

    @app.get("/api/export/targets.csv")
    def export_csv(bbox: str | None = None, min_score: float | None = Query(None, ge=0, le=1),
                   max_uncertainty: float | None = Query(None, ge=0), kind: str | None = None) -> Response:
        """Targets as a spreadsheet table. Takes the same filters as /api/targets."""
        feats = target_filter(bbox, min_score, max_uncertainty, kind)
        return download(targets_csv(feats, region.disclaimer), "text/csv; charset=utf-8", "earthmine_targets.csv")

    @app.get("/api/export/targets.geojson")
    def export_geojson(bbox: str | None = None, min_score: float | None = Query(None, ge=0, le=1),
                       max_uncertainty: float | None = Query(None, ge=0), kind: str | None = None) -> Response:
        feats = target_filter(bbox, min_score, max_uncertainty, kind)
        body = json.dumps({"type": "FeatureCollection", "name": "earthmine_targets", "disclaimer": region.disclaimer,
                           "features": feats}, allow_nan=False)
        return download(body.encode("utf-8"), "application/geo+json", "earthmine_targets.geojson")

    @app.get("/api/export/targets.parquet")
    def export_parquet(bbox: str | None = None, min_score: float | None = Query(None, ge=0, le=1),
                       max_uncertainty: float | None = Query(None, ge=0), kind: str | None = None) -> Response:
        feats = target_filter(bbox, min_score, max_uncertainty, kind)
        body = targets_geoparquet(feats, region.disclaimer)
        return download(body, "application/vnd.apache.parquet", "earthmine_targets.parquet")

    @app.get("/api/export/prospectivity.tif")
    def export_tif() -> FileResponse:
        """The main map as a GeoTIFF (float32, the region's metre grid, NaN where there is no score)."""
        if not store.exists("prospectivity"):
            raise unavailable("prospectivity", "has not been produced yet")
        return FileResponse(store.path("prospectivity"), media_type="image/tiff",
                            filename="earthmine_prospectivity_500m.tif")

    @app.get("/api/export/report.pdf")
    def export_report() -> Response:
        """Summary report: disclaimer, model version, overview map and the best 25 targets."""
        store.targets()  # a clear 503 before any drawing starts
        body = store.memo("report_pdf", ["targets", "predictions", "deposits", "prospectivity"],
                          lambda: reports.summary_pdf(store))
        return download(body, "application/pdf", "earthmine_report.pdf", inline=True)

    @app.get("/api/export/targets/{target_id}.pdf")
    def export_target(target_id: str) -> Response:
        """One-page sheet for one target."""
        body = reports.target_pdf(store, one_target(target_id))
        return download(body, "application/pdf", f"earthmine_{re.sub(r'[^A-Za-z0-9_-]', '_', target_id)}.pdf",
                        inline=True)

    # ---- the web page ---------------------------------------------------------------------------------------

    if warm:
        def warm_up() -> None:
            for step in (store.cells, store.targets, lambda: deposits(None, None, "GOLD", DEPOSIT_LIMIT),
                         *(lambda lid=lid: picture(lid) for lid in LAYER_IDS if store.exists(lid)),
                         lambda: analyse.cell_index(store),
                         # geology text for the zoom levels the page shows it at, so the first look is not slow
                         *(lambda k=k, z=z: shape_features(store, k, store.shapes(k), z)
                           for z in range(8, FULL_DETAIL_ZOOM) for k in GEOLOGY.values() if store.exists(k))):
                try:
                    step()
                except Exception as e:  # a missing file is normal before the model has run
                    log.info("warm-up skipped a step: %s", getattr(e, "detail", e))
        threading.Thread(target=warm_up, name="earthmine-warm-up", daemon=True).start()

    for other, folder in others:
        inner = Paths(**{k: folder for k in ("predictions", "targets", "maps", "processed", "frontend", "regions")})
        app.mount(f"/regions/{other.id}", create_app(inner, warm=warm, region=other), name=f"region-{other.id}")

    if not main:
        return app

    if store.paths.frontend.is_dir():
        app.mount("/", _Frontend(directory=store.paths.frontend, html=True), name="frontend")
    else:
        @app.get("/", include_in_schema=False)
        def index() -> dict:
            return {"name": f"{NAME} API", "disclaimer": region.disclaimer, "meta": "/api/meta", "docs": "/docs",
                    "note": "The web page is not built yet (frontend/dist is missing)."}

    return app


def attempt_any(fn: Callable[[], Any]) -> Any:
    """For optional extras such as reading the study region from the config: any failure means "not known"."""
    try:
        return fn()
    except Exception:
        return None


app = create_app(warm=True)
