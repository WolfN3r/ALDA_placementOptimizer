#!/usr/bin/env python3
"""
Run the decoupled placement-optimization framework on a block+netlist JSON.

Standalone:  python 101_placementOptimizer.py s42_n10_py001_v01.json
             Writes s42_n10_py101_v01.json with placement coordinates merged
             into the blocks list and a "placement" metadata section.
n8n mode:    reads JSON from stdin, writes JSON to stdout.
"""

# =============================================================================
# 1. IMPORTS
# =============================================================================
import copy
import dataclasses
import hashlib
import json
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "lib"))
from log_setup      import get_logger
import native
from cost_evaluator    import CostWeights
import run_log
import top_runs
from ilp_optimizer     import SolverParams
from pso_optimizer     import PSOConfig
from spacing           import GRID, pdk_grid
from sa_optimizer      import SAConfig
from warmup_manager    import WarmupConfig

# =============================================================================
# 2. CONSTANTS
# =============================================================================
DEBUG     = False
SEED_MODE = "random"      # "random" | "ordered" — initial topology seed strategy

# --- Cost-over-time tracing (opt-in, off by default) -------------------------
# When True, every optimizer/warmup run logs its shared-CostEvaluator
# breakdown (area/HPWL/AR/cost) vs. wall-clock time to
# WorkDir/traces/<session_id>/<run_id>.jsonl, plus one manifest.json per
# session listing every run. Driven by the viewer's Analysis tool; see
# lib/cost_trace.py. Zero overhead when False.
SAVE_COST_TRACE = False
_TRACES_DIR     = Path(__file__).parent.parent / "traces"

# --- Combination selector ---------------------------------------------------
# Set TOPOLOGY + OPTIMIZER to run exactly one combination.
# Leave both empty to fall back to RUN_MODE (exhaustive or random).
TOPOLOGY  = "ILPTopology"      # "" | "BStarTopology" | "SequencePairTopology" | "ILPTopology" | "PSOTopology"
OPTIMIZER = "ILPOptimizer"  # "" | "SimulatedAnnealingOptimizer" | "ILPOptimizer" | "PSOOptimizer"

# Used only when TOPOLOGY/OPTIMIZER are empty:
RUN_MODE  = ""  # "exhaustive" → all supported pairs | "random" → one random pair

# --- Placement seed (--top-runs seed) ----------------------------------------
# int: seed of the SA / topology moves (global random), the PSO swarm, the ILP solver and the
# warmups (in place of WARMUP_MASTER_SEED); None: SA unseeded, PSO_CONFIG.seed, solver default.
PLACEMENT_SEED: int | None = None

# --- SA tuning (0 → auto-computed from n_blocks) ----------------------------
SA_INITIAL_TEMP = 0.0    # auto-calibrated when 0.0
SA_FINAL_TEMP   = 1e-4
SA_MAX_ITER     = 0      # 0 → epoch_size × 200
SA_EPOCH_SIZE   = 0      # 0 → max(n_blocks × 8, 50)
SA_STAGNATION   = 15     # epochs without improvement before reheating

# --- Cost weights (keys: cost_evaluator.CostWeights; main.py --weights) -------
# Only their ratios matter; they need not sum to 1.
WEIGHTS: dict = {
    "area":      1,   # bounding box W + H
    "wl":        1,   # signal HPWL and power-rail pull
    "ar":        1,   # aspect-ratio penalty
    "target_ar": 1,   # target width/height ratio for the full placement (2 = wide, 0.5 = tall)
    "ar_tol":    1,   # ≥ 1: no AR penalty for W/H in [target_ar/ar_tol, target_ar·ar_tol]; 1 = exact
}

# --- Hierarchical placement (plan hierarchical_placement.md) -----------------
SUBCKT_TARGET_ARS = (0.5, 1, 2)   # tall, square, wide: one run per value for every subckt below TOP (D4);
                                  # TOP uses WEIGHTS["target_ar"]
MACRO_ID_BASE     = 100_000       # block ids of child-subckt macros (devices < composites < macros)
PLACER_MAP: dict  = {}            # {subckt: {"topology", "optimizer", "params": {CONSTANT: value}, "weights": {...}}},
                                  # every key optional (D5, plan cli_cost_weights D3)
_PLACER_MAP_KEYS  = {"topology", "optimizer", "params", "weights"}
_WEIGHT_KEYS      = ("area", "wl", "ar", "target_ar", "ar_tol")   # top_runs keys that are WEIGHTS keys
ROUTE_RESERVE     = "margin"      # routing room in a child subckt (D7, lib/route_reserve.py): "margin" | "rects"
MACRO_ORIENTS     = ("R0", "MY", "R180", "MX")  # child subckt orientations: MY flips left-right, PMOS stay on top
                                  # (MX/R180 would put them at the bottom; useful only with D11)

# --- Power rails -------------------------------------------------------------
USE_POWER_RAILS = True   # VDD net pulled to canvas top, VSS net pulled to canvas bottom via HPWL

# --- ILP solver / ML parameter injection hook --------------------------------
# A future ML model reads netlist features externally, predicts the best
# parameter values, constructs a SolverParams instance, and assigns it here
# before calling optimize().  None → solver uses SolverParams() defaults.
# backend: "auto" (Gurobi with a full licence, else HiGHS) | "highs" | "gurobi".
#
# Gurobi fields most worth ML-tuning (SolverParams.gurobi, depend on netlist structure):
#   mip_focus  — small/easy netlists: 2 (prove optimum); large: 1 (feasibility first)
#   symmetry   — correlates with number of symmetry groups in the netlist
#   cuts       — dense big-M netlists: 2–3; sparse netlists: 0–1
#   heuristics — tightly-coupled netlists: higher → finds incumbent faster
ILP_SOLVER_PARAMS = SolverParams(verbose=False) #| None = None

# Solver presets (main.py --solver-preset; plan klayout_plugin.md §6.3):
#   name: (ILP time limit s, ILP gap, warmup runs, SPSA s per run Python SA, same native SA)
# "balanced" = the values above / below; SPSA native seconds scale with the Python ones.
SOLVER_PRESETS = {
    "fast":     (2.0,  0.05, 4,  5.0, 0.5),
    "balanced": (5.0,  0.03, 8, 10.0, 1.0),
    "precise":  (30.0, 0.01, 8, 20.0, 2.0),
}

# --- PSO tuning -------------------------------------------------------------
# Tuning signals for ~15 analog blocks with tight DRC spacing:
#   Residual DRC overlaps in result → raise overlap_penalty_w (try 5–10)
#   Particles cluster too early     → raise inertia_w to 0.5–0.7
#   Slow / no improvement           → lower c1, c2 to 0.25 each
#   Canvas too crowded              → raise canvas_factor to 2.2
PSO_CONFIG = PSOConfig(
    swarm_size        = 30,
    max_iter          = 5000,
    inertia_w         = 0.5,
    c1                = 0.4,
    c2                = 0.3,
    canvas_factor     = 1.8,
    overlap_penalty_w = 200.0,
    use_corp_init     = True,
)

# --- Warmup multi-start (ILP only) ------------------------------------------
# WARMUP_STRATEGY selects which warm-start heuristic to run N times in parallel.
#   "corp"    — spring-embedding connectivity-ordered row placement
#   "contour" — greedy skyline placer with random block-ordering diversity
#   "spring"  — paper-faithful FDGD spring embedding
#   "spsa"    — SequencePairTopology+SA warm start
#   "pso"     — short PSOTopology+PSOOptimizer warm start
#   "bstar"   — short BStarTopology+SA warm start
# WARMUP_N_RUNS: number of parallel warmup sessions (the lowest-cost one is the
#   ILP's start); 0 disables the system and the ILP runs without a start. A
#   warmup that fails only logs a warning; the ILP then also runs without a start.
# WARMUP_MASTER_SEED: base seed; child seeds are master_seed × 10000 + run_index.
#   Same master_seed always produces exactly the same warmup results.
# WARMUP_VISUALIZE: when True, all warmup placements are saved in the output
#   JSON under placement.warmup_runs so the viewer can display them.
# WARMUP_EXHAUSTIVE_ILP: when True, a full ILP pass is run for each warmup
#   result and N ILP placements are stored for comparison (serial — one solver
#   instance at a time; Gurobi licence constraints).
# WARMUP_SPSA_TIMEOUT_SEC: wall-clock budget per SPSA run (ignored for other strategies).
# Note: RUN_MODE == "exhaustive" ignores WARMUP_STRATEGY/WARMUP_EXHAUSTIVE_ILP for
# the ILP pair and instead tries every strategy above once each, keeping the best
# (see WarmupConfig.all_strategies / WarmupManager.run_all_strategies()).
WARMUP_STRATEGY         = "spsa"  # "corp" | "contour" | "spring" | "spsa" | "pso" | "bstar"
WARMUP_N_RUNS           = 8       # 0 → disabled (ILP runs without a start)
WARMUP_MASTER_SEED      = 42
WARMUP_VISUALIZE        = False
WARMUP_EXHAUSTIVE_ILP   = False
WARMUP_SPSA_TIMEOUT_SEC = 10.0    # wall-clock seconds per SPSA warmup run (Python SA)
WARMUP_SPSA_NATIVE_SEC  = 1.0     # the same with the native SA (lib/native.py): restarts within it
WARMUP_N_RUNS_FIXED     = False   # True: WARMUP_N_RUNS set explicitly (main.py --warmup-n-runs); a
                                  # --top-runs solver_preset keeps it (plan top_setups D1)

# --- Output ------------------------------------------------------------------
_OUTPUT_DIR = Path(__file__).parent.parent / "json_files"
_VERSION    = "v01"

# =============================================================================
# 3. LOGGING
# =============================================================================
logger = get_logger(__name__, DEBUG)

# =============================================================================
# 4. ALGORITHM
# =============================================================================

def apply_solver_preset(name: str) -> None:
    """Set the ILP time limit / gap and the warmup runs / SPSA seconds of SOLVER_PRESETS[name]."""
    global WARMUP_N_RUNS, WARMUP_SPSA_TIMEOUT_SEC, WARMUP_SPSA_NATIVE_SEC
    t, gap, runs, spsa_sec, spsa_native_sec = SOLVER_PRESETS[name]
    ILP_SOLVER_PARAMS.time_limit, ILP_SOLVER_PARAMS.mip_gap = t, gap
    WARMUP_N_RUNS, WARMUP_SPSA_TIMEOUT_SEC, WARMUP_SPSA_NATIVE_SEC = runs, spsa_sec, spsa_native_sec


def _build_blocks_dict(raw_blocks: list) -> dict:
    """Convert the blocks list (from py001 JSON) to a block_id-keyed dict."""
    return {str(b["block_id"]): b for b in raw_blocks}


def _share_pair_variants(blocks: dict, pairs: list) -> None:
    """
    Give both partners of every pair the same variant list, in place: the variants
    (by width and height) they share, in the left partner's order. Raises ValueError
    when they share none — such a pair cannot be symmetric.
    """
    def _size(v: dict) -> tuple[int, int]:
        bb = v["main_bbox"]
        return round((bb["x_max"] - bb["x_min"]) / GRID), round((bb["y_max"] - bb["y_min"]) / GRID)

    for a, b in pairs:
        left, right = blocks[str(a)], blocks[str(b)]
        if [_size(v) for v in left["variants"]] == [_size(v) for v in right["variants"]]:
            continue
        rest = list(right["variants"])
        shared: list = []
        for lv in left["variants"]:
            rv = next((v for v in rest if _size(v) == _size(lv)), None)
            if rv is not None:
                rest.remove(rv)
                shared.append((lv, rv))
        if not shared:
            logger.error("Pair %s/%s: partners share no variant (width, height) — cannot be symmetric", a, b)
            raise ValueError(f"optimize: pair {a}/{b} has no shared variant")
        logger.warning("Pair %s/%s: partners have different variants — only the %d shared ones are kept "
                       "(of %d and %d)", a, b, len(shared), len(left["variants"]), len(right["variants"]))
        # Both partners start from the same variant.
        used = next((k for k, (lv, _) in enumerate(shared) if lv.get("is_used")), 0)
        left["variants"], right["variants"] = [lv for lv, _ in shared], [rv for _, rv in shared]
        for blk in (left, right):
            for k, v in enumerate(blk["variants"]):
                v["is_used"] = k == used


def _expand_composite_placements(
    composite_list: list,
    placed_blocks:  dict,
    block_by_id:    dict,
    variant_map:    dict | None = None,
) -> dict:
    """
    Enrich placed composite block entries with group metadata and nested sub_blocks.

    For each composite block in placed_blocks, identifies the selected matching
    variant (via variant_map or bbox matching), computes each member device's
    absolute position, and returns an enriched dict keyed by the composite block_id.

    The composite entry keeps the same top-level fields as a regular placed block
    (main_bbox, pins) but gains: group_id, topology_type, matching_variant,
    and sub_blocks — one entry per member device with their absolute main_bbox and
    absolute pin positions.

    Returns {str(comp_id): enriched_composite_dict} — merge into placed_blocks
    in-place; individual member IDs are NOT added to the top-level placed_blocks.
    """
    enriched: dict = {}

    for cb in composite_list:
        comp_id  = cb["block_id"]
        comp_key = str(comp_id)
        if comp_key not in placed_blocks:
            continue

        pb = placed_blocks[comp_key]
        cx = pb["main_bbox"]["x_min"]
        cy = pb["main_bbox"]["y_min"]
        pw = pb["main_bbox"]["x_max"] - cx
        ph = pb["main_bbox"]["y_max"] - cy

        # Select which matching variant was used — prefer explicit variant_map.
        variants  = cb.get("variants", [])
        vidx      = (variant_map or {}).get(comp_key)
        if vidx is not None and 0 <= vidx < len(variants):
            sel_v = variants[vidx]
        else:
            sel_v = None
            for v in variants:
                vw = v["main_bbox"].get("x_max", 0.0)
                vh = v["main_bbox"].get("y_max", 0.0)
                if abs(vw - pw) < 1e-3 and abs(vh - ph) < 1e-3:
                    sel_v = v
                    break
            if sel_v is None:
                sel_v = next((v for v in variants if v.get("is_used")), variants[0] if variants else {})

        rows            = sel_v.get("rows", 1)
        cols_per_device = sel_v.get("cols_per_device", 1)
        dummy_cols      = sel_v.get("dummy_cols_per_side", 0)
        dummy_rows      = sel_v.get("dummy_rows_top_bottom", 0)

        member_bids = cb.get("group_block_ids", [])
        n_devices   = len(member_bids)
        if n_devices == 0:
            continue

        # Sub_blocks: equal contiguous strips of the composite bbox.
        # Horizontal (side by side) when composite is wider than tall; vertical otherwise.
        sub_blocks: dict = {}
        if pw >= ph:
            strip = pw / n_devices
            for i, mbid in enumerate(member_bids):
                sub_blocks[str(mbid)] = {
                    "main_bbox": {
                        "x_min": round(cx + i * strip,         6),
                        "y_min": round(cy,                      6),
                        "x_max": round(cx + (i + 1) * strip,   6),
                        "y_max": round(cy + ph,                 6),
                    },
                    "pins": {"center": {
                        "x": round(cx + (i + 0.5) * strip, 6),
                        "y": round(cy + ph / 2.0,           6),
                    }},
                }
        else:
            strip = ph / n_devices
            for i, mbid in enumerate(member_bids):
                sub_blocks[str(mbid)] = {
                    "main_bbox": {
                        "x_min": round(cx,                      6),
                        "y_min": round(cy + i * strip,         6),
                        "x_max": round(cx + pw,                 6),
                        "y_max": round(cy + (i + 1) * strip,   6),
                    },
                    "pins": {"center": {
                        "x": round(cx + pw / 2.0,           6),
                        "y": round(cy + (i + 0.5) * strip,  6),
                    }},
                }

        # Build the matching_variant summary for the output (metadata only).
        mv_summary = {
            "rows":                  rows,
            "cols_per_device":       cols_per_device,
            "matching_type":         sel_v.get("matching_type") or "",
            "dummy_cols_per_side":   dummy_cols,
            "dummy_rows_top_bottom": dummy_rows,
            "width_um":              sel_v.get("width_um",  round(pw, 6)),
            "height_um":             sel_v.get("height_um", round(ph, 6)),
        }

        enriched[comp_key] = {
            **pb,  # keeps main_bbox and pins from _compute_placed_blocks
            "block_id":        comp_id,
            "device_type":     cb.get("device_type", ""),
            "group_id":        cb.get("group_id", comp_id - 10_000),
            "topology_type":   cb.get("topology_type", ""),
            "matching_variant": mv_summary,
            "sub_blocks":      sub_blocks,
        }

    return enriched


def _resolve_combination():
    """
    Return (topology_cls, optimizer_cls) when TOPOLOGY + OPTIMIZER are set,
    or None when the picker should decide via RUN_MODE.
    """
    if not TOPOLOGY or not OPTIMIZER:
        return None
    from bstar_topology    import BStarTopology
    from seqpair_topology  import SequencePairTopology
    from sa_optimizer      import SimulatedAnnealingOptimizer
    from ilp_topology      import ILPTopology
    from ilp_optimizer     import ILPOptimizer
    from pso_topology      import PSOTopology
    from pso_optimizer     import PSOOptimizer

    classes = {c.__name__: c for c in (BStarTopology, SequencePairTopology, ILPTopology, PSOTopology,
                                         SimulatedAnnealingOptimizer, ILPOptimizer, PSOOptimizer)}
    topo_map = {n: classes[n] for n in top_runs.PARAMS["topology"].choices}
    opt_map = {n: classes[n] for n in top_runs.PARAMS["optimizer"].choices}
    t_cls = topo_map.get(TOPOLOGY)
    o_cls = opt_map.get(OPTIMIZER)
    if t_cls is None:
        raise ValueError(f"Unknown TOPOLOGY '{TOPOLOGY}'. Valid: {list(topo_map)}")
    if o_cls is None:
        raise ValueError(f"Unknown OPTIMIZER '{OPTIMIZER}'. Valid: {list(opt_map)}")
    return t_cls, o_cls


def _build_run_entry(result) -> dict:
    """Full per-run dict for exhaustive mode output, including placed_blocks."""
    return {
        "run_id":        result.run_id,
        "topology":      result.topology,
        "optimizer":     result.optimizer,
        "status":        result.status,
        "is_best":       False,
        "final_cost":    round(result.final_cost, 6),
        "area_um2":      round(result.area_um2, 4),
        "hpwl_um":       round(result.hpwl_um, 4),
        "aspect_ratio":  round(result.aspect_ratio, 4),
        "n_iterations":  result.n_iterations,
        "t_seed_ms":     round(result.t_seed_ms, 2),
        "t_optimize_ms": round(result.t_optimize_ms, 2),
        "t_total_ms":    round(result.t_total_ms, 2),
        "placed_blocks": result.placed_blocks,
        "error":         result.error_message or None,
        "trace_file":    result.trace_file,
    }


def _build_warmup_run_entries(result) -> list[dict]:
    """
    Expand one ILP PipelineResult's warmup_runs into one full run-entry dict
    per warmup-strategy candidate, so exhaustive mode shows every strategy
    (CORP+ILP, SPSA+ILP, PSO+ILP, ...) as its own tab instead of collapsing
    them into a single ambiguous 'ILPTopology+ILPOptimizer' entry.
    """
    strategies = [w.get("strategy", "") for w in result.warmup_runs]
    dup = {s for s in strategies if strategies.count(s) > 1}

    entries: list[dict] = []
    for w in result.warmup_runs:
        strategy = w.get("strategy", "?")
        suffix   = strategy if strategy not in dup else f"{strategy}_s{w.get('seed', 0)}"
        t_opt    = round(w.get("t_optimize_ms", 0.0), 2)
        entries.append({
            "run_id":          f"{result.topology}+{result.optimizer}::{suffix}",
            "topology":        result.topology,
            "optimizer":       result.optimizer,
            "warmup_strategy": strategy,
            "status":          "success",
            "is_best":         False,
            "final_cost":      round(w.get("cost", 0.0), 6),
            "area_um2":        round(w.get("area_um2", 0.0), 4),
            "hpwl_um":         round(w.get("hpwl_um", 0.0), 4),
            "aspect_ratio":    round(w.get("aspect_ratio", 1.0), 4),
            "n_iterations":    1,
            "t_seed_ms":       0.0,
            "t_optimize_ms":   t_opt,
            "t_total_ms":      t_opt,
            "placed_blocks":   w.get("placed_blocks", {}),
            "error":           None,
            "trace_file":      w.get("trace_file", ""),
        })
    return entries


def _write_trace_manifest(
    trace_dir:    str,
    session_id:   str,
    netlist_id:   str,
    symmetry_mode: str,
    all_results:  list,
    weights,
) -> None:
    """
    Write manifest.json for this session — the index the viewer's Analysis
    tool reads to discover which trace files exist and how to label them.

    Always expands each result's warmup_runs into one entry per warmup
    strategy (same as the exhaustive-mode run_entries construction) rather
    than only doing so when RUN_MODE == "exhaustive": a single fixed
    ILPTopology+ILPOptimizer combo can itself carry multiple warmup-strategy
    sub-results (WarmupConfig.all_strategies), each with its own trace file,
    and those must not collapse into the one merged entry.
    """
    full_entries: list[dict] = []
    for r in all_results:
        if r.optimizer == "ILPOptimizer" and r.warmup_runs:
            full_entries.extend(_build_warmup_run_entries(r))
        elif r.status == "success":
            full_entries.append(_build_run_entry(r))

    entries = [
        {
            "run_id":          e["run_id"],
            "warmup_strategy": e.get("warmup_strategy", ""),
            "topology":        e["topology"],
            "optimizer":       e["optimizer"],
            "trace_file":      e.get("trace_file", ""),
            "final_cost":      e["final_cost"],
            "area_um2":        e["area_um2"],
            "hpwl_um":         e["hpwl_um"],
            "aspect_ratio":    e["aspect_ratio"],
        }
        for e in full_entries
    ]

    manifest = {
        "session_id":    session_id,
        "netlist_id":    netlist_id,
        "symmetry_mode": symmetry_mode,
        "timestamp":     time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "weights": {
            "area_weight":         weights.area_weight,
            "wirelength_weight":   weights.wirelength_weight,
            "aspect_ratio_weight": weights.aspect_ratio_weight,
            "target_aspect_ratio": weights.target_aspect_ratio,
        },
        "runs":          entries,
    }
    manifest_path = Path(trace_dir) / "manifest.json"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    logger.info("Cost trace manifest written: %s (%d runs)", manifest_path, len(entries))


def _warn_unreachable_ar(blocks: dict, w: CostWeights) -> None:
    """Warn when the W/H band [target/tol, target·tol] lies outside what one row (widest) or one
    column (tallest) of the blocks can reach: the AR term then always pays, and the ILP may buy
    empty canvas instead (OPEN-029)."""
    from placement_rules import canvas_bound, variant_dims
    if not blocks or w.aspect_ratio_weight == 0:
        return
    u_x, u_y = canvas_bound(list(blocks), blocks)
    h_min = max(min(h for _, h in variant_dims(b)) for b in blocks.values())
    w_min = max(min(wd for wd, _ in variant_dims(b)) for b in blocks.values())
    if h_min <= 0:
        return
    widest, tallest = u_x / h_min, w_min / u_y
    lo, hi = w.target_aspect_ratio / w.ar_tolerance, w.target_aspect_ratio * w.ar_tolerance
    if hi < tallest or lo > widest:
        logger.warning("target_ar %.3g (band %.3g–%.3g) is outside the reachable W/H range %.3g–%.3g "
                       "(one column … one row): the AR term always pays", w.target_aspect_ratio,
                       lo, hi, tallest, widest)


def optimize(data: dict) -> dict:
    """
    Run the optimizer on the py001 input JSON.

    Output structure (py101):
      generation_params   — unchanged from input
      technology          — unchanged
      blocks[]            — same as input + placed_x, placed_y on every block
      netlist             — unchanged
      symmetry_constraints — unchanged
      placement{}         — optimizer metadata + per-run comparison
    """
    from sa_optimizer   import SAConfig
    from solver_picker  import SolverPicker, _build_exhaustive_doc
    from pipeline       import OptimizationPipeline, build_default_registry

    from hierarchy_builder import (
        build_composite_blocks,
        SYM_MODE_LEVELS,
        LEGACY_SYM_MODES,
        remap_nets_for_composites,
        COMPOSITE_ID_BASE,
    )

    grid = pdk_grid(data["technology"])
    if grid != GRID:
        logger.error("PDK grid of %s is %s µm, the placer uses %s µm", data["technology"], grid, GRID)
        raise ValueError(f"optimize: PDK grid {grid} differs from the placer grid {GRID}")

    raw_blocks       = data.get("blocks", [])
    netlist          = data.get("netlist", {})
    gen_params       = data.get("generation_params", {})
    nets             = netlist.get("nets", [])
    placement_config = data.get("placement_config", {})
    sym_mode         = placement_config.get("symmetry_mode", "balanced")
    sym_mode         = LEGACY_SYM_MODES.get(sym_mode, sym_mode)
    if sym_mode not in SYM_MODE_LEVELS:
        raise KeyError(f"optimize: unknown symmetry_mode '{sym_mode}'")

    # Build composite blocks from hierarchy groups so each matched building
    # block (diff pair, current mirror, …) is placed as one atomic unit whose
    # variants are the pre-computed matching_variants from hierarchy_builder.
    raw_groups      = data.get("groups", [])

    block_by_id = {b["block_id"]: b for b in raw_blocks if "error" not in b}
    composite_list, excluded_ids = build_composite_blocks(raw_groups, block_by_id, nets)

    # Effective block set: composite blocks + ungrouped individual blocks
    effective_raw: list = list(composite_list)
    for blk in raw_blocks:
        if blk.get("block_id") not in excluded_ids and "error" not in blk:
            effective_raw.append(blk)
    blocks = _build_blocks_dict(effective_raw)

    # Remap net pin references so composite members are referenced via the
    # composite block's centre pin (used for HPWL estimation during optimisation).
    effective_nets = remap_nets_for_composites(nets, composite_list, block_by_id)

    # Axis constraints from the group symmetry annotations (hierarchy_builder):
    # a "self" group is centred on its axis, a "pair" group (side L) is mirrored
    # with its partner (side R), same variant on both sides. A group is one node —
    # its composite, or its single device; a self group without a composite falls
    # back to its member devices.
    levels = SYM_MODE_LEVELS[sym_mode]
    comp_of_group = {cb["group_id"]: cb["block_id"] for cb in composite_list}
    group_by_id = {g["group_id"]: g for g in raw_groups}

    def _node(g: dict):
        if g["group_id"] in comp_of_group:
            return comp_of_group[g["group_id"]]
        members = [b for b in g["block_ids"] if b in block_by_id]
        return members[0] if len(members) == 1 else None

    axis_self: dict = {}
    axis_pairs: dict = {}
    for g in raw_groups:
        sym = g.get("symmetry")
        if not sym or sym["level"] not in levels:
            continue
        if sym["role"] == "self":
            node = _node(g)
            nodes = [node] if node is not None else [b for b in g["block_ids"] if b in block_by_id]
            axis_self.setdefault(sym["axis_id"], []).extend(nodes)
        elif sym["side"] == "L":
            left, right = _node(g), _node(group_by_id[sym["partner"]])
            if left is None or right is None:
                logger.warning("Pair groups %d/%d have no single node — not mirrored",
                               g["group_id"], sym["partner"])
                continue
            axis_pairs.setdefault(sym["axis_id"], []).append([left, right])

    # Routing room inside a child subckt (ROUTE_RESERVE "margin", set by the round driver):
    # every effective block grows by its margin; both partners of a pair by the larger one.
    margins: dict = {}
    if data.get("route_margin"):
        from route_reserve import block_margins, inflate
        margins = block_margins(effective_nets, set(data["route_margin"]["ports"]), data["route_margin"]["pitch"])
        for pairs in axis_pairs.values():
            for a, b in pairs:
                margins[a] = margins[b] = max(margins.get(a, 0.0), margins.get(b, 0.0))
        for bid, m in margins.items():
            if m > 0 and str(bid) in blocks:
                inflate(blocks[str(bid)], m)

    sym_groups: list = []
    for axis_id in sorted(set(axis_self) | set(axis_pairs)):
        pairs, selfs = axis_pairs.get(axis_id, []), axis_self.get(axis_id, [])
        if 2 * len(pairs) + len(selfs) < 2:
            continue
        _share_pair_variants(blocks, pairs)
        sym_groups.append({
            "compound_id":               axis_id,
            "axis":                      "vertical",
            "pairs":                     pairs,
            "self_symmetric":            selfs,
            "enforce_matching_variants": bool(pairs),
        })
    # Self nodes are centred on one axis (origin = axis - w/2): all origins are on the
    # grid only when every width has the same grid parity. Pad odd widths by one step;
    # the device then sits GRID/2 (2.5 nm) off its axis.
    for g in sym_groups:
        for node in g["self_symmetric"]:
            for v in blocks[str(node)]["variants"]:
                bb = v["main_bbox"]
                if round((bb["x_max"] - bb["x_min"]) / GRID) % 2:
                    bb["x_max"] = round(bb["x_max"] + GRID, 6)
                    logger.debug("Self node %s: width padded to %.4f (even grid count)",
                                 node, bb["x_max"] - bb["x_min"])

    logger.info(
        "Symmetry mode %s: %d axis group(s), %d self node(s), %d mirrored pair(s)",
        sym_mode, len(sym_groups), sum(len(g["self_symmetric"]) for g in sym_groups),
        sum(len(g["pairs"]) for g in sym_groups),
    )

    logger.info(
        "Symmetry mode: %s  →  %d group(s)  "
        "(%d composite + %d ungrouped = %d effective blocks)",
        sym_mode, len(raw_groups),
        len(composite_list), len(effective_raw) - len(composite_list), len(effective_raw),
    )

    n_blks     = gen_params.get("num_of_blocks", len(raw_blocks))
    seed       = gen_params.get("seed", 0)
    netlist_id = f"s{seed}_n{n_blks}"

    session_id = f"{netlist_id}_{time.strftime('%Y%m%dT%H%M%S')}"
    trace_dir  = str(_TRACES_DIR / session_id) if SAVE_COST_TRACE else None

    logger.info(
        "Starting optimizer: %d effective blocks, %d nets — topology=%s optimizer=%s mode=%s",
        len(blocks), len(effective_nets),
        TOPOLOGY or f"({RUN_MODE})", OPTIMIZER or "auto", RUN_MODE,
    )

    if PLACEMENT_SEED is not None:
        random.seed(PLACEMENT_SEED)
    weights = CostWeights.from_dict(WEIGHTS)
    _warn_unreachable_ar(blocks, weights)
    sa_cfg = SAConfig(
        initial_temp     = SA_INITIAL_TEMP,
        final_temp       = SA_FINAL_TEMP,
        max_iterations   = SA_MAX_ITER,
        stagnation_limit = SA_STAGNATION,
        epoch_size       = SA_EPOCH_SIZE,
    )

    fixed_combo = _resolve_combination()
    all_results = []

    # Per-optimizer kwargs — each optimizer only receives its own params.
    # Used in exhaustive/random mode so ILP kwargs don't pollute SA/PSO runs.
    per_opt_kwargs: dict = {}
    ilp_kwargs: dict = {}
    if ILP_SOLVER_PARAMS is not None:
        ilp_kwargs["solver_params"] = ILP_SOLVER_PARAMS if PLACEMENT_SEED is None else \
            dataclasses.replace(ILP_SOLVER_PARAMS, seed=PLACEMENT_SEED)
    if WARMUP_N_RUNS > 0:
        ilp_kwargs["warmup_config"] = WarmupConfig(
            strategy         = WARMUP_STRATEGY,
            n_runs           = WARMUP_N_RUNS,
            master_seed      = WARMUP_MASTER_SEED if PLACEMENT_SEED is None else PLACEMENT_SEED,
            visualize        = WARMUP_VISUALIZE,
            exhaustive_ilp   = WARMUP_EXHAUSTIVE_ILP,
            all_strategies   = RUN_MODE == "exhaustive",  # try every warmup strategy, keep best
            spsa_timeout_sec = WARMUP_SPSA_NATIVE_SEC if native.module() else WARMUP_SPSA_TIMEOUT_SEC,
            sym_groups       = sym_groups,
        )
    if ilp_kwargs:
        per_opt_kwargs["ILPOptimizer"] = ilp_kwargs
    per_opt_kwargs["PSOOptimizer"]      = {"pso_config": PSO_CONFIG if PLACEMENT_SEED is None else
                                           dataclasses.replace(PSO_CONFIG, seed=PLACEMENT_SEED)}

    if fixed_combo is not None:
        # Single combination selected via TOPOLOGY + OPTIMIZER constants
        t_cls, o_cls = fixed_combo
        single_kwargs = per_opt_kwargs.get(o_cls.__name__, {})
        pipeline = OptimizationPipeline(
            topology_cls     = t_cls,
            optimizer_cls    = o_cls,
            sa_config        = sa_cfg,
            weights          = weights,
            auto_calibrate   = True,
            sym_groups       = sym_groups,
            optimizer_kwargs = single_kwargs,
            use_power_rails  = USE_POWER_RAILS,
            save_trace       = SAVE_COST_TRACE,
            trace_dir        = trace_dir,
            solver_backend   = ILP_SOLVER_PARAMS.backend,
        )
        run_id = f"{t_cls.__name__}+{o_cls.__name__}"
        result = pipeline.run(blocks, effective_nets, seed_mode=SEED_MODE, run_id=run_id)
        all_results = [result]
        logger.info(
            "Single run %s: status=%s cost=%.4f t=%.0fms",
            run_id, result.status, result.final_cost, result.t_total_ms,
        )
        if result.error_message:
            logger.error("  error: %s", result.error_message)

    else:
        picker = SolverPicker(
            sa_config            = sa_cfg,
            weights              = weights,
            auto_calibrate       = True,
            sym_groups           = sym_groups,
            per_optimizer_kwargs = per_opt_kwargs,
            use_power_rails      = USE_POWER_RAILS,
            save_trace           = SAVE_COST_TRACE,
            trace_dir            = trace_dir,
            solver_backend       = ILP_SOLVER_PARAMS.backend,
        )
        if RUN_MODE == "exhaustive":
            doc = picker.run_exhaustive(
                blocks, effective_nets, seed_mode=SEED_MODE, netlist_id=netlist_id
            )
            all_results = picker._last_results
        else:
            all_results = picker.run_random(blocks, effective_nets, seed_mode=SEED_MODE)

    for r in all_results:
        run_log.event("run_result", run_id=r.run_id, status=r.status, cost=r.final_cost, error=r.error_message)

    # Pick the best successful run
    success = [r for r in all_results if r.status == "success"]
    if not success:
        logger.error("All runs failed. Check logs for details.")
        for r in all_results:
            if r.error_message:
                logger.error("  %s: %s", r.run_id, r.error_message)
        best = all_results[0] if all_results else None
    else:
        best = min(success, key=lambda r: r.final_cost)
        logger.info(
            "Best run: %s  cost=%.4f  area=%.2f µm²  AR=%.3f",
            best.run_id, best.final_cost, best.area_um2, best.aspect_ratio,
        )

    # Inflated blocks (route margin) back to their device boxes, before composite expansion.
    if margins:
        from route_reserve import deflate
        for r in all_results:
            for placed in [r.placed_blocks] + [w.get("placed_blocks", {}) for w in r.warmup_runs]:
                for key, e in (placed or {}).items():
                    if key.isdigit() and margins.get(int(key), 0) > 0 and "main_bbox" in e:
                        deflate(e, margins[int(key)])

    # Enrich composite block entries with group metadata and nested sub_blocks.
    # Composite IDs (≥ 10_000) are kept as top-level keys in placed_blocks so
    # DRC operates on the composite bounding box; individual member positions
    # are nested inside each composite's sub_blocks dict.
    if best is not None and composite_list:
        expanded = _expand_composite_placements(
            composite_list, best.placed_blocks, block_by_id, best.variant_map
        )
        best.placed_blocks.update(expanded)
        logger.info(
            "Composite expansion: enriched %d group block(s) with sub_blocks", len(expanded)
        )

    # Same enrichment for every exhaustive run result so all placed_blocks are consistent.
    if RUN_MODE == "exhaustive" and composite_list:
        for r in all_results:
            if r.status == "success" and r.placed_blocks:
                exp = _expand_composite_placements(
                    composite_list, r.placed_blocks, block_by_id, r.variant_map
                )
                r.placed_blocks.update(exp)
            # Each warmup-strategy candidate carries its own placed_blocks — expand those too.
            for w in r.warmup_runs:
                if w.get("placed_blocks"):
                    exp_w = _expand_composite_placements(
                        composite_list, w["placed_blocks"], block_by_id, w.get("variant_map", {})
                    )
                    w["placed_blocks"].update(exp_w)

    placement_meta: dict = {}
    is_exhaustive = RUN_MODE == "exhaustive" and len(all_results) > 1

    if is_exhaustive:
        # --- Exhaustive mode: one full entry per run, all with placed_blocks ---
        # ILP results carrying warmup_runs are expanded into one entry per
        # warmup strategy (CORP+ILP, SPSA+ILP, ...) instead of one merged entry,
        # so every strategy that was actually run is visible, not just the winner.
        run_entries: list[dict] = []
        for r in all_results:
            if r.optimizer == "ILPOptimizer" and r.warmup_runs:
                run_entries.extend(_build_warmup_run_entries(r))
            else:
                run_entries.append(_build_run_entry(r))

        # final_cost is directly comparable across runs: every pair is scored
        # with the same absolute objective (CostEvaluator).
        successful = [e for e in run_entries if e["status"] == "success"]
        best_run_id = min(successful, key=lambda e: e["final_cost"])["run_id"] if successful else ""
        if not best_run_id and run_entries:
            best_run_id = run_entries[0]["run_id"]
        for e in run_entries:
            e["is_best"] = (e["run_id"] == best_run_id)
        placement_meta = {
            "mode":         "exhaustive",
            "seed_mode":    SEED_MODE,
            "best_run_id":  best_run_id,
            "runs":         run_entries,
        }
    elif best:
        # --- Single / random mode: flat structure (backward compatible) ---
        placement_meta = {
            "run_id":        best.run_id,
            "topology":      best.topology,
            "optimizer":     best.optimizer,
            "seed_mode":     SEED_MODE,
            "final_cost":    round(best.final_cost, 6),
            "area_um2":      round(best.area_um2, 4),
            "hpwl_um":       round(best.hpwl_um, 4),
            "aspect_ratio":  round(best.aspect_ratio, 4),
            "n_iterations":  best.n_iterations,
            "t_seed_ms":     round(best.t_seed_ms, 2),
            "t_optimize_ms": round(best.t_optimize_ms, 2),
            "t_total_ms":    round(best.t_total_ms, 2),
            "placed_blocks": best.placed_blocks,
        }
        if best.warmup_runs:
            placement_meta["warmup_runs"] = best.warmup_runs

    # Warmup runs of the ILP (time, cost, legal, used as start) for the viewer's output log.
    summary = next((r.warmup_summary for r in all_results if r.warmup_summary), None)
    if summary:
        placement_meta["warmup_summary"] = summary
    placement_meta["weights"] = weights.to_dict()

    if SAVE_COST_TRACE and trace_dir:
        _write_trace_manifest(trace_dir, session_id, netlist_id, sym_mode, all_results, weights)

    return {
        "generation_params":    gen_params,
        "technology":           data.get("technology", ""),
        "placement_config":     placement_config,
        "blocks":               raw_blocks,
        "netlist":              netlist,
        "symmetry_constraints": data.get("symmetry_constraints", {}),
        "groups":               data.get("groups", []),
        "placement":            placement_meta,
    }


# --- Hierarchical placement: one optimize() per subckt round, leaf -> top --------

def _with_constants(overrides: dict, fn, *args):
    """Run fn with module constants temporarily replaced (per-round AR and placer, D4/D5)."""
    saved = {k: globals()[k] for k in overrides}
    globals().update(overrides)
    try:
        return fn(*args)
    finally:
        globals().update(saved)


def _placer_overrides(subckt: str) -> dict:
    """Module constants of one subckt round: every PLACER_MAP key is optional and replaces only
    its own global value; "weights" is merged key by key over WEIGHTS."""
    entry = PLACER_MAP.get(subckt)
    if not entry:
        return {}
    bad = sorted(set(entry) - _PLACER_MAP_KEYS)
    if bad:
        raise KeyError(f"optimize: --placer-map {subckt}: unknown key(s) {bad}; known: {sorted(_PLACER_MAP_KEYS)}")
    unknown = [k for k in entry.get("params", {}) if k not in globals() or not k.isupper()]
    if unknown:
        raise KeyError(f"optimize: --placer-map {subckt}: unknown constants {unknown}")
    out = dict(entry.get("params", {}))
    if "topology" in entry or "optimizer" in entry:
        topo, opt = entry.get("topology", TOPOLOGY), entry.get("optimizer", OPTIMIZER)
        if not topo or not opt:
            raise ValueError(f"optimize: --placer-map {subckt}: topology and optimizer are both needed, "
                             "from the entry or from --run-mode user")
        out.update(RUN_MODE="user", TOPOLOGY=topo, OPTIMIZER=opt)
    if "weights" in entry:
        out["WEIGHTS"] = {**WEIGHTS, **entry["weights"]}
    return out


def _run_overrides(subckt: str, settings: dict, placer: dict) -> dict:
    """Module constants of one --top-runs run for one round (settings = top_runs keys of the
    round's scope), over the globals and the round's PLACER_MAP overrides `placer` (D1)."""
    get = lambda k: placer.get(k, globals()[k])
    out: dict = {}
    w = {k: settings[k] for k in _WEIGHT_KEYS if k in settings}
    if w:
        out["WEIGHTS"] = {**get("WEIGHTS"), **w}
    if "seed" in settings:
        out["PLACEMENT_SEED"] = settings["seed"]
    if "run_mode" in settings:
        out["RUN_MODE"] = settings["run_mode"]
        if settings["run_mode"] != "user":
            out.update(TOPOLOGY="", OPTIMIZER="")
    out.update({k.upper(): settings[k] for k in ("topology", "optimizer") if k in settings})
    if out.get("RUN_MODE") == "user" and not (out.get("TOPOLOGY", get("TOPOLOGY")) and
                                              out.get("OPTIMIZER", get("OPTIMIZER"))):
        raise ValueError(f"top runs: {subckt or 'TOP'}: run_mode=user needs a topology and an optimizer")
    if "solver" in settings or "solver_preset" in settings:
        ilp = out["ILP_SOLVER_PARAMS"] = copy.deepcopy(get("ILP_SOLVER_PARAMS"))
        ilp.backend = settings.get("solver", ilp.backend)
    if "solver_preset" in settings:
        t, gap, runs, spsa_sec, spsa_native_sec = SOLVER_PRESETS[settings["solver_preset"]]
        ilp.time_limit, ilp.mip_gap = t, gap
        out.update(WARMUP_N_RUNS=runs, WARMUP_SPSA_TIMEOUT_SEC=spsa_sec, WARMUP_SPSA_NATIVE_SEC=spsa_native_sec)
        # explicit values of the lower layers win over the preset (key by key, D1)
        if WARMUP_N_RUNS_FIXED:
            out["WARMUP_N_RUNS"] = WARMUP_N_RUNS
        out.update({k: v for k, v in PLACER_MAP.get(subckt, {}).get("params", {}).items() if k in out})
    if "warmup_strategy" in settings:
        out["WARMUP_STRATEGY"] = settings["warmup_strategy"]
    if "warmup_n_runs" in settings:
        out["WARMUP_N_RUNS"] = settings["warmup_n_runs"]
    return out


def _round_runs(subckt: str, top: bool, settings: dict | None = None) -> list[dict]:
    """Constant overrides of each run of a round: TOP runs once at its target_ar; a subckt once
    per SUBCKT_TARGET_ARS value, or once when its PLACER_MAP weights or its --top-runs settings
    set target_ar."""
    settings = settings or {}
    over = _placer_overrides(subckt)
    over.update(_run_overrides(subckt, settings, over))
    w = over.get("WEIGHTS", WEIGHTS)
    own_ar = "target_ar" in PLACER_MAP.get(subckt, {}).get("weights", {}) or "target_ar" in settings
    ars = (w["target_ar"],) if top or own_ar else SUBCKT_TARGET_ARS
    k, s = w.get("ar_tol", 1), sorted(ars)
    if any(a * k >= b / k for a, b in zip(s, s[1:])):
        logger.warning("Round %s: ar_tol %.3g makes the W/H bands of %s overlap — runs may return "
                       "the same layout", subckt, k, list(s))
    return [{**over, "WEIGHTS": {**w, "target_ar": ar}} for ar in ars]


def _round_key(subckt: str, runs: list[dict], child_keys: list) -> str:
    """Cache key of a round (D9): every module constant as the round's runs set it, plus the keys
    of the child layouts it places; equal keys = the same placement problem."""
    consts = {k: v for k, v in globals().items() if k.isupper()}
    jsonable = lambda o: dataclasses.asdict(o) if dataclasses.is_dataclass(o) else repr(o)
    text = json.dumps([subckt, [{**consts, **r} for r in runs], child_keys], sort_keys=True, default=jsonable)
    return hashlib.sha256(text.encode()).hexdigest()


def run_key(run: dict, top: str, subckts) -> str:
    """Same key = the same run in every round (main.py merges such --top-runs runs): the key of
    TOP and of every subckt below it, without child keys (equal settings everywhere suffice)."""
    keys = [_round_key(top, _round_runs(top, True, run.get(top_runs.TOP)), [])]
    keys += [_round_key(s, _round_runs(s, False, run.get(s)), []) for s in sorted(subckts)]
    return hashlib.sha256("".join(keys).encode()).hexdigest()


def check_placer_map() -> None:
    """Raise on a bad PLACER_MAP entry before any round runs (main.py, after the CLI overrides)."""
    for subckt in PLACER_MAP:
        CostWeights.from_dict(_placer_overrides(subckt).get("WEIGHTS", WEIGHTS))


def _best_placed(placement: dict) -> dict:
    if "runs" in placement:
        return next(r for r in placement["runs"] if r["is_best"])["placed_blocks"]
    return placement.get("placed_blocks", {})


def _subtree(owner: dict, path: str) -> set:
    return {b for b, o in owner.items() if o == path or o.startswith(path + ".")}


def _instance_maps(by_id: dict, owner: dict, rep: str, inst: str) -> tuple[dict, dict]:
    """(net map, block-id map) from the representative instance `rep` onto `inst` of the
    same subckt, matched by the device path relative to the instance."""
    rep_by_rel = {by_id[b]["inst"][len(rep) + 1:]: b for b in _subtree(owner, rep)}
    nets, ids = {}, {}
    for b in _subtree(owner, inst):
        rb = rep_by_rel.get(by_id[b]["inst"][len(inst) + 1:])
        if rb is None:
            continue
        ids[rb] = b
        for t, n in by_id[rb].get("terminals", {}).items():
            if n and by_id[b]["terminals"].get(t):
                nets[n] = by_id[b]["terminals"][t]
    return nets, ids


def _tracks(data: dict) -> tuple[float, float]:
    """(pitch, width) of a routing track of the run's PDK."""
    import pcell
    pdk_name = data["generation_params"].get("pdk")
    if not pdk_name:
        raise KeyError("_tracks: placement JSON has no generation_params.pdk")
    t = pcell.load_pdk(pdk_name)["tracks"]
    return t["pitch"], t["width"]


def _layout(placed: dict, macros: dict, round_nets: list, port_nets: set, tracks: tuple) -> dict:
    """A placed round as a library layout: entries relative to (0, 0), macro entries
    marked with their child layout and orientation, port pins at the centroid (rep names).
    The box holds the routing reserve (ROUTE_RESERVE): block margins plus (port nets) x pitch
    per side, or the L-route rectangles outside the devices (kept in "reserve")."""
    from hier_placer import normalize, pin_block_id, port_pin, shift
    from route_reserve import reserve

    placed = _marked({k: e for k, e in placed.items() if k.isdigit()}, macros)      # no rails
    key_of = {int(k): k for k in placed}
    for k, e in placed.items():
        for sub in e.get("sub_blocks", {}):
            key_of[int(sub)] = k
    keys_on = lambda net: sorted({key_of[pin_block_id(p)] for p in net["pins"] if pin_block_id(p) in key_of})
    ports = [n for n in round_nets if n["net_id"] in port_nets and keys_on(n)]
    pad = len(ports) * tracks[0] if ROUTE_RESERVE == "margin" else 0.0
    w, h, placed = normalize(placed, pad)
    centre = lambda k: ((placed[k]["main_bbox"]["x_min"] + placed[k]["main_bbox"]["x_max"]) / 2,
                        (placed[k]["main_bbox"]["y_min"] + placed[k]["main_bbox"]["y_max"]) / 2)
    rects: list = []
    if ROUTE_RESERVE == "rects":
        boxes = [tuple(e["main_bbox"][k] for k in ("x_min", "y_min", "x_max", "y_max")) for e in placed.values()]
        rects = reserve(boxes, [[centre(k) for k in keys_on(n)] for n in round_nets
                                if n.get("net_type") != "power" and len(keys_on(n)) > 1], tracks[1])
        if rects:       # reserve outside the devices' box enlarges the macro (shift to keep (0, 0))
            x0, y0 = min(0.0, *(r[0] for r in rects)), min(0.0, *(r[1] for r in rects))
            w, h = max(w, *(r[2] for r in rects)) - x0, max(h, *(r[3] for r in rects)) - y0
            if x0 < 0 or y0 < 0:
                for e in placed.values():
                    shift(e, -x0, -y0)
                rects = [(r[0] - x0, r[1] - y0, r[2] - x0, r[3] - y0) for r in rects]
    pins = {n["net_id"]: port_pin([centre(k) for k in keys_on(n)]) for n in ports}
    return {"w": round(w, 6), "h": round(h, 6), "placed": placed, "pins": pins, "reserve": rects}


def _rename_nets(obj, nets: dict):
    """A copy of a placed entry with the representative's net names replaced by the instance's:
    every "net" value and every pin key that is a net name."""
    if isinstance(obj, list):
        return [_rename_nets(x, nets) for x in obj]
    if not isinstance(obj, dict):
        return obj
    out = {}
    for k, v in obj.items():
        if k == "net" and isinstance(v, str):
            out[k] = nets.get(v, v)
        elif k == "pins" and isinstance(v, dict):
            out[k] = {nets.get(p, p): _rename_nets(x, nets) for p, x in v.items()}
        else:
            out[k] = _rename_nets(v, nets)
    return out


def _flatten(placed: dict, ctx: dict, groups: list, rep: str, inst: str, ids: dict, nets: dict) -> dict:
    """Expand every macro entry recursively into the flat placed_blocks today's readers know:
    devices keyed by their own block id, every placed composite by COMPOSITE_ID_BASE + a new
    group id, its group (block ids of this instance) appended to ctx["groups"]; net names of
    the representative mapped onto the instance."""
    from hier_placer import expand
    from hierarchy_builder import COMPOSITE_ID_BASE

    out = {}
    for key, e in placed.items():
        if "macro" in e:
            m = e["macro"]
            child = inst + m["inst"][len(rep):]
            lib = ctx["library"][m["subckt"]]
            sub = expand(lib["layouts"][m["layout"]], e["main_bbox"]["x_min"], e["main_bbox"]["y_min"], e["orient"])
            child_nets, child_ids = _instance_maps(ctx["by_id"], ctx["owner"], lib["rep"], child)
            out.update(_flatten(sub, ctx, lib["groups"], lib["rep"], child, child_ids, child_nets))
            continue
        if not key.isdigit():           # power-rail pseudo blocks of the TOP round
            out[key] = e
            continue
        e = _rename_nets({k: v for k, v in e.items() if k != "macro"}, nets) if nets else \
            {k: v for k, v in e.items() if k != "macro"}
        if inst:
            e["inst"] = inst
        if int(key) < COMPOSITE_ID_BASE:
            out[str(ids.get(int(key), int(key)))] = e
            continue
        e["sub_blocks"] = {str(ids.get(int(s), int(s))): v for s, v in e.get("sub_blocks", {}).items()}
        old = e.get("group_id", int(key) - COMPOSITE_ID_BASE)
        gid = ctx["gmap"].get((inst, old))
        if gid is None:
            gid = ctx["gmap"][(inst, old)] = len(ctx["groups"])
            g = _rename_nets(copy.deepcopy(next(g for g in groups if g["group_id"] == old)), nets)
            g.update(group_id=gid, block_ids=[ids.get(b, b) for b in g["block_ids"]], _inst=inst)
            ctx["groups"].append(g)
        e["group_id"] = gid
        out[str(COMPOSITE_ID_BASE + gid)] = e
    return out


def optimize_hierarchical(data: dict, setup: dict | None = None, cache: dict | None = None) -> dict:
    """Place every subckt round of data["hierarchy"] leaf -> top (plan P2): a round's blocks
    are its own devices plus one macro per placed child instance; below TOP every round runs
    once per SUBCKT_TARGET_ARS value and its distinct layouts become the macro's variants.
    setup: one --top-runs run {scope: settings}; cache: {round key: library entry}, shared by
    the runs of one batch, so a subckt is placed again only when its key changes (D9)."""
    from hier_placer import boundary_nets, macro_spacing_key, macro_variants, round_nets
    from spacing import spacing_key

    by_id = {b["block_id"]: b for b in data["blocks"] if "error" not in b}
    owner = {int(b): o for b, o in data["hierarchy"]["block_owner"].items()}
    nets = data["netlist"]["nets"]
    base = {k: v for k, v in data.items() if k != "hierarchy"}
    tracks = _tracks(data)
    library: dict = {}
    keys: dict = {}
    setup, cache = setup or {}, {} if cache is None else cache
    rounds = data["hierarchy"]["rounds"]
    for i, rnd in enumerate(rounds):
        subckt, rep = rnd["subckt"], rnd["rep_path"]
        runs = _round_runs(subckt, rep == "", setup.get(top_runs.TOP if rep == "" else subckt))
        if rep:
            key = keys[subckt] = _round_key(subckt, runs, [keys[c] for c in sorted({ch["subckt"] for ch in rnd["children"]})])
            if key in cache:
                library[subckt] = cache[key]
                logger.info("Round %s: layouts of an earlier run reused (same settings and children)", subckt)
                continue
        own = [by_id[b] for b in rnd["own_block_ids"]]
        macros: dict = {}
        child_of: dict = {}
        for k, ch in enumerate(rnd["children"]):
            lib, mid = library[ch["subckt"]], MACRO_ID_BASE + k
            net_map, _ = _instance_maps(by_id, owner, lib["rep"], ch["inst"])
            layouts = [{"w": L["w"], "h": L["h"], "pins": {net_map.get(n, n): p for n, p in L["pins"].items()}}
                       for L in lib["layouts"]]
            macros[mid] = {"block_id": mid, "device_type": "macro", "spacing_key": lib["key"],
                           "inst": ch["inst"], "subckt": ch["subckt"], "num_pins": len(layouts[0]["pins"]),
                           "variants": macro_variants(layouts, MACRO_ORIENTS)}
            child_of.update({b: mid for b in _subtree(owner, ch["inst"])})
        r_nets = round_nets(nets, set(rnd["own_block_ids"]), child_of, {m: m for m in macros})
        sub = {**base, "blocks": own + list(macros.values()), "groups": rnd["groups"],
               "netlist": {**data["netlist"], "nets": r_nets}}
        ports = boundary_nets(nets, _subtree(owner, rep)) if rep else set()
        if rep and ROUTE_RESERVE == "margin":
            sub["route_margin"] = {"pitch": tracks[0], "ports": sorted(ports)}
        logger.info("Round %s (%s): %d devices, %d macros, %d nets, AR %s",
                    subckt, rep or "TOP", len(own), len(macros), len(r_nets),
                    [r["WEIGHTS"]["target_ar"] for r in runs])
        with run_log.stage("round", subckt=subckt, index=i + 1, total=len(rounds)) as done:
            results = [_with_constants(r, optimize, copy.deepcopy(sub)) for r in runs]
            done["costs"] = [final_cost(res["placement"]) for res in results]
        if rep == "":
            return _hier_output(data, results[0], rnd["groups"], library, macros, by_id, owner)
        layouts = []
        for res in results:
            placed = _best_placed(res["placement"])
            if not placed:
                raise ValueError(f"optimize: round {subckt} found no placement")
            lay = _layout(placed, macros, r_nets, ports, tracks)
            lay["weights"] = res["placement"]["weights"]
            if all(abs(lay["w"] - L["w"]) > GRID / 2 or abs(lay["h"] - L["h"]) > GRID / 2 for L in layouts):
                layouts.append(lay)
        library[subckt] = cache[key] = {"rep": rep, "layouts": layouts, "groups": rnd["groups"],
                           "key": macro_spacing_key([spacing_key(b) for b in own] + [m["spacing_key"] for m in macros.values()])}
        logger.info("Round %s: %d distinct layout(s) %s", subckt, len(layouts),
                    [(L["w"], L["h"]) for L in layouts])
    raise ValueError("optimize: hierarchy has no top round")


def _hier_output(data: dict, top: dict, top_groups: list, library: dict, macros: dict,
                 by_id: dict, owner: dict) -> dict:
    """The TOP result in the flat py101 shape: placed_blocks of every run expanded, groups = the
    groups actually placed (one per composite, partners renumbered), the library kept."""
    placement = top["placement"]
    ctx = {"library": library, "by_id": by_id, "owner": owner, "gmap": {}, "groups": []}
    flat = lambda placed: _flatten(_marked(placed, macros), ctx, top_groups, "", "", {}, {})
    if "runs" in placement:
        for r in placement["runs"]:
            if r.get("placed_blocks"):
                r["placed_blocks"] = flat(r["placed_blocks"])
    if placement.get("placed_blocks"):
        placement["placed_blocks"] = flat(placement["placed_blocks"])
    axes: dict = {}                     # each round numbers its axes from 0: one id per (instance, axis)
    for g in ctx["groups"]:
        inst = g.pop("_inst")
        sym = g.get("symmetry")
        if sym and "partner" in sym:
            sym["partner"] = ctx["gmap"].get((inst, sym["partner"]))
        if sym and "axis_id" in sym:
            sym["axis_id"] = axes.setdefault((inst, sym["axis_id"]), len(axes))
    placement["hierarchy"] = {"library": {s: {k: v for k, v in lib.items() if k != "groups"} for s, lib in library.items()}}
    return {**top, "blocks": data["blocks"], "netlist": data["netlist"], "groups": ctx["groups"],
            "symmetry_constraints": data.get("symmetry_constraints", {}), "hierarchy": data["hierarchy"],
            "placement": placement}


def final_cost(placement: dict) -> float | None:
    """Cost of the best run of a placement section (single or exhaustive shape)."""
    if "runs" in placement:
        return next((r["final_cost"] for r in placement["runs"] if r.get("is_best")), None)
    return placement.get("final_cost")


def _marked(placed: dict, macros: dict) -> dict:
    """TOP placement with each macro entry marked by its child layout and orientation."""
    placed = copy.deepcopy(placed)
    for key, e in placed.items():
        m = macros.get(int(key)) if key.isdigit() else None
        if m is not None:
            v = m["variants"][e["variant_index"]]["macro"]
            e["orient"] = v["orient"]
            e["macro"] = {"subckt": m["subckt"], "inst": m["inst"], "layout": v["layout"]}
    return placed


# =============================================================================
# 5. ENTRY POINT
# =============================================================================

def run(data: dict, setups: list[dict] | None = None):
    """Called by main.py pipeline. Validates input then runs optimizer. setups: --top-runs runs
    ({scope: settings}, lib/top_runs.py) → one result per run, each with placement["top_run"];
    run sequentially, since a round's settings swap module constants (_with_constants)."""
    if "blocks" not in data:
        raise KeyError("run: input JSON missing 'blocks'")
    if "netlist" not in data:
        raise KeyError("run: input JSON missing 'netlist'")
    if "technology" not in data:
        raise KeyError("run: input JSON missing 'technology'")
    hier = len(data.get("hierarchy", {}).get("rounds", [])) > 1
    if setups is None:
        return optimize_hierarchical(data) if hier else optimize(data)
    cache: dict = {}
    results = []
    for i, setup in enumerate(setups, 1):
        label = top_runs.label(setup)
        with run_log.stage("top_run", index=i, total=len(setups), label=label) as done:
            if hier:
                res = optimize_hierarchical(data, setup, cache)
            else:
                res = _with_constants(_round_runs("", True, setup.get(top_runs.TOP))[0], optimize, copy.deepcopy(data))
            done["cost"] = final_cost(res["placement"])
        res["placement"]["top_run"] = {"index": i, "label": label, "setup": setup}
        results.append(res)
    return results


def main_standalone(path: str) -> None:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    result = run(data)

    gp  = result["generation_params"]
    n   = gp.get("num_of_blocks", 0)
    s   = gp.get("seed", 0)
    _OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    out = _OUTPUT_DIR / f"s{s}_n{n}_py101_{_VERSION}.json"

    with open(out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    logger.info("Saved → %s", out)


if __name__ == "__main__":
    if len(sys.argv) == 2:
        main_standalone(sys.argv[1])
    else:
        logger.error("Usage: 101_placementOptimizer.py <s##_n##_py001_v01.json>")
        sys.exit(1)
