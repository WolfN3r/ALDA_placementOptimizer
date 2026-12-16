"""
ILP model contract: canvas bound / big-M (OPEN-026) and shared variants of pair partners (OPEN-033).

Expected values are hand calculations. Spacings (µm, the same in x and y) from gaps_sky130A.json block_gap,
nmos and poly res in a p-ring, pmos in an n-ring: p_ring|p_ring 0.38, p_ring|n_ring 0.30, n_ring|n_ring 1.27.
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
    # stack 1.5 + (1 + 0.38 + 1) = 3.88; row would be 3.38 + 1 = 4.38
    "two_nmos": ([("sky130A:p_ring", 1.5, 1.0)] * 2, [], 3.88),
    # row (1 + 0.38 + 1) + 10 = 12.38; stack would be 1 + 20.38
    "two_res_row": ([("sky130A:p_ring", 1.0, 10.0)] * 2, [], 12.38),
    # row (3·1 + 2·0.38) + 10 = 13.76: two gaps in x
    "three_res_row": ([("sky130A:p_ring", 1.0, 10.0)] * 3, [], 13.76),
    # stack 10 + (3·1 + 2·0.38) = 13.76: two gaps in y, no self-symmetric nodes
    "three_res_stack": ([("sky130A:p_ring", 10.0, 1.0)] * 3, [], 13.76),
    # pairs stacked on the shared axis, the wider pmos row on top: (1.5 + 1.27 + 1.5) + (1 + 0.30 + 1) = 6.57;
    # one row p n n p would be (4·1.5 + 2·0.30 + 0.38) + 1 = 7.98
    "two_pairs": ([("sky130A:p_ring", 1.5, 1.0)] * 2 + [("sky130A:n_ring", 1.5, 1.0)] * 2, _PAIRS, 6.57),
}


@pytest.mark.parametrize("case", CASES)
def test_canvas_bound_keeps_optimum_feasible(case, backend):
    """Regression OPEN-026: MILP infeasible for 2 single-variant blocks and for 2 pairs, and
    the optimum cut off for 3 blocks (22.5 reported as optimal instead of 13.4 / 13.6);
    cause: _big_m gave one spacing gap, too little for an inactive r-row and for the box."""
    from ilp_optimizer import SolverParams, _solve_mip
    specs, sym, expected = CASES[case]
    blocks = {str(i + 1): _block(t, (w, h)) for i, (t, w, h) in enumerate(specs)}
    pos, _, term = _solve_mip(
        list(blocks), blocks, [], sym, 1.0, 0.0, 0.0, 1.0, None,
        SolverParams(backend=backend, verbose=False, debug=False, mip_gap=0.0, log_file=""),
        use_power_rails=False)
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
    blocks = {"1": _block("sky130A:p_ring", *sizes), "2": _block("sky130A:p_ring", *sizes)}
    with caplog.at_level(logging.WARNING):
        _load_101()._share_pair_variants(blocks, [[1, 2]])
    assert _dims(blocks["1"]) == _dims(blocks["2"]) == sizes
    assert not caplog.records


def test_pair_keeps_only_shared_variants_in_the_same_order(caplog):
    """Regression OPEN-033: partners with different variant lists mirrored off-axis by
    (w[b] - w[a]) / 2; cause: sym_x uses w[a] only and sym_var was skipped."""
    blocks = {"1": _block("sky130A:p_ring", (2.0, 1.5), (3.0, 1.0), (1.5, 2.0)),
              "2": _block("sky130A:p_ring", (1.5, 2.0), (2.0, 1.5))}
    with caplog.at_level(logging.WARNING):
        _load_101()._share_pair_variants(blocks, [[1, 2]])
    assert _dims(blocks["1"]) == _dims(blocks["2"]) == [(2.0, 1.5), (1.5, 2.0)]
    assert [r.levelname for r in caplog.records] == ["WARNING"]


def test_shared_variants_have_one_common_used_variant():
    """Regression OPEN-033: both partners start from the same index (SP seeds from is_used)."""
    blocks = {"1": _block("sky130A:p_ring", (3.0, 1.0), (2.0, 1.5), (1.5, 2.0)),   # used one is dropped
              "2": _block("sky130A:p_ring", (1.5, 2.0), (2.0, 1.5))}
    _load_101()._share_pair_variants(blocks, [[1, 2]])
    used = [[v["is_used"] for v in blocks[b]["variants"]] for b in ("1", "2")]
    assert used == [[True, False], [True, False]]


def test_pair_without_shared_variant_stops(caplog):
    """Regression OPEN-033: no shared variant → error logged, 101 stops."""
    blocks = {"1": _block("sky130A:p_ring", (2.0, 1.5)), "2": _block("sky130A:p_ring", (3.0, 1.0))}
    with caplog.at_level(logging.ERROR), pytest.raises(ValueError):
        _load_101()._share_pair_variants(blocks, [[1, 2]])
    assert [r.levelname for r in caplog.records] == ["ERROR"]
