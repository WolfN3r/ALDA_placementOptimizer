#!/usr/bin/env python3
"""
Enumerate all valid matched-array geometries for a group of symmetric devices.

Given a list of blocks and a topology-rules dict (from topology_library),
compute every (rows × cols_per_device) combination that satisfies the matching
constraints and return a list of bounding-rectangle variants.  The placement
optimizer picks from these variants exactly as it picks block rotation variants.
gpdk090_group_variants is the gpdk090 back end of hierarchy_builder.group_blocks.
"""

# =============================================================================
# 1. IMPORTS
# =============================================================================
from __future__ import annotations
from typing import List

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from log_setup import get_logger
from topology_library import get_topology_rules
from spacing import compute_block_spacing
from hierarchy_builder import _PROXIMITY_TAGS, _polarity

# =============================================================================
# 2. CONSTANTS
# =============================================================================
DEBUG = False

_ROUND_DIGITS = 3   # µm precision for width / height output

# =============================================================================
# 3. LOGGING
# =============================================================================
logger = get_logger(__name__, DEBUG)

# =============================================================================
# 4. ALGORITHM
# =============================================================================

def _unit_cell_dimensions(blocks: list) -> tuple[float, float]:
    """
    Return (width_µm, height_µm) of the M=1 unit transistor (the matching unit cell).

    Prefers unit_cell_w/h stored by the block generator (exact PDK formula, 1 row × NF cols,
    no aspect ratio constraint).  Falls back to proportional scaling for old JSON files.
    """
    for blk in blocks:
        uw = blk.get("unit_cell_w")
        uh = blk.get("unit_cell_h")
        if uw and uh:
            return float(uw), float(uh)
    # Backward-compat fallback: proportional scaling full_block → M=1 unit
    for blk in blocks:
        NF     = blk.get("parameters", {}).get("num_fingers", 1)
        for v in blk.get("variants", []):
            if not v.get("is_used", False):
                continue
            bb     = v["main_bbox"]
            full_w = bb["x_max"] - bb["x_min"]
            full_h = bb["y_max"] - bb["y_min"]
            cols_L = v.get("layout", {}).get("cols", 1)
            rows_L = v.get("layout", {}).get("rows", 1)
            if cols_L > 0 and NF > 0:
                return (
                    round(full_w * NF / cols_L, _ROUND_DIGITS),
                    round(full_h / rows_L,       _ROUND_DIGITS),
                )
            M = blk.get("parameters", {}).get("multiplier", 1)
            if M > 1:
                return round(full_w / M, _ROUND_DIGITS), full_h
    return 1.0, 1.0


def _bbox_for_array(
    dev_w: float,
    dev_h: float,
    n_dev_cols: int,
    n_rows: int,
    dummy_cols: int,
    dummy_rows: int,
    spacing_x: float,
    spacing_y: float,
) -> tuple[float, float]:
    """
    Compute the bounding box of a matched device array.

    The array has n_dev_cols device-width columns (all devices together) plus
    dummy_cols on each side, and n_rows device-height rows plus dummy_rows on
    each side.  spacing_x / spacing_y are applied between every adjacent pair
    of columns / rows (can be negative for shared-bulk overlap).
    """
    total_cols = n_dev_cols + 2 * dummy_cols
    total_rows = n_rows     + 2 * dummy_rows

    if total_cols > 1:
        w = dev_w * total_cols + (total_cols - 1) * spacing_x
    else:
        w = dev_w

    if total_rows > 1:
        h = dev_h * total_rows + (total_rows - 1) * spacing_y
    else:
        h = dev_h

    return max(0.0, round(w, _ROUND_DIGITS)), max(0.0, round(h, _ROUND_DIGITS))


def compute_matching_variants(blocks: list, rules: dict) -> List[dict]:
    """
    Return all valid matching-array variants for the given group of blocks.

    Each variant describes how many device rows and columns per device are used,
    how many dummy columns/rows are added, and the resulting bounding rectangle.
    The placer selects one variant during optimisation.

    Enumeration is driven by total_M = sum(multiplier_i), not by rule-defined bounds.
    Only factorizations (rows, total_dev_cols) of total_M are generated, filtered by:
      - total_dev_cols must be divisible by num_devices (equal column allocation)
      - rows <= total_dev_cols (exclude tall-thin strips with bad matching shape)
    matching_type is "common_centroid" when rows >= 2, else "interdigitated".
    """
    if not blocks:
        return []

    dev_w, dev_h = _unit_cell_dimensions(blocks)
    num_devices  = len(blocks)

    dummy_cols   = rules["dummy_cols_per_side"]
    dummy_rows   = rules["dummy_rows_top_bottom"]
    spacing_x    = rules["intra_spacing_x"]
    spacing_y    = rules["intra_spacing_y"]

    multipliers = [b["parameters"].get("multiplier", 1) for b in blocks]
    total_M = sum(multipliers)
    if len(set(multipliers)) > 1:
        logger.info(
            "Unequal multipliers in group %s — using sum=%d across %d devices "
            "(equal column split per device, total_M columns in array)",
            [b.get("block_id") for b in blocks], total_M, len(blocks),
        )
    if total_M <= 1:
        logger.info("total_M=%d: single transistor, no matching variants generated", total_M)
        return []

    variants: List[dict] = []

    for total_dev_cols in range(1, total_M + 1):
        if total_M % total_dev_cols != 0:
            continue                        # total_dev_cols must divide total_M
        rows = total_M // total_dev_cols
        if total_dev_cols % num_devices != 0:
            continue                        # must split equally across devices
        if rows > total_dev_cols:
            continue                        # tall-thin strip: bad matching shape
        cols_per_dev = total_dev_cols // num_devices

        m_type = "common_centroid" if rows >= 2 else "interdigitated"

        w, h = _bbox_for_array(
            dev_w, dev_h,
            total_dev_cols, rows,
            dummy_cols, dummy_rows,
            spacing_x, spacing_y,
        )

        variants.append({
            "rows":                  rows,
            "cols_per_device":       cols_per_dev,
            "matching_type":         m_type,
            "dummy_cols_per_side":   dummy_cols,
            "dummy_rows_top_bottom": dummy_rows,
            "width_um":              w,
            "height_um":             h,
        })
        logger.debug(
            "Variant rows=%d cols_per_dev=%d (%s) → %.3f × %.3f µm",
            rows, cols_per_dev, m_type, w, h,
        )

    logger.info(
        "Matching variants for %d devices (total_M=%d, unit_cell=%.3f × %.3f µm): %d combinations",
        num_devices, total_M, dev_w, dev_h, len(variants),
    )
    return variants


def _proximity_variants(block_ids: List[int], block_by_id: dict) -> List[dict]:
    """
    Standard-cell style layout of a digital block: P row above N row, devices left
    to right in role order, gaps from the PDK spacing rules between the types
    (spacing.compute_block_spacing — same rules the placers enforce).
    """
    def dims(bid: int) -> tuple[float, float]:
        variants = block_by_id[bid]["variants"]
        bb = next((v for v in variants if v.get("is_used")), variants[0])["main_bbox"]
        return bb["x_max"] - bb["x_min"], bb["y_max"] - bb["y_min"]

    rows = {"p": [b for b in block_ids if _polarity(block_by_id[b]) == "p"],
            "n": [b for b in block_ids if _polarity(block_by_id[b]) == "n"]}
    width, height = 0.0, 0.0
    for pol, row in rows.items():
        if not row:
            continue
        gap = compute_block_spacing(block_by_id[row[0]], block_by_id[row[0]]).x_spacing
        width = max(width, sum(dims(b)[0] for b in row) + gap * (len(row) - 1))
        height += max(dims(b)[1] for b in row)
    if rows["p"] and rows["n"]:
        height += compute_block_spacing(block_by_id[rows["p"][0]], block_by_id[rows["n"][0]]).y_spacing
    return [{
        "rows": 2 if rows["p"] and rows["n"] else 1,
        "cols_per_device": 1,
        "dummy_cols_per_side": 0,
        "dummy_rows_top_bottom": 0,
        "matching_type": "proximity",
        "width_um": round(width, 4),
        "height_um": round(height, 4),
    }]


def gpdk090_group_variants(groups: List[dict], all_blocks: list, placement_config: dict) -> List[dict]:
    """
    gpdk090 back end of hierarchy_builder.group_blocks: every active group gets its
    matching_variants (digital blocks: one standard-cell variant) and the topology's
    intra_spacing; passive groups pass unchanged. Keys keep the order of the JSON files.

    placement_config keys read here:
      enable_matching  bool  — compute matching_variants for active groups
    """
    enable_matching = placement_config.get("enable_matching", True)
    block_by_id = {b["block_id"]: b for b in all_blocks if "error" not in b}
    out: List[dict] = []
    for g in groups:
        tag = g["topology_type"]
        if tag == "passive_free":
            out.append(g)
            continue
        rules = get_topology_rules(tag)
        if tag in _PROXIMITY_TAGS:
            variants = _proximity_variants(g["block_ids"], block_by_id)
        else:
            members = [block_by_id[b] for b in g["block_ids"] if b in block_by_id]
            variants = compute_matching_variants(members, rules) if enable_matching and members else []
        head = {k: g[k] for k in ("group_id", "topology_type", "block_ids")}
        out.append({**head, "matching_variants": variants,
                    "intra_spacing": {"x_um": rules["intra_spacing_x"], "y_um": rules["intra_spacing_y"]},
                    **{k: v for k, v in g.items() if k not in head}})
    return out
