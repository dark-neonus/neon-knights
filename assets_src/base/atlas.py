"""One shared texture atlas. RGB = colour, A = 1 - 0.8 * team tint.
Alpha never reaches 0, because browsers and importers may discard colour under fully transparent pixels."""
import subprocess
import numpy as np
from rig import BASE, OUTFIT

SIZE = 2048
# name -> (x, y, width) in atlas pixels
RECT = {"peasant": (0, 0, 1024), "ranger": (1024, 0, 1024), "skin": (0, 1024, 1024)}
TILES = ["steel", "darksteel", "leather", "wood", "cloth", "quarter", "mail", "gold",
         "bone", "bark", "leaf", "black", "eye", "hair", "white", "glow"]
for i, t in enumerate(TILES):
    RECT[t] = (1024 + (i % 4) * 256, 1024 + (i // 4) * 256, 256)

# Six large pictures of single creatures in a second file, beasts.png, and the sheet of the hero in the last row. Their UVs lie below the first one: y from 1 to 3.
for i in range(8):
    RECT[f"own{i}"] = ((i % 2) * 1024, 2048 + (i // 2) * 1024, 1024)
# Parts of the hero's sheet, see units/hero_paint.py: x, y, width, height.
PARTS = {"cape": (0, 5120, 1024, 1024), "face": (1024, 5120, 512, 512), "flesh": (1100, 5132, 360, 50), "tabard": (1536, 5120, 256, 512), "damask": (1792, 5120, 256, 512), "engraved": (1024, 5632, 512, 512),
         "braid": (1536, 5632, 512, 128), "bright": (1536, 5760, 512, 128), "locks": (1536, 5888, 384, 128), "gem1": (1924, 5892, 56, 56), "gem2": (1988, 5892, 56, 56), "side": (1924, 5956, 56, 56), "plain": (1988, 5956, 56, 56), "lining": (1536, 6016, 512, 128)}


def load(path, size):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"scale={size}:{size}:flags=area", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, "u1").reshape(size, size, 3) / 255.0


def noise(n, cells, rng):
    """Tileable smooth noise in 0..1."""
    g = rng.random((cells, cells))
    x = np.arange(n) * cells / n
    i = x.astype(int)
    f = x - i
    f = f * f * (3 - 2 * f)
    a, b = g[i][:, i], g[i][:, (i + 1) % cells]
    c, d = g[(i + 1) % cells][:, i], g[(i + 1) % cells][:, (i + 1) % cells]
    top, bot = a * (1 - f) + b * f, c * (1 - f) + d * f
    return top * (1 - f[:, None]) + bot * f[:, None]


def strokes(n, count, long, rng, slope=.35, wide=1):
    """Fine lines over a tile that repeats: 0..1."""
    out = np.zeros((n, n))
    for _ in range(count):
        x, y, a, k = rng.uniform(0, n), rng.uniform(0, n), rng.normal(0, slope), rng.uniform(.4, 1)
        t = np.arange(int(rng.uniform(.3, 1) * long * n))
        for w in range(wide):
            i, j = (y + t * np.cos(a)).astype(int) % n, (x + w + t * np.sin(a) + .8 * np.sin(t / 17 + x)).astype(int) % n
            out[i, j] = np.maximum(out[i, j], k * np.sin(np.pi * (t + 1) / (len(t) + 1)))
    return out


def detail(kind, rgb, rng):
    """Traces of use and handiwork on a finished tile. v runs from one edge of a part to the other, so hems, seams and rivets sit along the edges."""
    n = rgb.shape[0]
    y, x = np.mgrid[0:n, 0:n] / n
    edge = np.minimum(y, 1 - y)
    broad, fine = noise(n, 5, rng), noise(n, 70, rng)
    k, extra = np.ones((n, n)), np.zeros((n, n))
    if kind == "metal":
        k *= .90 + .20 * broad
        k += .30 * strokes(n, 46, .30, rng, 1.2) - .20 * strokes(n, 30, .25, rng, 1.2)
        for _ in range(9):  # dents: dark on one side, bright on the other
            cx, cy, r = rng.random(), rng.random(), rng.uniform(.015, .045)
            dx, dy = (x - cx + .5) % 1 - .5, (y - cy + .5) % 1 - .5
            q = np.exp(-(dx ** 2 + dy ** 2) / r ** 2)
            k += .55 * q * (dy - dx) / r * .7
        rx, ry = ((x * 8) % 1 - .5) / 8, edge - .055  # rivets
        q = np.hypot(rx, ry)
        k = np.where(q < .0135, 1.35 - 22 * ry, np.where(q < .021, .55, k))
        k *= np.where(np.abs(edge - .095) < .004, .60, 1) * np.where(np.abs(edge - .104) < .004, 1.18, 1)
        k *= 1 - .35 * np.clip((noise(n, 9, rng) - .60) * 4, 0, 1) * (.5 + fine)  # soot
    elif kind == "leather":
        k *= .82 + .30 * broad + .12 * (fine - .5)
        k -= .22 * strokes(n, 60, .16, rng, 1.6)
        k += .16 * strokes(n, 40, .10, rng, 1.6)
        seam = np.abs(edge - .07) < .006
        k = np.where(np.abs(edge - .07) < .016, k * .72, k)
        k = np.where(seam & ((x * 20) % 1 < .62), 1.9, k)
        k *= np.where(edge < .018, 1.25, 1)
    elif kind == "cloth":
        folds = .5 + .5 * np.sin(2 * np.pi * (x * 3 + .35 * noise(n, 4, rng) + .12 * y))
        k *= .84 + .20 * folds + .10 * (broad - .5)
        motif = np.abs(((x * 6) % 1) - .5) + np.abs(((y * 6) % 1) - .5)  # woven diamonds
        k *= np.where(np.abs(motif - .36) < .035, .90, 1) * np.where(motif < .09, 1.12, 1)
        k = np.where(edge < .075, k * .66, k)
        k = np.where(np.abs(edge - .080) < .007, 1.30, k)
        k = np.where((np.abs(edge - .040) < .006) & ((x * 24) % 1 < .55), 1.45, k)
        k *= 1 - .30 * np.clip((noise(n, 8, rng) - .62) * 4, 0, 1)
        k += .07 * (fine - .5)
    elif kind == "wood":
        k *= .88 + .2 * broad
        k -= .35 * strokes(n, 34, .5, rng, .05)
        k += .14 * strokes(n, 30, .4, rng, .05)
        for _ in range(3):
            cx, cy = rng.random(2)
            q = np.hypot(((x - cx + .5) % 1 - .5) * 2.2, (y - cy + .5) % 1 - .5)
            k *= np.where(q < .055, .55 + .4 * np.abs(np.sin(q * 230)), 1)
    elif kind == "bone":
        k *= .88 + .22 * broad
        k -= .42 * strokes(n, 16, .45, rng, .5)
        rgb = rgb * (1 - .35 * np.clip((noise(n, 7, rng) - .52) * 3, 0, 1)[..., None] * (1 - np.array([.62, .50, .34])))
        k -= .22 * ((fine > .80) & (broad > .4))
    elif kind == "flesh":
        veins = np.abs(noise(n, 10, rng) - .5)
        k *= .86 + .28 * broad + .10 * (fine - .5)
        k -= .22 * np.clip(1 - veins * 28, 0, 1)
        blotch = np.clip((noise(n, 6, rng) - .58) * 4, 0, 1)[..., None]
        rgb = rgb * (1 - .30 * blotch) + np.array([.34, .13, .20]) * .30 * blotch
    elif kind == "hide":  # folds of thick skin
        a, b = noise(n, 26, rng), noise(n, 48, rng)
        k *= .80 + .30 * broad + .45 * np.clip(np.abs(a - .5) * 5, 0, 1) * .5 + .15 * np.clip(np.abs(b - .5) * 5, 0, 1)
        k -= .16 * strokes(n, 60, .25, rng, 1.5)
    elif kind == "fur":
        k *= .78 + .30 * broad
        k += .42 * strokes(n, 700, .09, rng, .35) - .34 * strokes(n, 500, .10, rng, .35)
        rgb = rgb * (1 + (noise(n, 12, rng)[..., None] - .5) * np.array([.30, .16, .05]))
    elif kind == "bark":
        k *= .80 + .35 * broad
        k -= .40 * strokes(n, 60, .35, rng, .12, 2)
        moss = np.clip((noise(n, 7, rng) * .6 + fine * .4 - .56) * 6, 0, 1)[..., None]
        rgb = rgb * (1 - .75 * moss) + np.array([.24, .36, .12]) * .75 * moss
    elif kind == "hair":
        k += .40 * strokes(n, 260, .8, rng, .06) - .35 * strokes(n, 200, .8, rng, .06)
    return np.clip(rgb * np.clip(k, .15, 2.2)[..., None], 0, 1)


def tile(name, rng):
    n = 256
    y, x = np.mgrid[0:n, 0:n] / n
    soft = 0.6 * noise(n, 6, rng) + 0.4 * noise(n, 24, rng)
    fine = noise(n, 96, rng)
    brush = noise(n, 12, rng) * 0.5 + np.repeat(noise(n, 48, rng)[:, :1], n, 1) * 0.5
    shade = 0.82 + 0.36 * soft
    alpha = np.zeros((n, n))
    col = {"steel": (.56, .59, .63), "darksteel": (.30, .32, .36), "leather": (.33, .19, .11), "wood": (.45, .29, .16), "cloth": (.62, .62, .62),
           "quarter": (.80, .77, .70), "mail": (.42, .44, .47), "gold": (.80, .58, .20), "bone": (.45, .43, .42), "bark": (.33, .24, .15),
           "leaf": (.50, .82, 1.0), "black": (.13, .12, .15), "hair": (.28, .17, .09), "white": (.85, .83, .78),
           "glow": (1.0, .52, .13)}[name]
    if name in ("steel", "darksteel", "gold", "black"):
        shade = 0.78 + 0.25 * soft + 0.22 * brush + 0.12 * (noise(n, 40, rng) > 0.86)
    elif name == "wood":
        shade = 0.70 + 0.45 * np.repeat(noise(n, 40, rng)[:1], n, 0) + 0.15 * soft
        shade *= 1 - 0.45 * ((x * 4) % 1 < 0.035)
    elif name == "bark":
        shade = 0.55 + 0.8 * np.repeat(noise(n, 32, rng)[:1], n, 0) * (0.6 + 0.6 * soft)
    elif name in ("cloth", "quarter", "white"):
        shade = 0.85 + 0.22 * soft + 0.06 * (((x * 64).astype(int) + (y * 64).astype(int)) % 2)
        alpha = {"cloth": np.ones((n, n)), "quarter": ((x < 0.5) ^ (y < 0.5)).astype(float), "white": alpha}[name]
    elif name == "mail":
        shade = 0.55 + 0.6 * np.abs(np.sin(x * 32 * np.pi + (np.floor(y * 40) % 2) * np.pi / 2)) * np.abs(np.sin(y * 40 * np.pi))
    elif name in ("hair", "leaf"):
        shade = 0.6 + 0.8 * noise(n, 48, rng) * (0.6 + 0.6 * fine)
    rgb = np.array(col)[None, None] * shade[..., None]
    kind = {"steel": "metal", "darksteel": "metal", "gold": "metal", "leather": "leather", "wood": "wood", "cloth": "cloth", "quarter": "cloth", "bone": "hide", "bark": "bark", "hair": "hair"}.get(name)
    if kind:
        rgb = detail(kind, rgb, rng)
    return np.dstack([np.clip(rgb, 0, 1), alpha])


def build(path):
    rng = np.random.default_rng(3)
    a = np.zeros((SIZE, SIZE, 4))
    src = {"peasant": OUTFIT + "Textures/Peasant/T_Peasant_BaseColor.png", "ranger": OUTFIT + "Textures/Ranger/T_Ranger_BaseColor.png"}
    tex = BASE + "Base Characters/Textures/"
    src["skin"], src["eye"] = tex + "T_Superhero_Male_Ligh.png", tex + "T_Eye_Brown.png"
    for k, f in src.items():
        x, y, w = RECT[k]
        a[y:y + w, x:x + w, :3] = load(f, w)
    for t in TILES:
        if t == "eye":
            continue
        x, y, w = RECT[t]
        a[y:y + w, x:x + w] = tile(t, rng)
    a[..., 3] = 1 - 0.8 * a[..., 3]
    raw = (np.clip(a, 0, 1) * 255).astype("u1").tobytes()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{SIZE}x{SIZE}", "-i", "-", path], input=raw, check=True)
    return src


def remap(uv, rect):
    """Places 0..1 (or repeating) UVs inside an atlas rectangle with a small margin against bleeding."""
    x, y, w, *h = PARTS[rect] if rect in PARTS else RECT[rect]
    m = 4 if w == 256 or h else 1
    u = np.where((uv >= 0) & (uv <= 1), uv, uv % 1.0)
    return (np.array([x + m, y + m]) + u * (np.array([w, *(h or [w])]) - 2 * m)) / SIZE
