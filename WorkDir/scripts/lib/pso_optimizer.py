"""
PSO placement optimizer — works directly in (x, y) position space.

Based on: Hsieh et al., "Placement Constraints and Macrocell Overlap Removal
Using Particle Swarm Optimization", ANTS 2006, LNCS 4150, pp. 235–246.

Key differences from the paper to fit analog IC placement:
  - Particles move units (warmup_units): every symmetry group is one rigid, legal island,
    every other block a unit of its own. Symmetry holds by construction.
  - Every particle has its own random variants and islands.
  - Soft overlap penalty during the search instead of reject-and-regenerate; the best
    layout of every particle is settled at the end (legal, same relative order) and the
    cheapest one wins.
  - Every particle is kept mirrored onto the ILP's anchors.
  - CORP warm-start (lib/corp_placer.py spring-embedding) for
    particle 0 to give a connectivity-aware starting position.
  - Turn-around factor T (paper Section 4.2) triggers when overlap penalty
    exceeds turn_around_thresh fraction of total cost.
"""
from __future__ import annotations

import math
import random
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parent))
import native
from log_setup import get_logger
from placement_rules import mirror_anchors
from spacing import snap_to_grid
from warmup_units import (
    build_units, orient, place_members, settle_units, unit_anchors, unit_gap, warmup_variants,
)

DEBUG = False
logger = get_logger(__name__, DEBUG)

_COST_ZERO_GUARD = 1e-9   # prevents /0 in turn-around overlap-ratio check


# =============================================================================
# CONFIG
# =============================================================================

@dataclass
class PSOConfig:
    """
    Tunable PSO parameters.

    Recommended starting point for ~15 analog blocks with DRC spacing:
      swarm_size=20, inertia_w=0.4, c1=0.4, c2=0.3, max_iter=1000

    Tuning signals:
      Residual DRC overlaps       → raise overlap_penalty_w (try 5–10)
      Premature convergence       → raise inertia_w (0.5–0.7)
      Slow / no improvement       → lower c1, c2 to 0.25 each
      Canvas too crowded          → raise canvas_factor to 2.2
    """
    swarm_size:          int   = 20
    max_iter:            int   = 5000
    inertia_w:           float = 0.4    # w  — momentum / inertia weight
    c1:                  float = 0.4    # personal-best acceleration
    c2:                  float = 0.3    # global-best  acceleration
    canvas_factor:       float = 1.8    # canvas_side = factor × sqrt(total_block_area)
    overlap_penalty_w:   float = 200.0  # weight on the soft DRC-overlap penalty term
    use_corp_init:       bool  = True   # seed particle 0 with CORP connectivity positions
    v_max_factor:        float = 0.2    # v_max = canvas_side × factor (velocity clamp)
    turn_around_thresh:  float = 0.5    # trigger T=−1 when overlap/total_cost > this
    seed:                int   = 0      # random seed of the swarm, its variants and islands


# =============================================================================
# OPTIMIZER
# =============================================================================

class PSOOptimizer:
    """
    Standalone PSO-based placement optimizer.

    Pipeline interface mirrors ILPOptimizer:
      - Constructor: (topology, evaluator, cfg, observer=None, pso_config=None)
      - run() → SAResult  (topology state is updated via topology.set_solution)

    Each particle is a complete layout {unit: (x, y)} of all blocks.
    The swarm collectively searches the continuous (x, y) placement space.
    """

    def __init__(
        self,
        topology,                          # PSOTopology
        evaluator,                         # CostEvaluator
        cfg,                               # SAConfig — required by pipeline, not used by PSO
        observer:   Any          = None,
        pso_config: PSOConfig | None = None,
    ) -> None:
        self._topo      = topology
        self._evaluator = evaluator
        self._observer  = observer
        self._pso       = pso_config or PSOConfig()

    def run(self) -> Any:
        from sa_optimizer import SAResult
        try:
            return self._run_pso()
        except Exception as exc:
            logger.error("PSOOptimizer failed: %s", exc, exc_info=True)
            return SAResult(
                best_state   = self._topo.copy_state(),
                best_cost    = float("inf"),
                n_iterations = 0,
                termination  = "failed",
            )

    def _run_pso(self) -> Any:
        from sa_optimizer import SAResult

        blocks     = self._topo._blocks
        nets       = self._topo._nets
        sym_groups = self._topo._sym_groups
        cfg        = self._pso
        rng        = random.Random(cfg.seed)

        bids = list(blocks.keys())
        if not bids:
            return SAResult(
                best_state   = self._topo.copy_state(),
                best_cost    = 0.0,
                n_iterations = 0,
                termination  = "trivial",
            )

        anchors = mirror_anchors(blocks, sym_groups, self._evaluator.has_rail_pins)
        size    = cfg.swarm_size
        vmaps   = [warmup_variants(blocks, sym_groups, cfg.seed + i, rng) for i in range(size)]
        swarm_units = [build_units(blocks, sym_groups, vm, rng, anchors) for vm in vmaps]
        # The units hold the same blocks in every particle; only their shapes differ.
        n         = len(swarm_units[0])
        gap       = {(a, b): unit_gap(swarm_units[0][a], swarm_units[0][b], blocks)
                     for a in range(n) for b in range(a + 1, n)}
        on_anchor = unit_anchors(swarm_units[0], anchors)
        dims      = [{k: (u.w, u.h) for k, u in enumerate(units)} for units in swarm_units]

        side   = math.sqrt(max([1.0] + [sum(w * h for w, h in d.values()) for d in dims]))
        canvas = snap_to_grid(max([side * cfg.canvas_factor] + [max(s) for d in dims for s in d.values()]))
        v_max  = canvas * cfg.v_max_factor

        def _clamp(i: int, k: int, x: float, y: float) -> tuple[float, float]:
            w, h = dims[i][k]
            return (max(0.0, min(canvas - w, x)), max(0.0, min(canvas - h, y)))

        def _overlap_penalty(i: int, positions: dict) -> float:
            total = 0.0
            for (a, b), (gx, gy) in gap.items():
                (xa, ya), (xb, yb) = positions[a], positions[b]
                (wa, ha), (wb, hb) = dims[i][a], dims[i][b]
                viol_x = (wa + wb) / 2.0 + gx - abs((xa + wa / 2.0) - (xb + wb / 2.0))
                viol_y = (ha + hb) / 2.0 + gy - abs((ya + ha / 2.0) - (yb + hb / 2.0))
                if viol_x > 0.0 and viol_y > 0.0:
                    total += viol_x * viol_y
            return cfg.overlap_penalty_w * total

        has_trace = hasattr(self._observer, "on_iteration")

        def _total_cost(i: int, positions: dict):
            """Returns (total_cost, overlap, breakdown).

            `breakdown` (only when tracing) is the pure shared-CostEvaluator score (no
            PSO overlap penalty), so PSO's logged curve is comparable to SA/ILP.
            """
            members   = place_members(positions, swarm_units[i])
            breakdown = self._evaluator.evaluate_breakdown(members, vmaps[i]) if has_trace else None
            cost      = breakdown.cost if has_trace else self._evaluator.evaluate(members, vmaps[i])
            overlap   = _overlap_penalty(i, positions)
            return cost + overlap, overlap, breakdown

        def _init_particle(i: int) -> dict[int, tuple[float, float]]:
            pos = {k: (rng.uniform(0.0, canvas - w), rng.uniform(0.0, canvas - h))
                   for k, (w, h) in dims[i].items()}
            if i == 0 and cfg.use_corp_init:
                try:
                    from corp_placer import run_corp_spring
                    centroids = run_corp_spring(blocks, nets, seed=cfg.seed)
                    for k, u in enumerate(swarm_units[i]):
                        pts = [centroids[b] for b in u.members]
                        pos[k] = (sum(p[0] for p in pts) / len(pts) - u.w / 2.0,
                                  sum(p[1] for p in pts) / len(pts) - u.h / 2.0)
                except Exception as exc:
                    logger.debug("CORP skipped (%s), using random init for particle 0", exc)
            return orient({k: _clamp(i, k, *p) for k, p in pos.items()}, dims[i], on_anchor)

        swarm_pos: list[dict] = [_init_particle(i) for i in range(size)]
        swarm_vel: list[dict] = [{k: (0.0, 0.0) for k in range(n)} for _ in range(size)]

        pb_pos:  list[dict]  = [dict(p) for p in swarm_pos]
        _pb_init = [_total_cost(i, p) for i, p in enumerate(swarm_pos)]
        pb_cost: list[float] = [c for c, _, _ in _pb_init]

        gb_idx       = min(range(size), key=lambda i: pb_cost[i])
        gb_pos       = dict(pb_pos[gb_idx])
        gb_cost      = pb_cost[gb_idx]
        gb_breakdown = _pb_init[gb_idx][2]

        logger.debug(
            "PSO start: swarm=%d  n_units=%d  canvas=%.1f µm  gb_cost=%.4f",
            size, n, canvas, gb_cost,
        )

        # Turn-around factor T per particle (paper Eq. 5): +1 normal, −1 when the
        # overlap fraction of total cost exceeds the threshold (escape from dense region).
        turn_around = [1] * size

        t_start = time.perf_counter()

        if not has_trace and native.module() is not None:
            kernel = native.PSOKernel(blocks, self._evaluator, swarm_units, vmaps, gap, on_anchor, canvas, cfg)
            pb_pos, pb_cost, events = kernel.run(swarm_pos, pb_pos, pb_cost, gb_pos, gb_cost, cfg.max_iter, rng)
            if self._observer:
                for it, cost, i, positions in events:
                    self._observer.on_improvement(it, cost, place_members(positions, swarm_units[i]))
        else:
            for it in range(cfg.max_iter):
                for i in range(size):
                    T   = turn_around[i]
                    pos = swarm_pos[i]
                    vel = swarm_vel[i]

                    new_vel: dict[int, tuple[float, float]] = {}
                    new_pos: dict[int, tuple[float, float]] = {}

                    for k in range(n):
                        r1 = rng.random()
                        r2 = rng.random()
                        vx, vy = vel[k]
                        px, py = pb_pos[i][k]
                        gx, gy = gb_pos[k]
                        x,  y  = pos[k]

                        nvx = T * (cfg.inertia_w * vx
                                   + cfg.c1 * r1 * (px - x)
                                   + cfg.c2 * r2 * (gx - x))
                        nvy = T * (cfg.inertia_w * vy
                                   + cfg.c1 * r1 * (py - y)
                                   + cfg.c2 * r2 * (gy - y))

                        nvx = max(-v_max, min(v_max, nvx))
                        nvy = max(-v_max, min(v_max, nvy))
                        new_vel[k] = (nvx, nvy)
                        new_pos[k] = _clamp(i, k, x + nvx, y + nvy)

                    for axis, anchor in enumerate(on_anchor):
                        if anchor is None:
                            continue
                        one_axis = (anchor, None) if axis == 0 else (None, anchor)
                        mirrored = orient(new_pos, dims[i], one_axis)
                        if mirrored != new_pos:
                            new_pos = mirrored
                            new_vel = {k: (-v[0], v[1]) if axis == 0 else (v[0], -v[1])
                                       for k, v in new_vel.items()}

                    cost, overlap, breakdown = _total_cost(i, new_pos)

                    if cost > _COST_ZERO_GUARD and (overlap / cost) > cfg.turn_around_thresh:
                        turn_around[i] = -1
                    else:
                        turn_around[i] = 1

                    swarm_vel[i] = new_vel
                    swarm_pos[i] = new_pos

                    if cost < pb_cost[i]:
                        pb_pos[i]  = dict(new_pos)
                        pb_cost[i] = cost

                    if cost < gb_cost:
                        gb_pos       = dict(new_pos)
                        gb_cost      = cost
                        gb_breakdown = breakdown
                        logger.debug("PSO iter %4d  new gb_cost=%.5f", it, gb_cost)
                        if self._observer:
                            self._observer.on_improvement(it, gb_cost, place_members(gb_pos, swarm_units[i]))

                if has_trace:
                    self._observer.on_iteration(it, gb_breakdown)

        # Settle every particle's best layout (legal, same relative order); keep the cheapest.
        best: tuple[float, dict, dict] | None = None
        for i in range(size):
            settled   = orient(settle_units(pb_pos[i], swarm_units[i], blocks), dims[i], on_anchor)
            positions = place_members(settled, swarm_units[i])
            cost      = self._evaluator.evaluate(positions, vmaps[i])
            if best is None or cost < best[0]:
                best = (cost, positions, vmaps[i])
        best_cost, best_pos, best_vmap = best

        elapsed_ms = (time.perf_counter() - t_start) * 1000
        logger.info(
            "PSO done: %d iter  %.0f ms  best_cost=%.4f  n_units=%d",
            cfg.max_iter, elapsed_ms, best_cost, n,
        )
        if self._observer:
            self._observer.on_termination("max_iter", cfg.max_iter, best_cost, best_pos)

        self._topo.set_solution(best_pos, best_vmap)
        best_state = self._topo.copy_state()

        return SAResult(
            best_state   = best_state,
            best_cost    = best_cost,
            n_iterations = cfg.max_iter,
            termination  = "max_iter",
        )
