//! Siege engines: catapult, trebuchet and battering ram, their crews and what they throw.
use super::field_engines::{FIELD, FIELD_SLOW};
use super::*;

pub const CATAPULT: u8 = 0;
pub const TREBUCHET: u8 = 1;
pub const RAM: u8 = 2;

/// What an engine can do. SPEC section 9.
pub struct Make {
    pub hp: f32,
    pub damage: f32,
    pub radius: f32,
    /// Seconds between two shots with a full crew.
    pub reload: f32,
    pub range: f32,
    /// Half width and half length on the ground.
    pub body: [f32; 2],
    /// Seconds from the release to the moment the stone leaves, or the ram hits.
    pub delay: f32,
    /// Where the stone leaves: height and distance ahead.
    pub mouth: [f32; 2],
}

pub const MAKES: [Make; 3] = [
    Make { hp: 750.0, damage: 400.0, radius: 5.0, reload: 5.5, range: 250.0, body: [1.5, 2.8], delay: 0.22, mouth: [3.6, 0.6] },
    Make { hp: 1300.0, damage: 1200.0, radius: 7.0, reload: 12.0, range: 400.0, body: [2.4, 4.2], delay: 0.8, mouth: [10.5, 1.0] },
    Make { hp: 1700.0, damage: 250.0, radius: 2.5, reload: 2.2, range: 5.5, body: [1.9, 4.0], delay: 0.35, mouth: [1.6, 4.4] },
];
/// Speed of the ram with a full crew.
const ROLL: f32 = 1.5;
/// Stretches of wall the bots break in one castle before they turn on the men behind.
const ENOUGH: usize = 3;
const LOW: f32 = 0.6; // steepness of the lowest and highest shot, in radians
const HIGH: f32 = 1.15;

#[derive(Clone, Copy, Debug, Serialize, Deserialize)]
pub struct Engine {
    pub kind: u8,
    pub team: u8,
    pub castle: u8,
    pub pos: [f32; 3],
    pub yaw: f32,
    pub hp: f32,
    /// Seconds until it is loaded.
    pub wait: f32,
    /// Seconds since it was released.
    pub fired: f32,
    /// Way rolled, for the wheels.
    pub rolled: f32,
    /// Steepness and speed of the shot on its way out.
    shot: [f32; 2],
    by: u32,
    /// Hands at work this tick.
    pub hands: u8,
    aim: [f32; 3],
    /// A catapult of the open field that is going forward, see sim/field_engines.rs.
    #[serde(default)]
    pub roll: bool,
}

#[derive(Clone, Copy, Default, Serialize, Deserialize)]
pub struct Stone {
    pub pos: [f32; 3],
    pub prev: [f32; 3],
    pub(super) vel: [f32; 3],
    pub(super) kind: u8,
    pub team: u8,
    by: u32,
}

#[cfg(test)]
impl Stone {
    /// A catapult's stone on its way.
    pub(super) fn thrown(pos: [f32; 3], vel: [f32; 3], team: u8) -> Stone {
        Stone { pos, prev: pos, vel, team, by: NONE, ..Default::default() }
    }
}

impl Engine {
    pub(super) fn new(kind: u8, team: u8, castle: u8, pos: [f32; 3], yaw: f32) -> Engine {
        Engine { kind, team, castle, pos, yaw, hp: MAKES[kind as usize].hp, wait: 3.0, fired: 9.0, rolled: 0.0, shot: [0.0; 2], by: NONE, hands: 0, aim: [0.0; 3], roll: false }
    }

    fn make(&self) -> &'static Make {
        &MAKES[self.kind as usize]
    }

    /// Place of a man of the crew: to the right and left, behind the middle.
    fn station(&self, n: usize) -> [f32; 2] {
        let (sin, cos) = self.yaw.sin_cos();
        let b = self.make().body;
        let (x, z) = (if n % 2 == 0 { b[0] + 0.6 } else { -b[0] - 0.6 }, -b[1] * 0.45);
        [self.pos[0] + x * cos + z * sin, self.pos[2] - x * sin + z * cos]
    }

    /// The player stands behind it, or beside the rear of the ram.
    fn stand(&self) -> [f32; 2] {
        let (sin, cos) = self.yaw.sin_cos();
        let b = self.make().body;
        let (x, z) = if self.kind == RAM { (b[0] + 0.7, -b[1] * 0.2) } else { (b[0] + 0.9, -b[1] * 0.6) };
        [self.pos[0] + x * cos + z * sin, self.pos[2] - x * sin + z * cos]
    }
}

impl Sim {
    /// The besiegers of every castle bring two catapults, a trebuchet and a ram. They stand along the road to its gate.
    pub(super) fn bring_engines(&mut self, flags: &[Flag]) {
        self.engines.clear();
        self.stones.clear();
        if self.owners.is_empty() {
            return;
        }
        let t = self.terrain.clone();
        for (c, castle) in t.works.castles.iter().enumerate() {
            let team = 1 - self.owners[c];
            let Some(f) = flags.iter().find(|f| f.pos == castle.flag) else { continue };
            let base = self.base[team as usize];
            let mut p = [base.0, t.height(base.0, base.1), base.1];
            let mut road = vec![p];
            for _ in 0..4000 {
                let d = t.follow(&f.flow, &p);
                let q = [p[0] + d[0] * 1.5, 0.0, p[2] + d[1] * 1.5];
                // Closed gates of the own castle do not end the road.
                if d == [0.0; 2] {
                    break;
                }
                p = [q[0], t.height(q[0], q[2]), q[2]];
                road.push(p);
            }
            let edge = |p: &[f32; 3]| (p[0] - castle.centre.0).hypot(p[2] - castle.centre.1) - castle.half;
            for (kind, far, side) in [(CATAPULT, 85.0, 11.0), (CATAPULT, 85.0, -11.0), (TREBUCHET, 125.0, 15.0), (RAM, 70.0, 0.0)] {
                // The first point of the road that is near enough, or the camp itself.
                // Where water keeps the besiegers out, only the ram goes past the shore.
                let shore = |p: &[f32; 3]| kind != RAM && (p[0] - castle.centre.0).hypot(p[2] - castle.centre.1) < t.stand;
                let k = road.iter().position(|p| edge(p) < far || shore(p)).unwrap_or(0);
                let (a, b) = (road[k.saturating_sub(3)], road[(k + 3).min(road.len() - 1)]);
                let yaw = (b[0] - a[0]).atan2(b[2] - a[2]);
                let spot = (0..60).map(|n| {
                    // To the side of the road first, then further back along it.
                    // The ram keeps to the road, and moves aside only where its edge leaves no room.
                    let s = if kind == RAM { [0.0, 0.0, 4.0, -4.0, 8.0, -8.0][n % 6] } else { [side, side * 0.6, side * 1.5, -side * 2.0, 0.0, side * 2.2][n % 6] };
                    let r = road[k.saturating_sub(n / 6 * 3)];
                    [r[0] + yaw.cos() * s, r[2] - yaw.sin() * s]
                }).filter(|q| self.engines.iter().all(|e| (e.pos[0] - q[0]).hypot(e.pos[2] - q[1]) > 7.0)).find(|q| {
                    let h = t.height(q[0], q[1]);
                    h > crate::land::world::WATER &&
                    [[0.0, 0.0], [3.0, 0.0], [-3.0, 0.0], [0.0, 3.0], [0.0, -3.0]].iter().all(|m| !t.is_blocked(q[0] + m[0], q[1] + m[1]) && (t.height(q[0] + m[0], q[1] + m[1]) - h).abs() < 1.5)
                });
                let Some(q) = spot else { continue };
                self.engines.push(Engine::new(kind, team, c as u8, [q[0], t.height(q[0], q[1]), q[1]], yaw));
            }
        }
    }

    /// Hands out the places at the engines, once a second.
    fn man_engines(&mut self) {
        // The last men of an army leave the engines and go themselves.
        let mut men = [0u32; 2];
        self.units.iter().filter(|u| u.alive && soldier(u)).for_each(|u| men[u.team as usize] += 1);
        let last = [0, 1].map(|t| self.game.as_ref().is_some_and(|m| men[t] < 12 && m.pool[t] <= 0 || m.schemes.get(t).is_some_and(|s| s.kind == mind::HUNT)));
        for k in 0..self.engines.len() {
            let e = self.engines[k];
            let mut on = 0;
            let idle = self.idle(&e) || last[e.team as usize];
            for u in self.units.iter_mut().filter(|u| u.alive && u.crew != 0 && u.crew as usize / 4 == k + 1) {
                if idle || e.hp <= 0.0 { u.crew = 0 } else { on |= 1 << (u.crew % 4) }
            }
            if idle || e.hp <= 0.0 {
                continue;
            }
            for n in 0..2 {
                if on & 1 << n != 0 {
                    continue;
                }
                let best = (0..self.units.len()).filter(|i| {
                    let u = &self.units[*i];
                    u.alive && u.team == e.team && u.crew == 0 && matches!(u.kind, 0 | 1) && u.mount == 0 && u.ladder == 0 && u.deck == NONE && u.target == NONE && *i as u32 != self.player.id && dist2(&u.pos, &e.pos) < 150.0 * 150.0
                }).min_by(|a, b| dist2(&self.units[*a].pos, &e.pos).total_cmp(&dist2(&self.units[*b].pos, &e.pos)));
                if let Some(i) = best {
                    self.units[i].crew = (k as u32 + 1) * 4 + n;
                }
            }
        }
    }

    /// Nothing is left for it to do.
    fn idle(&self, e: &Engine) -> bool {
        e.castle != FIELD && self.owners[e.castle as usize] == e.team || e.kind == RAM && self.gate_of(e).is_none()
    }

    /// The gate a ram goes for: the closest of those outside that still hold.
    fn gate_of(&self, e: &Engine) -> Option<usize> {
        let g = &self.terrain.works.gates;
        let near = (0..g.len()).filter(|k| g[*k].castle == e.castle).min_by(|a, b| dist2(&g[*a].pos, &e.pos).total_cmp(&dist2(&g[*b].pos, &e.pos)))?;
        (self.gates[near].hp > 0.0 && self.gates[near].team != e.team).then_some(near)
    }

    /// Where a man of the crew has to go. None: he fights or has no such duty.
    pub(super) fn duty(&self, u: &Unit) -> Option<[f32; 2]> {
        let e = self.engines.get((u.crew as usize / 4).checked_sub(1)?)?;
        if u.target != NONE && dist2(&self.units[u.target as usize].pos, &u.pos) < 49.0 {
            return None;
        }
        let p = e.station(u.crew as usize % 4);
        let (dx, dz) = (p[0] - u.pos[0], p[1] - u.pos[2]);
        let l = dx.hypot(dz);
        Some(if l < 0.4 { [0.0; 2] } else { [dx / l.max(1.5), dz / l.max(1.5)] })
    }

    /// What the bots shoot at: the wall nearest to the gate, and after some breaches the thick of the enemy.
    fn mark(&mut self, e: &Engine) -> Option<[f32; 3]> {
        if e.castle == FIELD {
            return self.mass_mark(e);
        }
        let w = self.terrain.works.clone();
        let make = e.make();
        let mine = |p: &[f32; 3]| dist2(p, &e.pos) < make.range * make.range && dist2(p, &e.pos) > 900.0;
        let broken = w.pieces.iter().enumerate().filter(|(k, p)| p.castle == e.castle && siege::soft(p.id) && self.walls[*k] <= 0.0).count();
        if broken < ENOUGH {
            let k = (0..w.pieces.len()).filter(|k| w.pieces[*k].castle == e.castle && siege::soft(w.pieces[*k].id) && self.walls[*k] > 0.0 && mine(&w.pieces[*k].pos)).min_by(|a, b| dist2(&w.pieces[*a].pos, &e.pos).total_cmp(&dist2(&w.pieces[*b].pos, &e.pos)));
            if let Some(k) = k {
                let p = w.pieces[k].pos;
                return Some([p[0], p[1] + 3.0, p[2]]);
            }
        }
        // Never into his own men.
        for _ in 0..12 {
            let j = (self.rand() * self.units.len() as f32) as usize % self.units.len();
            let o = self.units[j];
            if o.alive && o.team != e.team && mine(&o.pos) {
                let n = self.around(o.pos[0], o.pos[2], make.radius + 5.0);
                if n[e.team as usize] == 0 {
                    return Some(o.pos);
                }
            }
        }
        None
    }

    /// Speed that carries a stone over `d` metres and `up` metres higher at a given steepness.
    fn speed(d: f32, up: f32, steep: f32) -> Option<f32> {
        let k = d * steep.tan() - up;
        (k > 0.1).then(|| (GRAVITY * d * d / (2.0 * steep.cos().powi(2) * k)).sqrt())
    }

    /// Released with a steepness and a speed.
    fn release(&mut self, k: usize, steep: f32, speed: f32, by: u32) {
        let e = &mut self.engines[k];
        let hands = e.hands.max(1) as f32;
        (e.fired, e.shot, e.by) = (0.0, [steep, speed], by);
        e.wait = e.make().reload * if hands >= 2.0 { 1.0 } else { 1.4 } * if e.castle == FIELD { FIELD_SLOW } else { 1.0 };
        let (pos, kind) = (e.pos, e.kind);
        self.tell(What::Engine, pos, kind as f32, 1.0);
    }

    pub(super) fn step_engines(&mut self) {
        if self.engines.is_empty() && self.stones.is_empty() {
            return;
        }
        if self.tick % 30 == 3 {
            self.man_engines();
        }
        let terrain = self.terrain.clone();
        for k in 0..self.engines.len() {
            let mut e = self.engines[k];
            if e.hp <= 0.0 {
                continue;
            }
            let make = e.make();
            let mine = self.player.engine == k as u32 + 1 && self.units.get(self.player.id as usize).is_some_and(|u| u.alive);
            let crew = self.units.iter().filter(|u| u.alive && u.crew as usize / 4 == k + 1 && u.stun <= 0.0 && {
                let p = e.station(u.crew as usize % 4);
                (p[0] - u.pos[0]).hypot(p[1] - u.pos[2]) < 1.6
            }).count();
            e.hands = crew as u8 + 2 * mine as u8;
            let before = e.fired;
            e.fired += DT;
            if e.hands > 0 {
                e.wait -= DT;
            }
            // Enemies beside it take it apart.
            if self.tick % 15 == k as u32 % 15 {
                let mut foes = 0;
                self.fine.each(e.pos[0], e.pos[2], make.body[1] + 1.5, |j| {
                    let o = &self.units[j];
                    foes += (o.alive && o.team != e.team && !DEFS[o.kind as usize].ranged && j as u32 != self.player.id && (o.pos[1] - e.pos[1]).abs() < 3.0 && dist2(&o.pos, &e.pos) < (make.body[1] + 1.2).powi(2)) as u32;
                });
                if foes > 0 {
                    self.engines[k] = e;
                    self.hurt_engine(k, foes as f32 * 7.0);
                    e = self.engines[k];
                    if e.hp <= 0.0 {
                        continue;
                    }
                }
            }
            let input = self.player.input;
            let order = mine && self.player.strike;
            let (sin, cos) = e.yaw.sin_cos();
            if e.kind == RAM {
                // It rolls along the road to the gate.
                let gate = self.gate_of(&e);
                let at = gate.map(|g| terrain.works.gates[g].pos);
                let far = at.map_or(f32::MAX, |g| (g[0] - e.pos[0]).hypot(g[2] - e.pos[2]));
                let mut want = [0.0; 2];
                if mine {
                    want = input.walk;
                } else if let (Some(g), true) = (at, e.hands > 0) {
                    let flow = self.game.as_ref().and_then(|m| m.flags.iter().find(|f| f.pos == terrain.works.castles[e.castle as usize].flag)).map(|f| terrain.follow(&f.flow, &e.pos));
                    want = if far < 14.0 { [(g[0] - e.pos[0]) / far, (g[2] - e.pos[2]) / far] } else { flow.unwrap_or_default() };
                    if far < make.range {
                        want = [0.0; 2];
                        e.yaw = turn(e.yaw, (g[0] - e.pos[0]).atan2(g[2] - e.pos[2]), 0.4 * DT);
                    }
                }
                if want != [0.0; 2] && e.fired > 0.8 {
                    let back = mine && want[0] * sin + want[1] * cos < -0.3;
                    if !back {
                        e.yaw = turn(e.yaw, want[0].atan2(want[1]), 0.5 * DT);
                    }
                    let go = ROLL * if e.hands >= 2 { 1.0 } else { 0.6 } * if back { -0.5 } else { (want[0] * sin + want[1] * cos).max(0.0) };
                    let q = [e.pos[0] + e.yaw.sin() * go * DT, 0.0, e.pos[2] + e.yaw.cos() * go * DT];
                    let nose = [q[0] + e.yaw.sin() * 2.5 * go.signum(), q[2] + e.yaw.cos() * 2.5 * go.signum()];
                    if !terrain.is_blocked(nose[0], nose[1]) && (terrain.height(nose[0], nose[1]) - e.pos[1]).abs() < 2.0 {
                        e.pos = [q[0], terrain.height(q[0], q[2]), q[2]];
                        e.rolled += go * DT;
                    }
                }
                self.engines[k] = e;
                if e.wait <= 0.0 && (order || !mine && e.hands > 0 && far < make.range + 1.0) {
                    self.release(k, 0.0, 0.0, if mine { self.player.id } else { NONE });
                    self.player.strike &= !mine;
                }
                if before < make.delay && e.fired >= make.delay {
                    let head = [e.pos[0] + sin * make.mouth[1], e.pos[1], e.pos[2] + cos * make.mouth[1]];
                    if let Some(g) = gate.filter(|g| (terrain.works.gates[*g].pos[0] - head[0]).hypot(terrain.works.gates[*g].pos[2] - head[2]) < 4.0) {
                        self.hurt_gate(g, (make.damage * super::dials::dial(super::dials::ENGINE_HARM)) * 2.0);
                    } else if let Some(w) = self.wall_near(e.team, &head, 4.0) {
                        self.hurt_wall(w, (make.damage * super::dials::dial(super::dials::ENGINE_HARM)) * 2.0);
                    }
                    self.means = deeds::ENGINE;
                    self.burst(head, make.radius, 60.0, e.team, e.by, None);
                    self.means = deeds::BLOW;
                }
                continue;
            }
            // Throwing engines.
            if mine {
                e.yaw = turn(e.yaw, input.yaw, if e.kind == TREBUCHET { 0.35 } else { 0.7 } * DT);
                self.engines[k] = e;
                if order && e.wait <= 0.0 {
                    // Looking up throws steeper, holding the button longer throws further.
                    let steep = (LOW + input.pitch.max(0.0)).min(HIGH);
                    let most = (make.range * GRAVITY).sqrt();
                    self.release(k, steep, most * (0.3 + 0.7 * self.player.power), self.player.id);
                }
                self.player.strike = false;
            } else {
                if e.castle == FIELD {
                    self.roll_up(&mut e);
                }
                if e.hands > 0 && e.wait < 3.5 && e.fired > 2.0 {
                    if e.aim == [0.0; 3] || (self.tick + k as u32) % 90 == 0 {
                        e.aim = self.mark(&e).unwrap_or([0.0; 3]);
                    }
                    if e.aim != [0.0; 3] {
                        let (dx, dz) = (e.aim[0] - e.pos[0], e.aim[2] - e.pos[2]);
                        e.yaw = turn(e.yaw, dx.atan2(dz), 0.35 * DT);
                        let d = dx.hypot(dz) - make.mouth[1];
                        if e.wait <= 0.0 && angle_delta(e.yaw, dx.atan2(dz)).abs() < 0.02 {
                            if let Some(v) = Self::speed(d, e.aim[1] - e.pos[1] - make.mouth[0], 0.85) {
                                let off = 1.0 + (self.rand() - 0.5) * 0.05;
                                e.aim = [0.0; 3];
                                self.engines[k] = e;
                                self.release(k, 0.85, v * off, NONE);
                                continue;
                            }
                        }
                    }
                }
                self.engines[k] = e;
            }
            if before < make.delay && e.fired >= make.delay {
                let [steep, v] = e.shot;
                let pos = [e.pos[0] + sin * make.mouth[1], e.pos[1] + make.mouth[0], e.pos[2] + cos * make.mouth[1]];
                self.stones.push(Stone { pos, prev: pos, vel: [sin * steep.cos() * v, steep.sin() * v, cos * steep.cos() * v], kind: e.kind, team: e.team, by: e.by });
            }
        }
        self.step_stones(&terrain);
        // Nobody walks through an engine.
        for e in self.engines.iter().filter(|e| e.hp > 0.0) {
            let b = e.make().body;
            let (sin, cos) = e.yaw.sin_cos();
            for u in self.units.iter_mut().filter(|u| u.alive && u.kind != BEAST && u.deck == NONE && u.mount == 0 && (u.pos[0] - e.pos[0]).abs() < 6.0 && (u.pos[2] - e.pos[2]).abs() < 6.0) {
                let (dx, dz) = (u.pos[0] - e.pos[0], u.pos[2] - e.pos[2]);
                let (x, z) = (dx * cos - dz * sin, dx * sin + dz * cos);
                let (rx, rz) = (b[0] + 0.35 - x.abs(), b[1] + 0.35 - z.abs());
                if rx > 0.0 && rz > 0.0 && (u.pos[1] - e.pos[1]).abs() < 3.0 {
                    let (mx, mz) = if rx < rz { (rx.min(0.12) * x.signum(), 0.0) } else { (0.0, rz.min(0.12) * z.signum()) };
                    let q = [u.pos[0] + mx * cos + mz * sin, u.pos[2] - mx * sin + mz * cos];
                    if !terrain.is_blocked(q[0], q[1]) {
                        (u.pos[0], u.pos[2]) = (q[0], q[1]);
                    }
                }
            }
        }
    }

    fn step_stones(&mut self, terrain: &Terrain) {
        let mut stones = std::mem::take(&mut self.stones);
        stones.retain_mut(|s| {
            s.prev = s.pos;
            s.vel[1] -= GRAVITY * DT;
            for _ in 0..4 {
                let old = s.pos;
                for a in 0..3 {
                    s.pos[a] += s.vel[a] * DT / 4.0;
                }
                if s.pos[1] < -50.0 {
                    return false;
                }
                let wall = self.solid.crossing(old, s.pos);
                if let Some(k) = wall {
                    s.pos = [0, 1, 2].map(|i| old[i] + (s.pos[i] - old[i]) * k);
                }
                let ground = if self.solid.is_empty() { terrain.cover(s.pos[0], s.pos[2]) } else { terrain.height(s.pos[0], s.pos[2]) };
                if wall.is_some() || s.pos[1] <= ground {
                    let m = &MAKES[s.kind as usize];
                    s.pos[1] = s.pos[1].max(terrain.height(s.pos[0], s.pos[2]));
                    self.tell(What::Crash, s.pos, m.radius, s.team as f32);
                    let low = [s.pos[0], terrain.floor(s.pos[0], s.pos[2], s.pos[1] + 0.5), s.pos[2]];
                    self.means = deeds::ENGINE;
                    self.burst(if s.pos[1] - low[1] > 3.0 { s.pos } else { low }, m.radius, m.damage * super::dials::dial(super::dials::ENGINE_HARM), s.team, s.by, None);
                    self.means = deeds::BLOW;
                    // Stone against stone: the wall feels all of it.
                    self.blast_walls(s.team, &s.pos, m.radius, (m.damage * super::dials::dial(super::dials::ENGINE_HARM)) * (1.0 - dial(dials::WALL_HARM)));
                    // Engines are made for this: once more against the wall and the gates, not the houses.
                    if let Some(w) = self.wall_near(s.team, &s.pos, m.radius * 0.5 + 2.0) {
                        self.hurt_wall(w, m.damage * super::dials::dial(super::dials::ENGINE_HARM));
                    }
                    for g in 0..self.gates.len() {
                        if self.gates[g].team != s.team && self.gates[g].hp > 0.0 && dist2(&s.pos, &self.terrain.works.gates[g].pos) < (m.radius + 2.0).powi(2) {
                            self.hurt_gate(g, m.damage * super::dials::dial(super::dials::ENGINE_HARM));
                        }
                    }
                    self.hurt_engines(s.pos, m.radius, m.damage * super::dials::dial(super::dials::ENGINE_HARM), s.team);
                    return false;
                }
            }
            true
        });
        self.stones.extend(stones);
    }

    /// Blasts and swinging heads harm the engines of the other side.
    pub(super) fn hurt_engines(&mut self, at: [f32; 3], radius: f32, damage: f32, team: u8) {
        for k in 0..self.engines.len() {
            let e = &self.engines[k];
            if e.team != team && dist2(&e.pos, &at) < (radius + e.make().body[0]).powi(2) {
                self.hurt_engine(k, damage);
            }
        }
    }

    pub(super) fn hurt_engine(&mut self, k: usize, damage: f32) {
        let e = &mut self.engines[k];
        if e.hp <= 0.0 {
            return;
        }
        e.hp -= damage;
        let (pos, kind, gone) = (e.pos, e.kind, e.hp <= 0.0);
        if gone {
            self.tell(What::Engine, pos, kind as f32, 0.0);
            if self.player.engine == k as u32 + 1 {
                self.player.engine = 0;
            }
            self.units.iter_mut().filter(|u| u.crew as usize / 4 == k + 1).for_each(|u| u.crew = 0);
        }
    }

    /// The enemy's engine a man can strike from where he stands.
    pub(super) fn engine_foe(&self, u: &Unit, reach: f32) -> Option<usize> {
        self.engines.iter().position(|e| e.team != u.team && e.hp > 0.0 && {
            let (dx, dz) = (u.pos[0] - e.pos[0], u.pos[2] - e.pos[2]);
            let (sin, cos) = e.yaw.sin_cos();
            let b = e.make().body;
            ((dx * cos - dz * sin).abs() - b[0]).max((dx * sin + dz * cos).abs() - b[1]) < reach
        })
    }

    /// An own engine the player can take over.
    pub(super) fn engine_near(&self, u: &Unit) -> Option<usize> {
        self.engines.iter().position(|e| e.team == u.team && e.hp > 0.0 && dist2(&e.pos, &u.pos) < (e.make().body[1] + 1.8).powi(2) && (e.pos[1] - u.pos[1]).abs() < 3.0)
    }

    /// Keeps the player at his engine. False if he has none.
    pub(super) fn at_engine(&self, u: &mut Unit) -> bool {
        let Some(e) = self.engines.get((self.player.engine as usize).wrapping_sub(1)).filter(|e| e.hp > 0.0) else { return false };
        let p = e.stand();
        for (a, k) in [(0, 0), (2, 1)] {
            let d = (p[k] - u.pos[a]).clamp(-5.0 * DT, 5.0 * DT);
            u.pos[a] += d;
            u.vel[k] = if e.kind == RAM { d / DT } else { 0.0 };
        }
        u.pos[1] = self.terrain.height(u.pos[0], u.pos[2]);
        true
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::land::world::Map;

    fn siege(race: u32) -> Sim {
        let m = Map::of("L03", 7, [0, race]);
        let mut s = Sim::new(m.terrain, m.bases);
        s.hold(&m.owners);
        s.mode = 5;
        s.start(&m.flags, [150, 150], &[0.4, 0.3, 0.3], [750, 470], 500.0);
        s
    }

    #[test]
    fn engines_break_a_castle() {
        std::thread::scope(|scope| for race in 0..3 {
            scope.spawn(move || {
                let mut s = siege(race);
                assert_eq!(s.engines.len(), 4, "race {race}");
                assert!(s.engines.iter().any(|e| e.kind == RAM));
                let (mut shots, mut hits, mut wall, mut gate) = (0, 0, None, None);
                while s.tick < 30 * 420 && s.game.as_ref().unwrap().winner < 0 {
                    s.step();
                    shots += s.events.iter().filter(|e| matches!(e.what, What::Engine) && e.b > 0.0).count();
                    hits += s.events.iter().filter(|e| matches!(e.what, What::Crash)).count();
                    s.events.clear();
                    if wall.is_none() && s.walls.iter().any(|w| *w <= 0.0) { wall = Some(s.tick / 30); }
                    if gate.is_none() && s.gates.iter().any(|g| g.hp <= 0.0) { gate = Some(s.tick / 30); }
                }
                println!("race {race}: {shots} shots, {hits} stones, first breach {wall:?} s, gate {gate:?} s, broken {}, engines {:?}, winner {}, kills {:?}", s.walls.iter().filter(|w| **w <= 0.0).count(), s.engines.iter().map(|e| (e.kind, e.hp as i32, e.rolled as i32)).collect::<Vec<_>>(), s.game.as_ref().unwrap().winner, s.kills);
                assert!(shots > 5 && wall.is_some(), "race {race}");
            });
        });
    }

    #[test]
    fn the_player_throws_a_stone() {
        let mut s = siege(1);
        assert!(s.enter(0, 0));
        let k = s.engines.iter().position(|e| e.kind == CATAPULT).unwrap();
        s.units[s.player.id as usize].pos = s.engines[k].pos;
        s.player.engine = k as u32 + 1;
        let yaw = s.engines[k].yaw;
        s.engines[k].wait = 0.0;
        s.player.input = Input { yaw, attack: 1.0, ..Default::default() };
        let mut far = 0.0;
        for _ in 0..500 {
            s.step();
            for e in s.events.drain(..).filter(|e| matches!(e.what, What::Crash)) {
                far = dist2(&e.pos, &s.engines[k].pos).sqrt();
            }
            if far > 0.0 { break; }
        }
        assert!(far > 50.0, "{far}");
    }
}

#[cfg(test)]
#[test]
#[ignore]
fn where_time_goes() { // `-- where_time_goes --ignored --nocapture`: the parts of a step, in a siege and in the open
    for (id, mode, race) in [("L03", 5, 0), ("L01", 1, 0)] {
        let m = crate::land::world::Map::of(id, 7, [0, race]);
        let mut s = Sim::new(m.terrain, m.bases);
        s.hold(&m.owners);
        (s.mode, s.level) = (mode, 1);
        s.start(&m.flags, [150, 150], &[0.28, 0.18, 0.16, 0.08, 0.10, 0.05, 0.03, 0.07, 0.025, 0.02, 0.005], [470, 470], 500.0);
        s.probe.on = true;
        let mut steps = vec![];
        for _ in 0..6000 {
            let t = std::time::Instant::now();
            s.step();
            s.events.clear();
            steps.push(t.elapsed().as_secs_f32() * 1000.0);
        }
        let sum: f32 = steps.iter().sum();
        steps.sort_by(f32::total_cmp);
        println!("{id}: {:.2} ms a step, middle {:.2}, one of 100 {:.2}, units {}", sum / 6000.0, steps[3000], steps[5940], s.units.len());
        for (k, p) in probe::PARTS.iter().enumerate() { println!("   {p}: {:.3} ms", s.probe.spent[k] * 1000.0 / 6000.0); }
    }
}
