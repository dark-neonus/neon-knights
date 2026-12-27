"""Writes game/assets/human/units/kit.png from the two sheets (both generated with Gemini for this project):
tools/voice/env/bin/python -m kit.human_sheet (from assets_src/units)"""
import json, os, sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from .layout import CELL, STRIP_H, STRIP_W, head_faces
from . import heads
from .human_names import CELLS, LAYOUT, KHEAD
from . import sheet as S

SRC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, SRC + "/base")
from gltf import Gltf  # noqa: E402
PARTS = eval(open(SRC + "/base/atlas.py").read().split("\nPARTS = ")[1].split("}\n")[0] + "}")
BASE = SRC + "/packs/universal-base-characters/x/Universal Base Characters[Standard]/Base Characters/"


def main(out):
    mats, orn = S.read(SRC + "/units/sheets/mat_human.png"), S.read(SRC + "/units/sheets/orn_human.png")
    t = mats.shape[0] // 3
    sw = lambda i: mats[i // 3 * t:(i // 3 + 1) * t, i % 3 * t:(i % 3 + 1) * t]
    steel, dark, mail, gold, leather, linen, wool, fur, quilt = map(sw, range(9))
    m = lambda s, **k: S.material(s, CELL, **k)
    def plumes(size):  # four flight feathers side by side, root at the top: a pale shaft, soft barbs, greyer at the root
        y, x = np.mgrid[0:size, 0:size] / size
        k, a = np.minimum((x * 4).astype(int), 3), (x * 4) % 1 * 2 - 1
        c = np.array((214, 207, 190)) / 255 * np.array((1.0, .955, .98, 1.02))[k][..., None]
        c = c * (1 - .22 * np.clip(1 - y * 2.6, 0, 1) - .20 * np.clip(np.abs(a) * 2.4 - 1.5, 0, 1) - .16 * np.clip(y * 4 - 3.1, 0, 1))[..., None]
        c = c * (1 + .035 * np.sin((y * 34 - np.abs(a) * 3) * 2 * np.pi))[..., None]
        shaft = np.clip(1 - np.abs(a) / (.09 * (1.2 - y)), 0, 1)[..., None]
        return np.clip(c * (1 - shaft) + .93 * shaft, 0, 1)
    def calm_horse(old):
        """The horse's painting as flat planes: brown, a white blaze and socks, dark hooves, muzzle and eyes, only the broad
        shade of the old fur left. Places are those of his unwrapped hide, in 768ths."""
        from PIL import ImageDraw
        lum = gaussian_filter(old @ (.3, .59, .11), 26)
        shade = np.clip(1 + (lum / np.median(lum[300:720, 450:850]) - 1) * .45, .86, 1.10)[..., None]
        hide = Image.new("RGB", (768, 768), (108, 72, 50))
        d = ImageDraw.Draw(hide)
        white, hoof, dark = (198, 190, 176), (64, 54, 46), (52, 38, 30)
        for x0, x1 in ((230, 470), (600, 767)):  # the legs
            for y0, y1, h0, h1 in ((0, 138, 0, 72), (630, 767, 696, 767)):
                d.rectangle((x0, y0, x1, y1), fill=white)
                d.rectangle((x0, h0, x1, h1), fill=hoof)
        d.polygon([(52, 372), (130, 366), (196, 344), (210, 384), (198, 412), (130, 394), (52, 388)], fill=white)
        d.rectangle((0, 300, 46, 470), fill=dark)
        for y in (343, 415):
            d.ellipse((120, y - 8, 142, y + 8), fill=dark)
        return np.clip(np.asarray(hide.resize((1024, 1024), Image.LANCZOS), float) / 255 * shade, 0, 1)

    def pelt(tint):  # short soft fur without long streaks
        rng = np.random.default_rng(5)
        noise = lambda sy, sx: (lambda a: a / a.std())(gaussian_filter(rng.standard_normal((CELL, CELL)), (sy, sx), mode="wrap"))
        shade = 1 + .055 * noise(5, 2) + .045 * noise(2, 1) + .04 * noise(22, 22)
        return np.clip(shade[..., None] * np.array(tint) / 255, 0, 1)
    p = {"steel": m(steel, keep=.12, contrast=.8, gain=.56) * (1.0, .95, .87), "dark": m(dark, keep=.2, contrast=.7, gain=1.1),
         "mail": m(mail, repeat=4, keep=.0, contrast=.65, gain=.90), "gold": m(gold, keep=.15, contrast=.75, gain=.66),
         "leather": m(leather, keep=.2, contrast=.7, gain=.60), "linen": m(linen, repeat=2, contrast=.75, tint=(150, 136, 112)),
         "wool": (m(wool, repeat=2, contrast=.85, gain=.76), .2), "fur": m(fur, keep=.5),
         "quilt": m(quilt, repeat=3, keep=.1, contrast=.8, tint=(152, 136, 108)), "lionfur": pelt((138, 102, 60)),
         "feather": m(fur, keep=.3, tint=(40, 40, 52))}
    flat = lambda c: np.ones((CELL, CELL, 3)) * np.array(c) / 255
    p["skin"] = np.clip(flat((188, 138, 110)) * (.96 + .08 * m(linen, repeat=2)[..., :1] / .8), 0, 1)
    black = flat((14, 12, 14))
    p["black"], p["wax"], p["fire"] = black, flat((226, 214, 180)), flat((255, 196, 80))
    base = Gltf(BASE + "Godot - UE/Superhero_Male_FullBody.gltf")
    skin = max(base.prims(), key=lambda q: len(q["v"]))
    uv = skin["uv"][skin["f"][head_faces(skin)]].reshape(-1, 2)
    tex = S.read(BASE + "Textures/T_Superhero_Male_Ligh.png")
    n = tex.shape[0]
    (x0, y0), (x1, y1) = (uv.min(0) * n).astype(int), np.ceil(uv.max(0) * n).astype(int)
    p["face"] = S.resize(tex[y0:y1, x0:x1], CELL, CELL)
    # ornaments, boxes on the 2048 sheet
    k = orn.shape[0] / 2048
    cut = lambda *b: S.cut_out(orn, [int(v * k) for v in b])
    orn_cut = cut
    cut = lambda *b: (lambda c, a: (S.strokes(c, 6) * (.65, .61, .53), a))(*orn_cut(*b))  # aged gold
    lion, ramp, sun = cut(64, 106, 690, 806), cut(763, 122, 1272, 811), cut(1330, 117, 1985, 790)
    star, rosette, lily, seal = cut(99, 904, 525, 1333), cut(581, 906, 1005, 1333), cut(1079, 901, 1444, 1336), cut(1519, 906, 1948, 1333)
    wool_, gold_, steel_, linen_ = p["wool"][0], p["gold"], p["steel"], p["linen"]
    p["lion_w"], p["ramp_w"], p["sun_w"] = S.put(wool_, .2, lion, .92), S.put(wool_, .2, ramp, .9), S.put(wool_, .2, sun, .94)
    p["ramp_g"] = S.put(gold_ * .62, 1, ramp, .98)
    p["star_s"], p["rosette"] = S.put(steel_, 1, star, .9), S.put(p["leather"], 1, rosette, .96)
    p["lily_w"], p["seal_l"] = S.put(wool_, .2, lily, .8), S.put(linen_, 1, seal, .8)
    p["quilt_w"] = (np.clip(m(quilt, repeat=3, keep=.1) * .92, 0, 1), .2)
    p["sun_s"] = S.put(steel_, 1, sun, .98)
    p["white"] = m(steel, keep=.05, contrast=.5, tint=(172, 160, 134))
    for name, (top, bottom) in {"band_sun": (1444, 1587), "band_vine": (1640, 1783), "band_zig": (1839, 1948)}.items():
        band = orn[int(top * k):int(bottom * k), int(103 * k):int(1945 * k)]
        w = int(band.shape[1] * STRIP_H / band.shape[0])
        band = S.resize(band, w, STRIP_H) * (.65, .61, .53)
        p[name] = np.tile(band, (1, STRIP_W // w + 1, 1))[:, :STRIP_W]
    # the horse and the king's face, painted for the older models: copied, so a new face there arrives here by a rebuild
    im = np.asarray(Image.open(os.path.dirname(out) + "/beasts.png").convert("RGBA"), float) / 255
    part = lambda n: im[PARTS[n][1] - 2048:PARTS[n][1] - 2048 + PARTS[n][3], PARTS[n][0]:PARTS[n][0] + PARTS[n][2]]
    p["horse"] = calm_horse(im[:1024, :1024, :3]), im[:1024, :1024, 3]
    rgb, a = np.zeros((CELL, CELL, 3)), np.ones((CELL, CELL))
    for n, (x, y, w, h) in KHEAD.items():
        rgb[y:y + h, x:x + w] = S.resize(part(n)[..., :3], w, h)
    p["khead"] = rgb, a
    red = np.clip(m(wool, repeat=2, contrast=.55, tint=(80, 15, 24)), 0, 1)
    p["red"], p["red_lion"], p["red_sun"] = red, S.put(red, 1, ramp, .9), S.put(red, 1, sun, .92)
    # one sun on the king's cape: the cell is stretched over it, so the sun is drawn wide and low to look round there
    cape, ca = red.copy(), np.ones((CELL, CELL))
    w, h = int(CELL * .60), int(CELL * .31)
    rgb_s, a_s = S.resize(sun[0], w, h), S.resize(np.dstack([sun[1]] * 3), w, h)[..., :1]
    x, y = (CELL - w) // 2, int(CELL * .30) - h // 2
    cape[y:y + h, x:x + w] = cape[y:y + h, x:x + w] * (1 - a_s) + rgb_s * a_s
    p["red_cape"] = cape, ca
    fit = lambda a, n: S.resize(a[0] if isinstance(a, tuple) else a, *LAYOUT.rect[n][2:])
    p["red"], p["red_lion"], p["red_sun"] = fit(p["red"], "red"), (fit(p["red_lion"][0], "red_lion"), S.resize(np.dstack([p["red_lion"][1]] * 3), 256, 256)[..., 0]), (fit(p["red_sun"][0], "red_sun"), S.resize(np.dstack([p["red_sun"][1]] * 3), 256, 256)[..., 0])
    p["lionhead"], p["ravenhood"] = heads.cell("lion"), heads.cell("raven")
    p["grey"] = S.resize(pelt((112, 108, 104)), 256, 256)
    p["flame"] = np.clip(np.ones((128, 256, 3)) * np.array((226, 74, 6)) / 255, 0, 1)
    flat = lambda c: np.ones((128, 64, 3)) * np.array(c) / 255
    p["hide"] = flat((75, 69, 62)) * np.linspace(.45, 1.0, 64)[None, :, None]  # the elephant: warm grey, dark to light across
    p["ivory"] = flat((186, 170, 134))
    course = np.ones((128, 64))  # calm courses of great blocks; the right half is the darker stone of the foot
    course[20::21] = .74
    course[:, 32:] *= .68
    p["stone"] = flat((108, 96, 78)) * course[..., None]
    p["timber"] = flat((62, 32, 24)) * np.where(np.arange(64) % 16 < 2, .6, 1.0)[None, :, None]  # dark red-brown planks
    p["ice"] = S.resize(m(steel, keep=.1, contrast=1.3, tint=(182, 212, 232)), 256, 256)
    p["icerobe"] = S.resize(m(wool, repeat=2, contrast=.25, tint=(68, 94, 124)), 256, 256)
    p["wing"] = plumes(512)
    p["lionwhite"] = S.put(p["white"], 1, lion, .95)
    p["snowfur"] = np.clip(.45 + .55 * pelt((214, 218, 220)), 0, 1) * (.95, .97, 1.0)
    she = S.read(BASE + "Textures/T_Superhero_Female_Light_BaseColor.png")
    g = Gltf(BASE + "Godot - UE/Superhero_Female_FullBody.gltf")
    sk = max(g.prims(), key=lambda q: len(q["v"]))
    w = np.zeros(len(sk["v"]))
    for i, name in enumerate(sk["joints"]):
        if name in ("Head", "neck_01"):
            w += (sk["w"] * (sk["j"] == i)).sum(1)
    keep_ = (w > .6) & (sk["v"][:, 1] > 1.47)  # as human2.women cuts her head
    uv = sk["uv"][sk["f"][keep_[sk["f"]].all(1)]].reshape(-1, 2)
    n = she.shape[0]
    (x0, y0), (x1, y1) = (uv.min(0) * n), (uv.max(0) * n)
    sx = x0 + (np.arange(256) + .5) / 256 * (x1 - x0)
    sy = y0 + (np.arange(256) + .5) / 256 * (y1 - y0)
    p["wface"] = she[np.clip(sy.astype(int), 0, n - 1)][:, np.clip(sx.astype(int), 0, n - 1)][..., :3]
    S.save(LAYOUT, p, out)
    # roughness and metalness of every cell, four to a row; soft broad highlights, nothing mirrors
    like = {"steel": (.55, .22), "dark": (.58, .22), "mail": (.60, .22), "gold": (.50, .35), "ramp_g": (.52, .30), "star_s": (.55, .22), "sun_s": (.55, .22), "leather": (.66, 0), "rosette": (.6, .1), "skin": (.75, 0), "white": (.40, .12), "face": (.75, 0)}
    like["khead"] = (.7, 0)
    surface = [like.get(n, (.95, 0)) for n in CELLS] + [(.9, 0)] * (-len(CELLS) % 4) + [(.9, 0)] * 8 + [(.5, .3)] * 4
    with open(out[:-4] + ".json", "w") as f:
        json.dump({"row": CELL / LAYOUT.size[1], "surface": surface}, f)
    print("wrote", out, LAYOUT.size)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(SRC) + "/game/assets/human/units/kit.png")
