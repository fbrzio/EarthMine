"""Regular grid in the working CRS. A fine raster grid nests exactly inside the model cells."""
from __future__ import annotations

from dataclasses import dataclass

import geopandas as gpd
import numpy as np
from affine import Affine
from pyproj import Transformer
from shapely.geometry import box


@dataclass(frozen=True)
class Grid:
    x0: float  # west edge
    y1: float  # north edge
    cell: int
    fine: int
    nrow: int
    ncol: int
    crs: str

    @classmethod
    def from_bbox(cls, bbox, crs: str, cell: int, fine: int, snap: int = 1000) -> Grid:
        """Origin snaps to a common multiple so 250, 500 and 1000 m grids nest."""
        if cell % fine or snap % cell:
            raise ValueError("fine must divide cell, and cell must divide snap")
        b = region_polygon(bbox, crs).bounds
        x0, y0 = np.floor(b[0] / snap) * snap, np.floor(b[1] / snap) * snap
        x1, y1 = np.ceil(b[2] / snap) * snap, np.ceil(b[3] / snap) * snap
        return cls(x0, y1, cell, fine, int((y1 - y0) / cell), int((x1 - x0) / cell), crs)

    @property
    def k(self) -> int:
        return self.cell // self.fine

    @property
    def fine_shape(self):
        return self.nrow * self.k, self.ncol * self.k

    @property
    def fine_transform(self):
        return Affine(self.fine, 0, self.x0, 0, -self.fine, self.y1)

    @property
    def transform(self):
        return Affine(self.cell, 0, self.x0, 0, -self.cell, self.y1)

    def centres(self):
        x = self.x0 + (np.arange(self.ncol) + 0.5) * self.cell
        y = self.y1 - (np.arange(self.nrow) + 0.5) * self.cell
        return np.meshgrid(x, y)

    def index(self, x, y):
        """Flat cell id for projected points; -1 outside the grid."""
        c = np.floor((np.asarray(x) - self.x0) / self.cell).astype(int)
        r = np.floor((self.y1 - np.asarray(y)) / self.cell).astype(int)
        ok = (r >= 0) & (r < self.nrow) & (c >= 0) & (c < self.ncol)
        return np.where(ok, r * self.ncol + c, -1)

    def blocks(self, fine_arr: np.ndarray) -> np.ndarray:
        """Reshape a fine raster to (nrow, ncol, k*k) for aggregation."""
        k = self.k
        a = fine_arr.reshape(self.nrow, k, self.ncol, k).swapaxes(1, 2)
        return a.reshape(self.nrow, self.ncol, k * k)


def region_polygon(bbox, crs: str):
    """Densified lon/lat box in a projected CRS, so its curved edges are followed."""
    return gpd.GeoSeries([box(*bbox).segmentize(0.05)], crs=4326).to_crs(crs).iloc[0]


def to_lonlat(x, y, crs: str):
    return Transformer.from_crs(crs, 4326, always_xy=True).transform(x, y)
