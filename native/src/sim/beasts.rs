//! Elephants, great bears and giant spiders.
use super::*;

/// Metres they keep from the middle of a gate: none is wide enough for them.
const GATE: f32 = 13.0;

impl Sim {
    /// Where a beast goes that no gate lets through: on the enemy's castle it takes the nearest stretch of wall, or walks in where one has fallen; its own castle it guards from outside.
    fn siege_way(&self, u: &Unit, flag: (f32, f32)) -> Option<[f32; 2]> {
        let c = self.castle_of(flag)?;
        let castle = &self.terrain.works.castles[c];
        let off = |p: (f32, f32)| (p.0 - castle.centre.0).abs().max((p.1 - castle.centre.1).abs());
        let out = off((u.pos[0], u.pos[2]));
        let to = |p: (f32, f32), near: f32| {
            let (dx, dz) = (p.0 - u.pos[0], p.1 - u.pos[2]);
            let l = dx.hypot(dz);
            if l < near { [0.0; 2] } else { [dx / l, dz / l] }
        };
        if self.owners[c] == u.team {
            // Before the gate, each with room around it.
            let k = (u.seed % 5) as f32 - 2.0;
            let far = castle.half + 45.0;
            let p = (castle.centre.0 + castle.turn.0 * far + castle.turn.1 * k * 26.0, castle.centre.1 + castle.turn.1 * far - castle.turn.0 * k * 26.0);
            return (out < castle.half + 160.0).then(|| to(p, 6.0));
        }
        if out > castle.half + 50.0 || out < castle.half - 14.0 {
            return None;
        }
        let gate = |p: &[f32; 3]| self.terrain.works.gates.iter().any(|g| dist2(&g.pos, p) < GATE * GATE);
        let walls = self.terrain.works.pieces.iter().enumerate().filter(|(_, p)| p.castle as usize == c && siege::soft(p.id) && !gate(&p.pos));
        let (_, k, p) = walls.map(|(k, p)| (dist2(&u.pos, &p.pos) * if self.walls[k] <= 0.0 { 0.3 } else { 1.0 }, k, (p.pos[0], p.pos[2]))).min_by(|a, b| a.0.total_cmp(&b.0))?;
        Some(if self.walls[k] <= 0.0 { let v = to(p, 5.0); if v == [0.0; 2] { to(castle.centre, 1.0) } else { v } } else { to(p, DEFS[BEAST as usize].long) })
    }

    /// Two beasts never stand in each other: both step aside, along the shortest way between their backs.
    fn apart(&self, i: usize, u: &Unit) -> [f32; 2] {
        let def = &DEFS[BEAST as usize];
        let mut push = [0.0f32; 2];
        for &j in self.beasts.iter().filter(|j| **j as usize != i) {
            let o = &self.units[j as usize];
            let far = 2.0 * (def.wide + def.long);
            if !o.alive || dist2(&o.pos, &u.pos) > far * far {
                continue;
            }
            for a in [-1.0, 0.0, 1.0] {
                let p = [u.pos[0] + u.yaw.sin() * def.long * a, u.pos[2] + u.yaw.cos() * def.long * a];
                let k = ((p[0] - o.pos[0]) * o.yaw.sin() + (p[1] - o.pos[2]) * o.yaw.cos()).clamp(-def.long, def.long);
                let (dx, dz) = (p[0] - o.pos[0] - o.yaw.sin() * k, p[1] - o.pos[2] - o.yaw.cos() * k);
                // Exactly on one another: the lower number goes one way, the higher the other.
                let l = dx.hypot(dz);
                let (dx, dz, l) = if l < 0.05 { (if i < j as usize { 1.0 } else { -1.0 }, 0.3, 1.0) } else { (dx, dz, l) };
                let deep = (2.0 * def.wide - l).max(0.0) / (2.0 * def.wide);
                push = [push[0] + dx / l * deep, push[1] + dz / l * deep];
            }
        }
        push
    }

    /// A beast walks on along its way, whoever hits it, and now and then sweeps away those before it.
    pub(super) fn step_beast(&mut self, i: usize, terrain: &Terrain) {
        let mut u = self.units[i];
        let def = self.defs[u.team as usize][BEAST as usize];
        u.cooldown -= DT;
        u.stun = 0.0;
        let front = |o: &Unit| {
            let (dx, dz) = (o.pos[0] - u.pos[0], o.pos[2] - u.pos[2]);
            dx * u.yaw.sin() + dz * u.yaw.cos() > 0.15 * dx.hypot(dz)
        };
        let reach = def.range + def.wide;
        let goal = self.game.as_ref().filter(|m| u.squad != NONE && !m.flags.is_empty()).map(|m| &m.flags[m.squads[u.squad as usize].goal]);
        let mut want = terrain.follow(self.path(&u, self.game.as_ref(), goal.map(|_| self.game.as_ref().unwrap().squads[u.squad as usize].goal)), &u.pos);
        // Near a flag it stands still, also behind another that came first.
        let there = |f: (f32, f32)| {
            let far = |o: &Unit| (f.0 - o.pos[0]).hypot(f.1 - o.pos[2]);
            let (d, room) = (far(&u), 2.0 * (def.wide + def.long));
            d < 9.0 || d < 60.0 && self.beasts.iter().map(|j| &self.units[*j as usize]).any(|o| o.alive && o.team == u.team && far(o) < d && dist2(&o.pos, &u.pos) < room * room)
        };
        if goal.is_some_and(|f| there(f.pos)) {
            want = [0.0; 2];
        }
        if let Some(v) = goal.and_then(|f| self.siege_way(&u, f.pos)) {
            want = v;
        }
        // The player steers: it goes where he wants, turning as fast as its mass allows.
        let driven = self.driven() == Some(i);
        let order = driven && std::mem::take(&mut self.player.strike);
        let input = self.player.input;
        let pace = if driven && input.run { TROT } else { 1.0 };
        if driven {
            want = input.walk;
        }
        if u.strike < 0.0 && u.cooldown <= if driven { REINS } else { 0.0 } && (order || !driven) {
            let mut near = driven as u32;
            let units = &self.units;
            self.coarse.each(u.pos[0], u.pos[2], reach + def.long, |j| {
                let o = &units[j];
                near += (o.team != u.team && gap(&u, &def, o.pos[0], o.pos[2]) < def.range + 1.0 && front(o)) as u32;
            });
            if near > 0 || self.gate_near(&u, reach + 4.0).is_some() || self.wall_near(u.team, &u.pos, reach + 5.0).is_some() {
                u.cooldown = def.interval * (0.9 + 0.3 * self.rand());
                u.strike = SWEEP[0];
                u.anim = ANIM_ATTACK + (self.rand() * 4.0) as u8 % 4;
                u.anim_t = 0.0;
                self.tell(What::Sweep, u.pos, u.yaw, u.team as f32);
            }
        }
        let mut thrown = vec![];
        let sweeping = (ANIM_ATTACK..ANIM_HIT).contains(&u.anim) && u.anim_t < SWEEP[1];
        if u.strike >= 0.0 {
            u.strike -= DT;
            if u.strike < 0.0 {
                let units = &self.units;
                self.coarse.each(u.pos[0], u.pos[2], reach + def.long + 1.0, |j| {
                    let o = &units[j];
                    if o.alive && o.team != u.team && gap(&u, &def, o.pos[0], o.pos[2]) < def.range + 1.5 && (o.pos[1] - u.pos[1]).abs() < 0.6 * def.tall && front(o) {
                        thrown.push(j);
                    }
                });
            }
        }
        if sweeping {
            want = [0.0; 2];
        }
        if driven {
            let l = want[0].hypot(want[1]);
            if l > 0.1 {
                u.yaw = turn(u.yaw, want[0].atan2(want[1]), 0.9 * DT);
            }
            let go = (want[0] * u.yaw.sin() + want[1] * u.yaw.cos()).max(0.0);
            want = [u.yaw.sin() * go, u.yaw.cos() * go];
        }
        let push = self.apart(i, &u);
        for a in 0..2 {
            u.vel[a] += (want[a] * def.speed * pace - u.vel[a]) * (3.0 * DT);
        }
        // Whoever is pushed back does not press on against it.
        let (l, on) = (push[0].hypot(push[1]), u.vel[0] * push[0] + u.vel[1] * push[1]);
        let against = if l > 0.05 && on < 0.0 { on / (l * l) * (l * 3.0).min(1.0) } else { 0.0 };
        let walk = [0, 1].map(|a| u.vel[a] - push[a] * against + push[a] * 5.0);
        let shut = &self.shut[u.team as usize];
        let here = u.pos;
        slide(&mut u, terrain, walk, false, shut);
        let nearer = |g: &crate::land::castle::Gate| dist2(&g.pos, &u.pos) < GATE * GATE && dist2(&g.pos, &u.pos) < dist2(&g.pos, &here);
        if terrain.works.gates.iter().any(nearer) {
            u.pos = here;
        }
        settle(&mut u, terrain);
        let moving = u.vel[0].hypot(u.vel[1]) > 0.4;
        if moving && !sweeping && !driven {
            u.yaw = turn(u.yaw, u.vel[0].atan2(u.vel[1]), 0.8 * DT);
        }
        if !sweeping {
            let a = if moving { ANIM_RUN } else { ANIM_IDLE };
            if a != u.anim {
                (u.anim, u.anim_t) = (a, 0.0);
            }
        }
        let gate = if u.strike < 0.0 && u.strike > -DT { self.gate_near(&u, reach + 4.0) } else { None };
        self.units[i] = u;
        if let Some(k) = gate {
            self.hurt_gate(k, def.damage * 6.0);
        } else if u.strike < 0.0 && u.strike > -DT {
            self.ram(u.team, u.pos, reach + 5.0);
        }
        for j in thrown {
            self.hurt(j, def.damage, Some(u.pos), if driven { self.player.id } else { i as u32 });
            let o = &mut self.units[j];
            if o.kind != BEAST {
                let k = 1.0 / DEFS[o.kind as usize].scale;
                let (dx, dz) = (o.pos[0] - u.pos[0], o.pos[2] - u.pos[2]);
                let l = dx.hypot(dz).max(1.0);
                o.shove = [dx / l * THROW * 2.0 * k, dz / l * THROW * 2.0 * k];
                o.fly = 7.0 * k;
                if j as u32 == self.player.id {
                    self.player.fall = 7.0 * k;
                }
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Giants on one spot step apart, and stand still once they have room; men and horses do the same.
    #[test]
    fn bodies_make_room() {
        let mut s = Sim::new(Terrain::generate(512.0, 7), [(130.0, 256.0), (400.0, 256.0)]);
        let flag = [(256.0, 256.0)];
        let mut men = vec![0; 16];
        (men[0], men[6], men[RIDER as usize], men[BEAST as usize]) = (20, 10, 14, 5);
        s.start_counts(&flag, [men, vec![0; 16]], [0, 0], 9000.0);
        let foe = s.spawn(1, 0, 500.0, 500.0, 1.0) as usize; // or the battle is over
        for _ in 0..90 * 30 {
            (s.units[foe].hp, s.units[foe].stun) = (100.0, 1.0);
            s.step();
        }
        let deep = |kind: u8| {
            let all: Vec<&Unit> = s.units.iter().filter(|u| u.alive && u.team == 0 && u.kind == kind).collect();
            let def = &DEFS[kind as usize];
            let mut most = 0.0f32;
            for (k, a) in all.iter().enumerate() {
                for b in &all[k + 1..] {
                    most = most.max(1.0 - gap(b, def, a.pos[0], a.pos[2]) / (def.wide + 0.45));
                }
            }
            most
        };
        let still = s.units.iter().filter(|u| u.alive && u.kind == BEAST).map(|u| u.vel[0].hypot(u.vel[1])).fold(0.0, f32::max);
        println!("deepest overlap: men {:.2}, giants {:.2}, horses {:.2}, beasts {:.2}; beasts still move {still:.2} m/s", deep(0), deep(6), deep(RIDER), deep(BEAST));
        assert!(deep(BEAST) < 0.35 && deep(6) < 0.5);
    }
}
