"""Peru gold study: validate inside the pilot box, score the held-apart Ocona district once, check transfer to Pataz.

Usage: peru_train.py cv | test | transfer | maps

cv        spatial cross-validation in the pilot box. Picks the model type and the feature recipe. No other stage
          changes either of them. Writes outputs/reports/results_peru_cv.json
test      trains on the pilot box and scores the Ocona district. Runs one time only: it refuses to run again.
transfer  applies the pilot model to Pataz, a different kind of gold district 860 km away.
maps      writes the ranked cells of all three boxes to outputs/predictions/peru_prospectivity_500m.parquet

The score is the share of withheld gold systems that fall in the best 1, 5 and 10 percent of land. A random map
scores 1, 5 and 10. Groups "geochem" and "bias" never enter the greenfield model.
"""
from __future__ import annotations

import json
import logging
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

from earthmine import config
from earthmine.training.models import PUBagger
from earthmine.validation.metrics import evaluate, rank_fraction
from earthmine.validation.splits import assign_folds, far_from, iter_folds

log = logging.getLogger("peru_train")
S = config.load("peru.yaml")["study"]
SEED, BAGS = S["seed"] % 1000, 20
GREENFIELD = ("geology", "structure", "terrain")  # the primary model: nothing a pit, dump or camp can change
EXTRA = ("dikes", "regional", "satellite", "ingemmet_alteration", "aster_picture")  # each tested as an addition
# Fixed before any score was computed. Settings are mid-range values for a few hundred training rows per bag.
MODELS = {
    "random_forest": dict(min_samples_leaf=5, max_features=0.35),
    "xgboost": dict(max_depth=3, learning_rate=0.05, n_estimators=150, min_child_weight=5),
    "lightgbm": dict(num_leaves=7, learning_rate=0.05, n_estimators=150, min_child_samples=50),
    "logistic_regression": {},
}
# Rule baseline, written from the published description of the belt (veins in and beside Coastal Batholith
# plutons, on faults, hidden where young cover is thick) before any label was compared with any feature.
RULES = {
    "in or near a pluton": (0.30, lambda d: np.exp(-d.dist_pluton / 2000)),
    "near a pluton contact": (0.20, lambda d: np.exp(-d.dist_pluton_contact / 1500)),
    "near a fault": (0.20, lambda d: np.exp(-d.dist_fault / 1500)),
    "dense fault network": (0.10, lambda d: (d.fault_density_2500 / 0.08).clip(0, 1)),
    "not under young cover": (0.10, lambda d: 1 - d.frac_young_cover),
    "near a regional fault system": (0.10, lambda d: np.exp(-d.dist_regional_fault / 4000)),
}
SIMPLE = {
    "random": lambda d: np.random.default_rng(7).random(len(d)),
    "geological_rule": lambda d: sum(w * f(d).to_numpy(float) for w, f in RULES.values()),
    "distance_to_pluton": lambda d: -d.dist_pluton.to_numpy(),
    "distance_to_fault": lambda d: -d.dist_fault.to_numpy(),
    "pluton_then_fault": lambda d: (d.frac_plutonic > 0.5).to_numpy() * 1e6 - d.dist_fault.to_numpy(),
}


def load(area: str) -> pd.DataFrame:
    return pd.read_parquet(config.PROCESSED / "peru" / area / "features_500.parquet")


def columns(groups: dict[str, str], *names: str) -> list[str]:
    return [c for c, g in groups.items() if g in names]


def groups_of(area: str = "pilot") -> dict[str, str]:
    return json.loads((config.PROCESSED / "peru" / area / "feature_groups.json").read_text(encoding="utf-8"))


def block_id(d: pd.DataFrame) -> np.ndarray:
    return (np.floor(d.x / S["block_m"]) * 1000 + np.floor(d.y / S["block_m"])).to_numpy()


def score(d: pd.DataFrame, rank: np.ndarray, label: str = "pos", system: str = "system", **kw) -> dict:
    return evaluate(-rank, d[label].to_numpy(), d[system].to_numpy(), block_id(d), **kw)


def oof(d, splits, kind, cols, pos=None) -> np.ndarray:
    """Out-of-fold ranks: each cell is ranked by a model that never saw its fold or the 10 km around it."""
    pos = d.pos.to_numpy() if pos is None else pos
    r = np.full(len(d), np.nan)

    def one(split) -> None:
        k, tr, te = split
        m = PUBagger(kind, MODELS[kind], BAGS, seed=SEED + k).fit(d.iloc[tr][cols], pos[tr], d.system.to_numpy()[tr])
        r[te] = rank_fraction(m.predict(d.iloc[te][cols]), k)

    with ThreadPoolExecutor(1 if kind == "random_forest" else 3) as ex:  # a forest already uses every core
        list(ex.map(one, splits))
    return r


def rule_oof(d, splits, fn) -> np.ndarray:
    r = np.full(len(d), np.nan)
    for k, _, te in splits:
        r[te] = rank_fraction(fn(d.iloc[te]), k)
    return r


def paired_gain(d, a, b, area=0.10, n=2000, seed=0) -> dict:
    """Capture of ranking a minus capture of ranking b on the same systems, with a block bootstrap interval."""
    p = d.pos.to_numpy() == 1
    t = pd.DataFrame({"a": a[p] <= area, "b": b[p] <= area, "s": d.system[p].to_numpy(), "k": block_id(d)[p]})
    s = t.groupby("s").agg(a=("a", "mean"), b=("b", "mean"), k=("k", "first"))
    by = [(v.a - v.b).to_numpy() for _, v in s.groupby("k")]
    rng = np.random.default_rng(seed)
    bs = [np.concatenate([by[i] for i in rng.integers(0, len(by), len(by))]).mean() for _ in range(n)]
    return dict(gain=float((s.a - s.b).mean()), ci=[float(v) for v in np.percentile(bs, [2.5, 97.5])])


def save(stage: str, obj: dict) -> None:
    (config.REPORTS / f"results_peru_{stage}.json").write_text(json.dumps(obj, indent=1) + "\n", encoding="utf-8")


def cv() -> None:
    d, g = load(S["train"]), groups_of()
    fold = assign_folds(d, S["block_m"], S["folds"], S["seed"])
    splits = list(iter_folds(d, fold, S["buffer_m"]))
    core = columns(g, *GREENFIELD)
    out = {"cells": len(d), "systems": int(d.system[d.pos == 1].nunique()), "positive_cells": int(d.pos.sum()),
           "systems_per_fold": {int(k): int(d.system[(fold == k) & (d.pos == 1)].nunique()) for k in sorted(set(fold))},
           "greenfield_features": core}
    ranks = {n: rule_oof(d, splits, f) for n, f in SIMPLE.items()}
    for kind in MODELS:
        ranks[f"{kind}|greenfield"] = oof(d, splits, kind, core)
        log.info("%s done", kind)
    out["cv"] = {n: score(d, r) for n, r in ranks.items()}
    ml = max((n for n in ranks if "|" in n), key=lambda n: out["cv"][n]["capture_10"])
    kind = ml.split("|")[0]
    rival = max((n for n in SIMPLE if n != "random"), key=lambda n: out["cv"][n]["capture_10"])
    out |= {"chosen_model": kind, "best_simple_rule": rival,
            "gain_over_best_simple_rule": {f"top_{int(a * 100)}pct": paired_gain(d, ranks[ml], ranks[rival], a)
                                           for a in (0.01, 0.05, 0.10)}}
    save("cv", out)

    base, sets, gains, recipe = ranks[ml], {}, {}, list(GREENFIELD)
    for grp in EXTRA:  # one addition at a time; kept only if its gain interval is above zero
        cols = columns(g, grp)
        if not cols:
            continue
        sets[f"greenfield_plus_{grp}"] = r = oof(d, splits, kind, core + cols)
        gains[grp] = paired_gain(d, r, base)
        if gains[grp]["ci"][0] > 0:
            recipe.append(grp)
    sets["all_open_layers"] = oof(d, splits, kind, columns(g, *GREENFIELD, *EXTRA))
    for grp in GREENFIELD:
        sets[f"greenfield_without_{grp}"] = oof(d, splits, kind, [c for c in core if g[c] != grp])
        sets[f"only_{grp}"] = oof(d, splits, kind, columns(g, grp))
    if columns(g, "geochem"):
        sets["geochemistry_model"] = r = oof(d, splits, kind, core + columns(g, "geochem"))
        gains["geochem"] = paired_gain(d, r, base)
    if columns(g, "bias"):  # how much the pattern of mining activity alone explains. Never a model input.
        sets["activity_only_control"] = oof(d, splits, kind, columns(g, "bias"))
    out["feature_sets"] = {n: score(d, r) for n, r in sets.items()}
    out["gain_of_each_addition_top_10pct"] = gains
    out["recipe_groups"] = recipe
    save("cv", out)

    rng = np.random.default_rng(0)
    sh = rng.permutation(d.pos.to_numpy())
    r = oof(d, splits, kind, core, pos=sh)
    out["scrambled_labels"] = evaluate(-r, sh, np.arange(len(d)), n_boot=0)
    f = pd.Series(rng.integers(0, S["folds"], len(d)))
    easy = [(k, np.flatnonzero(f != k), np.flatnonzero(f == k)) for k in range(S["folds"])]
    out["random_split_for_comparison_only"] = score(d, oof(d, easy, kind, core), n_boot=0)
    wide = d.assign(pos=d.pos_all, system=d.system_all)  # every hard-rock gold site, epithermal included
    out["all_hard_rock_gold_labels"] = {n: score(wide, ranks[n]) for n in (ml, rival)}
    out["by_fold"] = {int(k): {n: {m: v for m, v in score(d.iloc[te], ranks[n][te], n_boot=0).items()
                                   if "capture" in m} for n in (ml, rival)} for k, _, te in splits}
    save("cv", out)
    pd.DataFrame({"cell_id": d.cell_id, **ranks, **sets}).to_parquet(
        config.PROCESSED / "peru" / S["train"] / "oof_ranks.parquet")
    log.info("chosen %s, recipe %s, top 10%% capture %.3f against %.3f for %s", kind, recipe,
             out["cv"][ml]["capture_10"], out["cv"][rival]["capture_10"], rival)


def fitted(d: pd.DataFrame, kind: str, cols: list[str], keep: np.ndarray) -> PUBagger:
    t = d[keep]
    return PUBagger(kind, MODELS[kind], BAGS, seed=SEED).fit(t[cols], t.pos.to_numpy(), t.system.to_numpy())


def apply(area: str, stage: str) -> None:
    """Train on the pilot box, score another box. Every model listed here was declared before the box was scored."""
    plan = json.loads((config.REPORTS / "results_peru_cv.json").read_text(encoding="utf-8"))
    kind, g = plan["chosen_model"], groups_of()
    d, t = load(S["train"]), load(area)
    for c in g:
        if c not in t:
            t[c] = np.nan  # a layer that does not reach this box; the model fills it with the pilot median
    keep = far_from(d[["x", "y"]].to_numpy(), t[["x", "y"]].to_numpy(), S["buffer_m"])
    sets = {"greenfield": columns(g, *GREENFIELD), "recipe_from_pilot": columns(g, *plan["recipe_groups"]),
            "all_open_layers": columns(g, *GREENFIELD, *EXTRA),
            "geochemistry_model": columns(g, *GREENFIELD, "geochem"), "activity_only_control": columns(g, "bias")}
    ranks = {n: rank_fraction(f(t)) for n, f in SIMPLE.items()}
    for n, cols in sets.items():
        if cols:
            ranks[f"{kind}|{n}"] = rank_fraction(fitted(d, kind, cols, keep).predict(t[cols]))
    out = {"area": area, "trained_on": S["train"], "training_cells_used": int(keep.sum()), "cells": len(t),
           "systems": int(t.system[t.pos == 1].nunique()), "positive_cells": int(t.pos.sum()),
           "scores": {n: score(t, r) for n, r in ranks.items()},
           "all_hard_rock_gold_labels": {n: score(t.assign(pos=t.pos_all, system=t.system_all), r)
                                         for n, r in ranks.items()}}
    main_model, rival = f"{kind}|greenfield", plan["best_simple_rule"]
    out["gain_over_best_simple_rule"] = {f"top_{int(a * 100)}pct": paired_gain(t, ranks[main_model], ranks[rival], a)
                                         for a in (0.01, 0.05, 0.10)}
    if stage == "transfer":  # for comparison: the same model type trained inside this box, by cross-validation
        fold = assign_folds(t, S["block_m"], S["folds"], S["seed"])
        local = oof(t, list(iter_folds(t, fold, S["buffer_m"])), kind, sets["greenfield"])
        out["trained_locally_by_cross_validation"] = score(t, local)
    save(stage, out)
    pd.DataFrame({"cell_id": t.cell_id, **ranks}).to_parquet(config.PROCESSED / "peru" / area / "ranks.parquet")
    log.info("%s: %s top 10%% capture %.3f, %s %.3f, %d systems", area, main_model,
             out["scores"][main_model]["capture_10"], rival, out["scores"][rival]["capture_10"], out["systems"])


def maps() -> None:
    """Ranked cells for the map. rule_rank is the one to use: outside the pilot box the geological rule found more
    gold than the model did (docs/results_peru.md). model_rank is the cross-validated rank in the pilot box and the
    pilot model's rank elsewhere."""
    plan = json.loads((config.REPORTS / "results_peru_cv.json").read_text(encoding="utf-8"))
    kind, g = plan["chosen_model"], groups_of()
    cols, d, parts = columns(g, *GREENFIELD), load(S["train"]), []
    m = fitted(d, kind, cols, np.ones(len(d), bool))
    cv_rank = pd.read_parquet(config.PROCESSED / "peru" / S["train"] / "oof_ranks.parquet")[f"{kind}|greenfield"]
    for area in (S["train"], S["test"], S["transfer"]):
        t = d if area == S["train"] else load(area)
        bags = m.predict_bags(t.reindex(columns=cols))
        p = pd.DataFrame({"area": area, "cell_id": t.cell_id, "lon": t.lon, "lat": t.lat, "score": bags.mean(0),
                          "bag_spread": bags.std(0), "known_gold": t.pos_all})
        p["rule_rank"] = rank_fraction(SIMPLE["geological_rule"](t))
        p["model_rank"] = cv_rank.to_numpy() if area == S["train"] else rank_fraction(p.score.to_numpy())
        parts.append(p)
    dest = config.ROOT / "outputs" / "predictions"
    dest.mkdir(parents=True, exist_ok=True)
    pd.concat(parts, ignore_index=True).to_parquet(dest / "peru_prospectivity_500m.parquet")


def main(stage: str) -> None:
    config.setup_logging()
    if stage == "cv":
        cv()
    elif stage == "test":
        if (config.REPORTS / "results_peru_test.json").exists():
            sys.exit("The Ocona district has already been scored once. It is not scored again.")
        apply(S["test"], "test")
    elif stage == "transfer":
        apply(S["transfer"], "transfer")
    elif stage == "maps":
        maps()
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
