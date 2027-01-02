//! The skills of a hero, SPEC section 11. One hero per team: the player is number 0, a hero led by a bot is number 1.
//! Whoever leads a hero sets his `id`, `ranks`, `aim` and `cast`; nothing below asks who that is, except the wings, which need the player's hands.
use super::*;

pub const SKILL_COUNT: usize = 31;
pub const STEEL: usize = 0;
pub const THIRST: usize = 1;
pub const EXECUTE: usize = 2;
pub const LEAP: usize = 3;
pub const SPLIT: usize = 4;
pub const GIANT: usize = 5;
pub const BANNER: usize = 6;
pub const EMBER: usize = 7;
pub const BRAND: usize = 8;
pub const PHOENIX: usize = 9;
pub const BOLT: usize = 10;
pub const NOVA: usize = 11;
pub const RAIN: usize = 12;
pub const TORNADO: usize = 13;
pub const VOICE: usize = 14;
pub const WELL: usize = 15;
pub const ARCHERS: usize = 16;
pub const MIRE: usize = 17;
pub const THORNS: usize = 18;
pub const CHARGE: usize = 19;
pub const GUARDIAN: usize = 20;
pub const EVADE: usize = 21;
pub const STAB: usize = 22;
pub const BLINK: usize = 23;
pub const DRAIN: usize = 24;
pub const MIRROR: usize = 25;
pub const FOG: usize = 26;
pub const RAISE: usize = 27;
/// Every hero has it from the start.
pub const WINGS: usize = 28;
/// Healing Light, which every hero has from the start too.
pub const HEAL: usize = 29;
/// Seconds it works, how far it reaches, and the shares of full health it gives the hero and each comrade.
const HEALING: [f32; 4] = [3.0, 10.0, 0.45, 0.25];
/// Swiftness: the player walks and runs twice as fast for these seconds; the third skill of every hero.
pub const HASTE: usize = 30;
pub const HASTY: f32 = 6.0;
pub const ACTIVES: usize = 21;
/// Skills that are used: seconds until the same one can be used again, and mana.
pub const ACTIVE: [(usize, f32, f32); ACTIVES] = [(LEAP, 3.0, 15.0), (SPLIT, 4.0, 25.0), (GIANT, 30.0, 45.0), (BANNER, 20.0, 40.0), (BOLT, 2.0, 20.0), (NOVA, 6.0, 30.0), (RAIN, 8.0, 50.0),
    (TORNADO, 6.0, 40.0), (ARCHERS, 10.0, 35.0), (MIRE, 5.0, 25.0), (THORNS, 4.0, 20.0), (CHARGE, 8.0, 45.0), (GUARDIAN, 20.0, 60.0), (BLINK, 1.0, 12.0), (DRAIN, 3.0, 25.0), (MIRROR, 12.0, 30.0),
    (FOG, 8.0, 25.0), (RAISE, 8.0, 40.0), (HEAL, 15.0, 35.0), (HASTE, 12.0, 20.0), (WINGS, 0.5, 0.0)]; // the wings stay last
/// Mana: at most, per second, per enemy slain, and what kills can give per second in the long run.
const MANA: f32 = 100.0;
const RETURN: f32 = 1.0;
const SPOILS: f32 = 2.0;
const FEAST: [f32; 2] = [3.0, 12.0];
/// A team has no more summoned men than this; the oldest go first.
pub const MOST: usize = 40;
/// The dash of the winged hero: seconds, speed, harm, seconds until the next.
pub const DASH: [f32; 4] = [0.95, 34.0, 90.0, 1.5];
const HIGHEST: f32 = 75.0;
/// Height one on wings needs under a roof.
pub(super) const ROOM: f32 = 2.0;
/// The slam: radius, how steeply a dash or dive must point down (radians), and how high a dash must begin.
pub(super) const SLAM: f32 = 5.0;
pub(super) const SLAM_PITCH: f32 = 0.6;
const SLAM_HEIGHT: f32 = 2.0;
/// Metres a dash or slam throws a man, the share of it for one on wings, and the speed upwards it gives him.
pub(super) const FLING: f32 = 5.0;
const FLING_AIR: f32 = 0.45;
const TOSS: f32 = 3.0;
/// A fallen flyer: radius, metres he throws those there, harm to his enemies.
const FALL_ON: [f32; 3] = [3.0, 2.5, 20.0];
/// Harm a winged hero takes. (What anyone on wings does to those below is halved in `hurt`.)
const AIR_WARD: f32 = 0.75;

/// A battle saved before a skill was added has shorter tables: the rest is empty.
fn padded<'de, D: serde::Deserializer<'de>, T: Deserialize<'de> + Copy + Default, const N: usize>(d: D) -> Result<[T; N], D::Error> {
    let old = Vec::<T>::deserialize(d)?;
    Ok(std::array::from_fn(|i| old.get(i).copied().unwrap_or_default()))
}

#[derive(Clone, Serialize, Deserialize)]
#[serde(default)]
pub struct Hero {
    pub id: u32,
    #[serde(deserialize_with = "padded")]
    pub ranks: [u8; SKILL_COUNT],
    #[serde(deserialize_with = "padded")]
    pub wait: [f32; ACTIVES],
    /// Seconds of Healing Light left.
    pub healing: f32,
    /// Seconds of Swiftness left.
    pub haste: f32,
    pub mana: f32,
    /// Number of the active skill to use, from 1, and where he looks: yaw and pitch.
    pub cast: u8,
    pub aim: [f32; 2],
    /// The point the player looked at when he opened the wheel: the next skill goes there.
    pub mark: Option<[f32; 3]>,
    /// He cannot be hurt, pays nothing and hardly waits.
    pub cheat: bool,
    /// Seconds left as a giant, and unseen by the enemy.
    pub giant: f32,
    pub unseen: f32,
    pub winged: bool,
    /// Seconds left of the dash; until the next one.
    pub dash: f32,
    pub dash_wait: f32,
    /// This dash began well above the ground: pointed down, it can strike it.
    #[serde(default)]
    pub(super) high: bool,
    pub(super) rise: f32,
    /// A bot orders the dash.
    pub strike: bool,
    pub(super) dashed: Vec<u32>,
    /// He has just lost his wings and lands softly.
    pub(super) soft: bool,
    /// Seconds in the air of a leap.
    pub leap: f32,
    pub reborn: bool,
    pub(super) flames: bool,
    pub(super) fed: f32,
}

impl Default for Hero {
    fn default() -> Self {
        let mut ranks = [0; SKILL_COUNT];
        (ranks[WINGS], ranks[HEAL], ranks[HASTE]) = (1, 1, 1);
        Self { haste: 0.0, healing: 0.0, id: NONE, ranks, wait: [0.0; ACTIVES], mana: MANA, cast: 0, mark: None, aim: [0.0; 2], cheat: false, giant: 0.0, unseen: 0.0, winged: false, dash: 0.0, dash_wait: 0.0, high: false, rise: 0.0, strike: false, dashed: vec![], soft: false, leap: 0.0, reborn: false, flames: false, fed: 0.0 }
    }
}

impl Hero {
    pub fn most(&self) -> f32 {
        MANA + 30.0 * self.ranks[WELL] as f32
    }

    /// A new life.
    fn fresh(&mut self) {
        *self = Hero { id: self.id, ranks: self.ranks, wait: self.wait, mana: self.mana.max(0.5 * MANA), cheat: self.cheat, ..Default::default() };
    }
}

/// Something that stays on the field for a while.
#[derive(Clone, Copy, Default, Serialize, Deserialize)]
#[serde(default)]
pub struct Zone {
    /// Number of the skill.
    pub skill: u8,
    pub team: u8,
    by: u32,
    pub at: [f32; 3],
    pub yaw: f32,
    pub age: f32,
    pub left: f32,
    /// Radius, half width, or length.
    pub size: f32,
    /// Tells it from the others.
    pub number: u32,
}

#[derive(Clone, Copy, Default, PartialEq, Serialize, Deserialize)]
enum Task {
    /// Stays about a place.
    #[default]
    Hold,
    /// Goes with the hero.
    Follow,
    /// Rides straight on over everybody.
    Charge,
}

#[derive(Clone, Copy, Default, Serialize, Deserialize)]
#[serde(default)]
pub struct Guard {
    id: u32,
    seed: u32,
    left: f32,
    task: Task,
    at: [f32; 2],
    yaw: f32,
    by: u32,
    team: u8,
    /// How much larger than others of his kind; a spirit is drawn with a glow.
    pub size: f32,
    pub spirit: bool,
}

#[derive(Clone, Default, Serialize, Deserialize)]
#[serde(default)]
pub struct Magic {
    pub heroes: [Hero; 2],
    pub zones: Vec<Zone>,
    pub guards: Vec<Guard>,
    pub champion: champion::Champion,
    /// Somebody may be out of sight by magic.
    veil: bool,
}

impl Magic {
    /// Whether `man` was called by `master`.
    pub(super) fn calls(&self, man: u32, master: u32) -> bool {
        self.guards.iter().any(|g| g.id == man && g.by == master)
    }
}

impl Sim {
    /// Which hero this unit is.
    pub(super) fn hero_of(&self, id: u32) -> Option<usize> {
        self.magic.heroes.iter().position(|h| h.id == id && id != NONE).filter(|_| self.units.get(id as usize).is_some_and(|u| u.kind == HERO))
    }

    fn rank_of(&self, id: u32, k: usize) -> f32 {
        self.hero_of(id).map_or(0.0, |h| self.magic.heroes[h].ranks[k] as f32)
    }

    /// What the player has learned.
    pub fn learn(&mut self, ranks: &[u8]) {
        let h = &mut self.magic.heroes[0];
        let full = h.mana >= h.most();
        for (k, r) in h.ranks.iter_mut().enumerate() {
            *r = ranks.get(k).copied().unwrap_or(0).min(3);
        }
        (h.ranks[WINGS], h.ranks[HEAL], h.ranks[HASTE]) = (1, 1, 1);
        h.mana = if full { h.most() } else { h.mana.min(h.most()) };
    }

    /// The hero's weapon with everything he has learned.
    pub(super) fn skilled(&self, h: usize, mut def: UnitDef, item: u8) -> UnitDef {
        let h = &self.magic.heroes[h];
        def.damage *= if item == 3 { 1.0 + 0.12 * h.ranks[EMBER] as f32 } else { 1.0 + 0.10 * h.ranks[STEEL] as f32 };
        if h.giant > 0.0 {
            def.damage *= 1.8;
            def.range *= if def.ranged { 1.0 } else { 1.7 };
            def.scale *= 1.7;
            def.tall *= 1.7;
        }
        def
    }

    pub(super) fn ember(&self) -> f32 {
        1.0 + 0.12 * self.rank_of(self.player.id, EMBER)
    }

    /// Part of the harm that reaches a unit. `aimed`: it came from someone.
    pub(super) fn ward(&mut self, i: usize, aimed: bool) -> f32 {
        if i as u32 == self.player.id && self.magic.heroes[0].soft && !aimed {
            return 0.0;
        }
        let dash = if self.dashing(i) { 2.0 } else { 1.0 };
        let Some(k) = self.hero_of(i as u32) else { return dash };
        let dodge = aimed && self.rand() < 0.12 * self.magic.heroes[k].ranks[EVADE] as f32;
        let h = &self.magic.heroes[k];
        if h.cheat || dodge || h.soft && !aimed { 0.0 } else { dash * if h.giant > 0.0 { 0.5 } else if h.winged && !self.shot { AIR_WARD } else { 1.0 } }
    }

    /// More harm to the weak and from behind, and fire on the blade.
    pub(super) fn sharpen(&mut self, i: usize, damage: f32, by: u32, from: bool) -> f32 {
        let Some(k) = self.hero_of(by).filter(|_| from && by != i as u32 && self.units[i].team != self.units[by as usize].team) else { return damage };
        let ranks = self.magic.heroes[k].ranks;
        if ranks[BRAND] > 0 && by == self.player.id && self.player.item == 0 {
            let u = &mut self.units[i];
            (u.burn, u.burnt_by, u.burn_harm) = (4.0, by, 9.0);
        }
        let (u, h) = (&self.units[i], &self.units[by as usize]);
        let (dx, dz) = (u.pos[0] - h.pos[0], u.pos[2] - h.pos[2]);
        let behind = dx * u.yaw.sin() + dz * u.yaw.cos() > 0.5 * dx.hypot(dz);
        let weak = u.hp < 0.35 * self.defs[u.team as usize][u.kind as usize].hp;
        damage * if ranks[EXECUTE] > 0 && weak { 2.0 } else { 1.0 } * if behind && ranks[STAB] > 0 { 2.0 } else { 1.0 }
    }

    /// Somebody was slain by `by`.
    pub(super) fn feast(&mut self, by: u32) {
        let Some(k) = self.hero_of(by) else { return };
        let h = &mut self.magic.heroes[k];
        let gain = (SPOILS * (1.0 + 0.5 * h.ranks[WELL] as f32)).min(h.fed);
        h.fed -= gain;
        h.mana = (h.mana + gain).min(h.most());
        if h.ranks[THIRST] > 0 {
            self.heal(by, 12.0);
        }
    }

    fn heal(&mut self, id: u32, hp: f32) {
        let u = self.units[id as usize];
        let most = if id == self.player.id { self.player_def(&u).hp } else { self.defs[u.team as usize][u.kind as usize].hp };
        let u = &mut self.units[id as usize];
        u.hp = (u.hp + hp).min(most);
    }

    /// The hero and after him his comrades around, each with the health Healing Light gives him in all.
    fn comrades(&self, id: u32) -> Vec<(u32, f32)> {
        let u = self.units[id as usize];
        let most = if id == self.player.id { self.player_def(&u).hp } else { self.defs[u.team as usize][HERO as usize].hp };
        let near = self.units.iter().enumerate().filter(|(j, o)| *j as u32 != id && o.alive && o.team == u.team && o.kind != BEAST && dist2(&o.pos, &u.pos) < HEALING[1] * HEALING[1]);
        std::iter::once((id, most * HEALING[2])).chain(near.map(|(j, o)| (j as u32, self.defs[o.team as usize][o.kind as usize].hp * HEALING[3]))).collect()
    }

    /// Once in every life he rises from the flames instead of dying.
    pub(super) fn reborn(&mut self, i: usize) -> bool {
        let Some(k) = self.hero_of(i as u32).filter(|k| self.magic.heroes[*k].ranks[PHOENIX] > 0 && !self.magic.heroes[*k].reborn) else { return false };
        (self.magic.heroes[k].reborn, self.magic.heroes[k].flames) = (true, true);
        true
    }

    /// A new life of the player.
    pub(super) fn fresh(&mut self) {
        self.magic.heroes[0].fresh();
    }

    /// Is this enemy out of his sight by magic: in or behind fog, or a hero who has left only his images?
    pub(super) fn veiled(&self, u: &Unit, j: usize) -> bool {
        if !self.magic.veil {
            return false;
        }
        let o = &self.units[j];
        let d = dist2(&u.pos, &o.pos);
        self.magic.heroes.iter().any(|h| h.id == j as u32 && h.unseen > 0.0)
            || d > 49.0 && self.magic.zones.iter().filter(|z| z.skill as usize == FOG).any(|z| {
                // The closest the line of sight comes to the middle of the fog.
                let (dx, dz) = (o.pos[0] - u.pos[0], o.pos[2] - u.pos[2]);
                let k = (((z.at[0] - u.pos[0]) * dx + (z.at[2] - u.pos[2]) * dz) / d).clamp(0.0, 1.0);
                dist2(&[u.pos[0] + dx * k, 0.0, u.pos[2] + dz * k], &z.at) < z.size * z.size
            })
    }

    /// Where a hero looks, at most this far; also the top of a wall he looks at.
    /// Where the player looks just now, as the skills find their aim.
    pub fn looked_at(&mut self, yaw: f32, pitch: f32) -> Option<[f32; 3]> {
        self.units.get(self.magic.heroes[0].id as usize)?;
        let kept = std::mem::replace(&mut self.magic.heroes[0].aim, [yaw, pitch]);
        let p = self.aimed(0, 75.0);
        self.magic.heroes[0].aim = kept;
        Some(p)
    }

    fn aimed(&self, h: usize, most: f32) -> [f32; 3] {
        let u = &self.units[self.magic.heroes[h].id as usize];
        let [yaw, pitch] = self.magic.heroes[h].aim;
        let d = [yaw.sin() * pitch.cos(), pitch.sin(), yaw.cos() * pitch.cos()];
        let eye = [u.pos[0], u.pos[1] + 2.4, u.pos[2]];
        let end = self.terrain.size - 3.0;
        let mut p = eye;
        for _ in 0..most as u32 {
            let q = [p[0] + d[0], p[1] + d[1], p[2] + d[2]];
            if q[0] < 3.0 || q[2] < 3.0 || q[0] > end || q[2] > end || q[1] < self.terrain.height(q[0], q[2]) || self.terrain.rock(q[0], q[2], q[1], 0.0) {
                break;
            }
            if !self.solid.is_empty() && self.solid.crossing(p, q).is_some() {
                let (x, z) = (q[0] + d[0] * 1.5, q[2] + d[2] * 1.5);
                let y = self.terrain.cover(x, z);
                if self.terrain.deck_at(x, z, y) != NONE {
                    return [x, y, z];
                }
                p = [p[0] - d[0], p[1], p[2] - d[2]];
                break;
            }
            p = q;
        }
        [p[0], self.terrain.floor(p[0], p[2], p[1] + 0.8), p[2]]
    }

    pub(super) fn foes(&self, team: u8, at: [f32; 3], r: f32) -> Vec<(f32, usize)> {
        let mut v = vec![];
        self.bodies(at[0], at[2], r, |j| {
            let o = &self.units[j];
            let l = gap(o, &self.shape(j), at[0], at[2]);
            if o.alive && o.team != team && l < r && (o.pos[1] - at[1]).abs() < 6.0 {
                v.push((l, j));
            }
        });
        v.sort_by(|a, b| a.0.total_cmp(&b.0));
        v
    }

    /// Foes around him, and around the ground below him if he is up on wings.
    fn reach(&self, team: u8, at: [f32; 3], low: [f32; 3], r: f32) -> Vec<(f32, usize)> {
        let mut v = self.foes(team, at, r);
        if at != low {
            let more: Vec<_> = self.foes(team, low, r).into_iter().filter(|e| v.iter().all(|f| f.1 != e.1)).collect();
            v.extend(more);
            v.sort_by(|a, b| a.0.total_cmp(&b.0));
        }
        v
    }

    /// Before all soldiers move: what the heroes do and what magic does to the field.
    pub(super) fn step_magic(&mut self) {
        if self.magic.heroes[0].id != self.player.id {
            (self.magic.heroes[0].id, self.magic.heroes[0].winged) = (self.player.id, false);
        }
        self.magic.heroes[0].aim = [self.player.input.yaw, self.player.input.pitch];
        if self.magic.heroes[0].cast != 0 && let Some(p) = self.magic.heroes[0].mark.take() && let Some(u) = self.units.get(self.player.id as usize) {
            let (x, y, z) = (p[0] - u.pos[0], p[1] - u.pos[1] - 2.4, p[2] - u.pos[2]);
            self.magic.heroes[0].aim = [x.atan2(z), y.atan2(x.hypot(z))];
        }
        self.step_guards();
        for h in 0..2 {
            self.step_hero(h);
        }
        self.step_zones();
        self.step_touch();
        self.magic.veil = self.magic.heroes.iter().any(|h| h.unseen > 0.0) || self.magic.zones.iter().any(|z| z.skill as usize == FOG);
    }

    fn step_hero(&mut self, h: usize) {
        let hero = &mut self.magic.heroes[h];
        let cast = std::mem::take(&mut hero.cast) as usize;
        let id = hero.id;
        if h == 0 && self.units.get(id as usize).is_some_and(|u| u.alive && u.kind == FLYER) {
            return self.step_flyer(cast == ACTIVES); // the wings are the last skill
        }
        if self.hero_of(id).is_none() || !self.units[id as usize].alive {
            return;
        }
        let u = self.units[id as usize];
        let mine = id == self.player.id;
        let hero = &mut self.magic.heroes[h];
        for w in &mut hero.wait {
            *w = (*w - DT).max(0.0);
        }
        hero.mana = (hero.mana + RETURN * DT).clamp(0.0, hero.most());
        hero.fed = (hero.fed + FEAST[0] * DT).min(FEAST[1]);
        (hero.giant, hero.unseen, hero.dash_wait) = (hero.giant - DT, hero.unseen - DT, hero.dash_wait - DT);
        if hero.cheat {
            hero.mana = hero.most();
        }
        let spent = hero.winged && u.chill > 0.0;
        if hero.soft && !hero.winged && (!mine || self.player.air <= 0.0) && hero.wait[ACTIVES - 1] < 0.2 {
            hero.soft = false;
        }
        if spent {
            self.fold(h);
        }
        let seated = mine && self.player.engine != 0 || u.ladder != 0;
        if let Some((k, (skill, wait, mana))) = cast.checked_sub(1).and_then(|c| Some((c, *ACTIVE.get(c)?))) {
            let hero = &self.magic.heroes[h];
            let paid = hero.mana >= mana || skill == WINGS && hero.winged;
            // On a giant or a tower he casts too. What moves him takes him off: from where he is, or first down to the ground.
            // On wings every skill but the leap, which needs ground under his feet.
            let free = !seated && u.chill <= 0.0 && (skill != LEAP || !hero.winged);
            let ready = hero.ranks[skill] > 0 && hero.wait[k] <= 0.0;
            let go = free && paid && ready;
            let rode = (self.units[id as usize], self.player.reins, self.player.command);
            let off = go && u.mount != 0 && matches!(skill, WINGS | LEAP | BLINK | CHARGE | GIANT);
            if off {
                self.step_off(id as usize, matches!(skill, BLINK | CHARGE | GIANT));
            }
            let done = go && self.conjure(h, skill);
            if off && !done {
                (self.units[id as usize], self.player.reins, self.player.command) = rode; // it came to nothing
            }
            if !done && mine && let Some(d) = &mut self.deeds {
                d.refused.push((skill as u8, if !free { deeds::HELD } else if !paid { deeds::POOR } else if !ready { deeds::EARLY } else { deeds::NOBODY }));
            }
            if done {
                self.flare(h);
                let hero = &mut self.magic.heroes[h];
                hero.wait[k] = if hero.cheat { 0.3 } else { wait };
                if !hero.cheat && !(skill == WINGS && !hero.winged) {
                    hero.mana = (hero.mana - mana).max(0.0);
                }
            }
        }
        self.magic.heroes[h].haste -= DT;
        if self.magic.heroes[h].healing > 0.0 {
            self.magic.heroes[h].healing -= DT;
            let share = DT / HEALING[0];
            let hp = self.comrades(id)[0].1;
            self.heal(id, hp * share);
        }
        if std::mem::take(&mut self.magic.heroes[h].flames) {
            self.tell(What::Skill, u.pos, PHOENIX as f32, 0.0);
            self.means = deeds::SPELL + PHOENIX as u8;
            self.burst(u.pos, 10.0, 160.0, u.team, id, Some([BURN, BURN_HARM]));
            self.means = deeds::BLOW;
        }
        if self.magic.heroes[h].leap > 0.0 {
            self.magic.heroes[h].leap += DT;
            let up = if mine { self.player.air > 0.05 } else { u.fly != 0.0 };
            if up || self.magic.heroes[h].leap < 0.3 {
                self.units[id as usize].shove = [u.yaw.sin() * 13.0, u.yaw.cos() * 13.0];
            } else {
                self.magic.heroes[h].leap = 0.0;
                self.units[id as usize].shove = [0.0; 2];
                let r = WAVE * 1.25;
                self.tell(What::Wave, u.pos, r, 1.0);
                self.means = deeds::SPELL + LEAP as u8;
                self.burst(u.pos, r, 320.0 * self.force(h), u.team, id, None);
                self.means = deeds::BLOW;
            }
        }
        if self.magic.heroes[h].winged {
            self.step_wings(h);
        }
    }

    /// Harm of what he does with his own strength.
    fn force(&self, h: usize) -> f32 {
        1.0 + 0.10 * self.magic.heroes[h].ranks[STEEL] as f32
    }

    /// Does what a skill says. False if there is nothing for it to do.
    fn conjure(&mut self, h: usize, skill: usize) -> bool {
        let id = self.magic.heroes[h].id;
        let u = self.units[id as usize];
        let (team, mine, [yaw, _]) = (u.team, id == self.player.id, self.magic.heroes[h].aim);
        // What needs ground works from the ground below one on wings.
        let low = if self.magic.heroes[h].winged { [u.pos[0], self.under(&u.pos), u.pos[2]] } else { u.pos };
        let ahead = |l: f32| [low[0] + yaw.sin() * l, low[1], low[2] + yaw.cos() * l];
        let mut told = u.pos;
        let zone = Zone { skill: skill as u8, team, by: id, at: u.pos, yaw, age: 0.0, left: 1.0, size: 1.0, number: 0 };
        let fire = 1.0 + 0.12 * self.magic.heroes[h].ranks[EMBER] as f32;
        match skill {
            LEAP => {
                self.magic.heroes[h].leap = DT;
                if mine {
                    (self.player.fall, self.player.horse) = (9.0, false);
                } else {
                    self.units[id as usize].fly = 9.0;
                }
            }
            SPLIT => self.lay(Zone { at: ahead(1.5), left: 12.0, size: 34.0, ..zone }),
            GIANT => {
                self.magic.heroes[h].giant = 15.0;
                self.heal(id, 0.5 * self.defs[team as usize][HERO as usize].hp);
            }
            BANNER => {
                told = self.aimed(h, 25.0);
                self.lay(Zone { at: told, left: 35.0, size: 5.0, ..zone });
                for k in 0..8 {
                    let a = yaw + k as f32 * std::f32::consts::TAU / 8.0;
                    self.summon(h, 4, [told[0] + a.sin() * 3.0, told[1], told[2] + a.cos() * 3.0], a, Task::Hold, 35.0, 1.0, 1.0, true);
                }
            }
            BOLT => return self.lightning(h, 170.0 * fire),
            NOVA => {
                told = low;
                for (_, j) in self.reach(team, u.pos, low, 14.0) {
                    let o = &mut self.units[j];
                    o.slow = 7.0;
                    if o.kind != BEAST {
                        (o.chill, o.strike) = (4.5, -1.0);
                    }
                    self.means = deeds::SPELL + NOVA as u8;
                    self.hurt(j, 30.0, Some([u.pos[0], self.units[j].pos[1], u.pos[2]]), id);
                    self.means = deeds::BLOW;
                }
            }
            RAIN => {
                told = self.aimed(h, 75.0);
                self.lay(Zone { at: told, left: 4.0, size: fire, ..zone });
            }
            TORNADO => {
                told = ahead(6.0);
                self.lay(Zone { at: told, left: 8.0, size: 8.0, ..zone });
            }
            ARCHERS => {
                let at = self.aimed(h, 60.0);
                told = at;
                let high = self.terrain.deck_at(at[0], at[2], at[1]) != NONE;
                for k in 0..8 {
                    let mut l = (k as f32 - 3.5) * 1.3;
                    let place = |l: f32| [at[0] + yaw.cos() * l, at[1], at[2] - yaw.sin() * l];
                    while high && l.abs() > 0.2 && self.terrain.deck_at(place(l)[0], place(l)[2], at[1]) == NONE {
                        l *= 0.6;
                    }
                    self.summon(h, 2, place(l), yaw, Task::Hold, 30.0, 1.0, 1.0, true);
                }
            }
            MIRE => {
                told = self.aimed(h, 50.0);
                self.lay(Zone { at: told, left: 14.0, size: 12.0, ..zone });
            }
            THORNS => {
                told = self.aimed(h, 22.0);
                self.lay(Zone { at: told, left: 18.0, size: 8.0, ..zone });
            }
            CHARGE => {
                for k in 0..10 {
                    let (l, back) = ((k % 5) as f32 * 2.4 - 4.8, 3.0 + (k / 5) as f32 * 3.4);
                    let p = [low[0] + yaw.cos() * l - yaw.sin() * back, low[1], low[2] - yaw.sin() * l - yaw.cos() * back];
                    let g = self.summon(h, RIDER, p, yaw, Task::Charge, 5.5, 1.0, 1.0, true);
                    self.units[g as usize].pass = 9.0;
                }
            }
            GUARDIAN => {
                told = ahead(4.0);
                // A wandering tree where the people have one, else the largest of their men.
                let tree = self.races[team as usize] == 1;
                self.summon(h, if tree { 5 } else { 6 }, told, yaw, Task::Follow, 40.0, if tree { 2.3 } else { 1.6 }, if tree { 6.0 } else { 4.0 }, false);
            }
            BLINK => {
                let mut p = u.pos;
                let winged = self.magic.heroes[h].winged;
                if winged {
                    // Through the air, where he looks, up to whatever bars the way.
                    let pitch = self.magic.heroes[h].aim[1];
                    let end = self.terrain.size - 3.0;
                    p = self.fly(&self.terrain, p, [yaw.sin() * pitch.cos() * 20.0, pitch.sin() * 20.0, yaw.cos() * pitch.cos() * 20.0]);
                    p = [p[0].clamp(3.0, end), p[1].max(self.under(&[p[0].clamp(3.0, end), p[1], p[2].clamp(3.0, end)]) + 0.4), p[2].clamp(3.0, end)];
                }
                for _ in 0..if winged { 0 } else { 20 } {
                    let (x, z) = (p[0] + yaw.sin(), p[2] + yaw.cos());
                    let y = self.terrain.floor(x, z, p[1] + 0.8);
                    if self.terrain.is_blocked(x, z) || (y - p[1]).abs() > 2.0 {
                        break;
                    }
                    p = [x, y, z];
                }
                if dist2(&p, &u.pos) < 16.0 {
                    return false;
                }
                let o = &mut self.units[id as usize];
                (o.pos, o.prev) = (p, p);
                self.tell(What::Skill, p, BLINK as f32, 1.0);
            }
            DRAIN => {
                let near: Vec<usize> = self.reach(team, u.pos, low, 15.0).into_iter().take(8).map(|e| e.1).collect();
                if near.is_empty() {
                    return false;
                }
                for j in near {
                    let p = self.units[j].pos;
                    self.tell(What::Bolt, [p[0], p[1] + 1.2, p[2]], 0.0, 1.0);
                    self.tell(What::Bolt, [u.pos[0], u.pos[1] + 1.6, u.pos[2]], 1.0, 1.0);
                    self.means = deeds::SPELL + DRAIN as u8;
                    self.hurt(j, 45.0, Some([u.pos[0], p[1], u.pos[2]]), id);
                    self.means = deeds::BLOW;
                    self.heal(id, 16.0);
                }
            }
            MIRROR => {
                self.magic.heroes[h].unseen = 6.0;
                for k in 0..3 {
                    let a = yaw + (k as f32 - 1.0) * 1.1;
                    self.summon(h, HERO, [low[0] + a.sin() * 2.4, low[1], low[2] + a.cos() * 2.4], yaw, Task::Follow, 14.0, 1.0, 0.5, true);
                }
            }
            FOG => {
                told = self.aimed(h, 60.0);
                self.lay(Zone { at: told, left: 18.0, size: 18.0, ..zone });
            }
            RAISE => {
                let dead: Vec<u32> = self.corpses.iter().copied().filter(|c| { let o = &self.units[*c as usize]; !o.alive && o.kind != BEAST && o.kind != HERO && dist2(&o.pos, &u.pos) < 400.0 }).take(12).collect();
                if dead.is_empty() {
                    return false;
                }
                for c in dead {
                    let o = self.units[c as usize];
                    self.bury(c);
                    self.summon(h, groups::named(o.kind), o.pos, o.yaw, Task::Follow, 35.0, 1.0, 0.8, false);
                    self.tell(What::Skill, o.pos, RAISE as f32, 1.0);
                }
            }
            HEAL => {
                self.magic.heroes[h].healing = HEALING[0];
                // Comrades are healed at once: they would walk out of its reach.
                for (n, (j, hp)) in self.comrades(id).into_iter().skip(1).enumerate() {
                    self.heal(j, hp);
                    if n < 12 {
                        self.tell(What::Skill, self.units[j as usize].pos, HEAL as f32, 1.0);
                    }
                }
            }
            HASTE => self.magic.heroes[h].haste = HASTY,
            WINGS if self.magic.heroes[h].winged => {
                self.fold(h);
                return true;
            }
            WINGS => {
                let hero = &mut self.magic.heroes[h];
                (hero.winged, hero.rise, hero.dash, hero.dash_wait) = (true, 9.0, 0.0, 0.3);
                if mine {
                    (self.player.horse, self.player.fall) = (false, 0.0);
                }
            }
            _ => return false,
        }
        self.tell(What::Skill, told, skill as f32, 0.0);
        true
    }

    /// Back on his feet.
    fn fold(&mut self, h: usize) {
        let hero = &mut self.magic.heroes[h];
        (hero.winged, hero.soft, hero.dash) = (false, true, 0.0);
        hero.wait[ACTIVES - 1] = ACTIVE[ACTIVES - 1].1;
        if h == 0 {
            self.player.fall = -0.1;
        }
        let at = self.units[self.magic.heroes[h].id as usize].pos;
        self.tell(What::Skill, at, WINGS as f32, 1.0);
    }

    fn lay(&mut self, z: Zone) {
        if self.magic.zones.len() >= 16 {
            self.magic.zones.remove(0);
        }
        let number = self.magic.zones.last().map_or(1, |l| l.number % 9999 + 1);
        self.magic.zones.push(Zone { number, ..z });
    }

    // --- wings ---------------------------------------------------------------------------------------------------
    /// The dash: an attack while he flies.
    fn step_wings(&mut self, h: usize) {
        let id = self.magic.heroes[h].id;
        let u = self.units[id as usize];
        let mut strike = std::mem::take(&mut self.magic.heroes[h].strike);
        if h == 0 {
            let input = &mut self.player.input;
            strike |= std::mem::take(&mut input.attack) > 0.0;
            (input.horse, input.ladder, input.reins, input.block) = (false, false, false, false);
        }
        let harm = DASH[2] * if u.kind == HERO { self.force(h) } else { 1.0 };
        let high = u.pos[1] - self.under(&u.pos) > SLAM_HEIGHT;
        let hero = &mut self.magic.heroes[h];
        if strike && hero.dash_wait <= 0.0 {
            (hero.dash, hero.dash_wait) = (DASH[0], if hero.cheat { 0.8 } else { DASH[3] });
            hero.dashed.clear();
            hero.high = high;
            self.tell(What::Skill, u.pos, WINGS as f32, 2.0);
        }
        if self.magic.heroes[h].dash > 0.0 {
            self.magic.heroes[h].dash -= DT;
            for (_, j) in self.foes(u.team, u.pos, 2.8) {
                if (self.units[j].pos[1] - u.pos[1]).abs() < 3.0 && !self.dashing(j) && !self.magic.heroes[h].dashed.contains(&(j as u32)) {
                    self.magic.heroes[h].dashed.push(j as u32);
                    self.means = deeds::SPELL + WINGS as u8;
                    self.hurt(j, harm, Some([u.pos[0], self.units[j].pos[1], u.pos[2]]), id);
                    self.means = deeds::BLOW;
                    // Thrown on, the way the dash goes.
                    let yaw = self.magic.heroes[h].aim[0];
                    self.fling(j, [u.pos[0] - 2.0 * yaw.sin(), u.pos[1], u.pos[2] - 2.0 * yaw.cos()], FLING);
                }
            }
        }
    }

    /// What one on wings would stand on there.
    pub(super) fn under(&self, p: &[f32; 3]) -> f32 {
        if self.solid.is_empty() { self.terrain.floor(p[0], p[2], p[1]) } else { self.solid.floor(&self.terrain, p[0], p[2], p[1] + STEP) }.max(self.terrain.height(p[0], p[2]))
    }

    /// Throws a man back from a place, `far` metres; one on wings less far, giants not at all.
    pub(super) fn fling(&mut self, j: usize, from: [f32; 3], far: f32) {
        if self.units[j].kind == BEAST || self.hero_of(j as u32).is_some_and(|k| self.magic.heroes[k].giant > 0.0) {
            return;
        }
        let (aloft, mine) = (self.aloft(j), j as u32 == self.player.id);
        let u = &mut self.units[j];
        let (dx, dz) = (u.pos[0] - from[0], u.pos[2] - from[2]);
        let v = far * if aloft { FLING_AIR } else { 1.0 } * SHOVE_DRAG / dx.hypot(dz).max(0.01);
        u.shove = [dx * v, dz * v];
        // A man on foot in the open also leaves the ground.
        if u.alive && !aloft && !mine && u.kind != FLYER && u.mount == 0 && u.ladder == 0 && u.deck == NONE {
            u.fly = TOSS;
        }
    }

    /// A dive or a dash pointed down has struck the ground at `at`: a small shock wave, whole harm, since he is on his feet again.
    pub(super) fn slam(&mut self, i: usize, at: [f32; 3], damage: f32) {
        let team = self.units[i].team;
        self.tell(What::Wave, at, SLAM, 1.0);
        let mut near = vec![];
        self.bodies(at[0], at[2], SLAM, |j| {
            let o = &self.units[j];
            if o.alive && o.team != team && (o.pos[1] - at[1]).abs() < 3.0 {
                near.push(j);
            }
        });
        self.means = deeds::SPELL + WINGS as u8;
        self.burst(at, SLAM, damage, team, i as u32, None);
        self.means = deeds::BLOW;
        for j in near {
            self.fling(j, at, FLING);
        }
    }

    /// A flyer killed in the air has come down.
    pub(super) fn crash(&mut self, i: usize) {
        let (at, team) = (self.units[i].pos, self.units[i].team);
        self.tell(What::Crash, at, FALL_ON[0], team as f32);
        let mut near = vec![];
        self.bodies(at[0], at[2], FALL_ON[0], |j| {
            let o = &self.units[j];
            if o.alive && (o.pos[1] - at[1]).abs() < 2.5 {
                near.push(j);
            }
        });
        for j in near {
            if self.units[j].team != team {
                self.hurt(j, FALL_ON[2], None, NONE);
            }
            self.fling(j, at, FALL_ON[1]);
        }
    }

    /// The player as a flyer: a jump or the key of the wings takes him up, the key brings him down.
    fn step_flyer(&mut self, key: bool) {
        let u = self.units[self.player.id as usize];
        let hero = &mut self.magic.heroes[0];
        hero.dash_wait -= DT;
        hero.wait[ACTIVES - 1] -= DT;
        if hero.soft && !hero.winged && self.player.air <= 0.0 && hero.wait[ACTIVES - 1] < 0.2 {
            hero.soft = false;
        }
        if hero.winged && (u.chill > 0.0 || key) {
            self.fold(0);
        } else if !hero.winged && (self.player.input.jump || key) && u.chill <= 0.0 && (u.mount == 0 || key) && u.ladder == 0 && self.player.engine == 0 {
            if u.mount != 0 {
                self.step_off(self.player.id as usize, false);
            }
            let hero = &mut self.magic.heroes[0];
            (hero.winged, hero.rise, hero.dash, hero.dash_wait) = (true, 9.0, 0.0, 0.2);
            (self.player.horse, self.player.fall) = (false, 0.0);
            self.tell(What::Skill, u.pos, WINGS as f32, 0.0);
        }
        if self.magic.heroes[0].winged {
            self.step_wings(0);
        }
    }

    /// Moves a hero or the player through the air: where he looks, there he flies; jump lifts him, crouch lets him sink fast. Swiftness doubles his pace. False if he has no wings.
    pub(super) fn soar(&mut self, h: usize, u: &mut Unit, input: &Input, speed: f32) -> bool {
        if !self.magic.heroes[h].winged {
            return false;
        }
        let low = u.pos[1] - self.under(&u.pos);
        let hero = &mut self.magic.heroes[h];
        let [yaw, pitch] = hero.aim;
        let (want, up) = if hero.dash > 0.0 {
            ([yaw.sin() * pitch.cos() * DASH[1], yaw.cos() * pitch.cos() * DASH[1]], pitch.sin() * DASH[1])
        } else {
            let v = speed * if input.run { 3.2 } else { 2.0 } * if hero.haste > 0.0 { 2.0 } else { 1.0 };
            let (sin, cos) = yaw.sin_cos();
            let ahead = input.walk[0] * sin + input.walk[1] * cos;
            let less = ahead * (1.0 - pitch.cos());
            // Looking level he keeps his height, although nobody holds his head quite still.
            let steep = if pitch.abs() < 0.10 { 0.0 } else { pitch.sin() };
            let up = steep * ahead * v + if input.jump { 11.0 } else { 0.0 } - if input.crouch { 20.0 } else { 0.0 };
            ([(input.walk[0] - sin * less) * v, (input.walk[1] - cos * less) * v], up.max(-1.5 - 2.6 * low.max(0.0)))
        };
        let k = if hero.dash > 0.0 { 1.0 } else { 6.0 * DT };
        // The player stays on the wing until he says otherwise; heroes led by the computer come down by themselves.
        let land = h != 0 && hero.dash <= 0.0 && !input.jump && hero.rise < 0.5 && low < 1.1 && (up < -0.5 || input.walk == [0.0; 2]);
        for a in 0..2 {
            u.vel[a] += (want[a] - u.vel[a]) * k;
        }
        hero.rise += (up - hero.rise) * k;
        let rise = hero.rise;
        let end = self.terrain.size - 3.0;
        let off = if self.magic.heroes[h].dash > 0.0 { [0.0; 3] } else { self.air_push(self.magic.heroes[h].id as usize, &u.pos) };
        u.pos = self.fly(&self.terrain, u.pos, [(u.vel[0] + u.shove[0] + off[0]) * DT, (rise + off[1]) * DT, (u.vel[1] + u.shove[1] + off[2]) * DT]);
        (u.pos[0], u.pos[2]) = (u.pos[0].clamp(3.0, end), u.pos[2].clamp(3.0, end));
        let floor = self.under(&u.pos);
        u.pos[1] = u.pos[1].max(floor + 0.4).min(self.terrain.height(u.pos[0], u.pos[2]) + HIGHEST);
        (u.shove, u.deck) = (u.shove.map(|s| if s.abs() < 0.05 { 0.0 } else { s * (1.0 - SHOVE_DRAG * DT) }), NONE);
        let hero = &self.magic.heroes[h];
        if hero.dash > 0.0 && hero.high && hero.aim[1] < -SLAM_PITCH && u.pos[1] - floor < 0.6 {
            // On his feet where he struck.
            let harm = DASH[2] * if u.kind == HERO { self.force(h) } else { 1.0 };
            u.pos[1] = floor;
            (u.vel, u.shove) = ([0.0; 2], [0.0; 2]);
            let i = hero.id as usize;
            self.fold(h);
            self.slam(i, u.pos, harm);
        } else if land {
            self.fold(h);
        }
        true
    }

    /// Moves one on wings by `v`, in short pieces and one axis after the other, so that he passes through nothing.
    pub(super) fn fly(&self, land: &Terrain, mut p: [f32; 3], v: [f32; 3]) -> [f32; 3] {
        let n = (v.iter().fold(0.0f32, |a, b| a.max(b.abs())) / 0.4).ceil().max(1.0);
        let mut stopped = [false; 3];
        for _ in 0..n as u32 {
            for a in [0, 2, 1] {
                let mut q = p;
                q[a] += v[a] / n;
                stopped[a] = stopped[a] || v[a] != 0.0 && self.bars(land, p, q, a);
                if !stopped[a] {
                    p = q;
                }
            }
        }
        p
    }

    /// Does rock, a hill side, a building or a shut gate stand between `p` and `q`, one short step along axis `a`?
    fn bars(&self, land: &Terrain, p: [f32; 3], q: [f32; 3], a: usize) -> bool {
        if land.rock(q[0], q[2], q[1], ROOM) && !land.rock(p[0], p[2], p[1], ROOM) {
            return true;
        }
        if a != 1 {
            let ground = |p: [f32; 3]| land.ground_at(p[0], p[2], p[1] + STEP);
            if ground(q) > q[1] + 1.2 && ground(q) > ground(p) + 0.01 {
                return true;
            }
            let (from, to) = (land.cell(p[0], p[2]) as u32, land.cell(q[0], q[2]) as u32);
            if from != to && self.gates.iter().zip(&land.works.gates).any(|(g, w)| g.hp > 0.0 && !g.open && w.cell == to && (-0.5..5.0).contains(&(q[1] - w.pos[1]))) {
                return true;
            }
        }
        if self.solid.is_empty() {
            return false;
        }
        let mut ahead = q;
        ahead[a] += 0.5 * (q[a] - p[a]).signum();
        let lift = |p: [f32; 3], h: f32| [p[0], p[1] + h, p[2]];
        if a == 1 {
            self.solid.crossing(lift(p, 1.0), lift(ahead, if q[1] > p[1] { ROOM } else { 1.0 })).is_some()
        } else {
            [0.7, 1.7].into_iter().any(|h| self.solid.crossing(lift(p, h), lift(ahead, h)).is_some())
        }
    }

    // --- the summoned --------------------------------------------------------------------------------------------
    #[allow(clippy::too_many_arguments)]
    fn summon(&mut self, h: usize, kind: u8, at: [f32; 3], yaw: f32, task: Task, time: f32, size: f32, health: f32, spirit: bool) -> u32 {
        let hero = &self.magic.heroes[h];
        let (by, voice) = (hero.id, hero.ranks[VOICE] as f32);
        let team = self.units[by as usize].team;
        if self.magic.guards.iter().filter(|g| g.team == team).count() >= MOST {
            let k = self.magic.guards.iter().position(|g| g.team == team).unwrap();
            let old = self.magic.guards.remove(k);
            self.vanish(&old);
        }
        let g = self.spawn(team, kind, at[0], at[2], 0.6);
        let y = self.terrain.floor(at[0], at[2], at[1] + 1.0);
        let deck = self.terrain.deck_at(at[0], at[2], y);
        let o = &mut self.units[g as usize];
        if deck != NONE || !self.terrain.is_blocked(at[0], at[2]) {
            (o.pos, o.deck) = ([at[0], y, at[2]], deck);
            o.prev = o.pos;
        }
        (o.yaw, o.prev_yaw) = (yaw, yaw);
        o.hp *= health * (1.0 + 0.2 * voice);
        let guard = Guard { id: g, seed: o.seed, left: time * (1.0 + 0.15 * voice), task, at: [at[0], at[2]], yaw, by, team, size, spirit };
        self.magic.guards.push(guard);
        g
    }

    /// Hides a body at once.
    fn bury(&mut self, id: u32) {
        let u = &mut self.units[id as usize];
        u.pos[1] -= 60.0;
        u.prev = u.pos;
    }

    /// One of the people is gone from the land, without a trace.
    pub(super) fn depart(&mut self, id: u32) {
        let u = &mut self.units[id as usize];
        (u.alive, u.hp, u.anim, u.anim_t, u.died) = (false, 0.0, ANIM_DEATH, 0.0, self.tick);
        self.corpses.push_back(id);
        self.bury(id);
    }

    fn vanish(&mut self, g: &Guard) {
        let Some(u) = self.units.get_mut(g.id as usize).filter(|u| u.alive && u.seed == g.seed) else { return };
        (u.alive, u.hp, u.anim, u.anim_t, u.died) = (false, 0.0, ANIM_DEATH, 0.0, self.tick);
        let at = u.pos;
        self.corpses.push_back(g.id);
        if g.spirit {
            self.bury(g.id);
        }
        self.tell(What::Skill, at, VOICE as f32, 1.0);
    }

    /// The summoned vanish when their time is over; riders run over whom they meet.
    fn step_guards(&mut self) {
        let mut all = std::mem::take(&mut self.magic.guards);
        all.retain_mut(|g| {
            g.left -= DT;
            let Some(u) = self.units.get(g.id as usize).filter(|u| u.alive && u.seed == g.seed).copied() else { return false };
            if g.left <= 0.0 {
                self.vanish(g);
                return false;
            }
            if g.task == Task::Charge && (self.tick + g.id) % 8 == 0 { // about once for everyone he meets
                for (_, j) in self.foes(g.team, u.pos, 1.5) {
                    self.means = deeds::SPELL + CHARGE as u8;
                    self.hurt(j, 55.0, Some([u.pos[0], self.units[j].pos[1], u.pos[2]]), g.by);
                    self.means = deeds::BLOW;
                }
            }
            true
        });
        self.magic.guards = all;
    }

    /// Where a summoned man goes; everyone else keeps his own way.
    pub(super) fn bidden(&self, i: usize, u: &Unit, want: [f32; 2]) -> [f32; 2] {
        if self.magic.guards.is_empty() || u.squad != NONE {
            return want;
        }
        let Some(g) = self.magic.guards.iter().find(|g| g.id == i as u32 && g.seed == u.seed) else { return want };
        let leader = self.units.get(g.by as usize).filter(|h| h.alive).map(|h| [h.pos[0], h.pos[2]]);
        let (at, near, far) = match g.task {
            Task::Charge => return [1.3 * g.yaw.sin(), 1.3 * g.yaw.cos()],
            Task::Hold => (g.at, 0.6, 13.0),
            Task::Follow => (leader.unwrap_or(g.at), 5.0, 35.0),
        };
        let (dx, dz) = (at[0] - u.pos[0], at[1] - u.pos[2]);
        let l = dx.hypot(dz);
        if l > if u.target == NONE { near } else { far } { [dx / l, dz / l] } else if u.target == NONE { [0.0; 2] } else { want }
    }

    /// The living summoned and their places.
    pub fn guards(&self) -> impl Iterator<Item = (&Unit, &Guard)> {
        self.magic.guards.iter().filter_map(|g| Some((self.units.get(g.id as usize).filter(|u| u.alive && u.seed == g.seed)?, g)))
    }

    /// How much larger than others of his kind he is drawn.
    pub fn swell(&self, i: usize, u: &Unit) -> f32 {
        if u.squad != NONE || self.magic.guards.is_empty() { 1.0 } else { self.magic.guards.iter().find(|g| g.id == i as u32 && g.seed == u.seed).map_or(1.0, |g| g.size) }
    }

    /// Is he a spirit?
    pub fn ghostly(&self, i: usize, u: &Unit) -> bool {
        u.squad == NONE && self.magic.guards.iter().any(|g| g.spirit && g.id == i as u32 && g.seed == u.seed)
    }

    // --- the field -----------------------------------------------------------------------------------------------
    fn step_zones(&mut self) {
        let mut all = std::mem::take(&mut self.magic.zones);
        for z in &mut all {
            let old = z.age;
            z.age += DT;
            z.left -= DT;
            let (sin, cos) = z.yaw.sin_cos();
            match z.skill as usize {
                MIRE => for (_, j) in self.foes(z.team, z.at, z.size) {
                    let o = &mut self.units[j];
                    if o.kind != BEAST && o.fly == 0.0 && o.deck == NONE && j as u32 != self.player.id {
                        o.vel = o.vel.map(|v| v * 0.6);
                        o.slow = o.slow.max(0.3);
                    }
                },
                THORNS => {
                    for (_, j) in self.foes(z.team, z.at, z.size + 3.0) {
                        let o = self.units[j];
                        let (dx, dz) = (o.pos[0] - z.at[0], o.pos[2] - z.at[2]);
                        let (along, across) = (dx * cos - dz * sin, dx * sin + dz * cos);
                        let thick = 0.8 + DEFS[o.kind as usize].wide * 0.6;
                        if o.kind == BEAST || along.abs() > z.size || across.abs() > thick {
                            continue; // beasts wade through
                        }
                        let k = thick * if across < 0.0 { -1.0 } else { 1.0 } - across;
                        let (x, y) = (o.pos[0] + sin * k, o.pos[2] + cos * k);
                        if !self.terrain.is_blocked(x, y) {
                            let o = &mut self.units[j];
                            (o.pos[0], o.pos[2]) = (x, y);
                            o.vel = o.vel.map(|v| v * 0.2);
                        }
                        if (self.tick + j as u32) % 15 == 0 {
                            self.means = deeds::SPELL + z.skill;
                            self.hurt(j, 9.0, None, z.by);
                            self.means = deeds::BLOW;
                        }
                    }
                    let mut stopped = vec![];
                    self.arrows.retain(|a| {
                        let side = |p: &[f32; 3]| (p[0] - z.at[0]) * sin + (p[2] - z.at[2]) * cos;
                        let along = (a.pos[0] - z.at[0]) * cos - (a.pos[2] - z.at[2]) * sin;
                        let hit = a.team != z.team && !a.fire && along.abs() < z.size && a.pos[1] < z.at[1] + 3.2 && side(&a.pos) * side(&a.prev) <= 0.0;
                        if hit {
                            stopped.push(a.pos);
                        }
                        !hit
                    });
                    for p in stopped {
                        self.tell(What::Block, p, 0.0, 0.0);
                    }
                }
                TORNADO => {
                    // It walks where its master looks.
                    if let Some(h) = self.hero_of(z.by).filter(|_| self.units[z.by as usize].alive) {
                        let to = self.aimed(h, 60.0);
                        z.yaw = turn(z.yaw, (to[0] - z.at[0]).atan2(to[2] - z.at[2]), 1.8 * DT);
                    }
                    let (x, y) = (z.at[0] + z.yaw.sin() * 6.0 * DT, z.at[2] + z.yaw.cos() * 6.0 * DT);
                    let end = self.terrain.size - 9.0;
                    z.at = [x.clamp(9.0, end), 0.0, y.clamp(9.0, end)];
                    z.at[1] = self.terrain.height(z.at[0], z.at[2]);
                    for (l, j) in self.foes(z.team, z.at, z.size) {
                        let o = &mut self.units[j];
                        if o.kind == BEAST || j as u32 == self.player.id || o.fly != 0.0 {
                            continue;
                        }
                        let (dx, dz) = (z.at[0] - o.pos[0], z.at[2] - o.pos[2]);
                        let d = dx.hypot(dz).max(0.5);
                        if l > 2.6 {
                            o.shove = [(dx * 7.0 + dz * 5.0) / d, (dz * 7.0 - dx * 5.0) / d];
                            (o.stun, o.strike) = (0.2, -1.0);
                        } else {
                            self.means = deeds::SPELL + z.skill;
                            self.hurt(j, 55.0, None, z.by);
                            self.means = deeds::BLOW;
                            let o = &mut self.units[j];
                            (o.fly, o.stun, o.strike) = (9.5, 1.8, -1.0);
                            o.shove = [(dz * 1.4 - dx) / d * 13.0, (-dx * 1.4 - dz) / d * 13.0];
                        }
                    }
                }
                SPLIT => {
                    // It runs ahead three metres at a time.
                    let reach = |t: f32| (t * 10.0).floor() * 3.0;
                    if reach(z.age) > reach(old) && reach(z.age) <= z.size {
                        let l = reach(z.age);
                        let (x, y) = (z.at[0] + sin * l, z.at[2] + cos * l);
                        let p = [x, self.terrain.floor(x, y, z.at[1] + 1.5), y];
                        self.tell(What::Skill, p, SPLIT as f32, 1.0);
                        self.means = deeds::SPELL + z.skill;
                        self.burst(p, 2.8, 105.0, z.team, z.by, None);
                        self.means = deeds::BLOW;
                        for (_, j) in self.foes(z.team, p, 2.8) {
                            if self.units[j].kind != BEAST && j as u32 != self.player.id {
                                self.units[j].fly = 6.0;
                            }
                        }
                    }
                    // Broken ground holds them up for a while.
                    let mid = [z.at[0] + sin * z.size * 0.5, z.at[1], z.at[2] + cos * z.size * 0.5];
                    for (_, j) in self.foes(z.team, mid, z.size * 0.5 + 2.0) {
                        let o = &mut self.units[j];
                        if ((o.pos[0] - z.at[0]) * cos - (o.pos[2] - z.at[2]) * sin).abs() < 2.4 {
                            o.slow = o.slow.max(0.3);
                        }
                    }
                }
                RAIN => if self.tick % 8 == 0 {
                    let (a, l) = (self.rand() * 6.283, 12.0 * self.rand().sqrt());
                    let pos = [z.at[0] + a.sin() * l - 14.0, z.at[1] + 48.0, z.at[2] + a.cos() * l];
                    self.arrows.push(Arrow { skill: z.skill + 1, flame: false, pos, prev: pos, vel: [11.0, -34.0, 0.0], team: z.team, damage: 150.0 * z.size, life: 4.0, look: 0, by: z.by, fire: true, blast: 5.5 * z.size, pierce: false, from: pos[1], through: 0, grade: 1 });
                },
                _ => {}
            }
        }
        all.retain(|z| z.left > 0.0);
        self.magic.zones = all;
    }

    /// Jumps from man to man. False if nobody is near enough.
    fn lightning(&mut self, h: usize, damage: f32) -> bool {
        let id = self.magic.heroes[h].id;
        let (u, yaw) = (self.units[id as usize], self.magic.heroes[h].aim[0]);
        let low = if self.magic.heroes[h].winged { [u.pos[0], self.under(&u.pos), u.pos[2]] } else { u.pos };
        let first = self.reach(u.team, u.pos, low, 45.0).into_iter().filter_map(|(l, j)| {
            let o = &self.units[j];
            let ahead = ((o.pos[0] - u.pos[0]) * yaw.sin() + (o.pos[2] - u.pos[2]) * yaw.cos()) / dist2(&o.pos, &u.pos).sqrt().max(0.1);
            (ahead > 0.8).then_some((l * (2.0 - ahead), j))
        }).min_by(|a, b| a.0.total_cmp(&b.0));
        let Some((_, mut j)) = first else { return false };
        let mut hit = vec![];
        self.tell(What::Skill, u.pos, BOLT as f32, 0.0);
        self.tell(What::Bolt, [u.pos[0], u.pos[1] + 2.2, u.pos[2]], 0.0, 0.0);
        self.shot = true;
        for n in 0..10 {
            hit.push(j);
            let p = self.units[j].pos;
            self.tell(What::Bolt, [p[0], p[1] + DEFS[self.units[j].kind as usize].tall * 0.6, p[2]], n as f32 + 1.0, 0.0);
            self.means = deeds::SPELL + BOLT as u8;
            self.hurt(j, damage * 0.94f32.powi(n), Some([p[0] - yaw.sin(), p[1], p[2] - yaw.cos()]), id);
            self.means = deeds::BLOW;
            let Some((_, next)) = self.foes(u.team, p, 11.0).into_iter().find(|(_, k)| !hit.contains(k)) else { break };
            j = next;
        }
        self.shot = false;
        true
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn hero(ranks: [u8; SKILL_COUNT]) -> Sim {
        let mut s = Sim::new(Terrain::generate(512.0, 7), [(230.0, 256.0), (300.0, 256.0)]);
        s.learn(&ranks);
        assert!(s.enter(HERO, 0));
        s.step();
        s
    }

    fn number(skill: usize) -> u8 {
        ACTIVE.iter().position(|a| a.0 == skill).unwrap() as u8 + 1
    }

    fn place(s: &Sim) -> [f32; 3] {
        s.units[s.player.id as usize].pos
    }

    /// Every active skill does what it says, and only for a hero who has learned it and has the mana.
    #[test]
    fn active_skills_work() {
        for (k, (skill, _, cost)) in ACTIVE.into_iter().enumerate() {
            for learned in [true, false] {
                if skill == WINGS || skill == HEAL || skill == HASTE {
                    continue; // every hero has them: below
                }
                let mut s = hero([learned as u8; SKILL_COUNT]);
                let p = place(&s);
                s.player.input.pitch = -0.35;
                s.player.input.yaw = 0.0;
                let foes: Vec<usize> = (0..12).map(|i| s.spawn(1, 0, p[0] + (i % 4) as f32 - 1.5, p[2] + 4.0 + (i / 4) as f32 * 1.5, 0.1) as usize).collect();
                for i in &foes {
                    s.units[*i].stun = 9.0;
                }
                if skill == RAISE {
                    for i in &foes[..6] {
                        s.hurt(*i, 900.0, None, NONE);
                    }
                }
                s.step();
                let mana = s.magic.heroes[0].mana;
                s.magic.heroes[0].cast = k as u8 + 1;
                s.step();
                assert_eq!(s.magic.heroes[0].wait[k] > 0.0, learned, "skill {skill}");
                let paid = mana - s.magic.heroes[0].mana;
                assert!((paid - if learned { cost } else { 0.0 }).abs() < 13.0, "skill {skill} took {paid}");
                let summoned = s.guards().count();
                let frozen = foes.iter().filter(|i| s.units[**i].chill > 0.0).count();
                let (tall, zone) = (s.player_def(&s.units[s.player.id as usize]).tall, s.magic.zones.iter().any(|z| z.skill as usize == skill));
                let unseen = s.veiled(&s.units[foes[0]], s.player.id as usize);
                for _ in 0..150 {
                    s.step();
                }
                let far = dist2(&place(&s), &p).sqrt();
                let harm: f32 = foes.iter().map(|i| 100.0 - s.units[*i].hp).sum();
                println!("skill {skill} learned {learned}: harm {harm}, frozen {frozen}, summoned {summoned}, moved {far:.1}");
                if learned {
                    assert!(match skill { NOVA => frozen == 12, BANNER | ARCHERS => summoned == 8, CHARGE => summoned == 10 && harm > 400.0, GUARDIAN => summoned == 1, MIRROR => summoned == 3 && unseen, RAISE => summoned == 6,
                        LEAP | BLINK => far > 3.0, GIANT => tall > 4.0, MIRE | THORNS | FOG => zone, _ => harm > 150.0 }, "skill {skill}: {harm}");
                }
            }
        }
    }

    /// Up in every cave, then dashes to all sides, along it and from outside: never inside the rock.
    #[test]
    fn flight_never_enters_rock() {
        let mut caves = 0;
        for id in ["L01", "L02", "L03", "L04"] {
            let m = crate::land::world::Map::load(id, 7);
            let s = Sim::new(m.terrain, m.bases);
            let t = s.terrain.clone();
            for v in &t.wild.caves {
                caves += 1;
                let clear = |p: [f32; 3], what: &str| assert!(!t.rock(p[0], p[2], p[1], ROOM) && p[1] >= t.height(p[0], p[2]) - 1.3, "{id} {what}: in rock at {p:?}");
                let start = [v.at.0, t.height(v.at.0, v.at.1) + 0.5, v.at.1];
                let up = s.fly(&t, start, [0.0, 40.0, 0.0]);
                clear(up, "up");
                assert!(up[1] < start[1] + crate::land::world::wild::VAULT, "{id}: through the vault to {up:?}");
                for k in 0..16 {
                    let (sin, cos) = (k as f32 * std::f32::consts::TAU / 16.0).sin_cos();
                    for rise in [0.0, 0.3, -0.3] {
                        // From the middle of the cave outwards, and from outside back towards it at several heights.
                        let far = [v.at.0 + sin * 45.0, 0.0, v.at.1 + cos * 45.0];
                        for h in [2.0, 6.0, 9.0, 14.0, 22.0] {
                            let mut p = [far[0], t.height(far[0], far[2]) + h, far[2]];
                            if t.rock(p[0], p[2], p[1], ROOM) {
                                continue;
                            }
                            for _ in 0..60 {
                                p = s.fly(&t, p, [-sin * 1.13, rise, -cos * 1.13]);
                                p[1] = p[1].max(t.ground_at(p[0], p[2], p[1] + STEP) + 0.4);
                                clear(p, "from outside");
                            }
                        }
                        let mut p = start;
                        for _ in 0..40 {
                            p = s.fly(&t, p, [sin * 1.13, rise, cos * 1.13]);
                            p[1] = p[1].max(t.ground_at(p[0], p[2], p[1] + STEP) + 0.4);
                            clear(p, "from inside");
                        }
                    }
                }
            }
        }
        assert!(caves > 0);
    }

    /// Two on wings harm each other only if one dashes; touch harms one on the ground.
    #[test]
    fn touch_harms_by_the_rules() {
        let mut s = hero([0; SKILL_COUNT]);
        let p = place(&s);
        let a = s.spawn(0, FLYER, p[0] + 40.0, p[2], 1.0) as usize;
        let b = s.spawn(1, FLYER, p[0] + 40.0, p[2], 1.0) as usize;
        let c = s.spawn(1, 0, p[0] + 40.0, p[2], 1.0) as usize;
        s.units[b].pos = s.units[a].pos;
        s.units[c].pos = s.units[a].pos;
        for i in [a, b, c] {
            (s.units[i].hp, s.units[i].guard) = (1000.0, 0.0);
        }
        s.bare = true;
        s.fine.rebuild(&s.units);
        s.tick = 0;
        s.step_touch();
        assert_eq!(s.units[b].hp, 1000.0, "two merely flying");
        assert!(s.units[c].hp < 1000.0 && s.units[a].hp == 1000.0, "the one on the ground is touched and touches nobody");
        s.units[a].pass = 0.5;
        s.step_touch();
        assert!(s.units[b].hp < 1000.0, "the dasher harms the flying one");
        let hp = s.units[b].hp;
        s.units[b].pass = 0.5;
        s.step_touch();
        assert_eq!(s.units[b].hp, hp, "both dashing");
    }

    /// Shots are doubled against one on wings, and his own harm to those on foot is halved.
    #[test]
    fn the_air_is_paid_for() {
        let mut s = hero([0; SKILL_COUNT]);
        let p = place(&s);
        let man = s.spawn(1, 0, p[0] + 40.0, p[2], 1.0) as usize;
        let bird = s.spawn(1, FLYER, p[0] + 44.0, p[2], 1.0) as usize;
        let mine = s.spawn(0, FLYER, p[0] + 48.0, p[2], 1.0) as usize;
        s.bare = true;
        let lost = |s: &mut Sim, i: usize, shot: bool, by: u32| {
            (s.units[i].hp, s.units[i].guard, s.shot) = (1000.0, 0.0, shot);
            let at = s.units[i].pos;
            s.hurt(i, 20.0, Some([at[0], at[1], at[2] - 1.0]), by);
            s.shot = false;
            (1000.0 - s.units[i].hp) / (1.0 - s.defs[s.units[i].team as usize][s.units[i].kind as usize].armour)
        };
        assert!((lost(&mut s, bird, true, NONE) - 2.0 * lost(&mut s, bird, false, NONE)).abs() < 0.1, "shots");
        let whole = lost(&mut s, man, false, NONE);
        assert!((lost(&mut s, man, true, NONE) - whole).abs() < 0.1, "shots at a man on foot are as ever");
        assert!((lost(&mut s, man, false, mine as u32) - 0.5 * whole).abs() < 0.1, "from the air");
        assert!((lost(&mut s, bird, false, mine as u32) - whole).abs() < 0.1, "both in the air");
    }

    /// A dash pointed down strikes the ground: a wave, whole harm, and he stands there.
    #[test]
    fn a_dash_downwards_slams() {
        let mut s = hero([0; SKILL_COUNT]);
        s.magic.heroes[0].cast = number(WINGS);
        for _ in 0..32 {
            s.player.input.jump = true;
            s.step();
        }
        let p = place(&s);
        let foes: Vec<usize> = (0..3).map(|k| s.spawn(1, 0, p[0] - 2.0 + 2.0 * k as f32, p[2] + 2.0, 0.1) as usize).collect();
        for i in &foes {
            (s.units[*i].stun, s.units[*i].hp, s.units[*i].guard) = (9.0, 1000.0, 0.0);
        }
        (s.player.input.yaw, s.player.input.pitch, s.player.input.attack) = (0.0, -1.4, 1.0);
        s.events.clear();
        for _ in 0..30 {
            s.step();
        }
        assert!(!s.magic.heroes[0].winged && s.player.air < 0.1, "on his feet");
        assert!(s.events.iter().any(|e| matches!(e.what, What::Wave) && e.a == SLAM));
        assert!(foes.iter().all(|i| s.units[*i].hp < 960.0), "hurt {:?}", foes.iter().map(|i| s.units[*i].hp).collect::<Vec<_>>());
    }

    /// A flyer killed in the air flies on, falls, and strikes those where he comes down.
    #[test]
    fn a_dead_flyer_falls() {
        let mut s = hero([0; SKILL_COUNT]);
        let p = place(&s);
        let bird = s.spawn(1, FLYER, p[0] + 40.0, p[2], 1.0) as usize;
        s.units[bird].pos[1] += 12.0;
        (s.units[bird].vel, s.units[bird].fly) = ([10.0, 0.0], 0.0);
        let from = s.units[bird].pos;
        s.hurt(bird, 1e6, None, NONE);
        // About where it will come down.
        let man = s.spawn(0, 0, from[0] + 16.0, from[2], 0.1) as usize;
        (s.units[man].stun, s.units[man].hp) = (9.0, 1000.0);
        s.step();
        assert!(s.units[bird].pos[1] > from[1] - 1.0 && s.units[bird].pos[0] > from[0] + 0.2, "not on the ground at once");
        for _ in 0..90 {
            s.step();
        }
        let at = s.units[bird].pos;
        assert!(at[0] - from[0] > 8.0 && at[1] - s.under(&at) < 0.1, "{from:?} {at:?}");
        assert!(s.units[man].hp < 1000.0, "struck {:?} {at:?}", s.units[man].pos);
    }

    /// Flyers of nobody against men: how they fare (printed, to weigh the rules).
    #[test]
    fn a_bot_flyer_is_useful() {
        let (mut dead, mut lost) = (0, 0);
        for seed in 0..4 {
            let mut s = Sim::new(Terrain::generate(512.0, 7 + seed), [(230.0, 256.0), (300.0, 256.0)]);
            let birds: Vec<usize> = (0..10).map(|k| s.spawn(0, FLYER, 240.0 + k as f32 * 2.0, 250.0, 1.0) as usize).collect();
            let men: Vec<usize> = (0..60).map(|k| s.spawn(1, if k % 4 == 0 { 2 } else { 0 }, 270.0 + (k / 12) as f32 * 2.0, 244.0 + (k % 12) as f32 * 2.0, 0.1) as usize).collect();
            for _ in 0..1800 {
                s.step();
            }
            dead += men.iter().filter(|i| !s.units[**i].alive).count();
            lost += birds.iter().filter(|i| !s.units[**i].alive).count();
        }
        println!("10 flyers against 60 men (15 bows), 60 s, four fields: men killed {dead} of 240, flyers lost {lost} of 40");
        assert!(dead > 20);
    }

    #[test]
    fn healing_light_mends() {
        let mut s = hero([0; SKILL_COUNT]);
        let p = place(&s);
        let (me, friend) = (s.player.id as usize, s.spawn(0, 0, p[0] + 3.0, p[2], 0.1) as usize);
        (s.units[me].hp, s.units[friend].hp) = (20.0, 20.0);
        s.units[friend].stun = 9.0;
        s.magic.heroes[0].cast = number(HEAL);
        for _ in 0..100 {
            s.step();
        }
        let full = s.player_def(&s.units[me]).hp;
        let gain = s.units[me].hp - 20.0;
        assert!((gain - 0.45 * full).abs() < 0.03 * full, "hero {gain} of {full}");
        let gain = s.units[friend].hp - 20.0;
        assert!((gain - 0.25 * s.defs[0][0].hp).abs() < 2.0, "comrade {gain}");
        assert!(s.magic.heroes[0].wait[number(HEAL) as usize - 1] > 10.0);
    }

    #[test]
    fn swiftness_doubles_the_pace() {
        let way = |cast: bool| {
            let mut s = hero([0; SKILL_COUNT]);
            let p = place(&s);
            if cast {
                s.magic.heroes[0].cast = number(HASTE);
            }
            s.player.input.walk = [0.0, 1.0];
            for _ in 0..60 {
                s.step();
            }
            dist2(&place(&s), &p).sqrt()
        };
        let (slow, fast) = (way(false), way(true));
        assert!((fast / slow - 2.0).abs() < 0.15, "{slow} and {fast}");
    }

    #[test]
    fn mana_is_the_limit() {
        let mut s = hero([1; SKILL_COUNT]);
        s.magic.heroes[0].mana = 10.0;
        s.magic.heroes[0].cast = number(GIANT);
        s.step();
        assert!(s.magic.heroes[0].giant <= 0.0, "too poor");
        for _ in 0..300 {
            s.step();
        }
        let mana = s.magic.heroes[0].mana;
        assert!((mana - 20.0).abs() < 0.5, "one per second: {mana}");
        let p = place(&s);
        let id = s.player.id;
        for _ in 0..30 {
            let i = s.spawn(1, 0, p[0] + 30.0, p[2], 1.0);
            s.hurt(i as usize, 900.0, None, id);
        }
        let gain = s.magic.heroes[0].mana - mana;
        assert!(gain > 5.0 && gain <= FEAST[1] + 0.1, "kills give a little: {gain}");
    }

    /// Up, over, a dash through enemies, and down again without harm.
    #[test]
    fn wings_carry_him() {
        let mut s = hero([0; SKILL_COUNT]);
        let id = s.player.id as usize;
        s.magic.heroes[0].cast = number(WINGS);
        for _ in 0..32 {
            s.player.input.jump = true;
            s.step();
        }
        let high = place(&s)[1] - s.terrain.height(place(&s)[0], place(&s)[2]);
        assert!(high > 8.0, "only {high} m up");
        let p = place(&s);
        let foe = s.spawn(1, 0, p[0], p[2] + 6.0, 0.1) as usize;
        s.units[foe].stun = 5.0;
        let q = s.units[foe].pos;
        (s.player.input.yaw, s.player.input.pitch) = ((q[0] - p[0]).atan2(q[2] - p[2]), ((q[1] - p[1]) / dist2(&p, &q).sqrt()).atan());
        s.player.input.attack = 1.0;
        s.step();
        let hp = s.units[id].hp;
        s.hurt(id, 50.0, Some([p[0], p[1], p[2] + 1.0]), NONE);
        assert!((hp - s.units[id].hp - 2.0 * AIR_WARD * 50.0 * (1.0 - s.defs[0][s.units[id].kind as usize].armour)).abs() < 8.0, "twice the harm during the dash: {hp} {}", s.units[id].hp);
        for _ in 0..30 {
            s.step();
        }
        assert!(s.units[foe].hp < 70.0, "the dash harms");
        for _ in 0..60 {
            s.player.input.jump = true;
            s.step();
        }
        s.units[foe].hp = 0.1;
        s.hurt(foe, 99.0, None, NONE);
        let hp = s.units[id].hp;
        if s.magic.heroes[0].winged { // or he has already landed by himself
            s.magic.heroes[0].cast = number(WINGS);
        }
        for _ in 0..200 {
            s.step();
        }
        assert!(!s.magic.heroes[0].winged && s.player.air <= 0.0 && s.units[id].hp >= hp, "lands softly: winged {}, air {}, hp {hp} {}", s.magic.heroes[0].winged, s.player.air, s.units[id].hp);
    }

    /// On the ground he stays on the wing until the key is pressed, and Swiftness carries him twice as far through the air.
    #[test]
    fn wings_stay_open_on_the_ground_and_swiftness_speeds_them() {
        let way = |kind: u8, haste: bool| {
            let mut s = hero([0; SKILL_COUNT]);
            let id = s.player.id as usize;
            s.units[id].kind = kind;
            s.magic.heroes[0].cast = number(WINGS);
            for _ in 0..150 {
                s.step(); // up, and down again with crouch
                s.player.input.crouch = true;
            }
            s.player.input.crouch = false;
            assert!(s.magic.heroes[0].winged, "kind {kind} folds his wings by himself");
            for _ in 0..40 {
                s.player.input.jump = true;
                s.step();
            }
            if haste {
                s.magic.heroes[0].cast = number(HASTE);
            }
            s.player.input.walk = [0.0, 1.0];
            let p = place(&s);
            for _ in 0..45 {
                s.step();
            }
            let q = place(&s);
            s.magic.heroes[0].cast = number(WINGS);
            s.step();
            assert!(!s.magic.heroes[0].winged, "kind {kind}: the key folds them");
            (p[0] - q[0]).hypot(p[2] - q[2])
        };
        let (slow, fast) = (way(HERO, false), way(HERO, true));
        println!("metres flown {slow:.1}, with swiftness {fast:.1}");
        assert!(slow > 5.0 && fast > 1.7 * slow);
        way(FLYER, false);
    }

    #[test]
    fn walls_and_mire_hold_them_up() {
        let run = |skill: usize| {
            let mut s = hero([1; SKILL_COUNT]);
            let p = place(&s);
            s.player.input.pitch = -0.2;
            s.player.input.yaw = 0.0;
            s.step();
            if skill != 99 {
                s.magic.heroes[0].cast = number(skill);
                s.step();
            }
            let at = s.magic.zones.first().map_or([p[0], p[1], p[2] + 12.0], |z| z.at);
            let foes: Vec<usize> = (0..6).map(|i| s.spawn(1, 0, at[0] + i as f32 - 2.5, at[2] + 3.0, 0.1) as usize).collect();
            for _ in 0..60 {
                s.step();
            }
            foes.iter().map(|i| at[2] + 3.0 - s.units[*i].pos[2]).sum::<f32>() / 6.0
        };
        let (free, mire, thorns) = (run(99), run(MIRE), run(THORNS));
        println!("metres walked: free {free:.1}, mire {mire:.1}, thorns {thorns:.1}");
        assert!(mire < 0.5 * free && thorns < 0.5 * free);
    }

    /// Nothing but the wings needs the player.
    #[test]
    fn a_bot_can_be_the_hero() {
        let mut s = Sim::new(Terrain::generate(512.0, 7), [(230.0, 256.0), (300.0, 256.0)]);
        let id = s.spawn(1, HERO, 300.0, 256.0, 1.0);
        let p = s.units[id as usize].pos;
        let foes: Vec<usize> = (0..8).map(|i| s.spawn(0, 0, p[0] + i as f32 - 4.0, p[2] + 8.0, 0.1) as usize).collect();
        (s.magic.heroes[1].id, s.magic.heroes[1].ranks, s.magic.heroes[1].aim) = (id, [1; SKILL_COUNT], [0.0, -0.2]);
        for skill in [NOVA, ARCHERS] {
            s.magic.heroes[1].cast = number(skill);
            s.step();
        }
        assert!(foes.iter().all(|i| s.units[*i].chill > 0.0) && s.guards().all(|(u, _)| u.team == 1) && s.guards().count() == 8);
    }

    #[test]
    fn passive_skills_work() {
        let mut s = hero([1; SKILL_COUNT]);
        let id = s.player.id as usize;
        assert_eq!(s.magic.heroes[0].most(), 130.0);
        s.hurt(id, 9000.0, None, NONE);
        assert!(s.units[id].alive && s.player.id == id as u32, "rises once");
        s.step();
        s.hurt(id, 9000.0, None, NONE);
        assert!(s.player.id == NONE, "but not twice");
        assert!(s.enter(0, 0));
        s.step();
        assert_eq!(s.rank_of(s.player.id, STEEL), 0.0, "a common soldier has none of it");
    }

    /// The summoned do not outlive a saved battle for ever, and their number is limited.
    #[test]
    fn summons_end() {
        let mut s = hero([3; SKILL_COUNT]);
        s.magic.heroes[0].cheat = true;
        for _ in 0..12 {
            s.magic.heroes[0].cast = number(ARCHERS);
            for _ in 0..12 {
                s.step();
            }
        }
        assert_eq!(s.guards().count(), MOST);
        let text = serde_json::to_string(&s.magic).unwrap();
        s.magic = serde_json::from_str(&text).unwrap();
        for _ in 0..1500 {
            s.step();
        }
        assert_eq!(s.guards().count(), 0);
        assert_eq!(s.units.iter().filter(|u| u.alive && u.team == 0).count(), 1);
    }

    #[test]
    fn cheats_work() {
        let mut s = hero([1; SKILL_COUNT]);
        s.magic.heroes[0].cheat = true;
        let id = s.player.id as usize;
        let hp = s.units[id].hp;
        s.hurt(id, 9000.0, None, NONE);
        assert_eq!(s.units[id].hp, hp);
        s.magic.heroes[0].cast = number(GIANT);
        s.player.input.attack = 1.0;
        s.step();
        let h = &s.magic.heroes[0];
        assert!(h.wait[2] > 0.0 && h.wait[2] <= 0.3 && h.mana == h.most() && s.units[id].cooldown <= 0.25);
        s.give_up();
        assert!(s.player.id == NONE, "he can still give up");
    }
}
