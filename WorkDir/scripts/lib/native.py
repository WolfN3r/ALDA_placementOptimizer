"""
Native (Rust) kernels: crate native/, Python module alda_native (`maturin develop --release`).

The Python code stays the reference and the fallback. module() returns alda_native when it is
installed and not switched off with ALDA_NATIVE=0 (main.py --native off); otherwise None, and
every caller runs its Python path. Read at call time, so the setting reaches the warmup workers.

SPKernel marshals one SequencePair problem (blocks, variants, block-pair gaps, symmetry, nets,
rail pins, weights) into flat lists once; states go in and out as block-id lists. BSKernel does the
same for a BStarTopology (states: its serialized trees). PSOKernel does the
same for a PSO swarm; spring_run / corp_run run one spring-embedding simulation.
"""
from __future__ import annotations

import os
from typing import Any

from cost_evaluator import resolve_variant
from log_setup import get_logger

DEBUG = False
logger = get_logger(__name__, DEBUG)

try:
    import alda_native as _alda_native
except ImportError:
    _alda_native = None

_reported = False


def module() -> Any:
    """alda_native, or None (not installed, or ALDA_NATIVE=0)."""
    global _reported
    mod = _alda_native if os.environ.get("ALDA_NATIVE", "1") != "0" else None
    if not _reported:
        logger.info("Kernels: %s", f"native (alda_native {mod.__version__})" if mod else "Python")
        _reported = True
    return mod


def _cost_args(evaluator: Any, idx: dict[str, int]) -> tuple[list[int], list[int], list[tuple], tuple]:
    """CostEvaluator terms over the blocks in idx: (net_ptr, net_blk, rail pins (bid, pin, is_vdd), weights)."""
    terms, w = evaluator._terms, evaluator._w
    nets = [[idx[b] for b in net if b in idx] for net in terms.hpwl_bids.values()]
    nets = [m for m in nets if len(m) >= 2]
    net_ptr = [0]
    for m in nets:
        net_ptr.append(net_ptr[-1] + len(m))
    rails = [(b, p, True) for b, p in terms.vdd_pins] + [(b, p, False) for b, p in terms.vss_pins]
    r, k = w.target_aspect_ratio, w.ar_tolerance
    weights = (w.area_weight, w.wirelength_weight / max(len(terms.hpwl_bids), 1),
               w.wirelength_weight / max(terms.n_rail_pins, 1), w.aspect_ratio_weight, r * k, r / k)
    return net_ptr, [b for m in nets for b in m], [r for r in rails if r[0] in idx], weights


def _spring_args(bids: list, conn: dict, thresh_x: dict, thresh_y: dict) -> tuple[list, list, list]:
    """Connections (i, j, weight) in dict order and n×n thresholds, by position in bids."""
    idx = {b: i for i, b in enumerate(bids)}
    n = len(bids)
    tx, ty = [0.0] * (n * n), [0.0] * (n * n)
    for (a, b), v in thresh_x.items():
        tx[idx[a] * n + idx[b]] = v
        ty[idx[a] * n + idx[b]] = thresh_y[a, b]
    return [(idx[a], idx[b], w) for (a, b), w in conn.items()], tx, ty


def spring_run(bids: list, bw: dict, bh: dict, conn: dict, thresh_x: dict, thresh_y: dict, canvas: float,
               cx: dict, cy: dict, n_iter: int, seed: int, k: tuple) -> tuple[dict, dict]:
    """spring_warmup._run_once from its start centroids cx, cy (k: its force constants)."""
    c, tx, ty = _spring_args(bids, conn, thresh_x, thresh_y)
    xs, ys = module().spring_run([bw[b] for b in bids], [bh[b] for b in bids], c, tx, ty, canvas,
                                 [cx[b] for b in bids], [cy[b] for b in bids], n_iter, seed, k)
    return dict(zip(bids, xs)), dict(zip(bids, ys))


def corp_run(bids: list, bw: dict, bh: dict, conn: dict, thresh_x: dict, thresh_y: dict, canvas: float,
             cx: dict, cy: dict, n_iter: int, k: tuple) -> tuple[dict, dict, float]:
    """corp_placer._run_once from its start centroids cx, cy (k: its force constants)."""
    c, tx, ty = _spring_args(bids, conn, thresh_x, thresh_y)
    xs, ys, cost = module().corp_run([bw[b] for b in bids], [bh[b] for b in bids], c, tx, ty, canvas,
                                     [cx[b] for b in bids], [cy[b] for b in bids], n_iter, k)
    return dict(zip(bids, xs)), dict(zip(bids, ys)), cost


class PSOKernel:
    """One PSO swarm (units, variants, unit gaps, cost terms), marshalled for alda_native.PsoProblem."""

    def __init__(self, blocks: dict, evaluator: Any, swarm_units: list, vmaps: list, gap: dict,
                 on_anchor: tuple, canvas: float, cfg: Any) -> None:
        from pso_optimizer import _COST_ZERO_GUARD      # pso_optimizer imports this module
        size, n = len(swarm_units), len(swarm_units[0])
        slots = [b for u in swarm_units[0] for b in u.members]     # the same blocks in every particle
        idx = {b: i for i, b in enumerate(slots)}
        mem_ptr = [0]
        for u in swarm_units[0]:
            mem_ptr.append(mem_ptr[-1] + len(u.members))
        net_ptr, net_blk, rails, weights = _cost_args(evaluator, idx)
        uw, uh, mx, my, bw, bh, rail_y = [], [], [], [], [], [], []
        for units, vmap in zip(swarm_units, vmaps):
            uw += [u.w for u in units]
            uh += [u.h for u in units]
            off = [units[k].members[b] for k, u in enumerate(swarm_units[0]) for b in u.members]
            mx += [o[0] for o in off]
            my += [o[1] for o in off]
            var = {b: resolve_variant(blocks[b], b, vmap) for b in slots}
            bw += [var[b].get("main_bbox", {}).get("x_max", 0.0) for b in slots]
            bh += [var[b].get("main_bbox", {}).get("y_max", 0.0) for b in slots]
            rail_y += [var[b].get("pin_positions", {}).get(p, {}).get("y", 0.0) for b, p, _ in rails]
        gx, gy = [0.0] * (n * n), [0.0] * (n * n)
        for (a, b), (x, y) in gap.items():
            gx[a * n + b], gy[a * n + b] = x, y
        self._n = n
        self._p = module().PsoProblem(
            size, uw, uh, mem_ptr, [idx[b] for b in slots], mx, my, bw, bh, rail_y, gx, gy,
            net_ptr, net_blk, [idx[r[0]] for r in rails], [r[2] for r in rails], weights,
            tuple(-1 if a is None else a for a in on_anchor), canvas, canvas * cfg.v_max_factor,
            (cfg.inertia_w, cfg.c1, cfg.c2, cfg.overlap_penalty_w, cfg.turn_around_thresh, _COST_ZERO_GUARD))

    def cost(self, i: int, positions: dict[int, tuple[float, float]]) -> tuple[float, float]:
        """(total cost, overlap penalty) of particle i at unit positions {k: (x, y)}."""
        return self._p.cost(i, [positions[k][0] for k in range(self._n)], [positions[k][1] for k in range(self._n)])

    def run(self, swarm_pos: list, pb_pos: list, pb_cost: list, gb_pos: dict, gb_cost: float,
            max_iter: int, rng: Any, exact: bool = False) -> tuple[list[dict], list[float], list[tuple]]:
        """The swarm loop, seeded from rng; exact=True feeds it rng's own random() stream (the
        draws the Python loop would make, for the equality test). Returns (personal best positions,
        their costs, global-best improvements as (iteration, cost, particle, positions))."""
        n = self._n
        draws = [rng.random() for _ in range(2 * max_iter * len(pb_pos) * n)] if exact else None

        def flat(ps: list, a: int) -> list[float]:
            return [p[k][a] for p in ps for k in range(n)]
        bx, by, bc, events = self._p.run(flat(swarm_pos, 0), flat(swarm_pos, 1), flat(pb_pos, 0), flat(pb_pos, 1),
                                         list(pb_cost), flat([gb_pos], 0), flat([gb_pos], 1), gb_cost, max_iter,
                                         0 if exact else rng.getrandbits(64), draws)
        pbs = [{k: (bx[i * n + k], by[i * n + k]) for k in range(n)} for i in range(len(pb_pos))]
        return pbs, bc, [(it, c, i, dict(enumerate(zip(xs, ys)))) for it, c, i, xs, ys in events]


class SPKernel:
    """One SequencePairTopology problem with its CostEvaluator, marshalled for alda_native.SpProblem."""

    def __init__(self, topo: Any, evaluator: Any) -> None:
        blocks = topo._blocks
        self._bids = bids = list(topo._r_plus)
        idx = {b: i for i, b in enumerate(bids)}
        n = len(bids)
        variants = [blocks[b]["variants"] for b in bids]
        maxv = max(len(v) for v in variants)
        vw, vh = [0.0] * (n * maxv), [0.0] * (n * maxv)
        for i, vs in enumerate(variants):
            for k, v in enumerate(vs):
                vw[i * maxv + k], vh[i * maxv + k] = v["main_bbox"]["x_max"], v["main_bbox"]["y_max"]

        # the gaps seqpair_topology._pack takes
        keys = [topo._key[b] for b in bids]
        gx, gy = [0.0] * (n * n), [0.0] * (n * n)
        for i in range(n):
            for j in range(n):
                gx[i * n + j], gy[i * n + j] = topo._gap[keys[i], keys[j]]

        # partner: index, -1 = none, -2 = partner not placed (the Python moves then skip the swap)
        partner = [idx.get(topo._sym_partner[b], -2) if b in topo._sym_partner else -1 for b in bids]
        gidx = [topo._sym_group_idx.get(b, -1) for b in bids]
        gp_ptr, gp, gs_ptr, gs = [0], [], [0], []
        for g in topo._sym_groups:
            pairs, selfs = topo._members(g, idx)
            gp += [idx[b] for pair in pairs for b in pair]
            gs += [idx[s] for s in selfs]
            gp_ptr.append(len(gp) // 2)
            gs_ptr.append(len(gs))

        net_ptr, net_blk, rails, weights = _cost_args(evaluator, idx)
        rail_y = [0.0] * (max(len(rails), 1) * maxv)
        for k, (b, p, _) in enumerate(rails):
            for vi, v in enumerate(blocks[b]["variants"]):
                rail_y[k * maxv + vi] = v.get("pin_positions", {}).get(p, {}).get("y", 0.0)

        ax, ay = topo._anchors
        self._p = module().SpProblem(
            n, maxv, [len(v) for v in variants], vw, vh, gx, gy, tuple(topo._bound),
            (idx[ax] if ax in idx else -1, idx[ay] if ay in idx else -1), partner, gidx,
            list(topo._enforce_matching), gp_ptr, gp, gs_ptr, gs, net_ptr, net_blk,
            [idx[r[0]] for r in rails], [r[2] for r in rails], rail_y, weights)
        self._idx = idx

    def _state(self, topo: Any) -> tuple[list[int], list[int], list[int]]:
        idx = self._idx
        return ([idx[b] for b in topo._r_plus], [idx[b] for b in topo._r_minus],
                [topo._variant[b] for b in self._bids])

    def pack_cost(self, topo: Any) -> tuple[dict[str, tuple[float, float]], bool, float]:
        """(positions, feasible, cost) of the topology's current state, as _packed() + evaluate()."""
        cost, feasible, xs, ys = self._p.pack_cost(*self._state(topo))
        return dict(zip(self._bids, zip(xs, ys))), feasible, cost

    def sa(self, topo: Any, cfg: Any, epoch_size: int, max_iter: int, seed: int,
           reheat_cap: float) -> tuple[float, int, list[float], str]:
        """Whole SA run; the topology is left in the best state. (best cost, iterations, accept history, reason)."""
        best, n_iter, rp, rm, var, hist, reason = self._p.sa_run(
            *self._state(topo), seed, cfg.initial_temp, cfg.final_temp, cfg.timeout_sec, max_iter, epoch_size,
            cfg.stagnation_limit, cfg.max_reheats, (cfg.alpha_hot, cfg.alpha_normal, cfg.alpha_cool),
            (cfg.high_accept, cfg.low_accept, cfg.reheat_thresh), (cfg.reheat_factor, reheat_cap))
        bids, idx = self._bids, self._idx
        topo.restore_state(([bids[i] for i in rp], [bids[i] for i in rm], {b: var[idx[b]] for b in topo._variant}))
        return best, n_iter, hist, reason


class BSKernel:
    """One BStarTopology problem with its CostEvaluator, marshalled for alda_native.BsProblem.
    Trees go in and out as the rows of BStarTopology._serialize_tree, with block indices
    (-1 = the island node)."""

    def __init__(self, topo: Any, evaluator: Any) -> None:
        blocks = topo._blocks
        self._bids = bids = [b for b, blk in blocks.items() if "error" not in blk]
        self._idx = idx = {b: i for i, b in enumerate(bids)}
        variants = [blocks[b]["variants"] for b in bids]
        maxv = max(len(v) for v in variants)
        n = len(bids)
        vw, vh = [0.0] * (n * maxv), [0.0] * (n * maxv)
        for i, vs in enumerate(variants):
            for k, v in enumerate(vs):
                vw[i * maxv + k], vh[i * maxv + k] = v["main_bbox"]["x_max"], v["main_bbox"]["y_max"]

        keys = list(dict.fromkeys(topo._key[b] for b in bids))
        kidx = {k: i for i, k in enumerate(keys)}
        gx, gy, wpe = [], [], []
        for ka in keys:
            for kb in keys:
                x, y, w = topo._gaps[ka, kb]
                gx.append(x)
                gy.append(y)
                wpe.append(w)

        partner = [idx[topo._partner[b]] if topo._partner.get(b) is not None else -1 for b in bids]
        self_sym = [topo._is_self_sym.get(b, False) for b in bids]
        has_pairs = any(topo._partner.get(b) is not None and not topo._is_self_sym.get(b, False)
                        for b in topo._partner)

        net_ptr, net_blk, rails, weights = _cost_args(evaluator, idx)
        rail_y = [0.0] * (max(len(rails), 1) * maxv)
        for k, (b, p, _) in enumerate(rails):
            for vi, v in enumerate(blocks[b]["variants"]):
                rail_y[k * maxv + vi] = v.get("pin_positions", {}).get(p, {}).get("y", 0.0)

        ax, ay = topo._anchors
        self._p = module().BsProblem(
            maxv, [len(v) for v in variants], vw, vh, [kidx[topo._key[b]] for b in bids], gx, gy, wpe,
            partner, self_sym, [b in topo._left_of_pair for b in bids], has_pairs, tuple(topo._bound),
            (idx[ax] if ax in idx else -1, idx[ay] if ay in idx else -1),
            net_ptr, net_blk, [idx[r[0]] for r in rails], [r[2] for r in rails], rail_y, weights)

    def _tree(self, saved: tuple[list[tuple], int]) -> tuple:
        rows, r = saved
        idx = self._idx
        return ([-1 if h else idx[b] for b, _v, _l, _r, _p, h in rows], [row[1] for row in rows],
                [row[2] for row in rows], [row[3] for row in rows], [row[4] for row in rows], r)

    def _state(self, topo: Any) -> tuple[tuple, tuple]:
        return (self._tree(topo._serialize_tree(topo._nodes, topo._root)),
                self._tree(topo._serialize_tree(topo._inner_nodes, topo._inner_root)))

    def _load(self, topo: Any, outer: tuple, inner: tuple) -> None:
        """Restore the kernel's trees into topo; _is_rep follows from which pair members are inner nodes."""
        bids = self._bids

        def rows(t: tuple) -> tuple[list[tuple], int]:
            blk, var, l, r, p, root = t
            return ([(topo._ISLAND_ID if b < 0 else bids[b], v, a, c, d, b < 0)
                     for b, v, a, c, d in zip(blk, var, l, r, p)], root)
        in_inner = {bids[b] for b in inner[0]}
        is_rep = {b: (b in in_inner) if topo._partner.get(b) not in (None, b) else True for b in topo._is_rep}
        topo.restore_state((rows(outer), rows(inner), is_rep))

    def pack_cost(self, topo: Any) -> tuple[dict[str, tuple[float, float]], bool, float]:
        """(positions, feasible, cost) of the topology's current state, as _packed() + evaluate()."""
        cost, feasible, xs, ys = self._p.pack_cost(*self._state(topo))
        return dict(zip(self._bids, zip(xs, ys))), feasible, cost

    def walk(self, topo: Any, k: int, seed: int, t_norm: float) -> None:
        """k native moves at temperature t_norm, every feasible one kept; topo is left in the end state."""
        self._load(topo, *self._p.walk(*self._state(topo), k, seed, t_norm))

    def sa(self, topo: Any, cfg: Any, epoch_size: int, max_iter: int, seed: int,
           reheat_cap: float) -> tuple[float, int, list[float], str]:
        """Whole SA run; the topology is left in the best state. (best cost, iterations, accept history, reason)."""
        best, n_iter, outer, inner, hist, reason = self._p.sa_run(
            *self._state(topo), seed, cfg.initial_temp, cfg.final_temp, cfg.timeout_sec, max_iter, epoch_size,
            cfg.stagnation_limit, cfg.max_reheats, (cfg.alpha_hot, cfg.alpha_normal, cfg.alpha_cool),
            (cfg.high_accept, cfg.low_accept, cfg.reheat_thresh), (cfg.reheat_factor, reheat_cap))
        self._load(topo, outer, inner)
        return best, n_iter, hist, reason
