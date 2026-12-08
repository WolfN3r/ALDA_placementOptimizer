"""
Run events of main.py --log: one JSON line per event, read live by KLayout.

    main.py --log run.jsonl   events on stderr and appended to run.jsonl
    main.py --log             events on stderr only, no log file
    main.py                   off: event() does nothing, loggers write WorkDir/logs as before

Every line: {"t": ISO time, "event": kind, ...fields}. Kinds:
    run_start  {netlist, pdk, settings, ...}   header, before any stage runs
    stage      {name, status: start|done|failed, elapsed_s, ...}
    progress   {phase, done, total, elapsed_s, ...}  one step of a pass (characterize_pdk: a fitted
                                               model, a DRC chunk with chunk_s and fixtures)
    run_result {run_id, status, cost, error}   one per optimizer run of a placement
    log        {level, logger, msg}            logger records, INFO and above
    saved      {path}
    result     {path, cost, elapsed_s}  |  error {msg, traceback}

stderr carries the events because stdout is reserved for a JSON result (n8n, see
protect_stdout). The mode travels in environment variables, so the warmup worker
processes (multiprocessing spawn) log into the same stream and file.
"""

import json
import logging
import os
import sys
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

ENV_MODE = "ALDA_LOG"        # "stream" | "file"; unset = events off
ENV_FILE = "ALDA_LOG_FILE"   # event file in "file" mode


def setup(log_arg: str | None) -> None:
    """main.py --log: None = off, "" = stream only, else the event file (truncated)."""
    if log_arg is None:
        return
    if log_arg:
        path = Path(log_arg).resolve()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        os.environ[ENV_FILE] = str(path)
    os.environ[ENV_MODE] = "file" if log_arg else "stream"
    import log_setup
    log_setup.use_events()


def active() -> bool:
    return bool(os.environ.get(ENV_MODE))


def protect_stdout() -> None:
    """Point fd 1 at stderr for the whole run.

    Compiled solver code writes to fd 1 directly, not through sys.stdout: the HiGHS
    console log (lib/milp.py turns it off at the source), the Gurobi licence banner,
    the native kernels. Anything on fd 1 corrupts the JSON result n8n reads from
    stdout. For n8n: save os.dup(1) before this call and write the result there.
    """
    sys.stdout.flush()
    os.dup2(2, 1)


def event(kind: str, **fields) -> None:
    mode = os.environ.get(ENV_MODE)
    if not mode:
        return
    rec = {"t": datetime.now().isoformat(timespec="milliseconds"), "event": kind, **fields}
    line = (json.dumps(rec, ensure_ascii=False, default=str) + "\n").encode("utf-8")
    # os.write with O_APPEND: one write per line, so lines of parallel workers don't interleave.
    os.write(2, line)
    if mode == "file":
        fd = os.open(os.environ[ENV_FILE], os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
        try:
            os.write(fd, line)
        finally:
            os.close(fd)


@contextmanager
def stage(name: str, **fields):
    """stage start / done / failed events around a block; the yielded dict adds fields to done."""
    t0 = time.perf_counter()
    event("stage", name=name, status="start", **fields)
    extra: dict = {}
    try:
        yield extra
    except Exception as exc:
        event("stage", name=name, status="failed", elapsed_s=round(time.perf_counter() - t0, 3),
              msg=str(exc), **fields)
        raise
    event("stage", name=name, status="done", elapsed_s=round(time.perf_counter() - t0, 3),
          **fields, **extra)


class EventHandler(logging.Handler):
    """Logger records as log events."""

    def emit(self, record: logging.LogRecord) -> None:
        try:
            event("log", level=record.levelname, logger=record.name, msg=record.getMessage())
        except Exception:
            self.handleError(record)
