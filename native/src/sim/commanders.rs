//! The commanders a side can be given. Every way of leading that was ever written stays here under a name of its own;
//! what they look like and what is told about them is in game/ui/pages/setup/commanders.gd.
use super::*;
use super::marshal::Habits;

pub struct Commander {
    pub key: &'static str,
    /// Plans of `brain.rs` instead of the first ones of `mind.rs`.
    brain: bool,
    /// The whole field army as one body, see fist.rs.
    fist: bool,
    habits: Option<Habits>,
}

const TIDE: Habits = Habits { wave: 24, hold: 14.0, odds: 1.1, help: 280.0, enough: 2.2, back: 0.7, near: 0.0, mass: 0.0, grab: 0.0 };

/// In the order they were written. A better one of the same kind gets the same name and the next number.
pub const ALL: [Commander; 5] = [
    Commander { key: "malachar", brain: false, fist: false, habits: None },
    Commander { key: "ozymar", brain: true, fist: false, habits: None },
    Commander { key: "kragmar", brain: true, fist: true, habits: None },
    Commander { key: "thalassar", brain: false, fist: false, habits: Some(TIDE) },
    Commander { key: "thalassar2", brain: false, fist: false, habits: Some(Habits { grab: 0.25, ..TIDE }) },
];

impl Sim {
    /// Who leads a side, by key; an unknown one changes nothing. May be called before or after the start.
    pub fn set_commander(&mut self, team: usize, key: &str) -> bool {
        let Some(c) = ALL.iter().find(|c| c.key == key) else { return false };
        (self.old_mind[team], self.fist[team], self.marshal[team]) = (!c.brain, c.fist, c.habits);
        true
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn every_commander_has_his_own_key_and_can_lead() {
        for (i, c) in ALL.iter().enumerate() {
            assert!(ALL[..i].iter().all(|o| o.key != c.key), "{} twice", c.key);
        }
        for pair in ALL.windows(2) {
            let run = || {
                let m = crate::land::world::Map::of("L01", 5, [0; 2]);
                let mut s = Sim::new(m.terrain, m.bases);
                s.set_sides([0; 2], 1.0);
                s.hold(&m.owners);
                (s.mode, s.level) = (1, 3);
                s.lay_places(&m.flags);
                assert!(s.set_commander(0, pair[0].key) && s.set_commander(1, pair[1].key) && !s.set_commander(0, "nobody"));
                s.start(&m.flags, [60; 2], &[0.5, 0.3, 0.2], [60; 2], 400.0);
                (0..30 * 60).for_each(|_| { s.step(); s.events.clear(); });
                let moved = [0u8, 1].map(|t| s.units.iter().filter(|u| u.alive && u.team == t && off(u.pos, m.bases[t as usize]) > 60.0).count());
                (moved, s.units.iter().map(|u| u.pos[0].to_bits() as u64).sum::<u64>())
            };
            let a = run();
            assert!(a.0[0] > 10 && a.0[1] > 10, "{} and {} stay at home: {:?}", pair[0].key, pair[1].key, a.0);
            assert_eq!(a, run(), "the same battle twice");
        }
    }

    fn off(p: [f32; 3], b: (f32, f32)) -> f32 {
        (p[0] - b.0).hypot(p[2] - b.1)
    }
}
