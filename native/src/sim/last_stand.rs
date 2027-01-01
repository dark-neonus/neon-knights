//! The last stand: once a battle, the few men left of a side gather about a banner and fight harder there.
use super::*;

/// A side makes its stand when it has no more than this share of all it ever had, and between these numbers of men,
/// with no more fresh men to come than `RESERVE`, and fewer than the enemy.
const SHARE: f32 = 0.15;
const FEW: u32 = 8;
const MANY: u32 = 60;
const RESERVE: i32 = 5;
/// Seconds the banner stands at most; after `GRACE` it falls as soon as enemies stand alone about it.
const SECONDS: f32 = 90.0;
const GRACE: f32 = 20.0;
/// Metres about the banner in which its men strike harder, are harder to harm and do not flee.
const RING: f32 = 15.0;
const HARDER: f32 = 1.25;
const SOFTER: f32 = 0.8;
/// They wait this close to it; a foe nearer than `FOE` is fought first.
const CLOSE: f32 = 10.0;
const FOE: f32 = 6.0;
/// How far from the men their place may be: a flag they hold, else the highest ground.
const FLAG_FAR: f32 = 60.0;
const RISE: f32 = 25.0;

#[derive(Default, Clone, Serialize, Deserialize)]
#[serde(default)]
pub struct Stand {
    used: bool,
    /// Seconds the banner still stands, and where.
    pub left: f32,
    pub at: [f32; 3],
    /// Most men the side ever had, the living and those to come.
    peak: u32,
    #[serde(skip)]
    way: Option<Arc<Flow>>,
}

impl Stand {
    pub(super) fn most(&self) -> u32 {
        self.peak
    }
}

impl Sim {
    pub(super) fn step_stands(&mut self) {
        if self.tick % 15 != 0 {
            return;
        }
        let Some((pool, over)) = self.game.as_ref().map(|m| (m.pool, m.winner >= 0)) else { return };
        let mut alive = [0u32; 2];
        let mut sum = [[0.0f32; 2]; 2];
        for u in self.units.iter().filter(|u| u.alive && !people::civil(u)) {
            let t = u.team as usize;
            alive[t] += 1;
            sum[t] = [sum[t][0] + u.pos[0], sum[t][1] + u.pos[2]];
        }
        for t in 0..2 {
            let coming = pool[t].max(0);
            let all = alive[t] + coming as u32;
            self.stands[t].peak = self.stands[t].peak.max(all);
            let s = &self.stands[t];
            if s.left > 0.0 {
                let (at, age) = (s.at, SECONDS - s.left);
                let near = self.around(at[0], at[2], RING);
                let lost = alive[t] == 0 || age > GRACE && near[t] == 0 && near[1 - t] > 0;
                let s = &mut self.stands[t];
                s.left = if over || lost { 0.0 } else { s.left - 15.0 * DT };
                if s.left > 0.0 && s.way.is_none() {
                    s.way = Some(Arc::new(self.terrain.flow_field((at[0], at[2]), 250.0))); // after a load
                }
            } else if !over && !s.used && (FEW..=MANY).contains(&alive[t]) && coming <= RESERVE && all as f32 <= s.peak as f32 * SHARE && alive[t] < alive[1 - t] {
                let c = (sum[t][0] / alive[t] as f32, sum[t][1] / alive[t] as f32);
                let p = self.stand_place(t, c);
                let way = Some(Arc::new(self.terrain.flow_field(p, 250.0)));
                self.stands[t] = Stand { used: true, left: SECONDS, at: [p.0, self.terrain.height(p.0, p.1), p.1], way, ..self.stands[t].clone() };
            }
        }
    }

    fn stand_place(&self, team: usize, c: (f32, f32)) -> (f32, f32) {
        let far = |p: (f32, f32)| (p.0 - c.0).hypot(p.1 - c.1);
        let flags = self.game.iter().flat_map(|m| &m.flags).filter(|f| f.owner == team as i8).map(|f| f.pos);
        let held = flags.chain([self.base[team]]).filter(|p| far(*p) < FLAG_FAR).min_by(|a, b| far(*a).total_cmp(&far(*b)));
        held.unwrap_or_else(|| {
            let ring = (0..12).map(|k| (k as f32 * std::f32::consts::TAU / 12.0).sin_cos()).map(|(a, b)| (c.0 + a * RISE, c.1 + b * RISE));
            let high = |p: &(f32, f32)| self.terrain.height(p.0, p.1);
            ring.chain([c]).filter(|p| !self.terrain.is_blocked(p.0, p.1)).max_by(|a, b| high(a).total_cmp(&high(b))).unwrap_or(c)
        })
    }

    /// Is he of a side that makes its stand, and near its banner?
    pub(super) fn rallied(&self, u: &Unit) -> bool {
        let s = &self.stands[u.team as usize % 2];
        s.left > 0.0 && (u.pos[0] - s.at[0]).hypot(u.pos[2] - s.at[2]) < RING
    }

    /// Share of the harm of `by` that reaches `i`.
    pub(super) fn rally(&self, i: usize, by: u32) -> f32 {
        let hard = self.units.get(by as usize).is_some_and(|u| u.team != self.units[i].team && self.rallied(u));
        (if hard { HARDER } else { 1.0 }) * if self.rallied(&self.units[i]) { SOFTER } else { 1.0 }
    }

    /// The way of a man to his side's banner, instead of what he meant to do.
    pub(super) fn to_banner(&self, u: &Unit, want: [f32; 2]) -> [f32; 2] {
        let s = &self.stands[u.team as usize % 2];
        if s.left <= 0.0 || u.deck != NONE {
            return want;
        }
        let foe = self.units.get(u.target as usize).map_or(f32::MAX, |o| (o.pos[0] - u.pos[0]).hypot(o.pos[2] - u.pos[2]));
        let l = (s.at[0] - u.pos[0]).hypot(s.at[2] - u.pos[2]);
        if foe < FOE || l < CLOSE && foe < RING {
            want
        } else if l < CLOSE {
            [0.0; 2]
        } else {
            let way = || s.way.as_ref().map(|w| self.terrain.follow(w, &u.pos)).filter(|v| *v != [0.0; 2]);
            self.straight(u, (s.at[0], s.at[2]), 60.0).or_else(way).unwrap_or(want)
        }
    }

    /// For the picture: team, place of the banner and seconds left, of every stand that is on.
    pub fn banners(&self) -> Vec<f32> {
        (0..2).filter(|t| self.stands[*t].left > 0.0).flat_map(|t| { let s = &self.stands[t]; [t as f32, s.at[0], s.at[1], s.at[2], s.left] }).collect()
    }
}

#[cfg(test)]
#[test]
fn each_side_makes_one_stand_and_the_battle_ends() {
    for side in 0..2 {
        let m = crate::land::world::Map::load("L01", 3);
        let mut s = Sim::new(m.terrain, m.bases);
        let mut counts = [vec![60u32], vec![60u32]];
        counts[side] = vec![70]; // ten of them stay alive
        s.start_counts(&m.flags, counts, [0; 2], 1e9);
        s.step_stands();
        s.tick = 15;
        s.step_stands();
        assert!(s.banners().is_empty(), "no stand at full strength");
        let ids: Vec<usize> = (0..s.units.len()).filter(|i| s.units[*i].alive && s.units[*i].team as usize == side).collect();
        for &i in &ids[10..] {
            s.units[i].alive = false;
        }
        let (mut made, mut on) = ([0; 2], [false; 2]);
        for _ in 0..30 * 60 * 30 {
            s.step();
            s.events.clear();
            for t in 0..2 {
                let now = s.stands[t].left > 0.0;
                made[t] += (now && !on[t]) as u32;
                on[t] = now;
            }
            if s.game.as_ref().unwrap().winner >= 0 {
                break;
            }
        }
        assert!(made[side] == 1 && made[1 - side] <= 1, "stands {made:?}");
        assert!(s.game.as_ref().unwrap().winner >= 0, "no end");
    }
}
