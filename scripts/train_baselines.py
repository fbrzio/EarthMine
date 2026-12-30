"""Train and validate Models A-D: tune, checks, cellsize, final. Each writes outputs/reports/results_<stage>.json.

The headline ("core") feature set has no surface layers, because pits and dumps are visible in them.
"""
from __future__ import annotations

import json
import logging
import os
import sys

os.environ["MLFLOW_DISABLE_TELEMETRY"] = "true"  # no usage data leaves this machine

import mlflow
import numpy as np
import pandas as pd

from earthmine import config
from earthmine.features import geochem
from earthmine.features.build import primary_columns
from earthmine.training.models import BASELINES, SPACE, PUBagger, geological_score
from earthmine.validation.metrics import evaluate, rank_fraction
from earthmine.validation.splits import assign_folds, assign_test_district, far_from, iter_folds

log = logging.getLogger("train")
CFG = config.load("pilot.yaml")
V = CFG["validation"]


class Data:
    def __init__(self, cell=None):
        cell = cell or CFG["grid"]["cell_size_m"]
        self.cell = cell
        self.df = pd.read_parquet(config.PROCESSED / f"training_features_{cell}.parquet")
        self.groups = {c: v["group"] for c, v in json.loads(
            (config.METADATA / f"feature_schema_{cell}.json").read_text(encoding="utf-8"))["features"].items()}
        self.core = primary_columns(self.groups, include_surface=False)
        self.full = primary_columns(self.groups)
        xy = self.df[["x", "y"]].to_numpy()
        test = assign_test_district(self.df, V["test_district"]["bbox_wgs84"]).to_numpy()
        self.test = self.df[test].reset_index(drop=True)
        self.dev = self.df[~test & far_from(xy, xy[test], V["buffer_m"])].reset_index(drop=True)
        self.fold = assign_folds(self.dev, V["block_m"], V["folds"], V["seed"])
        self.splits = list(iter_folds(self.dev, self.fold, V["buffer_m"]))


def block_id(d):
    return (np.floor(d.x / V["block_m"]) * 1000 + np.floor(d.y / V["block_m"])).to_numpy()


def score(d, rank, label="pos", **kw):
    m = d.system.to_numpy()
    return evaluate(-rank, d[label].to_numpy(), m, block_id(d), **kw)


def oof(D: Data, kind, params, cols, bags=5, pos=None, splits=None):
    """Out-of-fold ranks. Scores become land-area ranks inside each held-out fold."""
    d = D.dev
    pos = d.pos.to_numpy() if pos is None else pos
    r = np.full(len(d), np.nan)
    for k, tr, te in splits or D.splits:
        m = PUBagger(kind, params, bags, seed=V["seed"] % 1000 + k)
        m.fit(d.iloc[tr][cols], pos[tr], d.system.to_numpy()[tr])
        r[te] = rank_fraction(m.predict(d.iloc[te][cols]), k)
    return r


def rule_oof(D: Data, fn):
    r = np.full(len(D.dev), np.nan)
    for k, _, te in D.splits:
        r[te] = rank_fraction(fn(D.dev.iloc[te]), k)
    return r


def paired_gain(d, a, b, area=0.10, n=1000, seed=0):
    """Capture of a minus capture of b, with a block bootstrap interval."""
    p = d.pos.to_numpy() == 1
    t = pd.DataFrame({"a": a[p] <= area, "b": b[p] <= area, "s": d.system[p].to_numpy(), "k": block_id(d)[p]})
    s = t.groupby("s").agg(a=("a", "mean"), b=("b", "mean"), k=("k", "first"))
    by = [(v.a - v.b).to_numpy() for _, v in s.groupby("k")]
    rng = np.random.default_rng(seed)
    bs = [np.concatenate([by[i] for i in rng.integers(0, len(by), len(by))]).mean() for _ in range(n)]
    return dict(gain=float((s.a - s.b).mean()), ci=[float(v) for v in np.percentile(bs, [2.5, 97.5])])


def save(stage, obj):
    (config.REPORTS / f"results_{stage}.json").write_text(json.dumps(obj, indent=1) + "\n", encoding="utf-8")


def track(name, params, metrics):
    with mlflow.start_run(run_name=name):
        mlflow.log_params(params)
        mlflow.log_metrics({k: v for k, v in metrics.items() if isinstance(v, int | float)})


def tune(D: Data):
    def systems(d):
        return int(d.system[d.system >= 0].nunique())

    folds = [dict(fold=int(k), train=len(a), test=len(b), test_systems=systems(D.dev.iloc[b])) for k, a, b in D.splits]
    out = dict(cell_m=D.cell, dev_cells=len(D.dev), dev_systems=systems(D.dev), test_cells=len(D.test),
               test_systems=systems(D.test), core_features=D.core, folds=folds, search={}, best={})
    for kind, space in SPACE.items():
        rows = []
        for p in space:
            m = score(D.dev, oof(D, kind, p, D.core, bags=3), n_boot=0)
            rows.append(dict(params=p, **m))
            track(f"tune_{kind}", dict(stage="tune", model=kind, features="core", **p), m)
            log.info("%s %s cap10=%.3f auc=%.3f", kind, p, m["capture_10"], m["roc_auc"])
        out["search"][kind] = rows
        out["best"][kind] = max(rows, key=lambda r: r["capture_10"])["params"]
        save("tune", out)


def geochem_features(d, area="main"):
    """Smoothed pathfinders from GSWA outcrop and regolith samples. Gold itself is left out."""
    return geochem.pathfinders(d, area)


def checks(D: Data):
    best = json.loads((config.REPORTS / "results_tune.json").read_text(encoding="utf-8"))["best"]
    d, out, ranks = D.dev, {}, {}
    for n, f in BASELINES.items():
        ranks[n] = rule_oof(D, f)
    ranks["A_geological_score"] = rule_oof(D, geological_score)
    for kind, p in best.items():
        ranks[f"{kind}|core"] = oof(D, kind, p, D.core)
        log.info("%s core done", kind)
    out["cv"] = {n: score(d, r) for n, r in ranks.items()}
    ml = max((n for n in ranks if "|core" in n), key=lambda n: out["cv"][n]["capture_10"])
    kind = ml.split("|")[0]
    p = best[kind]
    out["chosen_model"] = kind
    fair = [n for n in (*BASELINES, "A_geological_score") if n != "exploration_density"]
    rival = max(fair, key=lambda n: out["cv"][n]["capture_10"])
    out["best_simple_rule"] = rival
    out["gain_over_best_simple_rule"] = {f"top_{int(a * 100)}pct": paired_gain(d, ranks[ml], ranks[rival], a)
                                         for a in (0.01, 0.05, 0.10)}
    save("checks", out)

    ex = {"with_surface_layers": oof(D, kind, p, D.full)}
    dg = pd.concat([d, geochem_features(d)], axis=1)
    keep, D.dev = D.dev, dg
    ex["core_plus_geochemistry"] = oof(D, kind, p, D.core + [c for c in dg if c.startswith("geochem_")])
    D.dev = keep
    for grp in ("geology", "structure", "magnetics", "gravity"):
        ex[f"core_without_{grp}"] = oof(D, kind, p, [c for c in D.core if D.groups[c] != grp])
        ex[f"only_{grp}"] = oof(D, kind, p, [c for c in D.core if D.groups[c] == grp])
    out["feature_sets"] = {n: score(d, r) for n, r in ex.items()}
    save("checks", out)

    rng = np.random.default_rng(0)
    sh = rng.permutation(d.pos.to_numpy())
    r = oof(D, kind, p, D.core, pos=sh)
    out["shuffled_labels"] = evaluate(-r, sh, np.arange(len(d)), n_boot=0)
    f = pd.Series(rng.integers(0, V["folds"], len(d)))
    r = oof(D, kind, p, D.core, splits=[(k, np.flatnonzero(f != k), np.flatnonzero(f == k)) for k in range(V["folds"])])
    out["random_split_for_comparison_only"] = score(d, r, n_boot=0)
    out["strict_labels"] = {n: score(d[ok], ranks[n][ok], "pos_strict") for n in (ml, rival)
                            for ok in [(d.pos_strict == 1) | (d.pos == 0)]}
    gs = (d.frac_greenstone > 0.5).to_numpy()
    out["inside_greenstone_only"] = {n: score(d[gs], ranks[n][gs]) for n in ranks if n != "greenstone_only"}
    out["by_fold"] = {int(k): {n: {m: v for m, v in score(d.iloc[te], ranks[n][te], n_boot=0).items() if "capture" in m}
                               for n in (ml, rival)} for k, _, te in D.splits}
    save("checks", out)
    pd.DataFrame({"cell_id": d.cell_id, **ranks, **ex}).to_parquet(config.PROCESSED / "oof_ranks.parquet")
    for n, m in {**out["cv"], **out["feature_sets"]}.items():
        track(f"cv_{n}", dict(stage="cv", model=n), m)


def cellsize(_):
    """Same model and folds rule at each resolution. Capture is by land area, so sizes are comparable."""
    kind = json.loads((config.REPORTS / "results_checks.json").read_text(encoding="utf-8"))["chosen_model"]
    p = json.loads((config.REPORTS / "results_tune.json").read_text(encoding="utf-8"))["best"][kind]
    out = {}
    for cell in CFG["grid"]["evaluate_m"]:
        D = Data(cell)
        out[cell] = {"model": score(D.dev, oof(D, kind, p, D.core, bags=3)),
                     "A_geological_score": score(D.dev, rule_oof(D, geological_score))}
        log.info("%d m: cap10=%.3f", cell, out[cell]["model"]["capture_10"])
        save("cellsize", out)


def final(D: Data):
    """One evaluation on the locked district, using the model chosen by cross-validation."""
    for used in (config.REPORTS / "results_final.json", config.REPORTS / "previous_run" / "results_final.json"):
        if used.exists():  # a locked district scored twice is no longer a clean test
            raise SystemExit(f"Laverton has already been used once ({used}). Its result stands.")
    c = json.loads((config.REPORTS / "results_checks.json").read_text(encoding="utf-8"))
    best = json.loads((config.REPORTS / "results_tune.json").read_text(encoding="utf-8"))["best"]
    kind, t = c["chosen_model"], D.test
    m = PUBagger(kind, best[kind], 20, seed=1).fit(D.dev[D.core], D.dev.pos.to_numpy(), D.dev.system.to_numpy())
    ranks = {n: rank_fraction(f(t)) for n, f in BASELINES.items()}
    ranks["A_geological_score"] = rank_fraction(geological_score(t))
    ranks[f"{kind}|core"] = rank_fraction(m.predict(t[D.core]))
    rival, ml = c["best_simple_rule"], f"{kind}|core"
    gs = (t.frac_greenstone > 0.5).to_numpy()
    out = dict(district=V["test_district"], chosen_model=kind, test={n: score(t, r) for n, r in ranks.items()},
               gain_over_best_simple_rule={f"top_{int(a * 100)}pct": paired_gain(t, ranks[ml], ranks[rival], a)
                                           for a in (0.01, 0.05, 0.10)},
               inside_greenstone_only={n: score(t[gs], r[gs]) for n, r in ranks.items() if n != "greenstone_only"})
    save("final", out)
    for n, v in out["test"].items():
        track(f"test_{n}", dict(stage="locked_test", model=n), v)


if __name__ == "__main__":
    config.setup_logging()
    mlflow.set_tracking_uri(f"sqlite:///{config.ROOT / 'mlflow.db'}")
    mlflow.set_experiment("gold_eastern_goldfields")
    {"tune": tune, "checks": checks, "cellsize": cellsize, "final": final}[sys.argv[1]](Data())
