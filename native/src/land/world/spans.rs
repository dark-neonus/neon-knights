//! The bridges of the land break span by span.
use super::{Terrain, WATER};
use std::sync::Arc;
use std::sync::atomic::{AtomicI32, Ordering::Relaxed};

/// Length a span aims at, and what a span of stone withstands.
const LONG: f32 = 12.0;
pub const SPAN_HP: i32 = 6000;
/// A fallen span is a gap (0), or where that would part the two sides, a dam of broken stones (-1) men climb down and wade:
/// metres it drops per metre from what still stands, and how deep under water its lowest stones lie.
pub const DAM: i32 = -1;
const SLUMP: f32 = 0.5;
const SHALLOW: f32 = 0.5;

#[derive(Clone, Default)]
pub(crate) struct Spans {
    hp: Vec<Arc<AtomicI32>>, // shared by all copies of the land
    down: u32,
    dam: u32,
}

impl Terrain {
    pub(super) fn raise_spans(&mut self) {
        self.wild.spans = self.wild.bridges.iter().map(|b| Spans { hp: (0..(((b.x.1 - b.x.0) / LONG).round() as usize).clamp(2, 30)).map(|_| Arc::new(AtomicI32::new(SPAN_HP))).collect(), down: 0, dam: 0 }).collect();
    }

    fn span_of(&self, k: usize, x: f32) -> usize {
        let (b, n) = (&self.wild.bridges[k], self.wild.spans[k].hp.len());
        (((x - b.x.0) / (b.x.1 - b.x.0) * n as f32) as usize).min(n - 1)
    }

    pub(super) fn span_down(&self, k: usize, x: f32) -> bool {
        self.wild.spans.get(k).is_some_and(|s| s.down != 0 && s.down & 1 << self.span_of(k, x) != 0)
    }

    pub(super) fn span_dammed(&self, k: usize, x: f32) -> bool {
        self.wild.spans.get(k).is_some_and(|s| s.dam != 0 && s.dam & 1 << self.span_of(k, x) != 0)
    }

    /// Height of the broken stones at x of a dammed span, over land of height `h`.
    pub(super) fn rubble(&self, k: usize, x: f32, h: f32) -> f32 {
        let (b, s) = (&self.wild.bridges[k], &self.wild.spans[k]);
        let n = s.hp.len();
        let (mut i, mut j) = (self.span_of(k, x), self.span_of(k, x));
        while i > 0 && s.down & 1 << (i - 1) != 0 { i -= 1 }
        while j + 1 < n && s.down & 1 << (j + 1) != 0 { j += 1 }
        let edge = |i: usize| b.x.0 + (b.x.1 - b.x.0) * i as f32 / n as f32;
        let from = |e: f32| b.level(e) - SLUMP * (x - e).abs();
        from(edge(i)).max(from(edge(j + 1))).max(WATER - SHALLOW).min(b.level(x)).max(h)
    }

    /// Ends along x and z of one span, and the height of its floor in the middle.
    pub fn span_box(&self, k: usize, i: usize) -> ([f32; 2], [f32; 2], f32) {
        let b = &self.wild.bridges[k];
        let l = (b.x.1 - b.x.0) / self.wild.spans[k].hp.len() as f32;
        let x = [b.x.0 + l * i as f32, b.x.0 + l * (i + 1) as f32];
        (x, [b.z.0, b.z.1], b.level((x[0] + x[1]) / 2.0))
    }

    /// Share left of every span, bridge after bridge. Each bridge begins with the number of its spans.
    pub fn span_state(&self) -> Vec<f32> {
        self.wild.spans.iter().flat_map(|s| std::iter::once(s.hp.len() as f32).chain(s.hp.iter().map(|h| (h.load(Relaxed) as f32 / SPAN_HP as f32).max(0.0)))).collect()
    }

    /// A blast hits bridges: (bridge, span, share left) of every span it harmed. A share of 0 must be followed by `fell_span`.
    pub fn strike_spans(&self, at: &[f32; 3], radius: f32, damage: f32) -> Vec<(usize, usize, f32)> {
        let mut hit = vec![];
        for (k, s) in self.wild.spans.iter().enumerate() {
            for (i, hp) in s.hp.iter().enumerate() {
                let (x, z, y) = self.span_box(k, i);
                let far = (x[0] - at[0]).max(at[0] - x[1]).max(0.0).hypot((z[0] - at[2]).max(at[2] - z[1]).max(0.0));
                if far < radius * 0.5 + 1.0 && (y - 9.0..y + 6.0).contains(&at[1]) && hp.load(Relaxed) > 0 {
                    let left = hp.fetch_sub(damage as i32, Relaxed) - damage as i32;
                    hit.push((k, i, (left as f32 / SPAN_HP as f32).max(0.0)));
                }
            }
        }
        hit
    }

    /// Settles how a span without strength falls: a gap, unless that would part `a` from `b`.
    pub fn fell_span(&self, k: usize, i: usize, a: (f32, f32), b: (f32, f32)) {
        let hp = &self.wild.spans[k].hp[i];
        hp.store(0, Relaxed);
        if !self.joined_after(a, b) {
            hp.store(DAM, Relaxed);
        }
    }

    /// Spans without strength fall. True if the land changed.
    pub fn drop_spans(&mut self) -> bool {
        let mut changed = vec![];
        for (k, s) in self.wild.spans.iter_mut().enumerate() {
            let down = s.hp.iter().enumerate().fold(0, |m, (i, h)| m | ((h.load(Relaxed) <= 0) as u32) << i);
            let dam = s.hp.iter().enumerate().fold(0, |m, (i, h)| m | ((h.load(Relaxed) == DAM) as u32) << i);
            let new = (down ^ s.down) | (dam ^ s.dam);
            changed.extend((0..s.hp.len()).filter(|i| new >> i & 1 != 0).map(|i| (k, i)));
            (s.down, s.dam) = (down, dam);
        }
        for (k, i) in &changed {
            let (x, z, _) = self.span_box(*k, *i);
            self.rebuild_within(x, z);
        }
        !changed.is_empty()
    }

    /// Would the land still join `a` and `b` if the spans without strength fell?
    pub fn joined_after(&self, a: (f32, f32), b: (f32, f32)) -> bool {
        let mut t = self.clone();
        !t.drop_spans() || t.flow_field(b, f32::MAX).ground[t.cell(a.0, a.1)] != 0
    }

    pub fn span_hp(&self) -> Vec<i32> {
        self.wild.spans.iter().flat_map(|s| s.hp.iter().map(|h| h.load(Relaxed))).collect()
    }

    pub fn set_span_hp(&mut self, hp: &[i32]) {
        if hp.len() == self.span_hp().len() {
            for (h, v) in self.wild.spans.iter_mut().flat_map(|s| s.hp.iter_mut()).zip(hp) {
                *h = Arc::new(AtomicI32::new(*v));
            }
            self.drop_spans();
        }
    }
}

#[cfg(test)]
impl Terrain {
    /// Copies of a land share the strength of its towers and bridges; this one gets its own, for another battle.
    pub fn part_from_copies(&mut self) {
        for hp in self.wild.towers.iter_mut().map(|t| &mut t.hp).chain(self.wild.spans.iter_mut().flat_map(|s| &mut s.hp)) {
            *hp = Arc::new(AtomicI32::new(hp.load(Relaxed)));
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::land::world::Map;

    #[test]
    fn a_fallen_span_or_tower_changes_the_same_cells_as_a_whole_rebuild() {
        let mut fallen = 0;
        for id in ["L01", "L02", "L04", "L05", "L06", "L08"] {
            let mut t = Map::of(id, 7, [0, 0]).terrain;
            for k in 0..t.wild.spans.len() {
                t.wild.spans[k].hp[0].store(0, Relaxed);
                t.wild.spans[k].hp.last().unwrap().store(DAM, Relaxed);
                fallen += t.drop_spans() as usize;
            }
            for k in 0..t.wild.towers.len() {
                t.wild.towers[k].hp.store(0, Relaxed);
                fallen += 1;
            }
            let from = std::time::Instant::now();
            t.fell();
            let near = from.elapsed();
            let mut whole = t.clone();
            let from = std::time::Instant::now();
            whole.rebuild_blocked();
            let whole_took = from.elapsed();
            let from = std::time::Instant::now();
            t.joined_after((50.0, 50.0), (t.size - 50.0, t.size - 50.0));
            println!("joined {:?}", from.elapsed());
            println!("{id}: {} cells, towers {near:?}, whole map {whole_took:?}", t.n * t.n);
            assert!(t.blocked == whole.blocked && t.closed == whole.closed && t.paths == whole.paths, "{id}");
        }
        assert!(fallen > 0);
    }
}
