"""Writes game/assets/necropolis/units/kit.png from the two sheets (both generated with Gemini for this project):
tools/voice/env/bin/python -m kit.necropolis_sheet (from assets_src/units)"""
import json, os, sys
import numpy as np
from scipy.ndimage import gaussian_filter
from .layout import CELL, STRIP_H, STRIP_W
from .necropolis_names import CELLS, LAYOUT
from . import sheet as S

SRC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def glass(tracery, skull):
    """A rose window: panes of blue and green between silver tracery, a skull in the middle."""
    y, x = (np.mgrid[0:CELL, 0:CELL] + .5) / CELL * 2 - 1
    r, a = np.hypot(x, y), np.arctan2(y, x)
    pane = ((a / (2 * np.pi) * 16).astype(int) + (r * 4).astype(int) * 3) % 5
    cols = np.array([(40, 90, 150), (50, 150, 130), (70, 170, 190), (36, 60, 120), (100, 180, 130)]) / 255
    back = cols[pane] * (1.15 - .35 * r)[..., None]
    out = S.put(np.clip(back, 0, 1), 1, tracery, .99)[0]
    return S.put(out, 1, skull, .46)


def calm(a, r):
    """Takes the grain out of a swatch: large light and dark stay."""
    return gaussian_filter(a, (r, r, 0), mode="wrap")


def dirty(a, depth):
    """Broad soft stains."""
    n = gaussian_filter(np.random.default_rng(4).random(a.shape[:2]), 22, mode="wrap")
    n = np.clip((n - n.mean()) / n.std() * .5, 0, 1)[..., None]
    return a * (1 - depth * n)


def main(out):
    mats, orn = S.read(SRC + "/units/sheets/mat_necropolis.png"), S.read(SRC + "/units/sheets/orn_necropolis.png")
    t = mats.shape[0] // 3
    sw = lambda i: mats[i // 3 * t:(i // 3 + 1) * t, i % 3 * t:(i % 3 + 1) * t]
    bone, iron, black, bronze, flesh, wood, cloth, leather, stone = map(sw, range(9))
    m = lambda s, **k: S.material(s, CELL, **k)
    flat = lambda c: np.ones((CELL, CELL, 3)) * np.array(c) / 255
    p = {"bone": m(bone, keep=.45, contrast=1.1, tint=(164, 138, 92)), "bone_d": m(bone, keep=.3, tint=(108, 86, 60)),
         "iron": calm(m(iron, keep=.05, contrast=.35, gain=1.2), 3), "plate": calm(m(black, keep=.0, contrast=.3, tint=(66, 62, 61)), 5),
         "bronze": m(bronze, keep=.3, contrast=.75, gain=1.35), "corpse": calm(m(flesh, keep=.05, contrast=.4, tint=(108, 108, 90)), 4),
         "wood": m(wood, keep=.3, contrast=.8, gain=1.1), "leather": m(leather, keep=.2, contrast=.7, gain=1.5),
         "stone": m(stone, keep=.75, contrast=1.15, gain=.72), "cloth_t": (dirty(m(cloth, repeat=2, contrast=.4, gain=.80), .34), .2), "cloth_d": (dirty(m(cloth, repeat=2, contrast=.4, gain=.40), .5), .45),
         "rag": m(cloth, repeat=2, contrast=.6, tint=(108, 100, 96)), "feather": m(leather, keep=.2, contrast=.5, tint=(42, 45, 60)), "feather2": m(leather, keep=.2, contrast=.5, tint=(58, 64, 86)),
         "seam": m(flesh, keep=.2, contrast=.8, tint=(150, 92, 90)),
         "mail": calm(m(black, repeat=4, keep=.0, contrast=.35, tint=(86, 82, 80)), 3), "black": flat((16, 14, 18)), "wax": flat((206, 188, 140)),
         "silver": calm(m(iron, keep=.0, contrast=.25, tint=(116, 111, 102)), 4)}
    k = orn.shape[0] / 2048
    # ornaments as if painted with a broad brush: no sharper than the plain surfaces beside them
    def cut(*b):
        c, a = S.cut_out(orn, [int(v * k) for v in b])
        return S.strokes(c, 6), a
    soft = S.strokes(orn[int(1300 * k):int(1950 * k)], 4)
    skull, bat, rose = cut(145, 102, 538, 650), cut(630, 212, 1418, 590), cut(1462, 145, 1946, 638)
    coffin, cross = cut(182, 748, 474, 1258), cut(1070, 738, 1457, 1266)
    p["coffin_w"] = S.put(p["wood"], 1, (coffin[0] * (.66, .52, .38), coffin[1]), .995)
    p["glass"] = glass(rose, skull)
    p["skull_i"] = S.put(p["plate"], 1, skull, .9)
    p["cross_st"] = S.put(p["stone"], 1, cross, .9)
    p["bat_t"] = S.put(p["cloth_t"][0], .2, bat, .94)
    p["cross_t"] = S.put(p["cloth_t"][0], .2, cross, .8)
    for name, (top, bottom) in {"band_goth": (1358, 1556), "band_thorn": (1637, 1792), "band_bone": (1876, 1924)}.items():
        band = soft[int((top - 1300) * k):int((bottom - 1300) * k), int(103 * k):int(1943 * k)]
        w = int(band.shape[1] * STRIP_H / band.shape[0])
        band = S.resize(band, w, STRIP_H)
        p[name] = np.tile(band, (1, STRIP_W // w + 1, 1))[:, :STRIP_W]
    S.save(LAYOUT, p, out)
    like = {"iron": (.55, .35), "plate": (.46, .35), "bronze": (.42, .45), "silver": (.44, .40), "skull_i": (.46, .35),
            "glass": (.30, .10), "mail": (.55, .30), "leather": (.66, 0), "bone": (.7, 0), "bone_d": (.75, 0), "wax": (.6, 0)}
    surface = [like.get(n, (.95, 0)) for n in CELLS] + [(.9, 0)] * (-len(CELLS) % 4) + [(.5, .3)] * 4
    with open(out[:-4] + ".json", "w") as f:
        json.dump({"row": CELL / LAYOUT.size[1], "surface": surface}, f)
    print("wrote", out, LAYOUT.size)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(SRC) + "/game/assets/necropolis/units/kit.png")
