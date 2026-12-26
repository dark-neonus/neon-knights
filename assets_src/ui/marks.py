"""Paints the marks that fights leave on the ground, and puffs of smoke: game/battle/view/fx/marks.png, 4 x 4 tiles.
Red: cover. Green: height, or what glows. Row 1 blood, row 2 scorch, frost, cracks, magic circle, row 3 smoke, row 4 a pool, dust, thorns, leaves.   tools/art/bin/python assets_src/ui/marks.py"""
import os
import numpy as np
from scipy.ndimage import gaussian_filter as blur, distance_transform_edt as edt
from PIL import Image, ImageDraw
N = 512; OUT = 256
y, x = np.mgrid[0:N, 0:N] / N * 2 - 1; r = np.hypot(x, y); ang = np.arctan2(y, x)
def noise(cells, seed, oct=5):
    g = np.random.default_rng(seed); a = np.zeros((N, N)); k = 1.
    for o in range(oct):
        n = min(cells * 2 ** o, 256); a += np.asarray(Image.fromarray((g.random((n + 1, n + 1)) * 255).astype("uint8")).resize((N, N), Image.BICUBIC)) / 255 * k; k *= .5
    return (a - a.min()) / (a.max() - a.min())
def draw(f):
    im = Image.new("L", (N, N)); f(ImageDraw.Draw(im)); return np.asarray(im) / 255.
P = lambda a, b: ((a + 1) * N / 2, (b + 1) * N / 2)
def dot(d, a, b, s, t=1.): d.ellipse((*P(a - s, b - s * t), *P(a + s, b + s * t)), fill=255)
def splat(seed):
    g = np.random.default_rng(seed)
    def f(d):
        for _ in range(7): a, l = g.uniform(0, 6.28), g.uniform(0, .2); dot(d, np.cos(a) * l, np.sin(a) * l, g.uniform(.12, .24))
        for _ in range(int(g.integers(18, 28))): # arms that end in a drop
            a, l, w = g.uniform(0, 6.28), g.uniform(.25, .8), g.uniform(.003, .016)
            for t in np.linspace(.1, l, 26): dot(d, np.cos(a) * t, np.sin(a) * t, w * (1.5 - t / l) + .004)
            dot(d, np.cos(a) * l, np.sin(a) * l, w * g.uniform(1, 2.2))
        for _ in range(90): a, l = g.uniform(0, 6.28), g.uniform(.3, .93); dot(d, np.cos(a) * l, np.sin(a) * l, g.uniform(.004, .028))
    m = blur(draw(f), 2.5) * (1 - .55 * noise(9, seed + 50)); m = np.clip((m - .30) * 6, 0, 1); return m, np.clip(blur(m, 9) * 1.1, 0, 1)
def scorch():
    n = noise(5, 3); ray = noise(3, 8); k = np.clip(1.15 - r * 1.25 + (n - .5) * .7 + (np.sin(ang * 13 + ray * 9) * .5) * .16 * r, 0, 1)
    return np.clip(k * 1.7, 0, 1) ** 1.2 * (r < .97), np.clip(1 - np.abs(noise(9, 5) - .5) * 9, 0, 1) * np.clip(1 - r * 1.5, 0, 1)
def frost():
    def f(d):
        for i in range(14):
            a = i * 6.283 / 14 + .1 * np.sin(i * 7); l = .6 + .35 * np.sin(i * 5.3) ** 2; c, s = np.cos(a), np.sin(a); d.line([P(0, 0), P(c * l, s * l)], fill=255, width=6)
            for t in np.linspace(.18, .92, 9):
                for q in (-1, 1): w = l * .30 * (1 - t); d.line([P(c * l * t, s * l * t), P(c * l * t + np.cos(a + q * .9) * w, s * l * t + np.sin(a + q * .9) * w)], fill=230, width=3)
    m = draw(f); return np.clip(blur(m, 1.2) + (1 - np.clip(r, 0, 1)) ** .8 * .55 * noise(8, 6), 0, 1) * np.clip((1 - r) * 6, 0, 1), blur(m, 1.5)
def crack():
    g = np.random.default_rng(11)
    def f(d):
        def go(a, b, h, w, n):
            for _ in range(n):
                h += g.uniform(-.55, .55); a2, b2 = a + np.cos(h) * .11, b + np.sin(h) * .11
                d.line([P(a, b), P(a2, b2)], fill=255, width=max(2, int(w))); a, b = a2, b2; w *= .86
                if g.random() < .38 and w > 4: go(a, b, h + g.choice([-1, 1]) * .8, w * .6, n // 2)
        for i in range(7): go(0, 0, i * .9 + .2, 24, 8)
    m = blur(draw(f), 1.5) * np.clip((1 - r) * 8, 0, 1); return np.clip(m * 1.2 + blur(m, 14) * .9, 0, 1), blur(m, 2) ** 2
def circle():
    def f(d):
        for q, w in ((.94, 7), (.86, 3), (.60, 5), (.30, 4)): d.ellipse((*P(-q, -q), *P(q, q)), outline=255, width=w)
        for k in (0, 1): p = [P(np.cos(i * 2.0944 + k * 1.0472) * .86, np.sin(i * 2.0944 + k * 1.0472) * .86) for i in range(3)]; d.polygon(p, outline=255, width=4)
        g = np.random.default_rng(5)
        for i in range(24):
            a = i * 6.283 / 24; q = [P(np.cos(a + u) * v, np.sin(a + u) * v) for u, v in ((g.uniform(-.06, .06), g.uniform(.66, .82)) for _ in range(4))]; d.line(q, fill=255, width=4)
    m = draw(f); return np.clip(blur(m, 1) + blur(m, 9) * .7, 0, 1), blur(m, 1)
def puff(seed):
    g = np.random.default_rng(seed); k = np.zeros((N, N)); h = np.zeros((N, N))
    for _ in range(26):
        a, l, s = g.uniform(0, 6.28), g.uniform(0, .5) ** .8, g.uniform(.16, .36); q = np.clip(1 - np.hypot(x - np.cos(a) * l, y - np.sin(a) * l) / s, 0, 1)
        b = np.sqrt(np.clip(1 - (1 - q) ** 2, 0, 1)) * s; k = np.maximum(k, np.clip(q * 2.2, 0, 1)); h = np.maximum(h, b)
    n = noise(6, seed + 1); k = blur(k, 16); i, j = np.mgrid[0:N, 0:N]; w = lambda a, q: (a + (noise(5, seed + q) - .5) * 90).clip(0, N - 1).astype(int); i, j = w(i, 60), w(j, 61); k, h = blur(k[i, j], 2), blur(h[i, j], 3); k = k * np.clip(.1 + n * 1.5, 0, 1); gy, gx = np.gradient(blur(h, 4) * N / 2)
    lit = np.clip((-gx * -.45 - gy * -.0 + gy * .75 + .62) / np.sqrt(gx ** 2 + gy ** 2 + 1), 0, 1) # light from above
    return k * np.clip((1 - r) * 4, 0, 1), np.clip(.25 + lit * .8, 0, 1) * (.8 + .3 * n)
def pool():
    m = np.clip((1 - r * (1.32 + .35 * (noise(3, 21, 3) - .5) * 2)) * 14, 0, 1); return m, np.clip(blur(m, 12), 0, 1)
def dust(): return np.clip(1 - r, 0, 1) ** 1.4 * (.3 + .7 * noise(12, 31)), noise(12, 31)
def leaf():
    m = draw(lambda d: d.polygon([P(np.sin(t) * .34 * abs(np.sin(t / 2)) ** .5, -np.cos(t) * .9) for t in np.linspace(0, 6.283, 60)], fill=255)); v = draw(lambda d: [d.line([P(0, .8), P(0, -.8)], fill=255, width=6)] + [d.line([P(0, q), P(s * .3, q - .25)], fill=200, width=4) for q in np.linspace(-.4, .7, 6) for s in (-1, 1)])
    return blur(m, 1), np.clip(.55 + .45 * v, 0, 1) * m
tiles = [splat(1), splat(2), splat(7), splat(9), scorch(), frost(), crack(), circle(), puff(1), puff(2), puff(3), puff(4), pool(), dust(), splat(12), leaf()]
sheet = np.zeros((OUT * 4, OUT * 4, 3), "uint8")
for i, (a, b) in enumerate(tiles):
    for c, m in enumerate((a, b)): sheet[i // 4 * OUT:(i // 4 + 1) * OUT, i % 4 * OUT:(i % 4 + 1) * OUT, c] = np.asarray(Image.fromarray((np.clip(m, 0, 1) * 255).astype("uint8")).resize((OUT, OUT), Image.LANCZOS))
Image.fromarray(sheet).save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "game", "battle", "view", "fx", "marks.png"))
