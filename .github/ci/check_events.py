"""CI check of engine event logs (docs/engine_contract.md): the run ended with `result`, no
`error`, every placement run succeeded, no warmup run failed; --native: the kernels were used.
Usage: python .github/ci/check_events.py [--native] run1.jsonl [run2.jsonl ...]"""
import json
import sys


def check(path: str, native: bool) -> list:
    events = [json.loads(line) for line in open(path, encoding="utf-8") if line.startswith("{")]
    kinds = [e["event"] for e in events]
    problems = []
    if not events or events[-1]["event"] != "result":
        problems.append("last event is %r, not result" % (kinds[-1] if kinds else None))
    problems += ["error: %s" % e["msg"] for e in events if e["event"] == "error"]
    problems += ["run %s: %s %s" % (e["run_id"], e["status"], e.get("error", ""))
                 for e in events if e["event"] == "run_result" and e["status"] != "success"]
    failed = sum(e.get("runs_failed", 0) for e in events
                 if e["event"] == "stage" and e["name"] == "warmup" and e["status"] == "done")
    if failed:
        problems.append("%d warmup runs failed" % failed)
    start = next((e for e in events if e["event"] == "run_start"), {})
    if native and not start.get("placer", {}).get("native"):
        problems.append("native kernels not used")
    res = events[-1] if events else {}
    print("%s: %d events, %d runs, cost %s, %.1f s, native %s%s" % (
        path, len(events), kinds.count("run_result"), res.get("cost"), res.get("elapsed_s") or 0,
        start.get("placer", {}).get("native"), "" if not problems else " — " + "; ".join(problems)))
    return problems


if __name__ == "__main__":
    args = sys.argv[1:]
    native = "--native" in args
    bad = [p for f in args if f != "--native" for p in check(f, native)]
    sys.exit(1 if bad else 0)
