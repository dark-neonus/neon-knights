"""Paints the cards of the hero's skills. First the figures: scripts/turn.sh tools/blender/blender -b -P assets_src/ui/card_scenes.py -- <folder>
then tools/art/bin/python assets_src/ui/skills.py <folder> [sheet.png]: background, light and fire around them, and brush strokes over all."""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import uniform_filter, gaussian_filter, map_coordinates
N = 512; OUT = 256
DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "game", "ui", "art", "skills")
RED, FIRE, WILD, VIO = (255, 74, 40), (255, 130, 36), (110, 235, 70), (150, 74, 255)
ICE, BOLT, SOUL, GOLD, LIFE = (120, 205, 255), (110, 150, 255), (70, 255, 140), (255, 205, 110), (255, 30, 50)
P = lambda x, y: (x * N, y * N)
y0, x0 = np.mgrid[0:N, 0:N] / N

def noise(cells, seed, oct=5):
    g = np.random.default_rng(seed); a = np.zeros((N, N)); k = 1.
    for o in range(oct): n = min(cells * 2 ** o, 256); a += np.asarray(Image.fromarray((g.random((n + 1, n + 1)) * 255).astype("uint8")).resize((N, N), Image.BICUBIC)) / 255 * k; k *= .55
    return (a - a.min()) / (a.max() - a.min())
def blur(a, r): return gaussian_filter(a, r * N / 256)
def kuwahara(a, r):
    """Flat strokes with sharp edges, as from a brush."""
    s = 2 * r + 1; best = None; low = None; lum = a.mean(2)
    m = np.stack([uniform_filter(a[..., c], s) for c in range(3)], -1); v = uniform_filter(lum ** 2, s) - uniform_filter(lum, s) ** 2
    for i, j in ((r, r), (r, -r), (-r, r), (-r, -r), (0, r), (0, -r), (r, 0), (-r, 0)):
        q, w = np.roll(m, (i, j), (0, 1)), np.roll(v, (i, j), (0, 1))
        if best is None: best, low = q.copy(), w.copy()
        else: k = w < low; best[k] = q[k]; low = np.minimum(low, w)
    return best

class Card:
    def __init__(s, name, colour, seed, sky=.5, glow=(.5, .42), power=1.):
        s.name, s.seed, c = name, seed, np.array(colour) / 255; s.c = c; n = noise(3, seed); r = np.hypot(x0 - glow[0], y0 - glow[1])
        s.a = c * (.03 + power * (np.clip(1 - r * 1.35, 0, 1) ** 1.5 * (.30 + .85 * n))[..., None] * sky * 1.5) + np.array([.014, .012, .02])
        streak = np.clip(noise(4, seed + 7) * 1.6 - .75, 0, 1) * np.clip(1.15 - r * 1.2, 0, 1); s.a += (c * .5 + .06) * streak[..., None] * .55 * power
        s.a *= (1 - .75 * np.clip((y0 - .74) * 4, 0, 1))[..., None]; s.f = np.asarray(Image.open(f"{SRC}/{name}.png").convert("RGBA").resize((N, N), Image.LANCZOS)) / 255.
    def mask(s, f): im = Image.new("L", (N, N)); f(ImageDraw.Draw(im)); return np.asarray(im.filter(ImageFilter.GaussianBlur(1))) / 255.
    def light(s, f, colour, wide=9, power=1.):
        m = s.mask(f) if callable(f) else f; c = np.array(colour) / 255
        s.a += c * (blur(m, wide) * 1.1 + blur(m, wide * 2.6) * .8)[..., None] * power + (c * .7 + .45) * (blur(m, 1.2) ** 1.3)[..., None] * power
    def flame(s, cx, cy, w, h, colour, seed=1):
        n = noise(7, s.seed * 7 + seed); v = (cy - y0) / h; u = (x0 - cx + (n - .5) * .22 * np.clip(v, 0, 1)) / (w * np.clip(1.05 - v, 0, 2) ** .8 * np.clip(v * 6 + .35, 0, 1) ** .5 + 1e-4)
        k = np.clip(1 - np.abs(u), 0, 1) * (v > -.08) * np.clip((1.02 - v) * 3, 0, 1) * np.clip(1.5 - n * v * 1.7, 0, 1); c = np.array(colour) / 255
        s.a = s.a * (1 - np.clip(k * 1.4, 0, .9))[..., None] + c * (k ** .7 * 1.25)[..., None] + np.array([1, .85, .55]) * (np.clip(k - .45, 0, 1) * 1.5)[..., None] + c * blur(k, 16)[..., None] * .7
    def smoke(s, colour, k, seed, low=0., high=1.):
        m = np.clip(noise(4, s.seed + seed) * 1.9 - .65, 0, 1) * np.clip((y0 - low) * 6, 0, 1) * np.clip((high - y0) * 6, 0, 1) * k; s.a = s.a * (1 - m[..., None]) + np.array(colour) / 255 * m[..., None]
    def sparks(s, n, colour, box=(.1, .1, .9, .9), size=1.):
        g = np.random.default_rng(s.seed)
        def f(d):
            for _ in range(n): x, y, r = g.uniform(box[0], box[2]), g.uniform(box[1], box[3]), g.uniform(.002, .007) * size; d.ellipse((*P(x - r, y - r), *P(x + r, y + r)), fill=255)
        s.light(f, colour, 3)
    def figure(s, power=1., rim=.7, shift=0., tone=None):
        """Puts the figure on the card, with a dark edge around it so it stands out."""
        f = np.roll(s.f, int(shift * N), 1); m = f[..., 3]; s.a *= (1 - .55 * np.clip(blur(m, 7) * 1.4, 0, 1))[..., None]; b = f[..., :3] ** 2.0 * 1.9 * power
        if tone is not None: s.a += np.array(tone) / 255 * (np.clip(m - blur(m, 6) * .55, 0, 1))[..., None] * power * .8; return
        e = np.clip(m - blur(m, 2.2), 0, 1)[..., None]; s.a = s.a * (1 - m[..., None]) + b * m[..., None] + s.c * e * rim
    def save(s):
        a = s.a + blur3(np.clip(s.a - .65, 0, 2), 6) * .55; a = 1 - np.exp(-a * 1.6); w = (noise(28, 5, 3) - .5) * 5; i, j = np.mgrid[0:N, 0:N].astype(float); a = np.stack([map_coordinates(a[..., c], [i + w, j - w], order=1, mode="nearest") for c in range(3)], -1)
        p = kuwahara(kuwahara(a, 4), 2); a = p * .78 + a * .22; a += np.clip(a - blur3(a, 2.2), -.3, .3) * .9 # strokes, then crisp again
        a *= (.95 + .10 * noise(60, 77, 2))[..., None]; r = np.maximum(np.abs(x0 - .5), np.abs(y0 - .5)); a *= (1 - np.clip(r - .38, 0, .12) * 5.2)[..., None]
        Image.fromarray((np.clip(a, 0, 1) * 255).astype("uint8")).resize((OUT, OUT), Image.LANCZOS).save(os.path.join(DIR, s.name + ".png"))
def blur3(a, r): return np.stack([blur(a[..., c], r) for c in range(3)], -1)
def arc(d, cx, cy, r, a, b, w, flat=1.):
    o, i = [], []
    for t in np.linspace(0, 1, 60): g = math.radians(a + (b - a) * t); q = w * math.sin(math.pi * t) ** .7; o.append(P(cx + math.cos(g) * (r + q), cy + math.sin(g) * (r + q) * flat)); i.append(P(cx + math.cos(g) * (r - q), cy + math.sin(g) * (r - q) * flat))
    d.polygon(o + i[::-1], fill=255)
def bolt(d, a, b, w, seed, forks=3):
    g = np.random.default_rng(seed); n = 9; q = []
    for i in range(n + 1): t = i / n; o = g.uniform(-.06, .06) * (0 < i < n); dx, dy = b[0] - a[0], b[1] - a[1]; l = math.hypot(dx, dy); q.append((a[0] + dx * t - dy / l * o, a[1] + dy * t + dx / l * o))
    for i in range(n): d.line([P(*q[i]), P(*q[i + 1])], fill=255, width=max(1, int(w * N * (1 - .5 * i / n))))
    for _ in range(forks):
        i = g.integers(2, n - 1); h = math.atan2(b[1] - a[1], b[0] - a[0]) + g.choice([-1, 1]) * g.uniform(.5, .9); c = q[i]
        for _ in range(3): e = (c[0] + math.cos(h) * .06, c[1] + math.sin(h) * .06); d.line([P(*c), P(*e)], fill=255, width=max(1, int(w * N * .4))); c = e; h += g.uniform(-.6, .6)
def ball(d, x, y, r, flat=1.): d.ellipse((*P(x - r, y - r * flat), *P(x + r, y + r * flat)), fill=255)
def hoop(d, x, y, r, flat, w): d.ellipse((*P(x - r, y - r * flat), *P(x + r, y + r * flat)), outline=255, width=w)

def steel(c): c.light(lambda d: [d.line([P(.5, .5), P(.5 + math.cos(a) * .5, .5 + math.sin(a) * .5)], fill=255, width=4) for a in np.linspace(.2, 6.4, 15)], RED, 6, .45); c.figure(1.4); c.light(lambda d: [d.polygon([P(.72, .10), P(.735, .20), P(.72, .30), P(.705, .20)], fill=255), d.polygon([P(.62, .2), P(.72, .188), P(.82, .2), P(.72, .212)], fill=255)], (255, 235, 200), 6)
def thirst(c): c.figure(1.25); c.light(lambda d: [ball(d, .13, .60, .02), ball(d, .17, .73, .03), ball(d, .86, .70, .026), ball(d, .82, .84, .036)], LIFE, 5, .7)
def execute(c): c.light(lambda d: ball(d, .5, .42, .33), RED, 12, .55); c.figure(.9); c.light(lambda d: arc(d, .42, .52, .42, 200, 330, .016), (255, 170, 110), 7, .9)
def leap(c): c.figure(1.15); c.light(lambda d: [hoop(d, .5, .88, r, .22, 8) for r in (.18, .32, .45)], FIRE, 7, .9); c.light(lambda d: [d.line([P(x, .97), P(.5 + (x - .5) * .7, .70)], fill=255, width=4) for x in np.linspace(.12, .88, 9)], RED, 5, .5)
def split(c):
    c.light(lambda d: [bolt(d, (.52, .80), (.52 + math.cos(a) * .55, .80 + math.sin(a) * .22), .022, int(a * 90), 2) for a in np.linspace(.1, 6.3, 9)], FIRE, 8); c.figure(1.2); c.light(lambda d: ball(d, .52, .82, .06, .4), (255, 200, 120), 9); c.sparks(40, FIRE, (.1, .4, .9, .85), 1.6)
def giant(c): c.figure(1.15); c.smoke((40, 14, 10), .6, 3, .8); c.sparks(24, FIRE, (.05, .5, .95, .95), 1.3)
def banner(c): c.figure(1.2); c.light(lambda d: hoop(d, .5, .90, .42, .18, 7), GOLD, 7, .8); c.sparks(24, GOLD)
def ember(c): c.flame(.5, .47, .27, .44, (255, 80, 12)); c.figure(1.2); c.flame(.5, .32, .15, .27, (255, 150, 40), 4); c.sparks(34, FIRE)
def brand(c): c.flame(.56, .95, .30, .85, (255, 70, 10)); c.figure(1.5); c.flame(.52, .74, .13, .60, (255, 110, 20), 5); c.sparks(26, FIRE)
def phoenix(c): c.flame(.5, 1.0, .40, .6, (255, 70, 10)); c.figure(1.25); c.sparks(40, GOLD)
def lightning(c): c.light(lambda d: bolt(d, (.78, -.02), (.50, .42), .034, 5, 5), BOLT, 11); c.figure(.8, 1.2); c.light(lambda d: [bolt(d, (.50, .40), (.14, .95), .020, 9, 3), bolt(d, (.52, .42), (.86, .92), .017, 21, 3), bolt(d, (.20, -.02), (.42, .36), .014, 31, 2)], BOLT, 8, .9); c.sparks(26, (190, 215, 255))
def nova(c): c.light(lambda d: hoop(d, .5, .83, .44, .26, 9), ICE, 9, .8); c.figure(1.35); c.sparks(50, (220, 240, 255))
def rain(c):
    c.figure(.9)
    for x, y, r in ((.34, .42, .125), (.70, .24, .075), (.16, .16, .055), (.56, .70, .055)):
        t = np.clip(((x0 - x) * .55 + (y0 - y) * -.83) / (r * 4.6), 0, 1); o = np.abs((x0 - x) * .83 + (y0 - y) * .55) / (r * (1.05 - t) + 1e-3); k = np.clip(1.1 - o, 0, 1) * (t > 0) * (1 - t) * (.6 + .8 * noise(9, int(x * 99)))
        c.a = c.a * (1 - np.clip(k * 1.5, 0, .9))[..., None] + np.array([1.2, .40, .07]) * k[..., None] * 1.7 + np.array([1, .8, .4]) * (np.clip(k - .45, 0, 1) * 1.6)[..., None]
        m = c.mask(lambda d: d.polygon([P(x + math.cos(a) * r * (.86 + .2 * math.sin(a * 5 + x * 9)), y + math.sin(a) * r * (.86 + .2 * math.cos(a * 4))) for a in np.linspace(0, 6.28, 24)], fill=255)); h = np.clip(.5 + (x - x0) * 3 / r * .1 + (y0 - y) / r * .6, 0, 1); crack = np.clip(1 - np.abs(noise(9, 12) - .5) * 14, 0, 1)
        c.a = c.a * (1 - m[..., None]) + (np.array([.10, .05, .035]) + np.array([1.5, .5, .1]) * (h ** 2 * .6 + crack)[..., None]) * m[..., None]
    c.flame(.62, .98, .2, .3, (255, 80, 12), 3); c.sparks(30, FIRE)
def tornado(c):
    v = np.clip((y0 - .06) / .86, 0, 1); w = .46 * (1 - v) ** 1.15 + .06; cx = .5 + .06 * np.sin(v * 5.); u = (x0 - cx) / w; k = np.clip(1.08 - np.abs(u), 0, 1) ** .55 * (y0 > .05) * (y0 < .95)
    s = np.arcsin(np.clip(u, -1, 1)); band = np.sin(s * 2.2 + v * 34 + noise(6, 3) * 5) * .5 + .5; col = np.array([1.0, .93, .84])[None, None] * (.26 + .95 * band ** 1.5 * np.clip(.75 - u * .5, .1, 1.3))[..., None]
    c.a = c.a * (1 - k[..., None] * .95) + col * k[..., None]; c.light(lambda d: hoop(d, .53, .92, .22, .25, 8), GOLD, 9, .5); c.figure(1.3); c.light(lambda d: bolt(d, (.40, .12), (.52, .70), .010, 4, 3), BOLT, 7, .8); c.sparks(26, GOLD, (.2, .5, .8, .95))
def voice(c):
    c.light(lambda d: [arc(d, .5, .30, r, 190 + r * 60, 350 - r * 60, .008) for r in (.18, .27, .36, .45)], WILD, 6, .8); c.figure(1.25); c.sparks(40, (190, 255, 130), size=1.4)
def well(c): c.figure(1.35); c.light(lambda d: ball(d, .5, .42, .15, .5), (70, 140, 255), 15, .55); c.light(lambda d: [d.line([P(x, .42), P(x, .42 - h)], fill=255, width=4) for x, h in ((.36, .2), (.44, .34), (.52, .27), (.60, .36), (.66, .18))], (90, 160, 255), 6, .7); c.sparks(30, (170, 210, 255), (.25, .05, .75, .5), 1.4)
def archers(c): c.figure(1.35); c.light(lambda d: [d.line([P(x, y), P(x + .20, y - .22)], fill=255, width=5) for x, y in ((.06, .30), (.64, .22), (.78, .42))], WILD, 5, .9); c.sparks(24, (190, 255, 130))
def mire(c): c.figure(1.4); c.light(lambda d: [hoop(d, .47, .72, r, .30, 5) for r in (.17, .27, .38)], (150, 190, 50), 6, .5); c.smoke((44, 62, 20), .55, 5, .60)
def thorns(c): c.figure(1.6); c.sparks(16, (190, 255, 110))
def charge(c): c.figure(1.3); c.light(lambda d: [d.line([P(.02, y), P(.28 + .1 * (i % 3), y - .02)], fill=255, width=4) for i, y in enumerate(np.linspace(.2, .85, 8))], (130, 240, 255), 5, .7); c.smoke((40, 90, 70), .55, 4, .78)
def guardian(c): c.figure(1.3); c.sparks(30, (190, 255, 110)); c.smoke((24, 44, 14), .5, 6, .84)
def evade(c):
    for i in range(3): c.figure(.35 + .22 * i, shift=-.36 + .12 * i, tone=VIO)
    c.figure(1.25)
def stab(c): c.light(lambda d: arc(d, .42, .42, .36, 100, 260, .02), VIO, 9, .8); c.figure(1.5); c.light(lambda d: [d.polygon([P(x, y - .06), P(x + .022, y + .01), P(x, y + .035), P(x - .022, y + .01)], fill=255) for x, y in ((.38, .84), (.46, .93), (.31, .95))], LIFE, 4, .9)
def blink(c):
    c.light(lambda d: hoop(d, .28, .50, .19, 2.0, 15), VIO, 11); m = np.clip((x0 - .26) * 7, 0, 1); c.f = c.f.copy(); c.f[..., 3] *= m; c.figure(1.3); c.light(lambda d: [d.line([P(.10, y), P(.50, y - .01)], fill=255, width=4) for y in np.linspace(.2, .84, 7)], VIO, 6, .6); c.sparks(30, (210, 160, 255), (.1, .1, .5, .9))
def drain(c): c.figure(1.2); c.light(lambda d: [bolt(d, a, (.5, .52), .017, i + 3, 1) for i, a in enumerate(((.02, .20), (.0, .75), (.98, .15), (1., .70), (.2, 1.), (.8, 1.)))], LIFE, 7, .9); c.light(lambda d: ball(d, .5, .52, .035), (255, 120, 120), 13)
def mirror(c): c.figure(1.25); c.sparks(24, (200, 160, 255))
def fog(c): c.light(lambda d: ball(d, .52, .30, .17), VIO, 22, .5); c.figure(1.); c.smoke((92, 70, 130), .85, 3, .38); c.smoke((46, 34, 74), .9, 8, .62); c.smoke((120, 96, 160), .5, 12, .2, .6); c.light(lambda d: [ball(d, .49 + s * .013, .265, .006) for s in (-1, 1)], (230, 190, 255), 5, 1.2)
def raising(c): c.light(lambda d: ball(d, .5, .55, .40, .55), SOUL, 22, .75); c.figure(1.3); c.sparks(36, SOUL, (.1, .1, .9, .8), 1.3)
def wings(c): c.light(lambda d: ball(d, .5, .36, .16), GOLD, 22, .7); c.figure(1.35); c.sparks(30, GOLD, size=1.2)
def heal(c): c.light(lambda d: ball(d, .5, .46, .26), GOLD, 26, .8); c.figure(1.3); c.light(lambda d: [hoop(d, .5, y, r, .24, 6) for y, r in ((.88, .34), (.66, .27), (.44, .20))], (255, 225, 140), 7, .7); c.light(lambda d: [d.line([P(x, y), P(x, y - .13)], fill=255, width=5) for x, y in ((.16, .62), (.27, .88), (.74, .84), (.85, .55), (.68, .34), (.32, .36))], (255, 240, 180), 5, .9); c.sparks(40, (255, 240, 190))
def haste(c): c.light(lambda d: ball(d, .66, .5, .2), (120, 190, 255), 26, .5); c.figure(1.4); c.light(lambda d: [d.line([P(x, y), P(x + w, y - w * .06)], fill=255, width=6) for x, y, w in ((.02, .24, .34), (.0, .40, .24), (.04, .56, .38), (.01, .72, .28), (.08, .86, .42))], (190, 230, 255), 6, .9); c.sparks(24, (210, 235, 255), (.05, .15, .5, .9))

ALL = [(RED, [steel, thirst, execute, leap, split, giant, banner]), (FIRE, [ember, brand, phoenix, lightning, nova, rain, tornado]), (WILD, [voice, well, archers, mire, thorns, charge, guardian]), (VIO, [evade, stab, blink, drain, mirror, fog, raising]), (GOLD, [wings, heal, haste])]
CARDS = [(c, f) for c, fs in ALL for f in fs]; OWN = {"lightning": BOLT, "nova": ICE, "drain": LIFE, "raising": SOUL, "well": (50, 140, 220), "charge": (70, 220, 190), "tornado": (200, 140, 70)} # their own light inside the branch
def one(i): c, f = CARDS[i]; k = Card(f.__name__, OWN.get(f.__name__, c), i + 1); f(k); k.save()
SRC = sys.argv[1] if len(sys.argv) > 1 else "."
if __name__ == "__main__":
    from multiprocessing import Pool
    have = [i for i, (_, f) in enumerate(CARDS) if os.path.exists(f"{SRC}/{f.__name__}.png")]; print("without a figure:", [f.__name__ for i, (_, f) in enumerate(CARDS) if i not in have])
    with Pool(2) as pool: pool.map(one, have)
    if len(sys.argv) > 2: # at 160 and at the 64 pixels of the book
        sheet = Image.new("RGB", (7 * 164, 5 * 164 + 5 * 68))
        for n, i in enumerate(have):
            im = Image.open(os.path.join(DIR, CARDS[i][1].__name__ + ".png")); sheet.paste(im.resize((160, 160), Image.LANCZOS), (i % 7 * 164, i // 7 * 164)); sheet.paste(im.resize((64, 64), Image.LANCZOS), (i % 14 * 68, 5 * 164 + i // 14 * 68))
        sheet.save(sys.argv[2])
