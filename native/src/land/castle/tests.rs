use super::*;
use crate::land::world::Map;
use std::time::Instant;

/// Draws each castle from above into $PLANS (one ppm per castle, 1 pixel a metre) and proves that every way hangs together.
#[test]
fn castle_plans() {
    let dir = std::env::var("PLANS").ok();
    let mut wrong = vec![];
    for race in 0..3u32 {
        let t0 = Instant::now();
        let m = Map::of("L03", 3, [race; 2]);
        let built = t0.elapsed().as_millis();
        let t = &m.terrain;
        let c = &t.works.castles[0];
        let t0 = Instant::now();
        let f = t.flow_field(c.flag, f32::MAX);
        let flow = t0.elapsed().as_micros();
        if let Some(dir) = &dir {
            const N: usize = 880;
            let mut img = Vec::with_capacity(N * N * 3);
            for j in 0..N {
                for i in 0..N {
                    let q = world(c.centre, c.turn, 440.0 - i as f32, 440.0 - j as f32);
                    let k = t.cell(q.0, q.1);
                    let y = t.height(q.0, q.1);
                    let l = (((y - c.level) * 2.6 + 90.0) as i32).clamp(30, 230);
                    let s = t.works.site(k);
                    let street = t.works.streets.iter().any(|s| Strip { a: s.a, b: s.b, y: (0.0, 0.0), w: 0.0, thick: 0.0 }.near(q.0, q.1).0 < s.w);
                    let mut p = if street { [200, 180, 140] } else { [l * 7 / 10, l, l * 6 / 10] };
                    if t.blocked[k] && !t.built[k] { p = [90, 70, 60] }
                    if let Some(s) = s {
                        let near = |d: u32| t.works.decks[d as usize].strips.iter().find(|s| s.near(q.0, q.1).0 < s.w);
                        if s.block != NONE && t.works.blocks[s.block as usize].covers(q.0, q.1) { p = [170, 60, 50] }
                        if s.deck != NONE { if let Some(w) = near(s.deck) { p = if w.thick > 0.0 { [40, 40, 50] } else { [150, 110, 60] } } }
                        if s.ramp != NONE && t.works.ramps[s.ramp as usize].height(q.0, q.1).is_some() { p = [240, 220, 60] }
                        if s.gate != NONE && s.block == NONE { p = [40, 220, 240] }
                    }
                    if c.posts.iter().any(|o| o.mage && (o.at.0 - q.0).hypot(o.at.1 - q.1) < 1.5) { p = [255, 0, 255] }
                    if t.works.places.iter().any(|o| o.kind != 9 && (o.x - q.0).hypot(o.z - q.1) < 1.2) { p = [40, 90, 255] }
                    if (c.flag.0 - q.0).hypot(c.flag.1 - q.1) < 4.0 { p = [255, 255, 255] }
                    img.extend(p.map(|v| v as u8));
                }
            }
            std::fs::write(format!("{dir}/plan_{race}.ppm"), [format!("P6 {N} {N} 255\n").into_bytes(), img].concat()).unwrap();
        }
        let mut kinds = [0; 10];
        t.works.places.iter().for_each(|p| kinds[p.kind as usize] += 1);
        let lost = c.posts.iter().filter(|p| t.works.decks[p.deck as usize].ring == NONE).count();
        let (all, on) = (t.works.decks.len(), t.works.decks.iter().filter(|d| d.ring != NONE).count());
        let mut count: std::collections::BTreeMap<&str, usize> = Default::default();
        t.works.pieces.iter().for_each(|p| *count.entry(p.id).or_default() += 1);
        println!("race {race}: map {built} ms, one way {flow} us, {} pieces, {} posts ({} for mages, {lost} lost), {} stairs, {on} of {all} floors joined, {} gates, places {kinds:?}", t.works.pieces.len(), c.posts.len(), c.posts.iter().filter(|p| p.mage).count(), c.ramps.len(), t.works.gates.len());
        println!("   {count:?}");
        let mut bad = vec![];
        for r in &c.ramps {
            let r = &t.works.ramps[*r as usize];
            for side in [-1.7, 0.0, 1.7] {
                let mut y = r.base;
                for i in 0..=((r.run() + 6.0) * 2.0) as i32 {
                    let q = world(r.at, r.turn, -r.run() - 3.0 + i as f32 * 0.5, LANE + side);
                    if !t.passable(q.0, q.1, y, false, &[]) { bad.push(format!("stairs at {:?} blocked {} m from the foot, lane {side}", local(c.centre, c.turn, r.at.0, r.at.1), i as f32 * 0.5 - 3.0)); break }
                    y = t.floor(q.0, q.1, y + 0.6);
                }
            }
            if f.ground[r.entry as usize] == 0 || r.exit == NONE { let q = local(c.centre, c.turn, r.at.0, r.at.1); bad.push(format!("stairs at {q:?} exit {}", r.exit)); }
        }
        for g in &t.works.gates {
            let q = local(c.centre, c.turn, g.pos[0], g.pos[2]);
            for d in [-12.0, 0.0, 20.0] { let p = (g.pos[0] + g.out.0 * d, g.pos[2] + g.out.1 * d); if f.ground[t.cell(p.0, p.1)] == 0 { bad.push(format!("gate at {q:?} closed {d} m out")); } }
        }
        for d in t.works.decks.iter().filter(|d| d.ring == NONE).take(12) { bad.push(format!("floor at {:?} y {}", local(c.centre, c.turn, d.at.0, d.at.1), d.y - c.level)); }
        wrong.extend(bad.iter().map(|b| format!("race {race}: {b}")));
        if !(c.ramps.len() >= 12 && c.posts.len() > 300 && lost == 0 && kinds.iter().sum::<i32>() >= 80 && kinds.iter().all(|k| *k > 0)) { wrong.push(format!("race {race} lacks something")); }
    }
    assert!(wrong.is_empty(), "{wrong:#?}");
}

/// The quick search of ways gives what the plain one does, for men, riders and beasts, on open land, in castles and with tolls at the gates.
#[test]
fn quick_ways_are_the_plain_ways() {
    let mut spent = [0.0f32; 2];
    for (id, race) in [("L01", 0), ("L03", 1), ("L04", 2)] {
        let m = Map::of(id, 3, [race; 2]);
        let mut t = m.terrain.clone();
        for tolls in [false, true] {
            if tolls { t.works.tolls = (0..t.works.gates.len() as u32).map(|k| 300 + 40 * k).collect(); }
            for class in [Climber::Man, Climber::Horse, Climber::Beast] {
                for (goal, most) in [(m.flags[0], f32::MAX), (m.bases[1], f32::MAX), (*m.flags.last().unwrap(), 400.0)] {
                    let a = std::time::Instant::now();
                    let quick = t.flow_for(class, goal, most);
                    let b = std::time::Instant::now();
                    let plain = t.flow_plain(class, goal, most);
                    spent = [spent[0] + (b - a).as_secs_f32(), spent[1] + b.elapsed().as_secs_f32()];
                    assert!(quick.ground == plain.ground && quick.deck == plain.deck, "{id} race {race} to {goal:?}");
                }
            }
        }
    }
    println!("quick {:.2} s, plain {:.2} s", spent[0], spent[1]);
}
