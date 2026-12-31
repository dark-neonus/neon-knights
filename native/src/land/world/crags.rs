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
