//! The commanders: each side follows one plan, gives every squad a task in it and leaves it at that until it is done, lost or clearly wrong.
//! They know only what `eyes.rs` tells them. Better ones plan better; none knows more than its men.
use super::*;
use eyes::{Eyes, Horde, off};

pub const MASS: u8 = 1; // everyone at one flag
pub const PINCER: u8 = 2; // one flag from three sides at once
pub const FEINT: u8 = 3; // a few draw the enemy to one flag, the others take another
pub const HOLD: u8 = 4; // keep what we have
pub const RAID: u8 = 5; // riders behind the enemy's back while the others press on
pub const BOMBARD: u8 = 6; // wait out of reach while the engines work
pub const ASSAULT: u8 = 7; // storm the castle
pub const REGROUP: u8 = 8; // back to the engines for fresh men
pub const SALLY: u8 = 9; // riders out of the gate against the engines
pub const KEEP: u8 = 10; // give up the outer wall, defend the keep
pub const STAND: u8 = 11; // the last men together
pub const HUNT: u8 = 12; // after the last men of the enemy

/// Tasks of a squad.
pub(super) const FREE: u8 = 0;
pub(super) const ATTACK: u8 = 1; // a flag; `to` is a detour on the way there
pub(super) const MEET: u8 = 2; // a horde in the field
pub(super) const GUARD: u8 = 3; // a flag of ours
pub(super) const GARRISON: u8 = 4; // our castle, see `garrison`
pub(super) const SCOUT: u8 = 5;
pub(super) const FETCH: u8 = 6; // a place of places.rs
pub(super) const RESERVE: u8 = 7;
pub(super) const GRAB: u8 = 8; // a small party takes an unguarded flag, see brain.rs
#[cfg(test)]
pub(super) const TASKS: [&str; 9] = ["free", "attack", "meet", "guard", "garrison", "scout", "fetch", "reserve", "grab"];

/// Seconds a plan lasts at most: one to hold, any other.
pub(super) const LONG: [u32; 2] = [45, 300];
/// Metres outside the wall where besiegers wait, and seconds until they lose patience.
const CAMP: f32 = 66.0;
const PATIENCE: u32 = 110;
/// Men of a garrison in the keep for each one at other posts, while the enemy is in it.
const TO_KEEP: f32 = 4.0;
/// So many enemies inside the wall mean that they are coming for the keep.
const BROKEN_IN: u32 = 25;
/// Besiegers who storm a castle without the main army.
const PARTY: u32 = 30;
/// Minutes without a storm on the enemy's castle after which it is wanted however the open field stands.
const IMPATIENT: f32 = 2.0;
/// Seconds for the march to the enemy's castle and the storm, share of the men who may be sent against hordes meanwhile, and how close such a horde must be to a squad on its way.
pub(super) const TO_CASTLE: (u32, f32, f32) = (600, 0.25, 55.0);
/// Metres a second of a marching group.
const PACE: f32 = 4.0;

#[derive(Clone, Copy, Default, Serialize, Deserialize)]
#[serde(default)]
pub struct Scheme {
    pub kind: u8,
    pub goal: usize,
    pub(super) other: usize,
    pub(super) since: u32,
    /// Men alive when it was made.
    pub(super) men: u32,
    /// When the side last went for the enemy's castle.
    pub(super) stormed: u32,
    /// The last orders that were called out: for the field, and for a siege.
    pub(super) told: [u32; 2],
}

/// A squad as the commander counts it: where, how many, what they are.
#[derive(Clone, Copy, Default)]
struct Band {
    at: (f32, f32),
    n: f32,
    kind: u8,
}

/// Takes the squads nearest to a place until there are enough men. A captain's whole group is not spent on a small task.
fn pick(free: &mut Vec<usize>, m: &Match, bands: &[Band], p: (f32, f32), want: f32, ok: impl Fn(usize) -> bool) -> Vec<usize> {
    let (mut men, mut out) = (0.0, vec![]);
    while men < want {
        let best = (0..free.len()).filter(|i| ok(free[*i]) && (!m.squads[free[*i]].mixed || bands[free[*i]].n <= (want * 2.0).max(8.0))).min_by(|a, b| off(bands[free[*a]].at, p).total_cmp(&off(bands[free[*b]].at, p)));
        let Some(i) = best else { break };
        let k = free.swap_remove(i);
        men += bands[k].n;
        out.push(k);
    }
    out
}

/// A new task; the same one again changes nothing.
pub(super) fn task(s: &mut Squad, now: u32, job: u8, goal: usize, to: u32, what: u32) {
    if (s.job, s.goal, s.what) != (job, goal, what) {
        (s.since, s.bold) = (now, false);
        if job != ATTACK && job != GARRISON {
            s.entry = 0;
        }
    }
    (s.job, s.goal, s.to, s.what, s.wing) = (job, goal, to, what, 0);
}

impl Sim {
    /// Tells the men, and the player, what is up. The same order is not repeated.
    fn order(&mut self, m: &mut Match, team: usize, kind: u8, flag: usize) {
        let code = kind as u32 + 100 * flag as u32;
        let told = &mut m.schemes[team].told[(kind >= BOMBARD && kind <= KEEP) as usize];
        if *told != code {
            *told = code;
            let p = m.flags[flag].pos;
            let y = self.terrain.height(p.0, p.1);
            self.tell(What::Order, [p.0, y, p.1], code as f32, team as f32);
        }
    }

    /// The castle around a flag.
    pub(super) fn castle_of(&self, flag: (f32, f32)) -> Option<usize> {
        self.terrain.works.castles.iter().position(|c| c.flag == flag).filter(|c| *c < self.owners.len())
    }

    /// Every second: both sides look at the field and hand out tasks.
    pub(super) fn command(&mut self) {
        let Some(mut m) = self.game.take() else { return };
        m.schemes.resize(2, Scheme::default());
        m.eyes.resize(2, Eyes::default());
        if m.flags.is_empty() {
            self.game = Some(m);
            return;
        }
        let mut bands = vec![Band::default(); m.squads.len()];
        let mut alive = [0u32; 2];
        for u in self.units.iter().filter(|u| u.alive && soldier(u)) {
            alive[u.team as usize] += 1;
            if u.squad != NONE {
                let b = &mut bands[u.squad as usize];
                // The specials among them do not make it a squad of their kind.
                let kind = if m.squads[u.squad as usize].mixed { groups::CAPTAIN } else if b.n > 0.0 && groups::special(u.kind) { b.kind } else { u.kind };
                *b = Band { at: (b.at.0 + u.pos[0], b.at.1 + u.pos[2]), n: b.n + 1.0, kind };
            }
        }
        for (b, s) in bands.iter_mut().zip(&m.squads).filter(|b| b.0.n > 0.0) {
            b.at = match self.units.get((s.lead as usize).wrapping_sub(1)).filter(|c| c.alive) {
                Some(c) => (c.pos[0], c.pos[2]),
                None => (b.at.0 / b.n, b.at.1 / b.n),
            };
        }
        for team in 0..2usize {
            // Slow minds look less often.
            if self.tick > 0 && (self.tick / 30 + team as u32) % [4, 2, 1, 1, 1][self.wits(team) - 1] != 0 {
                continue;
            }
            let mut eyes = std::mem::take(&mut m.eyes[team]);
            self.look(&mut eyes, team, m.pool[1 - team] <= 0);
            self.think_for(&mut m, team, &eyes, &bands, alive);
            if let Some(h) = self.marshal[team] {
                let plain: Vec<_> = bands.iter().map(|b| (b.at, b.n)).collect();
                self.drill(&mut m, team, &eyes, &plain, h);
            }
            m.eyes[team] = eyes;
        }
        self.game = Some(m);
    }

    fn think_for(&mut self, m: &mut Match, team: usize, eyes: &Eyes, bands: &[Band], alive: [u32; 2]) {
        let (flags, now, wits) = (m.flags.len(), self.tick, self.wits(team));
        let mine: Vec<usize> = (0..m.squads.len()).filter(|k| m.squads[*k].team as usize == team && bands[*k].n > 0.0).collect();
        if mine.is_empty() {
            return;
        }
        let ours = |f: &Flag| f.owner == team as i8;
        let home = (0..flags).find(|k| self.castle_of(m.flags[*k].pos).is_some_and(|c| self.owners[c] as usize == team));
        let theirs = (0..flags).find(|k| self.castle_of(m.flags[*k].pos).is_some_and(|c| self.owners[c] as usize != team));
        let near: Vec<u32> = m.flags.iter().map(|f| eyes.near(f.pos, 75.0)).collect();
        let held = m.flags.iter().filter(|f| ours(f)).count();
        let men = alive[team] as f32;
        let mid = mine.iter().fold((0.0, 0.0), |a, k| (a.0 + bands[*k].at.0 / mine.len() as f32, a.1 + bands[*k].at.1 / mine.len() as f32));
        // Both sides may read on the score board how many the other has left, but not where they are.
        let left = [0, 1].map(|t| alive[t] as i32 + m.pool[t].max(0));
        let strength = men / left[1 - team].min(m.start).max(1) as f32;
        // The end: the weaker side makes its last stand, the stronger one goes for it. Never do both wait.
        let few = |t: usize| left[t] < 25;
        let hunting = few(1 - team) && (!few(team) || (left[team], 1 - team) > (left[1 - team], team));
        // With a keep taken its takers hunt, and the others come out and stand together.
        let hunting = m.taken.map_or(hunting, |t| t.0 as usize == team);
        // With both taken nobody gets fresh men: everyone hunts but a side that is far weaker.
        let hunting = if m.both > 0 { left[team] * 2 >= left[1 - team] } else { hunting };
        let end = if hunting { HUNT } else if few(team) || m.taken.is_some() { STAND } else { 0 };
        // Where nothing but the castle counts its garrison stays in and around it; the siege calls the orders then.
        let shut_in = home.filter(|_| end == 0 && matches!(m.mode, 4 | 5));

        // --- the plan
        let mut s = m.schemes[team];
        let age = now - s.since;
        let goal = s.goal.min(flags - 1);
        let done = end == 0 && ours(&m.flags[goal]) && near[goal] == 0 && s.kind != HOLD;
        let castle_goal = s.kind == MASS && Some(goal) == theirs && !matches!(m.mode, 4 | 5);
        let long = if castle_goal { TO_CASTLE.0 } else { LONG[(s.kind != HOLD) as usize] };
        if castle_goal && m.fronts.get(team * flags + goal).is_some_and(|q| q.stage == STORM) {
            s.stormed = now;
        }
        let bleeding = s.men > 20 && men * 10.0 < s.men as f32 * 6.0;
        let brood = !self.old_mind[team] && end == 0 && shut_in.is_none();
        if brood {
            let waited = (now - s.stormed) as f32 / 1800.0 / IMPATIENT;
            let ready = held * 2 >= flags - 1 || matches!(m.mode, 4 | 5) || waited > 1.0 && strength > 0.7;
            s = self.brood(m, team, eyes, mid, alive[team], s, ready);
        } else if s.kind == 0 || age > long * 30 || done || bleeding && s.kind != HOLD || end != if s.kind >= STAND { s.kind } else { 0 } || end == HUNT && age > 10 * 30 {
            let old = s;
            // The enemy's castle comes once half of the open field is ours, or at once if it is all that counts.
            // Fights over the open field must not go on for ever while nobody goes for the castle.
            let waited = (now - s.stormed) as f32 / 1800.0 / IMPATIENT;
            let ready = held * 2 >= flags - 1 || matches!(m.mode, 4 | 5) || waited > 1.0 && strength > 0.7;
            let mut worth: Vec<(f32, usize)> = (0..flags).filter(|k| !ours(&m.flags[*k])).map(|k| {
                let f = &m.flags[k];
                let crowd = near[k] as f32;
                let castle = self.castle_of(f.pos).is_some();
                let v = if castle { if ready { 3.0 + 6.0 * (waited - 1.0).clamp(0.0, 2.0) } else { 0.05 } } else if m.mode == 2 && crowd > 0.0 { 4.0 } else { 1.0 };
                // Bad commanders guess more.
                let whim = [0.9, 0.6, 0.4, 0.25, 0.15][wits - 1];
                let close = self.marshal[team].map_or(0.0, |h| h.near) * off(f.pos, self.base[team]);
                (v * (1.0 + whim * (self.rand() - 0.5)) / (1.0 + (off(f.pos, mid) + close) / 160.0) / (1.0 + 1.5 * crowd / men.max(1.0)), k)
            }).collect();
            worth.sort_by(|a, b| b.0.total_cmp(&a.0));
            s = Scheme { since: now, men: alive[team], told: old.told, stormed: s.stormed, ..Default::default() };
            let ahead = m.mode < 2 && held * 2 > flags && m.score[team] > m.score[1 - team] + 0.12 * m.limit;
            if hunting {
                s.kind = HUNT;
                // First the enemy's castle, if somebody is still in it.
                let shut = |k: usize| Some(k) == theirs && !ours(&m.flags[k]);
                s.goal = (0..flags).max_by_key(|k| (shut(*k) && (near[*k] > 0 || eyes.hordes.is_empty()), near[*k], shut(*k), -off(m.flags[*k].pos, mid) as i32)).unwrap();
            } else if end == STAND {
                // To the nearest of our flags, or simply together.
                s.kind = STAND;
                s.goal = (0..flags).min_by_key(|k| (off(m.flags[*k].pos, mid) * if ours(&m.flags[*k]) { 0.3 } else { 1.0 }) as u32).unwrap();
            } else if worth.is_empty() || held > 0 && (strength < 0.55 || ahead) && !matches!(m.mode, 2 | 4 | 5) {
                s.kind = HOLD;
                s.goal = (0..flags).filter(|k| ours(&m.flags[*k])).max_by_key(|k| near[*k]).unwrap_or(0);
            } else {
                s.goal = worth[0].1;
                s.other = worth.get(1).map_or(s.goal, |w| w.1);
                let r = self.rand();
                s.kind = if Some(s.goal) == theirs { MASS } else if flags > 2 && r < 0.28 && s.other != s.goal { FEINT } else if r < 0.62 { PINCER } else if r < 0.82 && flags > 2 { RAID } else { MASS };
            }
        }
        if let Some(h) = shut_in {
            (s.kind, s.goal) = (HOLD, h);
        }
        m.schemes[team] = s;
        if shut_in.is_none() && (Some(s.goal) != theirs || s.kind == HOLD) {
            self.order(m, team, s.kind, s.goal);
        }

        // Who is on his way to the castle does not let every horde turn him back to the middle of the field.
        let march = s.kind == MASS && Some(s.goal) == theirs && !matches!(m.mode, 4 | 5) && end == 0;

        // --- which tasks are done, lost or wrong
        let walled: Vec<Option<f32>> = m.flags.iter().map(|f| self.castle_of(f.pos).map(|c| self.terrain.works.castles[c].half + 130.0)).collect();
        let reach: Vec<f32> = walled.iter().map(|w| w.unwrap_or(120.0)).collect();
        // Enemies in and before their own castle are what the siege is for.
        let at_home = |h: &Horde| theirs.is_some_and(|k| off(h.at, m.flags[k].pos) < reach[k] - 60.0);
        let away: Vec<Horde> = eyes.hordes.iter().copied().filter(|h| !at_home(h) || end == HUNT && theirs.is_some_and(|k| ours(&m.flags[k]))).collect();
        let mut engaged = vec![0.0f32; away.len()];
        for &k in &mine {
            let (b, q) = (bands[k], &m.squads[k]);
            let age = now - q.since;
            let to = (q.to as usize).checked_sub(1).map(|w| self.ways[w].to);
            let far = off(b.at, m.flags[q.goal].pos);
            let mut next = q.job;
            let mut way = q.to;
            match q.job {
                ATTACK => {
                    let f = &m.flags[q.goal];
                    if to.is_some_and(|t| off(t, b.at) < 50.0) || age > 150 * 30 || far < if walled[q.goal].is_some() { 0.6 } else { 1.0 } * reach[q.goal] {
                        way = 0;
                    }
                    if ours(f) && near[q.goal] == 0 {
                        next = FREE;
                    } else if far > reach[q.goal] {
                        // Who is close goes through with it. The others turn on a horde that comes past, and follow a new plan.
                        if wits > 1 && away.iter().any(|h| h.n >= 12.0 && h.n > b.n * 0.4 && off(h.at, b.at) < if march && q.goal == s.goal { TO_CASTLE.2 } else { 150.0 } && off(h.at, f.pos) > reach[q.goal]) {
                            next = MEET;
                        } else if ![s.goal, s.other].contains(&q.goal) && Some(q.goal) != theirs || s.kind >= STAND {
                            next = FREE;
                        }
                    }
                }
                // The call to the castle takes along who is not in the fight yet.
                MEET if march && s.since == now && to.is_none_or(|t| off(t, b.at) > 90.0) => next = FREE,
                MEET => {}
                GUARD if !ours(&m.flags[q.goal]) && far > 60.0 || near[q.goal] == 0 && age > 25 * 30 => next = FREE,
                GARRISON if home.is_none() || s.kind == HUNT => next = FREE,
                SCOUT if s.kind == HUNT && !eyes.hordes.is_empty() || age > 150 * 30 || to.is_none_or(|t| off(t, b.at) < 45.0) => next = FREE,
                FETCH if age > 200 * 30 || self.places.get(q.what as usize).is_none_or(|p| p.gone || p.owner == team as i8) => next = FREE,
                RESERVE => next = FREE,
                GRAB if ours(&m.flags[q.goal]) && near[q.goal] == 0 || age > 150 * 30 || s.kind >= STAND => next = FREE,
                _ => {}
            }
            if next == MEET {
                // The horde nearest to where he was sent, or to himself.
                let from = to.filter(|_| q.job == MEET).unwrap_or(b.at);
                let h = (0..away.len()).filter(|h| away[*h].n >= if end == HUNT { 1.0 } else { 4.0 }).map(|h| (off(away[h].at, from).min(off(away[h].at, b.at)), h)).filter(|h| h.0 < 260.0).min_by(|a, b| a.0.total_cmp(&b.0));
                match h {
                    // Enough men are on them already: the others go on with what they were sent for.
                    Some((d, h)) if d > 45.0 && engaged[h] > if q.job == MEET { 1.7 } else { 1.2 } * away[h].n + 6.0 => next = if q.job == MEET { FREE } else { q.job },
                    Some((_, h)) => {
                        engaged[h] += b.n;
                        let h = away[h];
                        let p = if off(h.at, b.at) < 170.0 { h.at } else { ahead_of(&h, b.at) };
                        // Who has got there and sees nobody goes on to where they are now.
                        if q.job != MEET || to.is_none_or(|t| off(t, p) > 45.0 || off(t, b.at) < 20.0 && off(t, p) > 8.0) {
                            way = self.way_to(p, 0.0);
                        }
                    }
                    None => next = if q.job == MEET { FREE } else { q.job },
                }
            }
            let q = &mut m.squads[k];
            if next == FREE {
                (q.job, q.to, q.entry, q.bold, q.what) = (FREE, 0, 0, false, NONE);
            } else if next != q.job {
                task(q, now, next, q.goal, way, 0);
            } else {
                q.to = way;
            }
        }
        let mut free: Vec<usize> = mine.iter().copied().filter(|k| m.squads[*k].job == FREE).collect();
        let foot = |k: usize| !matches!(bands[k].kind, RIDER | BEAST);
        let sum = |m: &Match, job: u8, goal: usize| mine.iter().filter(|k| m.squads[**k].job == job && m.squads[**k].goal == goal).map(|k| bands[*k].n).sum::<f32>();
        // Who may be called back from an attack: far from its goal, and not just sent.
        let loose = |m: &Match, k: usize| { let q = &m.squads[k]; q.job == ATTACK && now - q.since > 8 * 30 && off(bands[k].at, m.flags[q.goal].pos) > reach[q.goal] + 60.0 };

        // --- the enemy is in our keep: whoever is in the castle goes there, whatever he was sent for
        let pressed = home.is_some_and(|h| self.pressed(m, team, h, eyes));
        if let Some(h) = home.filter(|_| pressed) {
            let c = &self.terrain.works.castles[self.castle_of(m.flags[h].pos).unwrap()];
            for &k in mine.iter().filter(|k| foot(**k) && off(bands[**k].at, c.centre) < c.half) {
                if m.squads[k].job != GARRISON {
                    task(&mut m.squads[k], now, GARRISON, h, 0, NONE);
                }
            }
            free.retain(|k| m.squads[*k].job == FREE);
        }

        // --- our castle keeps a garrison
        if let Some(h) = home.filter(|_| s.kind != HUNT) {
            let c = self.castle_of(m.flags[h].pos).unwrap();
            let (at, half) = (self.terrain.works.castles[c].centre, self.terrain.works.castles[c].half);
            let threat = eyes.near(at, half + 130.0) as f32;
            let have = sum(m, GARRISON, h);
            let want = if shut_in.is_some() { f32::MAX } else {
                // Once the fight is elsewhere most of them go there.
                (men * if threat == 0.0 && !eyes.hordes.is_empty() { 0.12 } else { 0.22 }).max(threat * 1.1).min(men * 0.75)
            };
            if have < want {
                // Bowmen man the walls, so they come first.
                let mut got = pick(&mut free, m, bands, at, (want * 0.5 - have).max(0.0), |k| DEFS[bands[k].kind as usize].ranged);
                got.extend(pick(&mut free, m, bands, at, want - have - got.iter().map(|k| bands[*k].n).sum::<f32>(), |k| shut_in.is_some() || foot(k)));
                let short = want - have - got.iter().map(|k| bands[*k].n).sum::<f32>();
                if threat > 10.0 && short > men * 0.1 {
                    let mut back = mine.iter().copied().filter(|k| loose(m, *k) && off(bands[*k].at, at) < 700.0).collect();
                    got.extend(pick(&mut back, m, bands, at, short, |_| true));
                }
                for k in got {
                    task(&mut m.squads[k], now, GARRISON, h, 0, NONE);
                }
            } else if have > want * 1.2 && threat == 0.0 {
                // The danger is over: one squad a second goes back to the field.
                if let Some(k) = mine.iter().copied().find(|k| m.squads[*k].job == GARRISON && now - m.squads[*k].since > 30 * 30 && bands[*k].n < have - want) {
                    m.squads[k].job = FREE;
                    free.push(k);
                }
            }
            self.garrison(m, team, c, h, eyes, &mine.iter().copied().filter(|k| m.squads[*k].job == GARRISON).collect::<Vec<_>>(), bands);
        }

        // --- hordes that come for what is ours are met on their way
        let mut out = engaged.iter().sum::<f32>();
        for (i, h) in away.iter().enumerate().filter(|h| h.1.n >= 8.0 || end == HUNT) {
            let speed = h.go.0.hypot(h.go.1);
            let asset = (0..flags).filter(|k| Some(*k) == home || ours(&m.flags[*k])).map(|k| {
                let p = m.flags[k].pos;
                let d = off(p, h.at).max(1.0);
                (d, k, d < reach[k] + 60.0 || speed > 0.8 && d < [300.0, 500.0, 800.0, 1100.0, 1500.0][wits - 1] && ((p.0 - h.at.0) * h.go.0 + (p.1 - h.at.1) * h.go.1) / d > 0.5 * speed)
            }).filter(|a| a.2).min_by(|a, b| a.0.total_cmp(&b.0));
            // The last men of the enemy are everybody's business.
            if asset.is_none() && end != HUNT || shut_in.is_some() {
                continue;
            }
            let goal = asset.map_or(s.goal, |a| a.1);
            let want = if end == HUNT { (men * 0.5).max(h.n * 2.0) } else { (h.n * 1.25).min(men * if march { TO_CASTLE.1 } else { 0.65 } - out) } - engaged[i];
            if want < if end == HUNT { 0.5 } else { 4.0 } {
                continue;
            }
            let p = self.meeting(&m.flags[goal], h, mid);
            let brain = m.brains.get(team).filter(|_| !self.old_mind[team] && end == 0).cloned().unwrap_or_default();
            let size = self.terrain.size;
            let mut got = pick(&mut free, m, bands, p, want, |k| !brain.bad(size, bands[k].kind, h.at));
            let short = want - got.iter().map(|k| bands[*k].n).sum::<f32>();
            if short > 0.3 * want && h.n >= 15.0 && !march {
                let mut back = mine.iter().copied().filter(|k| loose(m, *k) && off(bands[*k].at, p) < 600.0).collect();
                got.extend(pick(&mut back, m, bands, p, short, |_| true));
            }
            for k in got {
                out += bands[k].n;
                let to = self.way_to(p, 0.0);
                if to != 0 {
                    task(&mut m.squads[k], now, MEET, goal, to, 0);
                }
            }
        }
        free.retain(|k| m.squads[*k].job == FREE);

        // --- flags of ours keep a few men, or as many as come for them
        if s.kind < STAND && shut_in.is_none() {
            for k in (0..flags).filter(|k| ours(&m.flags[*k]) && Some(*k) != home).collect::<Vec<_>>() {
                let want = if near[k] > 0 { (near[k] as f32 * 1.1).min(men / 3.0) } else if m.mode < 2 { 6.0 } else { 0.0 } - sum(m, GUARD, k);
                for q in pick(&mut free, m, bands, m.flags[k].pos, want, foot) {
                    task(&mut m.squads[q], now, GUARD, k, 0, 0);
                }
            }
        }

        // --- small parties: places to take, eyes ahead
        let small = |m: &Match, k: usize| !m.squads[k].mixed && bands[k].n < 22.0 && bands[k].kind != BEAST;
        if end == 0 && shut_in.is_none() && men >= 50.0 {
            if !self.old_mind[team] {
                let plain: Vec<_> = bands.iter().map(|b| (b.at.0, b.at.1, b.n, b.kind)).collect();
                self.parties(m, team, eyes, &plain, &mine, &mut free, s.goal);
            }
            let parties = if !self.old_mind[team] { 0 } else { (men / 60.0).ceil().min([1.0, 1.0, 2.0, 3.0, 3.0][wits - 1]) as usize };
            let mut sent: Vec<usize> = mine.iter().filter(|k| m.squads[**k].job == FETCH).map(|k| m.squads[*k].what as usize).collect();
            while sent.len() < parties {
                let far = |p: usize| off((self.places[p].pos[0], self.places[p].pos[2]), mid);
                let best = (0..self.places.len()).filter(|p| {
                    let q = &self.places[*p];
                    q.kind != places::RELIC && !q.gone && q.owner != team as i8 && !sent.contains(p) && eyes.near((q.pos[0], q.pos[2]), 90.0) < 10 && far(*p) < 1300.0
                }).min_by(|a, b| far(*a).total_cmp(&far(*b)));
                let Some(p) = best else { break };
                sent.push(p);
                let at = (self.places[p].pos[0], self.places[p].pos[2]);
                let to = self.way_to(at, 0.0);
                for k in pick(&mut free, m, bands, at, if to == 0 { 0.0 } else { 7.0 }, |k| small(m, k)) {
                    task(&mut m.squads[k], now, FETCH, s.goal, to, p as u32);
                }
            }
            let scouts = mine.iter().filter(|k| m.squads[**k].job == SCOUT).count();
            if scouts < [0, 1, 2, 2, 3][wits - 1] {
                let fit: Vec<bool> = (0..bands.len()).map(|k| small(m, k)).collect();
                self.scout(m, team, eyes, bands, &mut free, 1, |k| fit[k]);
            }
        }
        if s.kind == HUNT && eyes.hordes.is_empty() {
            // Nobody knows where they are: all look for them.
            let n = free.len();
            self.scout(m, team, eyes, bands, &mut free, n, |_| true);
        }
        if let Some(k) = theirs.filter(|k| *k != s.goal && end == 0 && shut_in.is_none()) {
            // Whatever the others do, some serve and guard the engines before the castle.
            let c = self.castle_of(m.flags[k].pos);
            if self.engines.iter().any(|e| Some(e.castle as usize) == c && e.team as usize == team && e.hp > 0.0) {
                let want = men / 4.0 - sum(m, ATTACK, k);
                let g = m.flags[k].pos;
                let party = pick(&mut free, m, bands, g, want, foot);
                let d = off(mid, g).max(1.0);
                // Round the middle of the field, now on this side, now on that.
                let wide = (0.24 * d).clamp(150.0, 420.0) * if now / 1800 % 2 == 0 { 1.0 } else { -1.0 };
                let v = ((g.0 - mid.0) / d, (g.1 - mid.1) / d);
                let to = if party.is_empty() || d < 600.0 { 0 } else { self.way_to((mid.0 + v.0 * d * 0.5 + v.1 * wide, mid.1 + v.1 * d * 0.5 - v.0 * wide), 0.0) };
                for q in party {
                    task(&mut m.squads[q], now, ATTACK, k, if off(bands[q].at, g) > 600.0 { to } else { 0 }, 0);
                }
            }
        }

        // --- all others: hold, or attack from several sides
        let fist = self.fist[team] && end == 0 && shut_in.is_none() && s.kind < STAND && s.kind != HOLD && !march && walled[s.goal].is_none();
        if fist {
            let field: Vec<_> = mine.iter().filter(|k| matches!(m.squads[**k].job, FREE | ATTACK | MEET | RESERVE)).map(|&k| (k, bands[k].at, bands[k].n, bands[k].kind)).collect();
            self.fist(m, eyes, &field, s.goal);
        } else if s.kind == HOLD || s.kind == STAND {
            let own: Vec<usize> = if s.kind == STAND { vec![s.goal] } else { (0..flags).filter(|k| ours(&m.flags[*k])).collect() };
            for k in free {
                let goal = own.iter().copied().min_by(|a, b| {
                    let v = |g: usize| (sum(m, GUARD, g) + 4.0) / (near[g] as f32 + 4.0) * (1.0 + off(bands[k].at, m.flags[g].pos) / 500.0);
                    v(*a).total_cmp(&v(*b))
                }).unwrap_or(s.goal);
                task(&mut m.squads[k], now, GUARD, goal, 0, 0);
            }
        } else {
            let brain = m.brains.get(team).filter(|_| !self.old_mind[team] && end == 0).cloned().unwrap_or_default();
            if wits >= 3 && end == 0 && men >= 80.0 && !brain.push {
                // A reserve behind the attack, where it can still go anywhere.
                let g = m.flags[s.goal].pos;
                let p = (mid.0 + (g.0 - mid.0) * 0.25, mid.1 + (g.1 - mid.1) * 0.25);
                let far = mine.iter().any(|k| m.squads[*k].job == ATTACK);
                for k in pick(&mut free, m, bands, p, if far { men * 0.08 } else { 0.0 }, |_| true) {
                    let to = self.way_to(p, 0.0);
                    task(&mut m.squads[k], now, RESERVE, s.goal, to, 0);
                }
            }
            // Main body, left, right, the second goal.
            let share = if end != 0 || wits == 1 { [1.0, 0.0, 0.0, 0.0] } else {
                match s.kind { MASS => [0.6, 0.18, 0.18, 0.04], PINCER => [0.4, 0.27, 0.27, 0.06], FEINT => [0.5, 0.12, 0.12, 0.26], _ => [0.5, 0.2, 0.2, 0.1] }
            };
            let mass = self.marshal[team].map_or(0.0, |h| h.mass);
            let share = [share[0] + (1.0 - share[0]) * mass, share[1] * (1.0 - mass), share[2] * (1.0 - mass), share[3] * (1.0 - mass)];
            // More men round the weaker flank.
            let share = match brain.lean { 1 if end == 0 => [share[0], share[1] * 1.45, share[2] * 0.55, share[3]], 2 if end == 0 => [share[0], share[1] * 0.55, share[2] * 1.45, share[3]], _ => share };
            let mut have = [0.0f32; 4];
            for k in mine.iter().filter(|k| m.squads[**k].job == ATTACK) {
                let q = &m.squads[*k];
                have[if q.goal != s.goal { 3 } else { q.what.min(2) as usize }] += bands[*k].n;
            }
            let mut via = [None; 3];
            for k in free {
                let rider = bands[k].kind == RIDER;
                // Who would only die there goes for the second goal, or waits.
                let size = self.terrain.size;
                if end == 0 && brain.bad(size, bands[k].kind, m.flags[s.goal].pos) {
                    if s.other != s.goal && Some(s.other) != theirs && !brain.bad(size, bands[k].kind, m.flags[s.other].pos) {
                        task(&mut m.squads[k], now, ATTACK, s.other, 0, 2);
                    } else {
                        let to = self.way_to(mid, 0.0);
                        task(&mut m.squads[k], now, RESERVE, s.goal, to, 0);
                    }
                    continue;
                }
                let part = (0..4).filter(|p| share[*p] > 0.0 && (*p != 3 || s.other != s.goal && Some(s.other) != theirs)).min_by(|a, b| {
                    let v = |p: usize| have[p] / share[p] * if rider && p > 0 { 0.5 } else { 1.0 };
                    v(*a).total_cmp(&v(*b))
                }).unwrap();
                have[part] += bands[k].n;
                let goal = if part == 3 { s.other } else { s.goal };
                let mut to = 0;
                if part == 1 || part == 2 || part == 0 && march {
                    let g = m.flags[goal].pos;
                    let d = off(mid, g);
                    if off(bands[k].at, g) > reach[goal] + 60.0 {
                        to = *via[part].get_or_insert_with(|| {
                            // Around a castle to its side gates, else halfway beside the road.
                            let (wide, f) = if walled[goal].is_some() { (reach[goal] + 10.0, 1.0) } else { ((0.38 * d).clamp(110.0, 380.0), 0.62) };
                            // On the way to a far castle all but a small part go round the middle of the field, where the enemy is.
                            let (wide, f) = if march && part < 2 { ((0.24 * d).clamp(150.0, 420.0), 0.5) } else { (wide, f) };
                            let wide = if part == 1 || part == 0 && s.since / 30 % 2 == 0 { wide } else { -wide };
                            let wide = if march && part == 1 && s.since / 30 % 2 != 0 { -wide } else { wide };
                            let v = ((g.0 - mid.0) / d.max(1.0), (g.1 - mid.1) / d.max(1.0));
                            self.way_to((mid.0 + v.0 * d * f + v.1 * wide, mid.1 + v.1 * d * f - v.0 * wide), 0.0)
                        });
                    }
                }
                task(&mut m.squads[k], now, ATTACK, goal, to, part.min(2) as u32);
                m.squads[k].wing = if part == 3 { 0 } else { part as u8 };
            }
        }
        if let Some(c) = theirs.and_then(|k| self.castle_of(m.flags[k].pos)) {
            self.entries(m, c, theirs.unwrap(), &mine, bands);
        }
    }

    /// Sends squads to what has not been looked at for longest: flags of the enemy, or anywhere.
    fn scout(&mut self, m: &mut Match, team: usize, eyes: &Eyes, bands: &[Band], free: &mut Vec<usize>, n: usize, ok: impl Fn(usize) -> bool) {
        let side = (self.terrain.size / eyes::PLOT).ceil() as usize;
        let looked = |p: (f32, f32)| eyes.looked.get((p.1 / eyes::PLOT) as usize * side + (p.0 / eyes::PLOT) as usize).copied().unwrap_or(0);
        for _ in 0..n {
            let mut all: Vec<(f32, f32)> = m.flags.iter().filter(|f| f.owner != team as i8).map(|f| f.pos).chain([self.base[1 - team]]).collect();
            for _ in 0..12 {
                all.push((self.rand() * self.terrain.size, self.rand() * self.terrain.size));
            }
            let Some(i) = (0..free.len()).filter(|i| ok(free[*i])).max_by_key(|i| (bands[free[*i]].kind == RIDER) as u32) else { return };
            let k = free[i];
            let taken: Vec<(f32, f32)> = m.squads.iter().filter(|s| s.team as usize == team && s.job == SCOUT && s.to != 0).map(|s| self.ways[s.to as usize - 1].to).collect();
            let best = all.into_iter().filter_map(|p| self.footing(p)).filter(|p| taken.iter().all(|t| off(*t, *p) > 60.0))
                .map(|p| ((self.tick - looked(p)) as f32 / 30.0 - off(p, bands[k].at) / 8.0, p)).max_by(|a, b| a.0.total_cmp(&b.0));
            let Some((_, p)) = best else { return };
            let to = self.way_to(p, 0.0);
            if to == 0 {
                return;
            }
            free.swap_remove(i);
            let goal = m.squads[k].goal;
            task(&mut m.squads[k], self.tick, SCOUT, goal, to, 0);
        }
    }

    /// Where a horde on its way to a flag can be met by men from `from`: not later than before the flag itself.
    fn meeting(&self, f: &Flag, h: &Horde, from: (f32, f32)) -> (f32, f32) {
        let mut p = [h.at.0, self.terrain.height(h.at.0, h.at.1), h.at.1];
        for k in 0..400 {
            let v = self.terrain.follow(&f.flow, &p);
            if v == [0.0; 2] || off((p[0], p[2]), f.pos) < 60.0 || off((p[0], p[2]), from) * 1.25 < k as f32 * 4.0 || off((p[0], p[2]), from) < 60.0 {
                break;
            }
            (p[0], p[2]) = (p[0] + v[0] * 4.0, p[2] + v[1] * 4.0);
            p[1] = self.terrain.height(p[0], p[2]);
        }
        (p[0], p[2])
    }

    /// Attackers of a castle: every squad gets a gate or breach of its own; open ones first, but not all through one.
    fn entries(&self, m: &mut Match, c: usize, goal: usize, mine: &[usize], bands: &[Band]) {
        let castle = &self.terrain.works.castles[c];
        let doors: Vec<usize> = (0..self.holes.len()).filter(|h| self.holes[*h].castle as usize == c && self.holes[*h].outer).collect();
        let mut load = vec![0.0f32; self.holes.len()];
        for &k in mine {
            let b = bands[k];
            if m.squads[k].goal != goal || m.squads[k].job != ATTACK || off(b.at, castle.centre) > castle.half + 450.0 {
                m.squads[k].entry = if m.squads[k].job == ATTACK { 0 } else { m.squads[k].entry };
                continue;
            }
            // Who is inside is past all that.
            if off(b.at, castle.centre) < castle.half * 0.7 {
                continue;
            }
            let cost = |h: usize| {
                let (d, old) = (&self.holes[h], m.squads[k].entry == h as u32 + 1);
                off(b.at, d.pos) + if self.is_open(h) { 0.0 } else { 130.0 } + load[h] * if self.is_open(h) { 0.8 } else { 1.3 } - if old { 70.0 } else { 0.0 }
            };
            if let Some(h) = doors.iter().copied().min_by(|a, b| cost(*a).total_cmp(&cost(*b))) {
                load[h] += b.n;
                m.squads[k].entry = h as u32 + 1;
            }
        }
    }

    /// A breach, or a gate that is broken.
    pub(super) fn is_open(&self, h: usize) -> bool {
        self.holes[h].gate.is_none_or(|g| self.gates[g].hp <= 0.0)
    }

    /// True while the enemy is in our castle and the keep can still be held. A crowd takes it within eight seconds, so its defenders must be there before. Only in a war of two castles: elsewhere a keep does not fall while a single defender stands in it.
    fn pressed(&self, m: &Match, team: usize, flag: usize, eyes: &Eyes) -> bool {
        let f = &m.flags[flag];
        let mine = f.progress * if team == 0 { 1.0 } else { -1.0 };
        m.mode == 6 && m.taken.is_none() && f.owner != 1 - team as i8 && (eyes.near(f.pos, 45.0) >= 8 || self.castle_of(f.pos).is_some_and(|c| eyes.near(self.terrain.works.castles[c].centre, self.terrain.works.castles[c].half - 12.0) >= BROKEN_IN) || f.count[1 - team] > 0 && mine < 0.95)
    }

    /// Spreads a garrison over gates, breaches, yards, keep and the field outside, more where more enemies are seen.
    fn garrison(&mut self, m: &mut Match, team: usize, c: usize, flag: usize, eyes: &Eyes, mine: &[usize], bands: &[Band]) {
        let (centre, half) = (self.terrain.works.castles[c].centre, self.terrain.works.castles[c].half);
        let inside = |p: (f32, f32)| off(p, centre) < half - 12.0;
        let total: f32 = eyes.plots(centre, half + 170.0).map(|p| p.1).sum();
        let men: f32 = mine.iter().map(|k| bands[*k].n).sum();
        // Every post: its number, the share it should get, where it is. The number says what kind it is.
        const HOLE: u32 = 1000;
        const YARD: u32 = 2000;
        const FIELD: u32 = 3000;
        const FOES: u32 = 4000;
        let posts_keep = self.terrain.works.castles[c].flag;
        let mut posts: Vec<(u32, f32, (f32, f32))> = vec![(0, 1.0, posts_keep)];
        // Without news the side towards the enemy counts more.
        let foe = towards(centre, self.base[1 - team]);
        for (k, h) in self.holes.iter().enumerate().filter(|h| h.1.castle as usize == c && h.1.outer) {
            let front = 1.0 + (foe.0 * h.out.0 + foe.1 * h.out.1).max(0.0);
            let before = (h.pos.0 + h.out.0 * 45.0, h.pos.1 + h.out.1 * 45.0);
            let foes = eyes.near(before, 95.0) as f32 / total.max(1.0);
            posts.push((HOLE + k as u32, if self.is_open(k) { 1.5 + 9.0 * foes } else { 0.8 * front + 5.0 * foes }, h.at));
            // Before the gates only while they are not outnumbered there.
            if h.gate.is_some() && total < men * 0.8 {
                posts.push((FIELD + k as u32, 0.7 * front + 2.0 * foes, h.field));
            }
        }
        for (k, p) in self.yards.get(c).into_iter().flatten().enumerate() {
            posts.push((YARD + k as u32, if total > 0.0 { 0.12 } else { 0.4 }, *p));
        }
        // Enemies that came in are hunted where they are.
        let mut foes: Vec<_> = eyes.plots(centre, half).filter(|p| inside(p.0)).collect();
        foes.sort_by(|a, b| b.1.total_cmp(&a.1));
        for (p, n) in foes.into_iter().take(4) {
            posts.push((FOES + (p.1 / eyes::PLOT) as u32 * 100 + (p.0 / eyes::PLOT) as u32, 1.0 + 9.0 * n / total.max(1.0), p));
        }
        // The keep itself is attacked: most of them belong there, and nobody hunts beside it.
        let pressed = self.pressed(m, team, flag, eyes);
        if pressed {
            posts.retain(|p| p.0 < FOES || off(p.2, posts_keep) > 45.0);
            posts[0].1 = posts[1..].iter().map(|p| p.1).sum::<f32>() * TO_KEEP;
        }
        // Riders and beasts fight outside, where there is room.
        let horde = eyes.hordes.iter().filter(|h| off(h.at, centre) < half + 260.0 && !inside(h.at)).min_by(|a, b| off(a.at, centre).total_cmp(&off(b.at, centre))).copied();
        let fields: Vec<(f32, f32)> = self.holes.iter().filter(|h| h.castle as usize == c && h.outer && h.gate.is_some()).map(|h| h.field).collect();
        for &k in mine.iter().filter(|k| matches!(bands[**k].kind, RIDER | BEAST)) {
            let p = horde.map(|h| h.at).or_else(|| fields.get(k % fields.len().max(1)).copied());
            let old = (m.squads[k].to as usize).checked_sub(1).map(|w| self.ways[w].to);
            if let Some(p) = p.filter(|p| old.is_none_or(|o| off(o, *p) > 40.0)) {
                let to = self.way_to(p, 900.0);
                task(&mut m.squads[k], self.tick, GARRISON, flag, to, FIELD);
            }
        }
        let sum: f32 = posts.iter().map(|p| p.1).sum();
        let foot: Vec<usize> = mine.iter().copied().filter(|k| !matches!(bands[*k].kind, RIDER | BEAST)).collect();
        let men: f32 = foot.iter().map(|k| bands[*k].n).sum();
        let mut lack: Vec<f32> = posts.iter().map(|p| p.1 / sum * men).collect();
        let of = |m: &Match, k: usize| posts.iter().position(|p| p.0 == m.squads[k].what);
        for &k in &foot {
            if let Some(i) = of(m, k) {
                lack[i] -= bands[k].n;
            }
        }
        // Who has no post gets the one that lacks most; then at most two squads a second change theirs.
        let mut moves = if pressed { 40 } else if total > 0.0 { 3 } else { 1 };
        let mut order: Vec<usize> = foot.clone();
        order.sort_by_key(|k| of(m, *k).is_some());
        for k in order {
            let old = of(m, k);
            let n = bands[k].n;
            if let Some(o) = old {
                if moves == 0 || !pressed && self.tick - m.squads[k].since < 12 * 30 || lack[o] > -0.6 * n {
                    continue;
                }
            }
            let gain = |i: usize| lack[i].min(n * 2.0) - off(posts[i].2, bands[k].at) * 0.03;
            let Some(i) = (0..posts.len()).max_by(|a, b| gain(*a).total_cmp(&gain(*b))) else { continue };
            if old == Some(i) || old.is_some() && lack[i] < 0.5 * n {
                continue;
            }
            if let Some(o) = old {
                lack[o] += n;
                moves -= 1;
            }
            lack[i] -= n;
            let hole = (HOLE..YARD).contains(&posts[i].0);
            let to = if hole || posts[i].0 == 0 { 0 } else { self.way_to(posts[i].2, 900.0) };
            task(&mut m.squads[k], self.tick, GARRISON, flag, to, posts[i].0);
            m.squads[k].entry = if hole { posts[i].0 - HOLE + 1 } else { 0 };
        }
        // Riders go out against the engines while the enemy still waits.
        let within = eyes.near(centre, half - 12.0);
        let waiting = m.fronts.get((1 - team) * m.flags.len() + flag).is_some_and(|f| f.stage == FORM && f.time > 20 * 30);
        let prize = self.engines.iter().any(|e| e.castle as usize == c && e.hp > 0.0 && e.team as usize != team && eyes.near((e.pos[0], e.pos[2]), 120.0) > 0);
        let mut out = false;
        for &k in mine {
            let q = &mut m.squads[k];
            q.sally = bands[k].kind == RIDER && prize && within < 5 && (waiting || q.sally);
            out |= q.sally;
        }
        if out {
            self.order(m, team, SALLY, flag);
        } else if within > 25 && within as f32 > men / 2.0 {
            self.order(m, team, KEEP, flag);
        }
    }

    /// Twice a second: the squads that share a goal march, form up and storm as one.
    pub(super) fn plan(&mut self, m: &mut Match) {
        const EVERY: u32 = 15;
        let flags = m.flags.len();
        m.fronts.resize(2 * flags, Front::default());
        let mut men = vec![[0u32; 3]; 2 * flags]; // all, near the flag, at or beyond the place of assembly
        let mut first = vec![(f32::MAX, [0.0f32; 3]); 2 * flags];
        for u in self.units.iter().filter(|u| u.alive && u.squad != NONE && u.post == NONE && u.mount == 0) {
            let s = &m.squads[u.squad as usize];
            if s.to != 0 || matches!(s.job, GARRISON | MEET) {
                continue;
            }
            let goal = s.goal;
            let (k, f) = (u.team as usize * flags + goal, m.flags[goal].pos);
            let p = (u.pos[0], u.pos[2]);
            let d = off(p, f);
            let a = m.fronts[k].at;
            men[k][0] += 1;
            men[k][1] += (d < MUSTER) as u32;
            men[k][2] += (d < MUSTER + 12.0 || off(p, a) < 34.0 || self.entry(s).is_some_and(|h| off(p, h.camp) < 45.0 || off(p, h.pos) < 60.0)) as u32;
            if d < first[k].0 {
                first[k] = (d, u.pos);
            }
        }
        for k in 0..2 * flags {
            let (team, goal) = (k / flags, k % flags);
            let mut q = m.fronts[k];
            q.men = men[k][0];
            q.time += EVERY;
            if let Some(c) = self.castle_of(m.flags[goal].pos) {
                if self.owners[c] as usize == team {
                    q.stage = MARCH;
                } else {
                    self.besiege(m, &mut q, c, team, goal, men[k]);
                }
                m.fronts[k] = q;
                continue;
            }
            let f = &m.flags[goal];
            let foes = self.around(f.pos.0, f.pos.1, MUSTER)[1 - team];
            if men[k][0] < 6 || f.owner == team as i8 && foes == 0 {
                q.stage = MARCH;
            } else {
                match q.stage {
                    MARCH if first[k].0 < MUSTER || foes == 0 && f.owner < 0 => (q.stage, q.time, q.at) = (STORM, 0, (first[k].1[0], first[k].1[2])),
                    MARCH => (q.stage, q.time, q.at) = (FORM, 0, self.on_the_way(&f.flow, first[k].1, |p| off((p[0], p[2]), f.pos) < MUSTER)),
                    FORM => {
                        let here = men[k][2];
                        if here == 0 {
                            q.time = 0;
                        }
                        // Enough men, long enough, a weak enemy, or he comes out himself. Then there is no way back.
                        if here * 10 >= men[k][0] * 7 || q.time > 16 * 30 || here > 3 * foes + 5 || self.around(q.at.0, q.at.1, 20.0)[1 - team] * 2 > here {
                            (q.stage, q.time) = (STORM, 0);
                            let y = self.terrain.height(q.at.0, q.at.1);
                            self.tell(What::Cry, [q.at.0, y, q.at.1], -1.0, team as f32);
                        }
                    }
                    _ => {}
                }
            }
            q.face = towards(q.at, f.pos);
            m.fronts[k] = q;
        }
    }

    /// The first place along a way that suits.
    fn on_the_way(&self, flow: &Flow, from: [f32; 3], fits: impl Fn(&[f32; 3]) -> bool) -> (f32, f32) {
        along(&self.terrain, flow, from, fits)
    }

    /// Besiegers wait before the gates until there is a hole or the ram is at the gate, then all go at once.
    fn besiege(&mut self, m: &mut Match, q: &mut Front, c: usize, team: usize, goal: usize, men: [u32; 3]) {
        let castle = &self.terrain.works.castles[c];
        let (centre, half) = (castle.centre, castle.half);
        let edge = |x: f32, z: f32| off((x, z), centre) - half;
        if men[0] < 6 {
            (q.stage, q.time) = (MARCH, 0);
            return;
        }
        let working = self.engines.iter().any(|e| e.castle as usize == c && e.hp > 0.0);
        let ram = self.engines.iter().any(|e| e.castle as usize == c && e.kind == engines::RAM && e.hp > 0.0 && edge(e.pos[0], e.pos[2]) < 16.0);
        match q.stage {
            MARCH => {
                let base = self.base[team];
                let from = [base.0, self.terrain.height(base.0, base.1), base.1];
                q.at = self.on_the_way(&m.flags[goal].flow, from, |p| edge(p[0], p[2]) < CAMP);
                (q.stage, q.time, q.hold) = (FORM, 0, 0);
                self.order(m, team, BOMBARD, goal);
            }
            FORM => {
                let ready = men[2] * 10 >= men[0] * 5;
                let hole = ram || !working || (0..self.holes.len()).any(|h| self.holes[h].castle as usize == c && self.holes[h].outer && self.is_open(h));
                // A second try waits for fresh men, unless none are left.
                let fresh = q.hold == 0 || men[2] >= 40 || q.time > 40 * 30 || m.pool[team] <= 0;
                // Those who only guard the engines wait for the others.
                let main = m.schemes[team].goal == goal;
                if men[2] == 0 {
                    q.time = 0;
                }
                // But a strong party before the wall does not wait for ever.
                if main && (ready && hole && fresh || q.time > PATIENCE * 30) || !main && men[2] >= PARTY && (hole || q.time > PATIENCE * 30) {
                    (q.stage, q.time, q.hold) = (STORM, 0, men[0]);
                    q.fell = [self.kills[1 - team], self.kills[team]];
                    self.order(m, team, ASSAULT, goal);
                    self.tell(What::Cry, [q.at.0, self.terrain.height(q.at.0, q.at.1), q.at.1], -1.0, team as f32);
                }
            }
            _ => {
                q.stage = STORM;
                // Who is there now goes through with it, whatever comes.
                for s in m.squads.iter_mut().filter(|s| s.team as usize == team && s.goal == goal && s.job == ATTACK && s.to == 0 && !s.bold) {
                    s.bold = self.units.get((s.lead as usize).wrapping_sub(1)).is_none_or(|u| edge(u.pos[0], u.pos[2]) < CAMP + 40.0);
                }
                // Fresh men gather for a second wave. They come back so fast that the fallen are counted too: as many as went in,
                // three for two of theirs, and hardly anybody at the flag, is a storm turned back.
                let lost = [self.kills[1 - team] - q.fell[0].min(self.kills[1 - team]), self.kills[team] - q.fell[1].min(self.kills[team])];
                let f = m.flags[goal].pos;
                let beaten = lost[0] >= q.hold.max(40) && 2 * lost[0] > 3 * lost[1] && self.around(f.0, f.1, 40.0)[team] < 8;
                if q.time > 25 * 30 && m.pool[team] > 20 && (men[0] * 3 < q.hold || beaten) {
                    (q.stage, q.time, q.hold) = (FORM, 0, 1);
                    self.order(m, team, REGROUP, goal);
                }
            }
        }
        q.face = towards(q.at, centre);
    }

    /// Where a man of a squad goes while his side forms up, storms or defends. None: along the way of his orders.
    pub(super) fn station(&self, m: &Match, u: &Unit, ranged: bool) -> Option<[f32; 2]> {
        let s = &m.squads[u.squad as usize];
        let far = |p: (f32, f32)| off(p, (u.pos[0], u.pos[2]));
        if s.sally {
            let e = self.engines.iter().filter(|e| e.team != u.team && e.hp > 0.0).min_by(|a, b| dist2(&a.pos, &u.pos).total_cmp(&dist2(&b.pos, &u.pos)))?;
            return Some(self.straight(u, (e.pos[0], e.pos[2]), 70.0).unwrap_or_else(|| self.terrain.follow(&self.flow[u.team as usize], &u.pos)));
        }
        if s.to != 0 {
            return None;
        }
        let q = m.front(s)?;
        let f = m.flags[s.goal].pos;
        let side = (q.face.1, -q.face.0);
        let castle = self.castle_of(f);
        if let Some(c) = castle.filter(|c| self.owners[*c] == u.team) {
            let h = self.entry(s).filter(|h| h.castle as usize == c)?;
            let hole = s.entry as usize - 1;
            let p = if self.is_open(hole) && groups::bears(u.kind) {
                // Shield by shield across the opening, two or three deep.
                let across = ((u.seed % 9) as f32 - 4.0) * 1.15;
                let deep = if u.kind == PIKEMAN { 3.6 } else { 3.0 - (u.seed / 9 % 3) as f32 * 1.3 };
                (h.at.0 + h.out.0 * deep + h.out.1 * across, h.at.1 + h.out.1 * deep - h.out.0 * across)
            } else {
                // Behind the gate: spears nearest, bows further back.
                let a = ((u.seed % 97) as f32 / 48.0 - 1.0) * 1.1;
                let d = if ranged { 11.0 } else if matches!(u.kind, 1 | PIKEMAN) { 4.0 } else { 6.0 } + (u.seed / 97 % 7) as f32 * 2.0;
                let (sin, cos) = a.sin_cos();
                let inward = (-h.out.0 * cos + h.out.1 * sin, -h.out.1 * cos - h.out.0 * sin);
                (h.at.0 + inward.0 * (d - 5.0), h.at.1 + inward.1 * (d - 5.0))
            };
            if far(p) < 0.9 || far(h.at) < 9.0 && self.straight(u, p, 20.0).is_none() {
                return Some([0.0; 2]);
            }
            return Some(self.straight(u, p, 18.0).unwrap_or_else(|| self.terrain.follow(&h.flow, &u.pos)));
        }
        if castle.is_some() && s.bold {
            return None;
        }
        let to = match q.stage {
            FORM => {
                let camp = castle.is_some();
                let (mut at, mut face) = (q.at, q.face);
                if let Some(h) = self.entry(s).filter(|_| camp) {
                    // Every gate has a camp of its own before it.
                    (at, face) = (h.camp, towards(h.camp, h.pos));
                } else if s.wing != 0 && !camp {
                    // The wings form up to the left and right of the flag, not in front of it.
                    let (sin, cos) = if s.wing == 1 { 1.15f32 } else { -1.15 }.sin_cos();
                    face = (q.face.0 * cos + q.face.1 * sin, q.face.1 * cos - q.face.0 * sin);
                    at = (f.0 - face.0 * MUSTER, f.1 - face.1 * MUSTER);
                }
                if far(at) > 62.0 {
                    // Came from another side: wait there and strike with the others.
                    return (far(f) < MUSTER + 9.0 && !camp).then_some([0.0; 2]);
                }
                let rows = if q.men > 60 { 6 } else { 3 };
                let wide = (q.men as f32 * 0.32).clamp(5.0, if camp { 34.0 } else { 26.0 });
                // Groups side by side, their men stand by the captain.
                let leads = groups::named(u.kind) == groups::CAPTAIN && s.lead != 0;
                let across = if leads { (u.squad as f32 * 0.618).fract() * 2.0 - 1.0 } else { (u.seed % 101) as f32 / 50.0 - 1.0 } * wide;
                // Shields in front, spears and blades behind them, bows at the back.
                let deep = if ranged { -12.0 - (u.seed / 101 % rows) as f32 * 1.6 } else if leads { 1.0 } else if u.kind == PIKEMAN || matches!(u.kind, 5 | 6) { 4.0 } else if u.kind == 4 { 3.2 } else if u.kind == 1 { 2.0 } else { -1.5 - (u.seed / 101 % rows) as f32 * 1.6 };
                let side = (face.1, -face.0);
                (at.0 + face.0 * deep + side.0 * across, at.1 + face.1 * deep + side.1 * across)
            }
            // Out on the flank and then in: who has got there turns to the flag, or he would wait there for ever.
            STORM if !ranged && s.wing != 0 && castle.is_none() && far(f) > 27.0 && (u.pos[0] - f.0) * q.face.0 + (u.pos[2] - f.1) * q.face.1 < -8.0 => {
                let k = if s.wing == 1 { -30.0 } else { 30.0 };
                (f.0 - q.face.0 * 6.0 + side.0 * k, f.1 - q.face.1 * 6.0 + side.1 * k)
            }
            _ => return None,
        };
        let to = self.dry(to, f);
        if far(to) < 0.8 {
            return Some([0.0; 2]);
        }
        self.straight(u, to, f32::MAX)
    }

    /// Straight to a place that is near and in the open.
    pub(super) fn straight(&self, u: &Unit, to: (f32, f32), most: f32) -> Option<[f32; 2]> {
        let (dx, dz) = (to.0 - u.pos[0], to.1 - u.pos[2]);
        let l = dx.hypot(dz).max(0.01);
        let k = (l / 2.0).min(1.0) / l;
        (l < most && !self.fords(u, to) && [2.0f32, 5.0].iter().all(|d| !self.terrain.shut_for(u.kind, u.pos[0] + dx / l * d.min(l), u.pos[2] + dz / l * d.min(l)))).then_some([dx * k, dz * k])
    }

    /// Does the straight way there lead through water, with no enemy close by to hurry for? Then he keeps to the ways.
    pub(super) fn fords(&self, u: &Unit, to: (f32, f32)) -> bool {
        let (dx, dz) = (to.0 - u.pos[0], to.1 - u.pos[2]);
        let l = dx.hypot(dz).max(0.01);
        let n = (l.min(45.0) / 3.0).ceil() as u32;
        u.deck == NONE && (1..=n).any(|i| {
            let d = l.min(45.0) * i as f32 / n as f32 / l;
            self.terrain.wading(u.pos[0] + dx * d, u.pos[2] + dz * d)
        }) && self.coarse.nearest(1 - u.team as usize, u.pos[0], u.pos[2], 15.0, 1.0, |_, d| Some(d)) == NONE
    }

    /// A man's place that lies in water is drawn in towards `by` until it is dry.
    pub(super) fn dry(&self, p: (f32, f32), by: (f32, f32)) -> (f32, f32) {
        [0.0, 0.25, 0.5, 0.75, 1.0].iter().map(|k| (p.0 + (by.0 - p.0) * k, p.1 + (by.1 - p.1) * k)).find(|q| !self.terrain.wading(q.0, q.1)).unwrap_or(p)
    }

    /// Where men of a side begin and come in: all over their castle and the field before it, or in camps around their base.
    pub(super) fn homes(&self, team: u8) -> Vec<(f32, f32)> {
        if let Some((_, camps)) = self.camps.as_ref().filter(|c| c.0 == team) {
            return camps.clone();
        }
        let mut v = vec![];
        if let Some(c) = self.owners.iter().position(|o| *o == team) {
            // All inside: in the yards and behind the gates.
            v.extend(self.yards.get(c).into_iter().flatten().copied());
            v.extend(self.holes.iter().filter(|h| h.castle as usize == c && h.outer).map(|h| h.at));
        }
        if v.is_empty() {
            let b = self.base[team as usize];
            v = (0..7).filter_map(|k| {
                let (r, a) = (if k == 0 { 0.0 } else { 75.0 }, k as f32 * std::f32::consts::TAU / 6.0);
                self.footing((b.0 + a.sin() * r, b.1 + a.cos() * r))
            }).collect();
        }
        if v.is_empty() { vec![self.base[team as usize]] } else { v }
    }
}

impl Match {
    /// How a squad's comrades go about its goal. None: it is on a way of its own.
    pub(super) fn front(&self, s: &Squad) -> Option<&Front> {
        if s.to != 0 { None } else { self.fronts.get(s.team as usize * self.flags.len() + s.goal) }
    }
}

/// Where a horde will be when men from `from` reach it, half a minute ahead at most.
fn ahead_of(h: &Horde, from: (f32, f32)) -> (f32, f32) {
    let t = (off(h.at, from) / PACE * 0.5).min(30.0);
    (h.at.0 + h.go.0 * t, h.at.1 + h.go.1 * t)
}

fn along(t: &Terrain, flow: &Flow, from: [f32; 3], fits: impl Fn(&[f32; 3]) -> bool) -> (f32, f32) {
    let mut p = from;
    for _ in 0..1600 {
        if fits(&p) {
            break;
        }
        let v = t.follow(flow, &p);
        if v == [0.0; 2] {
            break;
        }
        (p[0], p[2]) = (p[0] + v[0] * 2.0, p[2] + v[1] * 2.0);
        p[1] = t.height(p[0], p[2]);
    }
    (p[0], p[2])
}

fn towards(a: (f32, f32), b: (f32, f32)) -> (f32, f32) {
    let l = (b.0 - a.0).hypot(b.1 - a.1).max(1.0);
    ((b.0 - a.0) / l, (b.1 - a.1) / l)
}

/// Up to `most` places of a castle's life, far from each other.
pub(super) fn yards(t: &Terrain, c: usize, most: usize) -> Vec<(f32, f32)> {
    let castle = &t.works.castles[c];
    let all: Vec<(f32, f32)> = t.works.places.iter().filter(|p| p.castle as usize == c && p.kind != 9 && (p.y - t.height(p.x, p.z)).abs() < 1.5 && !t.is_blocked(p.x, p.z)).map(|p| (p.x, p.z)).collect();
    let mut v: Vec<(f32, f32)> = vec![];
    while v.len() < most {
        let room = |p: &(f32, f32)| v.iter().chain([&castle.flag]).map(|q| off(*p, *q)).fold(f32::MAX, f32::min);
        match all.iter().copied().max_by(|a, b| room(a).total_cmp(&room(b))).filter(|p| room(p) > 22.0) {
            Some(p) => v.push(p),
            None => break,
        }
    }
    v
}

/// A gate or breach that a garrison can stand behind.
pub struct Hole {
    pub castle: u8,
    /// The opening itself, the place inside where the guards gather, and the direction outwards.
    pub pos: (f32, f32),
    pub at: (f32, f32),
    pub out: (f32, f32),
    /// Which gate it is; None: a breach.
    pub gate: Option<usize>,
    /// In the outer wall.
    pub outer: bool,
    /// Where attackers gather before it, and the open ground just outside.
    pub camp: (f32, f32),
    pub field: (f32, f32),
    pub flow: Flow,
}

/// All gates and breaches of a land with their ways. Slow, so it is done before the battle or beside it.
pub fn holes(t: &Terrain, broken: &[usize], base: [(f32, f32); 2]) -> Vec<Hole> {
    let gates = t.works.gates.iter().enumerate().map(|(k, g)| (g.castle, g.pos, g.out, Some(k)));
    let gaps = broken.iter().map(|k| {
        let p = &t.works.pieces[*k];
        let (sin, cos) = p.yaw.to_radians().sin_cos();
        (p.castle, p.pos, (sin, cos), None)
    });
    let all: Vec<(u8, [f32; 3], (f32, f32), Option<usize>)> = gates.chain(gaps).collect();
    // The ways to each are searched side by side: a fallen wall must be known in time, see MEND.
    std::thread::scope(|s| {
        let hands: Vec<_> = all.iter().map(|a| s.spawn(move || hole(t, *a, base))).collect();
        hands.into_iter().filter_map(|h| h.join().unwrap()).collect()
    })
}

fn hole(t: &Terrain, (castle, p, out, gate): (u8, [f32; 3], (f32, f32), Option<usize>), base: [(f32, f32); 2]) -> Option<Hole> {
    // The first open ground inside.
    let at = [9.0f32, 12.0, 15.0, 7.0].map(|d| (p[0] - out.0 * d, p[2] - out.1 * d)).into_iter()
        .find(|at| !t.is_blocked(at.0, at.1) && (t.height(at.0, at.1) - p[1]).abs() < 3.0)?;
    let c = &t.works.castles[castle as usize];
    let pos = (p[0], p[2]);
    let flow = t.flow_field(at, f32::MAX);
    // Seen from the base of the other side.
    let b = if off(base[0], c.centre) > off(base[1], c.centre) { base[0] } else { base[1] };
    let from = [b.0, t.height(b.0, b.1), b.1];
    let camp = along(t, &flow, from, |q| off((q[0], q[2]), pos) < CAMP + 8.0);
    let field = along(t, &flow, from, |q| off((q[0], q[2]), pos) < 42.0);
    Some(Hole { castle, pos, at, out, gate, outer: off(pos, c.centre) > c.half * 0.75, camp, field, flow })
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::land::world::Map;

    /// A battle as a log: MAP, MODE, RACE, ARMY, LEVEL, SECONDS, EVERY. Where the men of each task are, who turned back, who stands idle.
    #[test]
    #[ignore]
    fn march_log() {
        let var = |k: &str, d: &str| std::env::var(k).unwrap_or(d.into());
        let num = |k: &str, d: u32| var(k, "").parse().unwrap_or(d);
        let m = Map::of(&var("MAP", "L04"), num("SEED", 7), [0, num("RACE", 0)]);
        let mut s = Sim::new(m.terrain, m.bases);
        s.hold(&m.owners);
        (s.mode, s.level) = (num("MODE", 6) as u8, num("LEVEL", 3) as u8);
        s.lay_places(&m.flags);
        let n = num("ARMY", 300);
        s.start(&m.flags, [n; 2], &[0.27, 0.18, 0.15, 0.08, 0.10, 0.05, 0.03, 0.07, 0.02, 0.02, 0.005, 0.0, 0.025], [2 * n as i32; 2], 500.0);
        s.settle_people();
        println!("flags {:?}", m.flags.iter().map(|f| (f.0 as i32, f.1 as i32)).collect::<Vec<_>>());
        for h in &s.holes { println!("hole {:?} at {:?} outer {} camp {:?} field {:?}", h.gate, (h.pos.0 as i32, h.pos.1 as i32), h.outer, (h.camp.0 as i32, h.camp.1 as i32), (h.field.0 as i32, h.field.1 as i32)); }
        let mut idle = vec![0u32; s.units.len() * 4];
        let (mut best, mut back) = (std::collections::HashMap::new(), [0; 2]);
        let mut spent = vec![];
        while s.tick < 30 * num("SECONDS", 240) && s.game.as_ref().unwrap().winner < 0 {
            // In a real battle the ways are searched long before they are due.
            if s.ways.iter().any(|w| w.due() == s.tick + 1) { std::thread::sleep(std::time::Duration::from_millis(60)); }
            let t = std::time::Instant::now();
            s.step();
            spent.push(t.elapsed().as_secs_f32() * 1000.0);
            for (i, u) in s.units.iter().enumerate().filter(|(_, u)| u.alive && u.kind != u8::MAX) {
                if i >= idle.len() { continue }
                idle[i] = if u.target == NONE && u.post == NONE && u.vel[0].hypot(u.vel[1]) < 0.5 { idle[i] + 1 } else { 0 };
            }
            let g = s.game.as_ref().unwrap();
            // An attacker who was within 250 m of the enemy castle and goes 120 m away again has turned back.
            if s.tick % 30 == 0 {
                for (k, q) in g.squads.iter().enumerate().filter(|q| q.1.lead != 0) {
                    let u = &s.units[q.lead as usize - 1];
                    let Some(c) = s.owners.iter().position(|o| *o != q.team) else { continue };
                    let d = off((u.pos[0], u.pos[2]), s.terrain.works.castles[c].centre);
                    let e = best.entry((k, q.lead)).or_insert(d);
                    *e = e.min(d);
                    if *e < 250.0 && d > *e + 120.0 { back[q.team as usize] += 1; *e = d; println!("  {}s squad {k} of {} turned back, {}", s.tick / 30, q.team, TASKS[q.job as usize]); }
                }
            }
            if s.tick % (30 * num("EVERY", 20)) == 0 {
                let mut line = format!("{}s flags {:?} left {:?} gates {:?} breaches {} ladders {} kills {:?}", s.tick / 30, g.flags.iter().map(|f| f.owner).collect::<Vec<_>>(), g.pool, s.gates.iter().map(|g| g.hp as i32).collect::<Vec<_>>(), s.holes.iter().filter(|h| h.gate.is_none()).count(), s.ladders.len(), s.kills);
                for team in 0..2u8 {
                    let quiet = s.units.iter().enumerate().filter(|(i, u)| u.alive && u.team == team && idle.get(*i).is_some_and(|t| *t > 600)).count();
                    line += &format!("\n  {team}: idle {quiet}, knows {:?} |", g.eyes[team as usize].hordes.iter().take(4).map(|h| (h.n as i32, h.at.0 as i32, h.at.1 as i32)).collect::<Vec<_>>());
                    let mut by = std::collections::BTreeMap::<(u8, usize, u32, u32), (f32, f32, f32)>::new();
                    for u in s.units.iter().filter(|u| u.alive && u.team == team && u.squad != NONE) {
                        let q = &g.squads[u.squad as usize];
                        let e = by.entry((q.job, q.goal, if q.job == ATTACK { q.wing as u32 * 100 + q.entry } else if q.job == GARRISON { q.what } else { q.to }, q.to)).or_default();
                        *e = (e.0 + 1.0, e.1 + u.pos[0], e.2 + u.pos[2]);
                    }
                    for (k, v) in by { line += &format!(" {}{}.{}:{}@{:.0},{:.0}", TASKS[k.0 as usize], k.1, k.2 as i32, v.0, v.1 / v.0, v.2 / v.0); }
                }
                println!("{line}");
            }
            for e in s.events.drain(..).filter(|e| matches!(e.what, What::Order | What::Place)) {
                println!("  {}s {}", s.tick / 30, if matches!(e.what, What::Place) { format!("place {} to {}", e.a, e.b) } else { format!("team {}: {} {}", e.b, ["", "mass", "pincer", "feint", "hold", "raid", "bombard", "storm", "regroup", "sally", "keep", "stand", "hunt"][e.a as usize % 100], e.a as usize / 100) });
            }
        }
        // SHOT=<file>.ppm: the field from above at the end, two metres a pixel.
        if let Some(f) = std::env::var_os("SHOT") {
            let (w, t) = ((s.terrain.size / 2.0) as usize, &s.terrain);
            let mut px: Vec<[u8; 3]> = (0..w * w).map(|i| {
                let (x, z) = ((i % w) as f32 * 2.0 + 1.0, (i / w) as f32 * 2.0 + 1.0);
                let h = t.height(x, z);
                let light = (0.75 + 0.12 * (h - t.height((x - 4.0).max(0.0), (z - 4.0).max(0.0)))).clamp(0.35, 1.1) * if t.is_blocked(x, z) { 0.6 } else { 1.0 };
                (if h < crate::land::world::WATER { [50.0, 90.0, 140.0] } else { [105.0, 120.0, 85.0] }).map(|c: f32| (c * light) as u8)
            }).collect();
            let mut dot = |p: (f32, f32), r: i32, c: [u8; 3]| for dz in -r..=r { for dx in -r..=r {
                let (x, z) = ((p.0 / 2.0) as i32 + dx, (p.1 / 2.0) as i32 + dz);
                if x >= 0 && z >= 0 && x < w as i32 && z < w as i32 { px[z as usize * w + x as usize] = c }
            } };
            s.terrain.works.pieces.iter().filter(|p| siege::soft(p.id)).for_each(|p| dot((p.pos[0], p.pos[2]), 2, [190, 185, 170]));
            s.game.as_ref().unwrap().flags.iter().for_each(|f| dot(f.pos, 5, [250, 220, 60]));
            s.places.iter().for_each(|p| dot((p.pos[0], p.pos[2]), 4, [220, 120, 240]));
            s.units.iter().filter(|u| u.alive && !civil(u)).for_each(|u| dot((u.pos[0], u.pos[2]), if u.kind == BEAST { 3 } else { 1 }, [[90, 200, 255], [255, 80, 60]][u.team as usize]));
            std::fs::write(f, [format!("P6 {w} {w} 255\n").into_bytes(), px.concat()].concat()).unwrap();
        }
        spent.sort_by(|a, b| b.total_cmp(a));
        println!("winner {}, kills {:?}, turned back {back:?}, ways {}, ticks {:.1} ms, one of 100 {:.1} ms", s.game.as_ref().unwrap().winner, s.kills, s.ways.len(), spent.iter().sum::<f32>() / spent.len() as f32, spent[spent.len() / 100]);
    }

    #[test]
    fn commanders_use_many_plans() {
        // One siege alone may be a single long storm: on 2027-01-01 six of them had 2 to 13 orders. So they are judged together.
        let sieges = std::sync::atomic::AtomicUsize::new(0);
        let sum = &sieges;
        std::thread::scope(|scope| for (map, mode, race) in [("L01", 1, 0), ("L02", 1, 1), ("L03", 5, 0), ("L03", 5, 1), ("L03", 5, 2), ("L04", 6, 2)] {
            scope.spawn(move || {
                let m = Map::of(map, 7, [0, race]);
                let mut s = Sim::new(m.terrain, m.bases);
                s.hold(&m.owners);
                (s.mode, s.level) = (mode, 1);
                s.start(&m.flags, [150, 150], &[0.28, 0.18, 0.16, 0.08, 0.10, 0.05, 0.03, 0.07, 0.025, 0.02, 0.005], if mode == 5 { [750, 470] } else { [470, 470] }, 500.0);
                let mut log = vec![];
                let from = std::time::Instant::now();
                while s.tick < 30 * 600 && s.game.as_ref().unwrap().winner < 0 {
                    s.step();
                    // For a drawing: PLANS=<folder> writes where everybody is every ten seconds.
                    if let Some(f) = std::env::var_os("PLANS").filter(|_| s.tick % 300 == 0) {
                        let men: String = s.units.iter().filter(|u| u.alive).map(|u| format!("{} {} {:.0} {:.0} {}\n", u.team, u.kind, u.pos[0], u.pos[2], (u.deck != NONE) as u8)).collect();
                        let gates: String = s.gates.iter().zip(&s.terrain.works.gates).map(|(g, p)| format!("gate {:.0} {:.0} {}\n", p.pos[0], p.pos[2], (g.hp > 0.0) as u8)).collect();
                        let walls: String = s.terrain.works.pieces.iter().enumerate().filter(|(_, p)| siege::soft(p.id)).map(|(k, p)| format!("wall {:.0} {:.0} {}\n", p.pos[0], p.pos[2], (s.walls[k] > 0.0) as u8)).collect();
                        let engines: String = s.engines.iter().filter(|e| e.hp > 0.0).map(|e| format!("engine {:.0} {:.0} {}\n", e.pos[0], e.pos[2], e.kind)).collect();
                        let flags: String = s.game.as_ref().unwrap().flags.iter().map(|f| format!("flag {:.0} {:.0} {}\n", f.pos.0, f.pos.1, f.owner)).collect();
                        std::fs::write(std::path::Path::new(&f).join(format!("{map}_{race}_{}.txt", s.tick / 30)), gates + &walls + &engines + &flags + &men).unwrap();
                    }
                    for e in s.events.drain(..).filter(|e| matches!(e.what, What::Order)) {
                        log.push(format!("{}s:{}:{}{}", s.tick / 30, e.b as u32, ["", "mass", "pincer", "feint", "hold", "raid", "bombard", "storm", "regroup", "sally", "keep", "stand", "hunt"][e.a as usize % 100], e.a as usize / 100));
                    }
                }
                let g = s.game.as_ref().unwrap();
                println!("{map} mode {mode} race {race}: winner {} at {} s, kills {:?}, {:.2} ms a tick, broken {}\n   {}", g.winner, s.tick / 30, s.kills, from.elapsed().as_secs_f32() * 1000.0 / s.tick as f32, s.walls.iter().filter(|w| **w <= 0.0).count(), log.join(" "));
                // A siege for lives goes on much longer than these ten minutes.
                assert!(log.len() > if mode == 5 { 1 } else { 3 }, "{map} race {race}: {} orders", log.len());
                if mode == 5 { sum.fetch_add(log.len(), std::sync::atomic::Ordering::Relaxed); }
            });
        });
        let n = sieges.into_inner();
        assert!(n >= 10, "{n} orders in three sieges");
    }
}
