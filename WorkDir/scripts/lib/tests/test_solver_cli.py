"""
main.py --solver / --solver-preset (plan klayout_plugin/P01; user asked to keep this test 2026-12-04).

Preset values: .claude/plans/klayout_plugin.md §6.3 (fast 2 s / 5 % / 4 warmup runs × 5 s,
precise 30 s / 1 % / 8 × 20 s); explicit --warmup-* flags win over the preset.
"""
import argparse
import importlib.util
from pathlib import Path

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


def test_preset_sets_solver_and_warmups():
    main, opt = _load("main.py", "main_cli"), _load("101_placementOptimizer.py", "o101_cli")
    main._configure_optimizer(opt, _args(solver="highs", solver_preset="fast"))
    p = opt.ILP_SOLVER_PARAMS
    assert (p.backend, p.time_limit, p.mip_gap) == ("highs", 2.0, 0.05)
    assert (opt.WARMUP_N_RUNS, opt.WARMUP_SPSA_TIMEOUT_SEC) == (4, 5.0)


def test_explicit_warmup_flag_wins_over_the_preset():
    main, opt = _load("main.py", "main_cli2"), _load("101_placementOptimizer.py", "o101_cli2")
    main._configure_optimizer(opt, _args(solver_preset="precise", warmup_n_runs=2))
    assert (opt.ILP_SOLVER_PARAMS.time_limit, opt.ILP_SOLVER_PARAMS.mip_gap) == (30.0, 0.01)
    assert (opt.WARMUP_N_RUNS, opt.WARMUP_SPSA_TIMEOUT_SEC) == (2, 20.0)


def test_no_preset_keeps_the_101_constants():
    main, opt = _load("main.py", "main_cli3"), _load("101_placementOptimizer.py", "o101_cli3")
    before = (opt.ILP_SOLVER_PARAMS.time_limit, opt.ILP_SOLVER_PARAMS.mip_gap, opt.WARMUP_N_RUNS)
    main._configure_optimizer(opt, _args())
    assert (opt.ILP_SOLVER_PARAMS.time_limit, opt.ILP_SOLVER_PARAMS.mip_gap, opt.WARMUP_N_RUNS) == before
    assert opt.ILP_SOLVER_PARAMS.backend == "auto"
