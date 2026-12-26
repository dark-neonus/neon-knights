//! The commanders: each side follows one plan at a time, gives every squad a part in it and changes it when the battle does.
//! They are equally clever on every level of difficulty; that only changes how fast, how far and how well a man fights.
use super::*;

pub const MASS: u8 = 1; // everyone at one flag
pub const PINCER: u8 = 2; // one flag from three sides at once
pub const FEINT: u8 = 3; // a few draw the enemy to one flag, the others take another
pub const HOLD: u8 = 4; // keep what we have
pub const RAID: u8 = 5; // riders behind the enemy's back while the others press on
pub const BOMBARD: u8 = 6; // wait out of reach while the engines work
pub const ASSAULT: u8 = 7; // storm the castle
pub const REGROUP: u8 = 8; // back to the engines for fresh men
pub const SALLY: u8 = 9; // riders out of the gate against the engines
pub const KEEP: u8 = 10; // give up the outer wall, defend the keep
pub const STAND: u8 = 11; // the last men together
pub const HUNT: u8 = 12; // after the last men of the enemy

/// Seconds a plan lasts if nothing happens.
const LONG: u32 = 45;
/// Metres outside the wall where besiegers wait, and seconds until they lose patience.
const CAMP: f32 = 66.0;
const PATIENCE: u32 = 150;

#[derive(Clone, Copy, Default, Serialize, Deserialize)]
#[serde(default)]
pub struct Scheme {
    pub kind: u8,
    pub goal: usize,
    other: usize,
    since: u32,
    /// Men alive when it was made.
    men: u32,
    /// The last orders that were called out: for the field, and for a siege.
    told: [u32; 2],
}

impl Sim {
    /// Tells the men, and the player, what is up. The same order is not repeated.
    fn order(&mut self, m: &mut Match, team: usize, kind: u8, flag: usize) {
        let code = kind as u32 + 100 * flag as u32;
        let told = &mut m.schemes[team].told[(kind >= BOMBARD && kind <= KEEP) as usize];
        if *told != code {
            *told = code;
            let p = m.flags[flag].pos;
            let y = self.terrain.height(p.0, p.1);
            self.tell(What::Order, [p.0, y, p.1], code as f32, team as f32);
        }
    }

    /// The castle around a flag.
    pub(super) fn castle_of(&self, flag: (f32, f32)) -> Option<usize> {
        self.terrain.works.castles.iter().position(|c| c.flag == flag).filter(|c| *c < self.owners.len())
    }

    /// Every two and a half seconds: looks at the field, keeps or changes the plan, hands out the parts.
    pub(super) fn command(&mut self) {
        let Some(mut m) = self.game.take() else { return };
        m.schemes.resize(2, Scheme::default());
        let flags = m.flags.len();
        if flags == 0 {
            self.game = Some(m);
            return;
        }
        // Where every squad is, how many it has and what they are.
        let mut at = vec![([0.0f32; 2], 0.0f32, 0u8); m.squads.len()];
        let mut alive = [0u32; 2];
        for u in self.units.iter().filter(|u| u.alive) {
            alive[u.team as usize] += 1;
            if u.squad != NONE {
                let c = &mut at[u.squad as usize];
                (c.0[0], c.0[1], c.1, c.2) = (c.0[0] + u.pos[0], c.0[1] + u.pos[2], c.1 + 1.0, if m.squads[u.squad as usize].mixed { groups::CAPTAIN } else { u.kind });
            }
        }
        for c in &mut at {
            if c.1 > 0.0 {
                c.0 = c.0.map(|x| x / c.1);
            }
        }
        let near: Vec<[u32; 2]> = m.flags.iter().map(|f| self.around(f.pos.0, f.pos.1, 75.0)).collect();
        for team in 0..2usize {
            let mine: Vec<usize> = (0..m.squads.len()).filter(|k| m.squads[*k].team as usize == team && at[*k].1 > 0.0).collect();
            if mine.is_empty() {
                continue;
            }
            let ours = |f: &Flag| f.owner == team as i8;
            let home = (0..flags).find(|k| self.castle_of(m.flags[*k].pos).is_some_and(|c| self.owners[c] as usize == team));
            let theirs = (0..flags).find(|k| self.castle_of(m.flags[*k].pos).is_some_and(|c| self.owners[c] as usize != team));
            let held = m.flags.iter().filter(|f| ours(f)).count();
            let mid = mine.iter().fold((0.0, 0.0), |a, k| (a.0 + at[*k].0[0] / mine.len() as f32, a.1 + at[*k].0[1] / mine.len() as f32));
            let strength = alive[team] as f32 / alive[1 - team].max(1) as f32;
            // The end: the weaker side makes its last stand, the stronger one goes for it. Never do both wait.
            let few = |t: usize| m.pool[t] <= 0 && alive[t] < 25;
            let hunting = few(1 - team) && (!few(team) || (alive[team], 1 - team) > (alive[1 - team], team));
            let end = if hunting { HUNT } else if few(team) { STAND } else { 0 };

            // --- the plan
            let mut s = m.schemes[team];
            s.since += 75;
            let done = end == 0 && ours(&m.flags[s.goal.min(flags - 1)]) && near[s.goal.min(flags - 1)][1 - team] == 0 && s.kind != HOLD;
            let bleeding = s.men > 20 && alive[team] * 10 < s.men * 6;
            if s.kind == 0 || s.since > LONG * 30 || done || bleeding && s.kind != HOLD || end != if s.kind >= STAND { s.kind } else { 0 } || end == HUNT && s.since > 10 * 30 {
                let old = s;
                // The enemy's castle comes once half of the open field is ours, or at once if it is all that counts.
                let ready = held * 2 >= flags - 1 || matches!(m.mode, 4 | 5);
                let mut worth: Vec<(f32, usize)> = (0..flags).filter(|k| !ours(&m.flags[*k])).map(|k| {
                    let f = &m.flags[k];
                    let far = (f.pos.0 - mid.0).hypot(f.pos.1 - mid.1);
                    let crowd = near[k][1 - team] as f32;
                    let castle = self.castle_of(f.pos).is_some();
                    let v = if castle { if ready { 3.0 } else { 0.05 } } else if m.mode == 2 && crowd > 0.0 { 4.0 } else { 1.0 };
                    (v * (0.8 + 0.4 * self.rand()) / (1.0 + far / 160.0) / (1.0 + crowd / alive[team].max(1) as f32), k)
                }).collect();
                worth.sort_by(|a, b| b.0.total_cmp(&a.0));
                s = Scheme { since: 0, men: alive[team], told: old.told, ..Default::default() };
                let ahead = m.mode < 2 && held * 2 > flags && m.score[team] > m.score[1 - team] + 0.12 * m.limit;
                if hunting {
                    // Where most of them are; if they are at no flag, to the flag nearest to them.
                    let (mut p, mut n) = ((0.0, 0.0), 0.0f32);
                    for u in self.units.iter().filter(|u| u.alive && u.team as usize != team) {
                        (p, n) = ((p.0 + u.pos[0], p.1 + u.pos[2]), n + 1.0);
                    }
                    let far = |k: &usize| (m.flags[*k].pos.0 - p.0 / n.max(1.0)).hypot(m.flags[*k].pos.1 - p.1 / n.max(1.0)) as i32;
                    s.kind = HUNT;
                    s.goal = (0..flags).max_by_key(|k| (near[*k][1 - team], -far(k))).unwrap();
                } else if end == STAND {
                    // To the nearest of our flags, or simply together.
                    s.kind = STAND;
                    s.goal = (0..flags).min_by_key(|k| ((m.flags[*k].pos.0 - mid.0).hypot(m.flags[*k].pos.1 - mid.1) * if ours(&m.flags[*k]) { 0.3 } else { 1.0 }) as u32).unwrap();
                } else if worth.is_empty() || held > 0 && (strength < 0.6 || ahead) && !matches!(m.mode, 2 | 5) {
                    s.kind = HOLD;
                    s.goal = (0..flags).filter(|k| ours(&m.flags[*k])).max_by_key(|k| near[*k][1 - team]).unwrap_or(0);
                } else {
                    s.goal = worth[0].1;
                    s.other = worth.get(1).map_or(s.goal, |w| w.1);
                    let r = self.rand();
                    let castle = Some(s.goal) == theirs;
                    s.kind = if castle { MASS } else if flags > 2 && r < 0.28 && s.other != s.goal { FEINT } else if r < 0.62 { PINCER } else if r < 0.82 && flags > 2 { RAID } else { MASS };
                }
            }
            // Where nothing but the castle counts its garrison stays in it; `defend` calls the orders then.
            let shut_in = home.filter(|_| end == 0 && matches!(m.mode, 4 | 5));
            if let Some(h) = shut_in {
                (s.kind, s.goal) = (HOLD, h);
            }
            m.schemes[team] = s;
            if shut_in.is_none() && (Some(s.goal) != theirs || s.kind == HOLD) {
                self.order(&mut m, team, s.kind, s.goal);
            }

            // --- the parts
            let foot = |k: usize| !matches!(at[k].2, RIDER | BEAST);
            let mut free = mine.clone();
            let mut sent = vec![0u32; flags];
            let mut give = |m: &mut Match, free: &mut Vec<usize>, flag: usize, wing: u8, want: u32, ok: &dyn Fn(usize) -> bool| {
                // A captain's whole group is not spent on a small task. The nearest squads first, but whoever is there already stays.
                let p = m.flags[flag].pos;
                let mut men = 0;
                while men < want {
                    let Some(i) = (0..free.len()).filter(|i| ok(free[*i]) && (!m.squads[free[*i]].mixed || at[free[*i]].1 as u32 <= want.saturating_mul(2).max(8))).min_by_key(|i| {
                        let c = at[free[*i]].0;
                        ((c[0] - p.0).hypot(c[1] - p.1) * if m.squads[free[*i]].goal == flag { 0.5 } else { 1.0 }) as u32
                    }) else { break };
                    let k = free.swap_remove(i);
                    (m.squads[k].goal, m.squads[k].wing) = (flag, wing);
                    men += at[k].1 as u32;
                }
                sent[flag] += men;
            };
            if let Some(h) = home.filter(|_| s.kind != HUNT) {
                // A castle keeps its garrison: all of it if it is besieged and nothing else counts.
                let share = if shut_in.is_some() { 1.0 } else if near[h][1 - team] > 10 { 0.6 } else { 0.4 };
                // Bowmen man the walls, so they stay first.
                give(&mut m, &mut free, h, 0, (alive[team] as f32 * share * 0.5) as u32, &|k| DEFS[at[k].2 as usize].ranged);
                give(&mut m, &mut free, h, 0, (alive[team] as f32 * share * 0.5) as u32, &foot);
            }
            if s.kind < STAND {
                // Every flag of ours that is threatened gets as many men as come for it.
                for k in 0..flags {
                    if ours(&m.flags[k]) && Some(k) != home && shut_in.is_none() {
                        let foes = near[k][1 - team];
                        let want = if s.kind == HOLD { foes + alive[team] / (held.max(1) as u32 * 2) } else if foes > 0 { foes.min(alive[team] / 3) } else if m.mode < 2 { 6 } else { 0 };
                        give(&mut m, &mut free, k, 0, want, &foot);
                    }
                }
            }
            if let Some(k) = theirs.filter(|k| *k != s.goal && end == 0) {
                // Whatever the others do, some serve and guard the engines before the castle.
                let c = self.castle_of(m.flags[k].pos);
                if self.engines.iter().any(|e| Some(e.castle as usize) == c && e.team as usize == team && e.hp > 0.0) {
                    give(&mut m, &mut free, k, 0, alive[team] / 5, &foot);
                }
            }
            match s.kind {
                FEINT => give(&mut m, &mut free, s.other, 0, alive[team] / 6, &foot),
                RAID => {
                    // The weakest flag behind their lines.
                    let k = (0..flags).filter(|k| !ours(&m.flags[*k]) && *k != s.goal && Some(*k) != theirs).min_by_key(|k| near[*k][1 - team]).unwrap_or(s.goal);
                    give(&mut m, &mut free, k, 0, u32::MAX, &|k| at[k].2 == RIDER);
                }
                HOLD if shut_in.is_none() => {
                    let k = (0..flags).filter(|k| ours(&m.flags[*k])).max_by_key(|k| near[*k][1 - team] * 8 / (sent[*k] + 1)).unwrap_or(s.goal);
                    s.goal = k;
                }
                _ => {}
            }
            // All others go for the goal; riders always take its sides.
            for (i, k) in free.into_iter().enumerate() {
                m.squads[k].goal = s.goal;
                m.squads[k].wing = if at[k].2 == RIDER { 1 + (i % 2) as u8 } else if s.kind == PINCER { (k % 3) as u8 } else { 0 };
            }
        }
        self.game = Some(m);
    }

    /// Twice a second: the squads that share a goal march, form up, storm and draw back as one.
    pub(super) fn plan(&mut self, m: &mut Match) {
        const EVERY: u32 = 15;
        let flags = m.flags.len();
        m.fronts.resize(2 * flags, Front::default());
        let mut men = vec![[0u32; 3]; 2 * flags]; // all, near the flag, at or beyond the place of assembly
        let mut first = vec![(f32::MAX, [0.0f32; 3]); 2 * flags];
        for u in self.units.iter().filter(|u| u.alive && u.squad != NONE && u.post == NONE && u.mount == 0) {
            let goal = m.squads[u.squad as usize].goal;
            let (k, f) = (u.team as usize * flags + goal, m.flags[goal].pos);
            let d = (u.pos[0] - f.0).hypot(u.pos[2] - f.1);
            let a = m.fronts[k].at;
            men[k][0] += 1;
            men[k][1] += (d < MUSTER) as u32;
            men[k][2] += (d < MUSTER + 12.0 || (u.pos[0] - a.0).hypot(u.pos[2] - a.1) < 34.0) as u32;
            if d < first[k].0 {
                first[k] = (d, u.pos);
            }
        }
        for k in 0..2 * flags {
            let (team, goal) = (k / flags, k % flags);
            let mut q = m.fronts[k];
            q.men = men[k][0];
            q.time += EVERY;
            if let Some(c) = self.castle_of(m.flags[goal].pos) {
                if self.owners[c] as usize == team {
                    self.defend(m, &mut q, c, team, goal);
                } else {
                    self.besiege(m, &mut q, c, team, goal, men[k]);
                }
                m.fronts[k] = q;
                continue;
            }
            let f = &m.flags[goal];
            let foes = self.around(f.pos.0, f.pos.1, MUSTER)[1 - team];
            if men[k][0] < 6 || f.owner == team as i8 && foes == 0 {
                q.stage = MARCH;
            } else {
                match q.stage {
                    MARCH if first[k].0 < MUSTER || foes == 0 && f.owner < 0 => (q.stage, q.time, q.at) = (STORM, 0, (first[k].1[0], first[k].1[2])),
                    MARCH => (q.stage, q.time, q.at) = (FORM, 0, self.on_the_way(f, first[k].1, |p| (p[0] - f.pos.0).hypot(p[2] - f.pos.1) < MUSTER)),
                    FORM => {
                        let here = men[k][2];
                        if here == 0 {
                            q.time = 0;
                        }
                        // Enough men, long enough, a weak enemy, or he comes out himself.
                        if here * 10 >= men[k][0] * 7 || q.time > 16 * 30 || here > 3 * foes + 5 || self.around(q.at.0, q.at.1, 20.0)[1 - team] * 2 > here {
                            (q.stage, q.time) = (STORM, 0);
                            let y = self.terrain.height(q.at.0, q.at.1);
                            self.tell(What::Cry, [q.at.0, y, q.at.1], -1.0, team as f32);
                        }
                    }
                    STORM if q.time > 12 * 30 && men[k][1] > 0 && men[k][1] * 2 < foes && men[k][0] > men[k][1] * 2 => (q.stage, q.time) = (DRAW_BACK, 0),
                    DRAW_BACK if q.time > 7 * 30 => (q.stage, q.time) = (FORM, 0),
                    _ => {}
                }
            }
            q.face = towards(q.at, f.pos);
            m.fronts[k] = q;
        }
    }

    /// The first place along the common way to a flag that suits.
    fn on_the_way(&self, f: &Flag, from: [f32; 3], fits: impl Fn(&[f32; 3]) -> bool) -> (f32, f32) {
        let mut p = from;
        for _ in 0..900 {
            if fits(&p) {
                break;
            }
            let v = self.terrain.follow(&f.flow, &p);
            if v == [0.0; 2] {
                break;
            }
            (p[0], p[2]) = (p[0] + v[0] * 2.0, p[2] + v[1] * 2.0);
            p[1] = self.terrain.height(p[0], p[2]);
        }
        (p[0], p[2])
    }

    /// Is there a way into a castle: a gate broken or a wall down.
    fn open(&self, c: usize) -> bool {
        let w = &self.terrain.works;
        self.gates.iter().zip(&w.gates).any(|(g, p)| p.castle as usize == c && g.hp <= 0.0) || w.pieces.iter().enumerate().any(|(k, p)| p.castle as usize == c && siege::soft(p.id) && self.walls[k] <= 0.0)
    }

    /// Besiegers wait at their engines until there is a hole or the ram is at the gate, then all go at once.
    fn besiege(&mut self, m: &mut Match, q: &mut Front, c: usize, team: usize, goal: usize, men: [u32; 3]) {
        let castle = self.terrain.works.castles[c].clone();
        let edge = |x: f32, z: f32| (x - castle.centre.0).hypot(z - castle.centre.1) - castle.half;
        if men[0] < 6 {
            (q.stage, q.time) = (MARCH, 0);
            return;
        }
        let working = self.engines.iter().any(|e| e.castle as usize == c && e.hp > 0.0);
        let ram = self.engines.iter().any(|e| e.castle as usize == c && e.kind == engines::RAM && e.hp > 0.0 && edge(e.pos[0], e.pos[2]) < 16.0);
        match q.stage {
            MARCH => {
                let base = self.base[team];
                let from = [base.0, self.terrain.height(base.0, base.1), base.1];
                q.at = self.on_the_way(&m.flags[goal], from, |p| edge(p[0], p[2]) < CAMP);
                (q.stage, q.time, q.hold) = (FORM, 0, 0);
                self.order(m, team, BOMBARD, goal);
            }
            FORM => {
                let ready = men[2] * 10 >= men[0] * 5;
                let hole = self.open(c) || ram || !working;
                // A second try waits for fresh men, unless none are left.
                let fresh = q.hold == 0 || men[2] >= 40 || q.time > 60 * 30 || m.pool[team] <= 0;
                // Those who only guard the engines wait for the others.
                let main = m.schemes[team].goal == goal;
                if main && (ready && hole && fresh || q.time > PATIENCE * 30) {
                    (q.stage, q.time, q.hold) = (STORM, 0, men[0]);
                    self.order(m, team, ASSAULT, goal);
                    self.tell(What::Cry, [q.at.0, self.terrain.height(q.at.0, q.at.1), q.at.1], -1.0, team as f32);
                }
            }
            STORM => {
                let foes = self.around(castle.centre.0, castle.centre.1, castle.half + 15.0)[1 - team];
                if q.time > 25 * 30 && m.pool[team] > 20 && men[0] * 3 < q.hold && men[0] * 2 < foes {
                    (q.stage, q.time, q.hold) = (FORM, 0, 1);
                    self.order(m, team, REGROUP, goal);
                }
            }
            _ => q.stage = STORM,
        }
        q.face = towards(q.at, castle.centre);
    }

    /// The garrison stands behind the gate or breach that is in danger, and falls back to the keep when the town is lost.
    fn defend(&mut self, m: &mut Match, q: &mut Front, c: usize, team: usize, goal: usize) {
        let castle = self.terrain.works.castles[c].clone();
        let foes = self.around(castle.centre.0, castle.centre.1, castle.half + 120.0)[1 - team];
        q.stage = MARCH;
        if foes < 5 {
            (q.hold, q.time) = (0, 0);
            return;
        }
        // Where most of them are.
        let (mut at, mut n, mut inside) = ((0.0, 0.0), 0.0f32, 0u32);
        for u in self.units.iter().filter(|u| u.alive && u.team as usize != team) {
            let l = (u.pos[0] - castle.centre.0).hypot(u.pos[2] - castle.centre.1);
            if l < castle.half + 120.0 {
                (at, n) = ((at.0 + u.pos[0], at.1 + u.pos[2]), n + 1.0);
                inside += (l < castle.half - 6.0 && u.deck == NONE) as u32;
            }
        }
        let at = (at.0 / n, at.1 / n);
        // A flag that is lost must be won back, not the gate be watched.
        if inside > 25 && inside > q.men / 2 || m.flags[goal].owner == 1 - team as i8 {
            if q.hold != 0 {
                q.hold = 0;
                self.order(m, team, KEEP, goal);
            }
            return;
        }
                // Nobody stands behind a wall that the engines are breaking: out of reach at the keep until the storm.
        let coming = m.fronts.get((1 - team) * m.flags.len() + goal).is_none_or(|f| f.stage != FORM);
        let stones = self.engines.iter().any(|e| e.castle as usize == c && e.team as usize != team && e.hp > 0.0 && e.kind != engines::RAM);
        let shelter = stones && !coming && inside < 5;
        if shelter {
            q.stage = FORM;
        }
        // Guards behind the threatened hole, or the threatened gate.
        let hole = self.holes.iter().position(|h| h.castle as usize == c);
        let far = |p: (f32, f32)| (p.0 - at.0).hypot(p.1 - at.1);
        let best = (0..self.holes.len()).filter(|k| self.holes[*k].castle as usize == c && (self.holes[*k].breach || hole.is_none() || self.holes[*k].gate)).min_by(|a, b| {
            let cost = |k: usize| far(self.holes[k].at) - if self.holes[k].breach { 25.0 } else { 0.0 };
            cost(*a).total_cmp(&cost(*b))
        });
        let now = best.filter(|_| !shelter).map_or(0, |b| b as u32 + 1);
        if now != q.hold && (q.time > 12 * 30 || q.hold == 0 || now == 0) {
            (q.hold, q.time) = (now, 0);
        }
        // Riders go out against the engines while the enemy still waits.
        let waiting = m.fronts.get((1 - team) * m.flags.len() + goal).is_some_and(|f| f.stage == FORM && f.time > 25 * 30);
        let prize = self.engines.iter().any(|e| e.castle as usize == c && e.hp > 0.0 && e.team as usize != team);
        let mut out = false;
        for k in 0..m.squads.len() {
            if m.squads[k].team as usize == team {
                let rider = self.squad_kind.get(k).is_some_and(|t| *t == RIDER);
                m.squads[k].sally = rider && prize && inside < 5 && (waiting || m.squads[k].sally);
                out |= m.squads[k].sally;
            }
        }
        if out {
            self.order(m, team, SALLY, goal);
        }
    }

    /// Where a man of a squad goes while his side forms up, storms or defends. None: along the common way.
    pub(super) fn station(&self, m: &Match, u: &Unit, ranged: bool) -> Option<[f32; 2]> {
        let s = &m.squads[u.squad as usize];
        let q = m.fronts.get(u.team as usize * m.flags.len() + s.goal)?;
        let f = m.flags[s.goal].pos;
        let far = |p: (f32, f32)| (p.0 - u.pos[0]).hypot(p.1 - u.pos[2]);
        let side = (q.face.1, -q.face.0);
        let castle = self.castle_of(f);
        if s.sally {
            let e = self.engines.iter().filter(|e| e.team != u.team && e.hp > 0.0).min_by(|a, b| dist2(&a.pos, &u.pos).total_cmp(&dist2(&b.pos, &u.pos)))?;
            return Some(self.straight(u, (e.pos[0], e.pos[2]), 70.0).unwrap_or_else(|| self.terrain.follow(&self.flow[u.team as usize], &u.pos)));
        }
        if let Some(c) = castle.filter(|c| self.owners[*c] == u.team) {
            if q.stage == FORM {
                // Scattered over the yard, so that one stone does not hit many.
                let (a, r) = ((u.seed % 89) as f32 / 89.0 * std::f32::consts::TAU, 7.0 + (u.seed / 89 % 23) as f32);
                let p = (f.0 + a.sin() * r, f.1 + a.cos() * r);
                return if far(p) < 1.0 || far(f) < 30.0 && self.straight(u, p, 40.0).is_none() { Some([0.0; 2]) } else { self.straight(u, p, 40.0) };
            }
            let h = self.holes.get((q.hold as usize).checked_sub(1)?).filter(|h| h.castle as usize == c)?;
            // Behind the gate: spears nearest, bows further back.
            let a = ((u.seed % 97) as f32 / 48.0 - 1.0) * 1.1;
            let d = if ranged { 11.0 } else if u.kind == 1 { 4.0 } else { 6.0 } + (u.seed / 97 % 7) as f32 * 2.0;
            let (sin, cos) = a.sin_cos();
            let inward = (-h.out.0 * cos + h.out.1 * sin, -h.out.1 * cos - h.out.0 * sin);
            let p = (h.at.0 + inward.0 * (d - 5.0), h.at.1 + inward.1 * (d - 5.0));
            if far(p) < 0.9 || far(h.at) < 9.0 && self.straight(u, p, 20.0).is_none() {
                return Some([0.0; 2]);
            }
            return Some(self.straight(u, p, 18.0).unwrap_or_else(|| self.terrain.follow(&h.flow, &u.pos)));
        }
        let to = match q.stage {
            FORM | DRAW_BACK => {
                let camp = castle.is_some();
                let (mut at, mut face) = (q.at, q.face);
                if s.wing != 0 && !camp {
                    // The wings form up to the left and right of the flag, not in front of it.
                    let (sin, cos) = if s.wing == 1 { 1.15f32 } else { -1.15 }.sin_cos();
                    face = (q.face.0 * cos + q.face.1 * sin, q.face.1 * cos - q.face.0 * sin);
                    at = (f.0 - face.0 * MUSTER, f.1 - face.1 * MUSTER);
                }
                if far(at) > 62.0 {
                    // Came from another side: wait there and strike with the others.
                    return (far(f) < MUSTER + 9.0 && !camp).then_some([0.0; 2]);
                }
                let rows = if q.men > 60 { 6 } else { 3 };
                let wide = (q.men as f32 * 0.32).clamp(5.0, if camp { 34.0 } else { 26.0 });
                // Groups side by side, their men stand by the captain.
                let leads = groups::named(u.kind) == groups::CAPTAIN && s.lead != 0;
                let across = if leads { (u.squad as f32 * 0.618).fract() * 2.0 - 1.0 } else { (u.seed % 101) as f32 / 50.0 - 1.0 } * wide;
                // Shields in front, spears and blades behind them, bows at the back.
                let deep = if ranged { -12.0 - (u.seed / 101 % rows) as f32 * 1.6 } else if leads { 1.0 } else if u.kind == 4 { 3.2 } else if u.kind == 1 { 2.0 } else { -1.5 - (u.seed / 101 % rows) as f32 * 1.6 };
                let side = (face.1, -face.0);
                (at.0 + face.0 * deep + side.0 * across, at.1 + face.1 * deep + side.1 * across)
            }
            STORM if !ranged && s.wing != 0 && castle.is_none() && far(f) > 27.0 => {
                let k = if s.wing == 1 { -30.0 } else { 30.0 };
                (f.0 - q.face.0 * 6.0 + side.0 * k, f.1 - q.face.1 * 6.0 + side.1 * k)
            }
            _ => return None,
        };
        if far(to) < 0.8 {
            return Some([0.0; 2]);
        }
        self.straight(u, to, f32::MAX)
    }

    /// Straight to a place that is near and in the open.
    pub(super) fn straight(&self, u: &Unit, to: (f32, f32), most: f32) -> Option<[f32; 2]> {
        let (dx, dz) = (to.0 - u.pos[0], to.1 - u.pos[2]);
        let l = dx.hypot(dz).max(0.01);
        let k = (l / 2.0).min(1.0) / l;
        (l < most && [2.0f32, 5.0].iter().all(|d| !self.terrain.shut_for(u.kind, u.pos[0] + dx / l * d.min(l), u.pos[2] + dz / l * d.min(l)))).then_some([dx * k, dz * k])
    }
}

fn towards(a: (f32, f32), b: (f32, f32)) -> (f32, f32) {
    let l = (b.0 - a.0).hypot(b.1 - a.1).max(1.0);
    ((b.0 - a.0) / l, (b.1 - a.1) / l)
}

/// A gate or breach that a garrison can stand behind.
pub struct Hole {
    pub castle: u8,
    /// Place inside where the guards gather, and the direction outwards.
    pub at: (f32, f32),
    pub out: (f32, f32),
    pub breach: bool,
    pub gate: bool,
    pub flow: Flow,
}

/// All gates and breaches of a land with their ways. Slow, so it is done before the battle or beside it.
pub fn holes(t: &Terrain, broken: &[usize]) -> Vec<Hole> {
    let mut v = vec![];
    let mut add = |castle: u8, p: [f32; 3], out: (f32, f32), breach: bool| {
        // The first open ground inside.
        for d in [9.0f32, 12.0, 15.0, 7.0] {
            let at = (p[0] - out.0 * d, p[2] - out.1 * d);
            if !t.is_blocked(at.0, at.1) && (t.height(at.0, at.1) - p[1]).abs() < 3.0 {
                v.push(Hole { castle, at, out, breach, gate: !breach, flow: t.flow_field(at, f32::MAX) });
                return;
            }
        }
    };
    for g in &t.works.gates {
        add(g.castle, g.pos, g.out, false);
    }
    for k in broken {
        let p = &t.works.pieces[*k];
        let (sin, cos) = p.yaw.to_radians().sin_cos();
        add(p.castle, p.pos, (sin, cos), true);
    }
    v
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::land::world::Map;

    #[test]
    fn commanders_use_many_plans() {
        std::thread::scope(|scope| for (map, mode, race) in [("L01", 1, 0), ("L02", 1, 1), ("L03", 5, 0), ("L03", 5, 1), ("L03", 5, 2), ("L04", 6, 2)] {
            scope.spawn(move || {
                let m = Map::of(map, 7, [0, race]);
                let mut s = Sim::new(m.terrain, m.bases);
                s.hold(&m.owners);
                (s.mode, s.level) = (mode, 1);
                s.start(&m.flags, [150, 150], &[0.28, 0.18, 0.16, 0.08, 0.10, 0.05, 0.03, 0.07, 0.025, 0.02, 0.005], if mode == 5 { [750, 470] } else { [470, 470] }, 500.0);
                let mut log = vec![];
                let from = std::time::Instant::now();
                while s.tick < 30 * 600 && s.game.as_ref().unwrap().winner < 0 {
                    s.step();
                    // For a drawing: PLANS=<folder> writes where everybody is every ten seconds.
                    if let Some(f) = std::env::var_os("PLANS").filter(|_| s.tick % 300 == 0) {
                        let men: String = s.units.iter().filter(|u| u.alive).map(|u| format!("{} {} {:.0} {:.0} {}\n", u.team, u.kind, u.pos[0], u.pos[2], (u.deck != NONE) as u8)).collect();
                        let gates: String = s.gates.iter().zip(&s.terrain.works.gates).map(|(g, p)| format!("gate {:.0} {:.0} {}\n", p.pos[0], p.pos[2], (g.hp > 0.0) as u8)).collect();
                        let walls: String = s.terrain.works.pieces.iter().enumerate().filter(|(_, p)| siege::soft(p.id)).map(|(k, p)| format!("wall {:.0} {:.0} {}\n", p.pos[0], p.pos[2], (s.walls[k] > 0.0) as u8)).collect();
                        let engines: String = s.engines.iter().filter(|e| e.hp > 0.0).map(|e| format!("engine {:.0} {:.0} {}\n", e.pos[0], e.pos[2], e.kind)).collect();
                        let flags: String = s.game.as_ref().unwrap().flags.iter().map(|f| format!("flag {:.0} {:.0} {}\n", f.pos.0, f.pos.1, f.owner)).collect();
                        std::fs::write(std::path::Path::new(&f).join(format!("{map}_{race}_{}.txt", s.tick / 30)), gates + &walls + &engines + &flags + &men).unwrap();
                    }
                    for e in s.events.drain(..).filter(|e| matches!(e.what, What::Order)) {
                        log.push(format!("{}s:{}:{}{}", s.tick / 30, e.b as u32, ["", "mass", "pincer", "feint", "hold", "raid", "bombard", "storm", "regroup", "sally", "keep", "stand", "hunt"][e.a as usize % 100], e.a as usize / 100));
                    }
                }
                let g = s.game.as_ref().unwrap();
                println!("{map} mode {mode} race {race}: winner {} at {} s, kills {:?}, {:.2} ms a tick, broken {}\n   {}", g.winner, s.tick / 30, s.kills, from.elapsed().as_secs_f32() * 1000.0 / s.tick as f32, s.walls.iter().filter(|w| **w <= 0.0).count(), log.join(" "));
                assert!(log.len() > 3);
            });
        });
    }
}
