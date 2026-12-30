"""Features from the remaining Italian datasets: regional maps, the 1:500,000 map, bedding, and exploration records.

Usage: build_italy_regional.py <stage> [<stage> ...]     stages: sardinia, tuscany, national, evidence

  sardinia   Sardinia 1:25,000 geology (rock units, faults, schistosity)            -> features_sardinia25k
  tuscany    Tuscany 1:10,000 geology (rock units, faults, cataclastic zones, folds) -> features_tuscany10k
  national   1:500,000 composition classes and the 1:100,000 bedding measurements    -> features_national2
  evidence   non-gold mineral showings, mines and drill collars                      -> features_evidence

Column prefixes: `reg`, `n500`, `bed` describe the ground. `ev` describes where people have already looked, so it
is only used in the separate "all evidence" model. Rock groups were fixed from the legends before any model saw them.
The Tuscany layers must first be unpacked (7z) into <data>/interim/italy/tuscany_dbg.
"""
from __future__ import annotations

import logging
import re
import sys

import geopandas as gpd
import numpy as np
import pandas as pd
from build_italy_features import burn, distance, write
from build_italy_labels import has
from italy_lib import CAP, INTERIM, PROCESSED, RAW, box_mean, cell_stat, grid
from scipy.spatial import cKDTree

from earthmine import config
from earthmine.geospatial.grid import Grid

log = logging.getLogger("build_italy_regional")
SARD = RAW / "italy_sardinia_geology_25k"
TUSC = INTERIM / "tuscany_dbg" / "DBG_REGIONE_TOSCANA_NOVEMBRE_2018" / "dbg_shapefile"


def window(bounds, fine: int = 100, pad: float = 10_000.0) -> tuple[Grid, np.ndarray]:
    """A piece of the national grid around `bounds`, and the national cell id of each of its cells."""
    g = grid()
    c0, c1 = int((bounds[0] - pad - g.x0) // g.cell), int((bounds[2] + pad - g.x0) // g.cell) + 1
    r0, r1 = int((g.y1 - bounds[3] - pad) // g.cell), int((g.y1 - bounds[1] + pad) // g.cell) + 1
    c0, r0, c1, r1 = max(c0, 0), max(r0, 0), min(c1, g.ncol), min(r1, g.nrow)
    w = Grid(g.x0 + c0 * g.cell, g.y1 - r0 * g.cell, g.cell, fine, r1 - r0, c1 - c0, g.crs)
    return w, (np.arange(r0, r1)[:, None] * g.ncol + np.arange(c0, c1)[None, :]).ravel()


def save(name: str, cols: dict, ids: np.ndarray, keep: np.ndarray) -> None:
    df = pd.DataFrame(cols, index=pd.Index(ids, name="cell"))[keep]
    df.to_parquet(PROCESSED / f"features_{name}.parquet")
    log.info("%s: %d cells, %d features", name, len(df), df.shape[1])


def rock_columns(lith: np.ndarray, code: dict, g: Grid, soft: set[str]) -> dict:
    """Share of the cell, distance to each rock group, contacts between groups, and variety within 2.5 km."""
    mean = lambda a: cell_stat(np.asarray(a, "float32"), g, "mean")  # noqa: E731
    cols, variety = {}, np.zeros(lith.shape, "float32")
    n = (5000 // g.fine) | 1
    for k, i in code.items():
        m = lith == i
        cols[f"reg_frac_{k}"] = mean(m)
        if k not in soft:
            cols[f"reg_dist_{k}"] = mean(distance(m, g))
            variety += box_mean(m.astype("float32"), n) > 0
    hard = (lith > 0) & ~np.isin(lith, [code[k] for k in soft])
    edge = np.zeros(lith.shape, bool)
    for a, b in ((np.s_[:, :-1], np.s_[:, 1:]), (np.s_[:-1, :], np.s_[1:, :])):
        d = (lith[a] != lith[b]) & (lith[a] > 0) & (lith[b] > 0) & (hard[a] | hard[b])
        edge[a] |= d
        edge[b] |= d
    cols["reg_dist_contact"] = mean(distance(edge, g))
    cols["reg_contact_density_2500"] = mean(box_mean(edge.astype("float32"), n))
    cols["reg_classes_2500"] = mean(variety)
    return cols


def line_columns(lines: gpd.GeoDataFrame, kinds: dict[str, pd.Series], g: Grid) -> dict:
    mean = lambda a: cell_stat(np.asarray(a, "float32"), g, "mean")  # noqa: E731
    out = {}
    for k, m in kinds.items():
        r = burn(lines.geometry[m], np.ones(int(m.sum())), g, True).astype(bool)
        out[f"reg_dist_{k}"] = mean(distance(r, g))
        if k == "fault":
            for metres in (1500, 5000):
                out[f"reg_fault_density_{metres}"] = mean(box_mean(r.astype("float32"), (2 * metres // g.fine) | 1))
    return out


def direction_spread(pts: gpd.GeoDataFrame, azimuth: pd.Series, dip: pd.Series, xy: np.ndarray, radius: float,
                     least: int = 5) -> tuple[np.ndarray, np.ndarray]:
    """Around each point of `xy`: how much dip directions vary (0 = parallel, 1 = every way) and the mean dip."""
    a = np.radians(azimuth.to_numpy(float))
    tree = cKDTree(np.c_[pts.geometry.x, pts.geometry.y])
    near = tree.query_ball_point(xy, radius, workers=4)
    spread, mean_dip, dips = np.full(len(xy), np.nan), np.full(len(xy), np.nan), dip.to_numpy(float)
    for i, j in enumerate(near):
        if len(j) >= least:
            spread[i] = 1 - np.hypot(np.cos(a[j]).mean(), np.sin(a[j]).mean())
            mean_dip[i] = dips[j].mean()
    return spread, mean_dip


# Sardinia: parent unit code (field UNITAGERAR) gives the family; key words in the description split it further.
SARD_FAMILY = [("A", "cover"), ("B12", "cover"), ("B11", "plateau_basalt"), ("B22", "tertiary_volcanic"),
               ("B24", "tertiary_volcanic"), ("B25", "tertiary_volcanic"), ("B", "tertiary_sediment"),
               ("C221", "permian_volcanic"), ("C120", "permian_volcanic"), ("C", "mesozoic_sediment"),
               ("D100", "dyke"), ("D", "granitoid"), ("E11", "high_grade"), ("E12", "high_grade"), ("E", "low_grade")]
SARD_SPLIT = {
    "tertiary_volcanic": [("tertiary_felsic", "riolit|riodacit|ignimbrit"), ("tertiary_andesite", "andesit|dacit")],
    "granitoid": [("leucogranite", "leucogranit"), ("mafic_intrusive", "gabbr")],
    "low_grade": [("black_shale", "scisti neri|carbonios|graptolit|grafit|lidit"),
                  ("metavolcanic", "metavulcan|porfiroid|metariolit|metaandesit|metabasalt|metaepiclast"),
                  ("marble", "marm|metacalcar|calcar|dolomi")],
}


def sardinia_group(code: str, text: str) -> str | None:
    """Rock group of one polygon. Quartz veins 'often mineralised' return None: they go to the evidence model."""
    t = str(text).lower()
    if not isinstance(code, str) or not code or "mineralizz" in t:
        return None
    family = next(name for start, name in SARD_FAMILY if code.startswith(start))
    return next((name for name, words in SARD_SPLIT.get(family, []) if re.search(words, t)), family)


def sardinia() -> None:
    a = gpd.read_file(f"zip://{SARD / 'geologiaAreali.zip'}").to_crs(grid().crs)
    g, ids = window(a.total_bounds)
    group = pd.Series([sardinia_group(c, t) for c, t in zip(a.UNITAGERAR, a.TIPOUNIT_1, strict=True)], index=a.index)
    names = sorted(set(group.dropna()))
    code = {k: i + 1 for i, k in enumerate(names)}
    log.info("km2 by group\n%s", (a.area / 1e6).groupby(group.fillna("(left out)")).sum().round(0).to_string())
    lith = burn(a.geometry, group.map(code).fillna(0), g)
    cols = rock_columns(lith, code, g, {"cover"})
    f = gpd.read_file(f"zip://{SARD / 'geologiaLineari.zip'}").to_crs(g.crs)
    d = f.simbDesc
    cols |= line_columns(f, {"fault": d.str.contains("Faglia"), "normal": d.str.contains("Diretta"),
                             "strike_slip": d.str.contains("Trascorrente"),
                             "main_thrust": d.str.contains("Sovrascorrimento Principale"),
                             "thrust": d.str.contains("Sovrascorrimento|Inversa")}, g)
    p = gpd.read_file(f"zip://{SARD / 'geologiaPuntuali.zip'}").to_crs(g.crs)
    s = p[p.SIMBDESC.fillna("").str.contains("Superficie di scistosita")]
    folds = p[p.SIMBDESC.fillna("").str.contains("Asse di piega della")]
    xx, yy = g.centres()
    xy = np.c_[xx.ravel(), yy.ravel()]
    mapped = cell_stat((burn(a.geometry, np.ones(len(a)), g) > 0).astype("float32"), g, "mean") > 0
    cols["reg_schist_spread"], cols["reg_schist_dip"] = (np.full(len(xy), np.nan) for _ in range(2))
    cols["reg_schist_spread"][mapped], cols["reg_schist_dip"][mapped] = direction_spread(
        s, s.IMMERSIONE, s.INCLINAZ, xy[mapped], 3000)
    cols["reg_dist_fold_axis"] = np.minimum(cKDTree(np.c_[folds.geometry.x, folds.geometry.y]).query(xy)[0], CAP)
    save("sardinia25k", cols, ids, mapped)


# Tuscany: the database's own 1:250,000 grouping of its 446 formations (field sigla250k), regrouped for gold.
TUSC_GROUP = {
    "cavernoso": ["CCA"], "tuscan_carbonate": ["CAL", "MAS", "MAA"], "tuscan_shale": ["STO", "SCI"],
    "basement": ["VER", "BAS", "FIL", "PER", "PSV", "UAT"],
    "sandstone": ["MAC", "CEV", "ARB", "GOT", "PTF", "PSM", "FMA"], "ligurian_shale": ["APA", "AVR", "ACC", "DSA"],
    "ligurian_flysch": ["MLL", "ELM", "CAA", "SMN"], "ophiolite": ["OFI", "BRO", "CBA", "UAO"],
    "volcanic": ["VUL"], "intrusive": ["INT", "RMC"], "travertine": ["TVT"],
    "neogene": ["FAA", "PLI", "PLE", "VIL", "EMO", "MES", "FOS", "FMN", "ROS"], "cover": ["99"],
}
# In southern Tuscany antimony and gold sit in silica bodies where these carbonates lie under a clay-rich seal.
RESERVOIR, SEAL = ("cavernoso", "tuscan_carbonate"), ("ligurian_shale", "ligurian_flysch", "tuscan_shale", "neogene")


def tuscany() -> None:
    a = gpd.read_file(TUSC / "dbcg_ulfareale.shp").to_crs(grid().crs)
    g, ids = window(a.total_bounds)
    group = a.sigla250k.map({s: k for k, members in TUSC_GROUP.items() for s in members})
    if group.isna().any():
        raise ValueError(f"formation groups not in the table: {sorted(set(a.sigla250k[group.isna()]))}")
    code = {k: i + 1 for i, k in enumerate(TUSC_GROUP)}
    lith = burn(a.geometry, group.map(code), g)
    reg = gpd.read_file(RAW / "italy_regions" / "regioni.geojson").to_crs(g.crs)
    inside = burn(reg.geometry[reg.REGIONE.str.upper().eq("TOSCANA")], [1], g) > 0
    lith[inside & (lith == 0)] = code["cover"]  # river and slope deposits are not in the rock layer
    cols = rock_columns(lith, code, g, {"cover"})
    res, seal = np.isin(lith, [code[k] for k in RESERVOIR]), np.isin(lith, [code[k] for k in SEAL])
    touch = np.zeros(lith.shape, bool)
    for p, q in ((np.s_[:, :-1], np.s_[:, 1:]), (np.s_[:-1, :], np.s_[1:, :])):
        d = (res[p] & seal[q]) | (seal[p] & res[q])
        touch[p] |= d
        touch[q] |= d
    mean = lambda x: cell_stat(np.asarray(x, "float32"), g, "mean")  # noqa: E731
    cols["reg_dist_sealed_carbonate"] = mean(distance(touch, g))
    cols["reg_sealed_carbonate_density_2500"] = mean(box_mean(touch.astype("float32"), 51))
    f = gpd.read_file(TUSC / "dbcg_limitegeologico.shp", where="tipo_limg >= 2000 AND tipo_limg < 3000").to_crs(g.crs)
    t = f.desc_limg
    cols |= line_columns(f, {"fault": t.str.startswith("faglia"), "normal": t.str.contains("diretta"),
                             "thrust": t.str.contains("sovrascorrimento|inversa"),
                             "low_angle": t.str.contains("basso angolo"),
                             "tectonic_contact": t.str.startswith("contatto tettonico")}, g)
    z = gpd.read_file(TUSC / "dbcg_processogeologicoparticolare.shp").to_crs(g.crs)
    z = z[z.descr_pgp.str.contains("cataclas|milonit|fratturazione")]
    cols["reg_dist_cataclastic_zone"] = mean(distance(burn(z.geometry, np.ones(len(z)), g, True) > 0, g))
    ax = gpd.read_file(TUSC / "dbcg_strutturaplicativa.shp").to_crs(g.crs)
    up = ax[ax.desc_stpli.str.contains("anticlinale|antiforme")]
    cols["reg_dist_anticline"] = mean(distance(burn(up.geometry, np.ones(len(up)), g, True) > 0, g))
    save("tuscany10k", cols, ids, mean(inside) >= 0.5)


COMPOSITION = {  # field COMPOSIZIONE of the 1:500,000 map, hard rocks only
    "grade_low": "basso grado", "grade_medium": "medio grado", "grade_high": "alto grado", "ophiolite": "Ofioliti",
    "alpine_cycle": "Ciclo alpino", "paleozoic_cycle": "Cicli paleozoici", "rhyolite": "Rioliti",
    "andesite": "Andesiti", "trachyte": "Latiti|Fonoliti", "basalt": "Basalti|Foiditi", "turbidite": "torbiditiche",
    "platform_carbonate": "facies netritica", "pelagic_carbonate": "facies pelagica", "evaporite": "evaporitici"}


def national() -> None:
    g = grid(500, 250)
    u = gpd.read_file(RAW / "italy_geology_500k" / "units.geojson").to_crs(g.crs)
    text, cols = u.COMPOSIZIONE.fillna(""), {}
    for k, words in COMPOSITION.items():
        m = text.str.contains(words)
        r = burn(u.geometry[m], np.ones(int(m.sum())), g) > 0
        cols[f"n500_frac_{k}"] = cell_stat(r.astype("float32"), g, "mean")
        cols[f"n500_dist_{k}"] = cell_stat(distance(r, g), g, "mean")
    b = gpd.read_file(RAW / "italy_geology_100k" / "bedding.geojson").to_crs(g.crs)
    b = b[b.immersio.between(1, 360)]  # 0 and 999 mean "not recorded"
    c = pd.read_parquet(PROCESSED / "cells.parquet", columns=["x", "y"])
    for k in ("bed_spread_5000", "bed_dip_class_5000"):
        cols[k] = np.full(g.nrow * g.ncol, np.nan)
    cols["bed_spread_5000"][c.index], cols["bed_dip_class_5000"][c.index] = direction_spread(
        b, b.immersio, b.inclina, c.to_numpy(), 5000)
    land = np.zeros(g.nrow * g.ncol, bool)
    land[c.index] = True
    write("national2", {k: np.where(land, v, np.nan) for k, v in cols.items()})


# Main-element codes of the RIMIN archive. The code table is not published; meanings are read from the minerals named
# with each code (121 galena, 122 sphalerite, 123 chalcopyrite, 125 scheelite, 126 molybdenite, 132 stibnite, ...).
ELEMENT = {"base_metal": [121, 122, 123], "tungsten_moly": [125, 126], "antimony": [132], "mercury": [133],
           "silver": [135], "barite_fluorite": [136, 137], "iron_manganese": [139, 141], "pyrite": [144],
           "arsenic": [145]}
WORDS = {"base_metal": "GALENA|BLENDA|CALCOPIRITE|RAME|CALAMINA", "tungsten_moly": "SCHEELITE|MOLIBDENITE|WOLFRAM",
         "antimony": "ANTIMON|STIBIN", "mercury": "CINABRO|MERCURIO", "silver": "ARGENT",
         "barite_fluorite": "BARITE|FLUORITE", "iron_manganese": "SIDERITE|MAGNETITE|EMATITE|MANGANESE|FERRO",
         "pyrite": "PIRITE", "arsenic": "ARSENO"}
SYMBOL = {"base_metal": {"PB", "ZN", "CU"}, "tungsten_moly": {"W", "MO"}, "antimony": {"SB"}, "mercury": {"HG"},
          "silver": {"AG"}, "barite_fluorite": {"BA", "F"}, "iron_manganese": {"FE", "MN"}, "pyrite": {"PIR"},
          "arsenic": {"AS"}}


def showings() -> gpd.GeoDataFrame:
    """Every non-gold mineral showing or mine, one row per element group. Rows that list gold are left out."""
    out = []

    def add(g, mask, group):
        out.append(gpd.GeoDataFrame({"group": group}, index=range(int(mask.sum())),
                                    geometry=g.geometry[mask].values, crs=g.crs).to_crs(grid().crs))

    d = RAW / "italy_rimin_exploration_archive"
    pts = gpd.read_file(d / "geomital.geojson")[["codice", "geometry"]]
    main, miner = (pd.read_csv(d / f"tab_geomital_{t}.csv") for t in ("elupr", "miner"))
    second = pd.read_csv(d / "tab_geomital_eluse.csv")
    gold = (set(main.id[main.elupr == 134]) | set(second.id[second.eluse == 134])
            | set(miner.id[has(miner.miner, r"\bORO\b|\bAU\b|AURIF")]))
    pts = pts[~pts.codice.isin(gold)]
    for k, codes in ELEMENT.items():
        add(pts, pts.codice.isin(set(main.id[main.elupr.isin(codes)])), k)
    g = gpd.read_file(RAW / "italy_gemma_mine_sites" / "siti_minerari.geojson")
    g = g[~has(g.minerali_estratti, "ORO|AURIF")]
    for k, w in WORDS.items():
        text = g.minerali_estratti.str.upper().str.replace("ARSENOPIRITE|CALCOPIRITE", "", regex=True) \
            if k == "pyrite" else g.minerali_estratti
        add(g, has(text, w), k)
    s = gpd.read_file(RAW / "italy_sardinia_metallogenic" / "mappa_metallogenica.geojson")
    tags = s[[f"mat_{i}" for i in range(1, 11)]].apply(lambda r: {str(v).strip().upper() for v in r}, axis=1)
    for k, symbols in SYMBOL.items():
        add(s, tags.map(lambda t, y=symbols: "AU" not in t and bool(t & y)), k)
    z = f"zip://{RAW / 'italy_tuscany_mineral_resources' / 'BD_RIMI.zip'}!BD_RIMI/SHP/"
    sites = gpd.read_file(z + "siti_minerari.shp")
    el = gpd.read_file(z + "Descrizione_Siti_Minerari.dbf", ignore_geometry=True).set_index("codice").elementi_m
    tags = sites.codice.map(el[~el.index.duplicated()]).fillna("").map(
        lambda t: {x.strip().upper() for x in re.split("[,;-]", t)})
    for k, symbols in SYMBOL.items():
        add(sites, tags.map(lambda t, y=symbols: not t & {"AU", "SB"} and bool(t & y)), k)
    veins = gpd.read_file(f"zip://{SARD / 'geologiaAreali.zip'}")
    veins = veins[veins.TIPOUNIT_1.fillna("").str.contains("Filoni idrotermali a prevalente quarzo")]
    veins["geometry"] = veins.representative_point()
    add(veins, pd.Series(True, index=veins.index), "quartz_vein")
    z = gpd.read_file(TUSC / "dbcg_processogeologicoparticolare.shp")
    z["geometry"] = z.representative_point()
    add(z, z.descr_pgp.str.contains("mineralizz|idrotermale|ossidazione"), "alteration_zone")
    e = gpd.read_file(TUSC / "dbcg_altrarisorsa.shp")
    add(e, e.desc_alris.eq("manifestazione di interesse minerario"), "mineral_showing")
    drill = gpd.read_file(d / "sondaggi.geojson")
    add(drill, pd.Series(True, index=drill.index), "drill_collar")
    e = pd.concat(out, ignore_index=True)
    e = e[e.geometry.notna() & ~e.geometry.is_empty]
    xy = np.c_[e.geometry.x, e.geometry.y]
    return e[np.isfinite(xy).all(axis=1)]


def evidence() -> None:
    e = showings()
    log.info("evidence points\n%s", e.group.value_counts().to_string())
    c = pd.read_parquet(PROCESSED / "cells.parquet", columns=["x", "y"])
    xy, cols = c.to_numpy(), {}
    for k, p in e.groupby("group"):
        tree = cKDTree(np.c_[p.geometry.x, p.geometry.y])
        cols[f"ev_dist_{k}"] = np.minimum(tree.query(xy, workers=4)[0], CAP).astype("float32")
        cols[f"ev_count_{k}_5000"] = tree.query_ball_point(xy, 5000, return_length=True, workers=4).astype("float32")
    df = pd.DataFrame(cols, index=c.index)
    df.to_parquet(PROCESSED / "features_evidence.parquet")
    log.info("evidence: %d cells, %d features", len(df), df.shape[1])


STAGES = {"sardinia": sardinia, "tuscany": tuscany, "national": national, "evidence": evidence}


def main(argv: list[str]) -> None:
    config.setup_logging()
    if not argv or any(a not in STAGES for a in argv):
        sys.exit(f"stages: {', '.join(STAGES)}")
    for a in argv:
        log.info("stage %s", a)
        STAGES[a]()


if __name__ == "__main__":
    main(sys.argv[1:])
