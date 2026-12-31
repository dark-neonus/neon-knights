//! What the player's eyes rest on, only for the picture.
use super::*;

const NEAR: f32 = 8.0; // metres: an enemy this close is "near"
const FEW: u32 = 3; // more of them near is a crowd
const FAR: f32 = 60.0; // furthest enemy looked for
const WIDE: f32 = 0.64; // cosine of half the view in which near ones count
const MIDDLE: f32 = 0.94; // and of the middle of view for far ones

/// [kind, x, y, z]. Kind 1: the middle of one to three enemies near, in view. -1: none near, the furthest one in the
/// middle of view. 0: nothing to rest on, or a crowd about him.
fn pick(eye: [f32; 3], look: [f32; 3], foes: impl Iterator<Item = [f32; 3]>) -> [f32; 4] {
    let flat = look[0].hypot(look[2]).max(1e-3);
    let (mut close, mut seen, mut sum, mut far, mut at) = (0u32, 0u32, [0.0f32; 3], 0.0f32, [0.0f32; 3]);
    for p in foes {
        let (x, z) = (p[0] - eye[0], p[2] - eye[2]);
        let d = x.hypot(z);
        if d > FAR {
            continue;
        }
        let ahead = (x * look[0] + z * look[2]) / (d.max(1e-3) * flat);
        if d <= NEAR {
            close += 1;
            if ahead > WIDE {
                seen += 1;
                sum = [sum[0] + p[0], sum[1] + p[1], sum[2] + p[2]];
            }
        } else if ahead > MIDDLE && d > far {
            (far, at) = (d, p);
        }
    }
    let chest = 1.1;
    if close > FEW {
        [0.0; 4]
    } else if seen > 0 {
        let n = seen as f32;
        [1.0, sum[0] / n, sum[1] / n + chest, sum[2] / n]
    } else if close == 0 && far > 0.0 {
        [-1.0, at[0], at[1] + chest, at[2]]
    } else {
        [0.0; 4]
    }
}

impl Sim {
    pub fn focus(&self, eye: [f32; 3], look: [f32; 3]) -> [f32; 4] {
        let Some(me) = self.units.get(self.player.id as usize) else { return [0.0; 4] };
        pick(eye, look, self.units.iter().filter(|u| u.alive && u.team != me.team && soldier(u)).map(|u| u.pos))
    }
}

#[cfg(test)]
mod focus_tests {
    use super::pick;

    #[test]
    fn a_few_near_draw_the_eye_a_crowd_does_not() {
        let (eye, look) = ([0.0, 1.6, 0.0], [0.0, 0.0, 1.0]);
        let two = [[1.0, 0.0, 4.0], [-1.0, 0.0, 6.0], [0.0, 0.0, 30.0]];
        assert_eq!(pick(eye, look, two.into_iter()), [1.0, 0.0, 1.1, 5.0]);
        assert_eq!(pick(eye, look, (0..4).map(|i| [i as f32, 0.0, 4.0]))[0], 0.0);
    }

    #[test]
    fn with_none_near_the_furthest_in_the_middle() {
        let (eye, look) = ([0.0, 1.6, 0.0], [0.0, 0.0, 1.0]);
        let far = [[0.0, 0.0, 20.0], [1.0, 0.0, 40.0], [40.0, 0.0, 45.0]];
        assert_eq!(pick(eye, look, far.into_iter()), [-1.0, 1.0, 1.1, 40.0]);
        assert_eq!(pick(eye, look, [[0.0, 0.0, -5.0]].into_iter())[0], 0.0); // one at his back: nothing
    }
}
