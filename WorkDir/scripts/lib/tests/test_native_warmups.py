"""
Native (Rust) spring, CORP spring and PSO swarm kernels vs the Python reference (plan
native_sa_kernel phase 3, §9). The Python code is the specification.

Spring and CORP draw their start positions in Python, so a native run must equal Python's exactly
(only the rare random push of two coincident blocks uses the kernel's own RNG). PSO draws from the
kernel's RNG every step: its particle cost must equal Python's exactly, its loop fed with Python's
random stream must equal Python's run exactly, and its own runs are checked for reproducibility,
legality and a result no worse than Python's.
Skipped when alda_native is not installed (build: `maturin develop --release` in native/).
"""
import functools
import math
import random
import statistics

import pytest

import corp_placer
import native
import spring_warmup
from cost_evaluator import CostEvaluator
from placement_rules import check_legal, mirror_anchors
from pso_optimizer import PSOConfig, PSOOptimizer
from pso_topology import PSOTopology
from pso_warmup import PSOWarmup
from sa_optimizer import SAConfig
from spring_warmup import SpringWarmup
from warmup_sets import SETS
from warmup_units import build_units, place_members, unit_gap, warmup_variants

pytestmark = pytest.mark.skipif(native.module() is None, reason="alda_native not installed")

NETLISTS = [("a11", "balanced"), ("m01", "mirrored"), ("sky01", "balanced"), ("sky03", "balanced")]


def _cases(nodes):
    yield from ((name, *SETS[name]) for name in SETS)
    yield from ((f"{net}/{mode}", *nodes(net, mode)) for net, mode in NETLISTS)


def _both(monkeypatch, run):
    """run() on the native path, then on the Python path."""
    nat = run()
    monkeypatch.setenv("ALDA_NATIVE", "0")
    py = run()
    monkeypatch.delenv("ALDA_NATIVE")
    return nat, py


# ── 1: spring warmup equal to Python ──────────────────────────────────────────

def test_spring_equals_python(nodes, monkeypatch):
    for name, blocks, nets, sym in _cases(nodes):
        ev = CostEvaluator(blocks, nets)
        for seed in (0, 1):
            def run():
                st = SpringWarmup(sym_groups=sym)
                return st.run_single(blocks, nets, seed, ev), st.get_variant_map()
            nat, py = _both(monkeypatch, run)
            assert nat == py, f"{name} seed {seed}"


# ── 2: spring, coincident blocks: random push from the kernel's RNG ───────────

def test_spring_coincident_blocks_are_pushed_apart():
    # canvas smaller than the blocks: uniform(w/2, max(w/2, canvas - w/2)) starts both at (2.5, 2.5)
    args = ([0, 1], {0: 5.0, 1: 5.0}, {0: 5.0, 1: 5.0}, {}, {(0, 1): 6.0}, {(0, 1): 6.0}, 1.0)
    runs = [spring_warmup._run_once(*args, seed=3, n_iter=50) for _ in range(2)]
    assert runs[0] == runs[1]
    cx, cy = runs[0]
    assert all(math.isfinite(v) for v in (*cx.values(), *cy.values()))
    assert (cx[0], cy[0]) != (cx[1], cy[1])


# ── 3: CORP spring equal to Python ────────────────────────────────────────────

def test_corp_spring_equals_python(nodes, monkeypatch):
    for name, blocks, nets, _ in _cases(nodes):
        for seed in (0, 1):
            nat, py = _both(monkeypatch, lambda: corp_placer.run_corp_spring(blocks, nets, seed=seed))
            assert nat == py, f"{name} seed {seed}"


# ── 4: PSO particle cost equal to Python on random positions ──────────────────

def test_pso_particle_cost_equals_python(nodes):
    cfg = PSOConfig()
    for name, blocks, nets, sym in _cases(nodes):
        ev = CostEvaluator(blocks, nets)
        anchors = mirror_anchors(blocks, sym, ev.has_rail_pins)
        rng = random.Random(4)
        vmaps = [warmup_variants(blocks, sym, i, rng) for i in range(3)]
        units = [build_units(blocks, sym, vm, rng, anchors) for vm in vmaps]
        n = len(units[0])
        gap = {(a, b): unit_gap(units[0][a], units[0][b], blocks) for a in range(n) for b in range(a + 1, n)}
        canvas = 3.0 * math.sqrt(sum(u.w * u.h for u in units[0]))
        kernel = native.PSOKernel(blocks, ev, units, vmaps, gap, (None, None), canvas, cfg)
        for i in range(3):
            for s in range(100):
                pos = {k: (rng.uniform(0.0, canvas), rng.uniform(0.0, canvas)) for k in range(n)}
                # pso_optimizer._overlap_penalty
                total = 0.0
                for (a, b), (gx, gy) in gap.items():
                    (xa, ya), (xb, yb) = pos[a], pos[b]
                    (wa, ha), (wb, hb) = (units[i][a].w, units[i][a].h), (units[i][b].w, units[i][b].h)
                    vx = (wa + wb) / 2.0 + gx - abs((xa + wa / 2.0) - (xb + wb / 2.0))
                    vy = (ha + hb) / 2.0 + gy - abs((ya + ha / 2.0) - (yb + hb / 2.0))
                    if vx > 0.0 and vy > 0.0:
                        total += vx * vy
                overlap = cfg.overlap_penalty_w * total
                want = (ev.evaluate(place_members(pos, units[i]), vmaps[i]) + overlap, overlap)
                assert kernel.cost(i, pos) == want, f"{name} particle {i} state {s}"


# ── 4b: PSO swarm loop fed with Python's random stream equals Python ──────────

def test_pso_loop_with_python_draws_equals_python(nodes, monkeypatch):
    monkeypatch.setattr(native.PSOKernel, "run", functools.partialmethod(native.PSOKernel.run, exact=True))
    for name, blocks, nets, sym in _cases(nodes):
        ev = CostEvaluator(blocks, nets)
        for seed in (0, 1):
            def run():
                topo = PSOTopology(blocks, nets, sym_groups=sym)
                topo.seed(blocks)
                r = PSOOptimizer(topo, ev, SAConfig(), pso_config=PSOConfig(max_iter=100, seed=seed)).run()
                return r.best_cost, topo.decode(), topo.get_variant_map()
            nat, py = _both(monkeypatch, run)
            assert nat == py, f"{name} seed {seed}"


# ── 5: PSO warmup: reproducible, legal, not worse than Python ─────────────────

def _pso_warmup(blocks, nets, sym, ev, seed):
    st = PSOWarmup(sym_groups=sym)
    out = st.run_single(blocks, nets, seed, ev)
    return {b: v[:2] for b, v in out.items()}, st.get_variant_map()


def test_pso_is_reproducible_and_legal(nodes):
    for name, blocks, nets, sym in _cases(nodes):
        ev = CostEvaluator(blocks, nets)
        anchors = mirror_anchors(blocks, sym, ev.has_rail_pins)
        runs = [_pso_warmup(blocks, nets, sym, ev, 5) for _ in range(2)]
        assert runs[0] == runs[1], name
        pos, vmap = runs[0]
        assert check_legal(pos, vmap, blocks, sym, anchors) == [], name


def test_pso_not_worse_than_python(nodes, monkeypatch):
    blocks, nets, sym = nodes("sky01", "balanced")
    ev = CostEvaluator(blocks, nets)

    def median_cost():
        return statistics.median(ev.evaluate(*_pso_warmup(blocks, nets, sym, ev, s)) for s in range(9))
    nat, py = _both(monkeypatch, median_cost)
    assert nat <= py * 1.02, f"native {nat:.3f} vs python {py:.3f}"


# ── 6: PSO observer gets every improvement on the native path ─────────────────

def test_pso_native_reports_improvements(nodes):
    blocks, nets, sym = nodes("sky01", "balanced")
    ev = CostEvaluator(blocks, nets)

    class Rec:
        def __init__(self):
            self.events = []

        def on_improvement(self, iteration, cost, positions):
            self.events.append((iteration, cost, positions))

        def on_termination(self, *a):
            pass
    rec = Rec()
    topo = PSOTopology(blocks, nets, sym_groups=sym)
    topo.seed(blocks)
    PSOOptimizer(topo, ev, SAConfig(), observer=rec, pso_config=PSOConfig(max_iter=200, seed=1)).run()
    assert rec.events
    its, costs = [e[0] for e in rec.events], [e[1] for e in rec.events]
    assert its == sorted(its) and all(a > b for a, b in zip(costs, costs[1:]))
    assert all(set(e[2]) == set(blocks) for e in rec.events)


# ── 7: ALDA_NATIVE=0 runs today's Python path ─────────────────────────────────

def test_native_off_runs_the_python_path(nodes, monkeypatch):
    blocks, nets, sym = nodes("sky01", "balanced")
    ev = CostEvaluator(blocks, nets)
    monkeypatch.setenv("ALDA_NATIVE", "0")

    def boom(*a, **k):
        raise AssertionError("native kernel called")
    for f in ("spring_run", "corp_run", "PSOKernel"):
        monkeypatch.setattr(native, f, boom)
    SpringWarmup(sym_groups=sym).run_single(blocks, nets, 0, ev)
    corp_placer.run_corp_spring(blocks, nets, seed=0)
    _pso_warmup(blocks, nets, sym, ev, 0)
