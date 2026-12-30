"""Independent audit of the cleaned tables against the raw downloads.

It re-derives each cleaning rule from the raw file by a different route and compares with what the cleaning wrote.
Usage: check_cleaning.py [area ...]   (default: every area whose cleaned tables exist)
Writes outputs/reports/cleaning_audit.json and .md. Exit code 1 if any check fails.
"""
from __future__ import annotations

import json
import sys

import geopandas as gpd
import numpy as np
import pandas as pd

from earthmine import config
from earthmine.preprocessing.build_tables import PATHFINDERS
from earthmine.preprocessing.geology import CLASSES
from earthmine.training.labels import gold_sites

FACTOR = {"ppm": 1.0, "pct": 1e4}
CRS = config.load("pilot.yaml")["region"]["working_crs"]


class Audit:
    def __init__(self, area):
        self.area, self.rows = area, []
        self.raw, self.proc = config.area_dir(config.RAW, area), config.area_dir(config.PROCESSED, area)
        self.bbox = config.areas()[area]

    def check(self, table, name, passed, detail):
        self.rows.append(dict(area=self.area, table=table, check=name, passed=bool(passed), detail=str(detail)))

    def note(self, table, name, detail):
        self.rows.append(dict(area=self.area, table=table, check=name, passed=None, detail=str(detail)))

    def read_raw(self, ds):
        g = gpd.read_file(self.raw / ds / "region.geojson", engine="pyogrio")
        return g.rename(columns={c: c.lower() for c in g.columns})

    def inside(self, table, g, pad=0.011):
        w, s, e, n = self.bbox
        ok = g.geometry.x.between(w - pad, e + pad) & g.geometry.y.between(s - pad, n + pad)
        self.check(table, "every point lies inside the download box", ok.all(), f"{int((~ok).sum())} outside")
        same = np.allclose(g.lon, g.geometry.x) and np.allclose(g.lat, g.geometry.y)
        self.check(table, "lon/lat columns equal the geometry", same, "")

    def deposits(self):
        raw = self.read_raw("minedex")
        dep, occ = (gpd.read_parquet(self.proc / f"mineral_{k}.parquet") for k in ("deposits", "occurrences"))
        allc = pd.concat([dep, occ])
        self.check("deposits", "no raw record lost or duplicated", len(allc) == len(raw) and
                   set(allc.site_code) == set(raw.site_code) and allc.site_code.is_unique,
                   f"raw {len(raw)}, deposits {len(dep)}, occurrences {len(occ)}")
        self.inside("deposits", allc)
        # The service also publishes each site's latitude and longitude as plain numbers: a second opinion.
        m = allc.merge(raw[["site_code", "latitude", "longitude"]], on="site_code", suffixes=("", "_raw"))
        d = np.hypot((m.lon - m.longitude) * 97_000, (m.lat - m.latitude) * 111_000)
        self.check("deposits", "map position agrees with the published latitude/longitude within 30 m",
                   (d < 30).all(), f"largest gap {d.max():.1f} m, {int((d >= 30).sum())} sites over 30 m")
        lab = config.load("pilot.yaml")["labels"]
        s = gold_sites(CRS, self.area)
        bad = s.site_subtype.isin(lab["exclude_subtypes"]) | (s.target_commodity != "GOLD") | \
            ~s.site_type.isin(lab["site_types"])
        self.check("deposits", "training labels hold only gold mines and deposits, no dumps or tailings",
                   not bad.any(), f"{len(s)} label sites in {s.system.nunique()} systems, {int(bad.sum())} wrong")
        infra = raw.site_sub_t.isin(lab["exclude_subtypes"]) | raw.site_type_.isin(["Infrastructure", "Other"])
        expect = int((raw.site_type_.isin(["Mine", "Deposit"]) & ~infra).sum())
        self.check("deposits", "mine/deposit count matches a recount from the raw file", len(dep) == expect,
                   f"cleaned {len(dep)}, recount {expect}")
        self.note("deposits", "gold label sites by subtype",
                  s.site_subtype.fillna("(none)").value_counts().head(8).to_dict())
        stacked = int(s.duplicated(["lon", "lat"], keep=False).sum())
        self.note("deposits", "label sites sharing an exact position with another",
                  f"{stacked} of {len(s)} (several records of one site; they fall in one cell and one system)")

    def geochemistry(self):
        raw = self.read_raw("gswa_geochemistry")
        c = gpd.read_parquet(self.proc / "surface_geochemistry.parquet")
        self.check("geochemistry", "no raw sample lost or duplicated", len(c) == len(raw) and
                   set(c.sampleid) == set(raw.sampleid), f"raw {len(raw)}, cleaned {len(c)}")
        self.inside("geochemistry", c)
        r = raw.set_index("objectid").loc[c.record_id.str.split(":").str[1].astype(int)]
        d = np.hypot((c.lon.to_numpy() - r.dlong.to_numpy()) * 97_000, (c.lat.to_numpy() - r.dlat.to_numpy()) * 111_000)
        self.check("geochemistry", "map position agrees with the published dlat/dlong within 30 m", (d < 30).all(),
                   f"largest gap {np.nanmax(d):.1f} m")
        problems, summary = [], {}
        for el, col in PATHFINDERS.items():
            v = pd.to_numeric(r[col], errors="coerce").to_numpy()
            f = FACTOR[col.rsplit("_", 1)[1]]
            val, dl, q = (c[f"{el}_{k}"].to_numpy() for k in ("ppm", "dl_ppm", "qualifier"))
            pos, neg = v > 0, (v < 0) & (v != -9999)
            if not (np.array_equal(~np.isnan(val), pos) and np.allclose(val[pos], v[pos] * f)):
                problems.append(f"{el}: detected values differ from raw")
            if not (np.array_equal(~np.isnan(dl), neg) and np.allclose(dl[neg], -v[neg] * f)):
                problems.append(f"{el}: detection limits differ from raw")
            if (np.nan_to_num(val, nan=1.0) <= 0).any():
                problems.append(f"{el}: a zero or negative value was kept as a measurement")
            qs = pd.Series(q, dtype="object")
            if not ((qs == "=").to_numpy() == pos).all() or not ((qs == "<").to_numpy() == neg).all():
                problems.append(f"{el}: qualifier does not match the value")
            # A sentinel such as -999 or -99 that was missed would show up as a huge "detection limit".
            if neg.any() and np.nanmax(dl) > (1e4 if col.endswith("ppm") else 5e4):
                problems.append(f"{el}: detection limit of {np.nanmax(dl):g} ppm looks like an undecoded missing-code")
            if pos.any() and np.nanmax(val) > 1e6:
                problems.append(f"{el}: value above 100%")
            summary[el] = dict(detected=int(pos.sum()), below_limit=int(neg.sum()),
                               not_measured=int(len(v) - pos.sum() - neg.sum()),
                               max_ppm=None if not pos.any() else float(np.nanmax(val)))
        self.check("geochemistry", "assay decoding re-derived from raw for 12 elements (values, limits, qualifiers)",
                   not problems, "; ".join(problems) or "all equal")
        zero_au = int((c.au_ppm == 0).sum())
        self.check("geochemistry", "missing gold is never stored as zero", zero_au == 0, f"{zero_au} zeros")
        self.note("geochemistry", "assay summary", summary)

    def geology(self):
        raw = self.read_raw("bedrock_500k")
        u = gpd.read_parquet(self.proc / "geological_units.parquet")
        self.check("geology", "no map unit lost", len(u) == len(raw), f"raw {len(raw)}, cleaned {len(u)}")
        self.check("geology", "every unit has one of the 12 rock classes", u.lith_class.isin(CLASSES).all(), "")
        self.check("geology", "all shapes valid after repair", u.is_valid.all(),
                   f"{int(u.geometry_repaired.sum())} repaired")
        p = u.to_crs(CRS)
        area = p.geometry.area.groupby(p.lith_class).sum()
        self.note("geology", "share of mapped area by rock class", (area / area.sum()).round(3).sort_values(
            ascending=False).to_dict())
        # Archean rock that falls through every rule lands in "cover_other": list it so a person can judge.
        lost = p[(p.lith_class == "cover_other") & p.code.str.startswith("A") & ~p.code.str.startswith("AP_")]
        share = float(lost.geometry.area.sum() / p.geometry.area.sum())
        self.check("geology", "under 2% of the land is Archean rock left unclassified", share < 0.02,
                   f"{share:.2%}: " + "; ".join(f"{c} ({d[:50]})" for c, d in
                                                lost.drop_duplicates("code")[["code", "descriptn"]].head(6).to_numpy()))
        over = p.geometry.area.sum() / p.geometry.union_all().area
        self.check("geology", "map units do not overlap each other (under 0.1%)", over < 1.001,
                   f"{over - 1:.3%} overlap")

    def faults(self):
        raw = self.read_raw("linear_structures_500k")
        f = gpd.read_parquet(self.proc / "geological_faults.parquet")
        self.check("structures", "no structure lost", len(f) == len(raw), f"raw {len(raw)}, cleaned {len(f)}")
        is_fault = raw.feature.str.startswith("Fault") | raw.feature.str.contains("major")
        self.check("structures", "fault count matches a recount from the raw names",
                   int(f.structure_class.isin(["fault", "major_fault"]).sum()) == int(is_fault.sum()),
                   f.structure_class.value_counts().to_dict())
        self.note("structures", "raw feature names", raw.feature.value_counts().head(12).to_dict())

    def drillholes(self):
        p = self.proc / "drillhole_collars.parquet"
        if not p.exists():
            return
        d = pd.read_parquet(p, columns=["collarid", "maxdepth", "depth_flag", "lon", "lat", "period_from"])
        w, s, e, n = self.bbox
        ok = d.lon.between(w - .011, e + .011) & d.lat.between(s - .011, n + .011)
        self.check("drillholes", "every collar lies inside the download box", ok.all(), f"{int((~ok).sum())} outside")
        self.check("drillholes", "collar ids are unique", d.collarid.is_unique, f"{len(d)} collars")
        good = d.depth_flag == "ok"
        self.check("drillholes", "depths flagged ok are between 0 and 4000 m",
                   d.maxdepth[good].between(0, 4000, inclusive="right").all(), d.depth_flag.value_counts().to_dict())
        yr = d.period_from.dt.year.dropna()
        self.check("drillholes", "report years are plausible (1900 to this year)", yr.between(1900, 2027).all(),
                   f"{int(yr.min())} to {int(yr.max())}, {int(d.period_from.isna().sum())} undated")

    def run(self):
        for step in (self.deposits, self.geochemistry, self.geology, self.faults, self.drillholes):
            try:
                step()
            except FileNotFoundError as e:
                self.check(step.__name__, "files present", False, e)
        return self.rows


def main(areas):
    rows = []
    for a in areas:
        rows += Audit(a).run()
    failed = [r for r in rows if r["passed"] is False]
    (config.REPORTS / "cleaning_audit.json").write_text(json.dumps(rows, indent=1, default=str) + "\n")
    passed = sum(r["passed"] is True for r in rows)
    md = ["# Cleaning audit", "",
          "Each rule is re-derived from the raw download by a second route and compared with the cleaned table.", "",
          f"**{passed} checks passed, {len(failed)} failed** across {len(areas)} area(s).", "",
          "| Area | Table | Check | Result | Detail |", "|---|---|---|---|---|"]
    for r in rows:
        if r["passed"] is not None:
            md.append(f"| {r['area']} | {r['table']} | {r['check']} | {'pass' if r['passed'] else '**FAIL**'} | "
                      f"{r['detail'][:160]} |")
    md += ["", "## Notes for a person to judge", ""]
    md += [f"- **{r['area']} / {r['table']} / {r['check']}:** {r['detail'][:700]}" for r in rows if r["passed"] is None]
    (config.REPORTS / "cleaning_audit.md").write_text("\n".join(md) + "\n")
    for r in rows:
        mark = {True: "pass", False: "FAIL", None: "note"}[r["passed"]]
        print(f"{mark:4s} {r['area']:18s} {r['table']:13s} {r['check']}: {r['detail'][:150]}")
    return 1 if failed else 0


if __name__ == "__main__":
    todo = sys.argv[1:] or [a for a in config.areas()
                            if (config.area_dir(config.PROCESSED, a) / "mineral_deposits.parquet").exists()]
    sys.exit(main(todo))
