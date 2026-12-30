"""Paged ArcGIS REST reader. Raises unless the rows fetched match the server's own count."""
from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests
from shapely.geometry import box, shape


class ArcGISError(RuntimeError):
    pass


def _get(url: str, params: dict, session, retries: int = 4) -> dict:
    for attempt in range(retries + 1):
        try:
            r = session.post(url, data=params, timeout=180) if len(str(params)) > 1800 else \
                session.get(url, params=params, timeout=180)
            r.raise_for_status()
            js = r.json()
            if "error" in js:
                raise ArcGISError(str(js["error"]))
            return js
        except (requests.RequestException, ValueError, ArcGISError):
            if attempt == retries:
                raise
            time.sleep(2 * 2**attempt)
    raise AssertionError("unreachable")


def layer_info(layer_url: str, session=requests) -> dict:
    return _get(layer_url, {"f": "json"}, session)


def drop_edge_rows(feats: list[dict], oid: str, bbox, ids: set, tol: float = 1e-6) -> list[dict]:
    """The service's paged queries round the box edge differently from its counts, so a feature that only touches
    the edge can appear as an extra row. Drop such rows, and only such rows."""
    edge = box(*bbox).buffer(-tol)
    return [f for f in feats if f["properties"].get(oid) in ids or shape(f["geometry"]).intersects(edge)]


def fetch_layer(layer_url: str, bbox: tuple[float, float, float, float] | None = None, where: str = "1=1",
                page: int | None = None, fields: list[str] | None = None, workers: int = 3,
                session=requests) -> dict:
    """Return a WGS84 GeoJSON FeatureCollection for a layer, optionally limited to a lon/lat bbox."""
    info = layer_info(layer_url, session)
    page = page or int(info.get("maxRecordCount") or 1000)
    oid = info.get("objectIdField") or next(
        (f["name"] for f in info.get("fields", []) if f["type"] == "esriFieldTypeOID"), None)
    base = {"where": where}
    if bbox:
        base |= {"geometry": ",".join(map(str, bbox)), "geometryType": "esriGeometryEnvelope", "inSR": 4326,
                 "spatialRel": "esriSpatialRelIntersects"}
    q = layer_url.rstrip("/") + "/query"
    expected = _get(q, base | {"returnCountOnly": "true", "f": "json"}, session)["count"]
    if fields and oid and oid not in fields:
        fields = [oid, *fields]

    def get_page(offset: int) -> list[dict]:
        p = base | {"outFields": ",".join(fields) if fields else "*", "outSR": 4326, "f": "geojson",
                    "resultOffset": offset, "resultRecordCount": page}
        if oid:
            p["orderByFields"] = oid
        return _get(q, p, session).get("features", [])

    with ThreadPoolExecutor(workers) as ex:
        feats = [f for pg in ex.map(get_page, range(0, expected, page)) for f in pg]
    if len(feats) > expected and bbox and oid:
        feats = drop_edge_rows(feats, oid, bbox, set(_get(
            q, base | {"returnIdsOnly": "true", "f": "json"}, session).get("objectIds") or []))
    if len(feats) != expected:
        raise ArcGISError(f"{layer_url}: got {len(feats)} rows, server count {expected}")
    if oid and len({f["properties"].get(oid, i) for i, f in enumerate(feats)}) != expected:
        raise ArcGISError(f"{layer_url}: duplicate rows across pages")
    return {"type": "FeatureCollection", "features": feats, "source_layer": info.get("name"),
            "source_fields": info.get("fields"), "server_count": expected}


def save_layer(layer_url: str, dest: Path, **kw) -> dict:
    fc = fetch_layer(layer_url, **kw)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        dest.chmod(0o644)
    dest.write_text(json.dumps(fc))
    dest.chmod(0o444)
    return fc
