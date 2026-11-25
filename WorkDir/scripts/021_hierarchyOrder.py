"""
Placement rounds of a hierarchical netlist (plan .claude/plans/hierarchical_placement.md).

Every unique subckt is one round, ordered leaf -> top (post-order of a DFS from the top
subckt, children in netlist order); the first instance in that order is the representative
that gets placed, the other instances reuse its placement. Each block is owned by the
instance that contains it; a matched group spanning instances is split (each instance keeps
its part) or lifted (all members go to the lowest common ancestor) according to
SPANNING_POLICY. A round without own blocks and without non-empty children is skipped.

Input:  py011 / py012 JSON (needs "instances", "blocks", "groups").
Output: the same JSON plus
        "hierarchy": {"top": subckt,
                      "rounds": [{"subckt", "rep_path", "instances", "own_block_ids",
                                  "children": [{"inst", "subckt"}],
                                  "groups" (only with > 1 round: rebuilt from own blocks)}],
                                  leaf -> top
                      "block_owner": {block_id: instance path ("" = top)}}

CLI usage:
    python 021_hierarchyOrder.py <py011_or_py012.json>   -> <name>_py021.json next to it
"""

# =============================================================================
# IMPORTS
# =============================================================================
import importlib.util
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "lib"))
import pcell
from hier_placer import boundary_nets
from hierarchy_builder import build_groups
from log_setup import get_logger

# =============================================================================
# CONSTANTS
# =============================================================================
DEBUG = False

# group topology_type -> "split" | "lift" for a group spanning subckt instances (plan D10).
# split: each instance keeps its part (a mirror's diode stays where it is); lift: the whole
# group moves to the lowest common ancestor. Types not listed use DEFAULT_SPANNING.
SPANNING_POLICY = {
    "current_mirror":         "split",
    "cascode_current_mirror": "split",
    "level_shifter":          "split",
    "inverter":               "split",
    "nand2":                  "split",
    "nor2":                   "split",
    "transmission_gate":      "split",
    "cross_coupled":          "split",
}
DEFAULT_SPANNING = "lift"

logger = get_logger(__name__, DEBUG)

# =============================================================================
# ALGORITHM
# =============================================================================

def _parent(path: str) -> str:
    return path.rsplit(".", 1)[0] if "." in path else ""


def _lca(paths: set) -> str:
    common = None
    for p in paths:
        parts = p.split(".") if p else []
        if common is None:
            common = parts
        else:
            n = 0
            while n < min(len(common), len(parts)) and common[n] == parts[n]:
                n += 1
            common = common[:n]
    return ".".join(common or [])


def assign_owners(blocks: list, groups: list, policy: dict) -> dict:
    """{block_id: owning instance path}; lifted groups move to their lowest common ancestor."""
    owner = {b["block_id"]: _parent(b["inst"]) for b in blocks}
    for g in groups:
        paths = {owner[b] for b in g["block_ids"] if b in owner}
        if len(paths) < 2:
            continue
        if policy.get(g["topology_type"], DEFAULT_SPANNING) == "lift":
            top = _lca(paths)
            for b in g["block_ids"]:
                owner[b] = top
            logger.info("Group %s (%s) spans %s: lifted to %r", g["group_id"], g["topology_type"],
                        sorted(paths), top)
        else:
            logger.info("Group %s (%s) spans %s: split", g["group_id"], g["topology_type"], sorted(paths))
    return owner


def _signature(path: str, own: list, children: list, by_id: dict) -> tuple:
    rel = lambda inst: inst[len(path) + 1:] if path else inst
    devs = sorted((rel(by_id[b]["inst"]), by_id[b].get("device_type"),
                   tuple(sorted((k, v) for k, v in by_id[b].get("parameters", {}).items()
                                if k in ("width", "length", "multiplier", "num_fingers"))))
                  for b in own)
    return tuple(devs), tuple((rel(c), t) for c, t in children)


def build_rounds(instances: dict, blocks: list, owner: dict) -> list:
    by_id = {b["block_id"]: b for b in blocks}
    own: dict = {}
    for bid in sorted(owner):
        own.setdefault(owner[bid], []).append(bid)
    kids: dict = {}
    for path in instances:
        if path:
            kids.setdefault(_parent(path), []).append(path)

    rounds: dict = {}
    placed: dict = {}

    def visit(path: str) -> None:
        for c in kids.get(path, []):
            visit(c)
        children = [(c, instances[c]) for c in kids.get(path, []) if placed[c]]
        placed[path] = bool(own.get(path) or children or not path)
        if not placed[path]:
            return
        sig = _signature(path, own.get(path, []), children, by_id)
        r = rounds.get(instances[path])
        if r is None:
            rounds[instances[path]] = {"subckt": instances[path], "rep_path": path, "instances": [path],
                                       "own_block_ids": own.get(path, []),
                                       "children": [{"inst": c, "subckt": t} for c, t in children],
                                       "_sig": sig}
            return
        r["instances"].append(path)
        if sig != r["_sig"]:
            # TODO(OPEN-046): key rounds by subckt name + resulting device sizes
            logger.warning("Subckt %s: instance %s differs from %s (sizes, m= or lifted devices); "
                           "it reuses the placement of %s", instances[path], path, r["rep_path"], r["rep_path"])

    visit("")
    for r in rounds.values():
        del r["_sig"]
    return list(rounds.values())


# =============================================================================
# ENTRY POINT
# =============================================================================

def round_groups(data: dict, own_ids: list, top: bool) -> list:
    """Groups of one round, built by the generator's own code from the round's blocks only
    (build_groups skips devices it is not given, so a split group keeps the round's part)."""
    by_id = {b["block_id"]: b for b in data["blocks"] if "error" not in b}
    own = [by_id[b] for b in own_ids]
    sc = data["symmetry_constraints"]
    groups = build_groups(sc, own, data["placement_config"])
    pdk_name = data["generation_params"].get("pdk")
    if pdk_name:        # 012: sky130-style structures, nets leaving the round count as ports
        ports = boundary_nets(data["netlist"]["nets"], set(own_ids)) | (set(data["top_ports"]) if top else set())
        groups = _gen012().add_structures(groups, own, sc, sorted(ports), pcell.load_pdk(pdk_name), data["dnw_net"])
    return groups


def _gen012():
    spec = importlib.util.spec_from_file_location("g012", Path(__file__).parent / "012_pdkDeviceGenerator.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run(data: dict) -> dict:
    for key in ("instances", "blocks", "groups"):
        if key not in data:
            raise KeyError(f"run: input JSON missing {key!r}")
    blocks = [b for b in data["blocks"] if "error" not in b]
    owner = assign_owners(blocks, data["groups"], SPANNING_POLICY)
    rounds = build_rounds(data["instances"], blocks, owner)
    if len(rounds) > 1:
        for r in rounds:
            r["groups"] = round_groups(data, r["own_block_ids"], r["rep_path"] == "")
    logger.info("Rounds: %s", [r["subckt"] for r in rounds])
    return {**data, "hierarchy": {"top": data["instances"][""], "rounds": rounds,
                                  "block_owner": {str(b): o for b, o in owner.items()}}}


def main_standalone() -> None:
    if len(sys.argv) != 2:
        logger.error("usage: python 021_hierarchyOrder.py <py011_or_py012.json>")
        sys.exit(1)
    src = Path(sys.argv[1])
    out = src.with_name(src.stem.replace("_py011", "_py021").replace("_py012", "_py021") + ".json")
    if out == src:
        out = src.with_name(src.stem + "_py021.json")
    out.write_text(json.dumps(run(json.loads(src.read_text(encoding="utf-8"))), indent=2), encoding="utf-8")
    logger.info("Saved %s", out)


if __name__ == "__main__":
    main_standalone()
