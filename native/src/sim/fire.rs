//! Burning arrows of the archers by night, and fire that creeps over grass and into trees.
use super::*;

/// Archers light their arrows when it is darker than this.
const NIGHT: f32 = 0.5;
/// Seconds that a squad keeps to one choice, and one squad in so many chooses fire.
const VOLLEY: f32 = 12.0;
const ONE_IN: u32 = 6;
/// The next shot after a burning one takes this much longer.
pub(super) const RELOAD: f32 = 1.8;
/// Seconds a man hit by a burning arrow burns, and harm each second.
const ARROW_BURN: [f32; 2] = [3.0, 6.0];
/// Most burning patches and burning trees; the oldest go out first.
const PATCHES: usize = 60;
const TREES: usize = 8;
/// Seconds a patch of grass burns, and a burning arrow in the ground.
const GRASS_LIFE: f32 = 9.0;
const STUCK_LIFE: f32 = 5.0;
/// Not every burning arrow finds dry grass.
const GRASS_FROM_ARROW: f32 = 0.35;
const TREE_LIFE: f32 = 22.0;
/// Each second a young patch lights a neighbour with this chance, this far; so many steps from where it began.
const SPREAD: f32 = 0.22;
const STEP: f32 = 1.6;
const STEPS: u8 = 3;
/// In marsh the fire creeps this much slower.
const MARSH: f32 = 0.3;
/// Chance that a patch beside a tree sets its crown alight, in each second.
const CATCH: f32 = 0.05;
/// Harm each second of standing in burning grass (it never kills), and chance each second to catch fire.
const GRASS_HARM: f32 = 3.0;
const GRASS_CATCH: f32 = 0.05;
/// How far their light reaches for the rules.
const PATCH_LIGHT: f32 = 22.0;
const TREE_LIGHT: f32 = 36.0;

/// One thing that burns on the field.
#[derive(Clone, Copy, Default, Serialize, Deserialize)]
#[serde(default)]
pub struct Flame {
    pub pos: [f32; 3],
    pub age: f32,
    pub life: f32,
    /// 0 grass, 1 a burning arrow in the ground, 2 the crown of a tree (`pos` is its middle).
    pub kind: u8,
    /// Steps of creeping it may still take.
    steps: u8,
}

#[derive(Clone, Default, Serialize, Deserialize)]
#[serde(default)]
pub struct Blaze {
    pub flames: Vec<Flame>,
    /// Crowns that have burnt or burn: they never catch again.
    burnt: Vec<[f32; 2]>,
    /// Snow lies or falls: nothing catches. Told by the game at every start.
    #[serde(skip)]
    pub damp: bool,
}

impl Sim {
    /// Snow on the ground; rain is told by `set_rain`.
    pub fn set_damp(&mut self, damp: bool) {
        self.blaze.damp = damp;
    }

    fn wet(&self) -> bool {
        self.rain || self.blaze.damp
    }

    /// Can grass burn here? Not in the rain, on water, paving, floors, rock or a steep slope.
    fn grass_at(&self, x: f32, z: f32) -> bool {
        let t = &self.terrain;
        if self.wet() || x < 2.0 || z < 2.0 || x > t.size - 2.0 || z > t.size - 2.0 {
            return false;
        }
        let y = t.height(x, z);
        let steep = (t.height(x + 1.0, z) - y).abs().max((t.height(x, z + 1.0) - y).abs()) > 0.7;
        y > crate::land::world::WATER + 0.15 && !steep && !t.walled(x, z) && !t.built.get(t.cell(x, z)).copied().unwrap_or(false)
    }

    fn add_flame(&mut self, f: Flame) {
        let tree = f.kind == 2;
        let most = if tree { TREES } else { PATCHES };
        if self.blaze.flames.iter().filter(|o| (o.kind == 2) == tree).count() >= most {
            if let Some(k) = self.blaze.flames.iter().position(|o| (o.kind == 2) == tree) {
                self.blaze.flames.remove(k);
            }
        }
        self.blaze.flames.push(f);
    }

    /// Fire comes down here: the grass catches, `patches` of it.
    pub(super) fn ignite(&mut self, at: [f32; 3], patches: u32) {
        for i in 0..patches {
            let (a, r) = (self.rand() * std::f32::consts::TAU, if i == 0 { 0.0 } else { 0.8 + self.rand() });
            let (x, z) = (at[0] + a.sin() * r, at[2] + a.cos() * r);
            if !self.grass_at(x, z) || (at[1] - self.terrain.height(x, z)).abs() > 2.5 {
                continue;
            }
            let life = GRASS_LIFE * (0.8 + 0.5 * self.rand());
            self.add_flame(Flame { pos: [x, self.terrain.height(x, z), z], age: 0.0, life, kind: 0, steps: STEPS });
        }
    }

    pub fn kindle(&mut self, at: [f32; 3], patches: u32) {
        self.ignite(at, patches);
        self.catch_tree(at[0], at[2], 4.0);
    }

    /// A burning arrow has come down on the ground or a wall.
    pub(super) fn land_flame(&mut self, at: [f32; 3]) {
        if self.wet() {
            return;
        }
        self.add_flame(Flame { pos: at, age: 0.0, life: STUCK_LIFE, kind: 1, steps: 0 });
        if self.rand() < GRASS_FROM_ARROW {
            self.ignite(at, 1);
        }
    }

    /// A burning arrow has struck a man.
    pub(super) fn singe(&mut self, j: usize, by: u32) {
        let harm = ARROW_BURN[1] * self.shelter(j, by);
        let u = &mut self.units[j];
        (u.burn, u.burnt_by, u.burn_harm) = (u.burn.max(ARROW_BURN[0]), by, harm);
    }

    /// Does this archer light his arrow now? His squad chooses together for some seconds.
    pub(super) fn lights_arrow(&self, u: &Unit) -> bool {
        let window = self.tick / (VOLLEY / DT) as u32;
        u.kind == 2 && self.light.dark > NIGHT && !self.wet() && (u.squad.wrapping_mul(0x9e37_79b9) ^ window.wrapping_mul(0x85eb_ca6b)) % ONE_IN == 0
    }

    /// A crown within `near` of the place that has not burnt yet starts to burn.
    pub(super) fn catch_tree(&mut self, x: f32, z: f32, near: f32) {
        if self.wet() {
            return;
        }
        let Some((at, r)) = self.terrain.woods.crown_near(x, z, near) else { return };
        if self.blaze.burnt.iter().any(|b| (b[0] - at[0]).hypot(b[1] - at[2]) < r + 1.0) {
            return;
        }
        self.blaze.burnt.push([at[0], at[2]]);
        self.add_flame(Flame { pos: at, age: 0.0, life: TREE_LIFE, kind: 2, steps: 0 });
    }

    /// Once a second: fires age, creep, climb trees and hurt whoever stands in them; idle archers light the dark.
    pub(super) fn step_fire(&mut self) {
        if self.tick % (1.0 / DT).round() as u32 != 7 {
            return;
        }
        self.dark_volley();
        if self.blaze.flames.is_empty() {
            return;
        }
        let rain = if self.rain { 4.0 } else { 1.0 };
        self.blaze.flames.iter_mut().for_each(|f| f.age += rain);
        self.blaze.flames.retain(|f| f.age < f.life);
        for f in self.blaze.flames.clone() {
            if f.kind == 2 {
                continue;
            }
            let [x, y, z] = f.pos;
            if f.kind == 0 {
                let marsh = y < crate::land::world::WATER + 0.7;
                if f.steps > 0 && f.age < f.life * 0.7 && self.rand() < SPREAD * if marsh { MARSH } else { 1.0 } {
                    let a = self.rand() * std::f32::consts::TAU;
                    let (nx, nz) = (x + a.sin() * STEP, z + a.cos() * STEP);
                    if self.grass_at(nx, nz) && !self.blaze.flames.iter().any(|o| o.kind == 0 && (o.pos[0] - nx).hypot(o.pos[2] - nz) < STEP * 0.7) {
                        let life = GRASS_LIFE * (0.8 + 0.5 * self.rand());
                        self.add_flame(Flame { pos: [nx, self.terrain.height(nx, nz), nz], age: 0.0, life, kind: 0, steps: f.steps - 1 });
                    }
                }
                if self.rand() < CATCH {
                    self.catch_tree(x, z, 2.5);
                }
            }
            let mut near = vec![];
            self.fine.each_body(x, z, 1.2, |b| near.push(b.id as usize));
            for j in near {
                let u = &self.units[j];
                if u.alive && (u.pos[1] - y).abs() < 1.2 && (u.pos[0] - x).hypot(u.pos[2] - z) < 1.2 && u.kind != BEAST {
                    self.units[j].hp = (self.units[j].hp - GRASS_HARM).max(self.units[j].hp.min(1.0));
                    if self.rand() < GRASS_CATCH {
                        self.singe(j, NONE);
                    }
                }
            }
        }
    }

    /// Some archers of a squad that knows of an enemy but have nobody to shoot at send fire into the dark before them.
    fn dark_volley(&mut self) {
        if self.light.dark <= NIGHT || self.wet() {
            return;
        }
        let Some(game) = self.game.as_ref() else { return };
        let picks: Vec<(usize, u32)> = self.units.iter().enumerate().filter_map(|(i, u)| {
            if !(u.alive && u.cooldown <= 0.0 && u.strike < 0.0 && u.target == NONE && u.deck == NONE && i as u32 != self.player.id && (i as u32 + self.tick / 60) % 5 == 0 && self.lights_arrow(u)) {
                return None;
            }
            let foe = game.squads.get(u.squad as usize)?.foe;
            let t = self.units.get(foe as usize)?;
            let d = dist2(&t.pos, &u.pos);
            (t.alive && d < 110.0 * 110.0 && d > 30.0 * 30.0).then_some((i, foe))
        }).take(6).collect();
        for (i, foe) in picks {
            let (u, mut t) = (self.units[i], self.units[foe as usize]);
            // Short of the enemy and wide of him: at the dark ground on the way.
            let share = 0.55 + 0.35 * self.rand();
            t.pos = [u.pos[0] + (t.pos[0] - u.pos[0]) * share + (self.rand() - 0.5) * 14.0, 0.0, u.pos[2] + (t.pos[2] - u.pos[2]) * share + (self.rand() - 0.5) * 14.0];
            t.pos[1] = self.terrain.height(t.pos[0], t.pos[2]);
            t.prev = t.pos;
            let def = self.defs[u.team as usize][2];
            self.shoot(&u, &t, &def, i as u32);
            self.units[i].cooldown = def.interval * RELOAD;
            self.units[i].yaw = (t.pos[0] - u.pos[0]).atan2(t.pos[2] - u.pos[2]);
            self.tell(What::Shoot, u.pos, 2.0, u.team as f32);
        }
    }

    /// For the picture: place, strength from 0 to 1 and kind of everything that burns on the field.
    pub fn blazes(&self) -> Vec<f32> {
        self.blaze.flames.iter().flat_map(|f| {
            let k = (f.age + 0.5).min(f.life - f.age).clamp(0.0, 2.5) / 2.5;
            [f.pos[0], f.pos[1], f.pos[2], k.max(0.2), f.kind as f32]
        }).collect()
    }

    /// Lights of the fires for `relight`.
    pub(super) fn fire_light(&self) -> impl Iterator<Item = ([f32; 3], f32)> + '_ {
        self.blaze.flames.iter().map(|f| (f.pos, if f.kind == 2 { TREE_LIGHT } else { PATCH_LIGHT }))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn field() -> (Sim, [f32; 3]) {
        let m = crate::land::world::Map::load("L01", 7);
        let mut s = Sim::new(m.terrain, m.bases);
        let (x, z) = m.bases[0];
        let at = (0..400).map(|i| [x + (i % 20) as f32 * 3.0, z + (i / 20) as f32 * 3.0]).find(|p| (-3..=3).all(|i| (-3..=3).all(|j| s.grass_at(p[0] + i as f32 * 2.0, p[1] + j as f32 * 2.0)))).expect("open grass");
        let y = s.terrain.height(at[0], at[1]);
        (s, [at[0], y, at[1]])
    }

    #[test]
    fn burning_arrow_burns_and_reloads_longer() {
        let (mut s, at) = field();
        let t = s.spawn(1, 0, at[0], at[2] + 20.0, 0.0) as usize;
        let a = s.spawn(0, 2, at[0], at[2], 0.0) as usize;
        s.set_dark(1.0);
        s.tick = (0..100).map(|w| w * (VOLLEY / DT) as u32).find(|t| { s.tick = *t; s.lights_arrow(&s.units[a]) }).expect("a volley");
        let (u, o, def) = (s.units[a], s.units[t], s.defs[0][2]);
        assert!(s.shoot(&u, &o, &def, a as u32), "it is lit at night");
        let terrain = s.terrain.clone();
        s.fine.rebuild(&s.units);
        for _ in 0..120 {
            s.step_arrows(&terrain);
        }
        assert!(s.units[t].burn > 0.0 || !s.blaze.flames.is_empty(), "it burns him or the ground");
        s.set_dark(0.0);
        assert!(!s.shoot(&u, &o, &def, a as u32), "not by day");
        assert!(RELOAD > 1.5);
    }

    #[test]
    fn grass_fire_creeps_dies_and_not_in_rain() {
        let (mut s, at) = field();
        s.set_rain(true);
        s.ignite(at, 3);
        assert!(s.blaze.flames.is_empty(), "nothing catches in the rain");
        s.set_rain(false);
        s.ignite(at, 3);
        let mut far: f32 = 0.0;
        let mut most = 0;
        for sec in 0..60 {
            s.tick = sec * 60 + 7;
            s.step_fire();
            most = most.max(s.blaze.flames.len());
            for f in &s.blaze.flames {
                far = far.max((f.pos[0] - at[0]).hypot(f.pos[2] - at[2]));
            }
        }
        assert!(most <= PATCHES && far < 10.0, "{most} patches, {far} m");
        assert!(s.blaze.flames.is_empty(), "it dies by itself");
    }
}
