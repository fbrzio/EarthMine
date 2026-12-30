"""Distance to mafic granites and syenites, from Geoscience Australia's Kalgoorlie 3D model (Yilgarn-wide outlines).

High- and low-calcium granites are not used: about a quarter to a third of their outlines are incomplete.
"""
import json

import numpy as np
import pandas as pd

from earthmine import config
from earthmine.features.build import Builder, grid_from_config, model_mask
from earthmine.ingestion.download import download, record
from earthmine.preprocessing.gocad import read_outlines

BASE = "https://thredds.nci.org.au/thredds/fileServer/"
CATALOG = config.RAW / "granite_types"


def main(paths: dict[str, str]):
    rings = {}
    for k, p in paths.items():
        dest = CATALOG / f"granite_{k}_yilgarn.pl"
        if not dest.exists():
            download(BASE + p, dest)
            record("granite_types", dest, BASE + p, area="yilgarn")
        rings[k] = pd.Series(read_outlines(dest))
    for a in config.areas():
        g = grid_from_config(area=a)
        b = Builder(g, a)
        for k, r in rings.items():  # the source is GDA94 / MGA 51, within 2 m of the working grid
            b.add(f"dist_granite_{k}", "granite_types", b.dist(b.burn(r, True)))
        t = pd.DataFrame(b.cols).assign(cell_id=np.arange(g.nrow * g.ncol))[model_mask(g, a)]
        t.to_parquet(config.area_dir(config.PROCESSED, a) / "granite_features_500.parquet")
        print(a, len(t), {c: round(float((t[c] < 5000).mean()), 3) for c in b.cols}, "share within 5 km")


if __name__ == "__main__":
    main(json.loads((config.CONFIG_DIR / "granite_paths.json").read_text()))
