"""Write the Italy results in the web app's file formats: <data>/regions/italy/.

Usage: italy_app.py explain    refit each final map model exactly as train_italy.py does, check that it gives the saved
                               scores, and save what moved each score and how much the model's runs disagree
       italy_app.py            write the app files (uses the explain output where it matches the saved scores)

Run both after train_italy.py. Nothing here is tested or tuned: the area cards quote results_italy.json.

Two Sardinian models cover the same ground (gold in young volcanic rock, and veins in old basement rock), but the app
holds one score per cell. Each Sardinian cell takes the better of its two ranks and Sardinia is then ranked again, so
"the best 10% of land" stays 10% of the land. That mix has not been tested by itself, and the page says so.
"""
from __future__ import annotations

import json
import logging
import re
import sys

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from build_italy_features import ROCK100
from italy_lib import CRS, INTERIM, PROCESSED, RAW
from italy_lib import grid as national_grid

from earthmine import config
from earthmine.geospatial.grid import Grid
from earthmine.inference.targets import build_targets, next_step, to_feature_collection
from earthmine.training import models as training_models
from earthmine.training.labels import link_systems
from earthmine.validation.metrics import rank_fraction

log = logging.getLogger("italy_app")
HOME = config.DATA_DIR / "regions" / "italy"
EXPLAIN = PROCESSED / "app_explain"
PREDICTIONS = config.ROOT / "outputs" / "predictions" / "italy_prospectivity_500m.parquet"
EXPLAIN_TOP, KEEP = 0.05, 8  # share of each model's land that gets reasons, and reasons kept per cell
AREAS = {  # shown in this order; the first one is where the map opens
    "sardinia": ("Sardinia", "SAR", ("sardinia_variscan", "sardinia_epithermal")),
    "alps": ("Western Alps", "ALP", ("alps_orogenic",)),
    "tuscany": ("Southern Tuscany", "TUS", ("tuscany_antimony",)),
}
SHORT = {"sardinia_variscan": "Old rock veins", "sardinia_epithermal": "Volcanic gold"}
NOTES = {
    "sardinia": "Two AI models: veins in old rock, and gold in young volcanic rock. The map takes the better rank of "
                "the two and ranks again. That mix was not tested by itself.",
    "alps": "Gold-quartz veins around Monte Rosa.",
    "tuscany": "Old antimony mines stand in for gold here, so this is really an antimony and gold map. Those mines are "
               "not drawn as known gold, but a target next to one is called an extension.",
}
DISCLAIMER = ("Relative ranking for research. Not a probability of discovery, a resource estimate or drilling advice. "
              "Geology: Servizio Geologico d'Italia - ISPRA (CC BY 4.0). Six of the datasets used, among them the "
              "largest list of gold sites, state no licence, so this is not cleared for commercial use or sharing.")
BROAD = {  # rock class of the app -> classes of the 1:100,000 map in build_italy_features.py
    "plutonic": ["felsic_intrusive", "mafic_intrusive", "other_igneous"], "ultramafic": ["ultramafic"],
    "volcanic": ["felsic_volcanic", "mafic_volcanic", "pyroclastic"], "dyke_vein": ["dyke_vein"],
    "metamorphic": ["gneiss", "schist", "metabasite", "quartzite", "fault_rock"], "carbonate": ["carbonate", "marble"],
    "sedimentary": ["clastic", "siliceous", "evaporite", "travertine"], "cover_other": ["cover"],
}

# ---- plain names of the model's inputs -------------------------------------------------------------------------

GROUP = {"terrain": "terrain", "geo": "geology", "g100": "geology", "n500": "geology", "tect": "geology",
         "struct": "structure", "s100": "structure", "bed": "structure", "spring": "hot springs", "mag": "magnetics",
         "grav": "gravity", "reg": "geology"}
WHOLE = {
    "terrain_elevation": "Height above sea level (m)", "terrain_relief_500": "Relief inside the cell (m)",
    "terrain_relief_5000": "Relief within 5 km (m)", "terrain_roughness": "Ground roughness",
    "terrain_slope": "Slope", "terrain_slope_spread": "Variation in slope",
    "terrain_position_2000": "Height against the land within 2 km (m)",
    "terrain_position_10000": "Height against the land within 10 km (m)",
    "geo_metamorphic_grade": "Metamorphic grade (0 to 3)", "g100_age_old": "Oldest rock age (log of million years)",
    "g100_age_young": "Youngest rock age (log of million years)", "spring_dist": "Distance to a hot spring (m)",
    "spring_count_10000": "Hot springs within 10 km", "mag_anomaly": "Magnetic field (regional)",
    "mag_gradient": "Change in the magnetic field", "mag_relative_20000": "Magnetic field against its surroundings",
    "grav_bouguer": "Gravity (regional)", "grav_gradient": "Change in gravity",
    "grav_relative_20000": "Gravity against its surroundings", "bed_spread_5000": "Spread of bedding directions",
    "bed_dip_class_5000": "Steepness of bedding", "reg_schist_spread": "Spread of rock-cleavage directions",
    "reg_schist_dip": "Steepness of rock cleavage",
    "reg_sealed_carbonate_density_2500": "Amount of limestone sealed by shale within 2.5 km (regional map)",
}
MAP_NAME = {"geo": "1:1M map", "struct": "1:1M map", "g100": "1:100k map", "s100": "1:100k map", "n500": "1:500k map",
            "reg": "regional map"}
WORDS = {"fault_rock": "fault rock", "dyke_vein": "dykes and veins", "ophiolite_basin": "ocean-floor rocks",
         "nw": "north-west", "ne": "north-east", "ew": "east-west", "ns": "north-south", "contact": "a rock contact",
         "fault": "a fault", "fault_certain": "a certain fault", "active_fault": "an active fault",
         "thrust": "a thrust", "main_thrust": "a main thrust", "normal": "a normal fault",
         "strike_slip": "a strike-slip fault", "caldera": "a caldera edge",
         "tectonic_contact": "a tectonic contact", "tectonic_border": "a tectonic border",
         "low_angle": "a low-angle fault", "fold_axis": "a fold axis", "anticline": "an anticline",
         "cataclastic_zone": "a crushed-rock zone", "sealed_carbonate": "limestone sealed by shale",
         "metamorphic": "metamorphic rock", "carbonate": "limestone or marble", "volcanic": "volcanic rock",
         "felsic_intrusive": "granite-type rock", "mafic_intrusive": "gabbro-type rock",
         "clastic": "sandstone and shale",
         "mafic_ultramafic": "dark magnesium-rich rock", "felsic_volcanic": "light-coloured volcanic rock",
         "mafic_volcanic": "dark volcanic rock", "intermediate_volcanic": "andesite-type volcanic rock",
         "low_grade_metamorphic": "lightly metamorphosed rock", "high_grade_metamorphic": "strongly metamorphosed rock",
         "pyroclastic": "volcanic ash rock", "cover": "loose young ground", "hercynian": "Hercynian (old)",
         "intrusive_young": "young intrusive rock", "volcanic_tertiary": "Tertiary volcanic rock",
         "volcanic_quaternary": "Quaternary volcanic rock", "basement": "old basement rock",
         "cavernoso": "cavernous limestone (Calcare Cavernoso)", "dyke": "dykes", "granitoid": "granite-type rock",
         "high_grade": "strongly metamorphosed rock", "low_grade": "lightly metamorphosed rock",
         "grade_high": "strongly metamorphosed rock", "grade_medium": "moderately metamorphosed rock",
         "grade_low": "lightly metamorphosed rock", "intrusive": "intrusive rock",
         "ligurian_flysch": "Ligurian sandstone-shale layers", "ligurian_shale": "Ligurian shale",
         "tuscan_carbonate": "Tuscan limestone", "tuscan_shale": "Tuscan shale", "neogene": "young basin sediment",
         "mesozoic_sediment": "Mesozoic sediment", "metavolcanic": "metamorphosed volcanic rock",
         "ophiolite": "ocean-floor rocks", "permian_volcanic": "Permian volcanic rock",
         "tertiary_andesite": "Tertiary andesite", "tertiary_felsic": "Tertiary light-coloured volcanic rock",
         "tertiary_sediment": "Tertiary sediment", "tertiary_volcanic": "Tertiary volcanic rock",
         "alpine_cycle": "rocks of the Alpine cycle", "paleozoic_cycle": "rocks of the Paleozoic cycle",
         "pelagic_carbonate": "deep-sea limestone", "platform_carbonate": "shallow-sea limestone",
         "siliceous": "silica-rich rock", "ultramafic": "ultramafic rock", "other_igneous": "other igneous rock"}
STRUCTURES = ("fault", "thrust", "normal", "strike_slip", "tectonic_contact", "low_angle", "fold_axis", "anticline",
              "cataclastic_zone", "schist_")  # what the regional maps hold besides rock
DOMAINS = {  # numbered as in tectonic_domains.json
    1: "Adriatic and African foreland", 2: "basins in front of the mountain belt", 3: "plutonic rocks",
    4: "volcanic rocks", 5: "volcanic rocks of old rifting", 6: "European crust units",
    7: "African-Adriatic crust units", 8: "thinned African-Adriatic crust units", 9: "Armorican crust units",
    10: "European continental crust", 11: "Gondwana crust units", 12: "Tethys ocean-floor units"}


def group_of(name: str) -> str:
    head = name.split("_")[0]
    return "structure" if head == "reg" and any(k in name for k in STRUCTURES) else GROUP[head]


def describe(name: str) -> str:
    """A model input in plain words, with the map it was read from."""
    if name in WHOLE:
        return WHOLE[name]
    head, rest = name.split("_", 1)
    tail = f" ({MAP_NAME[head]})" if head in MAP_NAME else ""
    say = lambda k: WORDS.get(k, k.replace("_", " "))  # noqa: E731
    if head == "tect":
        return f"Share of {DOMAINS[int(rest.split('_')[1])]} (1:1M map)"
    if m := re.fullmatch(r"dist_(.+)", rest):
        return f"Distance to {say(m[1])} in m{tail}"
    if m := re.fullmatch(r"frac_(.+)", rest):
        return f"Share of {say(m[1])}{tail}"
    if m := re.fullmatch(r"cycle_(.+)", rest):
        return f"Share of {say(m[1])} rock cycle{tail}"
    if m := re.fullmatch(r"trend_(\w\w)_\d+", rest):
        return f"Faults running {say(m[1])} within 5 km{tail}"
    if m := re.fullmatch(r"(.+)_density_(\d+)", rest):
        return f"Density of {m[1].replace('_', ' ')}s within {int(m[2]) / 1000:g} km{tail}"
    if m := re.fullmatch(r"classes_(\d+)", rest):
        return f"Number of rock types within {int(m[1]) / 1000:g} km{tail}"
    return rest.replace("_", " ").capitalize() + tail


# ---- stage 1: why each score is what it is ---------------------------------------------------------------------

def reasons(model, bag, A: np.ndarray, base: np.ndarray) -> np.ndarray:
    """How much each input pushed each row's score up or down, from one bag of the model."""
    if hasattr(bag, "est"):  # a straight-line model on rescaled inputs: weight times distance from the area's average
        *steps, line = [s for _, s in bag.est.steps]
        for s in steps:
            A, base = s.transform(A), s.transform(base)
        return ((A - base.mean(0)) * line.coef_[0]).astype("float32")
    import shap
    v = shap.TreeExplainer(bag).shap_values(A, approximate=model.kind == "random_forest", check_additivity=False)
    return np.asarray(v[1] if isinstance(v, list) else (v[..., 1] if np.ndim(v) == 3 else v), "float32")


def refit(ti, df: pd.DataFrame, feats: list[str], learner: str, seed: int, old: np.ndarray):
    """The final model again, its runs, and the gap to the saved scores. Boosted trees choose slightly different cut
    points for each number of processor threads, so the number used in the saved run has to be found first."""
    plain = training_models.make
    best = None
    for threads in ((4, 3, 2, 1, 5, 6, 8, 12) if ti.LEARNERS[learner][0] == "xgboost" else (None,)):
        if threads:
            training_models.make = lambda *a, n=threads: plain(*a).set_params(n_jobs=n)
        try:
            m = ti.fit(df, feats, learner, seed)
        finally:
            training_models.make = plain
        bags = m.predict_bags(df[feats])
        gap = float(np.abs(old - bags.mean(0)).max())
        if best is None or gap < best[2]:
            best = m, bags, gap
        if gap < 1e-3:
            break
    return best


def explain() -> None:
    import train_italy as ti
    c = config.load("italy.yaml")
    v = c["validation"]
    saved = pd.read_parquet(PREDICTIONS)
    results = json.loads((config.REPORTS / "results_italy.json").read_text(encoding="utf-8"))
    cells, why = [], []
    for name, cfg in c["models"].items():
        r = results[name]
        df, _ = ti.attach(ti.cells_in(cfg["box"], v["min_land_fraction"], cfg.get("region")), name, v["system_link_m"])
        feats = ti.features_of(df, ti.SETS[r["chosen_inputs"]])
        old = saved[saved.model == name].score.reindex(df.index)
        m, bags, gap = refit(ti, df, feats, r["chosen_learner"], v["seed"], old.to_numpy())
        if not gap < 1e-3:  # also true for a missing value
            raise RuntimeError(f"{name}: the refitted model differs from the saved scores by {gap:.4f}. "
                               "Is a training run going on?")
        cells.append(pd.DataFrame({"model": name, "score": old, "bag_rank_std": np.stack(
            [rank_fraction(b, 1) for b in bags]).std(0), "coverage": df[feats].notna().mean(axis=1)}, index=df.index))
        A = m._matrix(df[feats])
        top = np.flatnonzero(rank_fraction(old.to_numpy()) <= EXPLAIN_TOP)
        some = np.random.default_rng(0).choice(len(A), min(5000, len(A)), replace=False)
        S = np.mean([reasons(m, b, A[top], A[some]) for b in m.models[:5]], axis=0)
        order = np.argsort(-np.abs(S), axis=1)[:, :KEEP]
        rows, cols = np.repeat(np.arange(len(top)), KEEP), order.ravel()
        used = np.array(feats)[cols]
        why.append(pd.DataFrame({
            "model": name, "cell": df.index.to_numpy()[top][rows], "feature": used,
            "group": [group_of(f) for f in used],
            "value": df[feats].to_numpy("float32")[top][rows, cols], "contribution": S[rows, cols]}))
        log.info("%s: %s, largest gap to the saved score %.1e, %d cells explained", name, r["chosen_learner"], gap,
                 len(top))
    EXPLAIN.mkdir(exist_ok=True)
    pd.concat(cells).rename_axis("cell").reset_index().to_parquet(EXPLAIN / "cells.parquet", index=False)
    pd.concat(why).to_parquet(EXPLAIN / "why.parquet", index=False)


# ---- stage 2: the app's files -----------------------------------------------------------------------------------

def scores() -> tuple[pd.DataFrame, pd.DataFrame | None]:
    """One row per cell with its rank inside its study area (1 = best), and the reasons where they are known."""
    p = pd.read_parquet(PREDICTIONS).reset_index()
    why = None
    if (EXPLAIN / "cells.parquet").exists():
        e = pd.read_parquet(EXPLAIN / "cells.parquet")
        q = p.merge(e, on=["model", "cell"], how="left", suffixes=("", "_seen"), validate="1:1")
        if np.allclose(q.score, q.score_seen):
            p, why = q.drop(columns="score_seen"), pd.read_parquet(EXPLAIN / "why.parquet")
        else:
            log.warning("the reasons belong to an older run and are left out: run `italy_app.py explain`")
    area_of = {m: a for a, (_, _, models) in AREAS.items() for m in models}
    if set(p.model) != set(area_of):
        raise RuntimeError(f"unexpected models: {sorted(set(p.model) ^ set(area_of))}")
    p["area"] = p.model.map(area_of)
    best = p.sort_values(["cell", "rank"], kind="stable").drop_duplicates("cell").reset_index(drop=True)
    for _, i in best.groupby("area").groups.items():
        best.loc[i, "new"] = 1 - rank_fraction(-best.loc[i, "rank"].to_numpy())
    best = best.rename(columns={"score": "raw"}).rename(columns={"new": "score"})
    if why is not None:  # a cell is explained by the model that gave it its rank
        why = why.merge(best[["cell", "model"]], on=["cell", "model"])
        why["label"] = why.feature.map({f: describe(f) for f in why.feature.unique()})
    return best, why


def app_grid(p: pd.DataFrame) -> Grid:
    """The national grid cut down to the studied land, so the map picture keeps single cells sharp."""
    g = national_grid()
    h = g.cell / 2
    x0, x1, y0, y1 = p.x.min() - h, p.x.max() + h, p.y.min() - h, p.y.max() + h
    return Grid(x0, y1, g.cell, g.fine, round((y1 - y0) / g.cell), round((x1 - x0) / g.cell), g.crs)


def raster(grid: Grid, c: pd.DataFrame, column: str, name: str) -> None:
    path = HOME / f"{name}_500m.tif"
    if column not in c or c[column].isna().all():
        path.unlink(missing_ok=True)  # a map from an earlier run must not stay beside new scores
        return
    a = np.full(grid.nrow * grid.ncol, np.nan, "float32")
    a[c.cell_id] = c[column]
    with rasterio.open(path, "w", driver="GTiff", height=grid.nrow, width=grid.ncol, count=1, dtype="float32",
                       crs=grid.crs, transform=grid.transform, nodata=np.nan, compress="deflate", tiled=True) as dst:
        dst.write(a.reshape(grid.nrow, grid.ncol), 1)


def gold() -> tuple[gpd.GeoDataFrame, gpd.GeoDataFrame]:
    """Known gold for the map, one point where registers repeat a site, and every site a model learned from."""
    s = gpd.read_parquet(PROCESSED / "gold_sites.parquet").to_crs(CRS)
    learned = s[s.model.isin([m for _, _, models in AREAS.values() for m in models])]
    s = s[(s.model != "uncertain_position") & (s.kind != "stand_in")].copy()
    order = ["gemma", "sardinia_map", "tuscany_bd_rimi", "ore_bodies_1973", "census_2006", "rimin"]
    if set(s.source) - set(order):
        raise RuntimeError(f"unknown registers: {sorted(set(s.source) - set(order))}")
    s = s.assign(order=s.source.map(order.index), system=link_systems(np.c_[s.geometry.x, s.geometry.y], 100))
    s = s.sort_values(["system", "order"], kind="stable").drop_duplicates("system").reset_index(drop=True)
    style = {"placer": "river gold", "by_product": "gold as a by-product", "unknown": "type not known"}
    return gpd.GeoDataFrame({
        "site_code": [f"IT-G{i + 1:04d}" for i in range(len(s))],
        "site_title": s.name.astype(str).str.strip().replace("", None),
        "site_subtype": s.model.map(style).fillna("bedrock gold"),
        "record_class": s.kind.str.replace("gold_", "").replace({"showing": "occurrence"}),
        "target_commodity": "GOLD"}, geometry=s.geometry).to_crs(4326), learned


def drilling() -> gpd.GeoDataFrame:
    """Drill holes of the old state exploration programme (RIMIN). Only positions are public: no depth, no results."""
    s = gpd.read_file(RAW / "italy_rimin_exploration_archive" / "sondaggi.geojson", columns=["num_conv", "num"])
    s = s[s.geometry.notna() & ~s.geometry.is_empty].to_crs(4326)
    s = s[~pd.DataFrame({"a": s.num_conv, "b": s.num, "g": s.geometry.to_wkb()}).duplicated()].reset_index(drop=True)
    return gpd.GeoDataFrame({
        "collarid": [f"{a}-{b}" for a, b in zip(s.num_conv, s.num, strict=True)],
        "holetype": "state exploration hole, results not public", "maxdepth": np.nan}, geometry=s.geometry)


def advice(area: str, kind: str, holes: int | None) -> str:
    if holes:
        return ("Old state drill holes lie within 2 km, but only their positions are public. Ask ISPRA for their "
                "records before new work.")
    if area == "tuscany" and kind == "extension":
        return "Review reports on the nearby known antimony or gold sites before new work."
    return next_step(kind, "fair", None)


def targets(grid: Grid, c: pd.DataFrame, why: pd.DataFrame | None, sites: gpd.GeoDataFrame,
            learned: gpd.GeoDataFrame, holes: gpd.GeoDataFrame) -> dict:
    """The best 2% of land in each area, ranked inside that area. "Extension" means next to a site the model learned
    from or to known gold, so the Tuscan antimony mines count for that but never as known gold. River gold does not
    count: it was washed there."""
    rock = sites[sites.site_subtype != "river gold"].to_crs(CRS)
    near = gpd.GeoDataFrame(geometry=pd.concat([rock.geometry, learned.geometry], ignore_index=True), crs=CRS)
    xy = holes.to_crs(CRS).get_coordinates().to_numpy()
    feats = []
    for a, (_, code, _) in AREAS.items():
        d = c[c.area == a]
        inside = holes.geometry.x.between(d.lon.min(), d.lon.max()) & holes.geometry.y.between(d.lat.min(), d.lat.max())
        t = build_targets(d, grid, evidence=None if why is None else why[why.cell_id.isin(d.cell_id)], gold=near,
                          drill_xy=xy if inside.any() else None)  # no holes on record is "not known", not "none"
        real = build_targets(d, grid, gold=rock).set_index("best_cell_id").reindex(t.best_cell_id)
        for k in ("known_gold_inside", "nearest_known_gold_km"):
            t[k] = real[k].to_numpy()
        t["target_id"] = [f"IT-{code}-{r:03d}" for r in t["rank"]]
        t["recommended_next_step"] = [advice(a, k, None if pd.isna(n) else int(n))
                                      for k, n in zip(t.kind, t.drillholes_within_2km, strict=True)]
        got = to_feature_collection(t)["features"]
        for f in got:
            f["properties"]["data_quality"] = None  # not measured for Italy
        feats += got
        log.info("%s: %d targets", a, len(got))
    feats.sort(key=lambda f: f["properties"]["rank"])
    return {"type": "FeatureCollection", "name": "earthmine_italy_targets", "disclaimer": DISCLAIMER, "features": feats}


def geology(boxes: dict[str, list[float]]) -> None:
    """The national 1:100,000 map inside the study areas. Shapes are simplified by 15 m, less than the map's error."""
    def cut(t: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
        hit = np.zeros(len(t), bool)
        for w, s, e, n in boxes.values():
            b = t.geometry.bounds
            hit |= ((b.minx <= e) & (b.maxx >= w) & (b.miny <= n) & (b.maxy >= s)).to_numpy()
        t = t[hit].to_crs(CRS)
        t["geometry"] = t.geometry.simplify(15)
        return t[~t.geometry.is_empty].to_crs(4326).reset_index(drop=True)
    u = cut(gpd.read_parquet(INTERIM / "geology_100k.parquet", columns=["unit_name", "lith1", "older", "geometry"]))
    fine = {name: k for k, names in ROCK100.items() for name in names}
    broad = {k: b for b, names in BROAD.items() for k in names}
    if set(ROCK100) - set(broad):
        raise RuntimeError(f"rock classes with no group: {sorted(set(ROCK100) - set(broad))}")
    gpd.GeoDataFrame({"code": u.older.replace("", None), "unitname": u.unit_name.str[:200].replace("", None),
                      "lith_class": u.lith1.map(fine).map(broad).fillna("cover_other")},
                     geometry=u.geometry).to_parquet(HOME / "geological_units.parquet")
    f = cut(gpd.read_file(RAW / "italy_geology_100k" / "faults.geojson"))
    english = {"Faglia": "fault", "Faglia presunta": "inferred fault", "Sovrascorrimento": "thrust",
               "Linea di dislocazione": "fault line", "Faglia a cinematica mista": "mixed-movement fault",
               "Linea di frattura e/o fessurazione": "fracture line", "Linea di contatto tettonico": "tectonic contact",
               "Faglia diretta": "normal fault", "Faglia inversa": "reverse fault",
               "Faglia diretta presunta": "inferred normal fault", "Sovrascorrimento presunto": "inferred thrust"}
    gpd.GeoDataFrame({"feature": f.Tipologia.map(english).fillna(f.Tipologia), "structure_class": "fault"},
                     geometry=f.geometry).to_parquet(HOME / "geological_faults.parquet")
    log.info("%d rock units, %d faults", len(u), len(f))


def unseen(results: dict, models: tuple[str, ...]) -> str:
    """How the model did in the district kept out of training, next to the simple rule, in one or two sentences."""
    said, worse = [], False
    for m in models:
        r = results[m]
        ai, rule = r["test"][f"{r['chosen_learner']} | {r['chosen_inputs']}"], r["test"]["geology rule"]
        a, b = ai["systems_in_best_10pct"], rule["systems_in_best_10pct"]
        said.append(f"{SHORT[m] + ': ' if m in SHORT else ''}AI {a} of {ai['systems']}, rule {b} of {rule['systems']}")
        worse |= a < b
    return (f" Found in a district kept out of training: {'; '.join(said)}."
            + (" The AI did worse there than the simple rule, so use this map to choose districts, not spots."
               if worse and len(models) == 1 else ""))


def region(c: pd.DataFrame, boxes: dict[str, list[float]]) -> dict:
    results = json.loads((config.REPORTS / "results_italy.json").read_text(encoding="utf-8"))
    areas = []
    for a, (name, _, models) in AREAS.items():
        bars, known = [], 0
        for m in models:
            r = results[m]
            cv = r["cross_validation"]
            known += r["labels"]["systems"]
            for label, k in (("AI model", f"{r['chosen_learner']} | {r['chosen_inputs']}"),
                             ("Geology rule", "geology rule")):
                bars.append({"label": f"{SHORT[m]}: {label}" if m in SHORT else label,
                             "top_10": round(cv[k]["capture_10"], 4),
                             "range": [round(v, 4) for v in cv[k]["capture_10_ci"]]})
        areas.append({"id": a, "name": name, "note": NOTES[a] + unseen(results, models), "bbox": boxes[a],
                      "known_systems": known, "cells": int((c.area == a).sum()), "scores": bars})
    return {
        "id": "italy", "name": "Italy", "crs": CRS, "disclaimer": DISCLAIMER, "method": "model",
        "method_name": "AI model", "register": "ISPRA, RIMIN and regional registers",
        "zone_name": "UTM", "zones": {"32": 25832, "33": 25833},
        "place": "Gold in Sardinia, the Western Alps and southern Tuscany, Italy",
        "note": "Each area has its own AI model. They are weak: a first screening, not drill targets. A rank only "
                "compares land inside one area, never between areas or countries. Land without colour was not "
                "assessed. That does not mean it has no gold.",
        "areas": areas, "rock_classes": list(BROAD),
        "layers": {"prospectivity": {
            "title": "AI model ranking", "label": "AI model rank (0 to 1)",
            "description": "Rank of each 500 m cell inside its own area. 1 is the best land, 0 the worst. It is a "
                           "ranking, not a chance of finding gold."}},
    }


def main() -> None:
    HOME.mkdir(parents=True, exist_ok=True)
    models = config.load("italy.yaml")["models"]
    boxes = {a: [f(models[m]["box"][i] for m in ms) for i, f in enumerate((min, min, max, max))]
             for a, (_, _, ms) in AREAS.items()}
    p, why = scores()
    grid = app_grid(p)
    p["cell_id"] = grid.index(p.x, p.y)
    if p.cell_id.duplicated().any() or (p.cell_id < 0).any():
        raise RuntimeError("cells repeat or leave the grid")
    keep = [k for k in ("bag_rank_std", "coverage") if k in p]
    stamp = pd.Timestamp(PREDICTIONS.stat().st_mtime, unit="s").date().isoformat()
    c = p[["cell_id", "x", "y", "lon", "lat", "score", "area", *keep]].assign(model_version=f"italy-{stamp}")
    c = c.sort_values("cell_id").reset_index(drop=True)
    c.drop(columns="area").to_parquet(HOME / "prospectivity_500m.parquet", index=False)
    if why is None:
        (HOME / "evidence_500m.parquet").unlink(missing_ok=True)
    else:
        why = why.merge(p[["cell", "cell_id"]], on="cell").sort_values("cell_id", kind="stable")
        why = why[["cell_id", "feature", "label", "group", "value", "contribution"]].reset_index(drop=True)
        why.to_parquet(HOME / "evidence_500m.parquet", index=False, row_group_size=60_000)
    for column, name in (("score", "prospectivity"), ("bag_rank_std", "uncertainty"), ("coverage", "coverage")):
        raster(grid, c, column, name)
    sites, learned = gold()
    sites.to_parquet(HOME / "mineral_deposits.parquet")
    holes = drilling()
    holes.to_parquet(HOME / "drillhole_collars.parquet")
    (HOME / "targets.geojson").write_text(
        json.dumps(targets(grid, c, why, sites, learned, holes), allow_nan=False) + "\n", encoding="utf-8")
    geology(boxes)
    (HOME / "region.json").write_text(json.dumps(region(c, boxes), indent=1, ensure_ascii=False) + "\n",
                                      encoding="utf-8")
    log.info("%d cells, %d gold sites, %d drill holes, %s", len(c), len(sites), len(holes), HOME)


if __name__ == "__main__":
    config.setup_logging()
    explain() if sys.argv[1:] == ["explain"] else main()
