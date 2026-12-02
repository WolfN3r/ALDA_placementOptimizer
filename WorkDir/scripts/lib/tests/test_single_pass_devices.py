"""
[A] / [B] of the one-pass generator move into its back-end modules, and 013 gets its gpdk090
path (plan single_pass_device_generation.md, Phase 3; shape approved 2026-12-02: 013 holds no
PDK code, a handler picks lib/backend_gpdk090.py or lib/backend_pdkjson.py; both parsers move
unchanged, one parser later with gpdk090 as a pdk.json, D2). Proposed 2026-12-02.

  [MOVE]  backend_gpdk090.parse_and_flatten (from 011) and backend_pdkjson.netlist_devices
          (from 012) return
          what 011's / 012's functions return on every corpus netlist they read today (a*/m*:
          011, sky*: 012 with WorkDir/pdk/sky130), instances included.
  [GOLD]  013 with pdk="gpdk090" equals the 9 a*/m* golden files (test_single_pass_golden.py
          [GOLD], generator swapped in, same contract).
  The sky130 path keeps its Phase 2 checks (test_single_pass_backend.py).
"""
import importlib.util
import json
from pathlib import Path

import pytest

import backend_gpdk090
import backend_pdkjson
import pcell
import test_single_pass_golden as gold

_SCRIPTS = Path(__file__).resolve().parents[2]
_NETLISTS = _SCRIPTS.parent / "#Netlists"


def _load(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, _SCRIPTS / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


g011 = _load("g011_devices", "011_netlisBlocksGenerator.py")
g012 = _load("g012_devices", "012_pdkDeviceGenerator.py")
g013 = _load("g013_devices", "013_deviceGenerator.py")

_A = [p for p in sorted(_NETLISTS.glob("[am]*.sp")) if p.stem != "a14_fixed_height"]     # a14: no devices
_SKY = sorted(_NETLISTS.glob("sky*.sp"))


def _same(a, b) -> bool:
    return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


@pytest.mark.parametrize("netlist", _A, ids=lambda p: p.stem[:3])
def test_move_parse_and_flatten_equals_011(netlist):
    old_inst, new_inst = {}, {}
    assert _same(g011.parse_and_flatten(str(netlist), old_inst), backend_gpdk090.parse_and_flatten(str(netlist), new_inst))
    assert old_inst == new_inst


@pytest.mark.parametrize("netlist", _SKY, ids=lambda p: p.stem[:5])
def test_move_netlist_devices_equals_012(netlist):
    pdk = pcell.load_pdk("sky130")
    old_inst, new_inst = {}, {}
    assert _same(g012.netlist_devices(netlist, pdk, {}, old_inst), backend_pdkjson.netlist_devices(netlist, pdk, {}, new_inst))
    assert old_inst == new_inst


@pytest.fixture
def via_013(monkeypatch):
    monkeypatch.setattr(gold, "_generate", lambda netlist: g013.run(str(netlist), 42, pdk="gpdk090"))


@pytest.mark.parametrize("golden", sorted(gold._GOLDEN.glob("[am]*.json.gz")), ids=lambda p: p.name[:3])
def test_gold_013_gpdk090_equals_011_golden(golden, via_013):
    gold.test_output_equals_golden(golden)
