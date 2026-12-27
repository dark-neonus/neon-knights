//! The buildings exactly as they look, for the one who sees them from inside: the player and his shots.
//! Soldiers walk on the coarser graph of `castle.rs`.
use crate::land::castle::{Piece, STEP};
use crate::land::world::{Terrain, WATER};
use std::collections::HashMap;
use std::sync::Arc;

type V = [f32; 3];
const CELL: f32 = 2.0;
const WIDE_CELL: f32 = 16.0;
/// Half width of a man.
const WIDE: f32 = 0.3;
pub const TALL: f32 = 1.75;
/// Steepest land he walks up.
const STEEP: f32 = 1.25;

/// Triangles of one kind of piece with a grid over them, in its own measures.
struct Shape {
    lo: [f32; 2],
    n: [usize; 2],
    /// Triangles of cell c: list[head[c]..head[c + 1]].
    head: Vec<u32>,
    list: Vec<u32>,
    tris: Vec<[V; 3]>,
}

/// One standing piece: its shape, place, turn and size.
#[derive(Clone)]
struct Body {
    shape: u32,
    pos: V,
    turn: [f32; 2],
    scale: V,
    alive: bool,
}

/// Equal pieces share their triangles, so a great city needs no more memory than a village.
#[derive(Default, Clone)]
pub struct Solid {
    n: usize,
    shapes: Arc<Vec<Shape>>,
    bodies: Vec<Body>,
    /// Bodies over each wide cell of the map, like the triangles of a shape.
    head: Arc<Vec<u32>>,
    list: Arc<Vec<u32>>,
}

/// Lists what lies over each cell. `span`: cells of item k as (x0, x1, z0, z1).
fn sort(cells: usize, wide: usize, items: usize, span: impl Fn(usize) -> [usize; 4]) -> (Vec<u32>, Vec<u32>) {
    let mut head = vec![0u32; cells + 2];
    let each = |f: &mut dyn FnMut(usize, usize)| {
        for k in 0..items {
            let [x0, x1, z0, z1] = span(k);
            for j in z0..=z1 {
                for i in x0..=x1 {
                    f(j * wide + i, k);
                }
            }
        }
    };
    each(&mut |c, _| head[c + 2] += 1);
    for c in 2..head.len() {
        head[c] += head[c - 1];
    }
    let mut list = vec![0; *head.last().unwrap() as usize];
    each(&mut |c, k| {
        list[head[c + 1] as usize] = k as u32;
        head[c + 1] += 1;
    });
    (head, list)
}

impl Shape {
    fn new(v: &[V]) -> Self {
        let tris: Vec<[V; 3]> = v.chunks_exact(3).map(|t| [t[0], t[1], t[2]]).collect();
        let ends = |k: usize| v.iter().fold((f32::MAX, f32::MIN), |a, p| (a.0.min(p[k]), a.1.max(p[k])));
        let (x, z) = (ends(0), ends(2));
        let (lo, n) = ([x.0, z.0], [((x.1 - x.0) / CELL) as usize + 1, ((z.1 - z.0) / CELL) as usize + 1]);
        let (head, list) = sort(n[0] * n[1], n[0], tris.len(), |k| {
            let t = &tris[k];
            let c = |a: usize, i: usize, f: fn(f32, f32) -> f32| ((f(f(t[0][a], t[1][a]), t[2][a]) - lo[i]).max(0.0) / CELL) as usize;
            [c(0, 0, f32::min), c(0, 0, f32::max), c(2, 1, f32::min), c(2, 1, f32::max)].map(|q| q).into_iter().enumerate().map(|(i, q)| q.min(n[i / 2] - 1)).collect::<Vec<_>>().try_into().unwrap()
        });
        Self { lo, n, head, list, tris }
    }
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

impl Body {
    /// From its own measures into the world.
    fn out(&self, p: V) -> V {
        let q = [p[0] * self.scale[0], p[1] * self.scale[1], p[2] * self.scale[2]];
        let [sin, cos] = self.turn;
        [self.pos[0] + q[0] * cos + q[2] * sin, self.pos[1] + q[1], self.pos[2] - q[0] * sin + q[2] * cos]
    }
}

impl Solid {
    /// `shapes`: corners of the triangles of each kind of piece. Gates are left out, for they open.
    pub fn build(size: f32, shapes: &HashMap<String, Vec<V>>, pieces: &[Piece], name: impl Fn(&Piece) -> String) -> Self {
        let n = (size / WIDE_CELL).ceil() as usize + 1;
        let mut names: Vec<&String> = shapes.iter().filter(|s| s.1.len() > 2).map(|s| s.0).collect();
        names.sort();
        let all: Vec<Shape> = names.iter().map(|k| Shape::new(&shapes[*k])).collect();
        let bodies: Vec<Body> = pieces.iter().map(|p| {
            let k = names.binary_search(&&name(p)).ok().filter(|_| p.gate == crate::land::castle::NONE);
            let (sin, cos) = p.yaw.to_radians().sin_cos();
            Body { shape: k.unwrap_or(0) as u32, pos: p.pos, turn: [sin, cos], scale: p.scale, alive: k.is_some() }
        }).collect();
        let (head, list) = sort(n * n, n, bodies.len(), |k| {
            let b = &bodies[k];
            let Some(s) = all.get(b.shape as usize).filter(|_| b.alive) else { return [1, 0, 1, 0] };
            let (x1, z1) = (s.lo[0] + s.n[0] as f32 * CELL, s.lo[1] + s.n[1] as f32 * CELL);
            let q = [(s.lo[0], s.lo[1]), (x1, s.lo[1]), (s.lo[0], z1), (x1, z1)].map(|c| b.out([c.0, 0.0, c.1]));
            let c = |a: usize, f: fn(f32, f32) -> f32| ((q.iter().map(|p| p[a]).reduce(f).unwrap() / WIDE_CELL).max(0.0) as usize).min(n - 1);
            [c(0, f32::min), c(0, f32::max), c(2, f32::min), c(2, f32::max)]
        });
        Self { n, shapes: Arc::new(all), bodies, head: Arc::new(head), list: Arc::new(list) }
    }

    /// A piece has fallen: nothing meets its triangles any more.
    pub fn remove(&mut self, k: usize) {
        if let Some(b) = self.bodies.get_mut(k) {
            b.alive = false;
        }
    }

    pub fn is_empty(&self) -> bool {
        self.shapes.is_empty()
    }

    fn each(&self, lo: (f32, f32), hi: (f32, f32), high: (f32, f32), mut f: impl FnMut(&[V; 3])) {
        if self.n == 0 {
            return;
        }
        let c = |v: f32| ((v / WIDE_CELL).max(0.0) as usize).min(self.n - 1);
        let (x0, x1, z0, z1) = (c(lo.0), c(hi.0), c(lo.1), c(hi.1));
        let mid = [(lo.0 + hi.0) / 2.0, 0.0, (lo.1 + hi.1) / 2.0];
        let half = [(hi.0 - lo.0) / 2.0, (hi.1 - lo.1) / 2.0];
        for j in z0..=z1 {
            for i in x0..=x1 {
                let k = j * self.n + i;
                for b in &self.list[self.head[k] as usize..self.head[k + 1] as usize] {
                    // Once only, though it may lie over several cells.
                    if (i > x0 || j > z0) && (z0..=j).any(|q| (x0..=x1).any(|p| (q < j || p < i) && { let o = q * self.n + p; self.list[self.head[o] as usize..self.head[o + 1] as usize].contains(b) })) {
                        continue;
                    }
                    let b = &self.bodies[*b as usize];
                    if !b.alive {
                        continue;
                    }
                    let s = &self.shapes[b.shape as usize];
                    let [sin, cos] = b.turn;
                    let (dx, dz) = (mid[0] - b.pos[0], mid[2] - b.pos[2]);
                    let q = [(dx * cos - dz * sin) / b.scale[0], (dx * sin + dz * cos) / b.scale[2]];
                    let r = [(half[0] * cos.abs() + half[1] * sin.abs()) / b.scale[0], (half[0] * sin.abs() + half[1] * cos.abs()) / b.scale[2]];
                    let (a, e) = ([0, 1].map(|a| (q[a] - r[a] - s.lo[a]) / CELL), [0, 1].map(|a| (q[a] + r[a] - s.lo[a]) / CELL));
                    if e[0] < 0.0 || e[1] < 0.0 || a[0] >= s.n[0] as f32 || a[1] >= s.n[1] as f32 {
                        continue;
                    }
                    // Great towers have a hundred metres of stairs over one place: only those at this height count.
                    let (y0, y1) = ((high.0 - b.pos[1]) / b.scale[1], (high.1 - b.pos[1]) / b.scale[1]);
                    let (u0, u1) = (a[0].max(0.0) as usize, (e[0] as usize).min(s.n[0] - 1));
                    for v in a[1].max(0.0) as usize..=(e[1] as usize).min(s.n[1] - 1) {
                        for u in u0..=u1 {
                            let k = v * s.n[0] + u;
                            for t in &s.list[s.head[k] as usize..s.head[k + 1] as usize] {
                                let t = &s.tris[*t as usize];
                                if t[0][1].min(t[1][1]).min(t[2][1]) <= y1 && t[0][1].max(t[1][1]).max(t[2][1]) >= y0 {
                                    f(&t.map(|p| b.out(p)));
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    /// Highest surface under a man that is not above `top`: land, stairs, boards.
    pub fn floor(&self, land: &Terrain, x: f32, z: f32, top: f32) -> f32 {
        let mut best = land.ground_at(x, z, top);
        const R: f32 = 0.16;
        self.each((x - R, z - R), (x + R, z + R), (best, top), |t| {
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
        self.each((x, z), (x, z), (from, to), |t| {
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
        self.each((a[0].min(b[0]), a[2].min(b[2])), (a[0].max(b[0]), a[2].max(b[2])), (a[1].min(b[1]) - 0.01, a[1].max(b[1]) + 0.01), |t| {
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
        self.each((x - WIDE, z - WIDE), (x + WIDE, z + WIDE), (lo, hi), |t| {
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
            // Doors span several cells, but `shut` knows only the middle one: ask there when he steps into the passage.
            let gate = land.gate_at(q[0], q[2]);
            let door = gate != crate::land::castle::NONE && land.gate_at(p[0], p[2]) != gate && {
                let c = land.cell_middle(land.works.gates[gate as usize].cell as usize);
                shut(&[c.0, q[1], c.1])
            };
            if steep || deep || through || door {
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
