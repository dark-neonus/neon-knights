//! The buildings exactly as they look, for the one who sees them from inside: the player and his shots.
//! Soldiers walk on the coarser graph of `castle.rs`.
use crate::land::castle::{Piece, STEP};
use crate::land::world::{Terrain, WATER};
use std::collections::HashMap;

type V = [f32; 3];
const CELL: f32 = 2.0;
/// Half width of a man.
const WIDE: f32 = 0.3;
pub const TALL: f32 = 1.75;
/// Steepest land he walks up.
const STEEP: f32 = 1.25;

#[derive(Default, Clone)]
pub struct Solid {
    n: usize,
    /// Triangles of cell c: list[head[c]..head[c + 1]].
    head: Vec<u32>,
    list: Vec<u32>,
    tris: Vec<[V; 3]>,
    /// First triangle of every piece.
    parts: Vec<u32>,
}

fn sub(a: V, b: V) -> V {
    [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
}

fn cross(a: V, b: V) -> V {
    [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
}

fn dot(a: V, b: V) -> f32 {
    a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
}

/// Height of a triangle over a place.
fn over(t: &[V; 3], x: f32, z: f32) -> Option<f32> {
    let (a, b, c) = (t[0], t[1], t[2]);
    let d = (b[0] - a[0]) * (c[2] - a[2]) - (c[0] - a[0]) * (b[2] - a[2]);
    if d.abs() < 1e-6 {
        return None;
    }
    let u = ((x - a[0]) * (c[2] - a[2]) - (c[0] - a[0]) * (z - a[2])) / d;
    let v = ((b[0] - a[0]) * (z - a[2]) - (x - a[0]) * (b[2] - a[2])) / d;
    (u >= -1e-4 && v >= -1e-4 && u + v <= 1.0002).then(|| a[1] + u * (b[1] - a[1]) + v * (c[1] - a[1]))
}

/// The part of a triangle between two heights, seen from above.
fn slab(t: &[V; 3], lo: f32, hi: f32, out: &mut Vec<[f32; 2]>) {
    let mut a: [V; 8] = [[0.0; 3]; 8];
    let mut n = 3;
    a[..3].copy_from_slice(t);
    for (limit, sign) in [(lo, 1.0f32), (hi, -1.0)] {
        let mut b: [V; 8] = [[0.0; 3]; 8];
        let mut m = 0;
        for i in 0..n {
            let (p, q) = (a[i], a[(i + 1) % n]);
            let (dp, dq) = ((p[1] - limit) * sign, (q[1] - limit) * sign);
            if dp >= 0.0 {
                b[m] = p;
                m += 1;
            }
            if (dp >= 0.0) != (dq >= 0.0) {
                let k = dp / (dp - dq);
                b[m] = [p[0] + (q[0] - p[0]) * k, limit, p[2] + (q[2] - p[2]) * k];
                m += 1;
            }
        }
        (a, n) = (b, m);
    }
    out.clear();
    out.extend(a[..n].iter().map(|p| [p[0], p[2]]));
}

impl Solid {
    /// `shapes`: corners of the triangles of each kind of piece. Gates are left out, for they open.
    pub fn build(size: f32, shapes: &HashMap<String, Vec<V>>, pieces: &[Piece], name: impl Fn(&Piece) -> String) -> Self {
        let n = (size / CELL).ceil() as usize + 1;
        let mut s = Solid { n, ..Default::default() };
        for p in pieces {
            s.parts.push(s.tris.len() as u32);
            let Some(shape) = shapes.get(&name(p)).filter(|_| p.gate == crate::land::castle::NONE) else { continue };
            let (sin, cos) = p.yaw.to_radians().sin_cos();
            s.tris.extend(shape.chunks_exact(3).map(|t| {
                [0, 1, 2].map(|i| {
                    let q = [t[i][0] * p.scale[0], t[i][1] * p.scale[1], t[i][2] * p.scale[2]];
                    [p.pos[0] + q[0] * cos + q[2] * sin, p.pos[1] + q[1], p.pos[2] - q[0] * sin + q[2] * cos]
                })
            }));
        }
        let span = |t: &[V; 3], k: usize| {
            let (a, b) = (t[0][k].min(t[1][k]).min(t[2][k]), t[0][k].max(t[1][k]).max(t[2][k]));
            let c = |v: f32| ((v / CELL).max(0.0) as usize).min(n - 1);
            c(a)..=c(b)
        };
        s.head = vec![0; n * n + 2];
        for t in &s.tris {
            for j in span(t, 2) {
                for i in span(t, 0) {
                    s.head[j * n + i + 2] += 1;
                }
            }
        }
        for c in 2..s.head.len() {
            s.head[c] += s.head[c - 1];
        }
        s.list = vec![0; *s.head.last().unwrap() as usize];
        for (k, t) in s.tris.iter().enumerate() {
            for j in span(t, 2) {
                for i in span(t, 0) {
                    let h = &mut s.head[j * n + i + 1];
                    s.list[*h as usize] = k as u32;
                    *h += 1;
                }
            }
        }
        s
    }

    /// A piece has fallen: nothing meets its triangles any more.
    pub fn remove(&mut self, k: usize) {
        if let Some(a) = self.parts.get(k).copied() {
            let b = self.parts.get(k + 1).map_or(self.tris.len(), |b| *b as usize);
            self.tris[a as usize..b].fill([[0.0, -1e6, 0.0]; 3]);
        }
    }

    pub fn is_empty(&self) -> bool {
        self.tris.is_empty()
    }

    fn each(&self, lo: (f32, f32), hi: (f32, f32), mut f: impl FnMut(&[V; 3])) {
        if self.n == 0 {
            return;
        }
        let c = |v: f32| ((v / CELL).max(0.0) as usize).min(self.n - 1);
        for j in c(lo.1)..=c(hi.1) {
            for i in c(lo.0)..=c(hi.0) {
                let k = j * self.n + i;
                for t in &self.list[self.head[k] as usize..self.head[k + 1] as usize] {
                    f(&self.tris[*t as usize]);
                }
            }
        }
    }

    /// Highest surface under a man that is not above `top`: land, stairs, boards.
    pub fn floor(&self, land: &Terrain, x: f32, z: f32, top: f32) -> f32 {
        let mut best = land.ground_at(x, z, top);
        const R: f32 = 0.16;
        self.each((x - R, z - R), (x + R, z + R), |t| {
            for (dx, dz) in [(0.0, 0.0), (R, 0.0), (-R, 0.0), (0.0, R), (0.0, -R)] {
                if let Some(y) = over(t, x + dx, z + dz).filter(|y| *y <= top) {
                    best = best.max(y);
                }
            }
        });
        best
    }

    /// Lowest surface over a place between two heights.
    pub fn ceiling(&self, x: f32, z: f32, from: f32, to: f32) -> Option<f32> {
        let mut best = f32::MAX;
        self.each((x, z), (x, z), |t| {
            if let Some(y) = over(t, x, z).filter(|y| *y > from && *y < to) {
                best = best.min(y);
            }
        });
        (best < f32::MAX).then_some(best)
    }

    /// Where a short straight line first meets a surface, from 0 to 1.
    pub fn crossing(&self, a: V, b: V) -> Option<f32> {
        let d = sub(b, a);
        let mut best = f32::MAX;
        self.each((a[0].min(b[0]), a[2].min(b[2])), (a[0].max(b[0]), a[2].max(b[2])), |t| {
            let (e, f) = (sub(t[1], t[0]), sub(t[2], t[0]));
            let p = cross(d, f);
            let det = dot(e, p);
            if det.abs() < 1e-9 {
                return;
            }
            let s = sub(a, t[0]);
            let u = dot(s, p) / det;
            let q = cross(s, e);
            let v = dot(d, q) / det;
            let k = dot(f, q) / det;
            if u >= 0.0 && v >= 0.0 && u + v <= 1.0 && (0.0..=1.0).contains(&k) {
                best = best.min(k);
            }
        });
        (best < f32::MAX).then_some(best)
    }

    /// How deep a man's body sticks in something, and the way out.
    fn stuck(&self, x: f32, z: f32, y: f32, tall: f32) -> (f32, [f32; 2]) {
        let mut worst = (0.0f32, [0.0f32; 2]);
        let mut p = Vec::with_capacity(8);
        let (lo, hi) = (y + STEP, y + tall);
        self.each((x - WIDE, z - WIDE), (x + WIDE, z + WIDE), |t| {
            if t[0][1].max(t[1][1]).max(t[2][1]) <= lo || t[0][1].min(t[1][1]).min(t[2][1]) >= hi {
                return;
            }
            slab(t, lo, hi, &mut p);
            let (mut near, mut way, mut left, mut right) = (f32::MAX, [0.0; 2], true, true);
            for i in 0..p.len() {
                let (a, b) = (p[i], p[(i + 1) % p.len()]);
                let (dx, dz) = (b[0] - a[0], b[1] - a[1]);
                let k = (((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz).max(1e-9)).clamp(0.0, 1.0);
                let o = [x - a[0] - dx * k, z - a[1] - dz * k];
                let l = o[0].hypot(o[1]);
                if l < near {
                    (near, way) = (l, o);
                }
                let side = dx * (z - a[1]) - dz * (x - a[0]);
                left &= side > 1e-6;
                right &= side < -1e-6;
            }
            if p.is_empty() || !(left || right) && near >= WIDE {
                return;
            }
            // Within the outline the way out leads over its nearest edge.
            let inside = left || right;
            let deep = if inside { WIDE + near } else { WIDE - near };
            if deep > worst.0 {
                let l = near.max(1e-4) * if inside { -1.0 } else { 1.0 };
                worst = (deep, [way[0] / l, way[1] / l]);
            }
        });
        worst
    }

    /// One short step. Walls push him aside, he never gets through them. `ground`: his feet follow the floor.
    pub fn walk(&self, land: &Terrain, p: &mut V, d: [f32; 2], tall: f32, ground: &mut bool, shut: impl Fn(&V) -> bool) {
        for d in [d, [d[0], 0.0], [0.0, d[1]]] {
            if d == [0.0; 2] {
                continue;
            }
            let mut q = *p;
            q[0] = (q[0] + d[0]).clamp(1.0, land.size - 1.0);
            q[2] = (q[2] + d[1]).clamp(1.0, land.size - 1.0);
            for _ in 0..6 {
                let y = if *ground { self.floor(land, q[0], q[2], p[1] + STEP).max(p[1]) } else { p[1] };
                let (deep, way) = self.stuck(q[0], q[2], y, tall);
                if deep <= 0.0 {
                    break;
                }
                let k = (deep + 0.002).min(0.35);
                (q[0], q[2]) = (q[0] + way[0] * k, q[2] + way[1] * k);
            }
            land.trunks_push(&mut q);
            let f = self.floor(land, q[0], q[2], p[1] + STEP);
            let mut still = *ground;
            if *ground {
                still = p[1] - f < 0.7;
                q[1] = if still { f } else { p[1] };
            }
            let step = (q[0] - p[0]).hypot(q[2] - p[2]);
            let (was, now) = (land.ground_at(p[0], p[2], p[1] + STEP), land.ground_at(q[0], q[2], p[1] + STEP));
            let steep = now > p[1] + 0.3 || now > p[1] + 0.02 && now - was > STEEP * step;
            let deep = f < WATER - 1.2 && f < was;
            let y = p[1] + 1.0;
            let through = self.crossing([p[0], y, p[2]], [q[0], y, q[2]]).is_some() || self.crossing([q[0], y, q[2]], [q[0], q[1] + 1.0, q[2]]).is_some();
            if steep || deep || through || shut(&q) {
                continue;
            }
            let now = self.stuck(q[0], q[2], q[1], tall).0;
            if now > 0.06 && now >= self.stuck(p[0], p[2], p[1], tall).0 {
                continue;
            }
            *ground = still;
            *p = q;
            return;
        }
    }
}
