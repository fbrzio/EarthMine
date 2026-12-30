"""Image layers for the whole Yilgarn study box: a sharp magnetic stack (50 m) and a wide geology stack (150 m)."""
from __future__ import annotations

import json

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
import xarray as xr
from affine import Affine
from rasterio.features import rasterize
from rasterio.warp import Resampling, reproject
from scipy import ndimage as ndi

from earthmine import config
from earthmine.geospatial.grid import region_polygon
from earthmine.preprocessing.geology import CLASSES

FINE, WIDE, CRS = 50, 150, "EPSG:7851"
MARGIN = 6000
ROCKS = {"ultramafic": ["ultramafic"], "mafic_volcanic": ["mafic_volcanic"], "mafic_intrusive": ["mafic_intrusive"],
         "felsic_volcanic": ["felsic_volcanic"], "sedimentary": ["sedimentary"], "bif_chert": ["bif_chert"],
         "late_basin": ["late_basin"], "granite": ["granite", "syenite"], "gneiss": ["gneiss"]}
HOME = config.INTERIM / "images"


def frame():
    """West and north edge, and size in fine pixels. Edges sit on whole kilometres, so 500 m cells line up."""
    b = np.array([region_polygon(v, CRS).bounds for v in config.areas().values()])
    x0, y0 = (np.floor((b[:, i].min() - MARGIN) / 3000) * 3000 for i in (0, 1))
    x1, y1 = (np.ceil((b[:, i].max() + MARGIN) / 3000) * 3000 for i in (2, 3))
    return x0, y1, int((y1 - y0) / FINE), int((x1 - x0) / FINE)


def box_mean(a, metres, px):
    return ndi.uniform_filter(a, max(3, int(metres / px) | 1), mode="nearest")


def pool(a, k):
    h, w = a.shape[0] // k, a.shape[1] // k
    return a[:h * k, :w * k].reshape(h, k, w, k).mean((1, 3), dtype="float32")


def squash(a, scale):
    return np.arcsinh(a / scale).astype("float16")


def even_out(a, metres, px):
    """Divide by local strength, so densely and sparsely flown ground look alike."""
    s = np.sqrt(np.maximum(box_mean(a * a, metres, px), 0))  # running sums can dip just below zero
    return np.clip(a / (s + 0.25 * np.median(s)), -8, 8).astype("float16")


def check_layer(name, a):
    """A blank or broken layer must stop the build, because a network would train on it without complaint."""
    if not np.isfinite(a).all():
        raise ValueError(f"{name} has missing values")
    if float(np.float32(a[::7, ::7]).std()) < 1e-3:
        raise ValueError(f"{name} is blank")


def magnetics(name, shape, tf, fill="zero"):
    """A 40 m grid on the image frame. Ground with no survey must be rare inside every study area."""
    out = np.full(shape, np.nan, "float32")
    with rasterio.open(config.INTERIM / "mag_40m" / f"{name}.tif") as r:
        reproject(rasterio.band(r, 1), out, dst_transform=tf, dst_crs=CRS, dst_nodata=np.nan,
                  resampling=Resampling.bilinear, num_threads=4)
    gap = np.isnan(out)
    for a, box in config.areas().items():  # the sea off the south coast is the only large gap expected
        x0, y0, x1, y1 = region_polygon(box, CRS).bounds
        (c0, r0), (c1, r1) = ~tf * (x0, y1), ~tf * (x1, y0)
        share = float(gap[int(r0):int(r1):5, int(c0):int(c1):5].mean())
        if share > 0.25:
            raise ValueError(f"{name}: {share:.0%} of {a} has no magnetic data")
        if share > 0.01:
            print(f"{name}: {share:.1%} of {a} has no magnetic data (filled)", flush=True)
    out[gap] = 0.0 if fill == "zero" else float(np.nanmedian(out[::9, ::9]))
    return out


def gravity(shape, tf):
    out = np.full(shape, np.nan, "float32")
    for a in config.areas():
        with xr.open_dataset(config.area_dir(config.RAW, a) / "gravmap_2019/grv_cscba.nc", engine="netcdf4") as x:
            v = x["Band1"].sortby("lat", ascending=False).sortby("lon")
            lat, lon, s = v.lat.values, v.lon.values, v.values.astype("float32")
        dx, dy = float(np.diff(lon).mean()), float(-np.diff(lat).mean())
        t = np.full(shape, np.nan, "float32")
        reproject(s, t, src_transform=Affine(dx, 0, lon[0] - dx / 2, 0, -dy, lat[0] + dy / 2), src_crs="EPSG:4283",
                  src_nodata=np.nan, dst_transform=tf, dst_crs=CRS, dst_nodata=np.nan,
                  resampling=Resampling.bilinear, num_threads=4)
        out = np.where(np.isnan(out), t, out)
    near = ndi.distance_transform_edt(np.isnan(out), return_distances=False, return_indices=True)
    return out[tuple(near)]


def vectors(kind):
    parts = []
    for a in config.areas():
        if kind == "dykes":
            t = gpd.read_file(config.area_dir(config.RAW, a) / "dyke_suites/region.geojson", engine="pyogrio")
        else:
            t = gpd.read_parquet(config.area_dir(config.PROCESSED, a) / f"geological_{kind}.parquet")
        parts.append(t.to_crs(CRS))
    return pd.concat(parts, ignore_index=True)


def build():
    HOME.mkdir(parents=True, exist_ok=True)
    x0, y1, h, w = frame()
    k = WIDE // FINE
    tf, tw = Affine(FINE, 0, x0, 0, -FINE, y1), Affine(WIDE, 0, x0, 0, -WIDE, y1)
    small = (h // k, w // k)
    wide = {}
    rtp, vd = magnetics("rtp_40m", (h, w), tf, "median"), magnetics("rtp_1vd_40m", (h, w), tf)
    (HOME / "meta.json").unlink(missing_ok=True)  # no meta file means the layers are not complete
    fine = np.lib.format.open_memmap(HOME / "fine.npy", "w+", "float16", (2, h, w))
    fine[0] = even_out(vd, 5000, FINE)
    fine[1] = even_out(rtp - box_mean(rtp, 1000, FINE), 5000, FINE)
    fine.flush()
    for i in range(2):
        check_layer(f"close layer {i}", fine[i])
    low, slope = pool(rtp, k), pool(vd, k)
    del rtp, vd, fine
    wide["mag"] = squash(low - box_mean(low, 20000, WIDE), 100)
    wide["mag_slope"] = squash(slope, float(np.median(np.abs(slope))) * 3)
    grv = gravity(small, tw)
    wide["gravity"] = squash(grv - box_mean(grv, 40000, WIDE), 50)
    wide["gravity_detail"] = squash(grv - box_mean(grv, 8000, WIDE), 10)
    units = vectors("units")
    code = {c: i + 1 for i, c in enumerate(CLASSES)}
    lith = rasterize(((s, code[c]) for s, c in zip(units.geometry, units.lith_class, strict=True)), (h, w),
                     transform=tf, dtype="uint8")
    for n, members in ROCKS.items():
        wide[n] = pool(np.isin(lith, [code[c] for c in members]), k).astype("float16")
    del lith
    lines = vectors("faults")
    sets = {"faults": lines[lines.structure_class.isin(["fault", "major_fault"])],
            "major_faults": lines[lines.structure_class == "major_fault"],
            "folds": lines[lines.structure_class == "fold"], "dykes": vectors("dykes")}
    for n, t in sets.items():
        geo = [s for s in t.geometry if s is not None and not s.is_empty]
        m = rasterize(((s, 1) for s in geo), small, transform=tw, all_touched=True, dtype="uint8")
        wide[n] = m.astype("float16")
    for n, v in wide.items():
        check_layer(n, v)
    stack = np.stack(list(wide.values()))
    np.save(HOME / "wide.npy", stack)
    meta = dict(x0=x0, y1=y1, shape=[h, w], channels=list(wide),
                spread={n: [round(float(np.float32(v).mean()), 3), round(float(np.float32(v).std()), 3)]
                        for n, v in wide.items()})
    (HOME / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")  # written last
    return meta


class Views:
    """Cuts the close and wide picture around any set of points."""

    def __init__(self, fine_px=48, wide_px=64):
        self.meta = json.loads((HOME / "meta.json").read_text(encoding="utf-8"))
        self.fine, self.wide = np.load(HOME / "fine.npy", mmap_mode="r"), np.load(HOME / "wide.npy")
        self.n = {FINE: fine_px, WIDE: wide_px}

    def corner(self, x, y, px):
        half = self.n[px] / 2
        c = np.round((np.asarray(x) - self.meta["x0"]) / px - half).astype(int)
        r = np.round((self.meta["y1"] - np.asarray(y)) / px - half).astype(int)
        return r, c

    def cut(self, x, y, px):
        a, n = (self.fine if px == FINE else self.wide), self.n[px]
        r, c = self.corner(x, y, px)
        if (r < 0).any() or (c < 0).any() or (r + n > a.shape[1]).any() or (c + n > a.shape[2]).any():
            raise ValueError("a view reaches outside the image layers")
        out = np.empty((len(r), a.shape[0], n, n), "float32")
        for i, (p, q) in enumerate(zip(r, c, strict=True)):
            out[i] = a[:, p:p + n, q:q + n]
        return out


if __name__ == "__main__":
    print(json.dumps(build(), indent=1))
