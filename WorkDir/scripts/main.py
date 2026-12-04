#!/usr/bin/env python3
"""
Placement optimizer hub — run pipeline scripts and optionally save their output.

Edit the CONFIGURATION block below, then run:
    python main.py

CLI usage (used by the viewer's Simulate dialog):
    python main.py --seed 42 --num-blocks 15 --run-mode random
    python main.py --seed 7  --num-blocks 10 --run-mode user \
                   --topology BStarTopology --optimizer SimulatedAnnealingOptimizer
    python main.py --solver highs --solver-preset fast     # ILP without a Gurobi licence
    python main.py --route                                  # + routing stage 201 (MAGICAL Docker)
"""

import argparse
import importlib.util
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "lib"))
import pdk_detect

# =============================================================================
# CONFIGURATION  (edit here — CLI args override these when provided)
# =============================================================================
SEED       =  42    # random seed passed to every script
NUM_BLOCKS = 15    # number of devices of the random netlist (runs without --netlist)

SAVE_FILES = True  # False → run without writing any files to disk
VERSION    = "v01" # json structure version tag (see testFiles_naming.md)

RUN_ROUTING = False  # True → run stage 201 without --route (requires MAGICAL Docker)

_OUTPUT_DIR = Path(__file__).parent.parent / "json_files"
_PDK_ROOT   = Path(__file__).parent.parent / "pdk"

# =============================================================================
# HELPERS
# =============================================================================

def _load_script(filename: str):
    """Import a same-directory script by filename (names may start with digits)."""
    path = Path(__file__).parent / filename
    spec = importlib.util.spec_from_file_location(filename, path)
    mod  = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _save(data: dict, script_id: str, version: str = VERSION) -> None:
    """Save data to json_files/ using the project naming convention."""
    n  = data["generation_params"]["num_of_blocks"]
    s  = data["generation_params"]["seed"]
    _OUTPUT_DIR.mkdir(exist_ok=True)
    out = _OUTPUT_DIR / f"s{s}_n{n}_py{script_id}_{version}.json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"Saved: {out}", file=sys.stderr)


def _configure_optimizer(opt, args) -> None:
    """Override 101's module constants from the CLI; explicit --warmup-* win over the preset."""
    opt.RUN_MODE  = args.run_mode
    opt.TOPOLOGY  = args.topology if args.run_mode == "user" else ""
    opt.OPTIMIZER = args.optimizer if args.run_mode == "user" else ""

    opt.ILP_SOLVER_PARAMS.backend = args.solver
    if args.solver_preset:
        opt.apply_solver_preset(args.solver_preset)

    # Warmup overrides (only when explicitly provided via CLI)
    if args.warmup_strategy:
        opt.WARMUP_STRATEGY = args.warmup_strategy
    if args.warmup_n_runs >= 0:
        opt.WARMUP_N_RUNS = args.warmup_n_runs
    if args.warmup_visualize:
        opt.WARMUP_VISUALIZE = True
    if args.save_cost_trace:
        opt.SAVE_COST_TRACE = True
    if args.placer_map:
        opt.PLACER_MAP = json.loads(Path(args.placer_map).read_text(encoding="utf-8"))

# =============================================================================
# PIPELINE
# =============================================================================

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="ALDA placement optimizer hub")
    parser.add_argument("--seed",       type=int, default=SEED,       help="Random seed (default: %(default)s)")
    parser.add_argument("--num-blocks", type=int, default=NUM_BLOCKS, help="Devices of the random gpdk090 netlist (001), ignored when --netlist is given (default: %(default)s)")
    parser.add_argument("--netlist",    default="",  help="Path to a SPICE .sp netlist; activates netlist-driven block generation (013)")
    parser.add_argument("--run-mode",   default="exhaustive",         choices=["random", "exhaustive", "user"],
                        help="Solver selection mode (default: %(default)s)")
    parser.add_argument("--topology",   default="",  help="Topology class name (required when --run-mode user)")
    parser.add_argument("--optimizer",  default="",  help="Optimizer class name (required when --run-mode user)")
    parser.add_argument("--version",    default=VERSION, help="Output version tag (default: %(default)s)")
    parser.add_argument("--route", action="store_true", default=RUN_ROUTING,
                        help="Run the routing stage 201 (Anaroute, needs the MAGICAL Docker image) (default: off)")
    parser.add_argument("--sym-mode", dest="sym_mode", default="balanced",
                        choices=["matched", "balanced", "mirrored"],
                        help="Symmetry constraint aggressiveness for netlist-driven runs (default: %(default)s)")
    parser.add_argument("--random-sizes", dest="random_sizes", action="store_true", default=False,
                        help="With --netlist: random device sizes, equal within a group, instead of the netlist's (gpdk090 only; "
                             "always on without --netlist)")
    parser.add_argument("--pdk", default="",
                        help="With --netlist: PDK folder under WorkDir/pdk/ (e.g. sky130) or gpdk090; "
                             "default: picked from the netlist's device models")
    parser.add_argument("--drop-unknown", dest="drop_unknown", action="store_true", default=False,
                        help="With --netlist: drop devices without a valid block (sizing / limits) "
                             "with a warning instead of stopping; listed in dropped_devices")
    parser.add_argument("--params", action="append", default=[],
                        help="With --pdk: JSON file of design parameter values, e.g. result.json (repeatable, later files win)")
    parser.add_argument("--warmup-strategy", dest="warmup_strategy", default="",
                        choices=["", "corp", "contour", "spring", "spsa", "pso", "bstar"],
                        help="ILP warm-start strategy (default: use 101_placementOptimizer.py constant)")
    parser.add_argument("--warmup-n-runs", dest="warmup_n_runs", type=int, default=-1,
                        help="Number of parallel warmup runs (-1 → use 101_placementOptimizer.py constant)")
    parser.add_argument("--warmup-visualize", dest="warmup_visualize", action="store_true", default=False,
                        help="Save all warmup placements to JSON for viewer display")
    parser.add_argument("--save-cost-trace", dest="save_cost_trace", action="store_true", default=False,
                        help="Log cost-over-time for every run to WorkDir/traces/ (see the viewer's Analysis tool)")
    parser.add_argument("--placer-map", dest="placer_map", default="",
                        help='With --netlist: JSON file {subckt: {"topology", "optimizer", "params": {CONSTANT: value}}} '
                             "overriding the placer of single subckt rounds")
    parser.add_argument("--solver", default="auto", choices=["auto", "highs", "gurobi"],
                        help="ILP solver: auto = Gurobi with a full licence, else HiGHS (default: %(default)s)")
    parser.add_argument("--solver-preset", dest="solver_preset", default="",
                        choices=["", "fast", "balanced", "precise"],
                        help="ILP time limit / gap and warmup runs / time; explicit --warmup-* flags win "
                             "(default: 101_placementOptimizer.py constants = balanced)")
    parser.add_argument("--native", default="auto", choices=["auto", "off"],
                        help="auto: native (Rust) kernels when alda_native is installed; off: Python only "
                             "(sets ALDA_NATIVE=0, also for the warmup workers) (default: %(default)s)")
    args = parser.parse_args()
    if args.native == "off":
        os.environ["ALDA_NATIVE"] = "0"

    seed       = args.seed
    num_blocks = args.num_blocks
    version    = args.version

    # --- Stage 1: block generation ---
    if not args.netlist:
        args.netlist = str(_load_script("001_netlistGenerator.py").run(num_blocks, seed))
        args.random_sizes = True
    models = pdk_detect.models_in(args.netlist)
    pdk_name, _ = pdk_detect.detect(models, _PDK_ROOT, args.pdk)
    gen = _load_script("013_deviceGenerator.py")
    blocks_data: dict = gen.run(args.netlist, seed, pdk=pdk_name, params_paths=args.params,
                                 sym_mode=args.sym_mode, drop_unknown=args.drop_unknown,
                                 random_sizes=args.random_sizes)
    script_id_gen = "013"
    pdk_detect.check_blocks(blocks_data, models, args.drop_unknown)

    if SAVE_FILES:
        _save(blocks_data, script_id_gen, version)

    # --- Stage 1b: hierarchy rounds ---
    blocks_data = _load_script("021_hierarchyOrder.py").run(blocks_data)
    if SAVE_FILES:
        _save(blocks_data, "021", version)

    # --- Stage 2: Placement optimization ---
    opt = _load_script("101_placementOptimizer.py")

    # Override module constants so the optimizer uses the CLI-specified mode
    _configure_optimizer(opt, args)

    placement_data: dict = opt.run(blocks_data)

    if SAVE_FILES:
        _save(placement_data, "101", version)

    # --- Stage 3: Routing (requires MAGICAL Docker, magical_szaboga1_dev_wmi:latest) ---
    if args.route:
        router = _load_script("201_routingOptimizer.py")
        routing_data: dict = router.run(placement_data)
        if SAVE_FILES:
            _save(routing_data, "201", version)
