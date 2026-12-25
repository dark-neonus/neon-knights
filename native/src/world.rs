//! Terrain height map and navigation: seeded generation, blocked cells and flow fields.
use std::cmp::Reverse;
use std::collections::BinaryHeap;

pub const CELL: f32 = 4.0;
pub const WATER: f32 = 0.0;

fn hash(x: i32, z: i32, seed: u32) -> f32 {
    let mut h = (x as u32).wrapping_mul(0x9E37_79B1) ^ (z as u32).wrapping_mul(0x85EB_CA77) ^ seed.wrapping_mul(0xC2B2_AE3D);
    h = (h ^ (h >> 15)).wrapping_mul(0x2C1B_3C6D);
    h = (h ^ (h >> 12)).wrapping_mul(0x297A_2D39);
    ((h ^ (h >> 15)) as f32) / (u32::MAX as f32)
}

fn noise(x: f32, z: f32, seed: u32) -> f32 {
    let (xf, zf) = (x.floor(), z.floor());
    let (ix, iz) = (xf as i32, zf as i32);
    let s = |t: f32| t * t * t * (t * (t * 6.0 - 15.0) + 10.0);
    let (u, v) = (s(x - xf), s(z - zf));
    let a = hash(ix, iz, seed) * (1.0 - u) + hash(ix + 1, iz, seed) * u;
    let b = hash(ix, iz + 1, seed) * (1.0 - u) + hash(ix + 1, iz + 1, seed) * u;
    (a * (1.0 - v) + b * v) * 2.0 - 1.0
}

pub fn fbm(x: f32, z: f32, octaves: u32, seed: u32) -> f32 {
    let (mut sum, mut amp, mut f) = (0.0, 0.5, 1.0);
    for o in 0..octaves {
        sum += amp * noise(x * f, z * f, seed.wrapping_add(o * 101));
        amp *= 0.5;
        f *= 2.03;
    }
    sum
}

#[derive(Clone)]
pub struct Terrain {
    pub size: f32,
    pub n: usize, // cells per side; heights are (n + 1)^2
    pub h: Vec<f32>,
    pub blocked: Vec<bool>,
    /// Round obstacles (x, z, radius) by cell, see `add_trunk`.
    pub trunks: Vec<Vec<[f32; 3]>>,
}

/// A battlefield with its key places.
pub struct Map {
    pub terrain: Terrain,
    pub bases: [(f32, f32); 2],
    pub flags: Vec<(f32, f32)>,
}

impl Map {
    pub fn load(id: &str, seed: u32) -> Self {
        let size = match id {
            "L02" => 600.0,
            "L03" => 1024.0,
            "L04" => 2048.0,
            _ => 512.0,
        };
        let at = |x: f32, z: f32| (x * size, z * size);
        let (bases, flags) = ([at(0.18, 0.5), at(0.82, 0.5)], vec![at(0.5, 0.5), at(0.5, 0.24), at(0.5, 0.76)]);
        let mut terrain = Terrain::generate(size, seed);
        for (p, r) in bases.iter().map(|b| (b, 30.0)).chain(flags.iter().map(|f| (f, 16.0))) {
            terrain.flatten(*p, r);
        }
        terrain.rebuild_blocked();
        Map { terrain, bases, flags }
    }
}

impl Terrain {
    /// Rolling hills, border mountains and one river crossing the map with fords.
    pub fn generate(size: f32, seed: u32) -> Self {
        let n = (size / CELL) as usize;
        let mut h = vec![0.0; (n + 1) * (n + 1)];
        for iz in 0..=n {
            for ix in 0..=n {
                let (x, z) = (ix as f32 * CELL, iz as f32 * CELL);
                let mut y = 9.0 + 34.0 * fbm(x / 420.0, z / 420.0, 5, seed);
                y = if y < 3.0 { 3.0 + (y - 3.0) * 0.1 } else { y };
                let edge = x.min(z).min(size - x).min(size - z) / (size * 0.12);
                if edge < 1.0 {
                    let r = 1.0 - edge;
                    y += r * r * (90.0 + 60.0 * fbm(x / 120.0, z / 120.0, 4, seed ^ 7));
                }
                let rx = size * 0.3 + 90.0 * fbm(z / 500.0, 3.7, 3, seed ^ 99);
                let d = (x - rx).abs();
                if d < 45.0 {
                    let ford = (z / size * 5.0 * std::f32::consts::PI).sin().abs() < 0.22;
                    let bed = if ford { -0.5 } else { -4.0 };
                    let t = ((d - 14.0) / 31.0).clamp(0.0, 1.0);
                    let t = t * t * (3.0 - 2.0 * t);
                    y = bed * (1.0 - t) + y * t;
                }
                h[iz * (n + 1) + ix] = y;
            }
        }
        let mut t = Terrain { size, n, h, blocked: vec![], trunks: vec![vec![]; n * n] };
        t.rebuild_blocked();
        t
    }

    /// Levels a disc and blends it into the land around it.
    pub fn flatten(&mut self, p: (f32, f32), r: f32) {
        let level = self.height(p.0, p.1).max(4.0);
        let w = self.n + 1;
        for i in 0..self.h.len() {
            let d = (((i % w) as f32 * CELL - p.0).hypot((i / w) as f32 * CELL - p.1) - r) / r;
            let t = d.clamp(0.0, 1.0);
            let t = t * t * (3.0 - 2.0 * t);
            self.h[i] = level * (1.0 - t) + self.h[i] * t;
        }
    }

    pub fn add_trunk(&mut self, x: f32, z: f32, r: f32) {
        let c = self.cell(x, z);
        self.trunks[c].push([x, z, r]);
    }

    pub fn rebuild_blocked(&mut self) {
        let w = self.n + 1;
        self.blocked = (0..self.n * self.n)
            .map(|i| {
                let k = (i / self.n) * w + i % self.n;
                let c = [self.h[k], self.h[k + 1], self.h[k + w], self.h[k + w + 1]];
                let lo = c.iter().cloned().fold(f32::MAX, f32::min);
                let hi = c.iter().cloned().fold(f32::MIN, f32::max);
                (hi - lo) / CELL > 1.1 || lo < WATER - 1.2
            })
            .collect();
    }

    pub fn height(&self, x: f32, z: f32) -> f32 {
        let m = self.n as f32 - 0.001;
        let (fx, fz) = ((x / CELL).clamp(0.0, m), (z / CELL).clamp(0.0, m));
        let (ix, iz) = (fx as usize, fz as usize);
        let (u, v) = (fx - ix as f32, fz - iz as f32);
        let w = self.n + 1;
        let k = iz * w + ix;
        let a = self.h[k] * (1.0 - u) + self.h[k + 1] * u;
        let b = self.h[k + w] * (1.0 - u) + self.h[k + w + 1] * u;
        a * (1.0 - v) + b * v
    }

    pub fn cell(&self, x: f32, z: f32) -> usize {
        let c = |v: f32| ((v / CELL).max(0.0) as usize).min(self.n - 1);
        c(z) * self.n + c(x)
    }

    pub fn is_blocked(&self, x: f32, z: f32) -> bool {
        x < 1.0 || z < 1.0 || x > self.size - 1.0 || z > self.size - 1.0 || self.blocked[self.cell(x, z)]
    }

    /// Direction towards `goal` for every cell (0 = none, 1..=8 = neighbour index + 1).
    pub fn flow_field(&self, goal: (f32, f32)) -> Vec<u8> {
        let n = self.n as i32;
        let mut dist = vec![u32::MAX; self.n * self.n];
        let mut dir = vec![0u8; self.n * self.n];
        let g = self.cell(goal.0, goal.1);
        let mut heap = BinaryHeap::new();
        dist[g] = 0;
        heap.push(Reverse((0u32, g as u32)));
        while let Some(Reverse((d, c))) = heap.pop() {
            let c = c as usize;
            if d > dist[c] {
                continue;
            }
            let (cx, cz) = (c as i32 % n, c as i32 / n);
            for (k, (dx, dz)) in NEIGHBOURS.iter().enumerate() {
                let (x, z) = (cx + dx, cz + dz);
                if x < 0 || z < 0 || x >= n || z >= n {
                    continue;
                }
                let o = (z * n + x) as usize;
                if self.blocked[o] {
                    continue;
                }
                // Never cut a blocked corner.
                if dx * dz != 0 && (self.blocked[(cz * n + x) as usize] || self.blocked[(z * n + cx) as usize]) {
                    continue;
                }
                let w = self.n + 1;
                let climb = (self.h[z as usize * w + x as usize] - self.h[cz as usize * w + cx as usize]).abs();
                let nd = d + if dx * dz != 0 { 14 } else { 10 } + (climb * 6.0) as u32;
                if nd < dist[o] {
                    dist[o] = nd;
                    dir[o] = NEIGHBOURS.iter().position(|v| *v == (-dx, -dz)).unwrap() as u8 + 1;
                    heap.push(Reverse((nd, o as u32)));
                }
                let _ = k;
            }
        }
        dir
    }
}

pub const NEIGHBOURS: [(i32, i32); 8] = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)];
