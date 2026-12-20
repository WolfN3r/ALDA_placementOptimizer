"""
pdk_cells: a device drawn by the PDK's own pCell -> footprint and pins per terminal
(plan pce_model_devices.md phase 1; tests approved by the user 2026-12-14).

Expected values are hand values read from the PDK pCell code (cited per test), µm, in the
pCell's own frame. Pins are (conductor, (x0, y0, x1, y1)), sorted by x0 then y0.
"""
import json
import math
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

pdk_cells = pytest.importorskip("pdk_cells")

PDK_DIR = Path(__file__).resolve().parents[3] / "pdk"
TOL = 1e-6


def _close(a, b):
    return all(math.isclose(x, y, abs_tol=TOL) for x, y in zip(a, b, strict=True))


def _pins(geom, term):
    return [(layer, tuple(r)) for layer, r in geom["pins"].get(term, [])]


def _assert_pins(got, want):
    assert [l for l, _ in got] == [l for l, _ in want]
    for (_, g), (_, w) in zip(got, want):
        assert _close(g, w), (g, w)


# gf180mcuD draw_fet.py:24-1366, nfet 3.3 V, bulk None, ld 0.44 (default):
#   comp 0..2*ld+l, nplus -0.16..+0.16 / -0.23..w+0.23 (128-140), poly ld..ld+l, -0.22..w+0.22
#   (146-148), left metal1 -0.01..ld+0.01-0.08 (188-196), finger metal1 at pitch
#   ld+l+cont2ply-cmp2cont = 0.80 (224-249); no tap, so no B net.
NFET1 = {"w": 1.0, "l": 0.28, "nf": 1}


def test_gf180_nfet_nf1():
    g = pdk_cells.device_geometry("gf180mcuD", "nfet_03v3", NFET1)
    assert _close(g["footprint"], (-0.16, -0.23, 1.32, 1.23))
    _assert_pins(_pins(g, "S"), [("metal1", (-0.01, -0.01, 0.37, 1.01))])
    _assert_pins(_pins(g, "D"), [("metal1", (0.79, -0.01, 1.17, 1.01))])
    _assert_pins(_pins(g, "G"), [("poly", (0.44, -0.22, 0.72, 1.22))])
    assert "B" not in g["pins"]


def test_gf180_nfet_nf2():
    g = pdk_cells.device_geometry("gf180mcuD", "nfet_03v3", {**NFET1, "nf": 2})
    assert _close(g["footprint"], (-0.16, -0.23, 2.12, 1.23))
    _assert_pins(_pins(g, "S"), [("metal1", (-0.01, -0.01, 0.37, 1.01)),
                                 ("metal1", (1.59, -0.01, 1.97, 1.01))])
    _assert_pins(_pins(g, "D"), [("metal1", (0.79, -0.01, 1.17, 1.01))])
    _assert_pins(_pins(g, "G"), [("poly", (0.44, -0.22, 0.72, 1.22)),
                                 ("poly", (1.24, -0.22, 1.52, 1.22))])


def test_gf180_nfet_switch_sd():
    """pcell_gf180mcuD.toml, nfet terminals rule: swap = switchSD exchanges the S/D names."""
    g = pdk_cells.device_geometry("gf180mcuD", "nfet_03v3", {**NFET1, "switchSD": True})
    _assert_pins(_pins(g, "D"), [("metal1", (-0.01, -0.01, 0.37, 1.01))])
    _assert_pins(_pins(g, "S"), [("metal1", (0.79, -0.01, 1.17, 1.01))])


# sky130A res_metal_child.py (LI_LYAER_G = 0.285: met1 runs 0.285 past the met1 res marker at
# each end) and parent_res.py draw_rect_layer (rectangles centred on the origin).
def test_sky130_res_generic_m1():
    g = pdk_cells.device_geometry("sky130A", "sky130_fd_pr__res_generic_m1", {"len": 2.0, "w": 0.5})
    assert _close(g["footprint"], (-0.25, -1.285, 0.25, 1.285))
    _assert_pins(_pins(g, "r0"), [("met1", (-0.25, -1.285, 0.25, -1.0))])
    _assert_pins(_pins(g, "r1"), [("met1", (-0.25, 1.0, 0.25, 1.285))])


def _required_terminals(pdk: str, device: str) -> set:
    """Terminals named by a `regions` or `rest` rule: always drawn. A terminal named only by
    `touches` rules (a body) may be absent when its option draws no tap."""
    for t in pdk_cells.terminal_rules(pdk):
        if pdk_cells.fits(device, t["devices"]):
            out = set()
            for r in t["rules"]:
                out |= set(r.get("names", [])) | set(r.get("rest", []))
            return out
    return set()


def _all_devices():
    for pdk in ("sky130A", "gf180mcuD"):
        doc = json.loads((PDK_DIR / pdk / f"devices_{pdk}.json").read_text())
        for name in doc["devices"]:
            yield pdk, name


@pytest.mark.parametrize("pdk,device", list(_all_devices()))
def test_every_device_at_defaults(pdk, device):
    g = pdk_cells.device_geometry(pdk, device, {})
    terms = pdk_cells.load_devices(pdk)["devices"][device]["terminals"]
    assert g["pins"], "no pin at all"
    assert set(g["pins"]) <= set(terms)
    assert _required_terminals(pdk, device) <= set(g["pins"])
    x0, y0, x1, y1 = g["footprint"]
    for term, pins in g["pins"].items():
        for _, (a, b, c, d) in pins:
            assert x0 - TOL <= a < c <= x1 + TOL and y0 - TOL <= b < d <= y1 + TOL, (term, (a, b, c, d))


# ---- The PDK's own LVS deck (plan §6 b): our pins, labelled with their terminal names, must be
# the nets the deck's extracted device connects to. Runs the KLayout program (pip klayout has no
# DRC/LVS scripts); skipped where none is installed.
KLAYOUT = shutil.which("klayout")
DECKS = {
    "sky130A": ("libs.tech/klayout/lvs/sky130.lvs", {}),
    # PDK variant D: 5 metals, 11K top metal (pcell_gf180mcuD.toml environment GF_PDK_OPTION = D)
    "gf180mcuD": ("libs.tech/klayout/tech/lvs/gf180mcu.lvs",
                  {"run_mode": "flat", "metal_level": "5LM", "metal_top": "11K"}),
}
# gf180 substrate net: no tap is drawn at bulk None, the deck names the substrate SUB
SUBSTRATE = {"SUB"}


def _lvs_netlist(tmp_path, pdk, device, params, schematic):
    import klayout.db as pya
    g = pdk_cells.device_geometry(pdk, device, params)
    ly, top = g["layout"], g["cell"]
    layer_of = {c["name"]: c["layer"].split()[0] for c in pdk_cells._toml(pdk)["connectivity"]["conductors"]}
    lmap = pdk_cells._layermap(pdk)
    for term, pins in g["pins"].items():
        for cond, (a, b, c, d) in pins:
            top.shapes(ly.layer(*lmap[f"{layer_of[cond]} label"])).insert(pya.DText(term, (a + c) / 2, (b + d) / 2))
    gds, sch, ext = tmp_path / "dut.gds", tmp_path / "dut.spice", tmp_path / "ext.cir"
    ly.write(str(gds))
    sch.write_text(schematic)
    deck, opts = DECKS[pdk]
    rd = {"input": gds, "topcell": device, "top_cell": device, "schematic": sch,
          "report": tmp_path / "dut.lvsdb", "target_netlist": ext, **opts}
    # gf180mcu.lvs logs through `pmap`, which macOS lacks: a stand-in on PATH
    shim = tmp_path / "bin"
    shim.mkdir()
    (shim / "pmap").write_text('#!/bin/sh\necho "total            0K"\n')
    (shim / "pmap").chmod(0o755)
    cmd = [KLAYOUT, "-b", "-r", str(PDK_DIR / pdk / deck)] + [a for k, v in rd.items() for a in ("-rd", f"{k}={v}")]
    env = {**os.environ, "PATH": f"{shim}{os.pathsep}{os.environ['PATH']}"}
    subprocess.run(cmd, cwd=tmp_path, env=env, capture_output=True, timeout=300)
    assert ext.exists(), "the deck wrote no extracted netlist"
    nl = pya.Netlist()
    nl.read(str(ext), pya.NetlistSpiceReader())
    circuit = nl.circuit_by_name(device.upper()) or next(nl.each_circuit())
    out = []
    for dev in circuit.each_device():
        terms = {t.name: re.sub(r"\$\d+$", "", dev.net_for_terminal(t.id()).name or "")
                 for t in dev.device_class().terminal_definitions()}
        out.append(terms)
    return out


GF_NFET = ".subckt {c} D G S B\nM0 D G S B nfet_03v3 w=1u l=0.28u\n.ends\n"


@pytest.mark.signoff
@pytest.mark.skipif(KLAYOUT is None, reason="no KLayout program for the PDK's LVS deck")
@pytest.mark.parametrize("nf", [1, 2])
def test_lvs_gf180_nfet(tmp_path, nf):
    devs = _lvs_netlist(tmp_path, "gf180mcuD", "nfet_03v3", {**NFET1, "nf": nf}, GF_NFET.format(c="nfet_03v3"))
    assert len(devs) == nf
    for t in devs:
        assert t["G"] == "G"
        assert {t["S"], t["D"]} == {"S", "D"}
        assert t["B"] in SUBSTRATE


@pytest.mark.signoff
@pytest.mark.skipif(KLAYOUT is None, reason="no KLayout program for the PDK's LVS deck")
def test_lvs_sky130_res_generic_m1(tmp_path):
    devs = _lvs_netlist(tmp_path, "sky130A", "sky130_fd_pr__res_generic_m1", {"len": 2.0, "w": 0.5}, "")
    assert len(devs) == 1
    # the SPICE reader upper-cases net names (SPICE ignores case)
    assert {devs[0]["A"], devs[0]["B"]} == {"r0".upper(), "r1".upper()}
