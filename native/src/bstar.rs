//! B*-tree pack + moves, mirroring bstar_topology.py: the shared-axis symmetry island (inner
//! ASF-B*-tree over representatives, mirrors derived), the typed contour pack of the outer tree,
//! the canvas-bound check and orient(). Pack + cost give exactly Python's numbers
//! (tests/test_native_bstar.py); the moves use the kernel's RNG. Trees come in and out as the
//! rows of BStarTopology._serialize_tree, with block indices (-1 = the island node).
use crate::cost::Cost;
use crate::sa::{self, Anneal};
use crate::{rnd6, Rng};
use pyo3::prelude::*;

const GRID: f64 = 0.005; // spacing.GRID
const GRID_TOL: f64 = 1e-6; // spacing._GRID_TOL
const TOL: f64 = 1e-9; // warmup_units._TOL
const HIERARCHY_MOVE_WEIGHT: f64 = 0.2; // bstar_topology._HIERARCHY_MOVE_WEIGHT

/// (x_l, x_r, y_bot, y_top, spacing-key index)
type Seg = (f64, f64, f64, f64, usize);
/// (block per node (-1 = island), variant, left, right, parent, root); -1 = none
type TreeArgs = (Vec<i64>, Vec<usize>, Vec<i64>, Vec<i64>, Vec<i64>, i64);

#[derive(Clone)]
pub(crate) struct Tree {
    blk: Vec<i64>,
    var: Vec<usize>,
    l: Vec<i64>,
    r: Vec<i64>,
    p: Vec<i64>,
    root: i64,
}

impl Tree {
    fn from_args(a: TreeArgs) -> Self {
        Tree { blk: a.0, var: a.1, l: a.2, r: a.3, p: a.4, root: a.5 }
    }
    fn args(self) -> TreeArgs {
        (self.blk, self.var, self.l, self.r, self.p, self.root)
    }
    fn copy_from(&mut self, o: &Tree) {
        self.blk.clone_from(&o.blk);
        self.var.clone_from(&o.var);
        self.l.clone_from(&o.l);
        self.r.clone_from(&o.r);
        self.p.clone_from(&o.p);
        self.root = o.root;
    }
    fn len(&self) -> usize {
        self.blk.len()
    }
}

pub(crate) struct Work {
    var_of: Vec<usize>, // get_variant_map()
    seen: Vec<bool>,
    x: Vec<f64>,
    y: Vec<f64>,
    xr: Vec<f64>, // _packed(): rounded, oriented
    yr: Vec<f64>,
    w: Vec<f64>,
    h: Vec<f64>,
    contour: Vec<Seg>,
    geom: Vec<(f64, f64, f64, f64)>, // per node (x, y, w, h)
    stack: Vec<usize>,
    // the packed island, local to its own lower-left corner
    lx: Vec<f64>,
    ly: Vec<f64>,
    members: Vec<usize>,
    segs: Vec<Seg>,
    dts: Vec<usize>,
    iw: f64,
    ih: f64,
    pool: Vec<usize>,
    pool2: Vec<usize>,
    mark: Vec<bool>,
}

#[pyclass(frozen)]
pub(crate) struct BsProblem {
    nb: usize,
    maxv: usize,
    nv: Vec<usize>,
    vw: Vec<f64>,
    vh: Vec<f64>,
    key: Vec<usize>,
    nk: usize,
    gx: Vec<f64>, // nk × nk gap_table
    gy: Vec<f64>,
    wpe: Vec<bool>,
    partner: Vec<i64>, // -1 none, itself for a self-symmetric block
    self_sym: Vec<bool>,
    left_of_pair: Vec<bool>,
    has_pairs: bool,
    bound: [f64; 2],
    anchors: [i64; 2],
    rail_y: Vec<f64>,
    cost: Cost,
}

impl BsProblem {
    fn dims(&self, b: usize, v: usize) -> (f64, f64) {
        (self.vw[b * self.maxv + v], self.vh[b * self.maxv + v])
    }

    /// _contour_query: lowest y for keys `dts` over [x_l, x_r] against every contour segment.
    fn query(&self, contour: &[Seg], x_l: f64, x_r: f64, dts: &[usize]) -> f64 {
        let mut max_h: f64 = 0.0;
        for &(cl, cr, _, top, ck) in contour {
            let x_gap = 0f64.max((x_l - cr).max(cl - x_r));
            for &dn in dts {
                let i = ck * self.nk + dn;
                let (sx, sy) = (self.gx[i], self.gy[i]);
                if x_gap < sx - 1e-9 {
                    max_h = max_h.max(top + sy);
                }
                if x_gap > 1e-9 && self.wpe[i] {
                    let req = sx.max(sy);
                    if x_gap < req {
                        // Python's `x ** 2` calls libm pow; black_box keeps LLVM from turning it into x * x
                        let two = std::hint::black_box(2.0);
                        max_h = max_h.max(top + (req.powf(two) - x_gap.powf(two)).sqrt() + 1e-6);
                    }
                }
            }
        }
        rnd6(((max_h / GRID) - GRID_TOL).ceil() * GRID) // snap_up_to_grid
    }

    /// _spacing_multi(...).x_spacing
    fn x_multi(&self, a: &[usize], b: &[usize]) -> f64 {
        let mut x: f64 = 0.0;
        for &ka in a {
            for &kb in b {
                x = x.max(self.gx[ka * self.nk + kb]);
            }
        }
        x
    }

    /// get_variant_map() into wk.var_of
    fn variant_map(&self, outer: &Tree, inner: &Tree, wk: &mut Work) {
        wk.seen.fill(false);
        for i in 0..inner.len() {
            let b = inner.blk[i] as usize;
            wk.var_of[b] = inner.var[i];
            wk.seen[b] = true;
            let q = self.partner[b];
            if q >= 0 && q as usize != b && !wk.seen[q as usize] {
                wk.var_of[q as usize] = inner.var[i];
                wk.seen[q as usize] = true;
            }
        }
        for i in 0..outer.len() {
            if outer.blk[i] >= 0 {
                wk.var_of[outer.blk[i] as usize] = outer.var[i];
            }
        }
    }

    /// _pack_island into wk.lx/ly/members/segs/dts/iw/ih
    fn pack_island(&self, inner: &Tree, wk: &mut Work) {
        wk.members.clear();
        wk.segs.clear();
        wk.dts.clear();
        wk.iw = 0.0;
        wk.ih = 0.0;
        if inner.root < 0 {
            return;
        }
        wk.contour.clear();
        let root = inner.root as usize;
        let rb = inner.blk[root] as usize;
        let (rw, rh) = self.dims(rb, wk.var_of[rb]);
        wk.geom[root] = (0.0, 0.0, rw, rh);
        wk.contour.push((0.0, rw, 0.0, rh, self.key[rb]));
        wk.stack.clear();
        if inner.r[root] >= 0 {
            wk.stack.push(inner.r[root] as usize);
        }
        if inner.l[root] >= 0 {
            wk.stack.push(inner.l[root] as usize);
        }
        while let Some(node) = wk.stack.pop() {
            let par = inner.p[node] as usize;
            let (px, py, pw, _) = wk.geom[par];
            let pk = self.key[inner.blk[par] as usize];
            let b = inner.blk[node] as usize;
            let (cw, ch) = self.dims(b, wk.var_of[b]);
            let ck = self.key[b];
            let (cx, cy);
            if inner.l[par] == node as i64 {
                cx = px + pw + self.gx[pk * self.nk + ck];
                cy = self.query(&wk.contour, cx, cx + cw, &[ck]).max(py);
            } else {
                cx = px;
                cy = self.query(&wk.contour, cx, cx + cw, &[ck]);
            }
            wk.geom[node] = (cx, cy, cw, ch);
            wk.contour.push((cx, cx + cw, cy, cy + ch, ck));
            if inner.r[node] >= 0 {
                wk.stack.push(inner.r[node] as usize);
            }
            if inner.l[node] >= 0 {
                wk.stack.push(inner.l[node] as usize);
            }
        }
        // axis geometry
        let (mut axis_x, mut gap_x): (f64, f64) = (0.0, 0.0);
        for i in 0..inner.len() {
            let b = inner.blk[i] as usize;
            let w = self.dims(b, wk.var_of[b]).0;
            axis_x = axis_x.max(wk.geom[i].0 + w);
            if !self.self_sym[b] {
                gap_x = gap_x.max(self.gx[self.key[b] * self.nk + self.key[b]]);
            }
        }
        let axis_mid = axis_x + gap_x / 2.0;
        for i in 0..inner.len() {
            let b = inner.blk[i] as usize;
            let (x, y) = (wk.geom[i].0, wk.geom[i].1);
            let w = self.dims(b, wk.var_of[b]).0;
            if self.self_sym[b] {
                wk.lx[b] = axis_mid - w / 2.0;
                wk.ly[b] = y;
                wk.members.push(b);
                continue;
            }
            let q = self.partner[b] as usize;
            let (left, right) = if self.left_of_pair[b] { (b, q) } else { (q, b) };
            wk.lx[right] = x + axis_x + gap_x;
            wk.ly[right] = y;
            wk.lx[left] = axis_x - (x + w);
            wk.ly[left] = y;
            wk.members.push(right);
            wk.members.push(left);
        }
        let min_x = wk.members.iter().map(|&m| wk.lx[m]).fold(f64::INFINITY, f64::min);
        for k in 0..wk.members.len() {
            let m = wk.members[k];
            let nx = wk.lx[m] - min_x;
            let (w, h) = self.dims(m, wk.var_of[m]);
            wk.lx[m] = nx;
            wk.segs.push((nx, nx + w, wk.ly[m], wk.ly[m] + h, self.key[m]));
            if !wk.dts.contains(&self.key[m]) {
                wk.dts.push(self.key[m]);
            }
            wk.iw = wk.iw.max(nx + w);
            wk.ih = wk.ih.max(wk.ly[m] + h);
        }
    }

    /// _packed(): rounded positions (wk.xr, yr), sizes (wk.w, h), oriented; returns feasible.
    fn pack(&self, outer: &Tree, inner: &Tree, wk: &mut Work) -> bool {
        self.variant_map(outer, inner, wk);
        self.pack_island(inner, wk);
        wk.contour.clear();
        let mut kb = [0usize; 1];
        let root = outer.root as usize;
        // place the root at (0, 0)
        let (rw, rh) = if outer.blk[root] < 0 {
            (wk.iw, wk.ih)
        } else {
            let b = outer.blk[root] as usize;
            self.dims(b, wk.var_of[b])
        };
        self.place(outer, root, 0.0, 0.0, rw, rh, wk);
        wk.geom[root] = (0.0, 0.0, rw, rh);
        wk.stack.clear();
        if outer.r[root] >= 0 {
            wk.stack.push(outer.r[root] as usize);
        }
        if outer.l[root] >= 0 {
            wk.stack.push(outer.l[root] as usize);
        }
        while let Some(node) = wk.stack.pop() {
            let par = outer.p[node] as usize;
            let (px, py, pw, _) = wk.geom[par];
            let b = outer.blk[node];
            let (cw, ch) = if b < 0 { (wk.iw, wk.ih) } else { self.dims(b as usize, wk.var_of[b as usize]) };
            if b >= 0 {
                kb[0] = self.key[b as usize];
            }
            let c_dts: &[usize] = if b < 0 { &wk.dts } else { &kb };
            let (cx, cy);
            if outer.l[par] == node as i64 {
                let pb = outer.blk[par];
                let pk = [if pb >= 0 { self.key[pb as usize] } else { 0 }];
                let p_dts: &[usize] = if pb < 0 { &wk.dts } else { &pk };
                cx = px + pw + self.x_multi(p_dts, c_dts);
                cy = self.query(&wk.contour, cx, cx + cw, c_dts).max(py);
            } else {
                cx = px;
                cy = self.query(&wk.contour, cx, cx + cw, c_dts);
            }
            self.place(outer, node, cx, cy, cw, ch, wk);
            wk.geom[node] = (cx, cy, cw, ch);
            if outer.r[node] >= 0 {
                wk.stack.push(outer.r[node] as usize);
            }
            if outer.l[node] >= 0 {
                wk.stack.push(outer.l[node] as usize);
            }
        }
        for b in 0..self.nb {
            wk.xr[b] = rnd6(wk.x[b]);
            wk.yr[b] = rnd6(wk.y[b]);
            let (w, h) = self.dims(b, wk.var_of[b]);
            wk.w[b] = w;
            wk.h[b] = h;
        }
        let feasible = (0..self.nb)
            .all(|b| wk.xr[b] + wk.w[b] <= self.bound[0] + 1e-6 && wk.yr[b] + wk.h[b] <= self.bound[1] + 1e-6);
        // warmup_units.orient
        for axis in 0..2 {
            if self.anchors[axis] < 0 {
                continue;
            }
            let a = self.anchors[axis] as usize;
            let (c, d) = if axis == 0 { (&mut wk.xr, &wk.w) } else { (&mut wk.yr, &wk.h) };
            let ext = (0..self.nb).map(|b| c[b] + d[b]).fold(f64::NEG_INFINITY, f64::max);
            if 2.0 * c[a] + d[a] <= ext + TOL {
                continue;
            }
            for b in 0..self.nb {
                c[b] = rnd6(ext - c[b] - d[b]);
            }
        }
        feasible
    }

    /// _place: a block, or every island member with its own segment
    #[allow(clippy::too_many_arguments)]
    fn place(&self, outer: &Tree, node: usize, cx: f64, cy: f64, w: f64, h: f64, wk: &mut Work) {
        let b = outer.blk[node];
        if b < 0 {
            for k in 0..wk.members.len() {
                let m = wk.members[k];
                wk.x[m] = cx + wk.lx[m];
                wk.y[m] = cy + wk.ly[m];
            }
            for k in 0..wk.segs.len() {
                let (sl, sr, sb, st, sk) = wk.segs[k];
                wk.contour.push((cx + sl, cx + sr, cy + sb, cy + st, sk));
            }
        } else {
            let b = b as usize;
            wk.x[b] = cx;
            wk.y[b] = cy;
            wk.contour.push((cx, cx + w, cy, cy + h, self.key[b]));
        }
    }

    fn cost_of(&self, wk: &Work) -> f64 {
        let rb = &self.cost.rail_blk;
        self.cost.eval(&wk.xr, &wk.yr, &wk.w, &wk.h, |k| self.rail_y[k * self.maxv + wk.var_of[rb[k]]])
    }

    fn new_work(&self, n_nodes: usize) -> Work {
        let nb = self.nb;
        Work {
            var_of: vec![0; nb],
            seen: vec![false; nb],
            x: vec![0.0; nb],
            y: vec![0.0; nb],
            xr: vec![0.0; nb],
            yr: vec![0.0; nb],
            w: vec![0.0; nb],
            h: vec![0.0; nb],
            contour: Vec::with_capacity(2 * nb),
            geom: vec![(0.0, 0.0, 0.0, 0.0); n_nodes.max(nb)],
            stack: Vec::with_capacity(nb),
            lx: vec![0.0; nb],
            ly: vec![0.0; nb],
            members: Vec::with_capacity(nb),
            segs: Vec::with_capacity(nb),
            dts: Vec::new(),
            iw: 0.0,
            ih: 0.0,
            pool: Vec::with_capacity(nb),
            pool2: Vec::with_capacity(nb),
            mark: vec![false; n_nodes.max(nb)],
        }
    }

    // ------------------------------------------------------------ moves (bstar_topology._op_*)

    fn swap_content(&self, t: &mut Tree, a: usize, b: usize) {
        let (ba, va, bb, vb) = (t.blk[a], t.var[a], t.blk[b], t.var[b]);
        t.blk[a] = bb;
        t.var[a] = vb.min(self.nv[bb as usize].max(1) - 1);
        t.blk[b] = ba;
        t.var[b] = va.min(self.nv[ba as usize].max(1) - 1);
    }

    fn op_variant(&self, outer: &mut Tree, inner: &mut Tree, rng: &mut Rng, wk: &mut Work) -> bool {
        wk.pool.clear();
        wk.pool.extend((0..outer.len()).filter(|&i| outer.blk[i] >= 0));
        let n_out = wk.pool.len();
        let total = n_out + inner.len();
        if total == 0 {
            return false;
        }
        let k = rng.irand(total);
        let t = if k < n_out { &mut *outer } else { &mut *inner };
        let i = if k < n_out { wk.pool[k] } else { k - n_out };
        let nv = self.nv[t.blk[i] as usize];
        if nv <= 1 {
            return false;
        }
        let mut nw = rng.irand(nv - 1);
        if nw >= t.var[i] {
            nw += 1;
        }
        t.var[i] = nw;
        true
    }

    /// Two distinct entries of wk.pool.
    fn sample2(pool: &[usize], rng: &mut Rng) -> (usize, usize) {
        let i = rng.irand(pool.len());
        let mut j = rng.irand(pool.len() - 1);
        if j >= i {
            j += 1;
        }
        (pool[i], pool[j])
    }

    fn op_swap_outer(&self, outer: &mut Tree, rng: &mut Rng, wk: &mut Work) -> bool {
        wk.pool.clear();
        wk.pool.extend((0..outer.len()).filter(|&i| outer.blk[i] >= 0));
        if wk.pool.len() < 2 {
            return false;
        }
        let (a, b) = Self::sample2(&wk.pool, rng);
        self.swap_content(outer, a, b);
        true
    }

    fn op_swap_inner(&self, inner: &mut Tree, rng: &mut Rng, wk: &mut Work) -> bool {
        wk.pool.clear();
        wk.pool2.clear();
        for i in 0..inner.len() {
            if self.self_sym[inner.blk[i] as usize] {
                wk.pool.push(i);
            } else {
                wk.pool2.push(i);
            }
        }
        let (ss, reg) = (wk.pool.len() >= 2, wk.pool2.len() >= 2);
        let use_ss = match (ss, reg) {
            (false, false) => return false,
            (true, false) => true,
            (false, true) => false,
            (true, true) => rng.irand(2) == 0,
        };
        let (a, b) = Self::sample2(if use_ss { &wk.pool } else { &wk.pool2 }, rng);
        self.swap_content(inner, a, b);
        true
    }

    fn op_move_outer(&self, outer: &mut Tree, rng: &mut Rng, wk: &mut Work) -> bool {
        wk.pool.clear();
        wk.pool.extend((0..outer.len()).filter(|&i| outer.p[i] >= 0));
        if wk.pool.is_empty() {
            return false;
        }
        let wt = |i: usize| if outer.blk[i] < 0 { HIERARCHY_MOVE_WEIGHT } else { 1.0 };
        let total: f64 = wk.pool.iter().map(|&i| wt(i)).sum();
        let r = rng.urand() * total;
        let mut cum = 0.0;
        let mut n = wk.pool[wk.pool.len() - 1];
        for &i in &wk.pool {
            cum += wt(i);
            if r < cum {
                n = i;
                break;
            }
        }
        self.move_node(outer, n, false, rng, wk)
    }

    fn op_move_inner(&self, inner: &mut Tree, rng: &mut Rng, wk: &mut Work) -> bool {
        wk.pool.clear();
        wk.pool.extend((0..inner.len()).filter(|&i| inner.p[i] >= 0 && !self.self_sym[inner.blk[i] as usize]));
        if wk.pool.is_empty() {
            return false;
        }
        let n = wk.pool[rng.irand(wk.pool.len())];
        self.move_node(inner, n, true, rng, wk)
    }

    fn op_change_rep(&self, inner: &mut Tree, rng: &mut Rng, wk: &mut Work) -> bool {
        wk.pool.clear();
        wk.pool.extend((0..inner.len()).filter(|&i| {
            let b = inner.blk[i] as usize;
            self.partner[b] >= 0 && !self.self_sym[b]
        }));
        if wk.pool.is_empty() {
            return false;
        }
        let i = wk.pool[rng.irand(wk.pool.len())];
        inner.blk[i] = self.partner[inner.blk[i] as usize];
        true
    }

    /// _move_node: detach node n, re-insert by push-down at a random other node of the tree.
    /// false = aborted (the caller restores the state). forbid: the inner tree's rule that no node
    /// goes between two self-symmetric spine members.
    fn move_node(&self, t: &mut Tree, n: usize, forbid: bool, rng: &mut Rng, wk: &mut Work) -> bool {
        let par = t.p[n] as usize;
        let n_is_left = t.l[par] == n as i64;
        let (nl, nr) = (t.l[n], t.r[n]);
        let slot = if nl < 0 && nr < 0 {
            -1
        } else if nr < 0 {
            t.p[nl as usize] = par as i64;
            nl
        } else if nl < 0 {
            t.p[nr as usize] = par as i64;
            nr
        } else {
            t.p[nl as usize] = par as i64;
            nl
        };
        if n_is_left {
            t.l[par] = slot;
        } else {
            t.r[par] = slot;
        }
        if nl >= 0 && nr >= 0 {
            // re-attach n's right subtree at a free slot outside it
            wk.mark[..t.len()].fill(false);
            wk.stack.clear();
            wk.stack.push(nr as usize);
            while let Some(k) = wk.stack.pop() {
                wk.mark[k] = true;
                for c in [t.l[k], t.r[k]] {
                    if c >= 0 {
                        wk.stack.push(c as usize);
                    }
                }
            }
            wk.pool2.clear();
            wk.pool2.extend((0..t.len()).filter(|&k| k != n && !wk.mark[k] && (t.l[k] < 0 || t.r[k] < 0)));
            if wk.pool2.is_empty() {
                return false;
            }
            let ins = wk.pool2[rng.irand(wk.pool2.len())];
            if t.l[ins] < 0 {
                t.l[ins] = nr;
            } else {
                t.r[ins] = nr;
            }
            t.p[nr as usize] = ins as i64;
        }
        t.l[n] = -1;
        t.r[n] = -1;
        t.p[n] = -1;
        if t.len() < 2 {
            return false;
        }
        let mut target = rng.irand(t.len() - 1);
        if target >= n {
            target += 1;
        }
        let mut go_left = rng.urand() < 0.5;
        if forbid && t.r[target] >= 0 && self.self_sym[t.blk[t.r[target] as usize] as usize] {
            go_left = true;
        }
        let old = if go_left { t.l[target] } else { t.r[target] };
        if go_left {
            t.l[target] = n as i64;
            t.l[n] = old;
        } else {
            t.r[target] = n as i64;
            t.r[n] = old;
        }
        t.p[n] = target as i64;
        if old >= 0 {
            t.p[old as usize] = n as i64;
        }
        true
    }

    /// perturb() without the undo: one operator chosen by the temperature-dependent weights.
    fn perturb(&self, st: &mut (Tree, Tree), rng: &mut Rng, t: f64, wk: &mut Work) -> bool {
        let (outer, inner) = st;
        let t = t.max(0.0).min(1.0);
        let c = 1.0 - t;
        let mut w = [0.15 + 0.05 * c, 0.30 - 0.07 * c, 0.30 - 0.07 * c, 0.0, 0.0, 0.0];
        let mut n_ops = 3;
        if inner.root >= 0 {
            w[3] = 0.10 + 0.05 * c;
            w[4] = 0.10 + 0.05 * c;
            n_ops = 5;
        }
        if self.has_pairs {
            w[n_ops] = 0.05;
            n_ops += 1;
        }
        let total: f64 = w[..n_ops].iter().sum();
        let r = rng.urand() * total;
        let mut op = n_ops - 1;
        let mut cum = 0.0;
        for (k, wk_) in w[..n_ops].iter().enumerate() {
            cum += wk_;
            if r <= cum {
                op = k;
                break;
            }
        }
        // index 3/4 are the inner ops only with an island; otherwise slot 3 is change-rep
        let op = if inner.root < 0 && op == 3 { 5 } else { op };
        match op {
            0 => self.op_variant(outer, inner, rng, wk),
            1 => self.op_swap_outer(outer, rng, wk),
            2 => self.op_move_outer(outer, rng, wk),
            3 => self.op_swap_inner(inner, rng, wk),
            4 => self.op_move_inner(inner, rng, wk),
            _ => self.op_change_rep(inner, rng, wk),
        }
    }
}

impl Anneal for BsProblem {
    type State = (Tree, Tree);
    type Work = Work;

    fn work(&self) -> Work {
        self.new_work(self.nb)
    }

    fn copy(dst: &mut Self::State, src: &Self::State) {
        dst.0.copy_from(&src.0);
        dst.1.copy_from(&src.1);
    }

    fn eval(&self, st: &Self::State, wk: &mut Work) -> f64 {
        self.pack(&st.0, &st.1, wk);
        self.cost_of(wk)
    }

    /// perturb(): a move whose layout leaves the canvas bound is refused.
    fn step(&self, st: &mut Self::State, wk: &mut Work, rng: &mut Rng, t: f64) -> Option<f64> {
        if st.0.len() == 0 || !self.perturb(st, rng, t, wk) || !self.pack(&st.0, &st.1, wk) {
            return None;
        }
        Some(self.cost_of(wk))
    }
}

#[pymethods]
impl BsProblem {
    /// Per block × variant dims, spacing-key index per block, nk × nk gap table (x, y, wpe),
    /// symmetry lookups, then the cost terms as native._cost_args builds them.
    #[new]
    #[allow(clippy::too_many_arguments)]
    fn new(
        maxv: usize,
        nv: Vec<usize>,
        vw: Vec<f64>,
        vh: Vec<f64>,
        key: Vec<usize>,
        gx: Vec<f64>,
        gy: Vec<f64>,
        wpe: Vec<bool>,
        partner: Vec<i64>,
        self_sym: Vec<bool>,
        left_of_pair: Vec<bool>,
        has_pairs: bool,
        bound: (f64, f64),
        anchors: (i64, i64),
        net_ptr: Vec<usize>,
        net_blk: Vec<usize>,
        rail_blk: Vec<usize>,
        rail_vdd: Vec<bool>,
        rail_y: Vec<f64>,
        weights: (f64, f64, f64, f64, f64, f64),
    ) -> Self {
        let nk = (gx.len() as f64).sqrt().round() as usize;
        BsProblem {
            nb: nv.len(),
            maxv,
            nv,
            vw,
            vh,
            key,
            nk,
            gx,
            gy,
            wpe,
            partner,
            self_sym,
            left_of_pair,
            has_pairs,
            bound: [bound.0, bound.1],
            anchors: [anchors.0, anchors.1],
            rail_y,
            cost: Cost::new(&net_ptr, &net_blk, rail_blk, rail_vdd, weights),
        }
    }

    /// One pack + cost: (cost, feasible, xs, ys) per block index.
    fn pack_cost(&self, outer: TreeArgs, inner: TreeArgs) -> (f64, bool, Vec<f64>, Vec<f64>) {
        let st = (Tree::from_args(outer), Tree::from_args(inner));
        let mut wk = self.new_work(st.0.len().max(st.1.len()));
        let feasible = self.pack(&st.0, &st.1, &mut wk);
        (self.cost_of(&wk), feasible, wk.xr, wk.yr)
    }

    /// k random moves at normalised temperature t, every feasible one kept (for the tree tests).
    fn walk(&self, outer: TreeArgs, inner: TreeArgs, k: usize, seed: u64, t: f64) -> (TreeArgs, TreeArgs) {
        let mut st = (Tree::from_args(outer), Tree::from_args(inner));
        let mut save = st.clone();
        let mut wk = self.work();
        let mut rng = Rng::new(seed);
        for _ in 0..k {
            Self::copy(&mut save, &st);
            if self.step(&mut st, &mut wk, &mut rng, t).is_none() {
                Self::copy(&mut st, &save);
            }
        }
        (st.0.args(), st.1.args())
    }

    /// Whole SA run. Returns (best cost, iterations, best outer tree, best inner tree,
    /// acceptance rate per epoch, termination reason).
    #[allow(clippy::too_many_arguments, clippy::type_complexity)]
    fn sa_run(
        &self,
        outer: TreeArgs,
        inner: TreeArgs,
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
    ) -> (f64, usize, TreeArgs, TreeArgs, Vec<f64>, &'static str) {
        let cfg = sa::cfg(
            initial_temp, final_temp, timeout_sec, max_iter, epoch, stagnation_limit, max_reheats, alphas, accept, reheat,
        );
        let mut st = (Tree::from_args(outer), Tree::from_args(inner));
        let (best, it, hist, reason) = sa::sa(self, &cfg, &mut st, seed);
        (best, it, st.0.args(), st.1.args(), hist, reason)
    }
}
