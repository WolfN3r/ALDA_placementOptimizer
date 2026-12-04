"""
Native (Rust) B*-tree + SA kernel vs the Python reference (plan native_sa_kernel phase 4, §9).

The Python code is the specification: native pack + cost must equal bstar_topology._packed() +
CostEvaluator.evaluate() exactly on every state, and native moves must keep the trees valid (the
invariants bstar_topology's moves keep). SA runs differ from Python's (own RNG), so they are
checked for reproducibility, legality and a result no worse than Python's.
Skipped when alda_native is not installed (build: `maturin develop --release` in native/).
"""
import random
import statistics

import pytest

import native
from bstar_topology import BStarTopology
from bstar_warmup import BStarWarmup
from cost_evaluator import CostEvaluator
from placement_rules import check_legal, mirror_anchors
from sa_optimizer import SAConfig, SimulatedAnnealingOptimizer, calibrate_initial_temperature
from warmup_sets import SETS

pytestmark = pytest.mark.skipif(native.module() is None, reason="alda_native not installed")

NETLISTS = [("a11", "balanced"), ("m01", "mirrored"), ("sky01", "matched"), ("sky01", "balanced"),
            ("sky03", "balanced")]


def _problem(blocks, nets, sym, seed=0):
    ev = CostEvaluator(blocks, nets)
    anchors = mirror_anchors(blocks, sym, ev.has_rail_pins)
    random.seed(seed)
    topo = BStarTopology(blocks, nets, sym_groups=sym, anchors=anchors)
    topo.seed(blocks, mode="random")
    return topo, ev, anchors


def _cases(nodes):
    yield from ((name, *SETS[name]) for name in SETS)
    yield from ((f"{net}/{mode}", *nodes(net, mode)) for net, mode in NETLISTS)


def _sa(topo, ev, seed):
    random.seed(seed)
    cfg = SAConfig(initial_temp=calibrate_initial_temperature(topo, ev))
    return SimulatedAnnealingOptimizer(topo, ev, cfg).run()


def _raw_move(topo):
    """One Python operator without the feasibility check of perturb(): infeasible states too."""
    ops = [topo._op_variant, topo._op_swap_outer, topo._op_move_outer]
    if topo._inner_root is not None:
        ops += [topo._op_swap_inner, topo._op_move_inner, topo._op_change_rep]
    random.choice(ops)()
    topo._decoded = None


def _want(topo, ev):
    pos, feasible = topo._packed()
    return pos, feasible, ev.evaluate(pos, topo.get_variant_map())


# ── 1: pack + cost equal to Python on every state ─────────────────────────────

def test_pack_and_cost_equal_python(nodes):
    for name, blocks, nets, sym in _cases(nodes):
        topo, ev, _ = _problem(blocks, nets, sym)
        kernel = native.BSKernel(topo, ev)
        random.seed(5)
        for i in range(300):
            _raw_move(topo)
            assert kernel.pack_cost(topo) == _want(topo, ev), f"{name} state {i}"


# ── 2: native moves keep the trees valid ──────────────────────────────────────

def _check_trees(topo, blocks, name):
    def links(nodes, root):
        if not nodes:
            assert root is None, name
            return
        assert root.parent is None, name
        for nd in nodes:
            for ch in (nd.left, nd.right):
                assert ch is None or ch.parent is nd, name
            assert nd is root or nd.parent.left is nd or nd.parent.right is nd, name
        seen, stack = set(), [root]
        while stack:
            nd = stack.pop()
            assert id(nd) not in seen, name
            seen.add(id(nd))
            stack += [c for c in (nd.left, nd.right) if c is not None]
        assert len(seen) == len(nodes), f"{name}: unreachable nodes"

    links(topo._nodes, topo._root)
    links(topo._inner_nodes, topo._inner_root)
    sym = {b for b in blocks if topo._partner.get(b) is not None}
    outer = [n.block_id for n in topo._nodes if not n.is_hierarchy]
    assert sorted(outer) == sorted(b for b in blocks if b not in sym), name
    assert sum(n.is_hierarchy for n in topo._nodes) == (1 if topo._inner_nodes else 0), name
    inner = [n.block_id for n in topo._inner_nodes]
    assert len(inner) == len(set(inner)), name
    for b in sym:                                               # one representative per pair / self node
        assert (b in inner) + (topo._partner[b] in inner and topo._partner[b] != b) == 1, f"{name}: {b}"
    for n in topo._inner_nodes:
        assert topo._is_rep[n.block_id], name
        assert n.variant_idx < len(blocks[n.block_id]["variants"]), name
    # Property 1: the self-symmetric representatives are the start of the inner right spine
    n_self = sum(topo._is_self_sym.get(b, False) for b in inner)
    spine, nd = 0, topo._inner_root
    while nd is not None and topo._is_self_sym.get(nd.block_id, False):
        spine, nd = spine + 1, nd.right
    assert spine == n_self, f"{name}: self-symmetric reps off the right spine"


def test_native_moves_keep_trees_valid(nodes):
    for name, blocks, nets, sym in _cases(nodes):
        topo, ev, _ = _problem(blocks, nets, sym)
        kernel = native.BSKernel(topo, ev)
        for seed in range(4):
            kernel.walk(topo, 500, seed, t_norm=seed / 3)
            _check_trees(topo, blocks, f"{name} seed {seed}")
            assert kernel.pack_cost(topo) == _want(topo, ev), f"{name} seed {seed}"


# ── 3: same seed, same result ─────────────────────────────────────────────────

def test_sa_is_reproducible(nodes):
    blocks, nets, sym = nodes("sky01", "balanced")
    runs = []
    for _ in range(2):
        topo, ev, _ = _problem(blocks, nets, sym, seed=1)
        r = _sa(topo, ev, seed=7)
        runs.append((r.best_cost, r.n_iterations, r.best_state, r.termination))
    assert runs[0] == runs[1]


# ── 4: every native result is legal ───────────────────────────────────────────

def test_sa_result_is_legal(nodes):
    for name, blocks, nets, sym in _cases(nodes):
        for seed in range(3):
            topo, ev, anchors = _problem(blocks, nets, sym, seed)
            r = _sa(topo, ev, seed)
            topo.restore_state(r.best_state)
            _check_trees(topo, blocks, f"{name} seed {seed}")
            pos = topo.decode()
            assert check_legal(pos, topo.get_variant_map(), blocks, sym, anchors) == [], f"{name} seed {seed}"
            assert ev.evaluate(pos, topo.get_variant_map()) == r.best_cost, f"{name} seed {seed}"


# ── 5: not worse than Python ──────────────────────────────────────────────────

def test_sa_not_worse_than_python(nodes, monkeypatch):
    blocks, nets, sym = nodes("sky01", "balanced")
    seeds = range(5)

    def median_best():
        return statistics.median(_sa(*_problem(blocks, nets, sym, s)[:2], s).best_cost for s in seeds)
    nat = median_best()
    monkeypatch.setenv("ALDA_NATIVE", "0")
    py = median_best()
    assert nat <= py * 1.02, f"native {nat:.3f} vs python {py:.3f}"


# ── 6: B* warmup on the native path ───────────────────────────────────────────

def test_bstar_warmup_native_is_legal_and_not_worse(nodes, monkeypatch):
    blocks, nets, sym = nodes("m01", "mirrored")
    ev = CostEvaluator(blocks, nets)
    anchors = mirror_anchors(blocks, sym, ev.has_rail_pins)

    def median_cost():
        costs = []
        for seed in range(3):
            st = BStarWarmup(sym_groups=sym)
            pos = {b: v[:2] for b, v in st.run_single(blocks, nets, seed, ev).items()}
            assert check_legal(pos, st.get_variant_map(), blocks, sym, anchors) == [], f"seed {seed}"
            costs.append(ev.evaluate(pos, st.get_variant_map()))
        return statistics.median(costs)
    nat = median_cost()
    monkeypatch.setenv("ALDA_NATIVE", "0")
    py = median_cost()
    assert nat <= py * 1.02, f"native {nat:.3f} vs python {py:.3f}"


# ── 7: ALDA_NATIVE=0 (main.py --native off) runs today's Python path ──────────

def test_native_off_runs_the_python_path(nodes, monkeypatch):
    blocks, nets, sym = nodes("m01", "mirrored")
    monkeypatch.setenv("ALDA_NATIVE", "0")
    assert native.module() is None
    monkeypatch.setattr(BStarTopology, "sa_native", lambda *a, **k: pytest.fail("native SA called"))
    _sa(*_problem(blocks, nets, sym, 2)[:2], 3)
