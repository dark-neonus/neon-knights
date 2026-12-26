"""Makes the base meshes of this folder from CC0 models. Only needed again to change them; the results are in git.
python3 prepare.py <folder with horse.npz, eagle.npz, bat.npz and their pictures, taken from the files below with Blender>
horse  opengameart.org/content/rigged-horse (CC0): body and colour
eagle  opengameart.org/content/animated-animales-low-poly (Quaternius, CC0): body without wings
bat    opengameart.org/content/vampire-bat-animated (CC0)"""
import os, sys
import numpy as np
from PIL import Image
SRC, OUT = sys.argv[1] + "/", os.path.dirname(os.path.abspath(__file__)) + "/"
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def bend(v, pivot, angle, w):
    """Turns points about the sideways axis through (y, z), each by its share w; positive looks down."""
    a, y, z = angle * w, v[:, 1] - pivot[0], v[:, 2] - pivot[1]
    return np.stack([v[:, 0], pivot[0] + y * np.cos(a) - z * np.sin(a), pivot[1] + y * np.sin(a) + z * np.cos(a)], 1)


def save(name, v, f, uv, **k):
    np.savez_compressed(OUT + name, v=v.astype("f4"), f=f.astype("u2"), uv=(uv if uv is not None else np.zeros((len(f), 3, 2))).astype("f4"), **k)
    print(name, len(v), len(f), v.min(0).round(2), v.max(0).round(2))


def horse():
    d = np.load(SRC + "horse.npz")
    v = np.stack([-d["v0"][:, 0], d["v0"][:, 2], -d["v0"][:, 1]], 1)
    v[:, 1] -= v[:, 1].min()
    v *= 2.40 / v[:, 1].max()
    v[:, 2] *= .92
    low = v[v[:, 1] < .1, 2]
    v[:, 2] -= (low.max() + low.min()) / 2
    front = step(-.1, .2, v[:, 2])
    v[:, 2] += front * .13 * np.clip(1.0 - v[:, 1], 0, 1) - (1 - front) * .16 * np.clip(.72 - v[:, 1], 0, 1)  # legs stand upright
    base, ax = np.array([1.62, .72]), np.array([.55, .80]) / np.hypot(.55, .80)
    t = (v[:, 1:] - base) @ ax
    chest = step(1.05, 1.45, v[:, 1])
    head = step(.80, 1.02, t + .35 * np.clip(1.95 - v[:, 1], 0, 1) * (v[:, 2] > 1.3))
    v2 = bend(v, (2.02, 1.42), np.radians(17), head)
    v = bend(v2, base, np.radians(-19), step(-.05, .75, t) * chest)
    v *= .84
    save("horse", v, d["f0"][:, ::-1], d["uv0"][:, ::-1] * [1, -1] + [0, 1])
    col, ao = [np.asarray(Image.open(SRC + f"horse_{i}.png").convert("RGB").resize((1024, 1024), Image.LANCZOS)) / 255. for i in (0, 1)]
    c = np.clip(col * (.55 + .45 * ao) * 1.45, 0, 1)
    Image.fromarray((c * 255).astype("u1")).save(OUT + "horse.png")


horse() if len(sys.argv) < 3 or "horse" in sys.argv else 0
