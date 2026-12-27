//! What soldiers can see and hit: weather, darkness, walls, floors, and what is behind their backs.
use super::*;

/// Metres at which an enemy can be made out in clear air.
const CLEAR_AIR: f32 = 150.0;
/// An arrow that has just left the string does not catch on the battlement before the bowman, metres.
const LEAVE: f32 = 2.2;
/// What is behind him a man notices only from this share of the distance.
const BEHIND: f32 = 0.35;

impl Sim {
    /// Share of clear sight that weather and hour leave, for both sides.
    pub fn set_sight(&mut self, share: f32) {
        self.sight = share.clamp(0.1, 1.0);
    }

    /// Does our side know of an enemy there: one of our men is near, or a watchtower of ours?
    pub fn spied(&self, x: f32, z: f32) -> bool {
        self.coarse.near(0, x, z) <= 5.0 * COARSE * self.sight.max(0.5) || self.watched(0, x, z)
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
        let real = def.ranged && !self.solid.is_empty();
        if !clear(terrain, &u.pos, &t.pos, def, kind, &self.shut[u.team as usize], real) {
            return false;
        }
        let built = |p: &[f32; 3]| terrain.works.castles.iter().any(|c| (c.centre.0 - p[0]).abs().max((c.centre.1 - p[2]).abs()) < c.half + 20.0);
        if !real || !built(&u.pos) && !built(&t.pos) {
            return true;
        }
        let from = [u.pos[0], u.pos[1] + 0.83 * def.tall, u.pos[2]];
        let to = [t.pos[0], Self::aim_height(t), t.pos[2]];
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
