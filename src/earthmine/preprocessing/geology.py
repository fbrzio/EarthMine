"""Group GSWA 1:500k map codes into lithology classes using the code, unit name and description."""
from __future__ import annotations

import re

CLASSES = ["ultramafic", "mafic_volcanic", "mafic_intrusive", "felsic_volcanic", "sedimentary", "bif_chert",
           "late_basin", "granite", "syenite", "gneiss", "dyke_proterozoic", "cover_other"]
GREENSTONE = {"ultramafic", "mafic_volcanic", "mafic_intrusive", "felsic_volcanic", "sedimentary",
              "bif_chert", "late_basin"}


GRANITIC = r"granit|granodiorite|tonalite|trondhjemite|granophyre|migmatit"
UNIT_GRANITIC = r"granit|tonalite|granodiorite|monzogranite"


def lithology_class(code: str, unit: str, desc: str) -> str:
    """Archean greenstones carry many local names, so the rock description decides, not the unit name."""
    c, u, d = (v if isinstance(v, str) else "" for v in (code, unit, desc))  # pandas gives NaN for missing text
    u, d = u.lower(), d.lower()
    lead = re.split(r";| with (?:minor|subordinate) ", d)[0]  # ignore minor components
    if not c.startswith("A") or c.startswith("AP_"):  # younger than, or not clearly part of, the craton
        mafic = re.search(r"dolerite|gabbro", lead) and not re.search(r"gneiss|granit|stone|sediment|basalt", lead)
        return "dyke_proterozoic" if mafic else "cover_other"
    if "greenstone" not in u:
        if re.search(r"kurrawang|merougil", u) or re.search(r"conglomerate", lead) or "conglomerate" in u:
            return "late_basin"
        if "syenite" in d and "syenogranite" not in d and "monzo" not in d:
            return "syenite"
        if re.search(GRANITIC, lead) or re.search(UNIT_GRANITIC, u):
            return "gneiss" if "gneiss" in lead else "granite"
    if "conglomerate" in lead:
        return "late_basin"
    for pat, k in ((r"^felsic volcaniclastic|^rhyolit|^andesit", "felsic_volcanic"),
                   (r"iron.formation|jaspilite|^chert|^metachert", "bif_chert"),
                   (r"gneiss|granulite and migmatite", "gneiss"),
                   (r"^(?:pyroxene spinifex-textured basalt|basalt|metabasalt|mafic volcanic|fine-grained mafic)",
                    "mafic_volcanic"),
                   (r"komatiite|peridotit|ultramafic|pyroxenite|serpentinite|dunite|tremolite", "ultramafic"),
                   (r"mafic intrusive|gabbro|dolerite|magnetitite|anorthosite", "mafic_intrusive"),
                   (r"basalt|^mafic|grained mafic|mafic volcanic|amphibolite|mafic rock|mafic igneous|^hornblende",
                    "mafic_volcanic"),
                   (r"felsic|andesit|rhyolit|dacit|aluminosilicate", "felsic_volcanic"),
                   (r"sediment|clastic|sandstone|shale|schist|quartzite|pelite", "sedimentary")):
        if re.search(pat, lead):
            return k
    return "cover_other"
