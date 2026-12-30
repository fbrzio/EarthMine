"""PDF exports drawn with matplotlib: a summary report and a one-page sheet for each target.

AI targets and known deposits are always drawn with different symbols and named apart in the legend.
"""
from __future__ import annotations

import io
import math
import textwrap
import threading
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

import matplotlib
import numpy as np
from fastapi import HTTPException
from matplotlib import patheffects
from matplotlib.axes import Axes
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.collections import PolyCollection
from matplotlib.colors import Normalize
from matplotlib.figure import Figure
from matplotlib.lines import Line2D

from earthmine.api import layers
from earthmine.api.regions import Region
from earthmine.api.store import CELL_M, NAME, Bbox, Store, Targets, commodity_mask

matplotlib.use("Agg")  # draw to files only; no window is ever opened
_LOCK = threading.Lock()  # matplotlib's text caches are not safe to share between request threads

A4, A4_WIDE = (8.27, 11.69), (11.69, 8.27)
RED = "#e8002d"
HALO = [patheffects.withStroke(linewidth=1.8, foreground="white")]
GOLD_KEY = Line2D([], [], ls="none", marker="^", mfc="white", mec="black", mew=0.5, ms=5,
                  label="Known gold mine or deposit (public record)")
DRILL_KEY = Line2D([], [], ls="none", marker=".", color="#222222", ms=4, label="Existing drillhole (public record)")
SCORE_LABEL = "Prospectivity rank (1 = most prospective land)"


def _target_key(region: Region) -> Line2D:
    return Line2D([], [], color=RED, lw=1.2, marker="o", mfc="none", mec=RED, ms=5,
                  label=f"{region.target_word} ({region.output_word}), numbered by rank")


def _optional(fn: Callable[[], Any]) -> Any:
    """Extra map layers are drawn when their file exists and skipped when it does not."""
    try:
        return fn()
    except HTTPException:
        return None


def _fmt(v: Any, digits: int = 2) -> str:
    if v is None or v == "":
        return "-"
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, int):
        return f"{v:,}"
    if isinstance(v, float):
        return f"{v:,.{digits}f}"
    return str(v)


def _share(v: Any) -> str:
    return f"{v:.0%}" if isinstance(v, (int, float)) and not isinstance(v, bool) else "-"


def _rings(geom: dict | None) -> list[np.ndarray]:
    kind, c = (geom or {}).get("type"), (geom or {}).get("coordinates") or []
    polys = [c] if kind == "Polygon" else c if kind == "MultiPolygon" else []
    return [np.asarray(r, dtype=float)[:, :2] for p in polys for r in p if len(r) >= 2]


def _rank_text(region: Region, p: dict, feats: list[dict]) -> str:
    """"Rank 3 of 88 in Ocona" where areas are ranked apart, otherwise the rank among all targets."""
    rank, area = _fmt(p.get("rank")), region.area_at(p.get("lon"), p.get("lat"))
    if area is None:
        return f"Rank {rank} of {len(feats):,}"
    peers = sum(region.area_at(f["properties"].get("lon"), f["properties"].get("lat")) is area for f in feats)
    return f"Rank {rank} of {peers:,} in {area['name']}"


def _stamp() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")


def _gold(store: Store, view: Bbox | None) -> tuple[np.ndarray, np.ndarray] | None:
    t = _optional(lambda: store.points("deposits"))
    if t is None:
        return None
    try:
        m = t.mask(view) & commodity_mask(t, "GOLD")
    except HTTPException:
        return None
    return t.lon[m], t.lat[m]


def _frame(ax: Axes, view: Bbox) -> None:
    w, s, e, n = view
    ax.set_xlim(w, e)
    ax.set_ylim(s, n)
    ax.set_aspect(1 / max(0.2, math.cos(math.radians((s + n) / 2))))  # one km looks the same both ways
    ax.set_facecolor("#ececec")
    ax.tick_params(labelsize=6.5)
    ax.set_xlabel("Longitude", fontsize=7)
    ax.set_ylabel("Latitude", fontsize=7)


def _draw_targets(ax: Axes, feats: list[dict], lw: float, numbers: bool) -> None:
    for f in feats:
        p = f["properties"]
        for ring in _rings(f.get("geometry")):
            ax.plot(ring[:, 0], ring[:, 1], color=RED, lw=lw, zorder=5)
        if numbers and isinstance(p.get("lon"), (int, float)) and isinstance(p.get("lat"), (int, float)):
            ax.plot([p["lon"]], [p["lat"]], ls="none", marker="o", ms=5, mfc="none", mec=RED, mew=1, zorder=6)
            ax.annotate(str(p.get("rank", "")), (p["lon"], p["lat"]), xytext=(4, 4), textcoords="offset points",
                        fontsize=6.5, weight="bold", color=RED, path_effects=HALO, zorder=7, annotation_clip=True)


def _draw_gold(ax: Axes, gold: tuple[np.ndarray, np.ndarray] | None, ms: float) -> None:
    if gold is not None and len(gold[0]):
        ax.plot(gold[0], gold[1], ls="none", marker="^", ms=ms, mfc="white", mec="black", mew=min(0.4, ms / 6),
                zorder=4)


def _effect(c: Any) -> str:
    if not isinstance(c, (int, float)) or isinstance(c, bool):
        return "-"
    if abs(c) < 0.0005:
        return "no real effect (0.000)"
    return f"{'raises' if c > 0 else 'lowers'} it ({c:+.3f})"


def _disclaimer(fig: Figure, y: float, text: str) -> None:
    fig.text(0.07, y, textwrap.fill(text, 100), fontsize=9, weight="bold", color="#7a1010", va="top",
             bbox=dict(boxstyle="round,pad=0.5", fc="#fff3f1", ec="#7a1010", lw=0.8))


def _style(tbl: Any, size: float, header: bool, row_scale: float, header_scale: float = 1.0) -> None:
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(size)
    tbl.scale(1, row_scale)
    for (r, _), cell in tbl.get_celld().items():
        cell.set_linewidth(0.3)
        cell.PAD = 0.03  # the default indent grows with the column width and looks odd in wide columns
        if header and r == 0:
            cell.set_facecolor("#e6e6e6")
            cell.set_text_props(weight="bold")
            cell.set_height(cell.get_height() * header_scale)


def _overview_view(store: Store, t: Targets) -> Bbox | None:
    cells = _optional(store.cells)
    if cells is not None and cells.bbox:
        w, s, e, n = cells.bbox
    else:
        boxes = [b for b in t.boxes if b is not None]
        if not boxes:
            return None
        w, s = min(b[0] for b in boxes), min(b[1] for b in boxes)
        e, n = max(b[2] for b in boxes), max(b[3] for b in boxes)
    px, py_ = max(0.02, 0.03 * (e - w)), max(0.02, 0.03 * (n - s))
    return w - px, s - py_, e + px, n + py_


def _overview_page(store: Store, t: Targets, top: int) -> Figure:
    fig = Figure(figsize=A4, dpi=150)
    cells = _optional(store.cells)
    view = _overview_view(store, t)
    gold = _gold(store, view)
    version = t.model_version or (cells.model_version if cells is not None else None) or "not recorded"
    fig.text(0.07, 0.955, f"{NAME}: gold prospectivity summary", fontsize=17, weight="bold")
    fig.text(0.07, 0.934, store.region.place, fontsize=10, color="#444444")
    _disclaimer(fig, 0.905, store.region.disclaimer)
    n_cells = f"{len(cells.df):,} (each {CELL_M} m across)" if cells is not None else "not available"
    n_gold = f"{len(gold[0]):,}" if gold is not None else "not available"
    facts = [f"Model version: {version}", f"Report made: {_stamp()}", f"Cells scored: {n_cells}",
             f"Targets: {len(t.features):,}", f"Known gold mines and deposits on the map: {n_gold}"]
    fig.text(0.07, 0.855, "\n".join(facts), fontsize=9, va="top", linespacing=1.5)
    if view is None:
        fig.text(0.07, 0.6, "No map can be drawn: there are no scored cells and no targets with a position.",
                 fontsize=10)
        return fig
    ax = fig.add_axes((0.1, 0.16, 0.8, 0.57))
    ax.set_anchor("N")  # keep the map right under the text when it is wider than it is tall
    im = None
    if store.exists("prospectivity"):
        try:
            img, (w, s, e, n) = store.memo("overview_lonlat", ["prospectivity"],
                                           lambda: layers.warp(store.path("prospectivity"), "EPSG:4326", 1400))
            im = ax.imshow(img, extent=(w, e, s, n), cmap="viridis", vmin=0, vmax=1, interpolation="nearest", zorder=1)
        except Exception:  # a broken raster only costs the background
            im = None
    if im is None and cells is not None:
        im = ax.scatter(cells.lon, cells.lat, c=cells.score, s=0.5, marker="s", linewidths=0, cmap="viridis",
                        vmin=0, vmax=1, rasterized=True, zorder=1)
    _frame(ax, view)
    n_sites = len(gold[0]) if gold is not None else 0
    _draw_gold(ax, gold, 2.6 if n_sites < 500 else 1.8 if n_sites < 3000 else 1.3)  # smaller when crowded
    _draw_targets(ax, t.features[top:], 0.6, numbers=False)
    _draw_targets(ax, t.features[:top], 0.9, numbers=True)
    if im is not None:
        bar = fig.colorbar(im, cax=fig.add_axes((0.25, 0.105, 0.5, 0.012)), orientation="horizontal")
        bar.set_label(SCORE_LABEL, fontsize=7.5)
        bar.ax.tick_params(labelsize=6.5)
    keys = [_target_key(store.region)] + ([GOLD_KEY] if gold is not None else [])
    fig.legend(handles=keys, loc="lower left", bbox_to_anchor=(0.07, 0.035), fontsize=7.5, frameon=False, ncol=2)
    note = (f"Colours show the rank of each {CELL_M} m cell. Red outlines are {store.region.target_word}s; the top "
            f"{top} carry their "
            "rank number. Triangles are known gold mines and deposits from public records. They are shown for "
            "context and are not a prediction.")
    fig.text(0.07, 0.03, textwrap.fill(note, 125), fontsize=7, color="#333333", va="top")
    return fig


TABLE_COLUMNS = (("Rank", "rank", 0), ("Target", "target_id", 0), ("Kind", "kind", 0), ("Top\nscore", "score_max", 3),
                 ("Mean\nscore", "score_mean", 3), ("Area\n(km2)", "area_km2", 2), ("Uncertainty", "uncertainty", 3),
                 ("Data\nquality", "data_quality", 0), ("Known gold\ninside", "known_gold_inside", 0),
                 ("Nearest known\ngold (km)", "nearest_known_gold_km", 1),
                 ("Drillholes\nwithin 2 km", "drillholes_within_2km", 0), ("Lon", "lon", 4), ("Lat", "lat", 4))


def _table_page(t: Targets, top: int, region: Region) -> Figure:
    fig = Figure(figsize=A4_WIDE, dpi=150)
    shown = t.features[:top]
    fig.text(0.04, 0.94, f"Top {len(shown)} of {len(t.features):,} {region.target_word}s, best rank first", fontsize=13,
             weight="bold")
    if not shown:
        fig.text(0.04, 0.85, "The targets file holds no targets.", fontsize=10)
    else:
        ax = fig.add_axes((0.04, 0.17, 0.92, 0.74))
        ax.axis("off")
        rows = [[_fmt(f["properties"].get(key), d) for _, key, d in TABLE_COLUMNS] for f in shown]
        widths = [0.045, 0.085, 0.08, 0.07, 0.075, 0.075, 0.08, 0.08, 0.085, 0.105, 0.1, 0.06, 0.06]
        tbl = ax.table(cellText=rows, colLabels=[c[0] for c in TABLE_COLUMNS], colWidths=widths, loc="upper center",
                       cellLoc="center")
        _style(tbl, 7, header=True, row_scale=1.15, header_scale=1.9)
    notes = (f"Top score and mean score are ranks from 0 to 1 against {region.compared_with} (1 = most prospective). "
             + ("Each study area has its own rank 1. " if len(region.areas) > 1 else "") +
             "Uncertainty is how much repeated model runs disagree about the rank (0 to 0.5, lower is steadier). "
             "Known gold inside, nearest known gold and drillholes come from public records and are listed for "
             "context. Lon and lat mark the best cell of each target (WGS84).")
    fig.text(0.04, 0.125, textwrap.fill(notes, 190), fontsize=7.5, va="top", color="#333333")
    fig.text(0.04, 0.065, textwrap.fill(region.disclaimer, 150), fontsize=8.5, weight="bold", color="#7a1010", va="top")
    return fig


def summary_pdf(store: Store, top: int = 25) -> bytes:
    """Title, disclaimer, model version, overview map and the table of the best targets."""
    t = store.targets()
    with _LOCK:
        buf = io.BytesIO()
        meta = {"Title": f"{NAME} summary report", "Author": NAME, "Subject": store.region.disclaimer}
        with PdfPages(buf, metadata=meta) as pdf:
            pdf.savefig(_overview_page(store, t, top))
            pdf.savefig(_table_page(t, top, store.region))
        return buf.getvalue()


def _target_view(box: Bbox, shape: float) -> Bbox:
    """The target with room around it, widened so the map fills a box that is `shape` times wider than tall."""
    w, s, e, n = box
    cx, cy = (w + e) / 2, (s + n) / 2
    k = max(0.2, math.cos(math.radians(cy)))
    half_w, half_h = max(0.8 * (e - w), 0.02 / k), max(0.8 * (n - s), 0.02)
    if half_w * k / half_h < shape:
        half_w = shape * half_h / k
    else:
        half_h = half_w * k / shape
    return cx - half_w, cy - half_h, cx + half_w, cy + half_h


def _draw_cells(ax: Axes, store: Store, view: Bbox) -> Any:
    cells = _optional(store.cells)
    if cells is None:
        return None
    rows = np.flatnonzero(cells.mask(view))
    if not len(rows):
        return None
    if len(rows) > 60_000:  # far too many squares to draw one by one
        return ax.scatter(cells.lon[rows], cells.lat[rows], c=cells.score[rows], s=1, marker="s", linewidths=0,
                          cmap="viridis", vmin=0, vmax=1, rasterized=True, zorder=1)
    x, y = cells.xy(rows)
    h = CELL_M / 2
    cx, cy = x[:, None] + np.array([-h, h, h, -h]), y[:, None] + np.array([-h, -h, h, h])
    lon, lat = store.to_wgs.transform(cx, cy)
    squares = PolyCollection(np.stack([lon, lat], axis=-1), array=cells.score[rows], cmap="viridis",
                             norm=Normalize(0, 1), edgecolors="face", linewidths=0.2, zorder=1)
    ax.add_collection(squares)
    return squares


def _target_page(store: Store, feature: dict, feats: list[dict]) -> Figure:
    p = feature["properties"]
    fig = Figure(figsize=A4, dpi=150)
    fig.text(0.07, 0.95, f"Target {p.get('target_id', '')}", fontsize=18, weight="bold")
    fig.text(0.93, 0.955, f"{NAME} target sheet", fontsize=9, color="#444444", ha="right")
    fig.text(0.07, 0.927, f"{_rank_text(store.region, p, feats)}    Kind: {_fmt(p.get('kind'))}", fontsize=10.5,
             color="#333333")

    box = (p["lon"], p["lat"], p["lon"], p["lat"]) if all(isinstance(p.get(k), (int, float)) for k in ("lon", "lat")) \
        else None
    b = p.get("bbox")
    if isinstance(b, list) and len(b) == 4 and all(isinstance(v, (int, float)) for v in b):
        box = (b[0], b[1], b[2], b[3])
    spot = (0.09, 0.6, 0.47, 0.29)
    keys = [_target_key(store.region)]
    if box is None:
        fig.text(spot[0], 0.75, "No location map: the target has no position.", fontsize=9)
    else:
        view = _target_view(box, (spot[2] * A4[0]) / (spot[3] * A4[1]))
        ax = fig.add_axes(spot)
        squares = _draw_cells(ax, store, view)
        _frame(ax, view)
        holes = _optional(lambda: store.points("drillholes"))
        if holes is not None:
            rows = np.flatnonzero(holes.mask(view))
            rows = rows[:: max(1, math.ceil(len(rows) / 5000))]
            if len(rows):
                ax.plot(holes.lon[rows], holes.lat[rows], ls="none", marker=".", ms=1.6, color="#222222", zorder=3,
                        rasterized=True)
                keys.append(DRILL_KEY)
        gold = _gold(store, view)
        _draw_gold(ax, gold, 5)
        if gold is not None:
            keys.append(GOLD_KEY)
        _draw_targets(ax, [feature], 1.6, numbers=True)
        if squares is not None:
            bar = fig.colorbar(squares, cax=fig.add_axes((0.575, 0.6, 0.012, 0.29)))
            bar.ax.tick_params(labelsize=6)
            bar.set_label(SCORE_LABEL, fontsize=6.5)
    fig.legend(handles=keys, loc="upper left", bbox_to_anchor=(0.07, 0.572), fontsize=7, frameon=False, ncol=1)

    facts = [("Top score (best cell)", _fmt(p.get("score_max"), 3)), ("Mean score", _fmt(p.get("score_mean"), 3)),
             ("Cells", _fmt(p.get("n_cells"))), ("Area (km2)", _fmt(p.get("area_km2"))),
             ("Best cell longitude", _fmt(p.get("lon"), 4)), ("Best cell latitude", _fmt(p.get("lat"), 4)),
             ("Uncertainty (0 to 0.5)", _fmt(p.get("uncertainty"), 3)),
             ("Inputs outside training range", _share(p.get("ood_share"))),
             ("Data coverage", _share(p.get("coverage"))), ("Data quality", _fmt(p.get("data_quality"))),
             ("Known gold sites inside", _fmt(p.get("known_gold_inside"))),
             ("Nearest known gold (km)", _fmt(p.get("nearest_known_gold_km"), 1)),
             ("Drillholes within 2 km", _fmt(p.get("drillholes_within_2km")))]
    side = fig.add_axes((0.65, 0.6, 0.29, 0.29))
    side.axis("off")
    side.set_title("Key numbers", fontsize=10, weight="bold", loc="left")
    tbl = side.table(cellText=[list(r) for r in facts], colWidths=[0.7, 0.3], loc="upper left", cellLoc="left")
    _style(tbl, 7, header=False, row_scale=1.15)

    fig.text(0.07, 0.49, "What drives the score here (strongest first)", fontsize=10, weight="bold")
    ev = [e for e in (p.get("evidence") or []) if isinstance(e, dict)][:6]
    if not ev:
        fig.text(0.07, 0.465, "No evidence list was supplied for this target.", fontsize=9)
    else:
        rows = []
        for e in ev:
            v = e.get("value")
            rows.append([textwrap.shorten(str(e.get("label") or e.get("feature") or "-"), 62, placeholder="..."),
                         _fmt(e.get("group")), f"{v:.3g}" if isinstance(v, (int, float)) else _fmt(v),
                         _effect(e.get("contribution"))])
        evax = fig.add_axes((0.07, 0.32, 0.86, 0.16))
        evax.axis("off")
        tbl = evax.table(cellText=rows, colLabels=["What was looked at", "Group", "Value", "Effect on the score"],
                         colWidths=[0.52, 0.16, 0.12, 0.2], loc="upper left", cellLoc="left")
        _style(tbl, 7.5, header=True, row_scale=1.3)

    fig.text(0.07, 0.295, "Recommended next step", fontsize=10, weight="bold")
    step = str(p.get("recommended_next_step") or "None given.")
    fig.text(0.07, 0.275, "\n".join(textwrap.wrap(step, 118)[:7]), fontsize=8.5, va="top", linespacing=1.4)
    held = [str(x) for x in (p.get("tenements") or [])]
    fig.text(0.07, 0.15, "Tenements over this target", fontsize=10, weight="bold")
    fig.text(0.07, 0.132, textwrap.fill(", ".join(held), 118, max_lines=2, placeholder=" ...") if held
             else "None listed in the data used here." if store.exists("tenements")
             else "Not checked: no tenement data is loaded.", fontsize=8.5, va="top")
    _disclaimer(fig, 0.085, store.region.disclaimer)
    fig.text(0.07, 0.025, f"Model version: {_fmt(p.get('model_version'))}    Sheet made: {_stamp()}", fontsize=7.5,
             color="#444444")
    return fig


def target_pdf(store: Store, feature: dict) -> bytes:
    """One page: location map, key numbers, evidence table, recommended next step and the disclaimer."""
    feats = store.targets().features
    with _LOCK:
        buf = io.BytesIO()
        meta = {"Title": f"{NAME} target {feature['properties'].get('target_id', '')}", "Author": NAME,
                "Subject": store.region.disclaimer}
        with PdfPages(buf, metadata=meta) as pdf:
            pdf.savefig(_target_page(store, feature, feats))
        return buf.getvalue()
