"""
pdk.json back end of the one-pass generator (013_deviceGenerator.py), for every PDK folder
WorkDir/pdk/<name>/pdk.json: devices from the netlist through lib/spice_parser and the model
table in pdk.json (012's netlist_devices), the block of one device from the PCell footprints
(lib/pcell), everything else from lib/device_blocks. Removed in plan remove_gpdk090_sky130_pdkjson 6e.

Back-end interface: see lib/backend_gpdk090.py.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from log_setup     import get_logger
from spice_parser  import parse_netlist
from device_blocks import (_LIMIT_TOL, _MOS_CLASSES, _PASSIVE_CLASSES, _ROUND, _cap_detail, _gaps,
                           _load_params, _mos_splits, _pin_detail, add_structures, cap_shapes,
                           copy_variants, deep_n_well_net, generate_blocks, split_netlist_dummies)
import block_shapes
import pcell
import structure_placer

# =============================================================================
# CONSTANTS
# =============================================================================
DEBUG = False

_IDENT_RE = re.compile(r"[A-Za-z_]\w*(?!\w|\s*\()")     # names, not function calls (sqrt(...))

# =============================================================================
# LOGGING
# =============================================================================
logger = get_logger(__name__, DEBUG)


# =============================================================================
# ALGORITHM
# =============================================================================

# --- Netlist -> devices (from 012) ------------------------------------------------------
def _needed_values(entry: dict) -> set:
    """Netlist parameter names the device's PCell map refers to (e.g. W, L, nf)."""
    return {n for expr in entry["map"].values() for n in _IDENT_RE.findall(str(expr))}


def netlist_devices(path, pdk: dict, params: dict, instances: dict | None = None, top: str = "") -> tuple:
    """(top_ports, devices, hierarchy_map). Device: inst, pdk_type (model),
    device_class, device_group, terminals, parsed (netlist values the PCell
    needs, None when unresolvable), copies (instance copies x enclosing m)."""
    models = {m.lower(): m for m in pdk["devices"]}
    ports, raw, hier = parse_netlist(path, set(models), params, instances, top)
    devices = []
    for r in raw:
        model = models[r["model"]]
        entry = pdk["devices"][model]
        vals = r["values"]
        parsed = {n: vals.get(n.lower(), pdk["netlist_defaults"].get(n)) for n in _needed_values(entry)}
        present = [k for k in pdk["netlist_copies"] if vals.get(k) is not None]
        if len({vals[k] for k in present}) > 1:
            logger.warning("%s: copy keywords disagree (%s), using %s",
                           r["inst"], {k: vals[k] for k in present}, present[0])
        copies = int(round((vals[present[0]] if present else 1.0) * r["hier_m"]))
        if len(r["nets"]) != len(entry["terminals"]):
            logger.warning("%s: %d nets for %d terminals %s", r["inst"], len(r["nets"]),
                           len(entry["terminals"]), entry["terminals"])
        devices.append({
            "inst":         r["inst"],
            "pdk_type":     model,
            "device_class": entry["class"],
            "device_group": entry["device_group"],
            "terminals":    dict(zip(entry["terminals"], r["nets"])),
            "parsed":       parsed,
            "copies":       copies,
        })
    return ports, devices, hier



# --- Blocks (from 012) --------------------------------------------------------------------

def _device_block(dev: dict, pdk: dict, hierarchy_map: dict, pdk_name: str, finger_split: str = "off") -> dict:
    model, cls = dev["pdk_type"], dev["device_class"]
    missing = [k for k, v in dev["parsed"].items() if v is None]
    if missing:
        return {"block_id": dev["block_id"], "inst": dev["inst"],
                "error": f"unresolved netlist values {missing}", "generation_attempts": 1}
    illegal = [f"{k} = {dev['parsed'][k]:g} (allowed {lo:g} to {hi:g})"
               for k, (lo, hi) in pdk["devices"][model].get("limits", {}).items()
               if not lo - _LIMIT_TOL <= dev["parsed"][k] <= hi + _LIMIT_TOL]
    if illegal:
        return {"block_id": dev["block_id"], "inst": dev["inst"],
                "error": f"{model}: {', '.join(illegal)}", "generation_attempts": 1}
    p = pcell.pcell_params(pdk, model, dev["parsed"])
    uw, uh = pcell.footprint(pdk, model, p)
    if cls == "cap":
        shapes = [(s, dev["copies"], None) for s in cap_shapes(pdk, model, dev["parsed"]["W"], dev["parsed"]["L"])]
    elif finger_split == "nfm" and cls in _MOS_CLASSES:
        shapes = _mos_splits(dev, pdk)
    else:
        shapes = [(p, dev["copies"], None)]
    variants = []
    for shape, copies, split in shapes:
        sw, sh = pcell.footprint(pdk, model, shape)
        gx, gy = _gaps(pdk, model, shape)
        for v in copy_variants(sw, sh, copies, gx, gy):
            wrap = structure_placer.ring_wrap(pdk, model, v["main_bbox"]["x_max"], v["main_bbox"]["y_max"], "R0", "R0")
            ox, oy = (wrap[2], wrap[3]) if wrap else (0.0, 0.0)
            if wrap:
                v["main_bbox"]["x_max"], v["main_bbox"]["y_max"] = wrap[0], wrap[1]
            # copy positions (centres, unrotated frame) + ring, for the GDS export and the blueprint
            v["slots"] = [{"block_id": dev["block_id"], "dummy": False, "row": r, "col": c, "orient": "R0",
                           "x": round(ox + c * (sw + gx) + sw / 2, _ROUND), "y": round(oy + r * (sh + gy) + sh / 2, _ROUND),
                           "w": sw, "h": sh}
                          for r in range(v["layout"]["rows"]) for c in range(v["layout"]["cols"])]
            v["guard_ring"] = wrap[4] if wrap else None
            v["unit_pcell"] = shape
            if split:
                v["split"] = split
            if cls == "cap":
                v["routing"] = _cap_detail(pdk, model, shape, v["slots"], dev["terminals"])
            else:
                v["detail"] = _pin_detail(pdk, model, shape, v["slots"], dev["terminals"])
            variants.append(v)
    if len(shapes) > 1:
        if cls == "cap":
            variants.sort(key=lambda v: max(v["layout"]["aspect_ratio"], 1 / v["layout"]["aspect_ratio"]))
        # MOS splits: the netlist's own split stays the starting variant
        for i, v in enumerate(variants):
            v["is_used"] = i == 0
    if cls in _PASSIVE_CLASSES:
        for v in list(variants):
            if abs(v["main_bbox"]["x_max"] - v["main_bbox"]["y_max"]) >= pdk["grid"]:
                rv = block_shapes.rotate_variant_90cw(v, pdk["grid"])
                # slots stay in the unrotated frame; consumers rotate them by rotation_deg (90° CW)
                rv["slots"], rv["guard_ring"], rv["unit_pcell"] = v["slots"], v["guard_ring"], v["unit_pcell"]
                for key in ("routing", "detail"):
                    if key in v:
                        rv[key] = v[key]
                variants.append(rv)
    num_pins = len(dev["terminals"])
    for v in variants:
        v["pin_positions"] = block_shapes.center_pin_positions(
            num_pins, v["main_bbox"]["x_max"], v["main_bbox"]["y_max"], pdk["grid"])
    parameters = {"width": dev["parsed"].get("W"), "length": dev["parsed"].get("L"),
                  "multiplier": dev["copies"], "pcell": p}
    if "nf" in dev["parsed"]:
        parameters["num_fingers"] = int(dev["parsed"]["nf"])
    block = {
        "device_type":         model,
        "device_class":        cls,
        "spacing_key":         f"{pdk_name}:{pdk['devices'][model]['ring'] or cls}",     # lib/spacing
        "block_id":            dev["block_id"],
        "inst":                dev["inst"],
        "hierarchy_path":      hierarchy_map.get(dev["inst"], ""),
        "parameters":          parameters,
        "variants":            variants,
        "num_pins":            num_pins,
        "generation_attempts": 1,
    }
    if cls not in _PASSIVE_CLASSES:
        block["unit_cell_w"], block["unit_cell_h"] = uw, uh
    return block



# --- Back end --------------------------------------------------------------------

class Backend:
    def __init__(self, pdk_name: str, params_paths=(), finger_split: str = "off"):
        self.pdk_name, self.pdk = pdk_name, pcell.load_pdk(pdk_name)
        self.finger_split = finger_split
        for key in ("pdk", "grid", "devices", "netlist_defaults", "netlist_copies", "structure_gap",
                    "guard_rings", "tracks", "layout_policy"):
            if key not in self.pdk:
                raise KeyError(f"run: pdk.json missing {key!r}")
        self.params = _load_params(params_paths)
        self.technology = self.pdk["pdk"]
        self.generation_params = {"pdk": pdk_name, "params_files": [Path(p).name for p in params_paths],
                                  **({"finger_split": finger_split} if finger_split != "off" else {})}

    def read(self, path: Path, instances: dict, top: str = "") -> tuple:
        top_ports, devices, hierarchy_map = netlist_devices(path, self.pdk, self.params, instances, top)
        if not devices:
            raise ValueError(f"No {self.pdk['pdk']} devices found in {path.name}")
        devices, self.netlist_dummies = split_netlist_dummies(devices)
        if self.netlist_dummies:
            logger.info("Netlist dummies dropped: %s", [d["inst"] for d in self.netlist_dummies])
        self.top_ports, self.dnw_net = top_ports, deep_n_well_net(devices, top_ports, self.pdk)
        return top_ports, devices, hierarchy_map

    def resume(self, data: dict) -> None:
        """The deep n-well net .read() found (structures() needs it)."""
        self.dnw_net = data["dnw_net"]

    def blocks(self, devices: list, top_ports: list, hierarchy_map: dict, seed: int) -> tuple:
        return generate_blocks(devices, self.pdk, top_ports, hierarchy_map, self.pdk_name, self.finger_split,
                               device_block=_device_block)

    def random_size(self, devices: list, rng) -> dict:
        raise ValueError(f"{self.pdk_name}: no size ranges in pdk.json; --random-sizes is gpdk090 only")

    def structures(self, groups: list, blocks: list, sym_constraints: dict, top_ports: list,
                   placement_config: dict) -> tuple:
        """(groups, ids of the groups it cannot build: no variants, not passive_free, a valid member)."""
        groups = add_structures(groups, blocks, sym_constraints, top_ports, self.pdk, self.dnw_net, self.finger_split)
        valid = {b["block_id"] for b in blocks if "error" not in b}
        return groups, [g["group_id"] for g in groups if g["topology_type"] != "passive_free"
                        and not g.get("matching_variants") and set(g["block_ids"]) & valid]

    def extras(self, instances: dict) -> dict:
        return {"netlist_dummies": self.netlist_dummies, "instances": instances,
                "top_ports": self.top_ports, "dnw_net": self.dnw_net}
