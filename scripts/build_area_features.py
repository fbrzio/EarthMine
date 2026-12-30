"""Features for the more-data experiment: build_area_features.py [area ...]   (default: every area)"""
import json
import sys

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from earthmine import config
from earthmine.features import geochem
from earthmine.features.build import build, grid_from_config
from earthmine.training.labels import attach, gold_sites


def label_quality(df, g, area):
    """Which positive cells hold an undeveloped deposit with no mine within 1 km."""
    s = gold_sites(g.crs, area)
    xy, mine = np.c_[s.geometry.x, s.geometry.y], (s.site_type == "Mine").to_numpy()
    far = ~mine & (cKDTree(xy[mine]).query(xy)[0] > 1000)
    return df.cell_id.isin(set(g.index(xy[far, 0], xy[far, 1]))).astype("int8")


def run(area):
    g = grid_from_config(area=area)
    core = () if area == "main" else ("geology", "structure", "geophysics")
    df, groups = build(area=area, steps=(*core, "extra_geology", "extra_geophysics"))
    df = attach(df, g, area)
    df["undeveloped"] = label_quality(df, g, area)
    geo = geochem.pathfinders(df, area)  # as the earlier run built it
    fixed = geochem.pathfinders(df, area, censor="common", prefix="chem")
    where = geochem.sampling(df, area)
    groups |= {c: "geochemistry" for c in geo} | {c: "geochemistry_fixed" for c in fixed}
    groups |= {c: "sample_density" for c in where}
    df = pd.concat([df, geo, fixed, where], axis=1)
    out = config.area_dir(config.PROCESSED, area) / "area_features_500.parquet"
    df.to_parquet(out)
    n, nu = df[df.system >= 0].system.nunique(), int(df[df.undeveloped == 1].system.nunique())
    miss = {c: round(float(df[c].isna().mean()), 3) for c in groups if df[c].isna().mean() > 0.005}
    print(area, df.shape, "systems", n, "undeveloped", nu, "missing", miss, flush=True)
    return dict(cells=len(df), systems=n, undeveloped=nu, groups=groups)


if __name__ == "__main__":
    config.setup_logging()
    for a in sys.argv[1:] or config.areas():
        (config.METADATA / f"area_{a}.json").write_text(json.dumps(run(a), indent=1) + "\n", encoding="utf-8")
