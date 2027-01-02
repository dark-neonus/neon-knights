//! Terrain height map and navigation: seeded generation, blocked cells and flow fields.
use crate::land::shared::Shared;
use crate::land::castle::{self, Plan, Works};
pub mod wild;
mod spans;
mod crags;
mod more;
pub mod forest;
pub mod woods;
use wild::{Climber, Fin, Wild};
pub use wild::{TOWER, TOWER_TOP, Tower};

pub const CELL: f32 = 4.0;
pub const WATER: f32 = 0.0;
/// Water this deep cannot be waded.
pub const DEEP: f32 = -2.2;

fn hash(x: i32, z: i32, seed: u32) -> f32 {
    let mut h = (x as u32).wrapping_mul(0x9E37_79B1) ^ (z as u32).wrapping_mul(0x85EB_CA77) ^ seed.wrapping_mul(0xC2B2_AE3D);
    h = (h ^ (h >> 15)).wrapping_mul(0x2C1B_3C6D);
    h = (h ^ (h >> 12)).wrapping_mul(0x297A_2D39);
    ((h ^ (h >> 15)) as f32) / (u32::MAX as f32)
}

fn noise(x: f32, z: f32, seed: u32) -> f32 {
    let (xf, zf) = (x.floor(), z.floor());
    let (ix, iz) = (xf as i32, zf as i32);
    let s = |t: f32| t * t * t * (t * (t * 6.0 - 15.0) + 10.0);
    let (u, v) = (s(x - xf), s(z - zf));
    let a = hash(ix, iz, seed) * (1.0 - u) + hash(ix + 1, iz, seed) * u;
    let b = hash(ix, iz + 1, seed) * (1.0 - u) + hash(ix + 1, iz + 1, seed) * u;
    (a * (1.0 - v) + b * v) * 2.0 - 1.0
}

pub fn fbm(x: f32, z: f32, octaves: u32, seed: u32) -> f32 {
    let (mut sum, mut amp, mut f) = (0.0, 0.5, 1.0);
    for o in 0..octaves {
        sum += amp * noise(x * f, z * f, seed.wrapping_add(o * 101));
        amp *= 0.5;
        f *= 2.03;
    }
    sum
}

/// Copied when it changes while a search in the background still reads it, hence the shared layers.
#[derive(Clone)]
pub struct Terrain {
    pub size: f32,
    pub n: usize, // cells per side; heights are (n + 1)^2
    pub h: Shared<Vec<f32>>,
    pub blocked: Shared<Vec<bool>>,
    /// What a step from every cell to each of its eight neighbours costs, SHUT or OUTSIDE. All flow fields share it.
    pub paths: [Shared<Vec<u8>>; 3],
    /// Cells of the roads, see land/roads.rs.
    pub road: Shared<Vec<bool>>,
    /// Round obstacles (x, z, radius) by cell, see `add_trunk`.
    pub trunks: Shared<Vec<Vec<[f32; 3]>>>,
    /// Trunks and crowns that stop arrows, as the trees are drawn.
    pub woods: Shared<woods::Woods>,
    /// Cells under walls and houses.
    pub built: Shared<Vec<bool>>,
    pub works: Works,
    /// Who cannot stand on a cell, one bit per `wild::Climber`.
    pub closed: Shared<Vec<u8>>,
    pub wild: Wild,
    /// Camps and throwing engines of besiegers stay this far from the castle's middle (a shore), 0: as near as they like.
    pub stand: f32,
}

/// Level ground around the middle of a castle, for the city and for the siege lines.
const CASTLE_GROUND: f32 = 430.0;

/// Where a castle stands: middle, quarter turns of its front from +z, layout, owning team.
struct Site {
    at: (f32, f32),
    yaw: u32,
    plan: Plan,
    owner: u8,
    race: u32,
}

/// A battlefield with its key places.
#[derive(Clone)]
pub struct Map {
    pub terrain: Terrain,
    pub bases: [(f32, f32); 2],
    pub flags: Vec<(f32, f32)>,
    /// Owner of each castle.
    pub owners: Vec<u8>,
}

fn step(a: f32, b: f32, x: f32) -> f32 {
    let t = ((x - a) / (b - a)).clamp(0.0, 1.0);
    t * t * (3.0 - 2.0 * t)
}

fn mix(a: f32, b: f32, t: f32) -> f32 {
    a + (b - a) * t
}

/// Noise that is equal at (u, v) and (-u, -v), so both teams get the same land.
fn even(u: f32, v: f32, scale: f32, octaves: u32, seed: u32) -> f32 {
    0.75 * (fbm(u / scale, v / scale, octaves, seed) + fbm(-u / scale, -v / scale, octaves, seed))
}

/// Distance from the centre of a map with half size 1, square with round corners.
fn rim(u: f32, v: f32, half: f32) -> f32 {
    ((u / half).powi(4) + (v / half).powi(4)).powf(0.25)
}

/// A river running along v. `side` gives its u at each v; it passes the centre.
struct River {
    bend: f32,
    wave: f32,
    twist: f32,
    /// Half the distance between the two arms around the middle island, 0 for none.
    split: f32,
    width: f32,
    /// v of the bridges (used on both sides of the middle).
    fords: Vec<f32>,
    /// Height of the canyon between the bridges, 0 for none.
    gorge: f32,
}

impl River {
    fn side(&self, v: f32) -> f32 {
        self.bend * ((v / self.wave).sin() + self.twist * (v / self.wave * 2.3).sin())
    }

    /// Distance of both arms from the river's middle line at `v`.
    fn arms(&self, v: f32) -> f32 {
        self.split * (1.0 - step(self.split * 0.2, self.split * 2.7 + 0.1, v.abs()))
    }

    /// Cuts the river into land of height `y`.
    fn carve(&self, u: f32, v: f32, y: f32) -> f32 {
        let off = u - self.side(v);
        // The slant makes distances fair where the river runs diagonally.
        let turn = (self.side(v + 2.0) - self.side(v - 2.0) + (self.arms(v + 2.0) - self.arms(v - 2.0)) * off.signum()) / 4.0;
        let d = (off.abs() - self.arms(v)).abs() / (1.0 + turn * turn).sqrt();
        let w = self.width;
        // Everywhere shallow enough to wade.
        let bank = mix(-1.15, 1.6, step(w * 0.45, w * 1.35, d));
        // Between the bridges the land rises to a canyon with steep walls.
        let g = if self.gorge > 0.0 { self.wild(v) } else { 0.0 };
        let rough = even(u, v, 34.0, 3, 21);
        let rim = y.max(1.6) + self.gorge * g * (1.0 - step(40.0, 40.0 + 6.0 * self.gorge, d)) * (0.85 + 0.6 * rough);
        let from = mix(w * 1.1, w * 1.35 + 9.0 + 12.0 * rough, g);
        // Low meadows near the water elsewhere, also through the hills at the rim. Half way up the canyon wall runs a ledge.
        let low = mix(bank, rim, step(from, from + mix(34.0 + y.max(0.0), 7.0, g), d) * mix(1.0, 0.6, g));
        mix(low, rim, step(from + 11.0, from + 17.0, d) * g)
    }

    /// 1 where the river runs through its canyon.
    fn wild(&self, v: f32) -> f32 {
        self.fords.iter().map(|f| step(55.0, 105.0, (v.abs() - f).abs())).fold(1.0, f32::min)
    }

    /// A high bridge from rim to rim of the canyon at `v` and its mirror: a second way across, between the fords.
    fn high(&self, v: f32) -> [(f32, f32, f32); 2] {
        [v, -v].map(|v| {
            let mid = self.side(v);
            (mid, v, self.width * 1.35 + 20.0 + 12.0 * even(mid, v, 34.0, 3, 21))
        })
    }

    /// Bridges over all arms: middle, half length.
    fn spans(&self) -> Vec<(f32, f32, f32)> {
        let all = self.fords.iter().flat_map(|f| if *f == 0.0 { vec![0.0] } else { vec![-f, *f] });
        all.flat_map(|v| {
            let (mid, arm, half) = (self.side(v), self.arms(v), self.width * 1.35 + 7.0);
            if arm > half { vec![(mid - arm, v, half), (mid + arm, v, half)] } else { vec![(mid, v, half + arm)] }
        }).collect()
    }
}

/// Mountains with sharp crests, 0 to 1.
fn crests(u: f32, v: f32, scale: f32, seed: u32) -> f32 {
    (1.0 - (even(u, v, scale, 4, seed) * 2.4).abs()).max(0.0).powi(2)
}

/// What is set into the land once its hills are made. Places are relative to the centre.
#[derive(Default)]
struct Nature {
    fins: Vec<Fin>,
    /// Middle and half length of each bridge, and its width in cells.
    spans: Vec<(f32, f32, f32)>,
    lanes: i32,
    /// Watchtowers with the quarter turns of their doors.
    towers: Vec<(f32, f32, u32)>,
    /// Where to start looking for a cliff, and in which direction.
    falls: Vec<((f32, f32), (f32, f32))>,
    /// Caves through rock that the land itself has: middle, direction, half length.
    tunnels: Vec<((f32, f32), (f32, f32), f32)>,
    /// Reshapes the land after the castle is founded: (u, v, height, level of the first castle).
    shape: Option<Shape>,
    stand: f32,
}

type Shape = Box<dyn Fn(f32, f32, f32, f32) -> f32>;

fn fin(from: (f32, f32), to: (f32, f32), part: f32, thick: f32, half: f32, height: f32) -> Fin {
    Fin { from, to, part, thick, half, height }
}

/// The same rock for the other team.
fn both(f: Fin) -> [Fin; 2] {
    let o = |p: (f32, f32)| (-p.0, -p.1);
    [fin(o(f.from), o(f.to), f.part, f.thick, f.half, f.height), f]
}

impl Map {
    pub fn load(id: &str, seed: u32) -> Self {
        Self::of(id, seed, [0; 2])
    }

    /// The tests ask for the same few lands again and again: the last ones are kept for all of them.
    #[cfg(test)]
    pub fn of(id: &str, seed: u32, races: [u32; 2]) -> Self {
        use std::sync::{Arc, Mutex, OnceLock};
        type Kept = ((String, u32, [u32; 2]), Arc<OnceLock<Map>>);
        static KEPT: Mutex<Vec<Kept>> = Mutex::new(vec![]);
        let key = (id.to_string(), seed, races);
        let map = {
            let mut kept = KEPT.lock().unwrap();
            let one = kept.iter().position(|k| k.0 == key).map(|k| kept.remove(k)).unwrap_or_else(|| (key, Default::default()));
            kept.push(one.clone());
            if kept.len() > 16 { kept.remove(0); }
            one.1
        };
        let mut map = map.get_or_init(|| Self::make(id, seed, races)).clone();
        map.terrain.part_from_copies();
        map
    }

    #[cfg(not(test))]
    pub fn of(id: &str, seed: u32, races: [u32; 2]) -> Self {
        Self::make(id, seed, races)
    }

    /// `races` of both teams (0 Human, 1 Elf, 2 Necropolis) decide what their castles look like.
    pub fn make(id: &str, seed: u32, races: [u32; 2]) -> Self {
        // The same castle with the player inside.
        let held = |mut m: Self| {
            m.bases.swap(0, 1);
            m.owners = vec![0];
            m
        };
        match id {
            "L02" => Self::twin_hills(seed),
            "L03" => Self::border_castle(seed, races[1]),
            "L03D" => held(Self::border_castle(seed, races[0])),
            "L04" => Self::two_kingdoms(seed, races),
            "L05" => Self::mountain_fortress(seed, races[1]),
            "L05D" => held(Self::mountain_fortress(seed, races[0])),
            "L06" => Self::lake_castle(seed, races[1]),
            "L06D" => held(Self::lake_castle(seed, races[0])),
            "L07" => Self::narrows(seed),
            "L08" => Self::drowned_marsh(seed),
            "L09" => Self::great_steppe(seed),
            "L10" => Self::old_forest(seed),
            _ => Self::green_valley(seed),
        }
    }

    /// `places` are relative to the centre; `land` gives the height there.
    fn build(size: f32, bases: [(f32, f32); 2], flags: Vec<(f32, f32)>, castles: Vec<Site>, nature: Nature, seed: u32, land: impl Fn(f32, f32) -> f32 + Sync) -> Self {
        let (c, n) = (size / 2.0, (size / CELL) as usize);
        let w = n + 1;
        let mut h = vec![0.0; w * w];
        std::thread::scope(|s| {
            for (k, part) in h.chunks_mut(w * w.div_ceil(8)).enumerate() {
                let land = &land;
                s.spawn(move || {
                    for (i, h) in part.iter_mut().enumerate() {
                        let i = i + k * w * w.div_ceil(8);
                        *h = land((i % w) as f32 * CELL - c, (i / w) as f32 * CELL - c);
                    }
                });
            }
        });
        let mut terrain = Terrain { size, n, h: h.into(), blocked: Default::default(), paths: Default::default(), road: Default::default(), trunks: vec![vec![]; n * n].into(), woods: Default::default(), built: vec![false; n * n].into(), works: Works::default(), closed: Default::default(), wild: Wild::default(), stand: 0.0 };
        let own = |p: &(f32, f32)| castles.iter().any(|s| s.at == *p);
        let flats: Vec<_> = (bases.iter().filter(|b| !own(b)).map(|b| (b.0, b.1, 34.0)))
            .chain(flags.iter().filter(|f| !own(f)).map(|f| (f.0, f.1, 19.0)))
            .map(|(x, z, r)| (x + c, z + c, r, r * 0.35 + 6.0))
            .chain(castles.iter().map(|s| (s.at.0 + c, s.at.1 + c, CASTLE_GROUND, 110.0)))
            .collect();
        // Levels are read before any change, so mirrored places stay equal.
        let level: Vec<f32> = flats.iter().map(|f| terrain.height(f.0, f.1).max(2.6)).collect();
        for (i, h) in terrain.h.iter_mut().enumerate() {
            let (x, z) = ((i % w) as f32 * CELL, (i / w) as f32 * CELL);
            for (f, l) in flats.iter().zip(&level) {
                let d = (x - f.0).hypot(z - f.1);
                *h = mix(*l, *h, step(f.2, f.2 + f.3, d));
            }
        }
        for f in &nature.fins {
            let o = |p: (f32, f32)| (p.0 + c, p.1 + c);
            Fin { from: o(f.from), to: o(f.to), ..*f }.raise(&mut terrain, seed ^ 31);
        }
        for ((x, z), dir) in &nature.falls {
            let at = |k: i32| (x + c + dir.0 * 2.0 * k as f32, z + c + dir.1 * 2.0 * k as f32);
            let edge = (0..90).find(|k| { let (p, q) = (at(*k), at(k + 3)); terrain.height(p.0, p.1) - terrain.height(q.0, q.1) > 5.0 });
            if let Some(k) = edge {
                terrain.cascade(at(k), *dir, 7.0, 60.0);
            }
        }
        for (x, z, half) in &nature.spans {
            terrain.span(x + c, z + c, *half, nature.lanes);
        }
        for (x, z, yaw) in &nature.towers {
            terrain.watchtower(x + c, z + c, *yaw);
        }
        // Banks and rocks may have reached into the level places.
        let relevel = |h: &mut [f32]| for (i, h) in h.iter_mut().enumerate() {
            let (x, z) = ((i % w) as f32 * CELL, (i / w) as f32 * CELL);
            for (f, l) in flats.iter().zip(&level).filter(|f| f.0.2 < 100.0) {
                *h = mix(*l, *h, step(f.2 - 1.0, f.2 + 9.0, (x - f.0).hypot(z - f.1)));
            }
        };
        relevel(&mut terrain.h);
        let courts: Vec<_> = castles.iter().map(|s| (s.at, castle::found(&mut terrain, (s.at.0 + c, s.at.1 + c), s.yaw, s.race, s.plan, seed))).collect();
        terrain.stand = nature.stand;
        if let Some(shape) = &nature.shape {
            let top = terrain.works.castles.first().map_or(0.0, |k| k.level);
            for (i, h) in terrain.h.iter_mut().enumerate() {
                *h = shape((i % w) as f32 * CELL - c, (i / w) as f32 * CELL - c, *h, top);
            }
            relevel(&mut terrain.h);
        }
        for ((x, z), dir, reach) in &nature.tunnels {
            terrain.tunnel((x + c, z + c), *dir, *reach);
        }
        terrain.settle_wild();
        let home = flats.iter().find(|f| f.2 < 100.0).map_or((c, c), |f| (f.0, f.1));
        terrain.drain(home);
        terrain.rebuild_blocked();
        castle::finish(&mut terrain);
        terrain.crags(seed ^ 53);
        terrain.rebuild_blocked();
        terrain.drain(home); // the new ridges leave no hole to fall into
        terrain.rebuild_blocked();
        // A base or flag named after a castle lies in its inner court.
        let at = |p: (f32, f32)| courts.iter().find(|k| k.0 == p).map_or((p.0 + c, p.1 + c), |k| k.1);
        let keep: Vec<_> = flats.iter().map(|f| (f.0, f.1, if f.2 > 100.0 { 330.0 } else { f.2 + 8.0 })).collect();
        terrain.wild.grass = (0..n * n).map(|i| {
            let (x, z) = ((i % n) as f32 * CELL + 2.0, (i / n) as f32 * CELL + 2.0);
            let (y, k) = (terrain.h[i / n * w + i % n], i / n * w + i % n);
            let flat = [terrain.h[k + 1], terrain.h[k + w], terrain.h[k + w + 1]].iter().all(|o| (o - y).abs() < 1.4);
            flat && y > 2.2 && !terrain.blocked[i] && even(x - c, z - c, 58.0, 3, seed ^ 77) > 0.13
                && keep.iter().all(|f| (x - f.0).hypot(z - f.1) > f.2) && terrain.wild.towers.iter().all(|t| (t.at.0 - x).hypot(t.at.1 - z) > 16.0)
        }).collect();
        Map {
            terrain,
            bases: bases.map(at),
            flags: flags.into_iter().map(at).collect(),
            owners: castles.iter().map(|s| s.owner).collect(),
        }
    }

    /// Green valley under steep mountains. The river splits around an island with the middle flag and leaves through two gorges.
    fn green_valley(seed: u32) -> Self {
        let r = |k: i32| hash(k, 77, seed);
        let flip = if r(0) < 0.5 { -1.0 } else { 1.0 };
        let ford = 118.0 + 14.0 * r(1);
        let river = River {
            bend: flip * (12.0 + 12.0 * r(2)),
            wave: 52.0 + 14.0 * r(3),
            twist: 0.35 * r(4),
            split: 37.0,
            width: 10.0,
            fords: vec![0.0, ford],
            gorge: 26.0,
        };
        let near = river.side(-ford) + if r(5) < 0.5 { -52.0 } else { 52.0 };
        let (base, far) = ((-164.0, 0.0), (-near, ford));
        let v = ford + 82.0;
        let nature = Nature {
            fins: both(fin(base, far, 0.5, 23.0, 40.0, 30.0)).into(),
            spans: river.spans(),
            lanes: 3,
            towers: vec![(-104.0, -76.0, 1), (104.0, 76.0, 3)],
            falls: vec![((river.side(v) + 78.0, v), (-1.0, 0.0)), ((river.side(-v) - 78.0, -v), (1.0, 0.0))],
            ..Default::default()
        };
        Self::build(512.0, [base, (164.0, 0.0)], vec![(0.0, 0.0), (near, -ford), far], vec![], nature, seed, |u, v| {
            let hills = step(0.80, 1.04, rim(u, v, 256.0) + 0.09 * even(u, v, 70.0, 2, seed ^ 5));
            let y = 6.0 + 9.0 * even(u, v, 90.0, 3, seed) + hills * (46.0 + 40.0 * crests(u, v, 90.0, seed ^ 7) + 24.0 * even(u, v, 60.0, 4, seed ^ 8));
            river.carve(u, v, y)
        })
    }

    /// An island of white cliffs: two table mountains with a flag on each, steep to the sea, with ramps to the saddle between them.
    fn twin_hills(seed: u32) -> Self {
        let r = |k: i32| hash(k, 78, seed);
        let (hx, hz) = (60.0 * (r(0) - 0.5), 122.0 + 10.0 * r(1));
        let height = 44.0 + 8.0 * r(2);
        let nature = Nature {
            fins: both(fin((-196.0, 0.0), (0.0, 0.0), 0.5, 24.0, 38.0, 28.0)).into(),
            towers: vec![(-165.0, 118.0, 1), (165.0, -118.0, 3)],
            falls: vec![((hx + 20.0, -hz), (0.0, -1.0)), ((-hx - 20.0, hz), (0.0, 1.0))],
            ..Default::default()
        };
        Self::build(600.0, [(-196.0, 0.0), (196.0, 0.0)], vec![(0.0, 0.0), (hx, -hz), (-hx, hz)], vec![], nature, seed, |u, v| {
            let coast = 1.0 - step(0.78, 0.86, rim(u, v, 300.0) + 0.16 * even(u, v, 90.0, 3, seed ^ 5));
            // Both hills are the same, seen from the other side.
            let (x, z) = if v < 0.0 { (u - hx, -v - hz) } else { (-u - hx, v - hz) };
            let d = x.hypot(z);
            let rough = even(u, v, 40.0, 3, seed ^ 9);
            let sea = step(-0.25, 0.35, z / d.max(1.0) + 0.5 * even(u, v, 110.0, 2, seed ^ 4));
            let wall = 0.62 * (1.0 - step(60.0, 67.0, d + 14.0 * rough)) + 0.38 * (1.0 - step(44.0, 50.0, d + 14.0 * rough));
            let hill = height * mix(1.0 - step(22.0, 132.0, d + 8.0 * rough), wall, sea);
            let y = 5.0 + 6.0 * even(u, v, 80.0, 3, seed) + hill;
            mix(-1.1, y.max(1.8), coast)
        })
    }

    /// Dry canyon land: the attackers' camp, a border river deep between red walls, mountains with caves around the middle, castle ground on the right.
    fn border_castle(seed: u32, race: u32) -> Self {
        let r = |k: i32| hash(k, 79, seed);
        let river = River { bend: 26.0 + 20.0 * r(0), wave: 90.0 + 20.0 * r(1), twist: 0.3 * r(2), split: 0.0, width: 14.0, fords: vec![0.0, 330.0, 660.0, 1000.0], gorge: 34.0 };
        let castle = (650.0, 0.0);
        let side = 560.0 + 80.0 * r(3);
        let shift = |s: Vec<(f32, f32, f32)>| s.into_iter().map(|q| (q.0 - 240.0, q.1, q.2)).collect();
        let nature = Nature {
            fins: vec![fin((60.0, 0.0), (0.0, -side), 0.48, 62.0, 105.0, 74.0), fin((60.0, 0.0), (0.0, side), 0.48, 62.0, 105.0, 74.0), fin((-480.0, 0.0), (-240.0, -330.0), 0.5, 34.0, 70.0, 42.0)],
            spans: shift(river.spans()), // no high bridge here: the rims lead nowhere, men stood there for ever
            lanes: 5,
            towers: vec![(-500.0, 330.0, 1), (70.0, -135.0, 0), (60.0, 470.0, 2)],
            falls: [-500.0, -165.0, 165.0, 500.0].iter().enumerate().map(|(k, v)| { let s = if k % 2 == 0 { 1.0 } else { -1.0 }; ((river.side(*v) - 240.0 + 95.0 * s, *v), (-s, 0.0)) }).collect(),
            ..Default::default()
        };
        Self::build(
            3072.0,
            [(-480.0, 0.0), castle],
            vec![(60.0, 0.0), (0.0, -side), (0.0, side), castle],
            vec![Site { at: castle, yaw: 3, plan: castle::BORDER, owner: 1, race }],
            nature,
            seed,
            |u, v| {
                let hills = step(0.72, 0.98, rim(u, v, 1536.0) + 0.09 * even(u, v, 200.0, 3, seed ^ 5));
                let y = 8.0 + 20.0 * even(u, v, 210.0, 5, seed) + hills * (70.0 + 110.0 * crests(u, v, 260.0, seed ^ 7) + 50.0 * even(u, v, 110.0, 4, seed ^ 8));
                // Table mountains stand about in the open.
                let table = step(0.21, 0.25, even(u, v, 150.0, 3, seed ^ 12)) * (1.0 - hills) * [(-480.0, 0.0), (60.0, 0.0), (0.0, -side), (0.0, side)].iter().map(|f: &(f32, f32)| step(110.0, 190.0, (u - f.0).hypot(v - f.1))).fold(step(40.0, 110.0, v.abs()), f32::min);
                river.carve(u + 240.0, v, y.max(2.4) + 34.0 * table)
            },
        )
    }

    /// Two castle grounds far apart, a long border river in its canyon and a dark range on both sides of it, with passes at the bridges and caves.
    fn two_kingdoms(seed: u32, races: [u32; 2]) -> Self {
        let r = |k: i32| hash(k, 80, seed);
        let river = River {
            bend: (if r(0) < 0.5 { -1.0 } else { 1.0 }) * (40.0 + 24.0 * r(1)),
            wave: 150.0 + 40.0 * r(2),
            twist: 0.3 * r(3),
            split: 46.0,
            width: 15.0,
            fords: vec![0.0, 370.0, 740.0, 1100.0],
            gorge: 30.0,
        };
        let (a, b) = (260.0 + 30.0 * r(4), 640.0 + 60.0 * r(5));
        let bases = [(-860.0, 0.0), (860.0, 0.0)];
        let fall = |v: f32, s: f32| [((river.side(v) + 100.0 * s, v), (-s, 0.0)), ((river.side(-v) - 100.0 * s, -v), (s, 0.0))];
        let spans = [river.spans(), river.high(130.0).into(), river.high(495.0).into()].concat();
        let nature = Nature {
            fins: both(fin((-265.0, 0.0), (-a, -b), 0.31, 72.0, 82.0, 92.0)).into_iter().chain(both(fin((-265.0, 0.0), (-a * 0.95, b), 0.31, 72.0, 82.0, 92.0))).collect(),
            spans,
            lanes: 5,
            towers: vec![(-235.0, 62.0, 1), (235.0, -62.0, 3), (-230.0, -430.0, 0), (230.0, 430.0, 2)],
            falls: [fall(185.0, 1.0), fall(555.0, -1.0), fall(920.0, 1.0)].concat(),
            ..Default::default()
        };
        Self::build(
            3072.0,
            bases,
            vec![(0.0, 0.0), (-a, -b), (a, b), (-a * 0.95, b), (a * 0.95, -b), bases[0], bases[1]], // the last two are the keeps
            vec![Site { at: bases[0], yaw: 1, plan: castle::CAPITAL, owner: 0, race: races[0] }, Site { at: bases[1], yaw: 3, plan: castle::CAPITAL, owner: 1, race: races[1] }],
            nature,
            seed,
            |u, v| {
                let hills = step(0.80, 1.0, rim(u, v, 1536.0) + 0.08 * even(u, v, 240.0, 3, seed ^ 5));
                let ridge = crests(u, v, 330.0, seed ^ 11) * step(120.0, 260.0, v.abs());
                let y = 9.0 + 18.0 * even(u, v, 240.0, 5, seed) + 52.0 * ridge + hills * (90.0 + 130.0 * crests(u, v, 300.0, seed ^ 7) + 60.0 * even(u, v, 130.0, 5, seed ^ 8));
                river.carve(u, v, y)
            },
        )
    }
}

impl Terrain {
    /// Rolling hills, border mountains and one river crossing the map with fords.
    pub fn generate(size: f32, seed: u32) -> Self {
        let n = (size / CELL) as usize;
        let mut h = vec![0.0; (n + 1) * (n + 1)];
        for iz in 0..=n {
            for ix in 0..=n {
                let (x, z) = (ix as f32 * CELL, iz as f32 * CELL);
                let mut y = 9.0 + 34.0 * fbm(x / 420.0, z / 420.0, 5, seed);
                y = if y < 3.0 { 3.0 + (y - 3.0) * 0.1 } else { y };
                let edge = x.min(z).min(size - x).min(size - z) / (size * 0.12);
                if edge < 1.0 {
                    let r = 1.0 - edge;
                    y += r * r * (90.0 + 60.0 * fbm(x / 120.0, z / 120.0, 4, seed ^ 7));
                }
                let rx = size * 0.3 + 90.0 * fbm(z / 500.0, 3.7, 3, seed ^ 99);
                let d = (x - rx).abs();
                if d < 45.0 {
                    let ford = (z / size * 5.0 * std::f32::consts::PI).sin().abs() < 0.22;
                    let bed = if ford { -0.5 } else { -4.0 };
                    let t = ((d - 14.0) / 31.0).clamp(0.0, 1.0);
                    let t = t * t * (3.0 - 2.0 * t);
                    y = bed * (1.0 - t) + y * t;
                }
                h[iz * (n + 1) + ix] = y;
            }
        }
        let mut t = Terrain { size, n, h: h.into(), blocked: Default::default(), paths: Default::default(), road: Default::default(), trunks: vec![vec![]; n * n].into(), woods: Default::default(), built: vec![false; n * n].into(), works: Works::default(), closed: Default::default(), wild: Wild::default(), stand: 0.0 };
        t.rebuild_blocked();
        t
    }

    /// Levels a disc and blends it into the land around it.
    pub fn flatten(&mut self, p: (f32, f32), r: f32) {
        let level = self.height(p.0, p.1).max(4.0);
        let w = self.n + 1;
        for i in 0..self.h.len() {
            let d = (((i % w) as f32 * CELL - p.0).hypot((i / w) as f32 * CELL - p.1) - r) / r;
            let t = d.clamp(0.0, 1.0);
            let t = t * t * (3.0 - 2.0 * t);
            self.h[i] = level * (1.0 - t) + self.h[i] * t;
        }
    }

    pub fn add_trunk(&mut self, x: f32, z: f32, r: f32) {
        let c = self.cell(x, z);
        self.trunks[c].push([x, z, r]);
    }

    /// Pushes a man out of round obstacles.
    pub fn trunks_push(&self, p: &mut [f32; 3]) {
        let (c, n) = (self.cell(p[0], p[2]) as i32, self.n as i32);
        for k in [0, 1, -1, n, -n, n + 1, n - 1, 1 - n, -1 - n] {
            for t in self.trunks.get((c + k) as usize).into_iter().flatten() {
                let (dx, dz) = (p[0] - t[0], p[2] - t[1]);
                let (l, min) = (dx.hypot(dz).max(0.01), t[2] + 0.35);
                if l < min {
                    p[0] = t[0] + dx / l * min;
                    p[2] = t[1] + dz / l * min;
                }
            }
        }
    }

    /// Do trees and rocks stand close about that place?
    pub fn woody(&self, x: f32, z: f32) -> bool {
        let (c, n) = (self.cell(x, z) as i32, self.n as i32);
        [0, 1, -1, n, -n, n + 1, n - 1, 1 - n, -1 - n].iter().map(|k| self.trunks.get((c + k) as usize).map_or(0, |t| t.len())).sum::<usize>() >= 3
    }

    /// Direction for a man who goes by `d`, led around the next round obstacle on the side that is open.
    pub fn around(&self, p: &[f32; 3], d: [f32; 2]) -> [f32; 2] {
        let (c, n) = (self.cell(p[0], p[2]) as i32, self.n as i32);
        for k in [0, 1, -1, n, -n, n + 1, n - 1, 1 - n, -1 - n] {
            for t in self.trunks.get((c + k) as usize).into_iter().flatten() {
                let (x, z) = (t[0] - p[0], t[1] - p[2]);
                let (ahead, side) = (x * d[0] + z * d[1], x * d[1] - z * d[0]);
                if ahead > 0.0 && ahead < t[2] + 1.6 && side.abs() < t[2] + 0.4 {
                    // `side` > 0: it stands to the left of (d.z, -d.x), so he goes the other way, if there is room.
                    let to = |s: f32| (t[0] + d[1] * s * (t[2] + 0.7), t[1] - d[0] * s * (t[2] + 0.7));
                    let s = if side > 0.0 { -1.0 } else { 1.0 };
                    let s = if self.is_blocked(to(s).0, to(s).1) { -s } else { s };
                    let (x, z) = (to(s).0 - p[0], to(s).1 - p[2]);
                    let l = x.hypot(z).max(0.1);
                    return [x / l, z / l];
                }
            }
        }
        d
    }

    pub fn rebuild_blocked(&mut self) {
        self.find_blocked();
        self.repath();
    }

    /// The costs of the ways anew, once the cells are known.
    pub(super) fn repath(&mut self) {
        if self.closed.is_empty() {
            return;
        }
        let t = &*self;
        self.paths = std::thread::scope(|s| [Climber::Man, Climber::Horse, Climber::Beast].map(|class| s.spawn(move || t.costs(class))).map(|h| h.join().unwrap().into()));
    }

    /// The same as `rebuild_blocked` when only something between `x` and `z` changed: a fallen span costs its own cells, not the whole map.
    pub(super) fn rebuild_within(&mut self, x: [f32; 2], z: [f32; 2]) {
        if self.closed.is_empty() {
            return self.rebuild_blocked();
        }
        let n = self.n;
        let cells = |r: [f32; 2], more: usize| ((r[0].max(0.0) / CELL) as usize).saturating_sub(more)..((r[1].max(0.0) / CELL) as usize + more + 1).min(n);
        let new: Vec<_> = cells(z, 3).flat_map(|cz| cells(x, 3).map(move |cx| cz * n + cx)).map(|c| (c, self.closed_at(c))).collect();
        let (blocked, closed) = (&mut *self.blocked, &mut *self.closed);
        for (c, b) in new {
            (blocked[c], closed[c]) = b;
        }
        // One cell more: the steps into the changed cells.
        for (k, class) in [Climber::Man, Climber::Horse, Climber::Beast].into_iter().enumerate() {
            let new: Vec<_> = cells(z, 5).flat_map(|cz| cells(x, 5).map(move |cx| cz * n + cx)).map(|c| (c, self.costs_at(c, class))).collect();
            let paths = &mut *self.paths[k];
            for (c, steps) in new {
                paths[c * 8..c * 8 + 8].copy_from_slice(&steps);
            }
        }
    }

    /// Only which cells are closed, without the costs of the ways.
    fn find_blocked(&mut self) {
        let (blocked, closed): (Vec<bool>, Vec<u8>) = (0..self.n * self.n).map(|i| self.closed_at(i)).unzip();
        (self.blocked, self.closed) = (blocked.into(), closed.into());
    }

    fn closed_at(&self, i: usize) -> (bool, u8) {
        let w = self.n + 1;
        if self.built[i] {
            return (true, 7);
        }
        if let Some(b) = self.wild_blocks(i) {
            return b;
        }
        let k = (i / self.n) * w + i % self.n;
        let c = [self.h[k], self.h[k + 1], self.h[k + w], self.h[k + w + 1]];
        let lo = c.iter().cloned().fold(f32::MAX, f32::min);
        if c.iter().all(|y| *y < DEEP) {
            return (true, 7);
        }
        let slope = (c.iter().cloned().fold(f32::MIN, f32::max) - lo) / CELL;
        let shut = [0u8, 7, 10].iter().enumerate().map(|(b, kind)| ((slope > Self::steep(*kind)) as u8) << b).sum::<u8>();
        (shut & 1 != 0, shut)
    }

    /// What every step between neighbours costs, for the search of ways.
    fn costs(&self, class: Climber) -> Vec<u8> {
        (0..self.n * self.n).flat_map(|c| self.costs_at(c, class)).collect()
    }

    fn costs_at(&self, c: usize, class: Climber) -> [u8; 8] {
        let n = self.n as i32;
        let shut = |x: i32, z: i32| self.closed[(z * n + x) as usize] & class.bit() != 0;
        let (cx, cz) = (c as i32 % n, c as i32 / n);
        NEIGHBOURS.map(|(dx, dz)| {
            let (x, z) = (cx + dx, cz + dz);
            if x < 0 || z < 0 || x >= n || z >= n {
                OUTSIDE
            } else if shut(x, z) || dx * dz != 0 && (shut(x, cz) || shut(cx, z)) {
                SHUT // never cut a blocked corner
            } else {
                self.toll((z * n + x) as usize, c, class).map_or(SHUT, |t| {
                    let step = if dx * dz != 0 { 14 } else { 10 };
                    let paved = self.road.get(c) == Some(&true) && self.road.get((z * n + x) as usize) == Some(&true);
                    (if paved { step * 2 / 3 } else { step } + t).min(253) as u8
                })
            }
        })
    }

    pub fn height(&self, x: f32, z: f32) -> f32 {
        self.floor_of(self.cell(x, z), x, z, self.hill(x, z))
    }

    /// The land as it was before caves, bridges and towers.
    pub fn hill(&self, x: f32, z: f32) -> f32 {
        let m = self.n as f32 - 0.001;
        let (fx, fz) = ((x / CELL).clamp(0.0, m), (z / CELL).clamp(0.0, m));
        let (ix, iz) = (fx as usize, fz as usize);
        let (u, v) = (fx - ix as f32, fz - iz as f32);
        let w = self.n + 1;
        let k = iz * w + ix;
        let a = self.h[k] * (1.0 - u) + self.h[k + 1] * u;
        let b = self.h[k + w] * (1.0 - u) + self.h[k + w + 1] * u;
        a * (1.0 - v) + b * v
    }

    pub fn cell(&self, x: f32, z: f32) -> usize {
        let c = |v: f32| ((v / CELL).max(0.0) as usize).min(self.n - 1);
        c(z) * self.n + c(x)
    }

    /// Does masonry stand on this place?
    pub fn walled(&self, x: f32, z: f32) -> bool {
        self.built[self.cell(x, z)]
    }

    pub fn is_blocked(&self, x: f32, z: f32) -> bool {
        x < 1.0 || z < 1.0 || x > self.size - 1.0 || z > self.size - 1.0 || self.blocked[self.cell(x, z)]
    }
}

pub const SHUT: u8 = 254;
pub const OUTSIDE: u8 = 255;
/// Direction code back from a neighbour.
pub const BACK: [u8; 8] = [2, 1, 4, 3, 8, 7, 6, 5];
pub const NEIGHBOURS: [(i32, i32); 8] = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)];

/// For tests: the same for each of many lands, four at a time. A failure in one fails the test.
#[cfg(test)]
pub fn each<T: Sync>(all: &[T], work: impl Fn(&T) + Sync) {
    let next = std::sync::atomic::AtomicUsize::new(0);
    std::thread::scope(|s| for _ in 0..4 {
        s.spawn(|| while let Some(one) = all.get(next.fetch_add(1, std::sync::atomic::Ordering::Relaxed)) { work(one) });
    });
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Length of the way a unit takes along the flow field, None if there is no way.
    fn way(t: &Terrain, from: (f32, f32), to: (f32, f32)) -> Option<f32> {
        let flow = t.flow_field(to, f32::MAX).ground;
        let (mut c, goal, mut len) = (t.cell(from.0, from.1), t.cell(to.0, to.1), 0.0);
        while c != goal {
            if flow[c] > 8 { // over the stairs of his castle
                return Some(len + ((c % t.n) as f32 * CELL - to.0).hypot((c / t.n) as f32 * CELL - to.1));
            }
            let (dx, dz) = NEIGHBOURS[(flow[c] as usize).checked_sub(1)?];
            c = (c as i32 + dx + dz * t.n as i32) as usize;
            len += CELL * (dx as f32).hypot(dz as f32);
        }
        Some(len)
    }

    /// Is there another way once the middle of the first one is closed?
    fn second(t: &Terrain, from: (f32, f32), to: (f32, f32), name: &str) {
        let flow = t.flow_field(to, f32::MAX).ground;
        let (mut c, goal, mut line) = (t.cell(from.0, from.1), t.cell(to.0, to.1), vec![]);
        while c != goal && flow[c] >= 1 && flow[c] <= 8 {
            let (dx, dz) = NEIGHBOURS[flow[c] as usize - 1];
            c = (c as i32 + dx + dz * t.n as i32) as usize;
            line.push(c);
        }
        if line.len() < 30 || c != goal {
            return; // at home, or over stairs
        }
        let (mut o, m) = (t.clone(), line[line.len() / 2]);
        for i in 0..o.blocked.len() {
            if ((i % t.n) as f32 - (m % t.n) as f32).hypot((i / t.n) as f32 - (m / t.n) as f32) < 5.0 {
                o.blocked[i] = true;
                o.closed[i] = 7;
            }
        }
        assert!(o.flow_field(to, f32::MAX).ground[t.cell(from.0, from.1)] != 0, "{name}: only one way from {from:?} to {to:?}");
    }

    /// From the court of the castle to the middle flag every people walks about equally long.
    #[test]
    fn castles_are_left_in_equal_time() {
        each(&[3, 7, 11], |&seed| {
            let all = [0, 1, 2].map(|race| {
                let m = Map::of("L04", seed, [race; 2]);
                m.bases.map(|b| way(&m.terrain, b, m.flags[0]).unwrap())
            });
            println!("seed {seed}: {all:.0?}");
            let ends = all.iter().flatten().fold((f32::MAX, 0.0f32), |a, l| (a.0.min(*l), a.1.max(*l)));
            assert!(ends.1 < ends.0 * 1.1, "seed {seed}: {all:.0?}");
        });
    }

    /// The new castles, every people inside: camps for the besiegers, a way from each to the flag, engines on dry land.
    #[test]
    fn new_castles_can_be_stormed() {
        each(&["L05", "L06", "L05D", "L06D"], |&id| {
            for race in 0..3 {
                for seed in [3, 7] {
                    let m = Map::of(id, seed, [race; 2]);
                    let own = m.owners[0] as usize;
                    let castle = m.terrain.works.castles[0].clone();
                    let mut s = crate::sim::Sim::new(m.terrain, m.bases);
                    s.set_sides([race; 2], 1.0);
                    s.hold(&m.owners);
                    s.mode = if own == 1 { 5 } else { 4 };
                    s.start(&m.flags, [120, 120], &[1.0], [60, 60], 500.0);
                    let (camps, engines) = s.siege_places();
                    let t = &s.terrain;
                    for from in camps.iter().chain(&m.flags).chain([&m.bases[1 - own]]) {
                        assert!(way(t, *from, castle.flag).is_some(), "{id} {race} {seed}: no way from {from:?}");
                    }
                    println!("{id} race {race} seed {seed}: {} camps, engines {:?}", camps.len(), engines.iter().map(|e| (e.0, (e.1 - castle.centre.0).hypot(e.2 - castle.centre.1) as i32)).collect::<Vec<_>>());
                    assert!(camps.len() >= 3 && engines.len() == 4, "{id} {race} {seed}: {} camps, {} engines", camps.len(), engines.len());
                    for e in &engines {
                        assert!(t.height(e.1, e.2) > 0.0 && (t.stand == 0.0 || e.0 == 2 || (e.1 - castle.centre.0).hypot(e.2 - castle.centre.1) > t.stand - 80.0), "{id} {race} {seed}: {e:?}");
                    }
                }
            }
        });
    }

    #[test]
    fn maps_are_fair() {
        each(&["L04", "L03", "L10", "L09", "L08", "L07", "L06", "L05", "L02", "L01"], |&id| {
            let mut worst = 0.0f32;
            for seed in 0..if id >= "L03" { 6 - 3 * (id > "L04") as u32 } else { 24 } {
                let m = Map::load(id, seed);
                let t = &m.terrain;
                assert!(t.h == Map::make(id, seed, [0; 2]).terrain.h, "{id} {seed} differs");
                let court = |p: &(f32, f32)| t.works.castles.iter().any(|c| c.flag == *p);
                for (p, r) in m.bases.iter().map(|p| (p, if court(p) { 6.0 } else { 30.0f32 })).chain(m.flags.iter().map(|p| (p, if court(p) { 6.0 } else { 16.0 }))) {
                    let level = t.height(p.0, p.1);
                    for k in 0..200 {
                        let (a, d) = (k as f32 * 2.4, r * (k as f32 / 199.0).sqrt());
                        let (x, z) = (p.0 + a.cos() * d, p.1 + a.sin() * d);
                        assert!(!t.is_blocked(x, z), "{id} {seed} blocked at {p:?}");
                        let y = t.height(x, z);
                        assert!(y > 1.0 && (y - level).abs() < 1.0, "{id} {seed} wet or uneven at {p:?}: {y} {level}");
                    }
                }
                for w in &t.wild.caves {
                    let ends = [-1.0, 1.0].map(|s| (w.at.0 + w.dir.0 * (w.reach + 8.0) * s, w.at.1 + w.dir.1 * (w.reach + 8.0) * s));
                    let l = way(t, ends[0], ends[1]).unwrap_or_else(|| panic!("{id} {seed}: cave closed"));
                    assert!(l < 2.9 * (w.reach + 8.0), "{id} {seed}: nobody uses the cave, {l} for {}", w.reach * 2.0);
                }
                for f in &m.flags {
                    second(t, m.bases[0], *f, &format!("{id} {seed}"));
                    let d = m.bases.map(|b| way(t, b, *f).unwrap_or_else(|| panic!("{id} {seed}: no way {b:?} to {f:?}")));
                    if *f == m.flags[0] && !["L03", "L05", "L06"].contains(&id) {
                        worst = worst.max((d[0] - d[1]).abs() / d[0].min(d[1]));
                    }
                }
            }
            println!("{id}: worst difference to the middle flag {:.1}%", worst * 100.0);
            assert!(worst < 0.15, "{id} unfair: {worst}");
        });
    }
}
