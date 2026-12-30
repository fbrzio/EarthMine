"""Check every Peru and global file on disk. Writes outputs/reports/peru_downloads.json.

Usage: peru_verify.py [--refresh]

- map layers: the file unzips, every line parses, and the row count equals the count the server gave
- pictures, elevation and satellite scenes: the file opens and a window at its centre can be read
- all files: the checksum equals the one in the manifest
- no map layer holds a column that names a person, a company or a staff account

--refresh first corrects the manifest row of any map layer that was fetched again after its row was written. Use it
only when no download is running, because it rewrites the manifest.
"""
from __future__ import annotations

import gzip
import json
import logging
import sys
import tarfile
import zipfile
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import rasterio
from rasterio.windows import Window

from earthmine import config
from earthmine.ingestion.download import sha256

log = logging.getLogger("peru_verify")
RULES = config.load("peru.yaml")["ingemmet"]
MANIFEST = config.METADATA / "manifest.jsonl"
# Deleted on purpose: its notice asks for INGEMMET's authorisation before download.
REMOVED = "raw/peru/occurrences/SERV_OCURRENCIA_MINERAL_2_ocurrencia_referencial.geojsonl.gz"


def personal(column: str) -> bool:
    c = column.upper()
    return c in RULES["personal_exact"] or any(p in c for p in RULES["personal_substrings"])


def ours(row: dict) -> bool:
    return row["file"].startswith(("raw/peru/", "raw/global/"))


def check(row: dict) -> tuple[dict, list[str]]:
    p, bad = config.DATA_DIR / row["file"], []
    if not p.exists():
        return row, ["missing on disk"]
    if p.stat().st_size != row["bytes"] or sha256(p) != row["sha256"]:
        bad.append("differs from the manifest")
    try:
        if p.name.endswith(".geojsonl.gz"):
            side = json.loads(p.with_name(p.name.replace(".geojsonl.gz", ".json")).read_text(encoding="utf-8"))
            n, names, blank = 0, set(), 0
            with gzip.open(p, "rt", encoding="utf-8") as f:
                for line in f:
                    ft = json.loads(line)
                    names |= set(ft["properties"])
                    blank += not (ft.get("geometry") or {}).get("coordinates")
                    n += 1
            row = row | {"rows": n, "rows_without_a_shape": blank}
            if n != side["rows"]:
                bad.append(f"{n} rows, the server counted {side['rows']}")
            if any(personal(c) for c in names):
                bad.append(f"names people: {sorted(c for c in names if personal(c))}")
        elif p.suffix == ".tif":
            with rasterio.open(p) as d:
                d.read(1, window=Window(d.width // 2, d.height // 2, min(256, d.width), min(256, d.height)))
        elif p.suffix == ".zip":
            with zipfile.ZipFile(p) as z:
                if z.testzip():
                    bad.append("damaged zip")
        elif p.name.endswith(".tar.gz"):
            with tarfile.open(p) as t:
                t.getmembers()
        elif p.stat().st_size == 0:
            bad.append("empty")
    except Exception as e:  # any failure to open is a finding, not a crash
        bad.append(f"does not open: {type(e).__name__} {str(e)[:120]}")
    return row, bad


def refresh(rows: list[dict]) -> list[dict]:
    kept = [r for r in rows if r["file"] != REMOVED or (config.DATA_DIR / REMOVED).exists()]
    changed, rows = len(rows) - len(kept), kept
    for r in rows:
        p = config.DATA_DIR / r["file"]
        if ours(r) and p.name.endswith(".geojsonl.gz") and p.exists() and (digest := sha256(p)) != r["sha256"]:
            side = json.loads(p.with_name(p.name.replace(".geojsonl.gz", ".json")).read_text(encoding="utf-8"))
            r |= {"bytes": p.stat().st_size, "sha256": digest, "retrieved_at": side["retrieved"],
                  "dataset_version": f"{side['retrieved'][:10].replace('-', '')}-{digest[:8]}"}
            changed += 1
    if changed:
        tmp = MANIFEST.with_suffix(".tmp")
        tmp.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8", newline="\n")
        tmp.replace(MANIFEST)
    log.info("%d manifest rows corrected or removed", changed)
    return rows


def main(args: list[str]) -> None:
    config.setup_logging()
    rows = [json.loads(x) for x in MANIFEST.read_text(encoding="utf-8").splitlines() if x.strip()]
    if "--refresh" in args:
        rows = refresh(rows)
    mine = [r for r in rows if ours(r)]
    listed = {r["file"] for r in mine}
    sets, problems = defaultdict(lambda: {"files": 0, "bytes": 0, "rows": 0, "rows_without_a_shape": 0}), {}
    mine.sort(key=lambda r: -r["bytes"])  # largest first, so no worker is left with a big file at the end
    with ProcessPoolExecutor(6) as ex:
        for i, (r, bad) in enumerate(ex.map(check, mine), 1):
            s = sets[r["dataset_id"]]
            s["files"] += 1
            s["bytes"] += r["bytes"]
            s["rows"] += r.get("rows") or 0
            s["rows_without_a_shape"] += r.get("rows_without_a_shape", 0)
            if bad:
                problems[r["file"]] = bad
                log.warning("%s: %s", r["file"], "; ".join(bad))
            if i % 100 == 0:
                log.info("%d of %d files checked", i, len(mine))
    data = (".geojsonl.gz", ".tif", ".zip", ".grd", ".dg", ".tar.gz")
    for base in (config.RAW / "peru", config.RAW / "global"):
        for p in Path(base).rglob("*"):
            name = p.relative_to(config.DATA_DIR).as_posix()
            if p.name.endswith(data) and name not in listed:
                problems[name] = ["not in the manifest"]
            elif p.name.endswith((".part", ".parts")):
                problems[name] = ["unfinished download"]
    out = {"files": len(mine), "bytes": sum(r["bytes"] for r in mine), "problems": problems,
           "datasets": {k: sets[k] for k in sorted(sets)}}
    (config.REPORTS / "peru_downloads.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n",
                                                        encoding="utf-8")
    log.info("%d files, %.1f GB, %d problems", len(mine), out["bytes"] / 1e9, len(problems))


if __name__ == "__main__":
    main(sys.argv[1:])
