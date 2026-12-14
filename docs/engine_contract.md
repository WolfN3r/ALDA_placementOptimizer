# Engine contract

How a caller (the KLayout plugin, n8n, a script) runs the ALDA engine: a job file in, JSON-line
events out. Three programs: `WorkDir/scripts/main.py` (place, optional GDS),
`WorkDir/pdk/characterize_pdk.py` (characterise a PDK into `pdk.json`) and
`WorkDir/pdk/pdk_convert.py` (a PDK recipe `convert.json` into `characterize.json`). Events are written by
`WorkDir/scripts/lib/run_log.py`.

## 1. Placement: `main.py`

```bash
python WorkDir/scripts/main.py --job job.json --log run.jsonl
```

- `--job FILE`: a JSON object; each key is an option name below. A flag on the command line
  wins over the job file; for the list options (`pdk_root`, `params`) command-line values are
  appended after the job's.
- `--log FILE`: events on stderr and in `FILE` (truncated at start); `--log` alone: stderr only;
  no `--log`: no events, plain log files in `WorkDir/logs`.
- Paths in the job file are relative to the working directory of the process, not to the job file.
- An unknown key stops the run before anything else (exit 2, argparse message on stderr, no events).
- Job values are not checked against the choices of an option (a JSON string goes through the
  option's type conversion, e.g. `"seed": "7"` → 7; other JSON values are used as they are), so
  the caller sends valid values.

### Job keys

| Key | Type | Default | Meaning |
|---|---|---|---|
| `netlist` | path | `""` | SPICE netlist; empty = random gpdk090 netlist of `num_blocks` devices |
| `top` | str | `""` | name of the top `.subckt` (any case); empty = the last `.subckt` of the file |
| `stop_after` | `""`\|`generate` | `""` | `generate`: stop after the device generation — parse report, PDK and devices (013 JSON) without placing |
| `pdk` | str | `""` | PDK folder name (e.g. `sky130`) or `gpdk090`; empty = picked from the netlist's models |
| `pdk_root` | path or list | `[]` | folders of `<name>/pdk.json` searched before `WorkDir/pdk`, first wins per name |
| `params` | list of paths | `[]` | JSON files of design parameter values (later files win) |
| `seed` | int | `42` | random seed of every stage |
| `num_blocks` | int | `15` | devices of the random netlist (ignored with `netlist`) |
| `random_sizes` | bool | `false` | random device sizes instead of the netlist's (gpdk090 only) |
| `finger_split` | `off`\|`nfm` | `off` | `nfm`: MOS layout variants per nf × m split at the netlist's nf·m and finger width; the layout may then differ from the netlist's nf / m (warning; pdk.json PDKs only) |
| `sym_mode` | `matched`\|`balanced`\|`mirrored` | `balanced` | symmetry constraints from the netlist |
| `drop_unknown` | bool | `false` | drop devices without a valid block (warning) instead of stopping |
| `run_mode` | `random`\|`exhaustive`\|`user` | `exhaustive` | which topology/optimizer combos run |
| `topology` | str | `""` | with `run_mode: user`: `BStarTopology`, `SequencePairTopology`, `ILPTopology`, `PSOTopology` |
| `optimizer` | str | `""` | with `run_mode: user`: `SimulatedAnnealingOptimizer`, `ILPOptimizer`, `PSOOptimizer` |
| `solver` | `auto`\|`highs`\|`gurobi` | `auto` | ILP solver; auto = Gurobi with a full licence, else HiGHS |
| `solver_preset` | `""`\|`fast`\|`balanced`\|`precise` | `""` | ILP time limit / gap and warmup runs; `""` = balanced |
| `warmup_strategy` | `""`\|`corp`\|`contour`\|`spring`\|`spsa`\|`pso`\|`bstar` | `""` | ILP warm start; `""` = engine constant |
| `warmup_n_runs` | int | `-1` | parallel warmup runs; -1 = engine constant |
| `weights` | object | `null` | cost weights, e.g. `{"area": 1, "wl": 1, "ar": 0.5, "target_ar": 2, "ar_tol": 1.2}`; missing keys keep the engine's |
| `placer_map` | path | `""` | JSON `{subckt: {"topology", "optimizer", "params", "weights"}}` per hierarchy round |
| `native` | `auto`\|`off` | `auto` | Rust kernels when `alda_native` is installed; off = Python |
| `gds` | `null`\|`""`\|path | `null` | `null` = no GDS; `""` = `<output_dir>/s<seed>_n<N>_py101_<version>.gds`; a path (`.oas` = OASIS). Needs a pdk.json PDK and `$PDK_ROOT` |
| `output_dir` | path | `WorkDir/json_files` | folder of the 013 / 021 / 101 JSON files |
| `version` | str | `v01` | suffix of the output file names |
| `route` | bool | `false` | routing stage 201 (needs the MAGICAL Docker image) |
| `warmup_visualize` | bool | `false` | save every warmup placement for the viewer |
| `save_cost_trace` | bool | `false` | cost-over-time traces to `WorkDir/traces/` |
| `log` | `null`\|`""`\|path | `null` | as `--log` |

## 2. Events

One JSON object per line, UTF-8: `{"t": "<ISO time, ms>", "event": "<kind>", ...fields}`. The
same lines go to stderr and, with a file, to the file. stdout carries nothing (fd 1 is pointed at
stderr for the whole run), so solver output (Gurobi banner, native kernels) and environment
warnings appear on stderr as non-JSON lines: a reader of stderr skips lines that are not JSON;
the log file holds events only. Lines of parallel worker processes do not interleave (one
`write` per line).

| Kind | Fields | When |
|---|---|---|
| `run_start` | `netlist`, `netlist_bytes`, `pdk`, `output_dir`, `log_file`, `engine_commit`, `python`, `settings` (all options), `placer` {`run_mode`, `topology`, `optimizer`, `solver`, `ilp_time_limit_s`, `ilp_mip_gap`, `warmup_strategy`, `warmup_n_runs`, `native`, `weights`} | once, after the netlist is read and the PDK found, before any stage |
| `stage` | `name`, `status`: `start`\|`done`\|`failed`, `elapsed_s` (done/failed), `msg` (failed), stage fields | around each stage, see below |
| `run_result` | `run_id`, `status`, `cost`, `error` | one per topology/optimizer run of a placement |
| `saved` | `path` (absolute) | after each JSON file is written |
| `log` | `level` (INFO and above), `logger`, `msg` | logger records |
| `progress` | `phase`, `done`, `total`, `elapsed_s`, phase fields | characterize_pdk only (§3) |
| `result` | `path` (101 JSON, absolute; with `stop_after: generate` the 013 JSON), `gds` (absolute or `null`), `cost` (`null` with `stop_after`), `elapsed_s` | last line of a successful run |
| `error` | `msg` (`Type: message`), `traceback` | last line of a failed run |

Stages of `main.py`, in order (`stage` fields; `+` = extra fields of `done`):

| name | Fields |
|---|---|
| `generate` | `pdk`; + `blocks`, `dropped`, `subckts` (every `.subckt` of the netlist, lowercase, file order), `top` (the one used), `models` (every device model of the netlist, lowercase) |
| `hierarchy` | + `rounds` |
| `place` | + `cost`; inside it, with more than one hierarchy round (subckts), per round `round` {`subckt`, `index`, `total`; + `costs`}, per ILP warm start `warmup` {`strategy`, `n_runs`; + `cost`, `runs_ok`, `runs_failed`}, per ILP solve `ilp` {`backend`, `n_blocks`, `time_limit_s`; + `solver_status`, `objective`} |
| `gds` | `path` (only with `gds`) |
| `route` | (only with `route`) |

`saved` follows `generate` (013), `hierarchy` (021), `place` (101) and `route` (201).
With `stop_after: generate` the run ends after `generate` and its `saved`: the 013 JSON holds
`blocks` (variants, sizes, `error` of a block that cannot be built), `groups`, `netlist`,
`symmetry_constraints`, `instances`, and for pdk.json PDKs `netlist_dummies` (dummy devices of
the netlist, not placed) and `top_ports`; `dropped_devices` with `drop_unknown`.

### Exit codes

| Code | Meaning |
|---|---|
| 0 | done; the last event is `result` |
| 1 | failed; with `--log` the last event is `error` (without `--log`: a Python traceback) |
| 2 | bad options or job keys; argparse message on stderr, no events |

An `error` can come before `run_start` (e.g. an unreadable netlist or an unknown PDK).

## 3. Characterisation: `characterize_pdk.py`

```bash
python WorkDir/pdk/characterize_pdk.py <pdk_dir>/characterize.json \
    [--models all|netlist --netlist x.sp] [--checker auto|decks|rules] [--dry-run] [--log [FILE]]
```

No job file; options on the command line only. Needs `$PDK_ROOT` (and `klayout` on PATH or
`$KLAYOUT` for the DRC decks). Writes `<pdk_dir>/pdk.json`: `--models all` a new file,
`--models netlist` only what the netlist needs and the file lacks, appended to it; an append to a
file made from another `characterize.json`, deck or PCell macro (`_generated.key`) fails with
an `error` ("run --models all once"). Exit codes as in §2.

`--dry-run` measures nothing and loads no PCells (still needs `$PDK_ROOT` for the key): its
`result` is {`path`: `null`, `dry_run`: `true`, `models` (models a run would measure), `rings`,
`pairs` (count), `tracks` (bool), `unknown_models` (netlist models `characterize.json` lacks;
a real `--models netlist` run stops on them), `key_matches` (`null` without a `pdk.json`; `false`
= a netlist run would be refused, `models` then counts from scratch), `estimate_s` (rough:
11 s + 13 s per model, measured on one Mac; error about −15 % … +45 %; 0 = nothing to do)}.

Events: `run_start` {`spec`, `pdk`, `models`, `netlist`, `checker`, `appends_to` (path or
`null`)}; `stage` `fits`, `baseline`, `phase1`, `phase2`, `verify` (fields: counts of models,
rings, pairs); `progress` (at most ~100 per phase); `log`; `result` {`path`, `elapsed_s`} or
`error`.

| `progress.phase` | One step = | Extra fields |
|---|---|---|
| `fits` | one fitted model | `model` |
| `<pass>_build` | 1 % of the pass's fixtures drawn | — |
| `<pass>_pack` | one chunk packed into a GDS | — |
| `<pass>` | one chunk DRC-checked | `chunk_s`, `fixtures` |

`<pass>` = `baseline`, `phase1_coarse`, `phase1_fine`, `phase2_coarse`, `phase2_fine`, `verify`
(`baseline` and `verify` have no `_build`).

## 4. PDK recipe: `pdk_convert.py`

```bash
python WorkDir/pdk/pdk_convert.py <pdk_dir>/convert.json [--characterize] [--log [FILE]]
```

Reads the hand-written recipe `convert.json` and the installed PDK (`$PDK_ROOT`: the PCell macro,
the `.lyp`, the SPICE libraries the recipe's `sources.models` globs name) and writes, next to the
recipe, `characterize.json` (the input of `characterize_pdk.py`), `layers.json` and
`discovery.json`. `--characterize` then runs `characterize_pdk.py --models all` on it (no
events of its own). Exit codes as in §2.

Events: `run_start` {`recipe`, `pdk`}; `stage` `discover`, `compose`; `log`; `result` {`path`
(characterize.json), `layers`, `discovery`, `elapsed_s`} or `error` (e.g. no SPICE models found).
