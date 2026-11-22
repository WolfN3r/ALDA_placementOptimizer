"""
ILP model contract: canvas bound / big-M (OPEN-026) and shared variants of pair partners (OPEN-033).

Expected values are hand calculations. Spacings (x, y in µm) from gpdk090_device_rules.json:
nmos-nmos, pmos-pmos, res-res 0.2, 0.3; nmos-pmos (WPE) 2.0, 3.0.
"""
import importlib.util
import logging
from pathlib import Path

import pytest

_SCRIPTS = Path(__file__).resolve().parents[2]


def _load_101():
    spec = importlib.util.spec_from_file_location("p101", _SCRIPTS / "101_placementOptimizer.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _block(device_type, *sizes):
    return {"device_type": device_type, "variants": [
        {"main_bbox": {"x_min": 0.0, "y_min": 0.0, "x_max": w, "y_max": h},
         "is_used": k == 0, "pin_positions": {}} for k, (w, h) in enumerate(sizes)]}


# ── OPEN-026 ──────────────────────────────────────────────────────────────────

_PAIRS = [{"axis": "vertical", "pairs": [["1", "2"], ["3", "4"]], "self_symmetric": []}]

# (blocks, sym_groups, optimal W + H)
CASES = {
    # stack 1.5 + (1 + 0.3 + 1) = 3.8; row would be 3.2 + 1 = 4.2
    "two_nmos": ([("nmos_rvt", 1.5, 1.0)] * 2, [], 3.8),
    # row (1 + 0.2 + 1) + 10 = 12.2; stack would be 1 + 20.3
    "two_res_row": ([("res_poly", 1.0, 10.0)] * 2, [], 12.2),
    # row (3·1 + 2·0.2) + 10 = 13.4: two gaps in x
    "three_res_row": ([("res_poly", 1.0, 10.0)] * 3, [], 13.4),
    # stack 10 + (3·1 + 2·0.3) = 13.6: two gaps in y, no self-symmetric nodes
    "three_res_stack": ([("res_poly", 10.0, 1.0)] * 3, [], 13.6),
    # pairs stacked on the shared axis (1.5 + 0.2 + 1.5) + (1 + 3 + 1) = 8.2;
    # one row with the pmos pair inside would be (3.2 + 2·(2 + 1.5)) + 1 = 11.2
    "two_pairs": ([("nmos_rvt", 1.5, 1.0)] * 2 + [("pmos_rvt", 1.5, 1.0)] * 2, _PAIRS, 8.2),
}


@pytest.mark.parametrize("case", CASES)
def test_canvas_bound_keeps_optimum_feasible(case):
    """Regression OPEN-026: MILP infeasible for 2 single-variant blocks and for 2 pairs, and
    the optimum cut off for 3 blocks (22.5 reported as optimal instead of 13.4 / 13.6);
    cause: _big_m gave one spacing gap, too little for an inactive r-row and for the box."""
    pytest.importorskip("gurobipy")
    from ilp_optimizer import GurobiParams, _solve_mip_gurobi
    specs, sym, expected = CASES[case]
    blocks = {str(i + 1): _block(t, (w, h)) for i, (t, w, h) in enumerate(specs)}
    pos, _, term = _solve_mip_gurobi(
        list(blocks), blocks, [], sym, 1.0, 0.0, 0.0, 1.0, None,
        GurobiParams(verbose=False, debug=False, mip_gap=0.0, log_file=""), use_power_rails=False)
    assert term == "optimal"
    W = max(pos[b][0] + specs[int(b) - 1][1] for b in pos)
    H = max(pos[b][1] + specs[int(b) - 1][2] for b in pos)
    assert W + H == pytest.approx(expected, abs=1e-4)


# ── OPEN-033 ──────────────────────────────────────────────────────────────────

def _dims(block):
    return [(v["main_bbox"]["x_max"], v["main_bbox"]["y_max"]) for v in block["variants"]]


def test_pair_with_equal_variants_is_unchanged(caplog):
    """Regression OPEN-033 (guard): equal variant lists stay as they are, no warning."""
    sizes = [(2.0, 1.5), (1.5, 2.0)]
    blocks = {"1": _block("nmos_rvt", *sizes), "2": _block("nmos_rvt", *sizes)}
    with caplog.at_level(logging.WARNING):
        _load_101()._share_pair_variants(blocks, [[1, 2]])
    assert _dims(blocks["1"]) == _dims(blocks["2"]) == sizes
    assert not caplog.records


def test_pair_keeps_only_shared_variants_in_the_same_order(caplog):
    """Regression OPEN-033: partners with different variant lists mirrored off-axis by
    (w[b] - w[a]) / 2; cause: sym_x uses w[a] only and sym_var was skipped."""
    blocks = {"1": _block("nmos_rvt", (2.0, 1.5), (3.0, 1.0), (1.5, 2.0)),
              "2": _block("nmos_rvt", (1.5, 2.0), (2.0, 1.5))}
    with caplog.at_level(logging.WARNING):
        _load_101()._share_pair_variants(blocks, [[1, 2]])
    assert _dims(blocks["1"]) == _dims(blocks["2"]) == [(2.0, 1.5), (1.5, 2.0)]
    assert [r.levelname for r in caplog.records] == ["WARNING"]


def test_shared_variants_have_one_common_used_variant():
    """Regression OPEN-033: both partners start from the same index (SP seeds from is_used)."""
    blocks = {"1": _block("nmos_rvt", (3.0, 1.0), (2.0, 1.5), (1.5, 2.0)),   # used one is dropped
              "2": _block("nmos_rvt", (1.5, 2.0), (2.0, 1.5))}
    _load_101()._share_pair_variants(blocks, [[1, 2]])
    used = [[v["is_used"] for v in blocks[b]["variants"]] for b in ("1", "2")]
    assert used == [[True, False], [True, False]]


def test_pair_without_shared_variant_stops(caplog):
    """Regression OPEN-033: no shared variant → error logged, 101 stops."""
    blocks = {"1": _block("nmos_rvt", (2.0, 1.5)), "2": _block("nmos_rvt", (3.0, 1.0))}
    with caplog.at_level(logging.ERROR), pytest.raises(ValueError):
        _load_101()._share_pair_variants(blocks, [[1, 2]])
    assert [r.levelname for r in caplog.records] == ["ERROR"]
