"""
export_gds — the `sizes` property of a device follows the variant's nf x M split
(plan nf_m_split.md T6, approved 2026-12-14). Written before the implementation (fail first).

Sources of expected values (never the code under test), all by hand:
  [RULE] plan nf_m_split.md §1: W' = nf' * W / nf, M' from the split; L unchanged
  [PLAN] §2: a lone variant records split {"nf", "multiplier", "W"}, a group variant
         {"nf", "copies": {block_id: M'}}; no split -> the netlist's values

Interface assumed: export_gds._device_props(blk, sym, variant).
"""
import importlib.util
from pathlib import Path

import pytest

_WORKDIR = Path(__file__).resolve().parents[3]


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


export_gds = _load("export_gds_split", _WORKDIR / "pdk" / "export_gds.py")
TOL = 1e-6


def _blk(W, L, nf, m):
    return {"block_id": 0, "inst": "XM9", "device_type": "sky130_fd_pr__nfet_01v8_lvt",
            "parameters": {"width": W, "length": L, "num_fingers": nf, "multiplier": m},
            "terminals": {"drain": "out", "gate": "vb", "source": "VSS", "bulk": "VSS"}}


def _sizes(blk, variant):
    s = export_gds._device_props(blk, None, variant)["sizes"]
    return {k: pytest.approx(v, abs=TOL) for k, v in s.items()}


def test_t6_no_split_keeps_netlist_sizes():
    """[PLAN] no split -> the netlist's W, L, nf, m."""
    assert _sizes(_blk(3.48, 1.93, 1, 32), {}) == {"W": 3.48, "L": 1.93, "nf": 1, "m": 32}


def test_t6_lone_split_sizes():
    """[RULE] 1 x 32 at W 3.48 split to (8, 4): W 27.84, nf 8, m 4."""
    v = {"split": {"nf": 8, "multiplier": 4, "W": 27.84}}
    assert _sizes(_blk(3.48, 1.93, 1, 32), v) == {"W": 27.84, "L": 1.93, "nf": 8, "m": 4}


def test_t6_group_split_sizes():
    """[RULE] 4 x 4 at W 8.0 split to nf' 2, M' 8: W 2 * 8.0 / 4 = 4.0."""
    v = {"split": {"nf": 2, "copies": {0: 8, 1: 8}}}
    assert _sizes(_blk(8.0, 0.5, 4, 4), v) == {"W": 4.0, "L": 0.5, "nf": 2, "m": 8}
