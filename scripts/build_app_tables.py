"""One set of tables for the web app, covering every study area.

Each area keeps its own cleaned tables. The app needs a single file per layer, so the area tables are stacked
here into <processed>/app/. Rows that two overlapping area boxes both hold are kept once.

Usage: build_app_tables.py
"""
import logging

import geopandas as gpd
import pandas as pd

from earthmine import config

log = logging.getLogger("app_tables")
TABLES = ("mineral_deposits", "mineral_occurrences", "surface_geochemistry", "drillhole_collars",
          "geological_units", "geological_faults")
HOME = config.PROCESSED / "app"


def stack(name: str) -> gpd.GeoDataFrame | None:
    parts = []
    for a in config.areas():
        p = config.area_dir(config.PROCESSED, a) / f"{name}.parquet"
        if p.exists():
            parts.append(gpd.read_parquet(p).assign(study_area=a))
        else:
            log.warning("%s: no %s table", a, name)
    if not parts:
        return None
    crs = parts[0].crs
    t = pd.concat([p.to_crs(crs) for p in parts], ignore_index=True)
    # A row held by two overlapping area boxes is the same in every column except the per-area ones.
    same = t.drop(columns=["record_id", "study_area", "geometry"], errors="ignore").astype(str)
    same["shape"] = t.geometry.to_wkb()
    return gpd.GeoDataFrame(t[~same.duplicated()].reset_index(drop=True), geometry="geometry", crs=crs)


if __name__ == "__main__":
    config.setup_logging()
    HOME.mkdir(parents=True, exist_ok=True)
    for n in TABLES:
        t = stack(n)
        if t is not None:
            t.to_parquet(HOME / f"{n}.parquet")
            log.info("%s: %d rows from %d areas", n, len(t), t.study_area.nunique())
