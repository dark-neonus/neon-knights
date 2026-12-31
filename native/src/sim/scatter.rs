//! Men who see a stone, a meteor or a fireball coming run out from under it in the last second or so. It is mostly a
//! sight: only some of them look up in time, and it saves a few of those near the edge.
use super::*;

/// Ticks before the landing at which they see it, and the fewest that are worth a start (meteors fall fast).
const SEEN: u32 = 42;
const LATE: u32 = 30;
/// Metres beyond the blast from which they still start.
const MARGIN: f32 = 4.0;
/// Share of them who look up in time: under a stone, under a small fireball (a few steps save them), and those only near it,
/// for whom it is mere fright. Then how fast they are off (of their running speed), and radians they stray.
const HEED: [f32; 3] = [0.30, 0.055, 0.9];
const HASTE: f32 = 0.7;
const STRAY: f32 = 2.2;

impl Sim {
    /// Once for every missile, when it is about `SEEN` ticks from the ground. Call before the arrows move.
    pub(super) fn step_scatter(&mut self) {
        let mut coming = vec![];
        for s in &self.stones {
            let (at, n) = self.landing(s.pos, s.vel, 1.0);
            if n == SEEN {
                coming.push((at, engines::MAKES[s.kind as usize].radius, s.team));
            }
        }
        for a in self.arrows.iter().filter(|a| a.fire) {
            let (at, n) = self.landing(a.pos, a.vel, FLOAT);
            if n == SEEN || a.pos == a.prev && (LATE..SEEN).contains(&n) {
                coming.push((at, a.blast, a.team));
            }
        }
        for (at, radius, team) in coming {
            self.scare(at, radius, team);
        }
    }

    /// Where a missile comes down on the land, and in how many ticks (0: not within two seconds).
    fn landing(&self, mut p: [f32; 3], mut v: [f32; 3], weight: f32) -> ([f32; 3], u32) {
        for n in 1..=60 {
            v[1] -= GRAVITY * DT * weight;
            for k in 0..3 {
                p[k] += v[k] * DT;
            }
            if v[1] < 0.0 && p[1] <= self.terrain.height(p[0], p[2]) {
                return (p, n);
            }
        }
        (p, 0)
    }

    fn scare(&mut self, at: [f32; 3], radius: f32, team: u8) {
        let mut near = vec![];
        self.fine.each(at[0], at[2], radius + MARGIN, |j| near.push(j));
        for j in near {
            let u = &self.units[j];
            // Not shield walls, crews, men on walls, riders of beasts, nor the great ones.
            if !u.alive || u.team == team || u.guard > 0.0 || u.crew != 0 || u.deck != NONE || u.mount != 0 || u.ladder != 0 || matches!(u.kind, BEAST | HERO | FLYER) || j as u32 == self.player.id {
                continue;
            }
            let (dx, dz) = (u.pos[0] - at[0], u.pos[2] - at[2]);
            let l = dx.hypot(dz);
            let heed = HEED[if l > radius { 2 } else { (radius < 5.0) as usize }];
            if l > radius + MARGIN || (u.pos[1] - at[1]).abs() > 3.0 || self.rand() > heed {
                continue;
            }
            let a = dx.atan2(dz) + (self.rand() - 0.5) * 2.0 * STRAY;
            // Some are quicker to start than others.
            let t = 0.7 + 0.8 * self.rand();
            let u = &mut self.units[j];
            (u.duck, u.away) = (t, [a.sin() * HASTE, a.cos() * HASTE]);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Harm done to crowds of swordsmen by many throws of one kind, with and without their scattering.
    fn harm(stone: bool, calm: bool) -> f32 {
        let m = crate::land::world::Map::of("L01", 5, [0; 2]);
        let c = (m.terrain.size * 0.5, m.terrain.size * 0.5);
        let mut s = Sim::new(m.terrain, [c; 2]); // they are where they want to be, and stay
        s.calm = calm;
        let mut lost = 0.0;
        for _ in 0..25 {
            let ids: Vec<usize> = (0..40).map(|_| {
                let (a, l) = (s.rand() * 6.283, 7.0 * s.rand().sqrt());
                let j = s.spawn(1, 0, c.0 + a.sin() * l, c.1 + a.cos() * l, 0.0) as usize;
                s.units[j].hp = 1e5;
                j
            }).collect();
            s.step();
            let y = s.terrain.height(c.0, c.1);
            let (vy, secs) = (4.0, 2.0);
            let from = [c.0 - 20.0 * secs, y - vy * secs + 0.5 * GRAVITY * if stone { 1.0 } else { FLOAT } * (secs + DT) * secs, c.1];
            let vel = [20.0, vy, 0.0];
            if stone {
                s.stones.push(engines::Stone::thrown(from, vel, 0));
            } else {
                s.arrows.push(Arrow { pos: from, prev: from, vel, team: 0, damage: 100.0, life: 6.0, by: NONE, fire: true, blast: 4.0, from: from[1], grade: 1, ..Default::default() });
            }
            for _ in 0..90 {
                s.step();
                s.events.clear();
            }
            for j in ids {
                lost += 1e5 - s.units[j].hp;
                s.units[j].alive = false;
                s.units[j].kind = u8::MAX;
            }
        }
        lost
    }

    #[test]
    fn scattering_saves_a_little() {
        for stone in [true, false] {
            let (still, run) = (harm(stone, true), harm(stone, false));
            let saved = 1.0 - run / still;
            println!("stone {stone}: {still} standing, {run} scattering, saved {:.0}%", saved * 100.0);
            assert!(still > 0.0 && saved > 0.07 && saved < 0.24, "saved {saved}");
        }
    }
}
