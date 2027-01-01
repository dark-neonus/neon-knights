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
pub const FALL: u8 = 9;
pub const RUIN: u8 = 10; // of a building that came down
/// From here on the number of a skill, as in skills.gd.
pub const SPELL: u8 = 64;

/// Why a spell did not come about: frozen, seated or in the wrong place; no mana; its time has not come; nobody there for it.
pub const HELD: u8 = 1;
pub const POOR: u8 = 2;
pub const EARLY: u8 = 3;
pub const NOBODY: u8 = 4;

/// What the player did with one weapon or spell.
#[derive(Default, Debug, PartialEq)]
pub struct Deed {
    /// His kind of unit, and by what.
    pub kind: u8,
    pub means: u8,
    pub hits: u32,
    pub harm: f32,
    pub kills: u32,
    /// Metres to those he hit: the sum, and the furthest.
    pub far: f32,
    pub most: f32,
}

#[derive(Default)]
pub struct Deeds {
    /// Whether all the fallen are wanted, not only what the player did.
    pub all: bool,
    /// Every soldier who fell since the last look, 8 bytes each, see `take_fallen` in lib.rs.
    pub fallen: Vec<u8>,
    pub mine: Vec<Deed>,
    /// Every death of the player: second, kind of the killer or -1, by what, metres to him, x, z.
    pub ends: Vec<[f32; 6]>,
    /// Skills that did not come about, and why.
    pub refused: Vec<(u8, u8)>,
}

impl Deeds {
    fn of(&mut self, kind: u8, means: u8) -> &mut Deed {
        let k = self.mine.iter().position(|e| (e.kind, e.means) == (kind, means)).unwrap_or_else(|| {
            self.mine.push(Deed { kind, means, ..Default::default() });
            self.mine.len() - 1
        });
        &mut self.mine[k]
    }
}

impl Sim {
    /// Begins to count. `all`: for the record of a battle every death too, else only what the player does.
    pub fn watch(&mut self, all: bool) {
        self.deeds = Some(Box::new(Deeds { all, ..Default::default() }));
        if all {
            self.tally = Some(Default::default());
        }
    }

    /// Fire on a man eats at him a little every tick: that is the player's harm too.
    pub(super) fn write_burns(&mut self) {
        let (Some(d), me) = (self.deeds.as_mut(), self.player.id) else { return };
        if me == NONE {
            return;
        }
        let harm: f32 = self.units.iter().filter(|u| u.alive && u.burn > 0.0 && u.burnt_by == me && u.team != 0 && !civil(u)).map(|u| if u.burn_harm > 0.0 { u.burn_harm } else { BURN_HARM } * DT).sum();
        if harm > 0.0 {
            d.of(self.units[me as usize].kind, BURNING).harm += harm;
        }
    }

    /// Living men whom an order of the player binds just now.
    pub fn followers(&self) -> u32 {
        let Some(m) = self.game.as_ref() else { return 0 };
        self.units.iter().enumerate().filter(|(i, u)| u.alive && u.team == 0 && *i as u32 != self.player.id && m.squads.get(u.squad as usize).is_some_and(|s| s.bid != 0)).count() as u32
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
            (e.hits, e.harm, e.kills) = (e.hits + 1, e.harm + harm, e.kills + (dead && !summoned(&u)) as u32);
            if !called {
                let l = dist2(&self.units[me as usize].pos, &u.pos).sqrt();
                (e.far, e.most) = (e.far + l, e.most.max(l));
            }
        }
        if dead && i as u32 == me {
            let far = killer.map_or(0.0, |k| dist2(&k.pos, &u.pos).sqrt());
            d.ends.push([self.tick as f32 * DT, killer.map_or(-1.0, |k| groups::named(k.kind) as f32), means as f32, far, u.pos[0], u.pos[2]]);
        }
        if d.all && dead && soldier(&u) {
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
        s.watch(true);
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
        assert_eq!(d.mine.iter().map(|e| (e.kind, e.means, e.hits, e.harm, e.kills)).collect::<Vec<_>>(), [(HERO, BLOW, 1, full, 1), (HERO, SPELL + 24, 1, full, 1)]);
        assert!((d.mine[0].most - 40.0).abs() < 2.0 && d.mine[0].far == d.mine[0].most);
        let foe = s.spawn(1, 0, 1103.0, 1024.0, 0.1);
        s.hurt(me as usize, 1e6, None, foe);
        let d = s.deeds.as_ref().unwrap();
        assert!(d.ends.len() == 1 && d.ends[0][1] == 0.0 && (d.ends[0][3] - 3.0).abs() < 1.5, "{:?}", d.ends);
    }
}
