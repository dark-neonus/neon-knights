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


def lay(back, orn, width, cx, cy):
    """An ornament on a team-coloured square, its own proportions kept; width and centre in parts of the square."""
    rgb, a = back[0].copy(), back[1].copy() if np.ndim(back[1]) else np.full(back[0].shape[:2], back[1])
    w = int(width * CELL)
    h = int(w * orn[1].shape[0] / orn[1].shape[1])
    art, m = S.resize(orn[0], w, h), S.resize(np.dstack([orn[1]] * 3), w, h)[..., :1]
    x, y = int(cx * CELL) - w // 2, int(cy * CELL) - h // 2
    rgb[y:y + h, x:x + w] = rgb[y:y + h, x:x + w] * (1 - m) + art * m
    a[y:y + h, x:x + w] = a[y:y + h, x:x + w] * (1 - m[..., 0]) + m[..., 0]
    return rgb, a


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
    p = {"bone": dirty(m(bone, keep=.45, contrast=1.1, tint=(116, 102, 80)), .4), "bone_d": dirty(m(bone, keep=.3, tint=(72, 61, 47)), .4),
         "iron": calm(m(iron, keep=.05, contrast=.35, gain=.62), 3), "plate": calm(m(black, keep=.0, contrast=.3, tint=(40, 38, 40)), 5),
         "bronze": m(bronze, keep=.3, contrast=.75, gain=.78), "corpse": dirty(calm(m(flesh, keep=.25, contrast=.8, tint=(92, 87, 78)), 2), .45),
         "wood": m(wood, keep=.3, contrast=.8, gain=.75), "leather": m(leather, keep=.2, contrast=.7, gain=.9),
         "stone": m(stone, keep=.75, contrast=1.15, gain=.55), "cloth_t": (dirty(m(cloth, repeat=2, contrast=.4, gain=.74), .5), .2), "cloth_d": (dirty(m(cloth, repeat=2, contrast=.4, gain=.33), .55), .45),
         "rag": m(cloth, repeat=2, contrast=.6, tint=(70, 65, 62)), "feather": m(leather, keep=.2, contrast=.5, tint=(30, 32, 42)), "feather2": m(leather, keep=.2, contrast=.5, tint=(40, 44, 58)),
         "seam": m(flesh, keep=.2, contrast=.8, tint=(104, 62, 60)),
         "mail": calm(m(black, repeat=4, keep=.0, contrast=.35, tint=(54, 52, 52)), 3), "black": flat((16, 14, 18)), "wax": flat((158, 142, 106)),
         "silver": calm(m(iron, keep=.0, contrast=.25, tint=(84, 80, 74)), 4)}
    k = orn.shape[0] / 2048
    # ornaments as if painted with a broad brush: no sharper than the plain surfaces beside them
    def cut(*b):
        c, a = S.cut_out(orn, [int(v * k) for v in b])
        return S.strokes(c, 6) * (.70, .68, .64), a  # old and grimy
    soft = S.strokes(orn[int(1300 * k):int(1950 * k)], 4)
    skull, bat, rose = cut(145, 102, 538, 650), cut(630, 212, 1418, 590), cut(1462, 145, 1946, 638)
    coffin, cross = cut(182, 748, 474, 1258), cut(1070, 738, 1457, 1266)
    p["coffin_w"] = S.put(p["wood"], 1, (coffin[0] * (.66, .52, .38), coffin[1]), .995)
    p["glass"] = glass(rose, skull)
    p["chitin"] = calm(m(black, keep=.0, contrast=.12, tint=(17, 14, 17)), 8)  # the hide of the great spider
    p["cross_st"] = S.put(p["stone"], 1, cross, .9)
    p["web"] = calm(m(cloth, repeat=2, contrast=.5, tint=(116, 122, 124)), 1)
    p["cross_t"] = S.put(p["cloth_t"][0], .2, cross, .8)
    for name, (top, bottom) in {"band_goth": (1358, 1556), "band_thorn": (1637, 1792), "band_bone": (1876, 1924)}.items():
        band = soft[int((top - 1300) * k):int((bottom - 1300) * k), int(103 * k):int(1943 * k)]
        w = int(band.shape[1] * STRIP_H / band.shape[0])
        band = S.resize(band, w, STRIP_H)
        p[name] = np.tile(band, (1, STRIP_W // w + 1, 1))[:, :STRIP_W]
    # the hero's face and hair as his painter made them (hero_paint.py, the last row of beasts.png): a new head comes along
    beasts = S.read(os.path.dirname(out) + "/beasts.png")
    p["face_h"] = S.resize(beasts[3072:3584, 1024:1536], CELL, CELL)
    p["hair_h"] = S.resize(beasts[3840:3968, 1536:1920], CELL, CELL)
    p["blood"] = dirty(m(cloth, repeat=1, contrast=.22, tint=(112, 22, 28)), .35)
    p["velvet"] = dirty(m(cloth, repeat=1, contrast=.2, tint=(31, 27, 34)), .4)
    p["skull_t"] = S.put(p["cloth_t"][0], .2, skull, .9)
    team = (p["cloth_t"][0], .2)  # a tall shield shows only the middle third of its square
    p["shield_sk"] = lay(lay(lay(team, cross, .17, .5, .17), skull, .28, .5, .46), bat, .30, .5, .73)
    p["banner_sk"] = lay(team, skull, .60, .5, .47)
    p["pale"] = calm(m(flesh, keep=.05, contrast=.35, tint=(134, 128, 130)), 4)
    p["pale_d"] = calm(m(flesh, keep=.1, contrast=.6, tint=(84, 78, 84)), 3)
    p["gore"] = dirty(calm(m(flesh, keep=.3, contrast=.9, tint=(92, 34, 32)), 2), .4)
    p["linen"] = dirty(m(cloth, repeat=2, contrast=.55, tint=(132, 112, 82)), .45)
    p["straw"] = dirty(m(wood, keep=.3, contrast=1.1, tint=(82, 67, 46)), .5)
    p["straw_d"] = dirty(m(wood, keep=.3, contrast=1.0, tint=(58, 48, 34)), .5)
    p["ash"] = calm(m(leather, keep=.2, contrast=.5, tint=(52, 44, 48)), 2)
    p["membrane"] = dirty(m(leather, keep=.25, contrast=.8, tint=(80, 20, 28)), .5)
    p["membrane_d"] = dirty(m(leather, keep=.25, contrast=.8, tint=(46, 12, 20)), .5)
    S.save(LAYOUT, p, out)
    like = {"iron": (.55, .35), "plate": (.46, .35), "bronze": (.42, .45), "silver": (.44, .40), "pale": (.72, 0), "straw": (.85, 0), "face_h": (.75, 0), "hair_h": (.6, 0), "chitin": (.52, .0),
            "glass": (.30, .10), "mail": (.55, .30), "leather": (.66, 0), "bone": (.7, 0), "bone_d": (.75, 0), "wax": (.6, 0)}
    surface = [like.get(n, (.95, 0)) for n in CELLS] + [(.9, 0)] * (-len(CELLS) % 4) + [(.5, .3)] * 4
    with open(out[:-4] + ".json", "w") as f:
        json.dump({"row": CELL / LAYOUT.size[1], "surface": surface}, f)
    print("wrote", out, LAYOUT.size)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(SRC) + "/game/assets/necropolis/units/kit.png")
