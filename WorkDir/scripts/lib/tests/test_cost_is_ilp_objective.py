"""
CostEvaluator computes exactly the ILP objective (plan ilp_warmstart_acceptance §7, phase 3).

Hand calculation, layout: A 2x1 at (0, 0), B 4x2 at (2.38, 0), C 1x1 (variant 1) at (0, 1.38), all nmos
(sky130A p_ring|p_ring gap 0.38 in x and y): W = 6.38, H = 2.38; block centres A (1, 0.5), B (4.38, 1), C (0.5, 1.88).
  n1 A-B    3.38 + 0.5 = 3.88;  n2 A-B-C  (4.38 - 0.5) + (1.88 - 0.5) = 5.26;  2 counted nets
  n3 is A-A (one block) and VDD/VSS are power nets: no HPWL, not counted
  rails: VDD A.p y 0.5 -> 2.38 - 0.5 = 1.88, B.q y 1.5 -> 0.88; VSS C.r y 1.38 + 0.25 = 1.63; sum 4.39, 3 pins
"""
import pytest

from cost_evaluator import CostEvaluator, CostWeights


def _v(w, h, **pins):
    return {"main_bbox": {"x_min": 0.0, "y_min": 0.0, "x_max": w, "y_max": h}, "is_used": False,
            "pin_positions": {p: {"x": 0.0, "y": y} for p, y in pins.items()}}


BLOCKS = {
    "1": {"device_type": "sky130A:p_ring", "variants": [_v(2.0, 1.0, p=0.5, s=0.0)]},
    "2": {"device_type": "sky130A:p_ring", "variants": [_v(4.0, 2.0, q=1.5, s=0.0)]},
    "3": {"device_type": "sky130A:p_ring", "variants": [_v(9.0, 9.0, r=4.0), _v(1.0, 1.0, r=0.25)]},
}
NETS = [
    {"net_id": "n1", "net_type": "signal", "pins": ["B1_s", "B2_s"]},
    {"net_id": "n2", "net_type": "internal", "pins": ["B1_p", "B2_q", "B3_r"]},
    {"net_id": "n3", "net_type": "signal", "pins": ["B1_p", "B1_s"]},
    {"net_id": "vdda", "net_type": "power", "pins": ["B1_p", "B2_q"]},
    {"net_id": "vssa", "net_type": "power", "pins": ["B3_r"]},
]
POS = {"1": (0.0, 0.0), "2": (2.38, 0.0), "3": (0.0, 1.38)}
VMAP = {"1": 0, "2": 0, "3": 1}

# (weights, rails, expected). ar_weight * target_ar <= area_weight: no phantom W/H (OPEN-029).
CASES = {
    # 1*(6.38+2.38) + 2/2*(3.88+5.26) + 2/3*4.39 + 0.5*max(0, 6.38-1.5*2.38=2.81, 2.38-9.57)
    "weights":   (CostWeights(1.0, 2.0, 0.5, 1.5), True, 8.76 + 9.14 + 8.78 / 3 + 1.405),
    # 8.76 + 9.14/2 + 4.39/3 + (6.38 - 2.38)
    "default":   (CostWeights(1.0, 1.0, 1.0, 1.0), True, 8.76 + 4.57 + 4.39 / 3 + 4.0),
    # rails off: the power nets still have no HPWL
    "no_rails":  (CostWeights(1.0, 1.0, 1.0, 1.0), False, 8.76 + 4.57 + 4.0),
}


@pytest.mark.parametrize("case", CASES)
def test_cost_evaluator_hand_calculation(case):
    weights, rails, expected = CASES[case]
    ev = CostEvaluator(BLOCKS, NETS, weights, use_power_rails=rails)
    assert ev.evaluate(POS, VMAP) == pytest.approx(expected, abs=1e-9)


@pytest.mark.parametrize("case", CASES)
def test_ilp_objective_with_fixed_layout_is_the_same(case, backend, monkeypatch):
    import milp
    from ilp_optimizer import SolverParams, _solve_mip
    weights, rails, expected = CASES[case]
    solved = []
    solve = milp.Model.solve

    def fixed_solve(self, *a, **k):
        for b, (px, py) in POS.items():
            for name, v in ((f"x_{b}", px), (f"y_{b}", py)):
                var = self.var_by_name(name)
                var.lb = var.ub = v
        self.var_by_name("s_3_1").lb = 1.0
        res = solve(self, *a, **k)
        solved.append(res.objective)
        return res

    monkeypatch.setattr(milp.Model, "solve", fixed_solve)
    # big canvas bound: 15+ um from block 3's variant 0
    _solve_mip(list(BLOCKS), BLOCKS, NETS, [], weights.area_weight, weights.wirelength_weight,
               weights.aspect_ratio_weight, weights.target_aspect_ratio, None,
               SolverParams(backend=backend, verbose=False, debug=False, log_file="", mip_gap=0.0,
                            break_mirror_symmetry=False), use_power_rails=rails)
    assert solved[0] == pytest.approx(expected, abs=1e-4)


def test_cost_is_translation_invariant():
    ev = CostEvaluator(BLOCKS, NETS, CASES["weights"][0], use_power_rails=True)
    moved = {b: (x + 5.0, y - 7.0) for b, (x, y) in POS.items()}
    assert ev.evaluate(moved, VMAP) == pytest.approx(CASES["weights"][2], abs=1e-9)


def test_breakdown_keeps_the_physical_metrics():
    # area 6.38*2.38, AR 6.38/2.38; HPWL metric as before: 3.88 + 5.26 + 0 (n3: one block) + rails 4.39
    b = CostEvaluator(BLOCKS, NETS, CASES["weights"][0], use_power_rails=True).evaluate_breakdown(POS, VMAP)
    assert b.area_um2 == pytest.approx(15.1844, abs=1e-9)
    assert b.aspect_ratio == pytest.approx(6.38 / 2.38, abs=1e-9)
    assert b.hpwl_um == pytest.approx(13.53, abs=1e-9)
    assert b.cost == pytest.approx(CASES["weights"][2], abs=1e-9)
