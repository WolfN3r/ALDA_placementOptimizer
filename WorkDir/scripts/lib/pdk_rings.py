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


def _cut(pdk: str, r: dict) -> tuple[float, float]:
    return max(_v(pdk, x) for x in r["cut_size"]), max(_v(pdk, x) for x in r["cut_space"])


def grw_min(pdk: str, kind: str) -> float:
    r = _recipes(pdk)[kind]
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
    r, g = _recipes(pdk)[kind], _grid(pdk)
    w = _up(grw if grw is not None else grw_min(pdk, kind), g)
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
    logger.debug("%s %s: grw %.3f, %d cuts per layer", pdk, kind, w, len(cuts))
    return {"grw": w, "bbox": (b.left, b.bottom, b.right, b.top)}
