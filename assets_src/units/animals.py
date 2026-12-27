"""Creatures with a picture of their own: base meshes from animals/, painting on their UVs, the file beasts.png."""
import os, subprocess, tempfile
import numpy as np
import atlas
HERE = os.path.dirname(os.path.abspath(__file__)) + "/animals/"


def base(name):
    d = np.load(HERE + name + ".npz")
    return {k: d[k].astype(int if k == "f" else float) for k in d.files}


def png(path, a):
    h, w, n = a.shape
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", {3: "rgb24", 4: "rgba"}[n], "-s", f"{w}x{h}", "-i", "-", path], input=(np.clip(a, 0, 1) * 255).astype("u1").tobytes(), check=True)


def picture(name, size=1024):
    return atlas.load(HERE + name + ".png", size)


def onto(uv, f, size, *corner):
    """Spreads values of corners (faces, 3, k) over the picture. Returns them per pixel and which pixels are covered."""
    n = sum(c.shape[2] for c in corner)
    val, out, seen = np.concatenate(corner, 2), np.zeros((size, size, n)), np.zeros((size, size), bool)
    q = uv * size - .5
    for t in range(len(f)):
        (x0, y0), (x1, y1), (x2, y2) = q[t]
        d = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(d) < 1e-9:
            continue
        lo, hi = np.floor(q[t].min(0) - 1).astype(int), np.ceil(q[t].max(0) + 1).astype(int)
        X, Y = np.meshgrid(np.arange(max(lo[0], 0), min(hi[0], size - 1) + 1), np.arange(max(lo[1], 0), min(hi[1], size - 1) + 1))
        b1, b2 = ((X - x0) * (y2 - y0) - (x2 - x0) * (Y - y0)) / d, ((x1 - x0) * (Y - y0) - (X - x0) * (y1 - y0)) / d
        ok = (b1 > -.02) & (b2 > -.02) & (b1 + b2 < 1.02)
        a, b = b1[ok][:, None], b2[ok][:, None]
        out[Y[ok], X[ok]] = (1 - a - b) * val[t, 0] + a * val[t, 1] + b * val[t, 2]
        seen[Y[ok], X[ok]] = True
    return out, seen


def bleed(rgb, seen, steps=12):
    """Carries the colour over the seams of the UV islands."""
    rgb, seen = rgb.copy(), seen.copy()
    for _ in range(steps):
        s, n = np.zeros_like(rgb), np.zeros(seen.shape)
        for ax, k in ((0, 1), (0, -1), (1, 1), (1, -1)):
            r = np.roll(seen, k, ax)
            s += np.roll(rgb, k, ax) * r[..., None]
            n += r
        new = ~seen & (n > 0)
        rgb[new] = s[new] / n[new][:, None]
        seen |= new
    rgb[~seen] = rgb[seen].mean(0) if seen.any() else 0
    return rgb


def write_pictures(path, pictures, hero):
    """pictures: up to six arrays (1024, 1024, 3 or 4), fourth channel = colour of the side. hero: letter of the people whose hero gets the last row."""
    a = np.zeros((4096, 2048, 4))
    with tempfile.TemporaryDirectory() as d:  # the painter needs PIL, which Blender lacks
        subprocess.run(["python3", HERE + "../hero_paint.py", hero, d + "/hero.png"], check=True)
        sheet = atlas.load(d + "/hero.png", 2048)
    a[3072:, :, :3], a[3072:, :, 3] = sheet[:1024, :, :3], sheet[1024:, :, 0]
    for i, p in enumerate(pictures):
        if p is not None:
            x, y = (i % 2) * 1024, (i // 2) * 1024
            a[y:y + 1024, x:x + 1024, :p.shape[2]] = p
    a[..., 3] = 1 - .8 * a[..., 3]
    png(path, a)


lum = lambda c: (c @ [.3, .59, .11])[..., None]


def horse_white():
    c = picture("horse")
    l = lum(c)
    k = np.clip((l - l.mean()) * .75 + .80, .22, 1.0)
    return np.clip(k * [1.0, .985, .95] * (1 - .10 * (c[..., :1] - c[..., 2:3])), 0, 1)


def horse_black(p):
    """Dead black hide that has worn through to the bone over the ribs and on the face."""
    c = picture("horse")
    l = lum(c)
    out = (l * .30 + .015) * np.array([.92, .90, 1.08])
    pos, seen = onto(p["uv"], p["f"], 1024, p["v"][p["f"]])
    x, y, z = np.moveaxis(pos, -1, 0)
    r = np.random.default_rng(3)
    n = atlas.noise(1024, 7, r) * .6 + atlas.noise(1024, 40, r) * .4
    side = np.clip((.36 - np.abs(z + .02)) * 9, 0, 1) * np.clip((1.36 - y) * 9, 0, 1) * np.clip((y - 1.0) * 12, 0, 1) * np.clip((n - .36) * 9, 0, 1)
    rib = np.clip(np.sin((z + .28 * (y - 1.2)) * 74) * 1.5 + .35, 0, 1)
    raw = np.array([.10, .035, .035]) * (1 - rib[..., None]) + np.array([.60, .56, .46]) * rib[..., None] * (.6 + .6 * n[..., None])
    side = (side * seen)[..., None]
    return np.clip(out * (1 - side) + raw * side, 0, 1)
