"""
Deep n-well frames drawn from the PDK's rules (plan pce_model_devices.md phase 3b-2, tests E1–E8
approved 2026-12-14). Written before the implementation.

Expected values (hand, from the rules):
  sky130A (pce_tech_sky130A.json): difftap.11 0.13 (p-tap to nwell), n/psdm.5b 0.125 (implant over
    tap), nwell.5 0.4 (nwell over dnwell), nwell.6 1.03 (dnwell over the nwell hole), nwell.1 0.84
    (+ 0.01: magic merges p-well gaps up to 0.84, measured 2026-11-22). Tap ring grw 0.23.
    dnwell over the tap d, nwell over the tap on both sides t: d + 0.23 + t = 1.03, t − d = 0.4
    -> d 0.2, t 0.6. hole = 0.13 − 0.125 = 0.005; margin (hole edge to frame edge) = t + grw + t
    = 1.43; inset (frame edge to tap opening) = 0.6 + 0.23 = 0.83; wall 0.85.
    Today's frame (WorkDir/pdk/sky130/pdk.json dnw_frame): tap_to_well 0.13, wall 0.85,
    tap_inside 0.6, fills nwell 0.6 (holes), dnwell 0.2 — the same numbers.
  gf180mcuD: pce_tech DF.5 LVPWELL over PCOMP 0.12 LV / 0.16 MV, DF.7 NCOMP in DNWELL to LVPWELL
    0.43 / 0.6, DF.4b DNWELL over NCOMP 0.62 / 0.66, DF.18 DNWELL to PCOMP outside 2.5; deck only:
    LPW.3 DNWELL over LVPWELL 2.5 (lvpwell.rb), LPW.2a LVPWELL to LVPWELL in DNWELL 1.4 / 1.7,
    DN.3 P+ guard ring around DNWELL (dnwell.rb); draw_mos.py:76-80 dnwell_enc_lvpwell 2.5,
    pcmp_gr2dnw 2.5, gr_w 0.36. Implant over tap 0.16 (draw_fet.py), Dualgate over COMP 0.24 (DV.6).
    LV: gap_in = max(0.43, 2.5 − 0.62 − 0.36) = 1.52; hole = 0.12 − 0.16 = −0.04;
        out = 0.62 + 2.5 + 0.36 + 0.16 = 3.64; margin = 1.52 + 0.36 + 3.64 = 5.52; inset 4.0; wall 1.4
    MV: gap_in = max(0.6, 2.5 − 0.66 − 0.36) = 1.48; hole = 0.16 − 0.16 = 0;
        out = 0.66 + 2.5 + 0.36 + 0.24 = 3.76; margin = 5.6; inset 4.12; wall 1.7

Interface assumed:
  pdk_rings.frames(pdk) -> frame kinds; frame_spec(pdk, kind) -> {"around", "hole", "margin", "wall",
      "inset", "grw"}; draw_frame(pdk, kind, opening, holes, layout, cell, grw=None) (opening of the
      frame's tap ring, holes [(x0, y0, x1, y1)])
  pdk_gaps.frame_fixture(pdk, kind, n) -> (layout, cell): n structures of the frame's `around` ring
      in one frame, wall + 2 hole apart; frames are in pdk_gaps.structures(pdk)
  structure_placer.compose_wells with a loader frame (guard_rings[f]["frame"] has "margin")
"""
import importlib.util
import sys
from pathlib import Path

import pya
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pcell                 # noqa: E402
import pdk_cells             # noqa: E402
import pdk_gaps              # noqa: E402
import pdk_model             # noqa: E402
import pdk_rings             # noqa: E402
import pdk_rules             # noqa: E402
import structure_placer      # noqa: E402
from test_pdk_rule_checks import KLAYOUT, _deck     # noqa: E402
from test_pdk_rings import COVERAGE                  # noqa: E402

_WORKDIR = Path(__file__).resolve().parents[3]
DBU = 0.001


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


export_gds = _load("export_gds_frames", _WORKDIR / "pdk" / "export_gds.py")
FRAMES = [("sky130A", "dnw_frame"), ("gf180mcuD", "dnw_frame"), ("gf180mcuD", "dnw_frame_mv")]


# --- E1 / E2 frame numbers -----------------------------------------------------------------------

@pytest.mark.parametrize("pdk,kind,around,hole,margin,inset,wall", [
    ("sky130A", "dnw_frame", "p_ring", 0.005, 1.43, 0.83, 0.85),
    ("gf180mcuD", "dnw_frame", "p_ring", -0.04, 5.52, 4.0, 1.4),
    ("gf180mcuD", "dnw_frame_mv", "p_ring_mv", 0.0, 5.6, 4.12, 1.7)])
def test_e1_e2_frame_numbers(pdk, kind, around, hole, margin, inset, wall):
    assert set(pdk_rings.frames(pdk)) == {k for p, k in FRAMES if p == pdk}
    s = pdk_rings.frame_spec(pdk, kind)
    assert s["around"] == around
    assert s["hole"] == pytest.approx(hole)
    assert s["margin"] == pytest.approx(margin)
    assert s["inset"] == pytest.approx(inset)
    assert s["wall"] == pytest.approx(wall)


# --- E3 geometry ----------------------------------------------------------------------------------

def _draw(pdk, kind, opening, holes):
    ly = pya.Layout()
    ly.dbu = DBU
    cell = ly.create_cell("TOP")
    pdk_rings.draw_frame(pdk, kind, opening, holes, ly, cell)
    lmap = pdk_cells._layermap(pdk)

    def reg(name):
        li = ly.find_layer(*lmap[f"{name} drawing"])
        return pya.Region(cell.begin_shapes_rec(li)).merged() if li is not None else pya.Region()
    return reg


def _box(x0, y0, x1, y1):
    return pya.Region(pya.DBox(x0, y0, x1, y1).to_itype(DBU))


def _grow(b, e):
    return _box(b[0] - e, b[1] - e, b[2] + e, b[3] + e)


def _band(b, w, e=0.0):
    """Closed band of width w around opening b, widened by e on both sides."""
    return _grow(b, w + e) - _grow(b, -e)


def _same(a, b):
    return (a ^ b).is_empty()


def test_e3_sky130_geometry():
    op, hole = (0.0, 0.0, 4.0, 3.0), (0.6, 0.6, 3.4, 2.4)
    reg = _draw("sky130A", "dnw_frame", op, [hole])
    assert _same(reg("tap"), _band(op, 0.23))
    assert _same(reg("nsdm"), _band(op, 0.23, 0.125))
    assert _same(reg("dnwell"), _grow(op, 0.23 + 0.2))
    assert _same(reg("nwell"), _grow(op, 0.23 + 0.6) - _box(*hole))


def test_e3_gf180_lv_geometry():
    op, hole = (0.0, 0.0, 6.0, 5.0), (1.52, 1.52, 4.48, 3.48)
    reg = _draw("gf180mcuD", "dnw_frame", op, [hole])
    dn = 0.36 + 0.62
    outer = (-dn - 2.5, -dn - 2.5, 6.0 + dn + 2.5, 5.0 + dn + 2.5)
    assert _same(reg("DNWELL"), _grow(op, dn))
    assert _same(reg("LVPWELL"), _box(*hole))
    assert _same(reg("Nplus"), _band(op, 0.36, 0.16))
    assert _same(reg("Pplus"), _band(outer, 0.36, 0.16))
    assert _same(reg("COMP"), _band(op, 0.36) + _band(outer, 0.36))
    assert reg("Nwell").is_empty()


def test_e3_gf180_mv_geometry():
    op, hole = (0.0, 0.0, 6.0, 5.0), (1.48, 1.48, 4.52, 3.52)
    reg = _draw("gf180mcuD", "dnw_frame_mv", op, [hole])
    dn = 0.36 + 0.66
    assert _same(reg("DNWELL"), _grow(op, dn))
    assert _same(reg("LVPWELL"), _box(*hole))
    assert _same(reg("Dualgate"), _grow(op, dn + 2.5 + 0.36 + 0.24))


# --- E4 / E5 rules and deck ----------------------------------------------------------------------

@pytest.mark.parametrize("pdk,kind", FRAMES)
def test_e4_frame_alone_clean(pdk, kind):
    around = pdk_rings.frame_spec(pdk, kind)["around"]
    ly, top = pdk_gaps.struct_fixture(pdk, kind, None, 0.0)
    own = pdk_gaps._ignore(pdk, [pdk_gaps._ring_sample(pdk, around)])
    assert {k for k, n in pdk_rules.violations(pdk, ly, top).items() if n} - own == set()


# Whole-die density rules (user 2026-12-14): a test layout is no die; B8's coverage set + gf180 DCF.1b
# (global COMP density >= 25 %)
DENSITY = COVERAGE | {"DCF.1b"}


@pytest.mark.skipif(KLAYOUT is None, reason="no klayout binary")
@pytest.mark.parametrize("pdk,kind", FRAMES)
def test_e5_deck_two_parts_at_wall(tmp_path, pdk, kind):
    around = pdk_rings.frame_spec(pdk, kind)["around"]
    (tmp_path / "two").mkdir()
    (tmp_path / "alone").mkdir()
    _, hit = _deck(tmp_path / "two", pdk, *pdk_gaps.frame_fixture(pdk, kind, 2))
    _, own = _deck(tmp_path / "alone", pdk, *pdk_gaps.struct_fixture(pdk, around, None, 0.0))
    assert hit - own - DENSITY == set()


# --- E6 compose_wells -----------------------------------------------------------------------------

def _part(w=3.0, h=2.0):
    return {"kind": "mirror", "rows": 1, "cols": 2, "width_um": w, "height_um": h, "slots": [],
            "unit_pcell": {}, "dummies": 0, "pattern": None,
            "guard_ring": {"ring": "p_ring", "tie": "VB", "grw": 0.23, "in_w": 2.0, "in_l": 1.0,
                           "opening": {"x_min": 0.5, "y_min": 0.5, "x_max": 2.5, "y_max": 1.5}}}


def test_e6_compose_wells_old_frame_unchanged():
    """Old pdk.json frame: hole 0.005, band 2*0.6 + 0.23 = 1.43, margin 1.435, gap 0.85 + 0.01."""
    pdk = pcell.load_pdk("sky130")
    v = structure_placer.compose_wells(pdk, [_part(), _part()], [[0, 1]], ("dnw_frame", "VDD"))
    assert [p["x"] for p in v["parts"]] == pytest.approx([1.435, 1.435 + 3.0 + 0.86])
    assert v["width_um"] == pytest.approx(2 * 3.0 + 0.86 + 2 * 1.435)
    assert v["guard_rings"][-1]["opening"]["x_min"] == pytest.approx(0.83)


@pytest.mark.parametrize("pdk,kind,margin,gap,inset", [
    ("sky130A", "dnw_frame", 1.435, 0.86, 0.83),
    ("gf180mcuD", "dnw_frame", 5.48, 1.32, 4.0)])
def test_e6_compose_wells_loader_frame(pdk, kind, margin, gap, inset):
    m = pdk_model.load(pdk)
    v = structure_placer.compose_wells(m, [_part(), _part()], [[0, 1]], (kind, "VDD"))
    assert [p["x"] for p in v["parts"]] == pytest.approx([margin, margin + 3.0 + gap])
    assert v["width_um"] == pytest.approx(2 * 3.0 + gap + 2 * margin)
    assert v["guard_rings"][-1]["opening"]["x_min"] == pytest.approx(inset)


# --- E7 export ------------------------------------------------------------------------------------

def test_e7_export_draws_frame():
    pdk = pdk_model.load("sky130A")
    ly = pya.Layout()
    ly.dbu = DBU
    cell = ly.create_cell("BLOCK")
    ring = {"ring": "dnw_frame", "grw": 0.23, "opening": {"x_min": 0.0, "y_min": 0.0, "x_max": 4.0, "y_max": 3.0},
            "holes": [{"x_min": 0.6, "y_min": 0.6, "x_max": 3.4, "y_max": 2.4}]}
    inst = export_gds.draw_ring(ly, cell, None, pdk, ring)
    assert len(list(cell.each_inst())) == 1
    assert inst.property("ring") == "dnw_frame"
    assert float(inst.property("grw")) == pytest.approx(0.23)
    nwell = pya.Region(cell.begin_shapes_rec(ly.layer(64, 20))).merged()
    assert _same(nwell, _grow((0.0, 0.0, 4.0, 3.0), 0.83) - _box(0.6, 0.6, 3.4, 2.4))


# --- E8 frame gaps against today's pdk.json -------------------------------------------------------

@pytest.mark.parametrize("sec", ["structure_gap", "block_gap"])
def test_e8_sky130_frame_gaps_as_today(sec):
    new, old = pdk_model.load("sky130A")[sec], pcell.load_pdk("sky130")[sec]
    old_by = {frozenset(k.split("|")): v["min"] for k, v in old.items() if "dnw_frame" in k}
    new_by = {frozenset(k.split("|")): v["min"] for k, v in new.items() if "dnw_frame" in k}
    both = set(old_by) & set(new_by)
    assert both
    assert {"|".join(sorted(k)): new_by[k] for k in both} == pytest.approx({"|".join(sorted(k)): old_by[k] for k in both})
