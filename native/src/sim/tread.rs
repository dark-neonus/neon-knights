//! The weight of the giants: they pick up speed and turn slowly, tread down what is small, ram walls, stomp, and keep their bodies apart.
use std::f32::consts::FRAC_PI_2;

use super::*;

/// Turning: radians a second at most, and how fast that is picked up.
const TURN: f32 = 0.45;
const TURN_ACC: f32 = 0.5;
/// Metres a second gained and lost in a second.
const ACC: f32 = 1.0;
const BRAKE: f32 = 2.2;
/// Metres beyond its half width within which a small house falls under it, and ticks between two looks.
const SMASH: f32 = 3.0;
const LOOK: u32 = 8;
/// The great stomp: seconds until the feet land and in all, and until the next one.
const SLAM: f32 = 1.2;
const STOMP: f32 = 2.2;
const STOMP_WAIT: f32 = 22.0;
/// Metres from a front foot: under it an enemy dies, to this far off he is hurt and thrown; harm right beside the foot.
const UNDER: f32 = 2.5;
const REACH: f32 = 13.0;
const STOMP_HARM: f32 = 150.0;
/// Enemies before its feet that make a bot stomp.
const CROWD: u32 = 4;
/// The rush at a wall: metres stepped back, then seconds until it has stepped back, sets off, strikes, and is free again.
const BACK: f32 = 8.0;
const RAM_T: [f32; 4] = [2.4, 2.9, 4.0, 5.2];
/// Share of a whole piece that one rush takes.
const RUSH: f32 = 0.52;
/// Stretches of wall this near are neighbours, and a giant needs so many fallen ones side by side to pass.
pub(super) const NEIGHBOUR: f32 = 19.0;
const GAP: usize = 3;
/// The player's paces, as shares of the beast's own: back, halt, walk, fast.
const PACES: [f32; 4] = [-0.45, 0.0, 1.0, TROT];
/// Rows for the view: the two moves that have no clip of their own.
const SHOW_STOMP: f32 = -1.0;
const SHOW_RAM: f32 = -2.0;

#[derive(Clone, Copy, Default, PartialEq)]
pub enum Deed {
    #[default]
    Walk,
    Stomp,
    Ram,
}

#[derive(Clone, Copy, Default)]
pub struct Tread {
    spin: f32,
    speed: f32,
    pub deed: Deed,
    t: f32,
    wait: f32,
    /// The piece it rams, the way to it, and how far off it started, how far back it goes and where it strikes.
    piece: usize,
    way: [f32; 2],
    run: [f32; 3],
    /// The stretch of wall a bot is after, from 1, and whether the way through is open there.
    aim: usize,
    open: bool,
}

/// Small and of no use in war: a giant walks through it.
fn small(id: &str) -> bool {
    matches!(id, "B11" | "B12" | "B13" | "B14" | "B28")
}

impl Sim {
    /// What the view shows instead of the clip, and the seconds in it.
    pub fn tread_pose(&self, i: usize) -> Option<(f32, f32)> {
        let t = self.tread.get(&(i as u32)).filter(|t| t.deed != Deed::Walk)?;
        Some((if t.deed == Deed::Stomp { SHOW_STOMP } else { SHOW_RAM }, t.t))
    }

    /// Seconds until the player's giant can stomp again.
    pub fn stomp_wait(&self) -> f32 {
        self.driven().and_then(|i| self.tread.get(&(i as u32))).map_or(0.0, |t| (t.wait / STOMP_WAIT).clamp(0.0, 1.0))
    }

    /// Picks up speed and turns as its mass allows. `want`: the way it would go, its length the share of its speed.
    pub(super) fn heavy(&mut self, i: usize, u: &mut Unit, want: [f32; 2], speed: f32) {
        let l = want[0].hypot(want[1]);
        let off = if l > 0.0 { angle_delta(u.yaw, want[0].atan2(want[1])) } else { 0.0 };
        let turn = off.signum() * TURN.min((2.0 * TURN_ACC * off.abs()).sqrt() * 0.8);
        let go = l.min(1.0) * speed * off.cos().max(0.0).powi(2);
        self.weigh(i, u, turn, go);
    }

    /// Each press of forward or back changes the pace by one step.
    pub(super) fn set_pace(&mut self, input: Input) {
        let (s, c) = input.yaw.sin_cos();
        let ahead = input.walk[0] * s + input.walk[1] * c;
        let key = (ahead > 0.5) as i8 - (ahead < -0.5) as i8;
        let p = &mut self.player;
        if key != p.pace_key {
            (p.pace, p.pace_key) = ((p.pace + key).clamp(-1, 2), key);
        }
    }

    /// The player's beast: it holds its pace; at the reins the sides turn it. Where he looks does not matter.
    pub(super) fn steer(&mut self, i: usize, u: &mut Unit, input: Input, speed: f32) {
        let (s, c) = input.yaw.sin_cos();
        let right = if self.player.reins { input.walk[1] * s - input.walk[0] * c } else { 0.0 };
        self.weigh(i, u, -right.clamp(-1.0, 1.0) * TURN, PACES[(self.player.pace + 1) as usize] * speed);
    }

    /// Where the E key takes him on his beast: 9 into a basket, 10 up to the lookout, 11 to the reins.
    pub(super) fn rein_key(&self, u: &Unit) -> Option<u8> {
        let team = self.units[u.mount as usize - 1].team as usize;
        let (basket, tower) = (self.baskets[team][2] > 0.0, self.towers[team][4] > 0.0);
        if self.player.reins {
            if tower { Some(10) } else { basket.then_some(9) }
        } else if u.rung.abs() == 3.0 {
            Some(11)
        } else if u.rung > 0.0 && u.rung <= 1.0 {
            Some(if basket { 9 } else { 11 })
        } else {
            None
        }
    }

    pub(super) fn go_to(&mut self, u: &mut Unit, station: u8) {
        let deck = self.decks[self.units[u.mount as usize - 1].team as usize];
        match station {
            9 => (u.rung, self.player.reins) = (if u.seat[0] < 0.0 { -2.0 } else { 2.0 } + DT * u.seat[0].signum(), false),
            10 => (u.rung, self.player.reins) = (DT, false),
            _ => {
                if u.rung.abs() >= 2.0 {
                    u.rung = u.rung.signum() * (4.0 + DT);
                } else {
                    (u.rung, u.seat) = (0.0, [0.0, deck[3] + deck[2] * 0.8]);
                }
                (self.player.reins, self.player.command) = (true, u.mount);
            }
        }
    }

    fn weigh(&mut self, i: usize, u: &mut Unit, turn: f32, go: f32) {
        let t = self.tread.entry(i as u32).or_default();
        t.spin += (turn - t.spin).clamp(-TURN_ACC * 2.0 * DT, TURN_ACC * 2.0 * DT);
        t.speed += (go - t.speed).clamp(-BRAKE * DT, ACC * DT);
        u.yaw += t.spin * DT;
        u.vel = [u.yaw.sin() * t.speed, u.yaw.cos() * t.speed];
    }

    /// How far a body with its lookout reaches behind the middle.
    fn tail(&self, team: u8) -> f32 {
        let t = self.towers[team as usize];
        DEFS[BEAST as usize].long.max(t[5] - t[3])
    }

    /// Two giants never stand in each other: both step aside, along the shortest way between their backs.
    pub(super) fn apart(&self, i: usize, u: &Unit) -> [f32; 2] {
        let def = &DEFS[BEAST as usize];
        let back = self.tail(u.team);
        let mut push = [0.0f32; 2];
        for &j in self.beasts.iter().filter(|j| **j as usize != i) {
            let o = &self.units[j as usize];
            let (far, rear) = (2.0 * (def.wide + def.long) + 4.0, self.tail(o.team));
            if !o.alive || dist2(&o.pos, &u.pos) > far * far {
                continue;
            }
            let mut most = [0.0f32; 3];
            for a in 0..4 {
                let along = -back + (back + def.long) * a as f32 / 3.0;
                let p = [u.pos[0] + u.yaw.sin() * along, u.pos[2] + u.yaw.cos() * along];
                let k = ((p[0] - o.pos[0]) * o.yaw.sin() + (p[1] - o.pos[2]) * o.yaw.cos()).clamp(-rear, def.long);
                let (dx, dz) = (p[0] - o.pos[0] - o.yaw.sin() * k, p[1] - o.pos[2] - o.yaw.cos() * k);
                // Exactly on one another: the lower number goes one way, the higher the other.
                let l = dx.hypot(dz);
                let (dx, dz, l) = if l < 0.05 { (if i < j as usize { 1.0 } else { -1.0 }, 0.3, 1.0) } else { (dx, dz, l) };
                let deep = (2.0 * def.wide - l).max(0.0) / (2.0 * def.wide);
                if deep > most[2] {
                    most = [dx / l * deep, dz / l * deep, deep];
                }
            }
            push = [push[0] + most[0], push[1] + most[1]];
        }
        push
    }

    /// Small houses under and before it fall at once.
    pub(super) fn smash(&mut self, i: usize, u: &Unit) {
        if (self.tick + i as u32) % LOOK != 0 || self.owners.is_empty() {
            return;
        }
        let def = &DEFS[BEAST as usize];
        let front = [u.pos[0] + u.yaw.sin() * def.long, u.pos[1], u.pos[2] + u.yaw.cos() * def.long];
        let r = (def.wide + SMASH) * (def.wide + SMASH);
        let near: Vec<usize> = self.terrain.works.pieces.iter().enumerate()
            .filter(|(k, p)| small(p.id) && self.walls[*k] > 0.0 && self.walls[*k] < f32::MAX && (dist2(&p.pos, &u.pos) < r || dist2(&p.pos, &front) < r))
            .map(|q| q.0).collect();
        for k in near {
            self.hurt_wall(k, 1.0e9);
        }
    }

    /// Can a giant of that team ram this piece?
    fn rammed(&self, team: u8, k: usize) -> bool {
        let p = &self.terrain.works.pieces[k];
        !small(p.id) && !matches!(p.id, "B20" | "B21" | "B33") && self.walls[k] > 0.0 && self.walls[k] < f32::MAX && self.owners[p.castle as usize] != team && self.strength(p).is_some()
    }

    /// The fallen stretches of a castle's wall that hang together with stretch `k`.
    fn breach_at(&self, fallen: &[usize], k: usize) -> Vec<usize> {
        let at = |k: usize| self.terrain.works.pieces[k].pos;
        let mut all = vec![k];
        let mut n = 0;
        while n < all.len() {
            let p = at(all[n]);
            all.extend(fallen.iter().copied().filter(|j| !all.contains(j) && dist2(&at(*j), &p) < NEIGHBOUR * NEIGHBOUR).collect::<Vec<_>>());
            n += 1;
        }
        all
    }

    fn fallen(&self, c: usize) -> Vec<usize> {
        self.terrain.works.pieces.iter().enumerate().filter(|(k, p)| p.castle as usize == c && siege::soft(p.id) && self.walls[*k] <= 0.0).map(|q| q.0).collect()
    }

    /// Too narrow a gap: a giant does not squeeze through it.
    pub(super) fn narrow(&self, from: &[f32; 3], to: &[f32; 3]) -> bool {
        if self.owners.is_empty() {
            return false;
        }
        let pieces = &self.terrain.works.pieces;
        let near = |k: &usize| { let p = &pieces[*k].pos; dist2(to, p) < 10.0 * 10.0 && dist2(to, p) < dist2(from, p) };
        (0..pieces.len()).filter(|k| self.walls[*k] <= 0.0 && siege::soft(pieces[*k].id) && near(k))
            .any(|k| self.breach_at(&self.fallen(pieces[k].castle as usize), k).len() < GAP)
    }

    /// Which stretch of castle `c` a bot giant goes for, and whether it can already walk through there: a wide enough gap, else one more piece beside a narrow one, else the nearest.
    pub(super) fn wall_aim(&mut self, i: usize, u: &Unit, c: usize, skip: impl Fn(usize) -> bool) -> Option<(usize, bool)> {
        let known = self.tread.get(&(i as u32)).map(|t| (t.aim, t.open));
        if let Some((aim, open)) = known.filter(|(a, o)| *a > 0 && (self.tick + i as u32) % 15 != 0 && (*o || self.walls.get(a - 1).is_some_and(|w| *w > 0.0))) {
            return Some((aim - 1, open));
        }
        let fallen = self.fallen(c);
        let pieces = &self.terrain.works.pieces;
        let far = |k: &usize| dist2(&u.pos, &pieces[*k].pos);
        let gap = fallen.iter().copied().filter(|k| self.breach_at(&fallen, *k).len() >= GAP)
            // Through the middle of it, not past its edge.
            .filter(|k| fallen.iter().filter(|j| dist2(&pieces[**j].pos, &pieces[*k].pos) < NEIGHBOUR * NEIGHBOUR).count() >= GAP)
            .min_by(|a, b| far(a).total_cmp(&far(b)));
        let aim = gap.map(|k| (k, true)).or_else(|| {
            let beside = |k: &usize| fallen.iter().any(|j| dist2(&pieces[*j].pos, &pieces[*k].pos) < NEIGHBOUR * NEIGHBOUR);
            (0..pieces.len()).filter(|k| pieces[*k].castle as usize == c && siege::soft(pieces[*k].id) && self.rammed(u.team, *k) && !skip(*k))
                .map(|k| (far(&k) * if beside(&k) { 0.1 } else { 1.0 }, k))
                .min_by(|a, b| a.0.total_cmp(&b.0)).map(|q| (q.1, false))
        })?;
        let t = self.tread.entry(i as u32).or_default();
        (t.aim, t.open) = (aim.0 + 1, aim.1);
        Some(aim)
    }

    /// The way out of the wall of piece `k`, on the side where `at` is, and how far off it that is and along it.
    pub(super) fn face_of(&self, k: usize, at: &[f32; 3]) -> ([f32; 2], f32, f32) {
        let p = &self.terrain.works.pieces[k];
        let (s, c) = p.yaw.to_radians().sin_cos();
        let (dx, dz) = (at[0] - p.pos[0], at[2] - p.pos[2]);
        let side = if dx * s + dz * c < 0.0 { -1.0 } else { 1.0 };
        ([s * side, c * side], (dx * s + dz * c) * side, dx * c - dz * s)
    }

    /// Begins the rush if it stands square before the wall.
    pub(super) fn charge(&mut self, i: usize, u: &Unit, k: usize) -> bool {
        let (out, along, side) = self.face_of(k, &u.pos);
        let long = DEFS[BEAST as usize].long;
        if !self.rammed(u.team, k) || along <= 0.0 || along > long + 13.0 || side.abs() > 8.0 || angle_delta(u.yaw, (-out[0]).atan2(-out[1])).abs() > 0.15 {
            return false;
        }
        // As far back as there is room.
        let free = |d: f32| !self.terrain.is_blocked(u.pos[0] + out[0] * d, u.pos[2] + out[1] * d);
        let back = [1.0, 0.7, 0.4, 0.0].map(|k| BACK * k).into_iter().find(|d| free(*d) && free(*d * 0.5)).unwrap_or(0.0);
        let t = self.tread.entry(i as u32).or_default();
        (t.deed, t.t, t.piece, t.way, t.spin, t.speed) = (Deed::Ram, 0.0, k, out, 0.0, 0.0);
        t.run = [along, along + back, along.min(long + 1.0)];
        true
    }

    /// The player orders a blow while a wall is close before him: that is a rush.
    pub(super) fn charge_near(&mut self, i: usize, u: &Unit) -> bool {
        if self.owners.is_empty() {
            return false;
        }
        let near = (0..self.terrain.works.pieces.len()).filter(|k| self.rammed(u.team, *k) && dist2(&u.pos, &self.terrain.works.pieces[*k].pos) < 30.0 * 30.0)
            .min_by(|a, b| dist2(&u.pos, &self.terrain.works.pieces[*a].pos).total_cmp(&dist2(&u.pos, &self.terrain.works.pieces[*b].pos)));
        near.is_some_and(|k| self.charge(i, u, k))
    }

    /// Raises its front for the stomp, if one is due and worth it.
    pub(super) fn raise(&mut self, i: usize, u: &Unit, ordered: bool, bot: bool) {
        let def = &DEFS[BEAST as usize];
        let t = self.tread.entry(i as u32).or_default();
        t.wait -= DT;
        if t.wait > 0.0 || t.deed != Deed::Walk || !(ordered || bot && (self.tick + i as u32) % LOOK == 0) {
            return;
        }
        let mut n = 0;
        if !ordered {
            let (x, z) = (u.pos[0] + u.yaw.sin() * def.long, u.pos[2] + u.yaw.cos() * def.long);
            let units = &self.units;
            self.coarse.each(x, z, def.wide + 2.0, |j| n += (units[j].alive && units[j].team != u.team && units[j].kind != BEAST && (units[j].pos[1] - u.pos[1]).abs() < 4.0 && dist2(&units[j].pos, &[x, 0.0, z]) < 64.0) as u32);
        }
        if ordered || n >= CROWD {
            let t = self.tread.entry(i as u32).or_default();
            (t.deed, t.t, t.wait, t.spin, t.speed) = (Deed::Stomp, 0.0, STOMP_WAIT, 0.0, 0.0);
        }
    }

    /// A move under way: nothing breaks it off. True while it lasts.
    pub(super) fn deed(&mut self, i: usize, u: &mut Unit, terrain: &Terrain, by: u32) -> bool {
        let Some(mut t) = self.tread.get(&(i as u32)).copied().filter(|t| t.deed != Deed::Walk) else { return false };
        let was = t.t;
        t.t += DT;
        let passed = |at: f32| was < at && t.t >= at;
        u.vel = [0.0; 2];
        u.strike = -1.0;
        // Seen from afar it swings its head.
        (u.anim, u.anim_t) = (ANIM_ATTACK + 2, t.t * 2.4 / if t.deed == Deed::Ram { RAM_T[3] } else { STOMP });
        if t.deed == Deed::Stomp {
            if passed(SLAM) {
                self.stomp_down(u, by);
            }
            if t.t >= STOMP {
                t.deed = Deed::Walk;
            }
        } else {
            let [from, far, hit] = t.run;
            let along = |s: f32| if s < RAM_T[0] {
                let k = s / RAM_T[0];
                from + (far - from) * k * k * (3.0 - 2.0 * k)
            } else if s < RAM_T[2] {
                let k = ((s - RAM_T[1]) / (RAM_T[2] - RAM_T[1])).max(0.0);
                far + (hit - far) * k * k
            } else {
                hit
            };
            let step = along(t.t) - along(was);
            let p = [u.pos[0] + t.way[0] * step, u.pos[2] + t.way[1] * step];
            (u.pos[0], u.pos[2]) = (p[0], p[1]);
            u.vel = [t.way[0] * step / DT, t.way[1] * step / DT];
            settle(u, terrain);
            if passed(RAM_T[2]) && self.walls[t.piece] > 0.0 {
                let piece = self.terrain.works.pieces[t.piece].clone();
                if let Some(whole) = self.strength(&piece) {
                    self.hurt_wall(t.piece, whole * RUSH);
                    let long = DEFS[BEAST as usize].long;
                    let at = [u.pos[0] + u.yaw.sin() * long, u.pos[1] + 2.0, u.pos[2] + u.yaw.cos() * long];
                    self.tell(What::Crash, at, 7.0, u.team as f32);
                }
            }
            if t.t >= RAM_T[3] {
                (t.deed, t.aim) = (Deed::Walk, 0);
            }
        }
        self.tread.insert(i as u32, t);
        true
    }

    /// The two front feet land: death under them, harm and a throw around them; its own side is only thrown.
    fn stomp_down(&mut self, u: &Unit, by: u32) {
        let def = &DEFS[BEAST as usize];
        let (s, c) = u.yaw.sin_cos();
        let feet = [-0.5, 0.5].map(|k| [u.pos[0] + s * def.long + c * def.wide * k, u.pos[1], u.pos[2] + c * def.long - s * def.wide * k]);
        let mid = [u.pos[0] + s * def.long, u.pos[1], u.pos[2] + c * def.long];
        let mut near = vec![];
        let units = &self.units;
        self.coarse.each(mid[0], mid[2], REACH + def.wide, |j| {
            let o = &units[j];
            let (foot, d) = feet.iter().map(|f| (*f, dist2(f, &o.pos).sqrt())).min_by(|a, b| a.1.total_cmp(&b.1)).unwrap();
            if o.alive && o.kind != BEAST && o.mount == 0 && d < REACH && (o.pos[1] - u.pos[1]).abs() < 5.0 {
                near.push((j, foot, d));
            }
        });
        for (j, foot, d) in near {
            let k = 1.0 - d / REACH;
            if self.units[j].team != u.team {
                self.means = deeds::GIANT;
                self.hurt(j, if d < UNDER { 1.0e9 } else { STOMP_HARM * k }, (d >= UNDER).then_some(foot), by); // no shield holds a foot off
                self.means = deeds::BLOW;
            }
            // From a foot outwards; one under it is thrown away from the giant.
            let from = if d < 0.5 { [u.pos[0], foot[1], u.pos[2]] } else { foot };
            self.fling(j, from, 3.0 + 8.0 * k);
            if j as u32 == self.player.id && self.units[j].alive {
                self.player.fall = 6.0 * k;
            }
        }
        self.tell(What::Wave, mid, REACH, FRAC_PI_2);
    }
}

#[cfg(test)]
#[path = "tread_tests.rs"]
mod tests;
