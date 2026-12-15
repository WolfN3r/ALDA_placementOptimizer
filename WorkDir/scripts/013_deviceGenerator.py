#!/usr/bin/env python3
"""
One-pass device generator (plan single_pass_device_generation.md; replaces 011 and 012).
Holds no PDK code: a back end per PDK kind reads the devices and builds the geometry.

  netlist -> back end: devices ([A] parse + flatten, [B] devices)
          -> back end: blocks, netlist, symmetry constraints
          -> [C] groups (hierarchy_builder.group_blocks, no PDK)
          -> [R] random_sizes: one random size per group (every member) and per other device
             (back end: random_size, resize), then blocks and groups again
          -> back end: a structure for every group ([D])
          -> D3: a group the back end cannot build stops the run, unless drop_unknown: its
             devices are dropped (their blocks get "error", listed in "dropped_devices").

Back ends (BACKENDS, the only place that names them): gpdk090 -> lib/backend_gpdk090.py,
a PDK of the pCell model (WorkDir/pdk/<name>/devices_<name>.json: sky130A, gf180mcuD) ->
lib/backend_pce.py, every <root>/<name>/pdk.json of the search
path (lib/pcell) -> lib/backend_pdkjson.py. A new kind of PDK (e.g. another
PCell source) is a new back-end module with the same interface and one line in BACKENDS.

Standalone:  python 013_deviceGenerator.py <netlist> <seed> [--pdk gf180mcuD][--pdk-root dir ...] [--params f.json ...]
             [--sym-mode balanced] [--drop-unknown] [--random-sizes] [--finger-split off|nfm]
             JSON on stdout (debugging only)
Pipeline:    run(netlist_path, seed, pdk, params_paths, sym_mode, drop_unknown, random_sizes, top, finger_split)
             (pdk default sky130A; random_sizes: gpdk090 and the pCell-model PDKs, pdk.json has no size ranges;
             finger_split "nfm": pdk.json only, MOS variants per nf x M split, plan nf_m_split.md)
             regroup(data, blocks, top_ports)    groups of some blocks of a run (021 rounds)
"""

# =============================================================================
# 1. IMPORTS
# =============================================================================
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "lib"))
from log_setup         import get_logger
from hierarchy_builder import group_blocks
from netlist_blocks    import build_netlist_json, classify_nets, placement_config
from pdk_detect        import DEFAULT_PDK
import backend_gpdk090
import backend_pce
import backend_pdkjson
import pcell

# =============================================================================
# 2. CONSTANTS
# =============================================================================
DEBUG = False

GPDK090 = "gpdk090"

# PDK name -> back-end module; a PDK of the pCell model (WorkDir/pdk/<name>/devices_<name>.json)
# -> lib/backend_pce; any other name is a WorkDir/pdk/<name>/pdk.json
BACKENDS = {GPDK090: backend_gpdk090, **{p: backend_pce for p in backend_pce.pdk_names()}}
DEFAULT_BACKEND = backend_pdkjson

# =============================================================================
# 3. LOGGING
# =============================================================================
logger = get_logger(__name__, DEBUG)

# =============================================================================
# 4. ALGORITHM
# =============================================================================

def drop_unbuilt(groups: list, blocks: list, unbuilt_ids: list, drop_unknown: bool) -> tuple:
    """D3: (groups, blocks, dropped devices) without the groups the back end cannot build;
    ValueError naming them unless drop_unknown."""
    if not unbuilt_ids:
        return groups, blocks, []
    by_id = {b["block_id"]: b for b in blocks if "error" not in b}
    unbuilt = [g for g in groups if g["group_id"] in unbuilt_ids]
    names = "; ".join(f"group {g['group_id']} {g['topology_type']} "
                      f"({', '.join(by_id[b]['inst'] for b in g['block_ids'] if b in by_id)})" for g in unbuilt)
    if not drop_unknown:
        raise ValueError(f"the back end cannot build {names}; --drop-unknown drops their devices")
    logger.warning("Dropped, the back end cannot build: %s", names)
    dropped = [{"inst": by_id[b]["inst"], "block_id": b, "group_id": g["group_id"], "topology_type": g["topology_type"]}
               for g in unbuilt for b in g["block_ids"] if b in by_id]
    gone = {d["block_id"] for d in dropped}
    blocks = [{"block_id": b["block_id"], "inst": b["inst"], "generation_attempts": 1,
               "error": "dropped: the back end cannot build its group"} if b["block_id"] in gone else b
              for b in blocks]
    return [g for g in groups if g["group_id"] not in unbuilt_ids], blocks, dropped


def randomize_sizes(devices: list, blocks: list, groups: list, sym_constraints: dict, backend, seed: int) -> list:
    """[R] (plan D5): devices with one random size per group, given to every member (matching
    stays intact), and one per other block; a collapsed passive array follows its representative."""
    block_of = {b["inst"]: b["block_id"] for b in blocks}
    for c in sym_constraints["passive_clusters"]:
        block_of.update({i: c["representative_block_id"] for i in c["original_insts"]})
    unit = {b: ("block", b) for b in block_of.values()}
    unit.update({b: ("group", g["group_id"]) for g in groups for b in g["block_ids"]})
    members: dict = {}
    for d in devices:
        members.setdefault(unit[block_of[d["inst"]]], []).append(d)
    rng = random.Random(seed)
    size = {key: backend.random_size(devs, rng) for key, devs in members.items()}
    return [backend.resize(d, size[unit[block_of[d["inst"]]]]) for d in devices]


# =============================================================================
# 5. ENTRY POINT
# =============================================================================

def regroup(data: dict, blocks: list, top_ports: list) -> list:
    """Groups of some of a run's blocks ([C] + [D] again; 021's hierarchy rounds). top_ports: the
    nets that leave these blocks. ValueError if the back end cannot build a group."""
    pdk = data["generation_params"].get("pdk", GPDK090)
    backend = BACKENDS.get(pdk, DEFAULT_BACKEND).Backend(
        pdk, finger_split=data["generation_params"].get("finger_split", "off"))
    backend.resume(data)
    sc, pconf = data["symmetry_constraints"], data["placement_config"]
    groups, unbuilt = backend.structures(group_blocks(sc, blocks, pconf), blocks, sc, top_ports, pconf)
    drop_unbuilt(groups, blocks, unbuilt, drop_unknown=False)
    return groups


def run(netlist_path: str, seed: int, pdk: str = DEFAULT_PDK, params_paths=(), sym_mode: str = "balanced",
        drop_unknown: bool = False, random_sizes: bool = False, top: str = "", finger_split: str = "off") -> dict:
    path = Path(netlist_path)
    if not path.exists():
        raise FileNotFoundError(f"Netlist not found: {path}")
    backend = BACKENDS.get(pdk, DEFAULT_BACKEND).Backend(pdk, params_paths, finger_split)
    if finger_split != "off":
        logger.warning("--finger-split %s: MOS devices may be laid out with other nf / m than the netlist's; "
                       "this can change the circuit's parameters (layout effects the simulation does not see). "
                       "Write the chosen split back to the netlist and re-simulate.", finger_split)

    logger.info("Parsing: %s  pdk=%s  params=%s  sym_mode=%s", path.name, pdk, list(params_paths), sym_mode)
    instances: dict = {}
    top_ports, devices, hierarchy_map = backend.read(path, instances, top)
    blocks, netlist, sym_constraints = backend.blocks(devices, top_ports, hierarchy_map, seed)
    n_valid = sum(1 for b in blocks if "error" not in b)
    logger.info("Done: %d blocks (%d valid), %d nets", len(blocks), n_valid, netlist["num_nets"])

    pconf = placement_config(sym_mode)
    groups = group_blocks(sym_constraints, blocks, pconf)
    if random_sizes:
        devices = randomize_sizes(devices, blocks, groups, sym_constraints, backend, seed)
        blocks, netlist, sym_constraints = backend.blocks(devices, top_ports, hierarchy_map, seed)
        groups = group_blocks(sym_constraints, blocks, pconf)
        logger.info("Random sizes: %d blocks resized", sum(1 for b in blocks if "error" not in b))
    groups, unbuilt = backend.structures(groups, blocks, sym_constraints, top_ports, pconf)
    groups, blocks, dropped = drop_unbuilt(groups, blocks, unbuilt, drop_unknown)
    if dropped:
        valid = [b for b in blocks if "error" not in b]
        netlist = build_netlist_json(valid, classify_nets({n for b in valid for n in b["terminals"].values() if n},
                                                          top_ports))
    out = {
        "generation_params": {
            "num_of_blocks":  len(blocks),
            "seed":           seed,
            "source_netlist": path.name,
            **backend.generation_params,
            **({"random_sizes": True} if random_sizes else {}),
        },
        "technology":           backend.technology,
        "placement_config":     pconf,
        "blocks":               blocks,
        "netlist":              netlist,
        "symmetry_constraints": sym_constraints,
        "groups":               groups,
        **backend.extras(instances),
    }
    if drop_unknown:
        out["dropped_devices"] = dropped
    return out


def main_standalone() -> None:
    import argparse
    parser = argparse.ArgumentParser(description="Generate placement JSON from a SPICE netlist (one pass)")
    parser.add_argument("netlist", help="Path to SPICE netlist")
    parser.add_argument("seed", type=int, help="Seed")
    parser.add_argument("--pdk", default=DEFAULT_PDK, help=f"{DEFAULT_PDK} (default), gf180mcuD, {GPDK090} or a <name>/pdk.json folder on the PDK search path (e.g. sky130)")
    parser.add_argument("--pdk-root", action="append", default=[], dest="pdk_root",
                        help="folder of <name>/pdk.json PDK folders, searched before WorkDir/pdk (repeatable)")
    parser.add_argument("--params", action="append", default=[],
                        help="JSON file of design parameter values (repeatable, later files win; pdk.json PDKs)")
    parser.add_argument("--sym-mode", default="balanced", choices=["matched", "balanced", "mirrored"],
                        dest="sym_mode")
    parser.add_argument("--drop-unknown", action="store_true", dest="drop_unknown",
                        help="drop the devices of groups the back end cannot build (warning) instead of stopping")
    parser.add_argument("--random-sizes", action="store_true", dest="random_sizes",
                        help="random device sizes, equal within a group (gpdk090 and the pCell-model PDKs)")
    parser.add_argument("--finger-split", default="off", choices=["off", "nfm"], dest="finger_split",
                        help="nfm: MOS layout variants per nf x M split at the netlist's nf*m and finger width; "
                             "may change the circuit's parameters (pdk.json PDKs; default off)")
    args = parser.parse_args()
    pcell.set_pdk_roots(args.pdk_root)
    try:
        result = run(args.netlist, args.seed, args.pdk, params_paths=args.params, sym_mode=args.sym_mode,
                     drop_unknown=args.drop_unknown, random_sizes=args.random_sizes, finger_split=args.finger_split)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (FileNotFoundError, ValueError, KeyError) as exc:
        logger.error("%s", exc)
        sys.exit(1)


if __name__ == "__main__":
    main_standalone()
