"""
sky130 guard-ring layers, ring-to-ring gaps and block spacing — tests of
.claude/plans/sky130_rings_and_spacing.md (T1–T11, T14), written before the implementation.

Sources of expected values (never the code under test):
  [RULE] SkyWater periphery rules (periphery.csv): nwell.2a 1.27, nwell.8 2.0, n/psd.2 0.38,
         n/psd.5b 0.125, difftap.10 0.18, difftap.11 0.13, difftap.19 0.33, difftap.20 0.43,
         difftap.22 0.18, hvi.2a 0.70, hvi.5 0.70, dnwell.3 6.3, nwell.5 0.4, nwell.7 4.5,
         pwres.2 W = 2.65; m3.2 0.30; capm.11 1.34 (magic)
  [GEO]  a gap is measured between the outer edges of two blocks: p-ring edge = psdm (0.125
         beyond its tap), n-ring edge = n-well, HV ring edge = hvi, riso edge = n-well (0.4
         outside its deep n-well), MIM edge = met3 (the
         PCell draws it 0.20 outside capm on three sides, 1.66 on the fourth)
  [NET]  the netlist text below
  [USER] 2026-11-22: smallest gap that passes DRC, no margin; deep n-well on the netlist's VDD
  [MAGIC] sky130A.tech, cifinput "layer pwell": p-tap grown 0.13, gaps up to 2 x 0.42 closed -> an
         n-well wall of exactly 0.84 (nwell.1) vanishes in extraction, 0.85 does not (measured 2026-11-22)
"""
import copy
import importlib.util
import math
import random
import sys
from pathlib import Path

import pytest

import milp
import pcell
import structure_placer
from bstar_topology import _contour_query
from hierarchy_builder import COMPOSITE_ID_BASE, build_composite_blocks
from spacing import compute_block_spacing

_SCRIPTS = Path(__file__).resolve().parents[2]
_WORKDIR = _SCRIPTS.parent


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


g013 = _load("g013_rings", _SCRIPTS / "013_deviceGenerator.py")
export_gds = _load("export_gds_rings", _WORKDIR / "pdk" / "export_gds.py")

PDK = pcell.load_pdk("sky130")
PR = "sky130_fd_pr__"
TOL = 1e-6
# Approved 2026-12-07: pdk.json from the KLayout decks only; they lack nwell.8, nwell.7, dnwell.3
OPEN_057 = pytest.mark.xfail(strict=True, reason="OPEN-057: rule missing from the KLayout DRC decks")
P = f"{PR}pfet_01v8 W=4 L=0.5 nf=2 m=2"

C1 = f"""* cascode current mirror, cascode bulks on their own sources (n1, n2)
.subckt c1 iref iout vbc vdd vss
XMp1 n1 iref vdd vdd {P}
XMp2 n2 iref vdd vdd {P}
XMp3 iref vbc n1 n1 {P}
XMp4 iout vbc n2 n2 {P}
.ends c1
"""
RES = f"""* p+ diffusion resistors on vdd, isolated p-well resistor with its well on vdd
.subckt r a1 a2 b1 b2 c1 c2 vdd vss
XR1 a1 a2 vdd {PR}res_generic_pd L=4.2 W=0.84 m=1
XR2 b1 b2 vdd {PR}res_generic_pd__hv L=4.2 W=0.84 m=1
XR3 c1 c2 vdd {PR}res_iso_pw L=26.5 W=2.65 m=1
.ends r
"""
RES_WIDE = f"""* isolated p-well resistor of illegal width
.subckt r2 a1 a2 b1 b2 vdd vss
XR1 a1 a2 vdd {PR}res_iso_pw L=26.5 W=5.3 m=1
XR2 b1 b2 vss {PR}res_high_po_0p69 L=5 m=1
.ends r2
"""

_CACHE = {}


def _run(text, tmp_path_factory):
    if text not in _CACHE:
        f = tmp_path_factory.mktemp("rings") / "n.spice"
        f.write_text(text)
        _CACHE[text] = g013.run(str(f), 1, pdk="sky130")
    return _CACHE[text]


def _multi_well(data):
    return [v for g in data["groups"] for v in g.get("matching_variants") or [] if "parts" in v]


def _gap_min(section, a, b):
    s = PDK[section]
    return (s.get(f"{a}|{b}") or s[f"{b}|{a}"])["min"]


# ── Phase 1: multi-well export ────────────────────────────────────────────────

def test_t1_dummy_of_multi_well_block_has_model_and_pcell(tmp_path_factory):
    # Regression OPEN-037: export_gds raised KeyError('dummies') on multi-well composites;
    # cause: compose_wells dropped the parts' dummies. [NET] every well of c1 holds pfet_01v8
    vs = _multi_well(_run(C1, tmp_path_factory))
    assert vs
    for v in vs:
        dummies = [s for s in v["slots"] if s["block_id"] is None]
        assert dummies
        for s in dummies:
            d = export_gds.dummy_of(v, s)
            assert d["model"] == f"{PR}pfet_01v8" and {"w", "l", "nf"} <= set(d["pcell"])


def test_t2_merge_rows_never_span_two_wells(tmp_path_factory):
    # Regression OPEN-038: implant rows of a multi-well block were grouped by row number alone;
    # cause: parts reuse row numbers. [RULE] one well = one bulk net: no fill across wells
    for v in _multi_well(_run(C1, tmp_path_factory)):
        rows = {}
        for s in v["slots"]:
            rows.setdefault(export_gds.row_key(s), []).append(s)
        for slots in rows.values():
            inside = [i for i, r in enumerate(v["guard_rings"])
                      if all(r["opening"]["x_min"] < s["x"] < r["opening"]["x_max"]
                             and r["opening"]["y_min"] < s["y"] < r["opening"]["y_max"] for s in slots)]
            assert len(inside) == 1


# ── Phase 2: ring data ────────────────────────────────────────────────────────

@pytest.mark.parametrize("model, ring", [
    ("nfet_01v8", "p_ring"), ("pfet_01v8", "n_ring"), ("res_high_po_0p69", "p_ring"), ("res_generic_nd", "p_ring"),
    ("pfet_g5v0d10v5", "n_ring_hv"), ("nfet_g5v0d10v5", "p_ring_hv"), ("nfet_03v3_nvt", "p_ring_hv"),
    ("nfet_05v0_nvt", "p_ring_hv"), ("res_generic_nd__hv", "p_ring_hv"), ("res_generic_pd__hv", "n_ring_hv"),
    ("res_generic_pd", "n_ring"), ("res_iso_pw", None),
])
def test_t3_ring_of_model(model, ring):
    # Regression OPEN-039/040/041: one ring per class; p+ resistors sat in a p-ring, HV devices in
    # a ring without hvi, the p-well resistor without deep n-well.
    # [RULE] n/psd.8: p+ diffusion needs n-well below; difftap.19/22: HV taps in HV well / hvi
    assert PDK["devices"][PR + model]["ring"] == ring


@pytest.mark.parametrize("ring, layers, enclosure", [
    ("p_ring", set(), None), ("n_ring", {(64, 20)}, 0.18),                          # difftap.10
    ("n_ring_hv", {(64, 20), (75, 20)}, 0.33), ("p_ring_hv", {(75, 20)}, 0.18),     # difftap.19, difftap.22
])
def test_t4_ring_fills(ring, layers, enclosure):
    fills = PDK["guard_rings"][ring]["fill"]
    assert {tuple(f["layer"]) for f in fills} == layers
    assert all(f["enclosure"] == pytest.approx(enclosure, abs=TOL) for f in fills)


@pytest.mark.parametrize("a, b, gap", [
    ("n_ring", "n_ring", 1.27), ("p_ring", "p_ring", 0.38), ("p_ring", "n_ring", 0.13 - 0.125),
    pytest.param("n_ring_hv", "n_ring_hv", 2.0, marks=OPEN_057), pytest.param("n_ring_hv", "n_ring", 2.0, marks=OPEN_057),
    ("n_ring_hv", "p_ring", 0.43 - 0.125),
    ("p_ring_hv", "p_ring_hv", 0.70), ("p_ring_hv", "n_ring", 0.70), ("p_ring_hv", "n_ring_hv", 0.70),
    ("riso", "riso", 6.3 - 2 * 0.4), pytest.param("riso", "n_ring", 4.5 - 0.4, marks=OPEN_057),
])
def test_t5_ring_to_ring_gap(a, b, gap):
    # [RULE][GEO]; p_ring_hv|p_ring_hv is hvi.2a, p_ring_hv|n_ring hvi.5, n_ring|n_ring nwell.2a, ...
    assert _gap_min("structure_gap", a, b) == pytest.approx(gap, abs=TOL)


def test_t6_p_diffusion_resistor_in_n_well(tmp_path_factory):
    # Regression OPEN-040: the p-ring of a res_generic_pd on vdd tied vdd to the substrate. [NET]
    d = _run(RES, tmp_path_factory)
    names = {b["block_id"]: b["inst"] for b in d["blocks"]}
    got = {names[g["block_ids"][0]]: g["matching_variants"][0] for g in d["groups"] if g.get("matching_variants")}
    for inst, ring in (("xr1", "n_ring"), ("xr2", "n_ring_hv")):
        assert got[inst]["guard_ring"]["ring"] == ring
        assert {p["net"] for p in got[inst]["routing"]["power_pins"]} == {"vdd"}


def test_t7_isolated_p_well_resistor(tmp_path_factory):
    # Regression OPEN-041: res_iso_pw drawn without deep n-well and n-well ring.
    # [GEO] PCell frame at W 2.65, L 26.5: n-well 1.43 beyond W, 2.22 beyond L on each side
    d = _run(RES, tmp_path_factory)
    b = next(b for b in d["blocks"] if b["inst"] == "xr3")
    v = next(v for v in b["variants"] if v["is_used"])
    assert v["guard_ring"] is None
    bb = v["main_bbox"]
    assert sorted((bb["x_max"], bb["y_max"])) == pytest.approx([2.65 + 2 * 1.43, 26.5 + 2 * 2.22], abs=TOL)
    nets = {p["terminal"]: p["net"] for dev in v["detail"]["devices"] for p in dev["pins"]}
    assert nets == {"n1": "c1", "n2": "c2", "substrate": "vdd"}


def test_t7_isolated_p_well_resistor_width_is_fixed(tmp_path_factory):
    # [RULE] pwres.2: min/max width 2.65
    d = _run(RES_WIDE, tmp_path_factory)
    b = next(b for b in d["blocks"] if b["inst"] == "xr1")
    assert "2.65" in b["error"]


# ── Phase 3: block spacing ────────────────────────────────────────────────────

def _sp(a, b):
    key = lambda k: "+".join(f"sky130:{x}" for x in k.split("+"))
    return compute_block_spacing({"device_type": "x", "spacing_key": key(a)}, {"device_type": "x", "spacing_key": key(b)})


@pytest.mark.parametrize("a, b, gap", [
    ("n_ring", "n_ring", 1.27), ("p_ring", "p_ring", 0.38), ("p_ring", "n_ring", 0.30),       # nwell.2a, n/psd.2, m3.2
    pytest.param("n_ring_hv", "n_ring", 2.0, marks=OPEN_057), ("n_ring_hv", "p_ring", 0.43 - 0.125),
    ("p_ring_hv", "p_ring_hv", 0.70), ("p_ring_hv", "n_ring", 0.70),
    ("n_ring", "cap", 1.34 - 0.20), ("p_ring", "cap", 1.34 - 0.20),                           # capm.11
    ("riso", "riso", 6.3 - 2 * 0.4), pytest.param("riso", "n_ring", 4.5 - 0.4, marks=OPEN_057),
    pytest.param("n_ring+p_ring", "riso", 4.5 - 0.4, marks=OPEN_057), ("n_ring+p_ring", "n_ring", 1.27),  # T9: worst member
])
def test_t8_t9_block_spacing(a, b, gap):
    # Regression OPEN-006: sky130 blocks were spaced by gpdk090 rules (same type 0.2 / 0.3) [RULE][GEO][USER]
    for s in (_sp(a, b), _sp(b, a)):
        assert (s.x_spacing, s.y_spacing) == pytest.approx((gap, gap), abs=TOL)


def test_t9_gpdk090_spacing_unchanged():
    # gpdk090_device_rules.json between_topologies: same_cellNames 0.2 / 0.3, different_bulks 2 / 3
    n, p = {"device_type": "nmos_rvt"}, {"device_type": "pmos_rvt"}
    assert tuple(compute_block_spacing(n, n)) == pytest.approx((0.2, 0.3))
    assert tuple(compute_block_spacing(n, p)) == pytest.approx((2.0, 3.0))


def test_t9_012_blocks_and_composites_carry_the_key(tmp_path_factory):
    # [NET] c1: one group of pfet_01v8 in n-rings
    d = _run(C1, tmp_path_factory)
    by_id = {b["block_id"]: b for b in d["blocks"]}
    assert {b["spacing_key"] for b in by_id.values()} == {"sky130:n_ring"}
    comps, _ = build_composite_blocks([g for g in d["groups"] if g.get("matching_variants")], by_id)
    assert comps and all(c["spacing_key"] == "sky130:n_ring" for c in comps)


def test_t10_bstar_contour_keeps_the_corner_distance():
    # [RULE] nwell.2a is Euclidean, but B* follows the ILP's L4 (full x- or full y-spacing):
    # block above-right of a 10 x 5 block, x offset 0.5 < 1.27 → y ≥ 5 + 1.27 = 6.27
    k = "sky130:n_ring"
    y = _contour_query([(0.0, 10.0, 0.0, 5.0, k)], 10.5, 15.5, frozenset({k}))
    assert y == pytest.approx(6.27, abs=TOL)


def _dist(a, b):
    dx, dy = max(a[0] - b[2], b[0] - a[2], 0.0), max(a[1] - b[3], b[1] - a[3], 0.0)
    return math.hypot(dx, dy)


def _o101():
    if "o101_rings" not in _CACHE:
        o = _load("o101_rings", _SCRIPTS / "101_placementOptimizer.py")
        o.WARMUP_N_RUNS, o.USE_CONTOUR_BASELINE, o.SA_MAX_ITER, o.RUN_MODE = 0, False, 3000, ""
        _CACHE["o101_rings"] = o
    return _CACHE["o101_rings"]


@pytest.mark.parametrize("pair", [("SequencePairTopology", "SimulatedAnnealingOptimizer", ""),
                                  ("BStarTopology", "SimulatedAnnealingOptimizer", ""),
                                  ("ILPTopology", "ILPOptimizer", "highs"),
                                  ("ILPTopology", "ILPOptimizer", "gurobi")],
                         ids=["SP", "BStar", "ILP-highs", "ILP-gurobi"])
@pytest.mark.parametrize("netlist", ["sky01_ota1", "sky10_ex_cascode_mirror_bulk_src", "sky13_ex_bulk_driven_dp",
                                     "sky15_ex_ota_cascode_load"])
def test_t11_final_placement_keeps_every_ring_gap(netlist, pair):
    # Regression OPEN-006: saved placements had n-wells 0.2-0.3 apart (nwell.2a 1.27), wells on
    # vinn / vdd included. Euclidean gap of every block pair ≥ the block gap of their keys.
    # PSO is left out (OPEN-003: overlaps and spacing are only a penalty there).
    if pair[2] == "gurobi" and not milp.gurobi_licensed():
        pytest.skip("no gurobipy or no full Gurobi licence")
    if netlist not in _CACHE:
        _CACHE[netlist] = g013.run(str(_WORKDIR / "#Netlists" / f"{netlist}.sp"), 1, pdk="sky130")
    data, o101 = _CACHE[netlist], _o101()
    o101.TOPOLOGY, o101.OPTIMIZER, backend = pair
    if backend:
        o101.ILP_SOLVER_PARAMS.backend = backend
    random.seed(0)
    out = o101.run(copy.deepcopy(data))
    rects = {b: tuple(p["main_bbox"][k] for k in ("x_min", "y_min", "x_max", "y_max"))
             for b, p in out["placement"]["placed_blocks"].items() if not b.startswith("__")}
    by_id = {b["block_id"]: b for b in data["blocks"] if "error" not in b}
    key = {str(i): b["spacing_key"] for i, b in by_id.items()}
    comps, inside = build_composite_blocks([g for g in data["groups"] if g.get("matching_variants")], by_id)
    key.update({str(c["block_id"]): c["spacing_key"] for c in comps})
    # 101 returns an empty placement when the placer fails: every block must be there
    assert set(rects) == {str(c["block_id"]) for c in comps} | {str(b) for b in by_id if b not in inside}
    bids = sorted(rects)
    for i, a in enumerate(bids):
        for b in bids[i + 1:]:
            need = compute_block_spacing({"spacing_key": key[a]}, {"spacing_key": key[b]}).x_spacing
            assert _dist(rects[a], rects[b]) >= need - 2e-6, (a, key[a], b, key[b], need)


# ── Phase 4: deep n-well NMOS ─────────────────────────────────────────────────

N = f"{PR}nfet_01v8 W=4 L=0.5 nf=2 m=2"
NSF = f"""* NMOS source follower, bulk = source
.subckt nsf vin vout vbn vdd vss
XMn1 vdd vin vout vout {N}
XMn2 vout vbn vss vss {N}
.ends nsf
"""
NPAIR = f"""* cascode mirror, cascode bulks on their own sources (C1 with NMOS)
.subckt c1n iref iout vbc vdd vss
XMn1 n1 iref vss vss {N}
XMn2 n2 iref vss vss {N}
XMn3 iref vbc n1 n1 {N}
XMn4 iout vbc n2 n2 {N}
.ends c1n
"""
NSF_TWO_SUPPLIES = NSF.replace("vdd vss\nXMn1", "vdd vdda vss\nXMp9 vdda vin vdda vdda " + P + "\nXMn1").replace(".ends nsf", "XMp8 x vin vdd vdd " + P + "\nXMn7 x vbn vss vss " + N + "\n.ends nsf")
# [RULE] tap to n-well 0.13 (difftap.11), ring edge 0.125 beyond its tap, frame 1.03 + 0.4 wide
# (nwell.6, nwell.5): the box grows by 0.13 - 0.125 + 1.43 on each side
BAND = 0.13 - 0.125 + 1.03 + 0.4
WALL = 0.85 + 2 * (0.13 - 0.125)        # [MAGIC] p-ring edge to p-ring edge


def _framed(data):
    return [(g, v) for g in data["groups"] for v in g.get("matching_variants") or []
            if any(r["ring"] == "dnw_frame" for r in v.get("guard_rings") or [])]


def test_t12_source_follower_gets_a_deep_n_well(tmp_path_factory):
    # Regression OPEN-045 (bulk_aware_wells D3): an NMOS with bulk off ground was an error. [NET][USER][RULE]
    d = _run(NSF, tmp_path_factory)
    names = {b["block_id"]: b["inst"] for b in d["blocks"]}
    got = _framed(d)
    assert {tuple(names[b] for b in g["block_ids"]) for g, _ in got} == {("xmn1",)}     # xmn2: bulk vss, no frame
    for g, v in got:
        ring, frame = v["guard_rings"]
        assert (ring["ring"], ring["tie"].lower(), frame["tie"].lower()) == ("p_ring", "vout", "vdd")
        for a in "xy":
            assert ring["bbox"][f"{a}_min"] == pytest.approx(BAND, abs=TOL)
        assert v["width_um"] == pytest.approx(ring["bbox"]["x_max"] + BAND, abs=TOL)
        assert v["height_um"] == pytest.approx(ring["bbox"]["y_max"] + BAND, abs=TOL)
        assert g["spacing_key"] == "sky130:dnw_frame"
        pins = {(p["net"].lower(), p["side"]) for p in v["routing"]["power_pins"]}
        assert {("vdd", s) for s in ("left", "right", "top", "bottom")} <= pins


def test_t13_wells_of_one_group_share_the_deep_n_well(tmp_path_factory):
    # [USER][MAGIC] wells n1, n2 (bulks off ground) and vss of one group: one frame, p-rings apart by
    # the n-well wall, every ring on its own bulk
    d = _run(NPAIR, tmp_path_factory)
    got = [v for _, v in _framed(d) if len(v["guard_rings"]) > 2]
    assert got
    for v in got:
        rings, frames = [r for r in v["guard_rings"] if r["ring"] == "p_ring"], [r for r in v["guard_rings"] if r["ring"] == "dnw_frame"]
        assert len(frames) == 1 and {r["tie"].lower() for r in rings} == {"vss", "n1", "n2"}
        box = lambda r: tuple(r["bbox"][k] for k in ("x_min", "y_min", "x_max", "y_max"))
        dists = [_dist(box(a), box(b)) for i, a in enumerate(rings) for b in rings[i + 1:]]
        assert min(dists) == pytest.approx(WALL, abs=TOL)
        for r in rings:
            assert min(box(r)[0], box(r)[1], v["width_um"] - box(r)[2], v["height_um"] - box(r)[3]) >= BAND - TOL


def test_t12_two_supplies_is_an_error(tmp_path):
    # [USER] the frame goes to the netlist's only VDD; with two there is no default
    f = tmp_path / "n.spice"
    f.write_text(NSF_TWO_SUPPLIES)
    with pytest.raises(ValueError, match="(?i)vdd.*vdda|vdda.*vdd"):
        g013.run(str(f), 1, pdk="sky130")


@OPEN_057
def test_t12_block_next_to_a_deep_n_well():
    # [RULE][GEO] dnwell.3 6.3 and nwell.7 4.5, n-well 0.4 outside the deep n-well
    assert _sp("dnw_frame", "dnw_frame").x_spacing == pytest.approx(6.3 - 0.8, abs=TOL)
    assert _sp("dnw_frame", "n_ring").x_spacing == pytest.approx(4.5 - 0.4, abs=TOL)


# ── Phase 5: latch-up ─────────────────────────────────────────────────────────

def test_t14_no_variant_farther_than_15um_from_its_ring():
    # Regression OPEN-043: devices > 15 µm from the ring tap. [RULE] LU.2 / LU.3: every point of an
    # opening is within 15 of the ring when its shorter side is ≤ 30. sky01 group of 4 variants
    # (openings 26.9 x 55.3, 21.3 x 77.3, 46.1 x 27.5, 35.3 x 38.6 before): the last one goes.
    data = g013.run(str(_WORKDIR / "#Netlists" / "sky01_ota1.sp"), 1, pdk="sky130")
    side = lambda v: min(v["guard_ring"]["opening"][f"{a}_max"] - v["guard_ring"]["opening"][f"{a}_min"] for a in "xy")
    seen = 0
    for g in data["groups"]:
        vs = [v for v in g.get("matching_variants") or [] if v.get("guard_ring")]
        if any(side(v) <= 30.0 for v in vs):
            seen += 1
            assert all(side(v) <= 30.0 + TOL for v in vs), (g["group_id"], [round(side(v), 1) for v in vs])
    assert seen
