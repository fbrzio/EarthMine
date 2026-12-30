"""Smoothed pathfinder chemistry from government surface samples, and the sampling pattern itself."""
from __future__ import annotations

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from earthmine import config
from earthmine.preprocessing.units import censor_to_common_level, substitute_half_limit

ELEMENTS = ("as", "sb", "w", "bi")  # gold itself is left out


def samples(area: str = "main") -> gpd.GeoDataFrame:
    src = config.area_dir(config.PROCESSED, area) / "surface_geochemistry.parquet"
    g = gpd.read_parquet(src).to_crs(config.load("pilot.yaml")["region"]["working_crs"])
    return g[g.sampletype.isin(["Outcr", "Regol"])]  # drill samples follow exploration, so they stay out


def pathfinders(d: pd.DataFrame, area: str = "main", censor: str = "half", prefix: str = "geochem") -> pd.DataFrame:
    """Distance-weighted mean of log10 ppm over the 8 nearest samples.

    censor="half": a below-limit value becomes half its own limit (the earlier run).
    censor="common": one censoring level per element, so a poor detection limit cannot look like an anomaly.
    """
    g, out = samples(area), {}
    fix = substitute_half_limit if censor == "half" else censor_to_common_level
    for el in ELEMENTS:
        v = fix(g.rename(columns={f"{el}_ppm": "value", f"{el}_dl_ppm": "detection_limit"}))
        ok = v.notna().to_numpy()
        if ok.sum() < 8:
            out[f"{prefix}_{el}"] = np.full(len(d), np.nan)
            continue
        dist, i = cKDTree(np.c_[g.geometry.x, g.geometry.y][ok]).query(d[["x", "y"]].to_numpy(), k=8, workers=-1)
        w = 1 / (dist + 1000)
        out[f"{prefix}_{el}"] = (np.log10(v.to_numpy()[ok])[i] * w).sum(1) / w.sum(1)
    return pd.DataFrame(out, index=d.index)


def sampling(d: pd.DataFrame, area: str = "main") -> pd.DataFrame:
    """Where samples were taken. A control only: if this alone finds gold, chemistry gains are partly sampling."""
    g = samples(area)
    t, xy = cKDTree(np.c_[g.geometry.x, g.geometry.y]), d[["x", "y"]].to_numpy()
    near = t.query(xy, k=1, workers=-1)[0]
    count = t.query_ball_point(xy, 5000, return_length=True, workers=-1)
    return pd.DataFrame({"sample_dist": near, "samples_5000": count}, index=d.index)
