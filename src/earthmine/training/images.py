"""A small two-view network. It scores how much the ground around a cell looks like ground with known gold."""
from __future__ import annotations

import copy
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import torch
from torch import nn

from earthmine.features.images import FINE, WIDE

BATCH, DRAWS, MIX, LR = 256, 3072, 3, 2e-3
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
HALF = torch.float16 if DEVICE == "cuda" else torch.bfloat16  # half-width numbers: about twice as fast


def block(i, o):
    return nn.Sequential(nn.Conv2d(i, o, 3, padding=1, bias=False), nn.BatchNorm2d(o), nn.ReLU(), nn.MaxPool2d(2))


class TwoViews(nn.Module):
    def __init__(self, close_ch, wide_ch, close=True):
        super().__init__()
        self.close = nn.Sequential(block(close_ch, 16), block(16, 32), block(32, 48)) if close else None
        self.wide = nn.Sequential(block(wide_ch, 24), block(24, 48), block(48, 64))
        n = 64 * 2 + wide_ch + (48 * 2 if close else 0)
        self.head = nn.Sequential(nn.Dropout(0.3), nn.Linear(n, 64), nn.ReLU(), nn.Dropout(0.3), nn.Linear(64, 1))

    def forward(self, c, w):
        a, m = self.wide(w), w.shape[-1] // 2
        parts = [a.mean((2, 3)), a[:, :, 3:5, 3:5].mean((2, 3)), w[:, :, m - 2:m + 2, m - 2:m + 2].mean((2, 3))]
        if self.close is not None:
            b = self.close(c)
            parts += [b.mean((2, 3)), b.amax((2, 3))]
        return self.head(torch.cat(parts, 1)).squeeze(1)


def draw(pos, system, rng):
    """Row numbers for one pass. Each gold system is equally likely, and unlabelled land is random."""
    p = np.flatnonzero(pos == 1)
    p = p[np.argsort(system[p], kind="stable")]
    _, start, size = np.unique(system[p], return_index=True, return_counts=True)
    k = rng.integers(0, len(start), DRAWS)
    a = p[start[k] + (rng.random(DRAWS) * size[k]).astype(int)]
    u = rng.choice(np.flatnonzero(pos == 0), DRAWS * MIX, replace=False)
    i = rng.permutation(np.r_[a, u])
    return i, (pos[i] == 1).astype("float32")


def turn(a, k, flip):
    a = torch.rot90(a, k, (2, 3))
    return a.flip(3) if flip else a


class ImageModel:
    def __init__(self, views, seed, close=True):
        self.v, self.close, self.seed = views, close, seed
        torch.manual_seed(seed)
        self.net = TwoViews(views.fine.shape[0], views.wide.shape[0], close).to(
            DEVICE, memory_format=torch.channels_last)

    def load(self, x, y):
        c = torch.from_numpy(self.v.cut(x, y, FINE)) if self.close else None
        return c, torch.from_numpy(self.v.cut(x, y, WIDE))

    def score(self, c, w):
        last = torch.channels_last
        c = None if c is None else c.to(DEVICE, non_blocking=True).contiguous(memory_format=last)
        with torch.autocast(DEVICE, HALF):
            return self.net(c, w.to(DEVICE, non_blocking=True).contiguous(memory_format=last))

    def batches(self, x, y, size):
        """Cuts the next pictures while the network works on the current ones."""
        jobs = [slice(i, i + size) for i in range(0, len(x), size)]
        with ThreadPoolExecutor(1) as ex:
            nxt = ex.submit(self.load, x[jobs[0]], y[jobs[0]])
            for n, j in enumerate(jobs):
                got = nxt.result()
                if n + 1 < len(jobs):
                    nxt = ex.submit(self.load, x[jobs[n + 1]], y[jobs[n + 1]])
                yield j, got

    def fit(self, x, y, pos, system, passes, check=None, planned=None):
        """Train for a number of passes. With `check`, return the pass that scored best on it.

        `planned` is the length the learning-rate plan is laid out for. A final model that stops at the pass
        chosen by a longer trial run passes the trial's length here, so both follow the same plan.
        """
        rng, best = np.random.default_rng(self.seed), (-1.0, 0, None)
        opt = torch.optim.AdamW(self.net.parameters(), LR, weight_decay=1e-2)
        steps = (planned or passes) * int(np.ceil(DRAWS * (1 + MIX) / BATCH))
        plan = torch.optim.lr_scheduler.OneCycleLR(opt, LR, total_steps=steps, pct_start=0.2)
        scaler = torch.amp.GradScaler(DEVICE, enabled=DEVICE == "cuda")
        for n in range(passes):
            self.net.train()
            i, t = draw(pos, system, rng)
            for j, (c, w) in self.batches(x[i], y[i], BATCH):
                k, f = int(rng.integers(4)), bool(rng.integers(2))
                out = self.score(turn(c, k, f) if self.close else None, turn(w, k, f)).float()
                loss = nn.functional.binary_cross_entropy_with_logits(out, torch.from_numpy(t[j]).to(DEVICE))
                opt.zero_grad()
                scaler.scale(loss).backward()
                scaler.step(opt)
                scaler.update()
                plan.step()
            if check is not None:
                s = check(self)
                if s > best[0]:
                    best = (s, n + 1, copy.deepcopy(self.net.state_dict()))
        return best[:2]

    @torch.inference_mode()
    def predict(self, x, y, size=1024):
        self.net.eval()
        out = np.empty(len(x), "float32")
        for j, (c, w) in self.batches(x, y, size):
            out[j] = self.score(c, w).float().cpu().numpy()
        return out
