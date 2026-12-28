//! Trees and bushes in the way of arrows: trunks as upright rounds, crowns as ellipsoids, sorted by cells of the ground.
use super::CELL;
use std::collections::HashMap;
use std::hash::{BuildHasherDefault, Hasher};

/// Every shot asks for its cell several times a tick, the usual hash is too slow for that.
#[derive(Default)]
struct Quick(u64);

impl Hasher for Quick {
    fn finish(&self) -> u64 {
        self.0 ^ (self.0 >> 32)
    }
    fn write(&mut self, bytes: &[u8]) {
        bytes.iter().for_each(|b| self.write_i32(*b as i32));
    }
    fn write_i32(&mut self, v: i32) {
        self.0 = (self.0.rotate_left(5) ^ v as u32 as u64).wrapping_mul(0x517c_c1b7_2722_0a95);
    }
}

#[derive(Clone, Copy)]
struct Shape {
    at: [f32; 3],
    /// Radius and half height.
    r: f32,
    h: f32,
    crown: bool,
}

#[derive(Clone, Default)]
pub struct Woods {
    cells: HashMap<(i32, i32), Vec<Shape>, BuildHasherDefault<Quick>>,
}

fn cell(x: f32, z: f32) -> (i32, i32) {
    ((x / CELL).floor() as i32, (z / CELL).floor() as i32)
}

impl Woods {
    pub fn add(&mut self, at: [f32; 3], r: f32, h: f32, crown: bool) {
        // Listed half a cell wider, so that the middle of a short piece of way is enough to find it.
        let (a, b) = (cell(at[0] - r - CELL / 2.0, at[2] - r - CELL / 2.0), cell(at[0] + r + CELL / 2.0, at[2] + r + CELL / 2.0));
        for x in a.0..=b.0 {
            for z in a.1..=b.1 {
                self.cells.entry((x, z)).or_default().push(Shape { at, r, h, crown });
            }
        }
    }

    /// Middle and radius of a crown of a tree (not a low bush) within `near` of the place.
    pub fn crown_near(&self, x: f32, z: f32, near: f32) -> Option<([f32; 3], f32)> {
        let c = cell(x, z);
        self.cells.get(&c)?.iter().find(|s| s.crown && s.h > 1.2 && (s.at[0] - x).hypot(s.at[2] - z) < s.r + near).map(|s| (s.at, s.r))
    }

    /// On the way from `a` to `b`: where the first trunk stands, from 0 to 1, and how many crowns are entered before it.
    pub fn meets(&self, a: [f32; 3], b: [f32; 3]) -> (Option<f32>, u32) {
        let mut leaves = 0;
        if self.cells.is_empty() {
            return (None, leaves);
        }
        let d = [0, 1, 2].map(|k| b[k] - a[k]);
        let n = (d[0].hypot(d[2]) / CELL).ceil().max(1.0) as u32;
        for i in 0..n {
            let from = [0, 1, 2].map(|k| a[k] + d[k] * i as f32 / n as f32);
            let step = d.map(|v| v / n as f32);
            let mut stem: Option<f32> = None;
            for s in self.cells.get(&cell(from[0] + step[0] / 2.0, from[2] + step[2] / 2.0)).into_iter().flatten() {
                // In the measure of the shape: it is the round of radius 1, a trunk without its height.
                let q = [(from[0] - s.at[0]) / s.r, if s.crown { (from[1] - s.at[1]) / s.h } else { 0.0 }, (from[2] - s.at[2]) / s.r];
                let v = [step[0] / s.r, if s.crown { step[1] / s.h } else { 0.0 }, step[2] / s.r];
                let dot = |x: [f32; 3], y: [f32; 3]| x[0] * y[0] + x[1] * y[1] + x[2] * y[2];
                let k = (-dot(q, v) / dot(v, v).max(1e-9)).clamp(0.0, 1.0);
                let near = [0, 1, 2].map(|j| q[j] + v[j] * k);
                if dot(q, q) <= 1.0 || dot(near, near) > 1.0 {
                    continue;
                }
                if s.crown {
                    leaves += 1;
                } else if (from[1] + step[1] * k - s.at[1]).abs() <= s.h {
                    let t = (i as f32 + k) / n as f32;
                    stem = Some(stem.map_or(t, |o| o.min(t)));
                }
            }
            if stem.is_some() {
                return (stem, leaves);
            }
        }
        (None, leaves)
    }

    pub fn free(&self, a: [f32; 3], b: [f32; 3]) -> bool {
        self.meets(a, b) == (None, 0)
    }
}
