//! Battle simulation: fixed 30 Hz tick, no engine dependency.
use serde::{Deserialize, Serialize};
use crate::land::castle::{Flow, STEP};
use crate::land::world::{Terrain, wild::Climber};
use std::sync::{Arc, Mutex};
use std::sync::mpsc::{Receiver, Sender, channel};

pub mod deeds;
pub mod exodus;
pub mod dials;
pub mod unit_table;
use dials::dial;
pub mod siege;
pub mod ember;
pub mod engines;
use engines::{Engine, Stone};
pub mod eyes;
mod lamps;
mod last_stand;
mod torches;
pub mod mind;
pub mod commanders;
mod footprint;
mod fist;
pub mod marshal;
pub mod brain;
#[cfg(test)]
mod brain_duel;
pub mod magic;
use mind::{Hole, Scheme};
use siege::{Breach, Ladder, Spot};

mod beasts;
mod tread;
pub mod champion;
mod airborne;
mod flyers;
pub mod probe;
mod combat;
mod flank;
mod front;
pub mod fire;
mod focus;
pub mod groups;
mod grid;
mod horse;
use grid::{Grid, Sides};
mod men;
#[cfg(test)]
mod night_tests;
#[cfg(test)]
mod forest_tests;
pub use men::crew;
mod people;
pub use people::civil;
mod player;
pub mod perch;
pub mod places;
mod rules;
mod save;
mod spare;
mod sight;
mod summon;
mod wreck;
mod scatter;
mod bands;
#[cfg(test)]
mod bridge_tests;
#[cfg(test)]
mod paladin_tests;
pub use summon::{MINION, SUMMONER, THROWER, CALL_WAIT, soldier, summoned};
pub mod mop;
mod bold;
mod field_engines;
#[cfg(test)]
mod crash_test;
#[cfg(test)]
mod tests;

pub const DT: f32 = 1.0 / 30.0;
const COARSE: f32 = 16.0;
const FINE: f32 = 2.0;
pub const NONE: u32 = u32::MAX;
const CORPSE_TICKS: u32 = 600;
const MAX_CORPSES: usize = 300;
const GRAVITY: f32 = 9.8;
const RESPAWN_TICKS: u32 = 150;
const SQUAD: usize = 12;
pub const FLAG_RADIUS: f32 = 12.0;
const CAPTURE_TIME: f32 = 8.0;
/// Points per second for each flag held.
const FLAG_POINTS: f32 = 0.4;
const GATE_HP: f32 = 3000.0;

/// The gates inside a castle are weaker, for no ram comes to them.
fn gate_hp(w: &crate::land::castle::Works, g: &crate::land::castle::Gate) -> f32 {
    let c = &w.castles[g.castle as usize];
    let out = (g.pos[0] - c.centre.0).hypot(g.pos[2] - c.centre.1) > c.half * 0.75;
    GATE_HP * if out { 1.0 } else { 0.4 }
}
/// Seconds the player needs to reload a bow and a crossbow. There is no limit of arrows.
const RELOAD: [f32; 2] = [0.8, 2.0];
/// The player's wounds close when he rests: seconds until it starts, and share of his health per second.
pub const REST: f32 = 4.0;
const HEALING: f32 = 0.06;
const HORSE_SPEED: f32 = 13.2; // as fast as the winged hero flies
/// How much higher a rider sits.
const SADDLE: f32 = 0.95;
/// The player's blows. A click this long before he is ready is kept; a blow this long after it still keeps the rhythm.
const BUFFER: f32 = 0.25;
const RHYTHM: f32 = 0.5;
/// Harm added to a blow in rhythm and to the third one, what a held blow let go at its best gives, what a hurried click keeps.
const CHAIN: [f32; 2] = [0.25, 1.0];
const PERFECT: f32 = 1.25;
const RASH: f32 = 0.85;
/// A shield raised this long before a blow lands parries it; it must have been down for a while.
const PARRY: f32 = 0.2;
const PARRY_REST: f32 = 0.4;
/// Share of a blow that a gate feels.
const GATE_HARM: f32 = 0.3;
/// Men this far above or below each other cannot touch.
const LEVEL: f32 = 1.8;
/// Weapons this long reach into a beast's basket.
const LONG_REACH: f32 = 2.5;

#[derive(Clone, Copy)]
pub struct UnitDef {
    pub hp: f32,
    pub armour: f32,
    pub speed: f32,
    pub damage: f32,
    pub interval: f32,
    pub range: f32,
    pub ranged: bool,
    pub block: f32,
    /// How much larger his model is drawn.
    pub scale: f32,
    /// Height, half width, and how far the body reaches ahead and behind, in metres.
    pub tall: f32,
    pub wide: f32,
    pub long: f32,
}

const fn d(hp: f32, armour: f32, speed: f32, damage: f32, interval: f32, range: f32, ranged: bool, block: f32, scale: f32) -> UnitDef {
    UnitDef { hp, armour, speed, damage, interval, range, ranged, block, scale, tall: MAN * scale, wide: 0.45 * scale, long: 0.0 }
}

/// Bodies that are not a man's: horse with rider, and beasts.
const fn body(def: UnitDef, tall: f32, wide: f32, long: f32) -> UnitDef {
    UnitDef { tall, wide, long, ..def }
}

const MAN: f32 = 1.8;
pub const RIDER: u8 = 7;
const FIRE_MAGE: u8 = 8;
const ICE_MAGE: u8 = 9;
/// The models of the beasts are seven men tall; on the field they are fifteen.
pub const GREAT: f32 = 15.0 / 7.0;
/// Elephant, great bear, giant spider.
pub const BEAST: u8 = 10;
/// Beasts: how long the swing of the head takes to land and in all, and how far it throws a man.
const SWEEP: [f32; 2] = [1.08, 2.4];
/// With the player at the reins: how much faster it goes when urged on, and how many seconds earlier it strikes again.
const TROT: f32 = 1.7;
const REINS: f32 = 2.0;
const THROW: f32 = 11.0;
/// Fire of a mage: radius, seconds, harm per second.
const MAGE_FIRE: [f32; 3] = [4.0, 4.0, 4.5];
/// In a crowd: men nearest a mage's fireball who take all of it, and what the others take.
const MAGE_FULL: usize = 1;
const MAGE_REST: f32 = 0.3;
/// Breath of ice, vines or fear: freezes up to the first distance, slows up to the second; seconds of both.
const CHILL: [f32; 4] = [12.0, 20.0, 3.0, 5.0];
/// The widest blast of a common soldier.
pub const SMALL: f32 = 4.0;
/// Radius of a paladin's shockwave.
const QUAKE: f32 = 3.0;

/// Speed of what he shoots.
fn missile(kind: u8) -> f32 {
    match LIKE[kind as usize % KINDS] { 3 => 66.0, THROWER => 18.0, SUMMONER => 30.0, FIRE_MAGE => 44.0, _ => 44.0 }
}

/// The hero (U12): the player, or one bot of the enemy.
pub const HERO: u8 = 11;
/// Radius of a fully charged shockwave, and of a fireball's blast.
const WAVE: f32 = 6.5;
const BLAST: f32 = 9.0;
/// Fire clings to whoever a fireball hits: seconds, and strength lost per second.
const BURN: f32 = 6.0;
const BURN_HARM: f32 = 8.4;
/// The player's arrows: harm against those of the soldiers, and what a hit on the head multiplies it by.
const PLAYER_ARROW: f32 = 1.5;
const HEADSHOT: f32 = 5.0;

/// The hero's arms: 0 sword, 1 bow, 2 hammer, 3 fireball.
pub fn hero_arms(def: UnitDef, item: u8) -> UnitDef {
    let (damage, interval, range, ranged) = [(50.0, 0.9, 2.5, false), (42.0, 1.0, 100.0, true), (110.0, 1.5, 2.2, false), (255.0, 2.0, 60.0, true)][item as usize % 4];
    UnitDef { damage, interval, range, ranged, ..def }
}

pub const FLYER: u8 = 13;
pub const PEASANT: u8 = 14;
pub const PALADIN: u8 = 6;
pub const BIG_PALADIN: f32 = 1.5;
pub const WOMAN: u8 = 15;

/// What the player as a peasant does: 0 quick fists, 1 the hoe.
pub fn folk_arms(def: UnitDef, item: u8) -> UnitDef {
    let (damage, interval, range) = if item == 1 { (24.0, 1.5, 2.6) } else { (11.0, 0.55, 1.6) };
    UnitDef { damage, interval, range, ..def }
}

/// The kinds and their numbers (SPEC section 5) are in data/units/*.toml, see scripts/units.py.
pub use unit_table::{DEFS, KINDS, LIKE};
pub const MOUNTED: u8 = 16;
pub const PIKEMAN: u8 = 17;
/// A pike stops a rider this far off, so fast, and then: seconds he is dazed, harm against a blow of the pike.
const PIKE: [f32; 4] = [3.4, 5.0, 1.3, 2.5];
/// A pikeman alone with an enemy within this reach, no shield beside him, does only this share of harm.
const CLOSE: [f32; 2] = [1.6, 0.55];
/// What a level of difficulty changes about the enemy.
pub struct Skill {
    /// Scatter of his arrows.
    scatter: f32,
    /// How much of a running man's way he aims ahead.
    lead: f32,
    /// How far he notices someone to fight hand to hand, and share of the bow's reach he uses.
    sight: f32,
    reach: f32,
    /// Seconds until he acts on an enemy he has just noticed; a third of it between two blows.
    react: f32,
    /// Share of his blows that miss.
    miss: f32,
    /// How often his shield is in the right place.
    guard: f32,
}

pub const SKILLS: [Skill; 5] = [
    Skill { scatter: 3.0, lead: 0.0, sight: 15.0, reach: 0.55, react: 1.3, miss: 0.35, guard: 0.4 },
    Skill { scatter: 1.8, lead: 0.6, sight: 22.0, reach: 0.8, react: 0.85, miss: 0.25, guard: 0.75 },
    Skill { scatter: 1.0, lead: 1.0, sight: 30.0, reach: 1.0, react: 0.55, miss: 0.16, guard: 1.0 },
    Skill { scatter: 0.55, lead: 1.0, sight: 42.0, reach: 1.15, react: 0.25, miss: 0.07, guard: 1.35 },
    Skill { scatter: 0.25, lead: 1.0, sight: 60.0, reach: 1.3, react: 0.05, miss: 0.0, guard: 1.7 },
];

/// SPEC section 6: 0 Human, 1 Elf, 2 Necropolis.
pub fn race(id: u32) -> [UnitDef; KINDS] {
    let (hp, speed, reach) = [(1.0, 1.0, 1.0), (0.85, 1.12, 1.2), (1.05, 0.88, 1.0)][id as usize % 3];
    let people = dials::PEOPLE + 2 * (id as usize % 3);
    let mut defs = DEFS.map(|u| UnitDef { hp: u.hp * hp * dial(people), damage: u.damage * dial(people + 1) * if u.ranged { dial(dials::SHOT_HARM) } else { 1.0 }, speed: u.speed * speed, range: if u.ranged { u.range * reach } else { u.range }, ..u });
    for (n, &k) in dials::UNITS.iter().enumerate() {
        defs[k].hp *= dial(dials::UNIT + 2 * n);
        defs[k].damage *= dial(dials::UNIT + 2 * n + 1);
    }
    if id % 3 == 0 {
        // The human paladin is a head and shoulders above the other peoples' great men.
        let d = &mut defs[PALADIN as usize];
        (d.scale, d.tall, d.wide, d.range) = (d.scale * BIG_PALADIN, d.tall * BIG_PALADIN, d.wide * BIG_PALADIN, d.range * BIG_PALADIN);
    }
    defs
}

pub const ANIM_IDLE: u8 = 0;
pub const ANIM_RUN: u8 = 1;
/// Several clips per state, picked at random or by hit direction. Order must match game/units/unit_library.gd.
pub const ANIM_ATTACK: u8 = 2; // 4 variants
pub const ANIM_HIT: u8 = 6; // front, head, left, right, back
pub const ANIM_KNOCKDOWN: u8 = 11;
pub const ANIM_DEATH: u8 = 12; // 4 variants
/// Work of the people by kind of the place: field, workshop, market, bench, tavern, well, chapel.
pub const ANIM_WORK: u8 = 18;
pub const ANIMS: usize = 25;
/// Only drawn: standing and running with the shield raised.
pub const ANIM_GUARD: u8 = 16;
/// Attack clips are baked so that the blow lands at this moment.
const CONTACT: f32 = 0.4;
const ATTACK_TIME: f32 = 1.05;
const KNOCKDOWN_TIME: f32 = 2.2;
/// Speed a man lands at without harm, m/s: about 28 m of free fall.
const SAFE_FALL: f32 = 27.0;
const STAGGER_TIME: f32 = 0.6;
/// How fast a shove dies out, 1/s. A shove of speed v carries a man v / SHOVE_DRAG metres. The stagger clips step at this pace.
const SHOVE_DRAG: f32 = 5.0;
/// Unarmoured damage of one blow that throws a man off his feet.
const KNOCKDOWN_DAMAGE: f32 = 65.0;

#[derive(Clone, Copy, Default, Serialize, Deserialize)]
#[serde(default)]
pub struct Unit {
    pub kind: u8,
    pub team: u8,
    pub alive: bool,
    pub anim: u8,
    pub pos: [f32; 3],
    pub prev: [f32; 3],
    pub yaw: f32,
    pub prev_yaw: f32,
    pub vel: [f32; 2],
    pub shove: [f32; 2], // speed given by blows, on top of walking
    pub hp: f32,
    pub flash: f32,
    pub anim_t: f32,
    pub cooldown: f32,
    strike: f32, // time until the started attack lands; negative = none
    stun: f32,     // cannot act while positive
    poise: f32,    // time until the next stagger is possible
    target: u32,
    died: u32,
    pub seed: u32,
    squad: u32,
    /// Wall top he stands on.
    pub deck: u32,
    /// Shooting place on the wall that he holds, as castle * 4096 + index.
    pub post: u32,
    /// Enemy on a wall whom he climbs after.
    hunt: u32,
    /// Way to an enemy close by whom he cannot get at from here.
    seek: [f32; 2],
    /// Seconds he still burns, and who set him on fire.
    pub burn: f32,
    burnt_by: u32,
    burn_harm: f32,
    /// Seconds he is still frozen (below 0: seconds until he can be frozen again), and slowed.
    pub chill: f32,
    pub slow: f32,
    /// Seconds he still runs from the hero.
    pub fear: f32,
    /// Seconds a rider goes straight on after a blow, before he turns.
    pass: f32,
    /// Seconds a horse has been at a gallop.
    pub gait: f32,
    /// Speed upwards of a man thrown into the air.
    pub fly: f32,
    /// Ladder he is on, from 1, and how far up.
    pub ladder: u32,
    pub rung: f32,
    /// Beast he rides on, from 1, and his place on its back.
    pub mount: u32,
    /// Place at a siege engine: its number from 1, times four, plus the place.
    pub crew: u32,
    pub seat: [f32; 2],
    /// His place in the group: metres to the side and ahead of the captain.
    place: [f32; 2],
    /// Seconds his shield is still raised.
    pub guard: f32,
    /// A captain's shot under way (1 arrow, 2 fireball), at whom, and seconds until his next fireball.
    arm: u8,
    /// Seconds he still has the bow in his hand.
    pub bow: f32,
    /// Seconds he still looks for a way round what he ran against.
    balk: f32,
    mark: u32,
    pub spell: f32,
    /// How the enemy's hero is drawn: 0 on foot, `ON_HORSE`, `WITH_WINGS`.
    pub look: u8,
    /// A summon: his summoner, that one's seed, and seconds he lasts while he never fights.
    lord: u32,
    lord_seed: u32,
    /// Seconds since that one fell.
    gone: f32,
    fade: f32,
    /// A summon going up a wall: where he comes down and how high he goes first (0: he is not climbing).
    #[serde(default)]
    pub climb: [f32; 4],
    /// Seconds he still heeds a missile coming down, and which way he runs from it.
    #[serde(default)]
    pub duck: f32,
    #[serde(default)]
    pub away: [f32; 2],
    /// Where he was at the last look whether he is stuck.
    anchor: [f32; 2],
}
pub const WITH_WINGS: u8 = 1;
pub const ON_HORSE: u8 = 2;

#[derive(Clone, Copy, Default, Serialize, Deserialize)]
#[serde(default)]
pub struct Arrow {
    pub pos: [f32; 3],
    pub prev: [f32; 3],
    pub vel: [f32; 3],
    pub team: u8,
    damage: f32,
    life: f32,
    by: u32,
    /// A fireball: bursts where it lands, this wide.
    pub fire: bool,
    /// Thrown by a skill: its number, from 1.
    skill: u8,
    /// A burning arrow, see fire.rs.
    pub flame: bool,
    blast: f32,
    /// Goes through half of the armour.
    pierce: bool,
    /// Whom it has already gone through, from 1, with the relic of piercing.
    through: u32,
    /// What it looks like: 0 arrow, 1 stone, 2 hammer, 3 bone, 4 a summoner's bolt.
    pub look: u8,
    /// Height it was shot from.
    from: f32,
    /// The player's: how well it was let go, see `Player::grade`.
    grade: u8,
}

/// Something that can be heard or shown. Meaning of `a` and `b` depends on the kind.
#[derive(Clone, Copy, PartialEq, Debug)]
pub enum What {
    Swing,      // a: unit kind
    Steel,      // a blow on heavy armour; a: kind of the victim plus harm / 200, b: his team plus the direction of the blow / TAU, the same for all hits
    Flesh,
    Block,
    Shoot,
    ArrowHit,
    ArrowMiss,
    Death,      // a: unit kind + 100 * team, b: seed
    Fall,
    Hurt,       // a: unit kind + 100 * team, b: seed
    Cry,        // a: -1 a squad gets new orders or charges, -2 the horn: a battle line forms; b: team
    PlayerHit,  // the player hurt someone; a: 1 if it killed, b: how well, see `Player::grade`
    PlayerHurt, // a: angle to the attacker, b: damage
    PlayerDied, // a: kind of the killer or -1
    Flag,       // a: flag, b: new owner or -1
    Kill,       // a: killer kind, b: victim kind + 100 * victim team
    Gate,       // a: gate, b: share of its strength left
    Wave,       // the hero's hammer hits the ground; a: radius
    Blast,      // a fireball bursts; a: radius, b: team
    Cast,       // a fireball is thrown; b: team
    Head,       // the player's arrow hit a head
    Chill,      // breath of ice, vines or fear; a: direction, b: team
    Sweep,      // a beast swings its head; a: direction, b: team
    Wall,       // a: piece of the castle, b: share of its strength left
    Ladder,     // a: 1 raised, 0 pushed over
    Engine,     // a: kind of siege engine, b: 1 released, 0 destroyed
    Crash,      // a stone lands; a: radius, b: team
    Skill,      // the hero uses a skill or rises again; a: its number in magic.rs, b: 1 for a second place of it, 2 for the dash
    Bolt,       // lightning goes on to this place; a: 0 at its start, b: 1 for a stream of life
    Order,      // a commander's new plan; a: number in mind.rs plus 100 times the flag, b: team
    Place,      // a place of places.rs changes hands; a: its number, b: new owner
    Champion,   // the enemy's hero; a: 0 appears, 1 falls, 2 returns, b: team
    Parry,      // the player parried a blow; pos: the attacker
    Summon,     // one summon appears; a: his number in the call, b: team
}

#[derive(Clone, Copy)]
pub struct Event {
    pub what: What,
    pub pos: [f32; 3],
    pub a: f32,
    pub b: f32,
}

#[derive(Default, Serialize, Deserialize)]
#[serde(default)]
pub struct Flag {
    pub pos: (f32, f32),
    pub owner: i8, // -1 nobody
    /// 1 = team 0 holds it fully, -1 = team 1.
    pub progress: f32,
    pub count: [u32; 2],
    #[serde(skip)]
    flow: Flow,
}

/// For saving: the way to it, which is large, is left out as in the file.
impl Clone for Flag {
    fn clone(&self) -> Self {
        Flag { flow: Flow::default(), ..*self }
    }
}

#[derive(Clone, Default, Serialize, Deserialize)]
#[serde(default)]
pub struct Gate {
    pub hp: f32,
    pub team: u8,
    /// Shown open: its own men are passing.
    pub open: bool,
}

#[derive(Clone, Default, Serialize, Deserialize)]
#[serde(default)]
struct Squad {
    team: u8,
    goal: usize,
    /// Side of the flag it strikes from: 0 front, 1 left, 2 right.
    wing: u8,
    /// Its task, see mind.rs, since which tick; a way of its own to go, from 1; the gate or breach it attacks or guards, from 1; more about the task.
    job: u8,
    since: u32,
    to: u32,
    entry: u32,
    what: u32,
    /// Has begun to storm a castle: nothing calls it back.
    bold: bool,
    /// Out of the castle against the engines.
    sally: bool,
    /// Made for a captain: men of all kinds.
    mixed: bool,
    /// The captain's number from 1, 0 for none; the nearest enemy, where the line faces, and its speed.
    lead: u32,
    foe: u32,
    face: (f32, f32),
    pace: f32,
    /// There is room for a line; the captain waits, and for how many ticks already.
    shape: bool,
    halt: bool,
    /// For how many half seconds there has been room and time to mount.
    calm: u32,
    wait: u32,
    /// Until these ticks they charge without order, are shot at, falter after the captain's fall.
    charge: u32,
    fire: u32,
    waver: u32,
    /// Until then they expect fire, magic or a beast. The shape of the group, see groups.rs, and whether it goes in two halves.
    magic: u32,
    form: u8,
    split: bool,
    /// Without a captain beside such as have one: small bands that roam.
    loose: bool,
    /// Part of a battle line, since which tick, and the captain's place in it, (0, 0) for none.
    line: bool,
    lined: u32,
    spot: (f32, f32),
    /// Since this tick the ranks hold in the clash, 0: they do not.
    press: u32,
    /// Riders on their way around the enemy's line: where to, until when, and not again before.
    ride: (f32, f32),
    ride_end: u32,
    rest: u32,
    /// Riders hunting open bowmen, see flank.rs: 0 no, 1 swinging round, 2 at them. Pikemen: where they cover their own and which way the line runs.
    stalk: u8,
    cover: (f32, f32),
    across: (f32, f32),
    /// The hero's order, see groups.rs, until this tick, and where he looked as he gave it.
    bid: u8,
    until: u32,
    mark: (f32, f32),
    /// The enemy's hero, from 1, when the bowmen are told to shoot at him wherever he goes.
    prey: u32,
    /// Its part in the battle, see front.rs.
    war: front::War,
}

/// How the squads of one side go about one flag: they march, form up out of reach and storm it together.
#[derive(Clone, Copy, Default, Serialize, Deserialize)]
#[serde(default)]
struct Front {
    stage: u8,
    /// Ticks since the stage began or, while forming, since the first men arrived.
    time: u32,
    /// Where they form up, and the direction to the flag.
    at: (f32, f32),
    face: (f32, f32),
    men: u32,
    /// Besiegers: how many they were when they stormed.
    hold: u32,
    /// And how many of each side had fallen by then.
    fell: [u32; 2],
}
const MARCH: u8 = 0;
const FORM: u8 = 1;
const STORM: u8 = 2;
/// Distance from the flag at which they form up.
const MUSTER: f32 = 46.0;

/// Conquest: flags give points, the dead return from a shared pool.
#[derive(Clone, Default, Serialize, Deserialize)]
#[serde(default)]
pub struct Match {
    /// Number of the fallen of both sides, and since which tick nobody has fallen.
    blood: (u32, u32),
    /// Ways round water and walls to where the hero wants them: to follow him, to charge. And where they lead.
    #[serde(skip)]
    roads: [Option<(Arc<Flow>, (f32, f32))>; 2],
    /// The enemy's hero, from 1, whom all bowmen near the player shoot at, and until when.
    prey: (u32, u32),
    pub flags: Vec<Flag>,
    pub score: [f32; 2],
    pub limit: f32,
    pub pool: [i32; 2],
    /// Fresh men that camps may still send to each side.
    gifts: [i32; 2],
    pub winner: i8, // -1 while fighting
    /// Soldiers of the larger side at the beginning.
    pub start: i32,
    pub by_score: bool,
    squads: Vec<Squad>,
    schemes: Vec<Scheme>,
    #[serde(default)]
    brains: Vec<brain::Brain>,
    eyes: Vec<eyes::Eyes>,
    /// By team, then flag.
    fronts: Vec<Front>,
    /// Rules, see `Sim::mode`.
    pub mode: u8,
    /// Seconds the match may last, 0 for no end.
    pub length: f32,
    /// Who has taken the other side's keep, and at which tick; see sim/mop.rs.
    pub taken: Option<(u8, u32)>,
    /// Since which tick both keeps have fallen, 0 if they have not.
    pub both: u32,
    queue: std::collections::VecDeque<(u32, u8, u8, u32)>, // tick, team, kind, squad
}

/// What the player's hands and feet do this tick.
#[derive(Clone, Copy, Default, Serialize, Deserialize)]
#[serde(default)]
pub struct Input {
    pub walk: [f32; 2], // world direction, length <= 1
    pub yaw: f32,
    pub pitch: f32,
    pub run: bool,
    pub crouch: bool,
    pub jump: bool,
    pub block: bool,
    /// Call or dismiss the ghost horse; take hold of a ladder, push it over, step on a beast or off.
    pub horse: bool,
    /// Set up a ladder.
    pub ladder: bool,
    /// Take the reins of the beast he rides on, or give them back.
    pub reins: bool,
    /// Strength of a blow or shot released since the last tick, 0 = none, 1 = full.
    pub attack: f32,
}

#[derive(Clone, Default, Serialize, Deserialize)]
#[serde(default)]
pub struct Player {
    pub id: u32, // NONE while dead
    pub input: Input,
    pub air: f32,
    pub fall: f32,
    power: f32,
    combo: u8,
    /// A click that came a little early; an earlier one, which breaks the rhythm; the blows of the chain so far.
    queued: f32,
    rash: bool,
    pub chain: u8,
    /// Added to the blow under way, and what multiplies it.
    bonus: f32,
    mult: f32,
    /// Blows and shots let go.
    pub blows: u32,
    /// How well the blow that lands went: 0 weak, 1 good, 2 perfect or the third, 3 stopped, 4 head.
    grade: u8,
    /// Seconds the shield has been up, and until it may parry again.
    guard: f32,
    rest: f32,
    /// Whom he parried, and until which tick that one is open.
    parried: u32,
    open: u32,
    pub kills: u32,
    pub deaths: u32,
    /// He rides the ghost horse.
    pub horse: bool,
    /// He steers the beast he rides on.
    pub reins: bool,
    /// The beast that is his to command, from 1; it holds the pace he set also while he is in its lookout or a basket.
    pub command: u32,
    /// The pace of that beast: -1 back, 0 halt, 1 walk, 2 fast; and the pace key as it was.
    pub pace: i8,
    pub pace_key: i8,
    /// A blow of his beast or engine has been ordered.
    strike: bool,
    /// Siege engine he works, from 1.
    pub engine: u32,
    /// What the hero holds, see `hero_arms`.
    pub item: u8,
    /// Seconds until each of the hero's arms can be used again.
    pub wait: [f32; 4],
    /// Seconds without walking, fighting or wounds.
    pub calm: f32,
    /// Seconds the Ember of a gate still burns in his arms, see ember.rs.
    pub ember: f32,
}

/// Speed in water that is too deep to run.
const WADE: f32 = 0.25;

/// Is he up to his hips in water?
fn wades(terrain: &Terrain, p: &[f32; 3]) -> bool {
    p[1] < crate::land::world::WATER - 0.1 && terrain.wading(p[0], p[2])
}

/// Ways of riders and of beasts to the bases of the enemies of both teams and to every flag: they climb less or more than men.
/// Only for those that take part: the ways of a large map take long.
fn kin_ways(t: &Terrain, base: [(f32, f32); 2], flags: &[(f32, f32)], part: [bool; 2]) -> [Vec<Flow>; 2] {
    let goals: Vec<_> = [base[1], base[0]].into_iter().chain(flags.iter().copied()).collect();
    std::thread::scope(|s| {
        [Climber::Horse, Climber::Beast].map(|class| goals.iter().filter(|_| part[class as usize - 1]).map(|g| s.spawn(move || t.flow_for(class, *g, f32::MAX))).collect::<Vec<_>>()).map(|h| h.into_iter().map(|h| h.join().unwrap()).collect())
    })
}

/// Moves a unit by its walking speed plus what is left of the last shove. `free`: he may go over an edge. The height is left to the caller.
fn slide(u: &mut Unit, terrain: &Terrain, walk: [f32; 2], free: bool, shut: &[bool]) {
    // On a road all who walk or ride are quicker; the great beasts are not.
    let pace = if u.deck == NONE && u.kind != BEAST && terrain.on_road(u.pos[0], u.pos[2]) { crate::land::roads::ROAD_PACE } else { 1.0 };
    let v = [walk[0] * pace + u.shove[0], walk[1] * pace + u.shove[1]];
    if v == [0.0; 2] {
        if u.kind != BEAST {
            terrain.towers_push(&mut u.pos);
        }
        return;
    }
    let v = if wades(terrain, &u.pos) { v.map(|s| s * WADE) } else { v };
    let (nx, nz) = (u.pos[0] + v[0] * DT, u.pos[2] + v[1] * DT);
    // Whoever was pushed or fell into masonry walks out of it.
    if terrain.walled(u.pos[0], u.pos[2]) && !terrain.open_to(u.kind, u.pos[0], u.pos[2], u.pos[1], free, shut) && terrain.gate_at(u.pos[0], u.pos[2]) == crate::land::castle::NONE && !(nx < 1.0 || nz < 1.0 || nx > terrain.size - 1.0 || nz > terrain.size - 1.0) {
        (u.pos[0], u.pos[2]) = (nx, nz);
    } else if terrain.open_to(u.kind, nx, u.pos[2], u.pos[1], free, shut) {
        u.pos[0] = nx;
    }
    if terrain.open_to(u.kind, u.pos[0], nz, u.pos[1], free, shut) {
        u.pos[2] = nz;
    }
    if u.kind != BEAST {
        terrain.trunks_push(&mut u.pos); // giants break through the trees
        terrain.towers_push(&mut u.pos);
    }
    u.shove = u.shove.map(|s| if s.abs() < 0.05 { 0.0 } else { s * (1.0 - SHOVE_DRAG * DT) });
}

/// Feet follow the ground, and fall where there is none.
fn settle(u: &mut Unit, terrain: &Terrain) {
    let y = terrain.floor(u.pos[0], u.pos[2], u.pos[1]);
    if u.fly != 0.0 {
        u.pos[1] += u.fly * DT;
        u.fly -= GRAVITY * DT;
        if u.pos[1] > y {
            return;
        }
        u.fly = 0.0;
    }
    u.pos[1] = if y < u.pos[1] - 1.0 { u.pos[1] - 0.35 } else { y };
}

/// Can he shoot over, or walk straight to, that place? `real`: only the land counts, the buildings are looked at more closely elsewhere.
fn clear(terrain: &Terrain, a: &[f32; 3], b: &[f32; 3], def: &UnitDef, kind: u8, shut: &[bool], real: bool) -> bool {
    let (dx, dz) = (b[0] - a[0], b[2] - a[2]);
    let dist = dx.hypot(dz);
    if dist <= def.range && !def.ranged {
        return true;
    }
    if !def.ranged && terrain.works.castles.iter().any(|c| (c.centre.0 - a[0]).abs().max((c.centre.1 - a[2]).abs()) < c.half + 60.0) {
        // Walk there in thought, over stairs and walls.
        let (n, mut y) = ((dist / 0.5) as u32, a[1]);
        return (1..n).all(|i| {
            let s = i as f32 / n as f32;
            let (x, z) = (a[0] + dx * s, a[2] + dz * s);
            let ok = terrain.open_to(kind, x, z, y, false, shut);
            y = terrain.floor(x, z, y);
            ok
        }) && (y - b[1]).abs() < LEVEL;
    }
    let flight = dist / missile(kind);
    let n = (dist / if dist < 20.0 { 0.8 } else { 2.0 }) as u32; // close by, a gate must not be missed
    (1..n).all(|i| {
        let s = i as f32 / n as f32;
        let (x, z) = (a[0] + dx * s, a[2] + dz * s);
        if def.ranged {
            // A hand's breadth to spare, or he shoots into the bank before his enemy for ever.
            (if real { terrain.height(x, z) } else { terrain.cover(x, z) }) + 0.35 < a[1] + 1.4 + (b[1] - a[1] - 0.4) * s + 0.5 * GRAVITY * if kind == FIRE_MAGE { FLOAT } else { 1.0 } * flight * flight * s * (1.0 - s)
        } else {
            !terrain.shut_for(kind, x, z)
        }
    })
}

/// Share of its weight that a fireball feels.
const FLOAT: f32 = 0.45;

/// Distance from a place to the middle of a body, as if it were a man's: how far a blow has to reach.
fn gap(o: &Unit, def: &UnitDef, x: f32, z: f32) -> f32 {
    let (dx, dz) = (x - o.pos[0], z - o.pos[2]);
    let d = if def.long == 0.0 { dx.hypot(dz) } else {
        let (sin, cos) = o.yaw.sin_cos();
        let k = (dx * sin + dz * cos).clamp(-def.long, def.long);
        (dx - sin * k).hypot(dz - cos * k)
    };
    (d - (def.wide - 0.45)).max(0.0)
}

/// Can they touch each other, going by height? The taller one bends down, and is hit where he can be reached.
fn level(a: &Unit, b: &Unit) -> bool {
    // One in the basket of a beast hangs too high for short blades.
    let hung = |u: &Unit| u.mount != 0 && u.rung.abs() >= 2.0;
    if hung(a) || hung(b) {
        let low = if hung(b) { a } else { b };
        return DEFS[low.kind as usize % KINDS].range >= LONG_REACH && (a.pos[1] - b.pos[1]).abs() < LONG_REACH + 1.0;
    }
    level_at(a.pos[1], a.kind, b.pos[1], b.kind)
}

fn level_at(a: f32, a_kind: u8, b: f32, b_kind: u8) -> bool {
    let low = if a < b { a_kind } else { b_kind };
    (a - b).abs() < LEVEL + DEFS[low as usize % KINDS].tall - MAN
}

/// Harm done and enemies killed by team and kind of unit.
#[derive(Default)]
pub struct Tally {
    pub harm: [[f32; KINDS]; 2],
    pub kills: [[u32; KINDS]; 2],
}

pub struct Sim {
    /// Unit values per team, changed by its race.
    pub defs: [[UnitDef; KINDS]; 2],
    /// How good the enemy is, 1 to 5.
    pub level: u8,
    /// Rules of the next match, 1 to 6 as in SPEC section 7.
    pub mode: u8,
    /// The buildings as the player sees them.
    pub solid: Arc<crate::land::solid::Solid>,
    pub terrain: Arc<Terrain>,
    pub units: Vec<Unit>,
    pub arrows: Vec<Arrow>,
    pub base: [(f32, f32); 2],
    pub reinforce: bool,
    pub kills: [u32; 2],
    pub tick: u32,
    free: Vec<u32>,
    /// Living beasts, too large for the fine grid.
    beasts: Vec<u32>,
    /// How each giant moves, see tread.rs.
    tread: std::collections::BTreeMap<u32, tread::Tread>,
    corpses: std::collections::VecDeque<u32>,
    flow: [Arc<Flow>; 2],
    /// See `kin_ways`.
    kin: [Vec<Flow>; 2],
    flow_tx: Sender<(usize, Flow)>,
    flow_rx: Mutex<Receiver<(usize, Flow)>>,
    /// Way to the foot of each stairs.
    to_stairs: Vec<Flow>,
    /// Team that holds each castle, and who stands on its shooting places.
    owners: Vec<u8>,
    posts: Vec<Vec<u32>>,
    pub gates: Vec<Gate>,
    /// Strength of every piece of the castles, those that have just fallen, and the world without them.
    pub walls: Vec<f32>,
    falling: Vec<usize>,
    mending: Option<(u32, Mutex<Receiver<Box<Breach>>>)>,
    pub spots: Vec<Spot>,
    pub ladders: Vec<Ladder>,
    pub engines: Vec<Engine>,
    pub magic: magic::Magic,
    pub stones: Vec<Stone>,
    /// Tests: nobody runs from what falls.
    #[cfg(test)]
    pub calm: bool,
    /// Gates and breaches with the ways to them.
    holes: Vec<Hole>,
    /// Places all over each castle where its men wait.
    yards: Vec<Vec<(f32, f32)>>,
    /// The side without a castle, and the places around the enemy's one where its men wait.
    camps: Option<(u8, Vec<(f32, f32)>)>,
    /// Where the player's side begins when it starts before its base; used in the first second only.
    muster: Option<(f32, f32)>,
    /// Ways ordered by the commanders.
    ways: Vec<eyes::Way>,
    /// A gate has fallen, the ways must be weighed again.
    turned: bool,
    /// What each squad consists of.
    squad_kind: Vec<u8>,
    /// Raised shields stop nothing, to compare.
    #[cfg(test)]
    bare: bool,
    /// Specials in squads of their own kind, to compare.
    #[cfg(test)]
    clumped: bool,
    /// Who has men at him and how full the ground is, see front.rs.
    field: front::Field,
    /// The old way of fighting, to measure against.
    #[cfg(test)]
    plain: bool,
    /// The harm now being dealt comes from afar: arrows, bolts, fireballs, engines.
    shot: bool,
    /// Backs of the beasts by team: half width, height, half length, middle. Height 0: nobody rides on them.
    pub decks: [[f32; 4]; 2],
    /// The lookout on each side's beast: foot of its ladder x, z, middle of the platform x, z, its height, half its width.
    pub towers: [[f32; 6]; 2],
    /// Baskets hung low on a beast's sides: x (mirrored), z, height of the floor, half width. All zero without.
    pub baskets: [[f32; 4]; 2],
    mark: u64,
    /// Gates closed to each team.
    shut: [Vec<bool>; 2],
    fine: Grid,
    coarse: Sides,
    /// Room for the men as they will be after the tick.
    next: Vec<Unit>,
    /// Who stands low on each ladder, so that nobody else can begin.
    low: Vec<bool>,
    rng: u32,
    pub events: Vec<Event>,
    pub game: Option<Match>,
    pub places: Vec<places::Place>,
    /// The stone gates, see ember.rs.
    pub rings: Vec<ember::Gate>,
    /// Torches by night (torches.rs) and the last stands of both sides (last_stand.rs).
    pub torches: torches::Torches,
    pub spare: spare::Spare,
    pub stands: [last_stand::Stand; 2],
    /// The people of a side on their way out of the land.
    exodus: [exodus::Exodus; 2],
    /// Share of clear sight, see sight.rs.
    sight: f32,
    /// What burns on the field, see fire.rs.
    blaze: fire::Blaze,
    /// Arrows that have just stuck in the ground (place and flight), for the picture.
    pub stuck: Vec<[f32; 6]>,
    /// Darkness, clouds and lamps, see sight.rs.
    light: sight::Light,
    /// It rains, and the ground turns to mud.
    rain: bool,
    /// How strong the enemy's hero is, 1 as usual: health, speed, harm and sight, see `set_sides`.
    might: f32,
    /// Sides with the old commander; false gives a side `brain.rs`, which has not yet beaten it in duels.
    pub old_mind: [bool; 2],
    /// Sides that strike as one body, see fist.rs.
    pub fist: [bool; 2],
    /// Habits over the plans of a side, see marshal.rs.
    pub marshal: [Option<marshal::Habits>; 2],
    /// 0 Human, 1 Elf, 2 Necropolis.
    pub(crate) races: [u32; 2],
    pub player: Player,
    /// Where the time of a tick goes, only while a benchmark asks for it.
    pub probe: probe::Probe,
    /// Who did how much, only while the balance runner or the record of a battle asks for it.
    pub tally: Option<Box<Tally>>,
    /// Every death and the deeds of the player, only while a battle is recorded; see deeds.rs.
    pub deeds: Option<Box<deeds::Deeds>>,
    /// What does harm just now, a number of deeds.rs.
    means: u8,
}

const GIANT_CELL: f32 = 32.0;

struct Giants {
    n: usize,
    cells: Vec<Vec<u32>>,
}

impl Giants {
    fn at(&self, v: f32) -> usize {
        ((v / GIANT_CELL).max(0.0) as usize).min(self.n - 1)
    }

    fn near(&self, x: f32, z: f32) -> &[u32] {
        self.cells.get(self.at(z) * self.n + self.at(x)).map_or(&[], |c| c.as_slice())
    }
}

fn within(o: &Unit, x: f32, z: f32, r: f32) -> bool {
    let (dx, dz) = (o.pos[0] - x, o.pos[2] - z);
    dx * dx + dz * dz < r * r
}

impl Sim {
    pub fn new(terrain: Terrain, base: [(f32, f32); 2]) -> Self {
        let (flow_tx, flow_rx) = channel();
        let flow = [Arc::new(terrain.flow_field(base[1], f32::MAX)), Arc::new(terrain.flow_field(base[0], f32::MAX))];
        let size = terrain.size;
        Sim {
            terrain: Arc::new(terrain),
            units: vec![],
            arrows: vec![],
            base,
            reinforce: false,
            kills: [0; 2],
            tick: 0,
            free: vec![],
            beasts: vec![],
            tread: Default::default(),
            corpses: Default::default(),
            flow,
            kin: Default::default(),
            flow_tx,
            flow_rx: Mutex::new(flow_rx),
            to_stairs: vec![],
            owners: vec![],
            posts: vec![],
            gates: vec![],
            walls: vec![],
            falling: vec![],
            mending: None,
            spots: vec![],
            ladders: vec![],
            engines: vec![],
            stones: vec![],
            holes: vec![],
            yards: vec![],
            camps: None,
            muster: None,
            ways: vec![],
            turned: false,
            magic: Default::default(),
            squad_kind: vec![],
            #[cfg(test)]
            clumped: false,
            field: Default::default(),
            #[cfg(test)]
            plain: false,
            #[cfg(test)]
            bare: false,
            shot: false,
            decks: [[0.0; 4]; 2],
            towers: [[0.0; 6]; 2],
            baskets: [[0.0; 4]; 2],
            mark: 0,
            shut: [vec![], vec![]],
            fine: Grid::new(size, FINE),
            coarse: Sides::new(size),
            next: vec![],
            low: vec![],
            rng: 0x1234_5678,
            events: vec![],
            game: None,
            places: vec![],
            rings: vec![],
            torches: Default::default(),
            spare: Default::default(),
            stands: Default::default(),
            exodus: Default::default(),
            sight: 1.0,
            light: Default::default(),
            rain: false,
            blaze: Default::default(),
            stuck: vec![],
            might: 1.0,
            old_mind: [true; 2],
            fist: [false; 2],
            marshal: [None; 2],
            races: [0; 2],
            #[cfg(test)]
            calm: false,
            defs: [DEFS; 2],
            solid: Default::default(),
            level: 3,
            mode: 1,
            player: Player { id: NONE, ..Default::default() },
            probe: Default::default(),
            tally: None,
            deeds: None,
            means: deeds::BLOW,
        }
    }

    /// Gives the castles to their teams and closes the gates.
    pub fn hold(&mut self, owners: &[u8]) {
        self.gates = self.terrain.works.gates.iter().map(|g| Gate { hp: gate_hp(&self.terrain.works, g), team: owners[g.castle as usize], open: false }).collect();
        self.weigh_gates();
        let w = &self.terrain.works;
        self.to_stairs = std::thread::scope(|s| {
            let t = &self.terrain;
            let hands: Vec<_> = w.ramps.chunks(w.ramps.len().div_ceil(8).max(1)).map(|c| s.spawn(move || c.iter().map(|r| t.flow_field(r.foot, 400.0)).collect::<Vec<_>>())).collect();
            hands.into_iter().flat_map(|h| h.join().unwrap()).collect()
        });
        self.owners = owners.to_vec();
        self.posts = w.castles.iter().map(|c| vec![NONE; c.posts.len()]).collect();
        self.shut = [0, 1].map(|t| self.gates.iter().map(|g| g.team != t).collect());
        self.build_siege();
        self.holes = mind::holes(&self.terrain, &[], self.base);
        self.yards = (0..owners.len()).map(|c| mind::yards(&self.terrain, c, 9)).collect();
        self.camps = self.pitch_camps();
        self.mark = self.land();
    }

    fn rand(&mut self) -> f32 {
        self.rng ^= self.rng << 13;
        self.rng ^= self.rng >> 17;
        self.rng ^= self.rng << 5;
        (self.rng >> 8) as f32 / (1u32 << 24) as f32
    }

    /// Spawns one unit near a point, on walkable ground.
    pub fn spawn(&mut self, team: u8, kind: u8, x: f32, z: f32, spread: f32) -> u32 {
        let (mut px, mut pz) = (x, z);
        let (x, z) = match self.terrain.works.castles.iter().find(|c| kind == BEAST && (c.centre.0 - x).abs().max((c.centre.1 - z).abs()) < c.half + 12.0) {
            // No gate is wide enough for a beast: it waits before the castle.
            Some(c) => (c.centre.0 + c.turn.0 * (c.half + 48.0), c.centre.1 + c.turn.1 * (c.half + 48.0)),
            None => (x, z),
        };
        let spread = if kind == BEAST { spread.max(2.0) * 2.0 } else { spread };
        for _ in 0..20 {
            px = x + (self.rand() - 0.5) * spread * 2.0;
            pz = z + (self.rand() - 0.5) * spread * 2.0;
            if !self.terrain.is_blocked(px, pz) && self.flow[team as usize].ground[self.terrain.cell(px, pz)] != 0 {
                break;
            }
        }
        let p = [px, self.terrain.height(px, pz), pz];
        let seed = (self.rand() * 1e6) as u32;
        let yaw = self.rand() * 6.28;
        let u = Unit {
            kind, team, alive: true, anim: ANIM_IDLE, pos: p, prev: p, yaw, prev_yaw: yaw, vel: [0.0; 2], shove: [0.0; 2],
            hp: self.defs[team as usize][kind as usize].hp, flash: 0.0, anim_t: seed as f32 * 0.01 % 2.0, cooldown: 0.0, strike: -1.0, stun: 0.0, poise: 0.0,
            target: NONE, died: 0, seed, squad: NONE, deck: NONE, post: NONE, hunt: NONE, seek: [0.0; 2], burnt_by: NONE, mark: NONE, ..Default::default()
        };
        match self.free.pop() {
            Some(i) => {
                self.units[i as usize] = u;
                i
            }
            None => {
                self.units.push(u);
                self.units.len() as u32 - 1
            }
        }
    }

    /// The own side always fights at the middle level.
    /// Races of both teams, and the strength of the enemy's hero. Call before `start`.
    pub fn set_sides(&mut self, races: [u32; 2], might: f32) {
        (self.races, self.might) = (races, might.clamp(0.25, 4.0));
        self.defs = races.map(race);
        let d = &mut self.defs[1][HERO as usize];
        (d.hp, d.speed) = (d.hp * self.might, d.speed * self.might);
    }

    fn skill(&self, team: u8) -> &'static Skill {
        &SKILLS[if team == 1 { self.level.clamp(1, 5) as usize - 1 } else { 2 }]
    }

    fn tell(&mut self, what: What, pos: [f32; 3], a: f32, b: f32) {
        self.events.push(Event { what, pos, a, b });
    }

    // --- match ---------------------------------------------------------------------------------------------------
    /// Sends part of each garrison's shooters to the free places on the wall nearest to the enemy.
    fn man_walls(&mut self) {
        let terrain = self.terrain.clone();
        let share = if self.owners.len() == 1 { 0.7 } else { 0.34 };
        for (c, castle) in terrain.works.castles.iter().enumerate().take(self.owners.len()) {
            let team = self.owners[c];
            let near = |p: &[f32; 3]| (p[0] - castle.centre.0).hypot(p[2] - castle.centre.1);
            for (k, id) in self.posts[c].iter_mut().enumerate() {
                let mine = (c * 4096 + k) as u32;
                if *id != NONE && self.units.get(*id as usize).is_none_or(|u| !u.alive || u.post != mine) {
                    *id = NONE;
                }
            }
            // The enemy is where most of his men near the castle are, else in front.
            let (mut at, mut n) = ((0.0, 0.0), 0.0f32);
            for u in self.units.iter().filter(|u| u.alive && u.team != team && near(&u.pos) < castle.half + 130.0) {
                at = (at.0 + u.pos[0], at.1 + u.pos[2]);
                n += 1.0;
            }
            let threat = if n > 0.0 { (at.0 / n, at.1 / n) } else { (castle.centre.0 + castle.turn.0 * 200.0, castle.centre.1 + castle.turn.1 * 200.0) };
            let far = |k: usize| (castle.posts[k].at.0 - threat.0).hypot(castle.posts[k].at.1 - threat.1);
            let shooter = |u: &Unit| u.alive && u.team == team && u.squad != NONE && u.kind != SUMMONER && DEFS[u.kind as usize].ranged;
            // The magic towers behind the walls are for fire mages, whose spells carry that far; the others stand on the walls while there is room.
            let strange = |k: usize, u: &Unit| if castle.posts[k].mage == (groups::named(u.kind) == FIRE_MAGE) { 0.0 } else { 70.0 };
            let all = self.units.iter().filter(|u| shooter(u)).count();
            let mut wanted = (all as f32 * share) as usize;
            if self.game.as_ref().is_some_and(|m| m.schemes.get(team as usize).is_some_and(|s| s.kind == mind::HUNT)) {
                // The battle is won: down from the walls and after them.
                for id in self.posts[c].iter_mut().filter(|id| **id != NONE) {
                    self.units[*id as usize].post = NONE;
                    *id = NONE;
                }
                continue;
            }
            wanted = wanted.saturating_sub(self.posts[c].iter().filter(|p| **p != NONE).count());
            // Who has found nothing to shoot at for 5 s goes along the wall to where he can.
            let mut idle = 8;
            for i in 0..self.units.len() {
                let u = self.units[i];
                if idle == 0 || !shooter(&u) || u.post == NONE || u.post as usize / 4096 != c || u.target != NONE || u.cooldown > -5.0 || { let p = castle.posts[u.post as usize % 4096].at; (p.0 - u.pos[0]).hypot(p.1 - u.pos[2]) > 3.0 } {
                    continue;
                }
                let foe = |p: (f32, f32)| self.coarse.nearest(1 - team as usize, p.0, p.1, 200.0, 1.0, |_, d| Some(d));
                let score = |k: usize| {
                    let p = castle.posts[k].at;
                    let j = foe(p);
                    let d = self.units.get(j as usize).map(|t| (t.pos[0] - p.0).hypot(t.pos[2] - p.1));
                    d.map(|d| d + strange(k, &u) + 0.3 * (p.0 - u.pos[0]).hypot(p.1 - u.pos[2]) + ((k * 37 + i * 11) % 24) as f32)
                };
                let best = (0..castle.posts.len()).filter(|k| *k % 3 == 0 || castle.posts[*k].mage).filter(|k| self.posts[c][*k] == NONE && castle.posts[*k].deck != NONE && !terrain.works.decks[castle.posts[*k].deck as usize].dead)
                    .filter_map(|k| score(k).map(|s| (s, k))).min_by(|a, b| a.0.total_cmp(&b.0));
                if let Some((_, k)) = best {
                    idle -= 1;
                    self.posts[c][u.post as usize % 4096] = NONE;
                    self.posts[c][k] = i as u32;
                    (self.units[i].post, self.units[i].cooldown) = ((c * 4096 + k) as u32, 0.0);
                }
            }
            // Fire mages choose first, the same share of them as of the bowmen.
            let mages: Vec<usize> = (0..self.units.len()).filter(|i| groups::named(self.units[*i].kind) == FIRE_MAGE && shooter(&self.units[*i])).collect();
            let up = mages.iter().filter(|i| self.units[**i].post != NONE).count();
            let first = ((mages.len() as f32 * share).ceil() as usize).saturating_sub(up);
            let free = mages.iter().copied().filter(|i| self.units[*i].post == NONE).take(first);
            let others = (0..self.units.len()).filter(|i| groups::named(self.units[*i].kind) != FIRE_MAGE);
            for i in free.chain(others).collect::<Vec<_>>() {
                let u = &self.units[i];
                if !shooter(u) || i as u32 == self.player.id || u.mount != 0 || near(&u.pos) > castle.half + 50.0 {
                    continue;
                }
                let (old, p) = (u.post, u.pos);
                if old != NONE || wanted == 0 {
                    continue;
                }
                let jitter = |k: usize| (k * 37 + i * 11) % 24;
                let best = (0..castle.posts.len()).filter(|k| self.posts[c][*k] == NONE && castle.posts[*k].deck != NONE && !terrain.works.decks[castle.posts[*k].deck as usize].dead)
                    .map(|k| (far(k) + strange(k, u) + jitter(k) as f32 + 0.25 * (castle.posts[k].at.0 - p[0]).hypot(castle.posts[k].at.1 - p[2]), k)).min_by(|a, b| a.0.total_cmp(&b.0));
                let Some((_, k)) = best else { break };
                wanted -= 1;
                self.posts[c][k] = i as u32;
                self.units[i].post = (c * 4096 + k) as u32;
            }
        }
    }

    /// Way to a wall top: to the stairs, up and along the wall.
    fn climb(&self, u: &Unit, deck: u32) -> [f32; 2] {
        let t = &self.terrain;
        if u.deck != NONE && t.along_wall(u.deck, u.deck).is_none() {
            if let Some(q) = t.along_wall(u.deck, deck) {
                let (dx, dz) = (q.0 - u.pos[0], q.1 - u.pos[2]);
                let l = dx.hypot(dz).max(0.05);
                return [dx / l, dz / l];
            }
        }
        let mut r = t.ramp_at(u.pos[0], u.pos[2], u.pos[1]);
        if r == NONE {
            r = t.stairs_to(&u.pos, deck);
            if r == NONE {
                return [0.0; 2];
            }
            if t.cell(u.pos[0], u.pos[2]) as u32 != t.works.ramps[r as usize].entry {
                return t.follow(&self.to_stairs[r as usize], &u.pos);
            }
        }
        t.works.ramps[r as usize].lead(&u.pos, true).unwrap_or([0.0; 2])
    }

    /// The nearest enemy on the walls of a castle he is in.
    fn prey(&self, u: &Unit) -> u32 {
        for (c, castle) in self.terrain.works.castles.iter().enumerate().take(self.owners.len()) {
            if self.owners[c] == u.team && (castle.centre.0 - u.pos[0]).abs().max((castle.centre.1 - u.pos[2]).abs()) < castle.half {
                // Up to those who came over the wall.
                let mut best = (45.0f32 * 45.0, NONE);
                self.coarse.each(u.pos[0], u.pos[2], 45.0, |j| {
                    let o = &self.units[j];
                    let d = dist2(&o.pos, &u.pos);
                    if o.alive && o.team != u.team && o.deck != NONE && d < best.0 {
                        best = (d, j as u32);
                    }
                });
                return best.1;
            }
            if self.owners[c] != u.team && (castle.centre.0 - u.pos[0]).abs().max((castle.centre.1 - u.pos[2]).abs()) < castle.half {
                let far = |j: &u32| dist2(&self.units[*j as usize].pos, &u.pos);
                return self.posts[c].iter().copied().filter(|j| *j != NONE && self.units[*j as usize].alive && self.units[*j as usize].deck != NONE).min_by(|a, b| far(a).total_cmp(&far(b))).unwrap_or(NONE);
            }
        }
        NONE
    }

    /// Closed enemy gate within reach.
    fn gate_near(&self, u: &Unit, reach: f32) -> Option<usize> {
        let w = &self.terrain.works;
        (0..self.gates.len()).find(|k| {
            let (g, c) = (&w.gates[*k], w.gates[*k].cell as usize);
            let (x, z) = ((c % self.terrain.n) as f32 * 4.0 + 2.0, (c / self.terrain.n) as f32 * 4.0 + 2.0);
            self.shut[u.team as usize][*k] && (u.pos[1] - g.pos[1]).abs() < LEVEL && (x - u.pos[0]).hypot(z - u.pos[2]) < reach + 2.2
        })
    }

    pub fn hurt_gate(&mut self, k: usize, damage: f32) {
        let g = &mut self.gates[k];
        if g.hp > 0.0 {
            g.hp = (g.hp - damage).max(0.0);
            if g.hp == 0.0 {
                self.shut.iter_mut().for_each(|s| s[k] = false);
                self.turned = true;
            }
            let (pos, left) = (self.terrain.works.gates[k].pos, g.hp / gate_hp(&self.terrain.works, &self.terrain.works.gates[k]));
            self.tell(What::Gate, pos, k as f32, left);
        }
    }

    // --- player --------------------------------------------------------------------------------------------------
    /// Push from bodies that stand too close. The lighter one gives way, and a horse is as long as it is.
    fn crowd(&self, i: usize, u: &Unit, r: f32) -> [f32; 2] {
        let mut push = [0.0f32; 2];
        let (long, sin, cos) = (DEFS[u.kind as usize].long, u.yaw.sin(), u.yaw.cos());
        self.fine.each_body(u.pos[0], u.pos[2], if long > 0.0 { r + 2.5 } else if r > 0.6 { r + 1.7 } else { r + 1.0 }, |o| {
            if o.id as usize == i || o.kind == BEAST || (o.y - u.pos[1]).abs() > LEVEL {
                return; // men walk between the legs of a beast
            }
            let (mut dx, mut dz) = (u.pos[0] - o.x, u.pos[2] - o.z);
            let other = &self.shape(o.id as usize);
            if long + other.long > 0.0 && dx * dx + dz * dz < 12.0 {
                // From the nearest points of their backs.
                let mut near = |s: f32, c: f32, l: f32| {
                    let k = (dx * s + dz * c).clamp(-l, l);
                    (dx, dz) = (dx - s * k, dz - c * k);
                };
                near(sin, cos, long);
                if other.long > 0.0 {
                    let (s, c) = self.units[o.id as usize].yaw.sin_cos();
                    near(s, c, other.long);
                }
            }
            let min = r + other.wide * 1.1;
            let d2 = dx * dx + dz * dz;
            if d2 < min * min {
                let l = d2.sqrt().max(0.05);
                let (a, b) = (r * r, other.wide * other.wide * 1.21);
                let f = (min - l) / min / l * (min * min).max(1.0) * if a == b { 1.0 } else { 2.0 * b / (a + b) };
                push[0] += dx * f;
                push[1] += dz * f;
            }
        });
        push
    }

    /// Walking direction from a place to a flag.
    pub fn way(&self, p: [f32; 3], flag: usize) -> (f32, f32) {
        let Some(f) = self.game.as_ref().and_then(|m| m.flags.get(flag)) else { return (0.0, 0.0) };
        match self.terrain.follow(&f.flow, &p) {
            [0.0, 0.0] => (f.pos.0 - p[0], f.pos.1 - p[2]),
            v => (v[0], v[1]),
        }
    }

    /// Everyone whose body may lie within `r` of a place, beasts too.
    fn bodies(&self, x: f32, z: f32, r: f32, mut f: impl FnMut(usize)) {
        self.fine.each_body(x, z, r + 0.8, |b| if b.kind != BEAST { f(b.id as usize) });
        for &j in &self.beasts {
            let o = &self.units[j as usize];
            if o.alive && within(o, x, z, r + 12.0 * GREAT) {
                f(j as usize);
            }
        }
    }

    /// The giants that a shot may meet this tick, by wide cells: asking all of them for every arrow is slow.
    fn giants_by_place(&self) -> Giants {
        let n = (self.terrain.size / GIANT_CELL) as usize + 1;
        let mut g = Giants { n, cells: vec![vec![]; if self.beasts.is_empty() { 0 } else { n * n }] };
        let reach = 12.0 * GREAT + 12.0;
        for &j in &self.beasts {
            let o = &self.units[j as usize];
            if o.alive {
                for z in g.at(o.pos[2] - reach)..=g.at(o.pos[2] + reach) {
                    for x in g.at(o.pos[0] - reach)..=g.at(o.pos[0] + reach) {
                        g.cells[z * n + x].push(j);
                    }
                }
            }
        }
        g
    }

    /// Living soldiers of each team near a point.
    pub fn around(&self, x: f32, z: f32, r: f32) -> [u32; 2] {
        self.coarse.around(x, z, r)
    }

    pub fn alive(&self) -> usize {
        self.units.iter().filter(|u| u.alive && soldier(u)).count()
    }

    /// A closed gate costs as much as a detour.
    fn tolls(&self) -> Vec<u32> {
        self.gates.iter().map(|g| if g.hp > 0.0 { 300 } else { 0 }).collect()
    }

    fn weigh_gates(&mut self) {
        let tolls = self.tolls();
        Arc::make_mut(&mut self.terrain).works.tolls = tolls;
    }

    /// The way of a unit to where his orders lead him, or else to the base of the enemy.
    fn path<'a>(&'a self, u: &Unit, aim: Option<((f32, f32), &'a Flow)>) -> &'a Flow {
        let common = &*self.flow[u.team as usize];
        match Climber::of(u.kind) {
            _ if aim.is_some() => aim.unwrap().1,
            Climber::Man => common,
            class => self.kin[class as usize - 1].get(u.team as usize).unwrap_or(common),
        }
    }

    /// Recomputes a team's flow field on a worker thread; it is swapped in when ready.
    pub fn retarget(&self, team: usize, goal: (f32, f32)) {
        let (t, tx) = (self.terrain.clone(), self.flow_tx.clone());
        std::thread::spawn(move || {
            let _ = tx.send((team, t.flow_field(goal, f32::MAX)));
        });
    }

    pub fn step(&mut self) {
        let (spent, from) = (self.probe.spent, std::time::Instant::now());
        self.tick += 1;
        if self.events.len() > 4000 {
            self.events.clear(); // nobody listens
        }
        while let Ok((team, f)) = self.flow_rx.get_mut().unwrap().try_recv() {
            self.flow[team] = Arc::new(f);
            self.kin = Default::default();
        }
        while let Some(&c) = self.corpses.front() {
            if self.corpses.len() <= MAX_CORPSES && self.tick - self.units[c as usize].died < CORPSE_TICKS {
                break;
            }
            self.corpses.pop_front();
            self.units[c as usize].kind = u8::MAX; // hidden, slot reusable
            // No squad goes on looking at him: what has no kind has no entry in `DEFS`.
            self.game.iter_mut().flat_map(|m| &mut m.squads).filter(|s| s.foe == c).for_each(|s| s.foe = NONE);
            self.free.push(c);
        }
        self.probe.start();
        self.fine.rebuild(&self.units);
        self.coarse.rebuild(&self.units, self.player.id);
        self.beasts = (0..self.units.len() as u32).filter(|i| self.units[*i as usize].alive && self.units[*i as usize].kind == BEAST).collect();
        if self.tick % sight::RELIGHT == 1 {
            self.relight();
        }
        self.count_field();
        self.probe.lap(probe::GRID);

        self.step_walls();
        let terrain = self.terrain.clone(); // only now: held any earlier, each change of the gates would copy the whole land
        self.probe.lap(probe::SIEGE);
        self.step_match();
        self.probe.lap(probe::MATCH);
        self.step_ladders();
        self.shot = true;
        self.step_engines();
        self.shot = false;
        self.step_champion();
        self.step_torches();
        self.step_stands();
        self.step_exodus();
        self.step_magic();
        self.step_summons();
        // Whoever takes a basket has it to himself at once.
        if let Some(u) = self.units.get(self.player.id as usize).filter(|u| u.beast().is_some() && u.rung.abs() >= 2.0) {
            self.man_baskets(u.mount - 1);
        }
        if self.tick % 60 == 1 {
            self.man_beasts();
            self.man_towers();
        }
        self.probe.lap(probe::SIEGE);
        self.step_beasts(&terrain);
        self.probe.lap(probe::BEASTS);
        self.step_ember();
        self.write_burns();
        let acts = self.think_all(&terrain);
        self.probe.lap(probe::MEN);
        let id = self.player.id as usize;
        if id < self.units.len() && self.wear(id) {
            self.step_player(id);
        }
        self.probe.lap(probe::PLAYER);
        self.carry_out(acts);
        self.probe.lap(probe::ACTS);
        self.step_fire();
        #[cfg(test)]
        let heed = !self.calm;
        #[cfg(not(test))]
        let heed = true;
        if heed {
            self.step_scatter();
        }
        self.step_arrows(&terrain);
        self.probe.lap(probe::ARROWS);
        self.tell_slow(spent, from);
    }
}

/// Spears are good against horses and beasts, pikes moderately against flyers too.
fn against(kind: u8, victim: u8) -> f32 {
    match (kind, victim) { (1, RIDER | BEAST) | (PIKEMAN, RIDER | MOUNTED | BEAST) => 2.0, (PIKEMAN, FLYER) => 1.5, _ => 1.0 }
}

/// How straight ahead of `u` a place lies, -1 behind to 1 in front.
fn ahead_of(u: &Unit, p: &[f32; 3]) -> f32 {
    let (dx, dz) = (p[0] - u.pos[0], p[2] - u.pos[2]);
    if dx.hypot(dz) < 0.3 { return 1.0 } // in one spot with him
    (dx * u.yaw.sin() + dz * u.yaw.cos()) / dx.hypot(dz).max(0.01)
}

/// A blow is given from the attacker's feet, an arrow from its last place in the air.
fn from_arrow(from: Option<[f32; 3]>, pos: [f32; 3]) -> bool {
    from.is_some_and(|f| f[1] - pos[1] > 0.3)
}

fn dist2(a: &[f32; 3], b: &[f32; 3]) -> f32 {
    (a[0] - b[0]).powi(2) + (a[2] - b[2]).powi(2)
}

pub fn angle_delta(a: f32, b: f32) -> f32 {
    use std::f32::consts::{PI, TAU};
    (b - a + PI).rem_euclid(TAU) - PI
}

fn turn(a: f32, b: f32, max: f32) -> f32 {
    a + angle_delta(a, b).clamp(-max, max)
}
