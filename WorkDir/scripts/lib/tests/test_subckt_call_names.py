"""
011 parser and viewer json_loader: .subckt calls whose instance name does not start with X.

Sources of expected values:
  [011]  011 error-block format for an unsized passive:
         {"block_id", "inst", "error", "generation_attempts"}, no "device_type".
"""
import importlib.util
import json
import sys
from pathlib import Path

_SCRIPTS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_SCRIPTS.parent / "viewer"))

import json_loader  # noqa: E402


def _load(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, _SCRIPTS / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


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
