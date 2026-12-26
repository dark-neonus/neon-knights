//! Captains and their groups: men who march, wait and strike together, shields in front, spears behind them, bows at the back.
use super::*;

pub const CAPTAIN: u8 = 12;
/// The most men one captain leads.
const GROUP: usize = 40;
/// Metres from the captain: who is with him, who still follows him, who counts as his at all.
const WITH: f32 = 14.0;
const FOLLOW: f32 = 45.0;
const LOST: f32 = 60.0;
/// From here on the group breaks its order and charges.
pub(super) const BREAK: f32 = 12.0;
/// Pace of a shield wall under fire, m/s, and seconds a group falters without its captain and waits for stragglers.
const WALK: f32 = 2.4;
const WAVER: u32 = 5 * 30;
const WAIT: u32 = 10 * 30;
/// The captain's arrow and fireball: harm, and seconds between two fireballs.
const ARROW: f32 = 28.0;
const FIREBALL: f32 = 45.0;
pub(super) const SPELL: f32 = 14.0;

/// Who carries a shield.
pub fn bears(kind: u8) -> bool {
    matches!(kind, 1 | 4)
}

/// His place from front to back.
fn row_of(kind: u8) -> usize {
    match kind { 4 => 0, 1 => 1, k if DEFS[k as usize].ranged => 3, _ => 2 }
}

/// Men of every kind that go with captains: all who fight on foot, and half of those who shoot; the others man walls and keep apart.
pub(super) fn with_captains(counts: &[u32]) -> Vec<usize> {
    let caps = counts.get(CAPTAIN as usize).map_or(0, |n| *n as usize);
    let part = |k: usize, n: u32| match k { 0 | 1 | 4 | 5 => n as usize, 2 | 3 | 8 | 9 => n as usize / 2, _ => 0 };
    let all: usize = counts.iter().enumerate().map(|(k, n)| part(k, *n)).sum();
    let most = caps * GROUP;
    counts.iter().enumerate().map(|(k, n)| if all > most { part(k, *n) * most / all } else { part(k, *n) }).collect()
}

impl Sim {
    /// Twice a second: who leads, who has fallen behind, whether there is room for a line and an enemy to face.
    pub(super) fn lead(&mut self, m: &mut Match) {
        let mut leads = vec![0u32; m.squads.len()];
        for (i, u) in self.units.iter().enumerate().filter(|(_, u)| u.alive && u.kind == CAPTAIN && u.squad != NONE) {
            if leads[u.squad as usize] == 0 {
                leads[u.squad as usize] = i as u32 + 1;
            }
        }
        // All near him, those with him, those at grips with the enemy; the slowest; how many stand in each part of the line.
        let mut tally = vec![([0u32; 3], f32::MAX, [0u32; 4]); m.squads.len()];
        for (i, u) in self.units.iter().enumerate() {
            if !u.alive || u.squad == NONE || leads[u.squad as usize] == 0 || leads[u.squad as usize] == i as u32 + 1 {
                continue;
            }
            let far = dist2(&u.pos, &self.units[leads[u.squad as usize] as usize - 1].pos);
            if far > LOST * LOST || u.post != NONE || u.mount != 0 || u.crew != 0 {
                continue;
            }
            let t = &mut tally[u.squad as usize];
            t.0[0] += 1;
            t.0[1] += (far < WITH * WITH) as u32;
            t.0[2] += (u.target != NONE && dist2(&u.pos, &self.units[u.target as usize].pos) < BREAK * BREAK) as u32;
            t.1 = t.1.min(self.defs[u.team as usize][u.kind as usize].speed);
            t.2[row_of(u.kind)] += 1;
        }
        for (k, s) in m.squads.iter_mut().enumerate() {
            if leads[k] == 0 {
                if s.lead != 0 {
                    (s.lead, s.halt, s.shape, s.waver) = (0, false, false, self.tick + WAVER);
                }
                continue;
            }
            s.lead = leads[k];
            let c = &self.units[s.lead as usize - 1];
            let own = self.defs[c.team as usize][CAPTAIN as usize].speed;
            let (n, slowest, _) = tally[k];
            s.foe = self.coarse.nearest(1 - s.team as usize, c.pos[0], c.pos[2], LOST, 1.0, |_, d| Some(d));
            let foe = self.units.get(s.foe as usize).map(|t| (t.pos[0] - c.pos[0], t.pos[2] - c.pos[2]));
            let new = foe.unwrap_or((c.vel[0], c.vel[1]));
            let l = new.0.hypot(new.1);
            if l > 0.5 {
                let f = (s.face.0 + new.0 / l, s.face.1 + new.1 / l);
                let q = f.0.hypot(f.1);
                s.face = if q > 0.3 { (f.0 / q, f.1 / q) } else { (new.0 / l, new.1 / l) };
            }
            // On stairs, bridges, in gates and in castles everybody goes as he can.
            let (f, side) = (s.face, (s.face.1, -s.face.0));
            s.shape = c.deck == NONE && c.ladder == 0
                && !self.terrain.works.castles.iter().any(|w| (w.centre.0 - c.pos[0]).hypot(w.centre.1 - c.pos[2]) < w.half + 15.0)
                && [-5.0f32, 0.0, 5.0].iter().all(|a| [-3.0f32, 3.0, 8.0].iter().all(|d| !self.terrain.shut_for(CAPTAIN, c.pos[0] + f.0 * d + side.0 * a, c.pos[2] + f.1 * d + side.1 * a)));
            if n[2] * 6 > n[0] || foe.is_some_and(|p| p.0.hypot(p.1) < BREAK) {
                s.charge = self.tick + 4 * 30;
            }
            s.pace = if foe.is_some() && s.fire > self.tick { WALK } else { slowest.min(own) * 0.88 };
            let whole = n[1] * 10 >= n[0] * 7;
            s.halt = !whole && s.shape && s.wait < WAIT && s.charge <= self.tick;
            s.wait = if whole { 0 } else { s.wait + 15 };
        }
        // Everybody's place in the line.
        let mut taken = vec![[0u32; 4]; m.squads.len()];
        for i in 0..self.units.len() {
            let u = &self.units[i];
            if !u.alive || u.squad == NONE || leads[u.squad as usize] == 0 || leads[u.squad as usize] == i as u32 + 1 || u.post != NONE || u.mount != 0 || u.crew != 0 {
                continue;
            }
            let (k, row) = (u.squad as usize, row_of(u.kind));
            if dist2(&u.pos, &self.units[leads[k] as usize - 1].pos) > LOST * LOST {
                continue;
            }
            let all = tally[k].0[0];
            let wide = ((all as f32 * 2.5).sqrt().ceil() as u32).clamp(3, 12);
            let n = tally[k].2[..row].iter().sum::<u32>() + taken[k][row];
            taken[k][row] += 1;
            let (line, at) = (n / wide, n % wide);
            // The last line stands in the middle too.
            let full = wide.min(all - line * wide);
            let mut across = (at as f32 - (full - 1) as f32 * 0.5) * 1.15;
            if line == 2 {
                across += if across < 0.0 { -0.6 } else { 0.6 }; // room for the captain
            }
            self.units[i].place = [across, 2.6 - 1.3 * line as f32];
        }
    }

    /// The group a man keeps order in, if there is room and time for order.
    pub(super) fn group(&self, u: &Unit) -> Option<&Squad> {
        let s = self.game.as_ref()?.squads.get(u.squad as usize)?;
        let c = self.units.get((s.lead as usize).checked_sub(1)?)?;
        (s.shape && s.charge <= self.tick && c.alive && u.post == NONE && u.deck == NONE && u.crew == 0 && u.mount == 0 && dist2(&c.pos, &u.pos) < FOLLOW * FOLLOW).then_some(s)
    }

    /// Way to his place beside the captain. None: along the common way.
    pub(super) fn beside(&self, u: &Unit, s: &Squad) -> Option<[f32; 2]> {
        let c = &self.units[s.lead as usize - 1];
        let (f, side) = (s.face, (s.face.1, -s.face.0));
        // A little ahead of where the captain is now, or the line trails behind him.
        let at = (c.pos[0] + c.vel[0] * 0.4 + f.0 * u.place[1] + side.0 * u.place[0], c.pos[2] + c.vel[1] * 0.4 + f.1 * u.place[1] + side.1 * u.place[0]);
        if (at.0 - u.pos[0]).hypot(at.1 - u.pos[2]) < 0.35 {
            return Some([0.0; 2]);
        }
        self.straight(u, at, f32::MAX)
    }

    /// The captain's own way: he waits for stragglers, and leads the line at the nearest enemy.
    pub(super) fn ahead(&self, u: &Unit, s: &Squad, sight: f32) -> Option<[f32; 2]> {
        if s.halt {
            return Some([0.0; 2]);
        }
        let t = self.units.get(s.foe as usize).filter(|t| t.alive && dist2(&t.pos, &u.pos) < sight * sight)?;
        if !clear(&self.terrain, &u.pos, &t.pos, &DEFS[CAPTAIN as usize], CAPTAIN, &self.shut[u.team as usize]) {
            return None;
        }
        self.straight(u, (t.pos[0], t.pos[2]), sight)
    }

    /// Captains whose men stand in line before an enemy, and where they face.
    pub fn lines(&self, team: u8) -> Vec<([f32; 3], (f32, f32))> {
        let squads = self.game.iter().flat_map(|m| &m.squads);
        squads.filter(|s| s.team == team && s.lead != 0 && s.shape && s.foe != NONE && s.charge <= self.tick).map(|s| (self.units[s.lead as usize - 1].pos, s.face)).collect()
    }

    /// Whom a captain shoots at from afar.
    pub(super) fn far_foe(&self, u: &Unit) -> u32 {
        let id = self.coarse.nearest(1 - u.team as usize, u.pos[0], u.pos[2], 65.0, 1.0, |o, d| (d < 100.0 || !self.terrain.hides(o.x, o.z)).then_some(d));
        if self.units.get(id as usize).is_some_and(|t| clear(&self.terrain, &u.pos, &t.pos, &DEFS[2], 2, &self.shut[u.team as usize])) { id } else { NONE }
    }

    /// Do many enemies stand close together there?
    pub(super) fn dense(&self, at: &Unit) -> bool {
        let mut n = 0;
        self.fine.each(at.pos[0], at.pos[2], SMALL, |j| n += (self.units[j].alive && self.units[j].team == at.team && dist2(&self.units[j].pos, &at.pos) < SMALL * SMALL) as u32);
        n >= 6
    }

    /// A captain's arrow, or his fireball.
    pub(super) fn loose(&mut self, i: u32, to: u32, arm: u8) {
        let (mut u, t) = (self.units[i as usize], self.units[to as usize]);
        u.kind = if arm == 2 { FIRE_MAGE } else { 2 };
        let def = UnitDef { damage: if arm == 2 { FIREBALL } else { ARROW }, ..self.defs[u.team as usize][CAPTAIN as usize] };
        self.shoot(&u, &t, &def, i);
        self.warn(to, &u);
        self.tell(if arm == 2 { What::Cast } else { What::Shoot }, u.pos, u.kind as f32, u.team as f32);
    }

    /// Something flies at him: he lifts his shield, and his comrades look out for a while.
    pub(super) fn warn(&mut self, to: u32, from: &Unit) {
        let guard = self.skill(1 - from.team).guard;
        let t = &mut self.units[to as usize];
        let time = (dist2(&t.pos, &from.pos).sqrt() / missile(from.kind)).min(2.0);
        if bears(t.kind) && t.strike < 0.0 && t.stun <= 0.0 && time > 0.2 && ((t.seed ^ self.tick) % 100) as f32 <= 80.0 * guard {
            t.guard = t.guard.max(time + 0.3);
        }
        let squad = t.squad;
        self.alarm(squad);
    }

    pub(super) fn alarm(&mut self, squad: u32) {
        if let Some(s) = self.game.as_mut().and_then(|m| m.squads.get_mut(squad as usize)) {
            s.fire = self.tick + 4 * 30;
        }
    }
}
