"""Independent check: is measured gold in GSWA samples higher where the model scores high, away from known gold?

The model never sees gold assays. Scores are out-of-fold, so no model saw the area it is scoring.
"""
import json

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from scipy.stats import spearmanr
from train_baselines import Data

from earthmine import config
from earthmine.features.build import grid_from_config
from earthmine.training.labels import gold_sites

FAR = 2000  # metres from any recorded gold mine or deposit
BLOCK = 20_000


def main():
    D, g = Data(), grid_from_config()
    r = pd.read_parquet(config.PROCESSED / "oof_ranks.parquet").set_index("cell_id")
    d = D.dev.set_index("cell_id")
    s = gpd.read_parquet(config.PROCESSED / "surface_geochemistry.parquet").to_crs(g.crs)
    s = s[s.sampletype.isin(["Outcr", "Regol"]) & s.au_qualifier.notna()]
    x, y = s.geometry.x.to_numpy(), s.geometry.y.to_numpy()
    sites = gold_sites(g.crs)
    far = cKDTree(np.c_[sites.geometry.x, sites.geometry.y]).query(np.c_[x, y])[0] > FAR
    s = s.assign(cell=g.index(x, y), block=(x // BLOCK) * 1e4 + y // BLOCK)[far]
    s = s[s.cell.isin(r.index)]
    s["ppb"] = np.where(s.au_qualifier == "=", s.au_ppm, s.au_dl_ppm / 2) * 1000  # below detection counts as low
    s["greenstone"] = d.frac_greenstone.reindex(s.cell).to_numpy() > 0.5
    out = {}
    for kind, t in s.groupby("sampletype"):
        cut = t.ppb.quantile(0.9)
        t = t.assign(high=t.ppb > cut)
        for where, u in (("everywhere", t), ("inside greenstone", t[t.greenstone])):
            for name, col in (("model", "random_forest|core"), ("geological rule", "A_geological_score")):
                k = u.assign(rank=r[col].reindex(u.cell).to_numpy())
                top = k["rank"] <= 0.10
                rate = (k.high[top].mean(), k.high[~top].mean())
                by = [v for _, v in k.groupby("block")]
                rng, bs = np.random.default_rng(0), []
                for _ in range(400):
                    b = pd.concat([by[i] for i in rng.integers(0, len(by), len(by))])
                    q = b["rank"] <= 0.10
                    bs.append(b.high[q].mean() - b.high[~q].mean() if q.any() else np.nan)
                out[f"{kind} | {where} | {name}"] = dict(
                    samples=len(k), samples_in_top10=int(top.sum()), high_cut_ppb=float(cut),
                    high_rate_top10=float(rate[0]),
                    high_rate_rest=float(rate[1]), difference_ci=[float(v) for v in np.nanpercentile(bs, [2.5, 97.5])],
                    spearman=float(spearmanr(-k["rank"], k.ppb).statistic))
    (config.REPORTS / "results_measured_gold.json").write_text(json.dumps(out, indent=1) + "\n")
    print(pd.DataFrame(out).T.to_string())


if __name__ == "__main__":
    main()
