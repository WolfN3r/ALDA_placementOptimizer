"""
main.py --describe-options `run_options`: the keys one --top-runs run may set (top_runs.PARAMS) with
label, help, unit and default, for the KLayout plugin's Runs table (plan klayout_plugin/02 step 11,
P13 E1); and the job key `placer_map` as an inline JSON object, not only a file path.
"""
import argparse
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

import top_runs

_SCRIPTS = Path(__file__).resolve().parents[2]
_MAIN = _SCRIPTS / "main.py"
_FROM_GLOBAL_JOB = set(top_runs.PARAMS) - {"area", "wl", "ar", "target_ar", "ar_tol", "warmup_strategy"}


def _load(filename, name):
    spec = importlib.util.spec_from_file_location(name, _SCRIPTS / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def run_options():
    p = subprocess.run([sys.executable, str(_MAIN), "--describe-options"], capture_output=True, text=True,
                       encoding="utf-8", timeout=30)
    assert p.returncode == 0, p.stderr
    data = json.loads(p.stdout)
    assert data["schema"] == 1                      # a new field keeps the schema (engine_contract.md)
    return data["run_options"]


def test_every_run_key_is_listed_in_order(run_options):
    assert [o["key"] for o in run_options] == list(top_runs.PARAMS)


def test_kind_bounds_and_choices_are_the_parsers(run_options):
    for o in run_options:
        p = top_runs.PARAMS[o["key"]]
        if p.kind == "name":
            assert o["kind"] == "choice" and o["choices"] == list(p.choices), o
        else:
            assert o["kind"] == p.kind and o["low"] == p.low and o["low_open"] == p.low_open, o
            assert "choices" not in o, o


def test_label_help_unit_are_text(run_options):
    for o in run_options:
        assert isinstance(o["label"], str) and o["label"], o
        assert isinstance(o["help"], str) and o["help"], o
        assert isinstance(o["unit"], str), o


def test_defaults_are_the_engine_constants(run_options):
    opt = _load("101_placementOptimizer.py", "opt_run_options")
    defaults = {o["key"]: o["default"] for o in run_options}
    for key in ("area", "wl", "ar", "target_ar", "ar_tol"):
        assert defaults[key] == opt.WEIGHTS[key], key
    assert defaults["warmup_strategy"] == opt.WARMUP_STRATEGY
    # the rest comes from the global job (seed, solver, preset → warmup runs, …): no fixed default
    assert all(defaults[k] is None for k in _FROM_GLOBAL_JOB), defaults


def test_defaults_are_accepted_by_a_run(run_options):
    run = {o["key"]: o["default"] for o in run_options if o["default"] is not None}
    assert top_runs.expand([run]) == [{top_runs.TOP: run}]


# --- placer_map inline -------------------------------------------------------------------------

def _configured(tmp_path, placer_map):
    main = _load("main.py", "main_run_options")
    parser = main.build_parser()
    job = tmp_path / "job.json"
    job.write_text(json.dumps({"placer_map": placer_map}), encoding="utf-8")
    sys_argv = sys.argv
    sys.argv = ["main.py"]
    try:
        main._apply_job(parser, str(job))
        args = parser.parse_args([])
    finally:
        sys.argv = sys_argv
    opt = _load("101_placementOptimizer.py", "opt_placer_map")
    main._configure_optimizer(opt, args)
    return opt


def test_placer_map_inline_object_in_the_job(tmp_path):
    entry = {"comp_core": {"weights": {"wl": 2}, "topology": "BStarTopology",
                           "optimizer": "SimulatedAnnealingOptimizer"}}
    assert _configured(tmp_path, entry).PLACER_MAP == entry


def test_placer_map_file_path_still_works(tmp_path):
    entry = {"comp_core": {"weights": {"ar": 0.5}}}
    path = tmp_path / "map.json"
    path.write_text(json.dumps(entry), encoding="utf-8")
    assert _configured(tmp_path, str(path)).PLACER_MAP == entry


def test_placer_map_inline_bad_entry_is_rejected(tmp_path):
    with pytest.raises(KeyError):
        _configured(tmp_path, {"comp_core": {"colour": "red"}})
