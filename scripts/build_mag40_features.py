"""Fine texture from the 40 m magnetics: things the 80 m grids blur out.

Usage: build_mag40_features.py [area ...]. Unpacks one grid at a time, keeps the Yilgarn part, and
deletes the unpacked copy.

Companies flew more closely spaced lines where they expected gold, so sharp detail can hint at past exploration.
The line spacing is saved on its own, as a control: see how far it gets with no geology in it.
"""
import json
import os
import shutil
import sys

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from affine import Affine
from rasterio.features import rasterize
from rasterio.warp import Resampling, reproject, transform_bounds
from rasterio.windows import Window, from_bounds
from scipy import ndimage as ndi

from earthmine import config
from earthmine.features.build import grid_from_config
from earthmine.ingestion.download import safe_extract

SURVEYS = ("Metadata_for_grids_and_images/WA_Mag_Merge_v1_2026_all_surveys/"
           "WA_Mag_Merge_v1_2026_all_surveys.shp")
PX = 50  # metres; ten pixels across a 500 m cell
CROPS = config.INTERIM / "mag_40m"


def crop(name):
    """Cut the study box (every area plus a margin) out of one statewide grid."""
    dest, note = CROPS / f"{name}.tif", CROPS / f"{name}.box.json"
    box = [round(v, 3) for v in config.study_box(0.3)]
    if dest.exists() and note.exists() and json.loads(note.read_text(encoding="utf-8")) == box:
        return dest  # a crop made for a smaller set of areas is cut again
    CROPS.mkdir(parents=True, exist_ok=True)
    tmp, part = CROPS / f"unpack_{name}", CROPS / f"{name}.part.tif"
    try:
        safe_extract(config.RAW / "mag_40m" / f"{name}.zip", tmp)
        src = next(p for p in sorted(tmp.rglob("*")) if p.suffix.lower() in (".ers", ".tif", ".tiff"))
        with rasterio.open(src) as r:
            w = from_bounds(*transform_bounds(4326, r.crs, *box), r.transform).round_offsets().round_lengths()
            w = w.intersection(Window(0, 0, r.width, r.height))
            a = r.read(1, window=w).astype("float32")
            nod = r.nodata
            if nod is not None:
                a[np.isclose(a, nod, rtol=1e-6)] = np.nan
            prof = dict(driver="GTiff", height=a.shape[0], width=a.shape[1], count=1, dtype="float32", crs=r.crs,
                        transform=r.window_transform(w), nodata=np.nan, tiled=True, compress="deflate", predictor=3,
                        BIGTIFF="IF_SAFER")
            print(name, src.name, r.crs.to_string()[:40], r.res, "nodata", nod, "crop", a.shape,
                  "missing", round(float(np.isnan(a).mean()), 4), flush=True)
        with rasterio.open(part, "w", **prof) as o:
            o.write(a, 1)
        os.replace(part, dest)  # a stopped run never leaves half a file under the final name
        note.write_text(json.dumps(box), encoding="utf-8")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        part.unlink(missing_ok=True)
    return dest


def on_grid(path, g):
    k = g.cell // PX
    out = np.full((g.nrow * k, g.ncol * k), np.nan, "float32")
    with rasterio.open(path) as r:
        reproject(rasterio.band(r, 1), out, dst_transform=Affine(PX, 0, g.x0, 0, -PX, g.y1), dst_crs=g.crs,
                  dst_nodata=np.nan, resampling=Resampling.bilinear, num_threads=2)
    return out


def cells(a, g, f):
    k = g.cell // PX
    b = a.reshape(g.nrow, k, g.ncol, k).swapaxes(1, 2).reshape(g.nrow * g.ncol, k * k)
    return f(b, axis=1).astype("float32")


def features(g):
    vd, rtp = on_grid(crop("rtp_1vd_40m"), g), on_grid(crop("rtp_40m"), g)
    vd, rtp = np.nan_to_num(vd), np.where(np.isfinite(rtp), rtp, np.nanmedian(rtp))
    c = {"m40_vd_std": cells(vd, g, np.std), "m40_vd_max": cells(vd, g, np.max), "m40_vd_min": cells(vd, g, np.min)}
    fine = rtp - ndi.uniform_filter(rtp, 5)  # detail finer than about 250 m
    c["m40_detail_std"] = np.log1p(cells(fine, g, np.std))
    gy, gx = np.gradient(ndi.gaussian_filter(rtp, 1.0))
    for m in (500, 1500):  # do the magnetic lines run parallel, or are they broken up?
        n = m // PX
        xx, yy, xy = (ndi.uniform_filter(v, n) for v in (gx * gx, gy * gy, gx * gy))
        coh = np.sqrt((xx - yy) ** 2 + 4 * xy**2) / np.maximum(xx + yy, 1e-6)
        c[f"m40_line_order_{m}"] = cells(coh, g, np.mean)
    ridge = (vd > 0) & (vd >= ndi.maximum_filter(vd, 5))
    c["m40_ridge_density_1500"] = cells(ndi.uniform_filter(ridge.astype("float32"), 1500 // PX), g, np.mean)
    return c


def spacing(g, ids):
    s = gpd.read_file(f"zip://{config.RAW}/mag_40m/metadata.zip!{SURVEYS}").to_crs(g.crs)
    s["sp"] = pd.to_numeric(s.LINE_SPACI, errors="coerce")
    s = s[(s.sp > 0) & s.METHODS.astype(str).str.contains("MAG")].sort_values("sp", ascending=False)
    a = rasterize(zip(s.geometry, s.sp, strict=True), (g.nrow, g.ncol), transform=g.transform, fill=500,
                  dtype="float32")
    return pd.DataFrame({"cell_id": ids.to_numpy(), "survey_line_spacing": a.ravel()[ids]})


if __name__ == "__main__":
    for area in sys.argv[1:] or config.areas():
        g = grid_from_config(area=area)
        home = config.area_dir(config.PROCESSED, area)
        ids = pd.read_parquet(home / "area_features_500.parquet", columns=["cell_id"])
        spacing(g, ids.cell_id).to_parquet(home / "survey_features_500.parquet")
        t = pd.DataFrame(features(g)).iloc[ids.cell_id].reset_index(drop=True)
        t.insert(0, "cell_id", ids.cell_id.to_numpy())
        t.to_parquet(home / "mag40_features_500.parquet")
        spread = t.drop(columns="cell_id").std().round(3).to_dict()
        print(area, len(t), "missing", int(t.isna().sum().sum()), spread, flush=True)
