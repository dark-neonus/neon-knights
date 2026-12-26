//! The forest city of the Elves: a ring wall of living wood, giant trees with platforms joined by arched bridges, a white inner ring on a green rise, and in the middle the great tree over its pools.
use super::human::rows;
use super::mason::*;

pub const HALF: f32 = 330.0;
pub const FLAG: P = (0.0, 62.0);
const OUTER: f32 = 322.0;
const INNER: f32 = 168.0;
const RISE: f32 = 6.0;
const CROWN: f32 = 11.0;
/// Outer and inner giant trees: distance from the middle.
const FAR: f32 = 246.0;
const NEAR: f32 = 116.0;

pub fn land(x: f32, z: f32, _seed: u32) -> P {
    let r = x.hypot(z);
    let mut y = -3.0 * super::step(OUTER + 14.0, OUTER + 60.0, r);
    let sector = |deg: f32| { let a = (x.atan2(z).to_degrees() - deg + 540.0).rem_euclid(360.0) - 180.0; r * a.to_radians().sin() };
    if r < INNER + 1.0 {
        y = RISE;
    } else if r < INNER + 34.0 && [0.0, 120.0, 240.0].iter().any(|d| sector(*d).abs() < 9.0 && (x * at(*d, 1.0).0 + z * at(*d, 1.0).1) > 0.0) {
        y = RISE * (1.0 - ((r - INNER - 8.0) / 26.0).clamp(0.0, 1.0));
    }
    y += (CROWN - RISE) * (1.0 - super::step(48.0, 84.0, r)) * (r < INNER) as u8 as f32;
    (y, 1.0 - super::step(OUTER + 62.0, OUTER + 100.0, r))
}

// The trees are the old model, stretched until its floor lies at 15 m.
pub fn build(m: &mut Mason) {
    use On::*;
    let poly = |n: i32, r: f32, turn: f32| -> Vec<P> { (0..n).map(|k| at(360.0 / n as f32 * (k as f32 - 0.5) + turn, r / (180.0 / n as f32).to_radians().cos())).collect() };
    let (outer, inner) = (poly(16, OUTER, 0.0), poly(12, INNER, 0.0));
    let half = OUTER * 11.25f32.to_radians().tan();
    let wood = Wall { ids: ["B01", "B02"], y: 0.0, rise: 15.0, corner: "B07", made: 15.0, tall: 1.0 };
    let mut on = vec![(0, Gate(half)), (4, Gate(half)), (8, Gate(half)), (12, Gate(half)), (2, Breach(half)), (10, Postern(half))];
    on.extend([1, 3, 5, 7, 9, 11, 13, 15].map(|k| (k, Stairs(half + 10.0))));
    on.extend([0, 4, 8, 12].map(|k| (k, Stairs(half - 18.0))));
    on.extend([2, 6, 10, 14].map(|k| (k, Magic(half - 34.0))));
    on.extend([6, 14].map(|k| (k, Tower(half + 20.0))));
    m.circuit(&outer, &wood, &on);
    let h2 = INNER * 15f32.to_radians().tan();
    m.circuit(&inner, &Wall { ids: ["B03", "B03"], y: RISE, rise: 9.0, corner: "B22", made: 15.0, tall: 1.0 }, &[(0, Gate(h2)), (4, Gate(h2)), (8, Gate(h2)), (2, Stairs(h2)), (6, Stairs(h2)), (10, Stairs(h2)), (1, Stairs(h2)), (11, Stairs(h2))]);
    let walk = RISE + 9.0;

    // Giant trees, bridges between them, to both walls and to the great tree.
    let outer_tree = |k: i32| at(22.5 + 45.0 * k as f32, FAR);
    let inner_tree = |k: i32| at(30.0 + 60.0 * k as f32, NEAR);
    let mut bridges: Vec<(P, P, f32, f32)> = vec![];
    for k in 0..8 {
        let t = outer_tree(k);
        let up = 0.95 + 0.12 * m.rand();
        m.put("B20", t, 0.0, 22.5 + 45.0 * k as f32, [1.5, 2.5 * up.min(1.0), 1.5]);
        m.solid(t, 0.0, (6.0, 6.0), true, 40.0);
        m.ring(t, 8.4, 15.0, 1.9);
        let deg = 22.5 + 45.0 * k as f32;
        // To the walk of the outer wall, which is flat there, and to the inner ring.
        let edge = |r: f32, n: f32| { let s = 360.0 / n; r / (deg - (deg / s).round() * s).to_radians().cos() };
        bridges.push((toward(t, at(deg, 400.0), 10.0), at(deg, edge(OUTER, 16.0) - 2.4), 15.0, 15.0));
        if k % 2 == 1 { bridges.push((toward(t, (0.0, 0.0), 10.0), at(deg, edge(INNER, 12.0) + 2.4), 15.0, walk)); }
        if k % 2 == 0 { bridges.push((toward(t, outer_tree(k + 1), 10.0), toward(outer_tree(k + 1), t, 10.0), 15.0, 15.0)); }
    }
    for k in 0..6 {
        let t = inner_tree(k);
        let deg = 30.0 + 60.0 * k as f32;
        m.put("B20", t, RISE, deg + 180.0, [1.4, 2.35, 1.4]);
        m.solid(t, 0.0, (5.8, 5.8), true, 46.0);
        let y = RISE + 15.0 * 0.94;
        m.ring(t, 8.0, y, 1.9);
        bridges.push((toward(t, inner_tree(k + 1), 9.6), toward(inner_tree(k + 1), t, 9.6), y, y));
        bridges.push((toward(t, (0.0, 0.0), 9.6), at(deg, 21.4), y, CROWN + 15.0));
        if k % 2 == 0 { bridges.push((toward(t, at(deg, 300.0), 9.6), at(deg, INNER - 2.4), y, walk)); }
    }
    for (a, b, y0, y1) in bridges {
        let len = far(a, b);
        m.plank(toward(a, b, -1.6), a, (y0, y0), 1.5);
        m.plank(a, b, (y0, y1), 1.5);
        m.plank(b, toward(b, a, -1.6), (y1, y1), 1.5);
        let n = (len / 8.0).round().max(1.0);
        for i in 0..n as i32 {
            let f = (i as f32 + 0.5) / n;
            // The model falls nowhere: it is tilted by its scale only along the way, so slopes are cut into level spans.
            m.put("B21", toward(a, b, len * f), y0 + (y1 - y0) * f, deg_of(a, b) - 90.0, [len / n / 8.0, 1.0, 1.0]);
        }
    }
    m.put("B18", (0.0, 0.0), CROWN, 0.0, [1.0; 3]);
    m.solid((0.0, 0.0), 0.0, (13.5, 13.5), true, CROWN + 80.0);
    m.ring((0.0, 0.0), 19.4, CROWN + 15.0, 2.2);

    // Middle: court, pools with waterfalls, the hall of the moon and the training glade.
    m.free(FLAG, FLAG, 14.0);
    m.street(&[(0.0, 158.0), (0.0, 26.0)], 7.0);
    m.street(&[FLAG, (0.0, 62.01)], 16.0);
    for d in [120.0, 240.0] { m.street(&[at(d, 158.0), at(d, 40.0)], 7.0); }
    let circle = |r: f32| -> Vec<P> { (0..=24).map(|k| at(15.0 * k as f32, r)).collect() };
    m.street(&circle(92.0), 3.6);
    m.street(&circle(38.0), 3.6);
    for d in [60.0, 180.0, 300.0] {
        let p = at(d, 66.0);
        if m.house("D12", p, d + 180.0, (9.0, 7.0), [1.0; 3], &[]) { for s in [-6.0, 0.0, 6.0] { m.bench(go(p, d + 180.0, 9.6, s), d); } }
    }
    for (d, id, half, rooms) in [(90.0, "B23", (12.0, 14.0), [6u8, 6, 6, 6]), (0.0f32, "B25", (8.0, 6.0), [4, 4, 4, 4]), (270.0, "B25", (8.0, 6.0), [4, 4, 4, 4])] {
        let p = if d == 0.0 { at(38.0, 144.0) } else { at(d, if id == "B23" { 124.0 } else { 118.0 }) };
        m.house(id, p, d + 180.0, half, [1.0; 3], &rooms);
    }
    m.open("D11", at(180.0, 124.0), 0.0, (13.0, 9.0), 0.0, &[(8, -8.0, 0.0, 0.0), (8, 0.0, 5.0, 180.0), (8, 8.0, 0.0, 0.0)]);
    for d in [14.0, 100.0, 200.0, 330.0, 260.0] { m.well(at(d, 78.0)); }

    // Outer ring: homes around the trees, orchards and fields, market at the gate.
    for d in [0.0, 90.0, 180.0, 270.0] {
        m.street(&[at(d, 312.0), at(d, 202.0)], 7.0);
        m.furnish(at(d, 306.0), at(d, 210.0), 7.0, 9.0, "D06");
    }
    for d in [120.0, 240.0] { m.street(&[at(d, INNER + 6.0), at(d, 214.0)], 7.0); }
    m.street(&circle(290.0), 3.6);
    m.street(&circle(212.0), 3.6);
    for k in 0..8 { let d = 45.0 * k as f32 + 34.0; m.street(&[at(d, 212.0), at(d, 290.0)], 3.6); }
    for s in [-1.0, 1.0] {
        m.house("B27", (s * 26.0, 262.0), -90.0 * s, (7.0, 5.0), [1.0; 3], &[2, 2, 2]);
        for z in [236.0, 244.0, 252.0, 276.0] { m.house("D05", (s * 11.5, z), -90.0 * s, (2.4, 1.2), [1.0; 3], &[2, 2]); }
        m.house("B25", (s * 44.0, 266.0), -90.0 * s, (8.0, 6.0), [1.0; 3], &[4, 4, 4, 4]);
        m.well((s * 13.0, 226.0));
    }
    for k in 0..40 {
        // Fields lie in the back half, in two rows.
        let d = 98.0 + 164.0 * (k % 20) as f32 / 19.0;
        m.field(at(d, if k < 20 { 272.0 } else { 232.0 }), d + 90.0);
    }
    for d in [70.0, 78.0, 282.0, 290.0, 100.0, 255.0] { m.house("B26", at(d, 268.0), d, (7.0, 5.0), [1.0; 3], &[1, 1]); }
    for r in [290.0, 212.0, 92.0] {
        for q in circle(r).windows(2) { rows(m, q[0], q[1], 3.6, &["B11", "B12", "B13", "B12", "B24"], if r > 200.0 { 0.42 } else { 0.5 }, 1.0); }
    }
    let mut k = 0;
    for r in [30.0, 54.0, 80.0, 106.0, 136.0, 150.0, 188.0, 200.0, 226.0, 258.0, 276.0, 302.0] {
        let n = (std::f32::consts::TAU * r / 13.0) as i32;
        for i in 0..n {
            let deg = 360.0 / n as f32 * (i as f32 + 0.35) + r;
            let p = at(deg, r + 3.0 * (m.rand() - 0.5));
            let (id, half, trunk) = [("D06", 0.8, 0.5), ("D03", 2.5, 0.0), ("D06", 0.8, 0.5), ("D02", 1.0, 1.0), ("D04", 0.5, 0.35), ("D06", 0.8, 0.5), ("D01", 3.0, 0.0), ("D10", 0.0, 0.0)][k % 8];
            if if id == "D10" { m.bench(p, deg) } else { m.ornament(id, p, deg + 180.0, half, trunk) } { k += 1; }
        }
    }
}
