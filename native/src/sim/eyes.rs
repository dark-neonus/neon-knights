//! What each side knows of the other: only what its living men see, and for a while what they saw. And the ways its orders lead along.
use super::*;

/// Side of one plot of the field in the commander's memory, and how far men make out enemies in clear weather, in metres.
pub const PLOT: f32 = 48.0;
pub(super) const VIEW: f32 = 170.0;
/// Seconds an enemy out of sight is remembered, by level.
const MEMORY: [u32; 5] = [15, 25, 40, 55, 70];
/// Ticks for which a plot stays clear after a look. They look every second, but at the edge of sight now this way, now that: with less the fog would flicker there.
const LATE: u32 = 120;
/// Ticks until an ordered way is known, and most ways kept.
const SEARCH: u32 = 45;
const WAYS: usize = 72;
/// Metres around the wall of its castle, and around its camp, in which a side misses nothing.
const WATCHED: f32 = 60.0;
const CAMP: f32 = 110.0;

/// Enemies seen in one plot.
#[derive(Clone, Copy, Default, Serialize, Deserialize)]
#[serde(default)]
struct Sight {
    plot: u32,
    n: f32,
    at: (f32, f32),
    go: (f32, f32),
    seen: u32,
}

/// Enemies close together, as far as they are known.
#[derive(Clone, Copy, Default, Serialize, Deserialize)]
#[serde(default)]
pub struct Horde {
    pub n: f32,
    pub at: (f32, f32),
    /// Where they are going, metres a second.
    pub go: (f32, f32),
    pub seen: u32,
}

#[derive(Clone, Default, Serialize, Deserialize)]
#[serde(default)]
pub struct Eyes {
    sights: Vec<Sight>,
    /// When every plot was last looked at.
    pub(super) looked: Vec<u32>,
    pub hordes: Vec<Horde>,
    /// When any enemy was last seen.
    met: u32,
}

impl Eyes {
    /// The plots in which enemies were seen just now.
    pub(super) fn fresh(&self, now: u32) -> impl Iterator<Item = usize> + '_ {
        self.sights.iter().filter(move |s| s.seen + 60 > now).map(|s| s.plot as usize)
    }

    /// Enemies known to be near a place.
    pub fn near(&self, p: (f32, f32), r: f32) -> u32 {
        self.plots(p, r).map(|s| s.1).sum::<f32>() as u32
    }

    /// Where enemies were seen, as long as it is remembered.
    pub(super) fn places(&self) -> impl Iterator<Item = (f32, f32)> {
        self.sights.iter().map(|s| s.at)
    }

    /// The enemies near a place, plot by plot: where, and how many.
    pub(super) fn plots(&self, p: (f32, f32), r: f32) -> impl Iterator<Item = ((f32, f32), f32)> {
        self.sights.iter().filter(move |s| off(s.at, p) < r).map(|s| (s.at, s.n))
    }
}

pub(super) fn off(a: (f32, f32), b: (f32, f32)) -> f32 {
    (a.0 - b.0).hypot(a.1 - b.1)
}

/// The ways to a place that no flag marks: for men, riders and beasts.
#[derive(Default, Serialize, Deserialize)]
#[serde(default)]
pub struct Way {
    pub to: (f32, f32),
    /// Known from this tick on; last asked for.
    due: u32,
    used: u32,
    /// Searched only this far around; 0: everywhere.
    most: f32,
    #[serde(skip)]
    flow: Vec<Flow>,
    #[serde(skip)]
    rx: Option<Mutex<Receiver<Vec<Flow>>>>,
}

/// For saving: what is searched again after loading is left out, as in the file.
impl Clone for Way {
    fn clone(&self) -> Self {
        Way { flow: vec![], rx: None, ..*self }
    }
}

#[cfg(test)]
impl Way {
    pub fn due(&self) -> u32 { self.due }
}

fn search(t: &Terrain, to: (f32, f32), most: f32, part: [bool; 2]) -> Vec<Flow> {
    let most = if most > 0.0 { most } else { f32::MAX };
    [(Climber::Man, true), (Climber::Horse, part[0]), (Climber::Beast, part[1])].map(|(c, on)| if on { t.flow_for(c, to, most) } else { Flow::default() }).into()
}

impl Way {
    /// The field for men on foot, once it is known.
    pub(super) fn walk(&self, now: u32) -> Option<&Flow> {
        self.flow.first().filter(|_| now >= self.due)
    }
}

impl Sim {
    /// Number of the plot at a place.
    pub(super) fn plot(&self, x: f32, z: f32) -> usize {
        (z / PLOT) as usize * (self.terrain.size / PLOT).ceil() as usize + (x / PLOT) as usize
    }

    /// The plots in which a side sees enemies at this time. None outside a match: then everybody knows everything.
    pub(super) fn told(&self, team: usize) -> Option<std::collections::HashSet<usize>> {
        let e = self.game.as_ref()?.eyes.get(team)?;
        Some(e.sights.iter().filter(|s| s.seen + 60 > self.tick).map(|s| s.plot as usize).collect())
    }

    /// The fog of war: plot by plot (rows from the north, `PLOT` metres each) whether a side sees it now. The same that its commander
    /// gets to know. Empty outside a match: everything is seen.
    pub fn clear(&self, team: usize) -> Vec<bool> {
        let Some(e) = self.game.as_ref().and_then(|g| g.eyes.get(team)).filter(|e| !e.looked.is_empty()) else { return vec![] };
        let n = (self.terrain.size / PLOT).ceil() as usize;
        let mut v: Vec<bool> = e.looked.iter().map(|t| *t != 0 && t + LATE > self.tick).collect();
        v.resize(n * n, false);
        // And where the country people saw the last men.
        for s in e.sights.iter().filter(|s| s.seen + LATE > self.tick) {
            v[s.plot as usize] = true;
        }
        v
    }

    /// Is a place clear of fog in what `clear` gave?
    pub fn in_clear(&self, clear: &[bool], p: &[f32; 3]) -> bool {
        clear.is_empty() || clear.get(self.plot(p[0], p[2])).copied().unwrap_or(false)
    }

    /// Is the line between two places above land and walls?
    pub(super) fn overland(&self, a: [f32; 3], b: (f32, f32)) -> bool {
        let y = self.terrain.height(b.0, b.1) + 2.5;
        let n = (off((a[0], a[2]), b) / 14.0).ceil().max(1.0);
        (1..n as i32).all(|k| {
            let f = k as f32 / n;
            self.terrain.cover(a[0] + (b.0 - a[0]) * f, a[2] + (b.1 - a[2]) * f) < a[1] + 2.5 + (y - a[1] - 2.5) * f
        })
    }

    /// The men of a team look around. `spent`: the enemy has no more men to send.
    pub(super) fn look(&self, eyes: &mut Eyes, team: usize, spent: bool) {
        let n = (self.terrain.size / PLOT).ceil() as usize;
        let plot = |p: &[f32; 3]| self.plot(p[0], p[2]);
        eyes.looked.resize(n * n, 0);
        // The highest man of every plot looks for all in it.
        let mut own: std::collections::BTreeMap<usize, [f32; 3]> = Default::default();
        // Of the enemies of a plot: their number, sums of place and way, and how far the best lit of them shows.
        let mut foes: std::collections::BTreeMap<usize, (f32, [f32; 4], f32)> = Default::default();
        for u in self.units.iter().filter(|u| u.alive && soldier(u)) {
            if u.team as usize == team {
                let e = own.entry(plot(&u.pos)).or_insert(u.pos);
                if u.pos[1] > e[1] {
                    *e = u.pos;
                }
            } else {
                let e = foes.entry(plot(&u.pos)).or_default();
                e.0 += 1.0;
                e.2 = e.2.max(self.shows(u));
                e.1.iter_mut().zip([u.pos[0], u.pos[2], u.vel[0], u.vel[1]]).for_each(|(a, b)| *a += b);
            }
        }
        // In the dark the commanders know little more than their men.
        let (view, now) = (self.notice(VIEW).min(self.murk() * 1.5), self.tick.max(1));
        let shown = |o: usize, to: (f32, f32)| foes.get(&o).map_or(Self::dim_reach(self.lit(to.0, to.1)), |f| f.2);
        let middle = |o: usize| foes.get(&o).map_or(((o % n) as f32 * PLOT + PLOT / 2.0, (o / n) as f32 * PLOT + PLOT / 2.0), |f| (f.1[0] / f.0, f.1[1] / f.0));
        let mut each = |p: (f32, f32), r: f32, see: &dyn Fn(usize, (f32, f32)) -> bool| {
            let at = |v: f32| ((v / PLOT).max(0.0) as usize).min(n - 1);
            for z in at(p.1 - r)..=at(p.1 + r) {
                for x in at(p.0 - r)..=at(p.0 + r) {
                    let o = z * n + x;
                    if eyes.looked[o] != now && see(o, middle(o)) {
                        eyes.looked[o] = now;
                    }
                }
            }
        };
        for p in own.values() {
            each((p[0], p[2]), view, &|o, to| { let d = off((p[0], p[2]), to); d < view.min(shown(o, to) * (1.5 - 0.5 * self.light.dark)) && (d < 30.0 || self.overland(*p, to)) });
        }
        for p in self.places.iter().filter(|p| p.kind == places::WATCH && p.owner == team as i8) {
            let far = places::LOOKOUT.min(self.murk() * 2.0);
            each((p.pos[0], p.pos[2]), far, &|o, to| off((p.pos[0], p.pos[2]), to) < far.min(shown(o, to) * (2.0 - self.light.dark)) && self.watched(team as u8, to.0, to.1));
        }
        // At home the whole people look out.
        for (castle, _) in self.terrain.works.castles.iter().zip(&self.owners).filter(|c| *c.1 as usize == team) {
            each(castle.centre, castle.half + WATCHED, &|_, to| off(to, castle.centre) < castle.half + WATCHED);
        }
        each(self.base[team], CAMP, &|_, to| off(to, self.base[team]) < CAMP);
        let keep = MEMORY[self.wits(team) - 1] * 30;
        eyes.sights.retain(|s| eyes.looked[s.plot as usize] != now && s.seen + keep > now);
        for (c, (k, v, _)) in foes.into_iter().filter(|f| eyes.looked[f.0] == now) {
            eyes.sights.push(Sight { plot: c as u32, n: k, at: (v[0] / k, v[1] / k), go: (v[2] / k, v[3] / k), seen: now });
        }
        if eyes.sights.iter().any(|s| s.seen == now) {
            eyes.met = now;
        }
        // Of the last few men of a beaten army the country people tell after a minute, or the search would never end.
        let left: Vec<&Unit> = self.units.iter().filter(|u| u.alive && u.team as usize != team && soldier(u)).collect();
        let me = self.units.get(self.player.id as usize); // of him nobody tells
        if now > eyes.met + 60 * 30 && left.len() < (self.last_few() as usize).max(25) && spent {
            eyes.sights = left.iter().filter(|u| !me.is_some_and(|m| std::ptr::eq(m, **u))).map(|u| Sight { plot: plot(&u.pos) as u32, n: 1.0, at: (u.pos[0], u.pos[2]), go: (0.0, 0.0), seen: now }).collect();
        }
        // Plots that touch belong to one horde.
        eyes.hordes.clear();
        let mut left: Vec<usize> = (0..eyes.sights.len()).collect();
        while let Some(first) = left.pop() {
            let (mut todo, mut h) = (vec![first], Horde::default());
            while let Some(i) = todo.pop() {
                let s = eyes.sights[i];
                h.n += s.n;
                h.at = (h.at.0 + s.at.0 * s.n, h.at.1 + s.at.1 * s.n);
                h.go = (h.go.0 + s.go.0 * s.n, h.go.1 + s.go.1 * s.n);
                h.seen = h.seen.max(s.seen);
                left.retain(|j| {
                    let near = off(eyes.sights[*j].at, s.at) < PLOT * 1.3;
                    if near {
                        todo.push(*j);
                    }
                    !near
                });
            }
            (h.at, h.go) = ((h.at.0 / h.n, h.at.1 / h.n), (h.go.0 / h.n, h.go.1 / h.n));
            eyes.hordes.push(h);
        }
        eyes.hordes.sort_by(|a, b| b.n.total_cmp(&a.n));
    }

    /// How well a side plans, 1 to 5: longer memory, quicker changes, more parties. It never knows more than its men.
    pub(super) fn wits(&self, team: usize) -> usize {
        if team == 1 { self.level.clamp(1, 5) as usize } else { 3 }
    }

    /// Number from 1 of the way to a place; it is searched beside the battle. 0 if nobody could get there, or if too many are wanted. `most`: only for those not further away, 0 for all.
    pub(super) fn way_to(&mut self, to: (f32, f32), most: f32) -> u32 {
        let Some(to) = self.footing(to) else { return 0 };
        if let Some(k) = (0..self.ways.len()).find(|k| off(self.ways[*k].to, to) < 8.0 && (self.ways[*k].most == 0.0 || self.ways[*k].most >= most && most > 0.0)) {
            self.ways[k].used = self.tick;
            return k as u32 + 1;
        }
        let old = (0..self.ways.len()).min_by_key(|k| self.ways[*k].used).filter(|k| self.ways[*k].used + 90 <= self.tick && self.ways[*k].due < self.tick);
        if old.is_none() && self.ways.len() >= WAYS {
            return 0;
        }
        let w = Way { to, due: self.tick + SEARCH, used: self.tick, most, flow: vec![], rx: Some(self.search_way(to, most)) };
        match old {
            Some(k) => {
                self.ways[k] = w;
                k as u32 + 1
            }
            None => {
                self.ways.push(w);
                self.ways.len() as u32
            }
        }
    }

    fn search_way(&self, to: (f32, f32), most: f32) -> Mutex<Receiver<Vec<Flow>>> {
        let (tx, rx) = channel();
        let (t, part) = (self.terrain.clone(), [!self.kin[0].is_empty(), !self.kin[1].is_empty()]);
        std::thread::spawn(move || tx.send(search(&t, to, most, part)));
        Mutex::new(rx)
    }

    /// Open ground near a place that can be reached.
    pub(super) fn footing(&self, p: (f32, f32)) -> Option<(f32, f32)> {
        let size = self.terrain.size;
        let fine = |q: &(f32, f32)| q.0 > 4.0 && q.1 > 4.0 && q.0 < size - 4.0 && q.1 < size - 4.0 && !self.terrain.is_blocked(q.0, q.1) && self.terrain.height(q.0, q.1) > crate::land::world::WATER
            && self.flow[0].ground[self.terrain.cell(q.0, q.1)] != 0;
        (0..73).map(|k| {
            let (r, a) = (((k + 11) / 12) as f32 * 9.0, k as f32 * std::f32::consts::TAU / 12.0);
            (p.0 + a.sin() * r, p.1 + a.cos() * r)
        }).find(fine)
    }

    /// Ways that have been searched long enough are opened, always at the same tick.
    pub(super) fn step_ways(&mut self, m: &Match) {
        for s in m.squads.iter().filter(|s| s.to != 0) {
            self.ways[s.to as usize - 1].used = self.tick;
        }
        for w in self.ways.iter_mut().filter(|w| w.due == self.tick) {
            if let Some(rx) = w.rx.take() {
                w.flow = rx.into_inner().unwrap().recv().expect("the way is searched");
            }
        }
    }

    /// After a wall or gate has fallen: the short ways, those in and around castles, are searched again.
    pub(super) fn renew_ways(&mut self) {
        for k in 0..self.ways.len() {
            let w = &self.ways[k];
            if w.most > 0.0 && w.due < self.tick && w.used + 300 > self.tick {
                let rx = self.search_way(w.to, w.most);
                (self.ways[k].rx, self.ways[k].due) = (Some(rx), self.tick + SEARCH);
            }
        }
    }

    /// For a loaded battle.
    pub(super) fn search_again(&mut self) {
        let (t, part) = (self.terrain.clone(), [!self.kin[0].is_empty(), !self.kin[1].is_empty()]);
        std::thread::scope(|s| for c in self.ways.chunks_mut(9) {
            let t = &t;
            s.spawn(move || for w in c { w.flow = search(t, w.to, w.most, part); });
        });
        let n = self.ways.len() as u32;
        if let Some(m) = &mut self.game {
            m.squads.iter_mut().filter(|s| s.to > n).for_each(|s| s.to = 0);
        }
    }

    /// Where a man's orders lead him, and the way there.
    pub(super) fn aim<'a>(&'a self, m: &'a Match, u: &Unit) -> Option<((f32, f32), &'a Flow)> {
        let s = m.squads.get(u.squad as usize)?;
        let class = Climber::of(u.kind);
        if let Some(w) = (s.to as usize).checked_sub(1).and_then(|k| self.ways.get(k)).filter(|w| self.tick >= w.due && !w.flow.is_empty()) {
            let f = &w.flow[class as usize];
            let f = if f.ground.is_empty() { &w.flow[0] } else { f };
            // On stairs the ground below is closed: there it counts whether the way leads past their foot. Else he would turn round on the
            // steps to go by the flag's way, and at the top by this one again, for ever.
            let stairs = || self.terrain.works.ramps.get(self.terrain.ramp_at(u.pos[0], u.pos[2], u.pos[1]) as usize).is_some_and(|r| f.ground[r.entry as usize] != 0);
            if u.deck != NONE || f.ground[self.terrain.cell(u.pos[0], u.pos[2])] != 0 || stairs() {
                return Some((w.to, f));
            }
        }
        let flag = m.flags.get(s.goal)?;
        if let Some(h) = self.entry(s).filter(|h| self.owners[h.castle as usize] != u.team && matches!(class, Climber::Man)) {
            // Through his own gate or breach first.
            let c = &self.terrain.works.castles[h.castle as usize];
            // Who is up on the wall or on its stairs needs no gate any more. Without this the line of the gate ran across some stairs:
            // above it he was sent down, below it up again.
            let over = u.deck != NONE || self.terrain.ramp_at(u.pos[0], u.pos[2], u.pos[1]) != NONE;
            let past = (over || (u.pos[0] - h.at.0) * h.out.0 + (u.pos[2] - h.at.1) * h.out.1 < 3.0) && (u.pos[0] - c.centre.0).abs().max((u.pos[2] - c.centre.1).abs()) < c.half;
            if !past && c.flag == flag.pos {
                return Some((h.at, &h.flow));
            }
        }
        Some((flag.pos, match class {
            Climber::Man => &flag.flow,
            class => self.kin[class as usize - 1].get(s.goal + 2).unwrap_or(&flag.flow),
        }))
    }

    /// The gate or breach that a squad attacks through or guards.
    pub(super) fn entry(&self, s: &Squad) -> Option<&Hole> {
        self.holes.get((s.entry as usize).checked_sub(1)?)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Fog of war: near men, the player and home it is clear; enemies elsewhere are unknown to the map and to the commander alike.
    #[test]
    fn a_side_sees_only_near_its_men_and_home() {
        let m = crate::land::world::Map::load("L09", 3);
        let mut s = Sim::new(m.terrain, m.bases);
        s.start_counts(&m.flags, [vec![12], vec![12]], [0, 0], 1e9);
        let (home, far) = (s.base[0], s.base[1]);
        for u in s.units.iter_mut() {
            let b = if u.team == 0 { home } else { far };
            u.pos = [b.0, s.terrain.height(b.0, b.1), b.1];
        }
        let seen = |s: &Sim, p: (f32, f32)| {
            let mut e = Eyes::default();
            s.look(&mut e, 0, false);
            let clear = e.looked[s.plot(p.0, p.1)] != 0;
            assert_eq!(clear, e.near(p, 60.0) > 0 || p != far, "the map and the commander know the same");
            clear
        };
        assert!(seen(&s, home));
        assert!(!seen(&s, far));
        // One single man as a scout is enough.
        let spy = s.units.iter().position(|u| u.team == 0).unwrap();
        s.units[spy].pos = [far.0 + 30.0, s.terrain.height(far.0 + 30.0, far.1), far.1];
        assert!(seen(&s, far));
        // Home stays clear with nobody there.
        for u in s.units.iter_mut().filter(|u| u.team == 0) { u.alive = false; }
        assert!(seen(&s, home));
        assert!(!seen(&s, far));
    }
}
