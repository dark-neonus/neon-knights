//! The bridges of the land break span by span.
use super::Terrain;
use std::sync::Arc;
use std::sync::atomic::{AtomicI32, Ordering::Relaxed};

/// Length a span aims at, and what a span of stone withstands.
const LONG: f32 = 12.0;
pub const SPAN_HP: i32 = 6000;

#[derive(Clone, Default)]
pub(crate) struct Spans {
    hp: Vec<Arc<AtomicI32>>, // shared by all copies of the land
    down: u32,
}

impl Terrain {
    pub(super) fn raise_spans(&mut self) {
        self.wild.spans = self.wild.bridges.iter().map(|b| Spans { hp: (0..(((b.x.1 - b.x.0) / LONG).round() as usize).clamp(2, 30)).map(|_| Arc::new(AtomicI32::new(SPAN_HP))).collect(), down: 0 }).collect();
    }

    fn span_of(&self, k: usize, x: f32) -> usize {
        let (b, n) = (&self.wild.bridges[k], self.wild.spans[k].hp.len());
        (((x - b.x.0) / (b.x.1 - b.x.0) * n as f32) as usize).min(n - 1)
    }

    pub(super) fn span_down(&self, k: usize, x: f32) -> bool {
        self.wild.spans.get(k).is_some_and(|s| s.down != 0 && s.down & 1 << self.span_of(k, x) != 0)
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

    /// A blast hits bridges: (bridge, span, share left) of every span it harmed. A share of 0 must be followed by `drop_spans` or `hold_span`.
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

    /// The last way across stays.
    pub fn hold_span(&self, k: usize, i: usize) {
        self.wild.spans[k].hp[i].store(1, Relaxed);
    }

    /// Spans without strength fall. True if the land changed.
    pub fn drop_spans(&mut self) -> bool {
        let mut any = false;
        for s in &mut self.wild.spans {
            let down = s.hp.iter().enumerate().fold(0, |m, (i, h)| m | ((h.load(Relaxed) <= 0) as u32) << i);
            any |= down != s.down;
            s.down = down;
        }
        if any {
            self.rebuild_blocked();
        }
        any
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
