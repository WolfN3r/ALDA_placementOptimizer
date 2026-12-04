"""
Spring-embedding (FDGD) warm-start placer — faithful implementation of Grus et al. (ICORES 2023).

Places units (symmetry islands and single blocks, see warmup_units) via force-directed
graph drawing; a final settle step makes the result legal and keeps its relative order.
Registered under strategy names "spring" and "fdgd".
"""
from __future__ import annotations

# =============================================================================
# 1. IMPORTS
# =============================================================================
import math
import random
import sys
import time
from pathlib import Path
from typing import Callable

sys.path.insert(0, str(Path(__file__).parent))
import native
from cost_evaluator import CostEvaluator
from placement_rules import mirror_anchors
from warmup_manager import WarmupStrategy, register_strategy
from warmup_units   import (
    build_units, orient, place_members, settle_units, unit_anchors, unit_gap, warmup_variants,
)
from log_setup      import get_logger

# =============================================================================
# 2. CONSTANTS  (paper §4 — all tuning values live here)
# =============================================================================
DEBUG = False

CANVAS_FACTOR = math.sqrt(1.25)  # canvas side = sqrt(1.25 × total_block_area) — paper §4
K_ATTRACT     = 0.5              # attractive spring coefficient per unit distance per net weight
K_REPEL       = 2.0              # repulsive coefficient per µm of underspacing
K_BOUNDARY    = 1.0              # restoring force per µm outside canvas
K_ORIGIN      = 0.03             # origin pull per µm from (0, 0) — minimises area spread
DT_INIT       = 1.0              # initial simulation step δ
DT_COOL       = 0.992            # δ multiplied each step (geometric cooling)
N_ITER        = 600              # maximum iterations per run
N_RUNS        = 5                # independent runs; best by connectivity cost is kept
CONV_THRESH   = 1e-4             # stop early when max |Q| falls below this

# =============================================================================
# 3. LOGGING
# =============================================================================
logger = get_logger(__name__, DEBUG)


# =============================================================================
# 4. ALGORITHM
# =============================================================================

def _connectivity_cost(
    cx:   dict[str, float],
    cy:   dict[str, float],
    conn: dict[tuple[str, str], float],
) -> float:
    """Sum of weight × Euclidean centroid distance for all connected pairs."""
    cost = 0.0
    for (bi, bj), w in conn.items():
        dx = cx[bj] - cx[bi]
        dy = cy[bj] - cy[bi]
        cost += w * math.sqrt(dx * dx + dy * dy)
    return cost


def _run_once(
    bids:     list[str],
    bw:       dict[str, float],
    bh:       dict[str, float],
    conn:     dict[tuple[str, str], float],
    thresh_x: dict[tuple[str, str], float],
    thresh_y: dict[tuple[str, str], float],
    canvas:   float,
    seed:     int,
    n_iter:   int,
    on_step:  Callable[[int, dict[str, tuple[float, float]]], None] | None = None,
) -> tuple[dict[str, float], dict[str, float]]:
    """
    One spring-embedding run (first-order integration, no velocity).
    Matches paper Algorithm 1: p_c ← p_c + δ·Q_c at each step.
    Returns (cx, cy) — centroid coordinates per block.
    """
    rng = random.Random(seed)
    n   = len(bids)

    # Initialise centroids uniformly over the canvas
    cx = {b: rng.uniform(bw[b] / 2.0, max(bw[b] / 2.0, canvas - bw[b] / 2.0)) for b in bids}
    cy = {b: rng.uniform(bh[b] / 2.0, max(bh[b] / 2.0, canvas - bh[b] / 2.0)) for b in bids}
    if on_step is None and native.module() is not None:
        return native.spring_run(bids, bw, bh, conn, thresh_x, thresh_y, canvas, cx, cy, n_iter, rng.getrandbits(64),
                                 (K_ATTRACT, K_REPEL, K_BOUNDARY, K_ORIGIN, DT_INIT, DT_COOL, CONV_THRESH))

    for step in range(n_iter):
        qx = {b: 0.0 for b in bids}
        qy = {b: 0.0 for b in bids}

        # --- Attractive force Gc (connected pairs only) ---
        for (bi, bj), w in conn.items():
            ddx = cx[bj] - cx[bi]
            ddy = cy[bj] - cy[bi]
            f   = K_ATTRACT * w
            qx[bi] += f * ddx;  qy[bi] += f * ddy
            qx[bj] -= f * ddx;  qy[bj] -= f * ddy

        # --- Repulsive force Fc (ALL pairs — fires on EITHER axis underspaced) ---
        for ai in range(n):
            for aj in range(ai + 1, n):
                bi, bj = bids[ai], bids[aj]
                ddx = cx[bj] - cx[bi]
                ddy = cy[bj] - cy[bi]
                viol_x = thresh_x[(bi, bj)] - abs(ddx)
                viol_y = thresh_y[(bi, bj)] - abs(ddy)
                if viol_x > 0.0 or viol_y > 0.0:
                    # Push along the centroid-to-centroid vector
                    d = math.sqrt(ddx * ddx + ddy * ddy)
                    if d < 1e-6:
                        # Degenerate: push along a random direction
                        angle  = rng.uniform(0.0, 2.0 * math.pi)
                        nx, ny = math.cos(angle), math.sin(angle)
                    else:
                        nx, ny = ddx / d, ddy / d
                    f = K_REPEL * max(viol_x, viol_y)
                    qx[bi] -= f * nx;  qy[bi] -= f * ny
                    qx[bj] += f * nx;  qy[bj] += f * ny

        # --- Boundary force Bc ---
        for b in bids:
            hw = bw[b] / 2.0
            hh = bh[b] / 2.0
            if cx[b] - hw < 0.0:
                qx[b] += K_BOUNDARY * (hw - cx[b])
            elif cx[b] + hw > canvas:
                qx[b] -= K_BOUNDARY * (cx[b] + hw - canvas)
            if cy[b] - hh < 0.0:
                qy[b] += K_BOUNDARY * (hh - cy[b])
            elif cy[b] + hh > canvas:
                qy[b] -= K_BOUNDARY * (cy[b] + hh - canvas)

        # --- Origin force Oc (attracts each block toward (0,0)) ---
        for b in bids:
            qx[b] -= K_ORIGIN * cx[b]
            qy[b] -= K_ORIGIN * cy[b]

        # --- Position update (no velocity — paper Algorithm 1) ---
        dt    = DT_INIT * (DT_COOL ** step)
        max_q = 0.0
        for b in bids:
            dx = dt * qx[b]
            dy = dt * qy[b]
            # Clamp displacement: never move more than one canvas width per step
            # to prevent numerical divergence when blocks start highly overlapping.
            disp = math.sqrt(dx * dx + dy * dy)
            if disp > canvas:
                scale = canvas / disp
                dx *= scale
                dy *= scale
            cx[b] += dx
            cy[b] += dy
            q_mag = math.sqrt(qx[b] * qx[b] + qy[b] * qy[b])
            if q_mag > max_q:
                max_q = q_mag

        if on_step is not None:
            positions = {b: (cx[b] - bw[b] / 2.0, cy[b] - bh[b] / 2.0) for b in bids}
            on_step(step, positions)

        if step > 100 and max_q < CONV_THRESH:
            logger.debug("SpringWarmup: converged at step %d (seed=%d, max_q=%.2e)", step, seed, max_q)
            break

    return cx, cy


class SpringWarmup(WarmupStrategy):
    """
    FDGD warm start (Grus et al., ICORES 2023). Random variants, N_RUNS independent spring
    simulations of the units, the best by connectivity cost, then settled and mirrored onto
    the ILP's anchors.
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
            self._variant_map = {}
            return {}

        # --- Step 1: variants and units (fixed before simulation) ---
        rng     = random.Random(seed)
        vmap    = warmup_variants(valid_blocks, self._sym_groups, seed, rng)
        anchors = mirror_anchors(valid_blocks, self._sym_groups, evaluator.has_rail_pins)
        units   = build_units(valid_blocks, self._sym_groups, vmap, rng, anchors)
        keys    = list(range(len(units)))
        bw      = {k: units[k].w for k in keys}
        bh      = {k: units[k].h for k in keys}
        unit_of = {b: k for k in keys for b in units[k].members}

        # --- Step 2: build connectivity weights ---
        conn: dict[tuple[int, int], float] = {}
        for net in nets:
            on_net: list[int] = []
            for pin in net.get("pins", []):
                if pin.startswith("B"):
                    k = unit_of.get(pin[1:].split("_", 1)[0])
                    if k is not None and k not in on_net:
                        on_net.append(k)
            for i in range(len(on_net)):
                for j in range(i + 1, len(on_net)):
                    key = (min(on_net[i], on_net[j]), max(on_net[i], on_net[j]))
                    conn[key] = conn.get(key, 0.0) + 1.0

        # --- Step 3: pre-compute centroid separation thresholds ---
        thresh_x: dict[tuple[int, int], float] = {}
        thresh_y: dict[tuple[int, int], float] = {}
        for i in keys:
            for j in keys[i + 1:]:
                gx, gy = unit_gap(units[i], units[j], valid_blocks)
                thresh_x[(i, j)] = (bw[i] + bw[j]) / 2.0 + gx
                thresh_y[(i, j)] = (bh[i] + bh[j]) / 2.0 + gy

        # --- Step 4: canvas (paper §4: 125% of total block area) ---
        total_area = sum(bw[k] * bh[k] for k in keys)
        canvas     = math.sqrt(max(total_area, 1.0)) * CANVAS_FACTOR

        # --- Step 5: N_RUNS independent simulations; keep best by connectivity cost ---
        # Tracing (when enabled) records the shared-CostEvaluator breakdown at
        # every step of every run, but only the winning run's samples are kept
        # — matching the same "only the selected result's trace survives"
        # convention used by WarmupManager for its own N-seed selection.
        # The evaluator only feeds the trace, never the run-selection criterion
        # below (_connectivity_cost).
        best_cx:      dict[int, float] | None = None
        best_cy:      dict[int, float] | None = None
        best_cost     = float("inf")
        best_samples: list[dict] = []

        for run_idx in range(N_RUNS):
            trace_obs = None
            on_step   = None
            if trace and t0 is not None:
                from cost_trace import TraceObserver
                trace_obs = TraceObserver("spring_warmup", t0, path="", auto_flush=False)

                def on_step(step: int, positions: dict, _obs=trace_obs) -> None:
                    _obs.record(step, evaluator.evaluate_breakdown(place_members(positions, units), vmap))

            cx, cy = _run_once(
                keys, bw, bh, conn, thresh_x, thresh_y,
                canvas, seed=seed + run_idx, n_iter=N_ITER, on_step=on_step,
            )
            cost = _connectivity_cost(cx, cy, conn)
            if best_cx is None or cost < best_cost:
                best_cost = cost
                best_cx   = dict(cx)
                best_cy   = dict(cy)
                best_samples = trace_obs.samples if trace_obs is not None else []

        self._trace_samples = best_samples

        logger.info(
            "SpringWarmup: %d runs  best_cost=%.2f  canvas=%.1f µm  units=%d  connections=%d",
            N_RUNS, best_cost, canvas, len(units), len(conn),
        )

        # --- Step 6: settle the simulated arrangement, then put the anchors on their side ---
        corners = {k: (best_cx[k] - bw[k] / 2.0, best_cy[k] - bh[k] / 2.0) for k in keys}
        settled = settle_units(corners, units, valid_blocks)
        settled = orient(settled, {k: (bw[k], bh[k]) for k in keys}, unit_anchors(units, anchors))
        self._variant_map = vmap
        return {b: (x, y, *units[unit_of[b]].dims[b])
                for b, (x, y) in place_members(settled, units).items()}


register_strategy("spring", SpringWarmup)
