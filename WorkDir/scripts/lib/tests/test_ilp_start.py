"""
ILP start builder (plan ilp_warmstart_acceptance §3, phase 4): the start sets x, y, s and r only
(HiGHS also the grid integers, plan klayout_plugin/P01); the solver completes W, H, HPWL, x_sym,
excess_ar and the grid integers. Run on both backends.

Layouts are hand-built and legal (placement_rules.check_legal); spacings from
gpdk090_device_rules.json: nmos-nmos x 0.2 / y 0.3, nmos-pmos (WPE) x 2.0 / y 3.0.
"""
import pytest

import milp
from cost_evaluator import CostEvaluator, CostWeights
from ilp_optimizer import SolverParams, _solve_mip, _start_directions
from placement_rules import check_legal, mirror_anchors

W = CostWeights(1.0, 1.0, 1.0, 1.0)


def _b(device_type, *sizes):
    return {"device_type": device_type, "variants": [
        {"main_bbox": {"x_min": 0.0, "y_min": 0.0, "x_max": w, "y_max": h},
         "pin_positions": {"p": {"x": 0.0, "y": h / 4}}} for w, h in sizes]}


def _n(*sizes):
    return _b("nmos_rvt", *sizes)


# ── r directions ──────────────────────────────────────────────────────────────
# k = 0 i left of j, 1 i below j, 2 j left of i, 3 j below i

def test_direction_is_the_largest_gap_minus_spacing():
    # nmos 2x1 at (0, 0), pmos 2x1 at (4.1, 3.5): x gap 2.1 - 2.0 = +0.1, y gap 2.5 - 3.0 = -0.5
    # (the raw y gap is the larger one, but too small)
    blocks = {"1": _n((2.0, 1.0)), "2": _b("pmos_rvt", (2.0, 1.0))}
    pos = {"1": (0.0, 0.0), "2": (4.1, 3.5)}
    dims = {"1": (2.0, 1.0), "2": (2.0, 1.0)}
    assert _start_directions(["1", "2"], pos, dims, blocks, set()) == {("1", "2"): 0}


@pytest.mark.parametrize("p2, k", [((1.2, 0.0), 0), ((0.0, 1.3), 1), ((-1.2, 0.0), 2), ((0.0, -1.3), 3)])
def test_the_four_directions(p2, k):
    blocks = {"1": _n((1.0, 1.0)), "2": _n((1.0, 1.0))}
    dims = {"1": (1.0, 1.0), "2": (1.0, 1.0)}
    assert _start_directions(["1", "2"], {"1": (0.0, 0.0), "2": p2}, dims, blocks, set()) == {("1", "2"): k}


def test_directions_skip_symmetric_pairs():
    blocks = {b: _n((1.0, 1.0)) for b in "123"}
    pos = {"1": (0.0, 0.0), "2": (1.2, 0.0), "3": (0.0, 1.3)}
    dims = {b: (1.0, 1.0) for b in "123"}
    assert set(_start_directions(list("123"), pos, dims, blocks, {("1", "2")})) == {("1", "3"), ("2", "3")}


# ── acceptance by the solver ─────────────────────────────────────────────────────

# 1 as variant 1 (1x2), 3 as variant 1 (1x1): variant-0 dims would overlap everything
VARIANT = (
    {"1": _n((9.0, 9.0), (4.0, 2.0)), "2": _n((2.0, 1.0)), "3": _n((9.0, 9.0), (1.0, 1.0))},
    {"1": (0.0, 0.0), "2": (4.2, 0.0), "3": (0.0, 2.3)}, {"1": 1, "2": 0, "3": 1}, [],
)
# two pairs, two self nodes (one between the partners), three free blocks; axis x = 4
PAIRED = (
    {"1": _n((2.0, 1.0), (1.0, 2.0)), "2": _n((2.0, 1.0), (1.0, 2.0)), "3": _n((1.0, 1.0)),
     "4": _n((1.0, 1.0)), "5": _n((1.0, 3.0), (3.0, 1.0)), "6": _n((1.0, 2.0)),
     "7": _n((1.0, 2.0), (2.0, 1.0)), "8": _n((1.0, 1.0)), "9": _n((1.0, 1.0))},
    {"5": (2.5, 0.0), "1": (1.9, 1.3), "2": (4.1, 1.3), "6": (3.5, 2.6), "3": (2.3, 2.6),
     "4": (4.7, 2.6), "7": (0.0, 0.0), "8": (6.3, 0.0), "9": (6.3, 1.3)},
    {"1": 0, "2": 0, "3": 0, "4": 0, "5": 1, "6": 0, "7": 1, "8": 0, "9": 0},
    [{"axis": "vertical", "pairs": [["1", "2"], ["3", "4"]], "self_symmetric": ["5", "6"]}],
)
NETS = [
    {"net_id": "n1", "net_type": "signal", "pins": ["B1_p", "B2_p"]},
    {"net_id": "n2", "net_type": "signal", "pins": ["B1_p", "B2_p", "B3_p"]},
    {"net_id": "vdda", "net_type": "power", "pins": ["B1_p", "B2_p"]},
    {"net_id": "vssa", "net_type": "power", "pins": ["B3_p"]},
]
LAYOUTS = {"variant": VARIANT, "paired": PAIRED}


def _solve(monkeypatch, backend, blocks, pos, vmap, sym, rails=True):
    """Returns (objective of the first incumbent, {variable name: start}) of one solve with the start.
    An accepted start is the first incumbent on both backends (checked 2026-12-04)."""
    starts: dict[str, float] = {}
    incumbents: list[float] = []
    solve = milp.Model.solve

    def spy_solve(self, *a, **k):
        starts.update({v.name: val for v, val in self.start.items()})
        k["on_solution"] = lambda obj, _values: incumbents.append(obj)
        return solve(self, *a, **k)

    monkeypatch.setattr(milp.Model, "solve", spy_solve)
    _solve_mip(list(blocks), blocks, NETS, sym, W.area_weight, W.wirelength_weight,
               W.aspect_ratio_weight, W.target_aspect_ratio, pos,
               SolverParams(backend=backend, verbose=False, debug=False, log_file="", time_limit=10),
               use_power_rails=rails, variant_map=vmap)
    return (incumbents[0] if incumbents else None), starts


@pytest.mark.parametrize("rails", [True, False])
@pytest.mark.parametrize("name", LAYOUTS)
def test_legal_start_is_accepted_with_its_cost(name, rails, backend, monkeypatch):
    blocks, pos, vmap, sym = LAYOUTS[name]
    anchors = mirror_anchors(blocks, sym, rails)
    assert check_legal(pos, vmap, blocks, sym, anchors) == []
    first, _ = _solve(monkeypatch, backend, blocks, pos, vmap, sym, rails)
    expected = CostEvaluator(blocks, NETS, W, use_power_rails=rails).evaluate(pos, vmap)
    assert first == pytest.approx(expected, rel=1e-4)


def test_start_on_the_wrong_side_costs_a_wider_canvas(backend, monkeypatch):
    # Mirrored in x, block 1's centre 4.2 is right of W/2 = 3.1. The ILP no longer flips the
    # start (the warmups hold the anchors since phase 5). The solver completes it with W = 2 * 4.2
    # = 8.4 instead of 6.2 (mirror_x: 2x + w <= W): area term +2.2, AR term (W - H) +2.2.
    blocks, pos, vmap, sym = VARIANT
    mirrored = {"1": (2.2, 0.0), "2": (0.0, 0.0), "3": (5.2, 2.3)}
    assert check_legal(mirrored, vmap, blocks, sym, mirror_anchors(blocks, sym, True)) != []
    first, _ = _solve(monkeypatch, backend, blocks, mirrored, vmap, sym)
    expected = CostEvaluator(blocks, NETS, W).evaluate(mirrored, vmap) + 2.2 + 2.2
    assert first == pytest.approx(expected, rel=1e-4)


def test_illegal_start_is_not_accepted(backend, monkeypatch):
    blocks, pos, vmap, sym = VARIANT
    illegal = {**pos, "2": (3.0, 0.0)}   # overlaps 1
    first, _ = _solve(monkeypatch, backend, blocks, illegal, vmap, sym)
    assert first != pytest.approx(CostEvaluator(blocks, NETS, W).evaluate(illegal, vmap), rel=1e-4)


def test_only_x_y_s_r_have_a_start(backend, monkeypatch):
    # HiGHS also gets the grid integers gx, gy (it keeps only the given integers fixed)
    blocks, pos, vmap, sym = PAIRED
    _, starts = _solve(monkeypatch, backend, blocks, pos, vmap, sym)
    grid = {"gx", "gy"} if backend == "highs" else set()
    assert {n.split("_")[0] for n in starts} == {"x", "y", "s", "r"} | grid
    assert not any(n.startswith("x_sym") for n in starts)
    assert {n: starts[n] for n in ("s_5_0", "s_5_1", "s_7_0", "s_7_1")} == {
        "s_5_0": 0.0, "s_5_1": 1.0, "s_7_0": 0.0, "s_7_1": 1.0}
    if backend == "highs":   # grid integer = position / GRID (0.005): block 5 x 2.5, block 1 y 1.3
        assert (starts["gx_5"], starts["gy_1"]) == (500, 260)


# ── no solution ───────────────────────────────────────────────────────────────

@pytest.mark.parametrize("start", [True, False])
def test_no_solution_keeps_the_variants_of_the_start(start, backend, monkeypatch):
    """Regression OPEN-044: the fallback layout gets wrong block sizes; cause: without a
    Gurobi solution the warm positions were returned with variant 0 for every block."""
    blocks, pos, vmap, sym = VARIANT
    solve = milp.Model.solve

    def infeasible_solve(self, *a, **k):
        self.add_constr(self.var_by_name("W") <= -1.0)
        return solve(self, *a, **k)

    monkeypatch.setattr(milp.Model, "solve", infeasible_solve)
    got_pos, got_vmap, term = _solve_mip(
        list(blocks), blocks, NETS, sym, 1.0, 1.0, 1.0, 1.0, pos if start else None,
        SolverParams(backend=backend, verbose=False, debug=False, log_file=""),
        variant_map=vmap if start else None)
    assert term == "infeasible"
    # no start: the topology's row-pack is used, which is built with variant 0
    assert (got_pos, got_vmap) == ((pos, vmap) if start else (None, {"1": 0, "2": 0, "3": 0}))
