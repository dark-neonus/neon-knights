//! Horses carry their weight: speed comes slowly, the faster the wider the turn, and at a gallop they ride men down.
use super::*;
use super::men::Act;

/// Speed gained and lost in a second (m/s²), and lost when nobody urges the horse.
const GAIN: f32 = 3.3;
const REIN: f32 = 7.0;
const COAST: f32 = 2.6;
/// Turn at a stand (rad/s); at this speed (m/s) it is half as quick: radius about 1.5 m at a walk, 15 m at a gallop.
const HORSE_TURN: f32 = 2.4;
const TURN_EASE: f32 = 5.5;
/// Least share of the speed kept in a sharp turn.
const SHARP: f32 = 0.25;
/// A gallop: above this speed, for this many seconds, and the horse rides men down.
pub(super) const CHARGE_SPEED: f32 = 9.0;
pub(super) const CHARGE_RUN: f32 = 2.0;
/// A blow of a rider at speed, and at the end of a real charge.
pub(super) const FAST_BLOW: f32 = 2.0;
pub(super) const CHARGE_BLOW: f32 = 3.0;
/// Ridden down: harm, speed thrown away with (and upwards), seconds down; share of speed the horse keeps for each man.
const TRAMPLE_HARM: f32 = 60.0;
const TRAMPLE_THROW: f32 = 9.0;
const TRAMPLE_DOWN: f32 = 0.9;
const TRAMPLE_KEEPS: f32 = 0.82;
/// Slower than this he only nudges what is solid (m/s).
const BUMP: f32 = 2.5;
/// Among trees and rocks a rider has no room to swing: this share of the harm.
pub(super) const IN_WOOD: f32 = 0.5;
/// Seconds after a bump in which a rider tries another way.
const BALK: f32 = 1.2;
/// Riders ride on this long after a blow (seconds, and a personal share more): the run-up for the next charge.
pub(super) const PASS: f32 = 2.6;
/// Near a flag or a place of his own the horse goes at this share, from this far (m), or it would circle about it.
const NEAR: f32 = 16.0;
const NEAR_PACE: f32 = 0.35;

pub(super) fn mounted(kind: u8) -> bool {
    matches!(LIKE[kind as usize % KINDS], RIDER | MOUNTED)
}

/// Pace of a horse that nears its goal.
pub(super) fn near_pace(u: &Unit, goal: (f32, f32)) -> f32 {
    ((goal.0 - u.pos[0]).hypot(goal.1 - u.pos[2]) / NEAR).clamp(NEAR_PACE, 1.0)
}

/// One tick of a horse that is urged towards `want` (length 1: at `top`). `nimble`: how much quicker it turns.
pub(super) fn gallop(u: &mut Unit, want: [f32; 2], top: f32, nimble: f32) {
    let (s, c) = u.yaw.sin_cos();
    let mut v = u.vel[0] * s + u.vel[1] * c;
    let urge = want[0].hypot(want[1]).min(1.4);
    let (mut aim, mut rate) = (0.0, COAST);
    if urge > 0.05 {
        let to = want[0].atan2(want[1]);
        let off = angle_delta(u.yaw, to);
        u.yaw = turn(u.yaw, to, nimble * HORSE_TURN / (1.0 + v.abs() / TURN_EASE) * DT);
        aim = top * urge * off.cos().max(SHARP);
        rate = if aim > v { GAIN } else { REIN };
    }
    v += (aim - v).clamp(-rate * DT, rate * DT);
    let (s, c) = u.yaw.sin_cos();
    u.vel = [s * v, c * v];
    u.gait = if v > CHARGE_SPEED { (u.gait + DT).min(CHARGE_RUN + 0.5) } else { (u.gait - 3.0 * DT).max(0.0) };
}

/// Men who press against the horse hold it back.
pub(super) fn jostle(u: &mut Unit, push: [f32; 2]) {
    let (s, c) = u.yaw.sin_cos();
    let against = push[0] * s + push[1] * c;
    let v = u.vel[0] * s + u.vel[1] * c;
    if against < 0.0 && v > 4.0 {
        let v = (v + against * 2.0 * DT).max(4.0);
        u.vel = [s * v, c * v];
    }
}

/// Did something solid stop it? `from`: where it was, `walk`: the speed it went with. Then speed and push are gone.
pub(super) fn bumped(u: &mut Unit, from: [f32; 3], walk: [f32; 2], wade: f32) -> bool {
    let v2 = walk[0] * walk[0] + walk[1] * walk[1];
    if v2 < BUMP * BUMP || (u.pos[0] - from[0]) * walk[0] + (u.pos[2] - from[2]) * walk[1] >= 0.6 * wade * v2 * DT {
        return false;
    }
    halt(u);
    true
}

fn halt(u: &mut Unit) {
    (u.vel, u.shove, u.gait, u.pass, u.balk) = ([0.0; 2], [0.0; 2], 0.0, 0.0, BALK);
}

impl Sim {
    /// What the horse meets ahead: a shield wall of pikes, a giant or an engine stops it dead; at a gallop it rides men down.
    pub(super) fn meet(&self, i: usize, u: &mut Unit, acts: &mut Vec<(u32, Act)>) {
        let v = u.vel[0].hypot(u.vel[1]);
        if v < BUMP {
            return;
        }
        let dir = [u.vel[0] / v, u.vel[1] / v];
        let charging = u.gait >= CHARGE_RUN && v > CHARGE_SPEED;
        let def = DEFS[u.kind as usize];
        let mut solid = self.engines.iter().any(|e| e.hp > 0.0 && ahead(u, dir, e.pos, 2.4));
        let mut down = [NONE; 3];
        let mut n = 0;
        self.bodies(u.pos[0], u.pos[2], def.long + 1.2, |j| {
            let o = &self.units[j];
            if j == i || !o.alive || !level(u, o) {
                return;
            }
            let (dx, dz) = (o.pos[0] - u.pos[0], o.pos[2] - u.pos[2]);
            let near = gap(o, &self.shape(j), u.pos[0] + dir[0] * def.long, u.pos[2] + dir[1] * def.long);
            if near > 0.8 || dx * dir[0] + dz * dir[1] < 0.5 * dx.hypot(dz) {
                return;
            }
            if matches!(o.kind, 6 | BEAST) {
                solid |= near < 0.6;
            } else if o.team != u.team && o.kind == PIKEMAN && o.guard > 0.0 && o.stun <= 0.0 {
                solid = true;
            } else if o.team != u.team && charging && o.stun <= 0.0 && !mounted(o.kind) && !self.aloft(j) && n < down.len() {
                down[n] = j as u32;
                n += 1;
            }
        });
        if solid {
            halt(u);
            return;
        }
        for &j in &down[..n] {
            acts.push((i as u32, Act::Trample(j, dir)));
            u.vel = u.vel.map(|v| v * TRAMPLE_KEEPS);
        }
    }

    pub(super) fn trample(&mut self, by: u32, to: u32, dir: [f32; 2]) {
        let (from, t) = (self.units[by as usize].pos, to as usize);
        if !self.units[t].alive || self.units[t].stun > 0.0 {
            return; // another horse was first
        }
        self.means = deeds::HOOVES;
        self.hurt(t, TRAMPLE_HARM, Some(from), by);
        self.means = deeds::BLOW;
        if t as u32 != self.player.id {
            let u = &mut self.units[t];
            (u.stun, u.strike, u.fly) = (TRAMPLE_DOWN, -1.0, 2.5);
        }
        self.units[t].shove = [dir[0] * TRAMPLE_THROW, dir[1] * TRAMPLE_THROW];
    }
}

/// Does a thing at `p` stand within `r` straight ahead?
fn ahead(u: &Unit, dir: [f32; 2], p: [f32; 3], r: f32) -> bool {
    let (dx, dz) = (p[0] - u.pos[0], p[2] - u.pos[2]);
    let l = dx.hypot(dz);
    l < r && dx * dir[0] + dz * dir[1] > 0.6 * l && (p[1] - u.pos[1]).abs() < LEVEL
}

#[cfg(test)]
#[test]
fn a_road_carries_half_as_fast_again() {
    let m = crate::land::world::Map::load("L01", 3);
    let mut t = m.terrain;
    let side = t.n;
    let go = |t: &Terrain| {
        let p = [t.size / 2.0, 0.0, t.size / 2.0];
        let mut u = Unit { pos: p, kind: RIDER, deck: NONE, ..Default::default() };
        super::slide(&mut u, t, [4.0, 0.0], true, &[]);
        u.pos[0] - p[0]
    };
    let slow = go(&t);
    t.set_roads(&vec![255u8; side * side * 4], side);
    let fast = go(&t);
    assert!(slow > 0.0 && (fast / slow - crate::land::roads::ROAD_PACE).abs() < 0.01, "{slow} {fast}");
}
