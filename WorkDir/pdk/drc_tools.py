"""
DRC runners shared by characterize_pdk.py and export_gds.py (KLayout decks,
run as programs on the same machine). Each returns markers
[(rule, x1, y1, x2, y2)] in µm for one GDS and its top cell; every checker is
one entry of the PDK spec's container.drc list (characterize.json).
"""
import os
import re
import subprocess
import xml.etree.ElementTree as ET

import klayout_job

# =============================================================================
# CONSTANTS
# =============================================================================
DEBUG = False

DRC_TIMEOUT_S = 3600

# =============================================================================
# ALGORITHM
# =============================================================================

def deck_text(chk: dict) -> str:
    """The deck file's text with chk's patch ([[old, new], ...]) applied; each old must occur
    exactly once, so a changed PDK deck fails here instead of silently losing a patch."""
    path = os.path.expandvars(chk["deck"])
    with open(path, encoding="utf-8") as f:
        text = f.read()
    for old, new in chk.get("patch", []):
        if text.count(old) != 1:
            raise ValueError(f"{path}: patch text {old!r} found {text.count(old)} times, expected once")
        text = text.replace(old, new)
    return text


def klayout_markers(chk: dict, gds: str, top: str, tag: str, workdir: str) -> list:
    """Markers from a KLayout deck (chk: deck, vars, optional patch)."""
    rpt = f"{workdir}/{tag}_klayout.xml"
    deck = os.path.expandvars(chk["deck"])
    if chk.get("patch"):
        deck = f"{workdir}/{tag}_{os.path.basename(deck)}"
        with open(deck, "w", encoding="utf-8") as f:
            f.write(deck_text(chk))
    cmd = [klayout_job.klayout_bin(), "-b", "-r", deck,
           "-rd", f"input={gds}", "-rd", f"report={rpt}", "-rd", f"top_cell={top}"]
    for k, v in chk["vars"].items():
        cmd += ["-rd", f"{k}={v}"]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, timeout=DRC_TIMEOUT_S)
    out = []
    for item in ET.parse(rpt).getroot().iter("item"):
        cat = (item.findtext("category") or "").strip("'")
        pts = []
        for val in item.iter("value"):
            pts += [(float(a), float(b)) for a, b in
                    re.findall(r"(-?\d+(?:\.\d+)?),(-?\d+(?:\.\d+)?)", val.text or "")]
        if pts:
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            out.append((f"klayout:{cat}", min(xs), min(ys), max(xs), max(ys)))
    return out


def all_markers(checkers: list, gds: str, top: str, tag: str, workdir: str) -> list:
    """Markers of every checker in the spec's container.drc list (KLayout decks only)."""
    markers = []
    for chk in checkers:
        if chk["tool"] != "klayout":
            raise ValueError(f"unknown DRC tool {chk['tool']!r} (only klayout)")
        markers += klayout_markers(chk, gds, top, tag, workdir)
    return markers
