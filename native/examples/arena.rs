//! Battles without a player and without a picture, as fast as they go, for scripts/balance.py.
//! Reads one JSON job per line from stdin, prints one JSON result per line (in the order they end). The numbers of
//! the game may be changed by NK_DIALS, see src/sim/dials.rs.
use nk_native::land::world::Map;
use nk_native::sim::{Sim, Tally, civil, dials};
use serde_json::{Value, json};
use std::io::{BufRead, Write};
use std::sync::atomic::{AtomicUsize, Ordering};

/// The usual army of battle.gd (MIX), U01 first.
const MIX: [f32; 21] = [0.28, 0.11, 0.16, 0.08, 0.10, 0.05, 0.03, 0.07, 0.025, 0.02, 0.002, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.07, 0.015, 0.0, 0.0];
const BEAST: usize = 10;

fn army(n: u32) -> Vec<u32> {
    let all: f32 = MIX.iter().sum();
    let mut c: Vec<u32> = MIX.iter().map(|m| (n as f32 * m / all).round() as u32).collect();
    c[BEAST] = c[BEAST].max((n >= 200) as u32);
    c
}

fn battle(job: &Value) -> Value {
    let num = |k: &str, d: u64| job[k].as_u64().unwrap_or(d);
    let races = [0, 1].map(|t| job["races"][t].as_u64().unwrap_or(0) as u32);
    let mode = num("mode", 2) as u8;
    let m = Map::of(job["map"].as_str().unwrap_or("L01"), num("seed", 7) as u32, races);
    let mut s = Sim::new(m.terrain, m.bases);
    // Led as in the game: by the commander that is chosen there by default, or by COMMANDER.
    let leader = std::env::var("COMMANDER").unwrap_or_else(|_| "thalassar2".into());
    (0..2).for_each(|t| assert!(s.set_commander(t, &leader), "no commander {leader}"));
    s.hold(&m.owners);
    s.lay_places(&m.flags);
    s.set_sides(races, 1.0);
    (s.level, s.mode) = (num("level", 3) as u8, mode);
    let n = num("army", 300) as u32;
    let mut counts = [0, 1].map(|t| match job["counts"][t].as_array() {
        Some(c) => c.iter().map(|v| v.as_u64().unwrap_or(0) as u32).collect(),
        None => army(n),
    });
    let mut pool = [if mode == 2 { 0 } else { num("pool", n as u64 / 2) as i32 }; 2];
    // Sieges as battle.gd sets them up: lives instead of a clock, the attacker has twice as many.
    if matches!(mode, 4 | 5) {
        let lives = num("lives", 2 * n as u64) as u32;
        for t in 0..2 {
            let have: u32 = counts[t].iter().sum();
            counts[t] = counts[t].iter().map(|k| if *k > 0 { (k * (lives / 2) / have).max(1) } else { 0 }).collect();
            let keeper = t == (mode == 5) as usize;
            pool[t] = (lives * if keeper { 1 } else { 2 }) as i32 - counts[t].iter().sum::<u32>() as i32;
        }
    }
    let start = [0, 1].map(|t| (counts[t].iter().sum::<u32>() as i32 + pool[t]) as f32);
    let limit = if mode < 2 { num("limit", 500) as f32 } else { start[0].max(start[1]) };
    s.start_counts(&m.flags, counts.clone(), pool, limit);
    s.settle_people();
    s.tally = Some(Box::<Tally>::default());
    let walls = s.walls.clone();
    let keep = (s.terrain.works.castles.first().map(|c| (c.centre, c.half)), m.owners.first().copied());
    let early = job["early"].as_bool().unwrap_or(true);
    let (mut storm, mut left, end) = (None, start, 30 * num("seconds", 900) as u32);
    let mut clear = -1;
    while s.tick < end && s.game.as_ref().unwrap().winner < 0 && clear < 0 {
        s.step();
        s.events.clear();
        if s.tick % 30 != 0 {
            continue;
        }
        left = [0, 1].map(|t| s.game.as_ref().unwrap().pool[t].max(0) as f32 + s.units.iter().filter(|u| u.alive && u.team as usize == t && !civil(u)).count() as f32);
        if let (None, (Some((centre, half)), Some(owner))) = (storm, keep) {
            if s.units.iter().any(|u| u.alive && u.team != owner && !civil(u) && (u.pos[0] - centre.0).abs().max((u.pos[2] - centre.1).abs()) < half * 0.75) {
                storm = Some(s.tick as f32 / 1800.0);
            }
        }
        // Nothing turns a battle where one side has next to nothing and the other many times more.
        for t in 0..2 {
            if early && left[t] < start[t] * 0.07 && left[1 - t] > left[t] * 5.0 {
                clear = 1 - t as i32;
            }
        }
    }
    let g = s.game.as_ref().unwrap();
    let t = s.tally.as_ref().unwrap();
    json!({
        "id": job["id"], "winner": if g.winner >= 0 { g.winner as i32 } else { clear }, "minutes": s.tick as f32 / 1800.0,
        "lost": [s.kills[1], s.kills[0]], "left": [left[0] / start[0], left[1] / start[1]],
        "flags": ([0, 1].map(|k| g.flags.iter().filter(|f| f.owner == k).count() as f32 / g.flags.len().max(1) as f32)),
        "men": counts, "harm": t.harm, "kills": t.kills,
        "walls": walls.iter().zip(&s.walls).filter(|(a, b)| **a > 0.0 && **b <= 0.0).count(), "storm": storm,
    })
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let cores = std::thread::available_parallelism().map_or(4, |n| n.get());
    let threads = args.iter().position(|a| a == "--threads").and_then(|i| args.get(i + 1)?.parse().ok()).unwrap_or(cores.saturating_sub(2).max(1));
    dials::set_solo();
    let jobs: Vec<Value> = std::io::stdin().lock().lines().map(|l| l.unwrap()).filter(|l| !l.trim().is_empty()).map(|l| serde_json::from_str(&l).expect("a job is one JSON line")).collect();
    let next = AtomicUsize::new(0);
    std::thread::scope(|s| {
        for _ in 0..threads.min(jobs.len()) {
            s.spawn(|| {
                while let Some(job) = jobs.get(next.fetch_add(1, Ordering::Relaxed)) {
                    let r = battle(job);
                    let mut out = std::io::stdout().lock();
                    writeln!(out, "{r}").and_then(|_| out.flush()).unwrap();
                }
            });
        }
    });
}
