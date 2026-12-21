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
    python main.py --job job.json --log run.jsonl           # settings from a job file, events (lib/run_log.py)
    python main.py --netlist x.sp --gds                     # + GDS with properties (WorkDir/pdk/export_gds.py)
    python main.py --weights '{"area": 1, "wl": 2, "ar": 0.5}'  # cost weights (job file: "weights": {...})
    python main.py --weights '{area=1,wl=2}'                     # the same, short form
    python main.py --netlist x.sp --top-runs '[{},{wl=10},{comp_core={ar=0.2}}]'  # 3 TOP runs (README)
    python main.py --netlist x.sp --top amp --stop-after generate   # parse + devices only (013 JSON)
    python main.py --describe-options                       # the job keys as JSON on stdout (engine_contract.md)

--job: JSON object whose keys are the option names below (e.g. "netlist", "solver_preset",
"output_dir"); a flag given on the command line wins over the job file.
--log FILE: JSON-line events on stderr and in FILE; --log alone: on stderr only.
"""

import argparse
import importlib.util
import json
import os
import platform
import subprocess
import sys
import time
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "lib"))
import milp
import pdk_detect
import run_log
import top_runs
from cost_evaluator import CostWeights
from log_setup import get_logger

# =============================================================================
# CONFIGURATION  (edit here — CLI args override these when provided)
# =============================================================================
DEBUG      = False
SEED       =  42    # random seed passed to every script
NUM_BLOCKS = 15    # number of devices of the random netlist (runs without --netlist)

SAVE_FILES = True  # False → run without writing any files to disk
VERSION    = "v01" # json structure version tag (see testFiles_naming.md)

_OUTPUT_DIR = Path(__file__).parent.parent / "json_files"
_EXPORT_GDS = Path(__file__).parent.parent / "pdk" / "export_gds.py"

DESCRIBE_SCHEMA = 1   # --describe-options format; +1 when a field changes meaning
_PATH_KEYS      = {"netlist", "params", "placer_map", "output_dir", "gds"}   # options that take a file/folder
_NOT_JOB_KEYS   = {"help", "job", "log", "describe_options"}

logger = get_logger(__name__, DEBUG)

# =============================================================================
# HELPERS
# =============================================================================

def _load_script(filename: str, path: Path | None = None):
    """Import a same-directory script by filename (names may start with digits), or the file at path."""
    path = path or Path(__file__).parent / filename
    spec = importlib.util.spec_from_file_location(filename, path)
    mod  = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _save(data: dict, script_id: str, version: str, out_dir: Path, suffix: str = "") -> Path:
    """Save data to out_dir using the project naming convention (suffix: the --top-runs run)."""
    n  = data["generation_params"]["num_of_blocks"]
    s  = data["generation_params"]["seed"]
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"s{s}_n{n}_py{script_id}_{version}{suffix}.json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    if run_log.active():
        run_log.event("saved", path=str(out.resolve()))
    else:
        print(f"Saved: {out}", file=sys.stderr)
    return out


def _apply_job(parser: argparse.ArgumentParser, path: str) -> None:
    """Job file values become the parser defaults, so command-line flags still win."""
    job = json.loads(Path(path).read_text(encoding="utf-8"))
    unknown = sorted(set(job) - ({a.dest for a in parser._actions} - {"describe_options"}) - {"help", "job"})
    if unknown:
        parser.error(f"--job {path}: unknown key(s) {', '.join(unknown)}")
    parser.set_defaults(**job)


def _git(*cmd: str) -> str:
    try:
        out = subprocess.run(["git", "-C", str(Path(__file__).parent), *cmd],
                             capture_output=True, text=True, timeout=5).stdout.strip()
    except OSError:
        out = ""
    return out or "unknown"


def _engine_commit() -> str:
    return _git("rev-parse", "--short", "HEAD")


def _engine_version() -> str:
    return _git("describe", "--tags")


def _run_start(args, opt, pdk_name: str) -> None:
    """Header event: what this run reads and with which settings, before any stage runs."""
    netlist = Path(args.netlist).resolve()
    p = opt.ILP_SOLVER_PARAMS
    run_log.event(
        "run_start", netlist=str(netlist), netlist_bytes=netlist.stat().st_size, pdk=pdk_name,
        output_dir=str(Path(args.output_dir).resolve()), log_file=os.environ.get(run_log.ENV_FILE),
        engine_commit=_engine_commit(), python=platform.python_version(), settings=vars(args),
        placer={"run_mode": opt.RUN_MODE, "topology": opt.TOPOLOGY, "optimizer": opt.OPTIMIZER,
                "solver": milp.resolve_backend(p.backend), "ilp_time_limit_s": p.time_limit,
                "ilp_mip_gap": p.mip_gap, "warmup_strategy": opt.WARMUP_STRATEGY,
                "warmup_n_runs": opt.WARMUP_N_RUNS, "native": opt.native.module() is not None,
                "weights": opt.WEIGHTS},
    )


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
        opt.WARMUP_N_RUNS_FIXED = True
    if args.warmup_visualize:
        opt.WARMUP_VISUALIZE = True
    if args.save_cost_trace:
        opt.SAVE_COST_TRACE = True
    if args.weights:
        opt.WEIGHTS = CostWeights.from_dict({**opt.WEIGHTS, **args.weights}).to_dict()
    if args.placer_map:
        opt.PLACER_MAP = (args.placer_map if isinstance(args.placer_map, dict)       # inline in a job file
                          else json.loads(Path(args.placer_map).read_text(encoding="utf-8")))
        opt.check_placer_map()


def _json_object(text: str) -> dict:
    """--weights: one {…} group, JSON or key=value (top_runs.parse_group)."""
    try:
        return top_runs.parse_group(text)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc))


def _run_suffix(i: int, run: dict) -> str:
    """File name part of run i of several: '_r03_target_ar2_wl10', subckt keys as 'comp_core.ar0.2'."""
    tag = "_".join(("" if s == top_runs.TOP else f"{s}.") + k + (f"{v:g}" if isinstance(v, float) else str(v))
                   for s, kv in run.items() for k, v in kv.items())
    return f"_r{i:02d}_{tag or 'nominal'}"


def _gds_tag(run_id: str) -> str:
    """File name part of one exhaustive run: 'BStarTopology+SimulatedAnnealingOptimizer' →
    'BStar-SimulatedAnnealing', 'ILPTopology+ILPOptimizer::spsa' → 'ILP-ILP_spsa'."""
    return run_id.replace("Topology", "").replace("Optimizer", "").replace("::", "_").replace("+", "-")


def _top_runs(args, opt) -> list[dict]:
    """--top-runs text, JSON text or JSON file path; job key "top_runs": the same or structured JSON
    → the runs, validated against the netlist's subckts before any stage runs; runs that are the
    same in every round after resolving all settings layers run once (101 run_key)."""
    value = args.top_runs
    if not isinstance(value, str):
        value = json.dumps(value)
    elif not value.lstrip().startswith(("[", "{")):
        value = Path(value).read_text(encoding="utf-8")
    names = pdk_detect.subckts_in(args.netlist)
    top = args.top or (names[-1] if names else "")
    subckts = [n for n in names if n != top]
    runs, seen = [], {}
    for run in top_runs.expand(top_runs.parse(value), subckts):
        key = opt.run_key(run, top if subckts else "", subckts)   # flat: 101 skips --placer-map
        if key in seen:
            logger.info("Top runs: %s is the same run as %s — run once", top_runs.label(run), top_runs.label(seen[key]))
            continue
        seen[key] = run
        runs.append(run)
    logger.info("Top runs: %d run(s)", len(runs))
    for i, run in enumerate(runs, 1):
        logger.info("  r%02d  %s", i, top_runs.label(run))
    return runs

# =============================================================================
# PIPELINE
# =============================================================================

def _run(args) -> None:
    t0 = time.perf_counter()
    out_dir = Path(args.output_dir)
    opt = _load_script("101_placementOptimizer.py")
    # Override module constants so the optimizer uses the CLI-specified mode
    _configure_optimizer(opt, args)

    # --- Stage 1: block generation ---
    if not args.netlist:
        args.netlist = str(_load_script("001_netlistGenerator.py").run(args.num_blocks, args.seed))
        args.random_sizes = True
    runs = _top_runs(args, opt) if args.top_runs else None
    models = pdk_detect.models_in(args.netlist)
    pdk_name, _ = pdk_detect.detect(models, args.pdk)
    if run_log.active():
        _run_start(args, opt, pdk_name)
    with run_log.stage("generate", pdk=pdk_name) as done:
        gen = _load_script("013_deviceGenerator.py")
        blocks_data: dict = gen.run(args.netlist, args.seed, pdk=pdk_name, params_paths=args.params,
                                     sym_mode=args.sym_mode, drop_unknown=args.drop_unknown,
                                     random_sizes=args.random_sizes, top=args.top, finger_split=args.finger_split)
        pdk_detect.check_blocks(blocks_data, models, args.drop_unknown)
        done.update(blocks=len(blocks_data["blocks"]), dropped=len(blocks_data.get("dropped_devices", [])),
                    subckts=pdk_detect.subckts_in(args.netlist), top=blocks_data["instances"][""],
                    models=sorted(models))
    saved = _save(blocks_data, "013", args.version, out_dir) if SAVE_FILES else None
    if args.stop_after == "generate":
        run_log.event("result", path=str(saved.resolve()) if saved else None, gds=None, cost=None,
                      elapsed_s=round(time.perf_counter() - t0, 3))
        return

    # --- Stage 1b: hierarchy rounds ---
    with run_log.stage("hierarchy") as done:
        blocks_data = _load_script("021_hierarchyOrder.py").run(blocks_data)
        done["rounds"] = len(blocks_data.get("hierarchy", {}).get("rounds", []))
    if SAVE_FILES:
        _save(blocks_data, "021", args.version, out_dir)

    # --- Stage 2: Placement optimization (one result per --top-runs run) ---
    with run_log.stage("place") as done:
        results: list = opt.run(blocks_data, runs) if runs else [opt.run(blocks_data)]
        done["cost"] = opt.final_cost(results[0]["placement"])
        if runs:
            done["costs"] = [opt.final_cost(r["placement"]) for r in results]

    entries = []
    for i, placement_data in enumerate(results, 1):
        suffix = _run_suffix(i, runs[i - 1]) if len(results) > 1 else ""
        out = _save(placement_data, "101", args.version, out_dir, suffix) if SAVE_FILES else None
        gds, placed = None, []
        if args.gds is not None:
            g = placement_data["generation_params"]
            gds = Path(args.gds or out_dir / f"s{g['seed']}_n{g['num_of_blocks']}_py101_{args.version}.gds")
            gds = gds.with_stem(gds.stem + suffix).resolve()
            gds.parent.mkdir(parents=True, exist_ok=True)
            export = _load_script("export_gds.py", _EXPORT_GDS).export_data
            p = placement_data["placement"]
            if "runs" not in p:
                with run_log.stage("gds", path=str(gds)):
                    export(placement_data, gds, netlist=args.netlist)
            # exhaustive: one GDS per placed run (plan top_setups D5); the best keeps the plain name
            for r in p.get("runs", []):
                if not r["is_best"] and (r["status"] != "success" or not r.get("placed_blocks")):
                    continue
                path = gds if r["is_best"] else gds.with_stem(f"{gds.stem}_{_gds_tag(r['run_id'])}")
                with run_log.stage("gds", path=str(path), run_id=r["run_id"]):
                    export(placement_data, path, netlist=args.netlist, run_id=r["run_id"])
                placed.append({"run_id": r["run_id"], "gds": str(path), "cost": r["final_cost"], "is_best": r["is_best"]})
        top_run = placement_data["placement"].get("top_run", {})
        entries.append({"label": top_run.get("label", "nominal"), "setup": top_run.get("setup", {}),
                        "path": str(out.resolve()) if out else None, "gds": str(gds) if gds else None,
                        "cost": opt.final_cost(placement_data["placement"]), **({"placed": placed} if placed else {})})

    # --- Stage 3: Routing (stage 201) is not available in this version ---
    if args.route:
        logger.warning("--route: the routing stage 201 is not available in this version; skipped")

    run_log.event("result", path=entries[0]["path"], gds=entries[0]["gds"], cost=entries[0]["cost"], runs=entries,
                  elapsed_s=round(time.perf_counter() - t0, 3))


# =============================================================================
# CLI
# =============================================================================

def build_parser() -> argparse.ArgumentParser:
    """The CLI options; each dest is also a --job key."""
    parser = argparse.ArgumentParser(description="ALDA placement optimizer hub")
    parser.add_argument("--seed",       type=int, default=SEED,       help="Random seed (default: %(default)s)")
    parser.add_argument("--num-blocks", type=int, default=NUM_BLOCKS, help="Devices of the random sky130A netlist (001), ignored when --netlist is given (default: %(default)s)")
    parser.add_argument("--netlist",    default="",  help="Path to a SPICE .sp netlist; activates netlist-driven block generation (013)")
    parser.add_argument("--run-mode",   default="exhaustive",         choices=["random", "exhaustive", "user"],
                        help="Solver selection mode (default: %(default)s)")
    parser.add_argument("--topology",   default="",  choices=["", *top_runs.PARAMS["topology"].choices],
                        help="Topology class name (required when --run-mode user)")
    parser.add_argument("--optimizer",  default="",  choices=["", *top_runs.PARAMS["optimizer"].choices],
                        help="Optimizer class name (required when --run-mode user)")
    parser.add_argument("--version",    default=VERSION, help="Output version tag (default: %(default)s)")
    parser.add_argument("--route", action="store_true", default=False,
                        help="Routing stage 201: not available in this version, only logs a warning")
    parser.add_argument("--sym-mode", dest="sym_mode", default="balanced",
                        choices=["matched", "balanced", "mirrored"],
                        help="Symmetry constraint aggressiveness for netlist-driven runs (default: %(default)s)")
    parser.add_argument("--random-sizes", dest="random_sizes", action="store_true", default=False,
                        help="With --netlist: random device sizes, equal within a group, instead of the netlist's (inside the PDK's device ranges; "
                             "always on without --netlist)")
    parser.add_argument("--finger-split", dest="finger_split", default="off", choices=["off", "nfm"],
                        help="With --netlist: nfm = MOS layout variants per nf x M split at the netlist's nf*m and "
                             "finger width; may change the circuit's parameters (not yet on the pCell-model PDKs: OPEN-069; default: %(default)s)")
    parser.add_argument("--top", default="",
                        help="With --netlist: name of the top .subckt (default: the last one in the file)")
    parser.add_argument("--stop-after", dest="stop_after", default="", choices=["", "generate"],
                        help="generate: stop after the device generation (013 JSON; the result event names it, "
                             "cost null) — parse report, PDK and devices without placing (default: full run)")
    parser.add_argument("--pdk", default="",
                        help="With --netlist: PDK of the pCell model (sky130A, gf180mcuD); "
                             "default: picked from the netlist's device models")
    parser.add_argument("--gds", nargs="?", const="", default=None,
                        help="Write the placement as GDS (.oas: OASIS) with instance "
                             "properties, net labels, airwires and the placement as meta info; without a file: "
                             "<output-dir>/s<seed>_n<N>_py101_<version>.gds (job file: \"gds\": \"\" or a path); "
                             "exhaustive mode: one file per placed run, the best under this name, the others _<run>")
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
                        help='With --netlist: JSON file (in a job file also the object itself) {subckt: '
                             '{"topology", "optimizer", "params": {CONSTANT: value}, '
                             '"weights": {...}}} overriding single subckt rounds; every key optional, the rest '
                             "comes from the global settings; a target_ar there replaces the 0.5/1/2 sweep")
    parser.add_argument("--weights", type=_json_object, default=None,
                        help='Cost weights as a JSON object, e.g. \'{"area": 1, "wl": 1, "ar": 0.5, "target_ar": 2}\', '
                             "or as '{area=1,wl=1,ar=0.5,target_ar=2}'; "
                             "missing keys keep the 101_placementOptimizer.py WEIGHTS. target_ar = width/height "
                             "of the TOP placement (2 = wide, 0.5 = tall); ar_tol ≥ 1 = no AR penalty within "
                             "[target_ar/ar_tol, target_ar·ar_tol]")
    parser.add_argument("--top-runs", dest="top_runs", default=None,
                        help="Several TOP placements on one netlist, e.g. '[{wl=10},{target_ar=[0.5:0.5:2]}]' "
                             "(single quotes), a JSON text or a JSON file; {} = one run, [] = the list of runs, a list "
                             "value = one run per value. Plain keys change the TOP round only; a subckt changes only "
                             "when named: '{comp_core={ar=0.2}}' (job file: \"top_runs\": text or JSON)")
    parser.add_argument("--solver", default="auto", choices=["auto", "highs", "gurobi"],
                        help="ILP solver: auto = Gurobi with a full licence, else HiGHS (default: %(default)s)")
    parser.add_argument("--solver-preset", dest="solver_preset", default="",
                        choices=["", "fast", "balanced", "precise"],
                        help="ILP time limit / gap and warmup runs / time; explicit --warmup-* flags win "
                             "(default: 101_placementOptimizer.py constants = balanced)")
    parser.add_argument("--native", default="auto", choices=["auto", "off"],
                        help="auto: native (Rust) kernels when alda_native is installed; off: Python only "
                             "(sets ALDA_NATIVE=0, also for the warmup workers) (default: %(default)s)")
    parser.add_argument("--output-dir", dest="output_dir", default=str(_OUTPUT_DIR),
                        help="Folder of the 013 / 021 / 101 JSON files (default: WorkDir/json_files)")
    parser.add_argument("--job", default="",
                        help="JSON file of option values (keys = option names, e.g. solver_preset); "
                             "command-line flags win")
    parser.add_argument("--log", nargs="?", const="", default=None,
                        help="Run events as JSON lines on stderr and in this file; without a file: "
                             "stderr only (lib/run_log.py)")
    parser.add_argument("--describe-options", dest="describe_options", action="store_true", default=False,
                        help="Print the job keys (options) as one JSON object on stdout and exit; "
                             "every other flag is ignored (docs/engine_contract.md)")
    return parser


def _describe_options(parser: argparse.ArgumentParser) -> dict:
    """The parser's options as job keys (docs/engine_contract.md §1, Option list)."""
    fmt = parser._get_formatter()
    options = []
    for a in parser._actions:
        if a.dest in _NOT_JOB_KEYS:
            continue
        if isinstance(a, (argparse._StoreTrueAction, argparse._StoreFalseAction)):
            kind = "bool"
        elif a.choices:
            kind = "choice"
        elif a.type is _json_object:
            kind = "json"
        elif a.dest in _PATH_KEYS:
            kind = "path"
        else:
            kind = {int: "int", float: "float"}.get(a.type, "str")
        opt = {"key": a.dest, "flag": max(a.option_strings, key=len), "kind": kind, "default": a.default,
               **({"choices": list(a.choices)} if a.choices else {}),
               "list": isinstance(a, argparse._AppendAction)}
        if a.nargs == "?":
            opt.update(optional_value=True, const=a.const)
        opt["help"] = fmt._expand_help(a)
        options.append(opt)
    run_options = []
    for key, p in top_runs.PARAMS.items():
        bounds = {"choices": list(p.choices)} if p.kind == "name" else {"low": p.low, "low_open": p.low_open}
        run_options.append({"key": key, "kind": "choice" if p.kind == "name" else p.kind, "default": p.default,
                            **bounds, "label": p.label, "unit": p.unit, "help": p.help})
    return {"schema": DESCRIBE_SCHEMA, "program": "main.py", "engine_version": _engine_version(),
            "engine_commit": _engine_commit(), "options": options, "run_options": run_options}


if __name__ == "__main__":
    # Windows pipes default to the code page (cp1252), which fails on "→" in the help texts.
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    parser = build_parser()
    if "--describe-options" in sys.argv[1:]:   # before --job and logging: no files, other flags ignored
        sys.stdout.write(json.dumps(_describe_options(parser), ensure_ascii=False) + "\n")
        sys.exit(0)
    args = parser.parse_args()
    if args.job:
        _apply_job(parser, args.job)
        args = parser.parse_args()
    if args.native == "off":
        os.environ["ALDA_NATIVE"] = "0"
    run_log.protect_stdout()
    run_log.setup(args.log)
    try:
        _run(args)
    except Exception as exc:
        if not run_log.active():
            raise
        run_log.event("error", msg=f"{type(exc).__name__}: {exc}", traceback=traceback.format_exc())
        sys.exit(1)
