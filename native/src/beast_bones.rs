//! The bones of one beast near the camera: feet that stand and step, a back that follows them, head, trunk and tail that swing.
//! game/battle/view/beast_view.gd makes one of these for every beast it shows. Turns are given in the space of the beast.
use std::f32::consts::{PI, TAU};

use godot::classes::{MeshInstance3D, Node3D, RenderingServer, Skeleton3D};
use godot::prelude::*;

use super::BattleSim;

const ATTACK: i32 = 2;
const HIT: i32 = 6;
const DOWN: i32 = 11;
const DEATH: i32 = 12;
/// Seconds until a sweep lands, and in all.
const BLOW: f32 = 1.08;
const SWEEP: f32 = 2.4;
/// Moves without a clip, see sim/tread.rs: the stomp and the rush at a wall.
const STOMP: i32 = -1;
const SLAM: f32 = 1.2;
const RAM: i32 = -2;

#[derive(Default)]
struct Leg {
    hip: usize,
    knee: usize,
    ankle: Option<usize>,
    /// Bones at rest: hip to knee, knee to ankle or tip; the sole; from the sole to the ankle; where the knee points.
    up: Vector3,
    low: Vector3,
    foot: Vector3,
    sole: Vector3,
    bend: Vector3,
    phase: f32,
    /// Where the sole stands and where the step began; the step from 0 to 1 while it is in the air.
    at: Vector3,
    from: Vector3,
    step: Option<f32>,
    lifted: f32,
}

#[derive(Default, Clone, Copy)]
struct Bone {
    parent: Option<usize>,
    /// From the parent, and in the beast.
    rest: Vector3,
    home: Vector3,
    turn: Quaternion,
    place: Vector3,
    done: bool,
}

/// The way of a blow.
struct Deed {
    state: i32,
    t: f32,
    hit: bool,
    dead: bool,
    /// 0 to 1 while it falls.
    death: f32,
}

#[derive(GodotClass)]
#[class(base = RefCounted, init)]
struct BeastBones {
    root: Option<Gd<Node3D>>,
    skins: Vec<Rid>,
    bones: Vec<Bone>,
    legs: Vec<Leg>,
    trunk: Vec<usize>,
    ears: Vec<usize>,
    fangs: Vec<usize>,
    head: Option<usize>,
    jaw: Option<usize>,
    abdomen: Option<usize>,
    tail: Option<usize>,
    body: usize,
    /// How much larger than its model it is drawn.
    #[var]
    size: f32,
    height: f32,
    stride: f32,
    duty: f32,
    seconds: f32,
    lift: f32,
    spider: bool,
    awake: bool,
    pos: Vector3,
    yaw: f32,
    look: f32,
    spin: f32,
    cycle: f32,
    t: f32,
    lean: Vector2,
    sink: f32,
    swing: Vector2,
    speed: f32,
}

fn smooth(a: f32, b: f32, x: f32) -> f32 {
    let k = ((x - a) / (b - a)).clamp(0.0, 1.0);
    k * k * (3.0 - 2.0 * k)
}

fn lerp(a: f32, b: f32, k: f32) -> f32 {
    a + (b - a) * k
}

fn between(a: f32, b: f32) -> f32 {
    let d = (b - a).rem_euclid(TAU);
    if d > PI { d - TAU } else { d }
}

fn spin(axis: Vector3, a: f32) -> Quaternion {
    Quaternion::from_axis_angle(axis, a)
}

fn frame(way: Vector3, bend: Vector3) -> Basis {
    let y = way.normalized();
    let x = y.cross(bend).normalized();
    Basis::from_cols(x, y, x.cross(y))
}

/// Weight of drawing back (x) and of the blow (y) in the course of a sweep.
fn blow(t: f32) -> Vector2 {
    Vector2::new(smooth(0.0, 0.7, t) * (1.0 - smooth(0.78, BLOW, t)), smooth(0.80, BLOW + 0.04, t) * (1.0 - smooth(1.35, 2.3, t)))
}

/// The front reared for a stomp: 0 to 1, up slowly, down at once.
fn reared(t: f32) -> f32 {
    smooth(0.0, 0.9, t) * (1.0 - smooth(1.04, 1.2, t))
}

/// The head lowered for the rush: while it runs at the wall.
fn lowered(t: f32) -> f32 {
    smooth(2.3, 3.0, t) * (1.0 - smooth(4.0, 4.6, t))
}

fn wave(k: f32) -> f32 {
    k.min(PI).sin()
}

fn point(d: &VarDictionary, key: &str) -> Vector3 {
    let a: VarArray = d.at(key).to();
    let n = |i| a.at(i).to::<f32>();
    Vector3::new(n(0), n(1), n(2))
}

#[godot_api]
impl BeastBones {
    /// rig: the description of the bones from meta.json. chance: 0 to 1, so that no two beasts move alike.
    #[func]
    fn setup(&mut self, root: Gd<Node3D>, bones: Gd<Skeleton3D>, meshes: Array<Gd<MeshInstance3D>>, rig: VarDictionary, chance: f32) {
        let find = |n: &str| Some(bones.find_bone(n)).filter(|i| *i >= 0).map(|i| i as usize);
        let one = |key: &str| find(&rig.at(key).to::<GString>().to_string());
        let many = |key: &str| -> Vec<usize> { rig.at(key).to::<VarArray>().iter_shared().filter_map(|n| find(&n.to::<GString>().to_string())).collect() };
        self.bones = (0..bones.get_bone_count()).map(|i| Bone { parent: usize::try_from(bones.get_bone_parent(i)).ok(), rest: bones.get_bone_rest(i).origin, home: bones.get_bone_global_rest(i).origin, ..Default::default() }).collect();
        (self.head, self.jaw, self.abdomen, self.tail) = (one("head"), one("jaw"), one("abdomen"), one("tail"));
        (self.trunk, self.ears, self.fangs) = (many("trunk"), many("ears"), many("fangs"));
        self.body = one("body").unwrap_or(0);
        self.height = self.bones[self.body].home.y;
        let gait: VarDictionary = rig.at("gait").to();
        let n = |k: &str| gait.at(k).to::<f32>();
        (self.stride, self.duty, self.seconds, self.lift) = (n("stride"), n("duty"), n("seconds"), n("lift"));
        let home = |i: usize| self.bones[i].home;
        self.legs = rig.at("legs").to::<VarArray>().iter_shared().filter_map(|l| {
            let l: VarDictionary = l.to();
            let b: Vec<usize> = l.at("bones").to::<VarArray>().iter_shared().filter_map(|n| find(&n.to::<GString>().to_string())).collect();
            let (hip, knee, ankle, foot) = (*b.first()?, *b.get(1)?, b.get(2).copied(), point(&l, "foot"));
            let end = ankle.map_or(foot, home);
            Some(Leg { hip, knee, ankle, up: home(knee) - home(hip), low: end - home(knee), foot, sole: end - foot, bend: point(&l, "bend").normalized(), phase: l.at("phase").to(), ..Default::default() })
        }).collect();
        self.spider = self.legs.len() > 4;
        // The spider takes long, low, unhurried steps: half as many over the same ground, so that one can shoot from its back.
        if self.spider {
            (self.stride, self.lift) = (self.stride * 1.9, self.lift * 0.65);
        }
        (self.cycle, self.t) = (chance, chance * 50.0);
        self.skins = meshes.iter_shared().filter_map(|m| m.get_skin_reference()).map(|s| s.get_skeleton()).collect();
        self.root = Some(root);
    }

    /// Where a point of the model, given as it lies at rest, is now that it rides on this bone. For the lamps.
    #[func]
    fn carried(&mut self, bone: i32, p: Vector3) -> Vector3 {
        let Some(i) = usize::try_from(bone).ok().filter(|i| *i < self.bones.len()) else {
            return p;
        };
        let (q, place) = self.now(i);
        place + q * (p - self.bones[i].home)
    }

    /// Moves the beast to its place at this moment and bends all its bones.
    #[func]
    fn live(&mut self, sim: Gd<BattleSim>, at: Vector3, yaw: f32, state: i32, t: f32, vel: Vector3, dt: f32) {
        let sim = sim.bind();
        let size = if self.size > 0.0 { self.size } else { 1.0 };
        // The bones reckon in metres of the model, which is drawn larger: the field seems smaller to them.
        let ground = |p: Vector3| Vector3::new(p.x, sim.height(p.x * size, p.z * size) / size, p.z);
        let (at, vel) = (at / size, vel / size);
        self.t += dt;
        let dead = state >= DEATH;
        let deed = Deed { state, t, dead, hit: (ATTACK..HIT).contains(&state) && t < SWEEP, death: if dead { (t / 1.7).clamp(0.0, 1.0) } else { 0.0 } };
        if !self.awake || self.pos.distance_to(at) > 12.0 {
            (self.awake, self.yaw, self.look) = (true, yaw, yaw);
            let turn = spin(Vector3::UP, yaw);
            for l in &mut self.legs {
                (l.at, l.step) = (ground(at + turn * l.foot), None);
            }
        }
        let was = self.yaw;
        let soft = |k: f32| 1.0 - (-k * dt).exp();
        self.yaw += between(self.yaw, yaw) * soft(14.0);
        self.look += between(self.look, self.yaw) * soft(2.2);
        self.spin = lerp(self.spin, between(was, self.yaw) / dt.max(0.001), soft(5.0));
        self.pos = at;
        self.speed = lerp(self.speed, if dead { 0.0 } else { vel.length() }, soft(5.0));
        let turn = spin(Vector3::UP, self.yaw);
        if !dead {
            self.walk(dt, vel, turn, &ground);
        }
        for b in &mut self.bones {
            b.done = false;
        }
        self.back(dt, &deed);
        for i in 0..self.legs.len() {
            self.bend(i, turn, &deed);
        }
        self.ends(dt, &deed);
        self.show(turn);
    }
}

impl BeastBones {
    fn show(&mut self, turn: Quaternion) {
        let mut server = RenderingServer::singleton();
        for i in 0..self.bones.len() {
            let (q, p) = self.now(i);
            let b = Basis::from_quaternion(q);
            let t = Transform3D::new(b, p - b * self.bones[i].home);
            for s in &self.skins {
                server.skeleton_bone_set_transform(*s, i as i32, t);
            }
        }
        if let Some(root) = &mut self.root {
            let size = if self.size > 0.0 { self.size } else { 1.0 };
            root.set_transform(Transform3D::new(Basis::from_quaternion(turn).scaled(Vector3::ONE * size), self.pos * size));
        }
    }

    /// Turn and place of a bone; one that nobody moved follows its parent.
    fn now(&mut self, i: usize) -> (Quaternion, Vector3) {
        let b = self.bones[i];
        if !b.done {
            let (q, p) = b.parent.map_or((Quaternion::default(), Vector3::ZERO), |k| self.now(k));
            self.bones[i] = Bone { turn: q, place: p + q * b.rest, done: true, ..b };
        }
        (self.bones[i].turn, self.bones[i].place)
    }

    fn put(&mut self, i: usize, turn: Quaternion, shift: Vector3) {
        let (q, p) = self.bones[i].parent.map_or((Quaternion::default(), Vector3::ZERO), |k| self.now(k));
        let b = &mut self.bones[i];
        (b.turn, b.place, b.done) = (turn, p + q * (b.rest + shift), true);
    }

    /// Which feet stand and which step. The cycle runs with the way covered, on foot or by turning.
    fn walk(&mut self, dt: f32, vel: Vector3, turn: Quaternion, ground: &dyn Fn(Vector3) -> Vector3) {
        let (duty, stride, pos) = (self.duty, self.stride, self.pos);
        let pace = self.speed.max(self.spin.abs() * 5.0);
        let long = stride * (pace / (stride / (duty * self.seconds))).clamp(0.55, 1.5).sqrt();
        // How far the worst foot is from its place.
        let late = self.legs.iter().filter(|l| l.step.is_none()).map(|l| (ground(pos + turn * l.foot) - l.at).length()).fold(0.0, f32::max);
        let rate = if pace >= 0.25 { pace * duty / long } else if late > 0.5 { 0.55 } else { 0.0 }; // shifts its feet back under itself
        self.cycle = (self.cycle + rate * dt).fract();
        let (go, whirl, high) = (vel.limit_length(Some(self.speed)), self.spin, self.lift);
        for l in &mut self.legs {
            let p = (self.cycle + l.phase).rem_euclid(1.0);
            let home = pos + turn * l.foot;
            if l.step.is_none() {
                let off = Vector2::new(home.x - l.at.x, home.z - l.at.z).length();
                if p > duty && rate > 0.0 && (off > 0.35 || pace > 0.6) || off > stride * 1.25 {
                    (l.step, l.from) = (Some(0.0), l.at);
                }
            }
            l.lifted = 0.0;
            if let Some(s) = l.step {
                let s = s + dt * (rate / (1.0 - duty)).max(if self.spider { 0.55 } else { 1.1 });
                let to = ground(home + go * (duty * 0.5 / rate.max(if self.spider { 0.15 } else { 0.3 })) + Vector3::UP.cross(home - pos) * whirl * 0.4);
                l.at = l.from.lerp(to, smooth(0.0, 1.0, s));
                l.lifted = (PI * s.min(1.0)).sin() * high;
                l.step = (s < 1.0).then_some(s);
            }
        }
    }

    /// Height and tilt of the body, from its feet and what it does. The men on its back stand still, so it moves little.
    fn back(&mut self, dt: f32, d: &Deed) {
        let half = self.legs.len() as f32 / 2.0;
        let (mut front, mut side, mut mean) = (0.0, 0.0, 0.0);
        for l in &self.legs {
            let y = l.at.y - self.pos.y;
            mean += y / self.legs.len() as f32;
            front += if l.foot.z > 0.0 { y } else { -y };
            side += if l.foot.x > 0.0 { y } else { -y };
        }
        let want = if d.dead { Vector2::ZERO } else { Vector2::new((-front / half * 0.10).clamp(-0.07, 0.07), (side / half * 0.10).clamp(-0.06, 0.06)) };
        let soft = 1.0 - (-3.0 * dt).exp();
        self.lean = self.lean.lerp(want, soft);
        self.sink = lerp(self.sink, mean.clamp(-0.35, 0.25), soft);
        let (go, beat) = ((self.speed / 2.0).clamp(0.0, 1.0), self.cycle * TAU);
        let calm = if self.spider { 0.35 } else { 1.0 };
        let mut pitch = self.lean.x + 0.012 * calm * (beat * 2.0).sin() * go;
        let mut roll = self.lean.y + if self.spider { 0.004 } else { 0.022 } * beat.sin() * go;
        let mut turn = 0.02 * calm * beat.sin() * go;
        let mut down = self.sink - 0.10 - 0.06 * calm * (beat * 2.0).sin().abs() * go + 0.04 * calm * (self.t * 1.1).sin();
        let mut ahead = 0.0;
        if d.hit {
            // Draws back, then throws its weight forward.
            let a = blow(d.t);
            ahead = a.y * 0.7 - a.x * 0.45;
            down -= 0.15 * a.x + 0.1 * a.y;
            match d.state - ATTACK {
                0 => turn += 0.10 * a.y - 0.09 * a.x,
                1 => turn -= 0.10 * a.y - 0.09 * a.x,
                _ => pitch += -0.05 * a.x + 0.06 * a.y,
            }
        } else if (HIT..DOWN).contains(&d.state) {
            pitch -= 0.07 * wave(d.t * 7.0);
            down -= 0.2 * wave(d.t * 5.0);
        } else if d.state == DOWN {
            let k = ((d.t / 2.2).clamp(0.0, 1.0) * PI).sin();
            down -= 1.3 * k;
            pitch += 0.09 * k;
            roll += 0.10 * k;
        }
        if d.state == STOMP {
            let k = reared(d.t);
            pitch -= 0.30 * k;
            down += 1.1 * k - 0.35 * wave((d.t - SLAM).max(0.0) * 6.0);
        } else if d.state == RAM {
            let k = lowered(d.t);
            pitch += 0.09 * k;
            down -= 0.3 * k + 0.4 * wave((d.t - 4.0).max(0.0) * 4.0);
            ahead += 0.5 * k;
        }
        if d.dead {
            let fall = d.death * d.death * (1.0 + 0.06 * (d.death * 9.0).sin() * (1.0 - d.death));
            let side = if d.state % 2 != 0 { 1.0 } else { -1.0 };
            if self.spider {
                down = lerp(down, -self.height + 1.9, fall);
                pitch += 0.10 * fall;
                roll += 0.16 * side * fall;
            } else {
                down = lerp(down, -self.height + 2.7, fall);
                roll += side * 1.42 * fall;
                pitch += 0.12 * (d.death * PI).sin();
            }
        }
        let q = spin(Vector3::BACK, roll) * spin(Vector3::RIGHT, pitch) * spin(Vector3::UP, turn);
        self.put(self.body, q, Vector3::new(0.0, down, ahead));
    }

    /// Bends hip and knee so that the sole gets where it belongs.
    fn bend(&mut self, i: usize, facing: Quaternion, d: &Deed) {
        let (turn, place) = self.now(self.body);
        let (l, home) = (&self.legs[i], self.bones[self.body].home);
        let hip = place + turn * self.bones[l.hip].rest;
        let mut p = facing.inverse() * (l.at + Vector3::new(0.0, l.lifted, 0.0) - self.pos);
        let (mut bend, mut toe) = (l.bend, 0.45 * l.lifted / self.lift);
        if d.hit {
            let (a, kind, mine) = (blow(d.t), d.state - ATTACK, l.foot.x.signum());
            if self.spider && l.foot.z > 6.0 {
                p += Vector3::new(-mine * 1.2 * a.y, 5.5 * a.x + 0.4 * a.y, 1.0 * a.x + 3.6 * a.y); // stabs with its first pair
            } else if !self.spider && l.foot.z > 0.0 {
                if kind == 3 && mine > 0.0 {
                    p += Vector3::new(0.0, 2.6 * a.x, 1.0 * a.x + 0.8 * a.y); // stamps
                    toe -= 0.5 * a.x;
                } else if self.trunk.is_empty() && kind < 2 && mine == (if kind == 0 { 1.0 } else { -1.0 }) {
                    // The bear strikes with a paw.
                    p += Vector3::new(mine * 1.4 * a.x - mine * 2.8 * a.y, 2.9 * a.x + 2.2 * a.y * (1.0 - smooth(1.2, 1.7, d.t)), 0.8 * a.x + 2.0 * a.y);
                    toe -= 0.8 * a.x.max(a.y);
                }
            }
        }
        if d.state == STOMP && l.foot.z > 0.0 && (!self.spider || l.foot.z > 6.0) {
            let k = reared(d.t);
            p += Vector3::new(0.0, 3.6 * k, 0.9 * k);
            toe -= 0.6 * k;
        }
        if d.dead {
            let k = smooth(0.1, 0.95, d.death);
            if self.spider {
                p = p.lerp(place + Vector3::new(l.foot.x * 0.30, 2.2, 1.4 + (l.foot.z - 1.4) * 0.34), k); // curls up its legs over itself
            } else {
                p = p.lerp(place + turn * (Vector3::new(l.foot.x, 0.0, l.foot.z * 1.15) - home + Vector3::new(0.0, 0.7 + 0.3 * l.phase, 0.0)), k);
                p.y = p.y.max(0.25);
                bend = l.bend.lerp(turn * l.bend, k);
            }
        }
        let to = p + if l.ankle.is_some() { l.sole } else { Vector3::ZERO };
        let (a1, a2) = (l.up.length(), l.low.length());
        let way = to - hip;
        let far = way.length().clamp((a1 - a2).abs() + 0.05, (a1 + a2) * 0.9985);
        let way = way.normalized();
        let x = (a1 * a1 - a2 * a2 + far * far) / (2.0 * far);
        let h = (a1 * a1 - x * x).max(0.0).sqrt();
        let up = way * x + (bend - way * bend.dot(way)).normalized() * h;
        let low = way * far - up;
        let aim = |v: Vector3, rest: Vector3| (frame(v, bend) * frame(rest, l.bend).transposed()).get_quaternion();
        let (hip, knee, ankle, a, b) = (l.hip, l.knee, l.ankle, aim(up, l.up), aim(low, l.low));
        self.put(hip, a, Vector3::ZERO);
        self.put(knee, b, Vector3::ZERO);
        if let Some(k) = ankle {
            self.put(k, if d.dead { turn } else { spin(Vector3::RIGHT, toe) }, Vector3::ZERO);
        }
    }

    /// Head, trunk, ears, tail, jaw, fangs and abdomen.
    fn ends(&mut self, dt: f32, d: &Deed) {
        let (base, _) = self.now(self.body);
        let (go, beat, calm, t) = ((self.speed / 2.0).clamp(0.0, 1.0), self.cycle * TAU, if d.dead { 0.0 } else { 1.0 }, self.t);
        let a = if d.hit { blow(d.t) } else { Vector2::ZERO };
        let lag = (between(self.yaw, self.look) * -0.8).clamp(-0.5, 0.5);
        let mut yaw = lag + (0.10 * (t * 0.37).sin() + 0.05 * (t * 0.83).sin()) * calm;
        let mut pitch = (0.05 * (beat * 2.0 + 0.8).sin() * go + 0.03 * (t * 0.9).sin()) * calm;
        let mut gape = 0.04 + 0.04 * (t * 1.3).sin();
        if d.hit {
            match d.state - ATTACK {
                0 => (yaw, pitch) = (yaw - 0.65 * a.x + 0.85 * a.y, pitch + 0.35 * a.x + 0.55 * a.y),
                1 => (yaw, pitch) = (yaw + 0.65 * a.x - 0.85 * a.y, pitch + 0.35 * a.x + 0.55 * a.y),
                2 => pitch += 0.75 * a.x - 0.60 * a.y,
                _ => pitch += -0.45 * a.x + 0.45 * a.y,
            }
            gape += 0.55 * a.x.max(a.y);
        } else if (HIT..DEATH).contains(&d.state) {
            pitch -= 0.35 * wave(d.t * 4.0);
            gape += 0.4 * wave(d.t * 4.0);
        }
        if d.state == STOMP {
            pitch -= 0.3 * reared(d.t);
            gape += 0.5 * reared(d.t);
        } else if d.state == RAM {
            pitch += 0.55 * lowered(d.t);
        }
        if d.dead {
            pitch += 0.25 * smooth(0.5, 1.6, d.t);
            gape = 0.25;
        }
        // The free ends swing after the head: a damped pendulum.
        let pull = Vector2::new(-yaw * 1.6 - self.spin * 0.9, pitch * -0.8 - 0.06 * self.speed);
        self.swing = self.swing.lerp(pull, 1.0 - (-2.6 * dt).exp());
        if let Some(head) = self.head {
            let q = base * spin(Vector3::UP, yaw) * spin(Vector3::RIGHT, pitch);
            self.put(head, q, Vector3::ZERO);
            let mut last = q;
            for i in 0..self.trunk.len() {
                let (k, n) = ((i + 1) as f32 / self.trunk.len() as f32, i as f32);
                let mut bow = self.swing.x * 0.28 + 0.10 * k * (t * 1.15 - n * 0.75).sin() * calm;
                let mut curl = self.swing.y * 0.15 + (0.06 * k * (t * 0.8 - n * 0.6).sin() + 0.05 * go * (beat * 2.0 - n * 0.8).sin()) * calm;
                if d.hit {
                    let side = [1.0, -1.0, 0.0, 0.0][(d.state - ATTACK) as usize];
                    bow += side * (-0.25 * a.x + 0.30 * a.y);
                    curl -= 0.42 * (a.x * 0.8).max(a.y); // stretched out ahead for the blow
                }
                if d.dead {
                    curl = -0.12;
                }
                last = last * spin(Vector3::BACK, bow) * spin(Vector3::RIGHT, curl);
                self.put(self.trunk[i], last, Vector3::ZERO);
            }
            for i in 0..self.ears.len() {
                let s = if i == 0 { 1.0 } else { -1.0 };
                let flap = (0.16 + 0.16 * (t * 1.7 + i as f32 * 0.5).sin() + 0.08 * go * (beat * 2.0).sin()) * calm + 0.5 * a.x;
                self.put(self.ears[i], q * spin(Vector3::UP, -s * flap), Vector3::ZERO);
            }
            if let Some(jaw) = self.jaw {
                self.put(jaw, q * spin(Vector3::RIGHT, gape), Vector3::ZERO);
            }
        }
        for i in 0..self.fangs.len() {
            let s = if i == 0 { 1.0 } else { -1.0 };
            self.put(self.fangs[i], base * spin(Vector3::UP, s * (0.12 * (t * 3.1).sin() + gape * 0.8)) * spin(Vector3::RIGHT, -gape * 0.6), Vector3::ZERO);
        }
        if let Some(b) = self.abdomen {
            self.put(b, base * spin(Vector3::UP, (self.spin * -0.06).clamp(-0.05, 0.05)) * spin(Vector3::RIGHT, 0.02 * (t * 1.4).sin() * calm - 0.05 * a.x), Vector3::ZERO);
        }
        if let Some(b) = self.tail {
            self.put(b, base * spin(Vector3::BACK, (0.35 * (t * 1.3).sin() * (0.5 + 0.5 * (t * 0.31).sin()) + 0.15 * go * beat.sin()) * calm) * spin(Vector3::RIGHT, 0.1), Vector3::ZERO);
        }
    }
}
