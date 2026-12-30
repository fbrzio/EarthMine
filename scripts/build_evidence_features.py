"""Cell features from company drilling and surface assays (WAMEX flat tables), for the "all evidence" model only.

These features follow past exploration: where companies drilled and sampled, and what they found. They must
never enter the greenfield model. Six groups, so each kind of evidence can be tested on its own:

  wamex_drill_pattern    where holes are, how deep (no assay values)
  wamex_drill_gold       gold assays in drillholes
  wamex_drill_chem       pathfinder and base-metal assays in drillholes (no gold)
  wamex_surface_pattern  where surface samples are (no assay values)
  wamex_surface_gold     gold in surface samples
  wamex_surface_chem     pathfinder and base-metal assays in surface samples (no gold)

Usage: build_evidence_features.py
Reads <interim>/wamex/{drill_holes,surface_samples}.parquet (ingest_wamex_tables.py tables).
Writes <processed>/<area>/evidence_features_500.parquet and data/metadata/evidence_features_500_groups.json.
"""
import json
import logging

import numpy as np
import pandas as pd
from pyproj import Transformer
from scipy import ndimage

from earthmine import config
from earthmine.features.build import union_grid

log = logging.getLogger("evidence")
HOME = config.INTERIM / "wamex"
PATHFINDERS = ("as", "sb", "w", "bi", "te", "ag", "cu", "pb", "zn", "mo")
FLOOR_QUANTILE = 0.30  # one censoring level per element: values below it, and below-limit results, all count as it
HIT_PPM = 0.5  # a drillhole "hit": its best interval carries at least this much gold
FAR_M = 20_000.0


class Lattice:
    """Points dropped onto the shared 500 m grid, and sums, peaks and means over square windows of cells."""

    def __init__(self):
        self.g = union_grid()
        self.shape = (self.g.nrow, self.g.ncol)
        self.to_xy = Transformer.from_crs("EPSG:4326", self.g.crs, always_xy=True)

    def place(self, lon, lat):
        x, y = self.to_xy.transform(np.asarray(lon), np.asarray(lat))
        col, row = np.floor((x - self.g.x0) / self.g.cell), np.floor((self.g.y1 - y) / self.g.cell)
        ok = (col >= 0) & (col < self.g.ncol) & (row >= 0) & (row < self.g.nrow)
        return ok, (row[ok].astype(int) * self.g.ncol + col[ok].astype(int))

    def total(self, i, v=None):
        # float64 on purpose: the window filters keep the type they are given, and whole numbers would round to 0
        return np.bincount(i, weights=v, minlength=self.shape[0] * self.shape[1]).reshape(self.shape).astype(float)

    def peak(self, i, v):
        a = np.full(self.shape[0] * self.shape[1], -np.inf)
        np.maximum.at(a, i, v)
        return a.reshape(self.shape)

    @staticmethod
    def window_sum(a, size):
        return ndimage.uniform_filter(a, size, mode="constant") * size * size

    @staticmethod
    def window_peak(a, size):
        p = ndimage.maximum_filter(a, size, mode="constant", cval=-np.inf)
        return np.where(np.isfinite(p), p, np.nan)

    def window_mean(self, i, v, size, least=1):
        n = self.window_sum(self.total(i), size)
        with np.errstate(invalid="ignore", divide="ignore"):
            return np.where(n > least - 0.5, self.window_sum(self.total(i, v), size) / n, np.nan)

    def distance(self, i):
        d = ndimage.distance_transform_edt(self.total(i) == 0) * self.g.cell
        return np.minimum(d, FAR_M)

    def at(self, x, y):
        col = np.floor((x - self.g.x0) / self.g.cell).astype(int)
        row = np.floor((self.g.y1 - y) / self.g.cell).astype(int)
        return row, col


def gold_in_ppb(report: pd.Series, gold: pd.Series, least: int = 10) -> np.ndarray:
    """Rows from reports that give gold in parts per billion under a parts-per-million heading.

    Such a report shows itself by whole numbers: at least half of its positive gold values are whole numbers of
    1 or more, and its middle value is 1 or more. True ppm assays are decimals (0.02, 1.37). About 1% of rows.
    """
    v = gold.to_numpy(float)
    pos = v > 0
    t = pd.DataFrame({"r": report.to_numpy()[pos], "v": v[pos]})
    t["whole"] = (t.v >= 1) & (np.abs(t.v - t.v.round()) < 1e-6)
    g = t.groupby("r").agg(n=("v", "size"), mid=("v", "median"), whole=("whole", "mean"))
    bad = g.index[(g.n >= least) & (g.whole > 0.5) & (g.mid >= 1)]
    return report.isin(bad).to_numpy()


def floor_of(v: np.ndarray) -> float:
    """The common censoring level: a low quantile of the values that were actually measured."""
    return float(np.quantile(v[v > 0], FLOOR_QUANTILE))


def logs(v: np.ndarray, floor: float) -> np.ndarray:
    return np.log10(np.maximum(v, floor))


def drilling(L: Lattice, h: pd.DataFrame, floors: dict):
    ok, i = L.place(h.lon, h.lat)
    h = h[ok].reset_index(drop=True)
    ppb = gold_in_ppb(h.a_number, h.au_max.where(h.au_n > 0))
    h.loc[ppb, ["au_max", "au_gram_m"]] /= 1000
    floors["drillholes with gold rescaled from ppb"] = int(ppb.sum())
    h["max_depth"] = h.max_depth.where(h.max_depth.between(0, 3000))  # 9999 is a code for "not recorded"
    h["assayed_m"] = np.minimum(h.assayed_m.fillna(0), h.max_depth.fillna(3000))
    f, groups = {}, {}

    def add(name, a, group):
        f[name], groups[name] = a, group

    add("dh_dist", L.distance(i), "wamex_drill_pattern")
    add("dh_n_1500", np.log1p(L.window_sum(L.total(i), 3)), "wamex_drill_pattern")
    add("dh_n_5500", np.log1p(L.window_sum(L.total(i), 11)), "wamex_drill_pattern")
    depth = L.window_peak(L.peak(i, h.max_depth.fillna(0).to_numpy()), 3)
    add("dh_depth_1500", np.nan_to_num(depth), "wamex_drill_pattern")
    metres = L.total(i, h.assayed_m.fillna(0).to_numpy())
    add("dh_metres_2500", np.log1p(L.window_sum(metres, 5)), "wamex_drill_pattern")

    au = h.au_n.to_numpy() > 0
    floors["drill au"] = floor_of(h.au_max.to_numpy()[au])
    ia, la = i[au], logs(h.au_max.to_numpy()[au], floors["drill au"])
    best = L.peak(ia, la)
    add("dh_au_max_500", L.window_peak(best, 1), "wamex_drill_gold")
    add("dh_au_max_1500", L.window_peak(best, 3), "wamex_drill_gold")
    add("dh_au_max_5500", L.window_peak(best, 11), "wamex_drill_gold")
    add("dh_au_mean_2500", L.window_mean(ia, la, 5), "wamex_drill_gold")
    add("dh_au_hit_2500", L.window_mean(ia, (h.au_max.to_numpy()[au] >= HIT_PPM).astype(float), 5), "wamex_drill_gold")
    gm = L.window_sum(L.total(ia, h.au_gram_m.fillna(0).clip(0, 1e5).to_numpy()[au]), 3)
    add("dh_au_gram_m_1500", np.where(L.window_sum(L.total(ia), 3) > 0.5, np.log10(1 + gm), np.nan), "wamex_drill_gold")

    for el in PATHFINDERS:
        has = h[f"{el}_n"].to_numpy() > 0
        if has.sum() < 100:
            log.warning("drilling: only %d holes with %s, left out", has.sum(), el)
            continue
        floors[f"drill {el}"] = floor_of(h[f"{el}_max"].to_numpy()[has])
        v = logs(h[f"{el}_max"].to_numpy()[has], floors[f"drill {el}"])
        add(f"dh_{el}_mean_2500", L.window_mean(i[has], v, 5), "wamex_drill_chem")
        add(f"dh_{el}_max_2500", L.window_peak(L.peak(i[has], v), 5), "wamex_drill_chem")
    return f, groups, len(h)


def surface(L: Lattice, s: pd.DataFrame, floors: dict):
    ok, i = L.place(s.lon, s.lat)
    s = s[ok].reset_index(drop=True)
    ppb = gold_in_ppb(s.a_number, s.au)
    s.loc[ppb, "au"] /= 1000
    floors["surface samples with gold rescaled from ppb"] = int(ppb.sum())
    f, groups = {}, {}

    def add(name, a, group):
        f[name], groups[name] = a, group

    add("ss_dist", L.distance(i), "wamex_surface_pattern")
    add("ss_n_2500", np.log1p(L.window_sum(L.total(i), 5)), "wamex_surface_pattern")
    add("ss_n_5500", np.log1p(L.window_sum(L.total(i), 11)), "wamex_surface_pattern")
    for el in ("au", *PATHFINDERS):
        has = s[el].notna().to_numpy()
        if has.sum() < 100:
            log.warning("surface: only %d samples with %s, left out", has.sum(), el)
            continue
        floors[f"surface {el}"] = floor_of(s[el].to_numpy()[has])
        v = logs(s[el].to_numpy()[has], floors[f"surface {el}"])
        group = "wamex_surface_gold" if el == "au" else "wamex_surface_chem"
        add(f"ss_{el}_mean_2500", L.window_mean(i[has], v, 5), group)
        add(f"ss_{el}_mean_5500", L.window_mean(i[has], v, 11, least=3), group)
        if el == "au":
            add("ss_au_max_1500", L.window_peak(L.peak(i[has], v), 3), group)
    return f, groups, len(s)


if __name__ == "__main__":
    config.setup_logging()
    L, floors = Lattice(), {}
    fd, gd, nh = drilling(L, pd.read_parquet(HOME / "drill_holes.parquet"), floors)
    fs, gs, ns = surface(L, pd.read_parquet(HOME / "surface_samples.parquet"), floors)
    f, groups = fd | fs, gd | gs
    log.info("%d drillholes and %d surface samples on the grid, %d features", nh, ns, len(f))
    report = {"drillholes": nh, "surface_samples": ns, "floors_ppm": {k: round(v, 5) for k, v in floors.items()},
              "note": "floors_ppm also holds the two counts of rows whose gold was rescaled from ppb",
              "areas": {}}
    for a in config.areas():
        home = config.area_dir(config.PROCESSED, a)
        d = pd.read_parquet(home / "area_features_500.parquet", columns=["cell_id", "x", "y"])
        row, col = L.at(d.x.to_numpy(), d.y.to_numpy())
        out = pd.DataFrame({"cell_id": d.cell_id.to_numpy()} | {n: v[row, col].astype("float32") for n, v in f.items()})
        out.to_parquet(home / "evidence_features_500.parquet")
        have = {n: round(float(out[n].notna().mean()), 3) for n in ("dh_au_max_5500", "dh_as_mean_2500",
                                                                    "ss_au_mean_5500", "ss_as_mean_5500") if n in out}
        report["areas"][a] = {"cells": len(out), "share_with_value": have,
                              "cells_within_1km_of_a_hole": round(float((out.dh_dist <= 1000).mean()), 3)}
        log.info("%s: %d cells, share with a value %s", a, len(out), have)
    (config.METADATA / "evidence_features_500_groups.json").write_text(json.dumps(groups, indent=1) + "\n",
                                                                       encoding="utf-8")
    (config.REPORTS / "evidence_features.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
