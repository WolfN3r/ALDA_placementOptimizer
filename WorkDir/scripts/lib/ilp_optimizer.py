"""
ILP placement optimizer — solves one MILP to place all blocks optimally.

Enforces non-overlap with PDK-aware DRC spacing (from spacing.py LUT),
multi-variant block selection, vertical symmetry groups, and HPWL connectivity.
Built with lib/milp.py and solved by HiGHS or Gurobi (SolverParams.backend; "auto" =
Gurobi with a full licence, else HiGHS).

Accepts SAConfig for pipeline interface parity; ignores all SA-specific fields.
Objective weights (area vs. HPWL) are read from CostEvaluator so results are
comparable with B*+SA and SP+SA runs on the same JSON.

ML parameter injection: set ILP_SOLVER_PARAMS in 101_placementOptimizer.py to a
SolverParams instance before calling optimize() to override solver parameters.
"""
from __future__ import annotations

# =============================================================================
# 1. IMPORTS
# =============================================================================
import dataclasses
import math
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parent))
from spacing       import GRID, compute_block_spacing, snap_to_grid
from log_setup     import get_logger
import milp
import run_log
from cost_evaluator import objective_terms
from placement_rules import canvas_bound, mirror_anchors, variant_dims as _variant_dims

# =============================================================================
# 2. CONSTANTS
# =============================================================================
DEBUG            = False
ILP_LARGE_N_WARN = 20   # log warning when n_blocks exceeds this
# W or H of the solution above this share of canvas_bound(): the canvas was inflated for the
# AR term (OPEN-029) or the bound cut a layout off (OPEN-010).
ILP_CANVAS_FILL_WARN = 0.95

# Cost tracing: the solution callback only fires on a genuinely new incumbent,
# which can be sparse (few distinct incumbents on an easy/small problem). To
# get a denser time-resolved curve, the callback also re-logs the last known
# incumbent's breakdown at every periodic solver poll, at most this often.
ILP_TRACE_MIN_SAMPLE_INTERVAL_SEC = 0.002


@dataclasses.dataclass
class GurobiOptions:
    """
    Gurobi-only tuning parameters. All fields are ML-tunable.
    Fields that depend most on netlist structure (high ML-tuning priority):
      mip_focus, symmetry, cuts, heuristics
    """

    mip_focus: int = 2
    # 0=balanced, 1=feasibility first, 2=optimality, 3=best-bound.
    # Small/easy netlists: use 2 (prove optimum fast).
    # Large/hard netlists: use 1 (find any feasible solution first).

    cuts: int = -1
    # Global cut aggressiveness: -1=auto, 0=none, 1=moderate, 2=aggressive, 3=very.
    # Big-M non-overlap constraints benefit from 2–3; sparse netlists often 0–1.

    mir_cuts: int = -1
    # Mixed-Integer Rounding cuts. Especially effective with big-M formulations.
    # -1=auto, 0=off, 1=moderate, 2=aggressive.

    implied_cuts: int = -1
    # Implied-bound cuts derived from constraint structure.
    # Tightens LP relaxation without adding new constraints. -1=auto, 0–2.

    symmetry: int = -1
    # Symmetry detection aggressiveness: 0=none, 1=conservative, 2=aggressive.
    # Strongly correlated with number of symmetry groups in the netlist.

    heuristics: float = 0.0
    # Fraction of B&B time spent on MIP heuristics (0.0–1.0).
    # Tightly-coupled netlists: higher value finds a good incumbent earlier.

    no_rel_heur_time: int = 0
    # Seconds of NoRel heuristic run before B&B starts.
    # Useful when problem is highly integer-feasible (tight netlists with warm start).

    improve_start_gap: float = 0.05
    # Switch from heuristic improvement to B&B when gap falls below this fraction.

    def as_params(self) -> dict:
        return {
            "MIPFocus": self.mip_focus, "Cuts": self.cuts, "MIRCuts": self.mir_cuts,
            "ImpliedCuts": self.implied_cuts, "Symmetry": self.symmetry,
            "Heuristics": self.heuristics, "NoRelHeurTime": self.no_rel_heur_time,
            "ImproveStartGap": self.improve_start_gap, "Presolve": 2,
        }


@dataclasses.dataclass
class SolverParams:
    """
    MILP solver parameters for the ILP placement, shared by both backends.
    Defaults give a good general baseline; ML can override per netlist.
    """

    backend: str = "auto"
    # "auto" (Gurobi with a full licence, else HiGHS) | "highs" | "gurobi" — milp.resolve_backend.

    threads: int = 15
    # Parallel B&B threads. Scales well to physical core count.
    # More threads → faster wall-clock; no benefit beyond physical cores.

    time_limit: float = 5.0
    # Hard wall-clock limit in seconds. Solver returns best incumbent found so far.

    mip_gap: float = 0.03
    # Stop when gap between best incumbent and LP bound ≤ this fraction.
    # Tighter → longer solve but finds better solutions; 3% is a good trade-off.

    gurobi: GurobiOptions = dataclasses.field(default_factory=GurobiOptions)
    # Gurobi-only tuning; HiGHS ignores it.

    seed: int | None = None
    # The solver's random seed (101 PLACEMENT_SEED); None → the solver's default.

    verbose: bool = True
    # True → the solver writes its B&B log (to log_file only; never the console, lib/milp.py). Use for diagnostics.
    # Key lines to read: "Root relaxation" (LP gap), "MIP gap" at time limit,
    # "Explored N nodes" (large N = loose LP relaxation, not a thread problem).

    log_file: str = "gurobi_ilp.log"
    # Write the full solver log to this path (e.g. "logs/gurobi_ilp.log"); both backends.
    # Non-empty value also turns on the solver's log output.

    debug: bool = True
    # True → write full B&B log to WorkDir/logs/<backend>_ilp_<timestamp>.log
    # and force verbose output. Use to diagnose slow solves:
    #   "Root relaxation" line shows LP gap at root node.
    #   "Explored N nodes" line shows B&B effort (large N = loose LP relaxation).
    #   "Found heuristic solution" at t=0 confirms MIP warm start was accepted.

    break_mirror_symmetry: bool = True
    # True → forbid mirror-image placements, which have identical ILP cost and
    # make B&B explore every layout twice (Gurobi's Symmetry param only detects
    # variable permutations, not this geometric mirror).
    #   x = W/2 mirror: the largest block's centre is locked to the left half.
    #     Skipped when symmetric pairs exist — sym_left already breaks it, and
    #     an extra anchor would then cut off genuine optima.
    #   y = H/2 mirror: broken by the VDD-top / VSS-bottom power-rail terms. Only
    #     when there are no rail terms is the same anchor applied in y (bottom half).


# =============================================================================
# 3. LOGGING
# =============================================================================
logger = get_logger(__name__, DEBUG)


# =============================================================================
# 4. ALGORITHM
# =============================================================================

def _start_directions(
    bids:      list[str],
    positions: dict[str, tuple[float, float]],
    dims:      dict[str, tuple[float, float]],
    blocks:    dict,
    skip:      set[tuple[str, str]],
) -> dict[tuple[str, str], int]:
    """
    Return {(bi, bj): k}, k ∈ {0,1,2,3}: the direction with the largest gap − spacing
    (the r-flag the MIP start sets). Pairs in `skip` have no r-variables.
    """
    directions: dict[tuple[str, str], int] = {}
    for ai, bi in enumerate(bids):
        for bj in bids[ai + 1:]:
            if (bi, bj) in skip:
                continue
            sr = compute_block_spacing(blocks[bi], blocks[bj])
            (xi, yi), (xj, yj) = positions[bi], positions[bj]
            (wi, hi), (wj, hj) = dims[bi], dims[bj]
            slack = [
                xj - (xi + wi) - sr.x_spacing,   # k=0: i left of j
                yj - (yi + hi) - sr.y_spacing,   # k=1: i below j
                xi - (xj + wj) - sr.x_spacing,   # k=2: j left of i
                yi - (yj + hj) - sr.y_spacing,   # k=3: j below i
            ]
            directions[(bi, bj)] = max(range(4), key=lambda k: slack[k])
    return directions


def _solve_mip(
    bids:             list[str],
    blocks:           dict,
    nets:             list,
    sym_groups:       list,
    area_weight:      float,
    wl_weight:        float,
    ar_weight:        float,
    target_ar:        float,
    warm_positions:   dict[str, tuple[float, float]] | None,
    params:           SolverParams | None = None,
    use_power_rails:  bool = True,
    variant_map:      dict[str, int] | None = None,
    evaluator:        Any = None,
    observer:         Any = None,
    ar_tol:           float = 1.0,
) -> tuple[dict[str, tuple[float, float]], dict[str, int], str]:
    """
    Build the analog placement MILP (lib/milp.py) and solve it with params.backend.

    area_weight/wl_weight/ar_weight/target_ar/ar_tol all come from the same
    CostWeights instance the CostEvaluator scores with (single source of
    truth: 101_placementOptimizer.py) — no cost-function values are
    hardcoded here or in SolverParams.
    Returns (positions, variant_map, termination) where termination is
    "optimal", "feasible", or "infeasible".
    warm_positions None → no MIP start. When the solver finds no feasible point the
    positions are warm_positions (None without a start) and termination "infeasible".

    evaluator/observer (both optional): when observer has a `record` method
    (lib/cost_trace.TraceObserver), a solution callback is registered
    that reconstructs positions from each new incumbent and re-scores them
    with `evaluator.evaluate_breakdown()` (same formula as the objective,
    without the solver's phantom W/H, OPEN-029).
    """
    params = params or SolverParams()
    backend = milp.resolve_backend(params.backend)
    variant_map = variant_map or {}

    n = len(bids)
    bid_set = set(bids)
    U_x, U_y = canvas_bound(bids, blocks)

    m = milp.Model("analog_placement")
    verbose, log_file = params.verbose, params.log_file
    if params.debug:
        from datetime import datetime
        log_dir = Path(__file__).parent.parent.parent / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        verbose, log_file = True, str(log_dir / f"{backend}_ilp_{ts}.log")

    # Canvas bounding-box variables
    W = m.add_var(lb=0.0, ub=U_x, name="W")
    H = m.add_var(lb=0.0, ub=U_y, name="H")

    # Directional AR band penalty: cost = ar_weight * max(0, W - r*k*H, (r/k)*H - W) with
    # r = target_ar (W/H), k = ar_tol: W/H in [r/k, r*k] costs nothing; too wide and too tall
    # are both captured by the auxiliary variable excess_ar >= 0 via two linear inequalities.
    excess_ar = m.add_var(lb=0.0, name="excess_ar")
    m.add_constr(excess_ar >= W - target_ar * ar_tol * H, name="ar_deadband_wide")
    m.add_constr(excess_ar >= (target_ar / ar_tol) * H - W, name="ar_deadband_tall")

    # Variant dimensions — computed early so position variable bounds can use them
    all_dims: dict[str, list[tuple[float, float]]] = {bid: _variant_dims(blocks[bid]) for bid in bids}

    # Block position variables — upper bound tightened to U - min_block_dim.
    # Provably valid: boundary constraint x[bid]+w[bid] ≤ W ≤ U_x implies
    # x[bid] ≤ U_x - w[bid] ≤ U_x - min_width. Tighter bounds help the
    # presolver propagate through the non-overlap constraints.
    x: dict[str, Any] = {
        bid: m.add_var(lb=0.0,
                       ub=max(0.0, U_x - min(d[0] for d in all_dims[bid])),
                       name=f"x_{bid}")
        for bid in bids
    }
    y: dict[str, Any] = {
        bid: m.add_var(lb=0.0,
                       ub=max(0.0, U_y - min(d[1] for d in all_dims[bid])),
                       name=f"y_{bid}")
        for bid in bids
    }

    # Origins on the manufacturing grid: x = GRID * integer. Continuous x/y let the
    # HPWL term align pin centres of odd-grid-width blocks, half a grid step off.
    grid_k: dict[tuple[str, str], Any] = {}
    for bid in bids:
        for v, name, U, i in ((x[bid], "gx", U_x, 0), (y[bid], "gy", U_y, 1)):
            ub = max(0.0, U - min(d[i] for d in all_dims[bid]))
            k = m.add_var(lb=0.0, ub=math.floor(ub / GRID + 1e-6), kind="I", name=f"{name}_{bid}")
            grid_k[(name, bid)] = k
            m.add_constr(v == GRID * k, name=f"{name}_on_grid_{bid}")

    # Variant selection
    w: dict[str, Any] = {}
    h: dict[str, Any] = {}
    s: dict[str, list] = {}

    for bid in bids:
        dims = all_dims[bid]
        if len(dims) == 1:
            w[bid] = dims[0][0]
            h[bid] = dims[0][1]
            s[bid] = []
        else:
            s[bid] = [m.add_var(kind="B", name=f"s_{bid}_{k}") for k in range(len(dims))]
            m.add_constr(milp.quicksum(s[bid]) == 1, name=f"var_sel_{bid}")
            w[bid] = milp.quicksum(dims[k][0] * s[bid][k] for k in range(len(dims)))
            h[bid] = milp.quicksum(dims[k][1] * s[bid][k] for k in range(len(dims)))

    # Boundary constraints
    for bid in bids:
        m.add_constr(x[bid] + w[bid] <= W, name=f"bnd_x_{bid}")
        m.add_constr(y[bid] + h[bid] <= H, name=f"bnd_y_{bid}")

    # Valid inequality: W*H >= total_block_area, and by AM-GM W+H >= 2*sqrt(area).
    # Lifts the LP lower bound on the area objective term by ~6 µm for n=10,
    # reducing the root LP gap from ~14% toward ~5%.
    total_area_lb = sum(min(wd * ht for wd, ht in all_dims[bid]) for bid in bids)
    if total_area_lb > 0.0:
        m.add_constr(W + H >= 2.0 * math.sqrt(total_area_lb), name="bbox_area_lb")

    # Build set of symmetric pairs whose non-overlap is provably implied by symmetry.
    # For pair (a, b) with a as designated left partner: y[a]==y[b] and
    # x[b] >= x[a]+w[a]+ax (from tightened sym_left below), so only k=0 is ever
    # feasible — the r-variable is redundant and can be skipped entirely.
    sym_pair_skip: set[tuple[str, str]] = set()
    for group in sym_groups:
        for pair in group.get("pairs", []):
            if not isinstance(pair, (list, tuple)) or len(pair) < 2:
                continue
            a, b = str(pair[0]), str(pair[1])
            if a not in bid_set or b not in bid_set:
                continue
            ai_idx = bids.index(a) if a in bids else -1
            aj_idx = bids.index(b) if b in bids else -1
            if ai_idx < 0 or aj_idx < 0:
                continue
            key = (bids[min(ai_idx, aj_idx)], bids[max(ai_idx, aj_idx)])
            sym_pair_skip.add(key)

    # Non-overlap — 4 big-M inequalities per ordered pair, sum >= 1
    r_vars: dict[tuple[str, str], list] = {}
    for ai in range(n):
        for aj in range(ai + 1, n):
            bi, bj = bids[ai], bids[aj]
            if (bi, bj) in sym_pair_skip:
                continue   # non-overlap implied by tightened sym_left constraint
            sr = compute_block_spacing(blocks[bi], blocks[bj])
            ax, ay = sr.x_spacing, sr.y_spacing
            rv = [m.add_var(kind="B", name=f"r_{bi}_{bj}_{k}") for k in range(4)]
            r_vars[(bi, bj)] = rv
            # Big-M per pair: an inactive row must allow the largest distance in the
            # canvas, x_i + w_i + ax - x_j <= U_x + ax.
            Mx, My = U_x + ax, U_y + ay
            # k=0: i is left of j
            m.add_constr(x[bi] + w[bi] + ax <= x[bj] + Mx * (1 - rv[0]), name=f"no_{bi}_{bj}_0")
            # k=1: i is below j
            m.add_constr(y[bi] + h[bi] + ay <= y[bj] + My * (1 - rv[1]), name=f"no_{bi}_{bj}_1")
            # k=2: j is left of i
            m.add_constr(x[bj] + w[bj] + ax <= x[bi] + Mx * (1 - rv[2]), name=f"no_{bi}_{bj}_2")
            # k=3: j is below i
            m.add_constr(y[bj] + h[bj] + ay <= y[bi] + My * (1 - rv[3]), name=f"no_{bi}_{bj}_3")
            m.add_constr(milp.quicksum(rv) >= 1, name=f"no_sum_{bi}_{bj}")

    # Symmetry constraints — vertical axis (A | A'): same y-row, x-mirrored
    for gi, group in enumerate(sym_groups):
        axis = group.get("axis", "vertical")
        if axis != "vertical":
            logger.warning("ILP: group %d has axis '%s' — enforcing vertical (A | A')", gi, axis)
        x_sym = m.add_var(lb=0.0, name=f"x_sym_{gi}")

        for pair in group.get("pairs", []):
            if not isinstance(pair, (list, tuple)) or len(pair) < 2:
                continue
            a, b = str(pair[0]), str(pair[1])
            if a not in bid_set or b not in bid_set:
                continue
            m.add_constr(x[a] + x[b] + w[a] == 2 * x_sym, name=f"sym_x_{gi}_{a}_{b}")
            m.add_constr(y[a] == y[b],                      name=f"sym_y_{gi}_{a}_{b}")
            # Tightened: include half the x-spacing so non-overlap of (a,b) is
            # implied by symmetry alone — the r-variable for this pair is skipped.
            sr_ab = compute_block_spacing(blocks[a], blocks[b])
            m.add_constr(
                x[a] + w[a] + sr_ab.x_spacing / 2.0 <= x_sym,
                name=f"sym_left_{gi}_{a}",
            )
            # Partners have the same variant list (101 `_share_pair_variants`).
            for k in range(len(s[a])):
                m.add_constr(s[a][k] == s[b][k], name=f"sym_var_{gi}_{a}_{b}_{k}")

        for ss in group.get("self_symmetric", []):
            ss_bid = str(ss)
            if ss_bid not in bid_set:
                continue
            m.add_constr(2 * x[ss_bid] + w[ss_bid] == 2 * x_sym, name=f"sym_self_{gi}_{ss_bid}")

    # HPWL — O(m·deg) per-net min/max formulation.
    # 4 variables per net (x_lo, x_hi, y_lo, y_hi) + 4 constraints per block in net.
    # Correct for k>2-pin nets; replaces the previous O(m²) pairwise bounds.
    # Power nets (VDD/VSS) are excluded: they connect to most blocks and are served
    # by the power grid, not individual wires. Including them creates a very loose LP
    # relaxation (LP can pull all k=7 blocks to the same fractional point → ~40% gap).
    x_lo: dict[int, Any] = {}
    x_hi: dict[int, Any] = {}
    y_lo: dict[int, Any] = {}
    y_hi: dict[int, Any] = {}
    terms = objective_terms(nets, bid_set, use_power_rails)
    hpwl_bids = terms.hpwl_bids   # ei → bids, also for the warm-start computation

    for ei, net_bids in hpwl_bids.items():
        x_lo[ei] = m.add_var(lb=0.0,         name=f"xlo_{ei}")
        x_hi[ei] = m.add_var(lb=0.0, ub=U_x, name=f"xhi_{ei}")
        y_lo[ei] = m.add_var(lb=0.0,         name=f"ylo_{ei}")
        y_hi[ei] = m.add_var(lb=0.0, ub=U_y, name=f"yhi_{ei}")

        for nbid in net_bids:
            dims = all_dims[nbid]
            if not s[nbid]:
                xc = x[nbid] + dims[0][0] / 2.0
                yc = y[nbid] + dims[0][1] / 2.0
            else:
                xc = x[nbid] + milp.quicksum(dims[k][0] / 2.0 * s[nbid][k] for k in range(len(dims)))
                yc = y[nbid] + milp.quicksum(dims[k][1] / 2.0 * s[nbid][k] for k in range(len(dims)))
            m.add_constr(x_lo[ei] <= xc, name=f"hpwl_xlo_{ei}_{nbid}")
            m.add_constr(x_hi[ei] >= xc, name=f"hpwl_xhi_{ei}_{nbid}")
            m.add_constr(y_lo[ei] <= yc, name=f"hpwl_ylo_{ei}_{nbid}")
            m.add_constr(y_hi[ei] >= yc, name=f"hpwl_yhi_{ei}_{nbid}")

    # Power rail proximity — per-pin linear y-penalty.
    # A bounding-box formulation would cause LP relaxation issues (all VDD/VSS
    # pins pulled to one fractional point). Per-pin linear terms avoid this.
    # A device's bulk *and* source may both tie to the same rail net — each is an
    # independent physical connection, so each pin gets its own term rather than
    # collapsing every power-tied pin on a block into one block-level pull.
    # Rails sit at y=H (VDD) and y=0 (VSS), matching CostEvaluator's y_top/y_bot.
    # VDD pins: (H - y_pin) → exact distance to the top rail. Using -y_pin alone
    #   would reward absolute height and let the solver stretch H to lift VDD pins.
    # VSS pins: +y_pin → exact distance to the bottom rail (all y >= 0).
    # Both are >= 0 by the boundary constraints, so the term stays linear.
    def _pin_y_expr(bid: str, pname: str):
        variants = blocks[bid].get("variants", [])
        if not s[bid]:
            yoff = variants[0].get("pin_positions", {}).get(pname, {}).get("y", 0.0) if variants else 0.0
            return y[bid] + yoff
        return y[bid] + milp.quicksum(
            variants[k].get("pin_positions", {}).get(pname, {}).get("y", 0.0) * s[bid][k]
            for k in range(len(variants))
        )

    power_proximity_expr = milp.LinExpr()
    for bid, pname in terms.vdd_pins:
        power_proximity_expr += H - _pin_y_expr(bid, pname)
    for bid, pname in terms.vss_pins:
        power_proximity_expr += _pin_y_expr(bid, pname)
    n_power_bids = terms.n_rail_pins

    # Mirror symmetry breaking. Every feasible placement has a mirror image about
    # x = W/2 (and about y = H/2) with identical ILP cost, so B&B would explore
    # every layout twice. Locking one block's centre to one half of the canvas
    # keeps exactly one of the two images. The cut is only valid when the model is
    # mirror-invariant along that axis; otherwise it could remove the optimum.
    # Conditions and block choice: placement_rules.mirror_anchors.
    anchor_x: str | None = None
    anchor_y: str | None = None
    if params.break_mirror_symmetry:
        anchor_x, anchor_y = mirror_anchors(
            {bid: blocks[bid] for bid in bids}, sym_groups, n_power_bids > 0)
    if anchor_x is not None:
        m.add_constr(2 * x[anchor_x] + w[anchor_x] <= W, name=f"mirror_x_{anchor_x}")
    if anchor_y is not None:
        m.add_constr(2 * y[anchor_y] + h[anchor_y] <= H, name=f"mirror_y_{anchor_y}")
    logger.debug("ILP mirror-break anchors: x=%s  y=%s", anchor_x, anchor_y)

    # Objective
    n_nets_used = max(len(x_lo), 1)
    hpwl_expr = milp.quicksum(
        (x_hi[ei] - x_lo[ei]) + (y_hi[ei] - y_lo[ei]) for ei in x_lo
    ) if x_lo else 0.0
    power_scale = (wl_weight / n_power_bids) if n_power_bids else 0.0
    m.minimize(
        area_weight * (W + H)
        + (wl_weight / n_nets_used) * hpwl_expr
        + power_scale * power_proximity_expr
        + ar_weight * excess_ar
    )

    # MIP start from warm_positions: x, y, s and r only. The solver completes W, H, HPWL,
    # x_sym, excess_ar and the grid integers; an illegal layout is rejected.
    # HiGHS keeps only the given integers and re-solves the continuous rest, so it also
    # gets the grid integers — this fixes x and y to the start's positions.
    # No warm_positions → no MIP start at all.
    if warm_positions is not None:
        for bid in bids:
            m.set_start(x[bid], warm_positions[bid][0])
            m.set_start(y[bid], warm_positions[bid][1])
            if backend == "highs":
                m.set_start(grid_k[("gx", bid)], round(warm_positions[bid][0] / GRID))
                m.set_start(grid_k[("gy", bid)], round(warm_positions[bid][1] / GRID))

        # The warmups hold the mirror anchors themselves; a start on the wrong side is rejected.
        start_dims: dict[str, tuple[float, float]] = {}
        for bid in bids:
            k = variant_map.get(bid, 0)
            start_dims[bid] = all_dims[bid][k] if k < len(all_dims[bid]) else all_dims[bid][0]

        directions = _start_directions(bids, warm_positions, start_dims, blocks, sym_pair_skip)
        for pair, k_best in directions.items():
            for k in range(4):
                m.set_start(r_vars[pair][k], 1 if k == k_best else 0)

        for bid in bids:
            chosen_k = variant_map.get(bid, 0)
            for k, sv in enumerate(s[bid]):
                m.set_start(sv, 1.0 if k == chosen_k else 0.0)

    logger.debug("ILP: model has %d vars, %d constrs", len(m.vars), len(m.constrs))

    def _decode(val, fmt) -> tuple[dict[str, tuple[float, float]], dict[str, int]]:
        """(positions, variant map) from a value lookup; fmt rounds each coordinate."""
        pos: dict[str, tuple[float, float]] = {}
        vmap: dict[str, int] = {}
        for bid in bids:
            pos[bid] = (fmt(val(x[bid])), fmt(val(y[bid])))
            if s[bid]:
                vals = [val(sv) for sv in s[bid]]
                vmap[bid] = int(max(range(len(vals)), key=lambda k: vals[k]))
            else:
                vmap[bid] = 0
        return pos, vmap

    on_solution = on_poll = None
    if observer is not None and hasattr(observer, "record") and evaluator is not None:
        _sample_count    = [0]
        _last_breakdown  = [None]
        _last_sample_t   = [0.0]

        def on_solution(_obj: float, values: list[float]) -> None:
            try:
                cb_positions, cb_variant_map = _decode(lambda v: values[v.index], lambda c: round(c, 6))
                breakdown = evaluator.evaluate_breakdown(cb_positions, cb_variant_map)
                _last_breakdown[0] = breakdown
                observer.record(_sample_count[0], breakdown)
                _sample_count[0]  += 1
                _last_sample_t[0]  = time.perf_counter()
            except Exception as exc:
                logger.debug("ILP trace callback skipped one incumbent (%s)", exc)

        def on_poll() -> None:
            # Periodic poll — re-log the last known incumbent's breakdown so the curve
            # has a dense time resolution even when incumbents are found rarely.
            if _last_breakdown[0] is None:
                return
            now = time.perf_counter()
            if now - _last_sample_t[0] >= ILP_TRACE_MIN_SAMPLE_INTERVAL_SEC:
                observer.record(_sample_count[0], _last_breakdown[0])
                _sample_count[0] += 1
                _last_sample_t[0] = now

    with run_log.stage("ilp", backend=backend, n_blocks=n, time_limit_s=params.time_limit) as done:
        res = m.solve(
            backend, params.time_limit, params.mip_gap, threads=params.threads,
            verbose=verbose, log_file=log_file, gurobi=params.gurobi.as_params(),
            on_solution=on_solution, on_poll=on_poll, seed=params.seed,
        )
        done.update(solver_status=res.status, objective=res.objective)
    logger.info(
        "ILP solver (%s): %s  objective=%.4f",
        backend, res.status, res.objective if res.objective is not None else float("nan"),
    )

    if res.status == "infeasible":
        logger.warning(
            "ILP: no feasible integer solution (%s) — falling back to the warm "
            "start (or the row-pack without one)",
            backend,
        )
        # Same variants as the returned positions; without a start the caller uses the
        # row-pack, which is built with variant 0.
        start_vmap = variant_map if warm_positions is not None else {}
        return warm_positions, {bid: start_vmap.get(bid, 0) for bid in bids}, "infeasible"

    w_val, h_val = res.value(W), res.value(H)
    if w_val > ILP_CANVAS_FILL_WARN * U_x or h_val > ILP_CANVAS_FILL_WARN * U_y:
        logger.warning(
            "ILP: canvas W=%.2f H=%.2f reaches the bound %.2f x %.2f — empty canvas bought for the "
            "AR term (OPEN-029) or a layout cut off by the bound (OPEN-010)", w_val, h_val, U_x, U_y,
        )
    positions, out_vmap = _decode(res.value, snap_to_grid)    # snap only strips solver float noise
    return positions, out_vmap, res.status


class ILPOptimizer:
    """
    One-shot MILP optimizer. Replaces ILPTopology state with the MIP solution
    then returns an SAResult so the existing pipeline can handle the result.
    Accepts SAConfig for interface parity; ignores SA-specific fields.
    """

    def __init__(
        self,
        topology:                Any,
        evaluator:               Any,
        config:                  Any,
        observer:                Any                  = None,
        solver_params:           SolverParams | None  = None,
        initial_warm_positions:  dict | None          = None,
        initial_variant_map:     dict | None          = None,
    ) -> None:
        self._topo                   = topology
        self._evaluator              = evaluator
        self._observer               = observer
        self._solver_params          = solver_params
        self._initial_warm_positions = initial_warm_positions
        self._initial_variant_map    = initial_variant_map or {}

    def run(self) -> Any:
        from sa_optimizer import SAResult

        blocks     = self._topo._blocks
        nets       = self._topo._nets
        sym_groups = self._topo._sym_groups
        bids       = list(blocks.keys())

        if not bids:
            logger.error("ILPOptimizer: no valid blocks to place")
            return SAResult(
                best_state    = self._topo.copy_state(),
                best_cost     = float("inf"),
                n_iterations  = 0,
                termination   = "infeasible",
            )

        if len(bids) > ILP_LARGE_N_WARN:
            logger.warning(
                "ILP: %d blocks exceeds recommended limit of %d — MIP may be slow",
                len(bids), ILP_LARGE_N_WARN,
            )

        row_pack_positions = self._topo.decode()
        c_area    = self._evaluator._w.area_weight
        c_wl      = self._evaluator._w.wirelength_weight
        c_ar      = self._evaluator._w.aspect_ratio_weight
        target_ar = self._evaluator._w.target_aspect_ratio
        ar_tol    = self._evaluator._w.ar_tolerance
        if c_ar * max(1.0, target_ar * ar_tol) > c_area:
            # Growing the canvas by d costs area·d; it lowers the AR excess by d (wider, for a
            # too-tall layout) or by target_ar·ar_tol·d (taller, for a too-wide one).
            logger.warning(
                "ILP: ar·max(1, target_ar·ar_tol) = %.3g > area = %.3g — the solver can meet the AR "
                "term with empty canvas instead of moving blocks (OPEN-029)",
                c_ar * max(1.0, target_ar * ar_tol), c_area,
            )

        params = self._solver_params or SolverParams()

        # Warm positions come only from WarmupManager; without them the ILP runs
        # without a MIP start. Strip the (w, h) the viewer stores; the ILP needs (x, y).
        warm_positions = None
        if self._initial_warm_positions is not None:
            warm_positions = {
                bid: (v[0], v[1]) for bid, v in self._initial_warm_positions.items()
                if bid in bids
            }
            logger.debug(
                "ILP: using external warm_positions from WarmupManager (%d blocks)", len(warm_positions)
            )

        positions, variant_map, termination = _solve_mip(
            bids, blocks, nets, sym_groups, c_area, c_wl, c_ar, target_ar, warm_positions,
            params,
            use_power_rails=getattr(self._evaluator, "_use_power_rails", True),
            variant_map=self._initial_variant_map or None,
            evaluator=self._evaluator,
            observer=self._observer,
            ar_tol=ar_tol,
        )
        if positions is None:   # no solution and no start: keep the topology's row-pack
            positions = row_pack_positions

        self._topo.set_solution(positions, variant_map)
        cost = self._evaluator.evaluate(positions, variant_map)
        best_state = self._topo.copy_state()

        if self._observer is not None and hasattr(self._observer, "flush"):
            self._observer.flush()

        logger.info(
            "ILP finished: termination=%s  cost=%.4f  n_blocks=%d",
            termination, cost, len(bids),
        )
        return SAResult(
            best_state     = best_state,
            best_cost      = cost,
            n_iterations   = 1,
            accept_history = [],
            termination    = termination,
        )
