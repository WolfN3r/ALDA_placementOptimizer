"""
CostEvaluator computes exactly the ILP objective (plan ilp_warmstart_acceptance §7, phase 3).

Hand calculation, layout: A 2x1 at (0, 0), B 4x2 at (2.2, 0), C 1x1 (variant 1) at (0, 1.3), all nmos:
W = 6.2, H = 2.3; block centres A (1, 0.5), B (4.2, 1), C (0.5, 1.8).
  n1 A-B    3.2 + 0.5 = 3.7;  n2 A-B-C  (4.2 - 0.5) + (1.8 - 0.5) = 5.0;  2 counted nets
  n3 is A-A (one block) and VDD/VSS are power nets: no HPWL, not counted
  rails: VDD A.p y 0.5 -> 2.3 - 0.5 = 1.8, B.q y 1.5 -> 0.8; VSS C.r y 1.3 + 0.25 = 1.55; sum 4.15, 3 pins
"""
import pytest

from cost_evaluator import CostEvaluator, CostWeights


def _v(w, h, **pins):
    return {"main_bbox": {"x_min": 0.0, "y_min": 0.0, "x_max": w, "y_max": h}, "is_used": False,
            "pin_positions": {p: {"x": 0.0, "y": y} for p, y in pins.items()}}


BLOCKS = {
    "1": {"device_type": "nmos_rvt", "variants": [_v(2.0, 1.0, p=0.5, s=0.0)]},
    "2": {"device_type": "nmos_rvt", "variants": [_v(4.0, 2.0, q=1.5, s=0.0)]},
    "3": {"device_type": "nmos_rvt", "variants": [_v(9.0, 9.0, r=4.0), _v(1.0, 1.0, r=0.25)]},
}
NETS = [
    {"net_id": "n1", "net_type": "signal", "pins": ["B1_s", "B2_s"]},
    {"net_id": "n2", "net_type": "internal", "pins": ["B1_p", "B2_q", "B3_r"]},
    {"net_id": "n3", "net_type": "signal", "pins": ["B1_p", "B1_s"]},
    {"net_id": "vdda", "net_type": "power", "pins": ["B1_p", "B2_q"]},
    {"net_id": "vssa", "net_type": "power", "pins": ["B3_r"]},
]
POS = {"1": (0.0, 0.0), "2": (2.2, 0.0), "3": (0.0, 1.3)}
VMAP = {"1": 0, "2": 0, "3": 1}

# (weights, rails, expected). ar_weight * target_ar <= area_weight: no phantom W/H (OPEN-029).
CASES = {
    # 1*(6.2+2.3) + 2/2*(3.7+5.0) + 2/3*4.15 + 0.5*max(0, 6.2-1.5*2.3=2.75, 2.3-9.3)
    "weights":   (CostWeights(1.0, 2.0, 0.5, 1.5), True, 8.5 + 8.7 + 8.3 / 3 + 1.375),
    # 8.5 + 8.7/2 + 4.15/3 + (6.2 - 2.3)
    "default":   (CostWeights(1.0, 1.0, 1.0, 1.0), True, 8.5 + 4.35 + 4.15 / 3 + 3.9),
    # rails off: the power nets still have no HPWL
    "no_rails":  (CostWeights(1.0, 1.0, 1.0, 1.0), False, 8.5 + 4.35 + 3.9),
}


@pytest.mark.parametrize("case", CASES)
def test_cost_evaluator_hand_calculation(case):
    weights, rails, expected = CASES[case]
    ev = CostEvaluator(BLOCKS, NETS, weights, use_power_rails=rails)
    assert ev.evaluate(POS, VMAP) == pytest.approx(expected, abs=1e-9)


@pytest.mark.parametrize("case", CASES)
def test_gurobi_objective_with_fixed_layout_is_the_same(case, monkeypatch):
    gp = pytest.importorskip("gurobipy")
    from ilp_optimizer import GurobiParams, _solve_mip_gurobi
    weights, rails, expected = CASES[case]
    solved = []

    class FixedModel(gp.Model):
        def optimize(self, *a, **k):
            self.update()
            for b, (px, py) in POS.items():
                for name, v in ((f"x_{b}", px), (f"y_{b}", py)):
                    var = self.getVarByName(name)
                    var.LB = var.UB = v
            self.getVarByName("s_3_1").LB = 1.0
            super().optimize(*a, **k)
            solved.append(self.ObjVal)

    monkeypatch.setattr(gp, "Model", FixedModel)
    # big canvas bound: 15+ um from block 3's variant 0
    _solve_mip_gurobi(list(BLOCKS), BLOCKS, NETS, [], weights.area_weight, weights.wirelength_weight,
                      weights.aspect_ratio_weight, weights.target_aspect_ratio, None,
                      GurobiParams(verbose=False, debug=False, log_file="", mip_gap=0.0,
                                   break_mirror_symmetry=False), use_power_rails=rails)
    assert solved[0] == pytest.approx(expected, abs=1e-4)


def test_cost_is_translation_invariant():
    ev = CostEvaluator(BLOCKS, NETS, CASES["weights"][0], use_power_rails=True)
    moved = {b: (x + 5.0, y - 7.0) for b, (x, y) in POS.items()}
    assert ev.evaluate(moved, VMAP) == pytest.approx(CASES["weights"][2], abs=1e-9)


def test_breakdown_keeps_the_physical_metrics():
    # area 6.2*2.3, AR 6.2/2.3; HPWL metric as before: 3.7 + 5.0 + 0 (n3: one block) + rails 4.15
    b = CostEvaluator(BLOCKS, NETS, CASES["weights"][0], use_power_rails=True).evaluate_breakdown(POS, VMAP)
    assert b.area_um2 == pytest.approx(14.26, abs=1e-9)
    assert b.aspect_ratio == pytest.approx(6.2 / 2.3, abs=1e-9)
    assert b.hpwl_um == pytest.approx(12.85, abs=1e-9)
    assert b.cost == pytest.approx(CASES["weights"][2], abs=1e-9)
