import numpy as np
import pandas as pd
import pytest

from earthmine import config
from earthmine.features.build import SURFACE_GROUPS, primary_columns
from earthmine.training.labels import link_systems
from earthmine.validation.metrics import capture, evaluate, rank_fraction
from earthmine.validation.splits import assign_folds, assign_test_district, far_from, iter_folds


@pytest.fixture
def cells():
    rng = np.random.default_rng(1)
    X, Y = np.meshgrid(np.arange(250, 100_000, 500.0), np.arange(250, 100_000, 500.0))
    d = pd.DataFrame({"x": X.ravel(), "y": Y.ravel()})
    d["lon"], d["lat"] = d.x / 1e5, d.y / 1e5
    pick = rng.choice(len(d), 400, replace=False)
    d["system"] = -1
    d.loc[pick, "system"] = link_systems(d.loc[pick, ["x", "y"]].to_numpy(), 1500)
    d["pos"] = (d.system >= 0).astype(int)
    return d


def test_no_system_spans_folds_and_buffer_holds(cells):
    fold = assign_folds(cells, 20_000, 5, seed=0)
    p = cells.system >= 0
    assert fold[p].groupby(cells.system[p]).nunique().max() == 1
    assert fold.nunique() == 5
    xy, seen = cells[["x", "y"]].to_numpy(), []
    for _, tr, te in iter_folds(cells, fold, 5000):
        assert not set(tr) & set(te)
        assert not set(cells.system[tr]) & set(cells.system[te]) - {-1}
        d = np.min(np.hypot(*(xy[tr][:, None] - xy[te][::97][None]).transpose(2, 0, 1)))
        assert d > 5000
        seen += list(te)
    assert sorted(seen) == list(range(len(cells)))


def test_test_district_takes_whole_systems(cells):
    t = assign_test_district(cells, (0.7, 0.0, 1.0, 0.4))
    assert not set(cells.system[t]) & set(cells.system[~t]) - {-1}
    assert t.sum() >= (cells.lon.between(0.7, 1) & cells.lat.between(0, 0.4)).sum()


def test_far_from():
    assert far_from(np.array([[0, 0], [10, 0]]), np.array([[0, 5]]), 6).tolist() == [False, True]


def test_capture_counts_systems_equally():
    rank = np.array([0.01, 0.5, 0.5, 0.5, 0.9])
    pos, system = np.array([1, 1, 1, 1, 0]), np.array([0, 1, 1, 1, -1])
    assert capture(rank, pos, system, 0.05) == 0.5


def test_random_score_captures_its_area(cells):
    m = evaluate(np.random.default_rng(0).random(len(cells)), cells.pos, cells.system)
    assert m["capture_10"] == pytest.approx(0.10, abs=0.05)
    assert m["roc_auc"] == pytest.approx(0.5, abs=0.05)
    assert rank_fraction(np.zeros(1000)).std() > 0.2  # ties spread out, not favoured


def test_excluded_groups_never_reach_primary():
    banned = config.load("resources/gold_orogenic.yaml")["excluded_from_primary"]
    groups = {f"x_{b}": b for b in banned} | {"dist_fault": "structure", "slope": "terrain"}
    assert primary_columns(groups) == ["dist_fault", "slope"]
    assert primary_columns(groups, include_surface=False) == ["dist_fault"]
    assert not SURFACE_GROUPS & set(banned)


def test_model_never_sees_test_labels(cells):
    """Changing labels in the held-out fold must not change that fold's scores."""
    from earthmine.training.models import PUBagger

    fold = assign_folds(cells, 20_000, 5, seed=0)
    _, tr, te = next(iter_folds(cells, fold, 5000))
    X = pd.DataFrame(np.random.default_rng(0).random((len(cells), 4)), columns=list("abcd"))
    p = dict(num_leaves=4, n_estimators=10)

    def run(pos):
        m = PUBagger("lightgbm", p, bags=2).fit(X.iloc[tr], pos[tr], cells.system.to_numpy()[tr])
        return m.predict(X.iloc[te])

    a = cells.pos.to_numpy()
    b = a.copy()
    b[te] = 1 - b[te]
    assert np.array_equal(run(a), run(b))


def test_tied_scores_get_their_expected_capture():
    """A yes/no score with 30% yes: the top 10% is a third of the yes cells, whatever the seed."""
    from earthmine.validation.metrics import evaluate
    score = np.r_[np.ones(300), np.zeros(700)]
    pos = np.zeros(1000, int)
    pos[:10] = 1
    m = evaluate(score, pos, np.arange(1000), n_boot=0)
    assert m["capture_10"] == pytest.approx(1 / 3)
    assert m["capture_1"] == pytest.approx(1 / 30)


def test_layered_bags_take_half_from_each_side_and_repeat_exactly():
    import pandas as pd

    from earthmine.training.models import PUBagger
    rng = np.random.default_rng(0)
    X = pd.DataFrame(rng.random((2000, 4)), columns=list("abcd"))
    pos = (np.arange(2000) < 40).astype(int)
    system = np.where(pos == 1, np.arange(2000) // 4, -1)
    strata = X.a.to_numpy() > 0.9  # a small side: about a tenth of the land
    seen = []
    for _ in range(2):
        m = PUBagger("random_forest", dict(min_samples_leaf=5, max_features=0.5), bags=2, ratio=2, seed=1)
        seen.append(m.fit(X, pos, system, strata=strata).predict(X))
    assert (seen[0] == seen[1]).all()  # same bits on a second run
    plain = PUBagger("random_forest", dict(min_samples_leaf=5, max_features=0.5), bags=2, ratio=2, seed=1)
    assert not (plain.fit(X, pos, system).predict(X) == seen[0]).all()  # the layers change the sample


def test_scrambled_labels_score_like_chance():
    import pandas as pd

    from earthmine.training import experiment as ex
    rng = np.random.default_rng(1)
    n = 6000
    d = pd.DataFrame({"x": rng.random(n) * 4e5, "y": rng.random(n) * 4e5, "f": rng.random(n)})
    d["pos"] = (d.f > 0.97).astype(int)  # gold depends fully on the one feature
    d["system"] = np.where(d.pos == 1, np.arange(n), -1)
    d["area"], d["pos_strict"] = "main", d.pos
    held, tr = d[d.x < 1e5].reset_index(drop=True), d[d.x > 1.2e5].reset_index(drop=True)
    p = dict(min_samples_leaf=5, max_features=1.0)
    real = ex.score_fold(tr, held, ex.Recipe(groups=frozenset({"g"}), params=p), {"f": "g"}, 0, 0)
    fake = ex.score_fold(tr, held, ex.Recipe(groups=frozenset({"g"}), params=p, scramble=True), {"f": "g"}, 0, 0)
    hit = held.pos.to_numpy() == 1
    assert (real[hit] <= 0.10).mean() > 0.9
    assert (fake[hit] <= 0.10).mean() < 0.35


def test_smoothing_uses_only_the_cells_given():
    import pandas as pd

    from earthmine.training import experiment as ex
    x, y = np.meshgrid(np.arange(5) * 500.0, np.arange(5) * 500.0)
    d = pd.DataFrame({"x": x.ravel(), "y": y.ravel()})
    s = np.zeros(25)
    s[12] = 9.0  # the centre cell
    out = ex.smooth(d, s, 500)
    assert out[12] == pytest.approx(1.0) and out[0] == 0  # nine cells share the centre's score
    corner = ex.smooth(d, np.ones(25), 500)
    assert corner == pytest.approx(np.ones(25))  # edges average over fewer cells, not over empty ground
    part = d.iloc[[0, 1, 5, 6, 24]].reset_index(drop=True)  # a gap in the grid changes nothing for far cells
    assert ex.smooth(part, np.array([4.0, 0, 0, 0, 8.0]), 500)[4] == pytest.approx(8.0)
