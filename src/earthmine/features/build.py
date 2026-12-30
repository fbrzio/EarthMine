"""Per-cell features for the primary greenfield model, plus separately stored bias and ablation layers.

Every feature belongs to a named group. Groups listed in the resource config under
`excluded_from_primary` can never enter the primary table: `primary_columns` enforces it.
"""
from __future__ import annotations

import logging
import warnings

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
import shapely
import xarray as xr
from affine import Affine
from rasterio.features import rasterize
from rasterio.warp import Resampling, reproject
from scipy import ndimage as ndi

from earthmine import config
from earthmine.features import shape
from earthmine.geospatial.grid import Grid, region_polygon, to_lonlat
from earthmine.preprocessing.geology import CLASSES, GREENSTONE

log = logging.getLogger(__name__)
CAP = 10_000.0  # distances are capped so they cannot act as map coordinates
ASTER = ["aloh_group_content", "aloh_group_composition", "ferric_oxide_content", "ferric_oxide_composition",
         "ferrous_iron_index", "quartz_index", "silica_index", "green_vegetation"]
REGOLITH = {"X": "exposed", "R": "residual", "C": "colluvium", "S": "sandplain", "A": "alluvium", "L": "lacustrine",
            "calcrete": "calcrete"}
SURFACE_GROUPS = {"aster", "radiometrics", "terrain", "weathering"}  # visibly altered by pits and dumps


def grid_from_config(cell: int | None = None, area: str = "main") -> Grid:
    c = config.load("pilot.yaml")
    r = c["region"]
    return Grid.from_bbox(config.areas()[area], r["working_crs"], cell or c["grid"]["cell_size_m"], c["grid"]["fine_m"])


def union_grid(cell: int | None = None) -> Grid:
    """One grid over every study area. Area grids snap to whole kilometres, so their cells sit on this one."""
    gs = [grid_from_config(cell, a) for a in config.areas()]
    x0, y1 = min(g.x0 for g in gs), max(g.y1 for g in gs)
    x1, y0 = max(g.x0 + g.ncol * g.cell for g in gs), min(g.y1 - g.nrow * g.cell for g in gs)
    c = gs[0].cell
    return Grid(x0, y1, c, gs[0].fine, int(round((y1 - y0) / c)), int(round((x1 - x0) / c)), gs[0].crs)


def warp(src: np.ndarray, transform, crs, g: Grid, nodata) -> np.ndarray:
    out = np.full(g.fine_shape, np.nan, "float32")
    reproject(src, out, src_transform=transform, src_crs=crs, src_nodata=nodata, dst_transform=g.fine_transform,
              dst_crs=g.crs, dst_nodata=np.nan, resampling=Resampling.average, num_threads=4)
    return out


def load_nc(path, g: Grid) -> np.ndarray:
    with xr.open_dataset(path, engine="netcdf4") as x:
        v = x["Band1"].sortby("lat", ascending=False).sortby("lon")
        lat, lon, a = v.lat.values, v.lon.values, v.values.astype("float32")
    dx, dy = float(np.diff(lon).mean()), float(-np.diff(lat).mean())
    return warp(a, Affine(dx, 0, lon[0] - dx / 2, 0, -dy, lat[0] + dy / 2), "EPSG:4283", g, np.nan)


def load_tif(path, g: Grid, nodata) -> np.ndarray:
    with rasterio.open(path) as d:
        return warp(d.read(1).astype("float32"), d.transform, d.crs, g, nodata)


def read_raw(d, name: str = "region") -> gpd.GeoDataFrame:
    g = gpd.read_file(d / f"{name}.geojson", engine="pyogrio")
    return g.rename(columns={c: c.lower() for c in g.columns})


def smooth(a: np.ndarray, metres: float, g: Grid) -> np.ndarray:
    """Box mean that ignores missing pixels."""
    n = max(3, int(round(metres / g.fine)) | 1)
    ok = np.isfinite(a)
    w = ndi.uniform_filter(ok.astype("float32"), n, mode="constant")
    s = ndi.uniform_filter(np.where(ok, a, 0).astype("float32"), n, mode="constant")
    return np.where(w > 1e-3, s / np.maximum(w, 1e-3), np.nan)


class Builder:
    def __init__(self, g: Grid, area: str = "main"):
        self.g, self.area, self.cols, self.groups = g, area, {}, {}
        self._fine: dict[str, np.ndarray] = {}
        self._lines = None
        self.raw, self.proc = config.area_dir(config.RAW, area), config.area_dir(config.PROCESSED, area)

    def nc(self, ds: str, name: str) -> np.ndarray:
        """A national grid on this area's fine grid. Warped once, then reused by every step that needs it."""
        key = f"{ds}/{name}"
        if key not in self._fine:
            self._fine[key] = load_nc(self.raw / ds / f"{name}.nc", self.g)
        return self._fine[key]

    def lith_raster(self) -> np.ndarray:
        """Rock class per fine pixel (0 = unmapped, else 1 + index in CLASSES)."""
        if "lith" not in self._fine:
            u = gpd.read_parquet(self.proc / "geological_units.parquet").to_crs(self.g.crs)
            code = {c: i + 1 for i, c in enumerate(CLASSES)}
            self._fine["lith"] = rasterize(
                ((s, code[c]) for s, c in zip(u.geometry, u.lith_class, strict=True)), self.g.fine_shape,
                transform=self.g.fine_transform, dtype="uint8")
        return self._fine["lith"]

    def structures(self) -> gpd.GeoDataFrame:
        if self._lines is None:
            self._lines = gpd.read_parquet(self.proc / "geological_faults.parquet").to_crs(self.g.crs)
        return self._lines

    def smooth(self, a: np.ndarray, metres: float) -> np.ndarray:
        return smooth(a, metres, self.g)

    def add(self, name, group, fine, stat="mean"):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            f = {"mean": np.nanmean, "std": np.nanstd, "min": np.nanmin, "sum": np.nansum}[stat]
            self.cols[name] = f(self.g.blocks(fine), axis=-1).ravel().astype("float32")
        self.groups[name] = group

    def dist(self, mask) -> np.ndarray:
        if not mask.any():
            return np.full(mask.shape, CAP, "float32")
        return np.minimum(ndi.distance_transform_edt(~mask) * self.g.fine, CAP).astype("float32")

    def burn(self, geoms, touched=False) -> np.ndarray:
        geoms = [x for x in geoms if x is not None and not x.is_empty]
        if not geoms:
            return np.zeros(self.g.fine_shape, bool)
        return rasterize(((x, 1) for x in geoms), self.g.fine_shape, transform=self.g.fine_transform,
                         all_touched=touched, dtype="uint8").astype(bool)

    def geology(self):
        code = {c: i + 1 for i, c in enumerate(CLASSES)}
        lith = self.lith_raster()
        for c, i in code.items():
            m = lith == i
            self.add(f"frac_{c}", "geology", m.astype("float32"))
            if c not in ("cover_other", "gneiss"):
                self.add(f"dist_{c}", "geology", self.dist(m))
        gs = np.isin(lith, [code[c] for c in GREENSTONE])
        self.add("frac_greenstone", "geology", gs.astype("float32"))
        self.add("greenstone_edge_signed", "geology", self.dist(~gs) - self.dist(gs))
        edge = (ndi.maximum_filter(lith, 3) != ndi.minimum_filter(lith, 3)) & (lith > 0)
        self.add("dist_contact", "geology", self.dist(edge))
        self.add("contact_density_2500", "geology", smooth(edge.astype("float32"), 5000, self.g))
        div = sum(ndi.maximum_filter((lith == i).astype("uint8"), 41) for i in np.unique(lith) if i)
        self.add("lith_classes_2500", "geology", div.astype("float32"))

    def structure(self):
        s = self.structures()
        fault = s[s.structure_class.isin(["fault", "major_fault"])]
        major, fold = s[s.structure_class == "major_fault"], s[s.structure_class == "fold"]
        fm = self.burn(fault.geometry, True)
        self.add("dist_fault", "structure", self.dist(fm))
        self.add("dist_major_fault", "structure", self.dist(self.burn(major.geometry, True)))
        self.add("dist_fold_axis", "structure", self.dist(self.burn(fold.geometry, True)))
        for r in (2500, 5000):
            self.add(f"fault_density_{r}", "structure", smooth(fm.astype("float32"), 2 * r, self.g))
        geo = fault.geometry.reset_index(drop=True)
        i, j = geo.sindex.query(geo, predicate="intersects")
        pts = [geo[a].intersection(geo[b]).representative_point() for a, b in zip(i, j, strict=True) if a < b]
        im = self.burn(pts)
        self.add("dist_fault_intersection", "structure", self.dist(im))
        self.add("fault_intersections_5000", "structure", smooth(im.astype("float32"), 10000, self.g))

    def geophysics(self):
        g = self.g
        for n in ("tmi_rtp", "tmi_rtp_1vd", "tmi_rtp_as", "tmi_rtp_uc1_2km", "tmi_rtp_uc4_8km", "pseudogravity_thd"):
            a = self.nc("magmap_2019", n)
            self.add(n, "magnetics", a)
            if n in ("tmi_rtp", "tmi_rtp_1vd"):
                self.add(f"{n}_std", "magnetics", a, "std")
            if n == "tmi_rtp":
                self.add("tmi_rtp_resid_5km", "magnetics", a - smooth(a, 10000, g))
                self.add("tmi_rtp_rough_2500", "magnetics", np.sqrt(np.maximum(
                    smooth(a**2, 5000, g) - smooth(a, 5000, g) ** 2, 0)))
        for n in ("grv_cscba", "grv_cscba_1vd", "grv_dtgir"):  # native cells are about 460 m, data spacing coarser
            a = self.nc("gravmap_2019", n)
            self.add(n, "gravity", a)
            if n == "grv_cscba":
                self.add("grv_resid_10km", "gravity", a - smooth(a, 20000, g))
                gy, gx = np.gradient(smooth(a, 1500, g), g.fine)
                self.add("grv_hgrad", "gravity", np.hypot(gx, gy))

    def radiometrics(self):
        g = self.g
        r = {n: load_nc(self.raw / "radmap_2019" / f"{n}.nc", g) for n in ("k_conc", "th_conc", "u_conc")}
        for n, a in r.items():
            self.add(n, "radiometrics", a)
        self.add("th_k", "radiometrics", r["th_conc"] / np.maximum(r["k_conc"], 0.05))
        self.add("u_th", "radiometrics", r["u_conc"] / np.maximum(r["th_conc"], 0.5))

    def surface(self):
        g = self.g
        for n in ASTER:  # 0 means masked by the product, not a low value
            a = load_tif(self.raw / "aster_geoscience_map" / f"{n}.tif", g, 0)
            self.add(n, "aster", a)
        self.add("aloh_valid_frac", "aster", np.isfinite(
            load_tif(self.raw / "aster_geoscience_map" / "aloh_group_content.tif", g, 0)).astype("float32"))
        z = load_tif(config.INTERIM / "dem.tif", g, None)
        gy, gx = np.gradient(z, g.fine)
        self.add("elevation_resid_10km", "terrain", z - smooth(z, 20000, g))
        self.add("slope", "terrain", np.degrees(np.arctan(np.hypot(gx, gy))))
        self.add("roughness", "terrain", z, "std")
        self.add("topo_position_1km", "terrain", z - smooth(z, 2000, g))
        self.add("weathering_intensity", "weathering", load_tif(config.INTERIM / "wii.tif", g, None))

    def exploration_bias(self):
        """Drilling effort. Kept for the exploration-density baseline only."""
        d = gpd.read_parquet(self.proc / "drillhole_collars.parquet", columns=["geometry"]).to_crs(self.g.crs)
        idx = self.g.index(d.geometry.x, d.geometry.y)
        n = np.bincount(idx[idx >= 0], minlength=self.g.nrow * self.g.ncol).astype("float32")
        self.cols["bias_drillholes"], self.groups["bias_drillholes"] = n, "drilling"
        s = ndi.gaussian_filter(np.log1p(n).reshape(self.g.nrow, self.g.ncol), 2000 / self.g.cell).ravel()
        self.cols["bias_drill_density"], self.groups["bias_drill_density"] = s.astype("float32"), "drilling"

    def extra_geology(self):
        """Regolith, dykes and crustal boundaries, added 2026-12-29 to test whether they help."""
        g = self.g
        u = read_raw(self.raw / "regolith_500m_grid").to_crs(g.crs)
        code = {c: i + 1 for i, c in enumerate(REGOLITH)}
        u = u[u.regcode.isin(code)]  # "modified ground" is open pits and tailings: it would point at known mines
        r = rasterize(((s, code[c]) for s, c in zip(u.geometry, u.regcode, strict=True)), g.fine_shape,
                      transform=g.fine_transform, dtype="uint8")
        near = ndi.distance_transform_edt(r == 0, return_distances=False, return_indices=True)
        r = r[tuple(near)]  # gaps take the class around them
        for c, n in REGOLITH.items():
            self.add(f"regolith_{n}", "regolith", smooth((r == code[c]).astype("float32"), 2500, g))
        self.add("dist_exposed_rock", "regolith", self.dist(np.isin(r, [code["X"], code["R"]])))
        dm = self.burn(read_raw(self.raw / "dyke_suites").to_crs(g.crs).geometry, True)
        self.add("dist_dyke", "dykes", self.dist(dm))
        self.add("dyke_density_5000", "dykes", smooth(dm.astype("float32"), 10000, g))
        c = read_raw(config.RAW / "crustal_boundaries_2021", "yilgarn").to_crs(g.crs).geometry.union_all()
        shapely.prepare(c)
        X, Y = g.centres()
        d = shapely.distance(shapely.points(X.ravel(), Y.ravel()), c)
        self.cols["dist_crustal_boundary"] = np.minimum(d, 30_000).astype("float32")  # capped, like all distances
        self.groups["dist_crustal_boundary"] = "crustal"

    def extra_geophysics(self):
        for n in ("tmi_rtp_05vd", "mag_bzz", "mag_psusp", "mag_phase", "tmi_rtp_uc2_4km", "tmi_rtp_uc8_12km"):
            a = load_nc(self.raw / "magmap_2019" / f"{n}.nc", self.g)
            self.add(n, "magnetics_extra", a)
            if n in ("tmi_rtp_05vd", "mag_bzz", "mag_phase"):
                self.add(f"{n}_std", "magnetics_extra", a, "std")
        for n in ("grv_cscba_05vd", "grv_cscba_tilt", "grv_dtgir_1vd", "grv_dtgir_tilt"):
            self.add(n, "gravity_extra", load_nc(self.raw / "gravmap_2019" / f"{n}.nc", self.g))


    def shape_structure(self):
        shape.structure(self)

    def shape_geology(self):
        shape.geology(self)

    def shape_geophysics(self):
        shape.geophysics(self)


def model_mask(g: Grid, area: str = "main") -> np.ndarray:
    c = config.load("pilot.yaml")
    poly = region_polygon(config.areas()[area], g.crs).buffer(-c["edge_trim_m"])
    return rasterize([(poly, 1)], (g.nrow, g.ncol), transform=g.transform, dtype="uint8").astype(bool).ravel()


def primary_columns(groups: dict[str, str], include_surface: bool = True) -> list[str]:
    banned = set(config.load("resources/gold_orogenic.yaml")["excluded_from_primary"])
    drop = banned | (set() if include_surface else SURFACE_GROUPS)
    return [c for c, k in groups.items() if k not in drop]


def build(cell: int | None = None, area: str = "main", steps=None) -> tuple[pd.DataFrame, dict[str, str]]:
    g = grid_from_config(cell, area)
    b = Builder(g, area)
    for step in steps or ("geology", "structure", "geophysics", "radiometrics", "surface", "exploration_bias"):
        getattr(b, step)()
        log.info("%s %s done, %d columns", area, step, len(b.cols))
    X, Y = g.centres()
    df = pd.DataFrame(b.cols)
    df.insert(0, "cell_id", np.arange(len(df)))
    df.insert(1, "x", X.ravel())
    df.insert(2, "y", Y.ravel())
    df["lon"], df["lat"] = to_lonlat(df.x.values, df.y.values, g.crs)
    return df[model_mask(g, area)].reset_index(drop=True), b.groups
