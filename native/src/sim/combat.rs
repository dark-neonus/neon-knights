//! Harm: blows, arrows, blasts and frost.
use super::*;

/// Arrows, bolts, fireballs and engines against one on wings; and what one on wings does to those not flying.
const AIR_SHOT: f32 = 2.0;
const AIR_DOWN: f32 = 0.5;
/// Share of shots that get through one crown or bush.
const CROWN_PASS: f32 = 0.25;
/// Share of arrows that low boughs of a forest take with every metre under the trees, up to this height.
const BOUGHS: f32 = 0.04;
const BOUGH_HIGH: f32 = 9.0;

/// Is this arrow the player's?
fn own_shot(a: &Arrow, p: &Player) -> bool {
    a.by == p.id && p.id != NONE && !a.fire
}

impl Sim {
    /// Hurts and throws back every enemy of `team` around a place, less at the rim.
    pub(super) fn burst(&mut self, at: [f32; 3], radius: f32, damage: f32, team: u8, by: u32, fire: Option<[f32; 2]>) {
        let mut near = vec![];
        let units = &self.units;
        self.bodies(at[0], at[2], radius, |j| {
            let (o, def) = (&units[j], &self.shape(j));
            let l = gap(o, def, at[0], at[2]);
            if o.alive && o.team != team && l < radius && at[1] > o.pos[1] - 3.0 && at[1] < o.pos[1] + 1.2 + def.tall {
                near.push((j, damage * (1.15 - 0.6 * l / radius) * if fire.is_some() { siege::FIRE_MEN } else { 1.0 }, 1.0));
            }
        });
        // A mage of the army burns the first few men as ever, the rest of a crowd less. Not the player's fire, nor a hero's.
        if fire.is_some() && by != self.player.id && self.units.get(by as usize).is_some_and(|u| u.kind == FIRE_MAGE) {
            near.sort_by(|a, b| b.1.total_cmp(&a.1));
            for e in near.iter_mut().skip(MAGE_FULL) {
                (e.1, e.2) = (e.1 * MAGE_REST, MAGE_REST);
            }
        }
        for (j, dmg, share) in near {
            if let Some([time, harm]) = fire {
                let harm = harm * share * self.shelter(j, by);
                let u = &mut self.units[j];
                (u.burn, u.burnt_by, u.burn_harm) = (time, by, harm);
            }
            // From the ground, so that it does not count as an arrow.
            self.scatter(self.units[j].squad);
            self.hurt(j, dmg, Some([at[0], self.units[j].pos[1], at[2]]), by);
        }
        // The player's own blows break his own castle too.
        self.blast_walls(if by == self.player.id { u8::MAX } else { team }, &at, radius, damage * if fire.is_some() { siege::FIRE_HARM } else { dial(dials::WALL_HARM) });
        let gates: Vec<usize> = (0..self.terrain.works.gates.len()).filter(|k| self.gates[*k].team != team && self.gates[*k].hp > 0.0 && dist2(&at, &self.terrain.works.gates[*k].pos) < (radius + 2.0).powi(2)).collect();
        for k in gates {
            self.hurt_gate(k, damage * if fire.is_some() { siege::FIRE_GATE } else { 1.0 });
        }
        self.hurt_engines(at, radius, damage * if fire.is_some() { 0.8 } else { 0.5 }, team);
    }

    /// Breath of a mage of ice: hurts and slows whoever is before him, and freezes those close by.
    pub(super) fn chill(&mut self, u: &Unit, by: u32, def: &UnitDef) {
        self.tell(What::Chill, u.pos, u.yaw, u.team as f32);
        let mut near = vec![];
        let units = &self.units;
        self.coarse.each(u.pos[0], u.pos[2], CHILL[1], |j| {
            let o = &units[j];
            let (dx, dz) = (o.pos[0] - u.pos[0], o.pos[2] - u.pos[2]);
            let l = dx.hypot(dz).max(0.01);
            if o.alive && o.team != u.team && l < CHILL[1] && (o.pos[1] - u.pos[1]).abs() < 5.0 && (dx * u.yaw.sin() + dz * u.yaw.cos()) / l > 0.82 {
                near.push((j, l));
            }
        });
        for (j, l) in near {
            let mine = j as u32 == self.player.id;
            let o = &mut self.units[j];
            if l < CHILL[0] && o.kind != BEAST && o.chill < -4.0 {
                o.chill = CHILL[2] * if mine { 0.5 } else { 1.0 };
                o.strike = -1.0;
            }
            o.slow = CHILL[3];
            let squad = self.units[j].squad;
            self.scatter(squad); // from this breath as from fire
            self.hurt(j, def.damage * (1.2 - 0.5 * l / CHILL[1]), Some([u.pos[0], self.units[j].pos[1], u.pos[2]]), by);
        }
    }

    /// The standing pikeman onto whose pike this rider runs, from the front.
    pub(super) fn piked(&self, u: &Unit) -> Option<u32> {
        let v = u.vel[0].hypot(u.vel[1]);
        if v < PIKE[1] {
            return None;
        }
        let mut found = None;
        self.fine.each(u.pos[0], u.pos[2], PIKE[0], |j| {
            let o = &self.units[j];
            if found.is_some() || o.kind != PIKEMAN || !o.alive || o.team == u.team || o.stun > 0.0 || o.chill > 0.0 || o.vel[0].hypot(o.vel[1]) > 2.0 || !level(u, o) {
                return;
            }
            let (dx, dz) = (o.pos[0] - u.pos[0], o.pos[2] - u.pos[2]);
            let l = dx.hypot(dz).max(0.01);
            if l < PIKE[0] && ahead_of(o, &u.pos) > 0.5 && (dx * u.vel[0] + dz * u.vel[1]) / (l * v) > 0.6 {
                found = Some(j as u32);
            }
        });
        found
    }

    /// Alone with an enemy at his side a pikeman can hardly use the pike.
    pub(super) fn cramped(&self, u: &Unit, t: &Unit) -> f32 {
        if u.kind == RIDER && self.terrain.woody(u.pos[0], u.pos[2]) {
            return horse::IN_WOOD;
        }
        if u.kind != PIKEMAN || matches!(t.kind, RIDER | MOUNTED | BEAST) || gap(t, &DEFS[t.kind as usize], u.pos[0], u.pos[2]) > CLOSE[0] {
            return 1.0;
        }
        let mut beside = false;
        self.fine.each(u.pos[0], u.pos[2], 2.0, |j| {
            let o = &self.units[j];
            beside |= o.alive && o.team == u.team && o.seed != u.seed && groups::bears(o.kind) && dist2(&o.pos, &u.pos) < 4.0;
        });
        if beside { 1.0 } else { CLOSE[1] }
    }

    pub fn hurt(&mut self, i: usize, damage: f32, from: Option<[f32; 3]>, by: u32) {
        if !self.units.get(i).is_some_and(|u| u.alive) {
            return;
        }
        let damage = if self.units.get(by as usize).is_some_and(|u| u.team == 1 && u.kind == HERO && self.units[i].team == 0) { damage * self.might } else { damage };
        // Shots are worse for one on wings; from the wings, less reaches those below.
        let damage = damage * if self.shot && self.aloft(i) { AIR_SHOT } else if from.is_some() && (by as usize) < self.units.len() && self.aloft(by as usize) && !self.aloft(i) { AIR_DOWN } else { 1.0 };
        let damage = self.sharpen(i, damage, by, from.is_some()) * self.blessing(i, by) * self.shelter(i, by) * self.rally(i, by) * self.braced(i, by, from);
        let (roll, pick) = (self.rand(), self.rand());
        let shield = self.units.get(i).map_or(1.0, |u| self.skill(u.team).guard);
        let tick = self.tick;
        let mine = i as u32 == self.player.id;
        let damage = damage * self.ward(i, from.is_some()) * self.tough(i, by);
        if damage <= 0.0 {
            return;
        }
        // The player blocks on purpose.
        let guard = mine && self.player.input.block;
        // A shield raised just in time turns a blow: nothing gets through, and the attacker staggers.
        let p = &self.player;
        if guard && p.guard > 0.0 && p.guard <= PARRY && !from_arrow(from, self.units[i].pos) {
            let u = self.units[i];
            if let Some((_, a)) = from.zip(self.units.get_mut(by as usize)).filter(|(f, a)| a.kind != BEAST && dist2(&a.pos, &u.pos) < 25.0 && (f[0] - u.pos[0]) * u.yaw.sin() + (f[2] - u.pos[2]) * u.yaw.cos() > 0.25 * dist2(f, &u.pos).sqrt()) {
                (a.stun, a.poise, a.strike, a.anim, a.anim_t) = (1.0, 0.0, -1.0, ANIM_HIT, 0.0);
                let pos = a.pos;
                (self.player.parried, self.player.open) = (by, tick + 30);
                self.tell(What::Parry, pos, 0.0, 0.0);
                return;
            }
        }
        let damage = if by == self.player.id && i == self.player.parried as usize && tick < self.player.open { damage * 1.5 } else { damage };
        #[cfg(test)]
        let bare = self.bare;
        #[cfg(not(test))]
        let bare = false;
        // A killer who is dead himself may have left his place empty.
        let foe_kind = self.units.get(by as usize).map(|a| a.kind).filter(|k| (*k as usize) < KINDS);
        // Should he die in the air: how he was moving.
        let fall = self.aloft(i).then(|| {
            let hero = self.hero_of(i as u32).or((i as u32 == self.player.id).then_some(0));
            (self.units[i].vel, hero.map_or(self.units[i].fly, |h| self.magic.heroes[h].rise), hero)
        });
        let u = &mut self.units[i];
        let kind_of = u.kind;
        let def = self.defs[u.team as usize][u.kind as usize];
        let mut dmg = damage * (1.0 - def.armour);
        let mut blocked = false;
        let mut side = 0; // 0 front, 2 left, 3 right, 4 back
        let mut away = [0.0f32; 2];
        let mut facing = 0.0;
        if let Some(p) = from {
            let (dx, dz) = (p[0] - u.pos[0], p[2] - u.pos[2]);
            let l = dx.hypot(dz).max(0.01);
            // In the saddle the player's shield goes with his eyes, not with the horse.
            let look = if mine && horse::mounted(u.kind) { self.player.input.yaw } else { u.yaw };
            let ahead = (dx * look.sin() + dz * look.cos()) / l;
            let left = (dx * look.cos() - dz * look.sin()) / l;
            facing = left.atan2(ahead);
            // A raised shield stops what comes from the front; one in ten finds a gap, or bowmen and a wall would stand there for ever.
            let raised = !mine && !bare && u.guard > 0.0 && (groups::bears(u.kind) || u.kind == HERO) && ahead > 0.3 && roll < 0.9;
            blocked = raised || if mine { guard && ahead > 0.25 } else { ahead > 0.0 && roll < def.block * shield };
            if blocked {
                dmg *= if !raised { 0.2 } else if from_arrow(from, u.pos) && damage < KNOCKDOWN_DAMAGE { 0.0 } else if damage < KNOCKDOWN_DAMAGE { 0.1 } else { 0.4 };
            }
            if kind_of == PIKEMAN {
                // All his strength is in front: little helps him from the side. Claws from above meet the pikes.
                let low = foe_kind.is_some_and(|k| k == BEAST || k == FLYER);
                dmg *= if ahead < 0.3 { 1.3 } else if low { 0.75 } else { 1.0 };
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
        let small = def.scale < 2.0 && kind_of != BEAST;
        let light = foe_kind == Some(THROWER); // a thrown stone neither shoves nor staggers
        let down = damage >= KNOCKDOWN_DAMAGE * def.scale * def.scale && small && !matches!(kind_of, RIDER | MOUNTED) && !blocked && !mine;
        let stagger = !blocked && u.poise <= 0.0 && small && !light;
        // Metres the blow carries him: a shield block shifts him, a clean hit drives him back, a heavy one throws him.
        let far = if !small || light { 0.0 } else if down { 2.4 } else if blocked { 0.25 } else if stagger { (0.5 + damage * 0.015).min(1.3) } else { 0.3 } / def.scale;
        u.shove = away.map(|a| a * far * SHOVE_DRAG);
        if let Some((t, k)) = self.tally.as_mut().zip(foe_kind.filter(|k| (*k as usize) < KINDS)) {
            t.harm[1 - u.team as usize][k as usize] += dmg.min(u.hp.max(0.0));
        }
        let real = dmg.min(u.hp.max(0.0));
        if summoned(u) && dmg > 0.0 {
            dmg = dmg.max(u.hp); // a summon dies of anything
        }
        u.hp -= dmg;
        if matches!(u.kind, PEASANT | WOMAN) {
            u.bow = people::ANGRY; // hit, he may strike back if he cannot get away
        }
        if u.hp <= 0.0 && self.reborn(i) {
            self.units[i].hp = 0.5 * def.hp;
        }
        let u = &mut self.units[i];
        u.flash = 1.0;
        let (pos, kind, team, seed, dead, squad) = (u.pos, u.kind, u.team, u.seed, u.hp <= 0.0, u.squad);
        let folk = !mine && civil(&self.units[i]); // he is worth nothing to anybody
        let kind = groups::named(kind);
        let arrow = from_arrow(from, pos);
        if arrow {
            self.alarm(squad);
        }
        // For the blood: how heavy the blow was and where it went, in the fractions.
        let way = away[0].atan2(away[1]).rem_euclid(std::f32::consts::TAU) / std::f32::consts::TAU;
        self.events.push(Event { what: if blocked { What::Block } else if arrow { What::ArrowHit } else if def.armour >= 0.4 { What::Steel } else { What::Flesh }, pos, a: kind as f32 + (dmg / 200.0).min(0.99), b: team as f32 + 0.99 * way });
        if !blocked && !dead && pick < 0.45 {
            self.events.push(Event { what: What::Hurt, pos, a: kind as f32 + 100.0 * team as f32, b: seed as f32 });
        }
        if mine {
            self.player.calm = 0.0;
            self.events.push(Event { what: What::PlayerHurt, pos, a: facing, b: dmg });
        }
        if by == self.player.id && by != NONE && team != 0 {
            let grade = std::mem::replace(&mut self.player.grade, 1);
            let stopped = blocked || def.armour >= 0.4 && grade < 2;
            self.events.push(Event { what: What::PlayerHit, pos, a: (dead && !folk) as u8 as f32, b: if stopped { 3.0 } else { grade as f32 } });
            self.player.kills += (dead && !folk && !matches!(kind, MINION | THROWER)) as u32;
        }
        self.write_down(i, by, real, dead);
        self.ember_blow(i, by, from.is_some() && !blocked);
        if dead {
            if !folk && !matches!(kind, MINION | THROWER) {
                self.feast(by);
            }
            let killer = foe_kind.map_or(-1.0, |k| groups::named(k) as f32);
            self.events.push(Event { what: What::Death, pos, a: kind as f32 + 100.0 * team as f32, b: seed as f32 });
            if !folk {
                self.events.push(Event { what: What::Kill, pos, a: killer, b: kind as f32 + 100.0 * team as f32 });
            }
            if mine {
                self.events.push(Event { what: What::PlayerDied, pos, a: killer, b: 0.0 });
                self.player.id = NONE;
                self.player.deaths += 1;
            } else if let Some(m) = &mut self.game {
                if squad != NONE {
                    let late = if matches!(m.mode, 4 | 5) && self.owners.first().is_some_and(|o| *o != team) { dial(dials::WAIT) as u32 } else { RESPAWN_TICKS };
                    // In order of time, for the sides may wait differently long.
                    let at = m.queue.partition_point(|q| q.0 <= tick + late);
                    m.queue.insert(at, (tick + late, team, kind, squad));
                }
            }
        }
        let u = &mut self.units[i];
        if u.hp <= 0.0 {
            u.alive = false;
            if u.mount != 0 || u.ladder != 0 {
                (u.mount, u.ladder, u.fly) = (0, 0, 0.5);
            }
            // Heavy blows throw the body, others pick a death at random.
            u.anim = ANIM_DEATH + if damage >= KNOCKDOWN_DAMAGE { 2 } else { [0, 1, 3, 1][(pick * 4.0) as usize % 4] };
            u.anim_t = 0.0;
            u.died = tick;
            u.vel = [0.0; 2];
            u.shove = u.shove.map(|v| v * 1.3);
            if let Some((vel, up, hero)) = fall {
                (u.vel, u.fly, u.shove, u.rung) = (vel, up, [0.0; 2], -1.0);
                if let Some(h) = hero {
                    u.look = WITH_WINGS;
                    self.magic.heroes[h].winged = false;
                }
            }
            let u = &mut self.units[i];
            if soldier(u) {
                self.kills[1 - team as usize] += 1;
                if let Some((t, k)) = self.tally.as_mut().zip(foe_kind.filter(|k| (*k as usize) < KINDS)) {
                    t.kills[1 - team as usize][k as usize] += 1;
                }
            }
            self.corpses.push_back(i as u32);
            self.ember_blow(i, by, false);
            if self.reinforce && !matches!(kind, MINION | THROWER) {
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

    pub(super) fn shoot(&mut self, u: &Unit, t: &Unit, def: &UnitDef, by: u32) -> bool {
        let from = self.bow(u, t, def);
        let high = if u.deck != NONE || t.kind == BEAST { self.opening(u, t, def, u.kind) } else { None };
        let (dx, dz) = (t.pos[0] - from[0], t.pos[2] - from[2]);
        // Between a tower and its foot the way is mostly up or down.
        let steep = if u.perch().is_some() || t.perch().is_some() { t.pos[1] - from[1] } else { 0.0 };
        let dist = dx.hypot(dz).hypot(steep).max(1.0);
        let fire = u.kind == FIRE_MAGE;
        let speed = missile(u.kind);
        let time = dist / speed;
        let skill = self.skill(u.team);
        let spread = 0.02 * dist * skill.scatter * self.blur_at(t) * dial(dials::SHOT_SCATTER);
        let (ex, ez) = ((self.rand() - 0.5) * spread, (self.rand() - 0.5) * spread);
        let gone = [0, 2].map(|k| (t.pos[k] - t.prev[k]) / DT); // not his will: he may be stuck
        let aim = [dx + gone[0] * time * skill.lead + ex, high.unwrap_or_else(|| self.aim_height(t)) - from[1], dz + gone[1] * time * skill.lead + ez];
        let flame = self.lights_arrow(u);
        self.arrows.push(Arrow {
            skill: 0,
            flame,
            pos: from,
            prev: from,
            from: from[1],
            vel: [aim[0] / time, aim[1] / time + 0.5 * GRAVITY * if fire { FLOAT } else { 1.0 } * (time + DT), aim[2] / time],
            team: u.team,
            damage: def.damage * self.mage_wait(u.kind),
            life: 6.0,
            by,
            fire,
            look: match u.kind { THROWER => 1 + (self.races[u.team as usize] % 3) as u8, SUMMONER => 4, _ => 0 },
            blast: MAGE_FIRE[0],
            pierce: u.kind == 3,
            through: 0,
            grade: 1,
        });
        flame
    }

    pub(super) fn step_arrows(&mut self, terrain: &Terrain) {
        self.shot = true;
        let mut arrows = std::mem::take(&mut self.arrows);
        let giants = if arrows.is_empty() { Giants { n: 1, cells: vec![] } } else { self.giants_by_place() };
        arrows.retain_mut(|a| {
            a.prev = a.pos;
            a.vel[1] -= GRAVITY * DT * if a.fire { FLOAT } else { 1.0 };
            a.life -= DT;
            // Sub-steps of at most about 0.7 m so fast arrows cannot pass through a body.
            let own = a.by == self.player.id;
            let parts = if own && !a.fire { 5 } else { 3 };
            for _ in 0..parts {
                let old = a.pos;
                for k in 0..3 {
                    a.pos[k] += a.vel[k] * DT / parts as f32;
                }
                // Shots meet the buildings as they look; without their shapes only the outlines.
                let real = !self.solid.is_empty();
                let own = own && real;
                let wall = if real { self.barrier(a, old, a.pos) } else { None };
                if let Some(k) = wall {
                    a.pos = [0, 1, 2].map(|i| old[i] + (a.pos[i] - old[i]) * (k - 0.05).max(0.0));
                }
                // Trunks stop every shot; every crown of leaves lets one in four through. Fire bursts at trunks only.
                let (stem, leaves) = terrain.woods.meets(old, a.pos);
                if !a.fire && (0..leaves).any(|_| self.rand() >= CROWN_PASS) {
                    if a.flame && self.rand() < 0.15 {
                        self.catch_tree(a.pos[0], a.pos[2], 1.5);
                    }
                    return false;
                }
                if !a.fire && terrain.shaded(a.pos[0], a.pos[2]) && a.pos[1] - terrain.height(a.pos[0], a.pos[2]) < BOUGH_HIGH && self.rand() < BOUGHS * (a.pos[0] - old[0]).hypot(a.pos[2] - old[2]) {
                    return false;
                }
                let wall = match stem {
                    Some(k) => {
                        a.pos = [0, 1, 2].map(|i| old[i] + (a.pos[i] - old[i]) * k);
                        Some(k)
                    }
                    None => wall,
                };
                let mut hit = NONE;
                let units = &self.units;
                // A hand's breadth beside him is still a hit of the player's arrow.
                let near = if a.by == self.player.id && !a.fire { 0.70 } else { 0.45 };
                let mut meet = |j: usize| {
                    let (o, def) = (&units[j], &self.shape(j));
                    let y = a.pos[1] - o.pos[1];
                    if o.team != a.team && a.through != j as u32 + 1 && y > 0.45 - near && y < 1.08 * def.tall + near - 0.45 && gap(o, def, a.pos[0], a.pos[2]) < near {
                        hit = j as u32;
                    }
                };
                self.fine.each_body(a.pos[0], a.pos[2], near + 0.85, |b| if b.kind != BEAST { meet(b.id as usize) });
                for &j in giants.near(a.pos[0], a.pos[2]) {
                    if units[j as usize].alive && within(&units[j as usize], a.pos[0], a.pos[2], near + 0.05 + 12.0 * GREAT) {
                        meet(j as usize);
                    }
                }
                if a.fire && (hit != NONE || wall.is_some() || a.pos[1] <= if real { terrain.height(a.pos[0], a.pos[2]) } else { terrain.cover(a.pos[0], a.pos[2]) }) {
                    a.pos[1] = a.pos[1].max(terrain.height(a.pos[0], a.pos[2]));
                    let mage = a.blast < BLAST;
                    self.tell(What::Blast, a.pos, a.blast, a.team as f32);
                    self.means = if a.skill > 0 { deeds::SPELL + a.skill - 1 } else { deeds::FIREBALL };
                    self.burst(a.pos, a.blast, a.damage, a.team, a.by, Some(if mage { [MAGE_FIRE[1], MAGE_FIRE[2]] } else { [BURN, BURN_HARM] }));
                    self.means = deeds::BLOW;
                    self.ignite(a.pos, 3);
                    self.catch_tree(a.pos[0], a.pos[2], a.blast.min(3.0));
                    return false;
                }
                // Battlements stop every second arrow.
                if hit != NONE && !own && a.pos[1] > a.prev[1] - 0.3 && self.units[hit as usize].deck != NONE && self.rand() < 0.5 {
                    self.tell(What::Block, a.pos, groups::named(self.units[hit as usize].kind) as f32, 0.0);
                    return false;
                }
                if hit != NONE {
                    let o = self.units[hit as usize];
                    let head = a.by == self.player.id && a.pos[1] - o.pos[1] > 0.83 * self.defs[o.team as usize][o.kind as usize].tall;
                    if head {
                        self.tell(What::Head, a.pos, 0.0, 0.0);
                    }
                    let armour = self.defs[o.team as usize][o.kind as usize].armour;
                    let through = if a.pierce { (1.0 - armour * 0.5) / (1.0 - armour) } else { 1.0 };
                    // From above it falls harder.
                    let height = 1.0 + ((a.from - o.pos[1] - 3.0) * 0.012).clamp(0.0, 0.35);
                    if a.by == self.player.id {
                        self.player.grade = if head { 4 } else { a.grade };
                    }
                    if a.flame {
                        self.singe(hit as usize, a.by);
                    }
                    self.hurt(hit as usize, a.damage * through * height * if head { HEADSHOT } else { 1.0 }, Some(a.prev), a.by);
                    if own_shot(a, &self.player) && self.gifted(places::PIERCE) {
                        (a.through, a.damage) = (hit + 1, a.damage * 0.8);
                        continue;
                    }
                    return false;
                }
                if wall.is_some() {
                    if a.flame {
                        self.land_flame(a.pos);
                    }
                    return false;
                }
            }
            let ground = if !self.solid.is_empty() { terrain.height(a.pos[0], a.pos[2]) } else { terrain.cover(a.pos[0], a.pos[2]) };
            if a.life > 0.0 && a.pos[1] > ground {
                return true;
            }
            if a.life > 0.0 && !a.fire {
                let at = [a.pos[0], terrain.height(a.pos[0], a.pos[2]), a.pos[2]];
                if self.stuck.len() < 256 {
                    self.stuck.push([at[0], at[1], at[2], a.vel[0], a.vel[1], a.vel[2]]);
                }
                if a.flame {
                    self.land_flame(at);
                }
            }
            false
        });
        self.arrows = arrows;
        self.shot = false;
    }
}
