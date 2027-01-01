use super::*;
use crate::land::world::Map;

fn field() -> Sim {
    let mut s = Sim::new(Terrain::generate(512.0, 7), [(130.0, 256.0), (400.0, 256.0)]);
    s.decks = [[4.6, 22.5, 4.5, -2.5]; 2];
    s
}

fn siege() -> Sim {
    let m = Map::of("L03", 7, [0, 0]);
    let mut s = Sim::new(m.terrain, m.bases);
    s.hold(&m.owners);
    s.mode = 5;
    s.start(&m.flags, [40, 40], &[1.0], [0, 0], 900.0);
    s
}

#[test]
fn a_giant_turns_and_starts_heavily() {
    let mut s = field();
    let b = s.spawn(0, BEAST, 200.0, 256.0, 0.1) as usize;
    let mut u = s.units[b];
    u.yaw = 0.0;
    s.heavy(b, &mut u, [1.0, 0.0], 3.5);
    assert!(u.yaw < 0.01 && u.vel[0].hypot(u.vel[1]) < 0.1);
    for _ in 0..30 {
        s.heavy(b, &mut u, [1.0, 0.0], 3.5);
    }
    assert!(u.yaw > 0.15 && u.yaw < 0.5, "after a second: {}", u.yaw);
    for _ in 0..300 {
        s.heavy(b, &mut u, [1.0, 0.0], 3.5);
    }
    let v = u.vel[0].hypot(u.vel[1]);
    assert!((u.yaw - std::f32::consts::FRAC_PI_2).abs() < 0.05 && v > 3.0, "{} {v}", u.yaw);
    s.heavy(b, &mut u, [0.0; 2], 3.5);
    assert!(u.vel[0].hypot(u.vel[1]) > v - 0.2, "it does not stop at once");
}

#[test]
fn a_stomp_kills_under_the_feet_and_spares_friends() {
    let mut s = field();
    let b = s.spawn(0, BEAST, 200.0, 256.0, 0.1) as usize;
    s.units[b].yaw = 0.0;
    let long = DEFS[BEAST as usize].long;
    let under = s.spawn(1, 4, 203.0, 256.0 + long, 0.1) as usize;
    let by = s.spawn(1, 4, 209.0, 256.0 + long, 0.1) as usize;
    let friend = s.spawn(0, 4, 197.0, 256.0 + long, 0.1) as usize;
    let (g, wide) = (s.units[b].pos, DEFS[BEAST as usize].wide);
    for (j, x) in [(under, wide * 0.5), (by, wide * 0.5 + 6.0), (friend, -wide * 0.5)] {
        s.units[j].pos = [g[0] + x, g[1], g[2] + long];
    }
    s.coarse.rebuild(&s.units, s.player.id);
    let mut u = s.units[b];
    s.raise(b, &u, true, false);
    let land = s.terrain.clone();
    let hp = [s.units[by].hp, s.units[friend].hp];
    for _ in 0..80 {
        s.deed(b, &mut u, &land, b as u32);
    }
    assert!(!s.units[under].alive);
    assert!(s.units[by].hp < hp[0] && s.units[by].shove != [0.0; 2]);
    assert!(s.units[friend].hp == hp[1] && s.units[friend].shove != [0.0; 2]);
    s.raise(b, &u, true, false);
    assert!(s.tread_pose(b).is_none(), "a long wait between two");
}

#[test]
fn two_giants_step_apart_tail_and_all() {
    let mut s = field();
    s.towers = [[0.0, -6.6, 0.0, -8.8, 31.0, 1.4]; 2];
    let a = s.spawn(0, BEAST, 200.0, 256.0, 0.1) as usize;
    let b = s.spawn(1, BEAST, 200.0, 256.0, 0.1) as usize;
    (s.units[a].yaw, s.units[b].yaw) = (0.0, std::f32::consts::FRAC_PI_2);
    s.units[b].pos = [209.0, 0.0, 247.0]; // across the lookout at its back
    s.beasts = vec![a as u32, b as u32];
    let push = s.apart(a, &s.units[a]);
    assert!(push != [0.0; 2], "{push:?}");
}

/// Two rushes bring a piece down; a gap of one is too narrow; a bot widens it to three and walks in.
#[test]
fn giants_ram_their_way_in() {
    let mut s = siege();
    let team = 1 - s.owners[0];
    let pieces = s.terrain.works.pieces.clone();
    let c = s.terrain.works.castles[0].clone();
    let long = DEFS[BEAST as usize].long;
    let beside = |k: usize| (0..pieces.len()).filter(|j| *j != k && siege::soft(pieces[*j].id) && dist2(&pieces[*j].pos, &pieces[k].pos) < tread::NEIGHBOUR * tread::NEIGHBOUR).count();
    let spot = |s: &Sim, k: usize, d: f32| {
        let p = pieces[k].pos;
        let (out, _, _) = s.face_of(k, &[p[0] * 2.0 - c.centre.0, 0.0, p[2] * 2.0 - c.centre.1]);
        ([p[0] + out[0] * d, p[2] + out[1] * d], out)
    };
    let k = (0..pieces.len()).find(|k| pieces[*k].castle == 0 && siege::soft(pieces[*k].id) && beside(*k) >= 2 && [long + 6.0, long + 16.0].iter().all(|d| { let q = spot(&s, *k, *d).0; !s.terrain.is_blocked(q[0], q[1]) })).expect("a stretch with open ground");
    let (q, out) = spot(&s, k, long + 6.0);
    let b = s.spawn(team, BEAST, q[0], q[1], 0.1) as usize;
    s.units[b].yaw = (-out[0]).atan2(-out[1]);
    s.units[b].pos = [q[0], s.terrain.height(q[0], q[1]), q[1]];
    let whole = s.walls[k];
    let land = s.terrain.clone();
    for n in 0..2 {
        let mut u = s.units[b];
        assert!(s.charge(b, &u, k), "rush {n}");
        for _ in 0..170 {
            s.deed(b, &mut u, &land, b as u32);
        }
        s.units[b] = u;
        assert!((s.walls[k] > 0.0) == (n == 0), "after rush {n}: {} of {whole}", s.walls[k]);
    }
    s.beasts = vec![b as u32];
    let through = [pieces[k].pos[0] + out[0] * 4.0, 0.0, pieces[k].pos[2] + out[1] * 4.0];
    let at = [pieces[k].pos[0], 0.0, pieces[k].pos[2]];
    assert!(s.narrow(&through, &at), "one piece is too narrow");
    // Now on its own.
    let mut got_in = None;
    for t in 0..30 * 240 {
        let m = s.game.as_mut().unwrap();
        let (goal, squad) = (m.flags.iter().position(|f| f.pos == c.flag).expect("its flag"), s.units[b].squad);
        if squad as usize >= m.squads.len() || m.squads[squad as usize].team != team {
            s.units[b].squad = m.squads.iter().position(|q| q.team == team).expect("a squad") as _;
        }
        m.squads[s.units[b].squad as usize].goal = goal;
        s.step();
        let u = &s.units[b];
        if (u.pos[0] - c.centre.0).abs().max((u.pos[2] - c.centre.1).abs()) < c.half - 14.0 {
            got_in = Some(t / 30);
            break;
        }
    }
    let down = (0..pieces.len()).filter(|k| siege::soft(pieces[*k].id) && s.walls[*k] <= 0.0).count();
    println!("in after {got_in:?} s, {down} stretches down, at {:?}", s.units[b].pos);
    assert!(got_in.is_some() && down >= 3);
}

#[test]
fn the_reins_keep_a_pace_and_the_eyes_are_free() {
    let mut s = field();
    s.towers = [[0.0, -6.6, 0.0, -8.8, 31.0, 1.4]; 2];
    assert!(s.enter(BEAST, 0) && s.player.reins);
    let b = s.driven().unwrap();
    let yaw = s.units[b].yaw;
    let w = [yaw.sin(), yaw.cos()];
    // A tap forward, then nothing while he looks the other way.
    s.player.input = Input { walk: w, yaw, ..Default::default() };
    s.step();
    s.player.input = Input { yaw: yaw + 3.0, ..Default::default() };
    for _ in 0..150 {
        s.step();
    }
    let u = &s.units[b];
    assert!(s.player.pace == 1 && u.vel[0].hypot(u.vel[1]) > 2.0 && (u.yaw - yaw).abs() < 0.3, "{} {:?}", s.player.pace, u.vel);
    // Up to the lookout: it walks on; back at the reins he halts it.
    let id = s.player.id as usize;
    let mut me = s.units[id];
    assert_eq!(s.at_hand(&me).0, 10);
    s.handle(&mut me);
    s.units[id] = me;
    for _ in 0..60 {
        s.step();
    }
    assert!(!s.player.reins && s.driven() == Some(b) && s.units[b].vel[0].hypot(s.units[b].vel[1]) > 2.0);
    let mut me = s.units[id];
    assert_eq!(s.at_hand(&me).0, 11);
    s.handle(&mut me);
    s.units[id] = me;
    assert!(s.player.reins);
}
