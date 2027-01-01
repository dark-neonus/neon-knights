//! The Old Forest: a dense old wood with clearings, ruins, winding paths and a stream. Where every tree stands is decided
//! here, the game draws them (game/world/forest.gd). Under the trees men are seen only from close by and arrows catch.
use super::{CELL, Map, Nature, Terrain, even, hash, mix, rim, step, crests};

const HALF: f32 = 512.0;
/// Step of the grid of trees, and how far from its place in the grid a tree may stand, as a share of the step.
const GAP: f32 = 8.2;
const JITTER: f32 = 0.7;
/// Bare of trees to each side of the middle of a path and of the stream.
const PATH: f32 = 4.5;
const BANK: f32 = 5.0;
/// Ground is shaded this near to a full-grown tree.
const SHADE: f32 = 6.5;
/// Kinds of plant, after the four trees.
pub const BUSH: f32 = 4.0;
pub const FERN: f32 = 5.0;

/// Open places: middle from the centre and radius. Each lies a second time half a turn round, the middle one once.
const CLEARINGS: [(f32, f32, f32); 6] = [(0.0, 0.0, 52.0), (-420.0, 0.0, 64.0), (-90.0, -300.0, 42.0), (-205.0, 115.0, 46.0), (-165.0, -140.0, 32.0), (-320.0, -330.0, 28.0)];
/// Paths from the west base and the middle; half a turn round gives the others.
const PATHS: [&[(f32, f32)]; 4] = [
    &[(-420.0, 0.0), (-330.0, 42.0), (-235.0, -12.0), (-140.0, 34.0), (-60.0, -6.0), (0.0, 0.0)],
    &[(-420.0, 0.0), (-355.0, -115.0), (-285.0, -205.0), (-180.0, -255.0), (-90.0, -300.0)],
    &[(-420.0, 0.0), (-345.0, 150.0), (-205.0, 115.0), (-160.0, 260.0), (-30.0, 252.0), (90.0, 300.0)],
    &[(0.0, 0.0), (-62.0, -95.0), (14.0, -195.0), (-90.0, -300.0)],
];
/// Ruins of one half: place, turn, what it is (see `rounds`, and MODELS in forest.gd).
const RUINS: [(f32, f32, f32, f32); 10] = [
    (27.0, 24.0, 0.7, 0.0), (-12.0, 37.0, 0.1, 1.0), (34.0, -12.0, 1.7, 1.0), (-21.0, -9.0, 0.9, 2.0), (9.0, -27.0, 0.0, 3.0),
    (-228.0, 128.0, 2.2, 1.0), (-188.0, 96.0, 0.6, 5.0), (-185.0, 138.0, 2.4, 2.0),
    (-110.0, -322.0, 0.4, 4.0), (-322.0, -336.0, 1.2, 0.0),
];

#[derive(Clone, Default)]
pub struct Forest {
    /// x, z, size, kind of every plant.
    pub trees: Vec<[f32; 4]>,
    /// x, z, turn, kind of every ruin.
    pub ruins: Vec<[f32; 4]>,
    pub paths: Vec<Vec<[f32; 2]>>,
    /// Per cell: under the trees.
    pub shade: Vec<bool>,
}

/// Middle of the stream at `v` from the centre; it looks the same after half a turn.
fn stream(v: f32) -> f32 {
    46.0 * (v / 120.0).sin() + 11.0 * (v / 45.0).sin()
}

/// What of a ruin stands in the way: along it from its middle, radius, half height.
fn rounds(kind: u32) -> &'static [(f32, f32, f32)] {
    match kind {
        0 => &[(-6.5, 2.4, 4.0), (6.5, 2.4, 4.0)],
        1 => &[(0.0, 2.8, 1.6)], // one round: men get stuck in the hollows of a row
        2 => &[(0.0, 0.8, 2.5)],
        3 => &[(0.0, 1.6, 1.2)],
        4 => &[(0.0, 2.4, 2.0)],
        _ => &[(-4.6, 1.0, 5.0), (4.6, 1.0, 5.0)],
    }
}

/// A winding line through the points.
fn wind(points: &[(f32, f32)]) -> Vec<[f32; 2]> {
    let mut line = vec![];
    for s in points.windows(2) {
        let n = ((s[1].0 - s[0].0).hypot(s[1].1 - s[0].1) / 5.0).ceil() as usize;
        line.extend((0..n).map(|k| { let t = k as f32 / n as f32; [mix(s[0].0, s[1].0, t), mix(s[0].1, s[1].1, t)] }));
    }
    line.push([points[points.len() - 1].0, points[points.len() - 1].1]);
    for _ in 0..12 {
        let old = line.clone();
        for i in 1..line.len() - 1 {
            line[i] = [0, 1].map(|k| (old[i - 1][k] + 2.0 * old[i][k] + old[i + 1][k]) / 4.0);
        }
    }
    line
}

impl Map {
    pub(super) fn old_forest(seed: u32) -> Self {
        let bases = [(-420.0, 0.0), (420.0, 0.0)];
        let flags = vec![(0.0, 0.0), (-90.0, -300.0), (90.0, 300.0)];
        let mut map = Self::build(2.0 * HALF, bases, flags, vec![], Nature::default(), seed, |u, v| {
            let y = 4.6 + 2.6 * even(u, v, 140.0, 3, seed) + 1.0 * even(u, v, 36.0, 2, seed ^ 3);
            let y = mix(-0.55, y, step(3.0, 24.0, (u - stream(v)).abs()));
            y + step(0.86, 1.03, rim(u, v, HALF)) * (30.0 + 34.0 * crests(u, v, 130.0, seed ^ 7))
        });
        map.terrain.grow(seed);
        map
    }
}

impl Terrain {
    /// Sets the trees, paths and ruins of the forest.
    fn grow(&mut self, seed: u32) {
        let c = self.size / 2.0;
        let turned = |p: (f32, f32)| (-p.0, -p.1);
        let mut f = Forest::default();
        for path in PATHS {
            let line = wind(path);
            f.paths.push(line.iter().map(|p| [c - p[0], c - p[1]]).collect());
            f.paths.push(line.iter().map(|p| [c + p[0], c + p[1]]).collect());
        }
        for (u, v, yaw, kind) in RUINS {
            for ((u, v), yaw) in [((u, v), yaw), (turned((u, v)), yaw + std::f32::consts::PI)] {
                f.ruins.push([c + u, c + v, yaw, kind]);
                for &(a, r, h) in rounds(kind as u32) {
                    let (x, z) = (c + u + a * yaw.cos(), c + v - a * yaw.sin());
                    self.add_trunk(x, z, r);
                    let y = self.height(x, z);
                    self.woods.add([x, y + h, z], r, h, false);
                }
            }
        }
        // Is (u, v) bare of trees: a clearing with a ragged edge, a path, the stream or a ruin.
        let bare = |u: f32, v: f32, path: f32| {
            let ragged = 1.0 + 0.25 * even(u, v, 23.0, 2, seed ^ 41);
            CLEARINGS.iter().any(|q| (u - q.0).hypot(v - q.1).min((u + q.0).hypot(v + q.1)) < q.2 * ragged)
                || (u - stream(v)).abs() < BANK
                || RUINS.iter().any(|q| (u - q.0).hypot(v - q.1).min((u + q.0).hypot(v + q.1)) < if q.3 == 0.0 { 12.0 } else { 7.0 })
                || f.paths.iter().any(|l| l.iter().any(|p| (u + c - p[0]).abs() < path && (v + c - p[1]).hypot(u + c - p[0]) < path))
        };
        let mut plants = vec![];
        let n = (2.0 * HALF / GAP) as i32;
        // One half is drawn by lot, the other is the same turned round.
        for iz in 0..n / 2 {
            for ix in 0..n {
                let roll = |k: u32| hash(ix, iz, seed.wrapping_mul(31).wrapping_add(k));
                let at = |k: u32, jitter: f32| {
                    let o = |i: i32, k: u32| (i as f32 + 0.5 + (roll(k) - 0.5) * jitter) * GAP - HALF;
                    (o(ix, k), o(iz, k + 1))
                };
                let mut put = |p: (f32, f32), size: f32, kind: f32, path: f32| {
                    let (x, z) = (c + p.0, c + p.1);
                    let steep = (self.height(x + 2.0, z) - self.height(x - 2.0, z)).hypot(self.height(x, z + 2.0) - self.height(x, z - 2.0)) / 4.0 > 0.75;
                    if p.0.abs().max(p.1.abs()) < HALF - 6.0 && p.1 < -0.5 && self.height(x, z) > 1.2 && !steep && !bare(p.0, p.1, path) {
                        plants.push([x, z, size, kind]);
                        plants.push([c - p.0, c - p.1, size, kind]);
                    }
                };
                // Broad crowns and pines in patches; young trees fill the height of a man and his bow.
                let young = roll(0) < 0.3;
                let p = at(1, JITTER);
                let pine = even(p.0, p.1, 90.0, 2, seed ^ 51) > 0.0;
                let kind = if pine { 2.0 + (roll(3) < 0.35) as u32 as f32 } else { (roll(3) < 0.35) as u32 as f32 };
                put(p, if young { 0.65 + 0.35 * roll(4) } else { 1.4 + 0.7 * roll(4) }, kind, PATH);
                if roll(5) < 0.34 {
                    put(at(6, 1.0), 1.1 + 0.9 * roll(8), BUSH, PATH - 1.0);
                }
                if roll(9) < 0.2 {
                    put(at(10, 1.0), 0.8 + 0.6 * roll(12), FERN, PATH - 2.0);
                }
            }
        }
        f.shade = vec![false; self.n * self.n];
        let reach = (SHADE / CELL).ceil() as i32;
        for t in plants.iter().filter(|t| t[3] < BUSH && t[2] > 1.0) {
            let (cx, cz) = ((t[0] / CELL) as i32, (t[1] / CELL) as i32);
            for z in cz - reach..=cz + reach {
                for x in cx - reach..=cx + reach {
                    let near = ((x as f32 + 0.5) * CELL - t[0]).hypot((z as f32 + 0.5) * CELL - t[1]) < SHADE;
                    if near && x >= 0 && z >= 0 && x < self.n as i32 && z < self.n as i32 {
                        f.shade[z as usize * self.n + x as usize] = true;
                    }
                }
            }
        }
        f.trees = plants;
        // No high grass on the dim floor under the trees.
        for (g, s) in self.wild.grass.iter_mut().zip(&f.shade) {
            *g &= !*s;
        }
        self.wild.forest = f.into();
    }

    /// Is that place under the trees of a forest?
    pub fn shaded(&self, x: f32, z: f32) -> bool {
        !self.wild.forest.shade.is_empty() && self.wild.forest.shade[self.cell(x, z)]
    }

    /// Takes the trees away about a place that men must reach: x, z, radius.
    pub fn clear_wood(&mut self, places: &[[f32; 3]]) {
        let n = self.n;
        let f = &mut *self.wild.forest;
        let near = |x: f32, z: f32| places.iter().any(|p| (p[0] - x).hypot(p[1] - z) < p[2]);
        f.trees.retain(|t| !near(t[0], t[1]));
        for (i, s) in f.shade.iter_mut().enumerate() {
            *s &= !near(((i % n) as f32 + 0.5) * CELL, ((i / n) as f32 + 0.5) * CELL);
        }
    }
}
