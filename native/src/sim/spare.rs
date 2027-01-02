//! A fault in the rules must not end the battle: every few seconds a copy is laid aside, and after a fault the battle goes on from it.
use super::*;
use std::collections::VecDeque;
use std::panic::{AssertUnwindSafe, catch_unwind};

/// Ticks between two copies. Copying 3000 men takes half a millisecond.
const EVERY: u32 = 90;
/// Copies that are kept: with the youngest they reach at least twelve seconds back, for reports of bugs.
const KEPT: usize = 5;
/// So many faults within so many ticks played since the first of them, and it is given up.
const PATIENCE: (usize, u32) = (4, 900);

#[derive(Default)]
pub struct Spare {
    copies: VecDeque<Arc<save::Saved>>,
    /// What went wrong, for the log; emptied by whoever reads it.
    pub faults: Vec<String>,
    /// Ticks played since the beginning, also those that were lost; when the last faults happened.
    played: u32,
    when: Vec<u32>,
    /// Nothing helps: time stands still.
    pub over: bool,
}

impl Sim {
    /// `step`, but a fault in it takes the battle back to the last copy instead of ending the game.
    pub fn careful_step(&mut self) {
        if self.spare.over {
            return;
        }
        if self.tick % EVERY == 0 && self.game.is_some() {
            if self.spare.copies.len() >= KEPT {
                self.spare.copies.pop_front();
            }
            let copy = Arc::new(self.copy());
            self.spare.copies.push_back(copy);
        }
        self.spare.played += 1;
        let Err(e) = catch_unwind(AssertUnwindSafe(|| self.step())) else { return };
        let why = e.downcast_ref::<String>().cloned().or_else(|| e.downcast_ref::<&str>().map(|s| s.to_string())).unwrap_or_default();
        self.spare.faults.push(format!("tick {}: {why}", self.tick));
        let now = self.spare.played;
        self.spare.when.retain(|t| now - t < PATIENCE.1);
        self.spare.when.push(now);
        let tries = self.spare.when.len();
        let text = self.spare.copies.back().map(|c| (c.text(), c.flags()));
        // The going back may fail as well, if the fault is in the copy.
        let back = tries < PATIENCE.0 && text.is_some_and(|(t, flags)| catch_unwind(AssertUnwindSafe(|| self.restore(&t, &flags))).unwrap_or(false));
        // Another roll of the dice, or the same would happen again.
        self.rng = (self.rng ^ (now.wrapping_mul(0x9e37_79b9))).max(1);
        self.spare.over = !back;
    }

    /// The battle as it was every three seconds of the last twelve or more, and as it is now: tick and copy, the oldest first.
    pub fn recall(&self) -> Vec<(u32, Arc<save::Saved>)> {
        let now = Arc::new(self.copy());
        self.spare.copies.iter().filter(|c| c.tick() < self.tick).chain([&now]).map(|c| (c.tick(), c.clone())).collect()
    }

    /// For tests: makes the next tick fail.
    pub fn spoil(&mut self) {
        if let Some(u) = self.units.iter_mut().find(|u| u.alive && u.squad != NONE) {
            u.squad = NONE - 1;
        }
    }
}

#[cfg(test)]
#[test]
fn a_fault_does_not_end_the_battle() {
    let m = crate::land::world::Map::load("L01", 5);
    let flags = m.flags.clone();
    let mut s = Sim::new(m.terrain, m.bases);
    s.start(&flags, [120, 120], &[1.0, 1.0, 1.0], [100, 100], 500.0);
    for _ in 0..200 {
        s.careful_step();
    }
    let past = s.recall();
    assert!(past.len() == 4 && past[0].0 == 0 && past[3].0 == 200 && past.iter().all(|(_, c)| c.text().len() > 1000));
    let (men, tick) = (s.units.iter().filter(|u| u.alive).count(), s.tick);
    s.spoil();
    for _ in 0..60 {
        s.careful_step();
        if !s.spare.faults.is_empty() {
            break;
        }
    }
    assert_eq!(s.spare.faults.len(), 1, "the spoiled man was not noticed");
    println!("{}", s.spare.faults[0]);
    assert!(!s.spare.over && s.tick < tick && s.tick + 2 * EVERY > tick, "went back to {} from {tick}", s.tick);
    for _ in 0..600 {
        s.careful_step();
    }
    assert!(s.spare.faults.len() == 1 && !s.spare.over && s.tick > tick);
    assert!(s.units.iter().filter(|u| u.alive).count() * 2 > men);
    // If it happens again and again, time stands still, but the game lives.
    for _ in 0..5 {
        s.spoil();
        for _ in 0..60 {
            s.careful_step();
        }
    }
    assert!(s.spare.over);
    let t = s.tick;
    s.careful_step();
    assert_eq!(s.tick, t);
}
