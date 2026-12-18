"""
The back end [D] of the new generator 013_deviceGenerator.py builds every group
(plan single_pass_device_generation.md, Phase 2; decision D3). Proposed 2026-12-02, for approval.

  [GOLD]  013 (pdk="sky130A") equals the 012 golden files: test_single_pass_golden.py [GOLD]
          with the generator swapped in (same contract, same masks).
  [PAIR]  the 11 sky03 / sky22 passive pairs: the four checks of test_single_pass_golden.py
          [PAIR] on 013's output.
  [ALL]   every sky* netlist but sky16 in sym_mode balanced, and sky01/03/21/22 in mirrored
          (passive pairs become one group per device): every group but passive_free has a
          variant, every variant has slots (export_gds.build_block iterates them, OPEN-054), no
          group carries the old intra spacing -0.24 um (former topology_library.py).
  [OPEN]  a matched resistor pair is two resistors the block does not join: every routing
          shape and pin of its variants lies on one member's end pad (routing["devices"][].pads;
          slots overlap: gap.x < 0), every pin carries one of that member's nets.
          Approved 2026-12-02 (was: on one member's slot). A via1 landing may stick out across
          the pad's short side by what the pad lacks for the via enclosure: [DRC] sky130 via1 cut
          0.15 + 2 * 0.055 (via.4a, m2.4) = 0.26 (approved 2026-12-18, OPEN-050).
  [D3]    inline netlist: resistor loads with m=2 -> one paired_symmetric group of two 2-copy
          resistors (parallel copies: not buildable). Default: ValueError naming the group and
          xr1, xr2. drop_unknown=True: no error; xr1 / xr2 listed in dropped_devices, their
          blocks carry "error" (not placed, as every block the generator cannot build), no group
          and no net holds them; the transistors keep their groups.
"""
import importlib.util
from pathlib import Path

import pytest

import test_single_pass_golden as gold

_SCRIPTS = Path(__file__).resolve().parents[2]
_NETLISTS = _SCRIPTS.parent / "#Netlists"
GPDK_INTRA_SPACING_X = -0.24   # topology_library.py, MOS topologies
MIRRORED_NETLISTS = ("sky01_ota1", "sky03_ota2", "sky21_sar_comparator", "sky22_biquad_tt")

_spec = importlib.util.spec_from_file_location("g013_backend", _SCRIPTS / "013_deviceGenerator.py")
g013 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(g013)

_cache: dict = {}


def _run(name: str, sym_mode: str = "balanced") -> dict:
    if (name, sym_mode) not in _cache:
        _cache[name, sym_mode] = g013.run(str(_NETLISTS / f"{name}.sp"), 42, pdk="sky130A", sym_mode=sym_mode)
    return _cache[name, sym_mode]


@pytest.fixture
def via_013(monkeypatch):
    monkeypatch.setattr(gold, "_generate", lambda netlist: _run(netlist.stem))


@pytest.mark.parametrize("golden", sorted(gold._GOLDEN.glob("sky*.json.gz")), ids=lambda p: p.name.split(".")[0])
def test_gold_013_equals_012_golden(golden, via_013):
    gold.test_output_equals_golden(golden)


@pytest.mark.parametrize("netlist, members, fp, side, stacked", gold.PAIRS,
                         ids=[f"{p[0][:5]}-{p[1][0]}" for p in gold.PAIRS])
def test_pair_013_passive_pairs(netlist, members, fp, side, stacked, via_013):
    gold.test_passive_pair_has_sky130_structure(netlist, members, fp, side, stacked)


_ALL = [(p.stem, "balanced") for p in sorted(_NETLISTS.glob("sky*.sp")) if p.stem != "sky16_ex_dp_one_sided_bulk"] \
     + [(n, "mirrored") for n in MIRRORED_NETLISTS]


@pytest.mark.parametrize("name, sym_mode", _ALL, ids=[f"{n[:5]}-{m}" for n, m in _ALL])
def test_all_groups_built(name, sym_mode):
    bad = []
    for g in _run(name, sym_mode)["groups"]:
        if g["topology_type"] == "passive_free":
            continue
        vs = g.get("matching_variants", [])
        if not vs or any("slots" not in v for v in vs):
            bad.append(f"group {g['group_id']} ({g['topology_type']}): {len(vs)} variant(s), slots missing")
        if g.get("intra_spacing", {}).get("x_um") == GPDK_INTRA_SPACING_X:
            bad.append(f"group {g['group_id']} ({g['topology_type']}): old intra spacing -0.24")
    assert not bad, "\n".join(bad)


_LANDING = 0.15 + 2 * 0.055        # [DRC] via1 cut + via.4a / m2.4 enclosure on both sides


def _inside(rect: list, pad: list) -> bool:
    w, h = pad[2] - pad[0], pad[3] - pad[1]
    sx = max(0.0, (_LANDING - w) / 2) if w <= h else 0.0
    sy = max(0.0, (_LANDING - h) / 2) if h < w else 0.0
    return pad[0] - sx - 1e-6 <= rect[0] and rect[2] <= pad[2] + sx + 1e-6 and \
        pad[1] - sy - 1e-6 <= rect[1] and rect[3] <= pad[3] + sy + 1e-6


@pytest.mark.parametrize("netlist, members", [(p[0], p[1]) for p in gold.PAIRS if p[1][0].startswith(("xr", "x1", "x2"))],
                         ids=[f"{p[0][:5]}-{p[1][0]}" for p in gold.PAIRS if p[1][0].startswith(("xr", "x1", "x2"))])
def test_open_resistor_pair_not_joined(netlist, members):
    data = _run(netlist)
    by_inst = {b["inst"]: b for b in data["blocks"]}
    want = {by_inst[m]["block_id"] for m in members}
    nets = {by_inst[m]["block_id"]: set(by_inst[m]["terminals"].values()) for m in members}
    group = next(g for g in data["groups"] if set(g["block_ids"]) == want)
    for v in group["matching_variants"]:
        pads = {d["block_id"]: d["pads"] for d in v["routing"]["devices"]}
        for item in v["routing"]["shapes"] + v["routing"]["pins"]:
            owner = [b for b, ps in pads.items() if any(_inside(item["rect"], p) for p in ps)]
            assert len(owner) == 1, f"{item['layer']} {item['rect']} not on one member's pad"
            if item in v["routing"]["pins"]:
                assert item["net"] in nets[owner[0]], f"pin {item['net']} not a net of block {owner[0]}"


_RDP = """* resistor-loaded diff pair, loads m=2
.subckt rdp vinp vinn voutp voutn vb VDD VSS
    XM1 voutn vinp tail VSS sky130_fd_pr__nfet_01v8 L=0.5 W=4 nf=2 mult=2 m=2
    XM2 voutp vinn tail VSS sky130_fd_pr__nfet_01v8 L=0.5 W=4 nf=2 mult=2 m=2
    XM3 tail vb VSS VSS sky130_fd_pr__nfet_01v8 L=0.5 W=4 nf=2 mult=2 m=2
    XR1 VDD voutn VSS sky130_fd_pr__res_xhigh_po_0p35 L=10 mult=2 m=2
    XR2 VDD voutp VSS sky130_fd_pr__res_xhigh_po_0p35 L=10 mult=2 m=2
.ends rdp
"""


@pytest.fixture
def rdp(tmp_path):
    p = tmp_path / "rdp.sp"
    p.write_text(_RDP)
    return str(p)


def test_d3_unbuildable_group_stops(rdp):
    with pytest.raises(ValueError, match=r"(?s)paired_symmetric.*xr1.*xr2"):
        g013.run(rdp, 1, pdk="sky130A")


def test_d3_drop_unknown(rdp):
    data = g013.run(rdp, 1, pdk="sky130A", drop_unknown=True)
    assert sorted(d["inst"] for d in data["dropped_devices"]) == ["xr1", "xr2"]
    dropped = {b["block_id"] for b in data["blocks"] if b["inst"] in ("xr1", "xr2")}
    assert all("error" in b for b in data["blocks"] if b["block_id"] in dropped)
    assert not any(set(g["block_ids"]) & dropped for g in data["groups"])
    pins = [p for n in data["netlist"]["nets"] for p in n["pins"]]
    assert not any(p.startswith(tuple(f"B{b}_" for b in dropped)) for p in pins)
    insts = {b["block_id"]: b["inst"] for b in data["blocks"]}
    assert sorted(insts[b] for g in data["groups"] for b in g["block_ids"]) == ["xm1", "xm2", "xm3"]
