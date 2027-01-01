//! The rules of the Old Forest.
use super::*;
use crate::land::world::Map;
use crate::land::world::forest::BUSH;

/// A battle on the forest with its places laid and its trees standing as the game stands them.
fn wood(seed: u32) -> (Sim, Vec<(f32, f32)>, [(f32, f32); 2]) {
    let m = Map::of("L10", seed, [0, 0]);
    let mut s = Sim::new(m.terrain, m.bases);
    s.lay_places(&m.flags);
    let t = Arc::make_mut(&mut s.terrain);
    for [x, z, size, kind] in t.wild.forest.trees.clone() {
        let y = t.height(x, z);
        // Measures of the drawn models: trunk and crown of a tree, the round of a bush.
        if kind < BUSH {
            t.add_trunk(x, z, 0.32 * size);
            t.woods.add([x, y + 0.5 * size, z], 0.32 * size, 1.4 * size, false);
            t.woods.add([x, y + 4.7 * size, z], 1.7 * size, 1.8 * size, true);
        } else if kind == BUSH {
            t.woods.add([x, y + 0.55 * size, z], 0.68 * size, 0.63 * size, true);
        }
    }
    (s, m.flags, m.bases)
}

/// Twenty bowmen against twenty swordsmen 24 m off who stand still: how much health they lose in 20 s.
fn harm(s: &mut Sim, at: (f32, f32)) -> f32 {
    s.units.clear();
    s.arrows.clear();
    let mut foes = vec![];
    for k in 0..20 {
        let z = at.1 - 20.0 + 2.0 * k as f32;
        s.spawn(0, 2, at.0 - 12.0, z, 0.0);
        foes.push((s.spawn(1, 0, at.0 + 12.0, z, 0.0) as usize, [at.0 + 12.0, z]));
    }
    for (i, _) in &foes {
        s.units[*i].hp = 1e5;
    }
    let bows: Vec<[f32; 3]> = s.units.iter().step_by(2).map(|u| u.pos).collect();
    for _ in 0..600 {
        s.step();
        for (k, p) in bows.iter().enumerate() {
            (s.units[2 * k].pos, s.units[2 * k].vel) = (*p, [0.0; 2]);
        }
        for (i, p) in &foes {
            let u = &mut s.units[*i];
            (u.pos[0], u.pos[2], u.vel, u.strike) = (p[0], p[1], [0.0; 2], -1.0);
        }
    }
    foes.iter().map(|(i, _)| 1e5 - s.units[*i].hp).sum()
}

#[test]
fn bows_are_weak_in_the_wood_and_strong_in_a_clearing() {
    let (mut s, flags, _) = wood(3);
    let c = flags[0];
    let open = harm(&mut s, c);
    // Places deep among the trees, well away from paths and clearings.
    let deep = [(-250.0, 200.0), (250.0, -200.0), (-300.0, -90.0)].map(|(u, v)| harm(&mut s, (c.0 + u, c.1 + v)));
    println!("open {open:.0}, in the wood {deep:.0?}");
    assert!(deep.iter().sum::<f32>() / 3.0 < 0.4 * open, "open {open}, wood {deep:?}");
}

#[test]
fn who_stands_under_the_trees_is_seen_only_near() {
    let (mut s, flags, _) = wood(3);
    let c = flags[0];
    let open = s.spawn(0, 0, c.0, c.1, 0.0) as usize;
    let hid = s.spawn(0, 0, c.0 - 250.0, c.1 + 200.0, 0.0) as usize;
    assert!(s.shows(&s.units[open]) > 100.0 && s.shows(&s.units[hid]) < 30.0, "{} {}", s.shows(&s.units[open]), s.shows(&s.units[hid]));
}

#[test]
fn the_forest_is_the_same_for_both_and_its_places_are_open() {
    let (s, flags, bases) = wood(7);
    let t = &s.terrain;
    let f = &t.wild.forest;
    println!("{} plants, {} trees", f.trees.len(), f.trees.iter().filter(|t| t[3] < BUSH).count());
    for p in flags.iter().chain(&bases) {
        assert!(!t.shaded(p.0, p.1), "shaded {p:?}");
        assert!(f.trees.iter().all(|q| (q[0] - p.0).hypot(q[1] - p.1) > 20.0), "trees at {p:?}");
    }
    // Every cell has its mate half a turn round, but for the edges of the places.
    let odd = (0..t.n * t.n).filter(|i| f.shade[*i] != f.shade[t.n * t.n - 1 - *i]).count();
    assert!(odd < t.n * t.n / 100, "{odd} cells differ");
}

/// Men go straight at the trunks and round them: a crowd crosses the deep wood to a flag without staying behind.
#[test]
fn a_crowd_comes_through_the_wood() {
    let (mut s, flags, _) = wood(3);
    let (from, to) = ((flags[0].0 - 260.0, flags[0].1 + 190.0), flags[0]);
    let flow = s.terrain.flow_field(to, f32::MAX);
    let mut men: Vec<[f32; 3]> = (0..60).map(|k| [from.0 + (k % 10) as f32, 0.0, from.1 + (k / 10) as f32]).collect();
    let mut last = vec![f32::MAX; men.len()];
    for tick in 0..6000 {
        for (k, p) in men.iter_mut().enumerate() {
            let d = s.terrain.follow(&flow, p);
            let d = s.terrain.around(p, d);
            (p[0], p[2]) = (p[0] + d[0] * 0.1, p[2] + d[1] * 0.1);
            s.terrain.trunks_push(p);
            let left = (p[0] - to.0).hypot(p[2] - to.1);
            if tick % 600 == 599 {
                assert!(left < 30.0 || left < last[k] - 20.0, "man {k} is stuck at {p:?}");
                last[k] = left;
            }
        }
    }
    assert!(men.iter().all(|p| (p[0] - to.0).hypot(p[2] - to.1) < 30.0));
}
