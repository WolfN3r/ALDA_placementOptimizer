"""
001_netlistGenerator: random sky130A netlist (diff pairs, current mirrors, single devices),
replaces 001_L1blocksGenerator (plan single_pass_device_generation.md D5; tests approved
2026-12-02; sky130A since plan remove_gpdk090_sky130_pdkjson 6b). Device names say what was
generated: xmdp<k>a/b = diff pair, xmcm<k>a/b = current mirror, xms<k> = single.

  [NG1] same seed -> same text; another seed -> different text
  [NG2] exactly N devices, only sky130A 1.8 V FET models; 013 parses it without error blocks
  [NG3] every signal net touches >= 2 terminals or is a top port
  [NG4] every generated diff pair / mirror is a group of that topology_type in 013's output
"""
import importlib.util
import re
from collections import Counter
from pathlib import Path

import pytest

_SCRIPTS = Path(__file__).resolve().parents[2]
_SKY130A_MOS = {f"sky130_fd_pr__{m}" for m in
                 ("nfet_01v8", "nfet_01v8_lvt", "pfet_01v8", "pfet_01v8_lvt", "pfet_01v8_hvt")}
_SUPPLIES = {"vdd", "vss"}
_TOPOLOGY = {"dp": "diff_pair", "cm": "current_mirror"}


def _load(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, _SCRIPTS / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


gen = _load("g001_netlist", "001_netlistGenerator.py")
g013 = _load("g013_netlist", "013_deviceGenerator.py")


def _devices(text: str) -> list:
    """(name, drain, gate, source, bulk, model) of every device (X) line."""
    return [tuple(line.split()[:6]) for line in text.splitlines() if line[:1].lower() == "x"]


def _ports(text: str) -> set:
    return set(next(line for line in text.splitlines() if line.lower().startswith(".subckt")).split()[2:])


def test_ng1_same_seed_same_text_other_seed_differs():
    assert gen.netlist(12, 3) == gen.netlist(12, 3)
    assert gen.netlist(12, 3) != gen.netlist(12, 4)


@pytest.mark.parametrize("n, seed", [(6, 1), (12, 3), (20, 42)])
def test_ng2_n_devices_sky130a_models_parsed_without_errors(n, seed, tmp_path):
    text = gen.netlist(n, seed)
    devs = _devices(text)
    assert len(devs) == n
    assert {d[5] for d in devs} <= _SKY130A_MOS
    f = tmp_path / "r.sp"
    f.write_text(text)
    data = g013.run(str(f), seed, random_sizes=True)
    assert len(data["blocks"]) == n
    assert not [b for b in data["blocks"] if "error" in b]


@pytest.mark.parametrize("n, seed", [(6, 1), (12, 3), (20, 42)])
def test_ng3_no_floating_signal_net(n, seed):
    text = gen.netlist(n, seed)
    touch = Counter(net for d in _devices(text) for net in d[1:4])
    ports = {p.lower() for p in _ports(text)}
    floating = [net for net, k in touch.items() if k < 2 and net.lower() not in ports | _SUPPLIES]
    assert not floating, floating


@pytest.mark.parametrize("n, seed", [(12, 3), (20, 42)])
def test_ng4_generated_pairs_are_groups_of_their_type(n, seed, tmp_path):
    text = gen.netlist(n, seed)
    pairs: dict = {}
    for name, *_ in _devices(text):
        m = re.fullmatch(r"xm(dp|cm)(\d+)[ab]", name.lower())
        if m:
            pairs.setdefault((m.group(1), m.group(2)), set()).add(name.lower())
    assert pairs, "a netlist of 12+ devices has generated pairs"
    f = tmp_path / "r.sp"
    f.write_text(text)
    data = g013.run(str(f), seed, random_sizes=True)
    inst = {b["block_id"]: b["inst"].lower() for b in data["blocks"]}
    groups = [(g["topology_type"], {inst[b] for b in g["block_ids"]}) for g in data["groups"]]
    for (kind, k), members in pairs.items():
        assert any(t == _TOPOLOGY[kind] and members <= bids for t, bids in groups), (kind, k, groups)
