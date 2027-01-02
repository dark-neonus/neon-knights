//! Godot binding for the battle simulation.
mod beast_bones;
mod chart;
mod crowd;
mod fires;
mod hold;
mod marks;
pub mod land;
pub mod sim;

use godot::prelude::*;
use crowd::{Clip, Crowd, Eye};
use hold::Hold;
use sim::{Event, Input, Sim, What};
use land::world::{Map, Terrain};

struct NkNative;

#[gdextension]
unsafe impl ExtensionLibrary for NkNative {}

#[derive(GodotClass)]
#[class(base = RefCounted, init)]
struct BattleSim {
    sim: Hold,
    crowd: Crowd,
    marks: [marks::Marks; 2],
    /// Where the picture was last drawn from.
    #[init(val = Vector3::ZERO)]
    eye: Vector3,
    /// Deaths far away, to report some of them.
    dead: u32,
    flags: Vec<(f32, f32)>,
    owners: Vec<u8>,
    shapes: std::collections::HashMap<String, Vec<[f32; 3]>>,
    saving: Option<std::sync::mpsc::Receiver<String>>,
    recalling: Option<std::sync::mpsc::Receiver<Vec<(u32, String)>>>,
}

#[godot_api]
impl BattleSim {
    #[func]
    fn setup(&mut self, size: f32, seed: u32, base_a: Vector2, base_b: Vector2) {
        self.sim = Hold::new(Sim::new(Terrain::generate(size, seed), [(base_a.x, base_a.y), (base_b.x, base_b.y)]));
    }

    /// Loads a map from SPEC section 8. Obstacles may be added until the first step.
    #[func]
    fn setup_map(&mut self, id: GString, seed: u32, own_race: u32, enemy_race: u32) {
        let m = Map::of(&id.to_string(), seed, [own_race, enemy_race]);
        let mut s = Sim::new(m.terrain, m.bases);
        s.hold(&m.owners);
        s.lay_places(&m.flags);
        s.raise_gates(&m.flags);
        self.owners = m.owners;
        self.sim = Hold::new(s);
        self.flags = m.flags;
    }

    #[func]
    fn map_size(&self) -> f32 {
        self.sim.as_ref().map_or(0.0, |s| s.terrain.size)
    }

    /// The stone gates (sim/ember.rs): `pos`, `yaw`, `flag` (-1: none), `team` whose base it stands at (2: none).
    #[func]
    fn rings(&self) -> Array<VarDictionary> {
        let s = self.sim.as_ref().expect("setup first");
        s.rings.iter().map(|g| vdict! { "pos" => Vector3::from_array(g.pos), "yaw" => g.yaw, "flag" => g.flag as i32, "team" => g.team as i32 }).collect()
    }

    #[func]
    fn places(&self) -> VarDictionary {
        let s = self.sim.as_ref().expect("setup first");
        let at = |p: &(f32, f32)| Vector3::new(p.0, s.terrain.height(p.0, p.1), p.1);
        let bases: Array<Vector3> = s.base.iter().map(at).collect();
        let flags: Array<Vector3> = self.flags.iter().map(at).collect();
        vdict! { "bases" => &bases, "flags" => &flags }
    }

    /// The places worth a small party, see sim/places.rs. `kind`: 0 camp, 1 shrine, 2 watchtower, 3 relic; `owner`: -1, 0, 1; `progress`: 1 is ours, -1 theirs; `boon`: gift of a relic (health, mana, speed, damage, piercing arrows).
    #[func]
    fn sites(&self) -> Array<VarDictionary> {
        let s = self.sim.as_ref().expect("setup first");
        s.places.iter().map(|p| vdict! {
            "kind" => p.kind as i32, "pos" => Vector3::from_array(p.pos), "radius" => p.radius, "owner" => p.owner as i32, "progress" => p.progress, "boon" => p.boon as i32, "gone" => p.gone, "top" => Vector2i::new(p.top[0] as i32, p.top[1] as i32),
        }).collect()
    }

    /// Parts of all castles: id without the race letter, place, turn in degrees, scale, team, castle and gate (-1 for none).
    #[func]
    fn castle_pieces(&self) -> Array<VarDictionary> {
        let s = self.sim.as_ref().expect("setup first");
        s.terrain.works.pieces.iter().map(|p| vdict! {
            "id" => p.id, "pos" => Vector3::from_array(p.pos), "yaw" => p.yaw, "scale" => Vector3::from_array(p.scale),
            "team" => self.owners.get(p.castle as usize).copied().unwrap_or(2) as i32, "castle" => p.castle as i32, "gate" => p.gate as i32,
        }).collect()
    }

    /// Middle, half width, height of the outer ward, front direction and team of each castle.
    #[func]
    fn castles(&self) -> Array<VarDictionary> {
        let s = self.sim.as_ref().expect("setup first");
        s.terrain.works.castles.iter().zip(&self.owners).map(|(c, t)| vdict! {
            "centre" => Vector3::new(c.centre.0, c.level, c.centre.1), "half" => c.half, "front" => Vector2::new(c.turn.0, c.turn.1), "team" => *t as i32, "race" => c.race as i32,
        }).collect()
    }

    /// Three numbers per gate: strength left from 0 to 1, open, team.
    #[func]
    fn gates(&self) -> PackedFloat32Array {
        self.sim.iter().flat_map(|s| &s.gates).flat_map(|g| [g.hp / 3000.0, g.open as u8 as f32, g.team as f32]).collect()
    }

    /// Strength left of every piece of the castles, from 0 to 1.
    #[func]
    fn bridge_spans(&self) -> PackedFloat32Array {
        self.sim.iter().flat_map(|s| s.terrain.span_state()).collect()
    }

    /// A camp thing has been broken: nothing round stands there any more.
    #[func]
    fn remove_obstacle(&mut self, x: f32, z: f32) {
        if let Some(s) = self.sim.as_mut() {
            let t = std::sync::Arc::make_mut(&mut s.terrain);
            let c = t.cell(x, z);
            t.trunks[c].retain(|q| (q[0] - x).hypot(q[1] - z) > 0.5);
        }
    }

    #[func]
    fn walls(&self) -> PackedFloat32Array {
        self.sim.iter().flat_map(|s| s.wall_state()).collect()
    }

    /// Places of the living soldiers of a team, without the player: for the minimap and to show the last enemies.
    /// Of a large army only one man in every 5 m, closer than the dots of the map can show.
    #[func]
    fn soldiers(&self, team: u8) -> PackedVector3Array {
        let Some(s) = self.sim.as_ref() else { return PackedVector3Array::new() };
        let mut all: Vec<Vector3> = s.units.iter().enumerate().filter(|(i, u)| u.alive && u.team == team && *i as u32 != s.player.id && !sim::civil(u)).map(|(_, u)| Vector3::from_array(u.pos)).collect();
        if all.len() > 300 {
            let mut taken = std::collections::HashSet::new();
            all.retain(|p| taken.insert(((p.x / 5.0) as u32, (p.z / 5.0) as u32)));
        }
        all.into()
    }

    /// Those of `soldiers` whom the other side sees now: the map under the fog of war.
    #[func]
    fn spotted(&self, team: u8) -> PackedVector3Array {
        let Some(s) = self.sim.as_ref() else { return PackedVector3Array::new() };
        let clear = s.clear(1 - team as usize);
        self.soldiers(team).as_slice().iter().copied().filter(|p| s.in_clear(&clear, &p.to_array())).collect()
    }

    /// Does a side see this place now?
    #[func]
    fn sees(&self, team: u8, x: f32, z: f32) -> bool {
        self.sim.as_ref().is_none_or(|s| s.in_clear(&s.clear(team as usize), &[x, 0.0, z]))
    }

    /// The fog of war of a side, 0 clear to 255 for every plot of `fog_plot` metres. `old`: the last one, which goes over to the new by `step`.
    #[func]
    fn fog(&self, team: u8, old: PackedByteArray, step: u8) -> PackedByteArray {
        let Some(s) = self.sim.as_ref() else { return PackedByteArray::new() };
        let old = old.as_slice();
        s.clear(team as usize).iter().enumerate().map(|(k, c)| {
            let to = if *c { 0 } else { 255u8 };
            old.get(k).map_or(to, |o| if to > *o { o.saturating_add(step) } else { o.saturating_sub(step) })
        }).collect()
    }

    #[func]
    fn fog_plot() -> f32 { sim::eyes::PLOT }

    /// The groups of a team that hold together, see sim/bands.rs: name, men, at (x, z), hull (convex, x and z).
    #[func]
    fn bands(&self, team: u8) -> Array<VarDictionary> {
        self.sim.iter().flat_map(|s| s.bands(team)).map(|b| {
            let hull: PackedVector2Array = b.hull.iter().map(|p| Vector2::new(p.0, p.1)).collect();
            vdict! { "name" => b.name.as_str(), "men" => b.men as i32, "at" => Vector2::new(b.at.0, b.at.1), "hull" => &hull }
        }).collect()
    }

    /// The groups an order of the commander calls by name, see sim/bands.rs: one lot, or left and right.
    #[func]
    fn called(&self, team: u8, order: u8) -> Array<PackedStringArray> {
        self.sim.iter().flat_map(|s| s.called(team, order)).map(|l| l.iter().map(GString::from).collect::<PackedStringArray>()).collect()
    }

    /// Where the hero of a team is, the player excepted; w: 1 if he lives.
    #[func]
    fn hero_at(&self, team: u8) -> Vector4 {
        let Some(s) = self.sim.as_ref() else { return Vector4::ZERO };
        let copies: Vec<*const sim::Unit> = s.guards().map(|g| g.0 as *const _).collect();
        s.units.iter().enumerate().find(|(i, u)| u.alive && u.team == team && u.kind == sim::HERO && *i as u32 != s.player.id && !copies.contains(&(*u as *const _))).map_or(Vector4::ZERO, |(_, u)| Vector4::new(u.pos[0], u.pos[1], u.pos[2], 1.0))
    }

    /// What the hero has learned, a rank for every skill of magic.rs.
    #[func]
    fn learn(&mut self, ranks: PackedByteArray) {
        if let Some(s) = self.sim.as_mut() {
            s.learn(ranks.as_slice());
        }
    }

    /// Cheats: no harm to the player, hardly any waiting.
    #[func]
    fn cheat(&mut self, on: bool) {
        if let Some(s) = self.sim.as_mut() {
            s.magic.heroes[0].cheat = on;
        }
    }

    /// Uses an active skill, 1 to 19 in the order of `ACTIVE`.
    #[func]
    fn cast(&mut self, skill: u8) {
        if let Some(s) = self.sim.as_mut() {
            s.magic.heroes[0].cast = skill;
        }
    }

    /// The point looked at, for a skill that is chosen now and cast later with `cast_at`.
    #[func]
    fn looked_at(&mut self, yaw: f32, pitch: f32) -> Vector3 {
        self.sim.as_mut().and_then(|s| s.looked_at(yaw, pitch)).map_or(Vector3::ZERO, Vector3::from_array)
    }

    /// As `cast`, at a point instead of where the player looks now.
    #[func]
    fn cast_at(&mut self, skill: u8, at: Vector3) {
        if let Some(s) = self.sim.as_mut() {
            (s.magic.heroes[0].cast, s.magic.heroes[0].mark) = (skill, Some([at.x, at.y, at.z]));
        }
    }

    /// Share of the waiting time left of each active skill.
    #[func]
    fn skill_waits(&self) -> PackedFloat32Array {
        self.sim.iter().flat_map(|s| (0..sim::magic::ACTIVES).map(|k| s.magic.heroes[0].wait[k] / sim::magic::ACTIVE[k].1)).collect()
    }

    /// The player's mana, the most he can have, seconds left as a giant and unseen, whether he has wings, seconds left of a dash, share of the wait for the next one.
    #[func]
    fn magic_state(&self) -> PackedFloat32Array {
        self.sim.iter().flat_map(|s| {
            let h = &s.magic.heroes[0];
            [h.mana, h.most(), h.giant, h.unseen, h.winged as u8 as f32, h.dash, (h.dash_wait / sim::magic::DASH[3]).clamp(0.0, 1.0)]
        }).collect()
    }

    /// The enemy's hero between two ticks: 1 if he is on the field, x, y, z, share of his health, seconds until he returns, 1 with wings or 2 on his horse, yaw, speed. Empty without one.
    #[func]
    fn enemy_hero(&self, f: f32) -> PackedFloat32Array {
        self.sim.iter().flat_map(|s| s.enemy_hero(f)).flatten().collect()
    }

    /// The summoned between two ticks, seven numbers each: x, y, z, yaw, height, team, 1 for a spirit.
    #[func]
    fn guards(&self, f: f32) -> PackedFloat32Array {
        self.sim.iter().flat_map(|s| s.guards()).flat_map(|(u, g)| {
            let l = |k: usize| u.prev[k] + (u.pos[k] - u.prev[k]) * f;
            [l(0), l(1), l(2), u.yaw, sim::DEFS[u.kind as usize].tall * g.size, u.team as f32, g.spirit as u8 as f32]
        }).collect()
    }

    /// Magic that lies on the field, ten numbers each: skill, team, x, y, z, yaw, age, seconds left, size, own number.
    #[func]
    fn zones(&self) -> PackedFloat32Array {
        self.sim.iter().flat_map(|s| &s.magic.zones).flat_map(|z| [z.skill as f32, z.team as f32, z.at[0], z.at[1], z.at[2], z.yaw, z.age, z.left, z.size, z.number as f32]).collect()
    }

    /// Share of the way between two points after which something built is hit, or 2.
    #[func]
    fn strikes(&self, a: Vector3, b: Vector3) -> f32 {
        self.sim.as_ref().filter(|s| !s.solid.is_empty()).and_then(|s| s.solid.crossing(a.to_array(), b.to_array())).unwrap_or(2.0)
    }

    /// Share of the way from `a` to `b` that a camera can go without entering land, cave walls, towers or buildings.
    #[func]
    fn camera_room(&self, a: Vector3, b: Vector3) -> f32 {
        self.sim.as_ref().map_or(1.0, |s| s.camera_room(a.to_array(), b.to_array()))
    }

    /// Places just above the heads of a team's living men, without the player and the beasts: for the marks. Only men around the player, at most `SLOTS`;
    /// everyone keeps his place in the list, so that two ticks can be compared, and empty places lie deep under the ground.
    #[func]
    fn heads(&mut self, team: u8) -> PackedVector3Array {
        self.sim.as_ref().map_or(PackedVector3Array::new(), |s| self.marks[team as usize & 1].follow(s, team, self.eye))
    }

    /// Every beast, living or lately fallen, between two ticks. Ten numbers each: number of the unit, team, x, y, z, yaw, animation state, seconds in it, speed along x and z.
    #[func]
    fn beasts(&self, f: f32) -> PackedFloat32Array {
        self.beast_rows(f, f32::MAX)
    }

    /// The same for those near the camera. Once this has been asked for, those further away are drawn with the crowd.
    #[func]
    fn beasts_near(&mut self, f: f32) -> PackedFloat32Array {
        self.crowd.far_beasts = true;
        self.beast_rows(f, crowd::BEAST_DIST)
    }

    /// For tests: place of a team's first beast.
    #[func]
    fn beast_at(&self, team: u8) -> Vector3 {
        self.sim.iter().flat_map(|s| &s.units).find(|u| u.alive && u.team == team && u.kind == sim::BEAST).map_or(Vector3::new(f32::INFINITY, f32::INFINITY, f32::INFINITY), |u| Vector3::from_array(u.pos))
    }

    /// For tests: strikes a piece of a castle.
    #[func]
    fn hit_wall(&mut self, piece: u32, damage: f32) {
        self.sim.as_mut().expect("setup first").hurt_wall(piece as usize, damage);
    }

    /// Seven numbers per ladder: foot, where it leans, and how far it stands up from 0 to 1.
    #[func]
    fn ladders(&self) -> PackedFloat32Array {
        self.sim.iter().flat_map(|s| s.ladders.iter().flat_map(|l| {
            let p = s.spot(l);
            [p.foot[0], p.foot[1], p.foot[2], p.rim[0], p.rim[1], p.rim[2], l.up]
        })).collect()
    }

    /// Eleven numbers per siege engine: kind (0 catapult, 1 trebuchet, 2 ram), team, x, y, z, yaw, share of health, seconds since it was released, share still to load, metres rolled, hands at work.
    #[func]
    fn engines(&self) -> PackedFloat32Array {
        self.sim.iter().flat_map(|s| &s.engines).flat_map(|e| {
            let m = &sim::engines::MAKES[e.kind as usize];
            [e.kind as f32, e.team as f32, e.pos[0], e.pos[1], e.pos[2], e.yaw, (e.hp / m.hp).max(0.0), e.fired, (e.wait / m.reload).clamp(0.0, 1.0), e.rolled, e.hands as f32]
        }).collect()
    }

    /// Stones in the air, between two ticks.
    #[func]
    fn stones(&self, f: f32) -> PackedVector3Array {
        self.sim.iter().flat_map(|s| &s.stones).map(|a| {
            let l = |i: usize| a.prev[i] + (a.pos[i] - a.prev[i]) * f;
            Vector3::new(l(0), l(1), l(2))
        }).collect()
    }

    /// Place for riders on a team's beasts: half width, height, half length, middle.
    #[func]
    fn set_tower(&mut self, team: u32, tower: PackedFloat32Array) {
        let towers = &mut self.sim.as_mut().expect("setup first").towers;
        towers[team as usize] = std::array::from_fn(|k| tower.get(k).unwrap_or(0.0) * sim::GREAT);
    }

    #[func]
    fn set_basket(&mut self, team: u32, basket: PackedFloat32Array) {
        let baskets = &mut self.sim.as_mut().expect("setup first").baskets;
        baskets[team as usize] = std::array::from_fn(|k| basket.get(k).unwrap_or(0.0) * sim::GREAT);
    }

    #[func]
    fn set_deck(&mut self, team: u32, deck: Vector4) {
        self.sim.as_mut().expect("setup first").decks[team as usize] = [deck.x, deck.y, deck.z, deck.w].map(|v| v * sim::GREAT);
    }

    /// Every bridge, platform and wall walk of the plans, nine numbers each: both ends, half width, solid below, castle.
    #[func]
    fn walks(&self) -> PackedFloat32Array {
        self.sim.iter().flat_map(|s| s.terrain.works.walks()).flatten().collect()
    }

    /// The roads of the ground picture, see land/roads.rs.
    #[func]
    fn set_roads(&mut self, mask: PackedByteArray, side: u32) {
        let s = self.sim.as_mut().expect("setup first");
        std::sync::Arc::make_mut(&mut s.terrain).set_roads(mask.as_slice(), side as usize);
    }

    /// Height of the ground, stairs or wall top under a point.
    #[func]
    fn floor(&self, x: f32, y: f32, z: f32) -> f32 {
        self.sim.as_ref().expect("setup first").terrain.floor(x, z, y)
    }

    #[func]
    fn add_obstacle(&mut self, x: f32, z: f32, radius: f32) {
        let s = self.sim.as_mut().expect("setup first");
        std::sync::Arc::make_mut(&mut s.terrain).add_trunk(x, z, radius);
    }

    /// A trunk (upright, `radius`, `half` its height) or a crown of leaves that stops arrows, where it is drawn.
    #[func]
    fn add_cover(&mut self, at: Vector3, radius: f32, half: f32, crown: bool) {
        let s = self.sim.as_mut().expect("setup first");
        std::sync::Arc::make_mut(&mut s.terrain).woods.add([at.x, at.y, at.z], radius, half, crown);
    }

    /// 0 bright day to 1 darkest night.
    #[func]
    fn set_dark(&mut self, share: f32) {
        if let Some(s) = self.sim.as_mut() {
            s.set_dark(share);
        }
    }

    #[func]
    fn set_lamps(&mut self, lamps: PackedVector4Array) {
        if let Some(s) = self.sim.as_mut() {
            s.set_lamps(&lamps.as_slice().iter().map(|l| [l.x, l.y, l.z, l.w]).collect::<Vec<_>>());
        }
    }

    /// Snow or storm: placed torches burn out sooner (rain is already known).
    #[func]
    fn set_wet(&mut self, wet: bool) {
        if let Some(s) = self.sim.as_mut() {
            s.torches.wet = wet;
        }
    }

    /// The player sticks a torch into the ground; false if he cannot now.
    #[func]
    fn player_torch(&mut self) -> bool {
        self.sim.as_mut().is_some_and(|s| s.player_torch())
    }

    /// Seconds until he has the next one.
    #[func]
    fn torch_wait(&self) -> f32 {
        self.sim.as_ref().map_or(0.0, |s| s.torches.wait)
    }

    /// Torches within `reach` of `at` for torches.gd: x, y, z, yaw, strength, held, team.
    #[func]
    fn torches(&self, at: Vector3, reach: f32, f: f32) -> PackedFloat32Array {
        self.sim.as_ref().map_or_else(PackedFloat32Array::new, |s| s.torches(at.to_array(), reach, f).as_slice().into())
    }

    /// Draws all torches, see fires.rs. `mms`: brands, flames of both sides, glows. Gives the lamps: x, y, z, strength, team.
    #[func]
    fn draw_torches(&self, mms: Array<Gd<godot::classes::MultiMesh>>, eye: Vector3, f: f32, time: f32, ours: Color, theirs: Color) -> PackedFloat32Array {
        let Some(s) = self.sim.as_ref() else { return PackedFloat32Array::new() };
        let mut all: Vec<_> = mms.iter_shared().collect();
        let [a, b, c, d] = &mut all[..] else { return PackedFloat32Array::new() };
        fires::torches(s, eye, f, time, [ours, theirs], [a, b, c, d]).into()
    }

    /// Milliseconds the last tick took.
    #[func]
    fn last_tick(&self) -> f32 {
        self.sim.last.get()
    }

    /// Banners of last stands: team, x, y, z, seconds left.
    #[func]
    fn banners(&self) -> PackedFloat32Array {
        self.sim.as_ref().map_or_else(PackedFloat32Array::new, |s| s.banners().as_slice().into())
    }

    #[func]
    fn set_clouds(&mut self, bytes: PackedByteArray, side: u32, metres: f32, offset: Vector2, strength: f32) {
        if let Some(s) = self.sim.as_mut() {
            s.set_clouds(bytes.as_slice(), side as usize, metres, (offset.x, offset.y), strength);
        }
    }

    /// How well a place is lit, 0 to 1.
    #[func]
    fn lit(&self, x: f32, z: f32) -> f32 {
        self.sim.as_ref().map_or(1.0, |s| s.lit(x, z))
    }

    /// Starts Conquest. `mix` is the share of each unit kind; army and pool are per team.
    #[func]
    fn start(&mut self, army: Vector2i, mix: PackedFloat32Array, pool: Vector2i, limit: f32) {
        let s = self.sim.as_mut().expect("setup first");
        let mut mix = mix.to_vec();
        if mix.len() <= sim::groups::CAPTAIN as usize && army.x.min(army.y) >= 30 {
            let all: f32 = mix.iter().sum();
            mix.resize(sim::groups::CAPTAIN as usize, 0.0);
            mix.push(all / 36.0); // a captain for every 36 men
        }
        s.start(&self.flags, [army.x as u32, army.y as u32], &mix, [pool.x, pool.y], limit);
    }

    /// Starts Conquest with the number of soldiers of every kind, U01 first, for each team.
    #[func]
    fn start_counts(&mut self, own: PackedInt32Array, enemy: PackedInt32Array, pool: Vector2i, limit: f32) {
        let s = self.sim.as_mut().expect("setup first");
        s.start_counts(&self.flags, [own, enemy].map(|c| c.as_slice().iter().map(|n| (*n).max(0) as u32).collect()), [pool.x, pool.y], limit);
        s.settle_people();
    }

    /// The whole battle, packed, for a file.
    #[func]
    fn save_battle(&mut self) -> PackedByteArray {
        self.sim.as_mut().map_or(PackedByteArray::new(), |s| PackedByteArray::from(s.save().into_bytes()))
    }

    /// Copies the battle; another thread turns the copy into what `save_battle` gives, for `take_save`.
    #[func]
    fn begin_save(&mut self) {
        let Some(copy) = self.sim.as_ref().map(|s| s.copy()) else { return };
        let (tx, rx) = std::sync::mpsc::channel();
        std::thread::spawn(move || tx.send(copy.text()));
        self.saving = Some(rx);
    }

    /// Like `begin_save`, for the last twelve seconds or more: a copy for every three seconds and one of now.
    #[func]
    fn begin_recall(&mut self) {
        let Some(past) = self.sim.as_ref().map(|s| s.recall()) else { return };
        let (tx, rx) = std::sync::mpsc::channel();
        std::thread::spawn(move || tx.send(past.iter().map(|(t, c)| (*t, c.text())).collect()));
        self.recalling = Some(rx);
    }

    /// What `begin_recall` began, once: second of the battle and its copy, the oldest first. Empty as long as it is not ready.
    #[func]
    fn take_recall(&mut self) -> Array<VarDictionary> {
        let Some(all) = self.recalling.as_ref().and_then(|rx| rx.try_recv().ok()) else { return Array::new() };
        self.recalling = None;
        all.into_iter().map(|(t, text)| vdict! { "t" => t as f32 / 30.0, "sim" => &PackedByteArray::from(text.into_bytes()) }).collect()
    }

    /// What went wrong in the rules since it was last asked; the battle has gone back a few seconds each time, see sim/spare.rs.
    #[func]
    fn take_faults(&mut self) -> PackedStringArray {
        self.sim.as_mut().map_or(PackedStringArray::new(), |s| s.spare.faults.drain(..).map(|f| GString::from(&f)).collect())
    }

    /// The rules fail again and again: time stands still for good.
    #[func]
    fn is_stuck(&self) -> bool {
        self.sim.as_ref().is_some_and(|s| s.spare.over)
    }

    /// For tests: makes the next tick fail.
    #[func]
    fn spoil(&mut self) {
        if let Some(s) = self.sim.as_mut() {
            s.spoil();
        }
    }

    /// What `begin_save` began, once; empty as long as it is not ready.
    #[func]
    fn take_save(&mut self) -> PackedByteArray {
        let Some(text) = self.saving.as_ref().and_then(|rx| rx.try_recv().ok()) else { return PackedByteArray::new() };
        self.saving = None;
        PackedByteArray::from(text.into_bytes())
    }

    /// Goes on with a saved battle. Call instead of `start`, after `set_races` and all obstacles.
    #[func]
    fn load_battle(&mut self, data: PackedByteArray) -> bool {
        let s = self.sim.as_mut().expect("setup first");
        std::str::from_utf8(data.as_slice()).is_ok_and(|t| s.restore(t, &self.flags))
    }

    /// Races of both teams: 0 Human, 1 Elf, 2 Necropolis. Call before `start`.
    #[func]
    fn set_races(&mut self, own: u32, enemy: u32) {
        self.set_sides(own, enemy, 1.0);
    }

    /// The same with the strength of the enemy's hero: his health, speed, harm and sight times this.
    #[func]
    fn set_sides(&mut self, own: u32, enemy: u32, might: f32) {
        self.sim.as_mut().expect("setup first").set_sides([own, enemy], might);
    }

    /// The player dies at once, to come back as someone else or somewhere else.
    #[func]
    fn give_up(&mut self) {
        if let Some(s) = self.sim.as_mut() {
            s.give_up();
        }
    }

    /// Triangles of one kind of castle piece, named with its race. `close_shapes` puts them all in place.
    #[func]
    fn add_shape(&mut self, id: GString, faces: PackedVector3Array) {
        self.shapes.insert(id.to_string(), faces.as_slice().iter().map(|v| [v.x, v.y, v.z]).collect());
    }

    #[func]
    fn close_shapes(&mut self) {
        let shapes = std::mem::take(&mut self.shapes);
        let s = self.sim.as_mut().expect("setup first");
        let w = &s.terrain.works;
        s.solid = std::sync::Arc::new(land::solid::Solid::build(s.terrain.size, &shapes, &w.pieces, |p| format!("{}-{}", ["H", "E", "N"][w.castles[p.castle as usize].race as usize % 3], p.id)));
    }

    /// `level`: 1 to 5, how good the enemy is. `mode`: 1 to 6, rules of SPEC section 7. Call before `start`; the level also later.
    #[func]
    fn set_rules(&mut self, level: u8, mode: u8) {
        if let Some(s) = self.sim.as_mut() {
            (s.level, s.mode) = (level, mode);
        }
    }

    /// Who leads each side, by key, see sim/commanders.rs. False if one of them is not known; that side keeps its commander.
    #[func]
    fn set_commanders(&mut self, own: GString, enemy: GString) -> bool {
        self.sim.as_mut().is_some_and(|s| [own, enemy].iter().enumerate().fold(true, |ok, (t, k)| s.set_commander(t, &k.to_string()) && ok))
    }

    /// Share of clear sight that weather and hour leave: how far soldiers notice and shoot.
    #[func]
    fn set_sight(&mut self, share: f32) {
        if let Some(s) = self.sim.as_mut() {
            s.set_sight(share);
        }
    }

    /// It rains: the ground turns to mud and slows everybody, riders most.
    #[func]
    fn set_rain(&mut self, rain: bool) {
        if let Some(s) = self.sim.as_mut() {
            s.set_rain(rain);
        }
    }

    /// How far the ground has turned to mud, from 0 to 1.
    #[func]
    fn mud(&self) -> f32 {
        self.sim.as_ref().map_or(0.0, |s| s.mud())
    }

    /// Flyers in a dash (not the player), for drawing, eight numbers each: place, way of flight, team, 1 for a hero.
    #[func]
    fn dashers(&self, f: f32) -> PackedFloat32Array {
        let Some(s) = self.sim.as_ref() else { return PackedFloat32Array::new() };
        let attacks = sim::ANIM_ATTACK..sim::ANIM_HIT;
        let fast = s.units.iter().enumerate().filter(|(i, u)| u.alive && *i as u32 != s.player.id && (u.kind == sim::FLYER || u.look == sim::WITH_WINGS) && attacks.contains(&u.anim));
        fast.flat_map(|(_, u)| {
            let way: [f32; 3] = std::array::from_fn(|k| u.pos[k] - u.prev[k]);
            let l = way.iter().map(|w| w * w).sum::<f32>().sqrt();
            if l < 8.0 * sim::DT { return None; } // a blow while he hangs in the air is no dash
            Some([u.prev[0] + way[0] * f, u.prev[1] + way[1] * f, u.prev[2] + way[2] * f, way[0] / l, way[1] / l, way[2] / l, u.team as f32, (u.look == sim::WITH_WINGS) as u8 as f32])
        }).flatten().collect()
    }

    /// Where men are on fire.
    #[func]
    fn burning(&self, f: f32) -> PackedVector3Array {
        let Some(s) = self.sim.as_ref() else { return PackedVector3Array::new() };
        let l = |u: &sim::Unit, i: usize| u.prev[i] + (u.pos[i] - u.prev[i]) * f;
        s.units.iter().filter(|u| u.burn > 0.0 && u.kind != u8::MAX && (u.alive || u.burn > 2.0)).map(|u| Vector3::new(l(u, 0), l(u, 1), l(u, 2))).collect()
    }

    /// Everyone in whose hands magic shines or who rides a ghost horse, 8 numbers each, see sight.rs.
    #[func]
    fn casters(&self, f: f32) -> PackedFloat32Array {
        self.sim.as_ref().map_or_else(PackedFloat32Array::new, |s| s.casters(f).as_slice().into())
    }

    /// The nearest lights to `at` for lamps.gd: x, y, z and whose (team, 2 = a burning man).
    #[func]
    fn glowers(&self, at: Vector3, reach: f32, most: u32, f: f32) -> PackedVector4Array {
        let Some(s) = self.sim.as_ref() else { return PackedVector4Array::new() };
        s.glowers(at.to_array(), reach, most as usize, f).into_iter().map(|p| Vector4::new(p[0], p[1], p[2], p[3])).collect()
    }

    /// For tests: puts the player somewhere, on the highest floor not above `y`.
    #[func]
    fn put_player(&mut self, x: f32, y: f32, z: f32) {
        let s = self.sim.as_mut().expect("setup first");
        let f = s.solid.floor(&s.terrain, x, z, y);
        let Some(u) = s.units.get_mut(s.player.id as usize) else { return };
        u.pos = [x, f, z];
        (u.prev, u.vel, u.shove, u.hp) = (u.pos, [0.0; 2], [0.0; 2], 1000.0);
        (s.player.air, s.player.fall) = (0.0, 0.0);
    }

    /// Is nothing over this place?
    #[func]
    fn sky(&self, at: Vector3) -> bool {
        self.sim.as_ref().is_none_or(|s| s.solid.ceiling(at.x, at.z, at.y + 0.5, at.y + 200.0).is_none())
    }

    #[func]
    fn take(&mut self, item: u8) {
        if let Some(s) = self.sim.as_mut() {
            s.take(item);
        }
    }

    /// Where the fireballs are, between two ticks.
    #[func]
    fn fireballs(&self, f: f32) -> PackedVector4Array {
        let Some(s) = self.sim.as_ref() else { return PackedVector4Array::new() };
        let l = |a: &sim::Arrow, i: usize| a.prev[i] + (a.pos[i] - a.prev[i]) * f;
        s.arrows.iter().filter(|a| a.fire).map(|a| Vector4::new(l(a, 0), l(a, 1), l(a, 2), a.team as f32)).collect()
    }

    #[func]
    fn enter(&mut self, kind: u8, point: u32) -> bool {
        self.sim.as_mut().expect("setup first").enter(kind, point as usize)
    }

    /// `keys` bits: 1 run, 2 crouch, 4 jump, 8 block, 16 use or ghost horse, 32 raise a ladder, 64 take or leave the reins. `attack` is the strength of a released blow, 0 for none.
    #[func]
    fn player_input(&mut self, walk: Vector2, yaw: f32, pitch: f32, keys: u32, attack: f32) {
        let Some(s) = self.sim.as_mut() else { return };
        let old = s.player.input;
        s.player.input = Input {
            walk: [walk.x, walk.y],
            yaw,
            pitch,
            run: keys & 1 != 0,
            crouch: keys & 2 != 0,
            jump: old.jump || keys & 4 != 0,
            block: keys & 8 != 0,
            horse: old.horse || keys & 16 != 0,
            ladder: old.ladder || keys & 32 != 0,
            reins: old.reins || keys & 64 != 0,
            attack: old.attack.max(attack),
        };
    }

    /// Do the bowmen shoot at the enemy's hero by order?
    #[func]
    fn hunted(&self) -> bool {
        self.sim.as_ref().is_some_and(|s| s.hunted() != sim::NONE)
    }

    /// The hero's order to the groups around him, see groups.rs. How many heard him.
    #[func]
    fn hero_order(&mut self, bid: u8) -> u32 {
        self.sim.as_mut().map_or(0, |s| s.hero_order(bid))
    }

    #[func]
    fn player_state(&self, f: f32) -> VarDictionary {
        let s = self.sim.as_ref().expect("setup first");
        let (kills, deaths) = (s.player.kills, s.player.deaths);
        let Some(u) = s.units.get(s.player.id as usize) else {
            return vdict! { "alive" => false, "kills" => kills, "deaths" => deaths };
        };
        let l = |i: usize| u.prev[i] + (u.pos[i] - u.prev[i]) * f;
        let def = &s.player_def(u);
        // Share of the waiting time left for each of the hero's arms.
        let waits: PackedFloat32Array = (0..4u8).map(|k| (if k == s.player.item { u.cooldown } else { s.player.wait[k as usize] } / if matches!(u.kind, sim::PEASANT | sim::WOMAN) { sim::folk_arms(*def, k) } else { sim::hero_arms(*def, k) }.interval).clamp(0.0, 1.0)).collect();
        vdict! {
            "ember" => s.player.ember, "waits" => &waits, "summon" => if u.kind == sim::SUMMONER { (u.spell / sim::CALL_WAIT).clamp(0.0, 1.0) } else { -1.0 }, "summons" => if u.kind == sim::SUMMONER { s.summons_of(s.player.id as usize) as i32 } else { 0 }, "blows" => s.player.blows, "chain" => s.player.chain as i32, "item" => s.player.item as i32, "wait" => (u.cooldown / def.interval).clamp(0.0, 1.0), "alive" => true, "kills" => kills, "deaths" => deaths, "kind" => u.kind as i32, "hp" => u.hp, "hp_max" => def.hp,
            "pos" => Vector3::new(l(0), l(1), l(2)), "vel" => Vector2::new(u.vel[0], u.vel[1]), "air" => s.player.air, "yaw" => u.yaw,
            "ready" => u.cooldown <= 0.0, "heading" => if u.kind == sim::RIDER || u.kind == sim::MOUNTED { u.yaw } else { s.player.input.yaw }, "ranged" => def.ranged, "horse" => s.player.horse, "scale" => def.scale, "frozen" => u.chill > 0.0, "haste" => s.hasty(u), "slowed" => u.slow > 0.0, "at_hand" => s.at_hand(u).0 as i32, "ladder" => s.at_hand(u).1, "reins" => s.player.reins, "perch" => if u.mount != 0 { u.rung.abs().min(1.0) } else { 0.0 }, "stomp" => s.stomp_wait(), "engine" => s.player.engine as i32, "loading" => (s.player.engine as usize).checked_sub(1).and_then(|k| s.engines.get(k)).map_or(0.0, |e| (e.wait / sim::engines::MAKES[e.kind as usize].reload).clamp(0.0, 1.0)), "beast" => u.beast().map_or(0.0, |b| s.units[b].hp / sim::DEFS[sim::BEAST as usize].hp), "tower" => u.perch().is_some(),
            "room" => s.solid.ceiling(u.pos[0], u.pos[2], u.pos[1] + 1.0, u.pos[1] + 5.0).map_or(9.0, |c| c - u.pos[1]), "healing" => s.player.calm > sim::REST && u.hp < def.hp,
        }
    }

    #[func]
    fn match_state(&self) -> VarDictionary {
        let s = self.sim.as_ref().expect("setup first");
        let Some(m) = &s.game else { return VarDictionary::new() };
        let mut alive = Vector2i::ZERO;
        for u in s.units.iter().filter(|u| u.alive && !sim::civil(u)) {
            if u.team == 0 { alive.x += 1 } else { alive.y += 1 }
        }
        let mut flags: Array<VarDictionary> = Array::new();
        for (k, f) in m.flags.iter().enumerate() {
            let name = ["A", "B", "C", "D", "E", "F", "G"][k % 7];
            flags.push(&vdict! {
                "name" => name, "owner" => f.owner as i32, "progress" => f.progress, "pos" => Vector2::new(f.pos.0, f.pos.1), "contested" => f.count[0] > 0 && f.count[1] > 0,
            });
        }
        vdict! {
            "score" => Vector2::new(m.score[0], m.score[1]), "limit" => m.limit, "pool" => Vector2i::new(m.pool[0], m.pool[1]), "alive" => alive,
            "time" => s.tick as f32 * sim::DT, "winner" => m.winner as i32, "by_score" => m.by_score, "mode" => m.mode as i32, "length" => m.length, "flags" => &flags,
            "taken" => m.taken.map_or(-1, |t| t.0 as i32), "taken_at" => m.taken.map_or(0.0, |t| t.1 as f32 * sim::DT),
            "both" => m.both > 0, "few" => s.last_few(), "last" => if m.both > 0 { (sim::mop::LAST_FIGHT - (s.tick - m.both) as f32 * sim::DT).max(0.0) } else { -1.0 },
        }
    }

    /// Every living soldier in 8 bytes, for the records of battles: kind + 128 for the enemy, health in %, x and z in
    /// twentieths of a metre (16 bits each, low byte first), task of his squad (`TASKS` in sim/mind.rs, 255 none), 1 if he fights + 2 if he is the player.
    #[func]
    fn footprint(&self) -> PackedByteArray {
        self.sim.as_ref().map_or_else(PackedByteArray::new, |s| s.footprint().into())
    }

    /// The plans of both commanders: kind (sim/mind.rs), flag, other flag of each.
    #[func]
    fn plans(&self) -> PackedInt32Array {
        self.sim.as_ref().map_or_else(PackedInt32Array::new, |s| s.plans().into())
    }

    /// From now on every death and the harm of every kind of soldier are counted, for the record of a battle; without `all` only the deeds of the player.
    #[func]
    fn watch(&mut self, all: bool) {
        if let Some(s) = self.sim.as_mut() {
            s.watch(all);
        }
    }

    /// Every soldier who fell since the last call, in 8 bytes: kind of the killer + 128 for the enemy (255 unknown), kind of the fallen
    /// + 128 for the enemy, x and z as in `footprint`, by what (numbers of sim/deeds.rs), 1 if the player killed him + 2 if he was the player + 4 if men whom the player had called killed him.
    #[func]
    fn take_fallen(&mut self) -> PackedByteArray {
        self.sim.as_mut().and_then(|s| s.deeds.as_mut()).map_or_else(PackedByteArray::new, |d| PackedByteArray::from(std::mem::take(&mut d.fallen).as_slice()))
    }

    /// The player's deeds so far, seven numbers each: his kind of unit, by what, hits, harm, kills, metres to those he hit on average and at most. Empty if nobody counts.
    #[func]
    fn deeds(&self) -> PackedFloat32Array {
        self.sim.as_ref().and_then(|s| s.deeds.as_ref()).map_or_else(PackedFloat32Array::new, |d| d.mine.iter().flat_map(|e| [e.kind as f32, e.means as f32, e.hits as f32, e.harm, e.kills as f32, e.far / e.hits.max(1) as f32, e.most]).collect())
    }

    /// The player's deaths so far, six numbers each: second, kind of the killer or -1, by what, metres to him, x, z.
    #[func]
    fn ends(&self) -> PackedFloat32Array {
        self.sim.as_ref().and_then(|s| s.deeds.as_ref()).map_or_else(PackedFloat32Array::new, |d| d.ends.iter().flatten().copied().collect())
    }

    /// Skills that did not come about since the last call: number of the skill and why (sim/deeds.rs), one after the other.
    #[func]
    fn take_refused(&mut self) -> PackedByteArray {
        self.sim.as_mut().and_then(|s| s.deeds.as_mut()).map_or_else(PackedByteArray::new, |d| std::mem::take(&mut d.refused).into_iter().flat_map(|r| [r.0, r.1]).collect())
    }

    /// Living men whom an order of the player binds just now.
    #[func]
    fn followers(&self) -> u32 {
        self.sim.as_ref().map_or(0, |s| s.followers())
    }

    /// The last soldiers of a side in groups: place, and in w how many.
    #[func]
    fn last_groups(&self, team: u8) -> PackedVector4Array {
        self.sim.as_ref().map_or_else(PackedVector4Array::new, |s| s.last_groups(team).into_iter().map(|(p, n)| Vector4::new(p[0], p[1], p[2], n as f32)).collect())
    }

    /// Harm, then kills by kind of soldier, of one side.
    #[func]
    fn harm_by_kind(&self, team: i32) -> PackedFloat32Array {
        let t = team.clamp(0, 1) as usize;
        self.sim.as_ref().and_then(|s| s.tally.as_ref()).map_or_else(PackedFloat32Array::new, |d| d.harm[t].iter().copied().chain(d.kills[t].iter().map(|k| *k as f32)).collect())
    }

    /// Everything heard or seen since the last call, six numbers each: kind (see `What` in sim/mod.rs), x, y, z, a, b.
    #[func]
    fn take_events(&mut self) -> PackedFloat32Array {
        self.events(|_| true)
    }

    /// The same without what nobody notices at `ear`: blows and cries beyond 90 m or in a din of 15 others, more than a few fires at once, and most deaths beyond 45 m.
    #[func]
    fn take_events_near(&mut self, ear: Vector3) -> PackedFloat32Array {
        let (mut heard, mut dead, mut fires, mut distant) = (0, self.dead, 0, 0);
        let v = self.events(|e| {
            let far = Vector3::from_array(e.pos).distance_to(ear);
            match e.what {
                What::Kill => {
                    dead += (far >= 45.0) as u32;
                    far < 45.0 || dead % 16 == 0
                }
                // Fire, quakes and frost of the soldiers; those of the player are larger.
                What::Blast | What::Wave | What::Chill if e.what == What::Chill || e.a <= sim::SMALL => {
                    let count = if far <= 90.0 { &mut fires } else { &mut distant };
                    *count += 1;
                    far <= 300.0 && *count <= if far <= 90.0 { 4 } else { 1 }
                }
                What::Swing | What::Cast | What::Steel | What::Flesh | What::Block | What::Shoot | What::ArrowHit | What::ArrowMiss | What::Death | What::Fall | What::Hurt => {
                    let near = far <= 90.0 && heard < 15;
                    heard += near as u32;
                    near
                }
                _ => true,
            }
        });
        self.dead = dead;
        v
    }

    /// Living friends and enemies near a point.
    #[func]
    fn around(&self, x: f32, z: f32, radius: f32) -> Vector2i {
        let n = self.sim.as_ref().map_or([0; 2], |s| s.around(x, z, radius));
        Vector2i::new(n[0] as i32, n[1] as i32)
    }

    /// What the player's eyes rest on, see sim/focus.rs: x is the kind, yzw the place.
    #[func]
    fn focus(&self, eye: Vector3, look: Vector3) -> Vector4 {
        let f = self.sim.as_ref().map_or([0.0; 4], |s| s.focus([eye.x, eye.y, eye.z], [look.x, look.y, look.z]));
        Vector4::new(f[0], f[1], f[2], f[3])
    }

    /// Walking direction from a place to a flag.
    #[func]
    fn way(&self, x: f32, z: f32, flag: u32) -> Vector2 {
        let d = self.sim.as_ref().map_or((0.0, 0.0), |s| {
            let y = s.units.get(s.player.id as usize).map_or(s.terrain.height(x, z), |u| u.pos[1]);
            s.way([x, y, z], flag as usize)
        });
        Vector2::new(d.0, d.1)
    }

    /// Position of the closest living enemy of the player's team; w is 0 if there is none.
    #[func]
    fn nearest_enemy(&self, x: f32, z: f32, radius: f32) -> Vector4 {
        let Some(s) = self.sim.as_ref() else { return Vector4::ZERO };
        let far = |u: &sim::Unit| (u.pos[0] - x).hypot(u.pos[2] - z);
        let best = s.units.iter().filter(|u| u.alive && u.team == 1 && !sim::civil(u) && far(u) < radius).min_by(|a, b| far(a).total_cmp(&far(b)));
        best.map_or(Vector4::ZERO, |u| Vector4::new(u.pos[0], u.pos[1], u.pos[2], 1.0))
    }

    /// Captains whose group stands in line: place and the way it faces, one after the other.
    #[func]
    fn captains(&self, team: u8) -> PackedVector3Array {
        let s = self.sim.as_ref().expect("setup first");
        s.lines(team).into_iter().flat_map(|(p, f)| [Vector3::from_array(p), Vector3::new(f.0, 0.0, f.1)]).collect()
    }

    #[func]
    fn set_clip(&mut self, team: u32, kind: u32, id: u32, start: f32, frames: f32, fps: f32, looped: bool) {
        self.crowd.clips[team as usize][kind as usize][id as usize] = Clip { start, frames, fps, looped };
    }

    #[func]
    fn spawn(&mut self, team: u8, kind: u8, count: u32, center: Vector2, spread: f32) {
        let s = self.sim.as_mut().expect("setup first");
        if kind as usize >= sim::KINDS || team > 1 {
            return godot_error!("spawn: no unit kind {kind} of team {team}");
        }
        for _ in 0..count {
            let id = s.spawn(team, kind, center.x, center.y, spread);
            s.launch(id);
        }
    }

    #[func]
    fn set_reinforce(&mut self, on: bool) {
        self.sim.as_mut().expect("setup first").reinforce = on;
    }

    #[func]
    fn retarget(&mut self, team: u32, goal: Vector2) {
        self.sim.as_ref().expect("setup first").retarget(team as usize, (goal.x, goal.y));
    }

    /// Tests: wounds the player, or ends the match.
    #[func]
    fn hurt_player(&mut self, damage: f32) {
        let s = self.sim.as_mut().expect("setup first");
        if s.player.id != sim::NONE {
            s.hurt(s.player.id as usize, damage, None, sim::NONE);
        }
    }

    #[func]
    fn end_match(&mut self, winner: i32) {
        if let Some(m) = self.sim.as_mut().and_then(|s| s.game.as_mut()) {
            m.winner = winner as i8;
        }
    }

    /// For tests: of a side only so many soldiers stay, and nobody comes after them.
    #[func]
    fn cull(&mut self, team: u8, keep: u32) {
        let Some(s) = self.sim.as_mut() else { return };
        let (mut kept, me) = (0, s.player.id);
        for (_, u) in s.units.iter_mut().enumerate().filter(|(i, u)| u.alive && u.team == team && *i as u32 != me && !sim::civil(u)) {
            kept += 1;
            u.alive = kept <= keep;
        }
        if let Some(m) = s.game.as_mut() {
            m.pool[team as usize % 2] = 0;
        }
    }

    /// For tests: a flag goes to a side at once.
    #[func]
    fn give_flag(&mut self, flag: u32, team: u8) {
        if let Some(f) = self.sim.as_mut().and_then(|s| s.game.as_mut()).and_then(|m| m.flags.get_mut(flag as usize)) {
            (f.owner, f.progress) = (team as i8, if team == 0 { 1.0 } else { -1.0 });
        }
    }

    /// For benchmarks: puts a share of both armies face to face at a flag, and times the parts of the ticks from now on.
    #[func]
    fn clash(&mut self, flag: u32, share: f32) {
        let s = self.sim.as_mut().expect("setup first");
        s.clash(flag as usize, share);
        s.probe.on = true;
    }

    /// For benchmarks: the place around (x, z) where most men of both sides stand together.
    #[func]
    fn thick(&self, x: f32, z: f32) -> Vector4 {
        let s = self.sim.as_ref().expect("setup first");
        let spots = (-20..=20).flat_map(|i| (-20..=20).map(move |j| (x + i as f32 * 8.0, z + j as f32 * 8.0)));
        let (p, n) = spots.map(|p| (p, s.around(p.0, p.1, 9.0))).max_by_key(|(_, n)| n[0].min(n[1]) * 4 + n[0] + n[1]).unwrap();
        Vector4::new(p.0, s.terrain.height(p.0, p.1), p.1, (n[0] + n[1]) as f32)
    }

    /// Milliseconds spent in every part of the ticks since the last call, by name.
    #[func]
    fn take_probe(&mut self) -> VarDictionary {
        let mut d = VarDictionary::new();
        if let Some(s) = self.sim.as_mut() {
            for (name, t) in sim::probe::PARTS.iter().zip(std::mem::take(&mut s.probe.spent)) {
                d.set(*name, t * 1000.0);
            }
        }
        d
    }

    #[func]
    fn step(&mut self) {
        self.sim.step();
    }

    /// Computes the next tick while the picture is drawn. The first call that needs the simulation waits for its end.
    #[func]
    fn step_beside(&mut self) {
        self.sim.step_beside();
    }

    /// Returns [average, maximum] tick time in milliseconds since the last call.
    #[func]
    fn take_tick_stats(&mut self) -> Vector2 {
        self.sim.as_ref();
        let v = self.sim.times.take();
        Vector2::new(v.iter().sum::<f32>() / v.len().max(1) as f32, v.iter().cloned().fold(0.0, f32::max))
    }

    #[func]
    fn alive(&self) -> u32 {
        self.sim.as_ref().map_or(0, |s| s.alive() as u32)
    }

    #[func]
    fn kills(&self) -> Vector2i {
        self.sim.as_ref().map_or(Vector2i::ZERO, |s| Vector2i::new(s.kills[0] as i32, s.kills[1] as i32))
    }

    /// Colours of the land for the small map, see chart.rs. Needs no battle.
    #[func]
    fn chart(heights: PackedFloat32Array, mask: PackedByteArray, tones: PackedColorArray) -> PackedByteArray {
        let t: Vec<[f32; 3]> = tones.as_slice().iter().map(|c| [c.r, c.g, c.b]).collect();
        PackedByteArray::from(chart::paint(heights.as_slice(), mask.as_slice(), [t[0], t[1], t[2]]))
    }

    #[func]
    fn heights(&self) -> PackedFloat32Array {
        PackedFloat32Array::from(self.sim.as_ref().expect("setup first").terrain.h.as_slice())
    }

    /// Bridges, caves, watchtowers and waterfalls, and four numbers for every corner of the cells: light from the sky, high grass, slope along x and z.
    /// With `brief` only the strength of the towers, from 0 to 1.
    #[func]
    fn wild(&self, brief: bool) -> VarDictionary {
        let t = &self.sim.as_ref().expect("setup first").terrain;
        let towers: PackedFloat32Array = t.wild.towers.iter().map(|t| if t.fallen { 0.0 } else { t.strength() }).collect();
        if brief {
            return vdict! { "strength" => &towers };
        }
        let list = |v: Vec<Vec<f32>>| v.iter().map(|q| PackedFloat32Array::from(q.as_slice())).collect::<Array<PackedFloat32Array>>();
        let [bridges, caves, stands, falls] = t.wild_numbers().map(list);
        let forest = &t.wild.forest;
        let paths = list(forest.paths.iter().map(|p| p.concat()).collect());
        let [trees, ruins] = [&forest.trees, &forest.ruins].map(|v| PackedFloat32Array::from(v.concat().as_slice()));
        vdict! { "trees" => &trees, "ruins" => &ruins, "paths" => &paths, "strength" => &towers, "bridges" => &bridges, "caves" => &caves, "towers" => &stands, "falls" => &falls, "ground" => &PackedFloat32Array::from(t.ground_numbers().as_slice()) }
    }

    #[func]
    fn height(&self, x: f32, z: f32) -> f32 {
        self.sim.as_ref().expect("setup first").terrain.height(x, z)
    }

    #[func]
    fn blocked(&self, x: f32, z: f32) -> bool {
        self.sim.as_ref().expect("setup first").terrain.is_blocked(x, z)
    }

    /// Gives the MultiMesh that shows a kind of a team. `lod`: 0 to 3 from near to far, 4 and 5 only for shadows, near and far.
    #[func]
    fn set_mesh(&mut self, team: u32, kind: u32, lod: u32, mm: Gd<godot::classes::MultiMesh>) {
        self.crowd.set_mesh(team as usize, kind as usize, lod as usize, mm);
    }

    /// Sets the grass alight at a place, and the tree beside it (for tests and pictures).
    #[func]
    fn ignite(&mut self, at: Vector3, patches: u32) {
        if let Some(s) = self.sim.as_mut() {
            s.kindle(at.to_array(), patches);
        }
    }

    #[func]
    fn set_damp(&mut self, damp: bool) {
        if let Some(s) = self.sim.as_mut() {
            s.set_damp(damp);
        }
    }

    /// x, y, z, strength and kind of everything that burns on the field, see sim/fire.rs.
    #[func]
    fn blazes(&self) -> PackedFloat32Array {
        self.sim.as_ref().map_or_else(PackedFloat32Array::new, |s| s.blazes().into())
    }

    /// x, y, z and flight of the arrows that have stuck in the ground since the last call.
    #[func]
    fn stuck_arrows(&mut self) -> PackedFloat32Array {
        self.sim.as_mut().map_or_else(PackedFloat32Array::new, |s| std::mem::take(&mut s.stuck).concat().into())
    }

    /// Flames of burning men, see fires.rs.
    #[func]
    fn draw_burning(&self, mut mm: Gd<godot::classes::MultiMesh>, eye: Vector3, f: f32) {
        if let Some(s) = self.sim.as_ref() {
            fires::men(s, eye, f, &mut mm);
        }
    }

    /// Flames of burning ground and arrows; gives their lights, the nearest first: x, y, z, strength, reach.
    #[func]
    fn draw_blazes(&self, mut mm: Gd<godot::classes::MultiMesh>, eye: Vector3, f: f32, time: f32) -> PackedFloat32Array {
        self.sim.as_ref().map_or_else(PackedFloat32Array::new, |s| fires::field(s, eye, f, time, &mut mm).into())
    }

    #[func]
    fn set_arrows(&mut self, mm: Gd<godot::classes::MultiMesh>) {
        self.crowd.set_arrows(mm);
    }

    /// The dark spots under the men close by.
    #[func]
    fn set_spots(&mut self, mm: Gd<godot::classes::MultiMesh>) {
        self.crowd.set_spots(mm);
    }

    /// The mesh of what summoners and throwers send, `look` 1 to 4.
    #[func]
    fn set_missile(&mut self, look: i32, mm: Gd<godot::classes::MultiMesh>) {
        self.crowd.set_missile(look as usize, mm);
    }

    /// Shows all soldiers and arrows; `f` is the fraction between two ticks.
    #[func]
    fn draw(&mut self, at: Vector3, forward: Vector3, half_angle: f32, detail: f32, f: f32) {
        self.eye = at;
        if let Some(s) = self.sim.as_ref() {
            self.crowd.draw(s, &Eye { detail: detail.max(0.1), at, forward, half_angle, f });
        }
    }
}

impl BattleSim {
    fn beast_rows(&self, f: f32, most: f32) -> PackedFloat32Array {
        self.sim.iter().flat_map(|s| s.units.iter().enumerate().filter(|(_, u)| u.kind == sim::BEAST && Vector3::from_array(u.pos).distance_to(self.eye) <= most).map(move |(i, u)| (s, i, u))).flat_map(|(s, i, u)| {
            let l = |k: usize| u.prev[k] + (u.pos[k] - u.prev[k]) * f;
            let (state, t) = s.tread_pose(i).unwrap_or((u.anim as f32, u.anim_t));
            [i as f32, u.team as f32, l(0), l(1), l(2), u.yaw, state, t, u.vel[0], u.vel[1]]
        }).collect()
    }

    fn events(&mut self, mut keep: impl FnMut(&Event) -> bool) -> PackedFloat32Array {
        let Some(s) = self.sim.as_mut() else { return PackedFloat32Array::new() };
        let v: Vec<f32> = s.events.drain(..).filter(|e| keep(e)).flat_map(|e| [e.what as u8 as f32, e.pos[0], e.pos[1], e.pos[2], e.a, e.b]).collect();
        v.into()
    }
}
