"""
Guard rings drawn from the PDK's rules (plan pce_model_devices.md phase 3b), not by a PDK pCell.
Per PDK the recipe is the "rings" section of WorkDir/pdk/<pdk>/alda_<pdk>.json: which layers make
the band, the cuts, the implant and the well fills, each dimension a rule ID of
pce_tech_<pdk>.json (szaboga1's pCell model, Apache-2.0) or a value with its source.

A ring is a closed band of width grw around a rectangular opening: tap, li/metal bands, one row of
stacked cuts per side (clear of the opening's corners by the cut space, centred), the implant band
(tap sized by its enclosure) and solid fills (well, hvi, Dualgate) over opening and ring.

kinds(pdk)                                  -> ring kinds of the PDK
grw_min(pdk, kind)                          -> narrowest band the rules allow (µm, on the grid)
draw(pdk, kind, opening, layout, cell, grw) -> {"grw", "bbox"} (bbox of all drawn shapes)

Deep n-well frames (phase 3b-2, "frames" section): a tap ring around the wells of isolated NMOS
(holes), the deep well over it, wells minus or over the holes, and an outer guard ring (gf180, DN.3).
frames(pdk)                                 -> frame kinds of the PDK
frame_spec(pdk, kind) -> {"around", "hole" (part bbox to hole edge), "margin" (hole edge to frame
    edge), "inset" (frame edge to the tap opening), "wall", "grw"}
draw_frame(pdk, kind, opening, holes, layout, cell, grw) -> {"grw", "bbox"} (opening: the tap's)
"""
from __future__ import annotations

import functools
import json
import math

import klayout.db as pya

import pdk_cells
import pdk_rules
from log_setup import get_logger

# =============================================================================
# CONSTANTS
# =============================================================================
DEBUG = False
EPS = 1e-9

logger = get_logger(__name__, DEBUG)

# =============================================================================
# ALGORITHM
# =============================================================================


@functools.cache
def _recipes(pdk: str) -> dict:
    rings = json.loads((pdk_cells.PDK_DIR / pdk / f"alda_{pdk}.json").read_text())["rings"]
    return {k: {**rings["base"], **v} for k, v in rings["kinds"].items()}


@functools.cache
def _rule_values(pdk: str) -> dict:
    """Rule ID -> the one value a ring needs: a spacing table's default, the smaller side of an
    opposite enclosure (the other side runs along the closed band)."""
    out: dict = {}
    for c in pdk_rules._rules(pdk):
        v = c["value"]
        if c["defName"] == "minOppExtension":
            v = min(v)
        elif isinstance(v, list):
            v = v[0][1]
        out.setdefault(c["ID"], v)
    return out


def _v(pdk: str, x) -> float:
    return x["value"] if isinstance(x, dict) else _rule_values(pdk)[x]


def _grid(pdk: str) -> float:
    return pdk_rules._tech(pdk)["grid"]


def _up(x: float, g: float) -> float:
    return round(math.ceil(x / g - EPS) * g, 6)


def _down(x: float, g: float) -> float:
    return round(math.floor(x / g + EPS) * g, 6)


def kinds(pdk: str) -> list:
    return list(_recipes(pdk))


@functools.cache
def _frames(pdk: str) -> dict:
    a = json.loads((pdk_cells.PDK_DIR / pdk / f"alda_{pdk}.json").read_text())
    base = a["rings"]["base"]
    return {k: {**v, "tap": {**base, **v["tap"]}} for k, v in a.get("frames", {}).items() if k != "_about"}


def frames(pdk: str) -> list:
    return list(_frames(pdk))


def _cut(pdk: str, r: dict) -> tuple[float, float]:
    return max(_v(pdk, x) for x in r["cut_size"]), max(_v(pdk, x) for x in r["cut_space"])


def grw_min(pdk: str, kind: str) -> float:
    return _grw_min(pdk, _recipes(pdk)[kind])


def _grw_min(pdk: str, r: dict) -> float:
    size, _ = _cut(pdk, r)
    need = [_v(pdk, x) for x in r["band_width"]] + [size + 2 * max(_v(pdk, x) for x in r["cut_enclosure"])]
    return _up(max(need), _grid(pdk))


def _row(lo: float, hi: float, size: float, space: float, g: float) -> list:
    """Lower edges of the cuts along one side lo..hi, `space` clear of both ends, centred."""
    run = hi - lo - 2 * space
    n = math.floor((run + space) / (size + space) + EPS)
    start = lo + space + (run - (n * (size + space) - space)) / 2
    return [_down(start, g) + i * (size + space) for i in range(n)]


def draw(pdk: str, kind: str, opening: tuple, layout: pya.Layout, cell: pya.Cell, grw: float | None = None) -> dict:
    return _draw(pdk, _recipes(pdk)[kind], opening, layout, cell, grw)


def _draw(pdk: str, r: dict, opening: tuple, layout: pya.Layout, cell: pya.Cell, grw: float | None) -> dict:
    g = _grid(pdk)
    w = _up(grw if grw is not None else _grw_min(pdk, r), g)
    x0, y0, x1, y1 = opening
    lmap, dbu = pdk_cells._layermap(pdk), layout.dbu

    def shapes(name: str) -> pya.Shapes:
        return cell.shapes(layout.layer(*lmap[f"{name} drawing"]))

    def box(e: float) -> pya.Region:
        return pya.Region(pya.DBox(x0 - e, y0 - e, x1 + e, y1 + e).to_itype(dbu))

    def band(e: float) -> pya.Region:
        return box(w + e) - box(-e)

    for name in r["bands"]:
        shapes(name).insert(band(0.0))
    name, enc = r["implant"]
    shapes(name).insert(band(_v(pdk, enc)))
    for name, enc in r["fills"]:
        shapes(name).insert(box(w + _v(pdk, enc)))

    size, space = _cut(pdk, r)
    off = _down((w - size) / 2, g)
    cuts = [(x, y) for x in _row(x0, x1, size, space, g) for y in (y0 - w + off, y1 + off)]
    cuts += [(x, y) for y in _row(y0, y1, size, space, g) for x in (x0 - w + off, x1 + off)]
    for name in r["cuts"]:
        s = shapes(name)
        for x, y in cuts:
            s.insert(pya.DBox(x, y, x + size, y + size))

    b = cell.dbbox()
    logger.debug("%s: grw %.3f, %d cuts per layer", pdk, w, len(cuts))
    return {"grw": w, "bbox": (b.left, b.bottom, b.right, b.top)}


def _outer(pdk: str, f: dict) -> tuple[float, float]:
    """(space from the tap's outer edge to the outer ring's opening, the outer ring's whole width
    with its implant / fills); (0, 0) without an outer ring."""
    if not f["outer"]:
        return 0.0, 0.0
    kind, space = f["outer"]
    r = _recipes(pdk)[kind]
    over = max([_v(pdk, r["implant"][1])] + [_v(pdk, e) for _, e in r["fills"]])
    return _v(pdk, f["deep"][1]) + _v(pdk, space), grw_min(pdk, kind) + over


def frame_spec(pdk: str, kind: str) -> dict:
    f, g = _frames(pdk)[kind], _grid(pdk)
    grw = _grw_min(pdk, f["tap"])
    deep = _v(pdk, f["deep"][1])
    gap_in = max([_v(pdk, x) for x in f["gap_in"]] + [_v(pdk, f["deep_over_hole"]) - grw - deep])
    to_outer, outer_w = _outer(pdk, f)
    out = max([deep, _v(pdk, f["tap"]["implant"][1]), to_outer + outer_w] + [_v(pdk, e) for _, e in f["holed"]])
    around = _recipes(pdk)[f["around"]]
    return {"around": f["around"], "grw": grw, "wall": _up(_v(pdk, f["wall"]), g),
            "hole": round(_v(pdk, f["hole"]) - _v(pdk, around["implant"][1]), 6),
            "margin": _up(gap_in + grw + out, g), "inset": _up(out + grw, g)}


def draw_frame(pdk: str, kind: str, opening: tuple, holes: list, layout: pya.Layout, cell: pya.Cell,
               grw: float | None = None) -> dict:
    f = _frames(pdk)[kind]
    lmap, dbu = pdk_cells._layermap(pdk), layout.dbu
    w = _draw(pdk, f["tap"], opening, layout, cell, grw)["grw"]
    x0, y0, x1, y1 = opening

    def shapes(name: str) -> pya.Shapes:
        return cell.shapes(layout.layer(*lmap[f"{name} drawing"]))

    def box(e: float) -> pya.Region:
        return pya.Region(pya.DBox(x0 - e, y0 - e, x1 + e, y1 + e).to_itype(dbu))

    hole = pya.Region()
    for h in holes:
        hole.insert(pya.DBox(*h).to_itype(dbu))
    name, enc = f["deep"]
    shapes(name).insert(box(w + _v(pdk, enc)))
    for name, enc in f["holed"]:
        shapes(name).insert(box(w + _v(pdk, enc)) - hole)
    for name in f["in_holes"]:
        shapes(name).insert(hole)
    if f["outer"]:
        e = w + _outer(pdk, f)[0]
        draw(pdk, f["outer"][0], (x0 - e, y0 - e, x1 + e, y1 + e), layout, cell)
    b = cell.dbbox()
    return {"grw": w, "bbox": (b.left, b.bottom, b.right, b.top)}
