//! Do men cross bridges without jams?
use super::*;

/// Of the men near bridges with no enemy by, the share that stands still though its goal is far, and the same away from bridges.
fn still(map: &'static str, seed: u32, army: u32, secs: u32) -> [[u32; 2]; 2] {
    let m = crate::land::world::Map::load(map, seed);
    let mut s = Sim::new(m.terrain, m.bases);
    s.hold(&m.owners);
    s.start(&m.flags, [army, army], &[1.0, 1.0, 1.0, 0.3, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.1], [200, 200], 1e9);
    let mut out = [[0; 2]; 2];
    let mut old: Vec<[f32; 3]> = vec![];
    for t in 0..secs * 30 {
        s.step();
        s.events.clear();
        if t % 90 != 0 { continue; }
        let g = s.game.as_ref().unwrap();
        for (i, u) in s.units.iter().enumerate().take(old.len()) {
            if !u.alive || u.kind == BEAST || u.target != NONE || u.squad as usize >= g.squads.len() { continue; }
            let q = &g.squads[u.squad as usize];
            let Some(f) = g.flags.get(q.goal) else { continue };
            if (f.pos.0 - u.pos[0]).hypot(f.pos.1 - u.pos[2]) < 40.0 { continue; }
            if s.units.iter().any(|o| o.alive && o.team != u.team && dist2(&o.pos, &u.pos) < 625.0) { continue; }
            let at = s.terrain.wild.bridges.iter().any(|b| u.pos[0] > b.x.0 - 10.0 && u.pos[0] < b.x.1 + 10.0 && u.pos[2] > b.z.0 - 6.0 && u.pos[2] < b.z.1 + 6.0);
            let k = (!at) as usize;
            out[k][0] += 1;
            out[k][1] += (dist2(&old[i], &u.pos) < 1.0) as u32;
        }
        old = s.units.iter().map(|u| u.pos).collect();
    }
    out
}

/// On 2027-01-01 it was 0 to 1 % at bridges and 2 to 5 % elsewhere.
#[test]
fn nobody_jams_at_bridges() {
    std::thread::scope(|t| {
        for (map, seed) in [("L01", 3), ("L08", 7)] {
            t.spawn(move || {
                let [[men, stand], _] = still(map, seed, 300, 240);
                println!("{map} {seed}: {stand} of {men} stand at bridges");
                assert!(men > 200, "{map}: hardly anyone takes a bridge ({men})");
                assert!(stand * 20 < men, "{map}: {stand} of {men} stand still at bridges");
            });
        }
    });
}
