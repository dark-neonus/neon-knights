//! What the player does: entering, walking, fighting.
use super::*;

/// How much quicker a horse turns under the player than under a soldier.
const PLAYER_NIMBLE: f32 = 1.4;

impl Player {
    /// Share of the weapon's harm that the blow under way does.
    fn blow(&self) -> f32 {
        (0.9 + 1.4 * self.power + self.bonus) * self.mult
    }
}

impl Sim {
    /// Puts the player on the field. Point 0 is the base, 1.. are flags. False if that place or the pool is not available.
    pub fn enter(&mut self, kind: u8, point: usize) -> bool {
        if kind as usize >= KINDS {
            return false;
        }
        if kind == BEAST {
            return self.enter_beast(point);
        }
        let mut p = self.base[0];
        if point == 0 && self.camps.as_ref().is_some_and(|c| c.0 == 0) && self.game.as_ref().is_some_and(|m| m.pool[0] > 0) {
            p = self.safe_home(0).unwrap_or(p);
        }
        // At the very start he is where his army is.
        if point == 0 && self.tick < 30 {
            p = self.muster.unwrap_or(p);
        }
        if let Some(m) = &mut self.game {
            if m.pool[0] <= 0 {
                // No fresh men: he goes on as one of those who still stand.
                let Some(id) = (0..self.units.len()).filter(|i| self.units[*i].alive && self.units[*i].team == 0).min_by_key(|i| (self.units[*i].kind != kind, self.units[*i].post != NONE)) else { return false };
                let u = &mut self.units[id];
                let share = u.hp / self.defs[0][u.kind as usize].hp;
                (u.kind, u.squad, u.post, u.hunt, u.target, u.strike) = (kind, NONE, NONE, NONE, NONE, -1.0);
                u.hp = self.defs[0][kind as usize].hp * share.max(0.5);
                let yaw = u.yaw;
                self.fresh();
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
        let door = if self.tick < 30 { None } else { self.game.as_ref().and_then(|m| self.threshold_of(m, 0, p)) };
        let id = match door {
            Some(d) => self.step_out(0, kind, p, Some(d)),
            None => self.spawn(0, kind, p.0, p.1, 6.0),
        };
        let mid = self.terrain.size / 2.0;
        let yaw = door.map_or((mid - p.0).atan2(mid - p.1), |d| d.1);
        (self.units[id as usize].yaw, self.units[id as usize].prev_yaw) = (yaw, yaw);
        self.fresh();
        self.player = Player { id, input: Input { yaw, ..Default::default() }, air: 0.0, fall: 0.0, power: 0.0, combo: 0, kills: self.player.kills, deaths: self.player.deaths, ..Default::default() };
        true
    }

    /// What the player can do with what he holds.
    pub fn player_def(&self, u: &Unit) -> UnitDef {
        let def = self.defs[u.team as usize][u.kind as usize];
        let def = match u.kind {
            HERO => self.skilled(0, hero_arms(def, self.player.item), self.player.item),
            PEASANT | WOMAN => folk_arms(def, self.player.item),
            _ => def,
        };
        self.gifts(def)
    }

    /// The hero takes another weapon. Each one keeps its own waiting time.
    pub fn take(&mut self, item: u8) {
        let p = &mut self.player;
        let Some(u) = self.units.get_mut(p.id as usize) else { return };
        let has = match u.kind { HERO => 4, PEASANT | WOMAN => 2, _ => 0 };
        if item < has && item != p.item && u.strike < 0.0 {
            p.wait[p.item as usize] = u.cooldown.max(0.0);
            p.item = item;
            u.cooldown = p.wait[item as usize].max(0.25);
        }
    }

    /// Does Swiftness carry him? On wings too, but not in the saddle or on a beast.
    pub fn hasty(&self, u: &Unit) -> bool {
        let h = &self.magic.heroes[0];
        h.haste > 0.0 && h.id == self.player.id && !self.player.horse && u.mount == 0
    }

    pub(super) fn step_player(&mut self, i: usize) {
        let mut u = self.units[i];
        let def = self.player_def(&u);
        let item = if matches!(u.kind, HERO | PEASANT | WOMAN) { self.player.item } else { 0 };
        let most = if self.magic.heroes[0].cheat { 0.25 } else { f32::MAX };
        for w in &mut self.player.wait {
            *w = w.min(most) - DT;
        }
        let input = self.player.input;
        self.player.input.attack = 0.0;
        self.player.input.jump = false;
        self.player.input.horse = false;
        self.player.input.ladder = false;
        self.player.input.reins = false;
        self.player.reins = u.beast().is_some() && self.player.reins != input.reins;
        if input.reins && !self.player.reins {
            self.player.command = 0; // he lets go of it
        }
        if self.player.reins {
            self.player.command = u.mount;
            self.set_pace(input);
            self.player.strike |= input.attack > 0.0;
        }
        if self.player.engine != 0 {
            self.player.strike |= input.attack > 0.0;
            self.player.power = if input.attack > 0.0 { input.attack.min(1.0) } else { self.player.power };
        }
        if input.ladder {
            self.place_ladder(u.team, &u.pos.clone(), 9.0);
        }
        if u.mount != 0 {
            self.tower_key(&mut u, input.jump, input.jump || input.crouch);
        }
        let used = input.horse && !self.player.horse && u.kind != RIDER && self.handle(&mut u);
        // With the reins in his hands he neither shoots nor walks about.
        let input = Input { horse: input.horse && !used, attack: if self.player.reins || self.player.engine != 0 { 0.0 } else { input.attack }, ..input };
        u.cooldown -= DT;
        u.stun -= DT;
        u.poise -= DT;
        let head = u.yaw;
        u.yaw = input.yaw;
        let stunned = u.stun > 0.0;
        let p = &mut self.player;
        if input.block {
            // Raised again too soon it does not parry.
            p.guard = if p.guard == 0.0 && p.rest > 0.0 { 1.0 } else { p.guard + DT };
            p.rest = PARRY_REST;
        } else {
            (p.guard, p.rest) = (0.0, p.rest - DT);
        }
        let busy = input.walk != [0.0; 2] || input.jump || input.attack > 0.0 || input.block || self.player.air > 0.0 || stunned || u.strike >= 0.0;
        self.player.calm = if busy { 0.0 } else { self.player.calm + DT };
        if self.player.calm > REST {
            u.hp = (u.hp + def.hp * HEALING * DT).min(def.hp);
        }
        self.player.horse = u.kind == RIDER || self.player.horse != input.horse; // a horseman never leaves his own
        let riding = self.player.horse;
        let speared = if riding && u.stun <= 0.0 { self.piked(&u) } else { None };
        if speared.is_some() {
            (u.vel, u.stun, u.gait) = ([0.0; 2], PIKE[2], 0.0);
        }
        let ahead = input.walk[0] * u.yaw.sin() + input.walk[1] * u.yaw.cos();
        let run = input.run && !input.block && !input.crouch && ahead > 0.3;
        let pace = if riding { HORSE_SPEED * if input.run && ahead > 0.3 { 1.6 } else { 1.0 } } else { def.speed * if run && u.kind != PIKEMAN { 1.55 } else if input.crouch { 0.45 } else if input.block { 0.6 } else { 1.0 } } * if u.chill > 0.0 { 0.0 } else if stunned { 0.3 } else { 1.0 } * if u.slow > 0.0 { 0.5 } else { 1.0 } * self.mire(&u, riding) * if self.hasty(&u) { 2.0 } else { 1.0 };

        // Blow or shot. A click a little before he is ready is kept; earlier ones are lost and break the rhythm.
        let mut breath = false;
        let since = -u.cooldown;
        let mut attack = input.attack;
        let p = &mut self.player;
        if attack > 0.0 && u.cooldown > 0.0 {
            if u.cooldown <= BUFFER {
                p.queued = attack;
            } else if !self.magic.heroes[0].winged {
                p.rash = true;
            }
        } else if u.cooldown <= 0.0 {
            attack = attack.max(p.queued);
        }
        // A summoner's blow is a call, where he looks, while one is ready.
        if u.kind == SUMMONER && attack > 0.0 && u.cooldown <= 0.0 && u.spell <= 0.0 && !stunned {
            let far = if input.pitch < -0.05 { def.tall / (-input.pitch).tan() } else { 14.0 }.clamp(3.0, 24.0);
            if self.call_summons(i, (u.pos[0] + u.yaw.sin() * far, u.pos[2] + u.yaw.cos() * far)) {
                (u.spell, u.cooldown, u.anim, u.anim_t, attack) = (CALL_WAIT, 0.8, ANIM_ATTACK + 1, 0.0, 0.0);
                self.units[i].spell = CALL_WAIT;
            }
        }
        let p = &mut self.player;
        if attack > 0.0 && u.cooldown <= 0.0 && !stunned {
            // Above 1: a held blow let go at its best.
            let (rash, timely) = (p.rash, !p.rash && since <= RHYTHM);
            (p.queued, p.rash, p.blows) = (0.0, false, p.blows + 1);
            p.power = attack.min(1.0);
            p.chain = if def.ranged || rash { 0 } else if timely && p.chain > 0 && p.chain < 3 { p.chain + 1 } else { 1 };
            p.bonus = if def.ranged || !timely { 0.0 } else { CHAIN[(p.chain == 3) as usize] };
            p.mult = if attack > 1.0 { PERFECT } else if rash && !def.ranged { RASH } else { 1.0 };
            self.player.combo = (self.player.combo + 1) % 4;
            u.anim = ANIM_ATTACK + self.player.combo;
            u.anim_t = 0.2;
            u.cooldown = if u.kind == HERO || u.kind >= FIRE_MAGE { def.interval * if u.kind == HERO { 1.0 } else { 0.6 } } else if def.ranged { RELOAD[(def.interval > 3.0) as usize] } else { def.interval * 0.6 };
            u.cooldown = u.cooldown.min(most);
            if u.kind == ICE_MAGE {
                breath = true;
            } else if def.ranged {
                let (fire, bolt) = (item == 3 || u.kind == FIRE_MAGE, u.kind == 3);
                let (p, v) = (self.player.power, if fire { 34.0 + 18.0 * self.player.power } else if bolt { 84.0 } else { 38.0 + 46.0 * self.player.power });
                let (sy, cy, sp, cp) = (u.yaw.sin(), u.yaw.cos(), input.pitch.sin(), input.pitch.cos());
                let from = [u.pos[0] + sy * 0.5, u.pos[1] + 0.86 * def.tall + if riding { SADDLE } else { 0.0 }, u.pos[2] + cy * 0.5];
                let (mult, grade) = (self.player.mult, if self.player.mult > 1.0 { 2 } else if p < 0.4 { 0 } else { 1 });
                self.arrows.push(Arrow { skill: 0, flame: false, pos: from, prev: from, vel: [sy * cp * v, sp * v, cy * cp * v], team: u.team, grade, look: if u.kind == SUMMONER { 4 } else { 0 }, damage: mult * def.damage * if fire { 0.6 + 0.6 * p } else { PLAYER_ARROW * if bolt { 1.0 } else { 0.5 + 1.3 * p } }, life: 6.0, by: i as u32, fire, from: from[1], blast: if u.kind == FIRE_MAGE { MAGE_FIRE[0] } else { BLAST * self.ember() }, pierce: bolt, through: 0 });
                self.tell(if fire { What::Cast } else { What::Shoot }, u.pos, u.kind as f32, u.team as f32);
            } else {
                u.strike = 0.16;
                self.tell(What::Swing, u.pos, u.kind as f32, 0.0);
            }
        }
        let mut struck = false;
        let mut blows = vec![];
        let mut wave = false;
        if u.strike >= 0.0 {
            u.strike -= DT;
            if u.strike < 0.0 && (item == 2 && u.kind == HERO || u.kind == 6) {
                wave = true;
                u.strike = -1.0;
            } else if u.strike < 0.0 {
                struck = true;
                let (eye, pitch) = (u.pos[1] + 0.86 * def.tall + if riding { SADDLE } else { 0.0 }, input.pitch.clamp(-1.3, 1.3).tan());
                let (reach, units) = (def.range + if riding { 1.2 } else { 0.7 } + def.wide - 0.45, &self.units);
                self.bodies(u.pos[0], u.pos[2], reach + 0.5, |j| {
                    let o = &units[j];
                    let (dx, dz) = (o.pos[0] - u.pos[0], o.pos[2] - u.pos[2]);
                    let far = dx.hypot(dz).max(0.01);
                    let facing = if far < 0.3 { 1.0 } else { (dx * u.yaw.sin() + dz * u.yaw.cos()) / far }; // in one spot with him
                    let (it, l) = (self.shape(j), gap(o, &self.shape(j), u.pos[0], u.pos[2]));
                    if o.alive && o.team != u.team && level(&u, o) && l < reach && (facing > 0.72 || l < 0.9 && facing > 0.2) {
                        // How far the view passes by his body, sideways and up or down, over the distance.
                        let side = ((dx * u.yaw.cos() - dz * u.yaw.sin()).abs() - it.wide * 0.5).max(0.0);
                        let high = if matches!(o.kind, RIDER | MOUNTED) { SADDLE } else { 0.0 } + it.tall;
                        let y = eye + pitch * (dx * u.yaw.sin() + dz * u.yaw.cos()).max(0.0);
                        let off = (y - y.clamp(o.pos[1] + 0.2, o.pos[1] + high)).abs();
                        blows.push(((side + off) / far.max(1.0) + 0.08 * l + if facing > 0.0 { 0.0 } else { 1.0 }, j));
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
            // Else the foot of a watchtower, where he looks.
            if gate.is_none() && u.mount == 0 && let Some(k) = self.tower_near(&u, crate::land::world::TOWER * 1.4 + def.range) {
                let at = self.terrain.wild.towers[k].at;
                let (dx, dz) = (at.0 - u.pos[0], at.1 - u.pos[2]);
                if (dx * u.yaw.sin() + dz * u.yaw.cos()) > 0.7 * dx.hypot(dz) {
                    gate = Some(perch::AT_TOWER + k);
                }
            }
        }
        let mut landing = 0.0;
        let mut ridden = vec![];
        // On a ladder and on the back of a beast he does not walk on the ground.
        let held = if u.ladder != 0 {
            let yaw = u.yaw;
            self.step_rung(&mut u, if ahead > 0.3 { 1.0 } else if ahead < -0.3 { -1.0 } else { 0.0 });
            u.yaw = yaw;
            true
        } else if self.player.engine != 0 && self.at_engine(&mut u) || self.soar(0, &mut u, &input, def.speed) {
            true
        } else {
            u.mount != 0 && self.carry(&mut u, input.walk.map(|w| if self.player.reins { 0.0 } else { w * pace }))
        };
        if held {
            (self.player.air, self.player.fall) = (0.0, 0.0);
        } else {
        let push = self.crowd(i, &u, def.wide.min(1.0));
        let grip = if self.player.air > 0.0 { 2.0 } else if riding { 4.0 } else { 12.0 };
        // A horse of flesh is steered, not turned: the ghost horse of a hero goes as he does.
        let horse = horse::mounted(u.kind);
        if horse {
            u.yaw = head;
            self.rein(&mut u, input, pace);
            horse::jostle(&mut u, push);
            self.meet(i, &mut u, &mut ridden);
        } else {
            for a in 0..2 {
                u.vel[a] += (input.walk[a] * pace + push[a] * 3.0 - u.vel[a]) * (grip * DT);
            }
        }
        if input.jump && self.player.air <= 0.0 && !stunned {
            self.player.fall = 4.4;
        }
        let terrain = self.terrain.clone();
        let walk = if horse { [u.vel[0] + push[0] * 3.0, u.vel[1] + push[1] * 3.0] } else { u.vel };
        let from = u.pos;
        let grounded = self.player.air <= 0.0 && self.player.fall <= 0.0;
        let shut = &self.shut[u.team as usize];
        let solid = self.solid.clone();
        // Without the shapes of the buildings, as in tests, only the coarse cells are known.
        let real = !solid.is_empty() || terrain.works.castles.is_empty();
        let tall = if input.crouch { 1.2 } else { (def.tall - 0.05).clamp(crate::land::solid::TALL, 2.2) }; // large men stoop under doors
        let mut stands = grounded;
        if real {
            let slow = if wades(&terrain, &u.pos) { WADE } else { 1.0 };
            let v = [(walk[0] + u.shove[0]) * DT * slow, (walk[1] + u.shove[1]) * DT * slow];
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
        if self.player.air <= 0.0 && !riding {
            self.alight(&mut u);
        }
        if horse {
            horse::bumped(&mut u, from, walk, if wades(&terrain, &from) { WADE } else { 1.0 });
        }
        }
        if u.anim >= ANIM_HIT && !stunned || u.anim < ANIM_HIT && (u.anim < ANIM_ATTACK || u.anim_t > ATTACK_TIME) {
            u.anim = if u.vel[0].hypot(u.vel[1]) > 0.6 { ANIM_RUN } else { ANIM_IDLE };
        }
        if horse::mounted(u.kind) && u.anim == ANIM_RUN {
            u.anim_t -= DT * (1.0 - (u.vel[0].hypot(u.vel[1]) / def.speed).clamp(0.3, 1.15));
        }
        self.units[i] = u;
        for (_, act) in ridden {
            if let men::Act::Trample(to, dir) = act {
                self.trample(i as u32, to, dir);
            }
        }
        if landing > 0.0 {
            self.means = deeds::FALL;
            self.hurt(i, landing, None, NONE);
            self.means = deeds::BLOW;
        }
        if let Some(by) = speared {
            let p = self.units[by as usize];
            self.hurt(i, self.defs[p.team as usize][PIKEMAN as usize].damage * PIKE[3], Some(p.pos), by);
        }
        if u.strike < 0.0 && struck && !def.ranged && blows.is_empty() {
            if let Some(k) = self.engine_foe(&u, def.range) {
                self.hurt_engine(k, def.damage * self.player.blow() * GATE_HARM * 2.0);
            }
        }
        if let Some(k) = gate.filter(|k| *k >= perch::AT_TOWER) {
            self.hurt_tower(k - perch::AT_TOWER, def.damage * self.player.blow() * perch::CHIP);
        } else if let Some(k) = gate {
            self.hurt_gate(k, def.damage * self.player.blow() * GATE_HARM * 2.0);
        }
        let (p, mult) = (self.player.power, self.player.mult);
        let grade = if mult > 1.0 || self.player.chain == 3 { 2 } else if mult < 1.0 || p < 0.4 && self.player.chain < 2 { 0 } else { 1 };
        if wave {
            let (at, radius) = ([u.pos[0] + u.yaw.sin() * 1.2 * def.scale, u.pos[1], u.pos[2] + u.yaw.cos() * 1.2 * def.scale], if u.kind == HERO { WAVE * (0.45 + 0.55 * p) } else { QUAKE + 1.0 });
            self.tell(What::Wave, at, radius, p);
            self.player.grade = grade;
            self.means = deeds::WAVE;
            self.burst(at, radius, def.damage * (0.9 + 0.8 * p) * mult, u.team, i as u32, None);
            self.means = deeds::BLOW;
        }
        if breath {
            self.chill(&u, i as u32, &def);
        }
        // A full-power blow cuts through up to three men, the third of a chain through two, a quick one hits one.
        let charge = if u.kind == RIDER && u.vel[0].hypot(u.vel[1]) > 9.75 { 2.0 } else { 1.0 };
        let third = self.player.chain == 3;
        for (n, (_, j)) in blows.into_iter().take(if p > 0.7 || u.kind == 5 { 3 } else if third { 2 } else { 1 }).enumerate() {
            let k = charge * against(u.kind, self.units[j].kind) * self.cramped(&u, &self.units[j]);
            self.player.grade = grade;
            self.hurt(j, def.damage * k * self.player.blow() * [1.0, 0.7, 0.5][n], Some(u.pos), i as u32);
            if third {
                self.units[j].shove = self.units[j].shove.map(|v| v * 1.6);
            }
        }
    }

    /// The keys as reins. Forward follows the eyes; to the sides it is pulled round from where it heads; back stops it, then backs.
    fn rein(&self, u: &mut Unit, input: Input, pace: f32) {
        let (sy, cy) = input.yaw.sin_cos();
        let (ahead, side) = (input.walk[0] * sy + input.walk[1] * cy, input.walk[1] * sy - input.walk[0] * cy);
        let (s, c) = u.yaw.sin_cos();
        let v = u.vel[0] * s + u.vel[1] * c;
        if ahead < -0.3 {
            // Rein in; at a stand it steps back.
            let v = if v > 0.2 { (v - 11.0 * DT).max(0.0) } else { (v - 3.0 * DT).max(-2.0) };
            (u.vel, u.gait) = ([s * v, c * v], 0.0);
            return;
        }
        let pull = side.abs() > 0.3;
        let to = if pull { u.yaw - 1.2 * side.signum() } else { input.yaw };
        let urge = if ahead > 0.3 { if pull { 0.8 } else { 1.0 } } else if pull { 0.45 } else { 0.0 };
        horse::gallop(u, [to.sin() * urge, to.cos() * urge], pace, PLAYER_NIMBLE);
    }

    /// The player ends his life, whatever protects him.
    pub fn give_up(&mut self) {
        let cheat = std::mem::take(&mut self.magic.heroes[0].cheat);
        (self.magic.heroes[0].dash, self.magic.heroes[0].reborn) = (0.0, true);
        self.hurt(self.player.id as usize, 1.0e9, None, NONE);
        self.magic.heroes[0].cheat = cheat;
    }
}
