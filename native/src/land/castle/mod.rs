//! Castles, one kind per race: walls with a walkable top, stairs, gates, bridges, buildings and shooting posts.
//! The Human city is square and built cell by cell here; the round Elf city and the crooked Necropolis are laid out in `cities.rs`.
//! Everything stands on the 4 m cells of the terrain. Local axes: +z is the front, x runs along it; `yaw` turns them into the world in quarter turns.
use crate::land::world::{CELL, NEIGHBOURS, Terrain, fbm, wild::Climber};
use std::cmp::Reverse;
mod cities;
use std::collections::{BinaryHeap, VecDeque};

pub const NONE: u32 = u32::MAX;
/// Rise of a terrace, just below the 6 m walkway of the wall that holds it, so its wall can be mounted from inside.
const TIER: f32 = 5.5;
const WALK: f32 = 6.0;
/// Height of the crag above the land, three flights of the grand stairs.
const CRAG: f32 = 16.5;
const FLIGHTS: i32 = 3;
const FLIGHT: f32 = 16.0;
/// Highest step a man takes without jumping.
pub const STEP: f32 = 0.65;

/// Half widths in cells: outer wall; inner ward (half width, back, front); keep terrace (half width, back, front).
#[derive(Clone, Copy)]
pub struct Plan {
    pub half: i32,
    ward: (i32, i32, i32),
    keep: (i32, i32, i32),
}

pub const BORDER: Plan = Plan { half: 20, ward: (12, -15, 7), keep: (6, -14, -3) };
pub const CAPITAL: Plan = Plan { half: 26, ward: (14, -19, 7), keep: (6, -14, -3) };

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
    rect: [f32; 4],
    /// Smaller than `rect` where a low rail keeps men from walking off.
    rail: [f32; 4],
    links: Vec<u32>,
    /// Ground cells that can be stepped on from here.
    ground: Vec<u32>,
    ring: u32, // index within its castle's outer ring, NONE on terraces
    /// The walkable ground in castles that are not square; `rect` and `rail` are not used then.
    strips: Vec<Strip>,
}

/// Straight stretch of a wall walk, platform or bridge.
#[derive(Clone, Copy)]
struct Strip {
    a: (f32, f32),
    b: (f32, f32),
    y: (f32, f32),
    /// Half width of the floor.
    w: f32,
    /// Half width of the solid wall below, 0 if one can walk under it.
    thick: f32,
}

impl Strip {
    /// Distance to the middle line, and how far along it.
    fn near(&self, x: f32, z: f32) -> (f32, f32) {
        let (dx, dz) = (self.b.0 - self.a.0, self.b.1 - self.a.1);
        let k = (((x - self.a.0) * dx + (z - self.a.1) * dz) / (dx * dx + dz * dz).max(1e-6)).clamp(0.0, 1.0);
        ((x - self.a.0 - dx * k).hypot(z - self.a.1 - dz * k), k)
    }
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
    /// Stands at any angle, so the way to its lowest step is part of it.
    mouth: bool,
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
    cell: Vec<u16>,
    sites: Vec<Site>,
    pub decks: Vec<Deck>,
    pub ramps: Vec<Ramp>,
    blocks: Vec<Block>,
    pub gates: Vec<Gate>,
    pub pieces: Vec<Piece>,
    pub castles: Vec<Castle>,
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

fn inside(r: &[f32; 4], x: f32, z: f32) -> bool {
    x >= r[0] && z >= r[1] && x <= r[2] && z <= r[3]
}

/// Height above the outer ward at a local place. The second value is how strongly the castle shapes the land there.
fn shape(plan: &Plan, x: f32, z: f32, seed: u32) -> (f32, f32) {
    let c = |i: i32| i as f32 * CELL;
    let edge = c(plan.half) + 6.0;
    let out = x.abs().max(z.abs()) - edge;
    // Cliffs with a ragged edge.
    let rough = 5.0 + 9.0 * fbm(x / 26.0, z / 26.0, 3, seed);
    let mut y = -CRAG * step(0.0, 9.0, out - rough.max(0.0));
    let stairs = |across: f32, along: f32, top: f32, from: f32, flights: f32| {
        (across.abs() <= 6.1 && along >= from - 0.1 && along <= from + flights * FLIGHT + 0.1).then(|| top - (along - from) / FLIGHT * TIER)
    };
    for (across, along) in [(x, z), (z, x), (z, -x)] {
        if let Some(h) = stairs(across, along, 0.0, edge, FLIGHTS as f32) {
            y = y.max(h);
        } else if across.abs() <= 6.1 && along > edge && along < edge + 56.0 {
            y = -CRAG;
        }
    }
    let within = |w: (i32, i32, i32), front: f32| x.abs() <= c(w.0) - 1.9 && z >= c(w.1) + 1.9 && z <= c(w.2) - 1.9 || x.abs() <= 6.1 && z >= 0.0 + c(w.2) - 2.1 && z <= c(w.2) + front + 0.1;
    if within(plan.ward, 6.0) {
        y = TIER;
    } else if let Some(h) = stairs(x, z, TIER, c(plan.ward.2) + 6.0, 1.0) {
        y = h;
    }
    if within(plan.keep, 2.0) {
        y = 2.0 * TIER;
    } else if let Some(h) = stairs(x, z, 2.0 * TIER, c(plan.keep.2) + 2.0, 1.0) {
        y = h;
    }
    (y, 1.0 - step(52.0, 68.0, out))
}

/// Shapes the land for a castle and lists its parts. Call before `rebuild_blocked`; `finish` completes it afterwards. `race`: 0 Human, 1 Elf, 2 Necropolis.
pub fn found(t: &mut Terrain, near: (f32, f32), yaw: u32, race: u32, plan: Plan, seed: u32) -> (f32, f32) {
    let snap = |v: f32| (v / CELL).floor() * CELL + CELL / 2.0;
    let p = (snap(near.0), snap(near.1));
    let turn = [(0.0, 1.0), (1.0, 0.0), (0.0, -1.0), (-1.0, 0.0)][yaw as usize % 4];
    let row = plan.half + 2; // of the elves' gates
    let level = t.height(p.0, p.1).max(4.0) + [CRAG, 4.0, 3.0][race as usize % 3];
    let w = t.n + 1;
    for i in 0..t.h.len() {
        let (x, z) = local(p, turn, (i % w) as f32 * CELL, (i / w) as f32 * CELL);
        let (y, k) = match race {
            1 => cities::elf_land(row, x, z),
            2 => cities::undead_land(x, z, seed),
            _ => shape(&plan, x, z, seed),
        };
        if k > 0.0 {
            t.h[i] = (level + y) * k + t.h[i] * (1.0 - k);
        }
    }
    if t.works.cell.is_empty() {
        t.works.cell = vec![0; t.n * t.n];
        t.works.sites.push(EMPTY);
    }
    let (flag, half) = match race {
        1 => ((0.0, 24.0), row as f32 * CELL + 2.0),
        2 => ((0.0, 14.0), 100.0),
        _ => ((0.0, (plan.ward.2 - 3) as f32 * CELL), plan.half as f32 * CELL + 2.0),
    };
    let flag = world(p, turn, flag.0, flag.1);
    let id = t.works.castles.len() as u8;
    t.works.castles.push(Castle { centre: p, flag, turn, half, level, race, posts: vec![], ramps: vec![], ring: vec![], next: vec![] });
    let mason = Mason { t, p, turn, yaw: yaw as f32 * 90.0, level, id, rng: seed | 1 };
    match race {
        1 => mason.elf_city(row),
        2 => mason.undead_city(),
        _ => mason.build(&plan),
    }
    flag
}

struct Mason<'a> {
    t: &'a mut Terrain,
    p: (f32, f32),
    turn: (f32, f32),
    yaw: f32,
    level: f32,
    id: u8,
    rng: u32,
}

impl Mason<'_> {
    fn rand(&mut self) -> f32 {
        self.rng ^= self.rng << 13;
        self.rng ^= self.rng >> 17;
        self.rng ^= self.rng << 5;
        (self.rng >> 8) as f32 / (1u32 << 24) as f32
    }

    fn cell(&self, i: i32, j: i32) -> usize {
        let q = world(self.p, self.turn, i as f32 * CELL, j as f32 * CELL);
        self.t.cell(q.0, q.1)
    }

    fn put(&mut self, id: &'static str, x: f32, y: f32, z: f32, side: u32, scale: [f32; 3]) {
        let q = world(self.p, self.turn, x, z);
        self.t.works.pieces.push(Piece { id, pos: [q.0, self.level + y, q.1], yaw: (self.yaw + side as f32 * 90.0) % 360.0, scale, castle: self.id, gate: NONE });
    }

    fn site(&mut self, cell: usize) -> &mut Site {
        let w = &mut self.t.works;
        if w.cell[cell] == 0 {
            w.cell[cell] = w.sites.len() as u16;
            w.sites.push(EMPTY);
        }
        &mut w.sites[w.cell[cell] as usize]
    }

    fn block(&mut self, i: i32, j: i32, top: f32) {
        let (c, top) = (self.cell(i, j), self.level + top);
        self.t.built[c] = true;
        let s = self.site(c);
        s.top = s.top.max(top);
        s.fine = false;
    }

    /// Wall top on cell (i, j) of a stretch whose outer side is `side`; `z` is the walkable depth, inner to outer.
    fn deck(&mut self, i: i32, j: i32, y: f32, sides: &[u32], z: (f32, f32), terrace: bool) {
        let c = self.cell(i, j);
        let (mut a, mut b) = ([-2.0f32, -2.0, 2.0, 2.0], [-2.0f32, -2.0, 2.0, 2.0]);
        for s in sides {
            // Local limits towards the outer side and, for the rail, towards the inner one.
            let (k, sign) = [(1, 1.0), (0, 1.0), (1, -1.0), (0, -1.0)][*s as usize];
            let (outer, inner) = if sign > 0.0 { (k + 2, k) } else { (k, k + 2) };
            a[outer] = sign * z.1;
            b[outer] = sign * z.1;
            if !terrace && sides.len() == 1 {
                b[inner] = sign * z.0;
            }
        }
        let (x0, z0) = (i as f32 * CELL, j as f32 * CELL);
        let turn = |r: [f32; 4]| {
            let (p, q) = (world(self.p, self.turn, x0 + r[0], z0 + r[1]), world(self.p, self.turn, x0 + r[2], z0 + r[3]));
            [p.0.min(q.0) - 0.01, p.1.min(q.1) - 0.01, p.0.max(q.0) + 0.01, p.1.max(q.1) + 0.01]
        };
        let (rect, rail) = (turn(a), turn(b));
        let k = self.t.works.decks.len() as u32;
        let at = ((rail[0] + rail[2]) / 2.0, (rail[1] + rail[3]) / 2.0);
        let y = self.level + y + WALK;
        self.t.works.decks.push(Deck { cell: c as u32, y, castle: self.id, dead: false, at, rect, rail, links: vec![], ground: vec![], ring: NONE, strips: vec![] });
        self.t.built[c] = true;
        let s = self.site(c);
        s.deck = k;
        s.top = y + 0.9;
    }

    /// Point of a square ring: `a` along side `s` (0 front, 1 right, 2 back, 3 left), `d` outwards from the ring's middle.
    fn along(s: u32, a: f32, d: f32) -> (f32, f32) {
        [(a, d), (d, -a), (-a, -d), (-d, a)][s as usize]
    }

    fn build(mut self, plan: &Plan) {
        self.outer_wall(plan.half);
        let (w, back, front) = plan.ward;
        self.terrace(w, back, front, 0.0, true);
        let (kw, kb, kf) = plan.keep;
        self.terrace(kw, kb, kf, TIER, false);
        // The landmark fills the upper terrace.
        let mid = (kb + kf) as f32 / 2.0 * CELL;
        self.put("B18", 0.0, 2.0 * TIER, mid - 4.0, 0, [1.0, 1.45, 1.0]);
        for i in -3..=3 {
            for j in kb + 1..=kf - 3 {
                self.block(i, j, 2.0 * TIER + 24.0);
            }
        }
        // Slender spires crowd the skyline.
        let h = plan.half - 2;
        for (i, j) in [(h, h), (-h, h), (h, -h), (-h, -h)] {
            self.put("B17", i as f32 * CELL, 0.0, j as f32 * CELL, 0, [0.9, 1.0, 0.9]);
            self.block(i, j, 30.0);
        }
        for (s, n) in [(-1.0f32, 3u32), (1.0, 1)] {
            for (k, j) in (back + 2..front - 3).step_by(3).enumerate() {
                let i = s as i32 * (w - 2);
                if w - 3 > kw {
                    self.house(i.min(i - s as i32), j, TIER, n, k % 3 == 0);
                }
            }
        }
        self.town(plan);
        self.adorn(plan.half, plan.ward, plan.keep);
    }

    fn outer_wall(&mut self, h: i32) {
        for s in 0..4u32 {
            let gate = s != 2;
            let mut i = -h + 1;
            while i < h {
                let cell = |a: i32, d: i32| { let q = Self::along(s, a as f32, d as f32); (q.0 as i32, q.1 as i32) };
                let at = |a: f32, d: f32| Self::along(s, a * CELL, d * CELL);
                let (p, len) = if gate && i == -1 { ("B05", 3) } else if i == h / 2 || i == -h / 2 || !gate && i == 0 { ("B08", 1) }
                    else if [4, 13 + (h - 20) / 2, -5, -14 - (h - 20) / 2].contains(&i) { ("B04", 2) } else if i.rem_euclid(3) == 1 { ("B02", 1) } else { ("B01", 1) };
                let q = at(i as f32 + (len - 1) as f32 / 2.0, h as f32);
                self.put(p, q.0, 0.0, q.1, s, [1.0; 3]);
                for k in i..i + len {
                    let c = cell(k, h);
                    self.deck(c.0, c.1, 0.0, &[s], if p == "B05" { (-2.0, 0.65) } else { (-1.28, 1.5) }, false);
                    if p == "B01" || p == "B02" || p == "B04" {
                        let deck = self.t.works.decks.len() as u32 - 1;
                        for x in [-1.0, 1.0] {
                            let q = at(k as f32 + x / CELL, h as f32 + 0.95 / CELL);
                            let at = world(self.p, self.turn, q.0, q.1);
                            self.t.works.castles[self.id as usize].posts.push(Post { deck, at });
                        }
                    }
                }
                if p == "B05" {
                    self.gatehouse(s, 0, h, 0.0);
                } else if p == "B04" {
                    self.ramp(s, i, h);
                }
                i += len;
            }
            let c = Self::along(s, h as f32, h as f32);
            self.put("B07", c.0 * CELL, 0.0, c.1 * CELL, s, [1.0; 3]);
            self.deck(c.0 as i32, c.1 as i32, 0.0, &[s, (s + 1) % 4], (-1.28, 1.5), false);
        }
        // Grand stairs up the crag to each gate.
        for s in [0, 1, 3] {
            for k in 0..FLIGHTS {
                let q = Self::along(s, 0.0, h as f32 * CELL + 6.0 + FLIGHT * (k as f32 + 0.5));
                self.put("B19", q.0, -TIER * (k as f32 + 1.0), q.1, s, [1.0; 3]);
            }
        }
    }

    /// Door leaves in the passage and the blocked cells of both gate towers.
    fn gatehouse(&mut self, s: u32, mid: i32, row: i32, y: f32) {
        for a in [-1, 1] {
            for d in [-1, 1] {
                let c = Self::along(s, (mid + a) as f32, (row + d) as f32);
                self.block(c.0 as i32, c.1 as i32, y + 9.0);
            }
        }
        let at = Self::along(s, mid as f32, row as f32);
        let c = self.cell(at.0 as i32, at.1 as i32);
        self.t.built[c] = false;
        let k = self.t.works.gates.len() as u32;
        self.site(c).gate = k;
        let q = Self::along(s, mid as f32 * CELL, row as f32 * CELL + 1.2);
        self.put("B06", q.0, y, q.1, s, [1.0; 3]);
        let piece = self.t.works.pieces.last_mut().unwrap();
        piece.gate = k;
        let pos = piece.pos;
        let (a, b) = (world(self.p, self.turn, 0.0, 0.0), Self::along(s, 0.0, 1.0));
        let b = world(self.p, self.turn, b.0, b.1);
        self.t.works.gates.push(Gate { cell: c as u32, pos, out: (b.0 - a.0, b.1 - a.1), castle: self.id });
    }

    fn ramp(&mut self, s: u32, i: i32, row: i32) {
        let at = |a: f32, d: f32| Self::along(s, a, d);
        let c = |a: i32, d: i32| { let q = at(a as f32, d as f32); (q.0 as i32, q.1 as i32) };
        let mid = at((i as f32 + 0.5) * CELL, row as f32 * CELL);
        let k = self.t.works.ramps.len() as u32;
        for a in [i, i + 1] {
            let q = c(a, row - 1);
            let cell = self.cell(q.0, q.1);
            self.t.built[cell] = true;
            self.site(cell).ramp = k;
            self.site(cell).top = self.level + 3.0;
            let q = c(a, row);
            let cell = self.cell(q.0, q.1);
            self.site(cell).ramp = k;
        }
        let entry = c(i - 1, row - 1);
        let entry = self.cell(entry.0, entry.1);
        let exit = c(i + 1, row);
        let exit = self.cell(exit.0, exit.1);
        let exit = self.site(exit).deck;
        let turn = [(0.0f32, 1.0f32), (1.0, 0.0), (0.0, -1.0), (-1.0, 0.0)][s as usize];
        // Angles add up: the castle's turn and the side's turn.
        let turn = (self.turn.0 * turn.1 + self.turn.1 * turn.0, self.turn.1 * turn.1 - self.turn.0 * turn.0);
        let at = world(self.p, self.turn, mid.0, mid.1);
        self.t.works.ramps.push(Ramp { at, turn, base: self.level, entry: entry as u32, exit, foot: world(at, turn, -6.0, -4.0), mouth: false });
        self.t.works.castles[self.id as usize].ramps.push(k);
    }

    /// Wall around a terrace, whose ground is `y` + TIER; it holds the slope and can be mounted from inside.
    fn terrace(&mut self, w: i32, back: i32, front: i32, y: f32, gate: bool) {
        for i in -w..=w {
            for j in back..=front {
                let sides: Vec<u32> = [(j == front, 0), (i == w, 1), (j == back, 2), (i == -w, 3)].iter().filter(|s| s.0).map(|s| s.1).collect();
                if sides.is_empty() || j == front && i.abs() <= 1 {
                    continue;
                }
                let (x, z) = (i as f32 * CELL, j as f32 * CELL);
                if sides.len() == 2 {
                    let s = if sides[0] == 0 && sides[1] == 3 { 3 } else { sides[0] };
                    self.put("B17", x, y, z, s, if gate { [0.9, 0.72, 0.9] } else { [1.0; 3] });
                    self.block(i, j, y + 26.0);
                    continue;
                }
                let k = if sides[0] % 2 == 0 { i } else { j };
                let slim = !gate && j == front && k.abs() == 2 || gate && k == (if sides[0] % 2 == 0 { 0 } else { (front + back) / 2 });
                if slim {
                    self.put("B17", x, y, z, sides[0], if gate { [0.8, 0.62, 0.8] } else { [0.62, 0.55, 0.62] });
                    self.block(i, j, y + 20.0);
                    continue;
                }
                self.put(if k.rem_euclid(3) == 0 { "B02" } else { "B01" }, x, y, z, sides[0], [1.0; 3]);
                self.deck(i, j, y, &sides, (-2.0, 1.5), true);
            }
        }
        let z = front as f32 * CELL;
        if gate {
            self.put("B05", 0.0, y + TIER, z, 0, [1.0; 3]);
            for i in [-1, 1] {
                self.block(i, front, y + TIER + 9.0);
            }
            self.gatehouse(0, 0, front, y + TIER);
        }
        self.put("B19", 0.0, y, z + if gate { 6.0 } else { 2.0 } + FLIGHT / 2.0, 0, [1.0; 3]);
    }

    /// A house on the cells (i, j) to (i + 1, j + 1).
    fn house(&mut self, i: i32, j: i32, y: f32, side: u32, tall: bool) {
        let r = self.rand();
        let id = if tall || r < 0.26 { "B12" } else if r < 0.58 { "B13" } else if r < 0.94 { "B11" } else { "B14" };
        let up = match id { "B14" => 1.0, "B13" => 1.0 + 0.2 * self.rand(), _ => 1.1 + 0.45 * self.rand() };
        self.put(id, (i as f32 + 0.5) * CELL, y, (j as f32 + 0.5) * CELL, side, [1.08, up, 1.12]);
        for (a, b) in [(0, 0), (1, 0), (0, 1), (1, 1)] {
            self.block(i + a, j + b, y + if id == "B14" { 3.0 } else { 7.0 });
        }
    }

    /// Rows of houses between the road along the wall, the avenue and the inner ward.
    fn town(&mut self, plan: &Plan) {
        let (h, (w, back, front)) = (plan.half, plan.ward);
        for j in (front + 2..h - 4).step_by(3) {
            for s in [-1, 1] {
                for k in 0.. {
                    // Blocks of two houses, then a lane; the avenue in the middle stays free.
                    let i = 3 + k / 2 * 5 + k % 2 * 2;
                    if i + 1 > h - 4 {
                        break;
                    }
                    // The roads from the side gates stay free as well.
                    let a = if s > 0 { i } else { -i - 1 };
                    self.house(a, j, 0.0, if (j - front) % 2 == 0 { 0 } else { 2 }, (i + j) % 7 == 0);
                }
            }
        }
        for j in (back..front).step_by(3) {
            if j <= 2 && j + 1 >= -2 {
                continue;
            }
            for i in (w + 2..h - 4).step_by(3) {
                self.house(i, j, 0.0, 3, (i + j) % 5 == 0);
                self.house(-i - 1, j, 0.0, 1, (i + j) % 4 == 0);
            }
        }
    }
}

/// Completes the walking graph once blocked cells are known.
pub fn finish(t: &mut Terrain) {
    let mut works = std::mem::take(&mut t.works);
    let n = t.n as i32;
    for k in 0..works.decks.len() {
        let (c, y, castle) = (works.decks[k].cell as i32, works.decks[k].y, works.decks[k].castle);
        if !works.decks[k].strips.is_empty() {
            cities::link(t, &mut works, k);
            continue;
        }
        for (dx, dz) in &NEIGHBOURS[..4] {
            let o = (c + dx + dz * n) as usize;
            let d = works.sites[works.cell[o] as usize].deck;
            if d != NONE && works.decks[d as usize].castle == castle && (works.decks[d as usize].y - y).abs() < STEP {
                works.decks[k].links.push(d);
            } else if d == NONE && !t.blocked[o] {
                let h = t.height((o as i32 % n) as f32 * CELL + 2.0, (o as i32 / n) as f32 * CELL + 2.0);
                if (h - y).abs() < STEP {
                    works.decks[k].ground.push(o as u32);
                }
            }
        }
    }
    for i in 0..works.castles.len() {
        routes(&mut works, i);
    }
    t.works = works;
}

/// Ways along the wall tops of a castle.
fn routes(works: &mut Works, i: usize) {
    {
        // The outer ring is what the stairs lead to.
        let mut ring: Vec<u32> = vec![];
        for d in works.decks.iter_mut().filter(|d| d.castle as usize == i) {
            d.ring = NONE;
        }
        let mut todo: Vec<u32> = works.castles[i].ramps.iter().map(|r| works.ramps[*r as usize].exit).collect();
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

impl Ramp {
    /// Height of the stairs at a place, None beside them.
    fn height(&self, x: f32, z: f32) -> Option<f32> {
        let (x, z) = local(self.at, self.turn, x, z);
        if !(-3.62..=-1.2).contains(&z) || !(-4.05..=3.92).contains(&x) || z > -1.6 && x < 2.2 {
            return None;
        }
        Some(self.base + ((x + 3.8) / 6.0).clamp(0.0, 1.0) * WALK)
    }

    /// Is a man on the stairs, or right in front of the lowest step?
    fn carries(&self, x: f32, z: f32, y: f32) -> bool {
        if let Some(h) = self.height(x, z) {
            return (y - h).abs() < STEP;
        }
        let (x, z) = local(self.at, self.turn, x, z);
        self.mouth && (y - self.base).abs() < 1.0 && x < -3.9 && z < -1.5 && (x + 5.4).hypot(z + 3.2) < 3.2
    }

    /// The free half of the cells the stairs stand on.
    fn beside(&self, x: f32, z: f32) -> bool {
        local(self.at, self.turn, x, z).1 < -3.62
    }

    /// Direction for a man on or beside the stairs. None when he is through.
    pub fn lead(&self, p: &[f32; 3], up: bool) -> Option<[f32; 2]> {
        let (x, z) = local(self.at, self.turn, p[0], p[2]);
        let high = p[1] > self.base + WALK - 0.3;
        let to = if up {
            if high && z > -1.0 { return None } else if high && x > 2.4 { (2.9, 0.2) } else if self.mouth && !high && x > -4.2 && z < -3.5 { (-5.4, -4.5) } else if x < -3.8 && (z + 2.7).abs() > 0.45 { (-4.4, -2.7) } else { (3.1, -2.7) }
        } else if high && z > -1.5 {
            if (x - 3.05).abs() > 0.4 { (3.05, z.max(-0.6)) } else { (3.05, -2.7) }
        } else if x > -4.1 { (-4.9, -2.7) } else { return None };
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

    fn site(&self, c: usize) -> Option<&Site> {
        match self.cell.get(c) {
            None | Some(0) => None,
            Some(k) => Some(&self.sites[*k as usize]),
        }
    }
}

impl Terrain {
    /// A stretch of wall falls: its cells become open ground, and the ways along the top end there.
    pub fn breach(&mut self, k: usize) {
        let p = self.works.pieces[k].clone();
        let a = p.yaw.to_radians();
        let turn = (a.sin(), a.cos());
        if !crate::sim::siege::soft(p.id) {
            // A house: its ground is open again.
            for i in -2..=2 {
                for j in -2..=2 {
                    let c = self.cell(p.pos[0] + i as f32 * CELL, p.pos[2] + j as f32 * CELL);
                    let mid = ((c % self.n) as f32 * CELL + 2.0, (c / self.n) as f32 * CELL + 2.0);
                    let (x, z) = local((p.pos[0], p.pos[2]), turn, mid.0, mid.1);
                    let Some(s) = self.works.site(c).copied() else { continue };
                    let own = if s.block == NONE { s.top > f32::MIN && x.abs() < 4.0 && z.abs() < 4.0 } else {
                        let at = self.works.blocks[s.block as usize].at;
                        s.fine && (at.0 - p.pos[0]).hypot(at.1 - p.pos[2]) < 0.8
                    };
                    if own && s.deck == NONE && s.ramp == NONE && s.gate == NONE {
                        self.works.cell[c] = 0;
                        self.built[c] = false;
                    }
                }
            }
            self.rebuild_blocked();
            return;
        }
        let (long, deep) = ((2.0 * p.scale[0]).max(2.2) + 0.5, 4.3);
        let mut gone = vec![];
        for i in -8..=8 {
            for j in -8..=8 {
                let c = self.cell(p.pos[0] + i as f32, p.pos[2] + j as f32);
                let mid = ((c % self.n) as f32 * CELL + 2.0, (c / self.n) as f32 * CELL + 2.0);
                let (x, z) = local((p.pos[0], p.pos[2]), turn, mid.0, mid.1);
                let Some(s) = self.works.site(c) else { continue };
                if x.abs() <= long && z.abs() <= deep && s.deck != NONE && s.ramp == NONE && s.gate == NONE && !gone.contains(&c) {
                    gone.push(c);
                }
            }
        }
        for c in &gone {
            let s = *self.works.site(*c).unwrap();
            let d = s.deck as usize;
            if self.works.decks[d].cell as usize == *c {
                self.works.decks[d].dead = true;
                self.works.decks[d].links.clear();
                self.works.decks[d].ground.clear();
                self.works.decks.iter_mut().for_each(|o| o.links.retain(|l| *l != d as u32));
            }
            if s.block == NONE {
                self.works.cell[*c] = 0;
                self.built[*c] = false;
            } else {
                // A house stays where the wall stood.
                let i = self.works.cell[*c] as usize;
                self.works.sites[i].deck = NONE;
            }
        }
        self.rebuild_blocked();
        routes(&mut self.works, p.castle as usize);
    }

    /// Ground, stairs or wall top under a man whose feet are at height `y`.
    pub fn floor(&self, x: f32, z: f32, y: f32) -> f32 {
        let h = self.ground_at(x, z, y);
        let Some(s) = self.works.site(self.cell(x, z)) else { return h };
        let mut best = h;
        if s.deck != NONE {
            let d = &self.works.decks[s.deck as usize];
            let top = d.height(x, z);
            if y >= top - STEP && if d.strips.is_empty() { inside(&d.rect, x, z) } else { d.strips.iter().any(|s| s.near(x, z).0 <= s.thick.max(s.w + 0.1)) } {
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
        if s.deck != NONE && !self.works.decks[s.deck as usize].strips.is_empty() {
            let d = &self.works.decks[s.deck as usize];
            let top = d.height(x, z);
            // Off a wall or bridge only in the air.
            if y >= top - STEP && (free || d.holds(x, z, 0.0) && y - top < 0.9) {
                return true;
            }
        }
        if s.gate != NONE && shut.get(s.gate as usize).copied().unwrap_or(false) && !(s.deck != NONE && y >= self.works.decks[s.deck as usize].y - STEP) {
            return false;
        }
        if s.fine {
            return self.works.open(s, x, z) && (free || y - self.height(x, z) < 0.9);
        }
        if s.ramp != NONE && s.deck == NONE && self.works.ramps[s.ramp as usize].beside(x, z) {
            return free || y - self.height(x, z) < 0.9;
        }
        if s.deck != NONE && self.works.decks[s.deck as usize].strips.is_empty() {
            let d = &self.works.decks[s.deck as usize];
            if y >= d.y - STEP {
                return inside(if free { &d.rect } else { &d.rail }, x, z);
            }
        }
        !self.blocked[c] && (free || y - self.height(x, z) < 0.9)
    }

    /// Wall top a man at height `y` stands on.
    pub fn deck_at(&self, x: f32, z: f32, y: f32) -> u32 {
        self.works.site(self.cell(x, z)).filter(|s| s.deck != NONE).map_or(NONE, |s| {
            let d = &self.works.decks[s.deck as usize];
            if y >= d.height(x, z) - 0.3 && (d.strips.is_empty() || d.holds(x, z, 0.8)) { s.deck } else { NONE }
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

    /// The same for men, riders or beasts: each has cells of his own, and water costs four times the way.
    pub fn flow_for(&self, class: Climber, goal: (f32, f32), most: f32) -> Flow {
        let shut = |c: usize| self.closed[c] & class.bit() != 0;
        let (n, cells) = (self.n as i32, self.n * self.n);
        let most = if most == f32::MAX { u32::MAX } else { (most * 2.5) as u32 };
        let works = &self.works;
        let mut dist = vec![u32::MAX; cells + works.decks.len()];
        let mut dir = vec![0u8; cells + works.decks.len()];
        let g = self.cell(goal.0, goal.1);
        let mut heap = BinaryHeap::new();
        dist[g] = 0;
        heap.push(Reverse((0u32, g as u32)));
        let code = |from: usize, to: usize| -> u8 {
            let d = (to as i32 % n - from as i32 % n, to as i32 / n - from as i32 / n);
            NEIGHBOURS.iter().position(|v| *v == d).unwrap() as u8 + 1
        };
        let mut entry: Vec<(u32, u32)> = works.ramps.iter().map(|r| (r.entry, r.exit)).collect();
        entry.sort();
        while let Some(Reverse((d, c))) = heap.pop() {
            let c = c as usize;
            if d > dist[c] || d > most {
                continue;
            }
            let mut reach = |o: usize, nd: u32, k: u8| {
                if nd < dist[o] {
                    (dist[o], dir[o]) = (nd, k);
                    heap.push(Reverse((nd, o as u32)));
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
                for r in works.ramps.iter().filter(|r| r.exit == k as u32) {
                    reach(r.entry as usize, d + 40, 9);
                }
                continue;
            }
            let (cx, cz) = (c as i32 % n, c as i32 / n);
            for (i, (dx, dz)) in NEIGHBOURS.iter().enumerate() {
                let (x, z) = (cx + dx, cz + dz);
                if x < 0 || z < 0 || x >= n || z >= n {
                    continue;
                }
                let o = (z * n + x) as usize;
                if i < 4 {
                    if let Some(s) = works.site(o).filter(|s| s.deck != NONE && works.decks[s.deck as usize].ground.contains(&(c as u32))) {
                        reach(cells + s.deck as usize, d + 12, 10 + code(o, c));
                    }
                }
                if shut(o) {
                    continue;
                }
                // Never cut a blocked corner.
                if dx * dz != 0 && (shut((cz * n + x) as usize) || shut((z * n + cx) as usize)) {
                    continue;
                }
                let Some(toll) = self.toll(o, c, class) else { continue };
                reach(o, d + if dx * dz != 0 { 14 } else { 10 } + toll, code(o, c));
            }
            if let Ok(i) = entry.binary_search_by_key(&(c as u32), |e| e.0) {
                reach(cells + entry[i].1 as usize, d + 40, 9);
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
mod tests {
    use super::*;

    /// Ground plan: # wall top, S stairs, G gate, H building, x too steep, F flag, digits height in steps of 2 m.
    #[test]
    fn plan() {
        for (id, all, race) in [("L03", 1, 0), ("L04", 2, 0), ("L03", 1, 1), ("L04", 1, 1), ("L03", 1, 2)] {
            let m = crate::land::world::Map::of(id, 3, [race; 2]);
            let t = &m.terrain;
            for c in t.works.castles.iter().take(all) {
                let r = c.half as i32 / 4 + 5;
                let mut reach = 0;
                let f = t.flow_field(c.flag, f32::MAX);
                for j in (-r..=r).rev() {
                    let line: String = (-r..=r).map(|i| {
                        let q = world(c.centre, c.turn, i as f32 * CELL, j as f32 * CELL);
                        let k = t.cell(q.0, q.1);
                        reach += (f.ground[k] != 0) as u32;
                        let s = t.works.site(k);
                        if t.cell(c.flag.0, c.flag.1) == k { 'F' } else if let Some(s) = s.filter(|s| s.gate != NONE || s.ramp != NONE || s.deck != NONE) {
                            if s.gate != NONE { 'G' } else if s.ramp != NONE { 'S' } else { '#' }
                        } else if t.built[k] { 'H' } else if t.blocked[k] { 'x' } else {
                            char::from_digit(((t.height(q.0, q.1) - c.level + CRAG).max(0.0) / 2.0) as u32 % 36, 36).unwrap()
                        }
                    }).collect();
                    println!("{line}");
                }
                println!("{id} race {race}: {} pieces, {} posts, {} stairs, {reach} cells lead to the flag", t.works.pieces.len(), c.posts.len(), c.ramps.len());
                assert!(!t.is_blocked(c.flag.0, c.flag.1) && c.ramps.len() >= 12 && c.posts.len() > 120);
                for r in &c.ramps {
                    assert!(f.ground[t.works.ramps[*r as usize].entry as usize] != 0, "stairs {r} cannot be reached");
                }
                let lost = c.posts.iter().filter(|p| t.works.decks[p.deck as usize].ring == NONE).count();
                assert!(lost == 0, "{id} race {race}: {lost} posts cannot be reached");
                let (all, on) = (t.works.decks.iter().filter(|d| !d.strips.is_empty()).count(), t.works.decks.iter().filter(|d| d.ring != NONE && !d.strips.is_empty()).count());
                println!("   {on} of {all} pieces of floor hang together");
                assert!(on == all);
            }
        }
    }
}
