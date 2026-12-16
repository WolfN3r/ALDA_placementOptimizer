"""
WarmupManager runs the fast strategies in the main process, the rest in the process pool
(plan native_sa_kernel phase 5): corp and contour always, spring when alda_native is in use.

The in-process path must behave as the pool: same results, same legality check, and the caller's
global random state untouched (the strategies call random.seed). Measured 2026-12-05: the pool costs
0.12-0.19 s per strategy, 8 in-process runs of these strategies 0.002-0.045 s.
"""
import random

import pytest

import native
import warmup_manager
from cost_evaluator import CostEvaluator
from placement_rules import variant_dims
from warmup_manager import WarmupConfig, WarmupManager, WarmupStrategy
from warmup_sets import SETS, n

IN_PROCESS = ["corp", "contour", "spring"]


def _manager(name, sym, n_runs=4):
    return WarmupManager(WarmupConfig(strategy=name, n_runs=n_runs, master_seed=7, spsa_timeout_sec=0.5,
                                      sym_groups=sym))


def _result(mgr, blocks, nets):
    """Per run (pool runs finish in any order, so equal costs may sort either way): by run index."""
    _, results, _ = mgr._run(blocks, nets, CostEvaluator(blocks, nets))
    rows = sorted(({k: v for k, v in r.items() if k not in ("time_s", "selected")} for r in mgr.summary),
                  key=lambda r: r["run"])
    return sorted((r.run_index, r.seed, r.positions, r.cost, r.variant_map) for r in results), rows


class _NoPool:
    """Stands in for ProcessPoolExecutor: records that the manager asked for a pool."""
    used = False

    def __init__(self, *a, **k):
        type(self).used = True
        raise RuntimeError("process pool used")


# ── 1: in-process gives the pool's results ────────────────────────────────────

@pytest.mark.parametrize("wu", IN_PROCESS)
def test_in_process_equals_pool(wu, nodes, monkeypatch):
    cases = [SETS["paired"], SETS["two_axes"], nodes("sky01", "balanced")]
    for blocks, nets, sym in cases:
        here = _result(_manager(wu, sym), blocks, nets)
        with monkeypatch.context() as m:
            m.setattr(warmup_manager, "_IN_PROCESS", frozenset())
            m.setattr(warmup_manager, "_IN_PROCESS_NATIVE", frozenset())
            pool = _result(_manager(wu, sym), blocks, nets)
        assert here == pool


# ── 2: the caller's random state is untouched ─────────────────────────────────

@pytest.mark.parametrize("wu", IN_PROCESS)
def test_in_process_keeps_the_random_state(wu):
    blocks, nets, sym = SETS["paired"]
    random.seed(123)
    state = random.getstate()
    _manager(wu, sym)._run(blocks, nets, CostEvaluator(blocks, nets))
    assert random.getstate() == state


# ── 3: which strategies use the pool ──────────────────────────────────────────

@pytest.mark.parametrize("wu, native_on, pool", [
    ("corp", True, False), ("contour", True, False), ("spring", True, False),
    ("corp", False, False), ("contour", False, False), ("spring", False, True),
    ("pso", True, True), ("bstar", True, True), ("spsa", True, True),
])
def test_pool_only_where_needed(wu, native_on, pool, monkeypatch):
    if native_on and native.module() is None:
        pytest.skip("alda_native not installed")
    if not native_on:
        monkeypatch.setenv("ALDA_NATIVE", "0")
    monkeypatch.setattr(warmup_manager, "ProcessPoolExecutor", _NoPool)
    _NoPool.used = False
    blocks, nets, sym = SETS["paired"]
    try:
        _manager(wu, sym, n_runs=2)._run(blocks, nets, CostEvaluator(blocks, nets))
    except RuntimeError:
        pass
    assert _NoPool.used == pool


# ── 4: an illegal in-process layout is skipped as in the pool ─────────────────

class _OverlapOnOddSeeds(WarmupStrategy):
    def __init__(self, sym_groups=None):
        self._vmap = {}

    def run_single(self, blocks, nets, seed, evaluator, t0=None, trace=False):
        self._vmap = {b: 0 for b in blocks}
        w = variant_dims(blocks["1"])[0][0]
        x2 = 0.0 if seed % 2 else w + 0.38         # nmos-nmos gap 0.38 (sky130A p_ring|p_ring); canvas 4.38
        return {"1": (0.0, 0.0, *variant_dims(blocks["1"])[0]), "2": (x2, 0.0, *variant_dims(blocks["2"])[0])}

    def get_variant_map(self):
        return self._vmap


def test_illegal_in_process_run_is_skipped(monkeypatch):
    monkeypatch.setitem(warmup_manager._STRATEGY_MAP, "corp", _OverlapOnOddSeeds)
    monkeypatch.setattr(warmup_manager, "ProcessPoolExecutor", _NoPool)
    blocks = {"1": n((2.0, 1.0)), "2": n((2.0, 1.0))}
    mgr = _manager("corp", [], n_runs=4)            # seeds 70000..70003: two legal, two overlapping
    _, results, _ = mgr._run(blocks, [], CostEvaluator(blocks, []))
    assert sorted(r.seed for r in results) == [70000, 70002]
    failed = [r for r in mgr.summary if not r["legal"]]
    assert sorted(r["seed"] for r in failed) == [70001, 70003]
    assert all("illegal layout" in r["note"] for r in failed)
