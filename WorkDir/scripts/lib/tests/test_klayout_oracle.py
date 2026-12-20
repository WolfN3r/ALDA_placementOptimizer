"""
The PDK's own KLayout decks as the oracle for 013 on sky130A (plan pce_only_pdks
6c, D1/D2; tests approved 2026-12-15). Expected values are not ours: the layout is the PDK's pCells
(export_gds.build_block, pdk_gaps fixtures), the judge is WorkDir/pdk/sky130A/libs.tech/klayout
drc/sky130A_mr.drc (feol, beol, offgrid) and lvs/sky130.lvs, run by the `klayout` binary.

  [K0] the deck runs: two met1 boxes 0.10 apart (m1.2 min spacing 0.14) give an m1.2 marker
  [K1] every slotted variant of every golden netlist (data/golden_single_pass) gives no DRC marker
  [K2] every routed MOS variant matches its source in LVS: each member `XM<inst> d g s b model
       W=w*nf L m`, the dummies of one well merged into one device with every terminal on the
       well's bulk net (the layout merges them); members parallel in the netlist (same model, L,
       d/s, g, b) as one device of summed W, as the deck's combine merges them in the extraction
       (changed with the user's approval 2026-12-18, OPEN-065); passive and unrouted variants are
       not covered
  [K3] every minimum of gaps_sky130A.json (device gap x / y per orientation pair, structure_gap at its
       facing) built as pdk_gaps builds it: at min no marker beyond the alone fixtures of its models;
       at min - grid a marker, unless min is the bottom of the scanned range. A rule the mr deck does
       not check (FULL_ONLY: difftap.11, hvdifftap.15a, hvdifftap.20; docs periphery.html) is judged
       one grid under by the full deck drc/sky130A.lydrc: a marker of it at min - grid that is not
       there at min (D4, changed with the user's approval 2026-12-18, OPEN-066)
A golden (test_single_pass_golden) is frozen only for a netlist that passes K1 and K2 (D1).
"""
import collections
import functools
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

_SCRIPTS = Path(__file__).resolve().parents[2]
_WORKDIR = _SCRIPTS.parent
sys.path.insert(0, str(_WORKDIR / "pdk"))            # export_gds, drc_tools
import pya                                           # noqa: E402
import drc_tools                                     # noqa: E402
import export_gds                                    # noqa: E402
import pcell                                         # noqa: E402
import pdk_cells                                     # noqa: E402
import pdk_gaps                                      # noqa: E402

PDK = "sky130A"
_KLAYOUT = _WORKDIR / "pdk" / PDK / "libs.tech" / "klayout"
_DRC = {"deck": str(_KLAYOUT / "drc" / "sky130A_mr.drc"), "vars": {"feol": "true", "beol": "true", "offgrid": "true"}}
_FULL = {"deck": str(_KLAYOUT / "drc" / "sky130A.lydrc"), "vars": {},     # FEOL is off in the file
         "patch": [["FEOL    = false", "FEOL    = true"]]}
FULL_ONLY = {"klayout:difftap.11", "klayout:hvdifftap.15a", "klayout:hvdifftap.20"}
_LVS = _KLAYOUT / "lvs" / "sky130.lvs"
_LVS_VARS = {"run_mode": "flat", "spice_net_names": "true", "spice_comments": "false", "scale": "false",
             "verbose": "false", "schematic_simplify": "false", "net_only": "false", "top_lvl_pins": "false",
             "combine": "true", "purge": "false", "purge_nets": "false", "convert_subckts": "true"}
_NETS = ["a01_adder", "a06_cascode_current_mirror_ota", "a08_comparator1", "a11_five_transistor_ota",   # the
          "a29_switched_capacitor_filter", "a33_telescopic_ota_with_bias",                            # netlists
          "a38_vco_dtype_12_hierarchical_res", "m03_ota2", "m06_ctdsm_core_new", "sky01_ota1",         # of the
          "sky02_comp", "sky03_ota2", "sky10_ex_cascode_mirror_bulk_src", "sky11_ex_cascode_mirror_vdd",  # 011/012
          "sky12_ex_pdp_tail_well", "sky13_ex_bulk_driven_dp", "sky14_ex_sf_pair_bulk_src",            # goldens
          "sky15_ex_ota_cascode_load", "sky17_ex_nmos_sf_bulk_src", "sky20_ina_2opamp",
          "sky21_sar_comparator", "sky22_biquad_tt"]
_SPACE = 25.0          # µm between fixtures in one DRC layout
_NEAR = 0.5            # µm: a marker this close to a fixture belongs to it
_GAPS = json.loads((_WORKDIR / "pdk" / PDK / f"gaps_{PDK}.json").read_text())
_SEED = 42             # as test_single_pass_golden

pytestmark = [pytest.mark.signoff,
              pytest.mark.skipif(shutil.which("klayout") is None, reason="klayout binary not on PATH")]

_spec = importlib.util.spec_from_file_location("g013_oracle", _SCRIPTS / "013_deviceGenerator.py")
g013 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(g013)


@functools.cache
def _pdk():
    return pcell.load_pdk(PDK), pdk_cells.load_library(pdk_cells.PDK_DIR / PDK, pdk_cells.load_devices(PDK))


@functools.cache
def _run(net: str) -> dict:
    return g013.run(str(_WORKDIR / "#Netlists" / f"{net}.sp"), _SEED, pdk=PDK)


def _variants(net: str):
    """(layout, [(cell, group, variant)]) of every slotted variant, built with the PDK's pCells."""
    pdk, lib = _pdk()
    data = _run(net)
    ly = pya.Layout()
    ly.dbu = lib.layout().dbu
    cells = export_gds._Cells(ly, lib)
    by_id = {b["block_id"]: b for b in data["blocks"] if "error" not in b}
    lay = pdk["export_layers"]
    out = []
    for g in data["groups"]:
        for i, v in enumerate(g.get("matching_variants", [])):
            if "slots" in v:
                c = export_gds.build_block(ly, cells, pdk, v, by_id, f"G{g['group_id']}_V{i}",
                                           lay["annotation"], lay["blockage"], {})
                out.append((c, g, v))
    return ly, out, by_id


def _drc(fixtures: list, tmp: Path, deck: dict = _DRC) -> dict:
    """fixtures [(name, layout, cell)] side by side in one flat layout -> {name: {rule}}."""
    big = pya.Layout()
    big.dbu = 0.001
    top = big.create_cell("TOP")
    boxes, x = {}, 0.0
    for name, _, cell in fixtures:
        c = big.create_cell(f"F{len(boxes)}")
        c.copy_tree(cell)
        bb = c.dbbox()
        top.insert(pya.DCellInstArray(c.cell_index(), pya.DTrans(x - bb.left, -bb.bottom)))
        boxes[name] = pya.DBox(x, 0, x + bb.width(), bb.height())
        x += bb.width() + _SPACE
    top.flatten(True)
    big.write(str(tmp / "drc.gds"))
    hits = collections.defaultdict(set)
    for rule, x1, y1, x2, y2 in drc_tools.klayout_markers(deck, str(tmp / "drc.gds"), "TOP", "k", str(tmp)):
        c = pya.DPoint((x1 + x2) / 2, (y1 + y2) / 2)
        for n, b in boxes.items():
            if b.enlarged(_NEAR, _NEAR).contains(c):
                hits[n].add(rule)
    return hits


# --- K0 -----------------------------------------------------------------------------------------
def test_k0_deck_reports_a_planted_violation(tmp_path):
    ly = pya.Layout()
    ly.dbu = 0.001
    c = ly.create_cell("C")
    m1 = ly.layer(68, 20)                          # sky130 met1 drawing
    c.shapes(m1).insert(pya.DBox(0, 0, 1, 1))
    c.shapes(m1).insert(pya.DBox(1.10, 0, 2.10, 1))
    assert "klayout:m1.2" in _drc([("c", ly, c)], tmp_path)["c"]


# --- K1 -----------------------------------------------------------------------------------------
@pytest.mark.parametrize("net", _NETS)
def test_k1_variants_drc_clean(net, tmp_path):
    ly, built, _ = _variants(net)
    hits = _drc([(c.name, ly, c) for c, _, _ in built], tmp_path)
    bad = [f"{n}: {sorted(r)}" for n, r in sorted(hits.items())]
    assert not bad, "\n".join(bad)


# --- K2 -----------------------------------------------------------------------------------------
def _source(name: str, g: dict, v: dict, by_id: dict) -> str:
    lines, nets, dummies = [], set(), collections.defaultdict(float)
    parallel = collections.defaultdict(list)     # (model, L, d/s, g, b) -> members (user 2026-12-18, OPEN-065)
    for b in (by_id[i] for i in g["block_ids"]):
        t, p = b["terminals"], b["parameters"]
        ns = [t[k] for k in ("drain", "gate", "source", "bulk")]
        nets |= set(ns)
        parallel[(b["device_type"], p["pcell"]["l"], frozenset((ns[0], ns[2])), ns[1], ns[3])].append((b, ns))
    for (model, l, *_), members in parallel.items():
        b, ns = members[0]
        p = b["parameters"]
        if len(members) == 1:
            lines.append(f"XM{b['inst'].replace('.', '_')} {' '.join(ns)} {model} "
                         f"W={p['pcell']['w'] * p['pcell']['nf']:.4f}u L={l}u m={p.get('multiplier', 1)}")
            continue
        w = sum(q["parameters"]["pcell"]["w"] * q["parameters"]["pcell"]["nf"] * q["parameters"].get("multiplier", 1)
                for q, _ in members)
        lines.append(f"XM{b['inst'].replace('.', '_')} {' '.join(ns)} {model} W={w:.4f}u L={l}u m=1")
    for s in (s for s in v["slots"] if s["block_id"] is None):
        dummy = export_gds.dummy_of(v, s)
        well = by_id[next(x["block_id"] for x in v["slots"] if x["block_id"] is not None and x.get("part") == s.get("part"))]
        pc = v.get("unit_pcell", well["parameters"]["pcell"]) if s.get("full_size_dummy") else dummy["pcell"]
        dummies[(dummy["model"], pc["l"], well["terminals"]["bulk"])] += pc["w"] * pc.get("nf", 1)
    for i, ((model, l, rail), w) in enumerate(dummies.items()):
        lines.append(f"XMD{i} {rail} {rail} {rail} {rail} {model} W={w:.4f}u L={l}u")
    return f".subckt {name} {' '.join(sorted(nets))}\n" + "\n".join(lines) + "\n.ends\n"


def _lvs(ly, cell, source: str, tmp: Path) -> list:
    """Mismatched device / net pairs (empty: LVS clean)."""
    flat = pya.Layout()
    flat.assign(ly)
    top = flat.cell(cell.name)
    top.flatten(True)
    for c in [c for c in flat.top_cells() if c.cell_index() != top.cell_index()]:
        c.delete()                                   # the netlist's other variants
    flat.write(str(tmp / "lvs.gds"))
    (tmp / "lvs.spice").write_text(source)
    cmd = ["klayout", "-b", "-r", str(_LVS), "-rd", f"input={tmp}/lvs.gds", "-rd", f"top_cell={cell.name}",
           "-rd", f"report={tmp}/lvs.lvsdb", "-rd", f"schematic={tmp}/lvs.spice", "-rd", f"target_netlist={tmp}/lvs.cir"]
    for k, val in _LVS_VARS.items():
        cmd += ["-rd", f"{k}={val}"]
    subprocess.run(cmd, capture_output=True, text=True, timeout=900, check=True)
    db = pya.LayoutVsSchematic()
    db.read(str(tmp / "lvs.lvsdb"))
    ok = ("Match", "MatchWithWarning")
    bad = []
    for cp in db.xref().each_circuit_pair():
        bad += [f"device {d.first() and d.first().expanded_name()} | {d.second() and d.second().expanded_name()}"
                for d in db.xref().each_device_pair(cp) if str(d.status()) not in ok]
        bad += [f"net {n.first() and n.first().name} | {n.second() and n.second().name}"
                for n in db.xref().each_net_pair(cp) if str(n.status()) not in ok]
    return bad


@pytest.mark.parametrize("net", _NETS)
def test_k2_routed_mos_variants_lvs_clean(net, tmp_path):
    ly, built, by_id = _variants(net)
    bad = []
    for c, g, v in built:
        if not v.get("routing") or any("fet" not in by_id[b]["device_type"] for b in g["block_ids"]):
            continue
        diff = _lvs(ly, c, _source(c.name, g, v, by_id), tmp_path)
        if diff:
            bad.append(f"{c.name} {g['topology_type']}: {diff[:6]}")
    assert not bad, "\n".join(bad)


# --- K3 -----------------------------------------------------------------------------------------
def _gap_cases() -> list:
    """(id, kind, model or None, build(gap) -> (layout, cell), min)."""
    out = []
    for model, e in _GAPS["devices"].items():
        gap = e.get("gap", {})
        if gap.get("x") is not None:
            out.append((f"{model}-x", model, lambda v, m=model: pdk_gaps.pair_fixture(PDK, m, "x", "r0", "r0", v), gap["x"]))
        for pair, mn in (gap.get("y") or {}).items():
            oa, ob = pair.split("_")
            out.append((f"{model}-y-{pair}", model,
                        lambda v, m=model, oa=oa, ob=ob: pdk_gaps.pair_fixture(PDK, m, "y", oa, ob, v), mn))
    for key, e in _GAPS["structure_gap"].items():
        sa, sb = key.split("|")
        axis, oa, ob = e["facing"].split()

        def build(v, sa=sa, sb=sb, axis=axis, oa=oa, ob=ob):
            fx = pdk_gaps._Fx()
            a = fx.place(pdk_gaps._structure(PDK, sa, False)[0], 0.0, 0.0, oa)
            b = pdk_gaps._structure(PDK, sb, False)[0]
            fx.place(b, a.right + v, 0.0, ob) if axis == "x" else fx.place(b, 0.0, a.top + v, ob)
            return fx.ly, fx.top
        out.append((f"structure-{key}", None, build, e["min"]))
    return out


_CASES = _gap_cases()


@pytest.fixture(scope="module")
def gap_hits(tmp_path_factory):
    """One DRC run over every K3 fixture: {(id, "alone" | "min" | "under"): {rule}}."""
    grid = pdk_gaps._grid(PDK)
    fixtures = [(("alone", m), *pdk_gaps.alone_fixture(PDK, m)) for m in {m for _, m, _, _ in _CASES if m}]
    for cid, _, build, mn in _CASES:
        fixtures += [((cid, "min"), *build(mn)), ((cid, "under"), *build(mn - grid))]
    return _drc(fixtures, tmp_path_factory.mktemp("k3"))


@pytest.fixture(scope="module")
def full_hits(gap_hits, tmp_path_factory):
    """The full deck over the min / under fixtures of the cases without an mr-deck marker one grid
    under (D4): {(id, "min" | "under"): {rule}}."""
    grid = pdk_gaps._grid(PDK)
    fixtures = []
    for cid, model, build, mn in _CASES:
        alone = gap_hits.get(("alone", model), set()) if model else set()
        if not gap_hits.get((cid, "under"), set()) - alone:
            fixtures += [((cid, "min"), *build(mn)), ((cid, "under"), *build(mn - grid))]
    return _drc(fixtures, tmp_path_factory.mktemp("k3full"), _FULL) if fixtures else {}


@pytest.mark.parametrize("cid, model, build, mn", _CASES, ids=[c[0] for c in _CASES])
def test_k3_gap_min_is_the_deck_min(cid, model, build, mn, gap_hits, full_hits):
    alone = gap_hits.get(("alone", model), set()) if model else set()
    at_min = gap_hits.get((cid, "min"), set()) - alone
    assert not at_min, f"{cid}: min {mn} breaks {sorted(at_min)}"
    lo = pdk_gaps.RANGE_DEVICE_GAP[0] if model else pdk_gaps._alda(PDK)["structure_gap_range"][0]
    if mn > lo + pdk_gaps._grid(PDK) / 2:
        full = (full_hits.get((cid, "under"), set()) - full_hits.get((cid, "min"), set())) & FULL_ONLY
        assert gap_hits.get((cid, "under"), set()) - alone or full, f"{cid}: min {mn} - grid gives no marker"
