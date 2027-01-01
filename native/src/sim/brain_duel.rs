//! The new mind against the old commander: equal armies, both sides, and why one wins.
//! DUEL_SET=fit|check|third|quick|big|cup, DUEL_PAIR="thalassar malachar", DUEL_SECONDS, DUEL_MEN, DUEL_JOBS.
use super::*;
use crate::land::world::Map;

/// Of each mind (new, old), summed over samples: flags, men fighting, walking, standing, own share of the men around a fighter.
#[derive(Default, Clone, Copy)]
struct Look {
    flags: f32,
    fight: f32,
    walk: f32,
    idle: f32,
    odds: f32,
    kills: f32,
}

fn sample(s: &Sim, new: usize, look: &mut [Look; 2]) {
    let mut near = std::collections::HashMap::<(i32, i32), [f32; 2]>::new();
    let cell = |u: &Unit| ((u.pos[0] / 25.0) as i32, (u.pos[2] / 25.0) as i32);
    let men = || s.units.iter().filter(|u| u.alive && u.team < 2 && !matches!(u.kind, PEASANT | WOMAN));
    men().for_each(|u| near.entry(cell(u)).or_default()[u.team as usize] += 1.0);
    for u in men() {
        let l = &mut look[(u.team as usize != new) as usize];
        if u.strike >= 0.0 || u.cooldown > 0.0 {
            let c = cell(u);
            let mut n = [0.0f32; 2];
            for (dx, dz) in (-1..=1).flat_map(|x| (-1..=1).map(move |z| (x, z))) {
                if let Some(v) = near.get(&(c.0 + dx, c.1 + dz)) {
                    n = [n[0] + v[0], n[1] + v[1]];
                }
            }
            l.fight += 1.0;
            l.odds += n[u.team as usize] / (n[0] + n[1]).max(1.0);
        } else if u.vel[0].hypot(u.vel[1]) > 0.3 {
            l.walk += 1.0;
        } else {
            l.idle += 1.0;
        }
    }
    for f in &s.game.as_ref().unwrap().flags {
        if f.owner >= 0 {
            look[(f.owner as usize != new) as usize].flags += 1.0;
        }
    }
}

#[test]
#[ignore]
fn duel() {
    let num = |k: &str, d: u32| std::env::var(k).ok().and_then(|v| v.parse().ok()).unwrap_or(d);
    let (seconds, army) = (num("DUEL_SECONDS", 420), num("DUEL_MEN", 200));
    let (maps, seeds): (&[&str], &[u32]) = match std::env::var("DUEL_SET").as_deref() {
        Ok("check") => (&["L01", "L02", "L07"], &[23, 29, 31, 37]),
        Ok("third") => (&["L04", "L08", "L09"], &[41, 43, 47, 53]),
        Ok("big") => (&["L04", "L08", "L09"], &[3, 7, 11, 19, 61, 67]),
        Ok("cup") => (&["L01", "L02", "L04", "L08", "L09"], &[101, 103, 107]),
        Ok("quick") => (&["L01", "L02"], &[3, 7, 11, 19, 61, 67, 71, 73, 79, 83, 89, 97]),
        _ => (&["L01", "L02", "L04"], &[3, 7, 11, 19]),
    };
    let mut games = vec![];
    for &map in maps {
        for (i, &seed) in seeds.iter().enumerate() {
            for new in [0usize, 1] {
                games.push((map, seed, i as u32 % 3, new));
            }
        }
    }
    let next = std::sync::atomic::AtomicUsize::new(0);
    let result = std::sync::Mutex::new((0, 0, [Look::default(); 2], vec![]));
    std::thread::scope(|scope| for _ in 0..num("DUEL_JOBS", 4) {
        scope.spawn(|| while let Some(&(map, seed, race, new)) = games.get(next.fetch_add(1, std::sync::atomic::Ordering::Relaxed)) {
            let m = Map::of(map, seed, [race; 2]);
            let mut s = Sim::new(m.terrain, m.bases);
            s.set_sides([race; 2], 1.0);
            s.hold(&m.owners);
            (s.mode, s.level) = (1, 3);
            s.rng = seed * 7919 + 1;
            s.lay_places(&m.flags);
            // MARSHAL="wave hold odds help enough back near mass grab": these habits over the old plans, against the old plans alone.
            // DUEL_PAIR="a b": two commanders of commanders.rs, the first one is "new".
            if let Ok(v) = std::env::var("DUEL_PAIR") {
                let (a, b) = v.split_once(' ').unwrap();
                assert!(s.set_commander(new, a) && s.set_commander(1 - new, b), "unknown commander in {v}");
            } else if let Ok(v) = std::env::var("MARSHAL") {
                let n: Vec<f32> = v.split_whitespace().map(|x| x.parse().unwrap()).collect();
                s.marshal[new] = Some(marshal::Habits { wave: n[0] as u32, hold: n[1], odds: n[2], help: n[3], enough: n[4], back: n[5], near: n[6], mass: n[7], grab: n.get(8).copied().unwrap_or(0.0) });
            } else {
                s.old_mind = [new != 0, new != 1];
            }
            s.start(&m.flags, [army; 2], &[0.27, 0.18, 0.15, 0.08, 0.10, 0.05, 0.03, 0.07, 0.02, 0.02, 0.005], [army as i32; 2], 400.0);
            s.settle_people();
            let mut look = [Look::default(); 2];
            let t0 = std::time::Instant::now();
            while s.tick < 30 * seconds && s.game.as_ref().unwrap().winner < 0 {
                s.step();
                s.events.clear();
                if s.tick % 60 == 0 {
                    sample(&s, new, &mut look);
                }
            }
            let ms = t0.elapsed().as_secs_f32() * 1000.0 / s.tick as f32;
            let g = s.game.as_ref().unwrap();
            // Undecided: by score, then by who has lost fewer.
            let lead = if g.winner >= 0 { if g.winner as usize == new { 1.0 } else { -1.0 } } else {
                let points = g.score[new] - g.score[1 - new];
                if points.abs() > 1.0 { points } else { s.kills[new] as f32 - s.kills[1 - new] as f32 }
            };
            let mut r = result.lock().unwrap();
            if lead > 0.0 { r.0 += 1 } else if lead < 0.0 { r.1 += 1 }
            for k in 0..2 {
                let (t, l) = (&mut r.2[k], look[k]);
                (t.flags, t.fight, t.walk, t.idle, t.odds) = (t.flags + l.flags, t.fight + l.fight, t.walk + l.walk, t.idle + l.idle, t.odds + l.odds);
                t.kills += s.kills[if k == 0 { new } else { 1 - new }] as f32;
            }
            r.3.push((map, seed, new, format!("{map} {seed} r{race} new{new}: {} {}s score {:.0}-{:.0} kills {}-{} ({ms:.2} ms)", if lead > 0.0 { "WON " } else { "lost" }, s.tick / 30, g.score[new], g.score[1 - new], s.kills[new], s.kills[1 - new])));
        });
    });
    let mut r = result.into_inner().unwrap();
    r.3.sort();
    r.3.iter().for_each(|g| println!("{}", g.3));
    let samples = |l: &Look| (l.fight + l.walk + l.idle).max(1.0);
    for (name, l, o) in [("new", r.2[0], r.2[1]), ("old", r.2[1], r.2[0])] {
        println!("{name}: kills/loss {:.2} flag-share {:.2} fight {:.0}% walk {:.0}% idle {:.0}% local-odds {:.2}", l.kills / o.kills.max(1.0), l.flags / (l.flags + o.flags).max(1.0), 100.0 * l.fight / samples(&l), 100.0 * l.walk / samples(&l), 100.0 * l.idle / samples(&l), l.odds / l.fight.max(1.0));
    }
    println!("RESULT new mind won {} lost {} of {}", r.0, r.1, games.len());
}
