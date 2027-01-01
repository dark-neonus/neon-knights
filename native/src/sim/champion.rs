//! The enemy's hero, led by nobody: what he looks for, which weapon and skill he takes, when he flees and when he comes back.
//! He walks, strikes and flies by the same rules as the player's hero.
use super::magic::*;
use super::*;

/// Seconds until he comes back, share of his health at which he flees and at which he returns to the fight, and what rest gives him per second.
const AWAY: f32 = 40.0;
const FLEE: f32 = 0.3;
const FIT: f32 = 0.85;
const REST_HP: f32 = 0.05;
/// Seconds he leaves a player alone who has just entered.
const TRUCE: f32 = 14.0;
/// What reaches him of the blows of common men; without this nobody would ever see him.
const TOUGH: f32 = 0.4;
/// By level: strength of his blows, seconds between two skills, and how many he knows.
const LEVELS: [(f32, f32, usize); 5] = [(0.45, 11.0, 2), (0.65, 7.5, 3), (0.85, 5.0, 5), (1.0, 3.5, 6), (1.15, 2.2, 8)];
/// Skills of each people, the first ones first.
const LORE: [[usize; 8]; 3] = [[SPLIT, BOLT, LEAP, BANNER, CHARGE, STEEL, GIANT, PHOENIX], [ARCHERS, THORNS, BLINK, NOVA, GUARDIAN, EMBER, TORNADO, EVADE], [DRAIN, MIRROR, RAISE, FOG, NOVA, THIRST, BLINK, EVADE]];

#[derive(Clone, Default, Serialize, Deserialize)]
#[serde(default)]
pub struct Champion {
    /// What he holds, and seconds until each can be used again.
    pub item: u8,
    wait: [f32; 4],
    pub horse: bool,
    flees: bool,
    /// Tick at which he returns, 0 while he lives.
    pub back: u32,
    /// Seconds until his next skill, since he was last hurt, and since he last came forward.
    next: f32,
    calm: f32,
    stuck: f32,
    /// The side he circles to.
    side: f32,
    hp: f32,
    /// The player as he last saw him, and seconds until he hunts a new one: nobody is slain again the moment he returns.
    prey: u32,
    truce: f32,
    /// He has been seen on the field.
    known: bool,
}

impl Sim {
    /// The enemy's hero enters. Called once at the start of a battle.
    pub(super) fn crown(&mut self, id: u32) {
        let people = self.races[1] as usize % 3;
        let mut ranks = [0; SKILL_COUNT];
        for k in LORE[people].iter().take(LEVELS[self.level.clamp(1, 5) as usize - 1].2) {
            ranks[*k] = if matches!(*k, STEEL | EMBER | EVADE) { 2 } else { 1 };
        }
        (ranks[WINGS], ranks[HEAL]) = (1, 1);
        self.magic.heroes[1] = Hero { id, ranks, ..Default::default() };
        self.magic.champion = Champion { side: 1.0, next: 3.0, known: self.magic.champion.known, ..Default::default() };
    }

    /// Is this the enemy's hero himself, not one of his images?
    pub(super) fn champion(&self, i: usize) -> bool {
        self.magic.heroes[1].id == i as u32 && self.units[i].kind == HERO && self.units[i].team == 1
    }

    /// Common men hardly wound him.
    pub(super) fn tough(&self, i: usize, by: u32) -> f32 {
        if self.champion(i) && by != self.player.id { TOUGH } else { 1.0 }
    }

    /// Whom he goes for: the player's hero before everybody, any other body of the player if he is near, else the nearest.
    fn rival(&self, u: &Unit) -> u32 {
        let p = self.player.id;
        if let Some(o) = self.units.get(p as usize).filter(|o| o.alive && !self.veiled(u, p as usize) && self.aware(u, o)) {
            let l = dist2(&o.pos, &u.pos);
            if o.kind == HERO && self.magic.champion.truce <= 0.0 || l < if self.magic.champion.truce > 0.0 { 12.0f32 } else { 45.0 }.powi(2) {
                return p;
            }
        }
        let told = self.told(1);
        let near = self.eyesight();
        self.coarse.nearest(0, u.pos[0], u.pos[2], 1500.0, 1.0, |o, d| ((d < near.min(self.shows(&self.units[o.id as usize]) * (1.4 - 0.4 * self.light.dark)).powi(2) || told.as_ref().is_none_or(|t| t.contains(&self.plot(o.x, o.z)))) && o.kind != FLYER && !(d > 400.0 && self.terrain.hides(o.x, o.z))).then_some(d))
    }

    /// Does he see him, or does somebody of his side just now? He knows no more than that.
    fn aware(&self, u: &Unit, o: &Unit) -> bool {
        let d = dist2(&o.pos, &u.pos);
        let far = self.eyesight().min(self.shows(o));
        d < far.min(30.0).powi(2) || d < far.powi(2) && self.overland(u.pos, (o.pos[0], o.pos[2])) || self.told(1).is_none_or(|t| t.contains(&self.plot(o.pos[0], o.pos[2])))
    }

    /// Where he looks for enemies when he knows of none: where they were last seen, else at a flag that is not his.
    fn search(&self, u: &Unit) -> (f32, f32) {
        let here = (u.pos[0], u.pos[2]);
        let near = |a: &(f32, f32), b: &(f32, f32)| eyes::off(*a, here).total_cmp(&eyes::off(*b, here));
        let Some(m) = &self.game else { return self.base[0] };
        let last = m.eyes.get(1).and_then(|e| e.places().filter(|p| eyes::off(*p, here) > 25.0).min_by(near));
        last.or_else(|| m.flags.iter().filter(|f| f.owner != 1).map(|f| f.pos).min_by(near)).unwrap_or(self.base[0])
    }

    /// Where he rests: his base or a flag of his side without enemies.
    fn refuge(&self, u: &Unit) -> [f32; 2] {
        let mut all = self.camps.as_ref().filter(|c| c.0 == 1).map_or_else(|| vec![self.base[1]], |c| c.1.clone());
        if let Some(m) = &self.game {
            all.extend(m.flags.iter().filter(|f| f.owner == 1 && f.count[0] == 0).map(|f| f.pos));
        }
        let cost = |p: &(f32, f32)| (p.0 - u.pos[0]).hypot(p.1 - u.pos[2]) + 40.0 * self.around(p.0, p.1, 50.0)[0] as f32;
        let p = all.into_iter().min_by(|a, b| cost(a).total_cmp(&cost(b))).unwrap();
        [p.0, p.1]
    }

    /// He falls or is away: when and where he returns.
    fn absent(&mut self) {
        let c = &mut self.magic.champion;
        if c.back == 0 {
            c.back = self.tick + (AWAY / DT) as u32;
            let at = self.units.get(self.magic.heroes[1].id as usize).map_or([0.0; 3], |u| u.pos);
            self.tell(What::Champion, at, 1.0, 1.0);
            return;
        }
        let Some(m) = self.game.as_mut().filter(|m| self.tick >= self.magic.champion.back && m.winner < 0 && m.pool[1] > 0) else { return };
        m.pool[1] -= 1;
        let m = self.game.take().expect("checked above");
        let p = self.arrive(&m, 1, self.base[0]);
        self.game = Some(m);
        let id = self.spawn(1, HERO, p.0, p.1, 6.0);
        self.crown(id);
        let at = self.units[id as usize].pos;
        self.tell(What::Champion, at, 2.0, 1.0);
    }

    /// One tick of his life. Before `step_magic`, which carries out the skill he has chosen.
    pub(super) fn step_champion(&mut self) {
        let id = self.magic.heroes[1].id;
        if id == NONE {
            return;
        }
        let i = id as usize;
        if !self.units.get(i).is_some_and(|u| u.alive) || !self.champion(i) {
            return self.absent();
        }
        let still = dist2(&self.units[i].pos, &self.units[i].prev) < 1e-4;
        if !self.wear(i) {
            return;
        }
        let terrain = self.terrain.clone();
        let mut u = self.units[i];
        let mut c = self.magic.champion.clone();
        let grade = LEVELS[self.level.clamp(1, 5) as usize - 1];
        let skill = self.skill(1);
        let most = self.defs[1][HERO as usize].hp;
        let slow = self.tick % 9 == 0;
        for w in c.wait.iter_mut().chain([&mut c.next, &mut u.cooldown, &mut u.stun, &mut u.poise, &mut u.guard]) {
            *w -= DT;
        }
        let stunned = u.stun > 0.0;
        c.calm = if u.hp < c.hp - 0.01 { 0.0 } else { c.calm + DT };
        if c.calm > REST {
            u.hp = (u.hp + most * REST_HP * DT).min(most);
        }
        c.hp = u.hp;
        c.flees = u.hp < if c.flees { FIT } else { FLEE } * most;
        if c.prey != self.player.id {
            c.prey = self.player.id;
            self.magic.champion.truce = TRUCE;
        }
        c.truce = self.magic.champion.truce - DT;
        self.magic.champion.truce = c.truce;
        if slow || u.target == NONE {
            u.target = self.rival(&u);
        }
        let foe = self.units.get(u.target as usize).filter(|t| t.alive && t.team == 0).copied();
        let winged = self.magic.heroes[1].winged;
        let mut input = Input { yaw: u.yaw, ..Default::default() };
        let mut cast = 0;
        let use_ = |s: &Self, k: usize| {
            let h = &s.magic.heroes[1];
            let n = ACTIVE.iter().position(|a| a.0 == k).unwrap();
            if h.ranks[k] > 0 && h.wait[n] <= 0.0 && h.mana >= ACTIVE[n].2 { n as u8 + 1 } else { 0 }
        };
        let spot = if c.flees { let p = self.refuge(&u); Some([p[0], terrain.height(p[0], p[1]), p[1]]) } else { Some(foe.map_or_else(|| { let p = self.search(&u); [p.0, terrain.height(p.0, p.1), p.1] }, |t| t.pos)) };
        let mut strike = false;
        let mut in_reach = false;
        if let Some(to) = spot {
            let (dx, dz) = (to[0] - u.pos[0], to[2] - u.pos[2]);
            let l = dx.hypot(dz).max(0.05);
            let dir = [dx / l, dz / l];
            let up = to[1] - u.pos[1];
            input.yaw = dx.atan2(dz);
            input.pitch = (up + 0.4).atan2(l);
            let fighting = !c.flees && foe.is_some();
            let aloft = foe.is_some_and(|t| t.pos[1] > terrain.height(t.pos[0], t.pos[2]) + 4.0);
            if winged {
                c.horse = false;
                let low = u.pos[1] - terrain.cover(u.pos[0], u.pos[2]);
                let wait = self.magic.heroes[1].dash_wait;
                let far = [0.0, 12.0, 26.0].map(|k| terrain.cover(u.pos[0] + dir[0] * k, u.pos[2] + dir[1] * k)).into_iter().fold(f32::MIN, f32::max);
                if fighting && l < 24.0 && l > 2.0 && wait <= 0.0 && !stunned && self.free_line(&u, &to) {
                    (strike, input.pitch) = (true, (up + 0.3).atan2(l));
                } else if l > 26.0 || c.flees && l > 8.0 {
                    // Over hills and walls to him.
                    (input.walk, input.run, input.pitch) = (dir, true, 0.0);
                    input.jump = u.pos[1] < far + 12.0;
                    input.crouch = !input.jump && u.pos[1] > far + 24.0;
                } else if aloft && fighting {
                    // A fight in the air: circles until the next dash.
                    input.walk = [dir[1] * c.side - dir[0] * 0.3, -dir[0] * c.side - dir[1] * 0.3];
                    (input.run, input.pitch) = (true, 0.0);
                    (input.jump, input.crouch) = (up > 0.0 || low < 3.0, up < -4.0);
                } else {
                    // Down beside him, or at his place of rest.
                    input.walk = if l > 6.0 { dir } else { [0.0; 2] };
                    (input.pitch, input.crouch) = (0.0, true);
                }
                c.stuck = if still { c.stuck + DT } else { (c.stuck - DT).max(0.0) };
                if c.stuck > 0.5 {
                    (input.jump, input.crouch) = (c.stuck % 2.0 < 1.4, false);
                    input.walk = [dir[1] * c.side, -dir[0] * c.side];
                }
            } else if !stunned {
                let open = self.free_line(&u, &to) && terrain.deck_at(to[0], to[2], to[1]) == u.deck;
                c.stuck = if l > 5.0 && u.strike < 0.0 && still { c.stuck + DT } else { (c.stuck - DT).max(0.0) };
                // The air for long ways, for what he cannot walk to and for enemies who fly.
                if l > 95.0 || aloft && l < 60.0 || c.flees && l > 25.0 || (!open || up.abs() > 5.0 || c.stuck > 1.0) && l > 9.0 {
                    cast = use_(self, WINGS);
                }
                c.horse = cast == 0 && u.deck == NONE && u.strike < 0.0 && open && (l > 28.0 || c.horse && l > 7.0) && !terrain.works.castles.iter().any(|k| (k.centre.0 - u.pos[0]).abs().max((k.centre.1 - u.pos[2]).abs()) < k.half + 4.0);
                in_reach = fighting && l < 6.0;
                input.walk = if c.flees && l < 6.0 { [0.0; 2] } else { dir };
            }
            if fighting && !winged && !stunned {
                let t = foe.unwrap();
                let hero = u.target == self.player.id;
                let l = gap(&t, &DEFS[t.kind as usize], u.pos[0], u.pos[2]).max(0.05);
                let close = if slow { self.around(u.pos[0], u.pos[2], 5.0)[0] } else { 0 };
                let sight = l > 7.0 && self.free_line(&u, &t.pos);
                if slow && u.strike < 0.0 {
                    let crowd = self.dense(&t);
                    let to = if (close >= 4 || hero && l < 4.0 && self.tick / 90 % 3 == 0) && c.wait[2] <= 0.0 { 2 } else if l < 8.0 { 0 } else if sight && l < 60.0 && c.wait[3] <= 0.0 && (crowd || hero) { 3 } else if sight && l < 75.0 && (l > 25.0 || t.deck != u.deck) { 1 } else { 0 };
                    if to != c.item && u.cooldown < 0.4 {
                        c.wait[c.item as usize] = u.cooldown.max(0.0);
                        c.item = to;
                        u.cooldown = c.wait[to as usize].max(0.25);
                    }
                    if self.rand() < 0.12 {
                        c.side = -c.side;
                    }
                }
                let def = self.skilled(1, hero_arms(self.defs[1][HERO as usize], c.item), c.item);
                let ready = u.strike < 0.0 && u.cooldown <= 0.0 && u.guard <= 0.0;
                if def.ranged {
                    if sight && l < 80.0 {
                        in_reach = true;
                        // Draws near slowly and never stands still for long.
                        let k = if l > 30.0 { 0.5 } else { -0.2 };
                        input.walk = [(dir[0] * k + dir[1] * c.side * 0.7), (dir[1] * k - dir[0] * c.side * 0.7)];
                        if ready {
                            u.strike = 0.35;
                        }
                    }
                } else {
                    let reach = def.range + def.wide - 0.45;
                    if l < reach && level(&u, &t) {
                        input.walk = [dir[1] * c.side * 0.35, -dir[0] * c.side * 0.35];
                        if ready {
                            u.strike = 0.22;
                            self.tell(What::Swing, u.pos, HERO as f32, 0.0);
                        } else if u.cooldown > 0.3 && u.strike < 0.0 && l < reach - 0.8 {
                            input.walk = [-dir[0] * 0.5, -dir[1] * 0.5]; // out of reach until the next blow
                        }
                    }
                    let swings = if hero { self.player.input.attack > 0.0 || t.strike >= 0.0 } else { t.strike > 0.0 && t.strike < 0.2 };
                    if swings && l < 5.0 && u.strike < 0.0 && u.guard <= -0.8 && self.rand() < 0.5 * skill.guard {
                        u.guard = 0.45;
                    }
                }
                if u.strike >= 0.0 && u.anim < ANIM_ATTACK || u.strike >= 0.0 && u.cooldown <= 0.0 {
                    u.cooldown = def.interval + skill.react * 0.5;
                    (u.anim, u.anim_t) = (ANIM_ATTACK + (self.rand() * 4.0) as u8 % 4, if def.ranged { 0.05 } else { 0.18 });
                }
                if slow && cast == 0 && c.next <= 0.0 && u.strike < 0.0 {
                    cast = self.choose(&u, &t, l, sight, close, use_);
                    if cast != 0 {
                        c.next = grade.1 * (0.8 + 0.4 * self.rand());
                    }
                }
            }
            if c.flees && !winged && c.next <= 0.0 && slow && self.around(u.pos[0], u.pos[2], 14.0)[0] > 0 {
                cast = [MIRROR, FOG, THORNS, NOVA].into_iter().map(|k| use_(self, k)).find(|k| *k != 0).unwrap_or(cast);
                c.next = 2.0;
            }
        }
        if u.hp < 0.4 * most && use_(self, HEAL) != 0 {
            cast = use_(self, HEAL);
        }
        let hero = &mut self.magic.heroes[1];
        if cast != 0 {
            hero.cast = cast;
        }
        hero.aim = [input.yaw, input.pitch];
        if strike {
            hero.strike = true;
        }

        // --- his body
        let def = self.defs[1][HERO as usize];
        let mut blow = false;
        if u.strike >= 0.0 {
            u.strike -= DT;
            blow = u.strike < 0.0 && !stunned;
        }
        if u.chill > 0.0 {
            input.walk = [0.0; 2];
        }
        if winged {
            u.yaw = turn(u.yaw, input.yaw, 7.0 * DT);
            self.soar(1, &mut u, &input, def.speed);
        } else {
            let leaping = self.magic.heroes[1].leap > 0.0;
            let pace = if c.horse { HORSE_SPEED * 1.2 * self.might } else { def.speed * if in_reach { 1.0 } else { 1.5 } } * if stunned { 0.0 } else if u.guard > 0.0 { 0.5 } else { 1.0 } * if u.slow > 0.0 { 0.5 } else { 1.0 } * self.mire(&u, c.horse);
            let push = self.crowd(i, &u, 0.7);
            let way = if in_reach || leaping { input.walk } else { terrain.around(&u.pos, input.walk) };
            let grip = if c.horse { 4.0 } else { 10.0 };
            for a in 0..2 {
                u.vel[a] += (way[a] * pace + push[a] * 3.0 - u.vel[a]) * grip * DT;
            }
            let walk = u.vel;
            let shut = self.shut[1].clone();
            slide(&mut u, &terrain, walk, true, &shut);
            settle(&mut u, &terrain);
            u.deck = terrain.deck_at(u.pos[0], u.pos[2], u.pos[1]);
            let moving = u.vel[0].hypot(u.vel[1]) > 0.6;
            let face = if in_reach || u.strike >= 0.0 { input.yaw } else if moving { u.vel[0].atan2(u.vel[1]) } else { u.yaw };
            if !stunned {
                u.yaw = turn(u.yaw, face, 10.0 * DT);
            }
            let busy = stunned || (ANIM_ATTACK..ANIM_HIT).contains(&u.anim) && u.anim_t < 0.8;
            let a = if moving { ANIM_RUN } else { ANIM_IDLE };
            if !busy && a != u.anim {
                (u.anim, u.anim_t) = (a, 0.0);
            }
        }
        if winged {
            let a = if self.magic.heroes[1].dash > 0.0 { ANIM_ATTACK } else if u.vel[0].hypot(u.vel[1]) > 3.0 { ANIM_RUN } else { ANIM_IDLE };
            if a != u.anim && u.stun <= 0.0 {
                (u.anim, u.anim_t) = (a, 0.0);
            }
        }
        u.look = if winged { WITH_WINGS } else if c.horse { ON_HORSE } else { 0 };
        let first = !c.known;
        c.known = true;
        self.units[i] = u;
        self.magic.champion = c;
        if first {
            self.tell(What::Champion, u.pos, 0.0, 1.0);
        }
        if blow {
            self.smite(i, foe, grade.0);
        }
    }

    /// The blow or the shot he has begun.
    fn smite(&mut self, i: usize, foe: Option<Unit>, strength: f32) {
        let u = self.units[i];
        let item = self.magic.champion.item;
        let def = self.skilled(1, hero_arms(self.defs[1][HERO as usize], item), item);
        let skill = self.skill(1);
        if def.ranged {
            let Some(t) = foe else { return };
            let fire = item == 3;
            let from = [u.pos[0], u.pos[1] + 0.86 * def.tall, u.pos[2]];
            let (dx, dz) = (t.pos[0] - from[0], t.pos[2] - from[2]);
            let l = dx.hypot(dz).max(1.0);
            let time = l / if fire { 46.0 } else { 72.0 };
            let spread = 0.02 * l * skill.scatter * self.blur_at(&t);
            let e = [(self.rand() - 0.5) * spread, (self.rand() - 0.5) * spread];
            let gone = [0, 2].map(|k| (t.pos[k] - t.prev[k]) / DT * skill.lead);
            let y = t.pos[1] + if fire { 0.3 } else { 0.6 } * DEFS[t.kind as usize].tall - from[1];
            let vel = [dx / time + gone[0] + e[0] / time, y / time + 0.5 * GRAVITY * if fire { FLOAT } else { 1.0 } * (time + DT), dz / time + gone[1] + e[1] / time];
            let ember = 1.0 + 0.12 * self.magic.heroes[1].ranks[EMBER] as f32;
            self.arrows.push(Arrow { skill: 0, flame: false, pos: from, prev: from, vel, team: 1, damage: def.damage * strength * if fire { 0.9 } else { PLAYER_ARROW }, life: 6.0, look: 0, by: i as u32, fire, blast: BLAST * ember * 0.9, pierce: false, from: from[1], through: 0, grade: 1 });
            self.tell(if fire { What::Cast } else { What::Shoot }, u.pos, HERO as f32, 1.0);
        } else if item == 2 {
            let at = [u.pos[0] + u.yaw.sin() * 1.8, u.pos[1], u.pos[2] + u.yaw.cos() * 1.8];
            self.tell(What::Wave, at, WAVE * 0.8, 0.7);
            self.burst(at, WAVE * 0.8, def.damage * strength * 1.2, 1, i as u32, None);
        } else {
            let reach = def.range + def.wide - 0.45 + 0.7;
            let struck: Vec<usize> = self.foes(1, u.pos, reach).into_iter().map(|q| q.1).filter(|j| {
                let o = &self.units[*j];
                let (dx, dz) = (o.pos[0] - u.pos[0], o.pos[2] - u.pos[2]);
                level(&u, o) && dx * u.yaw.sin() + dz * u.yaw.cos() > 0.4 * dx.hypot(dz)
            }).take(3).collect();
            for (n, j) in struck.into_iter().enumerate() {
                self.hurt(j, def.damage * strength * [1.2, 0.8, 0.6][n], Some(u.pos), i as u32);
            }
        }
    }

    /// The skill that fits this moment, as a number for `cast`; 0 for none.
    fn choose(&self, u: &Unit, t: &Unit, l: f32, sight: bool, close: u32, ready: impl Fn(&Self, usize) -> u8) -> u8 {
        let hero = u.target == self.player.id;
        let weak = u.hp < 0.65 * self.defs[1][HERO as usize].hp;
        let many = self.foes(1, u.pos, 13.0).len();
        let dead = || self.corpses.iter().filter(|c| dist2(&self.units[**c as usize].pos, &u.pos) < 300.0).count();
        LORE.iter().flatten().chain([&RAIN, &MIRE]).copied().filter(|k| match *k {
            SPLIT => sight && l < 26.0,
            BOLT => l < 40.0 && l > 5.0,
            LEAP => l > 9.0 && l < 18.0 && sight,
            BANNER | GUARDIAN => l < 45.0,
            CHARGE | ARCHERS => l > 10.0 && l < 45.0,
            GIANT => l < 12.0 && (hero || close > 2),
            THORNS => weak && l > 5.0 && l < 20.0,
            BLINK => l > 12.0 && l < 30.0 && sight,
            NOVA => many >= 5 || hero && l < 10.0,
            TORNADO | RAIN => l > 8.0 && l < 45.0 && self.dense(t),
            DRAIN => weak && many > 0 || many >= 5,
            MIRROR => weak && l < 15.0,
            RAISE => dead() >= 4,
            FOG => weak && t.deck != NONE,
            MIRE => l > 12.0 && l < 40.0,
            _ => false,
        }).map(|k| ready(self, k)).find(|k| *k != 0).unwrap_or(0)
    }

    /// Nothing stands between his eyes and that place.
    fn free_line(&self, u: &Unit, to: &[f32; 3]) -> bool {
        let (a, b) = ([u.pos[0], u.pos[1] + 2.2, u.pos[2]], [to[0], to[1] + 1.4, to[2]]);
        if !self.solid.is_empty() && self.solid.crossing(a, b).is_some() {
            return false;
        }
        let n = (dist2(&a, &b).sqrt() / 2.0) as u32;
        (1..n).all(|k| {
            let s = k as f32 / n as f32;
            let q = [0, 1, 2].map(|i| a[i] + (b[i] - a[i]) * s);
            q[1] > if self.solid.is_empty() { self.terrain.cover(q[0], q[2]) } else { self.terrain.height(q[0], q[2]) }
        })
    }

    /// For the map and the picture: is he there, his place, share of his health, seconds until he returns, 1 with wings and 2 on his horse, direction and speed.
    pub fn enemy_hero(&self, f: f32) -> Option<[f32; 9]> {
        let h = &self.magic.heroes[1];
        let u = self.units.get(h.id as usize)?;
        let (c, here) = (&self.magic.champion, u.alive && self.champion(h.id as usize));
        let l = |k: usize| u.prev[k] + (u.pos[k] - u.prev[k]) * f;
        Some([here as u8 as f32, l(0), l(1), l(2), if here { u.hp / self.defs[1][HERO as usize].hp } else { 0.0 }, c.back.saturating_sub(self.tick) as f32 * DT, if here { u.look as f32 } else { 0.0 }, u.prev_yaw + angle_delta(u.prev_yaw, u.yaw) * f, u.vel[0].hypot(u.vel[1])])
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// He comes from far away, finds the player's hero, hurts him, flees when he is weak and comes back after his fall.
    #[test]
    fn the_enemy_hero_hunts_the_player() {
        for race in 0..3 {
            let mut s = Sim::new(Terrain::generate(512.0, 7), [(130.0, 256.0), (400.0, 256.0)]);
            s.defs = [super::super::race(0), super::super::race(race)];
            let mut men = vec![0; 16];
            men[0] = 12;
            let mut foes = men.clone();
            foes[HERO as usize] = 1;
            s.start_counts(&[(256.0, 256.0)], [men, foes], [50, 50], 9000.0);
            assert!(s.enter(HERO, 0));
            let (mut near, mut hurt, mut flew) = (f32::MAX, 0.0, false);
            for _ in 0..60 * 30 {
                let me = s.player.id as usize;
                s.units[me].hp = 220.0;
                s.step();
                let e = s.enemy_hero(1.0).unwrap();
                near = near.min(dist2(&[e[1], 0.0, e[3]], &s.units[me].pos).sqrt());
                flew |= e[6] == 1.0;
                hurt += 220.0 - s.units[me].hp;
            }
            println!("race {race}: came within {near:.1} m, flew {flew}, harm {hurt:.0} in a minute");
            assert!(near < 6.0 && flew && hurt > 60.0);
            let he = s.magic.heroes[1].id as usize;
            s.magic.heroes[1].reborn = true;
            let at = s.units[he].pos;
            s.units[he].hp = 40.0;
            for _ in 0..90 {
                s.step();
            }
            assert!(!s.units[he].alive || dist2(&at, &s.units[he].pos).sqrt() > 12.0, "stays although he is weak");
            if s.units[he].alive {
                s.units[he].hp = 0.1;
                s.magic.heroes[1].dash = 0.0;
                s.hurt(he, 900.0, None, NONE);
            }
            for _ in 0..45 * 30 {
                s.step();
            }
            assert!(s.enemy_hero(1.0).unwrap()[0] == 1.0, "does not return");
        }
    }
}
