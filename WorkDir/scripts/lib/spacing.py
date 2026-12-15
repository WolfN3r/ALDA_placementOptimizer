"""
DRC block-to-block spacing for placement decode().

compute_block_spacing(block_a, block_b) → SpacingResult
Called inside every topology decode() to determine required clearance
between adjacent block envelopes. Backed by gpdk090_device_rules.json.

Classification and spacing values mirror drc_checker._classify_pair and
_get_required_spacing, so placement positions satisfy the same rules DRC
verification enforces.

A LUT over all (device_type_a, device_type_b) pairs is built on the first
call and reused thereafter — no file I/O or dict traversal during the SA
hot loop.

A block mixing device types (digital proximity composite) carries them joined
by MIXED_TYPE_SEP, e.g. "nmos_rvt+pmos_rvt"; its spacing is the worst case over
its member types.

Blocks of a characterised PDK (012) carry a spacing_key "<pdk>:<ring or ringless
class>" instead: their spacing is the measured gap of the pair in
pdk/<pdk>/pdk.json (block_gap, structure_gap without a ring), the same in x and y.
Rings of equal potential are never merged, so the bulk net does not matter.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Iterable, NamedTuple

import pcell
import pdk_fallback

# =============================================================================
# CONSTANTS
# =============================================================================
_RULES_PATH = Path(__file__).parent.parent.parent / "myPDK" / "gpdk090_device_rules.json"
_GPDK_TECH_PATH = _RULES_PATH.parent / "gpdk090_tech_simple.json"

# Fallback spacings (µm) when a PDK entry is missing — worst-case safe values
# matching same_cellNames minimums so unknown types never violate that category.
_DEFAULT_X_SPACING = 2.0
_DEFAULT_Y_SPACING = 3.0

MIXED_TYPE_SEP = "+"
_PDK_SEP = ":"          # in a spacing_key, never in a gpdk090 device type

# Manufacturing grid (µm): gpdk090_tech_simple.json manufacturing_grid = sky130 pdk.json grid.
# Every placed block origin must be a multiple of it (KLayout x.1b OFFGRID).
# 101 stops when the PDK's own grid (pdk_grid) differs.
GRID = 0.005
_GRID_TOL = 1e-6        # in grid units: float noise, not a real step

_rules_cache: dict | None = None
_pdk_cache: dict[str, dict] = {}
_lut_cache: dict[tuple[str, str], "SpacingResult"] | None = None


def _load_rules() -> dict:
    global _rules_cache
    if _rules_cache is None:
        with open(_RULES_PATH, encoding="utf-8") as f:
            _rules_cache = json.load(f)
    return _rules_cache


# =============================================================================
# PUBLIC API
# =============================================================================

def pdk_grid(technology: str) -> float:
    """Manufacturing grid (µm) of the PDK named in the blocks JSON (`technology`); a pCell-model
    PDK (WorkDir/pdk/<name>/devices_<name>.json) first."""
    if (pcell._PDK_ROOT / technology / f"devices_{technology}.json").exists():
        return pcell.load_pdk(technology)["grid"]
    for folder in pcell.pdk_dirs().values():
        pdk = json.loads((folder / "pdk.json").read_text(encoding="utf-8"))
        if pdk["pdk"] == technology:
            return pdk["grid"]
    tech = json.loads(_GPDK_TECH_PATH.read_text(encoding="utf-8"))["technology_info"]
    if technology == tech["name"]:
        return tech["manufacturing_grid"]
    raise KeyError(f"pdk_grid: unknown technology '{technology}'")


def snap_to_grid(v: float) -> float:
    return round(round(v / GRID) * GRID, 6)


def snap_up_to_grid(v: float) -> float:
    """Smallest grid multiple >= v (a value already on the grid stays)."""
    return round(math.ceil(v / GRID - _GRID_TOL) * GRID, 6)


def snap_down_to_grid(v: float) -> float:
    """Largest grid multiple <= v (a value already on the grid stays)."""
    return round(math.floor(v / GRID + _GRID_TOL) * GRID, 6)


class SpacingResult(NamedTuple):
    x_spacing: float  # required horizontal clearance (right edge A → left edge B)
    y_spacing: float  # required vertical clearance  (top edge A → bottom edge B)


def spacing_key(block: dict) -> str:
    """What the block's spacing depends on: its spacing_key (012), else its device type."""
    return block.get("spacing_key") or block.get("device_type", "")


def gap_table(blocks: Iterable[dict]) -> dict[tuple[str, str], tuple[float, float, bool]]:
    """
    (x_spacing, y_spacing, is_wpe_pair) for every ordered pair of the blocks' spacing keys, from
    compute_block_spacing and is_wpe_pair: built once per problem, one lookup in the hot loops.
    """
    reps = {spacing_key(b): b for b in blocks}
    table: dict[tuple[str, str], tuple[float, float, bool]] = {}
    for ka, a in reps.items():
        for kb, b in reps.items():
            sp = compute_block_spacing(a, b)
            table[ka, kb] = (sp.x_spacing, sp.y_spacing, is_wpe_pair(a, b))
    return table


def _pdk_spacing(key_a: str, key_b: str, blocks: list[str]) -> SpacingResult:
    (pdk_name, a), (_, b) = key_a.split(_PDK_SEP), key_b.split(_PDK_SEP)
    if pdk_name not in _pdk_cache:
        _pdk_cache[pdk_name] = pcell.load_pdk(pdk_name)
    pdk = _pdk_cache[pdk_name]
    entry = next((s[k] for s in (pdk["block_gap"], pdk["structure_gap"]) for k in (f"{a}|{b}", f"{b}|{a}") if k in s), None)
    if entry is None:
        worst = max(e["min"] for s in (pdk["block_gap"], pdk["structure_gap"]) for e in s.values())
        gap = pdk_fallback.use("block_gap", f"{pdk_name}:{a}|{b}", blocks, worst, f"{pdk_name} worst gap")
        return SpacingResult(gap, gap)
    return SpacingResult(entry["min"], entry["min"])


def compute_block_spacing(block_a: dict, block_b: dict) -> SpacingResult:
    """
    Return minimum DRC clearance between two block envelopes.

    Classification uses the device_topology decision tree (same as
    drc_checker._classify_pair).  Values come from between_topologies (same
    as drc_checker._get_required_spacing).  A module-level LUT is built on
    the first call; SA hot-loop iterations cost only a single dict lookup.

    block_a / block_b must contain key "device_type" matching PDK names, or "spacing_key".
    """
    global _lut_cache
    dt_a: str = spacing_key(block_a)
    dt_b: str = spacing_key(block_b)

    if _lut_cache is None:
        # A PDK run never needs the gpdk090 table; a gpdk090 type seen later is classified on the fly.
        _lut_cache = {} if _PDK_SEP in dt_a and _PDK_SEP in dt_b else _build_lut(_load_rules())

    result = _lut_cache.get((dt_a, dt_b))
    if result is None and (MIXED_TYPE_SEP in dt_a or MIXED_TYPE_SEP in dt_b):
        parts = [
            compute_block_spacing({"device_type": a}, {"device_type": b})
            for a in dt_a.split(MIXED_TYPE_SEP) for b in dt_b.split(MIXED_TYPE_SEP)
        ]
        result = SpacingResult(max(s.x_spacing for s in parts), max(s.y_spacing for s in parts))
        _lut_cache[(dt_a, dt_b)] = _lut_cache[(dt_b, dt_a)] = result
    elif result is None and _PDK_SEP in dt_a and _PDK_SEP in dt_b:
        blocks = [str(blk["block_id"]) for blk in (block_a, block_b) if "block_id" in blk]
        result = _lut_cache[(dt_a, dt_b)] = _lut_cache[(dt_b, dt_a)] = _pdk_spacing(dt_a, dt_b, blocks)
    elif result is None:
        # Type not seen at LUT-build time (e.g. block has a new/unknown device_type).
        # Classify on-the-fly and cache the result for subsequent calls.
        rules = _load_rules()
        category = _classify(dt_a, dt_b, rules.get("device_topology", {}))
        result = _resolve(category, rules.get("between_topologies", {}))
        _lut_cache[(dt_a, dt_b)] = result
        _lut_cache[(dt_b, dt_a)] = result   # spacing is symmetric

    return result


# =============================================================================
# INTERNAL — LUT CONSTRUCTION
# =============================================================================

def _classify(dt_a: str, dt_b: str, device_topology: dict) -> str:
    """
    Return the between_topologies category key for a device-type pair.

    Decision tree (mirrors drc_checker._classify_pair):
      same type                           → same_cellNames
      either type unknown in PDK          → different_deviceGroups  (worst case)
      device_group differs                → different_deviceGroups
      same group, bulk differs            → different_bulks
      same group, same bulk, diff type    → same_deviceGroups
    """
    if dt_a == dt_b:
        return "same_cellNames"
    info_a = device_topology.get(dt_a)
    info_b = device_topology.get(dt_b)
    # Guard against non-dict entries (e.g. "_comment" keys in the JSON)
    if not isinstance(info_a, dict) or not isinstance(info_b, dict):
        return "different_deviceGroups"
    if info_a.get("device_group") != info_b.get("device_group"):
        return "different_deviceGroups"
    if info_a.get("bulk") != info_b.get("bulk"):
        return "different_bulks"
    return "same_deviceGroups"


def _resolve(category: str, between_topologies: dict) -> SpacingResult:
    """
    Map a between_topologies category to a SpacingResult.

    WPE entries use WPE_active / WPE_poly keys; all others use active / poly.
    (Mirrors drc_checker._get_required_spacing for the between_topologies path.)
    """
    entry = between_topologies.get(category, {})
    if "WPE_active" in entry:
        x_sp = float(entry["WPE_active"])
        y_sp = float(entry["WPE_poly"])
    elif "active" in entry and "poly" in entry:
        x_sp = float(entry["active"])
        y_sp = float(entry["poly"])
    else:
        x_sp, y_sp = pdk_fallback.use("between_topologies", category, [],
                                      (_DEFAULT_X_SPACING, _DEFAULT_Y_SPACING), "spacing._DEFAULT_X/Y_SPACING")
    return SpacingResult(x_spacing=max(0.0, x_sp), y_spacing=max(0.0, y_sp))


# ---------------------------------------------------------------------------
# WPE pair detection (cached LUT — same pattern as _lut_cache)
# ---------------------------------------------------------------------------

_WPE_CATEGORIES: frozenset[str] = frozenset({"different_bulks", "different_deviceGroups"})
_wpe_lut_cache: dict[tuple[str, str], bool] | None = None


def is_wpe_pair(block_a: dict, block_b: dict) -> bool:
    """
    Return True when the block pair requires WPE corner-distance rules. Pairs with a
    PDK spacing_key always do: their gaps are Euclidean DRC distances (nwell.2a, ...).

    Backed by the same device_topology as compute_block_spacing.  A module-level
    LUT is built on the first call — O(1) per lookup in the SA hot loop.
    """
    global _wpe_lut_cache
    dt_a: str = spacing_key(block_a)
    dt_b: str = spacing_key(block_b)
    if _PDK_SEP in dt_a and _PDK_SEP in dt_b:
        return True
    if _wpe_lut_cache is None:
        _wpe_lut_cache = _build_wpe_lut(_load_rules())
    if MIXED_TYPE_SEP in dt_a or MIXED_TYPE_SEP in dt_b:
        return any(_wpe_lut_cache.get((a, b), False)
                   for a in dt_a.split(MIXED_TYPE_SEP) for b in dt_b.split(MIXED_TYPE_SEP))
    return _wpe_lut_cache.get((dt_a, dt_b), False)


def _build_wpe_lut(rules: dict) -> dict[tuple[str, str], bool]:
    device_topology = rules.get("device_topology", {})
    types = [k for k, v in device_topology.items() if isinstance(v, dict)] + [""]
    lut: dict[tuple[str, str], bool] = {}
    for dt_a in types:
        for dt_b in types:
            cat = _classify(dt_a, dt_b, device_topology)
            lut[(dt_a, dt_b)] = cat in _WPE_CATEGORIES
    return lut


def _build_lut(rules: dict) -> dict[tuple[str, str], SpacingResult]:
    """
    Pre-compute SpacingResult for every (dt_a, dt_b) pair.

    Enumerates all device types from device_topology plus "" (unknown fallback).
    For 4 PDK device types this yields 25 entries — built once, used for all
    subsequent compute_block_spacing calls during optimization.
    """
    device_topology    = rules.get("device_topology", {})
    between_topologies = rules.get("between_topologies", {})
    # Skip metadata keys (e.g. "_comment") — only include proper device type entries
    types = [k for k, v in device_topology.items() if isinstance(v, dict)] + [""]
    lut: dict[tuple[str, str], SpacingResult] = {}
    for dt_a in types:
        for dt_b in types:
            category          = _classify(dt_a, dt_b, device_topology)
            lut[(dt_a, dt_b)] = _resolve(category, between_topologies)
    return lut
