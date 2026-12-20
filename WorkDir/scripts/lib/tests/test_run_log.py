"""
Smoke tests of main.py --job / --log (lib/run_log.py; plan klayout_plugin/P06 step 1, user asked
for them 2026-12-04): stdout stays empty (reserved for n8n), every stderr line is a JSON event,
stages report start and done, the run ends with result or error.
"""
import json
import subprocess
import sys
from pathlib import Path

_MAIN = Path(__file__).resolve().parents[2] / "main.py"
# seed 5: ~12 s a run; seed 3 draws a 4.5 mm wide canvas whose pin ILP runs into its 60 s limit
_JOB = {"num_blocks": 4, "seed": 5, "run_mode": "user", "topology": "ILPTopology",
        "optimizer": "ILPOptimizer", "solver": "highs", "solver_preset": "fast", "warmup_n_runs": 0}


def _main(tmp_path, *args, job=None):
    job_path = tmp_path / "job.json"
    job_path.write_text(json.dumps({**_JOB, "output_dir": str(tmp_path / "out"), **(job or {})}))
    return subprocess.run([sys.executable, str(_MAIN), "--job", str(job_path), *args],
                          capture_output=True, text=True, encoding="utf-8", timeout=300)


def _events(text):
    return [json.loads(line) for line in text.splitlines()]


def _stages(events):
    return [(e["name"], e["status"]) for e in events if e["event"] == "stage"]


def test_log_file_gets_the_same_events_as_stderr(tmp_path):
    log = tmp_path / "out" / "run.jsonl"
    p = _main(tmp_path, "--log", str(log), "--seed", "7")
    assert p.returncode == 0, p.stderr
    assert p.stdout == ""
    events = _events(p.stderr)
    assert _events(log.read_text(encoding="utf-8")) == events
    assert all("t" in e for e in events)
    start = next(e for e in events if e["event"] == "run_start")
    assert start["settings"]["seed"] == 7                   # command line wins over the job file
    assert start["settings"]["solver_preset"] == "fast"      # job file value
    assert start["placer"]["solver"] == "highs"
    assert _stages(events) == [("generate", "start"), ("generate", "done"), ("hierarchy", "start"),
                               ("hierarchy", "done"), ("place", "start"), ("ilp", "start"),
                               ("ilp", "done"), ("place", "done")]
    assert events.index(start) < next(i for i, e in enumerate(events) if e["event"] == "stage")
    result = events[-1]
    assert result["event"] == "result" and result["cost"] > 0
    assert Path(result["path"]).parent == tmp_path / "out"


def test_log_without_file_streams_only(tmp_path):
    p = _main(tmp_path, "--log")
    assert p.returncode == 0, p.stderr
    assert p.stdout == ""
    events = _events(p.stderr)
    assert events[-1]["event"] == "result"
    assert not list(tmp_path.rglob("*.jsonl"))


def test_without_log_no_events(tmp_path):
    p = _main(tmp_path)
    assert p.returncode == 0, p.stderr
    assert p.stdout == ""
    assert "Saved:" in p.stderr and '"event"' not in p.stderr


def test_failure_ends_with_error_event(tmp_path):
    p = _main(tmp_path, "--log", job={"netlist": str(tmp_path / "missing.sp")})
    assert p.returncode == 1
    assert p.stdout == ""
    last = _events(p.stderr)[-1]
    assert last["event"] == "error" and "missing.sp" in last["msg"]


def test_unknown_job_key_is_refused(tmp_path):
    p = _main(tmp_path, job={"solver_prest": "fast"})
    assert p.returncode == 2 and "solver_prest" in p.stderr
