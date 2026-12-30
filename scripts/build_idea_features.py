"""Layers for testing ideas about what limits the score. Exploratory: built after the first results were seen.

crust age         neodymium model age of the deep crust (coarse: samples are tens of km apart)
greenstone depth  base of the greenstone belts in the 3D model, eastern Yilgarn only
system_tonnes     gold in measured resources near each known system. Used to weight labels, never as a feature
"""
import json
import zipfile

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from pyproj import Transformer
from rasterio.transform import rowcol
from scipy.interpolate import griddata
from scipy.spatial import cKDTree

from earthmine import config
from earthmine.features.build import grid_from_config

ND = "Final/Australia_no_S_types.img"
NEAR = 1000  # metres between a resource record and a known gold cell


def find(zf, stem):
    return next(n for n in zipfile.ZipFile(zf).namelist() if n.lower().endswith(f"{stem}.shp".lower()))


def crust_age(x, y, crs):
    with rasterio.open(f"zip://{config.RAW}/nd_model_age/Rec2013_044_Data.zip!{ND}") as r:
        lon, lat = Transformer.from_crs(crs, r.crs, always_xy=True).transform(x, y)
        a = r.read(1)
        i, j = rowcol(r.transform, lon, lat)
        v = a[np.asarray(i, int), np.asarray(j, int)].astype("float32")
    return np.where(v > 0, v, np.nan)


def greenstone_base(x, y, crs):
    z = config.RAW / "ga_gold_targeting/Y4_Gold_Targeting.zip"
    g = gpd.read_file(f"zip://{z}!{find(z, 'greenstone_contours_500m')}").to_crs(crs)
    p = np.vstack([np.asarray(s.coords)[::4] for s in g.geometry])
    q = np.c_[x, y]
    v = griddata(p[:, :2], p[:, 2], q, "linear")
    near = cKDTree(p[:, :2]).query(q)
    v = np.where(np.isfinite(v), v, p[near[1], 2])
    return np.where(near[0] < 30_000, v, np.nan).astype("float32")


def tonnes(t, crs):
    s = pd.DataFrame([f["properties"] for f in json.load(
        open(config.RAW / "ga_deposit_sizes/MineralDepositsSizes.json"))["features"]])
    s = s[s.COMMODITY.str.contains("gold", case=False) & pd.to_numeric(s.ACCURACY_M).le(1000)]
    x, y = Transformer.from_crs(4283, crs, always_xy=True).transform(
        s.LONGITUDE_GDA94.astype(float).to_numpy(), s.LATITUDE_GDA94.astype(float).to_numpy())
    p = t[t.pos == 1]
    d, i = cKDTree(p[["x", "y"]]).query(np.c_[x, y])
    ok = d <= NEAR
    gold = pd.Series(pd.to_numeric(s.RESOURCES_TONNES).to_numpy()[ok])
    m = gold.groupby(p.system.to_numpy()[i[ok]]).sum()
    return t.system.map(m).fillna(0).astype("float32"), len(m)


def main():
    for a in config.areas():
        g = grid_from_config(area=a)
        t = pd.read_parquet(config.area_dir(config.PROCESSED, a) / "area_features_500.parquet",
                            columns=["cell_id", "x", "y", "pos", "system"])
        x, y = t.x.to_numpy(), t.y.to_numpy()
        out = pd.DataFrame({"cell_id": t.cell_id, "crust_age_ga": crust_age(x, y, g.crs),
                            "greenstone_base_m": greenstone_base(x, y, g.crs)})
        out["system_tonnes"], n = tonnes(t, g.crs)
        out.to_parquet(config.area_dir(config.PROCESSED, a) / "idea_features_500.parquet")
        print(a, len(out), out.drop(columns="cell_id").describe().loc[["min", "50%", "max"]].round(2).to_dict("list"),
              "missing", out.isna().mean().round(3).to_dict(), "systems with tonnes", n, flush=True)


if __name__ == "__main__":
    main()
