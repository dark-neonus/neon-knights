"""The seven foot units of the dead (N-U01..N-U07): skeletons, armoured dead and the abomination, on the kit:
scripts/kit_units.sh necropolis [ids]. Run after scripts/races.sh necropolis, which makes the older look of these units."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import necropolis2
from common import U, S, IDX, BONES, write, keep, trunk, aim, sweep
from necropolis import rusted_sword, bone_bow
from more import crossbow, lit, burning
from giants import man_segs
from body import body_of
from giant_bodies import Abomination
from kit import bake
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


UNITS_ = (("N-U01", "Skeleton", u01), ("N-U02", "Bone Spearman", u02), ("N-U03", "Skeleton Archer", u03), ("N-U04", "Bone Crossbowman", u04),
          ("N-U05", "Grave Knight", u05), ("N-U06", "Dread Guard", u06), ("N-U07", "Abomination", u07))
BUDGETS = {"N-U07": (9000, 2200, 700)}


def clean(p):
    """Faces without area are dropped: they have no normal, and the bake of shade crashes on some of them."""
    t = p["v"][p["f"]]
    ok = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) > 2e-8
    return p if ok.all() else {**p, "f": p["f"][ok], "uv": p["uv"][ok], "tint": p["tint"][ok]}


def maker(fn):
    def make(lod):
        K.lod, K.count = lod, 0
        ps = fn()
        if lod == 1:  # nothing may hang lower than the soles: the pose would lift the man to it
            low = min(p["v"][:, 1].min() for p in ps)
            print("lowest", fn.__name__, round(float(low), 3), flush=True)
        if lod == 2:  # far away: small things are not seen
            ps = [p for p in ps if "keep" in p or "part" in p or np.ptp(p["v"], axis=0).max() > .24]
        return [clean(p) for p in ps]
    return make


if __name__ == "__main__":
    meta = json.load(open(U.OUT + "/meta.json"))
    units = {}
    for cell, (uid, name, fn) in enumerate(UNITS_):
        states = [s.split("_", 1)[1] for s in meta["units"][uid]["states"][:6]]  # the same movements as before
        units[uid] = dict(name=name, make=maker(fn), pack=lambda ps, lod, i=cell: bake.pack(ps, lod, U.OUT + "/kit_shade.png", i), states=states,
                          budget=BUDGETS.get(uid, (9000, 2000, 500)), extra={"kit": True},
                          source="Generated bones, armour and weapons (assets_src/units/kit), picture from two sheets made with Gemini; animations Quaternius (CC0), adapted")
    if len(sys.argv) <= sys.argv.index("--") + 2:
        sys.argv += list(units)  # only these: every other unit, weapon and clip stays
    write(U.OUT, "Necropolis", necropolis2.RIG, None, None, units, {}, None)
