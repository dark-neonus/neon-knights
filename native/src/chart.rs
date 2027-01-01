//! Colours of the land on the small map: by height, lit from the upper left, with water, woods and roads. Called by game/ui/hud/map.gd.

type Rgb = [f32; 3];

fn hex(c: u32) -> Rgb {
    [(c >> 16 & 255) as f32 / 255.0, (c >> 8 & 255) as f32 / 255.0, (c & 255) as f32 / 255.0]
}

fn mix(a: Rgb, b: Rgb, t: f32) -> Rgb {
    [0, 1, 2].map(|i| a[i] + (b[i] - a[i]) * t)
}

/// Three bytes for each of the `n` by `n` heights. `mask`: four bytes each, red for roads and green for woods, or empty.
pub fn paint(h: &[f32], mask: &[u8], tones: [Rgb; 3]) -> Vec<u8> {
    let n = (h.len() as f32).sqrt() as usize;
    if n == 0 {
        return Vec::new();
    }
    let top = h.iter().fold(1.0f32, |t, &h| t.max(h.min(60.0)));
    let (deep, shallow, wood, road, shore) = (hex(0x1c3a52), hex(0x3d7287), hex(0x1d2e1f), hex(0xc3a772), hex(0xc9b98a));
    let mut out = Vec::with_capacity(n * n * 3);
    for z in 0..n {
        for x in 0..n {
            let here = h[z * n + x];
            let c = if here < -0.2 {
                mix(shallow, deep, (-here / 4.0).clamp(0.0, 1.0))
            } else {
                let k = (here / top).clamp(0.0, 1.0);
                let mut c = if k < 0.5 { mix(tones[0], tones[1], k * 2.0) } else { mix(tones[1], tones[2], k * 2.0 - 1.0) };
                let slope = h[z * n + (x + 1).min(n - 1)] - h[z * n + x.saturating_sub(1)] + h[(z + 1).min(n - 1) * n + x] - h[z.saturating_sub(1) * n + x];
                if let Some(m) = mask.get((z * n + x) * 4..(z * n + x) * 4 + 2) {
                    c = mix(c, wood, (m[1] as f32 / 255.0 * 1.3).clamp(0.0, 0.75));
                    c = mix(c, road, (m[0] as f32 / 255.0 * 1.5).clamp(0.0, 0.85));
                }
                c = if slope > 0.0 { mix(c, [1.0; 3], (slope * 0.05).min(0.4)) } else { mix(c, [0.0; 3], (-slope * 0.06).min(0.5)) };
                if here < 0.9 { mix(c, shore, 0.45) } else { c }
            };
            out.extend(c.map(|v| (v * 255.0).clamp(0.0, 255.0) as u8));
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn water_is_blue_and_roads_are_drawn() {
        let tones = [[0.2, 0.4, 0.2], [0.6, 0.5, 0.3], [0.9, 0.9, 0.8]];
        let p = paint(&[-4.0, 5.0, 5.0, 5.0], &[0, 0, 0, 0, 255, 0, 0, 0, 0, 255, 0, 0, 0, 0, 0, 0], tones);
        assert_eq!(p.len(), 12);
        assert!(p[2] > p[0], "water: {:?}", &p[..3]);
        assert!(p[3] > p[6] + 60, "a road is lighter than the woods");
        assert!(paint(&[], &[], tones).is_empty());
    }
}
