"""
lib/backend_pdkjson — nf x M split as MOS footprint variants (plan nf_m_split.md, mode "nfm"),
T1..T5, approved 2026-12-14. Written before the implementation (fail first).

Sources of expected values (never the code under test):
  [RULE] plan nf_m_split.md §1: N = nf * M and w_f = W / nf fixed; candidates = the netlist's
         own (nf, M) plus every even nf' >= 2 with nf' | N, M' = N / nf', W' = nf' * w_f;
         N <= 4 never splits; a candidate outside the PDK's limits is dropped
  [D2]   diff_pair / cross_coupled: M'_i >= 2 per member
  [D3]   a group with any member N <= 4 never splits
  [PDK]  sky130A pCell model: nfet PCell w = W/nf, nf = nf
  [NET]  #Netlists/sky01_ota1.sp .param lines 19, 21: M0 W 32.82 nf 4 m 4; M9 W 3.48 nf 1 m 32

Spec for the pCell-model path (sky130A; ported from the pdk.json back end, OPEN-069): fails until
backend_pce takes --finger-split.
Interface assumed by these tests (plan §2, D1): finger_splits(nf, M, W, limits) -> set of
(nf', M', W'); backend_pce.device_block(..., finger_split=) and add_structures(..., finger_split=) with
"off" (default) | "nfm"; every variant built in "nfm" mode records its split:
lone {"nf", "multiplier", "W"}, group {"nf", "copies": {block_id: M'}}.
"""
import json
from pathlib import Path

import pytest

import backend_pce
import backend_pdkjson as bp
import device_sizes
import pcell

PDK = pcell.load_pdk("sky130A")
NFET = "sky130_fd_pr__nfet_01v8"
NFET_LVT = "sky130_fd_pr__nfet_01v8_lvt"
SKY01 = Path(__file__).resolve().parents[2].parent / "#Netlists" / "sky01_ota1.sp"
TOL = 1e-6


def _pairs(splits):
    return {(nf, m) for nf, m, _ in splits}


def _dev(bid, model, W, L, nf, copies, d, g, s, bulk="VSS"):
    return {"block_id": bid, "inst": f"XM{bid}", "pdk_type": model, "device_class": "nmos",
            "device_group": "mos", "terminals": {"drain": d, "gate": g, "source": s, "bulk": bulk},
            "parsed": {"w": W, "l": L, "nf": nf}, "copies": copies,
            "sized": device_sizes.size("sky130A", model, {"w": W, "l": L, "nf": nf})}


def _block(dev, finger_split="off"):
    b = backend_pce.device_block(dev, PDK, {}, "sky130A", finger_split=finger_split)
    b["terminals"] = dev["terminals"]
    return b


def _slots_of(v, bid):
    return sum(1 for s in v["slots"] if s["block_id"] == bid)


# ── T1: finger_splits ─────────────────────────────────────────────────────────

@pytest.mark.parametrize("nf, M, expected", [
    # [RULE] N 16, even divisors 2, 4, 8, 16
    (4, 4, {(4, 4), (2, 8), (8, 2), (16, 1)}),
    # [RULE] N 32, even divisors 2, 4, 8, 16, 32; own (1, 32)
    (1, 32, {(1, 32), (2, 16), (4, 8), (8, 4), (16, 2), (32, 1)}),
    # [RULE] N 6, even divisors 2, 6
    (1, 6, {(1, 6), (2, 3), (6, 1)}),
    # [RULE] N 9 has no even divisor
    (3, 3, {(3, 3)}),
    # [RULE] N <= 4 never splits
    (2, 2, {(2, 2)}),
    (1, 2, {(1, 2)}),
])
def test_t1_finger_splits(nf, M, expected):
    assert _pairs(bp.finger_splits(nf, M, 1.0 * nf, {})) == expected


def test_t1_split_width():
    """[RULE] W' = nf' * W / nf: 1 x 32 at W 3.48 -> (8, 4) has W 8 * 3.48 = 27.84."""
    by_pair = {(nf, m): w for nf, m, w in bp.finger_splits(1, 32, 3.48, {})}
    assert by_pair[(8, 4)] == pytest.approx(27.84, abs=TOL)
    assert by_pair[(1, 32)] == pytest.approx(3.48, abs=TOL)


def test_t1_limits_drop():
    """[RULE] nf' above the PDK's nf limit 8 is dropped: 1 x 32 loses (16, 2) and (32, 1)."""
    got = _pairs(bp.finger_splits(1, 32, 3.48, {"nf": [1, 8]}))
    assert got == {(1, 32), (2, 16), (4, 8), (8, 4)}


# ── T2: off (default) keeps the netlist's nf and M ────────────────────────────

def test_t2_off_keeps_netlist_split():
    _, devs, hier = backend_pce.read_devices(SKY01, PDK, {})
    blocks, _, _ = bp.generate_blocks(devs, PDK, [], hier, "sky130A", device_block=backend_pce.device_block)
    by_inst = {b["inst"].lower(): b for b in blocks if "error" not in b}
    # [NET] M0 nf 4 m 4; M9 nf 1 m 32
    for inst, nf, m in (("xm0", 4, 4), ("xm9", 1, 32)):
        for v in by_inst[inst]["variants"]:
            assert v["unit_pcell"]["nf"] == nf
            assert len(v["slots"]) == m
            assert "split" not in v


# ── T3: nfm, lone 1 x 32 device ───────────────────────────────────────────────

def test_t3_lone_device_splits():
    b = _block(_dev(0, NFET_LVT, 3.48, 1.93, 1, 32, "out", "vb", "VSS"), "nfm")
    # [RULE] the six (nf', M') of N 32, each with at least one copy-array variant
    assert {(v["split"]["nf"], v["split"]["multiplier"]) for v in b["variants"]} == \
        {(1, 32), (2, 16), (4, 8), (8, 4), (16, 2), (32, 1)}
    for v in b["variants"]:
        nf, m = v["split"]["nf"], v["split"]["multiplier"]
        assert v["unit_pcell"]["nf"] == nf
        # [PDK] PCell w = W'/nf' = the netlist's finger width 3.48
        assert v["unit_pcell"]["w"] == pytest.approx(3.48, abs=TOL)
        assert v["split"]["W"] == pytest.approx(nf * 3.48, abs=TOL)
        assert len(v["slots"]) == m
    # the netlist values stay the source (plan §2)
    assert b["parameters"]["multiplier"] == 32
    assert b["parameters"]["num_fingers"] == 1


# ── T4: nfm, diff pair 4 x 4 per half ─────────────────────────────────────────

def _dp_blocks(finger_split):
    # W 8.0, nf 4 -> w_f 2.0
    return [_block(_dev(0, NFET, 8.0, 0.5, 4, 4, "outp", "inn", "tail"), finger_split),
            _block(_dev(1, NFET, 8.0, 0.5, 4, 4, "outn", "inp", "tail"), finger_split)]


def _group(topology, bids):
    return {"group_id": 0, "topology_type": topology, "block_ids": bids,
            "wells": [{"bulk": "VSS", "polarity": "nmos", "block_ids": bids, "mirror": None}],
            "symmetry": None, "ungroup": False}


_NO_SYM = {"groups": [], "symmetric_net_pairs": [], "self_symmetric_nets": []}


def test_t4_diff_pair_splits():
    blocks = _dp_blocks("off")
    g = bp.add_structures([_group("diff_pair", [0, 1])], blocks, _NO_SYM, [], PDK, None,
                          finger_split="nfm")[0]
    vs = g["matching_variants"]
    # [RULE] N 16 -> (2,8), (4,4), (8,2), (16,1); [D2] M' >= 2 drops (16,1)
    assert {v["split"]["nf"] for v in vs} == {2, 4, 8}
    for v in vs:
        nf = v["split"]["nf"]
        m = 16 // nf
        assert v["split"]["copies"] == {0: m, 1: m}
        assert v["unit_pcell"]["nf"] == nf
        assert v["unit_pcell"]["w"] == pytest.approx(2.0, abs=TOL)
        assert _slots_of(v, 0) == m and _slots_of(v, 1) == m


# ── T5: nfm, group with an N <= 4 member = off ────────────────────────────────

def _sink_mirror():
    # [NET] sink mirror: M4 1 x 2 (N 2) diode, M9 1 x 32 output, W 3.48 L 1.93
    return [_block(_dev(0, NFET_LVT, 3.48, 1.93, 1, 2, "vbn", "vbn", "VSS")),
            _block(_dev(1, NFET_LVT, 3.48, 1.93, 1, 32, "out", "vbn", "VSS"))]


def test_t5_group_with_small_member_does_not_split():
    off = bp.add_structures([_group("current_mirror", [0, 1])], _sink_mirror(), _NO_SYM, [], PDK, None)
    nfm = bp.add_structures([_group("current_mirror", [0, 1])], _sink_mirror(), _NO_SYM, [], PDK, None,
                            finger_split="nfm")
    # [D3] M4 has N 2 <= 4 -> the group keeps its netlist split: same variants as off
    assert json.dumps(nfm[0]["matching_variants"], sort_keys=True) == \
        json.dumps(off[0]["matching_variants"], sort_keys=True)
