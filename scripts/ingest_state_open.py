"""Open state files found by the data research (docs/data_sources_australia.md).

Usage: ingest_state_open.py          magnetic worms (114 MB)
       ingest_state_open.py big      also the 5 GB company drilling and assay tables

None of these feed the greenfield model: drilling, assays and tenements follow past exploration. They are for
labels (deposit size), for context beside targets, and for a separate, clearly named "all evidence" model.

The files in BY_HAND sit on the department's Data and Software Centre, which refuses this script's client
(HTTP 403). They are open and need no login, so the owner can fetch them in a browser and drop each zip in
the folder shown. This script then records them in the manifest.
"""
import logging
import sys

from earthmine import config
from earthmine.ingestion.download import download, ensure_recorded

log = logging.getLogger("ingest_state_open")
DASC = "https://dasc.dmirs.wa.gov.au/Download/File/{}"
DIRECT = {
    "magnetic_worms": ("WA_magnetic_worms.zip", "https://geodownloads.dmp.wa.gov.au/downloads/geophysics/72204/"
                                               "WA_Magnetics_worms/WA_magnetic_worms.zip"),
}
BIG = {
    "wamex_flat_tables": ("gswa_flat_tables_Nov2026_20261211.sql.zip",
                          "https://exp-gswa-mdhdb-bkt01.s3.ap-southeast-2.amazonaws.com/"
                          "gswa_flat_tables_Nov2026_20261211.sql.zip"),
}
BY_HAND = {
    "minedex_gold_resources": ("dasc_3961_gold_resource_estimates.zip", DASC.format(3961)),
    "minedex_full": ("dasc_3981_minedex_full_csv.zip", DASC.format(3981)),
    "tenements_current": ("dasc_2053_current_tenements_csv.zip", DASC.format(2053)),
    "igc_drill_geochem": ("dasc_5318_igc_pilot_drillhole_geochemistry_csv.zip", DASC.format(5318)),
}

if __name__ == "__main__":
    config.setup_logging()
    failed = []
    for ds, (name, url) in (DIRECT | (BIG if "big" in sys.argv[1:] else {})).items():
        dest = config.RAW / ds / name
        try:
            download(url, dest, max_bytes=6 * 10**9)
            ensure_recorded(ds, dest, url)
            log.info("%s: %.1f MB", name, dest.stat().st_size / 1e6)
        except Exception:
            log.exception("failed: %s", ds)
            failed.append(ds)
    for ds, (name, url) in BY_HAND.items():
        dest = config.RAW / ds / name
        if dest.exists():
            ensure_recorded(ds, dest, url)
            log.info("%s: found and recorded", name)
        else:
            log.info("by hand: open %s and save the file as %s", url, dest)
    if failed:
        sys.exit(f"failed: {failed}. Run again to resume.")
