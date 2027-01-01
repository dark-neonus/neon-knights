//! Round 13: riders go round the flank after mages and archers who stand open, pikemen put themselves between
//! (decided squad by squad once a second); shields of running soldiers against arrows; a nearer start for small armies.
use super::*;

/// Kinds with a blade who stand in the way of riders and run at bowmen: swordsman, legionary, knight, heavy knight.
const BLADES: [u8; 4] = [0, 1, 4, 5];
/// Share of an arrow's or bolt's harm that reaches one of them while he runs at the bowman.
const RUNNING: f32 = 0.75;
/// Riders: how far they look for prey, how wide they swing, how long one hunt lasts and the rest after it (seconds).
const PREY_FAR: f32 = 160.0;
const SWING: f32 = 35.0;
const HUNT_TIME: u32 = 14 * 30;
const HUNT_REST: u32 = 25 * 30;
/// Bowmen are open with fewer than one blade or pike within this far (m) for every two of them.
const GUARDED: f32 = 14.0;
/// Pikemen notice riders this near their bowmen, come from this far, and stand this far before them.
const NOTICE: f32 = 65.0;
const HELP: f32 = 50.0;
const BEFORE_THEM: f32 = 9.0;
/// Start: armies of up to `SMALL_ARMY` a side begin with their camps this far apart (m), from `LARGE_ARMY` at their bases.
const NEAR_START: f32 = 500.0;
const SMALL_ARMY: u32 = 600;
const LARGE_ARMY: u32 = 3000;

fn off(a: (f32, f32), b: (f32, f32)) -> f32 {
    (a.0 - b.0).hypot(a.1 - b.1)
}

impl Sim {
    /// What an arrow does to this man, as a share.
    pub(super) fn braced(&self, i: usize, by: u32, from: Option<[f32; 3]>) -> f32 {
        let u = &self.units[i];
        let runs = self.shot && i as u32 != self.player.id && BLADES.contains(&u.kind) && u.anim == ANIM_RUN;
        let bow = self.units.get(by as usize).is_some_and(|a| matches!(a.kind, 2 | 3));
        if runs && bow && from.is_some_and(|f| ahead_of(u, &f) > 0.0) { RUNNING } else { 1.0 }
    }

    /// How far each side starts before its base: small armies need not walk for minutes. Sieges stay as they are.
    pub(super) fn head_start(&self, army: u32) -> [(f32, f32); 2] {
        let [a, b] = self.base;
        let far = off(a, b);
        if !self.owners.is_empty() || self.camps.is_some() || far <= NEAR_START {
            return [(0.0, 0.0); 2];
        }
        let t = (army.saturating_sub(SMALL_ARMY) as f32 / (LARGE_ARMY - SMALL_ARMY) as f32).min(1.0);
        let gap = NEAR_START + (far - NEAR_START) * t * t * (3.0 - 2.0 * t);
        let k = (far - gap) * 0.5 / far;
        let step = ((b.0 - a.0) * k, (b.1 - a.1) * k);
        [step, (-step.0, -step.1)]
    }

    /// Once a second: who rides after whom, and which pikemen go between.
    pub(super) fn flank(&mut self, m: &mut Match) {
        // Per squad: riders, mages and archers, pikemen, as count and middle.
        let mut t = vec![[(0u32, 0.0f32, 0.0f32); 3]; m.squads.len()];
        for u in self.units.iter().filter(|u| u.alive && u.squad != NONE && u.mount == 0 && u.crew == 0 && u.post == NONE && u.deck == NONE) {
            let k = match u.kind { RIDER => 0, 2 | 3 | FIRE_MAGE | ICE_MAGE => 1, PIKEMAN => 2, _ => continue };
            let c = &mut t[u.squad as usize][k];
            *c = (c.0 + 1, c.1 + u.pos[0], c.2 + u.pos[2]);
        }
        let mid = |k: usize, r: usize, least: u32| (t[k][r].0 >= least).then(|| (t[k][r].1 / t[k][r].0 as f32, t[k][r].2 / t[k][r].0 as f32));
        // Bowmen and mages with too few to guard them: side and place.
        let open: Vec<(u8, (f32, f32))> = (0..m.squads.len()).filter_map(|k| {
            let (p, team) = (mid(k, 1, 2)?, m.squads[k].team);
            let mut guards = 0;
            self.bodies(p.0, p.1, GUARDED, |j| {
                let o = &self.units[j];
                guards += (o.alive && o.team == team && (BLADES.contains(&o.kind) || o.kind == PIKEMAN) && off((o.pos[0], o.pos[2]), p) < GUARDED) as u32;
            });
            (guards * 2 < t[k][1].0).then_some((team, p))
        }).collect();
        let tick = self.tick;
        for (k, s) in m.squads.iter_mut().enumerate() {
            s.cover = (0.0, 0.0);
            let riders = mid(k, 0, 3).filter(|_| s.bid == 0);
            let prey = riders.and_then(|p| open.iter().filter(|o| o.0 != s.team && off(o.1, p) < PREY_FAR).min_by(|a, b| off(a.1, p).total_cmp(&off(b.1, p))).map(|o| o.1));
            if s.stalk != 0 {
                match (riders, prey) {
                    (Some(p), Some(q)) if tick < s.ride_end && off(p, q) > 16.0 => {
                        if s.stalk == 2 || off(p, s.ride) < 22.0 {
                            (s.stalk, s.ride) = (2, q);
                        }
                    }
                    _ => (s.stalk, s.ride, s.rest) = (0, (0.0, 0.0), tick + HUNT_REST),
                }
            } else if let (Some(p), Some(q)) = (riders, prey.filter(|_| tick >= s.rest)) {
                // To the side of the prey first, each squad to its own.
                let l = off(p, q).max(1.0);
                let side = if k % 2 == 0 { SWING / l } else { -SWING / l };
                let way = self.footing((q.0 + (q.1 - p.1) * side, q.1 - (q.0 - p.0) * side));
                (s.stalk, s.ride) = match way { Some(w) if l > SWING * 1.5 => (1, w), _ => (2, q) };
                s.ride_end = tick + HUNT_TIME;
            }
        }
        for k in 0..m.squads.len() {
            let (Some(p), team) = (mid(k, 1, 2), m.squads[k].team) else { continue };
            let near = |j: usize| mid(j, 0, 3).filter(|r| m.squads[j].team != team && off(*r, p) < NOTICE);
            let Some(r) = (0..m.squads.len()).filter_map(near).min_by(|a, b| off(*a, p).total_cmp(&off(*b, p))) else { continue };
            let pikes = (0..m.squads.len()).filter(|j| m.squads[*j].team == team && m.squads[*j].cover == (0.0, 0.0) && m.squads[*j].bid == 0 && mid(*j, 2, 3).is_some_and(|q| off(q, p) < HELP));
            if let Some(j) = pikes.min_by(|a, b| off(mid(*a, 2, 3).unwrap(), p).total_cmp(&off(mid(*b, 2, 3).unwrap(), p))) {
                let l = off(r, p).max(1.0);
                let way = ((r.0 - p.0) / l, (r.1 - p.1) / l);
                let ahead = BEFORE_THEM.min(l * 0.5);
                (m.squads[j].cover, m.squads[j].across) = ((p.0 + way.0 * ahead, p.1 + way.1 * ahead), (way.1, -way.0));
            }
        }
    }

    /// The way of a pikeman to his place between the riders and the bowmen. None: he has a fight at hand or no such order.
    pub(super) fn covering(&self, u: &Unit, s: &Squad) -> Option<[f32; 2]> {
        if s.cover == (0.0, 0.0) || u.post != NONE || self.units.get(u.target as usize).is_some_and(|t| dist2(&t.pos, &u.pos) < 36.0) {
            return None;
        }
        let x = ((u.seed % 11) as f32 - 5.0) * 0.9;
        let at = (s.cover.0 + s.across.0 * x, s.cover.1 + s.across.1 * x);
        if off(at, (u.pos[0], u.pos[2])) < 1.2 { Some([0.0; 2]) } else { self.straight(u, at, f32::MAX) }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::land::world::Map;

    fn field(army: [u32; 2], mix: &[f32]) -> Sim {
        let m = Map::of("L01", 7, [0, 0]);
        let mut s = Sim::new(m.terrain, m.bases);
        s.start(&m.flags, army, mix, [0; 2], 1e9);
        s
    }

    /// Puts the living of one kind and side in ranks about a place; false if there were none.
    fn put(s: &mut Sim, team: u8, kind: u8, at: (f32, f32)) -> bool {
        let ids: Vec<usize> = (0..s.units.len()).filter(|i| s.units[*i].team == team && s.units[*i].kind == kind).collect();
        for (n, &i) in ids.iter().enumerate() {
            let p = (at.0 + (n % 6) as f32 * 1.4, at.1 + (n / 6) as f32 * 1.4);
            let y = s.terrain.height(p.0, p.1);
            (s.units[i].pos, s.units[i].prev) = ([p.0, y, p.1], [p.0, y, p.1]);
        }
        !ids.is_empty()
    }

    fn flanked(mix: &[f32]) -> (bool, bool) {
        let mut s = field([60; 2], mix);
        let c = s.terrain.size / 2.0;
        for (team, kind, at) in [(0u8, RIDER, (c - 60.0, c)), (1, 2, (c, c)), (1, PIKEMAN, (c + 5.0, c + 30.0)), (0, 0, (c - 200.0, c)), (1, 0, (c + 200.0, c))] {
            put(&mut s, team, kind, at);
        }
        let mut m = s.game.take().unwrap();
        s.fine.rebuild(&s.units);
        s.coarse.rebuild(&s.units, s.player.id);
        s.flank(&mut m);
        (m.squads.iter().any(|q| q.team == 0 && q.stalk != 0), m.squads.iter().any(|q| q.team == 1 && q.cover != (0.0, 0.0)))
    }

    #[test]
    fn riders_hunt_open_bowmen_and_pikemen_go_between() {
        let mut mix = [0.0; KINDS];
        (mix[0], mix[2], mix[RIDER as usize], mix[PIKEMAN as usize]) = (0.25, 0.25, 0.25, 0.25);
        assert_eq!(flanked(&mix), (true, true));
        mix[PIKEMAN as usize] = 0.0;
        assert_eq!(flanked(&mix), (true, false));
        mix[2] = 0.0;
        assert_eq!(flanked(&mix), (false, false));
        mix[RIDER as usize] = 0.0;
        assert_eq!(flanked(&mix), (false, false));
    }

    #[test]
    fn running_soldiers_take_less_from_arrows() {
        let mut s = field([1; 2], &[1.0]);
        let (mut a, mut b) = (0, 1);
        if s.units[a].team == 1 {
            (a, b) = (1, 0);
        }
        (s.units[a].anim, s.units[a].yaw, s.units[b].kind, s.shot) = (ANIM_RUN, 0.0, 2, true);
        let p = s.units[a].pos;
        let front = Some([p[0], p[1] + 1.0, p[2] + 30.0]);
        assert_eq!(s.braced(a, b as u32, front), RUNNING);
        assert_eq!(s.braced(a, b as u32, Some([p[0], p[1] + 1.0, p[2] - 30.0])), 1.0);
        s.units[a].anim = ANIM_IDLE;
        assert_eq!(s.braced(a, b as u32, front), 1.0);
    }

    #[test]
    fn small_armies_start_nearer_large_ones_at_their_bases() {
        let m = Map::of("L09", 7, [0, 0]);
        let s = Sim::new(m.terrain, m.bases);
        let gap = |n| off(s.base[0], s.base[1]) - 2.0 * s.head_start(n)[0].0.hypot(s.head_start(n)[0].1);
        assert!((gap(300) - NEAR_START).abs() < 1.0);
        assert!(gap(1500) > gap(300) && gap(1500) < gap(3000));
        assert_eq!(s.head_start(3000), [(0.0, 0.0); 2]);
        // Seconds of walking until the first men of 300 a side are at blows.
        let m = Map::of("L09", 7, [0, 0]);
        let mut s = Sim::new(m.terrain, m.bases);
        let mut mix = [0.0; KINDS];
        (mix[0], mix[1], mix[2], mix[RIDER as usize]) = (0.45, 0.25, 0.2, 0.1);
        s.start(&m.flags, [300; 2], &mix, [0; 2], 1e9);
        let met = (1..30 * 120).find(|_| {
            s.step();
            s.events.clear();
            s.units.iter().any(|u| u.alive && u.hp < s.defs[u.team as usize][u.kind as usize].hp)
        });
        let secs = met.unwrap_or(30 * 120) / 30;
        println!("first blood after {secs} s");
        assert!((20..=55).contains(&secs), "first blood after {secs} s");
    }
}
