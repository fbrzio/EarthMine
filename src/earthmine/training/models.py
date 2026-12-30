"""Models A-D. B-D use positive-unlabelled bagging: each bag sees the positives plus a fresh random
sample of unlabelled cells, so no cell is ever declared barren.
"""
from __future__ import annotations

import os
from concurrent.futures import ThreadPoolExecutor

import lightgbm as lgb
import numpy as np
import pandas as pd
import xgboost as xgb
from catboost import CatBoostClassifier
from sklearn.decomposition import PCA
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis, QuadraticDiscriminantAnalysis
from sklearn.ensemble import (
    AdaBoostClassifier,
    ExtraTreesClassifier,
    HistGradientBoostingClassifier,
    IsolationForest,
    RandomForestClassifier,
)
from sklearn.kernel_approximation import Nystroem
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import BernoulliNB, GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import KBinsDiscretizer, QuantileTransformer
from sklearn.svm import LinearSVC
from sklearn.tree import DecisionTreeClassifier

SPACE = {
    "random_forest": [dict(min_samples_leaf=a, max_features=b) for a in (5, 20, 60) for b in (0.15, 0.35)],
    "xgboost": [dict(max_depth=d, learning_rate=0.05, n_estimators=n, min_child_weight=m)
                for d, n, m in ((3, 150, 5), (3, 400, 20), (5, 150, 20), (5, 300, 60), (7, 200, 60), (2, 400, 5))],
    "lightgbm": [dict(num_leaves=v, learning_rate=0.05, n_estimators=n, min_child_samples=m)
                 for v, n, m in ((7, 150, 50), (7, 400, 200), (15, 200, 200), (31, 150, 100), (31, 300, 400),
                                 (4, 400, 50))],
}


FORESTS = ("random_forest", "extra_trees")  # these use every core while training, so their bags run in turn


def scaled(seed: int):
    """Every feature on the same bell-shaped scale. Needed by models that measure distance or fit straight lines."""
    return QuantileTransformer(n_quantiles=200, output_distribution="normal", subsample=50_000, random_state=seed)


def zoo(seed: int) -> dict:
    """Model types beyond B, C and D, each with one sensible published-default setting (not tuned)."""
    s = seed
    return {
        "extra_trees": lambda: ExtraTreesClassifier(150, min_samples_leaf=5, max_features=0.15, n_jobs=-1,
                                                    random_state=s),
        "hist_gradient_boosting": lambda: HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05,
                                                                         max_leaf_nodes=15, l2_regularization=5,
                                                                         random_state=s),
        "catboost": lambda: CatBoostClassifier(iterations=400, depth=6, learning_rate=0.05, thread_count=4,
                                               random_seed=s, verbose=0, allow_writing_files=False),
        "adaboost": lambda: AdaBoostClassifier(DecisionTreeClassifier(max_depth=2), n_estimators=200,
                                               learning_rate=0.5, random_state=s),
        "decision_tree": lambda: DecisionTreeClassifier(min_samples_leaf=50, random_state=s),
        "logistic_regression": lambda: make_pipeline(scaled(s), LogisticRegression(alpha=10, max_iter=500)),
        "logistic_l1": lambda: make_pipeline(scaled(s), LogisticRegression(alpha=50, l1_ratio=1.0, solver="saga",
                                                                         max_iter=300, random_state=s)),
        "linear_svm": lambda: make_pipeline(scaled(s), LinearSVC(C=0.01, random_state=s)),
        "kernel_svm": lambda: make_pipeline(scaled(s), Nystroem(gamma=0.005, n_components=400, random_state=s),
                                            LinearSVC(C=0.1, random_state=s)),
        "nearest_neighbours": lambda: make_pipeline(scaled(s), PCA(20, random_state=s),
                                                    KNeighborsClassifier(50, weights="distance", n_jobs=4)),
        "naive_bayes": lambda: make_pipeline(scaled(s), GaussianNB()),
        "weights_of_evidence": lambda: make_pipeline(
            KBinsDiscretizer(8, encode="onehot", strategy="quantile", subsample=None), BernoulliNB(alpha=5)),
        "linear_discriminant": lambda: make_pipeline(scaled(s), LinearDiscriminantAnalysis(shrinkage="auto",
                                                                                         solver="lsqr")),
        "quadratic_discriminant": lambda: make_pipeline(scaled(s), QuadraticDiscriminantAnalysis(reg_param=0.5)),
        "neural_network": lambda: make_pipeline(scaled(s), MLPClassifier((128, 64), alpha=1e-2, batch_size=256,
                                                                         early_stopping=True, max_iter=60,
                                                                         random_state=s)),
        "one_class_gold_only": lambda: IsolationForest(n_estimators=300, random_state=s, n_jobs=4),
        "xgboost_ranking": lambda: xgb.XGBRanker(objective="rank:pairwise", tree_method="hist", max_depth=3,
                                                 n_estimators=300, learning_rate=0.05, subsample=0.7,
                                                 colsample_bytree=0.5, reg_lambda=5, n_jobs=4, random_state=s),
    }


class Wrapped:
    """Gives any model the two calls the bagger uses. Row weights become a weighted redraw of the rows."""

    def __init__(self, kind: str, seed: int):
        self.kind, self.seed, self.est = kind, seed, zoo(seed)[kind]()

    def fit(self, A, y, sample_weight=None):
        rng = np.random.default_rng(self.seed)
        w = np.ones(len(y)) if sample_weight is None else np.asarray(sample_weight, float)
        i = rng.choice(len(y), len(y), p=w / w.sum())
        A, y = A[i], y[i]
        if self.kind == "one_class_gold_only":  # learns what gold ground looks like; never sees other land
            self.est.fit(A[y == 1])
        elif self.kind == "xgboost_ranking":  # pairs are formed inside random groups of about 200 rows
            g = np.sort(rng.integers(0, max(1, len(y) // 200), len(y)))
            o = np.argsort(g, kind="stable")
            self.est.fit(A[o], y[o], qid=g)
        else:
            self.est.fit(A, y)
        return self

    def predict_proba(self, A):
        e = self.est
        if self.kind == "one_class_gold_only":
            s = e.score_samples(A)
        elif self.kind == "xgboost_ranking":
            s = e.predict(A)
        elif hasattr(e, "predict_proba"):
            s = e.predict_proba(A)[:, 1]
        else:
            s = e.decision_function(A)
        return np.c_[-s, s]  # only the order of the second column is used


def make(kind: str, params: dict, seed: int):
    if kind == "random_forest":
        return RandomForestClassifier(n_estimators=150, n_jobs=-1, random_state=seed, **params)
    if kind == "xgboost":
        return xgb.XGBClassifier(tree_method="hist", subsample=0.7, colsample_bytree=0.5, reg_lambda=5, n_jobs=4,
                                 random_state=seed, **params)
    if kind == "lightgbm":
        return lgb.LGBMClassifier(subsample=0.7, subsample_freq=1, colsample_bytree=0.5, reg_lambda=5, n_jobs=4,
                                  random_state=seed, verbose=-1, **params)
    if kind in zoo(seed):
        return Wrapped(kind, seed)
    raise ValueError(kind)


class PUBagger:
    def __init__(self, kind: str, params: dict, bags: int = 10, ratio: int = 5, seed: int = 0):
        self.kind, self.params, self.bags, self.ratio, self.seed = kind, params, bags, ratio, seed
        self.models: list = []

    def _matrix(self, X: pd.DataFrame) -> np.ndarray:
        return X.fillna(self.median).to_numpy(np.float32)

    def _threads(self) -> int:
        """Bags run side by side. A forest takes one core per bag when predicting; boosters take four each."""
        cores = os.cpu_count() or 4
        return max(1, min(self.bags, cores if self.kind in FORESTS else cores // 4))

    def fit(self, X: pd.DataFrame, pos: np.ndarray, system: np.ndarray, boost: np.ndarray | None = None,
            strata: np.ndarray | None = None) -> PUBagger:
        """boost: optional weight per row for positives, such as how trustworthy each label is.
        strata: optional True/False per row. Each bag then takes half of its unlabelled cells from each side,
        so the model sees as much look-alike barren ground (for example greenstone without gold) as easy ground.
        """
        p, u = np.flatnonzero(pos == 1), np.flatnonzero(pos == 0)
        self.median = X.median()  # training rows only
        A = self._matrix(X)
        size = pd.Series(system[p]).map(pd.Series(system[p]).value_counts()).to_numpy()
        wp = 1 / np.sqrt(size)  # large camps count more than small ones, but not in proportion to cells
        if boost is not None:
            wp = wp * boost[p]
        wp *= len(p) / wp.sum()
        rng = np.random.default_rng(self.seed)
        n = min(len(u), self.ratio * len(p))
        pools = [u] if strata is None else [q for q in (u[strata[u]], u[~strata[u]]) if len(q)]
        draws = [np.concatenate([rng.choice(q, min(len(q), n // len(pools)), replace=False) for q in pools])
                 for _ in range(self.bags)]  # drawn in order, so the result does not depend on thread timing

        def one(b: int):
            s = draws[b]
            idx = np.r_[p, s]
            y = np.r_[np.ones(len(p)), np.zeros(len(s))].astype(int)
            w = np.r_[wp, np.full(len(s), len(p) / len(s))]
            return make(self.kind, self.params, self.seed + b).fit(A[idx], y, sample_weight=w)

        if self.kind in FORESTS:  # a forest already uses every core while it trains
            self.models = [one(b) for b in range(self.bags)]
        else:
            with ThreadPoolExecutor(self._threads()) as ex:
                self.models = list(ex.map(one, range(self.bags)))
        return self

    def predict_bags(self, X: pd.DataFrame) -> np.ndarray:
        A = self._matrix(X)

        def one(m):
            if self.kind == "random_forest":
                m.n_jobs = 1  # trees are then added in a fixed order, so the same input gives the same bits
            return m.predict_proba(A)[:, 1]

        with ThreadPoolExecutor(self._threads()) as ex:
            return np.stack(list(ex.map(one, self.models)))

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        return self.predict_bags(X).mean(0)


# Model A. Weights were set from the general orogenic-gold model before any label was used, and are not tuned.
RULES = {
    "in greenstone": (0.25, lambda d: d.frac_greenstone),
    "near a fault or shear zone": (0.20, lambda d: np.exp(-d.dist_fault / 1500)),
    "near a major structure": (0.15, lambda d: np.exp(-d.dist_major_fault / 4000)),
    "dense structural network": (0.10, lambda d: (d.fault_density_2500 / 0.08).clip(0, 1)),
    "near a lithological contact": (0.10, lambda d: np.exp(-d.dist_contact / 500)),
    "near mafic intrusive or BIF host": (
        0.10, lambda d: np.exp(-np.minimum(d.dist_mafic_intrusive, d.dist_bif_chert) / 1000)),
    "near a late basin": (0.05, lambda d: np.exp(-d.dist_late_basin / 4000)),
    "near a fold axis": (0.05, lambda d: np.exp(-d.dist_fold_axis / 1500)),
}


def geological_score(d: pd.DataFrame) -> np.ndarray:
    return sum(w * f(d).to_numpy(float) for w, f in RULES.values())


BASELINES = {
    "random": lambda d: np.random.default_rng(7).random(len(d)),
    "greenstone_only": lambda d: d.frac_greenstone.to_numpy(),
    "distance_to_fault": lambda d: -d.dist_fault.to_numpy(),
    "distance_to_major_fault": lambda d: -d.dist_major_fault.to_numpy(),
    "greenstone_then_fault": lambda d: (d.frac_greenstone > 0.5).to_numpy() * 1e6 - d.dist_fault.to_numpy(),
    "exploration_density": lambda d: d.bias_drill_density.to_numpy(),
}
