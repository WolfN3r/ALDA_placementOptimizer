"""
Export of a pCell-model PDK's placement to GDS and DRC on the host (plan pce_model_devices.md
phase 4c, tests J1–J3 approved 2026-12-15; "clean" = lib/pdk_rules, the pCell model's rule set in
pip klayout, user 2026-12-15). Written before the implementation.

Expected values:
  J1 gf180 M1.2a 0.23 (rule_decks/metal1.rb): two Metal1 boxes 0.20 apart -> one marker between
     them, 0.23 apart -> none; violations() counts the same markers.
  J2 every MOS device instance of the exported gf01 is a cell of the PDK's pCell plus one gate
     contact per finger (phase 4a landing), its bbox the footprint 013 placed (pcell.footprint).
  J3 the plan's phase 4 criterion: gf01, gf02, sky01, sky17 -> 013 -> 101 (SP) -> export --drc:
     no violation but the models' intrinsic ones.

Interface assumed:
  pdk_rules.markers(pdk, layout, cell) -> [(rule ID, pya.DBox)]
  export_gds.export_data(data, out, drc=True) for a PDK with devices_<pdk>.json -> report
  {"clean", "violations", "intrinsic", "summary"}; device instances carry property "name" (netlist)
"""
import copy
import importlib.util
import json
import random
from pathlib import Path

import klayout.db as pya
import pytest

import pcell
import pdk_cells
import pdk_rules

_SCRIPTS = Path(__file__).resolve().parents[2]
_WORKDIR = _SCRIPTS.parent
TOL = 1e-6


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


g013 = _load("g013_pce_export", _SCRIPTS / "013_deviceGenerator.py")
export_gds = _load("export_gds_pce", _WORKDIR / "pdk" / "export_gds.py")
_CACHE = {}


# --- J1 markers ---------------------------------------------------------------------------------

@pytest.mark.parametrize("gap,n", [(0.20, 1), (0.23, 0)])
def test_j1_markers(gap, n):
    ly = pya.Layout()
    ly.dbu = 0.001
    top = ly.create_cell("TOP")
    li = ly.layer(*pdk_cells._layermap("gf180mcuD")["Metal1 drawing"])
    top.shapes(li).insert(pya.DBox(0, 0, 1, 1))
    top.shapes(li).insert(pya.DBox(1 + gap, 0, 2 + gap, 1))
    m = [(r, b) for r, b in pdk_rules.markers("gf180mcuD", ly, top) if r == "M1.2a,M1.2b"]
    assert len(m) == n
    for _, b in m:
        assert b.left >= 1 - TOL and b.right <= 1 + gap + TOL
    v = pdk_rules.violations("gf180mcuD", ly, top)
    assert v.get("M1.2a,M1.2b", 0) == n


# --- J2 / J3 end to end -------------------------------------------------------------------------

def _o101():
    if "o101" not in _CACHE:
        o = _load("o101_pce_export", _SCRIPTS / "101_placementOptimizer.py")
        o.WARMUP_N_RUNS, o.USE_CONTOUR_BASELINE, o.SA_MAX_ITER, o.RUN_MODE = 0, False, 3000, ""
        o.TOPOLOGY, o.OPTIMIZER = "SequencePairTopology", "SimulatedAnnealingOptimizer"
        _CACHE["o101"] = o
    return _CACHE["o101"]


def _run(pdk, netlist, tmp_path):
    if netlist not in _CACHE:
        data = g013.run(str(_WORKDIR / "#Netlists" / netlist), 1, pdk=pdk)
        random.seed(0)
        placed = _o101().run(copy.deepcopy(data))
        out = tmp_path / (Path(netlist).stem + ".oas")
        rep = export_gds.export_data(json.loads(json.dumps(placed)), str(out), drc=True)
        _CACHE[netlist] = (data, out, rep)
    return _CACHE[netlist]


def test_j2_gf180_devices_with_landings(tmp_path):
    data, out, _ = _run("gf180mcuD", "gf180/gf01_opc.sp", tmp_path)
    m = pcell.load_pdk("gf180mcuD")
    by_inst = {b["inst"]: b for b in data["blocks"] if "error" not in b}
    ly = pya.Layout()
    ly.read(str(out))
    contact = ly.find_layer(*pdk_cells._layermap("gf180mcuD")["Contact drawing"])
    seen = 0
    for cell in ly.each_cell():
        for inst in cell.each_inst():
            name = inst.property("name")
            # a block instance in TOP carries its block's name too (approved 2026-12-15: devices only)
            if inst.property("model") is None or name not in by_inst \
                    or by_inst[name]["device_class"] not in ("nmos", "pmos"):
                continue
            b = by_inst[name]
            dev = inst.cell
            assert dev.shapes(contact).size() == b["parameters"]["pcell"]["nf"], name
            w, h = pcell.footprint(m, b["device_type"], b["parameters"]["pcell"])
            assert (dev.dbbox().width(), dev.dbbox().height()) == pytest.approx((w, h), abs=TOL), name
            seen += 1
    assert seen


J3 = [("gf180mcuD", "gf180/gf01_opc.sp"), ("gf180mcuD", "gf180/gf02_vbgen_ota.sp"),
      ("sky130A", "sky01_ota1.sp"), ("sky130A", "sky17_ex_nmos_sf_bulk_src.sp")]


@pytest.mark.parametrize("pdk,netlist", J3, ids=[n.split("/")[-1] for _, n in J3])
def test_j3_export_drc_clean(pdk, netlist, tmp_path):
    _, _, rep = _run(pdk, netlist, tmp_path)
    assert rep["clean"], rep["summary"]
