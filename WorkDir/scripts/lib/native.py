"""
Native (Rust) kernels: crate native/, Python module alda_native (`maturin develop --release`).

The Python code stays the reference and the fallback. module() returns alda_native when it is
installed and not switched off with ALDA_NATIVE=0 (main.py --native off); otherwise None, and
every caller runs its Python path. Read at call time, so the setting reaches the warmup workers.

SPKernel marshals one SequencePair problem (blocks, variants, block-pair gaps, symmetry, nets,
rail pins, weights) into flat lists once; states go in and out as block-id lists.
"""
from __future__ import annotations

import os
from typing import Any

from log_setup import get_logger
from spacing import compute_block_spacing, is_wpe_pair, spacing_key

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

        # gaps as seqpair_topology._pack takes them: WPE pairs need max(x, y) in both directions
        keys = [{"device_type": spacing_key(blocks[b])} for b in bids]
        gx, gy = [0.0] * (n * n), [0.0] * (n * n)
        for i in range(n):
            for j in range(n):
                sp = compute_block_spacing(keys[i], keys[j])
                if is_wpe_pair(keys[i], keys[j]):
                    gx[i * n + j] = gy[i * n + j] = max(sp.x_spacing, sp.y_spacing)
                else:
                    gx[i * n + j], gy[i * n + j] = sp.x_spacing, sp.y_spacing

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

        terms, w = evaluator._terms, evaluator._w
        nets = [[idx[b] for b in net if b in idx] for net in terms.hpwl_bids.values()]
        nets = [m for m in nets if len(m) >= 2]
        net_ptr = [0]
        for m in nets:
            net_ptr.append(net_ptr[-1] + len(m))
        rails = [(b, p, True) for b, p in terms.vdd_pins] + [(b, p, False) for b, p in terms.vss_pins]
        rails = [r for r in rails if r[0] in idx]
        rail_y = [0.0] * (max(len(rails), 1) * maxv)
        for k, (b, p, _) in enumerate(rails):
            for vi, v in enumerate(blocks[b]["variants"]):
                rail_y[k * maxv + vi] = v.get("pin_positions", {}).get(p, {}).get("y", 0.0)

        ax, ay = topo._anchors
        self._p = module().SpProblem(
            n, maxv, [len(v) for v in variants], vw, vh, gx, gy, tuple(topo._bound),
            (idx[ax] if ax in idx else -1, idx[ay] if ay in idx else -1), partner, gidx,
            list(topo._enforce_matching), gp_ptr, gp, gs_ptr, gs, net_ptr, [b for m in nets for b in m],
            [idx[r[0]] for r in rails], [r[2] for r in rails], rail_y,
            (w.area_weight, w.wirelength_weight / max(len(terms.hpwl_bids), 1),
             w.wirelength_weight / max(terms.n_rail_pins, 1), w.aspect_ratio_weight, w.target_aspect_ratio))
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
