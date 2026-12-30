"""Countries the app can show. The first region (Western Australia) is the app's own data. Every folder under
<data>/regions that holds a region.json is one more, served by the same endpoints under /regions/<id>/api/.

A region folder holds the files listed in earthmine.api.store.FILES, all side by side in the one folder. Any of them
may be missing: that layer is then left out. region.json holds the keys of `Region` plus "note", "areas",
"rock_classes" and "layers", which the web page shows. scripts/peru_app.py writes one and is the example to copy.
"""
from __future__ import annotations

import json
import logging
import re
from collections.abc import Mapping
from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Any

from pyproj import CRS

log = logging.getLogger(__name__)
METHODS = ("model", "rule")


@dataclass(frozen=True)
class Region:
    """What differs from one country to the next. The defaults describe the app's own region."""
    id: str = "wa"
    name: str = "Western Australia"
    crs: str = "EPSG:7851"  # the metre grid of its cells and GeoTIFFs
    disclaimer: str = ("Relative prospectivity ranking for research. Not a probability of discovery, a resource "
                       "estimate or drilling advice.")
    method: str = "model"  # what made the main score: "model" (the AI) or "rule" (a written geology rule)
    method_name: str = "AI model"
    place: str = "Orogenic gold, Yilgarn Craton, Western Australia"  # one line in the PDF report
    register: str = "the state register"  # where the known gold sites come from
    zone_name: str = "MGA"  # how eastings and northings are called there, and the metre grid of each zone
    zones: Mapping[str, int] = field(default_factory=lambda: {  # GDA2020. GDA94 differs by under 2 m
        "49": 7849, "50": 7850, "51": 7851, "52": 7852})
    note: str | None = None
    areas: tuple[Mapping[str, Any], ...] = ()
    rock_classes: tuple[str, ...] = ()
    layers: Mapping[str, Mapping[str, str]] = field(default_factory=dict)  # map layer id -> title, label, description

    @property
    def target_word(self) -> str:
        return "AI target" if self.method == "model" else "Target"

    @property
    def scorer(self) -> str:
        """Who ranked the land, for use in a sentence."""
        return "the model" if self.method == "model" else f"the {self.method_name}"

    @property
    def output_word(self) -> str:
        return "model output" if self.method == "model" else f"from the {self.method_name}"

    @property
    def compared_with(self) -> str:
        """The land each rank is measured against. Separate study areas are ranked apart from each other."""
        return "all scored land in its own study area" if len(self.areas) > 1 else "all scored land"

    def area_at(self, lon: Any, lat: Any) -> Mapping[str, Any] | None:
        """The study area a point is in, if the region is split into areas."""
        if not all(isinstance(v, (int, float)) for v in (lon, lat)):
            return None
        boxes = ((a, a.get("bbox") or ()) for a in self.areas)
        return next((a for a, b in boxes if len(b) == 4 and b[0] <= lon < b[2] and b[1] <= lat < b[3]), None)

    def public(self) -> dict[str, Any]:
        """What the web page needs to know."""
        return {"id": self.id, "name": self.name, "method": self.method, "method_name": self.method_name,
                "register": self.register, "note": self.note, "areas": [dict(a) for a in self.areas],
                "rock_classes": list(self.rock_classes),
                "api": "/api" if self.id == HOME.id else f"/regions/{self.id}/api"}


HOME = Region()


def read(path: Path) -> Region:
    raw = json.loads(path.read_text(encoding="utf-8"))
    known = {f.name for f in fields(Region)}
    if set(raw) - known:
        raise ValueError(f"unknown keys: {sorted(set(raw) - known)}")
    if not re.fullmatch(r"[a-z0-9_-]{2,40}", str(raw.get("id", ""))) or raw["id"] == HOME.id:
        raise ValueError("id must be 2 to 40 small letters, digits, - or _, and not the id of the first region")
    missing = {"name", "crs", "disclaimer", "method", "method_name", "register", "zone_name", "zones"} - set(raw)
    if missing:
        raise ValueError(f"missing keys: {sorted(missing)}")
    if raw["method"] not in METHODS:
        raise ValueError(f"method must be one of {METHODS}")
    if not CRS.from_user_input(raw["crs"]).is_projected:
        raise ValueError("crs must be a metre grid")
    raw.setdefault("place", raw["name"])
    raw |= {k: tuple(raw.get(k, ())) for k in ("areas", "rock_classes")}
    return Region(**raw)


def find(folder: Path) -> list[tuple[Region, Path]]:
    """Every readable region folder. A broken one is logged and left out, so it cannot stop the app."""
    out: list[tuple[Region, Path]] = []
    for path in sorted(folder.glob("*/region.json")):
        try:
            region = read(path)
            if region.id in {r.id for r, _ in out}:
                raise ValueError(f"the id '{region.id}' is used twice")
            out.append((region, path.parent))
        except Exception as e:  # any fault in one country's file must not take the others down
            log.warning("region %s left out: %s", path, e)
    return out
