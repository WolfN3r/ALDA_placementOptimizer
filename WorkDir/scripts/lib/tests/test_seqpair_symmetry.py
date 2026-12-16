"""
Sequence-pair decode with symmetry groups: both partners of a pair share one y
(Balasa & Lampaert 2000, IEEE TCAD 19(7): pairs are mirrored about a vertical axis,
so y_a = y_b). Approved 2026-11-29.

Sizes (w × h) are chosen here, partners equal: 0, 1 2×3; 2, 3 1.5×4; free blocks 4 3×2.5,
5 1×5.3. All nmos in a p-ring (sky130A:p_ring).
"""
import random

from seqpair_topology import SequencePairTopology

SIZES = {"0": (2.0, 3.0), "1": (2.0, 3.0), "2": (1.5, 4.0), "3": (1.5, 4.0),
         "4": (3.0, 2.5), "5": (1.0, 5.3)}
PAIRS = [("0", "1"), ("2", "3")]
GROUPS = [{"pairs": [list(p) for p in PAIRS], "self_symmetric": []}]


def _topology():
    blocks = {k: {"device_type": "sky130A:p_ring", "variants": [
        {"main_bbox": {"x_min": 0.0, "y_min": 0.0, "x_max": w, "y_max": h}, "is_used": True}]}
        for k, (w, h) in SIZES.items()}
    topo = SequencePairTopology(blocks, [], GROUPS)
    topo.seed(blocks)
    return topo


def _pair_y_mismatch(pos):
    return [(a, b, pos[a][1], pos[b][1]) for a, b in PAIRS if abs(pos[a][1] - pos[b][1]) > 1e-6]


def test_open031_pairs_same_y_after_equalising():
    """Regression OPEN-031: pairs decoded at different y (y2=13.4, y3=8.1); cause: one forward
    pass after equalising the pairs could raise one partner only (old `_enforce_y_symmetry`)."""
    topo = _topology()
    topo._r_plus, topo._r_minus = list("052413"), list("250314")
    assert _pair_y_mismatch(topo.decode()) == []


def test_open031_random_walk_keeps_pairs_level():
    """Regression OPEN-031: 61/10000 random-walk decodes had a pair y mismatch (2 free blocks)."""
    random.seed(0)
    topo = _topology()
    for step in range(2000):
        topo.perturb(1.0)
        assert _pair_y_mismatch(topo.decode()) == [], f"step {step}"
