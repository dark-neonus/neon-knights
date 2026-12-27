"""The seven foot units of the dead (N-U01..N-U07): skeletons, armoured dead and the abomination, on the kit:
scripts/kit_units.sh necropolis [ids]. Run after scripts/races.sh necropolis, which makes the older look of these units."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import necropolis2
import heroes
import pikemen
from common import U, S, IDX, BONES, keep, trunk, aim, sweep, held
from necropolis import rusted_sword, bone_bow
from more import crossbow, lit, burning
from giants import man_segs
from body import body_of
from giant_bodies import Abomination
from kit import build, bake
from folk import ON_BACK
from kit import necropolis_parts as P
from kit.core import merge, move, facing, draped, unit
from kit.necropolis_parts import SIDES, HEAD

K, M = P.body()
BACK = facing((0, 1, 0), (0, 0, -1))


# --- skeletons ----------------------------------------------------------------------------------------------------------------
def wraps(s, y0, y1, mat="leather"):
    """Bands wound round a bare shin."""
    x = .114 if s == "l" else -.114
    return [K.tube([(x, y - .016, -.052), (x, y + .016, -.052)], .036, mat, K.n(8, 5, 3), w="calf_" + s, caps=(False, False)) for y in np.linspace(y0, y1, K.n(3, 2, 0))]


def u01():
    """Skeleton: gravestone strapped to the back, a ghost light in the ribs, rags, a notched rusty sword."""
    ps = P.skeleton(glow=True)
    ps += P.rags(.66, seed=3) + P.cord(1.0, .155, .112) + P.cord(.975, .158, .116, .012)
    ps += wraps("l", .14, .24) + wraps("r", .30, .42, "rag")
    top = [(np.sin(a) * .25, .20 + np.cos(a) * .20) for a in np.linspace(np.pi / 2, -np.pi / 2, K.n(11, 7, 4))]
    stone = K.plate([(-.24, -.38), (.24, -.38), *top], "stone", .09, .01, emblem="cross_st", rim="stone", back="stone", w="spine_03")
    ps.append(P.free(keep(move(stone, BACK @ facing((.16, 1, 0), (0, 0, 1)), (.03, 1.40, -.25), bone="spine_03")), .2))
    for x0, x1, y0, y1 in ((-.19, .13, 1.49, 1.14), (.19, -.10, 1.49, 1.20)):
        path = [(x0, y0 - .03, -.20), (x0 * .9, y0 + .02, -.05), (x0 * .6, y0 - .05, .10), (x1, y1, .112), (x1 * 1.4, y1 - .07, -.10), (x1, y1 - .08, -.24)]
        ps.append(K.tube(path, .016, "leather", K.n(5, 4, 3), w="spine_02", flat=.45, up=(0, 0, 1)))
    if K.lod == 0:
        for x, z, s in ((-.2, -.02, 1), (.2, -.03, 2)):  # rags left on the shoulders
            ps.append(P.panel(1.3 if x > 0 else -1.9, 1.9 if x > 0 else -1.3, 1.47, 1.30, (.19, .1), (.23, .12), "cloth_t", .08, s, w=True))
            ps[-1] = {**ps[-1], "w": K.weights(ps[-1]["v"], "clavicle_" + ("l" if x > 0 else "r"))}
    sword = P.kitted(S.place(rusted_sword(K.lod), U.GR, "hand_r"), steel="iron")
    ps.append(P.free(keep(sword), .3))
    if K.lod < 2:
        for y, h in ((.20, .17), (.42, .14)):
            ps += [P.weapon(p) for p in P.flame((0, y, .03), h, .022, "hand_r")]
    return ps


def raven_head():
    """A raven's skull worn over the face: round crown, deep sockets with green light, a long hooked beak."""
    ps = [K.ball(HEAD + (0, .075, .045), .098, .085, .10, "bone", K.n(14, 9, 6), K.n(8, 5, 4), w="Head")]
    path = [HEAD + p for p in ((0, .085, .09), (0, .065, .17), (0, .025, .23), (0, -.035, .265), (0, -.095, .262))]
    radii = [.064, .050, .034, .020, .002]
    ps.append(K.tube(path, radii, "bone", K.n(10, 6, 4), w="Head", flat=.95, up=(0, 1, 0), smooth=45))
    if K.lod < 2:
        ps.append(K.tube([HEAD + p for p in ((0, .020, .10), (0, -.02, .17), (0, -.065, .22), (0, -.09, .235))], [.034, .025, .014, .002], "bone_d", K.n(8, 5), w="Head", flat=.6, up=(0, 1, 0)))
        ps.append(K.tube([HEAD + p for p in ((0, .118, .12), (0, .088, .19), (0, .047, .248), (0, -.005, .28))], [.008, .007, .006, .002], "bone_d", 4, w="Head"))
    for s in (-1, 1):
        ps.append(K.ball(HEAD + (s * .060, .080, .115), .037, .037, .026, "black", K.n(10, 7, 4), 4, w="Head"))
        ps.append(P.orb(HEAD + (s * .060, .080, .138), .020 if K.lod < 2 else .03))
        if K.lod < 2:
            a = np.linspace(0, 2 * np.pi, K.n(13, 7))
            ps.append(K.tube(HEAD + np.stack([s * .060 + np.sin(a) * .040, .080 + np.cos(a) * .040, .128 - (s * np.sin(a)) * .012], 1), .008, "bone_d", 4, w="Head", caps=(False, False)))
    return P.part(ps)


def u03():
    """Skeleton archer: raven-skull hood, black feather mantle, bone bow, green arrows."""
    ps = P.skeleton(glow=False, head=False)
    ps += P.skull(eyes=False, k=1.1) + raven_head()
    ps += P.rags(.60, seed=11) + P.cord(1.0, .155, .112) + wraps("l", .12, .24) + wraps("r", .12, .24)
    hood = [(.235, .012, .03, -.03), (.222, .085, .125, .0), (.175, .145, .185, .005), (.08, .165, .195, -.01), (-.05, .15, .17, -.035), (-.15, .185, .17, -.045)]
    n = K.n(21, 12, 7)
    rows = []
    for y, rx, rz, z in hood:
        gap = .80 if y < .1 else .35
        a = np.linspace(gap, 2 * np.pi - gap, n)
        rows.append(np.stack([np.sin(a) * rx, np.full(n, HEAD[1] + y), np.cos(a) * rz + z], 1))
    ps += P.part([K.cloth(rows, "feather", out=None, w="Head", gap=.012, smooth=80)])
    if K.lod < 2:  # feathers lie over the hood too
        for i in range(K.n(11, 7)):
            a = .55 + (2 * np.pi - 1.1) * i / (K.n(11, 7) - 1)
            at = HEAD + (np.sin(a) * .125, .165, np.cos(a) * .165 - .01)
            ps += P.part([P.feather(at, (np.sin(a) * .8, -.9, np.cos(a) * .5 - .25), (np.sin(a), .7, np.cos(a)), .17 if i % 2 else .13, .085, "feather2" if i % 2 else "feather", "Head")])
    for tier, (y, rx, rz, L, m) in enumerate(((1.58, .17, .15, .20, 11), (1.535, .265, .19, .27, 13), (1.45, .29, .215, .36, 13), (1.28, .23, .22, .40, 9))):
        m = K.n(m, m * 2 // 3, m // 3 + 1)
        for i in range(m):
            a = (.55 if tier < 2 else 1.5) + (2 * np.pi - (1.1 if tier < 2 else 3.0)) * (i + .5) / m
            at = np.array((np.sin(a) * rx, y, np.cos(a) * rz - .035))
            out = np.array((np.sin(a), .5, np.cos(a)))
            ps.append(P.feather(at, (np.sin(a) * .55, -1, np.cos(a) * .35), out, L * (1.15 if i % 2 else .9), .13 if K.lod == 0 else .2, "feather2" if (i + tier) % 3 == 0 else "feather"))
    # quiver with glowing points
    q = aim((-.08, 1.33, -.20), (-.45, 1, 0), (0, 0, -1))
    at = lambda x, y, z: (q @ (x, y, z, 1))[:3]
    ps.append(K.tube([at(0, -.30, 0), at(0, -.1, 0), at(0, .22, 0), at(0, .24, 0)], [.040, .052, .062, .068], "leather", K.n(8, 5, 4), w="spine_03"))
    for x, z, h in ((-.03, -.02, .40), (.025, -.015, .44), (0, .03, .37)):
        ps.append(K.tube([at(x * .5, .15, z * .5), at(x, h, z)], .006, "wood", 3, w="spine_03"))
        if K.lod < 2:
            ps.append(lit(K.tube([at(x, h - .02, z), at(x, h + .03, z), at(x * 1.1, h + .11, z)], [.012, .022, .001], "wax", 4, w="spine_03", flat=.35), .3))
            ps[-1] = P.kitted(S.place(S.lathe([(.001, -.04), (.022, -.01), (.001, .09)], 4, "glow"), aim(at(x, h, z), at(x, h + .1, z) - at(x, h, z), (0, 0, 1)), "spine_03"))
    ps = [P.free(p, .25) if p["v"][:, 2].max() < -.12 else p for p in ps]
    bow = P.kitted(S.place(bone_bow(K.lod), U.GL, "hand_l"))
    arrow = [S.rod((0, 0, -.26), (0, 0, .36), .007, .007, "glow", K.n(5, 4, 3)), S.rod((0, 0, .34), (0, 0, .47), .030, .001, "glow", K.n(5, 4, 3))]
    ps.append(P.free(keep(bow), .3))
    ps += [P.free(keep(S.place(p, U.GL, "hand_l")), .3) for p in arrow]
    return ps


def bell(c, k, w="Head", crack=False):
    """A bronze bell: crown, waist and flared lip; c is the middle of the lip."""
    prof = [(.001, .30), (.07, .292), (.105, .262), (.118, .21), (.128, .13), (.148, .065), (.184, .022), (.196, .0), (.180, -.008), (.160, .004)]
    if K.lod == 2:
        prof = [prof[0], prof[2], prof[5], prof[7]]
    ps = [K.revolve([(r * k, y * k) for r, y in prof], np.asarray(c, float), "bronze", K.n(18, 10, 6) if k > .5 else K.n(8, 6, 4), w=w, caps=(True, False), smooth=50)]
    if K.lod < 2:
        a = np.linspace(0, 2 * np.pi, K.n(11, 7))
        ps.append(K.tube(np.asarray(c, float) + np.stack([np.sin(a) * .045 * k, (.335 + np.cos(a) * .045) * k, 0 * a], 1), .016 * k, "bronze", 5, w=w, caps=(False, False)))
        if k > .5:
            for y, r in ((.045, .159), (.235, .113)):  # raised bands
                t = np.linspace(0, 2 * np.pi, K.n(21, 11))
                ps.append(K.tube(np.asarray(c, float) + np.stack([np.sin(t) * r * k, np.full(len(t), y * k), np.cos(t) * r * k], 1), .009 * k, "bronze", 4, w=w, caps=(False, False)))
        if crack:
            pts = [(.45, .008, .190), (.62, .055, .156), (.38, .09, .143), (.55, .14, .130), (.30, .19, .122), (.40, .24, .115)]
            path = np.asarray(c, float) + [(np.sin(a) * (r + .004) * k, y * k, np.cos(a) * (r + .004) * k) for a, y, r in pts]
            ps.append(K.tube(path, [.012, .011, .009, .008, .006, .002], "black", 4, w=w))
    return ps


def u04():
    """Bone crossbowman: a cracked bell for a helmet, small bells, one spiked shoulder, a crossbow of bone."""
    ps = P.skeleton(glow=False, feet="", hands="lr")
    ps += P.part(bell(HEAD + (0, .058, -.02), 1.12, crack=True))
    ps += P.pauldron("l", 1.12, 2, 4, "iron", "silver")
    ps += P.rags(.62, seed=21) + P.cord(1.0, .155, .112) + P.cord(.97, .16, .118, .012)
    ps += P.capelet("cloth_t", 1.37, .215, .06, seed=23, y1=1.52)
    for s, _ in SIDES:
        ps += M.boot(s, "leather", .36, .008)
    for i, (x, y, z, k) in enumerate(((-.15, .92, .12, .34), (.11, .90, .15, .28), (.21, 1.47, .06, .30))):
        ps += chain([(x * .9, y + .12, z * .8), (x, y + .09 * k * 3, z)], .009, "pelvis" if y < 1.2 else "clavicle_l")
        ps += bell((x, y, z), k, "pelvis" if y < 1.2 else "clavicle_l")
    side = HEAD + (-.03, .43, -.02)
    ps += chain([side, side + (-.16, -.08, .0), side + (-.21, -.28, .01), side + (-.215, -.42, .02)], .012, "Head")
    ps += bell(side + (-.215, -.55, .02), .36, "Head")
    ps.append(P.free(keep(P.kitted(S.place(crossbow(K.lod, "wood", "bone", "darksteel", "white", bone=True), U.GR, "hand_r"))), .3))
    return ps


chain = P.chain


# --- the armoured dead ------------------------------------------------------------------------------------------------------------
def tabard(y0=.50, mat="cloth_t", seed=31, back=True, wide=.55):
    ps = [P.panel(-wide, wide, 1.02, y0, (.175, .165), (.19, .215), mat, .09, seed, most=.85)]
    if back:
        ps.append(P.panel(np.pi - .7, np.pi + .7, 1.02, y0 + .06, (.19, .17), (.23, .215), mat, .09, seed + 1, most=.85))
    return ps


def hem_band(y0, y1, wide, z, mat="band_goth"):
    nx = K.n(7, 4, 2)
    rows = [[(x, y, z - 1.5 * x * x) for x in np.linspace(-wide, wide, nx)] for y in (y1, y0)]
    return [draped(K.grid(rows, mat, closed=False, w="pelvis", out=(0, 0, 1)), .5, 1.03, .85)]


def cage_helm():
    """A birdcage for a helmet, green eyes in the dark inside."""
    o = HEAD + (0, .015, 0)
    ps = [K.revolve([(.001, .105), (.06, .088), (.088, .04), (.09, -.03), (.07, -.09), (.04, -.12)], o, "black", K.n(12, 8, 5), rz=1.1, w="Head", caps=(True, True))]
    for s in (-1, 1):
        ps.append(P.orb(o + (s * .042, .02, .098), .024 if K.lod < 2 else .032, n=8))
    n = (14, 8, 6)[K.lod]
    prof = [(.138, -.13), (.142, -.02), (.142, .07), (.125, .14), (.08, .19), (.015, .215)]
    for i in range(n):
        a = 2 * np.pi * (i + .5) / n
        ps.append(K.tube([o + (np.sin(a) * r, y, np.cos(a) * r) for r, y in (prof if K.lod < 2 else prof[::2] + prof[-1:])], .0095 if K.lod < 2 else .014, "silver", K.n(5, 4, 3), w="Head", caps=(False, False)))
    for r, y, t in ((.146, -.13, .022), (.149, -.035, .011), (.147, .075, .016)):
        ps.append(P.ring("iron", r, y, t, 1.0, c=o))
    ps.append(P.thorn(o + (0, .20, 0), o + (0, .31, 0), .028, "Head", "silver"))
    ps.append(K.ball(o + (0, .215, 0), .03, .025, .03, "iron", 8, 4, w="Head"))
    for i in range(K.n(8, 6, 0)):
        a = 2 * np.pi * i / K.n(8, 6, 1)
        b = o + (np.sin(a) * .145, .08, np.cos(a) * .145)
        ps.append(P.thorn(b, b + (np.sin(a) * .03, .065, np.cos(a) * .03), .012, "Head", "silver"))
    return P.part(ps)


def fence_spear():
    """A spear torn from an iron fence: a long leaf point, two curled side points on a cross bar."""
    lo, hi = -2.45 * .42, 2.45 * .58
    ps = [K.tube([(0, lo, 0), (0, 0, 0), (0, hi, 0)], [.020, .022, .022], "iron", K.n(8, 5, 3), w="hand_r")]
    n = K.n(6, 4, 3)
    ps.append(K.tube([(0, hi, 0), (0, hi + .10, 0), (0, hi + .18, 0), (0, hi + .42, 0)], [.022, .060, .044, .001], "silver", 4, w="hand_r", flat=.35, up=(1, 0, 0), smooth=15))
    ps.append(K.tube([(0, hi - .06, -.17), (0, hi - .09, 0), (0, hi - .06, .17)], .019, "iron", n, w="hand_r", up=(1, 0, 0)))
    for s in (-1, 1):
        ps.append(K.tube([(0, hi - .08, s * .15), (0, hi + .02, s * .175), (0, hi + .12, s * .17), (0, hi + .24, s * .15)], [.020, .030, .020, .001], "silver", 4, w="hand_r", flat=.4, up=(1, 0, 0), smooth=15))
        if K.lod < 2:
            ps.append(K.tube([(0, hi - .08, s * .15), (0, hi - .16, s * .19), (0, hi - .19, s * .13), (0, hi - .14, s * .10)], [.015, .013, .011, .004], "iron", n, w="hand_r", up=(1, 0, 0)))
            ps.append(K.tube([(0, hi - .10, 0), (0, hi + .05, s * .07), (0, hi - .06, s * .12)], .010, "iron", 4, w="hand_r", up=(1, 0, 0)))
    ps.append(K.tube([(0, hi - .24, 0), (0, hi - .12, 0)], [.033, .028], "iron", n, w="hand_r"))
    ps.append(K.tube([(0, lo, 0), (0, lo - .09, 0)], [.024, .001], "silver", 4, w="hand_r"))
    return P.weapon(merge(ps))


def u02():
    """Bone spearman: birdcage helm, black plate, a coffin lid for a shield, a spear of fence iron."""
    ps = P.plate_legs() + P.plate_arms() + P.cuirass() + P.tassets(n=2)
    ps += P.pauldron("l", 1.12, 3, 2, long=.055) + P.pauldron("r", 1.12, 3, 2, long=.055)
    ps += M.torso("mail", 0, rows=[(1.46, .030), (1.56, .012)])
    ps += tabard(.52) + hem_band(.56, .63, .09, .225)
    ps += cage_helm()
    board = K.plate([(-.14, -.68), (.14, -.68), (.29, .24), (.18, .52), (-.18, .52), (-.29, .24)], "wood", .06, .012, emblem="coffin_w", rim="iron", back="wood", w="lowerarm_l")
    ps.append(P.shield(move(board, at=(0, -.10, 0)), -.02))
    return ps + [fence_spear()]


def spire_helm():
    """A helmet like a chapel: a glowing rose window and lancets, a tall slim spire with pinnacles and a cross."""
    ps = P.helm([(.124, .12), (.122, .0), (.115, -.09), (.14, -.155)], "plate", 1.1, caps=(False, False))
    ps += P.helm([(.001, .66), (.018, .52), (.040, .38), (.070, .24), (.130, .14), (.122, .115)], "plate", 1.0, caps=(False, False))
    ps.append(P.ring("silver", .134, .13, .014))
    for y, r in ((.30, .060), (.45, .030)):
        ps.append(P.ring("silver", r, y, .009, 1.0))
    front = HEAD + (0, .085, .146)
    gable = K.plate([(-.092, -.085), (.092, -.085), (.088, .04), (0, .21), (-.088, .04)], "iron", .03, .004, rim="silver", w="Head")
    ps.append(move(gable, at=front, bone="Head"))
    n = K.n(16, 10, 6)
    ps.append(P.free(lit(move(K.plate(P.round_outline(.066, n), "black", .006, .01, w="Head"), at=front + (0, 0, .014), bone="Head"), 0), .6))
    ps.append(S.rigid(S.lathe([(.001, -.012), (.056, -.004), (.001, .012)], n, "glow", center=(0, 0, 0)), "Head"))
    disc = ps.pop()
    m = np.eye(4)
    m[:3, :3] = [[1, 0, 0], [0, 0, -1], [0, 1, 0]]
    m[:3, 3] = front + (0, 0, .024)
    ps.append(P.free(S.place(disc, m, "Head"), .6))
    a = np.linspace(0, 2 * np.pi, n + 1)
    ps.append(K.tube(front + np.stack([np.sin(a) * .066, np.cos(a) * .066, 0 * a + .034], 1), .012, "silver", K.n(5, 4, 3), w="Head", caps=(False, False)))
    if K.lod < 2:
        for i in range(8):
            b = i * np.pi / 4
            ps.append(K.tube([front + (0, 0, .040), front + (np.sin(b) * .064, np.cos(b) * .064, .036)], .0055, "iron", 3, w="Head"))
    for x, top in ((-.044, -.028), (0, -.010), (.044, -.028)):
        ps.append(S.rigid(S.rod(HEAD + (x, -.11, .138 - abs(x) * .25), HEAD + (x, top, .144 - abs(x) * .25), .015, .007, "glow", K.n(6, 4, 3)), "Head"))
    for i in range(4):
        b = np.pi / 4 + i * np.pi / 2
        o = HEAD + (np.sin(b) * .128, .10, np.cos(b) * .136)
        ps.append(K.tube([o, o + (0, .17, 0), o + (0, .32, 0)], [.024, .019, .001], "iron", K.n(5, 4, 3), w="Head", smooth=20))
        if K.lod == 0:
            ps.append(K.ball(o + (0, .17, 0), .027, .012, .027, "silver", 6, 3, w="Head"))
    for p0, p1 in (((0, .63, 0), (0, .80, 0)), ((-.055, .745, 0), (.055, .745, 0))):
        ps.append(K.tube([HEAD + p0, HEAD + p1], .013, "silver", 4, w="Head", up=(0, 0, 1)))
    return P.part(ps)


def u05():
    """Grave knight: the chapel helm, black plate, a shield of stained glass, a blue cloak."""
    ps = P.plate_legs(heavy=.004) + P.plate_arms(heavy=.004) + P.cuirass(th=.034) + P.tassets(n=3)
    ps += P.pauldron("l", 1.3, 3, 3, long=.06) + P.pauldron("r", 1.3, 3, 3, long=.06)
    for s, q in SIDES:
        if K.lod < 2:
            d = K.plate(P.round_outline(.06, K.n(14, 9)), "iron", .014, .03, rim="silver", w="spine_03")
            ps.append(move(d, at=(q * .175, 1.40, .14), bone="spine_03"))
    ps += M.torso("mail", 0, rows=[(1.46, .036), (1.58, .016)])
    ps += tabard(.42, seed=41) + hem_band(.47, .545, .09, .23)
    ps += spire_helm()
    ps += P.cloak("cloth_t", "cloth_t", .28, top=.23, wide=.42, z0=-.21, z1=-.38, tear=.18, seed=42, hem="band_goth")
    sh = K.plate(P.round_outline(.31, K.n(24, 14, 8)), "glass", .025, .045, emblem="glass", rim="silver", back="wood", w="lowerarm_l")
    ps.append(P.shield(lit(sh, .06) if K.lod < 2 else sh, .02))
    return ps + [P.weapon(P.blade(.94, .064, .32, .22, "silver", .12, 5))]


def chain_veil():
    """No face: chains hang from the crown, two faint lights behind them."""
    o = HEAD
    ps = [K.revolve([(.001, .13), (.08, .11), (.095, .02), (.085, -.09), (.05, -.13)], o, "black", K.n(12, 8, 5), rz=1.1, w="Head", caps=(True, True))]
    n = (17, 11, 8)[K.lod]
    for i in range(n):
        a = -2.3 + 4.6 * i / (n - 1)
        front = max(np.cos(a), 0)
        low = -.20 - .14 * front - .025 * (i % 2)
        path = [o + (np.sin(a) * r, y, np.cos(a) * r * 1.12 + z) for r, y, z in ((.112, .115, 0), (.128, .0, .005), (.132, -.10, .02 * front), (.14, low, .07 * front))]
        ps += chain(path, .0145 if K.lod < 2 else .024, "Head", "silver" if i % 2 == 0 else "iron")
    if K.lod < 2:
        for s in (-1, 1):
            ps.append(P.orb(o + (s * .036, .025, .128), .011))
    return P.part(ps)


def candle_crown():
    ps = P.helm([(.124, .09), (.128, .12), (.138, .165), (.11, .16)], "iron", 1.1, caps=(False, False))
    ps.append(P.ring("bronze", .132, .11, .014))
    n = (7, 7, 5)[K.lod]
    for i in range(n):
        a = 2 * np.pi * i / n
        h = .11 + .06 * (i % 3) + (.08 if i == 0 else 0)
        b = HEAD + (np.sin(a) * .105, .13, np.cos(a) * .118)
        ps.append(K.tube([b, b + (0, h * .6, 0), b + (0, h, 0)], [.030, .025, .025], "wax", K.n(8, 5, 3), w="Head"))
        if K.lod < 2:
            ps.append(K.tube([b + (.018, h + .005, 0), b + (.026, h - .05, 0)], [.011, .004], "wax", 4, w="Head"))
        ps += P.flame(b + (0, h - .005, 0), .065, .017, "Head")
    for i in range(n):
        a = 2 * np.pi * (i + .5) / n
        b = HEAD + (np.sin(a) * .128, .15, np.cos(a) * .143)
        ps.append(P.thorn(b, b + (np.sin(a) * .03, .085, np.cos(a) * .03), .018, "Head", "iron"))
    return P.part(ps)


def ghost_sword():
    """A great sword wrapped in ghost fire: thin soft tongues licking up along both edges, the blade stays seen."""
    b = move(P.blade(1.18, .074, .46, .40, "silver", .08, 9), at=(0, -.08, 0))
    ps = [P.weapon(b)]
    if K.lod == 2:
        return ps + [P.weapon(lit(S.box((.026, 1.05, .034), "glow", (0, .74, .075)), .5))]
    for side in (-1, 1):
        n = K.n(8, 4)
        for i in range(n):
            t = (i + (.5 if side > 0 else 0)) / n
            z = side * .066 * (1 - .28 * t)
            y = .18 + 1.08 * t
            h = .24 + .07 * (i % 3)
            path = [(0, y, z * .9), (0, y + h * .35, z * 1.35), (0, y + h * .7, z * 1.1), (0, y + h, z * 1.55)]
            q = sweep(path, [.017, .020, .012, .001], K.n(5, 4), "glow", "hand_r", flat=.35, up=(1, 0, 0))
            ps.append(P.weapon(burning(q) if i % 2 else lit(q, .6)))
    return ps


def u06():
    """Dread guard: chains for a face under a crown of candles, ribbed black armour, a long torn cloak, a burning great sword."""
    ps = P.plate_legs("plate", "silver", .006) + P.plate_arms("plate", "silver", .006) + P.cuirass("plate", .032, "silver") + P.tassets("plate", "silver", .012, 3)
    if K.lod < 2:
        for i, y in enumerate(np.linspace(1.17, 1.41, K.n(5, 3))):  # ribs over the breastplate
            for s in (-1, 1):
                a = np.linspace(.08, 1.45, K.n(7, 4))
                r = np.array([K.radius(K.__dict__.setdefault("chest", M.trunk), np.array((0, y - .045 * (q / 1.45), -.022)), np.array([(s * np.sin(q), 0, np.cos(q))]))[0] for q in a]) + .052 + .006 * (y > 1.25)
                path = [(s * np.sin(q) * R, y - .045 * (q / 1.45), np.cos(q) * R - .022) for q, R in zip(a, r)]
                ps.append(K.tube(path, [.016, .021, .019, .017, .016, .013, .008][:len(a)] if K.lod == 0 else .018, "silver", K.n(5, 3), w="spine_02"))
        ps.append(K.tube([(0, 1.45, .145), (0, 1.30, .16), (0, 1.14, .13)], [.014, .018, .012], "silver", 5, w="spine_02"))
    ps += P.pauldron("l", 1.36, 4, 4, "plate", "silver", .12) + P.pauldron("r", 1.36, 4, 4, "plate", "silver", .12)
    ps += M.torso("mail", 0, rows=[(1.46, .034), (1.60, .012)])
    ps += tabard(.34, "cloth_t", 51, True, .45) + P.rags(.44, "cloth_t", 53, (.19, .16), (.25, .22), ((.62, 1.55), (-1.55, -.62)))
    ps += chain_veil() + candle_crown()
    ps += P.cloak("cloth_t", "cloth_t", .36, top=.25, wide=.44, z0=-.22, z1=-.42, tear=.22, seed=52, y1=1.52)
    ps += P.capelet("cloth_t", 1.42, .24, .05, seed=54, y1=1.57)
    return ps + ghost_sword()


# --- the abomination ----------------------------------------------------------------------------------------------------------
def flesh():
    p = body_of(Abomination, "own2", man_segs(.09, .10, .18)).levels()[K.lod]
    return {**p, "uv": K.uv("corpse", K.box_local(p["v"], p["f"])), "tint": np.zeros(len(p["f"])), "part": "body"}


def lantern(c, k=1.0):
    """An iron lantern with a green light, hung on a chain."""
    c = np.asarray(c, float)
    n = K.n(6, 6, 4)
    ps = [K.revolve([(.001, .20), (.05, .165), (.105, .115), (.09, .10)], c, "iron", n, w="spine_02", smooth=15, caps=(True, False)),
          K.revolve([(.092, -.095), (.10, -.115), (.06, -.14), (.001, -.155)], c, "iron", n, w="spine_02", smooth=15, caps=(False, True))]
    ps.append(S.rigid(S.lathe([(.001, -.09), (.062, -.05), (.07, .02), (.045, .08), (.001, .10)], n, "glow", center=c), "spine_02"))
    for i in range(n):
        a = 2 * np.pi * (i + .5) / n
        ps.append(K.tube([c + (np.sin(a) * .09, y, np.cos(a) * .09) for y in (-.10, .10)], .009, "iron", 4, w="spine_02"))
    return ps


def big_head():
    """A bald dead head raised over the shoulders: heavy brow, small green eyes, a mouth hanging open."""
    c = np.array((0, 1.775, .10))
    at = lambda *p: c + p
    ps = [K.ball(c, .125, .13, .13, "corpse", K.n(18, 11, 7), K.n(11, 7, 4), w="Head"),
          K.ball(at(0, -.115, .030), .100, .050, .100, "corpse", K.n(14, 9, 6), K.n(7, 5, 3), w="Head"),
          K.ball(at(0, -.062, .100), .068, .040, .045, "black", K.n(12, 8, 5), K.n(6, 4, 3), w="Head"),
          K.tube([at(-.10, .035, .075), at(-.05, .045, .122), at(0, .030, .132), at(.05, .045, .122), at(.10, .035, .075)], [.014, .025, .018, .025, .014], "corpse", K.n(8, 5, 3), w="Head")]
    for s in (-1, 1):
        ps.append(K.ball(at(s * .048, .005, .116), .032, .024, .016, "black", K.n(9, 6, 4), 4, w="Head"))
        ps.append(P.orb(at(s * .048, .004, .132), .0125 if K.lod < 2 else .02))
        if K.lod < 2:
            ps.append(K.ball(at(s * .125, -.01, .0), .014, .032, .024, "seam", 6, 4, w="Head"))
    if K.lod < 2:
        ps.append(K.ball(at(0, -.022, .133), .022, .030, .020, "corpse", 8, 5, w="Head"))
        for x, l in ((-.042, .022), (-.015, .012), (.020, .018), (.045, .024)):
            ps.append(P.thorn(at(x, -.035, .128), at(x, -.035 - l, .132), .010, "Head", "wax"))
            ps.append(P.thorn(at(x * .9, -.092, .122), at(x * .9, -.092 + l * .8, .128), .009, "Head", "wax"))
        path = np.array([at(-.09, .085, .055), at(-.03, .11, .085), at(.03, .085, .11), at(.085, .035, .10)])
        ps.append(K.tube(path, .009, "seam", 5, w="Head", flat=.5))
        for t in np.linspace(.1, .9, K.n(6, 3)):
            k = t * (len(path) - 1)
            j = min(int(k), len(path) - 2)
            o, d = path[j] + (path[j + 1] - path[j]) * (k - j), unit(path[j + 1] - path[j])
            e = unit(np.cross(d, o - c)) * .022
            ps.append(K.tube([o - e, o + unit(o - c) * .013, o + e], .0045, "black", 3, w="Head"))
    return P.part([{**p, "v": c + (p["v"] - c) * 1.18 + (0, .07, .02)} for p in ps])


def grave_cross():
    """A stone cross from a grave as a hammer, a wooden haft bound to it with chains."""
    n = K.n(8, 6, 4)
    ps = [K.tube([(0, -.38, 0), (0, -.1, 0), (0, .26, 0)], [.036, .034, .042], "wood", n, w="hand_r")]

    def beam(a, b, r0, r1, up):
        return K.tube([a, b], [r0, r1], "stone", 4, w="hand_r", up=up, flat=.62, smooth=15)
    ps += [beam((0, .18, 0), (0, .76, 0), .085, .09, (.7071, 0, .7071)), beam((0, .76, 0), (0, 1.14, 0), .09, .12, (.7071, 0, .7071))]
    ps += [beam((0, .80, 0), (0, .80, s * .31), .08, .10, (.7071, .7071, 0)) for s in (-1, 1)]
    if K.lod == 2:
        return [P.weapon(merge(ps))]
    for q in (-1, 1):
        d = K.plate(P.round_outline(.085, K.n(12, 8, 5)), "stone", .006, .008, emblem="cross_st", w="hand_r")
        ps.append(move(d, facing((0, 1, 0), (q, 0, 0)), (q * .080, .80, 0), bone="hand_r"))
    a = np.linspace(0, 3.2 * np.pi, K.n(25, 13, 6))  # one chain wound up the haft onto the stone
    ps += chain(np.stack([np.sin(a) * .095, np.linspace(.22, .60, len(a)), np.cos(a) * .095], 1), .024, "hand_r", "mail")
    for t in (1, -1):
        ps += chain([(.09, .70, -t * .09), (.095, .80, 0), (.09, .90, t * .09)], .022, "hand_r", "mail")
    if K.lod < 2:  # cracks and a broken corner
        for q in (1, -1):
            ps.append(K.tube([(q * .068, .95, .03), (q * .075, 1.00, -.02), (q * .068, 1.05, .015), (q * .075, 1.12, -.02)], [.009, .007, .006, .002], "black", 3, w="hand_r"))
            ps.append(K.tube([(q * .06, .76, -.16), (q * .07, .82, -.20), (q * .06, .80, -.27)], [.008, .007, .002], "black", 3, w="hand_r"))
    return [P.weapon(merge(ps))]


def u07():
    """Abomination: a mountain of sewn dead flesh, a green lantern in the open chest, chains, a stone cross."""
    ps = [flesh()]
    for s, sg in (("l", 1), ("r", -1)):
        if K.lod < 2:
            x = np.array((sg * .60, 1.43, -.07))
            a = np.linspace(0, 2 * np.pi, K.n(15, 7))
            ps += chain(x + np.stack([.035 * sg * np.sin(a), np.cos(a) * .122, np.sin(a) * .122], 1), .028, "lowerarm_" + s)
    if K.lod < 2:
        seams = [[(-.20, 1.40, .14), (-.13, 1.30, .185), (-.10, 1.19, .262), (-.03, 1.08, .31)], [(.20, 1.55, .09), (.30, 1.47, .12), (.36, 1.40, .09)], [(.16, 1.42, .15), (.22, 1.30, .14), (.19, 1.16, .21)]]
        for i, path in enumerate(seams):  # stitches
            path, b = np.array(path), "clavicle_l" if i == 1 else "spine_02"
            ps.append(K.tube(path, .016, "seam", K.n(6, 4), w=b, flat=.5))
            m = K.n(8, 4) - 2 * (i == 1)
            for t in np.linspace(.08, .92, m):
                k = t * (len(path) - 1)
                j = min(int(k), len(path) - 2)
                o, d = path[j] + (path[j + 1] - path[j]) * (k - j), unit(path[j + 1] - path[j])
                e = unit(np.cross(d, (0, .15, 1))) * (.015 if i == 1 else .032)
                ps.append(K.tube([o - e, o + (0, 0, .024), o + e], .0065, "black", 3, w=b))
    # the open chest and the lantern hung in it
    ps += big_head()
    hole = K.plate([(-.11, -.16), (.11, -.16), (.135, .0), (.10, .14), (0, .18), (-.10, .14), (-.135, .0)], "black", .05, .0, rim="leather", w="spine_02")
    ps.append(move(hole, facing((0, 1, -.22), (0, 0, 1)), (0, 1.27, .212), bone="spine_02"))
    ps += P.part([{**p, "v": (p["v"] - (0, 1.24, .30)) * 1.0 + (-.12, 1.22, .35)} for p in lantern((0, 1.24, .30))], "gear")
    ps += chain([(-.13, 1.48, .18), (-.05, 1.45, .33), (0, 1.43, .355)], .024, "spine_03") + chain([(.13, 1.48, .18), (.05, 1.45, .33), (0, 1.43, .355)], .026, "spine_03")
    ps += chain([(.28, 1.60, .05), (.22, 1.42, .21), (.21, 1.22, .26), (.10, 1.02, .34), (-.12, .97, .31), (-.27, .97, .15)], .036, "spine_02")
    # one spiked shoulder of iron, on the thick arm
    q = P.pauldron("l", 1.75, 2, 0, "iron", "silver")
    ps += [{**p, "v": p["v"] + (.02, .035, 0)} for p in q]
    for i, a in enumerate((-.8, 0, .8)):
        o = np.array((.27, 1.47 + .22 * np.cos(a), -.06 + .22 * np.sin(a)))
        ps.append(P.thorn(o, o + np.array((.07, np.cos(a) * .15, np.sin(a) * .12)), .038, "clavicle_l", "silver"))
    ps += P.rags(.56, "cloth_t", 61, (.285, .27), (.29, .30), ((-.7, .65), (.95, 2.15), (2.35, 3.95), (4.2, 5.3)), y1=1.02)
    ps += [K.tube([(np.sin(a) * .285, .995 + .02 * np.cos(a), np.cos(a) * .265 + .012) for a in np.linspace(0, 2 * np.pi, K.n(19, 11, 7))], .030, "leather", K.n(6, 4, 3), w="pelvis", flat=.6, up=(0, 1, 0), caps=(False, False))]
    ps += [P.panel(.9, 1.9, 1.50, 1.24, (.27, .23), (.30, .24), "cloth_t", .10, 63, w=True, z=-.02)]
    ps[-1] = {**ps[-1], "w": trunk(ps[-1]["v"])}
    return ps + grave_cross()


# --- the leaders and the riders ------------------------------------------------------------------------------------------------
def gauntlets(mat="plate", claws=False):
    ps = []
    for s, q in SIDES:
        ps += M.hands(s, mat)
        if claws and K.lod == 0:
            for f in ("thumb", "index", "middle", "ring", "pinky"):
                j = [(necropolis2.RIG.fingers[f"{f}_0{i}_{s}"] @ necropolis2.RIG.bind[f"{f}_0{i}_{s}"])[:3, 3] for i in (2, 3)]
                d = unit(j[1] - j[0])
                ps.append(P.thorn(j[1], j[1] + d * .065, .010, "hand_" + s, "iron", 4))
    return ps


def plume_cloth(path, width, mat, w="Head"):
    return K.tube(path, [width * .4, width, width * .8, width * .08][:len(path)], mat, K.n(6, 4, 3), w=w, flat=.25, up=(1, 0, 0))


def banner(mat="banner_sk", x=.17, top=2.55):
    """A flag on the back of a leader, torn at the foot."""
    o, t = np.array((x * .4, 1.20, -.26)), np.array((x, top, -.34))
    ps = [K.tube([o, t], .016, "iron", K.n(6, 4, 3), w="spine_03"),
          K.tube([t + (-.06, -.05, 0), t + (.50, -.05, 0)], .012, "iron", K.n(5, 4, 3), w="spine_03"),
          P.thorn(t, t + (0, .17, 0), .035, "spine_03", "silver")]
    rng = np.random.default_rng(7)
    cols, rws = K.n(8, 5, 3), K.n(6, 4, 2)
    rows = []
    for i in range(rws):
        v = i / (rws - 1)
        y = np.full(cols, t[1] - .07 - .56 * v)
        if i == rws - 1:
            y += np.where(np.arange(cols) % 2, -.10, .03) * rng.uniform(.6, 1.3, cols)
        xs = x + np.linspace(0, .46, cols)
        rows.append(np.stack([xs, y, t[2] + .04 * np.sin(3 * v + np.linspace(0, 4.5, cols)) * (.3 + v)], 1))
    cloth_ = K.cloth(rows, mat, None, out=(0, 0, -1), w="spine_03", fit=True)
    ps.append(cloth_)
    return [P.free(keep(p), .45) for p in ps]


def iron_crown(r=.118, y=.125, h=.13, n=9, mat="iron", w="Head"):
    ps = [P.ring(mat, r, y, .012, w=w)]
    for i in range(K.n(n, n, 5)):
        a = 2 * np.pi * i / K.n(n, n, 5)
        b = HEAD + (np.sin(a) * r, y, np.cos(a) * r * 1.12)
        ps.append(P.thorn(b, b + (np.sin(a) * .02, h * (1 if i % 2 == 0 else .65), np.cos(a) * .02), .018, w, mat))
    return P.part(ps)


def organ_pipes():
    """A rank of organ pipes rising behind the shoulders."""
    ps = []
    n = K.n(11, 7, 5)
    for i in range(n):
        t = i / (n - 1) * 2 - 1
        x, top, z = t * .34, 2.22 - .34 * t * t - .05 * (i % 2), -.25 + .07 * t * t
        ps.append(K.tube([(x, 1.22, z), (x, top - .10, z), (x, top - .09, z), (x, top, z)], [.022, .026, .034, .031], "iron" if i % 2 else "bronze", K.n(8, 5, 4), w="spine_03", smooth=30))
        if K.lod == 0:
            ps.append(K.tube([(x, top - .20, z + .028), (x, top - .14, z + .028)], .009, "black", 4, w="spine_03"))
    for y in (1.40, 1.72):
        ps.append(K.tube([(t * .37, y - .04 * t * t, -.245 + .07 * t * t) for t in np.linspace(-1, 1, K.n(9, 5, 3))], .030, "wood", 4, w="spine_03"))
    return [P.free(keep(p), .4) for p in ps]


def knight_body(cloak_y=.30, seed=71, heavy=.004, spikes=3):
    """Black plate from the neck down, with tabard and cloak."""
    ps = P.plate_legs(heavy=heavy) + P.plate_arms(heavy=heavy) + P.cuirass(th=.032 + heavy) + P.tassets(n=3)
    ps += P.pauldron("l", 1.3, 3, spikes, long=.08) + P.pauldron("r", 1.3, 3, spikes, long=.08)
    ps += M.torso("mail", 0, rows=[(1.46, .036), (1.58, .016)])
    ps += tabard(.42, seed=seed) + P.cloak("cloth_t", "cloth_t", cloak_y, top=.23, wide=.42, z0=-.23, z1=-.40, tear=.18, seed=seed + 1)
    return ps


def u13():
    """Captain of the dead: a crowned skull, organ pipes on his back, a torn banner and a grave blade."""
    ps = knight_body(.34, 81) + P.part(P.skull(k=1.16)) + iron_crown(.118, .155, .22, 9, "silver") + organ_pipes()
    if K.lod < 2:
        small = [{**p, "v": (p["v"] - (0, 1.75, 0)) * .42 + (0, 1.0, .185)} for p in P.skull(eyes=False, k=1.0)]
        ps += [{**p, "w": np.tile(np.eye(len(BONES))[IDX["pelvis"]], (len(p["v"]), 1))} for p in small]
        ps.append(K.tube([(x, 1.04 - .05 * (1 - (x / .16) ** 2), .165) for x in np.linspace(-.16, .16, 7)], .012, "iron", 4, w="pelvis"))
    ps += banner(x=.22, top=2.62)
    ps.append(P.free(keep(P.kitted(S.place(bone_bow(max(K.lod, 1)), ON_BACK, "spine_03"))), .4))
    sword = P.blade(.96, .066, .34, .24, "silver", .14, 13)
    return ps + [P.weapon(sword), P.weapon(S.box((.028, .46, .012), "glow", (0, .46, 0)))]


def u13_rider():
    """The captain in the saddle."""
    ps = P.plate_legs(heavy=.004) + P.plate_arms(heavy=.004) + P.cuirass(th=.036) + P.tassets(n=2)
    ps += P.pauldron("l", 1.3, 3, 3, long=.08) + P.pauldron("r", 1.3, 3, 3, long=.08)
    ps += tabard(.60, seed=83, back=False) + P.cloak("cloth_t", "cloth_t", .72, top=.23, wide=.36, z0=-.23, z1=-.42, tear=.16, seed=84)
    ps += P.part(P.skull(k=1.16)) + iron_crown(.118, .155, .22, 9, "silver") + organ_pipes() + banner(x=.22, top=2.62)
    sword = P.blade(.96, .066, .34, .24, "silver", .14, 13)
    return ps + [P.weapon(sword), P.weapon(S.box((.028, .46, .012), "glow", (0, .46, 0)))]


def crown_helm():
    """A closed helm crowned with tall iron spires, green eyes in the slit."""
    ps = P.helm([(.001, .155), (.07, .14), (.122, .10), (.128, .0), (.118, -.09), (.14, -.155)], "plate", 1.12, caps=(False, False))
    ps += M.arch("black", .130, .150, .025, .026, -.9, .9)
    for s in (-1, 1):
        ps.append(P.orb(HEAD + (s * .038, .025, .148), .012 if K.lod < 2 else .022))
    ps.append(K.tube([HEAD + (0, .13, .13), HEAD + (0, .025, .157), HEAD + (0, -.12, .15)], .009, "silver", 4, w="Head"))
    return P.part(ps) + iron_crown(.122, .10, .25, 9, "iron")


def lance_of_chapel():
    """Strapped behind the saddle: a lance that ends in a little chapel, a pennant and a green flame."""
    x, z = -.34, -.30
    foot, top = np.array((-.22, .75, -.24)), np.array((x, 2.30, z))
    ps = [K.tube([foot, top], .022, "iron", K.n(7, 5, 3), w="spine_03")]
    house = K.revolve([(.001, .30), (.085, .24), (.085, .02), (.105, .0), (.03, -.05)], top, "stone", 4, w="spine_03", smooth=10, caps=(True, True))
    ps.append(house)
    ps.append(K.revolve([(.001, .66), (.03, .48), (.09, .31)], top, "plate", K.n(6, 5, 4), w="spine_03", smooth=20, caps=(True, False)))
    for i in range(4):
        a = np.pi / 4 + i * np.pi / 2
        o = top + (np.sin(a) * .09, .24, np.cos(a) * .09)
        ps.append(P.thorn(o, o + (0, .16, 0), .018, "spine_03", "silver"))
        a = i * np.pi / 2
        ps.append(S.rigid(S.rod(top + (np.sin(a) * .062, .07, np.cos(a) * .062), top + (np.sin(a) * .062, .18, np.cos(a) * .062), .017, .012, "glow", 4), "spine_03"))
    rows = [[top + (-.02 - .42 * u, -.08 - .16 * v * (1 - u) - .06 * u + .03 * np.sin(5 * u), .03 * np.sin(6 * u)) for u in np.linspace(0, 1, K.n(7, 4, 2))] for v in (0, 1)]
    ps.append(K.cloth(rows, "cloth_t", out=(0, 0, 1), w="spine_03"))
    ps += P.flame(top + (0, .60, 0), .24, .05, "spine_03")
    return [P.free(keep(p), .4) for p in ps]


def u08_rider():
    ps = P.plate_legs(heavy=.004) + P.plate_arms(heavy=.004) + P.cuirass(th=.034) + P.tassets(n=2)
    ps += P.pauldron("l", 1.28, 3, 3, long=.07) + P.pauldron("r", 1.28, 3, 3, long=.07)
    ps += tabard(.60, seed=91, back=False) + P.cloak("cloth_t", "cloth_t", .70, top=.23, wide=.34, z0=-.23, z1=-.40, tear=.18, seed=92)
    return ps + crown_helm() + lance_of_chapel() + [P.weapon(P.blade(.94, .064, .32, .22, "silver", .12, 5))]


# --- the horse of the dead ------------------------------------------------------------------------------------------------------
def horse_body():
    """The beast of horse.py, its own picture put away: a dark coat, bare bone legs and skull, barding, lanterns."""
    H, lod = necropolis2.HORSE, K.lod
    at = lambda b: H.at[H.i[b]]
    ps = H.flesh(lod, "hair", wild=False, locks=lod < 2)
    body = ps[0]
    v = body["v"].copy()
    for s in "lr":
        for a, b, c in (("fu_", "fl_", "ff_"), ("hu_", "hl_", "hf_")):
            chain_ = [at(c + s) - (0, .17, 0), at(c + s), at(b + s), at(a + s)]
            ys = [p[1] for p in chain_]
            hit = (v[:, 1] < ys[-1] - .10) & (v[:, 0] * (1 if s == "l" else -1) > 0) & ((v[:, 2] > 0) == (a == "fu_"))
            mid = np.stack([np.interp(v[:, 1], ys, [p[j] for p in chain_]) for j in (0, 2)], 1)
            k = np.where(v[:, 1] > .14, np.interp(v[:, 1], (.14, .25, .75, ys[-1] - .10), (.80, .42, .50, 1.0)), 1.0)
            v[hit, 0] = mid[hit, 0] + (v[hit, 0] - mid[hit, 0]) * k[hit]
            v[hit, 2] = mid[hit, 1] + (v[hit, 2] - mid[hit, 1]) * k[hit]
    body = {**body, "v": v}
    skin_ = v[body["f"]]
    c = v[body["f"]].mean(1)
    bare = (c[:, 1] < .92) | ((c[:, 2] > .98) & (c[:, 1] > 1.55))
    uv = body["uv"].copy()
    for hit, mat in ((bare, "bone"), (~bare, "velvet")):
        uv[hit] = K.uv(mat, K.box_local(v, body["f"][hit]))
    ps = [{**body, "uv": uv, "part": "body"}] + [P.kitted(p, hair="feather", black="black") for p in ps[1:]]
    head, neck, trunk_ = H.w("head"), H.w("neck"), H.w("body")
    for s, sx in (("l", 1), ("r", -1)):
        eye = S.lathe([(.001, -.022), (.026, 0), (.001, .022)], K.n(8, 5, 4), "glow", center=(sx * .104, 1.925, 1.222))
        ps.append({**eye, "w": head(eye["v"])})
        socket = K.ball((sx * .082, 1.925, 1.215), .034, .058, .062, "black", K.n(9, 6, 4), K.n(6, 4, 3))
        ps.append({**socket, "w": head(socket["v"])})
        if lod < 2:
            for a in ("fl_", "hl_", "ff_", "hf_"):  # knuckles of bare bone
                knob = K.ball(at(a + s), .062 if a[1] == "l" else .05, .06, .065, "bone", K.n(9, 6), K.n(5, 4))
                ps.append({**knob, "w": H.w(a + s)(knob["v"])})
    tack = H.tack(lod, "leather", "darksteel", y0=.62, tear=.30, seed=71, length=.62)
    ps += [P.kitted(p) for p in tack]

    def on(p, w):
        return {**p, "w": w(p["v"])}
    face = K.plate([(-.07, .24), (-.095, .02), (-.04, -.25), (.04, -.25), (.095, .02), (.07, .24)], "plate", .016, .03, rim="silver")
    ps.append(on(move(face, facing((0, .88, -.40), (0, .40, .88)), (0, 1.90, 1.325)), head))
    for i in range(K.n(3, 2, 0)):
        ps.append(on(P.thorn((0, 2.04 - .10 * i, 1.24 + .05 * i), (0, 2.15 - .10 * i, 1.37 + .05 * i), .022, "spine_03", "silver"), head))
    if lod < 2:
        for i in range(K.n(4, 2)):  # lames over the neck
            t = i / K.n(4, 2)
            o = np.array((0, 1.55 + .42 * t, .66 + .36 * t))
            a = np.linspace(-1.75, 1.75, K.n(11, 7))
            d = unit(np.array((0, .42, .36)))
            side, up = np.array((1.0, 0, 0)), np.cross(d, (1.0, 0, 0))
            up = up if up[1] > 0 else -up
            rays = np.sin(a)[:, None] * side + np.cos(a)[:, None] * up
            rows = []  # laid on the neck itself: nothing stands off it
            for q, e in ((0, .022), (.15, .012)):
                r = K.radius(skin_, o + d * q, rays)
                rows.append(o + d * q + rays * (np.where(r > 0, r, .11) + e)[:, None])
            ps.append(on(K.cloth(rows, "plate", out=None, w="spine_03", smooth=30), neck))
            ps.append(on(K.tube(rows[0], .009, "silver", 4, w="spine_03", caps=(False, False)), neck))
        for sx, up in ((0, 0), (-.03, -.09), (.03, -.09)):  # black plumes
            path = [(sx, 2.07, 1.08), (sx * 2, 2.30 + up, 1.02), (sx * 3, 2.31 + up, .86), (sx * 3.5, 2.14 + up, .76)]
            ps.append(on(plume_cloth(path, .10, "black", "spine_03"), head))
    for sx in (-1, 1):  # lanterns at the saddle
        c = np.array((sx * .46, .98, .12))
        lamp = lantern(c)
        ps += [on({**p, "v": c + (p["v"] - c) * .62}, trunk_) for p in lamp]
        ps.append(on(K.tube([c + (0, .12, 0), (sx * .36, 1.36, .10)], .010, "iron", 3, w="spine_02"), trunk_))
    return ps


def rider(fn):
    def make(lod):
        K.lod, K.count = lod, 0
        horse = horse_body()
        K.lod = lod
        return [clean(p) for p in horse + list(necropolis2.HORSE.mount(fn()))]

    def arms(lod):
        K.lod, K.count = 0, 0
        return fn()
    return make, arms


# --- the pikeman -----------------------------------------------------------------------------------------------------------------
def grave_hat():
    """A wide iron hat like the roof of a chapel, a cross on top."""
    ps = P.helm([(.001, .26), (.05, .20), (.095, .12), (.128, .065)], "plate", 1.1, caps=(False, False))
    ps += P.helm([(.125, .075), (.215, .035), (.222, .020), (.13, .045)], "iron", 1.1, caps=(False, False))
    ps.append(P.ring("silver", .218, .028, .010, 1.1))
    for p0, p1 in (((0, .25, 0), (0, .40, 0)), ((-.05, .35, 0), (.05, .35, 0))):
        ps.append(K.tube([HEAD + p0, HEAD + p1], .014, "silver", 4, w="Head"))
    return P.part(ps)


def ossuary_shield():
    """As tall as the man: black iron, a rim of bones, a great skull."""
    outline = [(-.22, -.92), (.22, -.92), (.34, -.55), (.34, .58), (.20, .84), (0, 1.00), (-.20, .84), (-.34, .58), (-.34, -.55)]
    board = K.plate(outline, "shield_sk", .045, .05, rim="iron", back="wood", w="lowerarm_l", emblem="shield_sk")
    ps = [move(board, at=(0, 0, 0))]
    if K.lod < 2:
        for x in (-.285, .285):
            for y0 in (-.52, -.13, .26):
                ps.append(K.tube([(x, y0, .022), (x, y0 + .03, .03), (x, y0 + .15, .022), (x, y0 + .27, .03), (x, y0 + .30, .022)], [.028, .038, .017, .038, .028], "bone", K.n(7, 4), w="lowerarm_l", flat=.7))
        for y in (-.68, .66):
            ps.append(K.tube([(-.24, y, .035), (0, y, .062), (.24, y, .035)], .018, "iron", 4, w="lowerarm_l"))
    return merge(ps)


def pike():
    lo, hi = -4.2 * .24, 4.2 * .76
    head = hi - .56
    ps = [K.tube([(0, lo, 0), (0, 0, 0), (0, head, 0)], [.022, .023, .019], "wood", K.n(8, 5, 3), w="hand_r")]
    ps.append(K.tube([(0, head, 0), (0, head + .10, 0), (0, head + .17, 0), (0, head + .34, 0), (0, hi, 0)], [.022, .062, .026, .040, .001], "silver", 4, w="hand_r", flat=.3, up=(1, 0, 0), smooth=15))
    for s in (-1, 1):
        ps.append(K.tube([(0, head + .06, 0), (0, head + .02, s * .10), (0, head - .12, s * .14)], [.018, .016, .001], "iron", K.n(5, 4, 3), w="hand_r", up=(1, 0, 0)))
    ps.append(K.tube([(0, head - .14, 0), (0, head, 0)], [.032, .028], "iron", K.n(7, 5, 3), w="hand_r"))
    return merge(ps)


def u17():
    """Bone pikeman: a skull under a chapel-roof hat, plate over the chest, a pike and a shield of bones."""
    rig = necropolis2.RIG
    if "pike_idle" not in rig.made:
        pikemen.clips(rig)
    ps = P.skeleton(glow=True, chest=K.lod < 2, upper="lr", fore="lr", hands="lr") + grave_hat()
    ps += P.pauldron("l", 1.12, 3, 2, "plate", "silver") + P.pauldron("r", 1.12, 3, 2, "plate", "silver")
    ps += M.torso("plate", 0, rows=[(1.22, .030), (1.33, .040), (1.44, .034), (1.50, .012)], ridge=.015) + M.torso("mail", 0, rows=[(1.14, .022), (1.23, .028)])
    for s, _ in SIDES:
        ps += M.legging(s, "plate", .11, .52, .012, ridge=.010) + M.cop(s, "knee", "plate", .06, "silver") + M.foot_shell(s, "leather", .010, .05)
        ps += M.sleeve(s, "plate", .50, .69, .012)
    ps += M.belt(1.03, .034, "leather", .06, "silver") + tabard(.46, "cloth_t", 101, True, .50) + P.capelet("cloth_t", 1.40, .22, .05, seed=102)
    if K.lod < 2:
        ps += M.patch("cross_t", -.09, .09, 1.24, 1.42, .058, 1, 5, 5)

    def stand(joint, turn=.22):
        hand, m = joint("hand_l"), np.eye(4)
        m[:3, :3] = [[np.cos(turn), 0, np.sin(turn)], [0, 1, 0], [-np.sin(turn), 0, np.cos(turn)]]
        m[:3, 3] = (max(hand[0] + .10, .33), pikemen.TALL + .02, hand[2] + .11)
        return m
    ps += [P.free(keep(p), .3) for p in held(rig, "N-U17", [ossuary_shield()], "lowerarm_l", "spear_idle", 0, stand)]
    return ps + [P.weapon(pike())]


# --- Dracula -----------------------------------------------------------------------------------------------------------------------
def head_of_count():
    """His head comes from heroes.py (painted on the hero's sheet): swap it there."""
    return P.part(P.hero_head(heroes.count_head(K.lod)), "head")


def count_collar():
    """High collar, black outside and blood red within, its edge in gold points."""
    rows = []
    for t in np.linspace(0, 1, K.n(6, 4, 2)):
        r = []
        for u in np.linspace(-1, 1, K.n(25, 13, 7)):
            a, b, k = np.pi + u * 2.45, np.pi + u * 1.95, abs(u)
            lo = np.array((.130 * np.sin(a), 1.462 - .015 * k, .115 * np.cos(a) - .028))
            top = np.array(((.18 + .14 * k ** 2) * np.sin(b), 1.70 + .10 * k ** 2.5, (.18 + .02 * k) * np.cos(b) - .045))
            q = lo + (top - lo) * t
            r.append(q + np.array((np.sin(b), 0, np.cos(b))) * -.022 * np.sin(np.pi * t))
        rows.append(r)
    r = np.array(rows)
    ps = [K.cloth(r, "velvet", None, out=(0, 0, -1), w="spine_03"), K.cloth((r * (.95, 1, .95) + (0, .002, -.002))[:, ::-1], "blood", out=(0, 0, 1), w="spine_03")]
    if K.lod < 2:
        edge = r[-1]
        ps.append(K.tube(edge, .010, "bronze", K.n(5, 3), w="spine_03", caps=(False, False)))
        for i in range(1, len(edge) - 1, K.n(3, 2)):
            d = unit(edge[i] - r[-2][i])
            ps.append(P.thorn(edge[i], edge[i] + d * .075, .018, "spine_03", "bronze", 4))
    return [keep(p) for p in ps]


def bat_pauldron(s, q):
    """Shoulder of black lames under a bat's wing."""
    ps = P.pauldron(s, 1.22, 3, 0, "plate", "silver")
    wing = [(.00, -.02), (.06, .085), (.13, .13), (.25, .135), (.215, .07), (.20, .015), (.155, .035), (.145, -.035), (.095, -.01), (.065, -.075), (.03, -.04)]
    if K.lod < 2:
        base = K.plate([(q * x, y) for x, y in wing][::int(q)], "plate", .014, .008, rim="silver", w="spine_03")
        ps.append(move(base, facing((q * -.35, 1, 0), (0, .25, 1)), (q * .17, 1.585, -.03), bone="clavicle_" + s))
    return ps


def u12():
    """Dracula: black armour with bat-wing shoulders, red-lined collar and cape, gold chains, a red sash, a long thin sword."""
    straighten(necropolis2.RIG)  # the clips are made by now, and not yet written
    ps = head_of_count() + iron_crown(.098, .172, .10, 11, "iron")
    ps += P.plate_legs() + M.torso("velvet", .012)
    ps += M.torso("plate", 0, rows=[(1.10, .026), (1.20, .030), (1.33, .040), (1.43, .034), (1.49, .014)], ridge=.018)
    for s, q in SIDES:
        ps += M.sleeve(s, "velvet", .14, .70, .012) + M.sleeve(s, "plate", .48, .70, 0, rows=[(.48, .022), (.54, .030), (.64, .018), (.70, .028)]) + M.cop(s, "elbow", "plate", .058)
        ps += bat_pauldron(s, q)
        if K.lod < 2:
            ps += M.sleeve(s, "blood", .66, .71, .030) + M.sleeve(s, "bronze", .475, .49, .032)
    ps += gauntlets("plate", True) + M.torso("mail", 0, rows=[(1.46, .030), (1.55, .012)])
    # the coat: open in front, gold along the edges, red lapels
    ps += [P.panel(a0, a1, 1.02, .34, (.165, .15), (.25, .24), "velvet", .10, 111 + i, most=.8) for i, (a0, a1) in enumerate(((.55, 1.7), (1.7, 3.14), (3.14, 4.58), (4.58, 5.73)))]
    for s, q in SIDES:
        if K.lod < 2:
            rows = [[(q * x, y, P_front(x, y) + .062) for x in np.linspace(a, b, 3)][::int(q)] for y, a, b in ((1.05, .045, .075), (1.20, .05, .10), (1.34, .045, .15), (1.46, .035, .13))]
            ps.append(K.cloth(rows, "blood", out=(0, 0, 1), w="body", gap=.004))
            ps.append(K.tube([r[-1 if q > 0 else 0] for r in rows], .007, "bronze", 4, w="spine_02", caps=(False, False)))
        ps.append(draped(K.tube([(q * x, y, z) for x, y, z in ((.085, 1.0, .165), (.11, .72, .19), (.15, .36, .215))], .009, "bronze", K.n(5, 4, 3), w="pelvis"), .34, 1.03, .8))
    # sash and its hanging end
    ps += M.torso("blood", 0, rows=[(.96, .040), (1.01, .050), (1.08, .040)])
    ps += hang_end()
    if K.lod < 2:  # cravat, gem, chains
        for i, (y0, y1, w) in enumerate(((1.34, 1.50, .032), (1.41, 1.52, .045))):
            rows = [[(x * w * (.6 + .4 * t), y0 + (y1 - y0) * t - .03 * (1 - abs(x)) * (1 - t), P_front(x * w, y0 + (y1 - y0) * t) + .058 + i * .008) for x in np.linspace(-1, 1, K.n(7, 4))] for t in (1, .5, 0)]
            ps.append(K.cloth(rows, "wax", out=(0, 0, 1), w="spine_03", gap=.004))
        ps.append(lit(K.ball((0, 1.475, P_front(0, 1.475) + .085), .024, .030, .016, "blood", 8, 5, w="spine_03"), .45))
        for y, d, w in ((1.40, .07, .16), (1.45, .06, .10)):
            path = [(x, y - d * (1 - (x / w) ** 2), P_front(x, y - d * (1 - (x / w) ** 2)) + .066) for x in np.linspace(-w, w, K.n(9, 5))]
            ps += P.chain(path, .011, "spine_03", "bronze")
        ps += P.chain([(x, 1.0 - .09 * (1 - (x / .18) ** 2), .20 - .9 * x * x) for x in np.linspace(-.18, .18, K.n(9, 5))], .012, "pelvis", "silver")
    ps += count_collar()
    ps += P.cloak("velvet", "blood", .14, top=.26, wide=.60, z0=-.22, z1=-.46, tear=.10, seed=113, y1=1.50, curl=.8, folds=.055)
    # the sword: bats' wings for a guard, a red line down the black blade
    ps.append(P.weapon(P.blade(1.02, .062, .10, .24, "silver", 0, 1, "iron")))
    ps.append(P.weapon(lit(K.tube([(0, .18, 0), (0, .80, 0)], [.014, .004], "blood", 4, w="hand_r"), .4)))
    for s in (-1, 1):
        wing = [(0, -.03), (s * .09, -.02), (s * .17, .05), (s * .185, .14), (s * .13, .07), (s * .10, .09), (s * .075, .03), (s * .04, .05), (0, .035)]
        if K.lod < 2:
            g = K.plate(wing[::s], "iron", .014, .004, rim="silver", w="hand_r")
            ps.append(P.weapon(move(g, facing((0, 1, 0), (1, 0, 0)), (.008, .13, 0))))
    return ps


def P_front(x, y):
    """How far forward the chest of the man lies at (x, y)."""
    r = K.radius(M.trunk, np.array((x, y, -.022)), np.array([(0, 0, 1.0)]))[0]
    return max(r, .08) - .022


def hang_end():
    """The free end of the sash at his right hip."""
    rows = [[(-.10 - .02 * t + u * (.030 + .02 * t), 1.0 - .44 * t - (.04 if t == 1 and u > 0 else 0), .185 + .045 * t + .008 * np.cos(u * 4)) for u in np.linspace(-1, 1, K.n(5, 3, 2))] for t in np.linspace(0, 1, K.n(5, 3, 2))]
    return [draped(K.cloth(rows, "blood", out=(0, 0, 1)), .5, 1.03, .8)]


UNITS_ = (("N-U01", "Skeleton", u01), ("N-U02", "Bone Spearman", u02), ("N-U03", "Skeleton Archer", u03), ("N-U04", "Bone Crossbowman", u04),
          ("N-U05", "Grave Knight", u05), ("N-U06", "Dread Guard", u06), ("N-U07", "Abomination", u07),
          ("N-U08", "Black Knight", u08_rider), ("N-U12", "Dracula", u12), ("N-U13", "Captain of the Dead", u13), ("N-U13r", "Captain of the Dead on his horse", u13_rider), ("N-U17", "Bone Pikeman", u17))
HORSES = ("N-U08", "N-U13r")
BUDGETS = {"N-U07": (9000, 2200, 700), "N-U12": (10000, 2600, 800), "N-U13": (9000, 2200, 800), "N-U17": (9000, 2200, 700), "N-U13r": (7600, 2700, 900), "N-U08": (7200, 2500, 800)}


def clean(p):
    """Faces without area are dropped: they have no normal, and the bake of shade crashes on some of them."""
    t = p["v"][p["f"]]
    ok = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) > 2e-8
    return p if ok.all() else {**p, "f": p["f"][ok], "uv": p["uv"][ok], "tint": p["tint"][ok]}


def maker(fn):
    def make(lod):
        K.lod, K.count = lod, 0
        ps = fn()
        if lod == 2:  # far away: small things are not seen
            ps = [p for p in ps if "keep" in p or "part" in p or np.ptp(p["v"], axis=0).max() > .24]
        return [clean(p) for p in ps]
    return make


bake.HEIGHT = 6 * bake.CELL  # eighteen units of the dead, three in a row

def straighten(rig):
    """The count stands with his legs straight under him: the borrowed stance of his clips crosses them."""
    for clip, (frames, loop) in list(rig.made.items()):
        if not clip.startswith("count_"):
            continue
        frames = frames.copy()
        for g in frames:
            shift = (g[IDX["pelvis"], :3, 3] - rig.bind["pelvis"][:3, 3]) * (1, 0, 1)
            for b in (f"{q}_{s}" for q in ("thigh", "calf", "foot", "ball") for s in "lr"):
                g[IDX[b], :3, :3] = rig.bind[b][:3, :3]
                g[IDX[b], :3, 3] = rig.bind[b][:3, 3] + shift
        rig.made[clip] = (frames, loop)


if __name__ == "__main__":
    with open(U.OUT + "/meta.json") as f:
        OLD = json.load(f)["units"]

    def entry(uid):
        name, fn = next((n, f) for i, n, f in UNITS_ if i == uid)
        states = [s.split("_", 1)[1] for s in OLD[uid]["states"][:6]]  # the same movements as before
        u = dict(name=name, extra={"kit": True}, source="Generated bones, armour and weapons (assets_src/units/kit), picture from two sheets made with Gemini; animations Quaternius (CC0), adapted")
        if uid in HORSES:
            make, arms = rider(fn)
            u |= dict(beast=necropolis2.HORSE, make=make, arms=arms, states=necropolis2.HORSE_STATES)
            return u | ({"budget": BUDGETS[uid]} if uid in BUDGETS else {})
        return u | dict(make=maker(fn), states=states, budget=BUDGETS.get(uid, (9000, 2000, 500)))
    build.run("Necropolis", necropolis2.RIG, [i for i, *_ in UNITS_], entry)
