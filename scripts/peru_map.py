"""One-file map of the Peru results: outputs/maps/peru_map.html. Opens in any browser, no server needed.

Shows the land ranking of the geology rule (default) and of the AI model for the three study boxes, known gold sites,
and the best-ranked spots away from known gold. Background pictures come from the internet; everything else is inside
the file. Run after peru_train.py maps.
"""
from __future__ import annotations

import base64
import io
import json
import logging

import numpy as np
import pandas as pd
from affine import Affine
from PIL import Image
from pyproj import Transformer
from rasterio.warp import Resampling, calculate_default_transform, reproject
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

from earthmine import config
from earthmine.geospatial.grid import Grid, to_lonlat

log = logging.getLogger("peru_map")
CFG = config.load("peru.yaml")
S = CFG["study"]
LIB = config.DATA_DIR / "frontend_deps" / "node_modules" / "maplibre-gl" / "dist"
AREAS = {
    "test_ocona": ("Ocoña", "test", "Test district. No model or rule was adjusted on it."),
    "pilot": ("Nazca-Chala", "cv", "Pilot area. The model was trained here; its ranks are cross-validated."),
    "far_pataz": ("Pataz", "transfer", "A different kind of gold district, 860 km away."),
}
WHY = {"dist_pluton": 40, "dist_pluton_contact": 40, "dist_fault": 40, "dist_regional_fault": 40,
       "frac_young_cover": 1 / 250, "slope": 0.25}  # value stored in one unit of a 0-250 byte; 255 = no value
NONE = 65535
SPOTS, SPOT_SHARE, SPOT_CELLS, SPOT_AWAY_M = 10, 0.02, 4, 2000


def png(channels: list[np.ndarray]) -> str:
    buf = io.BytesIO()
    Image.fromarray(np.dstack(channels).astype("uint8"), "RGB").save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def spots(g: Grid, d: pd.DataFrame, sites: pd.DataFrame) -> list[dict]:
    """Patches of the rule's best 2% of land that lie more than 2 km from every known gold site."""
    top = np.zeros(g.nrow * g.ncol, bool)
    far = cKDTree(sites[["x", "y"]].to_numpy()).query(d[["x", "y"]].to_numpy())[0] > SPOT_AWAY_M
    top[d.cell_id[(d.rule_rank <= SPOT_SHARE) & far]] = True
    lab, n = ndi.label(top.reshape(g.nrow, g.ncol), np.ones((3, 3)))
    d = d.assign(patch=lab.ravel()[d.cell_id], far=far)
    p = d[d.patch > 0].groupby("patch").agg(
        cells=("x", "size"), x=("x", "mean"), y=("y", "mean"), rule=("rule_rank", "mean"), model=("model_rank", "mean"),
        pluton=("dist_pluton", "mean"), contact=("dist_pluton_contact", "mean"), fault=("dist_fault", "mean"))
    p = p[p.cells >= SPOT_CELLS].sort_values("rule").head(SPOTS)
    out = []
    for r in p.itertuples():
        own = d[d.patch == r.Index]  # mark a cell of the patch itself, since a curved patch may not hold its centre
        c = own.loc[((own.x - r.x) ** 2 + (own.y - r.y) ** 2).idxmin()]
        lon, lat = to_lonlat(c.x, c.y, g.crs)
        near = np.sqrt(((sites[["x", "y"]].to_numpy() - [c.x, c.y]) ** 2).sum(1)).min()
        out.append(dict(lon=round(lon, 5), lat=round(lat, 5), km2=round(r.cells * 0.25, 1), rule=round(r.rule, 4),
                        model=round(r.model, 3), pluton=round(r.pluton), contact=round(r.contact), fault=round(r.fault),
                        gold_km=round(near / 1000, 1)))
    return out


def area(key: str, ranks: pd.DataFrame) -> dict:
    name, stage, note = AREAS[key]
    w, s, e, n = CFG["boxes"][key]
    p = CFG["box_pad_deg"]
    g = Grid.from_bbox((w - p, s - p, e + p, n + p), S["working_crs"], S["cell_m"], S["fine_m"])
    f = pd.read_parquet(config.PROCESSED / "peru" / key / "features_500.parquet", columns=["cell_id", "x", "y", *WHY])
    d = f.merge(ranks[ranks.area == key][["cell_id", "rule_rank", "model_rank"]], on="cell_id", validate="1:1")
    if len(d) != len(f):
        raise RuntimeError(f"{key}: the ranks and the features cover different cells")
    t, width, height = calculate_default_transform(g.crs, "EPSG:3857", g.ncol, g.nrow, left=g.x0, top=g.y1,
                                                   right=g.x0 + g.ncol * g.cell, bottom=g.y1 - g.nrow * g.cell)

    def merc(values: np.ndarray, none: int, dtype: str) -> np.ndarray:
        a = np.full(g.nrow * g.ncol, none, dtype)
        a[d.cell_id] = np.where(np.isfinite(values), values, none).astype(dtype)
        out = np.full((height, width), none, dtype)
        reproject(a.reshape(g.nrow, g.ncol), out, src_transform=Affine(g.cell, 0, g.x0, 0, -g.cell, g.y1),
                  src_crs=g.crs, src_nodata=none, dst_transform=t, dst_crs="EPSG:3857", dst_nodata=none,
                  resampling=Resampling.nearest)
        return out

    rank = {}
    for k in ("rule", "model"):
        v = merc((d[f"{k}_rank"] * 65000).round().to_numpy(), NONE, "uint16")
        rank[k] = png([v >> 8, v & 255, np.zeros_like(v)])
    b = [merc((d[c] / u).round().clip(0, 250).to_numpy(), 255, "uint8") for c, u in WHY.items()]
    ll = Transformer.from_crs(3857, 4326, always_xy=True).transform
    x1, y0 = t.c + width * t.a, t.f + height * t.e
    (west, north), (east, south) = ll(t.c, t.f), ll(x1, y0)

    sites = pd.read_parquet(config.PROCESSED / "peru" / key / "gold_sites.parquet")
    lon, lat = to_lonlat(sites.x.to_numpy(), sites.y.to_numpy(), g.crs)
    look = d.set_index("cell_id")
    gold = []
    for r, x, y in zip(sites.itertuples(), lon, lat, strict=True):
        if r.cell_id in look.index:
            c = look.loc[r.cell_id]
            gold.append(dict(lon=round(float(x), 5), lat=round(float(y), 5),
                             name=str(r.site or "").strip() or "No name", target=bool(r.primary),
                             rule=round(float(c.rule_rank), 4),
                             model=round(float(c.model_rank), 4)))
    res = json.loads((config.REPORTS / f"results_peru_{stage}.json").read_text(encoding="utf-8"))
    table = res["cv"] if stage == "cv" else res["scores"]
    model = next(k for k in table if k.endswith("|greenfield") and k.startswith("logistic")) if stage != "cv" else (
        res["chosen_model"] + "|greenfield")
    score = {k: dict(top=table[v]["capture_10"], ci=table[v]["capture_10_ci"])
             for k, v in (("rule", "geological_rule"), ("model", model))}
    log.info("%s: %d by %d pixels, %d gold sites", key, width, height, len(gold))
    return dict(key=key, name=name, note=note, box=[w, s, e, n], bounds=[west, south, east, north],
                size=[width, height], rank=rank, why=[png(b[:3]), png(b[3:])],
                units=list(WHY.values()), gold=gold, systems=res["systems"],
                score=score, spots=spots(g, d, sites))


def main() -> None:
    config.setup_logging()
    ranks = pd.read_parquet(config.ROOT / "outputs" / "predictions" / "peru_prospectivity_500m.parquet")
    data = json.dumps([area(k, ranks) for k in AREAS], ensure_ascii=False).replace("</", "<\\/")
    page = (config.ROOT / "scripts" / "peru_map_template.html").read_text(encoding="utf-8")

    def b64(name: str) -> str:
        return base64.b64encode((LIB / name).read_bytes()).decode()

    for mark, text in (("/*MAPLIBRE_CSS*/", (LIB / "maplibre-gl.css").read_text(encoding="utf-8")),
                       ("__DATA__", data), ("__MAIN__", b64("maplibre-gl.mjs")),
                       ("__WORKER__", b64("maplibre-gl-worker.mjs"))):
        if page.count(mark) != 1:
            raise RuntimeError(f"the template must hold {mark} once")
        page = page.replace(mark, text)
    dest = config.MAPS / "peru_map.html"
    dest.write_text(page, encoding="utf-8")
    log.info("%s, %.1f MB", dest, dest.stat().st_size / 1e6)


if __name__ == "__main__":
    main()
