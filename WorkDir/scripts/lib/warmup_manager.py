"""
WarmupManager — pluggable multi-run warm-start system for ILP placement.

A WarmupStrategy runs N times in parallel (ProcessPoolExecutor, one core each)
with child seeds derived from a master seed; strategies faster than the pool's start
(_IN_PROCESS) run one after another in the main process.  A selection layer picks the
best (lowest-cost) result as the warm start for the ILP solver.

Usage (from pipeline.py):
    from warmup_manager import WarmupConfig, WarmupManager
    cfg = WarmupConfig(strategy="corp", n_runs=3, master_seed=42)
    mgr = WarmupManager(cfg)
    selected_positions, all_results, variant_map = mgr.run(blocks, nets, evaluator)
    # selected_positions: {bid: (x, y)} — pass to ILPOptimizer as initial_warm_positions
"""
from __future__ import annotations

import dataclasses
import os
import random
import sys
import threading
import time
from abc import ABC, abstractmethod
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from cost_evaluator import CostEvaluator
from log_setup import get_logger
import native
import run_log

DEBUG = False
SPSA_PATIENCE = 5   # native SPSA: stop restarting after this many restarts in a row without a better result
# Strategies whose runs together take less than the process pool's start (~0.15 s): run in the main
# process. Measured 2026-12-05 (notes/2026-12-05_warmup-in-process.md).
_IN_PROCESS        = frozenset({"corp", "contour"})
_IN_PROCESS_NATIVE = frozenset({"spring"})    # only with alda_native (Python spring: ~0.3 s per run)
PARENT_POLL_S      = 1.0   # pool workers check this often whether their parent still runs
logger = get_logger(__name__, DEBUG)


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclasses.dataclass
class WarmupResult:
    run_index:   int
    positions:   dict   # {bid: (x_bl, y_bl, w, h)} — 4-tuple, w/h for viewer use
    cost:        float
    strategy:    str
    seed:        int
    is_selected: bool = False
    variant_map: dict = dataclasses.field(default_factory=dict)  # {bid: variant_idx}
    trace_samples: list = dataclasses.field(default_factory=list)  # cost-over-time samples, empty unless trace=True
    time_s:      float = 0.0   # wall time of the run in its worker


@dataclasses.dataclass
class WarmupConfig:
    strategy:         str   = "corp"   # "corp" | "contour" | "spring" | "spsa" | "pso" | "bstar"
    n_runs:           int   = 3
    master_seed:      int   = 42
    visualize:        bool  = False    # if True, warmup_runs saved to output JSON
    exhaustive_ilp:   bool  = False    # if True, run ILP for each warmup result (same strategy, N seeds)
    all_strategies:   bool  = False    # if True, run every registered strategy once and ILP-solve each (RUN_MODE=="exhaustive")
    spsa_timeout_sec: float = 10.0     # wall-clock budget per SPSA run
    sym_groups:       list  = dataclasses.field(default_factory=list)  # axis constraints for SPSA/PSO/B*-tree warmup topologies


# =============================================================================
# STRATEGY ABSTRACT BASE
# =============================================================================

class WarmupStrategy(ABC):
    """
    One seeded warm-start placement run.
    Returns {bid: (x_bl, y_bl, w, h)} — bottom-left corner plus block dimensions.
    Dimensions are stored so the viewer can draw blocks without needing blocks dict.
    """

    @abstractmethod
    def run_single(
        self,
        blocks: dict,
        nets:   list,
        seed:   int,
        evaluator: CostEvaluator,
        t0:     float | None = None,
        trace:  bool = False,
    ) -> dict[str, tuple[float, float, float, float]]:
        ...

    def get_variant_map(self) -> dict[str, int]:
        """Return {bid: variant_idx} chosen during run_single(). Default: empty (use variant 0)."""
        return {}

    def get_trace_samples(self) -> list[dict]:
        """Cost-over-time samples collected during run_single() when trace=True.

        Default: none. Strategies with a real iterative loop (bstar, pso,
        spring, contour) override this; corp/spsa are single-shot/out of
        scope for per-step tracing (see plan v1 scoping).
        """
        return []


# =============================================================================
# CORP WARM-START STRATEGY
# =============================================================================

class CORPWarmup(WarmupStrategy):
    """
    CORP (Connectivity-Ordered Row Placement) warm start: corp_placer.corp_rows().
    The seed picks the variants, the islands and the row width.
    """

    def __init__(self, sym_groups: list | None = None) -> None:
        self._sym_groups  = sym_groups or []
        self._variant_map: dict[str, int] = {}

    def get_variant_map(self) -> dict[str, int]:
        return self._variant_map

    def run_single(
        self,
        blocks: dict,
        nets:   list,
        seed:   int,
        evaluator: CostEvaluator,
        t0:     float | None = None,
        trace:  bool = False,
    ) -> dict[str, tuple[float, float, float, float]]:
        # t0/trace unused: no iterative loop to sample (see get_trace_samples docstring).
        from corp_placer     import corp_rows
        from placement_rules import mirror_anchors, variant_dims

        valid_blocks = {bid: b for bid, b in blocks.items() if "error" not in b}
        if not valid_blocks:
            return {}
        anchors = mirror_anchors(valid_blocks, self._sym_groups, evaluator.has_rail_pins)
        positions, self._variant_map = corp_rows(valid_blocks, nets, self._sym_groups, seed, anchors)
        return {bid: (x, y, *variant_dims(valid_blocks[bid])[self._variant_map[bid]])
                for bid, (x, y) in positions.items()}


# =============================================================================
# SP+SA WARM-START STRATEGY
# =============================================================================

class SPSAWarmup(WarmupStrategy):
    """
    Sequence Pair + SA warm start, time-bounded to timeout_sec wall-clock
    seconds. Operates on the merged blocks dict (composite group blocks +
    ungrouped individual blocks) — composite blocks share the same
    variants/main_bbox schema as regular blocks, so no pre-processing is needed.
    SA exits naturally when temperature converges; timeout_sec is the hard ceiling.
    With the native SA (lib/native.py) a run takes milliseconds, so it restarts from new random
    sequence pairs until timeout_sec or SPSA_PATIENCE restarts without a better result.
    """

    def __init__(self, timeout_sec: float = 10.0, sym_groups: list | None = None) -> None:
        self._timeout_sec  = timeout_sec
        self._sym_groups   = sym_groups or []
        self._variant_map: dict[str, int] = {}

    def get_variant_map(self) -> dict[str, int]:
        return self._variant_map

    def run_single(
        self,
        blocks: dict,
        nets:   list,
        seed:   int,
        evaluator: CostEvaluator,
        t0:     float | None = None,
        trace:  bool = False,
    ) -> dict[str, tuple[float, float, float, float]]:
        # t0/trace unused: SPSA warmup tracing is out of v1
        # scope (see plan).
        import random
        import time
        import native
        from seqpair_topology import SequencePairTopology
        from placement_rules import mirror_anchors
        from sa_optimizer     import (
            SimulatedAnnealingOptimizer, SAConfig,
            calibrate_initial_temperature,
        )
        from ilp_optimizer import _variant_dims

        # Seed global random — SequencePairTopology.seed() and SA move operators
        # both draw from random.* internally; seed ensures reproducibility.
        random.seed(seed)

        valid_blocks = {bid: b for bid, b in blocks.items() if "error" not in b}
        if not valid_blocks:
            return {}

        anchors = mirror_anchors(valid_blocks, self._sym_groups, evaluator.has_rail_pins)
        topo = SequencePairTopology(valid_blocks, nets, sym_groups=self._sym_groups or None, anchors=anchors)
        t_end = time.perf_counter() + self._timeout_sec
        result, stale = None, 0
        while result is None or (native.module() is not None and stale < SPSA_PATIENCE
                                 and time.perf_counter() < t_end):
            topo.seed(valid_blocks, mode="random")
            cfg = SAConfig(
                initial_temp   = calibrate_initial_temperature(topo, evaluator),
                timeout_sec    = self._timeout_sec if result is None else max(t_end - time.perf_counter(), 1e-3),
                max_iterations = 0,   # 0 → epoch_size × 200; SA exits when converged
            )
            run = SimulatedAnnealingOptimizer(topo, evaluator, cfg).run()
            if result is None or run.best_cost < result.best_cost:
                result, stale = run, 0
            else:
                stale += 1

        topo.restore_state(result.best_state)
        self._variant_map = topo.get_variant_map()
        final_pos = topo.decode()   # {bid: (x, y)}

        # Enrich to 4-tuples (x, y, w, h) as required by WarmupStrategy contract
        out: dict[str, tuple[float, float, float, float]] = {}
        for bid, (x, y) in final_pos.items():
            dims = _variant_dims(valid_blocks[bid])
            vidx = self._variant_map.get(bid, 0)
            w, h = dims[vidx] if vidx < len(dims) else dims[0]
            out[bid] = (x, y, w, h)
        return out


# =============================================================================
# STRATEGY REGISTRY
# =============================================================================

_STRATEGY_MAP: dict[str, type] = {
    "corp": CORPWarmup,
    "spsa": SPSAWarmup,
    # "contour", "spring", "pso", "bstar" are registered lazily by their own
    # modules via register_strategy() — see WarmupManager._resolve_strategy().
}

# Canonical list of every strategy tried by WarmupManager.run_all_strategies()
# (RUN_MODE == "exhaustive"). Kept in one place so adding a strategy module
# only requires one edit here plus the lazy-import branch below.
ALL_STRATEGY_NAMES: tuple[str, ...] = ("corp", "spsa", "contour", "spring", "pso", "bstar")


def register_strategy(name: str, cls: type) -> None:
    """Allow external modules (contour_warmup.py, pso_warmup.py, ...) to register additional strategies."""
    _STRATEGY_MAP[name] = cls


# =============================================================================
# MODULE-LEVEL WORKER  (must be top-level for ProcessPoolExecutor on Windows)
# =============================================================================

def _exit_with_parent(parent_pid: int) -> None:
    # A killed parent never sends the pool's stop sentinel and the workers' call queue never
    # reaches EOF (each worker holds its write end); macOS has no parent-death signal (OPEN-061).
    def watch():
        while os.getppid() == parent_pid:
            time.sleep(PARENT_POLL_S)
        os._exit(0)
    threading.Thread(target=watch, daemon=True).start()


def _pool(n_workers: int) -> ProcessPoolExecutor:
    return ProcessPoolExecutor(max_workers=n_workers, initializer=_exit_with_parent,
                               initargs=(os.getpid(),))


def _worker(
    strategy_cls:    type,
    strategy_kwargs: dict,
    blocks:          dict,
    nets:            list,
    seed:            int,
    evaluator:       CostEvaluator,
    t0:              float | None = None,
    trace:           bool = False,
) -> tuple[dict, float, dict, list, float]:
    """
    Executed in a subprocess.  Imports are done inside to keep the pickling
    boundary clean — only JSON-native data crosses between processes.
    Returns (positions_with_dims, cost, variant_map, trace_samples, time_s) where
        positions_with_dims: {bid: (x_bl, y_bl, w, h)}
        trace_samples: [] unless trace=True and the strategy supports it.

    t0 (a time.perf_counter() value from the parent process) is safe to
    compare against this worker's own perf_counter() reads: both Linux and
    macOS back it with a system-wide monotonic clock, not a per-process one.
    """
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent))

    import time
    t_start = time.perf_counter()
    strategy = strategy_cls(**strategy_kwargs)
    positions_with_dims = strategy.run_single(blocks, nets, seed, evaluator, t0=t0, trace=trace)
    variant_map         = strategy.get_variant_map()
    trace_samples       = strategy.get_trace_samples() if trace else []

    # Strip to (x, y) for CostEvaluator — it expects 2-tuples
    positions_2d = {bid: (v[0], v[1]) for bid, v in positions_with_dims.items()}

    # A warmup produces a legal layout itself (L1-L7); an illegal one is a bug in that
    # warmup, and the manager skips the run with a warning.
    from placement_rules import check_legal, mirror_anchors
    valid = {b: blk for b, blk in blocks.items() if "error" not in blk}
    anchors = mirror_anchors(valid, strategy_kwargs.get("sym_groups", []), evaluator.has_rail_pins)
    violations = check_legal(positions_2d, variant_map, valid, strategy_kwargs.get("sym_groups", []), anchors)
    if violations:
        raise ValueError(f"{strategy_cls.__name__} seed {seed}: illegal layout: " + "; ".join(violations[:5]))
    cost = evaluator.evaluate(positions_2d, variant_map)
    return positions_with_dims, cost, variant_map, trace_samples, time.perf_counter() - t_start


# =============================================================================
# WARMUP MANAGER
# =============================================================================

class WarmupManager:
    """Runs N warmup sessions in parallel and returns the lowest-cost result."""

    def __init__(self, config: WarmupConfig) -> None:
        self._cfg          = config
        self._strategy_cls = self._resolve_strategy(config.strategy)
        # One row per run of the last run() / run_all_strategies(), lowest cost first,
        # rejected runs last: strategy, run, seed, time_s, cost, legal, selected, note.
        self.summary: list[dict] = []

    @staticmethod
    def _resolve_strategy(name: str) -> type:
        if name == "contour":
            # Lazy import — contour_warmup registers itself on import
            from contour_warmup import ContourWarmup  # noqa: F401
        if name == "spring":
            # Lazy import — spring_warmup registers itself on import
            from spring_warmup import SpringWarmup  # noqa: F401
        if name == "pso":
            # Lazy import — pso_warmup registers itself on import
            from pso_warmup import PSOWarmup  # noqa: F401
        if name == "bstar":
            # Lazy import — bstar_warmup registers itself on import
            from bstar_warmup import BStarWarmup  # noqa: F401
        cls = _STRATEGY_MAP.get(name)
        if cls is None:
            raise ValueError(
                f"Unknown warmup strategy: {name!r}. "
                f"Available: {sorted(_STRATEGY_MAP)}"
            )
        return cls

    def run(
        self,
        blocks:    dict,
        nets:      list,
        evaluator: CostEvaluator,
        t0:        float | None = None,
        trace:     bool = False,
    ) -> tuple[dict[str, tuple[float, float]], list[WarmupResult], dict[str, int]]:
        """_run between warmup stage events (lib/run_log.py)."""
        with run_log.stage("warmup", strategy=self._cfg.strategy, n_runs=self._cfg.n_runs) as done:
            out = self._run(blocks, nets, evaluator, t0, trace)
            done.update(cost=out[1][0].cost, runs_ok=len(out[1]), runs_failed=self._cfg.n_runs - len(out[1]))
        return out

    def _run(
        self,
        blocks:    dict,
        nets:      list,
        evaluator: CostEvaluator,
        t0:        float | None = None,
        trace:     bool = False,
    ) -> tuple[dict[str, tuple[float, float]], list[WarmupResult], dict[str, int]]:
        """
        Run N warmup sessions in parallel.
        Returns (selected_positions_2d, all_results_sorted_by_cost, selected_variant_map).
        selected_positions_2d: {bid: (x, y)} ready for ILPOptimizer.
        all_results is sorted ascending by cost; the selected entry has is_selected=True.
        selected_variant_map: {bid: variant_idx} from the selected run (empty for strategies
        that do not expose variant choices).

        t0/trace: when trace=True, t0 must be the same time.perf_counter()
        reference the caller's pipeline run started with, so warmup samples
        land on the same shared clock as whatever optimizer runs next.
        """
        cfg             = self._cfg
        seeds           = [cfg.master_seed * 10_000 + i for i in range(cfg.n_runs)]
        strategy_kwargs: dict = {}
        if cfg.strategy == "spsa":
            strategy_kwargs = {
                "timeout_sec": cfg.spsa_timeout_sec,
                "sym_groups":  cfg.sym_groups,
            }
        else:
            strategy_kwargs = {"sym_groups": cfg.sym_groups}

        logger.info(
            "WarmupManager: strategy=%s  n_runs=%d  master_seed=%d",
            cfg.strategy, cfg.n_runs, cfg.master_seed,
        )

        raw: list[tuple[int, dict, float, int, dict, list, float]] = []  # (..., trace_samples, time_s)
        failed: list[dict] = []

        def collect(run_idx: int, seed: int, result) -> None:
            try:
                positions_with_dims, cost, variant_map, trace_samples, time_s = result()
                raw.append((run_idx, positions_with_dims, cost, seed, variant_map, trace_samples, time_s))
                logger.debug(
                    "Warmup run %d (seed=%d) done: cost=%.4f", run_idx, seed, cost
                )
            except Exception as exc:
                logger.warning(
                    "Warmup run %d (seed=%d) failed: %s", run_idx, seed, exc
                )
                # legal None: the run failed before its layout could be checked
                failed.append({"strategy": cfg.strategy, "run": run_idx, "seed": seed,
                               "time_s": None, "cost": None,
                               "legal": False if "illegal layout" in str(exc) else None,
                               "selected": False, "note": str(exc)})

        args = (self._strategy_cls, strategy_kwargs, blocks, nets)
        if cfg.strategy in _IN_PROCESS or (cfg.strategy in _IN_PROCESS_NATIVE and native.module()):
            state = random.getstate()     # the strategies seed the global random
            for i, seed in enumerate(seeds):
                collect(i, seed, lambda seed=seed: _worker(*args, seed, evaluator, t0, trace))
            random.setstate(state)
        else:
            with _pool(cfg.n_runs) as pool:
                futures = {pool.submit(_worker, *args, seed, evaluator, t0, trace): (i, seed)
                           for i, seed in enumerate(seeds)}
                for future in as_completed(futures):
                    run_idx, seed = futures[future]
                    collect(run_idx, seed, lambda future=future: future.result(timeout=120.0))

        self.summary = failed
        if not raw:
            raise RuntimeError(
                "All warmup runs failed — cannot provide warm start to ILP"
            )

        results = [
            WarmupResult(
                run_index     = idx,
                positions     = pos,
                cost          = cost,
                strategy      = cfg.strategy,
                seed          = seed,
                variant_map   = vm,
                trace_samples = samples,
                time_s        = time_s,
            )
            for idx, pos, cost, seed, vm, samples, time_s in raw
        ]

        sorted_results = sorted(results, key=lambda r: r.cost)
        selected       = sorted_results[0]   # best of N
        selected.is_selected = True
        self.summary = [
            {"strategy": r.strategy, "run": r.run_index, "seed": r.seed, "time_s": round(r.time_s, 3),
             "cost": round(r.cost, 4), "legal": True, "selected": r.is_selected, "note": ""}
            for r in sorted_results
        ] + failed

        logger.info(
            "WarmupManager: selected run %d (seed=%d, cost=%.4f) from %d runs",
            selected.run_index, selected.seed, selected.cost, len(sorted_results),
        )

        selected_positions_2d: dict[str, tuple[float, float]] = {
            bid: (v[0], v[1]) for bid, v in selected.positions.items()
        }
        return selected_positions_2d, sorted_results, selected.variant_map

    def run_all_strategies(
        self,
        blocks:    dict,
        nets:      list,
        evaluator: CostEvaluator,
        t0:        float | None = None,
        trace:     bool = False,
    ) -> list[WarmupResult]:
        """
        Run every strategy in ALL_STRATEGY_NAMES (each doing its own n_runs
        seeds internally, best one selected), and return one selected
        WarmupResult per strategy. Used when RUN_MODE == "exhaustive" so ILP
        tries every warm-start heuristic once and keeps the best.
        A strategy that fails entirely (e.g. an optional dependency missing)
        is logged and skipped rather than aborting the whole batch.
        """
        results: list[WarmupResult] = []
        self.summary = []
        for name in ALL_STRATEGY_NAMES:
            per_strategy_cfg = dataclasses.replace(self._cfg, strategy=name, all_strategies=False)
            try:
                mgr = WarmupManager(per_strategy_cfg)
                try:
                    _, strategy_results, _ = mgr.run(blocks, nets, evaluator, t0=t0, trace=trace)
                finally:
                    self.summary += mgr.summary
                selected = next(r for r in strategy_results if r.is_selected)
                results.append(selected)
            except Exception as exc:
                logger.warning("WarmupManager: strategy %r failed, skipping: %s", name, exc)

        if not results:
            raise RuntimeError(
                "All warmup strategies failed — cannot provide warm start to ILP"
            )
        return results
