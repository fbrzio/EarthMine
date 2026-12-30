"""Targeting metrics. Every mineral system counts equally, however many cells it covers."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score


def rank_fraction(score: np.ndarray, seed: int = 0) -> np.ndarray:
    """Share of land ranked at or above each cell (small = best). Ties are broken at random."""
    s = np.nan_to_num(np.asarray(score, float), nan=-np.inf)
    order = np.lexsort((np.random.default_rng(seed).random(len(s)), -s))
    r = np.empty(len(s))
    r[order] = (np.arange(len(s)) + 1) / len(s)
    return r


def tie_bounds(score: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """For each cell: how many cells score strictly higher, and how many share its score (itself included)."""
    s = np.nan_to_num(np.asarray(score, float), nan=-np.inf)
    order = np.argsort(-s, kind="stable")
    v = s[order]
    first = np.r_[True, v[1:] != v[:-1]]
    start = np.flatnonzero(first)
    group = np.cumsum(first) - 1
    size = np.diff(np.r_[start, len(s)])
    above, tied = np.empty(len(s)), np.empty(len(s))
    above[order], tied[order] = start[group], size[group]
    return above, tied


def inside(above: np.ndarray, tied: np.ndarray, area: float, n: int) -> np.ndarray:
    """Chance that a cell is in the top `area` of n cells when ties are broken at random.

    Without ties this is 0 or 1. A score with many ties, such as "in greenstone or not", gets its exact
    expected capture instead of a value that changes with the random seed.
    """
    return np.clip((np.floor(area * n + 1e-9) - above) / tied, 0, 1)


def capture(rank: np.ndarray, pos: np.ndarray, system: np.ndarray, area: float) -> float:
    """Mean over systems of the share of that system's cells inside the top `area` of land."""
    p = pos.astype(bool)
    return float(pd.Series(rank[p] <= area).groupby(system[p]).mean().mean())


def evaluate(score, pos, system, block=None, areas=(0.01, 0.05, 0.10), n_boot: int = 2000, seed: int = 0) -> dict:
    score, pos, system = map(np.asarray, (score, pos, system))
    above, tied = tie_bounds(score)
    p = pos.astype(bool)
    names = [f"capture_{int(a * 100)}" for a in areas]
    hit = pd.DataFrame({n: inside(above[p], tied[p], a, len(score)) for n, a in zip(names, areas, strict=True)})
    sysm = hit.groupby(system[p]).mean()  # one row per system, sorted by system id
    out = {n: float(sysm[n].mean()) for n in names}
    mid = -(above + (tied + 1) / 2)  # tied cells share one rank
    out |= dict(roc_auc=float(roc_auc_score(pos, mid)), pr_auc=float(average_precision_score(pos, mid)),
                prevalence=float(pos.mean()), n_cells=len(pos), n_positive_cells=int(pos.sum()),
                n_systems=len(sysm))
    if block is not None and n_boot:  # resample whole blocks of systems, because neighbours are not independent
        home = pd.Series(np.asarray(block)[p]).groupby(system[p]).first()
        code, labels = pd.factorize(home.to_numpy())
        total = np.zeros((len(labels), len(areas)))
        np.add.at(total, code, sysm.to_numpy(float))
        count = np.bincount(code, minlength=len(labels))
        pick = np.random.default_rng(seed).integers(0, len(labels), (n_boot, len(labels)))
        bs = total[pick].sum(1) / count[pick].sum(1)[:, None]
        for j, n in enumerate(names):
            out[f"{n}_ci"] = [float(v) for v in np.percentile(bs[:, j], [2.5, 97.5])]
    return out
