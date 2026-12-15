"""
Gate landings of a PDK whose MOS pCell leaves the gates on poly (gf180mcuD; plan
pce_model_devices.md phase 4a): above every gate finger a poly pad, one contact and a metal pad,
so the in-block router (lib/block_router) reaches the gates on metal like sky130's pCell gate
contacts. Recipe: alda_<pdk>.json "gate_contact" {for_class, terminal, pad, cut, metal, cut_size,
pad_enclosure, metal_enclosure} (rule IDs; an enclosure takes its larger value on every side, so
the square metal pad also meets the end-of-line overlap). The distance dy from the finger's poly end
to the contact is scanned by lib/pdk_gaps (gaps_<pdk>.json devices[m]["gate_contact"]).

geometry(pdk, device, params, dy=None) -> pdk_cells.device_geometry with the landings drawn
    (dy None: the scanned one; a device without a recipe: the plain pCell)
draw_into(pdk, device, params, layout, cell) -> the landings into cell, in the pCell's frame
    (export_gds: next to the pCell instance)
"""
from __future__ import annotations

import functools
import json

import klayout.db as pya

import pdk_cells
import pdk_rules
from log_setup import get_logger

# =============================================================================
# CONSTANTS
# =============================================================================
DEBUG = False

logger = get_logger(__name__, DEBUG)

# =============================================================================
# ALGORITHM
# =============================================================================


@functools.cache
def _alda(pdk: str) -> dict:
    return json.loads((pdk_cells.PDK_DIR / pdk / f"alda_{pdk}.json").read_text())


def recipe(pdk: str, device: str) -> dict | None:
    r = _alda(pdk).get("gate_contact")
    return r if r and _alda(pdk)["devices"][device]["class"] in r["for_class"] else None


def _value(pdk: str, rid: str) -> float:
    v = next(c["value"] for c in pdk_rules._rules(pdk) if c["ID"] == rid)
    return max(v) if isinstance(v, list) else v


@functools.cache
def _scanned(pdk: str) -> dict:
    f = pdk_cells.PDK_DIR / pdk / f"gaps_{pdk}.json"
    return {m: d["gate_contact"] for m, d in json.loads(f.read_text())["devices"].items() if "gate_contact" in d}


def _draw(pdk: str, r: dict, dy: float):
    lmap = pdk_cells._layermap(pdk)
    cut = _value(pdk, r["cut_size"])
    pad = cut + 2 * _value(pdk, r["pad_enclosure"])
    met = cut + 2 * _value(pdk, r["metal_enclosure"])

    def draw(ly: pya.Layout, cell: pya.Cell, pins: dict) -> None:
        sh = {n: cell.shapes(ly.layer(*lmap[f"{r[n]} drawing"])) for n in ("pad", "cut", "metal")}
        for _layer, (x0, _y0, x1, y1) in pins[r["terminal"]]:
            cx, cb = (x0 + x1) / 2, y1 + dy
            pw = max(pad, x1 - x0)
            sh["pad"].insert(pya.DBox(x0, y1, x1, cb))                  # neck from the finger end
            sh["pad"].insert(pya.DBox(cx - pw / 2, cb - (pad - cut) / 2, cx + pw / 2, cb + cut + (pad - cut) / 2))
            sh["cut"].insert(pya.DBox(cx - cut / 2, cb, cx + cut / 2, cb + cut))
            sh["metal"].insert(pya.DBox(cx - met / 2, cb - (met - cut) / 2, cx + met / 2, cb + cut + (met - cut) / 2))
    return draw


def geometry(pdk: str, device: str, params: dict, dy: float | None = None) -> dict:
    r = recipe(pdk, device)
    if r is None:
        return pdk_cells.device_geometry(pdk, device, params)
    return pdk_cells.device_geometry(pdk, device, params, _draw(pdk, r, _scanned(pdk)[device] if dy is None else dy))


def draw_into(pdk: str, device: str, params: dict, ly: pya.Layout, cell: pya.Cell) -> None:
    r = recipe(pdk, device)
    if r is not None:
        _draw(pdk, r, _scanned(pdk)[device])(ly, cell, pdk_cells.device_geometry(pdk, device, params)["pins"])
