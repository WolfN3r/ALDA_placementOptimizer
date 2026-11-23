"""
Greedy skyline (contour-line) warm-start placer.

Adapted from ALDA_placementAnalyzer/scripts/03_initial_placer.py.
Places units (symmetry islands and single blocks, see warmup_units) in random
order onto a growing skyline contour, using the ILP's spacing (spacing.py).
The anchors' units come first, so the layout satisfies the ILP's mirror anchors.

Each call with the same seed produces exactly the same placement.
Different seeds produce different unit orderings, islands and variant choices,
giving the WarmupManager diversity across N parallel runs.
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from spacing        import compute_block_spacing
from cost_evaluator import CostEvaluator
from placement_rules import mirror_anchors
from warmup_manager import WarmupStrategy, register_strategy
from warmup_units   import Unit, anchor_units, build_units, warmup_variants
from log_setup      import get_logger

DEBUG = False
_TOL  = 1e-9
logger = get_logger(__name__, DEBUG)


# =============================================================================
# INTERNAL HELPERS
# =============================================================================

def _y_floor(
    unit:   Unit,
    x_try:  float,
    blocks: dict,
    placed: list[tuple[str, float, float, float, float]],
) -> float:
    """
    Minimum y of `unit` at x = x_try that keeps every member's spacing to the already
    placed blocks. placed entries: (p_bid, xp, yp, wp, hp)
    """
    y_min = 0.0
    for m, (mx, my) in unit.members.items():
        x, w = x_try + mx, unit.dims[m][0]
        for (p_bid, xp, yp, wp, hp) in placed:
            sx, sy = compute_block_spacing(blocks[p_bid], blocks[m])
            if x < xp + wp + sx - _TOL and x + w + sx > xp + _TOL:
                y_min = max(y_min, yp + hp + sy - my)
    return y_min


def _candidate_xs(
    unit:   Unit,
    blocks: dict,
    placed: list[tuple[str, float, float, float, float]],
) -> list[float]:
    """
    Candidate x-positions to try for the new unit: origin plus one position
    flush to the right of each placed block (with x-spacing to every member).
    """
    candidates = [0.0]
    for (p_bid, xp, _yp, wp, _hp) in placed:
        sx = max(compute_block_spacing(blocks[p_bid], blocks[m]).x_spacing for m in unit.members)
        candidates.append(xp + wp + sx)
    return candidates


def _score(x: float, y: float, w: float, h: float) -> float:
    """Bounding-box area proxy: penalises large or non-square placements."""
    return (x + w) * (y + h)


# =============================================================================
# CONTOUR WARMUP STRATEGY
# =============================================================================

class ContourWarmup(WarmupStrategy):
    """
    Greedy skyline placer.

    For each unit (the anchors' ones first, the rest in random order):
      1. Try a set of candidate x-positions (origin + right-edge of each placed block).
      2. For each candidate x, find the minimum legal y using _y_floor().
      3. Place at the (x, y) that minimises the bounding-box area score.
    """

    def __init__(self, sym_groups: list | None = None) -> None:
        self._sym_groups  = sym_groups or []
        self._variant_map: dict[str, int] = {}
        self._trace_samples: list[dict] = []

    def get_variant_map(self) -> dict[str, int]:
        return self._variant_map

    def get_trace_samples(self) -> list[dict]:
        return self._trace_samples

    def run_single(
        self,
        blocks: dict,
        nets:   list,
        seed:   int,
        evaluator: CostEvaluator,
        t0:     float | None = None,
        trace:  bool = False,
    ) -> dict[str, tuple[float, float, float, float]]:
        valid_blocks = {b: blk for b, blk in blocks.items() if "error" not in blk}
        if not valid_blocks:
            return {}

        rng     = random.Random(seed)
        vmap    = warmup_variants(valid_blocks, self._sym_groups, seed, rng)
        anchors = mirror_anchors(valid_blocks, self._sym_groups, evaluator.has_rail_pins)
        units   = build_units(valid_blocks, self._sym_groups, vmap, rng, anchors)
        first   = anchor_units(units, anchors)
        rest    = [u for u in units if u not in first]
        rng.shuffle(rest)      # the placement order is the source of diversity

        # Tracing (when enabled): log the shared-CostEvaluator breakdown on
        # the *partial* placement after each unit is placed. CostEvaluator's
        # bbox/AR terms tolerate a partial positions dict directly, and HPWL
        # skips any net with fewer than 2 placed blocks — so this gives a real
        # curve, not just a start/end pair.
        # The evaluator only feeds the trace, never a placement decision.
        trace_obs = None
        if trace and t0 is not None:
            from cost_trace import TraceObserver
            trace_obs = TraceObserver("contour_warmup", t0, path="", auto_flush=False)

        placed: list[tuple[str, float, float, float, float]] = []
        positions: dict[str, tuple[float, float, float, float]] = {}

        for step, u in enumerate(first + rest):
            tries = [(x, _y_floor(u, x, valid_blocks, placed))
                     for x in _candidate_xs(u, valid_blocks, placed)]
            if u in first:
                # x anchor (placed first) at the origin, y anchor on the bottom edge
                tries = [(x, y) for x, y in tries if y == 0.0]
            x, y = min(tries, key=lambda p: _score(p[0], p[1], u.w, u.h))
            for m, (mx, my) in u.members.items():
                mw, mh = u.dims[m]
                positions[m] = (round(x + mx, 6), round(y + my, 6), mw, mh)
                placed.append((m, *positions[m]))

            if trace_obs is not None:
                positions_2d = {b: (v[0], v[1]) for b, v in positions.items()}
                trace_obs.record(step, evaluator.evaluate_breakdown(positions_2d, vmap))

        self._variant_map   = vmap
        self._trace_samples = trace_obs.samples if trace_obs is not None else []

        logger.debug(
            "ContourWarmup: placed %d blocks (seed=%d)", len(positions), seed
        )
        return positions


# Register this strategy so WarmupManager._resolve_strategy("contour") works
register_strategy("contour", ContourWarmup)
