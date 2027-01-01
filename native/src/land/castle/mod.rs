//! Castles, one kind per race: walls with a walkable top, stairs, gates, bridges, buildings and shooting posts.
//! Here: what the simulation asks (floors, stairs, gates, ways). `mason.rs` has the tools that build, `human.rs`, `elf.rs` and `undead.rs` the three plans.
//! Local axes: +z is the front, x runs along it; `yaw` turns them into the world in quarter turns.
use crate::land::shared::Shared;
use crate::land::world::{BACK, OUTSIDE, SHUT, CELL, NEIGHBOURS, Terrain, wild::Climber};
use std::collections::VecDeque;
mod elf;
mod human;
mod mason;
mod undead;
mod wreck;
pub use wreck::{opens, span, structural};
use mason::Strip;

pub const NONE: u32 = u32::MAX;
/// Highest step a man takes without jumping.
pub const STEP: f32 = 0.65;

/// Kept for the map: every people has one plan now.
#[derive(Clone, Copy)]
pub struct Plan;
pub const BORDER: Plan = Plan;
pub const CAPITAL: Plan = Plan;

#[derive(Clone, Debug)]
pub struct Piece {
    pub id: &'static str,
    pub pos: [f32; 3],
    pub yaw: f32,
    pub scale: [f32; 3],
    pub castle: u8,
    pub gate: u32,
}

#[derive(Clone)]
pub struct Deck {
    pub cell: u32,
    pub y: f32,
    pub castle: u8,
    /// Its wall has fallen.
    pub dead: bool,
    pub at: (f32, f32),
    links: Vec<u32>,
    /// Ground cells that can be stepped on from here.
    ground: Vec<u32>,
    ring: u32, // index within its castle's outer ring, NONE on terraces
    strips: Vec<Strip>,
}

impl Deck {
    /// Height of the floor at a place.
    pub fn height(&self, x: f32, z: f32) -> f32 {
        let far = |s: &&Strip| s.near(x, z).0;
        self.strips.iter().min_by(|a, b| far(a).total_cmp(&far(b))).map_or(self.y, |s| s.y.0 + (s.y.1 - s.y.0) * s.near(x, z).1)
    }

    fn holds(&self, x: f32, z: f32, more: f32) -> bool {
        self.strips.iter().any(|s| s.near(x, z).0 <= s.w + more)
    }
}

/// Building that is not in line with the cells: a box, or a round trunk.
#[derive(Clone, Copy)]
struct Block {
    at: (f32, f32),
    turn: (f32, f32),
    half: (f32, f32),
    round: bool,
}

impl Block {
    fn covers(&self, x: f32, z: f32) -> bool {
        let (x, z) = local(self.at, self.turn, x, z);
        if self.round { x.hypot(z) < self.half.0 } else { x.abs() < self.half.0 && z.abs() < self.half.1 }
    }
}

#[derive(Clone)]
pub struct Ramp {
    at: (f32, f32),
    turn: (f32, f32), // sin, cos
    base: f32,
    pub entry: u32,
    pub exit: u32,
    pub foot: (f32, f32),
    rise: f32,
}

#[derive(Clone)]
pub struct Gate {
    pub cell: u32,
    pub pos: [f32; 3],
    pub out: (f32, f32),
    pub castle: u8,
}

#[derive(Clone)]
pub struct Post {
    pub deck: u32,
    pub at: (f32, f32),
    /// On top of a magic tower: for mages.
    pub mage: bool,
}

/// Where people work, rest and stand guard. `kind`: 0 field, 1 workshop, 2 market, 3 bench, 4 tavern, 5 well, 6 chapel, 7 bed, 8 guard post, 9 magic tower.
#[derive(Clone, Copy, Debug)]
pub struct Place {
    pub x: f32,
    pub y: f32,
    pub z: f32,
    pub yaw: f32,
    pub kind: u8,
    pub castle: u32,
}

/// Paved way or square (a = b), for the eye only.
#[derive(Clone, Copy)]
pub struct Street {
    pub a: (f32, f32),
    pub b: (f32, f32),
    pub w: f32,
}

#[derive(Clone, Copy)]
struct Site {
    deck: u32,
    ramp: u32,
    gate: u32,
    /// Arrows below this height hit the building.
    top: f32,
    block: u32,
    /// Only the building itself is closed, not the whole cell.
    fine: bool,
}

const EMPTY: Site = Site { deck: NONE, ramp: NONE, gate: NONE, top: f32::MIN, block: NONE, fine: false };

#[derive(Clone)]
pub struct Castle {
    pub centre: (f32, f32),
    pub flag: (f32, f32),
    pub turn: (f32, f32),
    pub half: f32,
    pub level: f32,
    pub race: u32,
    pub posts: Vec<Post>,
    pub ramps: Vec<u32>,
    ring: Vec<u32>,
    /// next[target * n + from]: neighbour to walk to along the wall top.
    next: Vec<u16>,
}

#[derive(Clone, Default)]
pub struct Works {
    cell: Shared<Vec<u32>>,
    sites: Vec<Site>,
    pub decks: Vec<Deck>,
    pub ramps: Vec<Ramp>,
    blocks: Vec<Block>,
    pub gates: Vec<Gate>,
    /// What it costs to go through each gate, in tenths of a cell: much while it is shut.
    pub tolls: Vec<u32>,
    pub pieces: Vec<Piece>,
    pub castles: Vec<Castle>,
    pub places: Vec<Place>,
    pub streets: Vec<Street>,
}

/// Queue for whole numbers that only grow a little from step to step: far quicker than a heap on a map of half a million cells.
struct Buckets {
    list: Vec<Vec<u32>>,
    now: u32,
    left: usize,
}

impl Buckets {
    const N: u32 = 1024;

    fn new() -> Self {
        Self { list: vec![vec![]; Self::N as usize], now: 0, left: 0 }
    }

    fn push(&mut self, d: u32, c: u32) {
        self.list[(d.min(self.now + Self::N - 1) % Self::N) as usize].push(c);
        self.left += 1;
    }

    fn pop(&mut self) -> Option<(u32, u32)> {
        if self.left == 0 {
            return None;
        }
        loop {
            if let Some(c) = self.list[(self.now % Self::N) as usize].pop() {
                self.left -= 1;
                return Some((self.now, c));
            }
            self.now += 1;
        }
    }
}

/// Which way to go from every ground cell and every wall top.
/// 0 nothing, 1..=8 neighbour on the same level, 9 take the stairs, 11..=18 step over to the other level.
#[derive(Default)]
pub struct Flow {
    pub ground: Vec<u8>,
    pub deck: Vec<u8>,
}

fn local(p: (f32, f32), turn: (f32, f32), x: f32, z: f32) -> (f32, f32) {
    let (dx, dz) = (x - p.0, z - p.1);
    (dx * turn.1 - dz * turn.0, dx * turn.0 + dz * turn.1)
}

fn world(p: (f32, f32), turn: (f32, f32), x: f32, z: f32) -> (f32, f32) {
    (p.0 + x * turn.1 + z * turn.0, p.1 - x * turn.0 + z * turn.1)
}

fn step(a: f32, b: f32, x: f32) -> f32 {
    let t = ((x - a) / (b - a)).clamp(0.0, 1.0);
    t * t * (3.0 - 2.0 * t)
}

/// Shapes the land for a castle and lists its parts. Call before `rebuild_blocked`; `finish` completes it afterwards. `race`: 0 Human, 1 Elf, 2 Necropolis.
pub fn found(t: &mut Terrain, near: (f32, f32), yaw: u32, race: u32, _plan: Plan, seed: u32) -> (f32, f32) {
    let snap = |v: f32| (v / CELL).floor() * CELL + CELL / 2.0;
    let p = (snap(near.0), snap(near.1));
    let turn = [(0.0, 1.0), (1.0, 0.0), (0.0, -1.0), (-1.0, 0.0)][yaw as usize % 4];
    let race = race % 3;
    let level = t.height(p.0, p.1).max(4.0) + [6.0, 2.0, 2.0][race as usize];
    let w = t.n + 1;
    for i in 0..t.h.len() {
        let (x, z) = local(p, turn, (i % w) as f32 * CELL, (i / w) as f32 * CELL);
        if x.hypot(z) > 440.0 {
            continue;
        }
        let (y, k) = [human::land, elf::land, undead::land][race as usize](x, z, seed);
        if k > 0.0 {
            t.h[i] = (level + y) * k + t.h[i] * (1.0 - k);
        }
    }
    if t.works.cell.is_empty() {
        t.works.cell = vec![0; t.n * t.n].into();
        t.works.sites.push(EMPTY);
    }
    let (flag, half) = [(human::FLAG, human::HALF), (elf::FLAG, elf::HALF), (undead::FLAG, undead::HALF)][race as usize];
    let flag = world(p, turn, flag.0, flag.1);
    let id = t.works.castles.len() as u8;
    t.works.castles.push(Castle { centre: p, flag, turn, half, level, race, posts: vec![], ramps: vec![], ring: vec![], next: vec![] });
    let mut m = mason::Mason::new(t, p, turn, yaw as f32 * 90.0, level, id, seed | 1);
    [human::build, elf::build, undead::build][race as usize](&mut m);
    m.complete();
    flag
}

/// Completes the walking graph once blocked cells are known.
pub fn finish(t: &mut Terrain) {
    let mut works = std::mem::take(&mut t.works);
    for k in 0..works.decks.len() {
        mason::link(t, &mut works, k);
    }
    for i in 0..works.castles.len() {
        routes(&mut works, i);
    }
    t.works = works;
    reachable(t);
}

/// Public places move to the nearest open ground; those nobody can walk to are struck off.
fn reachable(t: &mut Terrain) {
    let mut places = std::mem::take(&mut t.works.places);
    for c in 0..t.works.castles.len() {
        let f = t.flow_field(t.works.castles[c].flag, 900.0);
        for p in places.iter_mut().filter(|p| p.castle as usize == c && p.kind != 9) {
            let open = |x: f32, z: f32| { let k = t.cell(x, z); !t.blocked[k] && f.ground[k] != 0 };
            if !open(p.x, p.z) {
                let near = (-3..=3).flat_map(|i| (-3..=3).map(move |j| (i, j))).map(|(i, j)| ((((p.x / CELL).floor() + i as f32) * CELL + 2.0), (((p.z / CELL).floor() + j as f32) * CELL + 2.0)))
                    .filter(|q| open(q.0, q.1)).min_by(|a, b| (a.0 - p.x).hypot(a.1 - p.z).total_cmp(&(b.0 - p.x).hypot(b.1 - p.z)));
                match near { Some(q) => (p.x, p.z) = q, None => p.castle = NONE }
            }
            p.y = t.height(p.x, p.z);
        }
    }
    places.retain(|p| p.castle != NONE);
    t.works.places = places;
}

/// Ways along the wall tops of a castle.
fn routes(works: &mut Works, i: usize) {
    {
        // The outer ring is what the stairs lead to.
        let mut ring: Vec<u32> = vec![];
        for d in works.decks.iter_mut().filter(|d| d.castle as usize == i) {
            d.ring = NONE;
        }
        let mut todo: Vec<u32> = works.castles[i].ramps.iter().map(|r| works.ramps[*r as usize].exit).filter(|d| *d != NONE).collect();
        while let Some(d) = todo.pop() {
            if works.decks[d as usize].ring == NONE {
                works.decks[d as usize].ring = ring.len() as u32;
                ring.push(d);
                todo.extend(&works.decks[d as usize].links);
            }
        }
        let m = ring.len();
        let mut next = vec![u16::MAX; m * m];
        for a in 0..m {
            let mut queue = VecDeque::from([a]);
            next[a * m + a] = ring[a] as u16;
            while let Some(b) = queue.pop_front() {
                for l in &works.decks[ring[b] as usize].links {
                    let r = works.decks[*l as usize].ring as usize;
                    if next[a * m + r] == u16::MAX {
                        next[a * m + r] = ring[b] as u16;
                        queue.push_back(r);
                    }
                }
            }
        }
        (works.castles[i].ring, works.castles[i].next) = (ring, next);
    }
}

/// Stairs stand along the inner side of a wall: x runs up them to the landing at 0 to LAND, z is the way outwards from the middle of the wall.
const SLOPE: f32 = 0.5;
const LAND: f32 = 5.0;
/// Half thickness of walls, breadth of the stairs and the middle of their steps.
pub const THICK: f32 = 4.0;
const BROAD: f32 = 5.6;
const LANE: f32 = -THICK - BROAD / 2.0;

impl Ramp {
    fn run(&self) -> f32 {
        self.rise / SLOPE
    }

    /// Height of the stairs at a place, None beside them.
    fn height(&self, x: f32, z: f32) -> Option<f32> {
        let (x, z) = local(self.at, self.turn, x, z);
        let run = self.run();
        if !(-THICK - BROAD..=-3.0).contains(&z) || !(-run - 0.25..=LAND).contains(&x) || z > -THICK + 0.1 && x < -0.3 {
            return None;
        }
        Some(self.base + ((x + run) / run).clamp(0.0, 1.0) * self.rise)
    }

    /// Is a man on the stairs, or right in front of the lowest step?
    fn carries(&self, x: f32, z: f32, y: f32) -> bool {
        if let Some(h) = self.height(x, z) {
            return (y - h).abs() < STEP;
        }
        let (x, z) = local(self.at, self.turn, x, z);
        (y - self.base).abs() < 1.0 && x < -self.run() && (x + self.run() + 3.0).hypot(z - LANE) < 4.5
    }

    /// Direction for a man on or beside the stairs. None when he is through.
    pub fn lead(&self, p: &[f32; 3], up: bool) -> Option<[f32; 2]> {
        let (x, z) = local(self.at, self.turn, p[0], p[2]);
        let (run, high) = (self.run(), p[1] > self.base + self.rise - 0.3);
        // Everybody keeps his own lane.
        let lane = z.clamp(LANE - 1.9, LANE + 1.9);
        let to = if up {
            if high && z > -2.6 { return None } else if high && x > 0.6 { (x.clamp(1.2, LAND - 1.0), 0.0) } else if x < -run - 0.4 && (z - LANE).abs() > 2.2 { (-run - 2.5, LANE) } else { (2.4, lane) }
        } else if high && z > -THICK - 0.8 {
            if !(1.0..=LAND - 0.8).contains(&x) { (2.4, z.max(-0.8)) } else { (x, LANE) }
        } else if x > -run - 0.8 { (-run - 2.8, lane) } else { return None };
        let q = world(self.at, self.turn, to.0, to.1);
        let (dx, dz) = (q.0 - p[0], q.1 - p[2]);
        let l = dx.hypot(dz).max(0.05);
        Some([dx / l, dz / l])
    }
}

impl Works {
    /// Is a place on the ground of a cell free of walls, stairs and buildings?
    fn open(&self, s: &Site, x: f32, z: f32) -> bool {
        (s.deck == NONE || self.decks[s.deck as usize].strips.iter().all(|s| s.near(x, z).0 > s.thick))
            && (s.ramp == NONE || self.ramps[s.ramp as usize].height(x, z).is_none())
            && (s.block == NONE || !self.blocks[s.block as usize].covers(x, z))
    }

    /// Both ends of every stretch of floor, its half width, whether a wall stands below, and its castle.
    pub fn walks(&self) -> Vec<[f32; 9]> {
        let mut all: Vec<[f32; 9]> = self.decks.iter().flat_map(|d| d.strips.iter().map(|s| [s.a.0, s.y.0, s.a.1, s.b.0, s.y.1, s.b.1, s.w, (s.thick > 0.0) as u8 as f32, d.castle as f32])).collect();
        all.sort_by(|a, b| a.partial_cmp(b).unwrap());
        all.dedup();
        all
    }

    fn site(&self, c: usize) -> Option<&Site> {
        match self.cell.get(c) {
            None | Some(0) => None,
            Some(k) => Some(&self.sites[*k as usize]),
        }
    }
}

impl Terrain {
    /// Ground, stairs or wall top under a man whose feet are at height `y`.
    pub fn floor(&self, x: f32, z: f32, y: f32) -> f32 {
        let h = self.ground_at(x, z, y);
        let Some(s) = self.works.site(self.cell(x, z)) else { return h };
        let mut best = h;
        if s.deck != NONE {
            let d = &self.works.decks[s.deck as usize];
            let top = d.height(x, z);
            if y >= top - STEP && d.strips.iter().any(|s| s.near(x, z).0 <= s.thick.max(s.w + 0.1)) {
                best = best.max(top);
            }
        }
        if s.ramp != NONE {
            if let Some(r) = self.works.ramps[s.ramp as usize].height(x, z) {
                if y >= r - STEP {
                    best = best.max(r);
                }
            }
        }
        best
    }

    /// Can a man with his feet at `y` step to (x, z)? `free`: he is in the air and may drop down. Closed gates stop everyone but their owners.
    pub fn passable(&self, x: f32, z: f32, y: f32, free: bool, shut: &[bool]) -> bool {
        if x < 1.0 || z < 1.0 || x > self.size - 1.0 || z > self.size - 1.0 {
            return false;
        }
        let c = self.cell(x, z);
        let Some(s) = self.works.site(c) else {
            return !self.blocked[c] && (free || self.works.cell.is_empty() || y - self.height(x, z) < 0.9);
        };
        if s.ramp != NONE && self.works.ramps[s.ramp as usize].height(x, z).is_some_and(|r| y >= r - STEP && (free || y - r < 0.9)) {
            return true;
        }
        if s.deck != NONE {
            let d = &self.works.decks[s.deck as usize];
            let top = d.height(x, z);
            // Off a wall or bridge only in the air.
            if y >= top - STEP && (free || d.holds(x, z, 0.0) && y - top < 0.9) {
                return true;
            }
        }
        if s.gate != NONE && shut.get(s.gate as usize).copied().unwrap_or(false) && !(s.deck != NONE && y >= self.works.decks[s.deck as usize].height(x, z) - STEP) {
            return false;
        }
        if s.fine {
            return self.works.open(s, x, z) && (free || y - self.height(x, z) < 0.9);
        }
        !self.blocked[c] && (free || y - self.height(x, z) < 0.9)
    }

    pub fn cell_middle(&self, c: usize) -> (f32, f32) {
        ((c % self.n) as f32 * CELL + 2.0, (c / self.n) as f32 * CELL + 2.0)
    }

    /// The gate whose passage a place lies in. Its doors span several cells; `Gate::cell` is the one in the middle.
    pub fn gate_at(&self, x: f32, z: f32) -> u32 {
        self.works.site(self.cell(x, z)).map_or(NONE, |s| s.gate)
    }

    /// Wall top a man at height `y` stands on.
    pub fn deck_at(&self, x: f32, z: f32, y: f32) -> u32 {
        self.works.site(self.cell(x, z)).filter(|s| s.deck != NONE).map_or(NONE, |s| {
            let d = &self.works.decks[s.deck as usize];
            if y >= d.height(x, z) - 0.3 && d.holds(x, z, 0.8) { s.deck } else { NONE }
        })
    }

    /// Stairs a man is on, between ground and wall top.
    pub fn ramp_at(&self, x: f32, z: f32, y: f32) -> u32 {
        self.works.site(self.cell(x, z)).filter(|s| s.ramp != NONE && self.works.ramps[s.ramp as usize].carries(x, z, y)).map_or(NONE, |s| s.ramp)
    }

    /// Height below which arrows and glances are stopped.
    pub fn cover(&self, x: f32, z: f32) -> f32 {
        self.height(x, z).max(self.works.site(self.cell(x, z)).map_or(f32::MIN, |s| s.top))
    }

    /// Next point on the way along the wall tops of one castle. None on arrival or without a way.
    pub fn along_wall(&self, from: u32, to: u32) -> Option<(f32, f32)> {
        let (a, b) = (&self.works.decks[from as usize], &self.works.decks[to as usize]);
        if from == to || a.castle != b.castle || a.ring == NONE || b.ring == NONE {
            return None;
        }
        let c = &self.works.castles[a.castle as usize];
        let k = c.next[b.ring as usize * c.ring.len() + a.ring as usize];
        (k != u16::MAX).then(|| self.works.decks[k as usize].at)
    }

    /// Best stairs for a man on the ground who wants to reach a wall top.
    pub fn stairs_to(&self, p: &[f32; 3], deck: u32) -> u32 {
        let d = &self.works.decks[deck as usize];
        let cost = |r: &u32| {
            let r = &self.works.ramps[*r as usize];
            let e = self.works.decks[r.exit as usize].at;
            (r.foot.0 - p[0]).hypot(r.foot.1 - p[2]) + 0.8 * (e.0 - d.at.0).hypot(e.1 - d.at.1)
        };
        if d.ring == NONE { return NONE }
        self.works.castles[d.castle as usize].ramps.iter().copied().min_by(|a, b| cost(a).total_cmp(&cost(b))).unwrap_or(NONE)
    }

    /// Ways to `goal` on the ground and over the walls, up to `most` metres.
    pub fn flow_field(&self, goal: (f32, f32), most: f32) -> Flow {
        self.flow_for(Climber::Man, goal, most)
    }

    /// The same for men, riders or beasts: each has cells of his own, and water costs six to eight times the way.
    /// Most of a siege's computing goes into this: whenever a wall falls, some thirty of them are made anew. `flow_plain` in the tests is
    /// the same without the haste.
    pub fn flow_for(&self, class: Climber, goal: (f32, f32), most: f32) -> Flow {
        const FAR: u32 = u32::MAX;
        let (n, cells) = (self.n, self.n * self.n);
        let most = if most == f32::MAX { u32::MAX >> 8 } else { (most * 2.5) as u32 };
        let works = &self.works;
        // Of every cell and wall top the way to the goal and, in the lowest eight bits, the direction: one look at the memory for both.
        let mut best = vec![FAR; cells + works.decks.len()];
        let mut entry: Vec<(u32, u32, u32)> = works.ramps.iter().map(|r| (r.entry, r.exit, (r.rise * 5.6 + 25.0) as u32)).collect();
        entry.sort();
        let around = [1, -1, n as isize, -(n as isize), n as isize + 1, 1 - n as isize, n as isize - 1, -1 - n as isize];
        // Cells with stairs, wall tops or gates on or beside them; all others, nearly the whole land, need no second look.
        let mut special = vec![false; cells];
        let mut mark = |c: usize| {
            special[c] = true;
            for o in around {
                if let Some(s) = special.get_mut(c.wrapping_add_signed(o)) { *s = true; }
            }
        };
        for (c, k) in works.cell.iter().enumerate().filter(|k| *k.1 != 0) {
            let s = &works.sites[*k as usize];
            if s.deck != NONE || s.gate != NONE { mark(c); }
        }
        entry.iter().filter(|e| e.0 != NONE).for_each(|e| mark(e.0 as usize));
        let g = self.cell(goal.0, goal.1);
        let mut heap = Buckets::new();
        best[g] = 0;
        heap.push(0, g as u32);
        let code = |from: usize, to: usize| -> u8 {
            let n = n as i32;
            let d = (to as i32 % n - from as i32 % n, to as i32 / n - from as i32 / n);
            NEIGHBOURS.iter().position(|v| *v == d).unwrap() as u8 + 1
        };
        let costs = self.paths[class as usize].as_chunks::<8>().0;
        while let Some((d, c)) = heap.pop() {
            let c = c as usize;
            if d > best[c] >> 8 || d > most {
                continue;
            }
            let mut reach = |o: usize, nd: u32, k: u8| {
                if nd < best[o] >> 8 {
                    best[o] = nd << 8 | k as u32;
                    heap.push(nd, o as u32);
                }
            };
            if c >= cells {
                let k = c - cells;
                let me = &works.decks[k];
                for l in &me.links {
                    reach(cells + *l as usize, d + 10, code(works.decks[*l as usize].cell as usize, me.cell as usize));
                }
                for o in &me.ground {
                    reach(*o as usize, d + 12, 10 + code(*o as usize, me.cell as usize));
                }
                for r in entry.iter().filter(|r| r.1 == k as u32) {
                    reach(r.0 as usize, d + r.2, 9);
                }
                continue;
            }
            if !special[c] {
                for i in 0..8 {
                    let cost = costs[c][i];
                    if cost < SHUT.min(OUTSIDE) {
                        reach(c.wrapping_add_signed(around[i]), d + cost as u32, BACK[i]);
                    }
                }
                continue;
            }
            for (i, cost) in costs[c].iter().enumerate() {
                if *cost == OUTSIDE {
                    continue;
                }
                let o = c.wrapping_add_signed(around[i]);
                if i < 4 {
                    if let Some(s) = works.site(o).filter(|s| s.deck != NONE && works.decks[s.deck as usize].ground.contains(&(c as u32))) {
                        reach(cells + s.deck as usize, d + 12, 10 + code(o, c));
                    }
                }
                if *cost != SHUT {
                    let gate = |c: usize| works.site(c).map_or(NONE, |s| s.gate);
                    let toll = if works.tolls.is_empty() || gate(o) == NONE || gate(c) != NONE { 0 } else { works.tolls[gate(o) as usize] };
                    reach(o, d + *cost as u32 + toll, BACK[i]);
                }
            }
            if let Ok(i) = entry.binary_search_by_key(&(c as u32), |e| e.0) {
                reach(cells + entry[i].1 as usize, d + entry[i].2, 9);
            }
        }
        let way = |b: &u32| if *b == FAR { 0 } else { *b as u8 };
        Flow { ground: best[..cells].iter().map(way).collect(), deck: best[cells..].iter().map(way).collect() }
    }

    /// As `flow_for` was first written: what that must give.
    #[cfg(test)]
    pub fn flow_plain(&self, class: Climber, goal: (f32, f32), most: f32) -> Flow {
        let (n, cells) = (self.n as i32, self.n * self.n);
        let most = if most == f32::MAX { u32::MAX } else { (most * 2.5) as u32 };
        let paths = &self.paths[class as usize];
        let works = &self.works;
        let mut dist = vec![u32::MAX; cells + works.decks.len()];
        let mut dir = vec![0u8; cells + works.decks.len()];
        let g = self.cell(goal.0, goal.1);
        let mut heap = Buckets::new();
        dist[g] = 0;
        heap.push(0, g as u32);
        let code = |from: usize, to: usize| -> u8 {
            let d = (to as i32 % n - from as i32 % n, to as i32 / n - from as i32 / n);
            NEIGHBOURS.iter().position(|v| *v == d).unwrap() as u8 + 1
        };
        let mut entry: Vec<(u32, u32, u32)> = works.ramps.iter().map(|r| (r.entry, r.exit, (r.rise * 5.6 + 25.0) as u32)).collect();
        entry.sort();
        while let Some((d, c)) = heap.pop() {
            let c = c as usize;
            if d > dist[c] || d > most {
                continue;
            }
            let mut reach = |o: usize, nd: u32, k: u8| {
                if nd < dist[o] {
                    (dist[o], dir[o]) = (nd, k);
                    heap.push(nd, o as u32);
                }
            };
            if c >= cells {
                let k = c - cells;
                let me = &works.decks[k];
                for l in &me.links {
                    reach(cells + *l as usize, d + 10, code(works.decks[*l as usize].cell as usize, me.cell as usize));
                }
                for o in &me.ground {
                    reach(*o as usize, d + 12, 10 + code(*o as usize, me.cell as usize));
                }
                for r in entry.iter().filter(|r| r.1 == k as u32) {
                    reach(r.0 as usize, d + r.2, 9);
                }
                continue;
            }
            for (i, cost) in paths[c * 8..c * 8 + 8].iter().enumerate() {
                if *cost == OUTSIDE {
                    continue;
                }
                let o = (c as i32 + NEIGHBOURS[i].1 * n + NEIGHBOURS[i].0) as usize;
                if i < 4 {
                    if let Some(s) = works.site(o).filter(|s| s.deck != NONE && works.decks[s.deck as usize].ground.contains(&(c as u32))) {
                        reach(cells + s.deck as usize, d + 12, 10 + code(o, c));
                    }
                }
                if *cost != SHUT {
                    let gate = |c: usize| works.site(c).map_or(NONE, |s| s.gate);
                    let toll = if works.tolls.is_empty() || gate(o) == NONE || gate(c) != NONE { 0 } else { works.tolls[gate(o) as usize] };
                    reach(o, d + *cost as u32 + toll, BACK[i]);
                }
            }
            if let Ok(i) = entry.binary_search_by_key(&(c as u32), |e| e.0) {
                reach(cells + entry[i].1 as usize, d + entry[i].2, 9);
            }
        }
        let deck = dir.split_off(cells);
        Flow { ground: dir, deck }
    }

    /// Direction for a man who follows a flow field from wherever he stands, 0 if there is none.
    pub fn follow(&self, f: &Flow, p: &[f32; 3]) -> [f32; 2] {
        let c = self.cell(p[0], p[2]);
        let to = |q: (f32, f32)| {
            let (dx, dz) = (q.0 - p[0], q.1 - p[2]);
            let l = dx.hypot(dz).max(0.05);
            [dx / l, dz / l]
        };
        let next = |c: usize, k: u8| (c as i32 + NEIGHBOURS[k as usize - 1].0 + NEIGHBOURS[k as usize - 1].1 * self.n as i32) as usize;
        let middle = |c: usize| ((c % self.n) as f32 * CELL + 2.0, (c / self.n) as f32 * CELL + 2.0);
        if !self.works.cell.is_empty() {
            let deck = self.deck_at(p[0], p[2], p[1]);
            if deck == NONE {
                let r = self.ramp_at(p[0], p[2], p[1]);
                if r != NONE {
                    let r = &self.works.ramps[r as usize];
                    if let Some(v) = r.lead(p, f.ground[r.entry as usize] == 9) {
                        return v;
                    }
                }
            } else {
                // The directions count from the middle of that floor, which may lie in the next cell.
                let c = self.works.decks[deck as usize].cell as usize;
                return match f.deck[deck as usize] {
                    0 => [0.0; 2],
                    9 => {
                        let r = self.works.ramps.iter().find(|r| r.exit == deck);
                        r.and_then(|r| r.lead(p, false)).unwrap_or([0.0; 2])
                    }
                    k if k > 10 => to(middle(next(c, k - 10))),
                    k => self.works.site(next(c, k)).filter(|s| s.deck != NONE).map_or([0.0; 2], |s| to(self.works.decks[s.deck as usize].at)),
                };
            }
        }
        match f.ground[c] {
            // Pushed into a blocked cell, for example beside the stairs: out to the nearest open one.
            0 if self.blocked[c] => {
                let open = NEIGHBOURS.iter().map(|d| (c as i32 + d.0 + d.1 * self.n as i32) as usize).filter(|o| f.ground.get(*o).is_some_and(|k| *k != 0));
                let far = |o: &usize| (middle(*o).0 - p[0]).hypot(middle(*o).1 - p[2]);
                open.min_by(|a, b| far(a).total_cmp(&far(b))).map_or([0.0; 2], |o| to(middle(o)))
            }
            0 => [0.0; 2],
            9 => self.works.ramps.iter().find(|r| r.entry == c as u32).and_then(|r| r.lead(p, true)).unwrap_or([0.0; 2]),
            k if k > 10 => to(middle(next(c, k - 10))),
            k => {
                let (dx, dz) = NEIGHBOURS[k as usize - 1];
                let l = ((dx * dx + dz * dz) as f32).sqrt();
                [dx as f32 / l, dz as f32 / l]
            }
        }
    }
}


#[cfg(test)]
mod tests;
