#!/usr/bin/env python3
"""
One-pass device generator (plan single_pass_device_generation.md; replaces 011 and 012):
netlist -> [A] parse + flatten -> [B] devices -> [C] groups (hierarchy_builder.group_blocks,
no PDK) -> [D] back end: blocks and a structure for every group.

State after Phase 2: only the pdk.json back end (pdk = a folder under WorkDir/pdk/, e.g.
sky130); parsing, devices and blocks still come from 012 (Phase 3), gpdk090 from Phase 4.

[D] pdk.json (from 012): every active MOS group, sensitive single transistor and resistor
chain as rows of PCells in a tight guard ring (lib/structure_placer), routed inside it
(lib/block_router); digital gates (by topology_type) as standard-cell rows; matched passive
groups (all res or all cap, one model and size, one copy each): resistors in one ring, not
joined (a lone one as a resistor chain), MIM caps as a grid of their own shape.
A group the back end cannot build stops the run (D3) unless drop_unknown: its devices are
then dropped (their blocks get "error", listed in "dropped_devices") with a warning.

Standalone:  python 013_deviceGenerator.py <netlist> <seed> --pdk sky130 [--params f.json ...]
             [--sym-mode balanced] [--drop-unknown]      JSON on stdout (debugging only)
Pipeline:    run(netlist_path, seed, pdk, params_paths, sym_mode, drop_unknown)
"""

# =============================================================================
# 1. IMPORTS
# =============================================================================
import importlib.util
import itertools
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "lib"))
from log_setup         import get_logger
from hierarchy_builder import _PROXIMITY_TAGS, group_blocks
from netlist_blocks    import POWER_ALIASES, build_netlist_json, classify_nets, placement_config
import block_router
import pcell
import structure_placer


def _load_012():
    """012's parsing, devices and blocks: [A] / [B] until Phase 3."""
    spec = importlib.util.spec_from_file_location("g012_for_013", Path(__file__).parent / "012_pdkDeviceGenerator.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_g012 = _load_012()

# =============================================================================
# 2. CONSTANTS
# =============================================================================
DEBUG = False

# Aspect-ratio band (W/H) of the structure variants (012)
_AR_MIN = 0.25
_AR_MAX = 4.0

_PASSIVE_CLASSES = frozenset({"res", "cap"})
_MOS_CLASSES = frozenset({"nmos", "pmos"})
# NMOS sit in the common p-substrate: a bulk on any other net needs a deep n-well
_DNW_RING = "dnw_frame"
_GROUND_ALIASES = frozenset(a for a in POWER_ALIASES if "vdd" not in a and "vcc" not in a)
_CC_TOPOLOGIES = frozenset({"diff_pair", "cross_coupled"})   # gates inward, common centroid first
_ROUND = 6

# =============================================================================
# 3. LOGGING
# =============================================================================
logger = get_logger(__name__, DEBUG)

# =============================================================================
# 4. ALGORITHM
# =============================================================================
segment_pcell, segment_counts = _g012.segment_pcell, _g012.segment_counts


# --- 4a. Matched structures (from 012) -------------------------------------------------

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
    around = pdk["guard_rings"][_DNW_RING]["frame"]["around"]
    other = [d["inst"] for d in iso if pdk["devices"][d["pdk_type"]]["ring"] != around]
    if other:
        raise ValueError(f"NMOS with bulk off ground in a deep n-well: only {around} devices, not {', '.join(other)}")
    nets = {n for d in devices for n in d["terminals"].values() if n} | set(top_ports)
    supplies = sorted(n for n in nets if n.lower() in POWER_ALIASES - _GROUND_ALIASES)
    if len(supplies) != 1:
        raise ValueError(f"deep n-well of {', '.join(d['inst'] for d in iso)} needs exactly one VDD net, found {supplies}")
    return supplies[0]


def _framed(pdk: dict, variants: list, dnw_net: str) -> list:
    """Every single-ring variant in its own deep n-well."""
    out = [structure_placer.compose_wells(pdk, [v], [[0]], (_DNW_RING, dnw_net)) for v in variants]
    for i, v in enumerate(out):
        v["is_used"] = i == 0
    return out


def _frame_group(g: dict, by_id: dict) -> None:
    g["spacing_key"] = f"{by_id[g['block_ids'][0]]['spacing_key'].split(':')[0]}:{_DNW_RING}"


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
            variants.append(dict(structure_placer.compose_wells(pdk, parts, rows, (_DNW_RING, dnw_net) if dnw_net else None),
                                 arrangement=rows))
    for i, v in enumerate(variants):
        v["is_used"] = i == 0
        del v["arrangement"]
    logger.info("Structure wells %s: %d part(s), %d arrangement(s)", [w["bulk"] for w in wells], len(parts), len(variants))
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
    res = [b for b in blocks if b["device_class"] == "res" and b["parameters"]["multiplier"] == 1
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




# --- 4b. Matched passive groups --------------------------------------------------------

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
    gx, gy = _g012._gaps(pdk, model, p)
    variants = []
    for grid in _g012.copy_variants(sw, sh, len(mem), gx, gy):
        rows, cols = grid["layout"]["rows"], grid["layout"]["cols"]
        slots, routing = [], {"shapes": [], "pins": [], "devices": []}
        for i, m in enumerate(mem):
            r, c = divmod(i, cols)
            slot = {"block_id": m["block_id"], "dummy": False, "full_size_dummy": False, "row": r, "col": c,
                    "x": round(c * (sw + gx) + sw / 2, _ROUND), "y": round(r * (sh + gy) + sh / 2, _ROUND),
                    "w": sw, "h": sh, "orient": "R0"}
            slots.append(slot)
            for key, items in _g012._cap_detail(pdk, model, p, [slot], m["terminals"]).items():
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


# --- 4c. Back end ----------------------------------------------------------------------

def _built(g: dict, variants: list) -> dict:
    """g with its structure variants, keys in the order of the JSON files."""
    head = {k: g[k] for k in ("group_id", "topology_type", "block_ids")}
    return {**head, "matching_variants": variants, "intra_spacing": {"x_um": 0.0, "y_um": 0.0},
            **{k: v for k, v in g.items() if k not in head}}


def add_structures(groups: list, blocks: list, sym_constraints: dict, top_ports: list, pdk: dict,
                   dnw_net: str | None) -> list:
    """Structure variants for every group the pdk.json back end can build (a group it cannot
    build keeps no matching_variants); new groups for sensitive single transistors, isolated
    NMOS (deep n-well on dnw_net) and resistor chains (replacing their passive groups)."""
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
            g = _built(g, _well_structures(pdk, g["wells"], by_id, kind, ar, top_ports, dnw_net if framed else None))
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
    chains += [[b["block_id"]] for b in by_id.values() if b["device_class"] == "res" and b["block_id"] not in in_chain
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


def drop_unbuilt(groups: list, blocks: list, drop_unknown: bool) -> tuple:
    """D3: (groups, blocks, dropped devices) without the groups the back end could not build
    (no matching_variants, not passive_free); ValueError naming them unless drop_unknown."""
    by_id = {b["block_id"]: b for b in blocks if "error" not in b}
    unbuilt = [g for g in groups if g["topology_type"] != "passive_free" and not g.get("matching_variants")
               and any(b in by_id for b in g["block_ids"])]
    if not unbuilt:
        return groups, blocks, []
    names = "; ".join(f"group {g['group_id']} {g['topology_type']} ({', '.join(by_id[b]['inst'] for b in g['block_ids'])})"
                      for g in unbuilt)
    if not drop_unknown:
        raise ValueError(f"the back end cannot build {names}; --drop-unknown drops their devices")
    logger.warning("Dropped, the back end cannot build: %s", names)
    dropped = [{"inst": by_id[b]["inst"], "block_id": b, "group_id": g["group_id"], "topology_type": g["topology_type"]}
               for g in unbuilt for b in g["block_ids"] if b in by_id]
    gone = {d["block_id"] for d in dropped}
    blocks = [{"block_id": b["block_id"], "inst": b["inst"], "generation_attempts": 1,
               "error": "dropped: the back end cannot build its group"} if b["block_id"] in gone else b
              for b in blocks]
    return [g for g in groups if g not in unbuilt], blocks, dropped


# =============================================================================
# 5. ENTRY POINT
# =============================================================================

def run(netlist_path: str, seed: int, pdk: str, params_paths=(), sym_mode: str = "balanced",
        drop_unknown: bool = False) -> dict:
    path = Path(netlist_path)
    if not path.exists():
        raise FileNotFoundError(f"Netlist not found: {path}")
    pdk_name, pdk = pdk, pcell.load_pdk(pdk)
    for key in ("pdk", "grid", "devices", "netlist_defaults", "netlist_copies", "structure_gap",
                "guard_rings", "tracks", "layout_policy"):
        if key not in pdk:
            raise KeyError(f"run: pdk.json missing {key!r}")
    params = _g012._load_params(params_paths)

    logger.info("Parsing: %s  pdk=%s  params=%s  sym_mode=%s", path.name, pdk_name, list(params_paths), sym_mode)
    instances: dict = {}
    top_ports, devices, hierarchy_map = _g012.netlist_devices(path, pdk, params, instances)
    if not devices:
        raise ValueError(f"No {pdk['pdk']} devices found in {path.name}")
    devices, netlist_dummies = _g012.split_netlist_dummies(devices)
    if netlist_dummies:
        logger.info("Netlist dummies dropped: %s", [d["inst"] for d in netlist_dummies])
    dnw_net = deep_n_well_net(devices, top_ports, pdk)

    blocks, netlist, sym_constraints = _g012.generate_blocks(devices, pdk, top_ports, hierarchy_map, pdk_name)
    n_valid = sum(1 for b in blocks if "error" not in b)
    logger.info("Done: %d blocks (%d valid), %d nets", len(blocks), n_valid, netlist["num_nets"])

    pconf = placement_config(sym_mode)
    groups = add_structures(group_blocks(sym_constraints, blocks, pconf), blocks, sym_constraints, top_ports,
                            pdk, dnw_net)
    groups, blocks, dropped = drop_unbuilt(groups, blocks, drop_unknown)
    if dropped:
        valid = [b for b in blocks if "error" not in b]
        netlist = build_netlist_json(valid, classify_nets({n for b in valid for n in b["terminals"].values() if n},
                                                          top_ports))
    out = {
        "generation_params": {
            "num_of_blocks":  len(blocks),
            "seed":           seed,
            "source_netlist": path.name,
            "pdk":            pdk_name,
            "params_files":   [Path(p).name for p in params_paths],
        },
        "technology":           pdk["pdk"],
        "placement_config":     pconf,
        "blocks":               blocks,
        "netlist":              netlist,
        "symmetry_constraints": sym_constraints,
        "groups":               groups,
        "netlist_dummies":      netlist_dummies,
        "instances":            instances,
        "top_ports":            top_ports,
        "dnw_net":              dnw_net,
    }
    if drop_unknown:
        out["dropped_devices"] = dropped
    return out


def main_standalone() -> None:
    import argparse
    parser = argparse.ArgumentParser(description="Generate placement JSON from a SPICE netlist (one pass)")
    parser.add_argument("netlist", help="Path to SPICE netlist")
    parser.add_argument("seed", type=int, help="Seed (recorded; generation is deterministic)")
    parser.add_argument("--pdk", required=True, help="Folder under WorkDir/pdk/ (e.g. sky130)")
    parser.add_argument("--params", action="append", default=[],
                        help="JSON file of design parameter values (repeatable, later files win)")
    parser.add_argument("--sym-mode", default="balanced", choices=["matched", "balanced", "mirrored"],
                        dest="sym_mode")
    parser.add_argument("--drop-unknown", action="store_true", dest="drop_unknown",
                        help="drop the devices of groups the back end cannot build (warning) instead of stopping")
    args = parser.parse_args()
    try:
        result = run(args.netlist, args.seed, args.pdk, params_paths=args.params, sym_mode=args.sym_mode,
                     drop_unknown=args.drop_unknown)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (FileNotFoundError, ValueError, KeyError) as exc:
        logger.error("%s", exc)
        sys.exit(1)


if __name__ == "__main__":
    main_standalone()
