//! Everything in a castle can be broken, and so can the bridges. The hooks are in `siege.rs`.
use super::*;
use crate::land::castle::{self, Piece};
use super::siege::HOUSE;

/// Strength of the small things, and of the great houses as a share of a house.
const PROP: f32 = 150.0;
const GREAT: f32 = 4.0;
/// Harm to those who fall with a wall, and with a gatehouse or tower.
const FALL_HARM: [f32; 2] = [45.0, 80.0];
/// Nobody lives through a bridge that goes down under him.
const DOOM: f32 = 1e9;

impl Sim {
    /// What a piece of a castle withstands. None: it stands for ever (paving; gate doors have their own strength).
    pub(super) fn strength(&self, p: &Piece) -> Option<f32> {
        let race = self.terrain.works.castles[p.castle as usize].race % 3;
        let wall = || dial(dials::WALL_HP + race as usize);
        // The elves build their bridges of wood.
        Some(match p.id {
            _ if p.gate != NONE => return None,
            "D14" | "D15" | "D16" => return None,
            "B01" | "B02" | "B03" | "B04" | "B10" => wall(),
            "B05" => wall() * 1.6,
            "B07" | "B08" | "B09" | "B22" | "B30" | "B32" => wall() * 1.4,
            "B19" => wall() * 1.2,
            "B33" => wall() * 0.4,
            "B20" | "B21" | "B31" => wall() * 0.7,
            "B18" | "B23" => wall() * 2.0,
            "B24" | "B25" | "B26" | "B27" | "B29" => HOUSE * GREAT,
            "D19" => HOUSE,
            id if id.starts_with('D') => PROP,
            _ => HOUSE,
        })
    }

    /// The standing piece of a wall, tower, gatehouse, stair or bridge of the enemy nearest to a place, not further than `r`.
    pub(super) fn wall_piece(&self, team: u8, at: &[f32; 3], r: f32) -> Option<usize> {
        self.terrain.works.pieces.iter().enumerate()
            .filter(|(k, p)| castle::structural(p.id) && self.walls[*k] > 0.0 && self.owners[p.castle as usize] != team && (!castle::span(p.id) || p.id == "B31" || (at[1] - p.pos[1]).abs() < 9.0))
            .map(|(k, p)| (p.far(at[0], at[2]), dist2(at, &p.pos), k)).filter(|q| q.0 < r).min_by(|a, b| a.0.total_cmp(&b.0).then(a.1.total_cmp(&b.1))).map(|q| q.2)
    }

    /// Houses and smaller things that a blast reaches, whoever owns them.
    pub(super) fn things_near(&self, at: &[f32; 3], radius: f32) -> Vec<usize> {
        let reach = radius * 0.6 + 0.5;
        self.terrain.works.pieces.iter().enumerate()
            .filter(|(k, p)| !castle::structural(p.id) && (p.pos[0] - at[0]).abs() < reach + 25.0 && (p.pos[2] - at[2]).abs() < reach + 25.0 && self.walls[*k] > 0.0 && self.walls[*k] < f32::MAX && at[1] < p.pos[1] + 22.0 && p.far(at[0], at[2]) < reach)
            .map(|q| q.0).collect()
    }

    /// Those on a falling piece, and the doors of a falling gatehouse.
    pub(super) fn tumble(&mut self, p: &Piece) {
        let bridge = castle::span(p.id);
        let harm = if bridge { DOOM } else { FALL_HARM[matches!(p.id, "B05" | "B07" | "B08" | "B09" | "B22") as usize] };
        for i in 0..self.units.len() {
            let u = &self.units[i];
            let high = u.pos[1] - p.pos[1];
            let on = if bridge { u.deck != NONE && (-4.0..7.0).contains(&high) } else { high > 3.5 && high < 60.0 };
            if u.alive && on && p.far(u.pos[0], u.pos[2]) < 0.8 {
                self.means = deeds::RUIN;
                self.hurt(i, harm, None, NONE);
                self.means = deeds::BLOW;
            }
        }
        if matches!(p.id, "B05" | "B10") {
            for k in 0..self.gates.len() {
                if dist2(&self.terrain.works.gates[k].pos, &p.pos) < 16.0 {
                    self.hurt_gate(k, f32::MAX);
                }
            }
        }
    }

    /// A blast against the bridges of the land.
    pub(super) fn blast_spans(&mut self, at: &[f32; 3], radius: f32, damage: f32) {
        let mut fallen = vec![];
        for (k, i, left) in self.terrain.strike_spans(at, radius, damage) {
            let (x, z, y) = self.terrain.span_box(k, i);
            let mid = [(x[0] + x[1]) / 2.0, y, (z[0] + z[1]) / 2.0];
            if left <= 0.0 {
                self.terrain.fell_span(k, i, self.base[0], self.base[1]);
            }
            self.tell(What::Wall, mid, -1.0, left);
            if left <= 0.0 {
                fallen.push((x, z));
            }
        }
        if fallen.is_empty() || !Arc::make_mut(&mut self.terrain).drop_spans() {
            return;
        }
        self.turned = true;
        for (x, z) in fallen {
            for i in 0..self.units.len() {
                let u = &self.units[i];
                let p = u.pos;
                if u.alive && (x[0]..=x[1]).contains(&p[0]) && (z[0]..=z[1]).contains(&p[2]) && self.on_span(p) {
                    self.means = deeds::RUIN;
                    self.hurt(i, DOOM, None, NONE);
                    self.means = deeds::BLOW;
                }
            }
        }
    }

    /// Is he on a bridge floor, not under it and not high over it? (The floor is already gone, so ask the arch.)
    fn on_span(&self, p: [f32; 3]) -> bool {
        self.terrain.wild.bridges.iter().any(|b| p[0] >= b.x.0 && p[0] <= b.x.1 && p[2] >= b.z.0 && p[2] <= b.z.1 && (p[1] - b.level(p[0])).abs() < 2.5)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::land::world::Map;

    fn castle() -> Sim {
        let m = Map::of("L03", 7, [0, 0]);
        let mut s = Sim::new(m.terrain, m.bases);
        s.hold(&m.owners);
        s.mode = 5;
        s.start(&m.flags, [60, 0], &[1.0], [0, 60], 500.0);
        s
    }

    fn wait(s: &mut Sim) {
        for _ in 0..2 * 60 + 5 {
            s.step_walls();
            s.tick += 1;
        }
    }

    #[test]
    fn a_side_wall_gatehouse_tower_and_house_fall() {
        let mut s = castle();
        let team = 1 - s.owners[0];
        let pieces = s.terrain.works.pieces.clone();
        for id in ["B03", "B05", "B08", "B11"] {
            let k = pieces.iter().position(|p| p.id == id).unwrap_or_else(|| panic!("no {id}"));
            let p = &pieces[k];
            // Stones at its middle and a little above its foot.
            let f = p.foot();
            let (sin, cos) = p.yaw.to_radians().sin_cos();
            let at = [p.pos[0] + f[0] * cos + f[1] * sin, p.pos[1] + 2.0, p.pos[2] - f[0] * sin + f[1] * cos];
            for _ in 0..600 {
                if s.walls[k] <= 0.0 { break }
                s.burst(at, 5.0, 400.0, team, NONE, None);
            }
            assert!(s.walls[k] <= 0.0, "{id} stands, {}", s.wall_state()[k]);
        }
        let ground = pieces.iter().position(|p| p.id == "B11").unwrap();
        let c = s.terrain.cell(pieces[ground].pos[0], pieces[ground].pos[2]);
        wait(&mut s);
        assert!(!s.terrain.is_blocked(pieces[ground].pos[0], pieces[ground].pos[2]) && s.flow[team as usize].ground.len() > c, "the house still blocks");
        let gate = pieces.iter().find(|p| p.id == "B05").unwrap();
        assert!(s.gates.iter().zip(&s.terrain.works.gates).any(|(g, w)| dist2(&w.pos, &gate.pos) < 16.0 && g.hp <= 0.0), "doors of the gatehouse stand");
    }

    #[test]
    fn a_span_falls_drowns_its_men_and_the_ways_go_round() {
        let (mut s, k) = ["L01", "L02", "L04", "L05", "L06", "L07", "L08"].iter().find_map(|id| {
            let m = Map::of(id, 7, [0, 0]);
            (!m.terrain.wild.bridges.is_empty()).then(|| (Sim::new(m.terrain, m.bases), 0))
        }).expect("a land with a bridge");
        let (x, z, y) = s.terrain.span_box(k, 1);
        let mid = [(x[0] + x[1]) / 2.0, y, (z[0] + z[1]) / 2.0];
        let man = s.spawn(0, 0, mid[0], mid[2], 0.0) as usize;
        s.units[man].pos = mid;
        let cell = s.terrain.cell(mid[0], mid[2]);
        for _ in 0..100 {
            s.blast_spans(&mid, 2.0, 500.0);
        }
        assert!(!s.units[man].alive, "he lives");
        assert!(s.terrain.blocked[cell], "the gap is open");
        assert!(s.turned);
        wait(&mut s);
        assert!(s.flow[0].ground[cell] == 0, "the way still leads over the gap");
        let left = s.terrain.span_state();
        assert!(left.contains(&0.0));
    }

    #[test]
    fn with_every_bridge_down_the_two_sides_still_meet() {
        for id in ["L01", "L02", "L04", "L05", "L06", "L07", "L08"] {
            let m = Map::of(id, 7, [0, 0]);
            if m.terrain.wild.bridges.is_empty() {
                continue;
            }
            let mut s = Sim::new(m.terrain, m.bases);
            let (a, b) = (s.base[0], s.base[1]);
            if s.terrain.flow_field(b, f32::MAX).ground[s.terrain.cell(a.0, a.1)] == 0 {
                continue;
            }
            for k in 0..s.terrain.wild.bridges.len() {
                let n = s.terrain.span_hp().len();
                for i in 0..n {
                    let bridge = &s.terrain.wild.bridges[k];
                    let x = bridge.x.0 + 1.0 + 12.0 * i as f32;
                    if x >= bridge.x.1 { break }
                    let at = [x, bridge.level(x), (bridge.z.0 + bridge.z.1) / 2.0];
                    for _ in 0..30 { s.blast_spans(&at, 2.0, 500.0) }
                }
            }
            assert!(!s.terrain.span_state().contains(&1.0), "{id}: a span stands {:?}", s.terrain.span_state());
            assert!(s.terrain.flow_field(b, f32::MAX).ground[s.terrain.cell(a.0, a.1)] != 0, "{id}: the sides are parted");
        }
    }
}
