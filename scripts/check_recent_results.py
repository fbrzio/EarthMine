"""Do drill results announced from 2001 on fall where the model scores high? Saved out-of-fold ranks only.

Each site was hidden from the model that scored it. Random picks would put 10% of sites in the top 10% of land.
"""
import json

import numpy as np
import pandas as pd
from pyproj import Transformer
from scipy.spatial import cKDTree
from train_baselines import Data

from earthmine import config
from earthmine.features.build import grid_from_config

COLS = {"model": "2 + extra geophysics", "core model": "0 core", "geological rule": "geological rule"}


def main():
    g, d = grid_from_config(), Data().dev
    s = pd.DataFrame([f["properties"] for f in json.loads(
        (config.RAW / "ga_exploration_results/ExplorationResults.json").read_text())["features"]])
    s = s[s.commodity.str.contains("gold", case=False)].drop_duplicates(["latitude_dd", "longitude_dd"])
    x, y = Transformer.from_crs(4283, g.crs, always_xy=True).transform(
        s.longitude_dd.astype(float).to_numpy(), s.latitude_dd.astype(float).to_numpy())
    s = s.assign(x=x, y=y, cell_id=g.index(x, y), year=s.year.astype(int))
    s = s[s.cell_id.isin(d.cell_id)]
    known = d[d.pos == 1]
    s["to_known"] = cKDTree(known[["x", "y"]]).query(s[["x", "y"]])[0]
    s["block"] = (s.x // 40_000) * 1e4 + s.y // 40_000
    r = pd.read_parquet(config.PROCESSED / "more_data_ranks_original.parquet").set_index("cell_id")
    out, rng = {}, np.random.default_rng(0)
    for name, t in (("all sites", s), ("announced 2015 on", s[s.year >= 2015]),
                    ("over 1 km from a recorded gold deposit", s[s.to_known > 1000])):
        by = [v for _, v in t.groupby("block")]
        boots = [pd.concat([by[i] for i in rng.integers(0, len(by), len(by))]) for _ in range(500)] if by else []
        for m, col in COLS.items():
            def top(q, col=col):
                return float((r[col].reindex(q.cell_id).to_numpy() <= 0.10).mean())
            out[f"{name} | {m}"] = dict(sites=len(t), top10=top(t),
                                        ci=[float(v) for v in np.percentile([top(b) for b in boots], [2.5, 97.5])])
    (config.REPORTS / "results_recent_drilling.json").write_text(json.dumps(out, indent=1) + "\n")
    print(pd.DataFrame(out).T.to_string())


if __name__ == "__main__":
    main()
