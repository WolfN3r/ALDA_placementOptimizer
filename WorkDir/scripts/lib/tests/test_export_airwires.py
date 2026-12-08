"""
export_gds.airwire_edges: the airwires of one net = a minimum spanning tree over its pin
centres, one edge per 2-point path (klayout_plugin A5; tests approved 2026-12-08, written
before the implementation).

Sources of expected values (never the code under test), all by hand:
  [MST] a spanning tree of n points has n - 1 edges and the smallest total length;
        for (0,0), (4,0), (4,3) the edges are 4 and 3 (total 7), the diagonal is 5
"""
import importlib.util
import math
from pathlib import Path

_WORKDIR = Path(__file__).resolve().parents[3]


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


export_gds = _load("export_gds_airwires", _WORKDIR / "pdk" / "export_gds.py")
TOL = 1e-9


def _edges(points):
    return {frozenset(e) for e in export_gds.airwire_edges(points)}


def _lengths(points):
    return sorted(math.dist(a, b) for a, b in export_gds.airwire_edges(points))


def test_right_angle_takes_the_two_legs():
    """[MST] (0,0)-(4,0) and (4,0)-(4,3), total 7; not the 5-long diagonal."""
    pts = [(0.0, 0.0), (4.0, 0.0), (4.0, 3.0)]
    assert _edges(pts) == {frozenset({(0.0, 0.0), (4.0, 0.0)}), frozenset({(4.0, 0.0), (4.0, 3.0)})}
    assert abs(sum(_lengths(pts)) - 7.0) < TOL


def test_points_on_a_line_in_any_order():
    """[MST] x = 6, 0, 5, 1 on one line: neighbours joined, edges 1, 4, 1."""
    pts = [(6.0, 2.0), (0.0, 2.0), (5.0, 2.0), (1.0, 2.0)]
    assert _lengths(pts) == [1.0, 1.0, 4.0]
    assert _edges(pts) == {frozenset({(0.0, 2.0), (1.0, 2.0)}), frozenset({(1.0, 2.0), (5.0, 2.0)}),
                           frozenset({(5.0, 2.0), (6.0, 2.0)})}


def test_one_pin_no_edge_two_pins_one_edge():
    """[MST] n - 1 edges."""
    assert export_gds.airwire_edges([(1.0, 1.0)]) == []
    assert _edges([(1.0, 1.0), (3.0, 2.0)]) == {frozenset({(1.0, 1.0), (3.0, 2.0)})}
