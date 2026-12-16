"""
Spacing of mixed N/P blocks (digital proximity composites): the worst case over
the member spacing keys. Expected values from pdk/sky130A/gaps_sky130A.json block_gap (x = y):
  p_ring|p_ring 0.38 (psdm.1)   p_ring|n_ring 0.30 (m3.2)   n_ring|n_ring 1.27 (nwell.2a)
nmos and the poly resistor (res_high_po) sit in a p-ring, pmos in an n-ring.
"""
import pytest

from hierarchy_builder import build_composite_blocks
from spacing import compute_block_spacing, is_wpe_pair

MIXED = {"spacing_key": "sky130A:p_ring+sky130A:n_ring"}


def test_mixed_vs_pmos_takes_the_pmos_well_rule():
    # nmos–pmos 0.30 vs pmos–pmos 1.27 → 1.27
    sp = compute_block_spacing(MIXED, {"spacing_key": "sky130A:n_ring"})
    assert (sp.x_spacing, sp.y_spacing) == pytest.approx((1.27, 1.27))
    assert is_wpe_pair(MIXED, {"spacing_key": "sky130A:n_ring"})


def test_mixed_vs_resistor():
    # res–nmos 0.38 (both p-ring) vs res–pmos 0.30 → 0.38
    sp = compute_block_spacing({"spacing_key": "sky130A:p_ring"}, MIXED)
    assert (sp.x_spacing, sp.y_spacing) == pytest.approx((0.38, 0.38))


def test_inverter_composite_lists_both_device_types():
    group = {"group_id": 0, "topology_type": "inverter", "block_ids": [1, 2],
             "matching_variants": [{"width_um": 1.0, "height_um": 2.0}]}
    blocks = {1: {"device_type": "nmos_rvt"}, 2: {"device_type": "pmos_rvt"}}
    [comp], _ = build_composite_blocks([group], blocks)
    assert comp["device_type"] == "nmos_rvt+pmos_rvt"
