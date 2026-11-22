"""
Placement rules shared by the ILP and the warmups: canvas bound, mirror anchors,
the legality contract L1-L7 and the variant picker.

  L1 variant   valid index per block, pair partners the same index
  L2 grid      origins on the manufacturing grid
  L3 box       inside [0, U_x] x [0, U_y] (canvas_bound)
  L4 spacing   every non-pair block pair keeps its x- or y-spacing
  L5 pairs     same y, mirrored about the group axis, pair[0] left, partner spacing kept
  L6 self      self-symmetric centres on the group axis
  L7 anchor    mirror anchors in the left / bottom half
"""
from __future__ import annotations

import random

from spacing import GRID, compute_block_spacing

# =============================================================================
# CONSTANTS
# =============================================================================
_TOL      = 1e-5   # µm: float noise, far below the grid
_GRID_TOL = 1e-6   # in grid units


# =============================================================================
# ALGORITHM
# =============================================================================

def variant_dims(block: dict) -> list[tuple[float, float]]:
    """Return [(w, h), ...] for every variant of block."""
    dims = []
    for v in block.get("variants", []):
        bb = v.get("main_bbox", {})
        dims.append((bb.get("x_max", 0.0), bb.get("y_max", 0.0)))
    return dims if dims else [(0.0, 0.0)]


def canvas_bound(bids: list[str], blocks: dict) -> tuple[float, float]:
    """
    Return (U_x, U_y): an upper bound on the canvas that keeps every one-row and
    every one-column layout inside — the sum of the largest variant dims plus
    n-1 of the largest spacing. A column of all nodes also covers the stacks forced
    by a shared symmetry axis (self nodes and pairs), so the model is always feasible.
    """
    U_x = sum(max(d[0] for d in variant_dims(blocks[bid])) for bid in bids)
    U_y = sum(max(d[1] for d in variant_dims(blocks[bid])) for bid in bids)
    spacings = [compute_block_spacing(blocks[bi], blocks[bj])
                for i, bi in enumerate(bids) for bj in bids[i + 1:]]
    n_gaps = len(bids) - 1
    U_x += n_gaps * max((s.x_spacing for s in spacings), default=0.0)
    U_y += n_gaps * max((s.y_spacing for s in spacings), default=0.0)
    return max(U_x, 1.0), max(U_y, 1.0)


def _pairs(group: dict, blocks: dict) -> list[tuple[str, str]]:
    return [(str(p[0]), str(p[1])) for p in group.get("pairs", [])
            if str(p[0]) in blocks and str(p[1]) in blocks]


def _selfs(group: dict, blocks: dict) -> list[str]:
    return [str(s) for s in group.get("self_symmetric", []) if str(s) in blocks]


def _largest_block(
    blocks:  dict,
    exclude: set[str],
) -> str:
    """Block with the largest guaranteed (smallest-variant) area. Blocks in `exclude` are
    skipped unless nothing else is left. Ties go to the first block."""
    candidates = [b for b in blocks if b not in exclude] or list(blocks)
    return max(candidates, key=lambda b: min(w * h for w, h in variant_dims(blocks[b])))


def mirror_anchors(
    blocks:        dict,
    sym_groups:    list,
    has_rail_pins: bool,
) -> tuple[str | None, str | None]:
    """
    Return (anchor_x, anchor_y): the block whose centre is locked to the left / bottom
    half so that only one of two mirror-image placements stays. None where the model is
    not mirror-invariant, so the cut could remove the optimum:
      x: sym_left (pair[0] left of its axis) already breaks the x-mirror → only without
         pairs. Self-symmetric blocks sit near W/2, where the cut is weakest, so they are
         only picked when nothing else is left.
      y: VDD-top / VSS-bottom rail terms already break the y-mirror → only without rail
         pins, and only when every pair has identical variant dims (y[a] == y[b] is
         mirror-invariant only if h[a] == h[b]).
    """
    if len(blocks) < 2:
        return None, None
    pairs = [p for g in sym_groups for p in _pairs(g, blocks)]
    selfs = {s for g in sym_groups for s in _selfs(g, blocks)}
    equal_dims = all(variant_dims(blocks[a]) == variant_dims(blocks[b]) for a, b in pairs)
    anchor_x = None if pairs else _largest_block(blocks, selfs)
    anchor_y = None if has_rail_pins or not equal_dims else _largest_block(blocks, set())
    return anchor_x, anchor_y


def pick_variants(blocks: dict, sym_groups: list, rng: random.Random) -> dict[str, int]:
    """Random variant index for every block, from all its variants; pair partners equal."""
    vmap = {b: rng.randrange(len(variant_dims(blk))) for b, blk in blocks.items()}
    for g in sym_groups:
        for a, b in _pairs(g, blocks):
            vmap[b] = vmap[a]
    return vmap


def check_legal(
    positions:   dict[str, tuple[float, float]],
    variant_map: dict[str, int],
    blocks:      dict,
    sym_groups:  list,
    anchors:     tuple[str | None, str | None] = (None, None),
) -> list[str]:
    """
    Return the violations of L1-L7 ("L4 3/7: ..."), empty when the placement is legal.
    `anchors` comes from mirror_anchors(); without it L7 is not checked.
    """
    bad: list[str] = []
    dims: dict[str, tuple[float, float]] = {}
    for b, blk in blocks.items():
        all_dims = variant_dims(blk)
        k = variant_map.get(b, -1)
        if b not in positions:
            bad.append(f"L1 {b}: not placed")
        elif not 0 <= k < len(all_dims):
            bad.append(f"L1 {b}: variant {variant_map.get(b)} of {len(all_dims)}")
        else:
            dims[b] = all_dims[k]
    pairs = [p for g in sym_groups for p in _pairs(g, blocks)]
    for a, b in pairs:
        if variant_map.get(a) != variant_map.get(b):
            bad.append(f"L1 {a}/{b}: partners use different variants")
    if bad:
        return bad      # the geometry below needs every block's dims

    U = canvas_bound(list(blocks), blocks)
    for b in blocks:
        for i in (0, 1):
            v, size = positions[b][i], dims[b][i]
            if abs(v / GRID - round(v / GRID)) > _GRID_TOL:
                bad.append(f"L2 {b}: {'xy'[i]} = {v}")
            if v < -_TOL or v + size > U[i] + _TOL:
                bad.append(f"L3 {b}: {'xy'[i]} span {v} .. {v + size}, bound {U[i]}")

    def _gaps(a: str, b: str) -> tuple[float, float]:
        return tuple(max(positions[b][i] - positions[a][i] - dims[a][i],
                         positions[a][i] - positions[b][i] - dims[b][i]) for i in (0, 1))

    partner_of = {frozenset(p) for p in pairs}
    bids = list(blocks)
    for i, a in enumerate(bids):
        for b in bids[i + 1:]:
            if frozenset((a, b)) in partner_of:
                continue
            sr = compute_block_spacing(blocks[a], blocks[b])
            gx, gy = _gaps(a, b)
            if gx < sr.x_spacing - _TOL and gy < sr.y_spacing - _TOL:
                bad.append(f"L4 {a}/{b}: gap {gx:.4f}, {gy:.4f}, needs {sr.x_spacing} or {sr.y_spacing}")

    for g in sym_groups:
        axis: float | None = None
        for a, b in _pairs(g, blocks):
            centre = (positions[a][0] + positions[b][0] + dims[a][0]) / 2.0
            axis = centre if axis is None else axis
            gap = positions[b][0] - positions[a][0] - dims[a][0]
            if abs(positions[a][1] - positions[b][1]) > _TOL:
                bad.append(f"L5 {a}/{b}: y {positions[a][1]} != {positions[b][1]}")
            if abs(centre - axis) > _TOL:
                bad.append(f"L5 {a}/{b}: mirrored about {centre}, axis {axis}")
            if gap < compute_block_spacing(blocks[a], blocks[b]).x_spacing - _TOL:
                bad.append(f"L5 {a}/{b}: {a} must be left of {b} by the spacing, gap {gap:.4f}")
        for s in _selfs(g, blocks):
            centre = positions[s][0] + dims[s][0] / 2.0
            axis = centre if axis is None else axis
            if abs(centre - axis) > _TOL:
                bad.append(f"L6 {s}: centre {centre}, axis {axis}")

    for i, anchor in enumerate(anchors):
        if anchor is None:
            continue
        extent = max(positions[b][i] + dims[b][i] for b in blocks)
        if 2.0 * positions[anchor][i] + dims[anchor][i] > extent + _TOL:
            bad.append(f"L7 {anchor}: centre not in the {('left', 'bottom')[i]} half")
    return bad
