# ALDA Placement Optimizer

Analog-IC block placement engine for the open PDKs `sky130A` and `gf180mcuD`.

You give it a SPICE netlist. It turns every device into a layout block drawn by the PDK's own
pCells, finds symmetric pairs and structures (current mirrors, differential pairs, common
centroid), and searches for a compact 2D placement that keeps wires short and spacing legal.
The result is a JSON placement and, optionally, a GDS you can open in KLayout.

Terms used below:
- A **PDK** is a foundry's process kit: devices, layers and design rules.
- A **pCell** is a parameterized layout cell that draws one device from its sizes.
- **GDS** is the standard file format for IC layouts.

Current release: **v2.3.0** ([releases](https://github.com/WolfN3r/ALDA_placementOptimizer/releases)).

## Features

- **Netlist in, placement out.** SPICE `.sp` netlists (hierarchical `.subckt`s too). The PDK
  is detected from the device models.
- **Two PDKs ship with the engine.** Device models and spacing rules for `sky130A` and
  `gf180mcuD` are in `WorkDir/pdk/`, so you don't need a separate PDK install.
- **Several placers.** Simulated Annealing on two layout encodings (B\*-tree, Sequence Pair),
  an exact integer-programming model (ILP, solved by HiGHS or by Gurobi with a licence), and
  particle-swarm optimization (PSO). `exhaustive` mode runs them all and keeps the best result.
- **Symmetry and structures.** Matched pairs, mirrors and common-centroid groups are found
  automatically and placed as one unit.
- **GDS export** with the PDK's pCells, net labels, and straight lines showing which pins
  connect (`--gds`).
- **Fast native kernels** (optional, Rust): about 70× faster SA, with prebuilt wheels for
  Linux, Windows and macOS on every release.
- **Machine interface.** A job file, JSON-line events, and a JSON list of all options. Tools
  such as a KLayout plugin can drive the engine through these
  ([docs/engine_contract.md](docs/engine_contract.md)).
- **Viewer.** A PyQt6 GUI to inspect placements, check spacing and export GDS.

## Installation

You need Python 3.12 or 3.13 on Linux, Windows x64 or macOS. Development and testing use
3.13.

```bash
git clone https://github.com/WolfN3r/ALDA_placementOptimizer.git
cd ALDA_placementOptimizer
python -m venv .venv
```

Activate the environment. On Linux and macOS:

```bash
source .venv/bin/activate
```

On Windows:

```bash
.venv\Scripts\activate
```

Then install the packages:

```bash
pip install -r requirements.txt             # engine
pip install -r requirements-viewer.txt      # optional: the viewer (includes the engine)
pip install -r requirements-gurobi.txt      # optional: Gurobi as ILP solver
```

The ILP runs on HiGHS, which is open source and installed by `requirements.txt`. Gurobi is
only needed if you want it; it has a free academic licence.

### Native kernels (optional)

Without them everything runs in Python and gives the same results, only slower.

- **Prebuilt:** download the `alda_native-…whl` file for your platform (`win_amd64`,
  `manylinux…x86_64`, `manylinux…aarch64` or `macosx…universal2`) from the release page,
  then run `pip install` with the path of that file.
- **From source:** you need Rust; `rustup` installs the version pinned in
  `native/rust-toolchain.toml`.

  ```bash
  pip install -r requirements-dev.txt          # maturin
  cd native && maturin develop --release       # builds and installs alda_native
  ```

The run log names the kernels in use (`Kernels: native …` or `Kernels: Python`).
`--native off` forces Python.

## Tutorial

All commands run from `WorkDir/scripts`:

```bash
cd WorkDir/scripts
```

### 1. First run: a random circuit

```bash
python main.py --num-blocks 8 --run-mode user --topology ILPTopology --optimizer ILPOptimizer --solver-preset fast
```

This generates a random 8-device sky130A netlist and places it with the ILP. The log ends
with the output file:

```text
Saved: .../WorkDir/json_files/s42_n8_py101_v01.json
```

Output names follow `s<seed>_n<devices>_py<stage>_<version>.json`. `py013` holds the
generated blocks, `py021` the hierarchy order, and `py101` the placement.

### 2. Place a real netlist and write a GDS

```bash
python main.py --netlist "../#Netlists/a11_five_transistor_ota.sp" --solver-preset fast --gds
```

- `--netlist` reads the circuit. The PDK (`sky130A` here) is picked from its device models.
- Without `--run-mode`, all placers run (`exhaustive`) and the best placement is kept.
- `--gds` also writes a GDS next to the JSON. The OTA has 5 devices, so the best placement is
  `s42_n5_py101_v01.gds`; every other placer's result gets its name appended
  (`…_PSO-PSO.gds`).
- To view it, install [KLayout](https://www.klayout.de) separately, then run
  `klayout ../json_files/s42_n5_py101_v01.gds`.

For gf180mcuD, use a gf180 netlist; nothing else changes:

```bash
python main.py --netlist "../#Netlists/gf180/gf01_opc.sp" --solver-preset fast --gds
```

### 3. Steer the result

```bash
# Prefer a wide layout (width/height 2) and weigh wire length twice as much as area
python main.py --netlist "../#Netlists/a11_five_transistor_ota.sp" --weights '{wl=2,target_ar=2}'

# Three variants of the top cell in one go: default, short wires, tall
python main.py --netlist "../#Netlists/a11_five_transistor_ota.sp" --top-runs '[{},{wl=10},{target_ar=0.5}]'

# Only parse the netlist and build the devices, no placement
python main.py --netlist "../#Netlists/a11_five_transistor_ota.sp" --stop-after generate
```

- **Windows `cmd`:** it passes single quotes literally, so write the short forms in double
  quotes instead: `--weights "{wl=2,target_ar=2}"`. PowerShell and Linux/macOS shells accept
  the commands as shown.
- Use `--solver-preset fast` for quick runs or `precise` for better layouts (default:
  `balanced`).
- `--seed` makes a run repeatable. `python main.py --help` lists every option.

### 4. Look at the placement

```bash
python ../viewer/main.py --input ../json_files/s42_n8_py101_v01.json
```

The same check without the GUI (exit 0 = clean, 1 = violations, 2 = error):

```bash
python ../viewer/main.py --input ../json_files/s42_n8_py101_v01.json --drc ../pdk/sky130A/gaps_sky130A.json
```

### 5. Drive the engine from another program

Put the options in a job file and read the events:

```json
{"netlist": "../#Netlists/a11_five_transistor_ota.sp", "solver_preset": "fast", "gds": ""}
```

```bash
python main.py --job job.json --log run.jsonl
```

- `"gds": ""` means "write a GDS under the default name"; a path instead names the file.
- Every event is one JSON line on stderr and in `run.jsonl`. The last one is `result` (with
  the file paths) or `error`.
- `python main.py --describe-options` prints every job key with its type, default and help as
  JSON, for building option dialogs.

The full interface is in [docs/engine_contract.md](docs/engine_contract.md).

## What's in this repository

| Path | Contents |
|------|----------|
| `WorkDir/scripts/` | The engine. `main.py` is the entry point; see [its README](WorkDir/scripts/README.md) for the modules |
| `WorkDir/pdk/` | The PDK data per PDK folder (`sky130A/`, `gf180mcuD/`: device models, spacing tables `gaps_<pdk>.json`, the PDK's KLayout pCells and decks) and the GDS export (`export_gds.py`) |
| `WorkDir/#Netlists/` | 61 example netlists: `a*`/`m*` (analog benchmarks), `sky*` (sky130A), `gf180/` (gf180mcuD) |
| `WorkDir/viewer/` | PyQt6 viewer (simulate, DRC, GDS export) |
| `WorkDir/myPDK/` | Settings of the random netlist generator |
| `native/` | Rust source of the optional `alda_native` kernels |
| `docs/engine_contract.md` | Interface for programs that run the engine: job keys, events, exit codes |
| `requirements*.txt` | `requirements.txt` engine · `-viewer` GUI · `-gurobi` Gurobi · `-dev` tests and native build |

Generated at run time (not in git): `WorkDir/json_files/` (placements), `WorkDir/logs/`.

## Command-line reference (main options)

| Option | Default | Meaning |
|--------|---------|---------|
| `--netlist PATH` | — | SPICE netlist; without it a random sky130A netlist of `--num-blocks` devices is generated |
| `--pdk` | from the netlist | `sky130A` or `gf180mcuD` |
| `--top NAME` | last `.subckt` | Top cell of a hierarchical netlist |
| `--run-mode` | `exhaustive` | `exhaustive` all placers, best kept · `user` the one given by `--topology`/`--optimizer` · `random` one at random |
| `--topology` / `--optimizer` | — | `BStarTopology`, `SequencePairTopology`, `ILPTopology`, `PSOTopology` / `SimulatedAnnealingOptimizer`, `ILPOptimizer`, `PSOOptimizer` |
| `--solver` | `auto` | ILP solver: `auto` (Gurobi with a full licence, else HiGHS), `highs`, `gurobi` |
| `--solver-preset` | `balanced` | `fast`, `balanced`, `precise`: time limit, gap and warm starts |
| `--weights` | — | Cost weights, e.g. `'{area=1,wl=2,target_ar=2}'` |
| `--top-runs` | — | Several top-cell placements in one run, e.g. `'[{},{wl=10}]'` |
| `--sym-mode` | `balanced` | How strictly symmetry is enforced: `matched`, `balanced`, `mirrored` |
| `--gds [FILE]` | off | Also write a GDS (`.oas`: OASIS) |
| `--output-dir` | `WorkDir/json_files` | Where the JSON files go |
| `--seed` | `42` | Random seed |
| `--job FILE` / `--log [FILE]` | — | Options from a JSON file / JSON-line events |
| `--native` | `auto` | `off` forces the Python kernels |

## Viewer

From the repository root:

```bash
pip install -r requirements-viewer.txt
python WorkDir/viewer/main.py
```

- **Tools → Simulate Circuit:** set seed, netlist, run mode and placer, then click **Run**. The
  placement opens when it is done.
- **Tools → DRC Check:** checks block spacing against `WorkDir/pdk/<pdk>/gaps_<pdk>.json`;
  click a violation to zoom to it.
- **Tools → Export GDS:** writes the placement with the PDK's own pCells. On Windows with WSL,
  **Open in KLayout (WSL)** opens the exported GDS.

Routing is not included in this version.

## Tests

From the repository root:

```bash
pip install -r requirements-dev.txt
python -m pytest WorkDir/scripts/lib/tests -q
```

The default run takes about 9 minutes and is what CI runs on Linux and Windows. Three groups
are opt-in because they are slow or need extra tools:

| Marker | What it runs | Command |
|--------|--------------|---------|
| `corpus` | Placement of every example netlist | `-m corpus` |
| `signoff` | DRC/LVS with the PDK's decks; needs the `klayout` program | `-m signoff` |
| `pdk_data` | Rebuilds the stored spacing tables `gaps_<pdk>.json` (about 35 min) | `-m pdk_data` |

## License

Apache License 2.0, see [LICENSE](LICENSE) and [NOTICE](NOTICE). The PDK files under
`WorkDir/pdk/<pdk>/` keep their own licences (`LICENSES/`, `SOURCE.txt`).
