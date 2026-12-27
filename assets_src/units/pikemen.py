"""Pikemen (U17) of the three peoples: armour, a shield as tall as the man and a long pike. Only the finest level
is modelled, common.auto_level makes the coarser ones."""
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
from common import *

GR = U.GR
R, HALF = .753, .6  # curve of the shield: radius and half angle, chord .85
TALL = .95  # half height


def bend(x, lift=0.0):
    """Depth of the shield face at x."""
    return np.sqrt(R * R - x * x) - R + lift


def band(q0, q1, y0, y1, nq, ny, mat, lift, tint=0.0, **k):
    """Curved rectangle on the shield, angles q and heights y."""
    rows = [[((R + lift) * np.sin(q), y, (R + lift) * np.cos(q) - R) for q in np.linspace(q0, q1, nq)] for y in np.linspace(y0, y1, ny)]
    return loft(rows, mat, closed=False, tint=tint, smooth=50, **k)


def flat(points, mat, lift=.012, tint=0.0):
    """Thin raised drawing on the shield face."""
    o = np.array(points, float)
    f = np.array(tessellate_polygon([[Vector((x, y, 0)) for x, y in o]]))
    a, b, c = o[f[:, 0]], o[f[:, 1]], o[f[:, 2]]
    turn = (b - a)[:, 0] * (c - a)[:, 1] - (b - a)[:, 1] * (c - a)[:, 0]
    f[turn < 0] = f[turn < 0][:, ::-1]
    v = np.c_[o, bend(o[:, 0], lift)]
    uv = (o - o.min(0)) / np.ptp(o, axis=0).max()
    return S.piece(v, f, uv[f], mat, tint=tint, smooth=30)


def line(points, width, mat, lift=.014):
    """Raised strip along a path on the shield."""
    p = np.array(points, float)
    d = np.gradient(p, axis=0)
    n = np.c_[-d[:, 1], d[:, 0]] / np.linalg.norm(d, axis=1)[:, None]
    w = np.broadcast_to(width, len(p))[:, None] / 2
    return flat(np.vstack([p - n * w, (p + n * w)[::-1]]), mat, lift)


def stud(x, y, r, mat):
    p = S.lathe([(r, 0), (r * .7, r * .6), (0, r * .85)], 7, mat)
    m = aim((x, y, bend(x, .006)), (x / R, 0, 1), (0, -1, 0))
    return S.place(p, m) | {"last": 1}


def near(ps):
    """Fittings that the farthest level does without."""
    return [p | {"last": 1} for p in ps]


def shield(face, tint, rim, extra):
    """Scutum as tall as a man: curved face with straight edges. extra: what is raised on it."""
    q = HALF
    ps = [band(-q, q, -TALL, TALL, 9, 5, face, 0, tint, near=(2, 5), far=(2, 3), double=True)]
    ps += [band(-q, q, y, y + .045, 9, 2, rim, .012, near=(2, 5), far=(2, 3)) for y in (-TALL, TALL - .045)]
    for a in (-q, q - .062):
        ps.append(band(a, a + .062, -TALL, TALL, 2, 3, rim, .013, near=(2, 2), far=(2, 2)))
    return tag(ps, "gear") + tag(extra, "trim")


def lion():
    """Golden lion rampant, facing left."""
    k = 1.3
    at = lambda q: [(x * k, y * k) for x, y in q]
    mane = [(-.02, .09), (.03, .08), (.05, .12), (.10, .13), (.07, .17), (.11, .21), (.06, .22), (.08, .28), (.02, .27), (.0, .32), (-.04, .27), (-.08, .29), (-.08, .24), (-.04, .18), (-.07, .12)]
    head = [(-.07, .27), (-.12, .26), (-.17, .23), (-.16, .21), (-.11, .215), (-.155, .175), (-.13, .165), (-.08, .18), (-.04, .22)]
    chest = [(-.07, .13), (.04, .10), (.07, .02), (.10, -.06), (.05, -.11), (.0, -.07), (-.03, .01), (-.08, .06)]
    ps = [flat(at(mane), "gold", .016), flat(at(head), "gold", .018), flat(at(chest), "gold", .014)]
    for path, w in ((((-.05, .10), (-.12, .11), (-.18, .17)), (.045, .032, .030)), (((-.04, .03), (-.11, .02), (-.18, .045)), (.045, .032, .030)),  # fore paws
                    (((.04, -.07), (-.05, -.13), (-.03, -.21), (-.10, -.25)), (.070, .046, .032, .028)), (((.08, -.07), (.11, -.16), (.06, -.24), (.02, -.30)), (.068, .042, .030, .028)),  # legs
                    (((.09, -.07), (.17, -.08), (.20, .01), (.16, .08), (.15, .15), (.18, .19)), .024)):
        ps.append(line(at(path), w, "gold", .017))
    for x, y in ((-.18, .17), (-.18, .045), (-.10, -.25), (.02, -.30)):
        ps.append(flat(at([(x, y + .022), (x - .042, y + .012), (x - .015, y), (x - .040, y - .022), (x + .01, y - .012)]), "gold", .019))
    ps.append(flat(at([(.18, .17), (.13, .22), (.17, .23), (.19, .28), (.215, .22), (.21, .17)]), "gold", .019))
    return ps


def arms_of_men():
    ps = lion() + [flat([(-.30, TALL - .12), (.30, TALL - .12), (.30, TALL - .14), (-.30, TALL - .14)], "gold")]
    ps += [stud(x, y, .028, "gold") for x in (-.30, .30) for y in (-.72, -.36, .0, .36, .72)] + [stud(0, y, .032, "gold") for y in (-.70, .66)]
    return shield("cloth", 1.0, "gold", ps)


def arms_of_elves():
    ps = [line([(0, -.88), (0, .88)], .022, "gold")]
    for s in (-1, 1):
        ps.append(line([(s * x, y) for x, y in ((.02, -.80), (.20, -.58), (.27, -.30), (.16, -.08), (.05, -.20), (.13, -.34))], .022, "gold"))
        ps.append(line([(s * x, y) for x, y in ((.02, .80), (.20, .60), (.28, .32), (.18, .08), (.06, .20), (.14, .34))], .022, "gold"))
        ps.append(line([(s * x, y) for x, y in ((.02, -.55), (.12, -.20), (.30, .0), (.12, .22), (.02, .56))], .016, "gold"))
        for x, y, a in ((.22, -.66, .9), (.31, -.14, 1.4), (.30, .52, .7), (.10, .70, .2), (.10, -.46, -.6), (.12, .46, 2.6)):
            d, n = np.array([s * np.sin(a), np.cos(a)]), np.array([np.cos(a), -s * np.sin(a)])
            c = np.array([s * x, y])
            ps.append(flat([c - d * .06, c + n * .028, c + d * .07, c - n * .028], "gold"))
    drop = [(0, .17), (.045, .06), (.085, -.02), (.065, -.09), (0, -.12), (-.065, -.09), (-.085, -.02), (-.045, .06)]
    boss = plate(drop, .01, "gold", None, .06)
    boss["v"][:, 2] += .022
    return shield("wood", 0, "gold", ps[:1] + near(ps[1:] + [boss]))


def arms_of_dead():
    ps = []
    for i in range(8):
        a = i * np.pi / 4
        d = np.array([np.sin(a), np.cos(a)])
        n = d[::-1] * [1, -1]
        far = .36 if i % 4 == 0 else .34
        o = [d * r + n * w for r, w in ((.08, .022), (far - .06, .018), (far, .048), (far + .035, .018), (far + .015, 0), (far + .035, -.018), (far, -.048), (far - .06, -.018), (.08, -.022))]
        ps.append(flat(o, "bone", .018 + .001 * i))
    head = [strip(q) for q in necro().skull(1, eyes=False, jaw=True, tris=300)]
    m = np.eye(4)
    m[:3, :3] *= 1.15
    m[:3, 3] = [0, -1.68 * 1.15, -.02]
    ps += [S.place(q, m) for q in head]
    ps += [stud(x, y, .028, "steel") for x in (-.31, .31) for y in (-.82, -.55, .55, .82)]
    for o in ([(-.25, .66), (-.19, .60), (-.21, .56), (-.14, .46), (-.23, .55), (-.22, .59)], [(.22, -.50), (.17, -.62), (.20, -.64), (.12, -.78), (.14, -.63), (.12, -.61)]):
        ps.append(flat(o, "black", .008))  # dents
    return shield("darksteel", 0, "steel", ps)


def pike(wood, head, trim, shape, length=4.2, grip=.24):
    """A pike along +Y, held at the origin. shape: rows of (height above the shaft, half width, half width the other way)."""
    lo, hi = -length * grip, length * (1 - grip) - shape[-1][0]
    ring = lambda y, r: [(r * np.sin(a), y, r * np.cos(a)) for a in np.arange(6) * np.pi / 3]
    ps = [loft([ring(lo, .020), ring((lo + hi) / 2, .020), ring(hi, .017)], wood, near=(2, 4), far=(2, 3), fat=1.35, cap=(True, True), smooth=60)]
    ps.append(loft([[(.014, y, 0), (0, y, a), (-.014, y, 0), (0, y, -a)] for y, a in ((hi + h, w) for h, w in shape)], head, far=(3, 4), fat=1.3, cap=(True, False), smooth=15))
    ps += near([S.lathe([(.022, hi - .14), (.028, hi - .02), (.020, hi + .03)], 7, trim), S.lathe([(0, lo - .05), (.028, lo), (.022, lo + .10)], 7, trim)])
    return ps


def pike_of_men():
    return pike("wood", "steel", "darksteel", ((0, .016), (.05, .060), (.09, .022), (.22, .048), (.52, .002)))


def pike_of_elves():
    ps = pike("wood", "steel", "gold", ((0, .020), (.10, .052), (.24, .062), (.40, .040), (.62, .002)))
    hi = 4.2 * .76 - .62
    return ps + near([line_leaf(s, hi) for s in (-1, 1)])


def line_leaf(s, y):
    return S.place(leaf(.19, .055, "gold", bend=.6, n=3), aim((0, y - .02, 0), (0, .8, s * .8), (0, -.3, s)))


def pike_of_dead():
    ps = pike("wood", "darksteel", "darksteel", ((0, .016), (.08, .026), (.14, .065), (.19, .022), (.34, .040), (.56, .002)))
    hi = 4.2 * .76 - .56
    return ps + near([strip(spike((0, hi + .06, 0), (0, hi - .10, s * .13), .016, "darksteel", "hand_r", 4)) for s in (-1, 1)])


def weapon(ps):
    return S.merge([strip(p) for p in ps])


def shield_piece(ps):
    return S.merge([strip(x[0]) for x in ps])


def gear(rig, uid, arms, spear):
    """Pike in the right fist, shield on the left forearm, upright and facing forward while he stands."""
    clips(rig)

    def stand(joint, turn=.22):
        hand, m = joint("hand_l"), np.eye(4)
        m[:3, :3] = [[np.cos(turn), 0, np.sin(turn)], [0, 1, 0], [-np.sin(turn), 0, np.cos(turn)]]
        m[:3, 3] = (max(hand[0] + .10, .33), TALL + .02, hand[2] + .11)
        return m
    on = held(rig, uid, [p for p, _ in arms], "lowerarm_l", "spear_idle", 0, stand)
    return [x for p in spear for x in tag([S.place(p, GR, "hand_r")], "trim" if p.get("last") else "gear")] + [(p, t) for p, (_, t) in zip(on, arms)]


def clips(rig):
    """His own idle and run: the pike stands upright in the fist, the forearm holds the shield as in idle."""
    hand, fore, fist = IDX["hand_r"], IDX["lowerarm_l"], IDX["hand_l"]
    idle = rig.made["spear_idle"][0][0]
    grip = np.linalg.inv(rig.bind["hand_r"])[:3, :3] @ GR[:3, 1]  # the shaft as the hand sees it
    for name, old, lean in (("pike_idle", "spear_idle", .02), ("pike_run", "spear_run", .30)):
        m, loop = rig.made[old]
        m, up = m.copy(), np.array([0, np.cos(lean), np.sin(lean)])
        for g in m:
            now = norm(g[hand, :3, :3] @ grip)
            g[hand, :3, :3] = rot(norm(np.cross(now, up)), np.arccos(np.clip(now @ up, -1, 1)))[:3, :3] @ g[hand, :3, :3]
            if name == "pike_run":
                was = g[fore].copy()
                g[fore, :3, :3] = idle[fore, :3, :3]
                g[fist] = g[fore] @ np.linalg.inv(was) @ g[fist]
        rig.made[name] = m, loop


def necro():
    import necropolis
    return necropolis


def elves():
    import elf
    return elf


def hoops(torso_, n, mat, width=.062, start=.10, k=5, **kw):
    return [torso_([(start + i * .15, width), (start + i * .15 + .17, width - .012)], n, mat, smooth=30, **kw) for i in range(k)]


# --- men -----------------------------------------------------------------------------------------------------------------
def h_u17(rig):
    t, limb_, skirt = U.torso, U.limb, U.skirt
    ps = [(U.peasant_arms, 300), (U.hands, 420), (U.peasant_legs, 340)] + U.boots("darksteel", .12, "gold")
    head = U.head_set(440) + [(S.rigid(S.helmet("galea", HEAD), "Head"), 999)]
    ps += [t([(-.02, .004), (.98, .004), (1.03, -.004)], 14, "leather", smooth=60)]
    ps += hoops(t, 14, "steel", .066, .10, 3)
    ps += [t([(.52, .070), (.70, .076), (.92, .046), (1.0, .016)], 14, "gold", smooth=40), t([(.50, .078), (.55, .078)], 14, "gold"), t([(.90, .056), (.95, .048)], 14, "gold")]
    ps += [skirt(0.50, 0.98, .06, "cloth", tint=1), t([(.02, .072), (.11, .072)], 14, "leather"), t([(.04, .080), (.09, .080)], 14, "gold")]
    for a in (-.95, -.32, .32, .95, 2.2, -2.2):  # tassets over the cloth
        d = np.array([np.sin(a), 0, np.cos(a)])
        m = aim(d * [.205, 0, .165] + [0, 1.0, -.025], (-d[0] * .25, 1, -d[2] * .25), d)
        s = "thigh_l" if a > 0 else "thigh_r"
        for k, y in enumerate((-.05, -.13, -.21)):
            p = plate([(-.055, y - .05), (.055, y - .05), (.062, y + .045), (-.062, y + .045)], .012, "gold" if k == 1 else "steel", None, .016)
            p["v"][:, 2] += .010 * k
            ps.append(S.rigid(S.place(p, m), s if k else "pelvis"))
    for a, b in ((-1, 1), (1, -1)):  # crossed straps
        ps.append(sweep([(a * .15, 1.43, .075), (a * .04, 1.28, .172), (b * .10, 1.10, .150)], .014, 4, "leather", trunk, flat=.5))
    for s in "lr":
        sg = 1 if s == "l" else -1
        ps += necro().pauldron(s, 0, .112, "steel", 0, 3, .012)[:]
        ps.append(limb_("upperarm", "lowerarm", ["upperarm"], [(.34, .040), (.52, .034), (.70, .030)], 9, "steel", s, smooth=30))
        ps.append(limb_("lowerarm", "hand", ["lowerarm"], [(.18, .022), (.55, .028), (.95, .022)], 9, "steel", s, smooth=30))
        ps.append(limb_("lowerarm", "hand", ["lowerarm"], [(.84, .032), (.94, .032)], 9, "gold", s))
        ps.append(limb_("thigh", "calf", ["thigh"], [(.60, .016), (.95, .022)], 9, "leather", s))
        ps.append(limb_("calf", "foot", ["calf"], [(.06, .044), (.35, .046), (.88, .040)], 9, "steel", s, smooth=30))
        ps.append(limb_("calf", "foot", ["calf", "thigh"], [(-.09, .032), (0, .062), (.09, .050)], 9, "steel", s, smooth=30))
        ps.append(limb_("calf", "foot", ["calf"], [(.16, .053), (.19, .053)], 9, "gold", s))
    return tag(head, "head") + ps + [core("steel", .165)] + gear(rig, "H-U17", arms_of_men(), pike_of_men())


# --- elves ---------------------------------------------------------------------------------------------------------------
def e_u17(rig):
    E = elves()
    f, n, L_ = E.FIT_HE, 14, lambda *a, **k: E.limb(E.FIT_HE, *a, **k)
    t = lambda prof, segs, mat, **k: E.torso(f, prof, segs, mat, **k)
    head = E.head(0, helmet=True, tris=(440, 150, 36))
    c = HEAD + [0, .022, -.012]
    head.append(S.rigid(S.lathe([(.112, .025), (.115, .06), (.100, .11), (.060, .15), (0, .185)], 12, "darksteel", rz=1.18, center=c, smooth=40), "Head"))
    head.append(S.rigid(S.lathe([(.117, .022), (.122, .048)], 12, "gold", rz=1.18, center=c), "Head"))
    head.append(S.rigid(S.place(leaf(.19, .08, "gold", bend=-.45, n=3), aim(c + [0, .055, .135], (0, 1, -.15), (0, 0, 1))), "Head"))
    for s in (-1, 1):  # wings of the helmet
        for i, (ln, up) in enumerate(((.25, .9), (.20, .55), (.15, .22))):
            head.append(S.rigid(S.place(leaf(ln, .060, "gold", bend=.2, n=3), aim(c + [s * .115, .045 - .018 * i, -.01 - .01 * i], (s * .25, up, -.75), (s, 0, 0))), "Head"))
    ps = E.hands(0) + E.boots(f, 0, "darksteel", .10)
    ps += [t([(-.05, .012), (.5, .012), (.97, .008), (1.04, .0), (1.12, -.05)], n, "quarter", smooth=70)]
    for i, (y, w) in enumerate(((.08, .022), (.25, .024), (.42, .030))):  # rows of leaf scales
        ps.append(E.splinter(t([(y, w + .014), (y + .20, w)], n, "quarter" if i % 2 == 0 else "leaf", smooth=30), i, .035))
    ps.append(t([(.60, .044), (.72, .052), (.88, .038), (.99, .012)], n, "quarter", smooth=40))
    for s in (-1, 1):  # golden breast
        p = S.place(leaf(.25, .13, "gold", bend=-.25, n=4), aim((s * .03, 1.17, .205), (s * .55, 1, -.05), (0, 0, 1)))
        ps.append({**p, "w": trunk(p["v"])})
    p = S.place(leaf(.19, .06, "gold", bend=-.2, n=3), aim((0, 1.30, .212), (0, -1, 0), (0, 0, 1)))
    ps.append({**p, "w": trunk(p["v"])})
    ps += E.leaf_skirt(0, "quarter", length=.54, out=.26, r=(.162, .132), width=.17) + E.leaf_skirt(0, "leaf", tint=0, length=.30, out=.42, r=(.172, .142), count=(6, 6, 4), tiers=1, width=.13)
    ps += E.belt(0, "leather", r=.168) + [t([(.07, .050), (.11, .050)], n, "gold")]
    for s in "lr":
        ps.append(L_("thigh", "calf", ["thigh"], [(-.02, .008), (.5, .008), (1.02, .01)], 8, "quarter", s, smooth=70))
        ps.append(L_("upperarm", "lowerarm", ["upperarm"], [(-.02, .010), (.5, .010), (1.02, .008)], 8, "quarter", s, smooth=70))
        ps.append(L_("lowerarm", "hand", ["lowerarm"], [(-.02, .018), (.3, .022), (.95, .014)], 8, "quarter", s, smooth=30))
        ps.append(L_("lowerarm", "hand", ["lowerarm"], [(.82, .022), (.92, .022)], 8, "gold", s))
        ps.append(L_("calf", "foot", ["calf"], [(-.05, .034), (.12, .032), (.80, .022)], 8, "quarter", s, smooth=30))
        ps.append(L_("calf", "foot", ["calf", "thigh"], [(-.10, .026), (0, .046), (.12, .034)], 8, "gold", s, smooth=30))
        ps += E.leaf_pads(s, 0, "quarter", 3, .23, .048, .16) + E.leaf_pads(s, 0, "gold", 1, .14, .064, .08)
    return tag(head, "head") + ps + [core("quarter", .14)] + gear(rig, "E-U17", arms_of_elves(), pike_of_elves())


# --- the dead -------------------------------------------------------------------------------------------------------------
def n_u17(rig):
    N = necro()
    ps = N.skeleton(0, head=False)
    c = HEAD + [0, .022, -.012]
    head = N.big(N.skull(0)) + N.big([S.rigid(S.lathe([(.118, .042), (.116, .085), (.100, .12), (.062, .15), (0, .168)], 14, "darksteel", rz=1.18, center=c, smooth=35), "Head"),
                                      S.rigid(S.lathe([(.122, .030), (.124, .056)], 14, "steel", rz=1.18, center=c), "Head")])
    for s in (-1, 1):  # curled ram horns
        a = np.linspace(.0, 4.4, 14)
        r = .105 - .016 * a
        path = np.c_[s * (.125 + .040 * a - .004 * a * a), c[1] + .02 + r * np.cos(a - .9) - .02, c[2] - .02 - r * np.sin(a - .9)]
        head.append(sweep(path, np.linspace(.040, .004, len(a)), 7, "bone", "Head", smooth=50))
    for s in "lr":
        sg = 1 if s == "l" else -1
        ps += N.pauldron(s, 0, .122, "darksteel", 3, 2, .022)
        ps.append(limb_of_dead("lowerarm", "hand", s, [(.30, .018), (.55, .022), (.90, .016)], "darksteel"))
    ps += N.greave("r", 0, "darksteel") + N.greave("l", 0, "leather")
    ps += N.tatters(0, .48, 1.02, .065, seed=17, depth=.20)
    ps.append(S.rigid(S.lathe([(.158, -.035), (.166, 0), (.158, .035)], 12, "leather", rz=.84, center=(0, 1.0, -.03)), "pelvis"))
    for a, b in ((-1, 1), (1, -1)):
        ps.append(sweep([(a * .15, 1.45, .04), (a * .05, 1.27, .125), (b * .12, 1.04, .110)], .016, 4, "leather", trunk, flat=.5))
    ps.append(S.rigid(S.box((.06, .06, .02), "steel", (0, 1.0, .118)), "pelvis"))
    return tag(head, "head") + ps + [core("bone", .105)] + gear(rig, "N-U17", arms_of_dead(), pike_of_dead())


def limb_of_dead(b0, b1, s, rows, mat):
    a, b = B[f"{b0}_{s}"], B[f"{b1}_{s}"]
    return sweep([a + (b - a) * t for t, _ in rows], [r * 1.6 for _, r in rows], 8, mat, f"{b0}_{s}", smooth=30)


# --- registries of the race builders ------------------------------------------------------------------------------------
def unit(name, make, rig, source):
    states = ["pike_idle", "pike_run", "spear_attack", "spear_high", "spear_low", "attack_bash"]
    return dict(name=name, make=lambda lod: make(rig), auto=True, states=states, clips=U.CLIPS["H-U02"], source=source)
