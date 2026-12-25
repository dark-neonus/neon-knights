//! Godot binding for the battle simulation.
pub mod sim;
pub mod world;

use godot::prelude::*;
use sim::{ANIM_DEATH, ANIMS, DEFS, Sim, angle_delta};
use std::time::Instant;
use world::Terrain;

struct NkNative;

#[gdextension]
unsafe impl ExtensionLibrary for NkNative {}

const LOD_DIST: [f32; 2] = [25.0, 80.0];
const STRIDE: usize = 16;

/// One animation clip inside the baked bone texture.
#[derive(Clone, Copy, Default)]
struct Clip {
    start: f32,
    frames: f32,
    fps: f32,
    looped: bool,
}

#[derive(GodotClass)]
#[class(base = RefCounted, init)]
struct BattleSim {
    sim: Option<Sim>,
    /// Clip per unit kind and animation state.
    clips: [[Clip; ANIMS]; DEFS.len()],
    /// Render buffers indexed by kind * 3 + lod.
    buffers: Vec<Vec<f32>>,
    arrow_buffer: Vec<f32>,
    tick_us: Vec<f32>,
}

#[godot_api]
impl BattleSim {
    #[func]
    fn setup(&mut self, size: f32, seed: u32, base_a: Vector2, base_b: Vector2) {
        self.sim = Some(Sim::new(Terrain::generate(size, seed), [(base_a.x, base_a.y), (base_b.x, base_b.y)]));
        self.buffers = vec![vec![]; DEFS.len() * 3];
    }

    #[func]
    fn set_clip(&mut self, kind: u32, id: u32, start: f32, frames: f32, fps: f32, looped: bool) {
        self.clips[kind as usize][id as usize] = Clip { start, frames, fps, looped };
    }

    #[func]
    fn spawn(&mut self, team: u8, kind: u8, count: u32, center: Vector2, spread: f32) {
        let s = self.sim.as_mut().expect("setup first");
        for _ in 0..count {
            s.spawn(team, kind, center.x, center.y, spread);
        }
    }

    #[func]
    fn set_reinforce(&mut self, on: bool) {
        self.sim.as_mut().expect("setup first").reinforce = on;
    }

    #[func]
    fn retarget(&mut self, team: u32, goal: Vector2) {
        self.sim.as_ref().expect("setup first").retarget(team as usize, (goal.x, goal.y));
    }

    #[func]
    fn step(&mut self) {
        let t = Instant::now();
        self.sim.as_mut().expect("setup first").step();
        self.tick_us.push(t.elapsed().as_secs_f32() * 1e6);
    }

    /// Returns [average, maximum] tick time in milliseconds since the last call.
    #[func]
    fn take_tick_stats(&mut self) -> Vector2 {
        let v = std::mem::take(&mut self.tick_us);
        let max = v.iter().cloned().fold(0.0, f32::max);
        Vector2::new(v.iter().sum::<f32>() / v.len().max(1) as f32, max) / 1000.0
    }

    #[func]
    fn alive(&self) -> u32 {
        self.sim.as_ref().map_or(0, |s| s.alive() as u32)
    }

    #[func]
    fn kills(&self) -> Vector2i {
        self.sim.as_ref().map_or(Vector2i::ZERO, |s| Vector2i::new(s.kills[0] as i32, s.kills[1] as i32))
    }

    #[func]
    fn heights(&self) -> PackedFloat32Array {
        PackedFloat32Array::from(self.sim.as_ref().expect("setup first").terrain.h.as_slice())
    }

    #[func]
    fn height(&self, x: f32, z: f32) -> f32 {
        self.sim.as_ref().expect("setup first").terrain.height(x, z)
    }

    #[func]
    fn blocked(&self, x: f32, z: f32) -> bool {
        self.sim.as_ref().expect("setup first").terrain.is_blocked(x, z)
    }

    /// Fills the per-kind, per-LOD instance buffers. `f` is the fraction between two ticks.
    /// Units outside the view cone are skipped unless close enough to cast a visible shadow.
    #[func]
    fn build(&mut self, cam: Vector3, forward: Vector3, half_angle: f32, f: f32) {
        let Some(s) = &self.sim else { return };
        self.buffers.iter_mut().for_each(Vec::clear);
        let (sin, cos) = half_angle.min(1.5).sin_cos();
        let lerp = |a: f32, b: f32| a + (b - a) * f;
        for u in s.units.iter().filter(|u| u.kind != u8::MAX) {
            let p = [lerp(u.prev[0], u.pos[0]), lerp(u.prev[1], u.pos[1]), lerp(u.prev[2], u.pos[2])];
            let to = Vector3::new(p[0], p[1] + 1.0, p[2]) - cam;
            let dist = to.length();
            if dist > 30.0 {
                let along = to.dot(forward);
                let side = (dist * dist - along * along).max(0.0).sqrt();
                if side * cos - along * sin > 3.0 {
                    continue;
                }
            }
            let lod = LOD_DIST.iter().filter(|d| dist > **d).count();
            let yaw = u.prev_yaw + angle_delta(u.prev_yaw, u.yaw) * f;
            let k = DEFS[u.kind as usize].scale;
            let (sy, cy) = (yaw.sin() * k, yaw.cos() * k);
            let c = &self.clips[u.kind as usize][u.anim as usize];
            let t = (u.anim_t + f * sim::DT) * c.fps;
            let frame = if c.looped { t % c.frames.max(1.0) } else { t.min(c.frames - 1.0) };
            let dead = if u.anim >= ANIM_DEATH { 1.0 } else { 0.0 };
            self.buffers[u.kind as usize * 3 + lod].extend_from_slice(&[
                cy, 0.0, sy, p[0], //
                0.0, k, 0.0, p[1], //
                -sy, 0.0, cy, p[2], //
                c.start + frame.floor(), u.team as f32, u.flash, dead,
            ]);
        }
        self.arrow_buffer.clear();
        for a in &s.arrows {
            let p = [lerp(a.prev[0], a.pos[0]), lerp(a.prev[1], a.pos[1]), lerp(a.prev[2], a.pos[2])];
            let z = Vector3::new(a.vel[0], a.vel[1], a.vel[2]).normalized();
            let x = Vector3::UP.cross(z).try_normalized().unwrap_or(Vector3::RIGHT);
            let y = z.cross(x);
            self.arrow_buffer.extend_from_slice(&[
                x.x, y.x, z.x, p[0], x.y, y.y, z.y, p[1], x.z, y.z, z.z, p[2],
            ]);
        }
    }

    /// Uploads one buffer to a MultiMesh and returns the number of instances shown.
    #[func]
    fn upload(&self, kind: u32, lod: u32, mut mm: Gd<godot::classes::MultiMesh>) -> u32 {
        Self::send(&self.buffers[(kind * 3 + lod) as usize], STRIDE, &mut mm)
    }

    #[func]
    fn upload_arrows(&self, mut mm: Gd<godot::classes::MultiMesh>) -> u32 {
        Self::send(&self.arrow_buffer, 12, &mut mm)
    }
}

impl BattleSim {
    fn send(data: &[f32], stride: usize, mm: &mut Gd<godot::classes::MultiMesh>) -> u32 {
        let cap = mm.get_instance_count() as usize * stride;
        let used = data.len().min(cap);
        let mut full = data[..used].to_vec();
        full.resize(cap, 0.0);
        if cap > 0 {
            mm.set_buffer(&PackedFloat32Array::from(full));
        }
        mm.set_visible_instance_count((used / stride) as i32);
        (used / stride) as u32
    }
}
