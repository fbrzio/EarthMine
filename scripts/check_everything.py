"""Does combining every available layer help? Scored on all systems and on undeveloped deposits away from mines."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).parent))
from train_baselines import Data, geochem_features, oof, paired_gain

from earthmine import config
from earthmine.features.build import grid_from_config
from earthmine.training.labels import gold_sites


def subsets(D):
    """Labels for: all systems, and undeveloped deposits with no mine within 1 km."""
    g = grid_from_config(D.cell)
    s = gold_sites(g.crs)
    xy, mine = np.c_[s.geometry.x, s.geometry.y], (s.site_type == "Mine").to_numpy()
    far = ~mine & (cKDTree(xy[mine]).query(xy)[0] > 1000)
    cells = set(g.index(xy[far, 0], xy[far, 1]))
    return {"all systems": D.dev,
            "undeveloped, no mine within 1 km": D.dev.assign(pos=D.dev.cell_id.isin(cells).astype(int))}


def compare(D, ranks, ref):
    out = {}
    for sn, d in subsets(D).items():
        p = d.pos == 1
        out[sn] = {n: dict(systems=int(d.system[p].nunique()),
                           capture_10=float(pd.Series(r[p] <= 0.10).groupby(d.system[p].to_numpy()).mean().mean()),
                           change_vs_core=paired_gain(d, r, ranks[ref])) for n, r in ranks.items()}
    return out


if __name__ == "__main__":
    D = Data()
    p = json.loads((config.REPORTS / "results_tune.json").read_text())["best"]["random_forest"]
    old = pd.read_parquet(config.PROCESSED / "oof_ranks.parquet")
    D.dev = pd.concat([D.dev, geochem_features(D.dev)], axis=1)
    cols = D.full + [c for c in D.dev if c.startswith("geochem_")]
    ranks = {"geological_score": old.A_geological_score.to_numpy(), "core": old["random_forest|core"].to_numpy(),
             "core + geochemistry": old.core_plus_geochemistry.to_numpy(),
             "core + surface": old.with_surface_layers.to_numpy(),
             "everything combined": oof(D, "random_forest", p, cols)}
    out = compare(D, ranks, "core")
    (config.REPORTS / "results_everything.json").write_text(json.dumps(out, indent=1) + "\n")
    for sn, r in out.items():
        print("##", sn)
        for n, v in r.items():
            c = v["change_vs_core"]
            print(f"  {n:22s} {100 * v['capture_10']:5.1f}%  change {100 * c['gain']:+5.1f} "
                  f"({100 * c['ci'][0]:+.1f} to {100 * c['ci'][1]:+.1f})  n={v['systems']}")
