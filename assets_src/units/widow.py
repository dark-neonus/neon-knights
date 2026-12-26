"""Body of the giant black widow: low carapace with a raised head, round belly, eight jointed legs."""
from body import *

HUB = np.array([0, 0, .16])


def legs():
    """(side, number, hip, knee, sole) of the eight legs, left and right."""
    out = []
    for s, sx in (("l", 1), ("r", -1)):
        for k, a in enumerate((.50, 1.15, 1.85, 2.55)):
            d, far = np.array([sx * np.sin(a), 0, np.cos(a)]), (1.32, 1.12, 1.12, 1.34)[k]
            out.append((s, k, HUB + [0, .80, 0] + d * [.21, 1, .27], HUB + [0, 1.42 - .05 * (k in (1, 2)), 0] + d * far * .50, HUB + d * far))
    return out


class WidowBody(Body):
    NAME = "widow"
    LO, HI, CELL = (-1.18, -.03, -1.24), (1.18, 1.50, 1.42), .0125

    def part(self, p):
        q = mirrored(p)
        front = join(.045, ell(q, (0, .800, .13), (.225, .105, .255)), cap(q, (0, .845, .28), (0, .835, .455), .128, .108), ell(q, (.05, .885, .46), (.055, .045, .055)))
        front = carve(.03, front, cap(q, (0, .925, .13), (0, .915, .07), .022, .014))
        for a in (.9, 1.5, 2.15):  # furrows from the middle to the legs
            front = carve(.02, front, cap(q, (.05 * np.sin(a), .915, .13 + .05 * np.cos(a)), (.24 * np.sin(a), .855, .13 + .25 * np.cos(a)), .010, .006))
        palp = hose(q, [(.10, .775, .47), (.17, .80, .60), (.185, .74, .72), (.165, .62, .77), (.15, .56, .76)], [.034, .032, .026, .034, .018], 14)
        leg = np.full(p.shape[:-1], 9.0)
        for s, _, hip, knee, sole in legs():
            if s == "r":
                continue
            out = (sole - hip) * [1, 0, 1]
            out = out / np.linalg.norm(out)
            up = np.array([0, 1.0, 0])
            thigh = [hip - out * .10 - up * .01, hip + out * .01, hip + (knee - hip) * .30 + up * .035 + out * .01, hip + (knee - hip) * .72 + up * .035, knee - (knee - hip) * .10, knee + up * .004]
            shin = [knee + up * .004, knee + (sole - knee) * .10 + out * .035, knee + (sole - knee) * .32 + out * .060, knee + (sole - knee) * .50 + out * .058, knee + (sole - knee) * .56 + out * .054, knee + (sole - knee) * .80 + out * .030, sole]
            leg = np.minimum(leg, join(.012, hose(q, thigh, [.060, .055, .062, .046, .036, .046], 16), hose(q, shin, [.046, .037, .041, .029, .033, .021, .008], 18)))
        front = join(.022, front, leg)
        front = join(.012, front, palp)
        belly = join(.05, ell(q, (0, .930, -.60), (.425, .415, .480)), ell(q, (0, .86, -.95), (.19, .18, .20)), ell(q, (0, .84, -.12), (.075, .070, .12)))
        belly = join(.02, belly, cap(q, (.045, .80, -1.10), (.055, .745, -1.17), .040, .022), cap(q, (0, .84, -1.10), (0, .80, -1.18), .036, .020))  # spinnerets
        jaw = join(.02, cap(q, (.056, .775, .515), (.062, .605, .585), .062, .048), ell(q, (.060, .70, .575), (.056, .085, .060)))
        fang = hose(q, [(.062, .61, .60), (.066, .54, .625), (.052, .475, .605), (.034, .435, .565)], [.030, .025, .015, .003], 10)
        d, part = front, np.zeros(p.shape[:-1], int)
        for i, e in ((1, belly), (2, jaw), (3, fang)):
            part[e < d] = i
            d = np.minimum(d, e)
        return d, part

    def fine(self, p, part):
        q = np.c_[np.abs(p[:, 0]), p[:, 1:]]
        pits = noise3(q, 95, 3)
        hair = noise3(q * [1, .35, .6], 120, 4)
        fold = np.abs(np.sin(28 * np.arctan2(q[:, 1] - .93, q[:, 2] + .60) + 2 * noise3(q, 7, 5)))
        return np.where(part == 1, .0010 * pits + .0016 * fold + .0025 * noise3(q, 13, 6), np.where(part == 3, 0, .0018 * hair + .0012 * pits))

    def paint(self, p, n, part, h):
        x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2] + .60
        q = np.c_[x, y, p[:, 2]]
        a = noise3(q, 7, 7)[:, None]
        c = np.array([.075, .066, .080]) * (1 + .35 * a) * np.clip(1 + 160 * h[:, None], .5, 1.9)
        rim = np.clip(n[:, 1] * .5 + .1, 0, .5)[:, None]
        c = c + np.array([.060, .062, .085]) * rim
        glass = (part == 1) & (y < .74) & (x < .035 + .60 * np.abs(z + .02)) & (np.abs(z + .02) < .235)  # the red hourglass
        back = (part == 1) & (y > .95) & (x < .070 + .035 * np.sin(z * 38)) & (z > -.44) & (np.abs(np.sin(z * 11 + .6)) > .35)
        flank = (part == 1) & (np.abs((y - .95) - (z + .12) * .9) < .030 + .015 * np.sin(z * 30)) & (z > -.32) & (z < .22) & (x > .25)
        red = np.array([.62, .035, .020]) * (1 + .30 * a)
        c = np.where((glass | back | flank)[:, None], red * np.clip(1 + 60 * h[:, None], .7, 1.3), c)
        far = np.linalg.norm(q[:, [0, 2]] - [0, .16], axis=1)
        band = ((part == 0) & (far > .30) & ((np.abs(y - 1.30) < .035) | (np.abs(y - .62) < .040)))[:, None]
        c = np.where(band, np.array([.30, .075, .035]) * (1 + .3 * a), c)
        c = np.where((part == 3)[:, None], np.array([.34, .05, .03]) * np.clip((y[:, None] - .42) * 7, .25, 1.2), c)
        return c
