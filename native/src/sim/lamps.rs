//! Who gives light by night: the kinds with glowing parts, the same in all peoples, and men on fire.
use super::*;

/// Kinds with glowing parts (U06, U07, U08, U09, U10, U13, U14, U13 on his horse); giants light themselves.
const GLOWS: [u8; 8] = [5, 6, RIDER, 8, 9, 12, FLYER, MOUNTED];

impl Sim {
    /// The `most` lights nearest to `at` within `reach`, between the last two ticks by `f`: place and whose it is (team, or 2 for a burning man).
    pub fn glowers(&self, at: [f32; 3], reach: f32, most: usize, f: f32) -> Vec<[f32; 4]> {
        let far = |p: &[f32; 4]| (p[0] - at[0]).powi(2) + (p[2] - at[2]).powi(2);
        let mut all: Vec<[f32; 4]> = self.units.iter().enumerate().filter_map(|(i, u)| {
            let burns = u.burn > 0.0 && (u.alive || u.burn > 2.0);
            if u.kind == u8::MAX || !(burns || u.alive && i as u32 != self.player.id && GLOWS.contains(&u.kind)) { return None; }
            let l = |k: usize| u.prev[k] + (u.pos[k] - u.prev[k]) * f;
            let p = [l(0), l(1), l(2), if burns { 2.0 } else { u.team as f32 }];
            (far(&p) < reach * reach).then_some(p)
        }).collect();
        all.sort_by(|a, b| far(a).total_cmp(&far(b)));
        all.truncate(most);
        all
    }
}
