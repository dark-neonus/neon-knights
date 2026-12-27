"""Paints the sheet of a hero: python3 hero_paint.py <H|E|N> <out.png>. 2048 x 2048, upper half colour, lower half share of the side's colour.
Cape 1024 x 1024 on the left; on the right face, tabard, damask, engraved plate and four strips: ornament, bright metal, hair, lining. See PARTS in heroes.py."""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

WHO = sys.argv[1]
rng = np.random.default_rng(12)
LOOK = {
    "H": dict(ground=(.60, .60, .62), gold=(.96, .72, .28), damask=(.74, .69, .58), metal=(.56, .60, .67), lining=(.62, .07, .08), hair=(.40, .29, .20), skin=(.80, .57, .44), iris=(.24, .45, .66), lip=(.62, .32, .28), brow=(.24, .16, .10)),
    "E": dict(ground=(.60, .64, .60), gold=(.98, .80, .42), damask=(.86, .87, .78), metal=(.88, .72, .40), lining=(.24, .42, .20), hair=(.90, .80, .56), skin=(.92, .73, .62), iris=(.16, .62, .34), lip=(.78, .33, .34), brow=(.52, .38, .20)),
    "N": dict(ground=(.40, .40, .44), gold=(.86, .60, .26), damask=(.115, .10, .125), metal=(.25, .25, .29), lining=(.52, .02, .04), hair=(.23, .22, .25), skin=(.87, .80, .77), iris=(.72, .10, .06), lip=(.56, .20, .21), brow=(.20, .17, .19)),
}[WHO]


def noise(h, w, cells):
    g = rng.random((max(2, int(cells * h / max(h, w))) + 1, max(2, int(cells * w / max(h, w))) + 1)).astype("f4")
    return np.asarray(Image.fromarray(g).resize((w, h), Image.BICUBIC))


def curl(d, x, y, r, turn, a0, w, fill=255, n=40, turns=1.35):
    """Spiral tendril that ends in a bead."""
    t = np.linspace(0, 1, n)
    a, q = a0 + turn * t * turns * 2 * np.pi, r * (1 - .80 * t)
    # it starts at (x, y) and winds round a centre beside it
    cx, cy = x - r * np.cos(a0), y - r * np.sin(a0)
    p = list(zip(cx + q * np.cos(a), cy + q * np.sin(a)))
    d.line(p, fill=fill, width=max(1, int(w)), joint="curve")
    e = w * .95
    d.ellipse([p[-1][0] - e, p[-1][1] - e, p[-1][0] + e, p[-1][1] + e], fill=fill)


def petal(d, x, y, a, l, w, fill=255):
    t = np.linspace(0, 1, 14)
    s = w * np.sin(np.pi * t ** .75)
    ux, uy = np.cos(a), np.sin(a)
    p = [(x + ux * l * q - uy * k, y + uy * l * q + ux * k) for q, k in zip(t, s)] + [(x + ux * l * q + uy * k, y + uy * l * q - ux * k) for q, k in zip(t[::-1], s[::-1])]
    d.polygon(p, fill=fill)


def thorn(d, x, y, a, l, w, fill=255):
    ux, uy = np.cos(a), np.sin(a)
    d.polygon([(x - uy * w, y + ux * w), (x + ux * l, y + uy * l), (x + uy * w, y - ux * w)], fill=fill)


def leafage(d, x, y, a, s):
    if WHO == "H":
        for k in (-.8, 0, .8): petal(d, x, y, a + k, s * (1 if k == 0 else .72), s * .17)
    elif WHO == "E":
        petal(d, x, y, a, s * 1.25, s * .24); petal(d, x, y, a + .9, s * .8, s * .16); petal(d, x, y, a - .9, s * .8, s * .16)
    else:
        for k in (-1.0, 0, 1.0): thorn(d, x, y, a + k, s * (1.1 if k == 0 else .8), s * .15)


def vine(d, p0, p1, amp, waves, w):
    """Wavy stem from p0 to p1 with a curl and leaves in every bend."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    L = np.linalg.norm(p1 - p0); u = (p1 - p0) / L; v = np.array([-u[1], u[0]])
    t = np.linspace(0, 1, waves * 24 + 1)
    pts = p0 + np.outer(t * L, u) + np.outer(amp * np.sin(t * waves * 2 * np.pi), v)
    d.line([tuple(q) for q in pts], fill=255, width=int(w), joint="curve")
    for i in range(waves * 2):
        s = 1 if i % 2 == 0 else -1
        c = p0 + u * L * (i + .5) / (waves * 2) + v * amp * s
        a = np.arctan2(u[1], u[0])
        q = c - v * s * amp * .15
        curl(d, *q, amp * .62, -s, a - s * np.pi / 2 + np.pi, w * .8)
        leafage(d, *(c + v * s * w), a + s * np.pi / 2 * .9, amp * .55)


def frame(d, x0, y0, x1, y1, w):
    d.rectangle([x0, y0, x1, y1], outline=255, width=int(w))


def lily(d, x, y, s):
    """Fleur-de-lis."""
    petal(d, x, y + s * .30, -np.pi / 2, s * 1.25, s * .20)
    for k in (-1, 1):
        t = np.linspace(0, 1, 20)
        p = [(x + k * s * (.08 + .52 * np.sin(q * 2.4)), y + s * (.25 - .95 * np.sin(q * 1.9) + .55 * q ** 3)) for q in t]
        d.line(p, fill=255, width=int(s * .17), joint="curve")
        petal(d, x + k * s * .05, y + s * .30, np.pi / 2 - k * .55, s * .42, s * .08)
    d.rectangle([x - s * .36, y + s * .20, x + s * .36, y + s * .33], fill=255)
    petal(d, x, y + s * .30, np.pi / 2, s * .55, s * .10)


def bat(d, x, y, s):
    for k in (-1, 1):
        out = [(0, -.05), (.18, -.22), (.42, -.42), (.62, -.60), (.80, -.44), (1.0, .02), (.80, -.10), (.70, .20), (.54, .02), (.42, .34), (.28, .12), (.14, .42), (0, .55)]
        d.polygon([(x + k * s * a, y + s * b) for a, b in out], fill=255)
        for a, b in ((.70, .20), (.42, .34), (.14, .30)): d.line([(x + k * s * .60, y - s * .52), (x + k * s * a, y + s * b)], fill=90, width=max(1, int(s * .022)))
        thorn(d, x + k * s * .09, y - s * .24, -np.pi / 2 + k * .25, s * .24, s * .06)
    d.ellipse([x - s * .13, y - s * .32, x + s * .13, y - s * .04], fill=255)
    d.ellipse([x - s * .11, y - s * .12, x + s * .11, y + s * .45], fill=255)
    for k in (-1, 1): d.ellipse([x + k * s * .055 - s * .028, y - s * .20, x + k * s * .055 + s * .028, y - s * .145], fill=0)


def tree(d, x, y, s):
    """Tree with a round crown of leaves, a crescent of leaves below it."""
    d.polygon([(x - s * .10, y + s * .80), (x - s * .045, y + s * .1), (x + s * .045, y + s * .1), (x + s * .10, y + s * .80)], fill=255)
    for k in (-1, 1):
        for q in (.35, .75, 1.1): d.line([(x, y + s * .72), (x + k * s * .20 * q, y + s * .86), (x + k * s * .42 * q, y + s * (.98 - .10 * q))], fill=255, width=int(s * .05), joint="curve")  # roots
    for i, a in enumerate(np.linspace(-1.45, 1.45, 9)):  # boughs like a fan, leaves on both sides and one at the tip
        l = s * (.92 if i % 2 == 0 else .70); u = np.array([np.sin(a), -np.cos(a)]); o = np.array([x, y + s * (.30 - .25 * np.cos(a))])
        d.line([(x, y + s * .42), tuple(o + u * l * .35), tuple(o + u * l * .85)], fill=255, width=int(s * .035), joint="curve")
        for t in (.42, .62, .82):
            for k in (-1, 1): petal(d, *(o + u * l * t), np.arctan2(u[1], u[0]) + k * .75, s * .20, s * .050)
        petal(d, *(o + u * l * .82), np.arctan2(u[1], u[0]), s * .26, s * .060)
    for a in np.linspace(.35, np.pi - .35, 11): petal(d, x + s * 1.06 * np.cos(a), y + s * (.12 + 1.06 * np.sin(a)), a + (np.pi / 2 if a > np.pi / 2 else -np.pi / 2), s * .24, s * .055)


def lion(d, x, y, s):
    """Crowned cross of the city between two lilies: arms that widen, a ring, rays."""
    for i in range(16): thorn(d, x, y, i * np.pi / 8, s * (.98 if i % 2 else .80), s * .06)
    d.ellipse([x - s * .60, y - s * .60, x + s * .60, y + s * .60], fill=0); d.ellipse([x - s * .60, y - s * .60, x + s * .60, y + s * .60], outline=255, width=int(s * .05))
    for i in range(4):
        a = i * np.pi / 2; u, v = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)]); c = np.array([x, y])
        d.polygon([tuple(c + s * (u * p + v * q)) for p, q in ((.06, .06), (.52, .09), (.86, .26), (.76, 0), (.86, -.26), (.52, -.09), (.06, -.06))], fill=255)
    d.ellipse([x - s * .17, y - s * .17, x + s * .17, y + s * .17], fill=0); d.ellipse([x - s * .13, y - s * .13, x + s * .13, y + s * .13], fill=255)
    y0 = y - s * 1.28  # crown above
    d.polygon([(x - s * .42, y0 + s * .16), (x - s * .50, y0 - s * .26), (x - s * .24, y0 - s * .04), (x, y0 - s * .36), (x + s * .24, y0 - s * .04), (x + s * .50, y0 - s * .26), (x + s * .42, y0 + s * .16)], fill=255)


EMBLEM = {"H": lion, "E": tree, "N": bat}[WHO]
SMALL = {"H": lily, "E": lambda d, x, y, s: [petal(d, x, y + s * .4, -np.pi / 2 + k, s * (1.1 if k == 0 else .8), s * .15) for k in (-.7, 0, .7)], "N": bat}[WHO]


def lit(mask, r, k):
    """Light from above left on a raised mask."""
    h = np.asarray(Image.fromarray(mask).filter(ImageFilter.GaussianBlur(r)), "f4") / 255
    gy, gx = np.gradient(h)
    return 1 + k * r * (gy * .8 + gx * .6)


def fabric(w, h, colour, folds=.10, weave=.05):
    y, x = np.mgrid[0:h, 0:w]
    k = .92 + folds * np.sin(2 * np.pi * (x / w * 5 + .5 * noise(h, w, 5))) + .16 * (noise(h, w, 9) - .5) + weave * (((x // 2 + y // 2) % 3 == 0) - .33) + .10 * (noise(h, w, 260) - .5)
    return np.array(colour)[None, None] * k[..., None]


def embroider(base, tint, m, colour, r=2.2, k=5.5, thread=.13, shadow=.45):
    """Lays the drawing m (0 to 255) on cloth or metal as raised gold with a soft shadow."""
    a = np.asarray(m, "f4")[..., None] / 255
    h, w = m.shape
    y, x = np.mgrid[0:h, 0:w]
    dark = np.asarray(Image.fromarray(m).filter(ImageFilter.GaussianBlur(r * 2.2)).transform((w, h), Image.AFFINE, (1, 0, -r, 0, 1, -r)), "f4")[..., None] / 255
    base = base * (1 - shadow * dark * (1 - a))
    k = lit(m, r, k) * (1 + thread * np.sin((x + y) * 1.7)) * (.92 + .22 * noise(h, w, 30))
    gold = np.clip(np.array(colour) * np.clip(k, .35, 1.9)[..., None], 0, 1.0)
    return base * (1 - a) + gold * a, tint * (1 - a[..., 0])


def sheet(w, h, fn, s=2):
    im = Image.new("L", (w * s, h * s)); fn(ImageDraw.Draw(im), w * s, h * s)
    return np.asarray(im.resize((w, h), Image.LANCZOS))


def small(a, w, h):
    f = lambda c: np.asarray(Image.fromarray((np.clip(c, 0, 1) * 255).astype("u1")).resize((w, h), Image.LANCZOS), "f4") / 255
    return f(a)


OUT, TINT = np.zeros((1024, 2048, 3)), np.zeros((1024, 2048))


def put(x, y, w, h, rgb, tint):
    OUT[y:y + h, x:x + w], TINT[y:y + h, x:x + w] = small(rgb, w, h), small(tint, w, h)


def cape(d, w, h):
    b = w * .085
    for q, t in ((.010, .010), (.024, .004)): frame(d, w * q, -h, w * (1 - q), h * (1 - q * .7), w * t)
    frame(d, b * 1.25, -h, w - b * 1.25, h - b * 1.5, w * .006)
    for x in (b * .72, w - b * .72): vine(d, (x, h * .01), (x, h - b * 2.0), b * .26, 9, w * .0055)
    vine(d, (b * 1.3, h - b * .78), (w - b * 1.3, h - b * .78), b * .34, 7, w * .006)
    for x in (b * .7, w - b * .7): SMALL(d, x, h - b * .8, b * .40)
    EMBLEM(d, w / 2, h * (.27 if WHO == "N" else .37), w * .235)
    for k in (-1, 1):  # great tendrils under the emblem
        for x, y, r, a in ((.06, .66, .085, .2), (.20, .72, .065, -.4), (.13, .80, .050, .5)):
            curl(d, w * (.5 + k * x), h * y, w * r, k, np.pi / 2 + k * a, w * .008); leafage(d, w * (.5 + k * x), h * y, np.pi / 2 - k * .8, w * .05)
    SMALL(d, w / 2, h * .80, w * .055)
    for i in range(4):
        for j in range(3):
            x, y = w * (.19 + .62 * (i / 3)), h * (.09 + .37 * j + (.0 if i in (0, 3) else -.045))
            if abs(x - w / 2) > w * .28 or j == 0: SMALL(d, x, y, w * .020)


def tabard(d, w, h):
    frame(d, w * .035, -h, w * .965, h * .985, w * .03); frame(d, w * .10, -h, w * .90, h * .962, w * .010)
    EMBLEM(d, w / 2, h * .30, w * .30)
    vine(d, (w / 2, h * .53), (w / 2, h * .82), w * .17, 2, w * .022)
    SMALL(d, w / 2, h * .90, w * .12)
    for k in (-1, 1): SMALL(d, w * (.5 + k * .27), h * .08, w * .08)


def damask(d, w, h):
    n = 3; g = w / n
    for j in range(int(h / g / 1.2) + 2):
        for i in range(-1, n + 1):
            x, y = (i + .5 + .5 * (j % 2)) * g, j * g * 1.2
            SMALL(d, x, y, g * .26)
            for k in (-1, 1): d.line([(x, y - g * .62), (x + k * g * .5, y), (x, y + g * .62)], fill=70, width=max(1, int(g * .025)), joint="curve")


def filigree(d, w, h):
    frame(d, w * .015, h * .015, w * .985, h * .985, w * .022); frame(d, w * .06, h * .06, w * .94, h * .94, w * .007)
    for k in (-1, 1):
        for x, y, r, a in ((.05, .80, .17, .0), (.22, .62, .13, -.5), (.08, .52, .12, .6), (.25, .36, .11, .2), (.10, .27, .09, -.2), (.33, .82, .08, .3)):
            curl(d, w * (.5 + k * x), h * y, w * r, k, np.pi / 2 + k * a, w * .012); leafage(d, w * (.5 + k * x), h * y, -np.pi / 2 + k * (a + .5), w * .075)
    d.line([(w / 2, h * .90), (w / 2, h * .16)], fill=255, width=int(w * .012)); SMALL(d, w / 2, h * .15, w * .07)


def band(d, w, h):
    for y in (.06, .94): d.line([(0, h * y), (w, h * y)], fill=255, width=int(h * .09))
    n = 8
    for i in range(n):
        x = (i + .5) * w / n
        d.ellipse([x - h * .17, h * .33, x + h * .17, h * .67], fill=255)
        for a in range(4): leafage(d, x + h * .20 * np.cos(a * np.pi / 2), h * .5 + h * .20 * np.sin(a * np.pi / 2), a * np.pi / 2, h * .17)
        d.polygon([(x + w / n / 2 + a * h, h * .5 + b * h) for a, b in ((0, -.30), (.11, 0), (0, .30), (-.11, 0))], fill=255)


def metal(w, h, colour, brush=.10):
    y, x = np.mgrid[0:h, 0:w]
    k = .90 + brush * (np.repeat(noise(h, w, 200)[:, :1], w, 1) - .5) + .30 * (noise(h, w, 4) - .5) + .10 * np.sin(y / h * 2 * np.pi + 1)
    s = noise(h, w, 90)
    return np.array(colour)[None, None] * (k + .06 * (s > .80) - .08 * (s < .16))[..., None]


def face():
    """Seen from the front: x from -.11 to .11 m, y from 1.585 to 1.805 m."""
    n = 1024; X, Y = np.meshgrid((np.arange(n) + .5) / n * .22 - .11, 1.805 - (np.arange(n) + .5) / n * .22)
    ax = np.abs(X); c = np.ones((n, n, 3)) * np.array(LOOK["skin"])
    g = lambda x, y, sx, sy: np.exp(-((ax - x) / sx) ** 2 - ((Y - y) / sy) ** 2)[..., None]
    mix = lambda c, col, a: c * (1 - np.clip(a, 0, 1)) + np.array(col) * np.clip(a, 0, 1)
    red = {"H": (.74, .40, .31), "E": (.93, .52, .46), "N": (.80, .62, .62)}[WHO]; dark = np.array(LOOK["skin"]) * {"H": (.55, .47, .45), "E": (.70, .55, .52), "N": (.60, .52, .56)}[WHO]
    c = mix(c, red, .45 * g(.048, 1.680, .022, .018) + .35 * g(0, 1.688, .014, .014))
    c = mix(c, dark, (.50 if WHO == "N" else .40) * g(.030, 1.724, .024, .013) + .20 * g(.022, 1.716, .010, .012) * (WHO == "N") + .45 * g(.0155, 1.708, .006, .022) + .35 * g(0, 1.627, .016, .005) + (.38 if WHO == "N" else .28) * g(.064, 1.655, .014, .030))
    c = mix(c, np.minimum(np.array(LOOK["skin"]) * 1.22, 1), .55 * g(0, 1.705, .006, .028) + .45 * g(.050, 1.700, .016, .008) + .30 * g(0, 1.775, .040, .018) + .3 * g(0, 1.612, .012, .008))
    c = c * (1 + .05 * (noise(n, n, 300) - .5) + .07 * (noise(n, n, 40) - .5))[..., None]
    px = lambda x, y: ((x + .11) / .22 * n * 2, (1.805 - y) / .22 * n * 2)
    def layer(fn, blur=0):
        im = Image.new("L", (n * 2, n * 2)); fn(ImageDraw.Draw(im)); im = im.resize((n, n), Image.LANCZOS)
        return np.asarray(im.filter(ImageFilter.GaussianBlur(blur)) if blur else im, "f4")[..., None] / 255
    line = lambda d, pts, w: d.line([px(*p) for p in pts], fill=255, width=int(w / .22 * n * 2), joint="curve")
    S2 = (-1, 1); t = np.linspace(0, 1, 24)
    tilt = {"H": .000, "E": .0045, "N": .0035}[WHO]; tall = {"H": .0062, "E": .0082, "N": .0056}[WHO]; wide = {"H": .0150, "E": .0165, "N": .0155}[WHO]
    ex, ey = .0315, 1.7155
    top = lambda k: [(k * (ex - wide + 2 * wide * q), ey - .0015 + tilt * q + tall * np.sin(np.pi * q ** .85)) for q in t]
    low = lambda k: [(k * (ex - wide + 2 * wide * q), ey - .0015 + tilt * q - tall * .62 * np.sin(np.pi * q ** 1.1)) for q in t]
    eye = layer(lambda d: [d.polygon([px(*p) for p in top(k) + low(k)[::-1]], fill=255) for k in S2])
    def ball(r, fx=0.0, fy=0.0):
        return layer(lambda d: [d.ellipse([*px(k * ex + fx - r, ey + .001 + fy + r), *px(k * ex + fx + r, ey + .001 + fy - r)], fill=255) for k in S2])
    white = np.ones((n, n, 3)) * ((.93, .91, .88) if WHO != "N" else (.86, .72, .70))
    r = .0068 if WHO == "E" else .0060
    iris = np.array(LOOK["iris"])
    white = mix(white, iris * .25, ball(r * 1.06)); white = mix(white, iris * 1.05, ball(r * .84)); white = mix(white, np.minimum(iris * 1.7 + .1, 1), ball(r * .62, 0, -.0012) * .7); white = mix(white, (.02, .02, .02), ball(r * .42)); white = mix(white, (1, 1, 1), ball(r * .22, -.0019, .0021))
    white = mix(white, (.18, .12, .12), layer(lambda d: [line(d, top(k), .0036) for k in S2], 5) * .8)  # shadow of the lid
    c = mix(c, white, eye)
    c = mix(c, (.07, .045, .04), layer(lambda d: [line(d, top(k), .0021) for k in S2], .7)); c = mix(c, dark * .7, layer(lambda d: [line(d, low(k), .0009) for k in S2], 1) * .8)
    if WHO == "E":  # long lashes and a green shadow on the lids
        c = mix(c, (.07, .045, .04), layer(lambda d: [line(d, [(k * (ex + wide * .9), ey + tilt), (k * (ex + wide * 1.22), ey + tilt + .0045)], .0016) for k in S2], .6)); c = mix(c, (.45, .55, .30), .35 * g(.034, 1.7275, .016, .0045))
        c = mix(c, LOOK["gold"], layer(lambda d: [line(d, [(k * (.040 + .022 * q), 1.700 - .012 * q - .010 * np.sin(q * 3)) for q in t], .0012) for k in S2] + [d.ellipse([*px(k * x - .0011, y + .0011), *px(k * x + .0011, y - .0011)], fill=255) for k in S2 for x, y in ((.046, 1.6885), (.054, 1.684))], .5))  # golden marks on the cheeks
    c = mix(c, dark, layer(lambda d: [line(d, [(x, y + .0040) for x, y in top(k)], .0012) for k in S2], 1.5) * .75)
    def brows(d):
        q = np.random.default_rng(3)
        arch = {"H": (.0010, .0100, .0050), "E": (.0110, .0040, .0018), "N": (.0095, .0060, .0028)}[WHO]  # rise, thickness, end
        for k in S2:
            for _ in range(170):
                u = q.random(); x = .012 + .040 * u; y = 1.7365 + arch[0] * u + .004 * np.sin(np.pi * u) + (q.random() - .5) * (arch[1] * (1 - u) + arch[2] * u) * .8
                line(d, [(k * x, y), (k * (x + .0055), y + .0022 - .0035 * u)], .0008)
    c = mix(c, LOOK["brow"], layer(brows, .6) * .92)
    m = 1.6410  # mouth
    up = lambda q: m + .0008 + .0044 * np.sin(np.pi * q) * (1 - .30 * np.exp(-((q - .5) / .09) ** 2)); dn = lambda q: m - (.0066 if WHO == "E" else .0050) * np.sin(np.pi * q)
    hw = .0185 if WHO == "E" else .0225
    lips = layer(lambda d: d.polygon([px(-hw + 2 * hw * q, up(q)) for q in t] + [px(-hw + 2 * hw * q, dn(q)) for q in t[::-1]], fill=255), 1.5)
    c = mix(c, LOOK["lip"], lips * .85); c = mix(c, np.minimum(np.array(LOOK["lip"]) * 1.5, 1), lips * .5 * g(.004, 1.6365, .010, .0018))
    c = mix(c, np.array(LOOK["lip"]) * .30, layer(lambda d: line(d, [(-hw * 1.05 + 2.1 * hw * q, m + (.0016 if WHO == "E" else -.0004) * (2 * q - 1) ** 2) for q in t], .0012), .8))
    c = mix(c, dark * .5, layer(lambda d: [d.ellipse([*px(k * .0062 - .0026, 1.6765), *px(k * .0062 + .0026, 1.6735)], fill=255) for k in S2], 2) * .8)
    if WHO == "H":  # folds of age
        c = mix(c, dark * .8, layer(lambda d: [line(d, [(k * (.015 + .017 * q ** .8), 1.678 - .036 * q) for q in t], .0014) for k in S2] + [line(d, [(k * .0045, 1.735), (k * .0060, 1.748)], .0012) for k in S2] + [line(d, [(x * .036, y + .002 * np.cos(x * 2.2)) for x in np.linspace(-1, 1, 14)], .0010) for y in (1.764, 1.774)] + [line(d, [(k * .050, 1.716 + a), (k * .060, 1.717 + 2.2 * a)], .0009) for k in S2 for a in (-.003, .001, .005)], 1.8) * .60)
    if WHO == "H":  # beard on the skin under the tufts, and a scar
        b = np.clip((1.668 - Y) / .012, 0, 1) * np.clip((ax - .020 + np.clip(1.632 - Y, 0, 1) * 6) / .008, 0, 1) + np.exp(-((Y - 1.6535) / .0050) ** 2) * (ax < .030)
        c = mix(c, np.array(LOOK["hair"]) * .8, (np.clip(b, 0, 1) * (.75 + .5 * (noise(n, n, 400) - .5)))[..., None] * (1 - lips))
        c = mix(c, (.88, .62, .55), layer(lambda d: line(d, [(-.047, 1.752), (-.042, 1.732), (-.044, 1.700)], .0013), 1) * .8)
    return c


g = LOOK["gold"]
cloth_ = np.array(LOOK["ground"])
rgb, tint = embroider(fabric(1024, 1448, cloth_), np.ones((1448, 1024)), sheet(1024, 1448, cape), g)
if WHO == "N":  # Dracula's cape: black, the side's colour only in the band and behind the bat
    y, x = np.mgrid[0:1448, 0:1024] / 1024
    on = np.clip((np.maximum(np.abs(x - .5) - .385, y - 1.30)) / .006, 0, 1); disc = np.clip((.262 - np.hypot(x - .5, y - .40)) / .005, 0, 1); on = np.maximum(on, disc)
    black = (tint * (1 - on))[..., None]; rgb = rgb * (1 - black * (1 - np.array([.42, .36, .44]))); tint = tint * on
put(0, 0, 1024, 1024, rgb, tint)
c = face(); put(1024, 0, 512, 512, c, np.zeros(c.shape[:2]))
rgb, tint = embroider(fabric(512, 1536, LOOK["ground"], .04), np.ones((1536, 512)), sheet(512, 1536, tabard), g)
put(1536, 0, 256, 512, rgb, tint)
rgb, tint = embroider(fabric(512, 1024, LOOK["damask"], .04), np.zeros((1024, 512)), sheet(512, 1024, damask), np.array(LOOK["damask"]) * {"H": 1.22, "E": 1.10, "N": 2.1}[WHO] + {"H": 0, "E": 0, "N": (.05, .0, .01)}[WHO], thread=.05, shadow=.35)
put(1792, 0, 256, 512, rgb, tint)
rgb, tint = embroider(metal(1024, 1024, LOOK["metal"]), np.zeros((1024, 1024)), sheet(1024, 1024, filigree), np.array(g) * (1 if WHO != "E" else .78), r=3, thread=.03, shadow=.6)
put(1024, 512, 512, 512, rgb, tint)
rgb, tint = embroider(metal(1024, 256, np.array(g) * .42), np.zeros((256, 1024)), sheet(1024, 256, band), g, r=3, thread=.03, shadow=.5)
put(1536, 512, 512, 128, rgb, tint)
put(1536, 640, 512, 128, metal(1024, 256, np.array(g) * 1.02, .2), np.zeros((256, 1024)))
y, x = np.mgrid[0:256, 0:1024]
hair = np.repeat(noise(256, 1024, 230)[:1], 256, 0) * .32 + np.repeat(noise(256, 1024, 120)[:1], 256, 0) * .36 + .12 * noise(256, 1024, 60)
put(1536, 768, 512, 128, np.array(LOOK["hair"])[None, None] * (.60 + hair)[..., None], np.zeros((256, 1024)))
rgb, tint = embroider(fabric(1024, 256, LOOK["lining"], .12), np.zeros((256, 1024)), sheet(1024, 256, lambda d, w, h: [SMALL(d, (i + .5) * w / 9, h * (.3 if i % 2 else .7), h * .10) for i in range(9)]), np.array(LOOK["lining"]) * 1.5, shadow=.2)
put(1536, 896, 512, 128, rgb, tint)
Image.fromarray((np.clip(np.vstack([OUT, np.repeat(TINT[..., None], 3, 2)]), 0, 1) * 255).astype("u1")).save(sys.argv[2])
