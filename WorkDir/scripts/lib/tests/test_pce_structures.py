"""
013 builds structures for the pCell-model PDKs (plan pce_model_devices.md phase 4a, tests G1–G5
approved 2026-12-15; G6 = the existing suite: pdk.json PDKs unchanged). Written before the
implementation.

Expected values:
  G1 sky130A routing / tracks / layout_policy = today's WorkDir/pdk/sky130/pdk.json (characterized).
  G2 gf180mcuD by hand from the KLayout deck (rule_decks/metal*.rb, via*.rb): Metal1..Metal5 34/36/42/
     46/81 (gf180mcuD.layermap, pins on drawing, labels purpose 10, blockage "blk" 5); M1.1 0.23 /
     M1.2a 0.23, M2..M4 0.28 / 0.28, MT.1 0.44 / MT.2a 0.46; Via1 35, Via2 38, V1.1 = V2.1 0.26,
     enclosures V1.3a/c [0, 0.06], V1.4a/b, V2.3b/c, V2.4a/b [0.01, 0.06], V2.2a 0.26; tracks on
     Metal2: pitch 0.28 + 0.28; layout_policy as sky130 (user 2026-11-04), tap_distance_max 15.0
     (user 2026-12-15).
  G3 gf180 gate landing (rule_decks/contact.rb): contact CO.1 0.22, poly pad = 0.22 + 2 x CO.3 0.07 =
     0.36, centred on each finger (fingers 0.44..0.72 and 1.24..1.52 for l 0.28, ld 0.44:
     test_pdk_cells hand values); the metal1 pad is the gate pin; with the scanned dy the device breaks
     no rule its bare pCell does not (pins named by the conductor, metal1); one grid step (0.005) closer it does.
  G4 channel-layer insets: sky130 nfet as sky130 pdk.json's fit (inset_bottom 0, inset_top 0.02);
     gf180 nfet bottom: Nplus -0.23, poly -0.22 (test_pdk_cells hand values) -> 0.01.
  G5 013 on gf01, gf02, sky01, sky12 and sky17 (NMOS bulk off ground: deep n-well frame): every MOS
     group and every sensitive single has variants; nothing else is reported unbuilt.

Interface assumed:
  pcell.load_pdk(pdk)["routing" | "tracks" | "layout_policy"] in the pdk.json shape
  pdk_contacts.geometry(pdk, device, params, dy=None) -> pdk_cells.device_geometry with landings;
  pdk_contacts._scanned(pdk)[device] -> dy; pcell.insets(pdk, model, params) -> (bottom, top)
"""
import importlib.util
import json
import sys
from pathlib import Path

import klayout.db as pya
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pcell                 # noqa: E402
import pdk_cells             # noqa: E402
import pdk_contacts          # noqa: E402
import pdk_gaps              # noqa: E402
import pdk_rules             # noqa: E402

_WORKDIR = Path(__file__).resolve().parents[3]
_NETLISTS = _WORKDIR / "#Netlists"
TOL = 1e-6
GRID = 0.005


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


gen013 = _load("gen013_pce_g", _WORKDIR / "scripts" / "013_deviceGenerator.py")


# --- G1 / G2 routing data -----------------------------------------------------------------------

def test_g1_sky130_routing_as_pdk_json():
    old, new = pcell.load_pdk("sky130"), pcell.load_pdk("sky130A")
    assert new["routing"] == old["routing"]
    assert new["layout_policy"] == old["layout_policy"]
    keys = ("layer", "width", "space", "pitch")
    assert {k: new["tracks"][k] for k in keys} == {k: old["tracks"][k] for k in keys}


def test_g2_gf180_routing_by_hand():
    m = pcell.load_pdk("gf180mcuD")
    lay = m["routing"]["layers"]
    want = {"met1": (34, 0.23, 0.23), "met2": (36, 0.28, 0.28), "met3": (42, 0.28, 0.28),
            "met4": (46, 0.28, 0.28), "met5": (81, 0.44, 0.46)}
    for k, (gds, w, s) in want.items():
        assert lay[k]["gds"] == [gds, 0] and lay[k]["pin"] == [gds, 0]
        assert lay[k]["label"] == [gds, 10] and lay[k]["blockage"] == [gds, 5]
        assert lay[k]["width"] == pytest.approx(w) and lay[k]["space"] == pytest.approx(s)
    v1, v2 = m["routing"]["vias"]["via1"], m["routing"]["vias"]["via2"]
    assert v1["gds"] == [35, 0] and v2["gds"] == [38, 0]
    assert (v1["below"], v1["above"], v2["below"], v2["above"]) == ("met1", "met2", "met2", "met3")
    assert v1["cut"] == pytest.approx(0.26) and v2["cut"] == pytest.approx(0.26)
    assert v1["enc_below"] == pytest.approx([0.0, 0.06]) and v1["enc_above"] == pytest.approx([0.01, 0.06])
    assert v2["enc_below"] == pytest.approx([0.01, 0.06]) and v2["enc_above"] == pytest.approx([0.01, 0.06])
    assert v2["space"] == pytest.approx(0.26)
    t = m["tracks"]
    assert t["layer"] == [36, 0] and t["width"] == pytest.approx(0.28) and t["space"] == pytest.approx(0.28)
    assert t["pitch"] == pytest.approx(0.56)
    assert m["layout_policy"] == {"row_gap_poly_min": 1.0, "row_gap_round": 0.1, "tap_distance_max": 15.0}


# --- G3 gf180 gate landings ---------------------------------------------------------------------

NFET = {"w": 1.0, "l": 0.28, "ld": 0.44, "nf": 2, "grw": 0.36, "bulk": "None"}
FINGERS = ((0.44, 0.72), (1.24, 1.52))
FINGER_TOP = 1.22           # poly 0.22 past COMP (w 1): test_pdk_cells


def _region(g, name):
    ly = g["layout"]
    li = ly.find_layer(*pdk_cells._layermap("gf180mcuD")[f"{name} drawing"])
    return pya.Region(g["cell"].begin_shapes_rec(li)).merged()


def _new_hits(dy):
    # with the router's metal (S/D straps, gate via landings), as pdk_gaps scans dy (approved 2026-12-15:
    # gf180 M2.2a between the S/D strap and the gate's via landing sets dy, phase 4c)
    bare = pdk_cells.device_geometry("gf180mcuD", "nfet_03v3", NFET)
    pdk_gaps._straps("gf180mcuD", bare)
    g = pdk_contacts.geometry("gf180mcuD", "nfet_03v3", NFET, dy)
    pdk_gaps._router_metal("gf180mcuD", "nfet_03v3", g)
    base = {k for k, n in pdk_rules.violations("gf180mcuD", bare["layout"], bare["cell"]).items() if n}
    return {k for k, n in pdk_rules.violations("gf180mcuD", g["layout"], g["cell"]).items() if n} - base


def test_g3_gf180_gate_landing():
    dy = pdk_contacts._scanned("gf180mcuD")["nfet_03v3"]
    g = pdk_contacts.geometry("gf180mcuD", "nfet_03v3", NFET)
    gate = g["pins"]["G"]
    assert len(gate) == 2 and all(layer == "metal1" for layer, _ in gate)   # conductor name (approved 2026-12-15)
    sd_top = max(r[3] for t in ("S", "D") for _, r in g["pins"][t])
    assert all(r[1] > sd_top for _, r in gate)
    above = pya.Region(pya.DBox(-10, FINGER_TOP + 1e-3, 10, 10) * (1 / 0.001))
    cuts = [b.to_dtype(0.001).bbox() for b in (_region(g, "Contact") & above).each()]
    pads = [b.to_dtype(0.001).bbox() for b in ((_region(g, "Poly2") & above).merged()).each()]
    assert len(cuts) == 2 and len(pads) == 2
    for (x0, x1), c, p in zip(FINGERS, sorted(cuts, key=lambda b: b.left), sorted(pads, key=lambda b: b.left)):
        cx = (x0 + x1) / 2
        assert c.width() == pytest.approx(0.22) and c.height() == pytest.approx(0.22)
        assert c.center().x == pytest.approx(cx)
        assert p.width() == pytest.approx(0.36) and p.center().x == pytest.approx(cx)
    assert _new_hits(dy) == set()
    assert _new_hits(round(dy - GRID, 6)) != set()


# --- G4 insets ----------------------------------------------------------------------------------

def test_g4_insets():
    sky = pcell.load_pdk("sky130A")
    p = pcell.pcell_params(sky, "sky130_fd_pr__nfet_01v8", {"W": 2, "L": 0.15, "nf": 2})
    assert pcell.insets(sky, "sky130_fd_pr__nfet_01v8", p) == pytest.approx((0.0, 0.02), abs=GRID)
    gf = pcell.load_pdk("gf180mcuD")
    p = pcell.pcell_params(gf, "nfet_03v3", {"W": 1e-6, "L": 0.28e-6, "nf": 2})
    assert pcell.insets(gf, "nfet_03v3", p)[0] == pytest.approx(0.01, abs=TOL)


# --- G5 013 builds structures -------------------------------------------------------------------

G5 = [("gf180mcuD", _NETLISTS / "gf180" / n) for n in ("gf01_opc.sp", "gf02_vbgen_ota.sp")] + \
     [("sky130A", _NETLISTS / n) for n in ("sky01_ota1.sp", "sky12_ex_pdp_tail_well.sp",
                                           "sky17_ex_nmos_sf_bulk_src.sp")]
MOS = {"nmos", "pmos", "nvt"}


@pytest.mark.parametrize("pdk,netlist", G5, ids=[p.name for _, p in G5])
def test_g5_013_structures(pdk, netlist):
    out = gen013.run(str(netlist), 1, pdk=pdk)          # raises if a group cannot be built
    blocks = {b["block_id"]: b for b in out["blocks"] if "error" not in b}
    built = [g for g in out["groups"] if g.get("matching_variants")]
    in_built = {b for g in built for b in g["block_ids"]}
    for g in out["groups"]:
        cls = {blocks[b]["device_class"] for b in g["block_ids"] if b in blocks}
        if cls and cls <= MOS and g["topology_type"] != "passive_free":
            assert g.get("matching_variants"), (g["group_id"], g["topology_type"])
    singles = [g for g in out["groups"] if g["topology_type"] == "single_sensitive"]
    assert all(g["matching_variants"] for g in singles)
    assert in_built
    assert "dropped_devices" not in out
