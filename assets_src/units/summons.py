"""Summoners and their summons (U19..U21 of each people) on the kit. No cell on kit_shade.png (so the cells of the other units stay
where they are): scripts/summon_units.sh [ids]. The wolf and the spider have their own movements on the bones of a man, see Animal."""
import copy, json, os, sys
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
from kit.core import merge, unit, draped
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


# --- shapes of the three drawings (worktrees.local/tmp/r15/models/draw_*.jpg): jagged mantles and hems, one calm mark ------------
def jagged(y1, y0, r0, r1, tear, seed, n, ts, z):
    """Rings from (y1, r0) down to (y0, r1) whose last one is torn into points. Radii are (x, z)."""
    rng = np.random.default_rng(seed)
    a = np.arange(n) * 2 * np.pi / n
    rows = []
    for t in ts:
        rx, rz = (r0[k] + (r1[k] - r0[k]) * t ** .7 for k in (0, 1))
        wave = 1 + .06 * t * np.where(np.arange(n) % 2, 1, -1)
        y = np.full(n, y1 + (y0 - y1) * t)
        if t == 1:
            y = y - tear * np.where(np.arange(n) % 2, rng.uniform(.6, 1.3, n), rng.uniform(-.3, 0, n))
        rows.append(np.stack([np.sin(a) * rx * wave, y, np.cos(a) * rz * wave - .025], 1))
    return rows


def hem(y0, mat, r1, tear=.08, seed=3, y1=1.03, r0=(.168, .135), most=.8):
    """A long torn robe or a short loincloth that the legs carry along."""
    p = K.grid(jagged(y1, y0, r0, r1, tear, seed, K.n(22, 14, 8), K.n((0, .3, .65, 1), (0, .5, 1), (0, 1)), .0), mat, smooth=40)
    return [keep(draped(p, y0, 1.0, most))]


def mantle(mat, y0, r, y1=1.55, tear=.06, seed=4):
    """A torn mantle round the neck and over the shoulders: the mark of a summoner from afar."""
    rows = jagged(y1, y0, (.075, .075), r, tear, seed, K.n(22, 14, 8), K.n((0, .35, .7, 1), (0, .5, 1), (0, 1)), .0)
    p = K.grid(rows, mat, w=K.weights(np.concatenate(rows), "spine_03"), smooth=30)
    return [keep(merge([p, {**p, "v": p["v"] - (0, .006, 0), "f": p["f"][:, ::-1], "uv": p["uv"][:, ::-1]}]))]


def diamond(c, long, wide, mat, w, lean=0.0, k=.55):
    """A small four-sided glint: the point of a sun, a leaf, a crystal."""
    c, d = np.asarray(c, float), np.array((np.sin(lean), np.cos(lean), 0)) * long / 2
    return keep(lit(K.tube([c - d, c, c + d], [.001, wide, .001], mat, 4, w=w, flat=.45, caps=(False, False)), k))


def sun(c, r, w="Head"):
    return [diamond(c, r * 2, r * .42, "fire", w, a) for a in ((0, np.pi / 2) if K.lod < 2 else (0,))]


def leaf(c, long, w="spine_03"):
    return [diamond(c, long, long * .27, "teal", w, .5)]


def gnarled(y0, y1, mat, r=.022):
    """A crooked staff of wood."""
    ys = np.linspace(y0, y1, K.n(7, 5, 3))
    return rod([(.018 * np.sin(y * 7.3), y, .008 * np.cos(y * 5.1)) for y in ys], list(np.linspace(r * .8, r * 1.25, len(ys))), mat, 6)


# --- humans: the hooded priest and his gaunt zealots ------------------------------------------------------------------------------
def h19():
    ps = M.face() + both(M.boot, "leather", .30) + both(M.legging, "dark", .26, .99, .006) + both(M.hands, "skin")
    for s, q in R.SIDES:
        ps += M.sleeve(s, "feather", .14, .66, .022) + M.sleeve(s, "feather", .48, .68, 0, rows=[(.48, .030), (.60, .052), (.68, .072)])
    ps += M.torso("feather", .028) + hem(.13, "feather", (.285, .255), .09, 5)
    ps.append(hung(.34, "wool", -.045, .045, .205))  # the stole in the side's colour
    ps += mantle("dark", 1.30, (.29, .20), 1.56, .08, 7) + M.belt(1.02, .052, "leather")
    ps += [satchel(q * .20, .92, .12, (.055, .08, .06)) for q in (-1, 1)]
    ps += M.helm([(.001, .245), (.050, .205), (.108, .140), (.145, .040), (.142, -.05), (.128, -.12), (.175, -.20)], "feather", 1.14, (0, .008, -.020), arc=(.80, 2 * np.pi - .80), caps=(False, False))
    ps += sun((0, 1.20, .215), .040, "spine_02")
    st = [gnarled(-.84, .90, "leather")]
    st += [keep(rod([(0, .86, 0), (q * .085, .98, 0), (q * .070, 1.11, 0), (q * .030, 1.17, 0)], [.024, .018, .012, .003], "leather", 5)) for q in (-1, 1)]
    st.append(diamond((0, 1.02, 0), .17, .046, "fire", "hand_r", 0, .5))
    return ps + [weapon(merge(st))]


def zealot(seed):
    """The summoned: bald, gaunt and barefoot in a torn vest and loincloth, a small sun burning on the brow."""
    ps = M.face() + both(M.legging, "skin", .08, .99, .0) + both(M.sleeve, "skin", .14, .70, .0) + both(M.hands, "skin")
    for s, q in R.SIDES:
        ps += M.legging(s, "dark", .09, .17, .012) + M.sleeve(s, "dark", .60, .68, .010)
    ps += M.torso("skin", .006) + M.torso("leather", .020, 1.13, 1.48) + M.strap(1, .030)
    ps += hem(.64, "quilt", (.215, .185), .09, seed, 1.04, (.165, .13), .85) + M.belt(1.02, .040, "wool", .045, buckle=None)
    ps += sun(HEAD + (0, .070, .142), .046)
    return ps


def h20():
    st = [keep(rod([(0, -.20, 0), (.010, .22, 0), (0, .50, .01), (0, .74, 0)], [.022, .028, .048, .062], "leather", 7))]
    st += [rod([(0, y, 0), (np.sin(a) * .115, y + .05, np.cos(a) * .115)], [.022, .002], "leather", 4) for y, a in ((.55, .3), (.62, 2.4), (.68, 4.4))]
    return zealot(21) + [weapon(merge(st))]


def h21():
    ps = zealot(31)
    ps.append(keep(orb((.80, 1.43, .03), .070, "stone", "hand_l", 6)))  # the next stone, in the other hand
    return ps + [weapon(orb((0, .015, .015), .075, "stone", "hand_r", 6))]


# --- elves: the antlered beast druid and the gnome -----------------------------------------------------------------------------
def elf_head():
    return R.bare_head(K.lod, False, True) + R.eyes(K, R.HE["v"], R.HE["f"], iris="leather", brow="wood", white="white")


def e19():
    ps = elf_head() + E.neck("skin")
    ps += E.torso("cloth_g", .030) + hem(.20, "cloth_g", (.265, .24), .11, 9) + hem(.52, "wood", (.215, .185), .06, 11)
    for s, q in R.SIDES:
        ps += E.legging(s, "wood", .08, .60, .010) + E.foot_shell(s, "leather", .014, .05) + E.leather_boot(s, .42, "leather", .022)
        ps += E.sleeve(s, "cloth_g", .14, .66, .018) + E.sleeve(s, "leather", .50, .69, .026) + E.hands(s, "skin")
    ps += E.belt(1.03, .050, "leather", .07, "bronze") + [satchel(.21, .92, .09, (.06, .08, .07))]
    ps.append(hung(.55, "cloth_b", -.050, .050, .200))  # the sash of the side
    ps += mantle("fur", 1.33, (.31, .20), 1.56, .08, 13)
    ps += E.cloak("cloth_g", "leather", .40, hem=None, top=(.19, -.18), wide=.32, back=-.31, tear=.10, y1=1.48)
    ps += E.helm([(.001, .140), (.070, .128), (.118, .075), (.128, .000), (.118, -.10), (.135, -.22)], "wood", 1.08, (0, .006, -.022), arc=(1.05, 2 * np.pi - 1.05), caps=(False, False))  # long brown hair
    for q in (-1, 1):  # antlers
        a = HEAD + (q * .070, .115, .01)
        m, t = a + (q * .12, .13, -.01), a + (q * .13, .31, .02)
        ps.append(keep(rod([a, m, t], [.026, .019, .004], "bone", 5, "Head")))
        ps.append(keep(rod([m, m + (q * .15, .07, .02)], [.016, .003], "bone", 4, "Head")))
        ps.append(keep(rod([(a + m) / 2, (a + m) / 2 + (-q * .01, .13, .06)], [.013, .002], "bone", 4, "Head")))
    ps += leaf((.045, 1.35, .215), .15)
    st = [gnarled(-.82, .80, "wood", .024)]
    st += [keep(rod(path, [.028, .018, .004], "wood", 5)) for path in (((0, .76, 0), (-.10, .94, 0), (-.09, 1.14, 0)), ((0, .78, 0), (.07, .98, 0), (.15, 1.10, 0)), ((-.09, .96, 0), (-.17, 1.02, 0), (-.20, 1.12, 0)))]
    st.append(diamond((0, .92, 0), .12, .036, "teal", "hand_r", .5, .6))
    return ps + [weapon(merge(st))]


def e21():
    ps = elf_head()
    ps.append(keep(K.tube([HEAD + p for p in ((0, -.045, .095), (0, -.12, .135), (0, -.23, .150), (0, -.34, .135))], [.072, .105, .070, .006], "leather", K.n(8, 6, 4), w="Head", flat=.55, smooth=20)))  # the beard
    ps += E.torso("cloth_g", .034) + E.belt(1.02, .055, "leather", .075, "bronze") + hem(.68, "cloth_g", (.225, .195), .09, 3, 1.04)
    for s, q in R.SIDES:
        ps += E.legging(s, "wood", .20, .99, .016) + E.leather_boot(s, .40, "leather", .032)
        ps += E.sleeve(s, "cloth_g", .14, .60, .024) + E.hands(s, "skin") + E.cuff(s, "leather", .030, .62)
    ps += mantle("cloth_g", 1.34, (.28, .19), 1.55, .06, 17) + E.strap(1, .036, "cloth_b", .050)
    ps += E.helm([(.148, .030), (.135, .085), (.090, .140)], "cloth_g", 1.08, (0, .020, -.012), caps=(False, False))  # the hood with its point
    ps.append(keep(rod([HEAD + p for p in ((0, .155, -.015), (0, .27, -.05), (0, .33, -.13), (0, .32, -.20))], [.100, .055, .025, .004], "cloth_g", 8, "Head")))
    ps += E.helm([(.152, .030), (.148, -.07), (.175, -.17)], "cloth_g", 1.08, (0, .010, -.022), arc=(1.05, 2 * np.pi - 1.05), caps=(False, False))
    ps += leaf((0, 1.27, .200), .17)
    return ps + [weapon(orb((0, .015, .02), .085, "stone", "hand_r", 6))]


# --- the dead: the necromancer and his bone thrower ---------------------------------------------------------------------------
def n19():
    P = R.P
    ps = P.skeleton(glow=False, head=False, thighs="", shins="lr", feet="lr", upper="", chest=False)
    ps += P.part(P.skull(k=1.12))
    ps += M.torso("cloth_d", 0, rows=[(.98, .028), (1.15, .024), (1.33, .038), (1.45, .040), (1.51, .014)])
    for s, _ in R.SIDES:
        ps += M.sleeve(s, "rag", .12, .68, 0, rows=[(.12, .024), (.3, .028), (.5, .040), (.68, .082)])
    ps += hem(.14, "rag", (.30, .265), .15, 221) + hem(.55, "cloth_d", (.235, .205), .14, 222)
    ps += [K.tube([(q * .012, y, .178), (q * .060, y - .012, .172), (q * .092, y - .050, .150)], [.011, .010, .006], "bone", 4, w="spine_03") for y in (1.33, 1.27, 1.21) for q in (-1, 1) if K.lod < 2]  # the ribs in the open robe
    ps += M.belt(1.02, .045, "leather", .06, "iron") + mantle("cloth_d", 1.33, (.32, .21), 1.56, .12, 223)
    ps += [keep(rod([(x, .99, z), (x * 1.04, .76, z + .03)], [.020, .024], "bone", 5, "pelvis")) for x, z in ((-.13, .150), (.11, .160))]  # bones at the belt
    ps += P.cloak("cloth_d", "rag", .24, top=.23, wide=.38, z0=-.22, z1=-.38, tear=.22, seed=224, y1=1.46)
    ps += M.helm([(.001, .215), (.060, .185), (.138, .100), (.157, -.01), (.145, -.11), (.185, -.20)], "rag", 1.14, (0, .008, -.024), arc=(.82, 2 * np.pi - .82), caps=(False, False))
    ps.append(diamond((0, 1.10, .200), .11, .030, "glow", "spine_02"))
    st = [gnarled(-.82, .84, "wood", .021)]
    st.append(keep(K.ball((0, .93, 0), .092, .100, .095, "bone", K.n(10, 8, 6), K.n(6, 5, 3), w="hand_r")))
    st.append(K.ball((0, .855, .050), .050, .042, .045, "bone_d", K.n(8, 6, 4), 4, w="hand_r"))
    st += [P.orb((q * .036, .945, .086), .027, "hand_r", 6) for q in (-1, 1)]
    st += [keep(rod([(q * .06, .99, 0), (q * .17, 1.07, 0), (q * .23, .99, 0), (q * .20, .89, 0), (q * .135, .90, 0)], [.040, .032, .024, .015, .004], "bone_d", 5)) for q in (-1, 1)]  # ram horns
    return ps + [weapon(merge(st))]


def n21():
    P = R.P
    ps = P.skeleton(glow=False) + hem(.66, "rag", (.20, .17), .13, 31, 1.03, (.155, .12), .85) + P.cord(1.0, .17, .135)
    ps += mantle("cloth_d", 1.36, (.27, .17), 1.53, .10, 41)
    ps += M.strap(-1, .034) + M.belt(1.02, .030, "cloth_t", .045, buckle=None)
    ps.append(keep(rod([(-.10, 1.12, -.16), (.13, 1.52, -.17)], [.045, .060], "leather", 6, "spine_03")))  # the quiver of bones
    for x, y in ((.10, 1.66), (.17, 1.63), (.21, 1.56)):
        ps.append(keep(rod([(.11, 1.47, -.17), (x, y, -.17)], [.012, .022], "bone", 5, "spine_03")))
    for x, y, z, w in ((0, 1.30, .085, "spine_03"), (.11, .36, .045, "calf_l"), (-.11, .36, .045, "calf_r"), (.58, 1.45, .025, "lowerarm_l"), (-.58, 1.45, .025, "lowerarm_r")):
        ps.append(diamond((x, y, z), .15, .024, "glow", w))  # the pale marks of the one who raised it
    dart = [rod([(0, -.14, 0), (0, .24, 0)], [.022, .018], "bone", 6), orb((0, -.14, 0), .034, "bone", "hand_r", 6), keep(rod([(0, .22, 0), (0, .29, 0), (0, .46, 0)], [.018, .042, .002], "bone_d", 4))]
    return ps + [weapon(merge(dart))]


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
    ps.append(body([(0, .66, -.50), (0, .69, -.36), (0, .69, -.10), (0, .65, .18), (0, .69, .36), (0, .70, .46)], [.06, .135, .105, .185, .165, .09], "coat_d"))
    ps.append(body([(0, .76, -.40), (0, .76, -.05), (0, .82, .30), (0, .80, .42)], [.04, .09, .12, .05], "fur"))
    neck = [(0, .72, .38), (0, .84, .52), (0, .91, .60)]
    ps.append(K.tube(neck, [.15, .115, .095], "coat_d", ring, w="Head", up=(0, 1, 0)))
    ps.append(K.ball((0, .94, .62), .115, .105, .12, "coat_d", K.n(12, 8, 6), K.n(7, 5, 4), w="Head"))
    ps.append(K.tube([(0, .93, .68), (0, .90, .78), (0, .895, .87)], [.078, .050, .034], "fur", K.n(8, 6, 4), w="Head", up=(0, 1, 0)))
    ps.append(K.tube([(0, .865, .66), (0, .845, .76), (0, .85, .83)], [.048, .032, .018], "coat_d", K.n(7, 5, 3), w="Head", up=(0, 1, 0)))
    ps.append(K.ball((0, .905, .885), .026, .022, .022, "black", 6, 3, w="Head"))
    hackles = [((0, .76, .30), (0, .99, .20), "pelvis"), ((0, .76, .08), (0, .95, -.05), "pelvis"), ((0, .76, -.14), (0, .90, -.27), "pelvis"),
               ((0, .88, .52), (0, 1.07, .42), "Head")] + [((q * .10, .76, .40), (q * .25, .83, .24), "Head") for q in (-1, 1)]
    ps += [keep(K.tube([a, b], [.052, .002], "fur", K.n(5, 4, 3), w=w, flat=.5, smooth=10, caps=(False, False))) for a, b, w in hackles]
    for q in (-1, 1):  # the leaf of the druid on the flank and shoulder
        ps.append(keep(lit(K.tube([(q * .190, .60, .12), (q * .200, .70, .20), (q * .165, .81, .29)], [.002, .045, .002], "teal", 4, w="pelvis", flat=.4, caps=(False, False)), .55)))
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
    ps = [K.ball((0, .42, .10), .17, .13, .22, "bone_d", K.n(10, 7, 5), K.n(6, 4, 3), w="pelvis")]
    ps.append(K.ball((0, .48, -.35), .21, .17, .33, "black", K.n(10, 8, 6), K.n(6, 5, 3), w="spine_01"))  # the dark hollow under the ribs
    for z, r, y in ((-.14, .22, .48), (-.30, .27, .50), (-.47, .25, .50), (-.62, .17, .48))[::K.n(1, 1, 2)]:
        ps.append(keep(K.tube([(np.sin(a) * r, y - .08 + np.cos(a) * r * .95, z) for a in np.linspace(-2.1, 2.1, K.n(7, 5, 3))], K.n([.008, .022, .028, .032, .028, .022, .008], [.008, .026, .032, .026, .008], [.012, .034, .012]), "bone", K.n(5, 4, 3), w="spine_01", caps=(False, False))))
        ps.append(K.tube([(0, y - .08 + r * .9, z), (0, y + r * .95, z - .06)], [.030, .002], "bone", K.n(5, 4, 3), w="spine_01", caps=(False, False)))
    ps.append(K.tube([(0, .46, -.02), (0, .48, -.10)], [.11, .12], "cloth_t", K.n(8, 6, 5), w="spine_01", up=(0, 1, 0), caps=(False, False)))  # a rag of the side's colour
    ps.append(keep(K.ball((0, .46, .34), .135, .115, .125, "bone", K.n(10, 7, 5), K.n(6, 4, 3), w="pelvis")))  # a little skull
    ps.append(keep(lit(K.tube([(0, .69, -.22), (0, .735, -.37), (0, .70, -.52)], [.002, .040, .002], "glow", 4, w="spine_01", flat=.45, caps=(False, False)), .55)))
    for q in (-1, 1):
        ps.append(K.tube([(q * .055, .42, .42), (q * .075, .31, .50), (q * .030, .20, .48)], [.036, .024, .002], "bone_d", K.n(5, 4, 3), w="pelvis"))
        for x, y, r in ((.048, .495, .032), (.100, .462, .018)):
            if K.lod < 2 or r > .02:
                ps.append(R.P.orb((q * x, y, .462 - x * .35), r, "pelvis", 5))
    for upper, lower, side, i in SPIDER_LEGS:
        a, b, c, d = spider_joints(side, i)
        n = K.n(5, 4, 3)
        ps.append(K.tube([a - d * .03, (a + b) / 2 + (0, .03, 0), b], [.045, .026, .040], "bone", n, w=upper, smooth=10))
        ps.append(K.tube([b, (b + c) / 2 + d * .09 + (0, .03, 0), c], [.036, .022, .004], "bone", n, w=lower, smooth=10))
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


GAUNT = copy.copy(FORMS["H-U15"])  # the summoned zealot: the peasant's bones, thin and bent
GAUNT.__dict__.pop("p0", None)
GAUNT.s = GAUNT.s.copy()
for bones, k in ((("spine_01", "spine_02"), (.82, 1, .80)), (("spine_03",), (.90, 1, .86)), (("upperarm_l", "lowerarm_l", "upperarm_r", "lowerarm_r"), (1, .82, .82)),
                 (("thigh_l", "calf_l", "thigh_r", "calf_r"), (.82, 1, .82))):
    for bone in bones:
        GAUNT.s[IDX[bone]] *= k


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
                FORMS[uid] = GAUNT if uid in ("H-U20", "H-U21") else FORMS[like]
            states = STAFF if uid[2:] == "U19" else STICK if uid == "H-U20" else THROW
            budget = (7000, 1900, 460) if uid[2:] == "U19" else (2500, 1100, 420)
            return dict(name=name, make=maker(fn), states=states, budget=budget, extra={"kit": True}, source=SOURCE, pack=lambda made, lod: U.pack(made))
        build.run(RACE.title(), RIG, list(MEN), entry)
