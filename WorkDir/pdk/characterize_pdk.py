#!/usr/bin/env python3
"""
Characterise a PDK's KLayout PCells into pdk.json, the only place the device
generator and the placer read PDK values from.

1. Footprints: sweeps every device / guard ring PCell listed in the spec and
   fits bbox width, height and origin as a linear combination of the spec's
   terms (e.g. "nf*L"). Fails unless the fit is exact to half a dbu.
   Pins: over the same sweep, the spec's pin shapes per device class (e.g.
   met1 S/D columns, gate pads) fitted the same way, with k = shape index; a
   "ring" group also gets its band width. Fixed cells (no sweep) store plain
   rects: the spec's groups, else the shapes under the cell's text labels
   (spec pin_labels).
2. Device-level minima (phase 1, per model): ring width, well fill around the
   ring tap, device-to-ring clearance per side, device-to-device gap in a row
   (x) and between rows for three orientation pairs (y). Same-model neighbours in
   one row get their merge_layers (implants) filled as one rectangle per row.
   Routed row gap: same pair with the spec's sd_via on every S/D column, so
   neighbouring contacts can take different wires up to the next metal.
   Tracks: min width and space of the spec's track layer (row-channel wires).
   Footprints of routed classes also fit the channel_layer (poly) insets.
3. Structure-level minima (phase 2): tight structures (phase-1 minima) side by
   side, gap >= 0, plus a shared-ring-edge test for two equal rings.
4. Verification: 2x2 arrays of every model in a tight ring and every structure
   pair at its minimum, DRC-checked once more.
Every distance is found with the PDK's own DRC (every checker in the spec's
container.drc: KLayout decks); each scan places one
fixture per sampled distance into a single layout, one DRC run per pass
(coarse step, then PDK grid around every pass/fail transition).

Input:   <pdk_dir>/characterize.json (hand-written, PDK-specific)
Output:  <pdk_dir>/pdk.json
Both are compact trees (pdk_tree.py: families, @refs), read with pdk_tree.load;
pdk.json is written through pdk_tree.compress, which checks it expands back.
Usage:   .venv/bin/python WorkDir/pdk/characterize_pdk.py WorkDir/pdk/sky130A/characterize.json
             [--checker auto|decks|rules] [--models all|netlist --netlist <file.sp>] [--dry-run] [--log [file]]
         (--dry-run: nothing measured; the result event lists what the run would measure, the
         netlist's models characterize.json lacks, whether pdk.json's key matches, and a rough
         time estimate_s; PCells are not loaded)
         (--models netlist: only the netlist's models (+ their classes' DRC samples, rings,
         structure pairs) that <pdk_dir>/pdk.json does not hold yet are measured and appended
         to it; refused when its _generated.key (sha256 of characterize.json, the decks and the
         PCell macro) differs from the current one)
         (--checker auto (default): every deck that records as a rule table (drc_rules: a
         readable KLayout deck) is checked in this Python instead of one klayout run per chunk,
         the others run as programs; rules a table cannot evaluate are logged and not checked
         in the scans. decks: all run as programs; rules: all recorded or an error. The baseline
         (intrinsic violations) and verify passes always run the real decks, so the intrinsic
         lists are complete and the final minima see every rule)
         (PCells in this Python: the pip `klayout` module plus the PDK's PCell
         macro from $PDK_ROOT; footprint fits in child processes of the same
         Python (--fit); the DRC checkers run as programs ($KLAYOUT or klayout
         on PATH). Work files in a temp dir, kept when the run fails)
"""

# =============================================================================
# 1. IMPORTS
# =============================================================================
from __future__ import annotations

import argparse
import copy
import hashlib
import itertools
import json
import logging
import math
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import xml.etree.ElementTree as ET
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pya                          # the pip `klayout` module

sys.path.insert(0, str(Path(__file__).resolve().parent))   # drc_tools, klayout_job, pdk_tree
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "lib"))   # pdk_detect
import drc_rules
import drc_tools
import klayout_job
import pdk_detect
import pdk_tree
import run_log

# =============================================================================
# 2. CONSTANTS  (tool settings only — every PDK value comes from the spec)
# =============================================================================
DEBUG = False

_WORK_DIR       = ""             # the run's temp work dir, set by main()
_RULES: list    = []             # rules checked in this Python (drc_rules), set by main() (--checker)
_DECKS          = None           # decks run as klayout programs; None = all of container.drc
_COARSE_STEP    = 0.05      # µm, first DRC pass; the second pass refines to the PDK grid
_SLOT_PITCH     = 40.0      # µm between fixtures, at least; larger fixtures get their size + _SLOT_CLEAR
_SLOT_CLEAR     = 15.0      # µm between neighbouring fixtures > every rule interaction range (dnwell 6.3)
_SLOT_MARGIN    = 3.0       # µm; a marker this far outside a fixture still belongs to it
_DRC_MIN_CHUNK  = 25        # fixtures per DRC chunk at least: fewer do not pay a checker start-up
_DRC_MAX_CHUNK  = 300       # fixtures per DRC chunk at most (a 900-fixture chunk took 1.3-1.8 GB in KLayout)
_GB_PER_WORKER  = 1.0       # free memory per parallel KLayout process (container VM: 8 GB)
_PROGRESS_EVENTS = 100       # progress events per pass at most (one per 1 % of its steps)
# --dry-run time estimate = base + per model measured (Mac, 2026-12-08: nothing missing 11 s, 4 models
# appended 74 s, sky01 fresh 7 models 102 s, all 104 models ~950 s → error -15 % … +45 %).
_EST_BASE_S     = 11.0
_EST_MODEL_S    = 13.0
_GENEROUS       = 2.0       # µm used for every distance not under test
_FIT_TOL_DBU    = 0.5       # max fit residual in dbu
_COEF_EPS       = 1e-9

_RANGE_GRW_MAX    = 0.60
_RANGE_CLEARANCE  = (-0.30, _GENEROUS)
_RANGE_FILL       = (0.00, _GENEROUS)    # relative to the ring tap: the well always covers it
_RANGE_DEVICE_GAP = (-1.00, _GENEROUS)
_RANGE_STRUCT_GAP = (0.00, 3.00)         # default; spec "structure_gap_range" (largest PDK spacing); never overlap
_RANGE_TRACK      = (0.005, 1.00)
_TRACK_LENGTH     = 5.0                  # µm, long enough for every width/space rule

_SIDES   = ("left", "right", "bottom", "top")
_ORIENT  = {"r0": 0, "r90": 1, "r180": 2, "r270": 3, "m0": 4, "m45": 5, "m90": 6, "m135": 7}
_Y_PAIRS = (("r0", "r0"), ("r0", "r180"), ("m0", "r0"))   # (lower, upper) row orientations
_FACTOR  = {"devices": "class", "guard_rings": None}       # pdk.json sections written as families

# =============================================================================
# 3. LOGGING
# =============================================================================
logging.basicConfig(level=logging.DEBUG if DEBUG else logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s", stream=sys.stderr)
logger = logging.getLogger("characterize_pdk")

# =============================================================================
# 4. ALGORITHM
# =============================================================================

_EV_FUNCS = {"sqrt": math.sqrt, "max": max, "min": min}    # same names as spice_parser.eval_expr


class _Progress:
    """progress events {phase, done, total, elapsed_s, ...} of one pass, safe from worker threads;
    with many steps one event per 1 % of them (and the last)."""

    def __init__(self, phase: str, total: int):
        self.phase, self.total, self.done, self.t0 = phase, total, 0, time.time()
        self.every = max(1, total // _PROGRESS_EVENTS)
        self.lock = threading.Lock()

    def step(self, **fields) -> None:
        with self.lock:
            self.done += 1
            if self.done % self.every and self.done != self.total:
                return
            run_log.event("progress", phase=self.phase, done=self.done, total=self.total,
                          elapsed_s=round(time.time() - self.t0, 1), **fields)


def ev(expr, env: dict) -> float:
    """Evaluate a spec expression ("W/nf", "L-0.12", "perim/4+sqrt(...)") over netlist/ring variables."""
    return eval(str(expr), {"__builtins__": {}, **_EV_FUNCS}, env)


def workers() -> int:
    """Parallel processes now: cores, capped by free memory (_memory_gb)."""
    cores = os.cpu_count() or 1
    gb = _memory_gb()
    return cores if gb is None else max(1, min(cores, int(gb / _GB_PER_WORKER)))


def _memory_gb() -> float | None:
    """Free memory in GB: Linux /proc/meminfo MemAvailable; Windows GlobalMemoryStatusEx (free);
    macOS os.sysconf (physical, it has no /proc); None when the platform tells none of these."""
    if os.path.exists("/proc/meminfo"):
        with open("/proc/meminfo", encoding="ascii") as f:
            return next(int(l.split()[1]) for l in f if l.startswith("MemAvailable")) / 2**20
    if os.name == "nt":
        import ctypes

        class _Status(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
        st = _Status(dwLength=ctypes.sizeof(_Status))
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st)):
            return st.ullAvailPhys / 2**30
        return None
    if hasattr(os, "sysconf"):
        return os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") / 2**30
    return None


def snap(v: float, grid: float) -> float:
    return round(round(v / grid) * grid, 6)


def frange(lo: float, hi: float, step: float, grid: float) -> list:
    n = int(math.floor((hi - lo) / step + 1e-9))
    return [snap(lo + i * step, grid) for i in range(n + 1)]


class Lab:
    """One KLayout layout holding PCell variants, structures and fixtures,
    plus the minima found so far (`tight`, filled after phase 1), the models
    inside every cell (`models_in`, filled by device / place) and each model's
    intrinsic violations (`intrinsic`, filled after the baseline)."""

    def __init__(self, spec: dict):
        self.spec = spec
        self.ly = pya.Layout()
        self.ly.dbu = spec["dbu"]
        lib = (pya.Library.library_by_name(spec["library"], spec["technology"])
               if spec.get("technology") else pya.Library.library_by_name(spec["library"]))
        if lib is None:
            raise RuntimeError(f"PCell library {spec['library']!r} not loaded (pcell_macro?)")
        self.lib = lib
        self.tight: dict = {}
        self.intrinsic: dict = {}       # model -> rules it breaks on its own
        self.models_in: dict = {}       # cell index -> models drawn in it (any depth)
        self._variants: dict = {}
        self._structs: dict = {}
        self._n = 0

    def new_cell(self, prefix: str = "F"):
        self._n += 1
        return self.ly.create_cell(f"{prefix}{self._n}")

    def variant(self, pcell: str, params: dict) -> int:
        key = (pcell, tuple(sorted((k, str(v)) for k, v in params.items())))
        if key not in self._variants:
            pid = self.lib.layout().pcell_id(pcell)
            if pid is None:
                raise RuntimeError(f"PCell {pcell!r} not in library {self.spec['library']!r}")
            self._variants[key] = self.ly.add_pcell_variant(self.lib, pid, params)
        return self._variants[key]

    def device(self, model: str) -> int:
        """The model at its own drc_sample size, else its class's DRC sample size."""
        d = self.spec["devices"][model]
        cid = self.variant(d["pcell"], {**d["fixed"], **sample_params(self, model)})
        self.models_in.setdefault(cid, set()).add(model)
        return cid

    def ring_of(self, model: str) -> str | None:
        """The model's own "ring", else the ring of its class."""
        d = self.spec["devices"][model]
        if "ring" in d:
            return d["ring"]
        cls = d["class"]
        return next((n for n, r in self.spec["guard_rings"].items() if cls in r["for_class"]), None)

    def ring_sample(self, ring: str) -> str:
        """The model drawn in this ring wherever the ring itself is measured."""
        r = self.spec["guard_rings"][ring]
        if "frame" in r:
            return self.ring_sample(r["frame"]["around"])
        return r["sample"] if "sample" in r else self.spec["drc_samples"][r["for_class"][0]]["model"]

    def ringed_models(self) -> list:
        return [m for m in self.spec["devices"] if self.ring_of(m)]


def place(lab: Lab, parent, cid: int, x: float, y: float, orient: str = "r0"):
    """Insert cid so its transformed bbox has its lower-left corner at (x, y)."""
    lab.models_in.setdefault(parent.cell_index(), set()).update(lab.models_in.get(cid, ()))
    code = _ORIENT[orient]
    bb = lab.ly.cell(cid).dbbox().transformed(pya.DTrans(code % 4, code >= 4, 0.0, 0.0))
    parent.insert(pya.DCellInstArray(cid, pya.DTrans(code % 4, code >= 4, x - bb.left, y - bb.bottom)))
    return pya.DBox(x, y, x + bb.width(), y + bb.height())


def layer_bbox(lab: Lab, cell, layer: list):
    return pya.Region(cell.begin_shapes_rec(lab.ly.layer(*layer))).bbox().to_dtype(lab.ly.dbu)


def merge_fill(lab: Lab, cell, model: str, row) -> None:
    """One rectangle per merge layer over the devices inside `row` (a DBox).
    Rows only: npc merged across stacked rows covers the other row's diffusion
    contacts (sky130 licon.13)."""
    clip = pya.Region(row.to_itype(lab.ly.dbu))
    for layer in lab.spec["devices"][model]["merge_layers"]:
        b = (pya.Region(cell.begin_shapes_rec(lab.ly.layer(*layer))) & clip).bbox()
        if not b.empty():
            cell.shapes(lab.ly.layer(*layer)).insert(b.to_dtype(lab.ly.dbu))


def add_ring(lab: Lab, parent, ring: str, content, clr: dict, grw: float, fill_enc: float):
    """Ring whose opening is `content` grown by clr[side]; each fill layer
    encloses the ring's tap by fill_enc. Returns the bbox of ring + fill."""
    r = lab.spec["guard_rings"][ring]
    grid = lab.spec["grid"]
    opening = pya.DBox(content.left - clr["left"], content.bottom - clr["bottom"],
                       content.right + clr["right"], content.top + clr["top"])
    env = {"IW": snap(opening.width(), grid), "IL": snap(opening.height(), grid), "GRW": grw}
    cid = lab.variant(r["pcell"], {**r["fixed"], **{k: round(ev(v, env), 6) for k, v in r["map"].items()}})
    dx = opening.left - ev(r["opening"]["x0"], env)
    dy = opening.bottom - ev(r["opening"]["y0"], env)
    parent.insert(pya.DCellInstArray(cid, pya.DTrans(dx, dy)))
    bb = lab.ly.cell(cid).dbbox().moved(dx, dy)
    tap = layer_bbox(lab, lab.ly.cell(cid), r["tap_layer"]).moved(dx, dy)
    for f in r["fill"]:
        fb = tap.enlarged(fill_enc, fill_enc)
        parent.shapes(lab.ly.layer(*f["layer"])).insert(fb)
        bb = bb + fb
    return bb


def add_frame(lab: Lab, parent, ring: str, wells: list) -> None:
    """Deep n-well frame (spec "frame") around the p-wells of the ring-in-substrate structures
    at `wells` (DBoxes of their outer edges): tap ring, n-well with the p-wells as holes, deep n-well."""
    r = lab.spec["guard_rings"][ring]
    hole = snap(r["frame"]["tap_to_well"] - ring_inset(lab, r["frame"]["around"]), lab.spec["grid"])
    holes = [w.enlarged(hole, hole) for w in wells]
    inner = pya.DBox()
    for h in holes:
        inner = inner + h
    gap = r["frame"]["tap_inside"]
    opening = inner.enlarged(gap, gap)
    env = {"IW": snap(opening.width(), lab.spec["grid"]), "IL": snap(opening.height(), lab.spec["grid"]), "GRW": r["grw_nominal"]}
    cid = lab.variant(r["pcell"], {**r["fixed"], **{k: round(ev(v, env), 6) for k, v in r["map"].items()}})
    t = pya.DTrans(opening.left - ev(r["opening"]["x0"], env), opening.bottom - ev(r["opening"]["y0"], env))
    parent.insert(pya.DCellInstArray(cid, t))
    tap = layer_bbox(lab, lab.ly.cell(cid), r["tap_layer"]).transformed(t)
    for f in r["fill"]:
        reg = pya.Region(tap.enlarged(f["enclosure"], f["enclosure"]).to_itype(lab.ly.dbu))
        if f.get("holes"):
            for h in holes:
                reg -= pya.Region(h.to_itype(lab.ly.dbu))
        parent.shapes(lab.ly.layer(*f["layer"])).insert(reg)


def fx_frame_wall(lab: Lab, ring: str) -> int:
    """Two structures (two p-wells) in one deep n-well, apart by the spec's n-well wall."""
    f = lab.spec["guard_rings"][ring]["frame"]
    hole = f["tap_to_well"] - ring_inset(lab, f["around"])
    cell = lab.new_cell()
    a = place(lab, cell, structure(lab, f["around"]), 0.0, 0.0)
    b = place(lab, cell, structure(lab, f["around"]), snap(a.right + f["wall"] + 2 * hole, lab.spec["grid"]), 0.0)
    add_frame(lab, cell, ring, [a, b])
    return cell.cell_index()


def _generous_clr() -> dict:
    return {s: _GENEROUS for s in _SIDES}


def _ring_nominal(lab: Lab, ring: str) -> tuple:
    """(grw, fill enclosure) used while the quantity under test is something else."""
    r = lab.spec["guard_rings"][ring]
    return r["grw_nominal"], (_GENEROUS if r["fill"] else 0.0)


# --- 4a. Footprint fits -------------------------------------------------------

def pcell_params(entry: dict, env: dict) -> dict:
    """entry['map'] evaluated over netlist values, each entry['snap_params']
    parameter rounded to its own grid (the PCell's drawing grid)."""
    p = {k: round(ev(v, env), 6) for k, v in entry["map"].items()}
    for k, g in entry.get("snap_params", {}).items():
        p[k] = snap(p[k], g)
    return p


def sample_params(lab: Lab, model: str) -> dict:
    """PCell parameters of the model at its own drc_sample size, else its class's."""
    d = lab.spec["devices"][model]
    return pcell_params(d, {**lab.spec["netlist_defaults"],
                            **d.get("drc_sample", lab.spec["drc_samples"][d["class"]]["params"])})


def _channel_insets(lab: Lab, cid: int) -> list:
    """[bottom, top] distance from the cell bbox to the spec's channel_layer
    (poly): row gaps are set poly to poly."""
    cell = lab.ly.cell(cid)
    lb, cb = layer_bbox(lab, cell, lab.spec["channel_layer"]), cell.dbbox()
    return [lb.bottom - cb.bottom, cb.top - lb.top]


def fit_footprint(lab: Lab, entry: dict, env_defaults: dict, insets: bool = False) -> dict:
    """Terms are evaluated over the netlist variables and the (snapped) PCell
    parameters together, so they may use either (devices use PCell names).
    insets: also fit the channel-layer insets (inset_bottom, inset_top)."""
    quantities = ("w", "h", "x0", "y0") + (("inset_bottom", "inset_top") if insets else ())
    rows, vals = [], []
    sweep = entry["sweep"]
    for combo in itertools.product(*sweep.values()):
        env = {**env_defaults, **dict(zip(sweep.keys(), combo))}
        params = pcell_params(entry, env)
        cid = lab.variant(entry["pcell"], {**entry["fixed"], **params})
        b = lab.ly.cell(cid).dbbox()
        if b.empty():
            logger.warning("%s %s: empty cell, skipped", entry["pcell"], env)
            continue
        rows.append([ev(t, {**env, **params}) for t in entry["terms"]])
        vals.append([b.width(), b.height(), b.left, b.bottom] + (_channel_insets(lab, cid) if insets else []))
    A, Y = np.array(rows, float), np.array(vals, float)
    terms, pcell = entry["terms"], entry["pcell"]
    if np.linalg.matrix_rank(A) < len(terms):
        raise ValueError(f"{pcell}: sweep too small to fit terms {terms}")
    coef, *_ = np.linalg.lstsq(A, Y, rcond=None)
    err = float(np.abs(A @ coef - Y).max())
    if err > _FIT_TOL_DBU * lab.spec["dbu"]:
        raise ValueError(f"{pcell}: bbox is not linear in {terms} (max error {err:.4f} µm)")
    return {
        q: {t: round(float(coef[i, j]), 6) for i, t in enumerate(terms) if abs(coef[i, j]) > _COEF_EPS}
        for j, q in enumerate(quantities)
    } | {"samples": len(rows), "max_error_um": round(err, 6)}


def _pin_region(lab: Lab, cid: int, g: dict):
    """Merged g["layer"] shapes of the cell, minus g["minus"] (e.g. a metal resistor's
    marker splits its strip into the two ends), filtered by g's (not_)interacting layer."""
    cell = lab.ly.cell(cid)
    reg = pya.Region(cell.begin_shapes_rec(lab.ly.layer(*g["layer"]))).merged()
    if "minus" in g:
        reg = (reg - pya.Region(cell.begin_shapes_rec(lab.ly.layer(*g["minus"])))).merged()
    for key, keep in (("interacting", True), ("not_interacting", False)):
        if key in g:
            other = pya.Region(cell.begin_shapes_rec(lab.ly.layer(*g[key])))
            reg = reg.interacting(other) if keep else reg.not_interacting(other)
    return reg


def _pin_shapes(lab: Lab, cid: int, g: dict) -> list:
    """Bboxes of _pin_region, sorted along g["order"] (a ring: its outer bbox)."""
    boxes = [p.bbox().to_dtype(lab.ly.dbu) for p in _pin_region(lab, cid, g).each()]
    return sorted(boxes, key=lambda b: (b.left, b.bottom) if g["order"] == "x" else (b.bottom, b.left))


def _ring_width(lab: Lab, entry: dict, env_defaults: dict, g: dict, name: str) -> float:
    """Narrowest band of the group's ring shapes (one hole each) over the device sweep."""
    out = math.inf
    for combo in itertools.product(*(_sweep_values(v) for v in entry["sweep"].values())):
        params = pcell_params(entry, {**env_defaults, **dict(zip(entry["sweep"].keys(), combo))})
        for p in _pin_region(lab, lab.variant(entry["pcell"], {**entry["fixed"], **params}), g).each():
            if p.holes() != 1:
                raise ValueError(f"{entry['pcell']} {params}: {name} pin is not a ring ({p.holes()} holes)")
            o, h = p.bbox(), pya.Polygon(list(p.each_point_hole(0))).bbox()
            out = min(out, (h.left - o.left) * lab.ly.dbu, (o.right - h.right) * lab.ly.dbu,
                      (h.bottom - o.bottom) * lab.ly.dbu, (o.top - h.top) * lab.ly.dbu)
    return round(out, 6)


def _pieces(region, dbu: float) -> list:
    """[x0, y0, x1, y1] per polygon of the region; a polygon with holes (a ring) as
    its trapezoid pieces, so every rect lies on the metal."""
    out = []
    for p in region.each():
        parts = p.decompose_trapezoids() if p.holes() else [p]
        out += [[round(c, 6) for c in (b.left * dbu, b.bottom * dbu, b.right * dbu, b.top * dbu)]
                for b in (q.bbox() for q in parts)]
    return sorted(out)


def _label_match(term: str, text: str, alias: dict, exact: bool) -> bool:
    t, x = term.lower(), text.lower()
    return (x == t or x == alias.get(term, "").lower()) if exact else x.startswith(t)


def _label_pins(lab: Lab, model: str, cid: int, terminals: list, have: set) -> dict:
    """Pins of a fixed cell from its text labels (spec pin_labels): per terminal not in
    `have`, the labels naming it (same name or the alias, else a name starting with the
    terminal) on the first pin_labels layer that has one; per label the pin-purpose shape
    under it, else the drawn shape under it."""
    cell, pl = lab.ly.cell(cid), lab.spec.get("pin_labels")
    if not pl:
        return {}
    texts = []          # (layer triple, text, point)
    for trip in pl["layers"]:
        it = cell.begin_shapes_rec(lab.ly.layer(*trip[2]))
        while not it.at_end():
            if it.shape().is_text():
                texts.append((trip, it.shape().text_string, it.shape().text.transformed(it.trans()).trans.disp))
            it.next()
    out = {}
    for term in terminals:
        if term in have:
            continue
        hits = next((h for exact in (True, False) for trip in pl["layers"]
                     for h in [[(t, p) for t, s, p in texts if t is trip and _label_match(term, s, pl["alias"], exact)]]
                     if h), [])
        if not hits:
            logger.warning("%s: no label for terminal %s, no pin", lab.spec["devices"][model]["fixed"], term)
            continue
        marks = pya.Region([pya.Box(p.x - 1, p.y - 1, p.x + 1, p.y + 1) for _, p in hits])
        for layer in (hits[0][0][1], hits[0][0][0]):        # pin purpose, else drawing
            reg = pya.Region(cell.begin_shapes_rec(lab.ly.layer(*layer))).merged().interacting(marks)
            if not reg.is_empty():
                out[term] = {"layer": layer, "rects": _pieces(reg, lab.ly.dbu)}
                break
    return out


def fixed_pins(lab: Lab, model: str) -> dict:
    """Pins of a fixed cell (no sweep) as plain rects: the spec's pin groups, then
    _label_pins for the terminals they leave out."""
    spec, d = lab.spec, lab.spec["devices"][model]
    cid = lab.variant(d["pcell"], d["fixed"])
    out = {name: {"layer": g["layer"], "rects": _pieces(_pin_region(lab, cid, g), lab.ly.dbu)}
           for name, g in d.get("pins", spec["pins"].get(d["class"], {})).items()}
    return out | _label_pins(lab, model, cid, d["terminals"], set(out))


def _sweep_values(v) -> list:
    """A sweep axis: a list, or {"from", "to", "step"} (dense bound sweeps)."""
    return v if isinstance(v, list) else [round(v["from"] + i * v["step"], 6)
                                          for i in range(int(round((v["to"] - v["from"]) / v["step"])) + 1)]


def _pin_samples(lab: Lab, entry: dict, env_defaults: dict, g: dict, name: str, sweep: dict) -> tuple:
    """(env per pin shape, [cx, cy, w, h] per pin shape) over the sweep."""
    envs, vals = [], []
    for combo in itertools.product(*(_sweep_values(v) for v in sweep.values())):
        env = {**env_defaults, **dict(zip(sweep.keys(), combo))}
        params = pcell_params(entry, env)
        boxes = _pin_shapes(lab, lab.variant(entry["pcell"], {**entry["fixed"], **params}), g)
        n = round(ev(g["count"], {**env, **params}))
        if len(boxes) != n:
            raise ValueError(f"{entry['pcell']} {env}: {len(boxes)} {name} pin shapes, expected {g['count']} = {n}")
        for k, b in enumerate(boxes):
            envs.append({**env, **params, "k": k, "first": float(k == 0), "last": float(k == n - 1)})
            vals.append([b.center().x, b.center().y, b.width(), b.height()])
    return envs, np.array(vals, float)


def fit_pins(lab: Lab, entry: dict, env_defaults: dict, groups: dict) -> dict:
    """Pin rects per group (PCell frame, like footprint x0/y0) as centre (cx, cy)
    and size (w, h), each linear in the group's terms (sizes: size_terms[q] if
    given) over the device sweep, with k / first / last of the shape. Centres
    must fit exactly. A size that does not (contact arrays grow in steps) is
    stored as a lower bound over the device sweep plus the group's dense
    bound_sweep: slopes fitted to all of them, constant lowered to the worst
    sample, and <q>_min = the smallest sample; size = max(both), so the rect
    always lies inside the real metal ("size_exact": false)."""
    out = {}
    tol = _FIT_TOL_DBU * lab.spec["dbu"]
    for name, g in groups.items():
        envs, Y = _pin_samples(lab, entry, env_defaults, g, name, entry["sweep"])
        bound = None
        fit, exact = {}, True
        for j, q in enumerate(("cx", "cy", "w", "h")):
            terms = g["terms"] if j < 2 else g.get("size_terms", {}).get(q, g["terms"])
            A = np.array([[ev(t, e) for t in terms] for e in envs], float)
            if np.linalg.matrix_rank(A) < len(terms):
                raise ValueError(f"{entry['pcell']}: sweep too small to fit {name} pin {q} terms {terms}")
            coef, *_ = np.linalg.lstsq(A, Y[:, j], rcond=None)
            err = float(np.abs(A @ coef - Y[:, j]).max())
            if err > g.get("centre_tol", tol) and j < 2:
                raise ValueError(f"{entry['pcell']}: {name} pin {q} not linear in {terms} (max error {err:.4f} µm)")
            if err > tol and j >= 2:        # a centre within centre_tol keeps its least-squares fit
                exact = False
                if bound is None:
                    bound = _pin_samples(lab, entry, env_defaults, g, name, g["bound_sweep"]) \
                        if "bound_sweep" in g else ([], np.zeros((0, 4)))
                Ab = np.array([[ev(t, e) for t in terms] for e in envs + bound[0]], float)
                yb = np.concatenate([Y[:, j], bound[1][:, j]])
                coef, *_ = np.linalg.lstsq(Ab, yb, rcond=None)    # slopes from the dense samples too
                coef[terms.index("1")] += float((yb - Ab @ coef).min())
                fit[f"{q}_min"] = round(float(yb.min()), 6)       # size = max(linear bound, this)
            fit[q] = {t: round(float(c), 6) for t, c in zip(terms, coef) if abs(c) > _COEF_EPS}
        out[name] = {"layer": g["layer"], "order": g["order"], "count": g["count"], **fit,
                     "size_exact": exact, "samples": len(envs) + (len(bound[0]) if bound else 0)}
        if g.get("ring"):           # the fitted rect is the ring's outer bbox
            out[name]["ring_w"] = _ring_width(lab, entry, env_defaults, g, name)
    return out


def fit_one(lab: Lab, model: str) -> dict:
    """{"footprint", "pins"} of one spec device (a fixed cell: fixed_pins)."""
    spec, d = lab.spec, lab.spec["devices"][model]
    return {"footprint": fit_footprint(lab, d, spec["netlist_defaults"],
                                       insets=d["class"] in spec["sd_via"]["for_class"]),
            "pins": fit_pins(lab, d, spec["netlist_defaults"], d.get("pins", spec["pins"].get(d["class"], {})))
            if d["sweep"] else fixed_pins(lab, model)}


def fit_devices(spec: dict, models) -> dict:
    """{model: fit_one(...)} of models: one process per model (--fit worker of this script),
    workers() at a time, MOS first (their pin bound sweeps take longest)."""
    spec_path = f"{_WORK_DIR}/fit_spec.json"
    with open(spec_path, "w", encoding="utf-8") as f:
        json.dump(spec, f)
    models = sorted(models, key=lambda m: spec["devices"][m]["class"] not in spec["sd_via"]["for_class"])

    def job(i_model):
        i, model = i_model
        out = f"{_WORK_DIR}/fit_{i}.json"
        if os.path.exists(out):
            os.remove(out)
        r = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--fit", spec_path, model, out],
                           capture_output=True, text=True)
        if not os.path.exists(out):
            raise RuntimeError(f"fit {model} failed:\n{(r.stdout + r.stderr)[-3000:]}")
        with open(out, encoding="utf-8") as f:
            fit = json.load(f)
        prog.step(model=model)
        return model, fit

    t0, par = time.time(), workers()
    prog = _Progress("fits", len(models))
    with ThreadPoolExecutor(max_workers=par) as ex:      # threads only wait on the worker processes
        fits = dict(ex.map(job, enumerate(models)))
    logger.info("fits: %d devices in %.0f s (%d workers)", len(fits), time.time() - t0, par)
    return fits


# --- 4b. Fixture builders (each returns a cell index) --------------------------

def fx_ring(lab: Lab, model: str, clr: dict, grw: float, fill: float) -> int:
    cell = lab.new_cell()
    b = place(lab, cell, lab.device(model), 0.0, 0.0)
    add_ring(lab, cell, lab.ring_of(model), b, clr, grw, fill)
    return cell.cell_index()


def fx_pair(lab: Lab, model: str, gap: float, axis: str, oa: str, ob: str) -> int:
    cell = lab.new_cell()
    dev = lab.device(model)
    b1 = place(lab, cell, dev, 0.0, 0.0, oa)
    if axis == "x":
        b2 = place(lab, cell, dev, b1.right + gap, 0.0, ob)
        merge_fill(lab, cell, model, b1 + b2)
    else:
        b2 = place(lab, cell, dev, 0.0, b1.top + gap, ob)
    ring = lab.ring_of(model)
    add_ring(lab, cell, ring, b1 + b2, _generous_clr(), *_ring_nominal(lab, ring))
    return cell.cell_index()


def add_sd_vias(lab: Lab, parent, cid: int, at) -> None:
    """The spec's sd_via on every contact_layer shape of device cid (placed with
    its bbox lower-left at `at`) that overlaps over_layer (the S/D columns),
    centred on the overlap."""
    sv = lab.spec["sd_via"]
    cell = lab.ly.cell(cid)
    cols = (pya.Region(cell.begin_shapes_rec(lab.ly.layer(*sv["contact_layer"]))).merged()
            & pya.Region(cell.begin_shapes_rec(lab.ly.layer(*sv["over_layer"]))))
    via = lab.variant(sv["pcell"], sv["fixed"])
    vb = lab.ly.cell(via).dbbox().transformed(pya.DTrans(_ORIENT[sv["orient"]] % 4, False, 0.0, 0.0))
    shift = pya.DVector(at.left - cell.dbbox().left, at.bottom - cell.dbbox().bottom)
    for poly in cols.each():
        c = poly.bbox().to_dtype(lab.ly.dbu).center() + shift
        place(lab, parent, via, c.x - vb.width() / 2, c.y - vb.height() / 2, sv["orient"])


def fx_routed_pair(lab: Lab, model: str, gap: float) -> int:
    """Row pair with a via to the next metal on every S/D column: the gap at
    which neighbouring contacts can take different wires."""
    cell = lab.new_cell()
    dev = lab.device(model)
    b1 = place(lab, cell, dev, 0.0, 0.0)
    b2 = place(lab, cell, dev, b1.right + gap, 0.0)
    merge_fill(lab, cell, model, b1 + b2)
    add_sd_vias(lab, cell, dev, b1)
    add_sd_vias(lab, cell, dev, b2)
    ring = lab.ring_of(model)
    add_ring(lab, cell, ring, b1 + b2, _generous_clr(), *_ring_nominal(lab, ring))
    return cell.cell_index()


def fx_wires(lab: Lab, width: float, space: float | None) -> int:
    """One track_layer wire (space None) or two parallel ones `space` apart."""
    cell = lab.new_cell()
    shapes = cell.shapes(lab.ly.layer(*lab.spec["tracks"]["layer"]))
    shapes.insert(pya.DBox(0.0, 0.0, _TRACK_LENGTH, width))
    if space is not None:
        shapes.insert(pya.DBox(0.0, width + space, _TRACK_LENGTH, 2 * width + space))
    return cell.cell_index()


def _routed_models(lab: Lab) -> list:
    return [m for m in lab.ringed_models() if lab.spec["devices"][m]["class"] in lab.spec["sd_via"]["for_class"]]


class SpecView:
    """The spec-only part of Lab: scope_of without a layout or PCells (--dry-run)."""
    ring_of = Lab.ring_of
    ring_sample = Lab.ring_sample

    def __init__(self, spec: dict):
        self.spec = spec


def structures(lab: Lab) -> list:
    """Ring names (their class sample inside) + classes without a ring."""
    ringless = [c for c in lab.spec["drc_samples"]
                if not any(c in r["for_class"] for r in lab.spec["guard_rings"].values())]
    return list(lab.spec["guard_rings"]) + ringless


def structure(lab: Lab, name: str, edge: bool = False) -> int:
    """Tight structure: class sample in its ring at the phase-1 minima, or a
    bare ringless class sample. edge: a ringed structure gets a frame of the spec's
    block_edge wire along its outer edge (routed blocks have pins up to the edge)."""
    if (name, edge) not in lab._structs:
        cell = lab.new_cell("S")
        if name in lab.spec["guard_rings"]:
            r = lab.spec["guard_rings"][name]
            if "frame" in r:
                add_frame(lab, cell, name, [place(lab, cell, structure(lab, r["frame"]["around"]), 0.0, 0.0)])
            else:
                model = lab.ring_sample(name)
                b = place(lab, cell, lab.device(model), 0.0, 0.0)
                add_ring(lab, cell, name, b, lab.tight["models"][model]["clearance"], *lab.tight["rings"][name])
            if edge:
                e = lab.spec["block_edge"]
                bb = cell.dbbox()
                outer = pya.Region(bb.to_itype(lab.ly.dbu))
                inner = pya.Region(bb.enlarged(-e["width"], -e["width"]).to_itype(lab.ly.dbu))
                cell.shapes(lab.ly.layer(*e["layer"])).insert(outer - inner)
        else:
            place(lab, cell, lab.device(lab.spec["drc_samples"][name]["model"]), 0.0, 0.0)
        lab._structs[(name, edge)] = cell.cell_index()
    return lab._structs[(name, edge)]


def fx_struct_gap(lab: Lab, sa: str, sb: str, gap: float, edge: bool = False) -> int:
    cell = lab.new_cell()
    a = place(lab, cell, structure(lab, sa, edge), 0.0, 0.0)
    place(lab, cell, structure(lab, sb, edge), a.right + gap, 0.0)
    return cell.cell_index()


def tap_inset(lab: Lab, ring: str) -> float:
    """Distance from a tight structure's bbox (ring + fill) to its ring tap."""
    cell = lab.ly.cell(structure(lab, ring))
    return snap(layer_bbox(lab, cell, lab.spec["guard_rings"][ring]["tap_layer"]).left - cell.dbbox().left,
                lab.spec["grid"])


def ring_inset(lab: Lab, ring: str) -> float:
    """Distance from the bare ring PCell's bbox to its tap."""
    r = lab.spec["guard_rings"][ring]
    grw = lab.tight["rings"][ring][0]
    env = {"IW": _GENEROUS, "IL": _GENEROUS, "GRW": grw}
    cell = lab.ly.cell(lab.variant(r["pcell"], {**r["fixed"], **{k: round(ev(v, env), 6) for k, v in r["map"].items()}}))
    return snap(layer_bbox(lab, cell, r["tap_layer"]).left - cell.dbbox().left, lab.spec["grid"])


def shared_edge_gap(lab: Lab, ring: str) -> float:
    """Gap (negative) at which two equal tight structures share one tap band."""
    r = lab.spec["guard_rings"][ring]
    grw = lab.tight["rings"][ring][0]
    return snap(-(2 * tap_inset(lab, ring) + ev(r["tap_band"], {"GRW": grw})), lab.spec["grid"])


def phase1_scans(lab: Lab) -> dict:
    """key -> (lo, hi, builder(value) -> cell index)."""
    scans: dict = {}
    for ring, r in lab.spec["guard_rings"].items():
        if "frame" in r or ring not in lab.scope["rings"]:       # frame: fixed by rules, checked in verify
            continue
        model = lab.ring_sample(ring)
        grw, fill = _ring_nominal(lab, ring)
        scans[f"grw_min/{ring}"] = (grw, _RANGE_GRW_MAX, lambda v, m=model, f=fill:
                                    fx_ring(lab, m, _generous_clr(), v, f))
        if r["fill"]:
            scans[f"fill_enclosure/{ring}"] = (*_RANGE_FILL, lambda v, m=model, g=grw:
                                              fx_ring(lab, m, _generous_clr(), g, v))
    for model in lab.ringed_models():
        if model not in lab.scope["models"]:
            continue
        grw, fill = _ring_nominal(lab, lab.ring_of(model))
        for side in _SIDES:
            scans[f"ring_clearance/{model}/{side}"] = (
                *_RANGE_CLEARANCE, lambda v, m=model, s=side, g=grw, f=fill:
                    fx_ring(lab, m, {**_generous_clr(), s: v}, g, f))
        scans[f"device_gap_x/{model}"] = (*_RANGE_DEVICE_GAP, lambda v, m=model:
                                          fx_pair(lab, m, v, "x", "r0", "r0"))
        for oa, ob in _Y_PAIRS:
            scans[f"device_gap_y/{model}/{oa}_{ob}"] = (
                *_RANGE_DEVICE_GAP, lambda v, m=model, oa=oa, ob=ob: fx_pair(lab, m, v, "y", oa, ob))
    for model in _routed_models(lab):
        if model in lab.scope["models"]:
            scans[f"device_gap_x_routed/{model}"] = (*_RANGE_DEVICE_GAP, lambda v, m=model:
                                                     fx_routed_pair(lab, m, v))
    if lab.scope["tracks"]:
        scans["track_width"] = (*_RANGE_TRACK, lambda v: fx_wires(lab, v, None))
    return scans


def phase2_scans(lab: Lab) -> dict:
    rng = tuple(lab.spec.get("structure_gap_range", _RANGE_STRUCT_GAP))
    pairs = [(sa, sb) for sa, sb in itertools.combinations_with_replacement(structures(lab), 2)
             if f"{sa}|{sb}" in lab.scope["pairs"]]
    scans = {f"structure_gap/{sa}|{sb}": (*rng, lambda v, sa=sa, sb=sb:
                                          fx_struct_gap(lab, sa, sb, v))
             for sa, sb in pairs}
    rings = lab.spec["guard_rings"]
    scans |= {f"block_gap/{sa}|{sb}": (*rng, lambda v, sa=sa, sb=sb: fx_struct_gap(lab, sa, sb, v, edge=True))
              for sa, sb in pairs if sa in rings or sb in rings}
    if lab.scope["tracks"]:
        scans["track_space"] = (*_RANGE_TRACK, lambda v: fx_wires(lab, lab.tight["track_width"], v))
    return scans


# --- 4c. DRC passes ------------------------------------------------------------

def _chunk_gds(lab: Lab, cells: list, tag: str, pitch: float, write: bool) -> dict:
    """cells on a slot grid in one flat layout (written as GDS if write): {gds, top, width, ncol,
    regions, ly, cell}."""
    ncol = max(1, math.ceil(math.sqrt(len(cells))))
    out_ly = pya.Layout()
    out_ly.dbu = lab.ly.dbu
    top = out_ly.create_cell(f"CHAR_{tag}")
    regions = []
    for i, cid in enumerate(cells):
        x, y = (i % ncol) * pitch, (i // ncol) * pitch
        src = lab.ly.cell(cid)
        tgt = out_ly.create_cell(f"{src.name}_{i}")
        tgt.copy_tree(src)
        top.insert(pya.DCellInstArray(tgt.cell_index(), pya.DTrans(x, y)))
        regions.append(src.dbbox().moved(x, y).enlarged(_SLOT_MARGIN, _SLOT_MARGIN))
    top.flatten(True)
    gds = f"{_WORK_DIR}/{tag}.gds"
    if write:
        out_ly.write(gds)
    return {"gds": gds, "top": top.name, "width": top.dbbox().width(), "ncol": ncol, "regions": regions,
            "ly": out_ly, "cell": top}


def run_drc(lab: Lab, cells: list, tag: str, real: bool = False) -> list:
    """Place cells on a slot grid, check them with _RULES (in this Python) and _DECKS (klayout
    runs; real: every deck of spec['container']['drc'] as a program, no rules),
    return the set of violated rule names per cell (same order as `cells`),
    without the intrinsic rules of the models in that cell (a rule one PDK cell
    breaks on its own must still count for every other model). Large passes are split into chunk
    GDS of at most _DRC_MAX_CHUNK fixtures, checked workers() at a time (each
    fixture is still alone in its slot, so the result does not depend on the
    split). The slot pitch grows with the largest fixture."""
    biggest = max(max(lab.ly.cell(c).dbbox().width(), lab.ly.cell(c).dbbox().height()) for c in cells)
    pitch = float(max(_SLOT_PITCH, math.ceil(biggest + _SLOT_CLEAR)))    # float: DTrans(int, int) is (rot, mirror)
    par = workers()
    k = max(1, math.ceil(len(cells) / _DRC_MAX_CHUNK), min(par, len(cells) // _DRC_MIN_CHUNK))
    parts = [list(range(len(cells)))[j * len(cells) // k:(j + 1) * len(cells) // k] for j in range(k)]
    tags = [tag] if k == 1 else [f"{tag}_c{j}" for j in range(k)]
    rules = [] if real else _RULES
    checkers = lab.spec["container"]["drc"] if real or _DECKS is None else _DECKS
    pack = _Progress(f"{tag}_pack", k)
    chunks = []
    for idx, t in zip(parts, tags):
        chunks.append(_chunk_gds(lab, [cells[i] for i in idx], t, pitch, write=bool(checkers)))
        pack.step()

    t0 = time.time()
    prog = _Progress(tag, k)

    def check(ch_tag):
        ch, t, c0 = *ch_tag, time.time()
        mk = [(f"klayout:{m[0]}", *m[1:]) for m in drc_rules.markers(rules, ch["ly"], ch["cell"])]
        if checkers:
            mk += drc_tools.all_markers(checkers, ch["gds"], ch["top"], t, _WORK_DIR)
        prog.step(chunk_s=round(time.time() - c0, 1), fixtures=len(ch["regions"]))
        return mk

    if not checkers:
        markers = [check(ct) for ct in zip(chunks, tags)]
    else:
        with ThreadPoolExecutor(max_workers=min(par, k)) as ex:      # threads only wait on klayout processes
            markers = list(ex.map(check, zip(chunks, tags)))
    logger.info("DRC %s: %d fixtures in %d chunk(s), %d parallel, %d markers in %.0f s", tag, len(cells), k,
                min(par, k), sum(map(len, markers)), time.time() - t0)

    fails: list = [set() for _ in cells]
    unassigned = 0
    for idx, ch, mk in zip(parts, chunks, markers):
        for rule, x1, y1, x2, y2 in mk:
            cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
            col = int(math.floor((cx + _SLOT_MARGIN) / pitch))
            row = int(math.floor((cy + _SLOT_MARGIN) / pitch))
            i = row * ch["ncol"] + col
            if 0 <= col < ch["ncol"] and 0 <= i < len(idx) and ch["regions"][i].contains(pya.DPoint(cx, cy)):
                fails[idx[i]].add(rule)
            else:
                unassigned += 1
    if unassigned:
        logger.warning("DRC %s: %d markers outside every fixture", tag, unassigned)
    never = set(lab.spec.get("drc_ignore", []))       # whole-layout rules, meaningless per fixture
    return [f - never - set().union(*(lab.intrinsic.get(m, set()) for m in lab.models_in.get(c, ())))
            for f, c in zip(fails, cells)]


def baseline(lab: Lab) -> dict:
    """Rules broken by a model on its own (ringed models in a generous ring,
    the others bare): intrinsic to the PCell, not caused by any distance.
    Raises when our ring is the cause (the PCell with its own ring, spec "own_ring",
    does not break the rule): that means missing layers, not an intrinsic limit of the PCell."""
    jobs, refs = [], []
    for model, d in lab.spec["devices"].items():
        if model not in lab.scope["models"]:
            continue
        ring = lab.ring_of(model)
        if ring:
            jobs.append((model, fx_ring(lab, model, _generous_clr(), *_ring_nominal(lab, ring))))
            refs.append((model, lab.variant(d["pcell"], {**d["fixed"], **d["own_ring"], **sample_params(lab, model)})))
        else:
            cell = lab.new_cell()
            place(lab, cell, lab.device(model), 0.0, 0.0)
            jobs.append((model, cell.cell_index()))
    if not jobs:
        return {}
    # the real decks: an intrinsic rule the rule table skips must still be listed (export_gds and
    # the real-deck verify exclude only listed rules)
    fails = run_drc(lab, [c for _, c in jobs + refs], "baseline", real=True)
    own = {m: f for (m, _), f in zip(jobs, fails)}
    ref = {m: f for (m, _), f in zip(refs, fails[len(jobs):])}
    ring_bugs = {m: sorted(own[m] - f) for m, f in ref.items() if own[m] - f}
    if ring_bugs:
        raise RuntimeError(f"rules broken in our ring but not in the PCell's own ring: {ring_bugs}")
    return {m: sorted(f) for m, f in own.items() if f}


def scan_all(lab: Lab, scans: dict, tag: str) -> dict:
    """Coarse pass over every scan range, fine pass (PDK grid) around every
    pass/fail transition. Returns key -> {value: set(violated rules)}."""
    grid = lab.spec["grid"]
    samples: dict = {k: {} for k in scans}
    if not scans:
        return {}

    def _pass(jobs: list, t: str) -> None:
        prog = _Progress(f"{t}_build", len(jobs))
        cells = []
        for k, v in jobs:
            cells.append(scans[k][2](v))
            prog.step()
        fails = run_drc(lab, cells, t)
        for (k, v), f in zip(jobs, fails):
            samples[k][v] = f

    _pass([(k, v) for k, (lo, hi, _) in scans.items()
           for v in frange(lo, hi, _COARSE_STEP, grid)], f"{tag}_coarse")
    fine = []
    for k, s in samples.items():
        vs = sorted(s)
        for a, b in zip(vs, vs[1:]):
            if bool(s[a]) != bool(s[b]):
                fine += [(k, v) for v in frange(a, b, grid, grid)[1:-1]]
    if fine:
        _pass(fine, f"{tag}_fine")
    return {k: summarize(s) for k, s in samples.items()}


def summarize(samples: dict) -> dict:
    """min = smallest sampled value from which on every larger sample passes;
    pass_intervals = runs of consecutive passing samples."""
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


def _min(raw: dict, key: str) -> float:
    if "min" not in raw[key]:
        raise RuntimeError(f"{key}: {raw[key]['error']}")
    return raw[key]["min"]


# --- 4d. Verification of the combined minima -----------------------------------

def verify(lab: Lab, pdk: dict) -> dict:
    """Every ringed model as a 2x2 array (upper row r180, gates facing) at its
    min gaps inside a tight ring, every structure pair at its min gap, and
    every shared ring edge. All must be DRC-clean."""
    jobs, sc = [], lab.scope
    for model in lab.ringed_models():
        if model not in sc["models"]:
            continue
        ring = lab.ring_of(model)
        t = lab.tight["models"][model]
        clr, gx, gy = t["clearance"], t["gap"]["x"], t["gap"]["y"]["r0_r180"]
        lr = max(clr["left"], clr["right"])
        cell = lab.new_cell("V")
        dev = lab.device(model)
        b00 = place(lab, cell, dev, 0.0, 0.0, "r0")
        b10 = place(lab, cell, dev, b00.right + gx, 0.0, "r0")
        b01 = place(lab, cell, dev, 0.0, b00.top + gy, "r180")
        b11 = place(lab, cell, dev, b01.right + gx, b01.bottom, "r180")
        merge_fill(lab, cell, model, b00 + b10)
        merge_fill(lab, cell, model, b01 + b11)
        # the r180 row shows its device-frame bottom side to the ring top
        add_ring(lab, cell, ring, b00 + b10 + b01 + b11,
                 {"left": lr, "right": lr, "bottom": clr["bottom"], "top": clr["bottom"]},
                 *lab.tight["rings"][ring])
        jobs.append((f"tight_ring_2x2/{model}", cell.cell_index()))
    for model in _routed_models(lab):
        if model in sc["models"]:
            jobs.append((f"routed_pair/{model}", fx_routed_pair(lab, model, lab.tight["models"][model]["gap"]["x_routed"])))
    if sc["tracks"]:
        tr = pdk["tracks"]
        jobs.append(("tracks", fx_wires(lab, tr["width"], tr["space"])))
    for key, g in pdk["structure_gap"].items():
        if key not in sc["pairs"]:
            continue
        sa, sb = key.split("|")
        if "min" in g:
            jobs.append((f"structure_gap/{key}", fx_struct_gap(lab, sa, sb, g["min"])))
        if sa == sb and "shared_edge_gap" in g:
            jobs.append((f"shared_edge/{key}", fx_struct_gap(lab, sa, sb, g["shared_edge_gap"])))
    jobs += [(f"frame_wall/{n}", fx_frame_wall(lab, n)) for n, r in lab.spec["guard_rings"].items()
             if "frame" in r and n in sc["rings"]]
    for key, g in pdk["block_gap"].items():
        if key not in sc["pairs"]:
            continue
        jobs.append((f"block_gap/{key}", fx_struct_gap(lab, *key.split("|"), g["min"], edge=True)))
    if not jobs:
        return {}
    fails = run_drc(lab, [c for _, c in jobs], "verify", real=True)     # the real decks check the minima
    return {k: (sorted(f) if f else "clean") for (k, _), f in zip(jobs, fails)}


# --- 4e. Assemble pdk.json -----------------------------------------------------

def scope_of(lab: Lab, models, old: dict | None) -> dict:
    """What this run measures: {"models", "rings", "pairs", "tracks"}. models None: everything.
    Else the netlist's models plus the DRC samples of their classes, the rings they use (and
    frames around those) with the rings' sample models, the structure pairs among the rings
    and ringless classes in use; minus what old (the PDK's pdk.json) already holds."""
    spec = lab.spec
    if models is None:
        names = structures(lab)
        return {"models": set(spec["devices"]), "rings": set(spec["guard_rings"]), "tracks": True,
                "pairs": {f"{a}|{b}" for a, b in itertools.combinations_with_replacement(names, 2)}}
    unknown = sorted(set(models) - set(spec["devices"]))
    if unknown:
        raise ValueError(f"models not in {spec['pdk']} characterize.json: {unknown}")
    classes = {spec["devices"][m]["class"] for m in models}
    need = set(models) | {spec["drc_samples"][c]["model"] for c in classes if c in spec["drc_samples"]}
    rings = {lab.ring_of(m) for m in need} - {None}
    rings |= {n for n, r in spec["guard_rings"].items() if "frame" in r and r["frame"]["around"] in rings}
    need |= {lab.ring_sample(r) for r in rings}
    used = rings | {c for c in classes if c in spec["drc_samples"]
                    and not any(c in r["for_class"] for r in spec["guard_rings"].values())}
    names = [n for n in structures(lab) if n in used]
    pairs = {f"{a}|{b}" for a, b in itertools.combinations_with_replacement(names, 2)}
    old = old or {}
    return {"models": need - set(old.get("devices", {})), "rings": rings - set(old.get("guard_rings", {})),
            "pairs": pairs - set(old.get("structure_gap", {})), "tracks": "tracks" not in old}


def spec_key(spec_path) -> str:
    """sha256 of what the measured values depend on: characterize.json, the DRC decks and the
    PCell macro. An append to a pdk.json with another key is refused."""
    spec = pdk_tree.load(spec_path)
    h = hashlib.sha256(Path(spec_path).read_bytes())
    for f in [c["deck"] for c in spec["container"]["drc"]] + [spec["container"]["pcell_macro"]]:
        h.update(Path(os.path.expandvars(f)).read_bytes())
    return h.hexdigest()


def characterize(spec: dict, models=None, old: dict | None = None, key: str = "") -> dict:
    """pdk.json of spec; with models (a netlist's), only what old (the PDK's pdk.json) lacks is
    measured and appended to it (scope_of)."""
    lab = Lab(spec)
    lab.scope = sc = scope_of(lab, models, old)
    logger.info("scope: %d models, %d rings, %d structure pairs, tracks %s", len(sc["models"]), len(sc["rings"]),
                len(sc["pairs"]), sc["tracks"])
    pdk = copy.deepcopy(old) if old else {
        "_generated": None,
        **{k: spec[k] for k in ("pdk", "library", "technology", "dbu", "grid",
                                "netlist_defaults", "netlist_copies", "layout_policy", "routing")},
        "devices": {}, "guard_rings": {}, "structure_gap": {}, "block_gap": {}, "intrinsic_violations": {},
    }
    pdk["_generated"] = {"by": "characterize_pdk.py", "spec": "characterize.json",
                         "date": time.strftime("%Y-%m-%d %H:%M"), "key": key}
    with run_log.stage("fits", models=len(sc["models"])):
        fits = fit_devices(spec, sc["models"])
    for model, d in spec["devices"].items():
        if model not in sc["models"]:
            continue
        pdk["devices"][model] = {
            **{k: d[k] for k in ("class", "device_group", "terminals", "pcell", "fixed", "map",
                                 "snap_params", "merge_layers")},
            **{k: d[k] for k in ("series", "limits") if k in d},
            "ring": lab.ring_of(model),
            **fits[model],
        }
    for ring, r in spec["guard_rings"].items():
        if ring not in sc["rings"]:
            continue
        pdk["guard_rings"][ring] = {
            **{k: r[k] for k in ("pcell", "fixed", "map", "opening", "tap_layer", "tap_band", "for_class")},
            "footprint": fit_footprint(lab, r, {}),
            **({"frame": r["frame"]} if "frame" in r else {}),
        }
    logger.info("footprints fitted: %d devices, %d rings", len(sc["models"]), len(sc["rings"]))

    with run_log.stage("baseline", models=len(sc["models"])):
        pdk["intrinsic_violations"].update(baseline(lab))
    lab.intrinsic = {m: set(rules) for m, rules in pdk["intrinsic_violations"].items()}
    if lab.intrinsic:
        logger.warning("intrinsic PCell violations of %d models (ignored in fixtures holding that model): %s",
                       len(lab.intrinsic), sorted(lab.intrinsic))

    with run_log.stage("phase1", models=len(sc["models"]), rings=len(sc["rings"])):
        raw = scan_all(lab, phase1_scans(lab), "phase1")
    lab.tight = {"rings": {}, "models": {}}
    for ring, r in spec["guard_rings"].items():
        if ring not in pdk["guard_rings"]:
            continue
        g = pdk["guard_rings"][ring]
        if ring in sc["rings"]:
            if "frame" in r:
                g["grw_min"], g["fill"] = r["grw_nominal"], [{**f, "relative_to": "tap_layer"} for f in r["fill"]]
            else:
                g["grw_min"] = _min(raw, f"grw_min/{ring}")
                g["fill"] = [{**f, "enclosure": _min(raw, f"fill_enclosure/{ring}"), "relative_to": "tap_layer"}
                             for f in r["fill"]]
        lab.tight["rings"][ring] = (g["grw_min"], g["fill"][0]["enclosure"] if g["fill"] else 0.0)
        if ring in sc["rings"]:
            g["tap_inset"] = ring_inset(lab, ring)
    for model in lab.ringed_models():
        if model not in sc["models"]:
            if "clearance" in pdk["devices"].get(model, {}):
                lab.tight["models"][model] = {k: pdk["devices"][model][k] for k in ("clearance", "gap")}
            continue
        t = {"clearance": {s: _min(raw, f"ring_clearance/{model}/{s}") for s in _SIDES},
             "gap": {"x": _min(raw, f"device_gap_x/{model}"),
                     "y": {f"{a}_{b}": _min(raw, f"device_gap_y/{model}/{a}_{b}") for a, b in _Y_PAIRS}}}
        if model in _routed_models(lab):
            t["gap"]["x_routed"] = _min(raw, f"device_gap_x_routed/{model}")
        lab.tight["models"][model] = t
        pdk["devices"][model].update(t)
    lab.tight["track_width"] = _min(raw, "track_width") if sc["tracks"] else pdk["tracks"]["width"]

    with run_log.stage("phase2", pairs=len(sc["pairs"])):
        raw2 = scan_all(lab, phase2_scans(lab), "phase2")
    if sc["tracks"]:
        space = _min(raw2, "track_space")
        pdk["tracks"] = {"layer": spec["tracks"]["layer"], "width": lab.tight["track_width"], "space": space,
                         "pitch": snap(lab.tight["track_width"] + space, spec["grid"])}
    for key, v in raw2.items():
        if key == "track_space":
            continue
        section, pair = key.split("/", 1)
        sa, sb = pair.split("|")
        rings = spec["guard_rings"]
        if section == "structure_gap" and sa == sb and sa in rings and "frame" not in rings[sa]:
            v["shared_edge_gap"] = shared_edge_gap(lab, sa)
        pdk[section][pair] = v
    for section in ("structure_gap", "block_gap"):       # rules the checkers do not (fully) have
        for pair, gap in spec["structure_gap_min"].items():
            if pair in sc["pairs"] and pair in pdk[section]:
                pdk[section][pair]["min"] = max(pdk[section][pair]["min"], gap)

    with run_log.stage("verify"):
        checks = verify(lab, pdk)
    for key, v in checks.items():
        if key.startswith("shared_edge/"):
            pdk["structure_gap"][key.split("/", 1)[1]]["shared_edge_drc"] = v
    place_diagnostics(pdk, {**raw, **raw2}, checks)
    bad = {k: v for k, v in checks.items() if v != "clean"}
    if bad:
        logger.warning("verification failures: %s", bad)
    return pdk


def place_diagnostics(pdk: dict, scans: dict, checks: dict) -> None:
    """Scan diagnostics (pass_intervals, limited_by) and verification results
    stored next to the value they explain: devices[m].scans mirrors
    devices[m].clearance / gap, guard_rings[r].scans, tracks.scans; scans' own
    min is that value, so it is not stored twice."""
    def diag(key: str) -> dict:
        return {"pass_intervals": scans[key]["pass_intervals"], "limited_by": scans[key]["limited_by"]}

    for ring, g in pdk["guard_rings"].items():
        if f"grw_min/{ring}" not in scans and f"frame_wall/{ring}" not in checks:
            continue
        if "frame" in g:
            g["verification"] = checks[f"frame_wall/{ring}"]
            continue
        g["scans"] = {"grw_min": diag(f"grw_min/{ring}")}
        if f"fill_enclosure/{ring}" in scans:
            g["scans"]["fill_enclosure"] = diag(f"fill_enclosure/{ring}")
    for model, d in pdk["devices"].items():
        if "clearance" not in d or f"device_gap_x/{model}" not in scans:
            continue
        d["scans"] = {"clearance": {s: diag(f"ring_clearance/{model}/{s}") for s in _SIDES},
                      "gap": {"x": diag(f"device_gap_x/{model}"),
                              "y": {f"{a}_{b}": diag(f"device_gap_y/{model}/{a}_{b}") for a, b in _Y_PAIRS}}}
        if f"device_gap_x_routed/{model}" in scans:
            d["scans"]["gap"]["x_routed"] = diag(f"device_gap_x_routed/{model}")
        d["verification"] = {k: checks[f"{k}/{model}"] for k in ("tight_ring_2x2", "routed_pair")
                             if f"{k}/{model}" in checks}
    if "track_width" in scans:
        pdk["tracks"]["scans"] = {"width": diag("track_width"), "space": diag("track_space")}
        pdk["tracks"]["verification"] = checks["tracks"]
    for pair, g in pdk["structure_gap"].items():
        if f"structure_gap/{pair}" in checks:
            g["verification"] = checks[f"structure_gap/{pair}"]
    for pair, g in pdk["block_gap"].items():
        if f"block_gap/{pair}" in checks:
            g["verification"] = checks[f"block_gap/{pair}"]


def write_pdk(pdk: dict, refs: dict, path) -> None:
    """pdk.json as a compact tree (pdk_tree), checked to expand back to pdk."""
    text = pdk_tree.dumps(pdk_tree.compress(pdk, refs, _FACTOR)) + "\n"    # raises before the file is touched
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


# =============================================================================
# 5. ENTRY POINT
# =============================================================================

def run(spec: dict, models=None, old: dict | None = None, key: str = "") -> dict:
    for name in ("pdk", "container", "library", "dbu", "grid", "netlist_defaults",
                 "netlist_copies", "devices", "guard_rings", "drc_samples",
                 "channel_layer", "sd_via", "tracks", "layout_policy", "pins", "routing",
                 "block_edge", "structure_gap_min"):
        if name not in spec:
            raise KeyError(f"run: spec missing {name!r}")
    return characterize(spec, models, old, key)


def characterize_file(spec_path, out_path: str, models=None, old: dict | None = None, key: str = "") -> None:
    with open(spec_path, encoding="utf-8") as f:
        tree = json.load(f)
    pdk = run(pdk_tree.expand(tree), models, old, key)
    with open(f"{_WORK_DIR}/pdk_plain.json", "w", encoding="utf-8") as f:
        json.dump(pdk, f)       # the run's result even if write_pdk fails (re-compress it, no 25-min rerun)
    layers = {k: v for k, v in tree.get("@refs", {}).items() if isinstance(v, list)}
    write_pdk(pdk, layers, out_path)
    logger.info("wrote %s", out_path)


def main_fit_worker(spec_path: str, model: str, out_path: str) -> None:
    """One fit_devices job (child process, $PDK set by the parent); the file is written only on success."""
    spec = pdk_tree.load(spec_path)
    klayout_job.load_pcells(spec["container"]["pcell_macro"])
    fit = fit_one(Lab(spec), model)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(fit, f)


def record_rules(checkers: list, required: bool) -> tuple:
    """(rules checked in this Python, decks left to run as programs) of the spec's container.drc.
    A KLayout deck that records into a non-empty table is checked in-process (its skipped rules
    are logged; verify still runs the real deck); any other deck (not KLayout, unreadable or
    encrypted, recording fails or gives nothing) runs as a program, or raises when required
    (--checker rules)."""
    rules, decks = [], []
    for chk in checkers:
        name = Path(os.path.expandvars(chk["deck"])).name
        try:
            if chk["tool"] != "klayout":
                raise ValueError(f"tool {chk['tool']!r} is not klayout")
            rows = drc_rules.record(chk["deck"], chk["vars"], chk.get("patch", []))
            if not rows:
                raise ValueError("the recorded table is empty")
        except (ValueError, OSError, UnicodeDecodeError, ET.ParseError, json.JSONDecodeError,
                subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
            if required:
                raise
            logger.warning("deck %s runs as a program (not recordable: %s)", name, exc)
            decks.append(chk)
            continue
        ok, skipped = drc_rules.split(rows)
        logger.info("rules of %s: %d checked, %d skipped: %s", name, len(ok), len(skipped),
                    sorted({r["rule"] for r in skipped}))
        rules += ok
    return rules, decks


def main() -> None:
    if len(sys.argv) == 5 and sys.argv[1] == "--fit":
        main_fit_worker(*sys.argv[2:])
        return
    ap = argparse.ArgumentParser(description="Characterise a PDK's PCells into pdk.json.")
    ap.add_argument("spec", help="<pdk_dir>/characterize.json")
    ap.add_argument("--checker", choices=("auto", "decks", "rules"), default="auto",
                    help="auto: every recordable KLayout deck checked in this Python (drc_rules), the "
                         "others run as programs; decks: all run as programs; rules: all recorded "
                         "(error if one cannot be). verify always runs the real decks")
    ap.add_argument("--models", choices=("all", "netlist"), default="all",
                    help="all: measure everything, write a new pdk.json; netlist: only what --netlist "
                         "needs and <pdk_dir>/pdk.json lacks, appended to it")
    ap.add_argument("--netlist", help="SPICE netlist (with --models netlist)")
    ap.add_argument("--dry-run", dest="dry_run", action="store_true",
                    help="measure nothing: the result event lists what would be measured, unknown "
                         "netlist models, whether pdk.json's key matches, and estimate_s")
    ap.add_argument("--log", nargs="?", const="", default=None,
                    help="run events as JSON lines on stderr and in this file; without a file: stderr "
                         "only (lib/run_log.py: stage, progress, log, result, error)")
    args = ap.parse_args()
    if (args.models == "netlist") != bool(args.netlist):
        ap.error("--netlist goes with --models netlist (and only with it)")
    run_log.setup(args.log)
    if run_log.active():            # logger records as log events, nothing else on stderr
        root = logging.getLogger()
        for h in list(root.handlers):
            root.removeHandler(h)
        root.addHandler(run_log.EventHandler())
    try:
        _main(args)
    except (Exception, SystemExit) as exc:
        if not run_log.active() or isinstance(exc, SystemExit) and not exc.code:
            raise
        run_log.event("error", msg=str(exc) if isinstance(exc, SystemExit) else f"{type(exc).__name__}: {exc}",
                      traceback=traceback.format_exc())
        sys.exit(1)


def _dry_run(args, spec: dict, spec_path: Path, key: str, t0: float) -> None:
    """What `--models` would measure now, without measuring (no PCells, no DRC)."""
    out = spec_path.parent / "pdk.json"
    old = pdk_tree.load(out) if out.exists() else None
    key_matches = None if old is None else old.get("_generated", {}).get("key") == key
    models, unknown = None, []
    if args.models == "netlist":
        found = pdk_detect.models_in(args.netlist)
        unknown = sorted(m for m in found if m not in spec["devices"])
        models = sorted(m for m in found if m in spec["devices"])
    run_log.event("run_start", spec=str(spec_path), pdk=spec["pdk"], models=args.models, netlist=args.netlist,
                  checker=args.checker, appends_to=str(out) if key_matches and models is not None else None)
    sc = scope_of(SpecView(spec), models, old if key_matches else None)
    run_log.event("result", path=None, dry_run=True, models=sorted(sc["models"]), rings=sorted(sc["rings"]),
                  pairs=len(sc["pairs"]), tracks=sc["tracks"], unknown_models=unknown, key_matches=key_matches,
                  estimate_s=round(_EST_BASE_S + _EST_MODEL_S * len(sc["models"]) if sc["models"] or sc["pairs"]
                                   or sc["rings"] or sc["tracks"] else 0.0),
                  elapsed_s=round(time.time() - t0, 1))


def _main(args) -> None:
    global _WORK_DIR, _RULES, _DECKS
    t0 = time.time()
    spec_path = Path(args.spec).resolve()
    spec = pdk_tree.load(spec_path)
    klayout_job.pdk_env(spec["pdk"])
    key = spec_key(spec_path)
    models, old = None, None
    if args.dry_run:
        _dry_run(args, spec, spec_path, key, t0)
        return
    if args.models == "netlist":
        models = sorted(pdk_detect.models_in(args.netlist))
        out = spec_path.parent / "pdk.json"
        if out.exists():
            old = pdk_tree.load(out)
            if old.get("_generated", {}).get("key") != key:
                sys.exit(f"{out} was made from another characterize.json, deck or PCell macro "
                         f"(key differs): run --models all once")
    run_log.event("run_start", spec=str(spec_path), pdk=spec["pdk"], models=args.models, netlist=args.netlist,
                  checker=args.checker, appends_to=str(spec_path.parent / "pdk.json") if old else None)
    klayout_job.load_pcells(spec["container"]["pcell_macro"])
    if args.checker != "decks":
        _RULES, _DECKS = record_rules(spec["container"]["drc"], required=args.checker == "rules")
    _WORK_DIR = tempfile.mkdtemp(prefix="alda_char_")
    logger.info("work dir %s", _WORK_DIR)
    characterize_file(spec_path, f"{_WORK_DIR}/pdk.json", models, old, key)
    shutil.copy(f"{_WORK_DIR}/pdk.json", spec_path.parent / "pdk.json")
    shutil.rmtree(_WORK_DIR)
    logger.info("wrote %s", spec_path.parent / "pdk.json")
    run_log.event("result", path=str(spec_path.parent / "pdk.json"), elapsed_s=round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
