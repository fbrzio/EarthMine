"""Small one-off files the first build fetched by hand: crust age, federal gold maps, deposit sizes,
announced drill results, laterite chemistry, Yilgarn-wide crustal boundaries and the 40 m magnetics metadata.

Usage: ingest_extras.py
"""
from __future__ import annotations

import json
import logging
import sys

import requests

from earthmine import config
from earthmine.ingestion.arcgis import save_layer
from earthmine.ingestion.download import download, ensure_recorded, record

log = logging.getLogger("ingest_extras")
GA, WFS = "https://d28rz98at9flks.cloudfront.net", "https://services.ga.gov.au/gis/earthresource/wfs"
FILES = {  # dataset: (file under raw/<dataset>/, url)
    "nd_model_age": ("Rec2013_044_Data.zip", f"{GA}/77772/Rec2013_044_Data.zip"),
    "ga_gold_targeting": ("Y4_Gold_Targeting.zip", f"{GA}/82617/Y4_Gold_Targeting.zip"),
    "csiro_laterite": ("OFR188.zip", "https://data.csiro.au/dap/ws/v2/collections/65378/data/52738763"),
    "mag_40m": ("metadata.zip", "https://geodownloads.dmp.wa.gov.au/downloads/geophysics/72204/WA_Magnetics_40m/"
                                "Metadata_for_grids_and_images.zip"),
}
FEATURES = {"ga_deposit_sizes": "MineralDepositsSizes", "ga_exploration_results": "ExplorationResults"}
CRUST = ("https://services.slip.wa.gov.au/public/rest/services/SLIP_Public_Services/Geology_and_Soils_Map/"
         "MapServer/28")


def one_file(ds, name, url):
    dest = config.RAW / ds / name
    if dest.exists():
        return ensure_recorded(ds, dest, url)
    download(url, dest)
    record(ds, dest, url)
    log.info("%s %.1f MB", dest.name, dest.stat().st_size / 1e6)


def one_layer(ds, layer):
    dest = config.RAW / ds / f"{layer}.json"
    url = f"{WFS}?typeNames=ama:{layer}"
    if dest.exists():
        return ensure_recorded(ds, dest, url)
    r = requests.get(WFS, timeout=600, params=dict(service="WFS", version="2.0.0", request="GetFeature",
                                                    typeNames=f"ama:{layer}", outputFormat="application/json"))
    r.raise_for_status()
    n = len(json.loads(r.content)["features"])  # fails loudly if the server sent an error page
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(r.content)
    record(ds, dest, url, rows=n)
    log.info("%s: %d rows", layer, n)


def crust():
    """Crustal boundaries for the whole study box. Fetched again when the box has grown since the last fetch."""
    dest, box = config.RAW / "crustal_boundaries_2021" / "yilgarn.geojson", config.study_box()
    side = dest.with_suffix(".box.json")
    if dest.exists() and side.exists() and json.loads(side.read_text(encoding="utf-8")) == list(box):
        return
    fc = save_layer(CRUST, dest, bbox=box)
    side.write_text(json.dumps(list(box)), encoding="utf-8")
    record("crustal_boundaries_2021", dest, CRUST, subset_bbox_wgs84=box, rows=len(fc["features"]),
           server_count=fc["server_count"], area="yilgarn")


def main():
    config.setup_logging()
    jobs = [(one_file, (ds, name, url)) for ds, (name, url) in FILES.items()]
    jobs += [(one_layer, (ds, layer)) for ds, layer in FEATURES.items()] + [(crust, ())]
    failed = []
    for fn, args in jobs:  # one refused link must not stop the files after it
        try:
            fn(*args)
        except Exception:
            log.exception("failed: %s %s", fn.__name__, args)
            failed.append(args)
    if failed:
        sys.exit(f"{len(failed)} downloads failed: {failed}")


if __name__ == "__main__":
    main()
