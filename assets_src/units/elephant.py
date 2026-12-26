"""Body of the war elephant: an African bull. Outline from the usual measures (shoulder height 1.40, back dips behind the shoulders and rises over the hips)."""
from body import *


class ElephantBody(Body):
    NAME = "elephant"
    LO, HI, CELL = (-.88, -.03, -.86), (.88, 1.62, 1.50), .0125
    SIDE = [(-.75, 1.10, 1.02, .04, .5), (-.71, 1.20, .84, .15, .5), (-.62, 1.31, .70, .25, .48), (-.48, 1.385, .67, .315, .46), (-.28, 1.375, .625, .365, .42), (-.05, 1.335, .60, .385, .40),
            (.15, 1.345, .605, .365, .42), (.32, 1.395, .63, .315, .46), (.46, 1.40, .70, .255, .50), (.58, 1.37, .84, .20, .52), (.68, 1.33, .95, .16, .52)]
    FORE = [(1.16, .19, .34, .13, .20), (.98, .22, .35, .135, .19), (.80, .235, .37, .118, .150), (.62, .24, .385, .100, .118), (.50, .24, .375, .098, .112), (.36, .24, .355, .084, .092), (.22, .24, .35, .086, .092), (.10, .24, .36, .104, .112), (.03, .24, .365, .116, .125), (0, .24, .365, .114, .123)]
    HIND = [(1.14, .16, -.44, .16, .24), (.95, .19, -.42, .165, .22), (.76, .215, -.385, .135, .170), (.60, .22, -.37, .108, .128), (.46, .22, -.39, .092, .108), (.32, .22, -.425, .080, .092), (.20, .22, -.43, .084, .092), (.10, .22, -.42, .100, .108), (.03, .22, -.41, .112, .120), (0, .22, -.41, .110, .118)]
    TRUNK = [(0, 1.20, .90), (0, 1.08, .985), (0, .92, 1.035), (0, .74, 1.05), (0, .56, 1.045), (0, .40, 1.05), (0, .27, 1.075), (0, .175, 1.13), (0, .15, 1.20)]
    THICK = [.130, .108, .092, .080, .069, .059, .051, .044, .036]
    TUSK = [(.098, 1.12, .90), (.120, 1.00, .985), (.160, .87, 1.09), (.195, .79, 1.22), (.200, .785, 1.35), (.170, .85, 1.455)]

    def ear(self, q):
        """Wide fan, fixed along its front edge, falling back over the shoulder."""
        o = np.array([.155, 1.30, .66])
        r = q - o
        out = np.array([.80, 0, -.60])
        u, y, side = r @ out, r[..., 1], r @ np.array([.60, 0, .80])
        a = np.arctan2(y + .10, u + .02)
        rim = smooth([-3.2, -1.9, -1.55, -1.15, -.7, -.2, .3, .8, 1.3, 1.7, 3.2], np.array([[.05], [.20], [.40], [.47], [.43], [.42], [.415], [.36], [.27], [.18], [.05]]))(a)[..., 0]
        dist = np.hypot(u + .02, y + .10)
        wave = .045 * np.sin(a * 3.2 + .6) * np.clip(dist / .4, 0, 1) ** 2 + .10 * np.clip(dist - .20, 0, 1) - .05 * np.clip(-y - .1, 0, 1)
        return np.maximum(np.abs(side + wave) - .0125 * (1.5 - np.clip(dist / rim, 0, 1)), (dist - rim) * .85)

    def part(self, p):
        q = mirrored(p)
        d = barrel(q, self.SIDE, 2.25)
        d = join(.075, d, column(q, self.FORE))
        d = join(.075, d, column(q, self.HIND))
        d = join(.05, d, cap(q, (.17, 1.22, .36), (.20, .95, .42), .13, .10))  # shoulder blade
        head = join(.055, ell(q, (0, 1.33, .73), (.170, .20, .185)), ell(q, (.065, 1.475, .70), (.085, .085, .11)), ell(q, (.075, 1.20, .80), (.105, .15, .13)), ell(q, (0, 1.04, .80), (.085, .085, .13)))
        head = join(.03, head, cap(q, (.075, 1.22, .87), (.108, 1.06, .945), .066, .056), cap(q, (.10, 1.335, .86), (.125, 1.30, .80), .034))
        head = carve(.04, head, ell(q, (.185, 1.37, .78), (.035, .055, .055)))
        d = join(.07, d, head)
        d = join(.035, d, hose(q, self.TRUNK, self.THICK))
        d = carve(.015, d, ell(q, (.012, .148, 1.245), (.010, .012, .03)))
        d = carve(.008, d, ell(q, (.151, 1.245, .862), (.018, .014, .022)))
        d = join(.03, d, hose(q, [(0, 1.14, -.70), (0, 1.0, -.775), (0, .80, -.79), (0, .60, -.775)], [.040, .026, .018, .014], 9), ell(q, (0, .53, -.775), (.022, .10, .030)))
        ear = self.ear(q)
        d = join(.022, d, ear)
        nails = np.minimum.reduce([ell(q, (x + dx, .035, z), (.024, .030, .016)) for x, zc in ((.24, .365), (.22, -.41)) for dx, z in ((-.066, zc + .098), (0, zc + .122), (.066, zc + .098))])
        tusk = hose(q, self.TUSK, [.046, .046, .043, .035, .024, .004], 20)
        eye = ell(q, (.146, 1.245, .862), (.017, .017, .017))
        part = np.zeros(d.shape, int)
        part[ear < d + .004] = 1
        for i, e in ((2, nails), (3, tusk), (4, eye)):
            part[e < d] = i
            d = np.minimum(d, e)
        return np.maximum(d, -p[..., 1]), part

    def fine(self, p, part):
        x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        q = np.c_[x, y, z]
        w = noise3(q, 9, 1)
        # Trunk and knees fold across, flanks crack into a net.
        trunk = np.clip((z - .90) * 14, 0, 1) * np.clip((.13 - x) * 40, 0, 1) * np.clip((1.24 - y) * 10, 0, 1)
        along = np.where(y > .25, y, .25 - (z - 1.08))
        rings = np.abs(np.sin(along * 95 + 1.1 * noise3(q, 14, 2)))
        net = np.minimum(np.abs(noise3(q * [1, 1.6, 1], 34, 3)), np.abs(noise3(q * [1, .8, 1.5], 41, 4)))
        legs = np.clip((.62 - y) * 6, 0, 1) * (z < .75)
        bend = np.abs(np.sin(y * 70 + 1.6 * noise3(q, 11, 5)))
        h = .0032 * np.clip(rings * 1.6, 0, 1) * trunk + .0030 * np.clip(net * 5, 0, 1) * (1 - .8 * trunk) + .0020 * np.clip(bend * 1.8, 0, 1) * legs + .0035 * w
        return np.where(part >= 2, 0, np.where(part == 1, h * .5 + .002 * np.abs(noise3(q, 20, 6)), h))

    def paint(self, p, n, part, h):
        x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        q = np.c_[x, y, z]
        a = noise3(q, 6, 7)[:, None]
        c = np.array([.400, .375, .350]) * (1 + .13 * a) + np.array([.030, .012, -.004]) * noise3(q, 3, 8)[:, None]
        c = c * np.clip(.72 + 55 * (h[:, None] - .0015), .55, 1.18)
        dust = np.clip((n[:, 1] - .2) * 1.1, 0, .5)[:, None]
        c = c * (1 - dust) + np.array([.56, .49, .40]) * dust
        mud = np.clip((.30 + .10 * a[:, 0] - y) * 3.2, 0, .65)[:, None]
        c = c * (1 - mud) + np.array([.335, .265, .195]) * mud
        pink = (np.clip(1 - np.abs(x - .02) * 9, 0, 1) * np.clip((z - .88) * 8, 0, 1) * .16 + (part == 1) * np.clip(noise3(q, 9, 9), 0, 1) * .22)[:, None]
        c = c * (1 - pink) + np.array([.62, .42, .36]) * pink
        tuft = ((z < -.72) & (y < .63))[:, None]
        c = np.where(tuft, [.08, .07, .065], c)
        ivory = np.array([.86, .79, .64]) * (1 - .35 * np.clip((1.06 - z) * 6, 0, 1))[:, None] * (1 + .06 * noise3(q * [1, 1, .2], 60, 10))[:, None]
        for i, k in ((2, np.array([.56, .49, .40])), (3, ivory), (4, np.array([.05, .03, .02]))):
            c = np.where((part == i)[:, None], k, c)
        ring = np.clip(1 - np.linalg.norm(q - [.150, 1.245, .862], axis=1) / .034, 0, 1)[:, None]
        return np.where((part == 4)[:, None], c, c * (1 - .55 * ring))
