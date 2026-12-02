"""
021's hierarchy rounds group through 013's back end (plan single_pass_device_generation.md,
Phase 4). Proposed 2026-12-02, for approval.

  [ROUND] the hierarchical sky130 netlists (sky20, sky21, sky22) through 013 (PDK detected from
          the netlist) and 021: in every round, every group but passive_free has a variant and
          every variant has slots (export_gds.build_block iterates them, OPEN-054); no round
          group carries the gpdk090 intra spacing -0.24 um (topology_library.py).
"""
import importlib.util
from pathlib import Path

import pytest

import pdk_detect

_SCRIPTS = Path(__file__).resolve().parents[2]
_NETLISTS = _SCRIPTS.parent / "#Netlists"
GPDK_INTRA_SPACING_X = -0.24   # topology_library.py, MOS topologies


def _load(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, _SCRIPTS / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


g013 = _load("g013_entry", "013_deviceGenerator.py")
g021 = _load("g021_entry", "021_hierarchyOrder.py")


@pytest.mark.parametrize("name", ["sky20_ina_2opamp", "sky21_sar_comparator", "sky22_biquad_tt"])
def test_round_groups_built(name):
    netlist = _NETLISTS / f"{name}.sp"
    pdk, _ = pdk_detect.detect(pdk_detect.models_in(netlist), _SCRIPTS.parent / "pdk")
    rounds = g021.run(g013.run(str(netlist), 42, pdk=pdk))["hierarchy"]["rounds"]
    assert len(rounds) > 1
    bad = []
    for r in rounds:
        for g in r.get("groups", []):
            if g["topology_type"] == "passive_free":
                continue
            vs = g.get("matching_variants", [])
            if not vs or any("slots" not in v for v in vs):
                bad.append(f"{r['subckt']} group {g['group_id']} ({g['topology_type']}): no slotted variant")
            if g.get("intra_spacing", {}).get("x_um") == GPDK_INTRA_SPACING_X:
                bad.append(f"{r['subckt']} group {g['group_id']} ({g['topology_type']}): gpdk090 intra spacing")
    assert not bad, "\n".join(bad)
