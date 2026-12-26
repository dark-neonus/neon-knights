//! The hero's skills, SPEC section 11. Only the player can be a hero, so there is one set of them.
use super::*;

pub const SKILL_COUNT: usize = 28;
const STEEL: usize = 0;
const WHIRL: usize = 1;
const THIRST: usize = 2;
const EARTH: usize = 3;
const EXECUTE: usize = 4;
const LEAP: usize = 5;
const EMBER: usize = 6;
const RAIN: usize = 7;
const BRAND: usize = 8;
const QUICK: usize = 9;
const BOLT: usize = 10;
const PHOENIX: usize = 11;
const SKIN: usize = 12;
const NOVA: usize = 13;
const STEED: usize = 14;
const BREATH: usize = 15;
const GUARD: usize = 16;
const BANNER: usize = 17;
const EVADE: usize = 18;
const BLINK: usize = 19;
const STAB: usize = 20;
const DRAIN: usize = 21;
const RAISE: usize = 22;
const TERROR: usize = 23;
const BATS: usize = 24;
const GIANT: usize = 25;
const VORTEX: usize = 26;
const DOME: usize = 27;
/// Skills that are used with a key, and seconds until they can be used again.
pub const ACTIVE: [(usize, f32); ACTIVES] = [(WHIRL, 14.0), (LEAP, 10.0), (RAIN, 28.0), (BOLT, 12.0), (NOVA, 18.0), (GUARD, 50.0),
    (BLINK, 6.0), (DRAIN, 14.0), (RAISE, 45.0), (TERROR, 24.0), (BATS, 30.0), (GIANT, 60.0), (VORTEX, 30.0), (DOME, 35.0)];
pub const ACTIVES: usize = 14;
const GUARDS: usize = 8;
const GUARD_TIME: f32 = 25.0;
/// Radius of the dome that stops arrows and stones.
pub const DOME_R: f32 = 9.0;

pub struct Magic {
    pub ranks: [u8; SKILL_COUNT],
    pub wait: [f32; ACTIVES],
    /// Number of the active skill to use, from 1.
    pub cast: u8,
    /// The player cannot be hurt and hardly waits for weapons and skills.
    pub cheat: bool,
    pub whirl: f32,
    /// Seconds left as a swarm of bats, as a giant, and of the dome.
    pub bats: f32,
    pub giant: f32,
    pub dome: f32,
    pub vortex: f32,
    vortex_at: [f32; 3],
    /// Seconds in the air of a leap.
    leap: f32,
    rain: f32,
    rain_at: [f32; 3],
    pub reborn: bool,
    /// He would have died a moment ago.
    rise: bool,
    /// Summoned men: number, seed, seconds left.
    guards: Vec<(u32, u32, f32)>,
}

impl Default for Magic {
    fn default() -> Self {
        Self { ranks: [0; SKILL_COUNT], wait: [0.0; ACTIVES], cast: 0, cheat: false, whirl: 0.0, bats: 0.0, giant: 0.0, dome: 0.0, vortex: 0.0, vortex_at: [0.0; 3], leap: 0.0, rain: 0.0, rain_at: [0.0; 3], reborn: false, rise: false, guards: vec![] }
    }
}

impl Sim {
    /// Rank of a skill, 0 if the player is no hero now.
    fn rank(&self, k: usize) -> f32 {
        if self.units.get(self.player.id as usize).is_some_and(|u| u.kind == HERO) { self.magic.ranks[k] as f32 } else { 0.0 }
    }

    pub fn learn(&mut self, ranks: &[u8]) {
        let factor = |r: &[u8; SKILL_COUNT]| 1.0 + 0.12 * r[SKIN] as f32;
        let old = factor(&self.magic.ranks);
        for (k, r) in self.magic.ranks.iter_mut().enumerate() {
            *r = ranks.get(k).copied().unwrap_or(0).min(3);
        }
        self.defs[0][HERO as usize].hp *= factor(&self.magic.ranks) / old;
    }

    /// The hero's weapon with everything he has learned.
    pub(super) fn skilled(&self, mut def: UnitDef, item: u8) -> UnitDef {
        let r = |k: usize| self.magic.ranks[k] as f32;
        def.damage *= if item == 3 { 1.0 + 0.12 * r(EMBER) } else { 1.0 + 0.10 * r(STEEL) };
        def.interval *= 1.0 - 0.2 * r(QUICK).min(1.0);
        if self.magic.giant > 0.0 {
            def.damage *= 1.8;
            def.range *= if def.ranged { 1.0 } else { 1.7 };
            def.scale *= 1.7;
            def.tall *= 1.7;
        }
        def
    }

    pub(super) fn ember(&self) -> f32 {
        1.0 + 0.12 * self.rank(EMBER)
    }

    pub(super) fn earth(&self) -> f32 {
        1.0 + 0.4 * self.rank(EARTH).min(1.0)
    }

    pub(super) fn steed(&self) -> f32 {
        1.0 + 0.3 * self.rank(STEED).min(1.0)
    }

    pub(super) fn quiet(&self) -> f32 {
        if self.rank(BREATH) > 0.0 { REST * 0.25 } else { REST }
    }

    /// Part of the harm that reaches the hero. `aimed`: it came from someone.
    pub(super) fn ward(&mut self, aimed: bool) -> f32 {
        if self.magic.cheat || self.magic.bats > 0.0 || aimed && self.rand() < 0.12 * self.rank(EVADE) { 0.0 } else if self.magic.giant > 0.0 { 0.5 } else { 1.0 }
    }

    /// More harm to the weak and from behind, and fire on the blade.
    pub(super) fn sharpen(&mut self, i: usize, damage: f32, from: bool) -> f32 {
        if !from {
            return damage;
        }
        if self.rank(BRAND) > 0.0 && self.player.item == 0 {
            let by = self.player.id;
            let u = &mut self.units[i];
            (u.burn, u.burnt_by, u.burn_harm) = (4.0, by, 9.0);
        }
        let (u, h) = (&self.units[i], &self.units[self.player.id as usize]);
        let (dx, dz) = (u.pos[0] - h.pos[0], u.pos[2] - h.pos[2]);
        let behind = dx * u.yaw.sin() + dz * u.yaw.cos() > 0.5 * dx.hypot(dz);
        damage * if self.rank(EXECUTE) > 0.0 && u.hp < 0.35 * self.defs[u.team as usize][u.kind as usize].hp { 2.0 } else { 1.0 } * if behind && self.rank(STAB) > 0.0 { 2.0 } else { 1.0 }
    }

    pub(super) fn feast(&mut self) {
        if self.rank(THIRST) > 0.0 {
            let most = self.defs[0][HERO as usize].hp;
            let u = &mut self.units[self.player.id as usize];
            u.hp = (u.hp + 12.0).min(most);
        }
    }

    /// Once in every life he rises from the flames instead of dying.
    pub(super) fn reborn(&mut self) -> bool {
        if self.rank(PHOENIX) == 0.0 || self.magic.reborn {
            return false;
        }
        (self.magic.reborn, self.magic.rise) = (true, true);
        true
    }

    /// A new life of the player.
    pub(super) fn fresh(&mut self) {
        (self.magic.bats, self.magic.giant, self.magic.dome, self.magic.vortex) = (0.0, 0.0, 0.0, 0.0);
        (self.magic.reborn, self.magic.rise, self.magic.whirl, self.magic.leap, self.magic.rain) = (false, false, 0.0, 0.0, 0.0);
    }

    /// Where he looks, at most this far.
    fn aimed(&self, u: &Unit, most: f32) -> [f32; 3] {
        let (yaw, pitch) = (self.player.input.yaw, self.player.input.pitch);
        let mut p = [u.pos[0], u.pos[1] + 2.4, u.pos[2]];
        for _ in 0..most as u32 {
            p = [p[0] + yaw.sin() * pitch.cos(), p[1] + pitch.sin(), p[2] + yaw.cos() * pitch.cos()];
            if p[1] < self.terrain.height(p[0], p[2]) {
                break;
            }
        }
        [p[0], self.terrain.height(p[0], p[2]), p[2]]
    }

    fn enemies(&self, at: [f32; 3], r: f32) -> Vec<(f32, usize)> {
        let mut v = vec![];
        self.bodies(at[0], at[2], r, |j| {
            let o = &self.units[j];
            let l = gap(o, &DEFS[o.kind as usize], at[0], at[2]);
            if o.alive && o.team != 0 && l < r && (o.pos[1] - at[1]).abs() < 6.0 {
                v.push((l, j));
            }
        });
        v.sort_by(|a, b| a.0.total_cmp(&b.0));
        v
    }

    pub(super) fn step_magic(&mut self) {
        for w in &mut self.magic.wait {
            *w = (*w - DT).max(0.0);
        }
        self.dismiss();
        let cast = std::mem::take(&mut self.magic.cast) as usize;
        let id = self.player.id;
        let Some(u) = self.units.get(id as usize).filter(|u| u.alive && u.kind == HERO).copied() else { return };
        let hit = DEFS[0].damage * 2.0 * (1.0 + 0.10 * self.magic.ranks[STEEL] as f32);
        let free = u.mount == 0 && self.player.engine == 0 && u.ladder == 0 && u.chill <= 0.0;
        if let Some((skill, wait)) = cast.checked_sub(1).and_then(|c| ACTIVE.get(c)).copied().filter(|(k, _)| free && self.magic.ranks[*k] > 0 && self.magic.wait[cast - 1] <= 0.0) {
            let mut done = true;
            match skill {
                WHIRL => self.magic.whirl = 3.0,
                LEAP => {
                    self.magic.leap = DT;
                    self.player.fall = 9.0;
                    self.player.horse = false;
                }
                RAIN => (self.magic.rain, self.magic.rain_at) = (4.0, self.aimed(&u, 75.0)),
                BOLT => done = self.lightning(&u, hit * 2.0),
                NOVA => {
                    for (_, j) in self.enemies(u.pos, 14.0) {
                        let o = &mut self.units[j];
                        o.slow = 7.0;
                        if o.kind != BEAST {
                            (o.chill, o.strike) = (4.5, -1.0);
                        }
                        self.hurt(j, 30.0, Some([u.pos[0], self.units[j].pos[1], u.pos[2]]), id);
                    }
                }
                BLINK => {
                    let (sin, cos) = self.player.input.yaw.sin_cos();
                    let mut p = u.pos;
                    for _ in 0..20 {
                        let (x, z) = (p[0] + sin, p[2] + cos);
                        let y = self.terrain.floor(x, z, p[1] + 0.8);
                        if self.terrain.is_blocked(x, z) || (y - p[1]).abs() > 2.0 {
                            break;
                        }
                        p = [x, y, z];
                    }
                    done = dist2(&p, &u.pos) > 4.0;
                    if done {
                        let o = &mut self.units[id as usize];
                        (o.pos, o.prev) = (p, p);
                        self.tell(What::Skill, p, BLINK as f32, 1.0);
                    }
                }
                DRAIN => {
                    let near: Vec<usize> = self.enemies(u.pos, 15.0).into_iter().take(8).map(|e| e.1).collect();
                    done = !near.is_empty();
                    for j in near {
                        let p = self.units[j].pos;
                        self.tell(What::Bolt, [p[0], p[1] + 1.2, p[2]], 0.0, 1.0);
                        self.tell(What::Bolt, [u.pos[0], u.pos[1] + 1.6, u.pos[2]], 1.0, 1.0);
                        self.hurt(j, 45.0, Some([u.pos[0], p[1], u.pos[2]]), id);
                        let most = self.defs[0][HERO as usize].hp;
                        let o = &mut self.units[id as usize];
                        o.hp = (o.hp + 16.0).min(most);
                    }
                }
                RAISE => {
                    let dead: Vec<u32> = self.corpses.iter().copied().filter(|c| { let o = &self.units[*c as usize]; !o.alive && o.kind != BEAST && o.kind != HERO && dist2(&o.pos, &u.pos) < 400.0 }).take(12).collect();
                    done = !dead.is_empty();
                    for c in dead {
                        let o = self.units[c as usize];
                        // The body itself gets up, so nothing stays where it lay.
                        self.units[c as usize].pos[1] -= 60.0;
                        self.units[c as usize].prev[1] -= 60.0;
                        let g = self.spawn(0, o.kind, o.pos[0], o.pos[2], 0.1);
                        let seed = self.units[g as usize].seed;
                        self.magic.guards.push((g, seed, GUARD_TIME + 10.0));
                        self.tell(What::Skill, o.pos, RAISE as f32, 1.0);
                    }
                }
                TERROR => {
                    for (_, j) in self.enemies(u.pos, 18.0) {
                        let o = &mut self.units[j];
                        if o.kind != BEAST {
                            (o.fear, o.strike) = (5.5, -1.0);
                        }
                    }
                }
                BATS => (self.magic.bats, self.player.fall, self.player.horse) = (6.0, 7.0, false),
                GIANT => {
                    self.magic.giant = 15.0;
                    let most = self.defs[0][HERO as usize].hp;
                    let o = &mut self.units[id as usize];
                    o.hp = (o.hp + 0.5 * most).min(most);
                }
                VORTEX => (self.magic.vortex, self.magic.vortex_at) = (4.0, self.aimed(&u, 55.0)),
                DOME => self.magic.dome = 12.0,
                _ => {
                    for k in 0..GUARDS {
                        let a = u.yaw + k as f32 * std::f32::consts::TAU / GUARDS as f32;
                        let g = self.spawn(0, 4, u.pos[0] + a.sin() * 3.5, u.pos[2] + a.cos() * 3.5, 0.6);
                        let o = &mut self.units[g as usize];
                        (o.yaw, o.prev_yaw) = (u.yaw, u.yaw);
                        self.magic.guards.push((g, o.seed, GUARD_TIME));
                    }
                }
            }
            if done {
                self.magic.wait[cast - 1] = if self.magic.cheat { 0.3 } else { wait };
                self.tell(What::Skill, if skill == RAIN { self.magic.rain_at } else if skill == VORTEX { self.magic.vortex_at } else { u.pos }, skill as f32, 0.0);
            }
        }
        if self.magic.rise {
            self.magic.rise = false;
            self.tell(What::Skill, u.pos, PHOENIX as f32, 0.0);
            self.burst(u.pos, 10.0, 160.0, 0, id, Some([BURN, BURN_HARM]));
        }
        self.magic.giant -= DT;
        if self.magic.bats > 0.0 {
            self.magic.bats -= DT;
            let (yaw, pitch) = (self.player.input.yaw, self.player.input.pitch);
            let high = u.pos[1] - self.terrain.height(u.pos[0], u.pos[2]);
            self.player.fall = if self.magic.bats <= 0.0 { 0.0 } else if high > 55.0 { -2.0 } else { pitch.sin() * 15.0 + 1.0 };
            self.units[id as usize].shove = [yaw.sin() * pitch.cos() * 16.0, yaw.cos() * pitch.cos() * 16.0];
        }
        if self.magic.dome > 0.0 {
            self.magic.dome -= DT;
            let inside = |p: &[f32; 3]| dist2(p, &u.pos) < DOME_R * DOME_R;
            let stopped: Vec<[f32; 3]> = self.arrows.iter().filter(|a| a.team != 0 && inside(&a.pos)).map(|a| a.pos).collect();
            self.arrows.retain(|a| a.team == 0 || !inside(&a.pos));
            self.stones.retain(|a| a.team == 0 || !inside(&a.pos));
            for p in stopped {
                self.tell(What::Block, p, 0.0, 0.0);
            }
        }
        if self.magic.vortex > 0.0 {
            self.magic.vortex -= DT;
            let c = self.magic.vortex_at;
            for (_, j) in self.enemies(c, 17.0) {
                let o = &mut self.units[j];
                if o.kind != BEAST {
                    let (dx, dz) = (c[0] - o.pos[0], c[2] - o.pos[2]);
                    let l = dx.hypot(dz).max(0.8);
                    // Inwards, and round about.
                    o.shove = [(dx * 6.5 + dz * 4.0) / l, (dz * 6.5 - dx * 4.0) / l];
                    (o.stun, o.strike) = (0.3, -1.0);
                }
            }
            if self.magic.vortex <= 0.0 {
                self.tell(What::Blast, [c[0], c[1] + 1.0, c[2]], 9.0, 0.0);
                self.burst(c, 9.0, 190.0, 0, id, None);
            }
        }
        if self.magic.whirl > 0.0 {
            self.magic.whirl -= DT;
            if self.tick % 8 == 0 {
                self.tell(What::Swing, u.pos, HERO as f32, 0.0);
                for (_, j) in self.enemies(u.pos, 4.4).into_iter().take(14) {
                    self.hurt(j, hit * 0.75, Some(u.pos), id);
                }
            }
        }
        if self.magic.leap > 0.0 {
            self.magic.leap += DT;
            if self.player.air > 0.05 || self.magic.leap < 0.3 {
                self.units[id as usize].shove = [u.yaw.sin() * 13.0, u.yaw.cos() * 13.0];
            } else {
                self.magic.leap = 0.0;
                self.units[id as usize].shove = [0.0; 2];
                let r = WAVE * 1.25 * self.earth();
                self.tell(What::Wave, u.pos, r, 1.0);
                self.burst(u.pos, r, hit * 3.2, 0, id, None);
            }
        }
        if self.magic.rain > 0.0 {
            self.magic.rain -= DT;
            if self.tick % 8 == 0 {
                let (a, l) = (self.rand() * 6.283, 12.0 * self.rand().sqrt());
                let c = self.magic.rain_at;
                let pos = [c[0] + a.sin() * l - 14.0, c[1] + 48.0, c[2] + a.cos() * l];
                let k = self.ember();
                self.arrows.push(Arrow { pos, prev: pos, vel: [11.0, -34.0, 0.0], team: 0, damage: 150.0 * k, life: 4.0, by: id, fire: true, blast: 5.5 * k, pierce: false });
            }
        }
        if self.magic.ranks[BANNER] > 0 && self.tick % 30 == 0 {
            let mut near = vec![];
            self.coarse.each(u.pos[0], u.pos[2], 15.0, |j| {
                if self.units[j].alive && self.units[j].team == 0 && j as u32 != id && dist2(&self.units[j].pos, &u.pos) < 225.0 {
                    near.push(j);
                }
            });
            for j in near {
                let o = &mut self.units[j];
                let most = self.defs[0][o.kind as usize].hp;
                (o.hp, o.slow, o.burn) = ((o.hp + 0.04 * most).min(most), 0.0, 0.0);
            }
        }
    }

    /// Jumps from man to man. False if nobody is near enough.
    fn lightning(&mut self, u: &Unit, damage: f32) -> bool {
        let yaw = self.player.input.yaw;
        let first = self.enemies(u.pos, 45.0).into_iter().filter_map(|(l, j)| {
            let o = &self.units[j];
            let ahead = ((o.pos[0] - u.pos[0]) * yaw.sin() + (o.pos[2] - u.pos[2]) * yaw.cos()) / dist2(&o.pos, &u.pos).sqrt().max(0.1);
            (ahead > 0.8).then_some((l * (2.0 - ahead), j))
        }).min_by(|a, b| a.0.total_cmp(&b.0));
        let Some((_, mut j)) = first else { return false };
        let mut hit = vec![];
        self.tell(What::Bolt, [u.pos[0], u.pos[1] + 2.2, u.pos[2]], 0.0, 0.0);
        for n in 0..10 {
            hit.push(j);
            let p = self.units[j].pos;
            self.tell(What::Bolt, [p[0], p[1] + DEFS[self.units[j].kind as usize].tall * 0.6, p[2]], n as f32 + 1.0, 0.0);
            self.hurt(j, damage * 0.94f32.powi(n), Some([p[0] - yaw.sin(), p[1], p[2] - yaw.cos()]), self.player.id);
            let Some((_, next)) = self.enemies(p, 11.0).into_iter().find(|(_, k)| !hit.contains(k)) else { break };
            j = next;
        }
        true
    }

    /// The summoned vanish when their time is over.
    fn dismiss(&mut self) {
        let mut all = std::mem::take(&mut self.magic.guards);
        all.retain_mut(|(id, seed, left)| {
            *left -= DT;
            let Some(u) = self.units.get_mut(*id as usize).filter(|u| u.alive && u.seed == *seed) else { return false };
            if *left > 0.0 {
                return true;
            }
            (u.alive, u.hp, u.anim, u.anim_t, u.died) = (false, 0.0, ANIM_DEATH, 0.0, self.tick);
            self.corpses.push_back(*id);
            false
        });
        self.magic.guards = all;
    }

    /// Places of the summoned.
    pub fn guards(&self) -> impl Iterator<Item = &Unit> {
        self.magic.guards.iter().filter_map(|(i, seed, _)| self.units.get(*i as usize).filter(|u| u.alive && u.seed == *seed))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn hero(ranks: [u8; SKILL_COUNT]) -> Sim {
        let mut s = Sim::new(Terrain::generate(512.0, 7), [(230.0, 256.0), (300.0, 256.0)]);
        s.learn(&ranks);
        assert!(s.enter(HERO, 0));
        s.step();
        s
    }

    /// Every active skill does what it says, and only for a hero who has learned it.
    #[test]
    fn active_skills_work() {
        for k in 0..ACTIVES as u8 {
            for learned in [true, false] {
                let mut s = hero([learned as u8; SKILL_COUNT]);
                let p = s.units[s.player.id as usize].pos;
                s.player.input.yaw = 0.0;
                s.player.input.pitch = -0.35;
                let foes: Vec<usize> = (0..12).map(|i| s.spawn(1, 0, p[0] + (i % 4) as f32 - 1.5, p[2] + 3.0 + (i / 4) as f32 * 1.5, 0.1) as usize).collect();
                for i in &foes {
                    s.units[*i].stun = 9.0;
                }
                if k == 8 {
                    for i in &foes[..6] {
                        s.hurt(*i, 900.0, None, NONE);
                    }
                }
                s.step();
                s.magic.cast = k + 1;
                s.step();
                assert_eq!(s.magic.wait[k as usize] > 0.0, learned, "skill {k}");
                let summoned = s.guards().count();
                let frozen = foes.iter().filter(|i| s.units[**i].chill > 0.0).count();
                let (tall, dome) = (s.player_def(&s.units[s.player.id as usize]).tall, s.magic.dome > 0.0);
                for _ in 0..150 {
                    s.step();
                }
                let far = dist2(&s.units[s.player.id as usize].pos, &p).sqrt();
                let gone = foes.iter().map(|i| dist2(&s.units[*i].pos, &p).sqrt()).sum::<f32>() / 12.0;
                let harm: f32 = foes.iter().map(|i| 100.0 - s.units[*i].hp).sum();
                println!("skill {k} learned {learned}: harm {harm}, frozen {frozen}, summoned {summoned}, moved {far:.1}, foes at {gone:.1}");
                if learned {
                    assert!(match k { 4 => frozen == 12, 5 => summoned == GUARDS, 6 => far > 3.0, 8 => summoned == 6, 9 => gone > 8.0, 10 => far > 20.0, 11 => tall > 4.0, 13 => dome, _ => harm > 150.0 }, "skill {k}: {harm}");
                }
            }
        }
    }

    #[test]
    fn passive_skills_work() {
        let mut s = hero([1; SKILL_COUNT]);
        let id = s.player.id as usize;
        assert!((s.units[id].hp - DEFS[11].hp * 1.12).abs() < 0.1);
        s.hurt(id, 9000.0, None, NONE);
        assert!(s.units[id].alive && s.player.id == id as u32, "rises once");
        s.step();
        s.hurt(id, 9000.0, None, NONE);
        assert!(s.player.id == NONE, "but not twice");
        s.learn(&[0; SKILL_COUNT]);
        assert!((s.defs[0][11].hp - DEFS[11].hp).abs() < 0.1);
        assert!(s.enter(0, 0));
        s.learn(&[1; SKILL_COUNT]);
        assert_eq!(s.rank(STEEL), 0.0, "a common soldier has none of it");
    }

    #[test]
    fn cheats_work() {
        let mut s = hero([1; SKILL_COUNT]);
        s.magic.cheat = true;
        let id = s.player.id as usize;
        let hp = s.units[id].hp;
        s.hurt(id, 9000.0, None, NONE);
        assert_eq!(s.units[id].hp, hp);
        s.magic.cast = 1;
        s.player.input.attack = 1.0;
        s.step();
        assert!(s.magic.wait[0] > 0.0 && s.magic.wait[0] <= 0.3 && s.units[id].cooldown <= 0.25);
        s.give_up();
        assert!(s.player.id == NONE, "he can still give up");
    }
}
