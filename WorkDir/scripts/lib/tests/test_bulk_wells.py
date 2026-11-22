"""
Bulk-aware groups and wells — tests written before the implementation planned in
.claude/plans/bulk_aware_wells.md (Phase 0, approved 2026-11-19).

Sources of expected values:
  [R1..R8] the plan's rules §1 (one well = one bulk net, arrays per bulk net, mirrored wells for
           symmetric bulk nets, ties per well, different-potential gap, checks), agreed with the
           analog review (Gemini 4 Neon as layout engineer, 2026-11-19)
  [D1..D3] the plan's decisions §8 (mismatched bulks on matched devices → error; wells in 012;
           NMOS bulk ≠ VSS → error)
  [NET]    the netlist text below (which device has which bulk net)
  [PDK]    sky130 nwell.2a: n-well to n-well spacing 1.27 µm (pdk.json structure_gap n_ring|n_ring)

Output contract assumed (new keys):
  groups[].wells = [{"bulk": net, "polarity": "p"|"n", "block_ids": [...], "mirror": index | None}]
  012 variant: one ring → "guard_ring", several → "guard_rings"; every ring dict carries
  "tie" (the net of ring, taps and dummies), "opening" and "bbox" ({x_min, y_min, x_max, y_max},
  the ring's outer extent incl. well fill) in the variant's frame (the frame of "slots").
  building_blocks: a bulk-driven pair is {"type": "dp", "bulk_driven": True, ...}.
"""
import importlib.util
import logging
from pathlib import Path

import pytest

import pcell

_SCRIPTS = Path(__file__).resolve().parents[2]


def _load(name, file):
    spec = importlib.util.spec_from_file_location(name, _SCRIPTS / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


g011 = _load("g011_bulk", "011_netlisBlocksGenerator.py")
g012 = _load("g012_bulk", "012_pdkDeviceGenerator.py")

PDK = pcell.load_pdk("sky130")
NWELL_GAP = 1.27       # [PDK] nwell.2a
TOL = 1e-6
P = "sky130_fd_pr__pfet_01v8 W=4 L=0.5 nf=2 m=2"
N = "sky130_fd_pr__nfet_01v8 W=4 L=0.5 nf=2 m=2"


# ── netlists (sky130 for 012; gpdk090 copies for 011 where the case is checked there) ─────

C1 = f"""* cascode current mirror, cascode bulks on their own sources (n1, n2)
.subckt c1 iref iout vbc vdd vss
XMp1 n1 iref vdd vdd {P}
XMp2 n2 iref vdd vdd {P}
XMp3 iref vbc n1 n1 {P}
XMp4 iout vbc n2 n2 {P}
.ends c1
"""
C1_REVERSED = f"""* C1 with the instance order reversed
.subckt c1r iref iout vbc vdd vss
XMp4 iout vbc n2 n2 {P}
XMp3 iref vbc n1 n1 {P}
XMp2 n2 iref vdd vdd {P}
XMp1 n1 iref vdd vdd {P}
.ends c1r
"""
C2 = f"""* same mirror, every bulk on vdd
.subckt c2 iref iout vbc vdd vss
XMp1 n1 iref vdd vdd {P}
XMp2 n2 iref vdd vdd {P}
XMp3 iref vbc n1 vdd {P}
XMp4 iout vbc n2 vdd {P}
.ends c2
"""
C3 = f"""* PMOS diff pair in one well tied to the common source
.subckt c3 vinp vinn vout vbp vdd vss
XMp5 tail vbp vdd vdd {P}
XMp1 x1 vinp tail tail {P}
XMp2 vout vinn tail tail {P}
XMn1 x1 x1 vss vss {N}
XMn2 vout x1 vss vss {N}
.ends c3
"""
C4 = f"""* bulk-driven PMOS diff pair: gates on one bias, inputs on the bulks
.subckt c4 vinp vinn vout vbg vbp vdd vss
XMp5 tail vbp vdd vdd {P}
XMp1 x1 vbg tail vinp {P}
XMp2 vout vbg tail vinn {P}
XMn1 x1 x1 vss vss {N}
XMn2 vout x1 vss vss {N}
.ends c4
"""
C6 = f"""* NMOS diff pair + C1 cascode load (cascode bulks p1, p2)
.subckt c6 vinp vinn vout vbc vbn vdd vss
XMn1 x1 vinp tail vss {N}
XMn2 vout vinn tail vss {N}
XMn5 tail vbn vss vss {N}
XMp1 p1 x1 vdd vdd {P}
XMp2 p2 x1 vdd vdd {P}
XMp3 x1 vbc p1 p1 {P}
XMp4 vout vbc p2 p2 {P}
.ends c6
"""
DP_ONE_SIDED = f"""* PMOS diff pair, only one side bulk = tail
.subckt e1 vinp vinn vout vbp vdd vss
XMp5 tail vbp vdd vdd {P}
XMp1 x1 vinp tail tail {P}
XMp2 vout vinn tail vdd {P}
XMn1 x1 x1 vss vss {N}
XMn2 vout x1 vss vss {N}
.ends e1
"""
NMOS_OWN_BULK = f"""* NMOS source follower with bulk = source (needs a deep n-well)
.subckt e2 vin vout vbn vdd vss
XMn1 vdd vin vout vout {N}
XMn2 vout vbn vss vss {N}
.ends e2
"""
STACK_GPDK = """* long-L series stack (same gate), lower device bulk on its own source
.subckt s1 vin out VDDA VSSA
mp1 mid vin VDDA VDDA pmos_rvt W=4 Nf=2 M=2
mp2 out vin mid mid pmos_rvt W=4 Nf=2 M=2
mn1 out vin VSSA VSSA nmos_rvt W=2 Nf=2 M=2
.ends s1
"""
C1_GPDK = """* C1 for the gpdk090 path
.subckt c1g iref iout vbc VDDA VSSA
mp1 n1 iref VDDA VDDA pmos_rvt W=4 Nf=2 M=2
mp2 n2 iref VDDA VDDA pmos_rvt W=4 Nf=2 M=2
mp3 iref vbc n1 n1 pmos_rvt W=4 Nf=2 M=2
mp4 iout vbc n2 n2 pmos_rvt W=4 Nf=2 M=2
.ends c1g
"""
C4_GPDK = """* C4 for the gpdk090 path
.subckt c4g vinp vinn vout vbg vbp VDDA VSSA
mp5 tail vbp VDDA VDDA pmos_rvt W=4 Nf=2 M=2
mp1 x1 vbg tail vinp pmos_rvt W=4 Nf=2 M=2
mp2 vout vbg tail vinn pmos_rvt W=4 Nf=2 M=2
mn1 x1 x1 VSSA VSSA nmos_rvt W=2 Nf=2 M=2
mn2 vout x1 VSSA VSSA nmos_rvt W=2 Nf=2 M=2
.ends c4g
"""
DP_ONE_SIDED_GPDK = """* DP_ONE_SIDED for the gpdk090 path
.subckt e1g vinp vinn vout vbp VDDA VSSA
mp5 tail vbp VDDA VDDA pmos_rvt W=4 Nf=2 M=2
mp1 x1 vinp tail tail pmos_rvt W=4 Nf=2 M=2
mp2 vout vinn tail VDDA pmos_rvt W=4 Nf=2 M=2
mn1 x1 x1 VSSA VSSA nmos_rvt W=2 Nf=2 M=2
mn2 vout x1 VSSA VSSA nmos_rvt W=2 Nf=2 M=2
.ends e1g
"""


# ── helpers ───────────────────────────────────────────────────────────────────

_CACHE = {}


def _run(gen, text, tmp_path_factory):
    """011 / 012 run on an inline netlist; cached per (generator, netlist)."""
    key = (gen.__name__, text)
    if key not in _CACHE:
        f = tmp_path_factory.mktemp("bulk") / ("n.sp" if gen is g011 else "n.spice")
        f.write_text(text)
        _CACHE[key] = gen.run(str(f), 1)
    return _CACHE[key]


def _names(data):
    return {b["block_id"]: b["inst"] for b in data["blocks"] if "error" not in b}


def _group_of(data, insts):
    """The group whose members are exactly the given instance names."""
    name = _names(data)
    for g in data["groups"]:
        if {name[b] for b in g["block_ids"] if b in name} == set(insts):
            return g
    raise AssertionError(f"no group with members {sorted(insts)}: "
                         f"{[sorted(name[b] for b in g['block_ids'] if b in name) for g in data['groups']]}")


def _wells(data, group):
    """{bulk net: frozenset(instances)} and the mirrored bulk pairs of a group."""
    name = _names(data)
    ws = group["wells"]
    by_bulk = {w["bulk"].lower(): frozenset(name[b] for b in w["block_ids"]) for w in ws}
    mirrors = {frozenset((w["bulk"].lower(), ws[w["mirror"]]["bulk"].lower())) for w in ws if w["mirror"] is not None}
    return by_bulk, mirrors


def _rings(v):
    return v.get("guard_rings") or [v["guard_ring"]]


def _inside(slot, opening):
    cx, cy = slot["x"] + slot["w"] / 2, slot["y"] + slot["h"] / 2
    return opening["x_min"] < cx < opening["x_max"] and opening["y_min"] < cy < opening["y_max"]


def _device_ties(data, v):
    """{instance: set of ring ties of the rings its copies sit in}."""
    name = _names(data)
    out = {}
    for s in v["slots"]:
        if s["block_id"] is None:
            continue
        ties = {r["tie"].lower() for r in _rings(v) if _inside(s, r["opening"])}
        assert len(ties) == 1, f"slot of {name[s['block_id']]} lies in {len(ties)} rings"
        out.setdefault(name[s["block_id"]], set()).update(ties)
    return out


def _bulk(data, inst):
    b = next(b for b in data["blocks"] if b.get("inst") == inst)
    return b["terminals"]["bulk"].lower()


def _assert_every_device_in_its_bulk_well(data, group):
    # [R1][R6] each copy sits in the ring tied to its own bulk net
    name = _names(data)
    for v in group["matching_variants"]:
        ties = _device_ties(data, v)
        for b in group["block_ids"]:
            assert ties[name[b]] == {_bulk(data, name[b])}, (name[b], ties[name[b]])


def _gap(a, b):
    """Edge-to-edge distance of two boxes (0 when they touch or overlap)."""
    dx = max(a["x_min"] - b["x_max"], b["x_min"] - a["x_max"], 0.0)
    dy = max(a["y_min"] - b["y_max"], b["y_min"] - a["y_max"], 0.0)
    return max(dx, dy) if min(dx, dy) == 0 else (dx * dx + dy * dy) ** 0.5


def _centre(box):
    return (box["x_min"] + box["x_max"]) / 2, (box["y_min"] + box["y_max"]) / 2


# ── B1: cascode mirror with cascode bulks n1 / n2 ─────────────────────────────

def test_b1_cascode_mirror_wells_012(tmp_path_factory):
    # [NET] mp1/mp2 bulk vdd, mp3 bulk n1, mp4 bulk n2; [R1][R3] one group, three wells;
    # [R5] n1/n2 are the sources of the symmetric pair mp3/mp4 → mirrored wells
    d = _run(g012, C1, tmp_path_factory)
    g = _group_of(d, {"xmp1", "xmp2", "xmp3", "xmp4"})
    by_bulk, mirrors = _wells(d, g)
    assert by_bulk == {"vdd": {"xmp1", "xmp2"}, "n1": {"xmp3"}, "n2": {"xmp4"}}
    assert mirrors == {frozenset(("n1", "n2"))}
    assert all(w["polarity"] == "p" for w in g["wells"])
    for v in g["matching_variants"]:
        assert sorted(r["tie"].lower() for r in _rings(v)) == ["n1", "n2", "vdd"]
    _assert_every_device_in_its_bulk_well(d, g)


def test_b1_cascode_mirror_wells_011(tmp_path_factory):
    # [D2] the wells key is built on the gpdk090 path too (no rings there)
    d = _run(g011, C1_GPDK, tmp_path_factory)
    g = _group_of(d, {"mp1", "mp2", "mp3", "mp4"})
    by_bulk, mirrors = _wells(d, g)
    assert by_bulk == {"vdda": {"mp1", "mp2"}, "n1": {"mp3"}, "n2": {"mp4"}}
    assert mirrors == {frozenset(("n1", "n2"))}


# ── B2: same mirror, all bulks vdd ────────────────────────────────────────────

def test_b2_all_vdd_one_well(tmp_path_factory):
    # [NET] every bulk on vdd → [R1] one well, one ring tied to vdd, all 8 copies (4 × m=2) inside
    d = _run(g012, C2, tmp_path_factory)
    g = _group_of(d, {"xmp1", "xmp2", "xmp3", "xmp4"})
    by_bulk, mirrors = _wells(d, g)
    assert by_bulk == {"vdd": {"xmp1", "xmp2", "xmp3", "xmp4"}} and mirrors == set()
    for v in g["matching_variants"]:
        assert not v.get("guard_rings")
        assert v["guard_ring"]["tie"].lower() == "vdd"
        assert sum(1 for s in v["slots"] if s["block_id"] is not None) == 8
    _assert_every_device_in_its_bulk_well(d, g)


# ── B3: PMOS diff pair in a shared tail well ──────────────────────────────────

def test_b3_dp_shared_tail_well(tmp_path_factory):
    # [NET] mp1, mp2 bulk tail → one well tied to tail; mp5 bulk vdd stays in its own vdd ring
    d = _run(g012, C3, tmp_path_factory)
    g = _group_of(d, {"xmp1", "xmp2"})
    by_bulk, _ = _wells(d, g)
    assert by_bulk == {"tail": {"xmp1", "xmp2"}}
    for v in g["matching_variants"]:
        assert v["guard_ring"]["tie"].lower() == "tail"
    g5 = _group_of(d, {"xmp5"})
    for v in g5["matching_variants"]:
        assert v["guard_ring"]["tie"].lower() == "vdd"


# ── B4: bulk-driven diff pair ─────────────────────────────────────────────────

def test_b4_bulk_driven_dp_detected(tmp_path_factory):
    # [NET] same gate vbg, same source tail, bulks vinp / vinn → a bulk-driven dp; the input
    # nets are a symmetric net pair and mp1/mp2 a symmetric device pair
    d = _run(g011, C4_GPDK, tmp_path_factory)
    sc, name = d["symmetry_constraints"], _names(d)
    bulk_dp = [bb for bb in sc["building_blocks"] if bb["type"] == "dp" and bb.get("bulk_driven")]
    assert len(bulk_dp) == 1
    members = {name[b] for b in bulk_dp[0]["devices"]}     # building_blocks list block ids (fixed 2026-11-19, user OK)
    assert members == {"mp1", "mp2"}
    assert {frozenset((p["net_a"].lower(), p["net_b"].lower())) for p in sc["symmetric_net_pairs"]} >= {frozenset(("vinp", "vinn"))}
    pairs = {frozenset((name[a], name[b])) for cg in sc["groups"] for a, b in cg["pairs"]}
    assert frozenset(("mp1", "mp2")) in pairs


def test_b4_bulk_driven_dp_wells(tmp_path_factory):
    # [R1][R5] two wells vinp | vinn, mirrored, each device in its own well
    d = _run(g012, C4, tmp_path_factory)
    g = _group_of(d, {"xmp1", "xmp2"})
    by_bulk, mirrors = _wells(d, g)
    assert by_bulk == {"vinp": {"xmp1"}, "vinn": {"xmp2"}}
    assert mirrors == {frozenset(("vinp", "vinn"))}
    _assert_every_device_in_its_bulk_well(d, g)


# ── B5: OTA with the cascode load ─────────────────────────────────────────────

def test_b5_ota_dp_unchanged_load_split(tmp_path_factory):
    # [NET] dp bulks vss → one well; load as B1 with p1 / p2; both on the dp's axis
    d = _run(g012, C6, tmp_path_factory)
    dp = _group_of(d, {"xmn1", "xmn2"})
    assert _wells(d, dp)[0] == {"vss": {"xmn1", "xmn2"}}
    load = _group_of(d, {"xmp1", "xmp2", "xmp3", "xmp4"})
    by_bulk, mirrors = _wells(d, load)
    assert by_bulk == {"vdd": {"xmp1", "xmp2"}, "p1": {"xmp3"}, "p2": {"xmp4"}}
    assert mirrors == {frozenset(("p1", "p2"))}
    _assert_every_device_in_its_bulk_well(d, load)
    assert dp["symmetry"] and load["symmetry"] and dp["symmetry"]["axis_id"] == load["symmetry"]["axis_id"]


# ── B6: one-sided bulk on a diff pair ─────────────────────────────────────────

def test_b6_one_sided_dp_bulk_is_error_012(tmp_path):
    # [D1] matched pair with bulks tail / vdd (neither equal nor a symmetric net pair) → error
    f = tmp_path / "e1.spice"
    f.write_text(DP_ONE_SIDED)
    with pytest.raises(ValueError) as e:
        g012.run(str(f), 1)
    msg = e.value.args[0].lower()
    assert all(s in msg for s in ("xmp1", "xmp2", "tail", "vdd"))


def test_b6_one_sided_dp_bulk_is_error_011(tmp_path):
    # [D1][D2] the detection check runs on the gpdk090 path too
    f = tmp_path / "e1g.sp"
    f.write_text(DP_ONE_SIDED_GPDK)
    with pytest.raises(ValueError) as e:
        g011.run(str(f), 1)
    msg = e.value.args[0].lower()
    assert all(s in msg for s in ("mp1", "mp2", "tail", "vdda"))


# ── B7: no dependence on netlist order ────────────────────────────────────────

def test_b7_instance_order_does_not_change_wells(tmp_path_factory):
    # [R1] wells and ties follow the bulk nets, not the first member (today: _rail(mem[0]))
    a, b = _run(g012, C1, tmp_path_factory), _run(g012, C1_REVERSED, tmp_path_factory)
    members = {"xmp1", "xmp2", "xmp3", "xmp4"}
    ga, gb = _group_of(a, members), _group_of(b, members)
    assert _wells(a, ga) == _wells(b, gb)
    ties = lambda d, g: {frozenset(r["tie"].lower() for r in _rings(v)) for v in g["matching_variants"]}
    assert ties(a, ga) == ties(b, gb) == {frozenset(("vdd", "n1", "n2"))}


# ── B8: same-gate stack with different bulks is not merged ────────────────────

def test_b8_stack_with_different_bulks_not_merged(tmp_path_factory, caplog):
    # [R8] mp1 (bulk VDDA) and mp2 (bulk mid) share gate vin and the 2-connection net mid:
    # equal bulks would merge them; different bulks → two logical devices + a warning
    with caplog.at_level(logging.WARNING):
        d = _run(g011, STACK_GPDK, tmp_path_factory)
    sc, name = d["symmetry_constraints"], _names(d)
    logical = [{name[b] for b in ld} for ld in sc["logical_devices"]]
    assert {"mp1"} in logical and {"mp2"} in logical
    assert any("mp1" in r.getMessage() and "mp2" in r.getMessage() and "bulk" in r.getMessage().lower()
               for r in caplog.records if r.levelno >= logging.WARNING)


# ── B9: geometry of mirrored wells ────────────────────────────────────────────

@pytest.mark.parametrize("text, members, pair", [
    (C1, {"xmp1", "xmp2", "xmp3", "xmp4"}, ("n1", "n2")),
    (C4, {"xmp1", "xmp2"}, ("vinp", "vinn")),
], ids=["c1", "c4"])
def test_b9_mirrored_well_geometry(tmp_path_factory, text, members, pair):
    # [R5] mirrored wells: equal size, mirror images about the group's vertical axis (x = W/2),
    # same height level; [R7][PDK] differently tied n-wells ≥ 1.27 µm apart
    d = _run(g012, text, tmp_path_factory)
    g = _group_of(d, members)
    for v in g["matching_variants"]:
        rings = {r["tie"].lower(): r for r in _rings(v)}
        a, b = rings[pair[0]]["bbox"], rings[pair[1]]["bbox"]
        assert a["x_max"] - a["x_min"] == pytest.approx(b["x_max"] - b["x_min"], abs=TOL)
        assert a["y_max"] - a["y_min"] == pytest.approx(b["y_max"] - b["y_min"], abs=TOL)
        (ax, ay), (bx, by) = _centre(a), _centre(b)
        assert (ax + bx) / 2 == pytest.approx(v["width_um"] / 2, abs=PDK["grid"])
        assert ay == pytest.approx(by, abs=TOL)
        rs = list(rings.values())
        for i, r in enumerate(rs):
            for s in rs[i + 1:]:
                assert _gap(r["bbox"], s["bbox"]) >= NWELL_GAP - TOL, (r["tie"], s["tie"])


# ── B11: full 012 → 101 pipeline on multi-well structures ─────────────────────

@pytest.mark.parametrize("text, members, wells, connected", [
    (C1, {"xmp1", "xmp2", "xmp3", "xmp4"}, {"vdd", "n1", "n2"}, False),   # [NET] no other block: no access picked
    (C6, {"xmp1", "xmp2", "xmp3", "xmp4"}, {"vdd", "p1", "p2"}, True),    # [NET] x1 / vout shared with the DP
], ids=["c1", "c6"])
def test_b11_pipeline_places_multi_well_block(tmp_path_factory, text, members, wells, connected):
    # Plan §6 pin access (approved 2026-11-19): 101 finishes; every device placed once; the
    # multi-well block keeps one ring per well [R1]; where pin access picks points (a net shared
    # with another block), each became a real pin (no marker left) inside the block; P0 only from
    # a supply ring, never a signal well [R6]
    import copy
    import random
    from hierarchy_builder import COMPOSITE_ID_BASE
    o101 = _load("o101_bulk", "101_placementOptimizer.py")
    o101.WARMUP_N_RUNS = 0
    o101.USE_CONTOUR_BASELINE = False
    o101.SA_MAX_ITER = 3000
    o101.RUN_MODE = ""
    o101.TOPOLOGY, o101.OPTIMIZER = "BStarTopology", "SimulatedAnnealingOptimizer"

    data = _run(g012, text, tmp_path_factory)
    g = _group_of(data, members)
    random.seed(0)
    out = o101.run(copy.deepcopy(data))
    placed_blocks = out["placement"]["placed_blocks"]

    groups = {gr["group_id"]: gr["block_ids"] for gr in data["groups"]}
    placed = []
    for key in placed_blocks:
        if key.startswith("__"):
            continue
        bid = int(key)
        placed += groups[bid - COMPOSITE_ID_BASE] if bid >= COMPOSITE_ID_BASE else [bid]
    assert sorted(placed) == sorted(b["block_id"] for b in data["blocks"] if "error" not in b)

    pb = placed_blocks[str(COMPOSITE_ID_BASE + g["group_id"])]
    used = next(v for v in g["matching_variants"] if v["is_used"])
    rt = pb.get("routing") or used["routing"]
    assert {p["net"].lower() for p in rt["power_pins"]} == wells
    assert ("routing" in pb) == connected
    if connected:
        box = pb["main_bbox"]
        signal = [p for name, p in pb["pins"].items() if name != "P0"]
        assert signal and all(p["layer"] != "pin" for p in signal)
        for p in signal:
            assert box["x_min"] - TOL <= p["x_min"] and p["x_max"] <= box["x_max"] + TOL
            assert box["y_min"] - TOL <= p["y_min"] and p["y_max"] <= box["y_max"] + TOL
    if pb["pins"].get("P0", {}).get("net"):
        assert pb["pins"]["P0"]["net"].lower() == "vdd"


# ── B10: NMOS with bulk ≠ VSS ─────────────────────────────────────────────────

def test_b10_nmos_own_bulk_gets_a_deep_n_well(tmp_path):
    # [D3] was an error; user 2026-11-22 (plans/sky130_rings_and_spacing.md Q4): built in a deep
    # n-well, its p-ring on its own bulk (details: test_sky_rings_spacing T12)
    f = tmp_path / "e2.spice"
    f.write_text(NMOS_OWN_BULK)
    d = g012.run(str(f), 1)
    v = next(v for v in _group_of(d, {"xmn1"})["matching_variants"] if v["is_used"])
    assert {r["ring"]: r["tie"].lower() for r in v["guard_rings"]} == {"p_ring": "vout", "dnw_frame": "vdd"}
