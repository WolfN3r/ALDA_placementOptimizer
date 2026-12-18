"""
Spacing of a PDK found by scanning (plan pce_model_devices.md phase 3c): devices drawn by the PDK's
own pCells (pdk_cells), rings by pdk_rings, every fixture checked by pdk_rules — all on the host,
no DRC deck, no Docker. Same scans and the same min semantics as WorkDir/pdk/characterize_pdk.py:

  gate_contact  dy of the gate landings (lib/pdk_contacts; every device below is drawn with them)
  clearance  device to its ring, per side
  gap        two copies of a device in one ring: x (r0 r0, implants merged over the row),
             x_routed (MOS: a via on every S/D column), y per (lower, upper) orientation pair
  structure_gap / block_gap   between structures (a class sample in its ring at its clearances, or a
             bare ringless class sample); block_gap with a wire along each ringed structure's edge;
             every side pair that can face (FACING), the largest kept

A scan samples every COARSE step, then every grid step between two samples whose pass/fail differ;
min = smallest sample from which every larger one passes. Rules a model breaks on its own (alone in
a generous ring, or bare) are ignored in every fixture holding that model.
Inputs: alda_<pdk>.json (classes, devices, rings, sd_via, block_edge, structure_gap_range).

characterize(pdk) -> {"devices", "structure_gap", "block_gap", "errors"}
                     (+ "intrinsic": {model: rules it breaks alone})
CLI: .venv/bin/python WorkDir/scripts/lib/pdk_gaps.py <pdk> ...  writes WorkDir/pdk/<pdk>/gaps_<pdk>.json
     (generated, read by pdk_model; re-run when rules, rings or alda_<pdk>.json change)
"""
from __future__ import annotations

import functools
import itertools
import json
import math

import klayout.db as pya

import pdk_cells
import pdk_contacts
import pdk_rings
import pdk_rules
from log_setup import get_logger

# =============================================================================
# CONSTANTS
# =============================================================================
DEBUG = False
DBU = 0.001
COARSE = 0.05                   # µm, first pass; the second refines to the PDK grid
GENEROUS = 2.0                  # µm for every distance not under test
RANGE_CLEARANCE = (-0.30, GENEROUS)
RANGE_DEVICE_GAP = (-1.00, GENEROUS)
SIDES = ("left", "right", "bottom", "top")
ORIENT = {"r0": 0, "r90": 1, "r180": 2, "r270": 3, "m0": 4, "m45": 5, "m90": 6, "m135": 7}
Y_PAIRS = (("r0", "r0"), ("r0", "r180"), ("m0", "r0"))     # (lower, upper) row orientations
# structure gaps: (axis, a, b) with each structure as drawn or mirrored across the axis (m90: x flipped)
FACING = tuple(("x", oa, ob) for oa in ("r0", "m90") for ob in ("r0", "m90")) + \
    tuple(("y", oa, ob) for oa in ("r0", "m0") for ob in ("r0", "m0"))
EPS = 1e-9
SIZE_STEPS = 8                  # clearance samples: sample size + 0..7 grid steps (pCell rounding, OPEN-064)

logger = get_logger(__name__, DEBUG)

# =============================================================================
# ALGORITHM
# =============================================================================

# --- scan ---------------------------------------------------------------------------------------


def _frange(lo: float, hi: float, step: float, grid: float) -> list:
    n = int(math.floor((hi - lo) / step + EPS))
    return [round(round((lo + i * step) / grid) * grid, 6) for i in range(n + 1)]


def summarize(samples: dict) -> dict:
    vs = sorted(samples)
    if samples[vs[-1]]:
        return {"error": f"fails even at {vs[-1]}: {sorted(samples[vs[-1]])}"}
    m = vs[-1]
    for v in reversed(vs):
        if samples[v]:
            break
        m = v
    intervals, start, prev = [], None, None
    for v in vs:
        if not samples[v]:
            start = v if start is None else start
            prev = v
        elif start is not None:
            intervals.append([start, prev])
            start = None
    if start is not None:
        intervals.append([start, prev])
    first_fail = next((sorted(samples[v]) for v in reversed(vs) if samples[v]), [])
    return {"min": m, "pass_intervals": intervals, "limited_by": first_fail}


def scan(lo: float, hi: float, check, grid: float, coarse: float = COARSE) -> dict:
    samples = {v: check(v) for v in _frange(lo, hi, coarse, grid)}
    vs = sorted(samples)
    for a, b in zip(vs, vs[1:]):
        if bool(samples[a]) != bool(samples[b]):
            for v in _frange(a, b, grid, grid)[1:-1]:
                samples[v] = check(v)
    return summarize(samples)


# --- inputs -------------------------------------------------------------------------------------


@functools.cache
def _alda(pdk: str) -> dict:
    return json.loads((pdk_cells.PDK_DIR / pdk / f"alda_{pdk}.json").read_text())


def _grid(pdk: str) -> float:
    return pdk_rules._tech(pdk)["grid"]


def _rule(pdk: str, rid: str):
    return next(c["value"] for c in pdk_rules._rules(pdk) if c["ID"] == rid)


def _class(pdk: str, model: str) -> dict:
    return _alda(pdk)["classes"][_alda(pdk)["devices"][model]["class"]]


def ring_of(pdk: str, model: str) -> str | None:
    return _alda(pdk)["devices"][model].get("ring") or _class(pdk, model).get("ring")


@functools.cache
def _sample(pdk: str, model: str) -> dict:
    return {**_class(pdk, model)["params"], **_alda(pdk)["devices"][model].get("params", {})}


def _straps(pdk: str, g: dict):
    """The via-above metal (sd_via pads[-1]) as a strap over every S/D pin; returns its shapes."""
    sh = g["cell"].shapes(g["layout"].layer(*pdk_cells._layermap(pdk)[f"{_alda(pdk)['sd_via']['pads'][-1][0]} drawing"]))
    for t in ("S", "D"):
        for _, r in g["pins"].get(t, []):
            sh.insert(pya.DBox(*r))
    return sh


def _router_metal(pdk: str, model: str, g: dict) -> None:
    """What the in-block router (lib/block_router) puts on a MOS: the S/D straps, and a via landing of the
    same metal (long side along x) on every gate pin, at the pin's bottom edge."""
    sv = _alda(pdk)["sd_via"]
    sh = _straps(pdk, g)
    h = _rule(pdk, sv["cut_size"]) / 2
    ey, ex = sorted(_rule(pdk, sv["pads"][-1][1]))
    for _, r in g["pins"].get(pdk_contacts.recipe(pdk, model)["terminal"], []):
        cx = (r[0] + r[2]) / 2           # the router's pad-row track may sit low on the pad: at its bottom edge
        sh.insert(pya.DBox(cx - h - ex, r[1], cx + h + ex, r[1] + 2 * (h + ey)))


def _gate_contact_scan(pdk: str, model: str, params: dict) -> dict:
    """Rules the bare pCell with its S/D straps does not break; the router's metal on the landings too
    (gf180: M2.2a 0.28 is wider than M1.2a 0.23 between the S/D strap and the gate's via landing)."""
    bare = pdk_cells.device_geometry(pdk, model, params)
    _straps(pdk, bare)
    base = frozenset(_hits(pdk, bare["layout"], bare["cell"]))

    def check(v):
        g = pdk_contacts.geometry(pdk, model, params, v)
        _router_metal(pdk, model, g)
        return _hits(pdk, g["layout"], g["cell"], base)
    return scan(*RANGE_CLEARANCE, check, _grid(pdk))


@functools.cache
def gate_contact(pdk: str, model: str) -> dict:
    """Scan of dy (finger end to gate contact, lib/pdk_contacts): rules the bare pCell does not break,
    at the sample size and with each of the recipe's scan_min sets at its minimum and two fingers (a short
    finger brings the pad next to the S/D metal, a narrow one the S/D metal closer to the finger end);
    the largest minimum."""
    entry = pdk_cells.load_devices(pdk)["devices"][model]
    rs = [_gate_contact_scan(pdk, model, _sample(pdk, model))]
    for low in pdk_contacts.recipe(pdk, model)["scan_min"]:
        small = {**_sample(pdk, model), **{p["name"]: p["range"][0] for p in entry["params"] if p["name"] in low},
                 "nf": 2}
        rs.append(_gate_contact_scan(pdk, model, small))
    bad = [r for r in rs if "min" not in r]
    return bad[0] if bad else max(rs, key=lambda r: r["min"])


@functools.cache
def device(pdk: str, model: str, steps: int = 0) -> tuple:
    """(layout, cell) of the model at its sample size, with its gate landings (scanned dy); steps: every
    float size param that many grid steps larger."""
    dy = None
    if pdk_contacts.recipe(pdk, model):
        r = gate_contact(pdk, model)
        if "min" not in r:
            raise RuntimeError(f"{pdk} {model} gate_contact: {r['error']}")
        dy = r["min"]
    params = _sample(pdk, model)
    if steps:
        params = {k: round(v + steps * _grid(pdk), 6) if isinstance(v, float) else v for k, v in params.items()}
    g = pdk_contacts.geometry(pdk, model, params, dy) if dy is not None else \
        pdk_cells.device_geometry(pdk, model, params)
    return g["layout"], g["cell"]


def _ring_sample(pdk: str, ring: str) -> str:
    a = _alda(pdk)
    if "sample" in a["rings"]["kinds"][ring]:
        return a["rings"]["kinds"][ring]["sample"]
    return next(c["sample"] for c in a["classes"].values() if c.get("ring") == ring)


def structures(pdk: str) -> list:
    """Ring kinds (their sample inside), the deep n-well frames, then the classes without a ring (pairs
    in this order; structure_gap_all measures every side pair of them)."""
    a = _alda(pdk)
    return pdk_rings.kinds(pdk) + pdk_rings.frames(pdk) + [c for c, v in a["classes"].items() if not v.get("ring")]


# --- fixtures -----------------------------------------------------------------------------------


class _Fx:
    """One fixture layout; source cells copied in once each."""

    def __init__(self):
        self.ly = pya.Layout()
        self.ly.dbu = DBU
        self.top = self.ly.create_cell("TOP")
        self._copies: dict = {}
        self.models: set = set()

    def place(self, src: tuple, x: float, y: float, orient: str = "r0") -> pya.DBox:
        """Insert src (layout, cell) so its transformed bbox has its lower-left corner at (x, y)."""
        key = id(src[1])
        if key not in self._copies:
            c = self.ly.create_cell(f"C{len(self._copies)}")
            c.copy_tree(src[1])
            self._copies[key] = c
        c = self._copies[key]
        code = ORIENT[orient]
        bb = c.dbbox().transformed(pya.DTrans(code % 4, code >= 4, 0.0, 0.0))
        self.top.insert(pya.DCellInstArray(c.cell_index(), pya.DTrans(code % 4, code >= 4, x - bb.left, y - bb.bottom)))
        return pya.DBox(x, y, x + bb.width(), y + bb.height())

    def device(self, pdk: str, model: str, x: float, y: float, orient: str = "r0") -> pya.DBox:
        self.models.add(model)
        return self.place(device(pdk, model), x, y, orient)

    def shapes(self, pdk: str, name: str) -> pya.Shapes:
        return self.top.shapes(self.ly.layer(*pdk_cells._layermap(pdk)[f"{name} drawing"]))

    def region(self, pdk: str, name: str) -> pya.Region:
        li = self.ly.find_layer(*pdk_cells._layermap(pdk)[f"{name} drawing"])
        return pya.Region(self.top.begin_shapes_rec(li)) if li is not None else pya.Region()


def _ring(fx: _Fx, pdk: str, kind: str, content: pya.DBox, clr: dict) -> None:
    pdk_rings.draw(pdk, kind, (content.left - clr["left"], content.bottom - clr["bottom"],
                               content.right + clr["right"], content.top + clr["top"]), fx.ly, fx.top)


def _generous() -> dict:
    return {s: GENEROUS for s in SIDES}


def _merge_fill(fx: _Fx, pdk: str, model: str, row: pya.DBox) -> None:
    """One rectangle per merge layer over the devices inside the row."""
    clip = pya.Region(row.to_itype(DBU))
    for name in _alda(pdk)["devices"][model].get("merge_layers", []):
        b = (fx.region(pdk, name) & clip).bbox()
        if not b.empty():
            fx.shapes(pdk, name).insert(b.to_dtype(DBU))


def _sd_vias(fx: _Fx, pdk: str, model: str, at: pya.DBox) -> None:
    """A via (cut + pads) centred on every S/D column of the device placed with its bbox at `at`."""
    sv = _alda(pdk)["sd_via"]
    ly, cell = device(pdk, model)
    lmap = pdk_cells._layermap(pdk)

    def reg(name):
        li = ly.find_layer(*lmap[f"{name} drawing"])
        return pya.Region(cell.begin_shapes_rec(li)) if li is not None else pya.Region()

    cols = reg(sv["column"]).merged() & reg(sv["over"])
    shift = pya.DVector(at.left - cell.dbbox().left, at.bottom - cell.dbbox().bottom)
    h = _rule(pdk, sv["cut_size"]) / 2
    for poly in cols.each():
        c = poly.bbox().to_dtype(ly.dbu).center() + shift
        fx.shapes(pdk, sv["cut"]).insert(pya.DBox(c.x - h, c.y - h, c.x + h, c.y + h))
        for name, rid in sv["pads"]:
            ex, ey = sorted(_rule(pdk, rid))
            fx.shapes(pdk, name).insert(pya.DBox(c.x - h - ex, c.y - h - ey, c.x + h + ex, c.y + h + ey))


def alone_fixture(pdk: str, model: str, steps: int = 0) -> tuple:
    fx = _Fx()
    fx.models.add(model)
    b = fx.place(device(pdk, model, steps), 0.0, 0.0)
    if ring_of(pdk, model):
        _ring(fx, pdk, ring_of(pdk, model), b, _generous())
    return fx.ly, fx.top


def _ring_fixture(pdk: str, model: str, clr: dict) -> _Fx:
    fx = _Fx()
    _ring(fx, pdk, ring_of(pdk, model), fx.device(pdk, model, 0.0, 0.0), clr)
    return fx


def _pair(pdk: str, model: str, axis: str, oa: str, ob: str, gap: float, routed: bool = False) -> _Fx:
    fx = _Fx()
    b1 = fx.device(pdk, model, 0.0, 0.0, oa)
    if axis == "x":
        b2 = fx.device(pdk, model, b1.right + gap, 0.0, ob)
        _merge_fill(fx, pdk, model, b1 + b2)
        if routed:
            _sd_vias(fx, pdk, model, b1)
            _sd_vias(fx, pdk, model, b2)
    else:
        b2 = fx.device(pdk, model, 0.0, b1.top + gap, ob)
    if ring_of(pdk, model):
        _ring(fx, pdk, ring_of(pdk, model), b1 + b2, _generous())
    return fx


def pair_fixture(pdk: str, model: str, axis: str, oa: str, ob: str, gap: float) -> tuple:
    fx = _pair(pdk, model, axis, oa, ob, gap)
    return fx.ly, fx.top


def _frame(pdk: str, kind: str, n: int) -> _Fx:
    """n structures of the frame's `around` ring side by side in one frame, as compose_wells sets them."""
    s = pdk_rings.frame_spec(pdk, kind)
    src, models = _structure(pdk, s["around"], False)
    fx = _Fx()
    fx.models |= models
    step = s["wall"] + 2 * s["hole"]
    parts = []
    for _ in range(n):
        parts.append(fx.place(src, parts[-1].right + step if parts else 0.0, 0.0))
    _frame_around(fx, pdk, kind, parts)
    return fx


def _frame_around(fx: _Fx, pdk: str, kind: str, parts: list) -> None:
    """The frame around part boxes (one row, placed as compose_wells places them)."""
    s = pdk_rings.frame_spec(pdk, kind)
    h, e = s["hole"], s["margin"] + s["hole"] - s["inset"]
    b = parts[0] + parts[-1]
    pdk_rings.draw_frame(pdk, kind, (b.left - e, b.bottom - e, b.right + e, b.top + e),
                         [(p.left - h, p.bottom - h, p.right + h, p.top + h) for p in parts], fx.ly, fx.top, s["grw"])


def _frame_of(pdk: str, ring: str) -> str | None:
    return next((f for f in pdk_rings.frames(pdk) if pdk_rings.frame_spec(pdk, f)["around"] == ring), None)


def frame_fixture(pdk: str, kind: str, n: int) -> tuple:
    fx = _frame(pdk, kind, n)
    return fx.ly, fx.top


@functools.cache
def _structure(pdk: str, name: str, edge: bool) -> tuple:
    """((layout, cell), models inside): a class sample in its ring at its clearances, a frame around
    one such ring, or a bare sample."""
    fx = _Fx()
    if name in pdk_rings.frames(pdk):
        fx = _frame(pdk, name, 1)
    elif name in pdk_rings.kinds(pdk):
        model = _ring_sample(pdk, name)
        b = fx.device(pdk, model, 0.0, 0.0)
        _ring(fx, pdk, name, b, _clearance_mins(pdk, model))
    else:
        fx.device(pdk, _alda(pdk)["classes"][name]["sample"], 0.0, 0.0)
    if edge and (name in pdk_rings.kinds(pdk) or name in pdk_rings.frames(pdk)):
        e = _alda(pdk)["block_edge"]
        w = _rule(pdk, e["width"])
        bb = fx.top.dbbox()
        fx.shapes(pdk, e["layer"]).insert(pya.Region(bb.to_itype(DBU)) - pya.Region(bb.enlarged(-w, -w).to_itype(DBU)))
    return (fx.ly, fx.top), frozenset(fx.models)


def struct_fixture(pdk: str, sa: str, sb: str | None, gap: float, edge: bool = False) -> tuple:
    fx = _Fx()
    a = fx.place(_structure(pdk, sa, edge)[0], 0.0, 0.0)
    if sb is not None:
        fx.place(_structure(pdk, sb, edge)[0], a.right + gap, 0.0)
    return fx.ly, fx.top


# --- checks -------------------------------------------------------------------------------------


def _hits(pdk: str, ly: pya.Layout, cell: pya.Cell, ignore: frozenset = frozenset()) -> set:
    return {k for k, n in pdk_rules.violations(pdk, ly, cell).items() if n} - ignore


@functools.cache
def intrinsic(pdk: str, model: str, steps: int = 0) -> frozenset:
    """Rules the model breaks on its own (in a generous ring, or bare); steps as device()."""
    return frozenset(_hits(pdk, *alone_fixture(pdk, model, steps)))


def _ignore(pdk: str, models) -> frozenset:
    return frozenset().union(*(intrinsic(pdk, m) for m in models))


def structure_gap(pdk: str, a: tuple, b: tuple, lo: float, hi: float, ignore: frozenset = frozenset()) -> dict:
    def check(v):
        fx = _Fx()
        r = fx.place(a, 0.0, 0.0)
        fx.place(b, r.right + v, 0.0)
        return _hits(pdk, fx.ly, fx.top, ignore)
    return scan(lo, hi, check, _grid(pdk))


def structure_gap_all(pdk: str, a: tuple, b: tuple, lo: float, hi: float, ignore: frozenset = frozenset()) -> dict:
    """Every side pair that can face (101 mirrors blocks): b right of a and b above a, each of them as
    drawn or mirrored across that axis; the largest min, "facing" names its pair (user 2026-12-15:
    sky130 MIM caps on their narrow met3 sides broke capm.2a in y)."""
    out = []
    for axis, oa, ob in FACING:
        def check(v, axis=axis, oa=oa, ob=ob):
            fx = _Fx()
            r = fx.place(a, 0.0, 0.0, oa)
            fx.place(b, r.right + v, 0.0, ob) if axis == "x" else fx.place(b, 0.0, r.top + v, ob)
            return _hits(pdk, fx.ly, fx.top, ignore)
        out.append({**scan(lo, hi, check, _grid(pdk)), "facing": f"{axis} {oa} {ob}"})
    bad = [r for r in out if "min" not in r]
    return bad[0] if bad else max(out, key=lambda r: r["min"])


def clearance(pdk: str, kind: str, dev: tuple, side: str, lo: float, hi: float,
              ignore: frozenset = frozenset(), frame: str | None = None) -> dict:
    """frame: the ring sits in this deep n-well frame (rules inside a deep n-well differ, gf180 NP.3bi)."""
    def check(v):
        fx = _Fx()
        _ring(fx, pdk, kind, fx.place(dev, 0.0, 0.0), {**_generous(), side: v})
        if frame:
            _frame_around(fx, pdk, frame, [fx.top.dbbox()])
        return _hits(pdk, fx.ly, fx.top, ignore)
    return scan(lo, hi, check, _grid(pdk))


@functools.cache
def _clearance_scans(pdk: str, model: str) -> dict:
    """Per side; an NMOS whose ring a deep n-well frame goes around is scanned in that frame too and
    keeps the larger minimum (user 2026-12-14: one clearance for both). Scanned at the sample size and
    up to SIZE_STEPS - 1 grid steps larger, the largest minimum kept (user 2026-12-18, OPEN-064: the
    pCells round their implants to the grid by size, res_xhigh_po psdm 0.085 instead of 0.09 inside the
    cell about every 0.04 µm of len)."""
    ring = ring_of(pdk, model)
    frame = _frame_of(pdk, ring) if _alda(pdk)["devices"][model]["class"] == "nmos" else None
    out = {}
    for s in SIDES:
        r = None
        for k in range(SIZE_STEPS):
            dev, ign = device(pdk, model, k), intrinsic(pdk, model) | intrinsic(pdk, model, k)
            q = clearance(pdk, ring, dev, s, *RANGE_CLEARANCE, ign)
            if frame and "min" in q:
                f = clearance(pdk, ring, dev, s, *RANGE_CLEARANCE, ign, frame)
                if "min" not in f or f["min"] > q["min"]:
                    q = {**f, "framed": frame}
            if r is None or ("min" in r and ("min" not in q or q["min"] > r["min"])):
                r = q
        out[s] = r
    return out


def _clearance_mins(pdk: str, model: str) -> dict:
    out = {}
    for s, r in _clearance_scans(pdk, model).items():
        if "min" not in r:
            raise RuntimeError(f"{pdk} {model} clearance {s}: {r['error']}")
        out[s] = r["min"]
    return out


def _gap_scan(pdk: str, model: str, axis: str, oa: str, ob: str, routed: bool = False) -> dict:
    ign = intrinsic(pdk, model)
    return scan(*RANGE_DEVICE_GAP, lambda v: _hits(pdk, *(lambda f: (f.ly, f.top))(
        _pair(pdk, model, axis, oa, ob, v, routed)), ign), _grid(pdk))


def characterize(pdk: str) -> dict:
    a = _alda(pdk)
    out: dict = {"devices": {}, "structure_gap": {}, "block_gap": {}, "errors": []}

    def take(key: str, r: dict):
        if "min" not in r:
            out["errors"].append(f"{key}: {r['error']}")
            return None
        return r["min"]

    for model in a["devices"]:
        landing = {"gate_contact": take(f"{model}/gate_contact", gate_contact(pdk, model))} \
            if pdk_contacts.recipe(pdk, model) else {}
        if not ring_of(pdk, model):
            if landing:
                out["devices"][model] = landing
            continue
        d = {**landing,
             "clearance": {s: take(f"{model}/clearance/{s}", r) for s, r in _clearance_scans(pdk, model).items()},
             "gap": {"x": take(f"{model}/gap/x", _gap_scan(pdk, model, "x", "r0", "r0")),
                     "y": {f"{oa}_{ob}": take(f"{model}/gap/y/{oa}_{ob}", _gap_scan(pdk, model, "y", oa, ob))
                           for oa, ob in Y_PAIRS}}}
        if a["devices"][model]["class"] in a["sd_via"]["for_class"]:
            d["gap"]["x_routed"] = take(f"{model}/gap/x_routed", _gap_scan(pdk, model, "x", "r0", "r0", routed=True))
        out["devices"][model] = d
        logger.info("%s %s: %s", pdk, model, d)

    lo, hi = a["structure_gap_range"]
    names = structures(pdk)
    rings = set(pdk_rings.kinds(pdk)) | set(pdk_rings.frames(pdk))
    for sa, sb in itertools.combinations_with_replacement(names, 2):
        for sec, edge in (("structure_gap", False), ("block_gap", True)):
            if edge and not ({sa, sb} & rings):
                continue
            (ca, ma), (cb, mb) = _structure(pdk, sa, edge), _structure(pdk, sb, edge)
            r = structure_gap_all(pdk, ca, cb, lo, hi, _ignore(pdk, ma | mb))
            out[sec][f"{sa}|{sb}"] = r
            take(f"{sec}/{sa}|{sb}", r)
            logger.info("%s %s %s|%s: %s", pdk, sec, sa, sb, r.get("min", r.get("error")))
    out["intrinsic"] = {m: sorted(intrinsic(pdk, m)) for m in a["devices"] if intrinsic(pdk, m)}
    return out


def main_standalone(argv: list) -> None:
    for pdk in argv:
        r = characterize(pdk)
        if r["errors"]:
            raise RuntimeError(f"{pdk}: scans without a minimum: {r['errors']}")
        path = pdk_cells.PDK_DIR / pdk / f"gaps_{pdk}.json"
        path.write_text(json.dumps({k: v for k, v in r.items() if k != "errors"}, indent=1) + "\n")
        logger.info("wrote %s", path)


if __name__ == "__main__":
    import sys
    main_standalone(sys.argv[1:])
