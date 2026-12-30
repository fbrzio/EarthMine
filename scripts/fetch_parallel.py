"""Finish a large download faster on a server that caps each connection: several slices at once, then joined.

Usage: fetch_parallel.py <url> <dest> [connections]
Carries on from <dest>.part if it exists, and from its own slice files if it was stopped.
"""
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests


def slice_(url: str, path: Path, start: int, end: int) -> None:
    """Bytes start..end (inclusive) into path, resuming and retrying until complete."""
    want = end - start + 1
    for attempt in range(60):
        have = path.stat().st_size if path.exists() else 0
        if have >= want:
            return
        try:
            with requests.get(url, headers={"Range": f"bytes={start + have}-{end}"}, stream=True, timeout=60) as r:
                r.raise_for_status()
                if r.status_code != 206:
                    raise OSError("the server ignored the range request")
                with open(path, "ab") as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
        except (requests.RequestException, OSError) as e:
            print(f"{path.name}: retry {attempt + 1} after {type(e).__name__}", flush=True)
            time.sleep(min(30, 2 + attempt))
    raise RuntimeError(f"{path.name} did not finish")


def main(url: str, dest: Path, n: int = 8) -> None:
    if dest.exists():
        return print("already here:", dest)
    total = int(requests.head(url, timeout=60).headers["Content-Length"])
    part = dest.with_name(dest.name + ".part")
    note = dest.with_name(dest.name + ".slices")
    if note.exists():  # a stopped run: keep the same cut points
        saved = [int(v) for v in note.read_text().split()]
        base, n = saved[0], saved[1] if len(saved) > 1 else 8  # another count would move the cuts and mix up bytes
    else:
        base = part.stat().st_size if part.exists() else 0
        note.write_text(f"{base} {n}")
    step = -(-(total - base) // n)
    jobs = [(dest.with_name(f"{dest.name}.slice{i}"), base + i * step, min(base + (i + 1) * step, total) - 1)
            for i in range(n) if base + i * step < total]
    with ThreadPoolExecutor(n) as ex:
        list(ex.map(lambda j: slice_(url, *j), jobs))
    with open(part, "ab") as out:
        if out.tell() != base:
            raise RuntimeError("the first part changed size while the slices were downloading")
        for p, _, _ in jobs:
            with open(p, "rb") as f:
                while chunk := f.read(1 << 24):
                    out.write(chunk)
    if part.stat().st_size != total:
        raise RuntimeError(f"joined file is {part.stat().st_size} bytes, expected {total}")
    part.rename(dest)
    for p, _, _ in jobs:
        p.unlink()
    note.unlink()
    print("done:", dest, total, flush=True)


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 8)
