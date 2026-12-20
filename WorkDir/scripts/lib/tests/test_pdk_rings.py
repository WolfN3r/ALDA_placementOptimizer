"""
pdk_rings — own guard-ring generator from the PDK's rules (plan pce_model_devices.md phase 3b,
tests B1–B9 approved 2026-12-14). Written before the implementation.

Expected values are hand calculations from rule values, cited by rule ID:
  [PCE]  WorkDir/pdk/<pdk>/pce_tech_<pdk>.json, "foundry" group
  [DECK] gf180mcuD rule_decks/*.rb rule texts (rules pce_tech does not hold)
  [FET]  gf180mcuD klayout_api_cells/draw_fet.py constants (no rule in pce_tech or the deck)

sky130A (all four kinds): band carries one row of licon1 + mcon (stacked, same places).
  cut size  = max(licon.1 0.17, ct.1 0.17) = 0.17; cut space = max(MR_licon.SP.1 0.17, ct.2 0.19) = 0.19
  grw_min   = max(difftap.1_c 0.15, li.1 0.17, m1.1 0.14,
                  0.17 + 2*max(licon.7 0, li.5 0, ct.4 0, m1.4 0.03)) = 0.23   (= grw_min of the former sky130 characterisation)
  implant   = tap sized by n/psdm.5b 0.125
  fills     n_ring: nwell 0.18 (difftap.10); p_ring_hv: hvi 0.18 (hvdifftap.22);
            n_ring_hv: nwell and hvi 0.33 (hvdifftap.19, hvi_and_nwell over tap)
gf180mcuD: band carries one row of Contact.
  cut size 0.22 (CO.1), space 0.25 (CO.2a)
  grw_min   = max(DF.1a_LV 0.22 / DF.1a_MV 0.3, M1.1 0.23, 0.22 + 2*max(CO.4 0.07 [DECK], CO.6 0.005)) = 0.36
            (= draw_fet.py gr_w 0.36)
  implant   = tap sized by 0.16 [FET pp_enc_cmp / np_enc_cmp]
  fills     n_ring: Nwell 0.12 (DF.4d_LV); n_ring_mv: Nwell 0.16 (DF.4d_MV), Dualgate 0.24 (DV.6 [DECK]);
            p_ring_mv: Dualgate 0.24 (DV.6 [DECK])
Contacts: each side's row lies along the opening's side, `space` clear of both opening corners
(so cuts of two sides are >= sqrt2*space apart), centred, count n = floor((side - 2*space + space)
/ (size + space)); across the band centred (snapped down to the 0.005 grid).

Interface assumed:
  kinds(pdk) -> list of ring kinds
  grw_min(pdk, kind) -> float
  draw(pdk, kind, opening (x0, y0, x1, y1), layout, cell, grw=None) -> {"grw": g, "bbox": (x0, y0, x1, y1)}
    bbox = bounding box of everything drawn; layers by their layermap name "<name> drawing".
"""
import sys
from pathlib import Path

import klayout.db as pya
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pdk_cells             # noqa: E402
import pdk_rings             # noqa: E402
import pdk_rules             # noqa: E402
from test_pdk_rule_checks import KLAYOUT, TOP, _deck     # noqa: E402

GRID = 0.005
OPEN = (0.0, 0.0, 2.0, 3.0)
KINDS = {"sky130A": ["p_ring", "n_ring", "p_ring_hv", "n_ring_hv"],
         "gf180mcuD": ["p_ring", "n_ring", "p_ring_mv", "n_ring_mv"]}
ALL = [(p, k) for p, ks in KINDS.items() for k in ks]
GRW = {"sky130A": 0.23, "gf180mcuD": 0.36}
TAP = {"sky130A": "tap", "gf180mcuD": "COMP"}
IMPLANT = {("sky130A", "p_ring"): ("psdm", "nsdm", 0.125), ("sky130A", "n_ring"): ("nsdm", "psdm", 0.125),
           ("sky130A", "p_ring_hv"): ("psdm", "nsdm", 0.125), ("sky130A", "n_ring_hv"): ("nsdm", "psdm", 0.125),
           ("gf180mcuD", "p_ring"): ("Pplus", "Nplus", 0.16), ("gf180mcuD", "n_ring"): ("Nplus", "Pplus", 0.16),
           ("gf180mcuD", "p_ring_mv"): ("Pplus", "Nplus", 0.16), ("gf180mcuD", "n_ring_mv"): ("Nplus", "Pplus", 0.16)}
FILLS = {("sky130A", "p_ring"): {}, ("sky130A", "n_ring"): {"nwell": 0.18},
         ("sky130A", "p_ring_hv"): {"hvi": 0.18}, ("sky130A", "n_ring_hv"): {"nwell": 0.33, "hvi": 0.33},
         ("gf180mcuD", "p_ring"): {}, ("gf180mcuD", "n_ring"): {"Nwell": 0.12},
         ("gf180mcuD", "p_ring_mv"): {"Dualgate": 0.24},
         ("gf180mcuD", "n_ring_mv"): {"Nwell": 0.16, "Dualgate": 0.24}}
FILL_LAYERS = {"sky130A": ["nwell", "hvi"], "gf180mcuD": ["Nwell", "Dualgate"]}
CUTS = {"sky130A": (["licon1", "mcon"], 0.17), "gf180mcuD": (["Contact"], 0.22)}
# B4: opening 2 x 3. sky130: sides 2: floor((2 - 0.38 + 0.19)/0.36) = 5; sides 3: floor(2.81/0.36) = 7
#     -> 2*5 + 2*7 = 24.  gf180: sides 2: floor((2 - 0.5 + 0.25)/0.47) = 3; sides 3: floor(2.75/0.47) = 5 -> 16
N_CUTS = {"sky130A": 24, "gf180mcuD": 16}
# B7 smallest opening: sky130 nsdm.1/psdm.1 0.38 across the implant hole + 2*0.125 = 0.63
#     (> difftap.3 0.27, li.3 0.17, m1.2 0.14); gf180 NP.2/PP.2 0.4 + 2*0.16 = 0.72 (> DF.3a 0.28/0.36, M1.2a 0.23)
MIN_OPEN = {"sky130A": 0.63, "gf180mcuD": 0.72}
# B8: whole-die coverage rules of the gf180 deck ("coverage over the entire die"), no cell passes them alone
COVERAGE = {"PL.8", "M1.4", "M2.4", "M3.4", "M4.4", "M5.4", "MT.3"}
# B9: the via stack joining the ring (PDK layer stack)
STACK = {"sky130A": ["tap", "licon1", "li1", "mcon", "met1"], "gf180mcuD": ["COMP", "Contact", "Metal1"]}


def _draw(pdk: str, kind: str, opening=OPEN, grw=None) -> tuple:
    ly = pya.Layout()
    ly.dbu = 0.001
    top = ly.create_cell(TOP)
    out = pdk_rings.draw(pdk, kind, opening, ly, top, grw=grw)
    return ly, top, out


def _region(pdk: str, ly, top, name: str) -> pya.Region:
    li = ly.find_layer(*pdk_cells._layermap(pdk)[f"{name} drawing"])
    return pya.Region(pya.RecursiveShapeIterator(ly, top, li)).merged() if li is not None else pya.Region()


def _box(b: tuple) -> pya.Region:
    return pya.Region(pya.DBox(*b).to_itype(0.001))


def _grow(b: tuple, e: float) -> tuple:
    return (b[0] - e, b[1] - e, b[2] + e, b[3] + e)


def _band(opening: tuple, grw: float, e: float = 0.0) -> pya.Region:
    """Closed ring of width grw around `opening`, both edges moved out by e (the hole shrinks by e)."""
    return _box(_grow(opening, grw + e)) - _box(_grow(opening, -e))


def test_kinds():
    for pdk, ks in KINDS.items():
        assert sorted(pdk_rings.kinds(pdk)) == sorted(ks)


@pytest.mark.parametrize("pdk,kind", ALL)
def test_b1_b2_grw_min(pdk, kind):
    assert pdk_rings.grw_min(pdk, kind) == pytest.approx(GRW[pdk])


@pytest.mark.parametrize("pdk,kind", ALL)
def test_b3_tap_band_and_bbox(pdk, kind):
    ly, top, out = _draw(pdk, kind)
    g = GRW[pdk]
    assert out["grw"] == pytest.approx(g)
    assert (_region(pdk, ly, top, TAP[pdk]) ^ _band(OPEN, g)).is_empty()
    over = max([IMPLANT[pdk, kind][2]] + list(FILLS[pdk, kind].values()))
    assert out["bbox"] == pytest.approx(_grow(OPEN, g + over))
    assert pya.DBox(*out["bbox"]) == top.dbbox()
    for li in ly.layer_indexes():
        for s in top.shapes(li).each():
            for v in (s.dbbox().left, s.dbbox().bottom, s.dbbox().right, s.dbbox().top):
                assert round(v / GRID, 6) == pytest.approx(round(v / GRID))


@pytest.mark.parametrize("pdk", list(KINDS))
def test_b4_contact_count_and_size(pdk):
    ly, top, _ = _draw(pdk, KINDS[pdk][0])
    names, size = CUTS[pdk]
    for name in names:
        cuts = list(_region(pdk, ly, top, name).each())
        assert len(cuts) == N_CUTS[pdk]
        for c in cuts:
            b = c.bbox().to_dtype(0.001)
            assert (b.width(), b.height()) == pytest.approx((size, size))
            assert _band(OPEN, GRW[pdk]).covering(pya.Region(c)).count() == 1   # inside the band


@pytest.mark.parametrize("pdk,kind", ALL)
def test_b5_implant(pdk, kind):
    ly, top, _ = _draw(pdk, kind)
    name, other, e = IMPLANT[pdk, kind]
    assert (_region(pdk, ly, top, name) ^ _band(OPEN, GRW[pdk], e)).is_empty()
    assert _region(pdk, ly, top, other).is_empty()


@pytest.mark.parametrize("pdk,kind", ALL)
def test_b6_fills(pdk, kind):
    ly, top, _ = _draw(pdk, kind)
    for name in FILL_LAYERS[pdk]:
        e = FILLS[pdk, kind].get(name)
        want = _box(_grow(OPEN, GRW[pdk] + e)) if e is not None else pya.Region()
        assert (_region(pdk, ly, top, name) ^ want).is_empty(), name


@pytest.mark.parametrize("pdk,kind", ALL)
@pytest.mark.parametrize("size", ["min", (2.0, 3.0), (10.0, 1.0)])
@pytest.mark.parametrize("extra", [0.0, GRID])
def test_b7_rules_clean(pdk, kind, size, extra):
    w, h = (MIN_OPEN[pdk], MIN_OPEN[pdk]) if size == "min" else size
    ly, top, _ = _draw(pdk, kind, (0.0, 0.0, w, h), grw=GRW[pdk] + extra)
    assert {k for k, n in pdk_rules.violations(pdk, ly, top).items() if n} == set()


@pytest.mark.signoff
@pytest.mark.skipif(KLAYOUT is None, reason="no klayout binary")
@pytest.mark.parametrize("pdk,kind", ALL)
def test_b8_deck_clean(tmp_path, pdk, kind):
    ly, top, _ = _draw(pdk, kind)
    _, hit = _deck(tmp_path, pdk, ly, top)
    assert hit - COVERAGE == set()


@pytest.mark.parametrize("pdk,kind", ALL)
def test_b9_one_net(pdk, kind):
    ly, top, _ = _draw(pdk, kind)
    l2n = pya.LayoutToNetlist(pya.RecursiveShapeIterator(ly, top, []))
    lmap = pdk_cells._layermap(pdk)
    regs = [l2n.make_layer(ly.find_layer(*lmap[f"{n} drawing"]), n) for n in STACK[pdk]]
    for r in regs:
        l2n.connect(r)
    for a, b in zip(regs, regs[1:]):
        l2n.connect(a, b)
    l2n.extract_netlist()
    nets = list(l2n.netlist().circuit_by_name(TOP).each_net())
    assert len(nets) == 1
