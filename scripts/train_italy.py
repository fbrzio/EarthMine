"""Italy gold models: one per deposit type and region, scored with spatial validation, then mapped.

Usage: train_italy.py [model ...]        (default: every model in configs/italy.yaml)
       train_italy.py part <model>        one model only, saved apart, so areas can run at the same time
       train_italy.py merge               put the saved parts together: report, prediction table and map

For each model area:
  1. cells of the national 500 m grid inside the area's box and inside Italy;
  2. gold labels from the open registers, rows within 1 km merged into one system;
  3. the unseen test district is set aside;
  4. on the rest, 20 km blocks in 5 folds with a 5 km buffer compare a fixed geology rule with three learners,
     each on three sets of inputs: the national 1:1,000,000 map; with the 1:100,000 map, its faults and the
     Pan-Alpine gravity grid added; and with every other map added (Sardinia 1:25,000, Tuscany 1:10,000,
     1:500,000 map, bedding);
  5. a scrambled-label control shows what chance looks like;
  6. the learner and input set with the best cross-validated mean rank is fitted once and scored once on the
     test district;
  7. it is then fitted on every label and used for the map;
  8. a separate "all evidence" model also gets non-gold showings, mines and drill collars. It answers "where near
     known mineralisation", not "where is new ground", and is reported and saved apart.
Scores are "share of the area's land ranked above this cell", so they are only comparable inside one area.

Writes outputs/reports/results_italy.json, outputs/predictions/italy_prospectivity_500m.parquet and
outputs/maps/italy_prospectivity.tif (+ .png).
"""
from __future__ import annotations

import json
import logging
import sys

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from italy_lib import PROCESSED, grid
from scipy import stats

from earthmine import config
from earthmine.training.labels import link_systems
from earthmine.training.models import PUBagger
from earthmine.validation.metrics import evaluate, rank_fraction
from earthmine.validation.splits import assign_folds, assign_test_district, far_from, iter_folds

log = logging.getLogger("train_italy")
BASE = ("terrain", "geo", "struct", "tect", "spring", "mag")
SETS = {"1:1M map": BASE, "1:1M + 1:100k maps + gravity": (*BASE, "g100", "s100", "grav"),
        "all maps": (*BASE, "g100", "s100", "grav", "reg", "n500", "bed")}
EVIDENCE = (*SETS["all maps"], "ev")
# Columns that would repeat the labels: the Tuscan labels are themselves antimony mines.
CIRCULAR = {"tuscany_antimony": ("ev_dist_antimony", "ev_count_antimony_5000", "ev_dist_mineral_showing",
                                 "ev_count_mineral_showing_5000", "ev_dist_alteration_zone",
                                 "ev_count_alteration_zone_5000")}
LEARNERS = {
    "logistic regression": ("logistic_regression", {}),
    "random forest": ("random_forest", dict(min_samples_leaf=5, max_features=0.35)),
    "boosted trees (depth 2)": ("xgboost", dict(max_depth=2, learning_rate=0.05, n_estimators=200,
                                                 min_child_weight=2)),
}
BAGS, RATIO = 20, 40


def near(d: pd.Series, metres: float) -> np.ndarray:
    return np.exp(-d.to_numpy(float) / metres)


# One simple rule per deposit type. Weights come from the published controls in the design note and were fixed
# before any score was computed. They are not tuned.
RULES = {
    "alps_orogenic": lambda d: (
        0.35 * (d.geo_frac_high_grade_metamorphic + d.geo_frac_low_grade_metamorphic).to_numpy(float)
        + 0.25 * near(d.struct_dist_fault, 2000) + 0.15 * (d.struct_trend_nw_5000 / 0.05).clip(0, 1).to_numpy(float)
        + 0.15 * near(d.struct_dist_tectonic_border, 3000) + 0.10 * near(d.geo_dist_ophiolite_basin, 5000)),
    "sardinia_epithermal": lambda d: (
        0.50 * (d.geo_frac_intermediate_volcanic + d.geo_frac_felsic_volcanic).to_numpy(float)
        + 0.20 * d.geo_cycle_young_volcanic.to_numpy(float) + 0.20 * near(d.struct_dist_fault, 2000)
        + 0.10 * near(d.geo_dist_contact, 1000)),
    "sardinia_variscan": lambda d: (
        0.40 * d.geo_frac_low_grade_metamorphic.to_numpy(float) + 0.10 * d.geo_cycle_hercynian.to_numpy(float)
        + 0.25 * near(d.struct_dist_fault, 2000) + 0.15 * near(d.geo_dist_contact, 1000)
        + 0.10 * (1 - near(d.geo_dist_felsic_intrusive, 3000))),
    "tuscany_antimony": lambda d: (
        0.30 * d.geo_frac_carbonate.to_numpy(float) + 0.30 * near(d.struct_dist_normal, 2000)
        + 0.20 * near(d.spring_dist, 10000) + 0.20 * near(d.geo_dist_felsic_intrusive, 10000)),
}


def cells_in(box, min_land: float, region: str | None = None) -> pd.DataFrame:
    """Model land inside the box; `region` limits it further to one administrative region."""
    c = pd.read_parquet(PROCESSED / "cells.parquet")
    if region:
        names = json.loads((PROCESSED / "regions.json").read_text(encoding="utf-8"))
        ids = [int(k) for k, name in names.items() if name == region]
        if not ids:
            raise ValueError(f"region {region!r} is not in regions.json")
        c = c[c.region.isin(ids)]
    w, s, e, n = box
    c = c[c.lon.between(w, e) & c.lat.between(s, n) & (c.italy_fraction >= min_land)]
    for part in ("terrain", "geology", "magnetics", "geology100k", "gravity", "sardinia25k", "tuscany10k", "national2",
                 "evidence"):
        f = pd.read_parquet(PROCESSED / f"features_{part}.parquet")
        f = f[f.index.isin(c.index)]
        if len(f):  # a regional map is only joined in its own region
            c = c.join(f.drop(columns=["land_fraction", "italy_fraction", "g100_mapped"], errors="ignore"), how="left")
    return c


def features_of(df: pd.DataFrame, groups: tuple[str, ...]) -> list[str]:
    """Columns of the wanted groups that vary and have a value on at least half of the area's cells
    (the gravity grid, for one, stops at 41 N and covers only a strip of Sardinia)."""
    return [c for c in df.columns if c.split("_")[0] in groups and df[c].nunique(dropna=True) > 1
            and df[c].notna().mean() >= 0.5]


def attach(df: pd.DataFrame, model: str, link_m: float) -> tuple[pd.DataFrame, dict]:
    g = grid()
    s = gpd.read_parquet(PROCESSED / "gold_sites.parquet")
    s = s[s.model == model].to_crs(g.crs)
    s["cell"] = g.index(s.geometry.x, s.geometry.y)
    s["system"] = link_systems(np.c_[s.geometry.x, s.geometry.y], link_m)
    inside = s[s.cell.isin(df.index)]
    df = df.copy()
    df["pos"], df["system"] = 0, -1
    first = inside.groupby("cell").system.min()
    df.loc[first.index, "pos"] = 1
    df.loc[first.index, "system"] = first.to_numpy()
    info = dict(register_rows=len(s), rows_on_model_land=len(inside), systems=int(first.nunique()),
                positive_cells=int(df.pos.sum()), kinds=inside.kind.value_counts().to_dict())
    return df, info


def fit(df: pd.DataFrame, feats: list[str], learner: str, seed: int) -> PUBagger:
    kind, params = LEARNERS[learner]
    return PUBagger(kind, params, bags=BAGS, ratio=RATIO, seed=seed).fit(
        df[feats], df.pos.to_numpy(), df.system.to_numpy())


def best_first(score: np.ndarray, seed: int = 0) -> np.ndarray:
    """1 = best cell, 0 = worst, by rank, so folds fitted separately can be pooled."""
    return 1 - rank_fraction(score, seed)


def cross_validate(df: pd.DataFrame, feats: list[str], name: str, model: str, v: dict, fold: pd.Series,
                   seed: int) -> np.ndarray:
    out = np.full(len(df), np.nan)
    for _, tr, te in iter_folds(df, fold, v["buffer_m"]):
        if name == "geology rule":
            raw = RULES[model](df.iloc[te])
        else:
            raw = fit(df.iloc[tr], feats, name, seed).predict(df.iloc[te][feats])
        out[te] = best_first(raw, seed)
    return out


def summary(score: np.ndarray, df: pd.DataFrame, block=None) -> dict:
    """Capture of systems in the best 1, 5 and 10% of land, hits, mean rank, and ranges."""
    pos, system = df.pos.to_numpy(), df.system.to_numpy()
    e = evaluate(score, pos, system, block)
    rank = rank_fraction(score)
    best = pd.Series(rank[pos == 1]).groupby(system[pos == 1]).min()
    hits, n = int((best <= 0.10).sum()), len(best)
    lo, hi = (stats.beta.ppf(0.025, hits, n - hits + 1) if hits else 0.0,
              stats.beta.ppf(0.975, hits + 1, n - hits) if hits < n else 1.0)
    out = {k: e[k] for k in e if k.startswith("capture")}
    out |= dict(systems=n, systems_in_best_10pct=hits, exact_range_10pct=[float(lo), float(hi)],
                mean_rank_of_systems=float(best.mean()), median_rank_of_systems=float(best.median()),
                cells=len(df))
    return out


def scrambled(df: pd.DataFrame, feats: list[str], model: str, v: dict, fold: pd.Series, repeats: int = 5) -> dict:
    """The same test with the gold labels moved to random cells. Should score about 10%."""
    n = int(df.system[df.pos == 1].nunique())
    got = []
    for r in range(repeats):
        fake = df.copy()
        fake["pos"], fake["system"] = 0, -1
        pick = np.random.default_rng(1000 + r).choice(len(fake), n, replace=False)
        fake.iloc[pick, fake.columns.get_loc("pos")] = 1
        fake.iloc[pick, fake.columns.get_loc("system")] = np.arange(n)
        f = assign_folds(fake, v["block_m"], v["folds"], v["seed"])
        s = cross_validate(fake, feats, "logistic regression", model, v, f, v["seed"] + r)
        got.append(summary(s, fake)["capture_10"])
    return dict(capture_10_mean=float(np.mean(got)), runs=[float(x) for x in got])


def run(model: str, cfg: dict, v: dict, checks: dict) -> tuple[dict, pd.DataFrame]:
    df, info = attach(cells_in(cfg["box"], v["min_land_fraction"], cfg.get("region")), model, v["system_link_m"])
    sets = {k: features_of(df, groups) for k, groups in SETS.items()}
    xy = df[["x", "y"]].to_numpy()
    test = assign_test_district(df, cfg["test_box"]).to_numpy()
    dev_mask = ~test & far_from(xy, xy[test], v["buffer_m"])
    dev, held = df[dev_mask], df[test]
    res = dict(title=cfg["title"], label_kind=cfg["labels"], cells=len(df),
               features={k: len(f) for k, f in sets.items()}, labels=info,
               development=dict(cells=len(dev), systems=int(dev.system[dev.pos == 1].nunique())),
               test_district=dict(box=cfg["test_box"], cells=len(held),
                                  systems=int(held.system[held.pos == 1].nunique())))
    log.info("%s: %d cells, %s features, %d systems (%d development, %d test)", model, len(df),
             " / ".join(str(len(f)) for f in sets.values()), info["systems"], res["development"]["systems"],
             res["test_district"]["systems"])

    fold = assign_folds(dev, v["block_m"], v["folds"], v["seed"])
    block = pd.Series(list(zip(np.floor(dev.x / v["block_m"]).astype(int),
                               np.floor(dev.y / v["block_m"]).astype(int), strict=True)), index=dev.index)
    cv = {"geology rule": summary(cross_validate(dev, [], "geology rule", model, v, fold, v["seed"]), dev,
                                  block.to_numpy())}
    options = {f"{name} | {k}": (name, k) for k in sets for name in LEARNERS}
    for label, (name, k) in options.items():
        cv[label] = summary(cross_validate(dev, sets[k], name, model, v, fold, v["seed"]), dev, block.to_numpy())
    for label, c in cv.items():
        log.info("  cross-validation %-46s best 10%%: %4.1f%%  hits %d of %d  mean rank %.3f", label,
                 100 * c["capture_10"], c["systems_in_best_10pct"], c["systems"], c["mean_rank_of_systems"])
    res["cross_validation"] = cv
    label = min(options, key=lambda k: cv[k]["mean_rank_of_systems"])
    chosen, chosen_set = options[label]
    feats = sets[chosen_set]
    res["chosen_learner"], res["chosen_inputs"] = chosen, chosen_set
    res["scrambled_control"] = scrambled(dev, feats, model, v, fold)
    log.info("  chosen: %s; scrambled-label control %.1f%%", label, 100 * res["scrambled_control"]["capture_10_mean"])

    # the one look at the unseen district: ranks are taken among the district's own cells
    m = fit(dev, feats, chosen, v["seed"])
    res["test"] = {"geology rule": summary(RULES[model](held), held), label: summary(m.predict(held[feats]), held)}
    whole = pd.Series(rank_fraction(m.predict(df[feats])), index=df.index)
    best = whole[held.index][held.pos == 1].groupby(held.system[held.pos == 1]).min()
    res["test"]["rank_in_whole_area"] = dict(mean=float(best.mean()), systems_in_best_10pct=int((best <= 0.1).sum()),
                                             systems=len(best))
    for k in ("geology rule", label):
        t = res["test"][k]
        log.info("  TEST %-46s hits %d of %d in the best 10%% of the district, mean rank %.3f", k,
                 t["systems_in_best_10pct"], t["systems"], t["mean_rank_of_systems"])

    # the separate all-evidence model: same folds, same learners, same single test
    ev_feats = [c for c in features_of(df, EVIDENCE) if c not in CIRCULAR.get(model, ())]
    ev = {n: summary(cross_validate(dev, ev_feats, n, model, v, fold, v["seed"]), dev, block.to_numpy())
          for n in LEARNERS}
    ev_name = min(ev, key=lambda k: ev[k]["mean_rank_of_systems"])
    ev_test = summary(fit(dev, ev_feats, ev_name, v["seed"]).predict(held[ev_feats]), held)
    res["all_evidence"] = dict(features=len(ev_feats), cross_validation=ev, chosen_learner=ev_name, test=ev_test)
    for n, c in ev.items():
        log.info("  ALL EVIDENCE %-46s best 10%%: %4.1f%%  hits %d of %d  mean rank %.3f", n, 100 * c["capture_10"],
                 c["systems_in_best_10pct"], c["systems"], c["mean_rank_of_systems"])
    log.info("  ALL EVIDENCE TEST %s hits %d of %d, mean rank %.3f", ev_name, ev_test["systems_in_best_10pct"],
             ev_test["systems"], ev_test["mean_rank_of_systems"])

    # the map: every label is used
    final = fit(df, feats, chosen, v["seed"])
    bags = final.predict_bags(df[feats])
    out = df[["x", "y", "lon", "lat", "pos", "system"]].copy()
    out["model"], out["score"], out["score_spread"] = model, bags.mean(0), bags.std(0)
    out["rank"] = rank_fraction(out.score.to_numpy())
    out["test_district"] = test
    out["rank_all_evidence"] = rank_fraction(fit(df, ev_feats, ev_name, v["seed"]).predict(df[ev_feats]))
    for name, c in checks.items():  # a neighbouring area with a few known sites, scored with this model
        if c["model"] != model:
            continue
        other, oinfo = attach(cells_in(c["box"], v["min_land_fraction"]), name, v["system_link_m"])
        res.setdefault("transfer_checks", {})[name] = summary(final.predict(other.reindex(columns=df.columns)[feats]),
                                                              other) | dict(labels=oinfo)
    return res, out


def write_map(pred: pd.DataFrame) -> None:
    """One national raster: 100 = best ground of its area, 0 = worst, empty where no model applies."""
    g = grid()
    a = np.full(g.nrow * g.ncol, np.nan, "float32")
    best = (100 * (1 - pred["rank"])).groupby(pred.index).max()  # two Sardinian models overlap: keep the higher
    a[best.index.to_numpy()] = best.to_numpy()
    a = a.reshape(g.nrow, g.ncol)
    config.MAPS.mkdir(parents=True, exist_ok=True)
    with rasterio.open(config.MAPS / "italy_prospectivity.tif", "w", driver="GTiff", height=g.nrow, width=g.ncol,
                       count=1, dtype="float32", crs=g.crs, transform=g.transform, nodata=np.nan,
                       compress="deflate") as d:
        d.write(a, 1)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    land = pd.read_parquet(PROCESSED / "cells.parquet", columns=["italy_fraction"])
    base = np.zeros(g.nrow * g.ncol, bool)
    base[land.index[land.italy_fraction >= 0.5].to_numpy()] = True
    fig, ax = plt.subplots(figsize=(9, 10.5), dpi=150)
    ext = (g.x0, g.x0 + g.ncol * g.cell, g.y1 - g.nrow * g.cell, g.y1)
    ax.imshow(np.where(base.reshape(g.nrow, g.ncol), 0.85, np.nan), cmap="gray", vmin=0, vmax=1, extent=ext)
    im = ax.imshow(a, cmap="inferno", vmin=0, vmax=100, extent=ext)
    p = pred[pred.pos == 1]
    ax.scatter(p.x, p.y, s=5, c="cyan", edgecolors="none", label="known sites used as labels")
    rows = np.flatnonzero(base.reshape(g.nrow, g.ncol).any(1))
    cols = np.flatnonzero(base.reshape(g.nrow, g.ncol).any(0))
    ax.set_xlim(g.x0 + cols[0] * g.cell, g.x0 + (cols[-1] + 1) * g.cell)
    ax.set_ylim(g.y1 - (rows[-1] + 1) * g.cell, g.y1 - rows[0] * g.cell)
    ax.set_axis_off()
    ax.legend(loc="lower left", fontsize=8)
    ax.set_title("Italy gold prospectivity by model area (grey = not assessed)", fontsize=11)
    fig.colorbar(im, ax=ax, shrink=0.5, label="rank inside its own area (100 = best)")
    fig.savefig(config.MAPS / "italy_prospectivity.png", bbox_inches="tight")


def main(argv: list[str]) -> None:
    config.setup_logging()
    c = config.load("italy.yaml")
    parts = PROCESSED / "model_parts"
    if argv[:1] == ["part"]:
        res, p = run(argv[1], c["models"][argv[1]], c["validation"], c.get("checks", {}))
        parts.mkdir(parents=True, exist_ok=True)
        p.to_parquet(parts / f"{argv[1]}.parquet")
        (parts / f"{argv[1]}.json").write_text(json.dumps(res))
        log.info("part saved: %s", argv[1])
        return
    merge = argv[:1] == ["merge"]
    names = list(c["models"]) if merge or not argv else argv
    results, preds = {}, []
    for name in names:
        if merge:
            results[name] = json.loads((parts / f"{name}.json").read_text())
            preds.append(pd.read_parquet(parts / f"{name}.parquet"))
            continue
        results[name], p = run(name, c["models"][name], c["validation"], c.get("checks", {}))
        preds.append(p)
    pred = pd.concat(preds)
    config.REPORTS.mkdir(parents=True, exist_ok=True)
    (config.REPORTS / "results_italy.json").write_text(json.dumps(results, indent=1))
    d = config.ROOT / "outputs" / "predictions"
    d.mkdir(parents=True, exist_ok=True)
    pred.to_parquet(d / "italy_prospectivity_500m.parquet")
    write_map(pred)
    log.info("done: %d scored cells in %d model areas", len(pred), len(names))


if __name__ == "__main__":
    main(sys.argv[1:])
