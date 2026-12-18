"""
Device blocks and structures of the one-pass generator (013_deviceGenerator.py), shared by its
back end (lib/backend_pce):
blocks from the PCell footprints (lib/pcell; 012's block generator; the device's block comes from
the back end's device_block), and a structure for every group (from 012):
every active MOS group, sensitive single transistor and resistor chain as rows of PCells in a
tight guard ring (lib/structure_placer), routed inside it (lib/block_router); digital gates (by
topology_type) as standard-cell rows; matched passive groups (all res or all cap, one model and
size, one copy each): resistors in one ring, not joined (a lone one as a resistor chain), MIM
caps as a grid of their own shape. Any other group is reported as one it cannot build (D3).
"""
from __future__ import annotations

import itertools
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from log_setup         import get_logger
from hierarchy_builder import _PROXIMITY_TAGS
from netlist_blocks    import (POWER_ALIASES, build_netlist_json, classify_nets,
                               collapse_passive_arrays, pin_assignment_for)
from symmetry_detector import detect_symmetries
import block_router
import block_shapes
import device_sizes
import pcell
import pin_access
import structure_placer

# =============================================================================
# CONSTANTS
# =============================================================================
DEBUG = False

# Aspect-ratio band (W/H) of the structure variants (012)
_AR_MIN = 0.25
_AR_MAX = 4.0

# MIM cap W/L ratios at constant W*L (user 2026-11-08: roughly 1:3 to 3:1, one device)
_CAP_RATIOS = (1 / 3, 1 / 2, 2 / 3, 1.0, 3 / 2, 2.0, 3.0)

_PASSIVE_CLASSES = frozenset({"res", "cap"})
_CHAIN_CLASSES = frozenset({"res", "rdiff"})   # resistors in an ALDA ring: res_chain groups (OPEN-068)
_MOS_CLASSES = frozenset({"nmos", "pmos"})
# NMOS sit in the common p-substrate: a bulk on any other net needs a deep n-well
_GROUND_ALIASES = frozenset(a for a in POWER_ALIASES if "vdd" not in a and "vcc" not in a)
_CC_TOPOLOGIES = frozenset({"diff_pair", "cross_coupled"})   # gates inward, common centroid first
_COPY_ROW_NETS = 3          # gate + source + drain wires in the channel between copy rows
_ENDS = ("n1", "n2")        # res "ends" pin group, k = 0 (bottom) first
_ROUND = 6
_LIMIT_TOL = 1e-6           # µm, netlist values against the PDK's parameter limits
_SPLIT_N_MAX_KEEP = 4       # nf * M at or below this never splits (plan nf_m_split.md)

# =============================================================================
# LOGGING
# =============================================================================
logger = get_logger(__name__, DEBUG)


# =============================================================================
# ALGORITHM
# =============================================================================



# --- Copy arrays (from 012) -------------------------------------------------------------

def copy_array(w: float, h: float, rows: int, cols: int, gx: float, gy: float) -> tuple[float, float]:
    return (round(cols * w + (cols - 1) * gx, _ROUND), round(rows * h + (rows - 1) * gy, _ROUND))


def copy_variants(w: float, h: float, copies: int, gx: float, gy: float) -> list:
    """Every rows x cols factorisation of `copies` inside [_AR_MIN, _AR_MAX],
    closest to square first (is_used); the closest-to-square one alone when
    none is inside. Pins are added by the caller."""
    cands = []
    for rows in range(1, copies + 1):
        if copies % rows:
            continue
        cols = copies // rows
        W, H = copy_array(w, h, rows, cols, gx, gy)
        cands.append((max(W / H, H / W), rows, cols, W, H))
    cands.sort()
    kept = [c for c in cands if _AR_MIN <= c[3] / c[4] <= _AR_MAX] or cands[:1]
    return [{
        "layout":        {"rows": rows, "cols": cols, "aspect_ratio": round(W / H, 3)},
        "main_bbox":     {"x_min": 0.0, "y_min": 0.0, "x_max": W, "y_max": H},
        "pin_positions": {},
        "is_used":       i == 0,
        "rotation_deg":  0,
    } for i, (_, rows, cols, W, H) in enumerate(kept)]


def finger_splits(nf: int, M: int, W: float, limits: dict) -> set:
    """Splits (nf', M', W') of a MOS device (nf fingers, M copies, width W per copy) at its
    finger width W / nf: its own, plus every even nf' dividing N = nf * M (none when
    N <= _SPLIT_N_MAX_KEEP). A split outside the PDK's "limits" is dropped."""
    nf, M = int(nf), int(M)
    n = nf * M
    out = {(nf, M, W)}
    if n <= _SPLIT_N_MAX_KEEP:
        return out
    for k in range(2, n + 1, 2):
        if n % k or k == nf:
            continue
        values = {"nf": k, "W": round(k * W / nf, _ROUND)}
        if all(limits[p][0] - _LIMIT_TOL <= v <= limits[p][1] + _LIMIT_TOL
               for p, v in values.items() if p in limits):
            out.add((k, n // k, values["W"]))
    return out


def segment_pcell(pdk: dict, model: str, L: float, s: int) -> dict | None:
    """PCell parameters of one of s equal series segments of a resistor of
    netlist length L, None when shorter than the PCell allows. Every segment
    brings its own end resistance (R = rcon + r_per_um * L), so the s
    segments together are shorter than L by (s - 1) * rcon / r_per_um."""
    ser = pdk["devices"][model]["series"]
    L_seg = (L - (s - 1) * ser["rcon"] / ser["r_per_um"]) / s
    if s > 1 and L_seg < ser["L_min"]:
        return None
    return pcell.pcell_params(pdk, model, {"L": L_seg})


def segment_counts(pdk: dict, model: str, L: float, k: int) -> list:
    """Segment counts s = 1, 2, ... for a chain of k equal resistors of length
    L, up to the first whose one row of k*s segments is at least as wide as tall.
    Only s = 1 for a model without a series (end-resistance) model in the PDK dict."""
    if "series" not in pdk["devices"][model]:
        return [1]
    gx = pdk["devices"][model]["gap"]["x"]
    counts, s = [], 1
    while (p := segment_pcell(pdk, model, L, s)) is not None:
        counts.append(s)
        uw, uh = pcell.footprint(pdk, model, p)
        W, H = copy_array(uw, uh, 1, k * s, gx, 0.0)
        if W >= H:
            break
        s += 1
    return counts


def cap_shapes(pdk: dict, model: str, W: float, L: float) -> list:
    """PCell parameters of the cap reshaped to each _CAP_RATIOS W/L at its W*L; a shape
    outside the pCell's w/l range (device_sizes raises) is dropped (OPEN-071)."""
    area, out = W * L, []
    for r in _CAP_RATIOS:
        try:
            out.append(pcell.pcell_params(pdk, model, {"W": math.sqrt(area * r), "L": math.sqrt(area / r)}))
        except ValueError:
            continue
    return out


def _gaps(pdk: dict, model: str, params: dict) -> tuple[float, float]:
    """Same-model gaps (x in a row, y between equal rows); MOS rows use the
    routed x gap and the structure_placer channel rule; ringless classes use
    their structure-to-structure gap."""
    d = pdk["devices"][model]
    if "x_routed" in d.get("gap", {}):
        return d["gap"]["x_routed"], structure_placer.channel_gap(pdk, model, _COPY_ROW_NETS, "R0", "R0", params)
    if "gap" in d:
        return d["gap"]["x"], d["gap"]["y"]["r0_r0"]
    g = pdk["structure_gap"][f"{d['class']}|{d['class']}"]["min"]
    return g, g


def _cap_detail(pdk: dict, model: str, params: dict, slots: list, terminals: dict) -> dict:
    """Viewer / export detail of a MIM cap variant in the block frame (same "routing" shape as
    lib/block_router): per copy the met3 bottom plate (the whole cell), capm (w x l at the PCell
    origin), the met4 top plate and the met4 bottom-plate strap (PDK pins), both as block
    pins. magic extracts the cap as (*mimcap, *m3): n1 = top plate, n2 = bottom plate."""
    x0, y0 = pcell.origin(pdk, model, params)
    layer = {g: next(n for n, l in pdk["routing"]["layers"].items() if l["gds"] == pcell.layer_gds(pdk, gds))
             for g, gds in pcell.pin_groups(pdk, model, params).items()}      # met4 (cap_mim_m3_1), met5 (m3_2 top)
    pins, devices = [], []
    for s in slots:
        ox, oy = s["x"] - s["w"] / 2 - x0, s["y"] - s["h"] / 2 - y0
        mv = lambda r: [round(r[0] + ox, _ROUND), round(r[1] + oy, _ROUND), round(r[2] + ox, _ROUND), round(r[3] + oy, _ROUND)]
        top = mv(pcell.pin_rects(pdk, model, params, "top")[0])
        bottom = mv(pcell.pin_rects(pdk, model, params, "bottom")[0])
        pins += [{"net": terminals["n1"], "layer": layer["top"], "rect": top, "side": "top_plate"},
                 {"net": terminals["n2"], "layer": layer["bottom"], "rect": bottom, "side": "bottom_plate"}]
        devices.append({"row": s["row"], "col": s["col"], "block_id": s["block_id"],
                        "cap": {"met3": [round(s["x"] - s["w"] / 2, _ROUND), round(s["y"] - s["h"] / 2, _ROUND),
                                         round(s["x"] + s["w"] / 2, _ROUND), round(s["y"] + s["h"] / 2, _ROUND)],
                                "capm": mv((0.0, 0.0, params["w"], params["l"])), "top": top, "bottom": bottom}})
    return {"shapes": [], "pins": pins, "devices": devices}


def _pin_detail(pdk: dict, model: str, params: dict, slots: list, terminals: dict) -> dict:
    """Viewer detail of a variant without in-block routing: per copy every PDK pin
    rect in the block frame with its layer (gds) and terminal. A group named after a
    terminal is that terminal; "ends" (res) are _ENDS by order; others (MOS sd) have none."""
    x0, y0 = pcell.origin(pdk, model, params)
    layers = pcell.pin_groups(pdk, model, params)
    rects = {g: pcell.pin_rects(pdk, model, params, g) for g in layers}
    devices = []
    for s in slots:
        ox, oy = s["x"] - s["w"] / 2 - x0, s["y"] - s["h"] / 2 - y0
        pins = []
        for g, rs in rects.items():
            for k, r in enumerate(rs):
                term = g if g in terminals else _ENDS[k] if g == "ends" and k < len(_ENDS) else None
                pins.append({"terminal": term or g, "net": terminals.get(term) or "",
                             "layer": layers[g],
                             "rect": [round(r[0] + ox, _ROUND), round(r[1] + oy, _ROUND),
                                      round(r[2] + ox, _ROUND), round(r[3] + oy, _ROUND)]})
        devices.append({"row": s["row"], "col": s["col"], "block_id": s["block_id"], "pins": pins})
    return {"devices": devices}


# --- Blocks (from 012) --------------------------------------------------------------------

def _split_pcell(pdk: dict, model: str, nv: dict, nf: int, W: float) -> dict | None:
    """PCell parameters at nf fingers and netlist width W (other netlist values nv); None
    outside the pCell's ranges (device_sizes raises)."""
    try:
        return pcell.pcell_params(pdk, model, {**nv, "w": W, "nf": nf})
    except ValueError:
        return None


def _mos_splits(pdk: dict, model: str, p: dict, copies: int) -> list:
    """(pcell, copies, split) per finger_splits candidate of a MOS device of pCell parameters p,
    the netlist's own first; W and the candidates in the netlist's units (OPEN-069)."""
    nv = device_sizes.netlist_values(pdk["pdk"], model, p)
    nf = int(p["nf"])
    cands = sorted(finger_splits(nf, copies, nv["w"], pdk["devices"][model].get("limits", {})),
                   key=lambda c: (c[:2] != (nf, copies), c[0]))
    out = []
    for k, m, w in cands:
        if (q := p if (k, m) == (nf, copies) else _split_pcell(pdk, model, nv, k, w)) is not None:
            out.append((q, m, {"nf": k, "multiplier": m, "W": w}))
    return out



def generate_blocks(devices: list, pdk: dict, top_ports: list, hierarchy_map: dict, pdk_name: str,
                    finger_split: str = "off", *, device_block) -> tuple:
    """(blocks, netlist, symmetry_constraints) — same steps as 011's
    wmi_generate_netlist_blocks, sizes from the netlist,
    shapes from the back end's device_block (the block of one device)."""
    all_nets = {n for d in devices for n in d["terminals"].values() if n}
    power_nets  = {n for n in all_nets if n.lower() in POWER_ALIASES}
    signal_nets = {p for p in top_ports if p.lower() not in POWER_ALIASES}
    net_class   = classify_nets(all_nets, top_ports)

    collapsed, inst_to_mult, passive_cluster_info = collapse_passive_arrays(devices)
    sym_result = detect_symmetries(collapsed, signal_nets, power_nets)
    self_sym = {bid for g in sym_result["groups"] for bid in g["self_symmetric"]}

    blocks = []
    for dev in collapsed:
        block = device_block(dev, pdk, hierarchy_map, pdk_name, finger_split)
        if "error" in block:
            logger.warning("Block %d (%s): %s", dev["block_id"], dev["inst"], block["error"])
        else:
            if dev["block_id"] in self_sym:
                block["variants"] = [v for v in block["variants"] if v["rotation_deg"] == 0]
            if inst_to_mult.get(dev["inst"], 1) > 1:
                block["array_multiplier"] = inst_to_mult[dev["inst"]]
            block["pin_assignment"] = pin_assignment_for(dev)
            block["terminals"] = dev["terminals"]
            pin_nets = {lbl: dev["terminals"][t] for t, lbl in block["pin_assignment"].items() if dev["terminals"].get(t)}
            for v in block["variants"]:
                if v.get("routing"):
                    pin_access.attach(v, v, pin_nets)
            bulk = dev["terminals"].get("bulk", "") or dev["terminals"].get("substrate", "")
            if bulk and bulk.lower() in POWER_ALIASES:
                block["power_rail"] = "VDD" if "vdd" in bulk.lower() else "VSS"
        blocks.append(block)

    block_shapes.wmi_adjust_power_pin_positions(
        [b for b in blocks if "error" not in b and "power_rail" in b], pdk["grid"])
    netlist = build_netlist_json([b for b in blocks if "error" not in b], net_class)
    sym_constraints = {
        "groups":              sym_result["groups"],
        "passive_clusters":    passive_cluster_info,
        "symmetric_net_pairs": sym_result["symmetric_net_pairs"],
        "self_symmetric_nets": sym_result["self_symmetric_nets"],
        "building_blocks":     sym_result["building_blocks"],
        "logical_devices":     sym_result["logical_devices"],
    }
    return blocks, netlist, sym_constraints


# --- Netlist dummies (from 012) -----------------------------------------------------------

def split_netlist_dummies(devices: list) -> tuple[list, list]:
    """(devices, dummies): a dummy has every terminal on one supply net."""
    keep, dummies = [], []
    for d in devices:
        nets = set(d["terminals"].values())
        if len(nets) == 1 and next(iter(nets)).lower() in POWER_ALIASES:
            dummies.append({"inst": d["inst"], "model": d["pdk_type"], "parsed": d["parsed"], "copies": d["copies"]})
        else:
            keep.append(d)
    return keep, dummies


# --- Matched structures (from 012) -----------------------------------------------------

def _member(b: dict) -> dict:
    return {"block_id": b["block_id"], "copies": b["parameters"]["multiplier"], "model": b["device_type"],
            "pcell": b["parameters"]["pcell"], "terminals": b["terminals"]}


def _rail(b: dict) -> str:
    return b["terminals"].get("bulk") or b["terminals"].get("substrate")


def _external_nets(bids: list, by_id: dict, top_ports: list, rail: str) -> set:
    """Nets of the members that leave the group (another block or a top port), not the rail."""
    outside = {n for b in by_id.values() if b["block_id"] not in bids for n in b["terminals"].values()}
    nets = {n for x in bids for t, n in by_id[x]["terminals"].items() if t not in ("bulk", "substrate")}
    return {n for n in nets if n != rail and (n in outside or n in top_ports)}


def _near_taps(pdk: dict, variants: list) -> list:
    """Variants whose devices are all within the PDK's tap distance of their ring (latch-up);
    all of them when there is none."""
    def half_side(v: dict) -> float:
        o = v["guard_ring"]["opening"]
        return min(o["x_max"] - o["x_min"], o["y_max"] - o["y_min"]) / 2
    near = [v for v in variants if half_side(v) <= pdk["layout_policy"]["tap_distance_max"]]
    if not near:
        logger.warning("Structure: every variant has devices farther than %g um from the ring tap",
                       pdk["layout_policy"]["tap_distance_max"])
    return near or variants


def _routed(pdk: dict, variants: list, members: list, rail: str, external: set) -> list:
    """Every variant with its in-block routing (lib/block_router; size, ring and orientation
    may change). Unroutable variants are dropped; if none routes, the unrouted ones stay."""
    routed = [r for r in (block_router.route_structure(pdk, v, members, rail, external) for v in variants) if r]
    if not routed:
        logger.warning("Structure %s: no variant routable, kept unrouted", [m["block_id"] for m in members])
        routed = variants
    routed = _near_taps(pdk, routed)
    for i, v in enumerate(routed):
        v["is_used"] = i == 0
        if v.get("guard_ring"):
            v["guard_ring"]["tie"] = rail
            v["guard_ring"]["bbox"] = {"x_min": 0.0, "y_min": 0.0, "x_max": v["width_um"], "y_max": v["height_um"]}
    return routed


def _well_part(pdk: dict, bids: list, by_id: dict, kind: str, rail: str, ar: tuple, top_ports: list) -> list:
    members = [_member(by_id[b]) for b in bids]
    return _routed(pdk, structure_placer.structure_variants(pdk, members, kind, rail, ar), members, rail,
                   _external_nets(bids, by_id, top_ports, rail))


def _isolated(b: dict) -> bool:
    """NMOS whose bulk is not ground: needs its own p-well in a deep n-well."""
    return b["device_class"] == "nmos" and (b["terminals"].get("bulk") or "").lower() not in _GROUND_ALIASES


def deep_n_well_net(devices: list, top_ports: list, pdk: dict) -> str | None:
    """Net of the deep n-well frames (None when no device needs one): the netlist's only VDD."""
    iso = [d for d in devices if _isolated(d)]
    if not iso:
        return None
    around = {r["frame"]["around"] for r in pdk["guard_rings"].values() if "frame" in r}
    other = [d["inst"] for d in iso if pdk["devices"][d["pdk_type"]]["ring"] not in around]
    if other:
        raise ValueError(f"NMOS with bulk off ground in a deep n-well: only {', '.join(sorted(around))} devices, "
                         f"not {', '.join(other)}")
    nets = {n for d in devices for n in d["terminals"].values() if n} | set(top_ports)
    supplies = sorted(n for n in nets if n.lower() in POWER_ALIASES - _GROUND_ALIASES)
    if len(supplies) != 1:
        raise ValueError(f"deep n-well of {', '.join(d['inst'] for d in iso)} needs exactly one VDD net, found {supplies}")
    return supplies[0]


def _frame_of(pdk: dict, ring: str) -> str:
    """The deep n-well frame around wells of this ring kind."""
    return next(k for k, r in pdk["guard_rings"].items() if r.get("frame", {}).get("around") == ring)


def _framed(pdk: dict, variants: list, dnw_net: str) -> list:
    """Every single-ring variant in its own deep n-well."""
    out = [structure_placer.compose_wells(pdk, [v], [[0]], (_frame_of(pdk, v["guard_ring"]["ring"]), dnw_net))
           for v in variants]
    for i, v in enumerate(out):
        v["is_used"] = i == 0
    return out


def _frame_group(g: dict, by_id: dict) -> None:
    frame = g["matching_variants"][0]["guard_rings"][-1]["ring"]      # compose_wells: the frame is last
    g["spacing_key"] = f"{by_id[g['block_ids'][0]]['spacing_key'].split(':')[0]}:{frame}"


def _well_structures(pdk: dict, wells: list, by_id: dict, kind: str, ar: tuple, top_ports: list,
                     dnw_net: str | None) -> list:
    """Structure variants of a MOS group: one ring per well, tied to the well's bulk net
    (plan bulk_aware_wells.md). Several wells → each well routed on its own, then
    composed: "stacked" (unpaired wells in one row, mirrored wells in the next) and
    "side by side" (L | unpaired | R); a mirrored well copies its partner's shape.
    dnw_net: all wells share one deep n-well on this net."""
    if len(wells) == 1:
        one = _well_part(pdk, wells[0]["block_ids"], by_id, kind, wells[0]["bulk"], ar, top_ports)
        return _framed(pdk, one, dnw_net) if dnw_net else one
    parts = []
    for i, w in enumerate(wells):
        vs = _well_part(pdk, w["block_ids"], by_id, kind if len(w["block_ids"]) > 1 else "single",
                        w["bulk"], ar, top_ports)
        m = w["mirror"]
        if m is not None and m < i:
            shape = (parts[m]["rows"], parts[m]["cols"])
            vs = [v for v in vs if (v["rows"], v["cols"]) == shape] or vs
        parts.append(vs[0])
    pairs = [(i, w["mirror"]) for i, w in enumerate(wells) if w["mirror"] is not None and i < w["mirror"]]
    shared = [i for i, w in enumerate(wells) if w["mirror"] is None]
    left, right = [a for a, _ in reversed(pairs)], [b for _, b in pairs]
    arrangements = [[shared, left + right] if shared and pairs else [shared or left + right], [left + shared + right]]
    variants = []
    for rows in arrangements:
        rows = [r for r in rows if r]
        if all(rows != v["arrangement"] for v in variants):
            variants.append(dict(structure_placer.compose_wells(
                pdk, parts, rows, (_frame_of(pdk, parts[0]["guard_ring"]["ring"]), dnw_net) if dnw_net else None),
                                 arrangement=rows))
    for i, v in enumerate(variants):
        v["is_used"] = i == 0
        del v["arrangement"]
    logger.info("Structure wells %s: %d part(s), %d arrangement(s)", [w["bulk"] for w in wells], len(parts), len(variants))
    return variants


def _group_splits(pdk: dict, mem: list, kind: str) -> list:
    """[(nf', {block_id: (M'_i, pcell)})] of a MOS group (plan nf_m_split.md D2–D4): every
    member gets the same nf', which must be a finger_splits candidate of each member; "cc"
    keeps M'_i >= 2; none when a member has nf * M <= _SPLIT_N_MAX_KEEP or only the
    netlist's own split is left. The netlist's own nf first."""
    if any(m["parameters"]["num_fingers"] * m["parameters"]["multiplier"] <= _SPLIT_N_MAX_KEEP for m in mem):
        return []
    # netlist W per copy (the pCell w is per finger: OPEN-069)
    nvs = [device_sizes.netlist_values(pdk["pdk"], m["device_type"], m["parameters"]["pcell"]) for m in mem]
    cands = [{k: (c, w) for k, c, w in finger_splits(m["parameters"]["num_fingers"], m["parameters"]["multiplier"],
                                                     nv["w"], pdk["devices"][m["device_type"]].get("limits", {}))}
             for m, nv in zip(mem, nvs)]
    own = mem[0]["parameters"]["num_fingers"]
    out = []
    for k in sorted(set.intersection(*(set(c) for c in cands)), key=lambda k: (k != own, k)):
        if kind == "cc" and any(c[k][0] < 2 for c in cands):
            continue
        pcs = [_split_pcell(pdk, m["device_type"], nv, k, c[k][1]) for m, nv, c in zip(mem, nvs, cands)]
        if None in pcs:
            continue
        out.append((k, {m["block_id"]: (c[k][0], pc) for m, c, pc in zip(mem, cands, pcs)}))
    return out if len(out) > 1 else []


def _split_structures(pdk: dict, g: dict, by_id: dict, splits: list, kind: str, ar: tuple, top_ports: list,
                      dnw_net: str | None) -> list:
    """_well_structures once per group split, its members at that split's copies and PCell;
    every variant records its split. The first variant (netlist's own split) is_used."""
    variants = []
    for k, sub in splits:
        split_by_id = {**by_id, **{b: dict(by_id[b], parameters=dict(by_id[b]["parameters"], multiplier=c, pcell=pc))
                                   for b, (c, pc) in sub.items()}}
        for v in _well_structures(pdk, g["wells"], split_by_id, kind, ar, top_ports, dnw_net):
            v["split"] = {"nf": k, "copies": {b: c for b, (c, _) in sub.items()}}
            variants.append(v)
    for i, v in enumerate(variants):
        v["is_used"] = i == 0
    return variants


def _sensitive_nets(sym_constraints: dict) -> set:
    nets = {n for cg in sym_constraints["groups"] for n in cg.get("core_nets", [])}
    nets |= {p[k] for p in sym_constraints["symmetric_net_pairs"] for k in ("net_a", "net_b")}
    nets |= set(sym_constraints["self_symmetric_nets"])
    return {n for n in nets if n.lower() not in POWER_ALIASES}


def resistor_chains(blocks: list, top_ports: list) -> list:
    """Chains (series order) of >= 2 equal single-copy resistors joined by
    internal nets that touch exactly two terminals, both in the chain."""
    degree: dict = {}
    for b in blocks:
        for term, net in b["terminals"].items():
            if term not in ("bulk", "substrate"):
                degree[net] = degree.get(net, 0) + 1
    outside = {p.lower() for p in top_ports} | POWER_ALIASES
    res = [b for b in blocks if b["device_class"] in _CHAIN_CLASSES and b["parameters"]["multiplier"] == 1
           and "array_multiplier" not in b]
    key = lambda b: (b["device_type"], tuple(sorted(b["parameters"]["pcell"].items())), _rail(b))
    links: dict = {b["block_id"]: [] for b in res}
    for a, b in itertools.combinations(res, 2):
        if key(a) != key(b):
            continue
        shared = {a["terminals"]["n1"], a["terminals"]["n2"]} & {b["terminals"]["n1"], b["terminals"]["n2"]}
        if any(degree[n] == 2 and n.lower() not in outside for n in shared):
            links[a["block_id"]].append(b["block_id"])
            links[b["block_id"]].append(a["block_id"])
    chains, seen = [], set()
    for start in sorted(links):
        if start in seen or len(links[start]) != 1:
            continue
        chain, prev = [start], None
        while True:
            nxt = [x for x in links[chain[-1]] if x != prev]
            if not nxt:
                break
            prev = chain[-1]
            chain.append(nxt[0])
        seen.update(chain)
        if len(chain) >= 2 and all(len(links[x]) <= 2 for x in chain):
            chains.append(chain)
    return chains


def _segmented_variants(pdk: dict, mem: list, ar: tuple, external: set) -> list:
    """One row per segment count s (segment_counts) of the chain's equal
    resistors, each split into s series segments and routed, plus its 90° copy;
    closest to square first (is_used)."""
    model, L = mem[0]["device_type"], mem[0]["parameters"]["length"]
    variants = []
    for s in segment_counts(pdk, model, L, len(mem)):
        # s = 1 is the resistor itself (also for models whose PCell needs more than L, e.g. W)
        seg = mem[0]["parameters"]["pcell"] if s == 1 else segment_pcell(pdk, model, L, s)
        members = [dict(_member(m), copies=s, pcell=seg) for m in mem]
        v = structure_placer.structure_variants(pdk, members, "chain", _rail(mem[0]), ar)[0]
        v = block_router.route_structure(pdk, v, members, _rail(mem[0]), external)
        v.update(segments=s, rotation_deg=0)
        variants.append(v)
        if abs(v["width_um"] - v["height_um"]) >= pdk["grid"]:
            # slots stay in the unrotated frame; consumers rotate them by rotation_deg (90° CW)
            variants.append(dict(v, width_um=v["height_um"], height_um=v["width_um"], rotation_deg=90))
    variants.sort(key=lambda v: max(v["width_um"] / v["height_um"], v["height_um"] / v["width_um"]))
    for i, v in enumerate(variants):
        v["is_used"] = i == 0
    return variants



# --- Matched passive groups ------------------------------------------------------------

def _matched_passive(mem: list) -> bool:
    """All res or all cap, one model and size, one copy each (no parallel copies to join)."""
    return bool(mem) and mem[0]["device_class"] in _PASSIVE_CLASSES \
        and len({(m["device_class"], m["device_type"], tuple(sorted(m["parameters"]["pcell"].items())))
                 for m in mem}) == 1 \
        and all(m["parameters"]["multiplier"] == 1 and "array_multiplier" not in m for m in mem)


def _cap_variants(pdk: dict, mem: list) -> list:
    """MIM caps of one size as a rows x cols grid of their own shape (012's copy grid and cap
    detail, one copy per member), closest to square first."""
    model, p = mem[0]["device_type"], mem[0]["parameters"]["pcell"]
    sw, sh = pcell.footprint(pdk, model, p)
    gx, gy = _gaps(pdk, model, p)
    variants = []
    for grid in copy_variants(sw, sh, len(mem), gx, gy):
        rows, cols = grid["layout"]["rows"], grid["layout"]["cols"]
        slots, routing = [], {"shapes": [], "pins": [], "devices": []}
        for i, m in enumerate(mem):
            r, c = divmod(i, cols)
            slot = {"block_id": m["block_id"], "dummy": False, "full_size_dummy": False, "row": r, "col": c,
                    "x": round(c * (sw + gx) + sw / 2, _ROUND), "y": round(r * (sh + gy) + sh / 2, _ROUND),
                    "w": sw, "h": sh, "orient": "R0"}
            slots.append(slot)
            for key, items in _cap_detail(pdk, model, p, [slot], m["terminals"]).items():
                routing[key] += items
        variants.append({"kind": "cap", "rows": rows, "cols": cols, "cols_per_device": 1,
                         "matching_type": "array", "dummy_cols_per_side": 0, "dummy_rows_top_bottom": 0,
                         "width_um": grid["main_bbox"]["x_max"], "height_um": grid["main_bbox"]["y_max"],
                         "slots": slots, "guard_ring": None, "unit_pcell": p, "routing": routing,
                         "is_used": grid["is_used"]})
    return variants


def _passive_variants(pdk: dict, mem: list, ar: tuple, external: set) -> list:
    if mem[0]["device_class"] == "cap":
        return _cap_variants(pdk, mem)
    if len(mem) == 1:
        return _segmented_variants(pdk, mem, ar, external)
    members = [_member(m) for m in mem]
    return _routed(pdk, structure_placer.structure_variants(pdk, members, "mirror", _rail(mem[0]), ar),
                   members, _rail(mem[0]), external)


# --- Group structures ------------------------------------------------------------------

def _built(g: dict, variants: list) -> dict:
    """g with its structure variants, keys in the order of the JSON files."""
    head = {k: g[k] for k in ("group_id", "topology_type", "block_ids")}
    return {**head, "matching_variants": variants, "intra_spacing": {"x_um": 0.0, "y_um": 0.0},
            **{k: v for k, v in g.items() if k not in head}}


def add_structures(groups: list, blocks: list, sym_constraints: dict, top_ports: list, pdk: dict,
                   dnw_net: str | None, finger_split: str = "off") -> list:
    """Structure variants for every group the back end can build (a group it cannot
    build keeps no matching_variants); new groups for sensitive single transistors, isolated
    NMOS (deep n-well on dnw_net) and resistor chains (replacing their passive groups).
    finger_split "nfm": MOS groups also get variants per nf x M split (_group_splits)."""
    by_id = {b["block_id"]: b for b in blocks if "error" not in b}
    ar = (_AR_MIN, _AR_MAX)
    in_active = set()
    out = []
    for g in groups:
        mem = [by_id[b] for b in g["block_ids"] if b in by_id]
        if g["topology_type"] == "passive_free":
            out.append(g)
            continue
        in_active.update(g["block_ids"])
        framed = any(_isolated(m) for m in mem)
        if g["topology_type"] in _PROXIMITY_TAGS:
            if framed:
                raise ValueError(f"digital gate with an NMOS bulk off ground: {[m['inst'] for m in mem]}")
            rows = [[_member(m) for m in mem if m["device_class"] == cls] for cls in ("nmos", "pmos")]
            g = _built(g, [structure_placer.digital_variant(pdk, [r for r in rows if r])])
        elif mem and all(m["device_class"] in _MOS_CLASSES for m in mem):
            kind = "cc" if g["topology_type"] in _CC_TOPOLOGIES else "mirror"
            splits = _group_splits(pdk, mem, kind) if finger_split == "nfm" else []
            g = _built(g, _split_structures(pdk, g, by_id, splits, kind, ar, top_ports, dnw_net if framed else None)
                       if splits else _well_structures(pdk, g["wells"], by_id, kind, ar, top_ports,
                                                       dnw_net if framed else None))
            if framed:
                _frame_group(g, by_id)
        elif _matched_passive(mem):
            g = _built(g, _passive_variants(pdk, mem, ar, _external_nets(g["block_ids"], by_id, top_ports,
                                                                         _rail(mem[0]))))
        out.append(g)
    groups = out

    next_id = max((g["group_id"] for g in groups), default=-1) + 1
    new = []
    sensitive = _sensitive_nets(sym_constraints)
    for b in by_id.values():
        if b["device_class"] in _MOS_CLASSES and b["block_id"] not in in_active \
                and (_isolated(b) or {b["terminals"]["gate"], b["terminals"]["drain"]} & sensitive):
            vs = _well_part(pdk, [b["block_id"]], by_id, "single", _rail(b), ar, top_ports)
            new.append(("single_sensitive", [b["block_id"]], _framed(pdk, vs, dnw_net) if _isolated(b) else vs))
    chains = [c for c in resistor_chains(list(by_id.values()), top_ports) if not set(c) & in_active]
    in_chain = {x for c in chains for x in c} | in_active
    chains += [[b["block_id"]] for b in by_id.values() if b["device_class"] in _CHAIN_CLASSES and b["block_id"] not in in_chain
               and b["parameters"]["multiplier"] == 1 and "array_multiplier" not in b]
    for chain in chains:
        new.append(("res_chain", chain, _segmented_variants(
            pdk, [by_id[x] for x in chain], ar, _external_nets(chain, by_id, top_ports, _rail(by_id[chain[0]])))))
    chained = {x for c in chains for x in c}
    groups = [g for g in groups if not (g["topology_type"] == "passive_free" and set(g["block_ids"]) & chained)]
    for k, (topo, bids, variants) in enumerate(new):
        groups.append({"group_id": next_id + k, "topology_type": topo, "block_ids": bids,
                       "matching_variants": variants, "intra_spacing": {"x_um": 0.0, "y_um": 0.0},
                       "symmetry": None, "ungroup": False})
        if topo == "single_sensitive" and _isolated(by_id[bids[0]]):
            _frame_group(groups[-1], by_id)
        logger.info("Structure group %d: %s %s", next_id + k, topo, bids)
    return groups



# --- Back end --------------------------------------------------------------------

def _load_params(paths) -> dict:
    params: dict = {}
    for p in paths:
        data = json.loads(Path(p).read_text(encoding="utf-8"))
        if not isinstance(data, dict) or not all(isinstance(v, (int, float)) for v in data.values()):
            raise ValueError(f"{p}: expected a flat JSON object of numbers")
        params.update(data)
    return params


