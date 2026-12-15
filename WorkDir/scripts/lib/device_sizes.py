"""
Netlist device -> layout params of the PDK's pCell -> footprint and pins. Nothing here knows a PDK:
per PDK it reads netlist_<pdk>.toml (the PDK's netlist form: scale, multiplier names, renames,
refused names, and how each netlist value follows from the layout params; szaboga1/ACDRC_ALDA
@ 416457b, github.com/szaboga1, szaboga1@fel.cvut.cz, Apache-2.0) and devices_<pdk>.json; the
geometry comes from pdk_cells.

size(pdk, name, values) -> {"device", "params", "copies", "notes", "footprint", "pins"}
netlist_values(pdk, device, params) -> {netlist name (lower case): value, netlist units}: the
    values that size() reads back as these layout params (random sizes, phase 2b)
    values: netlist values as spice_parser gives them (netlist units, any key case).
    params: the layout params in µm (size/count roles), on the pCell's grid; notes: netlist values
    the grid moved. Raises RefusedDevice for a name the PDK refuses or does not know, ValueError for
    values that do not fit the device.
"""
from __future__ import annotations

import fnmatch
import functools
import json
import math
import tomllib

import pdk_cells
import pdk_contacts
from log_setup import get_logger

# =============================================================================
# CONSTANTS
# =============================================================================
DEBUG = False
UM = 1e-6                   # layout params are in µm (devices_<pdk>.json "units")
DIGITS = 6                  # µm, as pdk_cells
REL_TOL = 1e-6              # a count read back from a size, a value against its range
DIM = {"length": 1, "area": 2, "count": 0}

logger = get_logger(__name__, DEBUG)

# =============================================================================
# ALGORITHM
# =============================================================================


class RefusedDevice(ValueError):
    pass


@functools.cache
def _form(pdk: str) -> dict:
    return tomllib.loads((pdk_cells.PDK_DIR / pdk / f"netlist_{pdk}.toml").read_text())


def _device(pdk: str, name: str) -> str:
    """Model device of a netlist name (case ignored): renamed, refused with the PDK's reason, or unknown."""
    form, devices = _form(pdk), pdk_cells.load_devices(pdk)["devices"]
    low = name.lower()
    for k, reason in form.get("refused", {}).items():
        if k.lower() == low:
            raise RefusedDevice(f"{name}: {reason}")
    for k, model in form.get("devices", {}).items():
        if k.lower() == low:
            return model
    for k in devices:
        if k.lower() == low:
            return k
    raise RefusedDevice(f"{name}: unknown to {pdk} (not in devices_{pdk}.json or netlist_{pdk}.toml)")


def _group(pdk: str, device: str) -> dict:
    return next((g for g in _form(pdk).get("parameters", []) if fnmatch.fnmatchcase(device, g["devices"])), {})


def _copies(pdk: str, name: str, values: dict) -> int:
    given = {k: values[k.lower()] for k in _form(pdk)["multiplier"] if values.get(k.lower()) is not None}
    if len(set(given.values())) > 1:
        raise ValueError(f"{name}: multipliers disagree ({', '.join(f'{k}={v:g}' for k, v in given.items())})")
    return round(next(iter(given.values()), 1))


def _x(q: dict, known: dict) -> float | None:
    """(size + add) * (count + plus) of a relation term, None while a part is unknown."""
    s, c = known.get(q["size"]), known.get(q["times"]) if "times" in q else 1
    if s is None or c is None:
        return None
    return (s + q.get("add", 0.0)) * (c + q.get("plus", 0))


def _forward(rel: dict, known: dict) -> float | None:
    """The netlist value (SI) a relation gives from the layout params (SI sizes, plain counts)."""
    f = rel["form"]
    if f == "same":
        return _x(rel["q"], known)
    x = _x(rel["x"], known)
    if f == "scale":
        return None if x is None else rel.get("a", 0.0) * x + rel.get("c", 0.0)
    y = _x(rel["y"], known)
    if x is None or y is None:
        return None
    return rel.get("a", 0.0) * x * y + rel.get("b", 0.0) * (x + y) + rel.get("c", 0.0)


def _solve_one(rel: dict, q: float, known: dict) -> dict:
    """The single unknown (size or count) of a relation; {} when it has another number of them."""
    f = rel["form"]
    term = rel["q"] if f == "same" else rel["x"]
    if f == "area" or "a" not in rel and f == "scale":
        return {}
    unknown = [k for k in (term["size"], term.get("times")) if k and k not in known]
    if len(unknown) != 1:
        return {}
    x = q if f == "same" else (q - rel.get("c", 0.0)) / rel["a"]
    if unknown[0] == term["size"]:
        return {term["size"]: x / (known.get(term.get("times"), 1) + term.get("plus", 0)) - term.get("add", 0.0)}
    return {term["times"]: x / (known[term["size"]] + term.get("add", 0.0)) - term.get("plus", 0)}


def _solve_pair(rels: list, qs: list, known: dict) -> dict:
    """Two relations, two unknowns: area a*x*y + b*(x+y) (x the smaller root), or two scale
    relations a*(size + add)*(count + plus) sharing size and count."""
    r1, r2 = rels
    if r1["form"] == r2["form"] == "area":
        p = s = None
        for r, q in zip(rels, qs):
            if r.get("a") and not r.get("b"):
                p = (q - r.get("c", 0.0)) / r["a"]
            elif r.get("b") and not r.get("a"):
                s = (q - r.get("c", 0.0)) / r["b"]
        if p is None or s is None or s * s < 4 * p * (1 - REL_TOL):
            raise ValueError(f"no w x l rectangle has {' and '.join(r['name'] for r in rels)} as given")
        d = math.sqrt(max(s * s - 4 * p, 0.0))
        return {r1["x"]["size"]: (s - d) / 2, r1["y"]["size"]: (s + d) / 2}
    t1, t2 = r1["x"], r2["x"]
    k = ((qs[0] - r1.get("c", 0.0)) / r1["a"]) / ((qs[1] - r2.get("c", 0.0)) / r2["a"])
    size = (k * t2.get("add", 0.0) - t1.get("add", 0.0)) / (1 - k)
    return {t1["size"]: size, t1["times"]: (qs[0] - r1.get("c", 0.0)) / r1["a"] / (size + t1.get("add", 0.0)) - t1.get("plus", 0)}


def _layout_params(pdk: str, device: str, group: dict, values: dict, scale: float) -> tuple[dict, dict]:
    """(known layout params: sizes in metres, counts plain; netlist values used, SI)."""
    entry = pdk_cells.load_devices(pdk)["devices"][device]
    dims = {n.lower(): DIM[d] for d in DIM for n in group.get(d, [])}
    model = {p["name"] for p in entry["params"]}
    known = {k: v * UM for k, v in entry["fixed"].items()}
    known |= {n: round(values[n.lower()]) for n in group.get("count", []) if n in model and values.get(n.lower()) is not None}
    rels, qs = [], []
    for rel in group.get("relations", []):
        v = values.get(rel["name"].lower())
        if v is not None:
            rels.append(rel)
            qs.append(v * scale ** dims.get(rel["name"].lower(), 1))
    defaults = {p["name"]: p["default"] for p in entry["params"] if p["role"] == "count"}
    todo = list(zip(rels, qs))
    while todo:
        progress = False
        for r, q in todo:
            s = _solve_one(r, q, known)
            known |= s
            progress |= bool(s)
        todo = [(r, q) for r, q in todo if _forward(r, known) is None]
        if progress or not todo:
            continue
        unknown = {k for r, _ in todo for t in ((r["q"],) if r["form"] == "same" else (r["x"], r.get("y", r["x"])))
                   for k in (t["size"], t.get("times")) if k and k not in known}
        if len(todo) == 2 and len(unknown) == 2:
            known |= _solve_pair([r for r, _ in todo], [q for _, q in todo], known)
        elif unknown & defaults.keys():         # a count the netlist does not give (a varactor's nf)
            known |= {k: defaults[k] for k in unknown & defaults.keys()}
        else:
            raise ValueError(f"{device}: cannot read {', '.join(r['name'] for r, _ in todo)} back")
    return known, dict(zip((r["name"] for r in rels), qs))


@functools.cache
def _alda_layout(pdk: str, device: str) -> dict:
    """The layout params alda_<pdk>.json draws the device with (its class's, then its own): the
    gap scans (pdk_gaps.device) measured the device with them."""
    a = json.loads((pdk_cells.PDK_DIR / pdk / f"alda_{pdk}.json").read_text())
    d = a["devices"][device]
    return {**a["classes"][d["class"]]["params"], **d.get("params", {})}


def _on_grid(device: str, entry: dict, known: dict, layout: dict) -> dict:
    """Layout params in µm: solved ones on the pCell's step and checked against its range, the rest
    (options too) as alda draws them (layout), else at their defaults."""
    out = {}
    for p in entry["params"]:
        n = p["name"]
        if p["role"] not in ("size", "count"):
            if n in layout:
                out[n] = layout[n]
            continue
        if n not in known:
            out[n] = layout.get(n, p["default"])
            continue
        if p["role"] == "count":
            v = known[n]
            if abs(v - round(v)) > REL_TOL * max(1.0, abs(v)):
                raise ValueError(f"{device}: {n} = {v:g} is not a whole number")
            v = round(v)
        else:
            step = p.get("step")
            v = known[n] / UM
            v = round(round(v / step) * step, DIGITS) if step else round(v, DIGITS)
        lo, hi = p["range"]
        if not lo * (1 - REL_TOL) <= v <= hi * (1 + REL_TOL):
            raise ValueError(f"{device}: {n} = {v:g} µm outside the pCell's range {lo:g}..{hi:g}")
        out[n] = v
    return out


@functools.cache
def _geometry(pdk: str, device: str, params: tuple) -> tuple:
    """(footprint, pins, (bottom, top) of the alda channel layer or None): the pCell with its gate
    landings (lib/pdk_contacts)."""
    g = pdk_contacts.geometry(pdk, device, dict(params))
    a = json.loads((pdk_cells.PDK_DIR / pdk / f"alda_{pdk}.json").read_text())
    li = g["layout"].find_layer(*pdk_cells._layermap(pdk)[f"{a['channel_layer']} drawing"])
    b = g["cell"].dbbox_per_layer(li) if li is not None else None
    channel = (round(b.bottom, DIGITS), round(b.top, DIGITS)) if b and not b.empty() else None
    return g["footprint"], g["pins"], channel


def _back(entry: dict, params: dict) -> dict:
    """Layout params as the relations take them: sizes in metres, counts plain, fixed values too."""
    back = {k: v * UM for k, v in params.items() if any(p["name"] == k and p["role"] == "size" for p in entry["params"])}
    return back | {k: v for k, v in params.items() if k not in back} | {k: v * UM for k, v in entry["fixed"].items()}


def netlist_values(pdk: str, device: str, params: dict) -> dict:
    entry = pdk_cells.load_devices(pdk)["devices"][device]
    group, scale = _group(pdk, device), _form(pdk)["scale"]
    dims = {n.lower(): DIM[d] for d in DIM for n in group.get(d, [])}
    back = _back(entry, params)
    out = {n.lower(): params[n] for n in group.get("count", []) if n in params}
    for rel in group.get("relations", []):
        q = _forward(rel, back)
        if q is not None:
            out[rel["name"].lower()] = q / scale ** dims.get(rel["name"].lower(), 1)
    return out


def size(pdk: str, name: str, values: dict) -> dict:
    values = {k.lower(): v for k, v in values.items()}
    device = _device(pdk, name)
    entry = pdk_cells.load_devices(pdk)["devices"][device]
    group, scale = _group(pdk, device), _form(pdk)["scale"]
    known, used = _layout_params(pdk, device, group, values, scale)
    params = _on_grid(device, entry, known, _alda_layout(pdk, device))
    back = _back(entry, params)
    dims = {n.lower(): DIM[d] for d in DIM for n in group.get(d, [])}
    notes = []
    for rel in group.get("relations", []):
        if rel["name"] in used:
            q, new = used[rel["name"]], _forward(rel, back)
            if abs(new - q) > REL_TOL * abs(q):
                s = scale ** dims.get(rel["name"].lower(), 1)
                notes.append(f"{rel['name']} {q / s:.6g} -> {new / s:.6g} (on the pCell's grid)")
    fp, pins, _ = _geometry(pdk, device, tuple(sorted(params.items())))
    logger.debug("%s %s -> %s %s", pdk, name, device, params)
    return {"device": device, "params": params, "copies": _copies(pdk, name, values), "notes": notes,
            "footprint": fp, "pins": pins}
