"""
Step [R] of the one-pass generator: random device sizes after grouping (plan
single_pass_device_generation.md D5; tests approved 2026-12-02; sky130A since plan
remove_gpdk090_sky130_pdkjson 6c). 013.run(..., random_sizes=True) gives every member of a group one
random (w, l, nf, m) draw and every other device its own; w, l, nf ranges and steps from the PDK's
pCell parameters (WorkDir/pdk/sky130A/devices_sky130A.json), m 1 to 4 (plan 2b assumption).

  [R1] same seed -> same sizes; another seed -> different sizes
  [R2] every member of a group has the same w, l, nf and m
  [R3] every MOS w, l, nf inside its devices_sky130A.json range and on its step; m in 1..4
  [R4] random_sizes=False is today's output (test_single_pass_golden / _devices [GOLD])
  [R5] generation_params.random_sizes is True
"""
import importlib.util
import json
from pathlib import Path

import pytest

_SCRIPTS = Path(__file__).resolve().parents[2]
_NETLISTS = _SCRIPTS.parent / "#Netlists"
_DEVICES = json.loads((_SCRIPTS.parent / "pdk" / "sky130A" / "devices_sky130A.json").read_text())["devices"]
_M_RANGE = (1, 4)                # plan remove_gpdk090_sky130_pdkjson 2b: copies of a random MOS size
_A08 = _NETLISTS / "a08_comparator1.sp"
_STEP_TOL = 1e-6

_spec = importlib.util.spec_from_file_location("g013_random", _SCRIPTS / "013_deviceGenerator.py")
g013 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(g013)

_CACHE: dict = {}


def _run(seed: int) -> dict:
    if seed not in _CACHE:
        _CACHE[seed] = g013.run(str(_A08), seed, random_sizes=True)
    return _CACHE[seed]


def _sizes(data: dict) -> dict:
    """inst -> (w, l, nf, m) of every valid block; m = the block's multiplier (1 for passives)."""
    return {b["inst"]: (b["parameters"]["width"], b["parameters"]["length"], b["parameters"].get("num_fingers"),
                        b["parameters"].get("multiplier", 1))
            for b in data["blocks"] if "error" not in b}


def _on_step(v: float, step: float) -> bool:
    return abs(v / step - round(v / step)) < _STEP_TOL / step


def test_r1_same_seed_same_sizes_other_seed_differs():
    assert _sizes(_run(7)) == _sizes(g013.run(str(_A08), 7, random_sizes=True))
    assert _sizes(_run(7)) != _sizes(_run(8))


@pytest.mark.parametrize("seed", [7, 8])
def test_r2_group_members_share_one_size(seed):
    data = _run(seed)
    by_id = {b["block_id"]: b for b in data["blocks"] if "error" not in b}
    sizes = _sizes(data)
    checked = 0
    for g in data["groups"]:
        members = {sizes[by_id[b]["inst"]] for b in g["block_ids"] if b in by_id}
        assert len(members) == 1, f"group {g['group_id']} {g['topology_type']}: {members}"
        checked += len(g["block_ids"]) > 1
    assert checked, "a08 has groups of >= 2 blocks"


@pytest.mark.parametrize("seed", [7, 8])
def test_r3_sizes_in_range_and_on_step(seed):
    checked = 0
    for b in _run(seed)["blocks"]:
        if "error" in b or "fet" not in b["device_type"]:
            continue
        params = {q["name"]: q for q in _DEVICES[b["device_type"]]["params"]}
        pcell = b["parameters"]["pcell"]
        for k in ("w", "l", "nf"):
            lo, hi = params[k]["range"]
            assert lo - _STEP_TOL <= pcell[k] <= hi + _STEP_TOL, (b["inst"], k, pcell[k])
            if params[k].get("step"):
                assert _on_step(pcell[k], params[k]["step"]), (b["inst"], k, pcell[k])
        assert _M_RANGE[0] <= b["parameters"]["multiplier"] <= _M_RANGE[1], (b["inst"], b["parameters"])
        checked += 1
    assert checked, "a08 has MOS blocks"


def test_r5_generation_params():
    assert _run(7)["generation_params"]["random_sizes"] is True
