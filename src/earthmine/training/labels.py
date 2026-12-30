"""Positive labels from gold mines and deposits. All other cells are unlabelled, not negative."""
from __future__ import annotations

import geopandas as gpd
import numpy as np
import pandas as pd
from sklearn.cluster import DBSCAN

from earthmine import config
from earthmine.geospatial.grid import Grid


def gold_sites(crs: str, area: str = "main") -> gpd.GeoDataFrame:
    lab = config.load("pilot.yaml")["labels"]
    s = gpd.read_parquet(config.area_dir(config.PROCESSED, area) / "mineral_deposits.parquet").to_crs(crs)
    s = s[(s.target_commodity == lab["target_commodity"]) & s.site_type.isin(lab["site_types"])].copy()
    s["strict"] = (s.site_type == "Deposit") | s.site_subtype.isin(lab["strict_subtypes"])
    s["system"] = link_systems(np.c_[s.geometry.x, s.geometry.y], lab["system_link_m"])
    return s.reset_index(drop=True)


def link_systems(xy: np.ndarray, link_m: float) -> np.ndarray:
    """Single-linkage groups: sites within link_m of each other share a mineral system."""
    return DBSCAN(eps=link_m, min_samples=1).fit(xy).labels_


def attach(df: pd.DataFrame, g: Grid, area: str = "main") -> pd.DataFrame:
    s = gold_sites(g.crs, area)
    s["cell_id"] = g.index(s.geometry.x, s.geometry.y)
    a = s.groupby("cell_id").agg(n_sites=("system", "size"), y_strict=("strict", "max"),
                                 system=("system", lambda v: v.mode().iloc[0]))
    df = df.merge(a, how="left", left_on="cell_id", right_index=True)
    df["pos"] = df.n_sites.notna().astype("int8")
    df["pos_strict"] = df.y_strict.fillna(False).astype("int8")
    df["system"] = df.system.fillna(-1).astype(int)
    return df.drop(columns=["y_strict", "n_sites"])
