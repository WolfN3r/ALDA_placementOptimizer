//! PSO swarm loop of pso_optimizer.PSOOptimizer._run_pso (the `for it in range(max_iter)` part).
//! Particle cost (place_members + CostEvaluator.evaluate + _overlap_penalty) equals Python's exactly;
//! r1, r2 come from the kernel's own RNG. Setup, start particles and the final settle stay in Python.
use crate::cost::Cost;
use crate::{rnd6, Rng};
use pyo3::prelude::*;

const TOL: f64 = 1e-9; // warmup_units._TOL

#[pyclass(frozen)]
pub(crate) struct PsoProblem {
    size: usize,
    n: usize,
    nb: usize,
    uw: Vec<f64>,       // size × n unit widths
    uh: Vec<f64>,
    mem_ptr: Vec<usize>, // members of unit k: slots mem_ptr[k]..mem_ptr[k + 1]
    mem_blk: Vec<usize>, // block index per slot
    mx: Vec<f64>,       // size × nb member offset per slot
    my: Vec<f64>,
    bw: Vec<f64>,       // size × nb block size per block index (the particle's variants)
    bh: Vec<f64>,
    rail_y: Vec<f64>,   // size × rail pins: pin y offset in the particle's variant
    gx: Vec<f64>,       // n × n unit gaps (a < b)
    gy: Vec<f64>,
    cost: Cost,
    anchors: [i64; 2],
    canvas: f64,
    v_max: f64,
    inertia: f64,
    c1: f64,
    c2: f64,
    overlap_w: f64,
    turn_thresh: f64,
    zero_guard: f64,
}

impl PsoProblem {
    /// (total cost, overlap penalty) of particle i at unit corners ux, uy; xb, yb are work buffers.
    fn particle_cost(&self, i: usize, ux: &[f64], uy: &[f64], xb: &mut [f64], yb: &mut [f64]) -> (f64, f64) {
        let (n, nb) = (self.n, self.nb);
        for k in 0..n {
            for s in self.mem_ptr[k]..self.mem_ptr[k + 1] {
                let b = self.mem_blk[s];
                xb[b] = rnd6(ux[k] + self.mx[i * nb + s]);
                yb[b] = rnd6(uy[k] + self.my[i * nb + s]);
            }
        }
        let nr = self.cost.rail_blk.len();
        let c = self.cost.eval(xb, yb, &self.bw[i * nb..(i + 1) * nb], &self.bh[i * nb..(i + 1) * nb], |k| {
            self.rail_y[i * nr + k]
        });
        let (uw, uh) = (&self.uw[i * n..(i + 1) * n], &self.uh[i * n..(i + 1) * n]);
        let mut total = 0.0;
        for a in 0..n {
            for b in a + 1..n {
                let vx = (uw[a] + uw[b]) / 2.0 + self.gx[a * n + b] - ((ux[a] + uw[a] / 2.0) - (ux[b] + uw[b] / 2.0)).abs();
                let vy = (uh[a] + uh[b]) / 2.0 + self.gy[a * n + b] - ((uy[a] + uh[a] / 2.0) - (uy[b] + uh[b] / 2.0)).abs();
                if vx > 0.0 && vy > 0.0 {
                    total += vx * vy;
                }
            }
        }
        let overlap = self.overlap_w * total;
        (c + overlap, overlap)
    }
}

#[pymethods]
impl PsoProblem {
    #[new]
    #[allow(clippy::too_many_arguments)]
    fn new(
        size: usize,
        uw: Vec<f64>,
        uh: Vec<f64>,
        mem_ptr: Vec<usize>,
        mem_blk: Vec<usize>,
        mx: Vec<f64>,
        my: Vec<f64>,
        bw: Vec<f64>,
        bh: Vec<f64>,
        rail_y: Vec<f64>,
        gx: Vec<f64>,
        gy: Vec<f64>,
        net_ptr: Vec<usize>,
        net_blk: Vec<usize>,
        rail_blk: Vec<usize>,
        rail_vdd: Vec<bool>,
        weights: (f64, f64, f64, f64, f64, f64),
        anchors: (i64, i64),
        canvas: f64,
        v_max: f64,
        pso: (f64, f64, f64, f64, f64, f64),
    ) -> Self {
        let n = mem_ptr.len() - 1;
        PsoProblem {
            size,
            n,
            nb: mem_blk.len(),
            uw,
            uh,
            mem_ptr,
            mem_blk,
            mx,
            my,
            bw,
            bh,
            rail_y,
            gx,
            gy,
            cost: Cost::new(&net_ptr, &net_blk, rail_blk, rail_vdd, weights),
            anchors: [anchors.0, anchors.1],
            canvas,
            v_max,
            inertia: pso.0,
            c1: pso.1,
            c2: pso.2,
            overlap_w: pso.3,
            turn_thresh: pso.4,
            zero_guard: pso.5,
        }
    }

    /// Particle i's (total cost, overlap) at unit corners xs, ys.
    fn cost(&self, i: usize, xs: Vec<f64>, ys: Vec<f64>) -> (f64, f64) {
        let (mut xb, mut yb) = (vec![0.0; self.nb], vec![0.0; self.nb]);
        self.particle_cost(i, &xs, &ys, &mut xb, &mut yb)
    }

    /// The swarm loop from the start state (positions, personal and global bests; velocities 0,
    /// turn-around +1). r1, r2 come from the kernel's RNG, or from `draws` (Python's random stream,
    /// for the equality test). Returns (personal best x, y, cost per particle, improvements of the global
    /// best as (iteration, cost, particle, unit x, unit y)).
    #[allow(clippy::too_many_arguments, clippy::type_complexity)]
    fn run(
        &self,
        mut px: Vec<f64>,
        mut py: Vec<f64>,
        mut bx: Vec<f64>,
        mut by: Vec<f64>,
        mut bc: Vec<f64>,
        mut gbx: Vec<f64>,
        mut gby: Vec<f64>,
        mut gbc: f64,
        max_iter: usize,
        seed: u64,
        draws: Option<Vec<f64>>,
    ) -> (Vec<f64>, Vec<f64>, Vec<f64>, Vec<(usize, f64, usize, Vec<f64>, Vec<f64>)>) {
        let (size, n) = (self.size, self.n);
        let mut rng = Rng::new(seed);
        let mut d = 0;
        let mut urand = || match &draws {
            Some(v) => {
                d += 1;
                v[d - 1]
            }
            None => rng.urand(),
        };
        let (mut vx, mut vy) = (vec![0.0; size * n], vec![0.0; size * n]);
        let mut turn = vec![1.0; size];
        let (mut nx, mut ny, mut nvx, mut nvy) = (vec![0.0; n], vec![0.0; n], vec![0.0; n], vec![0.0; n]);
        let mut mir = vec![0.0; n];
        let (mut xb, mut yb) = (vec![0.0; self.nb], vec![0.0; self.nb]);
        let mut events = Vec::new();
        for it in 0..max_iter {
            for i in 0..size {
                let t = turn[i];
                let (uw, uh) = (&self.uw[i * n..(i + 1) * n], &self.uh[i * n..(i + 1) * n]);
                for k in 0..n {
                    let (r1, r2) = (urand(), urand());
                    let o = i * n + k;
                    let (x, y) = (px[o], py[o]);
                    let a = t * (self.inertia * vx[o] + self.c1 * r1 * (bx[o] - x) + self.c2 * r2 * (gbx[k] - x));
                    let b = t * (self.inertia * vy[o] + self.c1 * r1 * (by[o] - y) + self.c2 * r2 * (gby[k] - y));
                    nvx[k] = (-self.v_max).max(self.v_max.min(a));
                    nvy[k] = (-self.v_max).max(self.v_max.min(b));
                    nx[k] = 0f64.max((self.canvas - uw[k]).min(x + nvx[k]));
                    ny[k] = 0f64.max((self.canvas - uh[k]).min(y + nvy[k]));
                }
                // warmup_units.orient on one axis; velocities flip when the layout was mirrored
                for axis in 0..2 {
                    if self.anchors[axis] < 0 {
                        continue;
                    }
                    let an = self.anchors[axis] as usize;
                    let (c, d, v) = if axis == 0 { (&mut nx, uw, &mut nvx) } else { (&mut ny, uh, &mut nvy) };
                    let ext = (0..n).map(|k| c[k] + d[k]).fold(f64::NEG_INFINITY, f64::max);
                    if 2.0 * c[an] + d[an] <= ext + TOL {
                        continue;
                    }
                    for k in 0..n {
                        mir[k] = rnd6(ext - c[k] - d[k]);
                    }
                    if mir[..] != c[..] {
                        c.copy_from_slice(&mir);
                        for vk in v.iter_mut() {
                            *vk = -*vk;
                        }
                    }
                }
                let (cost, overlap) = self.particle_cost(i, &nx, &ny, &mut xb, &mut yb);
                turn[i] = if cost > self.zero_guard && overlap / cost > self.turn_thresh { -1.0 } else { 1.0 };
                let r = i * n..(i + 1) * n;
                vx[r.clone()].copy_from_slice(&nvx);
                vy[r.clone()].copy_from_slice(&nvy);
                px[r.clone()].copy_from_slice(&nx);
                py[r.clone()].copy_from_slice(&ny);
                if cost < bc[i] {
                    bx[r.clone()].copy_from_slice(&nx);
                    by[r].copy_from_slice(&ny);
                    bc[i] = cost;
                }
                if cost < gbc {
                    gbx.copy_from_slice(&nx);
                    gby.copy_from_slice(&ny);
                    gbc = cost;
                    events.push((it, cost, i, nx.clone(), ny.clone()));
                }
            }
        }
        (bx, by, bc, events)
    }
}
