"""Company drilling and surface assays (GSWA WAMEX flat tables): from the downloaded dump to study-area tables.

The download is one zipped PostgreSQL dump (44 GB unzipped) with three tables written as COPY blocks:
dhAssayFlat (drillhole assays by depth interval), dhAssayFlatSummary (one row per hole), ssAssayFlat
(surface samples). Nothing is restored into a database: the blocks are streamed straight to tab-separated files.

Usage: ingest_wamex_tables.py split      one pass over the zip, writes <scratch>/wamex/<table>.tsv
       ingest_wamex_tables.py tables     study areas and wanted elements only: one row per drillhole
                                         (<interim>/wamex/drill_holes.parquet) and one per surface sample

These tables hold gold assays and drilling. They may feed only the separate "all evidence" model, never the
greenfield model (configs/resources/gold_orogenic.yaml bans the drilling and geochemistry groups there).
"""
import json
import logging
import re
import sys
import time
import zipfile

import duckdb

from earthmine import config

log = logging.getLogger("wamex")
ZIP = config.RAW / "wamex_flat_tables" / "gswa_flat_tables_Nov2026_20261211.sql.zip"
SCRATCH = config.DATA_DIR / "scratch" / "wamex"
HOME = config.INTERIM / "wamex"
CHUNK = 32 << 20
START, END = b"\nCOPY ", b"\n\\.\n"
# Gold, its pathfinders, and the base metals that separate gold systems from other sulphide systems.
ELEMENTS = ("Au", "As", "Sb", "W", "Bi", "Te", "Ag", "Cu", "Pb", "Zn", "Mo")
# Above these the value is a unit mistake (parts per billion entered as parts per million), not an assay.
TOP = {"Au": 2000.0, "Ag": 20000.0, "Te": 5000.0, "Bi": 50000.0}


def split() -> None:
    """Stream the dump once. Each COPY block becomes <table>.tsv with a header row; values are left untouched."""
    SCRATCH.mkdir(parents=True, exist_ok=True)
    done, out, name, rows, size, read, told, t0 = {}, None, None, 0, 0, 0, 0, time.time()
    with zipfile.ZipFile(ZIP) as z, z.open(z.infolist()[0]) as f:
        buf = b"\n"
        while True:
            chunk = f.read(CHUNK)
            read += len(chunk)
            buf += chunk
            while True:
                if out is None:
                    i = buf.find(START)
                    j = buf.find(b"\n", i + 1) if i >= 0 else -1
                    if j < 0:
                        buf = buf[-len(START):] if i < 0 else buf[i:]
                        break
                    head = buf[i + 1:j].decode("utf-8")
                    name = re.match(r'COPY public\."?(\w+)"? ', head).group(1)
                    cols = re.findall(r'"?(\w+)"?(?:, |\))', head[head.index("(") + 1:])
                    out = open(SCRATCH / f"{name}.tsv.part", "wb")
                    out.write("\t".join(cols).encode() + b"\n")
                    rows = size = 0
                    buf = buf[j:]          # starts with the line break that ends the COPY line
                    drop = 1
                else:
                    i = buf.find(END)
                    # Without an end marker, hold back the last few bytes: the marker may straddle two chunks.
                    cut = i + 1 if i >= 0 else len(buf) - len(END)
                    if cut > drop:
                        keep = buf[drop:cut]
                        out.write(keep)
                        rows += keep.count(b"\n")
                        size += len(keep)
                    if i < 0:
                        if cut > drop:
                            buf, drop = buf[cut:], 0
                        break
                    out.close()
                    (SCRATCH / f"{name}.tsv.part").replace(SCRATCH / f"{name}.tsv")
                    done[name] = {"rows": rows, "bytes": size, "columns": len(cols)}
                    log.info("%s: %d rows, %.2f GB", name, rows, size / 1e9)
                    out, buf = None, buf[i + len(END) - 1:]
            if read - told >= 2 << 30:
                told = read
                log.info("read %.1f GB in %.0f s%s", read / 1e9, time.time() - t0,
                         f" (inside {name}, {rows:,} rows)" if out else "")
            if not chunk:
                break
    if out is not None:
        raise ValueError(f"{name}: the dump ends inside a table")
    (SCRATCH / "split.json").write_text(json.dumps(done, indent=1), encoding="utf-8")
    log.info("done: %s", done)


def read(name: str) -> str:
    """A DuckDB expression that reads one split table. Every column is text: the cleaning decides what is a number."""
    return (f"read_csv('{(SCRATCH / f'{name}.tsv').as_posix()}', delim='\\t', header=true, quote='', escape='', "
            f"nullstr='\\N', all_varchar=true, parallel=true)")


def clean(el: str) -> str:
    """One assay value as SQL. Positive: the value. Below the detection limit (zero, or a small negative number,
    which is how the limit is written): 0. An error code (-1000 or lower) or an impossible value: missing."""
    v, top = f'TRY_CAST("{el}_PPM" AS DOUBLE)', TOP.get(el, 1e6)
    return f"CASE WHEN {v} > {top} OR {v} <= -1000 THEN NULL WHEN {v} <= 0 THEN 0 ELSE {v} END"


def tables() -> None:
    """Study-area rows only. Drilling becomes one row per hole; surface samples stay one row per sample."""
    HOME.mkdir(parents=True, exist_ok=True)
    w, s, e, n = config.study_box(0.1)
    con = duckdb.connect()
    con.execute("SET memory_limit='10GB'; SET threads=6; SET preserve_insertion_order=false")
    con.execute(f"SET temp_directory='{(SCRATCH / 'tmp').as_posix()}'")
    length = ('CASE WHEN TRY_CAST("ToDepth" AS DOUBLE) - TRY_CAST("FromDepth" AS DOUBLE) BETWEEN 0 AND 50 '
              'THEN TRY_CAST("ToDepth" AS DOUBLE) - TRY_CAST("FromDepth" AS DOUBLE) END')
    per_hole = ", ".join(f"max({clean(x)}) AS {x.lower()}_max, count({clean(x)}) AS {x.lower()}_n" for x in ELEMENTS)
    jobs = {
        "drill_holes": f"""
            SELECT "Collarid" AS collar_id, any_value(TRY_CAST("CollarLongitude" AS DOUBLE)) AS lon,
                   any_value(TRY_CAST("CollarLatitude" AS DOUBLE)) AS lat, any_value("HoleType") AS hole_type,
                   any_value(TRY_CAST("MaxDepth" AS DOUBLE)) AS max_depth, any_value("Anumber") AS a_number,
                   any_value(TRY_CAST("ReportPeriod" AS DATE)) AS report_period, any_value("Dataset") AS dataset,
                   count(*) AS intervals, sum({length}) AS assayed_m,
                   sum({clean("Au")} * {length}) AS au_gram_m, {per_hole}
            FROM {read("dhAssayFlat")}
            WHERE TRY_CAST("CollarLongitude" AS DOUBLE) BETWEEN {w} AND {e}
              AND TRY_CAST("CollarLatitude" AS DOUBLE) BETWEEN {s} AND {n}
            GROUP BY "Collarid" """,
        "surface_samples": f"""
            SELECT "Id" AS sample_id, TRY_CAST("Longitude" AS DOUBLE) AS lon, TRY_CAST("Latitude" AS DOUBLE) AS lat,
                   "Anumber" AS a_number, "Dataset" AS dataset,
                   {", ".join(f"{clean(x)} AS {x.lower()}" for x in ELEMENTS)}
            FROM {read("ssAssayFlat")}
            WHERE TRY_CAST("Longitude" AS DOUBLE) BETWEEN {w} AND {e}
              AND TRY_CAST("Latitude" AS DOUBLE) BETWEEN {s} AND {n}""",
    }
    report = {}
    for out, sql in jobs.items():
        t0 = time.time()
        p = HOME / f"{out}.parquet"
        con.execute(f"COPY ({sql}) TO '{p.as_posix()}.part' (FORMAT parquet, COMPRESSION zstd)")
        (HOME / f"{out}.parquet.part").replace(p)
        k = con.execute(f"SELECT count(*) FROM '{p.as_posix()}'").fetchone()[0]
        report[out] = {"rows": k, "bytes": p.stat().st_size}
        log.info("%s: %d rows kept, %.0f MB, %.0f s", out, k, p.stat().st_size / 1e6, time.time() - t0)
    (HOME / "tables.json").write_text(json.dumps({"box": [w, s, e, n], "tables": report}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    config.setup_logging()
    {"split": split, "tables": tables}[sys.argv[1]]()
