//! Writes the soldiers into the buffers of the graphics card: one MultiMesh for every team, kind and level of detail.
use crate::sim::{ANIM_ATTACK, ANIM_DEATH, ANIM_HIT, ANIM_GUARD, ANIM_RUN, ANIM_WORK, ANIMS, BEAST, DEFS, DT, FLYER, HERO, KINDS, ON_HORSE, WITH_WINGS, NONE, Sim, Unit, angle_delta, crew};
use crate::sim::groups::CAPTAIN;
use godot::classes::MultiMesh;
use godot::prelude::*;
use rayon::prelude::*;

/// Up to these distances a man is drawn with the first, second and third mesh, beyond with the fourth: in a picture 1080 dots
/// high with 80 degrees of view, else by his size in the picture (`Eye::detail`). At 12 m he is 105 dots tall, his first mesh has 8500 triangles.
const LOD_DIST: [f32; 3] = [12.0, 45.0, 110.0];
/// Up to here shadows are cast by the finer of the two shadow meshes.
const FINE_SHADE: f32 = 25.0;
/// The meshes that are seen, and two that only cast shadows: those of men close by and those further away, each one level coarser than the man.
pub const LODS: usize = 6;
const SHADE: usize = 4;
/// Shadows end here.
const SHADE_DIST: f32 = 115.0;
/// Beasts have bones of their own up to this distance.
pub const BEAST_DIST: f32 = 150.0;
const STRIDE: usize = 16;
/// The soft dark spot under a body is drawn up to here, and fades over the last third.
const SPOT_DIST: f32 = 42.0;
/// The run clips step at the speed of before version 0.7.0; everybody is that much faster now.
const RUN_PACE: f32 = 1.5;

/// One animation clip inside the baked bone texture.
#[derive(Clone, Copy, Default)]
pub struct Clip {
    pub start: f32,
    pub frames: f32,
    pub fps: f32,
    pub looped: bool,
}

pub struct Eye {
    /// How much larger things are in this picture than in one 1080 dots high with 80 degrees of view.
    pub detail: f32,
    pub at: Vector3,
    pub forward: Vector3,
    pub half_angle: f32,
    /// Fraction between two ticks.
    pub f: f32,
}

/// Clip per team, unit kind and animation state.
type Clips = [[[Clip; ANIMS]; LOOKS]; 2];
/// After the kinds: a captain with his bow.
const BOWMAN: usize = KINDS;
/// Then peasant man and woman, each with a hoe and with a hammer in hand.
const TOOLS: usize = KINDS + 1;
const LOOKS: usize = KINDS + 5;

const NIGHT: u32 = 2; // the necropolis
const KING_GROWS: f32 = 1.35; // the winged vampire king is larger while he dashes
const SPIN: f32 = 11.0; // of thrown things, radians a second

#[derive(Default)]
pub struct Crowd {
    pub clips: Clips,
    /// The rows of the last picture, kept for their room.
    rows: Vec<Vec<Vec<f32>>>,
    /// Beasts beyond `BEAST_DIST` are drawn here.
    pub far_beasts: bool,
    meshes: Vec<Option<Gd<MultiMesh>>>,
    arrows: Option<Gd<MultiMesh>>,
    /// Flat cards on the ground under the men close by, which darken it.
    spots: Option<Gd<MultiMesh>>,
    /// What summoners and their throwers send: stone, hammer, bone, bolt (`Arrow::look` 1 to 4).
    missiles: [Option<Gd<MultiMesh>>; 4],
}

fn slot(team: usize, kind: usize, lod: usize) -> usize {
    (team * LOOKS + kind) * LODS + lod
}

/// Writes one man; those out of sight only if their shadow may be seen.
fn write(clips: &Clips, u: &Unit, swell: f32, ghost: bool, eye: &Eye, out: &mut [Vec<f32>]) {
    let lerp = |a: f32, b: f32| a + (b - a) * eye.f;
    let p = [lerp(u.prev[0], u.pos[0]), lerp(u.prev[1], u.pos[1]), lerp(u.prev[2], u.pos[2])];
    let to = Vector3::new(p[0], p[1] + 1.0, p[2]) - eye.at;
    let dist = to.length();
    let (sin, cos) = eye.half_angle.min(1.5).sin_cos();
    let along = to.dot(eye.forward);
    let off = (dist * dist - along * along).max(0.0).sqrt() * cos - along * sin; // metres outside the cone of view
    let seen = dist < 6.0 || off < if u.kind == BEAST { 20.0 } else { 3.0 };
    let shade = dist < SHADE_DIST && (dist < 30.0 || off < 9.0);
    if !seen && !shade {
        return;
    }
    let yaw = u.prev_yaw + angle_delta(u.prev_yaw, u.yaw) * eye.f;
    let k = DEFS[u.kind as usize].scale * swell;
    let (sy, cy) = (yaw.sin() * k, yaw.cos() * k);
    // Below 0: how frozen he is.
    let dead = if (ANIM_DEATH..ANIM_GUARD).contains(&u.anim) { 1.0 } else if u.chill > 0.0 { -1.0 } else if ghost { -0.7 } else if u.slow > 0.0 { -0.35 } else { 0.0 };
    let (team, kind) = (u.team as usize, if u.kind == CAPTAIN && u.bow > 0.0 { BOWMAN } else if matches!(u.kind, 14 | 15) && (ANIM_WORK..ANIM_WORK + 2).contains(&u.anim) { TOOLS + (u.kind as usize - 14) * 2 + (u.anim - ANIM_WORK) as usize } else if u.look == WITH_WINGS { FLYER as usize } else { u.kind as usize });
    let raised = &clips[team][kind][(ANIM_GUARD + u.anim.min(ANIM_RUN)) as usize];
    let sits = u.look == ON_HORSE && u.anim < ANIM_DEATH; // the hero has no shield; his clip for it is the seat on a horse
    let raised = if sits { &clips[team][kind][ANIM_GUARD as usize] } else { raised };
    let c = if (sits || u.guard > 0.0 && u.anim <= ANIM_RUN && u.kind != HERO) && raised.frames > 0.0 { raised } else { &clips[team][kind][u.anim as usize] };
    let t = (u.anim_t + eye.f * DT).max(0.0) * c.fps * if u.anim == ANIM_RUN { if u.kind == BEAST { 0.42 } else { RUN_PACE } } else { 1.0 };
    let frame = if c.looped { t % c.frames.max(1.0) } else { t.min(c.frames - 1.0) };
    // Flyers lean back as they climb and forward as they dive.
    let (sa, ca) = if u.kind == FLYER && u.alive { (0.75 * u.fly.atan2(u.vel[0].hypot(u.vel[1]).max(4.0))).clamp(-0.8, 0.6).sin_cos() } else { (0.0, 1.0) };
    let row = [
        cy, -sa * sy, ca * sy, p[0], //
        0.0, ca * k, sa * k, p[1], //
        -sy, -sa * cy, ca * cy, p[2], //
        c.start + frame.floor(), u.team as f32, u.flash, dead,
    ];
    let size = if u.kind == BEAST { dist / 6.0 } else { dist } / eye.detail; // so much larger in the picture
    if seen {
        out[slot(team, kind, LOD_DIST.iter().filter(|d| size > **d).count())].extend_from_slice(&row);
    }
    if shade {
        out[slot(team, kind, SHADE + (dist > FINE_SHADE) as usize)].extend_from_slice(&row);
    }
}

/// The spot under one body: it lies on the slope, is as long as a horse is, and fades when he leaves the ground.
fn spot(s: &Sim, u: &Unit, eye: &Eye, out: &mut Vec<f32>) {
    let l = |k: usize| u.prev[k] + (u.pos[k] - u.prev[k]) * eye.f;
    let (x, y, z) = (l(0), l(1), l(2));
    let to = Vector3::new(x, y, z) - eye.at;
    let dist = to.length();
    if dist > SPOT_DIST || dist > 8.0 && to.dot(eye.forward) < 0.0 {
        return;
    }
    let ground = s.terrain.ground_at(x, z, y);
    let gap = y - ground;
    let lies = (ANIM_DEATH..ANIM_GUARD).contains(&u.anim);
    let dark = ((SPOT_DIST - dist) / (SPOT_DIST / 3.0)).min(1.0) * (1.0 - gap.max(0.0) / 4.0) * if lies { 0.7 } else { 1.0 };
    if dark <= 0.02 {
        return;
    }
    let floor = if gap > 0.3 { ground } else { y };
    // Only open land slopes; floors, bridges and stairs are laid flat.
    let hill = |x: f32, z: f32| s.terrain.hill(x, z);
    let (sx, sz) = if (hill(x, z) - floor).abs() < 0.3 { ((hill(x + 0.7, z) - hill(x - 0.7, z)) / 1.4, (hill(x, z + 0.7) - hill(x, z - 0.7)) / 1.4) } else { (0.0, 0.0) };
    let d = &s.defs[u.team as usize][u.kind as usize];
    let (a, b) = if lies { (0.9, 1.3) } else { (d.wide + 0.5, d.wide + d.long + 0.5) };
    let (sin, cos) = (u.prev_yaw + angle_delta(u.prev_yaw, u.yaw) * eye.f).sin_cos();
    out.extend_from_slice(&[
        cos * a, 0.0, sin * b, x, //
        (cos * sx - sin * sz) * a, 1.0, (sin * sx + cos * sz) * b, floor, //
        -sin * a, 0.0, cos * b, z, //
        dark, 0.0, 0.0, 0.0,
    ]);
}

impl Crowd {
    pub fn set_spots(&mut self, mm: Gd<MultiMesh>) {
        self.spots = Some(mm);
    }

    pub fn set_mesh(&mut self, team: usize, kind: usize, lod: usize, mm: Gd<MultiMesh>) {
        self.meshes.resize(2 * LOOKS * LODS, None);
        self.meshes[slot(team, kind, lod)] = Some(mm);
    }

    pub fn set_arrows(&mut self, mm: Gd<MultiMesh>) {
        self.arrows = Some(mm);
    }

    pub fn set_missile(&mut self, look: usize, mm: Gd<MultiMesh>) {
        if let Some(m) = self.missiles.get_mut(look.wrapping_sub(1)) {
            *m = Some(mm);
        }
    }

    pub fn draw(&mut self, s: &Sim, eye: &Eye) {
        if self.meshes.is_empty() {
            return;
        }
        // The player sees through his own eyes, so his body is not drawn.
        let own = if s.player.id == NONE { usize::MAX } else { s.player.id as usize };
        let (clips, far_beasts) = (&self.clips, self.far_beasts);
        const SHARE: usize = 1024;
        let part = |((c, men), out): ((usize, &[Unit]), &mut Vec<Vec<f32>>)| {
            out.resize(2 * LOOKS * LODS, vec![]);
            out.iter_mut().for_each(|r| r.clear());
            for (k, u) in men.iter().enumerate() {
                if u.kind == BEAST && !(far_beasts && Vector3::from_array(u.pos).distance_to(eye.at) > BEAST_DIST) {
                    continue;
                }
                if u.kind != u8::MAX && c * SHARE + k != own {
                    write(clips, u, s.swell(c * SHARE + k, u) * s.defs[u.team as usize][u.kind as usize].scale / DEFS[u.kind as usize].scale * if u.look == WITH_WINGS && s.races[u.team as usize] == NIGHT && (ANIM_ATTACK..ANIM_HIT).contains(&u.anim) { KING_GROWS } else { 1.0 }, s.ghostly(c * SHARE + k, u), eye, out);
                }
            }
        };
        // A few thousand men are written faster than the other threads wake up, and on a busy computer they may wake late.
        let mut parts = std::mem::take(&mut self.rows);
        parts.resize(s.units.len().div_ceil(SHARE), vec![]);
        if s.units.len() <= 4 * SHARE {
            s.units.chunks(SHARE).enumerate().zip(&mut parts).for_each(part);
        } else {
            crew().install(|| s.units.par_chunks(SHARE).enumerate().zip(&mut parts).for_each(part));
        }
        for (k, mm) in self.meshes.iter_mut().enumerate() {
            if let Some(mm) = mm {
                let rows: Vec<&[f32]> = parts.iter().map(|p| p[k].as_slice()).filter(|r| !r.is_empty()).collect();
                send(&rows, STRIDE, mm);
            }
        }
        self.rows = parts;
        if let Some(mm) = &mut self.spots {
            let mut rows = vec![];
            s.units.iter().enumerate().filter(|(i, u)| u.kind != u8::MAX && *i != own).for_each(|(_, u)| spot(s, u, eye, &mut rows));
            send(&[&rows], STRIDE, mm);
        }
        for (look, mm) in std::iter::once(&mut self.arrows).chain(self.missiles.iter_mut()).enumerate() {
            let Some(mm) = mm else { continue };
            let mut rows = vec![];
            for a in s.arrows.iter().filter(|a| !a.fire && a.look as usize == look) {
                let l = |i: usize| a.prev[i] + (a.pos[i] - a.prev[i]) * eye.f;
                let mut z = Vector3::new(a.vel[0], a.vel[1], a.vel[2]).normalized();
                let x = Vector3::UP.cross(z).try_normalized().unwrap_or(Vector3::RIGHT);
                if (1..4).contains(&look) {
                    // Thrown things turn over in the air.
                    z = z.rotated(x, (s.tick as f32 + eye.f) * DT * SPIN);
                }
                let y = z.cross(x);
                rows.extend_from_slice(&[x.x, y.x, z.x, l(0), x.y, y.y, z.y, l(1), x.z, y.z, z.z, l(2)]);
            }
            send(&[&rows], 12, mm);
        }
    }
}

/// Puts the rows of all threads one after the other into a MultiMesh, which grows and shrinks in steps.
fn send(rows: &[&[f32]], stride: usize, mm: &mut Gd<MultiMesh>) {
    let used: usize = rows.iter().map(|r| r.len()).sum::<usize>() / stride;
    if used == 0 {
        if mm.get_visible_instance_count() != 0 {
            mm.set_visible_instance_count(0);
        }
        return;
    }
    let mut room = mm.get_instance_count() as usize;
    if used > room || used * 6 < room && room > 128 {
        room = (used * 3 / 2).next_multiple_of(64);
        mm.set_visible_instance_count(0);
        mm.set_instance_count(room as i32);
    }
    let mut all = PackedFloat32Array::new();
    all.resize(room * stride);
    let mut at = 0;
    for r in rows {
        all.as_mut_slice()[at..at + r.len()].copy_from_slice(r);
        at += r.len();
    }
    mm.set_buffer(&all);
    mm.set_visible_instance_count(used as i32);
}
