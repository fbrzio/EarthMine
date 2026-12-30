"""Do surface layers find gold, or find mines? Compare undeveloped deposits, away from any mine, with mined sites."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).parent))
from train_baselines import Data, paired_gain

from earthmine import config
from earthmine.features.build import grid_from_config
from earthmine.training.labels import gold_sites

D, g = Data(), grid_from_config()
r = pd.read_parquet(config.PROCESSED / "oof_ranks.parquet")
assert (r.cell_id == D.dev.cell_id).all()
s = gold_sites(g.crs)
xy = np.c_[s.geometry.x, s.geometry.y]
mine = (s.site_type == "Mine").to_numpy()
s["cell_id"] = g.index(xy[:, 0], xy[:, 1])
s["d_mine"] = cKDTree(xy[mine]).query(xy)[0]
sets = {"mined sites": s[mine], "undeveloped deposits, no mine within 1 km": s[~mine & (s.d_mine > 1000)],
        "undeveloped deposits, no mine within 2 km": s[~mine & (s.d_mine > 2000)]}
core = next(c for c in r if c.endswith("|core") and c.startswith("random_forest"))
out = {}
for n, t in sets.items():
    d = D.dev.assign(pos=D.dev.cell_id.isin(t.cell_id).astype(int))
    p = d.pos == 1
    cap = {c: float((r[c][p] <= 0.10).groupby(d.system[p]).mean().mean())
           for c in ("A_geological_score", core, "with_surface_layers", "exploration_density")}
    out[n] = dict(systems=int(d.system[p].nunique()), capture_10=cap,
                  surface_gain=paired_gain(d, r["with_surface_layers"].to_numpy(), r[core].to_numpy()),
                  model_gain_over_rule=paired_gain(d, r[core].to_numpy(), r["A_geological_score"].to_numpy()))
(config.REPORTS / "results_surface_leak.json").write_text(json.dumps(out, indent=1) + "\n")
print(json.dumps(out, indent=1))
