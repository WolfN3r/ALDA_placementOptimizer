"""
main.py --describe-options: the job keys as one JSON object on stdout (docs/engine_contract.md §1,
Option list), for the KLayout plugin's option picker. No PDK, PCells, Gurobi or network needed.
"""
import importlib.util
import json
import re
import subprocess
import sys
import time
from pathlib import Path

import pytest

_SCRIPTS = Path(__file__).resolve().parents[2]
_MAIN = _SCRIPTS / "main.py"
_WORKDIR = _SCRIPTS.parent
_NOT_JOB_KEYS = {"help", "job", "log", "describe_options"}

# Long flags of main.py before this change (78dbc29), + --describe-options
_FLAGS = {"--seed", "--num-blocks", "--netlist", "--run-mode", "--topology", "--optimizer", "--version",
          "--route", "--sym-mode", "--random-sizes", "--finger-split", "--top", "--stop-after", "--pdk",
          "--gds", "--drop-unknown", "--params", "--warmup-strategy", "--warmup-n-runs",
          "--warmup-visualize", "--save-cost-trace", "--placer-map", "--weights", "--top-runs", "--solver",
          "--solver-preset", "--native", "--output-dir", "--job", "--log", "--help", "--describe-options"}


@pytest.fixture(scope="module")
def main():
    spec = importlib.util.spec_from_file_location("main_describe", _MAIN)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _describe(*extra, cwd=None):
    t0 = time.perf_counter()
    p = subprocess.run([sys.executable, str(_MAIN), "--describe-options", *extra],
                       capture_output=True, text=True, encoding="utf-8", cwd=cwd, timeout=30)
    return p, time.perf_counter() - t0


@pytest.fixture(scope="module")
def described():
    p, dt = _describe()
    print(f"--describe-options: {dt:.2f} s")
    assert p.returncode == 0, p.stderr
    return json.loads(p.stdout), p, dt


def _options(described):
    return {o["key"]: o for o in described[0]["options"]}


def test_subprocess_prints_one_json_object_fast(described):
    data, p, dt = described
    assert p.stdout.strip().count("\n") == 0                       # one line, one object
    assert {"schema", "program", "engine_version", "engine_commit", "options"} <= data.keys()
    assert data["schema"] == 1 and data["program"] == "main.py"
    assert p.stderr == ""                                          # no events, no traceback
    assert dt < 2.0


def _snapshot(folder: Path) -> dict:
    if not folder.exists():
        return {}
    return {str(f): (f.stat().st_size, f.stat().st_mtime_ns) for f in folder.rglob("*")}


def test_no_side_effects(tmp_path):
    before = {d: _snapshot(_WORKDIR / d) for d in ("logs", "json_files")}
    p, _ = _describe("--output-dir", str(tmp_path / "out"), "--log", "x.jsonl", cwd=tmp_path)
    assert p.returncode == 0, p.stderr
    assert list(tmp_path.iterdir()) == []
    assert {d: _snapshot(_WORKDIR / d) for d in before} == before


def test_every_parser_dest_is_listed(main, described):
    dests = {a.dest for a in main.build_parser()._actions} - _NOT_JOB_KEYS
    assert [o["key"] for o in described[0]["options"]] == [
        a.dest for a in main.build_parser()._actions if a.dest in dests]   # complete, in parser order


def test_kinds(described):
    o = _options(described)
    assert o["seed"]["kind"] == "int"
    assert o["route"]["kind"] == "bool"
    assert o["sym_mode"]["kind"] == "choice" and o["sym_mode"]["choices"] == ["matched", "balanced", "mirrored"]
    assert o["weights"]["kind"] == "json"
    assert o["params"]["kind"] == "path" and o["params"]["list"] is True and o["params"]["default"] == []
    assert o["gds"]["optional_value"] is True and o["gds"]["const"] == "" and o["gds"]["default"] is None
    assert o["solver_preset"]["kind"] == "choice" and "" in o["solver_preset"]["choices"]
    assert all(not v["list"] for k, v in o.items() if k != "params")


def test_defaults_are_accepted_back(main, described, tmp_path):
    job = {o["key"]: o["default"] for o in described[0]["options"] if o["default"] is not None}
    path = tmp_path / "job.json"
    path.write_text(json.dumps(job), encoding="utf-8")
    parser = main.build_parser()
    main._apply_job(parser, str(path))
    assert parser.parse_args([]) == main.build_parser().parse_args([])


def test_help_is_expanded(described):
    assert all("%(" not in o["help"] for o in described[0]["options"])
    assert _options(described)["seed"]["help"] == "Random seed (default: 42)"


def test_other_flags_are_ignored(described):
    p, _ = _describe("--seed", "7", "--job", "missing.json")
    assert p.returncode == 0, p.stderr
    out, ref = json.loads(p.stdout), described[0]
    assert out == ref


def test_help_lists_the_same_flags():
    p = subprocess.run([sys.executable, str(_MAIN), "--help"], capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert p.returncode == 0
    assert set(re.findall(r"^  (?:-\w, )?(--[\w-]+)", p.stdout, re.M)) == _FLAGS   # option lines


@pytest.mark.parametrize("key", ["no_such_key", "describe_options"])
def test_unknown_job_key_still_exits_2(main, tmp_path, key):
    path = tmp_path / "job.json"
    path.write_text(json.dumps({key: True}), encoding="utf-8")
    with pytest.raises(SystemExit) as e:
        main._apply_job(main.build_parser(), str(path))
    assert e.value.code == 2
