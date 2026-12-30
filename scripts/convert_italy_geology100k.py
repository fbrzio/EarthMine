"""Turn the national 1:100,000 geological map (ISPRA, INSPIRE GML in three zips) into one polygon table.

The GML holds map polygons (MappedFeature) that point to rock units (GeologicUnit). Each unit carries harmonised
rock types, the geological process and setting, and an older and younger named age. The files are read as a
stream, so nothing is unpacked to disk.

Writes <data>/interim/italy/geology_100k.parquet (one row per polygon, EPSG:4258) and prints the class counts.
"""
from __future__ import annotations

import logging
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely
from italy_lib import INTERIM, RAW

from earthmine import config

log = logging.getLogger("convert_italy_geology100k")
GML = "{http://www.opengis.net/gml/3.2}"
GE = "{http://inspire.ec.europa.eu/schemas/ge-core/4.0}"
XLINK = "{http://www.w3.org/1999/xlink}"
PARTS = ("nord", "centro", "sud-isole")
BOX = (5.0, 34.0, 20.0, 48.5)  # every coordinate must fall in here (longitude, latitude)


def ring(el) -> np.ndarray:
    """A ring's coordinates as (longitude, latitude). The file stores latitude first (EPSG:4258 axis order)."""
    a = np.array(el.find(f"{GML}LinearRing/{GML}posList").text.split(), "float64").reshape(-1, 2)[:, ::-1]
    lon, lat = a[:, 0], a[:, 1]
    if lon.min() < BOX[0] or lon.max() > BOX[2] or lat.min() < BOX[1] or lat.max() > BOX[3]:
        raise ValueError(f"coordinates outside Italy: {a.min(axis=0)} to {a.max(axis=0)}")
    return a


def shape(el) -> shapely.Geometry:
    polys = [shapely.Polygon(ring(p.find(f"{GML}exterior")), [ring(i) for i in p.findall(f"{GML}interior")])
             for p in el.iter(f"{GML}Polygon")]
    if not polys:
        raise ValueError("a map feature without a polygon")
    return polys[0] if len(polys) == 1 else shapely.MultiPolygon(polys)


def title(el) -> str:
    return "" if el is None else (el.get(f"{XLINK}title") or "")


def unit(el) -> dict:
    liths = [t for t in (title(m) for m in el.iter(f"{GE}material")) if t]
    ev = el.find(f"{GE}geologicHistory/{GE}GeologicEvent")
    get = lambda name: title(ev.find(f"{GE}{name}")) if ev is not None else ""  # noqa: E731
    return {"unit_name": (el.findtext(f"{GML}name") or "").strip(),
            "lith1": liths[-1] if liths else "",            # the most specific rock type is listed last
            "lith2": liths[-2] if len(liths) > 1 else "",
            "lith_all": "|".join(liths),
            "process": get("eventProcess"), "setting": get("eventEnvironment"),
            "older": get("olderNamedAge"), "younger": get("youngerNamedAge")}


def read(path: Path, part: str):
    shapes, units = [], {}
    with zipfile.ZipFile(path) as z, z.open(z.namelist()[0]) as f:
        for _, el in ET.iterparse(f, events=("end",)):
            if el.tag != f"{GML}featureMember":
                continue
            child = el[0]
            if child.tag == f"{GE}MappedFeature":
                spec = child.find(f"{GE}specification").get(f"{XLINK}href", "").lstrip("#")
                shapes.append((child.get(f"{GML}id"), spec, shape(child.find(f"{GE}shape"))))
            elif child.tag == f"{GE}GeologicUnit":
                units[child.get(f"{GML}id")] = unit(child)
            el.clear()
    log.info("%s: %d polygons, %d units", part, len(shapes), len(units))
    missing = {s for _, s, _ in shapes} - set(units)
    if missing:
        raise ValueError(f"{part}: {len(missing)} polygons point to a unit that is not in the file")
    rows = [{"part": part, "feature": fid, "unit": spec, **units[spec]} for fid, spec, _ in shapes]
    return gpd.GeoDataFrame(rows, geometry=[g for _, _, g in shapes], crs="EPSG:4258")


def main() -> None:
    config.setup_logging()
    d = RAW / "italy_geology_100k"
    frames = [read(d / f"Carta_geologica_100k_INSPIRE-GE_{p}.zip", p) for p in PARTS]
    g = gpd.GeoDataFrame(pd.concat(frames, ignore_index=True), crs="EPSG:4258")
    bad = ~g.geometry.is_valid
    if bad.any():
        log.info("repairing %d invalid polygons", int(bad.sum()))
        g.loc[bad, "geometry"] = shapely.make_valid(g.geometry[bad].values)
    INTERIM.mkdir(parents=True, exist_ok=True)
    g.to_parquet(INTERIM / "geology_100k.parquet")
    km2 = g.to_crs("EPSG:3035").area / 1e6
    log.info("%d polygons, %.0f km2", len(g), km2.sum())
    for col in ("lith1", "process", "setting", "older", "younger"):
        t = km2.groupby(g[col]).agg(["size", "sum"]).sort_values("sum", ascending=False)
        print(f"\n{col}: {len(t)} values")
        print(t.round(0).to_string())


if __name__ == "__main__":
    sys.exit(main())
