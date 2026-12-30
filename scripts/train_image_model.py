"""Model E: train and score the image model on the same folds as the tree models.

Usage: train_image_model.py image | wide_only | scrambled | report | fresh
Each fold is saved when done, so a stopped run carries on where it left off.
`fresh` scores the two unseen districts without reading their gold labels; train_models.py fresh uses the result.
"""
import json
import logging
import sys
import time

import numpy as np
import pandas as pd

from earthmine import config
from earthmine.features.images import Views
from earthmine.training import experiment as ex
from earthmine.training.images import DEVICE, ImageModel
from earthmine.validation.metrics import capture, rank_fraction
from earthmine.validation.splits import assign_folds, far_from

log = logging.getLogger("images")
V = ex.V
HOME = config.PROCESSED / "image_scores"
MEMBERS, MOST_PASSES = 3, 10
# The wide picture is 9.6 km across. Two cells 13.6 km apart cannot share a pixel, even on the diagonal.
BUFFER = 13_600
NAMES = {"image": "image model", "wide_only": "image model, wide view only", "scrambled": "control: scrambled"}


def table():
    d, _, _ = ex.split_locked()
    return d, assign_folds(d, V["block_m"], V["folds"], V["seed"]).to_numpy()


def arrays(t):
    return t.x.to_numpy(), t.y.to_numpy(), t.pos.to_numpy(), t.system.to_numpy()


def inner_check(held, rng):
    """Share of held-out training systems in the best 10% of a land sample."""
    p, u = held[held.pos == 1], held[held.pos == 0]
    s = pd.concat([p, u.iloc[rng.choice(len(u), min(8000, len(u)), replace=False)]])
    x, y, pos, system = arrays(s)

    def score(m):
        z = m.predict(x, y)
        cut = np.quantile(z[pos == 0], 0.90)
        return float(pd.Series(z[pos == 1] > cut).groupby(system[pos == 1]).mean().mean())
    return score


def choose_length(tr, views, seed, close):
    """Pick the number of passes on blocks held out inside the training land only."""
    inner = assign_folds(tr, V["block_m"], 7, seed + 1).to_numpy() == 0
    rest = tr[far_from(tr[["x", "y"]].to_numpy(), tr.loc[inner, ["x", "y"]].to_numpy(), BUFFER)]
    check = inner_check(tr[inner], np.random.default_rng(seed))
    return ImageModel(views, seed + 50, close).fit(*arrays(rest), MOST_PASSES, check)


def members(tr, x, y, views, seed, close, length, n, k=0):
    """Average rank from n networks that differ only in their starting weights."""
    out = np.zeros(len(x))
    for m in range(n):
        t0 = time.time()
        net = ImageModel(views, seed + m, close)
        net.fit(*arrays(tr), length, planned=MOST_PASSES)
        t1 = time.time()
        out += rank_fraction(net.predict(x, y), k)
        log.info("member %d: train %.0f s, score %.0f s", m, t1 - t0, time.time() - t1)
    return out / n


def train_fold(d, fold, k, name, views):
    seed, close = V["seed"] % 1000 + 100 * k, name != "wide_only"
    te = fold == k
    tr = d[far_from(d[["x", "y"]].to_numpy(), d.loc[te, ["x", "y"]].to_numpy(), BUFFER)]
    assert not set(tr.system[tr.system >= 0]) & set(d.system[te & (d.system >= 0).to_numpy()])
    if name == "scrambled":
        mix = np.random.default_rng(seed).permutation(len(tr))
        tr = tr.assign(pos=tr.pos.to_numpy()[mix], system=tr.system.to_numpy()[mix])
        length = MOST_PASSES // 2
    else:
        best, length = choose_length(tr, views, seed, close)
        log.info("fold %d %s: %d passes chosen, inner score %.3f", k, name, length, best)
    r = members(tr, d.x.to_numpy()[te], d.y.to_numpy()[te], views, seed, close, length,
                1 if name == "scrambled" else MEMBERS, k)
    return rank_fraction(-r, k), length


def run(name):
    d, fold = table()
    views = Views()
    HOME.mkdir(parents=True, exist_ok=True)
    log.info("device: %s", DEVICE)
    for k in range(V["folds"]):
        dest = HOME / f"{name}_{k}.npy"
        if not dest.exists():
            r, length = train_fold(d, fold, k, name, views)
            (HOME / f"{name}_{k}.json").write_text(json.dumps(dict(passes=length)), encoding="utf-8")
            np.save(dest, r)
        r, t = np.load(dest), d[fold == k]
        log.info("fold %d %s done: all %.3f undeveloped %.3f", k, name, *(
            capture(r, t[c].to_numpy(), t.system.to_numpy(), 0.10) for c in ("pos", "undeveloped")))


def collect(name, fold):
    r = np.full(len(fold), np.nan)
    for k in range(V["folds"]):
        r[fold == k] = np.load(HOME / f"{name}_{k}.npy")
    return r


def report():
    d, fold = table()
    rule = np.full(len(d), np.nan)
    for k in range(V["folds"]):
        rule[fold == k] = rank_fraction(ex.geological_score(d[fold == k]), k)
    ranks = {"A geological rule": rule}
    for name, label in NAMES.items():
        if (HOME / f"{name}_{V['folds'] - 1}.npy").exists():
            ranks[label] = collect(name, fold)
    out = dict(device=DEVICE, buffer_m=BUFFER, scores=ex.summarise(d, ranks, "A geological rule", fold),
               passes={n: [json.loads((HOME / f"{n}_{k}.json").read_text(encoding="utf-8"))["passes"]
                           for k in range(V["folds"])] for n in NAMES if (HOME / f"{n}_0.json").exists()})
    keep = {v: r for v, r in ranks.items() if v.startswith("image")}
    pd.DataFrame(keep).assign(area=d.area.to_numpy(), cell_id=d.cell_id.to_numpy()).to_parquet(
        HOME / "image_ranks.parquet")
    (config.REPORTS / "results_image_model.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    for g, rows in out["scores"].items():
        print(f"\n{g} ({next(iter(rows.values()))['n_systems']} systems)")
        for n, r in rows.items():
            c, ci = r["change"], r["capture_10_ci"]
            print(f"  {n:30s} top1 {100 * r['capture_1']:4.1f} top5 {100 * r['capture_5']:4.1f} top10 "
                  f"{100 * r['capture_10']:5.1f}% ({100 * ci[0]:.0f}-{100 * ci[1]:.0f})  against the rule "
                  f"{100 * c['gain']:+5.1f} ({100 * c['ci'][0]:+.1f} to {100 * c['ci'][1]:+.1f})")


def fresh(name="image"):
    """Scores for the two unseen districts. Their labels are not read here."""
    exp = ex.CFG["expansion"]
    old, _ = ex.load(["main", *exp["train"], *exp["locked_test"]])
    new, _ = ex.load(list(exp["fresh_test"]))
    tr = old[far_from(old[["x", "y"]].to_numpy(), new[["x", "y"]].to_numpy(), BUFFER)].reset_index(drop=True)
    lengths = [json.loads((HOME / f"{name}_{k}.json").read_text(encoding="utf-8"))["passes"]
               for k in range(V["folds"])]
    length = int(np.median(lengths))  # the usual length chosen during development
    r = members(tr, new.x.to_numpy(), new.y.to_numpy(), Views(), V["seed"] % 1000, name != "wide_only", length,
                MEMBERS)
    pd.DataFrame({"area": new.area.to_numpy(), "cell_id": new.cell_id.to_numpy(), "score": 1 - r}).to_parquet(
        HOME / "fresh_scores.parquet")
    log.info("fresh districts scored: %d cells, %d passes", len(new), length)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s: %(message)s", datefmt="%H:%M:%S")
    stage = sys.argv[1]
    dict(report=report, fresh=fresh).get(stage, lambda: run(stage))()
