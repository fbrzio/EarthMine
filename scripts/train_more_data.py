"""Add public data step by step and measure each step. Plan and rules: docs/methods.md.

Usage: train_more_data.py original | wide | granite | ideas | locked
"""
from __future__ import annotations

import json
import logging
import sys
import time

import numpy as np
import pandas as pd
from train_baselines import CFG, V, block_id, paired_gain

from earthmine import config
from earthmine.training.models import PUBagger, geological_score
from earthmine.validation.metrics import evaluate, rank_fraction
from earthmine.validation.splits import assign_folds, assign_test_district, far_from

log = logging.getLogger("more_data")
CORE = {"geology", "structure", "magnetics", "gravity"}
MAPS, GEOPH = {"regolith", "dykes", "crustal"}, {"magnetics_extra", "gravity_extra"}
CHEM = {"geochemistry"}
BAGS = 10
# name: (feature groups, train on the added districts, use label quality, seed offset)
ORIGINAL = {
    "0 core": (CORE, False, False, 0),
    "1 + new maps": (CORE | MAPS, False, False, 0),
    "2 + extra geophysics": (CORE | MAPS | GEOPH, False, False, 0),
    "3 + new territory": (CORE | MAPS | GEOPH, True, False, 0),
    "4 + better labels": (CORE | MAPS | GEOPH, True, True, 0),
    "5 everything": (CORE | MAPS | GEOPH | CHEM, True, True, 0),
    "alone: extra geophysics": (CORE | GEOPH, False, False, 0),
    "alone: new territory": (CORE, True, False, 0),
    "alone: better labels": (CORE, False, True, 0),
    "alone: geochemistry": (CORE | CHEM, False, False, 0),
    "luck: core, other seed": (CORE, False, False, 5000),
}
WIDE = {
    "0 core": (CORE, True, False, 0),
    "1 + new maps": (CORE | MAPS, True, False, 0),
    "2 + extra geophysics": (CORE | MAPS | GEOPH, True, False, 0),
    "4 + better labels": (CORE | MAPS | GEOPH, True, True, 0),
    "5 everything": (CORE | MAPS | GEOPH | CHEM, True, True, 0),
    "alone: extra geophysics": (CORE | GEOPH, True, False, 0),
    "alone: better labels": (CORE, True, True, 0),
    "alone: geochemistry": (CORE | CHEM, True, False, 0),
    "core, trained on Eastern Goldfields only": (CORE, False, False, 0),
    "luck: core, other seed": (CORE, True, False, 5000),
}
GRANITE = {  # found after test A was seen, so exploratory
    "0 core": (CORE, True, False, 0),
    "alone: granite types": (CORE | {"granite_types"}, True, False, 0),
    "2 + extra geophysics": (CORE | MAPS | GEOPH, True, False, 0),
    "2 + granite types": (CORE | MAPS | GEOPH | {"granite_types"}, True, False, 0),
}
BEST = CORE | MAPS | GEOPH
IDEAS = {  # what might lift the ceiling? Thought of after test A was seen, so exploratory. Original folds
    "2 + extra geophysics": (BEST, False, False, 0),
    "2 + deep crust": (BEST | {"deep_crust"}, False, False, 0),
    "2 + 40 m magnetics": (BEST | {"magnetics_40m"}, False, False, 0),
    "control: survey spacing only": (BEST | {"survey_detail"}, False, False, 0),
    "2 + big deposits count more": (BEST, False, "size", 0),
    "2 + all three": (BEST | {"deep_crust", "magnetics_40m"}, False, "size", 0),
}
EXTRA = {"granite_features_500": "granite_types", "idea_features_500": "deep_crust",
         "mag40_features_500": "magnetics_40m", "survey_features_500": "survey_detail"}
ADDED = {"0 core": 0, "alone: better labels": 1, "1 + new maps": 1, "alone: extra geophysics": 1,
         "alone: geochemistry": 1, "2 + extra geophysics": 2, "4 + better labels": 3, "5 everything": 4}


def load(names):
    """One table for several areas, with system ids that never clash."""
    parts, groups = [], {}
    for i, a in enumerate(names):
        t = pd.read_parquet(config.area_dir(config.PROCESSED, a) / "area_features_500.parquet")
        g = json.loads((config.METADATA / f"area_{a}.json").read_text())["groups"]
        if a == "main":  # the original region keeps its own table of core features
            m = pd.read_parquet(config.PROCESSED / "training_features_500.parquet")
            s = json.loads((config.METADATA / "feature_schema_500.json").read_text())["features"]
            keep = {c: v["group"] for c, v in s.items() if v["group"] in CORE}
            assert (m.cell_id.to_numpy() == t.cell_id.to_numpy()).all()
            t, g = pd.concat([t, m[list(keep)]], axis=1), g | keep
        for f, group in EXTRA.items():
            path = config.area_dir(config.PROCESSED, a) / f"{f}.parquet"
            if path.exists():
                e = pd.read_parquet(path).set_index("cell_id").reindex(t.cell_id).reset_index(drop=True)
                t, g = pd.concat([t, e], axis=1), g | {c: group for c in e if c != "system_tonnes"}
        t["area"] = a
        t.loc[t.system >= 0, "system"] += 1_000_000 * i
        parts.append(t)
        groups |= g
    return pd.concat(parts, ignore_index=True, join="inner"), groups


def split_locked():
    exp = CFG["expansion"]
    d, groups = load(["main", *exp["train"], *exp["locked_test"]])
    lav = assign_test_district(d, V["test_district"]["bbox_wgs84"]).to_numpy() & (d.area == "main").to_numpy()
    lock = d.area.isin(exp["locked_test"]).to_numpy()
    xy = d[["x", "y"]].to_numpy()
    ok = ~lav & ~lock & far_from(xy, xy[lav | lock], V["buffer_m"])
    return d[ok].reset_index(drop=True), d[lock].reset_index(drop=True), groups


def fit(tr, recipe, groups, seed):
    use, territory, quality, off = recipe
    cols = [c for c, g in groups.items() if g in use]
    if not territory:
        tr = tr[tr.area == "main"]
    boost = 1.0 + 2.0 * tr.pos_strict.to_numpy() if quality else None
    if quality == "size":  # 1 for no recorded resource, 2 for 1 t of gold, up to 6 for 31 t or more
        boost = 1.0 + np.minimum(np.log2(1 + tr.system_tonnes.to_numpy()), 5)
    p = json.loads((config.REPORTS / "results_tune.json").read_text())["best"]["random_forest"]
    m = PUBagger("random_forest", p, BAGS, seed=seed + off)
    return m.fit(tr[cols], tr.pos.to_numpy(), tr.system.to_numpy(), boost), cols


def summarise(test, ranks, ref):
    """Score every rank vector on all systems and on undeveloped deposits away from mines."""
    out = {}
    for name, label in (("all", "pos"), ("undeveloped", "undeveloped")):
        t = test.assign(pos=test[label])
        rows = {}
        for n, r in ranks.items():
            e = evaluate(-r, t.pos.to_numpy(), t.system.to_numpy(), block_id(t))
            keep = {k: e[k] for k in e if k.startswith("capture") or k in ("roc_auc", "n_systems")}
            rows[n] = keep | dict(change=paired_gain(t, r, ranks[ref]))
        out[name] = rows
    return out


def cross_validate(stage):
    d, _, groups = split_locked()
    recipes = {"original": ORIGINAL, "wide": WIDE, "granite": GRANITE, "ideas": IDEAS}[stage]
    if stage in ("original", "ideas"):  # exactly the earlier folds, so results compare directly
        from train_baselines import Data
        D = Data()
        test = d[d.area == "main"].set_index("cell_id").loc[D.dev.cell_id].reset_index()
        fold = D.fold.to_numpy()
    else:
        test, fold = d, assign_folds(d, V["block_m"], V["folds"], V["seed"]).to_numpy()
    xy = d[["x", "y"]].to_numpy()
    ranks = {n: np.full(len(test), np.nan) for n in ("geological rule", *recipes)}
    for k in range(V["folds"]):
        te = fold == k
        held = test[te]
        tr = d[far_from(xy, held[["x", "y"]].to_numpy(), V["buffer_m"])]
        assert not set(tr.system[tr.system >= 0]) & set(held.system[held.system >= 0])
        ranks["geological rule"][te] = rank_fraction(geological_score(held), k)
        for n, rc in recipes.items():
            t0 = time.time()
            m, cols = fit(tr, rc, groups, V["seed"] % 1000 + 100 * k)
            ranks[n][te] = rank_fraction(m.predict(held[cols]), k)
            log.info("fold %d %s: %d features, %.0f s", k, n, len(cols), time.time() - t0)
    out = dict(test_cells=len(test), scores=summarise(test, ranks, next(iter(recipes))))
    if stage == "wide":
        u, a = out["scores"]["undeveloped"], out["scores"]["all"]
        ok = [n for n in ADDED if a[n]["capture_10"] >= a["0 core"]["capture_10"] - 0.01]
        best = max(u[n]["capture_10"] for n in ok)
        out["chosen"] = min((n for n in ok if u[n]["capture_10"] >= best - 0.01), key=ADDED.get)
    pd.DataFrame(ranks).assign(area=test.area.to_numpy(), cell_id=test.cell_id.to_numpy()).to_parquet(
        config.PROCESSED / f"more_data_ranks_{stage}.parquet")
    return out


def locked():
    """Agnew-Wiluna, once. The recipe comes from the wide test, not from here."""
    dest = config.REPORTS / "results_more_data_locked.json"
    if dest.exists():
        raise SystemExit("The locked district has already been used. Its result stands.")
    d, test, groups = split_locked()
    chosen = json.loads((config.REPORTS / "results_more_data_wide.json").read_text())["chosen"]
    ranks = {"geological rule": rank_fraction(geological_score(test), 0)}
    for n, rc in {"core, trained on Eastern Goldfields only": (CORE, False, False, 0),
                  f"final recipe: {chosen}, all districts": WIDE[chosen]}.items():
        m, cols = fit(d, rc, groups, V["seed"] % 1000)
        ranks[n] = rank_fraction(m.predict(test[cols]), 0)
    return dict(chosen=chosen, scores=summarise(test, ranks, "core, trained on Eastern Goldfields only"))


def show(out):
    for s, rows in out["scores"].items():
        print(f"\n{s} (systems: {next(iter(rows.values()))['n_systems']})")
        for n, r in rows.items():
            c, ci = r["change"], r["capture_10_ci"]
            print(f"  {n:46s} {100 * r['capture_10']:5.1f}% ({100 * ci[0]:.0f}-{100 * ci[1]:.0f})  change "
                  f"{100 * c['gain']:+5.1f} ({100 * c['ci'][0]:+.1f} to {100 * c['ci'][1]:+.1f})")


if __name__ == "__main__":
    config.setup_logging()
    stage = sys.argv[1]
    res = locked() if stage == "locked" else cross_validate(stage)
    (config.REPORTS / f"results_more_data_{stage}.json").write_text(json.dumps(res, indent=1) + "\n")
    show(res)
    print("chosen:", res.get("chosen"))
