//! What soldiers can see and hit: weather, light and darkness, walls, floors, trees, and what is behind their backs.
use super::*;

/// Metres at which an enemy can be made out in clear air.
const CLEAR_AIR: f32 = 150.0;
/// An arrow that has just left the string does not catch on the battlement before the bowman, metres.
const LEAVE: f32 = 2.2;
/// What is behind him a man notices only from this share of the distance.
const BEHIND: f32 = 0.35;
/// Below this share of clear sight it is dark or thick, and men are made out only from close by.
const DIM: f32 = 0.62;
/// In the thickest fog or storm everybody still makes out a man this far, metres.
const THICKEST: f32 = 28.0;
/// Who stands under the trees of a forest is made out only from this far, metres.
const SHADE_SEEN: f32 = 26.0;
/// Seconds of rain until the ground is all mud.
const SOAK: f32 = 180.0;
/// Share of his speed that a rider, a great beast and a man on foot lose in it.
const MIRE: [f32; 3] = [0.25, 0.2, 0.1];
/// Light that the darkest night leaves, and the share of daylight that the thickest cloud takes.
const MOONLIGHT: f32 = 0.08;
const CLOUD_DIM: f32 = 0.2;
/// From this light on a man is seen as by day. Below it, metres at which he is made out: nearest, and more with light squared.
const BRIGHT: f32 = 0.95;
const NIGHT_NEAR: f32 = 15.0;
const NIGHT_SPAN: f32 = 150.0;
/// The light that a man with glowing parts, and a mage or hero at a spell, gives himself.
const GLOWS: f32 = 0.45;
const CASTING: f32 = 0.7;
/// How much wider shots go at a man in full darkness.
const NIGHT_BLUR: f32 = 1.2;
/// Side of a cell of the lamp light, and ticks between two renewals of the moving lights.
const LAMP_CELL: f32 = 8.0;
pub(super) const RELIGHT: u32 = 8;
/// Reach of the light of a burning man, a flying fireball, and the lamps of a giant, metres.
const BURNING: f32 = 24.0;
const FIREBALL: f32 = 14.0;
const GIANT_LAMPS: f32 = 14.0;
/// Light of a spell about to leave the hand and of a fireball only held there: its reach, and how bright it makes those in it.
const SPELL: f32 = 13.0;
const HELD: f32 = 0.55;
/// The same for a ghost horse.
const GHOST: f32 = 0.5;
/// Seconds that the hands of a hero shine after a spell of the wheel.
const FLARE: f32 = 1.4;

/// Light on the field. Set by the game at every start, so none of it is saved.
#[derive(Default)]
pub struct Light {
    pub(super) dark: f32,
    /// Grey picture `side` x `side`, repeated every `metres`, 255 is full shadow; moved by `offset`.
    clouds: Vec<u8>,
    side: usize,
    metres: f32,
    offset: (f32, f32),
    strength: f32,
    /// Lamp light by cell, 0 to 255: the steady lamps alone, and with what moves.
    steady: Vec<u8>,
    glow: Vec<u8>,
    n: usize,
    /// Until which tick the hands of both heroes shine after a spell.
    flares: [u32; 2],
}

fn stamp(cells: &mut [u8], n: usize, x: f32, z: f32, r: f32) {
    stamp_dim(cells, n, x, z, r, 1.0);
}

/// `most`: how bright it is beside the light, 0 to 1.
fn stamp_dim(cells: &mut [u8], n: usize, x: f32, z: f32, r: f32, most: f32) {
    let at = |v: f32| ((v / LAMP_CELL).max(0.0) as usize).min(n - 1);
    for j in at(z - r)..=at(z + r) {
        for i in at(x - r)..=at(x + r) {
            let d = ((i as f32 + 0.5) * LAMP_CELL - x).hypot((j as f32 + 0.5) * LAMP_CELL - z);
            let v = ((1.0 - d / r) * 2.0).clamp(0.0, 1.0) * most;
            cells[j * n + i] = cells[j * n + i].max((v * 255.0) as u8);
        }
    }
}

/// Who has glowing parts: U06 to U11, U13 and U14, in every people.
fn glows(kind: u8) -> bool {
    matches!(kind, 5..=10 | 12 | 13)
}

impl Sim {
    /// Share of clear sight that weather and hour leave, for both sides.
    pub fn set_sight(&mut self, share: f32) {
        self.sight = share.clamp(0.1, 1.0);
    }
    /// 0 bright day to 1 darkest night.
    pub fn set_dark(&mut self, share: f32) {
        self.light.dark = share.clamp(0.0, 1.0);
    }

    /// Steady lights: x, y, z and reach of each.
    pub fn set_lamps(&mut self, lamps: &[[f32; 4]]) {
        let n = (self.terrain.size / LAMP_CELL).ceil() as usize;
        let mut cells = vec![0; n * n];
        for l in lamps {
            stamp(&mut cells, n, l[0], l[2], l[3]);
        }
        (self.light.glow, self.light.steady, self.light.n) = (cells.clone(), cells, n);
    }

    pub fn set_clouds(&mut self, bytes: &[u8], side: usize, metres: f32, offset: (f32, f32), strength: f32) {
        let l = &mut self.light;
        if side == 0 || bytes.len() < side * side || metres <= 0.0 {
            l.clouds.clear();
            return;
        }
        if l.clouds != bytes[..side * side] {
            l.clouds = bytes[..side * side].to_vec();
        }
        (l.side, l.metres, l.offset, l.strength) = (side, metres, offset, strength.clamp(0.0, 1.0));
    }

    pub(super) fn flare(&mut self, hero: usize) {
        self.light.flares[hero] = self.tick + (FLARE / DT) as u32;
    }

    /// Does he ride a ghost horse?
    fn on_ghost(&self, i: usize) -> bool {
        self.units[i].look == ON_HORSE || self.player.horse && i as u32 == self.player.id
    }

    /// How brightly magic shines in his hands: a mage or hero at a spell, or the player with a fireball ready.
    fn casting(&self, i: usize) -> f32 {
        let u = &self.units[i];
        if !u.alive || !matches!(u.kind, FIRE_MAGE | ICE_MAGE | HERO | SUMMONER) && !self.on_ghost(i) {
            return 0.0;
        }
        let ghost = if self.on_ghost(i) { GHOST } else { 0.0 };
        let own = i as u32 == self.player.id;
        let fire = u.kind == FIRE_MAGE || own && u.kind == HERO && self.player.item == 3;
        let ready = u.cooldown <= 0.0 && self.player.wait[3] <= 0.0;
        if u.kind == SUMMONER {
            // His hands shine while the call goes out.
            if u.spell > CALL_WAIT - FLARE { 1.0 } else { ghost }
        } else if self.hero_of(i as u32).is_some_and(|h| self.magic.heroes[h].unseen > 0.0) {
            0.0
        } else if self.hero_of(i as u32).is_some_and(|h| self.tick < self.light.flares[h]) {
            1.0
        } else if u.strike >= 0.0 && (u.kind != HERO || fire) {
            CASTING
        } else if own && fire && ready {
            HELD
        } else {
            ghost
        }
    }

    /// For the picture: place of everyone in whose hands magic shines, team, kind, brightness, and whether he is the player.
    pub fn casters(&self, f: f32) -> Vec<f32> {
        let mut out = vec![];
        for (i, u) in self.units.iter().enumerate() {
            let k = self.casting(i);
            if k > 0.0 {
                let at = |j: usize| u.prev[j] + (u.pos[j] - u.prev[j]) * f;
                out.extend([at(0), at(1), at(2), u.team as f32, u.kind as f32, k, (i as u32 == self.player.id) as u8 as f32, self.on_ghost(i) as u8 as f32]);
            }
        }
        out
    }

    /// Lights that move: burning men, fireballs and burning ground, giants with their lamps.
    pub(super) fn relight(&mut self) {
        if self.light.dark <= 0.0 {
            return;
        }
        if self.light.n == 0 {
            self.set_lamps(&[]);
        }
        let spells: Vec<_> = (0..self.units.len()).map(|i| (i, self.casting(i))).filter(|s| s.1 > 0.0).collect();
        let torches = self.torchlight();
        let l = &mut self.light;
        l.glow.copy_from_slice(&l.steady);
        for (i, k) in spells {
            let p = self.units[i].pos;
            stamp_dim(&mut l.glow, l.n, p[0], p[2], SPELL, k);
        }
        for (p, k) in torches {
            stamp_dim(&mut l.glow, l.n, p[0], p[2], torches::REACH, torches::GLARE * k);
        }
        for u in self.units.iter().filter(|u| u.alive) {
            if u.burn > 0.0 {
                stamp(&mut l.glow, l.n, u.pos[0], u.pos[2], BURNING);
            } else if u.kind == 10 {
                stamp(&mut l.glow, l.n, u.pos[0], u.pos[2], GIANT_LAMPS);
            }
        }
        for a in self.arrows.iter().filter(|a| a.fire) {
            stamp(&mut l.glow, l.n, a.pos[0], a.pos[2], FIREBALL);
        }
        let fires: Vec<_> = self.fire_light().collect();
        for (p, r) in fires {
            stamp(&mut self.light.glow, self.light.n, p[0], p[2], r);
        }
        for a in self.arrows.iter().filter(|a| a.flame) {
            stamp(&mut self.light.glow, self.light.n, a.pos[0], a.pos[2], 5.0);
        }
        let l = &mut self.light;
        for z in self.magic.zones.iter().filter(|z| z.skill as usize == magic::RAIN) {
            stamp(&mut l.glow, l.n, z.at[0], z.at[2], z.size + 6.0);
        }
    }

    /// How well a place is lit, 0 dark to 1 daylight.
    pub fn lit(&self, x: f32, z: f32) -> f32 {
        let l = &self.light;
        let mut sky = 1.0 - l.dark * (1.0 - MOONLIGHT);
        if !l.clouds.is_empty() {
            let at = |v: f32| { let v = v / l.metres; ((v - v.floor()) * l.side as f32) as usize % l.side };
            sky *= 1.0 - CLOUD_DIM * l.strength * l.clouds[at(z - l.offset.1) * l.side + at(x - l.offset.0)] as f32 / 255.0;
        }
        if l.dark <= 0.0 || l.n == 0 {
            return sky;
        }
        let at = |v: f32| ((v / LAMP_CELL).max(0.0) as usize).min(l.n - 1);
        sky + (1.0 - sky) * l.glow[at(z) * l.n + at(x)] as f32 / 255.0
    }

    /// How well this man can be made out: the light on him and what he gives off himself.
    pub(super) fn brightness(&self, t: &Unit) -> f32 {
        if t.burn > 0.0 {
            return 1.0;
        }
        let own = if t.strike >= 0.0 && matches!(t.kind, 8 | 9 | 11) { CASTING } else if glows(t.kind) { GLOWS } else { 0.0 };
        self.lit(t.pos[0], t.pos[2]).max(own)
    }

    /// Metres at which something so bright is made out; endless in good light.
    pub(super) fn dim_reach(b: f32) -> f32 {
        if b >= BRIGHT { f32::INFINITY } else { NIGHT_NEAR + NIGHT_SPAN * b * b }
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
        if self.sight >= DIM { f32::INFINITY } else { (10.0 + 50.0 * self.sight).max(THICKEST) }
    }

    /// The same for this man: he who runs, fights, shoots or burns gives himself away, and a giant is large.
    pub(super) fn shows(&self, t: &Unit) -> f32 {
        let loud = if t.burn > 0.0 { 3.0f32 } else if t.strike >= 0.0 || t.cooldown > 0.0 { 1.5 } else if t.vel[0].hypot(t.vel[1]) > 2.5 { 1.4 } else { 1.0 };
        let trees = if self.terrain.shaded(t.pos[0], t.pos[2]) && t.pos[1] < self.terrain.height(t.pos[0], t.pos[2]) + 8.0 { SHADE_SEEN } else { f32::INFINITY };
        self.murk().min(Self::dim_reach(self.brightness(t))).min(trees) * loud * (self.defs[t.team as usize][t.kind as usize % KINDS].tall / 2.0).max(1.0)
    }

    /// How much wider shots go at what is hard to make out.
    pub(super) fn blur(&self) -> f32 {
        1.0 + (DIM - self.sight).max(0.0) * 2.5
    }

    /// The same for a shot at this man: worse in bad light.
    pub(super) fn blur_at(&self, t: &Unit) -> f32 {
        self.blur() * (1.0 + (1.0 - self.brightness(t)) * NIGHT_BLUR)
    }

    /// Farthest target of a shot in this weather.
    pub(super) fn aim_range(&self, reach: f32) -> f32 {
        if self.sight >= 1.0 { reach } else { reach.min((CLEAR_AIR * self.sight).max(THICKEST)) }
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
    pub(super) fn aim_height(&self, t: &Unit) -> f32 {
        t.pos[1] + if t.deck == NONE { 0.6 } else { 0.8 } * self.defs[t.team as usize][t.kind as usize % KINDS].tall
    }

    /// `clear`, and for shots nothing built in between: walls, floors, roofs, closed gates.
    pub(super) fn sees(&self, terrain: &Terrain, u: &Unit, t: &Unit, def: &UnitDef, kind: u8) -> bool {
        if dist2(&u.pos, &t.pos) > self.shows(t).powi(2) {
            return false;
        }
        let real = def.ranged && !self.solid.is_empty();
        // From a tower he shoots over the rail.
        let from = if def.ranged { self.brink(u, t) } else { u.pos };
        if !clear(terrain, &from, &t.pos, def, kind, &self.shut[u.team as usize], real) {
            return false;
        }
        let built = |p: &[f32; 3]| terrain.works.castles.iter().any(|c| (c.centre.0 - p[0]).abs().max((c.centre.1 - p[2]).abs()) < c.half + 20.0);
        if !real || !built(&u.pos) && !built(&t.pos) {
            return true;
        }
        self.opening(u, t, def, kind).is_some()
    }

    /// No trunk or crown on the straight line of a shot.
    pub(super) fn wood_free(&self, u: &Unit, t: &Unit, def: &UnitDef) -> bool {
        self.terrain.woods.free(self.bow(u, t, def), [t.pos[0], self.aim_height(t), t.pos[2]])
    }

    /// Where an arrow leaves the bow. Who shoots down from a wall leans out over the battlement.
    pub(super) fn bow(&self, u: &Unit, t: &Unit, def: &UnitDef) -> [f32; 3] {
        let (dx, dz) = (t.pos[0] - u.pos[0], t.pos[2] - u.pos[2]);
        if u.perch().is_some() {
            let p = self.brink(u, t);
            return [p[0], p[1] + 0.83 * def.tall, p[2]];
        }
        let lean = if u.deck != NONE && t.pos[1] < u.pos[1] - 2.0 { 1.3 / dx.hypot(dz).max(1.3) } else { 0.0 };
        [u.pos[0] + dx * lean, u.pos[1] + 0.83 * def.tall, u.pos[2] + dz * lean]
    }

    /// How far a camera can go from `from` towards `to` with room around it, 0 to 1: land, caves, towers and buildings stop it.
    pub fn camera_room(&self, from: [f32; 3], to: [f32; 3]) -> f32 {
        const WIDE: f32 = 0.45;
        let d = [0, 1, 2].map(|a| to[a] - from[a]);
        let far = dist2(&from, &to).sqrt().max(0.01);
        let flat = d[0].hypot(d[2]).max(0.01);
        let side = [d[2] / flat * WIDE, -d[0] / flat * WIDE];
        let mut free = 1.0f32;
        // Buildings: a ray in the middle and four around it.
        if !self.solid.is_empty() {
            for (s, up) in [(0.0, 0.0), (1.0, 0.0), (-1.0, 0.0), (0.0, WIDE), (0.0, -WIDE)] {
                let end = [to[0] + side[0] * s, to[1] + up, to[2] + side[1] * s];
                if let Some(k) = self.solid.crossing(from, end) {
                    free = free.min(k - 0.3 / far);
                }
            }
        }
        let t = &self.terrain;
        let n = (far / 0.2).ceil() as u32;
        for i in 1..=n {
            let k = i as f32 / n as f32;
            if k >= free {
                break;
            }
            let p = [0, 1, 2].map(|a| from[a] + d[a] * k);
            let w = WIDE.min(0.08 + 0.15 * far * k); // close to him it is narrow: he may stand at a wall
            let shut = [(0.0, 0.0), (w, 0.0), (-w, 0.0), (0.0, w), (0.0, -w)].iter().any(|(x, z)| t.height(p[0] + x, p[2] + z) > p[1] - w || t.rock(p[0] + x, p[2] + z, p[1] - w, 2.0 * w));
            if shut {
                free = (i - 1) as f32 / n as f32;
                break;
            }
        }
        free.clamp(0.0, 1.0)
    }

    /// Where a man on a watchtower stands to shoot at somebody below: at the rail on that side. Everybody else, where he is.
    fn brink(&self, u: &Unit, t: &Unit) -> [f32; 3] {
        let Some(w) = u.perch().filter(|_| t.mount != u.mount).and_then(|k| self.terrain.wild.towers.get(k)) else { return u.pos };
        let (x, z) = (u.pos[0] - w.at.0, u.pos[2] - w.at.1);
        let (dx, dz) = (t.pos[0] - u.pos[0], t.pos[2] - u.pos[2]);
        let rail = crate::land::world::TOWER + 0.6;
        let to = |p: f32, d: f32| if d.abs() < 0.01 { f32::MAX } else { ((rail * d.signum() - p) / d).max(0.0) };
        let k = to(x, dx).min(to(z, dz)).min(0.9);
        [u.pos[0] + dx * k, u.pos[1], u.pos[2] + dz * k]
    }

    /// Height on the body with an open way for the shot. A great beast may be hit wherever it shows.
    pub(super) fn opening(&self, u: &Unit, t: &Unit, def: &UnitDef, kind: u8) -> Option<f32> {
        let beast = [0.9, 0.3].map(|k| t.pos[1] + k * self.defs[t.team as usize][t.kind as usize % KINDS].tall);
        std::iter::once(self.aim_height(t)).chain(beast.into_iter().filter(|_| t.kind == BEAST)).find(|h| self.open_line(self.bow(u, t, def), [t.pos[0], *h, t.pos[2]], kind))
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
fn fire_in_the_hand_gives_away() {
    let m = crate::land::world::Map::load("L03", 7);
    let mut s = Sim::new(m.terrain, m.bases);
    let (x, z) = m.bases[0];
    let me = s.spawn(0, FIRE_MAGE, x, z, 0.0) as usize;
    let friend = s.spawn(0, 0, x + 3.0, z, 0.0) as usize;
    let away = s.spawn(0, 0, x + 60.0, z, 0.0) as usize;
    s.player.id = me as u32;
    s.set_dark(1.0);
    let seen = |s: &mut Sim| {
        s.relight();
        [me, friend, away].map(|i| s.shows(&s.units[i]))
    };
    s.units[me].cooldown = 1.0;
    let dark = seen(&mut s);
    s.units[me].cooldown = 0.0;
    let held = seen(&mut s);
    s.units[me].strike = 0.1;
    let thrown = seen(&mut s);
    assert!(held[1] > dark[1] * 2.0 && thrown[1] > held[1] && thrown[0] > held[0], "{dark:?} {held:?} {thrown:?}");
    assert!(held[2] == dark[2] && thrown[2] == dark[2], "far from the light nothing changes");
    assert!(s.casters(0.0).len() == 8);
    s.units[away].look = ON_HORSE;
    assert!(seen(&mut s)[2] > dark[2] * 2.0, "a ghost horse shines");
}

#[cfg(test)]
#[test]
fn light_decides_who_is_seen() {
    let m = crate::land::world::Map::load("L03", 7);
    let mut s = Sim::new(m.terrain, m.bases);
    let (x, z) = m.bases[0];
    let t = s.spawn(1, 0, x, z, 0.0) as usize;
    let far = |s: &Sim| s.shows(&s.units[t]);
    assert!(far(&s).is_infinite(), "by day nothing changes");
    s.set_clouds(&[255; 4], 2, 100.0, (0.0, 0.0), 1.0);
    assert!(far(&s) > 80.0, "under a cloud only a little worse: {}", far(&s));
    s.set_clouds(&[], 0, 0.0, (0.0, 0.0), 0.0);
    s.set_dark(1.0);
    let dark = far(&s);
    assert!(dark < 20.0, "unlit at night: {dark}");
    s.set_lamps(&[[x, 0.0, z, 14.0]]);
    assert!(far(&s) > 100.0, "beside a fire: {}", far(&s));
    s.set_lamps(&[]);
    s.units[t].kind = 12;
    assert!(far(&s) > dark, "glowing parts");
    s.units[t].kind = 0;
    s.set_clouds(&[255; 4], 2, 100.0, (0.0, 0.0), 1.0);
    assert!((12.0..20.0).contains(&far(&s)), "moonless and clouded: {}", far(&s));
    s.set_dark(0.0);
    s.set_clouds(&[], 0, 0.0, (0.0, 0.0), 0.0);
    for sight in [0.12, 0.2] {
        s.set_sight(sight);
        assert!((25.0..35.0).contains(&far(&s)) && s.aim_range(100.0) >= 25.0, "fog {sight}: {}", far(&s));
    }
}

#[cfg(test)]
#[test]
fn trunks_and_crowns_stop_arrows() {
    let m = crate::land::world::Map::load("L03", 7);
    let mut s = Sim::new(m.terrain, m.bases);
    s.hold(&m.owners);
    let (x, z) = m.bases[0];
    let y = s.terrain.height(x, z) + 50.0;
    let shot = |s: &mut Sim, fire: bool| {
        s.arrows = vec![Arrow { pos: [x, y, z], prev: [x, y, z], vel: [0.0, 4.9, 40.0], team: 0, life: 2.0, by: NONE, fire, blast: 1.0, ..Default::default() }];
        let terrain = s.terrain.clone();
        for _ in 0..9 {
            s.step_arrows(&terrain);
        }
        s.arrows.len() == 1
    };
    let woods = |s: &mut Sim, at: f32, crown: bool| {
        let t = Arc::make_mut(&mut s.terrain);
        t.woods = Default::default();
        t.woods.add([x, y, z + at], if crown { 2.0 } else { 0.4 }, 3.0, crown);
    };
    assert!(shot(&mut s, false), "open air");
    woods(&mut s, 6.0, false);
    assert!(!shot(&mut s, false) && !shot(&mut s, true), "a trunk stops all");
    assert!(!s.terrain.woods.free([x, y, z], [x, y, z + 20.0]));
    woods(&mut s, 6.0, true);
    let through = (0..400).filter(|_| shot(&mut s, false)).count();
    assert!((60..140).contains(&through), "one crown lets a quarter through: {through}");
    assert!(shot(&mut s, true), "fire passes leaves");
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
