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


def tile(name, rng):
    n = 256
    y, x = np.mgrid[0:n, 0:n] / n
    soft = 0.6 * noise(n, 6, rng) + 0.4 * noise(n, 24, rng)
    fine = noise(n, 96, rng)
    brush = noise(n, 12, rng) * 0.5 + np.repeat(noise(n, 48, rng)[:, :1], n, 1) * 0.5
    shade = 0.82 + 0.36 * soft
    alpha = np.zeros((n, n))
    col = {"steel": (.56, .59, .63), "darksteel": (.30, .32, .36), "leather": (.33, .19, .11), "wood": (.45, .29, .16), "cloth": (.62, .62, .62),
           "quarter": (.80, .77, .70), "mail": (.42, .44, .47), "gold": (.80, .58, .20), "bone": (.80, .75, .60), "bark": (.33, .24, .15),
           "leaf": (.25, .42, .14), "black": (.13, .12, .15), "hair": (.28, .17, .09), "white": (.85, .83, .78),
           "glow": (.45, 1.0, .45)}[name]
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
    x, y, w = RECT[rect]
    m = 4 if w == 256 else 1
    u = np.where((uv >= 0) & (uv <= 1), uv, uv % 1.0)
    return (np.array([x + m, y + m]) + u * (w - 2 * m)) / SIZE
