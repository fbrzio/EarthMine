"""Machine-readable dataset registry. Unknown facts stay null; nothing is guessed."""
from __future__ import annotations

import json
from datetime import date
from enum import StrEnum
from pathlib import Path

from pydantic import BaseModel, ConfigDict, model_validator

from earthmine import config


class LicenceStatus(StrEnum):
    clear = "clear"
    conflicting = "conflicting"
    non_commercial = "non_commercial"
    unknown = "unknown"


class Status(StrEnum):
    downloaded = "downloaded"
    available = "available"  # endpoint opened successfully, not ingested
    blocked = "blocked"  # network policy, login or manual export
    unverified = "unverified"  # known only from a listing or search result


class Dataset(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    name: str
    provider: str
    category: str
    source_url: str
    endpoint: str | None = None
    format: str | None = None
    size_bytes: int | None = None
    attributes: list[str] | None = None
    coverage: str | None = None
    resolution: str | None = None
    crs: str | None = None
    collected: str | None = None
    published: str | None = None
    quality_notes: str | None = None
    licence: str | None = None
    licence_status: LicenceStatus = LicenceStatus.unknown
    status: Status = Status.unverified
    verified_on: date | None = None
    model_use: str | None = None
    notes: str | None = None

    @model_validator(mode="after")
    def _verified_needs_date(self):
        if self.status in (Status.downloaded, Status.available) and not (self.verified_on and self.endpoint):
            raise ValueError(f"{self.id}: status {self.status} requires verified_on and endpoint")
        return self

    @property
    def commercial_ok(self) -> bool:
        return self.licence_status == LicenceStatus.clear


def load_registry(path: Path | None = None) -> dict[str, Dataset]:
    raw = config.load("datasets.yaml") if path is None else __import__("yaml").safe_load(path.read_text())
    items = [Dataset(**d) for d in raw["datasets"]]
    out = {d.id: d for d in items}
    if len(out) != len(items):
        raise ValueError("duplicate dataset ids in registry")
    return out


def export_registry(dest: Path | None = None) -> Path:
    dest = dest or config.METADATA / "dataset_registry.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    rows = [d.model_dump(mode="json") for d in load_registry().values()]
    dest.write_text(json.dumps(rows, indent=2) + "\n")
    return dest
