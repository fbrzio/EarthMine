"""Ranked exploration target areas from the per-cell prospectivity scores.

Reads outputs/predictions/prospectivity_500m.parquet, plus evidence_500m.parquet, drill collars and tenements
when they exist. Writes outputs/targets/targets.geojson, targets.csv and targets.parquet.

Usage: make_targets.py [--threshold 0.98 | --top-share 0.02] [--min-cells 2] [--max-cells 60]
"""
from __future__ import annotations

import argparse
import logging
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

from earthmine import config
from earthmine.features.build import union_grid
from earthmine.inference.targets import DISCLAIMER, build_targets, find_groups, to_grid, write_targets
from earthmine.training.labels import gold_sites

log = logging.getLogger("make_targets")
PREDICTIONS = config.ROOT / "outputs" / "predictions"
TARGETS = config.ROOT / "outputs" / "targets"


def collar_xy(path: Path, crs: str) -> np.ndarray:
    """Drill collar positions in the grid CRS, from the shapes or, failing that, the lon/lat columns."""
    try:
        g = gpd.read_parquet(path, columns=["geometry"])
    except ValueError:  # a plain table without shapes
        d = pd.read_parquet(path, columns=["lon", "lat"])
        g = gpd.GeoDataFrame(geometry=gpd.points_from_xy(d["lon"], d["lat"]), crs=4326)
    g = g[~(g.geometry.isna() | g.geometry.is_empty)].to_crs(crs)
    return np.c_[g.geometry.x.to_numpy(), g.geometry.y.to_numpy()]


def read_tenements(path: Path) -> gpd.GeoDataFrame | None:
    if not path.exists():
        log.warning("No tenement table at %s: the tenement list of every target is left empty.", path)
        return None
    try:
        return gpd.read_parquet(path)
    except ValueError as e:
        log.warning("%s has no shapes (%s): the tenement list of every target is left empty.", path, e)
        return None


def main(argv: list[str] | None = None) -> None:
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("--predictions", type=Path, default=PREDICTIONS / "prospectivity_500m.parquet")
    a.add_argument("--evidence", type=Path, default=PREDICTIONS / "evidence_500m.parquet")
    a.add_argument("--out", type=Path, default=TARGETS)
    a.add_argument("--threshold", type=float, default=0.98, help="lowest score that can start a target")
    a.add_argument("--top-share", type=float, help="use this share of land instead, e.g. 0.02 for the top 2%%")
    a.add_argument("--min-cells", type=int, default=2)
    a.add_argument("--max-cells", type=int, default=60)
    a.add_argument("--tenement-col", help="column with the tenement name, if it is not found by itself")
    args = a.parse_args(argv)
    config.setup_logging()

    if not args.predictions.exists():
        raise SystemExit(f"No predictions at {args.predictions}. Score the grid first, then run this again.")
    preds = pd.read_parquet(args.predictions)
    if not {"cell_id", "score"} <= set(preds.columns):
        raise SystemExit(f"{args.predictions} needs the columns cell_id and score. It has: {list(preds.columns)}.")
    areas = [a for a in config.areas()
             if (config.area_dir(config.PROCESSED, a) / "mineral_deposits.parquet").exists()]
    if not areas:
        raise SystemExit("No known-gold table for any area. Without it a target cannot be called greenfield "
                         "or extension. Build the tables first (earthmine.preprocessing.build_tables).")
    g = union_grid()  # one grid over every study area: cell_id in the predictions counts on this grid
    gold = pd.concat([gold_sites(g.crs, a) for a in areas], ignore_index=True)
    land = np.isfinite(preds["score"].to_numpy(float))
    thr = float(np.quantile(preds["score"].to_numpy(float)[land], 1 - args.top_share)) if args.top_share \
        else args.threshold

    evidence = None
    if args.evidence.exists():
        ids = preds.loc[preds["score"] >= thr, "cell_id"].tolist()
        evidence = pd.read_parquet(args.evidence, filters=[("cell_id", "in", ids)]) if ids else None
    else:
        log.warning("No evidence table at %s: targets are written without the reasons for their score.",
                    args.evidence)
    found = [p for a in config.areas()
             if (p := config.area_dir(config.PROCESSED, a) / "drillhole_collars.parquet").exists()]
    drill = np.concatenate([collar_xy(p, g.crs) for p in found]) if found else None
    if len(found) < len(config.areas()):
        log.warning("Drill collars exist for %d of %d areas: the drillhole count is too low for targets in the "
                    "others.", len(found), len(config.areas()))
    tenements = read_tenements(config.PROCESSED / "mining_tenements.parquet")

    try:
        t = build_targets(preds, g, evidence, gold, drill, tenements, threshold=thr, min_cells=args.min_cells,
                          max_cells=args.max_cells, tenement_col=args.tenement_col)
    except ValueError as e:
        raise SystemExit(f"Cannot build targets: {e}") from e
    paths = write_targets(t, args.out)

    score = to_grid(preds, g, "score")
    high = np.isfinite(score) & (np.nan_to_num(score, nan=-1.0) >= thr)
    lab = find_groups(score, thr, args.min_cells, args.max_cells)
    n_land, km2 = int(land.sum()), g.cell**2 / 1e6
    kinds, quality = t["kind"].value_counts(), t["data_quality"].value_counts()
    print(f"Targets: {len(t)} (greenfield {kinds.get('greenfield', 0)}, extension {kinds.get('extension', 0)})")
    if len(t):
        print("Data quality: " + ", ".join(f"{k} {quality.get(k, 0)}" for k in ("good", "fair", "poor")))
        print(f"Target area: {t['area_km2'].sum():,.1f} km2 = {t['n_cells'].sum() / n_land:.2%} of the "
              f"{n_land * km2:,.0f} km2 of scored land. Largest target: {t['n_cells'].max()} cells.")
    else:
        print("No group of cells passes the threshold: the target files were written empty.")
    print(f"Cells at or above the threshold of {thr:.4f}: {int(high.sum()):,} ({high.sum() / max(n_land, 1):.2%} "
          f"of land). {int((high & (lab > 0)).sum()):,} of them are inside a target. The rest stand alone or were "
          "trimmed from an oversized group.")
    print(f"Inputs: {len(gold):,} known gold sites, "
          + (f"{len(drill):,} drill collars, " if drill is not None else "no drill collars, ")
          + (f"{len(tenements):,} tenements, " if tenements is not None else "no tenements, ")
          + ("evidence table." if evidence is not None else "no evidence table."))
    if len(t):
        cols = ["target_id", "kind", "score_max", "score_mean", "n_cells", "area_km2", "data_quality",
                "nearest_known_gold_km", "drillholes_within_2km"]
        print(t[cols].head(10).to_string(index=False))
    print("Wrote: " + ", ".join(str(p) for p in paths.values()))
    print(DISCLAIMER)


if __name__ == "__main__":
    main()
