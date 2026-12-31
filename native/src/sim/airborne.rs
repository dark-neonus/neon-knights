//! Those on wings among walls, edges and each other; bot flyers who come down on foot to take a flag; and the rescue of bot units that stand stuck.
use super::*;

/// `rung` of a bot flyer who walks (a slam uses small values, a corpse in the air -1).
pub(super) const FOOT: f32 = 100.0;
/// He lands for a flag this near, walks on within this far of it, and leaves it when this many foes are by him within `BY` metres.
const LAND_FOR: f32 = 30.0;
const HOLD: f32 = FLAG_RADIUS * 0.7;
const BESET: usize = 4;
const BY: f32 = 6.0;
/// Seconds after a take off before he may land again, and speed of the take off.
const AGAIN: f32 = 5.0;
pub(super) const UP: f32 = 8.0;
/// How far ahead the roofs and walls are looked at, how close to the edge of the map a flyer turns back, and how hard two on wings push apart.
const AHEAD: [f32; 4] = [0.0, 3.0, 7.0, 12.0];
const EDGE: f32 = 14.0;
const APART: f32 = 8.0;
/// Seconds between two looks whether a man is stuck, how little he must have moved, and how far he is set on.
const PATIENCE: u32 = 120;
const MOVED: f32 = 0.7;
const HOP: f32 = 2.0;

impl Sim {
    /// The highest roof, wall or hill on the way ahead.
    pub(super) fn ridge(&self, terrain: &Terrain, p: &[f32; 3], dir: [f32; 2]) -> f32 {
        let l = dir[0].hypot(dir[1]).max(0.1);
        AHEAD.iter().map(|k| terrain.cover(p[0] + dir[0] / l * k, p[2] + dir[1] / l * k)).fold(f32::MIN, f32::max)
    }

    /// Turns a wanted velocity back from the edge of the map.
    pub(super) fn inward(&self, p: &[f32; 3], want: &mut [f32; 3]) {
        for (a, w) in [(0, 0), (2, 2)] {
            if p[a] < EDGE && want[w] < 0.0 || p[a] > self.terrain.size - EDGE && want[w] > 0.0 {
                want[w] = -want[w];
            }
        }
    }

    /// Speed that takes one on wings out of the others on wings, friend or foe.
    pub(super) fn air_push(&self, i: usize, p: &[f32; 3]) -> [f32; 3] {
        let (r, mut push) = (self.breadth(i), [0.0f32; 3]);
        self.bodies(p[0], p[2], r + 1.0, |j| {
            let o = &self.units[j];
            if j == i || !o.alive || !self.aloft(j) {
                return;
            }
            let mut d = [p[0] - o.pos[0], p[1] - o.pos[1], p[2] - o.pos[2]];
            let mut l = (d[0] * d[0] + d[1] * d[1] + d[2] * d[2]).sqrt();
            if l >= r {
                return;
            }
            if l < 0.05 {
                // In one spot: each his own way.
                let a = i as f32 * 2.4;
                (d, l) = ([a.sin(), 0.0, a.cos()], 1.0);
                (0..3).for_each(|k| push[k] += d[k] * APART);
                return;
            }
            (0..3).for_each(|k| push[k] += d[k] / l * (1.0 - l / r) * APART);
        });
        push
    }

    /// How near two on wings may be.
    pub(super) fn breadth(&self, i: usize) -> f32 {
        self.shape(i).wide * 2.0
    }

    /// The nearest flag within reach that is not his side's.
    pub(super) fn prize(&self, u: &Unit) -> Option<(f32, f32)> {
        let far = |p: (f32, f32)| (p.0 - u.pos[0]).hypot(p.1 - u.pos[2]);
        self.game.as_ref()?.flags.iter().filter(|f| f.owner != u.team as i8 && far(f.pos) < LAND_FOR).map(|f| f.pos).min_by(|a, b| far(*a).total_cmp(&far(*b)))
    }

    /// Foes on the ground around a place.
    pub(super) fn beset(&self, team: u8, p: &[f32; 3]) -> bool {
        let mut n = 0;
        self.bodies(p[0], p[2], BY, |j| {
            let o = &self.units[j];
            n += (o.alive && o.team != team && (o.pos[1] - p[1]).abs() < 3.0 && (o.pos[0] - p[0]).hypot(o.pos[2] - p[2]) < BY) as usize;
        });
        n >= BESET
    }

    /// May he set his feet down here? Not on roofs, walls or blocked ground.
    pub(super) fn touchdown(&self, terrain: &Terrain, p: &[f32; 3]) -> bool {
        !terrain.is_blocked(p[0], p[2]) && p[1] - terrain.height(p[0], p[2]) < 1.2 && self.under(p) - terrain.height(p[0], p[2]) < 0.6
    }

    /// A bot flyer on foot: he fights as a soldier and holds the flag, until it is taken, many beset him or the foe is far.
    pub(super) fn stride(&self, me: usize, mut u: Unit, terrain: &Terrain, out: &mut men::Out) -> Unit {
        let def = self.defs[u.team as usize][FLYER as usize];
        u.cooldown -= DT;
        u.balk -= DT;
        if (self.tick + me as u32) % 6 == 0 || self.units.get(u.target as usize).is_some_and(|t| !t.alive) {
            u.target = self.coarse.nearest(1 - u.team as usize, u.pos[0], u.pos[2], 14.0, 0.5, |o, d| ((o.y - u.pos[1]).abs() < 3.0 && !self.veiled(&u, o.id as usize)).then_some(d));
        }
        let flag = self.prize(&u).filter(|f| (f.0 - u.pos[0]).hypot(f.1 - u.pos[2]) < FLAG_RADIUS * 1.5);
        let target = self.units.get(u.target as usize).filter(|t| t.alive && t.team != u.team).copied();
        let mut want = [0.0f32; 2];
        if let Some(t) = target {
            let (dx, dz) = (t.pos[0] - u.pos[0], t.pos[2] - u.pos[2]);
            let l = dx.hypot(dz).max(0.01);
            if gap(&t, &DEFS[t.kind as usize], u.pos[0], u.pos[2]) < def.range + def.wide - 0.45 {
                u.yaw = turn(u.yaw, dx.atan2(dz), 10.0 * DT);
                if u.stun <= 0.0 && u.cooldown <= 0.0 {
                    (u.cooldown, u.anim, u.anim_t) = (def.interval, ANIM_ATTACK + u.seed as u8 % 4, 0.0);
                    out.events.push(Event { what: What::Swing, pos: u.pos, a: FLYER as f32, b: 0.0 });
                    out.acts.push((me as u32, men::Act::Hit(u.target, def.damage, u.pos)));
                }
            } else {
                want = [dx / l, dz / l];
            }
        } else if let Some(f) = flag {
            let (a, d) = ((u.seed % 628) as f32 * 0.01, HOLD * (u.seed / 628 % 10) as f32 * 0.1);
            let (dx, dz) = (f.0 + a.sin() * d - u.pos[0], f.1 + a.cos() * d - u.pos[2]);
            let l = dx.hypot(dz);
            if l > 0.7 {
                want = terrain.around(&u.pos, [dx / l, dz / l]);
            }
        }
        if u.stun > 0.0 {
            want = [0.0; 2];
        }
        let push = self.crowd(me, &u, def.wide * 1.1);
        for a in 0..2 {
            u.vel[a] += (want[a] * def.speed + push[a] * 5.0 - u.vel[a]) * 10.0 * DT;
        }
        let walk = u.vel;
        let shut = &self.shut[u.team as usize];
        slide(&mut u, terrain, walk, true, shut);
        settle(&mut u, terrain);
        let moving = u.vel[0].hypot(u.vel[1]) > 0.6;
        if moving && target.is_none() {
            u.yaw = turn(u.yaw, u.vel[0].atan2(u.vel[1]), 8.0 * DT);
        }
        if !(ANIM_ATTACK..ANIM_HIT).contains(&u.anim) || u.anim_t > ATTACK_TIME {
            let a = if moving { ANIM_RUN } else { ANIM_IDLE };
            if a != u.anim {
                (u.anim, u.anim_t) = (a, 0.0);
            }
        }
        let leaves = (self.tick + me as u32) % 15 == 0 && (self.beset(u.team, &u.pos) || flag.is_none() && target.is_none());
        if leaves {
            (u.rung, u.fly, u.balk) = (0.0, UP, AGAIN);
        }
        u
    }

    /// A bot who wants to go somewhere and has not got on for some seconds is set a step aside, or out of what shuts him in.
    pub(super) fn rescue(&self, i: usize, u: &mut Unit, want: [f32; 2], terrain: &Terrain) {
        if (self.tick + i as u32 * 7) % PATIENCE != 0 {
            return;
        }
        let was = std::mem::replace(&mut u.anchor, [u.pos[0], u.pos[2]]);
        if want[0].hypot(want[1]) < 0.3 || (u.pos[0] - was[0]).hypot(u.pos[2] - was[1]) > MOVED || u.deck != NONE || u.ladder != 0 || u.mount != 0 || u.crew != 0 {
            return;
        }
        let shut = &self.shut[u.team as usize];
        let shutin = terrain.is_blocked(u.pos[0], u.pos[2]);
        let open = |x: f32, z: f32| !terrain.is_blocked(x, z) && terrain.open_to(u.kind, x, z, u.pos[1], false, shut);
        let base = want[1].atan2(want[0]) + if u.seed % 2 == 0 { 0.0 } else { std::f32::consts::PI };
        // Out of a wall: the nearest free ground. Otherwise to one side or back, without passing through anything.
        let far = if shutin { 12 } else { 1 };
        let found = (1..=far).flat_map(|r| (0..8).map(move |k| (r as f32 * HOP, base + (k as f32 + 2.0) * std::f32::consts::FRAC_PI_4))).map(|(r, a)| (u.pos[0] + a.cos() * r, u.pos[2] + a.sin() * r)).find(|p| {
            open(p.0, p.1) && (shutin || open((u.pos[0] + p.0) * 0.5, (u.pos[2] + p.1) * 0.5))
        });
        if let Some((x, z)) = found {
            (u.pos[0], u.pos[2], u.vel) = (x, z, [0.0; 2]);
            u.pos[1] = terrain.floor(x, z, u.pos[1] + 0.5);
            u.anchor = [x, z];
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn field() -> Sim {
        let mut s = Sim::new(Terrain::generate(512.0, 7), [(230.0, 256.0), (300.0, 256.0)]);
        s.step();
        s
    }

    fn run(s: &mut Sim, seconds: f32) {
        for _ in 0..(seconds * 30.0) as u32 {
            s.step();
            s.events.clear();
        }
    }

    /// Two on wings in one spot are pushed apart and strike each other until one falls.
    #[test]
    fn last_two_fliers_finish_each_other() {
        let mut s = field();
        let a = s.spawn(0, FLYER, 260.0, 256.0, 0.0) as usize;
        let b = s.spawn(1, FLYER, 260.0, 256.0, 0.0) as usize;
        s.units[b].pos = s.units[a].pos;
        run(&mut s, 0.5);
        let d = dist2(&s.units[a].pos, &s.units[b].pos) + (s.units[a].pos[1] - s.units[b].pos[1]).powi(2);
        assert!(d > 0.5, "apart: {d}");
        run(&mut s, 90.0);
        assert!(!s.units[a].alive || !s.units[b].alive, "hp {} {}", s.units[a].hp, s.units[b].hp);
    }

    /// Pressed against the edge of the map he comes back in.
    #[test]
    fn edge_turns_a_flyer_back() {
        let mut s = field();
        let a = s.spawn(0, FLYER, 4.0, 256.0, 0.0) as usize;
        s.spawn(1, 0, 2.5, 256.0, 0.0);
        s.units[a].vel = [-12.0, 0.0];
        let mut most: f32 = 0.0;
        for _ in 0..90 {
            run(&mut s, 0.033);
            most = most.max(s.units[a].pos[0]);
        }
        assert!(most > 8.0, "{most}");
    }

    /// A castle wall between him and his foe: he goes over it.
    #[test]
    fn flyer_rises_over_a_wall() {
        let m = crate::land::world::Map::of("L03D", 5, [0; 2]);
        let mut s = Sim::new(m.terrain, m.bases);
        s.step();
        let c = s.terrain.works.castles[0].clone();
        let (f, out) = (c.turn, c.half + 14.0);
        let from = (c.centre.0 + f.0 * out, c.centre.1 + f.1 * out);
        let a = s.spawn(0, FLYER, from.0, from.1, 0.0) as usize;
        let t = s.spawn(1, 0, c.centre.0, c.centre.1, 0.0) as usize;
        let mut near = f32::MAX;
        for n in 0..300 {
            if n % 30 == 0 { let u = s.units[a]; println!("{:?} alive {} tgt {} t {:?} c {:?} {:?} {}", u.pos, u.alive, u.target, s.units[t].pos, c.centre, c.turn, c.half); }
            (s.units[t].pos, s.units[t].hp, s.units[t].stun) = ([c.centre.0, s.terrain.height(c.centre.0, c.centre.1), c.centre.1], 1e6, 1.0);
            run(&mut s, 0.033);
            near = near.min(dist2(&s.units[a].pos, &s.units[t].pos).sqrt());
        }
        assert!(near < 10.0, "{near} from the foe in the yard");
    }

    /// Over a flag that is not his he lands, takes it on foot and takes off again.
    #[test]
    fn landing_takes_a_flag() {
        let mut s = field();
        s.start(&[(265.0, 256.0)], [0; 2], &[1.0], [50; 2], 1e9);
        let a = s.spawn(0, FLYER, 255.0, 256.0, 0.0) as usize;
        let (mut walked, mut again) = (false, false);
        for _ in 0..900 {
            run(&mut s, 0.033);
            walked |= s.units[a].rung > 50.0;
            let u = s.units[a]; if s.tick % 30 == 0 { println!("{:?} rung {} tgt {} prize {:?}", u.pos, u.rung, u.target, s.prize(&u)); }
            again |= walked && s.units[a].rung <= 0.0;
        }
        assert!(walked && again, "walked {walked}, took off {again}");
        assert_eq!(s.game.as_ref().unwrap().flags[0].owner, 0);
    }

    /// The player on the winged kind folds, strikes on foot and holds a flag.
    #[test]
    fn player_flyer_fights_on_foot() {
        let mut s = field();
        assert!(s.enter(FLYER, 0));
        run(&mut s, 0.1);
        let id = s.player.id as usize;
        let p = s.units[id].pos;
        let foe = s.spawn(1, 0, p[0], p[2] + 1.6, 0.0) as usize;
        let hp = s.units[foe].hp;
        for _ in 0..90 {
            (s.units[foe].stun, s.player.input.yaw, s.player.input.attack) = (9.0, 0.0, 1.0);
            run(&mut s, 0.033);
        }
        println!("{:?} {:?} strike {} anim {}", s.units[id].pos, s.units[foe].pos, s.units[id].strike, s.units[id].anim);
        assert!(!s.magic.heroes[0].winged && s.units[foe].hp < hp, "winged {}", s.magic.heroes[0].winged);
    }
}
