"""
pcell backed by device_sizes for pCell-model PDKs, and 013's back end for them (plan
pce_model_devices.md phase 2b, tests F1–F5 approved 2026-12-14; F6 = the existing suite). Written
before the implementation.

Expected values:
  F1 the phase 2a hand values (test_device_sizes.py T1, T2; netlist_<pdk>.toml relations).
  F2 the bbox of the PDK's own pCell, drawn here through the PDK library with pya (pCell values:
     the model's defaults in devices_<pdk>.json, the selector, the fixed values, the sized params).
  F3 counts from the pCells: sky130 nfet nf 2 has 3 S/D columns (S D S) and a gate contact per
     finger; the gf180 MIM cap one plate per terminal (metal4, metal5).
  F4 every device of the test netlists (#Netlists/sky*.sp, #Netlists/gf180/gf0*.sp) is a block with
     variants, or a block whose "error" names why; no structures in phase 2b.
  F5 Q9 (user 2026-12-14): random sizes vary W, L, M, nf; w, l, nf inside the device's range in
     devices_<pdk>.json, on its step; M 1..4 (assumption stated in the proposal).

Interface assumed:
  pcell.load_pdk(pdk) for a folder with devices_<pdk>.json -> pdk_model.load(pdk), "source": "pce"
  pcell.pcell_params / footprint / pin_rects as for pdk.json PDKs; pcell.origin(pdk, model, params)
  -> (x0, y0); pcell.pin_groups(pdk, model, params) -> {group: layer}
  013 run(netlist, seed, pdk="sky130A" | "gf180mcuD", random_sizes=...) through lib/backend_pce
"""
import importlib.util
import json
import math
import sys
from pathlib import Path

import klayout.db as pya
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pcell                 # noqa: E402
import pdk_cells             # noqa: E402
import pdk_contacts          # noqa: E402

_WORKDIR = Path(__file__).resolve().parents[3]
_NETLISTS = _WORKDIR / "#Netlists"
TOL = 1e-6


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


gen013 = _load("gen013_pce", _WORKDIR / "scripts" / "013_deviceGenerator.py")


# --- F1 netlist values -> layout params ------------------------------------------------------

@pytest.mark.parametrize("pdk,model,values,want", [
    ("sky130A", "sky130_fd_pr__nfet_01v8", {"W": 2, "L": 0.15, "nf": 2}, {"w": 1.0, "l": 0.15, "nf": 2}),
    ("gf180mcuD", "nfet_03v3", {"W": 7.2e-6, "L": 9.6e-6, "nf": 1, "m": 2}, {"w": 7.2, "l": 9.6, "nf": 1})])
def test_f1_pcell_params(pdk, model, values, want):
    p = pcell.pcell_params(pcell.load_pdk(pdk), model, values)
    assert {k: p[k] for k in want} == pytest.approx(want)


# --- F2 footprint and origin = the PDK pCell's own bbox --------------------------------------

def _pcell_bbox(pdk: str, device: str, params: dict) -> tuple:
    doc = pdk_cells.load_devices(pdk)
    e = doc["devices"][device]
    values = {p.get("pcell_name", p["name"]): p["default"] for p in e["params"] if not p.get("swaps_terminals")}
    values.update({next((p.get("pcell_name", k) for p in e["params"] if p["name"] == k), k): v for k, v in params.items()})
    values.update({**e["selector"], **e["fixed"]})
    lib = pdk_cells.load_library(pdk_cells.PDK_DIR / pdk, doc)
    ly = pya.Layout()
    ly.dbu = lib.layout().dbu
    cell = ly.create_cell(e["pcell"], doc["library"], values)
    b = cell.dbbox()
    return b.left, b.bottom, b.right, b.top


F2 = [("sky130A", "sky130_fd_pr__nfet_01v8", {"W": 2, "L": 0.15, "nf": 2}),
      ("sky130A", "sky130_fd_pr__res_xhigh_po_0p35", {"L": 10}),
      ("sky130A", "sky130_fd_pr__model__cap_mim", {"W": 10, "L": 10}),
      ("gf180mcuD", "nfet_03v3", {"W": 2e-6, "L": 0.5e-6, "nf": 2}),
      ("gf180mcuD", "ppolyf_u_1k", {"r_width": 1e-6, "r_length": 25e-6}),
      ("gf180mcuD", "cap_mim_2f0_m4m5_noshield", {"c_width": 10e-6, "c_length": 10e-6})]


# gf180 gate landing (phase 4a): its poly pad top = finger end (COMP top w + PL extension 0.22,
# test_pdk_cells) + dy (scanned) + contact 0.22 + CO.3 0.07
LANDING = {"nfet_03v3": 0.22 + 0.22 + 0.07}


@pytest.mark.parametrize("pdk,model,values", F2)
def test_f2_footprint_and_origin(pdk, model, values):
    m = pcell.load_pdk(pdk)
    p = pcell.pcell_params(m, model, values)
    x0, y0, x1, y1 = _pcell_bbox(pdk, model, p)
    if model in LANDING:        # phase 4a gate landing above the fingers (approved 2026-12-15)
        y1 = max(y1, p["w"] + LANDING[model] + pdk_contacts._scanned(pdk)[model])
    assert pcell.footprint(m, model, p) == pytest.approx((x1 - x0, y1 - y0), abs=TOL)
    assert pcell.origin(m, model, p) == pytest.approx((x0, y0), abs=TOL)


# --- F3 pin groups ----------------------------------------------------------------------------

def _inside(r, fp, o):
    return o[0] - TOL <= r[0] and r[2] <= o[0] + fp[0] + TOL and o[1] - TOL <= r[1] and r[3] <= o[1] + fp[1] + TOL


def test_f3_sky130_nfet_groups():
    m = pcell.load_pdk("sky130A")
    model = "sky130_fd_pr__nfet_01v8"
    p = pcell.pcell_params(m, model, {"W": 2, "L": 0.15, "nf": 2})
    assert set(pcell.pin_groups(m, model, p)) == {"sd", "gate"}
    sd = pcell.pin_rects(m, model, p, "sd")
    assert len(sd) == 3
    assert [r[0] for r in sd] == sorted(r[0] for r in sd)
    assert len(pcell.pin_rects(m, model, p, "gate")) == 2
    fp, o = pcell.footprint(m, model, p), pcell.origin(m, model, p)
    assert all(_inside(r, fp, o) for g in ("sd", "gate") for r in pcell.pin_rects(m, model, p, g))


def test_f3_gf180_mim_groups():
    m = pcell.load_pdk("gf180mcuD")
    model = "cap_mim_2f0_m4m5_noshield"
    p = pcell.pcell_params(m, model, {"c_width": 10e-6, "c_length": 10e-6})
    groups = pcell.pin_groups(m, model, p)
    assert set(groups) == {"top", "bottom"}
    assert groups["top"] == "metal5" and groups["bottom"] == "metal4"
    fp, o = pcell.footprint(m, model, p), pcell.origin(m, model, p)
    for g in ("top", "bottom"):
        rs = pcell.pin_rects(m, model, p, g)
        assert len(rs) == 1 and _inside(rs[0], fp, o)


# --- F4 013 on the test netlists --------------------------------------------------------------

F4 = [("sky130A", p) for p in sorted(_NETLISTS.glob("sky*.sp"))] + \
     [("gf180mcuD", _NETLISTS / "gf180" / "gf01_opc.sp"), ("gf180mcuD", _NETLISTS / "gf180" / "gf02_vbgen_ota.sp")]


# sky16 is built to be rejected (symmetric pair on different bulk nets, as test_b6 for pdk.json);
# approved 2026-12-14: F4 expects that error for it
REJECTED = {"sky16_ex_dp_one_sided_bulk.sp": "Symmetric devices on different bulk nets"}


@pytest.mark.parametrize("pdk,netlist", F4, ids=[p.name for _, p in F4])
def test_f4_013_blocks(pdk, netlist):
    if netlist.name in REJECTED:
        with pytest.raises(ValueError, match=REJECTED[netlist.name]):
            gen013.run(str(netlist), 1, pdk=pdk)
        return
    out = gen013.run(str(netlist), 1, pdk=pdk)
    assert out["blocks"]
    for b in out["blocks"]:
        if "error" in b:
            assert b["error"].strip()
            continue
        assert b["variants"]
        for v in b["variants"]:
            assert v["main_bbox"]["x_max"] > 0 and v["main_bbox"]["y_max"] > 0


# --- F5 random sizes --------------------------------------------------------------------------

def _range(pdk, device, name):
    p = next(x for x in pdk_cells.load_devices(pdk)["devices"][device]["params"] if x["name"] == name)
    return p["range"], p.get("step")


def test_f5_random_sizes():
    net = _NETLISTS / "gf180" / "gf02_vbgen_ota.sp"
    a = gen013.run(str(net), 7, pdk="gf180mcuD", random_sizes=True)
    b = gen013.run(str(net), 7, pdk="gf180mcuD", random_sizes=True)
    by_id = {x["block_id"]: x for x in a["blocks"] if "error" not in x}
    mos = [x for x in by_id.values() if x["device_class"] in ("nmos", "pmos")]
    assert mos
    for x in mos:
        p = x["parameters"]["pcell"]
        for k in ("w", "l", "nf"):
            (lo, hi), step = _range("gf180mcuD", x["device_type"], k)
            assert lo - TOL <= p[k] <= hi + TOL, (x["inst"], k, p[k])
            if step:
                assert abs(p[k] / step - round(p[k] / step)) < 1e-6, (x["inst"], k, p[k])
        assert 1 <= x["parameters"]["multiplier"] <= 4
    for g in a["groups"]:
        members = [by_id[i] for i in g["block_ids"] if i in by_id and by_id[i] in mos]
        assert all(m["parameters"]["pcell"] == members[0]["parameters"]["pcell"] for m in members)
    assert [x.get("parameters") for x in a["blocks"]] == [x.get("parameters") for x in b["blocks"]]
