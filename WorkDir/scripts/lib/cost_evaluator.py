"""
Universal placement cost evaluator — topology-agnostic.

CostEvaluator.evaluate(positions, variant_map=None) → float
Works on any {block_id: (x, y)} dict produced by any topology.
"""
from __future__ import annotations

from dataclasses import dataclass, field, fields


# =============================================================================
# CONSTANTS
# =============================================================================
_DEFAULT_AREA_WEIGHT   = 1.0
_DEFAULT_WL_WEIGHT     = 1.0
_DEFAULT_AR_WEIGHT     = 1.0
_DEFAULT_TARGET_AR     = 1.0
_DEFAULT_AR_TOL        = 1.0    # 1 → exact target_ar; k → no penalty for W/H in [target/k, target·k]

# these cost are not working - go to 101_placementOptimizer.py to change the weights

_VDD_NET_IDS: frozenset[str] = frozenset({"VDD", "AVDD", "VCC", "VDDA"})
_VSS_NET_IDS: frozenset[str] = frozenset({"VSS", "GND", "AGND", "VSSA"})


# =============================================================================
# VARIANT RESOLUTION
# =============================================================================

def resolve_variant(block: dict, bid: str, variant_map: dict[str, int]) -> dict:
    """Return the variant dict a block is actually using.

    Prefers variant_map[bid] — the optimizer's live, per-candidate selection —
    since a composite/grouped block's static `is_used` flag is frozen to
    variant 0 at construction time (hierarchy_builder.build_composite_blocks)
    and never reflects what the topology later selects during search. Falls
    back to `is_used`/variants[0] only when bid has no entry in variant_map
    (individual blocks, or pre-search callers with no variant_map yet).
    """
    variants = block.get("variants", [])
    idx = variant_map.get(bid)
    if idx is not None and 0 <= idx < len(variants):
        return variants[idx]
    for v in variants:
        if v.get("is_used"):
            return v
    return variants[0] if variants else {}


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class CostWeights:
    """Field metadata: "key" = the name in --weights / WEIGHTS / the output JSON;
    "weight" = a cost-term weight (≥ 0, not all 0) rather than a target value."""
    area_weight:         float = field(default=_DEFAULT_AREA_WEIGHT, metadata={"key": "area", "weight": True})
    wirelength_weight:   float = field(default=_DEFAULT_WL_WEIGHT,   metadata={"key": "wl",   "weight": True})
    aspect_ratio_weight: float = field(default=_DEFAULT_AR_WEIGHT,   metadata={"key": "ar",   "weight": True})
    target_aspect_ratio: float = field(default=_DEFAULT_TARGET_AR,   metadata={"key": "target_ar"})
    ar_tolerance:        float = field(default=_DEFAULT_AR_TOL,      metadata={"key": "ar_tol"})

    @classmethod
    def from_dict(cls, d: dict) -> CostWeights:
        """Weights from {key: value}; missing keys keep the defaults. Raises ValueError on an
        unknown key, a non-number, a negative weight, all weights 0, target_ar ≤ 0 or ar_tol < 1."""
        names = {f.metadata["key"]: f for f in fields(cls)}
        unknown = sorted(set(d) - set(names))
        if unknown:
            raise ValueError(f"weights: unknown key(s) {unknown}; known: {sorted(names)}")
        vals = {}
        for k, v in d.items():
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                raise ValueError(f"weights: {k} must be a number, got {v!r}")
            vals[names[k].name] = float(v)
        w = cls(**vals)
        terms = [f for f in fields(cls) if f.metadata.get("weight")]
        if any(getattr(w, f.name) < 0 for f in terms):
            raise ValueError(f"weights: {[f.metadata['key'] for f in terms]} must be ≥ 0, got {w.to_dict()}")
        if all(getattr(w, f.name) == 0 for f in terms):
            raise ValueError("weights: at least one of " + ", ".join(f.metadata["key"] for f in terms) + " must be > 0")
        if w.target_aspect_ratio <= 0:
            raise ValueError(f"weights: target_ar must be > 0, got {w.target_aspect_ratio}")
        if w.ar_tolerance < 1:
            raise ValueError(f"weights: ar_tol must be ≥ 1, got {w.ar_tolerance}")
        return w

    def to_dict(self) -> dict:
        return {f.metadata["key"]: getattr(self, f.name) for f in fields(self)}


@dataclass
class CostBreakdown:
    area_um2:      float
    hpwl_um:       float
    aspect_ratio:  float
    cost:          float


# =============================================================================
# OBJECTIVE TERMS (shared by CostEvaluator and the ILP)
# =============================================================================

@dataclass
class ObjectiveTerms:
    hpwl_bids: dict[int, list[str]]      # net index → its blocks (≥ 2)
    vdd_pins:  list[tuple[str, str]]     # (bid, pin name)
    vss_pins:  list[tuple[str, str]]

    @property
    def n_rail_pins(self) -> int:
        return len(self.vdd_pins) + len(self.vss_pins)


def objective_terms(nets: list, bids, use_power_rails: bool) -> ObjectiveTerms:
    """
    Which nets and pins the objective counts.

    HPWL: power nets are excluded — they connect to most blocks and are served by the
    power grid, not individual wires. Rails: a device's bulk *and* source may both tie to
    the same rail net — each is an independent physical connection, so each pin gets its
    own term rather than collapsing every power-tied pin on a block into one pull.
    """
    terms = ObjectiveTerms({}, [], [])
    for ei, net in enumerate(nets):
        pins = [pin[1:].partition("_") for pin in net.get("pins", []) if pin.startswith("B")]
        pins = [(bid, pname) for bid, _, pname in pins if bid in bids]
        if net.get("net_type") != "power":
            net_bids = list(dict.fromkeys(bid for bid, _ in pins))
            if len(net_bids) >= 2:
                terms.hpwl_bids[ei] = net_bids
        if use_power_rails:
            nid = net.get("net_id", "").upper()
            if nid in _VDD_NET_IDS:
                terms.vdd_pins.extend(pins)
            elif nid in _VSS_NET_IDS:
                terms.vss_pins.extend(pins)
    return terms


# =============================================================================
# EVALUATOR
# =============================================================================

class CostEvaluator:
    """
    Scores a decoded placement with exactly the ILP objective (ilp_optimizer._solve_mip), in µm:

    cost = W_area × (W + H)
         + W_wl / n_nets × Σ HPWL (block centres; non-power nets with ≥ 2 blocks)
         + W_wl / n_rail_pins × Σ (VDD: H − y_pin, VSS: y_pin)     [with power rails]
         + W_ar × max(0, W − t·H, H − t·W)                         [t = target AR]

    W and H are the real extent of the layout (the MILP's own W/H can be larger, OPEN-029).
    """

    def __init__(
        self,
        blocks:          dict,
        nets:            list,
        weights:         CostWeights | None = None,
        use_power_rails: bool = True,
    ) -> None:
        self._blocks          = blocks
        self._nets            = nets
        self._w               = weights or CostWeights()
        self._use_power_rails = use_power_rails
        self._terms           = objective_terms(nets, blocks, use_power_rails)

    @property
    def has_rail_pins(self) -> bool:
        return self._terms.n_rail_pins > 0

    # ------------------------------------------------------------------
    def evaluate(
        self,
        positions: dict[str, tuple[float, float]],
        variant_map: dict[str, int] | None = None,
    ) -> float:
        """Compute the cost of a decoded placement.

        variant_map should be the topology's current get_variant_map() —
        the live, per-candidate variant selection for composite/grouped
        blocks. Without it, composite blocks fall back to their frozen
        construction-time is_used flag (see resolve_variant()).
        """
        if not positions:
            return 0.0
        vm = variant_map or {}
        variants: dict[str, dict] = {}
        centres: dict[str, tuple[float, float]] = {}
        x_min = y_min = float("inf")
        x_max = y_max = float("-inf")
        for bid, (bx, by) in positions.items():
            variant = self._active_variant(self._blocks.get(bid, {}), bid, vm)
            bb = variant.get("main_bbox", {})
            w, h = bb.get("x_max", 0.0), bb.get("y_max", 0.0)
            variants[bid] = variant
            centres[bid] = (bx + w / 2.0, by + h / 2.0)
            x_min, y_min = min(x_min, bx), min(y_min, by)
            x_max, y_max = max(x_max, bx + w), max(y_max, by + h)
        W, H = x_max - x_min, y_max - y_min

        hpwl = 0.0
        for net_bids in self._terms.hpwl_bids.values():
            pts = [centres[b] for b in net_bids if b in centres]   # partial placements (traces)
            if len(pts) >= 2:
                xs, ys = [p[0] for p in pts], [p[1] for p in pts]
                hpwl += (max(xs) - min(xs)) + (max(ys) - min(ys))

        def _pin_y(bid: str, pname: str) -> float:
            return positions[bid][1] + variants[bid].get("pin_positions", {}).get(pname, {}).get("y", 0.0)

        rails = (sum(y_max - _pin_y(b, p) for b, p in self._terms.vdd_pins if b in positions)
                 + sum(_pin_y(b, p) - y_min for b, p in self._terms.vss_pins if b in positions))

        w = self._w
        r, k = w.target_aspect_ratio, w.ar_tolerance
        cost  = w.area_weight * (W + H)
        cost += w.wirelength_weight / max(len(self._terms.hpwl_bids), 1) * hpwl
        cost += w.wirelength_weight / max(self._terms.n_rail_pins, 1) * rails
        # W/H band [r/k, r·k]: too wide past r·k, too tall below r/k
        cost += w.aspect_ratio_weight * max(0.0, W - r * k * H, (r / k) * H - W)
        return cost

    def evaluate_breakdown(
        self,
        positions: dict[str, tuple[float, float]],
        variant_map: dict[str, int] | None = None,
    ) -> CostBreakdown:
        """Same as evaluate(), but also returns the raw area/HPWL/AR metrics.

        Used by cost-over-time tracing (lib/cost_trace.py) so a trace can
        log the physical breakdown, not just the combined scalar.
        """
        vm = variant_map or {}
        return CostBreakdown(
            area_um2     = self._bbox_area(positions, vm),
            hpwl_um      = self._hpwl(positions, vm),
            aspect_ratio = self._aspect_ratio(positions, vm),
            cost         = self.evaluate(positions, vm),
        )

    # ------------------------------------------------------------------
    # Physical metrics (reported, not part of the cost)
    # ------------------------------------------------------------------

    def _bbox_area(
        self, positions: dict[str, tuple[float, float]], variant_map: dict[str, int]
    ) -> float:
        if not positions:
            return 0.0
        xs = [x for x, _ in positions.values()]
        ys = [y for _, y in positions.values()]
        x_spans = []
        y_spans = []
        for bid, (bx, by) in positions.items():
            block = self._blocks.get(bid, {})
            variant = self._active_variant(block, bid, variant_map)
            w = variant.get("main_bbox", {}).get("x_max", 0.0)
            h = variant.get("main_bbox", {}).get("y_max", 0.0)
            x_spans.append(bx + w)
            y_spans.append(by + h)
        x_min = min(xs)
        y_min = min(ys)
        x_max = max(x_spans)
        y_max = max(y_spans)
        return max(0.0, x_max - x_min) * max(0.0, y_max - y_min)

    def _hpwl(
        self, positions: dict[str, tuple[float, float]], variant_map: dict[str, int]
    ) -> float:
        """Half-perimeter wirelength summed over all nets."""
        total = 0.0
        pin_pos = self._build_pin_positions(positions, variant_map)
        centre = self._build_pin_centres(positions, variant_map)
        if self._use_power_rails:
            y_top, y_bot = self._rail_bounds(positions, variant_map)
        for net in self._nets:
            pins = net.get("pins", [])
            xs = [pin_pos[p][0] for p in pins if p in pin_pos]
            ys = [pin_pos[p][1] for p in pins if p in pin_pos]
            if self._use_power_rails and ys:
                nid = net.get("net_id", "").upper()
                if nid in _VDD_NET_IDS:
                    # Rail is a full-width horizontal strip: every pin on the net
                    # drops straight to it at its own x, independently of every
                    # other pin — so each pin (e.g. a device's bulk *and* source,
                    # both tied to VDD) contributes its own vertical distance,
                    # rather than the net sharing one bounding-box span.
                    total += sum(y_top - py for py in ys)
                    continue
                elif nid in _VSS_NET_IDS:
                    total += sum(py - y_bot for py in ys)
                    continue
            if len(xs) >= 2:
                cx = [centre[p][0] for p in pins if p in pin_pos]
                cy = [centre[p][1] for p in pins if p in pin_pos]
                total += (max(cx) - min(cx)) + (max(cy) - min(cy))
        return total

    def _aspect_ratio(
        self, positions: dict[str, tuple[float, float]], variant_map: dict[str, int]
    ) -> float:
        if not positions:
            return 1.0
        xs, ys, x_ends, y_ends = [], [], [], []
        for bid, (bx, by) in positions.items():
            block = self._blocks.get(bid, {})
            variant = self._active_variant(block, bid, variant_map)
            w = variant.get("main_bbox", {}).get("x_max", 0.0)
            h = variant.get("main_bbox", {}).get("y_max", 0.0)
            xs.append(bx);    ys.append(by)
            x_ends.append(bx + w); y_ends.append(by + h)
        width  = max(x_ends) - min(xs)
        height = max(y_ends) - min(ys)
        if height == 0.0:
            return float("inf")
        return width / height

    def _rail_bounds(
        self, positions: dict[str, tuple[float, float]], variant_map: dict[str, int]
    ) -> tuple[float, float]:
        y_tops, y_bots = [], []
        for bid, (_, by) in positions.items():
            block = self._blocks.get(bid, {})
            h = self._active_variant(block, bid, variant_map).get("main_bbox", {}).get("y_max", 0.0)
            y_tops.append(by + h)
            y_bots.append(by)
        return max(y_tops), min(y_bots)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _active_variant(block: dict, bid: str, variant_map: dict[str, int]) -> dict:
        return resolve_variant(block, bid, variant_map)

    def _build_pin_positions(
        self,
        positions: dict[str, tuple[float, float]],
        variant_map: dict[str, int],
    ) -> dict[str, tuple[float, float]]:
        """Map pin name → absolute (x, y) based on block placement positions."""
        pin_pos: dict[str, tuple[float, float]] = {}
        for bid, (bx, by) in positions.items():
            block = self._blocks.get(bid, {})
            variant = self._active_variant(block, bid, variant_map)
            for pname, pcoord in variant.get("pin_positions", {}).items():
                key = f"B{bid}_{pname}"
                pin_pos[key] = (bx + pcoord["x"], by + pcoord["y"])
        return pin_pos

    def _build_pin_centres(
        self,
        positions: dict[str, tuple[float, float]],
        variant_map: dict[str, int],
    ) -> dict[str, tuple[float, float]]:
        """Map pin name → absolute centre of its block (signal-net HPWL, as the ILP)."""
        out: dict[str, tuple[float, float]] = {}
        for bid, (bx, by) in positions.items():
            variant = self._active_variant(self._blocks.get(bid, {}), bid, variant_map)
            bb = variant.get("main_bbox", {})
            c = (bx + bb.get("x_max", 0.0) / 2, by + bb.get("y_max", 0.0) / 2)
            for pname in variant.get("pin_positions", {}):
                out[f"B{bid}_{pname}"] = c
        return out
