//! For the records of battles: every death, and what the player did with which weapon and spell. Changes nothing in the battle.
use super::*;

/// What did the harm. `BLOW` is whatever the kind of soldier strikes with.
pub const BLOW: u8 = 0;
pub const SHOT: u8 = 1;
pub const FIREBALL: u8 = 2;
pub const WAVE: u8 = 3; // the hammer's
pub const BURNING: u8 = 4; // afterwards
pub const HOOVES: u8 = 5;
pub const GIANT: u8 = 6; // the feet and trunk of a great beast
pub const ENGINE: u8 = 7;
pub const CALLED: u8 = 8; // the men whom the player has called
/// From here on the number of a skill, as in skills.gd.
pub const SPELL: u8 = 64;

#[derive(Default)]
pub struct Deeds {
    /// Every soldier who fell since the last look, 8 bytes each, see `take_fallen` in lib.rs.
    pub fallen: Vec<u8>,
    /// The player's: his kind of unit, by what, hits, harm, kills.
    pub mine: Vec<(u8, u8, u32, f32, u32)>,
}

impl Deeds {
    fn of(&mut self, kind: u8, means: u8) -> &mut (u8, u8, u32, f32, u32) {
        let k = self.mine.iter().position(|e| (e.0, e.1) == (kind, means)).unwrap_or_else(|| {
            self.mine.push((kind, means, 0, 0.0, 0));
            self.mine.len() - 1
        });
        &mut self.mine[k]
    }
}

impl Sim {
    /// Begins to count.
    pub fn watch(&mut self) {
        (self.tally, self.deeds) = (Some(Default::default()), Some(Default::default()));
    }

    /// Fire on a man eats at him a little every tick: that is the player's harm too.
    pub(super) fn write_burns(&mut self) {
        let (Some(d), me) = (self.deeds.as_mut(), self.player.id) else { return };
        if me == NONE {
            return;
        }
        let harm: f32 = self.units.iter().filter(|u| u.alive && u.burn > 0.0 && u.burnt_by == me && u.team != 0 && !civil(u)).map(|u| if u.burn_harm > 0.0 { u.burn_harm } else { BURN_HARM } * DT).sum();
        if harm > 0.0 {
            d.of(self.units[me as usize].kind, BURNING).3 += harm;
        }
    }

    /// `by` has done `harm` to soldier `i`.
    pub(super) fn write_down(&mut self, i: usize, by: u32, harm: f32, dead: bool) {
        let Some(mut d) = self.deeds.take() else { return };
        let (u, me) = (self.units[i], self.player.id);
        let killer = self.units.get(by as usize).filter(|k| (k.kind as usize) < KINDS);
        let means = if self.means == BLOW && self.shot { SHOT } else { self.means };
        let called = by != NONE && by != me && me != NONE && self.magic.calls(by, me);
        if u.team != 0 && !civil(&u) && (called || by == me && me != NONE) {
            let key = (self.units[me as usize].kind, if called { CALLED } else { means });
            let e = d.of(key.0, key.1);
            (e.2, e.3, e.4) = (e.2 + 1, e.3 + harm, e.4 + (dead && !summoned(&u)) as u32);
        }
        if dead && soldier(&u) {
            let place = |v: f32| ((v * 20.0).clamp(0.0, 65535.0) as u16).to_le_bytes();
            let (x, z) = (place(u.pos[0]), place(u.pos[2]));
            let who = killer.map_or(255, |k| k.kind + 128 * k.team.min(1));
            d.fallen.extend([who, u.kind + 128 * u.team, x[0], x[1], z[0], z[1], means, (by == me && me != NONE) as u8 + 2 * (i as u32 == me) as u8 + 4 * called as u8]);
        }
        self.deeds = Some(d);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn every_death_and_the_means_of_the_player_are_written_down() {
        let mut s = Sim::new(Terrain::generate(2048.0, 7), [(1100.0, 1024.0), (1220.0, 1024.0)]);
        s.watch();
        let me = s.spawn(0, HERO, 1100.0, 1024.0, 0.1);
        s.player.id = me;
        let other = s.spawn(0, 0, 1120.0, 1024.0, 0.1);
        let foes: Vec<usize> = (0..4).map(|k| s.spawn(1, 0, 1140.0 + 5.0 * k as f32, 1024.0, 0.1) as usize).collect();
        s.hurt(foes[0], 1e5, None, me);
        s.means = SPELL + 24;
        s.hurt(foes[1], 1e5, None, me);
        s.means = BLOW;
        s.hurt(foes[2], 1e5, None, other);
        // The killer's place is empty by now.
        s.units[other as usize].alive = false;
        s.units[other as usize].kind = u8::MAX;
        s.events.clear();
        s.hurt(foes[3], 1e5, None, other);
        assert!(s.events.iter().any(|e| matches!(e.what, What::Kill) && e.a == -1.0), "an unknown killer is nobody");
        let d = s.deeds.as_ref().unwrap();
        assert_eq!((d.fallen.len() / 8, s.kills[0]), (4, 4));
        assert_eq!(d.fallen.chunks(8).map(|c| (c[0], c[1], c[6], c[7])).collect::<Vec<_>>(), [(HERO, 128, BLOW, 1), (HERO, 128, SPELL + 24, 1), (0, 128, BLOW, 0), (255, 128, BLOW, 0)]);
        let full = s.defs[1][0].hp;
        assert_eq!(d.mine, [(HERO, BLOW, 1, full, 1), (HERO, SPELL + 24, 1, full, 1)]);
    }
}
