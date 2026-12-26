//! Elephants, great bears and giant spiders.
use super::*;

impl Sim {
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
        if goal.is_some_and(|f| (f.pos.0 - u.pos[0]).hypot(f.pos.1 - u.pos[2]) < 9.0) {
            want = [0.0; 2];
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
                    if o.alive && o.team != u.team && gap(&u, &def, o.pos[0], o.pos[2]) < def.range + 1.5 && (o.pos[1] - u.pos[1]).abs() < def.tall && front(o) {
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
        for a in 0..2 {
            u.vel[a] += (want[a] * def.speed * pace - u.vel[a]) * (3.0 * DT);
        }
        let walk = u.vel;
        let shut = &self.shut[u.team as usize];
        slide(&mut u, terrain, walk, false, shut);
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
