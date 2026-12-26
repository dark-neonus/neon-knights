//! Who gets a sign above his head.
use crate::sim::{BEAST, DEFS, NONE, Sim};
use godot::prelude::*;

/// Signs for each team; hud/marks.gd has room for twice as many.
const SLOTS: usize = 1000;
/// Farthest signs, in metres. Less while too many stand around the player.
const REACH: f32 = 320.0;
const EMPTY: Vector3 = Vector3::new(0.0, -2000.0, 0.0);

#[derive(Default)]
pub struct Marks {
    reach: f32,
    /// Who has each place, with his seed because numbers are used again.
    place: Vec<Option<(u32, u32)>>,
    /// Place of every unit, or NONE.
    of: Vec<u32>,
}

impl Marks {
    pub fn follow(&mut self, s: &Sim, team: u8, eye: Vector3) -> PackedVector3Array {
        self.of.clear();
        self.of.resize(s.units.len(), NONE);
        let reach = self.reach.max(20.0);
        let far = |p: &[f32; 3]| Vector3::from_array(*p).distance_to(eye);
        let mut free = vec![];
        for (k, p) in self.place.iter_mut().enumerate() {
            match *p {
                Some((i, seed)) if s.units.get(i as usize).is_some_and(|u| u.alive && u.seed == seed && u.team == team && far(&u.pos) < reach * 1.05) && i != s.player.id => self.of[i as usize] = k as u32,
                _ => {
                    *p = None;
                    free.push(k);
                }
            }
        }
        free.reverse();
        let mut left = 0;
        for (i, u) in s.units.iter().enumerate() {
            if u.alive && u.team == team && u.kind != BEAST && self.of[i] == NONE && i as u32 != s.player.id && far(&u.pos) < reach {
                match free.pop() {
                    Some(k) => self.place[k] = Some((i as u32, u.seed)),
                    // In steps, for the places of the enemies come after those of the own men.
                    None if self.place.len() < SLOTS => {
                        self.place.push(Some((i as u32, u.seed)));
                        let n = self.place.len();
                        self.place.resize(n.next_multiple_of(100), None);
                        free.extend((n..self.place.len()).rev());
                    }
                    None => left += 1,
                }
            }
        }
        self.reach = if left > 0 { reach * 0.9 } else { (reach * 1.02).min(REACH) };
        self.place.iter().map(|p| p.map_or(EMPTY, |(i, _)| {
            let u = &s.units[i as usize];
            Vector3::new(u.pos[0], u.pos[1] + DEFS[u.kind as usize].tall * 1.08 + 0.22, u.pos[2])
        })).collect()
    }
}
