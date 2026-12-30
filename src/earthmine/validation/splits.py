"""Buffered spatial splits. A mineral system is never divided between folds or districts."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree


def far_from(xy: np.ndarray, others: np.ndarray, buffer_m: float) -> np.ndarray:
    """True where a point is more than buffer_m from every point in others."""
    if not len(others):
        return np.ones(len(xy), bool)
    d, _ = cKDTree(others).query(xy, workers=-1)
    return d > buffer_m


def assign_test_district(df: pd.DataFrame, bbox) -> pd.Series:
    w, s, e, n = bbox
    inside = df.lon.between(w, e) & df.lat.between(s, n)
    touching = set(df.system[inside & (df.system >= 0)])
    return inside | df.system.isin(touching)


def assign_folds(df: pd.DataFrame, block_m: float, folds: int, seed: int) -> pd.Series:
    """Blocks go to folds so each fold holds a similar number of systems; systems follow their centre."""
    bx, by = np.floor(df.x / block_m).astype(int), np.floor(df.y / block_m).astype(int)
    block = pd.Series(list(zip(bx, by, strict=True)), index=df.index)
    p = df[df.system >= 0]
    centre = p.groupby("system")[["x", "y"]].mean()
    centre_block = pd.Series(list(zip(np.floor(centre.x / block_m).astype(int),
                                      np.floor(centre.y / block_m).astype(int), strict=True)), index=centre.index)
    count = centre_block.value_counts()
    rng = np.random.default_rng(seed)
    blocks = sorted(set(block) | set(centre_block))
    blocks = [blocks[i] for i in rng.permutation(len(blocks))]
    blocks.sort(key=lambda b: -count.get(b, 0))  # stable: ties stay shuffled
    load, size, fold = np.zeros(folds), np.zeros(folds), {}
    for b in blocks:
        k = min(range(folds), key=lambda i: (load[i], size[i]))
        fold[b] = k
        load[k] += count.get(b, 0)
        size[k] += 1
    out = block.map(fold)
    sysfold = centre_block.map(fold)
    m = df.system >= 0
    out[m] = df.system[m].map(sysfold)
    return out.astype(int)


def iter_folds(df: pd.DataFrame, fold: pd.Series, buffer_m: float):
    xy = df[["x", "y"]].to_numpy()
    for k in sorted(fold.unique()):
        te = (fold == k).to_numpy()
        tr = ~te & far_from(xy, xy[te], buffer_m)
        yield k, np.flatnonzero(tr), np.flatnonzero(te)
