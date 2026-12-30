"""Concentration units and censored assays."""
from __future__ import annotations

import numpy as np
import pandas as pd

TO_PPM = {"ppm": 1.0, "g/t": 1.0, "gpt": 1.0, "mg/kg": 1.0, "ppb": 1e-3, "pct": 1e4, "%": 1e4}
WACHEM_MISSING = -9999.0


def to_ppm(value, unit: str):
    try:
        return np.multiply(value, TO_PPM[unit.strip().lower()])
    except KeyError:
        raise ValueError(f"unknown concentration unit: {unit!r}") from None


def decode_censored(raw: pd.Series, missing: float = WACHEM_MISSING) -> pd.DataFrame:
    """Decode the WACHEM convention: -9999 = not measured, other negatives = below |value|.

    Returns value (null unless detected), detection_limit and qualifier ('=', '<' or null).
    A zero is not a valid assay result, so it is treated as not measured and never invented.
    """
    v = pd.to_numeric(raw, errors="coerce")
    absent = v.isna() | (v == missing) | (v == 0)
    below = ~absent & (v < 0)
    q = pd.Series(pd.NA, index=v.index, dtype="string").mask(below, "<").mask(~absent & (v > 0), "=")
    return pd.DataFrame({"value": v.where(~absent & (v > 0)), "detection_limit": (-v).where(below),
                         "qualifier": q})


def substitute_half_limit(d: pd.DataFrame) -> pd.Series:
    """Half-limit substitution, for rank or log-smoothed features only. Never for reported grades."""
    return d["value"].fillna(d["detection_limit"] / 2)


def censor_to_common_level(d: pd.DataFrame, quantile: float = 0.25) -> pd.Series:
    """Values for smoothed features when laboratories used different detection limits.

    Half-limit substitution alone makes "nothing found below 4 ppm" look like 2 ppm, which can be a strong
    anomaly for bismuth or antimony. So one level is set per element: the lower quartile of detected values.
    Detected values under it, and censored values whose limit is at or under it, become half that level.
    Censored values with a higher limit carry no usable information and become missing.
    """
    v, dl = d["value"], d["detection_limit"]
    if not v.notna().any():
        return v.copy()
    level = float(v.quantile(quantile))
    out = v.where(v >= level, level / 2).where(v.notna())
    return out.where(~(dl <= level), level / 2)
