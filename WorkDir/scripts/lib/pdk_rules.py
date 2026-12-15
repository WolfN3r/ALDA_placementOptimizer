"""
The design rules of a PDK run as KLayout checks in pip `klayout` (no DRC deck, no Docker). Nothing
here knows a PDK: per PDK it reads pce_tech_<pdk>.json (szaboga1/ACDRC_ALDA @ 416457b,
github.com/szaboga1, szaboga1@fel.cvut.cz, Apache-2.0): derived layers (booleans, sized,
interacting, ...) and the "foundry" constraint group, each rule with its check kind (space,
separation, width, enclosing, enclosed, notch, isolated, overlap), metric and options. Layers by
their layermap name "<name> drawing".

checked_ids(pdk)                -> the rule IDs this module checks
violations(pdk, layout, cell)   -> {rule ID: number of error edge pairs}, rules with errors only
markers(pdk, layout, cell)      -> [(rule ID, error box in µm)] (export_gds --drc)
Not checked: area, density, pitch and offset rules (they decide no spacing).
"""
from __future__ import annotations

import functools
import json

import klayout.db as pya

import pdk_cells
from log_setup import get_logger

# =============================================================================
# CONSTANTS
# =============================================================================
DEBUG = False
GROUP = "foundry"                       # the routing group (LEFDefaultRouteSpec_*) is not a DRC rule set
CHECKED = {"minSpacing", "minWidth", "minExtensionDistance", "minOppExtension", "minOverlapDistance"}
METRIC = {"euclidian": pya.Region.Euclidian, "projection": pya.Region.Projection, "square": pya.Region.Square}

logger = get_logger(__name__, DEBUG)

# =============================================================================
# ALGORITHM
# =============================================================================


@functools.cache
def _tech(pdk: str) -> dict:
    return json.loads((pdk_cells.PDK_DIR / pdk / f"pce_tech_{pdk}.json").read_text())


@functools.cache
def _rules(pdk: str) -> tuple:
    group = next(g for g in _tech(pdk)["constraintGroups"] if g["name"] == GROUP)
    return tuple(c for c in group["constraints"] if c["defName"] in CHECKED)


def checked_ids(pdk: str) -> set:
    return {c["ID"] for c in _rules(pdk) if c["ID"]}


def _layers(pdk: str, layout: pya.Layout, cell: pya.Cell):
    """Region of a base or derived layer by name, built on first use (dbu)."""
    lmap, dbu = pdk_cells._layermap(pdk), layout.dbu
    derived = {d["name"]: d for d in _tech(pdk)["derivedLayers"]}
    cache: dict = {}

    def get(name: str) -> pya.Region:
        if name in cache:
            return cache[name]
        d = derived.get(name)
        if d is None:
            li = layout.find_layer(*lmap[f"{name} drawing"])
            r = pya.Region(pya.RecursiveShapeIterator(layout, cell, li)) if li is not None else pya.Region()
        else:
            a, op, p = get(d["layer1"]), d["op"], dict(d["params"] or [])
            b = get(d["layer2"]) if d["layer2"] else None
            if op == "sized":
                dx, dy = p.get("by_x", p.get("by", 0.0)), p.get("by_y", p.get("by", 0.0))
                r = a.sized(round(dx / dbu), round(dy / dbu), 2)
            elif op == "holes":
                r = a.holes()
            else:
                r = {"and": lambda: a & b, "not": lambda: a - b, "or": lambda: a + b, "xor": lambda: a ^ b,
                     "interacting": lambda: a.interacting(b), "not_interacting": lambda: a.not_interacting(b),
                     "inside": lambda: a.inside(b), "not_inside": lambda: a.not_inside(b),
                     "outside": lambda: a.outside(b), "not_outside": lambda: a.not_outside(b),
                     "overlapping": lambda: a.overlapping(b), "not_overlapping": lambda: a.not_overlapping(b),
                     "covering": lambda: a.covering(b)}[op]()
        cache[name] = r.merged()
        return cache[name]

    return get


def _options(rule: dict) -> tuple[dict, dict]:
    """(rule params, keyword options of the KLayout check)."""
    p = dict(rule["params"] or [])
    kw = {"metrics": METRIC[p.get("measure", "euclidian")]}
    if p.get("abutting") == "allowed":
        kw["zero_distance_mode"] = pya.ZeroDistanceMode.NeverIncludeZeroDistance
    elif p.get("without_touching_edges"):
        kw["zero_distance_mode"] = pya.ZeroDistanceMode.IncludeZeroDistanceWhenOverlapping
    return p, kw


def _boxes(ep: pya.EdgePairs) -> list:
    return [e.bbox() for e in ep.each()]


def _spacing_table(r: pya.Region, value, dbu: float, kw: dict) -> list:
    """Width-dependent spacing [[header, default], [[w, l], s, ...]]: s applies next to shapes at
    least w wide."""
    (_, default), entries = value
    steps = [(entries[i][0], entries[i + 1]) for i in range(0, len(entries), 2)]
    base = max([default] + [s for w, s in steps if w == 0.0])
    out = _boxes(r.space_check(round(base / dbu), **kw))
    for w, s in steps:
        if w > 0.0 and s > base:
            half = (round(w / dbu) - 1) // 2
            wide = r.sized(-half).sized(half)
            out += _boxes(r.space_check(round(s / dbu), **kw).interacting(wide))
    return out


def _opp_extension(outer: pya.Region, inner: pya.Region, value, dbu: float) -> list:
    """LEF-style enclosure (a, b): a on one pair of opposite sides and b on the other."""
    a, b = (round(v / dbu) for v in value)
    out = []
    for poly in inner.overlapping(outer).each():
        box = pya.Region(poly.bbox())
        if (box.sized(a, b, 2) - outer).is_empty() or (box.sized(b, a, 2) - outer).is_empty():
            continue
        out.append(poly.bbox())
    return out


def _marks(rule: dict, layer, dbu: float) -> list:
    """Error boxes (dbu) of one rule."""
    p, kw = _options(rule)
    check, names, value = p.get("check"), rule["layers"], rule["value"]
    kind = rule["defName"]
    if kind == "minWidth":
        return _boxes(layer(names[0]).width_check(round(value / dbu), **kw))
    if kind == "minOppExtension":
        return _opp_extension(layer(names[0]), layer(names[1]), value, dbu)
    d = round(value / dbu) if not isinstance(value, list) else None
    if kind == "minOverlapDistance":
        return _boxes(layer(names[0]).overlap_check(layer(names[1]), d, **kw))
    if kind == "minExtensionDistance":
        outer, inner = layer(names[0]), layer(names[1])
        if check == "enclosed":
            return _boxes(inner.enclosed_check(outer, d, **kw))
        return _boxes(outer.enclosing_check(inner, d, **kw))
    if len(names) == 2:
        return _boxes(layer(names[0]).separation_check(layer(names[1]), d, **kw))
    r = layer(names[0])
    if d is None:
        return _spacing_table(r, value, dbu, kw)
    if check == "notch":
        return _boxes(r.notch_check(d, **kw))
    if check == "isolated":
        return _boxes(r.isolated_check(d, **kw))
    return _boxes(r.space_check(d, **kw))


def markers(pdk: str, layout: pya.Layout, cell: pya.Cell) -> list:
    """[(rule ID, error box in µm)] of every checked rule."""
    layer = _layers(pdk, layout, cell)
    return [(rule["ID"] or rule["name"], b.to_dtype(layout.dbu))
            for rule in _rules(pdk) for b in _marks(rule, layer, layout.dbu)]


def violations(pdk: str, layout: pya.Layout, cell: pya.Cell) -> dict:
    out: dict = {}
    for key, _ in markers(pdk, layout, cell):
        out[key] = out.get(key, 0) + 1
    logger.debug("%s %s: %s", pdk, cell.name, out)
    return out
