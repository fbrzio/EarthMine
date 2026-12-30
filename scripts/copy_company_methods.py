"""Copies of four published methods, scored like every other model here. Plan: docs/methods.md.

Usage: copy_company_methods.py sensore | yilgarn | pretrain | drilled | replay | report
"""
import json
import logging
import sys
import time

import geopandas as gpd
import numpy as np
import pandas as pd
import torch
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from train_image_model import HOME, table
from train_models import ranks_path, show

from earthmine import config
from earthmine.features.images import CRS, Views
from earthmine.features.images import FINE as FINE_PX
from earthmine.features.images import HOME as LAYERS
from earthmine.features.images import WIDE as WIDE_PX
from earthmine.training import experiment as ex
from earthmine.training.copies import (
    DEVICE,
    MaskedMaps,
    bf16,
    label_net,
    likely_barren,
    small_patch_net,
    train_classifier,
)
from earthmine.training.labels import gold_sites
from earthmine.training.models import make
from earthmine.validation.metrics import rank_fraction
from earthmine.validation.splits import far_from

log = logging.getLogger("copies")
V, REFERENCE = ex.V, "B random forest"
SEED, FOLDS, ROCKS = V["seed"] % 1000, V["folds"], slice(4, 13)


def tuned_forest():
    return ex.tuned("random_forest")


def greenfield_columns():
    """The same inputs as the tree models in the comparison."""
    return ex.columns(ex.split_locked()[2], ex.GREEN)


def folds(d, fold):
    xy = d[["x", "y"]].to_numpy()
    for k in range(FOLDS):
        te = fold == k
        yield k, te, far_from(xy, xy[te], V["buffer_m"])


def wide_layers():
    m = json.loads((LAYERS / "meta.json").read_text(encoding="utf-8"))
    return np.load(LAYERS / "wide.npy", mmap_mode="r"), m


def at(a, m, x, y, px=WIDE_PX):
    r, c = ((m["y1"] - y) / px).astype(int), ((x - m["x0"]) / px).astype(int)
    return a[r.clip(0, a.shape[0] - 1), c.clip(0, a.shape[1] - 1)]


# --- SensOre-style: very many variables, keep the best 112 ---------------------------------------------------
def many_variables(d):
    w, m = wide_layers()
    x, y, out = d.x.to_numpy(), d.y.to_numpy(), {}
    for j, n in enumerate(m["channels"]):
        a, means = np.float32(w[j]), {}
        for r in (500, 1000, 2000, 4000, 8000):
            size = max(3, int(2 * r / WIDE_PX) | 1)
            mean = ndi.uniform_filter(a, size, mode="nearest")
            var = ndi.uniform_filter(a * a, size, mode="nearest") - mean ** 2
            means[r] = mean
            out[f"{n}_mean_{r}"] = at(mean, m, x, y)
            out[f"{n}_spread_{r}"] = np.sqrt(np.maximum(at(var, m, x, y), 0))
            if r > 500:
                out[f"{n}_contrast_{r}"] = out[f"{n}_mean_500"] - out[f"{n}_mean_{r}"]
        for s in (2000, 4000):
            for side, dx, dy in (("n", 0, s), ("e", s, 0), ("s", 0, -s), ("w", -s, 0)):
                out[f"{n}_{side}_{s}"] = at(means[1000], m, x + dx, y + dy)
        if j < 4:
            for r in (500, 1000, 2000, 4000):
                gy, gx = np.gradient(means[r])
                out[f"{n}_slope_{r}"] = at(np.hypot(gx, gy), m, x, y)
        else:
            dist = ndi.distance_transform_edt(a < 0.5).astype("float32") * WIDE_PX
            out[f"{n}_distance"] = at(np.minimum(dist, 30000), m, x, y)
    return pd.DataFrame(out).astype("float32")


def sensore(d, fold):
    old = greenfield_columns()
    X = pd.concat([d[old].astype("float32"), many_variables(d)], axis=1)
    log.info("%d variables made", X.shape[1])
    pos, system, strict = d.pos.to_numpy(), d.system.to_numpy(), d.pos_strict.to_numpy()
    p = tuned_forest()
    rank, kept = np.full(len(d), np.nan), []
    for k, te, tr in folds(d, fold):
        t0, rng, i = time.time(), np.random.default_rng(SEED + k), np.flatnonzero(tr)
        g = i[pos[i] == 1]
        s = np.r_[g, rng.choice(i[pos[i] == 0], 5 * len(g), replace=False)]
        w = np.r_[np.ones(len(g)), np.full(5 * len(g), 0.2)]
        first = make("random_forest", p, SEED + k).fit(X.iloc[s].fillna(X.iloc[s].median()), pos[s], sample_weight=w)
        best = list(X.columns[np.argsort(-first.feature_importances_)[:112]])
        t = X.loc[tr, best].assign(pos=pos[tr], system=system[tr], pos_strict=strict[tr], area="all")
        mod = ex.fit(t, ex.Recipe(groups=frozenset({"use"}), quality=True), best, SEED + 100 * k)
        rank[te] = rank_fraction(mod.predict(X.loc[te, best]), k)
        kept.append(best)
        log.info("fold %d: %.0f s, top variables %s", k, time.time() - t0, best[:5])
    n = pd.Series(sum(kept, [])).value_counts()
    return {"SensOre-style": rank}, dict(variables=X.shape[1], kept=112, kept_in_every_fold=int((n == FOLDS).sum()),
                                         new_among_kept=float(np.mean([v not in old for v in sum(kept, [])])))


# --- Yilgarn image network, University of Queensland and Curtin ----------------------------------------------
def bilinear(a, m, x, y, px):
    c, r = (x - m["x0"]) / px - 0.5, (m["y1"] - y) / px - 0.5
    c0, r0 = np.floor(c).astype(int), np.floor(r).astype(int)
    f, g = (c - c0).astype("float32"), (r - r0).astype("float32")
    return (a[r0, c0] * (1 - f) * (1 - g) + a[r0, c0 + 1] * f * (1 - g)
            + a[r0 + 1, c0] * (1 - f) * g + a[r0 + 1, c0 + 1] * f * g)


class Squares:
    """28 x 28 pixel squares at 5 m, so each square is 140 m wide."""

    def __init__(self):
        w, self.m = wide_layers()
        self.rock = np.float32(w[ROCKS])
        self.main = self.rock.argmax(0).astype("int8")
        self.main[self.rock.max(0) <= 0] = -1
        faults = np.float32(w[self.m["channels"].index("faults")])
        edge = (self.main != np.roll(self.main, 1, 0)) | (self.main != np.roll(self.main, 1, 1))

        def closeness(b):
            return 1 - np.minimum(ndi.distance_transform_edt(~b).astype("float32") * WIDE_PX, 10000) / 10000
        dens = ndi.uniform_filter(faults, 13, mode="nearest")
        self.flat = [closeness(faults > 0), closeness(edge), self.unit(dens), self.unit(np.float32(w[2]))]
        self.mag = np.load(LAYERS / "fine.npy", mmap_mode="r")[1]
        self.weight = None

    @staticmethod
    def unit(a):
        lo, hi = np.quantile(a[::9, ::9], (0.001, 0.999))
        return ((a - lo) / (hi - lo)).clip(0, 1)

    def learn_rocks(self, x, y, lx, ly):
        """Gold density per rock type, relative to its share of land, from the given gold sites and land."""
        gold = np.bincount(at(self.main, self.m, x, y) + 1, minlength=10)[1:]
        land = np.bincount(at(self.main, self.m, lx, ly) + 1, minlength=10)[1:]
        r = gold / np.maximum(land, 1)
        self.weight = np.tensordot((r / r.max()).astype("float32"), self.rock, 1)

    def cut(self, x, y):
        o = (np.arange(28) - 13.5) * 5
        px = (x[:, None, None] + o[None, None, :]).repeat(28, 1)
        py = (y[:, None, None] - o[None, :, None]).repeat(28, 2)
        mag = (bilinear(self.mag, self.m, px, py, FINE_PX) + 8) / 16
        return np.stack([*(bilinear(a, self.m, px, py, WIDE_PX) for a in (self.weight, *self.flat)), mag],
                        1).astype("float32")


def shifted(x, y):
    s = np.array([(a, b) for a in (-35, 0, 35) for b in (-35, 0, 35)])
    return (x[:, None] + s[:, 0]).ravel(), (y[:, None] + s[:, 1]).ravel()


def yilgarn(d, fold, passes=20):
    g = pd.concat([pd.DataFrame(dict(x=s.geometry.x, y=s.geometry.y)) for s in (
        gold_sites(CRS, a) for a in d.area.unique())]).drop_duplicates()
    near, cell = cKDTree(d[["x", "y"]].to_numpy()).query(g.to_numpy())
    g, cell = g[near < 400], cell[near < 400]
    gx, gy, x, y = g.x.to_numpy(), g.y.to_numpy(), d.x.to_numpy(), d.y.to_numpy()
    land = np.flatnonzero(cKDTree(g.to_numpy()).query(np.c_[x, y])[0] > 1000)
    sq = Squares()

    def windows(gold, barren):
        a, b = shifted(gx[gold], gy[gold]), shifted(x[barren], y[barren])
        return np.r_[a[0], b[0]], np.r_[a[1], b[1]], np.r_[np.ones(len(a[0])), np.zeros(len(b[0]))].astype(int)

    def learn(wx, wy, t, seed):
        torch.manual_seed(seed)
        data = np.concatenate([sq.cut(wx[i], wy[i]).astype("float16") for i in np.array_split(np.arange(len(wx)), 40)])
        net = small_patch_net(6)
        return train_classifier(net, lambda i: torch.from_numpy(data[i].astype("float32")), len(t), t, passes, seed)

    @torch.inference_mode()
    def gold_score(net, wx, wy):
        out = []
        for i in np.array_split(np.arange(len(wx)), max(1, len(wx) // 4096)):
            with bf16():
                out.append(net(torch.from_numpy(sq.cut(wx[i], wy[i])).to(DEVICE)).float().cpu())
        o = torch.cat(out).numpy()
        return o[:, 1] - o[:, 0]

    rng = np.random.default_rng(SEED)
    sq.learn_rocks(gx, gy, x, y)  # the paper's way: weights from all gold, and windows split at random
    wx, wy, t = windows(np.arange(len(g)), rng.choice(land, len(g), replace=False))
    mix = rng.permutation(len(t))
    a, b = mix[:int(0.7 * len(t))], mix[int(0.7 * len(t)):]
    net = learn(wx[a], wy[a], t[a], SEED)
    paper = float(((gold_score(net, wx[b], wy[b]) > 0) == t[b]).mean())
    log.info("scored the paper's way: accuracy %.3f on %d squares", paper, len(b))
    rank, hits = np.full(len(d), np.nan), []
    for k, te, tr in folds(d, fold):
        t0, tl, hl = time.time(), land[tr[land]], land[te[land]]
        gi, hi = np.flatnonzero(tr[cell]), np.flatnonzero(te[cell])
        sq.learn_rocks(gx[gi], gy[gi], x[tr], y[tr])
        net = learn(*windows(gi, rng.choice(tl, len(gi), replace=False)), SEED + k)
        hx, hy, ht = windows(hi, rng.choice(hl, len(hi), replace=False))
        hits.append((gold_score(net, hx, hy) > 0) == ht)
        rank[te] = rank_fraction(gold_score(net, x[te], y[te]), k)
        log.info("fold %d: %.0f s, accuracy on new land %.3f", k, time.time() - t0, hits[-1].mean())
    return {"Yilgarn image network": rank}, dict(
        gold_sites=len(g), squares=len(t), accuracy_random_split=paper,
        accuracy_new_land=float(np.concatenate(hits).mean()), accuracy_by_fold=[float(h.mean()) for h in hits])


# --- Map pretraining, GFM4MPM ---------------------------------------------------------------------------------
def pretrain(d, fold, views=400_000, batch=256):
    v, x, y = Views(), d.x.to_numpy(), d.y.to_numpy()
    torch.manual_seed(SEED)
    rng, net = np.random.default_rng(SEED), MaskedMaps(v.wide.shape[0]).to(DEVICE)
    steps, dest, info = views // batch, HOME / "pretrained_maps.npy", {}
    if not dest.exists():
        opt = torch.optim.AdamW(net.parameters(), 1.5e-3, weight_decay=0.05)
        plan = torch.optim.lr_scheduler.OneCycleLR(opt, 1.5e-3, total_steps=steps, pct_start=0.1)
        t0, err = time.time(), []
        scaler = torch.amp.GradScaler(DEVICE, enabled=DEVICE == "cuda")
        for n in range(steps):
            i = rng.integers(0, len(x), batch)
            w = torch.from_numpy(v.cut(x[i], y[i], WIDE_PX)).to(DEVICE)
            with bf16():
                loss, plain = net(w)
            opt.zero_grad()
            scaler.scale(loss).backward()
            scaler.unscale_(opt)
            torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0)
            scaler.step(opt)
            scaler.update()
            plan.step()
            err.append(loss.item() / plain.item())
            if n % 250 == 0 or n == steps - 1:
                log.info("step %d of %d: error %.3f of a blank guess, %.0f s", n, steps, np.mean(err[-50:]),
                         time.time() - t0)
        info["error_against_blank_guess"] = float(np.mean(err[-50:]))
        net.eval()
        z = np.empty((len(x), 256), "float16")
        with torch.inference_mode(), bf16():
            for i in range(0, len(x), 2048):
                part = torch.from_numpy(v.cut(x[i:i + 2048], y[i:i + 2048], WIDE_PX)).to(DEVICE)
                z[i:i + 2048] = net.describe(part).float().cpu().numpy()
        np.save(dest, z)
        log.info("described %d cells after %.0f s", len(x), time.time() - t0)
    z0 = np.float32(np.load(dest))
    pos, system, rank = d.pos.to_numpy(), d.system.to_numpy(), np.full(len(d), np.nan)
    for k, te, tr in folds(d, fold):
        t0, i, out = time.time(), np.flatnonzero(tr), 0
        z = (z0 - z0[i].mean(0)) / (z0[i].std(0) + 1e-6)  # scaled with this fold's training rows only
        barren, g = i[likely_barren(z[i], pos[i], 0.10, SEED + k)], i[pos[i] == 1]
        chance = 1 / np.sqrt(pd.Series(system[g]).map(pd.Series(system[g]).value_counts()).to_numpy())
        for m in range(5):
            rng = np.random.default_rng(SEED + 10 * k + m)
            s = np.r_[rng.choice(g, 20_000, p=chance / chance.sum()), rng.choice(barren, 60_000, replace=False)]
            torch.manual_seed(SEED + 10 * k + m)
            mod = train_classifier(label_net(z.shape[1]), lambda j, s=s, z=z: torch.from_numpy(z[s[j]]), len(s),
                                   pos[s], 5, SEED + m, classes=False)
            with torch.inference_mode():
                out = out + mod(torch.from_numpy(z[te]).to(DEVICE)).squeeze(1).float().cpu().numpy()
        rank[te] = rank_fraction(out, k)
        log.info("fold %d: %.0f s", k, time.time() - t0)
    return {"map pretraining": rank}, info


# --- Earth AI-style: failed drilling as examples of barren land --------------------------------------------------
def drilled(d, fold, bags=10, holes=3):
    cols, p = greenfield_columns(), tuned_forest()
    h = gpd.read_parquet(config.PROCESSED / "drillhole_collars.parquet", columns=["target_commodity", "geometry"])
    h = h[h.target_commodity.fillna("").str.contains("gold|au\\b", case=False)].to_crs(CRS)
    xy, main = d[["x", "y"]].to_numpy(), (d.area == "main").to_numpy()
    far, cell = cKDTree(xy).query(np.c_[h.geometry.x, h.geometry.y], distance_upper_bound=360)
    count = np.bincount(cell[np.isfinite(far)], minlength=len(d))
    s = gold_sites(CRS, "main")
    empty = main & (count >= holes) & (cKDTree(np.c_[s.geometry.x, s.geometry.y]).query(xy)[0] > 1000)
    empty &= d.pos.to_numpy() == 0
    log.info("%d gold holes, %d cells drilled without recorded gold", len(h), empty.sum())
    pos, system, X = d.pos.to_numpy(), d.system.to_numpy(), d[cols].astype("float32")
    rank = np.full(len(d), np.nan)
    for k, te, tr in folds(d, fold):
        t0, med, out = time.time(), X[tr].median(), 0
        g, u, e = (np.flatnonzero(tr & m) for m in (pos == 1, pos == 0, empty))
        size = pd.Series(system[g]).map(pd.Series(system[g]).value_counts()).to_numpy()
        w = (1 + 2 * d.pos_strict.to_numpy()[g]) / np.sqrt(size)
        w *= len(g) / w.sum()
        rng, T = np.random.default_rng(SEED + 100 * k), X[te].fillna(med)
        for b in range(bags):
            half = 5 * len(g) // 2
            q = np.r_[rng.choice(u, half, replace=False), rng.choice(e, half, replace=len(e) < half)]
            i, wt = np.r_[g, q], np.r_[w, np.full(len(q), len(g) / len(q))]
            m = make("random_forest", p, SEED + 100 * k + b).fit(X.iloc[i].fillna(med), pos[i], sample_weight=wt)
            out = out + m.predict_proba(T)[:, 1]
        rank[te] = rank_fraction(out, k)
        log.info("fold %d: %.0f s", k, time.time() - t0)
    return {"learns from failed drilling": rank}, dict(gold_holes=len(h), drilled_without_gold=int(empty.sum()))


# --- KoBold-style replay: check some land, learn, choose again ------------------------------------------------
def replay(d, fold, rounds=5, budget=0.10, bags=6):
    cols, p = greenfield_columns(), tuned_forest()
    pos, system = d.pos.to_numpy(), d.system.to_numpy()
    X = d[cols].astype("float32")
    plans = {n: np.zeros(len(d), bool) for n in ("one fixed map", "update each round", "update and explore")}

    def scores(tr, te, checked, seed):
        g, u = np.flatnonzero(tr & (pos == 1)), np.flatnonzero(tr & (pos == 0))
        new, miss = np.flatnonzero(checked & (pos == 1)), np.flatnonzero(checked & (pos == 0))
        a = np.r_[g, new]
        size = pd.Series(system[a]).map(pd.Series(system[a]).value_counts()).to_numpy()
        w = (1 + 2 * d.pos_strict.to_numpy()[a]) / np.sqrt(size)
        w = w * np.r_[np.ones(len(g)), np.full(len(new), 3.0)]  # finds on this ground count three times
        w *= len(a) / w.sum()
        rng, med, out = np.random.default_rng(seed), X[tr].median(), []
        T = X[te].fillna(med)
        for b in range(bags):
            s = rng.choice(u, 5 * len(a), replace=False)
            q = rng.choice(miss, min(len(miss), len(a)), replace=False)
            i = np.r_[a, s, q]
            wt = np.r_[w, np.full(len(s), len(a) / len(s)), np.full(len(q), 0.5 * len(a) / max(len(q), 1))]
            m = make("random_forest", p, seed + b).fit(X.iloc[i].fillna(med), pos[i], sample_weight=wt)
            out.append(m.predict_proba(T)[:, 1])
        return np.stack(out)

    for k, te, tr in folds(d, fold):
        t0, ti = time.time(), np.flatnonzero(te)
        start, step = scores(tr, te, np.zeros(len(d), bool), SEED + 100 * k), int(budget * len(ti) / rounds)
        plans["one fixed map"][ti[np.argsort(-start.mean(0), kind="stable")[:step * rounds]]] = True
        for name, explore in (("update each round", 0.0), ("update and explore", 0.2)):
            s, done = start, plans[name]
            for r in range(rounds):
                if r:
                    s = scores(tr, te, done & te, SEED + 100 * k + 10 * r)
                n_new = int(explore * step)
                for value, n in ((s.mean(0), step - n_new), (s.std(0), n_new)):
                    value = np.where(done[ti], -np.inf, value)
                    done[ti[np.argsort(-value, kind="stable")[:n]]] = True
        log.info("fold %d: %.0f s, systems reached %s", k, time.time() - t0, {
            n: round(float(pd.Series(c[te & (pos == 1)]).groupby(system[te & (pos == 1)]).max().mean()), 3)
            for n, c in plans.items()})
    t, res, rng = d.assign(block=ex.block_id(d)), {}, np.random.default_rng(0)
    for label in ("pos", "undeveloped"):
        s = t[t[label] == 1]
        hit = pd.DataFrame({n: c[s.index] for n, c in plans.items()}).groupby(s.system.to_numpy()).max().astype(float)
        by = [h.to_numpy() for _, h in hit.groupby(s.groupby("system").block.first().loc[hit.index].to_numpy())]
        boot = np.array([np.concatenate([by[i] for i in rng.integers(0, len(by), len(by))]).mean(0)
                         for _ in range(1000)])
        gain = 100 * (boot - boot[:, :1])
        res["all" if label == "pos" else label] = dict(n_systems=len(hit), plans={n: dict(
            reached=float(100 * hit[n].mean()), gain=float(100 * (hit[n] - hit["one fixed map"]).mean()),
            ci=[float(v) for v in np.quantile(gain[:, j], (0.025, 0.975))]) for j, n in enumerate(hit)})
    return {}, res


def report():
    d, fold = table()
    old = pd.read_parquet(ranks_path("compare"))
    assert (old.cell_id.to_numpy() == d.cell_id.to_numpy()).all() and (old.area.to_numpy() == d.area.to_numpy()).all()
    ranks = {REFERENCE: old[REFERENCE].to_numpy()}
    if (HOME / "image_ranks.parquet").exists():
        ranks["image model"] = pd.read_parquet(HOME / "image_ranks.parquet")["image model"].to_numpy()
    out = {}
    for s in ("sensore", "yilgarn", "pretrain", "drilled", "replay"):
        f = HOME / f"copy_{s}.json"
        if f.exists():
            out[s] = json.loads(f.read_text(encoding="utf-8"))
        if (f := HOME / f"copy_{s}.parquet").exists():
            ranks |= {c: v.to_numpy() for c, v in pd.read_parquet(f).items()}

    def blend(names):
        b = sum(ranks[n] for n in names)
        r = np.empty(len(d))
        for k in range(FOLDS):
            r[fold == k] = rank_fraction(-b[fold == k], k)
        return r
    singles = [n for n in ranks if n != REFERENCE]
    mixes = {f"reference + {n}": blend([REFERENCE, n]) for n in singles}
    team = [REFERENCE, "image model", "SensOre-style", "map pretraining"]
    if all(n in ranks for n in team):
        mixes["all together"] = blend(team)
    out["scores"] = ex.summarise(d, ranks | mixes, REFERENCE, fold)
    (config.REPORTS / "results_company_methods.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    show(out)
    print(json.dumps({k: v for k, v in out.items() if k != "scores"}, indent=1))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s: %(message)s", datefmt="%H:%M:%S")
    stage = sys.argv[1]
    if stage == "report":
        report()
    else:
        HOME.mkdir(parents=True, exist_ok=True)
        data, fold_no = table()
        stages = dict(sensore=sensore, yilgarn=yilgarn, pretrain=pretrain, drilled=drilled, replay=replay)
        ranks, info = stages[stage](data, fold_no)
        if ranks:
            pd.DataFrame(ranks).to_parquet(HOME / f"copy_{stage}.parquet")
        (HOME / f"copy_{stage}.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
        log.info("done: %s", json.dumps(info))
