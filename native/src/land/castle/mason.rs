//! Tools that all three plans build with: walls with towers, gates and stairs, magic towers, streets with houses, public places.
//! Places are metres from the middle of the castle, degrees 0 = +z, 90 = +x.
use super::*;
use std::collections::{BTreeMap, BTreeSet, HashMap};

pub type P = (f32, f32);

/// Straight stretch of a wall walk, platform or bridge.
#[derive(Clone, Copy)]
pub(super) struct Strip {
    pub a: P,
    pub b: P,
    pub y: P,
    /// Half width of the floor.
    pub w: f32,
    /// Half width of the solid wall below, 0 if one can walk under it.
    pub thick: f32,
}

/// Paving is never raised more than this above the ground at its first point, in metres.
const PAVE_RAISE: f32 = 0.35;

impl Strip {
    /// Distance to the middle line, and how far along it.
    pub fn near(&self, x: f32, z: f32) -> P {
        let (dx, dz) = (self.b.0 - self.a.0, self.b.1 - self.a.1);
        let k = (((x - self.a.0) * dx + (z - self.a.1) * dz) / (dx * dx + dz * dz).max(1e-6)).clamp(0.0, 1.0);
        ((x - self.a.0 - dx * k).hypot(z - self.a.1 - dz * k), k)
    }
}

pub fn at(deg: f32, r: f32) -> P {
    (r * deg.to_radians().sin(), r * deg.to_radians().cos())
}

pub fn deg_of(a: P, b: P) -> f32 {
    (b.0 - a.0).atan2(b.1 - a.1).to_degrees()
}

pub fn far(a: P, b: P) -> f32 {
    (a.0 - b.0).hypot(a.1 - b.1)
}

pub fn toward(a: P, b: P, d: f32) -> P {
    let l = far(a, b).max(1e-6);
    (a.0 + (b.0 - a.0) / l * d, a.1 + (b.1 - a.1) / l * d)
}

/// `p` moved by `d` in the direction `deg` and `side` to the right of it (as seen from above with +z up and +x right).
pub fn go(p: P, deg: f32, d: f32, side: f32) -> P {
    let (s, c) = deg.to_radians().sin_cos();
    (p.0 + s * d + c * side, p.1 + c * d - s * side)
}

/// Does a polygon hold a place?
pub fn within(poly: &[P], p: P) -> bool {
    let n = poly.len();
    (0..n).filter(|k| { let (a, b) = (poly[*k], poly[(k + 1) % n]); (a.1 > p.1) != (b.1 > p.1) && p.0 < (b.0 - a.0) * (p.1 - a.1) / (b.1 - a.1) + a.0 }).count() % 2 == 1
}

/// Square with cut corners: `h` half width, `c` half length of its straight sides.
pub fn octagon(h: f32, c: f32) -> Vec<P> {
    vec![(-c, h), (c, h), (h, c), (h, -c), (c, -h), (-c, -h), (-h, -c), (-h, c)]
}

/// Distance from the edge of such a square, positive outside.
pub fn octagon_out(h: f32, c: f32, x: f32, z: f32) -> f32 {
    let (x, z) = (x.abs(), z.abs());
    (x - h).max(z - h).max((x + z - h - c) * std::f32::consts::FRAC_1_SQRT_2)
}

/// What stands on one side of a wall: metres along it, clockwise.
#[derive(Clone, Copy)]
pub enum On {
    /// Great gate.
    Gate(f32),
    /// Small gate, a weak spot.
    Postern(f32),
    /// Old breach closed with timber, a weak spot.
    Breach(f32),
    /// The landing of stairs; they begin at a smaller number.
    Stairs(f32),
    /// Magic tower behind the wall.
    Magic(f32),
    /// Tower in front of the wall.
    Tower(f32),
    /// Opening in the battlements where a bridge comes in from outside.
    Bridge(f32),
}

pub struct Wall {
    /// Two kinds of stretches.
    pub ids: [&'static str; 2],
    /// Ground inside, and the walk over it.
    pub y: f32,
    pub rise: f32,
    /// Id of the tower on the corners.
    pub corner: &'static str,
    /// The models are made for a walk at this height.
    pub made: f32,
    /// How much the models are stretched upwards.
    pub tall: f32,
}

pub struct Mason<'a> {
    pub t: &'a mut Terrain,
    p: P,
    turn: P,
    yaw: f32,
    level: f32,
    id: u8,
    rng: u32,
    strips: Vec<Strip>,
    posts: Vec<(P, bool, f32)>,
    stairs: Vec<(P, f32, f32, f32)>,
    /// Ground that must stay open.
    keep: Vec<Strip>,
}

impl<'a> Mason<'a> {
    pub fn new(t: &'a mut Terrain, p: P, turn: P, yaw: f32, level: f32, id: u8, rng: u32) -> Self {
        Self { t, p, turn, yaw, level, id, rng, strips: vec![], posts: vec![], stairs: vec![], keep: vec![] }
    }

    pub fn rand(&mut self) -> f32 {
        self.rng ^= self.rng << 13;
        self.rng ^= self.rng >> 17;
        self.rng ^= self.rng << 5;
        (self.rng >> 8) as f32 / (1u32 << 24) as f32
    }

    fn world(&self, p: P) -> P {
        world(self.p, self.turn, p.0, p.1)
    }

    fn cell(&self, p: P) -> usize {
        let q = self.world(p);
        self.t.cell(q.0, q.1)
    }

    /// Height of the land over the ground of the castle.
    pub fn ground(&self, p: P) -> f32 {
        let q = self.world(p);
        self.t.height(q.0, q.1) - self.level
    }

    pub fn put(&mut self, id: &'static str, p: P, y: f32, deg: f32, scale: [f32; 3]) {
        let q = self.world(p);
        self.t.works.pieces.push(Piece { id, pos: [q.0, self.level + y, q.1], yaw: (self.yaw + deg).rem_euclid(360.0), scale, castle: self.id, gate: NONE });
    }

    fn site(&mut self, cell: usize) -> &mut Site {
        let w = &mut self.t.works;
        if w.cell[cell] == 0 {
            w.cell[cell] = w.sites.len() as u32;
            w.sites.push(EMPTY);
        }
        &mut w.sites[w.cell[cell] as usize]
    }

    pub fn trunk(&mut self, p: P, r: f32) {
        let q = self.world(p);
        self.t.add_trunk(q.0, q.1, r);
    }

    /// Floor one can walk on: a bridge, a platform.
    pub fn plank(&mut self, a: P, b: P, y: P, w: f32) {
        self.strips.push(Strip { a, b, y, w, thick: 0.0 });
    }

    /// Ring of floor around a trunk or tower.
    pub fn ring(&mut self, c: P, r: f32, y: f32, w: f32) {
        let n = (r * 1.4).ceil().max(8.0) as i32;
        for i in 0..n {
            let q = |i: i32| { let q = at(360.0 / n as f32 * i as f32, r); (c.0 + q.0, c.1 + q.1) };
            self.plank(q(i), q(i + 1), (y, y), w);
        }
    }

    /// Closes the ground under a building at any angle.
    pub fn solid(&mut self, p: P, deg: f32, half: P, round: bool, top: f32) {
        let a = (self.yaw + deg).to_radians();
        let k = self.t.works.blocks.len() as u32;
        let b = Block { at: self.world(p), turn: (a.sin(), a.cos()), half, round };
        self.t.works.blocks.push(b);
        let n = ((half.0.hypot(half.1) + 0.5) / 0.8) as i32 + 1;
        let mut cells = BTreeSet::new();
        for i in -n..=n {
            for j in -n..=n {
                let q = (b.at.0 + i as f32 * 0.8, b.at.1 + j as f32 * 0.8);
                if b.covers(q.0, q.1) {
                    cells.insert(self.t.cell(q.0, q.1));
                }
            }
        }
        let top = self.level + top;
        for c in cells {
            self.t.built[c] = true;
            let s = self.site(c);
            s.top = s.top.max(top);
            // Two buildings in one cell close it completely.
            s.fine = s.block == NONE;
            s.block = k;
        }
    }

    pub fn place(&mut self, kind: u8, p: P, y: f32, deg: f32) {
        let q = self.world(p);
        self.t.works.places.push(Place { x: q.0, y: self.level + y, z: q.1, yaw: (self.yaw + deg).to_radians(), kind, castle: self.id as u32 });
    }

    // --- streets and what stands along them ---------------------------------------------------------------------------
    /// Paved way that stays free. `w`: half width.
    pub fn street(&mut self, pts: &[P], w: f32) {
        for q in pts.windows(2) {
            self.free(q[0], q[1], w);
            let (a, b) = (self.world(q[0]), self.world(q[1]));
            self.t.works.streets.push(Street { a, b, w });
            self.pave(q[0], q[1], w);
        }
    }

    /// Paving is made of pieces too, 8 m long; steep ground stays bare.
    fn pave(&mut self, a: P, b: P, w: f32) {
        let (l, lift) = (far(a, b), 0.01 * (self.t.works.streets.len() % 6) as f32);
        if l < 1.0 {
            self.level_ground(a, w);
            let y = self.over(&[a, (a.0 - w * 0.6, a.1), (a.0 + w * 0.6, a.1), (a.0, a.1 - w * 0.6), (a.0, a.1 + w * 0.6)]) + 0.07;
            return self.put("D16", a, y, 0.0, [w / 8.0, 1.0, w / 8.0]);
        }
        let n = (l / 8.0).round().max(1.0);
        let (id, made) = if w < 6.0 { ("D14", 3.6) } else { ("D15", 7.0) };
        for i in 0..n as i32 {
            let at = |f: f32| toward(a, b, l * (i as f32 + f) / n);
            let (y0, y1) = (self.ground(at(0.0)), self.ground(at(1.0)));
            if (y0 - y1).abs() < 0.12 {
                let (dx, dz) = ((a.1 - b.1) / l * w * 0.45, (b.0 - a.0) / l * w * 0.45);
                let top = self.over(&[0.0, 0.25, 0.5, 0.75, 1.0].map(|f| at(f)).iter().flat_map(|p| [*p, (p.0 + dx, p.1 + dz), (p.0 - dx, p.1 - dz)]).collect::<Vec<_>>());
                self.put(id, at(0.5), top.max(y0.max(y1)) + lift, deg_of(a, b) - 90.0, [l / n / 8.0, 1.0, w / made]);
            }
        }
    }

    /// A court is flat: rolling land under it would come up through one side of the paving.
    fn level_ground(&mut self, p: P, w: f32) {
        let (y, c, n) = (self.level + self.ground(p), self.world(p), self.t.n);
        let reach = w + 14.0;
        let span = |c: f32| (((c - reach) / CELL).ceil().max(0.0) as usize, ((c + reach) / CELL).floor().min(n as f32) as usize);
        for j in span(c.1).0..=span(c.1).1 {
            for i in span(c.0).0..=span(c.0).1 {
                let d = (i as f32 * CELL - c.0).hypot(j as f32 * CELL - c.1);
                let k = ((reach - d) / (reach - w - 6.0)).clamp(0.0, 1.0);
                let h = &mut self.t.h[j * (n + 1) + i];
                // Steps and rock nearby stay as they are.
                if (*h - y).abs() < 4.0 {
                    *h += (y - *h) * k;
                }
            }
        }
    }

    /// Height that paving needs to lie above the ground at all these points, else bare earth shows through it.
    fn over(&mut self, points: &[P]) -> f32 {
        let y = points.iter().fold(f32::MIN, |m, &p| m.max(self.ground(p)));
        y.min(self.ground(points[0]) + PAVE_RAISE)
    }

    pub fn free(&mut self, a: P, b: P, w: f32) {
        self.keep.push(Strip { a, b, y: (0.0, 0.0), w, thick: 0.0 });
    }

    /// Is there level, empty ground for a box?
    pub fn fits(&self, p: P, deg: f32, half: P) -> bool {
        let y = self.ground(p);
        let (n, m) = ((half.0 / 1.5).ceil().max(1.0), (half.1 / 1.5).ceil().max(1.0));
        let near: Vec<&Strip> = self.keep.iter().filter(|s| s.near(p.0, p.1).0 <= s.w + half.0.hypot(half.1) + 0.1).collect();
        (-n as i32..=n as i32).all(|i| (-m as i32..=m as i32).all(|j| {
            let q = go(p, deg, j as f32 / m * half.1, i as f32 / n * half.0);
            let c = self.cell(q);
            !self.t.built[c] && self.t.works.cell[c] == 0 && (self.ground(q) - y).abs() < 0.5 && near.iter().all(|s| s.near(q.0, q.1).0 > s.w)
        }))
    }

    /// Building with its door on +z. `rooms`: kinds of the places before its door.
    pub fn house(&mut self, id: &'static str, p: P, deg: f32, half: P, scale: [f32; 3], rooms: &[u8]) -> bool {
        if !self.fits(p, deg, (half.0 + 0.6, half.1 + 0.6)) {
            return false;
        }
        let y = self.ground(p);
        self.put(id, p, y, deg, scale);
        self.solid(p, deg, half, false, y + 5.0);
        for (k, kind) in rooms.iter().enumerate() {
            let side = (k as f32 - (rooms.len() as f32 - 1.0) / 2.0) * 2.6;
            self.place(*kind, go(p, deg, half.1 + 1.8, side), y, deg + 180.0);
        }
        true
    }

    /// Thing that men walk among: a field, a yard, a bench. `trunk`: thickness of what stands in its middle.
    pub fn open(&mut self, id: &'static str, p: P, deg: f32, half: P, trunk: f32, spots: &[(u8, f32, f32, f32)]) -> bool {
        if !self.fits(p, deg, half) {
            return false;
        }
        let y = self.ground(p);
        self.put(id, p, y, deg, [1.0; 3]);
        if trunk > 0.0 {
            self.trunk(p, trunk);
        }
        for (kind, x, z, turn) in spots {
            self.place(*kind, go(p, deg, *z, *x), y, deg + turn);
        }
        self.keep.push(Strip { a: go(p, deg, 0.0, -(half.0 - half.1).max(0.0)), b: go(p, deg, 0.0, (half.0 - half.1).max(0.0)), y: (0.0, 0.0), w: half.1, thick: 0.0 });
        true
    }

    pub fn field(&mut self, p: P, deg: f32) -> bool {
        self.open("D08", p, deg, (9.5, 6.5), 0.0, &[(0, -5.0, -2.0, 90.0), (0, 1.0, 2.0, 90.0), (0, 6.0, -2.0, 270.0)])
    }

    pub fn well(&mut self, p: P) -> bool {
        self.open("D09", p, 0.0, (2.2, 2.2), 1.3, &[(5, 2.3, 0.0, 270.0), (5, -2.3, 0.0, 90.0)])
    }

    pub fn bench(&mut self, p: P, deg: f32) -> bool {
        self.open("D10", p, deg, (1.6, 1.0), 0.0, &[(3, -0.5, 0.25, 0.0), (3, 0.5, 0.25, 0.0)])
    }

    /// Something pretty that nobody uses.
    pub fn ornament(&mut self, id: &'static str, p: P, deg: f32, half: f32, trunk: f32) -> bool {
        // Not in the middle of a passage between two houses, where nobody could get past.
        let shut = |a: f32| { let c = self.cell(go(p, a, 4.2, 0.0)); self.t.built[c] || self.t.works.cell[c] != 0 };
        if !self.fits(p, deg, (half, half)) || [0.0, 45.0, 90.0, 135.0].iter().any(|a| shut(*a) && shut(a + 180.0)) {
            return false;
        }
        let y = self.ground(p);
        self.put(id, p, y, deg, [1.0; 3]);
        if trunk > 0.0 { self.trunk(p, trunk) } else { self.solid(p, deg, (half, half), false, y + 1.0) }
        true
    }

    /// Lanterns and benches along both edges of a way, `w` from its middle.
    pub fn furnish(&mut self, a: P, b: P, w: f32, step: f32, tree: &'static str) {
        let (l, deg) = (far(a, b), deg_of(a, b));
        let mut d = step * 0.5;
        let mut k = 0;
        while d < l - 3.0 {
            for s in [-1.0, 1.0] {
                let p = go(a, deg, d, s * (w + 1.2));
                match k % 4 {
                    0 | 2 => { self.ornament("D04", p, deg - 90.0 * s, 0.5, 0.35); }
                    1 => { self.bench(go(a, deg, d, s * (w + 1.7)), deg - 90.0 * s); }
                    _ => if tree != "" { self.ornament(tree, go(a, deg, d, s * (w + 1.6)), 0.0, 0.8, 0.5); }
                }
            }
            (d, k) = (d + step, k + 1);
        }
    }

    // --- bridges and crowded quarters ---------------------------------------------------------------------------------
    /// Stone bridge between two points in the air. It climbs near its lower end and runs level from there, on piers wherever the ground is free.
    pub fn bridge(&mut self, a: P, b: P, ya: f32, yb: f32) {
        if ya > yb { return self.bridge(b, a, yb, ya) }
        let (l, deg) = (far(a, b), deg_of(a, b));
        let m = ((yb - ya) / 3.2).ceil().min(((l - 8.0) / 16.0).floor());
        let k = (yb - ya) / m.max(1.0);
        let flat = ((l - 16.0 * m) / 17.0).round().max(1.0);
        let step = (l - 16.0 * m) / flat;
        let (mut d, mut y) = (0.0, ya);
        for i in 0..(m + flat) as i32 {
            let up = (i as f32) < m;
            let (long, y1) = if up { (16.0, y + k) } else { (step, y) };
            let mid = toward(a, b, d + long / 2.0);
            self.put(if up { "B21" } else if self.t.works.castles[self.id as usize].race == 1 { "B33" } else { "B20" }, mid, y1, deg + 90.0, [long / 16.0, if up { k / 3.0 } else { 1.0 }, 1.0]);
            self.plank(toward(a, b, d), toward(a, b, d + long), (y, y1), 2.2);
            (d, y) = (d + long, y1);
            if d < l - 6.0 {
                if let Some(q) = [0.0, 2.5, -2.5].map(|s| toward(a, b, d + s)).into_iter().find(|q| self.fits(*q, deg, (2.4, 2.4))) {
                    let g = self.ground(q);
                    self.put("B31", q, g, deg, [1.0, (y - 1.0 - g) / 10.0, 1.0]);
                    self.solid(q, deg, (2.0, 2.0), false, y - 1.0);
                }
            }
        }
    }

    /// Tower in the air where bridges meet.
    pub fn landing(&mut self, p: P, y: f32) {
        let g = self.ground(p);
        self.put("B32", p, y, 0.0, [1.0, (y - g) / 18.0, 1.0]);
        self.plank(p, (p.0 + 0.01, p.1), (y, y), 4.2);
        self.solid(p, 0.0, (3.6, 3.6), false, y - 1.0);
    }

    fn cottage(&mut self, p: P, deg: f32, size: f32) -> bool {
        let (r, up) = (self.rand(), 0.9 + 0.25 * self.rand());
        let id = if self.t.works.castles[self.id as usize].race == 2 { ["B28", "B28", "B11", "B28", "B12"] } else { ["B11", "B12", "B11", "B12", "B13"] }[(r * 5.0) as usize % 5];
        let up = if id == "B13" { up * 0.75 } else { up };
        self.house(id, p, deg, (4.0 * size, 3.2 * size), [size, size * up, size], if r * 5.0 % 1.0 < 0.4 { &[7] } else { &[] })
    }

    /// Small houses along the inner side of a wall. `lane`: ground left open at its foot, so that a breach leads somewhere.
    pub fn lean(&mut self, a: P, b: P, lane: f32) {
        let (l, deg, mut d) = (far(a, b), deg_of(a, b) - 90.0, 14.0);
        while d < l - 14.0 {
            let size = 1.0 + 0.2 * self.rand();
            let done = self.cottage(go(toward(a, b, d), deg, -THICK - 0.8 - lane - 3.2 * size, 0.0), deg + 180.0, size);
            d += if !done { 3.0 } else if lane > 0.0 && self.rand() < 0.4 { 18.0 * size } else { 8.0 * size + 1.4 };
        }
    }

    /// Fills what is still empty: houses first, then yards, trees, carts and stacks. `inside` names the ground.
    pub fn crowd(&mut self, r: f32, inside: impl Fn(P) -> bool) {
        for (step, small) in [(12.5, false), (6.5, true)] {
            let n = (r / step) as i32;
            for i in -n..=n {
                for j in -n..=n {
                    let p = ((i as f32 + 0.5 * (self.rand() - 0.5)) * step, (j as f32 + 0.5 * (self.rand() - 0.5)) * step);
                    let (q, turn) = (self.rand(), (self.rand() * 4.0).floor() * 90.0 + 16.0 * (self.rand() - 0.5));
                    if !inside(p) { continue }
                    if !small {
                        let size = 1.1 + 0.3 * q;
                        if q < 0.93 { self.cottage(p, turn, size); } else { self.well(p); }
                    } else if q < 0.6 {
                        let (id, half, trunk) = [("D06", 0.8, 0.5), ("D17", 1.7, 0.0), ("D18", 1.3, 0.0), ("D20", 2.6, 0.0), ("D06", 0.8, 0.5), ("D18", 1.3, 0.0)][(q * 10.0) as usize % 6];
                        self.ornament(id, p, turn, half, trunk);
                    }
                }
            }
        }
    }

    /// Arch over a lane.
    pub fn arch(&mut self, a: P, b: P) {
        let (p, deg) = (toward(a, b, far(a, b) / 2.0), deg_of(a, b));
        let y = self.ground(p);
        self.put("D19", p, y, deg, [1.0; 3]);
        for s in [-1.0, 1.0] { self.trunk(go(p, deg, 0.0, 4.6 * s), 0.8); }
    }

    // --- walls ----------------------------------------------------------------------------------------------------------
    /// Closed wall along the corners, clockwise. `on` names what stands on its sides.
    pub fn circuit(&mut self, pts: &[P], wall: &Wall, on: &[(usize, On)]) {
        let n = pts.len();
        for k in 0..n {
            let (a, b) = (pts[k], pts[(k + 1) % n]);
            let own: Vec<On> = on.iter().filter(|q| q.0 == k).map(|q| q.1).collect();
            self.side(a, b, wall, &own);
            if wall.corner != "" {
                let out = (deg_of(a, b) - 90.0, deg_of(pts[(k + n - 1) % n], a) - 90.0);
                let mid = out.0 + ((out.1 - out.0 + 540.0).rem_euclid(360.0) - 180.0) / 2.0;
                // Nothing stands in the tower or before its door on the inner side.
                self.free(a, a, 10.0);
                self.free(a, go(a, mid, -15.0, 0.0), 3.0);
                self.put(wall.corner, a, wall.y + wall.rise - wall.made * wall.tall, mid, [1.0, wall.tall, 1.0]);
                let h = wall.y + wall.rise;
                self.strips.push(Strip { a, b: (a.0 + 0.01, a.1), y: (h, h), w: 5.0, thick: 7.0 });
            }
        }
    }

    /// One side of a wall. It runs clockwise around the castle, so its outer side is 90 degrees to the left.
    pub fn side(&mut self, a: P, b: P, wall: &Wall, on: &[On]) {
        let (len, along) = (far(a, b), deg_of(a, b));
        let deg = along - 90.0;
        let h = wall.y + wall.rise;
        let (base, tall) = (h - wall.made * wall.tall, wall.tall);
        let rise_run = wall.rise / SLOPE;
        let mut gaps: Vec<(f32, f32)> = vec![];
        for o in on {
            let p = |s: f32| toward(a, b, s);
            match *o {
                On::Gate(s) => { gaps.push((s, 13.0)); self.gate(p(s), deg, wall, 1.0); }
                On::Postern(s) => { gaps.push((s, 8.0)); self.gate(p(s), deg, wall, 0.62); }
                On::Breach(s) => { gaps.push((s, 9.0)); self.breach(p(s), deg, wall.y, tall); }
                On::Stairs(s) => {
                    // Room to pass between the stairs and the houses.
                    self.free(go(p(s), deg, -7.5, 2.0), go(p(s), deg, -7.5, -rise_run - 7.0), 7.0);
                    let k = wall.rise / 15.0;
                    self.put("B04", p(s), wall.y, deg, [k, k, 1.0]);
                    self.stairs.push((p(s), deg, wall.y, wall.rise));
                }
                On::Magic(s) => self.magic_tower(p(s), deg, wall.y, h),
                On::Tower(s) => {
                    self.free(go(p(s), deg, 7.4, 0.0), go(p(s), deg, 7.5, 0.0), 6.0);
                    // Its door opens on the walk, where the battlements have a gap.
                    gaps.push((s, 4.0));
                    self.put("B30", p(s), base, deg, [1.0, tall, 1.0]);
                    self.strips.push(Strip { a: p(s - 4.0), b: p(s + 4.0), y: (h, h), w: 3.2, thick: THICK });
                    self.put("B08", p(s), base, deg, [1.0, tall, 1.0]);
                    self.solid(go(p(s), deg, 7.0, 0.0), deg, (4.6, 5.0), false, h + 1.0);
                }
                On::Bridge(s) => {
                    gaps.push((s, 4.0));
                    self.put("B30", p(s), base, deg, [1.0, tall, 1.0]);
                    self.strips.push(Strip { a: p(s - 4.0), b: p(s + 4.0), y: (h, h), w: 3.2, thick: THICK });
                }
            }
        }
        gaps.sort_by(|a, b| a.0.total_cmp(&b.0));
        let open = |s: f32, more: f32| gaps.iter().all(|g| (g.0 - s).abs() > g.1 + more);
        let mut from = 0.0;
        for g in gaps.iter().copied().chain([(len, 0.0)]) {
            let to = g.0 - g.1;
            if to - from > 0.5 {
                // The towers on the corners are hollow: the walls end in their masonry.
                let cut = |end: bool| if wall.corner == "B07" && end { 5.5 } else { 0.0 };
                let (lo, hi) = (from + cut(from <= 0.0), to - cut(to >= len - 0.01));
                let m = ((hi - lo) / 8.3).ceil().max(1.0);
                let l = (hi - lo) / m;
                for i in 0..m as i32 {
                    let d = lo + l * (i as f32 + 0.5);
                    // The great towers and stairs carry the wall behind them.
                    let hard = on.iter().any(|o| match *o { On::Stairs(s) => d > s - rise_run - 4.0 && d < s + 9.0, On::Tower(s) | On::Magic(s) => (s - d).abs() < 6.0, _ => false });
                    let id = if hard && wall.ids[0] != "B03" { "B03" } else { wall.ids[(i % 3 == 1) as usize] };
                    self.put(id, toward(a, b, d), base, deg, [l / 8.0, tall, 1.0]);
                }
                self.strips.push(Strip { a: toward(a, b, from), b: toward(a, b, to), y: (h, h), w: 3.2, thick: THICK });
            }
            from = g.0 + g.1;
        }
        let mut d = 9.0;
        while d < len - 8.0 {
            if open(d, 1.0) {
                self.posts.push((go(toward(a, b, d), deg, 2.4, 0.0), false, h));
            }
            d += 3.0;
        }
    }

    /// Gatehouse with doors. `k`: size, 1 is a passage of 8 m.
    fn gate(&mut self, p: P, deg: f32, wall: &Wall, k: f32) {
        let h = wall.y + wall.rise;
        let up = wall.tall;
        self.put("B05", p, wall.y, deg, [k, up, 1.0]);
        self.passage(p, deg, wall.y, "B06", [k, up, 1.0], 4.0 * k, 13.0 * k);
        // The walk over the passage runs behind the towers.
        let (a, b) = (go(p, deg, -1.4, 13.0 * k + 1.0), go(p, deg, -1.4, -13.0 * k - 1.0));
        self.strips.push(Strip { a, b, y: (h, h), w: 2.2, thick: 0.0 });
        for s in [-1.0, 1.0] {
            self.place(8, go(p, deg, -8.0, s * 6.0), wall.y, deg);
            self.place(8, go(p, deg, 13.5, s * 6.0), wall.y, deg);
        }
    }

    fn breach(&mut self, p: P, deg: f32, y: f32, tall: f32) {
        self.put("B10", p, y, deg, [1.0, tall, 1.0]);
        self.passage(p, deg, y, "B16", [1.0; 3], 3.2, 9.0);
        for s in [-1.0, 1.0] {
            self.place(8, go(p, deg, -7.0, s * 5.0), y, deg);
        }
    }

    /// Doors `w` half wide in the middle of a building `out` half wide; a lane of cells through it stays open.
    fn passage(&mut self, p: P, deg: f32, y: f32, door: &'static str, scale: [f32; 3], w: f32, out: f32) {
        for s in [-1.0, 1.0] {
            self.solid(go(p, deg, 3.5, s * (w + out) / 2.0), deg, ((out - w) / 2.0, 8.0), false, y + 14.0);
        }
        let k = self.t.works.gates.len() as u32;
        for i in -8..=8 {
            for j in -10..=15 {
                let (x, z) = (i as f32, j as f32);
                let c = self.cell(go(p, deg, z, x));
                let q = self.t.cell_middle(c);
                let l = local(self.world(p), { let a = (self.yaw + deg).to_radians(); a.sin_cos() }, q.0, q.1);
                if l.0.abs() < 2.85 && l.1 > -9.0 && l.1 < 14.0 {
                    self.t.built[c] = false;
                    self.site(c).fine = true;
                }
                if l.0.abs() < w + 2.0 && (l.1 - 1.0).abs() < 2.9 {
                    self.site(c).gate = k;
                }
            }
        }
        let c = self.cell(p);
        self.site(c).gate = k;
        let at = go(p, deg, 1.5, 0.0);
        self.put(door, at, y, deg, scale);
        let out = (self.yaw + deg).to_radians().sin_cos();
        let piece = self.t.works.pieces.last_mut().unwrap();
        piece.gate = k;
        self.t.works.gates.push(Gate { cell: c as u32, pos: piece.pos, out, castle: self.id });
        self.free(go(p, deg, -16.0, 0.0), go(p, deg, 24.0, 0.0), 7.0);
    }

    /// Tower behind the wall, joined to its walk by a flying stair. Three mages stand on its top.
    fn magic_tower(&mut self, p: P, deg: f32, y: f32, h: f32) {
        let up = (h - y) * 13.0 / 15.0;
        let c = go(p, deg, -36.0, 0.0);
        self.put("B09", c, y, deg, [1.0, (h - y + up) / 28.0, 1.0]);
        self.solid(c, deg, (6.0, 6.0), true, h + up + 0.9);
        self.plank(go(p, deg, -1.5, 0.0), go(p, deg, -4.0, 0.0), (h, h), 1.6);
        self.plank(go(p, deg, -4.0, 0.0), go(c, deg, 5.4, 0.0), (h, h + up), 1.6);
        self.plank(c, go(c, deg, 5.4, 0.0), (h + up, h + up), 1.6);
        self.plank(c, go(c, deg, 0.01, 0.0), (h + up, h + up), 4.4);
        for a in [0.0, 115.0, 245.0] {
            let q = go(c, deg + a, 3.0, 0.0);
            self.posts.push((q, true, h + up));
            self.place(9, q, h + up, deg + a);
        }
        self.free(c, c, 9.0);
    }

    // --- the end --------------------------------------------------------------------------------------------------------
    /// Once everything stands: floors, stairs and posts.
    pub fn complete(mut self) {
        self.floors();
        for (p, deg, y, rise) in std::mem::take(&mut self.stairs) {
            self.ramp(p, deg, y, rise);
        }
        self.doorsteps();
        for (p, mage, _) in std::mem::take(&mut self.posts) {
            let c = self.cell(p);
            let deck = self.site(c).deck;
            let at = self.world(p);
            if deck != NONE {
                self.t.works.castles[self.id as usize].posts.push(Post { deck, at, mage });
            }
        }
    }

    /// Turns all strips into floors: every cell with a good piece of a middle line gets one, and its neighbours under the strip share it.
    fn floors(&mut self) {
        let strips: Vec<Strip> = self.strips.iter().map(|s| Strip { a: self.world(s.a), b: self.world(s.b), y: (self.level + s.y.0, self.level + s.y.1), ..*s }).collect();
        let mut marks: BTreeMap<usize, Vec<(f32, f32, f32)>> = Default::default();
        for s in &strips {
            let n = (far(s.a, s.b) / 0.25).ceil().max(1.0);
            for i in 0..=n as i32 {
                let f = i as f32 / n;
                let q = (s.a.0 + (s.b.0 - s.a.0) * f, s.a.1 + (s.b.1 - s.a.1) * f, s.y.0 + (s.y.1 - s.y.0) * f);
                marks.entry(self.t.cell(q.0, q.1)).or_default().push(q);
            }
        }
        // Too short a piece is left to its neighbours, unless it is the middle of a tower.
        let dots: BTreeSet<usize> = strips.iter().filter(|s| far(s.a, s.b) < 0.1).map(|s| self.t.cell(s.a.0, s.a.1)).collect();
        marks.retain(|c, v| v.len() >= 5 || dots.contains(c));
        let mut nodes: HashMap<usize, (u32, P)> = HashMap::new();
        for (cell, v) in &marks {
            let l = v.len() as f32;
            let mid = (v.iter().map(|q| q.0).sum::<f32>() / l, v.iter().map(|q| q.1).sum::<f32>() / l);
            let q = v.iter().min_by(|a, b| far((a.0, a.1), mid).total_cmp(&far((b.0, b.1), mid))).unwrap();
            let k = self.t.works.decks.len() as u32;
            self.t.works.decks.push(Deck { cell: *cell as u32, y: q.2, castle: self.id, dead: false, at: (q.0, q.1), links: vec![], ground: vec![], ring: NONE, strips: vec![] });
            nodes.insert(*cell, (k, (q.0, q.1)));
        }
        // Cells that a strip covers at all, with the strips near them.
        let n = self.t.n as i32;
        let mut covered: BTreeMap<usize, Vec<usize>> = marks.keys().map(|c| (*c, vec![])).collect();
        for (i, s) in strips.iter().enumerate() {
            let r = s.w.max(s.thick);
            let (lo, hi) = (((s.a.0.min(s.b.0) - r - 3.0) / CELL) as i32, ((s.a.0.max(s.b.0) + r + 3.0) / CELL) as i32);
            for z in ((s.a.1.min(s.b.1) - r - 3.0) / CELL) as i32..=((s.a.1.max(s.b.1) + r + 3.0) / CELL) as i32 {
                for x in lo..=hi {
                    let d = s.near(x as f32 * CELL + 2.0, z as f32 * CELL + 2.0).0;
                    let c = (z * n + x) as usize;
                    if d < r + 2.4 { covered.entry(c).or_default().push(i) } else if d < r + 3.0 { if let Some(v) = covered.get_mut(&c) { v.push(i) } }
                }
            }
        }
        for (c, near) in covered {
            let mid = self.t.cell_middle(c);
            let own = nodes.get(&c).or_else(|| {
                (-3..=3).flat_map(|i| (-3..=3).map(move |j| (c as i32 + i + j * n) as usize)).filter_map(|o| nodes.get(&o)).min_by(|a, b| far(a.1, mid).total_cmp(&far(b.1, mid)))
            });
            let Some((k, _)) = own.copied() else { continue };
            for i in &near {
                let (s, d) = (&strips[*i], &mut self.t.works.decks[k as usize]);
                if !d.strips.iter().any(|q| q.a == s.a && q.b == s.b) {
                    d.strips.push(*s);
                }
            }
            let hit = |more: f32| near.iter().map(|i| &strips[*i]).filter(move |s| s.thick > 0.0 && s.near(mid.0, mid.1).0 < s.thick + more);
            let (solid, core) = (hit(2.83).next().is_some(), hit(0.0).map(|s| s.y.0 + 0.9).fold(f32::MIN, f32::max));
            let lane = self.t.works.site(c).is_some_and(|s| s.fine && !self.t.built[c]);
            let site = self.site(c);
            site.deck = k;
            site.top = site.top.max(core);
            if solid && !lane {
                site.fine = true;
                self.t.built[c] = true;
            }
        }
    }

    fn ramp(&mut self, p: P, deg: f32, y: f32, rise: f32) {
        let k = self.t.works.ramps.len() as u32;
        let turn = (self.yaw + deg).to_radians().sin_cos();
        let at = self.world(p);
        let mut ramp = Ramp { at, turn, base: self.level + y, entry: NONE, exit: NONE, foot: at, rise };
        let run = ramp.run();
        for i in 0..=((run + LAND + 8.0) / 0.5) as i32 {
            for j in 0..=30 {
                let q = world(at, turn, LAND - i as f32 * 0.5, -2.8 - j as f32 * 0.35);
                let c = self.t.cell(q.0, q.1);
                let on = ramp.height(q.0, q.1);
                if on.is_some() || ramp.carries(q.0, q.1, ramp.base) {
                    let s = self.site(c);
                    s.ramp = k;
                    if let Some(h) = on {
                        s.fine = true;
                        s.top = s.top.max(h);
                        self.t.built[c] = true;
                    }
                }
            }
        }
        let e = world(at, turn, 2.4, 0.0);
        let e = self.t.cell(e.0, e.1);
        ramp.exit = self.site(e).deck;
        if ramp.exit == NONE {
            if cfg!(test) { println!("stairs at {p:?} {deg} y {y} lead nowhere") }
            return;
        }
        self.t.works.ramps.push(ramp);
        self.t.works.castles[self.id as usize].ramps.push(k);
    }

    /// The open cell in front of each of the stairs, once everything stands.
    fn doorsteps(&mut self) {
        let n = self.t.n as i32;
        for k in self.t.works.castles[self.id as usize].ramps.clone() {
            let r = self.t.works.ramps[k as usize].clone();
            let near = world(r.at, r.turn, -r.run() - 3.4, LANE);
            let c = self.t.cell(near.0, near.1) as i32;
            let best = (-2..=2).flat_map(|i| (-2..=2).map(move |j| c + i + j * n)).filter(|o| !self.t.built[*o as usize]).min_by(|a, b| {
                let cost = |o: i32| {
                    let m = self.t.cell_middle(o as usize);
                    // Not behind the stairs or on the other side of the wall.
                    let (x, z) = local(r.at, r.turn, m.0, m.1);
                    far(m, near) + if x > -r.run() || z > -THICK { 20.0 } else { 0.0 }
                };
                cost(*a).total_cmp(&cost(*b))
            }).unwrap();
            let foot = self.t.cell_middle(best as usize);
            let r = &mut self.t.works.ramps[k as usize];
            (r.entry, r.foot) = (best as u32, foot);
        }
    }
}

/// Joins a floor to the floors around it and to ground of the same height.
pub(super) fn link(t: &Terrain, works: &mut Works, k: usize) {
    let n = t.n as i32;
    let me = works.decks[k].clone();
    let on = |d: &Deck| {
        (0..=6).all(|i| {
            let f = i as f32 / 6.0;
            let (x, z) = (me.at.0 + (d.at.0 - me.at.0) * f, me.at.1 + (d.at.1 - me.at.1) * f);
            me.holds(x, z, 0.3) || d.holds(x, z, 0.3)
        })
    };
    for (i, (dx, dz)) in NEIGHBOURS.iter().enumerate() {
        let o = me.cell as i32 + dx + dz * n;
        let d = works.sites[works.cell[o as usize] as usize].deck;
        if d != NONE && works.decks[d as usize].cell == o as u32 {
            let d2 = &works.decks[d as usize];
            if d2.castle == me.castle && (d2.y - me.y).abs() < 0.7 * far(d2.at, me.at) + 0.4 && on(d2) {
                works.decks[k].links.push(d);
            }
        } else if i < 4 && !t.blocked[o as usize] {
            let (x, z) = t.cell_middle(o as usize);
            if (t.height(x, z) - me.height(x, z)).abs() < STEP {
                works.decks[k].ground.push(o as u32);
            }
        }
    }
}
