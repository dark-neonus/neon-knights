//! What every soldier thinks and does in a tick. All think at the same time on several threads and see the field as it was before;
//! what they do to others is written down and carried out afterwards in a fixed order, so the same battle always goes the same way.
use super::*;
use rayon::prelude::*;
use std::sync::OnceLock;

/// Men that one thread takes at a time.
const SHARE: usize = 96;
/// How much further than on level ground a bow reaches from a height.
const HIGH: f32 = 1.35;

/// What a man does outside himself.
pub(super) enum Act {
    /// A blow: whom, how hard, from where.
    Hit(u32, f32, [f32; 3]),
    /// The blow of a diving flyer: it also throws back.
    Dive(u32, f32, [f32; 3]),
    /// The dive has struck the ground here.
    Slam([f32; 3], f32),
    /// A dead flyer has fallen to the ground.
    Crash,
    Shoot(u32),
    /// A captain's arrow (1) or fireball (2).
    Loose(u32, u8),
    Chill,
    /// A summon falls to dust.
    Crumble,
    Quake,
    Gate(usize, f32),
    /// Dies of the flames.
    Burnt,
    /// Ran onto the pike of this man.
    Speared(u32),
    /// A horse rides down this man, going this way.
    Trample(u32, [f32; 2]),
    /// Sets foot on a ladder, raises one again, or brings a new one.
    Climb(usize),
    Raise(usize),
    Bring,
}

#[derive(Default)]
pub(super) struct Out {
    pub events: Vec<Event>,
    pub acts: Vec<(u32, Act)>,
}

/// Everybody has his own luck in every tick, whichever thread he is on.
struct Dice(u32);

impl Dice {
    fn new(battle: u32, tick: u32, i: usize) -> Self {
        let mut h = battle ^ tick.wrapping_mul(0x9E37_79B1) ^ (i as u32).wrapping_mul(0x85EB_CA77);
        h = (h ^ (h >> 15)).wrapping_mul(0x2C1B_3C6D);
        h = (h ^ (h >> 12)).wrapping_mul(0x297A_2D39);
        Dice((h ^ (h >> 15)) | 1)
    }

    fn roll(&mut self) -> f32 {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 17;
        self.0 ^= self.0 << 5;
        (self.0 >> 8) as f32 / (1u32 << 24) as f32
    }
}

/// The threads of the simulation. Three are left for the picture and the sound.
pub fn crew() -> &'static rayon::ThreadPool {
    static CREW: OnceLock<rayon::ThreadPool> = OnceLock::new();
    CREW.get_or_init(|| {
        let n = std::thread::available_parallelism().map_or(4, |n| n.get());
        rayon::ThreadPoolBuilder::new().num_threads(n.saturating_sub(4).clamp(1, 8)).build().expect("threads")
    })
}

/// Time passes for a man. False if he dies of the flames.
fn wear(u: &mut Unit) -> bool {
    u.prev = u.pos;
    u.prev_yaw = u.yaw;
    u.anim_t += DT;
    u.flash = (u.flash - DT * 5.0).max(0.0);
    u.chill -= DT;
    u.slow -= DT;
    u.pass -= DT;
    if u.chill > 0.0 {
        u.stun = u.stun.max(2.0 * DT);
        u.anim_t -= DT; // stands still in the middle of a step
    }
    if u.burn > 0.0 {
        u.burn -= DT;
        u.hp -= if u.burn_harm > 0.0 { u.burn_harm } else { BURN_HARM } * DT;
        if u.hp <= 0.0 {
            u.hp = 0.01;
            return false;
        }
    }
    true
}

impl Sim {
    /// The same for the player or a beast. True if he lives on.
    pub(super) fn wear(&mut self, i: usize) -> bool {
        let fine = wear(&mut self.units[i]);
        if !fine {
            self.means = deeds::BURNING;
            self.hurt(i, 5.0, None, self.units[i].burnt_by);
            self.means = deeds::BLOW;
        }
        fine
    }

    pub(super) fn step_beasts(&mut self, terrain: &Terrain) {
        let beasts = &self.beasts;
        self.tread.retain(|i, _| beasts.contains(i));
        for b in self.beasts.clone() {
            if self.units[b as usize].alive && b != self.player.id && self.wear(b as usize) {
                self.step_beast(b as usize, terrain);
            }
        }
    }

    pub(super) fn think_all(&mut self, terrain: &Terrain) -> Vec<Out> {
        let mut next = std::mem::take(&mut self.next);
        next.resize(self.units.len(), Unit::default());
        let me = &*self;
        let work = |(c, share): (usize, &mut [Unit])| {
            let mut out = Out::default();
            for (k, u) in share.iter_mut().enumerate() {
                *u = me.live(c * SHARE + k, terrain, &mut out);
            }
            out
        };
        let outs = if next.len() <= SHARE || super::dials::solo() { next.chunks_mut(SHARE).enumerate().map(work).collect() } else { crew().install(|| next.par_chunks_mut(SHARE).enumerate().map(work).collect()) };
        self.next = std::mem::replace(&mut self.units, next);
        outs
    }

    /// The deeds of all, in the order of the men.
    pub(super) fn carry_out(&mut self, outs: Vec<Out>) {
        for mut o in outs {
            self.events.append(&mut o.events);
            for (i, act) in o.acts {
                let u = self.units[i as usize];
                let def = self.defs[u.team as usize][u.kind as usize % KINDS];
                match act {
                    Act::Hit(to, harm, from) => self.hurt(to as usize, harm, Some(from), i),
                    Act::Dive(to, harm, from) => {
                        self.hurt(to as usize, harm, Some(from), i);
                        self.fling(to as usize, from, magic::FLING);
                    }
                    Act::Slam(at, harm) => self.slam(i as usize, at, harm),
                    Act::Crash => self.crash(i as usize),
                    Act::Speared(by) => {
                        let p = self.units[by as usize];
                        self.hurt(i as usize, self.defs[p.team as usize][PIKEMAN as usize].damage * PIKE[3], Some(p.pos), by);
                        // The flinch of the blow does not cut his daze short.
                        self.units[i as usize].stun = self.units[i as usize].stun.max(PIKE[2]);
                    }
                    Act::Trample(to, dir) => self.trample(i, to, dir),
                    Act::Shoot(to) => {
                        let t = self.units[to as usize];
                        if self.shoot(&u, &t, &def, i) {
                            self.units[i as usize].cooldown *= fire::RELOAD;
                        }
                        self.warn(to, &u);
                        self.tell(if u.kind == FIRE_MAGE { What::Cast } else { What::Shoot }, u.pos, u.kind as f32, u.team as f32);
                    }
                    Act::Loose(to, arm) => self.loose(i, to, arm),
                    Act::Chill => self.chill(&u, i, &def),
                    Act::Crumble => self.crumble(i as usize),
                    Act::Quake => {
                        // The great hammer shakes the ground.
                        let far = 2.2 * def.scale / DEFS[u.kind as usize].scale;
                        let at = [u.pos[0] + u.yaw.sin() * far, u.pos[1], u.pos[2] + u.yaw.cos() * far];
                        self.tell(What::Wave, at, QUAKE, 0.5);
                        self.burst(at, QUAKE, def.damage, u.team, i, None);
                    }
                    Act::Gate(k, harm) if k >= perch::AT_TOWER => self.hurt_tower(k - perch::AT_TOWER, harm / GATE_HARM * perch::CHIP),
                    Act::Gate(k, harm) => self.hurt_gate(k, harm),
                    Act::Burnt => {
                        self.means = deeds::BURNING;
                        self.hurt(i as usize, 5.0, None, u.burnt_by);
                        self.means = deeds::BLOW;
                    }
                    Act::Climb(k) => {
                        if u.alive && !std::mem::replace(&mut self.low[k], true) {
                            let u = &mut self.units[i as usize];
                            (u.ladder, u.rung) = (k as u32 + 1, 0.0);
                        }
                    }
                    Act::Raise(k) => self.ladders[k].raise = true,
                    Act::Bring => {
                        if self.ladders.len() < siege::LADDERS {
                            self.place_ladder(u.team, &u.pos, 7.0);
                        }
                    }
                }
            }
        }
    }

    /// One man after this tick.
    fn live(&self, i: usize, terrain: &Terrain, out: &mut Out) -> Unit {
        let mut u = self.units[i];
        let head = u.yaw;
        if u.kind == u8::MAX || i as u32 == self.player.id {
            return u;
        }
        if !u.alive {
            // Bodies fly too.
            u.prev = u.pos;
            u.prev_yaw = u.yaw;
            u.anim_t += DT;
            u.flash = (u.flash - DT * 5.0).max(0.0);
            u.burn -= DT;
            if u.rung < 0.0 {
                // Killed in the air: on the way he was going, and down.
                u.fly -= GRAVITY * DT;
                let p = self.fly(terrain, u.pos, [u.vel[0] * DT, u.fly * DT, u.vel[1] * DT]);
                let end = terrain.size - 3.0;
                let stopped = u.fly < -1.0 && p[1] >= u.pos[1];
                u.pos = [p[0].clamp(3.0, end), p[1], p[2].clamp(3.0, end)];
                let floor = self.under(&u.pos);
                if u.pos[1] <= floor || stopped {
                    u.pos[1] = u.pos[1].max(floor);
                    (u.rung, u.fly, u.vel) = (0.0, 0.0, [0.0; 2]);
                    out.acts.push((i as u32, Act::Crash));
                }
                return u;
            }
            slide(&mut u, terrain, [0.0; 2], true, &[]);
            settle(&mut u, terrain);
            return u;
        }
        if u.kind == BEAST || self.champion(i) {
            return u; // had his turn already
        }
        if !wear(&mut u) {
            out.acts.push((i as u32, Act::Burnt));
            return u;
        }
        if u.kind == FLYER {
            return self.flutter(i, u, terrain, out);
        }
        if summoned(&u) {
            let mut acts = vec![];
            self.minion(i, &mut u, terrain, &mut acts);
            out.acts.extend(acts.into_iter().map(|a| (i as u32, a)));
            return u;
        }
        if civil(&u) {
            if let Some(u) = self.folk(i, &u, terrain) {
                return u;
            }
            if u.target == NONE {
                u.target = self.coarse.nearest(1 - u.team as usize, u.pos[0], u.pos[2], people::CORNERED, 1.0, |_, d| Some(d));
            }
        }
        let mut dice = Dice::new(self.rng, self.tick, i);
        let mut acts = vec![];
        let mut act = |a: Act| acts.push((i as u32, a));
        let def = self.defs[u.team as usize][u.kind as usize];
        u.cooldown -= DT;
        u.stun -= DT;
        u.poise -= DT;
        u.guard -= DT;
        u.spell -= DT;
        u.bow -= DT;
        u.duck -= DT;
        // A rider who runs onto a pike stops short.
        if matches!(u.kind, RIDER | MOUNTED) && u.stun <= 0.0 {
            if let Some(p) = self.piked(&u) {
                (u.vel, u.stun, u.strike, u.pass, u.gait) = ([0.0; 2], PIKE[2], -1.0, 0.0, 0.0);
                act(Act::Speared(p));
            }
        }
        let stunned = u.stun > 0.0;
        if stunned {
            (u.guard, u.arm) = (0.0, 0);
        }
        let group = self.group(&u);
        let squad = self.game.as_ref().and_then(|m| m.squads.get(u.squad as usize));
        let leads = squad.is_some_and(|s| s.lead == i as u32 + 1);
        let ride = squad.filter(|s| u.kind == RIDER && s.ride != (0.0, 0.0)).map(|s| s.ride);
        let group = group.filter(|_| ride.is_none()); // riders on a way of their own leave the ranks
        let waver = squad.is_some_and(|s| s.waver > self.tick);
        let skill = self.skill(u.team);
        // Mages come close and burn.
        let mut reach = if def.ranged { def.range * if matches!(u.kind, FIRE_MAGE | ICE_MAGE) { skill.reach.max(0.9) } else { skill.reach } } else { def.range };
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
                    let Some((f, _)) = self.aim(m, &u) else { return false };
                    // Who has begun to hunt goes on, or he turns back at the edge of the yard for ever.
                    (f.0 - u.pos[0]).hypot(f.1 - u.pos[2]) < if u.hunt == NONE { 22.0 } else { 150.0 }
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
        if def.ranged {
            reach = self.aim_range(reach);
        }
        if u.ladder != 0 {
            self.step_rung(&mut u, 1.0);
            if u.anim < ANIM_ATTACK || u.anim_t > ATTACK_TIME {
                if u.anim != ANIM_RUN {
                    (u.anim, u.anim_t) = (ANIM_RUN, 0.0);
                }
            }
            return u;
        }
        // On the way along his own wall he shoots too.
        let settled = u.post == NONE || up.is_some_and(|p| u.deck == p.0 || (p.1.0 - u.pos[0]).hypot(p.1.1 - u.pos[2]) < 1.5 && u.deck != NONE);

        let lost = u.target == NONE || {
            let t = &self.units[u.target as usize];
            !t.alive || t.team == u.team
        };
        if (self.tick + i as u32) % 6 == 0 {
            let front = self.game.as_ref().filter(|_| u.squad != NONE && u.post == NONE).and_then(|m| m.front(&m.squads[u.squad as usize]));
            // In the line he keeps his place.
            let sight = match front.map_or(MARCH, |q| q.stage) { FORM => 14.0f32.min(skill.sight), _ => skill.sight };
            // In a group nobody runs ahead; without their captain they are at a loss.
            let sight = if let Some(s) = group { sight.min(if s.press != 0 { groups::STEP } else { groups::BREAK }) } else if ride.is_some() { sight.min(9.0) } else if waver { sight.min(8.0) } else { sight };
            // Whoever is shot at looks further for the bowman.
            let sight = if group.is_none() && !waver && squad.is_some_and(|s| s.fire > self.tick) && sight >= skill.sight { sight * 1.6 } else { sight };
            let wing = u.kind == RIDER || group.is_none() && !def.ranged && u.squad != NONE && u.squad % 3 != 0;
            let seen = u.target;
            let far = if !settled { 10.0 } else if def.ranged { reach * HIGH } else { self.notice(sight) };
            // On the walls a man looks all round.
            let wary = def.ranged && u.deck != NONE || squad.is_some_and(|s| s.fire > self.tick);
            u.target = self.find_target(i, &u, far, !def.ranged, wing, wary, &[]);
            let mut open = u.target == NONE || self.sees(terrain, &u, &self.units[u.target as usize], &def, u.kind);
            // Told to, bowmen all shoot at what the hero looks at.
            if let Some(s) = squad.filter(|s| def.ranged && s.bid == groups::VOLLEY) {
                let at = self.coarse.nearest(1 - u.team as usize, s.mark.0, s.mark.1, 15.0, 1.0, |o, d| ((o.x - u.pos[0]).hypot(o.z - u.pos[2]) < far).then_some(d));
                if at != NONE && self.sees(terrain, &u, &self.units[at as usize], &def, u.kind) {
                    (u.target, open) = (at, true);
                }
            }
            // The enemy's hero, pointed out to them, before all others.
            let hunted = if def.ranged && u.team == 0 { self.hunted() } else { NONE };
            let prey = Some(hunted).filter(|k| def.ranged && *k != NONE && u.team == 0 && (squad.is_some_and(|s| s.prey != 0) || self.units.get(self.player.id as usize).is_some_and(|h| dist2(&u.pos, &h.pos) < groups::HEARD.powi(2)))).filter(|k| {
                let t = &self.units[*k as usize];
                t.alive && t.team != u.team && (t.pos[0] - u.pos[0]).hypot(t.pos[2] - u.pos[2]) < far && self.sees(terrain, &u, t, &def, u.kind)
            });
            if let Some(k) = prey {
                (u.target, open) = (k, true);
            }
            if !open && def.ranged && !self.solid.is_empty() {
                // The nearest is hidden: perhaps one who stands elsewhere is not. From a wall he tries harder.
                let mut hidden = vec![self.units[u.target as usize].pos];
                while !open && hidden.len() <= if u.deck != NONE { 10 } else { 1 } {
                    let other = self.find_target(i, &u, far, false, wing, wary, &hidden);
                    if other == NONE {
                        break;
                    }
                    if self.sees(terrain, &u, &self.units[other as usize], &def, u.kind) {
                        (u.target, open) = (other, true);
                    }
                    hidden.push(self.units[other as usize].pos);
                }
            }
            // Better one with no tree in the way; if all stand in the woods, he shoots into them all the same.
            if open && prey.is_none() && def.ranged && u.target != NONE && !self.wood_free(&u, &self.units[u.target as usize], &def) {
                let other = self.find_target(i, &u, far, false, wing, wary, &[self.units[u.target as usize].pos]);
                if other != NONE && self.wood_free(&u, &self.units[other as usize], &def) && self.sees(terrain, &u, &self.units[other as usize], &def, u.kind) {
                    u.target = other;
                }
            }
            // A great beast in reach is a mark nobody misses.
            if def.ranged && u.deck != NONE && !open {
                if let Some(b) = self.beasts.iter().copied().find(|b| {
                    let t = &self.units[*b as usize];
                    t.alive && t.team != u.team && (t.pos[0] - u.pos[0]).hypot(t.pos[2] - u.pos[2]) < far && self.sees(terrain, &u, t, &def, u.kind)
                }) {
                    (u.target, open) = (b, true);
                }
            }
            if !open && u.target != NONE {
                let p = self.units[u.target as usize].pos;
                let (dx, dz) = (p[0] - u.pos[0], p[2] - u.pos[2]);
                let l = dx.hypot(dz).max(0.1);
                // Not straight at him, there is something in between.
                let (sin, cos) = (2.2 * ((self.tick / 60 + u.seed) as f32 * 2.4).sin()).sin_cos();
                u.seek = if l < 24.0 && (p[1] - u.pos[1]).abs() < LEVEL { [(dx * cos + dz * sin) / l, (dz * cos - dx * sin) / l] } else { [0.0; 2] };
                u.target = NONE; // go on along the route instead
            } else {
                u.seek = [0.0; 2];
                if u.target != NONE && seen == NONE {
                    u.cooldown = u.cooldown.max(skill.react * (0.6 + 0.008 * (u.seed % 100) as f32));
                }
            }
        } else if lost {
            u.target = NONE;
        }
        // The daring push through to the bowmen, see sim/bold.rs.
        let push = if stunned || waver || ride.is_some() { None } else { self.breakthrough(i, &mut u) };

        let over = if !self.owners.is_empty() && self.game.is_some() && u.squad != NONE && u.post == NONE && u.mount == 0 && u.crew == 0 && (u.target == NONE || self.ladders.iter().any(|l| dist2(&self.spot(l).foot, &u.pos) < 16.0)) && !def.ranged && u.stun <= 0.0 && u.strike < 0.0 { self.storm(&u, i, out) } else { None };
        let duty = if u.crew != 0 { self.duty(&u) } else { None };
        if duty.is_some() {
            u.target = NONE;
        }
        let mut want = [0.0f32; 2];
        let mut leap = false;
        let mut in_range = false;
        let gate = if u.target == NONE && u.post == NONE { self.gate_near(&u, def.range.min(3.0)).or_else(|| if def.ranged || u.mount != 0 || self.places.iter().all(|p| p.top == [0; 2]) { None } else { self.hew(&u, def.range.min(3.0)).map(|k| perch::AT_TOWER + k) }) } else { None };
        if u.target != NONE {
            let t = self.units[u.target as usize];
            let (dx, dz) = (t.pos[0] - u.pos[0], t.pos[2] - u.pos[2]);
            let far = (dx * dx + dz * dz).sqrt().max(0.01);
            // Between the bodies, whatever their size.
            let dist = if def.ranged { far } else { (gap(&t, &self.shape(u.target as usize), u.pos[0], u.pos[2]) - (def.wide - 0.45)).max(0.01) };
            in_range = dist <= if def.ranged { reach * (1.0 + ((u.pos[1] - t.pos[1]) * 0.015).clamp(0.0, HIGH - 1.0)) } else if u.kind == RIDER { reach + CONTACT * u.vel[0].hypot(u.vel[1]) } else { reach };
            if u.kind == RIDER {
                want = [dx / far, dz / far]; // never stops among them
            } else if in_range {
                u.yaw = turn(u.yaw, dx.atan2(dz), 8.0 * DT);
                // Bowmen give way to blades while they reload.
                if def.ranged && !matches!(u.kind, FIRE_MAGE | ICE_MAGE) && u.post == NONE && dist < 8.0 && u.cooldown > 0.4 && u.strike < 0.0 && !DEFS[t.kind as usize].ranged {
                    want = [-dx / far * 0.85, -dz / far * 0.85];
                }
            } else if far > 15.0 && self.fords(&u, (t.pos[0], t.pos[2])) {
                // Not through the river after somebody far off: by the ways.
                want = terrain.follow(self.path(&u, self.game.as_ref().and_then(|m| self.aim(m, &u))), &u.pos);
            } else {
                want = [dx / far, dz / far];
            }
            if u.pass > 0.0 {
                want = [u.yaw.sin(), u.yaw.cos()]; // rides through them, laying about, and turns behind
                in_range &= u.kind == RIDER;
            }
            // Bowmen of a group stay with it between two shots.
            if let Some(v) = group.filter(|_| def.ranged && !leads && u.strike < 0.0 && u.cooldown > 0.3).and_then(|s| self.beside(&u, s)) {
                want = v;
            }
            in_range = self.make_room(i, &u, dist, far, [dx / far, dz / far], in_range, &mut want);
            if groups::bears(u.kind) && u.strike < 0.0 && !stunned {
                if t.target == i as u32 && t.strike > CONTACT - 1.5 * DT && !DEFS[t.kind as usize].ranged && dice.roll() < 0.55 * skill.guard {
                    u.guard = u.guard.max(CONTACT + 0.15); // sees the blow coming
                } else if DEFS[t.kind as usize].ranged && !in_range && dist > 4.0 {
                    u.guard = u.guard.max(0.3);
                }
            }
            let bid = squad.filter(|s| s.bid == groups::VOLLEY);
            let together = !def.ranged || (leads || dist < 16.0) && bid.is_none() || bid.or(squad.filter(|s| s.lead != 0 && !self.plain())).or(group).is_none_or(|s| self.volley(&u, s, def.interval * 1.1 + skill.react * 0.33));
            if in_range && together && !stunned && u.cooldown <= 0.0 && u.strike < 0.0 && (u.guard <= 0.0 || u.cooldown < -0.3) {
                (u.guard, u.bow) = (0.0, 0.0);
                u.cooldown = def.interval * (0.9 + 0.2 * dice.roll()) * self.mage_wait(u.kind) + skill.react * 0.33;
                u.strike = CONTACT;
                u.anim = ANIM_ATTACK + (dice.roll() * 4.0) as u8 % 4;
                u.anim_t = 0.0;
                if !def.ranged {
                    out.events.push(Event { what: What::Swing, pos: u.pos, a: groups::named(u.kind) as f32, b: 0.0 });
                }
            }
        } else if let Some(v) = duty.or(over) {
            want = v;
        } else if let Some(k) = gate {
            let g = if k >= perch::AT_TOWER { let t = &terrain.wild.towers[k - perch::AT_TOWER]; [t.at.0, t.y, t.at.1] } else { terrain.works.gates[k].pos };
            in_range = true;
            u.yaw = turn(u.yaw, (g[0] - u.pos[0]).atan2(g[2] - u.pos[2]), 8.0 * DT);
            if !stunned && u.cooldown <= 0.0 && u.strike < 0.0 {
                u.cooldown = def.interval * (0.9 + 0.2 * dice.roll()) + skill.react * 0.33;
                u.strike = CONTACT;
                u.anim = ANIM_ATTACK + (dice.roll() * 4.0) as u8 % 4;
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
                if want == [0.0; 2] && u.post == NONE {
                    u.hunt = NONE; // nobody gets up there: on with his orders
                    want = terrain.follow(self.path(&u, self.game.as_ref().and_then(|m| self.aim(m, &u))), &u.pos);
                }
            }
        } else {
            let goal = self.game.as_ref().and_then(|m| self.aim(m, &u));
            // Near his flag every man has his own place on guard.
            let post = goal.map(|f| {
                let (a, d) = ((u.seed % 628) as f32 * 0.01, 2.5 + (u.seed / 628 % 80) as f32 * 0.1);
                [f.0.0 + a.sin() * d - u.pos[0], f.0.1 + a.cos() * d - u.pos[2]]
            });
            let left = post.map_or(f32::MAX, |p| p[0].hypot(p[1]));
            let level = goal.is_none_or(|f| (terrain.height(f.0.0, f.0.1) - u.pos[1]).abs() < 3.0);
            // Forming up the captain keeps to his place instead of going for the enemy.
            let holds = self.game.as_ref().filter(|_| leads).and_then(|m| m.front(&m.squads[u.squad as usize])).is_some_and(|q| q.stage == FORM);
            let order = group.and_then(|s| if leads { self.ahead(&u, s, if holds { 0.0 } else { skill.sight }) } else { self.beside(&u, s) });
            let order = order.or_else(|| ride.and_then(|p| self.straight(&u, p, f32::MAX)));
            let order = order.or_else(|| squad.and_then(|s| self.bound(&u, s)));
            let station = order.or_else(|| self.game.as_ref().filter(|_| u.squad != NONE && u.deck == NONE).and_then(|m| self.station(m, &u, def.ranged)));
            if let Some(v) = station {
                want = v;
                if let Some(s) = group.filter(|s| s.face != (0.0, 0.0) && (v == [0.0; 2] || !leads && s.foe != NONE)) {
                    u.yaw = turn(u.yaw, s.face.0.atan2(s.face.1), 6.0 * DT);
                    in_range = true; // looks at the enemy, wherever he steps
                } else if v == [0.0; 2] {
                    u.yaw = turn(u.yaw, post.map_or(u.yaw, |p| p[0].atan2(p[1])), 4.0 * DT);
                }
            } else if left < 22.0 && (level || self.owners.is_empty()) && !post.is_some_and(|p| self.fords(&u, (u.pos[0] + p[0], u.pos[2] + p[1]))) && (left < 1.5 || self.owners.is_empty() || u.seek != [0.0; 2] || self.straight(&u, (u.pos[0] + post.unwrap()[0], u.pos[2] + post.unwrap()[1]), 30.0).is_some() || goal.is_some_and(|f| terrain.follow(f.1, &u.pos) == [0.0; 2])) {
                // Houses may stand between him and his place: then he keeps to the ways.
                let p = post.unwrap();
                leap = u.deck != NONE; // down from the terrace
                if u.seek != [0.0; 2] {
                    want = u.seek;
                } else {
                let k = if left < 0.7 { 0.0 } else { (left / 2.0).min(1.0) * 0.8 / left };
                want = [p[0] * k, p[1] * k];
                }
            } else {
                let [mut x, mut z] = terrain.follow(self.path(&u, goal), &u.pos);
                if let Some(f) = goal.filter(|_| u.deck != NONE && [x, z] == [0.0; 2]) {
                    // No way leads on from this wall: he jumps.
                    let (dx, dz) = (f.0.0 - u.pos[0], f.0.1 - u.pos[2]);
                    let l = dx.hypot(dz).max(1.0);
                    ([x, z], leap) = ([dx / l, dz / l], true);
                }
                if let Some(f) = goal.filter(|f| u.deck == NONE && ([x, z] == [0.0; 2] || terrain.is_blocked(u.pos[0], u.pos[2]) && f.1.ground[terrain.cell(u.pos[0], u.pos[2])] == 0 && dist2(&self.units[i].pos, &self.units[i].prev) < 1e-4)) {
                    // Pushed into a corner without a way: out to the nearest ground that has one.
                    let out = (0..36).map(|k| ((k % 12) as f32 * std::f32::consts::TAU / 12.0, (k / 12 + 1) as f32 * 2.0)).map(|(a, r)| (a.sin(), a.cos(), r)).find(|(a, b, r)| {
                        let p = (u.pos[0] + a * r, u.pos[2] + b * r);
                        !terrain.is_blocked(p.0, p.1) && f.1.ground[terrain.cell(p.0, p.1)] != 0
                    });
                    if let Some((a, b, _)) = out {
                        ([x, z], leap) = ([a, b], true);
                        // Climbs out, whatever shuts him in.
                        (u.pos[0], u.pos[2]) = (u.pos[0] + a * 1.5 * DT, u.pos[2] + b * 1.5 * DT);
                    }
                }
                // A small personal offset keeps columns from marching in one line. On stairs and walls there is no room for it.
                let narrow = u.deck != NONE || terrain.is_blocked(u.pos[0], u.pos[2]);
                let mut pace = 1.0;
                // Who has run against something tries it to the left and right.
                let old = &self.units[i];
                if u.balk <= 0.0 && u.vel[0].hypot(u.vel[1]) > 1.0 && dist2(&old.pos, &old.prev).sqrt() < 0.15 * DT * u.vel[0].hypot(u.vel[1]) {
                    u.balk = 1.5;
                }
                u.balk -= DT;
                let stuck = !narrow && u.balk > 0.0;
                let a = if narrow && squad.is_none_or(|s| s.lead == 0) { 0.0 } else if stuck { 2.0 * ((self.tick / 40 + u.seed) as f32 * 2.4).sin() } else if let Some(s) = squad.filter(|s| s.lead != 0 && !s.shape) {
                    // No room for a line: a narrow column, shields ahead, bows behind.
                    pace = if leads { (s.pace / def.speed).min(1.0) } else { groups::haste(u.kind) };
                    ((u.seed % 100) as f32 / 100.0 - 0.5) * 0.15
                } else if squad.is_some_and(|s| s.loose) {
                    // Bands of a few men, each with a way of its own: ahead, on the flanks, behind.
                    let band = groups::luck(u.squad * 4 + u.seed % 3);
                    pace = 0.72 + 0.28 * groups::luck(u.squad * 4 + u.seed % 3 + 7777);
                    (band - 0.5) * 1.3 + ((u.seed % 100) as f32 / 100.0 - 0.5) * 0.2
                } else { ((u.seed % 100) as f32 / 100.0 - 0.5) * 0.7 };
                if let Some(f) = goal.filter(|_| horse::mounted(u.kind)) {
                    pace *= horse::near_pace(&u, f.0);
                }
                want = [(x * a.cos() - z * a.sin()) * pace, (x * a.sin() + z * a.cos()) * pace];
                if u.deck == NONE && !leap && !self.owners.is_empty() {
                    want = terrain.around(&u.pos, want);
                }
            }
        }

        // A group that falls back, waits in reserve or manoeuvres goes its own way.
        if let Some(v) = squad.filter(|_| !stunned && duty.is_none()).and_then(|s| self.war_way(&u, s, leads)) {
            (want, in_range) = (v, false);
        }

        if let Some(v) = push {
            (want, in_range) = (v, false);
        }
        // On the march and while waiting, those of one special kind keep apart. In a group their places do that.
        if u.target == NONE && !stunned && u.post == NONE && u.deck == NONE && u.crew == 0 && group.is_none() && duty.is_none() && over.is_none() && gate.is_none() && self.spread(u.kind) {
            want = self.keep_apart(&u, want);
        }

        if let Some(s) = squad.filter(|_| u.target == NONE && !stunned) {
            if leads && group.is_some() {
                want = want.map(|w| w * (s.pace / def.speed).min(1.0));
            }
            // The wall: shields up while there is an enemy to face. Others lift them when shot at.
            // Pikemen keep them up all the way at bowmen.
            let bows = u.kind == PIKEMAN && group.is_some_and(|s| self.units.get(s.foe as usize).is_some_and(|f| f.alive && DEFS[f.kind as usize].ranged));
            if groups::bears(u.kind) && (bows || group.is_some_and(|s| s.foe != NONE && s.form == groups::WALL) || s.fire > self.tick && ((u.seed % 100) as f32) < 80.0 * skill.guard) {
                u.guard = u.guard.max(0.3);
            }
        }
        // The hero blocks as a pikeman: those beside him close up into a wall.
        if u.kind == PIKEMAN && self.player.input.block && i as u32 != self.player.id && !stunned {
            if let Some(h) = self.units.get(self.player.id as usize).filter(|h| h.alive && h.kind == PIKEMAN && h.team == u.team && dist2(&h.pos, &u.pos) < 16.0) {
                u.guard = u.guard.max(0.3);
                if u.target == NONE {
                    (want, in_range) = ([0.0; 2], true);
                    u.yaw = turn(u.yaw, h.yaw, 8.0 * DT);
                }
            }
        }

        if u.kind == PIKEMAN && !stunned && u.strike < 0.0 {
            if let Some(v) = squad.and_then(|s| self.covering(&u, s)) {
                (want, in_range) = (v, v == [0.0; 2]);
            }
        }

        if groups::named(u.kind) == groups::CAPTAIN {
            if (self.tick + i as u32) % 30 == 0 && u.arm == 0 {
                u.mark = if u.target == NONE { self.far_foe(&u) } else { NONE };
            }
            if let Some(t) = self.units.get(u.mark as usize).filter(|t| u.target == NONE && t.alive && t.team != u.team && !stunned) {
                // From the saddle he only throws fire.
                let fire = u.spell <= 0.0 && dist2(&t.pos, &u.pos) > 100.0;
                if u.kind == groups::CAPTAIN {
                    u.bow = u.bow.max(1.2);
                }
                if u.cooldown <= 0.0 && u.strike < 0.0 && (u.kind == groups::CAPTAIN || fire && self.dense(t)) {
                    u.arm = if fire && self.dense(t) { 2 } else { 1 };
                    if u.arm == 2 {
                        u.spell = groups::SPELL;
                    }
                    u.cooldown = 2.2 * (0.9 + 0.2 * dice.roll()) + skill.react;
                    (u.strike, u.anim, u.anim_t) = (CONTACT, ANIM_ATTACK + u.arm - 1, 0.0); // draws the bow, or throws
                }
                if u.arm != 0 {
                    (want, in_range) = ([0.0; 2], true);
                    u.yaw = turn(u.yaw, (t.pos[0] - u.pos[0]).atan2(t.pos[2] - u.pos[2]), 10.0 * DT);
                }
            }
        }

        if u.strike >= 0.0 {
            u.strike -= DT;
            if u.strike < 0.0 && u.arm != 0 {
                let arm = std::mem::take(&mut u.arm);
                if self.units.get(u.mark as usize).is_some_and(|t| t.alive && t.team != u.team) {
                    act(Act::Loose(u.mark, arm));
                }
            } else {
            if u.strike < 0.0 && u.kind == RIDER && gate.is_none() {
                // In full ride he hits whoever is nearest.
                let (mut best, units) = ((def.range + 0.9, NONE), &self.units);
                self.bodies(u.pos[0], u.pos[2], def.range + 1.0, |j| {
                    let (o, l) = (&units[j], gap(&u, &def, units[j].pos[0], units[j].pos[2]));
                    if o.alive && o.team != u.team && level(&u, o) && l - (self.defs[o.team as usize][o.kind as usize].wide - 0.45) < best.0 {
                        best = (l, j as u32);
                    }
                });
                u.target = best.1;
            }
            if u.strike < 0.0 && u.target == NONE {
                if let Some(k) = gate {
                    act(Act::Gate(k, def.damage * GATE_HARM));
                }
            } else if u.strike < 0.0 {
                let t = self.units[u.target as usize];
                let k = def.damage * against(u.kind, t.kind) * self.cramped(&u, &t);
                if u.kind == ICE_MAGE {
                    act(Act::Chill);
                } else if def.ranged {
                    act(Act::Shoot(u.target));
                } else if u.kind == 6 {
                    act(Act::Quake);
                } else if gap(&t, &self.shape(u.target as usize), u.pos[0], u.pos[2]) < def.range + 0.6 + def.wide - 0.45 && level(&u, &t) && (u.kind != PIKEMAN || ahead_of(&u, &t.pos) > 0.3) && (skill.miss == 0.0 || dice.roll() > skill.miss) {
                    let fast = u.kind == RIDER && u.vel[0].hypot(u.vel[1]) > 0.7 * def.speed;
                    act(Act::Hit(u.target, k * if fast && u.gait >= horse::CHARGE_RUN { horse::CHARGE_BLOW } else if fast { horse::FAST_BLOW } else { 1.0 }, u.pos));
                    if u.kind == RIDER {
                        u.pass = horse::PASS + 0.01 * (u.seed % 100) as f32;
                    }
                    if u.kind == 5 {
                        // The long blade goes on through two more.
                        let units = &self.units;
                        let mut more = vec![];
                        self.fine.each(u.pos[0], u.pos[2], def.range + 1.0, |j| {
                            let o = &units[j];
                            let (dx, dz) = (o.pos[0] - u.pos[0], o.pos[2] - u.pos[2]);
                            if j as u32 != u.target && o.alive && o.team != u.team && level(&u, o) && dx.hypot(dz) < def.range + 0.8 && dx * u.yaw.sin() + dz * u.yaw.cos() > 0.3 * dx.hypot(dz) {
                                more.push(j);
                            }
                        });
                        more.into_iter().take(2).for_each(|j| act(Act::Hit(j as u32, k * 0.7, u.pos)));
                    }
                }
            }
            }
        }

        if u.fear > 0.0 && self.rallied(&u) {
            u.fear = 0.0; // nobody flees from the banner
        }
        if u.fear > 0.0 {
            // Away from the hero, whoever stands in the way.
            u.fear -= DT;
            u.target = NONE;
            if let Some(h) = self.units.get(self.player.id as usize) {
                let (dx, dz) = (u.pos[0] - h.pos[0], u.pos[2] - h.pos[2]);
                let l = dx.hypot(dz).max(0.1);
                want = [1.4 * dx / l, 1.4 * dz / l];
            }
        } else if stunned {
            want = [0.0; 2];
        } else {
            want = self.to_banner(&u, self.bidden(i, &u, want));
            if u.kind == SUMMONER {
                want = self.shy(&u, want);
            }
            if u.duck > 0.0 {
                want = u.away; // out from under what is falling
            }
        }
        // Pikemen with raised shields stand shoulder to shoulder, closer than a crowd would let them.
        let room = if u.kind == PIKEMAN && u.guard > 0.0 && u.target == NONE { (groups::PIKE_GAP[self.races[u.team as usize] as usize % 3] - 0.51).max(0.1) } else { def.wide * 1.1 };
        let push = self.crowd(i, &u, room);
        let horse = horse::mounted(u.kind) && u.mount == 0;
        let s = def.speed * squad.filter(|s| s.war.slow && u.target == NONE).map_or(1.0, |_| front::MAIN_PACE) * if u.slow > 0.0 { 0.5 } else { 1.0 } * if u.guard > 0.0 { 0.8 } else { 1.0 } * if waver { 0.65 } else { 1.0 } * self.mire(&u, false);
        if !stunned && !in_range {
            self.rescue(i, &mut u, want, terrain);
        }
        let walk = if horse {
            // His body goes where it gallops: it does not turn on the spot.
            u.yaw = head;
            u.balk -= DT;
            if u.balk > 0.0 {
                let (s, c) = (if u.seed % 2 == 0 { 1.8f32 } else { -1.8 }).sin_cos();
                want = [want[0] * c - want[1] * s, want[0] * s + want[1] * c];
            }
            horse::gallop(&mut u, want, s, 1.0);
            horse::jostle(&mut u, push);
            self.meet(i, &mut u, &mut acts);
            [u.vel[0] + push[0] * 3.0, u.vel[1] + push[1] * 3.0]
        } else {
            for a in 0..2 {
                u.vel[a] += (want[a] * s + push[a] * 5.0 - u.vel[a]) * (10.0 * DT);
            }
            u.vel
        };
        let shut = &self.shut[u.team as usize];
        // On a watchtower he goes for the enemy beside him, or to the rail over the one below.
        let walk_up = if u.aloft() && !stunned && let Some(t) = self.units.get(u.target as usize) {
            if t.mount == u.mount { u.vel } else { let (dx, dz) = (t.pos[0] - u.pos[0], t.pos[2] - u.pos[2]); let l = dx.hypot(dz).max(0.1); [dx / l * 1.5 + push[0] * 2.0, dz / l * 1.5 + push[1] * 2.0] }
        } else { [push[0] * 2.0, push[1] * 2.0] };
        let aboard = u.mount != 0 && self.carry(&mut u, walk_up);
        if !aboard {
            let from = u.pos;
            slide(&mut u, terrain, walk, leap, shut);
            settle(&mut u, terrain);
            if horse {
                horse::bumped(&mut u, from, walk, if wades(terrain, &from) { WADE } else { 1.0 });
            }
        }
        let moving = !aboard && u.vel[0].hypot(u.vel[1]) > 0.6;
        if moving && !in_range && !stunned && !horse {
            u.yaw = turn(u.yaw, u.vel[0].atan2(u.vel[1]), 8.0 * DT);
        }
        let attacking = (ANIM_ATTACK..ANIM_HIT).contains(&u.anim) && u.anim_t < ATTACK_TIME.min(def.interval * 0.9);
        let busy = stunned || attacking && (!moving || u.strike >= 0.0 || u.kind == RIDER);
        if !busy {
            let a = if moving { ANIM_RUN } else { ANIM_IDLE };
            if a != u.anim {
                u.anim = a;
                u.anim_t = (u.seed % 100) as f32 * 0.01;
            }
        }
        if horse && u.anim == ANIM_RUN {
            // The legs keep time with the ground.
            u.anim_t -= DT * (1.0 - (u.vel[0].hypot(u.vel[1]) / def.speed).clamp(0.3, 1.15));
        }
        out.acts.append(&mut acts);
        u
    }

    /// `touch`: only men he could walk up to without changing between ground and wall.
    pub(super) fn find_target(&self, i: usize, u: &Unit, range: f32, touch: bool, wing: bool, wary: bool, but: &[[f32; 3]]) -> u32 {
        // Men on the wings go for the bows.
        let least = if wing || u.kind == FIRE_MAGE { 0.4 } else { 1.0 };
        self.coarse.nearest(1 - u.team as usize, u.pos[0], u.pos[2], range, least, |o, d| {
            // Who stands in high grass is seen only from close by.
            if d > 100.0 && self.terrain.hides(o.x, o.z) {
                return None;
            }
            if d > 64.0 && d > self.shows(&self.units[o.id as usize]).powi(2) {
                return None;
            }
            if !wary && self.overlooks(u, o.x, o.z, d, range) || but.iter().any(|p| (o.x - p[0]).hypot(o.z - p[2]) < 11.0) {
                return None;
            }
            let near = !touch || o.up == (u.deck != NONE) || level_at(u.pos[1], u.kind, o.y, o.kind);
            // From above he shoots further.
            if !touch && d > (range / HIGH * (1.0 + ((u.pos[1] - o.y) * 0.015).clamp(0.0, HIGH - 1.0))).powi(2) {
                return None;
            }
            // Blades reach only those on the same watchtower.
            if touch && self.units[o.id as usize].mount.max(perch::PERCH) != u.mount.max(perch::PERCH) {
                return None;
            }
            // Nobody on the ground runs after one who is up in the air.
            if touch && o.y > u.pos[1] + 3.0 && !o.up && o.y > self.terrain.height(o.x, o.z) + 3.0 {
                return None;
            }
            // Riders look for men in the open and keep off pikes and woods.
            let shy = if u.kind == RIDER { if o.kind == PIKEMAN { 6.0 } else if self.terrain.woody(o.x, o.z) { 3.0 } else { 1.0 } } else { 1.0 };
            let d = if wing && DEFS[o.kind as usize].ranged { d * 0.4 } else { d };
            (near && !self.veiled(u, o.id as usize)).then(|| shy * if self.plain() { d } else { self.liking(u, i, o.id as usize, o.kind, o.x, o.z, d) })
        })
    }
}

#[cfg(test)]
mod wall_tests {
    use super::*;

    /// A great beast and a crowd beside and before a manned castle: who on the walls with an enemy in reach shoots within 20 s?
    fn share(race: u32) {
        let m = crate::land::world::Map::of("L03D", 5, [race; 2]);
        let mut s = Sim::new(m.terrain, m.bases);
        s.hold(&m.owners);
        s.level = 3;
        // As in the game, where the land and the buildings' shapes stop shots, not their coarse outlines. The shapes
        // themselves come from the game's models, which tests do not have: one far plate stands for them.
        let mut plate = s.terrain.works.pieces[0].clone();
        (plate.pos, plate.yaw, plate.scale) = ([0.0, 900.0, 0.0], 0.0, [1.0; 3]);
        let shape = std::collections::HashMap::from([("far".to_string(), vec![[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0f32]])]);
        s.solid = std::sync::Arc::new(crate::land::solid::Solid::build(s.terrain.size, &shape, std::slice::from_ref(&plate), |_| "far".to_string()));
        assert!(!s.solid.is_empty());
        s.start(&m.flags, [150; 2], &[0.35, 0.2, 0.3, 0.0, 0.15], [400; 2], 1e9);
        let own = s.owners[0];
        for u in s.units.iter_mut().filter(|u| u.team != own) {
            u.alive = false;
        }
        let c = s.terrain.works.castles[0].clone();
        let (f, side) = (c.turn, (c.turn.1, -c.turn.0));
        let at = |a: f32, d: f32| (c.centre.0 + side.0 * a + f.0 * d, c.centre.1 + side.1 * a + f.1 * d);
        // Before and beside the foremost shooting place.
        let along = |p: (f32, f32), v: (f32, f32)| (p.0 - c.centre.0) * v.0 + (p.1 - c.centre.1) * v.1;
        let mid = c.posts.iter().filter(|p| p.deck != NONE).map(|p| p.at).max_by(|a, b| along(*a, f).total_cmp(&along(*b, f))).unwrap();
        let (front, flank) = (along(mid, f), along(mid, side));
        let mut foes = vec![(BEAST, at(flank + 12.0, front + 25.0))];
        foes.extend((0..60).map(|k| (0u8, at(flank + (k % 12) as f32 * 2.0 - 12.0, front + 6.0 + (k / 12) as f32 * 3.0))));
        foes.extend((0..60).map(|k| (0u8, at(flank + 30.0 + (k / 12) as f32 * 3.0, front - 30.0 + (k % 12) as f32 * 2.0))));
        let foes: Vec<usize> = foes.into_iter().map(|(k, p)| s.spawn(1 - own, k, p.0, p.1, 0.0) as usize).collect();
        // Thirty bowmen on the shooting places round the attacked corner.
        let works = s.terrain.works.clone();
        let mut posts: Vec<_> = c.posts.iter().filter(|p| p.deck != NONE && !works.decks[p.deck as usize].dead).collect();
        posts.sort_by(|a, b| (a.at.0 - mid.0).hypot(a.at.1 - mid.1).total_cmp(&(b.at.0 - mid.0).hypot(b.at.1 - mid.1)));
        let bows: Vec<usize> = (0..s.units.len()).filter(|i| s.units[*i].alive && s.units[*i].team == own && DEFS[s.units[*i].kind as usize].ranged).take(30).collect();
        for (i, p) in bows.iter().zip(posts.iter().step_by(2)) {
            let k = c.posts.iter().position(|q| q.at == p.at).unwrap();
            let u = &mut s.units[*i];
            u.pos = [p.at.0, works.decks[p.deck as usize].height(p.at.0, p.at.1), p.at.1];
            (u.prev, u.deck, u.post, u.yaw) = (u.pos, p.deck, k as u32, (c.turn.0).atan2(c.turn.1));
            s.posts[0][k] = *i as u32;
        }
        let hold: Vec<_> = foes.iter().map(|i| s.units[*i].pos).collect();
        let mut shot = vec![false; s.units.len()];
        let mut near = vec![false; s.units.len()];
        s.step();
        for t in 0..30 * 20 {
            for (i, p) in foes.iter().zip(&hold) {
                let u = &mut s.units[*i];
                (u.pos, u.hp, u.stun, u.alive) = (*p, 1e7, 9.0, true);
            }
            s.step();
            s.events.clear();
            for (i, u) in s.units.iter().enumerate().take(shot.len()) {
                if u.alive && u.team == own && u.deck != NONE && DEFS[u.kind as usize].ranged {
                    shot[i] |= u.strike >= 0.0;
                    let reach = s.defs[own as usize][u.kind as usize].range * s.skill(own).reach * 1.25;
                    near[i] |= t < 150 && hold.iter().any(|p| (p[0] - u.pos[0]).hypot(p[2] - u.pos[2]) < reach);
                }
            }
        }
        let n = near.iter().filter(|b| **b).count();
        let k = near.iter().zip(&shot).filter(|(a, b)| **a && **b).count();
        println!("race {race}: {k} of {n} archers on the walls shot");
        assert!(k * 5 > n * 4, "race {race}: {k} of {n}");
    }

    #[test]
    fn wall_archers_shoot_men() {
        share(0);
    }

    #[test]
    fn wall_archers_shoot_elves() {
        share(1);
    }

    #[test]
    fn wall_archers_shoot_dead() {
        share(2);
    }
}
