"""
In-block routing of 012 structures (lib/structure_placer variants), after Lin et al., "A
Matching-based Placement and Routing System for Analog Design", 2007, Sec. IV-B: channel
routing between the device rows, decisions in knowledge/notes/2026-11-08_block-router-*.md.

MOS structures (cc, mirror, single):
- channel c lies below row c (rows + 1 channels, c0 / cR between the outer rows and the ring);
  gate pins exit only into the channel the gates face; S/D pins into either (cc / DP: only the
  outer side, the middle channel carries only the inputs); chosen per row and net: smallest
  routed block area, then shortest stubs;
- every routed S/D strip: full-length M2 strap with a via1 array; facing strips of neighbouring
  copies on one net are bridged in met1 under one M2 plate and leave from the gap centre; the
  strap / plate continues straight into the channel to the net's M3 trunk (one track per net
  per channel, order by order_tracks: vertical constraints, matched pairs on neighbouring tracks);
  a stub lands on its trunk with one via2, but stubs of one trunk too close for their own landings
  (m2.2 / via2.2, e.g. the same net from the rows below and above) share one met2 bar with a row of
  via2 cuts, the bar lengthened into free met2 for up to one cut per stub (OPEN-001);
- gates: met1 strap over the copy's pads; a row whose copies share one gate net (not cc) gets an
  M3 trunk on the pad row (via stack per copy, no channel track); otherwise one stub per copy
  from the middle pad, or from the gap to a neighbouring copy (row under a channel both rows'
  gates face, so the two rows' gate stubs never stack);
- diode copies: drain strips joined to the gate strap in met1;
- rail (= ring net): dummies tie to the ring in met1; a rail S/D strip facing the ring may drop
  onto it in met1 (that channel then takes no M3 trunk) or join an M3 trunk that drops onto the
  ring band through a via stack;
- nets with several trunks: one vertical M2 track in a side channel (cc: inputs left, the rest
  right; otherwise left);
- access (routing["access"], user 2026-11-09): every trunk end of an external net on the left /
  right edge (cc: inputs left, outputs and tail right, nothing else); a trunk in an outer channel
  also anywhere along it from the top / bottom edge (M2 straight through the ring), a side-channel
  track at its x; among equal areas the plan with external nets in outer channels wins;
- block pins: by default each external net's first trunk on its edge(s) (met3 to the block edge) and
  every outer-channel trunk as a whole (user 2026-11-10: the outer router drops onto it, no M2 drawn
  through the ring here); apply_access keeps only the pins chosen after placement and cuts unused
  trunk ends;
- blockages (routing["blockages"], user 2026-11-10): one box over all slots (devices, dummies, inner
  channels) on the metN.blockage layers (non-mask, BLOCKAGE_METALS), made after the in-block routing,
  for the outer router only;
  power pins (routing["power_pins"]): the guard ring band, tied to the rail, on all four sides;
- each block is also routed with every device rotated 180 deg (not cc); the smaller routed
  footprint wins. Rows, ring and block grow to hold the channels (structure_placer.ring_wrap).
Resistor chains: met1 jumpers between neighbouring end pads (the series starts at segment 0's
top pad), block pins = met2 on the free end pads. Matched resistors (not a chain): no jumpers,
block pins on both end pads of each resistor.
Every wire / via centreline is on the grid and every half width a grid multiple, so all
edges are on grid even where a pin centre is not; spacing uses the bigger via landing.
"""
from __future__ import annotations

import copy
import itertools
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from log_setup import get_logger
import pcell
import structure_placer as sp

# =============================================================================
# CONSTANTS
# =============================================================================
DEBUG = False

EXHAUSTIVE_TRACKS = 7       # nets per channel ordered exhaustively up to this, greedy above
MAX_SIDE_COMBOS = 20000     # S/D side choices searched exhaustively up to this, else first option
BLOCKAGE_METALS = ("met1", "met2", "met3")  # outer router kept off the devices on these (add "met4" to block it too)
_ROUND = 6
_EPS = 1e-9
_GRID_TOL = 1e-6            # in grid steps
_POINT_TOL = 1e-5           # µm: a point shifted into a well part and back (rounded to _ROUND) is still that point

# =============================================================================
# LOGGING
# =============================================================================
logger = get_logger(__name__, DEBUG)

# =============================================================================
# ALGORITHM
# =============================================================================

# --- channel and track rules -----------------------------------------------------

def exit_channels(row: int, orient: str, terminal: str) -> list:
    """Channels a pin of a device in `row` may exit into (gate_con_pos top: R0 gates face up)."""
    if terminal == "gate":
        return [row + 1] if orient == "R0" else [row]
    return [row, row + 1]


def _order(stubs: list, min_dx: float, matched=()) -> tuple | None:
    """({net: track}, stub cost) or None; cost = tracks crossed by all stubs."""
    nets = sorted({n for _, n, _ in stubs})
    below = [(x, n) for x, n, s in stubs if s == "below"]
    above = [(x, n) for x, n, s in stubs if s == "above"]
    before = {(a, b) for xa, a in below for xb, b in above if a != b and abs(xa - xb) < min_dx - _EPS}
    t_max = len(nets) - 1
    n_below = {n: sum(1 for _, m in below if m == n) for n in nets}
    n_above = {n: sum(1 for _, m in above if m == n) for n in nets}

    def cost(tr):
        return sum(n_below[n] * tr[n] + n_above[n] * (t_max - tr[n]) for n in nets)

    if len(nets) <= EXHAUSTIVE_TRACKS:
        legal = [tr for tr in ({n: i for i, n in enumerate(p)} for p in itertools.permutations(nets))
                 if all(tr[a] < tr[b] for a, b in before)]
        if not legal:
            return None
        pairs = [(a, b) for a, b in matched if a in n_below and b in n_below]
        pool = [tr for tr in legal if all(abs(tr[a] - tr[b]) == 1 for a, b in pairs)] or legal
        best = min(pool, key=cost)
        return best, cost(best)
    succ = {n: {b for a, b in before if a == n} for n in nets}
    indeg = {n: sum(1 for _, b in before if b == n) for n in nets}
    ready, order = [n for n in nets if indeg[n] == 0], []
    while ready:
        n = max(ready, key=lambda m: (n_below[m] - n_above[m], m))
        ready.remove(n)
        order.append(n)
        for m in succ[n]:
            indeg[m] -= 1
            if indeg[m] == 0:
                ready.append(m)
    if len(order) < len(nets):
        return None
    tr = {n: i for i, n in enumerate(order)}
    return tr, cost(tr)


def order_tracks(stubs: list, min_dx: float, matched=()) -> dict | None:
    """One track per net (0 = lowest). stubs: (x, net, "below" | "above") = stub from the row
    under / over the channel; a below and an above stub of different nets closer than min_dx
    force the below net lower. Matched pairs on neighbouring tracks when any legal order
    allows it, then fewest crossed tracks. None when the constraints have a cycle."""
    res = _order(stubs, min_dx, matched)
    return res[0] if res else None


def chain_jumpers(pads: list) -> tuple:
    """pads: [(bottom, top)] per segment in series order. The series enters segment 0 at its
    top pad, so jumpers alternate bottom, top, ...; each fills the gap between the two pads
    at their common height. Returns (jumpers, (first free pad, last free pad))."""
    jumpers = []
    for i in range(len(pads) - 1):
        side = 0 if i % 2 == 0 else 1
        a, b = sorted((pads[i][side], pads[i + 1][side]), key=lambda r: r[0])
        jumpers.append(_r(a[2], max(a[1], b[1]), b[0], min(a[3], b[3])))
    last = pads[-1][0] if len(pads) % 2 else pads[-1][1]
    return jumpers, (pads[0][1], last)


# --- geometry helpers --------------------------------------------------------------

def _r(*v) -> tuple:
    return tuple(round(x, _ROUND) for x in v)


def _box(cx: float, cy: float, w: float, h: float) -> tuple:
    return _r(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)


def _ceil_grid(v: float, grid: float) -> float:
    return round(math.ceil(v / grid - _GRID_TOL) * grid, _ROUND)


def _floor_grid(v: float, grid: float) -> float:
    return round(math.floor(v / grid + _GRID_TOL) * grid, _ROUND)


def _rules(pdk: dict) -> dict:
    """Wire and via sizes from pdk["routing"]: wires as wide as the via landings, every
    size rounded up to two grid steps (half widths on grid); spacing from the bigger landing."""
    r, g2 = pdk["routing"], 2 * pdk["grid"]
    lay, v1, v2 = r["layers"], r["vias"]["via1"], r["vias"]["via2"]
    up = lambda v: _ceil_grid(v, g2)

    def landing(v, side):           # (short side, long side)
        return up(v["cut"] + 2 * v[side][0]), up(v["cut"] + 2 * v[side][1])

    v1m1, v1m2, v2m2, v2m3 = landing(v1, "enc_below"), landing(v1, "enc_above"), \
        landing(v2, "enc_below"), landing(v2, "enc_above")
    stub_w = up(max(v1m2[0], v2m2[0], lay["met2"]["width"]))
    trunk_w = up(max(v2m3[0], lay["met3"]["width"]))
    side_w = max(stub_w, v2m3[0])           # side track: its via2 M3 landing is the bigger one
    cut2, pitch2 = up(v2["cut"]), round(stub_w + lay["met2"]["space"], _ROUND)
    # via2 cut to cut (sky130 via2.2); a PDK without it: one cut per met2 pitch
    v2_space = v2.get("space", round(pitch2 - cut2, _ROUND))
    return {"grid": pdk["grid"], "cut1": up(v1["cut"]), "cut2": cut2,
            "v1m1": v1m1, "v1m2": v1m2, "v2m2": v2m2, "v2m3": v2m3,
            "stub_w": stub_w, "trunk_w": trunk_w, "side_w": side_w,
            "space1": lay["met1"]["space"], "space2": lay["met2"]["space"], "space3": lay["met3"]["space"],
            "pitch2": pitch2,
            "cut2_pitch": round(cut2 + v2_space, _ROUND),
            "enc2_x": round((v2m2[0] - cut2) / 2, _ROUND),   # met2 around a via2 cut along a merged bar
            # stubs from the rows below and above land on neighbouring tracks at one x: their via2 M2
            # landings need the M2 space too (gf180: 0.38 + M2.2a 0.28 > 0.28 + M3.2a 0.28)
            "pitch3": round(max(trunk_w + lay["met3"]["space"], v2m2[1] + lay["met2"]["space"]), _ROUND),
            # adjacent via1 landings abut along a strip, cuts at least the via1 space apart (gf180 V1.2a)
            "v1_pitch": max(v1m1[1], up(v1["cut"]) + v1.get("space", 0.0)),
            "track_need": max(v2m2[1], trunk_w),
            # gate via stack on the pad row: its M2 landing (long side along the row) vs an S/D stub
            "gate_keep": round(max(v1m2[1], v2m2[1]) / 2 + lay["met2"]["space"] + stub_w / 2, _ROUND)}


def _slot_geom(pdk: dict, v: dict, s: dict, by_id: dict, rail: str) -> dict:
    """Pins of one slot in the block frame: groups sorted along their order; S/D columns
    alternate the slot's left / right terminal from the left; dummies all on the rail."""
    dummy = s["block_id"] is None
    if dummy:
        model = v["dummies"]["model"]
        params = v["unit_pcell"] if s["full_size_dummy"] else v["dummies"]["pcell"]
    else:
        model, params = by_id[s["block_id"]]["model"], v["unit_pcell"]
    w, h = pcell.footprint(pdk, model, params)
    x0, y0 = pcell.origin(pdk, model, params)
    cx, cy = x0 + w / 2, y0 + h / 2
    sgn = 1 if s["orient"] == "R0" else -1

    def place(r):
        xs = sorted((s["x"] + sgn * (r[0] - cx), s["x"] + sgn * (r[2] - cx)))
        ys = sorted((s["y"] + sgn * (r[1] - cy), s["y"] + sgn * (r[3] - cy)))
        return _r(xs[0], ys[0], xs[1], ys[1])

    groups = {}
    for name in pcell.pin_groups(pdk, model, params):
        axis = 0 if pdk["devices"][model].get("pins", {}).get(name, {}).get("order", "x") == "x" else 1
        groups[name] = sorted((place(r) for r in pcell.pin_rects(pdk, model, params, name)), key=lambda r: r[axis])
    out = {"slot": s, "dummy": dummy, "groups": groups,
           "bbox": _r(s["x"] - s["w"] / 2, s["y"] - s["h"] / 2, s["x"] + s["w"] / 2, s["y"] + s["h"] / 2)}
    if "sd" in groups:
        t = None if dummy else by_id[s["block_id"]]["terminals"]
        # strips alternate S / D; with an even nf both outer strips are the same terminal (left == right)
        other = {"source": "drain", "drain": "source"}
        out["sd"] = [(r, rail if dummy else t[s["left"] if i % 2 == 0 else other[s["left"]]])
                     for i, r in enumerate(groups["sd"])]
        out["gate"] = groups["gate"]
        out["gate_net"] = rail if dummy else t["gate"]
    return out


def _rows(pdk: dict, v: dict, by_id: dict, rail: str) -> list:
    rows: dict = {}
    for s in v["slots"]:
        rows.setdefault(s["row"], []).append(_slot_geom(pdk, v, s, by_id, rail))
    return [sorted(rows[r], key=lambda g: g["slot"]["x"]) for r in sorted(rows)]


def _up(row: list) -> bool:
    return row[0]["slot"]["orient"] == "R0"


def _strip_x(c: tuple, grid: float) -> float:
    return pcell.snap((c[0] + c[2]) / 2, grid)


# --- MOS: gates and S/D units ----------------------------------------------------------

def _gate_modes(rows: list, kind: str) -> list:
    """"pad" (M3 trunk on the pad row) when every copy of the row has the same gate net and
    the structure is not a DP / latch (its gates belong in the middle channel), else "stub"."""
    return ["pad" if kind != "cc" and len({q["gate_net"] for q in row if not q["dummy"]}) == 1 else "stub"
            for row in rows]


def _gate_x(q: dict, grid: float) -> float:
    p = q["gate"][(len(q["gate"]) - 1) // 2]
    return pcell.snap((p[0] + p[2]) / 2, grid)


def _pad_band(row: list, trunk_w: float) -> tuple:
    """y range of the pad-row M3 trunk: inner edge on the pads' inner edge."""
    pads = [p for q in row for p in q["gate"]]
    if _up(row):
        y0 = min(p[1] for p in pads)
        return y0, round(y0 + trunk_w, _ROUND)
    y1 = max(p[3] for p in pads)
    return round(y1 - trunk_w, _ROUND), y1


def _gate_stubs(rows: list, modes: list, grid: float) -> list:
    """One gate stub per device copy of a "stub" row: middle pad, or (row under a channel both
    rows' gates face) the gap to a neighbouring device copy, each gap used once."""
    n = len(rows)
    gch = [exit_channels(r, row[0]["slot"]["orient"], "gate")[0] for r, row in enumerate(rows)]
    stubs = []
    for r, row in enumerate(rows):
        if modes[r] != "stub":
            continue
        c = gch[r]
        side = "below" if c == r + 1 else "above"
        shared = side == "below" and r + 1 < n and gch[r + 1] == c and modes[r + 1] == "stub"
        used = set()
        for i, g in enumerate(row):
            if g["dummy"]:
                continue
            gap = None
            if shared:
                for j in (i + 1, i - 1):
                    if 0 <= j < len(row) and not row[j]["dummy"] and frozenset((i, j)) not in used:
                        used.add(frozenset((i, j)))
                        gap = j
                        break
            if gap is None:
                x = _gate_x(g, grid)
            else:
                a, b = sorted((g, row[gap]), key=lambda q: q["slot"]["x"])
                x = pcell.snap((a["sd"][-1][0][2] + b["sd"][0][0][0]) / 2, grid)
            stubs.append({"row": r, "i": i, "x": x, "net": g["gate_net"], "ch": c, "side": side, "gap": gap})
    return stubs


def _sd_units(rows: list, grid: float) -> dict:
    """{(row, net): [{"x", "cols"}]} of the S/D strips that need a route (not dummies, not diode
    drains = the copy's gate net). Facing strips of neighbouring copies on one net form one
    unit at the gap centre."""
    cols: dict = {}
    for r, row in enumerate(rows):
        for i, q in enumerate(row):
            if q["dummy"]:
                continue
            for k, (_, net) in enumerate(q["sd"]):
                if net != q["gate_net"]:
                    cols.setdefault((r, net), []).append((i, k))
    units = {}
    for (r, net), cs in cols.items():
        todo, out = sorted(cs), []
        while todo:
            i, k = todo.pop(0)
            q = rows[r][i]
            if k == len(q["sd"]) - 1 and (i + 1, 0) in todo:
                todo.remove((i + 1, 0))
                a, b = q["sd"][k][0], rows[r][i + 1]["sd"][0][0]
                out.append({"x": pcell.snap((a[2] + b[0]) / 2, grid), "cols": [(i, k), (i + 1, 0)]})
            else:
                out.append({"x": _strip_x(q["sd"][k][0], grid), "cols": [(i, k)]})
        units[(r, net)] = out
    return units


# --- MOS: geometry of channels -----------------------------------------------------------

def _bounds(v: dict, rows: list, modes: list, ru: dict) -> list:
    """(lo, hi) of every channel's track region: between the row boxes (or row and ring
    opening), minus a pad-row trunk sticking into it plus met3 space."""
    o = v["guard_ring"]["opening"]
    rb = [(min(q["bbox"][1] for q in row), max(q["bbox"][3] for q in row)) for row in rows]
    b = [[o["y_min"], rb[0][0]]] + [[rb[c - 1][1], rb[c][0]] for c in range(1, len(rows))] + [[rb[-1][1], o["y_max"]]]
    for r, row in enumerate(rows):
        if modes[r] == "pad":
            y0, y1 = _pad_band(row, ru["trunk_w"])
            if _up(row):
                b[r + 1][0] = max(b[r + 1][0], round(y1 + ru["space3"], _ROUND))
            else:
                b[r][1] = min(b[r][1], round(y0 - ru["space3"], _ROUND))
    return [tuple(x) for x in b]


def _need(t: int, ru: dict) -> float:
    return 0.0 if t == 0 else (t - 1) * ru["pitch3"] + ru["track_need"]


def _side_off(v: dict, side: str, stack_side: str | None, ru: dict) -> float:
    """Distance from the opening edge to the first side track's left / right edge: clear of
    the rail via stack on the ring band on that side."""
    if side != stack_side:
        return 0.0
    protrude = max(ru["v1m2"][0], ru["v2m2"][0]) / 2 - v["guard_ring"]["grw"] / 2
    return round(max(0.0, protrude) + ru["space2"], _ROUND)


def _extras(v: dict, rows: list, bounds: list, tracks: list, sides: dict, stack_side, ru: dict) -> tuple:
    """Grid-rounded growth per channel and of the left / right side channels."""
    g, o = ru["grid"], v["guard_ring"]["opening"]
    ch = [_ceil_grid(max(0.0, _need(len(t), ru) - (hi - lo)), g) for (lo, hi), t in zip(bounds, tracks)]
    avail = {"left": min(q["bbox"][0] for row in rows for q in row) - o["x_min"],
             "right": o["x_max"] - max(q["bbox"][2] for row in rows for q in row)}
    grow = {}
    for side in ("left", "right"):
        n = len(sides[side])
        need = 0.0 if n == 0 else _side_off(v, side, stack_side, ru) + ru["side_w"] + (n - 1) * ru["pitch2"]
        grow[side] = _ceil_grid(max(0.0, need - avail[side]), g)
    return ch, grow


# --- MOS: plan -------------------------------------------------------------------------

def _plan_ctx(v: dict, rows: list, rail: str, matched: list, external: set, ru: dict) -> dict:
    """Everything a channel plan is chosen from; options[i] = exit choices (channel, "trunk" | "drop")
    of keys[i] = (row, S/D net)."""
    n, g = len(rows), ru["grid"]
    kind = v.get("kind")
    modes = _gate_modes(rows, kind)
    units = _sd_units(rows, g)
    keys = sorted(units)
    gch = [exit_channels(r, rows[r][0]["slot"]["orient"], "gate")[0] for r in range(n)]
    options = []
    for r, net in keys:
        opts = []
        for c in exit_channels(r, rows[r][0]["slot"]["orient"], "source"):
            if kind == "cc" and c == gch[r]:
                continue                                    # DP: only the inputs in the middle channel
            if net == rail and c != gch[r] and c in (0, n):
                opts.append((c, "drop"))
            opts.append((c, "trunk"))
        options.append(opts)
    return {"v": v, "rows": rows, "rail": rail, "matched": matched, "external": external, "ru": ru, "n": n,
            "kind": kind, "modes": modes, "gstubs": _gate_stubs(rows, modes, g), "units": units, "keys": keys,
            "gvias": {r: [_gate_x(q, g) for q in row if not q["dummy"]] for r, row in enumerate(rows) if modes[r] == "pad"},
            "gch": gch, "gate_nets": {q["gate_net"] for row in rows for q in row if not q["dummy"]},
            "options": options, "bounds": _bounds(v, rows, modes, ru)}


def _channel(ctx: dict, c: int, items: list) -> tuple | None:
    """(track order, crossed tracks) of channel c holding the gate stubs facing it and the S/D units of
    items = [(row, net)] routed into it as trunks; None when illegal."""
    ru, gch, gvias = ctx["ru"], ctx["gch"], ctx["gvias"]
    st = [(s["x"], s["net"], s["side"]) for s in ctx["gstubs"] if s["ch"] == c]
    for r, net in items:
        for u in ctx["units"][(r, net)]:
            if c == gch[r] and r in gvias and any(abs(u["x"] - x) < ru["gate_keep"] - _EPS for x in gvias[r]):
                return None
            st.append((u["x"], net, "below" if c == r + 1 else "above"))
    if any(a[2] == b[2] and a[1] != b[1] and abs(a[0] - b[0]) < ru["pitch2"] - _EPS
           for a, b in itertools.combinations(st, 2)):
        return None
    return _order(st, ru["pitch2"], ctx["matched"]) if st else ({}, 0)


def _evaluate(ctx: dict, choice: tuple) -> tuple | None:
    """(key, plan) of one full choice (one option per key), None when illegal; key = (area, external nets
    without an outer-channel trunk, crossed tracks)."""
    n, rows, rail, v, ru = ctx["n"], ctx["rows"], ctx["rail"], ctx["v"], ctx["ru"]
    items, drops = [[] for _ in range(n + 1)], set()
    for (r, net), (c, mode) in zip(ctx["keys"], choice):
        if mode == "drop":
            drops.add(c)
        else:
            items[c].append((r, net))
    if any(items[c] or any(s["ch"] == c for s in ctx["gstubs"]) for c in drops):
        return None
    orders, stub_cost = [], 0
    for c in range(n + 1):
        res = _channel(ctx, c, items[c])
        if res is None:
            return None
        orders.append(res[0])
        stub_cost += res[1]
    trunks: dict = {}
    for c, tr in enumerate(orders):
        for net in tr:
            trunks.setdefault(net, []).append(("c", c))
    for r in ctx["gvias"]:
        trunks.setdefault(next(q["gate_net"] for q in rows[r] if not q["dummy"]), []).append(("p", r))
    sides = {"left": [], "right": []}
    for net in sorted(trunks):
        if net != rail and len(trunks[net]) > 1:
            sides["left" if ctx["kind"] != "cc" or net in ctx["gate_nets"] else "right"].append(net)
    stack_side = None
    if rail in trunks:
        stack_side = "right" if not sides["right"] else ("left" if not sides["left"] else "right")
    ch, grow = _extras(v, rows, ctx["bounds"], orders, sides, stack_side, ru)
    area = (v["width_um"] + grow["left"] + grow["right"]) * (v["height_um"] + sum(ch))
    inner = sum(1 for net in ctx["external"] if any(t[0] == "c" for t in trunks.get(net, []))
                and not any(net in orders[c] for c in (0, n)))
    return (round(area, _ROUND), inner, stub_cost), \
        {"choice": dict(zip(ctx["keys"], choice)), "tracks": orders, "trunks": trunks, "sides": sides,
         "stack_side": stack_side, "extra_ch": ch, "grow": grow, "modes": ctx["modes"], "gate_nets": ctx["gate_nets"]}


def _dp_choice(ctx: dict) -> tuple | None:
    """Choice with the smallest total channel growth (then crossed tracks), exact: channel c only holds
    nets of rows c-1 and c, so a DP over rows with state = one row's options (Viterbi) finds it.
    Side channels and the outer-channel tie-break are global and scored afterwards by _evaluate.
    Knowledge: notes/2026-11-10_block-router-channel-dp.md."""
    n, ru, keys, options = ctx["n"], ctx["ru"], ctx["keys"], ctx["options"]
    idx = [[i for i, (r, _) in enumerate(keys) if r == row] for row in range(n)]
    states = [list(itertools.product(*(options[i] for i in idx[r]))) for r in range(n)]
    gated = {s["ch"] for s in ctx["gstubs"]}
    memo: dict = {}

    def cost(c, below, above):          # below / above: state of row c-1 / row c (None outside the block)
        if (c, below, above) not in memo:
            items, drop = [], False
            for r, st in ((c - 1, below), (c, above)):
                for i, o in zip(idx[r] if st is not None else (), st or ()):
                    if o[0] == c:
                        drop |= o[1] == "drop"
                        if o[1] == "trunk":
                            items.append((r, keys[i][1]))
            res = None if drop and (items or c in gated) else _channel(ctx, c, items)
            lo, hi = ctx["bounds"][c]
            memo[(c, below, above)] = None if res is None else \
                (_ceil_grid(max(0.0, _need(len(res[0]), ru) - (hi - lo)), ru["grid"]), res[1])
        return memo[(c, below, above)]

    best = {}                           # state of the current row -> ((growth, crossings), path of states)
    for s in states[0]:
        if (cc := cost(0, None, s)) is not None:
            best[s] = (cc, [s])
    for r in range(1, n):
        nxt = {}
        for s in states[r]:
            for p, (acc, path) in best.items():
                cc = cost(r, p, s)
                if cc is None:
                    continue
                tot = (acc[0] + cc[0], acc[1] + cc[1])
                if s not in nxt or tot < nxt[s][0]:
                    nxt[s] = (tot, path + [s])
        best = nxt
    ends = [((acc[0] + cc[0], acc[1] + cc[1]), path) for s, (acc, path) in best.items()
            if (cc := cost(n, s, None)) is not None]
    if not ends:
        return None
    path = min(ends, key=lambda e: e[0])[1]
    choice = [None] * len(keys)
    for r, st in enumerate(path):
        for i, o in zip(idx[r], st):
            choice[i] = o
    return tuple(choice)


def _plan(v: dict, rows: list, rail: str, matched: list, external: set, ru: dict) -> dict | None:
    """Exit channel (and rail drop or trunk) per (row, S/D net) and track order per channel:
    smallest routed block area, then fewest external nets without an outer-channel trunk (those
    can be entered from the top / bottom edge), then fewest crossed tracks. Every combination up
    to MAX_SIDE_COMBOS, above that the exact-area DP (_dp_choice)."""
    ctx = _plan_ctx(v, rows, rail, matched, external, ru)
    if math.prod(len(o) for o in ctx["options"]) > MAX_SIDE_COMBOS:
        choice = _dp_choice(ctx)
        res = _evaluate(ctx, choice) if choice else None
        return res[1] if res else None
    best = None
    for choice in itertools.product(*ctx["options"]):
        res = _evaluate(ctx, choice)
        if res and (best is None or res[0] < best[0]):
            best = res
    return best[1] if best else None


# --- MOS: relayout and realize -----------------------------------------------------

def _relayout(pdk: dict, v: dict, model: str, plan: dict) -> dict:
    """Variant with the channels and side channels grown and the ring re-wrapped."""
    out = copy.deepcopy(v)
    ring, clr = v["guard_ring"], pdk["devices"][model]["clearance"]
    orients = v["orient"]
    cb = clr["bottom"] if orients[0] == "R0" else clr["top"]
    ct = clr["top"] if orients[-1] == "R0" else clr["bottom"]
    dl, dr = plan["grow"]["left"], plan["grow"]["right"]
    cw = ring["in_w"] - clr["left"] - clr["right"] + dl + dr
    chh = ring["in_l"] - cb - ct + sum(plan["extra_ch"])
    W, H, ox, oy, new_ring = sp.ring_wrap(pdk, model, cw, chh, orients[0], orients[-1])
    old_x0, old_y0 = ring["opening"]["x_min"] + clr["left"], ring["opening"]["y_min"] + cb
    below = list(itertools.accumulate(plan["extra_ch"][:-1]))
    for s in out["slots"]:
        s["x"] = round(s["x"] - old_x0 + ox + dl, _ROUND)
        s["y"] = round(s["y"] - old_y0 + oy + below[s["row"]], _ROUND)
    out.update(width_um=W, height_um=H, guard_ring=new_ring)
    return out


def _realize(v: dict, rows: list, plan: dict, rail: str, external: set, ru: dict) -> dict:
    o, grw = v["guard_ring"]["opening"], v["guard_ring"]["grw"]
    g = ru["grid"]
    n, modes = len(rows), plan["modes"]
    shapes = []

    def add(net, layer, rect):
        shapes.append({"net": net, "layer": layer, "rect": list(_r(*rect))})

    def via1(net, x, y, along_x=False):
        w, h = ru["v1m1"] if not along_x else ru["v1m1"][::-1]
        add(net, "via1", _box(x, y, ru["cut1"], ru["cut1"]))
        add(net, "met1", _box(x, y, w, h))
        # own met2 landing: a strap ending at a short strip does not enclose the cut enough (m2.5)
        w, h = ru["v1m2"] if not along_x else ru["v1m2"][::-1]
        add(net, "met2", _box(x, y, w, h))

    def via2(net, x, y, along_x=False):
        w, h = ru["v2m2"] if not along_x else ru["v2m2"][::-1]
        add(net, "via2", _box(x, y, ru["cut2"], ru["cut2"]))
        add(net, "met2", _box(x, y, w, h))
        add(net, "met3", _box(x, y, *ru["v2m3"][::-1]))     # long side along the horizontal trunk

    # trunk y: channel tracks centred in their region, pad-row trunks on the pad row
    track_y = {}
    for c, ((lo, hi), tr) in enumerate(zip(_bounds(v, rows, modes, ru), plan["tracks"])):
        base = lo + _floor_grid((hi - lo - _need(len(tr), ru)) / 2, g) + ru["track_need"] / 2
        for net, i in tr.items():
            track_y[("c", c, net)] = round(base + i * ru["pitch3"], _ROUND)
    for r, row in enumerate(rows):
        if modes[r] == "pad":
            y0, y1 = _pad_band(row, ru["trunk_w"])
            net = next(q["gate_net"] for q in row if not q["dummy"])
            track_y[("p", r, net)] = round((y0 + y1) / 2, _ROUND)
    trunk_x: dict = {k: [] for k in track_y}

    stubs = []                          # drawn by the landing pass below, after every other met2 shape

    def to_track(net, x, y_from, c, up, x0=None, x1=None):
        half = ru["stub_w"] / 2
        stubs.append({"net": net, "x": x, "x0": x - half if x0 is None else x0, "x1": x + half if x1 is None else x1,
                      "y": y_from, "key": ("c", c, net), "up": up})
        trunk_x[("c", c, net)].append(x)

    # gates
    gstubs = {(st["row"], st["i"]): st for st in _gate_stubs(rows, modes, g)}
    for r, row in enumerate(rows):
        up = _up(row)
        for i, q in enumerate(row):
            pads = q["gate"]
            py0, py1 = pads[0][1], pads[-1][3]
            xs = [p[0] for p in pads] + [p[2] for p in pads]
            if q["dummy"]:                              # whole dummy in met1 to the ring
                cols = [c for c, _ in q["sd"]]
                xs += [c[0] for c in cols] + [c[2] for c in cols]
                xs.append(o["x_min"] - grw / 2 if i == 0 else o["x_max"] + grw / 2)
                for c in cols:
                    add(rail, "met1", (c[0], c[1], c[2], py1) if up else (c[0], py0, c[2], c[3]))
                add(rail, "met1", (min(xs), py0, max(xs), py1))
                continue
            net = q["gate_net"]
            for c, sd_net in q["sd"]:
                if sd_net == net:                       # diode: drain strip up to the strap
                    xs += [c[0], c[2]]
                    add(net, "met1", (c[0], c[1], c[2], py1) if up else (c[0], py0, c[2], c[3]))
            if modes[r] == "pad":                       # via stack into the pad-row trunk
                x, y = _gate_x(q, g), track_y[("p", r, net)]
                via1(net, x, y, along_x=True)
                add(net, "met2", _box(x, y, max(ru["v1m2"][1], ru["v2m2"][1]), max(ru["v1m2"][0], ru["v2m2"][0])))
                add(net, "via2", _box(x, y, ru["cut2"], ru["cut2"]))
                add(net, "met3", _box(x, y, *ru["v2m3"][::-1]))
                trunk_x[("p", r, net)].append(x)
                add(net, "met1", (min(xs), py0, max(xs), py1))
                continue
            st = gstubs[(r, i)]
            vy = py0 + ru["v1m1"][1] / 2 if up else py1 - ru["v1m1"][1] / 2
            if st["gap"] is not None:
                xs += [st["x"] - ru["v1m1"][0] / 2, st["x"] + ru["v1m1"][0] / 2]
            add(net, "met1", (min(xs), py0, max(xs), py1))
            via1(net, st["x"], vy)
            to_track(net, st["x"], vy - ru["v1m2"][1] / 2 if up else vy + ru["v1m2"][1] / 2, st["ch"], up)

    # S/D: full-length straps with via1 arrays, bridges, stubs into the channel or drops onto the ring
    def v1_ys(c):
        h, p = c[3] - c[1], ru["v1_pitch"]
        k = max(1, int(math.floor((h - p) / p + _GRID_TOL)) + 1)
        y = c[1] + _floor_grid((h - k * p) / 2, g) + p / 2
        return [round(y + j * p, _ROUND) for j in range(k)]

    def strap(net, c, y0=None, y1=None):
        x = _strip_x(c, g)
        add(net, "met2", (x - ru["stub_w"] / 2, c[1] if y0 is None else y0, x + ru["stub_w"] / 2, c[3] if y1 is None else y1))
        for y in v1_ys(c):
            via1(net, x, y)

    units = _sd_units(rows, g)
    hl, half = ru["v1m2"][1] / 2, ru["stub_w"] / 2
    for (r, net), (c, mode) in plan["choice"].items():
        up = c == r + 1
        for u in units[(r, net)]:
            strips = [rows[r][i]["sd"][k][0] for i, k in u["cols"]]
            if mode == "drop":
                band = o["y_max"] + grw / 2 if up else o["y_min"] - grw / 2
                for s in strips:
                    strap(net, s)
                    add(net, "met1", (s[0], s[1], s[2], band) if up else (s[0], band, s[2], s[3]))
                continue
            end = max(s[3] for s in strips) if up else min(s[1] for s in strips)
            # outer edge of the last via1 landing: a stub starting at the strip end would sit 0.07 past it (m2.2)
            edge = max(v1_ys(s)[-1] for s in strips) + hl if up else min(v1_ys(s)[0] for s in strips) - hl
            if len(strips) == 1:                        # stub = the strap continued, from the landing on
                strap(net, strips[0])
                # a strip shorter than its via1 landing: the narrower landing pokes past the strap end, so a
                # stub from the landing edge leaves two 0.01 notches beside it (m2.2); start at the strap
                to_track(net, u["x"], round(min(edge, end) if up else max(edge, end), _ROUND), c, up)
                continue
            a, b = strips                               # bridge + plate over the gap
            lo_x, hi_x = _strip_x(a, g) - half, _strip_x(b, g) + half
            # stub filling the gap between the two straps when a stub_w stub would leave slivers
            # narrower than met2 space next to them (OPEN-001: 0.005 at the strap corners)
            x0, x1 = round(_strip_x(a, g) + half, _ROUND), round(_strip_x(b, g) - half, _ROUND)
            if not ru["stub_w"] < x1 - x0 < ru["stub_w"] + 2 * ru["space2"] - _EPS:
                x0, x1 = u["x"] - half, u["x"] + half
            # a stub beside a via1 landing starts met2 space past it; straps and plate grow to meet it, but
            # only while that growth keeps met2 space to the channel's track landings and to the met2 drawn so
            # far (gate via stacks); otherwise the stub starts at the strip end as before (merged polygon is
            # DRC clean, only a pairwise check sees the 0.07 corner)
            y_from = max(end, edge) if up else min(end, edge)   # strips shorter than their landings: cover them
            lands = [(_strip_x(s, g) - ru["v1m2"][0] / 2, _strip_x(s, g) + ru["v1m2"][0] / 2) for s in strips]
            if any(max(l0 - x1, x0 - l1) < ru["space2"] - _EPS for l0, l1 in lands):
                y_ext = max(end, _ceil_grid(edge + ru["space2"], g)) if up else min(end, _floor_grid(edge - ru["space2"], g))
                tys = [track_y[("c", c, n)] for n in plan["tracks"][c]]
                hv = ru["v2m2"][1] / 2
                ext = (lo_x, end, hi_x, y_ext) if up else (lo_x, y_ext, hi_x, end)
                fits = (y_ext + ru["space2"] <= min(tys) - hv + _EPS) if up else (y_ext - ru["space2"] >= max(tys) + hv - _EPS)
                if fits and _clear(shapes, net, ext, ru):
                    y_from = y_ext
            for s in strips:
                strap(net, s, *((None, max(s[3], y_from)) if up else (min(s[1], y_from), None)))
            py0, py1 = max(a[1], b[1]), min(a[3], b[3])
            add(net, "met2", (lo_x, py0, hi_x, max(py1, y_from)) if up else (lo_x, min(py0, y_from), hi_x, py1))
            h1 = ru["v1m1"][1]
            add(net, "met1", (a[0], end - h1, b[2], end) if up else (a[0], end, b[2], end + h1))
            to_track(net, u["x"], y_from, c, up, x0, x1)

    # side channels: one M2 track per net with several trunks
    for side in ("left", "right"):
        off = _side_off(v, side, plan["stack_side"], ru)
        for j, net in enumerate(plan["sides"][side]):
            d = off + ru["side_w"] / 2 + j * ru["pitch2"]
            x = round(o["x_min"] + d if side == "left" else o["x_max"] - d, _ROUND)
            keys = [k for k in track_y if k[2] == net]
            ys = [track_y[k] for k in keys]
            add(net, "met2", (x - ru["stub_w"] / 2, min(ys) - ru["v2m2"][1] / 2, x + ru["stub_w"] / 2,
                              max(ys) + ru["v2m2"][1] / 2))
            for k in keys:
                via2(net, x, track_y[k])
                trunk_x[k].append(x)

    # rail trunks onto the ring band
    if plan["stack_side"]:
        band_x = round(o["x_max"] + grw / 2 if plan["stack_side"] == "right" else o["x_min"] - grw / 2, _ROUND)
        for k in track_y:
            if k[2] == rail:
                y, w, hh = track_y[k], ru["v1m1"][0], ru["v1m1"][1] / 2
                via2(rail, band_x, y)
                via1(rail, band_x, y)
                # the met1 landing overhangs the band: near the band's corner it runs into it (m1.2 notch)
                if y - hh - o["y_min"] < ru["space1"] - _EPS:
                    add(rail, "met1", (band_x - w / 2, o["y_min"] - grw, band_x + w / 2, y))
                if o["y_max"] - y - hh < ru["space1"] - _EPS:
                    add(rail, "met1", (band_x - w / 2, y, band_x + w / 2, o["y_max"] + grw))
                trunk_x[k].append(band_x)

    # stubs onto their trunks: alone with one via2; stubs of one trunk too close for their own landings
    # (m2.2 / via2.2, OPEN-001) share one met2 bar with a row of via2 cuts, the bar lengthened into free
    # met2 for up to one cut per stub
    h = ru["v2m2"][1]
    # every stub's met2 to its track: a bar lengthened now must keep space to stubs drawn later too
    pending = [{"layer": "met2", "net": s["net"], "rect": (s["x0"], min(s["y"], track_y[s["key"]] - h / 2),
                                                           s["x1"], max(s["y"], track_y[s["key"]] + h / 2))}
               for s in stubs]
    for grp in _stub_groups(stubs, ru):
        net, k = grp[0]["net"], grp[0]["key"]
        ty = track_y[k]
        if len(grp) == 1:
            s = grp[0]
            lo, hi = (s["y"], ty + h / 2) if s["up"] else (ty - h / 2, s["y"])
            add(net, "met2", (s["x0"], lo, s["x1"], hi))
            via2(net, s["x"], ty)
            continue
        for s in grp:                                   # to the bar's near edge: the stubs touch only via the bar
            y0, y1 = (s["y"], ty - h / 2) if s["up"] else (ty + h / 2, s["y"])
            if y1 > y0 + _EPS:
                add(net, "met2", (s["x0"], y0, s["x1"], y1))
        lo, hi = _bar(shapes + pending, net, min(s["x0"] for s in grp), max(s["x1"] for s in grp), ty, len(grp), o, ru)
        add(net, "met2", (lo, ty - h / 2, hi, ty + h / 2))
        xs = _cut_xs(lo, hi, ru)
        for x in xs:
            add(net, "via2", _box(x, ty, ru["cut2"], ru["cut2"]))
        add(net, "met3", (xs[0] - ru["v2m3"][1] / 2, ty - ru["v2m3"][0] / 2, xs[-1] + ru["v2m3"][1] / 2, ty + ru["v2m3"][0] / 2))
        trunk_x[k] += xs

    trunks = [{"net": k[2], "key": [k[0], k[1]], "y": track_y[k], "x0": min(xs), "x1": max(xs)}
              for k, xs in trunk_x.items() if xs]
    routing = {"shapes": shapes, "pins": [], "trunks": trunks,
               "access": _access(v, trunks, plan, shapes, n, external, ru),
               # wire sizes apply_access needs to place pins after placement (no pdk there)
               "rules": {k: ru[k] for k in ("grid", "trunk_w", "stub_w", "side_w", "cut2", "v2m2", "v2m3")}}
    default = []
    for net in sorted(external):        # first trunk, on the edge(s) the block's rule allows; every outer trunk
        ends = [a for a in routing["access"] if a["net"] == net and a["side"] in ("left", "right")]
        default += [{"net": net, "side": a["side"], "point": a["seg"][:2]} for a in ends if a["trunk"] == ends[0]["trunk"]]
        outer = {}
        for a in routing["access"]:
            if a["net"] == net and a["side"] in ("top", "bottom") and "trunk" in a:
                outer.setdefault(tuple(a["trunk"]), {"net": net, "side": a["side"], "point": a["seg"][:2]})
        default += list(outer.values())
    _connect(v, routing, default, ru)
    return routing


def _stub_groups(stubs: list, ru: dict) -> list:
    """Stubs of one trunk, left to right, grouped where a stub's met2 is closer than met2 space to the
    previous one or its cut closer than a via2 pitch: their own landings would break m2.2 / via2.2."""
    by_key: dict = {}
    for s in stubs:
        by_key.setdefault(s["key"], []).append(s)
    out = []
    for k in sorted(by_key, key=lambda k: (k[1], k[2])):
        grp: list = []
        for s in sorted(by_key[k], key=lambda s: (s["x"], s["x0"])):
            if grp and s["x0"] - max(t["x1"] for t in grp) >= ru["space2"] - _EPS \
                    and s["x"] - grp[-1]["x"] >= ru["cut2_pitch"] - _EPS:
                out.append(grp)
                grp = []
            grp.append(s)
        out.append(grp)
    return out


def _n_cuts(length: float, ru: dict) -> int:
    """via2 cuts at cut2_pitch that fit a met2 bar of this length with enc2_x at both ends (at least one)."""
    p = ru["cut2_pitch"]
    return max(1, int(math.floor((length - 2 * ru["enc2_x"] + p - ru["cut2"]) / p + _GRID_TOL)))


def _cut_xs(lo: float, hi: float, ru: dict) -> list:
    """Centres of the via2 cuts on the bar lo..hi, centred on it, on grid."""
    n, p, c = _n_cuts(hi - lo, ru), ru["cut2_pitch"], ru["cut2"]
    x = lo + _floor_grid((hi - lo - (n - 1) * p - c) / 2, ru["grid"]) + c / 2
    return [round(x + i * p, _ROUND) for i in range(n)]


def _bar(shapes: list, net: str, lo: float, hi: float, ty: float, want: int, opening: dict, ru: dict) -> tuple:
    """x range of a merged landing bar: lo..hi, lengthened right, left or both ways when that fits more
    via2 cuts (up to want) and the added met2 keeps met2 space to every other net and stays in the
    ring opening. Only the added pieces are checked: lo..hi spans this net's own stubs, and _channel keeps
    other nets' stubs on the same side a met2 pitch away while order_tracks puts close opposite-side ones
    on other tracks, so no other net's met2 reaches between the stubs at the track."""
    g, h, p = ru["grid"], ru["v2m2"][1], ru["cut2_pitch"]
    have = _n_cuts(hi - lo, ru)
    for t in range(want, have, -1):
        need = _ceil_grid(t * p - (p - ru["cut2"]) + 2 * ru["enc2_x"] - (hi - lo), g)
        half = _floor_grid(need / 2, g)
        for a, b in ((lo, hi + need), (lo - need, hi), (lo - half, hi + need - half)):
            a, b = round(a, _ROUND), round(b, _ROUND)
            if a < opening["x_min"] - _EPS or b > opening["x_max"] + _EPS:
                continue
            added = [r for r in ((a, ty - h / 2, lo, ty + h / 2), (hi, ty - h / 2, b, ty + h / 2)) if r[2] - r[0] > _EPS]
            if all(_clear(shapes, net, r, ru) for r in added):
                return a, b
    return lo, hi


def _clear(shapes: list, net: str, rect: tuple, ru: dict) -> bool:
    """True when rect keeps met2 space to every other net's met2 (box test)."""
    s = ru["space2"]
    return not any(sh["layer"] == "met2" and sh["net"] != net
                   and r[0] < rect[2] + s - _EPS and r[2] > rect[0] - s + _EPS
                   and r[1] < rect[3] + s - _EPS and r[3] > rect[1] - s + _EPS
                   for sh in shapes for r in [sh["rect"]])


def _free(shapes: list, net: str, lo: float, hi: float, y0: float, y1: float, w: float, ru: dict) -> list:
    """Grid intervals of x in [lo, hi] where a vertical met2 wire of width w spanning y0..y1 keeps
    met2 space to every other net's met2."""
    s, g = ru["space2"], ru["grid"]
    blocked = sorted((r[0] - s - w / 2, r[2] + s + w / 2) for sh in shapes
                     if sh["layer"] == "met2" and sh["net"] != net
                     for r in [sh["rect"]] if r[1] < y1 + s - _EPS and r[3] > y0 - s + _EPS)
    out, x = [], lo
    for b0, b1 in blocked:
        if b1 <= x + _EPS:
            continue
        if b0 > x + _EPS:
            out.append((x, min(hi, b0)))
        x = max(x, b1)
        if x > hi:
            break
    if x <= hi + _EPS:
        out.append((x, hi))
    snapped = [(round(_ceil_grid(a, g), _ROUND), round(_floor_grid(b, g), _ROUND)) for a, b in out]
    return [(a, b) for a, b in snapped if a <= b + _EPS]


def _access(v: dict, trunks: list, plan: dict, shapes: list, n: int, external: set, ru: dict) -> list:
    """Every place an external net may enter the block ([USER 2026-11-09]): each trunk's ends on the
    left / right edge (cc: inputs left, the rest right, nothing else); a trunk in an outer channel
    also anywhere along it from the top / bottom edge (M2 straight down through the ring); a net's
    side-channel track at its x from the top / bottom edge."""
    o, W, H = v["guard_ring"]["opening"], v["width_um"], v["height_um"]
    kind = v.get("kind")
    out = []
    for net in sorted(external):
        mine = sorted((t for t in trunks if t["net"] == net), key=lambda t: t["key"])
        edges = ["left", "right"] if kind != "cc" else (["left"] if net in plan["gate_nets"] else ["right"])
        for t in mine:
            for e in edges:
                x = 0.0 if e == "left" else W
                out.append({"net": net, "side": e, "seg": [x, t["y"], x, t["y"]], "trunk": t["key"]})
        if kind == "cc":
            continue
        w = max(ru["stub_w"], ru["v2m2"][0])
        for t in mine:
            if t["key"][0] != "c" or t["key"][1] not in (0, n):
                continue
            bottom = t["key"][1] == 0
            y0, y1 = (0.0, t["y"] + ru["v2m2"][1] / 2) if bottom else (t["y"] - ru["v2m2"][1] / 2, H)
            edge, side = (0.0, "bottom") if bottom else (H, "top")
            for a, b in _free(shapes, net, t["x0"], t["x1"], y0, y1, w, ru):
                out.append({"net": net, "side": side, "seg": [a, edge, b, edge], "trunk": t["key"]})
        for sd in ("left", "right"):
            if net not in plan["sides"][sd]:
                continue
            j = plan["sides"][sd].index(net)
            d = _side_off(v, sd, plan["stack_side"], ru) + ru["side_w"] / 2 + j * ru["pitch2"]
            x = round(o["x_min"] + d if sd == "left" else o["x_max"] - d, _ROUND)
            ys = [t["y"] for t in mine]
            for side, y0, y1, edge in (("bottom", 0.0, min(ys), 0.0), ("top", max(ys), H, H)):
                if _free(shapes, net, x, x, y0, y1, ru["side_w"], ru):
                    out.append({"net": net, "side": side, "seg": [x, edge, x, edge], "track": [x, min(ys), max(ys)]})
    return out


def _connect(v: dict, routing: dict, chosen: list, ru: dict) -> None:
    """Pins at the chosen access points and every trunk cut to its stubs plus the chosen points;
    chosen: [{"net", "side", "point": [x, y]}] on the net's access segments."""
    o, W, H, g = v["guard_ring"]["opening"], v["width_um"], v["height_um"], ru["grid"]
    half = ru["trunk_w"] / 2
    shapes, pins = routing["shapes"], routing["pins"]
    xs = {(t["net"], *t["key"]): [t["x0"], t["x1"]] for t in routing["trunks"]}
    y_of = {(t["net"], *t["key"]): t["y"] for t in routing["trunks"]}
    trunk_pins = {}                 # outer trunk -> (side, chosen point): the whole trunk is the pin

    def add(net, layer, rect, tag, side=None):
        sh = {"net": net, "layer": layer, "rect": list(_r(*rect))}
        if side:
            sh["side"] = side
            pins.append(sh)
        else:
            sh["tag"] = tag
            shapes.append(sh)

    for c in chosen:
        net, side, (px, py) = c["net"], c["side"], c["point"]
        a = next(a for a in routing["access"] if a["net"] == net and a["side"] == side
                 and a["seg"][0] - _EPS <= px <= a["seg"][2] + _EPS and a["seg"][1] - _EPS <= py <= a["seg"][3] + _EPS)
        if side in ("left", "right"):
            k = (net, *a["trunk"])
            y = y_of[k]
            if side == "left":
                xs[k].append(o["x_min"] + half)
                add(net, "met3", (0.0, y - half, o["x_min"], y + half), None, side)
            else:
                xs[k].append(o["x_max"] - half)
                add(net, "met3", (o["x_max"], y - half, W, y + half), None, side)
            continue
        bottom = side == "bottom"
        if "trunk" in a:            # [USER 2026-11-10] the outer router drops onto the trunk itself
            trunk_pins[(net, *a["trunk"])] = (side, [px, py])
            continue
        x, lo, hi = a["track"]      # the side-channel track continued to the edge
        w = ru["side_w"]
        add(net, "met2", (x - w / 2, o["y_min"], x + w / 2, lo) if bottom else (x - w / 2, hi, x + w / 2, o["y_max"]), "access")
        add(net, "met2", (x - w / 2, 0.0, x + w / 2, o["y_min"]) if bottom else (x - w / 2, o["y_max"], x + w / 2, H), None, side)
    for k, xx in xs.items():
        y = y_of[k]
        rect = (min(xx) - half, y - half, max(xx) + half, y + half)
        add(k[0], "met3", rect, "trunk")
        if k in trunk_pins:
            add(k[0], "met3", rect, None, trunk_pins[k][0])
            pins[-1]["point"] = trunk_pins[k][1]


def apply_access(v: dict, chosen: list) -> dict:
    """Copy of a routed variant with pins only at the chosen access points (nets not in chosen keep
    their current pins) and the trunk ends nobody uses cut."""
    if v.get("parts"):
        return _apply_access_wells(v, chosen)
    out = copy.deepcopy(v)
    routing = out["routing"]
    if "trunks" not in routing:             # chains / caps: fixed pins, nothing to cut
        return out
    nets = {c["net"] for c in chosen}
    keep = [{"net": p["net"], "side": p["side"],
             "point": p.get("point") or [(p["rect"][0] + p["rect"][2]) / 2 if p["side"] in ("top", "bottom") else
                       (0.0 if p["side"] == "left" else out["width_um"]),
                       (p["rect"][1] + p["rect"][3]) / 2 if p["side"] in ("left", "right") else
                       (0.0 if p["side"] == "bottom" else out["height_um"])]}
            for p in routing["pins"] if p["net"] not in nets]
    routing["shapes"] = [s for s in routing["shapes"] if s.get("tag") not in ("trunk", "access")]
    routing["pins"] = []
    _connect(out, routing, keep + list(chosen), routing["rules"])
    return out


def _apply_access_wells(v: dict, chosen: list) -> dict:
    """apply_access for a multi-well composite (structure_placer.compose_wells): each part
    (one ring) is moved back to its own frame, gets the chosen points on its own access
    segments, and is moved into the composite again."""
    out = copy.deepcopy(v)
    rt = out["routing"]

    def part_of(c: dict) -> int:
        px, py = c["point"]
        return next(a["part"] for a in rt["access"] if a["net"] == c["net"] and a["side"] == c["side"]
                    and a["seg"][0] - _EPS <= px <= a["seg"][2] + _EPS and a["seg"][1] - _EPS <= py <= a["seg"][3] + _EPS)

    owner = [part_of(c) for c in chosen]
    merged = {"rules": rt["rules"]}
    for i, (p, ring) in enumerate(zip(v["parts"], v["guard_rings"])):
        dx, dy = p["x"], p["y"]
        own = {k: [x for x in rt.get(k, []) if x.get("part") == i]
               for k in ("shapes", "pins", "power_pins", "blockages", "trunks", "access", "devices")}
        o, b = ring["opening"], ring["bbox"]
        sub = {"guard_ring": {**ring, "opening": {"x_min": o["x_min"] - dx, "y_min": o["y_min"] - dy,
                                                  "x_max": o["x_max"] - dx, "y_max": o["y_max"] - dy}},
               "width_um": b["x_max"] - b["x_min"], "height_um": b["y_max"] - b["y_min"],
               "routing": {**sp._shift_routing(own, -dx, -dy, i), "rules": rt["rules"]}}
        mine = [{**c, "point": [c["point"][0] - dx, c["point"][1] - dy]} for c, k in zip(chosen, owner) if k == i]
        for key, items in sp._shift_routing(apply_access(sub, mine)["routing"], dx, dy, i).items():
            merged.setdefault(key, []).extend(items)
    merged["power_pins"] += [p for p in rt["power_pins"] if p["part"] >= len(v["parts"])]     # deep n-well frame
    for p in merged.get("pins", []):        # the shift there and back rounds; callers match points exactly
        for c in chosen:
            if "point" in p and c["net"] == p["net"] and math.dist(p["point"], c["point"]) < _POINT_TOL:
                p["point"] = list(c["point"])
    out["routing"] = merged
    return out


def _devices(rows: list) -> list:
    """Pins of every slot in the block frame, for viewers (no PDK needed): MOS S/D strips with
    their nets, gate pads, gate net and active area (inside the innermost pin edges)."""
    out = []
    for row in rows:
        for q in row:
            s, sd = q["slot"], sorted((c for c, _ in q["sd"]), key=lambda c: c[0])
            if _up(row):
                y0, y1 = min(c[1] for c in sd), min(p[1] for p in q["gate"])
            else:
                y0, y1 = max(p[3] for p in q["gate"]), max(c[3] for c in sd)
            out.append({"row": s["row"], "col": s["col"], "block_id": s["block_id"],
                        "sd": [[list(c), n] for c, n in q["sd"]], "gate": [list(p) for p in q["gate"]],
                        "gate_net": q["gate_net"], "active": list(_r(sd[0][2], y0, sd[-1][0], y1))})
    return out


def _route_one(pdk: dict, v: dict, members: list, rail: str, external: set, ru: dict) -> dict | None:
    by_id = {m["block_id"]: m for m in members}
    rows = _rows(pdk, v, by_id, rail)
    matched = []
    if len(members) == 2:
        for t in ("drain", "gate", "source"):
            a, b = members[0]["terminals"][t], members[1]["terminals"][t]
            if a != b and rail not in (a, b):
                matched.append((a, b))
    plan = _plan(v, rows, rail, matched, external, ru)
    if plan is None:
        logger.info("block_router: %s %s no legal channel plan", v.get("pattern"), v.get("orient"))
        return None
    out = _relayout(pdk, v, members[0]["model"], plan)
    rows = _rows(pdk, out, by_id, rail)
    # [USER 2026-11-10] made after the in-block routing, for the outer router only: one box over all devices
    # and dummies (rows and inner channels), non-mask blockage layers; outer channels stay free
    box = _r(min(s["x"] - s["w"] / 2 for s in out["slots"]), min(s["y"] - s["h"] / 2 for s in out["slots"]),
             max(s["x"] + s["w"] / 2 for s in out["slots"]), max(s["y"] + s["h"] / 2 for s in out["slots"]))
    blockages = [{"layers": [f"{m}.blockage" for m in BLOCKAGE_METALS], "rect": list(box)}]
    out["routing"] = {**_realize(out, rows, plan, rail, external, ru), "devices": _devices(rows), "blockages": blockages}
    return out


# --- resistor chain ------------------------------------------------------------------------

def _route_chain(pdk: dict, v: dict, members: list, external: set, ru: dict) -> dict:
    by_id = {m["block_id"]: m for m in members}
    segs = [_slot_geom(pdk, v, s, by_id, "") for s in sorted(v["slots"], key=lambda s: s["x"])
            if s["block_id"] is not None]           # row-end dummy resistors stay unconnected
    pads = [tuple(q["groups"]["ends"]) for q in segs]
    shapes, pins = [], []
    if v["kind"] == "chain":
        jumpers, (first, last) = chain_jumpers(pads)
        ends = [(by_id[segs[0]["slot"]["block_id"]]["terminals"]["n1"], first),
                (by_id[segs[-1]["slot"]["block_id"]]["terminals"]["n2"], last)]
    else:       # matched resistors (one segment each): not joined, n1 on the top pad, n2 on the bottom
        jumpers = []
        ends = [(by_id[q["slot"]["block_id"]]["terminals"][t], p[k])
                for q, p in zip(segs, pads) for t, k in (("n1", 1), ("n2", 0))]
    for i, j in enumerate(jumpers):
        a, b = segs[i]["slot"]["block_id"], segs[i + 1]["slot"]["block_id"]
        net = by_id[a]["terminals"]["n2"] if a != b else f"{a}.{i}"
        shapes.append({"net": net, "layer": "met1", "rect": list(j)})
        if a != b:
            ends.append((net, j))
    for net, rect in ends:
        if net not in external:
            continue
        x, y = pcell.snap((rect[0] + rect[2]) / 2, ru["grid"]), pcell.snap((rect[1] + rect[3]) / 2, ru["grid"])
        shapes.append({"net": net, "layer": "via1", "rect": list(_box(x, y, ru["cut1"], ru["cut1"]))})
        # own landings, long side along the pad: a pad narrower than cut + 2 enclosures (sky130 0.25 < 0.26)
        # breaks via.4a / m2.4 (OPEN-050)
        tall = rect[3] - rect[1] >= rect[2] - rect[0]
        for layer, key in (("met1", "v1m1"), ("met2", "v1m2")):
            shapes.append({"net": net, "layer": layer, "rect": list(_box(x, y, *(ru[key] if tall else ru[key][::-1])))})
        side = "top" if (rect[1] + rect[3]) / 2 > v["height_um"] / 2 else "bottom"
        pins.append({"net": net, "layer": "met2", "rect": list(rect), "side": side})
    out = copy.deepcopy(v)
    devices = [{"row": q["slot"]["row"], "col": q["slot"]["col"], "block_id": q["slot"]["block_id"],
                "pads": [list(p) for p in q["groups"]["ends"]]} for q in segs]
    out["routing"] = {"shapes": shapes, "pins": pins, "devices": devices}
    return out


def _power_pins(v: dict, rail: str) -> list:
    """The guard ring band (met1, tied to the rail) as power pins on its four sides."""
    ring = v.get("guard_ring")
    if not ring:
        return []
    return sp.ring_pins(ring, rail)


# --- entry ---------------------------------------------------------------------------------

def route_structure(pdk: dict, variant: dict, members: list, rail: str, external: set) -> dict | None:
    """Routed copy of a structure variant (slots / size / ring / orientation updated, plus
    "routing": {"shapes": [{net, layer, rect}], "pins": [{net, layer, rect, side}], "access",
    "trunks", "rules"}), or None
    when neither orientation can be routed (vertical constraint cycle) or the structure is not
    supported yet (digital gates, caps, inner full-size dummies)."""
    ru = _rules(pdk)
    cls = pdk["devices"][members[0]["model"]]["class"]
    if cls in ("res", "rdiff"):                  # resistor chains (rdiff: OPEN-068)
        out = _route_chain(pdk, variant, members, external, ru)
        out["routing"]["power_pins"] = _power_pins(out, rail)
        return out
    if cls not in ("nmos", "pmos") or variant.get("guard_rings") or variant["dummies"]["inner_full_size"]:
        logger.warning("block_router: %s structure not routed (class %s, inner dummies %s)", variant.get("pattern"),
                       cls, variant.get("dummies", {}).get("inner_full_size"))
        return None
    candidates = [variant]
    if variant.get("kind") in ("mirror", "single"):
        candidates.append(sp.flip_variant(pdk, variant, members, rail))
    routed = [r for r in (_route_one(pdk, c, members, rail, external, ru) for c in candidates) if r]
    if not routed:
        logger.warning("block_router: %s no legal channel plan in either orientation", variant.get("pattern"))
        return None
    best = min(routed, key=lambda r: r["width_um"] * r["height_um"])
    best["routing"]["power_pins"] = _power_pins(best, rail)
    return best
