"""Networks copied from published gold and lead-zinc studies. Sources and changes: docs/methods.md."""
from __future__ import annotations

import numpy as np
import torch
from torch import nn

PATCH = 8
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"


def bf16():
    """Half-width numbers on whichever device is in use."""
    return torch.autocast(DEVICE, torch.float16 if DEVICE == "cuda" else torch.bfloat16)


def small_patch_net(channels):
    """The Yilgarn paper's network: 28 pixels -> 16 maps of 12 -> 32 maps of 4 -> 512 values -> 2 classes."""
    return nn.Sequential(nn.Conv2d(channels, 16, 5), nn.ReLU(), nn.MaxPool2d(2),
                         nn.Conv2d(16, 32, 5), nn.ReLU(), nn.MaxPool2d(2), nn.Flatten(), nn.Linear(512, 2))


def train_classifier(net, load, n, y, passes, seed, lr=1e-3, batch=256, classes=True):
    """`load(rows)` returns the input for some rows. Used for both small networks. The network ends on DEVICE."""
    rng = np.random.default_rng(seed)
    net = net.to(DEVICE)
    y = torch.from_numpy(y.astype("int64" if classes else "float32")).to(DEVICE)
    opt = torch.optim.AdamW(net.parameters(), lr, weight_decay=1e-3)
    steps = passes * int(np.ceil(n / batch))
    plan = torch.optim.lr_scheduler.OneCycleLR(opt, lr, total_steps=steps, pct_start=0.2)
    lossf = nn.CrossEntropyLoss() if classes else nn.BCEWithLogitsLoss()
    scaler = torch.amp.GradScaler(DEVICE, enabled=DEVICE == "cuda")
    net.train()
    for _ in range(passes):
        for i in np.array_split(rng.permutation(n), int(np.ceil(n / batch))):
            with bf16():
                out = net(load(i).to(DEVICE))
            loss = lossf(out.float() if classes else out.float().squeeze(1), y[torch.from_numpy(i).to(DEVICE)])
            opt.zero_grad()
            scaler.scale(loss).backward()
            scaler.step(opt)
            scaler.update()
            plan.step()
    return net.eval()


class MaskedMaps(nn.Module):
    """Hides 75% of the squares of a map view and learns to fill them in. No gold labels are used."""

    def __init__(self, channels, size=64, dim=128, depth=4, hidden=0.75):
        super().__init__()
        self.n, self.hidden = (size // PATCH) ** 2, hidden
        self.cut = nn.Conv2d(channels, dim, PATCH, PATCH)
        self.place = nn.Parameter(torch.randn(1, self.n, dim) * 0.02)

        def stack(d, k):
            layer = nn.TransformerEncoderLayer(d, 4, d * 3, 0.0, "gelu", batch_first=True, norm_first=True)
            return nn.TransformerEncoder(layer, k, nn.LayerNorm(d), enable_nested_tensor=False)
        self.encoder, self.decoder = stack(dim, depth), stack(64, 2)
        self.down, self.blank = nn.Linear(dim, 64), nn.Parameter(torch.zeros(1, 1, 64))
        self.place2 = nn.Parameter(torch.randn(1, self.n, 64) * 0.02)
        self.fill = nn.Linear(64, channels * PATCH ** 2)

    def squares(self, w):
        b, c, h, _ = w.shape
        g = h // PATCH
        return w.reshape(b, c, g, PATCH, g, PATCH).permute(0, 2, 4, 1, 3, 5).reshape(b, g * g, -1)

    def forward(self, w):
        t = self.cut(w).flatten(2).transpose(1, 2) + self.place
        b, keep = len(w), int(self.n * (1 - self.hidden))
        order = torch.rand(b, self.n, device=w.device).argsort(1)
        seen, back = order[:, :keep], order.argsort(1)
        z = self.down(self.encoder(torch.gather(t, 1, seen[..., None].expand(-1, -1, t.shape[-1]))))
        full = torch.cat([z, self.blank.expand(b, self.n - keep, -1).to(z.dtype)], 1)
        full = torch.gather(full, 1, back[..., None].expand(-1, -1, 64)) + self.place2
        hid = back >= keep  # squares the encoder never saw
        want = self.squares(w)
        return ((self.fill(self.decoder(full)).float() - want) ** 2)[hid].mean(), (want[hid] ** 2).mean()

    def describe(self, w):
        """Summary of a full view: its average, and its four middle squares."""
        z = self.encoder(self.cut(w).flatten(2).transpose(1, 2) + self.place)
        g = int(self.n ** 0.5)
        mid = z.reshape(len(w), g, g, -1)[:, g // 2 - 1:g // 2 + 1, g // 2 - 1:g // 2 + 1].mean((1, 2))
        return torch.cat([z.mean(1), mid], 1)


def likely_barren(z, pos, share, seed, chunk=100_000):
    """Unlabelled rows, minus the `share` that look most like known gold (cosine similarity to the 20 nearest)."""
    rng = np.random.default_rng(seed)
    u, p = np.flatnonzero(pos == 0), np.flatnonzero(pos == 1)

    def unit(i):
        return nn.functional.normalize(torch.from_numpy(z[i]).float())
    q = unit(rng.choice(p, min(1500, len(p)), replace=False)).T
    near = np.concatenate([(unit(u[i:i + chunk]) @ q).topk(20, 1)[0].mean(1).numpy()
                           for i in range(0, len(u), chunk)])
    return u[near <= np.quantile(near, 1 - share)]


def label_net(width, hidden=128, drop=0.3):
    def step(i, o):
        return [nn.Linear(i, o), nn.BatchNorm1d(o), nn.PReLU(), nn.Dropout(drop)]
    return nn.Sequential(*step(width, hidden), *step(hidden, 64), nn.Linear(64, 1))
