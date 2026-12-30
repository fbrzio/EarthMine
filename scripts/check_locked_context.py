"""Puts the locked Agnew-Wiluna result in context. Describes it only: nothing is tuned or chosen from it.

The locked run did not save its scores, so the same model is fitted again with the same seed. It must give exactly
the recorded result, and is used only to put an interval on the difference from the simple rule.
"""
import json

import numpy as np
import pandas as pd
from train_baselines import paired_gain
from train_more_data import WIDE, V, fit, split_locked

from earthmine import config
from earthmine.training.models import geological_score
from earthmine.validation.metrics import capture, rank_fraction


def main():
    train, lock, groups = split_locked()
    out = {}
    for name, d in (("four training districts", train), ("Agnew-Wiluna (locked)", lock)):
        gs = d.frac_greenstone.to_numpy()
        row = {"greenstone_share_of_land": float(gs.mean())}
        for lab in ("pos", "undeveloped"):
            y, s = d[lab].to_numpy(), d.system.to_numpy()
            row[f"greenstone_only_{lab}"] = float(np.mean(
                [capture(rank_fraction(gs, k), y, s, 0.10) for k in range(5)]))
            row[f"random_{lab}"] = float(np.mean(
                [capture(rank_fraction(np.zeros(len(d)), k), y, s, 0.10) for k in range(5)]))
        out[name] = row
    saved = json.loads((config.REPORTS / "results_more_data_locked.json").read_text())
    m, cols = fit(train, WIDE[saved["chosen"]], groups, V["seed"] % 1000)
    r = pd.DataFrame({"cell_id": lock.cell_id, "final": rank_fraction(m.predict(lock[cols]), 0),
                      "geological rule": rank_fraction(geological_score(lock), 0),
                      "greenstone only": rank_fraction(lock.frac_greenstone.to_numpy(), 0)})
    r.to_parquet(config.PROCESSED / "more_data_ranks_locked.parquet")
    for name, lab in (("all", "pos"), ("undeveloped", "undeveloped")):
        t = lock.assign(pos=lock[lab])
        now = capture(r["final"].to_numpy(), t.pos.to_numpy(), t.system.to_numpy(), 0.10)
        row = next(v for k, v in saved["scores"][name].items() if k.startswith("final recipe"))
        assert abs(now - row["capture_10"]) < 1e-12, (now, row["capture_10"])
        for ref in ("geological rule", "greenstone only"):
            g = paired_gain(t, r["final"].to_numpy(), r[ref].to_numpy())
            out[f"final recipe minus {ref} | {name}"] = {"gain": float(g["gain"]), "ci": [float(v) for v in g["ci"]]}
    (config.REPORTS / "results_locked_context.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
