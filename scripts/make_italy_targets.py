"""Ranked target areas for Italy from the prospectivity table.

For each model area the best 2% of cells are grouped into patches of touching cells. Each patch gets its best
and mean rank, size, centre, region, and how far it is from the nearest known site used as a label. A patch
with no known site within 2 km is called "new ground"; the rest are "near known sites".

Writes outputs/targets/italy_targets.geojson and outputs/targets/italy_targets.csv.
"""
from __future__ import annotations

import json
import logging

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely
from italy_lib import PROCESSED, grid
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

from earthmine import config

log = logging.getLogger("make_italy_targets")
TOP, MIN_CELLS, NEAR_M = 0.02, 2, 2000.0


def patches(p: pd.DataFrame, model: str, g, regions: dict, region_of: pd.Series) -> list[dict]:
    top = p[p["rank"] <= TOP]
    a = np.zeros(g.nrow * g.ncol, bool)
    a[top.index.to_numpy()] = True
    lab, n = ndi.label(a.reshape(g.nrow, g.ncol), structure=np.ones((3, 3)))
    lab = lab.ravel()[top.index.to_numpy()]
    known = p[p.pos == 1]
    tree = cKDTree(known[["x", "y"]].to_numpy()) if len(known) else None
    out = []
    for i, cells in top.groupby(lab):
        if len(cells) < MIN_CELLS:
            continue
        d = tree.query(cells[["x", "y"]].to_numpy())[0].min() if tree is not None else np.inf
        boxes = [shapely.box(x - g.cell / 2, y - g.cell / 2, x + g.cell / 2, y + g.cell / 2)
                 for x, y in zip(cells.x, cells.y, strict=True)]
        best = cells.loc[cells["rank"].idxmin()]
        reg = region_of.reindex(cells.index).mode()
        out.append(dict(
            model=model, patch=int(i), cells=len(cells), area_km2=len(cells) * (g.cell / 1000) ** 2,
            best_score=float(100 * (1 - cells["rank"].min())), mean_score=float(100 * (1 - cells["rank"].mean())),
            score_spread=float(cells.score_spread.mean()), lon=float(best.lon), lat=float(best.lat),
            region=regions.get(str(int(reg.iloc[0])), "") if len(reg) else "",
            nearest_known_site_m=float(d), kind="near known sites" if d <= NEAR_M else "new ground",
            in_test_district=bool(cells.test_district.any()), geometry=shapely.union_all(boxes)))
    return out


def main() -> None:
    config.setup_logging()
    g = grid()
    pred = pd.read_parquet(config.ROOT / "outputs" / "predictions" / "italy_prospectivity_500m.parquet")
    regions = json.loads((PROCESSED / "regions.json").read_text(encoding="utf-8"))
    region_of = pd.read_parquet(PROCESSED / "cells.parquet", columns=["region"]).region
    rows = []
    for model, p in pred.groupby("model"):
        rows += patches(p, model, g, regions, region_of)
    t = gpd.GeoDataFrame(rows, crs=g.crs).sort_values(["model", "best_score", "cells"], ascending=[True, False, False])
    t["rank_in_model"] = t.groupby("model").cumcount() + 1
    d = config.ROOT / "outputs" / "targets"
    d.mkdir(parents=True, exist_ok=True)
    t.to_crs("EPSG:4326").to_file(d / "italy_targets.geojson", driver="GeoJSON")
    t.drop(columns="geometry").round(4).to_csv(d / "italy_targets.csv", index=False)
    summary = t.groupby(["model", "kind"]).agg(patches=("patch", "size"), km2=("area_km2", "sum")).round(1)
    log.info("%d target patches\n%s", len(t), summary.to_string())


if __name__ == "__main__":
    main()
