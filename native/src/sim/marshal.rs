//! The marshal: habits of a good field commander laid over the plans of `mind.rs`. Two bodies of equal men wear each other
//! down by the square of their numbers (Lanchester), so he never lets his men go into a fight in small change: fresh men
//! come up in waves, nobody walks into a crowd he cannot match, and whoever is free helps in the nearest fight that is not won yet.
use super::*;
use super::eyes::{Eyes, off};
use super::mind::{ATTACK, FREE, GRAB, GUARD, MEET, RESERVE, STAND, task};

#[derive(Clone, Copy, Debug)]
pub struct Habits {
    /// Fresh men come when so many are together, or after so many seconds.
    pub wave: u32,
    pub hold: f32,
    /// Below this share of own men to enemies there nobody goes into a fight; he waits for others. 0: does not count.
    pub odds: f32,
    /// Metres from which free men come to help in a fight, and up to which superiority.
    pub help: f32,
    pub enough: f32,
    /// Below this share those already in a fight draw back on their friends.
    pub back: f32,
    /// How much a flag's distance from the own base counts, against its distance from the men.
    pub near: f32,
    /// Share of the field army in the main body beyond what the plan says, 0 to 1.
    pub mass: f32,
    /// Share of the men who may be out as small parties for flags nobody guards.
    pub grab: f32,
}

impl Habits {
    pub const NONE: Self = Self { wave: 0, hold: 0.0, odds: 0.0, help: 0.0, enough: 1.5, back: 0.0, near: 0.0, mass: 0.0, grab: 0.0 };
}

/// Men this near a place count for the fight there (m).
const ROUND: f32 = 60.0;
/// Enemies this near are a fight already (m).
const TOUCH: f32 = 42.0;
/// Enemies this near are the next fight (m).
const AHEAD: f32 = 130.0;
/// A party of so many men takes a flag that nobody guards, from so far (m).
const PARTY: f32 = 7.0;
const REACH: f32 = 700.0;
/// Friends are looked for this far (m).
const FRIENDS: f32 = 280.0;

impl Sim {
    /// After the plan has given its tasks: `bands` are place and men of every squad.
    pub(super) fn drill(&mut self, m: &mut Match, team: usize, eyes: &Eyes, bands: &[((f32, f32), f32)], h: Habits) {
        if m.schemes[team].kind >= STAND || matches!(m.mode, 4 | 5) || eyes.hordes.is_empty() {
            return;
        }
        let now = self.tick;
        let own: Vec<(f32, f32)> = self.units.iter().filter(|u| u.alive && u.team as usize == team && soldier(u)).map(|u| (u.pos[0], u.pos[2])).collect();
        let ours = |p: (f32, f32), r: f32| own.iter().filter(|q| off(**q, p) < r).count() as f32;
        let foes = |p: (f32, f32), r: f32| eyes.near(p, r) as f32;
        // Every place where enemies are known, with the men of both sides about it.
        let fights: Vec<((f32, f32), f32, f32)> = eyes.places().map(|p| (p, ours(p, ROUND), foes(p, ROUND))).collect();
        let mut coming = vec![0.0f32; fights.len()];
        let squads: Vec<usize> = (0..m.squads.len()).filter(|k| m.squads[*k].team as usize == team && bands[*k].1 > 0.0).collect();
        // Flags that nobody guards, and who is on his way there already.
        let men: f32 = squads.iter().map(|k| bands[*k].1).sum();
        let mut sent: Vec<f32> = (0..m.flags.len()).map(|f| squads.iter().filter(|k| m.squads[**k].job == GRAB && m.squads[**k].goal == f).map(|k| bands[*k].1).sum()).collect();
        let bare: Vec<Option<f32>> = m.flags.iter().map(|f| (f.owner != team as i8 && self.castle_of(f.pos).is_none()).then(|| foes(f.pos, 80.0))).collect();
        let empty = |m: &Match, sent: &[f32], at: (f32, f32), n: f32| (0..m.flags.len()).filter(|f| bare[*f].is_some_and(|b| b * 1.3 < n) && sent[*f] < PARTY)
            .map(|f| (off(m.flags[f].pos, at), f)).filter(|f| f.0 < REACH).min_by(|a, b| a.0.total_cmp(&b.0)).map(|f| f.1);
        if h.grab > 0.0 {
            // The smallest squads that are not in a fight go, the nearest flag first.
            let mut small: Vec<usize> = squads.iter().copied().filter(|k| matches!(m.squads[*k].job, ATTACK | RESERVE | FREE | MEET) && bands[*k].1 >= 4.0 && fights.iter().all(|f| off(f.0, bands[*k].0) > AHEAD * 0.7)).collect();
            small.sort_by(|a, b| bands[*a].1.total_cmp(&bands[*b].1));
            for k in small {
                let (at, n) = bands[k];
                if sent.iter().sum::<f32>() + n > men * h.grab {
                    break;
                }
                // Who is almost at the flag of the plan stays with it.
                if m.squads[k].job == ATTACK && off(at, m.flags[m.squads[k].goal].pos) < 140.0 {
                    continue;
                }
                if let Some(f) = empty(m, &sent, at, n) {
                    sent[f] += n;
                    task(&mut m.squads[k], now, GRAB, f, 0, 0);
                }
            }
        }
        for &k in &squads {
            let (at, n) = bands[k];
            let q = &m.squads[k];
            if !matches!(q.job, ATTACK | MEET | GUARD | RESERVE | FREE | GRAB) {
                continue;
            }
            let goal = q.goal;
            let Some((next, d)) = (0..fights.len()).map(|i| (i, off(fights[i].0, at))).min_by(|a, b| a.1.total_cmp(&b.1)) else { continue };
            let (place, _, them) = fights[next];
            let here = ours(at, ROUND).max(n);
            let touch = d < TOUCH;
            let short = |odds: f32| odds > 0.0 && them >= 5.0 && here.max(fights[next].1) + coming[next] < odds * them;
            // Who is taking a flag, or on his way to an empty one, is not called away.
            let busy = q.job == GRAB || q.job == ATTACK && m.flags[goal].owner != team as i8 && off(at, m.flags[goal].pos) < 90.0;
            let guards = q.job == GUARD && off(at, m.flags[goal].pos) < ROUND;
            if touch && short(h.back) || !touch && !guards && d < AHEAD && short(h.odds) {
                // Go where they are not.
                if let Some(f) = empty(m, &sent, at, n).filter(|_| !touch && h.grab > 0.0) {
                    sent[f] += n;
                    task(&mut m.squads[k], now, GRAB, f, 0, 0);
                    continue;
                }
                // To the largest body of friends about, away from this enemy.
                let friend = squads.iter().filter(|j| **j != k).map(|j| bands[*j].0).filter(|p| off(*p, at) < FRIENDS && off(*p, place) > d.max(TOUCH))
                    .map(|p| (ours(p, ROUND) / (1.0 + off(p, at) / 120.0), p)).filter(|f| f.0 > 0.6 * here).max_by(|a, b| a.0.total_cmp(&b.0)).map(|f| f.1);
                let to = friend.filter(|p| off(*p, at) > 25.0).unwrap_or(if touch { continue } else { at });
                let way = self.way_to(((to.0 / 24.0).round() * 24.0, (to.1 / 24.0).round() * 24.0), 0.0);
                if way != 0 {
                    task(&mut m.squads[k], now, RESERVE, goal, way, 0);
                }
                continue;
            }
            if touch || busy || h.help <= 0.0 || guards && (h.grab > 0.0 || foes(m.flags[goal].pos, 90.0) > 0.0) {
                continue;
            }
            // The nearest fight that can use him: friends are in it, and it is not won yet.
            let call = (0..fights.len()).filter(|i| { let f = fights[*i]; f.1 >= 3.0 && f.2 >= 3.0 && f.1 + coming[*i] < h.enough * f.2 && f.1 + coming[*i] + n > h.odds * f.2 })
                .map(|i| (off(fights[i].0, at), i)).filter(|c| c.0 < h.help).min_by(|a, b| a.0.total_cmp(&b.0));
            if let Some((_, i)) = call {
                coming[i] += n;
                let p = fights[i].0;
                let way = self.way_to(((p.0 / 24.0).round() * 24.0, (p.1 / 24.0).round() * 24.0), 0.0);
                if way != 0 {
                    task(&mut m.squads[k], now, MEET, goal, way, 0);
                }
            }
        }
    }

    /// Who of the queue comes now: all that are due, or with a marshal only a whole wave.
    pub(super) fn due(&self, m: &mut Match) -> Vec<(u32, u8, u8, u32)> {
        let n = m.queue.partition_point(|q| q.0 <= self.tick);
        if n == 0 {
            return vec![];
        }
        let all: Vec<_> = m.queue.drain(..n).collect();
        let go = [0u8, 1].map(|t| {
            let Some(h) = self.marshal[t as usize] else { return true };
            let mine = all.iter().filter(|q| q.1 == t);
            let oldest = mine.clone().map(|q| q.0).min().unwrap_or(self.tick);
            mine.count() as u32 >= h.wave.min(m.pool[t as usize].max(1) as u32) || (self.tick - oldest) as f32 * DT >= h.hold
        });
        let (now, later): (Vec<_>, Vec<_>) = all.into_iter().partition(|q| go[q.1 as usize]);
        later.into_iter().rev().for_each(|q| m.queue.push_front(q));
        now
    }
}
