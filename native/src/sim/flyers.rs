//! Flyers led by nobody: they circle above the fight and dive through the men below, who cannot hurt them while they do.
use super::*;
use super::magic::{ROOM, SLAM_PITCH};

/// The dive: seconds, speed, half width of what it hits, seconds until the next, and how much harder it hits than a blow.
const DIVE: [f32; 5] = [1.2, 27.0, 2.2, 2.85, 2.2];
/// A dive that struck the ground: seconds he stays on his feet, harm of the slam in blows, speed with which he takes off again.
const GROUNDED: [f32; 3] = [0.5, 1.6, 8.0];
/// How far they look, how high and wide they circle, and how fast they fly.
const LOOK: f32 = 60.0;
const HIGH: f32 = 9.0;
const WIDE: f32 = 14.0;
const PACE: f32 = 13.0;
/// Touch: ticks between two, share of a blow per second at full overlap, and how much more in a dash.
const TOUCH: u32 = 10;
const TOUCH_HARM: f32 = 0.35;
const DASH_TOUCH: f32 = 3.0;
/// How much wider and taller one on wings is as a target.
const WINGSPAN: f32 = 1.35;

impl Sim {
    /// Who has wings begins on his way to the enemy.
    pub fn launch(&mut self, id: u32) {
        let me = self.units[id as usize].clone();
        if me.kind == FLYER {
            let far = |o: &Unit| (o.pos[0] - me.pos[0]).hypot(o.pos[2] - me.pos[2]);
            let foe = self.units.iter().filter(|o| o.alive && o.team != me.team && far(o) < 120.0).min_by(|a, b| far(a).total_cmp(&far(b)));
            let to = foe.map_or(self.base[1 - me.team as usize], |o| (o.pos[0], o.pos[2]));
            let u = &mut self.units[id as usize];
            u.yaw = (to.0 - u.pos[0]).atan2(to.1 - u.pos[2]);
            (u.prev_yaw, u.vel) = (u.yaw, [u.yaw.sin() * 9.0, u.yaw.cos() * 9.0]);
        }
    }

    /// Is he up on wings?
    pub(super) fn aloft(&self, i: usize) -> bool {
        match self.hero_of(i as u32) {
            Some(h) => self.magic.heroes[h].winged,
            None if i as u32 == self.player.id => self.units[i].kind == FLYER && self.magic.heroes[0].winged,
            None => self.units[i].kind == FLYER && self.units[i].rung <= 0.0,
        }
    }

    /// Is he in the middle of a dash? Then he strikes harder by touch and takes twice the harm.
    pub(super) fn dashing(&self, i: usize) -> bool {
        if let Some(h) = self.hero_of(i as u32) {
            return self.magic.heroes[h].winged && self.magic.heroes[h].dash > 0.0;
        }
        self.units[i].kind == FLYER && if i as u32 == self.player.id { self.magic.heroes[0].dash > 0.0 } else { self.units[i].pass > 0.0 }
    }

    /// The body to aim at and to touch: larger for one on wings.
    pub(super) fn shape(&self, i: usize) -> UnitDef {
        let u = &self.units[i];
        let mut d = DEFS[u.kind as usize];
        // Sizes differ between the peoples.
        let own = &self.defs[u.team as usize][u.kind as usize];
        (d.scale, d.tall, d.wide) = (own.scale, own.tall, own.wide);
        if self.aloft(i) {
            (d.wide, d.tall) = (d.wide * WINGSPAN, d.tall * WINGSPAN);
        }
        d
    }

    /// Flyers harm whom they touch, a few times a second, the more the bodies overlap.
    /// Two on wings leave each other alone, unless one dashes and the other does not.
    pub(super) fn step_touch(&mut self) {
        if self.tick % TOUCH != 0 {
            return;
        }
        for i in 0..self.units.len() {
            if !self.units[i].alive || self.units[i].stun > 0.0 || !self.aloft(i) {
                continue;
            }
            let (u, me, fast) = (self.units[i], self.shape(i), self.dashing(i));
            let harm = self.defs[u.team as usize][u.kind as usize % KINDS].damage * TOUCH_HARM * TOUCH as f32 * DT * if fast { DASH_TOUCH } else { 1.0 };
            let mut near = vec![];
            self.bodies(u.pos[0], u.pos[2], me.wide + 1.0, |j| {
                let o = &self.units[j];
                if !o.alive || o.team == u.team || self.aloft(j) && (!fast || self.dashing(j)) {
                    return;
                }
                let it = self.shape(j);
                let flat = (me.wide + 0.45 - gap(o, &it, u.pos[0], u.pos[2])) / (2.0 * me.wide.min(it.wide));
                let high = ((u.pos[1] + me.tall).min(o.pos[1] + it.tall) - u.pos[1].max(o.pos[1])) / me.tall.min(it.tall);
                let share = flat.clamp(0.0, 1.0) * high.clamp(0.0, 1.0);
                if share > 0.05 {
                    near.push((j, share));
                }
            });
            for (j, share) in near {
                self.hurt(j, harm * share, Some(u.pos), i as u32);
            }
        }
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
        u.cooldown -= DT;
        u.balk -= DT;
        u.gait -= DT; // on wings: seconds he still climbs away from what stopped him
        if u.rung > airborne::FOOT * 0.5 {
            return self.stride(i, u, terrain, out);
        }
        if u.rung > 0.0 {
            return self.grounded(i, u, terrain, out);
        }
        if (self.tick + i as u32) % 10 == 0 || self.units.get(u.target as usize).is_none_or(|t| !t.alive || t.team == u.team) {
            u.target = self.coarse.nearest(1 - u.team as usize, here[0], here[2], LOOK, 0.5, |o, d| {
                (!(d > 100.0 && terrain.hides(o.x, o.z)) && !self.veiled(&u, o.id as usize)).then_some(d * if DEFS[o.kind as usize].ranged { 0.5 } else { 1.0 })
            });
            // Nobody near and no flag to go to: after the last of them, however far.
            if u.target == NONE && (self.tick + i as u32) % 10 == 0 && self.game.as_ref().is_none_or(|m| m.flags.is_empty() || u.squad == NONE) {
                u.target = self.coarse.nearest(1 - u.team as usize, here[0], here[2], terrain.size, 1.0, |_, d| Some(d));
            }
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
                let (o, it) = (&self.units[j], self.shape(j));
                let (dx, dz) = (o.pos[0] - here[0], o.pos[2] - here[2]);
                let along = dx * dir[0] + dz * dir[1];
                let y = here[1] - o.pos[1];
                if o.alive && o.team != u.team && along <= 0.0 && along + step > 0.0 && (dx * dir[1] - dz * dir[0]).abs() < DIVE[2] + it.wide - 0.45 && y > -2.5 && y < it.tall + 0.8 && !self.dashing(j) {
                    out.acts.push((i as u32, men::Act::Dive(j as u32, def.damage * DIVE[4], here)));
                }
            });
        } else {
            let air = self.units.get(u.target as usize).is_some() && self.aloft(u.target as usize);
            let mark = self.units.get(u.target as usize).filter(|t| t.alive).map(|t| [t.pos[0], t.pos[1] + 0.6 * DEFS[t.kind as usize].tall, t.pos[2]]);
            let goal = mark.or_else(|| {
                let m = self.game.as_ref().filter(|m| u.squad != NONE && !m.flags.is_empty())?;
                let f = m.flags[m.squads[u.squad as usize].goal].pos;
                Some([f.0, terrain.height(f.0, f.1), f.1])
            });
            // A flag to be had below: down to it, unless one on wings is near or too many stand there.
            let land = self.prize(&u).filter(|f| u.balk <= 0.0 && !air && !self.beset(u.team, &[f.0, terrain.height(f.0, f.1), f.1]));
            if let Some(f) = land {
                let (dx, dz) = (f.0 - here[0], f.1 - here[2]);
                let l = dx.hypot(dz).max(0.1);
                let v = if l > 3.0 { PACE * (l / 12.0).clamp(0.3, 1.0) } else { 0.0 };
                let level = if l > 9.0 { self.ridge(terrain, &here, [dx, dz]) + 4.0 } else { terrain.height(here[0], here[2]) };
                want = [dx / l * v, ((level - here[1]) * 1.5).clamp(-7.0, 7.0), dz / l * v];
                u.yaw = turn(u.yaw, dx.atan2(dz), 4.0 * DT);
                if l < FLAG_RADIUS * 0.8 && self.touchdown(terrain, &here) {
                    (u.rung, u.fly, u.vel, u.anim, u.anim_t) = (airborne::FOOT, 0.0, [0.0; 2], ANIM_IDLE, 0.0);
                    u.pos[1] = terrain.height(here[0], here[2]);
                    return u;
                }
            } else if let Some(p) = goal {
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
                    // One on wings he crowds, so that they touch.
                    let near = ((if air { 0.5 } else { WIDE + 6.0 * luck } - l) / 8.0).clamp(-1.0, 1.0);
                    let round = if l > 40.0 { 0.0 } else { side * (1.0 - 0.6 * near.abs()) };
                    let v = [-dx / l * near + dz / l * round, -dz / l * near - dx / l * round];
                    want = [v[0] * PACE, 0.0, v[1] * PACE];
                }
            }
            // One on wings within arm's length he strikes with his weapon.
            if air && !stunned && u.cooldown <= 0.0 {
                let t = &self.units[u.target as usize];
                let reach = self.breadth(i) + def.range;
                if dist2(&t.pos, &here) + (t.pos[1] - here[1]).powi(2) < reach * reach {
                    (u.cooldown, u.anim, u.anim_t) = (def.interval, ANIM_ATTACK + u.seed as u8 % 4, 0.0);
                    out.events.push(Event { what: What::Swing, pos: here, a: FLYER as f32, b: 0.0 });
                    out.acts.push((i as u32, men::Act::Hit(u.target, def.damage, here)));
                }
            }
            let top = floor.max(self.ridge(terrain, &here, [want[0], want[2]]));
            // Against one in the air he flies at its height.
            let level = mark.filter(|_| air).map_or(top + HIGH + 5.0 * luck, |m| (m[1] - 0.6 * DEFS[FLYER as usize].tall).max(top + 0.5));
            // He rises only as fast as he goes ahead, and low down he always goes ahead.
            if level - here[1] > 3.0 && want[0].hypot(want[2]) < PACE * 0.8 {
                (want[0], want[2]) = (u.yaw.sin() * PACE, u.yaw.cos() * PACE);
            }
            if land.is_none() {
                want[1] = ((level - here[1]) * 1.2).clamp(-7.0, 1.0 + 0.6 * u.vel[0].hypot(u.vel[1]));
            }
            if u.gait > 0.0 {
                want[1] = 8.0;
            }
            self.inward(&here, &mut want);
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
        let off = if u.pass > 0.0 { [0.0; 3] } else { self.air_push(i, &here) };
        u.pos = self.fly(terrain, here, [(u.vel[0] + u.shove[0] + off[0]) * DT, (u.fly + off[1]) * DT, (u.vel[1] + u.shove[1] + off[2]) * DT]);
        // Stopped by masonry: up and over it. Under a vault or an arch, where he cannot rise either: back.
        let (meant, got) = (u.vel[0].hypot(u.vel[1]) * DT, (u.pos[0] - here[0]).hypot(u.pos[2] - here[2]));
        if meant > 0.15 && got < meant * 0.3 && u.pass <= 0.0 {
            if u.gait > 0.0 && u.pos[1] - here[1] < 0.05 {
                (u.vel, u.yaw) = (u.vel.map(|v| -v), u.yaw + std::f32::consts::PI);
            }
            u.gait = 1.0;
        }
        (u.pos[0], u.pos[2]) = (u.pos[0].clamp(3.0, end), u.pos[2].clamp(3.0, end));
        // Over whatever stands there, though never up into rock; near the ground he glides out of the dive.
        let low = terrain.cover(u.pos[0], u.pos[2]) + 0.5;
        let up = low.min(u.pos[1] + 0.8);
        if u.pos[1] < low && !terrain.rock(u.pos[0], u.pos[2], up, ROOM) {
            (u.pos[1], u.fly) = (up, 0.0);
        }
        // A dive steeply down that reaches the ground strikes it.
        if u.pass > 0.0 && u.pos[1] < low + 0.1 && u.fly < -SLAM_PITCH.tan() * u.vel[0].hypot(u.vel[1]) {
            u.pos[1] = self.under(&u.pos);
            (u.rung, u.pass, u.vel, u.fly, u.cooldown) = (GROUNDED[0], 0.0, [0.0; 2], 0.0, 0.3);
            out.acts.push((i as u32, men::Act::Slam(u.pos, def.damage * GROUNDED[1])));
        }
        u.shove = u.shove.map(|s| if s.abs() < 0.05 { 0.0 } else { s * (1.0 - SHOVE_DRAG * DT) });
        (u.deck, u.post, u.hunt, u.crew) = (NONE, NONE, NONE, 0);
        let speed = u.vel[0].hypot(u.vel[1]);
        if u.pass <= 0.0 && !stunned {
            if speed > 1.0 {
                u.yaw = turn(u.yaw, u.vel[0].atan2(u.vel[1]), 4.0 * DT);
            }
            let a = if speed > 3.0 || u.fly > 1.0 { ANIM_RUN } else { ANIM_IDLE };
            if a != u.anim {
                (u.anim, u.anim_t) = (a, luck);
            }
        }
        u
    }

    /// A bot flyer on his feet after a slam: he strikes whoever is by him, then takes off.
    fn grounded(&self, me: usize, mut u: Unit, terrain: &Terrain, out: &mut men::Out) -> Unit {
        let def = self.defs[u.team as usize][FLYER as usize];
        u.rung -= DT;
        if u.stun <= 0.0 && u.cooldown <= 0.0 {
            if let Some(t) = self.units.get(u.target as usize).filter(|t| t.alive && t.team != u.team && dist2(&t.pos, &u.pos) < def.range * def.range) {
                u.yaw = (t.pos[0] - u.pos[0]).atan2(t.pos[2] - u.pos[2]);
                (u.cooldown, u.anim, u.anim_t) = (def.interval, ANIM_ATTACK + u.seed as u8 % 4, 0.0);
                out.events.push(Event { what: What::Swing, pos: u.pos, a: FLYER as f32, b: 0.0 });
                out.acts.push((me as u32, men::Act::Hit(u.target, def.damage, u.pos)));
            }
        }
        slide(&mut u, terrain, [0.0; 2], true, &[]);
        settle(&mut u, terrain);
        if u.rung <= 0.0 {
            (u.rung, u.fly) = (0.0, GROUNDED[2]);
        }
        u
    }
}
