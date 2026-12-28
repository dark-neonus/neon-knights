"""Summoners and their summons (U19..U21 of each people) on the kit. No cell on kit_shade.png (so the cells of the other units stay
where they are): scripts/summon_units.sh [ids]. The wolf and the spider have their own movements on the bones of a man, see Animal."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import importlib
import common
from common import FORMS, U, S, IDX, BONES, keep, write_unit
forms = sys.modules[type(FORMS["H-U09"]).__module__]
from kit import build, bake

UIDS = [a for a in sys.argv[sys.argv.index("--") + 3:] if a != "join"]
RACE = {"H": "human", "E": "elf", "N": "necropolis"}[UIDS[0][0]]
R = importlib.import_module("kit_" + RACE)  # the builder of the people: its kit, parts and rig
from kit.core import merge, unit
from more import lit
K = R.K
M = getattr(R, "M", None) or R.E
RIG = R.RIG if hasattr(R, "RIG") else getattr(R, "human2", None).RIG if hasattr(R, "human2") else R.necropolis2.RIG
HEAD = R.HEAD



def weapon(p):
    return {**keep(S.place(p, U.GR, "hand_r")), "free": True}


def both(fn, *a, **k):
    return [p for s, _ in R.SIDES for p in fn(s, *a, **k)]

UP = (0, 1.0, 0)


def rod(path, radii, mat, n=8, w="hand_r", **kw):
    return K.tube(path, radii, mat, K.n(n, max(n - 2, 4), 3), w=w, **kw)


def orb(c, r, mat, w="Head", n=8):
    return K.ball(c, r, r, r, mat, K.n(n, 6, 4), K.n(5, 4, 3), w=w)


def hung(y0, mat, x0, x1, z, front=1, nx=4):
    """A narrow cloth panel from the chest to the hem (stole, apron)."""
    rows = [[(x, y, front * (z + .10 * ((1.45 - y) / 1.3))) for x in np.linspace(x0, x1, nx)] for y in np.linspace(1.45, y0, K.n(7, 4, 3))]
    p = K.cloth(rows if front > 0 else [r[::-1] for r in rows], mat, mat, out=(0, 0, front))
    return R.draped(p, y0, 1.03, .85)


def satchel(x, y, z, size, mat="leather", w="pelvis"):
    return K.ball((x, y, z), size[0], size[1], size[2], mat, K.n(10, 7, 5), K.n(6, 4, 3), w=w)


# --- humans: the priest and his poor believers ------------------------------------------------------------------------------
def h19():
    ps = M.face() + both(M.boot, "leather", .36) + both(M.legging, "dark", .30, .99, .006)
    ps += both(M.sleeve, "linen", .14, .68, .020) + both(M.hands, "skin")
    for s, q in R.SIDES:
        ps += M.sleeve(s, "linen", .50, .68, 0, rows=[(.50, .028), (.60, .044), (.68, .056)])
    ps += M.torso("linen", .026) + R.skirt(.09, "linen", r0=(.172, .14), r1=(.275, .255), folds=.08, most=.85)
    ps += [hung(.30, "red", q * .035, q * .105, .200) for q in (-1, 1)] + [hung(.34, "wool", -.14, .14, .19, -1, 6)]
    ps += M.patch("sun_w", -.045, .045, 1.24, 1.33, .046, 1) + R.collar("wool", 1.40, 1.57, .03) + M.belt(1.03, .050, "leather")
    ps.append(satchel(-.215, .93, .12, (.045, .085, .065)))  # the book at the belt
    ps.append(satchel(-.226, .93, .125, (.040, .068, .050), "wax"))
    o = (0, .045, -.008)  # the mitre
    ps += M.helm([(.001, .275), (.050, .225), (.096, .150), (.116, .075), (.114, .040)], "linen", .80, o, caps=(False, False))
    ps += M.arch("gold", .112, .122, .075, .020, 0, 2 * np.pi - 1e-3, n=14)
    ps += M.helm([(.114, .030), (.122, -.03), (.108, -.10), (.150, -.19)], "wool", 1.08, (0, .004, -.020), arc=(.95, 2 * np.pi - .95), caps=(False, False))
    st = [rod([(0, -.85, 0), (0, .80, 0)], [.020, .022], "leather")]
    a = np.linspace(0, 2 * np.pi, K.n(15, 9, 7))
    st.append(rod(np.stack([np.sin(a) * .11, .95 + np.cos(a) * .11, a * 0], 1), [.018] * len(a), "gold", 6, caps=(False, False)))
    st += [rod([(0, .78, 0), (0, 1.17, 0)], [.016, .012], "gold", 5), rod([(-.17, .95, 0), (.17, .95, 0)], [.012, .012], "gold", 5)]
    st.append(lit(orb((0, .95, 0), .048, "fire", "hand_r"), .7))
    return ps + [weapon(merge(st))]


def poor(seed):
    """The poor folk: sackcloth, a rope for a belt, bare shins, rags on the feet."""
    ps = M.face() + both(M.boot, "leather", .18) + both(M.legging, "skin", .14, .55, .0) + both(M.legging, "dark", .46, .99, .008)
    ps += both(M.sleeve, "quilt", .14, .46, .014) + both(M.sleeve, "skin", .44, .70, .002) + both(M.hands, "skin")
    ps += M.torso("quilt", .022) + R.skirt(.62, "quilt", r1=(.205, .175), folds=.08, tear=.07, seed=seed) + M.belt(1.02, .040, "wax", .03, buckle=None)
    ps.append(rod([(.05, 1.02, .175), (.06, .90, .20), (.05, .80, .21)], [.012, .010, .014], "wax", 5, "pelvis"))
    return ps


def h20():
    ps = poor(21) + R.collar("wool", 1.42, 1.56, .025)
    o = (0, .03, -.006)
    ps += M.helm([(.001, .128), (.075, .112), (.112, .060), (.120, .015)], "leather", 1.12, o, caps=(False, False))
    st = [rod([(0, -.22, 0), (.012, .20, 0), (0, .55, .012), (0, .80, 0)], [.024, .030, .046, .056], "lionfur", 8)]
    st.append(orb((0, .80, 0), .056, "lionfur", "hand_r"))
    return ps + [weapon(merge(st))]


def h21():
    ps = poor(31) + M.strap(1, .040)
    ps.append(satchel(.215, .93, .08, (.085, .12, .11), "leather"))
    ps += [orb((.215 + x, 1.045, .08 + z), .042, "stone", "pelvis") for x, z in ((0, .04), (.01, -.05))]
    o = (0, .005, -.012)
    ps += M.helm([(.001, .136), (.075, .122), (.114, .060), (.122, -.005), (.112, -.09), (.160, -.19)], "wool", 1.08, o, arc=(.95, 2 * np.pi - .95), caps=(False, False))
    return ps + [weapon(orb((0, .015, .015), .062, "stone", "hand_r"))]


# --- elves: the beast druid and the gnome ------------------------------------------------------------------------------------
def e19():
    ps = R.old_face() + R.full_beard() + E.neck("leather")
    ps += R.robe([(1.04, .165, .140), (.75, .195, .172), (.45, .225, .205), (.10, .285, .260)], "coat_d", "band_root") + E.torso("coat", .026)
    for s, q in R.SIDES:
        ps += E.legging(s, "wood", .08, .60, .010) + E.foot_shell(s, "leather", .014, .05)
        ps += E.sleeve(s, "coat", .14, .70, .016) + E.hands(s, "skin") + E.cuff(s, "fur", .034, .62)
    ps += E.belt(1.03, .045, "leather", .06, "bronze") + [satchel(.21, .92, .09, (.06, .08, .07))]
    ps += E.cloak("fur", "leather", .34, hem=None, top=(.21, -.17), wide=.38, back=-.33, tear=.14, y1=1.50)
    for q in (-1, 1):  # the thick fur on the shoulders
        ps.append(K.ball((q * .17, 1.475, -.035), .135, .075, .125, "fur", K.n(10, 7, 5), K.n(6, 4, 3), w="spine_03"))
    ps += E.helm([(.001, .150), (.080, .132), (.128, .070), (.138, -.01), (.128, -.09), (.165, -.20)], "fur", 1.10, (0, .012, -.016), arc=(.90, 2 * np.pi - .90), caps=(False, False))
    for q in (-1, 1):  # antlers of the hood
        a = HEAD + (q * .085, .125, -.02)
        m, t = a + (q * .11, .12, -.02), a + (q * .15, .30, .01)
        ps.append(rod([a, m, t], [.024, .018, .004], "bone", 6, "Head"))
        ps.append(rod([m, m + (q * .14, .04, .03)], [.015, .003], "bone", 5, "Head"))
        ps.append(rod([(m + t) / 2, (m + t) / 2 + (-q * .02, .13, .05)], [.012, .002], "bone", 5, "Head"))
    st = [rod([(0, -.80, 0), (.03, -.30, 0), (-.02, .25, .01), (.01, .66, 0), (.09, .86, 0), (.07, 1.02, 0), (-.03, 1.05, 0)], [.019, .024, .026, .030, .024, .018, .008], "wood", 7)]
    st.append(lit(orb((.005, .925, 0), .058, "glow", "hand_r", 10), .75))
    return ps + [weapon(merge(st))]


def e21():
    ps = R.old_face() + R.full_beard()
    ps += E.torso("coat", .034) + E.belt(1.02, .055, "leather", .075, "bronze")
    ps += E.leaf_skirt(("coat_d",), 1.03, .34, 9, (.19, .165), .17, .22, seed=3)
    for s, q in R.SIDES:
        ps += E.legging(s, "wood", .20, .99, .016) + E.leather_boot(s, .40, "leather", .032)
        ps += E.sleeve(s, "coat_d", .14, .66, .024) + E.hands(s, "skin") + E.cuff(s, "leather", .030, .62)
    o = (0, .035, -.008)  # the tall cap, bent a little back
    ps += E.helm([(.150, .020), (.132, .060), (.098, .140)], "robe_red", 1.05, o, caps=(False, False))
    ps.append(rod([HEAD + p for p in ((0, .160, -.01), (0, .29, -.025), (0, .40, -.07), (0, .46, -.15))], [.105, .062, .030, .004], "robe_red", 10, "Head"))
    ham = [rod([(0, -.12, 0), (0, .30, 0)], [.020, .024], "wood"), rod([(0, .31, -.11), (0, .31, .11)], [.062, .062], "iron", 8), rod([(0, .31, -.03), (0, .31, .03)], [.072, .072], "bronze", 8)]
    return ps + [weapon(merge(ham))]


# --- the dead: the necromancer and his bone thrower ---------------------------------------------------------------------------
def n19():
    P = R.P
    ps = P.skeleton(glow=False, head=False, thighs="", shins="lr", feet="lr", upper="", chest=K.lod < 1)
    ps += P.part(P.skull(k=1.10))
    ps += M.torso("cloth_d", 0, rows=[(.98, .028), (1.15, .024), (1.33, .038), (1.45, .040), (1.51, .014)])
    for s, _ in R.SIDES:
        ps += M.sleeve(s, "cloth_d", .12, .68, 0, rows=[(.12, .022), (.3, .026), (.5, .036), (.68, .062)])
    ps += [P.panel(a0, a1, 1.04, .12, (.17, .15), (.29, .27), "cloth_d", .16, 221 + i, most=.75, folds=.030) for i, (a0, a1) in enumerate(((-.9, .9), (.8, 2.4), (2.3, 3.98), (3.88, 5.5)))]
    ps += M.belt(1.02, .045, "leather", .06, "iron") + P.capelet("rag", 1.34, .27, .12, seed=223, y1=1.55)
    ps += P.cloak("cloth_d", "rag", .24, top=.23, wide=.38, z0=-.22, z1=-.38, tear=.22, seed=224, y1=1.46)
    ps += M.helm([(.001, .175), (.070, .160), (.135, .085), (.148, -.02), (.135, -.10), (.170, -.20)], "cloth_d", 1.12, (0, .005, -.022), arc=(.85, 2 * np.pi - .85), caps=(False, False))
    st = [rod([(0, -.82, 0), (.02, -.2, 0), (-.01, .40, 0), (0, .80, 0)], [.018, .022, .022, .020], "wood", 7)]
    st.append(K.ball((0, .90, 0), .082, .090, .085, "bone", K.n(12, 8, 6), K.n(7, 5, 3), w="hand_r"))
    st.append(K.ball((0, .835, .045), .045, .032, .040, "bone_d", K.n(8, 6, 4), 4, w="hand_r"))
    st += [P.orb((q * .032, .912, .074), .022, "hand_r", 6) for q in (-1, 1)]
    st += [rod([(q * .03, .80, 0), (q * .13, .92, 0), (q * .09, 1.07, 0)], [.018, .012, .002], "iron", 5) for q in (-1, 1)]
    return ps + [weapon(merge(st))]


def n21():
    P = R.P
    ps = P.skeleton(glow=False) + P.rags(.74, seed=31) + P.cord(1.0, .17, .135)
    ps.append(satchel(-.19, .94, .08, (.07, .10, .08), "rag"))

    def bone(a, b, r, w):
        a, b = np.array(a, float), np.array(b, float)
        side = unit(np.cross(b - a, (0, 0, 1))) * r * .8
        return [rod([a, (a + b) / 2, b], [r, r * .65, r], "bone", 6, w)] + [orb(e + side * q, r * 1.2, "bone", w, 6) for e in (a, b) for q in (-1, 1)]
    ps += bone((-.20, 1.00, .06), (-.25, 1.19, .10), .018, "pelvis")
    return ps + [weapon(merge(bone((0, -.13, 0), (0, .24, 0), .026, "hand_r")))]


# --- animals: their own movements on the bones of a man -----------------------------------------------------------------------
def rx(a):
    c, s = np.cos(a), np.sin(a)
    return np.array(((1, 0, 0), (0, c, -s), (0, s, c)))


def ry(a):
    c, s = np.cos(a), np.sin(a)
    return np.array(((c, 0, s), (0, 1, 0), (-s, 0, c)))


def rz(a):
    c, s = np.cos(a), np.sin(a)
    return np.array(((c, -s, 0), (s, c, 0), (0, 0, 1)))


def about(p, r, move=(0, 0, 0)):
    """A turn about a joint, then a move: 4x4."""
    m = np.eye(4)
    m[:3, :3], m[:3, 3] = r, np.asarray(p, float) - r @ np.asarray(p, float) + move
    return m


class Animal(forms.Form):
    """An animal on the bones of a man: the mesh is modelled as it stands, and pose(kind, t) gives each bone it uses the way it has
    moved from there (4x4). The game reads its 16 clips like a horse's."""
    KINDS = (("idle", 48, True), ("run", 18, True), ("bite", 24, False), ("hit", 12, False), ("down", 36, False), ("death", 30, False))
    STATES = ["idle", "run"] + ["bite"] * 4 + ["hit"] * 5 + ["down"] + ["death"] * 4

    def __init__(self, pose):
        super().__init__()
        self.pose = pose

    def mesh(self, d):
        return d

    def clips(self, rig, base, states, more=()):
        made = {}
        for name, frames, loop in self.KINDS:
            m = np.tile(np.eye(4), (frames, len(BONES), 1, 1))
            for i in range(frames):
                skin = np.tile(np.eye(4), (len(BONES), 1, 1))
                for bone, at in self.pose(name, i / (frames if loop else frames - 1)).items():
                    skin[IDX[bone]] = at
                m[i] = skin
            made[name] = m, loop, m @ np.array([self.bind[b] for b in BONES])  # what the game reads, and the bones themselves
        return self.STATES, made


def bell(t, at, wide):
    return float(np.exp(-((t - at) / wide) ** 2))


def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


WOLF_LEGS = {"upperarm_l": ("lowerarm_l", 1, 1), "upperarm_r": ("lowerarm_r", -1, 1), "thigh_l": ("calf_l", 1, -1), "thigh_r": ("calf_r", -1, -1)}  # lower bone, side, front or hind


def wolf_joints(side, front):
    x = side * .13
    if front > 0:
        return np.array((x, .66, .34)), np.array((x, .36, .31)), np.array((x, .04, .36))
    return np.array((x, .66, -.36)), np.array((x, .38, -.47)), np.array((x, .04, -.40))


def wolf():
    ps = []
    ring = K.n(12, 8, 6)
    body = lambda path, radii, mat, **kw: K.tube(path, radii, mat, ring, w="pelvis", up=(0, 1, 0), **kw)
    ps.append(body([(0, .66, -.50), (0, .69, -.36), (0, .66, -.10), (0, .66, .18), (0, .70, .36), (0, .70, .46)], [.07, .16, .145, .19, .17, .09], "coat_d"))
    ps.append(body([(0, .76, -.40), (0, .76, -.05), (0, .82, .30), (0, .80, .42)], [.04, .09, .12, .05], "fur"))
    neck = [(0, .72, .38), (0, .84, .52), (0, .91, .60)]
    ps.append(K.tube(neck, [.15, .115, .095], "coat_d", ring, w="Head", up=(0, 1, 0)))
    ps.append(K.ball((0, .94, .62), .115, .105, .12, "coat_d", K.n(12, 8, 6), K.n(7, 5, 4), w="Head"))
    ps.append(K.tube([(0, .93, .68), (0, .90, .78), (0, .895, .87)], [.078, .050, .034], "fur", K.n(8, 6, 4), w="Head", up=(0, 1, 0)))
    ps.append(K.tube([(0, .865, .66), (0, .845, .76), (0, .85, .83)], [.048, .032, .018], "coat_d", K.n(7, 5, 3), w="Head", up=(0, 1, 0)))
    ps.append(K.ball((0, .905, .885), .026, .022, .022, "black", 6, 3, w="Head"))
    for q in (-1, 1):
        ps.append(K.tube([(q * .065, 1.00, .59), (q * .082, 1.08, .565), (q * .095, 1.15, .55)], [.052, .030, .002], "fur", K.n(6, 4, 3), w="Head", flat=.45))
        if K.lod < 2:
            ps.append(lit(K.ball((q * .058, .965, .722), .017, .013, .012, "glow", 6, 3, w="Head"), .45))
    ps.append(K.tube([(0, .70, .40), (0, .80, .50)], [.168, .140], "cloth_b", ring, w="Head", up=(0, 1, 0), caps=(False, False)))  # a collar of the side's colour
    ps.append(K.tube([(0, .70, -.48), (0, .62, -.66), (0, .50, -.80), (0, .40, -.86)], [.055, .085, .065, .008], "fur", K.n(8, 6, 4), w="spine_01", up=(0, 1, 0)))
    for upper, (lower, side, front) in WOLF_LEGS.items():
        a, b, c = wolf_joints(side, front)
        n = K.n(7, 5, 4)
        ps.append(K.tube([a + (-side * .02, .05, 0), a * .5 + b * .5, b], [.095 if front < 0 else .075, .062, .045], "coat_d", n, w=upper))
        ps.append(K.tube([b, b * .3 + c * .7 + (0, 0, -.02 if front < 0 else 0), c], [.046, .032, .033], "fur", n, w=lower))
        ps.append(K.ball(c + (0, -.005, .035), .045, .036, .072, "fur", K.n(8, 6, 4), 4, w=lower))
    return ps


def wolf_pose(kind, t):
    bob, pitch, roll, shift, nod, turn, tail = 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0
    legs = {u: (0.0, 0.0) for u in WOLF_LEGS}  # swing of the leg, bend of the knee
    s = np.sin(2 * np.pi * t)
    if kind == "idle":
        bob, nod, tail = .008 * s, .05 * np.sin(2 * np.pi * t + 1), .12 * s
    elif kind == "run":  # a bounding gallop: the front pair and the hind pair a third of a stride apart
        for u, (_, side, front) in WOLF_LEGS.items():
            p = 2 * np.pi * (t + (0 if front > 0 else .42) + (.07 if side < 0 else 0))
            legs[u] = (-.72 * np.sin(p), max(0.0, np.cos(p)) * (1.0 if front > 0 else .9))
        bob, pitch, nod, tail = .06 * abs(np.sin(2 * np.pi * t + .6)) - .015, .10 * np.sin(2 * np.pi * t + 2.2), -.06 * s, -.55
    elif kind == "bite":
        rear, snap = bell(t, .22, .13), bell(t, .50, .12)
        shift, nod = -.10 * rear + .34 * snap, .30 * rear - .50 * snap + .35 * bell(t, .62, .08)
        bob, pitch = -.05 * rear + .10 * snap, -.10 * rear - .20 * snap
        for u, (_, side, front) in WOLF_LEGS.items():
            legs[u] = (-.55 * snap + .2 * rear, .9 * snap) if front > 0 else (.45 * snap, .2 * rear)
    elif kind == "hit":
        k = bell(t, .3, .2)
        shift, nod, roll, bob = -.12 * k, .45 * k, .14 * k, -.04 * k
    elif kind in ("down", "death"):
        k = smooth(t / .55) if kind == "death" else smooth(t / .3) - smooth((t - .65) / .35)
        roll, bob, nod, tail = 1.50 * k, -.50 * k, .35 * k, -.3 * k
        for u, (_, side, front) in WOLF_LEGS.items():
            legs[u] = (-.55 * front * k + .15 * side * k, .45 * k)
    hips = np.array((0, .66, 0))
    body = about(hips, rz(roll) @ rx(-pitch), (0, bob, shift))
    out = {"pelvis": body, "Head": body @ about((0, .76, .42), rx(-nod) @ ry(turn)), "spine_01": body @ about((0, .70, -.48), rx(tail) @ ry(.25 * np.sin(4 * np.pi * t) if kind == "idle" else 0))}
    for u, (low, side, front) in WOLF_LEGS.items():
        a, b, _ = wolf_joints(side, front)
        swing, bend = legs[u]
        out[u] = body @ about(a, rx(swing))
        out[low] = out[u] @ about(b, rx(bend if front > 0 else -bend))
    return out


SPIDER_LEGS = (("clavicle_l", "hand_l", 1, 0), ("upperarm_l", "lowerarm_l", 1, 1), ("thigh_l", "calf_l", 1, 2), ("foot_l", "ball_l", 1, 3),
               ("clavicle_r", "hand_r", -1, 0), ("upperarm_r", "lowerarm_r", -1, 1), ("thigh_r", "calf_r", -1, 2), ("foot_r", "ball_r", -1, 3))


def spider_joints(side, i):
    a = (.62, 1.20, 1.90, 2.50)[i]  # the way the leg goes, from straight ahead
    d = np.array((side * np.sin(a), 0, np.cos(a)))
    hip = np.array((side * .14, .40, (.22, .12, .02, -.08)[i]))
    reach = (.70, .64, .64, .74)[i]
    return hip, hip + d * reach * .46 + (0, .38, 0), np.array((hip[0], .02, hip[2])) + d * reach, d


def spider():
    ps = [K.ball((0, .42, .10), .20, .15, .24, "chitin", K.n(12, 8, 6), K.n(7, 5, 4), w="pelvis")]
    ps.append(K.ball((0, .52, -.37), .32, .27, .40, "chitin", K.n(14, 10, 7), K.n(9, 6, 4), w="spine_01"))
    ps.append(K.ball((0, .735, -.40), .14, .085, .22, "bone_d", K.n(8, 6, 4), K.n(5, 4, 3), w="spine_01"))  # the pale mark on its back
    ps.append(K.tube([(0, .46, -.05), (0, .49, -.14)], [.11, .12], "cloth_t", K.n(10, 8, 6), w="spine_01", up=(0, 1, 0), caps=(False, False)))  # a rag of the side's colour
    ps.append(K.ball((0, .42, .33), .12, .10, .11, "chitin", K.n(10, 7, 5), K.n(6, 4, 3), w="pelvis"))
    for q in (-1, 1):
        ps.append(K.tube([(q * .055, .40, .39), (q * .065, .30, .46), (q * .035, .19, .45)], [.040, .028, .002], "black", K.n(6, 4, 3), w="pelvis"))
        for x, y, r in ((.038, .465, .026), (.088, .448, .017)):
            if K.lod < 2 or r > .02:
                ps.append(R.P.orb((q * x, y, .428 - x * .25), r, "pelvis", 6))
    for upper, lower, side, i in SPIDER_LEGS:
        a, b, c, d = spider_joints(side, i)
        n = K.n(6, 4, 3)
        ps.append(K.tube([a - d * .03, (a + b) / 2 + (0, .03, 0), b], [.052, .044, .036], "chitin", n, w=upper))
        ps.append(K.tube([b, (b + c) / 2 + d * .09 + (0, .03, 0), c], [.038, .028, .006], "chitin", n, w=lower))
    return ps


def spider_pose(kind, t):
    bob, pitch, roll, shift, curl = 0.0, 0.0, 0.0, 0.0, 0.0
    legs = {}
    for upper, _, side, i in SPIDER_LEGS:
        lift, sweep = 0.0, 0.0
        if kind == "run":  # four and four
            p = 2 * np.pi * (t + .5 * ((i + (side < 0)) % 2))
            sweep, lift = .34 * np.sin(p), .42 * max(0.0, np.cos(p))
        elif kind == "idle":
            lift = .06 * max(0.0, np.sin(2 * np.pi * (t * 2 + i * .23 + (side < 0) * .5))) ** 4
        elif kind == "bite" and i == 0:
            lift, sweep = 1.0 * bell(t, .25, .14) - .15 * bell(t, .52, .08), .3 * bell(t, .3, .2)
        legs[upper] = lift, sweep
    s = np.sin(2 * np.pi * t)
    if kind == "idle":
        bob = .012 * s
    elif kind == "run":
        bob = .02 * np.sin(4 * np.pi * t)
    elif kind == "bite":
        rear, snap = bell(t, .25, .14), bell(t, .52, .11)
        pitch, shift, bob = .38 * rear - .22 * snap, -.07 * rear + .30 * snap, .07 * rear - .05 * snap
    elif kind == "hit":
        k = bell(t, .3, .2)
        shift, bob, pitch = -.11 * k, -.06 * k, .18 * k
    elif kind in ("down", "death"):
        k = smooth(t / .55) if kind == "death" else smooth(t / .3) - smooth((t - .65) / .35)
        bob, curl = -.26 * k, k
    body = about((0, .42, 0), rx(-pitch) @ rz(roll), (0, bob, shift))
    out = {"pelvis": body, "spine_01": body @ about((0, .48, -.10), rx(.05 * s + (.25 * bell(t, .25, .15) if kind == "bite" else 0)))}
    for upper, lower, side, i in SPIDER_LEGS:
        a, b, c, d = spider_joints(side, i)
        lift, sweep = legs[upper]
        axis = np.cross(d, UP)  # turning about it lifts the leg
        x, y, z = unit(axis)

        def turn(a_):
            co, si = np.cos(a_), np.sin(a_)
            cross = np.array(((0, -z, y), (z, 0, -x), (-y, x, 0)))
            return co * np.eye(3) + si * cross + (1 - co) * np.outer((x, y, z), (x, y, z))
        # the hips drop with the body; the foot stays on the ground: the thigh takes up what the body moves
        keep_down = 0.0 if curl else -bob / .62
        out[upper] = body @ about(a, ry(sweep * side) @ turn(lift + keep_down + .75 * curl))
        out[lower] = out[upper] @ about(b, turn(-.35 * lift - 2.1 * curl))
    return out


E = M
MEN = {"H-U19": ("Priest", h19, "H-U09"), "H-U20": ("Believer", h20, "H-U15"), "H-U21": ("Stone Thrower", h21, "H-U15"),
       "E-U19": ("Beast Druid", e19, "E-U09"), "E-U21": ("Gnome", e21, None), "N-U19": ("Necromancer", n19, None), "N-U21": ("Bone Thrower", n21, "N-U01")}
ANIMALS = {"E-U20": ("Wolf", wolf, wolf_pose), "N-U20": ("Small Spider", spider, spider_pose)}
STAFF = ["staff_idle", "staff_run", "cast_throw", "cast_sweep", "cast_raise", "cast_slam"]
STICK = ["sword_idle", "run", "attack_slash", "attack_backhand", "attack_overhead", "attack_lunge"]
THROW = ["fist_idle", "fist_run", "cast_throw", "cast_throw", "cast_throw", "cast_throw"]
SOURCE = "Generated (assets_src/units/summons.py); body and movements of the men Quaternius (CC0), adapted"

# A gnome is a man of 1.1 m with a big head; the necromancer stands on his feet (the lich floats).
FORMS["E-U21"] = forms.Form(hips=(.95, .62, .95), belly=(1.05, .62, 1.10), chest=(1.0, .62, 1.0), neck_=.5, head=1.05, arm=(.64, 1.05), leg=(.50, 1.05), foot=.95, shoulder=.85, speed=2.4, swing=.8, sway=.08)
FORMS["N-U19"] = forms.Form(belly=(.88, 1.06, .88), chest=(.95, 1.08, .95), arm=(1.1, .92), hunch=.16, neck=.8, speed=2.3, swing=.62, lean=.08)


def maker(fn):
    def make(lod):
        K.lod, K.count = lod, 0
        ps = fn()
        if lod == 2:  # far away: small things are not seen
            ps = [p for p in ps if isinstance(p, tuple) or "keep" in p or "part" in p or np.ptp(p["v"], axis=0).max() > (.14 if p["v"][:, 1].mean() > 1.58 else .22)]
        return [(flat(p[0]), p[1]) if isinstance(p, tuple) else flat(p) for p in ps]
    return make


def flat(p):
    """Faces without area are dropped."""
    t = p["v"][p["f"]]
    ok = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) > 2e-8
    return p if ok.all() else {**p, "f": p["f"][ok], "uv": p["uv"][ok], "tint": p["tint"][ok]}


if __name__ == "__main__":
    out, cache, what = sys.argv[sys.argv.index("--") + 1:][:3]
    bake.join = lambda *a, **k: None  # no cells of their own: kit_shade.png is left alone
    if what in ANIMALS:
        name, fn, pose = ANIMALS[what]
        FORMS[what] = Animal(pose)
        packs = [U.pack(maker(fn)(lod)) for lod in range(3)]
        own = {}
        rig = RIG
        states = write_unit(out, what, rig, None, Animal.STATES, packs, own)
        meta = {"name": name, "race": RACE.title(), "tris": [len(d["idx"]) // 3 for d in packs], "clips": list(dict.fromkeys(states)), "states": states, "source": "Generated (assets_src/units/summons.py)", "kit": True}
        np.savez(f"{cache}/{what}.part.npz", meta=json.dumps(meta), loops=json.dumps({n: c[1] for n, c in own.items()}), **{"clip_" + n: c[0] for n, c in own.items()})
        print(what, name, meta["tris"], flush=True)
    else:
        def entry(uid):
            name, fn, like = MEN[uid]
            if like:
                FORMS[uid] = FORMS[like]
            states = STAFF if uid[2:] == "U19" else STICK if uid == "H-U20" else THROW
            budget = (7000, 1900, 460) if uid[2:] == "U19" else (2500, 1100, 420)
            return dict(name=name, make=maker(fn), states=states, budget=budget, extra={"kit": True}, source=SOURCE, pack=lambda made, lod: U.pack(made))
        build.run(RACE.title(), RIG, list(MEN), entry)
