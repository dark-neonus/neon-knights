//! What soldiers can see and hit: weather, darkness, walls, floors, and what is behind their backs.
use super::*;

/// Metres at which an enemy can be made out in clear air.
const CLEAR_AIR: f32 = 150.0;
/// An arrow that has just left the string does not catch on the battlement before the bowman, metres.
const LEAVE: f32 = 2.2;
/// What is behind him a man notices only from this share of the distance.
const BEHIND: f32 = 0.35;
/// Below this share of clear sight it is dark or thick, and men are made out only from close by.
const DIM: f32 = 0.62;
/// Seconds of rain until the ground is all mud.
const SOAK: f32 = 180.0;
/// Share of his speed that a rider, a great beast and a man on foot lose in it.
const MIRE: [f32; 3] = [0.25, 0.2, 0.1];

impl Sim {
    /// Share of clear sight that weather and hour leave, for both sides.
    pub fn set_sight(&mut self, share: f32) {
        self.sight = share.clamp(0.1, 1.0);
    }
    /// Rain turns the ground to mud, little by little from the start of the battle.
    pub fn set_rain(&mut self, rain: bool) {
        self.rain = rain;
    }

    /// From 0 to 1.
    pub fn mud(&self) -> f32 {
        if self.rain { (self.tick as f32 * DT / SOAK).min(1.0) } else { 0.0 }
    }

    /// Share of his speed that the ground leaves to a unit. Wall walks, bridges and paved streets stay firm.
    pub(super) fn mire(&self, u: &Unit, mounted: bool) -> f32 {
        let mud = self.mud();
        if mud <= 0.0 || u.deck != NONE || self.paved(u.pos[0], u.pos[2]) {
            return 1.0;
        }
        let lose = if mounted || u.kind == RIDER || u.look == ON_HORSE { MIRE[0] } else if u.kind == BEAST { MIRE[1] } else { MIRE[2] };
        1.0 - mud * lose
    }

    fn paved(&self, x: f32, z: f32) -> bool {
        let w = &self.terrain.works;
        w.castles.iter().any(|c| (c.centre.0 - x).abs().max((c.centre.1 - z).abs()) < c.half + 40.0) && w.streets.iter().any(|s| {
            let (dx, dz) = (s.b.0 - s.a.0, s.b.1 - s.a.1);
            let k = (((x - s.a.0) * dx + (z - s.a.1) * dz) / (dx * dx + dz * dz).max(1e-6)).clamp(0.0, 1.0);
            (x - s.a.0 - dx * k).hypot(z - s.a.1 - dz * k) < s.w
        })
    }

    /// Metres at which a man who stands still is made out in the dark; endless in good light.
    pub(super) fn murk(&self) -> f32 {
        if self.sight >= DIM { f32::INFINITY } else { 10.0 + 50.0 * self.sight }
    }

    /// The same for this man: he who runs, fights, shoots or burns gives himself away, and a giant is large.
    pub(super) fn shows(&self, t: &Unit) -> f32 {
        let loud = if t.burn > 0.0 { 3.0f32 } else if t.strike >= 0.0 || t.cooldown > 0.0 { 1.5 } else if t.vel[0].hypot(t.vel[1]) > 2.5 { 1.4 } else { 1.0 };
        self.murk() * loud * (DEFS[t.kind as usize % KINDS].tall / 2.0).max(1.0)
    }

    /// How much wider shots go at what is hard to make out.
    pub(super) fn blur(&self) -> f32 {
        1.0 + (DIM - self.sight).max(0.0) * 2.5
    }

    /// Farthest target of a shot in this weather.
    pub(super) fn aim_range(&self, reach: f32) -> f32 {
        if self.sight >= 1.0 { reach } else { reach.min(CLEAR_AIR * self.sight) }
    }

    /// How far a man notices enemies: he hears them too.
    pub(super) fn notice(&self, far: f32) -> f32 {
        far * (0.4 + 0.6 * self.sight)
    }

    /// How far the enemy's hero sees over land. It goes with his strength, but he never sees the whole land.
    pub(super) fn eyesight(&self) -> f32 {
        self.notice(eyes::VIEW * self.might.clamp(0.5, 2.0))
    }

    /// Would he overlook somebody at this place, squared distance `d`, because it is behind him?
    pub(super) fn overlooks(&self, u: &Unit, x: f32, z: f32, d: f32, range: f32) -> bool {
        let (dx, dz) = (x - u.pos[0], z - u.pos[2]);
        d > (range * BEHIND).powi(2) && d > 16.0 && dx * u.yaw.sin() + dz * u.yaw.cos() < -0.25 * d.sqrt()
    }

    /// Height of the place on a body that a shot is meant for. Behind a battlement only the head can be hit.
    pub(super) fn aim_height(t: &Unit) -> f32 {
        t.pos[1] + if t.deck == NONE { 0.6 } else { 0.8 } * DEFS[t.kind as usize % KINDS].tall
    }

    /// `clear`, and for shots nothing built in between: walls, floors, roofs, closed gates.
    pub(super) fn sees(&self, terrain: &Terrain, u: &Unit, t: &Unit, def: &UnitDef, kind: u8) -> bool {
        if dist2(&u.pos, &t.pos) > self.shows(t).powi(2) {
            return false;
        }
        let real = def.ranged && !self.solid.is_empty();
        if !clear(terrain, &u.pos, &t.pos, def, kind, &self.shut[u.team as usize], real) {
            return false;
        }
        let built = |p: &[f32; 3]| terrain.works.castles.iter().any(|c| (c.centre.0 - p[0]).abs().max((c.centre.1 - p[2]).abs()) < c.half + 20.0);
        if !real || !built(&u.pos) && !built(&t.pos) {
            return true;
        }
        self.opening(u, t, def, kind).is_some()
    }

    /// Where an arrow leaves the bow. Who shoots down from a wall leans out over the battlement.
    pub(super) fn bow(&self, u: &Unit, t: &Unit, def: &UnitDef) -> [f32; 3] {
        let (dx, dz) = (t.pos[0] - u.pos[0], t.pos[2] - u.pos[2]);
        let lean = if u.deck != NONE && t.pos[1] < u.pos[1] - 2.0 { 1.3 / dx.hypot(dz).max(1.3) } else { 0.0 };
        [u.pos[0] + dx * lean, u.pos[1] + 0.83 * def.tall, u.pos[2] + dz * lean]
    }

    /// Height on the body with an open way for the shot. A great beast may be hit wherever it shows.
    pub(super) fn opening(&self, u: &Unit, t: &Unit, def: &UnitDef, kind: u8) -> Option<f32> {
        let beast = [0.9, 0.3].map(|k| t.pos[1] + k * DEFS[t.kind as usize % KINDS].tall);
        std::iter::once(Self::aim_height(t)).chain(beast.into_iter().filter(|_| t.kind == BEAST)).find(|h| self.open_line(self.bow(u, t, def), [t.pos[0], *h, t.pos[2]], kind))
    }

    fn open_line(&self, from: [f32; 3], to: [f32; 3], kind: u8) -> bool {
        let (dx, dy, dz) = (to[0] - from[0], to[1] - from[1], to[2] - from[2]);
        let dist = dx.hypot(dz).max(0.5);
        let time = dist / missile(kind);
        let bow = 0.5 * GRAVITY * if kind == FIRE_MAGE { FLOAT } else { 1.0 } * time * time;
        let at = |s: f32| [from[0] + dx * s, from[1] + dy * s + bow * s * (1.0 - s), from[2] + dz * s];
        let (start, end) = (if steep(dy, dist) { 0.0 } else { (LEAVE / dist).min(1.0) }, 1.0 - (0.6 / dist).min(1.0));
        let n = (((end - start) * dist / 4.0).ceil().max(1.0)) as u32;
        end <= start || (0..n).all(|i| {
            let k = |i: u32| start + (end - start) * i as f32 / n as f32;
            !self.stopped(at(k(i)), at(k(i + 1)))
        })
    }

    /// Does a building or a closed gate lie between two places close together?
    fn stopped(&self, a: [f32; 3], b: [f32; 3]) -> bool {
        self.solid.crossing(a, b).is_some() || [0.33, 0.67, 1.0].iter().any(|s| self.gated(&[0, 1, 2].map(|k| a[k] + (b[k] - a[k]) * s)))
    }

    /// Is this place within a closed gate? Gates are not among the solid shapes, because they open.
    pub(super) fn gated(&self, p: &[f32; 3]) -> bool {
        let k = self.terrain.gate_at(p[0], p[2]) as usize;
        self.gates.get(k).is_some_and(|g| g.hp > 0.0 && !g.open && (-0.5..5.0).contains(&(p[1] - self.terrain.works.gates[k].pos[1])))
    }

    /// Where an arrow or fireball meets a building on its next short piece of way, from 0 to 1.
    pub(super) fn barrier(&self, a: &Arrow, from: [f32; 3], to: [f32; 3]) -> Option<f32> {
        let flat = a.vel[0].hypot(a.vel[2]);
        if a.by != self.player.id && (6.0 - a.life) * flat < LEAVE && !steep(a.vel[1], flat) {
            return None;
        }
        self.solid.crossing(from, to).or_else(|| self.gated(&to).then_some(0.0))
    }
}

/// So far down that the floor under the bowman is in the way.
fn steep(down: f32, flat: f32) -> bool {
    down < -0.6 * flat
}

#[cfg(test)]
#[test]
fn floors_stop_eyes_and_arrows() {
    let m = crate::land::world::Map::load("L03", 7);
    let mut s = Sim::new(m.terrain, m.bases);
    s.hold(&m.owners);
    let c = s.terrain.works.castles[0].centre;
    let y = s.terrain.height(c.0, c.1) + 300.0;
    let mut plate = s.terrain.works.pieces.iter().find(|p| p.gate == NONE).unwrap().clone();
    (plate.pos, plate.yaw, plate.scale) = ([c.0, y, c.1], 0.0, [1.0; 3]);
    let q = [[-9.0, 0.0, -9.0], [9.0, 0.0, -9.0], [9.0, 0.0, 9.0], [-9.0, 0.0, 9.0f32]];
    let shapes = std::collections::HashMap::from([("floor".to_string(), vec![q[0], q[1], q[2], q[0], q[2], q[3]])]);
    let a = s.spawn(0, 2, c.0, c.1, 0.0) as usize;
    let b = s.spawn(1, 0, c.0, c.1, 0.0) as usize;
    // The bowman stands below the floor, his enemy on it; then the other way round.
    for (up, down) in [(b, a), (a, b)] {
        for floor in [false, true] {
            s.solid = Arc::new(crate::land::solid::Solid::build(s.terrain.size, &shapes, std::slice::from_ref(&plate), |_| if floor { "floor" } else { "none" }.to_string()));
            s.units[up].pos = [c.0, y + 0.1, c.1];
            s.units[down].pos = [c.0 + 5.0, y - 6.0, c.1];
            s.units.iter_mut().for_each(|u| u.prev = u.pos);
            let (u, t, def) = (s.units[a], s.units[b], s.defs[0][2]);
            let terrain = s.terrain.clone();
            assert_eq!(s.sees(&terrain, &u, &t, &def, 2), !floor, "seen, floor {floor}");
            s.units[b].hp = 1000.0;
            s.fine.rebuild(&s.units);
            s.shoot(&u, &t, &UnitDef { damage: 100.0, ..def }, a as u32);
            for _ in 0..20 {
                s.step_arrows(&terrain);
            }
            s.arrows.clear();
            assert_eq!(s.units[b].hp == 1000.0, floor, "hit, floor {floor}");
        }
    }
}
