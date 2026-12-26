//! The royal city of the Humans on its hill: three rings of white walls, each higher than the last. The cathedral stands in the second, the keep in the third.
use super::mason::*;

pub const HALF: f32 = 332.0;
pub const FLAG: P = (0.0, 38.0);
/// Rings: half width and half length of the straight sides.
const OUTER: P = (328.0, 196.0);
const MIDDLE: P = (172.0, 100.0);
const UPPER: P = (84.0, 50.0);
/// Ground of the second and third ring.
const T1: f32 = 14.0;
const T2: f32 = 30.0;
/// Walks of the three walls over the plain. The tops of their towers lie at about 60, 68 and 77 m, the roofs of the keep at 130, its spire at 254.
const W0: f32 = 20.0;
const W1: f32 = 32.0;
const W2: f32 = 46.0;

pub fn land(x: f32, z: f32, _seed: u32) -> P {
    let d = |r: P| octagon_out(r.0, r.1, x, z);
    let out = d(OUTER);
    let mut y = -6.0 * step(14.0, 56.0, out);
    // Causeways: across, along from the middle, foot and head.
    let way = |across: f32, along: f32, from: f32, to: f32, low: f32, high: f32| (across.abs() <= 8.1 && along >= from - 1.0 && along <= to + 0.1).then(|| high + (low - high) * ((along - from - 8.0) / (to - from - 8.0)).clamp(0.0, 1.0));
    if d(MIDDLE) <= 1.0 {
        y = T1;
    }
    for (a, l) in [(x, z), (z, x), (z, -x)] {
        if let Some(h) = way(a, l, MIDDLE.0, MIDDLE.0 + 66.0, 0.0, T1) { y = h; }
    }
    if d(UPPER) <= 1.0 {
        y = T2;
    }
    for (a, l) in [(x, z), (x, -z)] {
        if let Some(h) = way(a, l, UPPER.0, UPPER.0 + 72.0, T1, T2) { y = h; }
    }
    (y, 1.0 - step(58.0, 100.0, out))
}

pub fn build(m: &mut Mason) {
    use On::*;
    let (outer, middle, upper) = (octagon(OUTER.0, OUTER.1), octagon(MIDDLE.0, MIDDLE.1), octagon(UPPER.0, UPPER.1));
    let wall = |y: f32, rise: f32, soft: bool| Wall { ids: if soft { ["B01", "B02"] } else { ["B03", "B03"] }, y, rise, corner: "B07", made: 15.0, tall: rise / 15.0 };
    let (l, c) = (OUTER.1, 2.0 * OUTER.1);
    // Front, right, back, left are sides 0, 2, 4, 6; the odd ones are the cut corners.
    let mut on = vec![(0, Gate(l)), (2, Gate(l)), (4, Gate(l)), (6, Gate(l)), (0, Breach(l - 118.0)), (4, Postern(l + 122.0))];
    for k in [0, 2, 4, 6] {
        on.extend([(k, Stairs(if k == 0 { 54.0 } else { 74.0 })), (k, Stairs(c - 40.0)), (k, Magic(if k == 0 { l + 70.0 } else { l - 70.0 })), (k, Tower(l - 88.0)), (k, Tower(l + 92.0))]);
    }
    on.extend([1, 3, 5, 7].map(|k| (k, Stairs(110.0))));
    on.extend([1, 3, 5, 7].map(|k| (k, Tower(62.0))));
    m.circuit(&outer, &wall(0.0, W0, true), &on);
    let l = MIDDLE.1;
    m.circuit(&middle, &wall(T1, W1 - T1, false), &[(0, Bridge(l - 60.0)), (2, Bridge(l + 60.0)), (4, Bridge(l + 60.0)), (6, Bridge(l + 60.0)), (0, Gate(l)), (2, Gate(l)), (6, Gate(l)), (0, Stairs(56.0)), (4, Stairs(120.0)), (2, Stairs(56.0)), (6, Stairs(56.0)), (4, Tower(60.0)), (4, Tower(140.0))]);
    m.circuit(&upper, &wall(T2, W2 - T2, false), &[(0, Gate(UPPER.1)), (4, Postern(UPPER.1)), (2, Stairs(46.0)), (6, Stairs(46.0)), (0, Bridge(UPPER.1 - 34.0)), (0, Bridge(UPPER.1 + 34.0)), (2, Bridge(UPPER.1 + 34.0)), (6, Bridge(UPPER.1 + 34.0))]);
    // Paved causeways between the rings.
    for (deg, r, y, k) in [(0.0, MIDDLE.0, 0.0, 1.0), (90.0, MIDDLE.0, 0.0, 1.0), (270.0, MIDDLE.0, 0.0, 1.0), (0.0, UPPER.0, T1, 16.0 / 14.0), (180.0, UPPER.0, T1, 16.0 / 14.0)] {
        m.put("B19", at(deg, r + 8.0), y, deg, [1.0, k, if k > 1.0 { 64.0 / 58.0 } else { 1.0 }]);
        m.free(at(deg, r), at(deg, r + 80.0), 9.0);
    }

    // Streets come first, everything else keeps off them.
    let ring = |r: f32, c: f32| { let mut v = octagon(r, c); v.push(v[0]); v };
    let (r3, r4) = (ring(294.0, 176.0), ring(238.0, 140.0));
    let (mut avenues, mut lanes) = (vec![], vec![]);
    m.street(&[(0.0, 76.0), (0.0, 0.0)], 7.0);
    m.street(&[(0.0, 38.0), (0.0, 38.01)], 18.0);
    m.street(&[(122.0, -14.0), (122.0, -14.01)], 16.0);
    m.street(&[(0.0, 164.0), (0.0, 152.0)], 7.0);
    m.street(&ring(124.0, 72.0), 5.0);
    for s in [-1.0, 1.0] { m.street(&[(s * 164.0, 0.0), (s * 124.0, 0.0)], 7.0); }
    m.street(&r3, 3.6);
    m.street(&r4, 3.6);
    for d in [0.0, 90.0, 180.0, 270.0] {
        let (a, b) = (at(d, 318.0), at(d, if d == 180.0 { 184.0 } else { 236.0 }));
        m.street(&[a, b], 7.0);
        avenues.push((a, b));
    }
    for d in [24.0, 45.0, 66.0, 114.0, 135.0, 156.0, 204.0, 225.0, 246.0, 294.0, 315.0, 336.0f32] {
        let k = octagon_scale(d);
        m.street(&[at(d, 238.0 * k), at(d, 294.0 * k)], 3.6);
        lanes.push((at(d, 238.0 * k), at(d, 294.0 * k)));
    }
    for (a, b) in &avenues { m.furnish(*a, *b, 7.0, 9.0, "D06"); }
    for (a, b) in &lanes { m.arch(*a, *b); }

    // Bridges: from the outer wall to the middle one, from there to the upper one, and on past the flanks of the keep.
    let side = |deg: f32, out: f32, off: f32| { let (s, c) = deg.to_radians().sin_cos(); (off * c + out * s, out * c - off * s) };
    let high = W2 + 6.0;
    for (deg, off, a, b, ya, yb) in [(0.0, -60.0, OUTER, MIDDLE, W0, W1), (90.0, 60.0, OUTER, MIDDLE, W0, W1), (180.0, 60.0, OUTER, MIDDLE, W0, W1), (270.0, 60.0, OUTER, MIDDLE, W0, W1),
        (0.0, -34.0, MIDDLE, UPPER, W1, W2), (0.0, 34.0, MIDDLE, UPPER, W1, W2), (90.0, 34.0, MIDDLE, UPPER, W1, W2), (270.0, 34.0, MIDDLE, UPPER, W1, W2)] {
        m.plank(side(deg, a.0, off), side(deg, a.0 - 4.0, off), (ya, ya), 2.2);
        m.bridge(side(deg, a.0 - 4.0, off), side(deg, b.0 + 4.0, off), ya, yb);
        m.plank(side(deg, b.0 + 4.0, off), side(deg, b.0, off), (yb, yb), 2.2);
    }
    for s in [-1.0, 1.0] {
        let hub = (s * 36.0, -26.0);
        m.landing(hub, high);
        for (wall, from, to) in [((s * 36.0, UPPER.0), (s * 36.0, UPPER.0 - 4.0), (s * 36.0, -22.0)), ((s * 36.0, -UPPER.0), (s * 36.0, 4.0 - UPPER.0), (s * 36.0, -30.0)), ((s * UPPER.0, -26.0), (s * (UPPER.0 - 4.0), -26.0), (s * 40.0, -26.0))] {
            m.plank(wall, from, (W2, W2), 2.2);
            m.bridge(from, to, W2, high);
            m.plank(to, hub, (high, high), 2.2);
        }
    }

    // Third ring: the keep, the court and its gardens.
    m.free((0.0, 38.0), (0.0, 38.0), 15.0);
    m.put("B23", (0.0, -26.0), T2, 0.0, [1.25, 1.9, 1.25]);
    m.solid((0.0, -26.0), 0.0, (27.5, 24.0), false, T2 + 80.0);
    for s in [-1.0, 1.0] {
        m.ornament("D01", (s * 24.0, 38.0), 0.0, 3.0, 0.0);
        m.ornament("D07", (s * 9.6, 22.0), 0.0, 1.0, 1.0);
        for z in [54.0, 22.0, 6.0, -12.0, -30.0] {
            m.ornament("D03", (s * 36.0, z), 0.0, 2.4, 0.0);
            m.bench((s * 31.0, z), -90.0 * s);
            m.ornament("D06", (s * 42.0, z + 7.0), 0.0, 0.8, 0.5);
        }
        for z in [62.0, 46.0, 30.0] { m.ornament("D04", (s * 8.6, z), 0.0, 0.5, 0.35); }
        m.house("B12", (s * 52.0, 18.0), -90.0 * s, (4.0, 3.2), [1.2; 3], &[7]);
        m.house("B13", (s * 55.0, -14.0), -90.0 * s, (4.0, 3.2), [1.2; 3], &[7]);
        m.place(6, (s * 4.0, 2.0), T2, 180.0);
    }

    // Second ring: cathedral with its square on the right, nobles, the training yard on the left.
    m.free((122.0, -58.0), (122.0, -34.0), 21.0);
    m.put("B18", (122.0, -52.0), T1, 0.0, [1.0, 1.6, 1.0]);
    m.solid((122.0, -52.0), 0.0, (13.0, 15.0), false, T1 + 30.0);
    for x in [-6.0, -2.0, 2.0, 6.0] { m.place(6, (122.0 + x, -31.0), T1, 180.0); }
    m.ornament("D01", (122.0, -8.0), 0.0, 3.0, 0.0);
    m.open("D11", (-122.0, -52.0), 90.0, (13.0, 9.0), 0.0, &[(8, -8.0, 0.0, 0.0), (8, 0.0, 5.0, 180.0), (8, 8.0, 0.0, 0.0)]);
    for (p, d) in [((-128.0, 28.0), 90.0), ((60.0, 142.0), 180.0)] { m.house("B25", p, d, (8.0, 6.0), [1.0; 3], &[4, 4, 4, 4]); }
    for p in [(30.0, 140.0), (-108.0, 10.0), (96.0, 96.0), (-40.0, -138.0), (108.0, 12.0)] { m.well(p); }
    let r2 = ring(124.0, 72.0);
    for q in r2.windows(2) {
        rows(m, q[0], q[1], 5.0, &["B13", "B12", "B24", "B13"], 0.06, 1.4);
    }
    for (x, z) in [(-60.0, -108.0), (60.0, -140.0), (-150.0, -92.0), (92.0, 40.0), (-92.0, 60.0)] { m.ornament("D03", (x, z), 0.0, 2.4, 0.0); }

    // The town in the first ring: two streets around, four avenues, lanes between them. Fields and workshops have their own quarters.
    // Market behind the front gate, taverns around it.
    for s in [-1.0, 1.0] {
        m.house("B27", (s * 34.0, 266.0), 90.0 * s, (7.0, 5.0), [1.0; 3], &[2, 2, 2]);
        for i in 0..3 { for j in 0..2 {
            let p = (s * (19.0 + 15.0 * i as f32), 252.0 + 28.0 * j as f32);
            let d = 180.0 * j as f32;
            if m.house("D05", p, d, (2.4, 1.2), [1.0; 3], &[2]) { m.place(2, go(p, d, 3.0, 1.2), 0.0, d + 180.0); }
        } }
        m.house("B25", (s * 64.0, 252.0), -90.0 * s, (8.0, 6.0), [1.0; 3], &[4, 4, 4, 4]);
        m.house("B24", (s * 70.0, 276.0), -90.0 * s, (5.0, 8.0), [1.0; 3], &[6, 6]);
        m.well((s * 12.5, 266.0));
        m.street(&[(s * 34.0, 266.0), (s * 34.0, 266.01)], 20.0);
    }
    // Fields on the right and behind, with barns.
    for (x0, x1, z0, z1, turn) in [(246.0, 288.0, -150.0, 150.0, 90.0), (-140.0, 140.0, -288.0, -246.0, 0.0)] {
        let (w, h) = if turn == 0.0 { (21.0, 15.0) } else { (15.0, 21.0) };
        let mut z = z0 + h / 2.0;
        while z < z1 {
            let mut x = x0 + w / 2.0;
            while x < x1 {
                m.field((x, z), turn);
                x += w;
            }
            z += h;
        }
    }
    // Smiths and carpenters on the left.
    for z in [-120.0, -84.0, -48.0, 48.0, 84.0, 120.0] {
        m.house("B26", (-266.0, z), if z < 0.0 { 90.0 } else { 270.0 }, (7.0, 5.0), [1.0; 3], &[1, 1]);
    }
    for (x, z) in [(200.0, 200.0), (-200.0, 200.0), (200.0, -200.0), (-200.0, -200.0), (-262.0, 20.0), (262.0, 22.0)] { m.well((x, z)); }
    for q in r4.windows(2) { rows(m, q[0], q[1], 3.6, &["B11", "B12", "B11", "B13", "B12"], 0.05, 1.35); }
    for q in r3.windows(2) { rows(m, q[0], q[1], 3.6, &["B11", "B12", "B11", "B26"], 0.14, 1.3); }
    for (a, b, t) in [(r4[0], r4[1], "D06"), (r4[1], r4[2], "D06"), (r4[7], r4[0], "D06")] { m.furnish(a, b, 3.6, 13.0, t); }
    // Whatever is still empty fills up, from the foot of the walls inwards.
    for (v, lane) in [(&outer, 4.6), (&middle, 0.0)] { for i in 0..v.len() { m.lean(v[i], v[(i + 1) % v.len()], lane); } }
    m.crowd(320.0, |p| octagon_out(OUTER.0, OUTER.1, p.0, p.1) < -9.0 && !(-8.0..14.0).contains(&octagon_out(MIDDLE.0, MIDDLE.1, p.0, p.1)) && octagon_out(UPPER.0, UPPER.1, p.0, p.1) > 14.0);
}

/// How much further the edge of the ring lies in a direction than in front.
fn octagon_scale(deg: f32) -> f32 {
    let (s, c) = (deg.to_radians().sin().abs(), deg.to_radians().cos().abs());
    1.0 / s.max(c).max((s + c) / (1.0 + 0.592))
}

/// Houses on both sides of a street, with gaps now and then.
pub fn rows(m: &mut Mason, a: P, b: P, w: f32, set: &[&'static str], gap: f32, size: f32) {
    let (l, deg) = (far(a, b), deg_of(a, b));
    for s in [-1.0, 1.0] {
        let mut d = 5.0;
        while d < l - 4.0 {
            let (r, q, up) = (m.rand(), m.rand(), 0.95 + 0.25 * m.rand());
            let id = set[(r * set.len() as f32) as usize % set.len()];
            let half = match id { "B24" => (5.0, 8.0), "B26" => (7.0, 5.0), _ => (4.0 * size, 3.2 * size) };
            let k = if half.0 > 4.9 { 1.0 } else { size };
            if q > gap {
                let p = go(a, deg, d + half.0 - 4.0, s * (w + half.1 + 1.0));
                m.house(id, p, deg - 90.0 * s, half, [k, k * up, k], if id == "B24" { &[6, 6] } else if id == "B26" { &[1, 1] } else { &[7] });
                // A tree in the yard behind it.
                if r > 0.45 { m.ornament("D06", go(a, deg, d + half.0 * (0.4 + q), s * (w + 2.0 * half.1 + 5.0)), 0.0, 0.8, 0.5); }
            }
            d += half.0 * 2.0 + 1.6;
        }
    }
}

fn step(a: f32, b: f32, x: f32) -> f32 {
    super::step(a, b, x)
}
