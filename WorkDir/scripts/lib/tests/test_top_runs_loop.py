"""
Several TOP runs on one netlist, the 101 side (plan top_setups.md step 3, tests approved by the
user 2026-12-19): one round's settings from the layers default < global < --placer-map < run
(D1, strict: a lower layer's explicit warmup_n_runs beats a run's solver_preset), the cache key
of a round (D9: every effective option + the children's keys), the run loop that re-places a
subckt only when its key changes, and the merge of runs that are the same in every round.

Expected values are hand-derived from the 101 constants: WEIGHTS all 1, SUBCKT_TARGET_ARS
(0.5, 1, 2), SOLVER_PRESETS["fast"] = (2.0 s, gap 0.05, 4 warmup runs, SPSA 5.0 / 0.5 s),
["precise"] = (30.0 s, 0.01, 8, 20.0, 2.0); ILP_SOLVER_PARAMS time_limit 5.0, backend "auto".
"""
import copy
import importlib.util
import random
from pathlib import Path

import pytest

import top_runs

_SCRIPTS = Path(__file__).resolve().parents[2]
_NETLISTS = _SCRIPTS.parent / "#Netlists"

# leaf (2 nfet) → mid (leaf + 1 nfet) → top (mid + 1 pfet): three rounds, one instance each
_THREE_LEVELS = """\
.subckt leaf d g s b
XM0 d g n1 b sky130_fd_pr__nfet_01v8 L=0.5 W=1 nf=1 m=1
XM1 n1 g s b sky130_fd_pr__nfet_01v8 L=0.5 W=1 nf=1 m=1
.ends leaf
.subckt mid d g s b
x0 d g n2 b leaf
XM2 n2 g s b sky130_fd_pr__nfet_01v8 L=0.5 W=2 nf=1 m=1
.ends mid
.subckt top out in VDD VSS
x0 out in VSS VSS mid
XM3 out in VDD VDD sky130_fd_pr__pfet_01v8 L=0.5 W=2 nf=1 m=1
.ends top
"""


_n = 0


def _load(file):
    global _n
    _n += 1
    spec = importlib.util.spec_from_file_location(f"tr_loop_{_n}", _SCRIPTS / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _opt():
    return _load("101_placementOptimizer.py")


def _fast(opt):
    opt.RUN_MODE, opt.TOPOLOGY, opt.OPTIMIZER = "user", "ILPTopology", "ILPOptimizer"
    opt.ILP_SOLVER_PARAMS.backend = "highs"
    opt.apply_solver_preset("fast")
    opt.WARMUP_N_RUNS = 0


# --- A. one round's settings --------------------------------------------------------------------

def test_a1_top_run_weight():
    opt = _opt()
    runs = opt._round_runs("top", True, {"wl": 10})
    assert [r["WEIGHTS"] for r in runs] == [{"area": 1, "wl": 10, "ar": 1, "target_ar": 1, "ar_tol": 1}]


def test_a2_subckt_run_keeps_the_ar_sweep():
    runs = _opt()._round_runs("ota", False, {"ar": 0.2})
    assert [(r["WEIGHTS"]["target_ar"], r["WEIGHTS"]["ar"]) for r in runs] == [(0.5, 0.2), (1, 0.2), (2, 0.2)]


def test_a3_subckt_run_target_ar_replaces_the_sweep():
    assert [r["WEIGHTS"]["target_ar"] for r in _opt()._round_runs("ota", False, {"target_ar": 3})] == [3]


def test_a4_run_beats_placer_map_key_by_key():
    opt = _opt()
    opt.PLACER_MAP = {"ota": {"weights": {"ar": 0.1}}}
    assert {r["WEIGHTS"]["ar"] for r in opt._round_runs("ota", False, {"ar": 0.2})} == {0.2}
    assert {(r["WEIGHTS"]["ar"], r["WEIGHTS"]["wl"]) for r in opt._round_runs("ota", False, {"wl": 5})} == {(0.1, 5)}


def test_a5_seed_is_the_placement_seed():
    assert _opt()._round_runs("top", True, {"seed": 7})[0]["PLACEMENT_SEED"] == 7


def test_a5b_same_seed_same_sa_placement():
    """Q1 (user 2026-12-19): a seed makes the SA reproducible, not only the warmups."""
    opt = _opt()
    opt.RUN_MODE, opt.TOPOLOGY, opt.OPTIMIZER = "user", "SequencePairTopology", "SimulatedAnnealingOptimizer"
    g013, g021 = _load("013_deviceGenerator.py"), _load("021_hierarchyOrder.py")
    data = g021.run(g013.run(str(_NETLISTS / "a11_five_transistor_ota.sp"), 42))
    pos = lambda r: {k: v.get("main_bbox") for k, v in r["placement"]["placed_blocks"].items()}
    placed = []
    for junk in (1, 2):
        random.seed(junk)              # a different global state before each run
        placed.append(pos(opt.run(copy.deepcopy(data), [{"TOP": {"seed": 7}}])[0]))
    assert placed[0] == placed[1]


def test_a6_run_mode_clears_a_placer_map_placer():
    opt = _opt()
    opt.PLACER_MAP = {"ota": {"topology": "BStarTopology", "optimizer": "SimulatedAnnealingOptimizer"}}
    r = opt._round_runs("ota", False, {"run_mode": "exhaustive"})[0]
    assert (r["RUN_MODE"], r["TOPOLOGY"], r["OPTIMIZER"]) == ("exhaustive", "", "")


def test_a7_run_preset_and_explicit_warmup_runs():
    opt = _opt()
    r = opt._round_runs("top", True, {"solver_preset": "fast"})[0]
    p = r["ILP_SOLVER_PARAMS"]
    assert (p.time_limit, p.mip_gap, r["WARMUP_N_RUNS"]) == (2.0, 0.05, 4)
    assert (r["WARMUP_SPSA_TIMEOUT_SEC"], r["WARMUP_SPSA_NATIVE_SEC"]) == (5.0, 0.5)
    assert opt._round_runs("top", True, {"solver_preset": "fast", "warmup_n_runs": 2})[0]["WARMUP_N_RUNS"] == 2
    assert opt.ILP_SOLVER_PARAMS.time_limit == 5.0


def test_a8_run_solver_leaves_the_module_object():
    opt = _opt()
    assert opt._round_runs("top", True, {"solver": "highs"})[0]["ILP_SOLVER_PARAMS"].backend == "highs"
    assert opt.ILP_SOLVER_PARAMS.backend == "auto"


def test_a9_global_explicit_warmup_runs_beat_a_run_preset():
    opt = _opt()
    opt.WARMUP_N_RUNS, opt.WARMUP_N_RUNS_FIXED = 3, True       # main.py --warmup-n-runs 3
    r = opt._round_runs("top", True, {"solver_preset": "precise"})[0]
    assert (r["WARMUP_N_RUNS"], r["ILP_SOLVER_PARAMS"].time_limit) == (3, 30.0)


# --- B. cache key -------------------------------------------------------------------------------

def _key(opt, settings, children=()):
    return opt._round_key("top", opt._round_runs("top", True, settings), list(children))


def test_b1_same_settings_same_key():
    opt = _opt()
    assert _key(opt, {"wl": 10}) == _key(opt, {"wl": 10})


@pytest.mark.parametrize("settings", [
    {"area": 2}, {"wl": 2}, {"ar": 2}, {"target_ar": 2}, {"ar_tol": 2}, {"seed": 7},
    {"run_mode": "random"}, {"topology": "BStarTopology", "run_mode": "user"},
    {"optimizer": "SimulatedAnnealingOptimizer", "run_mode": "user"}, {"solver": "highs"},
    {"solver_preset": "fast"}, {"warmup_strategy": "corp"}, {"warmup_n_runs": 3},
])
def test_b2_every_run_key_changes_the_key(settings):
    opt = _opt()
    opt.RUN_MODE = "user"
    assert _key(opt, settings) != _key(opt, {})


def test_b3_placer_map_constant_changes_the_key():
    opt = _opt()
    before = _key(opt, {})
    opt.PLACER_MAP = {"top": {"params": {"SA_STAGNATION": 30}}}
    assert _key(opt, {}) != before


def test_b4_child_key_changes_the_key():
    opt = _opt()
    assert _key(opt, {}, ["a"]) != _key(opt, {}, ["b"])


# --- C. run loop --------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def three_levels(tmp_path_factory):
    sp = tmp_path_factory.mktemp("tr") / "three_levels.sp"
    sp.write_text(_THREE_LEVELS)
    g013, g021 = _load("013_deviceGenerator.py"), _load("021_hierarchyOrder.py")
    data = g021.run(g013.run(str(sp), 42, pdk="sky130A", top="top"))
    assert [r["subckt"] for r in data["hierarchy"]["rounds"]] == ["leaf", "mid", "top"]
    return data


def _spied(data):
    """101 with the fast ILP and an optimize() that counts its calls per round subckt."""
    opt = _opt()
    _fast(opt)
    round_of = {frozenset(r["own_block_ids"]): r["subckt"] for r in data["hierarchy"]["rounds"]}
    calls: dict = {}
    real = opt.optimize

    def spy(d):
        own = frozenset(b["block_id"] for b in d["blocks"] if b.get("device_type") != "macro")
        name = round_of.get(own, "flat")
        calls[name] = calls.get(name, 0) + 1
        return real(d)
    opt.optimize = spy
    return opt, calls


@pytest.mark.parametrize("setups, expected", [
    ([{}, {"TOP": {"wl": 10}}, {"TOP": {"target_ar": 2}}], {"leaf": 3, "mid": 3, "top": 3}),        # C1
    ([{}, {"mid": {"ar": 0.2}}], {"leaf": 3, "mid": 6, "top": 2}),                                  # C2
    ([{}, {"leaf": {"wl": 5}}], {"leaf": 6, "mid": 6, "top": 2}),                                   # C3
    ([{"leaf": {"seed": 1}}, {"leaf": {"seed": 2}}, {"leaf": {"seed": 1}}],
     {"leaf": 6, "mid": 6, "top": 3}),                                                              # C4
], ids=["c1_library_once", "c2_only_changed_subckt", "c3_child_change_replaces_parent", "c4_seed"])
def test_c_rounds_placed_only_when_their_key_changes(three_levels, setups, expected):
    opt, calls = _spied(three_levels)
    results = opt.run(copy.deepcopy(three_levels), setups)
    assert calls == expected
    assert len(results) == len(setups)


def test_c5_each_result_has_its_own_library_and_label(three_levels):
    opt, _ = _spied(three_levels)
    setups = [{}, {"mid": {"ar": 0.2}}]
    results = opt.run(copy.deepcopy(three_levels), setups)
    ars = [{L["weights"]["ar"] for L in r["placement"]["hierarchy"]["library"]["mid"]["layouts"]} for r in results]
    assert ars == [{1}, {0.2}]
    assert [r["placement"]["top_run"]["label"] for r in results] == [top_runs.label(s) for s in setups]


def test_c6_flat_netlist_one_optimize_per_run():
    g013, g021 = _load("013_deviceGenerator.py"), _load("021_hierarchyOrder.py")
    data = g021.run(g013.run(str(_NETLISTS / "a11_five_transistor_ota.sp"), 42))
    opt, calls = _spied(data)
    results = opt.run(copy.deepcopy(data), [{}, {"TOP": {"wl": 10}}])
    assert sum(calls.values()) == 2
    assert [r["placement"]["weights"]["wl"] for r in results] == [1, 10]


# --- D. merging runs that are the same in every round --------------------------------------------

def test_d1_default_value_is_the_nominal_run():
    opt = _opt()
    assert opt.run_key({}, "top", ["mid"]) == opt.run_key({"TOP": {"wl": 1}}, "top", ["mid"])


def test_d2_placer_map_value_is_not_the_global_one():
    opt = _opt()
    opt.PLACER_MAP = {"top": {"weights": {"wl": 5}}}
    assert opt.run_key({}, "top", ["mid"]) != opt.run_key({"TOP": {"wl": 1}}, "top", ["mid"])


def test_d3_preset_value_is_the_explicit_one():
    opt = _opt()
    a = opt.run_key({"TOP": {"solver_preset": "fast"}}, "top", [])
    assert a == opt.run_key({"TOP": {"solver_preset": "fast", "warmup_n_runs": 4}}, "top", [])
