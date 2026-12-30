"""Verified downloads: size check, retry, resume, checksum, read-only raw files, manifest."""
from __future__ import annotations

import hashlib
import json
import logging
import time
import zipfile
from datetime import UTC, datetime
from pathlib import Path

import requests

from earthmine import config

log = logging.getLogger(__name__)
CHUNK = 1 << 20
MAX_BYTES = 5 * 10**9  # above this a person must approve


class DownloadTooLarge(RuntimeError):
    pass


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while b := f.read(CHUNK):
            h.update(b)
    return h.hexdigest()


def remote_size(url: str, session=requests) -> int | None:
    """Size in bytes, or None when the server will not say. Signed links refuse HEAD, so a one-byte GET is tried."""
    try:
        r = session.head(url, allow_redirects=True, timeout=60)
        r.raise_for_status()
        if n := r.headers.get("Content-Length"):
            return int(n)
    except requests.RequestException:
        pass
    try:
        with session.get(url, headers={"Range": "bytes=0-0"}, stream=True, timeout=60) as r:
            r.raise_for_status()
            total = r.headers.get("Content-Range", "").rpartition("/")[2]
            return int(total) if total.isdigit() else None
    except requests.RequestException:
        return None


def manifest_path(manifest: Path | None = None) -> Path:
    return manifest or config.METADATA / "manifest.jsonl"


def relative(path: Path) -> str:
    """Path as stored in the manifest: relative to the data folder, with forward slashes on every system."""
    return path.relative_to(config.DATA_DIR).as_posix() if path.is_relative_to(config.DATA_DIR) else path.as_posix()


def recorded(manifest: Path | None = None) -> set[str]:
    m = manifest_path(manifest)
    if not m.exists():
        return set()
    return {json.loads(x)["file"].replace("\\", "/") for x in m.read_text(encoding="utf-8").splitlines() if x.strip()}


def ensure_recorded(dataset_id: str, path: Path, url: str, manifest: Path | None = None, **extra) -> None:
    """Add a manifest row for a file that is on disk without one, such as after a stop between save and record."""
    if relative(path) not in recorded(manifest):
        record(dataset_id, path, url, manifest, **extra)


def record(dataset_id: str, path: Path, url: str, manifest: Path | None = None, **extra) -> dict:
    """Append one provenance row to the manifest."""
    manifest = manifest_path(manifest)
    manifest.parent.mkdir(parents=True, exist_ok=True)
    digest = sha256(path)
    row = {
        "dataset_id": dataset_id,
        "file": relative(path),
        "url": url,
        "bytes": path.stat().st_size,
        "sha256": digest,
        "dataset_version": f"{datetime.now(UTC):%Y%m%d}-{digest[:8]}",
        "retrieved_at": datetime.now(UTC).isoformat(timespec="seconds"),
        **extra,
    }
    with manifest.open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(row) + "\n")
    return row


def download(url: str, dest: Path, *, max_bytes: int = MAX_BYTES, retries: int = 4, backoff: float = 2.0,
             session=requests) -> Path:
    """Download to dest, resuming a partial file. An existing dest is never overwritten.

    A try that made progress does not count against `retries`, so a long download survives many short stalls.
    """
    if dest.exists():
        return dest
    size = remote_size(url, session)
    if size and size > max_bytes:
        raise DownloadTooLarge(f"{url} is {size / 1e9:.1f} GB, limit {max_bytes / 1e9:.1f} GB")
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    attempt = 0
    while True:
        have = part.stat().st_size if part.exists() else 0
        if size and have > size:
            part.unlink()
            have = 0
        try:
            if not (size and have == size):
                headers = {"Range": f"bytes={have}-"} if have else {}
                with session.get(url, headers=headers, stream=True, timeout=120) as r:
                    r.raise_for_status()
                    mode = "ab" if have and r.status_code == 206 else "wb"  # server may ignore Range
                    with part.open(mode) as f:
                        for b in r.iter_content(CHUNK):
                            f.write(b)
            got = part.stat().st_size
            if size and got != size:
                raise OSError(f"incomplete: {got} of {size} bytes")
            part.rename(dest)
            dest.chmod(0o444)
            return dest
        except (requests.RequestException, OSError) as e:
            grew = part.exists() and part.stat().st_size > have
            attempt = 0 if grew else attempt + 1
            if attempt > retries:
                raise
            log.warning("retry %d for %s: %s", attempt, url, e)
            time.sleep(backoff * 2**attempt)


def safe_extract(archive: Path, dest: Path, max_total: int = 20 * 10**9) -> list[Path]:
    """Extract a zip, refusing path traversal, links and oversized contents."""
    dest = dest.resolve()
    with zipfile.ZipFile(archive) as z:
        infos = z.infolist()
        if sum(i.file_size for i in infos) > max_total:
            raise DownloadTooLarge(f"{archive} expands beyond {max_total} bytes")
        for i in infos:
            is_link = (i.external_attr >> 16) & 0o170000 == 0o120000
            if is_link or not (dest / i.filename).resolve().is_relative_to(dest):
                raise ValueError(f"unsafe archive member: {i.filename}")
        try:  # each member's checksum is verified as it is unpacked, so a separate test pass is not needed
            z.extractall(dest)
        except zipfile.BadZipFile as e:
            raise ValueError(f"corrupt archive member: {e}") from e
        return [dest / i.filename for i in infos if not i.is_dir()]
