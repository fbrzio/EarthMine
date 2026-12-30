"""Write the Peru results in the web app's file formats: <data>/regions/peru/.

The app lists every folder under <data>/regions that holds a region.json as an extra country (earthmine.api.regions).
This script only reshapes finished results. It trains nothing and scores nothing.

The app's main score is the geology rule, because it found more of the known gold than the AI model in the test
district. The AI model's ranking is kept as a second map. Ranks are made inside each study area, never across them.
Run after peru_train.py maps.
"""
from __future__ import annotations

import json
import logging

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from peru_build import KIND_OF, norm, number
from peru_train import RULES

from earthmine import config
from earthmine.geospatial.grid import Grid
from earthmine.inference.targets import build_targets, to_feature_collection

log = logging.getLogger("peru_app")
CFG = config.load("peru.yaml")
S = CFG["study"]
HOME = config.DATA_DIR / "regions" / "peru"
VERSION = "peru-geology-rule-2026-12-30"
AREAS = {  # shown in this order; the first one is where the map opens
    "test_ocona": ("Ocoña", "OCO", "test", "Test district, scored once. Use the geology rule here."),
    "pilot": ("Nazca-Chala", "NAZ", "cv", "Pilot area. Neither ranking is clearly better than chance here."),
    "far_pataz": ("Pataz", "PAT", "transfer", "A different kind of gold district. Use the geology rule, with care."),
}
REASONS = {  # rule part -> feature shown, plain label, group
    "in or near a pluton": ("dist_pluton", "Distance to an intrusion (m)", "geology"),
    "near a pluton contact": ("dist_pluton_contact", "Distance to the edge of an intrusion (m)", "geology"),
    "near a fault": ("dist_fault", "Distance to a fault (m)", "structure"),
    "dense fault network": ("fault_density_2500", "Fault density within 2.5 km", "structure"),
    "not under young cover": ("frac_young_cover", "Share of the cell under young cover", "geology"),
    "near a regional fault system": ("dist_regional_fault", "Distance to a regional fault (m)", "structure"),
}
ELEMENTS = ("au", "as", "sb", "ag", "cu", "w", "bi", "te", "hg", "pb", "zn")
PPM = {"au": ("au_ppb", 0.001)}  # element -> (column, factor to ppm); the others are already in ppm
DISCLAIMER = ("Relative ranking for research. Not a probability of discovery, a resource estimate or drilling advice. "
              "Geology and gold sites: INGEMMET. Commercial use and sharing of its data are not cleared.")


def interim(area: str, name: str) -> gpd.GeoDataFrame | None:
    t = gpd.read_parquet(config.INTERIM / "peru" / area / f"{name}.parquet")
    return t if len(t) else None


def stack(name: str) -> gpd.GeoDataFrame:
    """One layer over the three areas. A shape held by two neighbouring area boxes is kept once."""
    t = pd.concat([p for a in AREAS if (p := interim(a, name)) is not None], ignore_index=True)
    return t[~pd.Series(t.geometry.to_wkb()).duplicated().to_numpy()].reset_index(drop=True)


def text(s: pd.Series) -> pd.Series:
    """Names for reading. The server stores some a-acute letters as a non-breaking space."""
    t = s.fillna("").astype(str).str.replace("\xa0", "á", regex=False).str.strip()
    return t.astype(object).where(~t.isin(["", "<Null>"]), None)


def cells(grid: Grid) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Every scored cell on one grid, and the parts of the rule behind each score.

    A part's contribution is its weight times (its value here minus its average in the area), so the parts add up to
    how far the cell's rule score lies above or below the area's average.
    """
    ranks = pd.read_parquet(config.ROOT / "outputs" / "predictions" / "peru_prospectivity_500m.parquet")
    out, why = [], []
    for a in AREAS:
        need = sorted({"cell_id", "x", "y"} | {f for f, _, _ in REASONS.values()})
        f = pd.read_parquet(config.PROCESSED / "peru" / a / "features_500.parquet", columns=need)
        d = ranks[ranks.area == a].merge(f, on="cell_id", validate="1:1")
        if len(d) != len(f):
            raise RuntimeError(f"{a}: the ranks and the features cover different cells")
        d["cell_id"] = grid.index(d.x, d.y)
        out.append(pd.DataFrame({"cell_id": d.cell_id, "x": d.x, "y": d.y, "lon": d.lon, "lat": d.lat,
                                 "score": 1 - d.rule_rank, "ai_score": 1 - d.model_rank, "area": a,
                                 "coverage": d[[f for f, _, _ in REASONS.values()]].notna().mean(axis=1),
                                 "model_version": VERSION}))
        for part, (weight, fn) in RULES.items():
            feature, label, group = REASONS[part]
            v = fn(d).to_numpy(float)
            why.append(pd.DataFrame({"cell_id": d.cell_id, "feature": feature, "label": label, "group": group,
                                     "value": d[feature], "contribution": weight * (v - np.nanmean(v))}))
    c = pd.concat(out, ignore_index=True)
    if c.cell_id.duplicated().any() or (c.cell_id < 0).any():
        raise RuntimeError("the areas overlap or leave the grid")
    w = pd.concat(why, ignore_index=True).sort_values("cell_id", kind="stable").reset_index(drop=True)
    return c.sort_values("cell_id").reset_index(drop=True), w.astype({"value": "float32", "contribution": "float32"})


def raster(grid: Grid, c: pd.DataFrame, column: str, name: str) -> None:
    a = np.full(grid.nrow * grid.ncol, np.nan, "float32")
    a[c.cell_id] = c[column]
    with rasterio.open(HOME / f"{name}_500m.tif", "w", driver="GTiff", height=grid.nrow, width=grid.ncol, count=1,
                       dtype="float32", crs=grid.crs, transform=grid.transform, nodata=np.nan, compress="deflate",
                       tiled=True) as dst:
        dst.write(a.reshape(grid.nrow, grid.ncol), 1)


def gold() -> gpd.GeoDataFrame:
    parts = []
    for a in AREAS:
        s = pd.read_parquet(config.PROCESSED / "peru" / a / "gold_sites.parquet")
        parts.append(gpd.GeoDataFrame(s, geometry=gpd.points_from_xy(s.x, s.y), crs=S["working_crs"]))
    s = pd.concat(parts, ignore_index=True)
    s = s[~s[["source", "site", "x", "y"]].duplicated()].reset_index(drop=True)
    kind = {"deposits": "deposit", "projects": "project", "occurrences": "occurrence"}
    return gpd.GeoDataFrame({
        "site_code": [f"PE-G{i + 1:04d}" for i in range(len(s))],
        "site_title": text(s.site),
        "site_subtype": np.where(s.primary, "vein gold (the target)", "other hard-rock gold"),
        "record_class": s.source.map(kind), "target_commodity": "GOLD"}, geometry=s.geometry).to_crs(4326)


def targets(grid: Grid, c: pd.DataFrame, why: pd.DataFrame, sites: gpd.GeoDataFrame) -> dict:
    """The best 2% of land in each area, ranked inside that area."""
    feats = []
    for a, (_, code, _, _) in AREAS.items():
        d = c[c.area == a]
        t = build_targets(d, grid, evidence=why[why.cell_id.isin(d.cell_id[d.score >= 0.97])], gold=sites)
        t["target_id"] = [f"PE-{code}-{r:03d}" for r in t["rank"]]
        got = to_feature_collection(t)["features"]
        for f in got:
            f["properties"]["data_quality"] = None  # the rule has no measure of its own doubt
        feats += got
        log.info("%s: %d targets", a, len(got))
    feats.sort(key=lambda f: f["properties"]["rank"])
    return {"type": "FeatureCollection", "name": "earthmine_peru_targets", "disclaimer": DISCLAIMER, "features": feats}


def geology() -> None:
    u = stack("lithology")
    kind = u.tipo_unidad.map(norm).map(KIND_OF)
    gpd.GeoDataFrame({"code": text(u.etiqueta), "unitname": text(u.unidad),
                      "lith_class": kind.replace("cover", "cover_other").fillna("cover_other")},
                     geometry=u.geometry).to_parquet(HOME / "geological_units.parquet")
    parts = []
    for name, cls, label in (("faults", "fault", "nombre"), ("regional_faults", "major_fault", "nombre"),
                             ("folds", "fold", "nombre")):
        t = stack(name)
        if "descrip" in t.columns:  # the regional layer also holds arrows drawn beside the faults
            t = t[t.descrip.map(norm) != "flechas"]
        parts.append(gpd.GeoDataFrame({"feature": cls.replace("_", " "), "name": text(t[label]),
                                       "structure_class": cls}, geometry=t.geometry))
    pd.concat(parts, ignore_index=True).to_parquet(HOME / "geological_faults.parquet")


def chemistry() -> None:
    """Government stream-sediment samples. A result below the detection limit has qualifier "<" and no value."""
    t = stack("stream_sediments")
    out = {"sampleid": t.codigo.astype(str), "sampletype": "stream sediment"}
    for el in ELEMENTS:
        col, k = PPM.get(el, (f"{el}_ppm", 1.0))
        if col not in t.columns:
            continue
        text, v = t[col].astype("string").str.strip(), number(t[col]) * k
        if el == "au" and "au_ppm" in t.columns:  # newer surveys give gold in ppm
            other = number(t["au_ppm"])
            text, v = text.where(v.notna(), t["au_ppm"].astype("string").str.strip()), v.fillna(other)
        low = text.str.match(r"^(<|-)", na=False) & v.notna()
        out[f"{el}_ppm"] = v.where(~low)
        out[f"{el}_qualifier"] = np.where(low, "<", np.where(v.notna(), "=", None))
        out[f"{el}_dl_ppm"] = (v * 2).where(low)  # number() returns half the limit
    gpd.GeoDataFrame(out, geometry=t.geometry).to_parquet(HOME / "surface_geochemistry.parquet")


def region(c: pd.DataFrame) -> dict:
    areas = []
    for a, (name, _, stage, note) in AREAS.items():
        r = json.loads((config.REPORTS / f"results_peru_{stage}.json").read_text(encoding="utf-8"))
        table = r["cv"] if stage == "cv" else r["scores"]
        chosen = json.loads((config.REPORTS / "results_peru_cv.json").read_text(encoding="utf-8"))["chosen_model"]
        areas.append({"id": a, "name": name, "note": note, "bbox": CFG["boxes"][a], "known_systems": r["systems"],
                      "cells": int((c.area == a).sum()),
                      "scores": [{"label": label, "top_10": round(table[k]["capture_10"], 4),
                                  "range": [round(v, 4) for v in table[k]["capture_10_ci"]]}
                                 for label, k in (("Geology rule", "geological_rule"),
                                                  ("AI model", f"{chosen}|greenfield"))]})
    return {
        "id": "peru", "name": "Peru", "crs": S["working_crs"], "disclaimer": DISCLAIMER,
        "method": "rule", "method_name": "geology rule", "register": "INGEMMET (Peru's geological survey)",
        "zone_name": "UTM", "zones": {"17": 32717, "18": 32718, "19": 32719},
        "place": "Vein gold: Ocoña, Nazca-Chala and Pataz, Peru",
        "note": "Colours and targets come from a simple geology rule, because it beat the AI model in the test "
                "district. Ranks compare land inside one area only. Land without colour has no detailed "
                "geology map and was not ranked.",
        "areas": areas,
        "rock_classes": ["plutonic", "subvolcanic", "volcanic", "volcanosedimentary", "sedimentary", "metamorphic",
                         "cover_other"],
        "layers": {
            "prospectivity": {
                "title": "Geology rule ranking", "label": "Geology rule rank (0 to 1)",
                "description": "Rank of each 500 m cell inside its own area. 1 is the best land, 0 the worst. "
                               "The ranking to use."},
            "ai_model": {
                "title": "AI model ranking", "label": "AI model rank (0 to 1)",
                "description": "The same ranking from the AI model. It found less of the known gold than the rule "
                               "in the test district. Shown for comparison."}},
    }


def main() -> None:
    config.setup_logging()
    HOME.mkdir(parents=True, exist_ok=True)
    x, y = [], []
    for a in AREAS:
        w, s, e, n = CFG["boxes"][a]
        p = CFG["box_pad_deg"]
        g = Grid.from_bbox((w - p, s - p, e + p, n + p), S["working_crs"], S["cell_m"], S["fine_m"])
        x += [g.x0, g.x0 + g.ncol * g.cell]
        y += [g.y1, g.y1 - g.nrow * g.cell]
    grid = Grid(min(x), max(y), S["cell_m"], S["fine_m"], int((max(y) - min(y)) / S["cell_m"]),
                int((max(x) - min(x)) / S["cell_m"]), S["working_crs"])
    c, why = cells(grid)
    c.drop(columns="area").to_parquet(HOME / "prospectivity_500m.parquet", index=False)
    why.to_parquet(HOME / "evidence_500m.parquet", index=False, row_group_size=60_000)
    raster(grid, c, "score", "prospectivity")
    raster(grid, c, "ai_score", "ai_model")
    sites = gold()
    sites.to_parquet(HOME / "mineral_deposits.parquet")
    (HOME / "targets.geojson").write_text(json.dumps(targets(grid, c, why, sites), allow_nan=False) + "\n",
                                          encoding="utf-8")
    geology()
    chemistry()
    (HOME / "region.json").write_text(json.dumps(region(c), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    log.info("%d cells, %d gold sites, %s", len(c), len(sites), HOME)


if __name__ == "__main__":
    main()
