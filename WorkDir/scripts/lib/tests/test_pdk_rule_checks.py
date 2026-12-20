"""
pdk_rules.violations — the rules of szaboga1's pce_tech_<pdk>.json run as KLayout checks
(plan pce_model_devices.md phase 3a, tests A1–A12 approved 2026-12-14). Written before the
implementation.

Expected values: rule IDs and values from WorkDir/pdk/<pdk>/pce_tech_<pdk>.json (cited by rule
ID); "fails" is one 0.005 grid step below the value. A11/A12: the PDK's own DRC deck is the source
of truth (host `klayout`; skipped without it). Layouts in µm, layers by their layermap name
("<name> drawing").

Interface assumed: violations(pdk, layout, cell) -> {rule ID: count}; checked_ids(pdk) -> the rule
IDs it checks (density, pitch and offset rules are not checked).
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

import klayout.db as pya
import klayout.rdb as rdb
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pdk_cells             # noqa: E402
import pdk_rules             # noqa: E402

KLAYOUT = shutil.which("klayout") or ("/opt/homebrew/bin/klayout" if Path("/opt/homebrew/bin/klayout").exists() else None)
TOP = "TOP"


def _layout(pdk: str, shapes: list) -> tuple:
    ly = pya.Layout()
    ly.dbu = 0.001
    top = ly.create_cell(TOP)
    lmap = pdk_cells._layermap(pdk)
    for name, (x0, y0, x1, y1) in shapes:
        top.shapes(ly.layer(*lmap[f"{name} drawing"])).insert(pya.DBox(x0, y0, x1, y1))
    return ly, top


def _sq(x: float, y: float, s: float = 1.0) -> tuple:
    return (x, y, x + s, y + s)


def _ring(e: float, inner: tuple) -> tuple:
    x0, y0, x1, y1 = inner
    return (x0 - e, y0 - e, x1 + e, y1 + e)


# name -> (pdk, shapes, expected rule IDs)
CASES = {
    # A1 li.3 li1 space 0.17
    "A1_clean": ("sky130A", [("li1", _sq(0, 0)), ("li1", _sq(1.17, 0))], set()),
    "A1_fail": ("sky130A", [("li1", _sq(0, 0)), ("li1", _sq(1.165, 0))], {"li.3"}),
    # A2 li.3 euclidian at a corner: 0.125*sqrt2 = 0.177 >= 0.17; 0.12*sqrt2 = 0.1697 < 0.17
    "A2_clean": ("sky130A", [("li1", _sq(0, 0)), ("li1", _sq(1.125, 1.125))], set()),
    "A2_fail": ("sky130A", [("li1", _sq(0, 0)), ("li1", _sq(1.12, 1.12))], {"li.3"}),
    # A3 m1.2,m1.3ab: met1 0.14, 0.28 next to a shape >= 3.001 wide
    "A3_wide_fail": ("sky130A", [("met1", (0, 0, 4, 4)), ("met1", (4.2, 0, 4.7, 4))], {"m1.2,m1.3ab"}),
    "A3_wide_clean": ("sky130A", [("met1", (0, 0, 4, 4)), ("met1", (4.28, 0, 4.78, 4))], set()),
    "A3_narrow_clean": ("sky130A", [("met1", (0, 0, 0.5, 4)), ("met1", (0.7, 0, 1.2, 4))], set()),
    # A4 difftap.7 diff to tap 0.13; difftap.3 diff_or_tap space 0.27 applies too to a diff and a
    # tap that do not touch (sky130A_mr.drc:445) — changed with the user's approval 2026-12-14
    "A4_fail": ("sky130A", [("diff", _sq(0, 0)), ("tap", _sq(1.125, 0))], {"difftap.3", "difftap.7"}),
    "A4_mid": ("sky130A", [("diff", _sq(0, 0)), ("tap", _sq(1.13, 0))], {"difftap.3"}),
    "A4_clean": ("sky130A", [("diff", _sq(0, 0)), ("tap", _sq(1.27, 0))], set()),
    # A5 difftap.7 "abutting allowed"
    "A5_abut": ("sky130A", [("diff", _sq(0, 0)), ("tap", _sq(1.0, 0))], set()),
    # A6 difftap.10 nwell enclosing tap and nsdm 0.18
    "A6_fail": ("sky130A", [("tap", _sq(0, 0)), ("nsdm", _sq(0, 0)), ("nwell", _ring(0.175, _sq(0, 0)))], {"difftap.10"}),
    "A6_clean": ("sky130A", [("tap", _sq(0, 0)), ("nsdm", _sq(0, 0)), ("nwell", _ring(0.18, _sq(0, 0)))], set()),
    # A7 nwell.1 width 0.84
    "A7_fail": ("sky130A", [("nwell", (0, 0, 0.835, 5))], {"nwell.1"}),
    "A7_clean": ("sky130A", [("nwell", (0, 0, 0.84, 5))], set()),
    # A8 licon.7 tap over licon1 [0, 0.12] on opposite sides
    "A8_clean": ("sky130A", [("tap", (0, 0, 0.17, 0.41)), ("licon1", (0, 0.12, 0.17, 0.29))], set()),
    "A8_fail": ("sky130A", [("tap", (0, 0, 0.29, 0.29)), ("licon1", (0.06, 0.06, 0.23, 0.23))], {"licon.7"}),
    # A9 gf180 DF.3a_LV COMP space 0.28 (derived not_interacting Dualgate)
    "A9_fail": ("gf180mcuD", [("COMP", _sq(0, 0)), ("COMP", _sq(1.275, 0))], {"DF.3a_LV"}),
    "A9_clean": ("gf180mcuD", [("COMP", _sq(0, 0)), ("COMP", _sq(1.28, 0))], set()),
    # A10 gf180 DF.4c_LV Nwell enclosure of COMP and Pplus 0.43
    "A10_fail": ("gf180mcuD", [("COMP", _sq(0, 0)), ("Pplus", _sq(0, 0)), ("Nwell", _ring(0.425, _sq(0, 0)))], {"DF.4c_LV"}),
    "A10_clean": ("gf180mcuD", [("COMP", _sq(0, 0)), ("Pplus", _sq(0, 0)), ("Nwell", _ring(0.43, _sq(0, 0)))], set()),
}
# A9 under Dualgate: the 5 V rule applies, not DF.3a_LV
A9_DUALGATE = ("gf180mcuD", [("COMP", _sq(0, 0)), ("COMP", _sq(1.275, 0)), ("Dualgate", (-1, -1, 3.275, 2))])


def _ids(found: dict) -> set:
    return {k for k, n in found.items() if n}


@pytest.mark.parametrize("case", sorted(CASES))
def test_a1_a10_hand_cases(case):
    pdk, shapes, expected = CASES[case]
    ly, top = _layout(pdk, shapes)
    assert _ids(pdk_rules.violations(pdk, ly, top)) == expected


def test_a9_dualgate_takes_the_5v_rule():
    pdk, shapes = A9_DUALGATE
    ly, top = _layout(pdk, shapes)
    assert "DF.3a_LV" not in _ids(pdk_rules.violations(pdk, ly, top))


# --- A11 / A12: the PDK's own DRC deck -------------------------------------------------------

DECKS = {
    "sky130A": ("libs.tech/klayout/drc/sky130A_mr.drc", {"feol": "true", "beol": "true", "top_cell": TOP}),
    # deep mode: in flat mode the deck stops at DN.1 (`nets` needs net extraction)
    "gf180mcuD": ("libs.tech/klayout/tech/drc/gf180mcu.drc", {"topcell": TOP}),
}
# Known differences (user, 2026-12-14): gf180 CO.1 is a min AND max contact size in the deck,
# pce_tech holds only the minimum ("the cut size (min and max)"), so oversized cuts are not seen.
KNOWN = {"gf180mcuD": {"CO.1"}}


def _deck(tmp_path: Path, pdk: str, ly: pya.Layout, top: pya.Cell) -> tuple:
    """(every rule the PDK's deck ran, the rules with hits) on the layout (top cell renamed TOP)."""
    top.name = TOP
    gds, report = tmp_path / f"{pdk}.gds", tmp_path / f"{pdk}.lyrdb"
    ly.write(str(gds))
    deck, opts = DECKS[pdk]
    # gf180mcu.drc logs memory through `pmap`, which macOS lacks: a stand-in on PATH
    shim = tmp_path / "bin"
    shim.mkdir(exist_ok=True)
    (shim / "pmap").write_text("#!/bin/sh\necho 'total 0K'\n")
    (shim / "pmap").chmod(0o755)
    args = [KLAYOUT, "-b", "-r", str(pdk_cells.PDK_DIR / pdk / deck), "-rd", f"input={gds}", "-rd", f"report={report}"]
    for k, v in opts.items():
        args += ["-rd", f"{k}={v}"]
    subprocess.run(args, check=True, capture_output=True, env={**os.environ, "PATH": f"{shim}:{os.environ['PATH']}"})
    db = rdb.ReportDatabase("")
    db.load(str(report))
    cats = list(db.each_category())
    return {c.name() for c in cats}, {c.name() for c in cats if c.num_items()}


def _as_ids(pdk: str, names: set) -> set:
    """Deck category names -> the checked rule IDs they are; a deck may add a suffix (hvtr.2_a)."""
    out = set()
    for rule_id in pdk_rules.checked_ids(pdk):
        parts = rule_id.split(",")
        if any(n == p or n.startswith(p + "_") for n in names for p in parts):
            out.add(rule_id)
    return out


def _compare(tmp_path: Path, pdk: str, ly: pya.Layout, top: pya.Cell) -> tuple:
    """(our IDs, the deck's IDs), both limited to the rules the deck runs (changed with the user's
    approval 2026-12-14: pce_tech also holds rules from the rule manual no KLayout deck has, e.g.
    sky130 difftap.7, difftap.10, licon.7, licon.15) and without the KNOWN differences."""
    ours = _ids(pdk_rules.violations(pdk, ly, top))
    ran, hit = _deck(tmp_path, pdk, ly, top)
    in_deck = _as_ids(pdk, ran) - KNOWN.get(pdk, set())
    return ours & in_deck, _as_ids(pdk, hit) & in_deck


@pytest.mark.signoff
@pytest.mark.skipif(KLAYOUT is None, reason="no klayout binary")
@pytest.mark.parametrize("case", sorted(CASES))
def test_a11_deck_agrees_on_hand_cases(tmp_path, case):
    pdk, shapes, _ = CASES[case]
    ly, top = _layout(pdk, shapes)
    ours, deck = _compare(tmp_path, pdk, ly, top)
    assert ours == deck


def _one_per_pcell(pdk: str) -> list:
    seen, out = set(), []
    for name, entry in pdk_cells.load_devices(pdk)["devices"].items():
        if entry["pcell"] not in seen:
            seen.add(entry["pcell"])
            out.append((pdk, name))
    return out


@pytest.mark.signoff
@pytest.mark.skipif(KLAYOUT is None, reason="no klayout binary")
@pytest.mark.parametrize("pdk, device", _one_per_pcell("sky130A") + _one_per_pcell("gf180mcuD"))
def test_a12_pcell_own_hits_match_deck(tmp_path, pdk, device):
    g = pdk_cells.device_geometry(pdk, device, {})
    ours, deck = _compare(tmp_path, pdk, g["layout"], g["cell"])
    assert ours == deck
