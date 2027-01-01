//! Torches by night: in the hand of one plain footman in twelve, and stuck into the ground by squads that stand.
//! They light the men about them, for the picture and for the eyes of the enemy (see sight.rs).
use super::*;
use std::collections::VecDeque;

/// Darker than this and torches burn.
const DARK: f32 = 0.5;
/// One man in so many of the plain foot (swordsmen, legionaries) carries one.
const ONE_IN: u32 = 12;
/// Metres a torch lights for the rules, and how bright it is there, 0 to 1.
pub(super) const REACH: f32 = 18.0;
pub(super) const GLARE: f32 = 0.7;
/// Seconds a placed torch burns, and in rain, snow or storm; over the last `FADE` it dies away.
const LIFE: f32 = 180.0;
const WET_LIFE: f32 = 60.0;
const FADE: f32 = 6.0;
/// Placed torches at once, the oldest goes first.
const MOST: usize = 80;
/// Ticks between two looks for squads that stand, and looks in a row before they stick one in.
const EVERY: u32 = 90;
const PATIENT: u8 = 2;
/// A squad of at least so many, with no enemy this near, puts up to so many torches within so far.
const BAND: u32 = 5;
const SAFE: f32 = 25.0;
const EACH: usize = 3;
const ABOUT: f32 = 16.0;
/// Seconds until the player may stick another one into the ground.
pub const PLAYER_WAIT: f32 = 30.0;

#[derive(Clone, Default, Serialize, Deserialize)]
#[serde(default)]
pub struct Torch {
    pub pos: [f32; 3],
    /// Share of its life still in it.
    pub left: f32,
    squad: u32,
    /// Whose colour it burns in.
    pub team: u8,
}

#[derive(Clone, Default, Serialize, Deserialize)]
#[serde(default)]
pub struct Torches {
    pub placed: VecDeque<Torch>,
    /// Snow or storm; rain is known to the simulation itself.
    pub wet: bool,
    /// Seconds until the player has a new torch.
    pub wait: f32,
    /// Looks in a row at which each squad stood.
    stood: Vec<u8>,
}

impl Sim {
    fn torch_life(&self) -> f32 {
        if self.rain || self.torches.wet { WET_LIFE } else { LIFE }
    }

    /// Strength of a placed torch, 0 to 1.
    fn flame_of(&self, t: &Torch) -> f32 {
        (t.left * self.torch_life() / FADE).min(1.0)
    }

    /// A squad that sneaks, scouts or goes around a flank shows no light.
    fn lurks(&self, squad: u32) -> bool {
        let Some(m) = self.game.as_ref() else { return false };
        let Some(s) = m.squads.get(squad as usize) else { return false };
        s.job == mind::SCOUT || s.ride_end > self.tick || s.job == mind::ATTACK && s.wing != 0 && m.front(s).is_some_and(|q| q.stage != STORM)
    }

    /// Does he carry a burning torch now?
    pub(super) fn carries(&self, i: usize) -> bool {
        let u = &self.units[i];
        self.light.dark > DARK && u.alive && matches!(u.kind, 0 | 4) && u.seed / 7 % ONE_IN == 0 && i as u32 != self.player.id && !self.lurks(u.squad)
    }

    /// Where light of torches lies, and its strength.
    pub(super) fn torchlight(&self) -> Vec<([f32; 3], f32)> {
        if self.light.dark <= DARK {
            return vec![];
        }
        let held = (0..self.units.len()).filter(|i| self.carries(*i)).map(|i| (self.units[i].pos, 1.0));
        held.chain(self.torches.placed.iter().map(|t| (t.pos, self.flame_of(t)))).collect()
    }

    /// For the picture, within `reach` of `at`: place of the foot, yaw, strength, 1 if a man holds it, team.
    pub fn torches(&self, at: [f32; 3], reach: f32, f: f32) -> Vec<f32> {
        let near = |p: &[f32; 3]| (p[0] - at[0]).powi(2) + (p[2] - at[2]).powi(2) < reach * reach;
        let mut out = vec![];
        if self.light.dark <= DARK {
            return out;
        }
        for (i, u) in self.units.iter().enumerate() {
            if near(&u.pos) && self.carries(i) {
                let l = |k: usize| u.prev[k] + (u.pos[k] - u.prev[k]) * f;
                out.extend([l(0), l(1), l(2), u.yaw, 1.0, 1.0, u.team as f32]);
            }
        }
        for t in self.torches.placed.iter().filter(|t| near(&t.pos)) {
            out.extend([t.pos[0], t.pos[1], t.pos[2], 0.0, self.flame_of(t), 0.0, t.team as f32]);
        }
        out
    }

    /// The player sticks a torch into the ground before his feet. By night only, on firm ground, and not twice within `PLAYER_WAIT`.
    pub fn player_torch(&mut self) -> bool {
        let Some(u) = self.units.get(self.player.id as usize).filter(|u| u.alive && u.mount == 0 && u.ladder == 0) else { return false };
        if self.light.dark <= DARK || self.torches.wait > 0.0 || self.player.air > 0.0 {
            return false;
        }
        let (x, z) = (u.pos[0] + u.yaw.sin() * 1.3, u.pos[2] + u.yaw.cos() * 1.3);
        // On walls and floors, and with rock before him, it stands where he stands.
        let open = u.deck == NONE && !self.terrain.is_blocked(x, z) && (self.terrain.height(x, z) - u.pos[1]).abs() < 1.2;
        let pos = if open { [x, self.terrain.height(x, z), z] } else { u.pos };
        let (squad, team) = (u.squad, u.team);
        self.stick(Torch { pos, left: 1.0, squad, team });
        self.torches.wait = PLAYER_WAIT;
        true
    }

    fn stick(&mut self, t: Torch) {
        self.torches.placed.push_back(t);
        while self.torches.placed.len() > MOST {
            self.torches.placed.pop_front();
        }
    }

    pub(super) fn step_torches(&mut self) {
        self.torches.wait = (self.torches.wait - DT).max(0.0);
        if self.tick % 10 == 0 {
            let burnt = 10.0 * DT / self.torch_life();
            self.torches.placed.iter_mut().for_each(|t| t.left -= burnt);
            self.torches.placed.retain(|t| t.left > 1e-4);
        }
        if self.tick % EVERY != 0 || self.light.dark <= DARK {
            return;
        }
        let Some(squads) = self.game.as_ref().map(|m| m.squads.len()) else { return };
        // Men, those standing, sum of places, team.
        let mut all = vec![(0u32, 0u32, [0.0f32; 2], 0u8); squads];
        for u in self.units.iter().filter(|u| u.alive && u.deck == NONE && (u.squad as usize) < squads) {
            let s = &mut all[u.squad as usize];
            (s.0, s.2, s.3) = (s.0 + 1, [s.2[0] + u.pos[0], s.2[1] + u.pos[2]], u.team);
            s.1 += (u.vel[0].hypot(u.vel[1]) < 0.4) as u32;
        }
        self.torches.stood.resize(squads, 0);
        for (k, &(n, still, sum, team)) in all.iter().enumerate() {
            let stands = n >= BAND && still * 10 >= n * 7 && !self.lurks(k as u32);
            self.torches.stood[k] = if stands { (self.torches.stood[k] + 1).min(PATIENT) } else { 0 };
            if self.torches.stood[k] < PATIENT {
                continue;
            }
            let c = [sum[0] / n as f32, sum[1] / n as f32];
            let have = self.torches.placed.iter().filter(|t| (t.pos[0] - c[0]).hypot(t.pos[2] - c[1]) < ABOUT).count();
            if have >= EACH || self.around(c[0], c[1], SAFE)[1 - team as usize] > 0 {
                continue;
            }
            let a = k as f32 * 2.4 + have as f32 * 2.1;
            self.place_torch(c[0] + a.sin() * 4.5, c[1] + a.cos() * 4.5, k as u32, team);
        }
    }

    pub(super) fn place_torch(&mut self, x: f32, z: f32, squad: u32, team: u8) {
        if self.terrain.is_blocked(x, z) {
            return;
        }
        self.stick(Torch { pos: [x, self.terrain.height(x, z), z], left: 1.0, squad, team });
    }
}

#[cfg(test)]
#[test]
fn a_placed_torch_burns_out() {
    let m = crate::land::world::Map::load("L01", 3);
    let (x, z) = m.bases[0];
    let mut s = Sim::new(m.terrain, m.bases);
    s.set_dark(1.0);
    for (wet, life) in [(false, LIFE), (true, WET_LIFE)] {
        s.torches.wet = wet;
        s.torches.placed.clear();
        s.place_torch(x, z, 0, 0);
        assert!(s.torches.placed.len() == 1);
        let mut ticks = 0;
        while !s.torches.placed.is_empty() {
            s.tick += 1;
            s.step_torches();
            ticks += 1;
        }
        assert!((ticks as f32 * DT - life).abs() < 1.0, "burnt {} s, not {life}", ticks as f32 * DT);
    }
    for _ in 0..200 {
        s.place_torch(x, z, 0, 0);
    }
    assert!(s.torches.placed.len() == MOST);
}

#[cfg(test)]
#[test]
fn the_player_sticks_a_torch_every_half_minute() {
    let m = crate::land::world::Map::load("L01", 3);
    let (x, z) = m.bases[0];
    let mut s = Sim::new(m.terrain, m.bases);
    s.player.id = s.spawn(1, 0, x, z, 0.0);
    assert!(!s.player_torch(), "not by day");
    s.set_dark(1.0);
    assert!(s.player_torch() && !s.player_torch(), "one, then he has to wait");
    let t = &s.torches.placed[0];
    assert!(t.team == 1 && (t.pos[0] - x).hypot(t.pos[2] - z) < 1.5);
    for _ in 0..(PLAYER_WAIT / DT) as u32 + 2 {
        s.tick += 1;
        s.step_torches();
    }
    assert!(s.player_torch() && s.torches.placed.len() == 2);
}
