"""Live view of the Peru downloads. Reads only the folders and logs; it downloads nothing.

Usage: peru_status.py [seconds between updates]   (Ctrl-C to close)
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

from earthmine import config

RAW, LOGS = config.RAW / "peru", config.DATA_DIR / "logs"
PLAN = config.DATA_DIR / "scratch" / "peru_tools" / "layers_plan.json"  # written by make_plan.py in that folder


def last_line(path: Path, width: int = 110) -> str:
    if not path.exists():
        return "(no log yet)"
    with path.open("rb") as f:
        f.seek(max(0, path.stat().st_size - 20000))
        lines = [x for x in f.read().decode("utf-8", "replace").splitlines() if " ingest_peru: " in x]
    if not lines:
        return ""
    stamp, _, text = lines[-1].partition(" ingest_peru: ")
    return f"{stamp[11:19]} {text}"[:width].encode("ascii", "replace").decode()


def planned(kind: str) -> dict[str, list[str]]:
    """Scene id -> file names wanted, over the three study boxes (a scene shared by two boxes counts once)."""
    out: dict[str, list[str]] = {}
    for p in (RAW / kind).glob("scenes_*.json"):
        for s in json.loads(p.read_text(encoding="utf-8"))["scenes"]:
            out[s["id"]] = [f"{a}.tif" for a in s["assets"]]
    return out


def satellite(kind: str) -> tuple[int, int, int, list[tuple[str, int]]]:
    done = total = size = 0
    parts = []
    for scene, files in planned(kind).items():
        for name in files:
            total += 1
            f = RAW / kind / scene / name
            if f.exists():
                done += 1
                size += f.stat().st_size
            part = f.with_name(name + ".part")
            if part.exists():
                size += part.stat().st_size
                parts.append((f"{scene[:38]} {name}", part.stat().st_size))
    return done, total, size, parts


def vectors() -> dict:
    """Planned INGEMMET layers against what is on disk. The plan lists each layer with the server's row count."""
    plan = json.loads(PLAN.read_text(encoding="utf-8"))["layers"] if PLAN.exists() else []
    out = dict(layers=len(plan), rows=sum(p["rows"] or 0 for p in plan), done=0, done_rows=0, size=0, left=[])
    for p in plan:
        side = [f for f in (RAW / p["dataset"]).glob(f"{p['service']}_{p['layer']}_*.json")]
        if side:
            out["done"] += 1
            out["done_rows"] += p["rows"] or 0
            data = side[0].with_name(side[0].name.replace(".json", ".geojsonl.gz"))
            out["size"] += data.stat().st_size if data.exists() else 0
        else:
            out["left"].append(f"{p['dataset']}/{p['layer']}")
    return out


def bar(share: float) -> str:
    return f"[{'#' * int(share / 2.5):<40}] {share:5.1f}%"


def main(every: float) -> None:
    before, t0 = None, time.time()
    while True:
        s2, aster, v = satellite("sentinel2"), satellite("aster"), vectors()
        now = s2[2] + aster[2]
        speed = (now - before[0]) / (time.time() - before[1]) / 1e6 if before else 0.0
        before = (now, time.time())
        os.system("cls" if os.name == "nt" else "clear")
        print(f"PERU DOWNLOADS   {time.strftime('%H:%M:%S')}   (updates every {every:.0f} s, Ctrl-C closes this view)")
        print()
        print("MAP LAYERS from INGEMMET (percentage is by rows, since layers differ a lot in size)")
        print(f"  INGEMMET   : {v['done']:>3} of {v['layers']} layers {bar(100 * v['done_rows'] / max(1, v['rows']))}"
              f"   {v['done_rows']:,} of {v['rows']:,} rows, {v['size'] / 1e6:,.0f} MB")
        print(f"  still to do     : {', '.join(v['left'][:6])}{' ...' if len(v['left']) > 6 else ''}")
        print(f"  now             : {last_line(LOGS / 'peru_vectors.log')}")
        print()
        print("SATELLITE SCENES from Planetary Computer (percentage is by files)")
        for name, (done, total, size, _) in (("Sentinel-2", s2), ("ASTER", aster)):
            print(f"  {name:<11}: {done:>3} of {total} files  {bar(100 * done / max(1, total))}   {size / 1e9:6.2f} GB")
        measured = time.time() - t0 > every
        print(f"  speed now       : {speed:5.1f} MB/s" if measured else "  speed now       : measuring ...")
        print("  being downloaded:")
        for name, size in (s2[3] + aster[3])[:8]:
            print(f"    {name:<52} {size / 1e6:8.1f} MB so far")
        print(f"  now             : {last_line(LOGS / 'peru_satellite.log')}")
        sys.stdout.flush()
        time.sleep(every)


if __name__ == "__main__":
    try:
        main(float(sys.argv[1]) if len(sys.argv) > 1 else 5)
    except KeyboardInterrupt:
        pass
