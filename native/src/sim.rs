//! Battle simulation: fixed 30 Hz tick, no engine dependency.
use serde::{Deserialize, Serialize};
use crate::castle::{Flow, STEP};
use crate::world::Terrain;
use std::sync::Arc;
use std::sync::mpsc::{Receiver, Sender, channel};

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
const GATE_HP: f32 = 1500.0;
/// Seconds the player needs to reload a bow and a crossbow. There is no limit of arrows.
const RELOAD: [f32; 2] = [0.8, 2.0];
/// The player's wounds close when he rests: seconds until it starts, and share of his health per second.
pub const REST: f32 = 4.0;
const HEALING: f32 = 0.06;
const HORSE_SPEED: f32 = 8.5;
/// How much higher a rider sits.
const SADDLE: f32 = 0.95;
/// Share of a blow that a gate feels.
const GATE_HARM: f32 = 0.3;
/// Men this far above or below each other cannot touch.
const LEVEL: f32 = 1.8;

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
    pub scale: f32,
}

const fn d(hp: f32, armour: f32, speed: f32, damage: f32, interval: f32, range: f32, ranged: bool, block: f32, scale: f32) -> UnitDef {
    UnitDef { hp, armour, speed, damage, interval, range, ranged, block, scale }
}

/// The hero (U12): only ever the player, never a bot.
pub const HERO: u8 = 11;
/// Radius of a fully charged shockwave, and of a fireball's blast.
const WAVE: f32 = 6.5;
const BLAST: f32 = 9.0;
/// Fire clings to whoever a fireball hits: seconds, and strength lost per second.
const BURN: f32 = 6.0;
const BURN_HARM: f32 = 14.0;
/// The player's arrows: harm against those of the soldiers, and what a hit on the head multiplies it by.
const PLAYER_ARROW: f32 = 1.5;
const HEADSHOT: f32 = 5.0;

/// The hero's arms: 0 sword, 1 bow, 2 hammer, 3 fireball.
pub fn hero_arms(def: UnitDef, item: u8) -> UnitDef {
    let (damage, interval, range, ranged) = [(50.0, 0.9, 2.5, false), (42.0, 1.0, 100.0, true), (110.0, 1.5, 2.2, false), (255.0, 2.0, 60.0, true)][item as usize % 4];
    UnitDef { damage, interval, range, ranged, ..def }
}

/// SPEC section 5, U01..U12. Magic, cleave, charge and riders come in stage 4.
pub const DEFS: [UnitDef; 12] = [
    d(100.0, 0.15, 4.0, 25.0, 1.0, 2.0, false, 0.1, 1.0),
    d(110.0, 0.25, 3.4, 28.0, 1.3, 3.2, false, 0.25, 1.0),
    d(70.0, 0.05, 4.0, 22.0, 1.8, 80.0, true, 0.0, 1.0),
    d(80.0, 0.10, 3.4, 45.0, 3.5, 110.0, true, 0.0, 1.0),
    d(180.0, 0.40, 3.2, 40.0, 1.3, 2.2, false, 0.25, 1.0),
    d(260.0, 0.50, 2.8, 65.0, 1.8, 2.6, false, 0.1, 1.12),
    d(380.0, 0.60, 2.4, 90.0, 2.6, 2.8, false, 0.1, 1.25),
    d(200.0, 0.25, 9.0, 35.0, 1.1, 2.5, false, 0.1, 1.0),
    d(60.0, 0.0, 3.6, 70.0, 3.5, 60.0, true, 0.0, 1.0),
    d(60.0, 0.0, 3.6, 20.0, 5.0, 20.0, true, 0.0, 1.0),
    d(2500.0, 0.30, 2.6, 80.0, 2.5, 4.0, false, 0.0, 2.2),
    d(220.0, 0.30, 4.4, 50.0, 0.9, 2.5, false, 0.0, 1.0),
];

/// What a level of difficulty changes about the enemy.
pub struct Skill {
    /// Scatter of his arrows.
    scatter: f32,
    /// How much of a running man's way he aims ahead.
    lead: f32,
    /// How far he notices someone to fight hand to hand, and share of the bow's reach he uses.
    sight: f32,
    reach: f32,
    /// Time between his blows.
    pace: f32,
    /// Share of his blows that miss.
    miss: f32,
    /// How often his shield is in the right place.
    guard: f32,
}

pub const SKILLS: [Skill; 5] = [
    Skill { scatter: 3.0, lead: 0.0, sight: 15.0, reach: 0.55, pace: 1.4, miss: 0.35, guard: 0.4 },
    Skill { scatter: 1.8, lead: 0.6, sight: 22.0, reach: 0.8, pace: 1.15, miss: 0.15, guard: 0.75 },
    Skill { scatter: 1.0, lead: 1.0, sight: 30.0, reach: 1.0, pace: 1.0, miss: 0.0, guard: 1.0 },
    Skill { scatter: 0.55, lead: 1.0, sight: 42.0, reach: 1.15, pace: 0.9, miss: 0.0, guard: 1.35 },
    Skill { scatter: 0.25, lead: 1.0, sight: 60.0, reach: 1.3, pace: 0.8, miss: 0.0, guard: 1.7 },
];

/// SPEC section 6: 0 Human, 1 Elf, 2 Necropolis.
pub fn race(id: u32) -> [UnitDef; 12] {
    let (hp, speed, reach) = [(1.0, 1.0, 1.0), (0.85, 1.12, 1.2), (1.05, 0.88, 1.0)][id as usize % 3];
    DEFS.map(|u| UnitDef { hp: u.hp * hp, speed: u.speed * speed, range: if u.ranged { u.range * reach } else { u.range }, ..u })
}

pub const ANIM_IDLE: u8 = 0;
pub const ANIM_RUN: u8 = 1;
/// Several clips per state, picked at random or by hit direction. Order must match game/units/unit_library.gd.
pub const ANIM_ATTACK: u8 = 2; // 4 variants
pub const ANIM_HIT: u8 = 6; // front, head, left, right, back
pub const ANIM_KNOCKDOWN: u8 = 11;
pub const ANIM_DEATH: u8 = 12; // 4 variants
pub const ANIMS: usize = 16;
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
}

#[derive(Clone, Copy, Default, Serialize, Deserialize)]
#[serde(default)]
pub struct Arrow {
    pub pos: [f32; 3],
    pub prev: [f32; 3],
    pub vel: [f32; 3],
    team: u8,
    damage: f32,
    life: f32,
    by: u32,
    /// A fireball: bursts where it lands.
    pub fire: bool,
}

/// Something that can be heard or shown. Meaning of `a` and `b` depends on the kind.
#[derive(Clone, Copy, PartialEq, Debug)]
pub enum What {
    Swing,      // a: unit kind
    Steel,      // a blow on heavy armour; a: kind of the victim, b: his team, the same for all hits
    Flesh,
    Block,
    Shoot,
    ArrowHit,
    ArrowMiss,
    Death,      // a: unit kind + 100 * team, b: seed
    Fall,
    Hurt,       // a: unit kind + 100 * team, b: seed
    Cry,        // a: -1, b: team; a squad gets new orders
    PlayerHit,  // the player hurt someone; a: 1 if it killed
    PlayerHurt, // a: angle to the attacker, b: damage
    PlayerDied, // a: kind of the killer or -1
    Flag,       // a: flag, b: new owner or -1
    Kill,       // a: killer kind, b: victim kind + 100 * victim team
    Gate,       // a: gate, b: share of its strength left
    Wave,       // the hero's hammer hits the ground; a: radius
    Blast,      // a fireball bursts; a: radius
    Cast,       // a fireball is thrown
    Head,       // the player's arrow hit a head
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

#[derive(Clone, Default, Serialize, Deserialize)]
#[serde(default)]
pub struct Gate {
    pub hp: f32,
    pub team: u8,
    /// Shown open: its own men are passing.
    pub open: bool,
}

#[derive(Default, Serialize, Deserialize)]
#[serde(default)]
struct Squad {
    team: u8,
    goal: usize,
}

/// How the squads of one side go about one flag: they march, form up out of reach, storm it together, and draw back if too few are left.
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
}
const MARCH: u8 = 0;
const FORM: u8 = 1;
const STORM: u8 = 2;
const DRAW_BACK: u8 = 3;
/// Distance from the flag at which they form up.
const MUSTER: f32 = 46.0;

/// Conquest: flags give points, the dead return from a shared pool.
#[derive(Default, Serialize, Deserialize)]
#[serde(default)]
pub struct Match {
    pub flags: Vec<Flag>,
    pub score: [f32; 2],
    pub limit: f32,
    pub pool: [i32; 2],
    pub winner: i8, // -1 while fighting
    pub by_score: bool,
    squads: Vec<Squad>,
    /// By team, then flag.
    fronts: Vec<Front>,
    /// Rules, see `Sim::mode`.
    pub mode: u8,
    /// Seconds the match may last, 0 for no end.
    pub length: f32,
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
    /// Call or dismiss the ghost horse.
    pub horse: bool,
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
    pub kills: u32,
    pub deaths: u32,
    /// He rides the ghost horse.
    pub horse: bool,
    /// What the hero holds, see `hero_arms`.
    pub item: u8,
    /// Seconds until each of the hero's arms can be used again.
    pub wait: [f32; 4],
    /// Seconds without walking, fighting or wounds.
    pub calm: f32,
}

/// Moves a unit by its walking speed plus what is left of the last shove. `free`: he may go over an edge. The height is left to the caller.
fn slide(u: &mut Unit, terrain: &Terrain, walk: [f32; 2], free: bool, shut: &[bool]) {
    let v = [walk[0] + u.shove[0], walk[1] + u.shove[1]];
    if v == [0.0; 2] {
        return;
    }
    let (nx, nz) = (u.pos[0] + v[0] * DT, u.pos[2] + v[1] * DT);
    if terrain.passable(nx, u.pos[2], u.pos[1], free, shut) {
        u.pos[0] = nx;
    }
    if terrain.passable(u.pos[0], nz, u.pos[1], free, shut) {
        u.pos[2] = nz;
    }
    terrain.trunks_push(&mut u.pos);
    u.shove = u.shove.map(|s| if s.abs() < 0.05 { 0.0 } else { s * (1.0 - SHOVE_DRAG * DT) });
}

/// Feet follow the ground, and fall where there is none.
fn settle(u: &mut Unit, terrain: &Terrain) {
    let y = terrain.floor(u.pos[0], u.pos[2], u.pos[1]);
    u.pos[1] = if y < u.pos[1] - 1.0 { u.pos[1] - 0.35 } else { y };
}

/// Can he shoot over, or walk straight to, that place?
fn clear(terrain: &Terrain, a: &[f32; 3], b: &[f32; 3], def: &UnitDef, shut: &[bool]) -> bool {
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
            let ok = terrain.passable(x, z, y, false, shut);
            y = terrain.floor(x, z, y);
            ok
        }) && (y - b[1]).abs() < LEVEL;
    }
    let flight = dist / if def.interval > 3.0 { 60.0 } else { 38.0 };
    let n = (dist / 2.0) as u32;
    (1..n).all(|i| {
        let s = i as f32 / n as f32;
        let (x, z) = (a[0] + dx * s, a[2] + dz * s);
        if def.ranged {
            terrain.cover(x, z) < a[1] + 1.4 + (b[1] - a[1] - 0.4) * s + 0.5 * GRAVITY * flight * flight * s * (1.0 - s)
        } else {
            !terrain.is_blocked(x, z)
        }
    })
}

struct Grid {
    cell: f32,
    n: usize,
    head: Vec<u32>,
    next: Vec<u32>,
}

impl Grid {
    fn new(size: f32, cell: f32) -> Self {
        let n = (size / cell).ceil() as usize;
        Grid { cell, n, head: vec![NONE; n * n], next: vec![] }
    }
    fn at(&self, v: f32) -> usize {
        ((v / self.cell).max(0.0) as usize).min(self.n - 1)
    }
    fn rebuild(&mut self, units: &[Unit]) {
        self.head.fill(NONE);
        self.next.clear();
        self.next.resize(units.len(), NONE);
        for (i, u) in units.iter().enumerate().filter(|(_, u)| u.alive) {
            let c = self.at(u.pos[2]) * self.n + self.at(u.pos[0]);
            self.next[i] = self.head[c];
            self.head[c] = i as u32;
        }
    }
    fn each(&self, x: f32, z: f32, r: f32, mut f: impl FnMut(usize)) {
        for cz in self.at(z - r)..=self.at(z + r) {
            for cx in self.at(x - r)..=self.at(x + r) {
                let mut i = self.head[cz * self.n + cx];
                while i != NONE {
                    f(i as usize);
                    i = self.next[i as usize];
                }
            }
        }
    }
}

/// A battle in the middle of the fight. The land is not in it: it is built again from the map and its seed.
#[derive(Default, Serialize, Deserialize)]
#[serde(default)]
struct Saved {
    land: u64,
    units: Vec<Unit>,
    arrows: Vec<Arrow>,
    kills: [u32; 2],
    tick: u32,
    free: Vec<u32>,
    corpses: std::collections::VecDeque<u32>,
    posts: Vec<Vec<u32>>,
    gates: Vec<Gate>,
    rng: u32,
    game: Option<Match>,
    player: Player,
}

pub struct Sim {
    /// Unit values per team, changed by its race.
    pub defs: [[UnitDef; 12]; 2],
    /// How good the enemy is, 1 to 5.
    pub level: u8,
    /// Rules of the next match, 1 to 6 as in SPEC section 7.
    pub mode: u8,
    /// The buildings as the player sees them.
    pub solid: Arc<crate::solid::Solid>,
    pub terrain: Arc<Terrain>,
    pub units: Vec<Unit>,
    pub arrows: Vec<Arrow>,
    pub base: [(f32, f32); 2],
    pub reinforce: bool,
    pub kills: [u32; 2],
    pub tick: u32,
    free: Vec<u32>,
    corpses: std::collections::VecDeque<u32>,
    flow: [Arc<Flow>; 2],
    flow_tx: Sender<(usize, Flow)>,
    flow_rx: Receiver<(usize, Flow)>,
    /// Way to the foot of each stairs.
    to_stairs: Vec<Flow>,
    /// Team that holds each castle, and who stands on its shooting places.
    owners: Vec<u8>,
    posts: Vec<Vec<u32>>,
    pub gates: Vec<Gate>,
    /// Gates closed to each team.
    shut: [Vec<bool>; 2],
    fine: Grid,
    coarse: Grid,
    rng: u32,
    pub events: Vec<Event>,
    pub game: Option<Match>,
    pub player: Player,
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
            corpses: Default::default(),
            flow,
            flow_tx,
            flow_rx,
            to_stairs: vec![],
            owners: vec![],
            posts: vec![],
            gates: vec![],
            shut: [vec![], vec![]],
            fine: Grid::new(size, FINE),
            coarse: Grid::new(size, COARSE),
            rng: 0x1234_5678,
            events: vec![],
            game: None,
            defs: [DEFS; 2],
            solid: Default::default(),
            level: 3,
            mode: 1,
            player: Player { id: NONE, input: Input::default(), air: 0.0, fall: 0.0, power: 0.0, combo: 0, kills: 0, deaths: 0, horse: false, calm: 0.0, item: 0, wait: [0.0; 4] },
        }
    }

    /// Gives the castles to their teams and closes the gates.
    pub fn hold(&mut self, owners: &[u8]) {
        let w = &self.terrain.works;
        self.to_stairs = std::thread::scope(|s| {
            let t = &self.terrain;
            let hands: Vec<_> = w.ramps.chunks(w.ramps.len().div_ceil(8).max(1)).map(|c| s.spawn(move || c.iter().map(|r| t.flow_field(r.foot, 400.0)).collect::<Vec<_>>())).collect();
            hands.into_iter().flat_map(|h| h.join().unwrap()).collect()
        });
        self.owners = owners.to_vec();
        self.posts = w.castles.iter().map(|c| vec![NONE; c.posts.len()]).collect();
        self.gates = w.gates.iter().map(|g| Gate { hp: GATE_HP, team: owners[g.castle as usize], open: false }).collect();
        self.shut = [0, 1].map(|t| self.gates.iter().map(|g| g.team != t).collect());
    }

    /// Tells one land from another, in case a map was changed after a battle had been saved.
    fn land(&self) -> u64 {
        let t = &self.terrain;
        let bits = t.h.iter().map(|h| h.to_bits() as u64).chain(t.built.iter().map(|b| *b as u64)).chain([t.works.decks.len() as u64, t.works.ramps.len() as u64]);
        bits.fold(0xcbf2_9ce4_8422_2325, |a, b| (a ^ b).wrapping_mul(0x100_0000_01b3))
    }

    /// The whole battle as text.
    pub fn save(&mut self) -> String {
        let game = self.game.take();
        let mut saved = Saved {
            land: self.land(), units: self.units.clone(), arrows: self.arrows.clone(), kills: self.kills, tick: self.tick, free: self.free.clone(), corpses: self.corpses.clone(),
            posts: self.posts.clone(), gates: self.gates.clone(), rng: self.rng, game, player: self.player.clone(),
        };
        let text = serde_json::to_string(&saved).unwrap_or_default();
        self.game = saved.game.take();
        text
    }

    /// Goes on with a saved battle, instead of `start`. `flags` are the places of the flags on this land. False if the text is damaged.
    pub fn restore(&mut self, text: &str, flags: &[(f32, f32)]) -> bool {
        let Ok(mut s) = serde_json::from_str::<Saved>(text) else { return false };
        let Some(mut game) = s.game.take() else { return false };
        let (n, squads) = (s.units.len() as u32, game.squads.len() as u32);
        let known = |id: u32| id == NONE || id < n;
        if game.flags.len() != flags.len() || s.rng == 0 || !known(s.player.id) || !s.free.iter().chain(&s.corpses).all(|i| *i < n)
            || !s.units.iter().all(|u| ((u.kind as usize) < DEFS.len() || u.kind == u8::MAX && !u.alive) && u.team < 2 && (u.anim as usize) < ANIMS && (u.squad == NONE || u.squad < squads) && u.pos.iter().all(|v| v.is_finite()))
            || !game.squads.iter().all(|q| q.goal < flags.len() && q.team < 2) {
            return false;
        }
        for (f, pos) in game.flags.iter_mut().zip(flags) {
            (f.pos, f.flow) = (*pos, self.terrain.flow_field(*pos, f32::MAX));
        }
        for u in s.units.iter_mut().filter(|u| !known(u.target) || !known(u.hunt)) {
            (u.target, u.hunt) = (NONE, NONE);
        }
        if s.land == self.land() && s.gates.len() == self.gates.len() && s.posts.len() == self.posts.len() {
            (self.gates, self.posts) = (s.gates, s.posts);
        } else {
            // The map looks different now: whoever would stand inside something returns to his base.
            let t = &self.terrain;
            for u in &mut s.units {
                (u.deck, u.post, u.hunt) = (NONE, NONE, NONE);
                if u.alive && t.is_blocked(u.pos[0], u.pos[2]) {
                    let b = self.base[u.team as usize];
                    let k = u.seed as f32;
                    (u.pos[0], u.pos[2]) = (b.0 + 5.0 * k.sin(), b.1 + 5.0 * k.cos());
                }
                u.pos[1] = t.height(u.pos[0], u.pos[2]);
                u.prev = u.pos;
            }
        }
        (self.units, self.arrows, self.kills, self.tick, self.free, self.corpses, self.rng) = (s.units, s.arrows, s.kills, s.tick, s.free, s.corpses, s.rng);
        self.player = s.player;
        self.player.input = Input { yaw: self.player.input.yaw, pitch: self.player.input.pitch, ..Default::default() };
        self.game = Some(game);
        self.events.clear();
        true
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
            target: NONE, died: 0, seed, squad: NONE, deck: NONE, post: NONE, hunt: NONE, seek: [0.0; 2], burn: 0.0, burnt_by: NONE,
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
    fn skill(&self, team: u8) -> &'static Skill {
        &SKILLS[if team == 1 { self.level.clamp(1, 5) as usize - 1 } else { 2 }]
    }

    fn tell(&mut self, what: What, pos: [f32; 3], a: f32, b: f32) {
        self.events.push(Event { what, pos, a, b });
    }

    // --- match ---------------------------------------------------------------------------------------------------
    /// Starts a Conquest match. `mix` is the share of each unit kind, `army` the soldiers per team, `pool` the reinforcements per team.
    pub fn start(&mut self, flags: &[(f32, f32)], army: [u32; 2], mix: &[f32], pool: [i32; 2], limit: f32) {
        let flags = flags.iter().map(|&pos| {
            // A castle's flag starts in the hands of its garrison.
            let owner = self.terrain.works.castles.iter().position(|c| c.flag == pos).and_then(|c| self.owners.get(c)).map_or(-1, |t| *t as i8);
            Flag { pos, owner, progress: [0.0, 1.0, -1.0][(owner + 1) as usize], count: [0; 2], flow: self.terrain.flow_field(pos, f32::MAX) }
        }).collect();
        let mut squads = vec![];
        for team in 0..2u8 {
            let base = self.base[team as usize];
            let total: f32 = mix.iter().sum();
            for (kind, share) in mix.iter().enumerate() {
                let count = (army[team as usize] as f32 * share / total).round() as usize;
                for i in 0..count {
                    if i % SQUAD == 0 {
                        squads.push(Squad { team, goal: 0 });
                    }
                    let id = self.spawn(team, kind as u8, base.0, base.1, 26.0) as usize;
                    self.units[id].squad = squads.len() as u32 - 1;
                }
            }
        }
        self.game = Some(Match { flags, score: [0.0; 2], limit, pool, winner: -1, by_score: false, squads, fronts: vec![], mode: self.mode, length: [0.0, 0.0, 300.0, 900.0, 900.0, 1500.0][self.mode.clamp(1, 6) as usize - 1], queue: Default::default() });
        self.command();
        self.man_walls();
    }

    /// The two commanders spread their squads over the flags: near, weakly held and enemy flags first.
    fn command(&mut self) {
        let Some(mut m) = self.game.take() else { return };
        let mut at = vec![([0.0f32; 2], 0.0f32); m.squads.len()];
        for u in self.units.iter().filter(|u| u.alive && u.squad != NONE) {
            let c = &mut at[u.squad as usize];
            c.0[0] += u.pos[0];
            c.0[1] += u.pos[2];
            c.1 += 1.0;
        }
        for team in 0..2 {
            let mut sent = vec![0.0f32; m.flags.len()];
            // A castle keeps a garrison. Its enemy turns to it once he holds half of the open field.
            let castle = |f: &Flag| self.terrain.works.castles.iter().zip(&self.owners).any(|(c, t)| c.flag == f.pos && *t as usize == team);
            let home = m.flags.iter().position(castle);
            let theirs = m.flags.iter().position(|f| self.terrain.works.castles.iter().zip(&self.owners).any(|(c, t)| c.flag == f.pos && *t as usize != team));
            let ready = m.flags.iter().filter(|f| f.owner == team as i8).count() * 2 >= m.flags.len() - 1;
            let mut squads = 0;
            for (q, c) in m.squads.iter_mut().zip(&at).filter(|(q, _)| q.team as usize == team) {
                squads += 1;
                if home.is_some() && squads % 5 < 2 {
                    q.goal = home.unwrap();
                    sent[q.goal] += 1.0;
                    continue;
                }
                let p = if c.1 > 0.0 { (c.0[0] / c.1, c.0[1] / c.1) } else { self.base[team] };
                let mut best = (f32::MIN, q.goal);
                for (k, f) in m.flags.iter().enumerate() {
                    let ours = f.owner == team as i8;
                    let need = if ready && theirs == Some(k) && !ours { 3.5 } else if !ours { 1.5 } else if f.count[1 - team] > 0 { 1.4 } else { 0.35 };
                    // With no one to come after them, only living enemies matter.
                    let need = if m.mode == 2 { if self.around(f.pos.0, f.pos.1, 70.0)[1 - team] > 0 { 6.0 } else { need * 0.5 } } else { need };
                    let dist = (f.pos.0 - p.0).hypot(f.pos.1 - p.1);
                    let stay = if k == q.goal && c.1 > 0.0 { 1.25 } else { 1.0 };
                    let v = need * stay * (0.85 + 0.3 * self.rand()) / (1.0 + 0.45 * sent[k]) / (1.0 + dist / 150.0);
                    if v > best.0 {
                        best = (v, k);
                    }
                }
                if best.1 != q.goal && c.1 > 0.0 {
                    let y = self.terrain.height(p.0, p.1);
                    self.tell(What::Cry, [p.0, y, p.1], -1.0, team as f32);
                }
                q.goal = best.1;
                sent[best.1] += 1.0;
            }
        }
        self.game = Some(m);
    }

    /// Lets the squads that share a goal act as one. Castles have their own ways, see `climb` and `gate_near`.
    fn plan(&mut self, m: &mut Match) {
        const EVERY: u32 = 15;
        let flags = m.flags.len();
        m.fronts.resize(2 * flags, Front::default());
        let mut men = vec![[0u32; 4]; 2 * flags]; // all, near the flag, at the place of assembly, waiting elsewhere
        let mut first = vec![(f32::MAX, [0.0f32; 3]); 2 * flags];
        for u in self.units.iter().filter(|u| u.alive && u.squad != NONE && u.post == NONE) {
            let goal = m.squads[u.squad as usize].goal;
            let (k, f) = (u.team as usize * flags + goal, m.flags[goal].pos);
            let d = (u.pos[0] - f.0).hypot(u.pos[2] - f.1);
            let a = m.fronts[k].at;
            men[k][0] += 1;
            men[k][1] += (d < MUSTER) as u32;
            men[k][3] += (d < MUSTER + 12.0) as u32;
            men[k][2] += ((u.pos[0] - a.0).hypot(u.pos[2] - a.1) < 24.0) as u32;
            if d < first[k].0 {
                first[k] = (d, u.pos);
            }
        }
        for k in 0..2 * flags {
            let (team, f) = (k / flags, &m.flags[k % flags]);
            let mut q = m.fronts[k];
            q.men = men[k][0];
            q.time += EVERY;
            let castle = self.terrain.works.castles.iter().any(|c| (c.centre.0 - f.pos.0).hypot(c.centre.1 - f.pos.1) < c.half + 30.0);
            let foes = self.around(f.pos.0, f.pos.1, MUSTER)[1 - team];
            if castle || men[k][0] < 6 || f.owner == team as i8 && foes == 0 || self.skill(team as u8).miss > 0.3 {
                q.stage = MARCH;
            } else {
                match q.stage {
                    MARCH if first[k].0 < MUSTER || foes == 0 && f.owner < 0 => (q.stage, q.time, q.at) = (STORM, 0, (first[k].1[0], first[k].1[2])),
                    MARCH => {
                        // Along the way of the foremost man to the edge of the enemy's reach.
                        let mut p = first[k].1;
                        for _ in 0..500 {
                            if (p[0] - f.pos.0).hypot(p[2] - f.pos.1) < MUSTER {
                                break;
                            }
                            let v = self.terrain.follow(&f.flow, &p);
                            (p[0], p[2]) = (p[0] + v[0] * 2.0, p[2] + v[1] * 2.0);
                            p[1] = self.terrain.height(p[0], p[2]);
                        }
                        (q.stage, q.time, q.at) = (FORM, 0, (p[0], p[2]));
                    }
                    FORM => {
                        let here = men[k][2];
                        if here + men[k][3] == 0 {
                            q.time = 0;
                        }
                        // Enough men, long enough, a weak enemy, or he comes out himself.
                        if here * 10 >= men[k][0] * 6 || q.time > 14 * 30 || here > 3 * foes + 5 || self.around(q.at.0, q.at.1, 20.0)[1 - team] * 2 > here {
                            (q.stage, q.time) = (STORM, 0);
                            let y = self.terrain.height(q.at.0, q.at.1);
                            self.tell(What::Cry, [q.at.0, y, q.at.1], -1.0, team as f32);
                        }
                    }
                    STORM if q.time > 12 * 30 && men[k][1] > 0 && men[k][1] * 2 < foes && men[k][0] > men[k][1] * 2 => (q.stage, q.time) = (DRAW_BACK, 0),
                    DRAW_BACK if q.time > 7 * 30 => (q.stage, q.time) = (FORM, 0),
                    _ => {}
                }
            }
            let (dx, dz) = (f.pos.0 - q.at.0, f.pos.1 - q.at.1);
            let l = dx.hypot(dz).max(1.0);
            q.face = (dx / l, dz / l);
            m.fronts[k] = q;
        }
    }

    /// Where a man of a squad goes while his side forms up or storms. None: along the common way.
    fn station(&self, m: &Match, u: &Unit, ranged: bool) -> Option<[f32; 2]> {
        let goal = m.squads[u.squad as usize].goal;
        let q = m.fronts.get(u.team as usize * m.flags.len() + goal)?;
        let f = m.flags[goal].pos;
        let far = |p: (f32, f32)| (p.0 - u.pos[0]).hypot(p.1 - u.pos[2]);
        let side = (q.face.1, -q.face.0);
        let to = match q.stage {
            FORM | DRAW_BACK => {
                if far(q.at) > 60.0 {
                    // Came from another side: wait there and strike with the others.
                    return (far(f) < MUSTER + 9.0).then_some([0.0; 2]);
                }
                let wide = (q.men as f32 * 0.32).clamp(5.0, 26.0);
                let across = ((u.seed % 101) as f32 / 50.0 - 1.0) * wide;
                // Spears in front, blades behind them, bows at the back.
                let deep = if ranged { -11.0 - (u.seed % 3) as f32 * 1.6 } else if u.kind == 1 { 2.0 } else { -1.5 - (u.seed % 3) as f32 * 1.5 };
                (q.at.0 + q.face.0 * deep + side.0 * across, q.at.1 + q.face.1 * deep + side.1 * across)
            }
            STORM if !ranged && u.squad % 3 != 0 && far(f) > 27.0 => {
                // Two of three squads go around and strike from the sides.
                let s = if u.squad % 3 == 1 { 27.0 } else { -27.0 };
                (f.0 - q.face.0 * 6.0 + side.0 * s, f.1 - q.face.1 * 6.0 + side.1 * s)
            }
            _ => return None,
        };
        let (dx, dz) = (to.0 - u.pos[0], to.1 - u.pos[2]);
        let l = dx.hypot(dz);
        if l < 0.8 {
            return Some([0.0; 2]);
        }
        let v = [dx / l * (l / 2.0).min(1.0), dz / l * (l / 2.0).min(1.0)];
        (2..=5).step_by(3).all(|d| !self.terrain.is_blocked(u.pos[0] + dx / l * (d as f32).min(l), u.pos[2] + dz / l * (d as f32).min(l))).then_some(v)
    }

    /// True once a match with other rules than Conquest has its winner; 2 is a draw.
    fn judge(&self, m: &mut Match) {
        let time = self.tick as f32 * DT;
        let over = m.length > 0.0 && time >= m.length;
        let keep = |team: usize| self.terrain.works.castles.iter().zip(&self.owners).find(|(_, t)| **t as usize == team).and_then(|(c, _)| m.flags.iter().find(|f| f.pos == c.flag)).map(|f| f.owner);
        let won = match m.mode {
            3 | 6 if over => Some(if self.kills[0] == self.kills[1] { 2 } else { (self.kills[1] > self.kills[0]) as i8 }),
            4 if keep(0) == Some(1) => Some(1),
            5 if keep(1) == Some(0) => Some(0),
            6 if keep(1) == Some(0) => Some(0),
            6 if keep(0) == Some(1) => Some(1),
            4 if over => Some(0),
            5 if over => Some(1),
            _ => None,
        };
        if let Some(w) = won {
            (m.winner, m.by_score) = (w, true);
        }
        m.score = [self.kills[0] as f32, self.kills[1] as f32];
    }

    fn step_match(&mut self) {
        let Some(mut m) = self.game.take() else { return };
        if self.tick % 15 == 0 {
            self.plan(&mut m);
        }
        if self.tick % 6 == 0 {
            for (k, f) in m.flags.iter_mut().enumerate() {
                let (units, mut n) = (&self.units, [0u32; 2]);
                self.coarse.each(f.pos.0, f.pos.1, FLAG_RADIUS, |j| {
                    let u = &units[j];
                    if u.alive && (u.pos[0] - f.pos.0).hypot(u.pos[2] - f.pos.1) < FLAG_RADIUS {
                        n[u.team as usize] += 1;
                    }
                });
                f.count = n;
                let lead = n[0] as f32 - n[1] as f32;
                if lead != 0.0 {
                    f.progress += lead.signum() * (1.0 + (lead.abs() - 1.0).min(10.0) * 0.1) / CAPTURE_TIME * 6.0 * DT;
                    f.progress = f.progress.clamp(-1.0, 1.0);
                }
                let owner = if f.progress >= 1.0 { 0 } else if f.progress <= -1.0 { 1 } else if f.owner == 0 && f.progress <= 0.0 || f.owner == 1 && f.progress >= 0.0 { -1 } else { f.owner };
                if owner != f.owner {
                    f.owner = owner;
                    let y = self.terrain.height(f.pos.0, f.pos.1);
                    self.events.push(Event { what: What::Flag, pos: [f.pos.0, y, f.pos.1], a: k as f32, b: owner as f32 });
                }
            }
        }
        if m.winner < 0 && m.mode < 2 {
            for f in m.flags.iter().filter(|f| f.owner >= 0) {
                m.score[f.owner as usize] += FLAG_POINTS * DT;
            }
        }
        while m.queue.front().is_some_and(|q| q.0 <= self.tick) {
            let (_, team, kind, squad) = m.queue.pop_front().unwrap();
            if m.pool[team as usize] <= 0 {
                continue;
            }
            m.pool[team as usize] -= 1;
            let goal = m.flags[m.squads[squad as usize].goal].pos;
            let p = self.gather(&m, team, goal);
            let id = self.spawn(team, kind, p.0, p.1, 12.0) as usize;
            self.units[id].squad = squad;
        }
        if m.winner < 0 && self.tick % 10 == 0 {
            if m.mode > 1 {
                self.judge(&mut m);
            }
            let mut left = [0u32; 2];
            self.units.iter().filter(|u| u.alive).for_each(|u| left[u.team as usize] += 1);
            for t in 0..2 {
                if m.winner >= 0 {
                    break;
                } else if m.mode < 2 && m.score[t] >= m.limit {
                    (m.winner, m.by_score) = (t as i8, true);
                } else if left[1 - t] == 0 && m.pool[1 - t] <= 0 {
                    m.winner = t as i8;
                }
            }
        }
        let orders = self.tick % 75 == 0;
        self.game = Some(m);
        if orders {
            self.command();
            self.man_walls();
        }
        if self.tick % 10 == 0 {
            for (k, g) in self.terrain.works.gates.iter().enumerate() {
                let n = self.around(g.pos[0], g.pos[2], 7.0);
                let team = self.gates[k].team as usize;
                self.gates[k].open = n[team] > 0 && n[1 - team] == 0;
            }
        }
    }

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
            let shooter = |u: &Unit| u.alive && u.team == team && u.squad != NONE && DEFS[u.kind as usize].ranged;
            let all = self.units.iter().filter(|u| shooter(u)).count();
            let mut wanted = (all as f32 * share) as usize;
            wanted = wanted.saturating_sub(self.posts[c].iter().filter(|p| **p != NONE).count());
            let mut moves = 6;
            for i in 0..self.units.len() {
                let u = &self.units[i];
                if !shooter(u) || i as u32 == self.player.id || near(&u.pos) > castle.half + 50.0 {
                    continue;
                }
                let (old, p) = (u.post, u.pos);
                if old == NONE && wanted == 0 || old != NONE && (moves == 0 || (i + self.tick as usize / 75) % 4 != 0) {
                    continue;
                }
                let jitter = |k: usize| (k * 37 + i * 11) % 24;
                let best = (0..castle.posts.len()).filter(|k| self.posts[c][*k] == NONE)
                    .map(|k| (far(k) + jitter(k) as f32 + 0.25 * (castle.posts[k].at.0 - p[0]).hypot(castle.posts[k].at.1 - p[2]), k)).min_by(|a, b| a.0.total_cmp(&b.0));
                let Some((_, k)) = best else { break };
                if old != NONE {
                    let o = old as usize % 4096;
                    if far(o) < far(k) + 45.0 {
                        continue;
                    }
                    self.posts[c][o] = NONE;
                    moves -= 1;
                } else {
                    wanted -= 1;
                }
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
            }
            let (pos, left) = (self.terrain.works.gates[k].pos, g.hp / GATE_HP);
            self.tell(What::Gate, pos, k as f32, left);
        }
    }

    /// Where reinforcements for a goal appear: the base, or a safe flag that is closer.
    fn gather(&self, m: &Match, team: u8, goal: (f32, f32)) -> (f32, f32) {
        let far = |p: (f32, f32)| (p.0 - goal.0).hypot(p.1 - goal.1);
        let safe = m.flags.iter().filter(|f| f.owner == team as i8 && f.count[1 - team as usize] == 0 && far(f.pos) > 1.0).map(|f| f.pos);
        safe.chain([self.base[team as usize]]).min_by(|a, b| far(*a).total_cmp(&far(*b))).unwrap()
    }

    // --- player --------------------------------------------------------------------------------------------------
    /// Puts the player on the field. Point 0 is the base, 1.. are flags. False if that place or the pool is not available.
    pub fn enter(&mut self, kind: u8, point: usize) -> bool {
        let mut p = self.base[0];
        if let Some(m) = &mut self.game {
            if m.pool[0] <= 0 {
                // No fresh men: he goes on as one of those who still stand.
                let Some(id) = (0..self.units.len()).filter(|i| self.units[*i].alive && self.units[*i].team == 0).min_by_key(|i| (self.units[*i].kind != kind, self.units[*i].post != NONE)) else { return false };
                let u = &mut self.units[id];
                let share = u.hp / self.defs[0][u.kind as usize].hp;
                (u.kind, u.squad, u.post, u.hunt, u.target, u.strike) = (kind, NONE, NONE, NONE, NONE, -1.0);
                u.hp = self.defs[0][kind as usize].hp * share.max(0.5);
                let yaw = u.yaw;
                self.player = Player { id: id as u32, input: Input { yaw, ..Default::default() }, kills: self.player.kills, deaths: self.player.deaths, ..Default::default() };
                return true;
            }
            if point > 0 && m.flags.get(point - 1).is_none_or(|f| f.owner != 0) {
                return false;
            }
            m.pool[0] -= 1;
            if point > 0 {
                p = m.flags[point - 1].pos;
            }
        }
        let id = self.spawn(0, kind, p.0, p.1, 6.0);
        let mid = self.terrain.size / 2.0;
        let yaw = (mid - p.0).atan2(mid - p.1);
        (self.units[id as usize].yaw, self.units[id as usize].prev_yaw) = (yaw, yaw);
        self.player = Player { id, input: Input { yaw, ..Default::default() }, air: 0.0, fall: 0.0, power: 0.0, combo: 0, kills: self.player.kills, deaths: self.player.deaths, horse: false, calm: 0.0, item: 0, wait: [0.0; 4] };
        true
    }

    /// What the player can do with what he holds.
    pub fn player_def(&self, u: &Unit) -> UnitDef {
        let def = self.defs[u.team as usize][u.kind as usize];
        if u.kind == HERO { hero_arms(def, self.player.item) } else { def }
    }

    /// The hero takes another weapon. Each one keeps its own waiting time.
    pub fn take(&mut self, item: u8) {
        let p = &mut self.player;
        let Some(u) = self.units.get_mut(p.id as usize) else { return };
        if u.kind == HERO && item < 4 && item != p.item && u.strike < 0.0 {
            p.wait[p.item as usize] = u.cooldown.max(0.0);
            p.item = item;
            u.cooldown = p.wait[item as usize].max(0.25);
        }
    }

    /// Hurts and throws back every enemy of `team` around a place, less at the rim.
    fn burst(&mut self, at: [f32; 3], radius: f32, damage: f32, team: u8, by: u32, fire: bool) {
        let mut near = vec![];
        let units = &self.units;
        self.fine.each(at[0], at[2], radius + 0.5, |j| {
            let o = &units[j];
            let l = dist2(&at, &o.pos).sqrt();
            if o.alive && o.team != team && l < radius && (o.pos[1] - at[1]).abs() < 3.0 {
                near.push((j, damage * (1.15 - 0.6 * l / radius)));
            }
        });
        for (j, dmg) in near {
            if fire {
                (self.units[j].burn, self.units[j].burnt_by) = (BURN, by);
            }
            // From the ground, so that it does not count as an arrow.
            self.hurt(j, dmg, Some([at[0], self.units[j].pos[1], at[2]]), by);
        }
        let gates: Vec<usize> = (0..self.terrain.works.gates.len()).filter(|k| self.gates[*k].team != team && self.gates[*k].hp > 0.0 && dist2(&at, &self.terrain.works.gates[*k].pos) < (radius + 2.0).powi(2)).collect();
        for k in gates {
            self.hurt_gate(k, damage);
        }
    }

    fn step_player(&mut self, i: usize) {
        let mut u = self.units[i];
        let def = self.player_def(&u);
        let item = if u.kind == HERO { self.player.item } else { 0 };
        for w in &mut self.player.wait {
            *w -= DT;
        }
        let input = self.player.input;
        self.player.input.attack = 0.0;
        self.player.input.jump = false;
        self.player.input.horse = false;
        u.cooldown -= DT;
        u.stun -= DT;
        u.poise -= DT;
        u.yaw = input.yaw;
        let stunned = u.stun > 0.0;
        let busy = input.walk != [0.0; 2] || input.jump || input.attack > 0.0 || input.block || self.player.air > 0.0 || stunned || u.strike >= 0.0;
        self.player.calm = if busy { 0.0 } else { self.player.calm + DT };
        if self.player.calm > REST {
            u.hp = (u.hp + def.hp * HEALING * DT).min(def.hp);
        }
        self.player.horse ^= input.horse;
        let riding = self.player.horse;
        let ahead = input.walk[0] * u.yaw.sin() + input.walk[1] * u.yaw.cos();
        let run = input.run && !input.block && !input.crouch && ahead > 0.3;
        let pace = if riding { HORSE_SPEED * if input.run && ahead > 0.3 { 1.5 } else { 1.0 } } else { def.speed * if run { 1.55 } else if input.crouch { 0.45 } else if input.block { 0.6 } else { 1.0 } } * if stunned { 0.3 } else { 1.0 };

        // Blow or shot.
        if input.attack > 0.0 && u.cooldown <= 0.0 && !stunned {
            self.player.power = input.attack.min(1.0);
            self.player.combo = (self.player.combo + 1) % 4;
            u.anim = ANIM_ATTACK + self.player.combo;
            u.anim_t = 0.2;
            u.cooldown = if u.kind == HERO { def.interval } else if def.ranged { RELOAD[(def.interval > 3.0) as usize] } else { def.interval * 0.6 };
            if def.ranged {
                let fire = item == 3;
                let (p, v) = (self.player.power, if fire { 24.0 + 14.0 * self.player.power } else { 26.0 + 32.0 * self.player.power });
                let (sy, cy, sp, cp) = (u.yaw.sin(), u.yaw.cos(), input.pitch.sin(), input.pitch.cos());
                let from = [u.pos[0] + sy * 0.5, u.pos[1] + 1.55 + if riding { SADDLE } else { 0.0 }, u.pos[2] + cy * 0.5];
                self.arrows.push(Arrow { pos: from, prev: from, vel: [sy * cp * v, sp * v, cy * cp * v], team: u.team, damage: def.damage * if fire { 0.6 + 0.6 * p } else { PLAYER_ARROW * (0.5 + 1.3 * p) }, life: 6.0, by: i as u32, fire });
                self.tell(if fire { What::Cast } else { What::Shoot }, u.pos, u.kind as f32, 0.0);
            } else {
                u.strike = 0.16;
                self.tell(What::Swing, u.pos, u.kind as f32, 0.0);
            }
        }
        let mut blows = vec![];
        let mut wave = false;
        if u.strike >= 0.0 {
            u.strike -= DT;
            if u.strike < 0.0 && item == 2 {
                wave = true;
                u.strike = -1.0;
            } else if u.strike < 0.0 {
                let (reach, units) = (def.range + if riding { 1.2 } else { 0.7 }, &self.units);
                self.fine.each(u.pos[0], u.pos[2], reach + 0.5, |j| {
                    let o = &units[j];
                    let (dx, dz) = (o.pos[0] - u.pos[0], o.pos[2] - u.pos[2]);
                    let l = dx.hypot(dz).max(0.01);
                    let facing = (dx * u.yaw.sin() + dz * u.yaw.cos()) / l;
                    if o.alive && o.team != u.team && (o.pos[1] - u.pos[1]).abs() < LEVEL && l < reach + 0.4 * (DEFS[o.kind as usize].scale - 1.0) && (facing > 0.72 || l < 0.9 && facing > 0.2) {
                        blows.push((l * (2.0 - facing), j));
                    }
                });
                blows.sort_by(|a, b| a.0.total_cmp(&b.0));
            }
        }

        let mut gate = None;
        if u.strike < 0.0 && u.strike > -1.0 && !def.ranged && blows.is_empty() {
            gate = self.gate_near(&u, def.range).filter(|k| {
                let g = self.terrain.works.gates[*k].pos;
                (g[0] - u.pos[0]) * u.yaw.sin() + (g[2] - u.pos[2]) * u.yaw.cos() > 0.0
            });
            u.strike = -1.0;
        }
        let push = self.crowd(i, &u, 0.45 * def.scale);
        let grip = if self.player.air > 0.0 { 2.0 } else if riding { 4.0 } else { 12.0 };
        for a in 0..2 {
            u.vel[a] += (input.walk[a] * pace + push[a] * 3.0 - u.vel[a]) * (grip * DT);
        }
        if input.jump && self.player.air <= 0.0 && !stunned {
            self.player.fall = 4.4;
        }
        let terrain = self.terrain.clone();
        let walk = u.vel;
        let grounded = self.player.air <= 0.0 && self.player.fall <= 0.0;
        let shut = &self.shut[u.team as usize];
        let solid = self.solid.clone();
        // Without the shapes of the buildings, as in tests, only the coarse cells are known.
        let real = !solid.is_empty() || terrain.works.castles.is_empty();
        let tall = if input.crouch { 1.2 } else { crate::solid::TALL };
        let mut stands = grounded;
        if real {
            let v = [(walk[0] + u.shove[0]) * DT, (walk[1] + u.shove[1]) * DT];
            let n = (v[0].hypot(v[1]) / 0.15).ceil();
            let closed = |p: &[f32; 3]| terrain.works.gates.iter().enumerate().any(|(k, g)| {
                let c = terrain.cell(p[0], p[2]) as u32;
                shut.get(k).copied().unwrap_or(false) && c == g.cell && p[1] < g.pos[1] + 5.0 && c != terrain.cell(u.prev[0], u.prev[2]) as u32
            });
            let mut p = u.pos;
            for _ in 0..n as i32 {
                solid.walk(&terrain, &mut p, [v[0] / n, v[1] / n], tall, &mut stands, closed);
            }
            u.pos = p;
            u.shove = u.shove.map(|s| if s.abs() < 0.05 { 0.0 } else { s * (1.0 - SHOVE_DRAG * DT) });
        } else {
            slide(&mut u, &terrain, walk, true, shut);
        }
        let floor = if real { solid.floor(&terrain, u.pos[0], u.pos[2], u.pos[1] + STEP) } else { terrain.floor(u.pos[0], u.pos[2], u.pos[1]) };
        let mut landing = 0.0;
        if grounded && stands && u.pos[1] - floor < 0.7 {
            u.pos[1] = floor;
        } else {
            self.player.fall -= GRAVITY * 1.3 * DT;
            let y = u.pos[1] + self.player.fall * DT;
            match solid.ceiling(u.pos[0], u.pos[2], u.pos[1] + 1.0, y + tall).filter(|_| self.player.fall > 0.0) {
                Some(c) => {
                    u.pos[1] = u.pos[1].max(c - tall - 0.01).min(y);
                    self.player.fall = 0.0;
                }
                None => u.pos[1] = y,
            }
            if u.pos[1] <= floor {
                u.pos[1] = floor;
                landing = (-self.player.fall - SAFE_FALL).max(0.0) * 2.25;
                self.player.fall = 0.0;
            }
        }
        self.player.air = u.pos[1] - floor;
        u.deck = terrain.deck_at(u.pos[0], u.pos[2], u.pos[1]);
        if u.deck != NONE && u.pos[1] - terrain.works.decks[u.deck as usize].height(u.pos[0], u.pos[2]) > 2.5 {
            u.deck = NONE; // higher up than any soldier gets
        }
        if u.anim >= ANIM_HIT && !stunned || u.anim < ANIM_HIT && (u.anim < ANIM_ATTACK || u.anim_t > ATTACK_TIME) {
            u.anim = if u.vel[0].hypot(u.vel[1]) > 0.6 { ANIM_RUN } else { ANIM_IDLE };
        }
        self.units[i] = u;
        if landing > 0.0 {
            self.hurt(i, landing, None, NONE);
        }
        if let Some(k) = gate {
            self.hurt_gate(k, def.damage * (0.9 + 1.4 * self.player.power) * GATE_HARM * 2.0);
        }
        let p = self.player.power;
        if wave {
            let (at, radius) = ([u.pos[0] + u.yaw.sin() * 1.2, u.pos[1], u.pos[2] + u.yaw.cos() * 1.2], WAVE * (0.45 + 0.55 * p));
            self.tell(What::Wave, at, radius, p);
            self.burst(at, radius, def.damage * (0.9 + 0.8 * p), u.team, i as u32, false);
        }
        // A full-power blow cuts through up to three men, a quick one hits one.
        for (n, (_, j)) in blows.into_iter().take(if p > 0.7 { 3 } else { 1 }).enumerate() {
            self.hurt(j, def.damage * (0.9 + 1.4 * p) * [1.0, 0.7, 0.5][n], Some(u.pos), i as u32);
        }
    }

    /// Push from bodies that stand too close.
    fn crowd(&self, i: usize, u: &Unit, r: f32) -> [f32; 2] {
        let mut push = [0.0f32; 2];
        self.fine.each(u.pos[0], u.pos[2], r + 1.0, |j| {
            let o = &self.units[j];
            if j == i || (o.pos[1] - u.pos[1]).abs() > LEVEL {
                return;
            }
            let (dx, dz) = (u.pos[0] - o.pos[0], u.pos[2] - o.pos[2]);
            let min = r + 0.5 * DEFS[o.kind as usize].scale;
            let d2 = dx * dx + dz * dz;
            if d2 < min * min {
                let l = d2.sqrt().max(0.05);
                let f = (min - l) / min / l;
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

    /// Living soldiers of each team near a point.
    pub fn around(&self, x: f32, z: f32, r: f32) -> [u32; 2] {
        let mut n = [0; 2];
        self.coarse.each(x, z, r, |j| {
            let u = &self.units[j];
            if u.alive && (u.pos[0] - x).hypot(u.pos[2] - z) < r {
                n[u.team as usize] += 1;
            }
        });
        n
    }

    pub fn alive(&self) -> usize {
        self.units.iter().filter(|u| u.alive).count()
    }

    /// Recomputes a team's flow field on a worker thread; it is swapped in when ready.
    pub fn retarget(&self, team: usize, goal: (f32, f32)) {
        let (t, tx) = (self.terrain.clone(), self.flow_tx.clone());
        std::thread::spawn(move || {
            let _ = tx.send((team, t.flow_field(goal, f32::MAX)));
        });
    }

    pub fn hurt(&mut self, i: usize, damage: f32, from: Option<[f32; 3]>, by: u32) {
        if !self.units.get(i).is_some_and(|u| u.alive) {
            return;
        }
        let (roll, pick) = (self.rand(), self.rand());
        let shield = self.units.get(i).map_or(1.0, |u| self.skill(u.team).guard);
        let tick = self.tick;
        let mine = i as u32 == self.player.id;
        // The player blocks on purpose.
        let guard = mine && self.player.input.block;
        let u = &mut self.units[i];
        let def = self.defs[u.team as usize][u.kind as usize];
        let mut dmg = damage * (1.0 - def.armour);
        let mut blocked = false;
        let mut side = 0; // 0 front, 2 left, 3 right, 4 back
        let mut away = [0.0f32; 2];
        let mut facing = 0.0;
        if let Some(p) = from {
            let (dx, dz) = (p[0] - u.pos[0], p[2] - u.pos[2]);
            let l = dx.hypot(dz).max(0.01);
            let ahead = (dx * u.yaw.sin() + dz * u.yaw.cos()) / l;
            let left = (dx * u.yaw.cos() - dz * u.yaw.sin()) / l;
            facing = left.atan2(ahead);
            blocked = if mine { guard && ahead > 0.25 } else { ahead > 0.0 && roll < def.block * shield };
            if blocked {
                dmg *= 0.2;
            }
            if left.abs() > 0.6 {
                side = if left > 0.0 { 2 } else { 3 };
            } else if ahead < 0.0 {
                side = 4;
            } else if pick < 0.4 {
                side = 1; // to the head
            }
            away = [-dx / l, -dz / l];
        }
        let small = def.scale < 2.0;
        let down = damage >= KNOCKDOWN_DAMAGE && def.scale <= 1.0 && !blocked && !mine;
        let stagger = !blocked && u.poise <= 0.0 && small;
        // Metres the blow carries him: a shield block shifts him, a clean hit drives him back, a heavy one throws him.
        let far = if !small { 0.0 } else if down { 2.4 } else if blocked { 0.25 } else if stagger { (0.5 + damage * 0.015).min(1.3) } else { 0.3 } / def.scale;
        u.shove = away.map(|a| a * far * SHOVE_DRAG);
        u.hp -= dmg;
        u.flash = 1.0;
        let (pos, kind, team, seed, dead, squad) = (u.pos, u.kind, u.team, u.seed, u.hp <= 0.0, u.squad);
        let arrow = from_arrow(from, pos);
        self.events.push(Event { what: if blocked { What::Block } else if arrow { What::ArrowHit } else if def.armour >= 0.4 { What::Steel } else { What::Flesh }, pos, a: kind as f32, b: team as f32 });
        if !blocked && !dead && pick < 0.45 {
            self.events.push(Event { what: What::Hurt, pos, a: kind as f32 + 100.0 * team as f32, b: seed as f32 });
        }
        if mine {
            self.player.calm = 0.0;
            self.events.push(Event { what: What::PlayerHurt, pos, a: facing, b: dmg });
        }
        if by == self.player.id && by != NONE && team != 0 {
            self.events.push(Event { what: What::PlayerHit, pos, a: dead as u8 as f32, b: dmg });
            self.player.kills += dead as u32;
        }
        if dead {
            let killer = self.units.get(by as usize).map_or(-1.0, |k| k.kind as f32);
            self.events.push(Event { what: What::Death, pos, a: kind as f32 + 100.0 * team as f32, b: seed as f32 });
            self.events.push(Event { what: What::Kill, pos, a: killer, b: kind as f32 + 100.0 * team as f32 });
            if mine {
                self.events.push(Event { what: What::PlayerDied, pos, a: killer, b: 0.0 });
                self.player.id = NONE;
                self.player.deaths += 1;
            } else if let Some(m) = &mut self.game {
                if squad != NONE {
                    m.queue.push_back((tick + RESPAWN_TICKS, team, kind, squad));
                }
            }
        }
        let u = &mut self.units[i];
        if u.hp <= 0.0 {
            u.alive = false;
            // Heavy blows throw the body, others pick a death at random.
            u.anim = ANIM_DEATH + if damage >= KNOCKDOWN_DAMAGE { 2 } else { [0, 1, 3, 1][(pick * 4.0) as usize % 4] };
            u.anim_t = 0.0;
            u.died = tick;
            u.vel = [0.0; 2];
            u.shove = u.shove.map(|v| v * 1.3);
            self.kills[1 - team as usize] += 1;
            self.corpses.push_back(i as u32);
            if self.reinforce {
                let b = self.base[team as usize];
                self.spawn(team, kind, b.0, b.1, 25.0);
            }
        } else if stagger {
            u.anim = if down { ANIM_KNOCKDOWN } else { ANIM_HIT + side };
            u.anim_t = 0.0;
            u.stun = if mine { 0.25 } else if down { KNOCKDOWN_TIME } else { STAGGER_TIME };
            u.poise = u.stun + 1.2; // no endless stagger
            u.strike = -1.0;
            if down {
                self.events.push(Event { what: What::Fall, pos, a: kind as f32, b: 0.0 });
            }
        }
    }

    pub fn step(&mut self) {
        self.tick += 1;
        if self.events.len() > 4000 {
            self.events.clear(); // nobody listens
        }
        while let Ok((team, f)) = self.flow_rx.try_recv() {
            self.flow[team] = Arc::new(f);
        }
        while let Some(&c) = self.corpses.front() {
            if self.corpses.len() <= MAX_CORPSES && self.tick - self.units[c as usize].died < CORPSE_TICKS {
                break;
            }
            self.corpses.pop_front();
            self.units[c as usize].kind = u8::MAX; // hidden, slot reusable
            self.free.push(c);
        }
        self.fine.rebuild(&self.units);
        self.coarse.rebuild(&self.units);

        let terrain = self.terrain.clone();
        self.step_match();
        let mut hits: Vec<(usize, f32, [f32; 3], u32)> = vec![];
        for i in 0..self.units.len() {
            let mut u = self.units[i];
            if u.kind == u8::MAX {
                continue;
            }
            u.prev = u.pos;
            u.prev_yaw = u.yaw;
            u.anim_t += DT;
            u.flash = (u.flash - DT * 5.0).max(0.0);
            if !u.alive {
                u.burn -= DT;
                slide(&mut u, &terrain, [0.0; 2], true, &[]); // bodies fly too
                settle(&mut u, &terrain);
                self.units[i] = u;
                continue;
            }
            if u.burn > 0.0 {
                u.burn -= DT;
                u.hp -= BURN_HARM * DT;
                if u.hp <= 0.0 {
                    u.hp = 0.01;
                    self.units[i] = u;
                    self.hurt(i, 5.0, None, u.burnt_by);
                    continue;
                }
            }
            if i as u32 == self.player.id {
                self.units[i] = u;
                self.step_player(i);
                continue;
            }
            let def = self.defs[u.team as usize][u.kind as usize];
            u.cooldown -= DT;
            u.stun -= DT;
            u.poise -= DT;
            let stunned = u.stun > 0.0;
            let skill = self.skill(u.team);
            let mut reach = if def.ranged { def.range * skill.reach } else { def.range };
            // Where to go on the walls: his shooting place, or after an enemy up there.
            let mut up = None;
            if !self.owners.is_empty() {
                u.deck = terrain.deck_at(u.pos[0], u.pos[2], u.pos[1]);
                if def.ranged && u.deck != NONE {
                    reach *= 1.25;
                }
                if u.post != NONE {
                    let p = &terrain.works.castles[u.post as usize / 4096].posts[u.post as usize % 4096];
                    up = Some((p.deck, p.at));
                } else if (self.tick + i as u32) % 30 == 0 {
                    let guard = self.game.as_ref().filter(|_| u.squad != NONE).is_none_or(|m| {
                        let f = m.flags[m.squads[u.squad as usize].goal].pos;
                        (f.0 - u.pos[0]).hypot(f.1 - u.pos[2]) < 22.0
                    });
                    u.hunt = if guard || u.seed % 4 == 0 { self.prey(&u) } else { NONE };
                }
                if u.post == NONE && u.hunt != NONE {
                    let t = &self.units[u.hunt as usize];
                    if t.alive && t.team != u.team && t.deck != NONE {
                        up = Some((t.deck, (t.pos[0], t.pos[2])));
                    }
                }
            }
            let settled = u.post == NONE || up.is_some_and(|p| (p.1.0 - u.pos[0]).hypot(p.1.1 - u.pos[2]) < 1.5 && u.deck != NONE);

            let lost = u.target == NONE || {
                let t = &self.units[u.target as usize];
                !t.alive || t.team == u.team
            };
            if (self.tick + i as u32) % 6 == 0 {
                let front = self.game.as_ref().filter(|_| u.squad != NONE && u.post == NONE).and_then(|m| m.fronts.get(u.team as usize * m.flags.len() + m.squads[u.squad as usize].goal));
                // In the line he keeps his place, drawing back he only defends himself.
                let sight = match front.map_or(MARCH, |q| q.stage) { FORM => 14.0f32.min(skill.sight), DRAW_BACK => 4.0, _ => skill.sight };
                let wing = !def.ranged && u.squad != NONE && u.squad % 3 != 0;
                u.target = self.find_target(&u, if !settled { 10.0 } else if def.ranged { reach } else { sight }, !def.ranged, wing);
                if u.target != NONE && !clear(&terrain, &u.pos, &self.units[u.target as usize].pos, &def, &self.shut[u.team as usize]) {
                    let p = self.units[u.target as usize].pos;
                    let (dx, dz) = (p[0] - u.pos[0], p[2] - u.pos[2]);
                    let l = dx.hypot(dz).max(0.1);
                    // Not straight at him, there is something in between.
                    let (sin, cos) = (2.2 * ((self.tick / 60 + u.seed) as f32 * 2.4).sin()).sin_cos();
                    u.seek = if l < 24.0 && (p[1] - u.pos[1]).abs() < LEVEL { [(dx * cos + dz * sin) / l, (dz * cos - dx * sin) / l] } else { [0.0; 2] };
                    u.target = NONE; // go on along the route instead
                } else {
                    u.seek = [0.0; 2];
                }
            } else if lost {
                u.target = NONE;
            }

            let mut want = [0.0f32; 2];
            let mut leap = false;
            let mut in_range = false;
            let gate = if u.target == NONE && u.post == NONE { self.gate_near(&u, def.range.min(3.0)) } else { None };
            if u.target != NONE {
                let t = self.units[u.target as usize];
                let (dx, dz) = (t.pos[0] - u.pos[0], t.pos[2] - u.pos[2]);
                let dist = (dx * dx + dz * dz).sqrt().max(0.01);
                in_range = dist <= reach;
                if in_range {
                    u.yaw = turn(u.yaw, dx.atan2(dz), 8.0 * DT);
                    // Bowmen give way to blades while they reload.
                    if def.ranged && u.post == NONE && dist < 8.0 && u.cooldown > 0.4 && u.strike < 0.0 && !DEFS[t.kind as usize].ranged {
                        want = [-dx / dist * 0.85, -dz / dist * 0.85];
                    }
                } else {
                    want = [dx / dist, dz / dist];
                }
                if in_range && !stunned && u.cooldown <= 0.0 && u.strike < 0.0 {
                    u.cooldown = def.interval * skill.pace * (0.9 + 0.2 * self.rand());
                    u.strike = CONTACT;
                    u.anim = ANIM_ATTACK + (self.rand() * 4.0) as u8 % 4;
                    u.anim_t = 0.0;
                    if !def.ranged {
                        self.events.push(Event { what: What::Swing, pos: u.pos, a: u.kind as f32, b: 0.0 });
                    }
                }
            } else if let Some(k) = gate {
                let g = terrain.works.gates[k].pos;
                in_range = true;
                u.yaw = turn(u.yaw, (g[0] - u.pos[0]).atan2(g[2] - u.pos[2]), 8.0 * DT);
                if !stunned && u.cooldown <= 0.0 && u.strike < 0.0 {
                    u.cooldown = def.interval * skill.pace * (0.9 + 0.2 * self.rand());
                    u.strike = CONTACT;
                    u.anim = ANIM_ATTACK + (self.rand() * 4.0) as u8 % 4;
                    u.anim_t = 0.0;
                }
            } else if let Some((deck, at)) = up {
                if u.deck == deck {
                    let (dx, dz) = (at.0 - u.pos[0], at.1 - u.pos[2]);
                    let l = dx.hypot(dz);
                    let k = if l < 0.3 { 0.0 } else { l.min(1.0) / l };
                    want = [dx * k, dz * k];
                } else {
                    want = self.climb(&u, deck);
                }
            } else {
                let goal = self.game.as_ref().filter(|m| u.squad != NONE && !m.flags.is_empty()).map(|m| &m.flags[m.squads[u.squad as usize].goal]);
                // Near his flag every man has his own place on guard.
                let post = goal.map(|f| {
                    let (a, d) = ((u.seed % 628) as f32 * 0.01, 2.5 + (u.seed / 628 % 80) as f32 * 0.1);
                    [f.pos.0 + a.sin() * d - u.pos[0], f.pos.1 + a.cos() * d - u.pos[2]]
                });
                let left = post.map_or(f32::MAX, |p| p[0].hypot(p[1]));
                let level = goal.is_none_or(|f| (terrain.height(f.pos.0, f.pos.1) - u.pos[1]).abs() < 3.0);
                let station = self.game.as_ref().filter(|_| u.squad != NONE && u.deck == NONE).and_then(|m| self.station(m, &u, def.ranged));
                if let Some(v) = station {
                    want = v;
                    if v == [0.0; 2] {
                        u.yaw = turn(u.yaw, post.map_or(u.yaw, |p| p[0].atan2(p[1])), 4.0 * DT);
                    }
                } else if left < 22.0 && (level || self.owners.is_empty()) {
                    let p = post.unwrap();
                    leap = u.deck != NONE; // down from the terrace
                    if u.seek != [0.0; 2] {
                        want = u.seek;
                    } else {
                    let k = if left < 0.7 { 0.0 } else { (left / 2.0).min(1.0) * 0.8 / left };
                    want = [p[0] * k, p[1] * k];
                    }
                } else {
                    let [mut x, mut z] = terrain.follow(goal.map_or(&self.flow[u.team as usize], |f| &f.flow), &u.pos);
                    if let Some(f) = goal.filter(|_| u.deck != NONE && [x, z] == [0.0; 2]) {
                        // No way leads on from this wall: he jumps.
                        let (dx, dz) = (f.pos.0 - u.pos[0], f.pos.1 - u.pos[2]);
                        let l = dx.hypot(dz).max(1.0);
                        ([x, z], leap) = ([dx / l, dz / l], true);
                    }
                    // A small personal offset keeps columns from marching in one line. On stairs and walls there is no room for it.
                    let narrow = u.deck != NONE || terrain.is_blocked(u.pos[0], u.pos[2]);
                    let a = if narrow { 0.0 } else { ((u.seed % 100) as f32 / 100.0 - 0.5) * 0.7 };
                    want = [x * a.cos() - z * a.sin(), x * a.sin() + z * a.cos()];
                }
            }

            if u.strike >= 0.0 {
                u.strike -= DT;
                if u.strike < 0.0 && u.target == NONE {
                    if let Some(k) = gate {
                        self.hurt_gate(k, def.damage * GATE_HARM);
                    }
                } else if u.strike < 0.0 {
                    let t = self.units[u.target as usize];
                    if def.ranged {
                        self.shoot(&u, &t, &def, i as u32);
                        self.tell(What::Shoot, u.pos, u.kind as f32, 0.0);
                    } else if dist2(&u.pos, &t.pos) < (def.range + 0.6).powi(2) && (u.pos[1] - t.pos[1]).abs() < LEVEL + 0.4 && (skill.miss == 0.0 || self.rand() > skill.miss) {
                        hits.push((u.target as usize, def.damage, u.pos, i as u32));
                    }
                }
            }

            if stunned {
                want = [0.0; 2];
            }
            let push = self.crowd(i, &u, 0.5 * def.scale);
            let s = def.speed;
            for a in 0..2 {
                u.vel[a] += (want[a] * s + push[a] * 5.0 - u.vel[a]) * (10.0 * DT);
            }
            let walk = u.vel;
            let shut = &self.shut[u.team as usize];
            slide(&mut u, &terrain, walk, leap, shut);
            settle(&mut u, &terrain);
            let moving = u.vel[0].hypot(u.vel[1]) > 0.6;
            if moving && !in_range && !stunned {
                u.yaw = turn(u.yaw, u.vel[0].atan2(u.vel[1]), 8.0 * DT);
            }
            let attacking = (ANIM_ATTACK..ANIM_HIT).contains(&u.anim) && u.anim_t < ATTACK_TIME.min(def.interval * 0.9);
            let busy = stunned || attacking && (!moving || u.strike >= 0.0);
            if !busy {
                let a = if moving { ANIM_RUN } else { ANIM_IDLE };
                if a != u.anim {
                    u.anim = a;
                    u.anim_t = (u.seed % 100) as f32 * 0.01;
                }
            }
            self.units[i] = u;
        }
        for (t, dmg, from, by) in hits {
            self.hurt(t, dmg, Some(from), by);
        }
        self.step_arrows(&terrain);
    }

    /// `touch`: only men he could walk up to without changing between ground and wall.
    fn find_target(&self, u: &Unit, range: f32, touch: bool, wing: bool) -> u32 {
        // Growing search rings: most soldiers find someone close and stop early.
        let mut r = 8.0f32;
        loop {
            let r_now = r.min(range);
            let (mut best, mut bd) = (NONE, r_now * r_now);
            self.coarse.each(u.pos[0], u.pos[2], r_now, |j| {
                let o = &self.units[j];
                let level = !touch || (o.deck == NONE) == (u.deck == NONE) || (o.pos[1] - u.pos[1]).abs() < LEVEL;
                if o.team != u.team && level {
                    // Men on the wings go for the bows.
                    let d = dist2(&u.pos, &o.pos) * if wing && DEFS[o.kind as usize].ranged { 0.4 } else { 1.0 };
                    if d < bd {
                        bd = d;
                        best = j as u32;
                    }
                }
            });
            if best != NONE || r_now >= range {
                return best;
            }
            r *= 2.5;
        }
    }

    fn shoot(&mut self, u: &Unit, t: &Unit, def: &UnitDef, by: u32) {
        let from = [u.pos[0], u.pos[1] + 1.5, u.pos[2]];
        let (dx, dz) = (t.pos[0] - from[0], t.pos[2] - from[2]);
        let dist = dx.hypot(dz).max(1.0);
        let speed = if def.interval > 3.0 { 60.0 } else { 38.0 };
        let time = dist / speed;
        let skill = self.skill(u.team);
        let spread = 0.02 * dist * skill.scatter;
        let (ex, ez) = ((self.rand() - 0.5) * spread, (self.rand() - 0.5) * spread);
        let aim = [dx + t.vel[0] * time * skill.lead + ex, t.pos[1] + 1.1 - from[1], dz + t.vel[1] * time * skill.lead + ez];
        self.arrows.push(Arrow {
            pos: from,
            prev: from,
            vel: [aim[0] / time, aim[1] / time + 0.5 * GRAVITY * time, aim[2] / time],
            team: u.team,
            damage: def.damage,
            life: 6.0,
            by,
            fire: false,
        });
    }

    fn step_arrows(&mut self, terrain: &Terrain) {
        let mut arrows = std::mem::take(&mut self.arrows);
        arrows.retain_mut(|a| {
            a.prev = a.pos;
            a.vel[1] -= GRAVITY * DT * if a.fire { 0.45 } else { 1.0 };
            a.life -= DT;
            // Sub-steps of at most about 0.7 m so fast arrows cannot pass through a body.
            for _ in 0..3 {
                let old = a.pos;
                for k in 0..3 {
                    a.pos[k] += a.vel[k] * DT / 3.0;
                }
                // The player's shots meet the buildings as they look, those of the soldiers only their outlines.
                let own = a.by == self.player.id && !self.solid.is_empty();
                let wall = if own { self.solid.crossing(old, a.pos) } else { None };
                if let Some(k) = wall {
                    a.pos = [0, 1, 2].map(|i| old[i] + (a.pos[i] - old[i]) * (k - 0.05).max(0.0));
                }
                let mut hit = NONE;
                let units = &self.units;
                self.fine.each(a.pos[0], a.pos[2], 0.5, |j| {
                    let o = &units[j];
                    let s = DEFS[o.kind as usize].scale;
                    let y = a.pos[1] - o.pos[1];
                    if o.team != a.team && y > 0.0 && y < 1.95 * s && dist2(&a.pos, &o.pos) < (0.45 * s).powi(2) {
                        hit = j as u32;
                    }
                });
                if a.fire && (hit != NONE || wall.is_some() || a.pos[1] <= if own { terrain.height(a.pos[0], a.pos[2]) } else { terrain.cover(a.pos[0], a.pos[2]) }) {
                    a.pos[1] = a.pos[1].max(terrain.height(a.pos[0], a.pos[2]));
                    self.tell(What::Blast, a.pos, BLAST, 0.0);
                    self.burst(a.pos, BLAST, a.damage, a.team, a.by, true);
                    return false;
                }
                // Battlements stop every second arrow.
                if hit != NONE && !own && a.pos[1] > a.prev[1] - 0.3 && self.units[hit as usize].deck != NONE && self.rand() < 0.5 {
                    self.tell(What::Block, a.pos, self.units[hit as usize].kind as f32, 0.0);
                    return false;
                }
                if hit != NONE {
                    let o = &self.units[hit as usize];
                    let head = a.by == self.player.id && a.pos[1] - o.pos[1] > 1.5 * DEFS[o.kind as usize].scale;
                    if head {
                        self.tell(What::Head, a.pos, 0.0, 0.0);
                    }
                    self.hurt(hit as usize, a.damage * if head { HEADSHOT } else { 1.0 }, Some(a.prev), a.by);
                    return false;
                }
                if wall.is_some() {
                    return false;
                }
            }
            a.life > 0.0 && a.pos[1] > if a.by == self.player.id && !self.solid.is_empty() { terrain.height(a.pos[0], a.pos[2]) } else { terrain.cover(a.pos[0], a.pos[2]) }
        });
        self.arrows = arrows;
    }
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

#[cfg(test)]
mod tests {
    use super::*;
    use crate::world::NEIGHBOURS;

    fn battle(n: usize) -> Sim {
        let mut s = Sim::new(Terrain::generate(2048.0, 7), [(1100.0, 1024.0), (1220.0, 1024.0)]);
        for i in 0..n {
            let b = s.base[i % 2];
            s.spawn((i % 2) as u8, [0, 1, 2, 4][i / 2 % 4], b.0, b.1, 30.0);
        }
        s
    }

    #[test]
    fn hits_stagger_and_heavy_hits_knock_down() {
        let mut s = battle(2);
        let front = |s: &Sim| [s.units[0].pos[0] + s.units[0].yaw.sin(), 0.0, s.units[0].pos[2] + s.units[0].yaw.cos()];
        while s.units[0].poise <= 0.0 {
            s.units[0].hp = 100.0;
            let p = front(&s);
            s.hurt(0, 10.0, Some(p), NONE); // may be blocked
        }
        assert!((ANIM_HIT..ANIM_KNOCKDOWN).contains(&s.units[0].anim));
        s.units[0].poise = 0.0;
        s.units[0].hp = 100.0;
        s.hurt(0, 80.0, None, NONE);
        assert_eq!(s.units[0].anim, ANIM_KNOCKDOWN);
        s.hurt(0, 80.0, None, NONE);
        assert_eq!(s.units[0].anim, ANIM_DEATH + 2);
    }

    #[test]
    fn blows_drive_men_back() {
        let mut s = battle(1);
        for (damage, least, most) in [(20.0, 0.5, 1.2), (70.0, 1.6, 3.0)] {
            let u = &mut s.units[0];
            (u.poise, u.stun, u.hp, u.shove, u.vel) = (0.0, 0.0, 1000.0, [0.0; 2], [0.0; 2]);
            let (from, yaw) = (u.pos, u.yaw);
            // From behind, so that it cannot be blocked.
            s.hurt(0, damage, Some([from[0] - yaw.sin(), 0.0, from[2] - yaw.cos()]), NONE);
            for _ in 0..(STAGGER_TIME / DT) as usize {
                s.step();
            }
            let to = s.units[0].pos;
            let moved = (to[0] - from[0]) * yaw.sin() + (to[2] - from[2]) * yaw.cos();
            assert!(moved > least && moved < most, "{damage} damage moved him {moved} m");
        }
    }

    fn conquest(army: u32, pool: i32, limit: f32) -> Sim {
        let m = crate::world::Map::load("L01", 3);
        let mut s = Sim::new(m.terrain, m.bases);
        s.start(&m.flags, [army; 2], &[0.35, 0.25, 0.25, 0.0, 0.15], [pool; 2], limit);
        s
    }

    #[test]
    fn conquest_is_won_by_score() {
        let mut s = conquest(100, 1000, 60.0);
        for _ in 0..30 * 60 * 8 {
            s.step();
            s.events.clear();
            if s.game.as_ref().unwrap().winner >= 0 {
                break;
            }
        }
        let m = s.game.as_ref().unwrap();
        assert!(m.winner >= 0 && m.by_score, "score {:?} kills {:?}", m.score, s.kills);
        assert!(s.kills[0] > 10 && s.kills[1] > 10, "both sides fight: {:?}", s.kills);
    }

    #[test]
    fn conquest_is_won_by_empty_pool() {
        let mut s = conquest(60, 20, 1e9);
        for _ in 0..30 * 60 * 15 {
            s.step();
            s.events.clear();
            if s.game.as_ref().unwrap().winner >= 0 {
                break;
            }
        }
        let m = s.game.as_ref().unwrap();
        assert!(m.winner >= 0 && !m.by_score, "alive {} pool {:?}", s.alive(), m.pool);
    }

    /// Many small fights to the last man on every open map: none may end in a stand-off.
    #[test]
    fn no_stand_offs() {
        let run = |map: &'static str, seed: u32| {
            let m = crate::world::Map::load(map, seed);
            let mut s = Sim::new(m.terrain, m.bases);
            s.hold(&m.owners);
            s.start(&m.flags, [30, 30], &[1.0, 1.0, 1.0, 0.0, 1.0], [10, 10], 1e9);
            let mut old = vec![];
            for t in 0..30 * 60 * 12 {
                s.step();
                s.events.clear();
                if s.game.as_ref().unwrap().winner >= 0 {
                    return None;
                }
                if t == 30 * 60 * 12 - 300 {
                    old = s.units.iter().map(|u| u.pos).collect();
                }
            }
            let g = s.game.as_ref().unwrap();
            let left: Vec<_> = s.units.iter().enumerate().filter(|(_, u)| u.alive).map(|(i, u)| {
                let goal = g.squads[u.squad as usize].goal;
                let f = &g.flags[goal];
                (u.team, u.kind, [u.pos[0] as i32, u.pos[2] as i32], goal, (f.pos.0 - u.pos[0]).hypot(f.pos.1 - u.pos[2]) as i32, (u.pos[0] - old[i][0]).hypot(u.pos[2] - old[i][2]) as i32, f.flow.ground[s.terrain.cell(u.pos[0], u.pos[2])], u.pos[1] as i32, u.deck as i32, u.post as i32, u.hunt as i32, s.terrain.is_blocked(u.pos[0], u.pos[2]))
            }).collect();
            Some(format!("{map} seed {seed} flags {:?}\n   team, kind, place, goal, metres to it, moved in 10 s, flow, height, deck, post, hunt, blocked: {left:?}", g.flags.iter().map(|f| f.owner).collect::<Vec<_>>()))
        };
        let jobs: Vec<_> = ["L01", "L02", "L03", "L03D"].into_iter().flat_map(|m| (1..=8).map(move |s| (m, s))).collect();
        let bad: Vec<String> = std::thread::scope(|t| {
            let hands: Vec<_> = (0..8).map(|k| {
                let mine: Vec<_> = jobs.iter().copied().skip(k).step_by(8).collect();
                t.spawn(move || mine.into_iter().filter_map(|(m, s)| run(m, s)).collect::<Vec<_>>())
            }).collect();
            hands.into_iter().flat_map(|h| h.join().unwrap()).collect()
        });
        assert!(bad.is_empty(), "{} of {} stand-offs\n{}", bad.len(), jobs.len(), bad.join("\n"));
    }

    fn siege(id: &str, army: u32) -> Sim {
        besiege(id, army, 0)
    }

    fn besiege(id: &str, army: u32, race: u32) -> Sim {
        let m = crate::world::Map::of(id, 5, [race; 2]);
        let mut s = Sim::new(m.terrain, m.bases);
        s.hold(&m.owners);
        let mut pool = [400; 2];
        if m.owners.len() == 1 {
            pool[1 - m.owners[0] as usize] = 700;
        }
        s.start(&m.flags, [army; 2], &[0.35, 0.2, 0.3, 0.0, 0.15], pool, 1e9);
        s
    }

    #[test]
    fn archers_man_the_walls_and_gates_fall() {
        for (id, race) in [("L03", 0), ("L03D", 0), ("L04", 0)] {
            walls_and_gates(id, race);
        }
    }

    #[test]
    fn archers_man_the_walls_of_the_elves() {
        walls_and_gates("L03", 1);
        walls_and_gates("L04", 1);
    }

    #[test]
    fn archers_man_the_walls_of_the_dead() {
        walls_and_gates("L03", 2);
        walls_and_gates("L03D", 2);
    }

    fn walls_and_gates(id: &str, race: u32) {
        {
            let mut s = besiege(id, 150, race);
            let (mut manned, mut broken, mut taken) = (0, None, None);
            for t in 0..30 * 60 * 9 {
                s.step();
                s.events.clear();
                manned = manned.max(s.units.iter().filter(|u| u.alive && u.post != NONE && u.deck != NONE).count());
                if broken.is_none() && s.gates.iter().any(|g| g.hp == 0.0) {
                    broken = Some(t / 30);
                }
                let c = &s.terrain.works.castles[0];
                if taken.is_none() && s.game.as_ref().unwrap().flags.iter().any(|f| f.pos == c.flag && f.owner == 1 - s.owners[0] as i8) {
                    taken = Some(t / 30);
                }
            }
            println!("{id} race {race}: {manned} archers on the walls, gate broken after {broken:?} s, castle taken after {taken:?} s, kills {:?}, pool {:?}", s.kills, s.game.as_ref().unwrap().pool);
            assert!(manned >= 12 && (id == "L04" || broken.is_some()), "{id}: {manned} {broken:?}");
        }
    }

    #[test]
    fn ghost_horse_is_fast_and_stays_until_dismissed() {
        let m = crate::world::Map::load("L01", 3);
        let mut s = Sim::new(m.terrain, m.bases);
        assert!(s.enter(4, 0));
        let id = s.player.id as usize;
        let mut run = |horse: bool| {
            let from = s.units[id].pos;
            s.player.input = Input { walk: [1.0, 0.0], yaw: std::f32::consts::FRAC_PI_2, run: true, horse, ..Default::default() };
            for _ in 0..90 {
                s.step();
            }
            s.units[id].pos[0] - from[0]
        };
        let (foot, horse) = (run(false), run(true));
        assert!(horse > foot * 2.0, "{foot} m on foot, {horse} m on the horse");
        for _ in 0..30 * 90 {
            s.player.input.walk = [0.0; 2];
            s.step();
        }
        assert!(s.player.horse);
        for on in [false, true, false] {
            s.player.input.horse = true;
            s.step();
            assert!(s.player.horse == on);
        }
    }

    #[test]
    fn a_saved_battle_goes_on_the_same() {
        for id in ["L01", "L03D"] {
            let mut a = siege(id, 150);
            assert!(a.enter(2, 0));
            for _ in 0..30 * 60 {
                a.step();
            }
            a.player.input = Input::default();
            let text = a.save();
            let m = crate::world::Map::load(id, 5);
            let mut b = Sim::new(m.terrain, m.bases);
            b.hold(&m.owners);
            assert!(!b.restore("{}", &m.flags) && !b.restore(&text[..text.len() / 2], &m.flags));
            assert!(b.restore(&text, &m.flags), "{id}");
            assert!(b.save() == text, "{id}: not the same battle");
            for _ in 0..30 * 60 {
                a.step();
                b.step();
            }
            assert!(a.save() == b.save(), "{id}: goes on differently");
            println!("{id}: {} kB for {} soldiers", text.len() / 1024, a.units.len());
            // On another land it still loads and runs.
            let m = crate::world::Map::load(id, 6);
            let mut c = Sim::new(m.terrain, m.bases);
            c.hold(&m.owners);
            assert!(c.restore(&text, &m.flags));
            for _ in 0..30 * 20 {
                c.step();
            }
        }
    }

    #[test]
    fn wounds_close_at_rest() {
        let m = crate::world::Map::load("L01", 3);
        let mut s = Sim::new(m.terrain, m.bases);
        assert!(s.enter(4, 0));
        let id = s.player.id as usize;
        let full = s.units[id].hp;
        let wait = |s: &mut Sim, seconds: f32, walk: f32| {
            let hp = s.units[id].hp;
            for _ in 0..(seconds / DT) as usize {
                s.player.input.walk = [walk, 0.0];
                s.step();
            }
            s.units[id].hp - hp
        };
        s.hurt(id, 150.0, None, NONE);
        assert_eq!(wait(&mut s, REST - 0.5, 0.0), 0.0);
        assert!(wait(&mut s, 3.0, 0.0) > full * 0.1);
        assert_eq!(wait(&mut s, 6.0, 1.0), 0.0, "not while walking");
        s.hurt(id, 1.0, None, NONE);
        assert_eq!(wait(&mut s, 3.0, 0.0), 0.0, "a wound starts the wait again");
        wait(&mut s, 30.0, 0.0);
        assert_eq!(s.units[id].hp, full);
    }

    #[test]
    fn player_climbs_the_wall_and_jumps_down() {
        for race in 0..3 {
            climbs(race);
        }
    }

    fn climbs(race: u32) {
        let m = crate::world::Map::of("L03D", 5, [race; 2]);
        let mut s = Sim::new(m.terrain, m.bases);
        s.hold(&m.owners);
        assert!(s.enter(2, 0));
        let id = s.player.id as usize;
        for r in 0..s.terrain.works.ramps.len() {
            let ramp = s.terrain.works.ramps[r].clone();
            let y = s.terrain.height(ramp.foot.0, ramp.foot.1);
            s.units[id].pos = [ramp.foot.0, y, ramp.foot.1];
            s.units[id].hp = 80.0;
            for _ in 0..30 * 12 {
                match ramp.lead(&s.units[id].pos, true) {
                    Some(v) => s.player.input.walk = v,
                    None => break,
                }
                s.step();
            }
            assert!(s.units[id].deck != NONE && s.units[id].pos[1] > y + 5.5, "race {race} stairs {r}: stuck at {:?}, foot {y} {:?}", s.units[id].pos, ramp.foot);
        }
        // Off the inner edge: he falls six metres and takes no harm.
        let c = s.terrain.works.castles[0].centre;
        if race == 1 {
            // The last stairs lead to a bridge; from the first ones on the wall it is a jump.
            let ramp = s.terrain.works.ramps[0].clone();
            let at = s.terrain.works.decks[ramp.exit as usize].at;
            s.units[id].pos = [at.0, s.terrain.works.decks[ramp.exit as usize].y, at.1];
        }
        for _ in 0..60 {
            let p = s.units[id].pos;
            let (dx, dz) = (c.0 - p[0], c.1 - p[2]);
            s.player.input.walk = if dx.abs() > dz.abs() { [dx.signum(), 0.0] } else { [0.0, dz.signum()] };
            s.step();
        }
        assert!(s.units[id].deck == NONE && s.units[id].hp > 79.0 && s.units[id].alive, "race {race}: {:?} hp {}", s.units[id].pos, s.units[id].hp);
    }

    #[test]
    fn hero_uses_all_his_arms() {
        for item in 0..4u8 {
            let m = crate::world::Map::load("L01", 3);
            let mut s = Sim::new(m.terrain, m.bases);
            assert!(s.enter(HERO, 0));
            let [x, y, z] = s.units[s.player.id as usize].pos;
            let foes: Vec<usize> = (0..6).map(|k| {
                let id = s.spawn(1, 0, x, z, 0.0) as usize;
                s.units[id].pos = [x - 1.5 + 0.6 * k as f32, y, z + if item % 2 == 0 { 2.0 } else { 9.0 }];
                s.units[id].prev = s.units[id].pos;
                id
            }).collect();
            s.take(item);
            s.player.input.yaw = 0.0;
            s.player.input.pitch = -0.08;
            s.player.wait = [0.0; 4];
            s.units[s.player.id as usize].cooldown = 0.0;
            s.player.input.attack = 1.0;
            for _ in 0..40 {
                s.step();
            }
            let hurt = foes.iter().filter(|f| s.units[**f].hp < 100.0).count();
            assert!(hurt >= [1, 1, 5, 5][item as usize], "arm {item}: {hurt} hurt");
        }
    }

    #[test]
    fn player_walks_blocks_strikes_and_dies() {
        let m = crate::world::Map::load("L01", 3);
        let mut s = Sim::new(m.terrain, m.bases);
        assert!(s.enter(0, 0));
        let id = s.player.id as usize;
        let from = s.units[id].pos;
        s.player.input.walk = [1.0, 0.0];
        for _ in 0..30 {
            s.step();
        }
        assert!(s.units[id].pos[0] - from[0] > 3.0);
        s.player.input = Input::default(); // faces +Z
        let foe = s.spawn(1, 0, 0.0, 0.0, 0.0) as usize;
        let place = |s: &mut Sim, foe: usize| {
            let p = s.units[id].pos;
            s.units[foe].pos = [p[0], p[1], p[2] + 1.5];
            s.units[foe].cooldown = 9.0;
        };
        for _ in 0..4 {
            place(&mut s, foe);
            s.player.input.attack = 1.0;
            for _ in 0..30 {
                s.step();
            }
        }
        assert!(!s.units[foe].alive && s.player.kills == 1);
        let ahead = [s.units[id].pos[0], 0.0, s.units[id].pos[2] + 1.0];
        s.player.input.block = true;
        let hp = s.units[id].hp;
        s.hurt(id, 50.0, Some(ahead), NONE);
        assert!(hp - s.units[id].hp < 12.0, "a block saves most of the blow");
        s.player.input.block = false;
        s.hurt(id, 900.0, Some(ahead), NONE);
        assert!(s.player.id == NONE && s.player.deaths == 1);
    }

    #[test]
    fn same_seed_same_map() {
        assert!(Terrain::generate(512.0, 3).h == Terrain::generate(512.0, 3).h);
        assert!(Terrain::generate(512.0, 3).h != Terrain::generate(512.0, 4).h);
    }

    #[test]
    fn flow_field_leads_to_goal() {
        let t = Terrain::generate(2048.0, 7);
        let f = t.flow_field((1220.0, 1024.0), f32::MAX).ground;
        let (mut x, mut z) = (400.0f32, 1024.0f32); // other side of the river
        for _ in 0..5000 {
            let k = f[t.cell(x, z)];
            if k == 0 {
                break;
            }
            let (dx, dz) = NEIGHBOURS[k as usize - 1];
            x += dx as f32 * 4.0;
            z += dz as f32 * 4.0;
            assert!(!t.is_blocked(x, z));
        }
        assert!((x - 1220.0).hypot(z - 1024.0) < 8.0, "ended at {x} {z}");
    }

    #[test]
    fn battle_has_a_winner_and_no_bad_numbers() {
        let mut s = battle(200);
        for _ in 0..30 * 240 {
            s.step();
        }
        assert!(s.units.iter().all(|u| u.pos.iter().all(|v| v.is_finite())));
        let a = s.units.iter().filter(|u| u.alive && u.team == 0).count();
        let b = s.units.iter().filter(|u| u.alive && u.team == 1).count();
        assert!(a == 0 || b == 0, "still {a} v {b}");
        assert_eq!(s.kills[0] + s.kills[1] + (a + b) as u32, 200);
    }

    #[test]
    fn reinforcements_keep_the_army_size() {
        let mut s = battle(1000);
        s.reinforce = true;
        for _ in 0..30 * 60 {
            s.step();
        }
        assert_eq!(s.alive(), 1000);
        assert!(s.kills[0] > 20 && s.kills[1] > 20, "{:?}", s.kills);
    }

    /// Both sides alike on open land; returns men lost by each side and flags held at the end.
    fn duel(id: &str, level: u8, mode: u8, seconds: u32) -> Sim {
        let m = crate::world::Map::of(id, 5, [0; 2]);
        let mut s = Sim::new(m.terrain, m.bases);
        s.hold(&m.owners);
        (s.level, s.mode) = (level, mode);
        let pool = if mode == 2 { [0; 2] } else { [400; 2] };
        s.start(&m.flags, [120, 120], &[0.36, 0.24, 0.22, 0.0, 0.18], pool, 500.0);
        for _ in 0..30 * seconds {
            s.step();
            if s.game.as_ref().unwrap().winner >= 0 {
                break;
            }
        }
        s
    }

    #[test]
    fn harder_enemies_kill_more() {
        let kills = |level| { let s = duel("L01", level, 1, 240); eprintln!("level {level}: kills {:?} score {:?}", s.kills, s.game.as_ref().unwrap().score); s.kills[1] as f32 / s.kills[0].max(1) as f32 };
        let (easy, middle, hard) = std::thread::scope(|t| { let h = [1, 3, 5].map(|l| t.spawn(move || kills(l))); let v: Vec<f32> = h.into_iter().map(|h| h.join().unwrap()).collect(); (v[0], v[1], v[2]) });
        assert!(easy < 0.75 && easy < middle && middle < hard && hard > 1.25, "{easy} {middle} {hard}");
    }

    #[test]
    fn every_mode_ends() {
        std::thread::scope(|t| {
            for (id, mode, seconds) in [("L01", 2, 900), ("L02", 2, 900), ("L01", 3, 301), ("L03D", 4, 901), ("L03", 5, 901), ("L04", 6, 901)] {
                t.spawn(move || {
                    let s = duel(id, 3, mode, seconds);
                    let m = s.game.as_ref().unwrap();
                    eprintln!("mode {mode} {id}: winner {} after {:.0} s, kills {:?} pool {:?}", m.winner, s.tick as f32 * DT, s.kills, m.pool);
                    if m.winner < 0 {
                        let v: Vec<_> = s.units.iter().filter(|u| u.alive).map(|u| (u.team, u.kind, u.pos[0] as i32, u.pos[2] as i32, if u.squad == NONE { 9 } else { m.squads[u.squad as usize].goal }, u.target)).collect();
                        eprintln!("{:?} fronts {:?} {v:?}", m.flags.iter().map(|f| (f.pos, f.owner)).collect::<Vec<_>>(), m.fronts.iter().map(|q| (q.stage, q.time, q.men)).collect::<Vec<_>>());
                    }
                    assert!(m.winner >= 0 || mode == 6, "mode {mode} on {id} has no end");
                });
            }
        });
    }

    #[test]
    fn fire_clings_and_heads_are_soft() {
        let mut s = Sim::new(Terrain::generate(256.0, 3), [(60.0, 60.0), (200.0, 200.0)]);
        assert!(s.enter(HERO, 0));
        let p = s.units[s.player.id as usize].pos;
        let near = s.spawn(1, 5, p[0], p[2] + 30.0, 0.0) as usize;
        let at = s.units[near].pos;
        s.fine.rebuild(&s.units);
        s.burst(at, BLAST, 20.0, 0, s.player.id, true);
        let hp = s.units[near].hp;
        for _ in 0..90 {
            s.step();
        }
        assert!(s.units[near].burn > 0.0 && s.units[near].hp < hp - 30.0);
        let shot = |s: &mut Sim, y: f32| {
            let id = s.spawn(1, 10, p[0], p[2] + 30.0, 0.0) as usize;
            let (at, hp, by, k) = (s.units[id].pos, s.units[id].hp, s.player.id, DEFS[10].scale);
            let pos = [at[0], at[1] + y * k, at[2] - 1.2];
            s.fine.rebuild(&s.units);
            s.arrows = vec![Arrow { pos, prev: pos, vel: [0.0, 0.0, 40.0], team: 0, damage: 20.0, life: 2.0, by, fire: false }];
            let t = s.terrain.clone();
            s.step_arrows(&t);
            let harm = hp - s.units[id].hp;
            s.units[id].alive = false;
            harm
        };
        let (body, head) = (shot(&mut s, 1.0), shot(&mut s, 1.7));
        assert!(body > 0.0 && (head / body - HEADSHOT).abs() < 0.1, "{body} {head}");
    }
}
