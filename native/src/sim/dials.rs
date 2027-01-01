//! The dials of the balance: the numbers `scripts/balance.py` may turn. Read once per process from the JSON file named by
//! NK_DIALS ({"name": value}); without it these defaults hold and the game is unchanged. `balance.py apply` rewrites the table.
use std::sync::OnceLock;
use std::sync::atomic::{AtomicBool, Ordering};

/// Name, default, lowest and highest value a search may try.
#[rustfmt::skip]
pub const TABLE: [(&str, f32, f32, f32); 47] = [
    ("siege.wait", 1200.0, 400.0, 2400.0),
    ("siege.home.human", 0.33, 0.15, 0.8),
    ("siege.home.elf", 0.27, 0.15, 0.8),
    ("siege.home.necro", 0.3, 0.15, 0.8),
    ("siege.hard", 3.0, 1.0, 4.5),
    ("siege.rout", 0.05, 0.02, 0.15),
    ("siege.wall_hp.human", 16000.0, 5000.0, 30000.0),
    ("siege.wall_hp.elf", 6400.0, 3000.0, 20000.0),
    ("siege.wall_hp.necro", 16000.0, 5000.0, 30000.0),
    ("siege.wall_harm", 0.5, 0.2, 1.2),
    ("shot.harm", 1.0, 0.5, 1.6),
    ("shot.scatter", 1.0, 0.5, 2.0),
    ("engine.harm", 1.0, 0.5, 1.8),
    ("power.human.hp", 1.0, 0.75, 1.3),
    ("power.human.harm", 1.0, 0.75, 1.3),
    ("power.elf.hp", 1.07, 0.75, 1.3),
    ("power.elf.harm", 1.0, 0.75, 1.3),
    ("power.necro.hp", 0.98, 0.75, 1.3),
    ("power.necro.harm", 1.0, 0.75, 1.3),
    ("power.u01.hp", 1.25, 0.7, 1.4),
    ("power.u01.harm", 1.25, 0.7, 1.4),
    ("power.u02.hp", 1.12, 0.7, 1.4),
    ("power.u02.harm", 1.12, 0.7, 1.4),
    ("power.u03.hp", 1.0, 0.7, 1.4),
    ("power.u03.harm", 1.0, 0.7, 1.4),
    ("power.u04.hp", 1.0, 0.7, 1.4),
    ("power.u04.harm", 1.0, 0.7, 1.4),
    ("power.u05.hp", 1.12, 0.7, 1.4),
    ("power.u05.harm", 1.12, 0.7, 1.4),
    ("power.u06.hp", 1.0, 0.7, 1.4),
    ("power.u06.harm", 1.0, 0.7, 1.4),
    ("power.u07.hp", 1.0, 0.7, 1.4),
    ("power.u07.harm", 1.0, 0.7, 1.4),
    ("power.u08.hp", 1.3, 0.7, 1.4),
    ("power.u08.harm", 1.4, 0.7, 1.4),
    ("power.u09.hp", 1.0, 0.7, 1.4),
    ("power.u09.harm", 1.0, 0.7, 1.4),
    ("power.u10.hp", 1.0, 0.7, 1.4),
    ("power.u10.harm", 1.0, 0.7, 1.4),
    ("power.u11.hp", 1.0, 0.7, 1.4),
    ("power.u11.harm", 1.0, 0.7, 1.4),
    ("power.u13.hp", 1.0, 0.7, 1.4),
    ("power.u13.harm", 1.0, 0.7, 1.4),
    ("power.u14.hp", 1.0, 0.7, 1.4),
    ("power.u14.harm", 1.0, 0.7, 1.4),
    ("power.u18.hp", 1.1, 0.7, 1.4),
    ("power.u18.harm", 1.1, 0.7, 1.4),
];

pub const WAIT: usize = 0;
pub const HOME: usize = 1;
pub const HARD: usize = 4;
pub const ROUT: usize = 5;
pub const WALL_HP: usize = 6;
pub const WALL_HARM: usize = 9;
pub const SHOT_HARM: usize = 10;
pub const SHOT_SCATTER: usize = 11;
pub const ENGINE_HARM: usize = 12;
pub const PEOPLE: usize = 13;
/// Where the kinds of unit begin: health and harm of each, in this order.
pub const UNIT: usize = 19;
pub const UNITS: [usize; 14] = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 13, 17];

static SET: OnceLock<[f32; TABLE.len()]> = OnceLock::new();

#[inline]
pub fn dial(i: usize) -> f32 {
    SET.get_or_init(load)[i]
}

fn load() -> [f32; TABLE.len()] {
    let mut set = TABLE.map(|d| d.1);
    if let Some(file) = std::env::var_os("NK_DIALS") {
        let text = std::fs::read_to_string(&file).expect("NK_DIALS is not readable");
        let new: std::collections::BTreeMap<String, f32> = serde_json::from_str(&text).expect("NK_DIALS is not {name: value}");
        for (name, v) in new {
            set[TABLE.iter().position(|d| d.0 == name).unwrap_or_else(|| panic!("no dial {name}"))] = v;
        }
    }
    set
}

/// Every battle on its own thread, as the balance runner wants it: the men are not shared among the crew.
static SOLO: AtomicBool = AtomicBool::new(false);
pub fn set_solo() {
    SOLO.store(true, Ordering::Relaxed);
}
pub(super) fn solo() -> bool {
    // Many tests fight at once: a crew for each small battle costs more in waiting than it saves.
    #[cfg(test)]
    if !CREWED.get() {
        return true;
    }
    SOLO.load(Ordering::Relaxed)
}
#[cfg(test)]
thread_local! {
    /// Set by a test whose battles shall be shared among the crew as in the game.
    pub static CREWED: std::cell::Cell<bool> = const { std::cell::Cell::new(false) };
}
