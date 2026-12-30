"""Compare the model with Geoscience Australia's expert gold targeting map of the eastern Yilgarn (2010).

The expert map was drawn by geologists who knew where the gold was, so it is a benchmark, never a feature.
Every method is ranked inside each test fold, on the land the expert map covers.
"""
import json
import sys

import geopandas as gpd
import numpy as np
import pandas as pd
from rasterio.features import rasterize
from train_baselines import Data, block_id, evaluate, paired_gain, rank_fraction

from earthmine import config
from earthmine.features.build import grid_from_config


def main(path):
    g, D = grid_from_config(), Data()
    d = D.dev
    e = gpd.read_file(path).to_crs(g.crs)
    e = e.sort_values("Final_WF")  # where polygons overlap, the higher score wins
    a = rasterize(zip(e.geometry, e.Final_WF, strict=True), out_shape=(g.nrow, g.ncol), transform=g.transform, fill=-1)
    r = pd.read_parquet(config.PROCESSED / "more_data_ranks_original.parquet").set_index("cell_id").reindex(d.cell_id)
    und = pd.read_parquet(config.PROCESSED / "area_features_500.parquet", columns=["cell_id", "undeveloped"])
    und = und.set_index("cell_id").undeveloped.reindex(d.cell_id).to_numpy()
    expert = a.ravel()[d.cell_id].astype(float)
    keep = expert >= 0
    d, r, und, expert, fold = d[keep], r[keep], und[keep], expert[keep], np.asarray(D.fold)[keep]

    def rank(score):
        o = np.empty(len(score))
        for k in np.unique(fold):
            o[fold == k] = rank_fraction(score[fold == k], int(k))
        return o

    s = {"expert map": rank(expert)}
    cols = {"model": "2 + extra geophysics", "core model": "0 core", "geological rule": "geological rule"}
    for name, col in cols.items():
        s[name] = rank(-r[col].to_numpy())
    s["model + expert, equal parts"] = rank(-(s["model"] + s["expert map"]))
    out = {"share_of_test_land_covered": float(keep.mean())}
    for lab, y in (("all", d.pos.to_numpy()), ("undeveloped", und)):
        t, sy = d.assign(pos=y), d.system.to_numpy()
        for name, x in s.items():
            gain = paired_gain(t, x, s["expert map"])
            out[f"{lab} | {name}"] = dict(
                systems=int(pd.Series(sy[y == 1]).nunique()),
                capture_10=float(evaluate(-x, y, sy, block_id(d))["capture_10"]),
                gain_over_expert=float(gain["gain"]), ci=[float(v) for v in gain["ci"]])
    (config.REPORTS / "results_expert_map.json").write_text(json.dumps(out, indent=1) + "\n")
    print(pd.DataFrame({k: v for k, v in out.items() if isinstance(v, dict)}).T.to_string())


if __name__ == "__main__":
    main(sys.argv[1])
