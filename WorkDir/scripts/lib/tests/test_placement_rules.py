"""
Legality contract L1-L7 (plan ilp_warmstart_acceptance §6), anchor rule, variant picker, PDK grid.

Hand-built layouts, nmos spacing x 0.2 / y 0.3 (gpdk090_device_rules.json), grid 0.005.
"""
import random

import pytest

from placement_rules import check_legal, mirror_anchors, pick_variants
from spacing import pdk_grid


def _b(*sizes):
    return {"device_type": "nmos_rvt", "variants": [
        {"main_bbox": {"x_min": 0.0, "y_min": 0.0, "x_max": w, "y_max": h}, "pin_positions": {}}
        for w, h in sizes]}


# Two pairs, two self nodes, three free blocks, multi-variant; one axis at x = 4.
PAIRED = {
    "1": _b((2.0, 1.0), (1.0, 2.0)), "2": _b((2.0, 1.0), (1.0, 2.0)),
    "3": _b((1.0, 1.0)), "4": _b((1.0, 1.0)),
    "5": _b((3.0, 1.0), (1.0, 3.0)), "6": _b((1.0, 2.0)),
    "7": _b((2.0, 1.0), (1.0, 2.0)), "8": _b((1.0, 1.0)), "9": _b((1.0, 1.0)),
}
SYM = [{"axis": "vertical", "pairs": [["1", "2"], ["3", "4"]], "self_symmetric": ["5", "6"]}]
LAYOUT = {
    "5": (2.5, 0.0),                       # centre 2.5 + 1.5 = 4
    "1": (1.9, 1.3), "2": (4.1, 1.3),      # 1.9 + 4.1 + 2 = 8; gap 0.2
    "6": (3.5, 2.6),                       # centre 4, between 3 and 4 in the same row
    "3": (2.3, 2.6), "4": (4.7, 2.6),      # 2.3 + 4.7 + 1 = 8; gap to 6 = 0.2 both sides
    "7": (0.0, 0.0), "8": (6.3, 0.0), "9": (6.3, 1.3),
}
V0 = {b: 0 for b in PAIRED}


def _rules(layout, vmap=V0, blocks=PAIRED, sym=SYM, anchors=(None, None)):
    return {v[:2] for v in check_legal(layout, vmap, blocks, sym, anchors)}


def test_legal_layout_has_no_violation():
    assert check_legal(LAYOUT, V0, PAIRED, SYM) == []


@pytest.mark.parametrize("moves, rule", [
    ({"8": (6.302, 0.0)}, "L2"),                         # 6.302 is not a multiple of 0.005
    ({"7": (-0.1, 0.0)}, "L3"),                          # x < 0
    ({"8": (15.0, 0.0)}, "L3"),                          # right edge 16 > U_x = 14 + 8*0.2 = 15.6
    ({"9": (6.3, 1.2)}, "L4"),                           # y gap to 8 = 0.2 < 0.3
    ({"4": (4.7, 2.605)}, "L5"),                         # partner not on the same y
    ({"4": (4.705, 2.6)}, "L5"),                         # not mirrored about x = 4
    ({"3": (4.7, 2.6), "4": (2.3, 2.6)}, "L5"),          # pair[0] on the right
    ({"1": (1.95, 1.3), "2": (4.05, 1.3)}, "L5"),        # partner gap 0.1 < 0.2
    ({"5": (2.505, 0.0)}, "L6"),                         # centre 4.005, axis 4
])
def test_one_broken_rule(moves, rule):
    assert _rules({**LAYOUT, **moves}) == {rule}


@pytest.mark.parametrize("vmap", [
    {**V0, "5": 2},                                      # only variants 0, 1
    {b: v for b, v in V0.items() if b != "8"},           # no variant given
    {**V0, "2": 1},                                      # partners 1 and 2 differ
])
def test_l1_variant(vmap):
    assert "L1" in _rules(LAYOUT, vmap)


def test_missing_block_is_a_violation():
    assert "L1" in _rules({b: p for b, p in LAYOUT.items() if b != "8"})


def test_l4_uses_the_chosen_variant():
    # 7 as 1x2 at (0, 0): x gap to 1 (from 1.9) = 0.9 -> legal; 5 as 1x3 at x 3.5 reaches y 3 -> overlaps 1, 2, 6
    assert _rules(LAYOUT, {**V0, "7": 1}) == set()
    assert "L4" in _rules({**LAYOUT, "5": (3.5, 0.0)}, {**V0, "5": 1})


# No pairs, no rails: block 1 (largest) anchors both axes. W = 6.2, H = 3.3.
FREE = {"1": _b((4.0, 2.0)), "2": _b((2.0, 1.0)), "3": _b((1.0, 1.0))}
FREE_POS = {"1": (0.0, 0.0), "2": (4.2, 0.0), "3": (0.0, 2.3)}
F0 = {"1": 0, "2": 0, "3": 0}


@pytest.mark.parametrize("pos, rules", [
    (FREE_POS, set()),                                                        # centre (2, 1): 2 <= 3.1, 1 <= 1.65
    ({"1": (2.2, 0.0), "2": (0.0, 0.0), "3": (5.2, 2.3)}, {"L7"}),            # x mirror: centre 4.2 > 3.1
    ({"1": (0.0, 1.3), "2": (4.2, 2.3), "3": (0.0, 0.0)}, {"L7"}),            # y mirror: centre 2.3 > 1.65
])
def test_l7_anchor(pos, rules):
    assert _rules(pos, F0, FREE, [], ("1", "1")) == rules
    assert _rules(pos, F0, FREE, []) == set()             # no anchors given: L7 not checked


def test_mirror_anchors():
    # (blocks, sym_groups, has_rail_pins) -> (x, y): conditions of the model rows mirror_x / mirror_y
    assert mirror_anchors(FREE, [], False) == ("1", "1")
    assert mirror_anchors(FREE, [], True) == ("1", None)          # rails break the y mirror
    assert mirror_anchors(PAIRED, SYM, True) == (None, None)      # pairs break the x mirror
    assert mirror_anchors(PAIRED, SYM, False) == (None, "5")      # smallest-variant area 3 is the largest
    only_self = [{"axis": "vertical", "pairs": [], "self_symmetric": ["1"]}]
    assert mirror_anchors(FREE, only_self, True) == ("2", None)   # self node 1 skipped in x
    assert mirror_anchors(FREE, only_self, False) == ("2", "1")   # but not in y
    assert mirror_anchors({"1": FREE["1"]}, [], False) == (None, None)


def test_pick_variants_reaches_all_and_keeps_partners_equal():
    seen = {b: set() for b in PAIRED}
    for seed in range(200):
        vm = pick_variants(PAIRED, SYM, random.Random(seed))
        assert set(vm) == set(PAIRED)
        assert vm["1"] == vm["2"] and vm["3"] == vm["4"]
        for b, k in vm.items():
            seen[b].add(k)
    # chance that one of two variants is never drawn in 200 seeds: 2 * 0.5**200
    assert seen == {b: set(range(len(blk["variants"]))) for b, blk in PAIRED.items()}


def test_pick_variants_is_seeded():
    assert (pick_variants(PAIRED, SYM, random.Random(7))
            == pick_variants(PAIRED, SYM, random.Random(7)))


def test_pdk_grid():
    assert pdk_grid("gpdk090_simple_tech") == 0.005    # gpdk090_tech_simple.json manufacturing_grid
    assert pdk_grid("sky130A") == 0.005                # pdk/sky130/pdk.json grid
    with pytest.raises(KeyError):
        pdk_grid("unknown")
