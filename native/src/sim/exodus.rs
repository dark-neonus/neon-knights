//! The people leave: once their army is nearly dead and the enemies are many, the unarmed of a side go to the edge of the land and are gone.
//! It counts for nobody. Armies leave them alone anyway: they are not in the grid in which soldiers look for enemies, see grid.rs.
//! And here is from when on the last soldiers of a side are shown to the other.
use super::*;

/// They go once no more than this share of all the men their side ever had is left, with `ODDS` times as many enemies.
const SHARE: f32 = 0.3;
const ODDS: u32 = 2;
/// Not all at once: seconds until the last has dropped his tools.
const SPREAD: u32 = 8;
/// Metres from the end of the way at which one is gone.
const GONE: f32 = 16.0;
/// Closer than this to an enemy they first make room.
const ROOM: f32 = 11.0;
/// The last soldiers are shown from this number on, on a land of `WIDE` metres; on smaller ones fewer, by the ground there is to search.
const SHOWN: f32 = 100.0;
const WIDE: f32 = 3072.0;

#[derive(Default, Clone)]
pub struct Exodus {
    /// Since which tick, 0 if they stay.
    since: u32,
    to: (f32, f32),
    /// Number of the way in `Sim::ways`, from 1.
    way: u32,
}

impl Sim {
    /// Men of each side, the living and those still to come.
    fn remaining(&self) -> [u32; 2] {
        let mut n = self.game.as_ref().map_or([0; 2], |m| m.pool.map(|p| p.max(0) as u32));
        self.units.iter().filter(|u| u.alive && soldier(u)).for_each(|u| n[u.team as usize] += 1);
        n
    }

    pub(super) fn step_exodus(&mut self) {
        if self.tick % 15 != 5 || self.game.as_ref().is_none_or(|m| m.winner >= 0) {
            return;
        }
        let folk = |u: &&Unit| u.alive && civil(u);
        let any = [0, 1].map(|t| self.units.iter().filter(folk).any(|u| u.team == t));
        if any == [false; 2] {
            return;
        }
        let left = self.remaining();
        for t in (0..2).filter(|t| any[*t]) {
            if self.exodus[t].since == 0 {
                if left[t] as f32 > SHARE * self.stands[t].most() as f32 || left[t] * ODDS > left[1 - t] {
                    continue;
                }
                let Some(to) = self.exit_for(t) else { continue };
                self.exodus[t] = Exodus { since: self.tick, to, way: 0 };
            }
            // Asking again keeps the way in use.
            let to = self.exodus[t].to;
            let way = self.way_to(to, 0.0);
            if way > 0 {
                self.exodus[t].way = way;
            }
            let Some(end) = self.ways.get(self.exodus[t].way as usize - (self.exodus[t].way > 0) as usize).map(|w| w.to).filter(|_| self.exodus[t].way > 0) else { continue };
            for i in 0..self.units.len() {
                let u = &self.units[i];
                if u.alive && u.team as usize == t && civil(u) && i as u32 != self.player.id && (u.pos[0] - end.0).hypot(u.pos[2] - end.1) < GONE {
                    self.depart(i as u32);
                }
            }
        }
    }

    /// The point at the edge that is near to the people and far from the enemy.
    fn exit_for(&self, team: usize) -> Option<(f32, f32)> {
        let size = self.terrain.size;
        let middle = |t: usize, who: &dyn Fn(&Unit) -> bool| {
            let p: Vec<_> = self.units.iter().filter(|u| u.alive && u.team as usize == t && who(u)).map(|u| (u.pos[0], u.pos[2])).collect();
            let n = p.len().max(1) as f32;
            (p.iter().map(|p| p.0).sum::<f32>() / n, p.iter().map(|p| p.1).sum::<f32>() / n)
        };
        let (own, foe) = (middle(team, &civil), middle(1 - team, &soldier));
        let far = |a: (f32, f32), b: (f32, f32)| (a.0 - b.0).hypot(a.1 - b.1);
        let n = (size / 48.0) as usize;
        let sides = (1..n).flat_map(|k| { let v = k as f32 * 48.0; [(v, 14.0), (v, size - 14.0), (14.0, v), (size - 14.0, v)] });
        let cost = |p: &(f32, f32)| far(*p, own) - 0.4 * far(*p, foe) + 3.0 * self.around(p.0, p.1, 120.0)[1 - team] as f32;
        sides.filter_map(|p| self.footing(p).filter(|q| far(p, *q) < 40.0)).min_by(|a, b| cost(a).total_cmp(&cost(b)))
    }

    /// The way of one who leaves, None if he stays. `foe`: direction away from the nearest enemy, and how far he is.
    pub(super) fn leaving(&self, u: &Unit, foe: Option<([f32; 2], f32)>) -> Option<[f32; 2]> {
        let e = &self.exodus[u.team as usize % 2];
        if e.since == 0 || self.tick < e.since + u.seed % (SPREAD * 30) {
            return None;
        }
        let way = (e.way as usize).checked_sub(1).and_then(|k| self.ways.get(k));
        let on = way.and_then(|w| w.walk(self.tick)).map(|f| self.terrain.follow(f, &u.pos)).filter(|v| *v != [0.0; 2])?;
        Some(match foe.filter(|f| f.1 < ROOM) {
            Some((off, _)) => {
                let v = [on[0] + 1.2 * off[0], on[1] + 1.2 * off[1]];
                let l = v[0].hypot(v[1]);
                if l > 0.2 { v.map(|a| a / l) } else { on }
            }
            None => on,
        })
    }

    /// True where people who leave stand before their own gate.
    pub(super) fn let_out(&self, team: usize, at: &[f32; 3]) -> bool {
        self.exodus[team].since > 0 && self.units.iter().any(|u| u.alive && u.team as usize == team && civil(u) && dist2(&u.pos, at) < 49.0)
    }

    /// From this number on the other side is told where the last soldiers of a side are.
    pub fn last_few(&self) -> u32 {
        let land = SHOWN * (self.terrain.size / WIDE).powi(2);
        let army = self.game.as_ref().map_or(0.0, |m| 0.25 * m.start as f32);
        land.min(army).clamp(10.0, SHOWN) as u32
    }

    /// The last soldiers of a side in groups: middle and number of each. The very last stand for themselves. Without the player.
    pub fn last_groups(&self, team: u8) -> Vec<([f32; 3], u32)> {
        let mut men: Vec<[f32; 3]> = self.units.iter().enumerate().filter(|(i, u)| u.alive && u.team == team && soldier(u) && *i as u32 != self.player.id).map(|(_, u)| u.pos).collect();
        if men.len() < 10 || men.len() > 2 * SHOWN as usize {
            return men.into_iter().take(10).map(|p| (p, 1)).collect();
        }
        let mut out = vec![];
        while let Some(first) = men.pop() {
            let (mut todo, mut sum, mut n) = (vec![first], [0.0f32; 3], 0);
            while let Some(p) = todo.pop() {
                (0..3).for_each(|a| sum[a] += p[a]);
                n += 1;
                men.retain(|q| {
                    let near = (q[0] - p[0]).hypot(q[2] - p[2]) < 30.0;
                    if near {
                        todo.push(*q);
                    }
                    !near
                });
            }
            out.push((sum.map(|v| v / n as f32), n));
        }
        out
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::land::world::Map;

    /// A side with people in its camp or castle whose army is all but dead.
    fn beaten(id: &str, mode: u8) -> Sim {
        let m = Map::of(id, 3, [0; 2]);
        let mut s = Sim::new(m.terrain, m.bases);
        s.hold(&m.owners);
        s.mode = mode;
        let mut counts = vec![0; KINDS];
        (counts[0], counts[PEASANT as usize], counts[WOMAN as usize]) = (200, 15, 15);
        s.start_counts(&m.flags, [vec![200], counts], [0; 2], 1e9);
        s.settle_people();
        for _ in 0..40 {
            s.step();
            s.events.clear();
        }
        let mut kept = 0;
        for u in s.units.iter_mut().filter(|u| u.alive && u.team == 1 && soldier(u)) {
            kept += 1;
            u.alive = kept <= 30;
        }
        s
    }

    fn people(s: &Sim, team: u8) -> usize {
        s.units.iter().filter(|u| u.alive && u.team == team && civil(u)).count()
    }

    #[test]
    fn the_people_of_a_beaten_side_leave_the_land_and_count_for_nobody() {
        std::thread::scope(|t| {
            for (id, mode) in [("L09", 2), ("L01", 1), ("L04", 6), ("L10", 1)] {
                t.spawn(move || {
                    let mut s = beaten(id, mode);
                    let (had, others) = (people(&s, 1), people(&s, 0));
                    // Nobody is there to kill them: whoever is gone has left.
                    s.units.iter_mut().filter(|u| u.alive && soldier(u)).for_each(|u| (u.stun, u.hp) = (1e6, 1e9));
                    let kills = s.kills;
                    let mut t = 0;
                    while people(&s, 1) * 10 > had && t < 360 * 30 {
                        s.step();
                        s.events.clear();
                        t += 1;
                    }
                    println!("{id}: {had} people, {} left after {} s, the exit {:?}", people(&s, 1), t / 30, s.exodus[1].to);
                    assert!(had >= 25 && people(&s, 1) * 10 <= had, "{id}: {} of {had} still here", people(&s, 1));
                    assert_eq!((people(&s, 0), s.kills), (others, kills), "{id}");
                });
            }
        });
    }

    #[test]
    fn soldiers_leave_the_people_alone_and_killing_one_earns_nothing() {
        let m = Map::of("L01", 5, [0; 2]);
        let mut s = Sim::new(m.terrain, m.bases);
        let c = (s.terrain.size * 0.5, s.terrain.size * 0.5);
        let me = s.spawn(0, 0, 60.0, 60.0, 0.0);
        s.player.id = me;
        let man = s.spawn(0, 0, c.0, c.1, 0.0) as usize;
        let folk = s.spawn(1, PEASANT, c.0, c.1 + 3.0, 0.0) as usize;
        s.units[folk].mark = NONE;
        for _ in 0..60 {
            s.step();
            assert_ne!(s.units[man].target, folk as u32);
        }
        assert_eq!(s.units[folk].hp, s.defs[1][PEASANT as usize].hp);
        s.events.clear();
        s.hurt(folk, 1e5, None, me);
        assert!(!s.units[folk].alive && s.player.kills == 0 && s.kills == [0; 2]);
        assert!(!s.events.iter().any(|e| matches!(e.what, What::Kill)));
    }

    #[test]
    fn on_a_wide_land_the_last_enemies_are_shown_earlier() {
        for (id, low, high) in [("L09", 90, 100), ("L01", 10, 60)] {
            let m = Map::of(id, 3, [0; 2]);
            let mut s = Sim::new(m.terrain, m.bases);
            s.start_counts(&m.flags, [vec![1000], vec![1000]], [0; 2], 1e9);
            println!("{id}: {} m, shown from {}", s.terrain.size, s.last_few());
            assert!((low..=high).contains(&s.last_few()), "{id} {}", s.last_few());
        }
    }
}
