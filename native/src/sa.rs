//! The SA loop of sa_optimizer.SimulatedAnnealingOptimizer.run, shared by every topology kernel.
//! A topology supplies pack + cost (`eval`) and one move (`step`).
use crate::Rng;

pub(crate) struct SaCfg {
    pub(crate) initial_temp: f64,
    pub(crate) final_temp: f64,
    pub(crate) timeout_sec: f64,
    pub(crate) max_iter: usize,
    pub(crate) epoch: usize,
    pub(crate) stagnation_limit: usize,
    pub(crate) max_reheats: usize,
    pub(crate) a_hot: f64,
    pub(crate) a_norm: f64,
    pub(crate) a_cool: f64,
    pub(crate) hi: f64,
    pub(crate) lo: f64,
    pub(crate) reheat_th: f64,
    pub(crate) reheat_f: f64,
    pub(crate) reheat_cap: f64,
}

pub(crate) trait Anneal {
    type State: Clone;
    type Work;
    fn work(&self) -> Self::Work;
    /// dst = src without reallocating.
    fn copy(dst: &mut Self::State, src: &Self::State);
    /// Pack + cost of the state, feasible or not (the start cost).
    fn eval(&self, st: &Self::State, wk: &mut Self::Work) -> f64;
    /// One move at normalised temperature t (1 hot … 0 cold): Some(cost of the new state), or None
    /// when the move is refused (infeasible, or nothing to do) — the loop then restores the state
    /// and counts it as an accepted move of delta 0, as Python's perturb() + decode() do.
    fn step(&self, st: &mut Self::State, wk: &mut Self::Work, rng: &mut Rng, t: f64) -> Option<f64>;
}

/// Leaves the best state in `st`; returns (best cost, iterations, acceptance rate per epoch,
/// termination reason).
pub(crate) fn sa<P: Anneal>(p: &P, cfg: &SaCfg, st: &mut P::State, seed: u64) -> (f64, usize, Vec<f64>, &'static str) {
    let mut wk = p.work();
    let mut rng = Rng::new(seed);
    let mut save = st.clone();
    let mut cur = p.eval(st, &mut wk);
    let mut best = cur;
    let mut best_st = st.clone();
    let mut temp = cfg.initial_temp;
    let (mut it, mut stag, mut reheats) = (0usize, 0usize, 0usize);
    let mut hist = Vec::new();
    let t0 = std::time::Instant::now();
    while it < cfg.max_iter && temp > cfg.final_temp {
        let t_norm = (temp / cfg.initial_temp).max(0.0).min(1.0);
        let mut acc = 0usize;
        for _ in 0..cfg.epoch {
            let r = rng.urand();
            P::copy(&mut save, st);
            let c = match p.step(st, &mut wk, &mut rng, t_norm) {
                Some(c) => c,
                None => {
                    P::copy(st, &save);
                    cur
                }
            };
            let d = c - cur;
            if d < 0.0 || r < (-d / temp).exp() {
                cur = c;
                acc += 1;
                if c < best {
                    best = c;
                    P::copy(&mut best_st, st);
                }
            } else {
                P::copy(st, &save);
            }
            it += 1;
        }
        let rate = acc as f64 / cfg.epoch as f64;
        hist.push(rate);
        if rate > cfg.hi {
            temp *= cfg.a_hot;
            stag = 0;
        } else if rate >= cfg.lo {
            temp *= cfg.a_norm;
            stag = 0;
        } else if rate >= cfg.reheat_th {
            temp *= cfg.a_cool;
            stag += 1;
        } else {
            stag += 1;
        }
        if stag >= cfg.stagnation_limit && reheats < cfg.max_reheats {
            temp = (temp * cfg.reheat_f).min(cfg.initial_temp * cfg.reheat_cap);
            reheats += 1;
            stag = 0;
        }
        if cfg.timeout_sec > 0.0 && t0.elapsed().as_secs_f64() >= cfg.timeout_sec {
            break;
        }
    }
    let reason = if temp <= cfg.final_temp {
        "temp_floor"
    } else if stag >= cfg.stagnation_limit {
        "stagnation"
    } else if cfg.timeout_sec > 0.0 && t0.elapsed().as_secs_f64() >= cfg.timeout_sec {
        "timeout"
    } else {
        "max_iter"
    };
    P::copy(st, &best_st);
    (best, it, hist, reason)
}

/// SaCfg from the arguments every kernel's sa_run takes (as native.py passes them).
#[allow(clippy::too_many_arguments)]
pub(crate) fn cfg(
    initial_temp: f64,
    final_temp: f64,
    timeout_sec: f64,
    max_iter: usize,
    epoch: usize,
    stagnation_limit: usize,
    max_reheats: usize,
    alphas: (f64, f64, f64),
    accept: (f64, f64, f64),
    reheat: (f64, f64),
) -> SaCfg {
    SaCfg {
        initial_temp,
        final_temp,
        timeout_sec,
        max_iter,
        epoch,
        stagnation_limit,
        max_reheats,
        a_hot: alphas.0,
        a_norm: alphas.1,
        a_cool: alphas.2,
        hi: accept.0,
        lo: accept.1,
        reheat_th: accept.2,
        reheat_f: reheat.0,
        reheat_cap: reheat.1,
    }
}
