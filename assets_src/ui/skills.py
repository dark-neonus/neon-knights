"""Paints the pictures of the hero's skills: metal, fire and light on dark smoke. python3 assets_src/ui/skills.py"""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
N = 768; OUT = 256
rng = np.random.default_rng(4)
DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "game", "ui", "art", "skills")
HUE = {"war": (232, 60, 34), "storm": (255, 140, 40), "spirit": (70, 190, 235), "shadow": (150, 60, 220)}
STEEL, GOLD, BONE = (205, 214, 226), (240, 190, 92), (240, 232, 214)
P = lambda x, y: (x * N, y * N)

def noise(cells, seed):
    r = np.random.default_rng(seed); a = np.zeros((N, N)); k = 1.0
    for o in range(5):
        n = min(cells * 2 ** o, 256); im = Image.fromarray((r.random((n, n)) * 255).astype("uint8")).resize((N, N), Image.BICUBIC)
        a += np.asarray(im) / 255 * k; k *= .55
    return (a - a.min()) / (a.max() - a.min())

def blur(a, r): return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(r * N / 256))) / 255.

class Pic:
    def __init__(s, branch, seed):
        c = np.array(HUE[branch]) / 255; y, x = np.mgrid[0:N, 0:N] / N
        r = np.hypot(x - .5, y - .5); smoke = noise(4, seed)
        s.a = c * (.05 + .55 * np.clip(1 - r * 1.55, 0, 1)[..., None] ** 1.6 * (.35 + .9 * smoke[..., None])) + .02
        s.x, s.y, s.c, s.seed = x, y, c, seed
        a = np.arctan2(y - .5, x - .5); rays = np.clip(np.sin(a * 9 + seed) * .5 + np.sin(a * 17 + seed * 2) * .35 + .1, 0, 1) * np.clip(1 - r * 1.9, 0, 1) * smoke
        s.a += (c * .9 + .08) * rays[..., None] * .55
        wisp = np.clip(1 - np.abs(noise(3, seed + 40) - .5) * 14, 0, 1) * np.clip(r * 2.2 - .35, 0, 1); s.a += c * wisp[..., None] * .30
    def mask(s, f):
        im = Image.new("L", (N, N)); f(ImageDraw.Draw(im)); return np.asarray(im.filter(ImageFilter.GaussianBlur(1))) / 255.
    def solid(s, f, colour, deep=5, rough=.12):
        """Embossed body lit from the upper left, with a shadow under it."""
        m = s.mask(f) if callable(f) else f
        sh = np.roll(blur(m, 5), (N // 45, N // 60), (0, 1)); s.a *= (1 - .75 * sh)[..., None]
        h = blur(m, deep) * .7 + blur(m, deep * .35) * .3
        gy, gx = np.gradient(h * N / 256 * deep * 1.5); l = np.sqrt(gx ** 2 + gy ** 2 + .16)
        lit = np.clip((-gx * -.55 * -1 - gy * .0 + 0) / l, -1, 1) * 0 + (gx * .55 + gy * .72 + .4 * .42) / l
        shine = np.clip(lit, 0, 1) ** 14
        grain = 1 - rough + 2 * rough * noise(24, s.seed + 9)
        body = np.array(colour)[None, None] / 255 * (np.clip(.30 + .72 * lit, .06, 1.2) * grain)[..., None] + (shine * .75)[..., None]
        edge = np.clip(m - blur(m, 1.6), 0, 1)[..., None] * .5
        s.a = s.a * (1 - m[..., None]) + (body + edge * s.c) * m[..., None]
    def light(s, f, colour, wide=9, power=1.):
        """Something that glows by itself."""
        m = s.mask(f) if callable(f) else f; c = np.array(colour) / 255
        s.a += c * (blur(m, wide) * 1.1 + blur(m, wide * 2.6) * .8)[..., None] * power
        s.a += (c * .7 + .45) * (blur(m, 1.2) ** 1.3)[..., None] * power
    def flame(s, cx, cy, w, h, colour, seed=1):
        n = noise(7, s.seed * 7 + seed); v = (cy - s.y) / h
        u = (s.x - cx + (n - .5) * .22 * np.clip(v, 0, 1)) / (w * np.clip(1.05 - v, 0, 2) ** .8 * np.clip(v * 6 + .35, 0, 1) ** .5 + 1e-4)
        k = np.clip(1 - np.abs(u), 0, 1) * (v > -.08) * np.clip((1.02 - v) * 3, 0, 1) * np.clip(1.5 - n * v * 1.7, 0, 1)
        c = np.array(colour) / 255
        s.a = s.a * (1 - np.clip(k * 1.4, 0, .9))[..., None] + c * (k ** .7 * 1.25)[..., None] + np.array([1, .85, .55]) * (np.clip(k - .45, 0, 1) * 1.5)[..., None] + c * blur(k, 16)[..., None] * .7
    def sparks(s, n, colour, box=(.1, .1, .9, .9), size=1.):
        def f(d):
            for _ in range(n):
                x, y = rng.uniform(box[0], box[2]), rng.uniform(box[1], box[3]); r = rng.uniform(.002, .007) * size
                d.ellipse((*P(x - r, y - r), *P(x + r, y + r)), fill=255)
        s.light(f, colour, 3)
    def save(s, name):
        r = np.hypot(s.x - .5, s.y - .5); a = s.a * (1 - np.clip(r - .42, 0, .3) * 2.4)[..., None]
        a = 1 - np.exp(-a * 1.55); a = np.clip(a, 0, 1) ** .95
        Image.fromarray((a * 255).astype("uint8")).resize((OUT, OUT), Image.LANCZOS).save(os.path.join(DIR, name + ".png"))

def turn(pts, cx, cy, deg, k=1.):
    a = math.radians(deg); return [P(cx + (x * math.cos(a) - y * math.sin(a)) * k, cy + (x * math.sin(a) + y * math.cos(a)) * k) for x, y in pts]
def sword(p, cx=.5, cy=.5, deg=0, k=1., blade=STEEL):
    p.solid(lambda d: d.polygon(turn([(0, -.42), (.05, -.34), (.045, .16), (-.045, .16), (-.05, -.34)], cx, cy, deg, k), fill=255), blade, 4)
    p.solid(lambda d: d.polygon(turn([(-.008, -.34), (.008, -.34), (.008, .14), (-.008, .14)], cx, cy, deg, k), fill=255), tuple(int(v * .6) for v in blade), 2)
    p.solid(lambda d: d.polygon(turn([(-.16, .13), (.16, .13), (.18, .18), (.03, .2), (-.03, .2), (-.18, .18)], cx, cy, deg, k), fill=255), GOLD, 4)
    p.solid(lambda d: d.polygon(turn([(-.022, .19), (.022, .19), (.022, .34), (-.022, .34)], cx, cy, deg, k), fill=255), (120, 62, 34), 3)
    def pommel(d): (x, y), = turn([(0, .37)], cx, cy, deg, k); r = .04 * k * N; d.ellipse((x - r, y - r, x + r, y + r), fill=255)
    p.solid(pommel, GOLD, 4)
def arc(d, cx, cy, r, a, b, w0, w1=0.):
    o, i = [], []
    for t in np.linspace(0, 1, 60):
        g = math.radians(a + (b - a) * t); w = (w0 + (w1 - w0) * t) * math.sin(math.pi * min(1, t * 1.15 + .02)) ** .6 if t < .87 else (w0 + (w1 - w0) * t) * (1 - t) / .13 * .8
        o.append(P(cx + math.cos(g) * (r + w), cy + math.sin(g) * (r + w))); i.append(P(cx + math.cos(g) * (r - w), cy + math.sin(g) * (r - w)))
    d.polygon(o + i[::-1], fill=255)
def bolt(d, a, b, w, seed, forks=3):
    r = np.random.default_rng(seed); n = 9; q = []
    for i in range(n + 1):
        t = i / n; o = r.uniform(-.06, .06) * (0 < i < n); dx, dy = b[0] - a[0], b[1] - a[1]; l = math.hypot(dx, dy)
        q.append((a[0] + dx * t - dy / l * o, a[1] + dy * t + dx / l * o))
    for i in range(n): d.line([P(*q[i]), P(*q[i + 1])], fill=255, width=max(1, int(w * N * (1 - .5 * i / n))))
    for _ in range(forks):
        i = r.integers(2, n - 1); g = math.atan2(b[1] - a[1], b[0] - a[0]) + r.choice([-1, 1]) * r.uniform(.5, .9); c = q[i]
        for _ in range(3): e = (c[0] + math.cos(g) * .06, c[1] + math.sin(g) * .06); d.line([P(*c), P(*e)], fill=255, width=max(1, int(w * N * .4))); c = e; g += r.uniform(-.6, .6)
def shape(d, pts, cx=.5, cy=.5, k=1.): d.polygon([P(cx + x * k, cy + y * k) for x, y in pts], fill=255)
def both(pts): return pts + [(-x, y) for x, y in pts[::-1]]
def ball(d, x, y, r): d.ellipse((*P(x - r, y - r), *P(x + r, y + r)), fill=255)

def steel(p): p.light(lambda d: [d.line([P(.5, .5), P(.5 + math.cos(a) * .47, .5 + math.sin(a) * .47)], fill=255, width=4) for a in np.linspace(0, 6.28, 19)], HUE["war"], 5, .7); sword(p, .5, .5, 38, 1.08); p.light(lambda d: [shape(d, [(0, -.12), (.012, 0), (0, .12), (-.012, 0)], .745, .19), shape(d, [(-.12, 0), (0, .012), (.12, 0), (0, -.012)], .745, .19)], (255, 240, 210), 5)
def whirl(p):
    for i in range(3): p.light(lambda d: arc(d, .5, .5, .36 - i * .07, 20 + i * 125, 200 + i * 125, .035), HUE["war"], 8, .9)
    for i in range(3): sword(p, .5 + math.sin(i * 2.094) * .15, .5 - math.cos(i * 2.094) * .15, i * 120 + 20, .56)
    p.sparks(30, (255, 170, 90))
def thirst(p):
    p.solid(lambda d: shape(d, both([(0, -.38), (.08, -.2), (.2, .02), (.22, .16), (.14, .3), (0, .35)]), .5, .5), (190, 14, 14), 14, .05)
    p.light(lambda d: arc(d, .5, .6, .16, 100, 190, .012), (255, 170, 160), 3, .8)
    for s in (-1, 1): p.solid(lambda d: shape(d, [(s * .30, -.40), (s * .13, -.40), (s * .17, -.12), (s * .24, .04), (s * .29, -.14)], .5, .5), BONE, 6)
def earth(p):
    def crack(d):
        r = np.random.default_rng(8)
        for a in np.linspace(0.1, 6.3, 10): bolt(d, (.5, .74), (.5 + math.cos(a) * .46, .74 + math.sin(a) * .22), .014, int(a * 100), 1)
    p.light(crack, (255, 120, 40), 7)
    p.solid(lambda d: d.polygon(turn([(-.025, -.05), (.025, -.05), (.025, .46), (-.025, .46)], .52, .42, 205), fill=255), (130, 76, 40), 4)
    p.solid(lambda d: d.polygon(turn([(-.23, -.11), (-.19, -.14), (.19, -.14), (.23, -.11), (.23, .09), (.19, .12), (-.19, .12), (-.23, .09)], .5, .5, 25), fill=255), STEEL, 8)
    for x in (-.14, .14): p.solid(lambda d: d.polygon(turn([(x - .025, -.15), (x + .025, -.15), (x + .025, .13), (x - .025, .13)], .5, .5, 25), fill=255), GOLD, 4)
    p.sparks(40, (255, 170, 80), (.1, .45, .9, .8), 1.4)
def execute(p):
    skull(p, .5, .46, 1.); p.light(lambda d: arc(d, .16, .86, .72, -72, -12, .03), (255, 60, 40), 8)
def skull(p, cx, cy, k, eyes=(255, 60, 30)):
    p.solid(lambda d: (d.ellipse((*P(cx - .25 * k, cy - .3 * k), *P(cx + .25 * k, cy + .16 * k)), fill=255), shape(d, both([(0, .04), (.2, .04), (.15, .18), (.13, .31), (0, .33)]), cx, cy, k)), BONE, 11)
    hole = p.mask(lambda d: [shape(d, [(s * .04, .0), (s * .09, -.07), (s * .18, -.05), (s * .18, .04), (s * .08, .06)], cx, cy, k) for s in (-1, 1)] + [shape(d, both([(0, .07), (.035, .14), (0, .12)]), cx, cy, k)] + [d.line([P(cx + x * k, cy + .21 * k), P(cx + x * k, cy + .33 * k)], fill=255, width=7) for x in (-.08, -.03, .03, .08)])
    p.a *= (1 - .93 * hole)[..., None]; p.light(lambda d: [ball(d, cx + s * .11 * k, cy, .022 * k) for s in (-1, 1)], eyes, 5)
def leap(p):
    p.light(lambda d: arc(d, .5, .8, .5, 185, 320, .05, .02), HUE["war"], 9)
    p.light(lambda d: [d.ellipse((*P(.76 - r, .84 - r * .3), *P(.76 + r, .84 + r * .3)), outline=255, width=9) for r in (.1, .19)], (255, 190, 110), 6)
    p.solid(lambda d: shape(d, [(-.12, -.32), (.09, -.32), (.09, .06), (.27, .15), (.30, .27), (-.12, .27), (-.10, .08)], .47, .47), STEEL, 9)
    for y in (-.24, -.14, -.04): p.solid(lambda d: shape(d, [(-.14, y), (.105, y), (.105, y + .035), (-.14, y + .035)], .47, .47), GOLD, 3)
    p.solid(lambda d: [shape(d, [(-.10, -.18 + i * .1), (-.36 + i * .05, -.30 + i * .1), (-.26 + i * .04, -.12 + i * .1), (-.10, -.08 + i * .1)], .47, .47) for i in range(3)], BONE, 4)
def ember(p): p.flame(.5, .86, .29, .78, (255, 80, 12)); p.flame(.5, .82, .14, .42, (255, 200, 90), 2); p.sparks(26, (255, 170, 60))
def rain(p):
    for x, y, r in ((.66, .62, .13), (.33, .44, .09), (.80, .28, .06), (.24, .80, .055)):
        t = np.clip(((p.x - x) * -.6 + (p.y - y) * -.8) / (r * 4.4), 0, 1); o = np.abs((p.x - x) * .8 - (p.y - y) * .6) / (r * (1.05 - t) + 1e-3)
        k = np.clip(1.1 - o, 0, 1) * (t > 0) * (1 - t) * (.6 + .8 * noise(9, int(x * 99))); p.a += np.array([1.2, .42, .08]) * k[..., None] * 1.5 + np.array([1, .8, .4]) * (np.clip(k - .5, 0, 1) * 1.4)[..., None]
        p.solid(lambda d: d.polygon([P(x + math.cos(a) * r * (.86 + .2 * math.sin(a * 5 + x * 9)), y + math.sin(a) * r * (.86 + .2 * math.cos(a * 4))) for a in np.linspace(0, 6.28, 24)], fill=255), (110, 52, 30), 7, .3)
        p.light(lambda d: arc(d, x, y, r * .8, -10, 110, r * .16), (255, 130, 40), 6)
    p.sparks(30, (255, 170, 60))
def brand(p):
    p.flame(.62, .74, .20, .72, (255, 80, 12)); p.flame(.42, .84, .17, .6, (255, 80, 12), 3); sword(p, .5, .5, 32, 1.05, (255, 196, 150)); p.light(lambda d: d.line(turn([(0, -.4), (0, .1)], .5, .5, 32, 1.05), fill=255, width=7), (255, 130, 40), 9); p.sparks(22, (255, 180, 70))
def quick(p):
    for i in range(4): p.light(lambda d: arc(d, .5, .5, .40 - i * .055, 150 + i * 28, 300 + i * 28, .012), (255, 190, 80), 5, .8)
    p.solid(lambda d: (shape(d, both([(0, -.31), (.2, -.31), (.2, -.27), (0, -.27)])), shape(d, both([(0, .27), (.2, .27), (.2, .31), (0, .31)]))), GOLD, 5)
    p.solid(lambda d: shape(d, both([(0, -.26), (.155, -.26), (.13, -.1), (.025, 0), (.13, .1), (.155, .26), (0, .26)])), (150, 178, 200), 9, .03)
    p.light(lambda d: (shape(d, both([(0, .23), (.12, .23), (.07, .14), (0, .10)])), shape(d, both([(0, -.12), (.10, -.12), (.02, -.01), (0, 0)])), d.line([P(.5, .5), P(.5, .65)], fill=255, width=6)), (255, 170, 50), 6)
def lightning(p):
    p.light(lambda d: bolt(d, (.70, .04), (.34, .95), .03, 5, 5), (110, 170, 255), 10); p.light(lambda d: bolt(d, (.30, .06), (.62, .74), .013, 17, 4), (110, 170, 255), 8, .8); p.sparks(24, (170, 210, 255))
def phoenix(p):
    p.flame(.5, .97, .17, .5, (255, 80, 12))
    for s in (-1, 1):
        for i in range(6): a = math.radians(-18 - i * 15); l = .43 - .02 * i; p.solid(lambda d: shape(d, [(s * .03, .08 - i * .02), (s * (math.cos(a) * l * .6 + .02), math.sin(a) * l * .6 + .10), (s * math.cos(a) * l, math.sin(a) * l), (s * (math.cos(a) * l * .55), math.sin(a) * l * .55 - .03)], .5, .55), (255, 120 + i * 20, 30 + i * 6), 5, .1)
    p.solid(lambda d: shape(d, [(0, -.30), (.05, -.25), (.09, -.23), (.05, -.20), (.08, .02), (.03, .22), (0, .3), (-.04, .2), (-.08, .02), (-.04, -.2)], .5, .52), (255, 206, 96), 7); p.light(lambda d: ball(d, .515, .295, .008), (255, 255, 230), 5); p.sparks(34, (255, 170, 60))
def skin(p):
    e = both([(0, -.37), (.16, -.31), (.30, -.32), (.29, .02), (.19, .24), (0, .39)]); p.solid(lambda d: shape(d, e), GOLD, 7); p.solid(lambda d: shape(d, e, .5, .495, .83), (64, 112, 158), 9)
    p.solid(lambda d: (shape(d, both([(0, -.22), (.035, -.22), (.035, .25), (0, .27)])), shape(d, both([(0, -.09), (.17, -.09), (.17, -.02), (0, -.02)]))), STEEL, 5); p.light(lambda d: arc(d, .5, .5, .41, 195, 262, .008), (150, 225, 255), 5)
def nova(p):
    def f(d):
        for i in range(6):
            a = i * math.pi / 3 + .52; c, s = math.cos(a), math.sin(a); q = lambda l, o: P(.5 + c * l - s * o, .5 + s * l + c * o)
            d.polygon([q(0, .022), q(.36, .018), q(.43, 0), q(.36, -.018), q(0, -.022)], fill=255)
            for l, w in ((.17, .11), (.27, .085)):
                for t in (-1, 1): d.polygon([q(l, 0), q(l + .035, 0), q(l + .035 + w * .75, t * w), q(l + w * .62, t * w * 1.02)], fill=255)
        d.polygon([P(.5 + math.cos(a) * .085, .5 + math.sin(a) * .085) for a in np.linspace(0, 6.283, 7)], fill=255)
    p.light(f, (90, 190, 255), 10, .8); p.solid(f, (206, 238, 255), 4, .04); p.sparks(40, (200, 235, 255))
def steed(p):
    h = [(.02, -.36), (.07, -.24), (.17, -.10), (.27, .06), (.25, .15), (.16, .16), (.07, .09), (.02, .11), (.06, .24), (.10, .38), (-.26, .38), (-.27, .12), (-.20, -.10), (-.08, -.25)]
    p.light(lambda d: [shape(d, [(-.10 - i * .035, -.24 + i * .1), (-.36 - (i % 2) * .06, -.24 + i * .12), (-.20, -.10 + i * .1)], .5, .5) for i in range(5)], (90, 200, 255), 7); p.solid(lambda d: shape(d, h), (150, 212, 240), 12, .08); p.light(lambda d: ball(d, .575, .43, .014), (220, 250, 255), 7, 1.5)
def breath(p):
    p.solid(lambda d: shape(d, [(math.sin(t) ** 3 * .30, -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 17 * .32) for t in np.linspace(0, 6.283, 80)], .5, .5), (44, 176, 120), 14, .08)
    p.light(lambda d: d.line([P(.08, .5), P(.32, .5), P(.39, .38), (P(.47, .66)), P(.55, .30), P(.61, .54), P(.66, .5), P(.92, .5)], fill=255, width=9, joint="curve"), (170, 255, 205), 7); p.sparks(20, (150, 255, 200))
def guard(p):
    for x, k, t in ((.24, .72, .55), (.76, .72, .55), (.5, 1., 1.)):
        col = tuple(int(v * t) for v in (150, 215, 245)); p.solid(lambda d: shape(d, both([(0, .20), (.18, .22), (.25, .42), (0, .46)]), x, .52, k), col, 8)
        p.solid(lambda d: shape(d, both([(0, -.24), (.09, -.21), (.145, -.10), (.14, .13), (.08, .20), (0, .22)]), x, .5, k), col, 9)
        p.light(lambda d: shape(d, both([(0, -.02), (.10, -.045), (.10, -.01), (.018, .02), (.018, .15), (0, .15)]), x, .5, k), (90, 220, 255), 6, t); p.light(lambda d: shape(d, both([(0, -.24), (.022, -.27), (.05, -.38), (0, -.44)]), x, .5, k), (90, 190, 255), 6, t * .7)
def banner(p):
    p.light(lambda d: [d.ellipse((*P(.5 - r, .84 - r * .28), *P(.5 + r, .84 + r * .28)), outline=255, width=8) for r in (.2, .32, .43)], (255, 214, 120), 6, .8)
    p.solid(lambda d: shape(d, [(-.02, -.42), (.02, -.42), (.02, .36), (-.02, .36)], .3, .5), GOLD, 4); w = [(.02 + .5 * t, -.36 + .035 * math.sin(t * 7)) for t in np.linspace(0, 1, 20)]; b = [(.02 + .5 * t - (.10 if t > .97 else 0), .06 + .035 * math.sin(t * 7 + .4)) for t in np.linspace(1, 0, 20)]
    p.solid(lambda d: shape(d, w + [(.40, -.15)] + b, .3, .5), (40, 104, 200), 8); p.solid(lambda d: shape(d, [(math.sin(i * math.pi / 5) * (.105 if i % 2 == 0 else .043), -math.cos(i * math.pi / 5) * (.105 if i % 2 == 0 else .043)) for i in range(10)], .50, .355), GOLD, 4)

def bat(d, x, y, k, tilt=0):
    a = both([(0, -.05), (.03, -.11), (.045, -.05), (.14, -.13), (.36, -.16), (.44, -.02), (.33, -.03), (.27, .07), (.18, .02), (.10, .10), (.04, .07), (0, .16)]); d.polygon(turn(a, x, y, tilt, k), fill=255)
def giant(p):
    p.light(lambda d: ball(d, .5, .42, .34), HUE["war"], 14, .35); m = both([(0, -.40), (.07, -.39), (.09, -.28), (.05, -.22), (.27, -.18), (.35, .02), (.31, .24), (.23, .22), (.24, .06), (.17, 0), (.16, .14), (.20, .42), (.05, .42), (0, .18)])
    p.solid(lambda d: shape(d, m, .5, .5), (150, 60, 44), 12, .2); p.light(lambda d: [ball(d, .5 + s * .035, .17, .011) for s in (-1, 1)], (255, 220, 120), 6, 1.4)
    p.solid(lambda d: [shape(d, both([(0, -.05), (.012, -.05), (.012, .03), (0, .04)]), x, .92, 1.1) for x in (.12, .2, .28, .72, .8, .88)], STEEL, 3); p.sparks(30, (255, 170, 90), (.1, .6, .9, .95), 1.3)
def vortex(p):
    r = np.hypot(p.x - .5, (p.y - .5) * 1.25); a = np.arctan2((p.y - .5) * 1.25, p.x - .5); n = noise(6, 77)
    k = np.clip(np.sin(a * 3 + 5.5 * np.log(r + .03) + n * 2) * .5 + .5, 0, 1) ** 2.2 * np.clip(1 - r * 2.0, 0, 1) ** .7 * np.clip(r * 9 - .7, 0, 1)
    p.a += np.array([1.5, .75, .25]) * k[..., None] * 1.7 + np.array([.45, .55, 1.3]) * (k ** 3)[..., None]; p.a *= np.clip(r * 11 - .75, 0, 1)[..., None]
    p.light(lambda d: d.ellipse((*P(.41, .428), *P(.59, .572)), outline=255, width=6), (255, 200, 130), 6); p.solid(lambda d: [d.polygon(turn([(-.03, -.02), (.03, -.03), (.025, .03), (-.02, .025)], .5 + math.cos(t) * q, .5 + math.sin(t) * q * .8, t * 70), fill=255) for t, q in ((.5, .3), (2.1, .36), (3.4, .27), (4.4, .38), (5.6, .33))], (120, 96, 80), 4, .3)
def dome(p):
    r = np.hypot(p.x - .5, p.y - .66) / .40; up = p.y < .66; rim = np.clip(1 - np.abs(r - .97) * 16, 0, 1) * up; hexa = np.clip(np.cos(p.x * 75) + np.cos(p.x * 37.5 + p.y * 65) + np.cos(p.x * 37.5 - p.y * 65) + 1.62, 0, 1)
    body = (r < 1) * up * (.10 + .5 * r ** 5 + .28 * (1 - hexa) * r); p.a += np.array([.35, .85, 1.2]) * (body + rim * 1.2 + blur(rim, 8) * .9)[..., None]
    p.light(lambda d: d.ellipse((*P(.1, .60), *P(.9, .72)), outline=255, width=6), (120, 220, 255), 5, .8)
    for x, y, g in ((.17, .20, 45), (.50, .07, 90), (.84, .22, 138)):
        q = lambda l, o: P(x + math.cos(math.radians(g)) * l - math.sin(math.radians(g)) * o, y + math.sin(math.radians(g)) * l + math.cos(math.radians(g)) * o)
        p.solid(lambda d: (d.line([q(-.16, 0), q(.09, 0)], fill=255, width=10), d.polygon([q(.15, 0), q(.08, .03), q(.08, -.03)], fill=255), d.polygon([q(-.17, .035), q(-.10, 0), q(-.17, -.035)], fill=255)), (214, 190, 150), 3); p.light(lambda d: ball(d, *[v / N for v in q(.16, 0)], .02), (170, 235, 255), 7)
    sword(p, .5, .56, 180, .42)
def evade(p):
    for i in range(3): p.light(lambda d: hood(d, .30 + i * .09, .5, .92), HUE["shadow"], 9, .22 + .1 * i)
    p.solid(lambda d: hood(d, .60, .5, .95), (62, 44, 92), 12, .12); p.a *= (1 - .9 * p.mask(lambda d: d.ellipse((*P(.515, .24), *P(.685, .49)), fill=255)))[..., None]
    p.light(lambda d: [ball(d, .60 + s * .038, .375, .012) for s in (-1, 1)], (220, 150, 255), 6, 1.5)
def hood(d, x, y, k): shape(d, both([(0, -.42), (.10, -.36), (.15, -.20), (.13, -.03), (.24, .06), (.28, .40), (.12, .34), (0, .44)]), x, y, k)
def blink(p):
    p.light(lambda d: d.ellipse((*P(.56, .16), *P(.86, .84)), outline=255, width=14), (190, 110, 255), 10); p.light(lambda d: [d.line([P(.08 + i % 3 * .05, .30 + i * .08), P(.50, .34 + i * .065)], fill=255, width=5) for i in range(6)], (190, 110, 255), 6, .9)
    p.solid(lambda d: d.polygon(turn([(0, -.30), (.05, -.05), (.02, .02), (-.02, .02), (-.05, -.05)], .60, .5, 90, 1.1), fill=255), STEEL, 5); p.solid(lambda d: d.polygon(turn([(-.09, .02), (.09, .02), (.09, .05), (.02, .06), (.02, .20), (-.02, .20), (-.02, .06), (-.09, .05)], .60, .5, 90, 1.1), fill=255), GOLD, 4); p.sparks(30, (210, 160, 255))
def stab(p):
    p.solid(lambda d: shape(d, both([(0, -.34), (.08, -.30), (.09, -.18), (.24, -.10), (.30, .40), (0, .40)]), .42, .56), (44, 32, 62), 10, .15)
    p.light(lambda d: arc(d, .40, .62, .17, 200, 330, .016), (255, 60, 70), 7); p.solid(lambda d: d.polygon(turn([(0, .36), (.045, .10), (.045, 0), (-.045, 0), (-.045, .10)], .64, .30, 42, 1.05), fill=255), STEEL, 5)
    p.solid(lambda d: d.polygon(turn([(-.11, -.03), (.11, -.03), (.11, .01), (-.11, .01)], .64, .30, 42, 1.05), fill=255), GOLD, 4); p.solid(lambda d: d.polygon(turn([(-.022, -.20), (.022, -.20), (.022, -.03), (-.022, -.03)], .64, .30, 42, 1.05), fill=255), (110, 40, 60), 4); p.sparks(16, (255, 90, 90), (.3, .4, .6, .8), 1.5)
def drain(p):
    for i in range(6): a = i * 1.047 + .3; p.light(lambda d: bolt(d, (.5 + math.cos(a) * .46, .5 + math.sin(a) * .46), (.5 + math.cos(a) * .1, .5 + math.sin(a) * .1), .016, i + 3, 1), (255, 40, 70), 7, .9)
    p.solid(lambda d: shape(d, [(math.sin(t) ** 3 * .30, -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 17 * .32) for t in np.linspace(0, 6.283, 80)], .5, .5, .72), (170, 12, 36), 11, .1); p.light(lambda d: ball(d, .5, .5, .04), (255, 90, 110), 14, .8)
def raising(p):
    p.solid(lambda d: [ball(d, .5 + i * .115, .97 - (i % 2) * .02, .13) for i in range(-5, 6)], (58, 48, 62), 9, .3); p.light(lambda d: d.ellipse((*P(.24, .80), *P(.76, .92)), fill=255), (90, 255, 150), 14, .7)
    b = lambda a, c, w: (lambda d: (d.line([P(*a), P(*c)], fill=255, width=int(w * N)), ball(d, *a, w * .75), ball(d, *c, w * .75)))
    p.solid(b((.485, .88), (.485, .52), .045), BONE, 5); p.solid(b((.535, .88), (.53, .52), .04), BONE, 5)
    for i, (x, y, x2, y2) in enumerate(((.42, .36, .36, .22), (.47, .33, .45, .14), (.525, .33, .54, .12), (.58, .36, .635, .19), (.62, .46, .73, .38))): p.solid(b((.50 + i * .012, .48), (x, y), .032), BONE, 4); p.solid(b((x, y), (x2, y2), .026), BONE, 4)
    p.sparks(34, (120, 255, 170))
def terror(p):
    p.light(lambda d: [arc(d, .5, .52, .30 + i * .07, 200 + s, 260 + s, .01) for i in range(3) for s in (0, 80)], HUE["shadow"], 6, .8)
    p.solid(lambda d: shape(d, both([(0, -.40), (.15, -.36), (.23, -.18), (.20, .05), (.15, .28), (.05, .44), (0, .38)]), .5, .5), (205, 196, 224), 14, .08); h = p.mask(lambda d: (d.ellipse((*P(.33, .28), *P(.45, .47)), fill=255), d.ellipse((*P(.55, .28), *P(.67, .47)), fill=255), d.ellipse((*P(.42, .56), *P(.58, .82)), fill=255))); p.a *= (1 - .95 * h)[..., None]
    p.light(lambda d: [ball(d, .5 + s * .11, .385, .014) for s in (-1, 1)], (210, 120, 255), 7, 1.4)
def bats(p):
    p.light(lambda d: ball(d, .60, .36, .22), (225, 205, 255), 8, .55)
    for x, y, k, t in ((.24, .28, .40, -18), (.80, .70, .42, 14), (.24, .76, .34, 10), (.82, .20, .26, -8)): p.solid(lambda d: bat(d, x, y, k, t), (58, 38, 84), 4, .1)
    p.solid(lambda d: bat(d, .5, .50, .98, -6), (76, 46, 112), 8, .12); p.light(lambda d: [ball(d, .5 + s * .02 - .004, .465, .009) for s in (-1, 1)], (255, 60, 60), 5, 1.5)

ALL = [("war", steel), ("war", whirl), ("war", thirst), ("war", earth), ("war", execute), ("war", leap), ("storm", ember), ("storm", rain), ("storm", brand), ("storm", quick), ("storm", lightning), ("storm", phoenix),
       ("spirit", skin), ("spirit", nova), ("spirit", steed), ("spirit", breath), ("spirit", guard), ("spirit", banner),
       ("shadow", evade), ("shadow", blink), ("shadow", stab), ("shadow", drain), ("shadow", raising), ("shadow", terror), ("shadow", bats), ("war", giant), ("storm", vortex), ("spirit", dome)]
def one(i):
    b, f = ALL[i]; p = Pic(b, i + 1); f(p); p.save(f.__name__)
if __name__ == "__main__":
    from multiprocessing import Pool
    os.makedirs(DIR, exist_ok=True)
    with Pool(6) as pool: pool.map(one, range(len(ALL)))
    if len(sys.argv) > 1: # a sheet to look at; with a third word as pixel art for comparison
        sheet = Image.new("RGB", (OUT * 7, OUT * 4))
        for i, (_, f) in enumerate(ALL):
            im = Image.open(os.path.join(DIR, f.__name__ + ".png"))
            if len(sys.argv) > 2: im = im.resize((48, 48), Image.BOX).quantize(20, dither=Image.Dither.NONE).convert("RGB").resize((OUT, OUT), Image.NEAREST)
            sheet.paste(im, (i % 7 * OUT, i // 7 * OUT))
        sheet.resize((OUT * 7 * 2 // 3, OUT * 4 * 2 // 3), Image.NEAREST if len(sys.argv) > 2 else Image.LANCZOS).save(sys.argv[1])
