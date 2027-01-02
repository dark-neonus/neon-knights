use super::*;

/// The wings are the last of the active skills.
const WING_KEY: u8 = magic::ACTIVES as u8;

/// A battle on open land with nobody near the first tower. Its number and the place of it.
fn field() -> (Sim, usize, usize) {
    let m = crate::land::world::Map::load("L01", 7);
    let mut s = Sim::new(m.terrain, m.bases);
    s.lay_places(&m.flags);
    s.start_counts(&m.flags, [vec![1], vec![1]], [0; 2], 1e9);
    let p = s.places.iter().position(|p| p.kind == places::WATCH).unwrap();
    let k = s.terrain.wild.towers.iter().position(|t| s.places[p].at_tower(t)).unwrap();
    (s, k, p)
}

fn foot(s: &Sim, k: usize, n: usize) -> (f32, f32) {
    let (t, a) = (&s.terrain.wild.towers[k], n as f32 * 0.7);
    (t.at.0 + 5.0 * a.sin(), t.at.1 + 5.0 * a.cos())
}

fn put(s: &mut Sim, k: usize, team: u8, kind: u8, n: usize) -> Vec<usize> {
    (0..n).map(|i| { let p = foot(s, k, i); let u = s.spawn(team, kind, p.0, p.1, 0.0) as usize; s.units[u].hp = 1e6; u }).collect()
}

fn run(s: &mut Sim, secs: u32) {
    for _ in 0..secs * 30 {
        s.step();
        s.events.clear();
        s.game.as_mut().unwrap().winner = -1;
    }
}

#[test]
fn bowmen_go_up_and_blades_after_them() {
    let (mut s, k, p) = field();
    let t = s.terrain.wild.towers[k].clone();
    (s.places[p].owner, s.places[p].progress) = (0, 1.0);
    let bows = put(&mut s, k, 0, 2, 7);
    let great = put(&mut s, k, 0, 6, 2);
    let far = s.spawn(1, 0, t.at.0 + 60.0, t.at.1, 0.0) as usize;
    s.units[far].hp = 1e6;
    run(&mut s, 5);
    let up = |s: &Sim, v: &[usize]| v.iter().filter(|i| s.units[**i].aloft()).count();
    assert_eq!(up(&s, &bows), ROOM, "as many bowmen as there is room for");
    assert_eq!(up(&s, &great), 0, "the great men stay below");
    assert!(s.units[bows[0]].pos[1] < t.y + TOWER_TOP + 0.1);
    let arrows = (0..300).any(|_| { s.step(); s.arrows.iter().any(|a| a.from > t.y + TOWER_TOP) });
    assert!(arrows, "they shoot from up there");
    // Enemies below cannot take it while they are up there, and come after them.
    for i in bows.iter().chain(&great) {
        s.units[*i].alive = s.units[*i].aloft();
    }
    let blades = put(&mut s, k, 1, 0, 9);
    run(&mut s, 12);
    assert_eq!(up(&s, &blades), ROOM, "four blades climb after them");
    assert_eq!(s.places[p].owner, 0, "not taken with men on top");
    assert!(bows.iter().any(|i| s.units[*i].hp < 1e6 - 50.0), "blows fall up there");
    for i in &bows {
        s.units[*i].alive = false;
    }
    for _ in 0..14 {
        // Without a squad they would march on to the flags.
        for (n, i) in blades.iter().enumerate().filter(|(_, i)| s.units[**i].mount == 0).collect::<Vec<_>>() {
            let q = foot(&s, k, n);
            s.units[*i].pos = [q.0, t.y, q.1];
        }
        run(&mut s, 1);
    }
    assert_eq!(s.places[p].owner, 1, "taken once they are dead");
    assert_eq!(up(&s, &blades), 0, "and the blades come down");
}

#[test]
fn it_falls_with_all_on_it() {
    let (mut s, k, p) = field();
    let t = s.terrain.wild.towers[k].clone();
    let man = put(&mut s, k, 0, 2, 1)[0];
    (s.units[man].mount, s.units[man].rung, s.units[man].hp) = (PERCH + k as u32, 1.0, 70.0);
    run(&mut s, 1);
    let foot = [t.at.0 + 2.0, t.y + 1.0, t.at.1];
    s.blast_walls(0, &foot, 5.0, 1e5);
    assert!(!s.terrain.wild.towers[k].fallen, "not with friends on top");
    s.blast_walls(1, &foot, 5.0, 1e5);
    assert!(s.terrain.wild.towers[k].fallen && !s.units[man].alive && s.places[p].gone);
    run(&mut s, 4);
    assert!(s.terrain.wild.towers[k].fallen && !s.terrain.is_blocked(t.at.0, t.at.1), "stays fallen when the ways are new");
    assert!(!s.watched(0, t.at.0 + 30.0, t.at.1));
}

#[test]
fn a_hero_climbs_looks_far_and_flies_off() {
    let (mut s, k, _) = field();
    let t = s.terrain.wild.towers[k].clone();
    let p = foot(&s, k, 0);
    let id = s.spawn(0, HERO, p.0, p.1, 0.0);
    s.player.id = id;
    s.magic.heroes[0].id = id;
    s.learn(&[1; magic::SKILL_COUNT]);
    let me = id as usize;
    s.step();
    s.player.input.horse = true;
    run(&mut s, 2);
    assert!(s.units[me].aloft() && (s.units[me].pos[1] - t.y - TOWER_TOP).abs() < 0.1, "one key takes him up: {:?}", s.units[me].pos);
    assert!(s.watched(0, t.at.0 + 130.0, t.at.1), "and shows the land");
    s.player.input.walk = [1.0, 0.0];
    run(&mut s, 3);
    assert!(s.units[me].aloft(), "the rail holds him");
    s.player.input.walk = [0.0; 2];
    s.player.input.horse = true;
    run(&mut s, 2);
    assert!(s.units[me].mount == 0 && s.units[me].pos[1] < t.y + 2.5, "and down again: {:?}", s.units[me].pos);
    s.player.input.horse = true;
    run(&mut s, 2);
    s.magic.heroes[0].cast = WING_KEY;
    run(&mut s, 1);
    assert!(s.units[me].mount == 0 && s.magic.heroes[0].winged, "flies off");
    s.units[me].pos = [t.at.0, t.y + TOWER_TOP + 2.0, t.at.1];
    s.magic.heroes[0].wait = [0.0; magic::ACTIVES];
    s.magic.heroes[0].cast = WING_KEY;
    run(&mut s, 2);
    assert!(s.units[me].aloft(), "lands on it: {:?}", s.units[me].pos);
}

/// From the deck, the lookout, a basket and with the reins in his hands.
#[test]
fn a_hero_leaves_a_giant_by_casting() {
    for (rung, seat, reins) in [(0.0, [1.0, 0.0], false), (1.0, [0.0, -8.8], false), (3.0, [15.0, 3.6], false), (0.0, [0.0, 1.0], true)] {
        for skill in [magic::WINGS, magic::LEAP, magic::BLINK, magic::CHARGE, magic::GIANT, magic::NOVA] {
            let mut s = Sim::new(Terrain::generate(512.0, 7), [(130.0, 256.0), (400.0, 256.0)]);
            (s.decks, s.towers, s.baskets) = ([[4.6, 22.5, 4.5, -2.5]; 2], [[0.0, -6.6, 0.0, -8.8, 31.0, 1.4]; 2], [[15.0, 3.6, 2.85, 1.35]; 2]);
            let b = s.spawn(0, BEAST, 200.0, 256.0, 0.1);
            let id = s.spawn(0, HERO, 200.0, 256.0, 0.1);
            (s.player.id, s.magic.heroes[0].id) = (id, id);
            s.learn(&[1; magic::SKILL_COUNT]);
            let me = id as usize;
            (s.units[me].mount, s.units[me].rung, s.units[me].seat) = (b + 1, rung, seat);
            s.player.input.reins = reins;
            s.step();
            assert!(s.units[me].mount != 0 && s.player.reins == reins);
            s.magic.heroes[0].mana = s.magic.heroes[0].most();
            let k = magic::ACTIVE.iter().position(|a| a.0 == skill).unwrap();
            s.magic.heroes[0].cast = k as u8 + 1;
            for _ in 0..3 {
                s.step();
            }
            assert!(s.magic.heroes[0].wait[k] > 0.0 || s.magic.heroes[0].winged, "skill {skill} at {rung} did nothing");
            assert_eq!(s.units[me].mount == 0, skill != magic::NOVA, "skill {skill} at {rung}");
            assert!(!s.player.reins || skill == magic::NOVA);
            for _ in 0..90 {
                s.step();
            }
            assert!(s.units[me].alive && (skill != magic::WINGS || s.magic.heroes[0].winged), "skill {skill} at {rung}");
        }
    }
}

/// In a cave, on a tower and at a cliff the eyes behind a flyer stay out of the rock.
#[test]
fn the_camera_stays_out_of_rock() {
    let (s, k, _) = field();
    let t = &s.terrain;
    let w = &t.wild.towers[k];
    let (v, turns) = (&t.wild.caves[0], (0..24).map(|i| (i as f32 * 0.2618).sin_cos()));
    let low = t.height(v.at.0, v.at.1);
    let mut held = 0;
    for from in [[v.at.0, low + 2.4, v.at.1], [v.at.0, low + 4.5, v.at.1], [w.at.0, w.y + TOWER_TOP + 2.4, w.at.1], [w.at.0 + 5.0, w.y + 20.0, w.at.1], [w.at.0 + 6.0, w.y + TOWER_TOP + 5.0, w.at.1]] {
        for (a, b) in turns.clone() {
            for up in [-4.0, 0.9, 5.0] {
                let to = [from[0] + a * 7.0, from[1] + up, from[2] + b * 7.0];
                let k = s.camera_room(from, to);
                let p = [0, 1, 2].map(|i| from[i] + (to[i] - from[i]) * k);
                assert!(p[1] > t.height(p[0], p[2]) && !t.rock(p[0], p[2], p[1], 0.0), "in rock at {p:?}, {k}");
                held += (k < 1.0) as u32;
            }
        }
    }
    assert!(held > 60, "only {held} of 360 were held back");
}

/// On foot nobody stands in the wide foot of a tower, and nobody flies into its foot, shaft or head; the ladder and the platform stay in reach.
#[test]
fn nobody_enters_the_stone_of_a_tower() {
    let (mut s, k, me) = field();
    let w = s.terrain.wild.towers[k].clone();
    let wide = |p: &[f32; 3]| (p[0] - w.at.0).abs().max((p[2] - w.at.1).abs());
    for i in 0..16 {
        let (a, b) = (i as f32 * 0.3927).sin_cos();
        let at = [w.at.0 + a * 7.0, w.at.1 + b * 7.0];
        if s.terrain.is_blocked(at[0], at[1]) {
            continue;
        }
        s.units[me].pos = [at[0], s.terrain.height(at[0], at[1]), at[1]];
        s.units[me].prev = s.units[me].pos;
        for _ in 0..60 {
            let terrain = s.terrain.clone();
            super::slide(&mut s.units[me], &terrain, [-a * 6.0, -b * 6.0], false, &[]);
            assert!(wide(&s.units[me].pos) > 3.1, "in the stone at {:?}", s.units[me].pos);
        }
        for h in [1.5, 20.0, TOWER_TOP - 2.5] {
            let mut p = [w.at.0 + a * 9.0, w.y + h, w.at.1 + b * 9.0];
            for _ in 0..30 {
                p = s.fly(&s.terrain, p, [-a * 0.6, 0.0, -b * 0.6]);
                assert!(wide(&p) >= 2.2, "flew into it at {p:?}");
            }
        }
    }
}
