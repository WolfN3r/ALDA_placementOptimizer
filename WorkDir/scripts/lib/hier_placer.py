"""
Geometry of hierarchical placement (plan .claude/plans/hierarchical_placement.md, P2):
a placed child subckt becomes one macro block for its parent's round, and after the top
round every macro is expanded back into its child's placed blocks.

Orientations follow LEF/DEF: MX flips about the x-axis (y -> H - y), MY about the y-axis
(x -> W - x), R180 = both. Positions are lower-left corners; pins are absolute in a
placement and relative to the macro's lower-left corner in a layout.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from log_setup import get_logger
from spacing import MIXED_TYPE_SEP

# =============================================================================
# CONSTANTS
# =============================================================================
DEBUG = False

ORIENTS = ("R0", "MX", "MY", "R180")        # mirrored copies of a layout are free variants (D4)
_FLIPS = {"R0": (0, 0), "MX": (0, 1), "MY": (1, 0), "R180": (1, 1)}   # (flip x, flip y)
_ORIENT_OF = {v: k for k, v in _FLIPS.items()}
_SWAP_X = {"left": "right", "right": "left"}     # pin side after flipping x (MY)
_SWAP_Y = {"top": "bottom", "bottom": "top"}     # pin side after flipping y (MX)
_ROUND = 6

logger = get_logger(__name__, DEBUG)

# =============================================================================
# ALGORITHM
# =============================================================================

def compose(outer: str, inner: str) -> str:
    """Orientation of a member with orientation `inner` inside a macro placed as `outer`."""
    (ox, oy), (ix, iy) = _FLIPS[outer], _FLIPS[inner]
    return _ORIENT_OF[(ox ^ ix, oy ^ iy)]


def orient_point(x: float, y: float, w: float, h: float, orient: str) -> tuple[float, float]:
    fx, fy = _FLIPS[orient]
    return (round(w - x, _ROUND) if fx else x, round(h - y, _ROUND) if fy else y)


def _orient_box(bb: dict, w: float, h: float, orient: str, dx: float, dy: float) -> dict:
    x0, y0 = orient_point(bb["x_min"], bb["y_min"], w, h, orient)
    x1, y1 = orient_point(bb["x_max"], bb["y_max"], w, h, orient)
    return {"x_min": round(min(x0, x1) + dx, _ROUND), "y_min": round(min(y0, y1) + dy, _ROUND),
            "x_max": round(max(x0, x1) + dx, _ROUND), "y_max": round(max(y0, y1) + dy, _ROUND)}


def _orient_pins(pins: dict, w: float, h: float, orient: str, dx: float, dy: float) -> dict:
    """Pins are points {x, y} or rectangles {x_min, ..., side}; mirroring swaps the side."""
    fx, fy = _FLIPS[orient]
    out = {}
    for name, p in pins.items():
        if "x" in p:
            x, y = orient_point(p["x"], p["y"], w, h, orient)
            out[name] = {**p, "x": round(x + dx, _ROUND), "y": round(y + dy, _ROUND)}
        else:
            side = p.get("side", "")
            if (fx and side in _SWAP_X) or (fy and side in _SWAP_Y):
                side = {**_SWAP_X, **_SWAP_Y}[side]
            out[name] = {**p, **_orient_box(p, w, h, orient, dx, dy), "side": side} if "side" in p \
                else {**p, **_orient_box(p, w, h, orient, dx, dy)}
    return out


def normalize(placed: dict, pad: float = 0.0) -> tuple[float, float, dict]:
    """(W, H, placed shifted so the box starts at (0, 0)), in place. The box holds every
    main_bbox grown by its routing `reserve_margin`, plus `pad` per side (route_reserve)."""
    m = lambda e: e.get("reserve_margin", 0.0)
    x0 = min(e["main_bbox"]["x_min"] - m(e) for e in placed.values()) - pad
    y0 = min(e["main_bbox"]["y_min"] - m(e) for e in placed.values()) - pad
    w = max(e["main_bbox"]["x_max"] + m(e) for e in placed.values()) + pad - x0
    h = max(e["main_bbox"]["y_max"] + m(e) for e in placed.values()) + pad - y0
    for e in placed.values():
        shift(e, -x0, -y0)
    return round(w, _ROUND), round(h, _ROUND), placed


def shift(entry: dict, dx: float, dy: float) -> None:
    bb = entry["main_bbox"]
    for k in ("x_min", "x_max"):
        bb[k] = round(bb[k] + dx, _ROUND)
    for k in ("y_min", "y_max"):
        bb[k] = round(bb[k] + dy, _ROUND)
    for p in entry.get("pins", {}).values():
        for k in ("x", "x_min", "x_max"):
            if k in p:
                p[k] = round(p[k] + dx, _ROUND)
        for k in ("y", "y_min", "y_max"):
            if k in p:
                p[k] = round(p[k] + dy, _ROUND)
    for sub in entry.get("sub_blocks", {}).values():
        shift(sub, dx, dy)


def macro_spacing_key(member_keys: list) -> str:
    """Worst case over all members (spacing.compute_block_spacing splits MIXED_TYPE_SEP keys)."""
    # TODO(OPEN-047): worst case over every member makes the macro one big rectangle
    # for its neighbours; a router-aware rule (edge members only, inset) belongs here.
    return MIXED_TYPE_SEP.join(sorted({k for key in member_keys for k in key.split(MIXED_TYPE_SEP) if k}))


def port_pin(points: list) -> tuple[float, float]:
    """Position of a macro's port pin from the child's points on that net."""
    # TODO(OPEN-048): centroid of the child's blocks on the net; nearest block or one pin
    # per block are the alternatives once HPWL uses pin positions (plan D11).
    return (round(sum(p[0] for p in points) / len(points), _ROUND),
            round(sum(p[1] for p in points) / len(points), _ROUND))


def macro_variants(layouts: list, orients: tuple = ORIENTS) -> list:
    """One variant per distinct layout ({w, h, pins: {net: (x, y)}}) and orientation."""
    distinct: list = []
    for lay in layouts:
        if lay not in distinct:
            distinct.append(lay)
    variants = []
    for li, lay in enumerate(distinct):
        for orient in orients:
            pins = {}
            for net, (x, y) in lay["pins"].items():
                px, py = orient_point(x, y, lay["w"], lay["h"], orient)
                pins[net] = {"x": px, "y": py}
            variants.append({"main_bbox": {"x_min": 0.0, "y_min": 0.0, "x_max": lay["w"], "y_max": lay["h"]},
                             "pin_positions": pins, "rotation_deg": 0, "is_used": not variants,
                             "macro": {"layout": li, "orient": orient}})
    return variants


def pin_block_id(pin: str) -> int:
    """Block id of a netlist pin reference "B<id>_<pin>"."""
    return int(pin[1:pin.index("_")])


def boundary_nets(nets: list, inside: set) -> set:
    """Nets with pins on blocks in `inside` and on blocks outside it (the macro's ports)."""
    out = set()
    for net in nets:
        ids = {pin_block_id(p) for p in net["pins"]}
        if ids & inside and ids - inside:
            out.add(net["net_id"])
    return out


def round_nets(nets: list, own: set, child_of: dict, macro_id: dict) -> list:
    """Nets of one round: pins on own blocks stay, pins inside a child instance become one
    pin "B<macro>_<net>" of its macro, pins outside the round's instance are dropped."""
    out = []
    for net in nets:
        pins: list = []
        for p in net["pins"]:
            bid = pin_block_id(p)
            if bid in own:
                pins.append(p)
            elif bid in child_of:
                mp = f"B{macro_id[child_of[bid]]}_{net['net_id']}"
                if mp not in pins:
                    pins.append(mp)
        if pins:
            out.append({**net, "pins": pins})
    return out


def expand(layout: dict, x: float, y: float, orient: str) -> dict:
    """The layout's placed entries ({key: {main_bbox, pins?, orient?, sub_blocks?}}) for a
    macro placed with its lower-left corner at (x, y) and orientation `orient`."""
    w, h = layout["w"], layout["h"]
    out = {}
    for key, e in layout["placed"].items():
        new = {**e, "main_bbox": _orient_box(e["main_bbox"], w, h, orient, x, y),
               "orient": compose(orient, e.get("orient", "R0"))}
        if "pins" in e:
            new["pins"] = _orient_pins(e["pins"], w, h, orient, x, y)
        if "sub_blocks" in e:
            new["sub_blocks"] = {k: {**s, "main_bbox": _orient_box(s["main_bbox"], w, h, orient, x, y),
                                     **({"pins": _orient_pins(s["pins"], w, h, orient, x, y)} if "pins" in s else {})}
                                 for k, s in e["sub_blocks"].items()}
        out[key] = new
    return out
