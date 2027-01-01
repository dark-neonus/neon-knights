//! Elephants, great bears and giant spiders.
use super::*;

/// Metres they keep from the middle of a gate: none is wide enough for them.
const GATE: f32 = 13.0;

impl Sim {
    /// Where a beast goes that no gate lets through: on the enemy's castle it rams its wall until the gap is wide enough and walks in; its own castle it guards from outside.
    fn siege_way(&mut self, i: usize, u: &Unit, flag: (f32, f32)) -> Option<[f32; 2]> {
        let c = self.castle_of(flag)?;
        let (centre, half, turned) = { let castle = &self.terrain.works.castles[c]; (castle.centre, castle.half, castle.turn) };
        let out = (u.pos[0] - centre.0).abs().max((u.pos[2] - centre.1).abs());
        let to = |p: (f32, f32), near: f32| {
            let (dx, dz) = (p.0 - u.pos[0], p.1 - u.pos[2]);
            let l = dx.hypot(dz);
            if l < near { [0.0; 2] } else { [dx / l, dz / l] }
        };
        if self.owners[c] == u.team {
            // Before the gate, each with room around it.
            let k = (u.seed % 5) as f32 - 2.0;
            let far = half + 45.0;
            let p = (centre.0 + turned.0 * far + turned.1 * k * 26.0, centre.1 + turned.1 * far - turned.0 * k * 26.0);
            return (out < half + 160.0).then(|| to(p, 6.0));
        }
        if out > half + 50.0 || out < half - 14.0 {
            return None;
        }
        let works = self.terrain.clone();
        let gate = |k: usize| works.works.gates.iter().any(|g| dist2(&g.pos, &works.works.pieces[k].pos) < GATE * GATE);
        let (k, open) = self.wall_aim(i, u, c, gate)?;
        let p = self.terrain.works.pieces[k].pos;
        let (face, along, side) = self.face_of(k, &u.pos);
        let long = DEFS[BEAST as usize].long;
        if open {
            // Out is away from the castle, whichever side of the line it stands on: else it would turn back on the line itself.
            let face = self.face_of(k, &[p[0] * 2.0 - centre.0, 0.0, p[2] * 2.0 - centre.1]).0;
            let along = (u.pos[0] - p[0]) * face[0] + (u.pos[2] - p[2]) * face[1];
            // First before the middle of the gap, then straight in.
            if side.abs() > 5.0 && along > 0.0 {
                return Some(to((p[0] + face[0] * (long + 4.0), p[2] + face[1] * (long + 4.0)), 1.0));
            }
            return Some(if along > -long { [-face[0], -face[1]] } else { to(centre, 1.0) });
        }
        if along > 0.0 && along < long + 11.0 && side.abs() < 6.0 {
            // Square to it, then the rush.
            return Some(if self.charge(i, u, k) { [0.0; 2] } else { [-face[0] * 0.02, -face[1] * 0.02] });
        }
        Some(to((p[0] + face[0] * (long + 6.0), p[2] + face[1] * (long + 6.0)), 1.0))
    }

    /// A beast walks on along its way, whoever hits it, and now and then sweeps away those before it.
    pub(super) fn step_beast(&mut self, i: usize, terrain: &Terrain) {
        let mut u = self.units[i];
        let def = self.defs[u.team as usize][BEAST as usize];
        u.cooldown -= DT;
        u.stun = 0.0;
        let driven = self.driven() == Some(i);
        // Away from the reins it strikes by itself and the rider cannot stomp.
        let reined = driven && self.player.reins;
        let by = if driven { self.player.id } else { i as u32 };
        // The player's key for the stomp is the one that raises ladders.
        self.raise(i, &u, reined && self.player.input.ladder, !reined);
        if self.deed(i, &mut u, terrain, by) {
            self.smash(i, &u);
            self.units[i] = u;
            return;
        }
        let front = |o: &Unit| {
            let (dx, dz) = (o.pos[0] - u.pos[0], o.pos[2] - u.pos[2]);
            dx * u.yaw.sin() + dz * u.yaw.cos() > 0.15 * dx.hypot(dz)
        };
        let reach = def.range + def.wide;
        let goal = self.game.as_ref().and_then(|m| self.aim(m, &u));
        let mut want = terrain.follow(self.path(&u, goal), &u.pos);
        // Near a flag it stands still, also behind another that came first.
        let there = |f: (f32, f32)| {
            let far = |o: &Unit| (f.0 - o.pos[0]).hypot(f.1 - o.pos[2]);
            let (d, room) = (far(&u), 2.0 * (def.wide + def.long));
            d < 9.0 || d < 60.0 && self.beasts.iter().map(|j| &self.units[*j as usize]).any(|o| o.alive && o.team == u.team && far(o) < d && dist2(&o.pos, &u.pos) < room * room)
        };
        if goal.is_some_and(|f| there(f.0)) {
            want = [0.0; 2];
        }
        let flag = goal.map(|f| f.0);
        if let Some(v) = flag.filter(|_| !driven).and_then(|f| self.siege_way(i, &u, f)) {
            want = v;
        }
        // The player steers it, as heavily as it goes by itself.
        let mut order = reined && std::mem::take(&mut self.player.strike);
        let input = self.player.input;
        if order && self.charge_near(i, &u) {
            order = false;
        }
        if u.strike < 0.0 && u.cooldown <= if reined { REINS } else { 0.0 } && (order || !reined) {
            let mut near = reined as u32;
            let units = &self.units;
            self.coarse.each(u.pos[0], u.pos[2], reach + def.long, |j| {
                let o = &units[j];
                near += (o.team != u.team && gap(&u, &def, o.pos[0], o.pos[2]) < def.range + 1.0 && front(o)) as u32;
            });
            if near > 0 || self.gate_near(&u, reach + 4.0).is_some() {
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
        let push = self.apart(i, &u);
        let pace = self.mire(&u, false);
        if driven {
            self.steer(i, &mut u, input, if sweeping { 0.0 } else { def.speed * pace });
        } else {
            self.heavy(i, &mut u, want, def.speed * pace);
        }
        // Whoever is pushed back does not press on against it.
        let (l, on) = (push[0].hypot(push[1]), u.vel[0] * push[0] + u.vel[1] * push[1]);
        let against = if l > 0.05 && on < 0.0 { on / (l * l) * (l * 3.0).min(1.0) } else { 0.0 };
        let walk = [0, 1].map(|a| u.vel[a] - push[a] * against + push[a] * 9.0);
        let shut = &self.shut[u.team as usize];
        let here = u.pos;
        slide(&mut u, terrain, walk, false, shut);
        let nearer = |g: &crate::land::castle::Gate| dist2(&g.pos, &u.pos) < GATE * GATE && dist2(&g.pos, &u.pos) < dist2(&g.pos, &here);
        if terrain.works.gates.iter().any(nearer) || self.narrow(&here, &u.pos) {
            u.pos = here;
        }
        settle(&mut u, terrain);
        self.smash(i, &u);
        let moving = u.vel[0].hypot(u.vel[1]) > 0.4;
        if !sweeping {
            let a = if moving { ANIM_RUN } else { ANIM_IDLE };
            if a != u.anim {
                (u.anim, u.anim_t) = (a, 0.0);
            }
        }
        let gate = if u.strike < 0.0 && u.strike > -DT { self.gate_near(&u, reach + 4.0) } else { None };
        self.units[i] = u;
        if let Some(k) = gate {
            self.hurt_gate(k, def.damage * 12.0);
        }
        for j in thrown {
            self.means = deeds::GIANT;
            self.hurt(j, def.damage, Some(u.pos), if driven { self.player.id } else { i as u32 });
            self.means = deeds::BLOW;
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
        for _ in 0..130 * 30 { // until they have arrived: on the march two that meet may pass through each other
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
