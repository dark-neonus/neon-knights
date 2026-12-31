//! Battles of hordes (round 15): few strike at one man and the rest go round, wide fronts with no walking into a full
//! crowd, a fifth held in reserve, beaten groups fall back and come again, shots kept out of the melee, manoeuvres.
use super::*;

/// Metres at which an attacker takes one of the places around his enemy, and at which shooting at that enemy would hit one's own.
const AT_HIM: f32 = 4.0;
/// Side of a cell of the count of men (m), and how many of one side it holds before nobody else walks in.
const CELL: f32 = 6.0;
const FULL: u16 = 11;
/// A groups' battle line is this many times as wide as their men need.
pub(super) const WIDER: f32 = 2.3;
/// Fire mages wait this many times longer between two balls, and each ball harms as much more.
pub(super) const MAGE_WAIT: f32 = 1.35;
/// Broken: this share of a group lost within `WINDOW` s with this many enemies to one of ours; it runs `BACK` m for `RALLY` s, at most `BREAKS` times.
const LOSS: f32 = 0.22;
const WINDOW: u32 = 10;
const ODDS: f32 = 1.3;
const BACK: f32 = 34.0;
const RALLY: u32 = 8;
const BREAKS: u8 = 2;
/// One group in this many waits in reserve, this far (m) behind the front, at most this long (s).
const RESERVE: usize = 5;
const BEHIND: f32 = 50.0;
const PATIENCE: u32 = 40;
/// Seconds between two manoeuvres of one group.
const AGAIN: u32 = 25;
/// Marching at the enemy from this far (m), the main line walks this much slower than the skirmishers: bows and every `RESERVE`th group go ahead.
const MARCH_ON: std::ops::Range<f32> = 28.0..110.0;
pub(super) const MAIN_PACE: f32 = 0.84;

/// What a group does beside its captain's orders.
const FREE: u8 = 0;
const HELD: u8 = 1;
const BROKEN: u8 = 2;
const FEINT: u8 = 3;
const AROUND: u8 = 4;
const WEDGE: u8 = 5;

/// A group's part in the battle, kept in its squad.
#[derive(Clone, Copy, Default, Serialize, Deserialize)]
#[serde(default)]
pub(super) struct War {
    mode: u8,
    /// Where the order leads, the way the enemy lies, until when.
    at: (f32, f32),
    dir: (f32, f32),
    till: u32,
    rest: u32,
    /// Men now, and at the start of the window in which losses are counted.
    men: u32,
    was: u32,
    breaks: u8,
    /// The reserve has been sent in.
    sent: bool,
    since: u32,
    /// Of the main line, holding back behind the skirmishers.
    pub(super) slow: bool,
}

/// Counted anew every tick: who has men at him, and how full the ground is.
#[derive(Default)]
pub(super) struct Field {
    at: Vec<u8>,
    spare: Vec<bool>,
    n: usize,
    cells: [Vec<u16>; 2],
    used: Vec<usize>,
}

/// How many may strike at one of this kind.
fn places(kind: u8) -> u8 {
    match kind { BEAST => 14, HERO => 5, _ if horse::mounted(kind) => 4, _ => 3 }
}

impl Field {
    fn cell(&self, x: f32, z: f32) -> usize {
        let c = |v: f32| ((v.max(0.0) / CELL) as usize).min(self.n - 1);
        c(z) * self.n + c(x)
    }

    fn full(&self, team: u8, x: f32, z: f32) -> u16 {
        if self.n == 0 { 0 } else { self.cells[team as usize][self.cell(x, z)] }
    }

    pub(super) fn engaged(&self, j: usize) -> bool {
        self.at.get(j).is_some_and(|n| *n > 0)
    }

    fn crowded(&self, j: usize, kind: u8) -> bool {
        self.at.get(j).is_some_and(|n| *n >= places(kind))
    }

    /// No place for him at this enemy.
    pub(super) fn spare(&self, i: usize) -> bool {
        self.spare.get(i).copied().unwrap_or(false)
    }
}

/// The way turned by an angle.
fn turned(v: [f32; 2], a: f32) -> [f32; 2] {
    let (s, c) = a.sin_cos();
    [v[0] * c - v[1] * s, v[0] * s + v[1] * c]
}

impl Sim {
    /// Is the old way of fighting wanted? Only for measuring against it.
    pub(super) fn plain(&self) -> bool {
        #[cfg(test)]
        return self.plain;
        #[cfg(not(test))]
        false
    }

    /// Every tick, before the men think.
    pub(super) fn count_field(&mut self) {
        if self.plain() {
            return;
        }
        let mut f = std::mem::take(&mut self.field);
        if f.n == 0 {
            f.n = (self.terrain.size / CELL) as usize + 1;
            f.cells = [vec![0; f.n * f.n], vec![0; f.n * f.n]];
        }
        for c in f.used.drain(..) {
            (f.cells[0][c], f.cells[1][c]) = (0, 0);
        }
        f.at.clear();
        f.at.resize(self.units.len(), 0);
        f.spare.clear();
        f.spare.resize(self.units.len(), false);
        for (i, u) in self.units.iter().enumerate().filter(|(_, u)| u.alive && u.kind != u8::MAX) {
            let c = f.cell(u.pos[0], u.pos[2]);
            f.cells[u.team as usize][c] += 1;
            f.used.push(c);
            let Some(t) = self.units.get(u.target as usize).filter(|t| t.alive && t.team != u.team && !DEFS[u.kind as usize % KINDS].ranged) else { continue };
            let far = AT_HIM + DEFS[t.kind as usize % KINDS].wide - 0.45 + DEFS[t.kind as usize % KINDS].long;
            if dist2(&u.pos, &t.pos) < far * far {
                let n = &mut f.at[u.target as usize];
                f.spare[i] = *n >= places(t.kind);
                *n = n.saturating_add(1);
            }
        }
        self.field = f;
    }

    pub(super) fn mage_wait(&self, kind: u8) -> f32 {
        if kind == FIRE_MAGE && !self.plain() { MAGE_WAIT } else { 1.0 }
    }

    /// How much worse this enemy is as a mark than his distance says.
    pub(super) fn liking(&self, u: &Unit, i: usize, o: usize, kind: u8, x: f32, z: f32, d: f32) -> f32 {
        if DEFS[u.kind as usize].ranged {
            let melee = if self.field.engaged(o) && d > AT_HIM * AT_HIM { 6.0 } else { 1.0 };
            // Fire goes where they stand thickest.
            let clump = if u.kind == FIRE_MAGE { 1.0 / (1.0 + 0.12 * self.field.full(1 - u.team, x, z) as f32) } else { 1.0 };
            return d * melee * clump.max(0.4);
        }
        // His own enemy stays his if he has a place there.
        let own = o as u32 == u.target && !self.field.spare(i);
        if !own && self.field.crowded(o, kind) { d * 6.0 + 30.0 } else { d }
    }

    /// Near an enemy: who finds no place at him goes round, who would walk into a full crowd steps aside, bowmen keep
    /// their shots out of the melee and look for a clear line. Returns whether he may still strike.
    pub(super) fn make_room(&self, i: usize, u: &Unit, dist: f32, far: f32, to: [f32; 2], in_range: bool, want: &mut [f32; 2]) -> bool {
        if self.plain() || u.post != NONE || u.deck != NONE || u.kind == RIDER || horse::mounted(u.kind) || i as u32 == self.player.id {
            return in_range;
        }
        let side = if u.seed % 2 == 0 { 1.0 } else { -1.0 };
        if DEFS[u.kind as usize].ranged {
            if dist > AT_HIM && self.field.engaged(u.target as usize) {
                *want = [-to[1] * side * 0.6, to[0] * side * 0.6];
                return false;
            }
            return in_range;
        }
        if self.field.spare(i) && dist < 6.0 {
            let back = if dist < 1.6 { -0.3 } else { 0.25 };
            *want = [(-to[1] * side + to[0] * back) * 0.7, (to[0] * side + to[1] * back) * 0.7];
            return false;
        }
        if in_range || dist < 3.0 {
            return in_range;
        }
        // Spread sideways on the way up, each group by its own slant.
        if far > 9.0 && far < 70.0 && u.squad != NONE {
            *want = turned(*want, (groups::luck(u.squad * 13 + 3) - 0.5) * 1.3 * ((far - 9.0) / 20.0).min(1.0));
        }
        let l = want[0].hypot(want[1]);
        if l > 0.1 {
            let room = |v: [f32; 2]| self.field.full(u.team, u.pos[0] + v[0] / l * CELL * 0.8, u.pos[2] + v[1] / l * CELL * 0.8);
            let here = self.field.cell(u.pos[0], u.pos[2]);
            let ahead = (u.pos[0] + want[0] / l * CELL * 0.8, u.pos[2] + want[1] / l * CELL * 0.8);
            if self.field.cell(ahead.0, ahead.1) != here && room(*want) >= FULL {
                let way = [side, -side].into_iter().map(|s| turned(*want, s * 1.25)).find(|v| room(*v) < FULL);
                *want = way.unwrap_or([0.0; 2]);
            }
        }
        in_range
    }

    /// Where the group's order takes him. None: it has none, or he has a fight at hand.
    pub(super) fn war_way(&self, u: &Unit, s: &Squad, leads: bool) -> Option<[f32; 2]> {
        let w = &s.war;
        if w.mode == FREE || u.post != NONE || u.deck != NONE || u.crew != 0 || u.mount != 0 {
            return None;
        }
        // Broken and feigning men turn their backs; the others fight whoever is at them.
        let runs = matches!(w.mode, BROKEN | FEINT);
        if !runs && self.units.get(u.target as usize).is_some_and(|t| dist2(&t.pos, &u.pos) < 49.0) {
            return None;
        }
        let side = (w.dir.1, -w.dir.0);
        let n = w.men.max(1);
        let (across, deep) = if leads {
            (0.0, 0.0)
        } else if w.mode == WEDGE {
            let k = u.seed % n;
            let row = (k as f32).sqrt() as u32;
            ((k as f32 - (row * row + row) as f32) * 1.3, -1.6 * row as f32)
        } else {
            let wide = (n as f32).sqrt() * 2.2;
            ((u.seed % 97) as f32 / 96.0 * wide - wide * 0.5, (u.seed / 97 % 89) as f32 / 88.0 * -5.0)
        };
        let at = (w.at.0 + side.0 * across + w.dir.0 * deep, w.at.1 + side.1 * across + w.dir.1 * deep);
        if (at.0 - u.pos[0]).hypot(at.1 - u.pos[2]) < 1.2 {
            return Some([0.0; 2]);
        }
        self.straight(u, at, f32::MAX)
    }

    /// Once a second: losses, breaking and rallying, the reserve, manoeuvres, men without a captain.
    pub(super) fn war(&mut self, m: &mut Match) {
        if self.plain() || !self.owners.is_empty() {
            return;
        }
        let n = m.squads.len();
        // Men and middle of every squad; how many of them are riders, heavy foot, shooters.
        let mut t = vec![([0u32; 4], 0.0f32, 0.0f32); n];
        for u in self.units.iter().filter(|u| u.alive && u.squad != NONE && soldier(u)) {
            let c = &mut t[u.squad as usize];
            c.0[0] += 1;
            c.0[1] += horse::mounted(u.kind) as u32 * (u.kind != MOUNTED) as u32;
            c.0[2] += matches!(u.kind, 1 | 4 | 5) as u32;
            c.0[3] += DEFS[u.kind as usize].ranged as u32;
            (c.1, c.2) = (c.1 + u.pos[0], c.2 + u.pos[2]);
        }
        let mid: Vec<(f32, f32)> = t.iter().map(|c| (c.1 / c.0[0].max(1) as f32, c.2 / c.0[0].max(1) as f32)).collect();
        // The nearest enemy of every squad: how far, which way.
        let foe: Vec<Option<(f32, (f32, f32))>> = (0..n).map(|k| {
            let p = mid[k];
            let j = if t[k].0[0] == 0 { NONE } else { self.coarse.nearest(1 - m.squads[k].team as usize, p.0, p.1, 110.0, 1.0, |_, d| Some(d)) };
            self.units.get(j as usize).map(|e| {
                let (dx, dz) = (e.pos[0] - p.0, e.pos[2] - p.1);
                let l = dx.hypot(dz).max(0.1);
                (l, (dx / l, dz / l))
            })
        }).collect();
        let tick = self.tick;
        let broken: Vec<(u8, (f32, f32))> = (0..n).filter(|k| m.squads[*k].war.mode == BROKEN).map(|k| (m.squads[k].team, mid[k])).collect();
        let front: Vec<(u8, (f32, f32), (f32, f32))> = (0..n).filter_map(|k| foe[k].filter(|f| f.0 < 25.0 && m.squads[k].war.mode == FREE).map(|f| (m.squads[k].team, mid[k], f.1))).collect();
        for k in 0..n {
            let (men, team, p) = (t[k].0[0], m.squads[k].team, mid[k]);
            let s = &mut m.squads[k];
            let w = &mut s.war;
            w.men = men;
            w.slow = k % RESERVE != 0 && t[k].0[3] * 2 <= men && foe[k].is_some_and(|f| MARCH_ON.contains(&f.0));
            if tick / 30 % WINDOW == (k as u32) % WINDOW || w.was < men {
                w.was = men;
            }
            if men < 5 || s.bid != 0 || s.sally || s.to != 0 || s.stalk != 0 {
                w.mode = FREE;
                continue;
            }
            // Orders run out; the winner closes up, the beaten come again.
            if w.mode != FREE && w.mode != HELD && (tick >= w.till || !matches!(w.mode, BROKEN | FEINT) && (w.at.0 - p.0).hypot(w.at.1 - p.1) < 8.0) {
                (w.mode, w.was) = (FREE, men);
            }
            let Some((away, dir)) = foe[k] else {
                if w.mode == HELD {
                    w.mode = FREE;
                }
                continue;
            };
            let back = |d: f32| (p.0 - dir.0 * d, p.1 - dir.1 * d);
            // Broken.
            if w.mode != BROKEN && w.breaks < BREAKS && away < 16.0 && w.was >= 8 && (w.was - men.min(w.was)) as f32 >= (w.was as f32 * LOSS).max(3.0) {
                let near = self.coarse.around(p.0, p.1, 18.0);
                if near[1 - team as usize] as f32 > near[team as usize] as f32 * ODDS {
                    if let Some(at) = self.footing(back(BACK)) {
                        (w.mode, w.at, w.dir, w.till, w.breaks) = (BROKEN, at, dir, tick + RALLY * 30, w.breaks + 1);
                        w.was = men;
                        continue;
                    }
                }
            }
            // The reserve.
            if k % RESERVE == RESERVE - 1 && !w.sent && t[k].0[1] * 2 < men {
                if w.mode == HELD {
                    let near = self.coarse.around(w.at.0 + w.dir.0 * BEHIND, w.at.1 + w.dir.1 * BEHIND, 35.0);
                    let wins = near[team as usize] * 4 > near[1 - team as usize] * 5 && near[1 - team as usize] >= 10;
                    let breaks = broken.iter().any(|b| b.0 == team && (b.1.0 - p.0).hypot(b.1.1 - p.1) < 130.0);
                    if away < 18.0 || tick > w.since + 8 * 30 && (breaks || wins) || tick > w.since + PATIENCE * 30 {
                        (w.mode, w.sent) = (FREE, true);
                    }
                    continue;
                }
                let line = front.iter().filter(|f| f.0 == team).min_by(|a, b| (a.1.0 - p.0).hypot(a.1.1 - p.1).total_cmp(&(b.1.0 - p.0).hypot(b.1.1 - p.1)));
                if let Some(&(_, q, d)) = line.filter(|_| w.mode == FREE && away > 22.0) {
                    if let Some(at) = self.footing((q.0 - d.0 * BEHIND, q.1 - d.1 * BEHIND)).filter(|at| (at.0 - p.0).hypot(at.1 - p.1) < 90.0) {
                        (w.mode, w.at, w.dir, w.since) = (HELD, at, d, tick);
                        continue;
                    }
                }
            }
            if w.mode != FREE || tick < w.rest {
                continue;
            }
            // Manoeuvres, by what the group is made of and whose it is.
            let race = self.races[team as usize] % 3;
            let (riders, heavy, bows) = (t[k].0[1] * 2 > men, t[k].0[2] * 2 > men, t[k].0[3] * 2 > men);
            let luck = groups::luck(k as u32 * 31 + tick / (AGAIN * 30));
            let order = if bows {
                None
            } else if (riders || race == 1) && (6.0..16.0).contains(&away) && luck < 0.25 {
                Some((FEINT, back(28.0), 5))
            } else if race == 2 && (22.0..75.0).contains(&away) && luck < 0.55 {
                // Round the enemy's side and behind.
                let x = if k % 2 == 0 { 28.0 } else { -28.0 };
                Some((AROUND, (p.0 + dir.0 * (away + 8.0) + dir.1 * x, p.1 + dir.1 * (away + 8.0) - dir.0 * x), 14))
            } else if (riders || heavy) && (14.0..45.0).contains(&away) && luck < 0.6 {
                Some((WEDGE, (p.0 + dir.0 * (away + 6.0), p.1 + dir.1 * (away + 6.0)), 8))
            } else {
                None
            };
            if let Some((mode, at, secs)) = order {
                if let Some(at) = self.footing(at) {
                    (w.mode, w.at, w.dir, w.till, w.rest) = (mode, at, dir, tick + secs * 30, tick + (secs + AGAIN) * 30);
                }
            }
        }
        self.join(m, &mid, tick);
    }

    /// Men whose captain has fallen go over to the next group that has one.
    fn join(&mut self, m: &Match, mid: &[(f32, f32)], tick: u32) {
        let to: Vec<u32> = m.squads.iter().enumerate().map(|(k, s)| {
            if !s.mixed || s.lead != 0 || s.waver == 0 || s.waver > tick || s.war.men == 0 {
                return NONE;
            }
            let near = m.squads.iter().enumerate().filter(|(j, o)| *j != k && o.team == s.team && o.lead != 0 && o.war.men < 60);
            let off = |j: usize| (mid[j].0 - mid[k].0).hypot(mid[j].1 - mid[k].1);
            near.map(|(j, _)| j).filter(|j| off(*j) < 60.0).min_by(|a, b| off(*a).total_cmp(&off(*b))).map_or(NONE, |j| j as u32)
        }).collect();
        for u in self.units.iter_mut().filter(|u| u.alive && u.squad != NONE && u.post == NONE && u.crew == 0 && u.mount == 0) {
            if to[u.squad as usize] != NONE {
                u.squad = to[u.squad as usize];
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::land::world::Map;

    /// battle.gd's usual army.
    const MIX: [f32; KINDS] = {
        let (a, mut m, mut k) = ([0.28, 0.11, 0.16, 0.08, 0.10, 0.05, 0.03, 0.07, 0.025, 0.02, 0.002, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.07, 0.015, 0.0, 0.0], [0.0; KINDS], 0);
        while k < 21 { m[k] = a[k]; k += 1; }
        m
    };

    fn field(map: &str, n: u32, races: [u32; 2], plain: bool) -> Sim {
        let m = Map::of(map, 7, races);
        let mut s = Sim::new(m.terrain, m.bases);
        s.hold(&m.owners);
        s.set_sides(races, 1.0);
        s.plain = plain;
        s.start(&m.flags, [n; 2], &MIX, [0; 2], 1e9);
        s
    }

    #[test]
    fn three_places_at_a_man_and_no_more() {
        let mut s = field("L01", 20, [0, 0], false);
        let foe = (0..s.units.len()).find(|i| s.units[*i].team == 1 && s.units[*i].kind == 0).unwrap();
        let ours: Vec<usize> = (0..s.units.len()).filter(|i| s.units[*i].team == 0 && s.units[*i].kind == 0).collect();
        for &i in &ours {
            (s.units[i].pos, s.units[i].target) = (s.units[foe].pos, foe as u32);
        }
        s.count_field();
        assert_eq!(ours.iter().filter(|i| !s.field.spare(**i)).count(), places(0) as usize);
        assert!(s.field.engaged(foe));
        // One of those left over likes him less than one of those with a place.
        let (a, b) = (ours[0], *ours.last().unwrap());
        let like = |i: usize| s.liking(&s.units[i], i, foe, 0, 0.0, 0.0, 4.0);
        assert!(like(a) < like(b));
    }

    /// `cargo test -- --ignored --nocapture hordes`: 2 x 1000 the old way and the new.
    #[test]
    #[ignore]
    fn hordes() {
        let runs: Vec<(&str, bool)> = vec![("L01", true), ("L01", false), ("L09", true), ("L09", false)];
        std::thread::scope(|sc| {
            for (map, plain) in runs {
                sc.spawn(move || {
                    let mut s = field(map, 1000, [0, 2], plain);
                    s.tally = Some(Box::<Tally>::default());
                    let (a, b) = (s.base[0], s.base[1]);
                    let l = (b.0 - a.0).hypot(b.1 - a.1);
                    let side = ((b.1 - a.1) / l, -(b.0 - a.0) / l);
                    let (mut first, mut dead, mut wide, mut share, mut samples, mut spent) = (None, [0u32; 6], 0.0, 0.0, 0, std::time::Duration::ZERO);
                    while s.tick < 30 * 900 && s.game.as_ref().unwrap().winner < 0 {
                        let t = std::time::Instant::now();
                        s.step();
                        spent += t.elapsed();
                        s.events.clear();
                        if s.tick % 60 != 0 {
                            continue;
                        }
                        let men: Vec<&Unit> = s.units.iter().filter(|u| u.alive && soldier(u)).collect();
                        if [0, 1].iter().any(|t| men.iter().filter(|u| u.team == *t).count() < 60) {
                            break;
                        }
                        // In contact: striking at an enemy within 5 m.
                        let near: Vec<&&Unit> = men.iter().filter(|u| !DEFS[u.kind as usize].ranged && s.units.get(u.target as usize).is_some_and(|t| t.alive && t.team != u.team && dist2(&t.pos, &u.pos) < 25.0)).collect();
                        if near.len() < 20 {
                            continue;
                        }
                        let since = s.tick - *first.get_or_insert(s.tick);
                        let lost = s.kills[0] + s.kills[1];
                        if let Some(d) = dead.get_mut((since / 1800) as usize) {
                            *d = lost as u32;
                        }
                        if since < 30 * 180 {
                            // Length of front: stretches of 5 m across the line of the bases where somebody fights.
                            let mut at: Vec<i32> = near.iter().map(|u| ((u.pos[0] * side.0 + u.pos[2] * side.1) / 5.0).floor() as i32).collect();
                            at.sort_unstable();
                            at.dedup();
                            wide += at.len() as f32 * 5.0;
                            share += men.iter().filter(|u| u.cooldown > 0.0).count() as f32 / men.len() as f32;
                            samples += 1;
                        }
                    }
                    let h = s.tally.as_ref().unwrap().harm;
                    let all: f32 = h.iter().flatten().sum();
                    let shot: f32 = h.iter().flat_map(|t| t.iter().enumerate()).filter(|(k, _)| DEFS[*k].ranged).map(|(_, v)| v).sum();
                    let h = format!("{:.0}k of {:.0}k by shooting", shot / 1000.0, all / 1000.0);
                    println!("HORDE {map} {}: front {:.0} m, fighting {:.0}%, dead after 1/2/3 min of fighting {:?}, battle {:.1} min, winner {}, {:.2} ms a tick, harm {h}",
                        if plain { "old" } else { "new" }, wide / samples.max(1) as f32, share * 100.0 / samples.max(1) as f32, &dead[..3], s.tick as f32 / 1800.0, s.game.as_ref().unwrap().winner,
                        spent.as_secs_f32() * 1000.0 / s.tick as f32);
                });
            }
        });
    }
}
