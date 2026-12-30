"""Windowed reads of remote cloud-optimised GeoTIFFs, so only the study region is transferred.

The saved file keeps the source's native grid, dtype and CRS. No resampling happens here.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import rasterio
from rasterio.merge import merge
from rasterio.warp import transform_bounds
from rasterio.windows import Window, from_bounds

GDAL_ENV = dict(AWS_NO_SIGN_REQUEST="YES", GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="5",
                GDAL_HTTP_RETRY_DELAY="2", GDAL_HTTP_MULTIPLEX="YES", GDAL_CACHEMAX=512,
                CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif")


def fetch_window(url: str, bbox: tuple[float, float, float, float], dest: Path, nodata=None) -> Path:
    """Copy the pixels of url that intersect a lon/lat bbox to dest on the native grid."""
    if dest.exists():
        return dest
    with rasterio.Env(**GDAL_ENV), rasterio.open(url) as src:
        b = transform_bounds("EPSG:4326", src.crs, *bbox)
        f = from_bounds(*b, transform=src.transform)
        c0, r0 = max(0, math.floor(f.col_off)), max(0, math.floor(f.row_off))
        c1 = min(src.width, math.ceil(f.col_off + f.width))
        r1 = min(src.height, math.ceil(f.row_off + f.height))
        w = Window(c0, r0, c1 - c0, r1 - r0)
        data = src.read(window=w)
        prof = dict(driver="GTiff", height=data.shape[1], width=data.shape[2], count=src.count,
                    dtype=data.dtype, crs=src.crs, transform=src.window_transform(w),
                    compress="zstd", num_threads="all_cpus", tiled=True, blockxsize=512, blockysize=512,
                    nodata=src.nodata if nodata is None else nodata)
    _write(dest, data, prof)
    return dest


def mosaic(tiles: list[Path], dest: Path) -> Path:
    if dest.exists():
        return dest
    data, transform = merge([str(t) for t in tiles])
    with rasterio.open(tiles[0]) as s:
        prof = s.profile | dict(compress="zstd", num_threads="all_cpus",
                                height=data.shape[1], width=data.shape[2], transform=transform)
    _write(dest, data, prof)
    return dest


def _write(dest: Path, data: np.ndarray, prof: dict) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.stem + ".part.tif")
    with rasterio.open(tmp, "w", **prof) as d:
        d.write(data)
    tmp.rename(dest)
    dest.chmod(0o444)
