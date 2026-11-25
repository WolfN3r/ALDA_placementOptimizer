"""
Routing room inside a child subckt, before a real router exists (plan
.claude/plans/hierarchical_placement.md, P3, D7). Two estimates, chosen by
101's ROUTE_RESERVE:

  margin — every block of a child round reserves k x track pitch per side while
           the round is placed (k = its nets that leave it), so channels open
           between the blocks; the macro box grows by (port nets) x pitch. While
           placing, the box grows to the right and top only (the device keeps its
           origin); afterwards the device is centred in its reserved box.
  rects  — after the child is placed, every net is a Manhattan minimum spanning
           tree of its pins, each tree edge one L (horizontal leg first, track
           width); the part outside the devices is the reserve, and reserve
           outside the devices' bounding box enlarges the macro box.

Replace this module (same functions) once an outer router can measure the room.
Rectangles are tuples (x_min, y_min, x_max, y_max).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from log_setup import get_logger

# =============================================================================
# CONSTANTS
# =============================================================================
DEBUG = False
_ROUND = 6
_EPS = 1e-9

logger = get_logger(__name__, DEBUG)

# =============================================================================
# ALGORITHM
# =============================================================================

# --- margin ------------------------------------------------------------------------

def block_margins(nets: list, ports: set, pitch: float) -> dict:
    """{block_id: k x pitch}; k = nets of the block that reach another block or a port."""
    k: dict = {}
    for net in nets:
        ids = {int(p[1:p.index("_")]) for p in net["pins"]}
        leaves = len(ids) > 1 or net["net_id"] in ports
        for b in ids:
            k[b] = k.get(b, 0) + (1 if leaves else 0)
    return {b: round(n * pitch, _ROUND) for b, n in k.items()}


def inflate(block: dict, margin: float) -> None:
    """Grow every variant by 2 x `margin` to the right and top, in place. The device stays
    at the variant origin, so pins, pin access and routed geometry stay valid while placing."""
    for v in block["variants"]:
        bb = v["main_bbox"]
        bb["x_max"] = round(bb["x_max"] + 2 * margin, _ROUND)
        bb["y_max"] = round(bb["y_max"] + 2 * margin, _ROUND)
    block["reserve_margin"] = margin


def deflate(entry: dict, margin: float) -> None:
    """A placed entry of an inflated block back to its device box, centred in the reserved
    box (margin per side, kept in the entry): the device and all its pins move by the margin."""
    bb = entry["main_bbox"]
    bb["x_min"], bb["y_min"] = round(bb["x_min"] + margin, _ROUND), round(bb["y_min"] + margin, _ROUND)
    bb["x_max"], bb["y_max"] = round(bb["x_max"] - margin, _ROUND), round(bb["y_max"] - margin, _ROUND)
    for p in entry.get("pins", {}).values():
        for k in ("x", "x_min", "x_max", "y", "y_min", "y_max"):
            if k in p:
                p[k] = round(p[k] + margin, _ROUND)
    entry["reserve_margin"] = margin


# --- rects -------------------------------------------------------------------------

def mst_edges(points: list) -> list:
    """Edges (i, j) of a Manhattan minimum spanning tree (Prim, ties -> lower index)."""
    if len(points) < 2:
        return []
    dist = lambda a, b: abs(a[0] - b[0]) + abs(a[1] - b[1])
    best = {j: (dist(points[0], points[j]), 0) for j in range(1, len(points))}
    edges = []
    while best:
        j = min(best, key=lambda q: (best[q][0], q))
        edges.append((best.pop(j)[1], j))
        for q in best:
            d = dist(points[j], points[q])
            if d < best[q][0] - _EPS:
                best[q] = (d, j)
    return edges


def l_route(p: tuple, q: tuple, width: float) -> list:
    """Two rectangles of an L from p to q, horizontal leg first, `width` wide."""
    h = width / 2
    r = lambda x0, y0, x1, y1: (round(min(x0, x1) - h, _ROUND), round(min(y0, y1) - h, _ROUND),
                                round(max(x0, x1) + h, _ROUND), round(max(y0, y1) + h, _ROUND))
    return [r(p[0], p[1], q[0], p[1]), r(q[0], p[1], q[0], q[1])]


def _minus(rect: tuple, box: tuple) -> list:
    """rect minus box: up to four rectangles (left and right slabs full height, then bottom/top)."""
    x0, y0, x1, y1 = rect
    bx0, by0, bx1, by1 = box
    if bx0 >= x1 - _EPS or bx1 <= x0 + _EPS or by0 >= y1 - _EPS or by1 <= y0 + _EPS:
        return [rect]
    out = []
    if bx0 > x0 + _EPS:
        out.append((x0, y0, bx0, y1))
    if bx1 < x1 - _EPS:
        out.append((bx1, y0, x1, y1))
    mx0, mx1 = max(x0, bx0), min(x1, bx1)
    if by0 > y0 + _EPS:
        out.append((mx0, y0, mx1, by0))
    if by1 < y1 - _EPS:
        out.append((mx0, by1, mx1, y1))
    return out


def reserve(devices: list, nets_points: list, width: float) -> list:
    """Reserve rectangles: L routes along each net's MST minus the device boxes."""
    rects = []
    for pts in nets_points:
        for i, j in mst_edges(pts):
            for r in l_route(pts[i], pts[j], width):
                parts = [r]
                for box in devices:
                    parts = [p for part in parts for p in _minus(part, box)]
                rects.extend(parts)
    return rects
