//! cost_evaluator.CostEvaluator.evaluate, shared by every kernel: exactly Python's float result.
use crate::PySum;

pub(crate) struct Cost {
    nets: Vec<Vec<usize>>,
    pub(crate) rail_blk: Vec<usize>,
    rail_vdd: Vec<bool>,
    w_area: f64,
    c_hpwl: f64,
    c_rail: f64,
    w_ar: f64,
    ar_hi: f64,
    ar_lo: f64,
}

impl Cost {
    /// nets in CSR (block indices), rail pins (block, is_vdd), weights as native.cost_args builds them.
    pub(crate) fn new(
        net_ptr: &[usize],
        net_blk: &[usize],
        rail_blk: Vec<usize>,
        rail_vdd: Vec<bool>,
        weights: (f64, f64, f64, f64, f64, f64),
    ) -> Self {
        let nets = (0..net_ptr.len() - 1).map(|e| net_blk[net_ptr[e]..net_ptr[e + 1]].to_vec()).collect();
        Cost {
            nets,
            rail_blk,
            rail_vdd,
            w_area: weights.0,
            c_hpwl: weights.1,
            c_rail: weights.2,
            w_ar: weights.3,
            ar_hi: weights.4,
            ar_lo: weights.5,
        }
    }

    /// Lower-left corners x, y and sizes w, h per block; rail_y(k) = pin offset of rail pin k.
    pub(crate) fn eval(&self, x: &[f64], y: &[f64], w: &[f64], h: &[f64], rail_y: impl Fn(usize) -> f64) -> f64 {
        let (mut x0, mut y0, mut x1, mut y1) = (f64::INFINITY, f64::INFINITY, f64::NEG_INFINITY, f64::NEG_INFINITY);
        for b in 0..x.len() {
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
            let py = y[self.rail_blk[k]] + rail_y(k);
            if self.rail_vdd[k] {
                vdd.add(y1 - py);
            } else {
                vss.add(py - y0);
            }
        }
        let rails = vdd.value() + vss.value();
        let mut c = self.w_area * (wt + ht) + self.c_hpwl * hpwl + self.c_rail * rails;
        // W/H band [ar_lo, ar_hi] = [target/tol, target·tol]: too wide past ar_hi, too tall below ar_lo
        c += self.w_ar * 0f64.max((wt - self.ar_hi * ht).max(self.ar_lo * ht - wt));
        c
    }
}
