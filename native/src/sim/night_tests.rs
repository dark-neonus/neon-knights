//! Rules of the senses and lights by night: how far a man is made out, and how wide a torch lights.
use super::*;

/// A man alone at midnight, and the metres at which he is made out.
fn midnight() -> (Sim, usize, f32, f32) {
    let m = crate::land::world::Map::load("L03", 7);
    let mut s = Sim::new(m.terrain, m.bases);
    let (x, z) = m.bases[0];
    let t = s.spawn(1, 0, x, z, 0.0) as usize;
    s.set_dark(1.0);
    (s, t, x, z)
}

#[test]
fn the_dark_hides_as_from_the_player() {
    let (mut s, t, x, z) = midnight();
    s.relight();
    let still = s.shows(&s.units[t]);
    assert!((12.0..28.0).contains(&still), "unlit and still: {still}");
    s.units[t].vel = [4.0, 0.0];
    assert!(s.shows(&s.units[t]) > still, "running gives away");
    s.units[t].vel = [0.0; 2];
    s.place_torch(x + 7.0, z, 0, 0);
    s.relight();
    assert!(s.shows(&s.units[t]) > still * 2.0, "seven metres from a torch he stands in its light");
    s.torches.placed.clear();
    s.place_torch(x + 45.0, z, 0, 0);
    s.relight();
    assert!(s.shows(&s.units[t]) < still * 1.1, "far from it he is hidden");
}
