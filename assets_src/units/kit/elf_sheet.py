"""Writes game/assets/elf/units/kit.png from the two sheets (both generated with Gemini for this project):
tools/voice/env/bin/python -m kit.elf_sheet (from assets_src/units)"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from .layout import CELL, STRIP_H, STRIP_W
from .elf_names import CELLS, LAYOUT
from . import heads
from . import sheet as S

UNITS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def birch(base):
    """Pale bark broken by dark cracks and short dashes."""
    n = base.shape[0]
    im = Image.new("L", (n, n), 0)
    d, rng = ImageDraw.Draw(im), np.random.default_rng(7)
    for _ in range(13):  # a few large cracks run down the grain
        x, y = rng.uniform(0, n), rng.uniform(0, n)
        pts = [(x, y)]
        for _ in range(int(rng.integers(3, 6))):
            x, y = x + rng.uniform(-22, 22), y + rng.uniform(30, 60)
            pts.append((x, y))
        d.line(pts, fill=255, width=int(rng.integers(8, 13)), joint="curve")
    k = np.asarray(im.filter(ImageFilter.GaussianBlur(.8)), float)[..., None] / 255
    return base * (1 - k) + np.array((54, 44, 34)) / 255 * k


def scales(n, step=48):
    """Rows of rounded scales, each with a lit lower rim and shade under the row above."""
    y, x = np.mgrid[0:n, 0:n].astype(float)
    out = np.full((n, n), .42)
    half = step / 2
    for r in range(int(n / half) + 3, -3, -1):  # lower rows first, upper rows lie over them
        cy = r * half
        cx = (r % 2) * half
        dx = (x - cx + half) % step - half
        d = np.hypot(dx / (step * .56), (y - cy) / (step * .80))
        inside = (d < 1) & (y >= cy - half * .6)
        v = .47 + .16 * np.clip((y - cy) / step + .35, 0, 1) + .16 * (d > .80) - .08 * (np.abs(dx) < 1.5)
        out = np.where(inside, v, out)
    return out


def leaf_veins(n):
    """The face of the great leaf: green turning gold at the rim, golden midrib and side veins."""
    y, x = np.mgrid[0:n, 0:n].astype(float) / n
    d = np.hypot((x - .5) / .34, (y - .52) / .5)[..., None]
    c = np.array((92, 120, 34)) + (np.array((168, 150, 52)) - (92, 120, 34)) * np.clip(d, 0, 1) ** 2
    im = Image.fromarray(c.clip(0, 255).astype("u1"))
    g = ImageDraw.Draw(im)
    gold = (232, 196, 92)
    g.line([(n * .5, n * .98), (n * .5, n * .02)], gold, int(n * .022))
    for i in range(6):
        t = .80 - .125 * i
        for q in (-1, 1):
            pts = [(n * (.5 + q * .34 * s * (1 - .08 * i)), n * (t - .20 * s ** .8)) for s in np.linspace(0, 1, 9)]
            g.line(pts, gold, max(int(n * (.013 - .001 * i)), 3))
            for j in (3, 5):
                px, py = pts[j]
                g.line([(px, py), (px + q * n * .07, py - n * .015)], (206, 180, 80), int(n * .006))
    return np.asarray(im, float) / 255


def main(out):
    mats, orn = S.read(UNITS + "/sheets/mat_elf.png"), S.read(UNITS + "/sheets/orn_elf.png")
    t = mats.shape[0] // 3
    sw = lambda i: mats[i // 3 * t:(i // 3 + 1) * t, i % 3 * t:(i % 3 + 1) * t]
    leaf, autumn, bark, gold, wood, leather, weave, fur, feather = map(sw, range(9))
    m = lambda s, **k: S.material(s, CELL, **k)
    flat = lambda c: np.ones((CELL, CELL, 3)) * np.array(c) / 255
    p = {"leaf": m(leaf, keep=.3, contrast=.85, gain=.95), "autumn": m(autumn, keep=.3, contrast=.8, gain=1.05), "bark": m(bark, keep=.3, contrast=.85, gain=.95),
         "gold": np.clip(m(gold, keep=.15, contrast=.9, tint=(146, 114, 58)) * (.72 + .8 * m(bark, keep=.3).mean(2, keepdims=True)), 0, 1), "bronze": np.clip(m(gold, keep=.2, contrast=.9, tint=(104, 76, 46)) * (.55 + 1.5 * m(bark, keep=.3).mean(2, keepdims=True)), 0, 1), "bronze_d": m(gold, keep=.2, contrast=.75, tint=(72, 56, 38)),
         "leather": m(leather, keep=.2, contrast=.8, tint=(78, 55, 38)), "wood": m(wood, keep=.2, contrast=1.2, tint=(90, 66, 45)),
         "cloth_b": (m(weave, repeat=6, keep=.1, contrast=.3, tint=(112, 112, 112)), .36), "cloth_g": m(weave, repeat=6, keep=.1, contrast=.3, tint=(40, 62, 44)),
         "fur": m(fur, keep=.3, contrast=.7, gain=.78), "muzzle": m(fur, keep=.3, contrast=.5, tint=(122, 94, 68)), "feather": m(feather, keep=.4, gain=1.1),
         "bone": m(wood, keep=.2, contrast=.5, tint=(190, 178, 150)), "hair": m(wood, keep=.2, contrast=.9, tint=(184, 168, 128)),
         "moss": m(fur, keep=.3, contrast=1.0, tint=(66, 77, 42)), "crown": m(leaf, keep=.3, contrast=.9, tint=(82, 84, 44))}
    tall = bark[:bark.shape[0] // 2]  # long calm grain for trunks and limbs
    p["trunk"] = m(S.resize(tall, bark.shape[1], bark.shape[0]), keep=.2, contrast=.5, gain=1.0)
    p["jerkin"] = m(leather, keep=.2, contrast=.8, tint=(48, 60, 38))
    p["crown_d"] = m(leaf, keep=.3, contrast=.6, tint=(46, 54, 30))
    p["crown_g"] = m(leaf, keep=.3, contrast=.8, tint=(122, 100, 48))
    s = np.tile(scales(CELL // 2, 32), (2, 2))
    p["scale"] = (np.dstack([s] * 3), .2)
    def muted(a, sat, val):  # the drawings are dark and quiet
        grey = a @ (.3, .55, .15)
        return np.clip((grey[..., None] + (a - grey[..., None]) * sat) * val, 0, 1)
    for name, sat, val in (("leaf", .72, .74), ("autumn", .75, .72), ("leafshield", .72, .72), ("feather", .8, .78), ("scale", 1, 1)):
        if name == "leafshield":
            p[name] = leaf_veins(CELL)
        if name != "scale":
            p[name] = muted(p[name], sat, val)
    p["coat"] = m(fur, keep=.1, contrast=.3, tint=(132, 124, 110))  # the grey horse of the wood
    p["coat_d"] = m(fur, keep=.15, contrast=.4, tint=(70, 64, 57))
    p["black"], p["glow"], p["white"], p["skin"] = flat((18, 16, 14)), flat((255, 184, 56)), m(fur, keep=.1, contrast=.25, tint=(196, 190, 172)), flat((184, 140, 110))
    steel = p["gold"].mean(2, keepdims=True)
    p["steel"] = np.clip(steel / steel.mean() * np.array((172, 170, 164)) / 255, 0, 1)
    p["iron"] = p["steel"] * .48
    # ornaments, boxes on the 2048 sheet
    k = orn.shape[0] / 2048
    # as simple as the plain surfaces beside them: fine engraving melts into broad strokes
    im = Image.fromarray((orn * 255).astype("u1")).filter(ImageFilter.MedianFilter(7)).filter(ImageFilter.GaussianBlur(1.2))
    orn = np.asarray(im, float) / 255
    cut = lambda *b: S.cut_out(orn, [int(v * k) for v in b])
    tree, leaf_o, moon, flower = cut(95, 106, 731, 843), cut(761, 914, 1037, 1277), cut(1126, 906, 1473, 1264), cut(1518, 912, 1892, 1277)
    blue = p["cloth_b"][0]
    p["tree_b"] = S.put(blue * .8, .2, tree, .96)
    p["leaf_e"] = S.put(p["bronze"], 1, leaf_o, .92)
    p["leaf_au"] = S.put(p["gold"], 1, (leaf_o[0] * .66, leaf_o[1]), .92)
    p["bearhead"], p["owlhead"] = heads.cell("bear"), heads.cell("owl")  # the sculpted heads of kit/heads
    p["bearhead"] = (p["bearhead"][0] * .80, p["bearhead"][1])
    p["teal"] = flat((52, 160, 144))
    p["leaf_red"] = m(leaf, keep=.15, contrast=.35, tint=(116, 62, 34))
    p["robe_red"] = m(weave, repeat=6, keep=.15, contrast=.25, tint=(78, 34, 26))
    p["greygreen"] = m(wood, keep=.2, contrast=.4, tint=(128, 134, 104))
    p["birch"] = birch(m(wood, keep=.2, contrast=.35, tint=(146, 134, 114)))
    rgb, a = heads.cell("bear")  # the great beast: no blue war paint, and the cold dark brown of its drawing
    blue = np.clip((rgb[..., 2] - rgb[..., 0] * .72) / (rgb[..., 0] * .35 + .05), 0, 1)[..., None]
    brown = (rgb @ (.3, .55, .15))[..., None] * np.array((1.38, .88, .53))
    p["bearhead_w"] = np.clip((rgb + (brown - rgb) * blue) * (.66, .72, .76), 0, 1), a
    for name, tint in (("pelt", (70, 52, 36)), ("pelt_d", (48, 37, 27))):  # its fur: large calm planes, hardly any grain
        p[name] = m(fur, keep=0, contrast=.14, tint=tint)
    for name, (top, bottom) in {"band_leaf": (1359, 1533), "band_root": (1596, 1770), "band_knot": (1834, 1959)}.items():
        band = orn[int(top * k):int(bottom * k), int(103 * k):int(1943 * k)]
        w = int(band.shape[1] * STRIP_H / band.shape[0])
        band = S.resize(band, w, STRIP_H)
        p[name] = np.tile(band, (1, STRIP_W // w + 1, 1))[:, :STRIP_W]
    # the queen's face, hair and crown, painted for the older models: copied, so a new face there arrives here by a rebuild
    hero = np.asarray(Image.open(os.path.dirname(out) + "/beasts.png").convert("RGBA"), float)[3072:4096, 1024:2048] / 255
    p["hero"] = hero[..., :3], hero[..., 3]
    del p["bark"], p["feather"], p["jerkin"]  # bark is only a swatch; the other two gave their cells to the eagle
    p["deerskull"], p["woodowl"] = heads.cell("deerskull", 256), heads.cell("woodowl", 256)
    p["eaglehead"], p["eaglebody"] = heads.cell("eaglehead"), heads.cell("eaglebody")
    S.save(LAYOUT, p, out)
    # roughness and metalness of every cell, four to a row
    like = {"gold": (.55, .30), "bronze": (.56, .30), "bronze_d": (.52, .30), "steel": (.52, .22), "scale": (.48, .30), "leaf_e": (.48, .35), "tree_b": (.6, .15),
            "leafshield": (.55, .15), "leather": (.66, 0), "skin": (.75, 0)}
    surface = [like.get(n, (.95, 0)) for n in CELLS] + [(.9, 0)] * (-len(CELLS) % 4) + [(.75, 0)] * 3 + [(.6, .1)]
    surface = surface[:40]  # the shader has forty; what lies below the cells takes the last surface
    with open(out[:-4] + ".json", "w") as f:
        json.dump({"row": CELL / LAYOUT.size[1], "surface": surface}, f)
    print("wrote", out, LAYOUT.size)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(UNITS)) + "/game/assets/elf/units/kit.png")
