//! What the records of battles (game/battle/footprint.gd) take from the simulation.
use super::*;

impl Sim {
    /// See `footprint` in lib.rs.
    pub fn footprint(&self) -> Vec<u8> {
        let squads = self.game.as_ref().map(|m| &m.squads);
        let mut out = Vec::with_capacity(self.units.len() * 8);
        for (i, u) in self.units.iter().enumerate().filter(|(_, u)| u.alive && u.team < 2 && !civil(u)) {
            let place = |v: f32| ((v * 20.0).clamp(0.0, 65535.0) as u16).to_le_bytes();
            let (x, z) = (place(u.pos[0]), place(u.pos[2]));
            let health = (100.0 * u.hp / DEFS[u.kind as usize].hp).clamp(0.0, 255.0) as u8;
            let job = squads.and_then(|s| s.get(u.squad as usize)).map_or(255, |s| s.job);
            let busy = (u.strike >= 0.0 || u.cooldown > 0.0) as u8 + 2 * (i as u32 == self.player.id) as u8;
            out.extend([u.kind + 128 * u.team, health, x[0], x[1], z[0], z[1], job, busy]);
        }
        out
    }

    pub fn plans(&self) -> Vec<i32> {
        self.game.as_ref().map_or(vec![], |m| m.schemes.iter().flat_map(|s| [s.kind as i32, s.goal as i32, s.other as i32]).collect())
    }
}
