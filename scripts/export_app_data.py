"""Copy the files the web app reads into the project's own data folder, so the app runs straight from a download.

The large data normally lives outside the project (EARTHMINE_DATA_DIR). Git only carries what is inside the
project, so this copies the small part the app needs:

    <data>/processed/app/*.parquet  ->  data/processed/app/     known gold, samples, drillholes, geology
    <data>/regions/<country>/*      ->  data/regions/<country>/ the other countries shown in the app

The model's own outputs (outputs/predictions, outputs/maps, outputs/targets) are already inside the project.
Drillhole collars are cut down to the columns the app serves, which keeps the file well under GitHub's 100 MB limit.

Run it again after make_map.py, make_targets.py, build_app_tables.py, italy_app.py or peru_app.py.
Usage: export_app_data.py
"""
from __future__ import annotations

import logging
import shutil
from pathlib import Path

import pyarrow.parquet as pq

from earthmine import config
from earthmine.api.store import POINT_COLUMNS

log = logging.getLogger("export_app_data")
LIMIT_MB = 95  # GitHub refuses files over 100 MB
HOME = config.ROOT / "data"


def slim_points(src: Path, dst: Path, want: tuple[str, ...]) -> None:
    """Keep only the columns the app reads from a point table (the same ones store.read_points keeps)."""
    names = pq.read_schema(src).names
    keep = [c for c in names if c in {*want, "lon", "lat", "coord_flag"}]
    if not {"lon", "lat"} <= set(keep):  # no plain position columns: leave the table as it is
        shutil.copy2(src, dst)
        return
    pq.write_table(pq.read_table(src, columns=keep), dst, compression="zstd")


def copy_folder(src: Path, dst: Path) -> list[Path]:
    dst.mkdir(parents=True, exist_ok=True)
    out = []
    for f in sorted(p for p in src.iterdir() if p.is_file()):
        want = POINT_COLUMNS.get(f.stem.replace("drillhole_collars", "drillholes"))
        if f.suffix == ".parquet" and want is not None:
            slim_points(f, dst / f.name, want)
        else:
            shutil.copy2(f, dst / f.name)
        out.append(dst / f.name)
    return out


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    if config.DATA_DIR.resolve() == HOME.resolve():
        log.info("The data folder is already inside the project. Nothing to copy.")
        return
    done: list[Path] = []
    app = config.PROCESSED / "app"
    if app.is_dir():
        done += copy_folder(app, HOME / "processed" / "app")
    regions = config.DATA_DIR / "regions"
    for folder in sorted(p for p in regions.iterdir() if (p / "region.json").is_file()) if regions.is_dir() else []:
        done += copy_folder(folder, HOME / "regions" / folder.name)
    total = sum(f.stat().st_size for f in done) / 1e6
    log.info("Copied %d files, %.0f MB, into %s", len(done), total, HOME)
    for f in done:
        mb = f.stat().st_size / 1e6
        if mb > LIMIT_MB:
            log.warning("%s is %.0f MB: too large for GitHub", f.relative_to(config.ROOT), mb)


if __name__ == "__main__":
    main()
