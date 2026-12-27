"""What a hero's head needs, by people: colours and marks of the painted face and the shape of the skull.
The shape lies halfway between the first heads (old_shapes) and fuller, rounder ones (full_shape); the paint is flat, painted by code.
A new people: one entry to FACES and one to old_shapes (or the full shape alone). Read by heroes.py (in Blender, no PIL) and hero_paint.py."""
import numpy as np

BOX = (-.11, .22, 1.805, .22)  # the sheet's "face" is a front projection: left x, width, top y, height (m)

# look: colours of the paint. at: height of eyes, foot of the nose, mouth, chin (m). ex: an eye from the middle.
# hairline: height at the middle, fall towards the temples, depth of a widow's peak. under: below this height the head takes plain skin.
# skull: cranium and face = half width, jaw = (half width, height) of the jaw's corner, chin = half width, cheek = fullness,
# nose = half width of its wings, brow = thickness of the ridge, beard = thickness of the beard over the jaw, ear = tip of a pointed ear.
FACES = {
    "H": dict(at=(1.7155, 1.6745, 1.6410, 1.598), ex=.0315, mouth=(.0225,), hairline=(1.800, .25, 0), under=1.55,
              look=dict(skin=(.80, .57, .44), iris=(.24, .45, .66), lip=(.62, .32, .28), brow=(.36, .25, .14)),
              skull=dict(cranium=.090, face=.079, jaw=(.063, 1.638), chin=.025, cheek=.0285, nose=.0118, brow=.0108, beard=.0055)),
    "E": dict(at=(1.7155, 1.675, 1.6410, 1.603), ex=.0315, mouth=(.0188,), hairline=(1.802, .30, 0), under=1.586,
              look=dict(skin=(.90, .715, .61), iris=(.24, .66, .48), lip=(.76, .33, .34), brow=(.56, .45, .32)),
              skull=dict(cranium=.089, face=.070, jaw=(.041, 1.646), chin=.009, cheek=.0275, nose=.0080, brow=.0072, beard=0, snub=.0030, ear=(.170, 1.763, -.069))),
    "N": dict(at=(1.7155, 1.6755, 1.6410, 1.598), ex=.0315, mouth=(.0220,), hairline=(1.800, .10, .024), under=1.586,
              look=dict(skin=(.87, .79, .73), iris=(.42, .13, .08), lip=(.62, .32, .29), brow=(.05, .04, .05)),
              skull=dict(cranium=.089, face=.069, jaw=(.055, 1.637), chin=.020, cheek=.0245, nose=.0095, brow=.0110, beard=0)),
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


def paint(who, hair, n=1024):
    """The face on the sheet (n, n, 3), seen from the front."""
    from PIL import Image, ImageDraw, ImageFilter
    f, WHO, rng = FACES[who], who, np.random.default_rng(12)
    LOOK = dict(f["look"], hair=hair)
    def noise(h, w, cells):
        g = rng.random((max(2, int(cells * h / max(h, w))) + 1, max(2, int(cells * w / max(h, w))) + 1)).astype("f4")
        return np.asarray(Image.fromarray(g).resize((w, h), Image.BICUBIC))
    X, Y = np.meshgrid((np.arange(n) + .5) / n * .22 - .11, 1.805 - (np.arange(n) + .5) / n * .22)
    ax = np.abs(X); c = np.ones((n, n, 3)) * np.array(LOOK["skin"])
    g = lambda x, y, sx, sy: np.exp(-((ax - x) / sx) ** 2 - ((Y - y) / sy) ** 2)[..., None]
    mix = lambda c, col, a: c * (1 - np.clip(a, 0, 1)) + np.array(col) * np.clip(a, 0, 1)
    red = {"H": (.74, .40, .31), "E": (.93, .52, .46), "N": (.80, .58, .52)}[WHO]; dark = np.array(LOOK["skin"]) * {"H": (.55, .47, .45), "E": (.70, .55, .52), "N": (.60, .52, .56)}[WHO]
    c = mix(c, red, (.26 if WHO == "E" else .45) * g(.048, 1.680, .022, .018) + .35 * g(0, 1.688, .014, .014))
    c = mix(c, dark, {"N": .30, "H": .30, "E": .20}[WHO] * g(.030, 1.724, .024, .013) + (.06 if WHO == "E" else .16) * g(.0155, 1.708, .006, .022))
    c = mix(c, np.minimum(np.array(LOOK["skin"]) * 1.22, 1), .55 * g(0, 1.705, .006, .028) + .45 * g(.050, 1.700, .016, .008) + .30 * g(0, 1.775, .040, .018) + .3 * g(0, 1.612, .012, .008))
    c = c * (1 + .03 * (noise(n, n, 300) - .5) + .015 * (noise(n, n, 40) - .5))[..., None]
    px = lambda x, y: ((x + .11) / .22 * n * 2, (1.805 - y) / .22 * n * 2)
    def layer(fn, blur=0):
        im = Image.new("L", (n * 2, n * 2)); fn(ImageDraw.Draw(im)); im = im.resize((n, n), Image.LANCZOS)
        return np.asarray(im.filter(ImageFilter.GaussianBlur(blur)) if blur else im, "f4")[..., None] / 255
    line = lambda d, pts, w: d.line([px(*p) for p in pts], fill=255, width=int(w / .22 * n * 2), joint="curve")
    S2 = (-1, 1); t = np.linspace(0, 1, 24)
    tilt = {"H": .000, "E": .0045, "N": .0035}[WHO]; tall = {"H": .0062, "E": .0092, "N": .0056}[WHO]; wide = {"H": .0150, "E": .0172, "N": .0155}[WHO]
    ex, ey = .0315, 1.7155
    top = lambda k: [(k * (ex - wide + 2 * wide * q), ey - .0015 + tilt * q + tall * np.sin(np.pi * q ** .85)) for q in t]
    low = lambda k: [(k * (ex - wide + 2 * wide * q), ey - .0015 + tilt * q - tall * .62 * np.sin(np.pi * q ** 1.1)) for q in t]
    eye = layer(lambda d: [d.polygon([px(*p) for p in top(k) + low(k)[::-1]], fill=255) for k in S2])
    def ball(r, fx=0.0, fy=0.0):
        return layer(lambda d: [d.ellipse([*px(k * ex + fx - r, ey + .001 + fy + r), *px(k * ex + fx + r, ey + .001 + fy - r)], fill=255) for k in S2])
    white = np.ones((n, n, 3)) * ((.93, .91, .88) if WHO != "N" else (.86, .72, .70))
    r = .0076 if WHO == "E" else .0060
    iris = np.array(LOOK["iris"])
    white = mix(white, iris * .25, ball(r * 1.06)); white = mix(white, iris * 1.05, ball(r * .84)); white = mix(white, np.minimum(iris * 1.7 + .1, 1), ball(r * .62, 0, -.0012) * .7); white = mix(white, (.02, .02, .02), ball(r * .42)); white = mix(white, (1, 1, 1), ball(r * .22, -.0019, .0021))
    white = mix(white, (.18, .12, .12), layer(lambda d: [line(d, top(k), .0036) for k in S2], 5) * .8)  # shadow of the lid
    c = mix(c, white, eye)
    c = mix(c, (.07, .045, .04), layer(lambda d: [line(d, top(k), .0021) for k in S2], .7)); c = mix(c, dark * .7, layer(lambda d: [line(d, low(k), .0009) for k in S2], 1) * .8)
    if WHO == "E":  # long lashes and a green shadow on the lids
        c = mix(c, (.07, .045, .04), layer(lambda d: [line(d, [(k * (ex + wide * .9), ey + tilt), (k * (ex + wide * 1.22), ey + tilt + .0045)], .0016) for k in S2], .6)); c = mix(c, (.45, .55, .30), .35 * g(.034, 1.7275, .016, .0045))
    c = mix(c, dark, layer(lambda d: [line(d, [(x, y + .0040) for x, y in top(k)], .0012) for k in S2], 1.5) * .75)
    def brows(d):
        q = np.random.default_rng(3)
        arch = {"H": (.0010, .0100, .0050), "E": (.0110, .0040, .0018), "N": (.0085, .0100, .0040)}[WHO]  # rise, thickness, end
        for k in S2:
            for _ in range(170):
                u = q.random(); x = .012 + .040 * u; y = 1.7365 + arch[0] * u + .004 * np.sin(np.pi * u) + (q.random() - .5) * (arch[1] * (1 - u) + arch[2] * u) * .8
                line(d, [(k * x, y), (k * (x + .0055), y + .0022 - .0035 * u)], .0008)
    c = mix(c, LOOK["brow"], layer(brows, .6) * .92)
    m = 1.6410  # mouth
    up = lambda q: m + .0008 + .0044 * np.sin(np.pi * q) * (1 - .30 * np.exp(-((q - .5) / .09) ** 2)); dn = lambda q: m - (.0066 if WHO == "E" else .0050) * np.sin(np.pi * q)
    hw = .0185 if WHO == "E" else .0225
    lips = layer(lambda d: d.polygon([px(-hw + 2 * hw * q, up(q)) for q in t] + [px(-hw + 2 * hw * q, dn(q)) for q in t[::-1]], fill=255), 1.5)
    c = mix(c, LOOK["lip"], lips * .85); c = mix(c, np.minimum(np.array(LOOK["lip"]) * 1.5, 1), lips * .5 * g(.004, 1.6365, .010, .0018))
    c = mix(c, np.array(LOOK["lip"]) * .30, layer(lambda d: line(d, [(-hw * 1.05 + 2.1 * hw * q, m + (.0016 if WHO == "E" else -.0004) * (2 * q - 1) ** 2) for q in t], .0012), .8))
    c = mix(c, dark * .5, layer(lambda d: [d.ellipse([*px(k * .0062 - .0026, 1.6765), *px(k * .0062 + .0026, 1.6735)], fill=255) for k in S2], 2) * .8)
    if WHO != "E":  # folds of age
        c = mix(c, dark * .8, layer(lambda d: [line(d, [(k * .0045, 1.735), (k * .0060, 1.748)], .0012) for k in S2] + [line(d, [(x * .036, y + .002 * np.cos(x * 2.2)) for x in np.linspace(-1, 1, 14)], .0010) for y in (1.764, 1.774)] + [line(d, [(k * .050, 1.716 + a), (k * .060, 1.717 + 2.2 * a)], .0009) for k in S2 for a in (-.003, .001, .005)], 1.8) * .25)
    if f["skull"]["beard"]:
        m = np.asarray(Image.fromarray((beard_of(who, ax, Y) * 255).astype("u1")).filter(ImageFilter.GaussianBlur(3)), "f4") / 255
        m = np.clip((m - .5) * 2.6 + .5, 0, 1)
        c = mix(c, np.array(hair) * .8, (m * (.75 + .5 * (noise(n, n, 400) - .5)))[..., None] * (1 - lips))
    if WHO == "N":
        c = mix(c, LOOK["hair"], layer(lambda d: [line(d, [(k * .001, 1.6575), (k * .016, 1.6555), (k * .031, 1.6500)], .0052) for k in S2] + [d.polygon([px(-.013, 1.624), px(.013, 1.624), px(.007, 1.596), px(-.007, 1.596)], fill=255)], 2) * .95)
    # the hairline and the temples: a smooth edge; beyond the ears all stays plain skin (neck, chest and ears are cut from there)
    top_y, fall, peak = f["hairline"]
    edge = top_y - fall * ax - peak * np.clip(1 - ax / .026, 0, 1) - .10 * np.clip((ax - .058) / .022, 0, 1) + .14 * np.clip((ax - .078) / .006, 0, 1)
    grain = np.asarray(Image.fromarray((rng.random((20, 150)) * 255).astype("u1")).resize((n, n), Image.BICUBIC), "f4") / 255
    c = mix(c, np.array(hair) * (.70 + .55 * grain)[..., None], ((Y - edge) / .003 + .5)[..., None])
    return np.clip(c, 0, 1)



def full_shape(who):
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


def old_shapes():
    """The first heads of the three heroes."""
    from common import ell, cap, join, carve, mirrored
    def king(p):
        q = mirrored(p)
        d = join(.030, ell(q, (0, 1.745, -.020), (.081, .098, .104)), ell(q, (0, 1.655, .020), (.066, .076, .068)))
        d = join(.016, d, cap(q, (.046, 1.690, .060), (.070, 1.695, .010), .015), cap(q, (0, 1.600, .070), (.026, 1.606, .056), .020))
        d = join(.010, d, cap(q, (.012, 1.7385, .080), (.056, 1.741, .058), .0115))
        d = carve(.010, d, ell(q, (.0315, 1.7155, .104), (.019, .0105, .024)))
        d = join(.004, d, ell(q, (.0315, 1.7155, .0665), (.0155, .0135, .0145)))
        d = join(.007, d, cap(q, (0, 1.732, .084), (0, 1.688, .109), .0090, .0112), ell(q, (.0110, 1.6815, .097), (.0092, .0076, .0105)))
        d = join(.006, d, cap(q, (0, 1.6455, .086), (.018, 1.6425, .077), .0065), cap(q, (0, 1.6355, .085), (.014, 1.6360, .077), .0075))
        return join(.008, d, ell(q, (.083, 1.695, -.012), (.010, .028, .016)))
    def queen(p):
        q = mirrored(p)
        d = join(.028, ell(q, (0, 1.745, -.020), (.076, .097, .100)), ell(q, (0, 1.670, .020), (.055, .070, .062)))
        d = join(.024, d, ell(q, (.036, 1.682, .044), (.025, .026, .025)), cap(q, (0, 1.613, .064), (.006, 1.615, .060), .0145))
        d = join(.010, d, cap(q, (.012, 1.7420, .072), (.052, 1.748, .052), .0070))
        d = carve(.010, d, ell(q, (.0315, 1.7155, .101), (.021, .0120, .020)))
        d = join(.004, d, ell(q, (.0315, 1.7155, .0630), (.0165, .0145, .0145)))
        d = join(.010, d, cap(q, (0, 1.728, .077), (0, 1.6905, .0935), .0050, .0062), ell(q, (.0055, 1.6860, .086), (.0052, .0045, .0070)))
        d = join(.005, d, cap(q, (0, 1.6455, .0825), (.013, 1.6430, .0745), .0060), cap(q, (0, 1.6360, .0820), (.010, 1.6365, .0750), .0070))
        d = join(.012, d, cap(q, (0, 1.61, -.015), (0, 1.47, -.030), .040, .046))
        return join(.006, d, cap(q, (.074, 1.690, -.012), (.176, 1.765, -.070), .0165, .0025))
    def count(p):
        q = mirrored(p)
        d = join(.030, ell(q, (0, 1.745, -.020), (.079, .100, .103)), ell(q, (0, 1.660, .024), (.056, .080, .062)))
        d = join(.014, d, cap(q, (.046, 1.690, .062), (.068, 1.697, .014), .0140), cap(q, (0, 1.598, .072), (.017, 1.605, .061), .0165))
        d = join(.009, d, cap(q, (.010, 1.7385, .080), (.056, 1.7450, .057), .0110))
        d = carve(.010, d, ell(q, (.0315, 1.7155, .102), (.0200, .0100, .024)))
        d = join(.004, d, ell(q, (.0315, 1.7155, .0645), (.0155, .0135, .0145)))
        d = carve(.016, d, ell(q, (.072, 1.646, .052), (.010, .028, .026)))
        d = join(.007, d, cap(q, (0, 1.734, .083), (0, 1.688, .109), .0080, .0096), ell(q, (.0095, 1.6825, .097), (.0078, .0068, .0105)))
        d = join(.005, d, cap(q, (0, 1.6460, .0850), (.017, 1.6430, .0765), .0058), cap(q, (0, 1.6355, .0835), (.013, 1.6365, .0765), .0064))
        return join(.006, d, cap(q, (.078, 1.688, -.012), (.106, 1.745, -.040), .0140, .0030))
    return {"H": king, "E": queen, "N": count}


def skull(who):
    """Distance function of the head, to be sculpted: between the two, halfway above and nearer the first one at the jaw."""
    new, first, low = full_shape(who), old_shapes()[who], {"H": .33, "E": .40, "N": .33}[who]

    def fn(p):
        k = np.interp(p[..., 1], [1.645, 1.690], [low, .5])
        a = first(p)
        return a + (new(p) - a) * k
    return fn
