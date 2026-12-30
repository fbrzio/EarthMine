"""Plain-language names for model features, for the reasons shown beside a target."""
from __future__ import annotations

import re

EXACT = {
    "frac_greenstone": "Share of the cell that is greenstone",
    "greenstone_edge_signed": "Distance to the greenstone edge (inside is positive)",
    "dist_fault": "Distance to the nearest fault or shear zone",
    "dist_major_fault": "Distance to the nearest major structure",
    "dist_contact": "Distance to the nearest rock contact",
    "dist_fold_axis": "Distance to the nearest fold axis",
    "dist_late_basin": "Distance to a late sedimentary basin",
    "dist_mafic_intrusive": "Distance to mafic intrusive rock",
    "dist_bif_chert": "Distance to banded iron formation or chert",
    "dist_fault_bend": "Distance to a bend in a fault",
    "dist_weak_strong_contact": "Distance to a contact between weak and strong rock",
    "dist_small_intrusion": "Distance to a small intrusion",
    "nearest_fault_length_km": "Length of the nearest fault",
    "fault_strike_misfit": "Angle between the nearest fault and the regional trend",
    "competency": "Rock strength",
    "survey_line_spacing": "Flight-line spacing of the magnetic survey",
}
WORDS = [
    (r"^dist_", "Distance to "), (r"^frac_", "Share of "), (r"^lith_", "Rock type: "), (r"^m40_", "40 m magnetics: "),
    (r"^geochem_|^chem_", "Surface chemistry: "), (r"\btmi_rtp\b|\brtp\b", "magnetic field"),
    (r"\btmi\b", "magnetic field"),
    (r"\b1vd\b", "vertical gradient"), (r"\b05vd\b", "half vertical gradient"), (r"\bas\b", "analytic signal"),
    (r"\bgrv\b", "gravity"), (r"\bcscba\b", "(Bouguer)"), (r"\bdtgir\b", "(isostatic residual)"),
    (r"\bmag\b", "magnetic"), (r"\bresid\b", "residual"), (r"\bstd\b", "variation"), (r"\bthd\b", "edge strength"),
    (r"\buc(\d+)\b", r"smoothed to \1 km"), (r"\bbif\b", "banded iron formation"), (r"\bgs\b", "greenstone"),
    (r"\bvd\b", "vertical gradient"), (r"\bdens\b", "density"), (r"\bcoh\b", "alignment"),
]


def describe(feature: str) -> str:
    """A readable name: known features by table, the rest by word substitution. Distances end in metres."""
    if feature in EXACT:
        return EXACT[feature]
    s = feature
    for pat, rep in WORDS[:5]:
        s = re.sub(pat, rep, s)
    s = s.replace("_", " ")
    for pat, rep in WORDS[5:]:
        s = re.sub(pat, rep, s)
    s = re.sub(r" (\d{3,5}) ", r" \1 m ", s)
    s = re.sub(r" (\d{3,5})$", r", within \1 m", s)
    return s[:1].upper() + s[1:]
