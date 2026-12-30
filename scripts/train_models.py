"""Train and compare the models on the four training districts, then try ways to raise the score.

Usage: train_models.py compare    models A to D on the same folds, each tuned inside its training land
       train_models.py improve    feature and training ideas, measured against the best of B to D
       train_models.py blend      model F: blends of the models (reads the image model's ranks if they exist)
       train_models.py robust     the chosen recipe again on shifted and resized blocks
       train_models.py rehearse   the fresh stage on a district that is already used up
       train_models.py fresh      the chosen recipe, once, on the two districts no model has seen
Every stage saves its ranks, so a stopped run carries on, and writes outputs/reports/results_models_<stage>.json.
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
from earthmine.training import experiment as ex
from earthmine.training.experiment import CHEM_FIXED, CORE, EVERYTHING, GREEN, SAMPLING, SHAPE, Recipe, V
from earthmine.training.models import geological_score
from earthmine.validation.metrics import rank_fraction
from earthmine.validation.splits import assign_folds, far_from

log = logging.getLogger("models")
RULE = "A geological rule"
COMPARE = {  # every model sees the greenfield feature set unless its name says otherwise
    "B random forest": Recipe(kind="random_forest", tune=True),
    "C xgboost": Recipe(kind="xgboost", tune=True),
    "D lightgbm": Recipe(kind="lightgbm", tune=True),
    "control: scrambled labels": Recipe(kind="random_forest", scramble=True),
    "core features only": Recipe(groups=CORE, kind="random_forest"),
    "earlier recipe, with surface chemistry (stored 66.3%)": Recipe(groups=EVERYTHING, kind="random_forest",
                                                                   quality=True),
}
G_SHAPE = GREEN | SHAPE
EVIDENCE = ("evidence: surface chemistry", "evidence: chemistry + shape", "control: sampling pattern only")


def improve_recipes(kind: str) -> dict[str, Recipe]:
    """Ideas fixed before any of them was run. The first entry is the reference.

    Entries in EVIDENCE use where and what past explorers sampled. They are reported, but cannot be chosen
    for the greenfield model.
    """
    def r(**kw):
        return Recipe(kind=kind, **kw)
    return {
        "reference": r(),
        "+ shape: all": r(groups=G_SHAPE),
        "+ shape: magnetic and gravity edges": r(groups=GREEN | {"shape_geophysics"}),
        "+ shape: fault bends": r(groups=GREEN | {"shape_structure"}),
        "+ shape: rock contrasts": r(groups=GREEN | {"shape_geology"}),
        "layered unlabelled land": r(sampler="layered"),
        "greenstone gate": r(gate=True),
        "half rule, half model": r(rule_weight=0.5),
        "quarter rule": r(rule_weight=0.25),
        "more bags (25), wider sample (10x)": r(bags=25, ratio=10),
        "trusted labels count more": r(quality=True),
        "shape + layered": r(groups=G_SHAPE, sampler="layered"),
        "shape + layered + quarter rule": r(groups=G_SHAPE, sampler="layered", rule_weight=0.25),
        "shape + gate": r(groups=G_SHAPE, gate=True),
        "smoothed over 1 km": r(smooth_m=1000),
        "smoothed over 2 km": r(smooth_m=2000),
        "shape + smoothed 1 km": r(groups=G_SHAPE, smooth_m=1000),
        "shape + layered + smoothed 1 km": r(groups=G_SHAPE, sampler="layered", smooth_m=1000),
        "luck: other seed": r(seed=5000),
        "evidence: surface chemistry": r(groups=GREEN | CHEM_FIXED),
        "evidence: chemistry + shape": r(groups=G_SHAPE | CHEM_FIXED),
        "control: sampling pattern only": r(groups=SAMPLING),
    }


def evidence_recipes(kind: str) -> dict[str, Recipe]:
    """The "all evidence" models: greenfield features plus company drilling and assays. Fixed before any was run.

    None of these can replace the greenfield model. Deposits are found by drilling, so assays near a known
    deposit partly restate the label; the controls show how much of a gain is only "where people drilled".
    """
    def r(groups):
        return Recipe(kind=kind, groups=frozenset(groups))
    w = ex
    return {
        "reference": Recipe(kind=kind),
        "+ surface pathfinders (no gold)": r(GREEN | {"wamex_surface_chem"}),
        "+ drillhole pathfinders (no gold)": r(GREEN | {"wamex_drill_chem"}),
        "+ all pathfinders (no gold assays)": r(GREEN | w.WAMEX_CHEM),
        "+ surface gold": r(GREEN | {"wamex_surface_gold"}),
        "+ drillhole gold": r(GREEN | {"wamex_drill_gold"}),
        "ALL EVIDENCE": r(GREEN | w.WAMEX),
        "all evidence, no drillhole gold": r(GREEN | w.WAMEX - {"wamex_drill_gold"}),
        "control: + drilling and sampling pattern": r(GREEN | w.WAMEX_PATTERN),
        "control: pattern only": r(w.WAMEX_PATTERN),
        "control: gold assays only": r(w.WAMEX_GOLD),
        "control: all evidence, scrambled labels": Recipe(kind=kind, groups=frozenset(GREEN | w.WAMEX), scramble=True),
    }


def evidence():
    d, _, groups = ex.split_locked()
    kind = final_recipe()[1].kind
    out, _, _ = run("evidence", evidence_recipes(kind), d, groups, "reference")
    out |= dict(model=kind, note="All-evidence models use past drilling and assays. Reported apart from the "
                                 "greenfield model and never chosen in its place.")
    save("evidence", out)
    show(out)


def ranks_path(stage):
    return config.PROCESSED / f"model_ranks_{stage}.parquet"


def run(stage, recipes, d, groups, ref):
    """Cross-validate with a saved-ranks cache, then score against `ref`."""
    fold = assign_folds(d, V["block_m"], V["folds"], V["seed"]).to_numpy()
    p = ranks_path(stage)
    done = {}
    if p.exists():
        old = pd.read_parquet(p)
        if len(old) == len(d) and (old.cell_id.to_numpy() == d.cell_id.to_numpy()).all():
            done = {c: old[c].to_numpy() for c in old if c not in ("cell_id", "area", "fold")}

    def save(ranks):
        pd.DataFrame(ranks).assign(cell_id=d.cell_id.to_numpy(), area=d.area.to_numpy(), fold=fold).to_parquet(p)

    ranks = ex.cross_validate(recipes, d, groups, fold, done=done, save=save)
    out = dict(cells=len(d), features={n: len(ex.columns(groups, rc.groups)) for n, rc in recipes.items()},
               scores=ex.summarise(d, ranks, ref, fold))
    for n, m in out["scores"]["all"].items():
        with mlflow.start_run(run_name=f"{stage}: {n}"):
            mlflow.log_params(dict(stage=stage, recipe=n))
            und = out["scores"]["undeveloped"][n]
            mlflow.log_metrics({f"all_{k}": v for k, v in m.items() if isinstance(v, int | float)} | {
                f"undeveloped_{k}": v for k, v in und.items() if isinstance(v, int | float)})
    return out, ranks, fold


def save(stage, out):
    (config.REPORTS / f"results_models_{stage}.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")


def show(out):
    for view, rows in out["scores"].items():
        print(f"\n{view} (systems: {next(iter(rows.values()))['n_systems']})")
        for n, r in rows.items():
            c, ci = r["change"], r["capture_10_ci"]
            print(f"  {n:42s} top1 {100 * r['capture_1']:4.1f}  top5 {100 * r['capture_5']:4.1f}  top10 "
                  f"{100 * r['capture_10']:5.1f}% ({100 * ci[0]:.0f}-{100 * ci[1]:.0f})  change "
                  f"{100 * c['gain']:+5.1f} ({100 * c['ci'][0]:+.1f} to {100 * c['ci'][1]:+.1f})", flush=True)


def best_kind() -> str:
    """The tree model with the best top-10% capture on all systems in the comparison."""
    s = json.loads((config.REPORTS / "results_models_compare.json").read_text(encoding="utf-8"))["scores"]["all"]
    name = max(("B random forest", "C xgboost", "D lightgbm"), key=lambda n: s[n]["capture_10"])
    return COMPARE[name].kind


def passes(scores, name, ref="reference") -> bool:
    """The rule fixed in the plan: a clear gain on one group and no more than 1 point lost on the other."""
    a, u = scores["all"][name]["change"], scores["undeveloped"][name]["change"]
    return (a["ci"][0] > 0 and u["gain"] >= -0.01) or (u["ci"][0] > 0 and a["gain"] >= -0.01)


def compare():
    d, _, groups = ex.split_locked()
    out, _, _ = run("compare", COMPARE, d, groups, "B random forest")
    save("compare", out)
    show(out)


def improve():
    d, _, groups = ex.split_locked()
    kind = best_kind()
    out, _, _ = run("improve", improve_recipes(kind), d, groups, "reference")
    ok = [n for n in out["scores"]["all"] if n not in ("reference", RULE, "luck: other seed", *EVIDENCE)
          and passes(out["scores"], n)]
    out |= dict(model=kind, passed_rule=ok)
    # Among recipes that pass, take the best on undeveloped deposits; with none, keep the reference.
    out["chosen"] = max(ok, key=lambda n: out["scores"]["undeveloped"][n]["capture_10"]) if ok else "reference"
    save("improve", out)
    show(out)
    print("passed the rule:", ok, "\nchosen:", out["chosen"])


def blend():
    d, _, groups = ex.split_locked()
    fold = assign_folds(d, V["block_m"], V["folds"], V["seed"]).to_numpy()
    imp = json.loads((config.REPORTS / "results_models_improve.json").read_text(encoding="utf-8"))
    ranks = {}
    for stage in ("compare", "improve"):
        t = pd.read_parquet(ranks_path(stage))
        assert (t.cell_id.to_numpy() == d.cell_id.to_numpy()).all()
        ranks |= {c: t[c].to_numpy() for c in t if c not in ("cell_id", "area", "fold")}
    best = imp["chosen"]
    members = {"F1 the three tree models": ["B random forest", "C xgboost", "D lightgbm"],
               "F2 trees + rule": ["B random forest", "C xgboost", "D lightgbm", RULE],
               "F3 chosen recipe + rule": [best, RULE]}
    img = config.PROCESSED / "image_scores" / "image_ranks.parquet"
    if img.exists():
        t = pd.read_parquet(img).set_index(["area", "cell_id"]).reindex(
            pd.MultiIndex.from_arrays([d.area, d.cell_id])).reset_index(drop=True)
        for c in t:
            ranks[f"E {c}"] = t[c].to_numpy()
        e = "E image model" if "E image model" in ranks else next(c for c in ranks if c.startswith("E "))
        members |= {"F4 chosen recipe + image model": [best, e], "F5 chosen + image + rule": [best, e, RULE],
                    "F6 trees + image": ["B random forest", "C xgboost", "D lightgbm", e]}
    keep = {n: ranks[n] for n in [best, RULE, "B random forest", "C xgboost", "D lightgbm",
                                  *[c for c in ranks if c.startswith("E ")]]}
    for n, m in members.items():
        keep[n] = ex.blend(ranks, m, fold)
    out = dict(members=members, reference=best, scores=ex.summarise(d, keep, best, fold))
    ok = [n for n in members if passes(out["scores"], n, best)]
    out |= dict(passed_rule=ok, chosen=max(ok, key=lambda n: out["scores"]["undeveloped"][n]["capture_10"])
                if ok else best)
    pd.DataFrame(keep).assign(cell_id=d.cell_id.to_numpy(), area=d.area.to_numpy(), fold=fold).to_parquet(
        ranks_path("blend"))
    save("blend", out)
    show(out)
    print("passed the rule:", ok, "\nchosen:", out["chosen"])


ZOO = {  # label -> model kind. Each uses one standard setting, 5 bags and the greenfield features.
    "Extra trees": "extra_trees", "Histogram gradient boosting": "hist_gradient_boosting", "CatBoost": "catboost",
    "AdaBoost": "adaboost", "Single decision tree": "decision_tree", "Logistic regression": "logistic_regression",
    "Sparse logistic regression (L1)": "logistic_l1", "Linear support vector machine": "linear_svm",
    "Kernel support vector machine": "kernel_svm", "Nearest neighbours": "nearest_neighbours",
    "Naive Bayes": "naive_bayes", "Weights of evidence": "weights_of_evidence",
    "Linear discriminant": "linear_discriminant", "Quadratic discriminant": "quadratic_discriminant",
    "Neural network (tabular)": "neural_network", "One-class (gold ground only)": "one_class_gold_only",
    "XGBoost with ranking loss": "xgboost_ranking",
}


def zoo():
    """Twenty model types on the same folds. B, C, D and E come from the earlier stages."""
    d, _, groups = ex.split_locked()
    fold = assign_folds(d, V["block_m"], V["folds"], V["seed"]).to_numpy()
    recipes = {n: Recipe(kind=k, params={}, bags=5) for n, k in ZOO.items()}
    p, done = ranks_path("zoo"), {}
    if p.exists():
        old = pd.read_parquet(p)
        done = {c: old[c].to_numpy() for c in old if c not in ("cell_id", "area", "fold")}

    def keep(r):
        pd.DataFrame(r).assign(cell_id=d.cell_id.to_numpy(), area=d.area.to_numpy(), fold=fold).to_parquet(p)

    ranks = ex.cross_validate(recipes, d, groups, fold, done=done, save=keep)
    t = pd.read_parquet(ranks_path("blend"))
    assert (t.cell_id.to_numpy() == d.cell_id.to_numpy()).all()
    ranks |= {c: t[c].to_numpy() for c in ("B random forest", "C xgboost", "D lightgbm", "E image model") if c in t}
    out = dict(cells=len(d), settings="one standard setting per model, 5 bags; B, C, D tuned inside each fold",
               scores=ex.summarise(d, ranks, "C xgboost", fold))
    save("zoo", out)
    show(out)


def final_recipe():
    """The recipe that the improve and blend stages chose: (name, Recipe, blend members or None)."""
    imp = json.loads((config.REPORTS / "results_models_improve.json").read_text(encoding="utf-8"))
    rc = improve_recipes(imp["model"])[imp["chosen"]]
    p = config.REPORTS / "results_models_blend.json"
    b = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    members = b.get("members", {}).get(b.get("chosen"))
    return imp["chosen"], rc, members


def robust():
    """Does the gain survive other block layouts? Blocks of 25, 40 and 60 km, and the 40 km grid shifted by half."""
    d, _, groups = ex.split_locked()
    name, rc, _ = final_recipe()
    recipes = {"reference": improve_recipes(rc.kind)["reference"], name: rc}
    out = {}
    for label, block, shift in (("40 km blocks, shifted 20 km", 40000, 20000), ("25 km blocks", 25000, 0),
                                ("60 km blocks", 60000, 0)):
        moved = d.assign(x=d.x + shift, y=d.y + shift)
        fold = assign_folds(moved, block, V["folds"], V["seed"]).to_numpy()
        ranks = ex.cross_validate(recipes, d, groups, fold)
        s = ex.summarise(d, ranks, "reference", fold)
        out[label] = {v: {n: dict(capture_10=s[v][n]["capture_10"], change=s[v][n]["change"]) for n in s[v]}
                      for v in s}
        save("robust", out)
        print(label, {v: {n: round(100 * s[v][n]["capture_10"], 1) for n in s[v]} for v in ("all", "undeveloped")},
              flush=True)


def fresh_recipes(rc: Recipe) -> dict[str, Recipe]:
    """Everything scored on the unseen districts. "MAIN" is the result that counts; the rest is for comparison."""
    return {"MAIN: chosen recipe": rc,
            "side: half rule, half model": Recipe(kind=rc.kind, rule_weight=0.5),
            "side: random forest": Recipe(kind="random_forest"),
            "side: lightgbm": Recipe(kind="lightgbm"),
            "side: logistic regression": Recipe(kind="logistic_regression", params={}, bags=5),
            "side: one-class, gold ground only": Recipe(kind="one_class_gold_only", params={}, bags=5),
            "side: core features only": Recipe(groups=CORE, kind=rc.kind)}


def fresh(rehearse: bool = False):
    """Plutonic-Peak Hill and Ravensthorpe, once. Trained on all earlier land, including the used locked districts.

    `rehearse` runs the same code on Agnew-Wiluna, which was used up long ago, so a bug cannot waste the real test.
    """
    exp = ex.CFG["expansion"]
    stage = "fresh_rehearsal" if rehearse else "fresh"
    if not rehearse and (config.REPORTS / "results_models_fresh.json").exists():
        raise SystemExit("The fresh districts have already been used. Their result stands.")
    name, rc, members = final_recipe()
    if members:
        raise SystemExit("The chosen recipe is a blend: add it to fresh_recipes first.")
    train = ["main", *exp["train"]] + ([] if rehearse else list(exp["locked_test"]))
    tests = list(exp["locked_test"] if rehearse else exp["fresh_test"])
    old, groups = ex.load(train)
    new, _ = ex.load(tests)
    new.loc[new.system >= 0, "system"] += 50_000_000  # never clash with the training areas' ids
    tr = old[far_from(old[["x", "y"]].to_numpy(), new[["x", "y"]].to_numpy(), V["buffer_m"])].reset_index(drop=True)
    seed, recipes = V["seed"] % 1000, fresh_recipes(rc)
    # Everything is fitted before anything is scored, so a crash cannot leave a half-seen result.
    raw = {n: ex.bag_scores(tr, new, r, groups, seed).mean(0) for n, r in recipes.items()}
    out = dict(chosen=name, main="MAIN: chosen recipe", train_cells=len(tr), train_areas=train, districts={})
    for area in (["both districts"] if len(tests) > 1 else []) + tests:
        m = np.ones(len(new), bool) if area == "both districts" else (new.area == area).to_numpy()
        t = new[m].reset_index(drop=True)
        rule = geological_score(t)
        ranks = {RULE: rank_fraction(rule, 0)}
        for n, r in recipes.items():
            s = raw[n][m]
            if r.rule_weight:
                s = (1 - r.rule_weight) * (1 - rank_fraction(s, 0)) + r.rule_weight * (1 - rank_fraction(rule, 0))
            ranks[n] = rank_fraction(s, 0)
        out["districts"][area] = dict(cells=len(t), scores=ex.summarise(t, ranks, RULE))
    save(stage, out)
    for area, v in out["districts"].items():
        print(f"\n=== {area}")
        show(v)


def evidence_districts():
    """The all-evidence model on three districts kept apart from training: Agnew-Wiluna, Plutonic-Peak Hill and
    Ravensthorpe. All three have been used before, so this is a second look for information, with recipes fixed
    in advance and nothing chosen from it. Trained on the main area and the three training districts only.
    """
    exp, kind = ex.CFG["expansion"], final_recipe()[1].kind
    tests = [*exp["locked_test"], *exp["fresh_test"]]
    old, groups = ex.load(["main", *exp["train"]])
    new, _ = ex.load(tests)
    new.loc[new.system >= 0, "system"] += 50_000_000
    tr = old[far_from(old[["x", "y"]].to_numpy(), new[["x", "y"]].to_numpy(), V["buffer_m"])].reset_index(drop=True)
    all_recipes, ref = evidence_recipes(kind), "greenfield model"
    recipes = {ref: all_recipes["reference"]} | {n: all_recipes[n] for n in (
        "ALL EVIDENCE", "all evidence, no drillhole gold", "control: + drilling and sampling pattern",
        "control: pattern only")}
    raw = {n: ex.bag_scores(tr, new, r, groups, V["seed"] % 1000).mean(0) for n, r in recipes.items()}
    out = dict(model=kind, train_cells=len(tr), train_areas=["main", *exp["train"]], districts={},
               note="Second look at districts already used once. Information only; nothing is chosen from it.")
    for area in ["all three districts", *tests]:
        m = np.ones(len(new), bool) if area == "all three districts" else (new.area == area).to_numpy()
        t = new[m].reset_index(drop=True)
        ranks = {RULE: rank_fraction(geological_score(t), 0)} | {n: rank_fraction(raw[n][m], 0) for n in recipes}
        out["districts"][area] = dict(cells=len(t), scores=ex.summarise(t, ranks, ref))
    save("evidence_districts", out)
    for area, v in out["districts"].items():
        print(f"\n=== {area}")
        show(v)


if __name__ == "__main__":
    config.setup_logging()
    mlflow.set_tracking_uri(f"sqlite:///{config.ROOT / 'mlflow.db'}")
    mlflow.set_experiment("gold_four_districts")
    stages = {"compare": compare, "improve": improve, "blend": blend, "zoo": zoo, "robust": robust, "fresh": fresh,
              "evidence": evidence, "evidence_districts": evidence_districts,
              "rehearse": lambda: fresh(rehearse=True)}
    stages[sys.argv[1]]()
