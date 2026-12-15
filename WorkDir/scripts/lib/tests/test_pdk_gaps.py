"""
pdk_gaps — clearance, copy gaps, structure and block gaps scanned with pdk_rules on devices drawn
by pdk_cells and rings drawn by pdk_rings (plan pce_model_devices.md phase 3c, tests C1–C6
approved 2026-12-14). Written before the implementation.

Scan semantics (as WorkDir/pdk/characterize_pdk.py scan_all/summarize): samples every `coarse`
step over lo..hi, then every grid step between two coarse samples whose pass/fail differ;
min = smallest sample from which every larger sample passes; pass_intervals = runs of passing
samples; limited_by = rules of the largest failing sample; {"error"} when hi itself fails.

Expected values:
  C1 hand sample sets (fake checker).
  C2 [PCE] difftap.3 diff_or_tap space 0.27; m1.2 met1 space 0.14 (bare 1x1 squares).
  C3 hand device: diff 1x1 with nsdm over it by n/psdm.5a 0.125 (bbox = nsdm). In a p_ring with
     clearance c on one side the ring tap is c + 0.125 from the diff: difftap.3 0.27 -> c = 0.145
     (n/psdm.7 0.13 -> c >= 0.005 is weaker). Today's pdk.json nfet_01v8 clearance left/right 0.145.
  C4 today's WorkDir/pdk/sky130/pdk.json (Docker characterisation, magic + KLayout deck): equal
     within one grid step, else listed in KNOWN with its cause (user approves each entry).
  C5 every gf180mcuD scan finds a minimum.
  C6 the PDK's own DRC deck (host klayout): clean at the minimum, failing one grid step below
     (rules both the deck and pdk_rules have; the fixture's models' own deck hits subtracted).

Interface assumed:
  scan(lo, hi, check, grid, coarse=0.05) -> {"min", "pass_intervals", "limited_by"} | {"error"}
      check(value) -> set of failing rule IDs
  structure_gap(pdk, a, b, lo, hi) -> scan result; a, b = (layout, cell), b placed right of a,
      `value` = gap between their bboxes
  clearance(pdk, kind, device, side, lo, hi) -> scan result; device = (layout, cell) in a ring
      of `kind` whose opening is the device bbox grown by `value` on `side`, 2.0 on the others
  characterize(pdk) -> {"devices": {model: {"clearance": {side: min}, "gap": {"x": min,
      "x_routed": min (MOS only), "y": {"r0_r0"|"r0_r180"|"m0_r0": min}}}},
      "structure_gap": {"a|b": scan result}, "block_gap": {"a|b": scan result},
      "errors": [scan keys whose result is {"error"}]}
  pair_fixture(pdk, model, axis, oa, ob, gap) -> (layout, cell)       (copy-gap fixture)
  struct_fixture(pdk, sa, sb, gap, edge=False) -> (layout, cell)      (structure-gap fixture;
      sb None: structure sa alone)
  alone_fixture(pdk, model) -> (layout, cell)                         (model in a generous ring / bare)
"""
import functools
import sys
from pathlib import Path

import klayout.db as pya
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pcell                 # noqa: E402
import pdk_cells             # noqa: E402
import pdk_gaps              # noqa: E402
import pdk_rules             # noqa: E402
from test_pdk_rule_checks import KLAYOUT, TOP, _as_ids, _deck     # noqa: E402

GRID = 0.005
TOL = GRID + 1e-9
# C4: differences to today's pdk.json, key -> cause. Filled after the first run, each entry
# approved by the user.
KNOWN: dict = {
    # approved 2026-12-14: new 0.03 larger on all 9 MOS; limited by poly.6 (gate to tap 0.3,
    # projection; pce_tech from the rule manual, not in sky130A_mr.drc) instead of difftap.3 0.27
    "*fet*/clearance/bottom": "poly.6 gate to tap 0.3, a rule today's characterisation never checked",
    # approved 2026-12-14: old 0.7 is the hvi.5 hand floor (characterize.json structure_gap_min),
    # no checker has it; it moves into alda_<pdk>.json in phase 3d
    "structure_gap/n_ring|p_ring_hv": "hvi.5 hand floor 0.70",
    "structure_gap/p_ring_hv|riso": "hvi.5 hand floor 0.70",
    "structure_gap/p_ring_hv|var": "hvi.5 hand floor 0.70",
    "block_gap/n_ring|p_ring_hv": "hvi.5 hand floor 0.70",
    "block_gap/p_ring_hv|riso": "hvi.5 hand floor 0.70",
    "block_gap/p_ring_hv|var": "hvi.5 hand floor 0.70",
    # approved 2026-12-14 (phase 3b-2: frames scanned): the same hvi.5 hand floor
    "structure_gap/p_ring_hv|dnw_frame": "hvi.5 hand floor 0.70",
    "block_gap/p_ring_hv|dnw_frame": "hvi.5 hand floor 0.70",
    # approved 2026-12-15 (phase 4c: every facing side pair scanned): a mirrored MIM cap's met3 edge
    # faces the other's capm plate; the old one-sided scan missed it (sky01 export broke capm.2a at 0.4)
    "structure_gap/cap|cap": "capm.2a 0.44 with one cap mirrored",
}


def _cell(pdk: str, shapes: list) -> tuple:
    ly = pya.Layout()
    ly.dbu = 0.001
    top = ly.create_cell(TOP)
    lmap = pdk_cells._layermap(pdk)
    for name, box in shapes:
        top.shapes(ly.layer(*lmap[f"{name} drawing"])).insert(pya.DBox(*box))
    return ly, top


# --- C1 scan semantics ---------------------------------------------------------------------------

def test_c1_min_from_fine_pass():
    r = pdk_gaps.scan(0.0, 0.3, lambda v: {"r"} if v < 0.123 else set(), GRID)
    assert r["min"] == pytest.approx(0.125)
    assert r["limited_by"] == ["r"]


def test_c1_pass_interval_below_a_fail():
    def check(v):
        return {"a"} if v < 0.1 or 0.2 <= v < 0.24 else set()
    r = pdk_gaps.scan(0.0, 0.3, check, GRID)
    assert r["min"] == pytest.approx(0.24)
    assert r["pass_intervals"] == [pytest.approx([0.1, 0.195]), pytest.approx([0.24, 0.3])]
    assert r["limited_by"] == ["a"]


def test_c1_fails_at_hi():
    r = pdk_gaps.scan(0.0, 0.3, lambda v: {"x"}, GRID)
    assert "error" in r and "min" not in r


# --- C2 structure gap of hand cells --------------------------------------------------------------

@pytest.mark.parametrize("layer,want", [("tap", 0.27), ("met1", 0.14)])
def test_c2_structure_gap_hand(layer, want):
    a = _cell("sky130A", [(layer, (0, 0, 1, 1))])
    b = _cell("sky130A", [(layer, (0, 0, 1, 1))])
    assert pdk_gaps.structure_gap("sky130A", a, b, 0.0, 1.0)["min"] == pytest.approx(want)


# --- C3 clearance of a hand device --------------------------------------------------------------

@pytest.mark.parametrize("side", ["left", "right", "bottom", "top"])
def test_c3_clearance_hand(side):
    dev = _cell("sky130A", [("diff", (0, 0, 1, 1)), ("nsdm", (-0.125, -0.125, 1.125, 1.125))])
    assert pdk_gaps.clearance("sky130A", "p_ring", dev, side, -0.3, 2.0)["min"] == pytest.approx(0.145)


# --- C4 / C5 whole PDKs -----------------------------------------------------------------------

@functools.cache
def _result(pdk: str) -> dict:
    return pdk_gaps.characterize(pdk)


def _pair(key: str) -> frozenset:
    return frozenset(key.split("|"))


def _known(key: str) -> bool:
    return any(Path(key).match(k) or key == k for k in KNOWN)


def test_c4_sky130_matches_todays_pdk_json():
    new, old = _result("sky130A"), pcell.load_pdk("sky130")
    diffs = []

    def cmp(key, a, b):
        if a is not None and b is not None and abs(a - b) > TOL and not _known(key):
            diffs.append(f"{key}: new {a} old {b}")

    for m, d in new["devices"].items():
        o = old["devices"].get(m)
        if not o or not o.get("clearance"):
            continue
        for s, v in d["clearance"].items():
            cmp(f"{m}/clearance/{s}", v, o["clearance"][s])
        cmp(f"{m}/gap/x", d["gap"]["x"], o["gap"]["x"])
        if "x_routed" in d["gap"] and "x_routed" in o["gap"]:
            cmp(f"{m}/gap/x_routed", d["gap"]["x_routed"], o["gap"]["x_routed"])
        for p, v in d["gap"]["y"].items():
            cmp(f"{m}/gap/y/{p}", v, o["gap"]["y"][p])
    for sec in ("structure_gap", "block_gap"):
        olds = {_pair(k): v for k, v in old[sec].items()}
        for k, v in new[sec].items():
            if _pair(k) in olds:
                cmp(f"{sec}/{k}", v.get("min"), olds[_pair(k)].get("min"))
    assert not diffs, "\n".join(diffs)


def test_c5_gf180_every_scan_has_a_minimum():
    assert _result("gf180mcuD")["errors"] == []


# --- C6 the PDK's deck at the minimum --------------------------------------------------------

def _deck_ids(tmp_path: Path, pdk: str, fx: tuple, alone: list) -> set:
    """Deck hits (rules pdk_rules also checks) minus the hits of the fixture's models alone."""
    ran, hit = _deck(tmp_path, pdk, *fx)
    own = set()
    for i, a in enumerate(alone):
        d = tmp_path / f"alone{i}"
        d.mkdir()
        own |= _deck(d, pdk, *a)[1]
    return (_as_ids(pdk, hit) - _as_ids(pdk, own)) & pdk_rules.checked_ids(pdk)


C6_DEVICES = {"sky130A": ["sky130_fd_pr__nfet_01v8", "sky130_fd_pr__pfet_01v8", "sky130_fd_pr__res_xhigh_po_0p35"],
              "gf180mcuD": ["nfet_03v3", "pfet_03v3", "ppolyf_u"]}


@pytest.mark.skipif(KLAYOUT is None, reason="no klayout binary")
@pytest.mark.parametrize("pdk,model", [(p, m) for p, ms in C6_DEVICES.items() for m in ms])
def test_c6_deck_at_copy_gap_x(tmp_path, pdk, model):
    g = _result(pdk)["devices"][model]["gap"]["x"]
    alone = [pdk_gaps.alone_fixture(pdk, model)]
    at = pdk_gaps.pair_fixture(pdk, model, "x", "r0", "r0", g)
    below = pdk_gaps.pair_fixture(pdk, model, "x", "r0", "r0", round(g - GRID, 6))
    (tmp_path / "at").mkdir()
    (tmp_path / "below").mkdir()
    assert _deck_ids(tmp_path / "at", pdk, at, alone) == set()
    assert _deck_ids(tmp_path / "below", pdk, below, alone) != set()


@pytest.mark.skipif(KLAYOUT is None, reason="no klayout binary")
@pytest.mark.parametrize("pdk", ["sky130A", "gf180mcuD"])
def test_c6_deck_at_structure_gap(tmp_path, pdk):
    g = _result(pdk)["structure_gap"]["p_ring|p_ring"]["min"]
    alone = [pdk_gaps.struct_fixture(pdk, "p_ring", None, 0.0)]
    (tmp_path / "at").mkdir()
    (tmp_path / "below").mkdir()
    at = pdk_gaps.struct_fixture(pdk, "p_ring", "p_ring", g)
    below = pdk_gaps.struct_fixture(pdk, "p_ring", "p_ring", round(g - GRID, 6))
    assert _deck_ids(tmp_path / "at", pdk, at, alone) == set()
    assert _deck_ids(tmp_path / "below", pdk, below, alone) != set()
