//! Maps that change the tactics: the mountain fortress, the lake castle, the narrows, the drowned marsh and the great steppe.
use super::{Map, Nature, Site, crests, even, mix, rim, step};
use crate::land::castle;

/// Where the mountain's and the lake's castle stand, along u.
const ROCK: f32 = 250.0;
const LAKE: f32 = 150.0;
/// Radius from the castle where its rock ends and where it reaches the low land.
const CLIFF: (f32, f32) = (400.0, 428.0);
/// The lake around the island: shore of the island, deep water, far shore, and the depth of both.
const WATERS: (f32, f32, f32, f32) = (404.0, 418.0, 500.0, 524.0);
const BED: f32 = -4.5;
const SHALLOW: f32 = -0.6;
/// Besiegers of the lake castle stay this far from its middle: their camps and throwing engines are on the shore.
const SHORE: f32 = 532.0;

/// Distance from a path of points, and the share of its length at the nearest place.
fn along(path: &[(f32, f32)], u: f32, v: f32) -> (f32, f32) {
    let total: f32 = path.windows(2).map(|s| (s[1].0 - s[0].0).hypot(s[1].1 - s[0].1)).sum();
    let (mut best, mut gone) = ((f32::MAX, 0.0), 0.0);
    for s in path.windows(2) {
        let (dx, dz) = (s[1].0 - s[0].0, s[1].1 - s[0].1);
        let l = dx.hypot(dz);
        let t = (((u - s[0].0) * dx + (v - s[0].1) * dz) / (l * l)).clamp(0.0, 1.0);
        let d = (u - s[0].0 - dx * t).hypot(v - s[0].1 - dz * t);
        if d < best.0 {
            best = (d, (gone + l * t) / total);
        }
        gone += l;
    }
    best
}

/// Low land under mountains at the edge of a map with half size `half`.
fn low(u: f32, v: f32, half: f32, from: f32, seed: u32) -> f32 {
    let hills = step(from, 1.02, rim(u, v, half) + 0.08 * even(u, v, 130.0, 2, seed ^ 5));
    6.0 + 5.0 * even(u, v, 130.0, 3, seed) + hills * (60.0 + 50.0 * crests(u, v, 170.0, seed ^ 7))
}

impl Map {
    /// A castle on a rock with steep sides: one broad winding ramp from the front, one narrow goat path from the north.
    pub(super) fn mountain_fortress(seed: u32, race: u32) -> Self {
        let castle = (ROCK, 0.0);
        let ramp = [(-440.0, -110.0), (-225.0, 95.0), (-118.0, 0.0)];
        let goat = [(20.0, -570.0), (170.0, -490.0), (150.0, -430.0), (ROCK, -378.0)];
        let ground = move |u: f32, v: f32| low(u, v, 768.0, 0.84, seed);
        let nature = Nature {
            towers: vec![(-330.0, 300.0, 1)],
            shape: Some(Box::new(move |u, v, h, top| {
                let mut y = mix(h, ground(u, v), step(CLIFF.0, CLIFF.1, (u - ROCK).hypot(v)));
                for (path, half) in [(&ramp[..], 17.0), (&goat[..], 7.0)] {
                    let (d, t) = along(path, u, v);
                    y = mix(mix(ground(path[0].0, path[0].1), top, t), y, step(half, half + 5.0, d));
                }
                y
            })),
            ..Default::default()
        };
        Self::build(1536.0, [(-600.0, 0.0), castle], vec![(-480.0, 320.0), (-500.0, -340.0), (-190.0, -520.0), castle], vec![Site { at: castle, yaw: 3, plan: castle::BORDER, owner: 1, race }], nature, seed,
            move |u, v| mix(40.0, ground(u, v), step(CLIFF.0, CLIFF.1, (u - ROCK).hypot(v))))
    }

    /// A castle on an island in a lake: two long causeways, and two shallow places where men wade.
    pub(super) fn lake_castle(seed: u32, race: u32) -> Self {
        let castle = (LAKE, 0.0);
        let ground = move |u: f32, v: f32| low(u, v, 1024.0, 0.86, seed).max(2.6);
        let nature = Nature {
            stand: SHORE,
            towers: vec![(-640.0, 190.0, 1), (-640.0, -190.0, 1)],
            shape: Some(Box::new(move |u, v, h, top| {
                let (x, z) = (u - LAKE, v);
                let r = x.hypot(z);
                if r < WATERS.0 - 20.0 {
                    return h;
                }
                let shore = ground(u, v);
                let mut y = mix(mix(h, BED, step(WATERS.0, WATERS.1, r)), shore, step(WATERS.2, WATERS.3, r));
                // Fords: broad and slow, with gentle banks.
                for (a, b) in [(-0.6, 0.8), (-0.6, -0.8)] {
                    if x * a + z * b > 0.0 {
                        let ford = mix(mix(h, SHALLOW, step(WATERS.0 - 14.0, WATERS.1 + 8.0, r)), shore, step(WATERS.2 - 6.0, WATERS.3, r));
                        y = mix(ford.max(y), y, step(38.0, 52.0, (x * b - z * a).abs()));
                    }
                }
                for (a, b) in [(-1.0, 0.0), (0.0, -1.0)] {
                    let l = x * a + z * b;
                    if l > WATERS.0 - 30.0 && l < WATERS.3 + 24.0 {
                        let road = mix(mix(top, 2.6, step(WATERS.0 - 10.0, WATERS.1 + 45.0, l)), shore, step(WATERS.3 - 10.0, WATERS.3 + 20.0, l));
                        y = mix(road, y, step(12.0, 17.0, (x * b - z * a).abs()));
                    }
                }
                y
            })),
            ..Default::default()
        };
        Self::build(2048.0, [(-800.0, 0.0), castle], vec![(-720.0, 440.0), (-720.0, -440.0), (-700.0, 0.0), castle], vec![Site { at: castle, yaw: 3, plan: castle::BORDER, owner: 1, race }], nature, seed,
            move |u, v| mix(5.0, ground(u, v), step(420.0, 530.0, (u - LAKE).hypot(v))))
    }

    /// A gorge between walls of rock with three ways side by side: the bottom, a ledge above it and a tunnel.
    pub(super) fn narrows(seed: u32) -> Self {
        let nature = Nature { tunnels: vec![((0.0, 70.0), (1.0, 0.0), 188.0)], ..Default::default() };
        Self::build(640.0, [(-245.0, 0.0), (245.0, 0.0)], vec![(0.0, 0.0), (-135.0, 0.0), (135.0, 0.0)], vec![], nature, seed, |u, v| {
            let rough = even(u, v, 34.0, 3, seed);
            let rock = 46.0 + 30.0 * crests(u, v, 80.0, seed ^ 7) + 6.0 * rough;
            // The open ground at both ends, the bottom between them.
            let ends = step(182.0, 192.0, u.abs()) * (1.0 - step(125.0, 150.0, v.abs() + 8.0 * rough));
            let gorge = 1.0 - step(22.0, 30.0, v.abs());
            let mut y = mix(rock, 5.0 + 1.2 * rough, ends.max(gorge));
            // The ledge ends in a cliff straight over the bottom: no rock between them, whoever stands there looks and shoots down.
            if u.abs() < 200.0 && v < -22.0 && v > -62.0 {
                let ledge = 5.0 + 17.0 * ((192.0 - u.abs()) / 70.0).clamp(0.0, 1.0);
                y = mix(5.0 + 1.2 * rough, ledge, step(22.0, 29.0 + 1.5 * rough, -v));
            }
            mix(y, 70.0, step(0.92, 1.0, rim(u, v, 320.0)))
        })
    }

    /// Shallow water nearly everywhere, with dry islands and a net of narrow paths.
    pub(super) fn drowned_marsh(seed: u32) -> Self {
        let bases = [(-480.0, 0.0), (480.0, 0.0)];
        // Long bridges straight towards the middle: dry feet where the others wade.
        let nature = Nature { towers: vec![(-200.0, 150.0, 1), (200.0, -150.0, 3)], spans: vec![(-180.0, 0.0, 52.0), (180.0, 0.0, 52.0)], lanes: 3, ..Default::default() };
        Self::build(1280.0, bases, vec![(0.0, 0.0), (-60.0, -330.0), (60.0, 330.0)], vec![], nature, seed, |u, v| {
            let water = -0.65 + 0.3 * even(u, v, 45.0, 2, seed ^ 3);
            let isle = step(0.10, 0.19, even(u, v, 85.0, 3, seed));
            let path = [-330.0, -110.0, 110.0, 330.0].iter().map(|c| (v - c - 34.0 * (u / 80.0).sin()).abs())
                .chain([-250.0, 0.0, 250.0].iter().map(|c| (u - c - 28.0 * (v / 65.0).sin()).abs())).fold(f32::MAX, f32::min);
            let y = mix(water, 2.6 + 1.5 * even(u, v, 40.0, 3, seed ^ 9), isle);
            let y = y.max(mix(1.0, water, step(5.0, 10.0, path)));
            y + step(0.82, 1.02, rim(u, v, 640.0)) * (34.0 + 30.0 * crests(u, v, 130.0, seed ^ 7))
        })
    }

    /// Open grass in low waves, with a few mounds and lone rocks.
    pub(super) fn great_steppe(seed: u32) -> Self {
        let bases = [(-900.0, 0.0), (900.0, 0.0)];
        let flags = vec![(0.0, 0.0), (-320.0, -640.0), (320.0, 640.0), (-320.0, 640.0), (320.0, -640.0), bases[0], bases[1]];
        Self::build(3072.0, bases, flags, vec![], Nature::default(), seed, |u, v| {
            let mut y = 9.0 + 9.0 * even(u, v, 260.0, 3, seed) + 2.0 * even(u, v, 70.0, 2, seed ^ 3);
            let both = |p: (f32, f32)| (u - p.0).hypot(v - p.1).min((u + p.0).hypot(v + p.1));
            for p in [(260.0, 210.0), (640.0, -430.0), (80.0, 900.0)] {
                y += 14.0 * (1.0 - step(0.0, 70.0, both(p)));
            }
            for p in [(150.0, -330.0), (540.0, 320.0), (900.0, 800.0)] {
                y += (13.0 + 5.0 * even(u, v, 9.0, 2, seed ^ 5)) * (1.0 - step(12.0, 20.0, both(p)));
            }
            y + step(0.90, 1.04, rim(u, v, 1536.0)) * (30.0 + 40.0 * crests(u, v, 240.0, seed ^ 7))
        })
    }
}
