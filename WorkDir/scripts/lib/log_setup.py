"""
Shared logging utility for ALDA placement optimizer scripts.

Usage in every script:
    from lib.log_setup import get_logger
    DEBUG = False          # flip to True to see debug output in stderr
    logger = get_logger(__name__, DEBUG)

Log files land in  <WorkDir>/logs/<script_name>.log
With main.py --log (lib/run_log.py) records go to the run's event stream instead.
"""

import logging
import sys
from pathlib import Path

_LOG_DIR = Path(__file__).parent.parent.parent / "logs"
_FMT = logging.Formatter("%(asctime)s [%(levelname)-8s] %(name)s: %(message)s",
                          datefmt="%Y-%m-%d %H:%M:%S")
_DEBUG: dict = {}   # logger name -> debug flag, for use_events()


class _LazyFileHandler(logging.FileHandler):
    """Creates the log folder and file on the first record, so an import leaves no empty files."""
    def _open(self):
        Path(self.baseFilename).parent.mkdir(parents=True, exist_ok=True)
        return super()._open()


def get_logger(name: str, debug: bool = False) -> logging.Logger:
    """
    Return a logger that always writes DEBUG+ to a file and optionally
    mirrors DEBUG+ to stderr when debug=True (WARNING+ otherwise).
    stdout is never touched — it belongs to the n8n JSON protocol.
    """
    stem = name.replace(".", "_").replace("\\", "_").replace("/", "_")
    if stem == "__main__":
        stem = Path(sys.argv[0]).stem

    logger = logging.getLogger(name)
    if logger.handlers:
        return logger
    logger.setLevel(logging.DEBUG)
    _DEBUG[name] = debug
    _add_handlers(logger, stem, debug)
    return logger


def use_events() -> None:
    """Switch the loggers created so far to run events (lib/run_log.setup)."""
    for name, debug in _DEBUG.items():
        logger = logging.getLogger(name)
        for h in list(logger.handlers):
            logger.removeHandler(h)
            h.close()
        _add_handlers(logger, "", debug)


def _add_handlers(logger: logging.Logger, stem: str, debug: bool) -> None:
    import run_log
    if run_log.active():
        eh = run_log.EventHandler()
        eh.setLevel(logging.DEBUG if debug else logging.INFO)
        logger.addHandler(eh)
        return

    fh = _LazyFileHandler(_LOG_DIR / f"{stem}.log", encoding="utf-8", delay=True)
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(_FMT)
    logger.addHandler(fh)

    sh = logging.StreamHandler(sys.stderr)
    sh.setLevel(logging.DEBUG if debug else logging.WARNING)
    sh.setFormatter(_FMT)
    logger.addHandler(sh)
