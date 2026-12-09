"""
Regression OPEN-061: warmup pool workers outlived a killed parent — 15 idle spawn workers (two
benchmark runs stopped from outside, 2026-12-01/02) still alive 8 days later under launchd;
cause: a SIGKILLed parent never sends the pool's stop sentinel, the workers wait on the call queue
forever (each holds the queue pipe's write end, so no EOF) and macOS has no parent-death signal.

The pool warmup_manager runs its strategies in must let its workers exit on their own once the
parent process is gone.
"""
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

LIB = Path(__file__).resolve().parents[1]
EXIT_WITHIN_S = 10.0   # watchdog polls once a second; generous for a loaded CI runner

# Child: opens the warmup pool, starts two workers, prints their pids and waits to be killed.
CHILD = """
import json, os, sys, time
sys.path.insert(0, sys.argv[1])
import warmup_manager

if __name__ == "__main__":
    pool = warmup_manager._pool(2)
    for f in [pool.submit(os.getpid) for _ in range(4)]:
        f.result()
    print(json.dumps(list(pool._processes)), flush=True)
    time.sleep(600)
"""


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


@pytest.mark.skipif(sys.platform == "win32", reason="os.kill(pid, 0) / SIGKILL semantics are POSIX")
def test_pool_workers_exit_when_parent_is_killed(tmp_path):
    script = tmp_path / "child.py"
    script.write_text(CHILD)
    parent = subprocess.Popen([sys.executable, str(script), str(LIB)], stdout=subprocess.PIPE, text=True)
    try:
        workers = json.loads(parent.stdout.readline())
        assert len(workers) == 2 and all(_alive(p) for p in workers)
    finally:
        parent.send_signal(signal.SIGKILL)
        parent.wait()

    deadline = time.monotonic() + EXIT_WITHIN_S
    while time.monotonic() < deadline and any(_alive(p) for p in workers):
        time.sleep(0.2)
    left = [p for p in workers if _alive(p)]
    for p in left:                      # don't leave orphans behind from a failing run
        os.kill(p, signal.SIGKILL)
    assert not left, f"pool workers {left} still running {EXIT_WITHIN_S} s after their parent was killed"
