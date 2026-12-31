//! The summoner of every people (U19) and what he calls: fighters (U20) and throwers (U21). They are no men of the
//! army: no score, no places in the queue, no flags, no captain. Their bodies are `Unit`s of no squad.
use super::*;
use super::men::Act;

pub const SUMMONER: u8 = 18;
pub const MINION: u8 = 19;
pub const THROWER: u8 = 20;

/// Seconds between two calls, how many come at once, how many of one summoner and of one side may live at once.
pub const CALL_WAIT: f32 = 12.0;
const CALLED: usize = 4;
const MOST: usize = 20;
const SIDE_MOST: usize = 400;
/// He calls when an enemy is this close to him, and keeps this far from them.
const CALL_NEAR: f32 = 90.0;
const SHY: f32 = 13.0;
/// What his summons attack lies this close to him.
const GUARDS: f32 = 45.0;
/// Seconds they last after he falls, and without ever having fought.
const CRUMBLE: f32 = 3.0;
const IDLE_LIFE: f32 = 60.0;

pub fn summoned(u: &Unit) -> bool {
    matches!(u.kind, MINION | THROWER)
}

/// Is he a man of the army: counted, scored, holding flags?
pub fn soldier(u: &Unit) -> bool {
    !civil(u) && !summoned(u)
}

impl Sim {
    /// Every summoner who is ready and has enemies near calls.
    pub(super) fn step_summons(&mut self) {
        for i in 0..self.units.len() {
            let u = self.units[i];
            if u.kind != SUMMONER || !u.alive {
                continue;
            }
            if i as u32 == self.player.id {
                self.units[i].spell -= DT; // he calls with his own button
            } else if u.spell <= 0.0 && (self.tick as usize + i) % 15 == 0 && u.stun <= 0.0
                && self.coarse.nearest(1 - u.team as usize, u.pos[0], u.pos[2], CALL_NEAR, 1.0, |_, d| Some(d)) != NONE
                && self.call_summons(i, (u.pos[0], u.pos[2]))
            {
                let u = &mut self.units[i];
                (u.spell, u.anim, u.anim_t, u.stun) = (CALL_WAIT, ANIM_ATTACK + 1, 0.0, 0.6);
            }
        }
    }

    /// Summons of summoner `i` that are alive.
    pub fn summons_of(&self, i: usize) -> usize {
        let seed = self.units[i].seed;
        self.units.iter().filter(|u| u.alive && summoned(u) && u.lord == i as u32 && u.lord_seed == seed).count()
    }

    /// Calls up to four around a place. False when there is no room for any.
    pub(super) fn call_summons(&mut self, i: usize, at: (f32, f32)) -> bool {
        let lord = self.units[i];
        let side = self.units.iter().filter(|u| u.alive && u.team == lord.team && summoned(u)).count();
        let own = self.summons_of(i);
        let n = CALLED.min(MOST.saturating_sub(own)).min(SIDE_MOST.saturating_sub(side));
        for k in 0..n {
            // Fighters and throwers in turn, so that both stay half of them.
            let kind = if (own + k) % 2 == 0 { MINION } else { THROWER };
            let a = lord.yaw + (k as f32 - 1.5) * 0.9;
            let id = self.spawn(lord.team, kind, at.0 + a.sin() * 2.4, at.1 + a.cos() * 2.4, 0.4) as usize;
            let u = &mut self.units[id];
            (u.lord, u.lord_seed, u.fade, u.yaw, u.prev_yaw) = (i as u32, lord.seed, IDLE_LIFE, lord.yaw, lord.yaw);
            let pos = u.pos;
            self.tell(What::Summon, pos, k as f32, lord.team as f32);
        }
        n > 0
    }

    /// A summon falls to dust: no blow, no score.
    pub(super) fn crumble(&mut self, i: usize) {
        let tick = self.tick;
        let u = &mut self.units[i];
        if !u.alive {
            return;
        }
        (u.alive, u.hp, u.died, u.anim, u.anim_t, u.vel) = (false, 0.0, tick, ANIM_DEATH + (u.seed % 2) as u8, 0.0, [0.0; 2]);
        self.corpses.push_back(i as u32);
    }

    /// Where a summoner would rather walk: away from an enemy who is close.
    pub(super) fn shy(&self, u: &Unit, want: [f32; 2]) -> [f32; 2] {
        let j = self.coarse.nearest(1 - u.team as usize, u.pos[0], u.pos[2], SHY, 1.0, |_, d| Some(d));
        let Some(o) = self.units.get(j as usize) else { return want };
        let (dx, dz) = (u.pos[0] - o.pos[0], u.pos[2] - o.pos[2]);
        let l = dx.hypot(dz).max(0.1);
        if l < 2.4 { want } else { [dx / l, dz / l] } // caught: he stands and strikes
    }

    /// One summon after this tick: at the enemy near his summoner, else at his side. Returns whether he crumbles.
    pub(super) fn minion(&self, i: usize, u: &mut Unit, terrain: &Terrain, acts: &mut Vec<Act>) {
        let def = self.defs[u.team as usize][u.kind as usize];
        u.cooldown -= DT;
        u.stun -= DT;
        u.poise -= DT;
        let lord = self.units.get(u.lord as usize).filter(|l| l.alive && l.seed == u.lord_seed && l.kind == SUMMONER);
        if lord.is_none() {
            u.gone += DT;
        }
        if u.arm == 0 {
            u.fade -= DT;
        }
        if u.gone > CRUMBLE + (u.seed % 16) as f32 * 0.1 || u.fade <= 0.0 {
            acts.push(Act::Crumble);
            return;
        }
        if !self.owners.is_empty() {
            u.deck = terrain.deck_at(u.pos[0], u.pos[2], u.pos[1]);
        }
        let home = lord.map_or(u.pos, |l| l.pos);
        let near = |t: &Unit| t.alive && t.team != u.team && dist2(&t.pos, &home) < GUARDS * GUARDS;
        if (self.tick as usize + i) % 15 == 0 {
            u.target = self.find_target(i, u, GUARDS, true, false, true, &[]);
        }
        if self.units.get(u.target as usize).is_some_and(|t| !near(t)) {
            u.target = NONE;
        }
        let mut want = [0.0; 2];
        let mut facing = None;
        if let Some(t) = self.units.get(u.target as usize) {
            let (dx, dz) = (t.pos[0] - u.pos[0], t.pos[2] - u.pos[2]);
            let l = dx.hypot(dz).max(0.01);
            let reach = if def.ranged { def.range } else { def.range + DEFS[t.kind as usize].wide - 0.45 };
            if l > reach || !def.ranged && !level(u, t) {
                want = self.straight(u, (t.pos[0], t.pos[2]), f32::MAX).unwrap_or([dx / l, dz / l]);
            } else {
                facing = Some(dx.atan2(dz));
                if u.cooldown <= 0.0 && u.strike < 0.0 && u.stun <= 0.0 {
                    u.cooldown = def.interval * (0.9 + 0.2 * (u.seed % 100) as f32 * 0.01);
                    (u.strike, u.anim, u.anim_t, u.arm) = (CONTACT, ANIM_ATTACK + (self.tick % 4) as u8, 0.0, 1);
                }
            }
        } else {
            let a = (u.seed % 628) as f32 * 0.01;
            let r = 2.0 + (u.seed / 628 % 30) as f32 * 0.1;
            let (dx, dz) = (home[0] + a.sin() * r - u.pos[0], home[2] + a.cos() * r - u.pos[2]);
            let l = dx.hypot(dz);
            if l > 1.0 {
                let k = (l / 4.0).min(1.0) / l;
                want = self.straight(u, (u.pos[0] + dx, u.pos[2] + dz), f32::MAX).unwrap_or([dx * k, dz * k]);
            }
        }
        if u.strike >= 0.0 {
            u.strike -= DT;
            if u.strike < 0.0 {
                if let Some(t) = self.units.get(u.target as usize).filter(|t| t.alive && t.team != u.team) {
                    if def.ranged {
                        acts.push(Act::Shoot(u.target));
                    } else if gap(t, &DEFS[t.kind as usize], u.pos[0], u.pos[2]) < def.range + 0.6 && level(u, t) {
                        acts.push(Act::Hit(u.target, def.damage, u.pos));
                    }
                }
            }
        }
        if u.stun > 0.0 {
            want = [0.0; 2];
        } else if !self.owners.is_empty() && u.deck == NONE {
            want = terrain.around(&u.pos, want);
        }
        let push = self.crowd(i, u, def.wide * 1.1);
        let s = def.speed * if u.slow > 0.0 { 0.5 } else { 1.0 } * self.mire(u, false);
        for a in 0..2 {
            u.vel[a] += (want[a] * s + push[a] * 5.0 - u.vel[a]) * (10.0 * DT);
        }
        let vel = u.vel;
        slide(u, terrain, vel, false, &self.shut[u.team as usize]);
        settle(u, terrain);
        let moving = u.vel[0].hypot(u.vel[1]) > 0.6;
        match facing {
            Some(y) => u.yaw = turn(u.yaw, y, 10.0 * DT),
            None if moving && u.stun <= 0.0 => u.yaw = turn(u.yaw, u.vel[0].atan2(u.vel[1]), 10.0 * DT),
            None => {}
        }
        let attacking = (ANIM_ATTACK..ANIM_HIT).contains(&u.anim) && u.anim_t < ATTACK_TIME.min(def.interval * 0.9);
        if u.stun <= 0.0 && !(attacking && (!moving || u.strike >= 0.0)) {
            let a = if moving { ANIM_RUN } else { ANIM_IDLE };
            if a != u.anim {
                (u.anim, u.anim_t) = (a, (u.seed % 100) as f32 * 0.01);
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// A flat field with one summoner of team 0 and one swordsman of team 1, `far` metres ahead.
    fn field(far: f32) -> (Sim, usize, usize) {
        let m = crate::land::world::Map::of("L01", 5, [0; 2]);
        let mut s = Sim::new(m.terrain, m.bases);
        let c = (s.terrain.size * 0.5, s.terrain.size * 0.5);
        let a = s.spawn(0, SUMMONER, c.0, c.1, 0.0) as usize;
        let b = s.spawn(1, 0, c.0, c.1 + far, 0.0) as usize;
        (s, a, b)
    }

    /// Runs `secs`, the enemy kept alive and in his place.
    fn hold(s: &mut Sim, b: usize, secs: f32) -> usize {
        let at = s.units[b].pos;
        let mut most = 0;
        for _ in 0..(secs / DT) as usize {
            let u = &mut s.units[b];
            (u.pos, u.hp, u.alive, u.stun) = (at, 1e7, true, 9.0);
            s.step();
            s.events.clear();
            most = most.max(s.units.iter().filter(|u| u.alive && summoned(u)).count());
        }
        most
    }

    #[test]
    fn summoner_calls_four_and_never_more_than_twenty() {
        let (mut s, a, b) = field(80.0);
        assert_eq!(hold(&mut s, b, 2.0), 4);
        assert_eq!(s.units.iter().filter(|u| u.alive && u.kind == THROWER).count(), 2);
        assert_eq!(s.alive(), 2, "summons are not men of the army");
        assert!(hold(&mut s, b, 90.0) <= MOST);
        assert!(s.summons_of(a) <= MOST);
    }

    #[test]
    fn summons_crumble_with_their_summoner_and_score_nothing() {
        let (mut s, a, b) = field(80.0);
        hold(&mut s, b, 2.0);
        assert_eq!(s.summons_of(a), 4);
        s.hurt(a, 1e6, None, NONE);
        let kills = s.kills;
        hold(&mut s, b, 6.0);
        assert_eq!(s.units.iter().filter(|u| u.alive && summoned(u)).count(), 0);
        assert_eq!(s.kills, kills);
    }

    #[test]
    fn a_battle_with_summoners_ends() {
        let m = crate::land::world::Map::of("L01", 5, [0; 2]);
        let mut s = Sim::new(m.terrain, m.bases);
        let mut counts = [vec![0; KINDS], vec![0; KINDS]];
        (counts[0][0], counts[0][SUMMONER as usize], counts[1][0]) = (40, 2, 6);
        s.start_counts(&m.flags, counts, [0; 2], 1e9);
        for t in 0..30 * 600 {
            s.step();
            s.events.clear();
            if s.game.as_ref().is_some_and(|g| g.winner >= 0) {
                println!("ended after {} s", t / 30);
                return;
            }
        }
        panic!("no end, {} alive", s.alive());
    }
}
