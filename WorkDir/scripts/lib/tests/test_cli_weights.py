"""
Cost weights from the CLI (plan cli_cost_weights.md, steps 1-4): CostWeights.from_dict /
to_dict, main.py --weights, per-subckt --placer-map overrides (D3: every key optional, only
that subckt; a target_ar there replaces the SUBCKT_TARGET_ARS sweep).
"""
import argparse
import importlib.util
from pathlib import Path

import pytest

from cost_evaluator import CostWeights

_SCRIPTS = Path(__file__).resolve().parents[2]


def _load(filename, name):
    spec = importlib.util.spec_from_file_location(name, _SCRIPTS / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _args(**kw):
    base = dict(run_mode="exhaustive", topology="", optimizer="", solver="auto", solver_preset="",
                warmup_strategy="", warmup_n_runs=-1, warmup_visualize=False, save_cost_trace=False,
                placer_map="", weights=None)
    return argparse.Namespace(**{**base, **kw})


# --- CostWeights.from_dict / to_dict -------------------------------------------------------

def test_missing_keys_keep_the_defaults():
    w = CostWeights.from_dict({"ar": 0.5})
    assert (w.area_weight, w.wirelength_weight, w.aspect_ratio_weight, w.target_aspect_ratio) == (1, 1, 0.5, 1)


def test_to_dict_round_trip():
    d = {"area": 2.0, "wl": 3.0, "ar": 0.25, "target_ar": 2.0, "ar_tol": 1.0}
    assert CostWeights.from_dict(d).to_dict() == d


@pytest.mark.parametrize("bad", [
    {"areaa": 1},                              # unknown key
    {"ar": -1},                                # negative weight
    {"area": 0, "wl": 0, "ar": 0},             # nothing to optimise
    {"target_ar": 0},                          # ratio must be > 0
    {"wl": "2"},                               # not a number
    {"wl": True},
])
def test_bad_weights_are_rejected(bad):
    with pytest.raises(ValueError):
        CostWeights.from_dict(bad)


# --- main.py --weights -----------------------------------------------------------------------

def test_weights_flag_merges_over_101():
    main, opt = _load("main.py", "main_w1"), _load("101_placementOptimizer.py", "o101_w1")
    main._configure_optimizer(opt, _args(weights={"wl": 2}))
    assert opt.WEIGHTS == {"area": 1, "wl": 2, "ar": 1, "target_ar": 1, "ar_tol": 1.0}


def test_no_weights_flag_keeps_101():
    main, opt = _load("main.py", "main_w2"), _load("101_placementOptimizer.py", "o101_w2")
    before = dict(opt.WEIGHTS)
    main._configure_optimizer(opt, _args())
    assert opt.WEIGHTS == before


def test_weights_flag_parses_a_json_object_only():
    main = _load("main.py", "main_w3")
    assert main._json_object('{"ar": 0.5}') == {"ar": 0.5}
    for bad in ("ar=0.5", "[1, 2]"):
        with pytest.raises(argparse.ArgumentTypeError):
            main._json_object(bad)


# --- --placer-map: partial per-subckt overrides ----------------------------------------------

def test_placer_map_weights_only_keep_the_global_placer():
    opt = _load("101_placementOptimizer.py", "o101_p1")
    opt.WEIGHTS = {"area": 1, "wl": 2, "ar": 1, "target_ar": 1}
    opt.PLACER_MAP = {"ota": {"weights": {"ar": 0.1}}}
    assert opt._placer_overrides("ota") == {"WEIGHTS": {"area": 1, "wl": 2, "ar": 0.1, "target_ar": 1}}
    assert opt._placer_overrides("other") == {}


def test_placer_map_topology_only_takes_the_global_optimizer():
    opt = _load("101_placementOptimizer.py", "o101_p2")
    opt.RUN_MODE, opt.TOPOLOGY, opt.OPTIMIZER = "user", "ILPTopology", "ILPOptimizer"
    opt.PLACER_MAP = {"ota": {"topology": "BStarTopology"}}
    over = opt._placer_overrides("ota")
    assert (over["TOPOLOGY"], over["OPTIMIZER"]) == ("BStarTopology", "ILPOptimizer")


def test_placer_map_half_a_placer_without_a_global_one_is_rejected():
    opt = _load("101_placementOptimizer.py", "o101_p3")
    opt.TOPOLOGY, opt.OPTIMIZER = "", ""
    opt.PLACER_MAP = {"ota": {"topology": "BStarTopology"}}
    with pytest.raises(ValueError):
        opt.check_placer_map()


@pytest.mark.parametrize("entry", [{"weight": {"ar": 1}}, {"weights": {"ar": -1}}, {"params": {"W_AR": 1}}])
def test_bad_placer_map_entry_is_rejected(entry):
    opt = _load("101_placementOptimizer.py", "o101_p4")
    opt.PLACER_MAP = {"ota": entry}
    with pytest.raises((KeyError, ValueError)):
        opt.check_placer_map()


def test_subckt_round_sweeps_the_target_ars():
    opt = _load("101_placementOptimizer.py", "o101_r1")
    opt.PLACER_MAP = {"ota": {"weights": {"ar": 0.1}}}
    runs = opt._round_runs("ota", top=False)
    assert [(r["WEIGHTS"]["target_ar"], r["WEIGHTS"]["ar"]) for r in runs] == [(0.5, 0.1), (1, 0.1), (2, 0.1)]


def test_subckt_target_ar_replaces_the_sweep():
    opt = _load("101_placementOptimizer.py", "o101_r2")
    opt.PLACER_MAP = {"ota": {"weights": {"target_ar": 3}}}
    assert [r["WEIGHTS"]["target_ar"] for r in opt._round_runs("ota", top=False)] == [3]


def test_top_round_runs_once_at_the_global_target_ar():
    opt = _load("101_placementOptimizer.py", "o101_r3")
    opt.WEIGHTS = {**opt.WEIGHTS, "target_ar": 2}
    assert [r["WEIGHTS"]["target_ar"] for r in opt._round_runs("top", top=True)] == [2]
