//! The daring ones: now and then some riders, heavy swords, blade dancers and abominations leave the fight in front of
//! them, push through the enemy's line and fall on the bowmen behind it. Nothing is stored but the man they are after.
use super::*;

/// Seconds between two such dashes of one man, and how long one lasts.
const CYCLE: u32 = 40;
const DASH: u32 = 14;
/// Share of each daring kind, in percent: riders, U06 (hammers, blade dancers, abominations), U05.
const SHARE: [(u8, u32); 3] = [(RIDER, 35), (5, 30), (4, 15)];
/// How far behind the line a man looks, the nearest he picks, and where he stops to fight.
const FAR: f32 = 90.0;
const BEYOND: f32 = 14.0;
const REACHED: f32 = 5.0;
/// Below this share of his health he thinks better of it.
const NERVE: f32 = 0.4;

impl Sim {
    fn daring(&self, u: &Unit) -> bool {
        SHARE.iter().any(|s| s.0 == u.kind && (u.seed / 7) % 100 < s.1)
    }

    /// The way of a man who is breaking through, instead of what he meant to do. While it lasts he strikes at nobody
    /// but the man he came for.
    pub(super) fn breakthrough(&self, i: usize, u: &mut Unit) -> Option<[f32; 2]> {
        // In the open only, and not the captains, the crews or the last men.
        if !self.owners.is_empty() || !self.daring(u) || u.squad == NONE || u.crew != 0 || u.mount != 0 || self.stands[u.team as usize % 2].left > 0.0 {
            return None;
        }
        if (self.tick / 30 + u.seed % CYCLE) % CYCLE >= DASH {
            u.mark = NONE;
            return None;
        }
        let foe = |m: u32| self.units.get(m as usize).filter(|t| t.alive && t.team != u.team);
        if foe(u.mark).is_none() {
            if (self.tick as usize + i) % 30 != 0 {
                return None;
            }
            u.mark = self.coarse.nearest(1 - u.team as usize, u.pos[0], u.pos[2], FAR, 1.0, |o, d| (DEFS[o.kind as usize].ranged && d > BEYOND * BEYOND).then_some(d));
        }
        let t = foe(u.mark)?;
        if u.hp < NERVE * self.defs[u.team as usize][u.kind as usize].hp {
            return None;
        }
        if dist2(&t.pos, &u.pos) < REACHED * REACHED {
            u.target = u.mark;
            return None;
        }
        let way = self.straight(u, (t.pos[0], t.pos[2]), FAR * 1.5)?;
        u.target = NONE;
        Some(way)
    }
}

#[cfg(test)]
#[test]
fn some_riders_break_through_to_the_bowmen_and_not_all() {
    let m = crate::land::world::Map::load("L01", 3);
    let mut s = Sim::new(m.terrain, m.bases);
    let mut own = vec![0u32; RIDER as usize + 1];
    own[RIDER as usize] = 90;
    s.start_counts(&m.flags, [own, vec![0, 0, 40]], [0; 2], 1e9);
    let (mut dashed, mut riders) = (std::collections::HashSet::new(), 0);
    let ids: Vec<usize> = (0..s.units.len()).filter(|i| s.units[*i].alive && s.units[*i].kind == RIDER).collect();
    // Put the two armies sixty metres apart in the middle.
    let mid = s.terrain.size / 2.0;
    for (n, u) in s.units.iter_mut().filter(|u| u.alive).enumerate() {
        let x = mid + (n % 20) as f32 - 10.0;
        let z = mid + if u.team == 0 { -30.0 } else { 30.0 } + (n / 20 % 5) as f32;
        u.pos = [x, s.terrain.height(x, z), z];
        u.prev = u.pos;
    }
    for _ in 0..30 * CYCLE {
        s.step();
        for &i in &ids {
            let u = &s.units[i];
            if u.alive && u.mark != NONE && s.units[u.mark as usize].kind == 2 {
                dashed.insert(i);
            }
        }
        riders = ids.len();
    }
    println!("{} of {riders} riders broke through", dashed.len());
    assert!(!dashed.is_empty() && dashed.len() * 2 < riders, "{} of {riders}", dashed.len());
}
