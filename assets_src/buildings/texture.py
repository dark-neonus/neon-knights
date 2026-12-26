"""Painted trim sheet, one per race: 1024 x 4096 pixels, 256 pixels per metre. Every strip repeats every 4 m along U.
RGB = colour, A = 1 - 0.8 * team tint (same rule as the soldiers' atlas). Also writes a normal map and a small glow map."""
import subprocess
import numpy as np

W, H, PPM = 1024, 4096, 256
STRIPS = {}  # light strips stay away from both ends, because the sheet also wraps along V
y = 0
for name, h in (("stone", 768), ("big", 512), ("trim", 128), ("core", 256), ("floor", 256), ("wood", 256), ("log", 128), ("roof", 512), ("plaster", 256), ("cloth", 128),
                ("leaf", 256), ("thatch", 192), ("accent", 128), ("glow", 64), ("glass", 128), ("metal", 128)):
    STRIPS[name] = (y, h)
    y += h
NAMES = list(STRIPS)

PAL = {
    "H": dict(stone=(.82, .775, .69), stone_b=(.755, .735, .70), big=(.64, .60, .54), trim=(.92, .88, .79), gap=(.45, .40, .335), core=(.50, .44, .37), floor=(.56, .52, .46),
              wood=(.45, .29, .16), log=(.36, .235, .14), roof=(.12, .27, .60), roof_tint=.0, plaster=(.83, .76, .62), cloth=(.64, .63, .62), leaf=(.235, .335, .13),
              thatch=(.72, .56, .29), accent=(.80, .58, .22), metal=(.30, .31, .35), glass=(1.0, .72, .30), glow=(1.0, .75, .35), edge=1.0),
    "N": dict(stone=(.225, .205, .240), stone_b=(.190, .185, .215), big=(.165, .150, .178), trim=(.39, .355, .41), gap=(.05, .05, .065), core=(.20, .185, .20), floor=(.23, .225, .25),
              wood=(.22, .175, .16), log=(.18, .145, .135), roof=(.185, .165, .265), roof_tint=.0, plaster=(.36, .345, .33), cloth=(.60, .58, .60), leaf=(.24, .27, .20),
              thatch=(.36, .33, .26), accent=(.80, .755, .60), metal=(.17, .17, .20), glass=(1.0, .15, .06), glow=(1.0, .22, .07), edge=1.5),
    "E": dict(stone=(.77, .755, .68), stone_b=(.69, .73, .66), big=(.62, .625, .55), trim=(.60, .44, .25), gap=(.24, .17, .10), core=(.60, .56, .45), floor=(.68, .665, .56),
              wood=(.60, .41, .235), log=(.47, .355, .235), roof=(.31, .40, .15), roof_tint=.0, plaster=(.88, .84, .70), cloth=(.66, .66, .62), leaf=(.27, .39, .13),
              thatch=(.46, .50, .20), accent=(.88, .70, .32), metal=(.62, .54, .34), glass=(1.0, .62, .20), glow=(1.0, .72, .30), edge=.8)}


def noise(h, w, cy, cx, rng):
    """Smooth noise in 0..1, repeating along U."""
    g = rng.random((cy + 2, cx))
    a, b = np.arange(h) * cy / h, np.arange(w) * cx / w
    i, k = a.astype(int), b.astype(int)
    f, e = a - i, b - k
    f, e = (f * f * (3 - 2 * f))[:, None], e * e * (3 - 2 * e)
    return (g[i][:, k] * (1 - e) + g[i][:, (k + 1) % cx] * e) * (1 - f) + (g[i + 1][:, k] * (1 - e) + g[i + 1][:, (k + 1) % cx] * e) * f


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def blocks(h, rows, widths, base, alt, gap, rng, edge=1.0, wobble=7, joint=5, rough=1.0, tones=(.80, 1.16)):
    """Courses of hewn stone with bright worn edges. rows = course heights in pixels, widths = (min, max) stone length."""
    yy, xx = np.mgrid[0:h, 0:W].astype(float)
    xw = xx + (noise(h, W, max(h // 40, 1), 26, rng) - .5) * wobble * 2
    yw = yy + (noise(h, W, max(h // 40, 1), 18, rng) - .5) * wobble * 2
    top = np.r_[0, np.cumsum(rows)] * h / sum(rows)
    row = np.clip(np.searchsorted(top, yw.ravel(), side="right").reshape(h, W) - 1, 0, len(rows) - 1)
    d, side, tone, hue = np.zeros((h, W)), np.zeros((h, W)), np.zeros((h, W)), np.zeros((h, W))
    for r in range(len(rows)):
        n = max(2, int(round(W / rng.uniform(*widths))))
        cut = np.cumsum(rng.uniform(.62, 1.38, n))
        cut = cut / cut[-1] * W
        m = row == r
        x = (xw[m] + rng.uniform(0, W)) % W
        k = np.searchsorted(cut, x, side="right") % n
        lo = np.r_[0, cut[:-1]][k]
        l, rr, t, b = x - lo, cut[k] - x, yw[m] - top[r], top[r + 1] - yw[m]
        ax, ay = np.minimum(l, rr), np.minimum(t, b)
        q = 15.0
        corner = (ax < q) & (ay < q)
        d[m] = np.where(corner, q - np.hypot(q - ax, q - ay), np.minimum(ax, ay))
        side[m] = np.where(np.minimum(l, t) < np.minimum(rr, b), 1.0, -1.0)
        tone[m], hue[m] = rng.uniform(*tones, n)[k], rng.random(n)[k]
    body = step(joint - 2, joint + 3, d)
    rim = body * (1 - step(joint + 3, joint + 11, d))
    soft = noise(h, W, max(h // 90, 1), 9, rng) * .6 + noise(h, W, max(h // 28, 1), 36, rng) * .4
    streak = noise(h, W, max(h // 170, 1), 110, rng)
    chip = (noise(h, W, h // 14, 72, rng) > .84) * body
    shade = tone * (.84 + .24 * soft + .10 * streak * rough) * (1 + rim * edge * np.where(side > 0, .36, -.16)) * (1 - .12 * chip)
    col = np.array(base) * (1 - hue[..., None]) + np.array(alt) * hue[..., None]
    rgb = np.array(gap) * (.8 + .4 * soft[..., None]) * (1 - body[..., None]) + col * shade[..., None] * body[..., None]
    return rgb, step(joint - 3, joint + 12, d) * (.8 + .2 * tone) - .08 * chip


def rubble(h, base, gap, rng):
    """Broken masonry seen inside a breach."""
    yy, xx = np.mgrid[0:h, 0:W].astype(float)
    n = h * W // 2300
    p, tone = np.c_[rng.uniform(0, W, n), rng.uniform(0, h, n)], rng.uniform(.62, 1.2, n)
    d1, d2, own = np.full((h, W), 1e9), np.full((h, W), 1e9), np.zeros((h, W), int)
    for i, (px, py) in enumerate(p):
        dx = np.abs(xx - px)
        e = np.hypot(np.minimum(dx, W - dx) * .85, yy - py)
        near = e < d1
        d2 = np.where(near, d1, np.minimum(d2, e))
        own = np.where(near, i, own)
        d1 = np.where(near, e, d1)
    d = d2 - d1
    body, rim = step(3, 7, d), step(3, 7, d) * (1 - step(7, 14, d))
    soft = noise(h, W, h // 24, 40, rng)
    rgb = np.array(base) * (tone[own] * (.75 + .4 * soft) * (1 + .22 * rim))[..., None] * body[..., None] + np.array(gap) * 1.25 * (1 - body[..., None])
    return rgb, step(2, 16, d) * tone[own]


def planks(h, count, base, rng, round_=False):
    yy, xx = np.mgrid[0:h, 0:W].astype(float)
    ph = h / count
    k = np.clip((yy // ph).astype(int), 0, count - 1)
    t = yy - k * ph
    grain = noise(h, W, h // 5, 7, rng) * .55 + noise(h, W, h // 3, 22, rng) * .45
    line = (np.abs(noise(h, W, h // 9, 9, rng) - .5) < .035)
    tone = rng.uniform(.82, 1.15, count)[k]
    d = np.minimum(t, ph - 1 - t)
    shade = tone * (.72 + .5 * grain) * (1 - .30 * line)
    if round_:
        shade *= .72 + .42 * noise(h, W, h // 10, 60, rng)
        height = grain * .8
    else:
        shade *= 1 - .55 * (d < 3) + .22 * ((d >= 3) & (d < 7) & (t < ph / 2))
        height = step(1, 6, d) * .8 + grain * .2
    return np.array(base) * shade[..., None], height


def tiles(h, rows, cols, base, rng, kind):
    """Roof covering: overlapping rows of tiles. kind: round (Human), jagged (Necropolis), leaf (Elf)."""
    yy, xx = np.mgrid[0:h, 0:W].astype(float)
    rh, cw = h / rows, W / cols
    rgb, hgt = np.zeros((h, W, 3)), np.zeros((h, W))
    done = np.zeros((h, W), bool)
    for r in range(-2, rows + 1):  # from the top row, drawn last to first so that upper rows cover lower ones
        x = (xx + (r % 2) * cw / 2) / cw
        c = np.floor(x).astype(int) % cols
        fx = np.abs(x - np.floor(x) - .5) * 2
        rnd = np.random.default_rng((r % rows) * 977 + 5)
        jag, tone = rnd.uniform(-.12, .12, cols)[c], rnd.uniform(.78, 1.2, cols)[c]
        lip = {"round": 1.34 - .34 * fx ** 2.6, "jagged": 1.20 + .22 * (1 - fx) + jag, "leaf": 1.55 - .55 * fx ** 1.3}[kind]
        fy = (yy - r * rh) / rh
        inside = (fy >= 0) & (fy < lip) & ~done
        d = (lip - fy) * rh
        shade = tone * (.62 + .45 * np.clip(fy, 0, 1.3)) * (1 + .38 * ((d < 9) & (d > 2)) - .5 * (d <= 2)) * (1 - .38 * step(.86, 1.0, fx) * (fy < 1))
        if kind == "leaf":
            shade *= 1 + .22 * (fx < .07)
        rgb[inside] = (np.array(base) * shade[..., None])[inside]
        hgt[inside] = np.clip(fy * .7, 0, 1)[inside]
        done |= inside
    return rgb * (.84 + .32 * noise(h, W, h // 30, 34, rng))[..., None], hgt


def build(race, out):
    c, rng = PAL[race], np.random.default_rng({"H": 4, "N": 5, "E": 6}[race])
    img, hgt, tint, glow = np.zeros((H, W, 3)), np.zeros((H, W)), np.zeros((H, W)), np.zeros((H, W, 3))

    def put(name, res, t=0.0):
        s, h = STRIPS[name]
        img[s:s + h], hgt[s:s + h], tint[s:s + h] = res[0], res[1], t
    h = lambda n: STRIPS[n][1]
    e = c["edge"]
    wob = {"H": 6, "N": 9, "E": 5}[race]
    put("stone", blocks(768, rng.permutation([88, 104, 78, 112, 92, 100, 84, 110]), (130, 215), c["stone"], c["stone_b"], c["gap"], rng, e, wob, tones=(.90, 1.09) if race == "H" else (.80, 1.16)))
    put("big", blocks(512, [140, 112, 150, 110], (180, 330), c["big"], np.array(c["stone_b"]) * .85, c["gap"], rng, e, 11, 6))
    put("trim", blocks(128, [1], (210, 330), c["trim"], np.array(c["trim"]) * .92, c["gap"], rng, e, 4, 4))
    put("core", rubble(256, c["core"], c["gap"], rng))
    put("floor", blocks(256, [120, 136], (110, 230), c["floor"], np.array(c["floor"]) * .9, np.array(c["gap"]) * 1.4, rng, .6 * e, 8, 4))
    put("wood", planks(256, 4, c["wood"], rng))
    put("log", planks(128, 1, c["log"], rng, True))
    put("roof", tiles(512, 8, {"H": 16, "N": 13, "E": 14}[race], c["roof"], rng, {"H": "round", "N": "jagged", "E": "leaf"}[race]), c["roof_tint"])
    n1, n2 = noise(256, W, 3, 10, rng), noise(256, W, 14, 50, rng)
    crack = (np.abs(noise(256, W, 5, 14, rng) - .5) < .010) & (noise(256, W, 4, 12, rng) > .62)
    put("plaster", (np.array(c["plaster"]) * (.80 + .22 * n1 + .10 * n2 - .22 * crack)[..., None], .5 + .2 * n2 - .4 * crack))
    yy, xx = np.mgrid[0:128, 0:W]
    fold = .5 + .5 * np.sin(xx * 2 * np.pi / 128 + 1.5 * noise(128, W, 2, 8, rng))
    put("cloth", (np.array(c["cloth"]) * (.74 + .30 * fold + .10 * noise(128, W, 20, 120, rng))[..., None], fold * .4), 1.0)
    # leaves: small overlapping scales with random tone
    lf = tiles(256, 16, 72, c["leaf"], rng, "leaf")
    put("leaf", (lf[0] * (.62 + .85 * noise(256, W, 9, 40, rng))[..., None], lf[1]))
    st = noise(192, W, 8, 190, rng)
    lay = (np.arange(192)[:, None] % 48) / 48
    put("thatch", (np.array(c["thatch"]) * ((.60 + .62 * st) * (.78 + .34 * lay))[..., None], st * .7 + lay * .3))
    a = noise(128, W, 6, 40, rng) * .5 + noise(128, W, 2, 90, rng) * .5
    put("accent", (np.array(c["accent"]) * (.68 + .58 * a)[..., None], a * .5))
    m = noise(128, W, 5, 30, rng)
    put("metal", (np.array(c["metal"]) * (.78 + .45 * m + .25 * (noise(128, W, 20, 100, rng) > .8))[..., None], m * .4))
    # lattice window, bright in the middle
    u, v = (xx % 128) / 128, yy / 128
    lead = (np.abs(((u + v) * 3) % 1 - .5) > .43) | (np.abs(((u - v) * 3) % 1 - .5) > .43)
    lit = 1.05 - .75 * np.hypot(u - .5, v - .5)
    pane = np.array(c["glass"]) * np.where(lead, .16, lit)[..., None]
    put("glass", (pane, lead * .6))
    glow[slice(*np.r_[0, 128] + STRIPS["glass"][0])] = pane * np.where(lead, 0, .55)[..., None]
    g = .75 + .4 * noise(64, W, 3, 40, rng)
    put("glow", (np.array(c["glow"]) * g[..., None], g * .2))
    k = slice(STRIPS["glow"][0], STRIPS["glow"][0] + 64)
    glow[k] = img[k]

    save = lambda a, fmt, path, vf="null": subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", fmt, "-s", f"{W}x{H}", "-i", "-", "-vf", vf, path],
                                                          input=(np.clip(a, 0, 1) * 255).astype("u1").tobytes(), check=True)
    save(np.dstack([img, 1 - .8 * tint]), "rgba", f"{out}/atlas_{race}.png")
    dx, dy = np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1), np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)
    n = np.dstack([-dx * 3.0, dy * 3.0, np.ones_like(dx)])  # +Y up, as glTF and Godot expect
    save(n / np.linalg.norm(n, axis=2, keepdims=True) * .5 + .5, "rgb24", f"{out}/normal_{race}.png", "scale=512:2048:flags=area")
    save(glow, "rgb24", f"{out}/glow_{race}.png", "scale=256:1024:flags=area")
