"""
lib/route_reserve: routing room inside a child subckt (plan hierarchical_placement.md, P3, D7).

Sources of expected values:
  [PDK]  pdk/sky130/pdk.json tracks: pitch 0.28, width 0.14 (gpdk090 metal M2: the same).
  [HAND] hand calculation shown in the comment; rectangles are (x_min, y_min, x_max, y_max).
"""
import pytest

import route_reserve

PITCH, WIDTH = 0.28, 0.14     # [PDK]


def _approx_rects(got, want):
    assert len(got) == len(want)
    for g, w in zip(sorted(got), sorted(want)):
        assert g == pytest.approx(w)


# --- 21. margin method [PDK], [HAND] ---------------------------------------------------------

def test_margin_counts_nets_that_leave_the_block():
    # block 0 on n1..n4: n1 to block 1, n2 to block 2, n3 a port of the round, n4 only block 0
    nets = [{"net_id": "n1", "pins": ["B0_P0", "B1_P0"]},
            {"net_id": "n2", "pins": ["B0_P1", "B2_P0"]},
            {"net_id": "n3", "pins": ["B0_P2"]},
            {"net_id": "n4", "pins": ["B0_P3"]}]
    margins = route_reserve.block_margins(nets, ports={"n3"}, pitch=PITCH)
    assert margins[0] == pytest.approx(3 * 0.28)       # k = 3 -> 0.84
    assert margins[1] == pytest.approx(0.28)


def test_inflate_reserves_two_margins_and_keeps_the_device_at_the_origin():
    block = {"variants": [{"main_bbox": {"x_min": 0.0, "y_min": 0.0, "x_max": 4.0, "y_max": 2.0},
                           "pin_positions": {"P0": {"x": 2.0, "y": 0.0}}}]}
    route_reserve.inflate(block, 0.84)
    bb = block["variants"][0]["main_bbox"]
    assert (bb["x_max"] - bb["x_min"], bb["y_max"] - bb["y_min"]) == pytest.approx((5.68, 3.68))
    assert block["variants"][0]["pin_positions"]["P0"] == {"x": 2.0, "y": 0.0}
    assert block["reserve_margin"] == pytest.approx(0.84)


def test_deflate_gives_back_the_device_box():
    entry = {"main_bbox": {"x_min": 10.0, "y_min": 5.0, "x_max": 15.68, "y_max": 8.68}}
    route_reserve.deflate(entry, 0.84)
    assert entry["main_bbox"] == pytest.approx({"x_min": 10.84, "y_min": 5.84, "x_max": 14.84, "y_max": 7.84})
    assert entry["reserve_margin"] == pytest.approx(0.84)


# --- 22. rectangles method [PDK], [HAND] -------------------------------------------------------

def test_l_route_horizontal_leg_first():
    # A 4x2 at (0,0), B 3x5 at (6,0); pins A (4,1), B (6,3); half width 0.07
    _approx_rects(route_reserve.l_route((4, 1), (6, 3), WIDTH),
                  [(3.93, 0.93, 6.07, 1.07), (5.93, 0.93, 6.07, 3.07)])


def test_reserve_drops_the_part_inside_the_devices():
    devices = [(0, 0, 4, 2), (6, 0, 9, 5)]
    _approx_rects(route_reserve.reserve(devices, [[(4, 1), (6, 3)]], WIDTH),
                  [(4, 0.93, 6, 1.07), (5.93, 0.93, 6, 3.07)])


def test_mst_joins_three_pins_with_two_shortest_edges():
    # (0,0), (10,0), (1,1): Manhattan 10, 2, 10 -> edges (0,2) and (0,1) [or (2,1), same length 10]
    edges = route_reserve.mst_edges([(0, 0), (10, 0), (1, 1)])
    assert len(edges) == 2
    assert (0, 2) in edges or (2, 0) in edges


# --- 23. a net inside one block reserves nothing [HAND] ---------------------------------------

def test_net_inside_one_block_reserves_nothing():
    assert route_reserve.reserve([(0, 0, 4, 2)], [[(1, 1), (3, 1)]], WIDTH) == []


def test_inflate_leaves_pin_access_and_deflate_moves_every_pin():
    # [HAND] margin 0.5: access segments stay; after placement the device moves from the
    # inflated corner (10,5) by (0.5,0.5): rect pin (11,5)-(12,5.2) -> (11.5,5.5)-(12.5,5.7),
    # point pin (12,6.5) -> (12.5,7)
    block = {"variants": [{"main_bbox": {"x_min": 0.0, "y_min": 0.0, "x_max": 4.0, "y_max": 2.0},
                           "pin_access": {"P1": {"segs": [[1.0, 0.0, 3.0, 0.0]]}}}]}
    route_reserve.inflate(block, 0.5)
    assert block["variants"][0]["pin_access"]["P1"]["segs"] == [[1.0, 0.0, 3.0, 0.0]]
    entry = {"main_bbox": {"x_min": 10.0, "y_min": 5.0, "x_max": 15.0, "y_max": 8.0},
             "pins": {"P1": {"x_min": 11.0, "y_min": 5.0, "x_max": 12.0, "y_max": 5.2},
                      "P2": {"x": 12.0, "y": 6.5}}}
    route_reserve.deflate(entry, 0.5)
    assert entry["pins"]["P1"] == pytest.approx({"x_min": 11.5, "y_min": 5.5, "x_max": 12.5, "y_max": 5.7})
    assert entry["pins"]["P2"] == pytest.approx({"x": 12.5, "y": 7.0})
