//! A squad's enemy can die and lose his slot before the squad looks again (the crash of round 15).
use super::*;

#[test]
fn a_freed_enemy_is_forgotten_and_never_read() {
    let m = crate::land::world::Map::load("L01", 3);
    let mut s = Sim::new(m.terrain, m.bases);
    let mut pikes = vec![0u32; KINDS];
    (pikes[PIKEMAN as usize], pikes[groups::CAPTAIN as usize]) = (60, 2);
    s.start_counts(&m.flags, [pikes, vec![40]], [0; 2], 1e9);
    for _ in 0..31 {
        s.step(); // the captains take their men
    }
    assert!((0..s.units.len()).any(|i| s.units[i].kind == PIKEMAN && s.group(&s.units[i]).is_some()), "no pikeman with a captain");
    let foe = (0..s.units.len()).find(|i| s.units[*i].team == 1 && s.units[*i].alive).unwrap();
    // As the free loop of `step` leaves him, between two looks of the captains.
    for q in &mut s.game.as_mut().unwrap().squads {
        q.foe = foe as u32;
    }
    (s.units[foe].alive, s.units[foe].kind) = (false, u8::MAX);
    s.tick = 1;
    s.step();
    s.step();
    // And the slot freed by the step itself is taken off every squad.
    let gone = (0..s.units.len()).find(|i| s.units[*i].team == 1 && s.units[*i].alive).unwrap() as u32;
    s.crumble(gone as usize);
    s.units[gone as usize].died = 0;
    s.tick = 1000;
    s.game.as_mut().unwrap().squads.iter_mut().for_each(|q| q.foe = gone);
    s.step();
    assert!(s.game.as_ref().unwrap().squads.iter().all(|q| q.foe != gone || s.units[gone as usize].alive));
}

#[test]
fn nobody_enters_as_an_unknown_kind() {
    let m = crate::land::world::Map::load("L01", 3);
    let mut s = Sim::new(m.terrain, m.bases);
    s.start_counts(&m.flags, [vec![20], vec![20]], [0; 2], 1e9);
    assert!(!s.enter(u8::MAX, 0) && !s.enter(KINDS as u8, 0));
    assert!(s.units.iter().all(|u| (u.kind as usize) < KINDS));
}
