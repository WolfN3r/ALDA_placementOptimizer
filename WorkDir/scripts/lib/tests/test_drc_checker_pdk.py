"""Viewer DRC uses the rules of the run's PDK (plan pdk_rules_per_pdk.md, G7 / D2).

A run with generation_params.pdk is checked against pdk/<pdk>/pdk.json gaps (one gap per
spacing_key pair, same in x and y); a run without one keeps gpdk090_device_rules.json.
Expected gaps are read by hand from WorkDir/pdk/sky130/pdk.json block_gap:
  p_ring|n_ring min 0.30 µm, p_ring|p_ring min 0.38 µm.
"""
import sys
from pathlib import Path

import pytest

_WORKDIR = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(_WORKDIR / "viewer"))

from drc_checker import load_rules, rules_path, run_drc  # noqa: E402
from json_loader import Block, PlacedBlockInfo, PlacementData, PlacementResult  # noqa: E402

_H = 2.0    # block height (µm); both blocks share the same y band unless moved


def _data(blocks: list[tuple[str, tuple[float, float, float, float]]], pdk: str | None) -> PlacementData:
    """Placement of blocks given as (spacing_key, main_bbox); block ids 1, 2, …"""
    bl, placed = [], {}
    for i, (key, bbox) in enumerate(blocks, start=1):
        bl.append(Block(block_id=i, device_type="sky130_fd_pr__nfet_01v8", parameters={},
                        variants=[], power_rail=None, spacing_key=key))
        placed[i] = PlacedBlockInfo(block_id=i, main_bbox=bbox, pins={})
    pr = PlacementResult(run_id="t", topology="", optimizer="", final_cost=0.0, area_um2=0.0,
                         hpwl_um=0.0, aspect_ratio=1.0, n_iterations=0, t_total_ms=0.0,
                         placed_blocks=placed, all_runs=[])
    return PlacementData(file_path="", generation_params={"pdk": pdk} if pdk else {},
                         technology=pdk or "gpdk090", blocks=bl, nets=[], symmetry_constraints={},
                         groups=[], placement_config={}, has_placement=True, placement_result=pr)


def _sky130_drc(data: PlacementData):
    return run_drc(data, load_rules(rules_path(data.generation_params.get("pdk"))))


# ---- choice of the rules file ---------------------------------------------------

def test_rules_path_without_pdk_is_gpdk090():
    assert rules_path(None) == _WORKDIR / "myPDK" / "gpdk090_device_rules.json"


def test_rules_path_of_a_pdk_run_is_its_pdk_json():
    assert rules_path("sky130") == _WORKDIR / "pdk" / "sky130" / "pdk.json"


def test_gpdk090_rules_still_load():
    rules = load_rules(rules_path(None))
    assert rules.between_topologies       # gpdk090 path unchanged


# ---- checks with the PDK gaps ---------------------------------------------------

def test_gap_below_block_gap_is_a_violation():
    # p_ring|n_ring needs 0.30 µm; side by side in x, 0.25 µm apart
    data = _data([("sky130:p_ring", (0.0, 0.0, 5.0, _H)),
                  ("sky130:n_ring", (5.25, 0.0, 10.0, _H))], "sky130")
    v = _sky130_drc(data)
    assert len(v) == 1
    assert (v[0].bid_a, v[0].bid_b, v[0].category) == (1, 2, "block_gap")
    assert v[0].required == pytest.approx(0.30)
    assert v[0].actual == pytest.approx(0.25)


def test_gap_equal_to_block_gap_is_clean():
    data = _data([("sky130:p_ring", (0.0, 0.0, 5.0, _H)),
                  ("sky130:n_ring", (5.30, 0.0, 10.0, _H))], "sky130")
    assert _sky130_drc(data) == []


def test_gap_in_y_uses_the_same_value():
    # p_ring|p_ring needs 0.38 µm; stacked in y, 0.30 µm apart
    data = _data([("sky130:p_ring", (0.0, 0.0, 5.0, _H)),
                  ("sky130:p_ring", (0.0, _H + 0.30, 5.0, 2 * _H + 0.30))], "sky130")
    v = _sky130_drc(data)
    assert len(v) == 1
    assert v[0].category == "block_gap"
    assert v[0].required == pytest.approx(0.38)
    assert v[0].actual == pytest.approx(0.30)


def test_diagonal_pair_is_skipped():
    # gap 0.1 µm in x and in y: no facing edges (decision 2026-12-02: skip, as spacing.py)
    data = _data([("sky130:p_ring", (0.0, 0.0, 5.0, _H)),
                  ("sky130:n_ring", (5.1, _H + 0.1, 10.0, 2 * _H + 0.1))], "sky130")
    assert _sky130_drc(data) == []


def test_physical_overlap_is_reported():
    data = _data([("sky130:p_ring", (0.0, 0.0, 5.0, _H)),
                  ("sky130:n_ring", (4.0, 0.5, 10.0, _H + 0.5))], "sky130")
    v = _sky130_drc(data)
    assert {x.category for x in v} == {"physical_overlap"}
    assert len(v) == 2
