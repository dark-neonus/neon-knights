//! Where the time of a tick goes. Off unless a benchmark switches it on.
use super::*;
use std::time::Instant;

pub const GRID: usize = 0;
pub const MATCH: usize = 1;
pub const SIEGE: usize = 2;
pub const BEASTS: usize = 3;
pub const MEN: usize = 4;
pub const PLAYER: usize = 5;
pub const ACTS: usize = 6;
pub const ARROWS: usize = 7;
pub const PARTS: [&str; 8] = ["grid", "match", "siege", "beasts", "men", "player", "acts", "arrows"];

#[derive(Default)]
pub struct Probe {
    pub on: bool,
    last: Option<Instant>,
    /// Seconds spent in each of `PARTS`.
    pub spent: [f64; PARTS.len()],
}

impl Probe {
    pub(super) fn start(&mut self) {
        self.last = self.on.then(Instant::now);
    }

    pub(super) fn lap(&mut self, part: usize) {
        if let Some(last) = self.last {
            let now = Instant::now();
            self.spent[part] += (now - last).as_secs_f64();
            self.last = Some(now);
        }
    }
}

impl Sim {
    /// `NK_TICKS=20`: tells every step longer than so many milliseconds, and where its time went.
    pub(super) fn tell_slow(&mut self, before: [f64; PARTS.len()], from: Instant) {
        static MOST: std::sync::OnceLock<Option<f64>> = std::sync::OnceLock::new();
        let Some(most) = *MOST.get_or_init(|| std::env::var("NK_TICKS").ok()?.parse().ok()) else { return };
        self.probe.on = true;
        let all = from.elapsed().as_secs_f64() * 1000.0;
        if all > most {
            let parts: Vec<_> = (0..PARTS.len()).map(|k| (PARTS[k], (self.probe.spent[k] - before[k]) * 1000.0)).filter(|p| p.1 > 1.0).map(|p| format!("{} {:.0}", p.0, p.1)).collect();
            eprintln!("slow step {}: {all:.0} ms | {}", self.tick, parts.join(", "));
        }
    }

    /// For benchmarks: puts `share` of both armies face to face at a flag, so that no minutes of marching have to be waited for.
    pub fn clash(&mut self, flag: usize, share: f32) {
        let Some(at) = self.game.as_ref().and_then(|m| m.flags.get(flag)).map(|f| f.pos) else { return };
        for i in 0..self.units.len() {
            let u = self.units[i];
            if !u.alive || u.squad == NONE || u.post != NONE || (u.squad % 20) as f32 >= share * 20.0 || i as u32 == self.player.id {
                continue;
            }
            let away = (self.base[u.team as usize].0 - at.0).signum();
            for _ in 0..30 {
                let (x, z) = (at.0 + away * (8.0 + 75.0 * self.rand()), at.1 + 160.0 * (self.rand() - 0.5));
                if !self.terrain.is_blocked(x, z) && self.flow[u.team as usize].ground[self.terrain.cell(x, z)] != 0 {
                    let u = &mut self.units[i];
                    u.pos = [x, self.terrain.height(x, z), z];
                    u.prev = u.pos;
                    break;
                }
            }
        }
    }
}
