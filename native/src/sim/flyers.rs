//! Flyers led by nobody: they circle above the fight and dive through the men below, who cannot hurt them while they do.
use super::*;

/// The dive: seconds, speed, half width of what it hits, seconds until the next, and how much harder it hits than a blow.
const DIVE: [f32; 5] = [0.95, 27.0, 2.2, 2.6, 2.2];
/// How far they look, how high and wide they circle, and how fast they fly.
const LOOK: f32 = 60.0;
const HIGH: f32 = 9.0;
const WIDE: f32 = 14.0;
const PACE: f32 = 13.0;

impl Sim {
    /// Is he in the middle of a dash, so that nothing harms him?
    pub(super) fn dashing(&self, i: usize) -> bool {
        self.units[i].kind == FLYER && if i as u32 == self.player.id { self.magic.heroes[0].dash > 0.0 } else { self.units[i].pass > 0.0 }
    }

    /// One flyer after this tick.
    pub(super) fn flutter(&self, i: usize, mut u: Unit, terrain: &Terrain, out: &mut men::Out) -> Unit {
        let def = self.defs[u.team as usize][FLYER as usize];
        let skill = self.skill(u.team);
        let luck = (u.seed % 100) as f32 * 0.01;
        for t in [&mut u.stun, &mut u.poise, &mut u.spell] {
            *t -= DT;
        }
        let stunned = u.stun > 0.0;
        let here = u.pos;
        if (self.tick + i as u32) % 10 == 0 || self.units.get(u.target as usize).is_none_or(|t| !t.alive || t.team == u.team) {
            u.target = self.coarse.nearest(1 - u.team as usize, here[0], here[2], LOOK, 0.5, |o, d| {
                (!(d > 100.0 && terrain.hides(o.x, o.z)) && !self.veiled(&u, o.id as usize)).then_some(d * if DEFS[o.kind as usize].ranged { 0.5 } else { 1.0 })
            });
        }
        let floor = terrain.cover(here[0], here[2]);
        let mut want = [0.0f32; 3];
        let mut grip = 3.0;
        if stunned {
            u.pass = 0.0;
        } else if u.pass > 0.0 {
            // Straight on; whom he passes in this tick is struck.
            (want, grip) = ([u.vel[0], u.fly, u.vel[1]], 0.0);
            let (dir, step) = ([u.yaw.sin(), u.yaw.cos()], u.vel[0].hypot(u.vel[1]) * DT);
            self.bodies(here[0], here[2], DIVE[2] + 1.0, |j| {
                let o = &self.units[j];
                let (dx, dz) = (o.pos[0] - here[0], o.pos[2] - here[2]);
                let along = dx * dir[0] + dz * dir[1];
                let y = here[1] - o.pos[1];
                if o.alive && o.team != u.team && along <= 0.0 && along + step > 0.0 && (dx * dir[1] - dz * dir[0]).abs() < DIVE[2] + DEFS[o.kind as usize].wide - 0.45 && y > -2.5 && y < DEFS[o.kind as usize].tall + 0.8 {
                    out.acts.push((i as u32, men::Act::Hit(j as u32, def.damage * DIVE[4], here)));
                }
            });
        } else {
            let mark = self.units.get(u.target as usize).map(|t| [t.pos[0], t.pos[1] + 0.6 * DEFS[t.kind as usize].tall, t.pos[2]]);
            let goal = mark.or_else(|| {
                let m = self.game.as_ref().filter(|m| u.squad != NONE && !m.flags.is_empty())?;
                let f = m.flags[m.squads[u.squad as usize].goal].pos;
                Some([f.0, terrain.height(f.0, f.1), f.1])
            });
            if let Some(p) = goal {
                let (dx, dz) = (p[0] - here[0], p[2] - here[2]);
                let l = dx.hypot(dz).max(0.1);
                if mark.is_some() && u.spell <= 0.0 && u.chill <= 0.0 && l < 24.0 && l > 5.0 {
                    let d = [dx, p[1] - 0.8 - here[1], dz];
                    let far = (l * l + d[1] * d[1]).sqrt();
                    (u.pass, u.spell) = (DIVE[0], DIVE[3] + skill.react + luck);
                    u.vel = [d[0] / far * DIVE[1], d[2] / far * DIVE[1]];
                    u.fly = d[1] / far * DIVE[1];
                    u.yaw = dx.atan2(dz);
                    (u.anim, u.anim_t) = (ANIM_ATTACK + u.seed as u8 % 4, 0.0);
                    out.events.push(Event { what: What::Swing, pos: here, a: FLYER as f32, b: 0.0 });
                    (want, grip) = ([u.vel[0], u.fly, u.vel[1]], 0.0);
                } else {
                    // Around him, each at his own height and to his own side.
                    let side = if u.seed % 2 == 0 { 1.0 } else { -1.0 };
                    let near = ((WIDE + 6.0 * luck - l) / 8.0).clamp(-1.0, 1.0);
                    let round = if l > 40.0 { 0.0 } else { side * (1.0 - 0.6 * near.abs()) };
                    let v = [-dx / l * near + dz / l * round, -dz / l * near - dx / l * round];
                    want = [v[0] * PACE, 0.0, v[1] * PACE];
                }
            }
            let top = floor.max(terrain.cover(here[0] + u.vel[0], here[2] + u.vel[1]));
            want[1] = ((top + HIGH + 5.0 * luck - here[1]) * 1.2).clamp(-7.0, 10.0);
        }
        if u.slow > 0.0 && u.pass <= 0.0 {
            want = want.map(|w| w * 0.5);
        }
        if grip > 0.0 {
            let push = self.crowd(i, &u, def.wide * 2.5);
            u.vel[0] += (want[0] + push[0] * 6.0 - u.vel[0]) * grip * DT;
            u.vel[1] += (want[2] + push[1] * 6.0 - u.vel[1]) * grip * DT;
            u.fly += (want[1] - u.fly) * grip * DT;
        }
        let end = terrain.size - 3.0;
        u.pos[0] = (here[0] + (u.vel[0] + u.shove[0]) * DT).clamp(3.0, end);
        u.pos[2] = (here[2] + (u.vel[1] + u.shove[1]) * DT).clamp(3.0, end);
        // Over whatever stands there; near the ground he glides out of the dive.
        let low = terrain.cover(u.pos[0], u.pos[2]) + 0.5;
        u.pos[1] = here[1] + u.fly * DT;
        if u.pos[1] < low {
            (u.pos[1], u.fly) = (low.min(here[1] + 0.8), 0.0);
        }
        u.shove = u.shove.map(|s| if s.abs() < 0.05 { 0.0 } else { s * (1.0 - SHOVE_DRAG * DT) });
        (u.deck, u.post, u.hunt, u.crew) = (NONE, NONE, NONE, 0);
        let speed = u.vel[0].hypot(u.vel[1]);
        if u.pass <= 0.0 && !stunned {
            if speed > 1.0 {
                u.yaw = turn(u.yaw, u.vel[0].atan2(u.vel[1]), 4.0 * DT);
            }
            let a = if speed > 3.0 { ANIM_RUN } else { ANIM_IDLE };
            if a != u.anim {
                (u.anim, u.anim_t) = (a, luck);
            }
        }
        u
    }
}
