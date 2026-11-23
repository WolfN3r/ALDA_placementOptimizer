"""
Every warmup produces a legal layout (plan ilp_warmstart_acceptance §6, phase 5).

Legal = placement_rules.check_legal (L1-L7) with the ILP's own mirror anchors. Hand-built sets in
warmup_sets.py; real netlists through the generators and 101's own node / symmetry building.
"""
import json
import random

import pytest

from cost_evaluator import CostEvaluator
from placement_rules import check_legal, mirror_anchors, variant_dims
from warmup_manager import WarmupManager, WarmupStrategy, _worker
from warmup_sets import COLUMN, SETS, n

WARMUPS = ["corp", "spsa", "bstar", "contour", "spring", "pso"]
N_SEEDS = 5


def _strategy(name, sym):
    cls = WarmupManager._resolve_strategy(name)
    kw = {"timeout_sec": 0.5} if name == "spsa" else {}
    return cls(sym_groups=sym, **kw)


def _anchors(blocks, nets, sym):
    return mirror_anchors(blocks, sym, CostEvaluator(blocks, nets)._terms.n_rail_pins > 0)


def _run(name, blocks, nets, sym, seed):
    st = _strategy(name, sym)
    pos = st.run_single(blocks, nets, seed, CostEvaluator(blocks, nets))
    return {b: v[:2] for b, v in pos.items()}, st.get_variant_map()


# ── 5a: every SP / B*-tree state ──────────────────────────────────────────────

@pytest.mark.parametrize("name", SETS)
@pytest.mark.parametrize("topo", ["SequencePairTopology", "BStarTopology"])
def test_every_state_is_legal(topo, name):
    import bstar_topology, seqpair_topology
    cls = getattr(seqpair_topology if topo.startswith("Seq") else bstar_topology, topo)
    blocks, nets, sym = SETS[name]
    anchors = _anchors(blocks, nets, sym)
    random.seed(3)
    t = cls(blocks, nets, sym_groups=sym, anchors=anchors)
    t.seed(blocks, mode="random")
    for i in range(300):
        assert check_legal(t.decode(), t.get_variant_map(), blocks, sym, anchors) == [], f"state {i}"
        t.perturb(1.0)


# ── warmups on the hand-built sets ────────────────────────────────────────────

@pytest.mark.parametrize("name", SETS)
@pytest.mark.parametrize("wu", WARMUPS)
def test_warmup_is_legal(wu, name):
    blocks, nets, sym = SETS[name]
    for seed in range(N_SEEDS):
        pos, vmap = _run(wu, blocks, nets, sym, seed)
        assert check_legal(pos, vmap, blocks, sym, _anchors(blocks, nets, sym)) == [], f"seed {seed}"


@pytest.mark.parametrize("wu", ["corp", "contour", "spring", "pso"])
def test_warmup_reaches_every_variant(wu):
    # SA warmups (spsa, bstar) change variants by moves; the others must pick from all of them
    blocks, nets, sym = SETS["paired"]
    seen = {b: set() for b in blocks}
    for seed in range(40):
        for b, k in _run(wu, blocks, nets, sym, seed)[1].items():
            seen[b].add(k)
    assert seen == {b: set(range(len(variant_dims(blk)))) for b, blk in blocks.items()}


@pytest.mark.parametrize("wu", WARMUPS)
def test_seeds_give_different_layouts(wu):
    blocks, nets, sym = SETS["paired"]
    layouts = {tuple(sorted(_run(wu, blocks, nets, sym, s)[0].items())) for s in range(7)}
    assert len(layouts) >= 2      # PSO ran seed 0 every time (code audit H2)


# ── building blocks ───────────────────────────────────────────────────────────

def test_corp_connectivity_order():
    # A-B twice, A-C, C-D, C-E, C-F; G alone. Degrees: C 4, A 3, B 2, D E F 1.
    # C first; A, D, E, F each have 1 link to it -> A (largest degree); B has 2 links to A; D, E, F; G
    from corp_placer import connectivity_order
    links = ["AB", "AB", "AC", "CD", "CE", "CF"]
    nets = [{"net_id": f"n{i}", "net_type": "signal", "pins": [f"B{a}_p" for a in l]}
            for i, l in enumerate(links)]
    assert connectivity_order(list("ABCDEFG"), nets) == list("CABDEFG")


def test_settle_keeps_the_relative_order():
    # three nmos 2x1 (spacing 0.2 / 0.3): B right of A (x slack -0.7 > y slack -1.2); C above both
    from warmup_units import settle
    blocks = {b: n((2.0, 1.0)) for b in "ABC"}
    got = settle({"A": (0.0, 0.0), "B": (1.5, 0.1), "C": (0.5, 2.0)}, {b: (2.0, 1.0) for b in "ABC"}, blocks)
    assert got == pytest.approx({"A": (0.0, 0.0), "B": (2.2, 0.0), "C": (0.0, 1.3)})


def test_orient_puts_the_anchors_into_the_lower_half():
    from warmup_units import orient
    dims = {"1": (4.0, 2.0), "2": (2.0, 1.0), "3": (1.0, 1.0)}
    good = {"1": (0.0, 0.0), "2": (4.2, 0.0), "3": (0.0, 2.3)}                # W 6.2, H 3.3
    flipped = {"1": (2.2, 1.3), "2": (0.0, 2.3), "3": (5.2, 0.0)}             # mirrored in x and y
    assert orient(good, dims, ("1", "1")) == pytest.approx(good)
    assert orient(flipped, dims, ("1", "1")) == pytest.approx(good)
    assert orient(flipped, dims, (None, None)) == pytest.approx(flipped)


@pytest.mark.parametrize("name", ["paired", "two_axes", "column"])
def test_symmetric_island_is_legal(name):
    from placement_rules import pick_variants
    from warmup_units import symmetric_island
    blocks, _, sym = SETS[name]
    for group in sym:
        members = {str(b) for p in group["pairs"] for b in p} | set(group["self_symmetric"])
        sub = {b: blocks[b] for b in blocks if b in members}
        for seed in range(20):
            rng = random.Random(seed)
            vmap = pick_variants(sub, [group], rng)
            pos = symmetric_island(sub, group, vmap, rng)
            assert check_legal(pos, vmap, sub, [group]) == [], f"seed {seed}"


def test_column_variants_are_the_lowest():
    # 1: 3x1 or 1x3, 2: 2x1 or 1x2, 3: 2x2
    from warmup_units import column_variants
    blocks, _, sym = COLUMN
    assert column_variants(blocks, sym[0]) == {"1": 0, "2": 0, "3": 0}


# ── manager ───────────────────────────────────────────────────────────────────

class _Overlapping(WarmupStrategy):
    def __init__(self, sym_groups=None):
        pass

    def run_single(self, blocks, nets, seed, evaluator, t0=None, trace=False):
        return {b: (0.0, 0.0, *variant_dims(blk)[0]) for b, blk in blocks.items()}

    def get_variant_map(self):
        return {"1": 0, "2": 0}


def test_an_illegal_result_is_rejected_by_the_worker():
    blocks = {"1": n((2.0, 1.0)), "2": n((2.0, 1.0))}
    with pytest.raises(ValueError, match="L4 1/2"):
        _worker(_Overlapping, {"sym_groups": []}, blocks, [], 0, CostEvaluator(blocks, []))


# ── real netlists ─────────────────────────────────────────────────────────────

NETLISTS = ["a11", "m01", "sky01", pytest.param("sky03", marks=pytest.mark.corpus)]


@pytest.fixture(scope="module")
def nodes():
    """(netlist, mode) -> (blocks, nets, sym_groups) as 101 hands them to the ILP."""
    import importlib.util
    from functools import lru_cache
    from pathlib import Path
    scripts = Path(__file__).resolve().parents[2]

    def load(f):
        spec = importlib.util.spec_from_file_location("w_" + f[:3], scripts / f)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    g011, g012, o101 = (load(f) for f in ("011_netlisBlocksGenerator.py", "012_pdkDeviceGenerator.py",
                                          "101_placementOptimizer.py"))
    o101.WARMUP_N_RUNS, o101.RUN_MODE = 0, ""
    o101.TOPOLOGY, o101.OPTIMIZER = "SequencePairTopology", "SimulatedAnnealingOptimizer"

    @lru_cache(maxsize=None)
    def build(net, mode):
        import pipeline
        path = str(next((scripts.parent / "#Netlists").glob(net + "_*.sp")))
        data = g012.run(path, 1, "sky130", (), mode) if net.startswith("sky") else g011.run(path, 1, mode)
        got = {}

        class Stop(Exception):
            pass

        def capture(self, blocks, nets, **k):
            got["x"] = (blocks, nets, self._sym_groups)
            raise Stop
        mp = pytest.MonkeyPatch()
        mp.setattr(pipeline.OptimizationPipeline, "run", capture)
        try:
            o101.optimize(json.loads(json.dumps(data)))
        except Stop:
            pass
        finally:
            mp.undo()
        return got["x"]
    return build


@pytest.mark.parametrize("wu", WARMUPS)
@pytest.mark.parametrize("mode", ["matched", "balanced", "mirrored"])
@pytest.mark.parametrize("net", NETLISTS)
def test_warmup_is_legal_on_netlists(net, mode, wu, nodes):
    blocks, nets, sym = nodes(net, mode)
    pos, vmap = _run(wu, blocks, nets, sym, 1)
    assert check_legal(pos, vmap, blocks, sym, _anchors(blocks, nets, sym)) == []
