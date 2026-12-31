//! What a piece of a castle covers, and what its fall does to the walking graph.
use super::*;

/// Walls, stairs, gatehouse, towers: what a blow meets first and what needs a lot.
pub fn structural(id: &str) -> bool {
    matches!(id, "B01" | "B02" | "B03" | "B04" | "B05" | "B07" | "B08" | "B09" | "B10" | "B22" | "B30" | "B32") || span(id)
}

/// Bridges in the air over a castle, and their piers.
pub fn span(id: &str) -> bool {
    matches!(id, "B19" | "B20" | "B21" | "B31" | "B33")
}

/// A new way in for an army once it is down.
pub fn opens(id: &str) -> bool {
    matches!(id, "B01" | "B02" | "B03" | "B05" | "B07" | "B08" | "B10" | "B22" | "B30")
}

impl Piece {
    /// Middle and half size of the ground under it, in its own measures (x along, z outwards).
    pub fn foot(&self) -> [f32; 4] {
        let s = self.scale;
        let [x, z, w, d] = match self.id {
            "B01" | "B02" | "B03" | "B30" => [0.0, 0.0, 4.0, THICK + 1.0],
            "B04" => return [-9.0 * s[0], -THICK - BROAD / 2.0, 17.0 * s[0], 3.0],
            "B05" => [0.0, 0.0, 14.0, 8.0],
            "B07" | "B22" => [0.0, 0.0, 8.0, 8.0],
            "B08" => [0.0, 7.0, 5.0, 5.5],
            "B09" | "B32" => [0.0, 0.0, 6.0, 6.0],
            "B10" => [0.0, 0.0, 9.0, 5.0],
            "B18" => [0.0, 0.0, 13.0, 15.0],
            "B19" => [0.0, 0.0, 9.0, 29.0],
            "B20" | "B21" | "B33" => [0.0, 0.0, 8.0, 2.6],
            "B23" => [0.0, 0.0, 21.0, 18.0],
            "B24" => [0.0, 0.0, 5.0, 8.0],
            "B25" => [0.0, 0.0, 8.0, 6.0],
            "B26" | "B27" => [0.0, 0.0, 7.0, 5.0],
            "B11" | "B12" | "B13" | "B17" | "B28" | "B29" => [0.0, 0.0, 4.0, 3.2],
            "B14" | "B15" | "B16" | "B31" => [0.0, 0.0, 3.0, 3.0],
            "D08" => [0.0, 0.0, 9.5, 6.5],
            "D11" => [0.0, 0.0, 13.0, 9.0],
            "D19" => [0.0, 0.0, 5.5, 1.5],
            _ => [0.0, 0.0, 1.5, 1.5],
        };
        [x * s[0], z * s[2], w * s[0], d * s[2]]
    }

    /// A place in its own measures.
    fn local(&self, x: f32, z: f32) -> (f32, f32) {
        local((self.pos[0], self.pos[2]), self.yaw.to_radians().sin_cos(), x, z)
    }

    /// Metres from a place to the ground under it, 0 within.
    pub fn far(&self, x: f32, z: f32) -> f32 {
        let (f, (lx, lz)) = (self.foot(), self.local(x, z));
        ((lx - f[0]).abs() - f[2]).max(0.0).hypot(((lz - f[1]).abs() - f[3]).max(0.0))
    }
}

impl Terrain {
    /// A piece falls: what stood on its ground is gone, the floors on it end there, the ground is open.
    pub fn breach(&mut self, k: usize) {
        let p = self.works.pieces[k].clone();
        let floors = structural(p.id);
        let f = p.foot();
        let r = (f[0].hypot(f[1]) + f[2].hypot(f[3]) + 3.0) / CELL;
        let (cx, cz) = ((p.pos[0] / CELL) as i32, (p.pos[2] / CELL) as i32);
        let mut cells = vec![];
        for j in cz - r as i32 - 1..=cz + r as i32 + 1 {
            for i in cx - r as i32 - 1..=cx + r as i32 + 1 {
                if i >= 0 && j >= 0 && (i as usize) < self.n && (j as usize) < self.n {
                    cells.push(j as usize * self.n + i as usize);
                }
            }
        }
        let inside = |x: f32, z: f32, more: f32| {
            let (lx, lz) = p.local(x, z);
            (lx - f[0]).abs() <= f[2] + more && (lz - f[1]).abs() <= f[3] + more
        };
        let mut dead = false;
        for c in &cells {
            let mid = self.cell_middle(*c);
            self.trunks[*c].retain(|t| !inside(t[0], t[1], 0.3) || !(p.id.starts_with('D')));
            let Some(mut s) = self.works.site(*c).copied() else { continue };
            // A building that stood here.
            if s.block != NONE {
                let at = self.works.blocks[s.block as usize].at;
                if inside(at.0, at.1, if floors { 3.0 } else { 0.8 }) {
                    s.block = NONE;
                    s.fine = s.deck != NONE || s.ramp != NONE;
                    s.top = f32::MIN;
                    self.built[*c] = false;
                }
            }
            if p.id == "B04" && s.ramp != NONE && inside(mid.0, mid.1, 2.0) {
                let ramp = s.ramp;
                let r = &mut self.works.ramps[ramp as usize];
                (r.entry, r.exit) = (NONE, NONE);
                self.works.castles[p.castle as usize].ramps.retain(|q| *q != ramp);
                s.ramp = NONE;
                s.top = f32::MIN;
                self.built[*c] = false;
            }
            // The floors it carried; a bridge in the air only those at its own height.
            if floors && s.deck != NONE && s.ramp == NONE && inside(mid.0, mid.1, 1.5) && (!span(p.id) || (self.works.decks[s.deck as usize].y - p.pos[1]).abs() < 5.0) {
                let d = s.deck as usize;
                if inside(self.works.decks[d].at.0, self.works.decks[d].at.1, 1.5) {
                    self.works.decks[d].dead = true;
                    dead = true;
                }
                s.deck = NONE;
                if s.block == NONE && !span(p.id) {
                    self.built[*c] = false;
                    s.top = f32::MIN;
                }
            }
            let i = self.works.cell[*c] as usize;
            self.works.sites[i] = s;
        }
        if dead {
            let gone: Vec<bool> = self.works.decks.iter().map(|d| d.dead).collect();
            for d in &mut self.works.decks {
                if d.dead {
                    d.links.clear();
                    d.ground.clear();
                    d.strips.clear();
                } else {
                    d.links.retain(|l| !gone[*l as usize]);
                }
            }
            for s in &mut self.works.sites {
                if s.deck != NONE && gone[s.deck as usize] {
                    s.deck = NONE;
                }
            }
        }
        self.rebuild_blocked();
        routes(&mut self.works, p.castle as usize);
    }
}
