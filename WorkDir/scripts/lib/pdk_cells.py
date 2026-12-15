"""
Devices drawn by the PDK's own pCells (pip `klayout`, the PDK copy in WorkDir/pdk/<pdk>/libs.tech),
and which shape is which terminal's pin. Nothing here knows a PDK: per PDK it reads
devices_<pdk>.json (pCell, params, terminals), pcell_<pdk>.toml (connectivity and terminal rules,
szaboga1/ACDRC_ALDA @ 416457b, github.com/szaboga1, szaboga1@fel.cvut.cz, Apache-2.0) and
<pdk>.layermap. Nets come from KLayout's own extraction (LayoutToNetlist).

load_devices(pdk)                       -> devices_<pdk>.json as a dict
terminal_rules(pdk)                     -> the [[terminals]] entries of pcell_<pdk>.toml
fits(device, pattern)                   -> True when a rule's device pattern fits
load_library(pdk_dir, cfg)              -> the PDK's pCell library, registered in pya
device_geometry(pdk, device, params)    -> {"footprint": (x0, y0, x1, y1),
                                            "pins": {terminal: [(conductor, (x0, y0, x1, y1))]},
                                            "layout": pya.Layout, "cell": pya.Cell}   µm, pCell frame
"""
from __future__ import annotations

import fnmatch
import functools
import importlib
import json
import os
import sys
import tomllib
from pathlib import Path

import klayout.db as pya

from log_setup import get_logger

# =============================================================================
# CONSTANTS
# =============================================================================
DEBUG = False
PDK_DIR = Path(__file__).resolve().parents[2] / "pdk"
DIGITS = 6                      # µm values rounded to 1 pm, below every PDK grid

logger = get_logger(__name__, DEBUG)

# =============================================================================
# ALGORITHM
# =============================================================================


@functools.cache
def load_devices(pdk: str) -> dict:
    return json.loads((PDK_DIR / pdk / f"devices_{pdk}.json").read_text())


@functools.cache
def _toml(pdk: str) -> dict:
    return tomllib.loads((PDK_DIR / pdk / f"pcell_{pdk}.toml").read_text())


def terminal_rules(pdk: str) -> list:
    return _toml(pdk)["terminals"]


def fits(device: str, pattern: str) -> bool:
    return fnmatch.fnmatchcase(device, pattern)


@functools.cache
def _layermap(pdk: str) -> dict:
    """{"<name> <purpose>": (layer, datatype)}, first line wins."""
    out: dict = {}
    for line in (PDK_DIR / pdk / f"{pdk}.layermap").read_text().splitlines():
        f = line.split("#", 1)[0].split()
        if len(f) == 4:
            out.setdefault(f"{f[0]} {f[1]}", (int(f[2]), int(f[3])))
    return out


def load_library(pdk_dir: Path, cfg: dict) -> pya.Library:
    os.environ.update(cfg.get("environment", {}))
    lib = pya.Library.library_by_name(cfg["library"])
    if lib is None:
        sys.path.insert(0, str(pdk_dir / cfg["python_dir"]))
        pkg = importlib.import_module(cfg["package"])
        [cls] = [c for c in vars(pkg).values() if isinstance(c, type) and issubclass(c, pya.Library)]
        cls()
        lib = pya.Library.library_by_name(cfg["library"])
    return lib


def _pcell_values(entry: dict, params: dict) -> tuple[dict, bool]:
    """(pCell parameter values, swap S/D) from the model's defaults and the caller's params."""
    by_name = {p["name"]: p for p in entry["params"]}
    values, swap = {}, False
    for p in entry["params"]:
        if not p.get("swaps_terminals"):
            values[p.get("pcell_name", p["name"])] = p["default"]
    for k, v in params.items():
        p = by_name[k]
        if p.get("swaps_terminals"):
            swap = bool(v)
        else:
            values[p.get("pcell_name", k)] = v
    return {**values, **entry["selector"], **entry["fixed"]}, swap


def _draw(pdk: str, device: str, values: dict) -> tuple[pya.Layout, pya.Cell]:
    doc = load_devices(pdk)
    lib = load_library(PDK_DIR / pdk, doc)
    ly = pya.Layout()
    ly.dbu = lib.layout().dbu
    proxy = ly.create_cell(doc["devices"][device]["pcell"], doc["library"], values)
    top = ly.create_cell(device)
    top.insert(pya.CellInstArray(proxy.cell_index(), pya.Trans()))
    top.flatten(True)
    return ly, top


def _nets(pdk: str, ly: pya.Layout, top: pya.Cell) -> list[dict]:
    """One {conductor: Region (dbu)} per extracted net that has a conductor shape."""
    conn, lmap = _toml(pdk)["connectivity"], _layermap(pdk)
    l2n = pya.LayoutToNetlist(pya.RecursiveShapeIterator(ly, top, []))
    raw: dict = {}

    def layer(name: str) -> pya.Region:
        if name not in raw:
            raw[name] = l2n.make_layer(ly.layer(*lmap[name]), name.replace(" ", "_"))
        return raw[name]

    cond: dict = {}
    for c in conn["conductors"]:
        r = layer(c["layer"])
        for a in c.get("and", []):
            r = r & layer(a)
        for m in c.get("minus", []):
            r = r - layer(m)
        if c.get("and") or c.get("minus"):          # a plain layer is registered by make_layer
            l2n.register(r, c["name"])
        l2n.connect(r)
        cond[c["name"]] = r
    for cut, a, b in conn["contacts"]:
        l2n.connect(layer(cut))
        l2n.connect(layer(cut), cond[a])
        l2n.connect(layer(cut), cond[b])
    for a, b in conn["joins"]:
        l2n.connect(cond[a], cond[b])
    l2n.extract_netlist()
    out = []
    for circuit in l2n.netlist().each_circuit():
        for net in circuit.each_net():
            shapes = {n: l2n.shapes_of_net(net, r, True) for n, r in cond.items()}
            shapes = {n: s for n, s in shapes.items() if not s.is_empty()}
            if shapes:
                out.append(shapes)
    return out


def _name_nets(nets: list[dict], rules: list, swap: bool, swaps: set) -> list:
    """Terminal name per net by the rules, in order (pcell_<pdk>.toml [[terminals]])."""
    names: list = [None] * len(nets)
    for rule in rules:
        if "touches" in rule:
            if rule["name"] and rule["name"] in names:
                continue
            for i, net in enumerate(nets):
                if names[i] is None and any(c in net for c in rule["touches"]):
                    names[i] = rule["name"]
        elif "regions" in rule:
            c = rule["regions"]
            pieces = pya.Region()
            for net in nets:
                if c in net:
                    pieces += net[c]
            pieces = pieces.merged()
            if "touching" in rule:
                beside = pya.Region()
                for net in nets:
                    for t in rule["touching"]:
                        if t in net:
                            beside += net[t]
                pieces = pieces.interacting(beside)
            seq = rule["names"][::-1] if swap and rule.get("swap") in swaps else rule["names"]
            ordered = sorted(pieces.each(), key=lambda p: (p.bbox().left, p.bbox().bottom))
            for k, piece in enumerate(ordered):
                pr = pya.Region(piece)
                for i, net in enumerate(nets):
                    if names[i] is None and c in net and not (net[c] & pr).is_empty():
                        names[i] = seq[k % len(seq)]
        elif "rest" in rule:
            free = [i for i in range(len(nets)) if names[i] is None]
            if len(free) != len(rule["rest"]):
                raise ValueError(f"{len(free)} nets left for rest = {rule['rest']}")
            free.sort(key=lambda i: min(r.bbox().bottom for r in nets[i].values()))
            for i, name in zip(free, rule["rest"]):
                names[i] = name
    if None in names:
        raise ValueError(f"{names.count(None)} nets no terminal rule names")
    return names


def _rects(region: pya.Region, dbu: float) -> list:
    out = []
    for p in region.merged().each():
        for part in ([p] if p.is_box() else p.decompose_trapezoids()):
            b = part.bbox()
            out.append(tuple(round(v * dbu, DIGITS) for v in (b.left, b.bottom, b.right, b.top)))
    return out


def _pins(nets: list[dict], names: list, conn: dict, dbu: float) -> dict:
    """Per terminal its pin rects: on the highest pin layer its net reaches, plus also_pins."""
    pins: dict = {}
    for net, name in zip(nets, names):
        if not name:
            continue
        reached = [c for c in conn["pin_layers"] if c in net]
        layers = ([reached[-1]] if reached else []) + [c for c in conn["also_pins"] if c in net and c not in reached[-1:]]
        for c in layers:
            pins.setdefault(name, []).extend((c, r) for r in _rects(net[c], dbu))
    return {t: sorted(v, key=lambda x: (x[1][0], x[1][1])) for t, v in pins.items()}


def device_geometry(pdk: str, device: str, params: dict, extra=None) -> dict:
    """extra(layout, cell, pins): draws more shapes into the device (lib/pdk_contacts gate landings);
    footprint and pins are then taken again."""
    entry = load_devices(pdk)["devices"][device]
    values, swap = _pcell_values(entry, params)
    ly, top = _draw(pdk, device, values)
    rules = next(t for t in terminal_rules(pdk) if fits(device, t["devices"]))
    swaps = {r["swap"] for r in rules["rules"] if "swap" in r}
    nets = _nets(pdk, ly, top)
    names = _name_nets(nets, rules["rules"], swap, swaps)
    pins = _pins(nets, names, _toml(pdk)["connectivity"], ly.dbu)
    if extra:
        extra(ly, top, pins)
        nets = _nets(pdk, ly, top)
        names = _name_nets(nets, rules["rules"], swap, swaps)
        pins = _pins(nets, names, _toml(pdk)["connectivity"], ly.dbu)
    b = top.dbbox()
    logger.debug("%s %s: %d nets %s", pdk, device, len(nets), names)
    return {"footprint": tuple(round(v, DIGITS) for v in (b.left, b.bottom, b.right, b.top)),
            "pins": pins, "layout": ly, "cell": top}
