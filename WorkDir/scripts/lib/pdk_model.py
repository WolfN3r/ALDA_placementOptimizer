"""
One loader for a PDK of the pCell model (plan pce_model_devices.md, §7 Q3): devices_<pdk>.json
(szaboga1's model structure), alda_<pdk>.json (our additions) and gaps_<pdk>.json (pdk_gaps scans)
merged into one PDK dict, read by pcell, spacing, structure_placer and block_router.
Phase 3d: classes, groups, rings, gaps; footprint and pins come with phase 2b.

load(pdk) -> {"pdk", "source": "pce", "grid", "devices", "guard_rings", "structure_gap", "block_gap",
              "intrinsic_violations", "routing", "tracks", "layout_policy", "channel_layer", "export_layers"}
  devices[m]: class, device_group, ring, merge_layers ([layer, datatype]), clearance + gap (ringed),
      terminals (the engine's names, alda terminal_names), pdk_terminals {engine name: PDK name},
      pin_groups {group: [engine names]} (alda pin_groups, else one group per terminal)
  guard_rings[kind]: generator "pdk_rings", grw_min, tap_inset (implant enclosure of the tap),
      fill [{name, layer, enclosure}], footprint (tap band + implant, linear in IW, IL, GRW), for_class
  guard_rings[frame] (deep n-well frames): generator "pdk_rings", grw_min, frame {around, hole,
      margin, inset, wall} (pdk_rings.frame_spec; read by structure_placer.compose_wells)
  structure_gap / block_gap: the scans, "min" raised to the hand floor (structure_gap_min, "floor")
  routing {layers {met1..met5: gds, pin, label, blockage, width, space}, vias {via1, via2: gds, cut,
      below, above, enc_below, enc_above [short, long], space}}, tracks {layer, width, space, pitch},
      layout_policy, channel_layer ([layer, datatype]): alda routing / tracks / layout_policy with
      the rule IDs read (phase 4a; the shape block_router and structure_placer read)
  export_layers {annotation, blockage}: export_gds's non-mask layers (phase 4c)
"""
from __future__ import annotations

import functools
import json

import pdk_cells
import pdk_gaps
import pdk_rings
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


def _ring(pdk: str, kind: str, classes: dict) -> dict:
    r = pdk_rings._recipes(pdk)[kind]
    lmap = pdk_cells._layermap(pdk)
    ti = pdk_rings._v(pdk, r["implant"][1])
    return {"generator": "pdk_rings", "grw_min": pdk_rings.grw_min(pdk, kind), "tap_inset": ti,
            "fill": [{"name": n, "layer": list(lmap[f"{n} drawing"]), "enclosure": pdk_rings._v(pdk, e)}
                     for n, e in r["fills"]],
            "footprint": {"w": {"1": 2 * ti, "IW": 1.0, "GRW": 2.0}, "h": {"1": 2 * ti, "IL": 1.0, "GRW": 2.0},
                          "x0": {"1": -ti, "GRW": -1.0}, "y0": {"1": -ti, "GRW": -1.0}},
            "for_class": [c for c, v in classes.items() if v.get("ring") == kind]}


def _frame(pdk: str, kind: str) -> dict:
    s = pdk_rings.frame_spec(pdk, kind)
    return {"generator": "pdk_rings", "grw_min": s["grw"], "for_class": [],
            "frame": {k: s[k] for k in ("around", "hole", "margin", "inset", "wall")}}


def _floored(scans: dict, floors: dict) -> dict:
    by_pair = {frozenset(k.split("|")): v for k, v in floors.items()}
    out = {}
    for k, r in scans.items():
        f = by_pair.get(frozenset(k.split("|")))
        out[k] = {**r, "min": max(r["min"], f), "floor": f} if f is not None else r
    return out


def _rule(pdk: str, rid: str):
    """A rule's value: a spacing table's default, an opposite extension as [short, long]."""
    c = next(c for c in pdk_rules._rules(pdk) if c["ID"] == rid)
    v = c["value"]
    if c["defName"] == "minOppExtension":
        return sorted(v)
    return v[0][1] if isinstance(v, list) else v


def _routing(pdk: str, r: dict) -> dict:
    lmap, pur = pdk_cells._layermap(pdk), r["purposes"]
    layers = {k: {**{p: list(lmap[f"{l['layer']} {pur[p]}"]) for p in ("gds", "pin", "label", "blockage")},
                  "width": _rule(pdk, l["width"]), "space": _rule(pdk, l["space"])}
              for k, l in r["layers"].items()}
    vias = {k: {"gds": list(lmap[f"{v['layer']} drawing"]), "cut": _rule(pdk, v["cut"]), "below": v["below"],
                "above": v["above"], "enc_below": _rule(pdk, v["enc_below"]), "enc_above": _rule(pdk, v["enc_above"]),
                **({"space": _rule(pdk, v["space"])} if "space" in v else {})}
            for k, v in r["vias"].items()}
    return {"layers": layers, "vias": vias}


@functools.cache
def load(pdk: str) -> dict:
    alda = pdk_gaps._alda(pdk)
    gaps = json.loads((pdk_cells.PDK_DIR / pdk / f"gaps_{pdk}.json").read_text())
    lmap = pdk_cells._layermap(pdk)
    devices = {}
    for m in pdk_cells.load_devices(pdk)["devices"]:
        d = alda["devices"][m]
        names = alda["terminal_names"].get(d["class"], {})
        terms = {names.get(t, t): t for t in pdk_cells.load_devices(pdk)["devices"][m]["terminals"]}
        devices[m] = {"class": d["class"], "device_group": d["device_group"], "ring": pdk_gaps.ring_of(pdk, m),
                      "terminals": list(terms), "pdk_terminals": terms,
                      "pin_groups": alda["pin_groups"].get(d["class"], {t: [t] for t in terms}),
                      "merge_layers": [list(lmap[f"{n} drawing"]) for n in d.get("merge_layers", [])],
                      **({"series": d["series"]} if "series" in d else {}),
                      **gaps["devices"].get(m, {})}
    floors = alda["structure_gap_min"]
    routing = _routing(pdk, alda["routing"])
    tl = routing["layers"][alda["tracks"]["layer"]]
    tracks = {"layer": tl["gds"], "width": tl["width"], "space": tl["space"],
              "pitch": round(tl["width"] + tl["space"], 6)}
    policy = {k: v["value"] if isinstance(v, dict) else v for k, v in alda["layout_policy"].items()}
    return {"pdk": pdk, "source": "pce", "grid": pdk_gaps._grid(pdk), "devices": devices,
            "guard_rings": {**{k: _ring(pdk, k, alda["classes"]) for k in pdk_rings.kinds(pdk)},
                            **{k: _frame(pdk, k) for k in pdk_rings.frames(pdk)}},
            "structure_gap": _floored(gaps["structure_gap"], floors),
            "block_gap": _floored(gaps["block_gap"], floors),
            "intrinsic_violations": gaps["intrinsic"], "routing": routing, "tracks": tracks,
            "layout_policy": policy, "channel_layer": list(lmap[f"{alda['channel_layer']} drawing"]),
            "export_layers": alda["export_layers"]}
