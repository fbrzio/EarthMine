"""Ingest rasters from openly reachable buckets: Copernicus DEM, ASTER, weathering intensity."""
from __future__ import annotations

import logging
import math
import sys
from concurrent.futures import ThreadPoolExecutor
from threading import Lock

from earthmine import config
from earthmine.ingestion.download import ensure_recorded
from earthmine.ingestion.raster import fetch_window, mosaic

log = logging.getLogger("ingest_open_rasters")
LOCK = Lock()
DEA = "https://dea-public-data.s3.ap-southeast-2.amazonaws.com"
DEM = "https://copernicus-dem-30m.s3.amazonaws.com"
ASTER = {
    "AlOH_Group_Content": None, "AlOH_Group_Composition": None, "Ferric_Oxide_Content": None,
    "Ferric_Oxide_Composition": None, "Ferrous_Iron_Index": None, "MgOH_Group_Content": None,
    "FeOH_Group_Content": None, "Kaolin_Group_Index": None, "Silica_Index": None, "Quartz_Index": None,
    "Opaque_Index": None, "Green_Vegetation": None,
}


def jobs(bbox):
    w, s, e, n = bbox
    lons, lats = range(math.floor(w), math.ceil(e)), range(math.floor(s), math.ceil(n))
    out = []
    for x in lons:
        for y in lats:  # tiles are named by their south-west corner
            name = f"Copernicus_DSM_COG_10_S{-y:02d}_00_E{x:03d}_00_DEM"
            out.append(("copernicus_dem_glo30", f"{DEM}/{name}/{name}.tif", f"tiles/dem_{x}_{y}.tif", None))
            out.append(("weathering_intensity",
                        f"{DEA}/weathering-intensity/v1.0.1/lon_{x}/lat_{y}/WEATHER_INTENSITY_{x}_{y}_intensity.tif",
                        f"tiles/wii_{x}_{y}.tif", None))
    for layer in ASTER:  # SH51 is the 1:1M sheet for 28-32S, 120-126E
        out.append(("aster_geoscience_map",
                    f"{DEA}/ASTER_Geoscience_Map_of_Australia/{layer}/SH51_{layer}_Band1.tif",
                    f"{layer.lower()}.tif", None))
    return out


def main():
    config.setup_logging()
    bbox = tuple(config.load("pilot.yaml")["region"]["bbox_wgs84"])

    note = dict(subset_bbox_wgs84=bbox, note="native-grid window, no resampling")

    def run(j):
        ds, url, rel, nodata = j
        dest = config.RAW / ds / rel
        try:
            if not dest.exists():
                fetch_window(url, bbox, dest, nodata)
                log.info("%s %.1f MB", dest.name, dest.stat().st_size / 1e6)
            with LOCK:  # recorded per file, so a stopped run keeps its provenance
                ensure_recorded(ds, dest, url, **note)
        except Exception:
            log.exception("failed: %s", rel)
            return rel

    with ThreadPoolExecutor(4) as ex:
        failed = [r for r in ex.map(run, jobs(bbox)) if r]
    if failed:
        sys.exit(f"{len(failed)} rasters failed: {failed}. Run again to resume.")
    for ds, pre in (("copernicus_dem_glo30", "dem"), ("weathering_intensity", "wii")):
        tiles = sorted((config.RAW / ds / "tiles").glob(f"{pre}_*.tif"))
        mosaic(tiles, config.INTERIM / f"{pre}.tif")


if __name__ == "__main__":
    main()
