"""
Back end of the one-pass generator (013_deviceGenerator.py) for a PDK of the pCell model
(WorkDir/pdk/<name>/devices_<name>.json; plan pce_model_devices.md phase 2b): devices read from
the netlist through lib/device_sizes (the PDK's netlist form: names, renames, refusals,
multiplier, defaults), blocks from the PDK's own pCells (lib/pcell over lib/pdk_model), copy gaps
from the gap scans (lib/pdk_gaps). A device the PDK refuses or cannot size becomes a block with
its reason as "error". Structures (phase 4a) from
lib/device_blocks (add_structures), on the routing data of lib/pdk_model.

Random sizes (§7 Q9): per group one size; MOS w, l, nf inside the device's ranges in
devices_<pdk>.json on its step, M in RANDOM_M; passives keep their netlist size.

Back-end interface (same in every back-end module of 013):
  Backend(pdk_name, params_paths, finger_split)   finger_split "off" | "nfm" (MOS nf x M variants)
  .read(path, instances, top)                 -> (top_ports, devices, hierarchy_map); top "" = last .subckt
  .blocks(devices, top_ports, hierarchy_map, seed)
                                              -> (blocks, netlist, symmetry_constraints)
  .structures(groups, blocks, sym_constraints, top_ports, placement_config)
                                              -> (groups, ids of groups it cannot build)
  .random_size(devices, rng)                  -> one random size for these devices (step [R];
                                              ValueError when the PDK has no size ranges)
  .resize(device, size)                       -> the device with that size
  .generation_params, .technology, .extras(instances)   -> output keys of this back end
  .resume(data)                               state .read() keeps, taken from a run's output
                                              (021 rebuilds groups per round without a netlist)
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from log_setup      import get_logger
from spice_parser   import parse_netlist
import device_blocks
import block_shapes
import device_sizes
import pcell
import pdk_cells
import structure_placer

# =============================================================================
# CONSTANTS
# =============================================================================
DEBUG = False
RANDOM_M = (1, 4)           # copies of a random MOS size (assumption, user may change; plan 2b)
_ROUND = 6

logger = get_logger(__name__, DEBUG)

# =============================================================================
# ALGORITHM
# =============================================================================


def pdk_names() -> list:
    """Every PDK of the pCell model in WorkDir/pdk."""
    return sorted(f.parent.name for f in pdk_cells.PDK_DIR.glob("*/devices_*.json") if f.stem == f"devices_{f.parent.name}")


def _netlist_names(pdk: str) -> set:
    form = device_sizes._form(pdk)
    return {n.lower() for n in set(pdk_cells.load_devices(pdk)["devices"]) | set(form.get("devices", {}))
            | set(form.get("refused", {}))}


def read_devices(path, pdk: dict, params: dict, instances: dict | None = None, top: str = "") -> tuple:
    """(top_ports, devices, hierarchy_map). Device: inst, pdk_type (the PDK's device), device_class,
    device_group, terminals (engine names), parsed (netlist values), copies, hier_m, sized
    (device_sizes.size) or error."""
    name = pdk["pdk"]
    ports, raw, hier = parse_netlist(path, _netlist_names(name), params, instances, top)
    devices = []
    for r in raw:
        try:
            s = device_sizes.size(name, r["model"], r["values"])
        except ValueError as e:                 # RefusedDevice too
            devices.append({"inst": r["inst"], "pdk_type": r["model"], "device_class": "refused",
                            "device_group": "passive", "terminals": {f"t{i}": n for i, n in enumerate(r["nets"])},
                            "parsed": r["values"], "copies": 1, "hier_m": r["hier_m"], "error": str(e)})
            continue
        d = pdk["devices"][s["device"]]
        devices.append({"inst": r["inst"], "pdk_type": s["device"], "device_class": d["class"],
                        "device_group": d["device_group"], "terminals": dict(zip(d["terminals"], r["nets"])),
                        "parsed": r["values"], "copies": int(round(s["copies"] * r["hier_m"])),
                        "hier_m": r["hier_m"], "sized": s})
    return ports, devices, hier


def device_block(dev: dict, pdk: dict, hierarchy_map: dict, pdk_name: str, finger_split: str = "off") -> dict:
    if "error" in dev:
        return {"block_id": dev["block_id"], "inst": dev["inst"], "error": dev["error"], "generation_attempts": 1}
    model, cls, p = dev["pdk_type"], dev["device_class"], dev["sized"]["params"]
    passive = dev["device_group"] == "passive"
    if cls == "cap":
        shapes = [(s, dev["copies"], None) for s in device_blocks.cap_shapes(pdk, model, p["w"], p["l"])]
    elif finger_split == "nfm" and not passive and "nf" in p:
        shapes = device_blocks._mos_splits(pdk, model, p, dev["copies"])
    else:
        shapes = [(p, dev["copies"], None)]
    variants = []
    for shape, copies, split in shapes:
        sw, sh = pcell.footprint(pdk, model, shape)
        gx, gy = device_blocks._gaps(pdk, model, shape)
        for v in device_blocks.copy_variants(sw, sh, copies, gx, gy):
            wrap = structure_placer.ring_wrap(pdk, model, v["main_bbox"]["x_max"], v["main_bbox"]["y_max"], "R0", "R0")
            ox, oy = (wrap[2], wrap[3]) if wrap else (0.0, 0.0)
            if wrap:
                v["main_bbox"]["x_max"], v["main_bbox"]["y_max"] = wrap[0], wrap[1]
            v["slots"] = [{"block_id": dev["block_id"], "dummy": False, "row": r, "col": c, "orient": "R0",
                           "x": round(ox + c * (sw + gx) + sw / 2, _ROUND), "y": round(oy + r * (sh + gy) + sh / 2, _ROUND),
                           "w": sw, "h": sh}
                          for r in range(v["layout"]["rows"]) for c in range(v["layout"]["cols"])]
            v["guard_ring"] = wrap[4] if wrap else None
            v["unit_pcell"] = shape
            if split:
                v["split"] = split
            v["detail"] = device_blocks._pin_detail(pdk, model, shape, v["slots"], dev["terminals"])
            variants.append(v)
    if len(shapes) > 1:
        if cls == "cap":                        # cap reshapes (OPEN-071): closest to square first
            variants.sort(key=lambda v: max(v["layout"]["aspect_ratio"], 1 / v["layout"]["aspect_ratio"]))
        # MOS splits (OPEN-069): the netlist's own split stays the starting variant
        for i, v in enumerate(variants):
            v["is_used"] = i == 0
    if passive:
        for v in list(variants):
            if abs(v["main_bbox"]["x_max"] - v["main_bbox"]["y_max"]) >= pdk["grid"]:
                rv = block_shapes.rotate_variant_90cw(v, pdk["grid"])
                rv["slots"], rv["guard_ring"], rv["unit_pcell"], rv["detail"] = v["slots"], v["guard_ring"], v["unit_pcell"], v["detail"]
                variants.append(rv)
    for v in variants:
        v["pin_positions"] = block_shapes.center_pin_positions(
            len(dev["terminals"]), v["main_bbox"]["x_max"], v["main_bbox"]["y_max"], pdk["grid"])
    # resistors: the pCell has len, not l; the netlist L is what segment_pcell splits (OPEN-070)
    length = p["l"] if "l" in p else device_sizes.netlist_values(pdk_name, model, p).get("l") if cls == "res" else None
    parameters = {"width": p.get("w"), "length": length, "multiplier": dev["copies"], "pcell": p,
                  "netlist": dev["parsed"]}
    if "nf" in p:
        parameters["num_fingers"] = int(p["nf"])
    block = {"device_type": model, "device_class": cls,
             "spacing_key": f"{pdk_name}:{pdk['devices'][model]['ring'] or cls}",
             "block_id": dev["block_id"], "inst": dev["inst"], "hierarchy_path": hierarchy_map.get(dev["inst"], ""),
             "parameters": parameters, "variants": variants, "num_pins": len(dev["terminals"]),
             "generation_attempts": 1}
    if dev["sized"]["notes"]:
        block["notes"] = dev["sized"]["notes"]
    if not passive:
        block["unit_cell_w"], block["unit_cell_h"] = sw, sh
    return block


def _snap(v: float, step: float | None) -> float:
    return round(round(v / step) * step, _ROUND) if step else round(v, _ROUND)


class Backend:
    def __init__(self, pdk_name: str, params_paths=(), finger_split: str = "off"):
        self.finger_split = finger_split
        self.pdk_name, self.pdk = pdk_name, pcell.load_pdk(pdk_name)
        self.params = device_blocks._load_params(params_paths)
        self.technology = pdk_name
        self.generation_params = {"pdk": pdk_name, "params_files": [Path(p).name for p in params_paths]}

    def read(self, path: Path, instances: dict, top: str = "") -> tuple:
        top_ports, devices, hierarchy_map = read_devices(path, self.pdk, self.params, instances, top)
        if not devices:
            raise ValueError(f"No {self.pdk_name} devices found in {path.name}")
        devices, self.netlist_dummies = device_blocks.split_netlist_dummies(devices)
        if self.netlist_dummies:
            logger.info("Netlist dummies dropped: %s", [d["inst"] for d in self.netlist_dummies])
        self.top_ports = top_ports
        self.dnw_net = device_blocks.deep_n_well_net([d for d in devices if "error" not in d], top_ports, self.pdk)
        return top_ports, devices, hierarchy_map

    def resume(self, data: dict) -> None:
        self.dnw_net = data["dnw_net"]

    def blocks(self, devices: list, top_ports: list, hierarchy_map: dict, seed: int) -> tuple:
        return device_blocks.generate_blocks(devices, self.pdk, top_ports, hierarchy_map, self.pdk_name,
                                             self.finger_split, device_block=device_block)

    def random_size(self, devices: list, rng) -> dict:
        """One random MOS size for all `devices`: w, l, nf inside every MOS device's range, on the
        largest step; M in RANDOM_M. {} when no MOS is among them."""
        mos = [d for d in devices if "error" not in d and d["device_group"] != "passive"]
        if not mos:
            return {}
        entries = [pdk_cells.load_devices(self.pdk_name)["devices"][d["pdk_type"]] for d in mos]
        size = {}
        for k in ("w", "l", "nf"):
            ps = [next(p for p in e["params"] if p["name"] == k) for e in entries]
            lo, hi = max(p["range"][0] for p in ps), min(p["range"][1] for p in ps)
            if k == "nf":
                size[k] = rng.randint(int(lo), int(hi))
            else:
                step = max(p.get("step") or 0.0 for p in ps) or None
                size[k] = min(max(_snap(rng.uniform(lo, hi), step), lo), hi)
        size["m"] = rng.randint(*RANDOM_M)
        return size

    def resize(self, device: dict, size: dict) -> dict:
        if not size or "error" in device or device["device_group"] == "passive":
            return device
        model = device["pdk_type"]
        params = {**device["sized"]["params"], **{k: size[k] for k in ("w", "l", "nf")}}
        values = {**device_sizes.netlist_values(self.pdk_name, model, params),
                  device_sizes._form(self.pdk_name)["multiplier"][0].lower(): size["m"]}
        s = device_sizes.size(self.pdk_name, model, values)
        return dict(device, parsed=values, sized=s, copies=int(round(s["copies"] * device["hier_m"])))

    def structures(self, groups: list, blocks: list, sym_constraints: dict, top_ports: list,
                   placement_config: dict) -> tuple:
        """lib/device_blocks' structures (phase 4a): (groups, ids of the groups it cannot build)."""
        groups = device_blocks.add_structures(groups, blocks, sym_constraints, top_ports, self.pdk, self.dnw_net,
                                              self.finger_split)
        valid = {b["block_id"] for b in blocks if "error" not in b}
        return groups, [g["group_id"] for g in groups if g["topology_type"] != "passive_free"
                        and not g.get("matching_variants") and set(g["block_ids"]) & valid]

    def extras(self, instances: dict) -> dict:
        return {"netlist_dummies": self.netlist_dummies, "instances": instances,
                "top_ports": self.top_ports, "dnw_net": self.dnw_net}
