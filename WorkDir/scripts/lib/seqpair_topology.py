"""
Sequence Pair topology — supports SA optimizers.

Internal state: two permutations (r_plus, r_minus).
decode() builds H-DAG and V-DAG from permutation constraints, then runs
DAG longest-path to get block coordinates.

When sym_groups are provided the topology enforces symmetric-feasibility
(Balasa & Lampaert 2000, IEEE TCAD 19(7)) throughout:
  - seed() inserts each group's nested-brackets block at a random position so
    pairs are not frozen at the front of both sequences.
  - M1/M2 are group-aware: picking a symmetric cell relocates the ENTIRE group
    as an indivisible unit in one sequence, preserving condition S by construction.
  - decode() raises coordinates to a fixed point of the DAG constraints and the
    symmetry constraints (axis per group, equal y per pair). States without one, or
    outside the ILP's canvas bound, are refused: perturb() undoes such a move.

pair[0] is always on the left, and the ILP's mirror anchors (if given) lie in the left /
bottom half of every decoded layout.
"""
from __future__ import annotations

import random
from collections import defaultdict
from typing import Any, Callable

import native
from topology_base import TopologyBase, SAMixin
from log_setup import get_logger
from placement_rules import canvas_bound
from spacing import GRID, gap_table, spacing_key
from warmup_units import orient

DEBUG = False

_WEIGHTS_SYM   = [0.40, 0.40, 0.20]   # M1 M2 M3
_WEIGHTS_NOSYM = [0.40, 0.40, 0.20]   # M1 M2 M3 — kept separate for future tuning

_SEED_TRIES      = 50     # random sequence pairs tried before the one-column fallback
_SYM_ITER_FACTOR = 4      # fixed-point iterations per block; interlocked groups never converge
_TOL             = 1e-9

logger = get_logger(__name__, DEBUG)


class SequencePairTopology(TopologyBase, SAMixin):

    def __init__(
        self,
        blocks: dict,
        nets: list,
        sym_groups: list | None = None,
        anchors: tuple[str | None, str | None] = (None, None),
    ) -> None:
        self._anchors             = anchors
        self._decoded_key: Any    = None    # state of the cached decode
        self._decoded: tuple[dict[str, tuple[float, float]], bool] = ({}, True)
        self._blocks: dict        = blocks
        self._nets:   list        = nets
        self._r_plus:  list[str]  = []
        self._r_minus: list[str]  = []
        self._variant: dict[str, int] = {}
        # pack gaps per spacing-key pair; WPE pairs need max(x, y) in both directions
        self._key: dict[str, str] = {bid: spacing_key(blk) for bid, blk in blocks.items()}
        self._gap: dict[tuple[str, str], tuple[float, float]] = {
            k: (max(x, y), max(x, y)) if wpe else (x, y) for k, (x, y, wpe) in gap_table(blocks.values()).items()}

        self._sym_groups: list              = sym_groups or []
        self._sym_partner: dict[str, str]   = {}   # bid → partner (self→self for self-sym)
        self._sym_group_idx: dict[str, int] = {}   # bid → group index  (-1 = asymmetric)
        self._enforce_matching: list[bool]  = []   # per-group variant-match flag
        self._build_sym_lookups()

        # Composite blocks (hierarchy groups treated as atomic placement units)
        # are identified by the "group_block_ids" key set by build_composite_blocks().
        self._composite_bids: frozenset[str] = frozenset(
            bid for bid, blk in self._blocks.items() if "group_block_ids" in blk
        )

    # ------------------------------------------------------------------
    # Symmetry lookup tables (built once, never mutated)
    # ------------------------------------------------------------------

    def _build_sym_lookups(self) -> None:
        for g_idx, group in enumerate(self._sym_groups):
            for pair in group.get("pairs", []):
                # Accept new format [[a, b]] only; skip old {"block_a":…} dicts
                if not isinstance(pair, (list, tuple)) or len(pair) < 2:
                    continue
                a_id, b_id = str(pair[0]), str(pair[1])
                self._sym_partner[a_id]   = b_id
                self._sym_partner[b_id]   = a_id
                self._sym_group_idx[a_id] = g_idx
                self._sym_group_idx[b_id] = g_idx
            for s_idx in group.get("self_symmetric", []):
                s_id = str(s_idx)
                self._sym_partner[s_id]   = s_id   # self-referential
                self._sym_group_idx[s_id] = g_idx
            self._enforce_matching.append(group.get("enforce_matching_variants", True))

    # ------------------------------------------------------------------
    # TopologyBase
    # ------------------------------------------------------------------

    def seed(self, blocks: dict, mode: str = "random") -> None:
        self._blocks = blocks
        ids = [bid for bid, b in blocks.items() if "error" not in b]
        self._variant = {bid: self._default_variant_idx(bid) for bid in ids}
        self._bound   = canvas_bound(ids, blocks) if ids else (0.0, 0.0)

        for _ in range(_SEED_TRIES if mode == "random" else 1):
            self._build_sequences(ids, mode)
            if self._feasible():
                return
        self._build_column(ids)
        if not self._feasible():
            logger.warning("SP seed: no feasible start found, not even one column")

    def _group_blocks(self, group: dict, id_set: set[str]) -> tuple[list[str], list[str]]:
        """A group's nested-brackets order in α and β (empty when no member is present)."""
        a_list: list[str] = []
        b_list: list[str] = []
        c_list: list[str] = []
        for pair in group.get("pairs", []):
            if not isinstance(pair, (list, tuple)) or len(pair) < 2:
                continue
            a_id, b_id = str(pair[0]), str(pair[1])
            if a_id in id_set and b_id in id_set:
                a_list.append(a_id); b_list.append(b_id)
        for s in group.get("self_symmetric", []):
            s_id = str(s)
            if s_id in id_set:
                c_list.append(s_id)
        return (a_list + c_list + list(reversed(b_list)),
                a_list + list(reversed(c_list)) + list(reversed(b_list)))

    def _build_sequences(self, ids: list[str], mode: str) -> None:
        """Symmetric-feasible initial SP: free blocks, each group inserted at a random position."""
        id_set = set(ids)
        groups = [self._group_blocks(g, id_set) for g in self._sym_groups]
        assigned = {bid for blk_a, _ in groups for bid in blk_a}
        alpha = [bid for bid in ids if bid not in assigned]
        beta  = list(alpha)
        if mode == "random":
            random.shuffle(alpha); random.shuffle(beta)
        for blk_a, blk_b in groups:
            k_a = random.randint(0, len(alpha))
            k_b = random.randint(0, len(beta))
            alpha[k_a:k_a] = blk_a
            beta[k_b:k_b]  = blk_b
        self._r_plus  = alpha
        self._r_minus = beta

    def _build_column(self, ids: list[str]) -> None:
        """All groups and free blocks above each other (first one at the bottom)."""
        id_set = set(ids)
        groups = [self._group_blocks(g, id_set) for g in self._sym_groups]
        assigned = {bid for blk_a, _ in groups for bid in blk_a}
        units = groups + [([bid], [bid]) for bid in ids if bid not in assigned]
        self._r_plus  = [bid for blk_a, _ in units for bid in blk_a]
        self._r_minus = [bid for _, blk_b in reversed(units) for bid in blk_b]

    def decode(self) -> dict[str, tuple[float, float]]:
        return dict(self._packed()[0])

    def _feasible(self) -> bool:
        return self._packed()[1]

    def _packed(self) -> tuple[dict[str, tuple[float, float]], bool]:
        """(positions, feasible) of the current state; cached because perturb() needs it too."""
        key = (tuple(self._r_plus), tuple(self._r_minus), tuple(self._variant.items()))
        if key != self._decoded_key:
            self._decoded_key, self._decoded = key, self._pack()
        return self._decoded

    def _pack(self) -> tuple[dict[str, tuple[float, float]], bool]:
        """
        Build H-DAG and V-DAG and take the smallest coordinates that satisfy them (longest
        path). With symmetry groups: the smallest fixed point that also satisfies those.
        """
        if not self._r_plus:
            return {}, True

        bids = self._r_plus
        n    = len(bids)
        pos_minus = {bid: i for i, bid in enumerate(self._r_minus)}

        def _dims(bid: str) -> tuple[float, float]:
            bb = self._blocks[bid]["variants"][self._variant[bid]]["main_bbox"]
            return bb["x_max"], bb["y_max"]

        dims = {bid: _dims(bid) for bid in bids}
        key, gap = self._key, self._gap
        # Edges run from a lower to a higher r_plus index, so index order is topological.
        h_graph: dict[int, list[tuple[int, float]]] = defaultdict(list)
        v_graph: dict[int, list[tuple[int, float]]] = defaultdict(list)
        for i in range(n):
            a = bids[i]
            wa, ha = dims[a]
            ka, pa = key[a], pos_minus[a]
            for j in range(i + 1, n):
                b = bids[j]
                gx, gy = gap[ka, key[b]]
                if pa < pos_minus[b]:
                    h_graph[i].append((j, wa + gx))
                else:
                    v_graph[i].append((j, ha + gy))

        idx  = {bid: i for i, bid in enumerate(bids)}
        groups = [self._members(g, idx) for g in self._sym_groups]
        x, ok_x = self._fixed_point(n, h_graph, lambda x: self._raise_x(x, groups, bids, idx, dims))
        y, ok_y = self._fixed_point(n, v_graph, lambda y: self._raise_y(y, groups, idx))

        positions = {bids[i]: (round(x[i], 6), round(y[i], 6)) for i in range(n)}
        for pairs, _ in groups:
            for a, b in pairs:      # same dims, so the sides can be exchanged
                if positions[a][0] > positions[b][0]:
                    positions[a], positions[b] = positions[b], positions[a]
        feasible = ok_x and ok_y and all(
            positions[b][k] + dims[b][k] <= self._bound[k] + 1e-6 for b in bids for k in (0, 1))
        return orient(positions, dims, self._anchors), feasible

    # ------------------------------------------------------------------
    # Symmetry: raise coordinates to the fixed point
    # ------------------------------------------------------------------

    @staticmethod
    def _members(group: dict, idx: dict[str, int]) -> tuple[list[tuple[str, str]], list[str]]:
        pairs = [(str(p[0]), str(p[1])) for p in group.get("pairs", [])
                 if isinstance(p, (list, tuple)) and len(p) >= 2
                 and str(p[0]) in idx and str(p[1]) in idx]
        return pairs, [str(s) for s in group.get("self_symmetric", []) if str(s) in idx]

    @staticmethod
    def _fixed_point(
        n:     int,
        graph: dict[int, list[tuple[int, float]]],
        raise_symmetric: Callable[[list[float]], bool],
    ) -> tuple[list[float], bool]:
        """
        Alternate DAG relaxation and the symmetry constraints until nothing moves. Both only
        raise coordinates, so a fixed point is reached unless groups interlock.
        Returns (coordinates, converged).
        """
        c = [0.0] * n
        for _ in range(_SYM_ITER_FACTOR * n + 1):
            for u in range(n):
                for v, w in graph.get(u, []):
                    if c[u] + w > c[v] + _TOL:
                        c[v] = c[u] + w
            if not raise_symmetric(c):
                return c, True
        return c, False

    def _raise_x(
        self,
        x:      list[float],
        groups: list,
        bids:   list[str],
        idx:    dict[str, int],
        dims:   dict[str, tuple[float, float]],
    ) -> bool:
        """
        Put every group on its axis: the axis is the rightmost one any member asks for, right
        partners and self cells are raised to it. Returns True when something moved.
        """
        moved = False
        for pairs, selfs in groups:
            sides = [(a, b) if idx[a] < idx[b] else (b, a) for a, b in pairs]    # (left, right)
            axis2 = max([x[idx[l]] + dims[l][0] + x[idx[r]] for l, r in sides]
                        + [2.0 * x[idx[s]] + dims[s][0] for s in selfs], default=0.0)
            if selfs:
                # 2 * origin = axis2 - w: the origin is on the grid for matching parity only
                # (101 pads self widths to an even number of grid steps)
                k = round(axis2 / GRID + 0.5 - 1e-6)
                k += (k - round(dims[selfs[0]][0] / GRID)) % 2
                axis2 = k * GRID
            for l, r in sides:
                target = axis2 - x[idx[l]] - dims[l][0]
                if target > x[idx[r]] + _TOL:
                    x[idx[r]] = target
                    moved = True
            for s in selfs:
                target = (axis2 - dims[s][0]) / 2.0
                if target > x[idx[s]] + _TOL:
                    x[idx[s]] = target
                    moved = True
        return moved

    @staticmethod
    def _raise_y(y: list[float], groups: list, idx: dict[str, int]) -> bool:
        """Same y for both partners (the higher one). Returns True when something moved."""
        moved = False
        for pairs, _ in groups:
            for a, b in pairs:
                top = max(y[idx[a]], y[idx[b]])
                if top - min(y[idx[a]], y[idx[b]]) > _TOL:
                    y[idx[a]] = y[idx[b]] = top
                    moved = True
        return moved

    def copy_state(self) -> Any:
        return (list(self._r_plus), list(self._r_minus), dict(self._variant))

    def restore_state(self, saved: Any) -> None:
        rp, rm, vt = saved
        self._r_plus  = list(rp)
        self._r_minus = list(rm)
        self._variant = dict(vt)

    def capabilities(self) -> set[str]:
        return {"SA"}

    def sa_native(
        self, evaluator: Any, cfg: Any, epoch_size: int, max_iter: int, seed: int, reheat_cap: float,
    ) -> tuple[float, int, list[float], str] | None:
        """
        The whole SA run in alda_native (same pack, moves and cost as this class). Leaves the best
        state; returns (best cost, iterations, accept history, reason), None when nothing to place.
        """
        if not self._r_plus:
            return None
        return native.SPKernel(self, evaluator).sa(self, cfg, epoch_size, max_iter, seed, reheat_cap)

    # ------------------------------------------------------------------
    # SAMixin
    # ------------------------------------------------------------------

    def perturb(self, temperature: float) -> Callable[[], None]:
        if not self._r_plus:
            return lambda: None
        w = _WEIGHTS_SYM if self._sym_groups else _WEIGHTS_NOSYM
        undo = random.choices([self._op_m1, self._op_m2, self._op_m3], weights=w)[0]()
        if not self._feasible():
            undo()
            return lambda: None
        return undo

    def _op_m1(self) -> Callable[[], None]:
        """
        For asymmetric blocks: relocate one block in r_plus.
        For symmetric group members (paper §IV): swap two group cells in r_plus
        and simultaneously swap their symmetric partners in r_minus, preserving
        condition (S) (Balasa & Lampaert 2000).
        """
        if len(self._r_plus) < 2:
            return lambda: None
        bid   = random.choice(self._r_plus)
        g_idx = self._sym_group_idx.get(bid, -1)

        if g_idx == -1:
            # Asymmetric cell: relocate in r_plus only.
            old_rp = list(self._r_plus)
            rp = [x for x in self._r_plus if x != bid]
            rp.insert(random.randint(0, len(rp)), bid)
            self._r_plus = rp
            def _undo_asym(old_rp=old_rp) -> None:
                self._r_plus = list(old_rp)
            return _undo_asym

        # Symmetric cell: pick a second group member and swap the pair in r_plus,
        # then swap their sym-partners in r_minus to maintain condition (S).
        group_members = [x for x in self._r_plus
                         if self._sym_group_idx.get(x, -1) == g_idx]
        if len(group_members) < 2:
            return lambda: None
        other = random.choice([x for x in group_members if x != bid])
        old_rp = list(self._r_plus)
        old_rm = list(self._r_minus)

        i, j = self._r_plus.index(bid), self._r_plus.index(other)
        self._r_plus[i], self._r_plus[j] = self._r_plus[j], self._r_plus[i]

        pa = self._sym_partner.get(bid,   bid)
        pb = self._sym_partner.get(other, other)
        if pa != pb and pa in self._r_minus and pb in self._r_minus:
            ki = self._r_minus.index(pa)
            kj = self._r_minus.index(pb)
            self._r_minus[ki], self._r_minus[kj] = self._r_minus[kj], self._r_minus[ki]

        def _undo_sym(old_rp=old_rp, old_rm=old_rm) -> None:
            self._r_plus  = list(old_rp)
            self._r_minus = list(old_rm)
        return _undo_sym

    def _op_m2(self) -> Callable[[], None]:
        """
        For asymmetric blocks: relocate one block in r_minus.
        For symmetric group members: swap two group cells in r_minus and
        simultaneously swap their symmetric partners in r_plus (condition S).
        """
        if len(self._r_minus) < 2:
            return lambda: None
        bid   = random.choice(self._r_minus)
        g_idx = self._sym_group_idx.get(bid, -1)

        if g_idx == -1:
            # Asymmetric cell: relocate in r_minus only.
            old_rm = list(self._r_minus)
            rm = [x for x in self._r_minus if x != bid]
            rm.insert(random.randint(0, len(rm)), bid)
            self._r_minus = rm
            def _undo_asym(old_rm=old_rm) -> None:
                self._r_minus = list(old_rm)
            return _undo_asym

        # Symmetric cell: pick a second group member and swap the pair in r_minus,
        # then swap their sym-partners in r_plus to maintain condition (S).
        group_members = [x for x in self._r_minus
                         if self._sym_group_idx.get(x, -1) == g_idx]
        if len(group_members) < 2:
            return lambda: None
        other = random.choice([x for x in group_members if x != bid])
        old_rp = list(self._r_plus)
        old_rm = list(self._r_minus)

        i, j = self._r_minus.index(bid), self._r_minus.index(other)
        self._r_minus[i], self._r_minus[j] = self._r_minus[j], self._r_minus[i]

        pa = self._sym_partner.get(bid,   bid)
        pb = self._sym_partner.get(other, other)
        if pa != pb and pa in self._r_plus and pb in self._r_plus:
            ki = self._r_plus.index(pa)
            kj = self._r_plus.index(pb)
            self._r_plus[ki], self._r_plus[kj] = self._r_plus[kj], self._r_plus[ki]

        def _undo_sym(old_rp=old_rp, old_rm=old_rm) -> None:
            self._r_plus  = list(old_rp)
            self._r_minus = list(old_rm)
        return _undo_sym

    def _op_m3(self) -> Callable[[], None]:
        """Change the active size variant; match partner's variant for symmetric pairs."""
        if not self._variant:
            return lambda: None
        bid = random.choice(list(self._variant.keys()))
        block    = self._blocks.get(bid, {})
        variants = block.get("variants", [])
        if len(variants) <= 1:
            return lambda: None
        old_vidx = self._variant[bid]
        new_vidx = random.choice([i for i in range(len(variants)) if i != old_vidx])
        self._variant[bid] = new_vidx

        partner = self._sym_partner.get(bid)
        g_idx   = self._sym_group_idx.get(bid, -1)
        enforce = (
            partner and partner != bid
            and g_idx >= 0 and g_idx < len(self._enforce_matching)
            and self._enforce_matching[g_idx]
        )
        if enforce and partner in self._variant:
            old_pvidx  = self._variant[partner]
            p_variants = self._blocks.get(partner, {}).get("variants", [])
            if len(p_variants) > new_vidx:
                self._variant[partner] = new_vidx
                def _undo_m3p(bid=bid, ov=old_vidx, p=partner, opv=old_pvidx) -> None:
                    self._variant[bid] = ov
                    self._variant[p]   = opv
                return _undo_m3p

        def _undo_m3(bid=bid, ov=old_vidx) -> None:
            self._variant[bid] = ov
        return _undo_m3

    def get_variant_map(self) -> dict[str, int]:
        return dict(self._variant)

    # ------------------------------------------------------------------
    # Utility
    # ------------------------------------------------------------------

    def _default_variant_idx(self, block_id: str) -> int:
        block    = self._blocks.get(block_id, {})
        variants = block.get("variants", [])
        for i, v in enumerate(variants):
            if v.get("is_used"):
                return i
        return 0
