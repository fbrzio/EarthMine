import io
import json
import zipfile

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin

from earthmine.ingestion import arcgis, download, raster, registry


class Resp:
    def __init__(self, body=b"", status=200, headers=None, js=None):
        self.body, self.status_code, self.headers, self._js = body, status, headers or {}, js

    def __enter__(self):
        return self

    def __exit__(self, *a):
        pass

    def raise_for_status(self):
        pass

    def json(self):
        return self._js

    def iter_content(self, n):
        yield self.body


class FlakyServer:
    """Drops the first transfer half way, then honours Range."""

    def __init__(self, data, size=None):
        self.data, self.size, self.ranges = data, size or len(data), []

    def head(self, url, **k):
        return Resp(headers={"Content-Length": str(self.size)})

    def get(self, url, headers=None, **k):
        rng = (headers or {}).get("Range")
        self.ranges.append(rng)
        if len(self.ranges) == 1:
            return Resp(self.data[: len(self.data) // 2])
        start = int(rng.split("=")[1].rstrip("-")) if rng else 0
        return Resp(self.data[start:], 206 if rng else 200)


def test_download_resumes_and_checksums(tmp_path):
    data = bytes(range(256)) * 40
    s = FlakyServer(data)
    p = download.download("http://x/f", tmp_path / "f.bin", backoff=0, session=s)
    assert p.read_bytes() == data
    assert s.ranges == [None, f"bytes={len(data) // 2}-"]
    assert p.stat().st_mode & 0o222 == 0
    row = download.record("ds", p, "http://x/f", manifest=tmp_path / "m.jsonl")
    assert json.loads((tmp_path / "m.jsonl").read_text())["sha256"] == download.sha256(p) == row["sha256"]


def test_download_refuses_oversize(tmp_path):
    with pytest.raises(download.DownloadTooLarge):
        download.download("http://x/f", tmp_path / "f", max_bytes=10, session=FlakyServer(b"a", size=11))


def test_zip_traversal_rejected(tmp_path):
    z = tmp_path / "a.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("../evil.txt", "x")
    with pytest.raises(ValueError, match="unsafe"):
        download.safe_extract(z, tmp_path / "out")
    assert not (tmp_path / "evil.txt").exists()


class Arc:
    def __init__(self, n, page, reported=None):
        self.n, self.page, self.reported = n, page, reported or n

    def get(self, url, params=None, **k):
        if not url.endswith("/query"):
            return Resp(js={"name": "L", "maxRecordCount": self.page, "objectIdField": "OID", "fields": []})
        if params.get("returnCountOnly"):
            return Resp(js={"count": self.reported})
        o = params["resultOffset"]
        ids = range(o, min(o + self.page, self.n))
        feats = [{"type": "Feature", "geometry": None, "properties": {"OID": i}} for i in ids]
        return Resp(js={"features": feats})


def test_arcgis_pages_until_server_count():
    fc = arcgis.fetch_layer("http://x/0", bbox=(1, 2, 3, 4), session=Arc(25, 10))
    assert [f["properties"]["OID"] for f in fc["features"]] == list(range(25))


def test_arcgis_count_mismatch_raises():
    with pytest.raises(arcgis.ArcGISError, match="server count"):
        arcgis.fetch_layer("http://x/0", session=Arc(20, 10, reported=30))


def test_window_keeps_native_grid(tmp_path):
    src = tmp_path / "src.tif"
    a = np.arange(10000, dtype="float32").reshape(100, 100)
    with rasterio.open(src, "w", driver="GTiff", height=100, width=100, count=1, dtype="float32",
                       crs="EPSG:4326", transform=from_origin(120, -29, 0.01, 0.01)) as d:
        d.write(a, 1)
    out = raster.fetch_window(str(src), (120.2, -29.5, 120.4, -29.3), tmp_path / "o.tif")
    with rasterio.open(out) as d, rasterio.open(src) as s:
        assert d.res == s.res
        x, y = 120.305, -29.405
        assert next(d.sample([(x, y)]))[0] == next(s.sample([(x, y)]))[0]


def test_registry_loads_and_requires_evidence():
    assert registry.load_registry()
    with pytest.raises(ValueError, match="requires"):
        registry.Dataset(id="a", name="a", provider="p", category="c", source_url="u", status="downloaded")


def test_zip_roundtrip(tmp_path):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as f:
        f.writestr("d/a.txt", "hi")
    (tmp_path / "ok.zip").write_bytes(b.getvalue())
    assert download.safe_extract(tmp_path / "ok.zip", tmp_path / "o")[0].read_text() == "hi"


def test_only_rows_on_the_box_edge_are_dropped():
    from earthmine.ingestion.arcgis import drop_edge_rows

    def f(i, x):
        return {"properties": {"oid": i}, "geometry": {"type": "Point", "coordinates": [x, 0.5]}}

    feats = [f(1, 0.5), f(2, 1.0000000001), f(3, 0.7)]
    kept = drop_edge_rows(feats, "oid", (0, 0, 1, 1), ids={1})
    assert [k["properties"]["oid"] for k in kept] == [1, 3]  # 3 is inside but unlisted: kept, so the count check fails
