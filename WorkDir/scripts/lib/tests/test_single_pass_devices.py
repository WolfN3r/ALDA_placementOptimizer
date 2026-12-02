"""
[A] / [B] of the one-pass generator move into its back-end modules, and 013 gets its gpdk090
path (plan single_pass_device_generation.md, Phase 3; shape approved 2026-12-02: 013 holds no
PDK code, a handler picks lib/backend_gpdk090.py or lib/backend_pdkjson.py; both parsers move
unchanged, one parser later with gpdk090 as a pdk.json, D2). Proposed 2026-12-02.

  [GOLD]  013 with pdk="gpdk090" equals the 9 a*/m* golden files (test_single_pass_golden.py
          [GOLD], generator swapped in, same contract).
  The sky130 path keeps its Phase 2 checks (test_single_pass_backend.py).
"""
import importlib.util
from pathlib import Path

import pytest

import test_single_pass_golden as gold

_SCRIPTS = Path(__file__).resolve().parents[2]
_NETLISTS = _SCRIPTS.parent / "#Netlists"


def _load(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, _SCRIPTS / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


g013 = _load("g013_devices", "013_deviceGenerator.py")

@pytest.fixture
def via_013(monkeypatch):
    monkeypatch.setattr(gold, "_generate", lambda netlist: g013.run(str(netlist), 42, pdk="gpdk090"))


@pytest.mark.parametrize("golden", sorted(gold._GOLDEN.glob("[am]*.json.gz")), ids=lambda p: p.name[:3])
def test_gold_013_gpdk090_equals_011_golden(golden, via_013):
    gold.test_output_equals_golden(golden)
