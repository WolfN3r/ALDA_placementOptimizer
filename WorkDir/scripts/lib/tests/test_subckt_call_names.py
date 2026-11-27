"""
011 parser and viewer json_loader: .subckt calls whose instance name does not start with X.

Sources of expected values:
  [NET]  WorkDir/#Netlists/m05_ctdsm_top.sp: lines 979/980/987 `rr1 ... RR1`, `rr2 ... RR1`,
         `rrr1 ... RRR1` and 849 `input_res ... INPUT_RES` call .subckt RR1 / RRR1 / INPUT_RES
         (defined at lines 813 / 818); RR1 holds xi24, xi25, RRR1 holds xi12, xi6, xi4.
  [011]  011 error-block format for an unsized passive:
         {"block_id", "inst", "error", "generation_attempts"}, no "device_type".
"""
import importlib.util
import json
import sys
from pathlib import Path

_SCRIPTS = Path(__file__).resolve().parents[2]
_NETLISTS = _SCRIPTS.parent / "#Netlists"
sys.path.insert(0, str(_SCRIPTS.parent / "viewer"))

import json_loader  # noqa: E402


def _load(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, _SCRIPTS / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


g011 = _load("g011", "011_netlisBlocksGenerator.py")


def test_subckt_call_without_x_prefix_is_expanded():
    """Regression OPEN-055: m05 rr1/rr2/rrr1 became unsized resistors (error blocks);
    cause: 011 dispatched on the first letter only, so `r...` lines naming a .subckt
    went to the resistor parser and `i...` lines were dropped."""
    instances: dict = {}
    _, devices, _ = g011.parse_and_flatten(str(_NETLISTS / "m05_ctdsm_top.sp"), instances)
    insts = {d["inst"] for d in devices}
    # [NET]
    assert instances["rr1"] == "rr1"
    assert instances["rr2"] == "rr1"
    assert instances["rrr1"] == "rrr1"
    assert instances["input_res"] == "input_res"
    assert not insts & {"rr1", "rr2", "rrr1", "input_res"}
    assert any(i.startswith("rr1.xi24.") for i in insts)
    assert any(i.startswith("rrr1.xi4.") for i in insts)


def test_viewer_skips_error_blocks(tmp_path):
    """Regression OPEN-055: the viewer stopped with KeyError('device_type') on m05;
    cause: json_loader read rb["device_type"] of 011 error blocks."""
    path = tmp_path / "p.json"
    path.write_text(json.dumps({"blocks": [
        {"block_id": 0, "device_type": "nmos1v", "variants": []},
        {"block_id": 1, "inst": "rr1", "error": "no resolvable L/W for passive device",
         "generation_attempts": 0},  # [011]
    ]}))
    data = json_loader.load(path)
    assert [b.block_id for b in data.blocks] == [0]
