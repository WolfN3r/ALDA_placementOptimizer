"""
drc_rules (klayout_plugin A3 step 6): a KLayout DRC deck recorded as a rule table, and the
table evaluated on a cell in this Python (pya Region checks) instead of running the deck.

Table row (record / hand-made here):
  {"rule", "check", "layer": tree, "other": tree | None, "value": float | None, "metric": str | None}
  tree: {"input": "1/0"} or {"op": "or" | "and" | "not" | "interacting" | ..., "self": tree, "args": [...]}
  check "output": the derived layer itself is the violation when it is not empty.
API: record(deck, vars) -> table; split(table) -> (rules, skipped); violations(rules, layout, cell) -> {rule}.

Sources of expected values (never the code under test), all by hand on 1 µm boxes:
  [KL]  KLayout DRC reference: space/width/separation/enclosing flag a distance below the value
        (equal passes); euclidian measures corner to corner, projection only between edges whose
        projections overlap; one merged polygon has no space to itself.
"""
import importlib.util
import math
import shutil
import sys
from pathlib import Path

import pya
import pytest

_PDK_DIR = Path(__file__).resolve().parents[3] / "pdk"
sys.path.insert(0, str(_PDK_DIR))
_spec = importlib.util.spec_from_file_location("drc_rules", _PDK_DIR / "drc_rules.py")
drc_rules = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(drc_rules)

needs_klayout = pytest.mark.skipif(shutil.which("klayout") is None, reason="klayout binary not on PATH")

L1, L2 = {"input": "1/0"}, {"input": "2/0"}


def _row(rule, check, layer, value=None, metric="euclidian", other=None):
    return {"rule": rule, "check": check, "layer": layer, "other": other, "value": value, "metric": metric}


def _cell(**boxes):
    """Layout with one top cell; boxes: l1=[(x1, y1, x2, y2), ...], l2=[...] in µm."""
    ly = pya.Layout()
    ly.dbu = 0.001
    top = ly.create_cell("TOP")
    for name, rects in boxes.items():
        li = ly.layer(int(name[1:]), 0)
        for r in rects:
            top.shapes(li).insert(pya.DBox(*r))
    return ly, top


def _check(rows, **boxes):
    rules, skipped = drc_rules.split(rows)
    ly, top = _cell(**boxes)
    return drc_rules.violations(rules, ly, top)


# --- recorder --------------------------------------------------------------------

def _deck(tmp_path, text):
    p = tmp_path / "t.drc"
    p.write_text("source($input, $top_cell) if $input\nreport('t', $report) if $report\n" + text)
    return str(p)


@needs_klayout
def test_record_space_on_or(tmp_path):
    """1: a.or(b).space(0.27, euclidian).output("r.1") -> one row, layer tree or(1/0, 2/0)."""
    deck = _deck(tmp_path, "a = polygons(1, 0)\nb = polygons(2, 0)\n"
                           "a.or(b).space(0.27, euclidian).output('r.1', 'r.1 : 0.27um')\n")
    rows = [r for r in drc_rules.record(deck, {}) if r["rule"] == "r.1"]
    assert len(rows) == 1
    r = rows[0]
    assert r["check"] == "space" and r["value"] == pytest.approx(0.27) and r["metric"] == "euclidian"
    assert r["layer"] == {"op": "or", "self": L1, "args": [L2]}


@needs_klayout
def test_record_if_branch_resolved(tmp_path):
    """2: a rule inside `if $flag == "true"` is absent when flag=false; the other one stays."""
    deck = _deck(tmp_path, "a = polygons(1, 0)\n"
                           "a.width(0.84, euclidian).output('r.1', 'r.1')\n"
                           "if $flag == 'true'\n  a.space(0.5, euclidian).output('r.2', 'r.2')\nend\n")
    names = {r["rule"] for r in drc_rules.record(deck, {"flag": "false"})}
    assert "r.1" in names and "r.2" not in names


@needs_klayout
def test_record_enclosing_other_layer(tmp_path):
    """3: a.enclosing(b, 0.18) -> row with other = tree of b."""
    deck = _deck(tmp_path, "a = polygons(1, 0)\nb = polygons(2, 0)\n"
                           "a.enclosing(b, 0.18, euclidian).output('r.3', 'r.3')\n")
    r = next(r for r in drc_rules.record(deck, {}) if r["rule"] == "r.3")
    assert r["check"] == "enclosing" and r["value"] == pytest.approx(0.18)
    assert r["layer"] == L1 and r["other"] == L2


# --- evaluator ---------------------------------------------------------------------

def test_space_below_and_at_value():
    """4: [KL] two boxes on 1/0, gap 0.26 < 0.27 -> violated; gap 0.27 -> clean."""
    rows = [_row("r.1", "space", L1, 0.27)]
    assert _check(rows, l1=[(0, 0, 1, 1), (1.26, 0, 2.26, 1)]) == {"r.1"}
    assert _check(rows, l1=[(0, 0, 1, 1), (1.27, 0, 2.27, 1)]) == set()


def test_touching_boxes_merge():
    """5: [KL] boxes touching at gap 0 are one polygon -> no space violation."""
    assert _check([_row("r.1", "space", L1, 0.27)], l1=[(0, 0, 1, 1), (1, 0, 2, 1)]) == set()


def test_space_on_derived_or():
    """6: 1/0 box and 2/0 box at 0.26: space on 1/0|2/0 violated, space on 1/0 alone clean."""
    boxes = {"l1": [(0, 0, 1, 1)], "l2": [(1.26, 0, 2.26, 1)]}
    assert _check([_row("r.or", "space", {"op": "or", "self": L1, "args": [L2]}, 0.27)], **boxes) == {"r.or"}
    assert _check([_row("r.1", "space", L1, 0.27)], **boxes) == set()


def test_separation():
    """7: [KL] 1/0 to 2/0 at 0.33 < 0.34 -> violated; at 0.34 -> clean."""
    rows = [_row("r.sep", "separation", L1, 0.34, other=L2)]
    assert _check(rows, l1=[(0, 0, 1, 1)], l2=[(1.33, 0, 2.33, 1)]) == {"r.sep"}
    assert _check(rows, l1=[(0, 0, 1, 1)], l2=[(1.34, 0, 2.34, 1)]) == set()


def test_enclosing():
    """8: [KL] outer 2x2 box (1/0), inner box (2/0) inset 0.17 < 0.18 -> violated; inset 0.18 -> clean."""
    rows = [_row("r.enc", "enclosing", L1, 0.18, other=L2)]
    assert _check(rows, l1=[(0, 0, 2, 2)], l2=[(0.17, 0.17, 1.83, 1.83)]) == {"r.enc"}
    assert _check(rows, l1=[(0, 0, 2, 2)], l2=[(0.18, 0.18, 1.82, 1.82)]) == set()


def test_width():
    """9: [KL] box 0.83 wide < 0.84 -> violated; 0.84 wide -> clean."""
    rows = [_row("r.w", "width", L1, 0.84)]
    assert _check(rows, l1=[(0, 0, 0.83, 2)]) == {"r.w"}
    assert _check(rows, l1=[(0, 0, 0.84, 2)]) == set()


def test_metric_euclidian_vs_projection():
    """10: [KL] boxes corner to corner, offset 0.2 in x and y: distance sqrt(0.08) = 0.283 < 0.3
    -> euclidian violated; their projections do not overlap -> projection clean."""
    assert math.sqrt(0.2 ** 2 + 0.2 ** 2) < 0.3
    boxes = {"l1": [(0, 0, 1, 1), (1.2, 1.2, 2.2, 2.2)]}
    assert _check([_row("r.e", "space", L1, 0.3, metric="euclidian")], **boxes) == {"r.e"}
    assert _check([_row("r.p", "space", L1, 0.3, metric="projection")], **boxes) == set()


def test_interacting():
    """11: space 0.27 on 1/0.interacting(2/0), two 1/0 boxes 0.2 apart: one touching 2/0 -> only
    that box is in the layer -> clean; both touching -> violated."""
    rows = [_row("r.i", "space", {"op": "interacting", "self": L1, "args": [L2]}, 0.27)]
    l1 = [(0, 0, 1, 1), (1.2, 0, 2.2, 1)]
    assert _check(rows, l1=l1, l2=[(0.2, 0.2, 0.5, 0.5)]) == set()
    assert _check(rows, l1=l1, l2=[(0.2, 0.2, 0.5, 0.5), (1.5, 0.2, 1.8, 0.5)]) == {"r.i"}


def test_output_of_derived_layer():
    """12: output of 1/0 - 2/0: 2/0 covers 1/0 -> empty -> clean; covers half -> violation."""
    rows = [_row("r.o", "output", {"op": "not", "self": L1, "args": [L2]}, metric=None)]
    assert _check(rows, l1=[(0, 0, 1, 1)], l2=[(-0.1, -0.1, 1.1, 1.1)]) == set()
    assert _check(rows, l1=[(0, 0, 1, 1)], l2=[(0, 0, 0.5, 1)]) == {"r.o"}


def test_unsupported_rule_is_skipped():
    """13: a row with an op or check the evaluator does not know is listed as skipped, not
    evaluated (so never reported clean by mistake)."""
    rows = [_row("r.1", "space", L1, 0.27),
            _row("r.edge", "width", {"op": "second_edges", "self": L1, "args": []}, 0.001),
            _row("r.grid", "ongrid", L1, 0.005)]
    rules, skipped = drc_rules.split(rows)
    assert [r["rule"] for r in rules] == ["r.1"]
    assert {r["rule"] for r in skipped} == {"r.edge", "r.grid"}
