//! Tongues of flame on burning men, grass, trees and arrows, written at once into a MultiMesh; the lights that belong to them.
use crate::sim::{Sim, Unit};
use godot::classes::MultiMesh;
use godot::prelude::*;

/// Burning men farther away show no flames.
const SEEN_MEN: f32 = 220.0;
/// Metres up to which other flames are drawn, burning arrows twice as far.
const SEEN: f32 = 160.0;
/// Burning places within one such square share a light, which reaches so far.
const CLUSTER: f32 = 12.0;
const FIRE_RANGE: f32 = 24.0;

fn tongue(out: &mut Vec<f32>, at: Vector3, wide: f32, high: f32) {
    out.extend_from_slice(&[wide, 0.0, 0.0, at.x, 0.0, high, 0.0, at.y, 0.0, 0.0, 1.0, at.z]);
}

/// The MultiMesh keeps its size, what does not fit is left out.
fn send(rows: Vec<f32>, mm: &mut Gd<MultiMesh>) {
    send_wide(rows, 12, mm);
}

fn send_wide(mut rows: Vec<f32>, stride: usize, mm: &mut Gd<MultiMesh>) {
    let most = mm.get_instance_count() as usize * stride;
    let used = rows.len().min(most) / stride;
    if used > 0 {
        rows.resize(most, 0.0);
        mm.set_buffer(&PackedFloat32Array::from(rows));
    }
    if mm.get_visible_instance_count() != used as i32 {
        mm.set_visible_instance_count(used as i32);
    }
}

/// Three tongues for each burning man, the nearest men first.
pub fn men(s: &Sim, eye: Vector3, f: f32, mm: &mut Gd<MultiMesh>) {
    let at = |u: &Unit| Vector3::from_array([0, 1, 2].map(|i| u.prev[i] + (u.pos[i] - u.prev[i]) * f));
    let burns = |u: &&Unit| u.burn > 0.0 && u.kind != u8::MAX && (u.alive || u.burn > 2.0);
    let mut all: Vec<(f32, usize, Vector3)> = s.units.iter().enumerate().filter(|(_, u)| burns(u)).map(|(i, u)| (at(u).distance_to(eye), i, at(u))).filter(|m| m.0 < SEEN_MEN).collect();
    all.sort_by(|a, b| a.0.total_cmp(&b.0));
    all.truncate(mm.get_instance_count() as usize / 3);
    let mut rows = Vec::with_capacity(mm.get_instance_count() as usize * 12);
    for (_, i, at) in all {
        for (k, [wide, tall, high]) in [[0.75, 1.1, 0.35], [0.62, 0.95, 0.9], [0.5, 0.85, 1.35]].into_iter().enumerate() {
            let (sin, cos) = (i as f32 * 1.3 + k as f32 * 2.1).sin_cos();
            tongue(&mut rows, at + Vector3::new(sin * 0.16, high, cos * 0.16), wide, tall);
        }
    }
    send(rows, mm);
}

/// Flames of burning ground and arrows. Returns their lights, the nearest first: x, y, z, strength, reach.
pub fn field(s: &Sim, eye: Vector3, f: f32, time: f32, mm: &mut Gd<MultiMesh>) -> Vec<f32> {
    let mut rows = vec![];
    let mut lights: Vec<(f32, Vector3, f32, f32)> = vec![];
    let mut cells = std::collections::BTreeMap::<(i32, i32), (Vector3, f32)>::new();
    for b in s.blazes().chunks_exact(5) {
        let (at, k, kind) = (Vector3::new(b[0], b[1], b[2]), b[3], b[4] as usize % 3);
        let far = eye.distance_to(at);
        if far > SEEN {
            continue;
        }
        let seed = at.x * 7.3 + at.z * 3.1;
        for j in 0..(if far < 60.0 { [5, 1, 12] } else { [2, 1, 5] })[kind] {
            let a = seed + j as f32 * 2.4;
            let r = [0.85, 0.0, 1.9][kind] * (j as f32 * 0.618 + 0.2).fract().sqrt();
            let up = if kind < 2 { 0.0 } else { (a * 1.7).sin() * 1.3 };
            let high = [0.55, 0.4, 1.7][kind] * k * (0.8 + 0.35 * (time * 6.0 + a * 3.0).sin());
            tongue(&mut rows, at + Vector3::new(a.sin() * r, up, a.cos() * r), [0.5, 0.25, 1.3][kind] * (0.6 + 0.4 * k), high);
        }
        let w = k * [1.0, 0.6, 2.0][kind];
        let cell = cells.entry(((at.x / CLUSTER).floor() as i32, (at.z / CLUSTER).floor() as i32)).or_default();
        cell.0 += (at + Vector3::new(0.0, [1.6, 1.0, 2.5][kind], 0.0)) * w;
        cell.1 += w;
    }
    for a in s.arrows.iter().filter(|a| a.flame) {
        let at = Vector3::from_array([0, 1, 2].map(|k| a.prev[k] + (a.pos[k] - a.prev[k]) * f));
        let far = eye.distance_to(at);
        if far > SEEN * 2.0 {
            continue;
        }
        let way = Vector3::from_array(a.vel).try_normalized().unwrap_or(Vector3::ZERO);
        let tip = at + way * 0.45;
        tongue(&mut rows, tip - Vector3::new(0.0, 0.12, 0.0), 0.28, 0.42);
        for j in [0.0, 1.0, 2.0] {
            tongue(&mut rows, at - way * (j * 0.5) - Vector3::new(0.0, 0.05, 0.0), 0.18 - j * 0.04, 0.22 - j * 0.05); // the trail of light behind it
        }
        if far < 90.0 {
            lights.push((far * 1.5, tip, 1.2, 14.0));
        }
    }
    for (sum, w) in cells.into_values().filter(|c| c.1 > 0.01) {
        let at = sum / w;
        lights.push((eye.distance_to(at), at, (0.8 + 0.5 * w).min(2.4), FIRE_RANGE));
    }
    lights.sort_by(|a, b| a.0.total_cmp(&b.0));
    send(rows, mm);
    lights.into_iter().flat_map(|(_, at, k, reach)| [at.x, at.y, at.z, k, reach]).collect()
}

/// Metres a torch in the hand is drawn, and one in the ground.
const HELD_SEEN: f32 = 90.0;
const PLACED_SEEN: f32 = 220.0;
/// Size of the brand in the hand against the one in the ground, and where the foot of it is: left of the man, height, forward.
const SIZE: [f32; 2] = [0.7, 0.42];
const HAND: [f32; 3] = [0.36, 0.95, 0.22];
/// Real lights asked for, one for torches this near to each other (m).
const LIT: usize = 8;
const APART: f32 = 9.0;

/// Torches: brands, flames of both sides, and glows on the ground in the colours of the sides. Returns who gets a real light: x, y, z, strength, team.
pub fn torches(s: &Sim, eye: Vector3, f: f32, time: f32, hues: [Color; 2], [brands, ours, theirs, cards]: [&mut Gd<MultiMesh>; 4]) -> Vec<f32> {
    let (mut wood, mut fire, mut glow, mut lamps) = (vec![], [vec![], vec![]], vec![], Vec::<f32>::new());
    let mut all: Vec<(f32, Vector3, f32, usize)> = vec![];
    for (i, t) in s.torches(eye.to_array(), PLACED_SEEN, f).chunks_exact(7).enumerate() {
        let (mut at, held, k) = (Vector3::new(t[0], t[1], t[2]), t[5] > 0.0, t[4]);
        let far = at.distance_to(eye);
        if held && far > HELD_SEEN {
            continue;
        }
        let size = SIZE[held as usize];
        if held {
            let (sin, cos) = t[3].sin_cos();
            at += Vector3::new(cos * HAND[0] + sin * HAND[2], HAND[1], cos * HAND[2] - sin * HAND[0]);
        }
        let seed = i as f32 * 7.0;
        let flick = 1.0 + 0.12 * (time * 13.0 + seed).sin() * (time * 7.3 + seed).sin();
        let top = at + Vector3::new(0.0, 2.05 * size, 0.0);
        let k3 = size * 0.9 * flick * (0.3 + 0.7 * k);
        wood.extend_from_slice(&[size, 0.0, 0.0, at.x, 0.0, size, 0.0, at.y, 0.0, 0.0, size, at.z]);
        fire[t[6] as usize % 2].extend_from_slice(&[k3, 0.0, 0.0, top.x, 0.0, k3, 0.0, top.y, 0.0, 0.0, k3, top.z]);
        all.push((far, top, k * flick, t[6] as usize % 2));
    }
    all.sort_by(|a, b| a.0.total_cmp(&b.0));
    for (_, top, k, team) in all.into_iter().take(cards.get_instance_count() as usize) {
        let shared = lamps.chunks_exact(5).any(|l| Vector3::new(l[0], l[1], l[2]).distance_to(top) < APART);
        let own = !shared && lamps.len() < LIT * 5;
        if own {
            lamps.extend_from_slice(&[top.x, top.y, top.z, k, team as f32]);
        }
        let (y, c, b) = (s.terrain.floor(top.x, top.z, top.y) + 0.1, hues[team], 0.14 * k * if own || shared { 0.3 } else { 1.0 });
        glow.extend_from_slice(&[4.0, 0.0, 0.0, top.x, 0.0, 4.0, 0.0, y, 0.0, 0.0, 4.0, top.z, c.r * b, c.g * b, c.b * b, 1.0]);
    }
    let [a, b] = fire;
    send(wood, brands);
    send(a, ours);
    send(b, theirs);
    send_wide(glow, 16, cards);
    lamps
}
