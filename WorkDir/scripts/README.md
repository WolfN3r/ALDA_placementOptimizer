# ALDA Placement Optimizer — Scripts

Analog IC block placement engine for the pCell-model PDKs sky130A and gf180mcuD.
Separates **topology**, **optimizer**, and **cost evaluation** into independent layers so any combination can be compared with a single run.

---

## Quick Start

```bash
# Run the full pipeline (block generation → placement optimization)
cd WorkDir/scripts
python main.py
```

Output JSON files land in `WorkDir/json_files/`.
Log files land in `WorkDir/logs/`.

### Run the optimizer standalone on an existing block JSON

```bash
python 101_placementOptimizer.py ../json_files/s42_n15_py013_v01.json
# writes → ../json_files/s42_n15_py101_v01.json
```

---

## Prerequisites

- Python 3.9+
- No external packages required — stdlib only (`json`, `math`, `random`, `abc`, `dataclasses`, `collections`)

---

## File Naming Convention

Scripts follow the pattern `{stage}{index}_nameOfScript.py`:

| Prefix | Stage | Meaning |
|--------|-------|---------|
| `001`  | Stage 0, Script 01 | Random netlist generation (runs without a netlist) |
| `101`  | Stage 1, Script 01 | Placement optimizer |

Output JSON files: `s{seed}_n{n_blocks}_py{prefix}_{version}.json`

---

## Scripts

### `main.py` — Pipeline Hub

Runs all stages in sequence. Edit the configuration block at the top:

| Constant | Default | Effect |
|----------|---------|--------|
| `SEED` | `42` | RNG seed for block generation |
| `NUM_BLOCKS` | `10` | Number of transistor blocks to generate |
| `SAVE_FILES` | `True` | `False` → dry run, no files written |
| `VERSION` | `"v01"` | Version tag in output filenames |

#### Several TOP runs (`--top-runs`)

One call places the netlist once and then the TOP round several times with different settings,
to compare weights, aspect ratios or placers. **Plain keys change the TOP round only; a subckt
changes only when it is named** (`comp_core={ar=0.2}`). Always single-quote the value (zsh).

| Form | Meaning |
|------|---------|
| `{key=value,…}` | one run; `{}` = the global settings (nominal) |
| `[{…},{…}]` | the list of runs; runs do not inherit from each other |
| `key=[v1,v2]` / `key=[start:step:stop]` | one run per value (stop inclusive); several lists in one `{}` = every combination |
| `name={…}` | settings of subckt `name`; `TOP={…}` = the plain keys |
| a JSON text or a JSON file path | the same as JSON, e.g. `[{"wl": 10, "comp_core": {"ar": 0.2}}]` (job file key `"top_runs"`) |

Keys: `area`, `wl`, `ar`, `target_ar`, `ar_tol`, `seed` (placement only: SA, PSO, ILP solver and
warmups; device generation keeps `--seed`), `run_mode`, `topology`, `optimizer` (either ⇒
`run_mode=user`), `solver`, `solver_preset`, `warmup_strategy`, `warmup_n_runs`
(`lib/top_runs.py` `PARAMS`). Generation options (`netlist`, `pdk`, `top`, `sym_mode`, …) are
shared by all runs and rejected. Settings: 101 defaults < global flags < `--placer-map` < run,
key by key.

```bash
python main.py --netlist a.sp --top-runs '[{},{wl=10},{area=30}]'                 # 3 runs
python main.py --netlist a.sp --top-runs '{target_ar=[0.5:0.5:2],wl=[1,10]}'      # 4 × 2 = 8 runs
python main.py --netlist a.sp --top-runs '[{wl=10,comp_core={ar=0.2}},{seed=[1,2,3]}]'
python main.py --netlist a.sp --weights '{wl=2}' --top-runs '{target_ar=[0.5,1,2]}'  # wl=2 in all 3
```

The runs are printed as a table in the log; runs that are the same after resolving all settings
run once. A subckt is placed again only for a run whose settings for it, or for one of its
children, differ from an earlier run; otherwise its layouts are reused. Several runs write
`s{seed}_n{N}_py101_{version}_r{i:02d}_{tag}.json` (and `.gds`), tag = the run's own keys, e.g.
`…_v01_r02_target_ar2_wl10.json`; the `result` event lists them in `runs: [{label, setup, path,
gds, cost}]`. `--weights` also takes the short form `'{area=3,wl=1}'`.

In exhaustive mode (`--run-mode exhaustive`, the default) `--gds` writes one GDS per placed run
(topology / optimizer pair, ILP warm-start strategy): the best keeps the plain name, the others
get `_{run}`, e.g. `…_v01_r02_wl10_BStar-SimulatedAnnealing.gds`, `…_ILP-ILP_spsa.gds`; each
`runs` entry lists them in `placed: [{run_id, gds, cost, is_best}]`.

---

### `001_netlistGenerator.py` — Random Netlist Generator

Writes a random sky130A SPICE netlist (diff pairs, current mirrors, single devices, random wiring) for runs without `--netlist`; `main.py` then runs it through `013_deviceGenerator.py` with random sizes (equal within a group).

**Reads from:** `WorkDir/myPDK/`
**Outputs:** `WorkDir/#Netlists/generated/r_s{seed}_n{N}.sp`

---

### `101_placementOptimizer.py` — Placement Optimizer ✅ Ready to run

Runs the placement optimization on a block+netlist JSON.
Tries multiple (topology, optimizer) combinations and reports which produced the best result.

**Configuration constants** (edit section 2 of the script):

| Constant | Default | Effect |
|----------|---------|--------|
| `RUN_MODE` | `"exhaustive"` | `"exhaustive"` runs all supported combinations; `"random"` picks one at random |
| `SEED_MODE` | `"random"` | Initial topology seed strategy: `"random"` or `"ordered"` |
| `SA_INITIAL_TEMP` | `0.0` | SA starting temperature. `0.0` → auto-calibrated from the netlist |
| `SA_FINAL_TEMP` | `1e-4` | SA stopping temperature |
| `SA_MAX_ITER` | `0` | `0` → computed as `epoch_size × 200` |
| `SA_EPOCH_SIZE` | `0` | `0` → computed as `max(n_blocks × 8, 50)` |
| `SA_STAGNATION` | `15` | Epochs without improvement before reheating |
| `WEIGHTS` | `{"area": 1, "wl": 1, "ar": 1, "target_ar": 1, "ar_tol": 1}` | Cost weights (bounding-box W + H, half-perimeter wirelength, aspect-ratio penalty) and the target aspect ratio width/height of the full placement (2 = wide, 0.5 = tall); W/H in `[target_ar/ar_tol, target_ar·ar_tol]` costs nothing (`ar_tol` 1 = exact). Only the weights' ratios matter. `main.py --weights '{...}'` or a job file's `"weights"` overrides single keys |
| `PLACEMENT_SEED` | `None` | Seed of the SA / topology moves, the PSO swarm, the ILP solver and the warmups (a `--top-runs` `seed`); `None` → SA unseeded, solver default, warmups `WARMUP_MASTER_SEED` |
| `DEBUG` | `False` | `True` → prints debug messages to stderr |

**Output JSON structure:**
```json
{
  "generation_params": { ... },
  "technology": "sky130A",
  "netlist": { ... },
  "symmetry_constraints": { ... },
  "placement_results": {
    "netlist_id": "s42_n10",
    "runs": [
      {
        "run_id": "BStarTopology+SimulatedAnnealingOptimizer",
        "topology": "BStarTopology",
        "optimizer": "SimulatedAnnealingOptimizer",
        "status": "success",
        "metrics": {
          "final_cost": 0.523,
          "area_um2": 1250.0,
          "hpwl_um": 340.0,
          "aspect_ratio": 1.12,
          "n_iterations": 85000,
          "t_seed_ms": 2.1,
          "t_optimize_ms": 4180.0,
          "t_total_ms": 4200.0
        },
        "positions": { "0": [10.5, 20.0], "1": [34.2, 20.0] }
      }
    ],
    "summary": {
      "best_cost_run": "SequencePairTopology+SimulatedAnnealingOptimizer",
      "fastest_run": "BStarTopology+SimulatedAnnealingOptimizer",
      "rank_by_cost": [ ... ],
      "rank_by_runtime": [ ... ],
      "failed_runs": []
    }
  }
}
```

---

## Library Modules (`lib/`)

| File | What it does |
|------|-------------|
| `log_setup.py` | Shared logger — always writes to `logs/`, mirrors to stderr when `DEBUG=True` |
| `spacing.py` | `compute_block_spacing(a, b) → SpacingResult` — DRC clearance between two blocks: the PDK gap of their spacing_keys (`lib/pdk_model`) |
| `topology_base.py` | Abstract base classes: `TopologyBase`, `SAMixin`, `GAMixin` — the interface that optimizers program against |
| `cost_evaluator.py` | `CostEvaluator.evaluate(positions)` — normalized area + HPWL + aspect-ratio cost, topology-agnostic |
| `sa_optimizer.py` | `SimulatedAnnealingOptimizer` — Huang 1986 adaptive cooling, undo-closure loop, auto-calibration |
| `bstar_topology.py` | `BStarTopology` — B\*-tree with typed contour DFS decode, 4 SA operators (rotate/swap/move/variant), GA crossover via OX+binary encoding |
| `seqpair_topology.py` | `SequencePairTopology` — H/V-DAG longest-path decode, M1/M2/M3 SA operators, PMX GA crossover |
| `pipeline.py` | `OptimizationPipeline` — wires topology + optimizer together; checks compatibility at construction; times each phase |
| `solver_picker.py` | `SolverPicker` — selects combinations (random/exhaustive/ML); `ResultLog` — appends results to `logs/result_log.jsonl` |

---

## Supported Combinations

| Topology | Optimizer | Status |
|----------|-----------|--------|
| `BStarTopology` | `SimulatedAnnealingOptimizer` | ✅ Supported |
| `SequencePairTopology` | `SimulatedAnnealingOptimizer` | ✅ Supported |
| `SequencePairTopology` | `GeneticOptimizer` | 🔲 Planned |
| `BStarTopology` | `GeneticOptimizer` | 🔬 Experimental (planned) |

---

## What Is Implemented vs. Stub

### ✅ Fully implemented and runnable
- B\*-tree topology: `seed()`, `decode()` with typed contour, all 4 SA operators with correct undo closures, `copy_state()` / `restore_state()`
- Sequence-pair topology: `seed()`, `decode()` with H/V-DAG longest-path, M1/M2/M3 SA operators, PMX crossover
- SA optimizer: Metropolis loop, Huang 1986 adaptive cooling, reheating, temperature auto-calibration
- Cost evaluator: normalized area, HPWL, aspect-ratio penalty
- Compatibility registry + pipeline orchestration with per-phase timing
- Exhaustive mode: runs all supported combinations, ranks by cost and runtime
- Result log: appends every run (including failures) to `logs/result_log.jsonl`
- GA crossover infrastructure: OX+binary encoding for B\*-tree, PMX for sequence pair

### 🔲 Planned (architecture designed, not yet coded)
- `GeneticOptimizer` loop (population, selection, replacement)
- Symmetry super-blocks (step 13 in implementation order)
- `ConsoleObserver` / `TraceObserver` (step 14) — `NullObserver` is the default
- Cython acceleration of `decode()` inner loop (step 15, requires profiling first)
- ML solver picker — data collection runs now; model training is future work

---

## Architecture Reference

The full design specification is at:
`.claude/plans/universal_optimizer_architecture.md`

Key design rule: **`topology.decode()` is the only path from topology state to block coordinates.** The optimizer never imports topology-specific logic.

---

## Logs and Traces

| Path | Content |
|------|---------|
| `WorkDir/logs/<script>.log` | Full debug log for each script run (always written) |
| `WorkDir/logs/result_log.jsonl` | One JSON line per exhaustive run — all combinations including failures |
| `WorkDir/traces/` | Per-run improvement traces (opt-in, disabled by default) |
