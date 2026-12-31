//! The keep is taken: no clock and no fresh defenders, the battle goes on until the last of them are dead.
use super::*;

/// Seconds after which defenders who still hide are counted out, so that the battle always ends.
pub const MOP_UP: f32 = 240.0;

impl Sim {
    /// `taker` has the other side's keep: who is left of that side gets nobody any more.
    pub(super) fn keep_taken(&self, m: &mut Match, taker: u8) {
        let loser = 1 - taker;
        m.taken = Some((taker, self.tick));
        (m.pool[loser as usize], m.gifts[loser as usize]) = (0, 0);
        m.queue.retain(|q| q.1 != loser);
    }

    /// Ends the mopping up when its time is out.
    pub(super) fn mop_up(&self, m: &mut Match) {
        if let Some((taker, since)) = m.taken.filter(|t| (self.tick - t.1) as f32 * DT >= MOP_UP) {
            (m.winner, m.by_score) = (taker as i8, true);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// A battle in which the given side's keep has just fallen.
    fn fallen(mode: u8, loser: u8) -> Sim {
        let m = crate::land::world::Map::of(if mode == 4 { "L03D" } else if mode == 5 { "L03" } else { "L04" }, 3, [0; 2]);
        let mut s = Sim::new(m.terrain, m.bases);
        s.hold(&m.owners);
        s.mode = mode;
        s.start_counts(&m.flags, [vec![150], vec![150]], [60; 2], 1e9);
        let g = s.game.as_mut().unwrap();
        let k = (0..2).find_map(|_| s.terrain.works.castles.iter().zip(&s.owners).find(|c| *c.1 == loser).and_then(|c| g.flags.iter().position(|f| f.pos == c.0.flag))).unwrap();
        (g.flags[k].progress, g.flags[k].owner) = if loser == 0 { (-1.0, 1) } else { (1.0, 0) };
        s
    }

    #[test]
    fn a_taken_keep_is_not_yet_the_end_and_the_end_comes() {
        for (mode, loser) in [(4, 0), (5, 1), (6, 1)] {
            let mut s = fallen(mode, loser);
            for _ in 0..30 {
                s.step();
            }
            let g = s.game.as_ref().unwrap();
            assert!(g.winner < 0, "mode {mode}: over at once");
            assert_eq!((g.taken.map(|t| t.0), g.pool[loser as usize]), (Some(1 - loser), 0), "mode {mode}");
            while s.game.as_ref().unwrap().winner < 0 {
                assert!(s.tick < 30 * (MOP_UP as u32 + 10), "mode {mode}: no end");
                s.step();
                s.events.clear();
            }
            // The takers win, unless the defenders outlast them: then no soldiers are left to take anything.
            println!("mode {mode}: ends {} s after the keep, {} defenders", s.tick / 30, s.units.iter().filter(|u| u.alive && u.team == loser && soldier(u)).count());
        }
    }

    #[test]
    fn the_battle_is_won_when_the_last_defender_dies() {
        let mut s = fallen(5, 1);
        for _ in 0..30 {
            s.step();
        }
        s.units.iter_mut().filter(|u| u.team == 1).for_each(|u| u.alive = false);
        for _ in 0..11 {
            s.step();
        }
        let g = s.game.as_ref().unwrap();
        assert!(g.winner == 0 && g.by_score && (s.tick as f32 * DT) < 5.0);
    }
}
