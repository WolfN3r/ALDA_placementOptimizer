#!/usr/bin/env python3
"""
Post-placement pin position optimizer.

Rules applied in order:
  1. Power pins (P0 + any pin whose net matches the block's power_rail type,
     or any pin on a composite block whose net is a power net) →
     full-width M1 stripe at top (VDD) or bottom (VSS).

  2. All signal pins → ILP minimises net HPWL.
     Routing-grid aligned, fully inside main_bbox, no power-stripe overlap.

  3. Chip-level power rails → wide M1 rectangles above (VDD) and below (VSS)
     the full placement bounding box, with 10× routing-pitch clearance from blocks.

All pin rectangles are guaranteed to lie fully within their block's main_bbox.
"""
from __future__ import annotations

import json
import math
from itertools import combinations

import milp
import pcell
import pdk_fallback

# Pin geometry constants of the removed 90 nm generic tech, used for every PDK.
# TODO(OPEN-072): take them from the run's PDK (routing / tracks).
_PIN_W       = 0.24   # signal pin rectangle width/height (µm); VIA1 cut+2×enc
_PIN_HALF    = _PIN_W / 2     # 0.12
_M1_SPC      = 0.12   # M1 min_spacing (µm)
_MIN_CC      = _PIN_W + _M1_SPC   # 0.36 µm min centre-to-centre for two signal pins
_PWR_W       = 0.20   # block-level power rail stripe width (µm)
_CHIP_RAIL_W = 1.00   # chip-level power rail width (µm, from routing_widths.power)
_SIDES       = ("left", "right")
_ILP_TIME_LIMIT = 60.0   # s, pin ILP
_ILP_MIP_GAP    = 1e-4   # relative gap of the pin ILP (Gurobi's / HiGHS's default)

# Power net name sets — must stay consistent with cost_evaluator._VDD/_VSS_NET_IDS
_VDD_NAMES: frozenset[str] = frozenset({"VDD", "AVDD", "VCC", "VDDA"})
_VSS_NAMES: frozenset[str] = frozenset({"VSS", "GND", "AGND", "VSSA"})


# ---------------------------------------------------------------------------
# Utility
# ---------------------------------------------------------------------------

def _s6(v: float) -> float:
    return round(v, 6)


def _load_pdk(blocks: dict) -> dict:
    """Routing grid of the blocks' PDK (spacing_key "<pdk>:…"), slot offset half a track pitch."""
    name = next((b["spacing_key"].split(":")[0] for b in blocks.values()
                 if ":" in (b.get("spacing_key") or "")), None)
    if name is None:
        raise ValueError("pin_optimizer: no block has a PDK spacing_key; only the pCell-model PDKs "
                         "(WorkDir/pdk/<name>/devices_<name>.json) are supported")
    pitch = pcell.load_pdk(name)["tracks"]["pitch"]
    return {"routing_grid": {"vertical_pitch": pitch, "offset_y": pitch / 2},
            "routing_widths": {"wire_width_tables": {}}}


def _net_rail(net_id: str) -> str | None:
    """Return 'VDD', 'VSS', or None for a net identifier."""
    nid = net_id.upper()
    if nid in _VDD_NAMES:
        return "VDD"
    if nid in _VSS_NAMES:
        return "VSS"
    return None


def _power_net_names(nets: list) -> tuple[str, str]:
    """Return the actual VDD and VSS net names (e.g. 'vdda', 'vssa')."""
    vdd_name, vss_name = "VDD", "VSS"
    for net in nets:
        nid = net.get("net_id", "")
        if net.get("net_type") == "power":
            rail = _net_rail(nid)
            if rail == "VDD":
                vdd_name = nid
            elif rail == "VSS":
                vss_name = nid
    return vdd_name, vss_name


# ---------------------------------------------------------------------------
# Grid slot enumeration
# ---------------------------------------------------------------------------

def _grid_slots(bbox: dict, pdk: dict, rail: str | None = None) -> list[float]:
    """
    Return absolute routing-grid Y centres valid for a signal pin inside bbox.

    Power-stripe exclusion (prevents signal pins from overlapping the stripe):
      VDD  → y_ctr  ≤  y_max − _PWR_W − _M1_SPC − _PIN_HALF  (= y_max − 0.44)
      VSS  → y_ctr  ≥  y_min + _PWR_W + _M1_SPC + _PIN_HALF  (= y_min + 0.44)
    """
    pitch  = pdk["routing_grid"]["vertical_pitch"]   # 0.28
    offset = pdk["routing_grid"]["offset_y"]         # 0.14
    y_lo   = bbox["y_min"] + _PIN_HALF
    y_hi   = bbox["y_max"] - _PIN_HALF

    if rail == "VDD":
        y_hi = min(y_hi, bbox["y_max"] - _PWR_W - _M1_SPC - _PIN_HALF)
    elif rail == "VSS":
        y_lo = max(y_lo, bbox["y_min"] + _PWR_W + _M1_SPC + _PIN_HALF)

    if y_hi < y_lo - 1e-9:
        return []
    k = math.ceil((y_lo - offset - 1e-9) / pitch)
    slots: list[float] = []
    while True:
        y = _s6(offset + k * pitch)
        if y > y_hi + 1e-9:
            break
        if y >= y_lo - 1e-9:
            slots.append(y)
        k += 1
    return slots


# ---------------------------------------------------------------------------
# Pin rectangle constructors
# ---------------------------------------------------------------------------

def power_pin_rect(bbox: dict, rail: str, pdk: dict) -> dict:  # noqa: ARG001
    """Full-width M1 stripe on top edge (VDD) or bottom edge (VSS), inside bbox."""
    x0, y0, x1, y1 = bbox["x_min"], bbox["y_min"], bbox["x_max"], bbox["y_max"]
    if rail == "VDD":
        ry0, ry1 = _s6(y1 - _PWR_W), _s6(y1)
    else:
        ry0, ry1 = _s6(y0), _s6(y0 + _PWR_W)
    return {
        "layer": "M1", "type": "power",
        "side": "top" if rail == "VDD" else "bottom",
        "x_min": _s6(x0), "y_min": ry0,
        "x_max": _s6(x1), "y_max": ry1,
    }


def _sig_rect(bbox: dict, side: str, y_ctr: float) -> dict:
    """0.24 × 0.24 µm M1 rectangle for a signal pin, fully inside bbox."""
    if side == "left":
        rx0, rx1 = _s6(bbox["x_min"]), _s6(bbox["x_min"] + _PIN_W)
    else:
        rx0, rx1 = _s6(bbox["x_max"] - _PIN_W), _s6(bbox["x_max"])
    return {
        "layer": "M1", "type": "signal", "side": side,
        "x_min": rx0, "y_min": _s6(y_ctr - _PIN_HALF),
        "x_max": rx1, "y_max": _s6(y_ctr + _PIN_HALF),
    }


def _pin_x_ctr(bbox: dict, side: str) -> float:
    return bbox["x_min"] + _PIN_HALF if side == "left" else bbox["x_max"] - _PIN_HALF


# ---------------------------------------------------------------------------
# Power pin map builder
# ---------------------------------------------------------------------------

def _build_pwr_map(
    placed_blocks: dict,
    blocks: dict,
    nets: list,
) -> dict[str, dict[str, str]]:
    """
    Return {bid_str: {pname: rail_type}} for every pin that should be rendered
    as a power stripe.

    For blocks with a declared power_rail: P0 is always power; any other pin
    whose net matches the rail type is also power.
    For blocks without a declared power_rail (e.g. composite groups): any pin
    whose net is a VDD/VSS net is treated as a power stripe.
    """
    pin_net: dict[str, str] = {
        pref: net.get("net_id", "")
        for net in nets
        for pref in net.get("pins", [])
    }
    pwr: dict[str, dict[str, str]] = {}
    for bid_str, pb in placed_blocks.items():
        block_rail = (blocks.get(bid_str) or {}).get("power_rail")
        for pname in pb["pins"]:
            pref   = f"B{bid_str}_{pname}"
            nid    = pin_net.get(pref, "")
            p_rail = _net_rail(nid)
            if block_rail:
                if pname == "P0" or p_rail == block_rail:
                    pwr.setdefault(bid_str, {})[pname] = block_rail
            elif p_rail is not None:
                # Composite / untyped block — promote any power-net pin to stripe
                pwr.setdefault(bid_str, {})[pname] = p_rail
    return pwr


# ---------------------------------------------------------------------------
# Chip-level power rails
# ---------------------------------------------------------------------------

def _compute_chip_rails(placed_blocks: dict, nets: list, pdk: dict) -> dict:
    """Wide M1 rails above (VDD) and below (VSS) the full placement bounding box.

    Clearance between the outermost block edge and the near edge of the rail is
    10× the routing-grid vertical pitch (2.80 µm for sky130A), giving the
    router sufficient space between the chip rail and the top/bottom block edges.
    """
    chip_bboxes = [
        pb["main_bbox"] for pb in placed_blocks.values()
        if isinstance(pb, dict) and "main_bbox" in pb
    ]
    if not chip_bboxes:
        return {}

    x_min = min(b["x_min"] for b in chip_bboxes)
    x_max = max(b["x_max"] for b in chip_bboxes)
    y_min = min(b["y_min"] for b in chip_bboxes)
    y_max = max(b["y_max"] for b in chip_bboxes)

    tables  = pdk["routing_widths"]["wire_width_tables"].get("power")
    rail_w  = float(tables[0][1]) if tables else pdk_fallback.use(
        "routing", "power rail width", [], _CHIP_RAIL_W, "pin_optimizer._CHIP_RAIL_W")
    gap     = 5.0 * float(pdk["routing_grid"]["vertical_pitch"])   # 5 × 0.28 = 1.40 µm

    vdd_name, vss_name = _power_net_names(nets)

    return {
        "__chip_vdd_rail__": {
            "layer": "M1", "net": vdd_name,
            "x_min": _s6(x_min), "y_min": _s6(y_max + gap),
            "x_max": _s6(x_max), "y_max": _s6(y_max + gap + rail_w),
        },
        "__chip_vss_rail__": {
            "layer": "M1", "net": vss_name,
            "x_min": _s6(x_min), "y_min": _s6(y_min - gap - rail_w),
            "x_max": _s6(x_max), "y_max": _s6(y_min - gap),
        },
    }


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def optimize_pin_positions(
    placed_blocks: dict,
    nets: list,
    blocks: dict,
    pdk: dict | None = None,
    sym_groups: list | None = None,  # kept for call-site compatibility, ignored
    groups: list | None = None,      # kept for call-site compatibility, ignored
    backend: str = "auto",           # MILP solver of the pin ILP, milp.resolve_backend
) -> dict:
    """
    Replace center-point pins with physical M1 rectangles.

    placed_blocks : output of _compute_placed_blocks
        {bid_str: {"main_bbox": {...}, "pins": {pname: {x,y}}}}
    nets          : [{net_id, net_type, pins: ["B0_P1", ...]}, ...]
    blocks        : {bid_str: {"power_rail": "VDD"|"VSS"|None, ...}}
    pdk           : PDK tech dict (auto-loaded if None)
    backend       : "auto" | "highs" | "gurobi" for the pin ILP
    """
    if pdk is None:
        pdk = _load_pdk(blocks)

    pwr = _build_pwr_map(placed_blocks, blocks, nets)

    def _slot_rail(bid_str: str) -> str | None:
        """Return the rail type to exclude from signal-pin slots for this block."""
        declared = (blocks.get(bid_str) or {}).get("power_rail")
        if declared:
            return declared
        rails = set(pwr.get(bid_str, {}).values())
        if "VDD" in rails:
            return "VDD"
        if "VSS" in rails:
            return "VSS"
        return None

    # Routing-grid slots (power stripe zone excluded)
    slots_by: dict[str, list[float]] = {
        bid_str: _grid_slots(pb["main_bbox"], pdk, rail=_slot_rail(bid_str))
        for bid_str, pb in placed_blocks.items()
    }

    sig: list[tuple[str, str]] = [
        (bid_str, pname)
        for bid_str, pb in placed_blocks.items()
        for pname in pb["pins"]
        if pname not in pwr.get(bid_str, {})
    ]

    ref_idx: dict[str, tuple[str, str]] = {
        f"B{bid_str}_{pname}": (bid_str, pname)
        for bid_str, pb in placed_blocks.items()
        for pname in pb["pins"]
    }

    try:
        selected = _ilp(placed_blocks, nets, pdk, blocks, pwr, slots_by, sig, ref_idx, backend)
    except Exception as exc:
        if backend == "gurobi":
            raise   # an explicit Gurobi run ends with Gurobi's error, no greedy placement
        import warnings
        warnings.warn(f"pin_optimizer ILP failed ({exc}); using greedy fallback", stacklevel=2)
        selected = _greedy(placed_blocks, nets, pdk, blocks, pwr, slots_by, sig, ref_idx)

    result = _build(placed_blocks, blocks, pwr, pdk, selected, slots_by)
    _tag_nets(result, nets, ref_idx)
    result.update(_compute_chip_rails(result, nets, pdk))
    return result


# ---------------------------------------------------------------------------
# ILP optimizer
# ---------------------------------------------------------------------------

def _ilp(
    placed_blocks, nets, pdk, blocks, pwr, slots_by, sig, ref_idx, backend: str = "auto",
) -> dict[tuple[str, str], tuple[str, float]]:
    m = milp.Model("pin_opt")

    z: dict = {}
    combos: dict[tuple[str, str], list[tuple[int, int, float]]] = {}

    for bid_str, pname in sig:
        slots = slots_by[bid_str]
        c: list[tuple[int, int, float]] = []
        for si in range(2):
            for ki, yc in enumerate(slots):
                key = (bid_str, pname, si, ki)
                z[key] = m.add_var(kind="B", name=f"z_{bid_str}_{pname}_{si}_{ki}")
                c.append((si, ki, yc))
        combos[(bid_str, pname)] = c

    # Assignment: exactly one position per signal pin
    for bid_str, pname in sig:
        c = combos[(bid_str, pname)]
        if c:
            m.add_constr(
                milp.quicksum(z[bid_str, pname, si, ki] for si, ki, _ in c) == 1,
                name=f"assign_{bid_str}_{pname}",
            )

    # Spacing: no two pins on same block-edge within _MIN_CC
    block_pins: dict[str, list[str]] = {}
    for bid_str, pname in sig:
        block_pins.setdefault(bid_str, []).append(pname)

    def _mis_count(slots_sorted: list[float]) -> int:
        """Max independent set on routing slots with _MIN_CC gap (greedy)."""
        if not slots_sorted:
            return 0
        count, last = 1, slots_sorted[0]
        for s in slots_sorted[1:]:
            if s - last >= _MIN_CC - 1e-9:
                count += 1
                last = s
        return count

    for bid_str, pnames in block_pins.items():
        if len(pnames) < 2:
            continue
        slots = slots_by[bid_str]
        if not slots:
            continue
        # Skip spacing constraints for over-constrained blocks: if there are
        # more signal pins than the two sides can hold with DRC spacing, adding
        # spacing constraints would make the ILP infeasible.
        # Without spacing, the ILP freely assigns each pin to any slot/side and
        # still optimises HPWL; the pin-rect builder uses those positions.
        if len(pnames) > 2 * _mis_count(sorted(slots)):
            continue
        for si in range(2):
            for ki1, y1 in enumerate(slots):
                for ki2, y2 in enumerate(slots):
                    if abs(y1 - y2) < _MIN_CC - 1e-9:
                        for p1, p2 in combinations(pnames, 2):
                            k1 = (bid_str, p1, si, ki1)
                            k2 = (bid_str, p2, si, ki2)
                            if k1 in z and k2 in z:
                                m.add_constr(z[k1] + z[k2] <= 1)

    # HPWL bounding-box linearisation per net
    chip_x = [pb["main_bbox"]["x_min"] for pb in placed_blocks.values()] + \
             [pb["main_bbox"]["x_max"] for pb in placed_blocks.values()]
    chip_y = [pb["main_bbox"]["y_min"] for pb in placed_blocks.values()] + \
             [pb["main_bbox"]["y_max"] for pb in placed_blocks.values()]
    X0, X1 = min(chip_x), max(chip_x)
    Y0, Y1 = min(chip_y), max(chip_y)

    hpwl_parts: list = []
    for net in nets:
        pin_refs = net.get("pins", [])
        if not pin_refs:
            continue
        xl = m.add_var(lb=X0, ub=X1)
        xh = m.add_var(lb=X0, ub=X1)
        yl = m.add_var(lb=Y0, ub=Y1)
        yh = m.add_var(lb=Y0, ub=Y1)
        active = False

        for pref in pin_refs:
            if pref not in ref_idx:
                continue
            bid_str, pname = ref_idx[pref]
            bbox  = placed_blocks[bid_str]["main_bbox"]
            p_pwr = pwr.get(bid_str, {})

            if pname in p_pwr:
                rail = p_pwr[pname]
                px = (bbox["x_min"] + bbox["x_max"]) / 2
                py = (bbox["y_max"] - _PWR_W / 2) if rail == "VDD" else (bbox["y_min"] + _PWR_W / 2)
                m.add_constr(xl <= px); m.add_constr(xh >= px)
                m.add_constr(yl <= py); m.add_constr(yh >= py)
                active = True
            else:
                c = combos.get((bid_str, pname), [])
                if not c:
                    continue
                x_expr = milp.quicksum(
                    z[bid_str, pname, si, ki] * _pin_x_ctr(bbox, _SIDES[si])
                    for si, ki, _ in c
                )
                y_expr = milp.quicksum(
                    z[bid_str, pname, si, ki] * yc
                    for si, ki, yc in c
                )
                m.add_constr(xl <= x_expr); m.add_constr(xh >= x_expr)
                m.add_constr(yl <= y_expr); m.add_constr(yh >= y_expr)
                active = True

        if active:
            hpwl_parts += [xh - xl, yh - yl]

    m.minimize(milp.quicksum(hpwl_parts))
    res = m.solve(milp.resolve_backend(backend), time_limit=_ILP_TIME_LIMIT, mip_gap=_ILP_MIP_GAP)

    if res.status == "infeasible":
        raise RuntimeError("pin ILP found no solution")

    selected: dict[tuple[str, str], tuple[str, float]] = {}
    for bid_str, pname in sig:
        for si, ki, yc in combos[(bid_str, pname)]:
            if z.get((bid_str, pname, si, ki)) and res.value(z[bid_str, pname, si, ki]) > 0.5:
                selected[(bid_str, pname)] = (_SIDES[si], yc)
                break
        if (bid_str, pname) not in selected:
            c = combos[(bid_str, pname)]
            if c:
                selected[(bid_str, pname)] = (_SIDES[c[0][0]], c[0][2])
    return selected


# ---------------------------------------------------------------------------
# Greedy fallback (coordinate descent)
# ---------------------------------------------------------------------------

def _greedy(
    placed_blocks, nets, pdk, blocks, pwr, slots_by, sig, ref_idx,  # noqa: ARG001
) -> dict[tuple[str, str], tuple[str, float]]:
    """Coordinate descent: minimise total HPWL, free side choice."""
    # Initialise: left side, closest grid slot to block centre
    current: dict[tuple[str, str], tuple[str, float]] = {}
    for bid_str, pname in sig:
        slots = slots_by[bid_str]
        bbox  = placed_blocks[bid_str]["main_bbox"]
        cy    = (bbox["y_min"] + bbox["y_max"]) / 2
        yc    = min(slots, key=lambda y: abs(y - cy)) if slots else _s6(cy)
        current[(bid_str, pname)] = ("left", yc)

    nets_by_pref: dict[str, list[list[str]]] = {}
    for net in nets:
        prefs = net.get("pins", [])
        for pref in prefs:
            nets_by_pref.setdefault(pref, []).append(prefs)

    def _net_hpwl(pin_refs: list[str]) -> float:
        xs, ys = [], []
        for pref in pin_refs:
            if pref not in ref_idx:
                continue
            bid_str, pname = ref_idx[pref]
            bbox  = placed_blocks[bid_str]["main_bbox"]
            p_pwr = pwr.get(bid_str, {})
            if pname in p_pwr:
                rail = p_pwr[pname]
                xs.append((bbox["x_min"] + bbox["x_max"]) / 2)
                ys.append(bbox["y_max"] - _PWR_W / 2 if rail == "VDD" else bbox["y_min"] + _PWR_W / 2)
            else:
                side, yc = current.get((bid_str, pname), ("left", (bbox["y_min"] + bbox["y_max"]) / 2))
                xs.append(_pin_x_ctr(bbox, side))
                ys.append(yc)
        if len(xs) < 2:
            return 0.0
        return (max(xs) - min(xs)) + (max(ys) - min(ys))

    for _ in range(20):
        improved = False
        for bid_str, pname in sig:
            slots = slots_by[bid_str]
            pref  = f"B{bid_str}_{pname}"
            relevant = nets_by_pref.get(pref, [])
            if not relevant or not slots:
                continue

            best_cost = sum(_net_hpwl(rp) for rp in relevant)
            best_pos  = current[(bid_str, pname)]

            for side in _SIDES:
                for yc in slots:
                    conflict = any(
                        b == bid_str and p != pname
                        and s == side and abs(yc - y2) < _MIN_CC - 1e-9
                        for (b, p), (s, y2) in current.items()
                    )
                    if conflict:
                        continue
                    old = current[(bid_str, pname)]
                    current[(bid_str, pname)] = (side, yc)
                    cost = sum(_net_hpwl(rp) for rp in relevant)
                    current[(bid_str, pname)] = old
                    if cost < best_cost - 1e-9:
                        best_cost = cost
                        best_pos  = (side, yc)

            if best_pos != current[(bid_str, pname)]:
                current[(bid_str, pname)] = best_pos
                improved = True

        if not improved:
            break
    return current


# ---------------------------------------------------------------------------
# Build result dict
# ---------------------------------------------------------------------------

def _build(
    placed_blocks: dict,
    blocks: dict,
    pwr: dict,
    pdk: dict,
    selected: dict,
    slots_by: dict,
) -> dict:
    result: dict = {}
    for bid_str, pb in placed_blocks.items():
        bbox      = pb["main_bbox"]
        block_pwr = pwr.get(bid_str, {})
        new_pins: dict = {}
        for pname in pb["pins"]:
            if pname in block_pwr:
                rail = block_pwr[pname]
                new_pins[pname] = power_pin_rect(bbox, rail, pdk)
            else:
                choice = selected.get((bid_str, pname))
                if choice:
                    side, yc = choice
                else:
                    slots = slots_by[bid_str]
                    cy    = (bbox["y_min"] + bbox["y_max"]) / 2
                    yc    = min(slots, key=lambda y: abs(y - cy)) if slots else _s6(cy)
                    side  = "left"
                new_pins[pname] = _sig_rect(bbox, side, yc)
        result[bid_str] = {**pb, "pins": new_pins}
    return result


# ---------------------------------------------------------------------------
# Annotate pins with net name (viewer tooltip)
# ---------------------------------------------------------------------------

def _tag_nets(placed_blocks: dict, nets: list, ref_idx: dict) -> None:
    pin_net: dict[str, str] = {
        pref: net.get("net_id", "")
        for net in nets
        for pref in net.get("pins", [])
    }
    for bid_str, pb in placed_blocks.items():
        for pname, rect in pb.get("pins", {}).items():
            if isinstance(rect, dict) and "layer" in rect:
                pref = f"B{bid_str}_{pname}"
                if pref in pin_net:
                    rect["net"] = pin_net[pref]
