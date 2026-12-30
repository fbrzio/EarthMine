"""Alignment map and spatial-autocorrelation check for the training table."""
import json

import matplotlib
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from earthmine import config
from earthmine.features.build import grid_from_config
from earthmine.training.labels import gold_sites

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

KNOWN = {"Golden Mile": (121.505, -30.777), "Kambalda St Ives": (121.68, -31.30), "Sons of Gwalia": (121.31, -28.92),
         "Sunrise Dam": (122.42, -29.09), "Granny Smith": (122.42, -28.81), "Kanowna Belle": (121.58, -30.61)}


def main():
    g = grid_from_config()
    d = pd.read_parquet(config.PROCESSED / f"training_features_{g.cell}.parquet")
    s = gold_sites(g.crs)
    fig, ax = plt.subplots(1, 4, figsize=(22, 9), constrained_layout=True)
    for a, (c, t, cm) in zip(ax, [("frac_greenstone", "Greenstone fraction, faults, gold sites", "Greens"),
                                  ("tmi_rtp_1vd", "Magnetics, first vertical derivative", "gray"),
                                  ("grv_cscba", "Bouguer gravity", "viridis"),
                                  ("k_conc", "Potassium", "magma")], strict=True):
        im = np.full(g.nrow * g.ncol, np.nan)
        im[d.cell_id] = d[c]
        lo, hi = np.nanpercentile(im, [2, 98])
        ext = (g.x0, g.x0 + g.ncol * g.cell, g.y1 - g.nrow * g.cell, g.y1)
        a.imshow(im.reshape(g.nrow, g.ncol), extent=ext, cmap=cm, vmin=lo, vmax=hi, interpolation="nearest")
        a.set_title(t)
        a.axis("off")
    f = np.full(g.nrow * g.ncol, np.nan)
    f[d.cell_id[d.dist_fault < 250]] = 1
    ax[0].imshow(f.reshape(g.nrow, g.ncol), extent=ext, cmap="Blues", vmin=0, vmax=1, interpolation="nearest")
    ax[0].plot(s.geometry.x, s.geometry.y, "r.", ms=1.5)
    fig.savefig(config.MAPS / "layer_alignment.png", dpi=70)
    out = {"nearest_site": {}}
    t = cKDTree(np.c_[s.geometry.x, s.geometry.y])
    from pyproj import Transformer
    tr = Transformer.from_crs(4326, g.crs, always_xy=True)
    for k, ll in KNOWN.items():
        dist, i = t.query(tr.transform(*ll))
        out["nearest_site"][k] = [s.site_title.iloc[i], round(float(dist))]
    rng = np.random.default_rng(0)
    i = rng.choice(len(d), 6000, replace=False)
    xy = d[["x", "y"]].to_numpy()[i]
    h = np.hypot(*(xy[:, None] - xy[None]).transpose(2, 0, 1))
    bins = [0, 2500, 5000, 10000, 15000, 20000, 30000, 40000, 60000]
    out["correlation_by_distance_m"] = {}
    for c in ("frac_greenstone", "tmi_rtp", "grv_cscba", "grv_resid_10km", "k_conc", "dist_fault",
              "ferric_oxide_content"):
        z = d[c].rank(pct=True).fillna(0.5).to_numpy()[i]
        z = (z - z.mean()) / z.std()
        p = z[:, None] * z[None]
        out["correlation_by_distance_m"][c] = {str(b): round(float(p[(h > a) & (h <= b)].mean()), 2)
                                               for a, b in zip(bins, bins[1:], strict=False)}
    p = d[d.pos == 1][["x", "y"]].to_numpy()
    tree, base = cKDTree(xy), d.pos.mean()
    n = np.array([tree.query_ball_point(p, r, return_length=True).sum() for r in bins], float)
    q = cKDTree(p)
    m = np.array([q.query_ball_point(p, r, return_length=True).sum() for r in bins], float)
    cells = np.maximum(1, np.diff(n) * len(d) / 6000)
    ratio = np.diff(m) / cells / base
    out["positive_clustering_ratio"] = {str(b): round(float(v), 1) for b, v in zip(bins[1:], ratio, strict=True)}
    (config.REPORTS / "spatial_autocorrelation.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
