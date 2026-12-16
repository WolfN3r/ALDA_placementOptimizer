"""
Directional aspect-ratio term (plan cli_cost_weights D4, step 7; tests approved 2026-12-05).

AR = W/H (2 = wide, 0.5 = tall), target r = target_ar, band k = ar_tol (≥ 1):
penalty = ar·max(0, W − r·k·H, (r/k)·H − W). Hand calculation, one block at (0, 0), no nets,
area = wl = ar = 1, so cost = (W + H) + penalty:
  10×20, r 0.5:        max(0, 10 − 10,  10 − 10) = 0   → 30
  10×20, r 2:          max(0, 10 − 40,  40 − 10) = 30  → 60
  20×10, r 2:          max(0, 20 − 20,  20 − 20) = 0   → 30
  20×10, r 0.5:        max(0, 20 − 5,   5 − 20)  = 15  → 45
  12×10, r 1, k 1:     max(0, 12 − 10,  10 − 12) = 2   → 24
  12×10, r 1, k 1.25:  max(0, 12 − 12.5, 8 − 12) = 0   → 22
"""
import pytest

import native
from cost_evaluator import CostEvaluator, CostWeights

CASES = {  # (W, H, r, k, expected cost)
    "tall_at_tall":   (10.0, 20.0, 0.5, 1.0, 30.0),
    "tall_at_wide":   (10.0, 20.0, 2.0, 1.0, 60.0),
    "wide_at_wide":   (20.0, 10.0, 2.0, 1.0, 30.0),
    "wide_at_tall":   (20.0, 10.0, 0.5, 1.0, 45.0),
    "near_square":    (12.0, 10.0, 1.0, 1.0, 24.0),
    "inside_band":    (12.0, 10.0, 1.0, 1.25, 22.0),
}


def _blocks(w, h):
    return {"1": {"block_id": 1, "device_type": "sky130A:p_ring", "variants": [
        {"main_bbox": {"x_min": 0.0, "y_min": 0.0, "x_max": w, "y_max": h}, "is_used": True,
         "pin_positions": {}}]}}


def _weights(r, k):
    return CostWeights.from_dict({"area": 1, "wl": 1, "ar": 1, "target_ar": r, "ar_tol": k})


@pytest.mark.parametrize("case", CASES)
def test_cost_evaluator_hand_calculation(case):
    w, h, r, k, expected = CASES[case]
    ev = CostEvaluator(_blocks(w, h), [], _weights(r, k))
    assert ev.evaluate({"1": (0.0, 0.0)}, {"1": 0}) == pytest.approx(expected, abs=1e-9)


@pytest.mark.parametrize("case", CASES)
def test_ilp_objective_with_fixed_layout_is_the_same(case, backend, monkeypatch):
    import milp
    from ilp_optimizer import SolverParams, _solve_mip
    w, h, r, k, expected = CASES[case]
    solved = []
    solve = milp.Model.solve

    def fixed_solve(self, *a, **kw):
        for name in ("x_1", "y_1"):
            var = self.var_by_name(name)
            var.lb = var.ub = 0.0
        res = solve(self, *a, **kw)
        solved.append(res.objective)
        return res

    monkeypatch.setattr(milp.Model, "solve", fixed_solve)
    _solve_mip(["1"], _blocks(w, h), [], [], 1.0, 1.0, 1.0, r, None,
               SolverParams(backend=backend, verbose=False, debug=False, log_file="", mip_gap=0.0,
                            break_mirror_symmetry=False), use_power_rails=False, ar_tol=k)
    assert solved[0] == pytest.approx(expected, abs=1e-4)


@pytest.mark.skipif(native.module() is None, reason="alda_native not installed")
@pytest.mark.parametrize("case", CASES)
def test_native_cost_is_the_same(case):
    from seqpair_topology import SequencePairTopology
    w, h, r, k, expected = CASES[case]
    blocks = _blocks(w, h)
    ev = CostEvaluator(blocks, [], _weights(r, k))
    topo = SequencePairTopology(blocks, [])
    topo.seed(blocks, mode="ordered")
    _, _, cost = native.SPKernel(topo, ev).pack_cost(topo)
    assert cost == pytest.approx(expected, abs=1e-9)


@pytest.mark.parametrize("k", [0.9, 0.0])
def test_ar_tol_below_one_is_rejected(k):
    with pytest.raises(ValueError):
        CostWeights.from_dict({"ar_tol": k})
