"""Gold labels for Italy from the open registers, each row tagged with the model it belongs to.

Sources: ISPRA GeMMA mine sites 1870-2023, the ISPRA 2006 census of abandoned mines, the ISPRA 1973 ore-body
map, the ISPRA metallogenic map of Sardinia, the Tuscany mineral-resources database (BD_RIMI), and the archive
of the state exploration programme (RIMIN / GEOMITAL, 1982-2005; no licence stated on the service).
Writes <data>/processed/italy/gold_sites.parquet and outputs/reports/italy_labels.json.

Rows are register entries, not ore bodies: the training script merges rows closer than 1 km into one system.
"""
from __future__ import annotations

import json
import logging

import geopandas as gpd
import pandas as pd
from italy_lib import PROCESSED, RAW

from earthmine import config

log = logging.getLogger("build_italy_labels")
ALPS = {"VERBANO-CUSIO-OSSOLA", "VERCELLI", "AOSTA"}  # Monte Rosa district and its south side
YOUNG = ("miocene", "oligocene", "terziario")  # host ages of the epithermal group in the Sardinia map


def has(text: pd.Series, words: str) -> pd.Series:
    return text.fillna("").str.upper().str.contains(words)


def rows(g: gpd.GeoDataFrame, source: str, name: str, model, kind, note: str = "") -> gpd.GeoDataFrame:
    out = gpd.GeoDataFrame({"source": source, "name": g[name].astype(str).str.replace("\n", " ").str.strip(),
                            "model": model, "kind": kind, "note": note}, geometry=g.geometry.values, crs=g.crs)
    return out.to_crs(4326)


def register_model(province: pd.Series, region: pd.Series, deposit: pd.Series) -> pd.Series:
    """Which model a gold row of the national registers belongs to."""
    p, r = province.fillna("").str.upper(), region.fillna("").str.upper()
    m = pd.Series("by_product", index=p.index)  # gold named among the minerals of a copper, iron or zinc mine
    m[p.isin(ALPS)] = "alps_orogenic"
    m[p.eq("ALESSANDRIA")] = "voltri"
    m[r.eq("SARDEGNA")] = "sardinia_epithermal"
    m[deposit.fillna("").str.lower().eq("sedimentario")] = "placer"
    return m


def gemma() -> gpd.GeoDataFrame:
    g = gpd.read_file(RAW / "italy_gemma_mine_sites" / "siti_minerari.geojson")
    au = g[has(g.minerali_estratti, "ORO|AURIF")]
    out = [rows(au, "gemma", "nome", register_model(au.provincia, au.regione, au.tipo_giac).values, "gold_mine")]
    sb = g[has(g.minerali_estratti, "ANTIMON|STIBIN") & has(g.regione, "TOSCANA|LAZIO")]
    out.append(rows(sb, "gemma", "nome", "tuscany_antimony", "stand_in", "antimony mine"))
    return pd.concat(out)


def census_2006() -> gpd.GeoDataFrame:
    d = gpd.read_file(RAW / "italy_abandoned_mines_2006" / "siti_minerari_dismessi.geojson")
    au = d[has(d.Minerali, "ORO|AURIF")]
    blank = pd.Series("", index=au.index)  # this census has no deposit-class field that marks placers
    out = [rows(au, "census_2006", "Nome", register_model(au.Provincia, au.Regione, blank).values, "gold_mine")]
    sb = d[has(d.Minerali, "ANTIMON|STIBIN") & has(d.Regione, "TOSCANA|LAZIO")]
    out.append(rows(sb, "census_2006", "Nome", "tuscany_antimony", "stand_in", "antimony mine"))
    return pd.concat(out)


def ore_bodies_1973() -> gpd.GeoDataFrame:
    c = gpd.read_file(RAW / "italy_ore_bodies_1973" / "corpi_minerari_1973.geojson")
    au = c[c[["compon1", "compon2", "compon3"]].apply(lambda r: any(str(v).strip().upper() == "AU" for v in r),
                                                     axis=1)]
    model = au.regione.str.upper().map(lambda r: "alps_orogenic" if r in ("PIEMONTE", "VALLE D'AOSTA") else
                                       "sardinia_epithermal" if r == "SARDEGNA" else "by_product")
    return rows(au, "ore_bodies_1973", "nome", model.values, "gold_mine")


def sardinia() -> gpd.GeoDataFrame:
    s = gpd.read_file(RAW / "italy_sardinia_metallogenic" / "mappa_metallogenica.geojson")
    mats = [f"mat_{i}" for i in range(1, 11)]
    au = s[s[mats].apply(lambda r: any(str(v).strip().upper() == "AU" for v in r), axis=1)]
    age = au.eta_inc_1.fillna("").str.lower()
    model = age.map(lambda a: "sardinia_epithermal" if any(w in a for w in YOUNG) else
                    "unknown" if a.strip() in ("", "-") else "sardinia_variscan")
    kind = au.status_1.fillna("").str.lower().map(lambda t: "gold_deposit" if "deposito" in t else "gold_showing")
    first = au.mat_1.fillna("").str.strip().str.upper().isin(["AU", "TE"])
    note = first.map({True: "gold is the main metal", False: "gold is a secondary metal"})
    out = rows(au, "sardinia_map", "nome", model.values, kind.values)
    out["note"] = note.values
    return out


def tuscany() -> gpd.GeoDataFrame:
    """Mine sites of the regional database whose element list has antimony or gold."""
    z = f"zip://{RAW / 'italy_tuscany_mineral_resources' / 'BD_RIMI.zip'}!BD_RIMI/SHP/"
    sites = gpd.read_file(z + "siti_minerari.shp")
    desc = gpd.read_file(z + "Descrizione_Siti_Minerari.dbf", ignore_geometry=True)
    el = desc.set_index("codice").elementi_m.fillna("").str.replace(" ", "")
    tags = sites.codice.map(el).fillna("").map(lambda t: set(t.replace(";", ",").replace("-", ",").split(",")))
    pick = sites[tags.map(lambda t: bool(t & {"Sb", "Au"}))].copy()
    gold = tags[pick.index].map(lambda t: "Au" in t)
    out = rows(pick, "tuscany_bd_rimi", "localita", "tuscany_antimony",
               gold.map({True: "gold_showing", False: "stand_in"}).values)
    out["note"] = gold.map({True: "gold in the element list", False: "antimony mine"}).values
    return out


def rimin() -> gpd.GeoDataFrame:
    """Gold occurrences of the state exploration archive. An occurrence counts as gold when a gold mineral is
    named (ORO, PIRITE Au, ...) or when its main element is code 134, which the archive uses for gold (the code
    table is not published; 399 of the 418 occurrences that name a gold mineral carry it).
    River gold, other deposit styles and rows whose position is marked uncertain are tagged and kept apart.
    The model is set by where the point lies, because the archive only has old province codes."""
    d = RAW / "italy_rimin_exploration_archive"
    pts = gpd.read_file(d / "geomital.geojson")[["codice", "geometry"]]
    t = pd.read_csv(d / "tab_geomital.csv").drop_duplicates("id").set_index("id")
    miner = pd.read_csv(d / "tab_geomital_miner.csv")
    main = pd.read_csv(d / "tab_geomital_elupr.csv")
    named = set(miner.id[miner.miner.fillna("").str.upper().str.contains(r"\bORO\b|\bAU\b|AURIF", regex=True)])
    ids = named | set(main.id[main.elupr == 134])
    g = pts[pts.codice.isin(ids)].drop_duplicates("codice").join(t, on="codice")
    style = g.tipologia.fillna("").str.upper()
    note = g.note.fillna("").str.upper()
    boxes = {k: v["box"] for k, v in config.load("italy.yaml")["models"].items() if k != "sardinia_variscan"}
    boxes |= {k: v["box"] for k, v in config.load("italy.yaml")["checks"].items()}

    def where(pt) -> str:
        return next((k for k, (w, s, e, n) in boxes.items() if w <= pt.x <= e and s <= pt.y <= n), "other_bedrock")

    model = g.geometry.map(where)
    model[style.str.contains("STRATABOUND|KIESLAGER|SKARN")] = "by_product"
    model[style.str.contains("PLACER") | note.str.contains("ALLUVION")] = "placer"
    model[note.str.contains("INCERT")] = "uncertain_position"
    kind = g.classec.map({1.0: "gold_mine"}).fillna("gold_showing")
    out = rows(g, "rimin", "deno", model.values, kind.values)
    out["note"] = g.codice.map(lambda i: "gold mineral named" if i in named else "gold as main element code").values
    return out


def main() -> None:
    config.setup_logging()
    s = pd.concat([gemma(), census_2006(), ore_bodies_1973(), sardinia(), tuscany(), rimin()], ignore_index=True)
    s = s[~s.geometry.is_empty & s.geometry.notna()].reset_index(drop=True)
    s["lon"], s["lat"] = s.geometry.x, s.geometry.y
    PROCESSED.mkdir(parents=True, exist_ok=True)
    s.to_parquet(PROCESSED / "gold_sites.parquet")
    table = s.groupby(["model", "source", "kind"]).size().rename("rows").reset_index()
    log.info("\n%s", table.to_string(index=False))
    config.REPORTS.mkdir(parents=True, exist_ok=True)
    (config.REPORTS / "italy_labels.json").write_text(json.dumps(dict(
        rows=len(s), by_model=s.model.value_counts().to_dict(), table=table.to_dict("records")), indent=1))


if __name__ == "__main__":
    main()
