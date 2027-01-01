//! The keep is taken: no clock and no fresh defenders, the battle goes on until the last of them are dead.
use super::*;

/// Seconds after which defenders who still hide are counted out, so that the battle always ends.
pub const MOP_UP: f32 = 240.0;
/// Seconds of the last fight once both keeps have fallen; then the larger army has won.
pub const LAST_FIGHT: f32 = 480.0;

impl Sim {
    /// `taker` has the other side's keep: who is left of that side gets nobody any more.
    pub(super) fn keep_taken(&self, m: &mut Match, taker: u8) {
        let loser = 1 - taker;
        m.taken = Some((taker, self.tick));
        (m.pool[loser as usize], m.gifts[loser as usize]) = (0, 0);
        m.queue.retain(|q| q.1 != loser);
    }

    /// The others have taken the takers' keep as well: now nobody gets fresh men, and no side is counted out any more.
    pub(super) fn both_fallen(&self, m: &mut Match) {
        m.both = self.tick.max(1);
        (m.pool, m.gifts) = ([0; 2], [0; 2]);
        m.queue.clear();
    }

    /// Ends the mopping up when its time is out.
    pub(super) fn mop_up(&self, m: &mut Match) {
        if m.both > 0 {
            if (self.tick - m.both) as f32 * DT >= LAST_FIGHT {
                let mut left = [0u32; 2];
                self.units.iter().filter(|u| u.alive && soldier(u)).for_each(|u| left[u.team as usize] += 1);
                (m.winner, m.by_score) = (if left[0] == left[1] { 2 } else { (left[1] > left[0]) as i8 }, true);
            }
        } else if let Some((taker, _)) = m.taken.filter(|t| (self.tick - t.1) as f32 * DT >= MOP_UP) {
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
    fn taking_the_other_keep_too_ends_the_countdown_and_the_reserves_of_both() {
        for loser in [0u8, 1] {
            let mut s = fallen(6, loser);
            for _ in 0..30 {
                s.step();
            }
            let winner = 1 - loser;
            assert!(s.game.as_ref().unwrap().pool[winner as usize] > 0);
            // Now the beaten side stands in the keep of the winners.
            let g = s.game.as_mut().unwrap();
            let k = s.terrain.works.castles.iter().zip(&s.owners).find(|c| *c.1 == winner).and_then(|c| g.flags.iter().position(|f| f.pos == c.0.flag)).unwrap();
            (g.flags[k].progress, g.flags[k].owner) = if winner == 0 { (-1.0, 1) } else { (1.0, 0) };
            for _ in 0..12 {
                s.step();
            }
            let g = s.game.as_ref().unwrap();
            assert!(g.both > 0 && g.pool == [0; 2] && g.queue.is_empty() && g.taken.map(|t| t.0) == Some(winner));
            // Long after the old countdown would have ended it goes on, and it ends with the larger army as the winner.
            let mut m = g.clone();
            s.tick += (MOP_UP as u32 + 60) * 30;
            s.mop_up(&mut m);
            assert!(m.winner < 0, "counted out although both keeps fell");
            s.units.iter_mut().filter(|u| u.team == winner).skip(20).for_each(|u| u.alive = false);
            s.tick += LAST_FIGHT as u32 * 30;
            s.mop_up(&mut m);
            assert_eq!(m.winner, loser as i8);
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

    /// Enemies break into the keep while the garrison is spread over the whole castle: it goes there.
    #[test]
    fn a_garrison_gathers_in_a_keep_that_is_attacked() {
        let (mut most, mut fell) = (vec![], vec![]);
        for seed in 1..4 {
            let m = crate::land::world::Map::of("L04", seed, [0; 2]);
            let mut s = Sim::new(m.terrain, m.bases);
            s.hold(&m.owners);
            s.mode = 6;
            s.start_counts(&m.flags, [vec![300], vec![300]], [600; 2], 1e9);
            let c = s.owners.iter().position(|o| *o == 0).unwrap();
            let castle = &s.terrain.works.castles[c];
            let (flag, centre, half) = (castle.flag, castle.centre, castle.half);
            // They have just come in on the side towards their own camp.
            let way = (s.base[1].0 - centre.0, s.base[1].1 - centre.1);
            let gate = (centre.0 + way.0 / way.0.hypot(way.1) * half * 0.75, centre.1 + way.1 / way.0.hypot(way.1) * half * 0.75);
            for (i, u) in s.units.iter_mut().enumerate() {
                let (a, d) = (i as f32 * 2.4, if u.team == 1 { 1.0 + (i % 15) as f32 } else { half * (0.1 + 0.6 * ((i * 7) % 10) as f32 / 10.0) });
                let at = if u.team == 1 { gate } else { centre };
                (u.pos[0], u.pos[2]) = (at.0 + a.sin() * d, at.1 + a.cos() * d);
            }
            for i in 0..s.units.len() {
                let p = s.units[i].pos;
                let p = (0..400).map(|k| (k as f32 * 2.4, k as f32 * 0.08)).map(|(a, d)| (p[0] + a.sin() * d, p[2] + a.cos() * d)).find(|p| !s.terrain.is_blocked(p.0, p.1)).unwrap();
                s.units[i].pos = [p.0, s.terrain.height(p.0, p.1), p.1];
                s.units[i].prev = s.units[i].pos;
            }
            let mut peak = 0;
            for t in 0..120 * 30 {
                s.step();
                s.events.clear();
                if s.game.as_ref().unwrap().taken.is_some() {
                    fell.push(t / 30);
                    break;
                }
                peak = peak.max(s.game.as_ref().unwrap().flags.iter().find(|f| f.pos == flag).unwrap().count[0]);
            }
            most.push(peak);
        }
        println!("most defenders in the keep {most:?} of 300; it fell after {fell:?} s");
        assert!(fell.is_empty() && most.iter().all(|n| *n > 45));
    }
}
