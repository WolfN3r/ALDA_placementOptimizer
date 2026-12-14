"""
device_sizes.size — netlist values -> layout params of the PDK pCell (plan pce_model_devices.md
phase 2a, tests T1–T13 approved 2026-12-14). Written before the implementation.

Expected values by hand from the relations in WorkDir/pdk/<pdk>/netlist_<pdk>.toml (szaboga1's
netlist form, cited by line), never from the code under test. Netlist values are given as the
reader (spice_parser.parse_netlist) hands them over: numbers in the netlist's unit (sky130 µm,
`scale = 1e-6`; gf180 metres, `scale = 1`), lowercase keys. Layout params are in µm
(devices_<pdk>.json "units").

Interface assumed: size(pdk, device, values) -> {"device", "params", "copies", "notes",
"footprint", "pins"}; a refused or unknown name raises device_sizes.RefusedDevice (a ValueError)
with the reason; a bad value raises ValueError.
"""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import device_sizes          # noqa: E402
import spice_parser          # noqa: E402

_WORKDIR = Path(__file__).resolve().parents[3]
_NETLISTS = _WORKDIR / "#Netlists"
TOL = 1e-9


def _params(r: dict, **expected) -> None:
    for k, v in expected.items():
        assert r["params"][k] == pytest.approx(v, abs=TOL), k


def test_t1_sky130_nfet_w_per_finger():
    # netlist_sky130A.toml:13 scale 1e-6 (W=2 is 2 µm); :84 W = w * nf
    r = device_sizes.size("sky130A", "sky130_fd_pr__nfet_01v8", {"w": 2, "l": 0.15, "nf": 2})
    _params(r, w=1.0, l=0.15, nf=2)
    assert r["copies"] == 1


def test_t2_gf180_nfet_opc():
    # gf01_opc.sp MNM1 (OPC.spice): netlist_gf180mcuD.toml:14 scale 1 (metres), :19 multiplier m
    r = device_sizes.size("gf180mcuD", "nfet_03v3", {"w": 7.2e-6, "l": 9.6e-6, "nf": 1, "m": 2})
    _params(r, w=7.2, l=9.6, nf=1)
    assert r["copies"] == 2


def test_t3_sky130_grid_moves_w_and_says_so():
    # W/nf = 2/3 = 0.6667 µm on the pCell's 0.005 step (devices_sky130A.json "step") -> 0.665;
    # the netlist W becomes 3 * 0.665 = 1.995 (input changed from W=1 with the user's approval
    # 2026-12-14: 0.335 is below the pCell's w range 0.42)
    r = device_sizes.size("sky130A", "sky130_fd_pr__nfet_01v8", {"w": 2, "l": 0.15, "nf": 3})
    _params(r, w=0.665, nf=3)
    assert any("W" in n and "1.995" in n for n in r["notes"]), r["notes"]


def test_t4_sky130_poly_res_marker_length():
    # netlist_sky130A.toml:128 L = len + 0.12 µm -> len = 10 - 0.12
    r = device_sizes.size("sky130A", "sky130_fd_pr__res_high_po_0p69", {"l": 10})
    _params(r, len=9.88)


def test_t5_sky130_mim_rename_and_multipliers():
    # netlist_sky130A.toml:36 cap_mim_m3_1 -> model__cap_mim; :19-20 MF and m agree -> 2 copies
    r = device_sizes.size("sky130A", "sky130_fd_pr__cap_mim_m3_1", {"w": 10, "l": 12, "mf": 2, "m": 2})
    assert r["device"] == "sky130_fd_pr__model__cap_mim"
    _params(r, w=10, l=12)
    assert r["copies"] == 2


def test_t6_gf180_diode_from_area_and_perimeter():
    # netlist_gf180mcuD.toml:158 area = w*l, pj = 2(w+l): w*l = 2 µm², w+l = 3 µm -> roots 1, 2;
    # w the smaller
    r = device_sizes.size("gf180mcuD", "diode_pd2nw_03v3", {"area": 2e-12, "pj": 6e-6})
    _params(r, w=1.0, l=2.0)


def test_t7_gf180_sc_diode_length_and_fingers():
    # netlist_gf180mcuD.toml:126 area = 0.36e-6 * l*(fingers+1), pj = 2*(l+0.36e-6)*(fingers+1):
    # l = 1 µm, fingers 4 -> area 0.36*1*5 = 1.8 µm², pj = 2*1.36*5 = 13.6 µm
    r = device_sizes.size("gf180mcuD", "sc_diode", {"area": 1.8e-12, "pj": 13.6e-6})
    _params(r, l=1.0, fingers=4)


def test_t8_gf180_poly_res_width_and_length():
    # netlist_gf180mcuD.toml:182 r_width = l, r_length = w (the pCell's names)
    r = device_sizes.size("gf180mcuD", "ppolyf_u_1k", {"r_width": 1e-6, "r_length": 25e-6})
    _params(r, l=1.0, w=25.0)


@pytest.mark.parametrize("pdk, name, reason", [
    ("sky130A", "sky130_fd_pr__res_xhigh_po", "variable-width poly resistor"),   # toml :48
    ("gf180mcuD", "cap_mim_1f0fF", "names no metal pair"),                     # toml :40
    ("sky130A", "sky130_fd_pr__no_such_device", "unknown"),
])
def test_t9_refused_with_reason(pdk, name, reason):
    with pytest.raises(device_sizes.RefusedDevice, match=reason):
        device_sizes.size(pdk, name, {"w": 1e-6, "l": 1e-6})


def test_t10_out_of_range_names_the_limit():
    # devices_gf180mcuD.json ppolyf_u_1k w range [1, 100] µm (Q12)
    with pytest.raises(ValueError, match="100"):
        device_sizes.size("gf180mcuD", "ppolyf_u_1k", {"r_width": 1e-6, "r_length": 1000e-6})


def test_t11_multipliers_disagree():
    # netlist_sky130A.toml:19 "Two of them on one line must agree."
    with pytest.raises(ValueError, match="(?i)multiplier"):
        device_sizes.size("sky130A", "sky130_fd_pr__nfet_01v8", {"w": 1, "l": 0.15, "mult": 2, "m": 3})


def test_t12_varactor_without_nf_has_one_row():
    # netlist_sky130A.toml:89 "a varactor read from a netlist has one row"; :94 W = w * nf
    r = device_sizes.size("sky130A", "sky130_fd_pr__cap_var_lvt", {"w": 2, "l": 1})
    _params(r, w=2.0, nf=1)


def _names(pdk: str) -> set:
    d = _WORKDIR / "pdk" / pdk
    names = set(json.loads((d / f"devices_{pdk}.json").read_text())["devices"])
    import tomllib
    t = tomllib.loads((d / f"netlist_{pdk}.toml").read_text())
    return {n.lower() for n in names | set(t.get("devices", {})) | set(t.get("refused", {}))}


@pytest.mark.parametrize("pdk, netlist", [("sky130A", p.name) for p in sorted(_NETLISTS.glob("sky*.sp"))]
                         + [("gf180mcuD", "gf180/gf01_opc.sp"), ("gf180mcuD", "gf180/gf02_vbgen_ota.sp")])
def test_t13_every_test_netlist_device_sized(pdk, netlist):
    _, devices, _ = spice_parser.parse_netlist(_NETLISTS / netlist, _names(pdk), {})
    assert devices
    for dev in devices:
        r = device_sizes.size(pdk, dev["model"], dev["values"])
        x0, y0, x1, y1 = r["footprint"]
        for term, pins in r["pins"].items():
            for _layer, (a, b, c, d) in pins:
                assert x0 - TOL <= a and c <= x1 + TOL and y0 - TOL <= b and d <= y1 + TOL, (dev["inst"], term)
