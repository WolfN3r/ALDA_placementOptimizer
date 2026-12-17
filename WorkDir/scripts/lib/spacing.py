"""
DRC block-to-block spacing for placement decode().

compute_block_spacing(block_a, block_b) → SpacingResult
Called inside every topology decode() to determine required clearance
between adjacent block envelopes.

Every block carries a spacing_key "<pdk>:<ring or ringless class>" (013): its spacing is the
measured gap of the pair in the PDK dict (lib/pdk_model: block_gap, structure_gap without a
ring), the same in x and y. Rings of equal potential are never merged, so the bulk net does not
matter. A pair is looked up once and cached — no dict traversal during the SA hot loop.

A block mixing classes (digital proximity composite) carries their keys joined by
MIXED_TYPE_SEP; its spacing is the worst case over its member keys.
"""
from __future__ import annotations

import math
from typing import Iterable, NamedTuple

import pcell
import pdk_fallback

# =============================================================================
# CONSTANTS
# =============================================================================
MIXED_TYPE_SEP = "+"
_PDK_SEP = ":"          # between the PDK and the class in a spacing_key

# Manufacturing grid (µm) of sky130A and gf180mcuD (pce_tech_<pdk>.json grid).
# Every placed block origin must be a multiple of it (KLayout x.1b OFFGRID).
# 101 stops when the PDK's own grid (pdk_grid) differs.
GRID = 0.005
_GRID_TOL = 1e-6        # in grid units: float noise, not a real step

_pdk_cache: dict[str, dict] = {}
_lut_cache: dict[tuple[str, str], "SpacingResult"] = {}


# =============================================================================
# PUBLIC API
# =============================================================================

def pdk_grid(technology: str) -> float:
    """Manufacturing grid (µm) of the PDK named in the blocks JSON (`technology`)."""
    if not (pcell._PDK_ROOT / technology / f"devices_{technology}.json").exists():
        raise KeyError(f"pdk_grid: unknown technology '{technology}'")
    return pcell.load_pdk(technology)["grid"]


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


def _require_pdk_key(key: str) -> None:
    if _PDK_SEP not in key:
        raise ValueError(f"spacing: block without a PDK spacing_key ({key!r}); only the pCell-model "
                         "PDKs (WorkDir/pdk/<name>/devices_<name>.json) are supported")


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
    Return minimum DRC clearance between two block envelopes: the PDK gap of their spacing_keys.
    Each pair is cached on first use; SA hot-loop iterations cost only a single dict lookup.

    block_a / block_b must contain key "spacing_key" "<pdk>:<class>" (013).
    """
    dt_a: str = spacing_key(block_a)
    dt_b: str = spacing_key(block_b)

    result = _lut_cache.get((dt_a, dt_b))
    if result is not None:
        return result
    if MIXED_TYPE_SEP in dt_a or MIXED_TYPE_SEP in dt_b:
        parts = [
            compute_block_spacing({"device_type": a}, {"device_type": b})
            for a in dt_a.split(MIXED_TYPE_SEP) for b in dt_b.split(MIXED_TYPE_SEP)
        ]
        result = SpacingResult(max(s.x_spacing for s in parts), max(s.y_spacing for s in parts))
    else:
        _require_pdk_key(dt_a)
        _require_pdk_key(dt_b)
        blocks = [str(blk["block_id"]) for blk in (block_a, block_b) if "block_id" in blk]
        result = _pdk_spacing(dt_a, dt_b, blocks)
    _lut_cache[(dt_a, dt_b)] = _lut_cache[(dt_b, dt_a)] = result   # spacing is symmetric
    return result


def is_wpe_pair(block_a: dict, block_b: dict) -> bool:
    """
    Return True when the block pair requires WPE corner-distance rules: every pair with a
    PDK spacing_key does, their gaps are Euclidean DRC distances (nwell.2a, ...).
    """
    _require_pdk_key(spacing_key(block_a))
    _require_pdk_key(spacing_key(block_b))
    return True
