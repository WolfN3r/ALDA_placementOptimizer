"""
pdk_model.load and export_gds.draw_ring (plan pce_model_devices.md phase 3d, tests D1–D5 approved
2026-12-14). Written before the implementation.

Expected values:
  [OLD]  WorkDir/pdk/sky130/pdk.json (today's characterisation): device_group per model
  [RING] hand values of test_pdk_rings.py: grw_min sky130 0.23, gf180 0.36; implant enclosure of the
         tap n/psdm.5b 0.125 (sky130), 0.16 (gf180, draw_fet.py); fills difftap.10 0.18,
         DF.4d_MV 0.16, DV.6 0.24. Layer numbers: sky130A.layermap nwell 64/20, tap 65/44.
  [FLOOR] characterize.json structure_gap_min: hvi.5 0.70 for n_ring|p_ring_hv (user 2026-12-14)
  gf180 device_group (user 2026-12-14): 03v3 LV, 05v0/06v0 and nvt HV, all others passive.
Footprint of a ring (bbox of tap band + implant), linear in IW and GRW:
  w = IW + 2 GRW + 2 tap_inset; at IW 2, GRW 0.23, tap_inset 0.125: 2 + 0.46 + 0.25 = 2.71.

Interface assumed:
  pdk_model.load(pdk) -> {"pdk", "grid", "devices": {m: {"class", "device_group", "ring",
      "merge_layers": [[layer, datatype]], "clearance", "gap" (ringed)}}, "guard_rings": {kind:
      {"generator": "pdk_rings", "grw_min", "tap_inset", "fill": [{"name", "layer", "enclosure"}],
      "footprint": {"w"|"h"|"x0"|"y0": {"1"|"IW"|"IL"|"GRW": coefficient}}, "for_class"}},
      "structure_gap", "block_gap" (scan dicts, hand floors applied to "min"), "intrinsic_violations"}
  export_gds.draw_ring(ly, cell, cells, pdk, ring) -> instance; ring = {"ring", "grw", "opening":
      {"x_min", "y_min", "x_max", "y_max"}} as structure_placer writes it.
"""
import importlib.util
import json
import sys
from pathlib import Path

import pya
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pcell                 # noqa: E402
import pdk_cells             # noqa: E402
import pdk_model             # noqa: E402

_WORKDIR = Path(__file__).resolve().parents[3]


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


export_gds = _load("export_gds_rings", _WORKDIR / "pdk" / "export_gds.py")
PDKS = ["sky130A", "gf180mcuD"]


@pytest.mark.parametrize("pdk", PDKS)
def test_d1_every_device_loads(pdk):
    m = pdk_model.load(pdk)
    names = json.loads((pdk_cells.PDK_DIR / pdk / f"devices_{pdk}.json").read_text())["devices"]
    assert set(m["devices"]) == set(names)
    for d in m["devices"].values():
        assert d["class"] and d["device_group"] in ("LV", "HV", "passive")
        assert all(isinstance(x, list) and len(x) == 2 for x in d["merge_layers"])


@pytest.mark.parametrize("pdk,model,group", [
    ("sky130A", "sky130_fd_pr__nfet_01v8", "LV"), ("sky130A", "sky130_fd_pr__nfet_g5v0d10v5", "HV"),
    ("sky130A", "sky130_fd_pr__res_xhigh_po_0p35", "passive"), ("gf180mcuD", "nfet_03v3", "LV"),
    ("gf180mcuD", "nfet_06v0", "HV"), ("gf180mcuD", "ppolyf_u", "passive")])
def test_d2_device_group_hand(pdk, model, group):
    assert pdk_model.load(pdk)["devices"][model]["device_group"] == group


def test_d2_sky130_device_group_as_today():
    new, old = pdk_model.load("sky130A")["devices"], pcell.load_pdk("sky130")["devices"]
    both = set(new) & set(old)
    assert both
    assert {m: new[m]["device_group"] for m in both} == {m: old[m]["device_group"] for m in both}


def _fill(r: dict) -> dict:
    return {f["name"]: (f["layer"], pytest.approx(f["enclosure"])) for f in r["fill"]}


def test_d3_rings_hand():
    sky, gf = pdk_model.load("sky130A")["guard_rings"], pdk_model.load("gf180mcuD")["guard_rings"]
    assert sky["p_ring"]["generator"] == "pdk_rings"
    assert sky["p_ring"]["grw_min"] == pytest.approx(0.23)
    assert sky["p_ring"]["tap_inset"] == pytest.approx(0.125)
    assert sky["p_ring"]["fill"] == []
    assert _fill(sky["n_ring"]) == {"nwell": ([64, 20], pytest.approx(0.18))}
    assert gf["n_ring_mv"]["grw_min"] == pytest.approx(0.36)
    assert gf["n_ring_mv"]["tap_inset"] == pytest.approx(0.16)
    lm = pdk_cells._layermap("gf180mcuD")
    assert _fill(gf["n_ring_mv"]) == {"Nwell": (list(lm["Nwell drawing"]), pytest.approx(0.16)),
                                      "Dualgate": (list(lm["Dualgate drawing"]), pytest.approx(0.24))}
    fp = sky["p_ring"]["footprint"]
    env = {"IW": 2.0, "IL": 3.0, "GRW": 0.23}
    assert pcell._linear(fp["w"], env) == pytest.approx(2.71)
    assert pcell._linear(fp["x0"], env) == pytest.approx(-0.355)


def test_d4_hand_floors():
    m = pdk_model.load("sky130A")
    gaps = json.loads((pdk_cells.PDK_DIR / "sky130A" / "gaps_sky130A.json").read_text())
    for sec in ("structure_gap", "block_gap"):
        assert m[sec]["n_ring|p_ring_hv"]["min"] == pytest.approx(0.70)
        assert m[sec]["p_ring|p_ring"]["min"] == pytest.approx(gaps[sec]["p_ring|p_ring"]["min"])


def test_d5_export_draws_generated_ring():
    pdk = pdk_model.load("sky130A")
    ly = pya.Layout()
    ly.dbu = 0.001
    cell = ly.create_cell("BLOCK")
    ring = {"ring": "p_ring", "grw": 0.23, "opening": {"x_min": 0.0, "y_min": 0.0, "x_max": 2.0, "y_max": 3.0}}
    inst = export_gds.draw_ring(ly, cell, None, pdk, ring)
    assert len(list(cell.each_inst())) == 1
    assert inst.property("ring") == "p_ring"
    assert float(inst.property("grw")) == pytest.approx(0.23)
    tap = pya.Region(cell.begin_shapes_rec(ly.layer(65, 44))).merged()
    band = (pya.Region(pya.DBox(-0.23, -0.23, 2.23, 3.23).to_itype(0.001))
            - pya.Region(pya.DBox(0, 0, 2, 3).to_itype(0.001)))
    assert (tap ^ band).is_empty()
