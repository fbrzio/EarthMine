"""Turn the model's GeoTIFF maps into pictures a web map can show (PNG in Web Mercator, see-through where empty)."""
from __future__ import annotations

import io
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import rasterio
from matplotlib import colormaps
from matplotlib.colors import to_hex
from PIL import Image
from pyproj import Transformer
from rasterio.transform import from_bounds
from rasterio.warp import Resampling, calculate_default_transform, reproject, transform_bounds

# "range" fixes the colour scale. None means: from zero to the 99th percentile of the data, so detail stays visible.
SPECS: dict[str, dict] = {
    "prospectivity": dict(
        title="Prospectivity", cmap="viridis", range=(0.0, 1.0), label="Prospectivity rank (0 to 1)",
        description="Rank of each 500 m cell against all scored land. 1 is the most prospective, 0 the least. "
                    "It is a ranking, not a chance of finding gold."),
    "uncertainty": dict(
        title="Uncertainty", cmap="magma", range=None, label="Spread of the rank between model runs",
        description="How much repeated model runs disagree about a cell's rank. Higher means less certain."),
    "out_of_distribution": dict(
        title="Outside training range", cmap="inferno", range=None, label="Share of inputs outside training range",
        description="Share of a cell's inputs that lie outside the range the model saw in training. "
                    "Higher means the score is less reliable there."),
    "coverage": dict(
        title="Data coverage", cmap="cividis", range=(0.0, 1.0), label="Share of inputs with data (0 to 1)",
        description="Share of the input layers that hold real data for the cell. Low coverage means a weaker score."),
    "ai_model": dict(
        title="AI model ranking", cmap="viridis", range=(0.0, 1.0), label="AI model rank (0 to 1)",
        description="The AI model's rank of each cell, where the main map comes from something else."),
}


LEVELS = 255  # colour steps in a picture; entry 255 of the palette is see-through


@dataclass(frozen=True)
class Picture:
    png: bytes
    bounds: list[list[float]]  # lon/lat corners: top left, top right, bottom right, bottom left
    vmin: float
    vmax: float
    etag: str


def warp(path: Path, dst_crs: str, max_side: int = 2048) -> tuple[np.ndarray, tuple[float, float, float, float]]:
    """Band 1 of a GeoTIFF in another CRS: the array (NaN where empty) and its west, south, east, north edges.

    Small rasters are enlarged a whole number of times so single cells stay sharp. Large ones are averaged down.
    """
    with rasterio.open(path) as src:
        if src.crs is None:
            raise ValueError("the raster has no coordinate system")
        a = src.read(1).astype("float32")
        if src.nodata is not None and not np.isnan(src.nodata):
            a[a == src.nodata] = np.nan
        _, w, h = calculate_default_transform(src.crs, dst_crs, src.width, src.height, *src.bounds)
        side = max(w, h)
        k = float(min(3, max_side // side)) if side <= max_side else max_side / side
        w, h = max(1, round(w * k)), max(1, round(h * k))
        # The picture covers the whole raster exactly, so no edge cell is cut off.
        west, south, east, north = transform_bounds(src.crs, dst_crs, *src.bounds, densify_pts=21)
        out = np.full((h, w), np.nan, dtype="float32")
        reproject(a, out, src_transform=src.transform, src_crs=src.crs, src_nodata=np.nan,
                  dst_transform=from_bounds(west, south, east, north, w, h), dst_crs=dst_crs, dst_nodata=np.nan,
                  resampling=Resampling.nearest if k >= 1 else Resampling.average)
    return out, (west, south, east, north)


def colour_range(values: np.ndarray, fixed: tuple[float, float] | None) -> tuple[float, float]:
    if fixed is not None:
        return fixed
    hi = float(np.percentile(values, 99)) if values.size else 0.0
    if hi <= 0:
        hi = float(values.max()) if values.size and values.max() > 0 else 1.0
    return 0.0, float(f"{hi:.3g}")


def render(path: Path, layer_id: str, etag: str = "") -> Picture:
    spec = SPECS[layer_id]
    a, (west, south, east, north) = warp(path, "EPSG:3857")
    ok = np.isfinite(a)
    vmin, vmax = colour_range(a[ok], spec["range"])
    # A palette picture: 255 colour steps and one see-through entry. A quarter of the size of full colour, and
    # the eye cannot tell 255 steps of one colour scale from more.
    level = np.clip((np.where(ok, a, vmin) - vmin) / (vmax - vmin), 0, 1)
    index = np.where(ok, np.round(level * (LEVELS - 1)), LEVELS).astype("uint8")
    palette = colormaps[spec["cmap"]](np.linspace(0, 1, LEVELS), bytes=True)[:, :3]
    img = Image.fromarray(index, mode="P")
    img.putpalette(np.vstack([palette, [[0, 0, 0]]]).astype("uint8").tobytes())
    buf = io.BytesIO()
    img.save(buf, format="PNG", transparency=LEVELS, optimize=True)
    to_wgs = Transformer.from_crs(3857, 4326, always_xy=True)
    (lon_w, lat_n), (lon_e, lat_s) = to_wgs.transform(west, north), to_wgs.transform(east, south)
    corners = [[lon_w, lat_n], [lon_e, lat_n], [lon_e, lat_s], [lon_w, lat_s]]
    return Picture(png=buf.getvalue(), bounds=[[round(x, 7), round(y, 7)] for x, y in corners],
                   vmin=vmin, vmax=vmax, etag=etag)


def legend(layer_id: str, pic: Picture, steps: int = 9) -> dict:
    cmap = colormaps[SPECS[layer_id]["cmap"]]
    return {"min": pic.vmin, "max": pic.vmax, "label": SPECS[layer_id]["label"],
            "colors": [to_hex(cmap(i / (steps - 1))) for i in range(steps)]}
