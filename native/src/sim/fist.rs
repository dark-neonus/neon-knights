//! The fist of the great mind: the field army gathers first, then strikes the weakest enemy group near it with all
//! it has; riders come from the side, bowmen stay behind the line.
use super::*;
use super::eyes::{Eyes, off};
use super::mind::{ATTACK, MEET};

/// Men this close together are one body (m).
const BODY: f32 = 90.0;
/// With less than this share of the field army in one body it gathers, unless the enemy is already on it.
const GATHERED: f32 = 0.6;
/// The enemy this close leaves no time to gather (m).
const PRESSED: f32 = 90.0;
/// A group farther than this is left alone, the flag of the plan comes first (m).
const HUNT_REACH: f32 = 350.0;
/// How far riders swing out to the side, and how far behind bowmen aim (m).
const SWING: f32 = 110.0;
const BEHIND: f32 = 28.0;

impl Sim {
    /// Orders every squad of `field` (place, men, kind); `goal` is the flag of the plan.
    pub(super) fn fist(&mut self, m: &mut Match, eyes: &Eyes, field: &[(usize, (f32, f32), f32, u8)], goal: usize) {
        let now = self.tick;
        let total: f32 = field.iter().map(|f| f.2).sum();
        let body = |p: (f32, f32)| field.iter().filter(|f| off(f.1, p) < BODY).map(|f| f.2).sum::<f32>();
        let Some(&(_, anchor, ..)) = field.iter().max_by(|a, b| body(a.1).total_cmp(&body(b.1))) else { return };
        let flag = m.flags[goal].pos;
        // The weakest group that is near: many of ours for each of them, and a short way.
        let worth = |h: &eyes::Horde| (total / h.n.max(1.0)).min(2.5) / (1.0 + off(h.at, anchor) / 200.0);
        let prey = eyes.hordes.iter().filter(|h| h.n >= 4.0 && off(h.at, anchor) < HUNT_REACH).max_by(|a, b| worth(a).total_cmp(&worth(b))).map(|h| h.at);
        let aim = prey.unwrap_or(flag);
        let pressed = eyes.hordes.iter().any(|h| h.n >= 8.0 && off(h.at, anchor) < PRESSED);
        let gather = !pressed && body(anchor) < GATHERED * total;
        let d = off(anchor, aim).max(1.0);
        let v = ((aim.0 - anchor.0) / d, (aim.1 - anchor.1) / d);
        for &(k, at, _, kind) in field {
            let p = if gather {
                anchor
            } else if off(at, anchor) > HUNT_REACH && off(at, aim) > off(anchor, aim) {
                anchor
            } else if matches!(kind, RIDER | MOUNTED) && prey.is_some() && off(at, aim) > SWING {
                let s = if k % 2 == 0 { SWING } else { -SWING };
                (aim.0 + v.1 * s, aim.1 - v.0 * s)
            } else if DEFS[kind as usize].ranged && off(at, aim) > BEHIND * 2.0 {
                (aim.0 - v.0 * BEHIND, aim.1 - v.1 * BEHIND)
            } else {
                aim
            };
            let q = &m.squads[k];
            let old = (q.to as usize).checked_sub(1).map(|w| self.ways[w].to);
            let job = if !gather && p == flag { ATTACK } else { MEET };
            let there = off(at, p) < 25.0;
            if q.job == job && old.is_some_and(|o| off(o, p) < 30.0) && !there {
                continue;
            }
            // At the flag itself its own way leads there.
            let to = if p == flag || there && job == ATTACK { 0 } else { self.way_to(p, 0.0) };
            let q = &mut m.squads[k];
            if q.job == job && q.goal == goal {
                q.to = to;
            } else {
                mind::task(q, now, job, goal, to, 0);
            }
        }
    }
}
