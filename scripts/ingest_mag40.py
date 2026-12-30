"""Download the statewide 40 m magnetic grids (about 7 GB each). Downloads this large need the owner's go-ahead.

Approved by the owner on 2026-12-29.
"""
import shutil
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote

from earthmine import config
from earthmine.ingestion.download import download, record

BASE = "https://geodownloads.dmp.wa.gov.au/downloads/geophysics/72204/WA_Magnetics_40m/"
FILES = {
    "rtp_40m.zip": "Reduced_to_pole_(RTP)_of_TMI_grid.zip",
    "rtp_1vd_40m.zip": "First_vertical_derivative_(1VD)_of_TMI-RTP_grid.zip",
    "tmi_40m.zip": "Total_Magnetic_Intensity_(TMI)_grid.zip",
    "tmi_1vd_40m.zip": "First_vertical_derivative_(1VD)_of_TMI_grid.zip",
}
KEEP_FREE = 10 * 10**9


def one(item):
    name, remote = item
    dest, url = config.RAW / "mag_40m" / name, BASE + quote(remote, safe="()")
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        return print(name, "already here", flush=True)
    if shutil.disk_usage(dest.parent).free < KEEP_FREE + 8 * 10**9:
        return print(name, "skipped: not enough free disk", flush=True)
    download(url, dest, max_bytes=8 * 10**9)
    record("mag_40m", dest, url)
    print(name, "done", dest.stat().st_size, flush=True)


if __name__ == "__main__":
    with ThreadPoolExecutor(2) as ex:
        list(ex.map(one, FILES.items()))
