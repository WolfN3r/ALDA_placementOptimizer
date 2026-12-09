"""OPEN-060: characterize_pdk.workers() on a system with neither /proc/meminfo nor os.sysconf
(Windows) raised AttributeError, so Extract rules crashed on Windows. It must return a worker
count from what the platform offers (Windows: GlobalMemoryStatusEx; else one per core)."""
import importlib.util
import os
import sys
from pathlib import Path

_PDK_DIR = Path(__file__).resolve().parents[3] / "pdk"
sys.path.insert(0, str(_PDK_DIR))
_spec = importlib.util.spec_from_file_location("characterize_pdk_workers", _PDK_DIR / "characterize_pdk.py")
cp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cp)


def test_workers_without_proc_and_sysconf(monkeypatch):
    real_exists = os.path.exists
    monkeypatch.setattr(os.path, "exists", lambda p: False if p == "/proc/meminfo" else real_exists(p))
    monkeypatch.delattr(os, "sysconf", raising=False)
    n = cp.workers()
    assert 1 <= n <= (os.cpu_count() or 1)


def test_workers_here():
    assert 1 <= cp.workers() <= (os.cpu_count() or 1)
