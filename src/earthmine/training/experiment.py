"""One harness for every tabular experiment: the same land, the same folds and the same scoring for each model.

A recipe says which feature groups a model sees and how it is trained. Every recipe is scored on land it never
saw: 40 km blocks, a 10 km buffer, and no gold system split between training and test.
"""
from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from scipy import ndimage as ndi

from earthmine import config
from earthmine.training.models import SPACE, PUBagger, geological_score
from earthmine.validation.metrics import evaluate, rank_fraction
from earthmine.validation.splits import assign_folds, assign_test_district, far_from

log = logging.getLogger("experiment")
CFG = config.load("pilot.yaml")
V = CFG["validation"]
CORE = frozenset({"geology", "structure", "magnetics", "gravity"})
MAPS, GEOPH = frozenset({"regolith", "dykes", "crustal"}), frozenset({"magnetics_extra", "gravity_extra"})
CHEM = frozenset({"geochemistry"})  # as the earlier run built it: tracks past sampling, so not in the primary model
CHEM_FIXED, SAMPLING = frozenset({"geochemistry_fixed"}), frozenset({"sample_density"})
SHAPE = frozenset({"shape_structure", "shape_geology", "shape_geophysics"})
GREEN = CORE | MAPS | GEOPH  # the greenfield set: nothing that follows past exploration
EVERYTHING = GREEN | CHEM
# Company drilling and surface assays (WAMEX). They follow past exploration: "all evidence" models only.
WAMEX_PATTERN = frozenset({"wamex_drill_pattern", "wamex_surface_pattern"})
WAMEX_GOLD = frozenset({"wamex_drill_gold", "wamex_surface_gold"})
WAMEX_CHEM = frozenset({"wamex_drill_chem", "wamex_surface_chem"})
WAMEX = WAMEX_PATTERN | WAMEX_GOLD | WAMEX_CHEM
# Extra feature tables beside area_features_500.parquet. A table with several groups lists them in
# data/metadata/<table>_groups.json; otherwise every column takes the one group named here.
EXTRA = {"granite_features_500": "granite_types", "idea_features_500": "deep_crust",
         "mag40_features_500": "magnetics_40m", "survey_features_500": "survey_detail",
         "shape_features_500": "shape", "evidence_features_500": "wamex"}
GATE_M = 2000.0  # the greenstone gate keeps cells in greenstone or within this distance of it
NEAR_M = 5000.0  # layered sampling draws half its unlabelled cells from within this distance of greenstone


@dataclass(frozen=True)
class Recipe:
    groups: frozenset = GREEN
    kind: str = "random_forest"
    params: dict | None = None  # None: the setting chosen on the original tuning folds
    territory: bool = True  # train on every district, not the Eastern Goldfields alone
    quality: bool | str = False  # True: trusted labels count three times. "size": weight by tonnes of gold
    sampler: str = "random"  # "layered": half of the unlabelled cells come from in or near greenstone
    gate: bool = False  # rank cells in or near greenstone first, with a model trained only there
    rule_weight: float = 0.0  # share of the geological rule in the final rank (0 = model alone)
    bags: int = 10
    ratio: int = 5
    seed: int = 0
    tune: bool = False  # choose params on inner folds of the training land
    scramble: bool = False  # control: gold labels moved to random training cells; must score about 10%
    smooth_m: float = 0.0  # average the score over neighbours within this distance before ranking
    note: str = field(default="", compare=False)


def tuned(kind: str) -> dict:
    return json.loads((config.REPORTS / "results_tune.json").read_text(encoding="utf-8"))["best"][kind]


def block_id(d: pd.DataFrame) -> np.ndarray:
    return (np.floor(d.x / V["block_m"]) * 1000 + np.floor(d.y / V["block_m"])).to_numpy()


def load(names) -> tuple[pd.DataFrame, dict[str, str]]:
    """One table for several areas, with system ids that never clash."""
    parts, groups = [], {}
    for i, a in enumerate(names):
        t = pd.read_parquet(config.area_dir(config.PROCESSED, a) / "area_features_500.parquet")
        g = json.loads((config.METADATA / f"area_{a}.json").read_text(encoding="utf-8"))["groups"]
        if a == "main":  # the original region keeps its own table of core features
            m = pd.read_parquet(config.PROCESSED / "training_features_500.parquet")
            s = json.loads((config.METADATA / "feature_schema_500.json").read_text(encoding="utf-8"))["features"]
            keep = {c: v["group"] for c, v in s.items() if v["group"] in CORE}
            if not (m.cell_id.to_numpy() == t.cell_id.to_numpy()).all():
                raise ValueError("main feature tables are not on the same cells")
            t, g = pd.concat([t, m[list(keep)]], axis=1), g | keep
        for f, group in EXTRA.items():
            path = config.area_dir(config.PROCESSED, a) / f"{f}.parquet"
            if path.exists():
                e = pd.read_parquet(path).set_index("cell_id").reindex(t.cell_id).reset_index(drop=True)
                side = config.METADATA / f"{f}_groups.json"
                named = json.loads(side.read_text(encoding="utf-8")) if side.exists() else {}
                t = pd.concat([t, e], axis=1)
                g = g | {c: named.get(c, group) for c in e if c != "system_tonnes"}
        t["area"] = a
        t.loc[t.system >= 0, "system"] += 1_000_000 * i
        parts.append(t)
        groups |= g
    return pd.concat(parts, ignore_index=True, join="inner"), groups


def split_locked():
    """Development land, the used locked district (Agnew-Wiluna), and feature groups. Laverton is left out too."""
    exp = CFG["expansion"]
    d, groups = load(["main", *exp["train"], *exp["locked_test"]])
    lav = assign_test_district(d, V["test_district"]["bbox_wgs84"]).to_numpy() & (d.area == "main").to_numpy()
    lock = d.area.isin(exp["locked_test"]).to_numpy()
    xy = d[["x", "y"]].to_numpy()
    ok = ~lav & ~lock & far_from(xy, xy[lav | lock], V["buffer_m"])
    return d[ok].reset_index(drop=True), d[lock].reset_index(drop=True), groups


def columns(groups: dict[str, str], use) -> list[str]:
    return [c for c, g in groups.items() if g in use]


def near_greenstone(d: pd.DataFrame, metres: float) -> np.ndarray:
    """In greenstone or within `metres` of it. The signed edge distance is negative outside greenstone."""
    return (d.greenstone_edge_signed.to_numpy() > -metres) | (d.frac_greenstone.to_numpy() > 0)


def rule_rank_score(d: pd.DataFrame, seed: int) -> np.ndarray:
    return 1 - rank_fraction(geological_score(d), seed)


def inner_tune(tr: pd.DataFrame, rc: Recipe, cols, seed: int) -> dict:
    """Choose a setting on blocks held out inside the training land, so the reported folds are never used."""
    fold = assign_folds(tr, V["block_m"], 3, V["seed"] + 1).to_numpy()
    xy, pos, system = tr[["x", "y"]].to_numpy(), tr.pos.to_numpy(), tr.system.to_numpy()
    best = (-1.0, None)
    for p in SPACE[rc.kind]:
        r = np.full(len(tr), np.nan)
        for k in range(3):
            te = fold == k
            sub = ~te & far_from(xy, xy[te], V["buffer_m"])
            m = PUBagger(rc.kind, p, 3, rc.ratio, seed + k).fit(tr.loc[sub, cols], pos[sub], system[sub])
            r[te] = rank_fraction(m.predict(tr.loc[te, cols]), k)
        s = evaluate(-r, pos, system, n_boot=0)["capture_10"]
        if s > best[0]:
            best = (s, p)
    return best[1]


def fit(tr: pd.DataFrame, rc: Recipe, cols, seed: int, params: dict | None = None) -> PUBagger:
    params = next((p for p in (params, rc.params) if p is not None), None)
    params = tuned(rc.kind) if params is None else params
    boost = None
    if rc.quality == "size":  # 1 for no recorded resource, 2 for 1 t of gold, up to 6 for 31 t or more
        boost = 1.0 + np.minimum(np.log2(1 + tr.system_tonnes.to_numpy()), 5)
    elif rc.quality:
        boost = 1.0 + 2.0 * tr.pos_strict.to_numpy()
    strata = near_greenstone(tr, NEAR_M) if rc.sampler == "layered" else None
    m = PUBagger(rc.kind, params, rc.bags, rc.ratio, seed + rc.seed)
    return m.fit(tr[cols], tr.pos.to_numpy(), tr.system.to_numpy(), boost, strata=strata)


def bag_scores(tr: pd.DataFrame, held: pd.DataFrame, rc: Recipe, groups: dict, seed: int) -> np.ndarray:
    """Score of every bag for held-out land, before any ranking: one row per bag.

    With the greenstone gate, cells outside the gate sit below every cell inside it.
    """
    cols = columns(groups, rc.groups)
    if not rc.territory:
        tr = tr[tr.area == "main"]
    if rc.scramble:  # labels and their system ids move together, so camp sizes and weights stay the same
        i = np.random.default_rng(seed).permutation(len(tr))
        tr = tr.assign(**{c: tr[c].to_numpy()[i] for c in ("pos", "system", "pos_strict", "system_tonnes")
                          if c in tr})
    params = inner_tune(tr, rc, cols, seed) if rc.tune else None
    s = fit(tr, rc, cols, seed, params).predict_bags(held[cols])
    if rc.gate:  # cells in or near greenstone come first, ordered by a model that learned only there
        gt, gh = near_greenstone(tr, GATE_M), near_greenstone(held, GATE_M)
        s = s - 1.0
        s[:, gh] = fit(tr[gt], rc, cols, seed + 7, params).predict_bags(held.loc[gh, cols])
    return s


def smooth(d: pd.DataFrame, s: np.ndarray, metres: float) -> np.ndarray:
    """Mean score of the cells within `metres` east-west and north-south. Only the cells given are used.

    Gold sits in camps and along structures, so a lone high cell among low ones is more likely noise than a
    cell whose neighbours also score well. No label is used.
    """
    cell = CFG["grid"]["cell_size_m"]
    col = np.round((d.x.to_numpy() - d.x.min()) / cell).astype(int)
    row = np.round((d.y.max() - d.y.to_numpy()) / cell).astype(int)
    img, cnt = (np.zeros((row.max() + 1, col.max() + 1), "float64") for _ in range(2))
    img[row, col], cnt[row, col] = s, 1.0
    k = 2 * int(metres // cell) + 1
    num, den = (ndi.uniform_filter(a, k, mode="constant") for a in (img, cnt))
    return (num / np.maximum(den, 1e-12))[row, col]


def score_fold(tr: pd.DataFrame, held: pd.DataFrame, rc: Recipe, groups: dict, seed: int, k: int) -> np.ndarray:
    """Rank (share of held-out land at or above each cell; small is best) for one recipe on one fold."""
    s = bag_scores(tr, held, rc, groups, seed).mean(0)
    if rc.smooth_m:
        s = smooth(held, s, rc.smooth_m)
    if rc.rule_weight:
        s = (1 - rc.rule_weight) * (1 - rank_fraction(s, k)) + rc.rule_weight * rule_rank_score(held, k)
    return rank_fraction(s, k)


def paired_gain(d, a, b, area=0.10, n=2000, seed=0) -> dict:
    """Capture of a minus capture of b, with a block bootstrap interval."""
    p = d.pos.to_numpy() == 1
    t = pd.DataFrame({"a": a[p] <= area, "b": b[p] <= area, "s": d.system[p].to_numpy(), "k": block_id(d)[p]})
    s = t.groupby("s").agg(a=("a", "mean"), b=("b", "mean"), k=("k", "first"))
    by = [(v.a - v.b).to_numpy() for _, v in s.groupby("k")]
    rng = np.random.default_rng(seed)
    pick = rng.integers(0, len(by), (n, len(by)))
    tot, cnt = np.array([v.sum() for v in by]), np.array([len(v) for v in by])
    bs = tot[pick].sum(1) / cnt[pick].sum(1)
    return dict(gain=float((s.a - s.b).mean()), ci=[float(v) for v in np.percentile(bs, [2.5, 97.5])])


def summarise(test: pd.DataFrame, ranks: dict[str, np.ndarray], ref: str, fold: np.ndarray | None = None) -> dict:
    """Score every rank vector on all systems, on undeveloped deposits away from mines, and inside greenstone.

    Inside greenstone, cells are ranked again among greenstone cells of the same fold, because a rank is a
    share of one fold's held-out land and folds hold different amounts of greenstone.
    """
    out = {}
    gs = test.frac_greenstone.to_numpy() > 0.5
    fold = np.zeros(len(test), int) if fold is None else np.asarray(fold)

    def within(r):
        o = np.full(len(r), np.nan)
        for k in np.unique(fold):
            m = gs & (fold == k)
            o[m] = rank_fraction(-r[m], int(k))
        return o[gs]

    views = (("all", "pos", False), ("undeveloped", "undeveloped", False), ("inside_greenstone", "pos", True))
    for name, label, inside in views:
        t = test.assign(pos=test[label])
        t = t[gs] if inside else t
        ref_r = within(ranks[ref]) if inside else ranks[ref]
        rows = {}
        for n, r in ranks.items():
            rr = within(r) if inside else r
            e = evaluate(-rr, t.pos.to_numpy(), t.system.to_numpy(), block_id(t))
            keep = {k: e[k] for k in e if k.startswith("capture") or k in ("roc_auc", "pr_auc", "n_systems")}
            rows[n] = keep | dict(change=paired_gain(t, rr, ref_r))
        out[name] = rows
    return out


def cross_validate(recipes: dict[str, Recipe], d: pd.DataFrame, groups: dict, fold: np.ndarray | None = None,
                   test: pd.DataFrame | None = None, done: dict[str, np.ndarray] | None = None,
                   save=None) -> dict[str, np.ndarray]:
    """Out-of-fold ranks for every recipe. `test` (default: all of d) is the land being scored, fold its fold ids.

    `done` holds ranks from an earlier run: those recipes are not fitted again. `save(ranks)` is called after
    each fold of each recipe, so a stopped run loses little.
    """
    test = d if test is None else test
    fold = assign_folds(test, V["block_m"], V["folds"], V["seed"]).to_numpy() if fold is None else fold
    xy = d[["x", "y"]].to_numpy()
    ranks = {"A geological rule": np.full(len(test), np.nan)} | {n: np.full(len(test), np.nan) for n in recipes}
    ranks |= {n: r for n, r in (done or {}).items() if n in ranks and not np.isnan(r).any()}
    todo = [n for n in recipes if np.isnan(ranks[n]).any()]
    for k in range(V["folds"]):
        te = fold == k
        held = test[te]
        tr = d[far_from(xy, held[["x", "y"]].to_numpy(), V["buffer_m"])]
        if set(tr.system[tr.system >= 0]) & set(held.system[held.system >= 0]):
            raise RuntimeError("a gold system is split between training and test land")
        ranks["A geological rule"][te] = rank_fraction(geological_score(held), k)
        for n in todo:
            t0 = time.time()
            ranks[n][te] = score_fold(tr, held, recipes[n], groups, V["seed"] % 1000 + 100 * k, k)
            log.info("fold %d %s: %.0f s", k, n, time.time() - t0)
        if save:
            save(ranks)
    return ranks


def blend(ranks: dict[str, np.ndarray], members: list[str], fold: np.ndarray, weights=None) -> np.ndarray:
    """Average rank of several models, ranked again inside each fold. Equal parts unless weights are given."""
    w = np.ones(len(members)) if weights is None else np.asarray(weights, float)
    s = sum(wi * (1 - ranks[m]) for wi, m in zip(w, members, strict=True)) / w.sum()
    out = np.full(len(s), np.nan)
    for k in np.unique(fold):
        out[fold == k] = rank_fraction(s[fold == k], int(k))
    return out
