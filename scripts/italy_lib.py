"""Shared pieces for the Italy run: one national grid, folders, and raster helpers.

The grid is in ETRS89 / LAEA Europe (EPSG:3035), an equal-area projection, so "the best 10% of land" means
the same amount of ground in the Alps and in Sicily. Cells are 500 m; rasters are first put on a 100 m grid.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import rasterio
from affine import Affine
from rasterio.warp import Resampling, reproject, transform_bounds
from scipy import ndimage as ndi

from earthmine import config
from earthmine.geospatial.grid import Grid

BBOX = (6.5, 35.4, 18.6, 47.2)  # west, south, east, north
CRS = "EPSG:3035"
RAW, INTERIM, PROCESSED = config.RAW / "italy", config.INTERIM / "italy", config.PROCESSED / "italy"
CAP = 10_000.0  # distances are capped so they cannot act as map coordinates


def grid(cell: int = 500, fine: int = 100) -> Grid:
    return Grid.from_bbox(BBOX, CRS, cell, fine)


def warp_into(out: np.ndarray, path: Path, g: Grid, resampling=Resampling.average, band: int = 1) -> None:
    """Put one raster file onto the fine grid, touching only the part of `out` it covers."""
    with rasterio.open(path) as d:
        b = transform_bounds(d.crs, g.crs, *d.bounds, densify_pts=21)
        c0, c1 = max(0, math.floor((b[0] - g.x0) / g.fine)), min(out.shape[1], math.ceil((b[2] - g.x0) / g.fine))
        r0, r1 = max(0, math.floor((g.y1 - b[3]) / g.fine)), min(out.shape[0], math.ceil((g.y1 - b[1]) / g.fine))
        if c1 <= c0 or r1 <= r0:
            return
        sub = np.full((r1 - r0, c1 - c0), np.nan, "float32")
        reproject(d.read(band).astype("float32"), sub, src_transform=d.transform, src_crs=d.crs,
                  src_nodata=d.nodata, dst_transform=Affine(g.fine, 0, g.x0 + c0 * g.fine, 0, -g.fine,
                                                             g.y1 - r0 * g.fine),
                  dst_crs=g.crs, dst_nodata=np.nan, resampling=resampling, num_threads=4)
        ok = np.isfinite(sub)
        out[r0:r1, c0:c1][ok] = sub[ok]


def save_fine(a: np.ndarray, g: Grid, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(dest, "w", driver="GTiff", height=a.shape[0], width=a.shape[1], count=1, dtype="float32",
                       crs=g.crs, transform=g.fine_transform, nodata=np.nan, compress="zstd", predictor=3,
                       tiled=True, num_threads="all_cpus", BIGTIFF="IF_SAFER") as d:
        d.write(a.astype("float32"), 1)


def load_fine(path: Path) -> np.ndarray:
    with rasterio.open(path) as d:
        return d.read(1)


def cell_stat(fine: np.ndarray, g: Grid, stat: str) -> np.ndarray:
    """One value per 500 m cell from its 100 m pixels, ignoring missing pixels. Done in strips to save memory."""
    f = {"mean": np.nanmean, "std": np.nanstd, "min": np.nanmin, "max": np.nanmax}[stat]
    out = np.full(g.nrow * g.ncol, np.nan, "float32")
    k, step = g.k, 256
    with np.errstate(all="ignore"):
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            for r in range(0, g.nrow, step):
                n = min(step, g.nrow - r)
                a = fine[r * k:(r + n) * k].reshape(n, k, g.ncol, k).swapaxes(1, 2).reshape(n, g.ncol, k * k)
                out[r * g.ncol:(r + n) * g.ncol] = f(a, axis=-1).ravel()
    return out


def box_mean(a: np.ndarray, pixels: int) -> np.ndarray:
    """Moving average over a square window that ignores missing values."""
    ok = np.isfinite(a)
    w = ndi.uniform_filter(ok.astype("float32"), pixels, mode="constant")
    s = ndi.uniform_filter(np.where(ok, a, 0).astype("float32"), pixels, mode="constant")
    return np.where(w > 1e-3, s / np.maximum(w, 1e-3), np.nan).astype("float32")
