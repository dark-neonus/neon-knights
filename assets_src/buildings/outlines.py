"""Black outlines and ground plans of the three castles, to scale: python3 outlines.py <out.png>"""
import math, random, sys
from PIL import Image, ImageDraw, ImageFont
S, W, H = 10, 260, 112           # pixels per metre (drawn double size), metres shown
INK, SKY = (18, 18, 22), (236, 234, 226)


class View:
    def __init__(s, w, h, base):
        s.im = Image.new("RGB", (w * S, h * S), SKY); s.d = ImageDraw.Draw(s.im); s.w, s.base = w, base

    def p(s, x, y): return ((x + s.w / 2) * S, (s.base - y) * S)
    def poly(s, pts, c=INK): s.d.polygon([s.p(*q) for q in pts], fill=c)
    def box(s, x0, x1, y0, y1, c=INK): s.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], c)
    def disc(s, x, y, r, c=INK): a, b = s.p(x - r, y + r); q, e = s.p(x + r, y - r); s.d.ellipse([a, b, q, e], fill=c)

    def line(s, pts, w, w1=None, c=INK):
        n = len(pts) - 1
        for i in range(n):
            r = (w + ((w if w1 is None else w1) - w) * i / max(n, 1)) / 2
            (x, y), (u, v) = pts[i], pts[i + 1]
            l = math.hypot(u - x, v - y) or 1; a, b = -(v - y) / l * r, (u - x) / l * r
            s.poly([(x + a, y + b), (u + a, v + b), (u - a, v - b), (x - a, y - b)], c); s.disc(u, v, r, c)

    def window(s, x, y, w, h, c): s.box(x - w / 2, x + w / 2, y, y + h, c); s.poly([(x - w / 2, y + h), (x + w / 2, y + h), (x, y + h + w)], c)

    def teeth(s, x0, x1, y, w=1.3, h=1.1):
        n = max(1, int((x1 - x0) / (2 * w)))
        for i in range(n + 1): a = x0 + (x1 - x0 - w) * i / n; s.box(a, a + w, y - .1, y + h)


def curve(a, m, b, n=16): return [((1 - t) ** 2 * a[0] + 2 * t * (1 - t) * m[0] + t * t * b[0], (1 - t) ** 2 * a[1] + 2 * t * (1 - t) * m[1] + t * t * b[1]) for t in [i / n for i in range(n + 1)]]


# --- Human: cathedral city on straight terraces ---
def human(v):
    lit = (250, 205, 110)
    def tower(x, r, y0, y1, h, win=1):
        v.box(x - r, x + r, y0, y1); v.poly([(x - r, y1 - 2), (x - r * 1.25, y1), (x + r * 1.25, y1), (x + r, y1 - 2)]); v.teeth(x - r * 1.25, x + r * 1.25, y1, .8, .8)
        v.poly([(x - r * 1.1, y1 + .5), (x + r * 1.1, y1 + .5), (x, y1 + h)]); v.line([(x, y1 + h - 1), (x, y1 + h + 2)], .25); v.poly([(x, y1 + h + 2), (x + 2.4, y1 + h + 1.4), (x, y1 + h + .8)])
        for i in range(win): v.window(x, y0 + (y1 - y0) * (i + .6) / (win + .3), .8, 1.8, lit)
    v.poly([(-130, 0), (-96, 0), (-93, 6), (-91, 9), (-89, 16.5), (89, 16.5), (91, 10), (94, 5), (97, 0), (130, 0), (130, -4), (-130, -4)])
    v.box(-86, 86, 16, 24.5); v.teeth(-86, 86, 24.5)
    for x in range(-74, 75, 7): v.box(x, x + 3.5, 20, 21.2, INK)
    r = random.Random(4)
    for x in range(-78, 79, 9):  # roofs of the town
        h = r.uniform(26, 31); v.box(x - 3.6, x + 3.6, 20, h); v.poly([(x - 4.4, h), (x + 4.4, h), (x + 2.8, h + 5), (x - 2.8, h + 5)]); v.box(x + 1.5, x + 2.5, h, h + 6.4)
    v.box(-50, 50, 22, 33); v.teeth(-50, 50, 33); v.box(-26, 26, 27, 39); v.teeth(-26, 26, 39)
    for x in (-86, 86): tower(x, 4.6, 14, 28, 9)
    for x in (-40, 40): tower(x, 4, 16, 27, 6, 0)
    for x in (-78, 78): tower(x, 2.6, 16, 42, 15, 2)
    for x in (-50, 50): tower(x, 2.8, 22, 50, 16, 3)
    for x in (-26, 26): tower(x, 2.8, 27, 56, 17, 3)
    v.box(-13, 13, 30, 52); v.poly([(-14, 52), (14, 52), (0, 68)]); v.window(0, 50, 6, 5, lit)
    for x in (-9, 9): tower(x, 3.2, 30, 66, 22, 4)
    tower(0, 4.2, 40, 78, 26, 2)
    for x in (-4.6, 4.6): v.box(x - 3, x + 3, 16, 31); v.teeth(x - 3.4, x + 3.4, 31, .8); v.poly([(x - 3, 31.5), (x + 3, 31.5), (x, 38)])
    v.window(0, 16.5, 4.6, 4, SKY)
    v.poly([(-7, 16.5), (7, 16.5), (12, 0), (-12, 0)]); [v.line([(-7.3 - i * .3, 16 - i), (7.3 + i * .3, 16 - i)], .18, c=(90, 90, 96)) for i in range(16)]


# --- Necropolis: a vampire's castle, crooked and steep, on a black crag among graves ---
def undead(v):
    red = (225, 30, 24)
    def needle(x, r, y0, y1, h, wins=(), fins=True):
        v.box(x - r, x + r, y0, y1); v.poly([(x - r, y1 - 5), (x - r * 1.4, y1 - 2.5), (x - r * 1.4, y1), (x + r * 1.4, y1), (x + r * 1.4, y1 - 2.5), (x + r, y1 - 5)])
        v.poly([(x - r * 1.15, y1), (x + r * 1.15, y1), (x + r * .32, y1 + h * .42), (x, y1 + h), (x - r * .32, y1 + h * .42)])
        if fins:
            for q in (-1, 1): v.poly([(x + q * r * 1.5, y1 - 3.5), (x + q * r * .9, y1 - 3.5), (x + q * r * 1.0, y1 + 1), (x + q * r * 1.25, y1 + h * .3)])
        v.line([(x, y1 + h - 1), (x, y1 + h + 3)], .25); v.poly([(x - 1.7, y1 + h + 2.6), (x - .5, y1 + h + 1.6), (x, y1 + h + 2.1), (x + .5, y1 + h + 1.6), (x + 1.7, y1 + h + 2.6), (x, y1 + h + 1.2)])
        for q, y in wins: v.window(x + q, y, .9, 2.6, red)
    v.poly([(-130, 0), (-88, 0), (-60, 1), (-52, 7), (-47, 8), (-43, 17), (-38, 19), (-34, 27), (32, 29), (37, 22), (41, 20), (45, 10), (52, 8), (58, 1), (88, 0), (130, 0), (130, -4), (-130, -4)])
    # body of the castle, stepped to the left
    v.box(-34, 32, 24, 44); v.teeth(-34, 32, 44, 1.1, 1.6); v.box(-22, 20, 40, 58); v.box(-20, 2, 50, 68); v.teeth(4, 20, 58, 1, 1.5)
    v.poly([(-6, 56), (10, 56), (8, 72), (2, 84), (-4, 72)]); v.window(2, 62, 2.4, 5, red); v.poly([(-31, 44), (-21, 44), (-23, 55), (-26, 62), (-29, 55)])
    needle(-14, 4.2, 40, 90, 25, [(-1.3, 84), (1.3, 84), (0, 70)]); needle(15, 2.2, 50, 74, 20, [(0, 68)]); needle(9, 1.7, 58, 80, 19, [(0, 74)], False)
    needle(-34, 3.2, 20, 50, 27, [(0, 40)]); needle(33, 3.6, 20, 62, 34, [(0, 52)]); needle(24, 2.0, 40, 56, 14, [(0, 50)], False)
    v.poly([(-8, 24), (8, 24), (8, 46), (0, 57), (-8, 46)])
    for x in (-2.3, 2.3): v.window(x, 30, 3, 9, red)
    v.window(0, 44.5, 2.4, 2.5, red); [v.window(x, 33, 1.1, 3, red) for x in (-26, -18, 18, 27)]
    # arched bridges down to the outer wall
    for q in (-1, 1):
        a, b, y0, y1 = 36, 100, 30, 9
        top = lambda x: y0 + (y1 - y0) * (x - a) / (b - a)
        v.poly([(q * a, y0), (q * b, y1), (q * b, 0), (q * a, 0)])
        x = a + 7
        while x < b - 6: t = top(x + 4.5) - 6; v.window(q * (x + 4.0), -.1, 7.2, max(.5, t - 5), SKY); x += 9.4
        for x in (a + 5, a + 24, a + 43, a + 60): v.box(q * x - 1, q * x + 1, top(x) - 2, top(x) + 4); v.poly([(q * x - 1.3, top(x) + 4), (q * x + 1.3, top(x) + 4), (q * x, top(x) + 11)])
    # dark wall with thorn towers, graves in front and between
    v.box(-112, -94, 0, 8); v.box(94, 112, 0, 8)
    for x in range(-111, 112, 3):
        if abs(x) > 93: v.poly([(x - .9, 8), (x + .9, 8), (x, 11.5)])
    for x in (-112, -94, 94, 112): v.box(x - 2.4, x + 2.4, 0, 12); v.poly([(x - 3, 12), (x + 3, 12), (x + .6, 18), (x, 25), (x - .6, 18)])
    r = random.Random(9)
    for i in range(46):
        x = r.choice((-1, 1)) * r.uniform(44, 128); y, t = -.2, r.random()
        if t < .4: v.box(x - .25, x + .25, y, 3.4); v.box(x - 1, x + 1, 2.1, 2.6)
        elif t < .8: v.box(x - .8, x + .8, y, 1.7); v.disc(x, 1.7, .8)
        else: v.box(x - 2, x + 2, y, 3.4); v.poly([(x - 2.5, 3.4), (x + 2.5, 3.4), (x, 6)])
    def dead(x, h, lean):
        def limb(a, ang, l, w, k):
            b = (a[0] + math.cos(ang) * l, a[1] + math.sin(ang) * l); v.line([a, b], w, w * .7)
            if k: [limb(b, ang + r.uniform(.3, .8) * s, l * r.uniform(.6, .8), w * .6, k - 1) for s in (-1, 1)]
        limb((x, 0), math.pi / 2 + lean, h, .9, 4)
    [dead(*q) for q in ((-122, 5, .1), (-70, 4, -.2), (120, 5, -.15), (80, 4, .2), (-104, 4, .15))]


# --- Elf: giant trees, wooden houses around and in them, walls of wooden spikes ---
def elf(v):
    lit, r = (250, 190, 90), random.Random(12)
    def house(x, y, w=4.6, h=4.2, lamp=True):
        v.box(x - w / 2, x + w / 2, y, y + h); v.poly([(x - w * .8, y + h - .5), (x - w * .45, y + h + 1.6), (x, y + h + 4.8), (x + w * .45, y + h + 1.6), (x + w * .8, y + h - .5), (x, y + h + .5)])
        for q in (-w * .22, w * .22): v.window(x + q, y + 1.1, w * .2, 1.3, lit) if lamp else None
    def tree(x, h, r0, spread, plats):
        def limb(a, ang, l, w, k):
            c = (a[0] + math.cos(ang) * l * .5 + r.uniform(-1, 1), a[1] + math.sin(ang) * l * .5 + 1); b = (a[0] + math.cos(ang) * l, a[1] + math.sin(ang) * l)
            v.line(curve(a, c, b, 8), w, w * .55)
            if k: [limb(b, ang + s * r.uniform(.25, .65), l * r.uniform(.55, .75), w * .55, k - 1) for s in (-1, 0, 1)]
            else: tips.append(b)
        tips = []
        v.poly([(x - r0 * 2.6, 0), (x - r0 * 1.3, 2.5), (x - r0, h * .15), (x - r0 * .8, h * .5), (x + r0 * .8, h * .5), (x + r0, h * .15), (x + r0 * 1.3, 2.5), (x + r0 * 2.6, 0)])
        for s in (-1, 1): v.line(curve((x + s * r0 * .6, h * .1), (x + s * r0 * 2.2, h * .06), (x + s * r0 * 3.6, 0)), r0 * .5, r0 * .2)
        for a in (-1.12, -.62, -.2, .2, .62, 1.12): limb((x + a * r0 * .5, h * .46), math.pi / 2 - a, h * .26 * (1 + .35 * abs(a)), r0 * .62, 2)
        for b in tips:
            for _ in range(5): q = r.uniform(.05, .105) * h; v.disc(b[0] + r.uniform(-1, 1) * h * .06, max(h * .56, b[1] + r.uniform(-.3, 1) * h * .035), q * .62)
        for y, w, s in plats:  # platform on curled braces, house on it
            X = x + s * (r0 * .9 + w * .5)
            v.box(min(x, X + s * w * .55), max(x, X + s * w * .55), y - .5, y + .2); v.line(curve((x + s * r0 * .7, y - 7), (X, y - 6), (X + s * w * .45, y - .4)), .9, .5)
            c = (X + s * w * .5, y - 1.8); v.line([(c[0] + math.cos(t / 3) * (1.6 - t * .07), c[1] + math.sin(t / 3) * (1.6 - t * .07)) for t in range(20)], .4, .2)
            house(X, y, w * .62)
            for i in range(int(w)): v.box(X - w / 2 + i, X - w / 2 + i + .2, y, y + 1.2)
    v.poly([(-130, 0)] + [(q, 5 * math.cos(q / 110 * math.pi / 2) ** 2 if abs(q) < 110 else 0) for q in range(-110, 111, 5)] + [(130, 0), (130, -4), (-130, -4)])
    small = [(-74, 44, 2.6), (-46, 54, 3.2), (44, 56, 3.2), (72, 46, 2.6)]
    for x, h, q in small: tree(x, h, q, 1, [(h * .30, 7, -1 if x < 0 else 1), (h * .42, 6.4, 1 if x < 0 else -1)])
    tree(0, 86, 7, 1.2, [(18, 9, -1), (25, 9, 1), (33, 9, -1), (39, 8, 1)])
    v.window(0, 4.6, 5, 5, lit); [v.window(x, y, 1.1, 1.6, lit) for x, y in ((-3, 16), (3, 21), (-1, 28), (2, 34))]
    for a, b, d in (((-41, 22), (-14, 18), 6), ((40, 23), (13, 25), 6), ((-69, 19), (-52, 17), 4), ((52, 17), (67, 19), 4), ((-40, 24), (-13, 33), 4)):  # hanging bridges
        c = curve(a, ((a[0] + b[0]) / 2, min(a[1], b[1]) - d), b); v.line(c, .5); v.line([(x, y + 1.4) for x, y in c], .18); [v.line([(x, y), (x, y + 1.4)], .16) for x, y in c]
    for x in (-88, -62, -57, -33, -27, -20, 20, 28, 34, 56, 62, 86): house(x, 3.6 * math.cos(x / 110 * math.pi / 2) ** 2, r.uniform(5, 7), r.uniform(3.6, 5))
    x = -104.0
    while x < 104.5:  # spike wall: sharpened trunks, slanted stakes in front at both ends
        h = r.uniform(6.5, 9) if abs(x) > 6 else 0
        if h: v.poly([(x - .75, 0), (x + .75, 0), (x + .7, h - 1.8), (x + r.uniform(-.2, .2), h), (x - .7, h - 1.8)])
        x += 1.35
    for q in (-1, 1):
        for i in range(5): v.line([(q * (104 + i * 2.2), 0), (q * (108 + i * 2.6), 6.5 - i * .6)], .8, .1)
        for x in (104, 60): v.box(q * x - 2.2, q * x + 2.2, 0, 10); v.box(q * x - 3.2, q * x + 3.2, 10, 10.6); v.line([(q * x - 3, 10), (q * x - 3, 14)], .4); v.line([(q * x + 3, 10), (q * x + 3, 14)], .4); v.poly([(q * x - 4.4, 13.6), (q * x + 4.4, 13.6), (q * x, 18.5)])
        v.line(curve((q * 6.5, 0), (q * 8.5, 9), (0, 15)), 1.8, .8)


# --- Ground plans ---
def plan_human(d):
    d.box(-92, 92, -92, 92, (190, 182, 166)); d.box(-86, 86, -86, 86, INK); d.box(-83, 83, -83, 83, (224, 214, 190)); d.box(-50, 50, -12, 62, INK); d.box(-47, 47, -9, 59, (236, 228, 206)); d.box(-26, 26, 14, 58, INK); d.box(-24, 24, 16, 56, (246, 240, 222)); d.box(-6, 6, 22, 54, (70, 110, 190)); d.box(-12, 12, 32, 40, (70, 110, 190))
    for j in list(range(-74, -16, 12)):
        for i in range(-74, 75, 10):
            if abs(i) > 8: d.box(i - 3.5, i + 3.5, j - 3.5, j + 3.5, (70, 110, 190))
    for j in range(-8, 76, 12):
        for i in (-72, -60, 60, 72): d.box(i - 3.5, i + 3.5, j - 3.5, j + 3.5, (70, 110, 190))
    for x in (-86, 0, 86):
        for y in (-86, 0, 86): d.disc(x, y, 5) if (x, y) != (0, 0) else None
    d.box(-6, 6, -120, -86, (150, 144, 132)); d.box(-120, -86, -6, 6, (150, 144, 132)); d.box(86, 120, -6, 6, (150, 144, 132))


def plan_undead(d):
    star = [(-98, -52), (-58, -66), (-30, -98), (24, -84), (66, -96), (84, -48), (100, 0), (76, 40), (70, 88), (18, 80), (-22, 100), (-60, 72), (-96, 60), (-82, 6)]
    d.poly(star, INK); d.poly([(x * .95, y * .95) for x, y in star], (120, 112, 116)); r = random.Random(2)
    for x, y in star: d.disc(x, y, 4.4)
    crag = [(-40, -20), (-20, -34), (18, -30), (40, -14), (44, 16), (26, 40), (-10, 44), (-36, 30)]
    for i in range(420):
        x, y = r.uniform(-86, 86), r.uniform(-86, 86)
        if math.hypot(x, y) > 56 and math.hypot(x, y) < 80 and abs(y) > 5: x, y = round(x / 5) * 5, round(y / 6) * 6; d.box(x - .7, x + .7, y - 1.6, y + 1.6, (214, 210, 200))
    d.poly([(x * 1.18, y * 1.18) for x, y in crag], (70, 62, 68)); d.poly(crag, INK); d.poly([(x * .8, y * .8) for x, y in crag], (96, 34, 34)); d.box(-20, 18, 0, 20, INK)
    for x, y, q in ((-14, 14, 6), (15, 12, 4), (33, -8, 5), (-32, -8, 5), (8, 22, 3)): d.disc(x, y, q)
    d.line([(-90, 0), (-44, 0)], 6); d.line([(44, 0), (92, 0)], 6); d.line([(0, -92), (24, -72), (-22, -58), (16, -44), (0, -30)], 5, c=(160, 60, 50))


def plan_elf(d):
    r = random.Random(5); d.disc(0, 0, 97, INK); d.disc(0, 0, 94, (150, 176, 96)); d.disc(38, 62, 15, (96, 160, 190))
    for i in range(130): a = i / 130 * math.tau; d.line([(97 * math.cos(a), 97 * math.sin(a)), (104 * math.cos(a), 104 * math.sin(a))], .9)
    for k, n in ((78, 24), (62, 17)):
        for i in range(n):
            a = i / n * math.tau + k; x, y = k * math.cos(a), k * math.sin(a)
            if math.hypot(x - 38, y - 62) > 18: d.poly([(x + 4.6 * math.cos(a + q), y + 4.6 * math.sin(a + q)) for q in (.7, 2.44, 3.84, 5.58)], (128, 84, 44))
    ring = [(42 * math.cos(i / 6 * math.tau + .3), 42 * math.sin(i / 6 * math.tau + .3)) for i in range(6)]
    for i, q in enumerate(ring): d.line([(0, 0), q], 1.6, c=(96, 62, 34)); d.line([q, ring[(i + 1) % 6]], 1.6, c=(96, 62, 34))
    for x, y in ring:
        for _ in range(14): d.disc(x + r.uniform(-7, 7), y + r.uniform(-7, 7), 4, (58, 104, 48))
        d.disc(x, y, 3.2)
    for _ in range(70): a, q = r.uniform(0, math.tau), r.uniform(0, 19); d.disc(q * math.cos(a), q * math.sin(a), 5, (46, 92, 44))
    d.disc(0, 0, 7)


rows = []
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 28)
for name, draw, plan in (("HUMAN: cathedral city on a rock", human, plan_human), ("NECROPOLIS: vampire's castle among graves", undead, plan_undead), ("ELVES: giant trees, wooden houses, walls of spikes", elf, plan_elf)):
    a, b = View(W, H + 14, H + 6), View(250, 250, 125); draw(a); plan(b)
    k = H + 14; row = Image.new("RGB", (W * 5 + k * 5, k * 5), SKY); row.paste(a.im.resize((W * 5, k * 5), Image.LANCZOS), (0, 0)); row.paste(b.im.resize((k * 5, k * 5), Image.LANCZOS), (W * 5, 0))
    ImageDraw.Draw(row).text((24, 18), name.replace(": ", "\n"), font=font, fill=INK); rows.append(row)
sheet = Image.new("RGB", (rows[0].width, sum(r.height + 8 for r in rows)), INK); y = 0
for r in rows: sheet.paste(r, (0, y)); y += r.height + 8
sheet.save(sys.argv[1])
