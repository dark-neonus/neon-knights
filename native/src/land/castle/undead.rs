//! The Necropolis: a crooked star of black walls around graves and villages of the dead, and in the middle a crag of 45 m with the vampire's castle, reached by two broad causeways, in front and behind, or over long bridges from the walls.
use super::human::rows;
use super::mason::*;
use crate::land::world::fbm;

pub const HALF: f32 = 330.0;
pub const FLAG: P = (0.0, 22.0);
const ROCK: f32 = 45.0;
/// Walks of the outer wall and of the wall on the crag. The tops of their towers lie at about 65 and 95 m, the roofs of the castle at 120, the great needle at 275.
const W0: f32 = 20.0;
const W1: f32 = 60.0;
/// Plateau: middle and half sizes.
const TOP: (P, P) = ((0.0, -28.0), (98.0, 82.0));
/// Corners of the outer wall, clockwise from the front gate; the far ones are spurs.
const STAR: [P; 22] = [
    (-52.0, 282.0), (52.0, 282.0), (120.0, 322.0), (186.0, 242.0), (296.0, 226.0), (262.0, 118.0), (322.0, 58.0), (322.0, -58.0), (256.0, -120.0), (292.0, -232.0), (178.0, -246.0),
    (56.0, -290.0), (-56.0, -290.0), (-178.0, -246.0), (-292.0, -232.0), (-256.0, -120.0), (-322.0, -58.0), (-322.0, 58.0), (-262.0, 118.0), (-296.0, 226.0), (-186.0, 242.0), (-120.0, 322.0),
];
/// Two causeways up the crag, each in two halves with a landing between them: direction, where the upper half begins, length of a half, of the landing.
const RAMPS: [(f32, f32, f32, f32); 2] = [(1.0, 54.0, 60.0, 8.0), (-1.0, 112.0, 44.0, 4.0)];
/// Half width of their roadway.
const ROAD: f32 = 10.1;
const EDGE: [P; 8] = [(-46.0, 46.0), (46.0, 46.0), (92.0, 8.0), (92.0, -64.0), (46.0, -104.0), (-46.0, -104.0), (-92.0, -64.0), (-92.0, 8.0)];

/// Distance from the edge of the nearest causeway (0 on it) and its height.
fn way(x: f32, z: f32) -> P {
    RAMPS.iter().map(|(s, a, l, flat)| {
        let d = z * s - a;
        let h = ROCK * (1.0 - 0.5 * (d / l).clamp(0.0, 1.0) - 0.5 * ((d - l - flat) / l).clamp(0.0, 1.0));
        ((x.abs() - ROAD).max(-d).max(d - 2.0 * l - flat).max(0.0), h)
    }).min_by(|a, b| a.0.total_cmp(&b.0)).unwrap()
}

pub fn land(x: f32, z: f32, seed: u32) -> P {
    let step = super::step;
    let out = (((x - TOP.0.0) / TOP.1.0).powi(4) + ((z - TOP.0.1) / TOP.1.1).powi(4)).powf(0.25);
    let d = (out - 1.0) * 88.0 - 5.0 * fbm(x / 24.0, z / 24.0, 3, seed).max(0.0);
    let mut y = ROCK * (1.0 - step(0.0, 30.0, d));
    // It carries the causeways on steep banks.
    let (w, h) = way(x, z);
    if w == 0.0 { y = h } else if out > 0.98 { y = y.max((h - 5.0 - w * 1.35).max(0.0)).min(if x.abs() < ROAD + 6.0 { h - 5.0 } else { f32::MAX }.max(0.0)); }
    let r = x.hypot(z);
    y -= 4.0 * step(380.0, 424.0, r);
    (y, 1.0 - step(384.0, 428.0, r))
}

pub fn build(m: &mut Mason) {
    use On::*;
    let len = |k: usize| far(STAR[k], STAR[(k + 1) % STAR.len()]);
    let black = Wall { ids: ["B01", "B02"], y: 0.0, rise: W0, corner: "B07", made: 15.0, tall: W0 / 15.0 };
    let mut on = vec![(0, Gate(52.0)), (6, Gate(58.0)), (11, Gate(56.0)), (16, Gate(58.0)), (3, Breach(len(3) / 2.0)), (13, Postern(len(13) / 2.0 - 10.0))];
    on.extend([1, 2, 4, 7, 8, 9, 10, 12, 14, 17, 18, 19, 20].map(|k| (k, Stairs(len(k) / 2.0 + if k == 9 || k == 19 { 26.0 } else if k == 4 { 43.0 } else { 16.0 }))));
    on.extend([2, 9, 14, 19, 20].map(|k| (k, Magic(len(k) / 2.0 - 30.0))));
    m.circuit(&STAR, &black, &on);
    m.circuit(&EDGE, &Wall { ids: ["B03", "B03"], y: ROCK, rise: W1 - ROCK, corner: "B07", made: 15.0, tall: 1.0 }, &[(0, Gate(46.0)), (4, Gate(46.0)), (2, Stairs(66.0)), (6, Stairs(52.0)), (1, Bridge(30.0)), (2, Bridge(36.0)), (3, Bridge(30.0)), (5, Bridge(30.0)), (6, Bridge(36.0)), (7, Bridge(30.0))]);

    // Streets of the crag and the lower town come first, everything else keeps off them.
    m.free(FLAG, FLAG, 13.0);
    m.street(&[(0.0, 40.0), (0.0, -4.0)], 7.0);
    m.street(&[FLAG, (0.0, 22.01)], 20.0);
    m.free((-30.0, -9.0), (30.0, -9.0), 9.0);
    // Streets of the lower town.
    let star = |k: f32| -> Vec<P> { let mut v: Vec<P> = STAR.iter().map(|p| { let l = p.0.hypot(p.1); (p.0 * k * (300.0 / l).min(1.0), p.1 * k * (300.0 / l).min(1.0)) }).collect(); v.push(v[0]); v };
    m.street(&[(0.0, 272.0), (0.0, 183.0)], 7.0);
    m.furnish((0.0, 268.0), (0.0, 184.0), 7.0, 9.0, "");
    m.street(&[(0.0, 22.0), (52.0, 14.0), (52.0, -78.0), (0.0, -95.0)], 3.6);
    for (s, a, l, flat) in RAMPS {
        for (d, y) in [(0.0, ROCK / 2.0), (l + flat, 0.0)] {
            m.put("B19", (0.0, s * (a + d)), y, 90.0 - 90.0 * s, [1.25, ROCK / 2.0 / 14.0, l / 58.0]);
        }
        m.put("D15", (0.0, s * (a + l + flat / 2.0)), ROCK / 2.0 + 0.02, 90.0, [flat / 8.0, 1.0, ROAD / 7.0]);
        m.free((0.0, s * (a - 6.0)), (0.0, s * (a + 2.0 * l + flat + 4.0)), ROAD + 2.0);
    }
    let inner: Vec<P> = [(0.0, 192.0), (110.0, 180.0), (196.0, 90.0), (206.0, 0.0), (196.0, -120.0), (110.0, -196.0), (0.0, -210.0), (-110.0, -196.0), (-196.0, -120.0), (-206.0, 0.0), (-196.0, 90.0), (-110.0, 180.0), (0.0, 192.0)].to_vec();
    m.street(&inner, 5.0);
    let outer = star(0.86);
    m.street(&outer, 3.6);
    for s in [-1.0, 1.0] { m.street(&[(s * 312.0, 0.0), (s * 206.0, 0.0)], 7.0); m.furnish((s * 306.0, 0.0), (s * 212.0, 0.0), 7.0, 9.0, ""); }
    m.street(&[(0.0, -280.0), (0.0, -210.0)], 7.0);
    // Flying bridges: six from the walls of the crag down to the outer wall, others from there to crossings before and behind the castle.
    let on_side = |v: &[P], k: usize, s: f32, out: f32| { let (a, b) = (v[k], v[(k + 1) % v.len()]); go(toward(a, b, s), deg_of(a, b) - 90.0, out, 0.0) };
    let high = W1 + 6.0;
    for (e, s, k, o) in [(2, 36.0, 7, 86.0), (6, 36.0, 15, 0.0), (3, 30.0, 10, 104.0), (5, 30.7, 12, len(12) - 104.0), (1, 30.0, 4, 40.0), (7, 29.7, 18, len(18) - 95.0)] {
        // The two level ones run straight to the sides.
        let far_end = |out: f32| match e { 2 => (322.0 + out, -28.0), 6 => (-322.0 - out, -28.0), _ => on_side(&STAR, k, o, out) };
        m.plank(on_side(&EDGE, e, s, 0.0), on_side(&EDGE, e, s, 4.0), (W1, W1), 2.2);
        m.bridge(on_side(&EDGE, e, s, 4.0), far_end(-4.0), W1, W0);
        m.plank(far_end(-4.0), far_end(0.0), (W0, W0), 2.2);
    }
    let hubs = [(-44.0, 3.0), (44.0, 3.0), (34.0, -66.0)];
    for h in hubs { m.landing(h, high); }
    for (a, b, y, end) in [((-88.0, -2.0), (-48.0, 3.0), W1, 0), ((88.0, -2.0), (48.0, 3.0), W1, 1), ((-40.0, 3.0), (40.0, 3.0), high, 1), ((34.0, -100.0), (34.0, -70.0), W1, 2), ((34.6, -62.0), (43.4, -1.0), high, 1)] {
        m.bridge(a, b, y, high);
        m.plank(b, hubs[end], (high, high), 2.2);
        let back = if y == high { hubs[if end == 1 && a.0 < 0.0 { 0 } else { 2 }] } else if a.1 < -90.0 { (34.0, -104.0) } else { (a.0.signum() * 92.0, a.1) };
        m.plank(a, back, (y, y), 2.2);
    }

    // On the crag: the castle, behind it the great needle, the cathedral on the left, the family crypts on the right.
    m.put("B18", (0.0, -10.0), ROCK, 0.0, [1.0; 3]);
    m.solid((-1.0, -25.5), 0.0, (33.0, 11.5), false, ROCK + 24.0);
    m.put("B23", (0.0, -66.0), ROCK, 0.0, [1.0; 3]);
    m.solid((0.0, -66.0), 0.0, (20.0, 17.0), false, ROCK + 60.0);
    m.put("B24", (-62.0, -38.0), ROCK, 0.0, [1.0; 3]);
    m.solid((-62.0, -38.0), 0.0, (13.0, 27.0), false, ROCK + 30.0);
    for x in [-6.0, -2.0, 2.0, 6.0] { m.place(6, (-62.0 + x, -8.0), ROCK, 180.0); }
    for (x, z, d) in [(62.0, -14.0, 270.0), (62.0, -34.0, 270.0), (62.0, -54.0, 270.0), (64.0, 6.0, 270.0), (44.0, -84.0, 0.0), (-44.0, -86.0, 0.0)] { m.house("B12", (x, z), d, (3.2, 3.2), [1.3; 3], &[7]); }
    for s in [-1.0, 1.0] {
        m.ornament("D01", (s * 28.0, 22.0), 0.0, 3.0, 0.0);
        for z in [36.0, 8.0] { m.ornament("D02", (s * 10.0, z), 0.0, 1.0, 1.0); m.ornament("D04", (s * 22.0, z), 0.0, 0.5, 0.35); m.bench((s * 16.0, z + 2.0), 180.0); }
    }

    // Ghoul market, taverns, mills of bone, withered fields.
    for s in [-1.0, 1.0] {
        m.house("B27", (s * 22.0, 226.0), -90.0 * s, (7.0, 5.0), [1.0; 3], &[2, 2, 2]);
        for z in [208.0, 214.0, 238.0, 244.0, 250.0] { m.house("D13", (s * 11.0, z), -90.0 * s, (2.4, 1.2), [1.0; 3], &[2, 2]); }
        m.house("B25", (s * 44.0, 222.0), -90.0 * s, (8.0, 6.0), [1.0; 3], &[4, 4, 4, 4]);
        for z in [40.0, 64.0, -30.0] { m.house("B26", (s * 232.0, z), -90.0 * s, (7.0, 5.0), [1.0; 3], &[1, 1]); }
        for (x, z) in [(230.0, -90.0), (236.0, 100.0), (60.0, -240.0), (150.0, 206.0)] { m.well((s * x, z)); }
        for i in 0..5 { for j in 0..2 { m.field((s * (222.0 + 17.0 * j as f32), -56.0 - 21.0 * i as f32), 90.0); m.field((s * (34.0 + 21.0 * i as f32), -226.0 - 15.0 * j as f32), 0.0); } }
        m.house("B12", (s * 150.0, 150.0), 180.0, (3.2, 3.2), [1.3; 3], &[6, 6]);
        m.open("D11", (s * 160.0, -10.0), 90.0, (13.0, 9.0), 0.0, &[(8, -8.0, 0.0, 0.0), (8, 0.0, 5.0, 180.0), (8, 8.0, 0.0, 0.0)]);
    }
    for q in inner.windows(2) { rows(m, q[0], q[1], 5.0, &["B28", "B28", "B11", "B28", "B12"], 0.35, 1.0); }
    for q in outer.windows(2) { rows(m, q[0], q[1], 3.6, &["B28", "B11", "B28"], 0.5, 1.0); }

    // Crooked houses fill the town and lean on its wall.
    for i in 0..STAR.len() { m.lean(STAR[i], STAR[(i + 1) % STAR.len()], 4.6); }
    let off = |v: &[P], p: P| (0..v.len()).map(|i| Strip { a: v[i], b: v[(i + 1) % v.len()], y: (0.0, 0.0), w: 0.0, thick: 0.0 }.near(p.0, p.1).0).fold(f32::MAX, f32::min);
    m.crowd(320.0, |p| off(&EDGE, p) > 12.0 && (within(&EDGE, p) || within(&STAR, p) && off(&STAR, p) > 11.0 && fbm(p.0 / 60.0, p.1 / 60.0, 2, 31) < 0.12));

    // Graves in crooked rows wherever there is room, thinner outside the wall.
    for j in -46..=46 {
        for i in -50..=50 {
            let p = (i as f32 * 7.4 + (j % 2) as f32 * 1.9 + 1.6 * (m.rand() - 0.5), j as f32 * 7.6 + 1.6 * (m.rand() - 0.5));
            let (t, turn, pick) = (m.rand(), 180.0 * (m.rand() < 0.15) as u32 as f32 + 16.0 * (m.rand() - 0.5), m.rand());
            let (inside, r) = (within(&STAR, p), p.0.hypot(p.1));
            // Whole graveyards with bare ground between them.
            let yard = fbm(p.0 / 46.0, p.1 / 46.0, 2, 77);
            if r > 366.0 || r < 120.0 || yard < if inside { 0.02 } else { 0.18 } || t < 0.18 || !m.fits(p, 0.0, (1.2, 1.2)) || way(p.0, p.1).0 < 4.0 {
                continue;
            }
            let s = 0.85 + 0.35 * m.rand();
            let y = m.ground(p);
            if pick < 0.07 {
                let s = s * 1.25;
                m.put("B17", p, y - 0.1, 360.0 * t, [s; 3]);
                m.trunk(p, 0.45 * s);
            } else if pick > 0.95 {
                m.ornament("D03", p, turn, 2.5, 0.0);
            } else {
                m.put(if pick < 0.42 { "B13" } else if pick < 0.76 { "B14" } else { "B29" }, p, y - 0.05, turn, [s; 3]);
                m.trunk(p, 0.5);
            }
        }
    }

    // Thorns, stakes and bones in the ash, also outside the walls.
    for _ in 0..1100 {
        let (a, r, pick) = (std::f32::consts::TAU * m.rand(), 110.0 + 360.0 * m.rand(), m.rand());
        let p = (r * a.sin(), r * a.cos());
        if fbm(p.0 / 34.0, p.1 / 34.0, 2, 43) < -0.05 || way(p.0, p.1).0 < 4.0 || !m.fits(p, 0.0, (1.6, 1.6)) { continue; }
        let y = m.ground(p);
        let (s, turn) = (0.8 + 0.6 * m.rand(), 360.0 * m.rand());
        if pick < 0.3 && r > 330.0 { m.put("B17", p, y - 0.1, turn, [1.3 * s; 3]); m.trunk(p, 0.6 * s); }
        else if pick < 0.42 { m.put("D22", p, y - 0.15, turn, [s; 3]); m.trunk(p, 0.8 * s); }
        else { m.put("D21", p, y - 0.05, turn, [s; 3]); m.trunk(p, 0.5); }
    }
}
