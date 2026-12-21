# Engine contract

How a caller (the KLayout plugin, n8n, a script) runs the ALDA engine: a job file in, JSON-line
events out. One program: `WorkDir/scripts/main.py` (place, optional GDS). Events are written by
`WorkDir/scripts/lib/run_log.py`.

## 1. Placement: `main.py`

```bash
python WorkDir/scripts/main.py --job job.json --log run.jsonl
```

- `--job FILE`: a JSON object; each key is an option name below. A flag on the command line
  wins over the job file; for the list option `params` command-line values are
  appended after the job's.
- `--log FILE`: events on stderr and in `FILE` (truncated at start); `--log` alone: stderr only;
  no `--log`: no events, plain log files in `WorkDir/logs`.
- stdout and stderr are UTF-8 on every platform (also `--help`, `--describe-options` and the
  plain log), not the console code page.
- Paths in the job file are relative to the working directory of the process, not to the job file.
- An unknown key stops the run before anything else (exit 2, argparse message on stderr, no events).
- Job values are not checked against the choices of an option (a JSON string goes through the
  option's type conversion, e.g. `"seed": "7"` → 7; other JSON values are used as they are), so
  the caller sends valid values.

### Job keys

| Key | Type | Default | Meaning |
|---|---|---|---|
| `netlist` | path | `""` | SPICE netlist; empty = random sky130A netlist of `num_blocks` devices |
| `top` | str | `""` | name of the top `.subckt` (any case); empty = the last `.subckt` of the file |
| `stop_after` | `""`\|`generate` | `""` | `generate`: stop after the device generation — parse report, PDK and devices (013 JSON) without placing |
| `pdk` | str | `""` | PDK folder name (`sky130A`, `gf180mcuD`); empty = picked from the netlist's models |
| `params` | list of paths | `[]` | JSON files of design parameter values (later files win) |
| `seed` | int | `42` | random seed of every stage |
| `num_blocks` | int | `15` | devices of the random netlist (ignored with `netlist`) |
| `random_sizes` | bool | `false` | random device sizes instead of the netlist's (inside the PDK's device ranges, equal within a group) |
| `finger_split` | `off`\|`nfm` | `off` | `nfm`: MOS layout variants per nf × m split at the netlist's nf·m and finger width; the layout may then differ from the netlist's nf / m (warning; not yet on the pCell-model PDKs) |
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
| `placer_map` | path or object | `""` | JSON `{subckt: {"topology", "optimizer", "params", "weights"}}` per hierarchy round; in a job file also the object itself |
| `native` | `auto`\|`off` | `auto` | Rust kernels when `alda_native` is installed; off = Python |
| `gds` | `null`\|`""`\|path | `null` | `null` = no GDS; `""` = `<output_dir>/s<seed>_n<N>_py101_<version>.gds`; a path (`.oas` = OASIS) |
| `output_dir` | path | `WorkDir/json_files` | folder of the 013 / 021 / 101 JSON files |
| `version` | str | `v01` | suffix of the output file names |
| `route` | bool | `false` | routing stage 201: not available in this version, only a warning |
| `warmup_visualize` | bool | `false` | save every warmup placement for the viewer |
| `save_cost_trace` | bool | `false` | cost-over-time traces to `WorkDir/traces/` |
| `log` | `null`\|`""`\|path | `null` | as `--log` |

### Option list

```bash
python WorkDir/scripts/main.py --describe-options
```

Prints the job keys as one JSON object on stdout and exits 0. Every other flag is ignored; no
job file is read, nothing is written, no events. Format:

```json
{"schema": 1, "program": "main.py", "engine_version": "v2.2.1", "engine_commit": "78dbc29",
 "options": [{"key": "warmup_strategy", "flag": "--warmup-strategy", "kind": "choice", "default": "",
              "choices": ["", "corp", "contour", "spring", "spsa", "pso", "bstar"], "list": false,
              "help": "ILP warm-start strategy (default: use 101_placementOptimizer.py constant)"}]}
```

- `engine_version` = `git describe --tags`, `engine_commit` = short sha; `"unknown"` without git.
- `key` = job key, `flag` = the long option, in parser order; `help`, `job`, `log` and
  `describe_options` are not listed.
- `kind`: `bool`, `int`, `float`, `str`, `path` (a file or folder), `choice` (with `choices`),
  `json` (an object, e.g. `weights`).
- `list: true`: repeatable option, `default` is a list (`params`).
- `optional_value: true` with `const`: the flag may come without a value (`gds`: `null` = off,
  `const` `""` = on with the default file name, a path = that file).
- `default`: the real default; `help`: as `--help` shows it.
- `run_options`: the keys one run of `top_runs` may set (for TOP and every subckt), in order:
  `{"key", "kind": "float"|"int"|"choice", "default", "low", "low_open"` (numbers: lowest value,
  `low_open: true` = must be greater) or `"choices"`, `"label", "unit", "help"}`. `default` is
  the engine's constant where one applies (weights, `warmup_strategy`), else `null`: the value
  comes from the job's global keys.
- `schema` + 1 when a field changes meaning; new fields or options keep the schema. Callers
  cache the list per `engine_version`.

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
| `result` | `path` (101 JSON, absolute; with `stop_after: generate` the 013 JSON), `gds` (absolute or `null`), `cost` (`null` with `stop_after`), `elapsed_s` | last line of a successful run |
| `error` | `msg` (`Type: message`), `traceback` | last line of a failed run |

Stages of `main.py`, in order (`stage` fields; `+` = extra fields of `done`):

| name | Fields |
|---|---|
| `generate` | `pdk`; + `blocks`, `dropped`, `subckts` (every `.subckt` of the netlist, lowercase, file order), `top` (the one used), `models` (every device model of the netlist, lowercase) |
| `hierarchy` | + `rounds` |
| `place` | + `cost`; inside it, with more than one hierarchy round (subckts), per round `round` {`subckt`, `index`, `total`; + `costs`}, per ILP warm start `warmup` {`strategy`, `n_runs`; + `cost`, `runs_ok`, `runs_failed`}, per ILP solve `ilp` {`backend`, `n_blocks`, `time_limit_s`; + `solver_status`, `objective`} |
| `gds` | `path` (only with `gds`) |

`saved` follows `generate` (013), `hierarchy` (021), and `place` (101).
With `stop_after: generate` the run ends after `generate` and its `saved`: the 013 JSON holds
`blocks` (variants, sizes, `error` of a block that cannot be built), `groups`, `netlist`,
`symmetry_constraints`, `instances`, `netlist_dummies` (dummy devices of
the netlist, not placed) and `top_ports`; `dropped_devices` with `drop_unknown`.

### Exit codes

| Code | Meaning |
|---|---|
| 0 | done; the last event is `result` |
| 1 | failed; with `--log` the last event is `error` (without `--log`: a Python traceback) |
| 2 | bad options or job keys; argparse message on stderr, no events |

An `error` can come before `run_start` (e.g. an unreadable netlist or an unknown PDK).
