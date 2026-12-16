"""
lib/hier_placer: a placed child subckt as one macro block (plan hierarchical_placement.md, P2).

Sources of expected values:
  [HAND] hand calculation, child = A 4 x 2 at (0, 0), B 3 x 5 at (6, 1) (lower-left corners).
  [PDK]  pdk/sky130A/gaps_sky130A.json block_gap: p_ring|p_ring 0.38, p_ring|n_ring 0.30,
         n_ring|n_ring 1.27 (@n_ring|var), p_ring|cap 1.14, n_ring|cap 1.14 (@p_ring|cap).
  [LEF]  LEF/DEF orientations (plan Q5): MX flips about the x-axis (y -> H - y),
         MY about the y-axis (x -> W - x), R180 = both.
"""
import pytest

import hier_placer
from spacing import compute_block_spacing

TOL = 1e-9


def _bb(x0, y0, x1, y1):
    return {"x_min": x0, "y_min": y0, "x_max": x1, "y_max": y1}


CHILD = {"A": {"main_bbox": _bb(0, 0, 4, 2)}, "B": {"main_bbox": _bb(6, 1, 9, 6)}}


# --- 14. macro box [HAND] -----------------------------------------------------------------

def test_macro_box_is_the_contour_bbox():
    w, h, placed = hier_placer.normalize({k: dict(v) for k, v in CHILD.items()})
    assert (w, h) == (9, 6)
    assert placed["B"]["main_bbox"] == _bb(6, 1, 9, 6)


def test_macro_box_is_shifted_to_the_origin():
    shifted = {k: {"main_bbox": {a: v["main_bbox"][a] + (2 if a[0] == "x" else 3) for a in v["main_bbox"]}}
               for k, v in CHILD.items()}
    w, h, placed = hier_placer.normalize(shifted)
    assert (w, h) == (9, 6)
    assert placed["A"]["main_bbox"] == _bb(0, 0, 4, 2)


# --- 15. spacing = worst case over the members [PDK] ---------------------------------------

@pytest.mark.parametrize("other, gap", [
    ("sky130A:p_ring", 0.38),
    ("sky130A:n_ring", 1.27),
    ("sky130A:cap", 1.14),
])
def test_macro_spacing_worst_case(other, gap):
    macro = {"spacing_key": hier_placer.macro_spacing_key(["sky130A:p_ring", "sky130A:n_ring"])}
    s = compute_block_spacing(macro, {"spacing_key": other})
    assert s.x_spacing == pytest.approx(gap) and s.y_spacing == pytest.approx(gap)


def test_macro_to_macro_spacing_worst_case():
    a = {"spacing_key": hier_placer.macro_spacing_key(["sky130A:p_ring", "sky130A:n_ring"])}
    b = {"spacing_key": hier_placer.macro_spacing_key(["sky130A:p_ring", "sky130A:cap"])}
    assert compute_block_spacing(a, b).x_spacing == pytest.approx(1.14)


def test_nested_macro_keys_are_flattened():
    inner = hier_placer.macro_spacing_key(["sky130A:p_ring", "sky130A:n_ring"])
    assert hier_placer.macro_spacing_key([inner, "sky130A:p_ring"]) == inner


# --- 16. port pins under each orientation [HAND], [LEF] -------------------------------------

@pytest.mark.parametrize("orient, out, inp", [
    ("R0",   (1, 1), (7.5, 5)),
    ("MY",   (8, 1), (1.5, 5)),
    ("MX",   (1, 5), (7.5, 1)),
    ("R180", (8, 5), (1.5, 1)),
])
def test_port_pin_orientation(orient, out, inp):
    # A pin `out` at A-local (1, 1) -> (1, 1); B pin `in` at B-local (1.5, 4) -> (7.5, 5)
    assert hier_placer.orient_point(1, 1, 9, 6, orient) == pytest.approx(out)
    assert hier_placer.orient_point(7.5, 5, 9, 6, orient) == pytest.approx(inp)


# --- 17. a port net on two child blocks -> centroid [HAND] -----------------------------------

def test_port_pin_is_the_centroid():
    assert hier_placer.port_pin([(1, 1), (7.5, 5)]) == pytest.approx((4.25, 3))


# --- 18. variants [HAND] ----------------------------------------------------------------------

def test_one_layout_gives_four_orientations():
    vs = hier_placer.macro_variants([{"w": 9, "h": 6, "pins": {"out": (1, 1)}}])
    assert [v["macro"]["orient"] for v in vs] == ["R0", "MX", "MY", "R180"]
    assert all(v["main_bbox"] == _bb(0, 0, 9, 6) for v in vs)
    assert vs[2]["pin_positions"]["out"] == {"x": 8, "y": 1}
    assert [v["is_used"] for v in vs] == [True, False, False, False]


def test_identical_layouts_are_kept_once():
    layout = {"w": 9, "h": 6, "pins": {"out": (1, 1)}}
    assert len(hier_placer.macro_variants([layout, dict(layout)])) == 4


def test_layouts_of_other_size_add_variants():
    vs = hier_placer.macro_variants([{"w": 9, "h": 6, "pins": {}}, {"w": 6, "h": 9, "pins": {}}])
    assert len(vs) == 8
    assert {v["macro"]["layout"] for v in vs} == {0, 1}


# --- 12b. nets cut by lifting become macro ports [HAND] ---------------------------------------

def test_boundary_nets_include_cut_nets():
    # instance a: a.m1 = block 0 on n1, n2; a.m2 = block 1 on n2, n3, lifted to TOP
    nets = [{"net_id": "n1", "pins": ["B0_P0"]},
            {"net_id": "n2", "pins": ["B0_P1", "B1_P0"]},
            {"net_id": "n3", "pins": ["B1_P1"]}]
    assert hier_placer.boundary_nets(nets, {0}) == {"n2"}
