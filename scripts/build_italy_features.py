"""Per-cell features for Italy on the national 500 m grid. One stage per data family; each writes its own table.

Usage: build_italy_features.py <stage> [<stage> ...]     stages: terrain, geology, magnetics, geology100k, gravity

Every table is indexed by `cell` (the flat id on the grid from italy_lib.grid()) and is written to
<data>/processed/italy/features_<stage>.parquet. Column names start with the feature group.
"""
from __future__ import annotations

import json
import logging
import sys

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from italy_lib import CAP, INTERIM, PROCESSED, RAW, box_mean, cell_stat, grid, load_fine, save_fine, warp_into
from rasterio.features import rasterize
from rasterio.warp import Resampling, reproject
from scipy import ndimage as ndi

from earthmine import config

log = logging.getLogger("build_italy_features")


def write(name: str, cols: dict[str, np.ndarray]) -> None:
    df = pd.DataFrame(cols)
    df.index.name = "cell"
    df = df[np.isfinite(df).any(axis=1)]
    PROCESSED.mkdir(parents=True, exist_ok=True)
    df.to_parquet(PROCESSED / f"features_{name}.parquet")
    log.info("%s: %d cells, %d features", name, len(df), df.shape[1])


def elevation(g) -> np.ndarray:
    """Copernicus 30 m heights averaged onto the 100 m grid. Sea inside a tile is 0; missing tiles are NaN."""
    dest = INTERIM / "elevation_100m.tif"
    if dest.exists():
        return load_fine(dest)
    out = np.full(g.fine_shape, np.nan, "float32")
    tiles = sorted((RAW / "copernicus_dem_glo30").glob("*.tif"))
    for i, t in enumerate(tiles):
        warp_into(out, t, g)
        if i % 20 == 0:
            log.info("elevation tile %d of %d", i + 1, len(tiles))
    save_fine(out, g, dest)
    return out


def terrain() -> None:
    g = grid()
    z = elevation(g)
    dy, dx = np.gradient(z, g.fine)
    slope = np.degrees(np.arctan(np.hypot(dx, dy))).astype("float32")
    del dx, dy
    cols = {
        "terrain_elevation": cell_stat(z, g, "mean"),
        "terrain_relief_500": cell_stat(z, g, "max") - cell_stat(z, g, "min"),
        "terrain_roughness": cell_stat(z, g, "std"),
        "terrain_slope": cell_stat(slope, g, "mean"),
        "terrain_slope_spread": cell_stat(slope, g, "std"),
    }
    del slope
    zc = cols["terrain_elevation"].reshape(g.nrow, g.ncol)
    for metres in (2000, 10000):  # height above or below the surrounding ground: ridges positive, valleys negative
        cols[f"terrain_position_{metres}"] = (zc - box_mean(zc, (metres // g.cell) | 1)).ravel()
    n = (5000 // g.cell) | 1
    hi = ndi.maximum_filter(np.nan_to_num(zc, nan=-1e9), n)
    lo = ndi.minimum_filter(np.nan_to_num(zc, nan=1e9), n)
    cols["terrain_relief_5000"] = np.where(np.isfinite(zc), hi - lo, np.nan).ravel().astype("float32")
    write("terrain", cols)
    (PROCESSED / "grid.json").write_text(json.dumps(dict(
        crs=g.crs, x0=float(g.x0), y1=float(g.y1), cell=g.cell, fine=g.fine, nrow=g.nrow, ncol=g.ncol)))


# Rock classes of the national 1:1,000,000 map (field Litho1), grouped by what matters for gold.
ROCK = {
    "carbonate": ["calcareous carbonate sedimentary rock", "dolomitic or magnesian sedimentary rock"],
    "clastic": ["sandstone", "conglomerate", "mudstone", "shale", "breccia"],
    "cover": ["sand", "composite genesis material"],
    "felsic_volcanic": ["rhyolitic rock"],
    "intermediate_volcanic": ["andesitic rock", "trachyandesite"],
    "mafic_volcanic": ["basaltic rock", "tephritic rock"],
    "felsic_intrusive": ["granite", "monzonite", "tonalite"],
    "mafic_intrusive": ["gabbro", "diorite"],
    "low_grade_metamorphic": ["phillite", "schist", "quartzite"],
    "high_grade_metamorphic": ["gneiss", "granulite", "eclogite", "metamorphic rock"],
}
# Mountain-building cycle of each unit (field Ciclo_Orog), by key words, first match wins.
CYCLE = {"young_volcanic": ["vulcanismo legato", "vulcanismo intraplacca"], "hercynian": ["ercin"],
         "post_alpine": ["post-orogenesi alpina", "plio-quaternario"], "pre_alpine": ["pre-orogenesi alpina"],
         "alpine": ["sin-orogenesi alpina", "ciclo alpino"]}
GRADE = {"basso grado": 1.0, "vario grado": 2.0, "medio grado": 2.0, "alto grado": 3.0}  # field Ambiente
FAULT = {"thrust": "sovrascorrimento", "normal": "faglia diretta", "strike_slip": "trascorrente",
         "caldera": "caldera"}
TREND = {"nw": 135, "ne": 45, "ew": 90, "ns": 0}  # strike directions counted separately


def first_match(text: str, table: dict[str, list[str]]) -> str | None:
    t = str(text).lower()
    return next((k for k, words in table.items() if any(w in t for w in words)), None)


def burn(geoms, values, g, touched=False, dtype="uint8") -> np.ndarray:
    pairs = [(x, int(v)) for x, v in zip(geoms, values, strict=True) if x is not None and not x.is_empty and v]
    if not pairs:
        return np.zeros(g.fine_shape, dtype)
    return rasterize(pairs, g.fine_shape, transform=g.fine_transform, all_touched=touched, dtype=dtype)


def distance(mask: np.ndarray, g, cap: float = CAP) -> np.ndarray:
    if not mask.any():
        return np.full(mask.shape, cap, "float32")
    return np.minimum(ndi.distance_transform_edt(~mask) * g.fine, cap).astype("float32")


def segments_by_trend(lines: gpd.GeoSeries, tol: float = 25.0) -> dict[str, list]:
    """Cut lines into straight pieces and sort them by strike direction (0 = north-south, 90 = east-west)."""
    import shapely
    out = {k: [] for k in TREND}
    for line in lines.explode(index_parts=False):
        if line is None or line.is_empty:
            continue
        xy = np.asarray(line.coords)
        d = np.diff(xy[:, :2], axis=0)
        az = np.degrees(np.arctan2(d[:, 0], d[:, 1])) % 180
        for k, t in TREND.items():
            near = np.minimum(np.abs(az - t), 180 - np.abs(az - t)) <= tol
            out[k] += [shapely.LineString(xy[i:i + 2, :2]) for i in np.flatnonzero(near)]
    return out


def geology() -> None:
    """National 1:1,000,000 map: rock classes, cycles, metamorphic grade, contacts, faults and tectonic borders.
    A 250 m working grid is used; the map itself is not more precise than that."""
    g = grid(500, 250)
    d = RAW / "italy_geology_1m"
    mean = lambda a: cell_stat(np.asarray(a, "float32"), g, "mean")  # noqa: E731
    u = gpd.read_file(d / "units.geojson").to_crs(g.crs)
    rock_of = {name: k for k, names in ROCK.items() for name in names}
    rock = u.Litho1.str.lower().map(rock_of)
    odd = rock.isna() & u.Descrizione.ne("Lago")  # lakes have no rock class and stay unmapped
    if odd.any():
        raise ValueError(f"rock classes with no group: {sorted(set(u.Litho1[odd].astype(str)))}")
    code = {k: i + 1 for i, k in enumerate(ROCK)}
    lith = burn(u.geometry, rock.map(code).fillna(0), g)
    cols = {"land_fraction": mean(lith > 0)}
    reg = gpd.read_file(RAW / "italy_regions" / "regioni.geojson").to_crs(g.crs)  # the map also covers Corsica
    region = burn(reg.geometry, np.arange(1, len(reg) + 1), g)                  # and strips of neighbours
    cols["italy_fraction"] = mean((region > 0) & (lith > 0))
    region_of_cell = region.reshape(g.nrow, g.k, g.ncol, g.k).max(axis=(1, 3)).ravel()
    for k, i in code.items():
        cols[f"geo_frac_{k}"] = mean(lith == i)
    groups = {"felsic_intrusive": ["felsic_intrusive"], "mafic_intrusive": ["mafic_intrusive"],
              "volcanic": ["felsic_volcanic", "intermediate_volcanic", "mafic_volcanic"],
              "metamorphic": ["low_grade_metamorphic", "high_grade_metamorphic"], "carbonate": ["carbonate"]}
    for name, members in groups.items():
        cols[f"geo_dist_{name}"] = mean(distance(np.isin(lith, [code[m] for m in members]), g))
    cyc = u.Ciclo_Orog.map(lambda t: first_match(t, CYCLE))
    ccode = {k: i + 1 for i, k in enumerate(CYCLE)}
    cr = burn(u.geometry, cyc.map(ccode).fillna(0), g)
    for k, i in ccode.items():
        cols[f"geo_cycle_{k}"] = mean(cr == i)
    grade = u.Ambiente.map(lambda t: next((v for k, v in GRADE.items() if k in str(t).lower()), 0.0))
    cols["geo_metamorphic_grade"] = mean(burn(u.geometry, grade, g))
    oph = u.Ambiente.fillna("").str.contains("Ofioliti")
    orr = burn(u.geometry, oph.astype(int), g).astype(bool)
    cols["geo_frac_ophiolite_basin"] = mean(orr)
    cols["geo_dist_ophiolite_basin"] = mean(distance(orr, g))
    # contacts: neighbouring pixels of different rock class, both mapped, not cover against cover
    hard = (lith > 0) & (lith != code["cover"])
    edge = np.zeros(lith.shape, bool)
    for a, b in ((np.s_[:, :-1], np.s_[:, 1:]), (np.s_[:-1, :], np.s_[1:, :])):
        diff = (lith[a] != lith[b]) & (lith[a] > 0) & (lith[b] > 0) & (hard[a] | hard[b])
        edge[a] |= diff
        edge[b] |= diff
    cols["geo_dist_contact"] = mean(distance(edge, g))
    cols["geo_contact_density_2500"] = mean(box_mean(edge.astype("float32"), 21))
    del cr, orr, hard

    f = gpd.read_file(d / "faults.geojson").to_crs(g.crs)
    allf = burn(f.geometry, np.ones(len(f)), g, touched=True).astype(bool)
    cols["struct_dist_fault"] = mean(distance(allf, g))
    for metres in (2500, 10000):
        cols[f"struct_fault_density_{metres}"] = mean(box_mean(allf.astype("float32"), (2 * metres // g.fine) | 1))
    for k, word in FAULT.items():
        m = f.TIPO.fillna("").str.contains(word)
        cols[f"struct_dist_{k}"] = mean(distance(burn(f.geometry[m], np.ones(int(m.sum())), g, True).astype(bool), g))
    for k, segs in segments_by_trend(f.geometry).items():
        r = burn(segs, np.ones(len(segs)), g, True).astype("float32")
        cols[f"struct_trend_{k}_5000"] = mean(box_mean(r, (10000 // g.fine) | 1))
    t = gpd.read_file(d / "tectonic_units.geojson").to_crs(g.crs)
    tl = gpd.read_file(d / "tectonic_lines.geojson").to_crs(g.crs)
    border = burn(list(t.geometry.boundary) + list(tl.geometry), np.ones(len(t) + len(tl)), g, True).astype(bool)
    cols["struct_dist_tectonic_border"] = mean(distance(border, g))
    dom = t.dominio.fillna("N.D.")
    names = sorted(set(dom) - {"N.D."})
    dr = burn(t.geometry, dom.map({n: i + 1 for i, n in enumerate(names)}).fillna(0), g)
    for i in range(len(names)):
        cols[f"tect_domain_{i + 1:02d}"] = mean(dr == i + 1)
    (PROCESSED / "tectonic_domains.json").write_text(json.dumps(
        {f"tect_domain_{i + 1:02d}": n for i, n in enumerate(names)}, ensure_ascii=False, indent=1), encoding="utf-8")

    s = gpd.read_file(RAW / "italy_thermal_springs" / "hydrothermal_springs.geojson").to_crs(g.crs)
    sr = burn(s.geometry, np.ones(len(s)), g, True).astype(bool)
    cols["spring_dist"] = mean(distance(sr, g, 30_000.0))
    n = (20000 // g.fine) | 1
    cols["spring_count_10000"] = mean(box_mean(sr.astype("float32"), n) * n ** 2)

    for k in list(cols):  # nothing is kept for sea or for ground outside the national map
        if k != "land_fraction":
            cols[k] = np.where(cols["land_fraction"] > 0, cols[k], np.nan)
    cols["land_fraction"] = np.where(cols["land_fraction"] > 0, cols["land_fraction"], np.nan)
    write("geology", cols)
    xx, yy = g.centres()
    from earthmine.geospatial.grid import to_lonlat
    keep = np.isfinite(cols["land_fraction"])
    lon, lat = to_lonlat(xx.ravel()[keep], yy.ravel()[keep], g.crs)
    cells = pd.DataFrame({"x": xx.ravel()[keep], "y": yy.ravel()[keep], "lon": lon, "lat": lat,
                          "land_fraction": cols["land_fraction"][keep],
                          "italy_fraction": cols["italy_fraction"][keep], "region": region_of_cell[keep]},
                         index=np.flatnonzero(keep))
    (PROCESSED / "regions.json").write_text(json.dumps(
        {i + 1: str(n) for i, n in enumerate(reg["REGIONE"])}, ensure_ascii=False, indent=1), encoding="utf-8")
    cells.index.name = "cell"
    cells.to_parquet(PROCESSED / "cells.parquet")
    log.info("cells with mapped ground: %d", len(cells))


def magnetics() -> None:
    """EMAG2 v3 magnetic anomaly at 4 km altitude. One value covers about 50 cells, so this is regional context."""
    g = grid(500, 500)
    src = config.RAW / "global" / "emag2_v3" / "EMAG2_V3_20170530_UpCont.tif"
    with rasterio.open(src) as d:
        w = rasterio.windows.from_bounds(4.0, 34.0, 21.0, 49.0, d.transform).round_offsets().round_lengths()
        a = d.read(1, window=w).astype("float32")
        a[a < -1e30] = np.nan
        out = np.full(g.fine_shape, np.nan, "float32")
        reproject(a, out, src_transform=d.window_transform(w), src_crs="EPSG:4326", src_nodata=np.nan,
                  dst_transform=g.fine_transform, dst_crs=g.crs, dst_nodata=np.nan, resampling=Resampling.bilinear)
    gy, gx = np.gradient(out, g.cell)
    cols = {"mag_anomaly": out.ravel(), "mag_gradient": (np.hypot(gx, gy) * 1000).ravel().astype("float32"),
            "mag_relative_20000": (out - box_mean(out, 41)).ravel()}
    write("magnetics", cols)


# Rock types of the national 1:100,000 map (INSPIRE lithology terms), grouped by what matters for gold.
ROCK100 = {
    "cover": ["clasticSediment", "clay", "sand", "gravel", "diamicton", "unconsolidatedMaterial", "peat",
              "mudSizeSediment", "silt", "naturalUnconsolidatedMaterial", "residualMaterial", "sedimentaryMaterial",
              "anthropogenicMaterial", "boulderGravelSizeSediment", "carbonateSedimentaryMaterial",
              "dolomiticSediment", "calcareousCarbonateSedimentaryMaterial", "impureCarbonateSediment",
              "calcareousCarbonateSediment", "carbonateSediment", "duricrust", "bauxite"],
    "clastic": ["sandstone", "claystone", "mudstone", "conglomerate", "siltstone", "shale", "clasticSedimentaryRock",
                "breccia", "hybridSedimentaryRock", "lignite", "bitumen", "ironRichSedimentaryRock"],
    "carbonate": ["limestone", "impureCarbonateSedimentaryRock", "dolomite", "calcareousCarbonateSedimentaryRock",
                  "carbonateMudstone", "impureDolomite", "impureLimestone", "carbonateSedimentaryRock",
                  "carbonateWackestone", "framestone", "grainstone", "chalk"],
    "siliceous": ["nonClasticSiliceousSedimentaryRock", "biogenicSilicaSedimentaryRock"],
    "evaporite": ["evaporite"],
    "travertine": ["travertine"],
    "felsic_volcanic": ["rhyolite", "rhyolitoid", "trachyte", "porphyry", "dacite", "acidicIgneousRock", "phonolite",
                        "trachyticRock"],
    "mafic_volcanic": ["basalt", "andesite", "basicIgneousRock", "tephrite", "latite", "foidite", "spilite",
                       "basanite", "intermediateCompositionIgneousRock"],
    "pyroclastic": ["ashTuffLapillistoneAndLapilliTuff", "pyroclasticRock", "pyroclasticMaterial", "tuffite",
                    "ashAndLapilli", "ashBrecciaBombOrBlockTephra", "tuffBrecciaAgglomerateOrPyroclasticBreccia",
                    "fragmentalIgneousRock", "glassyIgneousRock"],
    "felsic_intrusive": ["granite", "granodiorite", "tonalite", "pegmatite", "aplite", "syenogranite", "granitoid",
                         "monzonite", "quartzDiorite", "syenite", "monzodiorite"],
    "mafic_intrusive": ["diorite", "gabbro", "gabbroid", "quartzGabbro"],
    "ultramafic": ["serpentinite", "peridotite", "ultrabasicIgneousRock", "ultramaficIgneousRock", "pyroxenite"],
    "gneiss": ["gneiss", "paragneiss", "orthogneiss", "migmatite", "granulite"],
    "schist": ["schist", "micaSchist", "phyllite", "slate", "metamorphicRock", "compositeGenesisRock"],
    "metabasite": ["amphibolite", "eclogite"],
    "quartzite": ["quartzite"],
    "marble": ["marble", "crystallineCarbonate"],
    "fault_rock": ["myloniticRock", "faultRelatedMaterial"],
    "other_igneous": ["igneousRock"],
    # dykes and veins (lamprophyre, porphyry and quartz veins). Units named as mineralisation are left out below.
    "dyke_vein": ["mineralizedZone"],
}
ROCK100_GROUPS = {
    "felsic_intrusive": ["felsic_intrusive"], "mafic_ultramafic": ["mafic_intrusive", "ultramafic", "metabasite"],
    "volcanic": ["felsic_volcanic", "mafic_volcanic", "pyroclastic"],
    "metamorphic": ["gneiss", "schist", "metabasite", "quartzite", "marble"], "carbonate": ["carbonate", "marble"],
    "dyke_vein": ["dyke_vein"], "fault_rock": ["fault_rock"], "travertine": ["travertine"],
}
# Named ages of the international time scale: start and end in million years (rounded; Precambrian capped).
AGES = {
    "present": (0, 0), "holocene": (0.0117, 0), "upperpleistocene": (0.129, 0.0117),
    "middlepleistocene": (0.774, 0.129), "calabrian": (1.80, 0.774), "gelasian": (2.58, 1.80),
    "pleistocene": (2.58, 0.0117), "quaternary": (2.58, 0), "piacenzian": (3.60, 2.58), "zanclean": (5.33, 3.60),
    "pliocene": (5.33, 2.58), "messinian": (7.25, 5.33), "tortonian": (11.63, 7.25), "serravallian": (13.82, 11.63),
    "langhian": (15.97, 13.82), "burdigalian": (20.44, 15.97), "aquitanian": (23.03, 20.44),
    "miocene": (23.03, 5.33), "neogene": (23.03, 2.58), "chattian": (27.82, 23.03), "rupelian": (33.9, 27.82),
    "oligocene": (33.9, 23.03), "priabonian": (37.71, 33.9), "bartonian": (41.2, 37.71), "lutetian": (47.8, 41.2),
    "ypresian": (56.0, 47.8), "eocene": (56.0, 33.9), "middleeocene": (47.8, 37.71), "lowereocene": (56.0, 47.8),
    "thanetian": (59.2, 56.0), "selandian": (61.6, 59.2), "danian": (66.0, 61.6), "paleocene": (66.0, 56.0),
    "paleogene": (66.0, 23.03), "cenozoic": (66.0, 0), "maastrichtian": (72.1, 66.0), "campanian": (83.6, 72.1),
    "santonian": (86.3, 83.6), "coniacian": (89.8, 86.3), "turonian": (93.9, 89.8), "cenomanian": (100.5, 93.9),
    "uppercretaceous": (100.5, 66.0), "albian": (113.0, 100.5), "aptian": (121.4, 113.0),
    "barremian": (125.8, 121.4), "hauterivian": (132.6, 125.8), "valanginian": (139.8, 132.6),
    "berriasian": (145.0, 139.8), "lowercretaceous": (145.0, 100.5), "cretaceous": (145.0, 66.0),
    "tithonian": (149.2, 145.0), "kimmeridgian": (154.8, 149.2), "oxfordian": (161.5, 154.8),
    "upperjurassic": (161.5, 145.0), "callovian": (165.3, 161.5), "bathonian": (168.2, 165.3),
    "bajocian": (170.9, 168.2), "aalenian": (174.7, 170.9), "middlejurassic": (174.7, 161.5),
    "toarcian": (184.2, 174.7), "pliensbachian": (192.9, 184.2), "sinemurian": (199.5, 192.9),
    "hettangian": (201.4, 199.5), "lowerjurassic": (201.4, 174.7), "jurassic": (201.4, 145.0),
    "rhaetian": (208.5, 201.4), "norian": (227.0, 208.5), "carnian": (237.0, 227.0),
    "uppertriassic": (237.0, 201.4), "ladinian": (242.0, 237.0), "anisian": (247.2, 242.0),
    "middletriassic": (247.2, 237.0), "lowertriassic": (251.9, 247.2), "triassic": (251.9, 201.4),
    "mesozoic": (251.9, 66.0), "lopingian": (259.5, 251.9), "guadalupian": (273.0, 259.5),
    "cisuralian": (298.9, 273.0), "lowerpermian": (298.9, 273.0), "permian": (298.9, 251.9),
    "pennsylvanian": (323.2, 298.9), "serpukhovian": (330.9, 323.2), "mississippian": (358.9, 323.2),
    "carboniferous": (358.9, 298.9), "upperdevonian": (382.7, 358.9), "middledevonian": (393.3, 382.7),
    "lowerdevonian": (419.2, 393.3), "devonian": (419.2, 358.9), "pridoli": (423.0, 419.2),
    "wenlock": (433.4, 427.4), "silurian": (443.8, 419.2), "upperordovician": (458.4, 443.8),
    "darriwilian": (467.3, 458.4), "middleordovician": (470.0, 458.4), "lowerordovician": (485.4, 470.0),
    "ordovician": (485.4, 443.8), "miaolingian": (509.0, 497.0), "terreneuvian": (538.8, 521.0),
    "cambrian": (538.8, 485.4), "paleozoic": (538.8, 251.9), "precambrian": (1000.0, 538.8),
}
FAULT100 = {"thrust": ["Sovrascorrimento", "Sovrascorrimento presunto", "Faglia inversa"],
            "normal": ["Faglia diretta", "Faglia diretta presunta"],
            "tectonic_contact": ["Linea di contatto tettonico"]}


def age_ma(names: pd.Series, which: int) -> np.ndarray:
    """Start (which=0) or end (which=1) of a named age in million years; unknown names give NaN."""
    key = names.fillna("").str.lower().str.replace(" ", "")
    odd = sorted(set(key) - set(AGES) - {"unknown", ""})
    if odd:
        raise ValueError(f"age names not in the table: {odd}")
    return key.map(lambda k: AGES[k][which] if k in AGES else np.nan).to_numpy("float32")


def geology100k() -> None:
    """National 1:100,000 map: finer rock classes, ages, contacts, dykes and veins, and 66,000 fault lines.
    Same 250 m working grid as the 1:1,000,000 stage. Unit names differ from sheet to sheet, so only the
    harmonised classes are used. Polygons named as mineralisation are left unmapped: they follow known deposits."""
    g = grid(500, 250)
    mean = lambda a: cell_stat(np.asarray(a, "float32"), g, "mean")  # noqa: E731
    u = gpd.read_parquet(INTERIM / "geology_100k.parquet").to_crs(g.crs)
    rock_of = {name: k for k, names in ROCK100.items() for name in names}
    rock = u.lith1.map(rock_of)
    odd = sorted(set(u.lith1[rock.isna()]) - {"unknown"})
    if odd:
        raise ValueError(f"rock types with no group: {odd}")
    ore = u.unit_name.str.contains("mineralizz", case=False) & (u.lith1 == "mineralizedZone")
    log.info("%d polygons named as mineralisation left unmapped", int(ore.sum()))
    rock[ore] = None
    code = {k: i + 1 for i, k in enumerate(ROCK100)}
    lith = burn(u.geometry, rock.map(code).fillna(0), g)
    mapped = lith > 0
    cols = {"g100_mapped": mean(mapped)}
    for k, i in code.items():
        cols[f"g100_frac_{k}"] = mean(lith == i)
    for name, members in ROCK100_GROUPS.items():
        cols[f"g100_dist_{name}"] = mean(distance(np.isin(lith, [code[m] for m in members]), g))

    # ages: the two named ages of each unit, as the logarithm of million years
    start, end = age_ma(u.older, 0), age_ma(u.younger, 1)
    pairs, inverse = np.unique(np.c_[start, end], axis=0, return_inverse=True)  # NaN rows stay NaN in the table
    table = np.vstack([[np.nan, np.nan], pairs]).astype("float32")
    ar = burn(u.geometry, np.ravel(inverse) + 1, g, dtype="uint16")
    s_ma, e_ma = table[ar, 0], table[ar, 1]
    del ar
    with np.errstate(invalid="ignore"):
        cols["g100_age_old"] = cell_stat(np.log10(np.maximum(s_ma, 0.01)), g, "mean")
        cols["g100_age_young"] = cell_stat(np.log10(np.maximum(e_ma, 0.01)), g, "mean")
        intrusive = np.isin(lith, [code["felsic_intrusive"], code["mafic_intrusive"]])
        volcanic = np.isin(lith, [code[m] for m in ROCK100_GROUPS["volcanic"]])
        young_intr = intrusive & (s_ma <= 66)
        tert_volc = volcanic & (s_ma <= 66) & (s_ma > 2.58)
        quat_volc = volcanic & (s_ma <= 2.58)
    cols["g100_frac_intrusive_young"] = mean(young_intr)
    cols["g100_dist_intrusive_young"] = mean(distance(young_intr, g))
    cols["g100_frac_volcanic_tertiary"] = mean(tert_volc)
    cols["g100_dist_volcanic_tertiary"] = mean(distance(tert_volc, g))
    cols["g100_frac_volcanic_quaternary"] = mean(quat_volc)
    del s_ma, e_ma, intrusive, volcanic, young_intr, tert_volc, quat_volc

    # contacts between different rock classes, where at least one side is hard rock
    hard = mapped & (lith != code["cover"])
    edge = np.zeros(lith.shape, bool)
    for a, b in ((np.s_[:, :-1], np.s_[:, 1:]), (np.s_[:-1, :], np.s_[1:, :])):
        diff = (lith[a] != lith[b]) & mapped[a] & mapped[b] & (hard[a] | hard[b])
        edge[a] |= diff
        edge[b] |= diff
    cols["g100_dist_contact"] = mean(distance(edge, g))
    cols["g100_contact_density_2500"] = mean(box_mean(edge.astype("float32"), 21))
    variety = np.zeros(lith.shape, "float32")
    for i in code.values():
        if i != code["cover"]:
            variety += box_mean((lith == i).astype("float32"), 21) > 0
    cols["g100_classes_2500"] = mean(variety)
    del hard, edge, variety

    f = gpd.read_file(RAW / "italy_geology_100k" / "faults.geojson").to_crs(g.crs)
    allf = burn(f.geometry, np.ones(len(f)), g, touched=True).astype(bool)
    cols["s100_dist_fault"] = mean(distance(allf, g))
    sure = f.Stato.eq("Certa")
    cols["s100_dist_fault_certain"] = mean(distance(
        burn(f.geometry[sure], np.ones(int(sure.sum())), g, True).astype(bool), g))
    for metres in (2500, 10000):
        cols[f"s100_fault_density_{metres}"] = mean(box_mean(allf.astype("float32"), (2 * metres // g.fine) | 1))
    for k, kinds in FAULT100.items():
        m = f.Tipologia.isin(kinds)
        cols[f"s100_dist_{k}"] = mean(distance(burn(f.geometry[m], np.ones(int(m.sum())), g, True).astype(bool), g))
    for k, segs in segments_by_trend(f.geometry).items():
        r = burn(segs, np.ones(len(segs)), g, True).astype("float32")
        cols[f"s100_trend_{k}_5000"] = mean(box_mean(r, (10000 // g.fine) | 1))
    del allf
    act = gpd.read_file(RAW / "italy_ithaca_active_faults" / "faults.geojson").to_crs(g.crs)
    cols["s100_dist_active_fault"] = mean(distance(
        burn(act.geometry, np.ones(len(act)), g, True).astype(bool), g, 30_000.0))

    keep = cols["g100_mapped"] > 0
    write("geology100k", {k: np.where(keep, v, np.nan) for k, v in cols.items()})


def gravity() -> None:
    """Pan-Alpine Bouguer anomaly (about 4 km nodes, only north of 41 N). Regional context, like the magnetics."""
    import zipfile

    from rasterio.transform import from_origin
    g = grid(500, 500)
    z = zipfile.ZipFile(RAW / "italy_pan_alpine_gravity" / "2020-045_Zahorec-et-al_AAGRG.zip")
    with z.open("Pan-Alpine_2020_Bouguer_gravity_anomaly_grid.grd") as f:
        tok = f.read().split()
    if tok[0] != b"DSAA":
        raise ValueError("not a Surfer text grid")
    nx, ny = int(tok[1]), int(tok[2])
    x0, x1, y0, y1 = (float(t) for t in tok[3:7])
    a = np.array(tok[9:], "float32").reshape(ny, nx)[::-1]  # the file runs south to north
    dx, dy = (x1 - x0) / (nx - 1), (y1 - y0) / (ny - 1)
    out = np.full(g.fine_shape, np.nan, "float32")
    reproject(a, out, src_transform=from_origin(x0 - dx / 2, y1 + dy / 2, dx, dy), src_crs="EPSG:4326",
              src_nodata=1.70141e38, dst_transform=g.fine_transform, dst_crs=g.crs, dst_nodata=np.nan,
              resampling=Resampling.bilinear)
    gy, gx = np.gradient(out, g.cell)
    write("gravity", {"grav_bouguer": out.ravel(), "grav_gradient": (np.hypot(gx, gy) * 1000).ravel().astype("float32"),
                      "grav_relative_20000": (out - box_mean(out, 41)).ravel()})


STAGES = {"terrain": terrain, "geology": geology, "magnetics": magnetics, "geology100k": geology100k,
          "gravity": gravity}


def main(argv: list[str]) -> None:
    config.setup_logging()
    if not argv or any(a not in STAGES for a in argv):
        sys.exit(f"stages: {', '.join(STAGES)}")
    for a in argv:
        log.info("stage %s", a)
        STAGES[a]()


if __name__ == "__main__":
    main(sys.argv[1:])
