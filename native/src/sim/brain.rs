//! The great mind above a commander's hands (`mind.rs`): every two seconds it sees, guesses, compares plans by a rough forecast,
//! checks them against what really happens and learns which of them work in this battle. It knows only what `eyes.rs` tells.
use super::*;
use super::mind::{FEINT, GRAB, HOLD, MASS, PINCER, RAID, STAND, FETCH, FREE, Scheme, TO_CASTLE, LONG};
use super::eyes::{Eyes, off};

/// Cells of the coarse map along one side.
const N: usize = 16;
/// Ticks between two thoughts.
const EVERY: u32 = 60;
/// What an enemy out of sight still counts after a thought.
const FADE: f32 = 0.93;
/// Kinds: foot, pikes, riders, beasts, bows. How well the row fights the column.
const POWER: [[f32; 5]; 5] = [
    [1.0, 1.3, 0.9, 0.8, 1.2],
    [0.8, 1.0, 1.8, 1.6, 0.8],
    [1.3, 0.55, 1.0, 0.9, 1.8],
    [1.5, 0.6, 1.2, 1.0, 1.3],
    [1.3, 1.1, 0.8, 0.9, 1.0],
];
/// A plan stands at least this long (s), and another must be this much better to replace it.
const PATIENT: (u32, f32) = (30, 1.4);
/// Losses that make a plan worth judging: at least so many, and this share of the men.
const JUDGE: (u32, f32) = (12, 0.08);
/// Share of the army that may go off in small parties.
const PARTIES: f32 = 0.18;
/// Order texts beyond the plans, see battle.gd.
const FALL_BACK: u32 = 13;
const PUSH: u32 = 14;
const BANDS: u32 = 15;

pub(super) fn class(kind: u8) -> usize {
    match kind {
        PIKEMAN => 1,
        RIDER | MOUNTED => 2,
        BEAST => 3,
        k if DEFS[k as usize].ranged => 4,
        _ => 0,
    }
}

fn weigh(kind: u8) -> f32 {
    match kind {
        BEAST => 8.0,
        HERO => 6.0,
        RIDER | MOUNTED => 1.6,
        PEASANT | WOMAN => 0.3,
        _ => 1.0,
    }
}

#[derive(Clone, Default, Serialize, Deserialize)]
#[serde(default)]
pub struct Brain {
    next: u32,
    /// The coarse map: own strength, enemy strength as far as known, by kind.
    own: Vec<[f32; 5]>,
    foe: Vec<[f32; 5]>,
    /// Learned in this battle: how much each plan and each side of attack is trusted; own dead and enemy dead by (own kind, their kind).
    weight: [f32; 8],
    flank: [f32; 3],
    lost: [[f32; 5]; 5],
    won: [[f32; 5]; 5],
    /// Deaths of own and enemy side when the plan was last judged, and when that was.
    mark: [u32; 2],
    marked: u32,
    /// The side of the flag that gets more men: 1 left, 2 right, 0 none.
    pub(super) lean: u8,
    /// The plan goes well: the reserve goes in.
    pub(super) push: bool,
    /// Flags and places (from 100) that are left alone until a tick.
    shun: Vec<(usize, u32)>,
}

impl Brain {
    fn cell(size: f32, x: f32, z: f32) -> usize {
        let at = |v: f32| ((v / size * N as f32) as usize).min(N - 1);
        at(z) * N + at(x)
    }

    fn centre(size: f32, c: usize) -> (f32, f32) {
        (((c % N) as f32 + 0.5) * size / N as f32, ((c / N) as f32 + 0.5) * size / N as f32)
    }

    /// Strength by kind within `r` of a place.
    fn around(size: f32, map: &[[f32; 5]], p: (f32, f32), r: f32) -> [f32; 5] {
        let mut v = [0.0; 5];
        for (c, a) in map.iter().enumerate() {
            if off(Self::centre(size, c), p) < r {
                (0..5).for_each(|k| v[k] += a[k]);
            }
        }
        v
    }

    /// How well a kind does against another, by the book and by what this battle has shown.
    fn versus(&self, a: usize, b: usize) -> f32 {
        POWER[a][b] * ((self.won[a][b] + 10.0) / (self.lost[a][b] + 10.0)).clamp(0.6, 1.6)
    }

    fn matchup(&self, mine: &[f32; 5], theirs: &[f32; 5]) -> f32 {
        let (m, t): (f32, f32) = (mine.iter().sum(), theirs.iter().sum());
        if m <= 0.0 || t <= 0.0 {
            return 1.0;
        }
        (0..5).map(|a| (0..5).map(|b| mine[a] / m * theirs[b] / t * self.versus(a, b)).sum::<f32>()).sum()
    }

    /// Would men of this kind only die there? Riders on pikes, for one.
    pub(super) fn bad(&self, size: f32, kind: u8, p: (f32, f32)) -> bool {
        if self.foe.is_empty() {
            return false;
        }
        let there = Self::around(size, &self.foe, p, 80.0);
        let mut one = [0.0; 5];
        one[class(kind)] = 1.0;
        there.iter().sum::<f32>() >= 6.0 && self.matchup(&one, &there) < 0.8
    }
}

/// A plan that is weighed.
#[derive(Clone, Copy)]
struct Idea {
    kind: u8,
    goal: usize,
    other: usize,
    lean: u8,
    score: f32,
}

impl Sim {
    /// Looks, learns and judges. True: the plan has gone badly and must change now.
    fn study(&mut self, b: &mut Brain, team: usize, eyes: &Eyes, men: u32) -> bool {
        let (size, now) = (self.terrain.size, self.tick);
        if b.own.is_empty() {
            (b.own, b.foe) = (vec![[0.0; 5]; N * N], vec![[0.0; 5]; N * N]);
            (b.weight, b.flank) = ([1.0; 8], [1.0; 3]);
            (b.mark, b.marked) = ([self.kills[1 - team], self.kills[team]], now);
        }
        let fresh: std::collections::HashSet<usize> = eyes.fresh(now).collect();
        let side = (size / eyes::PLOT).ceil() as usize;
        let mut seen = vec![[0.0f32; 5]; N * N];
        b.own.iter_mut().for_each(|c| *c = [0.0; 5]);
        let mut dead = vec![];
        for u in self.units.iter().filter(|u| soldier(u)) {
            let c = Brain::cell(size, u.pos[0], u.pos[2]);
            if !u.alive {
                if u.died + EVERY > now && u.died > 0 {
                    dead.push((u.team as usize == team, class(u.kind), c));
                }
            } else if u.team as usize == team {
                b.own[c][class(u.kind)] += weigh(u.kind);
            } else if fresh.contains(&self.plot(u.pos[0], u.pos[2])) {
                seen[c][class(u.kind)] += weigh(u.kind);
            }
        }
        for (c, s) in seen.into_iter().enumerate() {
            let p = Brain::centre(size, c);
            let looked = eyes.looked.get((p.1 / eyes::PLOT) as usize * side + (p.0 / eyes::PLOT) as usize).is_some_and(|t| t + 30 > now);
            if s.iter().sum::<f32>() > 0.0 {
                b.foe[c] = s;
            } else if looked {
                b.foe[c] = [0.0; 5];
            } else {
                b.foe[c].iter_mut().for_each(|v| *v *= FADE);
            }
        }
        // Who fell to whom: the most numerous kind of the other side around.
        let most = |v: [f32; 5]| (0..5).max_by(|a, c| v[*a].total_cmp(&v[*c])).filter(|k| v[*k] > 0.0);
        for (mine, kind, c) in dead {
            let p = Brain::centre(size, c);
            match most(Brain::around(size, if mine { &b.foe } else { &b.own }, p, 60.0)) {
                Some(k) if mine => b.lost[kind][k] += 1.0,
                Some(k) => b.won[k][kind] += 1.0,
                None => {}
            }
        }
        b.lost.iter_mut().chain(b.won.iter_mut()).for_each(|r| r.iter_mut().for_each(|v| *v *= 0.99));
        b.weight.iter_mut().chain(b.flank.iter_mut()).for_each(|w| *w += (1.0 - *w) * 0.02);
        b.shun.retain(|s| s.1 > now);
        // The judgement.
        let lost = self.kills[1 - team] - b.mark[0].min(self.kills[1 - team]);
        let won = self.kills[team] - b.mark[1].min(self.kills[team]);
        let enough = JUDGE.0.max((men as f32 * JUDGE.1) as u32);
        if now < b.marked + 15 * 30 || lost.max(won) < enough {
            return false;
        }
        (b.mark, b.marked) = ([self.kills[1 - team], self.kills[team]], now);
        b.push = 2 * won > 3 * lost;
        2 * lost > 3 * won + 10
    }

    /// Flags and plans, weighed by a rough forecast.
    fn ideas(&mut self, b: &Brain, m: &Match, team: usize, mid: (f32, f32), ready: bool) -> Vec<Idea> {
        let (size, flags, wits) = (self.terrain.size, m.flags.len(), self.wits(team));
        let mine = Brain::around(size, &b.own, mid, size * 2.0);
        let all = Brain::around(size, &b.foe, mid, size * 2.0);
        let force: f32 = mine.iter().sum::<f32>().max(1.0);
        let whim = [0.9, 0.6, 0.4, 0.25, 0.15][wits - 1];
        let ahead = m.mode < 2 && m.score[team] > m.score[1 - team] + 0.12 * m.limit;
        let ours = |k: usize| m.flags[k].owner == team as i8;
        let held = (0..flags).filter(|k| ours(*k)).count();
        let ground = |k: usize| {
            let p = m.flags[k].pos;
            let high = self.terrain.height(p.0, p.1) - self.terrain.height(mid.0, mid.1) > 4.0;
            1.0 + if self.castle_of(p).is_some() { 1.5 } else if high { 0.2 } else { 0.0 }
        };
        let theirs: Vec<usize> = (0..flags).filter(|k| !ours(*k)).collect();
        let mut near: Vec<(f32, usize, [f32; 5])> = theirs.iter().map(|&k| {
            let p = m.flags[k].pos;
            let d = off(p, mid);
            // Who stands there, and who can be there before us.
            let mut there = Brain::around(size, &b.foe, p, 110.0);
            let help = Brain::around(size, &b.foe, p, (d * 0.8).clamp(110.0, 350.0));
            (0..5).for_each(|c| there[c] += (help[c] - there[c]) * 0.4);
            // And who stands in the way.
            let road = Brain::around(size, &b.foe, ((p.0 + mid.0) / 2.0, (p.1 + mid.1) / 2.0), (d / 3.0).min(120.0));
            (0..5).for_each(|c| there[c] += road[c] * 0.5);
            let castle = self.castle_of(p).is_some();
            let value = if castle { if ready { 4.0 } else { 0.05 } } else { 1.0 + if m.flags[k].owner >= 0 { 0.4 } else { 0.2 } + if m.mode == 2 { there.iter().sum::<f32>().min(force) / force * 2.0 } else { 0.0 } };
            (value / (1.0 + d / 250.0), k, there)
        }).collect();
        near.sort_by(|a, c| c.0.total_cmp(&a.0));
        let win = |r: f32| r * r / (1.0 + r * r);
        let riders = mine[2] / force;
        let mut ideas = vec![];
        for i in 0..near.len().min(3) {
            let (value, goal, there) = near[i];
            let foes: f32 = there.iter().sum();
            let odds = |share: f32, against: f32| win(force * share * b.matchup(&mine, &there) / (foes * against * ground(goal) + 4.0));
            let other = near.iter().map(|n| n.1).find(|k| *k != goal && self.castle_of(m.flags[*k].pos).is_none()).unwrap_or(goal);
            // The weaker flank of the goal.
            let g = m.flags[goal].pos;
            let d = off(mid, g).max(1.0);
            let v = ((g.0 - mid.0) / d, (g.1 - mid.1) / d);
            let wing = |s: f32| Brain::around(size, &b.foe, (g.0 + v.1 * 90.0 * s, g.1 - v.0 * 90.0 * s), 90.0).iter().sum::<f32>();
            let (l, r) = (wing(1.0) / b.flank[1], wing(-1.0) / b.flank[2]);
            let lean = if l + 6.0 < r { 1 } else if r + 6.0 < l { 2 } else { 0 };
            let mut add = |kind: u8, worth: f32| ideas.push(Idea { kind, goal, other, lean, score: value * worth * b.weight[kind as usize] });
            add(MASS, odds(1.0, 1.0));
            if force >= 40.0 {
                add(PINCER, odds(1.0, 0.9) * if foes > 20.0 { 1.08 } else { 0.95 });
            }
            if other != goal && foes > 15.0 {
                add(FEINT, odds(0.75, 0.75));
            }
            if riders > 0.06 && flags > 2 {
                let prey = there[4] / foes.max(1.0);
                add(RAID, odds(1.0, 1.0) * (0.9 + 0.5 * prey));
            }
        }
        if held > 0 && !matches!(m.mode, 2 | 4 | 5) {
            let goal = (0..flags).filter(|k| ours(*k)).max_by(|a, c| {
                let t = |k: usize| Brain::around(size, &b.foe, m.flags[k].pos, 250.0).iter().sum::<f32>();
                t(*a).total_cmp(&t(*c))
            }).unwrap_or(0);
            let coming: f32 = all.iter().sum();
            let odds = win(force * 1.3 * b.matchup(&mine, &all) / (coming + 4.0));
            let value = 0.3 + 0.9 * held as f32 / flags as f32 + if ahead { 1.0 } else { 0.0 };
            ideas.push(Idea { kind: HOLD, goal, other: goal, lean: 0, score: value * odds * b.weight[HOLD as usize] });
        }
        for i in &mut ideas {
            i.score *= 1.0 + whim * (self.rand() - 0.5);
            if b.shun.iter().any(|s| s.0 == i.goal) {
                i.score *= 0.4;
            }
        }
        ideas.sort_by(|a, c| c.score.total_cmp(&a.score));
        ideas
    }

    /// The plan of the side for now; every two seconds it may change.
    pub(super) fn brood(&mut self, m: &mut Match, team: usize, eyes: &Eyes, mid: (f32, f32), men: u32, s: Scheme, ready: bool) -> Scheme {
        let now = self.tick;
        m.brains.resize(2, Brain::default());
        if now < m.brains[team].next && s.kind != 0 && s.kind < STAND {
            return s;
        }
        let mut b = std::mem::take(&mut m.brains[team]);
        b.next = now + EVERY - (now + team as u32 * 30) % 30;
        let failed = self.study(&mut b, team, eyes, men);
        let goal = s.goal.min(m.flags.len() - 1);
        let age = (now - s.since) / 30;
        let castle = self.castle_of(m.flags[goal].pos).is_some() && m.flags[goal].owner != team as i8;
        let stale = s.kind == 0 || s.kind >= STAND;
        let done = !stale && s.kind != HOLD && m.flags[goal].owner == team as i8 && eyes.near(m.flags[goal].pos, 75.0) == 0;
        let long = if castle { TO_CASTLE.0 } else { LONG[(s.kind != HOLD) as usize] };
        if failed && !stale {
            b.weight[s.kind as usize] *= 0.65;
            b.flank[b.lean as usize] *= 0.7;
            b.shun.push((goal, now + 45 * 30));
        }
        if b.push && !stale {
            b.weight[s.kind as usize] = (b.weight[s.kind as usize] * 1.05).min(1.6);
        }
        let ideas = self.ideas(&b, m, team, mid, ready);
        let current = ideas.iter().find(|i| i.kind == s.kind && i.goal == goal).map_or(0.0, |i| i.score);
        let better = !castle && age > PATIENT.0 && ideas.first().is_some_and(|i| i.score > current * PATIENT.1 && (i.kind, i.goal) != (s.kind, goal));
        let mut out = s;
        if let Some(mut i) = ideas.first().copied().filter(|_| stale || done || failed || age > long || better) {
            if failed {
                // Beaten: back if weaker, else somewhere else or another way.
                let total = |v: &[[f32; 5]]| v.iter().flatten().sum::<f32>();
                let weaker = total(&b.own) < 0.8 * total(&b.foe);
                if let Some(k) = ideas.iter().find(|i| if weaker { i.kind == HOLD } else { i.goal != goal || i.kind != s.kind }) {
                    i = *k;
                }
            }
            out = Scheme { kind: i.kind, goal: i.goal, other: i.other, since: now, men, told: s.told, stormed: s.stormed };
            (b.lean, b.push) = (i.lean, false);
            (b.mark, b.marked) = ([self.kills[1 - team], self.kills[team]], now);
            if failed {
                self.word(m, team, FALL_BACK, i.goal);
                out.told[0] = i.kind as u32 + 100 * i.goal as u32;
            }
        } else if b.push && b.marked == now {
            self.word(m, team, PUSH, goal);
        }
        m.brains[team] = b;
        out
    }

    fn word(&mut self, m: &Match, team: usize, code: u32, flag: usize) {
        let p = m.flags[flag].pos;
        let y = self.terrain.height(p.0, p.1);
        self.tell(What::Order, [p.0, y, p.1], (code + 100 * flag as u32) as f32, team as f32);
    }

    /// Small parties go for places, relics and unguarded flags; they are called back when more come than they can bear.
    pub(super) fn parties(&mut self, m: &mut Match, team: usize, eyes: &Eyes, bands: &[(f32, f32, f32, u8)], mine: &[usize], free: &mut Vec<usize>, goal: usize) {
        let (size, now, wits) = (self.terrain.size, self.tick, self.wits(team));
        let Some(mut b) = m.brains.get(team).filter(|b| !b.foe.is_empty()).cloned() else { return };
        let foes = |b: &Brain, p: (f32, f32)| Brain::around(size, &b.foe, p, 80.0).iter().sum::<f32>();
        let at = |p: &places::Place| (p.pos[0], p.pos[2]);
        let (mut out, mut sent, mut men) = (vec![], 0.0f32, 0.0f32);
        for &k in mine {
            let (q, band) = (&m.squads[k], bands[k]);
            men += band.2;
            let target = match q.job {
                FETCH => self.places.get(q.what as usize).map(|p| (100 + q.what as usize, at(p))),
                GRAB => Some((q.goal, m.flags[q.goal].pos)),
                _ => None,
            };
            let Some((id, p)) = target else { continue };
            if foes(&b, p) > band.2 * 1.4 + 6.0 && off((band.0, band.1), p) < 250.0 {
                b.shun.push((id, now + 60 * 30));
                (m.squads[k].job, m.squads[k].to, m.squads[k].what) = (FREE, 0, NONE);
                free.push(k);
            } else {
                out.push(id);
                sent += band.2;
            }
        }
        let mid = mine.iter().fold((0.0, 0.0), |a, k| (a.0 + bands[*k].0 / mine.len() as f32, a.1 + bands[*k].1 / mine.len() as f32));
        let mut wanted: Vec<(f32, usize, (f32, f32))> = self.places.iter().enumerate().filter_map(|(k, p)| {
            let value = match p.kind {
                places::CAMP | places::SHRINE => 1.0,
                places::WATCH => 0.8,
                // Only the player can use a relic; the others stand in his way.
                _ if team == 1 && p.owner < 0 && self.player.id != NONE => 0.5,
                _ => return None,
            };
            (p.owner != team as i8).then_some((value, 100 + k, at(p)))
        }).chain(m.flags.iter().enumerate().filter(|(k, f)| *k != goal && f.owner != team as i8 && self.castle_of(f.pos).is_none()).map(|(k, f)| (1.8, k, f.pos)))
            .filter(|w| !out.contains(&w.1) && !b.shun.iter().any(|s| s.0 == w.1) && foes(&b, w.2) < 6.0 && eyes.near(w.2, 90.0) < 10 && off(w.2, mid) < 1300.0)
            .map(|w| (w.0 / (1.0 + off(w.2, mid) / 300.0), w.1, w.2)).collect();
        wanted.sort_by(|a, c| c.0.total_cmp(&a.0));
        let most = [1usize, 1, 2, 3, 3][wits - 1];
        for (_, id, p) in wanted.into_iter().take(most.saturating_sub(out.len())) {
            let fits = |k: usize| !m.squads[k].mixed && bands[k].2 < 26.0 && bands[k].3 != BEAST && sent + bands[k].2 <= men * PARTIES;
            let Some(i) = (0..free.len()).filter(|i| fits(free[*i])).min_by(|a, c| off((bands[free[*a]].0, bands[free[*a]].1), p).total_cmp(&off((bands[free[*c]].0, bands[free[*c]].1), p))) else { break };
            let k = free[i];
            let (to, job, to_goal, what) = if id >= 100 { (self.way_to(p, 0.0), FETCH, goal, id as u32 - 100) } else { (0, GRAB, id, 0) };
            if job == FETCH && to == 0 {
                continue;
            }
            free.swap_remove(i);
            sent += bands[k].2;
            mind::task(&mut m.squads[k], now, job, to_goal, to, what);
            if out.is_empty() {
                self.word(m, team, BANDS, to_goal);
                out.push(id);
            }
        }
        m.brains[team] = b;
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::land::world::Map;

    fn brain() -> Brain {
        Brain { foe: vec![[0.0; 5]; N * N], own: vec![[0.0; 5]; N * N], weight: [1.0; 8], flank: [1.0; 3], ..Default::default() }
    }

    #[test]
    fn riders_are_kept_from_pikes_and_deaths_teach() {
        let mut b = brain();
        b.foe[0] = [0.0, 20.0, 0.0, 0.0, 0.0];
        assert!(b.bad(800.0, RIDER, (25.0, 25.0)));
        assert!(!b.bad(800.0, PIKEMAN, (25.0, 25.0)));
        let before = b.versus(0, 4);
        b.lost[0][4] = 40.0;
        assert!(b.versus(0, 4) < before * 0.7);
    }

    /// The new mind against the old commander, equal armies, both sides. DUEL_SECONDS, DUEL_MEN.
    #[test]
    #[ignore]
    fn duel() {
        let num = |k: &str, d: u32| std::env::var(k).ok().and_then(|v| v.parse().ok()).unwrap_or(d);
        let (seconds, army) = (num("DUEL_SECONDS", 420), num("DUEL_MEN", 200));
        let mut games = vec![];
        for map in ["L01", "L02", "L04"] {
            for seed in [3, 7, 11, 19] {
                for new in [0usize, 1] {
                    games.push((map, seed, new));
                }
            }
        }
        let next = std::sync::atomic::AtomicUsize::new(0);
        let result = std::sync::Mutex::new((0, 0, 0));
        std::thread::scope(|scope| for _ in 0..num("DUEL_JOBS", 4) {
            scope.spawn(|| while let Some(&(map, seed, new)) = games.get(next.fetch_add(1, std::sync::atomic::Ordering::Relaxed)) {
                let m = Map::of(map, seed, [0, 0]);
                let mut s = Sim::new(m.terrain, m.bases);
                s.hold(&m.owners);
                (s.mode, s.level) = (1, 3);
                s.rng = seed * 7919 + 1;
                s.lay_places(&m.flags);
                s.old_mind = [new != 0, new != 1];
                s.start(&m.flags, [army; 2], &[0.27, 0.18, 0.15, 0.08, 0.10, 0.05, 0.03, 0.07, 0.02, 0.02, 0.005], [army as i32; 2], 400.0);
                s.settle_people();
                while s.tick < 30 * seconds && s.game.as_ref().unwrap().winner < 0 {
                    s.step();
                    s.events.clear();
                }
                let g = s.game.as_ref().unwrap();
                // Undecided: by score, then by who has lost fewer.
                let lead = if g.winner >= 0 { if g.winner as usize == new { 1.0 } else { -1.0 } } else {
                    let points = g.score[new] - g.score[1 - new];
                    if points.abs() > 1.0 { points } else { s.kills[new] as f32 - s.kills[1 - new] as f32 }
                };
                println!("{map} seed {seed} new {new}: {} at {} s, score {:.0} to {:.0}, killed {} to {}", if lead > 0.0 { "WON" } else { "lost" }, s.tick / 30, g.score[new], g.score[1 - new], s.kills[new], s.kills[1 - new]);
                let mut r = result.lock().unwrap();
                if lead > 0.0 { r.0 += 1 } else if lead < 0.0 { r.1 += 1 } else { r.2 += 1 }
            });
        });
        println!("new mind: won, lost, drawn {:?} of {}", *result.lock().unwrap(), games.len());
    }
}
