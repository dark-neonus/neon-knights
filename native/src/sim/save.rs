//! Saving a battle in the middle of the fight and going on with it.
use super::*;

/// A battle in the middle of the fight. The land is not in it: it is built again from the map and its seed.
#[derive(Default, Serialize, Deserialize)]
#[serde(default)]
pub struct Saved {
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
    walls: Vec<f32>,
    #[serde(default)]
    spans: Vec<i32>,
    ladders: Vec<Ladder>,
    engines: Vec<Engine>,
    stones: Vec<Stone>,
    magic: magic::Magic,
    /// Strength of the lone watchtowers.
    towers: Vec<i32>,
    places: Vec<places::Place>,
    torches: torches::Torches,
    stands: [last_stand::Stand; 2],
    ways: Vec<eyes::Way>,
    blaze: fire::Blaze,
}

impl Saved {
    pub fn tick(&self) -> u32 {
        self.tick
    }

    /// Where the flags stand.
    pub fn flags(&self) -> Vec<(f32, f32)> {
        self.game.iter().flat_map(|m| &m.flags).map(|f| f.pos).collect()
    }

    pub fn text(&self) -> String {
        serde_json::to_string(self).unwrap_or_default()
    }
}

impl Sim {
    /// Tells one land from another, in case a map was changed after a battle had been saved.
    pub(super) fn land(&self) -> u64 {
        if self.mark != 0 {
            return self.mark; // broken walls do not make it another land
        }
        let t = &self.terrain;
        let bits = t.h.iter().map(|h| h.to_bits() as u64).chain(t.built.iter().map(|b| *b as u64)).chain([t.works.decks.len() as u64, t.works.ramps.len() as u64]);
        bits.fold(0xcbf2_9ce4_8422_2325, |a, b| (a ^ b).wrapping_mul(0x100_0000_01b3))
    }

    /// The whole battle as text.
    pub fn save(&self) -> String {
        self.copy().text()
    }

    /// The battle as it stands now. Quick; turning it into text takes much longer and can be done on another thread.
    pub fn copy(&self) -> Saved {
        Saved {
            land: self.land(), units: self.units.clone(), arrows: self.arrows.clone(), kills: self.kills, tick: self.tick, free: self.free.clone(), corpses: self.corpses.clone(),
            towers: self.terrain.tower_hp(), posts: self.posts.clone(), gates: self.gates.clone(), rng: self.rng, game: self.game.clone(), player: self.player.clone(), walls: self.walls.clone(), spans: self.terrain.span_hp(), ladders: self.ladders.clone(), engines: self.engines.clone(), stones: self.stones.clone(), magic: self.magic.clone(), places: self.places.clone(), blaze: self.blaze.clone(), torches: self.torches.clone(), stands: self.stands.clone(), ways: self.ways.clone(),
        }
    }

    /// Goes on with a saved battle, instead of `start`. `flags` are the places of the flags on this land. False if the text is damaged.
    pub fn restore(&mut self, text: &str, flags: &[(f32, f32)]) -> bool {
        let Ok(mut s) = serde_json::from_str::<Saved>(text) else { return false };
        let Some(mut game) = s.game.take() else { return false };
        let (n, squads) = (s.units.len() as u32, game.squads.len() as u32);
        let mut walls = vec![];
        let known = |id: u32| id == NONE || id < n;
        if game.flags.len() != flags.len() || s.rng == 0 || !known(s.player.id) || !s.free.iter().chain(&s.corpses).all(|i| *i < n)
            || !s.units.iter().all(|u| ((u.kind as usize) < DEFS.len() || u.kind == u8::MAX && !u.alive) && u.team < 2 && (u.anim as usize) < ANIMS && (u.squad == NONE || u.squad < squads) && u.pos.iter().all(|v| v.is_finite()))
            || !game.squads.iter().all(|q| q.goal < flags.len() && q.team < 2) {
            return false;
        }
        if s.land == self.land() && s.gates.len() == self.gates.len() {
            self.gates = s.gates.clone();
            self.weigh_gates();
        (self.torches, self.stands) = (std::mem::take(&mut s.torches), s.stands.clone());
            if s.places.len() == self.places.len() {
                self.places = std::mem::take(&mut s.places);
                let damp = self.blaze.damp;
                self.blaze = std::mem::take(&mut s.blaze);
                self.blaze.damp = damp;
            }
            Arc::make_mut(&mut self.terrain).set_tower_hp(&s.towers);
            Arc::make_mut(&mut self.terrain).set_span_hp(&s.spans);
        }
        self.kin = kin_ways(&self.terrain, self.base, flags, [Climber::Horse, Climber::Beast].map(|c| s.units.iter().any(|u| Climber::of(u.kind) == c || c == Climber::Horse && u.kind == groups::CAPTAIN)));
        for (f, pos) in game.flags.iter_mut().zip(flags) {
            (f.pos, f.flow) = (*pos, self.terrain.flow_field(*pos, f32::MAX));
        }
        for u in s.units.iter_mut().filter(|u| !known(u.target) || !known(u.hunt)) {
            (u.target, u.hunt) = (NONE, NONE);
        }
        if s.land == self.land() && s.gates.len() == self.gates.len() && s.posts.len() == self.posts.len() {
            (self.gates, self.posts) = (s.gates, s.posts);
            if s.ladders.iter().all(|l| (l.spot as usize) < self.spots.len()) {
                self.ladders = s.ladders;
            }
            walls = s.walls;
            (self.engines, self.stones) = (s.engines, s.stones);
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
        let cheat = self.magic.heroes[0].cheat;
        self.magic = s.magic;
        self.magic.heroes[0].cheat = cheat;
        self.player.input = Input { yaw: self.player.input.yaw, pitch: self.player.input.pitch, ..Default::default() };
        self.game = Some(game);
        self.shut = [0, 1].map(|t| self.gates.iter().map(|g| g.team != t && g.hp > 0.0).collect());
        self.break_again(walls);
        self.ways = s.ways;
        self.search_again();
        self.events.clear();
        true
    }
}
