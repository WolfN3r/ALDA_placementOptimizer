"""
021_hierarchyOrder: placement rounds of a hierarchical netlist (plan hierarchical_placement.md, P1).

Sources of expected values:
  [NET]  the netlist text in WorkDir/#Netlists: rounds = unique subckts in post-order of a DFS
         from the top subckt (the last .subckt), children in body order; the representative is
         the first instance in that order; own blocks = devices whose instance path is the
         representative's (spice_parser / 011 flatten X-instances as "<inst>.<device>", lowercase).
  [D10]  plan decision D10: a group spanning instances is split (mirrors, digital) or lifted
         (every other type) to the lowest common ancestor; empty rounds are skipped.
  [D2]   plan decision D2: the round key is the subckt name; an instance whose devices differ
         from the representative's gives a warning.
"""
import importlib.util
import logging
from pathlib import Path

import pytest

_SCRIPTS = Path(__file__).resolve().parents[2]
_NETLISTS = _SCRIPTS.parent / "#Netlists"


def _load(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, _SCRIPTS / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


g011 = _load("g011", "011_netlisBlocksGenerator.py")
g012 = _load("g012", "012_pdkDeviceGenerator.py")
g021 = _load("g021", "021_hierarchyOrder.py")


def _sky(path) -> dict:
    return g021.run(g012.run(str(path), 42, pdk_name="sky130"))


@pytest.fixture(scope="module")
def sky20():
    return _sky(_NETLISTS / "sky20_ina_2opamp.sp")


@pytest.fixture(scope="module")
def sky21():
    return _sky(_NETLISTS / "sky21_sar_comparator.sp")


@pytest.fixture(scope="module")
def sky22():
    return _sky(_NETLISTS / "sky22_biquad_tt.sp")


@pytest.fixture(scope="module")
def a08():
    return g021.run(g011.run(str(_NETLISTS / "a08_comparator1.sp"), 42))


def _rounds(data) -> dict:
    return {r["subckt"]: r for r in data["hierarchy"]["rounds"]}


def _own(data, subckt) -> set:
    inst = {b["block_id"]: b["inst"] for b in data["blocks"]}
    return {inst[b] for b in _rounds(data)[subckt]["own_block_ids"]}


# --- 1. round order [NET] -----------------------------------------------------------

def test_round_order(sky20, sky21, sky22, a08):
    order = lambda d: [r["subckt"] for r in d["hierarchy"]["rounds"]]
    assert order(sky20) == ["miller_opamp", "ina_2opamp"]
    assert order(sky21) == ["comp_core", "comp_buffer", "nor2", "nor_latch", "sar_comparator"]
    assert order(sky22) == ["fd_core", "cmfb", "fd_opamp", "biquad_tt"]
    assert order(a08) == ["inverter_1", "inverter_2", "nand_1", "nand", "comparator", "comparator1"]


# --- 2. representatives [NET] -------------------------------------------------------

def test_representatives(sky21, sky22):
    rep = lambda d: {r["subckt"]: r["rep_path"] for r in d["hierarchy"]["rounds"]}
    assert rep(sky21) == {"comp_core": "x1", "comp_buffer": "x2", "nor2": "x4.x1",
                          "nor_latch": "x4", "sar_comparator": ""}
    assert rep(sky22) == {"fd_core": "x1.x1", "cmfb": "x1.x2", "fd_opamp": "x1", "biquad_tt": ""}
    assert _rounds(sky21)["comp_buffer"]["instances"] == ["x2", "x3"]


# --- 3. own blocks [NET], [D10]: no spanning group is lifted in these netlists ---------------

def test_own_blocks_sky20(sky20):
    assert _own(sky20, "miller_opamp") == {f"x1.xm{i}" for i in range(1, 8)} | {"x1.xr1", "x1.xc1"}
    assert _own(sky20, "ina_2opamp") == {"xr1", "xr2", "xr3", "xr4", "xmb1", "xmb2", "xmb3"}


def test_own_blocks_sky21(sky21):
    assert _own(sky21, "sar_comparator") == {"xmip", "xmin", "xmc1", "xmc2"}
    assert _own(sky21, "comp_buffer") == {"x2.xm1", "x2.xm5", "x2.xm2", "x2.xm6"}
    assert _own(sky21, "nor2") == {f"x4.x1.xm{i}" for i in range(1, 7)}
    assert _own(sky21, "nor_latch") == set()


def test_own_blocks_sky22(sky22):
    assert _own(sky22, "fd_core") == ({f"x1.x1.xm{i}" for i in range(1, 10)}
                                      | {"x1.x1.xr1", "x1.x1.xr2", "x1.x1.xc1", "x1.x1.xc2"})
    assert _own(sky22, "cmfb") == {f"x1.x2.xm{i}" for i in range(1, 6)} | {"x1.x2.xr1", "x1.x2.xr2"}
    assert _own(sky22, "fd_opamp") == set()
    assert len(_own(sky22, "biquad_tt")) == 16


def test_own_blocks_a08(a08):
    assert _own(a08, "nand_1") == {"xi1.xi2.xi0.m1", "xi1.xi2.xi0.m3", "xi1.xi2.xi0.m4"}
    assert _own(a08, "nand") == set()
    assert _own(a08, "comparator1") == set()


# --- 3b. empty rounds are skipped [D10], hand-made input -------------------------------

def _block(bid, inst, w=1.0):
    return {"block_id": bid, "inst": inst, "device_type": "nmos",
            "parameters": {"width": w, "length": 0.1, "multiplier": 1, "num_fingers": 1}}


def test_wrapper_with_all_devices_lifted_has_no_round():
    data = {
        "instances": {"": "top", "w": "wrap", "v": "wrap2"},
        "blocks": [_block(0, "w.m1"), _block(1, "w.m2"), _block(2, "v.m1")],
        "groups": [{"group_id": 0, "topology_type": "diff_pair", "block_ids": [0, 1, 2]}],
    }
    rounds = g021.run(data)["hierarchy"]["rounds"]
    assert [r["subckt"] for r in rounds] == ["top"]
    assert sorted(rounds[0]["own_block_ids"]) == [0, 1, 2]
    assert rounds[0]["children"] == []


# --- 4. children [NET] -----------------------------------------------------------------

def test_children(sky20, sky21):
    kids = lambda d, s: [(c["inst"], c["subckt"]) for c in _rounds(d)[s]["children"]]
    assert kids(sky21, "nor_latch") == [("x4.x1", "nor2"), ("x4.x2", "nor2")]
    assert kids(sky21, "sar_comparator") == [("x1", "comp_core"), ("x2", "comp_buffer"),
                                             ("x3", "comp_buffer"), ("x4", "nor_latch")]
    assert kids(sky20, "ina_2opamp") == [("x1", "miller_opamp"), ("x2", "miller_opamp")]
    assert kids(sky20, "miller_opamp") == []


# --- 5. reuse [NET] ---------------------------------------------------------------------

def test_two_instances_one_round(sky21):
    assert [r["subckt"] for r in sky21["hierarchy"]["rounds"]].count("comp_buffer") == 1


# --- 7. differing instance [D2] -----------------------------------------------------------

def test_differing_instance_warns(tmp_path, caplog):
    text = (_NETLISTS / "sky21_sar_comparator.sp").read_text()
    line = "x3 bn rst VDD VSS comp_buffer"
    assert line in text
    sp = tmp_path / "sky21_m2.sp"
    sp.write_text(text.replace(line, line + " m=2"))
    with caplog.at_level(logging.WARNING):
        data = _sky(sp)
    assert [r["subckt"] for r in data["hierarchy"]["rounds"]].count("comp_buffer") == 1
    assert _rounds(data)["comp_buffer"]["rep_path"] == "x2"
    hits = [r.getMessage() for r in caplog.records
            if r.levelno == logging.WARNING and "comp_buffer" in r.getMessage() and "x3" in r.getMessage()]
    assert len(hits) == 1


# --- 8. TOP-only netlist [NET] ------------------------------------------------------------

def test_top_only_netlist():
    data = g021.run(g011.run(str(_NETLISTS / "a11_five_transistor_ota.sp"), 42))
    rounds = data["hierarchy"]["rounds"]
    assert [r["subckt"] for r in rounds] == ["five_transistor_ota"]
    assert sorted(rounds[0]["own_block_ids"]) == [0, 1, 2, 3, 4]
    assert rounds[0]["children"] == []
