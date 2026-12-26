//! The round city of the elves and the crooked castle of the Necropolis. Places are metres from the middle of the castle, +z is the front.
use super::*;

/// Floor of all walls, platforms and hanging bridges.
const WALL: f32 = WALK;
/// Height of the black crag.
const ROCK: f32 = 13.5;
/// Way up to it, with the height at each turn.
const ZIGZAG: [(f32, f32, f32); 5] = [(0.0, 72.0, 0.0), (22.0, 64.0, 2.3), (-22.0, 50.0, 6.9), (20.0, 37.0, 11.3), (0.0, 27.0, ROCK)];
/// Corners of the wall of the dead, clockwise from the front gate. Every second one or so is a spur with a tower.
const STAR: [(f32, f32); 20] = [
    (-14.0, 84.0), (14.0, 84.0), (38.0, 98.0), (58.0, 70.0), (92.0, 66.0), (80.0, 30.0), (98.0, 0.0), (76.0, -22.0), (76.0, -50.0), (90.0, -84.0),
    (42.0, -74.0), (6.0, -98.0), (-34.0, -78.0), (-84.0, -88.0), (-76.0, -50.0), (-76.0, -22.0), (-98.0, 0.0), (-80.0, 30.0), (-94.0, 68.0), (-42.0, 98.0),
];
/// Middle of the side gates, in cells along the side.
const SIDE_GATE: i32 = 9;

pub fn elf_land(row: i32, x: f32, z: f32) -> (f32, f32) {
    let out = x.hypot(z) - row as f32 * CELL;
    (-5.0 * step(9.0, 32.0, out), 1.0 - step(26.0, 52.0, out))
}

/// Height of the crag's flank, before the way up is cut into it.
fn crag(x: f32, z: f32, seed: u32) -> f32 {
    let out = ((x / 47.0).hypot(z / 34.0) - 1.0) * 38.0 - 3.0 * fbm(x / 14.0, z / 14.0, 2, seed).max(0.0);
    ROCK * (1.0 - step(0.0, 8.0, out))
}

/// Distance to the zigzag way and its height there.
fn way(x: f32, z: f32) -> (f32, f32) {
    let legs = ZIGZAG.windows(2).map(|w| {
        let s = Strip { a: (w[0].0, w[0].1), b: (w[1].0, w[1].1), y: (0.0, 0.0), w: 0.0, thick: 0.0 };
        let (d, k) = s.near(x, z);
        (d, w[0].2 + (w[1].2 - w[0].2) * k)
    });
    legs.min_by(|a, b| a.0.total_cmp(&b.0)).unwrap()
}

pub fn undead_land(x: f32, z: f32, seed: u32) -> (f32, f32) {
    let r = x.hypot(z);
    let base = crag(x, z, seed);
    let (d, h) = way(x, z);
    let y = if base > ROCK - 0.1 && d > 3.0 { base } else { h + (base - h) * step(4.6, 9.0, d) };
    (y - 4.0 * step(112.0, 134.0, r), 1.0 - step(128.0, 156.0, r))
}

/// Joins a floor to the floors around it and to ground of the same height.
pub fn link(t: &Terrain, works: &mut Works, k: usize) {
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
            if d2.castle == me.castle && (d2.y - me.y).abs() < 1.6 && on(d2) {
                works.decks[k].links.push(d);
            }
        } else if i < 4 && !t.blocked[o as usize] {
            let (x, z) = ((o % n) as f32 * CELL + 2.0, (o / n) as f32 * CELL + 2.0);
            if (t.height(x, z) - me.height(x, z)).abs() < STEP {
                works.decks[k].ground.push(o as u32);
            }
        }
    }
}

/// Outward direction of a wall from `a` to `b`, away from the middle: (sin, cos) of its turn.
fn outward(a: (f32, f32), b: (f32, f32)) -> (f32, f32) {
    let l = (b.0 - a.0).hypot(b.1 - a.1);
    let n = ((b.1 - a.1) / l, -(b.0 - a.0) / l);
    if n.0 * (a.0 + b.0) + n.1 * (a.1 + b.1) > 0.0 { n } else { (-n.0, -n.1) }
}

fn toward(a: (f32, f32), b: (f32, f32), d: f32) -> (f32, f32) {
    let l = (b.0 - a.0).hypot(b.1 - a.1).max(1e-6);
    (a.0 + (b.0 - a.0) / l * d, a.1 + (b.1 - a.1) / l * d)
}

fn wall(a: (f32, f32), b: (f32, f32)) -> Strip {
    Strip { a, b, y: (WALL, WALL), w: 1.4, thick: 2.2 }
}

fn plank(a: (f32, f32), b: (f32, f32), w: f32) -> Strip {
    Strip { a, b, y: (WALL, WALL), w, thick: 0.0 }
}

impl Mason<'_> {
    fn place(&mut self, id: &'static str, p: (f32, f32), y: f32, deg: f32, scale: [f32; 3]) {
        self.put(id, p.0, y, p.1, 0, scale);
        let k = self.t.works.pieces.last_mut().unwrap();
        k.yaw = (k.yaw + deg).rem_euclid(360.0);
    }

    fn cell_at(&self, p: (f32, f32)) -> usize {
        let q = world(self.p, self.turn, p.0, p.1);
        self.t.cell(q.0, q.1)
    }

    /// Height of the land over the ground of the castle.
    fn ground(&self, p: (f32, f32)) -> f32 {
        let q = world(self.p, self.turn, p.0, p.1);
        self.t.height(q.0, q.1) - self.level
    }

    /// Turns all strips into floors: every cell with a good piece of the middle line gets one, and its neighbours under the strip share it.
    fn floors(&mut self, strips: &[Strip]) {
        let strips: Vec<Strip> = strips.iter().map(|s| {
            let at = |p: (f32, f32)| world(self.p, self.turn, p.0, p.1);
            Strip { a: at(s.a), b: at(s.b), y: (self.level + s.y.0, self.level + s.y.1), ..*s }
        }).collect();
        let mut marks: std::collections::BTreeMap<usize, Vec<(f32, f32, f32)>> = Default::default();
        for s in &strips {
            let n = ((s.b.0 - s.a.0).hypot(s.b.1 - s.a.1) / 0.25).ceil().max(1.0);
            for i in 0..=n as i32 {
                let f = i as f32 / n;
                let q = (s.a.0 + (s.b.0 - s.a.0) * f, s.a.1 + (s.b.1 - s.a.1) * f, s.y.0 + (s.y.1 - s.y.0) * f);
                marks.entry(self.t.cell(q.0, q.1)).or_default().push(q);
            }
        }
        marks.retain(|_, v| v.len() >= 5);
        let mut nodes: Vec<(u32, (f32, f32))> = vec![];
        for (cell, v) in &marks {
            let l = v.len() as f32;
            let mid = (v.iter().map(|q| q.0).sum::<f32>() / l, v.iter().map(|q| q.1).sum::<f32>() / l);
            let q = v.iter().min_by(|a, b| (a.0 - mid.0).hypot(a.1 - mid.1).total_cmp(&(b.0 - mid.0).hypot(b.1 - mid.1))).unwrap();
            let k = self.t.works.decks.len() as u32;
            self.t.works.decks.push(Deck { cell: *cell as u32, y: q.2, castle: self.id, dead: false, at: (q.0, q.1), rect: [0.0; 4], rail: [0.0; 4], links: vec![], ground: vec![], ring: NONE, strips: vec![] });
            nodes.push((k, (q.0, q.1)));
        }
        // Cells that a strip covers at all.
        let n = self.t.n as i32;
        let mut covered: std::collections::BTreeSet<usize> = marks.keys().copied().collect();
        for s in &strips {
            let r = s.w.max(s.thick) + 0.1;
            let len = (s.b.0 - s.a.0).hypot(s.b.1 - s.a.1);
            for i in 0..=(len / 0.8) as i32 + 1 {
                let f = (i as f32 * 0.8 / len.max(0.1)).min(1.0);
                for k in 0..12 {
                    let a = k as f32 * std::f32::consts::TAU / 12.0;
                    covered.insert(self.t.cell(s.a.0 + (s.b.0 - s.a.0) * f + r * a.sin(), s.a.1 + (s.b.1 - s.a.1) * f + r * a.cos()));
                }
            }
        }
        for c in covered {
            let mid = ((c as i32 % n) as f32 * CELL + 2.0, (c as i32 / n) as f32 * CELL + 2.0);
            let far = |p: &(f32, f32)| (p.0 - mid.0).hypot(p.1 - mid.1);
            let own = nodes.iter().find(|q| self.t.works.decks[q.0 as usize].cell == c as u32);
            let k = own.unwrap_or_else(|| nodes.iter().min_by(|a, b| far(&a.1).total_cmp(&far(&b.1))).unwrap()).0;
            for s in &strips {
                if s.near(mid.0, mid.1).0 < s.w.max(s.thick) + 3.0 {
                    let d = &mut self.t.works.decks[k as usize];
                    if !d.strips.iter().any(|q| q.a == s.a && q.b == s.b) {
                        d.strips.push(*s);
                    }
                }
            }
            let solid = strips.iter().any(|s| s.thick > 0.0 && s.near(mid.0, mid.1).0 < s.thick + 2.83);
            let core = strips.iter().filter(|s| s.thick > 0.0 && s.near(mid.0, mid.1).0 < s.thick).map(|s| s.y.0 + 0.9).fold(f32::MIN, f32::max);
            let site = self.site(c);
            site.deck = k;
            site.top = site.top.max(core);
            if solid {
                site.fine = true;
                self.t.built[c] = true;
            }
        }
    }

    /// Closes the ground under a building at any angle.
    fn solid(&mut self, p: (f32, f32), deg: f32, half: (f32, f32), round: bool, top: f32) {
        let a = (self.yaw + deg).to_radians();
        let k = self.t.works.blocks.len() as u32;
        let b = Block { at: world(self.p, self.turn, p.0, p.1), turn: (a.sin(), a.cos()), half, round };
        self.t.works.blocks.push(b);
        let r = half.0.hypot(half.1) + 0.5;
        let mut cells = std::collections::BTreeSet::new();
        let n = (r / 0.8) as i32 + 1;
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

    /// Stairs beside a floor. `n`: direction away from them; they climb to the right of it.
    fn stairs(&mut self, p: (f32, f32), n: (f32, f32)) {
        let k = self.t.works.ramps.len() as u32;
        let turn = (self.turn.0 * n.1 + self.turn.1 * n.0, self.turn.1 * n.1 - self.turn.0 * n.0);
        let at = world(self.p, self.turn, p.0, p.1);
        let mut ramp = Ramp { at, turn, base: self.level, entry: NONE, exit: NONE, foot: at, mouth: true };
        for i in 0..=40 {
            for j in 0..=20 {
                let (x, z) = (-8.6 + i as f32 * 0.32, -6.4 + j as f32 * 0.27);
                let q = world(at, turn, x, z);
                let c = self.t.cell(q.0, q.1);
                let on = ramp.height(q.0, q.1).is_some();
                if on || ramp.carries(q.0, q.1, ramp.base) {
                    let s = self.site(c);
                    s.ramp = k;
                    if on {
                        s.fine = true;
                        self.t.built[c] = true;
                    }
                }
            }
        }
        let e = world(at, turn, 2.9, 0.0);
        let e = self.t.cell(e.0, e.1);
        ramp.exit = self.site(e).deck;
        self.t.works.ramps.push(ramp);
        self.t.works.castles[self.id as usize].ramps.push(k);
    }

    /// The open cell in front of each of the stairs, once everything stands.
    fn doorsteps(&mut self) {
        let n = self.t.n as i32;
        for k in self.t.works.castles[self.id as usize].ramps.clone() {
            let r = self.t.works.ramps[k as usize].clone();
            let near = world(r.at, r.turn, -5.8, -4.0);
            let c = self.t.cell(near.0, near.1) as i32;
            let mid = |o: i32| ((o % n) as f32 * CELL + 2.0, (o / n) as f32 * CELL + 2.0);
            let best = (-2..=2).flat_map(|i| (-2..=2).map(move |j| c + i + j * n)).filter(|o| !self.t.built[*o as usize]).min_by(|a, b| {
                let far = |o: i32| {
                    let m = mid(o);
                    let (x, z) = local(r.at, r.turn, m.0, m.1);
                    // Not behind the stairs or on the other side of the wall.
                    (m.0 - near.0).hypot(m.1 - near.1) + if x > -3.0 || z > -2.4 { 20.0 } else { 0.0 }
                };
                far(*a).total_cmp(&far(*b))
            }).unwrap();
            let r = &mut self.t.works.ramps[k as usize];
            (r.entry, r.foot) = (best as u32, mid(best));
        }
    }

    /// Pieces of wall from `a` to `b`, with stairs in the middle or a gate. Posts for archers behind the battlements.
    fn run(&mut self, a: (f32, f32), b: (f32, f32), stairs: bool, gate: bool) {
        let n = outward(a, b);
        let deg = n.0.atan2(n.1).to_degrees();
        let len = (b.0 - a.0).hypot(b.1 - a.1);
        let gap = if gate { 12.0 } else if stairs { 8.0 } else { 0.0 };
        let sides = if gap > 0.0 { vec![(0.0, (len - gap) / 2.0), ((len + gap) / 2.0, len)] } else { vec![(0.0, len)] };
        for (k, (from, to)) in sides.iter().enumerate() {
            let m = ((to - from) / 4.3).ceil().max(1.0);
            let l = (to - from) / m;
            for i in 0..m as i32 {
                let p = toward(a, b, from + l * (i as f32 + 0.5));
                self.place(if (i + k as i32) % 3 == 1 { "B02" } else { "B01" }, p, 0.0, deg, [l / 4.0, 1.0, 1.0]);
            }
        }
        let mid = toward(a, b, len / 2.0);
        if stairs {
            self.place("B04", mid, 0.0, deg, [1.0; 3]);
            self.stairs(mid, n);
        }
        let mut d = 2.0;
        while d < len - 1.5 {
            if !gate || (d - len / 2.0).abs() > 6.5 {
                let p = toward(a, b, d);
                let q = (p.0 + n.0 * 0.85, p.1 + n.1 * 0.85);
                let c = self.cell_at(q);
                let deck = self.site(c).deck;
                let at = world(self.p, self.turn, q.0, q.1);
                self.t.works.castles[self.id as usize].posts.push(Post { deck, at });
            }
            d += 2.1;
        }
    }

    /// A gate over the walk `row` cells from the middle on side `s`; `mid` cells along it.
    fn gate_in_line(&mut self, s: u32, mid: i32, row: i32) {
        let q = Self::along(s, mid as f32, row as f32);
        self.put("B05", q.0 * CELL, 0.0, q.1 * CELL, s, [1.0; 3]);
        for a in [-1, 1] {
            let c = Self::along(s, (mid + a) as f32, row as f32);
            self.block(c.0 as i32, c.1 as i32, WALL + 0.9);
        }
        self.gatehouse(s, mid, row, 0.0);
    }

    /// Splits a wall with a gate, so that the passage below stays open.
    fn gate_strips(a: (f32, f32), b: (f32, f32)) -> [Strip; 3] {
        let l = (b.0 - a.0).hypot(b.1 - a.1);
        let (p, q) = (toward(a, b, l / 2.0 - 6.0), toward(a, b, l / 2.0 + 6.0));
        [wall(a, p), plank(p, q, 1.4), wall(q, b)]
    }

    pub(super) fn elf_city(mut self, row: i32) {
        let radius = row as f32 * CELL;
        let at = |deg: f32, r: f32| (r * deg.to_radians().sin(), r * deg.to_radians().cos());
        let deg_of = |a: (f32, f32), b: (f32, f32)| (b.0 - a.0).atan2(b.1 - a.1).to_degrees();
        // Wall of 24 sides; the front, right and left ones have gates.
        let corner = |k: i32| at(15.0 * k as f32 - 7.5, radius / 7.5f32.to_radians().cos());
        let gate = |k: i32| matches!(k, 0 | 6 | 18);
        let mut strips = vec![];
        for k in 0..24 {
            if gate(k) { strips.extend(Self::gate_strips(corner(k), corner(k + 1))) } else { strips.push(wall(corner(k), corner(k + 1))) }
        }
        // Platforms around the trunks, hanging bridges between them, to the great tree and to the wall.
        let tree = |k: i32| at(20.0 + 60.0 * k as f32, 44.0);
        let round = |strips: &mut Vec<Strip>, c: (f32, f32), r: f32, n: i32, w: f32| {
            for i in 0..n {
                let p = |i: i32| { let q = at(360.0 / n as f32 * i as f32, r); (c.0 + q.0, c.1 + q.1) };
                strips.push(plank(p(i), p(i + 1), w));
            }
        };
        round(&mut strips, (0.0, 0.0), 11.2, 16, 1.6);
        let mut bridges = vec![];
        for k in 0..6 {
            let t = tree(k);
            round(&mut strips, t, 5.6, 10, 1.5);
            bridges.push((toward(t, tree(k + 1), 6.6), toward(tree(k + 1), t, 6.6)));
            let deg = 20.0 + 60.0 * k as f32;
            if k % 2 == 0 {
                bridges.push((at(deg, 12.4), at(deg, 44.0 - 6.6)));
            } else {
                // Ends on the walk of the wall, which is flat there.
                let side = (deg / 15.0).round() * 15.0;
                bridges.push((at(deg, 44.0 + 6.6), at(deg, (radius - 1.0) / (deg - side).to_radians().cos())));
            }
        }
        strips.extend(bridges.iter().map(|(a, b)| plank(toward(*a, *b, -1.6), toward(*b, *a, -0.8), 1.1)));
        // Stairs up to every second tree.
        let spurs: Vec<_> = (0..6).filter(|k| k % 2 == 0).map(|k| { let d = 20.0 + 60.0 * k as f32; (at(d, 50.6), at(d, 58.6), at(d, 54.6)) }).collect();
        strips.extend(spurs.iter().map(|s| plank(toward(s.0, s.1, -1.0), s.1, 1.4)));
        self.floors(&strips);

        for k in 0..24 {
            let (a, b) = (corner(k), corner(k + 1));
            self.run(a, b, !gate(k) && k % 2 == 1, gate(k));
            self.place(if k % 3 == 2 { "B08" } else { "B07" }, a, 0.0, 15.0 * k as f32 - 7.5, [1.0; 3]);
        }
        for s in [0, 1, 3] {
            self.gate_in_line(s, 0, row);
        }
        self.place("B18", (0.0, 0.0), 0.0, 0.0, [1.0; 3]);
        self.solid((0.0, 0.0), 0.0, (8.6, 8.6), true, 40.0);
        for k in 0..6 {
            let up = 0.94 + 0.16 * self.rand();
            self.place("B20", tree(k), 0.0, 20.0 + 60.0 * k as f32, [1.0, up, 1.0]);
            self.solid(tree(k), 0.0, (3.9, 3.9), true, 24.0);
        }
        for (a, b) in &bridges {
            let len = (b.0 - a.0).hypot(b.1 - a.1);
            let m = (len / 4.0).round();
            for i in 0..m as i32 {
                self.place("B21", toward(*a, *b, len / m * (i as f32 + 0.5)), WALL, deg_of(*a, *b) - 90.0, [len / m / 4.0, 1.0, 1.0]);
            }
        }
        for (a, b, mid) in &spurs {
            // Up towards the tree: the right hand of `n` points at it.
            let x = toward(*b, *a, 1.0);
            let x = (x.0 - b.0, x.1 - b.1);
            let n = (-x.1, x.0);
            self.place("B22", *mid, 0.0, n.0.atan2(n.1).to_degrees(), [1.0; 3]);
            self.stairs(*mid, n);
        }
        // Rings of houses, with their doors to the middle.
        let ways: Vec<Strip> = bridges.iter().map(|(a, b)| plank(*a, *b, 1.0)).chain(spurs.iter().map(|s| plank(s.0, s.1, 5.0))).collect();
        let mut r = 29.0;
        while r < radius - 11.0 {
            let n = (std::f32::consts::TAU * r / if r < 40.0 { 14.0 } else { 10.6 }) as i32;
            for i in 0..n {
                let deg = 360.0 / n as f32 * (i as f32 + 0.5) + r;
                let p = at(deg, r + 2.4 * (self.rand() - 0.5));
                let road = p.0.abs() < 8.5 && p.1 > 0.0 || p.1.abs() < 8.5;
                if road || (p.0).hypot(p.1 - 24.0) < 14.0 || ways.iter().any(|s| s.near(p.0, p.1).0 < s.w + 5.6) || (0..6).any(|k| (tree(k).0 - p.0).hypot(tree(k).1 - p.1) < 12.5) {
                    continue;
                }
                let (pick, up) = (self.rand(), 0.95 + 0.25 * self.rand());
                let turn = deg + 180.0 + 16.0 * (self.rand() - 0.5);
                let id = if pick < 0.35 { "B12" } else if pick < 0.64 { "B13" } else { "B11" };
                self.place(id, p, 0.0, turn, [1.0, up, 1.0]);
                self.solid(p, turn, if id == "B12" { (3.3, 3.0) } else { (3.7, 3.0) }, false, 5.0);
            }
            r += if r < 40.0 { 32.0 } else { 14.5 };
        }
        self.doorsteps();
        // Lanterns along the roads; gardens, springs, statues and young trees between the houses.
        let mut d = 24.0;
        while d < radius - 10.0 {
            for s in [-1.0, 1.0] {
                for (p, turn) in [((s * 7.6, d), 90.0 + 90.0 * s), ((d, s * 7.6), 90.0 * s), ((-d, s * 7.6), 90.0 * s)] {
                    if ways.iter().all(|w| w.near(p.0, p.1).0 > w.w + 1.0) {
                        self.ornament("D04", p, turn);
                    }
                }
            }
            d += 9.0;
        }
        let mut k = 0;
        for r in [20.0, 27.0, 35.0, 50.0, 58.0, 66.0, 74.0] {
            let n = (std::f32::consts::TAU * r / 9.0) as i32;
            for i in 0..n {
                let deg = 360.0 / n as f32 * (i as f32 + 0.35) + r;
                let p = at(deg, r);
                if r > radius - 9.0 || p.0.abs() < 9.5 && p.1 > 0.0 || p.1.abs() < 9.5 || ways.iter().any(|s| s.near(p.0, p.1).0 < s.w + 4.0) || (0..6).any(|k| (tree(k).0 - p.0).hypot(tree(k).1 - p.1) < 10.5) {
                    continue;
                }
                if self.ornament(["D03", "D06", "D01", "D05", "D03", "D02", "D06"][k % 7], p, deg + 180.0) {
                    k += 1;
                }
            }
        }
    }

    pub(super) fn undead_city(mut self) {
        let n = STAR.len();
        let gate = |k: usize| matches!(k, 0 | 7 | 14);
        let spur = |k: usize| {
            // Corners that point outwards.
            let (a, b, c) = (STAR[(k + n - 1) % n], STAR[k], STAR[(k + 1) % n]);
            (b.0 - a.0) * (c.1 - b.1) - (b.1 - a.1) * (c.0 - b.0) < 0.0
        };
        let mut strips = vec![];
        for k in 0..n {
            let (a, b) = (STAR[k], STAR[(k + 1) % n]);
            if gate(k) { strips.extend(Self::gate_strips(a, b)) } else { strips.push(wall(a, b)) }
            let r = if spur(k) { (3.0, 4.0) } else { (2.2, 2.8) };
            strips.push(Strip { a, b: (a.0 + 0.01, a.1), y: (WALL, WALL), w: r.0, thick: r.1 });
        }
        // Arched bridges from the crag down to both side spurs.
        for s in [-1.0, 1.0] {
            strips.push(Strip { a: (s * 34.0, 0.0), b: (s * 40.0, 0.0), y: (ROCK + 0.04, ROCK + 0.04), w: 2.0, thick: 0.0 });
            strips.push(Strip { a: (s * 40.0, 0.0), b: (s * 96.0, 0.0), y: (ROCK + 0.04, WALL), w: 2.0, thick: 0.0 });
        }
        self.floors(&strips);
        for k in 0..n {
            let (a, b) = (STAR[k], STAR[(k + 1) % n]);
            let len = (b.0 - a.0).hypot(b.1 - a.1);
            // The battlements of two walls must not cross in the inner corners.
            let (a2, b2) = (if spur(k) { a } else { toward(a, b, 1.2) }, if spur((k + 1) % n) { b } else { toward(b, a, 1.2) });
            self.run(a2, b2, !gate(k) && len > 24.0, gate(k));
            self.place(if spur(k) { "B07" } else { "B08" }, a, 0.0, a.0.atan2(a.1).to_degrees(), [1.0; 3]);
        }
        self.gate_in_line(0, 0, 21);
        self.gate_in_line(1, SIDE_GATE, 19);
        self.gate_in_line(3, -SIDE_GATE, 19);
        for s in [-1.0, 1.0] {
            for i in 0..7 {
                let f = (i as f32 + 0.5) / 7.0;
                let p = (s * (40.0 + 56.0 * f), 0.0);
                self.place("B21", p, ROCK + (WALL - ROCK) * f, if s > 0.0 { 0.0 } else { 180.0 }, [1.0; 3]);
                let foot = (p.0 + s * 4.0, 0.0);
                if i < 6 && self.ground(foot) < 1.0 {
                    self.solid(foot, 0.0, (1.5, 2.6), false, 4.0);
                }
            }
        }
        // The castle itself.
        self.place("B18", (0.0, 0.0), ROCK, 0.0, [1.0; 3]);
        for i in -9..=8 {
            for j in -7..=-1 {
                self.block(i, j, ROCK + 24.0);
            }
        }

        // Graves in crooked rows wherever there is room, thinner outside the wall.
        let clear = |p: (f32, f32), more: f32| strips.iter().all(|s| s.near(p.0, p.1).0 > s.w.max(s.thick) + more);
        let inside = |p: (f32, f32)| {
            (0..n).filter(|k| { let (a, b) = (STAR[*k], STAR[(k + 1) % n]); (a.1 > p.1) != (b.1 > p.1) && p.0 < (b.0 - a.0) * (p.1 - a.1) / (b.1 - a.1) + a.0 }).count() % 2 == 1
        };
        let mut big: Vec<(f32, f32)> = vec![];
        for j in -26..=26 {
            for i in -27..=27 {
                let p = (i as f32 * 5.2 + (j % 2) as f32 * 1.4 + 0.9 * (self.rand() - 0.5), j as f32 * 5.4 + 0.9 * (self.rand() - 0.5));
                let (t, turn) = (self.rand(), 180.0 * (self.rand() < 0.15) as u32 as f32 + 16.0 * (self.rand() - 0.5));
                let (within, r) = (inside(p), p.0.hypot(p.1));
                let road = p.0.abs() < 7.0 && p.1 > 64.0 || (p.1 + SIDE_GATE as f32 * CELL).abs() < 6.0 && p.0.abs() > 46.0;
                if r > 138.0 || road || !clear(p, if within { 4.6 } else { 3.0 }) || crag(p.0, p.1, 0) > 0.0 || (p.0 / 47.0).hypot(p.1 / 34.0) < 1.35 || way(p.0, p.1).0 < 8.0 || t < if within { 0.24 } else { 0.68 } {
                    continue;
                }
                let y = self.ground(p);
                let pick = self.rand();
                let room = big.iter().all(|q| (q.0 - p.0).hypot(q.1 - p.1) > 26.0) && clear(p, 9.0);
                if pick < 0.10 && room {
                    self.place(if big.len() % 3 == 2 { "B12" } else { "B11" }, p, y, turn, [1.0; 3]);
                    self.solid(p, turn, (2.6, 3.0), false, y + 4.0);
                    big.push(p);
                } else if big.iter().any(|q| (q.0 - p.0).hypot(q.1 - p.1) < 6.5) {
                    continue;
                } else if pick < 0.16 {
                    let s = 0.8 + 0.5 * self.rand();
                    let turn = 360.0 * self.rand();
                    self.place("B17", p, y - 0.1, turn, [s; 3]);
                    self.trunk(p, 0.45 * s);
                } else {
                    let s = 0.85 + 0.35 * self.rand();
                    if pick > 0.92 && self.ornament("D03", p, turn) {
                        big.push(p);
                        continue;
                    }
                    self.place(if pick < 0.46 { "B13" } else if pick < 0.78 { "B14" } else { "B16" }, p, y - 0.05, turn, [s; 3]);
                    self.trunk(p, 0.5);
                }
            }
        }
        self.doorsteps();
        // The court on the crag, and lanterns along the road.
        for s in [-1.0, 1.0] {
            self.ornament("D01", (s * 21.0, 12.0), 0.0);
            for z in [21.5, 6.5] {
                self.ornament("D02", (s * 7.0, z), 0.0);
            }
            for p in [(12.5, 3.0), (30.0, 6.5), (13.5, 21.0)] {
                self.ornament("D04", (s * p.0, p.1), 0.0);
            }
            for z in [95.0, 106.0, 117.0, 73.0] {
                self.ornament("D04", (s * 5.6, z), 0.0);
            }
        }
        let mut a = 0.0f32;
        while a < std::f32::consts::TAU {
            let (x, z) = (45.2 * a.sin(), 32.4 * a.cos());
            let step = 4.1 / (45.2 * a.cos()).hypot(32.4 * a.sin());
            if z > 5.5 && way(x, z).0 > 6.5 && self.ground((x, z)) > ROCK - 0.35 {
                self.place("D05", (x, z), self.ground((x, z)), (x / (45.2 * 45.2)).atan2(z / (32.4 * 32.4)).to_degrees(), [1.0; 3]);
                self.trunk((x, z), 1.2);
            }
            a += step;
        }
    }

    /// Something pretty that nobody lives in, if there is room for it. Its ground closes like that of a house or a tree.
    fn ornament(&mut self, id: &'static str, p: (f32, f32), deg: f32) -> bool {
        let elf = self.t.works.castles[self.id as usize].race == 1;
        // Half sizes of closed ground, or the thickness of a trunk.
        let (half, trunk) = match id { "D01" => ((3.0, 3.0), 0.0), "D03" => ((2.5, 2.5), 0.0), "D05" if !elf => ((2.1, 1.5), 0.0), "D05" => ((2.1, 0.4), 0.3), "D02" | "D07" => ((1.0, 1.0), 1.0), "D06" => ((0.8, 0.8), 0.5), _ => ((0.4, 0.4), 0.35) };
        let c = &self.t.works.castles[self.id as usize];
        let at = world(self.p, self.turn, p.0, p.1);
        if (c.flag.0 - at.0).hypot(c.flag.1 - at.1) < 6.5 + half.0 || c.ramps.iter().any(|r| { let f = self.t.works.ramps[*r as usize].foot; (f.0 - at.0).hypot(f.1 - at.1) < 6.0 + half.0 }) {
            return false;
        }
        let r = half.0 + 0.6;
        for i in -2..=2 {
            for j in -2..=2 {
                let c = self.t.cell(at.0 + i as f32 * r / 2.0, at.1 + j as f32 * r / 2.0);
                if self.t.built[c] || self.t.works.cell[c] != 0 {
                    return false;
                }
            }
        }
        let y = self.ground(p);
        self.place(id, p, y, deg, [1.0; 3]);
        if trunk == 0.0 {
            self.solid(p, deg, half, id == "D01", y + 1.0);
        } else if id == "D05" {
            let (s, c) = (deg.to_radians().sin(), deg.to_radians().cos());
            for k in [-1.85, 1.85] {
                self.trunk((p.0 + k * c, p.1 - k * s), trunk);
            }
        } else {
            self.trunk(p, trunk);
        }
        true
    }

    /// Trees, fountains and stalls of the Human castle, in places that the streets do not need.
    pub(super) fn adorn(&mut self, half: i32, ward: (i32, i32, i32), keep: (i32, i32, i32)) {
        let (h, w, front) = (half as f32 * CELL, ward.0 as f32 * CELL, ward.2 as f32 * CELL);
        for s in [-1.0, 1.0] {
            // The avenue and the roads to the side gates.
            let (mut d, mut k) = (front + 26.0, 0);
            while d < h - 13.0 {
                self.ornament(if k % 2 == 0 { "D04" } else { "D06" }, (s * 8.4, d), 0.0);
                (d, k) = (d + 5.5, k + 1);
            }
            let (mut d, mut k) = (w + 7.0, 0);
            while d < h - 13.0 {
                for q in [-1.0, 1.0] {
                    self.ornament(if k % 2 == 0 { "D04" } else { "D06" }, (q * d, s * 8.4), 90.0);
                }
                (d, k) = (d + 6.0, k + 1);
            }
            // Market behind the front wall.
            let mut x = 19.0;
            while x < h - 14.0 {
                self.ornament("D05", (s * x, h - 12.2), 0.0);
                x += 7.5;
            }
            // Square of the inner ward.
            self.ornament("D01", (s * 17.0, front - 12.0), 0.0);
            for z in [front - 19.5, front - 7.5] {
                self.ornament("D02", (s * 10.4, z), 0.0);
                self.ornament("D03", (s * 26.0, z), 0.0);
                self.ornament("D06", (s * 21.5, z), 0.0);
            }
            for x in [31.0, 34.5, 38.0] {
                self.ornament(if x == 34.5 { "D04" } else { "D06" }, (s * x, front - 6.5), 0.0);
            }
            self.ornament("D05", (s * 33.5, front - 14.0), 0.0);
            // Terrace of the cathedral.
            let f = keep.2 as f32 * CELL;
            self.ornament("D07", (s * 10.5, f - 6.0), 0.0);
            for z in [6.0, 14.0, 22.0, 30.0, 38.0] {
                self.ornament("D06", (s * 17.5, f - z), 0.0);
            }
            // Cypresses behind the houses.
            let mut z = -h + 13.0;
            while z < h - 13.0 {
                self.ornament("D06", (s * (h - 12.5), z), 0.0);
                z += 11.0;
            }
        }
    }

    fn trunk(&mut self, p: (f32, f32), r: f32) {
        let q = world(self.p, self.turn, p.0, p.1);
        self.t.add_trunk(q.0, q.1, r);
    }
}
