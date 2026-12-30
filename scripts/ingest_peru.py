"""Download the open data for the Peru gold study. Nothing here needs a login or an accepted form.

Usage: ingest_peru.py vectors|tables|grids|dem|pictures|satellite|satellite_plan [dataset ...]
Sources, boxes and layer lists are in configs/peru.yaml. Every stage skips what is already on disk, so a stopped run
can simply be started again. Files land in <data>/raw/peru/<dataset>/ (or raw/global/ for worldwide files) and each
one is recorded in the manifest with its checksum.
"""
from __future__ import annotations

import gzip
import json
import logging
import math
import re
import shutil
import ssl
import sys
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Lock

import requests
from requests.adapters import HTTPAdapter
from shapely.geometry import box, shape
from shapely.ops import unary_union

from earthmine import config
from earthmine.ingestion.download import download, ensure_recorded

log = logging.getLogger("ingest_peru")
LOCK = Lock()
CFG = config.load("peru.yaml")
ROOTS = {"peru": config.RAW / "peru", "global": config.RAW / "global"}
SHAPES = {"esriGeometryPolygon", "esriGeometryPolyline"}


class SystemTrust(HTTPAdapter):
    """Check certificates against the operating system's store as well as the bundled list. INGEMMET's server
    leaves out an intermediate certificate that only the system store can supply. Checking stays switched on."""

    def init_poolmanager(self, *a, **kw):
        kw["ssl_context"] = ssl.create_default_context()
        return super().init_poolmanager(*a, **kw)


def session() -> requests.Session:
    s = requests.Session()
    s.mount("https://", SystemTrust(pool_maxsize=8))
    return s


def plain(text: str) -> str:
    """Text without accents, so names compare and file names stay simple."""
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", plain(text).lower()).strip("_")[:60]


def personal(name: str) -> bool:
    """True for a column that names a person or a company. Such columns are never requested."""
    n, c = plain(name).upper(), CFG["ingemmet"]
    return n in c["personal_exact"] or any(p in n for p in c["personal_substrings"])


def ask(sess, url: str, tries: int = 6, **params) -> dict:
    for attempt in range(tries):
        try:
            long = len(str(params)) > 1500
            r = sess.post(url, data=params, timeout=240) if long else sess.get(url, params=params, timeout=240)
            r.raise_for_status()
            js = r.json()
            if "error" in js:
                raise ValueError(str(js["error"]))
            return js
        except (requests.RequestException, ValueError):
            if attempt == tries - 1:
                raise
            time.sleep(3 * 2**attempt)
    raise AssertionError("unreachable")


def chunk_rows(sess, q: str, oid: str, chunk: list[int], base: dict) -> list[dict]:
    """Features for a run of object ids. The server has no paging, so rows are asked for by id range; a range that
    comes back short (too big a reply, or a server error) is cut in half and asked again."""
    feats: list[dict] = []
    try:
        js = ask(sess, q, tries=3, where=f"{oid}>={chunk[0]} AND {oid}<={chunk[-1]}", **base)
        feats = js.get("features") or []
        cut = js.get("exceededTransferLimit") or (js.get("properties") or {}).get("exceededTransferLimit")
        ok = len(feats) == len(chunk) and not cut
    except (requests.RequestException, ValueError):
        if len(chunk) == 1:
            raise
        ok = False
    if ok:
        return feats
    if len(chunk) == 1:
        raise RuntimeError(f"{q}: id {chunk[0]} returned {len(feats)} rows")
    half = len(chunk) // 2
    return chunk_rows(sess, q, oid, chunk[:half], base) + chunk_rows(sess, q, oid, chunk[half:], base)


def pull_layer(sess, dataset: str, service: str, layer: int, page: int | None = None) -> dict:
    """One map-server layer to a gzipped file with one GeoJSON feature per line, checked against the server's count."""
    c = CFG["ingemmet"]
    url = f"{c['root']}/{service}/MapServer/{layer}"
    info = ask(sess, url, f="json")
    out = ROOTS["peru"] / dataset / f"{service}_{layer}_{slug(info['name'])}.geojsonl.gz"
    meta = out.with_suffix("").with_suffix(".json")
    extra = {"licence": "GEOCATMIN terms: credit INGEMMET; redistribution and commercial use not cleared"}
    if out.exists() and meta.exists():
        with LOCK:
            ensure_recorded(f"peru_{dataset}", out, url, **extra)
        return json.loads(meta.read_text(encoding="utf-8"))
    q = url + "/query"
    got = ask(sess, q, where="1=1", returnIdsOnly="true", f="json")
    oid, ids = got.get("objectIdFieldName") or info.get("objectIdField"), sorted(got.get("objectIds") or [])
    count = ask(sess, q, where="1=1", returnCountOnly="true", f="json")["count"]
    if len(ids) != count:
        raise RuntimeError(f"{url}: {len(ids)} ids but the server counts {count} rows")
    fields = info.get("fields") or []
    dropped = [f["name"] for f in fields if personal(f["name"])]
    keep = [f["name"] for f in fields
            if f["name"] not in dropped and "." not in f["name"] and f["type"] != "esriFieldTypeGeometry"]
    base = {"outFields": ",".join(keep) if dropped else "*", "outSR": 4326, "f": "geojson", "geometryPrecision": 6}
    shape = info.get("geometryType")
    if shape in SHAPES:
        base["maxAllowableOffset"] = c["tolerance_deg"]
    step = min(int(info.get("maxRecordCount") or 1000), page or (c["polygon_page"] if shape in SHAPES else c["page"]))
    chunks = [ids[i:i + step] for i in range(0, len(ids), step)]
    parts = out.with_name(out.name + ".parts")
    parts.mkdir(parents=True, exist_ok=True)
    log.info("%s/%s %s: %d rows in %d requests", service, layer, info["name"], count, len(chunks))
    done = [0]

    def save(chunk: list[int]) -> Path:
        p = parts / f"{chunk[0]}_{chunk[-1]}.jsonl"
        if not p.exists():
            rows = chunk_rows(sess, q, oid, chunk, base)
            tmp = p.with_suffix(".tmp")
            tmp.write_text("".join(json.dumps(f, ensure_ascii=False, separators=(",", ":")) + "\n" for f in rows),
                           encoding="utf-8", newline="\n")
            tmp.replace(p)
        with LOCK:
            done[0] += 1
            if done[0] % max(1, len(chunks) // 10) == 0:
                log.info("%s/%s: %d of %d requests", service, layer, done[0], len(chunks))
        return p

    with ThreadPoolExecutor(c["threads"]) as ex:
        files = list(ex.map(save, chunks))
    tmp, n = out.with_name(out.name + ".part"), 0
    with gzip.open(tmp, "wt", encoding="utf-8", newline="\n") as z:
        for p in files:
            with p.open(encoding="utf-8") as f:
                for line in f:
                    z.write(line)
                    n += 1
    if n != count:
        raise RuntimeError(f"{url}: wrote {n} rows, the server counts {count}")
    tmp.replace(out)
    out.chmod(0o444)
    shutil.rmtree(parts)
    note = {"url": url, "layer": info["name"], "rows": count, "geometry": shape, "fields": keep if dropped else
            [f["name"] for f in fields], "fields_not_requested": dropped, "query": base,
            "retrieved": time.strftime("%Y-%m-%dT%H:%M:%S"), **extra}
    meta.write_text(json.dumps(note, ensure_ascii=False, indent=1), encoding="utf-8")
    with LOCK:
        ensure_recorded(f"peru_{dataset}", out, url, rows=count, **extra)
    log.info("%s: %d rows, %.1f MB", out.name, count, out.stat().st_size / 1e6)
    return note


def vectors(only: list[str]) -> list[str]:
    sess, c, failed = session(), CFG["ingemmet"], []
    for dataset, spec in c["services"].items():
        if only and dataset not in only:
            continue
        try:
            layers = spec["layers"]
            if layers == "all":
                svc = ask(sess, f"{c['root']}/{spec['service']}/MapServer", f="json")
                layers = [x["id"] for x in svc.get("layers", []) if x.get("type") == "Feature Layer"]
        except Exception:
            log.exception("failed to list %s", spec["service"])
            failed.append(dataset)
            continue
        for layer in layers:
            if any((ROOTS["peru"] / dataset).glob(f"{spec['service']}_{layer}_*.json")):
                continue  # the side file is written last, so the layer is complete and the server is left alone
            try:
                pull_layer(sess, dataset, spec["service"], layer, spec.get("page"))
            except Exception:
                log.exception("failed: %s layer %s", spec["service"], layer)
                failed.append(f"{dataset}/{layer}")
    return failed


def fetch(jobs: list[tuple[str, str, Path, dict]], workers: int = 4) -> list[str]:
    """Download (dataset id, url, destination, manifest notes) jobs. A missing file (404) is skipped when the job
    says it may be missing, as with map tiles that are all sea."""
    sess = session()

    def run(job) -> str | None:
        ds, url, dest, extra = job
        optional, sign = extra.pop("optional", False), extra.pop("sign", None)
        try:
            if not dest.exists():
                if optional and sess.head(url, allow_redirects=True, timeout=60).status_code == 404:
                    log.info("not on the server (skipped): %s", url)
                    return None
                download(sign(url) if sign else url, dest, session=sess)  # the manifest keeps the plain address
                log.info("%s %.1f MB", dest.name, dest.stat().st_size / 1e6)
            with LOCK:
                ensure_recorded(ds, dest, url, **extra)
        except Exception:
            log.exception("failed: %s", url)
            return dest.name
        return None

    with ThreadPoolExecutor(workers) as ex:
        return [r for r in ex.map(run, jobs) if r]


def file_jobs(stage: str, only: list[str]) -> list[tuple[str, str, Path, dict]]:
    return [(f["dataset"], f["url"], ROOTS[f["root"]] / f["dataset"].removeprefix("peru_") / f["name"], {})
            for f in CFG["files"][stage] if not only or f["dataset"] in only]


def corner(x: int, y: int, lat_digits: int = 2) -> tuple[str, str]:
    """Tile name parts for a south-west corner, such as ("S12", "W077")."""
    return f"{'S' if y < 0 else 'N'}{abs(y):0{lat_digits}d}", f"{'W' if x < 0 else 'E'}{abs(x):03d}"


def grid_jobs(only: list[str]) -> list[tuple[str, str, Path, dict]]:
    jobs = file_jobs("grids", only)
    g = CFG["ggmplus"]
    if not only or "peru_ggmplus" in only:
        for y in g["lats"]:
            for x in g["lons"]:
                name = "".join(corner(x, y)) + ".dg"
                jobs.append(("peru_ggmplus", f"{g['root']}/{name}", ROOTS["peru"] / "ggmplus" / name,
                             {"optional": True}))
    return jobs


def dem_jobs(only: list[str]) -> list[tuple[str, str, Path, dict]]:
    """Copernicus elevation tiles: 90 m for the whole country, 30 m for the padded study boxes."""
    pad, sess, jobs = CFG["box_pad_deg"], session(), []
    padded = [(w - pad, s - pad, e + pad, n + pad) for w, s, e, n in CFG["boxes"].values()]
    for ds, code, bucket, boxes in (("peru_copernicus_dem_glo90", 30, "copernicus-dem-90m", [CFG["country_box"]]),
                                    ("peru_copernicus_dem_glo30", 10, "copernicus-dem-30m", padded)):
        if only and ds not in only:
            continue
        root = f"https://{bucket}.s3.eu-central-1.amazonaws.com"  # the bucket's own region
        listed = set(sess.get(f"{root}/tileList.txt", timeout=120).text.split())
        corners = {(x, y) for w, s, e, n in boxes for x in range(math.floor(w), math.ceil(e))
                   for y in range(math.floor(s), math.ceil(n))}
        for x, y in sorted(corners):
            lat, lon = corner(x, y)
            name = f"Copernicus_DSM_COG_{code}_{lat}_00_{lon}_00_DEM"
            if name in listed:  # tiles that are all sea do not exist
                jobs.append((ds, f"{root}/{name}/{name}.tif",
                             ROOTS["peru"] / ds.removeprefix("peru_") / f"{name}.tif", {}))
    return jobs


def padded() -> dict[str, tuple[float, float, float, float]]:
    pad = CFG["box_pad_deg"]
    return {k: (w - pad, s - pad, e + pad, n + pad) for k, (w, s, e, n) in CFG["boxes"].items()}


def pictures(only: list[str]) -> list[str]:
    """INGEMMET's picture products for each study box. A picture with nothing in the box is not kept."""
    import rasterio

    sess, c, failed = session(), CFG["ingemmet"], []
    for name, spec in CFG["pictures"].items():
        if only and name not in only:
            continue
        url, px = f"{c['root']}/{spec['service']}/ImageServer", spec["pixel_deg"]
        for label, (w, s, e, n) in padded().items():
            for rid, rname in (spec.get("rasters") or {None: "mosaic"}).items():
                dest = ROOTS["peru"] / name / f"{rname}_{label}.tif"
                empty = dest.with_suffix(".empty")
                if empty.exists():
                    continue
                try:
                    if not dest.exists():
                        size = (round((e - w) / px), round((n - s) / px))
                        if size[0] > 15000 or size[1] > 4100:
                            raise ValueError(f"{label}: {size} is beyond what the server will export in one piece")
                        params = {"bbox": f"{w},{s},{e},{n}", "bboxSR": 4326, "imageSR": 4326, "format": "tiff",
                                  "size": f"{size[0]},{size[1]}", "pixelType": "U8", "f": "image",
                                  "interpolation": "RSP_NearestNeighbor"}
                        if rid is not None:
                            params["mosaicRule"] = json.dumps({"mosaicMethod": "esriMosaicLockRaster",
                                                               "lockRasterIds": [rid]})
                        r = sess.get(url + "/exportImage", params=params, timeout=900)
                        r.raise_for_status()
                        if "tiff" not in r.headers.get("Content-Type", ""):
                            raise ValueError(f"not an image: {r.text[:200]}")
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        tmp = dest.with_suffix(".part")
                        tmp.write_bytes(r.content)
                        with rasterio.open(tmp) as d:
                            blank = int(d.read().max()) == 0
                        if blank:
                            tmp.unlink()
                            empty.write_text("the product has no data in this box\n")
                            log.info("%s: nothing in %s", rname, label)
                            continue
                        tmp.replace(dest)
                        dest.chmod(0o444)
                        log.info("%s %.1f MB", dest.name, dest.stat().st_size / 1e6)
                    ensure_recorded(f"peru_{name}", dest, url, subset_bbox_wgs84=[w, s, e, n], pixel_deg=px,
                                    note="8-bit colour picture exported by the server, not measured values")
                except Exception:
                    log.exception("failed: %s %s", rname, label)
                    failed.append(dest.name)
    return failed


def land(bounds: tuple[float, float, float, float]):
    """The part of a box that the 1:1,000,000 geological map covers, so that scenes of open sea are not fetched.
    The whole box if that map has not been downloaded yet."""
    files = sorted((ROOTS["peru"] / "geology_1m").glob("SERV_GEOLOGIA_AUX_17_*.geojsonl.gz"))
    whole = box(*bounds)
    if not files:
        log.warning("1:1,000,000 geology not on disk yet: using the whole box, sea included")
        return whole
    near = []
    with gzip.open(files[0], "rt", encoding="utf-8") as f:
        for line in f:
            g = json.loads(line).get("geometry")
            if g:
                poly = shape(g)
                if poly.intersects(whole):
                    near.append(poly.buffer(0))
    return unary_union(near).buffer(0.01).intersection(whole)


def stac(sess, api: str, body: dict) -> list[dict]:
    """Every item of a catalogue search, following its 'next' links."""
    items, url = [], f"{api}/search"
    while True:
        r = sess.post(url, json=body, timeout=180)
        r.raise_for_status()
        js = r.json()
        items += js.get("features", [])
        nxt = next((k for k in js.get("links", []) if k.get("rel") == "next"), None)
        if not nxt or not js.get("features"):
            return items
        url, body = nxt["href"], {**body, **(nxt.get("body") or {})}


def cloud(item: dict) -> float:
    v = item["properties"].get("eo:cloud_cover")
    return 100.0 if v is None else float(v)


def cover(items: list[dict], target, tiers: list[float], least: float = 0.004) -> tuple[list[dict], float]:
    """Scenes that together cover the target: the clearest tier first, and within a tier the scene that adds the most
    new ground. Returns the scenes and the share of the target left uncovered."""
    left, picked, used = target, [], set()
    shapes = [(it, shape(it["geometry"]).buffer(0)) for it in items]
    shapes = [(it, g) for it, g in shapes if g.intersects(target)]
    for tier in tiers:
        pool = [(it, g) for it, g in shapes if cloud(it) < tier and it["id"] not in used]
        while pool and left.area > 0.005 * target.area:
            gain, _, i = max((round(g.intersection(left).area / target.area, 3), -cloud(it), i)
                             for i, (it, g) in enumerate(pool))
            if gain < least:
                break
            it, g = pool.pop(i)
            picked.append(it)
            used.add(it["id"])
            left = left.difference(g)
    return picked, left.area / target.area


class Signer:
    """Adds Planetary Computer's short-lived read token to a file address. The token is handed out with no login."""

    def __init__(self, sess, url: str):
        self.sess, self.url, self.token, self.at = sess, url, "", 0.0

    def __call__(self, href: str) -> str:
        with LOCK:
            if time.time() - self.at > 1200:
                r = self.sess.get(self.url, timeout=60)
                r.raise_for_status()
                self.token, self.at = r.json()["token"], time.time()
        return f"{href}?{self.token}"


def satellite_jobs(only: list[str]) -> list[tuple[str, str, Path, dict]]:
    sess, jobs = session(), []
    for name, spec in CFG["satellite"].items():
        if only and name not in only:
            continue
        sign = Signer(sess, spec["token"]) if spec.get("token") else None
        folder, seen = ROOTS["peru"] / name, set()
        folder.mkdir(parents=True, exist_ok=True)
        for label, bounds in padded().items():
            plan = folder / f"scenes_{label}.json"
            if plan.exists():  # keep the first choice, so a second run fetches the same scenes
                picked = json.loads(plan.read_text(encoding="utf-8"))["scenes"]
            else:
                body = {"collections": [spec["collection"]], "bbox": list(bounds), "limit": 200,
                        "query": {"eo:cloud_cover": {"lt": max(spec["cloud_tiers"])}}}
                if spec.get("datetime"):
                    body["datetime"] = spec["datetime"]
                items = [it for it in stac(sess, spec["api"], body) if all(a in it["assets"] for a in spec["assets"])]
                if name == "sentinel2":  # thousands of repeats: keep the four fullest, clearest passes of each tile
                    best: dict[str, list[dict]] = {}
                    for it in items:
                        best.setdefault(it["properties"].get("s2:mgrs_tile", it["id"]), []).append(it)
                    items = [it for group in best.values() for it in sorted(group, key=lambda it: (
                        round(float(it["properties"].get("s2:nodata_pixel_percentage") or 0) / 5), cloud(it)))[:4]]
                chosen, missing = cover(items, land(bounds), spec["cloud_tiers"])
                picked = [{"id": it["id"], "cloud": cloud(it), "datetime": it["properties"].get("datetime"),
                           "assets": {a: it["assets"][a]["href"] for a in spec["assets"]}} for it in chosen]
                plan.write_text(json.dumps({"box": label, "bounds": bounds, "candidates": len(items),
                                            "share_of_land_not_covered": round(missing, 4), "scenes": picked},
                                           indent=1), encoding="utf-8")
                log.info("%s %s: %d scenes from %d candidates, %.1f%% of land not covered", name, label, len(picked),
                         len(items), 100 * missing)
            for it in picked:
                if it["id"] in seen:  # boxes overlap at their padded edges
                    continue
                seen.add(it["id"])
                for a, href in it["assets"].items():
                    extra = {"scene": it["id"], "cloud": it["cloud"]} | ({"sign": sign} if sign else {})
                    jobs.append((f"peru_{name}", href, folder / it["id"] / f"{a}{Path(href).suffix}", extra))
    return jobs


def main(stage: str, only: list[str]) -> None:
    config.setup_logging()
    if stage == "vectors":
        failed = vectors(only)
    elif stage == "tables":
        failed = fetch(file_jobs("tables", only))
    elif stage == "grids":
        failed = fetch(grid_jobs(only))
    elif stage == "dem":
        failed = fetch(dem_jobs(only), workers=6)
    elif stage == "pictures":
        failed = pictures(only)
    elif stage in ("satellite", "satellite_plan"):
        jobs = satellite_jobs(only)
        log.info("%d files in %d scenes", len(jobs), len({j[3]["scene"] for j in jobs}))
        failed = fetch(jobs, workers=6) if stage == "satellite" else []
    else:
        sys.exit(__doc__)
    if failed:
        sys.exit(f"{len(failed)} failed: {failed}. Run again to resume.")
    log.info("stage %s finished with nothing failed", stage)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "", sys.argv[2:])
