"""
Step [R] of the one-pass generator: random device sizes after grouping (plan
single_pass_device_generation.md D5; tests approved 2026-12-02; gpdk090 only, user 2026-12-02:
pdk.json has no size ranges). 013.run(..., random_sizes=True) gives every member of a group one
random (W, L, m) draw and every other device its own; ranges and steps from
WorkDir/myPDK/generation_config.json (design_constraints, width/length step, multiplier_range).

  [R1] same seed -> same sizes; another seed -> different sizes
  [R2] every member of a group has the same W, L and m
  [R3] every size inside its design_constraints range and on its step; m even in multiplier_range
  [R4] random_sizes=False is today's output (test_single_pass_golden / _devices [GOLD])
  [R5] generation_params.random_sizes is True; a pdk.json PDK stops (no size ranges)
"""
import importlib.util
import json
from pathlib import Path

import pytest

_SCRIPTS = Path(__file__).resolve().parents[2]
_NETLISTS = _SCRIPTS.parent / "#Netlists"
_CONFIG = json.loads((_SCRIPTS.parent / "myPDK" / "generation_config.json").read_text())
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
    """inst -> (W, L, m) of every valid block; m = the block's multiplier (1 for passives)."""
    return {b["inst"]: (b["parameters"]["width"], b["parameters"]["length"], b["parameters"].get("multiplier", 1))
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
    gp, dc = _CONFIG["generation_params"], _CONFIG["design_constraints"]
    w_step, l_step = gp["width_range"]["step"], gp["length_range"]["step"]
    m_lo, m_hi = gp["multiplier_range"]["min"], gp["multiplier_range"]["max"]
    for b in _run(seed)["blocks"]:
        if "error" in b:
            continue
        rng, p = dc[b["device_type"]], b["parameters"]
        assert rng["W"]["min"] - _STEP_TOL <= p["width"] <= rng["W"]["max"] + _STEP_TOL, b["inst"]
        assert rng["L"]["min"] - _STEP_TOL <= p["length"] <= rng["L"]["max"] + _STEP_TOL, b["inst"]
        assert _on_step(p["width"], w_step) and _on_step(p["length"], l_step), (b["inst"], p)
        if b["device_type"].startswith(("nmos", "pmos")):
            assert m_lo <= p["multiplier"] <= m_hi and p["multiplier"] % 2 == 0, (b["inst"], p)


def test_r5_generation_params_and_pdkjson_stops():
    assert _run(7)["generation_params"]["random_sizes"] is True
    with pytest.raises(ValueError, match="size ranges"):
        g013.run(str(_NETLISTS / "sky01_ota1.sp"), 7, pdk="sky130", random_sizes=True)
