//! What stands in the open land and changes where one can walk: bridges, caves, lone watchtowers, waterfalls, high grass.
//! All of them have one floor per place, so `Terrain::height` and the flow fields know them without a second level.
use crate::land::shared::Shared;
use super::{CELL, Terrain, WATER, fbm, step};
use std::f32::consts::PI;
use std::sync::Arc;
use std::sync::atomic::{AtomicI32, Ordering::Relaxed};

/// Half width of a cave, and of the strip in its middle where soldiers walk.
pub const CAVE: f32 = 7.0;
const TRACK: f32 = 4.5;
/// Height of a cave's vault over its floor.
pub const VAULT: f32 = 7.5;
/// Lone watchtowers: half width, height of the platform, strength. With their roof they end a little over the wall towers of a castle.
pub const TOWER: f32 = 2.0;
pub const TOWER_TOP: f32 = 44.0;
const TOWER_HP: i32 = 3000;
/// What is wider than the shaft, as `_tower` in wild_view.gd draws it: half width and height of the foot, half width and depth of the head.
const PLINTH: (f32, f32) = (2.75, 3.4);
const HEAD: (f32, f32) = (2.9, 3.2);
const SHAFT: f32 = 2.3;
/// Nearer to the middle of a tower nobody's body comes, on the ground or falling past.
const ROUND: f32 = PLINTH.0 + 0.4;
/// Their roof: half its width at the eaves, and its height.
const EAVE: f32 = 3.6;
const ROOF: f32 = 4.2;

/// Runs along x between two banks; whole cells.
#[derive(Clone)]
pub struct Bridge {
    pub x: (f32, f32),
    pub z: (f32, f32),
    pub y: (f32, f32),
    pub arch: f32,
}

impl Bridge {
    pub(crate) fn level(&self, x: f32) -> f32 {
        let t = ((x - self.x.0) / (self.x.1 - self.x.0)).clamp(0.0, 1.0);
        self.y.0 + (self.y.1 - self.y.0) * t + self.arch * 4.0 * t * (1.0 - t)
    }
}

/// A rock wall with a cave through its middle.
#[derive(Clone)]
pub struct Cave {
    pub at: (f32, f32),
    /// Direction of the cave.
    pub dir: (f32, f32),
    /// Half its length.
    pub reach: f32,
    pub bend: f32,
    /// Floor at both mouths.
    pub y: (f32, f32),
}

impl Cave {
    /// Along the cave, and distance from its middle line.
    pub fn near(&self, x: f32, z: f32) -> (f32, f32) {
        let (dx, dz) = (x - self.at.0, z - self.at.1);
        let (a, b) = (dx * self.dir.0 + dz * self.dir.1, dz * self.dir.0 - dx * self.dir.1);
        (a, (b - self.bend * (PI * a / self.reach).sin()).abs())
    }

    fn floor(&self, a: f32) -> f32 {
        let t = (a / self.reach * 0.5 + 0.5).clamp(0.0, 1.0);
        self.y.0 + (self.y.1 - self.y.0) * t
    }
}

/// One cell of stone, very tall, with a platform on top and a ladder on the side of +z before its quarter turns. See sim/perch.rs.
#[derive(Clone)]
pub struct Tower {
    pub at: (f32, f32),
    pub y: f32,
    pub yaw: u32,
    pub(super) hp: Arc<AtomicI32>, // shared by all copies of the land
    pub fallen: bool,
}

impl Tower {
    /// Height over its foot.
    fn rise(&self, x: f32, z: f32) -> f32 {
        let m = (x - self.at.0).abs().max((z - self.at.1).abs());
        if self.fallen { 1.2 * (1.0 - m / (TOWER + 0.5)).max(0.0) } else { TOWER_TOP }
    }

    pub fn holds(&self, x: f32, z: f32) -> bool {
        (x - self.at.0).abs().max((z - self.at.1).abs()) < TOWER + 0.5
    }

    pub fn strength(&self) -> f32 {
        (self.hp.load(Relaxed) as f32 / TOWER_HP as f32).max(0.0)
    }

    /// Takes strength from it. True if it must fall now.
    pub fn strike(&self, damage: f32) -> bool {
        !self.fallen && self.hp.fetch_sub(damage as i32, Relaxed) <= damage as i32
    }
}

#[derive(Clone)]
pub struct Fall {
    /// Edge the water falls from, and the way it falls.
    pub lip: [f32; 3],
    pub dir: (f32, f32),
    pub width: f32,
    /// Length of the brook above.
    pub brook: f32,
}

#[derive(Clone, Default)]
pub struct Wild {
    /// Per cell: 0 nothing, else number of the thing, counted bridges, caves, towers. Empty if there is none.
    lot: Shared<Vec<u8>>,
    pub bridges: Vec<Bridge>,
    pub caves: Vec<Cave>,
    pub towers: Vec<Tower>,
    pub falls: Vec<Fall>,
    /// Per cell: high grass.
    pub grass: Shared<Vec<bool>>,
    /// Trees, ruins, paths and shade of a forest, see world/forest.rs.
    pub forest: Shared<super::forest::Forest>,
    /// The spans of every bridge: what is left of them, and which have fallen.
    pub(super) spans: Vec<super::spans::Spans>,
}

/// What a soldier can climb: men, men on horses, beasts.
#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Climber {
    Man,
    Horse,
    Beast,
}

impl Climber {
    /// Class of a unit kind of the simulation: 5 rides a horse, 10 is a beast with riders.
    pub fn of(kind: u8) -> Self {
        match kind {
            10 => Climber::Beast,
            _ if kind == crate::sim::RIDER || kind == crate::sim::MOUNTED => Climber::Horse,
            _ => Climber::Man,
        }
    }

    pub fn bit(self) -> u8 {
        1 << self as u8
    }
}

/// Highest step between the middles of two cells.
const STAIR: f32 = 2.6;

impl Terrain {
    /// Steepest slope a unit kind can climb, in metres of height per metre.
    pub fn steep(kind: u8) -> f32 {
        [1.1, 0.85, 3.2][Climber::of(kind) as usize]
    }

    /// Is a place under water too deep to run? Everybody moves at a quarter of his speed there.
    pub fn wading(&self, x: f32, z: f32) -> bool {
        self.height(x, z) < WATER - 0.25
    }

    /// Does high grass hide a man here from those who are not close by?
    pub fn hides(&self, x: f32, z: f32) -> bool {
        self.wild.grass.get(self.cell(x, z)).copied().unwrap_or(false)
    }

    /// Like `passable`, for any unit kind: beasts climb, and nobody jumps up a wall. Use it for everything that walks.
    pub fn open_to(&self, kind: u8, x: f32, z: f32, y: f32, free: bool, shut: &[bool]) -> bool {
        if x < 1.0 || z < 1.0 || x > self.size - 1.0 || z > self.size - 1.0 {
            return false;
        }
        let (c, class) = (self.cell(x, z), Climber::of(kind));
        if self.lot(c) != 0 {
            let floor = self.ground_at(x, z, y);
            if floor > self.height(x, z) + 0.01 { // on the hill over a cave
                return (floor - y).abs() < 0.9 || free && y > floor;
            }
            let up = floor - y;
            return self.closed[c] & class.bit() == 0 && up < 0.9 && (free || up > -0.9);
        }
        if class == Climber::Beast && self.blocked[c] && self.closed[c] & class.bit() == 0 {
            return true;
        }
        self.passable(x, z, y, free, shut)
    }

    /// Height of the land under somebody at height `y`: on the roof of a cave that is the hill, not the cave's floor.
    pub fn ground_at(&self, x: f32, z: f32, y: f32) -> f32 {
        let low = self.height(x, z);
        let k = self.lot(self.cell(x, z)) as usize;
        if k <= self.wild.bridges.len() || k > self.wild.bridges.len() + self.wild.caves.len() || y < low + 4.0 {
            return low;
        }
        let hill = self.hill(x, z);
        if hill > low + 7.0 && y > (hill - 3.0).max(low + VAULT - 1.5) { hill } else { low }
    }

    /// Is something from `y` to `y + tall` inside the rock over a cave's vault, or in the stone or roof of a watchtower?
    pub fn rock(&self, x: f32, z: f32, y: f32, tall: f32) -> bool {
        // The roof as `_roof` in wild_view.gd draws it.
        if self.wild.towers.iter().any(|t| {
            let m = (x - t.at.0).abs().max((z - t.at.1).abs());
            if t.fallen || m >= EAVE {
                return false;
            }
            let (low, top) = (t.y + TOWER_TOP + 3.9, t.y + TOWER_TOP - 0.05);
            let stone = m < SHAFT && y < top || m < PLINTH.0 && y < t.y + PLINTH.1 || m < HEAD.0 && y < top && y + tall > top - HEAD.1;
            stone || y + tall > low && y < low + 0.2 + ROOF * (1.0 - m / EAVE)
        }) {
            return true;
        }
        self.wild.caves.iter().any(|v| {
            let (a, d) = v.near(x, z);
            if a.abs() >= v.reach || d >= CAVE {
                return false;
            }
            let (low, hill) = (self.height(x, z), self.hill(x, z));
            hill > low + 7.0 && y + tall > low + VAULT && y < hill - 1.0
        })
    }

    /// Puts a body out of the wide foot and head of a watchtower; the cells under it stop him only at the shaft.
    pub fn towers_push(&self, p: &mut [f32; 3]) {
        for t in &self.wild.towers {
            let (dx, dz) = (p[0] - t.at.0, p[2] - t.at.1);
            if t.fallen || dx.abs().max(dz.abs()) >= ROUND || p[1] > t.y + TOWER_TOP - 0.3 {
                continue;
            }
            let to = if dx.abs() > dz.abs() { [t.at.0 + ROUND * dx.signum(), p[2]] } else { [p[0], t.at.1 + ROUND * dz.signum()] };
            if !self.is_blocked(to[0], to[1]) {
                (p[0], p[2]) = (to[0], to[1]);
            }
        }
    }

    /// Is this cell shut for a unit kind?
    pub fn shut_for(&self, kind: u8, x: f32, z: f32) -> bool {
        x < 1.0 || z < 1.0 || x > self.size - 1.0 || z > self.size - 1.0 || match Climber::of(kind) {
            Climber::Man => self.blocked[self.cell(x, z)],
            class => self.closed[self.cell(x, z)] & class.bit() != 0,
        }
    }

    /// Strength left of the lone watchtowers, for saved battles.
    pub fn tower_hp(&self) -> Vec<i32> {
        self.wild.towers.iter().map(|t| t.hp.load(Relaxed)).collect()
    }

    pub fn set_tower_hp(&mut self, hp: &[i32]) {
        if hp.len() == self.wild.towers.len() && *hp != self.tower_hp()[..] {
            for (t, hp) in self.wild.towers.iter_mut().zip(hp) {
                t.hp = Arc::new(AtomicI32::new(*hp));
                t.fallen = false;
            }
            self.fell();
        }
    }

    /// Height of the floor in the middle of a cell.
    pub fn level(&self, c: usize) -> f32 {
        if self.lot(c) == 0 { self.h[c / self.n * (self.n + 1) + c % self.n] } else { self.height((c % self.n) as f32 * CELL + 2.0, (c / self.n) as f32 * CELL + 2.0) }
    }

    /// What a step between two cells costs besides its length, in tenths of a cell. None: too high.
    pub fn toll(&self, from: usize, to: usize, class: Climber) -> Option<u32> {
        let (a, b) = (self.level(from), self.level(to));
        let climb = (a - b).abs();
        // The walk on the walls is entered where the stair has reached its height.
        let most = if self.blocked[from] || self.blocked[to] { 0.8 } else { STAIR };
        if climb > most && (self.lot(from) != 0 || self.lot(to) != 0) {
            return None;
        }
        // Water takes four times the time and is shunned half as much again, deep water twice: only a long way round is worse.
        let wet = if b < WATER - 0.25 { 50 + ((WATER - 0.25 - b).min(1.0) * 20.0) as u32 } else { 0 };
        Some((climb * if class == Climber::Beast { 2.0 } else { 6.0 }) as u32 + wet)
    }

    fn lot(&self, c: usize) -> u8 {
        self.wild.lot.get(c).copied().unwrap_or(0)
    }

    /// Floor of a bridge, cave or tower over or in land of height `h`.
    pub(super) fn floor_of(&self, c: usize, x: f32, z: f32, h: f32) -> f32 {
        let w = &self.wild;
        let k = match w.lot.get(c) {
            None | Some(0) => return h,
            Some(k) => *k as usize - 1,
        };
        if let Some(b) = w.bridges.get(k) {
            return if !(b.x.0..=b.x.1).contains(&x) || !(b.z.0..=b.z.1).contains(&z) { h }
                else if !self.span_down(k, x) { b.level(x).max(h) } else if self.span_dammed(k, x) { self.rubble(k, x, h) } else { h };
        }
        let k = k - w.bridges.len();
        if let Some(v) = w.caves.get(k) {
            let (a, d) = v.near(x, z);
            // Before the mouth the land may rise within the last cell: there one steps in all the same.
            return if d < CAVE && a.abs() < v.reach + 6.0 { h.min(v.floor(a)) } else { h };
        }
        let t = &w.towers[k - w.caves.len()];
        if t.holds(x, z) { t.y + t.rise(x, z) } else { h }
    }

    /// Marks the cells of everything in `wild`. Call once all is placed, before `rebuild_blocked`.
    pub(super) fn settle_wild(&mut self) {
        let mut lot = vec![0u8; self.n * self.n];
        let w = &self.wild;
        let mid = |c: usize| ((c % self.n) as f32 * CELL + 2.0, (c / self.n) as f32 * CELL + 2.0);
        for (c, l) in lot.iter_mut().enumerate() {
            let (x, z) = mid(c);
            for (k, b) in w.bridges.iter().enumerate() {
                if x > b.x.0 && x < b.x.1 && z > b.z.0 && z < b.z.1 {
                    *l = k as u8 + 1;
                }
            }
            for (k, v) in w.caves.iter().enumerate() {
                let (a, d) = v.near(x, z);
                if a.abs() < v.reach + 3.0 && d < CAVE + 5.0 {
                    *l = (w.bridges.len() + k) as u8 + 1;
                }
            }
            for (k, t) in w.towers.iter().enumerate() {
                if t.holds(x, z) {
                    *l = (w.bridges.len() + w.caves.len() + k) as u8 + 1;
                }
            }
        }
        self.wild.lot = lot.into();
        self.raise_spans();
    }

    /// (blocked for men, bits of the classes that cannot stand there) for a cell with something wild in or beside it. None: only the slope counts.
    pub(super) fn wild_blocks(&self, c: usize) -> Option<(bool, u8)> {
        let w = &self.wild;
        if w.lot.is_empty() {
            return None;
        }
        let (x, z) = ((c % self.n) as f32 * CELL + 2.0, (c / self.n) as f32 * CELL + 2.0);
        let k = w.lot[c] as usize;
        if k == 0 {
            // Beside a bridge nobody steps up from the water.
            let side = w.bridges.iter().any(|b| x > b.x.0 && x < b.x.1 && (z > b.z.0 - CELL && z < b.z.0 || z > b.z.1 && z < b.z.1 + CELL) && b.level(x) - self.height(x, z) > 0.9);
            return side.then_some((true, 7));
        }
        let k = k - 1;
        if let Some(b) = w.bridges.get(k) {
            // The gap of a fallen span, where it was over water or a drop.
            let h = self.height(x, z);
            let gap = self.span_down(k, x) && !self.span_dammed(k, x) && (h < WATER || b.level(x) - h > 0.9);
            return Some((gap, if gap { 7 } else { 0 }));
        }
        let k = k - w.bridges.len();
        if let Some(v) = w.caves.get(k) {
            let (a, d) = v.near(x, z);
            return if d < TRACK && a.abs() < v.reach { Some((false, 0)) } else if a.abs() < v.reach { Some((true, 7)) } else { None };
        }
        let t = &w.towers[k - w.caves.len()];
        Some(if t.fallen { (false, 0) } else { (true, 7) })
    }

    /// A blast hits a lone watchtower. True if one must fall now: then call `fell` on the simulation's own land.
    pub fn strike_tower(&self, at: &[f32; 3], radius: f32, damage: f32, friends: impl Fn(usize) -> bool) -> bool {
        let mut down = false;
        for (k, t) in self.wild.towers.iter().enumerate() {
            let far = ((at[0] - t.at.0).abs() - TOWER).max(0.0).hypot(((at[2] - t.at.1).abs() - TOWER).max(0.0));
            if !t.fallen && far < radius * 0.5 + 1.0 && at[1] < t.y + TOWER_TOP + 3.0 && !friends(k) {
                down |= t.strike(damage);
            }
        }
        down
    }

    /// Towers without strength become heaps of stone.
    pub fn fell(&mut self) -> bool {
        let mut fell = vec![];
        for t in self.wild.towers.iter_mut().filter(|t| !t.fallen && t.hp.load(Relaxed) <= 0) {
            t.fallen = true;
            fell.push(t.at);
        }
        for (x, z) in &fell {
            self.rebuild_within([x - TOWER, x + TOWER], [z - TOWER, z + TOWER]);
        }
        !fell.is_empty()
    }

    /// More towers on land that is ready, in the cells at these places.
    pub fn add_towers(&mut self, at: &[(f32, f32, u32)]) {
        let snap = |v: f32| (v / CELL).floor() * CELL + 2.0;
        for (x, z, yaw) in at {
            let at = (snap(*x), snap(*z));
            let y = self.height(at.0, at.1);
            self.wild.towers.push(Tower { at, y, yaw: *yaw, hp: Arc::new(AtomicI32::new(TOWER_HP)), fallen: false });
        }
        self.settle_wild();
        for (x, z, _) in at {
            self.rebuild_within([x - CELL, x + CELL], [z - CELL, z + CELL]);
        }
    }

    /// Everything wild as plain numbers, for drawing.
    pub fn wild_numbers(&self) -> [Vec<Vec<f32>>; 4] {
        let w = &self.wild;
        [
            w.bridges.iter().map(|b| vec![b.x.0, b.x.1, b.z.0, b.z.1, b.y.0, b.y.1, b.arch]).collect(),
            w.caves.iter().map(|v| vec![v.at.0, v.at.1, v.dir.0, v.dir.1, v.reach, v.bend, v.y.0, v.y.1, CAVE, VAULT]).collect(),
            w.towers.iter().map(|t| vec![t.at.0, t.y, t.at.1, t.yaw as f32, TOWER, TOWER_TOP]).collect(),
            w.falls.iter().map(|f| vec![f.lip[0], f.lip[1], f.lip[2], f.dir.0, f.dir.1, f.width, f.brook]).collect(),
        ]
    }

    /// Light from the sky, high grass and slope for every corner of the cells.
    pub fn ground_numbers(&self) -> Vec<f32> {
        let w = self.n + 1;
        let sky = self.open_sky();
        let at = |x: usize, z: usize| self.h[z.min(self.n) * w + x.min(self.n)];
        (0..w * w).flat_map(|i| {
            let (x, z) = (i % w, i / w);
            let grass = [(0, 0), (1, 0), (0, 1), (1, 1)].iter().filter(|q| x >= q.0 && z >= q.1 && x - q.0 < self.n && z - q.1 < self.n && self.wild.grass.get((z - q.1) * self.n + x - q.0) == Some(&true)).count();
            let slope = |a: f32, b: f32| (a - b) / (2.0 * CELL);
            [sky[i] as f32 / 255.0, grass as f32 / 4.0, slope(at(x.saturating_sub(1), z), at(x + 1, z)), slope(at(x, z.saturating_sub(1)), at(x, z + 1))]
        }).collect()
    }

    /// Light from the sky that reaches each corner of the cells, 0 to 255: low in valleys, at the feet of cliffs and between walls.
    pub fn open_sky(&self) -> Vec<u8> {
        let w = self.n as i32 + 1;
        let up = |x: i32, z: i32| self.h[(z.clamp(0, w - 1) * w + x.clamp(0, w - 1)) as usize];
        // Castles of any kind darken the ground around their walls and houses.
        let wall = |x: i32, z: i32| self.built.get((z.clamp(0, w - 2) * (w - 1) + x.clamp(0, w - 2)) as usize).copied().unwrap_or(false);
        (0..w * w).map(|i| {
            let (x, z) = (i % w, i / w);
            let y = up(x, z);
            let mut open = 0.0;
            for (dx, dz) in [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)] {
                let l = CELL * (dx as f32).hypot(dz as f32);
                let s = [1, 2, 4, 8, 14].iter().map(|k| (up(x + dx * k, z + dz * k) - y) / (l * *k as f32)).fold(0.0f32, f32::max);
                open += 1.0 - s / (1.0 + s * s).sqrt();
            }
            let walls = [(0, 0), (-1, 0), (0, -1), (-1, -1)].iter().filter(|q| wall(x + q.0, z + q.1)).count() as f32;
            (255.0 * (open / 8.0).powf(1.25) * (1.0 - 0.10 * walls)) as u8
        }).collect()
    }
}

/// Block of rock across the way from `from` to `to`, `part` of the way along, with a cave through it.
pub struct Fin {
    pub from: (f32, f32),
    pub to: (f32, f32),
    pub part: f32,
    /// Half its size along the cave and across it.
    pub thick: f32,
    pub half: f32,
    pub height: f32,
}

impl Fin {
    /// Raises the rock out of the land; places count from the corner of the map.
    pub(super) fn raise(&self, t: &mut Terrain, seed: u32) {
        let (dx, dz) = (self.to.0 - self.from.0, self.to.1 - self.from.1);
        let l = dx.hypot(dz);
        let dir = (dx / l, dz / l);
        let at = (self.from.0 + dx * self.part, self.from.1 + dz * self.part);
        let reach = self.thick + 2.0;
        // Mirrored maps get mirrored rocks: noise counts from the middle of the rock, along its own axes.
        let mouth = |s: f32| (at.0 + dir.0 * s * (reach + 6.0), at.1 + dir.1 * s * (reach + 6.0));
        let y = [mouth(-1.0), mouth(1.0)].map(|m| t.height(m.0, m.1).max(2.2));
        let cave = Cave { at, dir, reach, bend: self.thick * 0.22, y: (y[0], y[1]) };
        let w = t.n + 1;
        let round = self.thick.min(self.half) * 0.6;
        for i in 0..t.h.len() {
            let (x, z) = ((i % w) as f32 * CELL - at.0, (i / w) as f32 * CELL - at.1);
            if x.hypot(z) > self.half + self.thick + 60.0 {
                continue;
            }
            let (a, b) = (x * dir.0 + z * dir.1, z * dir.0 - x * dir.1);
            // Level ground before both mouths.
            let door = (1.0 - step(9.0, 20.0, b.abs())) * (1.0 - step(reach + 10.0, reach + 30.0, a.abs()));
            let low = t.h[i] + (if a < 0.0 { y[0] } else { y[1] } - t.h[i]) * door;
            let calm = step(8.0, 26.0, b.abs());
            let (qa, qb) = (a.abs() - self.thick + round, b.abs() - self.half + round);
            let e = qa.max(0.0).hypot(qb.max(0.0)) + qa.max(qb).min(0.0) - round + 9.0 * fbm(a / 31.0, b / 31.0, 3, seed) * calm;
            // Two tiers of cliff with a ledge between them, then a crown.
            let ledge = 13.0 + 6.0 * fbm(a / 40.0, b / 40.0, 2, seed ^ 3);
            let k = 0.52 * (1.0 - step(-6.0, 0.5, e)) + 0.33 * (1.0 - step(-ledge - 6.0, -ledge, e)) + 0.15 * (1.0 - step(-self.thick, -ledge - 4.0, e));
            t.h[i] = low + self.height * k * (1.0 + 0.35 * fbm(a / 24.0, b / 24.0, 3, seed ^ 9) * calm);
        }
        t.wild.caves.push(cave);
    }
}

impl Terrain {
    /// Bridge over a river that runs along z, with its middle at (x, z), `cells` wide.
    pub(super) fn span(&mut self, x: f32, z: f32, half: f32, cells: i32) {
        let snap = |v: f32| (v / CELL).round() * CELL;
        let (z0, x0, x1) = (snap(z - cells as f32 * CELL / 2.0), snap(x - half), snap(x + half));
        let z1 = z0 + cells as f32 * CELL;
        let y = [x0, x1].map(|x| self.height(x, (z0 + z1) / 2.0).max(1.6));
        // The banks are level where the road meets the bridge.
        let w = self.n + 1;
        for i in 0..self.h.len() {
            let (px, pz) = ((i % w) as f32 * CELL, (i / w) as f32 * CELL);
            let off = (z0 - pz).max(pz - z1).max(0.0);
            let (d, l) = if (px - x0).abs() < (px - x1).abs() { (x0 - px, y[0]) } else { (px - x1, y[1]) };
            if d > -4.1 && d < 26.0 && off < 20.0 {
                let k = (1.0 - step(4.0, 26.0, d)) * (1.0 - step(4.0, 20.0, off));
                self.h[i] += (l - self.h[i]) * k;
            }
        }
        self.wild.bridges.push(Bridge { x: (x0, x1), z: (z0, z1), y: (y[0], y[1]), arch: 0.055 * (x1 - x0) });
    }

    /// Lone watchtower near a place, on ground made level for it.
    pub(super) fn watchtower(&mut self, x: f32, z: f32, yaw: u32) {
        let snap = |v: f32| (v / CELL).floor() * CELL + 2.0;
        let at = (snap(x), snap(z));
        let y = self.height(at.0, at.1).max(3.0);
        let w = self.n + 1;
        for i in 0..self.h.len() {
            let d = ((i % w) as f32 * CELL - at.0).hypot((i / w) as f32 * CELL - at.1);
            let k = 1.0 - step(12.0, 34.0, d);
            if k > 0.0 {
                self.h[i] += (y - self.h[i]) * k;
            }
        }
        self.wild.towers.push(Tower { at, y, yaw, hp: Arc::new(AtomicI32::new(TOWER_HP)), fallen: false });
    }

    /// A cave through rock that already stands, along `dir`.
    pub(super) fn tunnel(&mut self, at: (f32, f32), dir: (f32, f32), reach: f32) {
        let y = [-1.0, 1.0].map(|s| self.height(at.0 + dir.0 * s * (reach + 6.0), at.1 + dir.1 * s * (reach + 6.0)));
        self.wild.caves.push(Cave { at, dir, reach, bend: 0.0, y: (y[0], y[1]) });
    }

    /// Brook over the edge of a cliff at `lip`, falling along `dir` into a pool or river at its foot.
    pub(super) fn cascade(&mut self, lip: (f32, f32), dir: (f32, f32), width: f32, brook: f32) {
        let w = self.n + 1;
        let bed = self.height(lip.0 - dir.0 * 6.0, lip.1 - dir.1 * 6.0) - 1.2;
        for i in 0..self.h.len() {
            let (x, z) = ((i % w) as f32 * CELL - lip.0, (i / w) as f32 * CELL - lip.1);
            let (a, b) = (x * dir.0 + z * dir.1, (z * dir.0 - x * dir.1).abs());
            if a <= 0.5 && a > -brook {
                // The brook climbs slowly away from the edge.
                let k = (1.0 - step(width * 0.35, width * 0.5 + 7.0, b)) * (1.0 - step(brook * 0.75, brook, -a));
                self.h[i] += ((bed - a * 0.05).min(self.h[i]) - self.h[i]) * k;
            } else if a > 0.5 && a < 36.0 {
                let k = (1.0 - step(width * 0.6, width * 0.6 + 10.0, b)) * (1.0 - step(26.0, 36.0, a)) * step(0.5, 6.0, a);
                self.h[i] += ((-1.1f32).min(self.h[i]) - self.h[i]) * k;
            }
        }
        self.wild.falls.push(Fall { lip: [lip.0, bed, lip.1], dir, width, brook });
    }
}

/// Steepest way out of a basin, a little less than a man can climb.
const RAMP: f32 = 0.7;

impl Terrain {
    /// Hollows a man can fall into but not leave: cells from which no way leads to `home`, where dropping down is always allowed. Joined cells form one list.
    pub(super) fn basins(&self, home: (f32, f32)) -> Vec<Vec<usize>> {
        let n = self.n as i32;
        let level: Vec<f32> = (0..self.n * self.n).map(|c| { let m = self.cell_middle(c); self.height(m.0, m.1) }).collect();
        let mut out = vec![false; level.len()];
        let mut todo = vec![self.cell(home.0, home.1)];
        out[todo[0]] = true;
        let near = |c: usize| super::NEIGHBOURS.iter().filter_map(move |d| {
            let (x, z) = (c as i32 % n + d.0, c as i32 / n + d.1);
            (x >= 0 && z >= 0 && x < n && z < n).then(|| ((z * n + x) as usize, CELL * (d.0 as f32).hypot(d.1 as f32)))
        });
        // Backwards: who can step to c?
        while let Some(c) = todo.pop() {
            for (o, d) in near(c) {
                let up = level[c] - level[o];
                if !out[o] && !self.built[o] && (up < -0.2 * d || !self.blocked[c] && up < 1.1 * d) {
                    out[o] = true;
                    todo.push(o);
                }
            }
        }
        let mut all = vec![];
        for c in 0..out.len() {
            if out[c] || self.blocked[c] {
                continue;
            }
            let mut part = vec![c];
            out[c] = true;
            let mut i = 0;
            while i < part.len() {
                for (o, _) in near(part[i]) {
                    if !out[o] && !self.blocked[o] {
                        out[o] = true;
                        part.push(o);
                    }
                }
                i += 1;
            }
            all.push(part);
        }
        all
    }

    /// Cuts a ramp out of every basin, in the direction where it is shortest.
    pub(super) fn drain(&mut self, home: (f32, f32)) {
        let mut last = usize::MAX;
        for _ in 0..8 {
            self.find_blocked();
            // Yards between houses are left alone.
            let city = |c: usize| { let p = self.cell_middle(c); self.works.castles.iter().any(|k| (p.0 - k.centre.0).hypot(p.1 - k.centre.1) < 425.0) };
            let basins: Vec<_> = self.basins(home).into_iter().filter(|b| !city(b[0])).collect();
            let size = basins.iter().map(|b| b.len()).sum();
            if size == 0 || size == last {
                return;
            }
            last = size;
            let mut held = vec![false; self.n * self.n];
            basins.iter().flatten().for_each(|c| held[*c] = true);
            let mut cuts = vec![];
            for b in &basins {
                let deep = *b.iter().min_by(|a, b| self.level(**a).total_cmp(&self.level(**b))).unwrap();
                let (from, low) = (self.cell_middle(deep), self.level(deep).max(WATER - 0.6));
                // Floor of the ramp every 2 m: it follows the land where that is gentle.
                let way = |k: usize| {
                    let (s, c) = (PI / 24.0 * k as f32).sin_cos();
                    let mut floor = vec![low];
                    for i in 1..150 {
                        let (x, z) = (from.0 + s * 2.0 * i as f32, from.1 + c * 2.0 * i as f32);
                        if x < 4.0 || z < 4.0 || x > self.size - 4.0 || z > self.size - 4.0 { return None }
                        let o = self.cell(x, z);
                        if city(o) || self.lot(o) != 0 { return None }
                        let (h, most) = (self.hill(x, z), floor[i - 1] + RAMP * 2.0);
                        floor.push(h.min(most));
                        if !held[o] && !self.blocked[o] && h < most {
                            floor.extend([h + 1.4, h + 2.8]);
                            return Some((floor, (s, c)));
                        }
                    }
                    None
                };
                if let Some((floor, dir)) = (0..48).filter_map(way).min_by_key(|a| a.0.len()) {
                    cuts.push((from, floor, dir));
                }
            }
            let w = self.n + 1;
            for (from, floor, dir) in cuts {
                let l = floor.len() as f32 * 2.0 - 2.0;
                let r = ((l + 12.0) / CELL) as i32 + 1;
                let (cx, cz) = ((from.0 / CELL) as i32, (from.1 / CELL) as i32);
                for j in (cz - r).max(0)..=(cz + r).min(self.n as i32) {
                    for i in (cx - r).max(0)..=(cx + r).min(self.n as i32) {
                        let (x, z) = (i as f32 * CELL - from.0, j as f32 * CELL - from.1);
                        let (a, b) = (x * dir.0 + z * dir.1, (z * dir.0 - x * dir.1).abs());
                        if a > -4.0 && a < l && b < 8.5 {
                            let h = &mut self.h[j as usize * w + i as usize];
                            let (i, f) = ((a.max(0.0) / 2.0) as usize, (a.max(0.0) / 2.0).fract());
                            *h = h.min(floor[i] + (floor[(i + 1).min(floor.len() - 1)] - floor[i]) * f + (b - 5.7).max(0.0) * 0.8);
                        }
                    }
                }
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::land::castle::Flow;
    use crate::land::world::Map;

    /// Walks a unit along a flow field as the simulation does. Returns where it ends and how high it got.
    fn go(t: &Terrain, f: &Flow, kind: u8, from: (f32, f32), steps: u32) -> ([f32; 3], f32) {
        let mut p = [from.0, t.height(from.0, from.1), from.1];
        let mut top = p[1];
        for _ in 0..steps {
            let v = t.follow(f, &p);
            for k in [0, 2] {
                let mut q = p;
                q[k] += v[k / 2] * 0.3;
                if t.open_to(kind, q[0], q[2], p[1], false, &[]) {
                    p = q;
                }
            }
            p[1] = t.height(p[0], p[2]);
            top = top.max(p[1]);
        }
        (p, top)
    }

    #[test]
    fn wild_places() {
        for id in ["L01", "L02", "L03", "L04"] {
            let m = Map::load(id, 7);
            let t = &m.terrain;
            let (lo, hi) = t.h.iter().fold((f32::MAX, f32::MIN), |a, h| (a.0.min(*h), a.1.max(*h)));
            println!("{id}: {lo:.0} to {hi:.0} m, {} bridges, {} caves, {} towers, {} falls, {:.0}% high grass", t.wild.bridges.len(), t.wild.caves.len(), t.wild.towers.len(), t.wild.falls.len(), 100.0 * t.wild.grass.iter().filter(|g| **g).count() as f32 / t.wild.grass.len() as f32);
            if let Ok(dir) = std::env::var("NK_DUMP") {
                let all: Vec<u8> = (0..t.h.len()).flat_map(|i| { let c = (i / (t.n + 1)).min(t.n - 1) * t.n + (i % (t.n + 1)).min(t.n - 1); [t.h[i], t.closed[c] as f32 + 8.0 * (t.lot(c) != 0) as u8 as f32 + 16.0 * t.wild.grass[c] as u8 as f32] }).flat_map(f32::to_le_bytes).collect();
                std::fs::write(format!("{dir}/{id}.bin"), all).unwrap();
            }
            assert!(hi - lo > 40.0 && !t.wild.caves.is_empty() && !t.wild.falls.is_empty());
            for v in &t.wild.caves {
                let end = |s: f32| (v.at.0 + v.dir.0 * (v.reach + 8.0) * s, v.at.1 + v.dir.1 * (v.reach + 8.0) * s);
                let (p, _) = go(t, &t.flow_field(end(1.0), 600.0), 0, end(-1.0), (v.reach * 10.0) as u32);
                assert!((p[0] - end(1.0).0).hypot(p[2] - end(1.0).1) < 6.0, "{id}: a man stays in the cave at {p:?}");
            }
            for b in &t.wild.bridges {
                let (z, ends) = ((b.z.0 + b.z.1) / 2.0, (b.x.0 - 6.0, b.x.1 + 6.0));
                let (p, top) = go(t, &t.flow_field((ends.1, z), 300.0), 0, (ends.0, z), 800);
                assert!((p[0] - ends.1).hypot(p[2] - z) < 4.5 && top > 1.5 && !t.wading((b.x.0 + b.x.1) / 2.0, z), "{id}: bridge {:?} not crossed, {p:?}", b.x);
            }
            for k in &t.wild.towers {
                assert!(t.is_blocked(k.at.0, k.at.1) && t.height(k.at.0, k.at.1) == k.y + TOWER_TOP, "{id}: no tower at {:?}", k.at);
                assert!([(6.0, 0.0), (-6.0, 0.0), (0.0, 6.0), (0.0, -6.0)].iter().all(|d| !t.is_blocked(k.at.0 + d.0, k.at.1 + d.1)), "{id}: no way to its foot");
            }
        }
    }

    /// Who falls into a hollow, for example under a waterfall, walks out of it again.
    #[test]
    fn no_basin_holds_a_man() {
        crate::land::world::each(&["L04", "L03", "L02", "L01"], |&id| {
            for seed in 0..if id >= "L03" { 6 } else { 16 } {
                let m = Map::load(id, seed);
                let left = m.terrain.basins(m.flags[0]).into_iter().filter(|b| m.terrain.works.castles.iter().all(|c| { let p = m.terrain.cell_middle(b[0]); (p.0 - c.centre.0).hypot(p.1 - c.centre.1) > 420.0 })).collect::<Vec<_>>();
                let at: Vec<_> = left.iter().map(|b| (b.len(), m.terrain.cell_middle(b[0]))).collect();
                // The outermost ridge is out of reach.
                let edge = |c: &usize| { let (n, x, z) = (m.terrain.n, c % m.terrain.n, c / m.terrain.n); x < 8 || z < 8 || x > n - 9 || z > n - 9 };
                assert!(left.iter().all(|b| b.iter().all(edge)), "{id} {seed}: {at:?}");
            }
        });
    }

    #[test]
    fn beasts_climb() {
        let m = Map::load("L01", 7);
        let t = &m.terrain;
        let count = |c: Climber| t.closed.iter().filter(|b| **b & c.bit() != 0).count();
        println!("closed cells: men {}, horses {}, beasts {}", count(Climber::Man), count(Climber::Horse), count(Climber::Beast));
        assert!(count(Climber::Beast) * 2 < count(Climber::Man) && count(Climber::Man) < count(Climber::Horse));
        assert!(Terrain::steep(10) > 2.5 * Terrain::steep(0));
        // Out onto the top of a table of rock that men cannot reach.
        let mut t = Terrain::generate(512.0, 7);
        let mid = t.cell(256.0, 256.0);
        let w = t.n + 1;
        for i in 0..t.h.len() {
            let d = ((i % w) as f32 * CELL - 256.0).hypot((i / w) as f32 * CELL - 256.0);
            t.h[i] = if d < 40.0 { 25.0 } else if d < 90.0 { 25.0 - 25.0 * ((d - 40.0) / 10.0).min(1.0) + 5.0 } else { t.h[i].max(5.0) };
        }
        t.rebuild_blocked();
        assert!(t.flow_field((256.0, 256.0), f32::MAX).ground[t.cell(180.0, 256.0)] == 0 && !t.blocked[mid]);
        let f = t.flow_for(Climber::Beast, (256.0, 256.0), f32::MAX);
        let (p, _) = go(&t, &f, crate::sim::BEAST, (180.0, 256.0), 500);
        assert!((p[0] - 256.0).hypot(p[2] - 256.0) < 5.0, "the beast stays at {p:?}");
    }

    #[test]
    fn towers_fall() {
        let mut t = Map::load("L01", 7).terrain;
        let k = t.wild.towers[0].clone();
        let at = [k.at.0, k.y + 3.0, k.at.1 + 2.0];
        assert!(!t.strike_tower(&at, 4.0, 1e5, |_| true), "friends inside");
        assert!(!t.strike_tower(&at, 4.0, 2000.0, |_| false) && t.strike_tower(&at, 4.0, 2000.0, |_| false));
        t.fell();
        assert!(t.height(k.at.0, k.at.1) < k.y + 2.0 && !t.is_blocked(k.at.0, k.at.1));
    }
}
