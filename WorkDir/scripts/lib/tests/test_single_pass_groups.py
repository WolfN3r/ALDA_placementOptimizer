"""
[C] builds groups without variants (plan single_pass_device_generation.md, Phase 1).
Proposed 2026-12-02, for approval.

  [GOLD]  input and expected groups from data/golden_single_pass/<netlist>.json.gz (011 runs,
          hier-placement 3d8d8ee): hierarchy_builder.group_blocks(symmetry_constraints, blocks,
          placement_config) gives the golden groups without matching_variants / intra_spacing
          (those move to the gpdk090 back end, matching_engine.gpdk090_group_variants).
  [PLAN]  group_blocks knows no PDK: no group carries matching_variants or intra_spacing, and
          it calls none of topology_library.get_topology_rules,
          matching_engine.compute_matching_variants, spacing.compute_block_spacing; also on the
          sky130 inputs of the 012 goldens.
"""
import gzip
import importlib
import json
import sys
from pathlib import Path

import pytest

import hierarchy_builder

_GOLDEN = Path(__file__).resolve().parent / "data" / "golden_single_pass"
_BACK_END_KEYS = ("matching_variants", "intra_spacing")
_PDK_CALLS = [("topology_library", "get_topology_rules"), ("matching_engine", "compute_matching_variants"),
              ("spacing", "compute_block_spacing")]


def _gold(name: str) -> dict:
    return json.loads(gzip.decompress((_GOLDEN / f"{name}.json.gz").read_bytes()))


def _group_blocks(gold: dict) -> list:
    return hierarchy_builder.group_blocks(gold["symmetry_constraints"], gold["blocks"], gold["placement_config"])


@pytest.mark.parametrize("name", sorted(p.name.split(".")[0] for p in _GOLDEN.glob("[am]*.json.gz")))
def test_groups_equal_golden_without_variants(name):
    gold = _gold(name)
    want = [{k: v for k, v in g.items() if k not in _BACK_END_KEYS} for g in gold["groups"]]
    assert json.loads(json.dumps(_group_blocks(gold))) == want


@pytest.mark.parametrize("name", sorted(p.name.split(".")[0] for p in _GOLDEN.glob("*.json.gz")))
def test_group_blocks_knows_no_pdk(name):
    gold = _gold(name)
    codes = {getattr(importlib.import_module(m), f).__code__: f"{m}.{f}" for m, f in _PDK_CALLS}
    hits = set()

    def profile(frame, event, _arg):
        if event == "call" and frame.f_code in codes:
            hits.add(codes[frame.f_code])

    sys.setprofile(profile)
    try:
        groups = _group_blocks(gold)
    finally:
        sys.setprofile(None)
    assert not hits, f"PDK calls: {sorted(hits)}"
    assert not [g["group_id"] for g in groups if set(g) & set(_BACK_END_KEYS)]
