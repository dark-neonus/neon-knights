//! Places away from the main road that are worth a small party: camps, shrines, watchtowers, relics.
use super::*;

pub const CAMP: u8 = 0;
pub const SHRINE: u8 = 1;
pub const WATCH: u8 = 2;
pub const RELIC: u8 = 3;
/// Seconds a side must stay alone at a place to take it, and the player at a relic.
pub const HOLD: f32 = 10.0;
const FETCH: f32 = 3.0;
/// How far a watchtower shows the enemy: this share of the land's width, within limits.
const LOOKOUT: [f32; 3] = [0.16, 140.0, 380.0];
/// Distance between the bases from which on a land has two and three pairs of towers.
const PAIRS: [f32; 2] = [420.0, 1000.0];
/// More harm by the side that holds a shrine.
pub const BLESSING: f32 = 1.1;
/// Ticks between two gifts of a camp.
const GIFT: u32 = 1800;

/// What a relic gives to the player for the rest of the battle.
pub const HEALTH: u8 = 0;
pub const MANA: u8 = 1;
pub const SPEED: u8 = 2;
pub const DAMAGE: u8 = 3;
pub const PIERCE: u8 = 4;

#[derive(Clone, Copy, Default, Serialize, Deserialize)]
#[serde(default)]
pub struct Place {
    pub kind: u8,
    pub pos: [f32; 3],
    pub radius: f32,
    /// -1 nobody. A relic belongs to nobody until the player has fetched it, then it is spent.
    pub owner: i8,
    /// 1: team 0 holds it fully, -1: team 1.
    pub progress: f32,
    /// Men there, by team.
    pub count: [u32; 2],
    /// Relics: which gift, see `HEALTH` to `PIERCE`.
    pub boon: u8,
    /// Watchtowers: men on top, by team, and whether it has fallen: then nobody can hold the place.
    pub top: [u32; 2],
    pub gone: bool,
}

impl Place {
    /// Does a tower there look out for this side? It holds it, or has somebody on top.
    pub(super) fn shows(&self, team: u8) -> bool {
        self.kind == WATCH && !self.gone && (self.owner == team as i8 || self.top[team as usize] > 0)
    }

    pub(super) fn at_tower(&self, t: &crate::land::world::Tower) -> bool {
        (t.at.0 - self.pos[0]).hypot(t.at.1 - self.pos[2]) < 1.0
    }
}

impl Sim {
    /// Chooses the places of this land. They lie the same way for both sides, as far as the land allows.
    pub fn lay_places(&mut self, flags: &[(f32, f32)]) {
        let t = &self.terrain;
        let [a, b] = self.base;
        let span = (b.0 - a.0).hypot(b.1 - a.1).max(1.0);
        let (ux, uz) = ((b.0 - a.0) / span, (b.1 - a.1) / span);
        let wide = (span / 330.0).clamp(1.0, 2.2);
        // Along the line between the bases from 0 to 1, and to its side in metres.
        let from = |s: f32, l: f32| (a.0 + ux * span * s - uz * l, a.1 + uz * span * s + ux * l);
        let to = |p: (f32, f32)| (((p.0 - a.0) * ux + (p.1 - a.1) * uz) / span, (p.1 - a.1) * ux - (p.0 - a.0) * uz);
        let middle = flags.iter().copied().min_by(|p, q| (to(*p).0 - 0.5).abs().total_cmp(&(to(*q).0 - 0.5).abs())).unwrap_or(from(0.5, 0.0));
        // Most lands look the same from both ends after half a turn, the border castle does not.
        let whole = flags.iter().filter(|f| flags.iter().any(|g| (f.0 + g.0 - t.size).hypot(f.1 + g.1 - t.size) < 40.0)).count() == flags.len();
        let twin = |p: (f32, f32)| if whole { (t.size - p.0, t.size - p.1) } else { let q = to(p); from(1.0 - q.0, q.1) };
        let open = |p: (f32, f32), taken: &[Place]| {
            p.0 > 30.0 && p.1 > 30.0 && p.0 < t.size - 30.0 && p.1 < t.size - 30.0
                && self.flow.iter().all(|f| f.ground[t.cell(p.0, p.1)] != 0)
                && self.base.iter().all(|q| (p.0 - q.0).hypot(p.1 - q.1) > 60.0 * wide)
                && flags.iter().all(|q| (p.0 - q.0).hypot(p.1 - q.1) > 36.0 * wide)
                && aside(p, a, middle).min(aside(p, middle, b)) > 32.0 * wide
                && taken.iter().all(|q| (p.0 - q.pos[0]).hypot(p.1 - q.pos[2]) > 40.0 * wide)
                && t.works.castles.iter().all(|c| (p.0 - c.centre.0).hypot(p.1 - c.centre.1) > c.half * 1.45 + 30.0)
        };
        let even = |p: (f32, f32)| {
            let h = t.height(p.0, p.1);
            h > crate::land::world::WATER + 0.5 && (0..8).all(|k| {
                let (s, c) = (k as f32 * std::f32::consts::FRAC_PI_4).sin_cos();
                let q = (p.0 + 7.0 * s, p.1 + 7.0 * c);
                (t.height(q.0, q.1) - h).abs() < 2.2 && !t.is_blocked(q.0, q.1)
            }) && !t.is_blocked(p.0, p.1)
        };
        // The nearest fitting ground around a place.
        let near = |p: (f32, f32), taken: &[Place]| (0..900).map(|k| {
            let (r, w) = (4.0 * (k as f32).sqrt(), k as f32 * 2.399_963);
            (p.0 + r * w.cos(), p.1 + r * w.sin())
        }).find(|q| open(*q, taken) && even(*q));
        let mut all: Vec<Place> = vec![];
        let place = |kind: u8, p: (f32, f32)| Place { kind, pos: [p.0, t.height(p.0, p.1), p.1], radius: [9.0, 8.0, 12.0, 6.0][kind as usize], owner: -1, ..Default::default() };
        // A pair of wild things, or else open ground.
        let pair = |all: &mut Vec<Place>, kind: u8, things: Vec<(f32, f32)>, spare: (f32, f32)| {
            let mut best: Option<(f32, [(f32, f32); 2])> = None;
            for (i, p) in things.iter().enumerate().filter(|p| open(*p.1, all)) {
                let m = twin(*p);
                let mate = things.iter().enumerate().filter(|q| q.0 != i && open(*q.1, all)).map(|q| ((q.1.0 - m.0).hypot(q.1.1 - m.1), *q.1)).min_by(|x, y| x.0.total_cmp(&y.0));
                if let Some((d, q)) = mate.filter(|m| m.0 < 0.12 * span) {
                    let cost = d + 0.3 * to(*p).1.abs();
                    if best.is_none_or(|b| cost < b.0) {
                        best = Some((cost, [*p, q]));
                    }
                }
            }
            let two = best.map(|b| b.1).or_else(|| {
                let p = near(from(spare.0, spare.1 * span), all)?;
                Some([p, near(twin(p), all)?])
            });
            for p in two.into_iter().flatten() {
                all.push(place(kind, p));
            }
        };
        // Every lone tower, and more of them on wide land.
        all.extend(t.wild.towers.iter().map(|w| Place { pos: [w.at.0, w.y, w.at.1], ..place(WATCH, w.at) }));
        let old = all.len();
        for spare in [(0.36, 0.2), (0.45, -0.34), (0.2, 0.36), (0.3, -0.2)] {
            if all.len() >= 2 + 2 * PAIRS.iter().filter(|p| span > **p).count() {
                break;
            }
            pair(&mut all, WATCH, vec![], spare);
        }
        let snap = |v: f32| (v / 4.0).floor() * 4.0 + 2.0;
        for p in &mut all[old..] {
            (p.pos[0], p.pos[2]) = (snap(p.pos[0]), snap(p.pos[2]));
            p.pos[1] = t.height(p.pos[0], p.pos[2]);
        }
        let more: Vec<(f32, f32, u32)> = all[old..].iter().map(|p| {
            // The ladder on the side of the nearer base.
            let q = [a, b].into_iter().min_by(|x, y| (x.0 - p.pos[0]).hypot(x.1 - p.pos[2]).total_cmp(&(y.0 - p.pos[0]).hypot(y.1 - p.pos[2]))).unwrap();
            let (dx, dz) = (q.0 - p.pos[0], q.1 - p.pos[2]);
            (p.pos[0], p.pos[2], if dx.abs() > dz.abs() { if dx > 0.0 { 1 } else { 3 } } else if dz > 0.0 { 0 } else { 2 })
        }).collect();
        pair(&mut all, RELIC, t.wild.caves.iter().map(|c| c.at).collect(), (0.42, -0.3));
        let side = all.first().map_or(1.0, |p| -to((p.pos[0], p.pos[2])).1.signum());
        pair(&mut all, CAMP, vec![], (0.27, 0.24 * side));
        if let Some(p) = [0.22, -0.22, 0.32, -0.32].iter().find_map(|l| near(from(0.5, l * span), &all).filter(|p| (to(*p).0 - 0.5).abs() < 0.1)) {
            all.push(place(SHRINE, p));
        }
        if !more.is_empty() {
            Arc::make_mut(&mut self.terrain).add_towers(&more);
            self.turned = true;
        }
        let luck = self.land() as usize;
        for (k, p) in all.iter_mut().filter(|p| p.kind == RELIC).enumerate() {
            p.boon = ((luck % 5 + k * (1 + luck / 5 % 4)) % 5) as u8;
        }
        // No trees stand on them in a forest.
        if !self.terrain.wild.forest.trees.is_empty() {
            let open: Vec<[f32; 3]> = all.iter().map(|p| [p.pos[0], p.pos[2], p.radius + 5.0]).collect();
            Arc::make_mut(&mut self.terrain).clear_wood(&open);
        }
        self.places = all;
    }

    /// Does this side hold a place of that kind?
    pub fn holds(&self, team: u8, kind: u8) -> bool {
        self.places.iter().any(|p| p.kind == kind && p.owner == team as i8)
    }

    /// Does a watchtower of this side see that spot?
    pub fn watched(&self, team: u8, x: f32, z: f32) -> bool {
        self.places.iter().any(|p| p.shows(team) && (p.pos[0] - x).hypot(p.pos[2] - z) < self.lookout())
    }

    /// How far one sees from a watchtower.
    pub fn lookout(&self) -> f32 {
        (self.terrain.size * LOOKOUT[0]).clamp(LOOKOUT[1], LOOKOUT[2])
    }

    /// The places of fallen towers.
    pub(super) fn lose_places(&mut self) {
        for k in 0..self.places.len() {
            let p = &self.places[k];
            if p.kind == WATCH && !p.gone && self.terrain.wild.towers.iter().any(|t| t.fallen && p.at_tower(t)) {
                let p = &mut self.places[k];
                (p.gone, p.owner, p.progress, p.count, p.top) = (true, -1, 0.0, [0; 2], [0; 2]);
                let at = p.pos;
                self.tell(What::Place, at, k as f32, -1.0);
            }
        }
    }

    /// Has the player fetched the relic with this gift?
    pub fn gifted(&self, boon: u8) -> bool {
        self.places.iter().any(|p| p.kind == RELIC && p.owner == 0 && p.boon == boon)
    }

    /// What the player's relics change about him.
    pub(super) fn gifts(&self, mut def: UnitDef) -> UnitDef {
        for p in self.places.iter().filter(|p| p.kind == RELIC && p.owner == 0) {
            match p.boon {
                HEALTH => def.hp *= 1.4,
                SPEED => def.speed *= 1.2,
                DAMAGE => def.damage *= 1.25,
                _ => {}
            }
        }
        def
    }

    /// The side that holds a shrine strikes harder.
    pub(super) fn blessing(&self, i: usize, by: u32) -> f32 {
        let Some(o) = self.units.get(by as usize) else { return 1.0 };
        if o.team != self.units[i].team && self.holds(o.team, SHRINE) { BLESSING } else { 1.0 }
    }

    pub(super) fn step_places(&mut self, m: &mut Match) {
        if self.tick % 6 != 0 || m.winner >= 0 {
            return;
        }
        let me = self.units.get(self.player.id as usize).map(|u| u.pos);
        for k in 0..self.places.len() {
            let mut p = self.places[k];
            if p.gone {
                continue;
            }
            if p.kind == WATCH && let Some(t) = self.terrain.wild.towers.iter().position(|t| p.at_tower(t)) {
                p.top = [0; 2];
                self.units.iter().filter(|u| u.alive && u.aloft() && u.perch() == Some(t)).for_each(|u| p.top[u.team as usize] += 1);
            }
            let (units, mut n) = (&self.units, [0u32; 2]);
            self.coarse.each(p.pos[0], p.pos[2], p.radius, |j| {
                let u = &units[j];
                if u.alive && (u.pos[0] - p.pos[0]).hypot(u.pos[2] - p.pos[2]) < p.radius {
                    n[u.team as usize] += 1;
                }
            });
            p.count = n;
            let step = 6.0 * DT;
            if p.kind == RELIC {
                // Only the player can use it. Enemies close by keep him from it.
                let there = p.owner < 0 && n[1] == 0 && me.is_some_and(|q| (q[0] - p.pos[0]).hypot(q[2] - p.pos[2]) < p.radius && (q[1] - p.pos[1]).abs() < 4.0);
                if p.owner < 0 {
                    p.progress = if there { p.progress + step / FETCH } else { (p.progress - step / FETCH).max(0.0) };
                }
            } else {
                // Alone there one side takes it; when nobody is left it stays or goes back to whose it is.
                let owned = [0.0, 1.0, -1.0][(p.owner + 1) as usize];
                let goal = match n { [0, 0] => owned, [_, 0] => 1.0, [0, _] => -1.0, _ => p.progress };
                let pace = step / HOLD * if owned == -goal { 2.0 } else { 1.0 };
                p.progress += (goal - p.progress).clamp(-pace, pace);
            }
            p.progress = p.progress.clamp(-1.0, 1.0);
            let owner = if p.progress > 0.999 { 0 } else if p.progress < -0.999 { 1 } else { p.owner };
            if owner != p.owner {
                p.owner = owner;
                self.tell(What::Place, p.pos, k as f32, owner as f32);
                if p.kind == RELIC && p.boon == HEALTH {
                    let u = &mut self.units[self.player.id as usize];
                    u.hp += 0.4 * self.defs[0][u.kind as usize].hp;
                }
            }
            self.places[k] = p;
        }
        if self.gifted(MANA) {
            let h = &mut self.magic.heroes[0];
            h.mana = (h.mana + 4.0 * 6.0 * DT).min(h.most());
        }
        if self.tick % GIFT == 0 {
            for t in 0..2 {
                let camps = self.places.iter().filter(|p| p.kind == CAMP && p.owner == t as i8).count() as i32;
                // The larger the battle, the larger the gift.
                let n = (camps * (m.start / 40).max(2)).min(m.gifts[t]);
                m.gifts[t] -= n;
                m.pool[t] += n;
            }
        }
    }
}

/// Distance of a place from a straight road.
fn aside(p: (f32, f32), a: (f32, f32), b: (f32, f32)) -> f32 {
    let (dx, dz) = (b.0 - a.0, b.1 - a.1);
    let s = (((p.0 - a.0) * dx + (p.1 - a.1) * dz) / (dx * dx + dz * dz).max(1.0)).clamp(0.0, 1.0);
    (p.0 - a.0 - dx * s).hypot(p.1 - a.1 - dz * s)
}

#[cfg(test)]
#[test]
fn every_land_has_fair_places_that_can_be_taken() {
    for id in ["L01", "L02", "L03", "L03D", "L04", "L10"] {
        let m = crate::land::world::Map::load(id, 7);
        let mut s = Sim::new(m.terrain, m.bases);
        s.hold(&m.owners);
        s.lay_places(&m.flags);
        for p in &s.places {
            let far = s.base.map(|b| (b.0 - p.pos[0]).hypot(b.1 - p.pos[2]) as i32);
            println!("{id} {} at {:?}, {far:?} from the bases, boon {}", ["camp", "shrine", "watch", "relic"][p.kind as usize], p.pos.map(|v| v as i32), p.boon);
        }
        assert!((5..=12).contains(&s.places.len()), "{id}: {}", s.places.len());
        s.start_counts(&m.flags, [vec![4], vec![4]], [0; 2], 1e9);
        let k = s.places.iter().position(|p| p.kind == CAMP).unwrap();
        for u in s.units.iter_mut().filter(|u| u.team == 1) {
            u.alive = false;
        }
        for _ in 0..330 {
            let at = s.places[k].pos;
            s.units[0].pos = at;
            s.step();
            s.game.as_mut().unwrap().winner = -1;
        }
        assert_eq!(s.places[k].owner, 0, "{id}");
    }
}
