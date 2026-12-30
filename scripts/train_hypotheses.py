"""Test the hypotheses written down in docs/results.md, on training land only.

Usage: train_hypotheses.py blocks      the usual 5 folds of 40 km blocks
       train_hypotheses.py districts   leave one district out: train on three training districts, score the fourth
       train_hypotheses.py report      both layouts side by side, and which hypotheses pass the rule

Every variant sees greenfield features only. H2 and H3 use drilling to choose training labels, never as inputs.
Ranks are saved after every fold, so a stopped run carries on.
"""
from __future__ import annotations

import json
import logging
import sys
import time

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from earthmine import config
from earthmine.training import experiment as ex
from earthmine.training.experiment import GREEN, Recipe, V
from earthmine.training.models import PUBagger, geological_score, make
from earthmine.validation.metrics import rank_fraction
from earthmine.validation.splits import assign_folds, far_from

log = logging.getLogger("hypotheses")
RULE, REF, KIND = "A geological rule", "reference", "xgboost"
GEOPHYSICS = frozenset({"magnetics", "gravity", "magnetics_extra", "gravity_extra"})
# The score may only rise (+1) or fall (-1) as the feature grows. Directions are the textbook ones for orogenic gold.
MONOTONE = {"frac_greenstone": 1, "greenstone_edge_signed": 1, "fault_density_2500": 1, "fault_density_5000": 1,
            "dist_fault": -1, "dist_major_fault": -1, "dist_contact": -1, "dist_fault_intersection": -1}
BARREN_HOLES, BARREN_PPM, HIT_PPM = 5, 0.1, 1.0
NAMES = [REF, "H1 district-aligned geophysics", "H2a half the barren land is drilled-barren",
         "H2b all barren land is drilled-barren", "H3 drill hits as extra gold", "H4 weight target-like land",
         "H5 trees respect geology", "H6 equal say per district", "H7 with logistic regression", "H8 simpler trees",
         "logistic regression alone", "luck: other seed"]


def align(d: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    """H1: each geophysical feature becomes its rank (0 to 1) inside its own district. No label is used."""
    out = d.copy()
    out[cols] = d.groupby("area")[cols].rank(pct=True)
    return out


def barren(t: pd.DataFrame) -> np.ndarray:
    """Unlabelled cells that were drilled and found empty: 5 or more holes within 750 m, best gold under 0.1 g/t."""
    holes = np.expm1(t.dh_n_1500.to_numpy())
    empty = t.dh_au_max_1500.to_numpy() < np.log10(BARREN_PPM)
    return (t.pos.to_numpy() == 0) & (holes >= BARREN_HOLES - 0.5) & empty


def with_hits(t: pd.DataFrame) -> pd.DataFrame:
    """H3: a cell whose own drillholes reach 1 g/t counts as gold in training. Hits 2 km apart are separate systems."""
    hit = (t.pos.to_numpy() == 0) & (t.dh_au_max_500.to_numpy() >= np.log10(HIT_PPM))
    out = t.copy()
    block = (np.floor(t.x.to_numpy() / 2000) * 100_000 + np.floor(t.y.to_numpy() / 2000)).astype("int64")
    out.loc[hit, "pos"] = 1
    out.loc[hit, "system"] = 900_000_000 + pd.factorize(block[hit])[0]
    return out


def target_weights(tr: pd.DataFrame, held: pd.DataFrame, cols: list[str], seed: int) -> np.ndarray:
    """H4: how much each training cell looks like the land to be scored. A classifier tells the two apart from
    features alone; its odds are the weight (limited to 0.1-10, mean 1)."""
    rng = np.random.default_rng(seed)
    a = tr[cols].iloc[rng.choice(len(tr), min(len(tr), 60_000), replace=False)]
    b = held[cols].iloc[rng.choice(len(held), min(len(held), 60_000), replace=False)]
    med = tr[cols].median()
    m = make_pipeline(StandardScaler(), LogisticRegression(C=0.1, max_iter=300))
    m.fit(pd.concat([a, b]).fillna(med).to_numpy(), np.r_[np.zeros(len(a)), np.ones(len(b))])
    p = np.clip(m.predict_proba(tr[cols].fillna(med).to_numpy())[:, 1], 1e-3, 1 - 1e-3)
    w = np.clip(p / (1 - p), 0.1, 10)
    return w / w.mean()


def district_weights(tr: pd.DataFrame) -> np.ndarray:
    """H6: every district's gold carries the same total weight, and so does every district's unlabelled land."""
    w = np.ones(len(tr))
    for label in (0, 1):
        m = tr.pos.to_numpy() == label
        share = tr.area[m].map(tr.area[m].value_counts(normalize=True)).to_numpy()
        w[m] = 1 / (share * tr.area[m].nunique())
    return w


def fit_weighted(tr: pd.DataFrame, held: pd.DataFrame, cols: list[str], w: np.ndarray, seed: int,
                 bags: int = 10, ratio: int = 5) -> np.ndarray:
    """The project's bagging with one extra weight per row: it scales the gold labels, and unlabelled cells are
    drawn in proportion to it."""
    med = tr[cols].median()
    A, pos, system = tr[cols].fillna(med).to_numpy(np.float32), tr.pos.to_numpy(), tr.system.to_numpy()
    p, u = np.flatnonzero(pos == 1), np.flatnonzero(pos == 0)
    size = pd.Series(system[p]).map(pd.Series(system[p]).value_counts()).to_numpy()
    wp = w[p] / np.sqrt(size)
    wp *= len(p) / wp.sum()
    rng, n = np.random.default_rng(seed), min(len(u), ratio * len(p))
    H, s = held[cols].fillna(med).to_numpy(np.float32), np.zeros(len(held))
    for b in range(bags):
        draw = rng.choice(u, n, replace=False, p=w[u] / w[u].sum())
        idx, y = np.r_[p, draw], np.r_[np.ones(len(p)), np.zeros(n)].astype(int)
        m = make(KIND, ex.tuned(KIND), seed + b).fit(A[idx], y, sample_weight=np.r_[wp, np.full(n, len(p) / n)])
        s += m.predict_proba(H)[:, 1] / bags
    return s


def score(name: str, tr: pd.DataFrame, held: pd.DataFrame, groups: dict, seed: int, k: int) -> np.ndarray:
    """Raw score of one variant for held-out land (higher is better)."""
    cols, base = ex.columns(groups, GREEN), Recipe(kind=KIND)

    def plain(t, h, rc=base):
        return ex.bag_scores(t, h, rc, groups, seed).mean(0)

    if name == REF:
        return plain(tr, held)
    if name.startswith("H1"):
        g = ex.columns(groups, GEOPHYSICS)
        both = align(pd.concat([tr, held]), g)
        return plain(both.iloc[:len(tr)], both.iloc[len(tr):])
    if name.startswith("H2a"):
        m = PUBagger(KIND, ex.tuned(KIND), base.bags, base.ratio, seed)
        return m.fit(tr[cols], tr.pos.to_numpy(), tr.system.to_numpy(), strata=barren(tr)).predict(held[cols])
    if name.startswith("H2b"):
        return plain(tr[(tr.pos.to_numpy() == 1) | barren(tr)], held)
    if name.startswith("H3"):
        return plain(with_hits(tr), held)
    if name.startswith("H4"):
        return fit_weighted(tr, held, cols, target_weights(tr, held, cols, seed), seed)
    if name.startswith("H5"):
        mono = tuple(MONOTONE.get(c, 0) for c in cols)
        return plain(tr, held, Recipe(kind=KIND, params=ex.tuned(KIND) | {"monotone_constraints": mono}))
    if name.startswith("H6"):
        return fit_weighted(tr, held, cols, district_weights(tr), seed)
    if name.startswith("H8"):
        simple = {"max_depth": 2, "learning_rate": 0.05, "n_estimators": 300, "min_child_weight": 20}
        return plain(tr, held, Recipe(kind=KIND, params=simple))
    if name == "logistic regression alone":
        return plain(tr, held, Recipe(kind="logistic_regression", params={}, bags=5))
    if name == "luck: other seed":
        return plain(tr, held, Recipe(kind=KIND, seed=5000))
    raise ValueError(name)


def run(layout: str) -> None:
    d, _, groups = ex.split_locked()
    if layout == "blocks":
        fold = assign_folds(d, V["block_m"], V["folds"], V["seed"]).to_numpy()
    else:
        fold = pd.factorize(d.area)[0]
    path = config.PROCESSED / f"hypothesis_ranks_{layout}.parquet"
    todo = [n for n in NAMES if not n.startswith("H7")]
    ranks = {n: np.full(len(d), np.nan) for n in [RULE, *todo]}
    if path.exists():
        old = pd.read_parquet(path)
        if len(old) == len(d) and (old.cell_id.to_numpy() == d.cell_id.to_numpy()).all():
            ranks |= {n: old[n].to_numpy() for n in ranks if n in old}
    xy = d[["x", "y"]].to_numpy()
    log.info("%s: %d cells, %d drilled-barren cells, %d drill-hit cells", layout, len(d), barren(d).sum(),
             ((d.pos == 0) & (d.dh_au_max_500 >= np.log10(HIT_PPM))).sum())
    for k in np.unique(fold):
        te = fold == k
        if not any(np.isnan(ranks[n][te]).any() for n in ranks):
            continue
        held = d[te]
        tr = d[far_from(xy, held[["x", "y"]].to_numpy(), V["buffer_m"]) & ~te]
        if set(tr.system[tr.system >= 0]) & set(held.system[held.system >= 0]):
            raise RuntimeError("a gold system is split between training and test land")
        ranks[RULE][te] = rank_fraction(geological_score(held), int(k))
        for n in todo:
            if not np.isnan(ranks[n][te]).any():
                continue
            t0 = time.time()
            ranks[n][te] = rank_fraction(score(n, tr, held, groups, V["seed"] % 1000 + 100 * int(k), int(k)), int(k))
            log.info("%s fold %d (%s) %s: %.0f s", layout, k, held.area.iloc[0] if layout == "districts" else "block",
                     n, time.time() - t0)
        pd.DataFrame(ranks).assign(cell_id=d.cell_id.to_numpy(), area=d.area.to_numpy(), fold=fold).to_parquet(path)
    summarise(layout, d, ranks, fold)


def summarise(layout: str, d: pd.DataFrame, ranks: dict, fold: np.ndarray) -> dict:
    h7 = next(n for n in NAMES if n.startswith("H7"))
    ranks = dict(ranks) | {h7: ex.blend(ranks, [REF, "logistic regression alone"], fold)}
    out = dict(layout=layout, cells=len(d), scores=ex.summarise(d, ranks, REF, fold))
    if layout == "districts":  # the same variants, one district at a time
        out["by_district"] = {}
        for a in d.area.unique():
            m = (d.area == a).to_numpy()
            s = ex.summarise(d[m].reset_index(drop=True), {n: r[m] for n, r in ranks.items()}, REF)
            out["by_district"][a] = {n: round(100 * v["capture_10"], 1) for n, v in s["all"].items()} | {
                "systems": next(iter(s["all"].values()))["n_systems"]}
    dest = config.REPORTS / f"results_hypotheses_{layout}.json"
    dest.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    show(out)
    return out


def show(out: dict) -> None:
    print(f"\n===== {out['layout']}")
    for view in ("all", "undeveloped"):
        rows = out["scores"][view]
        print(f"\n{view} (systems: {next(iter(rows.values()))['n_systems']})")
        for n, r in rows.items():
            c, ci = r["change"], r["capture_10_ci"]
            print(f"  {n:44s} top10 {100 * r['capture_10']:5.1f}% ({100 * ci[0]:.0f}-{100 * ci[1]:.0f})  change "
                  f"{100 * c['gain']:+5.1f} ({100 * c['ci'][0]:+.1f} to {100 * c['ci'][1]:+.1f})", flush=True)
    for a, v in out.get("by_district", {}).items():
        print(f"\n  district {a} ({v['systems']} systems): " + ", ".join(
            f"{n.split(' ')[0]} {s}" for n, s in v.items() if n != "systems"))


def report() -> None:
    b, t = (json.loads((config.REPORTS / f"results_hypotheses_{x}.json").read_text(encoding="utf-8"))
            for x in ("blocks", "districts"))
    kept, helps = [], []
    for n in NAMES:
        if not n.startswith("H"):
            continue
        a, u = b["scores"]["all"][n]["change"], b["scores"]["undeveloped"][n]["change"]
        ta = t["scores"]["all"][n]["change"]
        blocks_ok = (a["ci"][0] > 0 and u["gain"] >= -0.01) or (u["ci"][0] > 0 and a["gain"] >= -0.01)
        if blocks_ok and ta["gain"] >= -0.01:
            kept.append(n)
        if ta["ci"][0] > 0:
            helps.append(n)
    out = dict(kept=kept, helps_transfer=helps)
    (config.REPORTS / "results_hypotheses.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    show(b)
    show(t)
    print("\nkept by the rule:", kept or "none", "\nclear gain with a district left out:", helps or "none")


if __name__ == "__main__":
    config.setup_logging()
    {"blocks": lambda: run("blocks"), "districts": lambda: run("districts"), "report": report}[sys.argv[1]]()
