import numpy as np
import pytest

torch = pytest.importorskip("torch")
from earthmine.training.copies import MaskedMaps, likely_barren, small_patch_net  # noqa: E402


def test_patch_network_matches_the_paper():
    net = small_patch_net(7)
    x = torch.zeros(2, 7, 28, 28)
    assert net[:3](x).shape == (2, 16, 12, 12)
    assert net[:7](x).shape == (2, 512)
    assert net(x).shape == (2, 2)


def test_pretraining_is_scored_only_on_hidden_squares():
    torch.manual_seed(0)
    m = MaskedMaps(3, dim=32, depth=1)
    w = torch.randn(4, 3, 64, 64)
    assert m.squares(w).shape == (4, 64, 3 * 64)
    assert torch.equal(m.squares(w)[1, 9], w[1, :, 8:16, 8:16].reshape(-1))  # second row, second square
    loss, plain = m(w)
    assert loss.item() > 0 and 0.8 < plain.item() < 1.2
    assert m.describe(w).shape == (4, 64)


def test_land_that_looks_like_gold_is_not_called_barren():
    rng = np.random.default_rng(0)
    z = rng.normal(size=(1000, 8)).astype("float32")
    pos = np.zeros(1000, int)
    pos[:50] = 1
    z[:150] = z[:150] * 0.05 + 3  # rows 50-149 look like gold but have no label
    keep = likely_barren(z, pos, 0.12, 0)
    assert not set(keep) & set(range(150))
    assert len(keep) == pytest.approx(950 * 0.88, abs=2)
