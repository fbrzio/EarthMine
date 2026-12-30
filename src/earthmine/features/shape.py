"""Shape features: what the ground around a cell looks like, beyond its averages.

Orogenic gold sits where fluid was focused: bends and splays of faults, contacts between strong and weak rock,
small intrusions inside greenstone, and places where the magnetic fabric is disrupted. Cell averages erase most of
that. These features describe it in numbers a tree model can use.

Nothing here uses map position, drilling, mines or surface imagery. Angles are only ever used relative to the
local regional trend, so a feature means the same thing in a belt that strikes north as in one that strikes east.
"""
from __future__ import annotations

import numpy as np
import shapely
from rasterio.features import rasterize
from scipy import ndimage as ndi

from earthmine.preprocessing.geology import CLASSES, GREENSTONE

# Relative strength of each rock class under deformation (1 = weakest). Used only as a contrast, never alone.
# Order follows the usual field ranking for greenstone belts: talc-carbonate ultramafics and shales are weak,
# basalt is intermediate, dolerite sills, banded iron formation and granitoids are strong.
COMPETENCY = {"ultramafic": 1.0, "sedimentary": 2.0, "late_basin": 2.0, "felsic_volcanic": 3.0, "mafic_volcanic": 3.5,
              "bif_chert": 4.5, "mafic_intrusive": 4.5, "gneiss": 4.5, "granite": 5.0, "syenite": 5.0,
              "dyke_proterozoic": 4.5, "cover_other": np.nan}
# Iron-rich rocks that react with gold-bearing fluid and drop the gold.
REACTIVE = ["mafic_intrusive", "bif_chert", "mafic_volcanic"]
GROUPS = ("shape_structure", "shape_geology", "shape_geophysics")


def fill(a: np.ndarray) -> np.ndarray:
    """Missing pixels take the nearest valid value, so filters do not spread gaps."""
    bad = ~np.isfinite(a)
    if not bad.any():
        return a
    if bad.all():
        return np.zeros_like(a)
    near = ndi.distance_transform_edt(bad, return_distances=False, return_indices=True)
    return a[tuple(near)]


def fabric(a: np.ndarray, sigma_px: float):
    """Structure tensor of a field: how linear the pattern is (0 to 1) and which way it runs (as cos, sin of 2x)."""
    gy, gx = np.gradient(ndi.gaussian_filter(a, 1.0))
    jxx, jyy, jxy = (ndi.gaussian_filter(v, sigma_px) for v in (gx * gx, gy * gy, gx * gy))
    lam = np.hypot(jxx - jyy, 2 * jxy)
    total = jxx + jyy
    linear = lam / (total + 1e-6 * np.median(total) + 1e-30)
    return linear.astype("float32"), ((jxx - jyy) / (lam + 1e-30)).astype("float32"), \
        (2 * jxy / (lam + 1e-30)).astype("float32")


def misfit(c1, s1, c2, s2):
    """0 where two orientations agree, 1 where they are at right angles."""
    return (0.5 * (1 - (c1 * c2 + s1 * s2))).astype("float32")


def ridges(a: np.ndarray, sigma_px: float) -> np.ndarray:
    """Edges of a potential field at one scale: crests of the horizontal gradient ("worms")."""
    gy, gx = np.gradient(ndi.gaussian_filter(a, sigma_px))
    g = np.hypot(gx, gy)
    step = max(1, int(round(sigma_px / 2)))
    dy = np.rint(gy / (g + 1e-30)).astype(int) * step
    dx = np.rint(gx / (g + 1e-30)).astype(int) * step
    r, c = np.indices(a.shape)
    ahead = g[np.clip(r + dy, 0, a.shape[0] - 1), np.clip(c + dx, 0, a.shape[1] - 1)]
    behind = g[np.clip(r - dy, 0, a.shape[0] - 1), np.clip(c - dx, 0, a.shape[1] - 1)]
    return (g >= ahead) & (g >= behind) & (g > np.quantile(g[::4, ::4], 0.6))


def segments(lines, step: float):
    """Split lines into pieces about `step` long. Returns the pieces, their strike as (cos 2x, sin 2x), and bends."""
    segs, cos2, sin2, bends = [], [], [], []
    for ln in lines:
        if ln is None or ln.is_empty:
            continue
        for part in getattr(ln, "geoms", [ln]):
            n = max(2, int(np.ceil(part.length / step)) + 1)
            xy = shapely.get_coordinates(shapely.line_interpolate_point(part, np.linspace(0, part.length, n)))
            d = np.diff(xy, axis=0)
            ang = np.arctan2(d[:, 1], d[:, 0])
            for i in range(len(d)):
                segs.append(shapely.LineString(xy[i:i + 2]))
                cos2.append(np.cos(2 * ang[i]))
                sin2.append(np.sin(2 * ang[i]))
            turn = np.abs(np.angle(np.exp(1j * np.diff(ang))))  # change of direction between neighbouring pieces
            bends += [shapely.Point(xy[i + 1]) for i in np.flatnonzero(turn > np.radians(15))]
    return segs, np.array(cos2, "float32"), np.array(sin2, "float32"), bends


def structure(b) -> None:
    """Fault bends, strike spread, strike against the regional trend, size of the nearest fault."""
    g = b.g
    s = b.structures()
    fault = s[s.structure_class.isin(["fault", "major_fault"])]
    segs, cos2, sin2, bends = segments(fault.geometry, 4 * g.fine)
    if not segs:
        for n in ("dist_fault_bend", "fault_bends_5000", "fault_strike_spread_2500", "fault_strike_misfit",
                  "nearest_fault_length_km", "fault_tips_5000"):
            b.add(n, "shape_structure", np.full(g.fine_shape, np.nan, "float32"))
        return
    kw = dict(out_shape=g.fine_shape, transform=g.fine_transform, all_touched=True, dtype="float32")
    on = rasterize(((x, 1) for x in segs), **kw) > 0
    c = rasterize(zip(segs, cos2.tolist(), strict=True), **kw)
    sn = rasterize(zip(segs, sin2.tolist(), strict=True), **kw)
    bm = b.burn(bends)
    b.add("dist_fault_bend", "shape_structure", b.dist(bm))
    b.add("fault_bends_5000", "shape_structure", b.smooth(bm.astype("float32"), 10000))
    # Spread of strikes nearby: 0 when every fault runs the same way, near 1 when they cross at all angles.
    w = b.smooth(on.astype("float32"), 5000)
    mc, ms = b.smooth(c, 5000), b.smooth(sn, 5000)
    spread = 1 - np.hypot(mc, ms) / np.maximum(w, 1e-6)
    b.add("fault_strike_spread_2500", "shape_structure", np.where(w > 1e-4, spread, 0).astype("float32"))
    # Strike of the nearest fault against the regional trend (20 km): oblique faults are the classic splays.
    rc, rs = b.smooth(c, 40000), b.smooth(sn, 40000)
    norm = np.hypot(rc, rs) + 1e-9
    near = ndi.distance_transform_edt(~on, return_distances=False, return_indices=True)
    b.add("fault_strike_misfit", "shape_structure", misfit(c[tuple(near)], sn[tuple(near)], rc / norm, rs / norm))
    length = np.log10(np.maximum(fault.geometry.length.to_numpy(), 1.0) / 1000)
    ln = rasterize(zip(fault.geometry, length.tolist(), strict=True), **kw)
    lm = b.burn(fault.geometry, True)
    b.add("nearest_fault_length_km", "shape_structure", ln[tuple(
        ndi.distance_transform_edt(~lm, return_distances=False, return_indices=True))])
    ends = shapely.get_coordinates(shapely.boundary(shapely.line_merge(fault.geometry.union_all())))
    b.add("fault_tips_5000", "shape_structure", b.smooth(b.burn(shapely.points(ends)).astype("float32"), 10000))


def geology(b) -> None:
    """Strength and chemistry contrasts across contacts, small intrusions in greenstone, width of the belt."""
    g = b.g
    lith = b.lith_raster()
    code = {c: i + 1 for i, c in enumerate(CLASSES)}
    table = np.full(len(CLASSES) + 1, np.nan, "float32")
    for c, i in code.items():
        table[i] = COMPETENCY[c]
    comp = fill(table[lith])
    for metres in (500, 1500):
        n = max(3, int(round(2 * metres / g.fine)) | 1)
        b.add(f"competency_contrast_{metres}", "shape_geology",
              ndi.maximum_filter(comp, n) - ndi.minimum_filter(comp, n))
    b.add("competency", "shape_geology", comp)
    gs = np.isin(lith, [code[c] for c in GREENSTONE])
    weak, strong = np.isin(lith, [code["ultramafic"], code["sedimentary"]]), \
        np.isin(lith, [code["mafic_intrusive"], code["bif_chert"]])
    near_weak, near_strong = b.dist(weak), b.dist(strong)
    b.add("dist_weak_strong_contact", "shape_geology", np.maximum(near_weak, near_strong))
    react = np.isin(lith, [code[c] for c in REACTIVE])
    b.add("reactive_rock_2500", "shape_geology", b.smooth(react.astype("float32"), 5000))
    # Small granite or syenite bodies inside greenstone: stiff, and a known control on many deposits.
    gran = np.isin(lith, [code["granite"], code["syenite"]])
    lab, n = ndi.label(gran)
    if n:
        size = np.bincount(lab.ravel())[1:] * (g.fine / 1000) ** 2  # km2
        ring = ndi.binary_dilation(gran, iterations=4) & ~gran
        hosted = np.zeros(n + 1)
        grown = ndi.grey_dilation(lab, size=9)
        np.add.at(hosted, grown[ring], gs[ring])
        rim = np.bincount(grown[ring], minlength=n + 1)
        small = np.flatnonzero((size < 60) & (hosted[1:] / np.maximum(rim[1:], 1) > 0.6)) + 1
        stock = np.isin(lab, small)
    else:
        stock = np.zeros(lith.shape, bool)
    b.add("dist_small_intrusion", "shape_geology", b.dist(stock))
    inside = ndi.distance_transform_edt(gs) * g.fine
    n = max(3, int(round(10000 / g.fine)) | 1)
    b.add("greenstone_halfwidth_5000", "shape_geology", np.minimum(ndi.maximum_filter(inside, n), 20000.0))
    b.add("greenstone_blocks_2500", "shape_geology", b.smooth(gs.astype("float32"), 5000))


def geophysics(b) -> None:
    """Magnetic fabric and its disruption, texture at four wavelengths, and edges ("worms") at several depths."""
    g = b.g
    rtp, vd = fill(b.nc("magmap_2019", "tmi_rtp")), fill(b.nc("magmap_2019", "tmi_rtp_1vd"))
    px = lambda m: m / g.fine  # noqa: E731
    lin1, c1, s1 = fabric(vd, px(500))
    lin2, c2, s2 = fabric(vd, px(1500))
    _, cr, sr = fabric(vd, px(8000))
    b.add("mag_linearity_500", "shape_geophysics", lin1)
    b.add("mag_linearity_1500", "shape_geophysics", lin2)
    b.add("mag_fabric_misfit_500", "shape_geophysics", misfit(c1, s1, cr, sr))  # local trend against regional trend
    b.add("mag_fabric_misfit_1500", "shape_geophysics", misfit(c2, s2, cr, sr))
    bands = [ndi.gaussian_filter(rtp, px(m)) for m in (250, 500, 1000, 2000, 4000)]
    for lo, hi, a, bb in zip((250, 500, 1000, 2000), (500, 1000, 2000, 4000), bands[:-1], bands[1:], strict=True):
        b.add(f"mag_texture_{lo}_{hi}", "shape_geophysics", np.sqrt(b.smooth((a - bb) ** 2, 2 * hi)))
    for metres in (1000, 2500):  # magnetite destroyed by alteration shows as a local low
        b.add(f"tmi_rtp_resid_{metres}", "shape_geophysics", rtp - b.smooth(rtp, 2 * metres))
    for metres in (500, 1000, 2000, 4000):
        b.add(f"dist_mag_edge_{metres}", "shape_geophysics", b.dist(ridges(rtp, px(metres))))
    grv = fill(b.nc("gravmap_2019", "grv_cscba"))
    for metres in (2000, 5000):  # gravity stations are kilometres apart: only coarse edges are real
        b.add(f"dist_grv_edge_{metres}", "shape_geophysics", b.dist(ridges(grv, px(metres))))
    b.add("grv_resid_2500", "shape_geophysics", grv - b.smooth(grv, 5000))
