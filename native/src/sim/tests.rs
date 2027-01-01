//! Tests of whole battles.
use super::*;
use crate::land::world::NEIGHBOURS;

fn battle(n: usize) -> Sim {
    let mut s = Sim::new(Terrain::generate(2048.0, 7), [(1100.0, 1024.0), (1220.0, 1024.0)]);
    for i in 0..n {
        let b = s.base[i % 2];
        s.spawn((i % 2) as u8, [0, 1, 2, 4][i / 2 % 4], b.0, b.1, 30.0);
    }
    s
}

#[test]
fn hits_stagger_and_heavy_hits_knock_down() {
    let mut s = battle(2);
    let front = |s: &Sim| [s.units[0].pos[0] + s.units[0].yaw.sin(), 0.0, s.units[0].pos[2] + s.units[0].yaw.cos()];
    while s.units[0].poise <= 0.0 {
        s.units[0].hp = 100.0;
        let p = front(&s);
        s.hurt(0, 10.0, Some(p), NONE); // may be blocked
    }
    assert!((ANIM_HIT..ANIM_KNOCKDOWN).contains(&s.units[0].anim));
    s.units[0].poise = 0.0;
    s.units[0].hp = 100.0;
    s.hurt(0, 80.0, None, NONE);
    assert_eq!(s.units[0].anim, ANIM_KNOCKDOWN);
    s.hurt(0, 80.0, None, NONE);
    assert_eq!(s.units[0].anim, ANIM_DEATH + 2);
}

#[test]
fn blows_drive_men_back() {
    let mut s = battle(1);
    for (damage, least, most) in [(20.0, 0.5, 1.2), (70.0, 1.6, 3.0)] {
        let u = &mut s.units[0];
        (u.poise, u.stun, u.hp, u.shove, u.vel) = (0.0, 0.0, 1000.0, [0.0; 2], [0.0; 2]);
        let (from, yaw) = (u.pos, u.yaw);
        // From behind, so that it cannot be blocked.
        s.hurt(0, damage, Some([from[0] - yaw.sin(), 0.0, from[2] - yaw.cos()]), NONE);
        for _ in 0..(STAGGER_TIME / DT) as usize {
            s.step();
        }
        let to = s.units[0].pos;
        let moved = (to[0] - from[0]) * yaw.sin() + (to[2] - from[2]) * yaw.cos();
        assert!(moved > least && moved < most, "{damage} damage moved him {moved} m");
    }
}

fn conquest(army: u32, pool: i32, limit: f32) -> Sim {
    let m = crate::land::world::Map::load("L01", 3);
    let mut s = Sim::new(m.terrain, m.bases);
    s.start(&m.flags, [army; 2], &[0.35, 0.25, 0.25, 0.0, 0.15], [pool; 2], limit);
    s
}

#[test]
fn conquest_is_won_by_score() {
    let mut s = conquest(100, 1000, 60.0);
    for _ in 0..30 * 60 * 8 {
        s.step();
        s.events.clear();
        if s.game.as_ref().unwrap().winner >= 0 {
            break;
        }
    }
    let m = s.game.as_ref().unwrap();
    assert!(m.winner >= 0 && m.by_score, "score {:?} kills {:?}", m.score, s.kills);
    assert!(s.kills[0] > 10 && s.kills[1] > 10, "both sides fight: {:?}", s.kills);
}

#[test]
fn conquest_is_won_by_empty_pool() {
    let mut s = conquest(60, 20, 1e9);
    for _ in 0..30 * 60 * 15 {
        s.step();
        s.events.clear();
        if s.game.as_ref().unwrap().winner >= 0 {
            break;
        }
    }
    let m = s.game.as_ref().unwrap();
    assert!(m.winner >= 0 && !m.by_score, "alive {} pool {:?}", s.alive(), m.pool);
}

/// Armies find each other in the darkest night too, and fight to an end in a comparable time.
#[test]
fn a_night_battle_ends() {
    let time = |dark: f32, sight: f32| {
        let mut s = conquest(60, 20, 1e9);
        s.set_dark(dark);
        s.set_sight(sight);
        for _ in 0..30 * 60 * 30 {
            s.step();
            s.events.clear();
            if s.game.as_ref().unwrap().winner >= 0 {
                break;
            }
        }
        assert!(s.game.as_ref().unwrap().winner >= 0, "no end at dark {dark}");
        s.tick / 30
    };
    let (day, night) = (time(0.0, 1.0), time(1.0, 0.12)); // black night in the thickest fog
    println!("day {day} s, night {night} s");
    assert!(night < day * 2, "day {day} s, night {night} s");
}

/// Many small fights to the last man on every open map: none may end in a stand-off.
#[test]
fn no_stand_offs() {
    // The way through three gates of a great castle takes a few men up to 20 minutes.
    const LONG: u32 = 30 * 60 * 20;
    let run = |map: &'static str, seed: u32| {
        let m = crate::land::world::Map::load(map, seed);
        let mut s = Sim::new(m.terrain, m.bases);
        s.hold(&m.owners);
        // Every second time with a captain on each side.
        s.start(&m.flags, [30, 30], &[1.0, 1.0, 1.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, if seed % 2 == 0 { 0.13 } else { 0.0 }], [10, 10], 1e9);
        let mut old = vec![];
        for t in 0..LONG {
            s.step();
            s.events.clear();
            if s.game.as_ref().unwrap().winner >= 0 {
                return None;
            }
            if t == LONG - 300 {
                old = s.units.iter().map(|u| u.pos).collect();
            }
        }
        let g = s.game.as_ref().unwrap();
        // Slow, but men still fall: that is a battle. Longer than the rule for runaways allows, nobody: a stand-off.
        if s.tick - g.blood.1 < 30 * 180 {
            return None;
        }
        let left: Vec<_> = s.units.iter().enumerate().filter(|(_, u)| u.alive).map(|(i, u)| {
            let goal = g.squads[u.squad as usize].goal;
            let f = &g.flags[goal];
            (u.team, u.kind, [u.pos[0] as i32, u.pos[2] as i32], goal, (f.pos.0 - u.pos[0]).hypot(f.pos.1 - u.pos[2]) as i32, (u.pos[0] - old[i][0]).hypot(u.pos[2] - old[i][2]) as i32, f.flow.ground[s.terrain.cell(u.pos[0], u.pos[2])], u.pos[1] as i32, u.deck as i32, u.post as i32, u.hunt as i32, s.terrain.is_blocked(u.pos[0], u.pos[2]))
        }).collect();
        Some(format!("{map} seed {seed} at {} s, last blood {:?}, lives {:?}, flags {:?}\n   team, kind, place, goal, metres to it, moved in 10 s, flow, height, deck, post, hunt, blocked: {left:?}", s.tick / 30, g.blood, g.pool, g.flags.iter().map(|f| f.owner).collect::<Vec<_>>()))
    };
    let jobs: Vec<_> = ["L01", "L02", "L03", "L03D"].into_iter().flat_map(|m| (1..=8).map(move |s| (m, s))).collect();
    let bad: Vec<String> = std::thread::scope(|t| {
        let hands: Vec<_> = (0..8).map(|k| {
            let mine: Vec<_> = jobs.iter().copied().skip(k).step_by(8).collect();
            t.spawn(move || mine.into_iter().filter_map(|(m, s)| run(m, s)).collect::<Vec<_>>())
        }).collect();
        hands.into_iter().flat_map(|h| h.join().unwrap()).collect()
    });
    assert!(bad.is_empty(), "{} of {} stand-offs\n{}", bad.len(), jobs.len(), bad.join("\n"));
}

fn siege(id: &str, army: u32) -> Sim {
    besiege(id, army, 0)
}

fn besiege(id: &str, army: u32, race: u32) -> Sim {
    let m = crate::land::world::Map::of(id, 5, [race; 2]);
    let mut s = Sim::new(m.terrain, m.bases);
    s.hold(&m.owners);
    let mut pool = [400; 2];
    if m.owners.len() == 1 {
        pool[1 - m.owners[0] as usize] = 700;
    }
    s.start(&m.flags, [army; 2], &[0.35, 0.2, 0.3, 0.0, 0.15], pool, 1e9);
    s
}

#[test]
fn archers_man_the_walls_and_gates_fall() {
    std::thread::scope(|t| ["L03", "L03D", "L04"].map(|id| t.spawn(move || walls_and_gates(id, 0))).map(|h| h.join().unwrap()));
}

#[test]
fn archers_man_the_walls_of_the_elves() {
    std::thread::scope(|t| ["L03", "L04"].map(|id| t.spawn(move || walls_and_gates(id, 1))).map(|h| h.join().unwrap()));
}

#[test]
fn archers_man_the_walls_of_the_dead() {
    std::thread::scope(|t| ["L03", "L03D"].map(|id| t.spawn(move || walls_and_gates(id, 2))).map(|h| h.join().unwrap()));
}

fn walls_and_gates(id: &str, race: u32) {
    {
        let mut s = besiege(id, 150, race);
        let (mut manned, mut broken, mut taken) = (0, None, None);
        for t in 0..30 * 60 * 14 {
            s.step();
            s.events.clear();
            manned = manned.max(s.units.iter().filter(|u| u.alive && u.post != NONE && u.deck != NONE).count());
            if broken.is_none() && (s.gates.iter().any(|g| g.hp == 0.0) || s.walls.iter().any(|w| *w <= 0.0)) {
                broken = Some(t / 30);
            }
            let c = &s.terrain.works.castles[0];
            if taken.is_none() && s.game.as_ref().unwrap().flags.iter().any(|f| f.pos == c.flag && f.owner == 1 - s.owners[0] as i8) {
                taken = Some(t / 30);
            }
            // All seen that is asked for below. Two kingdoms need not break in, there ten minutes of war must do.
            if manned >= 12 && (broken.is_some() && taken.is_some() || id == "L04" && t > 30 * 600) { break; }
        }
        println!("{id} race {race}: {manned} archers on the walls, first way in after {broken:?} s, gates {:?}, walls broken {}, castle taken after {taken:?} s, kills {:?}, pool {:?}", s.gates.iter().map(|g| g.hp as i32).collect::<Vec<_>>(), s.walls.iter().filter(|w| **w <= 0.0).count(), s.kills, s.game.as_ref().unwrap().pool);
        assert!(manned >= 12 && (id == "L04" || broken.is_some()), "{id}: {manned} {broken:?}");
    }
}

#[test]
fn ghost_horse_is_fast_and_stays_until_dismissed() {
    let m = crate::land::world::Map::load("L01", 3);
    let mut s = Sim::new(m.terrain, m.bases);
    assert!(s.enter(4, 0));
    let id = s.player.id as usize;
    let mut run = |horse: bool| {
        let from = s.units[id].pos;
        s.player.input = Input { walk: [1.0, 0.0], yaw: std::f32::consts::FRAC_PI_2, run: true, horse, ..Default::default() };
        for _ in 0..90 {
            s.step();
        }
        s.units[id].pos[0] - from[0]
    };
    let (foot, horse) = (run(false), run(true));
    assert!(horse > foot * 2.0, "{foot} m on foot, {horse} m on the horse");
    for _ in 0..30 * 90 {
        s.player.input.walk = [0.0; 2];
        s.step();
    }
    assert!(s.player.horse);
    for on in [false, true, false] {
        s.player.input.horse = true;
        s.step();
        assert!(s.player.horse == on);
    }
}

#[test]
fn a_saved_battle_goes_on_the_same() {
    for id in ["L01", "L03D"] {
        let mut a = siege(id, 150);
        assert!(a.enter(2, 0));
        for _ in 0..30 * 60 {
            a.step();
        }
        a.player.input = Input::default();
        let text = a.save();
        let m = crate::land::world::Map::load(id, 5);
        let mut b = Sim::new(m.terrain, m.bases);
        b.hold(&m.owners);
        assert!(!b.restore("{}", &m.flags) && !b.restore(&text[..text.len() / 2], &m.flags));
        assert!(b.restore(&text, &m.flags), "{id}");
        assert!(b.save() == text, "{id}: not the same battle");
        for _ in 0..30 * 60 {
            a.step();
            b.step();
        }
        assert!(a.save() == b.save(), "{id}: goes on differently");
        println!("{id}: {} kB for {} soldiers", text.len() / 1024, a.units.len());
        // On another land it still loads and runs.
        let m = crate::land::world::Map::load(id, 6);
        let mut c = Sim::new(m.terrain, m.bases);
        c.hold(&m.owners);
        assert!(c.restore(&text, &m.flags));
        for _ in 0..30 * 20 {
            c.step();
        }
    }
}

#[test]
fn wounds_close_at_rest() {
    let m = crate::land::world::Map::load("L01", 3);
    let mut s = Sim::new(m.terrain, m.bases);
    assert!(s.enter(4, 0));
    let id = s.player.id as usize;
    let full = s.units[id].hp;
    let wait = |s: &mut Sim, seconds: f32, walk: f32| {
        let hp = s.units[id].hp;
        for _ in 0..(seconds / DT) as usize {
            s.player.input.walk = [walk, 0.0];
            s.step();
        }
        s.units[id].hp - hp
    };
    s.hurt(id, 150.0, None, NONE);
    assert_eq!(wait(&mut s, REST - 0.5, 0.0), 0.0);
    assert!(wait(&mut s, 3.0, 0.0) > full * 0.1);
    assert_eq!(wait(&mut s, 6.0, 1.0), 0.0, "not while walking");
    s.hurt(id, 1.0, None, NONE);
    assert_eq!(wait(&mut s, 3.0, 0.0), 0.0, "a wound starts the wait again");
    wait(&mut s, 30.0, 0.0);
    assert_eq!(s.units[id].hp, full);
}

#[test]
fn player_climbs_the_wall_and_jumps_down() {
    for race in 0..3 {
        climbs(race);
    }
}

fn climbs(race: u32) {
    let m = crate::land::world::Map::of("L03D", 5, [race; 2]);
    let mut s = Sim::new(m.terrain, m.bases);
    s.hold(&m.owners);
    assert!(s.enter(2, 0));
    let id = s.player.id as usize;
    for r in 0..s.terrain.works.ramps.len() {
        let ramp = s.terrain.works.ramps[r].clone();
        let y = s.terrain.height(ramp.foot.0, ramp.foot.1);
        s.units[id].pos = [ramp.foot.0, y, ramp.foot.1];
        s.units[id].hp = 80.0;
        for _ in 0..30 * 12 {
            match ramp.lead(&s.units[id].pos, true) {
                Some(v) => s.player.input.walk = v,
                None => break,
            }
            s.step();
        }
        assert!(s.units[id].deck != NONE && s.units[id].pos[1] > y + 5.5, "race {race} stairs {r}: stuck at {:?}, foot {y} {:?}", s.units[id].pos, ramp.foot);
    }
    // Off the inner edge: he falls six metres and takes no harm.
    let c = s.terrain.works.castles[0].centre;
    if race == 1 {
        // The last stairs lead to a bridge; from the first ones on the wall it is a jump.
        let ramp = s.terrain.works.ramps[0].clone();
        let at = s.terrain.works.decks[ramp.exit as usize].at;
        s.units[id].pos = [at.0, s.terrain.works.decks[ramp.exit as usize].y, at.1];
    }
    for _ in 0..60 {
        let p = s.units[id].pos;
        let (dx, dz) = (c.0 - p[0], c.1 - p[2]);
        s.player.input.walk = if dx.abs() > dz.abs() { [dx.signum(), 0.0] } else { [0.0, dz.signum()] };
        s.step();
    }
    assert!(s.units[id].deck == NONE && s.units[id].hp > 79.0 && s.units[id].alive, "race {race}: {:?} hp {}", s.units[id].pos, s.units[id].hp);
}

#[test]
fn hero_uses_all_his_arms() {
    for item in 0..4u8 {
        let m = crate::land::world::Map::load("L01", 3);
        let mut s = Sim::new(m.terrain, m.bases);
        assert!(s.enter(HERO, 0));
        let [x, y, z] = s.units[s.player.id as usize].pos;
        let foes: Vec<usize> = (0..6).map(|k| {
            let id = s.spawn(1, 0, x, z, 0.0) as usize;
            s.units[id].pos = [x - 1.5 + 0.6 * k as f32, y, z + if item % 2 == 0 { 2.0 } else { 9.0 }];
            s.units[id].prev = s.units[id].pos;
            id
        }).collect();
        s.take(item);
        s.player.input.yaw = 0.0;
        s.player.input.pitch = -0.08;
        s.player.wait = [0.0; 4];
        s.units[s.player.id as usize].cooldown = 0.0;
        s.player.input.attack = 1.0;
        for _ in 0..40 {
            s.step();
        }
        let hurt = foes.iter().filter(|f| s.units[**f].hp < 100.0).count();
        assert!(hurt >= [1, 1, 5, 5][item as usize], "arm {item}: {hurt} hurt");
    }
}

#[test]
fn player_walks_blocks_strikes_and_dies() {
    let m = crate::land::world::Map::load("L01", 3);
    let mut s = Sim::new(m.terrain, m.bases);
    assert!(s.enter(0, 0));
    let id = s.player.id as usize;
    let from = s.units[id].pos;
    s.player.input.walk = [1.0, 0.0];
    for _ in 0..30 {
        s.step();
    }
    assert!(s.units[id].pos[0] - from[0] > 3.0);
    s.player.input = Input::default(); // faces +Z
    let foe = s.spawn(1, 0, 0.0, 0.0, 0.0) as usize;
    let place = |s: &mut Sim, foe: usize| {
        let p = s.units[id].pos;
        s.units[foe].pos = [p[0], p[1], p[2] + 1.5];
        s.units[foe].cooldown = 9.0;
    };
    for _ in 0..4 {
        place(&mut s, foe);
        s.player.input.attack = 1.0;
        for _ in 0..30 {
            s.step();
        }
    }
    assert!(!s.units[foe].alive && s.player.kills == 1);
    let ahead = [s.units[id].pos[0], 0.0, s.units[id].pos[2] + 1.0];
    s.player.input.block = true;
    let hp = s.units[id].hp;
    s.hurt(id, 50.0, Some(ahead), NONE);
    assert!(hp - s.units[id].hp < 12.0, "a block saves most of the blow");
    s.player.input.block = false;
    s.hurt(id, 900.0, Some(ahead), NONE);
    assert!(s.player.id == NONE && s.player.deaths == 1);
}

#[test]
fn same_seed_same_map() {
    assert!(Terrain::generate(512.0, 3).h == Terrain::generate(512.0, 3).h);
    assert!(Terrain::generate(512.0, 3).h != Terrain::generate(512.0, 4).h);
}

#[test]
fn flow_field_leads_to_goal() {
    let t = Terrain::generate(2048.0, 7);
    let f = t.flow_field((1220.0, 1024.0), f32::MAX).ground;
    let (mut x, mut z) = (400.0f32, 1024.0f32); // other side of the river
    for _ in 0..5000 {
        let k = f[t.cell(x, z)];
        if k == 0 {
            break;
        }
        let (dx, dz) = NEIGHBOURS[k as usize - 1];
        x += dx as f32 * 4.0;
        z += dz as f32 * 4.0;
        assert!(!t.is_blocked(x, z));
    }
    assert!((x - 1220.0).hypot(z - 1024.0) < 8.0, "ended at {x} {z}");
}

#[test]
fn battle_has_a_winner_and_no_bad_numbers() {
    let mut s = battle(200);
    for _ in 0..30 * 240 {
        s.step();
    }
    assert!(s.units.iter().all(|u| u.pos.iter().all(|v| v.is_finite())));
    let a = s.units.iter().filter(|u| u.alive && u.team == 0).count();
    let b = s.units.iter().filter(|u| u.alive && u.team == 1).count();
    assert!(a == 0 || b == 0, "still {a} v {b}");
    assert_eq!(s.kills[0] + s.kills[1] + (a + b) as u32, 200);
}

#[test]
fn reinforcements_keep_the_army_size() {
    let mut s = battle(1000);
    s.reinforce = true;
    for _ in 0..30 * 60 {
        s.step();
    }
    assert_eq!(s.alive(), 1000);
    assert!(s.kills[0] > 20 && s.kills[1] > 20, "{:?}", s.kills);
}

/// Both sides alike on open land; returns men lost by each side and flags held at the end.
fn duel(id: &str, seed: u32, level: u8, mode: u8, seconds: u32) -> Sim {
    let m = crate::land::world::Map::of(id, seed, [0; 2]);
    let mut s = Sim::new(m.terrain, m.bases);
    s.hold(&m.owners);
    (s.level, s.mode) = (level, mode);
    let pool = if mode == 2 { [0; 2] } else { [400; 2] };
    s.start(&m.flags, [120, 120], &[0.36, 0.24, 0.22, 0.0, 0.18], pool, 500.0);
    for _ in 0..30 * seconds {
        s.step();
        if s.game.as_ref().unwrap().winner >= 0 {
            break;
        }
    }
    s
}

#[test]
fn harder_enemies_kill_more() {
    // Six lands for each level: single battles between equals differ by a third.
    let ratio = std::thread::scope(|t| {
        let hands: Vec<_> = [1, 3, 5].into_iter().map(|l| [11, 12, 13, 14, 15, 16].map(|seed| t.spawn(move || duel("L01", seed, l, 1, 240).kills))).collect();
        hands.into_iter().map(|h| {
            let k = h.into_iter().map(|h| h.join().unwrap()).fold([0, 0], |a, k| { eprintln!("  {k:?}"); [a[0] + k[0], a[1] + k[1]] });
            k[1] as f32 / k[0].max(1) as f32
        }).collect::<Vec<_>>()
    });
    let (easy, middle, hard) = (ratio[0], ratio[1], ratio[2]);
    eprintln!("ratio {ratio:?}");
    assert!(easy < 0.75 && easy < middle && middle < hard && hard > 1.2, "{easy} {middle} {hard}");
}

#[test]
fn every_mode_ends() {
    std::thread::scope(|t| {
        for (id, mode, seconds) in [("L01", 2, 900), ("L02", 2, 900), ("L01", 3, 301), ("L04", 6, 901)] {
            t.spawn(move || {
                let s = duel(id, 5, 3, mode, seconds);
                let m = s.game.as_ref().unwrap();
                eprintln!("mode {mode} {id}: winner {} after {:.0} s, kills {:?} pool {:?}", m.winner, s.tick as f32 * DT, s.kills, m.pool);
                if m.winner < 0 {
                    let v: Vec<_> = s.units.iter().filter(|u| u.alive).map(|u| (u.team, u.kind, u.pos[0] as i32, u.pos[2] as i32, if u.squad == NONE { 9 } else { m.squads[u.squad as usize].goal }, u.target)).collect();
                    eprintln!("{:?} fronts {:?} {v:?}", m.flags.iter().map(|f| (f.pos, f.owner)).collect::<Vec<_>>(), m.fronts.iter().map(|q| (q.stage, q.time, q.men)).collect::<Vec<_>>());
                }
                assert!(m.winner >= 0 || mode == 6, "mode {mode} on {id} has no end");
            });
        }
    });
}

/// Prints how the castle battles go when bots fight on both sides at the middle level: the numbers for the balance.
#[test]
#[ignore = "takes minutes"]
fn castles_are_hard_to_hold() {
    let (lives, seeds) = (240i32, [5, 6, 7, 8]);
    let wins: Vec<_> = std::thread::scope(|t| {
        let hands: Vec<_> = (0..3).flat_map(|race| seeds.map(|seed| (race, seed))).map(|(race, seed)| t.spawn(move || {
            let m = crate::land::world::Map::of("L03D", seed, [race, 0]);
            let mut s = Sim::new(m.terrain, m.bases);
            s.hold(&m.owners);
            (s.level, s.mode) = (3, 4);
            s.set_sides([race, 0], 1.0);
            let (half, mut fell) = (lives / 2, [0; 2]);
            let mut by = [[0; 18]; 2]; // who struck them down, inside and outside; 16: nobody, 17: one who is gone himself
            let mut kinds = [0; 18];
            s.start(&m.flags, [half as u32; 2], &[0.28, 0.11, 0.16, 0.08, 0.10, 0.05, 0.03, 0.07, 0.025, 0.02, 0.002, 0.0, 0.03, 0.0, 0.0, 0.0, 0.0, 0.07], [lives - half, 2 * lives - half], 500.0);
            while s.game.as_ref().unwrap().winner < 0 && s.tick < 30 * 1800 {
                s.step();
                for e in s.events.drain(..).filter(|e| e.what == What::Kill && e.b < 100.0) {
                    let c = &s.terrain.works.castles[0];
                    let out = ((e.pos[0] - c.centre.0).abs().max((e.pos[2] - c.centre.1).abs()) > c.half + 12.0) as usize;
                    fell[out] += 1;
                    by[out][if e.a < 0.0 { 16 } else { (e.a as usize).min(17) }] += 1;
                    kinds[(e.b as usize).min(17)] += 1;
                }
            }
            let g = s.game.as_ref().unwrap();
            println!("race {race} land {seed}: winner {} after {} min, by the keep {}, kills {:?}, reserve {:?}, defenders fallen inside and outside {fell:?} by {by:?} of {kinds:?}", g.winner, s.tick / 1800, g.by_score, s.kills, g.pool);
            (race, g.winner)
        })).collect();
        hands.into_iter().map(|h| h.join().unwrap()).collect()
    });
    println!("held by race: {:?}", [0, 1, 2].map(|r| wins.iter().filter(|w| **w == (r, 0)).count()));
}

#[test]
fn fire_clings_and_heads_are_soft() {
    let mut s = Sim::new(Terrain::generate(256.0, 3), [(60.0, 60.0), (200.0, 200.0)]);
    assert!(s.enter(HERO, 0));
    let p = s.units[s.player.id as usize].pos;
    let near = s.spawn(1, 5, p[0], p[2] + 30.0, 0.0) as usize;
    let at = s.units[near].pos;
    s.fine.rebuild(&s.units);
    s.burst(at, BLAST, 20.0, 0, s.player.id, Some([BURN, BURN_HARM]));
    let hp = s.units[near].hp;
    for _ in 0..90 {
        s.step();
    }
    assert!(s.units[near].burn > 0.0 && s.units[near].hp < hp - 18.0);
    let shot = |s: &mut Sim, y: f32| {
        let id = s.spawn(1, 10, p[0], p[2] + 30.0, 0.0) as usize;
        s.beasts = vec![id as u32];
        let (at, hp, by, k) = (s.units[id].pos, s.units[id].hp, s.player.id, DEFS[10].tall);
        let pos = [at[0], at[1] + y * k, at[2] - 1.2];
        s.fine.rebuild(&s.units);
        s.arrows = vec![Arrow { pos, prev: pos, vel: [0.0, 0.0, 40.0], team: 0, damage: 20.0, life: 2.0, by, ..Default::default() }];
        let t = s.terrain.clone();
        s.step_arrows(&t);
        let harm = hp - s.units[id].hp;
        s.units[id].alive = false;
        harm
    };
    let (body, head) = (shot(&mut s, 0.55), shot(&mut s, 0.92));
    assert!(body > 0.0 && (head / body - HEADSHOT).abs() < 0.1, "{body} {head}");
}

/// `n` of a kind against `m` of another on open ground; how many of each are left after a while.
fn skirmish(kind: u8, n: usize, other: u8, m: usize, seconds: u32) -> [usize; 2] {
    let mut s = Sim::new(Terrain::generate(512.0, 7), [(230.0, 256.0), (262.0, 256.0)]);
    for _ in 0..n { s.spawn(0, kind, 230.0, 256.0, 6.0); }
    for _ in 0..m { s.spawn(1, other, 262.0, 256.0, 6.0); }
    for _ in 0..seconds * 30 {
        s.step();
        assert!(s.units.iter().all(|u| u.pos.iter().all(|v| v.is_finite())));
    }
    [0, 1].map(|t| s.units.iter().filter(|u| u.alive && u.team == t).count())
}

#[test]
fn every_kind_fights() {
    let mut bad = vec![];
    for (kind, n) in [(3u8, 12usize), (5, 6), (6, 4), (7, 8), (8, 8), (9, 10), (10, 1)] {
        let left = skirmish(kind, n, 0, 12, 60);
        println!("kind {kind}: {n} against 12 swordsmen, left {left:?}");
        if left[1] > 9 { bad.push(kind); }
    }
    println!("12 spearmen against a beast: {:?}, 40: {:?}", skirmish(1, 12, 10, 1, 60), skirmish(1, 40, 10, 1, 90));
    println!("8 riders against 12 spearmen: {:?}", skirmish(7, 8, 1, 12, 60));
    assert!(bad.is_empty(), "harmless kinds: {bad:?}");
}

#[test]
fn ice_freezes_and_beasts_throw() {
    let mut s = Sim::new(Terrain::generate(512.0, 7), [(230.0, 256.0), (262.0, 256.0)]);
    s.spawn(0, ICE_MAGE, 250.0, 256.0, 0.1);
    let i = s.spawn(1, 0, 256.0, 256.0, 0.1) as usize;
    s.coarse.rebuild(&s.units, s.player.id);
    s.units[i].chill = -9.0;
    s.units[0].yaw = (s.units[i].pos[0] - s.units[0].pos[0]).atan2(s.units[i].pos[2] - s.units[0].pos[2]);
    let (u, def) = (s.units[0], DEFS[ICE_MAGE as usize]);
    s.chill(&u, 0, &def);
    let before = s.units[i].pos;
    s.units[i].shove = [0.0; 2];
    for _ in 0..60 { s.units[0].cooldown = 9.0; s.step(); }
    let v = s.units[i];
    assert!(dist2(&before, &v.pos) < 0.3, "frozen men stand still: {before:?} {:?} chill {} stun {} vel {:?} shove {:?} other {:?}", v.pos, v.chill, v.stun, v.vel, v.shove, s.units[0].pos);
    let b = s.spawn(0, BEAST, 256.0, 250.0, 0.1) as usize;
    s.units[b].yaw = 0.0;
    s.units[i].hp = 500.0;
    let from = s.units[i].pos;
    let (mut high, mut far) = (0.0f32, 0.0f32); // he runs back at once
    for _ in 0..120 { s.step(); high = high.max(s.units[i].pos[1] - from[1]); far = far.max(dist2(&from, &s.units[i].pos).sqrt()); }
    assert!(high > 0.8 && far > 3.0, "thrown {high} m up, {far} m away");
}

/// Men think on many threads, walls fall and ways are computed beside the battle: none of it may change how it goes.
#[test]
fn same_seed_same_battle() {
    // Once shared among the crew as in the game, once on one thread: nothing may depend on who is quicker.
    let run = |crewed: bool| {
        dials::CREWED.set(crewed);
        // The besiegers start close to the walls, so that men fight and fall within the two minutes.
        let mut m = crate::land::world::Map::of("L03", 5, [0; 2]);
        let foe = 1 - m.owners[0] as usize;
        let (c, half) = (m.terrain.works.castles[0].centre, m.terrain.works.castles[0].half);
        let b = m.bases[foe];
        let k = (half + 45.0) / (b.0 - c.0).hypot(b.1 - c.1);
        m.bases[foe] = (c.0 + (b.0 - c.0) * k, c.1 + (b.1 - c.1) * k);
        let mut pool = [400; 2];
        pool[foe] = 700;
        let mut s = Sim::new(m.terrain, m.bases);
        s.hold(&m.owners);
        s.start(&m.flags, [300; 2], &[0.35, 0.2, 0.3, 0.0, 0.15], pool, 1e9);
        assert!(s.enter(0, 0));
        s.player.input.walk = [0.5, 0.0];
        let k = (0..s.walls.len()).find(|k| siege::soft(s.terrain.works.pieces[*k].id)).unwrap();
        for t in 0..30 * 300 {
            if t == 300 { s.hurt_wall(k, 1e9); }
            s.step();
        }
        (s.kills, s.save())
    };
    let (a, b) = std::thread::scope(|t| [true, false].map(|c| t.spawn(move || run(c))).map(|h| h.join().unwrap())).into();
    assert!(a.0[0] + a.0[1] > 30, "{:?}", a.0);
    assert!(a == b, "{:?} {:?}", a.0, b.0);
}

/// `MEN=10000 cargo test --release huge -- --ignored --nocapture`: time of a tick without a picture.
#[test]
#[ignore]
fn huge() {
    let men: u32 = std::env::var("MEN").map_or(10000, |m| m.parse().unwrap());
    let m = crate::land::world::Map::of("L04", 5, [0, 2]);
    let mut s = Sim::new(m.terrain, m.bases);
    s.hold(&m.owners);
    s.mode = 6;
    s.start(&m.flags, [men / 2; 2], &[0.28, 0.18, 0.16, 0.08, 0.10, 0.05, 0.03, 0.07, 0.025, 0.02, 0.005, 0.0, 0.028], [9999; 2], 1e9);
    s.clash(2, 0.5);
    s.probe.on = true;
    let mut all = vec![];
    for t in 0..30 * 40 {
        let from = std::time::Instant::now();
        s.step();
        all.push((from.elapsed().as_secs_f32() * 1000.0, t));
        s.events.clear();
    }
    let n = all.len() as f32;
    println!("{men} men: {:.2} ms a tick, kills {:?}, alive {}", all.iter().map(|a| a.0).sum::<f32>() / n, s.kills, s.alive());
    probe::PARTS.iter().zip(s.probe.spent).for_each(|(p, t)| print!("{p} {:.2}  ", t * 1000.0 / n as f64));
    all.sort_by(|a, b| b.0.total_cmp(&a.0));
    println!("\nworst: {:?}", &all[..12]);
}

/// Water slows to a quarter, a cave has a roof to stand on, and hurt watchtowers stay hurt in a saved battle.
#[test]
fn the_wild_land_counts() {
    let mut s = {
        let m = crate::land::world::Map::load("L01", 7);
        let mut s = Sim::new(m.terrain, m.bases);
        s.start(&m.flags, [0; 2], &[1.0], [0; 2], 1e9);
        s
    };
    let t = s.terrain.clone();
    let cells = (0..t.n * t.n).map(|c| ((c % t.n) as f32 * 4.0 + 2.0, (c / t.n) as f32 * 4.0 + 2.0));
    let deep = cells.clone().find(|p| (-2..=2).all(|k| t.wading(p.0 + k as f32 * 2.0, p.1) && !t.is_blocked(p.0 + k as f32 * 2.0, p.1))).expect("water");
    let id = s.spawn(0, 0, deep.0, deep.1, 0.0) as usize;
    let mut u = s.units[id].clone();
    (u.pos, u.shove) = ([deep.0, t.height(deep.0, deep.1), deep.1], [0.0; 2]);
    slide(&mut u, &t, [4.0, 0.0], false, &[]);
    assert!((u.pos[0] - deep.0 - 4.0 * DT * WADE).abs() < 1e-3, "{}", u.pos[0] - deep.0);
    // On the hill over the cave, and below it.
    let v = &t.wild.caves[0];
    let (hill, low) = (t.hill(v.at.0, v.at.1), t.height(v.at.0, v.at.1));
    assert!(hill > low + 7.0, "{hill} {low}");
    assert_eq!(t.floor(v.at.0, v.at.1, hill), hill);
    assert_eq!(t.floor(v.at.0, v.at.1, low + 1.0), low);
    assert!(t.open_to(0, v.at.0, v.at.1, hill, false, &[]) && t.open_to(0, v.at.0, v.at.1, low, false, &[]));
    // A tower.
    let w = &t.wild.towers[0];
    t.strike_tower(&[w.at.0, w.y + 1.0, w.at.1], 3.0, 100.0, |_| false);
    let (hp, text, flags) = (t.tower_hp(), s.save(), s.game.as_ref().unwrap().flags.iter().map(|f| f.pos).collect::<Vec<_>>());
    let m = crate::land::world::Map::load("L01", 7);
    let mut o = Sim::new(m.terrain, m.bases);
    assert!(o.terrain.tower_hp() != hp && o.restore(&text, &flags) && o.terrain.tower_hp() == hp);
}

/// Beasts go by their own ways over slopes that stop men and riders.
#[test]
fn kinds_have_their_own_ways() {
    let m = crate::land::world::Map::load("L04", 7);
    let mut s = Sim::new(m.terrain, m.bases);
    let t0 = std::time::Instant::now();
    let mut counts = vec![0; 11];
    (counts[RIDER as usize], counts[10]) = (1, 1);
    s.start_counts(&m.flags, [counts, vec![]], [0; 2], 1e9);
    println!("ways of L04 took {} ms", t0.elapsed().as_millis());
    let open = |c: usize| s.kin[c].iter().map(|f| f.ground.iter().filter(|d| **d != 0).count()).min().unwrap();
    let man = s.game.as_ref().unwrap().flags[0].flow.ground.iter().filter(|d| **d != 0).count();
    println!("cells with a way: riders {}, men {man}, beasts {}", open(0), open(1));
    assert!(open(0) <= man && open(1) > man);
}

/// Two captains with their men against a few: they stay together on the march, and go on after his fall.
#[test]
fn captains_keep_their_groups_together() {
    let m = crate::land::world::Map::load("L01", 3);
    let mut s = Sim::new(m.terrain, m.bases);
    let mut own = vec![0u32; KINDS];
    (own[0], own[1], own[2], own[4], own[12]) = (30, 16, 20, 14, 2);
    s.start_counts(&m.flags, [own, vec![6]], [0, 0], 1e9);
    let with = |s: &Sim| {
        let g = s.game.as_ref().unwrap();
        let (mut near, mut all) = (0, 0);
        for u in s.units.iter().filter(|u| u.alive && u.team == 0 && u.squad != NONE && u.kind != 12) {
            if let Some(c) = (g.squads[u.squad as usize].lead as usize).checked_sub(1) {
                (near, all) = (near + (dist2(&u.pos, &s.units[c].pos) < 24.0 * 24.0) as u32, all + 1);
            }
        }
        (near, all)
    };
    let apart = |s: &Sim, squad: u32| {
        let men: Vec<_> = s.units.iter().filter(|u| u.alive && u.squad == squad && u.kind != 12).collect();
        men.iter().map(|a| men.iter().filter(|b| b.seed != a.seed).map(|b| dist2(&a.pos, &b.pos)).fold(f32::MAX, f32::min).sqrt()).sum::<f32>() / men.len() as f32
    };
    let from = s.units.iter().position(|u| u.kind == 12).unwrap();
    let at = s.units[from].pos;
    // On the march they go loosely, under arrows close together.
    let squad = s.units[from].squad;
    let (mut share, mut loose) = (0.0, 0.0);
    for t in 1..=30 * 40 {
        s.step();
        if t == 30 * 20 { loose = apart(&s, squad); }
        if t > 30 * 15 && t % 30 == 0 { let (n, all) = with(&s); share += n as f32 / all as f32 / 25.0; }
    }
    let gone = dist2(&at, &s.units[from].pos).sqrt();
    println!("with the captain {share:.2} of {}, he went {gone:.0} m", with(&s).1);
    assert!(share > 0.75 && gone > 40.0);
    for _ in 0..30 * 8 { s.alarm(squad); s.step(); }
    let close = apart(&s, squad);
    println!("apart {loose:.1} m, under arrows {close:.1} m");
    assert!(loose > 1.25 * close);
    s.hurt(from, 1e6, None, NONE);
    for _ in 0..20 { s.step(); }
    let q = &s.game.as_ref().unwrap().squads[squad as usize];
    assert!(q.lead == 0 && q.waver > s.tick, "they falter");
    for _ in 0..30 * 600 { s.step(); s.events.clear(); if s.game.as_ref().unwrap().winner >= 0 { break; } }
    assert_eq!(s.game.as_ref().unwrap().winner, 0);
}

#[test]
fn shields_stop_what_comes_from_the_front() {
    let mut s = battle(0);
    let i = s.spawn(0, 4, 256.0, 256.0, 0.1) as usize;
    let p = s.units[i].pos;
    let mut lost = |z: f32, y: f32| {
        (s.units[i].yaw, s.units[i].guard, s.units[i].hp) = (0.0, 1.0, 180.0);
        s.hurt(i, 40.0, Some([p[0], p[1] + y, p[2] + z]), NONE);
        180.0 - s.units[i].hp
    };
    // One in ten may find a gap.
    let mut through = |y: f32| (0..100).filter(|_| lost(2.0, y) > 4.0).count();
    let (arrows, blows) = (through(1.0), through(0.0));
    let behind = (0..100).filter(|_| lost(-2.0, 1.0) > 20.0).count();
    assert!(arrows < 20 && blows < 20 && behind == 100, "{arrows} {blows} {behind}");
    // A group walks through the arrows of bowmen, with shields that hold and with such that do not.
    let fall = |bare: bool, seed: u32| {
        let m = crate::land::world::Map::load("L01", seed);
        let mut s = Sim::new(m.terrain, m.bases);
        s.bare = bare;
        let mut own = vec![0u32; KINDS];
        (own[1], own[4], own[12]) = (18, 18, 1);
        s.start_counts(&m.flags, [own, vec![0, 0, 60]], [0, 0], 1e9);
        // The captain leads at bowmen that stand 60 m before him.
        for _ in 0..30 * 15 { s.step(); }
        let c = s.units.iter().find(|u| u.kind == 12).unwrap();
        let (at, v) = (c.pos, c.yaw.sin_cos());
        let mut n = 0.0;
        for u in s.units.iter_mut().filter(|u| u.team == 1) {
            let a = (n - 29.5) * 0.4;
            (u.pos[0], u.pos[2]) = (at[0] + v.0 * 60.0 + v.1 * a, at[2] + v.1 * 60.0 - v.0 * a);
            n += 1.0;
        }
        let hp = |s: &Sim| s.units.iter().filter(|u| u.alive && u.team == 0).map(|u| u.hp).sum::<f32>();
        // The first arrows come as a surprise.
        for _ in 0..30 * 2 { s.step(); }
        let before = hp(&s);
        for _ in 0..30 * 12 { s.step(); }
        before - hp(&s)
    };
    // One fight is a matter of luck, several are not.
    let [wall, bare] = [false, true].map(|b| (3..7).map(|seed| fall(b, seed)).inspect(|x| print!("{x:.0} ")).sum::<f32>());
    println!("harm to a wall {wall:.0}, without shields {bare:.0}");
    assert!(bare > 600.0 && wall < 0.6 * bare, "{wall} {bare}");
}

/// Groups dress into lines before the enemy, hold their ranks in the clash, and riders go around.
#[test]
fn armies_fight_in_lines() {
    let run = |map: &'static str| {
        let m = crate::land::world::Map::load(map, 5);
        let mut s = Sim::new(m.terrain, m.bases);
        s.hold(&m.owners);
        s.level = 3;
        s.start(&m.flags, [360; 2], &[100.0, 80.0, 80.0, 0.0, 90.0, 0.0, 0.0, 40.0, 0.0, 0.0, 0.0, 0.0, 10.0], [300; 2], 500.0);
        // Seconds of a group near the enemy, in a line of several, holding in the clash; seconds of riders on their way around; horns.
        let mut n = [0u32; 5];
        while s.tick < 30 * 240 && s.game.as_ref().unwrap().winner < 0 {
            s.step();
            n[4] += s.events.drain(..).filter(|e| e.what == What::Cry && e.a < -1.5).count() as u32;
            if s.tick % 30 == 0 {
                for q in &s.game.as_ref().unwrap().squads {
                    n[0] += (q.lead != 0 && q.foe != NONE) as u32;
                    n[1] += (q.line && q.spot != (0.0, 0.0)) as u32;
                    n[2] += (q.press != 0 && q.charge <= s.tick) as u32;
                    n[3] += (q.ride != (0.0, 0.0)) as u32;
                }
            }
        }
        println!("{map}: near {} in line {} holding {} riding around {} horns {} after {} s, kills {:?}", n[0], n[1], n[2], n[3], n[4], s.tick / 30, s.kills);
        n
    };
    let n = std::thread::scope(|t| ["L01", "L02", "L04"].map(|m| t.spawn(move || run(m))).map(|h| h.join().unwrap()));
    let sum = |k: usize| n.iter().map(|n| n[k]).sum::<u32>();
    assert!(sum(1) > 50 && sum(2) > 50 && sum(3) > 10 && sum(4) > 5);
}

/// The hero on open ground, facing +Z, and the harm the man before him takes.
fn swordsman() -> (Sim, usize) {
    let mut s = Sim::new(Terrain::generate(512.0, 7), [(230.0, 256.0), (262.0, 256.0)]);
    assert!(s.enter(HERO, 0));
    s.player.input = Input::default();
    let id = s.player.id as usize;
    (s.units[id].yaw, s.units[id].pos) = (0.0, [256.0, s.terrain.height(256.0, 256.0), 256.0]);
    (s, id)
}

/// Stands a man there, his back to the hero, who does nothing.
fn dummy(s: &mut Sim, f: usize, x: f32, z: f32) {
    let u = &mut s.units[f];
    let y = s.terrain.height(256.0 + x, 256.0 + z);
    (u.pos, u.yaw, u.hp, u.stun, u.poise, u.cooldown, u.shove, u.vel) = ([256.0 + x, y, 256.0 + z], 0.0, 1e6, 9.0, 9.0, 9.0, [0.0; 2], [0.0; 2]);
}

#[test]
fn a_blow_takes_the_man_at_the_crosshair() {
    let (mut s, id) = swordsman();
    let near = s.spawn(1, 0, 0.0, 0.0, 0.0) as usize;
    let aimed = s.spawn(1, 0, 0.0, 0.0, 0.0) as usize;
    let place = |s: &mut Sim| {
        (s.units[id].pos, s.units[id].yaw) = ([256.0, s.terrain.height(256.0, 256.0), 256.0], 0.0);
        dummy(s, near, -0.9, 1.3);
        dummy(s, aimed, 0.0, 2.2);
    };
    place(&mut s);
    s.player.input.attack = 0.2;
    for _ in 0..8 {
        s.step();
    }
    assert!(s.units[aimed].hp < 1e6 && s.units[near].hp == 1e6, "{} {}", s.units[aimed].hp, s.units[near].hp);
}

#[test]
fn rhythm_beats_spam() {
    // Harm a second over half a minute; `click` answers with the strength of a blow let go this tick.
    let harm = |click: &dyn Fn(u32, f32) -> f32| {
        let (mut s, id) = swordsman();
        let foe = s.spawn(1, 0, 0.0, 0.0, 0.0) as usize;
        let mut sum = 0.0;
        for t in 0..30 * 30 {
            (s.units[id].pos, s.units[id].yaw) = ([256.0, s.terrain.height(256.0, 256.0), 256.0], 0.0);
            dummy(&mut s, foe, 0.0, 1.5);
            s.player.input.attack = click(t, s.units[id].cooldown);
            s.step();
            s.events.clear();
            sum += 1e6 - s.units[foe].hp;
        }
        sum / 30.0
    };
    let spam = harm(&|t, _| if t % 5 == 0 { 0.1 } else { 0.0 });
    let rhythm = harm(&|_, wait| if wait > 0.1 && wait < 0.15 || wait < -1.0 { 0.1 } else { 0.0 });
    // Held: the charge of 0.65 s begins when he is ready.
    let (full, best) = (harm(&|_, wait| if wait < -0.95 { 1.0 } else { 0.0 }), harm(&|_, wait| if wait < -0.65 { 1.5 } else { 0.0 }));
    println!("harm a second: spam {spam:.1}, rhythm {rhythm:.1}, held {full:.1}, perfect {best:.1}");
    assert!(rhythm > 1.5 * spam && best > full * 1.15);
}

#[test]
fn a_group_follows_the_hero() {
    let m = crate::land::world::Map::load("L01", 3);
    let mut s = Sim::new(m.terrain, m.bases);
    let mut own = vec![0u32; KINDS];
    (own[0], own[4], own[12]) = (20, 12, 1);
    s.start_counts(&m.flags, [own, vec![6]], [0, 0], 1e9);
    for _ in 0..30 * 5 { s.step(); }
    let c = s.units.iter().position(|u| u.team == 0 && groups::named(u.kind) == 12).unwrap();
    assert!(s.enter(HERO, 0));
    let id = s.player.id as usize;
    // He stands a way off, towards his own base.
    let from = s.units[c].pos;
    let b = s.base[0];
    let (dx, dz) = (b.0 - from[0], b.1 - from[2]);
    let l = dx.hypot(dz).max(1.0);
    let k = 35.0 / l;
    let p = [from[0] + dx * k, from[1], from[2] + dz * k];
    s.units[id].pos = [p[0], s.terrain.height(p[0], p[2]), p[2]];
    s.player.input.yaw = dx.atan2(dz);
    s.step();
    assert_eq!(s.hero_order(1), 1);
    for _ in 0..30 * 20 { s.step(); s.events.clear(); }
    let away = dist2(&s.units[c].pos, &s.units[id].pos).sqrt();
    assert!(away < 16.0, "the captain is {away} m off");
}

/// Bowmen of a captain before some men of the enemy and, behind them, his hero: who is shot at after the order.
#[test]
fn bowmen_shoot_at_the_hero_pointed_out() {
    let m = crate::land::world::Map::load("L01", 3);
    let mut s = Sim::new(m.terrain, m.bases);
    let mut own = vec![0u32; KINDS];
    (own[2], own[12]) = (24, 1);
    s.start_counts(&m.flags, [own, vec![10]], [0, 0], 1e9);
    for _ in 0..30 * 3 { s.step(); }
    assert!(s.enter(HERO, 0));
    let me = s.player.id as usize;
    let c = s.units.iter().position(|u| u.team == 0 && groups::named(u.kind) == 12).unwrap();
    let foe = s.spawn(1, HERO, 0.0, 0.0, 0.0);
    s.crown(foe);
    // On the plainest ground: bowmen, 35 m before them the men, 45 m before them the hero.
    let n = s.units.len();
    let (x, z) = (0..400).map(|k| (150.0 + (k % 20) as f32 * 10.0, 150.0 + (k / 20) as f32 * 10.0)).find(|p| (0..14).all(|d| (-2..3).all(|a| {
        let q = (p.0 + a as f32 * 5.0, p.1 + d as f32 * 5.0);
        !s.terrain.shut_for(0, q.0, q.1) && !s.terrain.wading(q.0, q.1) && (s.terrain.height(q.0, q.1) - s.terrain.height(p.0, p.1)).abs() < 1.5
    }))).expect("open ground");
    let put = |s: &mut Sim, i: usize, x: f32, z: f32| { let p = [x, s.terrain.height(x, z), z]; (s.units[i].pos, s.units[i].prev, s.units[i].deck) = (p, p, NONE); };
    for i in 0..n {
        let u = s.units[i];
        let a = (i % 12) as f32 * 1.5 - 8.0;
        if i == foe as usize { put(&mut s, i, x, z + 48.0) } else if i == me { put(&mut s, i, x, z - 3.0) } else if i == c { put(&mut s, i, x + 1.0, z) } else if u.team == 0 { put(&mut s, i, x + a, z - 1.0 - (i / 12 % 2) as f32 * 2.0) } else { put(&mut s, i, x + a, z + 38.0) }
    }
    s.player.input.yaw = 0.0;
    s.units[me].yaw = 0.0;
    for _ in 0..2 { s.step(); }
    let p = s.units[foe as usize].pos;
    let h = s.units[me].pos;
    s.units[me].yaw = (p[0] - h[0]).atan2(p[2] - h[2]);
    s.player.input.pitch = ((p[1] - h[1] - 0.6) / (p[2] - h[2])).atan();
    let aimed = |s: &Sim| s.units.iter().filter(|u| u.alive && u.team == 0 && u.kind == 2 && u.target == foe).count();
    let before = aimed(&s);
    assert!(s.hero_order(4) > 0);
    assert!(s.hunted() != NONE);
    // The most at one time: he runs and kills.
    let mut after = 0;
    for _ in 0..30 {
        s.step();
        after = after.max(aimed(&s));
    }
    println!("{before} bowmen aimed at him before the order, {after} after it");
    assert!(after >= 16 && after > before * 2);
    s.units[foe as usize].alive = false;
    for _ in 0..40 { s.step(); }
    assert!(s.hunted() == NONE, "it is over once he falls");
}

#[test]
fn a_group_told_to_follow_takes_the_bridge() {
    let m = crate::land::world::Map::load("L01", 3);
    let mut s = Sim::new(m.terrain, m.bases);
    // Two dry places with water between them, and a way round it that is not too long.
    let wet = |s: &Sim, a: (f32, f32), b: (f32, f32)| (0..=20).filter(|k| { let f = *k as f32 / 20.0; s.terrain.wading(a.0 + (b.0 - a.0) * f, a.1 + (b.1 - a.1) * f) }).count();
    let size = s.terrain.size;
    let open = |s: &Sim, p: (f32, f32)| (-2..3).all(|x| (-2..3).all(|z| { let q = (p.0 + x as f32 * 4.0, p.1 + z as f32 * 4.0); !s.terrain.wading(q.0, q.1) && !s.terrain.shut_for(0, q.0, q.1) }));
    let walk = |s: &Sim, a: (f32, f32), b: (f32, f32)| {
        let (f, mut p, mut waded, mut far) = (s.terrain.flow_field(b, 300.0), a, 0, 0.0);
        while eyes::off(p, b) > 6.0 && far < 220.0 {
            let v = s.terrain.follow(&f, &[p.0, s.terrain.height(p.0, p.1), p.1]);
            p = (p.0 + v[0], p.1 + v[1]);
            far += 1.0;
            waded += s.terrain.wading(p.0, p.1) as u32;
        }
        far < 220.0 && waded == 0
    };
    let mut found = None;
    for k in 0..4000u32 {
        let a = (60.0 + luck_of(k) * (size - 160.0), 60.0 + luck_of(k + 7777) * (size - 160.0));
        let b = (a.0 + 40.0, a.1);
        if open(&s, a) && open(&s, b) && wet(&s, a, b) >= 3 && walk(&s, a, b) { found = Some((a, b)); break; }
    }
    let Some((a, b)) = found else { panic!("no such place on L01") };
    let mut own = vec![0u32; KINDS];
    (own[0], own[12]) = (10, 1);
    s.start_counts(&m.flags, [own, vec![1]], [0, 0], 1e9);
    for _ in 0..30 { s.step(); }
    assert!(s.enter(HERO, 0));
    let me = s.player.id as usize;
    for i in 0..s.units.len() {
        let p = if i == me { b } else if s.units[i].team == 0 { (a.0 + (i % 4) as f32, a.1 + (i / 4) as f32) } else { continue };
        let p = [p.0, s.terrain.height(p.0, p.1), p.1];
        (s.units[i].pos, s.units[i].prev, s.units[i].deck) = (p, p, NONE);
    }
    s.step();
    assert_eq!(s.hero_order(1), 1);
    let c = s.units.iter().position(|u| u.team == 0 && groups::named(u.kind) == 12).unwrap();
    // First as if there were no ways, then with them.
    let start = s.copy().text();
    let go = |s: &mut Sim, ways: bool| {
        let (mut waded, mut men) = (0, 0);
        for _ in 0..30 * 40 {
            if !ways { if let Some(m) = s.game.as_mut() { m.roads = [None, None]; } }
            s.step();
            s.events.clear();
            waded += s.terrain.wading(s.units[c].pos[0], s.units[c].pos[2]) as u32;
            men += s.units.iter().filter(|u| u.alive && u.team == 0 && s.terrain.wading(u.pos[0], u.pos[2])).count();
        }
        (waded, men, dist2(&s.units[c].pos, &s.units[me].pos).sqrt())
    };
    let old = go(&mut s, false);
    let flags: Vec<_> = m.flags.clone();
    assert!(s.restore(&start, &flags));
    let new = go(&mut s, true);
    println!("{a:?} to {b:?}, ticks in the water of the captain and of all men, metres off at the end: without ways {old:?}, with them {new:?}");
    assert!(new.0 * 2 < old.0 && new.2 < 20.0);
}

/// Mages of a garrison go up their towers, bowmen stay on the walls.
#[test]
fn mages_stand_on_the_magic_towers() {
    std::thread::scope(|t| {
        for race in 0..3u32 {
            t.spawn(move || {
                let m = crate::land::world::Map::of("L03D", 5, [race; 2]);
                let mut s = Sim::new(m.terrain, m.bases);
                s.hold(&m.owners);
                s.set_sides([race; 2], 1.0);
                let mut own = vec![0u32; KINDS];
                (own[0], own[2], own[8], own[9], own[12]) = (30, 60, 9, 6, 3);
                let sides = if s.owners.first() == Some(&1) { [vec![220], own] } else { [own, vec![220]] };
                s.start_counts(&m.flags, sides, [0, 0], 1e9);
                for _ in 0..30 * 50 { s.step(); s.events.clear(); }
                let posts = |mage: bool| s.terrain.works.castles[0].posts.iter().filter(|p| p.mage == mage).count();
                let at = |mage: bool, kinds: &[u8]| s.units.iter().filter(|u| u.alive && u.post != NONE && kinds.contains(&groups::named(u.kind)) && s.terrain.works.castles[u.post as usize / 4096].posts[u.post as usize % 4096].mage == mage).count();
                let up = s.units.iter().filter(|u| u.alive && u.post != NONE && u.deck != NONE && matches!(u.kind, 8 | 9)).count();
                println!("race {race}: {} places for mages, {} others; mages there {}, on the walls {}, {up} of them up; bowmen on towers {}, on walls {}", posts(true), posts(false), at(true, &[8, 9]), at(false, &[8, 9]), at(true, &[2]), at(false, &[2]));
                assert!(posts(true) < 3 || at(true, &[8]) >= 3 && at(true, &[2]) == 0);
            });
        }
    });
}

/// An even number from 0 to 1 for each seed.
fn luck_of(k: u32) -> f32 {
    (k.wrapping_mul(2_654_435_761) >> 8) as f32 / 16_777_216.0
}

#[test]
fn rain_makes_mud_that_slows_riders_most() {
    let mut s = Sim::new(Terrain::generate(256.0, 1), [(40.0, 128.0), (216.0, 128.0)]);
    let rider = s.spawn(0, RIDER, 128.0, 128.0, 0.0) as usize;
    let man = s.spawn(0, 0, 128.0, 128.0, 0.0) as usize;
    s.tick = 100_000;
    assert_eq!(s.mire(&s.units[rider], false), 1.0, "dry");
    s.set_rain(true);
    assert_eq!(s.mud(), 1.0);
    assert_eq!(s.mire(&s.units[rider], false), 0.75);
    assert_eq!(s.mire(&s.units[man], false), 0.9);
    s.units[man].deck = 0;
    assert_eq!(s.mire(&s.units[man], false), 1.0, "on a deck");
    s.tick = 0;
    assert_eq!(s.mud(), 0.0, "it starts dry");
}

/// Ten riders charge ten men who stand shoulder to shoulder: the harm the riders take, and the speed they keep.
fn charge(kind: u8, facing: bool) -> (f32, u32) {
    let mut s = Sim::new(Terrain::generate(512.0, 7), [(200.0, 256.0), (312.0, 256.0)]);
    let at = |s: &Sim, x: f32, z: f32| [x, s.terrain.height(x, z), z];
    let yaw = if facing { -1.0f32 } else { 1.0 } * std::f32::consts::FRAC_PI_2;
    let wall: Vec<_> = (0..10).map(|k| {
        let id = s.spawn(1, kind, 256.0, 256.0, 0.0) as usize;
        (id, at(&s, 256.0, 252.0 + k as f32 * 0.9))
    }).collect();
    let riders: Vec<_> = (0..10).map(|k| {
        let id = s.spawn(0, RIDER, 256.0, 256.0, 0.0) as usize;
        let p = at(&s, 228.0, 250.0 + k as f32 * 1.6);
        (s.units[id].pos, s.units[id].prev, s.units[id].yaw, s.units[id].hp) = (p, p, std::f32::consts::FRAC_PI_2, 1000.0);
        s.units[id].vel = [12.0, 0.0]; // already at a run
        id
    }).collect();
    let mut stopped = 0;
    // The first charge alone: after it they are on the other side.
    for _ in 0..30 * 3 {
        for &(i, p) in &wall {
            let u = &mut s.units[i];
            (u.pos, u.yaw, u.vel, u.shove, u.hp, u.stun) = (p, yaw, [0.0; 2], [0.0; 2], 1e6, 0.0);
        }
        // From behind they are held at the backs of the men, still at full speed, or they would soon be in front of them.
        for (k, &i) in riders.iter().enumerate().filter(|_| !facing) {
            let p = at(&s, 253.6, 252.0 + k as f32 * 0.9);
            (s.units[i].pos, s.units[i].vel, s.units[i].pass) = (p, [12.0, 0.0], 0.0);
        }
        let dazed: Vec<_> = riders.iter().map(|i| s.units[*i].stun > 1.0).collect();
        s.step();
        s.events.clear();
        stopped += riders.iter().zip(dazed).filter(|(i, was)| !was && s.units[**i].stun > 1.0).count() as u32;
    }
    (riders.iter().map(|i| 1000.0 - s.units[*i].hp).sum(), stopped)
}

#[test]
fn riders_break_on_the_shields_and_lines_of_pikemen() {
    let [pikes, legion, behind, legion_behind] = [(PIKEMAN, true), (1, true), (PIKEMAN, false), (1, false)].map(|(k, f)| charge(k, f));
    println!("riders lose: pikes {pikes:?}, legionaries {legion:?}, pikes from behind {behind:?}, legionaries from behind {legion_behind:?}");
    assert!(pikes.0 > 1.6 * legion.0 && pikes.1 >= 3, "{pikes:?} {legion:?}");
    assert!(behind.1 == 0 && behind.0 < 0.3 * pikes.0 && behind.0 <= legion_behind.0, "{behind:?} {legion_behind:?}");
}

#[test]
fn pikemen_stand_in_the_front_of_the_wall_in_lines() {
    let m = crate::land::world::Map::load("L01", 3);
    let mut s = Sim::new(m.terrain, m.bases);
    let mut own = vec![0u32; KINDS];
    (own[1], own[4], own[12], own[PIKEMAN as usize]) = (10, 8, 1, 10);
    s.start_counts(&m.flags, [own, vec![0, 0, 8]], [0, 0], 1e9);
    let c = s.units.iter().position(|u| u.team == 0 && u.kind == 12).unwrap();
    let squad = s.units[c].squad;
    for _ in 0..30 * 12 {
        // Under arrows they form the wall.
        s.alarm(squad);
        s.units.iter_mut().for_each(|u| u.hp = 1000.0);
        s.step();
        s.events.clear();
    }
    let men = |kind: u8| s.units.iter().filter(|u| u.alive && u.squad == squad && u.kind == kind).collect::<Vec<_>>();
    let deep = |kind: u8| { let v = men(kind); v.iter().map(|u| u.place[1]).sum::<f32>() / v.len() as f32 };
    let pikes = men(PIKEMAN);
    assert!(pikes.len() >= 6, "{}", pikes.len());
    let next = pikes.iter().map(|a| pikes.iter().filter(|b| b.seed != a.seed).map(|b| (a.place[0] - b.place[0]).hypot(a.place[1] - b.place[1])).fold(f32::MAX, f32::min)).sum::<f32>() / pikes.len() as f32;
    println!("ahead of the captain: pikemen {:.1}, knights {:.1}, legionaries {:.1}; pikemen {next:.2} m apart", deep(PIKEMAN), deep(4), deep(1));
    assert!(deep(PIKEMAN) > deep(4) && deep(4) >= deep(1) && next < 1.1);
}

/// How long a defence with the menu's 1000 lives lasts without the player, who wins, and the reserves on the way.
/// RATIO: attackers' lives for each of the garrison's. ENDLESS=1: camps give without end, as they once did.
fn defence_time(race: u32) {
    let lives = 1000i32;
    let ratio: f32 = std::env::var("RATIO").map_or(2.0, |v| v.parse().unwrap());
    let m = crate::land::world::Map::of("L03D", 5, [race, 0]);
    let mut s = Sim::new(m.terrain, m.bases);
    s.hold(&m.owners);
    (s.level, s.mode) = (3, 4);
    s.set_sides([race, 0], 1.0);
    s.lay_places(&m.flags);
    let half = lives / 2;
    s.start(&m.flags, [half as u32; 2], &[0.28, 0.11, 0.16, 0.08, 0.10, 0.05, 0.03, 0.07, 0.025, 0.02, 0.002, 0.0, 0.03, 0.0, 0.0, 0.0, 0.0, 0.07], [lives - half, (lives as f32 * ratio) as i32 - half], 1e9);
    if std::env::var("ENDLESS").is_ok() {
        s.game.as_mut().unwrap().gifts = [i32::MAX / 2; 2];
    }
    while s.game.as_ref().unwrap().winner < 0 && s.tick < 30 * 2400 {
        s.step();
        s.events.clear();
        if s.tick % (30 * 120) == 0 {
            let alive = [0, 1].map(|t| s.units.iter().filter(|u| u.alive && u.team == t).count());
            println!("race {race} {} min: alive {alive:?}, reserve {:?}, kills {:?}", s.tick / 1800, s.game.as_ref().unwrap().pool, s.kills);
        }
    }
    let g = s.game.as_ref().unwrap();
    println!("END race {race}: winner {} after {:.1} min, by the keep {}, kills {:?}, reserve {:?}", g.winner, s.tick as f32 / 1800.0, g.by_score, s.kills, g.pool);
}

#[test]
#[ignore = "takes minutes"]
fn defence_time_humans() {
    defence_time(0);
}

#[test]
#[ignore = "takes minutes"]
fn defence_time_elves() {
    defence_time(1);
}

#[test]
#[ignore = "takes minutes"]
fn defence_time_dead() {
    defence_time(2);
}

#[test]
fn darkness_hides_men_from_men() {
    // Bowmen 70 m apart: how many have an enemy in mind after a second, and the harm done in five seconds.
    let run = |sight: f32| {
        let mut s = Sim::new(Terrain::generate(512.0, 7), [(230.0, 256.0), (300.0, 256.0)]);
        s.set_sight(sight);
        for team in 0..2u8 {
            for _ in 0..24 {
                s.spawn(team, 2, 230.0 + 70.0 * team as f32, 256.0, 4.0);
            }
        }
        let (mut early, full) = (0, s.units.iter().map(|u| u.hp).sum::<f32>());
        for t in 0..150 {
            s.step();
            if t == 30 {
                early = s.units.iter().filter(|u| u.alive && u.target != NONE).count();
            }
        }
        (early, full - s.units.iter().map(|u| u.hp.max(0.0)).sum::<f32>())
    };
    let (day, night) = (run(1.0), run(0.2));
    println!("light {day:?}, dark {night:?}");
    assert!(night.0 * 2 < day.0 && night.1 < day.1 * 0.6, "light {day:?}, dark {night:?}");
}

/// Men go round by bridges and fords: how much of their time they spend in deep water on the first land.
#[test]
fn men_keep_out_of_the_water() {
    let (mut wet, mut all, mut taken) = (0u32, 0u32, None);
    let mut s = conquest(250, 400, 1e9);
    let start = std::time::Instant::now();
    for t in 0..30 * 180 {
        s.step();
        s.events.clear();
        if t % 30 == 0 {
            for u in s.units.iter().filter(|u| u.alive) {
                all += 1;
                wet += wades(&s.terrain, &u.pos) as u32;
            }
        }
        if taken.is_none() && s.game.as_ref().unwrap().flags.iter().any(|f| f.owner >= 0) {
            taken = Some(t / 30);
        }
    }
    let share = wet as f32 / all as f32;
    println!("in water {:.2} % of the time, first flag after {taken:?} s, {:.2} ms a step", share * 100.0, start.elapsed().as_secs_f32() / 5.4);
    assert!(share < 0.04, "{share}"); // 13 % without the ways by bridges
}

/// One battle of bots on each new land: they meet, and besiegers get to the walls.
#[test]
#[ignore = "takes minutes"]
fn new_lands_are_fought_over() {
    std::thread::scope(|t| {
        for id in ["L07", "L08", "L09"] {
            t.spawn(move || {
                let s = duel(id, 5, 3, 1, 420);
                println!("{id}: kills {:?} winner {}", s.kills, s.game.as_ref().unwrap().winner);
                assert!(s.kills.iter().sum::<u32>() > 40, "{id}: nobody meets {:?}", s.kills);
            });
        }
        for id in ["L03", "L05", "L06"] {
            t.spawn(move || {
                let m = crate::land::world::Map::of(id, 5, [0; 2]);
                let mut s = Sim::new(m.terrain, m.bases);
                s.hold(&m.owners);
                (s.level, s.mode) = (3, 5);
                s.set_sides([0; 2], 1.0);
                s.start(&m.flags, [120, 120], &[0.36, 0.24, 0.22, 0.0, 0.18], [360, 120], 500.0);
                let c = s.terrain.works.castles[0].clone();
                let (mut reached, mut inside) = (None, 0);
                while s.game.as_ref().unwrap().winner < 0 && s.tick < 30 * 900 {
                    s.step();
                    if s.tick % 300 == 0 {
                        let near = |far: f32| s.units.iter().filter(|u| u.alive && u.team == 0 && (u.pos[0] - c.centre.0).hypot(u.pos[2] - c.centre.1) < far).count();
                        if near(c.half + 30.0) >= 10 { reached.get_or_insert(s.tick / 30); }
                        inside = inside.max(near(c.half - 60.0));
                    }
                }
                println!("{id}: at the wall after {reached:?} s, most inside {inside}, ended {} s winner {} kills {:?}", s.tick / 30, s.game.as_ref().unwrap().winner, s.kills);
                assert!(reached.is_some(), "{id}: nobody reaches the wall");
            });
        }
    });
}

/// 200 riders against 400 foot, in the open or among trees: the dead of both after `seconds`.
fn ride_down(wood: bool, foot: u8, seed: u32) -> (usize, usize) {
    let mut s = Sim::new(Terrain::generate(512.0, seed), [(120.0, 256.0), (392.0, 256.0)]);
    let t = std::sync::Arc::make_mut(&mut s.terrain);
    t.trunks.iter_mut().for_each(|v| v.clear());
    if wood {
        for x in 0..44 {
            for z in 0..30 {
                let (x, z) = (150.0 + x as f32 * 5.0 + ((x * 7 + z * 3) % 5) as f32 * 0.6, 180.0 + z as f32 * 5.0 + ((x * 3 + z * 11) % 7) as f32 * 0.5);
                let c = t.cell(x, z);
                t.trunks[c].push([x, z, 0.45]);
            }
        }
    }
    for k in 0..200 {
        s.spawn(0, RIDER, 170.0 - (k / 20) as f32 * 3.0, 226.0 + (k % 20) as f32 * 3.0, std::f32::consts::FRAC_PI_2);
    }
    for k in 0..400 {
        s.spawn(1, foot, 260.0 + (k / 25) as f32 * 2.0, 232.0 + (k % 25) as f32 * 2.0, -std::f32::consts::FRAC_PI_2);
    }
    for _ in 0..30 * 60 {
        s.step();
        s.events.clear();
    }
    let dead = |team: u8| s.units.iter().filter(|u| u.team == team && !u.alive).count();
    (dead(1), dead(0))
}

/// `cargo test ride_bench -- --ignored --nocapture`: foot dead and riders dead.
#[test]
#[ignore]
fn ride_bench() {
    for (name, foot) in [("swords", 0u8), ("spears", 1), ("bows", 2)] {
        for wood in [false, true] {
            let r = [3, 7].map(|seed| ride_down(wood, foot, seed));
            println!("RIDE {name} {}: foot dead {}, riders dead {}", if wood { "wood" } else { "open" }, (r[0].0 + r[1].0) / 2, (r[0].1 + r[1].1) / 2);
        }
    }
}

#[test]
fn a_horse_gathers_speed_turns_wide_and_stops_dead_at_a_tree() {
    let mut s = Sim::new(Terrain::generate(512.0, 7), [(200.0, 256.0), (312.0, 256.0)]);
    let id = s.spawn(0, RIDER, 256.0, 256.0, 0.0) as usize;
    let mut u = s.units[id];
    let east = |u: &Unit| u.vel[0].hypot(u.vel[1]);
    for _ in 0..30 {
        horse::gallop(&mut u, [0.0, 1.0], 13.5, 1.0);
    }
    assert!(east(&u) > 3.0 && east(&u) < 6.0 && u.gait == 0.0, "after a second {}", east(&u));
    for _ in 0..30 * 5 {
        horse::gallop(&mut u, [0.0, 1.0], 13.5, 1.0);
    }
    assert!(u.gait >= horse::CHARGE_RUN, "a long run is a charge");
    horse::gallop(&mut u, [0.0, -1.0], 13.5, 1.0);
    assert!(angle_delta(u.yaw, 0.0).abs() < 0.05 && east(&u) > 13.0, "neither turns nor stops at once: {} {}", u.yaw, east(&u));
    let from = u.pos;
    let walk = u.vel;
    assert!(horse::bumped(&mut u, from, walk, 1.0) && east(&u) == 0.0 && u.gait == 0.0);
}

#[test]
fn only_lamp_bearers_and_burning_men_give_light() {
    let mut s = battle(0);
    s.units.clear();
    for (kind, x) in [(0u8, 1.0), (5, 2.0), (8, 3.0), (0, 4.0)] { s.spawn(0, kind, 100.0 + x, 100.0, 0.0); }
    s.units[3].burn = 3.0;
    let at = [100.0, s.units[0].pos[1], 100.0];
    let lit: Vec<f32> = s.glowers(at, 30.0, 8, 1.0).iter().map(|p| p[3]).collect();
    assert_eq!(lit, vec![0.0, 0.0, 2.0]);
}

/// Paladins, mages and priests are spread over the ordinary squads and do not walk in clumps.
#[test]
fn specials_are_spread_over_the_squads() {
    let mix = [0.28, 0.11, 0.16, 0.08, 0.10, 0.05, 0.03, 0.07, 0.025, 0.02, 0.0, 0.0, 0.025, 0.0, 0.0, 0.0, 0.0, 0.07, 0.015];
    let near = [true, false].map(|clumped| {
        let m = crate::land::world::Map::load("L01", 3);
        let mut s = Sim::new(m.terrain, m.bases);
        s.clumped = clumped;
        s.start(&m.flags, [300; 2], &mix, [100; 2], 1e9);
        if !clumped {
            let squads = &s.game.as_ref().unwrap().squads;
            for team in 0..2u8 {
                let hosts: Vec<u32> = (0..squads.len() as u32).filter(|k| squads[*k as usize].team == team && s.units.iter().any(|u| u.squad == *k && matches!(u.kind, 0..=4 | 12))).collect();
                for kind in [5u8, 6, 8, 9, 18] {
                    let of = |k: Option<u32>| s.units.iter().filter(|u| u.team == team && u.kind == kind && k.is_none_or(|k| u.squad == k)).count();
                    let most = hosts.iter().map(|k| of(Some(*k))).max().unwrap();
                    assert!(most <= of(None).div_ceil(hosts.len()).max(2), "{most} of kind {kind} in one squad");
                    assert_eq!(hosts.iter().map(|k| of(Some(*k))).sum::<usize>(), of(None), "all of kind {kind} are with others");
                }
            }
        }
        // Specials with nobody to fight: how many of their own kind stand within 6 m.
        let (mut same, mut all) = (0, 0);
        for t in 1..=30 * 90 {
            s.step();
            s.events.clear();
            if t % 60 != 0 {
                continue;
            }
            for a in s.units.iter().filter(|a| a.alive && groups::special(a.kind) && a.target == NONE) {
                same += s.units.iter().filter(|b| b.alive && b.team == a.team && b.kind == a.kind && b.seed != a.seed && dist2(&a.pos, &b.pos) < 36.0).count();
                all += 1;
            }
        }
        same as f32 / all as f32
    });
    println!("equal specials within 6 m: {:.2} in squads of their own, {:.2} spread", near[0], near[1]);
    assert!(near[1] < 0.5 * near[0]);
}

/// Besiegers who are up on a wall keep one direction from the top of its stairs to the foot, whichever gate is theirs.
#[test]
fn nobody_turns_round_on_the_stairs() {
    let m = crate::land::world::Map::load("L03", 1);
    let mut s = Sim::new(m.terrain, m.bases);
    s.hold(&m.owners);
    s.start(&m.flags, [30, 30], &[1.0, 1.0], [10, 10], 1e9);
    let keep = s.terrain.works.castles[0].flag;
    let team = 1 - s.owners[0];
    let man = s.units.iter().position(|u| u.team == team && u.squad != NONE).unwrap();
    let mut u = s.units[man].clone();
    let mut g = s.game.take().unwrap();
    let goal = g.flags.iter().position(|f| f.pos == keep).unwrap();
    let mut steps = 0;
    for hole in 0..s.holes.len() {
        let q = &mut g.squads[u.squad as usize];
        (q.goal, q.to, q.entry) = (goal, 0, hole as u32 + 1);
        for r in &s.terrain.works.ramps {
            let top = &s.terrain.works.decks[r.exit as usize];
            (u.pos, u.deck) = ([top.at.0, top.y, top.at.1], r.exit);
            let way = s.aim(&g, &u).unwrap().0;
            // Down the steps.
            for _ in 0..400 {
                let Some(d) = r.lead(&u.pos, false) else { break };
                (u.pos[0], u.pos[2]) = (u.pos[0] + d[0] * 0.2, u.pos[2] + d[1] * 0.2);
                u.pos[1] = s.terrain.floor(u.pos[0], u.pos[2], u.pos[1]);
                u.deck = s.terrain.deck_at(u.pos[0], u.pos[2], u.pos[1]);
                if u.deck != NONE || s.terrain.ramp_at(u.pos[0], u.pos[2], u.pos[1]) != NONE {
                    assert_eq!(s.aim(&g, &u).unwrap().0, way, "gate {hole}, at {:?}", u.pos);
                    steps += 1;
                }
            }
        }
    }
    assert!(steps > 500, "{steps}");
}
