"""Build the training table: build_features.py [cell_size_m]"""
import hashlib
import json
import sys

import pandas as pd

from earthmine import config
from earthmine.features.build import build, grid_from_config
from earthmine.training.labels import attach

if __name__ == "__main__":
    config.setup_logging()
    cell = int(sys.argv[1]) if len(sys.argv) > 1 else None
    g = grid_from_config(cell)
    df, groups = build(cell)
    df = attach(df, g)
    out = config.PROCESSED / f"training_features_{g.cell}.parquet"
    df.to_parquet(out)
    digest = hashlib.sha256(pd.util.hash_pandas_object(df, index=False).to_numpy().tobytes()).hexdigest()
    schema = {c: dict(group=k, missing=round(float(df[c].isna().mean()), 4)) for c, k in groups.items()}
    (config.METADATA / f"feature_schema_{g.cell}.json").write_text(
        json.dumps(dict(cell_m=g.cell, rows=len(df), content_sha256=digest, features=schema), indent=1) + "\n")
    print(g.cell, df.shape, "positive cells", df.pos.sum(), "strict", df.pos_strict.sum(),
          "systems", df.system[df.system >= 0].nunique(), digest[:16])
    miss = {c: v["missing"] for c, v in schema.items() if v["missing"] > 0.005}
    print("missing >0.5%:", miss)
