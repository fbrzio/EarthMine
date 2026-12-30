"""Coordinate validation. Problems are flagged; records are never moved or dropped here."""
from __future__ import annotations

import numpy as np
import pandas as pd


def coordinate_flags(lon, lat, bbox: tuple[float, float, float, float], pad: float = 0.01) -> pd.Series:
    """Return 'ok', 'missing', 'swapped', 'outside_region' or 'invalid' for each point."""
    lon, lat = np.asarray(lon, float), np.asarray(lat, float)
    w, s, e, n = bbox

    def inside(x, y):
        return (x >= w - pad) & (x <= e + pad) & (y >= s - pad) & (y <= n + pad)

    return pd.Series(np.select(
        [np.isnan(lon) | np.isnan(lat), inside(lon, lat), inside(lat, lon),
         (np.abs(lon) > 180) | (np.abs(lat) > 90)],
        ["missing", "ok", "swapped", "invalid"], "outside_region"))
