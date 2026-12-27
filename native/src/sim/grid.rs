//! Who is where: the living men sorted by cells of the ground, copied close together so that a search touches little memory.
use super::*;

/// What a search needs to know of a man.
#[derive(Clone, Copy, Default)]
pub(super) struct Body {
    pub x: f32,
    pub y: f32,
    pub z: f32,
    pub id: u32,
    pub kind: u8,
    /// He stands on a wall.
    pub up: bool,
}

pub(super) struct Grid {
    cell: f32,
    n: usize,
    /// First man and number of men of every cell; only the cells in `used` are ever touched, so the size of the map costs nothing.
    start: Vec<u32>,
    count: Vec<u32>,
    used: Vec<u32>,
    men: Vec<Body>,
}

impl Grid {
    pub fn new(size: f32, cell: f32) -> Self {
        let n = (size / cell).ceil() as usize;
        Grid { cell, n, start: vec![0; n * n], count: vec![0; n * n], used: vec![], men: vec![] }
    }

    fn at(&self, v: f32) -> usize {
        ((v / self.cell).max(0.0) as usize).min(self.n - 1)
    }

    pub fn rebuild(&mut self, units: &[Unit]) {
        self.fill(units, |_| true);
    }

    fn fill(&mut self, units: &[Unit], fits: impl Fn(&Unit) -> bool) {
        for c in self.used.drain(..) {
            self.count[c as usize] = 0;
        }
        let place = |u: &Unit| self.at(u.pos[2]) * self.n + self.at(u.pos[0]);
        let cells: Vec<(u32, u32)> = units.iter().enumerate().filter(|(_, u)| u.alive && fits(u)).map(|(i, u)| (place(u) as u32, i as u32)).collect();
        for (c, _) in &cells {
            if self.count[*c as usize] == 0 {
                self.used.push(*c);
            }
            self.count[*c as usize] += 1;
        }
        self.used.sort_unstable();
        let mut sum = 0;
        for c in &self.used {
            self.start[*c as usize] = sum;
            sum += self.count[*c as usize];
            self.count[*c as usize] = 0;
        }
        self.men.resize(cells.len(), Body::default());
        for (c, i) in cells {
            let (c, u) = (c as usize, &units[i as usize]);
            self.men[(self.start[c] + self.count[c]) as usize] = Body { x: u.pos[0], y: u.pos[1], z: u.pos[2], id: i, kind: u.kind, up: u.deck != NONE };
            self.count[c] += 1;
        }
    }

    fn men(&self, c: usize) -> &[Body] {
        match self.count[c] {
            0 => &[],
            n => &self.men[self.start[c] as usize..][..n as usize],
        }
    }

    pub fn each_body(&self, x: f32, z: f32, r: f32, mut f: impl FnMut(&Body)) {
        for cz in self.at(z - r)..=self.at(z + r) {
            for cx in self.at(x - r)..=self.at(x + r) {
                self.men(cz * self.n + cx).iter().for_each(&mut f);
            }
        }
    }

    pub fn each(&self, x: f32, z: f32, r: f32, mut f: impl FnMut(usize)) {
        self.each_body(x, z, r, |b| f(b.id as usize));
    }
}

/// Wide cells, for each team its own, and how far the nearest man of a team is from every cell.
pub(super) struct Sides {
    teams: [Grid; 2],
    /// In cells, counted along the longer axis. Renewed every few ticks; nobody crosses a cell in that time.
    far: [Vec<u8>; 2],
    age: u32,
}
const RENEW: u32 = 6;

impl Sides {
    pub fn new(size: f32) -> Self {
        let g = || Grid::new(size, COARSE);
        let n = g().start.len();
        Sides { teams: [g(), g()], far: [vec![0; n], vec![0; n]], age: 0 }
    }

    pub fn rebuild(&mut self, units: &[Unit]) {
        for t in 0..2 {
            self.teams[t].fill(units, |u| u.team == t as u8);
            if self.age % RENEW == 0 {
                self.measure(t);
            }
        }
        self.age += 1;
    }

    fn measure(&mut self, t: usize) {
        let (g, far) = (&self.teams[t], &mut self.far[t]);
        far.fill(u8::MAX - 1);
        for c in &g.used {
            far[*c as usize] = 0;
        }
        let n = g.n;
        for i in 0..n * n {
            if far[i] > 0 {
                let (x, z) = (i % n, i / n);
                let mut best = far[i];
                if x > 0 { best = best.min(far[i - 1] + 1) }
                if z > 0 {
                    for k in [i - n - (x > 0) as usize, i - n, i - n + (x + 1 < n) as usize] { best = best.min(far[k] + 1) }
                }
                far[i] = best.min(u8::MAX - 1);
            }
        }
        for i in (0..n * n).rev() {
            if far[i] > 0 {
                let (x, z) = (i % n, i / n);
                let mut best = far[i];
                if x + 1 < n { best = best.min(far[i + 1] + 1) }
                if z + 1 < n {
                    for k in [i + n - (x > 0) as usize, i + n, i + n + (x + 1 < n) as usize] { best = best.min(far[k] + 1) }
                }
                far[i] = best.min(u8::MAX - 1);
            }
        }
    }

    pub fn each(&self, x: f32, z: f32, r: f32, mut f: impl FnMut(usize)) {
        self.teams.iter().for_each(|g| g.each(x, z, r, &mut f));
    }

    /// Metres to the nearest man of a team, to the size of a cell.
    pub fn near(&self, team: usize, x: f32, z: f32) -> f32 {
        let g = &self.teams[team];
        self.far[team][g.at(z) * g.n + g.at(x)] as f32 * g.cell
    }

    /// Living men of each team near a point.
    pub fn around(&self, x: f32, z: f32, r: f32) -> [u32; 2] {
        [0, 1].map(|t| {
            let mut n = 0;
            self.teams[t].each_body(x, z, r, |b| n += ((b.x - x).hypot(b.z - z) < r) as u32);
            n
        })
    }

    /// The man of a team with the least `cost`, cell ring by cell ring outwards. The cost is the square of the distance, or down to `least` times that.
    pub fn nearest(&self, team: usize, x: f32, z: f32, range: f32, least: f32, cost: impl Fn(&Body, f32) -> Option<f32>) -> u32 {
        let g = &self.teams[team];
        let (cx, cz, n) = (g.at(x) as i32, g.at(z) as i32, g.n as i32);
        let (fx, fz) = (x - cx as f32 * g.cell, z - cz as f32 * g.cell);
        let rim = fx.min(g.cell - fx).min(fz).min(g.cell - fz).max(0.0);
        let (mut best, mut most) = (NONE, range * range);
        let first = (self.far[team][(cz * n + cx) as usize] as i32 - 1).max(0);
        for k in first..n {
            let gap = if k == 0 { 0.0 } else { (k - 1) as f32 * g.cell + rim };
            if gap * gap * least >= most {
                break;
            }
            for j in (cz - k).max(0)..=(cz + k).min(n - 1) {
                let whole = (j - cz).abs() == k;
                let mut i = cx - k;
                while i <= cx + k {
                    if (0..n).contains(&i) {
                        for b in g.men((j * n + i) as usize) {
                            let d = (b.x - x).powi(2) + (b.z - z).powi(2);
                            if let Some(c) = cost(b, d).filter(|c| *c < most) {
                                (best, most) = (b.id, c);
                            }
                        }
                    }
                    i += if whole || k == 0 { 1 } else { 2 * k };
                }
            }
        }
        best
    }
}
