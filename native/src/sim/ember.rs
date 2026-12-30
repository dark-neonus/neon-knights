//! The stone gates of the story: one by the middle flag of a field, one at each base. Fresh men step out of them,
//! and whoever walks through the middle one while his side holds that flag carries its Ember for a while (only the player).
use super::*;

/// A gate stands: its middle, the way it faces (yaw), the flag it belongs to (or `NONE`), the side whose base it stands at (or 2).
#[derive(Clone, Copy, Debug)]
pub struct Gate {
    pub pos: [f32; 3],
    pub yaw: f32,
    pub flag: u32,
    pub team: u8,
}

/// Metres from the middle of the ring to its feet, and how thick those are.
pub const FOOT: (f32, f32) = (8.6, 1.5);
/// How far beside the flag it stands.
const BESIDE: f32 = 13.0;
/// Seconds an Ember burns in the player's arms.
pub const BURNS: f32 = 30.0;
/// Fire of a man's blow: seconds, harm a second.
const BLOW_FIRE: [f32; 2] = [3.0, 5.0];
/// Health a second for an elf, and for each man slain by one of the dead.
const MEND: f32 = 3.0;
const FEED: f32 = 18.0;

impl Sim {
    /// Raises the gates on a land without castles. Call before the first step, always with the same flags.
    pub fn raise_gates(&mut self, flags: &[(f32, f32)]) {
        if !self.terrain.works.castles.is_empty() || flags.is_empty() {
            return;
        }
        let (a, b) = (self.base[0], self.base[1]);
        let mid = ((a.0 + b.0) / 2.0, (a.1 + b.1) / 2.0);
        let far = |f: &(f32, f32)| (f.0 - mid.0).hypot(f.1 - mid.1);
        let k = (0..flags.len()).min_by(|p, q| far(&flags[*p]).total_cmp(&far(&flags[*q]))).unwrap_or(0);
        let yaw = (b.0 - a.0).atan2(b.1 - a.1);
        let f = flags[k];
        // Around the flag, first at its sides; at a base a little before the men.
        let ring = |c: (f32, f32), r: f32| (0..12).map(move |i| { let t = yaw + std::f32::consts::FRAC_PI_2 + [0, 6, 1, 11, 5, 7, 2, 10, 4, 8, 3, 9][i] as f32 * std::f32::consts::TAU / 12.0; (c.0 + t.sin() * r, c.1 + t.cos() * r) });
        for (spots, flag, team) in [(ring(f, BESIDE).chain(ring(f, BESIDE + 7.0)).collect::<Vec<_>>(), k as u32, 2u8), (ring(a, 24.0).chain(ring(a, 40.0)).collect(), NONE, 0), (ring(b, 24.0).chain(ring(b, 40.0)).collect(), NONE, 1)] {
            let Some(p) = spots.into_iter().find(|p| self.room(*p, yaw)) else { continue };
            for s in [-1.0, 1.0] {
                std::sync::Arc::make_mut(&mut self.terrain).add_trunk(p.0 + yaw.cos() * FOOT.0 * s, p.1 - yaw.sin() * FOOT.0 * s, FOOT.1);
            }
            self.rings.push(Gate { pos: [p.0, self.terrain.height(p.0, p.1), p.1], yaw, flag, team });
        }
    }

    /// Dry, level and open ground for a gate.
    fn room(&self, p: (f32, f32), yaw: f32) -> bool {
        let t = &self.terrain;
        let h = t.height(p.0, p.1);
        (-3..=3).flat_map(|i| (-2..=2).map(move |j| (i as f32 * 3.4, j as f32 * 2.5))).all(|(x, z)| {
            let q = (p.0 + yaw.cos() * x + yaw.sin() * z, p.1 - yaw.sin() * x + yaw.cos() * z);
            !t.is_blocked(q.0, q.1) && self.flow[0].ground[t.cell(q.0, q.1)] != 0 && (t.height(q.0, q.1) - h).abs() < 1.6 && t.height(q.0, q.1) > crate::land::world::WATER + 0.3
        })
    }

    /// Where men of a side step out if they come to `at`: their own gate, or the middle one.
    pub(super) fn threshold_of(&self, m: &Match, team: u8, at: (f32, f32)) -> Option<((f32, f32), f32)> {
        let g = self.rings.iter().find(|g| if g.flag == NONE { g.team == team && at == self.base[team as usize] } else { m.flags.get(g.flag as usize).is_some_and(|f| f.pos == at) })?;
        let yaw = g.yaw + if team == 0 { 0.0 } else { std::f32::consts::PI };
        Some(((g.pos[0] + yaw.sin() * 3.0, g.pos[2] + yaw.cos() * 3.0), yaw))
    }

    /// Where there are gates, fresh men come through them only.
    pub(super) fn lets_in(&self, at: (f32, f32), m: &Match) -> bool {
        self.rings.is_empty() || self.rings.iter().any(|g| m.flags.get(g.flag as usize).is_some_and(|f| f.pos == at))
    }

    /// Lets one man step out with his face to the enemy.
    pub(super) fn step_out(&mut self, team: u8, kind: u8, at: (f32, f32), door: Option<((f32, f32), f32)>) -> u32 {
        let Some((p, yaw)) = door.filter(|_| kind != BEAST) else { return self.spawn(team, kind, at.0, at.1, 12.0) };
        let id = self.spawn(team, kind, p.0, p.1, 2.6);
        let u = &mut self.units[id as usize];
        (u.yaw, u.prev_yaw) = (yaw, yaw);
        if kind == FLYER {
            u.vel = [yaw.sin() * 9.0, yaw.cos() * 9.0]; // he comes flying
        }
        id
    }

    /// Has the player walked through the gate his side holds? And what an elf's Ember does.
    pub(super) fn step_ember(&mut self) {
        self.player.ember = (self.player.ember - DT).max(0.0);
        let me = self.player.id as usize;
        let Some(u) = self.units.get(me).filter(|u| u.alive) else { return };
        let (p, team) = (u.pos, u.team);
        let held = |g: &Gate| self.game.as_ref().and_then(|m| m.flags.get(g.flag as usize)).is_some_and(|f| f.owner == team as i8);
        if self.rings.iter().any(|g| {
            let (x, z) = (p[0] - g.pos[0], p[2] - g.pos[2]);
            (x * g.yaw.sin() + z * g.yaw.cos()).abs() < 0.8 && (x * g.yaw.cos() - z * g.yaw.sin()).abs() < FOOT.0 - FOOT.1 && (p[1] - g.pos[1]).abs() < 12.0 && held(g)
        }) {
            self.player.ember = BURNS;
        }
        if self.player.ember > 0.0 && self.races[team as usize] % 3 == 1 {
            let most = self.player_def(&self.units[me]).hp;
            let u = &mut self.units[me];
            u.hp = (u.hp + MEND * DT).min(most.max(u.hp));
        }
    }

    /// What the Ember in the player's arms does to one he has struck.
    pub(super) fn ember_blow(&mut self, i: usize, by: u32, struck: bool) {
        if by != self.player.id || by == NONE || self.player.ember <= 0.0 || i == by as usize {
            return;
        }
        let race = self.races[self.units[by as usize].team as usize] % 3;
        if race == 0 && struck && self.units[i].alive {
            let u = &mut self.units[i];
            (u.burn, u.burnt_by, u.burn_harm) = (u.burn.max(BLOW_FIRE[0]), by, u.burn_harm.max(BLOW_FIRE[1]));
        }
        if race == 2 && !self.units[i].alive {
            let most = self.player_def(&self.units[by as usize]).hp;
            let u = &mut self.units[by as usize];
            u.hp = (u.hp + FEED).min(most.max(u.hp));
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// On every field all three gates find room, and men still reach the flags.
    #[test]
    fn gates_stand_on_every_field() {
        for id in ["L01", "L02", "L07", "L08", "L09"] {
            let m = crate::land::world::Map::of(id, 7, [0, 1]);
            let mut s = Sim::new(m.terrain, m.bases);
            s.raise_gates(&m.flags);
            println!("{id} {:?}", s.rings);
            assert_eq!(s.rings.len(), 3, "{id}");
            s.start(&m.flags, [60, 60], &[1.0], [60, 60], 500.0);
            for _ in 0..30 * 240 {
                s.step();
                if s.game.as_ref().unwrap().flags.iter().any(|f| f.owner >= 0) {
                    break;
                }
            }
            assert!(s.game.as_ref().unwrap().flags.iter().any(|f| f.owner >= 0), "{id}");
        }
    }

    #[test]
    fn an_ember_burns_mends_and_feeds() {
        for race in 0..3u32 {
            let m = crate::land::world::Map::of("L09", 7, [race, 0]);
            let mut s = Sim::new(m.terrain, m.bases);
            s.set_sides([race, 0], 1.0);
            s.raise_gates(&m.flags);
            s.start(&m.flags, [2, 2], &[1.0], [50, 50], 500.0);
            assert!(s.enter(0, 0));
            let g = *s.rings.iter().find(|g| g.flag != NONE).unwrap();
            let me = s.player.id as usize;
            s.units[me].pos = g.pos;
            s.step_ember();
            assert_eq!(s.player.ember, 0.0, "a gate nobody holds is dark");
            s.game.as_mut().unwrap().flags[g.flag as usize].owner = 0;
            s.step_ember();
            assert_eq!(s.player.ember, BURNS);
            s.units[me].hp = 20.0;
            let foe = s.spawn(1, 0, g.pos[0] + 2.0, g.pos[2], 0.1) as usize;
            let at = s.units[me].pos;
            s.hurt(foe, 5.0, Some(at), me as u32);
            assert_eq!(s.units[foe].burn > 0.0, race == 0);
            s.units[foe].burn = 0.0;
            s.hurt(foe, 5000.0, None, me as u32);
            assert_eq!(s.units[me].hp > 30.0, race == 2);
            s.units[me].hp = 20.0;
            s.step_ember();
            assert_eq!(s.units[me].hp > 20.0, race == 1);
        }
    }
}
