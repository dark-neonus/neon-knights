//! The match: armies, flags, points, reinforcements, end.
use super::*;

// Balance of castle battles (modes 4 and 5). The lives themselves, N against 2 N, are in `_ready` of battle.gd.
// Measured without a player, 1000 lives: at home the armies wear each other out in about a quarter of an hour.
/// Ticks until a fallen attacker returns; everybody else needs `RESPAWN_TICKS`.
// SIEGE_WAIT: dials.rs.
/// Share of all harm that reaches the castle's own men while they are in it, by race: the elves' castle is open and hard to hold.
// HOME: dials.rs.
/// Metres before the walls that still count as home.
const BEFORE: f32 = 70.0;
/// How much harder they strike there.
// HARD: dials.rs.

/// The last few men of a beaten side run away when nobody has fallen for so long: how many, share of the larger side at the start, seconds.
const RUNAWAYS: (u32, f32, f32) = (5, 0.03, 120.0);

/// The same share for besiegers: so few no longer take a castle.
const LIFTED: f32 = 0.12;
/// Besiegers without reserves flee at once when they are no more than this share of the start and five times fewer than the garrison.
// ROUT: dials.rs.

/// How fast a keep changes hands in a battle for lives, against other flags.
const KEEP_PACE: f32 = 0.35;

impl Sim {
    /// Defence and assault of a castle: its men know every corner of it. They are harder to hurt at home and strike harder there,
    /// for the attackers have twice the lives. The player's own blows and wounds stay as they are.
    pub(super) fn shelter(&self, i: usize, by: u32) -> f32 {
        let me = self.player.id;
        if i as u32 == me || by == me && me != NONE {
            return 1.0;
        }
        if self.at_home(&self.units[i]) { dial(dials::HOME + self.races[self.units[i].team as usize] as usize % 3) } else if self.units.get(by as usize).is_some_and(|u| self.at_home(u)) { dial(dials::HARD) } else { 1.0 }
    }

    fn at_home(&self, u: &Unit) -> bool {
        let (Some(c), Some(m)) = (self.terrain.works.castles.first(), &self.game) else { return false };
        matches!(m.mode, 4 | 5) && self.owners.first() == Some(&u.team) && (c.centre.0 - u.pos[0]).abs().max((c.centre.1 - u.pos[2]).abs()) < c.half + BEFORE
    }

    /// Starts a Conquest match. `mix` is the share of each unit kind, `army` the soldiers per team, `pool` the reinforcements per team.
    pub fn start(&mut self, flags: &[(f32, f32)], army: [u32; 2], mix: &[f32], pool: [i32; 2], limit: f32) {
        let total: f32 = mix.iter().sum();
        self.start_counts(flags, army.map(|n| mix.iter().map(|share| (n as f32 * share / total).round() as u32).collect()), pool, limit);
    }

    /// The same with the number of soldiers of every kind for each team.
    pub fn start_counts(&mut self, flags: &[(f32, f32)], counts: [Vec<u32>; 2], pool: [i32; 2], limit: f32) {
        let part = [Climber::Horse, Climber::Beast].map(|class| counts.iter().any(|c| c.iter().enumerate().any(|(k, n)| *n > 0 && (Climber::of(k as u8) == class || class == Climber::Horse && k == groups::CAPTAIN as usize))));
        let (t, base) = (self.terrain.clone(), self.base);
        let ways;
        (ways, self.kin) = std::thread::scope(|s| {
            let ways: Vec<_> = flags.iter().map(|f| { let t = &t; s.spawn(move || t.flow_field(*f, f32::MAX)) }).collect();
            let kin = kin_ways(&t, base, flags, part);
            (ways.into_iter().map(|w| w.join().unwrap()).collect::<Vec<_>>(), kin)
        });
        let flags = flags.iter().zip(ways).map(|(&pos, flow)| {
            // A castle's flag starts in the hands of its garrison.
            let owner = self.terrain.works.castles.iter().position(|c| c.flag == pos).and_then(|c| self.owners.get(c)).map_or(-1, |t| *t as i8);
            Flag { pos, owner, progress: [0.0, 1.0, -1.0][(owner + 1) as usize], count: [0; 2], flow }
        }).collect();
        let flags: Vec<Flag> = flags;
        self.bring_engines(&flags);
        self.field_catapults(&counts);
        let mut squads = vec![];
        self.squad_kind.clear();
        let head = self.head_start(counts.iter().map(|c| c.iter().sum::<u32>()).max().unwrap_or(0));
        let ahead = |s: &Sim, p: (f32, f32), t: usize| if head[t] == (0.0, 0.0) { p } else { s.footing((p.0 + head[t].0, p.1 + head[t].1)).unwrap_or(p) };
        self.muster = (head[0] != (0.0, 0.0)).then(|| ahead(self, self.base[0], 0));
        for team in 0..2u8 {
            // They wait in many places, squad by squad.
            let homes: Vec<(f32, f32)> = self.homes(team).into_iter().map(|p| ahead(self, p, team as usize)).collect();
            // Around and inside a castle one squad after the other takes the next place.
            let step = if !self.owners.is_empty() { 1 } else if homes.len() % 7 == 0 { 5 } else { 7 };
            let home = |k: usize| homes[k * step % homes.len()];
            // Every captain has a group of all kinds; the others stand in squads of one kind, with a special or two among them.
            let led = groups::with_captains(&counts[team as usize]);
            let (first, caps) = (squads.len(), counts[team as usize].get(groups::CAPTAIN as usize).map_or(0, |n| *n as usize));
            for _ in 0..caps {
                squads.push(Squad { team, mixed: true, ..Default::default() });
                self.squad_kind.push(groups::CAPTAIN);
            }
            let mut next = 0;
            // Squads that specials may join, and in each: men of every special kind, then of all of them.
            let mut hosts: Vec<(usize, [u32; KINDS], u32)> = (first..first + caps).map(|k| (k, [0; KINDS], 0)).collect();
            let join = |hosts: &mut Vec<(usize, [u32; KINDS], u32)>, squad: usize, kind: usize| if let Some(h) = hosts.iter_mut().find(|h| h.0 == squad) {
                h.1[kind] += 1;
                h.2 += 1;
            };
            for (kind, count) in counts[team as usize].iter().enumerate().take(KINDS) {
                if matches!(kind as u8, PEASANT | WOMAN) {
                    // Peasants do not march: they stay about their camp as its people.
                    for _ in 0..*count {
                        let p = base[team as usize];
                        let id = self.spawn(team, kind as u8, p.0, p.1, 18.0) as usize;
                        self.units[id].mark = NONE;
                    }
                    continue;
                }
                let count = match kind as u8 { HERO => (*count).min(1), MINION | THROWER => 0, _ => *count } as usize; // summons are only called
                let led = if kind == groups::CAPTAIN as usize { count } else { led[kind].min(count) };
                if kind == HERO as usize && team == 1 {
                    // He belongs to no squad, see champion.rs.
                    if count > 0 {
                        let p = self.camps.as_ref().filter(|c| c.0 == team).map_or(base[1], |c| c.1[0]);
                        let p = ahead(self, p, 1);
                        let id = self.spawn(team, HERO, p.0, p.1, 12.0);
                        self.crown(id);
                    }
                    continue;
                }
                for i in 0..led {
                    let squad = (first + if led == caps && kind == groups::CAPTAIN as usize { i } else { next % caps }) as u32;
                    let p = home(squad as usize);
                    let id = self.spawn(team, kind as u8, p.0, p.1, 13.0) as usize;
                    self.units[id].squad = squad;
                    if self.spread(kind as u8) {
                        join(&mut hosts, squad as usize, kind);
                    }
                    next += (kind != groups::CAPTAIN as usize) as usize;
                }
                for i in 0..count - led {
                    // A special goes where there are fewest of his kind, then fewest specials.
                    if let Some(k) = hosts.iter().filter(|_| self.spread(kind as u8)).min_by_key(|h| (h.1[kind], h.2)).map(|h| h.0) {
                        join(&mut hosts, k, kind);
                        let p = home(k);
                        let id = self.spawn(team, kind as u8, p.0, p.1, 10.0) as usize;
                        self.units[id].squad = k as u32;
                        continue;
                    }
                    if i % SQUAD == 0 {
                        if kind <= 4 {
                            hosts.push((squads.len(), [0; KINDS], 0));
                        }
                        squads.push(Squad { team, loose: caps > 0, ..Default::default() });
                        self.squad_kind.push(kind as u8);
                    }
                    let p = home(squads.len() - 1);
                    let id = self.spawn(team, kind as u8, p.0, p.1, 10.0) as usize;
                    self.units[id].squad = squads.len() as u32 - 1;
                }
            }
        }
        let most = counts.iter().map(|c| c.iter().sum::<u32>() as i32).max().unwrap_or(0);
        // Camps send only so many, or no battle would end. Besiegers get none, a garrison few.
        let keeper = self.owners.first().filter(|_| matches!(self.mode, 4 | 5)).map(|t| *t as usize);
        let gifts = [0, 1].map(|t| match keeper {
            Some(k) if k == t => pool[t] / 10,
            Some(_) => 0,
            None => pool[t] / 4,
        });
        self.game = Some(Match { both: 0, roads: Default::default(), prey: (0, 0), blood: (0, self.tick), flags, start: most, score: [0.0; 2], limit, pool, gifts, winner: -1, by_score: false, squads, schemes: vec![], brains: vec![], eyes: vec![], fronts: vec![], mode: self.mode, taken: None, length: [0.0, 0.0, 300.0, 0.0, 0.0, 1500.0][self.mode.clamp(1, 6) as usize - 1], queue: Default::default() });
        self.command();
        self.man_walls();
        // Who shoots from the walls is there from the beginning.
        let t = self.terrain.clone();
        for u in self.units.iter_mut().filter(|u| u.alive && u.post != NONE) {
            let p = &t.works.castles[u.post as usize / 4096].posts[u.post as usize % 4096];
            if t.stairs_to(&u.pos, p.deck) == NONE {
                continue;
            }
            u.pos = [p.at.0, t.works.decks[p.deck as usize].height(p.at.0, p.at.1), p.at.1];
            (u.prev, u.deck) = (u.pos, p.deck);
        }
    }

    /// True once a match with other rules than Conquest has its winner; 2 is a draw.
    pub(super) fn judge(&self, m: &mut Match) {
        let time = self.tick as f32 * DT;
        let over = m.length > 0.0 && time >= m.length;
        let keep = |team: usize| self.terrain.works.castles.iter().zip(&self.owners).find(|(_, t)| **t as usize == team).and_then(|(c, _)| m.flags.iter().find(|f| f.pos == c.flag)).map(|f| f.owner);
        let won = match m.mode {
            3 | 6 if over && m.taken.is_none() => Some(if self.kills[0] == self.kills[1] { 2 } else { (self.kills[1] > self.kills[0]) as i8 }),
            _ => None,
        };
        if let Some(w) = won {
            (m.winner, m.by_score) = (w, true);
        }
        // A keep lost is not the end yet: see sim/mop.rs.
        let taker = match m.mode { 4 if keep(0) == Some(1) => Some(1), 5 | 6 if keep(1) == Some(0) => Some(0), 6 if keep(0) == Some(1) => Some(1), _ => None };
        if let Some(w) = taker.filter(|_| m.taken.is_none()) {
            self.keep_taken(m, w);
        } else if m.both == 0 && m.mode == 6 && m.taken.is_some_and(|t| keep(t.0 as usize) == Some(1 - t.0 as i8)) {
            self.both_fallen(m);
        }
        self.mop_up(m);
        m.score = [self.kills[0] as f32, self.kills[1] as f32];
    }

    pub(super) fn step_match(&mut self) {
        let Some(mut m) = self.game.take() else { return };
        self.step_ways(&m);
        if self.tick % 15 == 0 {
            self.lead(&mut m);
            self.plan(&mut m);
        }
        if self.tick % 30 == 7 {
            self.flank(&mut m);
            self.war(&mut m);
        }
        self.step_places(&mut m);
        if self.tick % 6 == 0 {
            for (k, f) in m.flags.iter_mut().enumerate() {
                let (units, mut n) = (&self.units, [0u32; 2]);
                self.coarse.each(f.pos.0, f.pos.1, FLAG_RADIUS, |j| {
                    let u = &units[j];
                    if u.alive && soldier(u) && (u.pos[0] - f.pos.0).hypot(u.pos[2] - f.pos.1) < FLAG_RADIUS {
                        n[u.team as usize] += 1;
                    }
                });
                f.count = n;
                let lead = n[0] as f32 - n[1] as f32;
                // In a battle for lives a keep falls slowly, and never while its men still stand in it.
                let keep = matches!(m.mode, 4 | 5) && self.terrain.works.castles.iter().zip(&self.owners).any(|(c, t)| c.flag == f.pos && n[*t as usize] > 0);
                if lead != 0.0 && !(keep && self.owners[0] as usize == (lead > 0.0) as usize) {
                    f.progress += if matches!(m.mode, 4 | 5) { KEEP_PACE } else { 1.0 } * lead.signum() * (1.0 + (lead.abs() - 1.0).min(10.0) * 0.1) / CAPTURE_TIME * 6.0 * DT;
                    f.progress = f.progress.clamp(-1.0, 1.0);
                }
                let owner = if f.progress >= 1.0 { 0 } else if f.progress <= -1.0 { 1 } else if f.owner == 0 && f.progress <= 0.0 || f.owner == 1 && f.progress >= 0.0 { -1 } else { f.owner };
                if owner != f.owner {
                    f.owner = owner;
                    let y = self.terrain.height(f.pos.0, f.pos.1);
                    self.events.push(Event { what: What::Flag, pos: [f.pos.0, y, f.pos.1], a: k as f32, b: owner as f32 });
                }
            }
        }
        if m.winner < 0 && m.mode < 2 {
            for f in m.flags.iter().filter(|f| f.owner >= 0) {
                m.score[f.owner as usize] += FLAG_POINTS * DT;
            }
        }
        for (_, team, kind, squad) in self.due(&mut m) {
            if m.pool[team as usize] <= 0 {
                continue;
            }
            m.pool[team as usize] -= 1;
            let goal = m.flags[m.squads[squad as usize].goal].pos;
            let p = self.arrive(&m, team, goal);
            let door = self.threshold_of(&m, team, p);
            let id = self.step_out(team, kind, p, door) as usize;
            self.units[id].squad = squad;
        }
        if m.winner < 0 && self.tick % 10 == 0 {
            if m.mode > 1 {
                self.judge(&mut m);
            }
            let mut left = [0u32; 2];
            self.units.iter().filter(|u| u.alive && soldier(u)).for_each(|u| left[u.team as usize] += 1);
            let fallen = self.kills[0] + self.kills[1];
            if fallen != m.blood.0 {
                m.blood = (fallen, self.tick);
            }
            let quiet = (self.tick - m.blood.1) as f32 * DT > RUNAWAYS.2;
            let siege = |t: usize| matches!(m.mode, 4 | 5) && self.owners.first().is_some_and(|o| *o as usize != t);
            let few = [0, 1].map(|t| RUNAWAYS.0.max((m.start as f32 * if siege(t) { LIFTED } else { RUNAWAYS.1 }) as u32));
            let here = self.units.get(self.player.id as usize).filter(|u| u.alive).map(|u| u.team as usize);
            for t in 0..2 {
                let rout = siege(t) && left[t] as f32 <= m.start as f32 * dial(dials::ROUT) && left[t] * 5 < left[1 - t];
                if (quiet || rout) && left[t] <= few[t] && left[t] < left[1 - t] && m.pool[t] <= 0 && here != Some(t) && self.stands[t].left <= 0.0 {
                    left[t] = 0;
                }
            }
            for t in 0..2 {
                if m.winner >= 0 {
                    break;
                } else if m.mode < 2 && m.score[t] >= m.limit {
                    (m.winner, m.by_score) = (t as i8, true);
                } else if left[1 - t] == 0 && m.pool[1 - t] <= 0 {
                    (m.winner, m.by_score) = (t as i8, m.both == 0 && m.taken.is_some_and(|k| k.0 as usize == t));
                }
            }
        }
        self.game = Some(m);
        if self.tick % 30 == 0 {
            self.command();
        }
        if self.tick % 75 == 0 {
            self.man_walls();
        }
        if self.tick % 10 == 0 {
            for (k, g) in self.terrain.works.gates.iter().enumerate() {
                let n = self.around(g.pos[0], g.pos[2], 7.0);
                let team = self.gates[k].team as usize;
                self.gates[k].open = n[1 - team] == 0 && (n[team] > 0 || self.let_out(team, &g.pos));
            }
        }
    }

    /// The place of one fresh man: from all over the castle or the camp, but not into the arms of the enemy.
    pub(super) fn arrive(&mut self, m: &Match, team: u8, goal: (f32, f32)) -> (f32, f32) {
        let p = self.gather(m, team, goal);
        if p != self.base[team as usize] && !self.owners.iter().zip(&self.terrain.works.castles).any(|(o, c)| *o == team && c.flag == p) {
            return p;
        }
        self.safe_home(team).unwrap_or(p)
    }

    /// One of the places of a side without enemies near it; besiegers take the quietest if there is none.
    pub(super) fn safe_home(&mut self, team: u8) -> Option<(f32, f32)> {
        let homes = self.homes(team);
        let foes = |p: &(f32, f32)| self.around(p.0, p.1, 45.0)[1 - team as usize];
        let safe: Vec<_> = homes.iter().copied().filter(|p| foes(p) == 0).collect();
        if safe.is_empty() {
            return self.camps.as_ref().filter(|c| c.0 == team).and_then(|c| c.1.iter().copied().min_by_key(|p| foes(p)));
        }
        Some(safe[(self.rand() * safe.len() as f32) as usize % safe.len()])
    }

    /// Where reinforcements for a goal appear: the base, or a safe flag that is closer.
    pub(super) fn gather(&self, m: &Match, team: u8, goal: (f32, f32)) -> (f32, f32) {
        let far = |p: (f32, f32)| (p.0 - goal.0).hypot(p.1 - goal.1);
        let safe = m.flags.iter().filter(|f| f.owner == team as i8 && f.count[1 - team as usize] == 0 && far(f.pos) > 1.0 && self.lets_in(f.pos, m)).map(|f| f.pos);
        safe.chain([self.base[team as usize]]).min_by(|a, b| far(*a).total_cmp(&far(*b))).unwrap()
    }
}
