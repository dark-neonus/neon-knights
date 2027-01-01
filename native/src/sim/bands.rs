//! Groups as the map shows them: who of a squad is really together, the outline around them, and a short name that stays.
use super::*;

/// Men nearer to each other than this (m) are together.
const LINK: f32 = 14.0;
/// Fewer are no group, and no fewer than this share of the squad.
const LEAST: usize = 4;
const SHARE: f32 = 0.5;
/// The outline keeps this far (m) from the men.
const ROOM: f32 = 6.0;

pub struct Band {
    squad: usize,
    pub name: String,
    pub men: usize,
    pub at: (f32, f32),
    /// Convex, as x and z.
    pub hull: Vec<(f32, f32)>,
}

/// C the group of a captain, S swords, axes and hammers, P spears and pikes, A bows and crossbows, R riders and flyers, M mages, G giants.
fn letter(kind: u8) -> char {
    match kind {
        groups::CAPTAIN => 'C',
        1 | PIKEMAN => 'P',
        BEAST => 'G',
        13 => 'R', // flyers
        _ if horse::mounted(kind) => 'R',
        8 | 9 | SUMMONER => 'M',
        _ if DEFS[kind as usize].ranged => 'A',
        _ => 'S',
    }
}

/// The largest lot of men of whom each has another within `LINK`.
fn together(p: &[(f32, f32)]) -> Vec<(f32, f32)> {
    let (mut left, mut best): (Vec<_>, Vec<_>) = (p.to_vec(), vec![]);
    while left.len() > best.len() {
        let mut lot = vec![left.pop().unwrap()];
        let mut k = 0;
        while k < lot.len() {
            let a = lot[k];
            left.retain(|b| {
                let near = (a.0 - b.0).powi(2) + (a.1 - b.1).powi(2) < LINK * LINK;
                if near { lot.push(*b); }
                !near
            });
            k += 1;
        }
        if lot.len() > best.len() { best = lot; }
    }
    best
}

fn hull(mut p: Vec<(f32, f32)>) -> Vec<(f32, f32)> {
    p.sort_by(|a, b| a.0.total_cmp(&b.0).then(a.1.total_cmp(&b.1)));
    let half = |it: &mut dyn Iterator<Item = &(f32, f32)>| {
        let mut h: Vec<(f32, f32)> = vec![];
        for c in it {
            while h.len() > 1 && { let (a, b) = (h[h.len() - 2], h[h.len() - 1]); (b.0 - a.0) * (c.1 - a.1) - (b.1 - a.1) * (c.0 - a.0) <= 1e-3 } { h.pop(); }
            h.push(*c);
        }
        h.pop();
        h
    };
    let mut out = half(&mut p.iter());
    out.extend(half(&mut p.iter().rev()));
    out
}

impl Sim {
    /// The groups of a team that still hold together in the field. Who stands on a wall, at an engine or on a giant does not count.
    pub fn bands(&self, team: u8) -> Vec<Band> {
        let Some(m) = self.game.as_ref() else { return vec![] };
        let mut men = vec![vec![]; m.squads.len()];
        for (i, u) in self.units.iter().enumerate() {
            if u.alive && u.team == team && (u.squad as usize) < men.len() && u.post == NONE && u.crew == 0 && u.mount == 0 && i as u32 != self.player.id {
                men[u.squad as usize].push((u.pos[0], u.pos[2]));
            }
        }
        let (mut count, mut out) = ([0u32; 128], vec![]);
        for (k, all) in men.iter().enumerate().filter(|(k, _)| m.squads[*k].team == team) {
            // Counted before anything is left out, so that a name never goes over to others.
            let l = letter(self.squad_kind.get(k).copied().unwrap_or(0));
            count[l as usize] += 1;
            if all.len() < LEAST { continue; }
            let lot = together(all);
            if lot.len() < LEAST || (lot.len() as f32) < SHARE * all.len() as f32 { continue; }
            let n = lot.len() as f32;
            let at = lot.iter().fold((0.0, 0.0), |s, p| (s.0 + p.0 / n, s.1 + p.1 / n));
            let round = lot.iter().flat_map(|p| (0..8).map(move |a| { let (s, c) = (a as f32 * std::f32::consts::FRAC_PI_4).sin_cos(); (p.0 + s * ROOM, p.1 + c * ROOM) })).collect();
            out.push(Band { squad: k, name: format!("{l}{}", count[l as usize]), men: lot.len(), at, hull: hull(round) });
        }
        out
    }

    /// Whom an order of the commander calls by name, the largest groups first: one lot, or for a pincer the left and the right.
    /// Empty: the order is for all, or nobody who holds together has such a task.
    pub fn called(&self, team: u8, order: u8) -> [Vec<String>; 2] {
        let Some((m, plan)) = self.game.as_ref().and_then(|m| Some((m, m.schemes.get(team as usize)?))) else { return Default::default() };
        let mut bands = self.bands(team);
        bands.sort_by_key(|b| std::cmp::Reverse(b.men));
        let those = |fits: &dyn Fn(&Squad) -> bool| -> Vec<String> { bands.iter().filter(|b| fits(&m.squads[b.squad])).map(|b| b.name.clone()).collect() };
        let wing = |s: &Squad, w: u8| s.job == mind::ATTACK && s.goal == plan.goal && s.wing == w;
        match order {
            mind::PINCER => [those(&|s| wing(s, 1)), those(&|s| wing(s, 2))],
            mind::FEINT => [those(&|s| s.job == mind::ATTACK && s.goal == plan.other && s.goal != plan.goal), vec![]],
            mind::RAID => [bands.iter().filter(|b| b.name.starts_with('R') && !wing(&m.squads[b.squad], 0) && m.squads[b.squad].job == mind::ATTACK).map(|b| b.name.clone()).collect(), vec![]],
            mind::SALLY => [those(&|s| s.sally), vec![]],
            o if o as u32 == brain::BANDS => [those(&|s| matches!(s.job, mind::FETCH | mind::GRAB)), vec![]],
            _ => Default::default(),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn groups_are_outlined_while_they_hold_together() {
        let m = crate::land::world::Map::load("L01", 3);
        let mut s = Sim::new(m.terrain, m.bases);
        let mut own = vec![0u32; KINDS];
        (own[0], own[2], own[12]) = (40, 20, 2);
        s.start_counts(&m.flags, [own, vec![30]], [0, 0], 1e9);
        let squad: Vec<usize> = (0..s.units.len()).filter(|i| s.units[*i].team == 0 && s.units[*i].squad == 0).collect();
        assert!(squad.len() >= 8);
        // In a block of their own: one outline around every one of them.
        for (n, i) in squad.iter().enumerate() { s.units[*i].pos = [200.0 + (n % 5) as f32 * 3.0, 0.0, 200.0 + (n / 5) as f32 * 3.0]; }
        let b = s.bands(0).into_iter().find(|b| b.name == "C1").expect("the first captain's group");
        assert_eq!(b.men, squad.len());
        for i in &squad {
            let p = (s.units[*i].pos[0], s.units[*i].pos[2]);
            assert!((0..b.hull.len()).all(|k| { let (a, c) = (b.hull[k], b.hull[(k + 1) % b.hull.len()]); (c.0 - a.0) * (p.1 - a.1) - (c.1 - a.1) * (p.0 - a.0) > 0.0 }), "{p:?} outside");
        }
        // A straggler is left out, his group stays; scattered men are no group, and the others keep their names.
        s.units[squad[0]].pos[0] = 300.0;
        assert_eq!(s.bands(0).iter().find(|b| b.name == "C1").unwrap().men, squad.len() - 1);
        for (n, i) in squad.iter().enumerate() { s.units[*i].pos = [100.0 + n as f32 * 20.0, 0.0, 100.0]; }
        let names: Vec<String> = s.bands(0).into_iter().map(|b| b.name).collect();
        assert!(!names.contains(&"C1".into()) && names.contains(&"C2".into()), "{names:?}");
        assert!(s.bands(1).iter().all(|b| b.name.starts_with('S')));
    }

    #[test]
    fn orders_call_the_groups_that_have_the_task() {
        let m = crate::land::world::Map::load("L01", 3);
        let mut s = Sim::new(m.terrain, m.bases);
        s.start_counts(&m.flags, [vec![80], vec![30]], [0, 0], 1e9);
        let names: Vec<(usize, String)> = s.bands(0).into_iter().map(|b| (b.squad, b.name)).collect();
        assert!(names.len() >= 4, "{names:?}");
        let g = s.game.as_mut().unwrap();
        g.schemes.resize(2, Default::default());
        g.schemes[0].goal = 0;
        for q in g.squads.iter_mut().filter(|q| q.team == 0) { (q.job, q.goal, q.wing) = (mind::ATTACK, 0, 0); }
        g.squads[names[0].0].wing = 1;
        g.squads[names[1].0].wing = 2;
        g.squads[names[2].0].job = mind::GRAB;
        assert_eq!(s.called(0, mind::PINCER), [vec![names[0].1.clone()], vec![names[1].1.clone()]]);
        assert_eq!(s.called(0, brain::BANDS as u8), [vec![names[2].1.clone()], vec![]]);
        // For all: nobody by name.
        assert_eq!(s.called(0, mind::MASS), [Vec::<String>::new(), vec![]]);
    }
}
