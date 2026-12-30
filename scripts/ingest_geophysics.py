"""Ingest regional subsets of Geoscience Australia's 2019 national grids via NCI's NetCDF Subset Service.

Usage: ingest_geophysics.py             the original region
       ingest_geophysics.py expansion   core grids for the added areas, then the extra enhancements for every area
"""
from __future__ import annotations

import logging
import os
import random
import re
import shutil
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from threading import Lock

import numpy as np
import requests
import xarray as xr

from earthmine import config
from earthmine.ingestion.download import record

LOCK = Lock()
log = logging.getLogger("ingest_geophysics")
BASE = ("https://thredds.nci.org.au/thredds/ncss/grid/iv65/Geoscience_Australia_Geophysics_Reference_Data_Collection/"
        "national_geophysical_compilations")
GRIDS = {
    "magmap_2019": {
        "tmi_rtp": "Magmap2019/Magmap2019-grid-tmi_rtp-AWAGS_MAG_2019.nc",
        "tmi_rtp_1vd": "Magmap2019/Magmap2019-grid-tmi_rtp_1vd-AWAGS_MAG_2019.nc",
        "tmi_rtp_as": "Magmap2019/Magmap2019-grid-tmi_rtp_as-AWAGS_MAG_2019.nc",
        "tmi_rtp_uc1_2km": "Magmap2019/Magmap2019-grid-tmi_rtp_upcon-UC1km2kmRes-AWAGS_MAG_2019.nc",
        "tmi_rtp_uc4_8km": "Magmap2019/Magmap2019-grid-tmi_rtp_upcon-UC4km8kmRes-AWAGS_MAG_2019.nc",
        "pseudogravity_thd": "Magmap2019/Magmap2019-grid-tmi_rtp_enhancement-PGravTHD-AWAGS_MAG_2019.nc",
    },
    "gravmap_2019": {
        "grv_cscba": "Gravmap2019/Gravmap2019-grid-grv_cscba.nc",
        "grv_cscba_1vd": "Gravmap2019/Gravmap2019-grid-grv_cscba_1vd.nc",
        "grv_dtgir": "Gravmap2019/Gravmap2019-grid-grv_dtgir.nc",
    },
    "radmap_2019": {
        "k_conc": "Radmap2019/Radmap2019-grid-k_conc-Filtered-AWAGS_RAD_2019.nc",
        "th_conc": "Radmap2019/Radmap2019-grid-th_conc-Filtered-AWAGS_RAD_2019.nc",
        "u_conc": "Radmap2019/Radmap2019-grid-u_conc-Filtered-AWAGS_RAD_2019.nc",
    },
}

_M, _G = "Magmap2019/Magmap2019-grid-tmi_rtp{}-AWAGS_MAG_2019.nc", "Gravmap2019/Gravmap2019-grid-{}.nc"
EXTRA = {
    "magmap_2019": {
        "tmi_rtp_05vd": _M.format("_05vd"),
        "mag_bzz": _M.format("_enhancement-Bzz"),
        "mag_psusp": _M.format("_enhancement-PSusp"),
        "mag_phase": _M.format("_enhancement-Phase"),
        "tmi_rtp_uc2_4km": _M.format("_upcon-UC2km4kmRes"),
        "tmi_rtp_uc8_12km": _M.format("_upcon-UC8km12kmRes"),
    },
    "gravmap_2019": {n: _G.format(n) for n in ("grv_cscba_05vd", "grv_cscba_tilt", "grv_dtgir_1vd", "grv_dtgir_tilt")},
}


# Tile size and overlap in degrees, and connections at once. The server refused connections at 32, and ran
# cleanly at 16. A second process started beside the first should use far fewer.
TILE, PAD, WORKERS = 0.5, 0.01, int(os.environ.get("EARTHMINE_GEOPHYSICS_WORKERS", 16))
TILES = ThreadPoolExecutor(WORKERS)
HTTP = requests.Session()  # connections are kept open and reused: the server resets bursts of new ones
HTTP.mount("https://", requests.adapters.HTTPAdapter(pool_connections=4, pool_maxsize=WORKERS + 4))
_VARS: dict[str, str] = {}


def variable(url: str, name: str) -> str:
    """The grid variable's name, read once from the service description."""
    with LOCK:
        if url in _VARS:
            return _VARS[url]
    for attempt in range(6):
        try:
            desc = HTTP.get(url + "/dataset.xml", timeout=120)
            desc.raise_for_status()
            break
        except requests.RequestException:
            if attempt == 5:
                raise
            time.sleep(3 * 2**attempt * random.uniform(0.5, 1.5))
    grids = [g for g in re.findall(r'<grid name="([^"]+)"', desc.text) if g not in ("crs", "lat", "lon")]
    if len(grids) != 1:
        raise RuntimeError(f"{name}: expected one grid variable, found {grids}")
    with LOCK:
        _VARS[url] = grids[0]
    return grids[0]


def tile_boxes(bbox):
    """Overlapping boxes that cover bbox. The overlap means no row or column can fall between two tiles."""
    w, s, e, n = bbox
    return [(x - PAD, y - PAD, min(x + TILE, e) + PAD, min(y + TILE, n) + PAD)
            for x in np.arange(w, e, TILE) for y in np.arange(s, n, TILE)]


def fetch_tile(url, var, box, dest):
    """One small subset. The service has no resume, so a broken transfer restarts; finished tiles are kept."""
    if dest.exists():
        return dest
    w, s, e, n = box
    params = dict(var=var, west=w, east=e, south=s, north=n, horizStride=1, accept="netcdf4-classic")
    for attempt in range(8):
        try:
            r = HTTP.get(url, timeout=300, params=params)
            r.raise_for_status()
            tmp = dest.with_suffix(f".{os.getpid()}.part")
            tmp.write_bytes(r.content)
            with xr.open_dataset(tmp, engine="netcdf4") as x:  # a cut-off transfer fails here and is retried
                x[var].load()
            os.replace(tmp, dest)
            return dest
        except (requests.RequestException, OSError, ValueError, KeyError) as err:
            if attempt == 7:
                raise
            log.warning("%s: retry %d after %s", dest.name, attempt + 1, type(err).__name__)
            time.sleep(min(120, 3 * 2**attempt) * random.uniform(0.5, 1.5))  # spread out tiles that failed together
    raise AssertionError("unreachable")


def stitch(files, var, bbox):
    """Place every tile on the source grid by its own coordinates, then trim to bbox."""
    parts, attrs = [], {}
    for f in files:
        with xr.open_dataset(f, engine="netcdf4") as x:
            v = x[var].squeeze()
            attrs = dict(v.attrs)
            parts.append((v.lat.values, v.lon.values, v.transpose("lat", "lon").values.astype("float32")))
    axes = []
    for k, name in ((0, "lat"), (1, "lon")):  # tiles repeat coordinates with rounding noise, so work in whole steps
        every = np.concatenate([p[k] for p in parts])
        step, origin = float(np.median(np.abs(np.diff(parts[0][k])))), float(every.min())
        index = [np.rint((p[k] - origin) / step).astype(int) for p in parts]
        if max(np.abs((p[k] - origin) / step - i).max() for p, i in zip(parts, index, strict=True)) > 0.01:
            raise RuntimeError(f"tiles do not share one regular {name} axis")
        axes.append((origin, step, index, max(i.max() for i in index) + 1))
    (lat0, dlat, ilat, nlat), (lon0, dlon, ilon, nlon) = axes
    lat, lon = lat0 + dlat * np.arange(nlat), lon0 + dlon * np.arange(nlon)
    out = np.full((nlat, nlon), np.nan, "float32")
    seen = np.zeros(out.shape, bool)
    for (_, _, a), i, j in zip(parts, ilat, ilon, strict=True):
        out[np.ix_(i, j)], seen[np.ix_(i, j)] = a, True
    w, s, e, n = bbox
    # A node that lies on the box edge is kept whichever way its coordinate was rounded.
    i, j = (lat >= s - dlat / 2) & (lat <= n + dlat / 2), (lon >= w - dlon / 2) & (lon <= e + dlon / 2)
    if not seen[np.ix_(i, j)].all():
        raise RuntimeError("tiles leave part of the region uncovered")
    return lat[i][::-1], lon[j], out[np.ix_(i, j)][::-1], attrs  # north at the top, as the source has it


def fetch(job):
    """The service is throttled per connection, so each grid is fetched as many small tiles at once and stitched."""
    ds, name, path, bbox, area = job
    dest = config.area_dir(config.RAW, area) / ds / f"{name}.nc"
    if dest.exists():
        return
    url = f"{BASE}/{path}"
    var = variable(url, name)
    parts = dest.parent / ".tiles" / name
    parts.mkdir(parents=True, exist_ok=True)
    boxes = tile_boxes(bbox)
    files = list(TILES.map(lambda ib: fetch_tile(url, var, ib[1], parts / f"{ib[0]:03d}.nc"), enumerate(boxes)))
    lat, lon, a, attrs = stitch(files, var, bbox)
    stats = dict(variable=var, shape=list(a.shape), units=attrs.get("units"), long_name=attrs.get("long_name"),
                 missing=float(np.isnan(a).mean()), min=float(np.nanmin(a)), max=float(np.nanmax(a)))
    tmp = dest.with_suffix(f".{os.getpid()}.part")
    xr.Dataset({var: (("lat", "lon"), a, attrs)}, coords=dict(lat=lat, lon=lon)).to_netcdf(
        tmp, engine="netcdf4", encoding={var: dict(zlib=True, complevel=4, dtype="float32", _FillValue=np.nan)})
    if dest.exists():  # another process finished it first
        tmp.unlink()
        return
    os.replace(tmp, dest)
    dest.chmod(0o444)
    log.info("%s %s %s", area, name, stats)
    with LOCK:  # recorded per file and before any clean-up, so an interrupted run resumes with full provenance
        record(ds, dest, url, subset_bbox_wgs84=bbox, area=area, tiles=len(boxes),
               note=f"stitched from {len(boxes)} overlapping {TILE} degree subsets, native grid", **stats)
    shutil.rmtree(parts, ignore_errors=True)


def main():
    config.setup_logging()
    areas = config.areas()
    if "expansion" in sys.argv[1:]:
        core = {k: v for k, v in GRIDS.items() if k != "radmap_2019"}  # radiometrics is not a core layer
        jobs = [(ds, n, p, b, a) for a, b in areas.items() if a != "main" for ds, g in core.items()
                for n, p in g.items()]
        jobs += [(ds, n, p, b, a) for a, b in areas.items() for ds, g in EXTRA.items() for n, p in g.items()]
    else:
        jobs = [(ds, n, p, areas["main"], "main") for ds, g in GRIDS.items() for n, p in g.items()]
    if "extras" in sys.argv[1:]:  # only the second batch of grids
        jobs = [j for j in jobs if j[1] in EXTRA[j[0]]]
    for a in sys.argv[1:]:  # areas=main,norseman keeps those areas, in the order given
        if a.startswith("areas="):
            want = a[6:].split(",")
            jobs = sorted((j for j in jobs if j[4] in want), key=lambda j: want.index(j[4]))
    if "reverse" in sys.argv[1:]:  # a second process can work from the other end
        jobs.reverse()
    def safe(job):  # one broken grid must not stop the others; a rerun picks it up
        try:
            fetch(job)
        except Exception:
            log.exception("failed: %s %s", job[4], job[1])
            return job

    with ThreadPoolExecutor(4) as ex:  # grids in progress; their tiles share the TILES pool
        failed = [j for j in ex.map(safe, jobs) if j]
    if failed:
        sys.exit(f"{len(failed)} grids failed. Run again to resume.")


if __name__ == "__main__":
    main()
