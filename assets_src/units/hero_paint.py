"""Paints the sheet of a hero: python3 hero_paint.py <H|E|N> <out.png>. 2048 x 2048, upper half colour, lower half share of the side's colour.
Cape 1024 x 1024 on the left; on the right face (hero_face.py), tabard, damask, engraved plate and four strips: ornament, bright metal, hair, lining. See PARTS in heroes.py."""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import hero_face

WHO = sys.argv[1]
rng = np.random.default_rng(12)
LOOK = {
    "H": dict(ground=(.66, .045, .05), gold=(.90, .66, .27), damask=(.30, .030, .045), metal=(.74, .73, .71), lining=(.36, .03, .04), gem1=(.80, .03, .05), plain=(.30, .19, .11), hair=(.56, .42, .25),),
    "E": dict(ground=(.030, .27, .30), gold=(.86, .64, .30), damask=(.035, .29, .32), metal=(.10, .23, .15), lining=(.02, .13, .15), gem1=(1.0, .45, .08), plain=(.16, .36, .14), hair=(.80, .82, .85),),
    "N": dict(ground=(.060, .056, .064), gold=(.88, .64, .26), damask=(.060, .056, .066), metal=(.070, .064, .074), lining=(.60, .055, .045), gem1=(.85, .02, .03), plain=(.90, .89, .86), hair=(.065, .060, .072),),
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


def stroke(d, pts, w0, w1=None):
    """Limb that tapers along a smooth line."""
    pts = np.array(pts, float); t = np.linspace(0, len(pts) - 1, 60); k = np.arange(len(pts))
    q = np.stack([np.interp(t, k, pts[:, i]) for i in (0, 1)], 1)
    for _ in range(6): q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
    for (x, y), r in zip(q, np.linspace(w0, w0 if w1 is None else w1, 60)): d.ellipse([x - r, y - r, x + r, y + r], fill=255)
    return q


def beast(d, x, y, s):
    """Our own winged lion, standing with a raised sword."""
    P = lambda *a: [(x + s * u, y + s * v) for u, v in a]
    stroke(d, P((.10, .48), (.16, .18), (.02, -.10), (-.10, -.34)), s * .17, s * .12)  # trunk
    stroke(d, P((-.10, -.34), (-.16, -.50), (-.12, -.62)), s * .13, s * .11)  # neck
    for i in range(9): petal(d, x + s * (-.04 + .010 * i), y + s * (-.66 + .055 * i), .35 + .10 * i, s * .24, s * .045)  # mane
    stroke(d, P((-.12, -.62), (-.24, -.62), (-.36, -.57)), s * .10, s * .045)
    stroke(d, P((-.20, -.52), (-.34, -.49)), s * .035, s * .020); thorn(d, x - s * .06, y - s * .68, -1.9, s * .14, s * .04)
    for p in (((-.04, -.22), (-.26, -.20), (-.42, -.34)), ((.0, -.06), (-.24, .02), (-.38, -.06)), ((.12, .46), (-.10, .48), (-.10, .74), (-.24, .82)), ((.18, .44), (.32, .62), (.24, .84), (.10, .90))):
        q = stroke(d, P(*p), s * .075, s * .042)
        for k in (-.5, 0, .5): thorn(d, *q[-1], np.arctan2(*(q[-1] - q[-9])[::-1]) + k, s * .11, s * .022)
    q = stroke(d, P((.22, .44), (.46, .40), (.52, .12), (.36, .0), (.44, -.16)), s * .035, s * .025); leafage(d, *q[-1], -1.0, s * .20)
    for i in range(6): petal(d, x + s * .06, y - s * .16, -.95 + .24 * i, s * (.66 - .06 * i), s * .060)  # wing
    d.line(P((-.42, -.34), (-.42, -1.0)), fill=255, width=int(s * .055)); d.line(P((-.54, -.42), (-.30, -.42)), fill=255, width=int(s * .05)); thorn(d, x - s * .42, y - s * .98, -np.pi / 2, s * .12, s * .035)


def weave(d, x0, y0, x1, y1, n, w):
    """Woven border: slanting bands that pass over and under."""
    g, w = (y1 - y0) / n, int(w)
    for i in range(int((x1 - x0) / g + .01)):
        for j in range(n):
            x, y = x0 + i * g, y0 + j * g
            a, b = [((0, 0), (1, 1)), ((0, 1), (1, 0))][:: 1 if (i + j) % 2 else -1]
            at = lambda q: (x + g * (a[0][0] + (a[1][0] - a[0][0]) * q), y + g * (a[0][1] + (a[1][1] - a[0][1]) * q))
            un = lambda q: (x + g * (b[0][0] + (b[1][0] - b[0][0]) * q), y + g * (b[0][1] + (b[1][1] - b[0][1]) * q))
            d.line([at(0), at(1)], fill=255, width=w); d.line([un(0), un(.30)], fill=255, width=w); d.line([un(.70), un(1)], fill=255, width=w)


def cape(d, w, h):
    if WHO == "H":
        frame(d, w * .012, -h, w * .988, h * .990, w * .010); frame(d, w * .050, -h, w * .950, h * .972, w * .005)
        beast(d, w * .5, h * .44, w * .30)
        for y in (.780, .955): d.line([(w * .05, h * y), (w * .95, h * y)], fill=255, width=int(w * .009))
        weave(d, w * .055, h * .787, w * .95, h * .948, 5, w * .010)
    elif WHO == "E":  # hem of the gown
        for y in (.905, .985): d.line([(0, h * y), (w, h * y)], fill=255, width=int(w * .005))
        for i in range(4): vine(d, (w * i / 4, h * .945), (w * (i + 1) / 4, h * .945), h * .018, 3, w * .004)
        for i in range(12): leafage(d, w * (i + .5) / 12, h * .895, -np.pi / 2, w * .030)
    else:
        frame(d, w * .010, -h, w * .990, h * .992, w * .006)


def tabard(d, w, h):
    if WHO == "H":  # front of the tunic: golden edge, clasps
        for x in (.10, .90): d.line([(w * x, 0), (w * x, h)], fill=255, width=int(w * .10))
        for i in range(6):
            y = h * (.08 + .15 * i); d.line([(w * .22, y), (w * .78, y)], fill=255, width=int(w * .05)); [petal(d, w * (.5 - k * .24), y, np.pi / 2 - k * np.pi / 2, w * .30, w * .07) for k in (-1, 1)]
        d.line([(0, h * .97), (w, h * .97)], fill=255, width=int(w * .12))
    elif WHO == "E":
        frame(d, w * .03, -h, w * .97, h * .99, w * .02)
        vine(d, (w / 2, h * .70), (w / 2, h * .96), w * .14, 3, w * .018)
    else:  # waistcoat: two golden bands and scrolls beside them
        for k in (-1, 1):
            d.line([(w * (.5 + k * .075), 0), (w * (.5 + k * .075), h)], fill=255, width=int(w * .085))
            for i in range(5):
                y = h * (.08 + .20 * i)
                curl(d, w * (.5 + k * .20), y, w * .13, k, np.pi / 2, w * .028); curl(d, w * (.5 + k * .20), y + h * .10, w * .10, -k, -np.pi / 2, w * .024); thorn(d, w * (.5 + k * .30), y + h * .04, np.pi / 2 - k * 1.2, w * .16, w * .03)


def damask(d, w, h):
    if WHO == "H":
        for y, t in ((.80, .014), (.955, .022)): d.line([(0, h * y), (w, h * y)], fill=255, width=int(h * t))
        for i in range(4): x = w * (i + .5) / 4; d.ellipse([x - w * .035, h * .877 - w * .035, x + w * .035, h * .877 + w * .035], fill=255)
    elif WHO == "E":
        for i in range(3): vine(d, (w * (i + .5) / 3, 0), (w * (i + .5) / 3, h), w * .05, 6, w * .008)


def filigree(d, w, h):
    if WHO == "H":  # breastplate: collar in a V, the beast below it
        frame(d, w * .012, h * .012, w * .988, h * .988, w * .022)
        for k in (-1, 1): d.line([(w * (.5 + k * .40), 0), (w * .5, h * .30)], fill=255, width=int(w * .055)); d.line([(w * (.5 + k * .47), 0), (w * .5, h * .38)], fill=255, width=int(w * .010))
        beast(d, w * .5, h * .64, w * .19)
        for k in (-1, 1): curl(d, w * (.5 + k * .27), h * .62, w * .09, k, np.pi / 2, w * .014); leafage(d, w * (.5 + k * .30), h * .74, np.pi / 2, w * .09); curl(d, w * (.5 + k * .33), h * .42, w * .07, -k, np.pi / 2, w * .012)
        return
    if WHO == "N":  # one skirt of the waistcoat: broad golden edge, scrolls inside
        frame(d, w * .05, -h * .2, w * .95, h * .95, w * .12)
        for i in range(3): curl(d, w * .62, h * (.16 + .26 * i), w * .17, 1, np.pi / 2, w * .04); curl(d, w * .40, h * (.28 + .26 * i), w * .13, -1, -np.pi / 2, w * .035)
        return
    frame(d, w * .015, h * .015, w * .985, h * .985, w * .026)
    for k in (-1, 1):
        for x, y, r, a in ((.05, .80, .17, .0), (.22, .62, .13, -.5), (.08, .52, .12, .6), (.25, .36, .11, .2), (.10, .27, .09, -.2), (.33, .82, .08, .3)):
            curl(d, w * (.5 + k * x), h * y, w * r, k, np.pi / 2 + k * a, w * .016); leafage(d, w * (.5 + k * x), h * y, -np.pi / 2 + k * (a + .5), w * .085)
    d.line([(w / 2, h * .90), (w / 2, h * .16)], fill=255, width=int(w * .016))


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


g = np.array(LOOK["gold"])


def silk(w, h, colour, n, deep, shine):
    """Hanging cloth with n long folds, dark in the valleys."""
    y, x = np.mgrid[0:h, 0:w]
    f = np.sin(2 * np.pi * (x / w * n + .22 * noise(h, w, 3) * (y / h)) + .6 * np.sin(x / w * 2 * np.pi * 3))
    k = 1 + deep * f + shine * np.clip(f, 0, 1) ** 6 + .10 * (noise(h, w, 240) - .5) + .14 * (noise(h, w, 7) - .5)
    return np.array(colour)[None, None] * k[..., None] + (shine * .10 * np.clip(f, 0, 1) ** 8)[..., None]


zero = lambda w, h: np.zeros((h, w))
rgb = silk(1024, 1448, LOOK["ground"], 12 if WHO == "E" else 7, .30 if WHO == "E" else .20, .40 if WHO == "E" else .15)
y, x = np.mgrid[0:1448, 0:1024]
u, v = np.abs(x / 1024 - .5), y / 1448
edge = (WHO != "E") * (((u > .463) & (u < .484) & (WHO == "H")) | ((v > .977) & (v < .988)) | ((u > .474) & (u < .484))) * 1.0  # the side's colour: a narrow band along the edge
rgb = rgb * (1 - edge[..., None]) + .55 * edge[..., None]
rgb, tint = embroider(rgb, edge, sheet(1024, 1448, cape), g)
put(0, 0, 1024, 1024, rgb, tint)
c = hero_face.paint(WHO, LOOK["hair"]); put(1024, 0, 512, 512, c, np.zeros(c.shape[:2]))
rgb, tint = embroider(silk(512, 1536, (.84, .74, .44) if WHO == "E" else LOOK["damask"], 3, .22 if WHO == "E" else .06, .2 if WHO == "E" else 0), zero(512, 1536), sheet(512, 1536, tabard), g)
put(1536, 0, 256, 512, rgb, tint)
base = fabric(512, 1024, LOOK["damask"], .10)
if WHO == "H":  # dark figures in the velvet
    base = base * (1 - .55 * sheet(512, 1024, lambda d, w, h: [lily(d, w * (i + .5 + .5 * (j % 2)) / 3, h * (.06 + .12 * j), w * .07) for j in range(6) for i in range(3)])[..., None] / 255.)
rgb, tint = embroider(base, zero(512, 1024), sheet(512, 1024, damask), g if WHO == "H" else np.array(LOOK["damask"]) * 1.6)
put(1792, 0, 256, 512, rgb, tint)
rgb, tint = embroider(metal(1024, 1024, LOOK["metal"]), zero(1024, 1024), sheet(1024, 1024, filigree), g, r=3, thread=.03, shadow=.6)
put(1024, 512, 512, 512, rgb, tint)
woven = lambda d, w, h: ([d.line([(0, h * q), (w, h * q)], fill=255, width=int(h * .09)) for q in (.06, .94)], weave(d, 0, h * .14, w, h * .86, 3, h * .075))
rgb, tint = embroider(metal(1024, 256, g * .42), zero(1024, 256), sheet(1024, 256, woven if WHO == "H" else band), g, r=3, thread=.03, shadow=.5)
put(1536, 512, 512, 128, rgb, tint)
put(1536, 640, 512, 128, metal(1024, 256, g * 1.02, .2), zero(1024, 256))
hair = np.repeat(noise(256, 1024, 230)[:1], 256, 0) * .32 + np.repeat(noise(256, 1024, 120)[:1], 256, 0) * .36 + .12 * noise(256, 1024, 60)
put(1536, 768, 384, 128, np.array(LOOK["hair"])[None, None] * ((.55 + .95 * hair) if WHO == "E" else .68 + .85 * hair)[..., None], zero(1024, 256))
for x, y, c, k in ((1920, 768, LOOK["gem1"], 0), (1984, 768, {"H": (.05, .05, .05), "E": (.20, .66, .95), "N": (.03, .028, .032)}[WHO], 0), (1920, 832, (.5, .5, .5), 1), (1984, 832, LOOK["plain"], 0)):
    put(x, y, 64, 64, np.ones((64, 64, 3)) * np.array(c) * (.88 + .24 * noise(64, 64, 6))[..., None], np.full((64, 64), float(k)))
swirl = lambda d, w, h: [curl(d, (i + .5 * (j % 2)) * w / 14, (j + .5) * h / 4, h * .13, 1 if (i + j) % 2 else -1, i * 1.3 + j, h * .028) for i in range(15) for j in range(4)]
rgb, tint = embroider(fabric(1024, 256, LOOK["lining"], .12), zero(1024, 256), sheet(1024, 256, swirl), np.array(LOOK["lining"]) * 1.25, r=1.6, shadow=.35)
put(1536, 896, 512, 128, rgb, tint)
Image.fromarray((np.clip(np.vstack([OUT, np.repeat(TINT[..., None], 3, 2)]), 0, 1) * 255).astype("u1")).save(sys.argv[2])
