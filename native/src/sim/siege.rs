//! What happens at walls and on the backs of beasts: walls that break, ladders, riders.
use super::*;
use crate::land::solid::Solid;

/// Strength of a stretch of wall per race.
// WALL_HP: dials.rs.
/// Share of a blast that a wall feels, and what one sweep of a beast does to it.
// WALL_HARM: dials.rs.
/// Fire bites deeper into walls, houses and gates.
pub const FIRE_HARM: f32 = 3.2;
pub const FIRE_GATE: f32 = 1.6;
/// Share of a fire that living beings feel.
pub const FIRE_MEN: f32 = 0.6;
pub(super) const HOUSE: f32 = 700.0;
const RAM: f32 = 4000.0;
/// Metres a second on a ladder, and seconds to raise one.
const CLIMB: f32 = 2.2;
const RAISE: f32 = 2.5;
/// Ticks until the ways through a fallen wall are known.
const MEND: u32 = 60;
/// Ladders a side keeps at one castle.
pub(super) const LADDERS: usize = 8;
/// Seconds the men on the wall need to push one over.
/// Men of the reserve that the player's own beast costs.
const BEAST_PRICE: i32 = 8;
const PUSH: f32 = 6.5;
/// The battlements stand this far out from the middle of a wall, and this much higher than its walk.
const FACE: f32 = 4.3;
const RIM: f32 = 1.7;
/// Metres of climbing that the step over the battlements counts for.
const OVER: f32 = 1.8;
/// Places of the besiegers, and metres they keep beyond the reach of the walls.
const CAMPS: usize = 6;
const CAMP_ROOM: f32 = 18.0;

/// Place where a ladder can stand.
#[derive(Clone, Copy, Debug)]
pub struct Spot {
    pub foot: [f32; 3],
    /// Where the ladder leans, on the outside of the battlements.
    pub rim: [f32; 3],
    /// Where a man stands once he is up.
    pub top: [f32; 3],
    pub deck: u32,
    pub castle: u8,
}

#[derive(Clone, Copy, Default, Serialize, Deserialize)]
#[serde(default)]
pub struct Ladder {
    pub spot: u32,
    /// 0 lies on the ground, 1 leans against the wall.
    pub up: f32,
    /// It is being raised, or has been pushed over.
    pub raise: bool,
    push: f32,
}

/// A world with some stretches of wall missing, worked out beside the battle.
pub struct Breach {
    terrain: Terrain,
    solid: Solid,
    flags: Vec<Flow>,
    ways: [Flow; 2],
    kin: [Vec<Flow>; 2],
    holes: Vec<mind::Hole>,
}

impl Sim {
    /// Strength left of every piece of the castles, 1 for what cannot break.
    pub fn wall_state(&self) -> Vec<f32> {
        self.terrain.works.pieces.iter().enumerate().map(|(k, p)| self.strength(p).map_or(1.0, |hp| (self.walls.get(k).copied().unwrap_or(hp) / hp).max(0.0))).collect()
    }

    /// Called once the castles have their owners.
    pub(super) fn build_siege(&mut self) {
        let t = &self.terrain;
        self.walls = t.works.pieces.iter().map(|p| self.strength(p).unwrap_or(f32::MAX)).collect();
        self.spots.clear();
        for p in t.works.pieces.iter().filter(|p| soft(p.id)) {
            let c = &t.works.castles[p.castle as usize];
            let turn = p.yaw.to_radians().sin_cos();
            // The battlements are on this side of every stretch.
            let (nx, nz) = turn;
            if nx * (p.pos[0] - c.centre.0) + nz * (p.pos[2] - c.centre.1) < 0.0 {
                continue;
            }
            // Square to the wall, onto open ground of the right height.
            let far = [7.0, 7.6, 8.2, 8.8, 9.4].into_iter().find(|d| [*d, d + 1.5].iter().all(|m| !t.is_blocked(p.pos[0] + nx * m, p.pos[2] + nz * m)));
            let Some(far) = far else { continue };
            let (x, z) = (p.pos[0] + nx * far, p.pos[2] + nz * far);
            let h = t.height(x, z);
            let deck = [0.0, -0.8, 0.8, -1.6, 1.6].iter().map(|m| t.deck_at(p.pos[0] + nx * m, p.pos[2] + nz * m, h + 23.0)).find(|d| *d != NONE);
            let Some(deck) = deck else { continue };
            let y = t.works.decks[deck as usize].height(p.pos[0], p.pos[2]);
            let free = t.floor(x, z, h) - h < 0.1;
            let foot = [x, h, z];
            if free && (4.0..26.0).contains(&(y - h)) && self.spots.iter().all(|s: &Spot| dist2(&s.foot, &foot) > 9.0) {
                self.spots.push(Spot { foot, rim: [p.pos[0] + nx * FACE, y + RIM, p.pos[2] + nz * FACE], top: [p.pos[0] + nx * 0.3, y, p.pos[2] + nz * 0.3], deck, castle: p.castle });
            }
        }
    }

    /// Where the side without a castle waits: several places around the enemy's one, a short walk from it
    /// and out of bow shot of its walls. None: both sides have a castle, or neither.
    /// Camps of the besiegers and their engines (kind, x, z), for the tests of the maps.
    #[cfg(test)]
    pub(crate) fn siege_places(&self) -> (Vec<(f32, f32)>, Vec<(u8, f32, f32)>) {
        (self.camps.as_ref().map_or(vec![], |c| c.1.clone()), self.engines.iter().map(|e| (e.kind, e.pos[0], e.pos[2])).collect())
    }

    pub(super) fn pitch_camps(&self) -> Option<(u8, Vec<(f32, f32)>)> {
        let team = (0..2u8).find(|t| !self.owners.contains(t))?;
        let t = &self.terrain;
        let c = t.works.castles.first().filter(|_| !self.owners.is_empty())?;
        // The longest bow of the garrison, and room for a squad.
        let clear = race(c.race)[3].range + CAMP_ROOM;
        let off = |q: (f32, f32)| c.posts.iter().map(|p| (p.at.0 - q.0).hypot(p.at.1 - q.1)).fold(f32::MAX, f32::min);
        let open = |q: (f32, f32)| {
            let edge = 16.0..t.size - 16.0;
            edge.contains(&q.0) && edge.contains(&q.1) && [(0.0, 0.0), (6.0, 0.0), (-6.0, 0.0), (0.0, 6.0), (0.0, -6.0)].iter()
                .all(|d| !t.is_blocked(q.0 + d.0, q.1 + d.1) && t.height(q.0 + d.0, q.1 + d.1) > crate::land::world::WATER && self.flow[team as usize].ground[t.cell(q.0 + d.0, q.1 + d.1)] != 0)
        };
        // Is it a short walk from there into the castle, without long ways around rocks and water?
        let near = |q: (f32, f32)| {
            let mut p = [q.0, t.height(q.0, q.1), q.1];
            let far = (q.0 - c.centre.0).hypot(q.1 - c.centre.1);
            for _ in 0..(far * 0.8) as usize + 40 {
                if (p[0] - c.centre.0).abs().max((p[2] - c.centre.1).abs()) < c.half {
                    return true;
                }
                let v = t.follow(&self.flow[team as usize], &p);
                (p[0], p[2]) = (p[0] + v[0] * 2.0, p[2] + v[1] * 2.0);
                p[1] = t.height(p[0], p[2]);
            }
            false
        };
        let all: Vec<(f32, f32)> = (0..32).filter_map(|k| {
            let (sin, cos) = (k as f32 * std::f32::consts::TAU / 32.0).sin_cos();
            (0..60).map(|n| ((c.half + clear * 0.5).max(t.stand) + n as f32 * 4.0, ())).map(|(r, _)| (c.centre.0 + sin * r, c.centre.1 + cos * r))
                .take_while(|q| (q.0 - c.centre.0).hypot(q.1 - c.centre.1) < (c.half + clear + 70.0).max(t.stand + 90.0)).find(|q| off(*q) >= clear && open(*q) && near(*q))
        }).collect();
        // First the side of the old base, then always the one farthest from those already taken.
        let base = self.base[team as usize];
        let far = |a: (f32, f32), b: (f32, f32)| (a.0 - b.0).hypot(a.1 - b.1);
        let mut v: Vec<(f32, f32)> = all.iter().copied().min_by(|a, b| far(*a, base).total_cmp(&far(*b, base))).into_iter().collect();
        while v.len() < CAMPS {
            let room = |p: &(f32, f32)| v.iter().map(|q| far(*p, *q)).fold(f32::MAX, f32::min);
            match all.iter().copied().max_by(|a, b| room(a).total_cmp(&room(b))).filter(|p| room(p) > 40.0) {
                Some(p) => v.push(p),
                None => break,
            }
        }
        (!v.is_empty()).then_some((team, v))
    }

    // --- walls -----------------------------------------------------------------------------------------------------
    /// The nearest stretch of enemy wall (tower, gatehouse, stair, bridge) that can break, not further than `r`.
    pub(super) fn wall_near(&self, team: u8, at: &[f32; 3], r: f32) -> Option<usize> {
        if self.owners.is_empty() {
            return None;
        }
        self.wall_piece(team, at, r)
    }

    #[allow(dead_code)] // giants rush at walls now, see tread.rs
    pub(super) fn ram(&mut self, team: u8, at: [f32; 3], r: f32) {
        if let Some(k) = self.wall_near(team, &at, r) {
            self.hurt_wall(k, RAM);
        }
    }

    /// A blast harms the nearest stretch of wall, every house and thing it reaches, and the bridges.
    pub(super) fn blast_walls(&mut self, team: u8, at: &[f32; 3], radius: f32, damage: f32) {
        // Lone watchtowers stand on every map; nobody breaks one with friends on top.
        if self.terrain.strike_tower(at, radius, damage, |k| self.units.iter().any(|u| u.alive && u.team == team && u.perch() == Some(k))) {
            self.topple();
        }
        self.blast_spans(at, radius, damage);
        if self.owners.is_empty() {
            return;
        }
        if let Some(k) = self.wall_near(team, at, radius * 0.5 + 2.0) {
            self.hurt_wall(k, damage);
        }
        for k in self.things_near(at, radius) {
            self.hurt_wall(k, damage);
        }
    }

    pub fn hurt_wall(&mut self, k: usize, damage: f32) {
        let p = self.terrain.works.pieces[k].clone();
        let Some(whole) = self.strength(&p).filter(|_| self.walls[k] > 0.0) else { return };
        self.walls[k] -= damage;
        let left = (self.walls[k] / whole).max(0.0);
        self.tell(What::Wall, p.pos, k as f32, left);
        if left <= 0.0 {
            self.falling.push(k);
            self.tumble(&p);
        }
    }

    /// Opens the ways through broken walls. The work is done on another thread and taken over when ready.
    pub(super) fn step_walls(&mut self) {
        if let Some((due, rx)) = &mut self.mending {
            // Always after the same time, so that the battle does not depend on the machine.
            if *due == self.tick {
                let b = rx.get_mut().unwrap().recv();
                self.mending = None;
                self.take_breach(*b.expect("the ways are computed"));
            }
        } else if !self.falling.is_empty() || self.turned {
            self.turned = false;
            let (tx, rx) = channel();
            let fallen = std::mem::take(&mut self.falling);
            let work = self.breach_work(fallen);
            std::thread::spawn(move || {
                let _ = tx.send(Box::new(work()));
            });
            self.mending = Some((self.tick + MEND, Mutex::new(rx)));
        }
    }

    fn breach_work(&self, pieces: Vec<usize>) -> impl FnOnce() -> Breach + Send + use<> {
        let (terrain, solid, base) = (self.terrain.clone(), self.solid.clone(), self.base);
        let part = [!self.kin[0].is_empty(), !self.kin[1].is_empty()];
        let tolls = self.tolls();
        let broken: Vec<usize> = (0..self.walls.len()).filter(|k| self.walls[*k] <= 0.0 && crate::land::castle::opens(self.terrain.works.pieces[*k].id)).collect();
        let flags: Vec<(f32, f32)> = self.game.iter().flat_map(|m| m.flags.iter().map(|f| f.pos)).collect();
        move || {
            let (mut t, mut s) = ((*terrain).clone(), (*solid).clone());
            t.works.tolls = tolls; // here, not in the land of the battle: that would copy all of it within one step
            for k in pieces {
                t.breach(k);
                s.remove(k);
            }
            let (ways, kin, flags, holes) = std::thread::scope(|c| {
                let holes = c.spawn(|| mind::holes(&t, &broken, base));
                let ways = c.spawn(|| [t.flow_field(base[1], f32::MAX), t.flow_field(base[0], f32::MAX)]);
                let kin = c.spawn(|| kin_ways(&t, base, &flags, part));
                let hands: Vec<_> = flags.iter().map(|f| c.spawn(|| t.flow_field(*f, f32::MAX))).collect();
                let flags = hands.into_iter().map(|h| h.join().unwrap()).collect();
                (ways.join().unwrap(), kin.join().unwrap(), flags, holes.join().unwrap())
            });
            Breach { flags, ways, kin, holes, solid: s, terrain: t }
        }
    }

    fn take_breach(&mut self, b: Breach) {
        (self.terrain, self.solid) = (Arc::new(b.terrain), Arc::new(b.solid));
        self.flow = b.ways.map(Arc::new);
        self.kin = b.kin;
        self.holes = b.holes;
        if let Some(m) = &mut self.game {
            for (f, way) in m.flags.iter_mut().zip(b.flags) {
                f.flow = way;
            }
        }
        // A bridge or tower that fell while the ways were worked out. Before `renew_ways`, whose threads share the land: then this would copy it.
        let land = Arc::make_mut(&mut self.terrain);
        if land.fell() | land.drop_spans() {
            self.turned = true;
        }
        self.renew_ways();
        // Nobody holds a place that is gone, and no ladder leans against it.
        let terrain = self.terrain.clone();
        let decks = &terrain.works.decks;
        for u in &mut self.units {
            if u.post != NONE && decks[terrain.works.castles[u.post as usize / 4096].posts[u.post as usize % 4096].deck as usize].dead {
                u.post = NONE;
            }
        }
        for k in 0..self.ladders.len() {
            if decks[self.spots[self.ladders[k].spot as usize].deck as usize].dead {
                self.drop_ladder(k);
            }
        }
    }

    /// For a loaded battle: all at once.
    pub(super) fn break_again(&mut self, walls: Vec<f32>) {
        if walls.len() != self.walls.len() {
            return;
        }
        self.walls = walls;
        for (k, p) in self.terrain.clone().works.pieces.iter().enumerate() {
            if let Some(hp) = self.strength(p) {
                self.walls[k] = self.walls[k].min(hp);
            }
        }
        let gone: Vec<usize> = (0..self.walls.len()).filter(|k| self.walls[*k] <= 0.0).collect();
        if !gone.is_empty() || self.gates.iter().any(|g| g.hp <= 0.0) {
            self.weigh_gates();
            let b = self.breach_work(gone)();
            self.take_breach(b);
        }
    }

    // --- ladders ---------------------------------------------------------------------------------------------------
    pub fn spot(&self, l: &Ladder) -> &Spot {
        &self.spots[l.spot as usize]
    }

    fn can_place(&self, team: u8, at: &[f32; 3], r: f32) -> Option<usize> {
        let free = |s: &Spot| self.owners[s.castle as usize] != team && !self.terrain.works.decks[s.deck as usize].dead && self.ladders.iter().all(|l| dist2(&self.spot(l).foot, &s.foot) > 25.0);
        (0..self.spots.len()).map(|k| (dist2(at, &self.spots[k].foot), k)).filter(|q| q.0 < r * r && (at[1] - self.spots[q.1].foot[1]).abs() < 2.5 && free(&self.spots[q.1])).min_by(|a, b| a.0.total_cmp(&b.0)).map(|q| q.1)
    }

    pub(super) fn place_ladder(&mut self, team: u8, at: &[f32; 3], r: f32) -> bool {
        let Some(spot) = self.can_place(team, at, r) else { return false };
        self.ladders.push(Ladder { spot: spot as u32, up: 0.0, raise: true, push: 0.0 });
        self.tell(What::Ladder, self.spots[spot].foot, 1.0, 0.0);
        true
    }

    /// Everyone on it falls.
    pub(super) fn drop_ladder(&mut self, k: usize) {
        let s = self.spots[self.ladders[k].spot as usize];
        self.ladders[k].raise = false;
        self.ladders[k].push = 0.0;
        self.tell(What::Ladder, s.top, 0.0, 0.0);
        let out = [s.foot[0] - s.top[0], s.foot[2] - s.top[2]];
        for i in 0..self.units.len() {
            let u = &mut self.units[i];
            if u.alive && u.ladder == k as u32 + 1 {
                let high = u.pos[1] - s.foot[1];
                u.ladder = 0;
                u.fly = 0.5;
                if i as u32 == self.player.id {
                    self.player.fall = 0.5;
                }
                self.means = deeds::FALL;
                self.hurt(i, high * 11.0, None, NONE);
                self.means = deeds::BLOW;
                self.units[i].shove = [out[0] * 1.2, out[1] * 1.2];
            }
        }
    }

    pub(super) fn step_ladders(&mut self) {
        self.low = vec![false; self.ladders.len()];
        if !self.ladders.is_empty() {
            for u in self.units.iter().filter(|u| u.ladder != 0) {
                let k = u.ladder as usize - 1;
                if self.ladders.get(k).is_some_and(|l| u.pos[1] <= self.spots[l.spot as usize].foot[1] + 1.7) {
                    self.low[k] = true;
                }
            }
        }
        for k in 0..self.ladders.len() {
            let (s, l) = (self.spots[self.ladders[k].spot as usize], &mut self.ladders[k]);
            l.up = if l.raise { (l.up + DT / RAISE).min(1.0) } else { (l.up - DT * 1.5).max(0.0) };
            if l.up < 1.0 || self.tick % 6 != 0 {
                continue;
            }
            let team = self.owners[s.castle as usize];
            let (mut push, mut hold) = (0, 0);
            self.fine.each(s.top[0], s.top[2], 2.4, |j| {
                let u = &self.units[j];
                if u.deck != NONE && j as u32 != self.player.id && u.stun <= 0.0 && dist2(&u.pos, &s.top) < 5.8 && (u.pos[1] - s.top[1]).abs() < 1.5 {
                    if u.team == team { push += 1 } else { hold += 1 }
                }
            });
            let l = &mut self.ladders[k];
            l.push = if push > 0 && hold == 0 { l.push + 6.0 * DT } else { 0.0 };
            if l.push > PUSH {
                self.drop_ladder(k);
            }
        }
    }

    /// The way of a man who storms a castle over its walls. None: he goes on as he would.
    pub(super) fn storm(&self, u: &Unit, i: usize, out: &mut men::Out) -> Option<[f32; 2]> {
        let m = self.game.as_ref()?;
        let f = m.flags[m.squads[u.squad as usize].goal].pos;
        let c = self.terrain.works.castles.iter().position(|c| c.flag == f)?;
        let castle = &self.terrain.works.castles[c];
        if self.owners[c] == u.team || matches!(u.kind, RIDER | MOUNTED) || u.deck != NONE || (u.pos[0] - castle.centre.0).hypot(u.pos[2] - castle.centre.1) > castle.half + 70.0 {
            return None;
        }
        let squad = &m.squads[u.squad as usize];
        if squad.to != 0 {
            return None;
        }
        // Nobody climbs where he can walk in, unless there is a great throng before the opening.
        let door = self.entry(squad).filter(|h| h.castle as usize == c)?;
        let walks = self.is_open(squad.entry as usize - 1);
        if walks && (u.seed % 3 != 0 || self.around(door.pos.0, door.pos.1, 16.0)[u.team as usize] < 45) {
            return None;
        }
        // Up a ladder that stands close by.
        let near = self.ladders.iter().enumerate().filter(|(_, l)| self.spot(l).castle as usize == c).map(|(k, l)| (dist2(&u.pos, &self.spot(l).foot), k)).min_by(|a, b| a.0.total_cmp(&b.0));
        if let Some((d, k)) = near.filter(|q| q.0 < if u.squad % 3 == 0 { 100.0 } else { 225.0 }) {
            let (l, s) = (self.ladders[k], *self.spot(&self.ladders[k]));
            if (s.foot[1] - u.pos[1]).abs() > 3.0 {
                return None;
            }
            if d < 1.8 {
                if !l.raise {
                    out.acts.push((i as u32, men::Act::Raise(k)));
                }
                if l.up >= 1.0 && !self.low[k] {
                    out.acts.push((i as u32, men::Act::Climb(k)));
                }
                return Some([0.0; 2]);
            }
            let l = d.sqrt();
            let (dx, dz) = ((s.foot[0] - u.pos[0]) / l, (s.foot[2] - u.pos[2]) / l);
            // Those behind wait their turn at arm's length.
            let queue = if l < 5.0 && (u.seed + i as u32) % 3 == 0 && self.ladders[k].up < 1.0 { 0.2 } else { 1.0 };
            return (!self.terrain.is_blocked(u.pos[0] + dx * l.min(3.0), u.pos[2] + dz * l.min(3.0))).then_some([dx * queue, dz * queue]);
        }
        // Two of three squads look for a place of their own while the gate is shut.
        if u.squad % 3 == 0 || walks {
            return None;
        }
        let door = [door.pos.0, self.terrain.height(door.pos.0, door.pos.1), door.pos.1];
        let door = (dist2(&door, &u.pos), door);
        if door.0 > 90.0 * 90.0 {
            return None;
        }
        let sees = |s: &Spot| {
            let d = (s.foot[0] - u.pos[0]).hypot(s.foot[2] - u.pos[2]);
            let n = (d / 3.0).ceil().max(1.0);
            (1..=n as i32).all(|k| !self.terrain.is_blocked(u.pos[0] + (s.foot[0] - u.pos[0]) * k as f32 / n, u.pos[2] + (s.foot[2] - u.pos[2]) * k as f32 / n))
        };
        let pick = self.spots.iter().filter(|s| s.castle as usize == c && dist2(&s.foot, &door.1) < 50.0 * 50.0 && !self.terrain.works.decks[s.deck as usize].dead && self.ladders.iter().all(|l| dist2(&self.spot(l).foot, &s.foot) > 25.0) && sees(s))
            .min_by_key(|s| ((dist2(&s.foot, &door.1).sqrt() - 14.0 - (u.squad % 5) as f32 * 7.0).abs() * 10.0) as u32 + (u.squad / 3 % 2) * ((s.foot[0] - door.1[0]) * (door.1[2] - castle.centre.1) > (s.foot[2] - door.1[2]) * (door.1[0] - castle.centre.0)) as u32 * 900)?;
        let (d, foot) = (dist2(&pick.foot, &u.pos).sqrt(), pick.foot);
        if d < 5.0 && (foot[1] - u.pos[1]).abs() < 2.0 {
            if self.ladders.len() < LADDERS {
                out.acts.push((i as u32, men::Act::Bring));
            }
            return None;
        }
        let (dx, dz) = ((foot[0] - u.pos[0]) / d, (foot[2] - u.pos[2]) / d);
        [2.0f32, 5.0, 9.0].iter().all(|a| !self.terrain.is_blocked(u.pos[0] + dx * a.min(d), u.pos[2] + dz * a.min(d))).then_some([dx, dz])
    }

    /// Moves a man along his ladder; `way` 1 up, -1 down. True while he is on it.
    pub(super) fn step_rung(&self, u: &mut Unit, way: f32) -> bool {
        let Some(l) = self.ladders.get(u.ladder as usize - 1).filter(|l| l.up >= 1.0) else {
            u.ladder = 0;
            u.fly = 0.1;
            return false;
        };
        let s = self.spot(l);
        u.rung += way * CLIMB * DT * if u.kind == PIKEMAN { 0.5 } else { 1.0 }; // the shield is heavy
        let high = s.rim[1] - s.foot[1];
        let out = [s.foot[0] - s.rim[0], s.foot[2] - s.rim[2]];
        let l = out[0].hypot(out[1]).max(0.1);
        // His body hangs on the outer side of the rungs.
        let (bx, bz) = (out[0] / l * 0.4, out[1] / l * 0.4);
        if u.rung < high {
            let k = (u.rung / high).max(0.0);
            u.pos = [s.foot[0] - out[0] * k + bx, s.foot[1] + high * k, s.foot[2] - out[1] * k + bz];
        } else {
            // Over the battlements first, then down onto the walk.
            let k = ((u.rung - high) / OVER).min(1.0);
            let y = s.rim[1] + 0.2 - (s.rim[1] + 0.2 - s.top[1]) * ((k - 0.6) / 0.4).max(0.0);
            u.pos = [s.rim[0] + bx + (s.top[0] - s.rim[0] - bx) * k, y, s.rim[2] + bz + (s.top[2] - s.rim[2] - bz) * k];
        }
        u.yaw = (-out[0]).atan2(-out[1]);
        u.vel = [0.0; 2];
        u.shove = [0.0; 2];
        if u.rung >= high + OVER {
            u.pos = s.top;
            u.deck = s.deck;
            u.ladder = 0;
        } else if u.rung <= 0.0 && way < 0.0 {
            u.ladder = 0;
        }
        u.ladder != 0
    }

    /// What the player can do where he stands: 1 climb, 2 push a ladder over, 3 climb down, 4 step on a beast, 5 step off, 6 let go, 7 work a siege engine, 8 leave it, 9 into a giant's basket, 10 up to its lookout, 11 to its reins, 12 up a watchtower, 13 down from it; and whether F raises a ladder.
    pub fn at_hand(&self, u: &Unit) -> (u8, bool) {
        if u.perch().is_some() {
            return (if u.rung == 1.0 { 13 } else { 0 }, false);
        }
        if u.mount != 0 {
            let team = self.units[u.mount as usize - 1].team as usize;
            let basket = self.baskets[team][2] > 0.0;
            return (if let Some(s) = self.rein_key(u) { s } else if basket && u.rung == 0.0 && u.seat[0].abs() > self.decks[team][0] - EDGE { 9 } else { self.at_tower(u) }, false);
        }
        if u.ladder != 0 {
            return (6, false);
        }
        if self.player.engine != 0 {
            return (8, false);
        }
        for l in &self.ladders {
            let s = self.spot(l);
            if dist2(&u.pos, &s.foot) < 6.3 && (u.pos[1] - s.foot[1]).abs() < 2.0 {
                return (1, false);
            }
            if l.raise && dist2(&u.pos, &s.top) < 5.0 && (u.pos[1] - s.top[1]).abs() < 1.5 {
                return (if self.owners[s.castle as usize] == u.team { 2 } else { 3 }, false);
            }
        }
        let place = !self.owners.is_empty() && self.can_place(u.team, &u.pos, 9.0).is_some();
        (if self.basket_near(u).is_some() { 9 } else if self.mount_near(u).is_some() { 4 } else if self.engine_near(u).is_some() { 7 } else if self.tower_near(u, perch::FOOT).is_some() && self.fits(self.player.id as usize) { 12 } else { 0 }, place)
    }

    /// The player's keys at ladders and beasts. True if they had a meaning here.
    pub(super) fn handle(&mut self, u: &mut Unit) -> bool {
        let near = |s: &Self, top: bool| (0..s.ladders.len()).min_by(|a, b| {
            let d = |k: &usize| { let q = s.spot(&s.ladders[*k]); dist2(&u.pos, if top { &q.top } else { &q.foot }) };
            d(a).total_cmp(&d(b))
        }).unwrap_or(0);
        match self.at_hand(u).0 {
            1 | 3 if u.mount != 0 => self.tower_key(u, true, true),
            k @ (9 | 10 | 11) if u.mount != 0 => self.go_to(u, k),
            9 => {
                let (b, side) = self.basket_near(u).unwrap_or((0, 1.0));
                let basket = self.baskets[u.team as usize];
                (u.mount, u.rung, u.seat) = (b, side * 3.0, [side * basket[0], basket[1]]);
            }
            1 => {
                let k = near(self, false);
                if self.ladders[k].up >= 1.0 { (u.ladder, u.rung) = (k as u32 + 1, 0.0) } else { self.ladders[k].raise = true }
            }
            2 => self.drop_ladder(near(self, true)),
            3 => {
                let k = near(self, true);
                let s = self.spot(&self.ladders[k]);
                (u.ladder, u.rung) = (k as u32 + 1, s.rim[1] - s.foot[1] + OVER * 0.9);
            }
            4 => {
                // Straight to the reins; it walks on if it was walking.
                (u.mount, u.rung) = (self.mount_near(u).unwrap_or(0), 0.0);
                let v = self.units.get((u.mount as usize).wrapping_sub(1)).map_or([0.0; 2], |b| b.vel);
                (self.player.pace, self.player.pace_key) = ((v[0].hypot(v[1]) > 0.5) as i8, 0);
                self.go_to(u, 11);
            }
            5 if u.rung.abs() == 3.0 => self.drop_off(u),
            5 => {
                // Down its side, without harm.
                let b = self.units[u.mount as usize - 1];
                let out = DEFS[BEAST as usize].wide + 1.0;
                let at = [1.0, -1.0].map(|k| [b.pos[0] + b.yaw.cos() * out * k, b.pos[2] - b.yaw.sin() * out * k]);
                let at = if self.terrain.is_blocked(at[0][0], at[0][1]) { at[1] } else { at[0] };
                u.pos = [at[0], self.terrain.height(at[0], at[1]), at[1]];
                (u.mount, u.prev) = (0, u.pos);
            }
            6 => u.ladder = 0,
            7 => self.player.engine = self.engine_near(u).map_or(0, |k| k as u32 + 1),
            8 => self.player.engine = 0,
            12 => (u.mount, u.rung) = (self.tower_near(u, perch::FOOT).map_or(0, |k| perch::PERCH + k as u32), DT),
            13 => u.rung = DT - 1.0,
            _ => return false,
        }
        true
    }

    // --- riders ----------------------------------------------------------------------------------------------------
    /// The beast the player steers.
    pub(super) fn driven(&self) -> Option<usize> {
        let u = self.units.get(self.player.id as usize)?;
        u.beast().filter(|_| u.alive && (self.player.reins || self.player.command == u.mount))
    }

    /// The player comes back as a bowman on a beast of his own, with the reins in his hands. It costs as much as `BEAST_PRICE` men; without them he takes a beast that still lives.
    pub(super) fn enter_beast(&mut self, point: usize) -> bool {
        let rich = self.game.as_ref().is_none_or(|m| m.pool[0] >= BEAST_PRICE);
        let old = (0..self.units.len()).find(|i| self.units[*i].alive && self.units[*i].team == 0 && self.units[*i].kind == BEAST);
        if !rich && old.is_none() || !self.enter(2, point) {
            return false;
        }
        let at = self.units[self.player.id as usize];
        let beast = match old.filter(|_| !rich) {
            Some(b) => b,
            None => {
                if let Some(m) = &mut self.game {
                    m.pool[0] -= BEAST_PRICE - 1;
                }
                let b = self.spawn(0, BEAST, at.pos[0], at.pos[2], 0.1) as usize;
                (self.units[b].yaw, self.units[b].prev_yaw) = (at.yaw, at.yaw);
                b
            }
        };
        if self.decks[0][1] > 0.0 {
            let b = self.units[beast];
            let u = &mut self.units[self.player.id as usize];
            (u.mount, u.rung) = (beast as u32 + 1, 0.0);
            u.seat = [0.0, self.decks[0][3] + self.decks[0][2] * 0.8];
            u.pos = [b.pos[0], b.pos[1] + self.decks[0][1], b.pos[2]];
            u.prev = u.pos;
            (self.player.reins, self.player.command) = (true, beast as u32 + 1);
        }
        true
    }

    /// Carries a man on the back of his beast; `walk` moves him over its deck. False once he is off.
    pub(super) fn carry(&self, u: &mut Unit, walk: [f32; 2]) -> bool {
        if let Some(k) = u.perch() {
            return self.carry_up(u, k, walk);
        }
        let k = u.mount as usize - 1;
        let Some(b) = self.units.get(k).filter(|b| b.alive && b.kind == BEAST && self.decks[b.team as usize][1] > 0.0) else {
            u.mount = 0;
            u.fly = 1.0;
            return false;
        };
        let (sin, cos) = b.yaw.sin_cos();
        let (deck, t) = (self.decks[b.team as usize], self.towers[b.team as usize]);
        let (ax, az) = (walk[0] * cos - walk[1] * sin, walk[0] * sin + walk[1] * cos);
        let mut high = deck[1];
        let basket = self.baskets[b.team as usize];
        if u.rung.abs() >= 2.0 {
            // A basket low on one side: 2..3 the way down into it, 3 in it, 4..5 the way up; the sign is the side.
            let (side, mut a) = (u.rung.signum(), u.rung.abs());
            if a != 3.0 {
                a += DT / CLIMB_TOWER;
                if u.rung.abs() < 3.0 { a = a.min(3.0); }
            }
            let (edge, at) = ([side * (deck[0] - 0.2), deck[3] + deck[2]], [side * basket[0], basket[1]]);
            if a >= 5.0 {
                (u.rung, u.seat, high) = (0.0, edge, deck[1]);
            } else {
                u.rung = side * a;
                if a == 3.0 {
                    let room = (basket[3] - 0.35).max(0.0);
                    u.seat = [(u.seat[0] + ax * DT).clamp(at[0] - room, at[0] + room), (u.seat[1] + az * DT).clamp(at[1] - room, at[1] + room)];
                    high = basket[2];
                } else {
                    let k = if a < 3.0 { a - 2.0 } else { 5.0 - a };
                    u.seat = [edge[0] + (at[0] - edge[0]) * k, edge[1] + (at[1] - edge[1]) * k];
                    high += (basket[2] - deck[1]) * k;
                }
            }
        } else if u.rung == 0.0 {
            u.seat[0] = (u.seat[0] + ax * DT).clamp(-deck[0], deck[0]);
            u.seat[1] = (u.seat[1] + az * DT).clamp(deck[3] - deck[2], deck[3] + deck[2]);
        } else if u.rung == 1.0 {
            let room = (t[5] - 0.35).max(0.0);
            u.seat = [(u.seat[0] + ax * DT).clamp(t[2] - room, t[2] + room), (u.seat[1] + az * DT).clamp(t[3] - room, t[3] + room)];
            high = t[4];
        } else {
            // On the ladder: up while the number is above nought, down while it is below.
            let next = u.rung + DT / CLIMB_TOWER;
            u.rung = if u.rung > 0.0 { next.min(1.0) } else { next.min(0.0) };
            let (k, top) = (u.rung.abs(), t[3] + t[5]);
            u.seat = [t[0] + (t[2] - t[0]) * k, t[1] + (top - t[1]) * k];
            high += (t[4] - deck[1]) * k;
            if u.rung == 1.0 {
                (u.seat, high) = ([t[2], t[3]], t[4]);
            }
        }
        u.pos = [b.pos[0] + u.seat[0] * cos + u.seat[1] * sin, b.pos[1] + high, b.pos[2] - u.seat[0] * sin + u.seat[1] * cos];
        (u.vel, u.shove, u.fly) = (b.vel, [0.0; 2], 0.0);
        true
    }

    /// On a beast's back: 1 at the foot of the ladder to the lookout, 3 at its head, 5 on the deck, 0 where one cannot step off.
    fn at_tower(&self, u: &Unit) -> u8 {
        let t = self.towers[self.units[u.mount as usize - 1].team as usize];
        let near = |x: f32, z: f32, r: f32| (u.seat[0] - x).hypot(u.seat[1] - z) < r;
        if u.rung.abs() == 3.0 {
            5
        } else if u.rung == 0.0 {
            if t[4] > 0.0 && near(t[0], t[1], 1.7) { 1 } else { 5 }
        } else if u.rung == 1.0 && near(t[2], t[3] + t[5] - 0.35, 0.8) {
            3
        } else {
            0
        }
    }

    /// Takes the ladder of the lookout, if he stands at it: `up` at its foot, `down` at its head.
    /// Also the baskets: `up` at a side edge of the deck goes down into one and climbs back out of it, `down` alone leaves it for the ground.
    pub(super) fn tower_key(&self, u: &mut Unit, up: bool, down: bool) {
        if u.beast().is_none() {
            return;
        }
        let team = self.units[u.mount as usize - 1].team as usize;
        if u.rung.abs() == 3.0 {
            if up {
                u.rung = u.rung.signum() * (4.0 + DT);
            } else if down {
                self.drop_off(u);
            }
            return;
        }
        if up && u.rung == 0.0 && self.baskets[team][2] > 0.0 && u.seat[0].abs() > self.decks[team][0] - EDGE && matches!(self.at_tower(u), 1 | 5) {
            u.rung = u.seat[0].signum() * (2.0 + DT);
            return;
        }
        match self.at_tower(u) {
            1 if up => u.rung = DT,
            3 if down => u.rung = DT - 1.0,
            _ => {}
        }
    }

    /// From a basket down to the ground under it.
    fn drop_off(&self, u: &mut Unit) {
        u.pos[1] = self.terrain.height(u.pos[0], u.pos[2]);
        (u.mount, u.rung, u.prev) = (0, 0.0, u.pos);
    }

    /// The beast of his side that a man can step onto.
    pub(super) fn mount_near(&self, u: &Unit) -> Option<u32> {
        self.beasts.iter().copied().filter(|b| self.units[*b as usize].team == u.team && self.decks[u.team as usize][1] > 0.0).map(|b| (gap(&self.units[b as usize], &DEFS[BEAST as usize], u.pos[0], u.pos[2]), b)).filter(|q| q.0 < MOUNT).min_by(|a, b| a.0.total_cmp(&b.0)).map(|q| q.1 + 1)
    }

    /// A basket that a man on the ground can step into: the beast from 1, and the side.
    pub(super) fn basket_near(&self, u: &Unit) -> Option<(u32, f32)> {
        let basket = self.baskets[u.team as usize];
        if basket[2] <= 0.0 {
            return None;
        }
        self.beasts.iter().copied().filter(|b| self.units[*b as usize].team == u.team).find_map(|b| {
            let o = &self.units[b as usize];
            let (s, c) = o.yaw.sin_cos();
            [1.0f32, -1.0].into_iter().find(|side| {
                let (x, z) = (o.pos[0] + basket[0] * side * c + basket[1] * s, o.pos[2] - basket[0] * side * s + basket[1] * c);
                (u.pos[0] - x).hypot(u.pos[2] - z) < 4.5 && (u.pos[1] - o.pos[1]).abs() < 3.0
            }).map(|side| (b + 1, side))
        })
    }

    /// One of the bowmen riding keeps watch from the lookout, and leaves it to the player.
    fn man_tower(&mut self, b: u32) {
        if self.towers[self.units[b as usize].team as usize][4] <= 0.0 {
            return;
        }
        let player = self.player.id as usize;
        let aboard: Vec<usize> = (0..self.units.len()).filter(|i| self.units[*i].alive && self.units[*i].mount == b + 1).collect();
        let taken = aboard.iter().any(|i| *i == player && (0.01..=1.0).contains(&self.units[*i].rung.abs()));
        let watch = aboard.iter().copied().find(|i| *i != player && self.units[*i].rung > 0.0 && self.units[*i].rung <= 1.0);
        if let Some(i) = watch.filter(|_| taken) {
            self.units[i].rung = DT - 1.0;
        } else if !taken && aboard.iter().all(|i| *i == player || self.units[*i].rung == 0.0 || self.units[*i].rung.abs() >= 2.0) {
            if let Some(i) = aboard.iter().copied().find(|i| *i != player && matches!(self.units[*i].kind, 2 | 3)) {
                self.units[i].rung = DT;
            }
        }
    }

    /// A bowman riding stands in each basket, and climbs out of the one the player takes.
    pub(super) fn man_baskets(&mut self, b: u32) {
        if self.baskets[self.units[b as usize].team as usize][2] <= 0.0 {
            return;
        }
        let player = self.player.id as usize;
        for side in [1.0, -1.0] {
            let there = |u: &Unit| u.alive && u.mount == b + 1 && u.rung.abs() >= 2.0 && u.rung.signum() == side;
            if self.units.get(player).is_some_and(there) {
                for (i, u) in self.units.iter_mut().enumerate() {
                    if i != player && there(u) && u.rung.abs() == 3.0 {
                        u.rung = side * (4.0 + DT);
                    }
                }
            } else if !self.units.iter().any(there) {
                if let Some((_, u)) = self.units.iter_mut().enumerate().find(|(i, u)| *i != player && u.alive && u.mount == b + 1 && u.rung == 0.0 && matches!(u.kind, 2 | 3)) {
                    u.rung = side * (2.0 + DT);
                }
            }
        }
    }

    /// Bowmen on the ground close to a beast with free places climb up.
    pub(super) fn man_beasts(&mut self) {
        for b in self.beasts.clone() {
            if self.decks[self.units[b as usize].team as usize][1] <= 0.0 {
                continue;
            }
            let (o, mut on) = (self.units[b as usize], self.units.iter().filter(|u| u.alive && u.mount == b + 1).count());
            for i in 0..self.units.len() {
                let u = &self.units[i];
                if on >= 4 {
                    break;
                }
                if u.alive && u.team == o.team && u.mount == 0 && u.post == NONE && u.deck == NONE && matches!(u.kind, 2 | 3) && u.target == NONE && dist2(&u.pos, &o.pos) < 30.0 * 30.0 && i as u32 != self.player.id {
                    let deck = self.decks[o.team as usize];
                    let u = &mut self.units[i];
                    (u.mount, u.rung) = (b + 1, 0.0);
                    u.seat = [if on % 2 == 0 { -0.7 } else { 0.7 } * deck[0], deck[3] + if on < 2 { 0.6 } else { -0.6 } * deck[2]];
                    on += 1;
                }
            }
            self.man_tower(b);
            self.man_baskets(b);
        }
    }
}

/// Metres from the middle of a deck's side edge where E and jump go down into a basket, and from a body where one can step on.
const EDGE: f32 = 1.5;
const MOUNT: f32 = 8.0;
/// Seconds up or down the ladder of a beast's lookout.
const CLIMB_TOWER: f32 = 0.9;

/// Plain stretches of the outer wall. Towers, stairs and gatehouses stand firm.
pub fn soft(id: &str) -> bool {
    matches!(id, "B01" | "B02")
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::land::world::Map;

    fn castle(race: u32) -> Sim {
        let m = Map::of("L03", 7, [0, race]);
        let mut s = Sim::new(m.terrain, m.bases);
        s.hold(&m.owners);
        s.mode = 5;
        s.start(&m.flags, [60, 0], &[1.0], [0, 60], 500.0);
        s
    }

    #[test]
    fn besiegers_wait_around_the_castle_and_garrison_inside() {
        for (id, race, seed) in [("L03", 0, 7), ("L03", 1, 3), ("L03", 2, 11), ("L03D", 0, 5)] {
            let m = Map::of(id, seed, [race; 2]);
            let mut s = Sim::new(m.terrain, m.bases);
            s.set_sides([race; 2], 1.0);
            s.hold(&m.owners);
            s.mode = if id == "L03" { 5 } else { 4 };
            s.start(&m.flags, [120, 120], &[1.0], [60, 60], 500.0);
            let own = m.owners[0] as usize;
            let c = s.terrain.works.castles[0].clone();
            let (team, camps) = s.camps.clone().expect("a siege");
            assert!(camps.len() >= 4, "{id} {race}: {} places", camps.len());
            assert_eq!(team as usize, 1 - own);
            let reach = crate::sim::race(race)[3].range;
            let off = |x: f32, z: f32| c.posts.iter().map(|p| (p.at.0 - x).hypot(p.at.1 - z)).fold(f32::MAX, f32::min);
            for u in s.units.iter().filter(|u| u.alive && u.team == team) {
                assert!(off(u.pos[0], u.pos[2]) > reach, "{id} {race}: {:?} within bow shot", u.pos);
                assert!((u.pos[0] - c.centre.0).hypot(u.pos[2] - c.centre.1) < c.half + reach + 110.0, "{id} {race}: {:?} far", u.pos);
            }
            for _ in 0..12 {
                let p = s.safe_home(team).unwrap();
                assert!(camps.contains(&p));
            }
            let homes = s.homes(own as u8);
            assert!(homes.len() >= 4 && homes.iter().all(|p| (p.0 - c.centre.0).abs().max((p.1 - c.centre.1).abs()) < c.half + 20.0), "{id} {race}: {homes:?}");
        }
    }

    #[test]
    fn walls_break_and_let_men_through() {
        for race in [1, 2] {
            let mut s = castle(race);
            let flag = s.game.as_ref().unwrap().flags.iter().position(|f| s.terrain.works.castles[0].flag == f.pos).unwrap();
            assert!(!s.spots.is_empty(), "race {race}: nowhere to put a ladder");
            // The stretch furthest from the gates that has open ground on both sides.
            let c = s.terrain.works.castles[0].clone();
            let gates: Vec<_> = s.terrain.works.gates.iter().map(|g| g.pos).collect();
            let far = |p: &[f32; 3]| gates.iter().map(|g| dist2(g, p)).fold(f32::MAX, f32::min);
            let pieces = s.terrain.works.pieces.clone();
            let mut all: Vec<usize> = (0..pieces.len()).filter(|k| soft(pieces[*k].id)).collect();
            all.sort_by(|a, b| far(&pieces[*b].pos).total_cmp(&far(&pieces[*a].pos)));
            let mut open = 0;
            for k in all.iter().step_by(4).take(10).copied() {
                let p = pieces[k].pos;
                let l = (p[0] - c.centre.0).hypot(p[2] - c.centre.1);
                let at = |d: f32| (p[0] + (p[0] - c.centre.0) / l * d, p[2] + (p[2] - c.centre.1) / l * d);
                s.hurt_wall(k, 1e6);
                let falling = std::mem::take(&mut s.falling);
                let b = s.breach_work(falling)();
                s.take_breach(b);
                let (o, i) = (at(11.0), at(-11.0));
                let shut = &s.shut[0];
                let through = (-22..=22).all(|d| { let q = at(d as f32 * 0.5); let h = s.terrain.height(q.0, q.1); s.terrain.passable(q.0, q.1, h, false, shut) });
                let _ = (o, i);
                open += through as u32;
            }
            println!("race {race}: {open} of 10 broken stretches are open in a straight line, {} places for ladders", s.spots.len());
            assert!(open >= 3);
            for _ in 0..200 { s.step(); }
            assert!(s.game.as_ref().unwrap().flags.len() > flag);
        }
    }

    #[test]
    fn men_climb_ladders_and_fall_with_them() {
        let mut s = castle(2);
        let spot = s.spots[0];
        let i = 0;
        s.units[i].pos = spot.foot;
        assert!(s.place_ladder(0, &spot.foot, 3.0));
        (s.ladders[0].up, s.units[i].ladder) = (1.0, 1);
        let mut n = 0;
        while s.units[i].ladder != 0 {
            let mut u = s.units[i];
            s.step_rung(&mut u, 1.0);
            s.units[i] = u;
            n += 1;
            assert!(n < 900);
        }
        assert!((s.units[i].pos[1] - spot.top[1]).abs() < 0.2 && s.units[i].deck == spot.deck, "stands on the wall");
        let y = s.terrain.floor(s.units[i].pos[0], s.units[i].pos[2], s.units[i].pos[1] + 0.3);
        assert!((y - spot.top[1]).abs() < 0.3, "the wall carries him: {y} {}", spot.top[1]);
        (s.units[i].ladder, s.units[i].rung) = (1, 4.0);
        s.units[i].pos[1] = spot.foot[1] + 4.0;
        let hp = s.units[i].hp;
        s.drop_ladder(0);
        assert!(s.units[i].hp < hp - 20.0 && s.units[i].ladder == 0);
    }

    #[test]
    fn the_player_steers_his_beast() {
        let mut s = Sim::new(Terrain::generate(512.0, 7), [(230.0, 256.0), (400.0, 256.0)]);
        s.decks = [[2.0, 10.5, 2.0, -1.0]; 2];
        assert!(s.enter(BEAST, 0) && s.player.reins);
        let b = s.driven().unwrap();
        s.units[b].yaw = 0.0;
        let from = s.units[b].pos;
        for _ in 0..240 {
            (s.player.input.walk, s.player.input.yaw) = ([0.0, 1.0], 0.0);
            s.step();
        }
        let to = s.units[b].pos;
        assert!(to[2] - from[2] > 8.0 && (to[0] - from[0]).abs() < 8.0, "{from:?} {to:?}");
        assert!((s.units[s.player.id as usize].pos[1] - to[1] - 10.5).abs() < 0.5);
        (s.player.pace, s.units[b].vel) = (0, [0.0; 2]);
        let foe = s.spawn(1, 0, to[0], to[2] + 7.0, 0.1) as usize;
        s.units[foe].stun = 9.0;
        s.player.input = Input { attack: 1.0, ..Default::default() };
        for _ in 0..60 { s.step(); }
        assert!(!s.units[foe].alive || s.units[foe].hp < 60.0);
        s.player.input.reins = true;
        s.step();
        assert!(!s.player.reins && s.units[s.player.id as usize].mount != 0, "he stays on its back");
    }

    #[test]
    fn fire_brings_down_walls_and_houses() {
        for race in 0..3 {
            let mut s = castle(race);
            let pieces = s.terrain.works.pieces.clone();
            for house in [false, true] {
                let k = (0..pieces.len()).find(|k| (if house { ["B11", "B12"] } else { ["B01", "B02"] }).contains(&pieces[*k].id)).unwrap();
                let p = pieces[k].pos;
                let mut n = 0;
                while s.walls[k] > 0.0 {
                    s.burst([p[0], p[1] + 2.0, p[2]], BLAST, hero_arms(DEFS[HERO as usize], 3).damage, 0, NONE, Some([BURN, BURN_HARM]));
                    n += 1;
                }
                let gone = std::mem::take(&mut s.falling);
                assert!(gone.contains(&k));
                let b = s.breach_work(gone)();
                s.take_breach(b);
                println!("race {race}, house {house}: {n} fireballs of the hero; ground open: {}", !s.terrain.is_blocked(p[0], p[2]));
                assert!(n <= if house { 7 } else { 28 } && (!house || !s.terrain.is_blocked(p[0], p[2])));
            }
        }
    }

    #[test]
    fn places_for_ladders() {
        for race in 0..3 {
            let s = castle(race);
            let c = &s.terrain.works.castles[0];
            for g in &s.terrain.works.gates {
                let near: Vec<_> = s.spots.iter().filter(|q| dist2(&q.foot, &g.pos) < 2500.0).collect();
                let open = near.iter().filter(|q| {
                    // Seen from forty metres before the gate.
                    let l = (g.pos[0] - c.centre.0).hypot(g.pos[2] - c.centre.1);
                    let from = [g.pos[0] + (g.pos[0] - c.centre.0) / l * 40.0, g.pos[2] + (g.pos[2] - c.centre.1) / l * 40.0];
                    (0..=20).all(|k| { let f = k as f32 / 20.0; !s.terrain.is_blocked(from[0] + (q.foot[0] - from[0]) * f, from[1] + (q.foot[2] - from[1]) * f) })
                }).count();
                println!("race {race} gate {:?}: {} places near, {open} in sight, heights {:?}", g.pos, near.len(), near.iter().take(4).map(|q| (q.foot[1] as i32, q.top[1] as i32)).collect::<Vec<_>>());
            }
        }
    }

    #[test]
    fn sieges_use_ladders() {
        for race in 0..3 {
            let m = Map::of("L03", 7, [0, race]);
            let mut s = Sim::new(m.terrain, m.bases);
            s.decks = [[1.1, 9.8, 1.8, 0.0]; 2];
            s.hold(&m.owners);
            s.mode = 5;
            s.start(&m.flags, [150, 150], &[0.28, 0.18, 0.16, 0.08, 0.10, 0.05, 0.03, 0.07, 0.025, 0.02, 0.005], [750, 470], 500.0);
            let (mut most, mut up, mut on, mut gate) = (0, 0, std::collections::HashSet::new(), None);
            while s.game.as_ref().unwrap().winner < 0 && s.tick < 30 * 900 {
                s.step();
                most = most.max(s.ladders.len());
                for (i, u) in s.units.iter().enumerate().filter(|(_, u)| u.alive && u.ladder > 0) { on.insert((i, u.ladder)); }
                up += (s.units.iter().any(|u| u.alive && u.mount > 0)) as u32;
                if gate.is_none() && s.gates.iter().any(|g| g.hp <= 0.0) { gate = Some(s.tick / 30); }
            }
            let g = s.game.as_ref().unwrap();
            println!("race {race}: winner {} after {} s, gate {gate:?}, {most} ladders of {} places, {} climbs, riders {} s, walls broken {}, kills {:?}", g.winner, s.tick / 30, s.spots.len(), on.len(), up / 30, s.walls.iter().filter(|w| **w <= 0.0).count(), s.kills);
        }
    }

    #[test]
    fn rider_climbs_the_lookout_and_comes_down() {
        let mut s = Sim::new(Terrain::generate(512.0, 7), [(130.0, 256.0), (400.0, 256.0)]);
        (s.decks, s.towers) = ([[4.6, 22.5, 4.5, -2.5]; 2], [[0.0, -6.6, 0.0, -8.8, 31.0, 1.4]; 2]);
        let b = s.spawn(0, BEAST, 200.0, 256.0, 0.1) as usize;
        let i = s.spawn(0, 2, 200.0, 256.0, 0.1) as usize;
        let mut u = s.units[i];
        (u.mount, u.seat) = (b as u32 + 1, [0.0, -6.0]);
        s.tower_key(&mut u, true, false);
        for _ in 0..40 {
            assert!(s.carry(&mut u, [0.0; 2]));
        }
        assert!(u.rung == 1.0 && (u.pos[1] - s.units[b].pos[1] - 31.0).abs() < 0.01, "on top: {} {}", u.rung, u.pos[1]);
        // The beast walks on, he stays on his platform.
        s.units[b].pos[0] += 5.0;
        for _ in 0..90 {
            s.carry(&mut u, [0.0, -3.0]);
        }
        let o = s.units[b].pos;
        assert!(u.rung == 1.0 && ((u.pos[0] - o[0]).hypot(u.pos[2] - o[2]) - 8.8).abs() < 2.0 && (u.seat[1] + 8.8).abs() < 1.1, "{:?} {}", u.seat, u.rung);
        for _ in 0..60 {
            s.carry(&mut u, [0.0, 3.0]);
        }
        u.seat = [0.0, -7.75];
        s.tower_key(&mut u, false, true);
        for _ in 0..40 {
            s.carry(&mut u, [0.0; 2]);
        }
        assert!(u.rung == 0.0 && (u.pos[1] - s.units[b].pos[1] - 22.5).abs() < 0.01, "down: {} {}", u.rung, u.pos[1]);
    }

    #[test]
    fn rider_takes_a_basket_and_only_long_reach_gets_at_him() {
        let mut s = Sim::new(Terrain::generate(512.0, 7), [(130.0, 256.0), (400.0, 256.0)]);
        (s.decks, s.baskets) = ([[4.6, 20.0, 4.5, -8.7]; 2], [[15.0, 3.6, 2.85, 1.35]; 2]);
        let b = s.spawn(0, BEAST, 200.0, 256.0, 0.1) as usize;
        let i = s.spawn(0, 2, 200.0, 256.0, 0.1) as usize;
        let mut u = s.units[i];
        (u.mount, u.seat) = (b as u32 + 1, [4.4, -7.0]);
        s.tower_key(&mut u, true, true);
        for _ in 0..40 {
            assert!(s.carry(&mut u, [0.0; 2]));
        }
        assert!(u.rung == 3.0 && (u.seat[0] - 15.0).abs() < 1.1 && (u.pos[1] - s.units[b].pos[1] - 2.85).abs() < 0.01, "in it: {} {:?}", u.rung, u.seat);
        let mut foe = s.units[i];
        (foe.mount, foe.pos, foe.kind) = (0, [u.pos[0], s.units[b].pos[1], u.pos[2]], 0);
        assert!(!crate::sim::level(&foe, &u));
        foe.kind = 1;
        assert!(crate::sim::level(&foe, &u));
        s.tower_key(&mut u, true, true);
        for _ in 0..40 {
            s.carry(&mut u, [0.0; 2]);
        }
        assert!(u.rung == 0.0 && (u.seat[0] - 4.4).abs() < 0.01, "up again: {} {:?}", u.rung, u.seat);
    }
}
