"""Italy open data downloads. Each stage can be stopped and run again; finished files are skipped.

Usage: ingest_italy.py <stage> [<stage> ...]     stages: dem, ispra, regions, rimin, geology100k, gravity

Files go to <data>/raw/italy/<dataset>/ and are recorded with checksums in data/metadata/manifest_italy.jsonl
(a separate manifest, because another job may be appending to the main one at the same time).
"""
from __future__ import annotations

import csv
import logging
import ssl
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Lock

import requests
from requests.adapters import HTTPAdapter

from earthmine import config
from earthmine.ingestion.arcgis import save_layer
from earthmine.ingestion.download import download, ensure_recorded

log = logging.getLogger("ingest_italy")
RAW = config.RAW / "italy"
MANIFEST = config.METADATA / "manifest_italy.jsonl"
BBOX = (6.5, 35.4, 18.6, 47.2)  # west, south, east, north: mainland, Sardinia, Sicily and the small islands
DEM = "https://copernicus-dem-30m.s3.amazonaws.com"
LOCK = Lock()


class SystemTrust(HTTPAdapter):
    """Check certificates against the operating system's store. Some public servers leave out an intermediate
    certificate that the bundled list lacks; the system store has it, so verification stays on."""

    def init_poolmanager(self, *a, **kw):
        kw["ssl_context"] = ssl.create_default_context()
        return super().init_poolmanager(*a, **kw)


def session() -> requests.Session:
    s = requests.Session()
    s.mount("https://", SystemTrust(pool_maxsize=16))
    return s


def fetch_all(jobs: list[tuple[str, str, Path]], threads: int, sess: requests.Session, **note) -> None:
    """jobs: (dataset id, url, destination). Stops with a list of what failed, so a rerun resumes."""

    def one(job):
        ds, url, dest = job
        try:
            if not dest.exists():
                download(url, dest, session=sess)
                log.info("%s %.1f MB", dest.name, dest.stat().st_size / 1e6)
            with LOCK:
                ensure_recorded(ds, dest, url, MANIFEST, **note)
        except Exception:
            log.exception("failed: %s", url)
            return url

    with ThreadPoolExecutor(threads) as ex:
        failed = [u for u in ex.map(one, jobs) if u]
    log.info("%d files present, %d failed", len(jobs) - len(failed), len(failed))
    if failed:
        sys.exit(f"{len(failed)} downloads failed. Run the stage again to resume:\n" + "\n".join(failed))


def dem_tiles(names: set[str], bbox=BBOX) -> list[str]:
    """Copernicus tile names (south-west corner) inside the box that exist; sea tiles are not published."""
    w, s, e, n = bbox
    out = []
    for lat in range(int(s // 1), int(-(-n // 1))):
        for lon in range(int(w // 1), int(-(-e // 1))):
            ns, ew = ("N" if lat >= 0 else "S"), ("E" if lon >= 0 else "W")
            name = f"Copernicus_DSM_COG_10_{ns}{abs(lat):02d}_00_{ew}{abs(lon):03d}_00_DEM"
            if name in names:
                out.append(name)
    return out


def dem(sess: requests.Session) -> None:
    listing = sess.get(f"{DEM}/tileList.txt", timeout=120)
    listing.raise_for_status()
    tiles = dem_tiles(set(listing.text.split()))
    log.info("%d elevation tiles cover the Italy box", len(tiles))
    jobs = [("italy_copernicus_dem_glo30", f"{DEM}/{t}/{t}.tif", RAW / "copernicus_dem_glo30" / f"{t}.tif")
            for t in tiles]
    fetch_all(jobs, 6, sess, note="whole 1-degree tile, as published")


SINA = "https://sinacloud.isprambiente.it"
# (dataset id, file name, layer URL). National layers from ISPRA, the geological survey of Italy.
ISPRA = [
    ("italy_gemma_mine_sites", "siti_minerari",
     f"{SINA}/arcgisina/rest/services/db_minerario_inspire/gemma_db4/MapServer/1"),
    ("italy_gemma_mine_sites", "strutture_deposito",
     f"{SINA}/arcgisina/rest/services/db_minerario_inspire/gemma_db4/MapServer/0"),
    ("italy_abandoned_mines_2006", "siti_minerari_dismessi",
     f"{SINA}/arcgisgeo/rest/services/servizi/siti_minerari_dismessi/MapServer/0"),
    ("italy_ore_bodies_1973", "corpi_minerari_1973",
     f"{SINA}/arcgisadv/rest/services/Hosted/CorpiMinerari1973_point_tot/FeatureServer/0"),
    ("italy_sardinia_metallogenic", "mappa_metallogenica",
     f"{SINA}/arcgisadv/rest/services/Hosted/mappa_metallogenica_status/FeatureServer/0"),
    ("italy_exploration_permits", "permessi_istanze",
     f"{SINA}/arcgisadv/rest/services/Hosted/permessi_istanze/FeatureServer/0"),
    ("italy_geology_1m", "faults", f"{SINA}/arcgisgeo/rest/services/geo/SGI_ISPRA_Geologia1M/MapServer/1"),
    ("italy_geology_1m", "units", f"{SINA}/arcgisgeo/rest/services/geo/SGI_ISPRA_Geologia1M/MapServer/2"),
    ("italy_geology_1m", "tectonic_lines", f"{SINA}/arcgisgeo/rest/services/geo/SGI_ISPRA_Geologia1M/MapServer/4"),
    ("italy_geology_1m", "tectonic_units", f"{SINA}/arcgisgeo/rest/services/geo/SGI_ISPRA_Geologia1M/MapServer/5"),
    ("italy_regions", "regioni", f"{SINA}/arcgisgeo/rest/services/servizi/siti_minerari_dismessi/MapServer/1"),
    ("italy_thermal_springs", "hydrothermal_springs",
     f"{SINA}/arcgisgeo/rest/services/CII_500K/CII_500K_completa/MapServer/2"),
]
SARDINIA = "https://webgis.regione.sardegna.it/scaricocartografiaETL/cartaGeologica"
TUSCANY = "https://www502.regione.toscana.it/geoscopio/download/geologia"
# (dataset id, url, file name). Regional files published for direct download under CC BY.
REGIONS = [
    ("italy_sardinia_geology_25k", f"{SARDINIA}/geologiaAreali.zip", "geologiaAreali.zip"),
    ("italy_sardinia_geology_25k", f"{SARDINIA}/geologiaLineari.zip", "geologiaLineari.zip"),
    ("italy_sardinia_geology_25k", f"{SARDINIA}/geologiaPuntuali.zip", "geologiaPuntuali.zip"),
    ("italy_tuscany_geology_10k", f"{TUSCANY}/dbg/DBG_REGIONE_TOSCANA_NOVEMBRE_2018.7z",
     "DBG_REGIONE_TOSCANA_NOVEMBRE_2018.7z"),
    ("italy_tuscany_mineral_resources", f"{TUSCANY}/bd_rimi/BD_RIMI.zip", "BD_RIMI.zip"),
]


def layers(jobs: list[tuple[str, str, str]], sess: requests.Session) -> None:
    """ArcGIS layers saved whole as GeoJSON. The reader stops unless the rows match the server's own count."""
    failed = []
    for ds, name, url in jobs:
        dest = RAW / ds / f"{name}.geojson"
        try:
            if not dest.exists():
                fc = save_layer(url, dest, session=sess)
                log.info("%s/%s: %d rows", ds, name, fc["server_count"])
            ensure_recorded(ds, dest, url, MANIFEST)
        except Exception:
            log.exception("failed: %s", url)
            failed.append(url)
    if failed:
        sys.exit(f"{len(failed)} layers failed. Run the stage again:\n" + "\n".join(failed))


def ispra(sess: requests.Session) -> None:
    layers(ISPRA, sess)


def regions(sess: requests.Session) -> None:
    fetch_all([(ds, url, RAW / ds / name) for ds, url, name in REGIONS], 3, sess)


RIMIN = f"{SINA}/arcgisina/rest/services/db_minerario_inspire/rimin_2023_/MapServer"
RIMIN_LAYERS = {1: "geomital", 5: "indizi_tutti", 6: "sondaggi"}  # occurrence points, all showings, drill collars
# attribute tables, joined to the occurrence points on id = codice
RIMIN_TABLES = {21: "tab_geomital", 23: "tab_geomital_distrmin", 24: "tab_geomital_ele", 25: "tab_geomital_elupr",
                26: "tab_geomital_eluse", 28: "tab_geomital_giaci", 29: "tab_geomital_miner",
                31: "tab_geomital_morfo", 57: "tab_miniere_rimin"}


def table(url: str, dest: Path, sess: requests.Session, page: int = 1000) -> int:
    """A table without geometry, saved as CSV. Stops unless the rows match the server's own count."""
    q = url + "/query"
    want = sess.get(q, params={"where": "1=1", "returnCountOnly": "true", "f": "json"}, timeout=120).json()["count"]
    info = sess.get(url, params={"f": "json"}, timeout=120).json()
    oid = next(f["name"] for f in info["fields"] if f["type"] == "esriFieldTypeOID")
    got = []
    while len(got) < want:
        js = sess.get(q, params={"where": "1=1", "outFields": "*", "orderByFields": oid, "resultOffset": len(got),
                                 "resultRecordCount": page, "f": "json"}, timeout=180).json()
        new = [f["attributes"] for f in js.get("features", [])]
        if not new:
            break
        got += new
    if len(got) != want or len({r[oid] for r in got}) != want:
        raise RuntimeError(f"{url}: got {len(got)} rows, server count {want}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(got[0]))
        w.writeheader()
        w.writerows(got)
    dest.chmod(0o444)
    return want


def rimin(sess: requests.Session) -> None:
    """Archive of the state mineral exploration programme (1982-2005), served by ISPRA. No licence is stated."""
    ds = "italy_rimin_exploration_archive"
    layers([(ds, name, f"{RIMIN}/{i}") for i, name in RIMIN_LAYERS.items()], sess)
    for i, name in RIMIN_TABLES.items():
        dest = RAW / ds / f"{name}.csv"
        if not dest.exists():
            log.info("%s: %d rows", name, table(f"{RIMIN}/{i}", dest, sess))
        ensure_recorded(ds, dest, f"{RIMIN}/{i}", MANIFEST)


SGI3 = "https://sgi3.isprambiente.it/download/gml_zip"
GEO100K = f"{SINA}/arcgisgeo/rest/services/geo/SGI_ISPRA_geologia100K/MapServer"
# National 1:100,000 geological map (ISPRA, CC BY 4.0): the harmonised rock polygons as three direct files,
# and the fault lines, bedding measurements, 1:500,000 polygons and active faults as map-service layers.
GEOLOGY_100K_FILES = [f"Carta_geologica_100k_INSPIRE-GE_{part}.zip" for part in ("nord", "centro", "sud-isole")]
GEOLOGY_100K_LAYERS = [
    ("italy_geology_100k", "faults", f"{GEO100K}/13"),
    ("italy_geology_100k", "bedding", f"{GEO100K}/2"),
    ("italy_geology_500k", "units", f"{GEO100K}/15"),
    ("italy_ithaca_active_faults", "faults",
     f"{SINA}/arcgisadv/rest/services/Hosted/ITHACA_2023_gdb/FeatureServer/0"),
]


def geology100k(sess: requests.Session) -> None:
    ds = "italy_geology_100k"
    fetch_all([(ds, f"{SGI3}/{name}", RAW / ds / name) for name in GEOLOGY_100K_FILES], 3, sess)
    layers(GEOLOGY_100K_LAYERS, sess)


GRAVITY = "https://datapub.gfz.de/download/10.5880.FIDGEO.2020.045gewv/2020-045_Zahorec-et-al_AAGRG.zip"


def gravity(sess: requests.Session) -> None:
    """Pan-Alpine gravity grids (Zahorec et al. 2020, GFZ Data Services, CC BY 4.0). About 4 km nodes, north of 41 N."""
    ds = "italy_pan_alpine_gravity"
    fetch_all([(ds, GRAVITY, RAW / ds / GRAVITY.rsplit("/", 1)[1])], 1, sess)


STAGES = {"dem": dem, "ispra": ispra, "regions": regions, "rimin": rimin, "geology100k": geology100k,
          "gravity": gravity}


def main(argv: list[str]) -> None:
    config.setup_logging()
    unknown = [a for a in argv if a not in STAGES]
    if unknown or not argv:
        sys.exit(f"stages: {', '.join(STAGES)}")
    sess = session()
    for a in argv:
        log.info("stage %s", a)
        STAGES[a](sess)


if __name__ == "__main__":
    main(sys.argv[1:])
