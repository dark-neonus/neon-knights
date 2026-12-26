"""Packs the ground as it is seen at one's feet into two pictures, layers from top to bottom.
X-P21_near: colour against the mean of its neighbourhood (square root of a quarter of it), height. X-P21_near_n: normal x, y.
Usage: python3 assets_src/props/near_ground.py <folder with the pictures of Poly Haven (CC0), 1k jpg, named <id>_d, _n, _h>
From https://polyhaven.com/a/<id>"""
import os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "base"))
from places import folder
# grass, road, scree, rock, sand, ash, snow
LAYERS = ["sparse_grass", "forest_ground_04", "brown_mud_rocks_01", "rock_boulder_cracked", "dry_mud_field_001", "mud_cracked_dry_03", "snow_02"]
CONTRAST = [1.25, 1.0, 1.0, 1.0, 1.6, 1.0, .8]
src, near, side = sys.argv[1], [], []


def smooth(a, waves):
    """Only the large patches of a picture that repeats."""
    f = np.fft.rfft2(a)
    fy, fx = np.fft.fftfreq(a.shape[0])[:, None] * a.shape[0], np.fft.rfftfreq(a.shape[1])[None] * a.shape[1]
    return np.fft.irfft2(f * np.exp(-(fx ** 2 + fy ** 2) / waves ** 2), a.shape)


for name, k in zip(LAYERS, CONTRAST):
    pic = lambda q, m: np.asarray(Image.open(f"{src}/{name}_{q}.jpg").convert(m), np.float32) / 255
    d = pic("d", "RGB") ** 2.2
    mean = d.mean((0, 1))
    rel = np.dstack([d[..., i] / np.maximum(smooth(d[..., i], 5), mean[i] * .3) for i in range(3)])
    grey = rel @ np.array([.3, .59, .11])
    rel = grey[..., None] ** k * (1 + (rel / np.maximum(grey[..., None], .02) - 1) * .7)
    rel /= rel.mean((0, 1))
    h = pic("h", "L")
    h = h - smooth(h, 3)
    lo, hi = np.percentile(h, [1, 99])
    near.append(np.dstack([np.sqrt(np.clip(rel, 0, 4) / 4), np.clip((h - lo) / (hi - lo), .01, 1)]))
    n = pic("n", "RGB")
    side.append(np.dstack([n[..., 0], n[..., 1], np.zeros_like(h)]))
for a, mode, name in ((near, "RGBA", "near"), (side, "RGB", "near_n")):
    Image.fromarray((np.concatenate(a) * 255 + .5).astype(np.uint8), mode).save(f"{folder('X-P21')}/X-P21_{name}.webp", quality=88, exact=True)
