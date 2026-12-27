"""The beasts' parts, made as in make.py: tools/blender/blender -b -t 4 --python-exit-code 1 -P assets_src/units/kit/heads/make2.py -- [names]
eaglehead eaglebody deerskull woodowl lionmask mossbear. Each is sculpted where it sits on its beast or staff (model
coordinates) and saved about its origin, ORIGIN below."""
import os, sys
import numpy as np
import bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make import V, rgb, mix, soft, noise, strokes, chain, scales, onto, lay, on_feathers, tube, HEADS, make
from common import ell, cap, join, carve, mirrored
from body import barrel, hose
from eagle import EagleBody
from bear import BearBody

ORIGIN = {"eaglehead": (0, 2.055, 1.18), "eaglebody": (0, 0, 0), "deerskull": (0, .70, .01), "woodowl": (-.225, 1.52, -.04), "lionmask": (0, 1.34, .86), "mossbear": (0, 1.22, .98)}


def along(p, paths):
    """How near the points are to horns: distance outside them."""
    return np.minimum.reduce([chain(p, pts, radii) for pts, radii in paths])


def register(name, field, paint, lo, hi, cell, tris, extra=()):
    """field and paint work in model coordinates; the part is stored about ORIGIN[name]."""
    o = V(*ORIGIN[name])
    horns = (lambda lod: [(v - o, f) for v, f in extra(lod)]) if callable(extra) else list(extra)
    HEADS[name] = (lambda p: field(p + o), lambda p, n: paint(p + o, n), tuple(V(*lo) - o), tuple(V(*hi) - o), cell, tris, horns)


def rows(c, p, w, h, seed, edge_col, dark, amount=.6):
    """Feathers in rows: each with its own tone, a light lower edge and a dark shaft."""
    tone, edge, shaft = scales(p, w, h, seed)
    c = c * (1 + .5 * np.round(tone * 4) / 4)[:, None]
    c = mix(c, edge_col, edge * amount)
    return mix(c, dark, shaft * amount)


def feather(c, p, pts, radii, col, dark, tip, i):
    on = soft(chain(p, pts, radii) - .006, .006)
    c = c * (1 - .45 * soft(chain(p, pts, radii) - .026, .012) * (1 - on))[:, None]  # its shadow on what lies under
    a, b = V(*pts[0]), V(*pts[-1])
    t = np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
    k = mix(np.tile(col, (len(p), 1)) * (.82 + .3 * ((i * 7) % 5) / 5), tip, np.clip((t - .72) * 4, 0, 1))
    k = mix(k, dark, soft(chain(p, pts, (.001, .001, .001)[:len(pts)]) - np.interp(t, np.linspace(0, 1, len(radii)), radii) - .001, .004) * 0 + np.clip((.10 - np.abs((t * 9) % 1 - .5)) * 6, 0, 1) * .5)
    return c + (k - c) * on[:, None]


GOLD, GOLD_L, GOLD_D = rgb(178, 136, 58), rgb(226, 190, 104), rgb(96, 68, 28)


def gilded(p, n, rim, lines):
    """Worked gold: lit from above, dark rim, engraved lines (lines: 0..1)."""
    c = np.tile(GOLD, (len(p), 1)) * (.86 + .28 * noise(p, 60, 31))[:, None]
    c = mix(c, GOLD_L, np.clip(n[:, 1] * 1.3, 0, 1) * .7)
    c = mix(c, GOLD_D, lines)
    return mix(c, GOLD_D * .8, rim)


# --- the eagle's head: short dark hook, a thin brow of dull gold, a flat crest of broad feathers ---------------------------------
def flat_feathers(c, p, feathers, cols):
    """Each laid feather in one calm colour (cols in turn), a little darker at the root."""
    which, t = on_feathers(p, feathers)
    c = c.copy()
    for i in range(len(feathers)):
        sel = which == i
        c[sel] = cols[i % len(cols)] * (.78 + .34 * t[sel])[:, None]
    return c


def gold_flat(p, n, m):
    """Dull old gold: one flat tone, lit from above, a broad dark rim. m: its outline."""
    c = np.tile(rgb(138, 112, 68), (len(p), 1))
    c = mix(c, rgb(178, 154, 102), np.clip(n[:, 1] * 1.2, 0, 1) * .6)
    return mix(c, rgb(78, 60, 34), soft(-m - .008, .003))


EAGLE_EYE = (.112, 2.086, 1.262)


def eagle_skull(p):
    q = mirrored(p)
    d = join(.09, ell(q, (0, 2.056, 1.180), (.138, .120, .215)), hose(q, [(0, 1.900, .925), (0, 1.972, 1.030), (0, 2.035, 1.140)], [.195, .172, .132]))
    d = join(.012, d, cap(q, (.040, 2.128, 1.345), (.140, 2.118, 1.165), .030, .030))  # a straight heavy brow
    d = np.minimum(d, np.maximum(d - .009, eagle_mask(p)))
    d = carve(.008, d, ell(q, (.128, 2.086, 1.268), (.024, .023, .034)))
    d = join(.002, d, ell(q, EAGLE_EYE, (.018, .021, .023)))
    return np.minimum(d, eagle_beak(p))


def eagle_beak(p):
    q = mirrored(p)
    narrow = q * (1.25, 1, 1)
    upper = join(.012, hose(narrow, [(0, 2.050, 1.300), (0, 2.057, 1.385), (0, 2.036, 1.448), (0, 1.992, 1.480), (0, 1.940, 1.468)], [.068, .056, .040, .024, .004]), cap(q, (.022, 2.022, 1.285), (.012, 2.012, 1.385), .036, .022))
    return np.minimum(upper, cap(narrow, (0, 1.982, 1.265), (0, 1.975, 1.400), .036, .014))


def eagle_mask(p):
    """A band of gold over brow and cheek, both swept back to a point."""
    q = mirrored(p)
    d = chain(q, [(0, 2.160, 1.350), (.065, 2.142, 1.328), (.138, 2.134, 1.200), (.160, 2.165, 1.045)], [.032, .036, .030, .002])
    d = np.minimum(d, chain(q, [(.060, 2.085, 1.362), (.108, 2.035, 1.305), (.142, 2.008, 1.195), (.172, 2.032, 1.075)], [.022, .034, .025, .001]))
    d = np.minimum(d, chain(q, [(.058, 2.140, 1.335), (.062, 2.075, 1.358)], [.028, .020]))
    return np.maximum(d, .031 - np.linalg.norm((q - EAGLE_EYE) * (.6, 1, 1), axis=-1))


def eagle_neck_feathers(lod):
    crest, edge = [], []
    for z, xs, length, lift in ((1.285, (-.045, .045), .22, .026), (1.215, (-.085, 0, .085), .27, .050), (1.135, (-.060, .060), .31, .080)):
        for x in xs:
            crest.append(lay(eagle_skull, (x, 2.24, z), (x * .8, .16, -1), length, .070 * (1 + .3 * lod), lift))
    for i in range(12 if lod < 2 else 0):
        a = 2 * np.pi * (i + .5) / 12
        edge.append(lay(eagle_skull, (np.sin(a) * .22, 1.95 + np.cos(a) * .22, 1.035), (0, -.25, -1), .13 + .03 * (i % 2), .100, .012))
    return crest, edge


NECK = [eagle_neck_feathers(k) for k in range(3)]


def eagle_head_paint(p, n):
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    q = mirrored(p)
    brown, dark, blue = rgb(80, 62, 48), rgb(46, 34, 27), rgb(72, 96, 134)
    c = np.tile(brown, (len(p), 1))
    c = mix(c, blue * .8, soft(2.135 - y, .02) * soft(z - 1.31, .02))
    c = mix(c, dark, soft(np.linalg.norm((q - EAGLE_EYE) * (.55, 1, 1), axis=1) - .040, .02) * .85)  # the hollow of the eye
    crest, edge = NECK[0]
    c = flat_feathers(c, p, edge, [brown * .95, brown * .68])
    c = flat_feathers(c, p, crest, [blue, blue * .72])
    m = eagle_mask(p)
    on = soft(m - .004, .002) * soft(1.035 - z, .02)
    c = mix(c, gold_flat(p, n, m), on)
    b = soft(eagle_beak(p) - .004, .002)
    bc = mix(np.tile(rgb(58, 64, 78), (len(p), 1)), rgb(112, 122, 140), np.clip(n[:, 1] * 1.4, 0, 1) * .8)
    bc = mix(bc, rgb(24, 24, 30), np.clip((z - 1.448) * 30, 0, 1))
    bc = mix(bc, rgb(168, 138, 66), soft(z - 1.362, .008) * soft(1.995 - y, .01))  # the yellow root about the nostril
    bc = mix(bc, rgb(28, 24, 24), soft(np.abs(y - (2.000 - np.clip(z - 1.40, 0, 1) * .5)) - .0045, .002))
    bc = mix(bc, rgb(30, 20, 12), soft(np.linalg.norm((q - (.034, 2.050, 1.352)) * (1, 1, .7), axis=1) - .008, .002))
    c = mix(c, bc, b)
    e = np.hypot((z - EAGLE_EYE[2] - .004) / 1.1, y - EAGLE_EYE[1])
    side = soft(.104 - x, .006)
    c = mix(c, rgb(22, 15, 10), soft(e - .0225, .002) * side)
    c = mix(c, rgb(184, 116, 34), soft(e - .0145, .0012) * side)
    c = mix(c, rgb(10, 7, 5), soft(e - .0072, .001) * side)
    lid = y - (EAGLE_EYE[1] + .006 - (z - EAGLE_EYE[2]) * .30)
    return mix(c, rgb(30, 21, 14), soft(-lid, .002) * soft(e - .020, .002) * side)


register("eaglehead", eagle_skull, eagle_head_paint, (-.25, 1.66, .76), (.25, 2.32, 1.54), .0072, (820, 260, 90),
         lambda lod: [f[:2] for part in NECK[lod] for f in part])


# --- the eagle's body: deep chest, broad shoulders, full thighs, a few large feathers --------------------------------------------
def eagle_trunk(p):
    q = mirrored(p)
    d = barrel(q, EagleBody.SIDE, 2.1)
    d = join(.12, d, ell(q, (.19, 1.64, .46), (.22, .27, .34)), ell(p, (0, 1.50, .62), (.30, .34, .32)))
    d = join(.10, d, hose(q, [(0, 1.62, .55), (0, 1.80, .82), (0, 1.93, .98)], [.29, .245, .178]))
    return join(.07, d, chain(q, [(.20, 1.34, -.09), (.245, 1.10, -.050), tuple(EagleBody.KNEE)], [.235, .190, .078]))


def chest_plate(p):
    """The golden breast plate seen from the front: a shield, wide at the shoulders, curved down to a point."""
    x, y = np.abs(p[..., 0]), p[..., 1]
    top = y - (1.79 - .9 * x * x + .06 * np.clip(x / .25, 0, 1) ** 2)
    low = (1.25 + 2.9 * x ** 1.6) - y
    return np.maximum.reduce([top, low * .7, x - .255, .56 - p[..., 2]])


def eagle_body(p):
    d = eagle_trunk(p)
    plate = np.maximum(d - .018, chest_plate(p))
    ridge = np.maximum(d - .034, np.maximum(chest_plate(p) + .03, np.abs(p[..., 0]) - .022))
    return np.minimum(d, np.minimum(plate, ridge))


def eagle_body_feathers(lod):
    step = (1, 2, 1)[lod]
    big = 1 + .6 * lod
    breast, legs, back = [], [], []
    if lod == 2:
        return breast, legs, back
    for y, count, length, wide in ((1.50, 10, .20, 2.1), (1.30, 10, .22, 2.2)):  # flanks and belly, beside and under the plate
        for i in range(count)[::step]:
            a = -wide + 2 * wide * (i + .5) / count
            top = onto(eagle_trunk, (0, y, .10), (np.sin(a), 0, np.cos(a)), 1.2)
            if chest_plate(top[None])[0] < .02 or top[2] > .9:
                continue
            breast.append(lay(eagle_body, top, (0, -1, -.5), length, .13 * big, .010))
    for s in (-1, 1):  # trousers of the thighs
        for j, (y, count, length, lift) in enumerate(((1.22, 7, .24, .014), (1.05, 7, .25, .026))):
            for i in range(count)[::step]:
                a = 2 * np.pi * (i + .5 * j) / count
                if s * np.sin(a) < -.6 and y > 1.1:
                    continue
                at = onto(eagle_trunk, (s * .235, y, -.06), (np.sin(a), 0, np.cos(a)), .6)
                legs.append(lay(eagle_body, at, (0, -1, -.06), length, .11 * big, lift))
    for z, count, length in ((-.30, 5, .36), (-.66, 5, .40), (-.88, 4, .36)):  # back and rump
        for i in range(count)[::step]:
            a = -1.1 + 2.2 * (i + .5) / count
            top = onto(eagle_trunk, (0, 1.48, z), (np.sin(a), np.cos(a), 0), 1.2)
            back.append(lay(eagle_body, top, (0, -.05, -1), length, .15 * big, .006 if z > -.6 else .022))
    return breast, legs, back


FEATHERED = [eagle_body_feathers(k) for k in range(3)]


def eagle_body_paint(p, n):
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    brown, blue = rgb(78, 60, 47), rgb(60, 76, 104)
    c = np.tile(brown, (len(p), 1))
    upper = soft(1.74 - y - .25 * np.clip(z, 0, 1), .05) * soft(z - .55, .1)
    c = mix(c, blue * .85, upper)
    breast, legs, back = FEATHERED[0]
    c = flat_feathers(c, p, breast, [brown * 1.04, brown * .80])
    c = flat_feathers(c, p, legs, [brown * .86, brown * .66])
    c = flat_feathers(c, p, back, [brown * .9, brown * .68, blue * .75])
    k = chest_plate(p)
    near = soft(eagle_trunk(p) - .042, .004) * soft(-(z - .60), .03)
    on = soft(k - .004, .003) * near
    c = mix(c, rgb(40, 30, 24), soft(k - .024, .006) * near * (1 - on))
    g = gold_flat(p, n, k)
    g = mix(g, rgb(186, 162, 108), soft(x - .016, .006) * soft(k + .03, .006))  # its ridge
    return mix(c, g, on)


register("eaglebody", eagle_body, eagle_body_paint, (-.54, .72, -1.24), (.54, 2.14, 1.22), .0105, (900, 300, 110),
         lambda lod: [f[:2] for part in FEATHERED[lod] for f in part])


# --- the dryad's deer skull ------------------------------------------------------------------------------------------------------
def antler_paths():
    out = []
    for s in (-1, 1):
        P = lambda x, y, z: (s * x, .70 + y, .01 + z)
        out += [([P(.032, .038, -.010), P(.095, .105, -.040), P(.128, .185, -.018), P(.108, .265, .025)], (.015, .012, .009, .001)),
                ([P(.090, .100, -.038), P(.165, .130, -.010), P(.195, .190, .015)], (.009, .007, .001)),
                ([P(.126, .180, -.022), P(.175, .235, -.045), P(.178, .295, -.030)], (.008, .006, .001))]
    return out


ANTLERS = antler_paths()


def deer_skull(p):
    o = V(0, .70, .01)
    q = mirrored(p) - o
    d = join(.022, ell(q, (0, .004, -.008), (.056, .052, .050)), chain(q, [(0, .004, .022), (0, -.048, .068), (0, -.112, .104)], [.040, .024, .015]))
    d = join(.010, d, chain(q, [(.020, .034, .018), (.050, .022, .028), (.046, -.012, .034)], [.012, .013, .008]))  # orbit
    d = carve(.004, d, ell(q, (.038, .004, .042), (.018, .018, .022)))
    return carve(.003, d, ell(q, (.008, -.094, .122), (.006, .016, .012)))


def deer_paint(p, n):
    o = V(0, .70, .01)
    q = mirrored(p) - o
    bone, stain, wood = rgb(208, 196, 168), rgb(130, 112, 84), rgb(112, 82, 52)
    c = np.tile(bone, (len(p), 1)) * (.93 + .14 * noise(p, 90, 3))[:, None]
    c = mix(c, stain, np.clip((noise(p, 45, 5) - .55) * 3, 0, 1) * .7)
    c = mix(c, stain * .7, soft(np.abs(q[:, 0] - .002 * np.sin(q[:, 1] * 400)) - .0015, .0015) * soft(-(q[:, 1] + .01), .02))  # suture
    c = mix(c, stain * .55, soft(np.linalg.norm((q - (.038, .004, .032)) * (1, 1, .5), axis=1) - .024, .006) * .9)
    c = mix(c, rgb(16, 11, 8), soft(np.linalg.norm((q - (.038, .004, .030)) * (1, 1, .5), axis=1) - .0165, .002))
    c = mix(c, rgb(30, 20, 14), soft(np.linalg.norm((q - (.009, -.096, .116)) * (1, .5, .6), axis=1) - .007, .002))
    horn = soft(along(p, ANTLERS) - .003, .004)
    wc = np.tile(wood, (len(p), 1)) * (.8 + .5 * noise(p * (1, .4, 1), 160, 7))[:, None]
    wc = mix(wc, rgb(206, 190, 158), np.clip((p[:, 1] - .90) * 12, 0, 1))
    return mix(c, wc, horn)


register("deerskull", deer_skull, deer_paint, (-.09, .55, -.09), (.09, .78, .15), .0032, (270, 130, 60),
         lambda lod: [tube(pts, r, (4, 3, 3)[lod]) for i, (pts, r) in enumerate(ANTLERS) if lod < 2 or i % 3 == 0])


# --- the little owl of the elf woman's shoulder ----------------------------------------------------------------------------------
OO = V(*ORIGIN["woodowl"])
OWL_EYE = (.022, .210, .056)


def wood_owl(p):
    p = p - OO
    q = mirrored(p)
    d = join(.030, ell(q, (0, .100, -.004), (.060, .084, .058)), ell(q, (0, .198, .012), (.062, .054, .052)))
    d = join(.008, d, chain(q, [(.028, .232, .020), (.052, .264, .008), (.062, .290, -.004)], [.016, .010, .002]))  # ear tufts
    d = join(.006, d, chain(q, [(.050, .148, -.006), (.062, .090, -.022), (.034, .016, -.058)], [.024, .030, .005]))  # wings
    d = join(.012, d, chain(p, [(0, .050, -.030), (0, -.002, -.060), (0, -.052, -.074)], [.034, .024, .006]))  # tail
    d = carve(.006, d, ell(q, (.024, .208, .082), (.028, .030, .022)))  # face discs
    d = join(.004, d, chain(q, [(0, .206, .060), (0, .190, .072), (0, .174, .066)], [.009, .008, .002]))
    return join(.006, d, cap(q, (.026, .030, .006), (.028, .002, .030), .014, .010))  # feet


def wood_owl_paint(p, n):
    p = p - OO
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    q = mirrored(p)
    brown, dark, gold, cream = rgb(112, 80, 48), rgb(52, 34, 21), rgb(168, 128, 76), rgb(196, 178, 140)
    c = rows(np.tile(brown, (len(p), 1)), p - (0, .15, 0), .018, .022, 3, gold, dark, .7)
    breast = soft(x - .040, .025) * soft(-(z - .020), .025) * soft(y - .155, .02) * soft(.035 - y, .02)
    bc = np.tile(cream, (len(p), 1)) * (.9 + .2 * noise(p, 130, 4))[:, None]
    bc = mix(bc, dark, np.clip((noise(p * (1, .3, 1), 170, 6) - .60) * 6, 0, 1) * .85)
    c = mix(c, bc, breast)
    wing = soft(chain(q, [(.050, .148, -.006), (.062, .090, -.022), (.034, .016, -.058)], [.024, .030, .005]) - .003, .004)
    c = mix(c, mix(np.tile(rgb(92, 64, 40), (len(p), 1)), cream * .9, np.clip((.14 - np.abs((y * 34) % 1 - .5)) * 7, 0, 1) * .55), wing * soft(.035 - x, .01))
    r = np.hypot(x - .025, y - .206)
    front = soft(-(z - .038), .008)
    c = mix(c, cream * .92, soft(r - .030, .004) * front * soft(y - .242, .006))
    c = mix(c, dark, soft(np.abs(r - .033) - .0035, .002) * front * soft(y - .240, .006))
    c = mix(c, cream, soft(chain(q, [(.004, .222, .064), (.030, .240, .056), (.052, .252, .030)], [.004, .006, .002]) - .001, .004))
    e = np.hypot(x - OWL_EYE[0], y - OWL_EYE[1])
    c = mix(c, rgb(40, 24, 14), soft(e - .0125, .002) * front)
    c = mix(c, rgb(198, 122, 24), soft(e - .0100, .0012) * front)
    c = mix(c, rgb(12, 8, 6), soft(e - .0052, .001) * front)
    c = mix(c, rgb(244, 228, 190), soft(np.hypot(x - OWL_EYE[0] + .003, y - OWL_EYE[1] - .001) - .0018, .001) * front)
    lid = y - (OWL_EYE[1] + .004 + (x - OWL_EYE[0]) * .4)
    c = mix(c, rgb(34, 22, 13), soft(-lid, .002) * soft(e - .0120, .002) * front)
    beak = soft(chain(q, [(0, .206, .060), (0, .190, .072), (0, .174, .066)], [.009, .008, .002]) - .002, .002)
    c = mix(c, rgb(118, 100, 70), beak)
    return mix(c, rgb(150, 120, 68), soft(cap(q, (.026, .024, .010), (.028, .002, .030), .015, .011) - .001, .003))


register("woodowl", wood_owl, wood_owl_paint, tuple(OO + (-.11, -.08, -.12)), tuple(OO + (.11, .32, .11)), .0042, (400, 130, 60))


# --- the golden lion mask of the elephant ----------------------------------------------------------------------------------------
def elephant_front(q):
    """The front of the elephant's head, as in elephant.py."""
    d = join(.055, ell(q, (0, 1.33, .73), (.170, .20, .185)), ell(q, (.065, 1.475, .70), (.085, .085, .11)), ell(q, (.075, 1.20, .80), (.105, .15, .13)), ell(q, (0, 1.04, .80), (.085, .085, .13)))
    return join(.03, d, cap(q, (.075, 1.22, .87), (.108, 1.06, .945), .066, .056), cap(q, (.10, 1.335, .86), (.125, 1.30, .80), .034))


def mane_paths():
    out = []
    for ring, (r0, r1, count, thick, back) in enumerate(((.115, .235, 13, .034, .0), (.135, .310, 14, .032, .055))):
        for i in range(count):
            a = 2 * np.pi * (i + .5 * ring) / count
            sx, cy = np.sin(a), np.cos(a)
            if cy < -.75:
                continue  # the trunk comes out below
            out.append(([(sx * r0 * .9, 1.335 + cy * r0, .900 - back * .5), (sx * (r0 + r1) * .5, 1.335 + cy * (r0 + r1) * .5 * 1.02, .895 - back), (sx * r1 + np.sign(sx) * .012, 1.335 + cy * r1 * .98 - .03, .835 - back)], (thick, thick * .75, .004)))
    return out


MANE = mane_paths()
MASK_EYE = (.066, 1.352, .958)


def mask_face(q):
    d = chain(q, [(.010, 1.405, .945), (.075, 1.402, .952), (.135, 1.375, .905)], [.030, .032, .016])  # brow
    d = join(.028, d, chain(q, [(0, 1.395, .945), (0, 1.300, .985), (0, 1.245, 1.012)], [.032, .034, .040]))  # nose
    d = join(.012, d, ell(q, (.034, 1.220, .985), (.052, .040, .040)))  # muzzle
    d = join(.020, d, chain(q, [(.075, 1.330, .920), (.105, 1.270, .925), (.085, 1.205, .920)], [.036, .040, .022]))  # cheek
    return join(.012, d, cap(q, (0, 1.165, .935), (.045, 1.180, .940), .026, .022))


def lion_mask_field(p):
    q = mirrored(p)
    head = elephant_front(q)
    plate = np.maximum.reduce([head - .034, .84 - p[..., 2], np.hypot(p[..., 0] / .18, (p[..., 1] - 1.335) / .215) * .18 - .18])
    d = join(.018, plate, mask_face(q))
    for pts, radii in MANE:
        d = join(.006, d, chain(p, pts, radii))
    d = carve(.008, d, ell(q, (MASK_EYE[0], MASK_EYE[1], .975), (.042, .024, .034)))
    return join(.003, d, ell(q, (MASK_EYE[0], MASK_EYE[1], .935), (.034, .019, .022)))


def lion_mask_paint(p, n):
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    q = mirrored(p)
    r = np.hypot(x, y - 1.335)
    ang = np.arctan2(x, y - 1.335)
    strand = soft(np.abs((ang * 34 + 3 * noise(p, 20, 2)) % 1 - .5) - .10, .08) * np.clip((r - .15) * 14, 0, 1)
    c = gilded(p, n, np.zeros(len(p)), strand * .6)
    for i, (pts, radii) in enumerate(MANE):
        on = soft(chain(p, pts, radii) - .004, .005)
        c = mix(c, c * (.82 if i % 2 else 1.16), on)
        c = mix(c, GOLD_D, soft(chain(p, pts, (.003, .003, .001)) - radii[0] * .0 - (radii[1] - .002), .002) * 0)
    face = soft(mask_face(q) - .004, .006)
    c = mix(c, gilded(p, n, np.zeros(len(p)), np.zeros(len(p))) * 1.08, face * .8)
    c = mix(c, GOLD_D, soft(np.abs(mask_face(q) - .010) - .004, .003) * .7)  # edge of the face
    sun = np.hypot(x, y - 1.470)
    c = mix(c, GOLD_D, soft(np.abs(sun - .034) - .005, .003))
    c = mix(c, GOLD_L, soft(sun - .020, .003))
    for wy in (1.385, 1.362):
        c = mix(c, GOLD_D, soft(np.abs(y - wy - x * .5) - .0035, .002) * soft(x - .030, .008) * soft(-(z - .95), .01))
    c = mix(c, GOLD_D * .65, soft(ell(q, (0, 1.250, 1.050), (.040, .024, .030)), .004))  # nose tip
    c = mix(c, GOLD_D * .6, soft(np.abs(y - 1.198 + x * .15) - .005, .003) * soft(x - .075, .01) * soft(-(z - .95), .01))  # mouth
    e = np.hypot((x - MASK_EYE[0]) / 1.5, y - MASK_EYE[1] - (x - MASK_EYE[0]) * .28)
    front = soft(-(z - .915), .01)
    c = mix(c, rgb(46, 26, 10), soft(e - .025, .003) * front)
    c = mix(c, rgb(255, 176, 40), soft(e - .0165, .002) * front)
    return mix(c, rgb(255, 238, 160), soft(e - .0080, .004) * front)


register("lionmask", lion_mask_field, lion_mask_paint, (-.37, .98, .74), (.37, 1.72, 1.09), .0072, (3000, 800, 220))


# --- the mossy bear's head with antlers ------------------------------------------------------------------------------------------
def stag_paths():
    out = []
    for s in (-1, 1):
        P = lambda x, y, z: (s * x, y, z)
        out += [([P(.080, 1.350, .920), P(.200, 1.500, .860), P(.340, 1.620, .860), P(.420, 1.780, .900), P(.395, 1.960, .960)], (.042, .034, .029, .022, .004)),
                ([P(.150, 1.440, .890), P(.170, 1.570, 1.000), P(.150, 1.690, 1.040)], (.026, .018, .002)),
                ([P(.340, 1.620, .860), P(.490, 1.650, .860), P(.590, 1.780, .880)], (.026, .018, .002)),
                ([P(.420, 1.780, .900), P(.520, 1.860, .860), P(.540, 1.980, .860)], (.020, .014, .002)),
                ([P(.350, 1.640, .860), P(.300, 1.780, .800), P(.230, 1.860, .800)], (.022, .015, .002))]
    return out


STAGS = stag_paths()
VINES = [([(-.42, 1.76, .90), (-.30, 1.62, .94), (-.17, 1.55, .92), (-.08, 1.40, .97)], (.008, .008, .008, .006)),
         ([(.34, 1.62, .88), (.24, 1.53, .93), (.16, 1.40, .93), (.15, 1.22, .99)], (.008, .008, .007, .003)),
         ([(.49, 1.65, .87), (.50, 1.50, .88), (.47, 1.38, .88)], (.006, .006, .003))]
MOSS = [([(np.sin(a) * r, y, z), (np.sin(a) * (r + .045), y - .07, z - .02), (np.sin(a) * (r + .05), y - .16, z - .035)], (.040, .032, .004))
        for y, z, r, count, start in ((1.36, .84, .100, 6, -1.6), (1.27, .80, .165, 8, 0.9), (1.17, .80, .155, 9, 1.2))
        for a in np.linspace(start, -start if start < 0 else 2 * np.pi - start, count)]


def moss_bear(p):
    q = mirrored(p)
    skull = BearBody.head(q) - .010  # over the body's own head
    jaw, nose, eye, fangs = BearBody.mouth(q)
    d = join(.012, skull, jaw - .006)
    d = join(.008, d, nose - .004)
    d = join(.05, d, chain(q, [(0, 1.20, .62), (0, 1.19, .84)], [.215, .165]))  # the neck sinks into the shoulders
    d = join(.015, d, chain(q, [(.020, 1.300, 1.050), (.080, 1.292, 1.055), (.140, 1.262, .990)], [.026, .030, .018]))  # brow
    for pts, radii in MOSS:
        d = join(.014, d, chain(p, pts, radii))
    d = carve(.008, d, ell(q, (.078, 1.236, 1.098), (.028, .020, .030)))
    d = join(.003, d, ell(q, (.076, 1.233, 1.064), (.023, .019, .022)))
    d = carve(.004, d, chain(q, [(0, 1.085, 1.275), (.040, 1.078, 1.230), (.070, 1.092, 1.150)], [.008, .008, .005]))
    return np.minimum(d, fangs - .002)


def moss_bear_paint(p, n):
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    q = mirrored(p)
    brown, dark, light = rgb(98, 66, 42), rgb(52, 34, 22), rgb(146, 108, 70)
    c = strokes(np.tile(brown, (len(p), 1)), p, (0, 1.20, 1.10), 24, .55)
    c = mix(c, light, np.clip((noise(p, 22, 11) - .52) * 4, 0, 1) * .6)
    c = mix(c, dark, soft(y - 1.10, .10) * .6)
    mz = soft(cap(p, (0, 1.135, 1.12), (0, 1.11, 1.29), .105, .085), .04)
    c = mix(c, strokes(np.tile(rgb(152, 112, 72), (len(p), 1)), p, (0, 1.12, 1.35), 30, .2, 4), mz)
    green, greend, greenl = rgb(82, 100, 44), rgb(48, 62, 28), rgb(130, 146, 68)
    moss = np.clip((noise(p, 18, 21) - .44) * 5, 0, 1) * np.clip((y - 1.22) * 9 + (.90 - z) * 6, 0, 1)
    mc = mix(mix(np.tile(green, (len(p), 1)), greend, np.clip((noise(p, 90, 22) - .5) * 5, 0, 1)), greenl, np.clip((noise(p, 120, 23) - .6) * 6, 0, 1))
    for i, (pts, radii) in enumerate(MOSS):
        on = soft(chain(p, pts, radii) - .004, .006)
        c = mix(c, mc * (.8 + .1 * (i % 4)), on * (1.0 if i % 3 else 0.0))
        c = mix(c, c * (.75 if i % 2 else 1.2), on * (0.0 if i % 3 else .8))
    c = mix(c, mc, moss * .92)
    ear = soft(ell(q, (.135, 1.392, .885), (.040, .046, .032)), .006)
    c = mix(c, rgb(84, 52, 34), ear)
    c = mix(c, rgb(28, 19, 14), soft(ell(q, (0, 1.150, 1.305), (.052, .040, .036)), .004))
    c = mix(c, rgb(92, 72, 60), soft(ell(q, (0, 1.180, 1.315), (.028, .010, .018)), .005))
    c = mix(c, rgb(8, 5, 4), soft(ell(q, (.022, 1.142, 1.335), (.013, .011, .020)), .003))
    c = mix(c, rgb(36, 18, 12), soft(chain(q, [(0, 1.118, 1.318), (0, 1.085, 1.285), (.040, 1.076, 1.232), (.070, 1.092, 1.150)], [.006, .010, .010, .006]) - .002, .004))
    teeth = soft(BearBody.mouth(q)[3] - .004, .002)
    c = mix(c, rgb(222, 210, 180), teeth)
    front = soft(-(z - 1.050), .010)
    e = np.hypot((x - .076) / 1.3, y - 1.233)
    c = mix(c, rgb(34, 20, 10), soft(e - .0190, .003) * front)
    c = mix(c, rgb(255, 172, 36), soft(e - .0125, .002) * front)
    c = mix(c, rgb(255, 234, 150), soft(e - .0060, .004) * front)
    c = mix(c, rgb(30, 18, 10), soft(-(y - 1.241 - (x - .076) * .35), .003) * soft(e - .019, .003) * front)
    horn = soft(along(p, STAGS) - .006, .006)
    hc = np.tile(rgb(126, 96, 62), (len(p), 1)) * (.75 + .55 * noise(p * (1, .3, 1), 80, 7))[:, None]
    hc = mix(hc, rgb(206, 186, 146), np.clip((y - 1.72) * 4, 0, 1))
    hc = mix(hc, mc, np.clip((noise(p, 30, 25) - .62) * 6, 0, 1) * soft(y - 1.68, .08))
    c = mix(c, hc, horn)
    return mix(c, greend * 1.2, soft(along(p, VINES) - .004, .004))


register("mossbear", moss_bear, moss_bear_paint, (-.30, .90, .50), (.30, 1.52, 1.36), .0085, (2300, 600, 160),
         lambda lod: [tube(pts, r, (6, 4, 3)[lod]) for i, (pts, r) in enumerate(STAGS) if lod < 2 or i % 5 in (0, 2)] + ([tube(pts, r, 3) for pts, r in VINES] if lod < 1 else []))


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for name in sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ORIGIN:
        make(name)
