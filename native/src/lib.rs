//! Native kernels of the ALDA placement optimizer; the Python code is the reference and fallback.
//!
//! `SpProblem`: SequencePair pack + cost + SA run, mirroring seqpair_topology.py,
//! cost_evaluator.py and sa_optimizer.py. Pack and cost give exactly Python's numbers
//! (tests/test_native_seqpair.py); the SA uses its own RNG. Block, variant and group data come in
//! as flat lists built by WorkDir/scripts/lib/native.py (marshalled once per problem).
use pyo3::prelude::*;

const TOL: f64 = 1e-9;
const GRID: f64 = 0.005;

/// Python's `round(v, 6)`: the correctly rounded 6-decimal value. The fast path is exact unless
/// v·1e6 is within float noise of a .5 boundary; there the decimal formatter decides.
fn rnd6(v: f64) -> f64 {
    let f = v * 1e6;
    if ((f - f.floor()) - 0.5).abs() > 1e-6 {
        return f.round() / 1e6;
    }
    format!("{v:.6}").parse().unwrap()
}

/// Python's built-in `sum()` of floats (CPython ≥ 3.12: Neumaier compensated summation).
#[derive(Default)]
struct PySum {
    s: f64,
    c: f64,
}

impl PySum {
    fn add(&mut self, x: f64) {
        let t = self.s + x;
        self.c += if self.s.abs() >= x.abs() { (self.s - t) + x } else { (x - t) + self.s };
        self.s = t;
    }
    fn value(&self) -> f64 {
        if self.c != 0.0 && self.c.is_finite() { self.s + self.c } else { self.s }
    }
}

// ---------------------------------------------------------------- RNG (xoshiro256**, as spk.c)
struct Rng {
    s: [u64; 4],
}

impl Rng {
    fn new(mut seed: u64) -> Self {
        let mut s = [0u64; 4];
        for v in s.iter_mut() {
            seed = seed.wrapping_add(0x9E37_79B9_7F4A_7C15);
            let mut z = seed;
            z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
            z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
            *v = z ^ (z >> 31);
        }
        Rng { s }
    }
    fn next(&mut self) -> u64 {
        let s = &mut self.s;
        let r = s[1].wrapping_mul(5).rotate_left(7).wrapping_mul(9);
        let t = s[1] << 17;
        s[2] ^= s[0];
        s[3] ^= s[1];
        s[1] ^= s[2];
        s[0] ^= s[3];
        s[2] ^= t;
        s[3] = s[3].rotate_left(45);
        r
    }
    fn urand(&mut self) -> f64 {
        (self.next() >> 11) as f64 * (1.0 / (1u64 << 53) as f64)
    }
    fn irand(&mut self, n: usize) -> usize {
        (self.urand() * n as f64) as usize
    }
}

// ---------------------------------------------------------------- problem
#[pyclass(frozen)]
struct SpProblem {
    n: usize,
    maxv: usize,
    nv: Vec<usize>,
    vw: Vec<f64>,
    vh: Vec<f64>,
    gx: Vec<f64>,
    gy: Vec<f64>,
    bound: [f64; 2],
    anchors: [i64; 2],
    partner: Vec<i64>,
    gidx: Vec<i64>,
    enforce: Vec<bool>,
    pairs: Vec<Vec<(usize, usize)>>,
    selfs: Vec<Vec<usize>>,
    nets: Vec<Vec<usize>>,
    rail_blk: Vec<usize>,
    rail_vdd: Vec<bool>,
    rail_y: Vec<f64>,
    w_area: f64,
    c_hpwl: f64,
    c_rail: f64,
    w_ar: f64,
    t_ar: f64,
}

struct Work {
    x: Vec<f64>,
    y: Vec<f64>,
    w: Vec<f64>,
    h: Vec<f64>,
    cx: Vec<f64>,
    cy: Vec<f64>,
    pm: Vec<usize>,
    pos: Vec<usize>,
}

impl Work {
    fn new(n: usize) -> Self {
        Work {
            x: vec![0.0; n],
            y: vec![0.0; n],
            w: vec![0.0; n],
            h: vec![0.0; n],
            cx: vec![0.0; n],
            cy: vec![0.0; n],
            pm: vec![0; n],
            pos: vec![0; n],
        }
    }
}

struct SaCfg {
    initial_temp: f64,
    final_temp: f64,
    timeout_sec: f64,
    max_iter: usize,
    epoch: usize,
    stagnation_limit: usize,
    max_reheats: usize,
    a_hot: f64,
    a_norm: f64,
    a_cool: f64,
    hi: f64,
    lo: f64,
    reheat_th: f64,
    reheat_f: f64,
    reheat_cap: f64,
}

impl SpProblem {
    fn raise_x(&self, x: &mut [f64], pos: &[usize], w: &[f64]) -> bool {
        let mut moved = false;
        for (pairs, selfs) in self.pairs.iter().zip(&self.selfs) {
            let mut axis2 = 0.0;
            let mut any = false;
            for &(a, b) in pairs {
                let (l, r) = if pos[a] < pos[b] { (a, b) } else { (b, a) };
                let v = x[pos[l]] + w[l] + x[pos[r]];
                if !any || v > axis2 {
                    axis2 = v;
                }
                any = true;
            }
            for &s in selfs {
                let v = 2.0 * x[pos[s]] + w[s];
                if !any || v > axis2 {
                    axis2 = v;
                }
                any = true;
            }
            if let Some(&s0) = selfs.first() {
                let mut k = (axis2 / GRID + 0.5 - 1e-6).round_ties_even() as i64;
                let d = k - (w[s0] / GRID).round_ties_even() as i64;
                k += d.rem_euclid(2);
                axis2 = k as f64 * GRID;
            }
            for &(a, b) in pairs {
                let (l, r) = if pos[a] < pos[b] { (a, b) } else { (b, a) };
                let t = axis2 - x[pos[l]] - w[l];
                if t > x[pos[r]] + TOL {
                    x[pos[r]] = t;
                    moved = true;
                }
            }
            for &s in selfs {
                let t = (axis2 - w[s]) / 2.0;
                if t > x[pos[s]] + TOL {
                    x[pos[s]] = t;
                    moved = true;
                }
            }
        }
        moved
    }

    fn raise_y(&self, y: &mut [f64], pos: &[usize]) -> bool {
        let mut moved = false;
        for pairs in &self.pairs {
            for &(a, b) in pairs {
                let (ia, ib) = (pos[a], pos[b]);
                let top = y[ia].max(y[ib]);
                if top - y[ia].min(y[ib]) > TOL {
                    y[ia] = top;
                    y[ib] = top;
                    moved = true;
                }
            }
        }
        moved
    }

    /// Longest path in the H (axis 0) or V DAG alternated with the symmetry constraints.
    fn fixed_point(&self, horizontal: bool, rp: &[usize], wk: &mut Work) -> bool {
        let n = self.n;
        let Work { w, h, cx, cy, pm, pos, .. } = wk;
        let c = if horizontal { cx } else { cy };
        c.iter_mut().for_each(|v| *v = 0.0);
        let (dim, gap) = if horizontal { (&*w, &self.gx) } else { (&*h, &self.gy) };
        for _ in 0..4 * n + 1 {
            for i in 0..n {
                let a = rp[i];
                let pa = pm[a];
                let row = &gap[a * n..a * n + n];
                let ci = c[i];
                let da = dim[a];
                let (_, tail) = c.split_at_mut(i + 1);
                for (cj, &b) in tail.iter_mut().zip(&rp[i + 1..]) {
                    if (pa < pm[b]) != horizontal {
                        continue;
                    }
                    let wgt = da + row[b];
                    if ci + wgt > *cj + TOL {
                        *cj = ci + wgt;
                    }
                }
            }
            let moved = if horizontal { self.raise_x(c, pos, w) } else { self.raise_y(c, pos) };
            if !moved {
                return true;
            }
        }
        false
    }

    fn pack(&self, rp: &[usize], rm: &[usize], var: &[usize], wk: &mut Work) -> bool {
        let n = self.n;
        for i in 0..n {
            wk.pm[rm[i]] = i;
            wk.pos[rp[i]] = i;
        }
        for b in 0..n {
            wk.w[b] = self.vw[b * self.maxv + var[b]];
            wk.h[b] = self.vh[b * self.maxv + var[b]];
        }
        let okx = self.fixed_point(true, rp, wk);
        let oky = self.fixed_point(false, rp, wk);
        for b in 0..n {
            wk.x[b] = rnd6(wk.cx[wk.pos[b]]);
            wk.y[b] = rnd6(wk.cy[wk.pos[b]]);
        }
        for pairs in &self.pairs {
            for &(a, b) in pairs {
                if wk.x[a] > wk.x[b] {
                    wk.x.swap(a, b);
                    wk.y.swap(a, b);
                }
            }
        }
        let feas = okx
            && oky
            && (0..n).all(|b| wk.x[b] + wk.w[b] <= self.bound[0] + 1e-6 && wk.y[b] + wk.h[b] <= self.bound[1] + 1e-6);
        for axis in 0..2 {
            let a = self.anchors[axis];
            if a < 0 {
                continue;
            }
            let a = a as usize;
            let (c, d) = if axis == 0 { (&mut wk.x, &wk.w) } else { (&mut wk.y, &wk.h) };
            let ext = (0..n).map(|b| c[b] + d[b]).fold(f64::NEG_INFINITY, f64::max);
            if 2.0 * c[a] + d[a] <= ext + TOL {
                continue;
            }
            for b in 0..n {
                c[b] = rnd6(ext - c[b] - d[b]);
            }
        }
        feas
    }

    fn cost(&self, var: &[usize], wk: &Work) -> f64 {
        let n = self.n;
        let (x, y, w, h) = (&wk.x, &wk.y, &wk.w, &wk.h);
        let (mut x0, mut y0, mut x1, mut y1) = (f64::INFINITY, f64::INFINITY, f64::NEG_INFINITY, f64::NEG_INFINITY);
        for b in 0..n {
            x0 = x0.min(x[b]);
            y0 = y0.min(y[b]);
            x1 = x1.max(x[b] + w[b]);
            y1 = y1.max(y[b] + h[b]);
        }
        let (wt, ht) = (x1 - x0, y1 - y0);
        let mut hpwl = 0.0;
        for net in &self.nets {
            let (mut lx, mut hx, mut ly, mut hy) = (f64::INFINITY, f64::NEG_INFINITY, f64::INFINITY, f64::NEG_INFINITY);
            for &b in net {
                let (cx, cy) = (x[b] + w[b] / 2.0, y[b] + h[b] / 2.0);
                lx = lx.min(cx);
                hx = hx.max(cx);
                ly = ly.min(cy);
                hy = hy.max(cy);
            }
            hpwl += (hx - lx) + (hy - ly);
        }
        // two sum() calls, then added: the same float result as cost_evaluator
        let (mut vdd, mut vss) = (PySum::default(), PySum::default());
        for k in 0..self.rail_blk.len() {
            let b = self.rail_blk[k];
            let py = y[b] + self.rail_y[k * self.maxv + var[b]];
            if self.rail_vdd[k] {
                vdd.add(y1 - py);
            } else {
                vss.add(py - y0);
            }
        }
        let rails = vdd.value() + vss.value();
        let mut c = self.w_area * (wt + ht) + self.c_hpwl * hpwl + self.c_rail * rails;
        c += self.w_ar * 0f64.max((wt - self.t_ar * ht).max(ht - self.t_ar * wt));
        c
    }

    // ------------------------------------------------------------ moves (as seqpair_topology M1/M2/M3)
    fn op_seq(&self, a: &mut Vec<usize>, b: &mut [usize], rng: &mut Rng) {
        let n = self.n;
        if n < 2 {
            return;
        }
        let bid = a[rng.irand(n)];
        let g = self.gidx[bid];
        if g < 0 {
            let i = a.iter().position(|&v| v == bid).unwrap();
            a.remove(i);
            let k = rng.irand(n);
            a.insert(k, bid);
            return;
        }
        let mem: Vec<usize> = a.iter().copied().filter(|&v| self.gidx[v] == g && v != bid).collect();
        if mem.is_empty() {
            return;
        }
        let other = mem[rng.irand(mem.len())];
        let i = a.iter().position(|&v| v == bid).unwrap();
        let j = a.iter().position(|&v| v == other).unwrap();
        a.swap(i, j);
        // partner: block index, -1 = none (the block itself), -2 = not placed (python: no swap)
        let (qa, qb) = (self.partner[bid], self.partner[other]);
        let pa = if qa < 0 { bid } else { qa as usize };
        let pb = if qb < 0 { other } else { qb as usize };
        if pa != pb && qa != -2 && qb != -2 {
            let ki = b.iter().position(|&v| v == pa).unwrap();
            let kj = b.iter().position(|&v| v == pb).unwrap();
            b.swap(ki, kj);
        }
    }

    fn op_var(&self, var: &mut [usize], rng: &mut Rng) {
        let bid = rng.irand(self.n);
        let nv = self.nv[bid];
        if nv <= 1 {
            return;
        }
        let mut nw = rng.irand(nv - 1);
        if nw >= var[bid] {
            nw += 1;
        }
        var[bid] = nw;
        let (p, g) = (self.partner[bid], self.gidx[bid]);
        if p >= 0 && p as usize != bid && g >= 0 && self.enforce[g as usize] && self.nv[p as usize] > nw {
            var[p as usize] = nw;
        }
    }

    /// One move: perturb, pack, cost. A refused (infeasible) move restores the state and costs `cur`.
    #[allow(clippy::too_many_arguments)]
    fn move_eval(
        &self,
        st: &mut (Vec<usize>, Vec<usize>, Vec<usize>),
        save: &mut (Vec<usize>, Vec<usize>, Vec<usize>),
        wk: &mut Work,
        rng: &mut Rng,
        cur: f64,
    ) -> f64 {
        save.0.clone_from(&st.0);
        save.1.clone_from(&st.1);
        save.2.clone_from(&st.2);
        let u = rng.urand();
        if u < 0.4 {
            self.op_seq(&mut st.0, &mut st.1, rng);
        } else if u < 0.8 {
            self.op_seq(&mut st.1, &mut st.0, rng);
        } else {
            self.op_var(&mut st.2, rng);
        }
        if !self.pack(&st.0, &st.1, &st.2, wk) {
            st.0.clone_from(&save.0);
            st.1.clone_from(&save.1);
            st.2.clone_from(&save.2);
            return cur;
        }
        self.cost(&st.2, wk)
    }

    /// SA as sa_optimizer.SimulatedAnnealingOptimizer.run. Leaves the best state in `st`;
    /// returns (best cost, iterations, acceptance rate per epoch, termination reason).
    fn sa(&self, cfg: &SaCfg, st: &mut (Vec<usize>, Vec<usize>, Vec<usize>), seed: u64) -> (f64, usize, Vec<f64>, &'static str) {
        let mut wk = Work::new(self.n);
        let mut rng = Rng::new(seed);
        let mut save = st.clone();
        self.pack(&st.0, &st.1, &st.2, &mut wk);
        let mut cur = self.cost(&st.2, &wk);
        let mut best = cur;
        let mut best_st = st.clone();
        let mut temp = cfg.initial_temp;
        let (mut it, mut stag, mut reheats) = (0usize, 0usize, 0usize);
        let mut hist = Vec::new();
        let t0 = std::time::Instant::now();
        while it < cfg.max_iter && temp > cfg.final_temp {
            let mut acc = 0usize;
            for _ in 0..cfg.epoch {
                let r = rng.urand();
                let c = self.move_eval(st, &mut save, &mut wk, &mut rng, cur);
                let d = c - cur;
                if d < 0.0 || r < (-d / temp).exp() {
                    cur = c;
                    acc += 1;
                    if c < best {
                        best = c;
                        best_st.clone_from(st);
                    }
                } else {
                    st.0.clone_from(&save.0);
                    st.1.clone_from(&save.1);
                    st.2.clone_from(&save.2);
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
        *st = best_st;
        (best, it, hist, reason)
    }
}

#[pymethods]
impl SpProblem {
    /// Flat layout as spk.py's `Native`: per block × variant dims, n×n gaps, group pairs/selfs in CSR.
    #[new]
    #[allow(clippy::too_many_arguments)]
    fn new(
        n: usize,
        maxv: usize,
        nv: Vec<usize>,
        vw: Vec<f64>,
        vh: Vec<f64>,
        gx: Vec<f64>,
        gy: Vec<f64>,
        bound: (f64, f64),
        anchors: (i64, i64),
        partner: Vec<i64>,
        gidx: Vec<i64>,
        enforce: Vec<bool>,
        gp_ptr: Vec<usize>,
        gp: Vec<usize>,
        gs_ptr: Vec<usize>,
        gs: Vec<usize>,
        net_ptr: Vec<usize>,
        net_blk: Vec<usize>,
        rail_blk: Vec<usize>,
        rail_vdd: Vec<bool>,
        rail_y: Vec<f64>,
        weights: (f64, f64, f64, f64, f64),
    ) -> Self {
        let ng = gp_ptr.len() - 1;
        let pairs = (0..ng).map(|g| (gp_ptr[g]..gp_ptr[g + 1]).map(|k| (gp[2 * k], gp[2 * k + 1])).collect()).collect();
        let selfs = (0..ng).map(|g| gs[gs_ptr[g]..gs_ptr[g + 1]].to_vec()).collect();
        let nets = (0..net_ptr.len() - 1).map(|e| net_blk[net_ptr[e]..net_ptr[e + 1]].to_vec()).collect();
        SpProblem {
            n,
            maxv,
            nv,
            vw,
            vh,
            gx,
            gy,
            bound: [bound.0, bound.1],
            anchors: [anchors.0, anchors.1],
            partner,
            gidx,
            enforce,
            pairs,
            selfs,
            nets,
            rail_blk,
            rail_vdd,
            rail_y,
            w_area: weights.0,
            c_hpwl: weights.1,
            c_rail: weights.2,
            w_ar: weights.3,
            t_ar: weights.4,
        }
    }

    /// One pack + cost: (cost, feasible, xs, ys), positions per block index.
    fn pack_cost(&self, rp: Vec<usize>, rm: Vec<usize>, var: Vec<usize>) -> (f64, bool, Vec<f64>, Vec<f64>) {
        let mut wk = Work::new(self.n);
        let feas = self.pack(&rp, &rm, &var, &mut wk);
        let c = self.cost(&var, &wk);
        (c, feas, wk.x, wk.y)
    }

    /// Whole SA run. Returns (best cost, iterations, best rp, best rm, best variants,
    /// acceptance rate per epoch, termination reason).
    #[allow(clippy::too_many_arguments)]
    fn sa_run(
        &self,
        rp: Vec<usize>,
        rm: Vec<usize>,
        var: Vec<usize>,
        seed: u64,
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
    ) -> (f64, usize, Vec<usize>, Vec<usize>, Vec<usize>, Vec<f64>, &'static str) {
        let cfg = SaCfg {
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
        };
        let mut st = (rp, rm, var);
        let (best, it, hist, reason) = self.sa(&cfg, &mut st, seed);
        (best, it, st.0, st.1, st.2, hist, reason)
    }
}

#[pymodule]
fn alda_native(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_class::<SpProblem>()?;
    m.add("__version__", env!("CARGO_PKG_VERSION"))?;
    Ok(())
}
