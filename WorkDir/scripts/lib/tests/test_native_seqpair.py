"""
Native (Rust) SequencePair + SA kernel vs the Python reference (plan native_sa_kernel §9).

The Python code is the specification: native pack + cost must equal seqpair_topology._packed() +
CostEvaluator.evaluate() exactly on every state. SA runs differ from Python's (own RNG), so they
are checked for reproducibility, legality and a result no worse than Python's.
Skipped when alda_native is not installed (build: `maturin develop --release` in native/).
"""
import random
import statistics

import pytest

import native
from cost_evaluator import CostEvaluator
from placement_rules import check_legal, mirror_anchors
from sa_optimizer import SAConfig, SimulatedAnnealingOptimizer, calibrate_initial_temperature
from seqpair_topology import SequencePairTopology
from warmup_manager import SPSAWarmup
from warmup_sets import SETS

pytestmark = pytest.mark.skipif(native.module() is None, reason="alda_native not installed")

NETLISTS = [("a11", "balanced"), ("m01", "mirrored"), ("sky01", "matched"), ("sky01", "balanced")]


def _problem(blocks, nets, sym, seed=0):
    ev = CostEvaluator(blocks, nets)
    anchors = mirror_anchors(blocks, sym, ev.has_rail_pins)
    random.seed(seed)
    topo = SequencePairTopology(blocks, nets, sym_groups=sym, anchors=anchors)
    topo.seed(blocks, mode="random")
    return topo, ev, anchors


def _cases(nodes):
    yield from ((name, *SETS[name]) for name in SETS)
    yield from ((f"{net}/{mode}", *nodes(net, mode)) for net, mode in NETLISTS)


def _sa(topo, ev, seed):
    random.seed(seed)
    cfg = SAConfig(initial_temp=calibrate_initial_temperature(topo, ev))
    return SimulatedAnnealingOptimizer(topo, ev, cfg).run()


# ── 1: pack + cost equal to Python on every state ─────────────────────────────

def test_pack_and_cost_equal_python(nodes):
    for name, blocks, nets, sym in _cases(nodes):
        topo, ev, _ = _problem(blocks, nets, sym)
        kernel = native.SPKernel(topo, ev)
        random.seed(5)
        for i in range(300):
            random.choice([topo._op_m1, topo._op_m2, topo._op_m3])()    # raw moves: infeasible states too
            pos, feasible = topo._packed()
            want = (pos, feasible, ev.evaluate(pos, topo.get_variant_map()))
            assert kernel.pack_cost(topo) == want, f"{name} state {i}"


# ── 2: same seed, same result ─────────────────────────────────────────────────

def test_sa_is_reproducible(nodes):
    blocks, nets, sym = nodes("sky01", "balanced")
    runs = []
    for _ in range(2):
        topo, ev, _ = _problem(blocks, nets, sym, seed=1)
        r = _sa(topo, ev, seed=7)
        runs.append((r.best_cost, r.n_iterations, r.best_state, r.termination))
    assert runs[0] == runs[1]


# ── 3: every native result is legal ───────────────────────────────────────────

def test_sa_result_is_legal(nodes):
    for name, blocks, nets, sym in _cases(nodes):
        for seed in range(3):
            topo, ev, anchors = _problem(blocks, nets, sym, seed)
            r = _sa(topo, ev, seed)
            topo.restore_state(r.best_state)
            pos = topo.decode()
            assert check_legal(pos, topo.get_variant_map(), blocks, sym, anchors) == [], f"{name} seed {seed}"
            assert ev.evaluate(pos, topo.get_variant_map()) == r.best_cost, f"{name} seed {seed}"


# ── 4: not worse than Python ──────────────────────────────────────────────────

def test_sa_not_worse_than_python(nodes, monkeypatch):
    blocks, nets, sym = nodes("sky01", "balanced")
    seeds = range(5)

    def median_best():
        return statistics.median(_sa(*_problem(blocks, nets, sym, s)[:2], s).best_cost for s in seeds)
    nat = median_best()
    monkeypatch.setenv("ALDA_NATIVE", "0")
    py = median_best()
    assert nat <= py * 1.02, f"native {nat:.3f} vs python {py:.3f}"


# ── 5: SPSA warmup on the native path (short budget) ──────────────────────────

def test_spsa_native_is_legal_and_not_worse(nodes, monkeypatch):
    blocks, nets, sym = nodes("m01", "mirrored")
    ev = CostEvaluator(blocks, nets)
    anchors = mirror_anchors(blocks, sym, ev.has_rail_pins)

    def median_cost(timeout):
        costs = []
        for seed in range(3):
            st = SPSAWarmup(timeout_sec=timeout, sym_groups=sym)
            pos = {b: v[:2] for b, v in st.run_single(blocks, nets, seed, ev).items()}
            assert check_legal(pos, st.get_variant_map(), blocks, sym, anchors) == [], f"seed {seed}"
            costs.append(ev.evaluate(pos, st.get_variant_map()))
        return statistics.median(costs)
    nat = median_cost(0.5)
    monkeypatch.setenv("ALDA_NATIVE", "0")
    py = median_cost(10.0)
    assert nat <= py * 1.02, f"native {nat:.3f} vs python {py:.3f}"


# ── 6: ALDA_NATIVE=0 (main.py --native off) runs today's Python path ──────────

def test_native_off_runs_the_python_path(nodes, monkeypatch):
    blocks, nets, sym = nodes("m01", "mirrored")
    monkeypatch.setenv("ALDA_NATIVE", "0")
    assert native.module() is None
    called = []
    monkeypatch.setattr(SequencePairTopology, "sa_native", lambda *a, **k: called.append(1))
    off = _sa(*_problem(blocks, nets, sym, 2)[:2], 3)
    monkeypatch.delattr(SequencePairTopology, "sa_native")       # the code before the native path
    ref = _sa(*_problem(blocks, nets, sym, 2)[:2], 3)
    assert not called
    assert (off.best_cost, off.n_iterations, off.best_state) == (ref.best_cost, ref.n_iterations, ref.best_state)
