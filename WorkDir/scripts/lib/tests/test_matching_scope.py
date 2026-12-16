"""
021_hierarchyOrder: which round owns the members of a matched group (plan
hierarchical_placement.md, decisions D3, D10).

Sources of expected values:
  [D10]  plan decision D10: a group inside one instance keeps that owner; a group spanning
         instances is split (current_mirror, cascode_current_mirror, level_shifter and the
         digital types: every block keeps its own instance) or lifted (every other type: all
         members go to the lowest common ancestor of their instances).
  [NET]  the netlist text + the Eick scm rule (knowledge/symmetry_detection.md: diode, outputs
         on the same gate and source): sky20 bias mirror = gate nbias, diode xmb3, source vss,
         outputs x1.xm5, x1.xm7, x2.xm5, x2.xm7.
  [GOLD] data/golden_flat_sky01.json: groups and symmetry_constraints of 013 on sky130A, seed 42, frozen
         2026-12-16; sky01 is clean in the PDK's KLayout DRC and LVS decks (test_klayout_oracle K1/K2).
         a11 has no golden until OPEN-065 (LVS mismatch) is fixed.
"""
import importlib.util
import json
from pathlib import Path

import pytest

_SCRIPTS = Path(__file__).resolve().parents[2]
_NETLISTS = _SCRIPTS.parent / "#Netlists"
_DATA = Path(__file__).resolve().parent / "data"


def _load(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, _SCRIPTS / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


g013 = _load("g013", "013_deviceGenerator.py")
g021 = _load("g021", "021_hierarchyOrder.py")


# --- 9. split / lift on hand-made groups [D10] ---------------------------------------------

def _owners(insts: list, groups: list, policy=None) -> dict:
    blocks = [{"block_id": i, "inst": n} for i, n in enumerate(insts)]
    owner = g021.assign_owners(blocks, groups, g021.SPANNING_POLICY if policy is None else policy)
    return {insts[b]: o for b, o in owner.items()}


def _group(topology_type: str, bids: list) -> dict:
    return {"group_id": 0, "topology_type": topology_type, "block_ids": bids}


def test_mirror_spanning_instances_is_split():
    insts = ["a.m1", "a.m2", "b.m1", "m9"]
    assert _owners(insts, [_group("current_mirror", [0, 1, 2, 3])]) == \
        {"a.m1": "a", "a.m2": "a", "b.m1": "b", "m9": ""}


def test_diff_pair_spanning_instances_is_lifted():
    insts = ["a.x.m1", "a.y.m1"]
    assert _owners(insts, [_group("diff_pair", [0, 1])]) == {"a.x.m1": "a", "a.y.m1": "a"}


def test_digital_spanning_instances_is_split():
    insts = ["a.m1", "b.m1"]
    assert _owners(insts, [_group("cross_coupled", [0, 1])]) == {"a.m1": "a", "b.m1": "b"}


def test_group_inside_one_instance_is_untouched():
    insts = ["a.m1", "a.m2"]
    assert _owners(insts, [_group("current_mirror", [0, 1])]) == {"a.m1": "a", "a.m2": "a"}


def test_type_missing_from_the_policy_is_lifted():
    insts = ["a.m1", "b.m1"]
    assert _owners(insts, [_group("paired_symmetric", [0, 1])]) == {"a.m1": "", "b.m1": ""}


def test_policy_is_editable():
    insts = ["a.x.m1", "a.y.m1"]
    assert _owners(insts, [_group("diff_pair", [0, 1])], {"diff_pair": "split"}) == \
        {"a.x.m1": "a.x", "a.y.m1": "a.y"}


# --- 10. sky20 bias mirror stays split [NET], [D10] ----------------------------------------

@pytest.fixture(scope="module")
def sky20():
    return g021.run(g013.run(str(_NETLISTS / "sky20_ina_2opamp.sp"), 42, pdk="sky130A"))


def test_sky20_bias_mirror_split(sky20):
    inst = {b["block_id"]: b["inst"] for b in sky20["blocks"]}
    owner = {inst[int(b)]: o for b, o in sky20["hierarchy"]["block_owner"].items()}
    mirror = next(g for g in sky20["groups"] if "x1.xm5" in {inst[b] for b in g["block_ids"]})
    assert {inst[b] for b in mirror["block_ids"]} == {"x1.xm5", "x1.xm7", "x2.xm5", "x2.xm7", "xmb3"}
    assert mirror["topology_type"] == "current_mirror"
    assert {n: owner[n] for n in ("x1.xm5", "x1.xm7", "x2.xm5", "x2.xm7", "xmb3")} == \
        {"x1.xm5": "x1", "x1.xm7": "x1", "x2.xm5": "x2", "x2.xm7": "x2", "xmb3": ""}
    assert {owner[n] for n in ("x1.xm1", "x1.xm2", "x1.xm3", "x1.xm4")} == {"x1"}


# --- 11. digital groups across instances are split [D10] ------------------------------------

def test_sky21_nor_latch_and_a08_nand_split():
    sky21 = g021.run(g013.run(str(_NETLISTS / "sky21_sar_comparator.sp"), 42, pdk="sky130A"))
    own = {b: o for b, o in sky21["hierarchy"]["block_owner"].items()}
    inst = {str(b["block_id"]): b["inst"] for b in sky21["blocks"]}
    assert {inst[b]: o for b, o in own.items() if inst[b].startswith("x4.")} == \
        {i: i.rsplit(".", 1)[0] for i in inst.values() if i.startswith("x4.")}
    a08 = g021.run(g013.run(str(_NETLISTS / "a08_comparator1.sp"), 42))
    inst = {str(b["block_id"]): b["inst"] for b in a08["blocks"]}
    assert {inst[b]: o for b, o in a08["hierarchy"]["block_owner"].items() if ".xi2." in inst[b]} == \
        {i: i.rsplit(".", 1)[0] for i in inst.values() if ".xi2." in i}


# --- 13. flat netlists: generators unchanged [GOLD] -----------------------------------------

@pytest.mark.parametrize("name, make", [
    ("sky01", lambda: g013.run(str(_NETLISTS / "sky01_ota1.sp"), 42, pdk="sky130A")),
])
def test_flat_netlist_groups_equal_master(name, make):
    gold = json.loads((_DATA / f"golden_flat_{name}.json").read_text())
    data = json.loads(json.dumps(make()))
    assert data["groups"] == gold["groups"]
    assert data["symmetry_constraints"] == gold["symmetry_constraints"]


# --- 10b. a split mirror part is grouped again inside its round [NET], [D10] -----------------

def test_sky20_round_groups_hold_the_mirror_part(sky20):
    inst = {b["block_id"]: b["inst"] for b in sky20["blocks"]}
    rounds = {r["subckt"]: r for r in sky20["hierarchy"]["rounds"]}
    opamp = {frozenset(inst[b] for b in g["block_ids"]): g["topology_type"] for g in rounds["miller_opamp"]["groups"]}
    assert opamp[frozenset({"x1.xm5", "x1.xm7"})] == "current_mirror"
    assert opamp[frozenset({"x1.xm1", "x1.xm2"})] == "diff_pair"
    top = [frozenset(inst[b] for b in g["block_ids"]) for g in rounds["ina_2opamp"]["groups"]]
    assert not any(n.startswith("x") and "." in n for g in top for n in g)
