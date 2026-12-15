#!/usr/bin/env python3
"""
Export a placement (py101 JSON from a --pdk run) to GDS with the PDK's real
PCells, so the placed structures can be checked with DRC in KLayout/magic.

Every placed block becomes one cell: each slot of its chosen variant (devices,
row-end dummies, inner dummies) as a PCell at the slot centre and orientation,
the row's merge_layers (implants) filled as one rectangle per row, the tight
guard ring and its fill; the device and ring PCells stay instances inside the
block cell, plus one text per slot (netlist name or "dummy") on the spec's
annotation_layer.
Composite blocks take their variant from groups[group_id].matching_variants
[variant_index], single blocks from blocks[].variants[variant_index] (rotated
by rotation_deg). A variant's in-block routing (lib/block_router) is drawn on the
pdk.json "routing" layers, block pins also on their pin and label layers (net
name), its outer-router blockage boxes on the spec's blockage_layer (viewing
only, no mask layer). Nothing between blocks is routed.

Properties (GDS keeps integer keys only; OASIS also keeps the names): every device
instance 1 name (netlist), 2 model, 3 sizes {W, L, nf, m}, 4 terminal -> net,
5 symmetry {axis, partner | self}; a dummy 1 "dummy", 2, 3 its PCell parameters,
4 every terminal on its well's bulk (substrate) net, none without one. Every block
instance in TOP: 1 block name, 5 its group's symmetry, 6 variant {index, rows,
cols, dummies, rotation_deg, orient}. A generated ring (lib/pdk_rings) 7 ring kind, 8 grw.
Values that are no string are JSON.
TOP also holds the net of every pin of a block without in-block routing as a
text, and the airwires of every net but the power nets (minimum spanning tree over the pin
centres, one zero-width path per edge), both on the annotation_layer.
Persisted meta info (JSON text): alda_placement = the py101 JSON with placement.runs
reduced to the drawn run, alda_netlist = {path, sha256} (or {name} without the file).
An out file ending in .oas is written as OASIS.

Usage:   .venv/bin/python WorkDir/pdk/export_gds.py <s*_py101_*.json> <out.gds|.oas> [--drc]
             [--pdk-root dir ...] [--netlist file.sp]
         (the PDK folder <name>/{characterize,pdk}.json: first on the search path of
         lib/pcell, --pdk-root folders before WorkDir/pdk)
         (in this Python: the pip `klayout` module plus the PDK's PCell macro
         from $PDK_ROOT, which for sky130 needs gdsfactory; no KLayout program.
         --drc also runs every checker of the spec ($KLAYOUT or klayout on PATH)
         and writes <out>.drc.json: violations per rule, the block they are in,
         intrinsic PCell rules from pdk.json listed apart)
"""

# =============================================================================
# 1. IMPORTS
# =============================================================================
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import logging
import math
import os
import sys
import tempfile
from pathlib import Path

import pya                          # the pip `klayout` module

sys.path.insert(0, str(Path(__file__).resolve().parent))   # drc_tools, klayout_job, pdk_tree
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "lib"))   # pcell
import drc_tools
import klayout_job
import pcell
import pdk_cells
import pdk_contacts
import pdk_rings
import pdk_rules
import pdk_tree

# =============================================================================
# 2. CONSTANTS
# =============================================================================
DEBUG = False

_COMPOSITE_ID_BASE = 10_000
_ORIENT_CODE = {"R0": 0, "R180": 2}
# Block orientation (lib/hier_placer, LEF/DEF) in its W x H footprint -> pya.DTrans
# (rotation code, mirror about x first, shift in W, shift in H): MY x -> W - x,
# MX y -> H - y, R180 both
_ORIENT_TRANS = {"R0": (0, False, 0, 0), "MY": (2, True, 1, 0), "MX": (0, True, 0, 1), "R180": (2, False, 1, 1)}
# Instance property keys (GDS: integer keys only; OASIS: the names too)
_PROP_KEYS = {"name": 1, "model": 2, "sizes": 3, "nets": 4, "symmetry": 5, "variant": 6, "ring": 7, "grw": 8}
_SIZE_PARAMS = (("W", "width"), ("L", "length"), ("nf", "num_fingers"), ("m", "multiplier"))
_MARGIN_UM = 0.5                    # a DRC marker this close to a block belongs to it

# =============================================================================
# 3. LOGGING
# =============================================================================
logger = logging.getLogger("export_gds")     # handler: __main__ only (main.py imports this module)

# =============================================================================
# 4. ALGORITHM
# =============================================================================

def _ev(expr, env: dict) -> float:
    return eval(str(expr), {"__builtins__": {}}, env)


class _Cells:
    """PCell variants of one library, parameters coerced to the declared types."""

    def __init__(self, ly, lib):
        self.ly, self.lib, self._cache = ly, lib, {}

    def device(self, pdk: dict, model: str, params: dict) -> int:
        """The device's cell: a pdk.json PCell variant; for a pCell-model PDK (lib/pdk_model) a cell
        holding the PDK's pCell and its gate landings (lib/pdk_contacts), as 013 measured it."""
        if pdk.get("source") != "pce":
            d = pdk["devices"][model]
            return self.get(d["pcell"], {**d["fixed"], **params})
        key = ("pce", model, tuple(sorted((k, str(v)) for k, v in params.items())))
        if key not in self._cache:
            doc = pdk_cells.load_devices(pdk["pdk"])
            values, _ = pdk_cells._pcell_values(doc["devices"][model], params)
            proxy = self.ly.create_cell(doc["devices"][model]["pcell"], doc["library"], values)
            cell = self.ly.create_cell(f"{model}_{sum(1 for k in self._cache if k[0] == 'pce')}")
            cell.insert(pya.CellInstArray(proxy.cell_index(), pya.Trans()))
            pdk_contacts.draw_into(pdk["pdk"], model, params, self.ly, cell)
            self._cache[key] = cell.cell_index()
        return self._cache[key]

    def get(self, pcell: str, params: dict) -> int:
        key = (pcell, tuple(sorted((k, str(v)) for k, v in params.items())))
        if key not in self._cache:
            decl = self.lib.layout().pcell_declaration(pcell)
            types = {p.name: p.type for p in decl.get_parameters()}
            p = {k: (int(round(v)) if types.get(k) == pya.PCellParameterDeclaration.TypeInt
                     and isinstance(v, float) else v) for k, v in params.items()}
            self._cache[key] = self.ly.add_pcell_variant(self.lib, self.lib.layout().pcell_id(pcell), p)
        return self._cache[key]


def _place_centred(ly, parent, cid: int, x: float, y: float, orient: str):
    code = _ORIENT_CODE[orient]
    bb = ly.cell(cid).dbbox().transformed(pya.DTrans(code, False, 0.0, 0.0))
    t = pya.DTrans(code, False, x - bb.center().x, y - bb.center().y)
    return parent.insert(pya.DCellInstArray(cid, t)), bb.moved(t.disp)


def _group_title(group: dict, by_id: dict) -> str:
    return f"{group['topology_type']}_{'_'.join(by_id[b]['inst'] for b in group['block_ids'])}"


def _variant_of(data: dict, bid: int, pb: dict) -> tuple:
    """(variant, member blocks by id, title) of one placed block."""
    by_id = {b["block_id"]: b for b in data["blocks"] if "error" not in b}
    if bid >= _COMPOSITE_ID_BASE:
        group = next(g for g in data["groups"] if g["group_id"] == pb["group_id"])
        v = group["matching_variants"][pb.get("variant_index") or 0]
        if "routing" in pb:             # lib/pin_access: pins at the chosen access points, unused trunk ends cut
            v = {**v, "routing": pb["routing"]}
        return v, by_id, _group_title(group, by_id)
    blk = by_id[bid]
    idx = pb.get("variant_index")
    if idx is None:
        idx = next(i for i, v in enumerate(blk["variants"]) if v.get("is_used"))
    return blk["variants"][idx], by_id, blk["inst"]


def _set_props(inst, props: dict) -> None:
    for name, value in props.items():
        if value is not None:
            text = value if isinstance(value, str) else json.dumps(value)
            inst.set_property(_PROP_KEYS[name], text)
            inst.set_property(name, text)


def _device_props(blk: dict, sym: dict | None, variant: dict) -> dict:
    """Name, model, sizes, nets, symmetry of a device; sizes are the netlist's unless the
    variant is an nf x M split (backend_pdkjson: lone {"nf", "multiplier", "W"}, group
    {"nf", "copies": {block_id: M'}}, block ids as str after JSON) at the same finger width."""
    p = blk["parameters"]
    sizes = {k: p[src] for k, src in _SIZE_PARAMS if src in p}
    split = variant.get("split")
    if split:
        nf = split["nf"]
        copies = {str(b): c for b, c in split.get("copies", {}).items()}
        sizes.update(W=split.get("W", round(nf * p["width"] / p["num_fingers"], 6)), nf=nf,
                     m=split.get("multiplier", copies.get(str(blk["block_id"]))))
    return {"name": blk["inst"], "model": blk["device_type"], "sizes": sizes,
            "nets": blk.get("terminals"), "symmetry": sym}


def _device_symmetry(data: dict) -> dict:
    """{block_id: {"axis", "partner"} or {"axis", "self": True}} from symmetry_constraints."""
    names = {b["block_id"]: b["inst"] for b in data["blocks"]}
    out = {}
    for g in data.get("symmetry_constraints", {}).get("groups", []):
        for a, b in g["pairs"]:
            out[a] = {"axis": g["compound_id"], "partner": names[b]}
            out[b] = {"axis": g["compound_id"], "partner": names[a]}
        for a in g["self_symmetric"]:
            out[a] = {"axis": g["compound_id"], "self": True}
    return out


def _variant_props(variant: dict, pb: dict) -> dict:
    slots = variant.get("slots") or []
    rows = collections.Counter(row_key(s) for s in slots)
    return {"index": pb.get("variant_index"), "rows": len(rows), "cols": max(rows.values(), default=0),
            "dummies": sum(s["block_id"] is None for s in slots),
            "rotation_deg": variant.get("rotation_deg", 0), "orient": pb.get("orient", "R0")}


def _pin_nets(key: int, pb: dict, by_id: dict) -> list:
    """[(net, centre)] of a placed block's pins, one per net: a pin's own net, a device
    pin's net through its terminal, else (composite) the pin name, which is the net."""
    blk = by_id.get(key) if key < _COMPOSITE_ID_BASE else None
    terminal = {pin: t for t, pin in blk["pin_assignment"].items()} if blk else {}
    out, seen = [], set()
    for name, p in pb.get("pins", {}).items():
        net = p.get("net") or (blk["terminals"].get(terminal.get(name)) if blk else name)
        if not net or net in seen:
            continue
        seen.add(net)
        c = (p["x"], p["y"]) if "x" in p else ((p["x_min"] + p["x_max"]) / 2, (p["y_min"] + p["y_max"]) / 2)
        out.append((net, c))
    return out


def dummy_of(variant: dict, slot: dict) -> dict:
    """{"model", "pcell"} of a dummy slot: its own well's in a multi-well composite (compose_wells)."""
    return (variant["parts"][slot["part"]] if "parts" in variant else variant)["dummies"]


def row_key(slot: dict) -> tuple:
    """Slots whose implants may be filled as one rectangle: one row of one well
    (the parts of a multi-well composite reuse row numbers)."""
    return slot.get("part"), slot["row"]


def draw_ring(ly, cell, cells: _Cells | None, pdk: dict, ring: dict):
    """One guard ring of a variant (structure_placer's ring record) into cell. A ring or deep n-well
    frame of a pCell-model PDK (generator "pdk_rings", lib/pdk_model) is drawn by lib/pdk_rings into a cell of its own,
    placed with properties ring and grw; else the PDK's ring PCell plus its fills."""
    r = pdk["guard_rings"][ring["ring"]]
    o = ring["opening"]
    if r.get("generator") == "pdk_rings":
        sub = ly.create_cell(f"{cell.name}_RING{sum(1 for _ in cell.each_inst())}")
        box = (o["x_min"], o["y_min"], o["x_max"], o["y_max"])
        if "frame" in r:                # deep n-well frame: the p-wells inside are its holes
            holes = [(h["x_min"], h["y_min"], h["x_max"], h["y_max"]) for h in ring["holes"]]
            pdk_rings.draw_frame(pdk["pdk"], ring["ring"], box, holes, ly, sub, ring["grw"])
        else:
            pdk_rings.draw(pdk["pdk"], ring["ring"], box, ly, sub, ring["grw"])
        inst = cell.insert(pya.DCellInstArray(sub.cell_index(), pya.DTrans()))
        _set_props(inst, {"ring": ring["ring"], "grw": ring["grw"]})
        return inst
    env = {"IW": ring["in_w"], "IL": ring["in_l"], "GRW": ring["grw"]}
    rid = cells.get(r["pcell"], {**r["fixed"], **{k: round(_ev(v, env), 6) for k, v in r["map"].items()}})
    t = pya.DTrans(o["x_min"] - _ev(r["opening"]["x0"], env), o["y_min"] - _ev(r["opening"]["y0"], env))
    inst = cell.insert(pya.DCellInstArray(rid, t))
    tap = pya.Region(ly.cell(rid).begin_shapes_rec(ly.layer(*r["tap_layer"]))).bbox().to_dtype(ly.dbu).transformed(t)
    for f in r["fill"]:
        area = pya.Region(tap.enlarged(f["enclosure"], f["enclosure"]).to_itype(ly.dbu))
        if f.get("holes"):              # deep n-well frame: the p-wells inside
            for h in ring["holes"]:
                area -= pya.Region(pya.DBox(h["x_min"], h["y_min"], h["x_max"], h["y_max"]).to_itype(ly.dbu))
        cell.shapes(ly.layer(*f["layer"])).insert(area)
    return inst


def build_block(ly, cells: _Cells, pdk: dict, variant: dict, by_id: dict, name: str, text_layer: list,
                blockage_layer: list, sym: dict):
    """One cell in the variant's own (unrotated) frame, origin at its bbox corner; the device
    PCells are instances with their properties (sym: _device_symmetry)."""
    cell = ly.create_cell(name)
    rows: dict = {}
    texts = []
    for s in variant["slots"]:
        if s["block_id"] is not None:
            blk = by_id[s["block_id"]]
            model, params, label = blk["device_type"], variant.get("unit_pcell", blk["parameters"]["pcell"]), blk["inst"]
            props = _device_props(blk, sym.get(blk["block_id"]), variant)
        else:
            dummy = dummy_of(variant, s)
            model = dummy["model"]
            member = by_id[next(x["block_id"] for x in variant["slots"] if x["block_id"] is not None)]
            unit = variant.get("unit_pcell", member["parameters"]["pcell"])
            params = unit if s.get("full_size_dummy") else dummy["pcell"]
            label = "dummy"
            # every terminal on the rail of its well, as backend_pdkjson._rail ties it
            well = by_id[next(x["block_id"] for x in variant["slots"]
                              if x["block_id"] is not None and x.get("part") == s.get("part"))]
            rail = well["terminals"].get("bulk") or well["terminals"].get("substrate")
            props = {"name": label, "model": model, "sizes": params,
                     "nets": {t: rail for t in pdk["devices"][model]["terminals"]} if rail else None}
        inst, box = _place_centred(ly, cell, cells.device(pdk, model, params), s["x"], s["y"], s["orient"])
        _set_props(inst, props)
        texts.append(pya.DText(label, s["x"], s["y"]))
        row = rows.setdefault(row_key(s), [model, None])
        row[1] = box if row[1] is None else row[1] + box
    for model, row_box in rows.values():
        clip = pya.Region(row_box.to_itype(ly.dbu))
        for layer in pdk["devices"][model]["merge_layers"]:
            b = (pya.Region(cell.begin_shapes_rec(ly.layer(*layer))) & clip).bbox()
            if not b.empty():
                cell.shapes(ly.layer(*layer)).insert(b.to_dtype(ly.dbu))
    for ring in filter(None, variant.get("guard_rings") or [variant.get("guard_ring")]):
        draw_ring(ly, cell, cells, pdk, ring)
    routing = variant.get("routing")
    if routing:                         # lib/block_router: shapes in the variant frame, pins with net labels
        rl = pdk["routing"]
        gds = {**{n: l["gds"] for n, l in rl["layers"].items()}, **{n: v["gds"] for n, v in rl["vias"].items()}}
        for s in routing["shapes"]:
            cell.shapes(ly.layer(*gds[s["layer"]])).insert(pya.DBox(*s["rect"]))
        for p in routing["pins"] + routing.get("power_pins", []):   # power pins: the ring band, already drawn
            lay, b = rl["layers"][p["layer"]], pya.DBox(*p["rect"])
            for key in ("gds", "pin"):
                cell.shapes(ly.layer(*lay[key])).insert(b)
            cell.shapes(ly.layer(*lay["label"])).insert(pya.DText(p["net"], b.center().x, b.center().y))
        for b in routing.get("blockages", []):     # viewing only: one box per block, all blocked metals
            cell.shapes(ly.layer(*blockage_layer)).insert(pya.DBox(*b["rect"]))
    for t in texts:
        cell.shapes(ly.layer(*text_layer)).insert(t)
    return cell


def _placed_blocks(data: dict) -> dict:
    p = data["placement"]
    if "placed_blocks" in p:
        return p["placed_blocks"]
    best = next(r for r in p["runs"] if r.get("run_id") == p.get("best_run_id"))
    return best["placed_blocks"]


def block_trans(variant: dict, mb: dict, orient: str) -> pya.DTrans:
    """Block cell (unrotated frame) -> its place: the variant's 90° rotation, then the
    orientation of a block inside an oriented child subckt (101 hierarchy), then main_bbox."""
    if variant.get("rotation_deg", 0) == 90:
        # 90° CW maps the unrotated frame (0..W0, 0..H0) to (0..H0, -W0..0); W0 = rotated height
        h = variant["main_bbox"]["y_max"] if "main_bbox" in variant else variant["height_um"]
        local = pya.DTrans(3, False, 0.0, h)
    else:
        local = pya.DTrans()
    if orient not in _ORIENT_TRANS:
        raise ValueError(f"orientation {orient} not supported (only {', '.join(_ORIENT_TRANS)})")
    rot, mirror, fx, fy = _ORIENT_TRANS[orient]
    w, h = mb["x_max"] - mb["x_min"], mb["y_max"] - mb["y_min"]
    local = pya.DTrans(rot, mirror, fx * w, fy * h) * local
    return pya.DTrans(mb["x_min"], mb["y_min"]) * local


def airwire_edges(points: list) -> list:
    """Minimum spanning tree over the pin centres of one net (Prim): [(point, point), ...]."""
    if not points:
        return []
    inside, rest, edges = [points[0]], list(points[1:]), []
    while rest:
        a, b = min(((a, b) for a in inside for b in rest), key=lambda e: math.dist(*e))
        edges.append((a, b))
        inside.append(b)
        rest.remove(b)
    return edges


def build(data: dict, pdk: dict, text_layer: list, blockage_layer: list, lib=None):
    """(layout, top cell, {block title: absolute DBox}); lib: the pCell library of a pCell-model PDK."""
    ly = pya.Layout()
    if lib is None:
        ly.dbu = pdk["dbu"]
        lib = (pya.Library.library_by_name(pdk["library"], pdk["technology"])
               if pdk.get("technology") else pya.Library.library_by_name(pdk["library"]))
    else:
        ly.dbu = lib.layout().dbu
    if lib is None:
        raise RuntimeError(f"PCell library {pdk['library']!r} not loaded (pcell_macro?)")
    cells = _Cells(ly, lib)
    top = ly.create_cell("TOP")
    text = ly.layer(*text_layer)
    sym = _device_symmetry(data)
    by_id = {b["block_id"]: b for b in data["blocks"] if "error" not in b}
    group_titles = {g["group_id"]: _group_title(g, by_id) for g in data.get("groups", [])}
    signal = {n["net_id"] for n in data["netlist"]["nets"] if n.get("net_type") != "power"}   # ports + internal
    wires: dict = {}
    boxes = {}
    for key, pb in _placed_blocks(data).items():
        if "main_bbox" not in pb:
            continue
        variant, by_id, title = _variant_of(data, int(key), pb)
        cell = build_block(ly, cells, pdk, variant, by_id, f"B{key}_{title}", text_layer, blockage_layer, sym)
        mb = pb["main_bbox"]
        try:
            t = block_trans(variant, mb, pb.get("orient", "R0"))
        except ValueError as exc:
            raise ValueError(f"block {key}: {exc}") from None
        inst = top.insert(pya.DCellInstArray(cell.cell_index(), t))
        if int(key) >= _COMPOSITE_ID_BASE:
            gsym = next(g for g in data["groups"] if g["group_id"] == pb["group_id"]).get("symmetry")
            if gsym and gsym.get("partner") is not None:
                gsym = {**gsym, "partner": group_titles.get(gsym["partner"], gsym["partner"])}
        else:
            gsym = sym.get(int(key))
        _set_props(inst, {"name": title, "symmetry": gsym, "variant": _variant_props(variant, pb)})
        boxes[cell.name] = pya.DBox(mb["x_min"], mb["y_min"], mb["x_max"], mb["y_max"])
        for net, c in _pin_nets(int(key), pb, by_id):
            if not variant.get("routing"):     # routed blocks carry their net labels already
                top.shapes(text).insert(pya.DText(net, *c))
            if net in signal:
                wires.setdefault(net, []).append(c)
    for pts in wires.values():
        for a, b in airwire_edges(pts):
            top.shapes(text).insert(pya.DPath([pya.DPoint(*a), pya.DPoint(*b)], 0.0))
    for c in [c for c in ly.top_cells() if c.cell_index() != top.cell_index()]:
        c.prune_cell()                  # PCell variants no block uses
    return ly, top, boxes


def drc_report(spec: dict, pdk: dict, ly, top, boxes: dict, work: str) -> dict:
    """DRC on a flat copy: the KLayout deck reports markers in the coordinates
    of the cell it finds them in, so only a flat layout gives top coordinates."""
    flat = pya.Layout()
    flat.assign(ly)
    flat_top = flat.cell(top.name)
    flat_top.flatten(True)
    gds = os.path.join(work, "flat_for_drc.gds")
    flat.write(gds)
    markers = drc_tools.all_markers(spec["container"]["drc"], gds, flat_top.name, "export", work)
    return _report(pdk, markers, boxes)


def _report(pdk: dict, markers: list, boxes: dict) -> dict:
    """Violations per rule and the block they are in; the PDK's intrinsic PCell rules apart."""
    intrinsic = {r for rules in pdk.get("intrinsic_violations", {}).values() for r in rules}
    out = {"clean": True, "violations": {}, "intrinsic": {}}
    for rule, x1, y1, x2, y2 in markers:
        c = pya.DPoint((x1 + x2) / 2, (y1 + y2) / 2)
        near = [n for n, b in boxes.items() if b.enlarged(_MARGIN_UM, _MARGIN_UM).contains(c)]
        where = " | ".join(near) if near else "outside every block"
        bucket = out["intrinsic"] if rule in intrinsic else out["violations"]
        bucket.setdefault(rule, []).append({"block": where, "box": [round(v, 3) for v in (x1, y1, x2, y2)]})
    out["clean"] = not out["violations"]
    out["summary"] = {r: len(v) for r, v in out["violations"].items()}
    return out


# =============================================================================
# 5. ENTRY POINT
# =============================================================================

def _drawn_run_only(data: dict) -> dict:
    p = data["placement"]
    if "runs" not in p:
        return data
    best = next(r for r in p["runs"] if r.get("run_id") == p.get("best_run_id"))
    return {**data, "placement": {**p, "runs": [best]}}


def _netlist_meta(data: dict, netlist) -> dict:
    if not netlist:
        return {"name": data["generation_params"].get("source_netlist")}
    path = Path(netlist).resolve()
    return {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def export(placement_json: str, out_gds: str, drc: bool = False, netlist=None) -> dict | None:
    data = json.loads(Path(placement_json).read_text(encoding="utf-8"))
    return export_data(data, out_gds, drc, netlist)


def pce_drc_report(pdk: dict, ly, top, boxes: dict) -> dict:
    """drc_report on the host for a pCell-model PDK: lib/pdk_rules (the pCell model's rule set) on a
    flat copy."""
    flat = pya.Layout()
    flat.assign(ly)
    flat_top = flat.cell(top.name)
    flat_top.flatten(True)
    marks = pdk_rules.markers(pdk["pdk"], flat, flat_top)
    return _report(pdk, [(r, b.left, b.bottom, b.right, b.top) for r, b in marks], boxes)


def _export_pce(data: dict, out_gds: Path, drc: bool, netlist, pdk_name: str) -> dict | None:
    pdk = pcell.load_pdk(pdk_name)
    lib = pdk_cells.load_library(pdk_cells.PDK_DIR / pdk_name, pdk_cells.load_devices(pdk_name))
    rep_path = out_gds.with_suffix(".drc.json")
    rep_path.unlink(missing_ok=True)
    lay = pdk["export_layers"]
    ly, top, boxes = build(data, pdk, lay["annotation"], lay["blockage"], lib)
    _write(ly, data, out_gds, netlist, boxes)
    if not drc:
        return None
    rep = pce_drc_report(pdk, ly, top, boxes)
    rep_path.write_text(json.dumps(rep, indent=1), encoding="utf-8")
    return rep


def _write(ly, data: dict, out_gds: Path, netlist, boxes: dict) -> None:
    # JSON text, not a dict: the meta info keeps doubles to ~15 digits only (0.945 -> 0.9450000000000001)
    ly.add_meta_info(pya.LayoutMetaInfo("alda_placement", json.dumps(_drawn_run_only(data)),
                                        "ALDA py101 JSON, placement.runs = the drawn run", True))
    ly.add_meta_info(pya.LayoutMetaInfo("alda_netlist", json.dumps(_netlist_meta(data, netlist)),
                                        "netlist of the run", True))
    ly.write(str(out_gds))
    logger.info("wrote %s: %d blocks", out_gds, len(boxes))


def export_data(data: dict, out_gds: str, drc: bool = False, netlist=None) -> dict | None:
    """Build the GDS (.oas: OASIS) in this process. Returns the DRC report (drc=True). A pCell-model
    PDK (WorkDir/pdk/<name>/devices_<name>.json): its pCells on the host, DRC by lib/pdk_rules."""
    out_gds = Path(out_gds).resolve()
    pdk_name = data.get("generation_params", {}).get("pdk")
    if not pdk_name:
        raise KeyError("export: placement JSON has no generation_params.pdk (not a --pdk run)")
    if (pdk_cells.PDK_DIR / pdk_name / f"devices_{pdk_name}.json").exists():
        return _export_pce(data, out_gds, drc, netlist, pdk_name)
    pdk_dir = pcell.pdk_dirs().get(pdk_name)
    if pdk_dir is None:
        raise FileNotFoundError(f"export: no {pdk_name}/pdk.json in {', '.join(map(str, pcell.PDK_ROOTS))}")
    spec = pdk_tree.load(pdk_dir / "characterize.json")
    pdk = pdk_tree.load(pdk_dir / "pdk.json")
    klayout_job.pdk_env(spec["pdk"])
    klayout_job.load_pcells(spec["container"]["pcell_macro"])
    rep_path = out_gds.with_suffix(".drc.json")
    rep_path.unlink(missing_ok=True)
    ly, top, boxes = build(data, pdk, spec["annotation_layer"], spec["blockage_layer"])
    _write(ly, data, out_gds, netlist, boxes)
    if not drc:
        return None
    with tempfile.TemporaryDirectory(prefix="alda_gds_") as work:
        rep = drc_report(spec, pdk, ly, top, boxes, work)
    rep_path.write_text(json.dumps(rep, indent=1), encoding="utf-8")
    return rep


if __name__ == "__main__":
    logging.basicConfig(level=logging.DEBUG if DEBUG else logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s", stream=sys.stderr)
    parser = argparse.ArgumentParser(description="Export a py101 placement JSON to GDS")
    parser.add_argument("placement_json")
    parser.add_argument("out_gds")
    parser.add_argument("--drc", action="store_true")
    parser.add_argument("--netlist", help="the run's netlist: path and sha256 go into the meta info")
    parser.add_argument("--pdk-root", action="append", default=[], dest="pdk_root",
                        help="folder of <name>/pdk.json PDK folders, searched before WorkDir/pdk (repeatable)")
    args = parser.parse_args()
    pcell.set_pdk_roots(args.pdk_root)
    rep = export(args.placement_json, args.out_gds, drc=args.drc, netlist=args.netlist)
    if rep is not None:
        logger.info("DRC: %s %s", "clean" if rep["clean"] else "VIOLATIONS", rep["summary"])
