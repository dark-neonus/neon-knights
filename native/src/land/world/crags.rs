//! Ridges and gullies on rock nobody walks on. Cells closed to men stay closed, open ones are not touched.
use super::{CELL, Terrain, even};

/// Highest ridge above and deepest gully below the old land, metres.
const RIDGE: f32 = 13.0;
/// Land this low (shores, river banks) keeps its shape.
const SHORE: f32 = 6.0;

impl Terrain {
    pub(super) fn crags(&mut self, seed: u32) {
        let (n, w, c) = (self.n, self.n + 1, self.size / 2.0);
        let (shut, closed) = (self.blocked.clone(), self.closed.clone());
        let free = |i: usize| !shut[i] || self.built[i] || self.wild_blocks(i).is_some();
        // How many vertices away from the next cell where something goes on, up to 3.
        let mut deep = vec![0u8; w * w];
        for k in 0..w * w {
            let (x, z) = (k % w, k / w);
            deep[k] = (1..=3).take_while(|r| {
                x >= *r && z >= *r && x + r <= n && z + r <= n && (z - r..z + r).all(|cz| (x - r..x + r).all(|cx| !free(cz * n + cx)))
            }).count() as u8;
        }
        let old = self.h.clone();
        for k in 0..w * w {
            if deep[k] == 0 || old[k] < SHORE {
                continue;
            }
            let (u, v) = ((k % w) as f32 * CELL - c, (k / w) as f32 * CELL - c);
            let crest = |s: f32, salt: u32| 1.0 - (even(u, v, s, 2, seed ^ salt) * 2.6).abs().min(1.0);
            let (a, b) = (crest(58.0, 41), crest(23.0, 42));
            self.h[k] += deep[k] as f32 / 3.0 * RIDGE * (1.5 * a * a + 0.7 * b * b - 0.8);
        }
        // Where a gentler slope opened a cell, or a class of climbers lost or won one, the old corners come back.
        for _ in 0..16 {
            self.find_blocked();
            let back: Vec<usize> = (0..n * n).filter(|i| self.closed[*i] != closed[*i]).collect();
            if back.is_empty() {
                return;
            }
            for i in back {
                let k = i / n * w + i % n;
                for k in [k, k + 1, k + w, k + w + 1] {
                    self.h[k] = old[k];
                }
            }
        }
        self.h = old;
    }
}

#[cfg(test)]
mod tests {
    use crate::land::world::{CELL, Map};

    /// The ridges change rock only: rebuilding finds the same closed cells, and no open cell's corner moves on a second pass.
    #[test]
    fn crags_keep_the_ways() {
        let mut t = Map::load("L01", 7).terrain;
        let (closed, h) = (t.closed.clone(), t.h.clone());
        t.crags(5);
        t.rebuild_blocked();
        assert!(t.closed == closed);
        let w = t.n + 1;
        for i in (0..t.n * t.n).filter(|i| !t.blocked[*i]) {
            let k = i / t.n * w + i % t.n;
            assert!([k, k + 1, k + w, k + w + 1].iter().all(|k| t.h[*k] == h[*k]), "open cell {i} moved");
        }
    }

    /// The new bridges stand mirrored, span a gap and can be walked over from bank to bank.
    #[test]
    fn new_bridges_are_crossed() {
        for (id, more) in [("L03", 2), ("L04", 4), ("L08", 2)] {
            for seed in [3, 7] {
                let t = Map::load(id, seed).terrain;
                let all = &t.wild.bridges;
                for b in &all[all.len() - more..] {
                    let (x, z) = ((b.x.0 + b.x.1) / 2.0, (b.z.0 + b.z.1) / 2.0);
                    assert!(t.height(x, z) - t.hill(x, z) > 1.5, "{id} {seed}: no gap under {:?}", b.x);
                    let (from, to) = ((b.x.0 - 6.0, z), (b.x.1 + 6.0, z));
                    let flow = t.flow_field(to, f32::MAX).ground;
                    let (mut c, mut steps) = (t.cell(from.0, from.1), 0);
                    while c != t.cell(to.0, to.1) && steps < 80 && (1..=8).contains(&flow[c]) {
                        let (dx, dz) = super::super::NEIGHBOURS[flow[c] as usize - 1];
                        c = (c as i32 + dx + dz * t.n as i32) as usize;
                        steps += 1;
                    }
                    assert!(c == t.cell(to.0, to.1) && (steps as f32) * CELL < (b.x.1 - b.x.0) * 1.4 + 24.0, "{id} {seed}: {:?} {steps} steps", b.x);
                }
            }
        }
    }
}
