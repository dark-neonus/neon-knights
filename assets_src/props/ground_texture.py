"""Packs the ground materials into one picture, layers from top to bottom: normal x, normal y, brightness around the middle, height.
Usage: python3 assets_src/props/ground_texture.py <folder with the pictures of Poly Haven (CC0), 1k jpg, named <id>_d, _n, _h>
From https://polyhaven.com/a/<id>"""
import os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "base"))
from places import folder
LAYERS = ["leafy_grass", "brown_mud_leaves_01", "rocks_ground_02", "cliff_side", "rock_face_03", "medieval_blocks_02"]
src, out = sys.argv[1], []
for name in LAYERS:
    pic = lambda k, m: np.asarray(Image.open(f"{src}/{name}_{k}.jpg").convert(m), np.float32) / 255
    d, n, h = pic("d", "RGB") @ np.array([.3, .59, .11]), pic("n", "RGB"), pic("h", "L")
    # Large light and dark patches go: the colours of the land are painted by the shader.
    f = np.fft.rfft2(d)
    fy, fx = np.fft.fftfreq(d.shape[0])[:, None] * d.shape[0], np.fft.rfftfreq(d.shape[1])[None] * d.shape[1]
    f *= 1 - np.exp(-(fx ** 2 + fy ** 2) / 12)
    d = np.fft.irfft2(f, d.shape)
    d = np.clip(.5 + d / d.std() * .16, 0, 1)
    lo, hi = np.percentile(h, [1, 99])
    out.append(np.dstack([n[..., 0], n[..., 1], d, np.clip((h - lo) / (hi - lo), .01, 1)]))
Image.fromarray((np.concatenate(out) * 255 + .5).astype(np.uint8), "RGBA").save(f"{folder('X-P20')}/X-P20_ground.webp", quality=88, exact=True)
