"""Makes pictures of materials and ornaments from painted sheets (numpy and PIL, no Blender). Knows no people."""
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, shift, uniform_filter


def read(path):
    return np.asarray(Image.open(path).convert("RGB"), float) / 255


def resize(a, w, h):
    return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype("u1")).resize((w, h), Image.LANCZOS), float) / 255


def even(a, keep=.3):
    """Takes out large light spots and painted glare; only `keep` of them stays."""
    low = gaussian_filter(a, (a.shape[0] / 12, a.shape[1] / 12, 0))
    mean = a.reshape(-1, 3).mean(0)
    return np.clip(a + (mean - low) * (1 - keep), 0, 1)


def seamless(a, band=.12):
    """Cross-fades opposite edges, so that the piece can be laid side by side."""
    for axis in (0, 1):
        n = a.shape[axis]
        k = int(n * band)
        head, tail = np.take(a, range(k), axis), np.take(a, range(n - k, n), axis)
        t = np.linspace(0, 1, k).reshape([-1 if i == axis else 1 for i in range(3)])
        a = np.concatenate([tail * (1 - t) + head * t, np.take(a, range(k, n - k), axis)], axis)
    return a


def material(swatch, size, repeat=1, keep=.3, contrast=1.0, tint=None, gain=1.0):
    """A calm square of `size` pixels from a swatch with a painted frame: the inside, evened, laid repeat x repeat."""
    h, w = swatch.shape[:2]
    a = even(swatch[h // 12:-h // 12, w // 12:-w // 12], keep)
    mean = a.reshape(-1, 3).mean(0)
    a = mean + (a - mean) * contrast
    if tint is not None:
        a = a.mean(2, keepdims=True) / mean.mean() * np.array(tint) / 255
    a = np.clip(a * gain, 0, 1)
    k = -(-size // repeat)
    one = resize(seamless(a), k, k)
    return np.tile(one, (repeat, repeat, 1))[:size, :size]


def strokes(a, r):
    """Kuwahara filter (as assets_src/ui/post.py): flat strokes, sharp borders, so an emblem is no finer than the rest."""
    best, out, lum = None, None, a.mean(-1)
    for sy in (-1, 1):
        for sx in (-1, 1):
            box = lambda x: shift(uniform_filter(x, r + 1), (sy * ((r + 1) // 2), sx * ((r + 1) // 2)), order=0, mode="nearest")
            m = box(lum)
            var = box(lum * lum) - m * m
            col = np.dstack([box(a[..., i]) for i in range(3)])
            better = var < best if best is not None else np.ones_like(var, bool)
            best = var if best is None else np.where(better, var, best)
            out = col if out is None else np.where(better[..., None], col, out)
    return out


def cut_out(a, box, level=.11):
    """An ornament painted on black: (rgb, alpha) of the box (left, top, right, bottom)."""
    c = a[box[1]:box[3], box[0]:box[2]]
    return c, np.clip(gaussian_filter((c.max(2) > level).astype(float), 1.2) * 1.3 - .15, 0, 1)


def put(back, alpha_back, orn, fill=.9):
    """Lays an ornament in the middle of a square material. Gold covers the cloth: its alpha is 1."""
    rgb, a = orn
    n = back.shape[0]
    k = fill * n / max(a.shape)
    w, h = max(int(a.shape[1] * k), 1), max(int(a.shape[0] * k), 1)
    rgb, a = resize(rgb, w, h), resize(np.dstack([a] * 3), w, h)[..., :1]
    x, y = (n - w) // 2, (n - h) // 2
    out, al = back.copy(), np.full(back.shape[:2], alpha_back)
    out[y:y + h, x:x + w] = out[y:y + h, x:x + w] * (1 - a) + rgb * a
    al[y:y + h, x:x + w] = al[y:y + h, x:x + w] * (1 - a[..., 0]) + a[..., 0]
    return out, al


def save(layout, pieces, path):
    """pieces: name -> rgb or (rgb, alpha); alpha = 1 - 0.8 * team tint."""
    w, h = layout.size
    out = np.zeros((h, w, 4))
    out[..., 3] = 1
    for n, p in pieces.items():
        x, y, cw, ch = layout.rect[n]
        rgb, a = p if isinstance(p, tuple) else (p, 1.0)
        out[y:y + ch, x:x + cw, :3], out[y:y + ch, x:x + cw, 3] = rgb, a
    Image.fromarray((np.clip(out, 0, 1) * 255).round().astype("u1"), "RGBA").save(path, optimize=True)
