"""
B*-tree SA warm-start placer.

Runs a short SimulatedAnnealingOptimizer on a throwaway BStarTopology to
produce a 2D approximate layout {bid: (x, y)}. The SA run is intentionally
short (~30% of a full SA budget) — it only needs to hand ILP a reasonable
2D arrangement, not a fully converged result.

B*-tree decode is DRC-clean by construction (the contour placement enforces
spacing), so the output is returned as-is — no additional row-packing.
"""
from __future__ import annotations

# =============================================================================
# 1. IMPORTS
# =============================================================================
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from cost_evaluator import CostEvaluator
from warmup_manager import WarmupStrategy, register_strategy
from log_setup      import get_logger

# =============================================================================
# 2. CONSTANTS
# =============================================================================
DEBUG = False

BSTAR_WARMUP_ITER_FRACTION = 60   # max_iterations = epoch_size * this (~30% of a full run)
BSTAR_WARMUP_MIN_EPOCH     = 50   # epoch_size floor for very small netlists

# =============================================================================
# 3. LOGGING
# =============================================================================
logger = get_logger(__name__, DEBUG)


# =============================================================================
# 4. ALGORITHM
# =============================================================================

class BStarWarmup(WarmupStrategy):
    """
    Short B*-tree SA run used purely as an ILP warm start.
    Operates on the merged blocks dict (composite group blocks + ungrouped
    individual blocks) — same schema as a standalone B*-tree run.
    """

    def __init__(self, sym_groups: list | None = None) -> None:
        self._sym_groups  = sym_groups or []
        self._variant_map: dict[str, int] = {}
        self._trace_observer = None

    def get_variant_map(self) -> dict[str, int]:
        return self._variant_map

    def get_trace_samples(self) -> list[dict]:
        return self._trace_observer.samples if self._trace_observer else []

    def run_single(
        self,
        blocks: dict,
        nets:   list,
        seed:   int,
        evaluator: CostEvaluator,
        t0:     float | None = None,
        trace:  bool = False,
    ) -> dict[str, tuple[float, float, float, float]]:
        import random
        from bstar_topology import BStarTopology
        from placement_rules import mirror_anchors
        from sa_optimizer   import (
            SimulatedAnnealingOptimizer, SAConfig,
            calibrate_initial_temperature,
        )
        from ilp_optimizer  import _variant_dims

        random.seed(seed)

        valid_blocks = {bid: b for bid, b in blocks.items() if "error" not in b}
        if not valid_blocks:
            return {}

        anchors = mirror_anchors(valid_blocks, self._sym_groups, evaluator.has_rail_pins)
        topo = BStarTopology(valid_blocks, nets, sym_groups=self._sym_groups or None, anchors=anchors)
        topo.seed(valid_blocks, mode="random")

        epoch_size = max(len(valid_blocks) * 8, BSTAR_WARMUP_MIN_EPOCH)
        sa_cfg = SAConfig(
            max_iterations = epoch_size * BSTAR_WARMUP_ITER_FRACTION,
            epoch_size     = epoch_size,
        )
        sa_cfg.initial_temp = calibrate_initial_temperature(topo, evaluator)

        observer = None
        if trace and t0 is not None:
            from cost_trace import TraceObserver
            self._trace_observer = TraceObserver("bstar_warmup", t0, path="", auto_flush=False)
            observer = self._trace_observer

        result = SimulatedAnnealingOptimizer(topo, evaluator, sa_cfg, observer=observer).run()

        topo.restore_state(result.best_state)

        self._variant_map = topo.get_variant_map()
        final_pos = topo.decode()   # {bid: (x, y)} — DRC-clean, used as-is

        out: dict[str, tuple[float, float, float, float]] = {}
        for bid, (x, y) in final_pos.items():
            dims = _variant_dims(valid_blocks[bid])
            vidx = self._variant_map.get(bid, 0)
            w, h = dims[vidx] if vidx < len(dims) else dims[0]
            out[bid] = (x, y, w, h)

        logger.debug(
            "BStarWarmup: placed %d blocks (seed=%d) cost=%.4f",
            len(out), seed, result.best_cost,
        )
        return out


register_strategy("bstar", BStarWarmup)
