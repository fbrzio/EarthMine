"""The prospectivity map for every study area, with uncertainty, data coverage and the reasons behind each score.

Every cell is scored by models that saw no gold label within the buffer distance of it. The models of the five
folds are put on one scale and the whole map is ranked once, so a score of 0.98 means "in the best 2% of all land".

Usage: make_map.py           after the fresh-district test: its land is then used as training data elsewhere
       make_map.py --draft   before the test: the fresh districts are scored but never trained on
"""
from __future__ import annotations

import datetime
import json
import logging
import sys
import time
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
import rasterio
import shap

sys.path.insert(0, str(Path(__file__).parent))
from train_models import COMPARE, RULE, final_recipe

from earthmine import config
from earthmine.features.build import union_grid
from earthmine.features.names import describe
from earthmine.training import experiment as ex
from earthmine.training.models import geological_score
from earthmine.validation.metrics import rank_fraction
from earthmine.validation.splits import assign_folds, far_from

matplotlib.use("Agg")
import matplotlib.pyplot as plt

log = logging.getLogger("map")
V = ex.V
PREDICTIONS = config.ROOT / "outputs" / "predictions"
EXPLAIN_SHARE, KEEP, SAMPLE = 0.04, 8, 400  # cells explained per fold, reasons kept per cell, cells for importance
DISCLAIMER = ("Draft for research. Relative ranking only: not a probability of discovery, a resource estimate "
              "or a drill target.")


def land(draft: bool):
    """Every cell of every area on one grid, and which cells may be used for training."""
    exp = ex.CFG["expansion"]
    d, groups = ex.load(list(config.areas()))
    g = union_grid()
    d["cell_id"] = g.index(d.x.to_numpy(), d.y.to_numpy())
    d = d.drop_duplicates("cell_id").reset_index(drop=True)  # area boxes overlap by a few cells at their edges
    usable = ~d.area.isin(exp.get("fresh_test", {})).to_numpy() if draft else np.ones(len(d), bool)
    return d, groups, g, usable


def parts(name, rc, members):
    """The models behind the final score: (label, recipe). The rule has no recipe."""
    if not members:
        return [(name, rc)]
    out = []
    for m in members:
        if m == RULE:
            out.append((m, None))
        elif m in COMPARE or m == name:
            out.append((m, COMPARE.get(m, rc)))
        else:
            raise SystemExit(f"The final blend has the member '{m}', which this script cannot score for the map.")
    return out


def reasons(model, X: pd.DataFrame, kind: str) -> np.ndarray:
    """How much each feature pushed each cell's score up or down, from one bag of the model."""
    A = X.fillna(model.median).to_numpy(np.float32)
    v = shap.TreeExplainer(model.models[0]).shap_values(A, approximate=kind == "random_forest", check_additivity=False)
    return np.asarray(v[1] if isinstance(v, list) else (v[..., 1] if np.ndim(v) == 3 else v), "float32")


def main(draft: bool):
    if not draft and not (config.REPORTS / "results_models_fresh.json").exists():
        raise SystemExit("Run `train_models.py fresh` first, or use --draft: the full map trains on the fresh "
                         "districts, so they must be tested before it is made.")
    name, rc, members = final_recipe()
    comps = parts(name, rc, members)
    d, groups, g, usable = land(draft)
    fold = assign_folds(d, V["block_m"], V["folds"], V["seed"]).to_numpy()
    xy = d[["x", "y"]].to_numpy()
    trees = [(n, r) for n, r in comps if r is not None]
    first, cols = trees[0][1], ex.columns(groups, trees[0][1].groups)
    raw = {n: np.full((r.bags, len(d)), np.nan, "float32") for n, r in trees}
    ood, why, sample = np.zeros(len(d), "float32"), [], []
    rng = np.random.default_rng(0)
    for k in range(V["folds"]):
        t0, te = time.time(), fold == k
        held = d[te]
        tr = d[usable & far_from(xy, held[["x", "y"]].to_numpy(), V["buffer_m"])]
        if set(tr.system[tr.system >= 0]) & set(held.system[held.system >= 0]):
            raise RuntimeError("a gold system is split between training and scored land")
        seed = V["seed"] % 1000 + 100 * k
        for n, r in trees:
            raw[n][:, te] = ex.bag_scores(tr, held, r, groups, seed)
        q = tr[cols].quantile([0.001, 0.999])
        x = held[cols]
        ood[te] = ((x < q.iloc[0]) | (x > q.iloc[1])).mean(axis=1).to_numpy()
        # Reasons: one more bag of the first model, for the best-scoring cells of this fold and a random sample.
        m = ex.fit(tr, first, cols, seed, first.params or ex.tuned(first.kind))
        s = raw[trees[0][0]][:, te].mean(0)
        top = np.flatnonzero(s >= np.quantile(s, 1 - EXPLAIN_SHARE))
        some = rng.choice(len(held), min(SAMPLE, len(held)), replace=False)
        why.append((held.cell_id.to_numpy()[top], x.iloc[top], reasons(m, x.iloc[top], first.kind)))
        sample.append((x.iloc[some], reasons(m, x.iloc[some], first.kind)))
        log.info("fold %d: %d cells scored from %d training cells, %.0f s", k, te.sum(), len(tr), time.time() - t0)

    # One scale for the whole map: each model's score becomes "share of land it beats", then the models are mixed.
    rule_q = 1 - rank_fraction(geological_score(d), 0)
    mix = np.zeros(len(d))
    for n, r in comps:
        if r is None:
            mix += rule_q
            continue
        s = raw[n].mean(0)
        q = 1 - rank_fraction(ex.smooth(d, s, r.smooth_m) if r.smooth_m else s, 0)
        if r.rule_weight:
            q = 1 - rank_fraction((1 - r.rule_weight) * q + r.rule_weight * rule_q, 0)
        mix += q
    score = 1 - rank_fraction(mix, 0)
    bag_ranks = np.concatenate([np.stack([rank_fraction(b, 1) for b in raw[n]]) for n, _ in trees])
    spread = bag_ranks.std(0)
    coverage = 1 - d[cols].isna().mean(axis=1).to_numpy()
    version = f"{name} | {first.kind} | {datetime.date.today().isoformat()}{' | draft' if draft else ''}"
    out = d[["cell_id", "area", "x", "y", "lon", "lat"]].assign(
        score=score, bag_rank_std=spread, ood_share=ood, coverage=coverage, model=first.kind, model_version=version)
    PREDICTIONS.mkdir(parents=True, exist_ok=True)
    out.to_parquet(PREDICTIONS / "prospectivity_500m.parquet")

    # Reasons for the best 2% of the map: the strongest pushes up or down for each cell.
    ids = np.concatenate([a for a, _, _ in why])
    X, S = pd.concat([b for _, b, _ in why]), np.concatenate([c for _, _, c in why])
    keep = np.isin(ids, out.cell_id[out.score >= 0.98])
    ids, X, S = ids[keep], X[keep], S[keep]
    order = np.argsort(-np.abs(S), axis=1)[:, :KEEP]
    rows = np.repeat(np.arange(len(ids)), KEEP)
    feat = np.array(cols)[order.ravel()]
    ev = pd.DataFrame({"cell_id": ids[rows], "feature": feat, "label": [describe(f) for f in feat],
                       "group": [groups[f] for f in feat], "value": X.to_numpy(float)[rows, order.ravel()],
                       "contribution": S[rows, order.ravel()]})
    ev.to_parquet(PREDICTIONS / "evidence_500m.parquet")

    Xs, Ss = pd.concat([a for a, _ in sample]), np.concatenate([b for _, b in sample])
    imp = pd.DataFrame({"feature": cols, "label": [describe(c) for c in cols], "group": [groups[c] for c in cols],
                        "mean_abs_contribution": np.abs(Ss).mean(0),
                        "direction": [np.corrcoef(Xs[c].rank(), Ss[:, i])[0, 1] for i, c in enumerate(cols)]})
    imp = imp.sort_values("mean_abs_contribution", ascending=False).round(4)
    imp.to_csv(config.REPORTS / "feature_importance.csv", index=False)

    config.MAPS.mkdir(parents=True, exist_ok=True)
    imgs = {}
    for n, a in (("prospectivity", score), ("uncertainty", spread), ("out_of_distribution", ood),
                 ("coverage", coverage)):
        im = np.full(g.nrow * g.ncol, np.nan, "float32")
        im[out.cell_id.to_numpy()] = a
        imgs[n] = im.reshape(g.nrow, g.ncol)
        with rasterio.open(config.MAPS / f"{n}_500m.tif", "w", driver="GTiff", height=g.nrow, width=g.ncol, count=1,
                           dtype="float32", crs=g.crs, transform=g.transform, nodata=np.nan, compress="deflate") as r:
            r.write(imgs[n], 1)
    ext = [v / 1000 for v in (g.x0, g.x0 + g.ncol * g.cell, g.y1 - g.nrow * g.cell, g.y1)]
    fig, ax = plt.subplots(1, 3, figsize=(20, 11), constrained_layout=True)
    for a, n, t, cm in ((ax[0], "prospectivity", "Relative prospectivity (1 = best land)", "viridis"),
                        (ax[1], "prospectivity", "Same, with known gold cells in red", "viridis"),
                        (ax[2], "uncertainty", "Disagreement between model bags", "magma")):
        h = a.imshow(imgs[n], extent=ext, cmap=cm, interpolation="nearest")
        a.set(title=t, xlabel="Easting, km (GDA2020 / MGA 51)")
        fig.colorbar(h, ax=a, shrink=0.6)
    p = d[d.pos == 1]
    ax[1].plot(p.x / 1000, p.y / 1000, "r.", ms=0.8)
    ax[1].set(xlim=ext[:2], ylim=ext[2:])
    fig.suptitle(DISCLAIMER)
    fig.savefig(config.MAPS / "prospectivity_draft.png", dpi=80)

    hit = d.pos.to_numpy() == 1
    summary = dict(model_version=version, recipe=name, blend=members, draft=draft, cells=len(d),
                   areas=d.area.value_counts().to_dict(), features=len(cols),
                   known_gold_cells_in_top={f"{int(a * 100)}%": float((score[hit] >= 1 - a).mean())
                                            for a in (0.01, 0.02, 0.05, 0.10)},
                   note="Known gold in the top share is counted by cell here, with every cell scored out of fold. "
                        "The honest scores, counted by gold system, are in results_models_*.json.",
                   cells_outside_training_range=float((ood > 0.05).mean()), explained_cells=int(len(ids)))
    (config.REPORTS / "map_summary.json").write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=1))
    print(imp.head(15).to_string(index=False))


if __name__ == "__main__":
    config.setup_logging()
    main("--draft" in sys.argv[1:])
