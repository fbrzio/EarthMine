"""Clean raw layers into the DuckDB/GeoParquet tables, with a transformation log and quality report."""
from __future__ import annotations

import json
import logging
import os
import sys
from datetime import UTC, datetime

import duckdb
import geopandas as gpd
import pandas as pd

from earthmine import config
from earthmine.preprocessing.coords import coordinate_flags
from earthmine.preprocessing.geology import lithology_class
from earthmine.preprocessing.units import decode_censored, to_ppm

log = logging.getLogger(__name__)
PATHFINDERS = {"au": "au_ppm", "as": "ars_ppm", "sb": "sb_ppm", "ag": "ag_ppm", "cu": "cu_ppm", "w": "w_ppm",
               "bi": "bi_ppm", "te": "te_ppm", "hg": "hg_ppm", "s": "s_pct", "pb": "pb_ppm", "zn": "zn_ppm"}
EMPTY = {  # schema only: no openly downloadable source ingested yet
    "drillhole_surveys": "record_id VARCHAR, source_id VARCHAR, dataset_version VARCHAR, hole_id VARCHAR, "
                         "depth_m DOUBLE, azimuth_deg DOUBLE, dip_deg DOUBLE",
    "drillhole_assays": "record_id VARCHAR, source_id VARCHAR, dataset_version VARCHAR, hole_id VARCHAR, "
                        "from_m DOUBLE, to_m DOUBLE, element VARCHAR, value_ppm DOUBLE, "
                        "detection_limit_ppm DOUBLE, qualifier VARCHAR, method VARCHAR",
    "drillhole_lithology": "record_id VARCHAR, source_id VARCHAR, dataset_version VARCHAR, hole_id VARCHAR, "
                           "from_m DOUBLE, to_m DOUBLE, lithology VARCHAR",
    "exploration_reports": "record_id VARCHAR, source_id VARCHAR, dataset_version VARCHAR, anumber BIGINT",
    "mining_tenements": "record_id VARCHAR, source_id VARCHAR, dataset_version VARCHAR, tenement_id VARCHAR",
    "exploration_targets": "target_id VARCHAR, lon DOUBLE, lat DOUBLE, score DOUBLE",
}


class Log:
    def __init__(self):
        self.steps: list[dict] = []
        self.quality: dict[str, dict] = {}

    def step(self, table, action, before, after):
        self.steps.append(dict(table=table, action=action, rows_before=int(before), rows_after=int(after)))


def versions(area: str = "main") -> dict[str, str]:
    rows = [json.loads(x) for x in (config.METADATA / "manifest.jsonl").read_text(encoding="utf-8").splitlines()]
    return {r["dataset_id"]: r["dataset_version"] for r in rows if r.get("area", "main") == area}


def read(ds: str, area: str = "main") -> gpd.GeoDataFrame:
    g = gpd.read_file(config.area_dir(config.RAW, area) / ds / "region.geojson", engine="pyogrio")
    g.columns = [c.lower() for c in g.columns]
    return g


def finish(g, table, ds, key, L, ver, bbox=None):
    """Attach provenance, flag problems, drop only exact duplicates, record a quality summary."""
    n = len(g)
    text = [c for c in g.columns if c != "geometry" and pd.api.types.is_string_dtype(g[c])]
    g[text] = g[text].apply(lambda s: s.where(s.str.strip() != ""))  # blank strings are missing values
    g = g.drop_duplicates(subset=[c for c in g.columns if c not in ("oid", "gid", "objectid")])
    L.step(table, "drop rows identical in every attribute and geometry", n, len(g))
    g = g.reset_index(drop=True)
    g.insert(0, "record_id", table + ":" + g[key].astype(str))
    g.insert(1, "source_id", ds)
    g.insert(2, "dataset_version", ver[ds])
    q = dict(source=ds, rows=len(g), exact_duplicates_removed=n - len(g),
             duplicate_record_ids=int(g.record_id.duplicated().sum()),
             null_share={c: round(float(g[c].isna().mean()), 3) for c in g.columns if g[c].isna().any()})
    if (g.geom_type == "Point").all():
        g["lon"], g["lat"] = g.geometry.x, g.geometry.y
        g["coord_flag"] = coordinate_flags(g.lon, g.lat, bbox).values
        q["coordinate_flags"] = g.coord_flag.value_counts().to_dict()
        q["shared_coordinates"] = int(g.duplicated(["lon", "lat"], keep=False).sum())
    else:
        bad = ~g.is_valid
        g.loc[bad, "geometry"] = g.loc[bad].make_valid()
        g["geometry_repaired"] = bad
        q["geometries_repaired"] = int(bad.sum())
    L.quality[table] = q
    return g


def common_tables(area, L, ver, bbox, lab) -> dict[str, gpd.GeoDataFrame]:
    """Deposits, geochemistry, geology and structures: the tables every study area has."""
    out: dict[str, gpd.GeoDataFrame] = {}
    m = finish(read("minedex", area), "minedex", "minedex", "site_code", L, ver, bbox)
    m = m.rename(columns={"site_type_": "site_type", "site_sub_t": "site_subtype", "target_com": "target_commodity"})
    m["extract_da"] = pd.to_datetime(m.extract_da, unit="ms", errors="coerce")
    is_dep = m.site_type.isin(["Mine", "Deposit"])
    infra = m.site_subtype.isin(lab["exclude_subtypes"]) | m.site_type.isin(["Infrastructure", "Other"])
    m["record_class"] = "occurrence_or_prospect"
    m.loc[is_dep & (m.site_type == "Mine"), "record_class"] = "mine"
    m.loc[m.site_type == "Deposit", "record_class"] = "confirmed_deposit"
    m.loc[infra, "record_class"] = "infrastructure_or_surface_working"
    m["deposit_model"] = "orogenic_inferred"  # MINEDEX extract has no genetic classification
    m.loc[m.target_commodity != "GOLD", "deposit_model"] = pd.NA
    out["mineral_deposits"] = m[m.record_class.isin(["mine", "confirmed_deposit"])]
    out["mineral_occurrences"] = m[~m.record_class.isin(["mine", "confirmed_deposit"])]
    L.quality["minedex"]["record_class"] = m.record_class.value_counts().to_dict()
    L.quality["minedex"]["gold_by_class"] = m[m.target_commodity == "GOLD"].record_class.value_counts().to_dict()

    g = finish(read("gswa_geochemistry", area), "surface_geochemistry", "gswa_geochemistry", "objectid", L, ver, bbox)
    keep = ["record_id", "source_id", "dataset_version", "sampleid", "sampletype", "lithname", "reliability",
            "lon", "lat", "coord_flag", "geometry"]
    cens = {}
    clean = g[keep].copy()
    for el, col in PATHFINDERS.items():
        c = decode_censored(g[col])
        unit = col.rsplit("_", 1)[1]
        clean[f"{el}_ppm"], clean[f"{el}_dl_ppm"] = to_ppm(c.value, unit), to_ppm(c.detection_limit, unit)
        clean[f"{el}_qualifier"] = c.qualifier.values
        q = c.qualifier.fillna("not_measured").value_counts().to_dict()
        cens[el] = dict(detected=q.get("=", 0), below_detection=q.get("<", 0), not_measured=q.get("not_measured", 0))
    L.step("surface_geochemistry", "decode -9999 as not measured, other negatives as below detection", len(g), len(g))
    L.quality["surface_geochemistry"] |= dict(assays=cens, sampletype=g.sampletype.value_counts().to_dict())
    out["surface_geochemistry"] = clean

    b = finish(read("bedrock_500k", area), "geological_units", "bedrock_500k", "objectid", L, ver)
    b["lith_class"] = [lithology_class(*r) for r in b[["code", "unitname", "descriptn"]].itertuples(index=False)]
    L.quality["geological_units"]["lith_class"] = b.lith_class.value_counts().to_dict()
    out["geological_units"] = b

    f = finish(read("linear_structures_500k", area), "geological_faults", "linear_structures_500k", "oid", L, ver)
    f["structure_class"] = "fold"
    f.loc[f.feature.str.startswith("Fault"), "structure_class"] = "fault"
    f.loc[f.feature.str.contains("major"), "structure_class"] = "major_fault"
    L.quality["geological_faults"]["structure_class"] = f.structure_class.value_counts().to_dict()
    out["geological_faults"] = f
    return out


def collars(area: str, L: Log, ver: dict, bbox) -> gpd.GeoDataFrame:
    """Open-file drill collars: where holes were drilled, how deep and when. Never a model feature."""
    d = finish(read("open_file_drillholes", area), "drillhole_collars", "open_file_drillholes", "objectid", L, ver,
               bbox)
    d["maxdepth"] = pd.to_numeric(d.maxdepth, errors="coerce")
    d["depth_flag"] = "ok"
    d.loc[d.maxdepth.isna(), "depth_flag"] = "missing"
    d.loc[d.maxdepth <= 0, "depth_flag"] = "non_positive"
    d.loc[d.maxdepth > 4000, "depth_flag"] = "implausible_over_4000m"
    for c in ("period_from", "period_to"):
        d[c] = pd.to_datetime(d[c], unit="ms", errors="coerce")
    yr = d.period_from.dt.year
    L.quality["drillhole_collars"] |= dict(
        depth_flags=d.depth_flag.value_counts().to_dict(),
        repeated_collarid=int(d.collarid.duplicated().sum()),
        period_from_years={k: (None if pd.isna(v) else int(v)) for k, v in
                           yr.quantile([0, .05, .5, .95, 1]).rename(str).to_dict().items()})
    return d


def build_area(area: str) -> None:
    """Tables for an added area, kept apart from the original region."""
    L, ver = Log(), versions(area)
    out = common_tables(area, L, ver, config.areas()[area], config.load("pilot.yaml")["labels"])
    if (config.area_dir(config.RAW, area) / "open_file_drillholes" / "region.geojson").exists():
        out["drillhole_collars"] = collars(area, L, ver, config.areas()[area])
    d = config.area_dir(config.PROCESSED, area)
    d.mkdir(parents=True, exist_ok=True)
    for name, t in out.items():
        t.to_parquet(d / f"{name}.parquet")
    (config.REPORTS / f"data_quality_{area}.json").write_text(json.dumps(
        dict(quality=L.quality, transformations=L.steps), indent=1, default=str) + "\n", encoding="utf-8")


def build() -> None:
    cfg, L, ver = config.load("pilot.yaml"), Log(), versions()
    bbox, lab = cfg["region"]["bbox_wgs84"], cfg["labels"]
    out = common_tables("main", L, ver, bbox, lab)

    d = collars("main", L, ver, bbox)
    out["drillhole_collars"] = d

    out["geophysical_metadata"] = finish(read("magix_survey_areas"), "geophysical_metadata", "magix_survey_areas",
                                         "objectid", L, ver)

    config.PROCESSED.mkdir(parents=True, exist_ok=True)
    write_report(L)  # first, so a failure in the database step cannot leave a stale report
    db, tmp = config.PROCESSED / "earthmine.duckdb", config.PROCESSED / "earthmine.duckdb.tmp"
    tmp.unlink(missing_ok=True)
    with duckdb.connect(str(tmp)) as con:
        for name, t in out.items():
            p = config.PROCESSED / f"{name}.parquet"
            t.to_parquet(p)
            con.execute(f"CREATE TABLE {name} AS SELECT * FROM read_parquet('{p.as_posix()}')")
            log.info("%s: %d rows", name, len(t))
        for name, ddl in EMPTY.items():
            con.execute(f"CREATE TABLE {name} ({ddl})")
        keys = ("dataset_id", "file", "url", "bytes", "sha256", "dataset_version")
        rows = [json.loads(x) for x in (config.METADATA / "manifest.jsonl").read_text(encoding="utf-8").splitlines()]
        sat = pd.DataFrame([{k: r[k] for k in keys} for r in rows if r["dataset_id"].startswith("aster")],
                           columns=keys)
        con.execute("CREATE TABLE satellite_metadata (dataset_id VARCHAR, file VARCHAR, url VARCHAR, bytes BIGINT, "
                    "sha256 VARCHAR, dataset_version VARCHAR)")
        if len(sat):  # the raster ingest may not have run yet
            con.register("sat", sat)
            con.execute("INSERT INTO satellite_metadata SELECT * FROM sat")
    os.replace(tmp, db)  # the old database stays until the new one is complete


def write_report(L: Log) -> None:
    config.REPORTS.mkdir(parents=True, exist_ok=True)
    payload = dict(generated=datetime.now(UTC).isoformat(timespec="seconds"), quality=L.quality,
                   transformations=L.steps)
    (config.REPORTS / "data_quality.json").write_text(json.dumps(payload, indent=2, default=str) + "\n",
                                                      encoding="utf-8")
    md = ["# Data quality report", "", "Raw files are unchanged. Outliers are kept. Flags mark problems.", ""]
    for t, q in L.quality.items():
        md += [f"## {t}", ""]
        for k, v in q.items():
            if k == "assays":
                md += ["", "| Element | Detected | Below detection | Not measured |", "|---|---|---|---|"]
                md += [f"| {e} | {x['detected']} | {x['below_detection']} | {x['not_measured']} |"
                       for e, x in v.items()] + [""]
            elif k == "null_share":
                top = sorted(v.items(), key=lambda i: -i[1])[:8]
                md.append("- null_share (top 8): " + ", ".join(f"{a} {b:.1%}" for a, b in top))
            elif isinstance(v, dict):
                md.append(f"- {k}: " + ", ".join(f"{a}={b}" for a, b in v.items()))
            else:
                md.append(f"- {k}: {v}")
        md.append("")
    (config.REPORTS / "data_quality.md").write_text("\n".join(md), encoding="utf-8")


if __name__ == "__main__":
    config.setup_logging()
    for a in sys.argv[1:] or ["main"]:
        build() if a == "main" else build_area(a)
