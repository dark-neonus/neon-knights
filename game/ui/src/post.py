"""Finishes rendered pieces (cleaner shadow, light brush filter, contrast) and makes the shared textures.
Run: tools/art/bin/python game/ui/src/post.py <render dir> <skin>   or   ... post.py shared
tools/art is made by: uv venv tools/art; uv pip install --python tools/art/bin/python scipy pillow"""
import glob, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as nd

UI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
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


def shared():
    for race, ramp in FIRE.items():
        os.makedirs(f"{UI}/skins/{race}", exist_ok=True)
        flame(f"{UI}/skins/{race}/icon_fire.png", ramp)
    out = f"{UI}/skins/shared"
    os.makedirs(out, exist_ok=True)
    n = 256
    noise = np.dstack([fbm(n, 1), fbm(n, 2, 8), fbm(n, 3, 2, 4), np.ones((n, n))])
    Image.fromarray((noise * 255).astype(np.uint8)).save(f"{out}/noise.png")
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
            finish(f, f"{out}/{name}.png", 0 if name in NO_PAINT else 2)
