"""What generals, flyers and people without weapons of all three races share."""
from flyers import *

ON_BACK = aim((.02, 1.16, -.245), (.62, 1, .0), (0, 0, 1))  # a bow slung across the shoulders
BRAWL = ["idle", "run", "box_right", "box_left", "box_hook", "box_left"]
WORK = {q: q for q in ("walk", "carry", "hoe", "hammer", "harvest", "sow", "mend", "sit", "sit_talk", "talk", "arms_folded")}


def wide_skirt(lod, y0, mat, tint=0.0, flare=.17, r=(.150, .125), dip=0.0, folds=.06):
    """Skirt from the waist down in deep folds. dip: how much lower it hangs behind."""
    segs, rows = pick(lod, 20, 12, 7), []
    for t in pick(lod, (0, .12, .40, .70, 1), (0, .4, 1), (0, 1)):
        k = t ** .85
        rows.append([((r[0] + flare * k) * math.sin(a) * (1 + folds * k * (-1) ** j), 1.05 + (y0 - 1.05) * t - dip * t * max(-math.cos(a), 0), (r[1] + flare * k) * math.cos(a) * (1 + folds * k * (-1) ** j) - .025) for j, a in enumerate(np.arange(segs) * 2 * np.pi / segs)])
    p = cloth(np.array(rows)[::-1], mat, closed=True, tint=tint, smooth=65)
    return {**p, "w": legs_follow(p["v"], y0, 1.05, .72)}


def apron(lod, y0=.42, w0=.17, mat="white", top=1.32):
    rows = [[(a * (.11 + (w0 - .11) * min(t * 2, 1)), top + (y0 - top) * t, .165 + .055 * t - .055 * a * a) for a in np.linspace(-1, 1, pick(lod, 6, 4, 2))] for t in pick(lod, (0, .2, .36, .55, .8, 1), (0, .36, 1), (0, 1))]
    p = cloth(np.array(rows)[::-1], mat, smooth=60)
    return {**p, "w": legs_follow(p["v"], y0, 1.03, .8)}


def straw_hat(c, n):
    return [S.rigid(strip(p), "Head") for p in (S.lathe([(.104, .030), (.108, .060), (.092, .120), (.050, .142), (0, .146)], n, "wood", rz=1.16, center=c, smooth=50),
            S.lathe([(.106, .046), (.170, .020), (.228, .000), (.226, -.012), (.106, .034)], n, "wood", rz=1.08, center=c, smooth=30), S.lathe([(.111, .036), (.112, .066)], n, "cloth", rz=1.16, center=c, tint=1))]


def hoe(lod=0):
    return S.merge([S.rod((0, -.45, 0), (0, .88, 0), .017, .015, "wood", 7), S.box((.13, .012, .20), "darksteel", (0, .86, .11)), S.rod((0, .82, 0), (0, .91, 0), .027, .027, "darksteel", 6)])


def mallet(lod=0):
    return S.merge([S.rod((0, -.10, 0), (0, .24, 0), .016, .014, "wood", 7), S.box((.055, .062, .15), "darksteel", (0, .25, .0))])
