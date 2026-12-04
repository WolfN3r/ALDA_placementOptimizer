"""
Pin ILP (pin_optimizer._ilp) on both MILP backends — test approved 2026-12-04 (plan klayout_plugin/P01).

Hand calculation: A x 0..2, B x 4..6, both y 0..1, one signal pin each, slots y 0.3 / 0.7.
Pin centre x = edge ∓ _PIN_HALF 0.12: A right 1.88 / left 0.12, B left 4.12 / right 5.88.
Net A.p-B.p: facing sides give x span 4.12 - 1.88 = 2.24 (any other pair is longer: 4.0, 4.0, 5.76);
the same slot y gives y span 0 -> A right, B left, equal y.
"""
import pin_optimizer


def _bbox(x0, x1):
    return {"main_bbox": {"x_min": x0, "y_min": 0.0, "x_max": x1, "y_max": 1.0}, "pins": {"p": {}}}


def test_pins_face_each_other(backend):
    placed = {"A": _bbox(0.0, 2.0), "B": _bbox(4.0, 6.0)}
    nets = [{"net_id": "n", "net_type": "signal", "pins": ["BA_p", "BB_p"]}]
    slots_by = {"A": [0.3, 0.7], "B": [0.3, 0.7]}
    sig = [("A", "p"), ("B", "p")]
    ref_idx = {"BA_p": ("A", "p"), "BB_p": ("B", "p")}
    got = pin_optimizer._ilp(placed, nets, {}, {}, {}, slots_by, sig, ref_idx, backend)
    assert (got["A", "p"][0], got["B", "p"][0]) == ("right", "left")
    assert got["A", "p"][1] == got["B", "p"][1]
