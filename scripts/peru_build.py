"""Peru gold study: clean the downloaded layers and build the 500 m feature table for each study box.

Usage: peru_build.py tables|features|all [area ...]

tables    raw map-server files -> one clean table per layer and box in <data>/interim/peru/<area>/
features  clean tables, elevation and satellite scenes -> <data>/processed/peru/<area>/features_500.parquet

Every feature belongs to a named group, so the training script can add or leave out whole groups. Groups "geochem"
and "bias" never enter the greenfield model: the first is tested as a separate, clearly labelled model and the
second (where informal miners and old mine waste are) is only a check on how much mining activity alone explains.
"""
from __future__ import annotations

import gzip
import json
import logging
import math
import sys
import unicodedata
import warnings

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import rasterize
from rasterio.warp import Resampling, reproject
from rasterio.windows import from_bounds
from scipy import ndimage as ndi
from scipy.interpolate import griddata
from shapely.geometry import shape

from earthmine import config
from earthmine.features.build import smooth, warp
from earthmine.geospatial.grid import Grid, to_lonlat
from earthmine.training.labels import link_systems

log = logging.getLogger("peru_build")
CFG = config.load("peru.yaml")
STUDY = CFG["study"]
RAW, GLOBAL = config.RAW / "peru", config.RAW / "global"
CAP = 10_000.0  # distances are capped so they cannot act as map coordinates
LAYERS = {  # table name: (dataset folder, file pattern, extra margin in degrees)
    "lithology": ("geology_50k", "SERV_GEOLOGIA_50K_INTEGRADA_7_*", 0.0),
    "faults": ("geology_50k", "SERV_GEOLOGIA_50K_INTEGRADA_2_*", 0.0),
    "folds": ("geology_50k", "SERV_GEOLOGIA_50K_INTEGRADA_3_*", 0.0),
    "dikes": ("geology_50k", "SERV_GEOLOGIA_50K_INTEGRADA_5_*", 0.0),
    "regional_faults": ("geology_regional", "SERV_GEOLOGIA_REGIONAL_8_*", 0.0),
    "deposits": ("metallogeny", "SERV_METALOGENETICO_1_*", 0.0),
    "projects": ("metallogeny", "SERV_METALOGENETICO_0_*", 0.0),
    "belts": ("metallogeny", "SERV_METALOGENETICO_4_*", 0.0),
    "occurrences": ("occurrences", "SERV_OCURRENCIA_MINERAL_0_*", 0.0),
    "spectral": ("spectral_anomalies", "SERV_ANOMALIA_ESPECTRAL_0_*", 0.0),
    "gravity": ("geophysics", "SERV_GEOFISICA_4_*", 1.0),  # stations are about 13 km apart
    "stream_sediments": ("geochemistry", "SERV_GEOQUIMICA_1_*", 0.0),
    "informal_miners": ("informal_miners", "SERV_REINFO_0_*", 0.0),
    "small_mining": ("small_mining", "SERV_PEQUENA_MINERIA_0_*", 0.0),
    "mine_waste": ("mine_waste_sites", "SERV_PASIVO_AMBIENTAL_0_*", 0.0),
}
KINDS = ["plutonic", "subvolcanic", "volcanic", "volcanosedimentary", "sedimentary", "metamorphic", "cover", "other"]
KIND_OF = {"plutonica": "plutonic", "plutonico": "plutonic", "intrusivo": "plutonic", "subvolcanica": "subvolcanic",
           "subvolcanico": "subvolcanic", "volcanica": "volcanic", "volcanico": "volcanic",
           "volcanosedimentaria": "volcanosedimentary", "sedimentaria": "sedimentary", "metamorfica": "metamorphic",
           "metasedimentaria": "metamorphic", "sedimento": "cover"}
ELEMENTS = {"au": "au_ppb", "as": "as_ppm", "cu": "cu_ppm", "pb": "pb_ppm", "zn": "zn_ppm", "sb": "sb_ppm",
            "bi": "bi_ppm", "hg": "hg_ppm", "ag": "ag_ppm", "mo": "mo_ppm", "w": "w_ppm", "te": "te_ppm"}
S2_BANDS = ["B02", "B03", "B04", "B08", "B8A", "B11", "B12"]
S2_CLEAR = [2, 4, 5, 7]  # scene classes kept: dark, vegetation, bare ground, unclassified. Cloud, shadow, water go.


def norm(v) -> str:
    """Lower-case text without accents or stray spaces, so spelling variants of one class compare equal."""
    t = "" if v is None or (isinstance(v, float) and math.isnan(v)) else str(v)
    t = unicodedata.normalize("NFKD", t.replace("\xa0", "a"))  # the server stores some accents as a broken byte
    return " ".join("".join(c for c in t if not unicodedata.combining(c)).lower().split())


def personal(column: str) -> bool:
    """True for a column that names a person, a company or a staff account. Such columns never reach a table."""
    c, rules = column.upper(), CFG["ingemmet"]
    return c in rules["personal_exact"] or any(p in c for p in rules["personal_substrings"])


def padded(area: str, extra: float = 0.0) -> tuple[float, float, float, float]:
    w, s, e, n = CFG["boxes"][area]
    p = CFG["box_pad_deg"] + extra
    return (w - p, s - p, e + p, n + p)


def read_raw(dataset: str, pattern: str, bounds) -> gpd.GeoDataFrame | None:
    """Rows of one downloaded layer whose outline touches a lon/lat box. None if the layer is not on disk."""
    files = sorted((RAW / dataset).glob(pattern + ".geojsonl.gz"))
    if not files:
        return None
    w, s, e, n = bounds
    rows, geoms = [], []
    with gzip.open(files[0], "rt", encoding="utf-8") as f:
        for line in f:
            ft = json.loads(line)
            g = ft.get("geometry")
            if not g or not g.get("coordinates"):
                continue  # a sliver that the 11 m simplification removed, or a row with no location
            geom = shape(g)
            if geom.is_empty:
                continue
            x0, y0, x1, y1 = geom.bounds
            if x1 < w or x0 > e or y1 < s or y0 > n:
                continue
            rows.append(ft["properties"])
            geoms.append(geom)
    d = pd.DataFrame(rows)
    d = d.rename(columns={c: norm(c).replace(" ", "_") for c in d.columns})
    d = d[[c for c in d.columns if "." not in c and not personal(c)]]
    for c in d.columns:  # mixed columns (numbers and text) cannot be stored as one type
        if d[c].dtype == object:
            d[c] = d[c].map(lambda v: None if v is None else str(v))
    out = gpd.GeoDataFrame(d, geometry=geoms, crs=4326)
    if len(out) and out.geom_type.iloc[0] in ("Polygon", "MultiPolygon"):
        out["geometry"] = out.geometry.make_valid()
    return out


def tables(area: str) -> dict:
    dest = config.INTERIM / "peru" / area
    dest.mkdir(parents=True, exist_ok=True)
    counts = {}
    for name, (dataset, pattern, extra) in LAYERS.items():
        t = read_raw(dataset, pattern, padded(area, extra))
        if t is None:
            log.warning("%s: %s is not downloaded yet, skipped", area, name)
            counts[name] = None
            continue
        t.to_parquet(dest / f"{name}.parquet")
        counts[name] = len(t)
        log.info("%s %s: %d rows", area, name, len(t))
    return counts


class Maker:
    """Holds the grid of one box and collects one column per feature."""

    def __init__(self, area: str):
        self.area, self.dir = area, config.INTERIM / "peru" / area
        self.g = Grid.from_bbox(padded(area), STUDY["working_crs"], STUDY["cell_m"], STUDY["fine_m"])
        self.cols: dict[str, np.ndarray] = {}
        self.groups: dict[str, str] = {}
        self.notes: dict[str, str] = {}

    def table(self, name: str) -> gpd.GeoDataFrame | None:
        p = self.dir / f"{name}.parquet"
        if not p.exists():
            self.notes[name] = "layer not on disk when the table was built"
            return None
        t = gpd.read_parquet(p)
        return t.to_crs(self.g.crs) if len(t) else None

    def add(self, name: str, group: str, fine: np.ndarray, stat: str = "mean") -> None:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            f = {"mean": np.nanmean, "std": np.nanstd, "max": np.nanmax}[stat]
            self.cols[name] = f(self.g.blocks(np.asarray(fine, "float32")), axis=-1).ravel().astype("float32")
        self.groups[name] = group

    def dist(self, mask: np.ndarray) -> np.ndarray:
        if not mask.any():
            return np.full(mask.shape, CAP, "float32")
        return np.minimum(ndi.distance_transform_edt(~mask) * self.g.fine, CAP).astype("float32")

    def burn(self, geoms, touched: bool = True) -> np.ndarray:
        geoms = [x for x in geoms if x is not None and not x.is_empty]
        if not geoms:
            return np.zeros(self.g.fine_shape, bool)
        return rasterize(((x, 1) for x in geoms), self.g.fine_shape, transform=self.g.fine_transform,
                         all_touched=touched, dtype="uint8").astype(bool)

    def paint(self, geoms, values, dtype: str, fill=0) -> np.ndarray:
        return rasterize(((x, v) for x, v in zip(geoms, values, strict=True) if x is not None and not x.is_empty),
                         self.g.fine_shape, transform=self.g.fine_transform, fill=fill, dtype=dtype)

    def px(self, metres: float) -> int:
        return max(3, int(round(2 * metres / self.g.fine)) | 1)  # window width in pixels for a radius in metres


def geology(m: Maker) -> np.ndarray:
    """Rock-unit features. Returns the share of each cell that the 1:50,000 map covers (the land mask)."""
    u = m.table("lithology")
    kind = u.tipo_unidad.map(norm).map(KIND_OF).fillna("other")
    age = pd.to_numeric(u.e_max_ma, errors="coerce").where(lambda v: v > 0)
    lith = (u.litologia.map(norm) + " " + u.unidad.map(norm))
    young = ((kind == "cover") | (age <= 23.03)).to_numpy()  # Neogene and Quaternary: laid down after this gold
    kr = m.paint(u.geometry, [KINDS.index(k) + 1 for k in kind], "uint8")
    yr = m.paint(u.geometry, young.astype("uint8"), "uint8").astype(bool)
    ar = m.paint(u.geometry, age.fillna(-1).to_numpy("float32"), "float32", fill=-1)
    uid = m.paint(u.geometry, pd.factorize(u.unidad.map(norm) + "|" + u.litologia.map(norm))[0] + 1, "int32")
    mapped = kr > 0
    for i, k in enumerate(KINDS[:-1]):
        m.add(f"frac_{k}", "geology", kr == i + 1)
    plut = kr == KINDS.index("plutonic") + 1
    inter = lith.str.contains("diorit|tonalit|gabro")
    felsic = lith.str.contains("granit") & ~inter
    is_plut = (kind == "plutonic").to_numpy()
    m.add("frac_pluton_intermediate", "geology", m.burn(u.geometry[is_plut & inter.to_numpy()], False))
    m.add("frac_pluton_felsic", "geology", m.burn(u.geometry[is_plut & felsic.to_numpy()], False))
    m.add("frac_young_cover", "geology", yr)
    m.add("frac_cretaceous_pluton", "geology", plut & (ar >= 66) & (ar <= 145))
    roof = np.isin(kr, [KINDS.index(k) + 1 for k in ("volcanic", "volcanosedimentary", "sedimentary")])
    m.add("frac_jurassic_roof", "geology", roof & (ar > 145) & (ar <= 201.4))
    m.add("frac_basement", "geology", ar > 252)
    bedrock = mapped & ~yr
    m.add("dist_pluton", "geology", m.dist(plut))
    m.add("dist_pluton_contact", "geology", m.dist(plut & ndi.binary_dilation(bedrock & ~plut)))
    edge = np.zeros(mapped.shape, bool)  # a contact: two different bedrock units side by side
    h = (uid[:, 1:] != uid[:, :-1]) & bedrock[:, 1:] & bedrock[:, :-1]
    v = (uid[1:, :] != uid[:-1, :]) & bedrock[1:, :] & bedrock[:-1, :]
    edge[:, 1:] |= h
    edge[1:, :] |= v
    m.add("dist_contact", "geology", m.dist(edge))
    m.add("dist_subvolcanic", "geology", m.dist(kr == KINDS.index("subvolcanic") + 1))
    m.add("dist_bedrock", "geology", m.dist(bedrock))  # 0 on outcrop, grows with distance under young cover
    m.add("unit_log_age", "geology", np.where(ar > 0, np.log10(np.maximum(ar, 0.01)), np.nan))
    m.add("pluton_share_2500", "geology", smooth(plut.astype("float32"), 5000, m.g))
    m.add("young_share_2500", "geology", smooth(yr.astype("float32"), 5000, m.g))
    n = m.px(2500)
    classes = sum(ndi.maximum_filter((kr == i + 1).astype("uint8"), n) for i in range(len(KINDS) - 1))
    m.add("lith_classes_2500", "geology", classes)
    return m.g.blocks(mapped.astype("float32")).mean(-1).ravel()


def bearing(line) -> str:
    """Compass class of a line from its end points: ns, ne, ew or nw."""
    (x0, y0), (x1, y1) = line.coords[0], line.coords[-1]
    a = math.degrees(math.atan2(x1 - x0, y1 - y0)) % 180
    return "ns" if a < 22.5 or a >= 157.5 else "ne" if a < 67.5 else "ew" if a < 112.5 else "nw"


def structure(m: Maker) -> None:
    f = m.table("faults")
    if f is not None:
        f = f.explode(index_parts=False)
        f = f[f.geom_type == "LineString"]
        way = f.geometry.map(bearing)
        m.add("dist_fault", "structure", m.dist(m.burn(f.geometry)))
        m.add("fault_density_2500", "structure", smooth(m.burn(f.geometry).astype("float32"), 5000, m.g))
        near = []
        for k in ("nw", "ne", "ns", "ew"):
            d = m.dist(m.burn(f.geometry[way == k]))
            m.add(f"dist_fault_{k}", "structure", d)
            near.append(d < 1000)
        m.add("fault_sets_1000", "structure", sum(a.astype("uint8") for a in near))
    r = m.table("regional_faults")
    if r is not None:
        r = r[r.descrip.map(norm) != "flechas"]  # arrow symbols, not faults
        m.add("dist_regional_fault", "structure", m.dist(m.burn(r.geometry)))
    fo = m.table("folds")
    if fo is not None:
        m.add("dist_fold", "structure", m.dist(m.burn(fo.geometry)))
    d = m.table("dikes")
    if d is not None:  # its own group: more than half of all mapped dikes in Peru are in the pilot box
        m.add("dist_dike", "dikes", m.dist(m.burn(d.geometry)))
        m.add("dike_density_2500", "dikes", smooth(m.burn(d.geometry).astype("float32"), 5000, m.g))


def terrain(m: Maker) -> None:
    w, s, e, n = padded(m.area)
    elev = np.full(m.g.fine_shape, np.nan, "float32")
    for x in range(math.floor(w), math.ceil(e)):
        for y in range(math.floor(s), math.ceil(n)):
            name = f"Copernicus_DSM_COG_10_S{-y:02d}_00_W{-x:03d}_00_DEM.tif"
            p = RAW / "copernicus_dem_glo30" / name
            if p.exists():
                with rasterio.open(p) as d:
                    t = warp(d.read(1).astype("float32"), d.transform, d.crs, m.g, d.nodata)
                elev = np.where(np.isnan(elev), t, elev)
    if np.isnan(elev).all():
        m.notes["terrain"] = "no elevation tiles on disk"
        return
    filled = np.where(np.isnan(elev), 0, elev)  # tiles that do not exist are open sea
    gy, gx = np.gradient(filled, m.g.fine)
    k = m.px(2500)
    m.add("elevation", "terrain", filled)
    m.add("slope", "terrain", np.degrees(np.arctan(np.hypot(gx, gy))))
    m.add("relief_2500", "terrain", ndi.maximum_filter(filled, k) - ndi.minimum_filter(filled, k))
    m.add("tpi_1000", "terrain", filled - smooth(filled, 2000, m.g))
    m.add("roughness", "terrain", filled, "std")


def to_fine(m: Maker, path, level: int | None, method=Resampling.average, band: int = 1, nodata=0) -> np.ndarray:
    """One band of a scene on the fine grid, read from a reduced copy inside the file when it has one."""
    try:
        d = rasterio.open(path, overview_level=level) if level is not None else rasterio.open(path)
    except rasterio.errors.RasterioIOError:
        d = rasterio.open(path)
    with d:
        out = np.full(m.g.fine_shape, np.nan, "float32")
        reproject(d.read(band).astype("float32"), out, src_transform=d.transform, src_crs=d.crs, src_nodata=nodata,
                  dst_transform=m.g.fine_transform, dst_crs=m.g.crs, dst_nodata=np.nan, resampling=method,
                  num_threads=4)
    return out


def sentinel(m: Maker) -> None:
    """Cloud-free median of the Sentinel-2 scenes, then band ratios that respond to iron oxide and clay."""
    plan = RAW / "sentinel2" / f"scenes_{m.area}.json"
    if not plan.exists():
        m.notes["sentinel2"] = "no scene plan on disk"
        return
    scenes = [RAW / "sentinel2" / s["id"] for s in json.loads(plan.read_text(encoding="utf-8"))["scenes"]]
    ready = [s for s in scenes if all((s / f"{b}.tif").exists() for b in [*S2_BANDS, "SCL"])]
    m.notes["sentinel2"] = f"{len(ready)} of {len(scenes)} planned scenes on disk"
    if not ready:
        return
    clear = [np.isin(to_fine(m, s / "SCL.tif", 1, Resampling.nearest), S2_CLEAR) for s in ready]
    comp = {}
    for b in S2_BANDS:
        level = 1 if b in ("B8A", "B11", "B12") else 2  # both give about 80 m pixels
        stack = np.stack([np.where(ok, to_fine(m, s / f"{b}.tif", level), np.nan)
                          for s, ok in zip(ready, clear, strict=True)])
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            comp[b] = np.clip((np.nanmedian(stack, 0) - 1000) / 10000, 0.001, None)  # digital number to reflectance
    iron, clay = comp["B04"] / comp["B02"], comp["B11"] / comp["B12"]
    m.add("s2_iron_oxide", "satellite", iron)
    m.add("s2_clay", "satellite", clay)
    m.add("s2_ferrous", "satellite", comp["B11"] / comp["B8A"])
    m.add("s2_ndvi", "satellite", (comp["B08"] - comp["B04"]) / (comp["B08"] + comp["B04"]))
    m.add("s2_brightness", "satellite", (comp["B02"] + comp["B03"] + comp["B04"]) / 3)
    m.add("s2_iron_oxide_local", "satellite", iron - smooth(iron, 10000, m.g))  # against its 5 km surroundings
    m.add("s2_clay_local", "satellite", clay - smooth(clay, 10000, m.g))
    m.add("s2_clay_std", "satellite", clay, "std")


def alteration(m: Maker) -> None:
    """INGEMMET's own products: Landsat clay and iron-oxide anomaly polygons, and the ASTER index picture."""
    a = m.table("spectral")
    if a is not None:
        kind = a.tipo.map(norm)  # "xido" also matches where a source stores the accented first letter broken
        m.add("frac_clay_anomaly", "ingemmet_alteration", m.burn(a.geometry[kind.str.contains("arcilla")], False))
        m.add("frac_oxide_anomaly", "ingemmet_alteration", m.burn(a.geometry[kind.str.contains("xido")], False))
        m.add("dist_spectral_anomaly", "ingemmet_alteration", m.dist(m.burn(a.geometry, False)))
    p = RAW / "aster_quartz_carbonate_mafic" / f"mosaic_{m.area}.tif"
    if p.exists():
        with rasterio.open(p) as d:
            blank = d.read().max(0) == 0
        for i, name in enumerate(("quartz", "carbonate", "mafic"), 1):
            with rasterio.open(p) as d:
                v = np.where(blank, np.nan, d.read(i).astype("float32"))
                m.add(f"aster_picture_{name}", "aster_picture", warp(v, d.transform, d.crs, m.g, np.nan))


def regional(m: Maker) -> None:
    """Coarse context: the 3.7 km world magnetic grid and gravity stations about 13 km apart."""
    p = GLOBAL / "emag2_v3" / "EMAG2_V3_20170530_UpCont.tif"
    if p.exists():
        w, s, e, n = padded(m.area, 0.5)
        with rasterio.open(p) as d:  # longitudes run 0 to 360
            win = from_bounds(w + 360, s, e + 360, n, d.transform).round_offsets().round_lengths()
            a = d.read(1, window=win).astype("float32")
            t = d.window_transform(win)
            bad = d.nodata
        a[(a == bad) | (np.abs(a) > 9e4)] = np.nan
        out = np.full(m.g.fine_shape, np.nan, "float32")
        reproject(a, out, src_transform=t * t.translation(-360 / t.a, 0), src_crs="EPSG:4326", src_nodata=np.nan,
                  dst_transform=m.g.fine_transform, dst_crs=m.g.crs, dst_nodata=np.nan,
                  resampling=Resampling.bilinear)
        m.add("emag2_magnetic", "regional", out)
    g = m.table("gravity")
    if g is not None and len(g) >= 4:
        val = pd.to_numeric(g.boug_mgal, errors="coerce")
        ok = val.notna().to_numpy()
        gx, gy = m.g.centres()
        grid = griddata((g.geometry.x[ok], g.geometry.y[ok]), val[ok], (gx, gy), method="linear")
        m.cols["bouguer_gravity"] = grid.ravel().astype("float32")
        m.groups["bouguer_gravity"] = "regional"


def number(s: pd.Series) -> pd.Series:
    """Assay text to a number. '<5' and '-5' become half the limit; 'N.R' and blanks become missing."""
    t = s.astype("string").str.strip().str.replace(",", ".", regex=False)
    below = t.str.startswith("<", na=False)
    v = pd.to_numeric(t.str.lstrip("<>"), errors="coerce").astype("float64")  # whole numbers must be halvable too
    below = below.astype(bool) | ((v < 0) & (v > -90))  # laboratories also write "below 0.005" as -0.005
    v = v.abs().where(v > -90)  # -99, -999 and the like stand for "no value"
    return v.where(~below, v / 2).where(lambda x: x > 0)


def geochem(m: Maker) -> None:
    """Stream-sediment chemistry: the highest value within 2.5 km. A sample speaks for the valley above it, not for
    the spot it was taken, so this is a blunt stand-in for proper catchment mapping."""
    t = m.table("stream_sediments")
    if t is None:
        return
    idx = m.g.fine_shape
    col = np.floor((t.geometry.x.to_numpy() - m.g.x0) / m.g.fine).astype(int)
    row = np.floor((m.g.y1 - t.geometry.y.to_numpy()) / m.g.fine).astype(int)
    ok = (row >= 0) & (row < idx[0]) & (col >= 0) & (col < idx[1])
    n = m.px(2500)
    count = np.zeros(idx, "float32")
    np.add.at(count, (row[ok], col[ok]), 1)
    m.add("stream_samples_2500", "bias", ndi.uniform_filter(count, n, mode="constant") * n * n)
    for el, c in ELEMENTS.items():
        if c not in t.columns:
            continue
        v = number(t[c])
        if el == "au" and "au_ppm" in t.columns:
            v = v.fillna(number(t["au_ppm"]) * 1000)
        good = ok & v.notna().to_numpy()
        if good.sum() < 20:
            continue
        a = np.full(idx, -np.inf, "float32")
        np.maximum.at(a, (row[good], col[good]), np.log10(v[good]).to_numpy("float32"))
        top = ndi.maximum_filter(a, n)
        m.add(f"stream_{el}_max_2500", "geochem", np.where(np.isfinite(top), top, np.nan))


def bias(m: Maker) -> None:
    for name, table in (("informal_miner", "informal_miners"), ("small_mine", "small_mining"),
                        ("mine_waste", "mine_waste")):
        t = m.table(table)
        if t is None:
            continue
        hit = m.burn(t.geometry)
        m.add(f"dist_{name}", "bias", m.dist(hit))
        if name == "informal_miner":
            m.add("informal_miners_2500", "bias", smooth(hit.astype("float32"), 5000, m.g))


def gold_sites(m: Maker) -> gpd.GeoDataFrame:
    """Hard-rock gold sites: gold is the first metal listed and the style is not placer. `primary` marks the study's
    target, vein gold outside the Miocene epithermal belts."""
    lab, parts = STUDY["labels"], []
    for name in ("deposits", "projects"):
        t = m.table(name)
        if t is not None:
            first = t.ele_princ.fillna("").str.split(",").str[0].str.strip()
            parts.append(gpd.GeoDataFrame({"source": name, "style": t.st_yacim.map(norm), "site": t.unidad},
                                          geometry=t.geometry)[(first == "Au").to_numpy()])
    t = m.table("occurrences")
    if t is not None:
        first = t.elemento.fillna("").str.split("-").str[0].str.strip(" ?.")
        parts.append(gpd.GeoDataFrame({"source": "occurrences", "style": t.tipo_depos.map(norm), "site": t.nombre},
                                      geometry=t.geometry)[(first == "Au").to_numpy()])
    s = pd.concat(parts, ignore_index=True)
    s = s[~s["style"].map(lambda v: any(d in v for d in lab["drop_styles"]))].reset_index(drop=True)
    belts = m.table("belts")
    s["belt"] = ""
    if belts is not None:
        j = gpd.sjoin(s[["geometry"]], belts[["franja", "geometry"]], how="left", predicate="within")
        s["belt"] = j[~j.index.duplicated()].franja.fillna("").reindex(s.index).to_numpy()
    s["primary"] = s["style"].isin(lab["vein_styles"]) & ~s.belt.isin(lab["epithermal_belts"])
    s["system"] = link_systems(np.c_[s.geometry.x, s.geometry.y], STUDY["system_link_m"])
    s["cell_id"] = m.g.index(s.geometry.x, s.geometry.y)
    return s


def features(area: str) -> dict:
    m = Maker(area)
    land = geology(m)
    for step in (structure, terrain, sentinel, alteration, regional, geochem, bias):
        step(m)
        log.info("%s: %s done, %d features so far", area, step.__name__, len(m.cols))
    g = m.g
    x, y = (a.ravel() for a in g.centres())
    lon, lat = to_lonlat(x, y, g.crs)
    df = pd.DataFrame({"cell_id": np.arange(g.nrow * g.ncol), "x": x, "y": y, "lon": lon, "lat": lat, **m.cols})
    s = gold_sites(m)
    for flag, name, sysname in ((s.primary, "pos", "system"), (pd.Series(True, s.index), "pos_all", "system_all")):
        a = s[flag & (s.cell_id >= 0)].groupby("cell_id").system.agg(lambda v: v.mode().iloc[0])
        df[sysname] = df.cell_id.map(a).fillna(-1).astype(int)
        df[name] = (df[sysname] >= 0).astype("int8")
    w, so, e, n = CFG["boxes"][area]
    keep = (land >= 0.5) & df.lon.between(w, e).to_numpy() & df.lat.between(so, n).to_numpy()
    df = df[keep].reset_index(drop=True)
    dest = config.PROCESSED / "peru" / area
    dest.mkdir(parents=True, exist_ok=True)
    df.to_parquet(dest / "features_500.parquet")
    s.drop(columns="geometry").assign(x=s.geometry.x, y=s.geometry.y).to_parquet(dest / "gold_sites.parquet")
    (dest / "feature_groups.json").write_text(json.dumps(m.groups, indent=1), encoding="utf-8")
    filled = {c: round(float(df[c].notna().mean()), 4) for c in m.cols}
    out = {"area": area, "cells": len(df), "features": len(m.cols), "gold_sites": len(s),
           "primary_sites": int(s.primary.sum()), "positive_cells": int(df.pos.sum()),
           "systems": int(df.system[df.pos == 1].nunique()), "positive_cells_all": int(df.pos_all.sum()),
           "systems_all": int(df.system_all[df.pos_all == 1].nunique()),
           "sites_by_source": s.source.value_counts().to_dict(), "sites_by_belt": s.belt.value_counts().to_dict(),
           "share_filled": filled, "notes": m.notes}
    log.info("%s: %d land cells, %d features, %d primary systems (%d of any hard-rock gold)", area, len(df),
             len(m.cols), out["systems"], out["systems_all"])
    return out


def main(stage: str, areas: list[str]) -> None:
    if stage not in ("tables", "features", "all"):
        sys.exit(__doc__)
    config.setup_logging()
    for area in areas or list(CFG["boxes"]):
        report = config.REPORTS / f"peru_features_{area}.json"  # one per box, so boxes can be built side by side
        done = json.loads(report.read_text()) if report.exists() else {}
        if stage in ("tables", "all"):
            done["table_rows"] = tables(area)
        if stage in ("features", "all"):
            done |= features(area)
        report.write_text(json.dumps(done, indent=1))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "", sys.argv[2:])
