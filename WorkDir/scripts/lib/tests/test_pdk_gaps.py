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
     (n/psdm.7 0.13 -> c >= 0.005 is weaker). In the former sky130 characterisation: nfet_01v8 clearance left/right 0.145.
  C5 every gf180mcuD scan finds a minimum (marker pdk_data: the full characterize). By default the
     committed gaps_<pdk>.json is checked instead: a minimum for every scan, one copy gap re-scanned.
  C6 the PDK's own DRC deck (host klayout, marker signoff): clean at the committed minimum, failing
     one grid step below (rules both the deck and pdk_rules have; the fixture's models' own deck hits
     subtracted).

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
import itertools
import json
import sys
from pathlib import Path

import klayout.db as pya
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pdk_cells             # noqa: E402
import pdk_gaps              # noqa: E402
import pdk_rings             # noqa: E402
import pdk_rules             # noqa: E402
from test_pdk_rule_checks import KLAYOUT, TOP, _as_ids, _deck     # noqa: E402

GRID = 0.005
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


# --- C5 whole PDKs -----------------------------------------------------------------------

@functools.cache
def _result(pdk: str) -> dict:
    return pdk_gaps.characterize(pdk)


@pytest.mark.pdk_data
def test_c5_gf180_every_scan_has_a_minimum():
    assert _result("gf180mcuD")["errors"] == []


@functools.cache
def _baked(pdk: str) -> dict:
    return json.loads((pdk_cells.PDK_DIR / pdk / f"gaps_{pdk}.json").read_text())


@pytest.mark.parametrize("pdk", ["sky130A", "gf180mcuD"])
def test_c5_baked_has_every_scan(pdk):
    """The committed gaps_<pdk>.json has a minimum for every scan characterize makes from the current
    alda_<pdk>.json (a device or structure added without regenerating it fails here)."""
    a, g = pdk_gaps._alda(pdk), _baked(pdk)
    for model in a["devices"]:
        if not pdk_gaps.ring_of(pdk, model):
            continue
        d = g["devices"][model]
        assert set(d["clearance"]) == set(pdk_gaps.SIDES), model
        assert set(d["gap"]["y"]) == {f"{oa}_{ob}" for oa, ob in pdk_gaps.Y_PAIRS}, model
        assert ("x_routed" in d["gap"]) == (a["devices"][model]["class"] in a["sd_via"]["for_class"]), model
        assert None not in [*d["clearance"].values(), d["gap"]["x"], *d["gap"]["y"].values()], model
    rings = set(pdk_rings.kinds(pdk)) | set(pdk_rings.frames(pdk))
    for sa, sb in itertools.combinations_with_replacement(pdk_gaps.structures(pdk), 2):
        assert "min" in g["structure_gap"][f"{sa}|{sb}"], f"{sa}|{sb}"
        if {sa, sb} & rings:
            assert "min" in g["block_gap"][f"{sa}|{sb}"], f"{sa}|{sb}"


@pytest.mark.parametrize("pdk,model", [("sky130A", "sky130_fd_pr__nfet_01v8"), ("gf180mcuD", "nfet_03v3")])
def test_c5_baked_matches_a_rescan(pdk, model):
    """One copy gap re-scanned with the current rules and cells equals the committed value (stale
    gaps_<pdk>.json after a rule or pCell change fails here)."""
    assert pdk_gaps._gap_scan(pdk, model, "x", "r0", "r0")["min"] == pytest.approx(_baked(pdk)["devices"][model]["gap"]["x"])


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


@pytest.mark.signoff
@pytest.mark.skipif(KLAYOUT is None, reason="no klayout binary")
@pytest.mark.parametrize("pdk,model", [(p, m) for p, ms in C6_DEVICES.items() for m in ms])
def test_c6_deck_at_copy_gap_x(tmp_path, pdk, model):
    g = _baked(pdk)["devices"][model]["gap"]["x"]
    alone = [pdk_gaps.alone_fixture(pdk, model)]
    at = pdk_gaps.pair_fixture(pdk, model, "x", "r0", "r0", g)
    below = pdk_gaps.pair_fixture(pdk, model, "x", "r0", "r0", round(g - GRID, 6))
    (tmp_path / "at").mkdir()
    (tmp_path / "below").mkdir()
    assert _deck_ids(tmp_path / "at", pdk, at, alone) == set()
    assert _deck_ids(tmp_path / "below", pdk, below, alone) != set()


@pytest.mark.signoff
@pytest.mark.skipif(KLAYOUT is None, reason="no klayout binary")
@pytest.mark.parametrize("pdk", ["sky130A", "gf180mcuD"])
def test_c6_deck_at_structure_gap(tmp_path, pdk):
    g = _baked(pdk)["structure_gap"]["p_ring|p_ring"]["min"]
    alone = [pdk_gaps.struct_fixture(pdk, "p_ring", None, 0.0)]
    (tmp_path / "at").mkdir()
    (tmp_path / "below").mkdir()
    at = pdk_gaps.struct_fixture(pdk, "p_ring", "p_ring", g)
    below = pdk_gaps.struct_fixture(pdk, "p_ring", "p_ring", round(g - GRID, 6))
    assert _deck_ids(tmp_path / "at", pdk, at, alone) == set()
    assert _deck_ids(tmp_path / "below", pdk, below, alone) != set()
