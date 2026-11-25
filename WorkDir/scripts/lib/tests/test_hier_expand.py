"""
lib/hier_placer: expanding a placed macro back into its child blocks (plan
hierarchical_placement.md, P2), and the single-round case of 101.

Sources of expected values:
  [HAND] hand calculation: child = A 4 x 2 at (0, 0), B 3 x 5 at (6, 1), macro box 9 x 6,
         placed by the parent with its lower-left corner at (10, 5).
  [LEF]  LEF/DEF orientations (plan Q5); a member's orientation is composed with the macro's.
  [OLD]  101's flat path on the same input (plan test 20: one round = today's run).
"""
import copy
import importlib.util
import random
from pathlib import Path

import pytest

import hier_placer

_SCRIPTS = Path(__file__).resolve().parents[2]
_NETLISTS = _SCRIPTS.parent / "#Netlists"


def _bb(x0, y0, x1, y1):
    return {"x_min": x0, "y_min": y0, "x_max": x1, "y_max": y1}


LAYOUT = {"w": 9, "h": 6, "placed": {
    "A": {"main_bbox": _bb(0, 0, 4, 2), "orient": "R0"},
    "B": {"main_bbox": _bb(6, 1, 9, 6), "orient": "R180"},
}}


# --- 19. one level [HAND], [LEF] ---------------------------------------------------------------

@pytest.mark.parametrize("orient, a, b", [
    ("R0",   (10, 5), (16, 6)),
    ("MY",   (15, 5), (10, 6)),
    ("MX",   (10, 9), (16, 5)),
    ("R180", (15, 9), (10, 5)),
])
def test_expand_positions(orient, a, b):
    out = hier_placer.expand(LAYOUT, 10, 5, orient)
    ll = lambda k: (out[k]["main_bbox"]["x_min"], out[k]["main_bbox"]["y_min"])
    assert ll("A") == pytest.approx(a) and ll("B") == pytest.approx(b)
    assert out["A"]["main_bbox"]["x_max"] - out["A"]["main_bbox"]["x_min"] == pytest.approx(4)
    assert out["B"]["main_bbox"]["y_max"] - out["B"]["main_bbox"]["y_min"] == pytest.approx(5)


def test_member_orientation_is_composed():
    out = hier_placer.expand(LAYOUT, 10, 5, "MY")
    assert out["A"]["orient"] == "MY"
    assert out["B"]["orient"] == "MX"


@pytest.mark.parametrize("outer, inner, result", [
    ("R0", "MX", "MX"), ("MX", "MX", "R0"), ("MX", "MY", "R180"), ("R180", "MY", "MX"),
])
def test_compose(outer, inner, result):
    assert hier_placer.compose(outer, inner) == result


def test_pins_are_transformed():
    layout = {"w": 9, "h": 6, "placed": {"A": {"main_bbox": _bb(0, 0, 4, 2), "pins": {"P1": {"x": 1, "y": 1}}}}}
    out = hier_placer.expand(layout, 10, 5, "MY")
    assert (out["A"]["pins"]["P1"]["x"], out["A"]["pins"]["P1"]["y"]) == pytest.approx((18, 6))


# --- 20. a single round runs today's path unchanged [OLD] ------------------------------------

def _load(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, _SCRIPTS / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_single_round_equals_old_path():
    g011 = _load("g011", "011_netlisBlocksGenerator.py")
    g021 = _load("g021", "021_hierarchyOrder.py")
    opt = _load("opt101", "101_placementOptimizer.py")
    opt.RUN_MODE, opt.TOPOLOGY, opt.OPTIMIZER = "user", "SequencePairTopology", "SimulatedAnnealingOptimizer"
    data = g021.run(g011.run(str(_NETLISTS / "a11_five_transistor_ota.sp"), 42))
    assert len(data["hierarchy"]["rounds"]) == 1
    random.seed(42)   # SA and the sequence-pair seed use the global random module
    old = opt.optimize(copy.deepcopy({k: v for k, v in data.items() if k != "hierarchy"}))
    random.seed(42)
    new = opt.run(copy.deepcopy(data))
    pos = lambda r: {k: v.get("main_bbox") for k, v in r["placement"]["placed_blocks"].items()}  # rails: None
    assert pos(new) == pos(old)
