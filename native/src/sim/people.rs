//! The people of the castles: they work at their places and run from enemies. They never march
//! nor attack; only one who is hit and cannot get away strikes back.
use super::*;

/// Peasant man and woman.
const FOLK: [u8; 2] = [14, 15];
/// Most people of one castle.
const MOST: usize = 44;
/// Metres at which they run from an enemy.
const FRIGHT: f32 = 38.0;
/// One who was hit and has an enemy within so many metres strikes back, for so many seconds.
pub(super) const CORNERED: f32 = 2.5;
pub(super) const ANGRY: f32 = 3.0;

/// Lives in the castle and is no soldier: he counts for no flag, no gate, no victory.
pub fn civil(u: &Unit) -> bool {
    FOLK.contains(&u.kind) && u.squad == NONE
}

impl Sim {
    /// Fills the castles with their people. Call after `start`.
    pub fn settle_people(&mut self) {
        let t = self.terrain.clone();
        for (c, team) in self.owners.clone().into_iter().enumerate() {
            let mut places: Vec<usize> = (0..t.works.places.len()).filter(|k| t.works.places[*k].castle as usize == c && t.works.places[*k].kind < 7 && !t.is_blocked(t.works.places[*k].x, t.works.places[*k].z)).collect();
            while places.len() > MOST {
                let k = (self.rand() * places.len() as f32) as usize % places.len();
                places.swap_remove(k);
            }
            for k in places {
                let p = &t.works.places[k];
                let kind = FOLK[(self.rand() < 0.5) as usize];
                let i = self.spawn(team, kind, p.x, p.z, 0.3) as usize;
                self.units[i].mark = k as u32;
            }
        }
    }

    /// One of the people after this tick. None: he fights like a soldier.
    pub(super) fn folk(&self, i: usize, u: &Unit, terrain: &Terrain) -> Option<Unit> {
        let goes = self.leaving(u, None).is_some();
        if !goes && (self.tick + i as u32) % 12 != 0 && u.fear <= 0.0 && u.hunt == NONE && u.anim >= ANIM_WORK && u.flash <= 0.0 && u.bow <= 0.0 {
            return Some(*u); // at work
        }
        let mut u = *u;
        if (self.tick + i as u32) % 12 == 0 || u.bow > 0.0 { // beaten he looks all the time
            u.hunt = self.coarse.nearest(1 - u.team as usize, u.pos[0], u.pos[2], FRIGHT, 1.0, |o, d| ((o.y - u.pos[1]).abs() < 9.0).then_some(d));
        }
        let foe = self.units.get(u.hunt as usize).filter(|t| t.alive && t.team != u.team);
        // `bow` here: seconds he is still ready to defend himself.
        if (u.bow > 0.0 || u.strike >= 0.0) && u.fear <= 0.0 && foe.is_some_and(|t| dist2(&t.pos, &u.pos) < CORNERED * CORNERED) {
            return None;
        }
        (u.target, u.strike) = (NONE, -1.0);
        u.bow -= DT;
        u.stun -= DT;
        let p = terrain.works.places.get(u.mark as usize);
        let mut want = [0.0f32; 2];
        let mut work = None;
        if let Some(t) = foe {
            let (dx, dz) = (u.pos[0] - t.pos[0], u.pos[2] - t.pos[2]);
            let l = dx.hypot(dz).max(0.1);
            // To the flag of the castle while the enemy is not on that way, else simply off.
            let c = p.map(|p| &terrain.works.castles[p.castle as usize]);
            let way = c.zip(self.game.as_ref()).and_then(|(c, m)| m.flags.iter().find(|f| f.pos == c.flag)).filter(|f| (f.pos.0 - u.pos[0]).hypot(f.pos.1 - u.pos[2]) > 14.0).map(|f| terrain.follow(&f.flow, &u.pos)).filter(|w| w[0] * dx + w[1] * dz > -0.3 * l);
            want = way.unwrap_or([dx / l, dz / l]);
        } else if let Some(p) = p.filter(|_| !goes) {
            let far = (p.x - u.pos[0]).hypot(p.z - u.pos[2]);
            if far > 0.9 {
                want = self.straight(&u, (p.x, p.z), 60.0).map_or([0.0; 2], |w| w.map(|v| v * 0.5));
            } else {
                work = Some((p.kind.min(6), p.yaw));
            }
        }
        if goes {
            let foe = foe.map(|t| {
                let (dx, dz) = (u.pos[0] - t.pos[0], u.pos[2] - t.pos[2]);
                let l = dx.hypot(dz).max(0.1);
                ([dx / l, dz / l], l)
            });
            want = self.leaving(&u, foe).unwrap_or(want);
        }
        if u.stun > 0.0 {
            (want, work) = ([0.0; 2], None);
        }
        let push = self.crowd(i, &u, 0.5);
        let s = self.defs[u.team as usize][u.kind as usize].speed * self.mire(&u, false);
        for a in 0..2 {
            u.vel[a] += (want[a] * s + if work.is_none() { push[a] * 5.0 } else { 0.0 } - u.vel[a]) * (10.0 * DT);
        }
        let walk = u.vel;
        let shut = &self.shut[u.team as usize];
        slide(&mut u, terrain, walk, false, shut);
        settle(&mut u, terrain);
        let moving = u.vel[0].hypot(u.vel[1]) > 0.5;
        let anim = match work {
            Some((k, yaw)) if !moving => {
                u.yaw = turn(u.yaw, yaw, 3.0 * DT);
                ANIM_WORK + k
            }
            _ if moving => {
                u.yaw = turn(u.yaw, u.vel[0].atan2(u.vel[1]), 8.0 * DT);
                ANIM_RUN
            }
            _ => ANIM_IDLE,
        };
        if u.stun <= 0.0 && anim != u.anim {
            (u.anim, u.anim_t) = (anim, (u.seed % 100) as f32 * 0.03);
        }
        Some(u)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn field(far: f32) -> (Sim, usize, usize) {
        let m = crate::land::world::Map::of("L01", 5, [0; 2]);
        let mut s = Sim::new(m.terrain, m.bases);
        s.spawn(0, 0, 60.0, 60.0, 0.0); // unit 0 is the player and never thinks
        let c = (s.terrain.size * 0.5, s.terrain.size * 0.5);
        let a = s.spawn(0, PEASANT, c.0, c.1, 0.0) as usize;
        s.units[a].mark = NONE;
        let b = s.spawn(1, 0, c.0, c.1 + far, 0.0) as usize;
        (s, a, b)
    }

    #[test]
    fn a_peasant_runs_and_does_not_strike() {
        let (mut s, a, b) = field(6.0);
        let at = s.units[b].pos;
        for _ in 0..90 {
            let u = &mut s.units[b];
            (u.pos, u.hp, u.stun) = (at, 1e7, 9.0);
            s.step();
            s.events.clear();
        }
        assert!(dist2(&s.units[a].pos, &at) > 144.0);
        assert_eq!(s.units[b].hp, 1e7);
    }

    #[test]
    fn a_hit_and_cornered_peasant_strikes_back() {
        let (mut s, a, b) = field(1.4);
        let mut struck = false;
        for _ in 0..300 {
            let p = s.units[a].pos;
            let u = &mut s.units[b];
            (u.pos, u.hp, u.stun) = ([p[0], p[1], p[2] + 1.4], 1e6, 9.0);
            s.units[a].hp = 1e6;
            if s.tick % 30 == 0 {
                s.hurt(a, 5.0, None, b as u32);
            }
            s.step();
            s.events.clear();
            struck |= s.units[b].hp < 1e6;
        }
        assert!(struck);
    }
}
