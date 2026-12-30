import json

import numpy as np
import pytest

from earthmine.features import images


@pytest.fixture
def views(tmp_path, monkeypatch):
    monkeypatch.setattr(images, "HOME", tmp_path)
    h, w = 600, 900  # fine pixels: 30 by 45 km
    row, col = np.mgrid[0:h, 0:w].astype("float32")
    np.save(tmp_path / "fine.npy", np.stack([row, col]))
    np.save(tmp_path / "wide.npy", np.stack([images.pool(row, 3), images.pool(col, 3)]))
    (tmp_path / "meta.json").write_text(json.dumps(dict(x0=300_000, y1=6_600_000)))
    return images.Views()


def test_views_are_centred_on_the_point(views):
    x, y = np.array([320_250.0]), np.array([6_585_250.0])  # centre of a 500 m cell
    for px in (images.FINE, images.WIDE):
        a = views.cut(x, y, px)[0]
        assert a.shape[1:] == (views.n[px],) * 2
        east, north = 300_000 + (a[1].mean() + 0.5) * 50, 6_600_000 - (a[0].mean() + 0.5) * 50
        assert abs(east - x[0]) <= px / 2 and abs(north - y[0]) <= px / 2
        assert a[0, 0, 0] < a[0, -1, 0] and a[1, 0, 0] < a[1, 0, -1]  # north is up, east is right


def test_views_refuse_to_leave_the_map(views):
    with pytest.raises(ValueError):
        views.cut(np.array([300_500.0]), np.array([6_585_250.0]), images.WIDE)


def test_wide_view_stays_inside_the_validation_buffer():
    from earthmine import config
    v = config.load("pilot.yaml")["validation"]
    assert 64 * images.WIDE <= v["buffer_m"]  # two half-views together


def test_every_system_is_equally_likely():
    pytest.importorskip("torch")
    from earthmine.training.images import DRAWS, draw
    pos = np.r_[np.ones(101, int), np.zeros(20_000, int)]
    system = np.r_[np.zeros(100, int), 1, np.full(20_000, -1)]
    i, t = draw(pos, system, np.random.default_rng(0))
    assert t.sum() == DRAWS and abs((i == 100).sum() / DRAWS - 0.5) < 0.05


def test_blank_or_broken_layers_stop_the_build():
    a = np.random.default_rng(0).normal(size=(50, 50)).astype("float16")
    images.check_layer("good", a)
    with pytest.raises(ValueError):
        images.check_layer("blank", np.zeros((50, 50), "float16"))
    a[3, 3] = np.nan
    with pytest.raises(ValueError):
        images.check_layer("broken", a)


def test_even_out_survives_flat_ground():
    a = np.zeros((400, 400), "float32")
    a[:200] = np.random.default_rng(0).normal(0, 1000, (200, 400))
    assert np.isfinite(images.even_out(a, 5000, images.FINE)).all()
