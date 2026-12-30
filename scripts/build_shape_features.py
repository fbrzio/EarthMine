"""Shape features (fault bends, rock-strength contrasts, magnetic fabric and edges) for each area.

Usage: build_shape_features.py [area ...]   (default: every area)
Writes <processed>/<area>/shape_features_500.parquet and data/metadata/shape_features_500_groups.json.
"""
import json
import sys
import time

from earthmine import config
from earthmine.features.build import build

STEPS = ("shape_structure", "shape_geology", "shape_geophysics")

if __name__ == "__main__":
    config.setup_logging()
    groups = {}
    for a in sys.argv[1:] or config.areas():
        t0 = time.time()
        df, g = build(area=a, steps=STEPS)
        out = config.area_dir(config.PROCESSED, a) / "shape_features_500.parquet"
        df[["cell_id", *g]].to_parquet(out)
        groups |= g
        miss = {c: round(float(df[c].isna().mean()), 3) for c in g if df[c].isna().mean() > 0.005}
        print(a, df.shape, f"{time.time() - t0:.0f} s", "missing", miss, flush=True)
    side = config.METADATA / "shape_features_500_groups.json"
    old = json.loads(side.read_text()) if side.exists() else {}
    side.write_text(json.dumps(old | groups, indent=1) + "\n")
