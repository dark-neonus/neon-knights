//! The human paladin's size.
use super::*;

#[test]
fn only_the_human_paladin_is_bigger() {
    let m = crate::land::world::Map::of("L01", 5, [0, 1]);
    let mut s = Sim::new(m.terrain, m.bases);
    s.set_sides([0, 1], 1.0);
    let (own, elf) = (s.spawn(0, PALADIN, 100.0, 100.0, 0.0) as usize, s.spawn(1, PALADIN, 110.0, 100.0, 0.0) as usize);
    assert_eq!(s.shape(own).tall, s.shape(elf).tall * BIG_PALADIN);
    assert_eq!(s.shape(own).wide, DEFS[PALADIN as usize].wide * BIG_PALADIN);
    assert!(s.defs[0][PALADIN as usize].range > s.defs[1][PALADIN as usize].range);
}
