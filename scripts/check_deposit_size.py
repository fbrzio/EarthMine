"""Does the model rank larger gold deposits higher? Uses saved out-of-fold ranks and national deposit sizes."""
import json
import sys

import numpy as np
import pandas as pd
from pyproj import Transformer
from train_baselines import Data

from earthmine import config
from earthmine.features.build import grid_from_config

COLS = {"model": "2 + extra geophysics", "core model": "0 core", "geological rule": "geological rule"}
IDEAS = {"model, big deposits count more": "2 + big deposits count more"}


def main(path):
    g, d = grid_from_config(), Data().dev
    s = pd.DataFrame([f["properties"] for f in json.load(open(path))["features"]])
    s = s[s.COMMODITY.str.contains("gold", case=False)].copy()
    n0 = len(s)
    acc = pd.to_numeric(s.ACCURACY_M)
    s = s[acc.le(1000)]
    x, y = Transformer.from_crs(4283, g.crs, always_xy=True).transform(
        s.LONGITUDE_GDA94.astype(float).to_numpy(), s.LATITUDE_GDA94.astype(float).to_numpy())
    s = s.assign(x=x, y=y, t=pd.to_numeric(s.RESOURCES_TONNES))
    e = g.x0 + g.ncol * g.cell, g.y1 - g.nrow * g.cell
    s = s[(x > g.x0) & (x < e[0]) & (y < g.y1) & (y > e[1])]
    s["cell_id"] = g.index(s.x.to_numpy(), s.y.to_numpy())
    r = pd.read_parquet(config.PROCESSED / "more_data_ranks_original.parquet").set_index("cell_id")
    cols, p = dict(COLS), config.PROCESSED / "more_data_ranks_ideas.parquet"
    if p.exists():
        r = r.join(pd.read_parquet(p).set_index("cell_id")[list(IDEAS.values())])
        cols |= IDEAS
    s = s[s.cell_id.isin(d.cell_id)]
    s["block"] = (s.x // 40_000) * 1e4 + s.y // 40_000
    s["size"] = pd.cut(s.t, [0, 1, 5, 20, 1e9], labels=["under 1 t", "1-5 t", "5-20 t", "over 20 t"])
    out = {"gold_records": n0, "located_within_1km_and_in_test_area": len(s)}
    rng = np.random.default_rng(0)
    by = [v for _, v in s.groupby("block")]
    boots = [pd.concat([by[i] for i in rng.integers(0, len(by), len(by))]) for _ in range(500)]
    for name, col in cols.items():
        hit = lambda t, col=col: r[col].reindex(t.cell_id).to_numpy() <= 0.10  # noqa: E731
        res = {"all": dict(deposits=len(s), top10=float(hit(s).mean()),
                           ci=[float(v) for v in np.percentile([hit(b).mean() for b in boots], [2.5, 97.5])])}
        for z, t in s.groupby("size", observed=True):
            mid = float(r[col].reindex(t.cell_id).median())
            res[str(z)] = dict(deposits=len(t), top10=float(hit(t).mean()), median_rank=mid)
        res["share_of_gold_tonnes_in_top10"] = float(s.t[hit(s)].sum() / s.t.sum())
        out[name] = res
    (config.REPORTS / "results_deposit_size.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
