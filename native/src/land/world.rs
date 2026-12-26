//! Terrain height map and navigation: seeded generation, blocked cells and flow fields.
use crate::land::castle::{self, Plan, Works};

pub const CELL: f32 = 4.0;
pub const WATER: f32 = 0.0;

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

#[derive(Clone)]
pub struct Terrain {
    pub size: f32,
    pub n: usize, // cells per side; heights are (n + 1)^2
    pub h: Vec<f32>,
    pub blocked: Vec<bool>,
    /// What a step from every cell to each of its eight neighbours costs, SHUT or OUTSIDE. All flow fields share it.
    pub paths: Vec<u8>,
    /// Round obstacles (x, z, radius) by cell, see `add_trunk`.
    pub trunks: Vec<Vec<[f32; 3]>>,
    /// Cells under walls and houses.
    pub built: Vec<bool>,
    pub works: Works,
}

/// Where a castle stands: middle, quarter turns of its front from +z, layout, owning team.
struct Site {
    at: (f32, f32),
    yaw: u32,
    plan: Plan,
    owner: u8,
    race: u32,
}

/// A battlefield with its key places.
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
    /// v of the fords (used on both sides of the middle).
    fords: Vec<f32>,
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
        let ford = self.fords.iter().map(|f| 1.0 - step(9.0, 20.0, (v.abs() - f).abs())).fold(0.0, f32::max);
        let bed = mix(-3.2, -0.45, ford);
        let w = self.width * (1.0 + 0.35 * ford);
        let bank = mix(bed, 1.4, step(w * 0.45, w * 1.35, d));
        // Low meadows near the water, also through the hills at the rim.
        mix(bank, y.max(1.4), step(w * 1.1, w * 1.1 + 34.0 + y.max(0.0), d))
    }
}

impl Map {
    pub fn load(id: &str, seed: u32) -> Self {
        Self::of(id, seed, [0; 2])
    }

    /// `races` of both teams (0 Human, 1 Elf, 2 Necropolis) decide what their castles look like.
    pub fn of(id: &str, seed: u32, races: [u32; 2]) -> Self {
        match id {
            "L02" => Self::twin_hills(seed),
            "L03" => Self::border_castle(seed, races[1]),
            // The same castle with the player inside.
            "L03D" => {
                let mut m = Self::border_castle(seed, races[0]);
                m.bases.swap(0, 1);
                m.owners = vec![0];
                m
            }
            "L04" => Self::two_kingdoms(seed, races),
            _ => Self::green_valley(seed),
        }
    }

    /// `places` are relative to the centre; `land` gives the height there.
    fn build(size: f32, bases: [(f32, f32); 2], flags: Vec<(f32, f32)>, castles: Vec<Site>, seed: u32, land: impl Fn(f32, f32) -> f32 + Sync) -> Self {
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
        let mut terrain = Terrain { size, n, h, blocked: vec![], paths: vec![], trunks: vec![vec![]; n * n], built: vec![false; n * n], works: Works::default() };
        let own = |p: &(f32, f32)| castles.iter().any(|s| s.at == *p);
        let flats: Vec<_> = (bases.iter().filter(|b| !own(b)).map(|b| (b.0, b.1, 34.0)))
            .chain(flags.iter().filter(|f| !own(f)).map(|f| (f.0, f.1, 19.0)))
            .chain(castles.iter().map(|s| (s.at.0, s.at.1, 430.0)))
            .map(|(x, z, r)| (x + c, z + c, r))
            .collect();
        // Levels are read before any change, so mirrored places stay equal.
        let level: Vec<f32> = flats.iter().map(|f| terrain.height(f.0, f.1).max(2.6)).collect();
        for (i, h) in terrain.h.iter_mut().enumerate() {
            let (x, z) = ((i % w) as f32 * CELL, (i / w) as f32 * CELL);
            for (f, l) in flats.iter().zip(&level) {
                let d = (x - f.0).hypot(z - f.1);
                *h = mix(*l, *h, step(f.2, if f.2 > 400.0 { 560.0 } else { f.2 * 1.35 + 6.0 }, d));
            }
        }
        let courts: Vec<_> = castles.iter().map(|s| (s.at, castle::found(&mut terrain, (s.at.0 + c, s.at.1 + c), s.yaw, s.race, s.plan, seed))).collect();
        terrain.rebuild_blocked();
        castle::finish(&mut terrain);
        // A base or flag named after a castle lies in its inner court.
        let at = |p: (f32, f32)| courts.iter().find(|k| k.0 == p).map_or((p.0 + c, p.1 + c), |k| k.1);
        Map {
            terrain,
            bases: bases.map(at),
            flags: flags.into_iter().map(at).collect(),
            owners: castles.iter().map(|s| s.owner).collect(),
        }
    }

    /// Meadow valley between wooded hills. The river splits around an island with the middle flag.
    fn green_valley(seed: u32) -> Self {
        let r = |k: i32| hash(k, 77, seed);
        let flip = if r(0) < 0.5 { -1.0 } else { 1.0 };
        let ford = 118.0 + 14.0 * r(1);
        let river = River {
            bend: flip * (16.0 + 16.0 * r(2)),
            wave: 52.0 + 14.0 * r(3),
            twist: 0.35 * r(4),
            split: 37.0,
            width: 11.0,
            fords: vec![0.0, ford],
        };
        let near = river.side(-ford) + if r(5) < 0.5 { -52.0 } else { 52.0 };
        Self::build(512.0, [(-164.0, 0.0), (164.0, 0.0)], vec![(0.0, 0.0), (near, -ford), (-near, ford)], vec![], seed, |u, v| {
            let hills = step(0.74, 1.05, rim(u, v, 256.0) + 0.09 * even(u, v, 70.0, 2, seed ^ 5));
            let y = 5.5 + 5.0 * even(u, v, 110.0, 3, seed) + hills * (38.0 + 26.0 * even(u, v, 80.0, 4, seed ^ 7));
            river.carve(u, v, y)
        })
    }

    /// An island with a flag on each hill and one in the saddle between them.
    fn twin_hills(seed: u32) -> Self {
        let r = |k: i32| hash(k, 78, seed);
        let (hx, hz) = (60.0 * (r(0) - 0.5), 118.0 + 12.0 * r(1));
        let height = 24.0 + 6.0 * r(2);
        Self::build(600.0, [(-196.0, 0.0), (196.0, 0.0)], vec![(0.0, 0.0), (hx, -hz), (-hx, hz)], vec![], seed, |u, v| {
            let coast = 1.0 - step(0.74, 0.93, rim(u, v, 300.0) + 0.16 * even(u, v, 90.0, 3, seed ^ 5));
            let d = (u - hx).hypot(v + hz).min((u + hx).hypot(v - hz)) + 16.0 * even(u, v, 45.0, 3, seed ^ 9);
            let hill = height * (1.0 - step(22.0, 100.0, d));
            let y = 4.5 + 4.5 * even(u, v, 80.0, 3, seed) + hill;
            mix(-7.0, y.max(1.6), coast)
        })
    }

    /// The attackers' camp on the left, a border river, and castle ground on a wide rise to the right.
    fn border_castle(seed: u32, race: u32) -> Self {
        let r = |k: i32| hash(k, 79, seed);
        let river = River { bend: 26.0 + 20.0 * r(0), wave: 90.0 + 20.0 * r(1), twist: 0.3 * r(2), split: 0.0, width: 13.0, fords: vec![0.0, 400.0, 800.0, 1200.0] };
        let castle = (800.0, 0.0);
        let side = 560.0 + 90.0 * r(3);
        Self::build(
            3072.0,
            [(-700.0, 0.0), castle],
            vec![(120.0, 0.0), (60.0, -side), (60.0, side), castle],
            vec![Site { at: castle, yaw: 3, plan: castle::BORDER, owner: 1, race }],
            seed,
            |u, v| {
                let hills = step(0.8, 1.06, rim(u, v, 1536.0) + 0.06 * even(u, v, 200.0, 2, seed ^ 5));
                let rise = 14.0 * (1.0 - step(430.0, 600.0, (u - castle.0).hypot(v)));
                let y = 6.0 + 7.0 * even(u, v, 150.0, 4, seed) + rise + hills * (55.0 + 40.0 * even(u, v, 110.0, 4, seed ^ 7));
                // The river passes left of the middle, away from the castle.
                river.carve(u + 230.0, v, y)
            },
        )
    }

    /// Two castle grounds far apart, a long border river, ridges, five flags and the two keeps.
    fn two_kingdoms(seed: u32, races: [u32; 2]) -> Self {
        let r = |k: i32| hash(k, 80, seed);
        let river = River {
            bend: (if r(0) < 0.5 { -1.0 } else { 1.0 }) * (50.0 + 30.0 * r(1)),
            wave: 150.0 + 40.0 * r(2),
            twist: 0.3 * r(3),
            split: 46.0,
            width: 15.0,
            fords: vec![0.0, 330.0, 700.0, 1100.0],
        };
        let (a, b) = (380.0 + 60.0 * r(4), 300.0 + 60.0 * r(5));
        let bases = [(-980.0, 0.0), (980.0, 0.0)];
        Self::build(
            3072.0,
            bases,
            vec![(0.0, 0.0), (-a, -b), (a, b), (-a * 0.9, b), (a * 0.9, -b), bases[0], bases[1]], // the last two are the keeps
            vec![Site { at: bases[0], yaw: 1, plan: castle::CAPITAL, owner: 0, race: races[0] }, Site { at: bases[1], yaw: 3, plan: castle::CAPITAL, owner: 1, race: races[1] }],
            seed,
            |u, v| {
                let hills = step(0.84, 1.03, rim(u, v, 1536.0) + 0.06 * even(u, v, 160.0, 3, seed ^ 5));
                let ridge = (1.0 - (even(u, v, 420.0, 3, seed ^ 11) * 2.2).abs()).max(0.0).powi(3);
                let y = 8.0 + 12.0 * even(u, v, 260.0, 5, seed) + 26.0 * ridge + hills * (110.0 + 80.0 * even(u, v, 180.0, 5, seed ^ 7));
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
        let mut t = Terrain { size, n, h, blocked: vec![], paths: vec![], trunks: vec![vec![]; n * n], built: vec![false; n * n], works: Works::default() };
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
        let w = self.n + 1;
        self.blocked = (0..self.n * self.n)
            .map(|i| {
                let k = (i / self.n) * w + i % self.n;
                let c = [self.h[k], self.h[k + 1], self.h[k + w], self.h[k + w + 1]];
                let lo = c.iter().cloned().fold(f32::MAX, f32::min);
                let hi = c.iter().cloned().fold(f32::MIN, f32::max);
                (hi - lo) / CELL > 1.1 || lo < WATER - 1.2 || self.built[i]
            })
            .collect();
        let n = self.n as i32;
        self.paths.clear();
        self.paths.reserve(self.blocked.len() * 8);
        for c in 0..n * n {
            let (cx, cz) = (c % n, c / n);
            for (dx, dz) in NEIGHBOURS {
                let (x, z) = (cx + dx, cz + dz);
                let shut = |x: i32, z: i32| self.blocked[(z * n + x) as usize];
                self.paths.push(if x < 0 || z < 0 || x >= n || z >= n {
                    OUTSIDE
                } else if shut(x, z) || dx * dz != 0 && (shut(x, cz) || shut(cx, z)) {
                    SHUT // never cut a blocked corner
                } else {
                    let climb = (self.h[z as usize * w + x as usize] - self.h[cz as usize * w + cx as usize]).abs();
                    (if dx * dz != 0 { 14 } else { 10 } + (climb * 6.0) as u32).min(253) as u8
                });
            }
        }
    }

    pub fn height(&self, x: f32, z: f32) -> f32 {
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

    pub fn is_blocked(&self, x: f32, z: f32) -> bool {
        x < 1.0 || z < 1.0 || x > self.size - 1.0 || z > self.size - 1.0 || self.blocked[self.cell(x, z)]
    }
}

pub const SHUT: u8 = 254;
pub const OUTSIDE: u8 = 255;
/// Direction code back from a neighbour.
pub const BACK: [u8; 8] = [2, 1, 4, 3, 8, 7, 6, 5];
pub const NEIGHBOURS: [(i32, i32); 8] = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)];

#[cfg(test)]
mod tests {
    use super::*;

    /// Length of the way a unit takes along the flow field, None if there is no way.
    fn way(t: &Terrain, from: (f32, f32), to: (f32, f32)) -> Option<f32> {
        let flow = t.flow_field(to, f32::MAX).ground;
        let (mut c, goal, mut len) = (t.cell(from.0, from.1), t.cell(to.0, to.1), 0.0);
        while c != goal {
            let (dx, dz) = NEIGHBOURS[(flow[c] as usize).checked_sub(1)?];
            c = (c as i32 + dx + dz * t.n as i32) as usize;
            len += CELL * (dx as f32).hypot(dz as f32);
        }
        Some(len)
    }

    #[test]
    fn maps_are_fair() {
        for id in ["L01", "L02", "L03", "L04"] {
            let mut worst = 0.0f32;
            for seed in 0..if id == "L04" { 8 } else { 24 } {
                let m = Map::load(id, seed);
                let t = &m.terrain;
                assert!(t.h == Map::load(id, seed).terrain.h, "{id} {seed} differs");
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
                for f in &m.flags {
                    let d = m.bases.map(|b| way(t, b, *f).unwrap_or_else(|| panic!("{id} {seed}: no way {b:?} to {f:?}")));
                    if *f == m.flags[0] && !id.starts_with("L03") {
                        worst = worst.max((d[0] - d[1]).abs() / d[0].min(d[1]));
                    }
                }
            }
            println!("{id}: worst difference to the middle flag {:.1}%", worst * 100.0);
            assert!(worst < 0.15, "{id} unfair: {worst}");
        }
    }
}
