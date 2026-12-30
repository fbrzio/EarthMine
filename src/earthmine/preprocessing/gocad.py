"""Read closed outlines from GOCAD PLine files."""
from __future__ import annotations

from pathlib import Path

from shapely.geometry import Polygon


def read_outlines(path: Path) -> list[Polygon]:
    """One polygon per ILINE. Holes appear as separate outlines: combine them with `even_odd` before burning."""
    rings, cur = [], []
    for ln in Path(path).read_text(errors="replace").splitlines():
        w = ln.split()
        if not w:
            continue
        if w[0] == "ILINE" or w[0] == "END":
            if len(cur) >= 3:
                rings.append(Polygon(cur))
            cur = []
        elif w[0] in ("VRTX", "PVRTX"):
            cur.append((float(w[2]), float(w[3])))
    if len(cur) >= 3:
        rings.append(Polygon(cur))
    return rings


def even_odd(rings: list[Polygon]):
    """One shape from nested outlines: a point is inside when an odd number of outlines surround it."""
    out = None
    for r in rings:
        r = r if r.is_valid else r.buffer(0)
        out = r if out is None else out.symmetric_difference(r)
    return out
