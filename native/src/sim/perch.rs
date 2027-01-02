//! Lone watchtowers: slim, very tall, with room on top for four men of each side and their heroes. One key takes a man up or down.
//! A man up there has `mount` = `PERCH` + number of the tower, so that whatever leaves riders alone leaves him alone too. `rung` is 1 on top,
//! 0 to 1 on the way up, -1 to 0 on the way down; `seat` his place from the middle of the platform.
use super::*;
use crate::land::world::{TOWER, TOWER_TOP};

pub const PERCH: u32 = 1 << 24;
/// Men of one side on top, without its hero.
pub const ROOM: usize = 4;
/// Half of the platform on which one can stand.
const STAND: f32 = 2.4;
/// Seconds up or down.
const CLIMB_UP: f32 = 1.2;
/// From the middle of the tower: where the ladder hangs, and how close a man must be to take it.
const LADDER: f32 = 3.3;
pub const FOOT: f32 = 6.5;
/// Larger men do not fit.
const LARGEST: f32 = 1.6;
/// Bowmen this close to a tower of their side climb it, while an enemy is within the second distance of it.
const CALLED: f32 = 14.0;
const WORTH: f32 = 230.0;
/// Harm to those on top when it falls, and share of a blow that the stone feels.
const PLUNGE: f32 = 400.0;
pub const CHIP: f32 = 0.6;
/// Number that `Act::Gate` carries for a tower.
pub const AT_TOWER: usize = 1 << 20;
/// Harm a second by a giant at its foot.
const TUSKS: f32 = 260.0;

impl Unit {
    /// The tower he is on.
    pub fn perch(&self) -> Option<usize> {
        (self.mount >= PERCH).then(|| (self.mount - PERCH) as usize)
    }

    /// The beast he rides.
    pub fn beast(&self) -> Option<usize> {
        (self.mount != 0 && self.mount < PERCH).then(|| self.mount as usize - 1)
    }

    /// Stands he on top, not on the way?
    pub fn aloft(&self) -> bool {
        self.mount >= PERCH && self.rung == 1.0
    }
}

impl Sim {
    /// Is he small enough for the ladder, and on foot?
    pub(super) fn fits(&self, i: usize) -> bool {
        let u = &self.units[i];
        let huge = self.hero_of(i as u32).is_some_and(|h| self.magic.heroes[h].giant > 0.0);
        u.kind != BEAST && !horse::mounted(u.kind) && !huge && self.defs[u.team as usize][u.kind as usize % KINDS].scale <= LARGEST
    }

    /// The standing tower at whose foot he is.
    pub(super) fn tower_near(&self, u: &Unit, reach: f32) -> Option<usize> {
        self.terrain.wild.towers.iter().position(|t| !t.fallen && (t.at.0 - u.pos[0]).hypot(t.at.1 - u.pos[2]) < reach && (t.y - u.pos[1]).abs() < 3.5)
    }

    /// Men of both sides on a tower or on its ladder.
    pub fn on_tower(&self, k: usize) -> [usize; 2] {
        let mut n = [0; 2];
        for u in self.units.iter().filter(|u| u.alive && u.perch() == Some(k)) {
            n[u.team as usize] += 1;
        }
        n
    }

    /// Moves a man on a tower; `walk` in metres a second. False once he is off.
    pub(super) fn carry_up(&self, u: &mut Unit, k: usize, walk: [f32; 2]) -> bool {
        let Some(t) = self.terrain.wild.towers.get(k).filter(|t| !t.fallen) else {
            (u.mount, u.rung, u.fly) = (0, 0.0, 0.1);
            return false;
        };
        let (sin, cos) = (t.yaw as f32 * std::f32::consts::FRAC_PI_2).sin_cos();
        (u.vel, u.shove, u.fly) = ([0.0; 2], [0.0; 2], 0.0);
        if u.rung == 1.0 {
            for a in 0..2 {
                u.seat[a] = (u.seat[a] + walk[a] * DT).clamp(-STAND, STAND);
            }
            u.pos = [t.at.0 + u.seat[0], t.y + TOWER_TOP, t.at.1 + u.seat[1]];
            return true;
        }
        let next = u.rung + DT / CLIMB_UP;
        u.rung = if u.rung > 0.0 { next.min(1.0) } else { next.min(0.0) };
        let k = u.rung.abs();
        // Up the ladder, then over the rail.
        let (up, over) = ((k / 0.85).min(1.0), ((k - 0.85) / 0.15).max(0.0));
        let r = LADDER - (LADDER - STAND + 0.3) * over;
        let to = [t.at.0 + sin * r, t.y + (TOWER_TOP + 1.1) * up - 1.1 * over, t.at.1 + cos * r];
        let ease = if k < 0.1 { 0.4 } else { 1.0 };
        u.pos = [0, 1, 2].map(|a| u.pos[a] + (to[a] - u.pos[a]) * ease);
        u.seat = [u.pos[0] - t.at.0, u.pos[2] - t.at.1];
        if u.rung == 0.0 {
            (u.mount, u.pos[1]) = (0, self.terrain.height(u.pos[0], u.pos[2]));
        }
        true
    }

    /// Who comes to rest on the platform, from the air say, belongs to those up there.
    pub(super) fn alight(&self, u: &mut Unit) {
        let on = |t: &&crate::land::world::Tower| !t.fallen && (t.at.0 - u.pos[0]).abs().max((t.at.1 - u.pos[2]).abs()) < TOWER + 0.1 && (t.y + TOWER_TOP - u.pos[1]).abs() < 0.7;
        if let Some((k, t)) = self.terrain.wild.towers.iter().enumerate().find(|q| on(&q.1)) {
            (u.mount, u.rung, u.seat) = (PERCH + k as u32, 1.0, [u.pos[0] - t.at.0, u.pos[2] - t.at.1]);
        }
    }

    /// Takes a hero or the player off a beast or a tower because he casts. `down`: to the ground beside it, else from where he is.
    pub(super) fn step_off(&mut self, i: usize, down: bool) {
        let mut u = self.units[i];
        if down {
            let (at, out) = match (u.beast(), u.perch()) {
                (Some(b), _) => { let b = &self.units[b]; (b.pos, [b.yaw.cos(), -b.yaw.sin()].map(|v| v * (DEFS[BEAST as usize].wide + 1.0))) }
                (_, Some(k)) => { let t = &self.terrain.wild.towers[k]; let (s, c) = (t.yaw as f32 * std::f32::consts::FRAC_PI_2).sin_cos(); ([t.at.0, t.y, t.at.1], [s * 4.5, c * 4.5]) }
                _ => return,
            };
            let side = [1.0, -1.0].map(|k| [at[0] + out[0] * k, at[2] + out[1] * k]);
            let to = if self.terrain.is_blocked(side[0][0], side[0][1]) { side[1] } else { side[0] };
            u.pos = [to[0], self.terrain.height(to[0], to[1]), to[1]];
            u.prev = u.pos;
        }
        (u.mount, u.rung) = (0, 0.0);
        self.units[i] = u;
        if i as u32 == self.player.id {
            (self.player.reins, self.player.command) = (false, 0);
        }
    }

    /// Once a second: bowmen near a tower of their side go up, blades go after enemies up there, all come down when there is nothing to do. Giants break it.
    pub(super) fn man_towers(&mut self) {
        for k in 0..self.terrain.wild.towers.len() {
            let t = self.terrain.wild.towers[k].clone();
            if t.fallen {
                continue;
            }
            let at = [t.at.0, t.y, t.at.1];
            let bot = |s: &Self, i: usize| i as u32 != s.player.id && s.hero_of(i as u32).is_none();
            let all = self.on_tower(k);
            let (owner, place) = self.places.iter().find(|p| p.kind == places::WATCH && p.at_tower(&t)).map_or((-1, false), |p| (p.owner, true));
            for team in 0..2usize {
                let foes = all[1 - team] > 0;
                let worth = self.coarse.nearest(1 - team, t.at.0, t.at.1, WORTH, 1.0, |_, d| Some(d)) != NONE;
                let mut on = 0;
                for i in 0..self.units.len() {
                    let u = &self.units[i];
                    if !u.alive || u.team as usize != team || u.perch() != Some(k) || !bot(self, i) {
                        continue;
                    }
                    let bow = self.defs[team][u.kind as usize % KINDS].ranged;
                    // Blades make room for bows when the top is theirs.
                    if u.rung == 1.0 && !foes && (!bow || !worth) {
                        self.units[i].rung = DT - 1.0;
                    } else {
                        on += 1;
                    }
                }
                let ours = owner == team as i8 || !place;
                if !foes && !(ours && worth) {
                    continue;
                }
                let mut near: Vec<(u32, usize)> = (0..self.units.len()).filter_map(|i| {
                    let u = &self.units[i];
                    let d = dist2(&u.pos, &at);
                    let free = u.alive && u.team as usize == team && d < CALLED * CALLED && u.mount == 0 && u.ladder == 0 && u.crew == 0 && u.post == NONE && u.deck == NONE && u.stun <= 0.0 && u.fly == 0.0
                        && u.kind != FLYER && !civil(u) && !summoned(u) && bot(self, i) && self.fits(i) && (foes || self.defs[team][u.kind as usize].ranged);
                    // Up against enemies the blades go first.
                    free.then(|| (d as u32 + (foes && self.defs[team][u.kind as usize].ranged) as u32 * 1000, i))
                }).collect();
                near.sort();
                for (_, i) in near.into_iter().take(ROOM.saturating_sub(on)) {
                    let u = &mut self.units[i];
                    (u.mount, u.rung, u.target) = (PERCH + k as u32, DT, NONE);
                }
            }
            for b in self.beasts.clone() {
                let b = self.units[b as usize];
                let team = b.team as usize;
                if all[team] == 0 && (all[1 - team] > 0 || owner == 1 - team as i8) && gap(&b, &DEFS[BEAST as usize], t.at.0, t.at.1) < TOWER + 5.0 {
                    self.hurt_tower(k, TUSKS);
                }
            }
        }
    }

    /// A blow on the stone of a tower.
    pub(super) fn hurt_tower(&mut self, k: usize, harm: f32) {
        let Some(t) = self.terrain.wild.towers.get(k) else { return };
        let at = [t.at.0, t.y + 1.5, t.at.1];
        if t.strike(harm) {
            self.topple();
        }
        self.tell(What::Crash, at, 1.0, 0.0);
    }

    /// The towers without strength fall, with all who are on them, and their places are gone.
    pub(super) fn topple(&mut self) {
        Arc::make_mut(&mut self.terrain).fell();
        self.turned = true;
        for i in 0..self.units.len() {
            let u = &self.units[i];
            if u.alive && u.perch().is_some_and(|k| self.terrain.wild.towers.get(k).is_none_or(|t| t.fallen)) {
                let high = u.rung.abs();
                let u = &mut self.units[i];
                (u.mount, u.rung, u.fly) = (0, 0.0, 0.1);
                self.hurt(i, PLUNGE * high, None, NONE);
            }
        }
        self.lose_places();
    }

    /// Can this side still be reached by blows from the foot? The tower a man at its foot should hit: with enemies on top and no place left for him.
    pub(super) fn hew(&self, u: &Unit, reach: f32) -> Option<usize> {
        let k = self.tower_near(u, TOWER + reach + 1.6)?;
        let n = self.on_tower(k);
        (n[1 - u.team as usize] > 0 && n[u.team as usize] >= ROOM).then_some(k)
    }
}

#[cfg(test)]
#[path = "perch_tests.rs"]
mod tests;
