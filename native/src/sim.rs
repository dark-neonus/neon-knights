//! Battle simulation: fixed 30 Hz tick, no engine dependency.
use crate::world::{NEIGHBOURS, Terrain};
use std::sync::Arc;
use std::sync::mpsc::{Receiver, Sender, channel};

pub const DT: f32 = 1.0 / 30.0;
const COARSE: f32 = 16.0;
const FINE: f32 = 2.0;
const NONE: u32 = u32::MAX;
const CORPSE_TICKS: u32 = 600;
const MAX_CORPSES: usize = 300;
const GRAVITY: f32 = 9.8;

#[derive(Clone, Copy)]
pub struct UnitDef {
    pub hp: f32,
    pub armour: f32,
    pub speed: f32,
    pub damage: f32,
    pub interval: f32,
    pub range: f32,
    pub ranged: bool,
    pub block: f32,
    pub scale: f32,
}

const fn d(hp: f32, armour: f32, speed: f32, damage: f32, interval: f32, range: f32, ranged: bool, block: f32, scale: f32) -> UnitDef {
    UnitDef { hp, armour, speed, damage, interval, range, ranged, block, scale }
}

/// SPEC section 5, U01..U11. Magic, cleave, charge and riders come in stage 4.
pub const DEFS: [UnitDef; 11] = [
    d(100.0, 0.15, 4.0, 25.0, 1.0, 2.0, false, 0.1, 1.0),
    d(110.0, 0.25, 3.4, 28.0, 1.3, 3.2, false, 0.25, 1.0),
    d(70.0, 0.05, 4.0, 22.0, 1.8, 80.0, true, 0.0, 1.0),
    d(80.0, 0.10, 3.4, 45.0, 3.5, 110.0, true, 0.0, 1.0),
    d(180.0, 0.40, 3.2, 40.0, 1.3, 2.2, false, 0.25, 1.0),
    d(260.0, 0.50, 2.8, 65.0, 1.8, 2.6, false, 0.1, 1.12),
    d(380.0, 0.60, 2.4, 90.0, 2.6, 2.8, false, 0.1, 1.25),
    d(200.0, 0.25, 9.0, 35.0, 1.1, 2.5, false, 0.1, 1.0),
    d(60.0, 0.0, 3.6, 70.0, 3.5, 60.0, true, 0.0, 1.0),
    d(60.0, 0.0, 3.6, 20.0, 5.0, 20.0, true, 0.0, 1.0),
    d(2500.0, 0.30, 2.6, 80.0, 2.5, 4.0, false, 0.0, 2.2),
];

pub const ANIM_IDLE: u8 = 0;
pub const ANIM_RUN: u8 = 1;
/// Several clips per state, picked at random or by hit direction. Order must match game/units/unit_library.gd.
pub const ANIM_ATTACK: u8 = 2; // 4 variants
pub const ANIM_HIT: u8 = 6; // front, head, left, right, back
pub const ANIM_KNOCKDOWN: u8 = 11;
pub const ANIM_DEATH: u8 = 12; // 4 variants
pub const ANIMS: usize = 16;
/// Attack clips are baked so that the blow lands at this moment.
const CONTACT: f32 = 0.4;
const ATTACK_TIME: f32 = 1.05;
const KNOCKDOWN_TIME: f32 = 2.2;
const STAGGER_TIME: f32 = 0.6;
/// How fast a shove dies out, 1/s. A shove of speed v carries a man v / SHOVE_DRAG metres. The stagger clips step at this pace.
const SHOVE_DRAG: f32 = 5.0;
/// Unarmoured damage of one blow that throws a man off his feet.
const KNOCKDOWN_DAMAGE: f32 = 65.0;

#[derive(Clone, Copy)]
pub struct Unit {
    pub kind: u8,
    pub team: u8,
    pub alive: bool,
    pub anim: u8,
    pub pos: [f32; 3],
    pub prev: [f32; 3],
    pub yaw: f32,
    pub prev_yaw: f32,
    pub vel: [f32; 2],
    shove: [f32; 2], // speed given by blows, on top of walking
    pub hp: f32,
    pub flash: f32,
    pub anim_t: f32,
    cooldown: f32,
    strike: f32, // time until the started attack lands; negative = none
    stun: f32,     // cannot act while positive
    poise: f32,    // time until the next stagger is possible
    target: u32,
    died: u32,
    seed: u32,
}

#[derive(Clone, Copy)]
pub struct Arrow {
    pub pos: [f32; 3],
    pub prev: [f32; 3],
    pub vel: [f32; 3],
    team: u8,
    damage: f32,
    life: f32,
}

/// Moves a unit by its walking speed plus what is left of the last shove.
fn slide(u: &mut Unit, terrain: &Terrain, walk: [f32; 2]) {
    let v = [walk[0] + u.shove[0], walk[1] + u.shove[1]];
    if v == [0.0; 2] {
        return;
    }
    let (nx, nz) = (u.pos[0] + v[0] * DT, u.pos[2] + v[1] * DT);
    if !terrain.is_blocked(nx, u.pos[2]) {
        u.pos[0] = nx;
    }
    if !terrain.is_blocked(u.pos[0], nz) {
        u.pos[2] = nz;
    }
    u.pos[1] = terrain.height(u.pos[0], u.pos[2]);
    u.shove = u.shove.map(|s| if s.abs() < 0.05 { 0.0 } else { s * (1.0 - SHOVE_DRAG * DT) });
}

struct Grid {
    cell: f32,
    n: usize,
    head: Vec<u32>,
    next: Vec<u32>,
}

impl Grid {
    fn new(size: f32, cell: f32) -> Self {
        let n = (size / cell).ceil() as usize;
        Grid { cell, n, head: vec![NONE; n * n], next: vec![] }
    }
    fn at(&self, v: f32) -> usize {
        ((v / self.cell).max(0.0) as usize).min(self.n - 1)
    }
    fn rebuild(&mut self, units: &[Unit]) {
        self.head.fill(NONE);
        self.next.clear();
        self.next.resize(units.len(), NONE);
        for (i, u) in units.iter().enumerate().filter(|(_, u)| u.alive) {
            let c = self.at(u.pos[2]) * self.n + self.at(u.pos[0]);
            self.next[i] = self.head[c];
            self.head[c] = i as u32;
        }
    }
    fn each(&self, x: f32, z: f32, r: f32, mut f: impl FnMut(usize)) {
        for cz in self.at(z - r)..=self.at(z + r) {
            for cx in self.at(x - r)..=self.at(x + r) {
                let mut i = self.head[cz * self.n + cx];
                while i != NONE {
                    f(i as usize);
                    i = self.next[i as usize];
                }
            }
        }
    }
}

pub struct Sim {
    pub terrain: Arc<Terrain>,
    pub units: Vec<Unit>,
    pub arrows: Vec<Arrow>,
    pub base: [(f32, f32); 2],
    pub reinforce: bool,
    pub kills: [u32; 2],
    pub tick: u32,
    free: Vec<u32>,
    corpses: std::collections::VecDeque<u32>,
    flow: [Arc<Vec<u8>>; 2],
    flow_tx: Sender<(usize, Vec<u8>)>,
    flow_rx: Receiver<(usize, Vec<u8>)>,
    fine: Grid,
    coarse: Grid,
    rng: u32,
}

impl Sim {
    pub fn new(terrain: Terrain, base: [(f32, f32); 2]) -> Self {
        let (flow_tx, flow_rx) = channel();
        let flow = [Arc::new(terrain.flow_field(base[1])), Arc::new(terrain.flow_field(base[0]))];
        let size = terrain.size;
        Sim {
            terrain: Arc::new(terrain),
            units: vec![],
            arrows: vec![],
            base,
            reinforce: false,
            kills: [0; 2],
            tick: 0,
            free: vec![],
            corpses: Default::default(),
            flow,
            flow_tx,
            flow_rx,
            fine: Grid::new(size, FINE),
            coarse: Grid::new(size, COARSE),
            rng: 0x1234_5678,
        }
    }

    fn rand(&mut self) -> f32 {
        self.rng ^= self.rng << 13;
        self.rng ^= self.rng >> 17;
        self.rng ^= self.rng << 5;
        (self.rng >> 8) as f32 / (1u32 << 24) as f32
    }

    /// Spawns one unit near a point, on walkable ground.
    pub fn spawn(&mut self, team: u8, kind: u8, x: f32, z: f32, spread: f32) {
        let (mut px, mut pz) = (x, z);
        for _ in 0..20 {
            px = x + (self.rand() - 0.5) * spread * 2.0;
            pz = z + (self.rand() - 0.5) * spread * 2.0;
            if !self.terrain.is_blocked(px, pz) {
                break;
            }
        }
        let p = [px, self.terrain.height(px, pz), pz];
        let seed = (self.rand() * 1e6) as u32;
        let yaw = self.rand() * 6.28;
        let u = Unit {
            kind, team, alive: true, anim: ANIM_IDLE, pos: p, prev: p, yaw, prev_yaw: yaw, vel: [0.0; 2], shove: [0.0; 2],
            hp: DEFS[kind as usize].hp, flash: 0.0, anim_t: seed as f32 * 0.01 % 2.0, cooldown: 0.0, strike: -1.0, stun: 0.0, poise: 0.0,
            target: NONE, died: 0, seed,
        };
        match self.free.pop() {
            Some(i) => self.units[i as usize] = u,
            None => self.units.push(u),
        }
    }

    pub fn alive(&self) -> usize {
        self.units.iter().filter(|u| u.alive).count()
    }

    /// Recomputes a team's flow field on a worker thread; it is swapped in when ready.
    pub fn retarget(&self, team: usize, goal: (f32, f32)) {
        let (t, tx) = (self.terrain.clone(), self.flow_tx.clone());
        std::thread::spawn(move || {
            let _ = tx.send((team, t.flow_field(goal)));
        });
    }

    fn hurt(&mut self, i: usize, damage: f32, from: Option<[f32; 3]>) {
        if !self.units[i].alive {
            return;
        }
        let (roll, pick) = (self.rand(), self.rand());
        let tick = self.tick;
        let u = &mut self.units[i];
        let def = &DEFS[u.kind as usize];
        let mut dmg = damage * (1.0 - def.armour);
        let mut blocked = false;
        let mut side = 0; // 0 front, 2 left, 3 right, 4 back
        let mut away = [0.0f32; 2];
        if let Some(p) = from {
            let (dx, dz) = (p[0] - u.pos[0], p[2] - u.pos[2]);
            let l = dx.hypot(dz).max(0.01);
            let ahead = (dx * u.yaw.sin() + dz * u.yaw.cos()) / l;
            let left = (dx * u.yaw.cos() - dz * u.yaw.sin()) / l;
            blocked = ahead > 0.0 && roll < def.block;
            if blocked {
                dmg *= 0.2;
            }
            if left.abs() > 0.6 {
                side = if left > 0.0 { 2 } else { 3 };
            } else if ahead < 0.0 {
                side = 4;
            } else if pick < 0.4 {
                side = 1; // to the head
            }
            away = [-dx / l, -dz / l];
        }
        let small = def.scale < 2.0;
        let down = damage >= KNOCKDOWN_DAMAGE && def.scale <= 1.0 && !blocked;
        let stagger = !blocked && u.poise <= 0.0 && small;
        // Metres the blow carries him: a shield block shifts him, a clean hit drives him back, a heavy one throws him.
        let far = if !small { 0.0 } else if down { 2.4 } else if blocked { 0.25 } else if stagger { (0.5 + damage * 0.015).min(1.3) } else { 0.3 } / def.scale;
        u.shove = away.map(|a| a * far * SHOVE_DRAG);
        u.hp -= dmg;
        u.flash = 1.0;
        if u.hp <= 0.0 {
            u.alive = false;
            // Heavy blows throw the body, others pick a death at random.
            u.anim = ANIM_DEATH + if damage >= KNOCKDOWN_DAMAGE { 2 } else { [0, 1, 3, 1][(pick * 4.0) as usize % 4] };
            u.anim_t = 0.0;
            u.died = tick;
            u.vel = [0.0; 2];
            u.shove = u.shove.map(|v| v * 1.3);
            let (team, kind) = (u.team, u.kind);
            self.kills[1 - team as usize] += 1;
            self.corpses.push_back(i as u32);
            if self.reinforce {
                let b = self.base[team as usize];
                self.spawn(team, kind, b.0, b.1, 25.0);
            }
        } else if stagger {
            u.anim = if down { ANIM_KNOCKDOWN } else { ANIM_HIT + side };
            u.anim_t = 0.0;
            u.stun = if down { KNOCKDOWN_TIME } else { STAGGER_TIME };
            u.poise = u.stun + 1.2; // no endless stagger
            u.strike = -1.0;
        }
    }

    pub fn step(&mut self) {
        self.tick += 1;
        while let Ok((team, f)) = self.flow_rx.try_recv() {
            self.flow[team] = Arc::new(f);
        }
        while let Some(&c) = self.corpses.front() {
            if self.corpses.len() <= MAX_CORPSES && self.tick - self.units[c as usize].died < CORPSE_TICKS {
                break;
            }
            self.corpses.pop_front();
            self.units[c as usize].kind = u8::MAX; // hidden, slot reusable
            self.free.push(c);
        }
        self.fine.rebuild(&self.units);
        self.coarse.rebuild(&self.units);

        let terrain = self.terrain.clone();
        let mut hits: Vec<(usize, f32, [f32; 3])> = vec![];
        for i in 0..self.units.len() {
            let mut u = self.units[i];
            if u.kind == u8::MAX {
                continue;
            }
            u.prev = u.pos;
            u.prev_yaw = u.yaw;
            u.anim_t += DT;
            u.flash = (u.flash - DT * 5.0).max(0.0);
            if !u.alive {
                slide(&mut u, &terrain, [0.0; 2]); // bodies fly too
                self.units[i] = u;
                continue;
            }
            let def = DEFS[u.kind as usize];
            u.cooldown -= DT;
            u.stun -= DT;
            u.poise -= DT;
            let stunned = u.stun > 0.0;

            let lost = u.target == NONE || {
                let t = &self.units[u.target as usize];
                !t.alive || t.team == u.team
            };
            if (self.tick + i as u32) % 6 == 0 {
                u.target = self.find_target(&u, if def.ranged { def.range } else { 30.0 });
            } else if lost {
                u.target = NONE;
            }

            let mut want = [0.0f32; 2];
            let mut in_range = false;
            if u.target != NONE {
                let t = self.units[u.target as usize];
                let (dx, dz) = (t.pos[0] - u.pos[0], t.pos[2] - u.pos[2]);
                let dist = (dx * dx + dz * dz).sqrt().max(0.01);
                in_range = dist <= def.range;
                if in_range {
                    u.yaw = turn(u.yaw, dx.atan2(dz), 8.0 * DT);
                } else {
                    want = [dx / dist, dz / dist];
                }
                if in_range && !stunned && u.cooldown <= 0.0 && u.strike < 0.0 {
                    u.cooldown = def.interval * (0.9 + 0.2 * self.rand());
                    u.strike = CONTACT;
                    u.anim = ANIM_ATTACK + (self.rand() * 4.0) as u8 % 4;
                    u.anim_t = 0.0;
                }
            } else {
                let k = self.flow[u.team as usize][terrain.cell(u.pos[0], u.pos[2])];
                if k > 0 {
                    let (dx, dz) = NEIGHBOURS[k as usize - 1];
                    let l = ((dx * dx + dz * dz) as f32).sqrt();
                    // A small personal offset keeps columns from marching in one line.
                    let a = ((u.seed % 100) as f32 / 100.0 - 0.5) * 0.7;
                    let (x, z) = (dx as f32 / l, dz as f32 / l);
                    want = [x * a.cos() - z * a.sin(), x * a.sin() + z * a.cos()];
                }
            }

            if u.strike >= 0.0 {
                u.strike -= DT;
                if u.strike < 0.0 && u.target != NONE {
                    let t = self.units[u.target as usize];
                    if def.ranged {
                        self.shoot(&u, &t, &def);
                    } else if dist2(&u.pos, &t.pos) < (def.range + 0.6).powi(2) {
                        hits.push((u.target as usize, def.damage, u.pos));
                    }
                }
            }

            if stunned {
                want = [0.0; 2];
            }
            let mut push = [0.0f32; 2];
            let r = 0.45 * def.scale;
            let units = &self.units;
            self.fine.each(u.pos[0], u.pos[2], r + 1.0, |j| {
                if j == i {
                    return;
                }
                let o = &units[j];
                let (dx, dz) = (u.pos[0] - o.pos[0], u.pos[2] - o.pos[2]);
                let min = r + 0.45 * DEFS[o.kind as usize].scale;
                let d2 = dx * dx + dz * dz;
                if d2 < min * min {
                    let l = d2.sqrt().max(0.05);
                    let f = (min - l) / min / l;
                    push[0] += dx * f;
                    push[1] += dz * f;
                }
            });
            let s = def.speed;
            for a in 0..2 {
                u.vel[a] += (want[a] * s + push[a] * 5.0 - u.vel[a]) * (10.0 * DT);
            }
            let walk = u.vel;
            slide(&mut u, &terrain, walk);
            let moving = u.vel[0].hypot(u.vel[1]) > 0.6;
            if moving && !in_range && !stunned {
                u.yaw = turn(u.yaw, u.vel[0].atan2(u.vel[1]), 8.0 * DT);
            }
            let attacking = (ANIM_ATTACK..ANIM_HIT).contains(&u.anim) && u.anim_t < ATTACK_TIME.min(def.interval * 0.9);
            let busy = stunned || attacking && (!moving || u.strike >= 0.0);
            if !busy {
                let a = if moving { ANIM_RUN } else { ANIM_IDLE };
                if a != u.anim {
                    u.anim = a;
                    u.anim_t = (u.seed % 100) as f32 * 0.01;
                }
            }
            self.units[i] = u;
        }
        for (t, dmg, from) in hits {
            self.hurt(t, dmg, Some(from));
        }
        self.step_arrows(&terrain);
    }

    fn find_target(&self, u: &Unit, range: f32) -> u32 {
        // Growing search rings: most soldiers find someone close and stop early.
        let mut r = 8.0f32;
        loop {
            let r_now = r.min(range);
            let (mut best, mut bd) = (NONE, r_now * r_now);
            self.coarse.each(u.pos[0], u.pos[2], r_now, |j| {
                let o = &self.units[j];
                if o.team != u.team {
                    let d = dist2(&u.pos, &o.pos);
                    if d < bd {
                        bd = d;
                        best = j as u32;
                    }
                }
            });
            if best != NONE || r_now >= range {
                return best;
            }
            r *= 2.5;
        }
    }

    fn shoot(&mut self, u: &Unit, t: &Unit, def: &UnitDef) {
        let from = [u.pos[0], u.pos[1] + 1.5, u.pos[2]];
        let (dx, dz) = (t.pos[0] - from[0], t.pos[2] - from[2]);
        let dist = dx.hypot(dz).max(1.0);
        let speed = if def.interval > 3.0 { 60.0 } else { 38.0 };
        let time = dist / speed;
        let spread = 0.02 * dist;
        let (ex, ez) = ((self.rand() - 0.5) * spread, (self.rand() - 0.5) * spread);
        let aim = [dx + t.vel[0] * time + ex, t.pos[1] + 1.1 - from[1], dz + t.vel[1] * time + ez];
        self.arrows.push(Arrow {
            pos: from,
            prev: from,
            vel: [aim[0] / time, aim[1] / time + 0.5 * GRAVITY * time, aim[2] / time],
            team: u.team,
            damage: def.damage,
            life: 6.0,
        });
    }

    fn step_arrows(&mut self, terrain: &Terrain) {
        let mut arrows = std::mem::take(&mut self.arrows);
        arrows.retain_mut(|a| {
            a.prev = a.pos;
            a.vel[1] -= GRAVITY * DT;
            a.life -= DT;
            // Sub-steps of at most about 0.7 m so fast arrows cannot pass through a body.
            for _ in 0..3 {
                for k in 0..3 {
                    a.pos[k] += a.vel[k] * DT / 3.0;
                }
                let mut hit = NONE;
                let units = &self.units;
                self.fine.each(a.pos[0], a.pos[2], 0.5, |j| {
                    let o = &units[j];
                    let s = DEFS[o.kind as usize].scale;
                    let y = a.pos[1] - o.pos[1];
                    if o.team != a.team && y > 0.0 && y < 1.85 * s && dist2(&a.pos, &o.pos) < (0.45 * s).powi(2) {
                        hit = j as u32;
                    }
                });
                if hit != NONE {
                    self.hurt(hit as usize, a.damage, Some(a.prev));
                    return false;
                }
            }
            a.life > 0.0 && a.pos[1] > terrain.height(a.pos[0], a.pos[2])
        });
        self.arrows = arrows;
    }
}

fn dist2(a: &[f32; 3], b: &[f32; 3]) -> f32 {
    (a[0] - b[0]).powi(2) + (a[2] - b[2]).powi(2)
}

pub fn angle_delta(a: f32, b: f32) -> f32 {
    use std::f32::consts::{PI, TAU};
    (b - a + PI).rem_euclid(TAU) - PI
}

fn turn(a: f32, b: f32, max: f32) -> f32 {
    a + angle_delta(a, b).clamp(-max, max)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn battle(n: usize) -> Sim {
        let mut s = Sim::new(Terrain::generate(2048.0, 7), [(1100.0, 1024.0), (1220.0, 1024.0)]);
        for i in 0..n {
            let b = s.base[i % 2];
            s.spawn((i % 2) as u8, [0, 1, 2, 4][i / 2 % 4], b.0, b.1, 30.0);
        }
        s
    }

    #[test]
    fn hits_stagger_and_heavy_hits_knock_down() {
        let mut s = battle(2);
        let front = |s: &Sim| [s.units[0].pos[0] + s.units[0].yaw.sin(), 0.0, s.units[0].pos[2] + s.units[0].yaw.cos()];
        while s.units[0].poise <= 0.0 {
            s.units[0].hp = 100.0;
            let p = front(&s);
            s.hurt(0, 10.0, Some(p)); // may be blocked
        }
        assert!((ANIM_HIT..ANIM_KNOCKDOWN).contains(&s.units[0].anim));
        s.units[0].poise = 0.0;
        s.units[0].hp = 100.0;
        s.hurt(0, 80.0, None);
        assert_eq!(s.units[0].anim, ANIM_KNOCKDOWN);
        s.hurt(0, 80.0, None);
        assert_eq!(s.units[0].anim, ANIM_DEATH + 2);
    }

    #[test]
    fn blows_drive_men_back() {
        let mut s = battle(1);
        for (damage, least, most) in [(20.0, 0.5, 1.2), (70.0, 1.6, 3.0)] {
            let u = &mut s.units[0];
            (u.poise, u.stun, u.hp, u.shove, u.vel) = (0.0, 0.0, 1000.0, [0.0; 2], [0.0; 2]);
            let (from, yaw) = (u.pos, u.yaw);
            // From behind, so that it cannot be blocked.
            s.hurt(0, damage, Some([from[0] - yaw.sin(), 0.0, from[2] - yaw.cos()]));
            for _ in 0..(STAGGER_TIME / DT) as usize {
                s.step();
            }
            let to = s.units[0].pos;
            let moved = (to[0] - from[0]) * yaw.sin() + (to[2] - from[2]) * yaw.cos();
            assert!(moved > least && moved < most, "{damage} damage moved him {moved} m");
        }
    }

    #[test]
    fn same_seed_same_map() {
        assert!(Terrain::generate(512.0, 3).h == Terrain::generate(512.0, 3).h);
        assert!(Terrain::generate(512.0, 3).h != Terrain::generate(512.0, 4).h);
    }

    #[test]
    fn flow_field_leads_to_goal() {
        let t = Terrain::generate(2048.0, 7);
        let f = t.flow_field((1220.0, 1024.0));
        let (mut x, mut z) = (400.0f32, 1024.0f32); // other side of the river
        for _ in 0..5000 {
            let k = f[t.cell(x, z)];
            if k == 0 {
                break;
            }
            let (dx, dz) = NEIGHBOURS[k as usize - 1];
            x += dx as f32 * 4.0;
            z += dz as f32 * 4.0;
            assert!(!t.is_blocked(x, z));
        }
        assert!((x - 1220.0).hypot(z - 1024.0) < 8.0, "ended at {x} {z}");
    }

    #[test]
    fn battle_has_a_winner_and_no_bad_numbers() {
        let mut s = battle(200);
        for _ in 0..30 * 240 {
            s.step();
        }
        assert!(s.units.iter().all(|u| u.pos.iter().all(|v| v.is_finite())));
        let a = s.units.iter().filter(|u| u.alive && u.team == 0).count();
        let b = s.units.iter().filter(|u| u.alive && u.team == 1).count();
        assert!(a == 0 || b == 0, "still {a} v {b}");
        assert_eq!(s.kills[0] + s.kills[1] + (a + b) as u32, 200);
    }

    #[test]
    fn reinforcements_keep_the_army_size() {
        let mut s = battle(1000);
        s.reinforce = true;
        for _ in 0..30 * 60 {
            s.step();
        }
        assert_eq!(s.alive(), 1000);
        assert!(s.kills[0] > 20 && s.kills[1] > 20, "{:?}", s.kills);
    }
}
