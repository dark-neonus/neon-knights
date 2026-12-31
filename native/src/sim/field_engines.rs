//! Catapults of a battle in the open: behind the lines at each base, crewed like the siege's, thrown into the thick of
//! the enemy and rolled after their own men when nobody is left in reach.
use super::engines::{Engine, CATAPULT, MAKES};
use super::*;

/// `Engine::castle` of one that belongs to no siege.
pub const FIELD: u8 = u8::MAX;
/// Men of a side from which it brings two catapults, and three.
const ARMY: [u32; 2] = [200, 900];
/// How much slower they are loaded than in a siege: they are a threat, not the battle.
pub const FIELD_SLOW: f32 = 2.5;
/// Metres behind the base, and between two of them.
const BEHIND: f32 = 14.0;
const APART: f32 = 11.0;
/// Speed with a full crew, and the own men needed just ahead before it goes forward.
const PUSH: f32 = 1.1;
const SUPPORT: u32 = 10;

impl Sim {
    pub(super) fn field_catapults(&mut self, counts: &[Vec<u32>; 2]) {
        if !self.owners.is_empty() {
            return; // the besiegers have theirs, see `bring_engines`
        }
        let t = self.terrain.clone();
        for team in 0..2u8 {
            let men: u32 = counts[team as usize].iter().sum();
            let (from, to) = (self.base[team as usize], self.base[1 - team as usize]);
            let yaw = (to.0 - from.0).atan2(to.1 - from.1);
            let (sin, cos) = yaw.sin_cos();
            for side in [-1.0, 1.0, 0.0].into_iter().take(if men >= ARMY[1] { 3 } else if men >= ARMY[0] { 2 } else { 0 }) {
                // The first flat and open place: behind the base, else further to the side or forward.
                let spot = (0..80).map(|n| {
                    let back = BEHIND - (n / 5) as f32 * 3.0;
                    let off = side * APART + [0.0, 4.0, -4.0, 8.0, -8.0][n % 5];
                    [from.0 - sin * back + cos * off, from.1 - cos * back - sin * off]
                }).find(|q| {
                    let h = t.height(q[0], q[1]);
                    h > crate::land::world::WATER && q.iter().all(|v| *v > 6.0 && *v < t.size - 6.0)
                        && self.engines.iter().all(|e| (e.pos[0] - q[0]).hypot(e.pos[2] - q[1]) > 7.0)
                        && [[0.0, 0.0], [3.0, 0.0], [-3.0, 0.0], [0.0, 3.0], [0.0, -3.0]].iter().all(|m| !t.is_blocked(q[0] + m[0], q[1] + m[1]) && (t.height(q[0] + m[0], q[1] + m[1]) - h).abs() < 1.5)
                });
                let Some(q) = spot else { continue };
                self.engines.push(Engine::new(CATAPULT, team, FIELD, [q[0], t.height(q[0], q[1]), q[1]], yaw));
            }
        }
    }

    /// The thickest knot of the enemy in reach, never near own men.
    pub(super) fn mass_mark(&mut self, e: &Engine) -> Option<[f32; 3]> {
        let make = &MAKES[e.kind as usize];
        let mut best: Option<(u32, [f32; 3])> = None;
        for _ in 0..24 {
            let j = (self.rand() * self.units.len() as f32) as usize % self.units.len().max(1);
            let Some(o) = self.units.get(j).filter(|o| o.alive && o.team != e.team) else { continue };
            let far = dist2(&o.pos, &e.pos);
            if far > make.range * make.range || far < 900.0 {
                continue;
            }
            let n = self.around(o.pos[0], o.pos[2], make.radius);
            if best.is_none_or(|b| n[1 - e.team as usize] > b.0) && self.around(o.pos[0], o.pos[2], make.radius + 5.0)[e.team as usize] == 0 {
                best = Some((n[1 - e.team as usize], o.pos));
            }
        }
        best.map(|b| b.1)
    }

    /// Goes after its army when no enemy is in reach, only behind own men and never up to the enemy.
    pub(super) fn roll_up(&mut self, e: &mut Engine) {
        let (sin, cos) = e.yaw.sin_cos();
        if self.tick % 30 == 11 {
            let reach = MAKES[e.kind as usize].range * 0.8;
            let near = self.coarse.nearest(1 - e.team as usize, e.pos[0], e.pos[2], reach, 1.0, |_, d| Some(d));
            let ahead = self.around(e.pos[0] + sin * 30.0, e.pos[2] + cos * 30.0, 25.0);
            e.roll = near == NONE && ahead[e.team as usize] >= SUPPORT && ahead[1 - e.team as usize] == 0;
            if near == NONE {
                let to = self.base[1 - e.team as usize];
                e.yaw = turn(e.yaw, (to.0 - e.pos[0]).atan2(to.1 - e.pos[2]), 0.3);
            }
        }
        if !e.roll || e.hands == 0 {
            return;
        }
        let go = PUSH * if e.hands >= 2 { 1.0 } else { 0.6 } * DT;
        let nose = [e.pos[0] + sin * 3.5, e.pos[2] + cos * 3.5];
        if !self.terrain.is_blocked(nose[0], nose[1]) && (self.terrain.height(nose[0], nose[1]) - e.pos[1]).abs() < 2.0 {
            let q = [e.pos[0] + sin * go, e.pos[2] + cos * go];
            e.pos = [q[0], self.terrain.height(q[0], q[1]), q[1]];
            e.rolled += go;
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn field(men: u32) -> Sim {
        let m = crate::land::world::Map::load("L01", 3);
        let mut s = Sim::new(m.terrain, m.bases);
        s.start_counts(&m.flags, [vec![men], vec![men]], [0; 2], 1e9);
        s
    }

    #[test]
    fn a_field_battle_has_catapults_that_shoot_and_break() {
        assert!(field(60).engines.is_empty());
        let mut s = field(400);
        assert_eq!([0, 1].map(|t| s.engines.iter().filter(|e| e.team == t && e.castle == FIELD).count()), [2, 2]);
        let mut shots = 0;
        while s.tick < 30 * 200 && s.game.as_ref().unwrap().winner < 0 {
            s.step();
            shots += s.events.drain(..).filter(|e| matches!(e.what, What::Crash)).count();
        }
        println!("{shots} stones, engines {:?}", s.engines.iter().map(|e| (e.team, e.hp as i32, e.rolled as i32)).collect::<Vec<_>>());
        assert!(shots > 0, "no stone thrown");
        s.hurt_engine(0, 1e6);
        assert!(s.engines[0].hp <= 0.0);
    }
}
