"""Paths and YAML configuration. Region and mineral are configuration, never code."""
from __future__ import annotations

import logging
import os
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
CONFIG_DIR = ROOT / "configs"


def _dotenv(path: Path) -> dict[str, str]:
    """KEY=VALUE lines from .env. Real environment variables win over the file."""
    if not path.exists():
        return {}
    rows = (ln.split("=", 1) for ln in path.read_text().splitlines() if "=" in ln and not ln.lstrip().startswith("#"))
    return {k.strip(): v.strip().strip("'\"") for k, v in rows}


ENV = _dotenv(ROOT / ".env") | dict(os.environ)
# Large files (raw, interim, processed) may live on another drive. Metadata is small and stays with the code.
DATA_DIR = Path(ENV.get("EARTHMINE_DATA_DIR") or ROOT / "data")
RAW, INTERIM, PROCESSED = DATA_DIR / "raw", DATA_DIR / "interim", DATA_DIR / "processed"
METADATA = ROOT / "data" / "metadata"
REPORTS, MAPS = ROOT / "outputs" / "reports", ROOT / "outputs" / "maps"


def load(name: str) -> dict:
    return yaml.safe_load((CONFIG_DIR / name).read_text())


def areas() -> dict[str, list[float]]:
    """Every study area and its lon/lat box. "main" is the original region."""
    c = load("pilot.yaml")
    e = c.get("expansion", {})
    return {"main": c["region"]["bbox_wgs84"], **e.get("train", {}), **e.get("locked_test", {}),
            **e.get("fresh_test", {})}


def study_box(pad: float = 0.5) -> tuple[float, float, float, float]:
    """One lon/lat box around every study area, so craton-wide layers reach past the outermost area."""
    b = list(areas().values())
    return (min(v[0] for v in b) - pad, min(v[1] for v in b) - pad, max(v[2] for v in b) + pad,
            max(v[3] for v in b) + pad)


def area_dir(base: Path, area: str) -> Path:
    return base if area == "main" else base / "areas" / area


def setup_logging(level: int = logging.INFO) -> None:
    logging.basicConfig(level=level, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
