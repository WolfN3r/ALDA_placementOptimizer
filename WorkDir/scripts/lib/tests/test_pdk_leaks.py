"""
No gpdk090 value may reach a sky130 run (plan pdk_rules_per_pdk.md, Phase 0).
Proposed 2026-12-01, for approval. Expected to fail until single_pass_device_generation.md
Phase 2 and pdk_rules_per_pdk.md Phases 1-3 are done; the failure lists every leak.

  [GUARD]  while generator -> 021 -> 101 (SP + SA, 3000 iterations, seed 1) runs on a sky*.sp
           netlist, every gpdk090 source is recorded (not blocked, so one run lists all):
           any file opened under WorkDir/myPDK/, any call of topology_library.get_topology_rules,
           matching_engine.compute_matching_variants, spacing._load_rules, spacing._resolve
           (the _DEFAULT_X/Y_SPACING path), from wherever they are called. Pass: no hit.
  [OUT]    012's output: no group with the gpdk090 intra spacing -0.24 µm
           (topology_library.py, every MOS topology), every matching variant has slots
           (export_gds.build_block iterates them, OPEN-054), every block has a sky130 spacing_key.
  [GAP]    every pair of spacing_keys present gets its gap from pdk.json without a gpdk090
           read and without an exception (G3, G4).

Not covered: the viewer DRC (G7) picks its rules file in a Qt dialog
(viewer/app_window.py, default myPDK/gpdk090_device_rules.json); routing (G8, out of scope).
[GUARD] runs only with `-m corpus` (slow; user 2026-12-01: for check runs during the rework).
[OUT] and [GAP] run by default on DEFAULT_NETLISTS; the other netlists only with `-m corpus`.
"""
import builtins
import functools
import importlib
import importlib.util
import io
import itertools
import os
import sys
from pathlib import Path

import pytest

import spacing

_SCRIPTS = Path(__file__).resolve().parents[2]
_WORKDIR = _SCRIPTS.parent
_NETLISTS = _WORKDIR / "#Netlists"
_MYPDK = (_WORKDIR / "myPDK").resolve()
_THIS = Path(__file__).name

GPDK_INTRA_SPACING_X = -0.24   # topology_library.py, MOS topologies
DEFAULT_NETLISTS = {"sky01_ota1", "sky21_sar_comparator", "sky22_biquad_tt"}


def _load(filename, name):
    spec = importlib.util.spec_from_file_location(name, _SCRIPTS / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


g012 = _load("012_pdkDeviceGenerator.py", "g012_leaks")


def _generate_sky130(netlist: Path) -> dict:
    """The only place that names the generator: single_pass_device_generation.md Phase 4
    changes this function (file + call) and nothing else in this test."""
    return g012.run(str(netlist), 1, pdk_name="sky130")


g021 = _load("021_hierarchyOrder.py", "g021_leaks")
o101 = _load("101_placementOptimizer.py", "o101_leaks")
o101.TOPOLOGY, o101.OPTIMIZER = "SequencePairTopology", "SimulatedAnnealingOptimizer"
o101.WARMUP_N_RUNS, o101.SA_MAX_ITER, o101.RUN_MODE = 0, 3000, ""


def _netlists():
    return [pytest.param(p, id=p.stem, marks=() if p.stem in DEFAULT_NETLISTS else pytest.mark.corpus)
            for p in sorted(_NETLISTS.glob("sky*.sp"))]


# gpdk090 sources guarded by their code object, so a call is seen however the caller
# imported the function; a source deleted by the rewrite cannot leak and is skipped.
GUARDED = [("topology_library", "get_topology_rules"), ("matching_engine", "compute_matching_variants"),
           ("spacing", "_load_rules"), ("spacing", "_resolve")]


def _caller(frame) -> str:
    """The two project frames that reached the source."""
    out = []
    while frame and len(out) < 2:
        if _WORKDIR in Path(frame.f_code.co_filename).parents and Path(frame.f_code.co_filename).name != _THIS:
            out.append(f"{Path(frame.f_code.co_filename).name}:{frame.f_lineno} {frame.f_code.co_name}")
        frame = frame.f_back
    return " <- ".join(out)


@pytest.fixture
def leaks(monkeypatch):
    """Records every gpdk090 read as (source, caller); the sources still return normally."""
    hits: set[tuple[str, str]] = set()
    real_open = builtins.open
    codes = {}
    for mod_name, fn in GUARDED:
        f = getattr(importlib.import_module(mod_name), fn, None)
        if f is not None:
            codes[f.__code__] = f"{mod_name}.{fn}"

    def guarded_open(file, *args, **kwargs):
        if isinstance(file, (str, os.PathLike)) and _MYPDK in Path(file).resolve().parents:
            hits.add((f"open myPDK/{Path(file).name}", _caller(sys._getframe(1))))
        return real_open(file, *args, **kwargs)

    def profile(frame, event, _arg):
        if event == "call" and frame.f_code in codes:
            hits.add((codes[frame.f_code], _caller(frame.f_back)))

    monkeypatch.setattr(builtins, "open", guarded_open)
    monkeypatch.setattr(io, "open", guarded_open)          # pathlib's read_text / open
    for cache in ("_rules_cache", "_lut_cache", "_wpe_lut_cache"):   # a cached load hides the read
        monkeypatch.setattr(spacing, cache, None, raising=False)
    sys.setprofile(profile)
    yield hits
    sys.setprofile(None)


def _report(hits) -> str:
    return "gpdk090 read during a sky130 run:\n" + "\n".join(f"  {s:45s} via {c}" for s, c in sorted(hits))


@functools.lru_cache(maxsize=None)
def _generate(netlist: Path) -> dict:
    return _generate_sky130(netlist)


@pytest.mark.corpus     # ~20 s per netlist (call tracing over 101): check runs only, `-m corpus`
@pytest.mark.parametrize("netlist", _netlists())
def test_guard_no_gpdk090_read_in_sky130_run(netlist, leaks):
    o101.run(g021.run(_generate_sky130(netlist)))
    assert not leaks, _report(leaks)


@pytest.mark.parametrize("netlist", _netlists())
def test_out_no_gpdk090_values_in_groups_and_blocks(netlist):
    data = _generate(netlist)
    bad = []
    for g in data["groups"]:
        if g.get("intra_spacing", {}).get("x_um") == GPDK_INTRA_SPACING_X:
            bad.append(f"group {g['group_id']} ({g.get('topology_type')}): gpdk090 intra spacing")
        if any("slots" not in v for v in g.get("matching_variants", [])):
            bad.append(f"group {g['group_id']} ({g.get('topology_type')}): variant without slots")
    for b in data["blocks"]:
        if "error" not in b and not str(b.get("spacing_key", "")).startswith("sky130:"):
            bad.append(f"block {b['block_id']} ({b.get('device_type')}): spacing_key {b.get('spacing_key')!r}")
    assert not bad, "\n".join(bad)


@pytest.mark.parametrize("netlist", _netlists())
def test_gap_every_spacing_key_pair_from_pdk_json(netlist, leaks):
    keys = sorted({b["spacing_key"] for b in _generate(netlist)["blocks"] if "spacing_key" in b})
    errors = []
    for a, b in itertools.combinations_with_replacement(keys, 2):
        try:
            spacing.compute_block_spacing({"spacing_key": a}, {"spacing_key": b})
        except Exception as exc:                                    # G4: StopIteration today
            errors.append(f"{a} / {b}: {type(exc).__name__} {exc}")
    assert not errors and not leaks, "\n".join(errors) + "\n" + (_report(leaks) if leaks else "")
