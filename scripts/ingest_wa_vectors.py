"""Ingest WA government vector layers for the study region from the public SLIP REST service.

Usage: ingest_wa_vectors.py [layer ...]   (default: all original layers)
       ingest_wa_vectors.py expansion    labels, geology and extra layers for the added areas
       ingest_wa_vectors.py drillholes   drill collars for the added areas
"""
from __future__ import annotations

import logging
import sys

from earthmine import config
from earthmine.ingestion.arcgis import save_layer
from earthmine.ingestion.download import ensure_recorded, record

log = logging.getLogger("ingest_wa_vectors")
S = "https://services.slip.wa.gov.au/public/rest/services/SLIP_Public_Services"
GEO, IND = f"{S}/Geology_and_Soils_Map/MapServer", f"{S}/Industry_and_Mining/MapServer"
LAYERS = {
    "minedex": (f"{IND}/0", None),
    "bedrock_500k": (f"{GEO}/4", None),
    "linear_structures_500k": (f"{GEO}/1", None),
    "bedrock_100k": (f"{GEO}/21", None),
    "bedrock_lines_100k": (f"{GEO}/22", None),
    "tectonic_units_500k": (f"{GEO}/14", None),
    "gswa_geochemistry": (f"{GEO}/20", None),
    "linear_structures_100k": (f"{GEO}/23", ["feature", "type", "name"]),
    "magix_survey_areas": (f"{IND}/31", None),
    "open_file_drillholes": (f"{IND}/28", ["collarid", "holetype", "maxdepth", "target_commodity",
                                           "anumber", "period_from", "period_to"]),
}
EXTRA = {
    "regolith_500m_grid": (f"{GEO}/5", None),
    "dyke_suites": (f"{GEO}/25", None),
    "crustal_boundaries_2021": (f"{GEO}/28", None),
}


def main(names):
    config.setup_logging()
    areas, known = config.areas(), LAYERS | EXTRA
    if names == ["expansion"]:
        jobs = [(a, n) for a in areas for n in EXTRA]
        jobs += [(a, n) for a in areas if a != "main"
                 for n in ("minedex", "bedrock_500k", "linear_structures_500k", "gswa_geochemistry")]
    elif names == ["drillholes"]:  # collar positions for the added areas: context for targets, never a feature
        jobs = [(a, "open_file_drillholes") for a in areas if a != "main"]
    else:
        jobs = [("main", n) for n in names or LAYERS]
    for area, name in jobs:
        (url, fields), bbox = known[name], tuple(areas[area])
        dest = config.area_dir(config.RAW, area) / name / "region.geojson"
        if dest.exists():
            ensure_recorded(name, dest, url, subset_bbox_wgs84=bbox, fields=fields or "all", area=area)
            log.info("%s %s already present", area, name)
            continue
        fc = save_layer(url, dest, bbox=bbox, fields=fields)
        record(name, dest, url, subset_bbox_wgs84=bbox, rows=len(fc["features"]),
               server_count=fc["server_count"], fields=fields or "all", area=area)
        log.info("%s %s: %d rows, matches server count", area, name, len(fc["features"]))


if __name__ == "__main__":
    main(sys.argv[1:])
