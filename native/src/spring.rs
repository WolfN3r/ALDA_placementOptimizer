//! Spring-embedding force loops: spring_warmup._run_once and corp_placer._run_once, line for line.
//! The start positions come from Python's RNG, so the result equals Python's exactly; only the push
//! of two coincident blocks (spring) draws from the kernel's RNG.
use crate::Rng;
use pyo3::prelude::*;

/// spring_warmup._run_once after its start draws. conn: (i, j, weight) in Python's dict order;
/// tx, ty: n×n thresholds (i < j used); k = (K_ATTRACT, K_REPEL, K_BOUNDARY, K_ORIGIN, DT_INIT,
/// DT_COOL, CONV_THRESH). Returns the centroids (cx, cy).
#[pyfunction]
#[allow(clippy::too_many_arguments)]
pub(crate) fn spring_run(
    bw: Vec<f64>,
    bh: Vec<f64>,
    conn: Vec<(usize, usize, f64)>,
    tx: Vec<f64>,
    ty: Vec<f64>,
    canvas: f64,
    mut cx: Vec<f64>,
    mut cy: Vec<f64>,
    n_iter: usize,
    seed: u64,
    k: (f64, f64, f64, f64, f64, f64, f64),
) -> (Vec<f64>, Vec<f64>) {
    let (k_att, k_rep, k_bnd, k_org, dt_init, dt_cool, conv) = k;
    let n = cx.len();
    let mut rng = Rng::new(seed);
    let (mut qx, mut qy) = (vec![0.0; n], vec![0.0; n]);
    for step in 0..n_iter {
        qx.fill(0.0);
        qy.fill(0.0);
        for &(bi, bj, w) in &conn {
            let (ddx, ddy) = (cx[bj] - cx[bi], cy[bj] - cy[bi]);
            let f = k_att * w;
            qx[bi] += f * ddx;
            qy[bi] += f * ddy;
            qx[bj] -= f * ddx;
            qy[bj] -= f * ddy;
        }
        for bi in 0..n {
            for bj in bi + 1..n {
                let (ddx, ddy) = (cx[bj] - cx[bi], cy[bj] - cy[bi]);
                let viol_x = tx[bi * n + bj] - ddx.abs();
                let viol_y = ty[bi * n + bj] - ddy.abs();
                if viol_x > 0.0 || viol_y > 0.0 {
                    let d = (ddx * ddx + ddy * ddy).sqrt();
                    let (nx, ny) = if d < 1e-6 {
                        let angle = 0.0 + (2.0 * std::f64::consts::PI - 0.0) * rng.urand();
                        (angle.cos(), angle.sin())
                    } else {
                        (ddx / d, ddy / d)
                    };
                    let f = k_rep * viol_x.max(viol_y);
                    qx[bi] -= f * nx;
                    qy[bi] -= f * ny;
                    qx[bj] += f * nx;
                    qy[bj] += f * ny;
                }
            }
        }
        for b in 0..n {
            let (hw, hh) = (bw[b] / 2.0, bh[b] / 2.0);
            if cx[b] - hw < 0.0 {
                qx[b] += k_bnd * (hw - cx[b]);
            } else if cx[b] + hw > canvas {
                qx[b] -= k_bnd * (cx[b] + hw - canvas);
            }
            if cy[b] - hh < 0.0 {
                qy[b] += k_bnd * (hh - cy[b]);
            } else if cy[b] + hh > canvas {
                qy[b] -= k_bnd * (cy[b] + hh - canvas);
            }
        }
        for b in 0..n {
            qx[b] -= k_org * cx[b];
            qy[b] -= k_org * cy[b];
        }
        let dt = dt_init * dt_cool.powf(step as f64);
        let mut max_q: f64 = 0.0;
        for b in 0..n {
            let (mut dx, mut dy) = (dt * qx[b], dt * qy[b]);
            let disp = (dx * dx + dy * dy).sqrt();
            if disp > canvas {
                let scale = canvas / disp;
                dx *= scale;
                dy *= scale;
            }
            cx[b] += dx;
            cy[b] += dy;
            let q_mag = (qx[b] * qx[b] + qy[b] * qy[b]).sqrt();
            if q_mag > max_q {
                max_q = q_mag;
            }
        }
        if step > 100 && max_q < conv {
            break;
        }
    }
    (cx, cy)
}

/// corp_placer._run_once after its start draws; k = (_K_ATTRACT, _K_REPEL, _K_BOUNDARY, _K_ORIGIN,
/// _DAMPING, _DT_INIT, _DT_COOL, _CONV_THRESH). Returns (cx, cy, connectivity cost).
#[pyfunction]
#[allow(clippy::too_many_arguments)]
pub(crate) fn corp_run(
    bw: Vec<f64>,
    bh: Vec<f64>,
    conn: Vec<(usize, usize, f64)>,
    tx: Vec<f64>,
    ty: Vec<f64>,
    canvas: f64,
    mut cx: Vec<f64>,
    mut cy: Vec<f64>,
    n_iter: usize,
    k: (f64, f64, f64, f64, f64, f64, f64, f64),
) -> (Vec<f64>, Vec<f64>, f64) {
    let (k_att, k_rep, k_bnd, k_org, damping, dt_init, dt_cool, conv) = k;
    let n = cx.len();
    let (mut vx, mut vy) = (vec![0.0; n], vec![0.0; n]);
    let (mut fx, mut fy) = (vec![0.0; n], vec![0.0; n]);
    let mut dt = dt_init;
    for step in 0..n_iter {
        fx.fill(0.0);
        fy.fill(0.0);
        for &(bi, bj, w) in &conn {
            let (ddx, ddy) = (cx[bj] - cx[bi], cy[bj] - cy[bi]);
            let f = k_att * w;
            fx[bi] += f * ddx;
            fy[bi] += f * ddy;
            fx[bj] -= f * ddx;
            fy[bj] -= f * ddy;
        }
        for bi in 0..n {
            for bj in bi + 1..n {
                let (ddx, ddy) = (cx[bj] - cx[bi], cy[bj] - cy[bi]);
                let viol_x = tx[bi * n + bj] - ddx.abs();
                let viol_y = ty[bi * n + bj] - ddy.abs();
                if viol_x > 0.0 && viol_y > 0.0 {
                    let sx = if ddx >= 0.0 { 1.0 } else { -1.0 };
                    let sy = if ddy >= 0.0 { 1.0 } else { -1.0 };
                    if viol_x <= viol_y {
                        let f = k_rep * viol_x;
                        fx[bi] -= f * sx;
                        fx[bj] += f * sx;
                    } else {
                        let f = k_rep * viol_y;
                        fy[bi] -= f * sy;
                        fy[bj] += f * sy;
                    }
                }
            }
        }
        for b in 0..n {
            let (hw, hh) = (bw[b] / 2.0, bh[b] / 2.0);
            let (lo_x, hi_x, lo_y, hi_y) = (hw, canvas - hw, hh, canvas - hh);
            if cx[b] < lo_x {
                fx[b] += k_bnd * (lo_x - cx[b]);
            } else if cx[b] > hi_x {
                fx[b] -= k_bnd * (cx[b] - hi_x);
            }
            if cy[b] < lo_y {
                fy[b] += k_bnd * (lo_y - cy[b]);
            } else if cy[b] > hi_y {
                fy[b] -= k_bnd * (cy[b] - hi_y);
            }
        }
        for b in 0..n {
            fx[b] -= k_org * cx[b];
            fy[b] -= k_org * cy[b];
        }
        let mut max_v: f64 = 0.0;
        for b in 0..n {
            vx[b] = (vx[b] + fx[b] * dt) * damping;
            vy[b] = (vy[b] + fy[b] * dt) * damping;
            cx[b] += vx[b] * dt;
            cy[b] += vy[b] * dt;
            if vx[b].abs() > max_v {
                max_v = vx[b].abs();
            }
            if vy[b].abs() > max_v {
                max_v = vy[b].abs();
            }
        }
        dt *= dt_cool;
        if step > 80 && max_v < conv {
            break;
        }
    }
    let mut cost = 0.0;
    for &(bi, bj, w) in &conn {
        let (dx, dy) = (cx[bj] - cx[bi], cy[bj] - cy[bi]);
        cost += w * (dx * dx + dy * dy).sqrt();
    }
    (cx, cy, cost)
}
