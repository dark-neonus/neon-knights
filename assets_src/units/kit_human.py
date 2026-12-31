"""Men on the kit (H-U01..H-U08, H-U12, H-U13, H-U13r, H-U17), one smooth body dressed from the kit: scripts/kit_units.sh human [ids]
Run after scripts/units.sh and scripts/more_units.sh, which make the older look of these units."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import human2
import heroes
import pikemen
import common
import atlas
from common import U, S, IDX, BONES, keep, aim
from more import crossbow, lit, burning, HORSE_STATES
from kit import build, human_horse
from kit import stubs
from kit.core import Kit, merge, move, facing, draped, unit
from kit.layout import head_faces
from kit.eyes import eyes, surface, MALE
from kit import heads, human_elephant, beast_pack
from kit.human_names import LAYOUT, KHEAD
from kit.human_parts import Man, SIDES, HEAD, lion_head, feather

UP, FRONT = np.array((0, 1.0, 0)), np.array((0, 0, 1.0))


def body():
    """The base body as a measure, and the parts of it that are seen: head, eyebrows, hands, at three levels."""
    bind, prims = U.rig.bind, U.rig.base.prims()
    skin = max(prims, key=lambda p: len(p["v"]))
    pos, w = U.rig.reduce(skin, bind)
    f = skin["f"]
    kit = Kit(LAYOUT, pos, f, w)
    nr = np.zeros_like(pos)
    t = pos[f]
    np.add.at(nr, f.ravel(), np.repeat(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), 3, 0))
    key, inv = np.unique(np.round(pos, 4), axis=0, return_inverse=True)
    whole = np.zeros_like(key)
    np.add.at(whole, inv.ravel(), nr)
    nr = unit(whole[inv.ravel()])

    def part(mask, uv, grow, goals):
        q = {"v": pos + nr * grow, "f": f[mask], "uv": uv[f[mask]], "w": w, "tint": np.zeros(mask.sum()), "smooth": 60}
        used, back = np.unique(q["f"], return_inverse=True)
        q = {**q, "v": q["v"][used], "w": w[used], "f": back.reshape(-1, 3)}
        return [U.decimate(q, n) for n in goals]
    face = head_faces(skin)
    uv = skin["uv"]
    all_uv = uv[f[face]].reshape(-1, 2)
    lo, size = all_uv.min(0), np.ptp(all_uv, axis=0)
    head = [(q["v"], q["f"], q["uv"], q["w"]) for q in part(face, (uv - lo) / size, 0, (800, 320, 90))]
    hands = {}
    c = pos[f].mean(1)
    for s, sx in SIDES:
        hands[s] = [(q["v"], q["f"], q["w"]) for q in part(c[:, 0] * sx > .69, np.zeros((len(pos), 2)), .0035, (520, 200, 40))]
    hair = []
    for p in prims:
        if p is not skin:
            v, pw = U.rig.reduce(p, bind)
            q = U.decimate({"v": v, "f": p["f"], "uv": np.zeros((len(p["f"]), 3, 2)), "w": pw, "tint": np.zeros(len(p["f"])), "smooth": 60}, 60)
            hair.append(((q["v"], q["f"]), "hair"))
    return kit, Man(kit, head, hair, hands)


K, M = body()


def both(fn, *a, **k):
    return [p for s, _ in SIDES for p in fn(s, *a, **k)]


def weapon(p, side="r"):
    return free(keep(S.place(p, U.GR if side == "r" else U.GL, "hand_" + side)))


def free(p, lift=0.0):
    """Moves away from the man: no baked shade."""
    return {**p, "free": True, "lift": lift}


def hang(rows_t, x0, x1, z, mat, front=1, nx=6, most=.8, tear=0.0, lining=None, curve=.9, folds=.017, seed=3, hem="gold"):
    """A cloth panel from the waist: rows_t = (height, half width factor, z) pairs from top to hem."""
    rng = np.random.default_rng(seed)
    nx = K.n(max(nx, int((x1 - x0) * 40) + 3), 4, 2)
    rows_t = rows_t if K.lod == 0 else rows_t[::2] + ([rows_t[-1]] if len(rows_t) % 2 == 0 else [])
    rows = []
    for i, (y, wide, depth) in enumerate(rows_t):
        row = []
        for j, a in enumerate(np.linspace(-1, 1, nx)):
            x = (x0 + x1) / 2 + a * (x1 - x0) / 2 * wide
            drop = tear * rng.uniform(-.4, 1) if i == len(rows_t) - 1 else 0
            wave = folds * np.sin(a * np.pi * max(1.5, (x1 - x0) * 13)) * (.25 + i / len(rows_t))
            row.append((x, y - drop, front * (depth + wave - curve * x * x) - .02))
        rows.append(row if front > 0 else row[::-1])
    p = K.cloth(rows, mat, lining, out=(0, 0, front))
    ps = [p] + ([K.hem(np.array(rows[-1]), np.array(rows[-2]), hem, (0, 0, front), .035)] if K.lod == 0 and hem and folds else [])
    return [draped(q, rows_t[-1][0], 1.03, most) for q in ps]


def skirt(y0, mat, y1=1.02, r0=(.165, .13), r1=(.22, .19), folds=.07, tear=0.0, arc=None, seed=5, most=.7, hem="leather"):
    """A skirt in soft folds close to the legs; arc leaves it open in front."""
    rng = np.random.default_rng(seed)
    n = K.n(24, 14, 8)
    rows = []
    for t in K.n((0, .15, .4, .7, 1), (0, .45, 1), (0, 1)):
        a = np.arange(n) * 2 * np.pi / n if arc is None else np.linspace(arc, 2 * np.pi - arc, n)
        wave = 1 + folds * t * np.where(np.arange(n) % 2, 1, -1)
        rx, rz = r0[0] + (r1[0] - r0[0]) * t ** .7, r0[1] + (r1[1] - r0[1]) * t ** .7
        y = np.full(n, y1 + (y0 - y1) * t)
        if t == 1 and tear:
            y -= tear * rng.uniform(-.4, 1, n)
        rows.append(np.stack([np.sin(a) * rx * wave, y, np.cos(a) * rz * wave - .025], 1))
    if arc is None:
        p = K.grid(rows, mat, smooth=65)
        inner = {**p, "v": p["v"] * (.975, 1, .975), "f": p["f"][:, ::-1], "uv": p["uv"][:, ::-1]}
        p = merge([p, inner])
    else:
        p = K.cloth(rows, mat, out=None)
    ps = [p]
    if K.lod == 0 and hem and not tear:
        away = np.array(rows[-1]) * (1, 0, 1)
        ps.append(K.hem(np.array(rows[-1]), np.array(rows[-2]), hem, away, .032, closed=arc is None))
    return [draped(q, y0, 1.03, most) for q in ps]


def cloak(mat, lining, y0, hem="band_zig", x=(-1, 1), top=(.19, -.20), wide=.36, back=-.34, tear=0.0, seed=2, folds=.035, curl=.55, y1=1.47, fit=False, gap=.006):
    """A cloak from the shoulders with deep folds and a curved or torn hem. x: the part of its width."""
    rng = np.random.default_rng(seed)
    ny, nx = K.n(9, 5, 3), max(3, int(round(K.n(17, 9, 5) * (x[1] - x[0]) / 2)))
    rows = []
    for i in range(ny):
        t = i / (ny - 1)
        hw, z = top[0] + (wide - top[0]) * t ** .7, top[1] + (back - top[1]) * t ** .8
        row = []
        for j, a in enumerate(np.linspace(*x, nx)):
            y = y1 + (y0 - y1) * t + (.04 * (1 - a * a) if i == 0 else 0) - (t ** 4) * .05 * (1 - a * a)
            if i == ny - 1:
                y -= tear * rng.uniform(-.3, 1) * (1.5 if j % 2 else .4)
            fold = folds * (.25 + t) * np.sin(a * 11.0 + 1.3)
            row.append((a * hw, y, z + curl * hw * a * a * (1 - .4 * t) + fold))
        rows.append(row[::-1])
    p = K.cloth(rows, mat, lining, out=(0, 0, -1), fit=fit, gap=gap)
    w = draped(p, y0, .98, .5)["w"]
    high = np.clip((p["v"][:, 1] - 1.2) / .12, 0, 1)[:, None]
    w = w * (1 - high)
    w[:, IDX["spine_03"]] += high[:, 0]
    out_ = [free({**p, "w": w})]
    if K.lod == 0 and hem:
        top, bottom = np.array(rows)[:, -2], np.array(rows)[:, -1]  # rows run across after the turn: last two along the hem
        edge = np.array(rows)
        band = K.hem(edge[-1], edge[-2], hem, (0, 0, -1), .05)
        bw = draped(band, y0, .98, .5)["w"]
        out_.append(free({**band, "w": bw}))
    return out_


def legs(mat, top="leather", boot=.44, th=.012):
    """Trousers and boots."""
    return both(M.legging, top, boot - .06, .99, th) + both(M.boot, mat, boot)


def plate_legs(mat="steel", heavy=0.0, under=((.12, .99),)):
    """under: the stretches of mail below the plates; men who crouch wear it at the joints only, or it cuts through."""
    ps = []
    for s, _ in SIDES:
        for y0, y1 in under:
            ps += M.legging(s, "mail" if K.lod < 2 else mat, y0, y1, .006)
        ps += M.legging(s, mat, .57, .92, 0, rows=[(.57, .018 + heavy), (.62, .024 + heavy), (.80, .026 + heavy), (.92, .018 + heavy)], ridge=.010, ends=(True, True))
        ps += M.sabaton(s, mat, .51, .022 + heavy)
        ps += M.cop(s, "knee", mat, .074 + heavy, "gold")
        ps += leg_rims(s, "gold" if mat == "steel" else "steel", heavy)
    return ps


def leg_rims(s, trim, heavy=0.0):
    """Raised edges where the plates of thigh and shin end."""
    if K.lod:
        return []
    ps = []
    for y, th in ((.575, .030), (.80, .034), (.905, .027), (.46, .034), (.145, .022)):
        ps += M.legging(s, trim, y, y + .022, th + heavy, rows=[(y, th + heavy), (y + .022, th + heavy)])
    return ps


def plate_arms(mat="steel", heavy=0.0, gauntlet=None):
    ps = []
    for s, _ in SIDES:
        ps += M.sleeve(s, "mail" if K.lod < 2 else mat, .15, .70, .006)
        ps += M.sleeve(s, mat, .25, .43, 0, rows=[(.25, .016 + heavy), (.31, .022 + heavy), (.43, .016 + heavy)])
        ps += M.sleeve(s, mat, .50, .69, 0, rows=[(.50, .020 + heavy), (.56, .024 + heavy), (.66, .016 + heavy), (.69, .020 + heavy)])
        ps += M.cop(s, "elbow", mat, .056 + heavy) + M.hands(s, gauntlet or mat) + M.cuff(s, gauntlet or mat, .016 + heavy, .62)
    return ps


def breastplate(mat="steel", th=.026, top=1.49):
    """Cuirass with a keel and three waist lames."""
    return M.torso(mat, 0, rows=[(1.13, th - .004), (1.20, th), (1.33, th + .010), (1.43, th + .006), (top, th - .008)], ridge=.016) + \
        M.torso(mat, 0, rows=[(.95, th + .020), (1.0, th + .004), (1.005, th + .016), (1.055, th), (1.06, th + .012), (1.125, th - .006)], ridge=.006)


def tassets(mat="steel", th=.0, n=3):
    """Hanging plates over the front of the hips and thighs."""
    ps = []
    for s, q in SIDES:
        rows = []
        for i in range(K.n(n, 2, 2)):
            y, out = .99 - .085 * i * (n / K.n(n, 2, 2)), .165 + .008 * i + th
            for dy, d in ((0, 0), (-.085, .016)):
                a = np.linspace(.12, 1.15, K.n(6, 4, 3))
                rows.append(np.stack([q * np.sin(a) * (out + .03), y + dy + .02 * (a - .6) ** 2, np.cos(a) * (out - .01 + d) - .025], 1)[::q])
        ps.append(draped(K.cloth(rows, mat, out=None, smooth=30), .6, 1.0, .85))
    return ps


def collar(mat, y0=1.40, y1=1.56, th=.035):
    """A hood lying round the neck and on the shoulders."""
    n = K.n(18, 10, 7)
    rows = [K.ring(np.array((0, 0, z)), rx, rz, n, y) for y, rx, rz, z in ((y1, .078, .082, -.005), (y1 - .055, .105, .108, -.01), (y0 + .06, .175, .150, -.02), (y0, .215, .175, -.028))]
    return [K.grid(rows, mat, w=K.weights(np.concatenate(rows), "body"), smooth=60)]


def quiver(at, lean, bone="spine_03"):
    m = aim(at, lean, (0, 0, -1))
    if K.lod == 2:
        return [K.tube([(m @ (0, y, 0, 1))[:3] for y in (-.3, 0, .34)], .06, "leather", 4, w=bone)]
    return [keep(S.place(S.quiver(), m, bone))]


def studs(mat, xs, ys, th, r=.014):
    if K.lod:
        return []
    return [p for x in xs for y in ys for p in M.patch(mat, x - r, x + r, y - r, y + r, th, 1, 3, 3, False)]


def round_outline(r, n=20):
    a = np.arange(n) * 2 * np.pi / n
    return np.c_[np.sin(a) * r, np.cos(a) * r]


def pointed(w, top, bottom, arch=.04):
    """Outline of a heater or a gothic pavise: flat or pointed head, pointed foot."""
    return [(0, bottom), (w * .62, bottom * .55), (w * .93, bottom * .1), (w, top * .9), (w * .55, top + arch * .45), (0, top + arch), (-w * .55, top + arch * .45), (-w, top * .9), (-w * .93, bottom * .1), (-w * .62, bottom * .55)]


def arm_shield(p, drop=0.0):
    return free(keep(U.on_forearm(p, drop)))


# --- the seven ---------------------------------------------------------------------------------------------------------------
def u01():
    """Militia swordsman: kettle hat with candles, patched tabard, small round shield."""
    ps = M.face() + legs("leather", "leather", .42)
    ps += both(M.sleeve, "linen", .14, .70, .012) + both(M.hands, "leather")
    for s, q in SIDES:  # linen wound round the forearms
        ps += M.sleeve(s, "linen", .48, .69, 0, rows=[(x, .026 if i % 2 else .017) for i, x in enumerate(np.linspace(.48, .69, 8))])
        ps += M.sleeve(s, "leather", .60, .63, .032)
    ps += M.torso("quilt", .016) + M.torso("wool", .026, .95, 1.44) + collar("fur", 1.45, 1.585, .03)
    ps += M.pauldron("r", "steel", .95, 2) + M.pauldron("l", "steel", .88, 1)
    ps += M.belt(1.04, .036) + M.belt(.99, .040, buckle=None) + M.pouch(-.17, .96, .08) + M.pouch(.11, .95, .13) + M.strap(1, .036)
    ps += hang([(1.02, 1.0, .155), (.86, 1.1, .175), (.72, 1.15, .185), (.60, 1.18, .19)], -.13, .13, 0, "wool", 1, 6, tear=.05)
    ps += hang([(1.02, 1.0, .15), (.82, 1.15, .18), (.60, 1.25, .19)], -.15, .15, 0, "wool", -1, 6, tear=.06, seed=8)
    ps += skirt(.70, "quilt", r1=(.20, .165), tear=.03, arc=.55)
    if K.lod == 0:
        for x, y, w, h, f in ((.075, 1.30, .09, .10, 1), (-.085, 1.16, .11, .09, 1), (.04, 1.11, .07, .07, 1), (.05, 1.22, .13, .11, -1), (-.07, 1.36, .08, .08, -1)):
            ps += M.patch(("quilt_w", "mail", "quilt")[int(w * 100) % 3], x - w / 2, x + w / 2, y - h / 2, y + h / 2, .032, f, 3, 3, False)
        ps += M.patch("mail", -.13, -.03, 1.22, 1.33, .033, 1, 3, 3, False)
        for x, y, mat in ((-.06, 1.37, "lily_w"), (.055, 1.215, "seal_l"), (-.01, 1.29, "rosette"), (.09, 1.14, "lily_w")):
            ps += M.patch(mat, x - .027, x + .027, y - .027, y + .027, .040, 1, 3, 3)
        ps += studs("steel", (-.06, -.02, .045), (1.24, 1.29), .040, .011)
    hat = np.array((0, .035, 0))
    ps += M.helm([(.001, .135), (.055, .125), (.092, .092), (.110, .045), (.114, .020)], "steel", 1.14, hat)
    ps += M.helm([(.112, .034), (.175, .004), (.188, -.012), (.180, -.014), (.108, .016)], "steel", 1.10, hat, caps=(False, False))
    ps += M.arch("leather", .117, .134, .040, .022, 0, 2 * np.pi - 1e-3, n=18)
    for a, h in ((-1.25, .085), (-.55, .06), (.6, .07), (1.3, .095)):
        base = HEAD + hat + (np.sin(a) * .145, .012, np.cos(a) * .150)
        ps.append((K.tube([base, base + (0, h * .6, 0), base + (0, h, 0)], [.017, .015, .013], "wax", K.n(7, 5, 3), w="Head")))
        ps.append((lit(K.tube([base + (0, h + .004, 0), base + (0, h + .024, 0), base + (0, h + .06, 0)], [.006, .014, .001], "fire", K.n(6, 4, 3), w="Head"))))
    sh = K.plate(round_outline(.20, K.n(20, 12, 8)), "dark", .016, .035, rim="steel", w="lowerarm_l", back="leather")
    ps.append(arm_shield(sh, .0))
    if K.lod < 2:
        ps.append(arm_shield(K.ball((0, 0, .045), .055, .055, .04, "steel", K.n(10, 6), K.n(5, 3), w="lowerarm_l")))
    return ps + [blade()]


def crest_arc(c):
    """A fan of blue bristles from brow to nape in a gilded holder; behind, it falls to the neck."""
    on = lambda a, r, x=0.0: c + np.array((x, np.cos(a) * r, -np.sin(a) * r * 1.08))
    ps = []
    n = K.n(17, 9, 5)
    for row, (x, out) in enumerate(((0, 1.0), (-.022, .90), (.022, .90))[:K.n(3, 3, 1)]):
        for i in range(n - (row > 0)):
            a = -.62 + 2.75 * (i + .5 * (row > 0)) / (n - 1)
            back = np.clip((a - .9) / 1.25, 0, 1)  # the last ones hang
            h = (.115 + .035 * np.sin(np.clip((a + .62) / 2.0, 0, 1) * np.pi)) * out * (1 + .10 * (i % 2))
            mid = on(a + .12, .150 + h * .55, x * 1.5) + (0, -.035 * back, 0)
            tip = on(a + .34, .150 + h, x * 1.9) + (0, -.19 * back ** 1.4, -.015 * back)
            ps.append(K.tube([on(a, .148, x * .7), mid, tip], [.017, .025 if K.lod == 0 else .036, .002], "wool", K.n(5, 4, 3), w="Head", flat=.55, up=(1, 0, 0), smooth=80, caps=(False, False)))
    holder = [on(a, .146) for a in np.linspace(-.75, 2.0, K.n(14, 9, 5))]
    ps.append(K.tube(holder, .017, "gold", K.n(8, 6, 4), w="Head", up=(1, 0, 0)))
    for a in (-.3, .55, 1.4)[:K.n(3, 2, 0)]:  # posts down to the helmet
        ps.append(K.tube([on(a, .112), on(a, .146)], [.018, .012], "gold", 6, w="Head", up=(1, 0, 0)))
    return [keep(merge(ps))]


def u02():
    """Legionary: gold lion mask, blue crest, segmented armour, lion on the shoulder and on the tall shield."""
    ps = []
    for s, _ in SIDES:
        ps += M.sleeve(s, "skin", .15, .70, .002) + M.sleeve(s, "wool", .15, .33, .012) + M.sleeve(s, "steel", .50, .69, .016) + M.hands(s, "skin")
        ps += M.legging(s, "skin", .08, .99, .002) + M.legging(s, "steel", .11, .50, .016, ridge=.012) + M.cop(s, "knee", "gold", .052) + M.foot_shell(s, "leather", .010)
        ps += M.legging(s, "leather", .08, .13, .02) + M.pauldron(s, "steel", 1.04, 3, "gold")
    ps += M.torso("dark", .014)
    bands = []
    for i in range(6):
        y = 1.06 + i * .055
        bands += [(y, .036), (y + .05, .022)]
    ps += M.torso("steel", 0, rows=bands + [(1.42, .032), (1.49, .018)])
    ps += M.torso("dark", 0, rows=[(.97, .034), (1.06, .030)]) + M.belt(1.03, .042) + M.strap(-1, .044) + studs("gold", (-.075, .075), (1.14, 1.25, 1.36), .040, .016)
    ps += skirt(.66, "wool", 1.0, r1=(.20, .165), folds=.08)
    for q in (-1, 1):  # leather strips
        for i in range(K.n(5, 3, 0)):
            x = q * (.028 + i * K.n(.043, .07, .07))
            ps.append(draped(K.cloth([[(x - .018, y, z), (x + .018, y, z)] for y, z in ((1.0, .15 - x * x), (.86, .175 - x * x), (.74, .19 - x * x))], "leather", out=(0, 0, 1)), .7, 1.02, .8))
    ps += M.helm([(.001, .128), (.06, .118), (.096, .092), (.114, .062), (.117, .046)], "steel", 1.14)
    ps += M.helm([(.118, .05), (.120, -.04), (.135, -.115), (.150, -.125)], "steel", 1.12, arc=(1.15, 2 * np.pi - 1.15), caps=(False, False))
    ps += M.arch("gold", .122, .142, .045, .032, -1.35, 1.35)
    ps += M.helm([(.090, .045), (.086, -.07), (.062, -.12), (.035, -.135)], "dark", 1.10, caps=(False, True))
    ps += mask_face()
    ps += crest_arc(HEAD + (0, .012, -.008))
    ps += [move(p, facing((0, 1, 0), (.75, 0, .66)), (.27, 1.545, .0), bone="upperarm_l") for p in lion_head(K, .11, "gold", "gold")]
    sh = U.on_forearm  # scutum: a tall curved plate with the lion on blue
    body = K.plate([(-.26, -.48), (-.09, -.50), (.09, -.50), (.26, -.48), (.26, .40), (.09, .44), (-.09, .44), (-.26, .40)], "wool", .022, .02, curve=1.3, emblem="lion_w", rim="band_vine", back="leather", w="lowerarm_l")
    ps += [arm_shield(move(body, at=(0, -.12, 0)), -.02)]
    return ps + [weapon(S.spear(1.8, .36))]


def mask_face():
    """A golden mask of a calm man's face: brow, straight nose, closed mouth, open eye holes."""
    n, m = K.n(15, 9, 5), K.n(17, 9, 5)
    ys = np.linspace(.050, -.122, m)
    half = np.interp(ys, (-.122, -.098, -.060, -.020, .010, .050), (.030, .058, .078, .090, .096, .092))
    bump = lambda x, y, x0, y0, sx, sy: np.exp(-((x - x0) / sx) ** 2 - ((y - y0) / sy) ** 2)

    def depth(x, y, w):
        z = .100 + .040 * np.sqrt(np.clip(1 - (x / (w * 1.25)) ** 2, 0, 1))
        z -= .020 * np.clip((-.07 - y) / .05, 0, 1)  # back towards the chin
        z += .026 * np.exp(-(x / .013) ** 2) * np.clip((.022 - y) / .06, 0, 1) * np.clip((y + .050) / .008, 0, 1)  # nose
        z += .010 * np.exp(-((y - .023) / .009) ** 2) * np.clip(1 - (np.abs(x) - .06) / .03, 0, 1)  # brow
        z += .007 * bump(x, y, 0, -.066, .024, .007) + .006 * bump(x, y, 0, -.082, .020, .006) + .008 * bump(x, y, 0, -.106, .022, .012)  # lips and chin
        for q in (-1, 1):
            z -= .009 * bump(x, y, q * .036, .004, .022, .012)  # eye sockets
            z += .005 * bump(x, y, q * .052, -.028, .024, .016)  # cheek bones
        return z
    rows = [[HEAD + (u * w, y, depth(u * w, y, w)) for u in np.linspace(-1, 1, n)] for y, w in zip(ys, half)]
    ps = [K.grid(rows, "gold", closed=False, w="Head", out=(0, 0, 1), smooth=50)]
    on = lambda x, y, lift: HEAD + (x, y, depth(x, y, np.interp(y, ys[::-1], half[::-1])) + lift)
    if K.lod < 2:
        for q in (-1, 1):
            hole = [(-.020, .000), (-.008, .008), (.006, .008), (.020, .001), (.007, -.006), (-.008, -.006)]
            ring = [on(q * (.036 + x), .004 + y, .0035) for x, y in [(x * 1.2, y * 1.3) for x, y in hole]]
            ps.append(K.grid([ring, [on(q * .036, .004, .0035)] * len(ring)], "black", closed=True, w="Head", out=(0, 0, 1)))
            ps.append(K.tube(ring + ring[:1], .0035, "gold", 4, w="Head", caps=(False, False)))
        ps.append(K.tube([on(x, -.074 - .002 * (x / .026) ** 2, .002) for x in np.linspace(-.026, .026, 5)], [.001, .0028, .003, .0028, .001], "black", 4, w="Head"))
    return [keep(merge(ps))]


def u03():
    """Archer: hood with a bird's beak, feather mantle, two quivers."""
    skin_, *eyes_ = M.face()  # in the shadow of the hood, the eyes a little less than the skin
    ps = [{**skin_, "hood": .50}] + [{**p, "hood": .85} for p in eyes_] + legs("leather", "leather", .48)
    ps += both(M.sleeve, "linen", .15, .70, .012) + both(M.sleeve, "leather", .50, .70, .022) + both(M.hands, "leather")
    ps += M.torso("linen", .020) + M.torso("leather", .030, .98, 1.17) + M.strap(1, .036) + M.strap(-1, .040)
    ps += M.belt(1.04, .040) + M.pouch(-.17, .95, .06) + M.pouch(.15, .95, .10, (.08, .10, .05))
    ps += hang([(1.02, 1.0, .155), (.86, 1.15, .18), (.70, 1.25, .19), (.55, 1.3, .20)], -.13, .13, 0, "wool", 1, 7, tear=.07, hem=None)
    ps += hang([(1.02, 1.0, .15), (.82, 1.2, .18), (.55, 1.35, .20)], -.16, .16, 0, "wool", -1, 7, tear=.08, seed=9, hem=None)
    ps += collar("wool", 1.39, 1.56)
    ps.append(free(keep(heads.piece(K, "raven", mat="ravenhood")), .6))  # one sculpted hood with a raven's skull
    for tier, (y, rx, rz, L) in enumerate(((1.54, .17, .15, .18), (1.51, .26, .185, .22), (1.45, .30, .21, .27))):
        m = K.n(17, 9, 5)
        for i in range(m):
            a = .75 + (2 * np.pi - 1.5) * (i + .5 * (tier % 2)) / m
            if np.sin(a) > .3 and tier == 2:
                continue  # longer on the right shoulder and the back
            at = np.array((np.sin(a) * rx, y, np.cos(a) * rz - .035))
            out = np.array((np.sin(a), .55, np.cos(a)))
            ps.append(feather(K, at, (np.sin(a) * .5, -1, np.cos(a) * .4), out, L * (1.12 if i % 2 else .9), .095 if K.lod == 0 else .15, "feather", "spine_03"))
    ps += cloak("wool", None, .78, hem=None, top=(.20, -.19), wide=.30, back=-.30, tear=.11)
    ps += quiver((-.10, 1.30, -.27), (-.45, 1, 0)) + quiver((-.22, .86, -.02), (-.15, 1, -.45), "pelvis")
    return ps + [weapon(S.bow(), "l")]


def visor_slits(y, rx, rz, z=0.0):
    return M.arch("black", rx, rz, y, .017, -.95, .95, c=(0, 0, z), n=11) if K.lod < 2 else []


def u04():
    """Crossbowman: visored bascinet, quilted coat, a tall painted pavise on the back."""
    ps = legs("leather", "dark", .46)
    ps += both(M.sleeve, "quilt_w", .14, .66, .028) + both(M.sleeve, "leather", .52, .70, .032) + both(M.hands, "leather")
    ps += both(M.cop, "knee", "steel", .055)
    ps += M.torso("quilt", .036, .95, 1.49) + skirt(.66, "quilt_w", r0=(.18, .145), r1=(.22, .185), folds=.04, arc=.12)
    ps += hang([(1.0, 1.0, .175), (.82, 1.1, .20), (.64, 1.15, .205)], -.10, .10, 0, "wool", 1, 5, tear=.02)
    ps += M.belt(1.04, .050) + M.belt(.98, .058, buckle=None) + M.strap(1, .048) + M.strap(-1, .052)
    ps += M.pouch(-.19, .95, .06) + M.pouch(-.07, .94, .165) + M.pouch(.17, .95, .08, (.08, .15, .06)) + M.pauldron("l", "leather", .9, 1) + M.pauldron("r", "leather", .9, 1)
    ps += collar("mail", 1.40, 1.64) + studs("steel", (-.09, -.045, .045, .09), (1.14, 1.24, 1.34), .042, .012)
    ps += M.helm([(.001, .150), (.045, .140), (.090, .105), (.115, .045), (.118, -.02), (.110, -.085), (.092, -.125)], "steel", 1.14, caps=(False, False))
    ps += M.helm([(.106, .035), (.122, .015), (.126, -.045), (.108, -.095), (.070, -.12)], "steel", 1.18, (0, 0, .014), arc=(-1.35, 1.35), caps=(False, False))
    ps += visor_slits(.012, .1255, .148, .014) + M.arch("dark", .121, .139, .052, .022, 0, 2 * np.pi - 1e-3, n=18)
    ps += [K.tube([HEAD + (0, .155, -.02), HEAD + (0, .12, .09), HEAD + (0, .045, .148)], .008, "dark", 5, w="Head")]
    m = facing((0, 1, -.05), (0, 0, -1))
    centre = (.04, 1.20, -.27)
    on = lambda p: move(p, m, centre, bone="spine_03")
    outline = [(-.25, -.60), (.25, -.60), (.25, .22), (.228, .36), (.170, .48), (.090, .575), (0, .66), (-.090, .575), (-.170, .48), (-.228, .36), (-.25, .22)]
    face_z = lambda x, lift: .02 - .9 * x * x + lift
    ps.append(keep(on(K.plate(outline, "wool", .03, .02, curve=.9, back="leather", rim="gold"))))
    line = lambda pts, r, sides: ps.append(keep(on(K.tube([(x, y, face_z(x, .004)) for x, y in pts], r, "gold", sides, caps=(False, False)))))
    line(outline + outline[:1], .022, K.n(6, 4, 3))  # the gilded frame and its tracery
    if K.lod < 2:
        line([(x * .80, y * .84 + .012) for x, y in outline[1:] + outline[:2]], .011, 4)
        line([(x, .085) for x in np.linspace(-.20, .20, 7)], .012, 4)
    for mat, y, h in (("sun_w", .31, .155), ("lion_w", -.22, .175))[:K.n(2, 2, 1)]:  # sun above, lion below
        rows = [[(x, yy, face_z(x, .012)) for x in np.linspace(-h, h, K.n(7, 5, 3))] for yy in np.linspace(y + h, y - h, K.n(4, 3, 2))]
        ps.append(keep(on(K.grid(rows, mat, closed=False, out=(0, 0, 1), fit=True))))
    for x, y, L in ((-.25, .22, .24), (.25, .22, .24), (0, .66, .18)):  # pinnacles
        ps.append(keep(on(K.tube([(x, y - .05, face_z(x, -.015)), (x, y + L * .45, face_z(x, -.015)), (x, y + L * .55, face_z(x, -.015)), (x, y + L, face_z(x, -.015))], [.022, .020, .030, .002], "gold", K.n(6, 4, 3)))))
    ps += quiver((-.20, .88, .0), (-.1, 1, -.5), "pelvis")
    return ps + [weapon(crossbow(K.lod))]


def blade(length=.85, width=.052, guard=.2, handle=.17, gilt="steel"):
    """Grip at the origin, blade up +y, its width along z: bright edges, a dark fuller."""
    h = handle / 2
    stations = ((h + .02, 1), (h + .02 + length * .8, .82), (h + .02 + length * .93, .55), (h + .02 + length, .03))
    rows = [[(.010 * min(k * 2, 1), y, 0), (.005, y, width * k * .55), (0, y, width * k), (-.005, y, width * k * .55), (-.010 * min(k * 2, 1), y, 0), (-.005, y, -width * k * .55), (0, y, -width * k), (.005, y, -width * k * .55)] for y, k in stations]
    if K.lod == 2:
        flat = [[(.012, y, 0), (0, y, width * k), (-.012, y, 0), (0, y, -width * k)] for y, k in (stations[0], stations[-1])]
        return weapon(merge([K.grid(flat, "steel", w="hand_r", smooth=20), K.tube([(0, h, -guard / 2), (0, h, guard / 2)], .018, gilt, 3, w="hand_r", up=(0, 1, 0), caps=(False, False))]))
    ps = [K.grid(rows, "steel", w="hand_r", smooth=20)]
    for q in (-1, 1):
        ps.append(K.grid([[(q * .0108, y, -.009), (q * .0108, y, .009)] for y in (h + .05, h + length * .62)], "dark", closed=False, w="hand_r", out=(q, 0, 0)))
    ps.append(K.tube([(0, h + .008, -guard / 2), (0, h + .008, 0), (0, h + .008, guard / 2)], [.012, .02, .012], gilt, 6, w="hand_r", up=(0, 1, 0)))
    ps.append(K.tube([(0, -h, 0), (0, 0, 0), (0, h, 0)], [.015, .018, .015], "leather", 7, w="hand_r"))
    ps.append(K.ball((0, -h - .02, 0), .028, .03, .028, gilt, 8, 4, w="hand_r"))
    return weapon(merge(ps))


def longsword():
    return blade(.95, .058, .25, .21, "gold")


def ribbon(path, width, mat, w="Head"):
    return K.tube(path, [width, width * 1.2, width * 1.1, width * .3][:len(path)], mat, K.n(6, 4, 3), w=w, flat=.18, up=(1, 0, 0))


def lion_crest(c):
    """A golden lion's head before a small sun."""
    o = c + (0, .085, 0)
    if K.lod == 2:
        return [free(K.ball(o, .085, .085, .05, "gold", 6, 4, w="Head"), .5)]
    ps = [move(K.plate(round_outline(.075, K.n(14, 9, 6)), "gold", .02, .012, w="Head"), at=o - (0, 0, .04))]
    m = K.n(12, 8, 5)
    for i in range(m):
        b = 2 * np.pi * i / m
        d = np.array((np.sin(b), np.cos(b), 0))
        ps.append(K.tube([o - (0, 0, .05) + d * .065, o - (0, 0, .05) + d * (.135 if i % 2 else .11)], [.019, .001], "gold", 4, w="Head", flat=.4))
    ps += [move(p, at=o + (0, -.005, .005), bone="Head") for p in lion_head(K, .075, "gold", "gold", "Head")]
    ps.append(K.tube([c + (0, -.01, 0), o - (0, .04, .02)], [.04, .025], "gold", 6, w="Head"))
    return [free(keep(merge(ps)), .5)]


def u05():
    """Knight: visored armet with the lion crest and a ribbon, white and blue cloak, sun shield, longsword."""
    ps = plate_legs() + plate_arms() + breastplate() + tassets("steel", .0, 2)
    ps += skirt(.66, "mail", r1=(.195, .165), folds=.025) + M.belt(1.0, .052)
    for s, q in SIDES:
        ps += M.pauldron(s, "steel", 1.10, 3, "gold")
        if K.lod < 2:
            d = K.plate(round_outline(.062, K.n(14, 9, 6)), "rosette", .012, .022, emblem="rosette", rim="gold", w="spine_03")
            ps.append(move(d, at=(q * .175, 1.385, .135), bone="spine_03"))
    ps += M.patch("sun_s", -.085, .085, 1.22, 1.40, .052, 1, 5, 5)
    ps += M.helm([(.001, .140), (.052, .130), (.096, .095), (.115, .040), (.116, -.03), (.105, -.095), (.085, -.135), (.11, -.165)], "steel", 1.14, caps=(False, False))
    ps += M.helm([(.110, .040), (.124, .005), (.120, -.050), (.096, -.095), (.055, -.12)], "steel", 1.22, (0, 0, .012), arc=(-1.4, 1.4), caps=(False, False))
    ps += visor_slits(.008, .1262, .155, .012) + M.arch("gold", .120, .140, .050, .018, -1.9, 1.9)
    ps += lion_crest(HEAD + (0, .14, -.015))
    ps.append(K.tube([HEAD + (0, -.025, .10), HEAD + (0, -.042, .165), HEAD + (0, -.055, .23)], [.08, .046, .003], "steel", K.n(10, 6, 4), w="Head", flat=.85, up=(0, 1, 0)))
    ps += collar("wool", 1.45, 1.585)
    ps.append(ribbon([HEAD + (0, .14, -.05), HEAD + (.11, .08, -.13), HEAD + (.19, -.05, -.17), HEAD + (.24, -.02, -.25)], .035, "wool"))
    ps += cloak("wool", "linen", .12, x=(.02, 1), top=(.21, -.20), wide=.40, back=-.36, curl=.35)
    ps += cloak("linen", "wool", .10, x=(-1, .02), top=(.21, -.20), wide=.40, back=-.36, curl=.35, seed=4)
    sh = K.plate(pointed(.25, .28, -.42, .05), "wool", .02, .02, curve=.7, emblem="lion_w", rim="band_vine", back="leather", w="lowerarm_l")
    return ps + [arm_shield(sh, -.04), longsword()]


def pelt():
    """One hide over both shoulders and down the back, thick, with a torn edge."""
    rng = np.random.default_rng(11)
    nx = K.n(19, 11, 5)
    path = [(1.40, .175, .30), (1.53, .13, .33), (1.625, -.02, .36), (1.59, -.17, .35), (1.45, -.265, .32), (1.18, -.30, .31), (.90, -.325, .32), (.66, -.34, .31), (.46, -.35, .28)]
    if K.lod == 2:
        path = path[::2]
    rows = []
    for i, (y, z, wide) in enumerate(path):
        row = []
        for j, a in enumerate(np.linspace(-1, 1, nx)):
            x = a * wide * (1 + (rng.uniform(-.04, .07) if abs(a) == 1 else 0))
            drop = .09 * a ** 4 if i < 5 else 0  # it hangs over the round of the shoulders
            tear = rng.uniform(-.3, 1) * (.10 if j % 2 else .02) if i == len(path) - 1 else 0
            zz = min(z, -.125) if abs(x) < .13 and i < 3 else z + .09 * a * a * (i > 3)  # room for the neck
            row.append((x, y - drop - tear, zz + (.012 * np.sin(a * 9) if i > 3 else 0)))
        rows.append(row[::-1])
    p = K.cloth(rows, "lionfur", "leather", out=(0, .6, -1), gap=.026)
    w = draped(p, .46, .98, .5)["w"]
    high = np.clip((p["v"][:, 1] - 1.2) / .12, 0, 1)[:, None]
    w = w * (1 - high)
    w[:, IDX["spine_03"]] += high[:, 0]
    return [free({**p, "w": w}, .5)]


def lion_pelt_head():
    """The lion's head lying on the right shoulder, sculpted as one form (kit/heads)."""
    return [{**free(heads.piece(K, "lion", mat="lionhead", at=(-.248, 1.605, .045)), .5), **({"keep": True} if K.lod == 0 else {})}]


def u06():
    """Heavy knight: tower great helm, lion pelt on the right shoulder, chains with keys, great sword."""
    ps = plate_legs("dark", .006) + plate_arms("dark", .006) + breastplate("dark", .032) + tassets("dark", .012, 3)
    ps += skirt(.56, "mail", r0=(.18, .15), r1=(.215, .18), folds=.025) + M.belt(1.01, .058) + M.belt(.95, .068, buckle=None)
    ps += M.pauldron("l", "dark", 1.22, 3, "steel") + M.pauldron("r", "dark", 1.2, 3) + collar("mail", 1.43, 1.60)
    ps += M.helm([(.118, .175), (.124, .15), (.116, -.03), (.118, -.10), (.135, -.165)], "dark", 1.12, caps=(False, False))
    ps += M.helm([(.001, .185), (.08, .178), (.118, .172)], "dark", 1.12, caps=(False, False))
    for i in range(K.n(8, 6, 4)):  # battlements
        a = 2 * np.pi * (i + .5) / K.n(8, 6, 4)
        at = HEAD + (np.sin(a) * .115, .19, np.cos(a) * .128)
        ps.append(keep(K.tube([at - (0, .02, 0), at + (0, .045, 0)], .030, "steel", 4, w="Head", smooth=20, up=(np.cos(a), 0, -np.sin(a)))))
    ps += M.arch("steel", .1265, .1415, .148, .022, 0, 2 * np.pi - 1e-3, n=18) + M.arch("black", .121, .137, .012, .018, -1.0, 1.0)
    ps += [K.grid([[HEAD + (-.012, y, .140), HEAD + (0, y, .147), HEAD + (.012, y, .140)] for y in (.14, -.14)], "steel", closed=False, w="Head", out=(0, 0, 1))]
    if K.lod == 0:
        for x in (-.075, -.052, .052, .075):
            for y in (-.045, -.07, -.095):
                ps.append(K.ball(HEAD + (x, y, .136 - x * x * 4), .006, .006, .006, "black", 5, 3, w="Head"))
    ps += pelt() + lion_pelt_head()
    path = np.array([(.19, 1.43, .13), (.11, 1.36, .195), (.02, 1.29, .205), (-.07, 1.22, .19), (-.14, 1.12, .165), (-.18, 1.02, .13)])
    for off in (0, -.085):
        line = path + (0, off, .004)
        if K.lod:
            ps.append(K.tube(line, .012, "steel", 4, caps=(False, False)))
            continue
        fine = np.array([np.array([np.interp(t, np.arange(len(line)), line[:, j]) for j in range(3)]) for t in np.linspace(0, len(line) - 1, 17)])
        for i in range(len(fine) - 1):
            d = fine[i + 1] - fine[i]
            up = (0, 0, 1) if i % 2 else (0, 1, 0)
            ps.append(K.tube([fine[i] - d * .25, fine[i] + d * .5, fine[i + 1] + d * .25], [.011, .022, .011], "steel", 4, up=up, flat=.45, caps=(False, False)))
    if K.lod < 2:  # keys at the belt
        for x in (-.11, -.075, -.045):
            ps.append(K.tube([(x, .97, .165), (x, .84 + x * .2, .19)], .006, "gold", 4, w="pelvis"))
            ps.append(move(K.plate(round_outline(.022, 8), "gold", .006, w="pelvis"), at=(x, .97, .175)))
            ps.append(move(K.plate([(-.004, -.015), (.022, -.015), (.022, .012), (-.004, .012)], "gold", .006, w="pelvis"), at=(x + .004, .85 + x * .2, .19)))
    return ps + lamp((-.265, .83, .12), "pelvis", .055) + [blade(1.18, .066, .34, .36, "gold")]


def lamp(at, bone, r=.045, shine=.85):
    """A small hanging lantern: a warm core between two gilt caps; at every level."""
    at = np.asarray(at, float)
    ps = [lit(K.ball(at, r * .8, r, r * .8, "fire", K.n(8, 6, 4), K.n(6, 4, 3), w=bone), shine),
          K.revolve([(.001, r * 1.75), (r * .95, r * .80)], at, "gold", K.n(6, 5, 4), w=bone, caps=(True, False)),
          K.revolve([(r * .75, -r * .85), (.001, -r * 1.35)], at, "gold", K.n(6, 5, 4), w=bone, caps=(False, True))]
    return [free(keep(p), .85) for p in ps]


def wing(q):
    """A short golden wing rising from the shoulder: two layers of broad feathers."""
    root = np.array((q * .19, 1.50, -.10))
    n = K.n(8, 5, 3)
    ps = []
    for layer, (L0, z, width) in enumerate(((.34, 0, .095), (.20, .025, .085))[:K.n(2, 2, 1)]):
        for i in range(n):
            t = i / (n - 1)
            a = .05 + 1.40 * t  # from level to nearly upright
            d = np.array((q * np.cos(a), np.sin(a), -.12))
            L = L0 * (.62 + .38 * np.sin(np.pi * min(t * .75 + .2, 1)))
            ps.append(feather(K, root + (q * (.02 + .10 * t * (1 - layer * .4)), .03 + .12 * t, z - .004 * i), d, (0, 0, 1), L, width if K.lod == 0 else .16, "gold"))
    ps.append(K.tube([root + (-q * .02, -.01, .035), root + (q * .09, .07, .035), root + (q * .16, .18, .02)], [.038, .030, .008], "gold", K.n(7, 5, 3)))
    return [free(keep(lit(merge(ps), .1)), .85)]


def halo():
    c = HEAD + (0, .06, -.16)
    n = K.n(24, 14, 8)
    a = np.arange(n + 1) * 2 * np.pi / n
    ps = [K.tube(c + np.stack([np.sin(a), np.cos(a), 0 * a], 1) * r, t, "gold", K.n(6, 4, 3), w="Head", caps=(False, False)) for r, t in ((.215, .022), (.158, .012))[:K.n(2, 2, 1)]]
    m = K.n(16, 12, 6)
    for i in range(m):
        b = 2 * np.pi * i / m
        d = np.array((np.sin(b), np.cos(b), 0))
        ps.append(K.tube([c + d * .22, c + d * (.30 if i % 2 else .39)], [.026, .001], "gold", 4, w="Head", flat=.4))
    return [free(keep(lit(merge(ps), .3)), .9)]


def gold_face():
    """A calm golden face: brow, nose, closed lips, chin, dark eye slits."""
    nx, ny = K.n(15, 9, 5), K.n(21, 11, 5)
    g = lambda d, w: np.exp(-(d / w) ** 2)
    rows = []
    for y in np.linspace(.088, -.138, ny):
        wide = np.interp(y, (-.138, -.11, -.06, -.01, .05, .088), (.018, .052, .074, .082, .082, .070))
        a = np.linspace(-1.45, 1.45, nx)
        x = np.sin(a) * wide
        z = .066 + .062 * np.cos(a) ** .7
        z += .009 * g(y - .030, .011) * g(np.abs(x) - .034, .030) - .010 * g(y - .010, .012) * g(np.abs(x) - .034, .018)  # brow, eyes
        z += g(x, .012) * np.interp(y, (-.052, -.042, -.030, .030, .045), (0, .030, .026, .006, 0))  # nose
        z += .009 * g(y + .070, .007) * g(x, .027) - .006 * g(y + .078, .004) * g(x, .026) + .007 * g(y + .087, .006) * g(x, .022) + .010 * g(y + .115, .015) * g(x, .025)
        rows.append(np.stack([x, np.full(nx, y), z], 1) + HEAD)
    ps = [K.grid(rows, "gold", closed=False, w="Head", out=(0, 0, 1), smooth=65)]
    if K.lod < 2:
        for q in (-1, 1):
            ps.append(K.ball(HEAD + (q * .034, .008, .123), .019, .0062, .006, "black", 8, 4, w="Head"))
            ps.append(K.tube([HEAD + (q * x, y, z) for x, y, z in ((.012, .027, .133), (.036, .034, .131), (.058, .026, .118))], [.003, .0042, .002], "gold", 5, w="Head"))
        ps.append(K.tube([HEAD + (x, -.0775 + .5 * x * x, .1265 - 6 * x * x) for x in (-.026, -.012, 0, .012, .026)], .0028, "black", 4, w="Head"))
    return ps


def white_helm():
    """Dome, sides and nape of white plate round the face, trimmed with gold."""
    n = K.n(20, 12, 6)
    prof = [(.001, .158), (.058, .148), (.100, .118), (.124, .065), (.128, .0), (.122, -.065), (.116, -.108), (.140, -.158)]
    rz, o = 1.12, HEAD + (0, .004, -.004)
    open_ = lambda y: np.interp(y, (-.16, -.11, -.02, .06, .095, .158), (.90, .72, .86, .80, .55, .02))  # half the width of the face opening, as an angle
    rows = [K.ring(o, r, r * rz, n, y, open_(y), 2 * np.pi - open_(y)) for r, y in (prof if K.lod < 2 else prof[::2] + prof[-1:])]
    ps = [K.grid(rows, "white", closed=False, w="Head", out=("axis", np.array([o + (0, row[0][1] - o[1], 0) for row in rows])), smooth=45)]
    for e in (0, -1):  # gold round the opening
        ps.append(K.tube([row[e] for row in rows], .009, "gold", K.n(6, 4, 3), w="Head", caps=(False, False)))
    ps.append(K.tube([rows[-1][i] for i in range(n)], .010, "gold", K.n(6, 4, 3), w="Head", caps=(False, False)))
    a = np.linspace(.55, -1.9, K.n(12, 7, 4))  # comb from the brow over the dome
    ps.append(K.tube(o + np.stack([0 * a, np.interp(np.abs(a), (0, .55, 1.0, 1.55, 1.9), (.160, .140, .095, .0, -.05)), np.sin(a) * .140], 1) * (1, 1, 1), .012, "gold", K.n(6, 4, 3), w="Head", up=(1, 0, 0)))
    return ps


def paladin_head():
    big = 1.12
    put = lambda p: {**p, "v": HEAD + (p["v"] - HEAD) * big}
    face = [{**put(p), "lift": .85} for p in gold_face()]
    face[0] = {**lit(face[0], .08), "keep": True}
    return [{**put(p), "lift": .7, **({"keep": True} if K.lod < 2 else {})} for p in white_helm()] + face


def scripture(at, long, wide, bone):
    """A strip of paper with a seal."""
    x, y, z = at
    rows = [[(x - wide / 2, y - long * t, z + .03 * t * t), (x + wide / 2, y - long * t, z + .03 * t * t)] for t in (0, .5, 1)]
    ps = [K.cloth(rows, "linen", out=(0, 0, 1), w=bone, gap=.003)]
    seal = K.grid([[(x + a * .022, y - dy, z + .006) for a in (-1, 1)] for dy in (-.01, .03)], "seal_l", closed=False, w=bone, out=(0, 0, 1), fit=True)
    return ps + [seal]


def u07():
    """Sun paladin: golden mask, halo, wings, white tabard, glowing hammer."""
    ps = []
    for s, q in SIDES:
        ps += M.legging(s, "white", .12, .99, .008) + M.legging(s, "white", .57, .92, .022, ridge=.010) + M.sabaton(s, "white", .51, .024) + M.cop(s, "knee", "gold", .064)
        ps += leg_rims(s, "gold")
        ps += M.sleeve(s, "white", .15, .70, .012) + M.sleeve(s, "white", .50, .69, .030) + M.sleeve(s, "gold", .50, .53, .040) + M.cop(s, "elbow", "gold", .056)
        ps += M.hands(s, "white") + M.cuff(s, "gold", .024, .63) + M.pauldron(s, "white", 1.10, 3, "gold")
    ps += breastplate("white", .030) + M.belt(1.03, .050, "gold", .05) + M.patch("ramp_g", -.07, .07, 1.22, 1.38, .052, 1)
    ps += M.strap(1, .052, "wool", .08) + skirt(.62, "linen", r1=(.21, .175), arc=.6)
    ps += hang([(1.02, 1.0, .19), (.75, 1.2, .215), (.48, 1.35, .225), (.22, 1.45, .23)], -.085, .085, 0, "linen", 1, 5, most=.85)
    ps += hang([(1.0, 1.0, .196), (.75, 1.2, .221), (.48, 1.35, .231), (.215, 1.45, .236)], -.022, .022, 0, "gold", 1, 3, most=.85, folds=0)
    ps += hang([(1.02, 1.0, .17), (.75, 1.1, .20), (.45, 1.2, .22)], .09, .22, 0, "wool", 1, 4, tear=.05)
    ps += cloak("linen", "wool", .20, top=(.20, -.19), wide=.34, back=-.32)
    ps += paladin_head() + halo() + wing(1) + wing(-1)
    if K.lod < 2:
        for x, y, z, L, bone in ((-.14, 1.40, .175, .20, "spine_03"), (.14, 1.40, .175, .17, "spine_03"), (-.17, 1.0, .185, .25, "pelvis"), (.155, 1.0, .19, .19, "pelvis")):
            ps += scripture((x, y, z), L, .05, bone)
    return ps + [weapon(p) for p in sun_maul()]


def sun_maul():
    """Great hammer: a gilt head with glowing bands. Grip as the giants' one."""
    n = K.n(8, 6, 4)

    def block(z0, z1, r, mat):
        rows = [K.ring(np.zeros(3), r * k, r * k, 4, y, np.pi / 4, np.pi / 4 + 2 * np.pi) for y, k in ((z0, .9), (z0 + .012, 1), (z1 - .012, 1), (z1, .9))]
        p = K.grid(rows, mat, w="hand_r", smooth=25, caps=(True, True))
        return move(p, facing((0, 0, 1), (0, 1, 0)), (0, .74, 0))
    if K.lod == 2:
        return [merge([lit(block(-.17, .17, .135, "gold"), .15), K.tube([(0, -.34, 0), (0, .2, 0), (0, .76, 0)], .024, "leather", 3, w="hand_r", caps=(False, False))])]
    head = [lit(block(-.17, -.05, .135, "gold"), .15), lit(block(.05, .17, .135, "gold"), .15), lit(block(-.05, .05, .115, "fire"), .45)]
    head += [K.tube([(0, -.34, 0), (0, .2, 0), (0, .76, 0)], [.02, .022, .024], "leather", n, w="hand_r"), K.tube([(0, .8, 0), (0, .88, 0), (0, 1.0, 0)], [.045, .03, .002], "gold", n, w="hand_r")]
    head += [K.ball((0, y, 0), .032, .032, .032, "gold", n, 4, w="hand_r") for y in (-.34, .6)]
    return [merge(head)]


JOINTS = ((.47, .59), (.91, .99))


# --- batch two: horseman, king, captain, pikeman -------------------------------------------------------------------------------
def lance():
    """A striped lance with a pennant, standing in its socket behind the saddle."""
    a, b = np.array((-.50, 1.02, .16)), np.array((-.62, 3.45, -.22))
    at = lambda t: a + (b - a) * t
    ps = [K.tube([at(t) for t in (0, .5, 1)], [.022, .020, .014], "linen", K.n(6, 4, 3), w="spine_02")]
    ps.append(K.tube([at(1.0), at(1.045), at(1.10)], [.024, .030, .001], "steel", K.n(6, 4, 3), w="spine_02"))
    if K.lod < 2:
        ps += [K.tube([at(t), at(t + .055)], .025, "gold", 5, w="spine_02") for t in (.30, .46, .62, .78)]
    ps.append(K.tube([at(-.01), at(.045)], [.034, .040], "leather", K.n(7, 5, 3), w="spine_02"))  # its cup, hung from the stirrup
    ps.append(K.tube([(-.42, 1.08, .19), a + (0, .03, 0)], .014, "leather", 4, w="spine_02"))
    o = at(.97)
    rows = [[o + (-.01 - .50 * t, -.02 - .16 * h * (1 - t * .8) - .06 * t, -.05 * np.sin(t * 5)) for t in np.linspace(0, 1, K.n(6, 3, 2))] for h in (0, .5, 1)]
    ps.append(K.cloth(rows, "wool", out=(0, 0, 1), w="spine_02", gap=.004))
    p = merge(ps)
    w = np.zeros((len(p["v"]), len(BONES)))
    w[:, HORSE.i["body"]] = 1
    on = lambda q: {**q, "w": np.tile(w[0], (len(q["v"]), 1))}
    return [free(keep({**p, "w": w}), .7)] + [on(q) for q in lamp(at(.86) + (-.07, -.06, .03), "spine_02", .065)]  # a lantern hung from the lance


def helm_wing(q):
    root = HEAD + (q * .112, .03, -.02)
    ps = [feather(K, root + (0, .012 * i, -.012 * i), (q * (.16 + .03 * i), .24 + .075 * i, -.14 - .05 * i), (q, 0, .25), .16 + .055 * i, .045 if K.lod == 0 else .07, "gold", "Head") for i in range(K.n(4, 3, 2))]
    return [free(keep(lit(merge(ps), .1)), .85)]


def rider():
    """Knight of the horse: winged great helm, sun on the chest, short cloak, lion shield; a lance behind him."""
    ps = plate_legs() + plate_arms() + breastplate() + tassets("steel", .0, 2)
    ps += skirt(.74, "mail", r1=(.19, .16), folds=.025) + M.belt(1.0, .052)
    ps += M.pauldron("l", "gold", 1.14, 3, "steel") + M.pauldron("r", "gold", 1.14, 3, "steel")
    ps += M.torso("wool", 0, rows=[(.95, .050), (1.10, .040), (1.30, .044), (1.44, .040), (1.49, .022)]) + M.patch("lion_w", -.10, .10, 1.16, 1.38, .054, 1, 6, 6)
    ps += M.helm([(.001, .172), (.07, .162), (.112, .125), (.122, .04), (.118, -.05), (.114, -.11), (.135, -.16)], "steel", 1.14, caps=(False, False))
    ps += visor_slits(.012, .1245, .1415) + M.arch("gold", .126, .144, .050, .022, -1.9, 1.9)
    ps += [K.grid([[HEAD + (-.012, y, .139), HEAD + (0, y, .150), HEAD + (.012, y, .139)] for y in (.15, .06, -.14)], "gold", closed=False, w="Head", out=(0, 0, 1))]
    ps += helm_wing(1) + helm_wing(-1) + collar("mail", 1.45, 1.575)
    ps += cloak("wool", "linen", .84, x=(-1, 1), top=(.19, -.20), wide=.28, back=-.40, curl=.30)
    sh = K.plate(pointed(.22, .24, -.34, .05), "wool", .02, .02, curve=.9, emblem="lion_w", rim="gold", back="leather", w="lowerarm_l")
    return ps + [arm_shield(sh, -.02), longsword()]


def king_head(lod):
    """The king's head is a part of its own: the painted head of the old hero (heroes.king_head), laid into the cell "khead".
    A new face arrives by painting it into beasts.png (hero_paint.py) and building this unit again."""
    import heroes
    x0, y0, cw, ch = LAYOUT.rect["khead"]
    W, H = LAYOUT.size
    out = []
    gilt = {"bright": "gold", "gem1": "red"}  # the crown's tiles are not in "khead": its gold and rubies are cells of the kit
    for x in heroes.king_head(lod) + heroes.neck(lod, .068) + heroes.crown_royal(lod):
        p, t = x if isinstance(x, tuple) else (x, None)
        p = dict(p)
        uv = np.array(p["uv"], float)
        px = uv * atlas.SIZE
        mid = px.mean(1)
        places = {n: (x0 + r[0], y0 + r[1], r[2], r[3]) for n, r in KHEAD.items()} | {n: LAYOUT.rect[c] for n, c in gilt.items()}
        for name, (kx, ky, kw, kh) in places.items():
            rx, ry, rw, rh = atlas.PARTS[name]
            sel = (mid[:, 0] >= rx) & (mid[:, 0] <= rx + rw) & (mid[:, 1] >= ry) & (mid[:, 1] <= ry + rh)
            st = np.clip((px[sel] - (rx, ry)) / (rw, rh), 0, 1)
            q = st * (kw - 2, kh - 2) + (kx + 1, ky + 1)
            uv[sel] = q / (W, H) * (1, 2) + (0, 1)
        p["uv"] = uv
        p["tint"] = np.zeros(len(p["f"]))  # the hero's shine marks would read as dye here: rubies turned blue
        skin = ((px[..., 1] < atlas.PARTS["face"][1] + atlas.PARTS["face"][3] + 1) & (px[..., 1] >= atlas.PARTS["face"][1])).any()
        if not skin:  # the face stays whole and clean: collapsed or shaded vertex by vertex it goes blotchy
            p.pop("keep", None)
        out.append({**p, "part": "head", "lift": .92 if skin else .75, "free": True} if K.lod == 0 else {**p, "part": "head"})
    return out


def lion_mask(c, R, look, mat="gold", w="spine_03"):
    """A lion's head of radius R at c, looking along look."""
    turn = facing((0, 1, 0), look) if abs(look[1]) < .9 else np.eye(3)
    return [move(p, turn, c, bone=w) for p in lion_head(K, R, mat, mat, w)]


def chain_over(path, r=.012):
    if K.lod:
        return [K.tube(path, r * .8, "gold", 4, caps=(False, False))]
    path = np.array(path)
    fine = np.array([[np.interp(t, np.arange(len(path)), path[:, j]) for j in range(3)] for t in np.linspace(0, len(path) - 1, 15)])
    ps = []
    for i in range(len(fine) - 1):
        d = fine[i + 1] - fine[i]
        ps.append(K.tube([fine[i] - d * .2, fine[i] + d * .5, fine[i + 1] + d * .2], [r * .6, r * 1.6, r * .6], "gold", 4, up=(0, 0, 1) if i % 2 else (0, 1, 0), flat=.45, caps=(False, False)))
    return ps


def mantle_fur(y=1.52):
    """A thick fur collar round the shoulders, two rows of tufts."""
    n = K.n(22, 14, 8)
    rows = []
    for yy, rx, rz, z in ((y + .075, .085, .09, -.02), (y + .05, .16, .14, -.035), (y - .01, .27, .19, -.055), (y - .075, .275, .19, -.06), (y - .085, .22, .165, -.055)):
        a = np.arange(n) * 2 * np.pi / n
        wave = 1 + .07 * (np.arange(n) % 2) * (rx > .2)
        rows.append(np.stack([np.sin(a) * rx * wave, yy + .03 * np.sin(a) ** 2 + .045 * np.maximum(np.cos(a), 0) ** 2 * (rx > .2), np.cos(a) * rz * wave + z], 1))
    return [K.grid(rows, "fur", w=K.weights(np.concatenate(rows), "body"), smooth=30)]


def sun_sword():
    """The king's blade: long, a sun on the cross-guard, a lion's-head pommel."""
    ps = [blade(1.12, .068, .30, .26, "gold")]
    if K.lod < 2:
        m = K.n(12, 8)
        parts = [move(K.plate(round_outline(.055, m), "gold", .03, .012, w="hand_r"), at=(0, .14, .015))]
        for i in range(8):
            b = 2 * np.pi * i / 8 + np.pi / 8
            d = np.array((np.sin(b), np.cos(b), 0))
            parts.append(K.tube([np.array((0, .14, 0)) + d * .045, np.array((0, .14, 0)) + d * .10], [.014, .001], "gold", 4, w="hand_r", flat=.4))
        ps += [weapon(p) for p in parts]
    return ps


def u12():
    """King: crown, grey fur over the shoulders, golden lion heads on them and on his breast, red-gold cloak of his side, sun sword."""
    ps = [] + plate_legs("steel", .006, JOINTS) + plate_arms("steel", .006) + breastplate("steel", .034) + tassets("steel", .024, 2)
    ps += skirt(.84, "mail", r0=(.185, .155), r1=(.215, .18), folds=.025, most=.35) + M.belt(1.03, .060, "leather", .065)
    ps += M.pauldron("l", "steel", 1.24, 3, "gold", smooth=75) + M.pauldron("r", "steel", 1.24, 3, "gold", smooth=75)
    for s, q in SIDES:
        ps += lion_mask(np.array((q * .275, 1.535, -.04)), .085, (q, .25, .35), w="clavicle_" + s)
        ps += M.legging(s, "gold", .545, .575, .040, rows=[(.545, .040), (.575, .040)])
        if K.lod == 0:
            d = K.plate(round_outline(.048, 12), "gold", .01, .018, w="spine_03")
            ps.append(move(d, at=(q * .12, 1.475, .15), bone="spine_03"))
    ps += lion_mask(np.array((0, 1.30, .165)), .095, (0, 0, 1))
    ps += chain_over([(-.14, 1.47, .14), (-.075, 1.415, .19), (0, 1.40, .205), (.075, 1.415, .19), (.14, 1.47, .14)])
    ps += mantle_fur(1.50)
    ps += hang([(1.02, 1.0, .19), (.86, 1.0, .225), (.66, 1.05, .23), (.48, 1.05, .23)], -.13, .13, .18, "red", tear=.02, curve=.3)
    if K.lod < 2:
        for mat, y0, y1 in (("red_sun", .82, .98), ("red_lion", .56, .80)):
            rows = [[(x, y, .257) for x in np.linspace(-.085, .085, 5)] for y in np.linspace(y1, y0, 4)]
            ps.append(draped(K.grid(rows, mat, closed=False, out=(0, 0, 1), fit=True), .46, 1.02, .8))
    ps += cloak("red_cape", "red", .16, x=(-1, 1), top=(.24, -.275), wide=.46, back=-.43, tear=.17, curl=.30, y1=1.49, fit=True, gap=.012)  # one sun, painted into the cape
    return ps + king_head(K.lod) + sun_sword()


def shoulder_lion():
    """The captain's lion: a small head lying on the right shoulder, its hide over the shoulder and down to the cloak."""
    ps = [{**free(heads.piece(K, "lion", mat="lionhead", at=(-.228, 1.585, .055), scale=.62), .5), **({"keep": True} if K.lod == 0 else {})}]
    n = K.n(6, 4, 3)
    path = [(1.50, .15, .075), (1.575, .08, .09), (1.60, -.04, .095), (1.55, -.16, .09), (1.38, -.235, .085), (1.14, -.265, .07)]
    rows = [[(-.235 + a * wide + .03 * (i > 3), y - .06 * a * a - (.05 if i == 5 and j % 2 else 0), z) for j, a in enumerate(np.linspace(1, -1, n))] for i, (y, z, wide) in enumerate(path)]
    p = K.cloth(rows, "lionfur", "leather", out=(0, .7, -.5), gap=.02)
    w = np.zeros((len(p["v"]), len(BONES)))
    w[:, IDX["spine_03"]] = 1
    return ps + [free({**p, "w": w}, .5)]


def on_skin(v, f, where, lift):
    """The faces of a head mesh whose middles are where(x, y, z), lifted a little off it: hair and beard that lie close."""
    nr = np.zeros_like(v)
    t = v[f]
    np.add.at(nr, f.ravel(), np.repeat(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), 3, 0))
    faces = f[where(*t.mean(1).T)]
    used, back = np.unique(faces, return_inverse=True)
    return K.piece(v[used] + unit(nr)[used] * lift, back.reshape(-1, 3), "grey", w="Head", smooth=70)


def captain_head():
    """An old soldier: short grey hair and beard, a patch over one eye."""
    ps = M.face(seeing=(-1,))
    v, f = M.head_mesh[min(K.lod, 2)][:2]
    v, f = np.asarray(v, float), np.asarray(f, int)
    scalp = lambda x, y, z: (y > 1.752) | ((z < .012) & (y > 1.668)) | ((np.abs(x) > .062) & (y > 1.722) & (z < .050))
    beard = lambda x, y, z: (y > 1.592) & (z > .012) & (((y < 1.640) & (z > .045)) | ((y < 1.668) & (np.abs(x) > .042)) | ((y > 1.652) & (y < 1.664) & (np.abs(x) < .032) & (z > .085)))
    ps += [{**on_skin(v, f, where, lift), "part": "head", "keep": True, "free": True, "lift": .8} for where, lift in ((scalp, .0045), (beard, .0040)) if K.lod < 2]
    if K.lod == 2:
        return ps + M.helm([(.001, .128), (.062, .118), (.100, .082), (.108, .046)], "grey", 1.15, (0, 0, -.008), caps=(False, False))
    front = surface(v, f)
    at = lambda x, y, lift=.0035: np.array((x, y, (front(x, y) or .06) + lift))
    cx, cy = MALE[0] + .001, MALE[1] + .001
    rim = [at(cx + np.sin(a) * .024, cy + np.cos(a) * .019, 0) for a in np.linspace(0, 2 * np.pi, K.n(12, 8), endpoint=False)]
    z = max(MALE[2], max(p[2] for p in rim)) + .004  # one flat leather patch over the whole socket
    n = len(rim)
    vs = np.array([(p[0], p[1], z) for p in rim] + [(cx, cy, z + .002)])
    patch = K.piece(vs, np.array([((i + 1) % n, i, n) for i in range(n)]), "black", w="Head")
    ps.append({**patch, "part": "head", "keep": True, "free": True, "lift": .8})
    for line in ((at(-.078, 1.742), at(-.045, 1.740), at(-.012, 1.728), at(cx - .016, cy + .012)), (at(cx + .020, cy + .004), at(.066, 1.708), at(.084, 1.710))):
        ps.append({**K.tube(line, .0036, "black", 4, w="Head", flat=.5, up=(0, 0, 1), caps=(False, False)), "keep": True, "free": True, "lift": .8})
    return ps


def back_banner():
    """A banner on the back, so that his men find him in the crowd."""
    o = np.array((0, 1.18, -.23))
    top = o + (0, 1.32, -.20)
    ps = [K.tube([o + (0, -.10, .03), top], [.016, .014], "leather", K.n(6, 4, 3)), K.tube([top + (-.25, -.04, 0), top + (.25, -.04, 0)], .012, "leather", 4)]
    down = unit(o - top)
    rows = [[top + down * (.04 + .62 * t + (.05 if t == 1 and i % 2 else 0)) + (x, 0, .022) for i, x in enumerate(np.linspace(-.25, .25, K.n(7, 5, 3)))] for t in np.linspace(0, 1, K.n(6, 4, 2))]
    ps.append(K.cloth(rows, "ramp_w", out=(0, 0, 1), w="spine_03", gap=.006, fit=True))  # one cloth, the lion on both faces
    ps += [K.tube([top, top + (0, .14, 0)], [.028, .001], "gold", 5)]
    for i in range(K.n(8, 6, 4)):
        a = 2 * np.pi * i / K.n(8, 6, 4)
        d = np.array((np.sin(a), np.cos(a), 0))
        ps.append(K.tube([top + (0, .06, 0) + d * .025, top + (0, .06, 0) + d * .10], [.014, .001], "gold", 4, flat=.4))
    return [free(keep(merge(ps)), .7)]


def captain(cape_to=.46):
    """Captain: bare grey head with an eye patch, a lion on his shoulder, blue neck cloth, cloak and banner."""
    ps = plate_legs("steel", .006, JOINTS) + plate_arms() + breastplate("steel", .030) + tassets("steel", .022, 2)
    ps += skirt(.84, "mail", r0=(.185, .155), r1=(.215, .18), folds=.025, most=.35) + M.belt(1.02, .058) + M.belt(.95, .070, buckle=None) + M.strap(1, .046)
    ps += M.pauldron("l", "steel", 1.20, 3, "gold", smooth=75) + M.pauldron("r", "steel", 1.14, 3, "gold", smooth=75) + shoulder_lion()
    ps += collar("wool", 1.48, 1.60)
    ps += hang([(.99, .9, .19), (.80, 1.0, .23), (.54, 1.1, .235)], .02, .14, .18, "wool", tear=.03, curve=.3)
    ps += cloak("wool", "linen", cape_to, x=(-1, 1), top=(.20, -.21), wide=.36, back=-.38, tear=.04, curl=.12, gap=.016)
    if K.lod < 2:
        d = K.plate(round_outline(.055, K.n(12, 8)), "gold", .012, .02, w="spine_03")
        ps.append(move(d, at=(.12, 1.41, .17), bone="spine_03"))
        ps += M.pouch(-.17, .93, .12) + M.pouch(.20, .95, .06)
    return ps + captain_head() + back_banner() + lamp((0, 2.71, -.43), "spine_03", .07) + [blade(1.02, .062, .28, .26, "gold")]


def pike_shield():
    """The tall shield: curved, the lion of his side, gold rim and bosses. In the frame of pikemen.shield."""
    R, T = pikemen.R, pikemen.TALL
    cv = lambda q, y, lift=0.0: ((R + lift) * np.sin(q), y, (R + lift) * np.cos(q) - R)
    out_ = lambda q0, q1, y0, y1, nq, ny, mat, lift, **k: K.grid([[cv(q, y, lift) for q in np.linspace(q0, q1, nq)] for y in np.linspace(y0, y1, ny)], mat, closed=False, out=(0, 0, 1), w="spine_02", smooth=60, **k)
    H = pikemen.HALF
    front = out_(-H, H, -T, T, K.n(9, 6, 3), K.n(5, 4, 2), "wool", 0)
    back = K.grid([[cv(q, y, -.022) for q in np.linspace(-H, H, K.n(7, 5, 3))] for y in np.linspace(-T, T, 3)], "leather", closed=False, out=(0, 0, -1), w="spine_02")
    ps = [front, back]
    for y in (-T, T - .05):
        ps.append(out_(-H, H, y, y + .05, K.n(9, 6, 3), 2, "gold", .012))
    for a in (-H, H - .066):
        ps.append(out_(a, a + .066, -T, T, 2, K.n(4, 3, 2), "gold", .013))
    emblem = [[cv(q, y, .012) for q in np.linspace(-.54, .54, K.n(7, 5, 3))] for y in np.linspace(.52, -.52, K.n(5, 3, 2))]  # rows from the top: the lion stands
    ps.append(K.grid(emblem, "ramp_w", closed=False, out=(0, 0, 1), w="spine_02", smooth=60, fit=True))
    if K.lod < 2:
        ps.append(out_(-H, H, .56, .60, 9, 2, "gold", .012))
        ps.append(out_(-H, H, -.60, -.56, 9, 2, "gold", .012))
        for x in (-.50, .50):
            for y in (-.78, -.30, .30, .78):
                ps.append(K.ball(cv(x, y, .016), .024, .024, .014, "gold", K.n(7, 5), 3, w="spine_02"))
        for y in (-.76, .76):
            ps.append(K.ball(cv(0, y, .022), .05, .05, .028, "gold", K.n(9, 6), 4, w="spine_02"))
    return merge(ps)


def pike(length=4.2, grip=.24):
    lo, hi = -length * grip, length * (1 - grip) - .52
    ps = [K.tube([(0, lo, 0), (0, (lo + hi) / 2, 0), (0, hi, 0)], [.021, .021, .018], "leather", K.n(6, 4, 3), w="hand_r")]
    ps.append(K.tube([(0, hi, 0), (0, hi + .09, 0), (0, hi + .22, 0), (0, hi + .52, 0)], [.020, .062, .048, .002], "steel", 4, w="hand_r", flat=.24, up=(1, 0, 0), smooth=15))
    ps += [K.tube([(0, y - .06, 0), (0, y + .06, 0)], .030, "gold", K.n(7, 5, 3), w="hand_r") for y in (hi - .06, lo + .06)]
    return keep(merge(ps))


def u17():
    """Pikeman: open helmet with cheek plates, hooped cuirass, the tall lion shield and the long pike."""
    ps = legs("leather", "quilt", .42) + tassets("steel", .0, 3)
    for s, _ in SIDES:
        ps += M.legging(s, "steel", .10, .50, .030, rows=[(.10, .022), (.16, .028), (.34, .034), (.47, .030), (.50, .040)], ridge=.008)
        ps += M.cop(s, "knee", "steel", .070, "gold")
        ps += M.sleeve(s, "linen", .14, .52, .012) + M.sleeve(s, "steel", .50, .70, 0, rows=[(.50, .020), (.56, .024), (.68, .018), (.70, .022)])
        ps += M.cop(s, "elbow", "steel", .052) + M.hands(s) + M.cuff(s)
        ps += M.pauldron(s, "steel", 1.06, 3, "gold")
    for y in (1.03, 1.11, 1.19):  # hoops
        ps += M.torso("steel", 0, rows=[(y, .040), (y + .02, .044), (y + .085, .026)])
    ps += M.torso("steel", 0, rows=[(1.27, .036), (1.36, .046), (1.45, .038), (1.50, .022)], ridge=.012)
    ps += M.torso("gold", 0, rows=[(1.265, .050), (1.30, .050)]) + M.belt(1.01, .055) + collar("wool", 1.47, 1.57)
    ps += skirt(.56, "wool", r0=(.17, .14), r1=(.23, .20), folds=.08)
    ps += M.strap(1, .052) + M.strap(-1, .056)
    ps += M.face() + M.helm([(.001, .158), (.072, .148), (.112, .108), (.121, .040), (.122, .030)], "steel", 1.14, caps=(False, False))
    ps += M.helm([(.124, .048), (.126, .022)], "gold", 1.15, caps=(False, False))
    ps += M.helm([(.116, .034), (.122, -.075), (.160, -.130)], "steel", 1.10, arc=(1.15, 2 * np.pi - 1.15), caps=(False, False))
    for q in (-1, 1):
        ps.append(K.plate([(-.030, .035), (.030, .035), (.024, -.060), (.002, -.088), (-.022, -.060)], "steel", .012, .012, w="Head", rim=None))
        ps[-1] = move(ps[-1], facing((0, 1, 0), (q, 0, .75)), HEAD + (q * .094, -.012, .058), bone="Head")
    ps += [keep(K.tube([HEAD + (0, .155 + .012 * np.sin(a), .13 * np.cos(a)) for a in np.linspace(.25, 2.9, K.n(9, 6, 4))], .030, "wool", K.n(6, 4, 3), w="Head", flat=.45, up=(1, 0, 0)))]
    return ps


def u17_full():
    """The man with what he carries, placed as his movements want it."""
    ps = u17()
    arms = [(pike_shield(), 9999)]
    return ps + [(free(x[0]), x[1]) if isinstance(x, tuple) else free(x) for x in pikemen.gear(human2.RIG, "H-U17", arms, [pike()])]


HORSE = human2.HORSE


def mounted(man_fn, **horse_kw):
    def make(lod):
        K.lod, K.count = lod, 0
        return human_horse.dressed(K, HORSE, **horse_kw) + HORSE.mount(man_fn()) + (lance() if man_fn is rider else [])
    return make


def u08():
    return rider()


def u13():
    return captain()


def u13r():
    return captain(.80)


# --- batch three: the two mages, the angel knight, the peasants ---------------------------------------------------------------
def flames(at, h, r, w, n=5, seed=0.0):
    """Tongues of fire that glow and flicker: deep orange outside, a bright core within."""
    at = np.asarray(at, float)
    ps = []
    for i in range(K.n(n, 3, 1)):
        a = i * 2.4 + seed
        d = np.array((np.sin(a), 0, np.cos(a))) * (i > 0)
        k = (1, .66, .80, .55, .72, .6)[i % 6]
        path = [at + d * r * .5, at + d * r * .95 + (0, h * .28 * k, 0), at + d * r * .55 + (0, h * .64 * k, 0), at - d * r * .1 + (0, h * k, 0)]
        ps.append(burning(K.tube(path, [r * .34, r * .44, r * .24, .002], "flame", K.n(6, 4, 3), w=w)))
    if K.lod < 2:
        ps.append(burning(K.tube([at + (0, .0, r * .30), at + (0, h * .22, r * .50), at + (0, h * .55, r * .25)], [r * .30, r * .34, .002], "fire", K.n(5, 4), w=w)))
    return ps


def cage_bars(c, r, h, w, n, mat="gold", thick=.008):
    """An iron basket: bars from a lower ring to an upper one."""
    ps = []
    for i in range(K.n(n, max(n - 2, 4), 4)):
        a = 2 * np.pi * (i + .5) / K.n(n, max(n - 2, 4), 4)
        d = np.array((np.sin(a), 0, np.cos(a)))
        ps.append(K.tube([c + d * r * .9, c + d * r + (0, h * .5, 0), c + d * r * .9 + (0, h, 0)], thick, mat, 4, w=w, up=(np.cos(a), 0, -np.sin(a)), caps=(False, False)))
    for y, k in ((0, .9), (h * .5, 1.0), (h, .9)):
        ring = [c + (np.sin(a) * r * k, y, np.cos(a) * r * k) for a in np.linspace(0, 2 * np.pi, K.n(13, 9, 5))]
        ps.append(K.tube(ring, thick * 1.2, mat, 4, w=w, caps=(False, False)))
    return ps


def censer(at, bone="pelvis"):
    """A brazier ball on its chain, smoking with fire."""
    at = np.asarray(at, float)
    ps = [K.tube([at + (0, .20, -.02), at + (0, .05, 0)], .006, "dark", 4, w=bone)]
    ps += [K.ball(at, .045, .040, .045, "gold", K.n(10, 7, 5), K.n(6, 4, 3), w=bone)] + flames(at + (0, .02, 0), .10, .035, bone, 3)
    return [free(keep(merge(ps)), .7)]


def staff_of_fire():
    ps = [K.tube([(0, -.80, 0), (0, -.1, 0), (0, .62, 0)], [.018, .022, .024], "leather", K.n(8, 6, 4), w="hand_r")]
    ps += [K.tube([(0, y, 0), (0, y + .035, 0)], .030, "gold", K.n(8, 6, 4), w="hand_r") for y in (-.80, -.04, .56)]
    if K.lod < 2:
        ps += cage_bars(np.array((0, .62, 0)), .085, .20, "hand_r", 7)
    ps += flames((0, .65, 0), .50, .095, "hand_r", 6)
    return [weapon(merge(ps))]


def u09():
    """Fire mage: a lantern cage for a helmet, charred white robe, chains with censers, a burning book and brazier staff."""
    ps = both(M.boot, "leather", .40) + both(M.legging, "dark", .30, .99, .006)
    ps += both(M.sleeve, "linen", .14, .66, .022) + both(M.hands, "leather")
    for s, q in SIDES:  # wide cuffs
        ps += M.sleeve(s, "linen", .50, .68, 0, rows=[(.50, .030), (.60, .046), (.68, .058)]) + M.cuff(s, "gold", .060, .66)
    ps += M.torso("linen", .026) + skirt(.09, "linen", r0=(.172, .14), r1=(.285, .265), folds=.09, tear=.05, most=.85)
    ps += skirt(.20, "leather", y1=.40, r0=(.245, .222), r1=(.276, .256), folds=.09, tear=.09, most=.85, hem=None)  # scorched above the hem
    ps += skirt(.08, "dark", y1=.21, r0=(.274, .254), r1=(.296, .276), folds=.09, tear=.07, most=.85, hem=None)
    ps += hang([(1.02, 1.0, .195), (.72, 1.2, .245), (.44, 1.35, .275), (.40, 1.38, .292)], -.085, .085, 0, "wool", 1, 5, most=.88, tear=.04)
    ps += hang([(1.02, 1.0, .175), (.72, 1.25, .235), (.44, 1.45, .275), (.16, 1.6, .29)], -.11, .11, 0, "wool", -1, 5, most=.88, tear=.05, seed=9)
    ps += M.patch("wool", -.075, .075, 1.02, 1.42, .036, 1, 4, 6) + M.patch("sun_w", -.06, .06, 1.20, 1.32, .044, 1)
    ps += collar("wool", 1.40, 1.58) + M.belt(1.03, .050) + M.pouch(-.19, .95, .08)
    for q in (-1, 1):  # chains crossed on the breast and hanging round the hips
        ps += chain_over([(q * .15, 1.47, .140), (q * .075, 1.34, .205), (0, 1.22, .218), (-q * .09, 1.10, .212), (-q * .17, 1.02, .165)], .017)
        ps += chain_over([(q * .17, 1.00, .175), (q * .14, .86, .235), (q * .06, .80, .255), (-q * .02, .84, .250)], .015)
    if K.lod < 2:
        ps += censer((-.245, .76, .14)) + censer((.255, .72, .11))
    head = HEAD + (0, -.01, 0)
    ps += [K.ball(head, .082, .100, .088, "black", K.n(10, 7, 5), K.n(7, 5, 3), w="Head")]  # the face is lost in the dark of the cage
    if K.lod < 2:
        ps += [burning(K.ball(head + (q * .030, .012, .086), .014, .008, .008, "fire", 6, 3, w="Head")) for q in (-1, 1)]
        ps += [keep(merge(cage_bars(head + (0, -.13, 0), .122, .21, "Head", 11)))]
    ps += M.helm([(.138, .112), (.146, .090), (.128, .076)], "gold", 1.0, (0, -.01, .008), caps=(False, False))
    ps += M.helm([(.118, -.115), (.142, -.140), (.120, -.165)], "gold", 1.0, (0, -.01, .008), caps=(False, False))
    lamp = head + (0, .105, -.01)  # the golden lantern over it: posts, a fire inside, a dome with small spires
    ps.append(free(keep(merge(cage_bars(lamp, .098, .19, "Head", 6, "gold", .014))), .7))
    ps += flames(lamp + (0, .01, 0), .20, .075, "Head", 4, 1.0)
    ps.append(K.revolve([(.125, .185), (.118, .215), (.085, .255), (.035, .285), (.012, .31)], lamp, "gold", K.n(12, 8, 6), w="Head", caps=(False, True)))
    ps.append(K.tube([lamp + (0, .30, 0), lamp + (0, .36, 0), lamp + (0, .42, 0)], [.022, .012, .001], "gold", K.n(6, 4, 3), w="Head"))
    if K.lod < 2:
        for a in np.linspace(0, 2 * np.pi, 7)[:-1]:
            at = lamp + (np.sin(a) * .115, .19, np.cos(a) * .115)
            ps.append(K.tube([at, at + (0, .075, 0)], [.016, .001], "gold", 4, w="Head"))
        for q in (-1, 1):
            ps += flames(lamp + (q * .135, .17, 0), .11, .030, "Head", 2, q)
    if K.lod == 2:
        return ps + staff_of_fire()
    # The open book lies in the palm: it is laid out where the hand is while he stands, then taken back to the hand's rest
    hold = human2.RIG.made["staff_idle"][0][0][IDX["hand_l"]] @ human2.RIG.inv["hand_l"]
    back = np.linalg.inv(hold)
    palm = (hold @ np.append(common.B["hand_l"] + (.085, -.01, .0), 1))[:3]
    u, v, n = np.array((1.0, 0, 0)), np.array((0, .44, .90)), np.array((0, .90, -.44))  # across the pages, up the page, out of it
    book = []
    for q in (-1, 1):  # two boards in a shallow V, the pages on them
        for wide, tall, up, mat in ((.125, .19, .030, "leather"), (.112, .170, .046, "wax")):
            rows = [[palm + u * q * wide * t + n * (up + .050 * t + (.012 * np.sin(np.pi * t) if mat == "wax" else 0)) + v * z for t in (0, .5, 1)] for z in (tall / 2, -tall / 2)]
            book.append(K.cloth(rows, mat, "leather", out=tuple(n), w="hand_l", gap=.008))
    book += flames(palm + n * .075, .20, .055, "hand_l", 4)
    for p in book:
        rest = (np.c_[p["v"], np.ones(len(p["v"]))] @ back.T)[:, :3]
        ps.append(free(keep({**p, "v": rest}), .7))
    return ps + staff_of_fire()


def spike_(a, b, r, mat, w, shine=.3):
    return lit(K.tube([a, (np.asarray(a) + b) / 2, b], [r, r * .6, .001], mat, K.n(5, 4, 3), w=w, smooth=10), shine)


def staff_of_ice():
    ps = [K.tube([(0, -.80, 0), (0, -.1, 0), (0, .66, 0)], [.014, .022, .022], "ice", K.n(7, 5, 3), w="hand_r", smooth=10)]
    ps += [K.tube([(0, y, 0), (0, y + .03, 0)], .028, "steel", K.n(8, 6, 4), w="hand_r") for y in (-.80, -.04, .62)]
    c = np.array((0, .84, 0.0))
    for i in range(K.n(8, 8, 4)):  # the snowflake
        a = 2 * np.pi * i / K.n(8, 8, 4)
        d = np.array((np.sin(a), np.cos(a), 0))
        L = .20 if i % 2 == 0 else .14
        ps.append(spike_(c, c + d * L, .022, "ice", "hand_r"))
        if K.lod == 0:
            side = np.array((d[1], -d[0], 0))
            ps += [spike_(c + d * L * .55, c + d * L * .82 + q * side * .045, .010, "ice", "hand_r") for q in (-1, 1)]
    ps.append(lit(K.ball(c, .038, .038, .030, "ice", 6, 4, w="hand_r"), .5))
    return [weapon(merge(ps))]


def u10():
    """Ice mage: crown of ice, long white beard, pale blue robe edged with white fur, icicles, a snowflake staff."""
    ps = M.face() + both(M.boot, "leather", .40) + both(M.legging, "dark", .30, .99, .006)
    ps += both(M.sleeve, "icerobe", .14, .66, .024) + both(M.hands, "skin")
    for s, q in SIDES:
        ps += M.sleeve(s, "icerobe", .50, .68, 0, rows=[(.50, .032), (.60, .050), (.68, .062)]) + M.sleeve(s, "snowfur", .655, .71, .074)
    ps += M.torso("icerobe", .026) + skirt(.09, "icerobe", r0=(.172, .14), r1=(.285, .265), folds=.08, most=.85, hem=None)
    ps += skirt(.07, "snowfur", y1=.19, r0=(.280, .260), r1=(.295, .275), folds=.05, most=.85, hem=None)  # fur round the hem
    ps += hang([(1.02, 1.0, .192), (.72, 1.15, .242), (.44, 1.25, .272), (.18, 1.3, .296)], -.070, .070, 0, "wool", 1, 4, most=.88)
    ps += hang([(1.0, 1.0, .198), (.72, 1.15, .248), (.44, 1.25, .278), (.18, 1.3, .302)], -.024, .024, 0, "snowfur", 1, 2, most=.88, folds=0, hem=None)
    ps += M.belt(1.04, .048, "wool", .075) + M.belt(1.04, .056, "leather", .025) + M.pouch(-.18, .94, .09)
    ps += cloak("icerobe", "icerobe", .20, hem=None, top=(.21, -.19), wide=.36, back=-.34, tear=.06)
    ps += [{**p, "uv": K.piece(p["v"], p["f"], "snowfur")["uv"]} for p in mantle_fur(1.50)]
    for q in (-1, 1):  # crystals standing on the shoulders
        for i, (x, y, dx, dy, L) in enumerate(((.17, 1.53, .25, 1.0, .20), (.23, 1.52, .65, .8, .25), (.28, 1.48, 1.0, .35, .19), (.21, 1.54, .45, .9, .14))[:K.n(4, 3, 2)]):
            at = np.array((q * x, y, -.045 - .025 * (i % 2)))
            ps.append(free(spike_(at, at + unit(np.array((q * dx, dy, -.1))) * L, .036, "ice", "spine_03", .3), .8))
    if K.lod < 2:
        rng = np.random.default_rng(4)
        for i in range(K.n(16, 8)):  # icicles under the mantle
            a = 2 * np.pi * (i + .5) / K.n(16, 8)
            at = np.array((np.sin(a) * .262, 1.425 + .045 * max(np.cos(a), 0) ** 2, np.cos(a) * .182 - .058))
            ps.append(free(spike_(at, at + (0, -rng.uniform(.07, .15), 0), .016, "ice", "spine_03"), .8))
        for s, q in SIDES:
            for i in range(3):
                at = common.B["lowerarm_" + s] * (.5 - .14 * i) + common.B["hand_" + s] * (.5 + .14 * i) + (0, -.05, 0)
                ps.append(free(spike_(at, at + (0, -.09 - .02 * i, 0), .012, "ice", "lowerarm_" + s), .8))
    chin = HEAD + (0, -.085, .075)
    for i, x in enumerate(np.linspace(-.062, .062, K.n(7, 5, 3))):  # the beard
        L = .46 - 2.2 * x * x * 30 * .7 - .03 * (i % 2)
        path = [chin + (x, .028 + 8 * x * x, -.012), chin + (x * 1.3, -.07, .080), chin + (x * 1.0, -L * .65, .175), chin + (x * .4, -L, .180)]
        ps.append(K.tube(path, [.018, .030, .022, .002], "white", K.n(6, 4, 3), w="Head", flat=.6))
    if K.lod < 2:
        lip = HEAD + (0, -.052, .098)
        ps += [K.tube([lip, lip + (q * .040, -.012, .002), lip + (q * .065, -.075, .0)], [.012, .012, .002], "white", 5, w="Head") for q in (-1, 1)]
        ps += M.arch("white", .100, .113, .040, .012, -.75, -.12) + M.arch("white", .100, .113, .040, .012, .12, .75)
    ps += M.helm([(.001, .128), (.062, .118), (.100, .082), (.108, .050)], "white", 1.15, (0, 0, -.008), caps=(False, False))
    ps += M.helm([(.109, .060), (.112, -.02), (.118, -.10), (.100, -.15)], "white", 1.08, (0, 0, -.014), arc=(1.25, 2 * np.pi - 1.25), caps=(False, False))
    ps += M.arch("steel", .106, .121, .062, .024, 0, 2 * np.pi - 1e-3, n=18)
    n = K.n(13, 9, 3)
    crown_ = []
    for i in range(n):
        a = 2 * np.pi * i / n
        d = np.array((np.sin(a), 0, np.cos(a)))
        base = HEAD + d * (.108, 0, .123) + (0, .070, 0)
        L = (.20 if i == 0 else .15 if i % 2 == 0 else .09)
        crown_.append(spike_(base, base + d * L * .45 + (0, L, 0), .022, "ice", "Head", .35))
    ps.append(keep(merge(crown_)) if K.lod < 2 else merge(crown_))
    return ps + staff_of_ice()


WING_ROOT = np.array((.075, 1.36, -.150))  # the root of the flyer's wing bones (flyers.Angel)


def wing_piece(p, q):
    """A part of an angel's wing on side q."""
    w = np.zeros((len(p["v"]), len(common.BONES)))  # all on the root bone of the wing: three layers that stay together
    w[:, human2.ANGEL.i["h_l" if q > 0 else "h_r"]] = 1
    return {**p, "w": w}


def plume(q, root, tip, width, depth, strip=0):
    """One long flight feather from root to a point at tip, (s, y) in the plane of the wing, seen from both sides."""
    a, b = np.array((root[0], root[1], depth)), np.array((tip[0], tip[1], depth - .015))
    d = b - a
    x = unit(np.cross(d, (0, 0, 1)))
    ts, wide = K.n(((0, .28, .62, .86), (.30, .42, .50, .36)), ((0, .6), (.34, .48)), ((0,), (.55,)))
    across = K.n((-1, 0, 1), (-1, 0, 1), (-1, 1))
    v, st, f = [], [], []
    for t, wd in zip(ts, wide):
        for e in across:
            v.append(a + d * t + x * e * wd * width + (0, 0, -.010 * (e == 0)))
            st.append(((strip % 4 + .5 + e * .45) / 4, .02 + .96 * t))
    v.append(b)
    st.append(((strip % 4 + .5) / 4, .98))
    n = len(across)
    for r in range(len(ts) - 1):
        for e in range(n - 1):
            p = r * n + e
            f += [(p, p + 1, p + n + 1), (p, p + n + 1, p + n)]
    last = (len(ts) - 1) * n
    f += [(last + e, last + e + 1, len(v) - 1) for e in range(n - 1)]
    v = np.array(v) + (WING_ROOT[0], WING_ROOT[1], WING_ROOT[2])
    v[:, 0] *= q
    f, st, m = np.array(f), np.array(st), len(v)
    f2 = np.vstack([f, f[:, ::-1] + m])
    return wing_piece(K.piece(np.vstack([v, v + (0, 0, -.004)]), f2, "wing", st=np.vstack([st, st])[f2], w="spine_03", smooth=60), q)


def arm_of(q, path, radii):
    """The gilded arm along the leading edge of a wing."""
    pts = [np.array((q * (x + WING_ROOT[0]), y + WING_ROOT[1], WING_ROOT[2] - .030)) for x, y in path]
    out = [wing_piece(K.tube([a, (a + b) / 2, b], [ra, (ra + rb) / 2, rb], "gold", K.n(6, 4, 3), w="spine_03"), q) for a, b, ra, rb in zip(pts, pts[1:], radii, radii[1:])]
    if K.lod == 0:
        out += [wing_piece(K.ball(a, ra * 1.5, ra * 1.5, ra * 1.3, "gold", 8, 5, w="spine_03"), q) for a, ra in zip(pts[1:-1], radii[1:])]
    return out


def along(path, t):
    """The point at share t of the length of a line of (s, y) points."""
    p = np.array(path, float)
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    return np.array((np.interp(t * l[-1], l, p[:, 0]), np.interp(t * l[-1], l, p[:, 1])))


def angel_wing(q):
    """Three wings a side as drawn: the upper pair up and out, the middle pair level, a small pair below."""
    ps = []
    #        the arm (s, y)                                     feathers  their angle in..out   length in..out  depth  arm radius
    layers = (([(.02, .08), (.30, .48), (.56, .88), (.92, 1.12)], (9, 6, 4), (-78, 44), (.42, .80), -.060, .048),
              ([(.03, -.04), (.40, .06), (.78, .00), (1.14, .06)], (9, 6, 4), (-96, -4), (.36, .72), -.020, .042),
              ([(.02, -.16), (.26, -.27), (.48, -.34), (.66, -.42)], (6, 4, 3), (-100, -50), (.26, .46), -.040, .030))
    for path, count, ang, long, depth, r in layers:
        ps += arm_of(q, path, (r, r * .8, r * .55, r * .12))
        n, fat = K.n(*count), K.n(1.0, 1.75, 2.6)
        for i in range(n):  # the flight feathers, each with its own tip
            t = i / (n - 1)
            a = np.radians(ang[0] + (ang[1] - ang[0]) * t ** 1.8)
            L = long[0] + (long[1] - long[0]) * np.sin(min(t * 1.15, 1) * np.pi / 2) * (1 - .12 * (i % 2))
            at = along(path, .06 + .94 * t)
            ps.append(plume(q, at, at + L * np.array((np.cos(a), np.sin(a))), .215 * fat, depth - .0035 * i, i % 3))
        if K.lod < 2:
            n = K.n(n, n - 1)
            for i in range(n):  # coverts over their roots
                t = i / (n - 1)
                a = np.radians(ang[0] + (ang[1] - ang[0]) * t ** 2.2)
                at = along(path, .04 + .88 * t)
                ps.append(plume(q, at, at + (long[0] + long[1]) * .22 * np.array((np.cos(a), np.sin(a))), .190 * fat, depth + .014 - .0005 * i, 3))
    return [free(keep(p), .8) for p in ps]


def u14():
    """Angel knight: white and gold plate, a golden helm and a halo, six wings, a burning sword."""
    ps = []
    for s, q in SIDES:
        ps += M.legging(s, "white", .12, .99, .008) + M.legging(s, "white", .57, .92, .022, ridge=.010) + M.sabaton(s, "gold", .51, .024) + M.cop(s, "knee", "gold", .064)
        ps += leg_rims(s, "gold")
        ps += M.sleeve(s, "white", .15, .70, .012) + M.sleeve(s, "white", .50, .69, .028) + M.sleeve(s, "gold", .50, .54, .040) + M.cop(s, "elbow", "gold", .056)
        ps += M.hands(s, "gold") + M.cuff(s, "gold", .024, .63) + M.pauldron(s, "gold", 1.14, 3, "steel")
    ps += breastplate("white", .030) + M.belt(1.03, .050, "gold", .05) + M.patch("lionwhite", -.095, .095, 1.17, 1.41, .056, 1, 4, 4)
    ps += skirt(.66, "mail", r0=(.175, .145), r1=(.20, .17), folds=.03)
    ps += hang([(1.02, 1.0, .19), (.76, 1.25, .225), (.50, 1.5, .245), (.22, 1.7, .25)], -.085, .085, 0, "white", 1, 4, curve=.5)
    for x0, x1 in ((-.175, -.105), (.105, .175)):  # the long side panels
        ps += hang([(1.02, 1.0, .182), (.76, 1.15, .21), (.50, 1.3, .22), (.24, 1.45, .225)], x0, x1, 0, "white", 1, 2, tear=.03)
    for q in (-1, 1):  # the blue sash, from the shoulders down past the belt
        line = [(q * .135, 1.47, .135), (q * .125, 1.34, .172), (q * .105, 1.18, .178), (q * .092, 1.03, .185)]
        ps.append(K.tube(line, .024, "wool", K.n(6, 4, 3), w="spine_03", flat=.3, up=(0, 0, 1)))
        ps += hang([(1.02, 1.0, .20), (.72, 1.0, .245), (.42, 1.0, .262), (.20, 1.0, .262)], q * .092 - .024, q * .092 + .024, 0, "wool", 1, 2, curve=0, folds=0)
    ps += hang([(1.02, 1.0, .17), (.75, 1.15, .20), (.46, 1.3, .22), (.24, 1.45, .23)], -.15, .15, 0, "white", -1, 5, seed=6)
    ps += M.helm([(.001, .158), (.070, .152), (.104, .125), (.114, .060), (.112, -.04), (.104, -.10), (.075, -.140), (.040, -.150)], "gold", 1.14, caps=(False, True))
    ps += M.arch("black", .117, .134, .022, .022, -.95, .95)  # the cross of the visor
    ps.append(free(keep(K.grid([[HEAD + (-.010, y, z), HEAD + (0, y, z + .006), HEAD + (.010, y, z)] for y, z in ((.010, .137), (-.055, .130), (-.115, .100))], "black", closed=False, w="Head", out=(0, 0, 1))), .5))
    ps.append(K.tube([HEAD + (0, .170, -.02), HEAD + (0, .140, .100), HEAD + (0, .050, .134)], [.006, .012, .008], "steel", 4, w="Head"))
    halo_ = [HEAD + (np.sin(a) * .130, .300 + .030 * np.cos(a), np.cos(a) * .10 - .03) for a in np.linspace(0, 2 * np.pi, K.n(25, 13, 8))]
    ps.append(free(keep(lit(K.tube(halo_, .012, "fire", K.n(6, 4, 3), w="Head", up=(0, 1, 0), caps=(False, False)), .5)), .9))
    ps.append(lit(blade(1.12, .066, .30, .22, "gold"), .3))
    path = [S_GR(p) for p in ((0, .16, 0), (0, .62, 0), (0, 1.02, 0), (0, 1.34, 0))]  # the blade is one glow of fire
    ps.append(free(burning(K.tube(path, [.040, .046, .036, .002], "fire", K.n(4, 4, 3), w="hand_r", flat=.32, up=unit(S_GR((0, 0, 1)) - S_GR((0, 0, 0))))), .9))
    for i, y in enumerate((.25, .48, .72, .96)[:K.n(4, 3, 2)]):
        ps += [free(f, .8) for f in [burning(K.tube([S_GR(p) for p in ((0, y, .0), (.014 * (-1) ** i, y + .10, -.008), (0, y + .22, -.02))], [.030, .024, .002], "flame", K.n(5, 4, 3), w="hand_r"))]]
    return ps


def S_GR(p):
    """A place in the frame of a weapon held in the right hand."""
    return (np.asarray(U.GR, float) @ np.append(np.asarray(p, float), 1))[:3]


def angel():
    """The knight handed to the bones of the flyer, with three pairs of wings that beat with them."""
    return human2.ANGEL.mount(maker(u14)(K.lod)) + angel_wing(1) + angel_wing(-1)


def pack_on_back(z=-.20):
    """The militia's gear on the back: a shield of planks with an iron boss and a pitchfork strapped across it."""
    m = facing((0, 1, -.04), (0, 0, -1))
    on = lambda p: move(p, m, (0, 1.17, z), bone="spine_03")
    ps = []
    for i in range(K.n(5, 5, 1)):
        n = K.n(5, 5, 1)
        x0, x1 = -.27 + .54 * i / n, -.27 + .54 * (i + 1) / n
        jag = .025 * (i % 2)
        ps.append(on(K.plate([(x0 + .003, -.48 - jag), (x1 - .003, -.48 - jag), (x1 - .003, .40 + jag), (x0 + .003, .40 + jag)], "leather", .028, .004, back="leather", smooth=10)))
    for yy in (-.34, .29):
        ps.append(on(K.plate([(-.285, yy - .028), (.285, yy - .028), (.285, yy + .028), (-.285, yy + .028)], "dark", .012, .0)))
        ps[-1]["v"] = ps[-1]["v"] + (0, 0, -.014)
    ps.append(on(K.ball((0, -.01, .03), .060, .060, .038, "steel", K.n(10, 7, 5), K.n(5, 4, 3), w="spine_03")))
    a, b = np.array((.34, .62, z - .075)), np.array((-.36, 1.84, z - .075))
    d = unit(b - a)
    side = unit(np.cross(d, (0, 0, 1)))
    ps.append(K.tube([a, (a + b) / 2, b], .016, "lionfur", K.n(6, 4, 3), w="spine_03"))
    ps.append(K.tube([b - side * .12, b + d * .02, b + side * .12], .018, "steel", 5, w="spine_03"))
    ps += [K.tube([b + side * q, b + side * q * 1.08 + d * .19, b + side * q * .8 + d * .34], [.017, .013, .002], "steel", 4, w="spine_03") for q in (-.115, -.040, .040, .115)]
    return [free(keep(merge(ps)), .65)]


def u15():
    """Peasant: an iron pot for a helmet, patched blue tunic, leather, a plank shield and a pitchfork on the back."""
    ps = M.face() + legs("leather", "dark", .42)
    ps += both(M.sleeve, "linen", .14, .50, .016) + both(M.sleeve, "skin", .50, .70, .002) + both(M.hands, "skin")
    for s, q in SIDES:
        ps += M.sleeve(s, "linen", .46, .52, .024) + M.sleeve(s, "leather", .62, .70, .012)
    ps += M.torso("quilt", .018) + M.torso("wool", .028, .95, 1.47) + skirt(.66, "wool", r1=(.20, .17), folds=.07, tear=.05)
    ps += collar("leather", 1.42, 1.57, .03) + M.belt(1.03, .042) + M.belt(.97, .048, buckle=None) + M.strap(1, .042) + M.strap(-1, .044)
    ps += M.pouch(-.19, .93, .07, (.11, .13, .07)) + M.pouch(.17, .94, .09) + M.pouch(-.04, .93, .17, (.07, .09, .04))
    if K.lod == 0:
        for x, y, w, h, f in ((.07, 1.30, .10, .09, 1), (-.075, 1.17, .09, .10, 1), (.02, .84, .08, .08, 1)):
            ps += M.patch("quilt_w" if x > 0 else "quilt", x - w / 2, x + w / 2, y - h / 2, y + h / 2, .036 if y > 1 else .08, f, 3, 3, False)
    chin = HEAD + (0, -.092, .060)
    if K.lod < 2:
        ps.append(K.tube([chin + (-.062, .045, -.020), chin + (-.038, -.002, .022), chin + (0, -.018, .034), chin + (.038, -.002, .022), chin + (.062, .045, -.020)], [.010, .024, .032, .024, .010], "lionfur", K.n(7, 5), w="Head", flat=.7, up=(0, 1, 0)))
        lip = HEAD + (0, -.050, .100)
        ps += [K.tube([lip, lip + (q * .048, -.020, -.006)], [.012, .003], "lionfur", 5, w="Head") for q in (-1, 1)]
    hat = (0, .040, -.006)
    ps += M.helm([(.001, .130), (.070, .120), (.110, .085), (.122, .030), (.123, .012)], "dark", 1.12, hat, caps=(False, False))
    ps += M.helm([(.122, .024), (.150, .004), (.146, -.006), (.116, .010)], "dark", 1.10, hat, caps=(False, False))
    ps += M.arch("steel", .125, .141, .068, .016, 0, 2 * np.pi - 1e-3, n=18)
    for q in (-1, 1):  # the handles of the pot
        ring = [HEAD + (q * (.130 + .052 * np.sin(a)), .060 - .022 * (1 - np.cos(a)), .045 * np.cos(a)) for a in np.linspace(0, np.pi, K.n(7, 5, 3))]
        ps.append(free(keep(K.tube(ring, .010, "steel", K.n(5, 4, 3), w="Head")), .6))
    ps += hang([(1.02, 1.0, .19), (.82, 1.15, .215), (.62, 1.3, .22)], -.11, .11, 0, "quilt", 1, 4, tear=.04, hem=None)  # the apron
    if K.lod < 2:
        ps += M.patch("leather", -.095, -.020, .78, .90, .10, 1, 3, 3) + M.patch("leather", .020, .095, .78, .90, .10, 1, 3, 3)
    return ps + pack_on_back()


def eye_middle(pieces):
    """Where her eyes are: the eyeballs are the smaller of the two meshes of her face."""
    v = min(pieces, key=lambda p: len(p["v"]))["v"]
    v = v[v[:, 0] > 0]
    return float(v[:, 0].mean()), float(v[:, 1].mean()), float(v[:, 2].max())


def woman_head():
    """The head of the female base body, painted as she is (cell "wface")."""
    w = human2.women()
    lo, hi = atlas.remap(np.array([[0.0, 0.0], [1.0, 1.0]]), "own3")
    uv_all = (w["head"]["uv"] - lo) / (hi - lo)
    a, b = uv_all.reshape(-1, 2).min(0), uv_all.reshape(-1, 2).max(0)
    q = U.decimate(dict(w["head"]), (900, 320, 90)[K.lod])
    st = (((q["uv"] - lo) / (hi - lo)) - a) / (b - a)
    return [{**q, "uv": K.fit_uv("wface", st), "part": "head", "lift": .9}] + eyes(K, q["v"], q["f"], at=eye_middle(w["face"]))


def shins(ps, knee=.55, fall=.18):
    """A long skirt bends at the knee: below it the cloth goes from the thighs to the shins (else it sits as a shelf)."""
    for p in ps:
        t = np.clip((knee - p["v"][:, 1]) / fall, 0, 1)
        w = p["w"].copy()
        for s in "lr":
            move_ = w[:, IDX["thigh_" + s]] * t
            w[:, IDX["thigh_" + s]] -= move_
            w[:, IDX["calf_" + s]] += move_
        p["w"] = w
    return ps


def u16():
    """Peasant woman: white wimple, blue dress, white apron, a sickle and keys at the belt, a basket of bread."""
    ps = woman_head() + both(M.boot, "leather", .34) + both(M.legging, "dark", .26, .99, .004)
    ps += both(M.sleeve, "wool", .14, .46, .012) + both(M.sleeve, "linen", .46, .69, .014) + both(M.hands, "skin")
    ps += M.torso("linen", .010, 1.30, 1.50) + M.torso("wool", .018, .95, 1.36)
    ps += shins(skirt(.09, "wool", r0=(.190, .150), r1=(.305, .270), folds=.09, most=.85))
    ps += shins(hang([(1.02, 1.0, .196), (.74, 1.25, .250), (.48, 1.4, .280), (.26, 1.5, .298)], -.13, .13, 0, "linen", 1, 5, most=.88, hem=None))
    ps += M.belt(1.02, .046) + M.patch("linen", -.085, .085, 1.04, 1.24, .028, 1, 4, 4)
    ps += collar("linen", 1.42, 1.57, .02)
    o = (0, .004, -.012)
    ps += M.helm([(.001, .138), (.060, .128), (.100, .098), (.116, .058), (.116, .046)], "linen", 1.14, o, caps=(False, False))
    ps += M.helm([(.116, .056), (.122, -.01), (.112, -.085), (.098, -.14), (.150, -.19), (.185, -.235)], "linen", 1.05, (0, .004, -.020), arc=(.95, 2 * np.pi - .95), caps=(False, False))
    ps += M.helm([(.096, -.095), (.072, -.135), (.085, -.175)], "linen", 1.12, o, caps=(False, False))
    if K.lod < 2:
        for x in (-.09, -.06):
            ps += [K.tube([(x, 1.02, .20), (x - .006, .90, .225)], .004, "gold", 4, w="pelvis"), K.ball((x - .008, .875, .228), .014, .020, .006, "gold", 6, 3, w="pelvis")]
    face_ = [HEAD + (x, y, z) for x, y, z in ((.001, .118, .104), (.062, .092, .098), (.088, .030, .092), (.082, -.052, .092), (.048, -.100, .096), (0, -.114, .098),
                                              (-.048, -.100, .096), (-.082, -.052, .092), (-.088, .030, .092), (-.062, .092, .098), (.001, .118, .104))]
    if K.lod < 2:
        ps.append(free(keep(K.tube(face_, .016, "linen", K.n(6, 4, 3), w="Head", caps=(False, False))), .75))  # the scarf round her face
    grip = [S_GR(p) for p in ((0, -.09, 0), (0, .10, 0))]
    hook = [S_GR((.155 * (1 - np.cos(t)), .10 + .155 * np.sin(t), 0)) for t in np.linspace(0, 4.0, K.n(10, 7, 4))]
    ps.append(free(keep(merge([K.tube(grip, .020, "leather", K.n(6, 4, 3), w="hand_r"), K.tube(hook, np.linspace(.026, .002, len(hook)), "steel", 4, w="hand_r", flat=.35, up=unit(S_GR((0, 0, 1)) - S_GR((0, 0, 0))))])), .75))
    at = np.array((.315, 1.00, .10))
    basket = [K.revolve([(.135, .06), (.128, -.02), (.095, -.085), (.03, -.095)], at, "leather", K.n(14, 9, 6), rz=.85, w="pelvis", caps=(False, True))]
    basket += [K.revolve([(.146, .075), (.146, .045)], at, "leather", K.n(14, 9, 6), rz=.85, w="pelvis", caps=(False, False))]
    basket += [K.ball(at + d, .062, .052, .056, "lionfur", K.n(8, 6, 4), K.n(5, 4, 3), w="pelvis") for d in ((-.055, .075, .02), (.055, .072, .03), (0, .082, -.045), (.005, .122, .01))[:K.n(4, 3, 2)]]
    basket.append(K.tube([at + (-.135, .06, 0), at + (-.09, .19, 0), at + (0, .235, 0), at + (.09, .19, 0), at + (.135, .06, 0)], .014, "leather", 5, w="pelvis"))
    ps.append(free(keep(merge(basket)), .75))
    return ps


def u11():
    """War elephant: see kit/human_elephant.py."""
    return human_elephant.dressed(K, human2.GIANT_, lambda lod: human2.soft(U.swordsman()[:-1]))


UNITS_ = (("H-U01", "Swordsman", u01), ("H-U02", "Legionary", u02), ("H-U03", "Archer", u03), ("H-U04", "Crossbowman", u04), ("H-U05", "Knight", u05), ("H-U06", "Heavy Knight", u06), ("H-U07", "Paladin", u07),
          ("H-U08", "Horseman", u08), ("H-U12", "King", u12), ("H-U13", "Captain", u13), ("H-U13r", "Captain on his horse", u13r), ("H-U17", "Pikeman", u17_full),
          ("H-U11", "War Elephant", u11), ("H-U09", "Fire Mage", u09), ("H-U10", "Ice Mage", u10), ("H-U14", "Angel Knight", u14), ("H-U15", "Peasant", u15), ("H-U16", "Peasant Woman", u16))


def maker(fn):
    def make(lod):
        K.lod, K.count = lod, 0
        ps = fn()
        if lod == 2:  # far away: small things are not seen
            seen = lambda p: "keep" in p or "part" in p or np.ptp(p["v"], axis=0).max() > (.15 if p["v"][:, 1].mean() > 1.58 else .28)  # a head stays
            ps = [p for p in ps if isinstance(p, tuple) or seen(p)]
        return ps
    return make


if __name__ == "__main__":
    with open(U.OUT + "/meta.json") as f:
        OLD = __import__("json").load(f)["units"]

    SOURCE = "Quaternius (CC0) body and animations; clothes and armour generated (assets_src/units/kit), picture from two sheets made with Gemini"
    BUDGETS = {"H-U08": (9000, 2200, 750), "H-U14": (9000, 2200, 750), "H-U12": heroes.HERO, "H-U13": (7200, 1900, 640), "H-U13r": (9000, 2700, 900)}

    def entry(uid):
        name, fn = next((n, f) for i, n, f in UNITS_ if i == uid)
        budget = BUDGETS.get(uid, (9000, 2000, 440))
        if uid == "H-U11":
            make = lambda lod: (setattr(K, "lod", lod), setattr(K, "count", 0), u11())[2]
            return dict(name=name, beast=human2.GIANT_, make=make, states=human2.GIANT, budget=(14000, 4000, 1200), extra=human2.GIANT_.extra() | {"kit": True}, pack=beast_pack.pack, source=SOURCE)
        if uid == "H-U14":
            return dict(name=name, beast=human2.ANGEL, make=lambda lod: (setattr(K, "lod", lod), setattr(K, "count", 0), angel())[2], states=human2.FLYER, budget=budget, extra={"kit": True}, source=SOURCE)
        if uid in ("H-U08", "H-U13r"):  # on the horse
            man = rider if uid == "H-U08" else u13r
            e = dict(name=name, beast=HORSE, make=mounted(man), states=HORSE_STATES, budget=budget, extra={"kit": True}, source="Horse by Lyndon (CC0), adapted. " + SOURCE)
            return e | ({"arms": maker(rider)} if uid == "H-U08" else {})
        states = [s.split("_", 1)[1] for s in OLD[uid]["states"][:6]]  # the same movements as before
        work = {"work": human2.WORK} if "work" in OLD[uid] else {}
        return dict(name=name, make=maker(fn), states=states, budget=budget, extra={"kit": True}, source=SOURCE) | work
    build.run("Human", human2.RIG, *stubs.add("H", [i for i, *_ in UNITS_], entry, maker, UNITS_))
