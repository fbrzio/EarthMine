"""What stands between the current model and a 95% score? Uses saved out-of-fold ranks only."""
import json

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from train_baselines import Data

from earthmine import config

COLS = {"model": "2 + extra geophysics", "core model": "0 core", "geological rule": "geological rule"}


def main():
    d = Data().dev
    r = pd.read_parquet(config.PROCESSED / "more_data_ranks_original.parquet")
    assert (r.cell_id.to_numpy() == d.cell_id.to_numpy()).all()
    und = pd.read_parquet(config.PROCESSED / "area_features_500.parquet", columns=["cell_id", "undeveloped"])
    d["undeveloped"] = und.set_index("cell_id").undeveloped.reindex(d.cell_id).to_numpy()
    out = {"always_say_no_gold_accuracy": float(1 - d.pos.mean())}
    xy = d[["x", "y"]].to_numpy()
    for name, col in COLS.items():
        k = r[col].to_numpy()
        res = {}
        for lab in ("pos", "undeveloped"):
            p = d[lab].to_numpy() == 1
            best = pd.Series(k[p]).groupby(d.system.to_numpy()[p]).min()  # a system counts once any cell is ranked
            need = {f"{q}%": float(best.quantile(q / 100)) for q in (50, 80, 90, 95)}
            res[lab] = dict(systems=len(best), land_needed=need,
                            found_in_top10=float((best <= 0.1).mean()))
        top = cKDTree(xy[k <= 0.10])
        p = d.pos.to_numpy() == 1
        dist = pd.Series(top.query(xy[p])[0]).groupby(d.system.to_numpy()[p]).min()
        res["within_distance_of_top10"] = {f"{m} m": float((dist <= m).mean()) for m in (0, 500, 1000, 2000)}
        rand = np.random.default_rng(0).random(len(d)) <= 0.10
        rd = pd.Series(cKDTree(xy[rand]).query(xy[p])[0]).groupby(d.system.to_numpy()[p]).min()
        res["random_same_distances"] = {f"{m} m": float((rd <= m).mean()) for m in (0, 500, 1000, 2000)}
        gs = d.frac_greenstone.to_numpy() > 0.5
        inside = pd.Series(gs[p]).groupby(d.system.to_numpy()[p]).max()
        res["systems_mostly_outside_mapped_greenstone"] = float((inside == 0).mean())
        out[name] = res
    c = json.loads((config.REPORTS / "results_checks.json").read_text())
    out["same_features_with_neighbours_leaked"] = c["random_split_for_comparison_only"]["capture_10"]
    (config.REPORTS / "results_ceiling.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
