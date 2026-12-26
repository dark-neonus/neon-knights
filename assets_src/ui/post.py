"""Finishes rendered pieces (cleaner shadow, light brush filter, contrast) and makes the shared textures.
Run: tools/art/bin/python assets_src/ui/post.py <render dir> <skin>   or   ... post.py shared
tools/art is made by: uv venv tools/art; uv pip install --python tools/art/bin/python scipy pillow"""
import glob, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd

UI = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + "/game/ui/art"
NO_PAINT = {"strip"}


def kuwahara(a, r):
    """Each pixel takes the calmest of its four neighbour squares: flat strokes, sharp borders."""
    best, out = None, None
    lum = a[..., :3].mean(-1)
    for sy in (-1, 1):
        for sx in (-1, 1):
            o = (sy * (r // 2 + r % 2), sx * (r // 2 + r % 2))
            box = lambda x: nd.shift(nd.uniform_filter(x, r + 1), o, order=0, mode="nearest")
            m = box(lum)
            var = box(lum * lum) - m * m
            col = np.dstack([box(a[..., i]) for i in range(a.shape[-1])])
            if best is None:
                best, out = var, col
            else:
                k = var < best
                best = np.where(k, var, best)
                out = np.where(k[..., None], col, out)
    return out


def finish(src, dst, r=2, mix=.55):
    a = np.asarray(Image.open(src).convert("RGBA"), float) / 255
    al = a[..., 3:]
    if r:
        pre = np.dstack([a[..., :3] * al, al])
        k = kuwahara(pre, r)
        rgb = np.where(k[..., 3:] > .01, k[..., :3] / np.maximum(k[..., 3:], .01), a[..., :3])
        a[..., :3] = a[..., :3] * (1 - mix) + np.clip(rgb, 0, 1) * mix
        soft = nd.gaussian_filter(a[..., :3], (1.2, 1.2, 0))
        a[..., :3] = np.clip(a[..., :3] + (a[..., :3] - soft) * .5, 0, 1)
    # The shadow plane also darkens a little far from the piece: take that haze away, and fade towards the borders.
    h, w = al.shape[:2]
    y, x = np.mgrid[0:h, 0:w]
    border = np.clip(np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)) / 10, 0, 1)
    solid = al[..., 0] > .97
    alpha = np.clip((al[..., 0] - .1) / .9, 0, 1) * np.where(solid, 1, border)
    # Narrow openings would be nearly black from the shadow of their own rim.
    shadow = np.clip(1 - a[..., :3].max(-1) / .06, 0, 1) * ~solid
    a[..., 3] = alpha * (1 - .5 * shadow)
    Image.fromarray((a * 255 + .5).astype(np.uint8)).save(dst, optimize=True)


def fbm(n, seed, base=4, octaves=6, rough=.55):
    """Noise that repeats at the borders."""
    rng = np.random.default_rng(seed)
    out, amp = np.zeros((n, n)), 1.
    for o in range(octaves):
        k = base * 2 ** o
        if k > n:
            break
        g = rng.random((k, k))
        out += amp * nd.zoom(np.pad(g, 3, "wrap"), n / k, order=3, mode="grid-wrap", grid_mode=True)[3 * n // k:3 * n // k + n, 3 * n // k:3 * n // k + n]
        amp *= rough
    lo, hi = np.percentile(out, (.5, 99.5))
    return np.clip((out - lo) / (hi - lo), 0, 1)


def flame(dst, ramp, seed=3):
    """Icon of a ball of fire; ramp: colours from the outer flame to the core."""
    n = 200
    y, x = np.mgrid[0:n, 0:n] / n
    f, g = fbm(256, seed, 4)[:n, :n], fbm(256, seed + 1, 8)[:n, :n]
    up = np.clip((.66 - y) / .6, 0, 1)
    px = x - .47 - up * .1 + (f - .5) * .42 * up ** .7 + (g - .5) * .12
    d = np.hypot(px / (1 - .82 * up ** .8), np.where(y > .62, y - .62, (y - .62) * .52)) / .3
    heat = np.clip(1.12 - d + (g - .5) * .35, 0, 1)
    k = np.clip(heat * (len(ramp) - 1) * 1.15, 0, len(ramp) - 1.001)
    i = k.astype(int)
    r = np.array(ramp, float)
    rgb = r[i] + (r[np.minimum(i + 1, len(ramp) - 1)] - r[i]) * (k - i)[..., None]
    a = np.clip(heat / .1, 0, 1)
    glow = np.clip(1 - np.hypot(x - .48, y - .55) / .46, 0, 1) ** 1.6 * .55
    al = np.maximum(a, glow)
    rgb = np.where(a[..., None] >= glow[..., None], rgb, r[1])
    Image.fromarray(np.dstack([rgb, al * 255]).clip(0, 255).astype(np.uint8)).save(dst)


FIRE = {"human": [(70, 8, 2), (190, 36, 6), (246, 110, 18), (255, 196, 70), (255, 246, 205)],
        "elf": [(60, 60, 4), (150, 130, 12), (232, 186, 40), (255, 232, 120), (255, 255, 225)],
        "necropolis": [(2, 40, 22), (8, 110, 58), (34, 200, 104), (140, 250, 170), (235, 255, 238)]}


def ink_map(dst, seed, kind):
    """Pen drawing of a battlefield for the choice of the map."""
    n, w, h = 400, 400, 330
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:n, 0:n] / n
    hgt = nd.gaussian_filter(np.pad(fbm(512, seed, 3, 5)[:n, :n], 0), 5)
    d = np.hypot(x - .5, y - .42)
    river = np.abs(y - .42 - .13 * np.sin(x * 7 + seed) - .05 * np.sin(x * 17)) if kind != "island" else np.full((n, n), 9.)
    if kind == "valley": hgt = hgt * .5 + .75 * np.clip(np.abs(y - .42) * 2 - .25, 0, 1)
    if kind == "island": hgt = hgt * .35 + .8 * np.exp(-((x - .3) ** 2 + (y - .42) ** 2) * 26) + .8 * np.exp(-((x - .7) ** 2 + (y - .42) ** 2) * 26) + .25 - np.clip(d - .3, 0, 1) * 2.4
    if kind == "border": hgt = hgt * .45 + .55 * np.exp(-((x - .62) ** 2 + (y - .35) ** 2) * 18) + .1
    if kind == "kingdoms": hgt = hgt * .55 + .45 * np.exp(-((x - .5) ** 2) * 60)
    ink = np.zeros((n, n))
    lev = hgt * 13
    gx, gy = np.gradient(lev)
    line = np.abs(lev - np.round(lev)) / np.maximum(np.hypot(gx, gy), .02)
    ink = np.maximum(ink, np.clip(1.25 - line, 0, 1) * (.3 + .55 * (hgt > .45)))
    # Hatching on the slopes away from the light.
    slope = np.clip((gx + gy) * 6 - .25, 0, 1)
    ink = np.maximum(ink, slope * (np.abs(((x - y) * n / 5) % 1 - .5) < .2) * .7)
    wash = np.zeros((n, n))
    if kind == "island":
        shore = np.abs(hgt - .3)
        ink = np.where(hgt < .3, np.clip(1 - np.abs(((hgt * 16) % 1) - .5) * 9, 0, 1) * .5 * (hgt > -.2), ink)
        ink = np.maximum(ink, np.clip(1 - shore / .012, 0, 1))
        wash = np.where(hgt < .3, .3, 0)
    else:
        ink = np.where(river < .016, 0, ink)
        ink = np.maximum(ink, np.clip(1 - np.abs(river - .018) / .0035, 0, 1))
        wash = np.where(river < .018, .4, 0)
    img = Image.fromarray(np.zeros((n, n), np.uint8))
    p = ImageDraw.Draw(img)
    for _ in range(90):   # trees
        tx, ty = rng.random(2) * [.9, .74] * n + [.05 * n, .06 * n]
        if fbm_at(hgt, tx, ty) > (.32 if kind == "island" else .2) and river[int(ty), int(tx)] > .05 and fbm_at(hgt, tx, ty) < .75:
            p.polygon([(tx - 5, ty + 5), (tx, ty - 8), (tx + 5, ty + 5)], fill=0, outline=210); p.line([(tx, ty + 5), (tx, ty + 9)], fill=210, width=1)
    def castle(cx, cy, k):
        cx, cy = cx * n, cy * n
        p.rectangle([cx - 26 * k, cy - 8 * k, cx + 26 * k, cy + 14 * k], fill=1, outline=255, width=2)
        for t in (-26, 0, 26):
            tall = 24 if t == 0 else 16
            p.rectangle([cx + (t - 7) * k, cy - tall * k, cx + (t + 7) * k, cy + 14 * k], fill=1, outline=255, width=2)
            p.polygon([(cx + (t - 9) * k, cy - tall * k), (cx + t * k, cy - (tall + 16) * k), (cx + (t + 9) * k, cy - tall * k)], fill=170, outline=255)
        p.rectangle([cx - 4 * k, cy + 3 * k, cx + 4 * k, cy + 14 * k], fill=255)
    def camp(cx, cy):
        cx, cy = cx * n, cy * n
        p.polygon([(cx - 15, cy + 10), (cx, cy - 14), (cx + 15, cy + 10)], fill=1, outline=255); p.line([(cx, cy - 14), (cx, cy - 28)], fill=255, width=2)
        p.polygon([(cx, cy - 28), (cx + 15, cy - 23), (cx, cy - 18)], fill=200)
    if kind == "border": castle(.6, .34, 1.25); camp(.16, .62)
    elif kind == "kingdoms": castle(.17, .42, .85); castle(.83, .4, .85)
    else: camp(.13 if kind == "valley" else .28, .4); camp(.87 if kind == "valley" else .72, .4)
    pen = np.asarray(img, float) / 255
    ink = np.where(pen > 0, pen * (pen > .01), ink)
    edge = np.minimum(np.minimum(x, 1 - x) * n, np.minimum(y * n, h - y * n))
    fade = np.clip((edge - 6 - 16 * fbm(512, seed + 9, 8)[:n, :n]) / 10, 0, 1)
    ink = np.clip(ink * (.75 + .5 * fbm(512, seed + 5, 16)[:n, :n]), 0, 1) * fade
    wash = nd.gaussian_filter(wash, 1.5) * fade
    tint = .13 * fade
    a = np.clip(ink * .92 + wash * .7 + tint, 0, 1)
    c = (np.array([44, 22, 9]) * ink[..., None] + np.array([72, 92, 98]) * (wash * .7)[..., None] + np.array([96, 58, 22]) * tint[..., None]) / np.maximum(ink + wash * .7 + tint, .001)[..., None]
    Image.fromarray(np.dstack([c, a * 255]).clip(0, 255).astype(np.uint8)[:h]).save(dst)


def fbm_at(a, x, y):
    return a[int(y), int(x)]


def shared():
    os.makedirs(f"{UI}/skins/shared", exist_ok=True)
    for i, kind in enumerate(("valley", "island", "border", "kingdoms"), 1):
        ink_map(f"{UI}/skins/shared/map_L0{i}.png", 20 + i, kind)
    for race, ramp in FIRE.items():
        os.makedirs(f"{UI}/skins/{race}", exist_ok=True)
        flame(f"{UI}/skins/{race}/icon_fire.png", ramp)
    out = f"{UI}/skins/shared"
    os.makedirs(out, exist_ok=True)
    n = 256
    noise = np.dstack([fbm(n, 1), fbm(n, 2, 8), fbm(n, 3, 2, 4), np.ones((n, n))])
    Image.fromarray((noise * 255).astype(np.uint8)).save(f"{out}/noise.png")
    # Soft light behind the chosen or focused object.
    y, x = np.mgrid[0:128, 0:128] - 63.5
    d = np.hypot(np.maximum(np.abs(x) - 26, 0), np.maximum(np.abs(y) - 26, 0))
    g = np.clip(1 - d / 37, 0, 1) ** 1.7
    Image.fromarray(np.dstack([np.full((128, 128, 3), 255.), g * 255]).astype(np.uint8)).save(f"{out}/glow.png")
    # Brush stroke for the kill feed: bristle streaks, ragged ends.
    w, h = 640, 80
    rng = np.random.default_rng(5)
    y, x = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    bristle = nd.gaussian_filter1d(rng.random(h), 1.2)
    bristle = (bristle - bristle.min()) / np.ptp(bristle)
    streak = nd.gaussian_filter(rng.random((h, w)), (.8, 26)); streak = (streak - streak.min()) / np.ptp(streak)
    wob = nd.gaussian_filter1d(rng.random(w), 30); wob = (wob - wob.mean()) * 6
    v = np.abs(y - .5 + wob[None, :] * .06) * 2
    left = .02 + .05 * bristle[:, None]
    right = 1 - .03 - .16 * nd.gaussian_filter1d(rng.random(h), 1.)[:, None]
    a = np.clip((.86 - v) / .12, 0, 1) * np.clip((x - left) / .015, 0, 1) * np.clip((right - x) / .05, 0, 1)
    a *= np.clip(.62 + .75 * streak - .5 * v ** 4 - .45 * np.clip((x - .7) / .3, 0, 1) * (1 - streak), 0, 1)
    img = np.dstack([np.full((h, w, 3), 255.), np.clip(a, 0, 1) * 255])
    Image.fromarray(img.astype(np.uint8)).save(f"{out}/brush.png")
    # Claw marks: u runs along the wound, v across it.
    w, h = 256, 96
    y, x = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    f = np.tile(fbm(256, 9, 8), (1, 1))[:h, :w]
    a = np.zeros((h, w))
    for cy, x0, x1, t in ((.24, .12, .8, .07), (.5, .0, 1., .115), (.77, .2, .93, .07)):
        u = np.clip((x - x0) / (x1 - x0), 0, 1)
        half = t * np.sin(np.pi * u ** .7) ** .8 * (.55 + .9 * f)
        a = np.maximum(a, np.clip((half - np.abs(y - cy - .05 * np.sin(u * 5))) / .02, 0, 1) * (u > 0) * (u < 1))
    drops = (f > .93) * .8 * np.clip(1.5 - np.abs(y - .5) * 3, 0, 1)
    a = nd.gaussian_filter(np.maximum(a, drops * np.sin(np.pi * x)), .6)
    Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(f"{out}/claw.png")


if __name__ == "__main__":
    if sys.argv[1] == "shared":
        shared()
    else:
        out = f"{UI}/skins/{sys.argv[2]}"
        os.makedirs(out, exist_ok=True)
        for f in sorted(glob.glob(sys.argv[1] + "/*.png")):
            name = os.path.basename(f)[:-4]
            if name == "key":      # broad strokes, then a little of the detail back
                a = np.asarray(Image.open(f).convert("RGB"), float) / 255
                k = kuwahara(a, 6) * .55 + kuwahara(a, 3) * .3 + a * .15
                grain = nd.gaussian_filter(np.random.default_rng(1).random(a.shape[:2]), (.7, 5)) - .5
                k = np.clip(k + grain[..., None] * .12 * (.3 + k), 0, 1)
                Image.fromarray((k * 255).astype(np.uint8)).save(f"{out}/{name}.jpg", quality=90)
            elif name.startswith("unit_"):
                a = np.asarray(Image.open(f).convert("RGB"), float) / 255
                Image.fromarray((np.clip(kuwahara(a, 2) * .6 + a * .4, 0, 1) * 255).astype(np.uint8)).save(f"{out}/{name}.jpg", quality=92)
            else:
                finish(f, f"{out}/{name}.png", 0 if name in NO_PAINT else 2)
