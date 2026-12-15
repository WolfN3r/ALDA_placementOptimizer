"""
pdk_detect: pick the PDK from a netlist's device models
(.claude/plans/pdk_auto_detect.md §4, decisions D1–D3 of 2026-12-01).

Expected PDKs come from the model names written in each netlist: sky130A names are
WorkDir/pdk/sky130A/devices_sky130A.json devices, gf180mcuD names gf180mcuD's; a token naming
a .subckt is a call whatever the instance's first letter. The PDKs are the pCell-model PDKs
(plan remove_gpdk090_sky130_pdkjson 6b).
"""
from pathlib import Path

import pytest

import pdk_detect

WORKDIR = Path(__file__).resolve().parents[3]
NETLISTS = WORKDIR / "#Netlists"

NFET, PFET = "sky130_fd_pr__nfet_01v8", "sky130_fd_pr__pfet_01v8"


def _netlist(tmp_path, top_body: str, cells: str = "") -> Path:
    path = tmp_path / "t.sp"
    path.write_text(f"{cells}.subckt top a b vdd vss\n{top_body}\n.ends top\n", encoding="utf-8")
    return path


def _detect(path: Path, pdk: str = "") -> tuple:
    return pdk_detect.detect(pdk_detect.models_in(path), pdk)


# 1. sky130 models only -> sky130A
def test_sky130_models(tmp_path):
    path = _netlist(tmp_path, f"x1 a b vss vss {NFET} L=0.15 W=1\n"
                              f"x2 a b vdd vdd {PFET} L=0.15 W=1")
    name, report = _detect(path)
    assert name == "sky130A"
    assert "2/2" in report


# 3. sky130 + an unknown model -> error naming it
def test_unknown_model_errors(tmp_path):
    path = _netlist(tmp_path, f"x1 a b vss vss {NFET} L=0.15 W=1\n"
                              "x3 a b foo_model")
    with pytest.raises(ValueError, match="foo_model") as exc:
        _detect(path)
    assert "x3" in str(exc.value)


# 4. --pdk gf180mcuD + a sky130 model -> error naming instance and model (D1)
def test_forced_pdk_lacks_model(tmp_path):
    path = _netlist(tmp_path, f"x1 a b vss vss {NFET} L=0.15 W=1")
    with pytest.raises(ValueError, match=NFET) as exc:
        _detect(path, "gf180mcuD")
    assert "x1" in str(exc.value)


# 4 (drop part). A sizing / limits `error` block: error listing instance, model,
# reason; with --drop-unknown a warning and `dropped_devices` (decision 2026-12-01:
# unknown models always error, --drop-unknown covers error blocks only).
def _error_data(tmp_path):
    path = _netlist(tmp_path, "x1 a b vdd vss cell\n"
                              f"x2 a b vdd vdd {PFET} L=0.15 W=1",
                    cells=f".subckt cell a b vdd vss\nxm1 a b vss vss {NFET} L=0.15 W=0.1\n.ends cell\n")
    reason = f"{NFET}: W = 0.1 (allowed 0.42 to 100)"
    data = {"blocks": [{"block_id": 0, "inst": "x1.xm1", "error": reason, "generation_attempts": 1},
                       {"block_id": 1, "inst": "x2", "variants": []}],
            "instances": {"": "top", "x1": "cell"}}
    return pdk_detect.models_in(path), data, reason


def test_error_block_errors(tmp_path):
    models, data, reason = _error_data(tmp_path)
    with pytest.raises(ValueError, match="x1.xm1") as exc:
        pdk_detect.check_blocks(data, models, drop_unknown=False)
    assert NFET in str(exc.value) and reason in str(exc.value)


def test_error_block_dropped(tmp_path, caplog):
    models, data, reason = _error_data(tmp_path)
    pdk_detect.check_blocks(data, models, drop_unknown=True)
    assert data["dropped_devices"] == [{"inst": "x1.xm1", "model": NFET, "error": reason}]
    assert any(r.levelname == "WARNING" and "x1.xm1" in r.getMessage() for r in caplog.records)
    assert len(data["blocks"]) == 2          # kept as today; 101 skips error blocks


# 4b. --pdk foo (not a PDK) -> error listing the PDKs that exist
def test_missing_pdk_folder(tmp_path):
    path = _netlist(tmp_path, f"x1 a b vss vss {NFET} L=0.15 W=1")
    with pytest.raises(ValueError, match="foo") as exc:
        _detect(path, "foo")
    assert "sky130A" in str(exc.value) and "gf180mcuD" in str(exc.value)


# 5. subckt calls are not models — X calls and other first letters (m06 `cap1 a b CAP1`)
def test_subckt_calls_are_not_models(tmp_path):
    cells = (f".subckt ota a b vdd vss\nx1 a b vss vss {NFET} L=0.15 W=1\n.ends ota\n"
             f".subckt CAP1 a b\nx1 a b vdd vdd {PFET} L=0.15 W=1\n.ends CAP1\n")
    path = _netlist(tmp_path, "x1 a b vdd vss ota\ncap1 a b CAP1", cells)
    assert set(pdk_detect.models_in(path)) == {NFET, PFET}
    assert _detect(path)[0] == "sky130A"


# 6. corpus: #Netlists/*.sp -> sky130A (a14 has no devices: the default PDK, sky130A),
# #Netlists/gf180/*.sp -> gf180mcuD
@pytest.mark.parametrize("path", sorted(NETLISTS.glob("*.sp")) + sorted(NETLISTS.glob("gf180/*.sp")),
                         ids=lambda p: p.name)
def test_corpus(path):
    assert _detect(path)[0] == ("gf180mcuD" if path.parent.name == "gf180" else "sky130A")
