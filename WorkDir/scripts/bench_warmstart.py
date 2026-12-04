#!/usr/bin/env python3
"""
Warm-start bench for the ILP placer (plan: .claude/plans/ilp_warmstart_acceptance.md §5).

For every netlist × sym mode × MILP solver (HiGHS / Gurobi) × warmup it runs the real 101
pipeline (ILPTopology + ILPOptimizer, WarmupManager with N parallel runs, best one to the ILP),
then re-solves the same ILP with further solver seeds. Per ILP solve it records whether the
solver accepted the start, the incumbent timeline, final objective/bound/gap, warmup time and
netlist features. "nostart" runs the ILP without a MIP start (reference).

Input:  SPICE netlists in WorkDir/#Netlists (gpdk via 011, sky* via 012 with sky130).
Output: WorkDir/logs/bench_warmstart_<ts>.jsonl (one record per ILP solve), solver logs in
        WorkDir/logs/bench_warmstart_<ts>/, summary table in bench_warmstart_<ts>.summary.txt
        (and WorkDir/logs/bench_warmstart.log). Summary metrics vs nostart: time to best known
        × 1.01 / × 1.05 and the primal integral, both on the total clock (warmup + ILP).

CLI (repo root; must run outside the Claude sandbox — WarmupManager uses a process pool):
    .venv/bin/python WorkDir/scripts/bench_warmstart.py \
        [--netlists a11,m01] [--modes balanced] [--warmups spsa,nostart] \
        [--tl 20] [--nruns 7] [--grb-seeds 3] [--solvers gurobi,highs]
    .venv/bin/python WorkDir/scripts/bench_warmstart.py --summarize WorkDir/logs/bench_warmstart_<ts>.jsonl
"""

# =============================================================================
# 1. IMPORTS
# =============================================================================
import argparse
import importlib.util
import json
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "lib"))
import ilp_optimizer                         # noqa: E402  (patched below)
import milp                                  # noqa: E402  (patched below)
from cost_evaluator import objective_terms  # noqa: E402
from placement_rules import check_legal, mirror_anchors  # noqa: E402
import warmup_manager                        # noqa: E402  (patched below)
from log_setup import get_logger             # noqa: E402

# =============================================================================
# 2. CONSTANTS
# =============================================================================
DEBUG = False

SCRIPTS_DIR  = Path(__file__).parent
NETLIST_DIR  = SCRIPTS_DIR.parent / "#Netlists"
LOG_DIR      = SCRIPTS_DIR.parent / "logs"
NETLIST_SEED = 1             # seed passed to 011/012 (sizes come from the netlist)
SKY_PDK      = "sky130"

DEFAULT_NETLISTS = "a11,a30,m01,a33,sky01,a34,sky03"
DEFAULT_MODES    = "matched,balanced,mirrored"
DEFAULT_WARMUPS  = "corp,spsa,bstar,contour,spring,pso,nostart"
DEFAULT_TL       = 20.0      # solver time limit per solve (s)
DEFAULT_NRUNS    = 7         # parallel warmup runs per type
DEFAULT_SEEDS    = 3         # solver seed values per combination
DEFAULT_SOLVERS  = "gurobi,highs"

TARGET_TOLS  = (0.01, 0.05)  # "reached target" = incumbent within 1 % / 5 % of best known

# =============================================================================
# 3. LOGGING
# =============================================================================
logger = get_logger(__name__, DEBUG)

# =============================================================================
# 4. ALGORITHM
# =============================================================================

# Per-solve context read by _bench_solve (set before every ILP solve).
_CTX: dict = {}


def _load_script(filename: str):
    spec = importlib.util.spec_from_file_location("bench_" + filename[:3], SCRIPTS_DIR / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _bench_solve(self, backend, *a, **k):
    """milp.Model.solve with the bench seed, optionally without the MIP start, recording
    every incumbent (time, objective, None — the callback has no bound on HiGHS)."""
    if _CTX["nostart"]:
        self.start.clear()
    k["seed"] = _CTX["seed"]
    k["gurobi"] = dict(k.get("gurobi") or {}, LogToConsole=0)
    incumbents: list = []
    user_cb = k.get("on_solution")
    t0 = time.perf_counter()

    def _cb(obj, values):
        incumbents.append((round(time.perf_counter() - t0, 4), obj, None))
        if user_cb is not None:
            user_cb(obj, values)

    k["on_solution"] = _cb
    res = _ORIG_MILP_SOLVE(self, backend, *a, **k)
    ok = res.objective is not None
    _CTX["solve"] = {
        "status":      res.status,
        "obj":         res.objective,
        "bound":       res.bound if ok else None,
        "gap":         (abs(res.objective - res.bound) / max(abs(res.objective), 1e-10)) if ok else None,
        "grb_runtime": round(time.perf_counter() - t0, 4),
        "incumbents":  incumbents,
    }
    return res


def _parse_start(log_path: Path, solver: str) -> tuple[str, float | None, str]:
    """Solver log → (start result, start objective, first violated-constraint line; Gurobi only)."""
    lines = log_path.read_text(errors="replace").splitlines() if log_path.exists() else []
    result, obj, why = "none", None, ""
    if solver == "highs":
        # The start is checked by an LP over the given integers before the MIP run.
        in_start = False
        for ln in lines:
            if "solving LP for user-supplied values of discrete variables" in ln:
                in_start = True
            elif in_start and ln.startswith("Model status"):
                result = "accepted" if ln.split(":")[1].strip() == "Optimal" else "rejected"
            elif in_start and ln.startswith("Objective value"):
                obj = float(ln.split(":")[1]) if result == "accepted" else None
                break
        return result, obj, why
    for ln in lines:
        if "Loaded user MIP start with objective" in ln:
            result, obj = "accepted", float(ln.rsplit(" ", 1)[1])
        elif "did not produce a new incumbent" in ln and result != "accepted":
            result = "rejected"
        elif "User MIP start violates constraint" in ln and not why:
            why = ln.strip()
    return result, obj, why


def _features(bids, blocks, nets, sym_groups) -> dict:
    return {
        "n_blocks":  len(bids),
        "n_multi":   sum(1 for b in bids if len(blocks[b].get("variants", [])) > 1),
        "n_nets":    len(nets),
        "n_groups":  len(sym_groups),
        "n_pairs":   sum(len(g.get("pairs", [])) for g in sym_groups),
        "n_self":    sum(len(g.get("self_symmetric", [])) for g in sym_groups),
    }


def _solve(args: tuple, kwargs: dict, params, seed: int, nostart: bool,
           log_path: Path) -> tuple:
    """One ILP solve with `_solve_mip`'s inputs; returns (its result, record part)."""
    params.log_file = str(log_path)
    a = list(args)
    a[9] = params
    _CTX.update(seed=seed, nostart=nostart)
    t0 = time.perf_counter()
    result = _ORIG_SOLVE(*a, **kwargs)
    rec = dict(_CTX["solve"], ilp_wall=round(time.perf_counter() - t0, 3), grb_seed=seed,
               solver=params.backend)
    rec["start_result"], rec["start_obj"], rec["start_why"] = (
        ("off", None, "") if nostart else _parse_start(log_path, params.backend))
    return result, rec


_ORIG_SOLVE      = ilp_optimizer._solve_mip
_ORIG_WARMUP_RUN = warmup_manager.WarmupManager.run
_ORIG_MILP_SOLVE = milp.Model.solve


def run(netlists: list[str], modes: list[str], warmups: list[str], tl: float, nruns: int,
        grb_seeds: int, solvers: list[str]) -> tuple[list[dict], Path]:
    """Run the bench; returns all per-solve records (also streamed to the JSONL file) and the
    JSONL path."""
    m013 = _load_script("013_deviceGenerator.py")
    m101 = _load_script("101_placementOptimizer.py")
    m101.TOPOLOGY, m101.OPTIMIZER, m101.RUN_MODE = "ILPTopology", "ILPOptimizer", ""
    m101.SAVE_COST_TRACE = False
    m101.WARMUP_VISUALIZE = False
    m101.WARMUP_EXHAUSTIVE_ILP = False

    ts = time.strftime("%Y%m%d_%H%M%S")
    out_path = LOG_DIR / f"bench_warmstart_{ts}.jsonl"
    grb_dir = LOG_DIR / f"bench_warmstart_{ts}"
    grb_dir.mkdir(parents=True, exist_ok=True)
    milp.Model.solve = _bench_solve
    timing: dict = {}

    def timed_warmup(self, *a, **k):
        t0 = time.perf_counter()
        try:
            return _ORIG_WARMUP_RUN(self, *a, **k)
        finally:
            timing["warmup"] = time.perf_counter() - t0

    warmup_manager.WarmupManager.run = timed_warmup
    records: list[dict] = []
    with open(out_path, "w", encoding="utf-8") as out:
        for net in netlists:
            path = next(NETLIST_DIR.glob(net + "_*.sp"))
            sky = net.startswith("sky")
            for mode in modes:
                data = m013.run(str(path), NETLIST_SEED, SKY_PDK if sky else "gpdk090", (), mode)
                for solver, wu in ((sv, w) for sv in solvers for w in warmups):
                    nostart = wu == "nostart"
                    m101.WARMUP_N_RUNS = 0 if nostart else nruns
                    m101.WARMUP_STRATEGY = "corp" if nostart else wu
                    m101.ILP_SOLVER_PARAMS = ilp_optimizer.SolverParams(
                        backend=solver, verbose=False, debug=False, time_limit=tl)
                    timing.clear()
                    cap: dict = {}

                    # The pipeline's own ILP solve is seed 0; its inputs are kept for the
                    # further seeds below.
                    def capture_and_solve(*a, _net=net, _mode=mode, _wu=wu, _ns=nostart, _sv=solver, **k):
                        result, rec = _solve(a, k, a[9], 0, _ns,
                                             grb_dir / f"{_net}_{_mode}_{_sv}_{_wu}_s0.log")
                        cap["args"], cap["kwargs"], cap["rec"] = a, k, rec
                        return result

                    ilp_optimizer._solve_mip = capture_and_solve
                    try:
                        m101.optimize(json.loads(json.dumps(data)))
                    except Exception as exc:
                        logger.warning("%s %s %s %s: optimize failed: %s", net, mode, solver, wu, exc)
                    finally:
                        ilp_optimizer._solve_mip = _ORIG_SOLVE
                    if "rec" not in cap:
                        logger.warning("%s %s %s %s: no ILP solve captured", net, mode, solver, wu)
                        continue

                    a, k = cap["args"], cap["kwargs"]
                    bids, blocks, nets_, sym_groups = a[0], a[1], a[2], a[3]
                    vmap = k.get("variant_map") or {}
                    start_viol: dict[str, int] = {}
                    if a[8] is not None:
                        rails = objective_terms(nets_, set(bids), k["use_power_rails"]).n_rail_pins > 0
                        anchors = mirror_anchors({b: blocks[b] for b in bids}, sym_groups, rails)
                        for v in check_legal(a[8], {b: vmap.get(b, 0) for b in bids},
                                             {b: blocks[b] for b in bids}, sym_groups, anchors):
                            start_viol[v[:2]] = start_viol.get(v[:2], 0) + 1
                    base = {
                        "net": net, "pdk": SKY_PDK if sky else "gpdk090", "mode": mode,
                        "warmup": wu, "tl": tl, "nruns": 0 if nostart else nruns,
                        "t_warmup": round(timing.get("warmup", 0.0), 3),
                        "n_var_nonzero": sum(1 for b in bids if vmap.get(b, 0) != 0),
                        **_features(bids, blocks, nets_, sym_groups),
                        "start_viol": start_viol,
                    }
                    solves = [cap["rec"]]
                    for seed in range(1, grb_seeds):
                        params = ilp_optimizer.SolverParams(backend=solver, verbose=False,
                                                            debug=False, time_limit=tl)
                        solves.append(_solve(a, dict(k, observer=None, evaluator=None), params,
                                             seed, nostart,
                                             grb_dir / f"{net}_{mode}_{solver}_{wu}_s{seed}.log")[1])
                    for rec in solves:
                        full = dict(base, **rec)
                        records.append(full)
                        out.write(json.dumps(full) + "\n")
                        out.flush()
                    logger.info("%s %s %s %s: start=%s obj=%s t_warmup=%.2f", net, mode, solver, wu,
                                solves[0]["start_result"], solves[0]["obj"], base["t_warmup"])
    milp.Model.solve = _ORIG_MILP_SOLVE
    warmup_manager.WarmupManager.run = _ORIG_WARMUP_RUN
    logger.info("Records written → %s", out_path)
    return records, out_path


def _t_target(rec: dict, target: float) -> float | None:
    """Total time (warmup + ILP) until the first incumbent ≤ target; None if never."""
    for t, obj, _ in rec["incumbents"]:
        if obj <= target:
            return rec["t_warmup"] + t
    return None


def _primal_gap(obj: float | None, best: float) -> float:
    """Primal gap (Berthold 2013): 1 without a solution, else |obj − best| / max(|obj|, |best|)."""
    if obj is None:
        return 1.0
    return abs(obj - best) / max(abs(obj), abs(best), 1e-12)


def _primal_integral(rec: dict, best: float, horizon: float, t_warmup: float) -> float:
    """∫ primal gap dt over [0, horizon]: gap 1 for `t_warmup`, then the ILP's incumbents;
    after the ILP stops, its final incumbent holds. Lower is better (s)."""
    t_prev, gap, total = 0.0, 1.0, 0.0
    obj_min = None
    for t, obj, _ in rec["incumbents"]:
        t_abs = min(t_warmup + t, horizon)
        total += gap * (t_abs - t_prev)
        obj_min = obj if obj_min is None else min(obj_min, obj)
        t_prev, gap = t_abs, _primal_gap(obj_min, best)
    return total + gap * (horizon - t_prev)


def summarize(records: list[dict]) -> str:
    """
    Table per size class × solver × warmup × mode (big = more than ILP_LARGE_N_WARN blocks):
    accepted starts / combinations; median time saved vs nostart (same netlist, mode, solver,
    seed) to reach best known × (1 + tol) for each tol in TARGET_TOLS, warmup time included,
    not reached = horizon; median primal-integral difference vs nostart (s, negative =
    better) on the total clock (dPI) and on the ILP clock alone (dPI_ilp: what the start
    does for the ILP, ignoring the warmup's cost); median final objective / best known.
    """
    best: dict = {}
    horizon: dict = {}
    for r in records:
        key = (r["net"], r["mode"])
        if r["obj"] is not None:
            best[key] = min(best.get(key, float("inf")), r["obj"])
        horizon[key] = max(horizon.get(key, 0.0), r["t_warmup"] + r["tl"])

    def metrics(r: dict) -> dict:
        key = (r["net"], r["mode"])
        out = {"pi":     _primal_integral(r, best[key], horizon[key], r["t_warmup"]),
               "pi_ilp": _primal_integral(r, best[key], r["tl"], 0.0)}
        for tol in TARGET_TOLS:
            t = _t_target(r, best[key] * (1 + tol))
            out[tol] = t if t is not None else horizon[key]
        return out

    met = [metrics(r) for r in records]
    solver = lambda r: r.get("solver", "gurobi")    # records before 2026-12-04: Gurobi only
    ref = {(r["net"], r["mode"], solver(r), r["grb_seed"]): m
           for r, m in zip(records, met) if r["warmup"] == "nostart"}
    size = lambda r: "big" if r["n_blocks"] > ilp_optimizer.ILP_LARGE_N_WARN else "small"
    med = lambda v: statistics.median(v) if v else float("nan")
    head = (f"{'size':5s} {'solver':6s} {'warmup':8s} {'mode':9s} {'accepted':>8s} "
            + " ".join(f"{'saved@' + str(int(t * 100)) + '%':>9s}" for t in TARGET_TOLS)
            + f" {'dPI_s':>7s} {'dPI_ilp':>7s} {'final/best':>10s}")
    lines = [head]
    for sz in ("small", "big"):
        for sv in sorted({solver(r) for r in records}):
            for wu in sorted({r["warmup"] for r in records}):
                for mode in sorted({r["mode"] for r in records}):
                    rows = [(r, m) for r, m in zip(records, met)
                            if size(r) == sz and solver(r) == sv and r["warmup"] == wu and r["mode"] == mode]
                    if not rows:
                        continue
                    first = [r for r, _ in rows if r["grb_seed"] == 0]
                    acc = sum(1 for r in first if r["start_result"] == "accepted")
                    key = lambda r: (r["net"], r["mode"], solver(r), r["grb_seed"])
                    paired = [(m, ref[key(r)]) for r, m in rows if key(r) in ref]
                    saved = [med([m0[t] - m[t] for m, m0 in paired]) for t in TARGET_TOLS]
                    dpi = med([m["pi"] - m0["pi"] for m, m0 in paired])
                    dpi_ilp = med([m["pi_ilp"] - m0["pi_ilp"] for m, m0 in paired])
                    ratio = med([r["obj"] / best[(r["net"], r["mode"])] for r, _ in rows
                                 if r["obj"] is not None])
                    lines.append(f"{sz:5s} {sv:6s} {wu:8s} {mode:9s} {acc:3d}/{len(first):<4d} "
                                 + " ".join(f"{s:9.2f}" for s in saved)
                                 + f" {dpi:7.2f} {dpi_ilp:7.2f} {ratio:10.3f}")
    return "\n".join(lines)


# =============================================================================
# 5. ENTRY POINT
# =============================================================================

def main_standalone() -> None:
    ap = argparse.ArgumentParser(description="ILP warm-start bench")
    ap.add_argument("--netlists", default=DEFAULT_NETLISTS)
    ap.add_argument("--modes", default=DEFAULT_MODES)
    ap.add_argument("--warmups", default=DEFAULT_WARMUPS)
    ap.add_argument("--tl", type=float, default=DEFAULT_TL)
    ap.add_argument("--nruns", type=int, default=DEFAULT_NRUNS)
    ap.add_argument("--grb-seeds", type=int, default=DEFAULT_SEEDS, dest="grb_seeds",
                    help="solver seed values per combination")
    ap.add_argument("--solvers", default=DEFAULT_SOLVERS, help="comma list of highs, gurobi")
    ap.add_argument("--summarize", metavar="JSONL",
                    help="only summarize an existing bench_warmstart_<ts>.jsonl")
    args = ap.parse_args()
    if args.summarize:
        out_path = Path(args.summarize)
        with open(out_path, encoding="utf-8") as f:
            records = [json.loads(line) for line in f if line.strip()]
    else:
        for net in args.netlists.split(","):
            if not any(NETLIST_DIR.glob(net + "_*.sp")):
                raise KeyError(f"main: no netlist '{net}_*.sp' in {NETLIST_DIR}")
        solvers = args.solvers.split(",")
        for sv in solvers:
            if sv not in ("highs", "gurobi"):
                raise KeyError(f"main: unknown solver '{sv}' (use highs, gurobi)")
        records, out_path = run(args.netlists.split(","), args.modes.split(","),
                                args.warmups.split(","), args.tl, args.nruns, args.grb_seeds, solvers)
    table = summarize(records)
    out_path.with_suffix(".summary.txt").write_text(table + "\n", encoding="utf-8")
    logger.info("Summary → %s\n%s", out_path.with_suffix(".summary.txt"), table)


if __name__ == "__main__":
    main_standalone()
