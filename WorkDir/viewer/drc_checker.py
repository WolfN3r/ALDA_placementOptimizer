"""DRC checker — pure Python, no Qt dependencies.

Checks minimum spacing between placed main_bbox rectangles of a run of a pCell-model PDK
(generation_params.pdk): the gap of each spacing_key pair from pdk/<pdk>/gaps_<pdk>.json
(lib/spacing, same in x and y).
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

import spacing

if TYPE_CHECKING:
    from json_loader import PlacementData

_WORKDIR = Path(__file__).parent.parent

# ---------------------------------------------------------------------------
# DRC category → (fill hex colour, alpha 0-255) used by placement_scene
# ---------------------------------------------------------------------------
DRC_CATEGORY_COLORS: dict[str, tuple[str, int]] = {
    "block_gap":              ("#FF4444", 80),
    "physical_overlap":       ("#FF4444", 120),
}


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class DRCRules:
    pdk: str                # the gaps_<pdk>.json file's PDK: gaps come from spacing_key pairs


@dataclass
class DRCViolation:
    bid_a: int
    bid_b: int
    category: str    # "block_gap" or "physical_overlap"
    direction: str   # "active" | "poly" | "overlap"
    required: float  # µm; negative = overlap allowed
    actual: float    # µm; positive = gap, negative = penetration depth
    bbox_a: tuple[float, float, float, float]   # JSON Y-up absolute coords (x0,y0,x1,y1)
    bbox_b: tuple[float, float, float, float]

    @property
    def display_str(self) -> str:
        if self.category == "physical_overlap":
            return (
                f"B{self.bid_a} <-> B{self.bid_b}: physical overlap "
                f"({self.direction}: depth {abs(self.actual):.3f} µm)"
            )
        return (
            f"B{self.bid_a} <-> B{self.bid_b}: {self.category} ({self.direction})"
            f"  required {self.required:.3f} µm,  actual {self.actual:.3f} µm"
        )


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def rules_path(pdk: str | None) -> Path:
    """Rules file of a run: its PDK's gaps_<pdk>.json."""
    if not pdk:
        raise ValueError("rules_path: the run has no generation_params.pdk")
    return _WORKDIR / "pdk" / pdk / f"gaps_{pdk}.json"


def load_rules(pdk_path: str | Path) -> DRCRules:
    """Load and validate a gaps_<pdk>.json file.

    Raises:
        FileNotFoundError: if pdk_path does not exist.
        ValueError: if it has no block_gap section.
    """
    p = Path(pdk_path)
    if not p.exists():
        raise FileNotFoundError(f"PDK file not found: {p}")
    raw: dict = json.loads(p.read_text(encoding="utf-8"))
    if "block_gap" not in raw:
        raise ValueError(f"not a gaps_<pdk>.json file (no block_gap): {p}")
    return DRCRules(pdk=raw.get("pdk", p.parent.name))


def run_drc(data: PlacementData, rules: DRCRules) -> list[DRCViolation]:
    """Check spacing between every pair of placed blocks.

    Uses main_bbox from placement_result.placed_blocks — absolute µm coords in
    JSON Y-up space.  Returns violations sorted by (bid_a, bid_b).
    """
    pr = data.placement_result
    if pr is None or not pr.placed_blocks:
        return []

    # Build lookup: block_id → (bbox, spacing_key, rotation_deg)
    placed: dict[int, tuple] = {}
    for bid, pb in pr.placed_blocks.items():
        block = data.block_by_id(bid)
        if block is None:
            continue
        rot = _get_rotation(data, bid)
        placed[bid] = (pb.main_bbox, block.spacing_key, rot)

    bids = sorted(placed.keys())
    violations: list[DRCViolation] = []

    for i, bid_a in enumerate(bids):
        bbox_a, dt_a, rot_a = placed[bid_a]
        for bid_b in bids[i + 1:]:
            bbox_b, dt_b, rot_b = placed[bid_b]
            violations.extend(
                _check_pair(bid_a, bid_b, bbox_a, bbox_b, dt_a, dt_b, rot_a, rot_b, rules)
            )

    return violations


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _get_rotation(data: PlacementData, block_id: int) -> int:
    block = data.block_by_id(block_id)
    if block is None:
        return 0
    try:
        return int(data.active_variant(block).rotation_deg)
    except Exception:
        return 0


def _check_pair(
    bid_a: int,
    bid_b: int,
    bbox_a: tuple[float, float, float, float],
    bbox_b: tuple[float, float, float, float],
    dt_a: str,
    dt_b: str,
    rot_a: int,
    rot_b: int,
    rules: DRCRules,
) -> list[DRCViolation]:
    """Check one block pair using the envelope-overlap / facing-edge model.

    Rotation convention: 0°≡180° and 90°≡270° (same spacing for opposite orientations).
    rot=0 : active=X, poly=Y.  rot=90: active=Y, poly=X.

    Required gap: the PDK gap of the two spacing_keys (lib/spacing), the same in both axes.

    Non-diagonal pairs (only one axis has a gap):
      - Active edge check fires when blocks share a band along the poly axis.
      - Poly   edge check fires when blocks share a band along the active axis.

    Diagonal pairs (both axes have a gap): skipped (no facing edges).
    """
    ax0, ay0, ax1, ay1 = bbox_a
    bx0, by0, bx1, by1 = bbox_b

    x_gap     = max(0.0, max(bx0 - ax1, ax0 - bx1))
    y_gap     = max(0.0, max(by0 - ay1, ay0 - by1))
    x_overlap = max(0.0, min(ax1, bx1) - max(ax0, bx0))
    y_overlap = max(0.0, min(ay1, by1) - max(ay0, by0))

    violations: list[DRCViolation] = []

    # --- Physical overlap: bboxes penetrate in both axes simultaneously ------
    if x_overlap > 1e-9 and y_overlap > 1e-9:
        violations.append(DRCViolation(
            bid_a=bid_a, bid_b=bid_b,
            category="physical_overlap", direction="active",
            required=0.0, actual=-x_overlap,
            bbox_a=bbox_a, bbox_b=bbox_b,
        ))
        violations.append(DRCViolation(
            bid_a=bid_a, bid_b=bid_b,
            category="physical_overlap", direction="poly",
            required=0.0, actual=-y_overlap,
            bbox_a=bbox_a, bbox_b=bbox_b,
        ))
        return violations

    # Rotation normalisation: 0°≡180°, 90°≡270°
    rot_a = rot_a % 180
    rot_b = rot_b % 180

    # Axis mapping per rotation:
    # rot=0: active=X (S/D axis horizontal), poly=Y (channel-width axis vertical)
    # rot=90: active=Y, poly=X  (axes swapped)
    if rot_a == 90 and rot_b == 90:
        active_gap, poly_gap         = y_gap, x_gap
        active_overlap, poly_overlap = y_overlap, x_overlap
        faces_active = x_gap < 1e-9   # X-band shared → active edges face each other
        faces_poly   = y_gap < 1e-9
    else:
        # both rot=0, or mixed (treated as rot=0 — same axis convention)
        active_gap, poly_gap         = x_gap, y_gap
        active_overlap, poly_overlap = x_overlap, y_overlap
        faces_active = y_gap < 1e-9   # Y-band shared → active edges face each other
        faces_poly   = x_gap < 1e-9

    category = "block_gap"
    req_active = req_poly = spacing.compute_block_spacing({"spacing_key": dt_a}, {"spacing_key": dt_b}).x_spacing

    # --- Diagonal pair: no facing edges --------------------------------------
    if x_gap > 1e-9 and y_gap > 1e-9:
        return violations

    # --- Non-diagonal: facing-edge checks ------------------------------------

    # Active direction (fires when blocks share a band along the poly axis)
    if faces_active:
        if req_active >= 0.0:
            if active_gap < req_active - 1e-9:
                violations.append(DRCViolation(
                    bid_a=bid_a, bid_b=bid_b,
                    category=category, direction="active",
                    required=req_active, actual=active_gap,
                    bbox_a=bbox_a, bbox_b=bbox_b,
                ))
        else:
            # Negative rule: controlled overlap allowed; violation if depth exceeds limit
            allowed = abs(req_active)
            if active_overlap > allowed + 1e-9:
                violations.append(DRCViolation(
                    bid_a=bid_a, bid_b=bid_b,
                    category=category, direction="active",
                    required=req_active, actual=-active_overlap,
                    bbox_a=bbox_a, bbox_b=bbox_b,
                ))

    # Poly direction (fires when blocks share a band along the active axis)
    if faces_poly:
        if req_poly >= 0.0:
            if poly_gap < req_poly - 1e-9:
                violations.append(DRCViolation(
                    bid_a=bid_a, bid_b=bid_b,
                    category=category, direction="poly",
                    required=req_poly, actual=poly_gap,
                    bbox_a=bbox_a, bbox_b=bbox_b,
                ))
        else:
            allowed = abs(req_poly)
            if poly_overlap > allowed + 1e-9:
                violations.append(DRCViolation(
                    bid_a=bid_a, bid_b=bid_b,
                    category=category, direction="poly",
                    required=req_poly, actual=-poly_overlap,
                    bbox_a=bbox_a, bbox_b=bbox_b,
                ))

    return violations
