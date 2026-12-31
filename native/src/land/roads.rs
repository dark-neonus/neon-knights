//! The roads of the ground picture as one bit a cell: whoever walks or rides there is quicker, and the ways prefer them.
use super::world::Terrain;

/// Speed on a road against speed beside it.
pub const ROAD_PACE: f32 = 1.5;
/// A pixel of the picture's road channel counts from this strength: trodden ground around a camp or shrine is less.
const PAVED: u8 = 190;

impl Terrain {
    /// `mask`: `side` by `side` pixels of four channels, roads in the first; see `_paths` in world_view.gd.
    pub fn set_roads(&mut self, mask: &[u8], side: usize) {
        if side == 0 || mask.len() < side * side * 4 {
            return;
        }
        let at = |c: usize| (c * side + side / 2) / self.n;
        self.road = (0..self.n * self.n).map(|c| mask[(at(c / self.n) * side + at(c % self.n)) * 4] > PAVED).collect();
        self.repath();
    }

    pub fn on_road(&self, x: f32, z: f32) -> bool {
        self.road.get(self.cell(x, z)) == Some(&true)
    }
}

#[cfg(test)]
#[test]
fn a_road_is_quicker_and_the_way_takes_it() {
    let mut t = crate::land::world::Map::load("L01", 3).terrain;
    let side = t.n;
    // A road right across the middle of the land.
    let mut mask = vec![0u8; side * side * 4];
    for x in 0..side {
        mask[(side / 2 * side + x) * 4] = 255;
    }
    assert!(!t.on_road(t.size / 2.0, t.size / 2.0));
    let z = (side / 2) as f32 * t.size / side as f32 + 0.5 * t.size / side as f32;
    let before = t.flow_field((t.size * 0.8, z), f32::MAX);
    t.set_roads(&mask, side);
    assert!(t.on_road(t.size / 2.0, z) && !t.on_road(t.size / 2.0, z + 20.0));
    let after = t.flow_field((t.size * 0.8, z), f32::MAX);
    let from = [t.size * 0.3, 0.0, z + 8.0];
    let (a, b) = (t.follow(&before, &from), t.follow(&after, &from));
    assert!(b[1] <= a[1] + 1e-3 && b[1] < -0.2, "no turn towards the road: {a:?} {b:?}");
}
