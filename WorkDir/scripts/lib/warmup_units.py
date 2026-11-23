"""
Building blocks shared by the warmups (and the SP / B*-tree decode).

Units: every symmetry group is one rigid, legal island on its own axis; every other block
is a unit of its own. The symmetry-blind warmups place units, so L5 / L6 hold by
construction.

orient() mirrors a layout so that the ILP's mirror anchors lie in the left / bottom half
(placement_rules.mirror_anchors); it only runs where a mirror image costs the same.
"""
from __future__ import annotations

import random
from dataclasses import dataclass

from placement_rules import pick_variants, variant_dims
from spacing import GRID, compute_block_spacing, snap_up_to_grid

# =============================================================================
# CONSTANTS
# =============================================================================
_TOL = 1e-9


# =============================================================================
# ALGORITHM
# =============================================================================

def orient(
    positions: dict[str, tuple[float, float]],
    dims:      dict[str, tuple[float, float]],
    anchors:   tuple[str | None, str | None],
) -> dict[str, tuple[float, float]]:
    """Mirror the layout (extent 0 .. max) in x / y where the anchor's centre is in the upper half."""
    out = dict(positions)
    for i, anchor in enumerate(anchors):
        if anchor is None:
            continue
        extent = max(out[b][i] + dims[b][i] for b in out)
        if 2.0 * out[anchor][i] + dims[anchor][i] <= extent + _TOL:
            continue
        for b, p in out.items():
            q = list(p)
            q[i] = round(extent - p[i] - dims[b][i], 6)
            out[b] = (q[0], q[1])
    return out


def column_variants(blocks: dict, group: dict) -> dict[str, int]:
    """The lowest variant of every self-symmetric node: they stack in one column (OPEN-013)."""
    selfs = [str(s) for s in group.get("self_symmetric", []) if str(s) in blocks]
    return {s: min(range(len(variant_dims(blocks[s]))), key=lambda k: variant_dims(blocks[s])[k][1])
            for s in selfs}


def warmup_variants(blocks: dict, sym_groups: list, seed: int, rng: random.Random) -> dict[str, int]:
    """Random variants; with every second seed the column members take their lowest one."""
    vmap = pick_variants(blocks, sym_groups, rng)
    if seed % 2:
        for group in sym_groups:
            vmap.update(column_variants(blocks, group))
    return vmap


def symmetric_island(
    blocks: dict,
    group:  dict,
    vmap:   dict[str, int],
    rng:    random.Random,
    first:  str | None = None,
) -> dict[str, tuple[float, float]]:
    """
    Legal layout of one symmetry group, lower-left corner at (0, 0): rows on one vertical
    axis in random order, each a pair (pair[0] left), a self node, or a self node between the
    partners of a pair. The row with block `first` is the bottom one.
    """
    dims  = {b: variant_dims(blocks[b])[vmap[b]] for b in blocks}
    pairs = [(str(p[0]), str(p[1])) for p in group.get("pairs", []) if str(p[0]) in blocks]
    selfs = [str(s) for s in group.get("self_symmetric", []) if str(s) in blocks]
    rng.shuffle(pairs)
    rng.shuffle(selfs)
    rows: list[tuple[tuple[str, str] | None, str | None]] = []
    for pair in pairs:
        inside = selfs.pop() if selfs and rng.random() < 0.5 else None
        rows.append((pair, inside))
    rows += [(None, s) for s in selfs]
    rng.shuffle(rows)
    rows.sort(key=lambda r: first not in (r[1], *(r[0] or ())) if first is not None else False)

    # Axis at x = 0. A pair sits at distance d from it; origins are on one grid only when
    # d has the half-grid parity of the self nodes' half widths.
    self_ids = [s for _, s in rows if s is not None]
    half = (round(dims[self_ids[0]][0] / GRID) % 2) * GRID / 2.0 if self_ids else 0.0

    def _x_spacing(a: str, b: str) -> float:
        return compute_block_spacing(blocks[a], blocks[b]).x_spacing

    pos: dict[str, tuple[float, float]] = {}
    y = 0.0
    for pair, s in rows:
        members: dict[str, float] = {}
        if s is not None:
            members[s] = -dims[s][0] / 2.0
        if pair is not None:
            a, b = pair
            d = _x_spacing(a, b) / 2.0
            if s is not None:
                d = max(d, dims[s][0] / 2.0 + max(_x_spacing(s, a), _x_spacing(s, b)))
            d = snap_up_to_grid(d - half) + half
            members[a] = -d - dims[a][0]
            members[b] = d
        y = max([y] + [pos[q][1] + dims[q][1] + compute_block_spacing(blocks[q], blocks[m]).y_spacing
                       for q in pos for m in members])
        for m, x in members.items():
            pos[m] = (x, y)
    x_min = min(x for x, _ in pos.values())
    return {b: (round(x - x_min, 6), round(yy, 6)) for b, (x, yy) in pos.items()}


@dataclass
class Unit:
    members: dict[str, tuple[float, float]]     # local lower-left corners, unit at (0, 0)
    dims:    dict[str, tuple[float, float]]
    w:       float
    h:       float


def _unit(members: dict[str, tuple[float, float]], blocks: dict, vmap: dict[str, int]) -> Unit:
    dims = {b: variant_dims(blocks[b])[vmap[b]] for b in members}
    return Unit(members, dims, max(members[b][0] + dims[b][0] for b in members),
                max(members[b][1] + dims[b][1] for b in members))


def single_unit(bid: str, blocks: dict, vmap: dict[str, int]) -> Unit:
    return _unit({bid: (0.0, 0.0)}, blocks, vmap)


def build_units(
    blocks:     dict,
    sym_groups: list,
    vmap:       dict[str, int],
    rng:        random.Random,
    anchors:    tuple[str | None, str | None],
) -> list[Unit]:
    """One unit per symmetry group (island) and per remaining block, in block order."""
    islands: list[Unit] = []
    in_group: set[str] = set()
    for group in sym_groups:
        ids = {str(b) for p in group.get("pairs", []) for b in p[:2]}
        ids |= {str(s) for s in group.get("self_symmetric", [])}
        sub = {b: blocks[b] for b in blocks if b in ids}
        if not sub:
            continue
        in_group |= set(sub)
        islands.append(_unit(symmetric_island(sub, group, vmap, rng, first=anchors[1]), blocks, vmap))
    return islands + [single_unit(b, blocks, vmap) for b in blocks if b not in in_group]


def unit_gap(a: Unit, b: Unit, blocks: dict) -> tuple[float, float]:
    """(x, y) spacing that separates two units in either direction: the largest member spacing."""
    sps = [compute_block_spacing(blocks[p], blocks[q]) for p in a.members for q in b.members]
    return max(s.x_spacing for s in sps), max(s.y_spacing for s in sps)


def anchor_units(units: list[Unit], anchors: tuple[str | None, str | None]) -> list[Unit]:
    """Units to place first: the one with the x anchor at x = 0, the y anchor's one at y = 0."""
    out: list[Unit] = []
    for anchor in anchors:
        for u in units:
            if anchor in u.members and u not in out:
                out.append(u)
    return out


def unit_anchors(
    units:   list[Unit],
    anchors: tuple[str | None, str | None],
) -> tuple[int | None, int | None]:
    """Index of the unit that holds each anchor. Orienting units (bounding boxes) is enough:
    build_units puts the y anchor's row at the bottom of its island."""
    return tuple(next((i for i, u in enumerate(units) if a in u.members), None) for a in anchors)


def settle_units(
    positions: dict[int, tuple[float, float]],
    units:     list[Unit],
    blocks:    dict,
) -> dict[int, tuple[float, float]]:
    """
    Legal, compact layout with the relative order of `positions`: every two units are
    separated in the direction with the largest gap - spacing (left/right by their centres),
    then both constraint graphs are packed by longest path.
    """
    keys   = list(positions)
    size   = {k: (units[k].w, units[k].h) for k in keys}
    centre = {k: tuple(positions[k][i] + size[k][i] / 2.0 for i in (0, 1)) for k in keys}
    edges: tuple[list, list] = ([], [])     # per axis: (lower unit, upper unit, distance)
    for n, a in enumerate(keys):
        for b in keys[n + 1:]:
            gap   = unit_gap(units[a], units[b], blocks)
            slack = [max(positions[b][i] - positions[a][i] - size[a][i],
                         positions[a][i] - positions[b][i] - size[b][i]) - gap[i] for i in (0, 1)]
            i = 0 if slack[0] >= slack[1] else 1
            lo, hi = (a, b) if centre[a][i] <= centre[b][i] else (b, a)
            edges[i].append((lo, hi, size[lo][i] + gap[i]))
    coords = []
    for i in (0, 1):
        rank = {k: n for n, k in enumerate(sorted(keys, key=lambda k: centre[k][i]))}
        c = {k: 0.0 for k in keys}
        for lo, hi, d in sorted(edges[i], key=lambda e: rank[e[0]]):
            c[hi] = max(c[hi], c[lo] + d)
        coords.append(c)
    return {k: (round(coords[0][k], 6), round(coords[1][k], 6)) for k in keys}


def settle(
    positions: dict[str, tuple[float, float]],
    dims:      dict[str, tuple[float, float]],
    blocks:    dict,
) -> dict[str, tuple[float, float]]:
    """settle_units for single blocks."""
    bids  = list(positions)
    units = [Unit({b: (0.0, 0.0)}, {b: dims[b]}, *dims[b]) for b in bids]
    got   = settle_units({i: positions[b] for i, b in enumerate(bids)}, units, blocks)
    return {b: got[i] for i, b in enumerate(bids)}


def place_members(
    positions: dict[int, tuple[float, float]],
    units:     list[Unit],
) -> dict[str, tuple[float, float]]:
    """Block positions from unit positions."""
    return {b: (round(x + mx, 6), round(y + my, 6))
            for k, (x, y) in positions.items() for b, (mx, my) in units[k].members.items()}
