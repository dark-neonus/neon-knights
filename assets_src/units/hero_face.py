"""What a hero's head needs, by people: colours and marks of the painted face and the shape of the skull.
The shape makes the face (light and shade come from the sun and the baked shade), the paint only gives colour: eyes, brows, lips, beard, hairline.
The painting (faces/, front view, even light) gives the soft tones of the skin and where the beard is; it is made calm and flat like the rest
of the game, and the features are drawn anew, clean, at the places of the sculpted ones.
A new people: a painting and one entry to FACES. Read by heroes.py (in Blender, no PIL) and hero_paint.py."""
import os
import numpy as np

BOX = (-.11, .22, 1.805, .22)  # the sheet's "face" is a front projection: left x, width, top y, height (m)

# at: height of eyes, foot of the nose, mouth, chin (m). ex: an eye from the middle. eye: rise of the upper lid, drop of the lower, lift of the outer corner.
# brows: three points (x, y) from the nose outwards, thickness at both ends. mouth: half width, lift of the corner left and right in the picture.
# hairline: height at the middle, fall towards the temples, depth of a widow's peak. under: below this height the head takes plain skin.
# skull: cranium and face = half width, jaw = (half width, height) of the jaw's corner, chin = half width, cheek = fullness,
# nose = half width of its wings, brow = thickness of the ridge, beard = thickness of the beard over the jaw, ear = tip of a pointed ear.
FACES = {
    "H": dict(picture="face_human.png", cx=329, pupil=78.5,
              rows=[(1.790, 135, .060, 120), (1.755, 215, .068, 150), (1.7155, 307, .071, 162), (1.672, 415, .070, 162), (1.643, 481, .071, 156), (1.615, 552, .060, 124), (1.586, 614, .034, 58)],
              at=(1.7155, 1.672, 1.6430, 1.598), ex=.0325, eye=(.0052, .0036, .0004), iris=(.22, .36, .50), skin=(.73, .495, .355), lip=(.60, .36, .29), brow=(.34, .23, .12),
              brows=((.013, 1.7325), (.036, 1.7375), (.057, 1.7335), .0072, .0028), mouth=(.0220, .0008, .0008), hairline=(1.800, .25, 0), under=1.55,
              skull=dict(cranium=.090, face=.080, jaw=(.068, 1.638), chin=.027, cheek=.0285, nose=.0122, brow=.0110, beard=.0055)),
    "E": dict(picture="face_elf.png", cx=303, pupil=74.5,
              rows=[(1.790, 135, .045, 90), (1.750, 215, .062, 135), (1.7155, 298, .067, 148), (1.671, 404, .063, 142), (1.6455, 456, .055, 126), (1.625, 505, .040, 96), (1.605, 545, .017, 38)],
              at=(1.7155, 1.671, 1.6455, 1.605), ex=.0318, eye=(.0070, .0042, .0024), iris=(.10, .56, .28), skin=(.85, .655, .545), even=.4, lip=(.72, .25, .27), brow=(.36, .26, .16),
              brows=((.012, 1.7345), (.038, 1.7420), (.058, 1.7385), .0046, .0016), mouth=(.0205, .0016, .0016), hairline=(1.802, .30, 0), under=1.586,
              skull=dict(cranium=.090, face=.071, jaw=(.044, 1.646), chin=.012, cheek=.0275, nose=.0086, brow=.0072, beard=0, snub=.0040, ear=(.166, 1.762, -.068))),
    "N": dict(picture="face_necropolis.png", cx=303, pupil=96,
              rows=[(1.790, 50, .050, 128), (1.755, 130, .063, 168), (1.7155, 246, .069, 188), (1.669, 385, .065, 180), (1.643, 456, .065, 168), (1.620, 520, .052, 132), (1.598, 578, .034, 82)],
              at=(1.7155, 1.669, 1.6430, 1.598), ex=.0325, eye=(.0038, .0030, .0026), iris=(.34, .09, .06), skin=(.77, .70, .675), lip=(.55, .31, .32), brow=(.045, .035, .045),
              brows=((.0105, 1.7265), (.040, 1.7385), (.059, 1.7440), .0064, .0008), mouth=(.0215, -.0006, .0030), hairline=(1.800, .10, .026), under=1.586,
              skull=dict(cranium=.089, face=.069, jaw=(.057, 1.637), chin=.022, cheek=.0243, nose=.0102, brow=.0112, beard=0)),
}


def beard_of(who, ax, y):
    """Where the king's beard grows: 0..1, over the jaw up to the hair, and over the lip."""
    ey, ny, my, cy = FACES[who]["at"]
    jaw = np.clip((ny - .004 - .75 * np.clip(ax - .030, 0, .03) - y) / .012 + np.clip((ax - .060) / .007, 0, 1) * np.clip((ey - .012 - y) / .012, 0, 1), 0, 1)
    jaw = np.maximum(jaw, np.clip((ax - .052) / .006, 0, 1) * np.clip((ey + .008 - y) / .010, 0, 1))  # up to the hair before the ears
    open_ = np.clip((np.hypot((ax - 0) / 1.9, y - my + .001) - .0115) / .004 + np.clip((my - .012 - y) / .004, 0, 1), 0, 1)  # the lips stay free
    lip = np.exp(-((y - (my + .0108 - ax * .24)) / .0055) ** 4) * np.clip((.033 - ax) / .008, 0, 1)
    side = np.clip((ax - .022 + np.clip(my - .010 - y, 0, 1) * 4) / .010, 0, 1)
    return np.maximum(jaw * side * open_, lip) * np.clip((.084 - ax) / .006, 0, 1)


def box(a, r):
    """Mean over a square of side 2r + 1."""
    for ax in (0, 1):
        pad = [(r + 1, r) if k == ax else (0, 0) for k in range(a.ndim)]
        t = np.cumsum(np.pad(a, pad, mode="edge"), ax, dtype="f8")
        k = 2 * r + 1
        a = (np.take(t, range(k, t.shape[ax]), ax) - np.take(t, range(0, t.shape[ax] - k), ax)) / k
    return a


def kuwahara(a, r):
    """Flat brush strokes with sharp borders, as in assets_src/ui/post.py (no scipy here)."""
    lum, o = a.mean(-1), r // 2 + r % 2
    m = box(lum, r // 2); var = box(lum * lum, r // 2) - m * m; col = box(a, r // 2)
    shift = lambda x, sy, sx: np.roll(x, (sy * o, sx * o), (0, 1))
    best, out = None, None
    for sy in (-1, 1):
        for sx in (-1, 1):
            v, c = shift(var, sy, sx), shift(col, sy, sx)
            k = v < best if best is not None else True
            best, out = v if best is None else np.where(k, v, best), c if out is None else np.where(k[..., None], c, out)
    return out


def painting(who, X, Y):
    """The portrait warped so that its landmarks fall on those of the head."""
    from PIL import Image
    f = FACES[who]
    pic = np.asarray(Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "faces", f["picture"])).convert("RGB"), "f8") / 255
    y, row, W, w = (np.array(c, float) for c in zip(*f["rows"][::-1]))
    v, half, edge, ax = np.interp(Y, y, row), np.interp(Y, y, w), np.interp(Y, y, W), np.abs(X)
    u = np.where(ax < f["ex"], ax / f["ex"] * f["pupil"], f["pupil"] + (ax - f["ex"]) / (edge - f["ex"]).clip(.004) * (half - f["pupil"]).clip(4))
    u = np.clip(f["cx"] + np.sign(X) * np.minimum(u, half - 6), 0, pic.shape[1] - 1.001); v = np.clip(v, 0, pic.shape[0] - 1.001)
    i, j = v.astype(int), u.astype(int); a, b = (v - i)[..., None], (u - j)[..., None]
    return pic[i, j] * (1 - a) * (1 - b) + pic[i + 1, j] * a * (1 - b) + pic[i, j + 1] * (1 - a) * b + pic[i + 1, j + 1] * a * b, edge


def paint(who, hair, n=1024):
    """The face on the sheet (n, n, 3), seen from the front."""
    from PIL import Image, ImageDraw, ImageFilter
    f = FACES[who]
    ey, ny, my, cy = f["at"]
    ex, iris = f["ex"], np.array(f["iris"])
    rng = np.random.default_rng(7)
    X, Y = np.meshgrid(BOX[0] + (np.arange(n) + .5) / n * BOX[1], BOX[2] - (np.arange(n) + .5) / n * BOX[3])
    ax = np.abs(X)
    px = lambda x, y: ((x - BOX[0]) / BOX[1] * n * 2, (BOX[2] - y) / BOX[3] * n * 2)
    wide = lambda w: max(1, int(w / BOX[1] * n * 2))
    def layer(fn, blur=0.0):
        im = Image.new("L", (n * 2, n * 2)); fn(ImageDraw.Draw(im)); im = im.resize((n, n), Image.LANCZOS)
        return np.asarray(im.filter(ImageFilter.GaussianBlur(blur)) if blur else im, "f4") / 255
    mix = lambda c, col, a: c + (np.asarray(col) - c) * np.clip(a, 0, 1)[..., None]
    g = lambda x, y, sx, sy: np.exp(-((ax - x) / sx) ** 2 - ((Y - y) / sy) ** 2)
    poly = lambda pts: lambda d: [d.polygon([px(k * x, y) for x, y in pts], fill=255) for k in (-1, 1)]
    def line(d, pts, w0, w1=None, fill=255):
        p = np.array(pts, float); t = np.linspace(0, len(p) - 1, 40); i = np.arange(len(p))
        q = np.stack([np.interp(t, i, p[:, k]) for k in (0, 1)], 1)
        for k, (a, b) in enumerate(zip(q, q[1:])):
            d.line([px(*a), px(*b)], fill=fill, width=wide(w0 + ((w0 if w1 is None else w1) - w0) * k / 38))
    both = lambda pts, w0, w1=None: lambda d: [line(d, [(k * x, y) for x, y in pts], w0, w1) for k in (-1, 1)]

    # the painting, calmed: brush strokes, its own light almost taken out, a few tones of one skin colour
    pic, half = painting(who, X, Y)
    flat = kuwahara(pic, 9)
    lum = flat.mean(-1)
    cheek = (np.abs(ax - .042) < .010) & (np.abs(Y - 1.690) < .008) | (ax < .020) & (np.abs(Y - 1.752) < .010)
    measured = np.median(flat[cheek], 0)
    skin = np.array(f["skin"])  # this one colour is all the skin of the hero
    inside = np.clip((half - ax) / .022, 0, 1) * np.clip((Y - cy - .004) / .012, 0, 1) * np.clip((1.790 - Y) / .015, 0, 1)
    inside = inside * inside * (3 - 2 * inside)
    # brows, eyes, nose holes, mouth: left out of the painting, drawn below
    marks = np.exp(-((ax - ex - .002) / .027) ** 4 - ((Y - ey - .012) / .023) ** 4) + np.exp(-(ax / .030) ** 4 - ((Y - my) / .016) ** 4) + np.exp(-(ax / .019) ** 4 - ((Y - ny - .002) / .007) ** 4)
    marks = np.clip(marks * 1.4, 0, 1)
    weight = inside * (1 - marks) + 1e-4
    low = box(box(lum * weight, 45), 45) / box(box(weight, 45), 45)
    d = np.round(np.clip((lum / low - 1) * .35, -.07, .045) / .035) * .035
    chroma = (flat / np.maximum(lum, .05)[..., None]) / (measured / measured.mean())
    tones = box((1 + d)[..., None] * (1 + np.clip(chroma - 1, -.08, .08) * .4), 3)
    c = skin * (1 + (tones - 1) * (inside * (1 - marks) * f.get("even", 1))[..., None])
    c = mix(c, skin * (1.0, .80, .78), f.get("even", 1) * .18 * g(.046, 1.682, .020, .017) + .10 * g(0, ny + .008, .011, .009))

    # eyes: almonds of natural size, the upper lid over the iris
    top_h, low_h, tilt = f["eye"]; big = max(1, (top_h + low_h) / .0090); w = .0130 * big ** .6; t = np.linspace(0, 1, 20)
    arc = lambda h, p: [(ex - w + 2 * w * q, ey + tilt * (q - .5) + h * np.sin(np.pi * q) ** p) for q in t]
    top, low = arc(top_h, .8), arc(-low_h, .9)
    eye = layer(poly(top + low[::-1]))
    ball = np.ones((n, n, 3)) * (.82, .77, .74)
    r = np.hypot(ax - ex, Y - ey) / big ** .8
    disc = lambda d, soft=.0005: np.clip((d - r) / soft + .5, 0, 1)
    ball = mix(ball, iris * .35, disc(.0060))
    ball = mix(ball, iris, disc(.0049))
    ball = mix(ball, (.025, .018, .018), disc(.0024))
    ball = mix(ball, (.95, .95, .95), np.clip((.0012 - np.hypot(X - np.sign(X) * ex + .0018, Y - ey - .0012)) / .0004, 0, 1))
    ball = mix(ball, skin * .42, layer(both(top, .0030), 5) * .7)  # shadow of the lid
    c = mix(c, ball, eye)
    c = mix(c, skin * .78, layer(both([(x, y + .0042) for x, y in top[2:-1]], .0012), 3) * .55)  # fold of the lid
    c = mix(c, (.10, .06, .05), layer(both(top, .0014, .0022), 1.0))
    c = mix(c, skin * .60, layer(both(low[2:-2], .0007), 1.2) * .6)

    # brows: one clean shape each, thick at the nose, with a few hairs in it
    (a, b, e, t0, t1) = f["brows"]
    q = np.linspace(0, 1, 24)
    bx = (1 - q) ** 2 * a[0] + 2 * q * (1 - q) * (2 * b[0] - (a[0] + e[0]) / 2) + q * q * e[0]
    by = (1 - q) ** 2 * a[1] + 2 * q * (1 - q) * (2 * b[1] - (a[1] + e[1]) / 2) + q * q * e[1]
    th = (t0 + (t1 - t0) * q ** 1.4) * np.clip(q * 6 + .6, 0, 1)
    brow = layer(poly(list(zip(bx, by + th / 2)) + list(zip(bx[::-1], (by - th / 2)[::-1]))), 1.3)
    fine = np.asarray(Image.fromarray((rng.random((340, 90)) * 255).astype("u1")).resize((n, n), Image.BICUBIC), "f4") / 255
    c = mix(c, np.array(f["brow"]) * (.85 + .3 * fine)[..., None], brow * (.94 if who != "E" else .85))

    # nostrils
    c = mix(c, skin * (.42, .30, .28), layer(lambda d: [d.ellipse([*px(k * .0060 - .0030, ny + .0036), *px(k * .0060 + .0030, ny + .0006)], fill=255) for k in (-1, 1)], 1.6) * .8)

    # lips
    hw, sl, sr = f["mouth"]; s = np.linspace(-1, 1, 33)
    lift = np.where(s < 0, sl, sr) * s * s
    seam = my + lift + .0006 * np.exp(-(s / .18) ** 2) * -1
    up = my + lift + (.0060 * (1 - s * s) ** .8 - .0016 * np.exp(-(s / .16) ** 2))
    dn = my + lift - .0078 * (1 - np.abs(s) ** 2.4)
    upper = layer(lambda d: d.polygon([px(hw * x, y) for x, y in zip(s, up)] + [px(hw * x, y) for x, y in zip(s[::-1], seam[::-1])], fill=255), 1.4)
    lower = layer(lambda d: d.polygon([px(hw * x, y) for x, y in zip(s, seam)] + [px(hw * x, y) for x, y in zip(s[::-1], dn[::-1])], fill=255), 1.8)
    lip = np.array(f["lip"])
    c = mix(c, lip * .86, upper * .92); c = mix(c, np.minimum(lip * 1.08, 1), lower * .9)
    c = mix(c, lip * .42, layer(lambda d: line(d, list(zip(hw * 1.06 * s, seam)), .0013), .9) * .95)

    strands = lambda count, pick, length, w: layer(lambda d: [line(d, [(x, y), (x - np.sign(x) * length * .25, y - length)], w) for x, y in pick(count)], .5)
    tone = np.array(hair)
    if f["skull"]["beard"]:  # short full beard in the colour of the hair, in soft strands
        m = np.asarray(Image.fromarray((beard_of(who, ax, Y) * 255).astype("u1")).filter(ImageFilter.GaussianBlur(3)), "f4") / 255
        locks = np.round(np.clip(lum / box(lum, 40) - 1, -.25, .25) / .12) * .12  # the painted beard in three tones
        c = mix(c, tone * (.80 + .6 * box(locks, 3))[..., None], m * .96)
        def pick(count):
            p = np.c_[rng.uniform(-.085, .085, count * 4), rng.uniform(1.585, 1.70, count * 4)]
            return p[beard_of(who, np.abs(p[:, 0]), p[:, 1]) > .8][:count]
        for k, a in ((.62, .55), (1.12, .50)):  # broad strokes like the locks of the hair
            c = mix(c, np.minimum(tone * k, 1), strands(230, pick, .012, .0024) * a * np.clip(m * 1.3, 0, 1))
        # towards the ears the beard turns into the hair, in the same strands
        side_grain = np.asarray(Image.fromarray((rng.random((20, 150)) * 255).astype("u1")).resize((n, n), Image.BICUBIC), "f4") / 255
        c = mix(c, tone * (.70 + .55 * side_grain)[..., None], m * np.clip((ax - .050) / .014, 0, 1) * np.clip((Y - 1.645) / .035, 0, 1))
    if who == "N":  # thin curled moustache and a pointed beard
        curl = [(.0015, my + .0108), (.014, my + .0098), (.026, my + .0050), (.034, my + .0036), (.040, my + .0075), (.038, my + .0118)]
        c = mix(c, tone, layer(both(curl, .0046, .0009), 1.0) * .97)
        point = [(-.0075, my - .0125), (.0075, my - .0125), (.0035, my - .022), (.014, cy + .014), (.010, cy + .002), (0, cy - .014), (-.010, cy + .002), (-.014, cy + .014), (-.0035, my - .022)]
        c = mix(c, tone, layer(lambda d: d.polygon([px(*p) for p in point], fill=255), 1.6) * .97)

    # the hairline and the temples: a smooth edge, which the triangles of the mesh cannot give
    top_y, fall, peak = f["hairline"]
    edge = top_y - fall * ax - peak * np.clip(1 - ax / .026, 0, 1) - .10 * np.clip((ax - .058) / .022, 0, 1) + .14 * np.clip((ax - .078) / .006, 0, 1)
    grain = np.asarray(Image.fromarray((rng.random((20, 150)) * 255).astype("u1")).resize((n, n), Image.BICUBIC), "f4") / 255
    c = mix(c, tone * (.70 + .55 * grain)[..., None], (Y - edge) / .003 + .5)
    return np.clip(c, 0, 1)


def skull(who):
    """Distance function of the head, to be sculpted."""
    from common import ell, cap, join, carve, mirrored
    f = FACES[who]; s, ex = f["skull"], f["ex"]
    ey, ny, my, cy = f["at"]
    jw, jy = s["jaw"]
    hw = f["mouth"][0]

    def fn(p):
        q = mirrored(p)
        d = join(.030, ell(q, (0, 1.746, -.020), (s["cranium"], .098, .102)), ell(q, (0, 1.682, .014), (s["face"], .072, .068)), ell(q, (0, 1.772, .024), (.066, .040, .062)))
        # jaw, chin and full cheeks
        d = join(.020, d, cap(q, (jw, jy, .020), (s["chin"], cy + .016, .066), .0165), ell(q, (0, cy + .017, .072), (s["chin"] + .004, .016, .018)))
        d = join(.020, d, ell(q, (.038, 1.672, .052), (s["cheek"], s["cheek"], .027)))
        d = join(.012, d, cap(q, (.044, 1.695, .064), (s["face"] - .007, 1.701, .012), .0130))  # cheekbone
        d = join(.011, d, cap(q, (.010, ey + .0215, .080), (.054, ey + .024, .057), s["brow"]))  # brow ridge
        # sockets, the eyeballs set back in them, lids over and under
        d = carve(.009, d, ell(q, (ex + .001, ey, .100), (.0215, .0140, .024)))
        d = join(.003, d, ell(q, (ex, ey, .0660), (.0160, .0125, .0140)))
        d = join(.0035, d, cap(q, (ex - .013, ey + .0062, .0765), (ex + .001, ey + .0092, .0802), .0032), cap(q, (ex + .001, ey + .0092, .0802), (ex + .014, ey + .0066, .0745), .0032))
        d = join(.0035, d, cap(q, (ex - .011, ey - .0064, .0758), (ex + .011, ey - .0060, .0752), .0024))
        # nose: bridge, tip and wings
        d = join(.0075, d, cap(q, (0, ey + .006, .082), (0, ny + .012, .1085 - s.get("snub", 0)), .0068, .0090))
        d = join(.0050, d, ell(q, (s["nose"] * .80, ny + .0075, .0945), (s["nose"] * .66, .0068, .0095)), ell(q, (0, ny + .0105, .1065 - s.get("snub", 0)), (.0090, .0088, .0095)))
        # lips and the line between them
        d = join(.0055, d, cap(q, (0, my + .0046, .0872), (hw * .80, my + .0012, .0775), .0052), cap(q, (0, my - .0052, .0860), (hw * .66, my - .0032, .0775), .0062))
        d = carve(.0025, d, cap(q, (0, my, .0945), (hw, my + .0005, .0815), .0010 if s["beard"] else .0016))
        if s["beard"]:  # a thin shell of beard over the jaw
            m = beard_of(who, np.abs(p[..., 0]), p[..., 1]) * np.clip((p[..., 2] + .012) / .03, 0, 1)
            d = join(.010, d - s["beard"] * m, ell(q, (0, cy + .004, .064), (.034, .018, .027)))
        if "ear" in s:
            return join(.006, d, cap(q, (s["cranium"] - .010, 1.690, -.012), s["ear"], .0165, .0025))
        return join(.008, d, ell(q, (s["cranium"] - .004, 1.695, -.014), (.010, .027, .016)))
    return fn
