//! Captains and their groups: men who march, wait and strike together, shields in front, spears behind them, bows at the back.
use super::*;

pub const CAPTAIN: u8 = 12;
/// The most men one captain leads.
const GROUP: usize = 40;
/// Metres from the captain: who is with him, who still follows him, who counts as his at all.
const WITH: f32 = 22.0;
const FOLLOW: f32 = 45.0;
const LOST: f32 = 60.0;
/// From here on the group breaks its order and charges.
pub(super) const BREAK: f32 = 12.0;
/// Pace of a shield wall under fire, m/s, and seconds a group falters without its captain and waits for stragglers.
const WALK: f32 = 2.4;
const WAVER: u32 = 5 * 30;
const WAIT: u32 = 6 * 30;
/// The captain's arrow and fireball: harm, and seconds between two fireballs.
const ARROW: f32 = 28.0;
const FIREBALL: f32 = 45.0;
pub(super) const SPELL: f32 = 14.0;

/// Shapes of a group: a loose crowd on the march, the shield wall, wide apart under magic and before beasts, an open line to attack.
const CROWD: u8 = 0;
pub(super) const WALL: u8 = 1;
const WIDE: u8 = 2;
const OPEN: u8 = 3;
/// Straight ranks of a battle line.
const LINE: u8 = 4;

// The battle line: groups close to each other that see the enemy dress their ranks, go at him together, hold when they clash, and only then break up into a melee.
/// Metres at which they form it, from captain to captain, and before the enemy where everybody follows his own captain again.
const SEEN: f32 = 95.0;
const NEXT: f32 = 60.0;
const LOOSED: f32 = 24.0;
/// So few enemies are no reason for a line.
const FEW: u32 = 10;
/// The most groups of one line, and seconds until it goes on without the late ones.
const HOST: usize = 8;
const DRESS: u32 = 7 * 30;
/// How long ranks with enough shields hold in the clash, how fast they push, and how far a man in them steps out to strike.
const PRESS: u32 = 14 * 30;
const PUSH: f32 = 1.6;
pub(super) const STEP: f32 = 5.5;
/// Seconds riders have to get around, and until they try it again.
const RIDE: u32 = 16 * 30;
const RIDE_REST: u32 = 22 * 30;

/// The hero's orders to the groups within reach of his voice, and the seconds they last.
const FOLLOW_ME: u8 = 1;
const CHARGE: u8 = 3;
pub(super) const VOLLEY: u8 = 4;
pub(super) const HEARD: f32 = 60.0;
const BID: [u32; 4] = [60, 60, 15, 15];
/// Seconds the bowmen shoot at the enemy's hero once he is pointed out, and how far off the view may be, in radians and metres.
const HUNT: u32 = 25;
const POINT: (f32, f32) = (0.05, 2.0);
/// Metres from him to which their captain leads them, and beyond which he does.
const NEAR: (f32, f32) = (38.0, 45.0);

/// Metres between pikemen in a closed wall: the drawn width of their shields (people, elves, dead), so that the edges touch.
pub(super) const PIKE_GAP: [f32; 3] = [0.85, 0.62, 0.7];

/// Men side by side in a battle line.
fn abreast(all: u32) -> u32 {
    ((all as f32 * 4.5).sqrt().ceil() as u32).clamp(4, 14)
}

/// A lasting whim of a man, band or group, 0 to 1.
pub(super) fn luck(n: u32) -> f32 {
    let h = (n ^ 0x5bd1).wrapping_mul(0x9E37_79B1);
    ((h ^ (h >> 15)).wrapping_mul(0x2C1B_3C6D) >> 16) as f32 / 65536.0
}

/// The kind he counts as, on foot or mounted.
pub fn named(kind: u8) -> u8 {
    if kind == MOUNTED { CAPTAIN } else { kind }
}

/// How fast he goes in a column, so that the shields come to its head.
pub(super) fn haste(kind: u8) -> f32 {
    [1.0, 1.0, 0.97, 0.88, 0.82][row_of(kind)]
}

/// Who carries a shield.
pub fn bears(kind: u8) -> bool {
    matches!(kind, 1 | 4 | PIKEMAN)
}

/// Great soldiers, mages and priests: they have no squads of their own, one or two go with each ordinary one.
pub(super) fn special(kind: u8) -> bool {
    matches!(kind, 5 | 6 | FIRE_MAGE | ICE_MAGE | SUMMONER)
}

/// Metres kept between two of the same special kind.
const APART: f32 = 6.0;

/// His place from front to back.
fn row_of(kind: u8) -> usize {
    match kind { PIKEMAN => 0, 4 => 1, 1 => 2, k if DEFS[k as usize].ranged => 4, _ => 3 }
}

/// Men of every kind that go with captains: about two of three, fewer of the light and of those who shoot; the others roam, or man walls.
pub(super) fn with_captains(counts: &[u32]) -> Vec<usize> {
    let caps = counts.get(CAPTAIN as usize).map_or(0, |n| *n as usize);
    let part = |k: usize, n: u32| match k as u8 { 1 | 4 | PIKEMAN => n as usize * 5 / 6, 0 | 5 => n as usize * 3 / 5, 2 | 3 | 8 | 9 => n as usize * 2 / 5, _ => 0 };
    let all: usize = counts.iter().enumerate().map(|(k, n)| part(k, *n)).sum();
    let most = caps * GROUP;
    counts.iter().enumerate().map(|(k, n)| if all > most { part(k, *n) * most / all } else { part(k, *n) }).collect()
}

impl Sim {
    /// Twice a second: who leads, who has fallen behind, whether there is room for a line and an enemy to face.
    pub(super) fn lead(&mut self, m: &mut Match) {
        let mut leads = vec![0u32; m.squads.len()];
        for (i, u) in self.units.iter().enumerate().filter(|(_, u)| u.alive && named(u.kind) == CAPTAIN && u.squad != NONE) {
            if leads[u.squad as usize] == 0 {
                leads[u.squad as usize] = i as u32 + 1;
            }
        }
        // All near him, those with him, those at grips with the enemy; the slowest; how many stand in each part of the line.
        let mut tally = vec![([0u32; 3], f32::MAX, [0u32; 7]); m.squads.len()];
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
            t.2[if self.spread(u.kind) { 5 + DEFS[u.kind as usize].ranged as usize } else { row_of(u.kind) }] += 1;
        }
        let (mut saddle, mut calls) = (vec![], vec![]);
        let mut seen = vec![(f32::MAX, (0.0f32, 0.0f32)); m.squads.len()];
        for (k, s) in m.squads.iter_mut().enumerate() {
            if leads[k] == 0 {
                if s.lead != 0 {
                    (s.lead, s.halt, s.shape, s.waver) = (0, false, false, self.tick + WAVER);
                    (s.line, s.lined, s.spot, s.press) = (false, 0, (0.0, 0.0), 0);
                }
                continue;
            }
            s.lead = leads[k];
            let c = &self.units[s.lead as usize - 1];
            let own = self.defs[c.team as usize][CAPTAIN as usize].speed;
            let (n, slowest, _) = tally[k];
            s.foe = self.coarse.nearest(1 - s.team as usize, c.pos[0], c.pos[2], SEEN, 1.0, |_, d| Some(d));
            if let Some(t) = self.units.get(s.foe as usize) {
                let (dx, dz) = (t.pos[0] - c.pos[0], t.pos[2] - c.pos[2]);
                let l = dx.hypot(dz).max(0.1);
                seen[k] = (l, (dx / l, dz / l));
                if l > LOST {
                    s.foe = NONE;
                }
            }
            let foe = self.units.get(s.foe as usize).map(|t| (t.pos[0] - c.pos[0], t.pos[2] - c.pos[2]));
            let new = foe.unwrap_or((c.vel[0], c.vel[1]));
            let l = new.0.hypot(new.1);
            if l > 0.5 && !s.line {
                let f = (s.face.0 + new.0 / l, s.face.1 + new.1 / l);
                let q = f.0.hypot(f.1);
                s.face = if q > 0.3 { (f.0 / q, f.1 / q) } else { (new.0 / l, new.1 / l) };
            }
            // On stairs, bridges, in gates and in castles everybody goes as he can.
            let (f, side) = (s.face, (s.face.1, -s.face.0));
            let castle = |more: f32| self.terrain.works.castles.iter().any(|w| (w.centre.0 - c.pos[0]).hypot(w.centre.1 - c.pos[2]) < w.half + more);
            let room = |wide: f32| [-wide, 0.0, wide].iter().all(|a| [-3.0f32, 3.0, 8.0].iter().all(|d| !self.terrain.shut_for(c.kind, c.pos[0] + f.0 * d + side.0 * a, c.pos[2] + f.1 * d + side.1 * a)));
            // With a few pikemen and an enemy coming they close their shields, also in a gate or a breach, where there is less room.
            let pikes = tally[k].2[0] >= 4 && seen[k].0 < 60.0 && s.foe != NONE;
            s.shape = c.deck == NONE && c.ladder == 0 && (!castle(15.0) && room(5.0) || pikes && room(2.0));
            if seen[k].0 > 30.0 {
                s.press = 0;
            }
            if n[2] * 6 > n[0] || foe.is_some_and(|p| p.0.hypot(p.1) < BREAK) {
                let shields: u32 = tally[k].2[..3].iter().sum();
                if s.press == 0 && s.line && s.charge <= self.tick && shields * 4 >= n[0] && n[1] >= 10 {
                    s.press = self.tick;
                }
                if s.press == 0 || self.tick > s.press + PRESS || n[1] < 8 {
                    if s.line && s.charge <= self.tick {
                        calls.push((c.pos, -1.0, s.team)); // at them!
                    }
                    s.charge = self.tick + 4 * 30;
                }
            }
            let press = s.press != 0 && s.charge <= self.tick;
            s.pace = if press { PUSH } else if s.line { slowest.min(own) * 0.75 } else if foe.is_some() && s.fire > self.tick { WALK } else { slowest.min(own) * (0.76 + 0.14 * luck(k as u32)) };
            let away = foe.map_or(f32::MAX, |p| p.0.hypot(p.1));
            let front = if s.to != 0 { None } else { m.fronts.get(s.team as usize * m.flags.len() + s.goal) }.map_or(MARCH, |q| q.stage);
            let holds = m.flags.get(s.goal).is_some_and(|f| f.owner == s.team as i8 && (f.pos.0 - c.pos[0]).hypot(f.pos.1 - c.pos[2]) < 14.0);
            let beast = self.beasts.iter().any(|b| self.units[*b as usize].team != s.team && dist2(&self.units[*b as usize].pos, &c.pos) < 45.0 * 45.0);
            s.form = if s.magic > self.tick || beast { WIDE } else if press || s.fire > self.tick || foe.is_some() && (holds || front == FORM) { WALL } else if pikes { WALL } else if s.line { LINE } else if away < 40.0 { OPEN } else { CROWD };
            // Some groups strike from two sides.
            s.split = matches!(s.form, OPEN | CROWD) && away < LOST && luck(k as u32 + s.goal as u32 * 97) < 0.4;
            // Every second captain rides where there is room; at castles and on walls he goes on foot.
            let afoot = c.deck != NONE || c.ladder != 0 || c.post != NONE || c.crew != 0 || c.mount != 0 || castle(30.0);
            s.calm = if s.shape && !afoot && foe.is_none_or(|p| p.0.hypot(p.1) > 25.0) { s.calm + 1 } else { 0 };
            if s.lead - 1 != self.player.id && c.strike < 0.0 && (c.kind == MOUNTED && afoot || c.kind == CAPTAIN && s.calm > 4 && luck(c.seed) < 0.5) {
                saddle.push(s.lead as usize - 1);
            }
            let whole = n[1] * 10 >= n[0] * 7;
            s.halt = !whole && s.shape && !s.line && s.wait < WAIT && s.charge <= self.tick;
            s.wait = if whole { 0 } else { s.wait + 15 };
        }
        self.form_lines(m, &tally.iter().map(|t| t.0[0]).collect::<Vec<_>>(), &seen, &mut calls);
        self.obey(m);
        for (p, a, team) in calls {
            self.tell(What::Cry, p, a, team as f32);
        }
        for i in saddle {
            let u = &mut self.units[i];
            u.kind = if u.kind == CAPTAIN { MOUNTED } else { CAPTAIN };
            (u.anim, u.anim_t, u.arm, u.bow) = (ANIM_IDLE, 0.0, 0, 0.0);
        }
        // Everybody's place in the line.
        let mut taken = vec![[0u32; 7]; m.squads.len()];
        for i in 0..self.units.len() {
            let u = &self.units[i];
            if !u.alive || u.squad == NONE || leads[u.squad as usize] == 0 || leads[u.squad as usize] == i as u32 + 1 || u.post != NONE || u.mount != 0 || u.crew != 0 {
                continue;
            }
            let (k, row) = (u.squad as usize, row_of(u.kind));
            if dist2(&u.pos, &self.units[leads[k] as usize - 1].pos) > LOST * LOST {
                continue;
            }
            let all = tally[k].2[..5].iter().sum::<u32>().max(1);
            let (s, whim) = (&m.squads[k], luck(k as u32 + 500));
            // Men abreast, metres between them to the side and in depth, and how uneven it is.
            let block = ((all as f32 * 2.5).sqrt().ceil() as u32).clamp(3, 12);
            let (wide, gap, uneven) = match s.form {
                WALL => ((if s.line { abreast(all) } else { block }).max(tally[k].2[0].min(14)), [1.15, 1.3], 0.0),
                LINE => (abreast(all), [1.3, 1.5], 0.12),
                WIDE => (block, [3.4, 4.0], 1.4),
                OPEN => (block + 2, [1.7 + 0.8 * whim, 2.2], 0.7),
                _ => (3 + (whim * 5.0) as u32, [2.2 + 1.6 * luck(k as u32 + 900), 2.4 + whim], 1.6),
            };
            if self.spread(u.kind) {
                // Paladins at the front, mages and priests behind the last line, far from each other.
                let back = DEFS[u.kind as usize].ranged;
                let (slot, ranks) = (5 + back as usize, matches!(s.form, WALL | LINE));
                let front = if ranks { 2.6 } else { (all.div_ceil(wide) - 1) as f32 * 0.5 * gap[1] };
                let mut across = (taken[k][slot] as f32 - (tally[k].2[slot] - 1) as f32 * 0.5) * (APART + 1.0);
                taken[k][slot] += 1;
                let deep = if back { front - gap[1] * all.div_ceil(wide) as f32 - if s.form == OPEN { 4.0 } else { 1.5 } } else { front };
                if s.split && !back {
                    across += if across < 0.0 { -13.0 } else { 13.0 };
                }
                let old = u.place;
                self.units[i].place = [old[0] + (across - old[0]) * 0.3, old[1] + (deep - old[1]) * 0.3];
                continue;
            }
            let n = tally[k].2[..row].iter().sum::<u32>() + taken[k][row];
            taken[k][row] += 1;
            let (line, at) = (n / wide, n % wide);
            // The last line stands in the middle too.
            let full = wide.min(all - line * wide);
            // A line that begins with pikemen closes its shields.
            let close = if s.form == WALL && line * wide < tally[k].2[0] { PIKE_GAP[self.races[s.team as usize] as usize % 3] } else { gap[0] };
            // Pikemen close up in the middle of the wall, the others stand at both its ends.
            let pikes = tally[k].2[0].saturating_sub(line * wide).min(full);
            let flank = (full - pikes) / 2;
            let at = if s.form != WALL || pikes == 0 || at >= pikes + flank { at } else if at < pikes { at + flank } else { at - pikes };
            let mut across = (at as f32 - (full - 1) as f32 * 0.5) * close;
            let ranks = matches!(s.form, WALL | LINE);
            if line == 2 && ranks {
                across += if across < 0.0 { -0.6 } else { 0.6 }; // room for the captain
            }
            // The wall stands before the captain; otherwise he goes in the midst.
            let mut deep = if ranks { 2.6 } else { (all.div_ceil(wide) - 1) as f32 * 0.5 * gap[1] } - gap[1] * line as f32;
            across += (luck(u.seed) - 0.5) * 2.0 * uneven;
            deep += (luck(u.seed + 1) - 0.5) * 2.0 * uneven;
            if s.split && row < 4 {
                across += if u.seed % 2 == 0 { -13.0 } else { 13.0 };
            } else if row == 4 && s.line && ranks {
                deep -= 4.0;
            } else if row == 4 && s.form == OPEN {
                deep -= 7.0;
            }
            // He goes over to a new place little by little.
            let old = u.place;
            self.units[i].place = [old[0] + (across - old[0]) * 0.3, old[1] + (deep - old[1]) * 0.3];
        }
    }

    /// The hero orders the groups around him: 1 follow me, 2 hold the line here, 3 charge, 4 shoot where I look. How many heard him.
    pub fn hero_order(&mut self, bid: u8) -> u32 {
        let Some(h) = self.units.get(self.player.id as usize).filter(|h| h.kind == HERO).copied() else { return 0 };
        let Some(mut m) = self.game.take().filter(|_| (1..=4).contains(&bid)) else { return 0 };
        // The first ground along his view, or far ahead.
        let (pitch, mut mark) = (self.player.input.pitch, (h.pos[0], h.pos[2]));
        for d in (2..=80).step_by(2).map(|d| d as f32) {
            mark = (h.pos[0] + h.yaw.sin() * d, h.pos[2] + h.yaw.cos() * d);
            if h.pos[1] + 1.6 + pitch.tan() * d <= self.terrain.height(mark.0, mark.1) {
                break;
            }
        }
        let prey = if bid == VOLLEY { self.pointed(&h, pitch) } else { NONE };
        if prey != NONE {
            mark = (self.units[prey as usize].pos[0], self.units[prey as usize].pos[2]);
        }
        let near: Vec<usize> = (0..m.squads.len()).filter(|k| {
            let s = &m.squads[*k];
            s.team == 0 && s.lead != 0 && s.lead - 1 != self.player.id && dist2(&self.units[s.lead as usize - 1].pos, &h.pos) < HEARD * HEARD
        }).collect();
        for (n, &k) in near.iter().enumerate() {
            let s = &mut m.squads[k];
            let c = self.units[s.lead as usize - 1].pos;
            // Side by side across his view; bowmen told to shoot stay where they are.
            let x = (n as f32 - (near.len() - 1) as f32 * 0.5) * 14.0;
            s.spot = if bid == VOLLEY { (c[0], c[2]) } else { (h.pos[0] + h.yaw.cos() * x, h.pos[2] - h.yaw.sin() * x) };
            (s.bid, s.until, s.mark, s.face, s.charge) = (bid, self.tick + BID[bid as usize - 1] * 30, mark, (h.yaw.sin(), h.yaw.cos()), 0);
            s.prey = 0;
            if prey != NONE {
                (s.prey, s.until) = (prey + 1, self.tick + HUNT * 30);
            }
            self.tell(What::Cry, c, -1.0, 0.0);
        }
        m.prey = if prey == NONE { (0, 0) } else { (prey + 1, self.tick + HUNT * 30) };
        self.obey(&mut m);
        self.game = Some(m);
        let alone = self.units.iter().filter(|u| prey != NONE && u.alive && u.team == 0 && DEFS[u.kind as usize].ranged && dist2(&u.pos, &h.pos) < HEARD * HEARD).count();
        near.len().max(alone) as u32
    }

    /// The enemy's hero, if the player looks at him.
    fn pointed(&self, h: &Unit, pitch: f32) -> u32 {
        let id = self.magic.heroes[1].id;
        let Some(t) = self.units.get(id as usize).filter(|t| t.alive && self.champion(id as usize)) else { return NONE };
        let (dx, dy, dz) = (t.pos[0] - h.pos[0], t.pos[1] - h.pos[1] - 0.6, t.pos[2] - h.pos[2]);
        let l = dx.hypot(dz).max(0.1);
        let aside = (dx * h.yaw.cos() - dz * h.yaw.sin()).abs();
        let over = (dy - pitch.tan() * l).abs();
        let most = POINT.1 + POINT.0 * l;
        if dx * h.yaw.sin() + dz * h.yaw.cos() > 0.0 && aside < most && over < most && self.sees(&self.terrain, h, t, &DEFS[HERO as usize], HERO) { id } else { NONE }
    }

    /// The enemy's hero while the bowmen are told to shoot at him, or NONE.
    pub fn hunted(&self) -> u32 {
        let Some(m) = self.game.as_ref().filter(|m| m.prey.0 != 0 && self.tick < m.prey.1) else { return NONE };
        let k = m.prey.0 - 1;
        let hears = self.units.get(self.player.id as usize).is_some_and(|h| h.alive && h.kind == HERO);
        if hears && self.units.get(k as usize).is_some_and(|t| t.alive) && self.champion(k as usize) { k } else { NONE }
    }

    /// Keeps the groups to the hero's orders until they run out or he falls, then their captains decide again.
    fn obey(&self, m: &mut Match) {
        let hero = self.units.get(self.player.id as usize).filter(|h| h.kind == HERO);
        let (mut n, mut lost) = (0, [None; 2]);
        for s in m.squads.iter_mut().filter(|s| s.bid != 0) {
            let Some(h) = hero.filter(|_| s.lead != 0 && self.tick < s.until) else {
                (s.bid, s.prey, s.spot, s.charge) = (0, 0, (0.0, 0.0), 0);
                continue;
            };
            if s.prey != 0 {
                // They keep aiming at him as he goes; once he falls it is over.
                match self.units.get(s.prey as usize - 1).filter(|t| t.alive && self.champion(s.prey as usize - 1)) {
                    Some(t) => {
                        s.mark = (t.pos[0], t.pos[2]);
                        // Too far for their bows: they come nearer, no more than they must.
                        let c = self.units[s.lead as usize - 1].pos;
                        let d = (c[0] - s.mark.0, c[2] - s.mark.1);
                        let l = d.0.hypot(d.1);
                        if l > NEAR.1 {
                            s.spot = self.dry((s.mark.0 + d.0 / l * NEAR.0, s.mark.1 + d.1 / l * NEAR.0), (c[0], c[2]));
                        }
                    }
                    None => (s.prey, s.until) = (0, self.tick),
                }
            }
            (s.line, s.lined, s.press, s.split, s.halt) = (false, 0, 0, false, false);
            (s.charge, s.pace) = (if s.bid == CHARGE { s.until } else { 0 }, 9.0);
            s.form = match s.bid { FOLLOW_ME => CROWD, CHARGE => OPEN, _ => WALL };
            if s.bid == FOLLOW_ME {
                // Behind him, side by side.
                let (sin, cos) = h.yaw.sin_cos();
                let x = if n % 2 == 0 { n as f32 } else { -(n as f32 + 1.0) } * 6.0;
                (s.face, s.spot) = ((sin, cos), (h.pos[0] - sin * 8.0 + cos * x, h.pos[2] - cos * 8.0 - sin * x));
                n += 1;
            }
            if let (k @ (FOLLOW_ME | CHARGE), Some(c)) = (s.bid, self.units.get(s.lead as usize - 1)) {
                let to = if k == CHARGE { s.mark } else { s.spot };
                if self.straight(c, to, f32::MAX).is_none() {
                    lost[(k == CHARGE) as usize] = Some(if k == CHARGE { to } else { (h.pos[0], h.pos[2]) });
                }
            }
        }
        // Somebody cannot go straight there: the way for all of them, a new one once the hero is elsewhere.
        for (road, to) in m.roads.iter_mut().zip(lost) {
            let Some(to) = to else { continue };
            if road.as_ref().is_none_or(|r| eyes::off(r.1, to) > 12.0) {
                *road = Some((Arc::new(self.terrain.flow_field(to, 300.0)), to));
            }
        }
    }

    /// Way to where the hero wants them, even with no room for order.
    pub(super) fn bound(&self, u: &Unit, s: &Squad) -> Option<[f32; 2]> {
        let to = match s.bid { FOLLOW_ME => s.spot, CHARGE => s.mark, _ => return None };
        let (dx, dz) = (to.0 - u.pos[0], to.1 - u.pos[2]);
        let l = dx.hypot(dz);
        if l < 5.0 {
            return Some([0.0; 2]);
        }
        let road = || {
            let (flow, end) = self.game.as_ref()?.roads[(s.bid == CHARGE) as usize].as_ref()?;
            Some(self.terrain.follow(flow, &u.pos)).filter(|v| *v != [0.0; 2] && eyes::off(*end, to) < 30.0)
        };
        Some(self.straight(u, to, f32::MAX).or_else(road).unwrap_or([dx / l, dz / l]))
    }

    /// Groups near each other before an enemy become one line: each captain gets his place in it, the line goes on once it is straight.
    /// Riders near it go around the enemy's flank.
    fn form_lines(&self, m: &mut Match, men: &[u32], seen: &[(f32, (f32, f32))], calls: &mut Vec<([f32; 3], f32, u8)>) {
        let at = |s: &Squad| { let p = self.units[s.lead as usize - 1].pos; (p[0], p[2]) };
        let fit: Vec<usize> = (0..m.squads.len()).filter(|k| {
            let s = &m.squads[*k];
            if s.bid != 0 || s.lead == 0 || s.lead - 1 == self.player.id || !s.shape || s.form == WIDE || men[*k] < 8 || seen[*k].0 >= SEEN {
                return false;
            }
            // Only before a horde, and with open ground up to it: no river, no rocks.
            let (c, (l, d)) = (self.units[s.lead as usize - 1].pos, seen[*k]);
            let p = (c[0] + d.0 * l, c[2] + d.1 * l);
            self.around(p.0, p.1, 30.0)[1 - s.team as usize] >= FEW && clear(&self.terrain, &c, &[p.0, self.terrain.height(p.0, p.1), p.1], &DEFS[CAPTAIN as usize], CAPTAIN, &self.shut[s.team as usize], false)
        }).collect();
        let mut free = vec![false; m.squads.len()];
        fit.iter().for_each(|k| free[*k] = true);
        for (k, s) in m.squads.iter_mut().enumerate() {
            s.spot = (0.0, 0.0);
            s.line = free[k];
            if !s.line {
                s.lined = 0;
            }
        }
        // Team, middle, direction, half its width, metres to the enemy.
        let mut lines: Vec<(u8, (f32, f32), (f32, f32), f32, f32)> = vec![];
        for &first in &fit {
            if !std::mem::take(&mut free[first]) {
                continue;
            }
            let (team, mut host, mut next) = (m.squads[first].team, vec![first], 0);
            while next < host.len() {
                let p = at(&m.squads[host[next]]);
                for &k in &fit {
                    if host.len() < HOST && free[k] && m.squads[k].team == team && eyes::off(p, at(&m.squads[k])) < NEXT {
                        free[k] = false;
                        host.push(k);
                    }
                }
                next += 1;
            }
            let n = host.len() as f32;
            let sum = host.iter().fold((0.0, 0.0, 0.0, 0.0), |a, k| { let (p, d) = (at(&m.squads[*k]), seen[*k].1); (a.0 + p.0 / n, a.1 + p.1 / n, a.2 + d.0, a.3 + d.1) });
            let l = sum.2.hypot(sum.3);
            // It turns slowly, or it would swing round with every enemy who comes near.
            let sum = host.iter().filter(|k| m.squads[**k].lined != 0).fold(sum, |a, k| { let f = m.squads[*k].face; (a.0, a.1, a.2 + f.0 * 5.0, a.3 + f.1 * 5.0) });
            let (alone, l) = (l < 0.4 * n, sum.2.hypot(sum.3).max(0.01));
            if alone {
                continue; // enemies all around: every group for itself
            }
            let (mid, f) = ((sum.0, sum.1), (sum.2 / l, sum.3 / l));
            let side = (f.1, -f.0);
            let along = |p: (f32, f32), v: (f32, f32)| (p.0 - mid.0) * v.0 + (p.1 - mid.1) * v.1;
            host.sort_by(|a, b| along(at(&m.squads[*a]), side).total_cmp(&along(at(&m.squads[*b]), side)));
            let wider = if self.plain() { 1.0 } else { front::WIDER };
            let wide: Vec<f32> = host.iter().map(|k| (abreast(men[*k]) as f32 * 1.3 + 2.0) * wider).collect();
            let all: f32 = wide.iter().sum();
            let away = host.iter().map(|k| seen[*k].0).fold(f32::MAX, f32::min);
            lines.push((team, mid, f, all * 0.5, away));
            if host.len() > 1 && host.iter().all(|k| m.squads[*k].lined == 0) {
                calls.push((self.units[m.squads[host[0]].lead as usize - 1].pos, -2.0, team));
            }
            let mut x = -all * 0.5;
            let places: Vec<f32> = wide.iter().map(|w| { x += w; x - w * 0.5 }).collect();
            let straight = host.iter().zip(&places).all(|(k, x)| { let p = at(&m.squads[*k]); (along(p, side) - x).abs() < 5.0 && along(p, f).abs() < 4.0 });
            let late = host.iter().any(|k| m.squads[*k].lined != 0 && self.tick - m.squads[*k].lined > DRESS);
            // Who holds a flag lets them come.
            let holds = host.iter().any(|k| m.flags.get(m.squads[*k].goal).is_some_and(|g| g.owner == team as i8 && eyes::off(g.pos, at(&m.squads[*k])) < 14.0));
            let go = if (straight || late) && !holds { 9.0 } else { 0.0 };
            for (k, x) in host.iter().zip(&places) {
                let s = &mut m.squads[*k];
                s.face = f;
                if s.lined == 0 {
                    s.lined = self.tick.max(1);
                }
                if host.len() > 1 && seen[*k].0 > LOOSED {
                    s.spot = (mid.0 + side.0 * x + f.0 * go, mid.1 + side.1 * x + f.1 * go);
                }
            }
        }
        // Riders.
        let mut horse = vec![(0.0f32, 0.0f32, 0.0f32); m.squads.len()];
        for u in self.units.iter().filter(|u| u.alive && u.kind == RIDER && u.squad != NONE && u.mount == 0) {
            let h = &mut horse[u.squad as usize];
            *h = (h.0 + 1.0, h.1 + u.pos[0], h.2 + u.pos[2]);
        }
        for (k, s) in m.squads.iter_mut().enumerate().filter(|(k, s)| s.lead == 0 && horse[*k].0 > 0.0) {
            let p = (horse[k].1 / horse[k].0, horse[k].2 / horse[k].0);
            if s.stalk != 0 {
                continue;
            }
            if s.ride != (0.0, 0.0) && (self.tick > s.ride_end || eyes::off(p, s.ride) < 22.0) {
                (s.ride, s.rest) = ((0.0, 0.0), self.tick + RIDE_REST);
            }
            if s.ride != (0.0, 0.0) || self.tick < s.rest {
                continue;
            }
            let near = lines.iter().filter(|l| l.0 == s.team && l.3 > 10.0 && l.4 < 75.0 && eyes::off(l.1, p) < 140.0).min_by(|a, b| eyes::off(a.1, p).total_cmp(&eyes::off(b.1, p)));
            if let Some((_, mid, f, half, away)) = near {
                let side = (f.1, -f.0);
                let x = (p.0 - mid.0) * side.0 + (p.1 - mid.1) * side.1;
                let x = if x.abs() < 10.0 { k % 2 == 0 } else { x > 0.0 } as u8 as f32 * 2.0 - 1.0;
                let (x, z) = (x * (half + 38.0), away + 14.0);
                (s.ride, s.ride_end) = ((mid.0 + side.0 * x + f.0 * z, mid.1 + side.1 * x + f.1 * z), self.tick + RIDE);
            }
        }
    }

    /// Bowmen of a group let fly together. How long one round takes depends on the bow.
    pub(super) fn volley(&self, u: &Unit, s: &Squad, every: f32) -> bool {
        if s.bid == VOLLEY {
            return self.tick % 90 < 9; // all at once, whatever they shoot with
        }
        !(matches!(u.kind, 2 | 3) || u.kind == THROWER && !self.plain()) || (self.tick + u.squad * 37) % ((every * 30.0) as u32 + 7) < 9 || s.magic > self.tick
    }

    /// The group a man keeps order in, if there is room and time for order.
    pub(super) fn group(&self, u: &Unit) -> Option<&Squad> {
        let s = self.game.as_ref()?.squads.get(u.squad as usize)?;
        let c = self.units.get((s.lead as usize).checked_sub(1)?)?;
        (s.shape && s.charge <= self.tick && c.alive && u.post == NONE && u.deck == NONE && u.crew == 0 && u.mount == 0 && dist2(&c.pos, &u.pos) < FOLLOW * FOLLOW).then_some(s)
    }

    /// Is he one of those who are spread over the squads?
    pub(super) fn spread(&self, kind: u8) -> bool {
        #[cfg(test)]
        if self.clumped {
            return false;
        }
        special(kind)
    }

    /// Away from his own kind, if another of them stands too near.
    pub(super) fn keep_apart(&self, u: &Unit, want: [f32; 2]) -> [f32; 2] {
        let mut push = [0.0f32; 2];
        self.coarse.each(u.pos[0], u.pos[2], APART, |j| {
            let o = &self.units[j];
            let (dx, dz) = (u.pos[0] - o.pos[0], u.pos[2] - o.pos[2]);
            let d = dx.hypot(dz);
            if o.alive && o.team == u.team && o.kind == u.kind && o.seed != u.seed && d < APART {
                let k = (1.0 - d / APART) / d.max(0.1);
                push = [push[0] + dx * k, push[1] + dz * k];
            }
        });
        if push == [0.0; 2] {
            return want;
        }
        let v = [want[0] + push[0], want[1] + push[1]];
        let l = v[0].hypot(v[1]).max(1.0);
        [v[0] / l, v[1] / l]
    }

    /// Way to his place beside the captain. None: along the common way.
    pub(super) fn beside(&self, u: &Unit, s: &Squad) -> Option<[f32; 2]> {
        let c = &self.units[s.lead as usize - 1];
        let (f, side) = (s.face, (s.face.1, -s.face.0));
        // A little ahead of where the captain is now, or the line trails behind him.
        let at = (c.pos[0] + c.vel[0] * 0.4 + f.0 * u.place[1] + side.0 * u.place[0], c.pos[2] + c.vel[1] * 0.4 + f.1 * u.place[1] + side.1 * u.place[0]);
        let at = self.dry(at, (c.pos[0], c.pos[2]));
        // A pikeman in the wall takes his place to the hand's breadth, slowing down as he comes to it.
        let closing = u.kind == PIKEMAN && s.form == WALL;
        let off = (at.0 - u.pos[0]).hypot(at.1 - u.pos[2]);
        if off < if closing { 0.06 } else { 0.35 } {
            return Some([0.0; 2]);
        }
        self.straight(u, at, f32::MAX).map(|v| if closing { v.map(|v| v * (off * 2.0).min(1.0)) } else { v })
    }

    /// The captain's own way: he waits for stragglers, and leads the line at the nearest enemy.
    pub(super) fn ahead(&self, u: &Unit, s: &Squad, sight: f32) -> Option<[f32; 2]> {
        if s.halt {
            return Some([0.0; 2]);
        }
        if s.bid != 0 && s.bid != CHARGE {
            // To his place, and there he stays.
            let close = (s.spot.0 - u.pos[0]).hypot(s.spot.1 - u.pos[2]) < 1.5;
            let k = if u.kind == MOUNTED { horse::near_pace(u, s.spot) } else { 1.0 };
            return if close { Some([0.0; 2]) } else { self.straight(u, s.spot, f32::MAX).map(|v| v.map(|v| v * k)) };
        }
        if s.spot != (0.0, 0.0) && sight > 0.0 {
            if let Some(v) = self.straight(u, s.spot, f32::MAX) {
                let k = if u.kind == MOUNTED { horse::near_pace(u, s.spot) } else { 1.0 };
                return Some(v.map(|v| v * k));
            }
        }
        let t = self.units.get(s.foe as usize).filter(|t| t.alive && dist2(&t.pos, &u.pos) < sight * sight)?;
        if !clear(&self.terrain, &u.pos, &t.pos, &DEFS[CAPTAIN as usize], CAPTAIN, &self.shut[u.team as usize], false) {
            return None;
        }
        self.straight(u, (t.pos[0], t.pos[2]), sight)
    }

    /// Captains whose men stand in ranks before an enemy, and where they face.
    pub fn lines(&self, team: u8) -> Vec<([f32; 3], (f32, f32))> {
        let squads = self.game.iter().flat_map(|m| &m.squads);
        squads.filter(|s| s.team == team && s.lead != 0 && s.shape && (s.line || s.foe != NONE && s.form == WALL) && s.charge <= self.tick).map(|s| (self.units[s.lead as usize - 1].pos, s.face)).collect()
    }

    /// Whom a captain shoots at from afar.
    pub(super) fn far_foe(&self, u: &Unit) -> u32 {
        let id = self.coarse.nearest(1 - u.team as usize, u.pos[0], u.pos[2], self.aim_range(65.0), 1.0, |o, d| (d < 100.0 || !self.terrain.hides(o.x, o.z)).then_some(d));
        if self.units.get(id as usize).is_some_and(|t| self.sees(&self.terrain, u, t, &DEFS[2], 2)) { id } else { NONE }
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

    /// Fire or magic among them: they scatter.
    pub(super) fn scatter(&mut self, squad: u32) {
        if let Some(s) = self.game.as_mut().and_then(|m| m.squads.get_mut(squad as usize)) {
            s.magic = self.tick + 6 * 30;
        }
    }

    pub(super) fn alarm(&mut self, squad: u32) {
        if let Some(s) = self.game.as_mut().and_then(|m| m.squads.get_mut(squad as usize)) {
            s.fire = self.tick + 4 * 30;
        }
    }
}

#[cfg(test)]
#[test]
fn pikemen_stand_in_a_shield_wall() {
    let (mut walls, mut all, mut up, mut men) = (0, 0, 0, 0);
    for seed in [5, 6] {
        let m = crate::land::world::Map::load("L01", seed);
        let mut s = Sim::new(m.terrain, m.bases);
        s.start(&m.flags, [400; 2], &[0.28, 0.15, 0.16, 0.08, 0.1, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.03, 0.0, 0.0, 0.0, 0.0, 0.2], [0; 2], 1e9);
        for t in 0..30 * 120 {
            s.step();
            s.events.clear();
            if t % 30 != 0 {
                continue;
            }
            for (k, q) in s.game.as_ref().unwrap().squads.iter().enumerate().filter(|(_, q)| q.lead != 0) {
                let c = s.units[q.lead as usize - 1];
                let pikes: Vec<_> = s.units.iter().filter(|u| u.alive && u.kind == PIKEMAN && u.squad == k as u32).collect();
                let d = s.units.get(q.foe as usize).map(|f| (f.pos[0] - c.pos[0]).hypot(f.pos[2] - c.pos[2]));
                if pikes.len() >= 4 && d.is_some_and(|d| (10.0..60.0).contains(&d)) {
                    all += 1;
                    walls += (q.shape && q.form == WALL && q.charge <= s.tick) as u32;
                    men += pikes.len();
                    up += pikes.iter().filter(|u| u.guard > 0.0).count();
                }
            }
        }
    }
    println!("PIKES groups in the wall {walls} of {all}, pikemen with the shield up {up} of {men}");
    assert!(walls * 2 > all && all > 0);
}
