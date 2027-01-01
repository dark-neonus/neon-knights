"""The seven foot units of the dead (N-U01..N-U07): skeletons, armoured dead and the abomination, on the kit:
scripts/kit_units.sh necropolis [ids]. Run after scripts/races.sh necropolis, which makes the older look of these units."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import necropolis2
import atlas
import heroes
import pikemen
from heroes import sculpt, ell, cap, join, carve, mirrored
from common import FORMS, U, S, IDX, BONES, keep, trunk, aim, sweep, held
from necropolis import rusted_sword, bone_bow
from more import crossbow, lit, burning
from giants import man_segs
from body import body_of
from giant_bodies import Abomination
from kit import build
from kit import stubs
from folk import ON_BACK, WORK
from flyers import FLYER, Vampire
from common import B, skin
from kit import necropolis_parts as P
from kit import necropolis_beast, beast_pack
import giants
from kit.core import bowstring, merge, move, facing, draped, unit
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
    ps += P.rags(.68, seed=3, r0=(.165, .13), r1=(.22, .20)) + P.thigh_cloth(.64, seed=4) + P.cord(1.0, .17, .135) + P.cord(.975, .173, .138, .012)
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


def hood():
    """One deep hood, a clean opening round the bird skull."""
    n = K.n(23, 13, 7)
    rows = []
    for y, rx, rz, z, gap in ((.262, .012, .03, -.06, 1.0), (.238, .095, .125, -.022, .95), (.18, .140, .185, -.012, .92), (.085, .155, .195, -.015, .90), (-.02, .145, .175, -.03, .82), (-.11, .140, .150, -.045, .62), (-.19, .20, .175, -.05, .45)):
        a = np.linspace(gap, 2 * np.pi - gap, n)
        rows.append(np.stack([np.sin(a) * rx, np.full(n, HEAD[1] + y), np.cos(a) * rz + z], 1))
    rows = np.array(rows)
    ps = [K.cloth(rows, "cloth_d", "black", out=None, w="Head", gap=.010, smooth=80)]
    if K.lod < 2:
        for c in (0, -1):
            ps.append(K.tube(rows[1:, c], .011, "feather2", K.n(5, 3), w="Head", caps=(False, False)))
    return P.part(ps)


def quiver(foot, way, bone, n, length):
    """A leather quiver with its arrows standing out of it."""
    foot, way = np.array(foot, float), unit(np.array(way, float))
    side = unit(np.cross(way, (0, 0, 1.0)))
    front = np.cross(side, way)
    at = lambda x, y, z=0: foot + side * x + way * y + front * z
    ps = [K.tube([at(0, 0), at(0, length * .3), at(0, length * .93), at(0, length)], [.040, .055, .066, .076], "leather", K.n(8, 5, 4), w=bone)]
    if K.lod < 2:
        for y in (.18, .86):
            ps.append(K.tube([at(0, length * y), at(0, length * y + .03)], [.072 if y > .5 else .058] * 2, "iron", K.n(8, 5), w=bone))
    for i in range(K.n(n, n, 3)):
        a = i * 2.4
        x, z, h = np.cos(a) * .042, np.sin(a) * .032, length + .12 + .05 * (i % 3)
        ps.append(K.tube([at(x * .5, length * .8, z * .5), at(x * 1.5, h, z * 1.5)], .008, "wood", 3, w=bone))
        ps.append(K.tube([at(x * 1.35, h - .10, z * 1.35), at(x * 1.5, h - .05, z * 1.5), at(x * 1.65, h + .03, z * 1.65)], [.008, .030, .004], "wax" if i % 3 else "rag", 4, w=bone, flat=.3))
    return [P.free(p, .35) for p in ps]


def u03():
    """Skeleton archer: raven-skull hood, black feather mantle, bone bow, green arrows."""
    ps = P.skeleton(glow=False, head=False)
    ps += P.skull(eyes=False, k=1.1) + raven_head()
    ps += P.rags(.66, seed=11, r0=(.165, .13), r1=(.22, .20)) + P.thigh_cloth(.63, seed=12) + P.cord(1.0, .17, .135) + wraps("l", .12, .24) + wraps("r", .12, .24)
    ps += hood()
    for tier, (y, rx, rz, L, m) in enumerate(((1.555, .235, .17, .24, 13), (1.475, .285, .215, .34, 13), (1.36, .24, .215, .26, 9))):
        m = K.n(m, m * 2 // 3, m // 3 + 1)
        for i in range(m):
            a = (.75 if tier < 2 else 1.9) + (2 * np.pi - (1.5 if tier < 2 else 3.8)) * (i + .5) / m
            at = np.array((np.sin(a) * rx, y, np.cos(a) * rz - .035))
            out = np.array((np.sin(a), .5, np.cos(a)))
            ps.append(P.feather(at, (np.sin(a) * .55, -1, np.cos(a) * .35), out, L * (1.15 if i % 2 else .9), .12 if K.lod == 0 else .2, "feather2" if (i + tier) % 3 == 0 else "feather"))
    ps += quiver((-.12, 1.22, -.28), (-.42, 1, -.08), "spine_03", 6, .54) + quiver((-.24, .93, -.11), (-.35, 1, -.45), "pelvis", 4, .40)
    bow = P.kitted(S.place(bone_bow(K.lod, string=False), U.GL, "hand_l"))
    ps.append(P.free(keep(P.kitted(bowstring((0, -.737, -.018), (0, .737, -.018)))), .3))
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
    ps += P.rags(.68, seed=21, r0=(.165, .13), r1=(.22, .20)) + P.thigh_cloth(.64, seed=22) + P.cord(1.0, .17, .135) + P.cord(.97, .175, .14, .012)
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


def square(y0, y1, half0, half1, mat, z=0.0):
    """A block with four flat sides facing front, back and sides."""
    c = HEAD + (0, 0, z)
    return K.tube([c + (0, y0, 0), c + (0, y1, 0)], [half0 * 1.4142, half1 * 1.4142], mat, 4, w="Head", up=(.7071, 0, .7071), smooth=12, caps=(True, True))


def spire_helm():
    """A helmet like a cathedral tower: four flat walls, buttresses with pinnacles, pointed gables, a rose window over lancets,
    a steep four-sided spire with a cross."""
    h = .122
    ps = [square(-.155, -.11, .140, .132, "iron"), square(-.11, .20, h, h, "plate"), square(.20, .235, .140, .140, "iron")]
    ps.append(square(.235, .70, .100, .004, "plate"))
    for x in (-h, h):
        for z in (-h, h):
            ps.append(square_at(x, z, -.14, .25, .026, .022, "iron"))
            ps.append(square_at(x, z, .25, .40, .024, .001, "silver" if z > 0 else "iron"))
    for k in range(4):
        q = k * np.pi / 2
        out = np.array((np.sin(q), 0, np.cos(q)))
        gable = K.plate([(-.105, -.02), (.105, -.02), (0, .175)], "iron", .016, .002, rim="silver", w="Head")
        ps.append(move(gable, facing((0, 1, 0), out), HEAD + out * (h + .012) + (0, .235, 0), bone="Head"))
        if k and K.lod < 2:  # tall windows on the other walls
            side = np.cross((0, 1.0, 0), out)
            for x in (-.04, .04):
                o = HEAD + out * (h + .004) + side * x
                ps.append(S.rigid(S.rod(o + (0, -.04, 0), o + (0, .12, 0), .011, .003, "glow", 4), "Head"))
    front = HEAD + (0, .105, h + .004)
    n = K.n(16, 10, 6)
    disc = S.rigid(S.lathe([(.001, -.006), (.066, -.002), (.001, .008)], n, "glow", center=(0, 0, 0)), "Head")
    m = np.eye(4)
    m[:3, :3] = [[1, 0, 0], [0, 0, -1], [0, 1, 0]]
    m[:3, 3] = front
    ps.append(P.free(S.place(disc, m, "Head"), .6))
    a = np.linspace(0, 2 * np.pi, n + 1)
    ps.append(K.tube(front + np.stack([np.sin(a) * .070, np.cos(a) * .070, 0 * a + .006], 1), .012, "silver", K.n(5, 4, 3), w="Head", caps=(False, False)))
    if K.lod < 2:
        for i in range(8):
            b = i * np.pi / 4
            ps.append(K.tube([front + (0, 0, .013), front + (np.sin(b) * .068, np.cos(b) * .068, .010)], .0055, "iron", 3, w="Head"))
    for x, top in ((-.052, -.005), (0, .022), (.052, -.005)):
        o = HEAD + (x, -.10, h + .008)
        ps.append(S.rigid(S.rod(o, (o[0], HEAD[1] + top, o[2]), .016, .004, "glow", K.n(6, 4, 3)), "Head"))
    for p0, p1 in (((0, .68, 0), (0, .84, 0)), ((-.05, .785, 0), (.05, .785, 0))):
        ps.append(K.tube([HEAD + p0, HEAD + p1], .013, "silver", 4, w="Head", up=(0, 0, 1)))
    return P.part(ps)


def square_at(x, z, y0, y1, half0, half1, mat):
    c = HEAD + (x, 0, z)
    return K.tube([c + (0, y0, 0), c + (0, y1, 0)], [half0 * 1.4142, half1 * 1.4142], mat, 4, w="Head", up=(.7071, 0, .7071), smooth=12, caps=(True, True))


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


TALL = .13  # how far the guard's crown sits above a man's


def chain_veil():
    """No face: chains hang from the crown in front, two faint lights behind them; a hood falls from the crown into the cloak."""
    o = HEAD
    ps = [K.revolve([(.001, .25), (.075, .23), (.090, .12), (.088, 0), (.078, -.09), (.045, -.13)], o, "black", K.n(12, 8, 5), rz=1.12, w="Head", caps=(True, True))]
    n = (11, 8, 5)[K.lod]
    for i in range(n):
        a = -1.05 + 2.1 * i / (n - 1)
        low = -.24 - .14 * np.cos(a) - .025 * (i % 2)
        path = [o + (np.sin(a) * r, y, np.cos(a) * r * 1.12 + z) for r, y, z in ((.104, .23, 0), (.110, .10, .004), (.112, -.05, .012), (.128, -.14, .030), (.135, low, .075))]
        ps += chain(path, .0140 if K.lod < 2 else .026, "Head", "silver" if i % 2 == 0 else "iron")
    if K.lod < 2:
        for s in (-1, 1):
            ps.append(P.orb(o + (s * .034, .045, .118), .011))
    m = K.n(19, 11, 7)
    rows = []
    for y, rx, rz, z, gap in ((.250, .112, .125, -.004, 1.05), (.14, .135, .150, -.018, 1.05), (0, .140, .155, -.028, 1.10), (-.11, .165, .165, -.045, 1.10), (-.20, .25, .185, -.065, 1.15), (-.31, .30, .20, -.075, 1.30)):
        a = np.linspace(gap, 2 * np.pi - gap, m)
        rows.append(np.stack([np.sin(a) * rx, np.full(m, HEAD[1] + y), np.cos(a) * rz + z], 1))
    hood_ = P.creased(K.cloth(np.array(rows), "cloth_t", "cloth_d", out=None, w="Head", gap=.010, smooth=75), m)
    low = np.clip((HEAD[1] - .08 - hood_["v"][:, 1]) / .14, 0, 1)[:, None]
    w = np.zeros((len(hood_["v"]), len(BONES)))
    w[:, IDX["Head"]], w[:, IDX["spine_03"]] = 1 - low[:, 0], low[:, 0]
    ps.append(P.free({**hood_, "w": w}, .25))
    return P.part(ps)


def candle_crown():
    ps = P.helm([(.112, .09 + TALL), (.116, .12 + TALL), (.126, .165 + TALL), (.098, .16 + TALL)], "iron", 1.1, caps=(False, False))
    ps.append(P.ring("bronze", .120, .11 + TALL, .014))
    n = (7, 7, 5)[K.lod]
    for i in range(n):
        a = 2 * np.pi * i / n
        h = .11 + .06 * (i % 3) + (.08 if i == 0 else 0)
        b = HEAD + (np.sin(a) * .095, .13 + TALL, np.cos(a) * .106)
        ps.append(K.tube([b, b + (0, h * .6, 0), b + (0, h, 0)], [.030, .025, .025], "wax", K.n(8, 5, 3), w="Head"))
        if K.lod < 2:
            ps.append(K.tube([b + (.018, h + .005, 0), b + (.026, h - .05, 0)], [.011, .004], "wax", 4, w="Head"))
        ps += P.flame(b + (0, h - .005, 0), .065, .017, "Head")
    for i in range(n):
        a = 2 * np.pi * (i + .5) / n
        b = HEAD + (np.sin(a) * .116, .15 + TALL, np.cos(a) * .130)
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
def smoothed(v, f, rounds):
    """Lumps run into each other: every point moves towards its neighbours (grown and shrunk in turn, so nothing gets thin)."""
    _, ids = np.unique(np.round(v, 4), axis=0, return_inverse=True)
    ids = ids.ravel()
    n = ids.max() + 1
    p = np.zeros((n, 3))
    p[ids] = v
    e = ids[f][:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)
    e = np.vstack([e, e[:, ::-1]])
    deg = np.maximum(np.bincount(e[:, 0], minlength=n), 1)[:, None]
    for i in range(rounds * 2):
        mean = np.zeros_like(p)
        np.add.at(mean, e[:, 0], p[e[:, 1]])
        p += (.55 if i % 2 == 0 else -.57) * (mean / deg - p)
    return p[ids]


def flesh():
    p = body_of(Abomination, "own2", man_segs(.09, .10, .18)).levels()[K.lod]
    v = smoothed(p["v"], p["f"], (14, 8, 3)[K.lod])
    p = {k: q for k, q in p.items() if k != "nor"} | {"v": v}
    return {**p, "uv": K.uv("corpse", K.box_local(v, p["f"])), "tint": np.zeros(len(p["f"])), "part": "body"}


def on_skin(tris, spots, lift=.006):
    """Points (height, angle round the trunk) laid on the skin."""
    out = []
    for y, a in spots:
        c, d = np.array((0, y, -.02)), np.array((np.sin(a), 0, np.cos(a)))
        r = K.radius(tris, c, d[None])[0]
        out.append(c + d * (min(r if r > 0 else .24, .34) + lift))
    return np.array(out)


def stitched(path, w, out_from, gap=.05, half=.028, mat="seam"):
    """A seam along the path with crosswise black stitches."""
    path = np.asarray(path, float)
    ps = [K.tube(path, .012, mat, K.n(6, 4), w=w, flat=.5)]
    seg = np.linalg.norm(np.diff(path, axis=0), axis=1)
    run = np.r_[0, seg.cumsum()]
    for t in np.arange(gap * .6, run[-1], gap * (1 if K.lod == 0 else 2)):
        o = np.array([np.interp(t, run, path[:, k]) for k in range(3)])
        j = min(np.searchsorted(run, t) - 1, len(seg) - 1)
        out = unit(o - out_from)
        e = unit(np.cross(path[j + 1] - path[j], out)) * half
        ps.append(K.tube([o - e, o + out * .016, o + e], .0055, "black", 3, w=w))
    return ps


def zombie_head():
    """A dead man's head: low skull, heavy brow, eyes deep in their sockets, a broken nose, a jaw hanging open with what teeth
    are left, sunk in a neck as thick as itself."""
    c = np.array((0, 1.79, .12))

    def shape(p):
        p = (p - c)
        q = mirrored(p)
        d = join(.045, ell(q, (0, .045, -.012), (.112, .108, .128)), ell(q, (0, -.035, .030), (.098, .082, .098)))
        d = join(.020, d, cap(q, (.012, .040, .112), (.092, .030, .078), .028, .020), ell(q, (.072, -.028, .075), (.030, .024, .030)))  # brow, cheek bones
        d = carve(.014, d, ell(q, (.048, .002, .112), (.036, .028, .034)))
        d = join(.008, d, cap(p, (.004, .012, .112), (-.012, -.038, .140), .013, .020))  # the broken nose
        d = join(.030, d, cap(q, (.085, -.055, -.005), (.038, -.150, .085), .028, .024), cap(q, (.038, -.150, .085), (0, -.156, .100), .026, .028))  # jaw
        d = carve(.012, d, ell(p, (-.006, -.096, .112), (.060, .036, .068)))
        d = join(.006, d, cap(q, (0, .150, .005), (0, .145, -.06), .006, .006))
        return join(.055, d, cap(p, (0, -.075, -.020), (0, -.33, -.085), .098, .150))  # neck into the shoulders
    body = sculpt(shape, c + (-.19, -.36, -.20), c + (.19, .19, .17), (.007, .011, .016)[K.lod], (1500, 600, 180)[K.lod], "plain", "Head", smooth=65)
    body = {k: q for k, q in body.items() if k != "nor"}
    v, f = body["v"], body["f"]
    m = v[f].mean(1) - c
    dark = (((np.abs(m[:, 0]) - .048) / .038) ** 2 + ((m[:, 1] - .002) / .030) ** 2 < 1) & (m[:, 2] > .045) & (m[:, 2] < .115)
    dark |= (((m[:, 0] + .006) / .064) ** 2 + ((m[:, 1] + .096) / .040) ** 2 < 1) & (m[:, 2] > .035) & (m[:, 2] < .135)
    uv = K.uv("corpse", K.box_local(v, f))
    uv[dark] = K.uv("black", K.box_local(v, f[dark]))
    low = np.clip((c[1] - .12 - v[:, 1]) / .14, 0, 1)
    w = np.zeros((len(v), len(BONES)))
    w[:, IDX["Head"]], w[:, IDX["spine_03"]] = 1 - low, low
    ps = [{**body, "uv": uv, "w": w, "tint": np.zeros(len(f))}]
    for s, k in ((-1, 1.0), (1, .8)):
        ps.append(P.orb(c + (s * .046, .000, .090), (.012 if K.lod < 2 else .019) * k))
    if K.lod < 2:
        at = lambda *q: c + q
        for x, y, z, l, r in ((-.040, -.067, .118, .026, .010), (-.014, -.064, .128, .014, .009), (.018, -.066, .126, .020, .010), (.040, -.070, .115, .011, .008)):
            ps.append(P.thorn(at(x, y, z), at(x + .002, y - l, z + .002), r, "Head", "wax"))
        for x, y, z, l, r in ((-.030, -.130, .118, .030, .010), (.002, -.134, .126, .016, .009), (.028, -.130, .118, .022, .010)):
            ps.append(P.thorn(at(x, y, z), at(x, y + l, z + .004), r, "Head", "wax"))
        for s in (-1, 1):
            ps.append(K.ball(at(s * .112, -.010, -.010), .012, .030, .022, "seam", 6, 4, w="Head"))
        top = c + (0, .01, -.01)

        def skin(x, y, z):  # out from the middle of the head until the skin
            d = unit(np.array((x, y, z), float))
            t = np.linspace(.20, .03, 171)
            q = top + d * t[:, None]
            return top + d * (t[np.argmax(shape(q) < 0)] + .004)
        ps += stitched([skin(*q) for q in ((-.9, .25, .5), (-.7, .7, .55), (-.2, .95, .45), (.25, 1, .15), (.6, .8, -.3), (.8, .4, -.55))], "Head", top, .034, .020)
        ps += stitched([skin(*q) for q in ((.55, .45, .75), (.75, .1, .72), (.78, -.25, .62))], "Head", top, .030, .017)
    return P.part([{**p, "v": c + (p["v"] - c) * 1.18 + (0, .02, .01)} for p in ps])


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


def more_dead(skin):
    """Seams, scars, patches and chains over the body of the abomination."""
    ps = []
    mid = lambda p: np.array((0, p[:, 1].mean(), -.02))
    if K.lod < 2:
        for spots, bone in (([(1.45, -1.0), (1.32, -.75), (1.18, -.55), (1.08, -.25)], "spine_02"), ([(1.14, .15), (1.10, .55), (1.13, 1.0), (1.20, 1.4)], "spine_02"),
                            ([(1.55, 2.3), (1.40, 2.8), (1.24, 3.1), (1.10, 3.5)], "spine_02"), ([(1.52, 3.9), (1.42, 3.5), (1.44, 3.0)], "spine_03")):
            path = on_skin(skin, spots)
            ps += stitched(path, bone, mid(path), .055, .030)
        v = skin.reshape(-1, 3)
        for side in (-1, 1):  # sewn-on legs: a seam round each thigh, another down the shin, a chain under one knee
            def leg(y, a):
                near = v[(np.abs(v[:, 1] - y) < .06) & (v[:, 0] * side > .02)]
                c = np.array(((near[:, 0].min() + near[:, 0].max()) / 2, y, (near[:, 2].min() + near[:, 2].max()) / 2))
                d = np.array((np.sin(a), 0, np.cos(a)))
                return c + d * (np.max((near - c) @ d) + .004), c
            ring = [leg(.66 + side * .03 + .03 * np.cos(a), a) for a in np.linspace(-1.9, 1.9, 7)]
            ps += stitched([p for p, _ in ring], "thigh_" + "lr"[side < 0], ring[3][1], .07, .030, "black")
            shin = [leg(y, side * .5) for y in (.40, .31, .22)]
            ps += stitched([p for p, _ in shin], "calf_" + "lr"[side < 0], shin[1][1], .06, .026)
            knee = [leg(.34 if side < 0 else .16, a)[0] for a in np.linspace(0, 2 * np.pi, K.n(13, 9))]
            ps += chain(knee, .020, "calf_" + "lr"[side < 0])
        for y, a, wide, tall in ((1.40, -.75, .30, .10), (1.15, .75, .26, .09), (1.33, 2.6, .34, .13)):  # patches of other skin, sewn on
            rows = np.array([on_skin(skin, [(y + tall * t, a + wide * u) for u in (-.5, 0, .5)], .007) for t in (.5, 0, -.5)])
            ps.append(K.cloth(rows, "leather", out=(np.sin(a), 0, np.cos(a)), w="spine_02", gap=.002))
            edge = np.array([*rows[0], rows[1][-1], *rows[2][::-1], rows[1][0], rows[0][0]])
            ps += stitched(edge, "spine_02", mid(edge), .06, .020, "black")
    n = K.n(17, 11, 7)
    around = lambda y, tilt: on_skin(skin, [(y + tilt * np.cos(a), a) for a in np.linspace(0, 2 * np.pi, n)], .022)
    ps += chain(around(1.06, .02), .042, "pelvis", "silver") + chain(around(1.015, -.03), .036, "pelvis", "iron")
    ps += chain([(np.sin(a) * .175, 1.555 - .10 * max(np.cos(a), 0) ** 2, np.cos(a) * .185 + .02) for a in np.linspace(0, 2 * np.pi, n)], .046, "spine_03", "silver")
    return ps


def low_cross(rig):
    """Standing, he lets the cross hang low and wide at his right side: it does not hide his face."""
    frames, loop = rig.made["great_idle"]
    frames = frames.copy()
    for i, g in enumerate(frames):
        chest = g[IDX["spine_03"], :3, 3] - [0, 1.311, 0]
        a = 2 * np.pi * i / len(frames)
        rig.both(g, chest + [-.40, .98 + .012 * np.sin(a), .20], unit(np.array((-.75, -.22, .45))))
    rig.made["great_idle"] = (frames, loop)


def on_arm(v, side, x, a, lift=.006):
    """A point on the skin of an outstretched arm, x out from the middle, at the angle a round it (0 is the front, 90 up)."""
    near = v[np.abs(v[:, 0] - side * x) < .05]
    near = near[near[:, 1] > 1.2]
    c = np.array((side * x, (near[:, 1].min() + near[:, 1].max()) / 2, (near[:, 2].min() + near[:, 2].max()) / 2))
    d = np.array((0, np.sin(a), np.cos(a)))
    return c + d * (np.max((near - c) @ d) + lift), c


def torn(skin, spots, w):
    """A flap of skin torn away: dark flesh under it, a ragged pale edge and a few black threads across."""
    ring = np.array(spots)
    mid = ring.mean(0)
    out = unit(mid - skin)
    inner = mid + (ring - mid) * .55 + out * .004
    ps = [K.cloth(np.stack([ring, inner, np.tile(mid + out * .006, (len(ring), 1))]), "gore", out=out, w=w, gap=.002)]
    for i in range(0, len(ring) - 1, 2):
        ps.append(K.tube([ring[i] + out * .012, mid + out * .024, ring[(i + len(ring) // 2) % len(ring)] + out * .012], .0045, "black", 3, w=w))
    return ps


def wounds(skin):
    """Scars, torn skin and heavy chains on chest and arms."""
    v, ps = skin.reshape(-1, 3), []
    if K.lod < 2:
        for y, a, size, seed in ((1.43, -.60, .085, 1), (1.20, .80, .075, 2), (1.55, .75, .06, 3), (1.30, 2.3, .09, 4)):
            rng = np.random.default_rng(seed)
            spots = [(y + size * .7 * np.sin(t) * rng.uniform(.6, 1.3), a + size * 3.0 * np.cos(t) * rng.uniform(.6, 1.3)) for t in np.linspace(0, 2 * np.pi, 9)]
            spots[-1] = spots[0]
            ring = on_skin(skin, spots, .009)
            ps += torn(np.array((0, ring[:, 1].mean(), -.02)), ring, "spine_02")
        for y, a, da, dy in ((1.50, -.25, .35, -.07), (1.36, .55, .30, .05), (1.13, -.75, .45, -.03), (1.52, 1.25, .25, -.10), (1.22, -1.5, .35, .06)):
            path = on_skin(skin, [(y, a - da), (y + dy * .5, a), (y + dy, a + da)], .010)
            ps += stitched(path, "spine_02", np.array((0, path[:, 1].mean(), -.02)), .045, .024)
        for side, bone in ((1, "l"), (-1, "r")):
            for x, a0 in ((.40, .2), (.62, .9)):
                pts = [on_arm(v, side, x + .035 * t, a0 + .5 * t, .010) for t in (-1, 0, 1)]
                ps += stitched([p for p, _ in pts], ("upperarm_" if x < .5 else "lowerarm_") + bone, pts[1][1], .032, .024)
            ring = [on_arm(v, side, .48 + .045 * np.cos(t), .9 + .7 * np.sin(t), .009)[0] for t in np.linspace(0, 2 * np.pi, 9)]
            ps += torn(on_arm(v, side, .48, .9)[1], ring, "upperarm_" + bone)
    n = K.n(15, 9, 6)
    for side, bone in ((1, "lowerarm_l"), (-1, "lowerarm_r")):  # irons round the wrists
        for x in (.69, .755):
            ring = [on_arm(v, side, x, t, .022)[0] for t in np.linspace(0, 2 * np.pi, n)]
            ps += chain(ring, .030, bone, "silver")
    return ps


def u07():
    """Abomination: a mountain of sewn dead flesh, a green lantern in the open chest, chains, a stone cross."""
    low_cross(necropolis2.RIG)
    ps = [flesh()]
    # the open chest and the lantern hung in it
    ps += zombie_head()
    ps += more_dead(ps[0]["v"][ps[0]["f"]]) + wounds(ps[0]["v"][ps[0]["f"]])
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
def claw_tips(s, q, n=5, mat="ash"):
    """Claws that start inside the ends of the fingers."""
    v = M.hand_mesh[s][0][0]
    out = v[:, 0] * q
    end = v[out > np.quantile(out, .55)]
    z = np.linspace(end[:, 2].min(), end[:, 2].max(), n + 1)
    ps = []
    for z0, z1 in zip(z[:-1], z[1:]):
        near = end[(end[:, 2] >= z0) & (end[:, 2] <= z1)]
        if len(near):
            tip = near[np.argmax(near[:, 0] * q)]
            ps.append(P.thorn(tip - (q * .020, 0, 0), tip + (q * .042, -.018, 0), .0085, "hand_" + s, mat, 4))
    return ps


def gauntlets(mat="plate", claws=False):
    ps = []
    for s, q in SIDES:
        ps += M.hands(s, mat)
        if claws and K.lod == 0:
            ps += claw_tips(s, q)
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


def grave_lamp(at, r=.06):
    """A green lantern on a leader's banner; at every level."""
    at = np.asarray(at, float)
    ps = [lit(S.rigid(S.lathe([(.001, -r), (r * .75, -r * .4), (r * .75, r * .4), (.001, r)], K.n(6, 5, 4), "glow", center=tuple(at)), "spine_03"), .85),
          K.revolve([(.001, r * 1.9), (r, r * .85)], at, "iron", K.n(6, 5, 4), w="spine_03", caps=(True, False)),
          K.revolve([(r * .8, -r * .85), (.001, -r * 1.4)], at, "iron", K.n(6, 5, 4), w="spine_03", caps=(False, True))]
    return [P.free(keep(p), .45) for p in ps]


def iron_crown(r=.118, y=.125, h=.13, n=9, mat="iron", w="Head", front=0.0):
    """front: how much shorter the spikes over the brow are."""
    ps = [P.ring(mat, r, y, .012, w=w)]
    for i in range(K.n(n, n, 5)):
        a = 2 * np.pi * i / K.n(n, n, 5)
        b = HEAD + (np.sin(a) * r, y, np.cos(a) * r * 1.12)
        ps.append(P.thorn(b, b + (np.sin(a) * .02, h * (1 if i % 2 == 0 else .65) * (1 - front * max(np.cos(a), 0)), np.cos(a) * .02), .018, w, mat))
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
    ps += banner(x=.22, top=2.62) + grave_lamp((.19, 2.86, -.34))
    ps.append(P.free(keep(P.kitted(S.place(bone_bow(max(K.lod, 1)), ON_BACK, "spine_03"))), .4))
    sword = P.blade(.96, .066, .34, .24, "silver", .14, 13)
    return ps + [P.weapon(sword), P.weapon(S.box((.028, .46, .012), "glow", (0, .46, 0)))]


def u13_rider():
    """The captain in the saddle."""
    ps = P.plate_legs(heavy=.004) + P.plate_arms(heavy=.004) + P.cuirass(th=.036) + P.tassets(n=2)
    ps += P.pauldron("l", 1.3, 3, 3, long=.08) + P.pauldron("r", 1.3, 3, 3, long=.08)
    ps += tabard(.60, seed=83, back=False) + P.cloak("cloth_t", "cloth_t", .72, top=.23, wide=.36, z0=-.23, z1=-.42, tear=.16, seed=84)
    ps += P.part(P.skull(k=1.16)) + iron_crown(.118, .155, .22, 9, "silver") + organ_pipes() + banner(x=.22, top=2.62) + grave_lamp((.19, 2.86, -.34))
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
    bare = c[:, 1] < .50
    uv = body["uv"].copy()
    for hit, mat in ((bare, "bone_d"), (~bare, "velvet")):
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
                knob = K.ball(at(a + s), .062 if a[1] == "l" else .05, .06, .065, "bone_d", K.n(9, 6), K.n(5, 4))
                ps.append({**knob, "w": H.w(a + s)(knob["v"])})
    tack = H.tack(lod, "leather", "darksteel", y0=.62, tear=.30, seed=71, length=.62)
    ps += [P.kitted(p) for p in tack]

    def on(p, w):
        return {**p, "w": w(p["v"])}
    face = K.plate([(-.085, .25), (-.11, .02), (-.05, -.28), (.05, -.28), (.11, .02), (.085, .25)], "bone_d", .016, .03, rim="iron")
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
    ps += M.belt(1.03, .034, "leather", .06, "silver") + tabard(.55, "cloth_t", 101, True, .50) + P.thigh_cloth(.62, seed=103) + P.capelet("cloth_t", 1.40, .22, .05, seed=102)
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
    """His head comes from heroes.py, painted on the hero's sheet: the approved face, hair, moustache and beard as they are.
    Like the king's on his kit, it takes no baked shade on the finest level (lifted), so the skin stays clean."""
    ps = []
    for p in P.hero_head(heroes.count_head(K.lod) + heroes.neck(K.lod, .052)):
        p = {k: q for k, q in p.items() if k != "keep"}
        ps.append({**p, "part": "head", "lift": .75, "free": True} if K.lod == 0 else {**p, "part": "head"})
    return ps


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
    ps = head_of_count() + iron_crown(.100, .150, .10, 11, "iron", front=.8)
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
        ps.append(K.ball((0, 1.475, P_front(0, 1.475) + .085), .024, .030, .016, "blood", 8, 5, w="spine_03"))
        for y, d, w in ((1.40, .07, .16), (1.45, .06, .10)):
            path = [(x, y - d * (1 - (x / w) ** 2), P_front(x, y - d * (1 - (x / w) ** 2)) + .066) for x in np.linspace(-w, w, K.n(9, 5))]
            ps += P.chain(path, .011, "spine_03", "bronze")
        ps += P.chain([(x, 1.0 - .09 * (1 - (x / .18) ** 2), .20 - .9 * x * x) for x in np.linspace(-.18, .18, K.n(9, 5))], .012, "pelvis", "silver")
    ps += count_collar()
    ps += P.cloak("velvet", "blood", .14, top=.26, wide=.60, z0=-.22, z1=-.46, tear=.10, seed=113, y1=1.50, curl=.8, folds=.055)
    # the sword: bats' wings for a guard, a red line down the black blade
    ps.append(P.weapon(P.blade(1.02, .062, .10, .24, "silver", 0, 1, "iron")))
    ps.append(P.weapon(K.tube([(0, .18, 0), (0, .80, 0)], [.014, .004], "blood", 4, w="hand_r")))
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


# --- the lich ----------------------------------------------------------------------------------------------------------------------
def mitre():
    """A tall pointed hat of a bishop: two peaks, a band of bronze and a cross."""
    ps = []
    for side in (-1, 1):
        face = K.plate([(-.11, 0), (.11, 0), (.125, .12), (0, .34), (-.125, .12)], "linen", .014, .012, rim="bronze", back="linen", w="Head")
        ps.append(move(face, facing((0, 1, -.10 * side), (0, 0, side)), HEAD + (0, .095, side * .085), bone="Head"))
    ps.append(P.ring("bronze", .122, .11, .022, .85))
    ps.append(K.tube([HEAD + (0, .145, .10), HEAD + (0, .36, .085)], .013, "bronze", 4, w="Head", flat=.5))
    ps.append(K.tube([HEAD + (-.055, .265, .094), HEAD + (.055, .265, .094)], .012, "bronze", 4, w="Head", flat=.5))
    ps.append(P.orb(HEAD + (0, .265, .108), .016))
    for s in (-1, 1):  # lappets falling behind
        ps.append(K.tube([HEAD + (s * .09, .10, -.07), HEAD + (s * .12, -.06, -.14), HEAD + (s * .13, -.22, -.17)], [.026, .030, .022], "linen", 4, w="Head", flat=.25, up=(0, 0, 1)))
    return P.part(ps)


def candle(at, h, w):
    """A dripping wax candle with a small warm flame."""
    at = np.array(at, float)
    ps = [K.tube([at, at + (0, h, 0)], [.022, .019], "wax", K.n(7, 5, 3), w=w)]
    if K.lod < 2:
        ps.append(K.tube([at + (.014, h, .004), at + (.022, h - .045, .006)], [.009, .003], "wax", 4, w=w))
    fire = K.tube([at + (0, h + .004, 0), at + (0, h + .028, 0), at + (.005, h + .066, 0)], [.007, .015, .001], "straw", K.n(5, 4, 3), w=w)
    ps.append({**fire, "tint": np.full(len(fire["f"]), 3.0)})
    return [P.free(p, .5) for p in ps]


def stole(x, mat="linen", low=.20):
    """A long embroidered band hanging from the shoulder down the front."""
    ys = (1.45, 1.30, 1.12, .98, .75, .50, .30, low)
    zs = (.135, .165, .155, .185, .215, .235, .25, .255)
    ys, zs = [ys[i] for i in K.n(range(8), (0, 2, 3, 5, 7), (0, 3, 7))], [zs[i] for i in K.n(range(8), (0, 2, 3, 5, 7), (0, 3, 7))]
    rows = [[(x + u, y, z) for u in (-.042, 0, .042)] for y, z in zip(ys, zs)]
    ps = [draped(K.cloth(rows, mat, out=(0, 0, 1)), low, 1.02, .75)]
    if K.lod == 0:
        for u in (-.042, .042):
            ps.append(draped(K.tube([(x + u, y, z + .006) for y, z in zip(ys, zs)], .007, "bronze", 4, w="pelvis", caps=(False, False)), low, 1.02, .75))
        for y, z in ((1.20, .162), (.62, .228), (.36, .248)):
            ps.append(draped(K.tube([(x, y - .045, z + .008), (x, y + .045, z + .008)], .008, "bronze", 4, w="pelvis"), low, 1.02, .75))
            ps.append(draped(K.tube([(x - .03, y + .012, z + .008), (x + .03, y + .012, z + .008)], .008, "bronze", 4, w="pelvis"), low, 1.02, .75))
    return ps


def lich_staff():
    """A twisted black staff that ends in an iron lantern-cross with green fire in it. Weapon length as the old staff."""
    lo, hi = -1.08, .62
    n = K.n(11, 7, 4)
    path = [(.012 * np.sin(i * 1.9) * (0 < i < n - 1), lo + (hi - lo) * i / (n - 1), .012 * np.cos(i * 2.3) * (0 < i < n - 1)) for i in range(n)]
    ps = [K.tube(path, .019, "iron", K.n(7, 5, 3), w="hand_r")]
    for p0, p1 in (((0, .62, -.085), (0, .86, -.085)), ((0, .62, .085), (0, .86, .085)), ((0, .62, -.11), (0, .62, .11)), ((0, .86, -.11), (0, .86, .11)), ((0, .86, 0), (0, 1.02, 0)), ((0, .95, -.06), (0, .95, .06))):
        ps.append(K.tube([p0, p1], .016, "iron", 4, w="hand_r", up=(1, 0, 0)))
    ps.append(S.lathe([(.001, -.085), (.045, -.05), (.052, .02), (.001, .09)], K.n(8, 6, 4), "glow", center=(0, .735, 0)))
    ps[-1] = P.kitted(S.place(ps[-1], np.eye(4), "hand_r"))
    if K.lod < 2:
        for s in (-1, 1):  # horns of the staff curling out below the lantern
            ps.append(K.tube([(0, .50, 0), (0, .60, s * .12), (0, .74, s * .16), (0, .82, s * .13)], [.016, .020, .012, .002], "bone", 5, w="hand_r", up=(1, 0, 0)))
    out = [P.weapon(merge(ps))]
    return out + [P.weapon(p) for p in P.flame((0, 1.02, 0), .26, .050, "hand_r")] + [P.weapon(p) for p in P.flame((0, .72, 0), .20, .038, "hand_r", False)]


def u09():
    """Lich: a bishop of the dead in a tall mitre, ragged mantle with candles on it, long robe and embroidered stole."""
    ps = P.skeleton(glow=False, head=False, thighs="", shins="lr", feet="lr", upper="", chest=K.lod < 1)
    ps += P.part(P.skull(k=1.08)) + mitre()
    if K.lod < 2:
        o = np.array((0, 1.57, -.015))
        for s in (-1, 1):
            ps.append(P.free(K.ball(o + (np.array((s * .039, 1.694, .066)) - o) * 1.08, .031, .029, .010, "black", 10, 5, w="Head"), .1))
    ps += M.torso("cloth_t", 0, rows=[(.98, .030), (1.15, .026), (1.33, .040), (1.45, .040), (1.51, .014)])
    for s, _ in SIDES:  # wide sleeves
        ps += M.sleeve(s, "cloth_t", .12, .68, 0, rows=[(.12, .022), (.3, .026), (.5, .036), (.68, .066)])
        ps += M.sleeve(s, "linen", .66, .70, .070)
    ps += [P.panel(a0, a1, 1.04, .09, (.17, .15), (.31, .29), "cloth_t", .07, 121 + i, most=.75, folds=.028) for i, (a0, a1) in enumerate(((-.9, .9), (.8, 2.4), (2.3, 3.98), (3.88, 5.5)))]
    ps += stole(-.072) + stole(.072)
    ps += M.belt(1.02, .045, "leather", .075, "bronze")
    ps += P.capelet("linen", 1.33, .30, .09, seed=123, y1=1.55)
    ps += P.cloak("cloth_t", "cloth_d", .20, top=.24, wide=.40, z0=-.22, z1=-.40, tear=.16, seed=124, y1=1.46)
    for s, q in SIDES:
        for x, z, h in ((.17, -.04, .11), (.235, -.02, .075), (.205, -.105, .09)):
            ps += candle((q * x, 1.475 - .03 * (x > .2), z), h, "spine_03")
    ps += lich_staff()
    hand = B["hand_l"] + (.06, .10, .0)
    ps += [P.free(p, .6) for p in P.flame(hand, .20, .045, "hand_l")]
    return ps


# --- ghosts: pieces of the race atlas, which the ghost shader draws ------------------------------------------------------------
def blossom(c, r, mat="white", bone="Head"):
    return S.rigid(S.lathe([(0, -r), (r, 0), (0, r)], K.n(6, 4, 3), mat, center=c), bone)


def spirit(p, bone):
    return P.free(S.rigid(p, bone), .5)


def face_field(wail):
    """A gaunt head: brow, deep hollows, a thin nose, cheekbones over hollow cheeks, a jaw."""
    def f(p):
        q = mirrored(p)
        d = join(.030, ell(q, (0, 1.735, -.015), (.080, .092, .100)), ell(q, (0, 1.668, .028), (.055, .078, .056)))
        chin = (0, 1.566 if wail else 1.598, .052)
        d = join(.020, d, ell(q, chin, (.028, .022, .030)))
        d = join(.014, d, cap(q, (.056, 1.652, .008), (.014, chin[1], .064), .015, .012))  # jaw
        d = join(.010, d, cap(q, (0, 1.728, .082), (.062, 1.722, .060), .015, .012))  # brow
        d = join(.010, d, cap(q, (.030, 1.674, .072), (.068, 1.684, .026), .017, .011))  # cheekbone
        d = carve(.006, d, ell(q, (.033, 1.698, .094), (.025, .019, .038)))  # eye hollows
        d = carve(.008, d, ell(q, (.056, 1.638, .072), (.022, .030, .032)))  # hollow cheeks
        d = join(.004, d, cap(q, (0, 1.718, .082), (0, 1.660, .110), .0075, .0105))  # nose
        return carve(.005, d, ell(q, (0, 1.612, .086), (.016, .030, .046))) if wail else d
    return f


def ghost_face(wail):
    """Flat planes in three tones, lit as if from above; the ghost shader draws them solid (tint 1.55)."""
    lod = K.lod
    p = sculpt(face_field(wail), (-.11, 1.52, -.14), (.11, 1.85, .15), .006 if lod == 0 else .009, (900, 280, 70)[lod], "black", "Head", smooth=25)
    v, f = p["v"], p["f"]
    t = v[f]
    c = t.mean(1)
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    n *= np.sign((n * (c - (0, 1.69, -.01))).sum(1, keepdims=True) + 1e-9)
    x, y, z = np.abs(c[:, 0]), c[:, 1], c[:, 2]
    tone = np.where(n @ (.15, .55, .82) > .50, 0, 1)  # 0 pale skin, 1 grey-green shade, 2 black
    eye = np.hypot((x - .033) / .026, (y - .698 - 1) / .020)
    tone[(eye < 1.25) & (z > .03)] = 1
    tone[(eye < .95) & (z > .03)] = 2
    tone[(np.hypot((x - .054) / .019, (y - 1.638) / .028) < 1) & (z > .02)] = 1
    if wail:
        tone[(np.hypot(x / .017, (y - 1.612) / .031) < 1.05) & (z > .03)] = 2
    else:
        tone[(y > 1.688) & (tone == 0)] = 1  # under the hood
        tone[y > 1.745] = 2
    if wail:
        tone[(y > 1.752) & (tone == 0)] = 1  # the hairline
    px = np.array(((0, 0), (2, 0), (0, 2)), float)  # one spot of the picture: flat planes
    at = np.array(((860, 1890), (1140, 1910), (0, 0)), float)  # plain skin of the dead, the mossy tile
    at[2] = atlas.RECT["black"][0] + 120, atlas.RECT["black"][1] + 120
    uv = (at[tone][:, None] + px) / atlas.SIZE
    ps = [{**p, "uv": uv, "tint": np.full(len(f), 1.55)}]
    if not wail:  # a shut mouth, its corners down
        front = lambda x, y: c[(np.hypot(c[:, 0] - x, c[:, 1] - y) < .012) & (c[:, 2] > 0), 2].max(initial=.06)
        lip = sweep([(x, y, front(x, y) + .001) for x, y in ((q * .022, 1.630 - 14 * (q * .022) ** 2) for q in (-1, -.5, 0, .5, 1))], [.0012, .0028, .0030, .0028, .0012], 3, "black", "Head")
        ps.append({**lip, "tint": np.full(len(lip["f"]), 1.55)})
    for q in (-1, 1):
        eye_ = lit(S.rigid(S.lathe([(.001, -.0065), (.0075, 0), (.001, .0065)], K.n(6, 4, 3), "glow", center=(q * .033, 1.697, .066 + .010 * lod)), "Head"), .9)
        ps.append(eye_)
    return ps


def greyed(ps):
    """The dead bride's dress: the white tile swapped for a duller one, so that it reads off-white grey."""
    (wx, wy, w), (bx, by, _) = atlas.RECT["white"], atlas.RECT["bone"]
    out = []
    for p in ps:
        c = p["uv"].mean(1) * atlas.SIZE
        on = (c[:, 0] >= wx) & (c[:, 0] < wx + w) & (c[:, 1] >= wy) & (c[:, 1] < wy + w)
        uv = p["uv"].copy()
        uv[on] += (np.array((bx, by)) - (wx, wy)) / atlas.SIZE
        out.append({**p, "uv": uv, "tint": np.where(on & (p["tint"] > 1.5), 0, p["tint"])})
    return out


def u10():
    """The ghost bride: a wreath of pale flowers, a long veil, tatters trailing away below."""
    ps = greyed(necropolis2.n_u10(K.lod)[3:]) + ghost_face(True)
    for q in (-1, 1):  # torn veil and hair falling over the sides of the face
        for j, (x, z, low, w) in enumerate(((.070, .062, 1.50, .013), (.092, .030, 1.44, .019), (.100, -.012, 1.38, .022))[:K.n(3, 2, 1)]):
            path = [HEAD + (q * .030, .125, z * .6), (q * x, 1.745, z), (q * (x + .012), 1.64, z + .010 * (j == 0)), (q * (x + .028 + .01 * j), low, z + .02)]
            hair = sweep(path if K.lod < 2 else path[::3], [.012, w, w * .8, .002] if K.lod < 2 else [w, .004], K.n(4, 3, 3), "eye" if j != 1 else "white", "Head")
            ps.append(spirit(hair if j != 1 else greyed([hair])[0], "Head"))
    n = K.n(12, 8, 5)
    for i in range(n):  # strips of the hem, some torn loose and afloat below
        a = 2 * np.pi * (i + .5) / n
        d = np.array((np.sin(a), 0, np.cos(a)))
        y0, long = (.46, .34) if i % 2 else (.34, .22)
        o = d * (.19 + .05 * (i % 3)) + (0, y0, -.13)
        path = [o, o + d * .07 + (0, -long * .5, -.07), o + d * .09 + (.02 * np.sin(3 * a), -long, -.17)]
        ps.append(spirit(sweep(path, [.040, .022, .001], K.n(4, 3, 3), "white", "pelvis"), "pelvis"))
        if i % 3 == 0:
            q = o + d * .12 + (0, -long - .02, -.20)
            ps.append(spirit(sweep([q, q + d * .02 + (0, -.05, -.02), q + d * .05 + (0, -.12, -.07)], [.002, .024, .001], 3, "white", "pelvis"), "pelvis"))
    if K.lod < 2:
        for i in range(K.n(13, 7)):
            a = 2 * np.pi * i / K.n(13, 7)
            c = HEAD + (np.sin(a) * .100, .092 + .018 * np.cos(a), np.cos(a) * .112 - .024)
            ps.append(P.free(lit(blossom(c, .026 if i % 2 else .019), .5), .6))
            if i % 2 == 0:
                ps.append(P.free(spike_(c, c + (np.sin(a) * .03, .07, np.cos(a) * .03), .010, "white", "Head"), .6))
    # the veil: from the wreath over the back, torn into points at the foot
    n, rows = K.n(15, 9, 5), []
    for y, rx, rz, z, gap in ((1.82, .09, .10, -.025, 1.0), (1.68, .14, .14, -.06, 1.25), (1.46, .25, .17, -.12, 1.5), (1.20, .34, .20, -.20, 1.75), (.90, .40, .22, -.30, 2.0), (.62, .42, .22, -.42, 2.1)):
        a = np.linspace(gap, 2 * np.pi - gap, n)
        yy = np.full(n, y) - (.16 * (np.arange(n) % 2) if y < .7 else 0)
        rows.append(np.stack([np.sin(a) * rx, yy, np.cos(a) * rz + z], 1))
    veil_ = S.grid(np.array(rows), "white", closed=False, smooth=70)
    back = {**veil_, "v": veil_["v"] - (0, 0, .006), "f": veil_["f"][:, ::-1], "uv": veil_["uv"][:, ::-1]}
    v = veil_["v"]
    for p in (veil_, back):
        p = S.rigid(p, "spine_03")
        t = np.clip((p["v"][:, 1] - 1.55) / .15, 0, 1)
        w = np.zeros((len(p["v"]), len(BONES)))
        w[:, IDX["Head"]], w[:, IDX["spine_03"]] = t, 1 - t
        ps.append(P.free({**p, "w": w}, .6))
    return greyed(ps)


def spike_(a, b, r, mat, bone):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return S.rigid(sweep([a, (a + b) / 2, b], [r, r * .6, .001], K.n(4, 3, 3), mat, bone), bone)


def u16():
    """The ghost of a townswoman: black veil and black gown, a pale face, a lantern, candles afloat around her."""
    lod = K.lod
    n = K.n(14, 9, 6)
    ps = ghost_face(False)
    hood_ = S.lathe([(.150, -.30), (.128, -.17), (.116, -.02), (.116, .06), (.096, .112), (.054, .145), (0, .155)], n, "black", rz=1.16, center=HEAD + (0, -.004, -.022), arc=(.85, 2 * np.pi - .85), double=lod < 2, smooth=70)
    ps.append(spirit(hood_, "Head"))
    ps += [U.torso([(-.08, .004), (.3, .004), (.7, .018), (.95, .010), (1.06, -.016)], n, "black", smooth=70)]
    hang = lambda v: (lambda t: np.eye(len(BONES))[IDX["pelvis"]] * (1 - t) + np.eye(len(BONES))[IDX["spine_02"]] * t)(np.clip((v[:, 1:2] - 1.0) / .2, 0, 1))
    for y0, fl, seed, r, tear in ((.10, .20, 198, (.150, .122), .20), (.42, .14, 199, (.165, .138), .14), (.70, .08, 200, (.175, .150), .10)):
        p = necropolis2.robe(lod, "black", 0, y0, fl, tear=tear, seed=seed, r=r, folds=.08)
        ps.append(P.free({**p, "w": hang(p["v"])}, .5))
    for s in "lr":
        sg, o = 1 if s == "l" else -1, B["hand_" + s]
        ps += [U.limb("upperarm", "lowerarm", ["upperarm", "clavicle"], [(-.12, .026), (.3, .018), (1.02, .014)], K.n(9, 6, 4), "black", s, smooth=65),
               U.limb("lowerarm", "hand", ["lowerarm"], [(-.02, .014), (.5, .020), (.96, .044)], K.n(9, 6, 4), "black", s, smooth=60)]
        ps += [spirit(sweep([o - (sg * .02, 0, 0), o + (sg * .07, 0, z * .7), o + (sg * .15, -.03, z)], [.020, .012, .002], K.n(4, 3, 3), "white", "hand_" + s), "hand_" + s) for z in (-.03, .0, .03)[:K.n(3, 2, 1)]]
    c = B["hand_l"] + (.05, -.16, .02)  # the lantern hanging from her left hand
    ps.append(spirit(S.rod(B["hand_l"] + (.05, -.01, .02), c + (0, .09, 0), .006, .006, "darksteel", 4), "hand_l"))
    ps += [spirit(S.lathe([(.001, .10), (.055, .06), (.04, .05)], 6, "darksteel", center=c), "hand_l"), spirit(S.lathe([(.04, -.06), (.055, -.07), (.001, -.09)], 6, "darksteel", center=c), "hand_l"),
           P.free(lit(S.rigid(S.lathe([(.001, -.05), (.040, -.01), (.028, .04), (.001, .055)], 8, "glow", center=c), "hand_l"), 1), .6)]
    for i in range(4):
        a = i * np.pi / 2 + .5
        ps.append(spirit(S.rod(c + (np.sin(a) * .047, -.065, np.cos(a) * .047), c + (np.sin(a) * .047, .06, np.cos(a) * .047), .006, .006, "darksteel", 3), "hand_l"))
    for i in range(K.n(9, 7, 5)):  # candles afloat
        a = 2 * np.pi * i / K.n(9, 7, 5) + .3
        o = np.array((np.sin(a) * .56, .95 + .34 * ((i * 4) % 5) / 4, np.cos(a) * .46))
        ps.append(spirit(S.rod(o, o + (0, .11, 0), .022, .019, "white", K.n(6, 4, 3)), "spine_02"))
        ps.append(P.free(burning(S.rigid(sweep([o + (0, .115, 0), o + (0, .145, 0), o + (0, .19, 0)], [.008, .017, .001], K.n(4, 3, 3), "glow", "spine_02"), "spine_02")), .6))
    return ps


# --- the vampire --------------------------------------------------------------------------------------------------------------
def nosferatu():
    """Bald pale head with great bat's ears, a heavy brow, a hooked nose, a mouth with fangs."""
    c = HEAD + (0, .012, -.004)

    def shape(p):
        p = p - c
        q = mirrored(p)
        d = join(.030, ell(q, (0, .045, -.018), (.076, .112, .100)), ell(q, (0, -.040, .020), (.050, .080, .058)))
        d = join(.010, d, cap(q, (.007, .024, .086), (.056, .048, .062), .014, .010), cap(q, (.044, -.020, .066), (.064, -.004, .018), .014, .009))  # frowning brow, high sharp cheeks
        d = carve(.008, d, ell(q, (.033, .010, .084), (.022, .016, .026)))
        d = join(.006, d, cap(p, (0, .024, .088), (0, -.022, .122), .009, .011), ell(q, (.012, -.028, .100), (.010, .008, .012)))
        d = carve(.008, d, ell(p, (0, -.062, .092), (.030, .016, .030)))
        return join(.012, d, cap(q, (0, -.110, .050), (.010, -.100, .038), .012, .011))
    head_ = sculpt(shape, c + (-.12, -.15, -.15), c + (.12, .16, .15), (.0055, .008, .012)[K.lod], (900, 380, 110)[K.lod], "plain", "Head", smooth=65)
    head_ = {k: q for k, q in head_.items() if k != "nor"}
    v, f = head_["v"], head_["f"]
    m = v[f].mean(1) - c
    ax = np.abs(m[:, 0])
    slant = m[:, 1] - .009 - (ax - .033) * .35
    eyes_ = (((ax - .032) / .024) ** 2 + (slant / .012) ** 2 < 1) & (m[:, 2] > .045)
    mouth_ = ((m[:, 0] / .030) ** 2 + ((m[:, 1] + .060 + m[:, 0] ** 2 * 8) / .008) ** 2 < 1) & (m[:, 2] > .045)
    hollow = (((ax - .046) / .026) ** 2 + ((m[:, 1] + .045) / .030) ** 2 < 1) | (((ax - .032) / .032) ** 2 + (slant / .026) ** 2 < 1)
    hollow &= m[:, 2] > .02
    uv = K.uv("pale", K.box_local(v, f))
    for hit, mat in ((hollow, "pale_d"), (eyes_, "black"), (mouth_, "gore")):
        uv[hit] = K.uv(mat, K.box_local(v, f[hit]))
    ps = [{**head_, "uv": uv, "tint": np.zeros(len(f))}]
    for s in (-1, 1):
        ps.append(K.ball(c + (s * .031, .009, .076), .010, .0065, .008, "blood", K.n(8, 5, 4), 4, w="Head"))
        if K.lod < 2:
            ps.append(K.tube([c + (s * .006, .034, .099), c + (s * .035, .040, .092), c + (s * .068, .062, .062)], [.008, .007, .002], "ash", 4, w="Head"))
            ps.append(P.thorn(c + (s * .012, -.058, .090), c + (s * .013, -.078, .092), .0045, "Head", "wax"))
        # the ear: a tall pointed shell, dark red within
        foot_a, foot_b, tip = c + (s * .068, .040, -.006), c + (s * .068, -.030, -.012), c + (s * .112, .178, -.070)
        back = c + (s * .098, .035, -.055)
        outer = np.array([[foot_a, c + (s * .092, .108, -.030), tip], [c + (s * .076, .0, -.026), back, tip], [foot_b, c + (s * .084, -.010, -.040), tip]])
        ps.append(K.cloth(outer, "pale", out=(s * .3, 0, -1), w="Head", gap=.006))
        inner = outer * 1.0
        inner[:, :, 2] += .012
        inner = c + (inner - c) * (.93, .93, 1)
        ps.append(K.cloth(inner, "gore", out=(0, 0, 1), w="Head", gap=.002))
        ps.append(K.tube([foot_a, c + (s * .092, .110, -.030), tip, back, foot_b], [.009, .009, .003, .007, .008], "pale", 5, w="Head"))
    return P.part(ps)


def bat_wing(s, sx):
    """A great wing of red skin stretched over dark fingers; it hangs on the bone that moved half of the old cape."""
    H, lod = necropolis2.VAMPIRE, K.lod
    V_ = lambda x, y, z: np.array((sx * x, y, z))
    root, elbow, hand = V_(.09, 1.44, -.14), V_(.62, 2.02, -.30), V_(1.02, 2.30, -.34)
    tips = [V_(1.98, 2.16, -.38), V_(1.76, 1.55, -.42), V_(1.30, 1.14, -.42), V_(.74, .96, -.34)]
    low = V_(.14, 1.08, -.20)
    m = K.n(8, 4, 2)
    fan = []
    ends = tips + [low]
    for a, b in zip(ends[:-1], ends[1:]):  # the skin sags in an arc between two fingers
        start = 0 if not fan else 1
        for u in np.linspace(0, 1, m + 1)[start:]:
            e = a * (1 - u) + b * u
            fan.append(e + (hand - e) * .20 * np.sin(np.pi * u))
    fan = np.array(fan)
    hub = np.array([hand + (root - hand) * np.clip((i / (len(fan) - 1) - .45) / .55, 0, 1) for i in range(len(fan))])
    rows = np.array([hub * (1 - t) + fan * t + (0, 0, -.045 * np.sin(np.pi * t)) for t in K.n((0, .35, .7, 1), (0, .5, 1), (0, 1))])
    skin_ = []
    for k in range(len(ends) - 1):  # shaded beside the fingers, lighter in the belly of each sail
        q = m // 4
        cuts = [0, m] if m < 4 else [0, q, m - q, m]
        for i, (a, b) in enumerate(zip(cuts[:-1], cuts[1:])):
            mat = "membrane_d" if len(cuts) > 2 and i != 1 else "membrane"
            skin_.append(K.cloth(rows[:, k * m + a:k * m + b + 1], mat, out=(0, 0, 1), w="spine_03", gap=.005))
    skin_ += [
             K.cloth(np.array([np.tile(elbow, (3, 1)), [root, (root + hand) / 2 + V_(.02, -.05, 0), hand]]), "membrane", out=(0, 0, 1), w="spine_03", gap=.005)]
    spars = [K.tube([root, elbow, hand], [.050, .034, .028], "ash", K.n(7, 5, 3), w="spine_03")]
    for t in tips:
        mid = (hand + t) / 2 + (0, .05, .004)
        spars.append(K.tube([hand, mid, t], [.022, .015, .002], "ash", K.n(6, 4, 3), w="spine_03"))
    spars.append(P.thorn(hand, hand + V_(.03, .17, .03), .026, "spine_03", "wax"))
    w = np.eye(len(H.names))[H.i["c_" + s]]
    base = np.eye(len(H.names))[H.i["spine"]]
    out = []
    for p in skin_ + spars:
        k = np.clip((np.abs(p["v"][:, 0]) - .09) / .30, 0, 1)[:, None]
        out.append(P.free({**p, "w": w * k + base * (1 - k)}, .45))
    return out


def vampire_man():
    """The man of the vampire: black frock coat faced with blue, white cravat, pale clawed hands, high boots."""
    ps = nosferatu()
    ps.append(K.tube([(0, 1.46, -.022), (0, 1.56, -.016), (0, 1.63, -.012)], [.060, .045, .046], "pale", K.n(9, 6, 4), w="neck_01"))
    ps += M.torso("velvet", 0, rows=[(.98, .022), (1.10, .016), (1.28, .026), (1.42, .030), (1.50, .012)])
    ps += M.legging("l", "velvet", .50, .99, .010) + M.legging("r", "velvet", .50, .99, .010)
    for s, q in SIDES:
        ps += M.sleeve(s, "velvet", -.04, .70, .012) + M.sleeve(s, "cloth_t", .58, .69, .026) + M.sleeve(s, "bronze", .575, .59, .030)
        ps += M.legging(s, "leather", .07, .54, .016) + M.foot_shell(s, "leather", .012, .05) + M.legging(s, "velvet", .50, .55, .030)
        if K.lod < 2:  # blue facings with a gold edge
            rows = [[(q * x, y, P_front(x, y) + .048) for x in np.linspace(a, b, 3)][::int(q)] for y, a, b in ((1.00, .05, .085), (1.18, .045, .095), (1.33, .045, .135), (1.46, .035, .15))]
            ps.append(K.cloth(rows, "cloth_t", out=(0, 0, 1), w="body", gap=.004))
            ps.append(K.tube([r[-1 if q > 0 else 0] for r in rows], .007, "bronze", 4, w="spine_02", caps=(False, False)))
            for y in (1.06, 1.15, 1.24):
                ps.append(K.ball((q * .045, y, P_front(.045, y) + .056), .011, .011, .008, "bronze", 6, 3, w="spine_02"))
    ps += gauntlets("pale", True)
    for q in (-1, 1):  # his eyes burn red
        ps.append(P.free(lit(K.ball(HEAD + (q * .034, .024, .074), .014, .010, .012, "blood", K.n(6, 5, 4), 3, w="Head"), 1.0), .9))
    ps += M.belt(.99, .034, "leather", .05, "bronze")
    ps += [P.panel(a0, a1, 1.02, .36, (.165, .15), (.27, .25), "velvet", .07, 141 + i, most=.6, folds=.022) for i, (a0, a1) in enumerate(((.6, 1.75), (1.75, 3.14), (3.14, 4.53), (4.53, 5.68)))]
    for s, q in SIDES:  # turned-up collar points
        flap = K.plate([(0, 0), (q * .10, .03), (q * .13, .17), (q * .03, .09)][::int(q)], "velvet", .012, .006, rim="cloth_t", w="spine_03")
        ps.append(move(flap, at=(q * .045, 1.48, .02)))
    if K.lod < 2:
        for i, (y0, y1, w_) in enumerate(((1.30, 1.49, .045), (1.39, 1.52, .058))):
            rows = [[(x * w_ * (.5 + .5 * t), y0 + (y1 - y0) * t - .035 * (1 - abs(x)) * (1 - t), P_front(x * w_, y0 + (y1 - y0) * t) + .060 + i * .008) for x in np.linspace(-1, 1, K.n(7, 4))] for t in (1, .5, 0)]
            ps.append(K.cloth(rows, "wax", out=(0, 0, 1), w="spine_03", gap=.004))
        ps.append(lit(K.ball((0, 1.475, P_front(0, 1.475) + .085), .022, .028, .015, "blood", 8, 5, w="spine_03"), .8))
    return ps


class CountOfTheAir(Vampire):
    """The vampire's bats keep about his shoulders, none about his feet."""
    HOMES = [(.75, 1.75, .30), (-.80, 1.55, .15), (.62, 2.05, -.45), (-.62, 2.00, -.40), (.10, 2.30, -.65)]


AIR = CountOfTheAir(necropolis2.RIG)
necropolis2.RIG.beast_clips.update(AIR.baked())


def u14_flying():
    """In the air: the man on the bat's bones, great wings, the flights of bats around."""
    H = AIR
    ps = list(H.mount(vampire_man()))
    lod = K.lod
    ps += bat_wing("l", 1) + bat_wing("r", -1)
    for p in H.bats(lod):  # small bats, one in each flight
        k = int(np.argmin([np.linalg.norm(p["v"].mean(0) - np.array(h) - (0, 0, z)) for h in H.HOMES for z in (.4, -.12, -.64)])) // 3
        h = np.array(H.HOMES[k])
        if p["v"].mean(0)[2] > h[2] + .1:
            ps.append(P.kitted({**p, "v": h + (p["v"] - h) * .5}, black="black", leaf="blood"))
    return ps


# --- the dead at work -------------------------------------------------------------------------------------------------------
def straw_hat():
    ps = [K.revolve([(.001, .188), (.075, .178), (.118, .145), (.128, .052)], HEAD, "straw", K.n(14, 9, 6), rz=1.14, w="Head", smooth=45, caps=(True, False))]
    rng = np.random.default_rng(155)
    n = K.n(21, 13, 7)
    a = np.linspace(0, 2 * np.pi, n)
    ragged = rng.uniform(.222, .262, n)
    sag = rng.uniform(-.014, .014, n)
    ragged[-1], sag[-1] = ragged[0], sag[0]
    ring_ = lambda r, y: HEAD + np.stack([np.sin(a) * r, np.zeros(n) + y, np.cos(a) * r * 1.06], 1)
    ps.append(K.cloth(np.array([ring_(.120, .058), ring_(.180, .046), ring_(ragged, .016 + sag)]), "straw", "straw_d", out=(0, 1, 0), w="Head", gap=.006))
    if K.lod == 0:
        for i in range(0, n - 1):  # broken straws at the edge
            d = np.array((np.sin(a[i]), 0, np.cos(a[i]) * 1.06))
            at = HEAD + d * (ragged[i] - .012) + (0, .018 + sag[i], 0)
            ps.append(K.tube([at, at + d * rng.uniform(.03, .06) + (0, rng.uniform(-.03, .008), 0)], [.005, .001], "straw" if i % 3 else "straw_d", 3, w="Head"))
        for y, r in ((.105, .124), (.150, .112)):
            ps.append(P.ring("straw_d", r, y, .006, 1.14))
    ps.append(P.ring("leather", .128, .070, .012, 1.14))
    c, s_ = np.cos(.30), np.sin(.30)  # pushed back off the brow
    turn = np.array(((1, 0, 0), (0, c, s_), (0, -s_, c)))
    pivot = HEAD + (0, .06, 0)
    return P.part([{**p, "v": (p["v"] - pivot) @ turn.T + pivot + (0, .030, -.030)} for p in ps])


def basket():
    """A burden basket on the back, full of grave crosses."""
    ps = []
    c = np.array((0, 1.24, -.27))
    ring_ = lambda y, rx, rz: c + np.stack([np.sin(np.linspace(0, 2 * np.pi, K.n(15, 9, 6))) * rx, np.full(K.n(15, 9, 6), y), np.cos(np.linspace(0, 2 * np.pi, K.n(15, 9, 6))) * rz], 1)
    rows = np.array([ring_(-.24, .13, .09), ring_(0, .17, .12), ring_(.22, .19, .13)])
    ps.append(K.cloth(rows, "straw", "wood", out=None, w="spine_02", gap=.012))
    for y, rx, rz in ((-.24, .132, .092), (-.04, .170, .122), (.22, .196, .136)):
        ps.append(K.tube(ring_(y, rx, rz), .018, "leather", K.n(5, 4, 3), w="spine_02", caps=(False, False)))
    if K.lod < 2:
        for i in range(9):
            a = 2 * np.pi * i / 9
            ps.append(K.tube([c + (np.sin(a) * rx, y, np.cos(a) * rz) for y, rx, rz in ((-.24, .14, .10), (0, .18, .13), (.22, .20, .14))], .010, "wood", 4, w="spine_02"))
    for x, lean, h, z in ((-.09, -.22, .34, .0), (.02, .06, .44, -.04), (.11, .30, .30, .02)):
        a = c + (x, .10, z)
        b = a + (np.sin(lean) * h, np.cos(lean) * h, 0)
        ps.append(K.tube([a, b], .016, "iron", 4, w="spine_02"))
        side = np.array((np.cos(lean), -np.sin(lean), 0)) * .07
        q = a + (b - a) * .74
        ps.append(K.tube([q - side, q + side], .015, "iron", 4, w="spine_02"))
    for s in (-1, 1):  # straps over the shoulders
        ps.append(K.tube([(s * .11, 1.43, -.17), (s * .13, 1.53, -.02), (s * .11, 1.40, .115), (s * .12, 1.16, .11), (s * .13, 1.07, -.12)], .014, "leather", 4, w="spine_02", flat=.4, up=(1, 0, 0)))
    return ps


def u15():
    """A skeleton at work: straw hat, a basket of grave crosses on his back, a blue loincloth, a little lantern."""
    ps = P.skeleton(glow=False) + straw_hat()
    ps += P.rags(.68, seed=151, r0=(.165, .13), r1=(.22, .20)) + P.thigh_cloth(.64, seed=152) + P.cord(1.0, .17, .135) + P.cord(.975, .173, .138, .012)
    ps += basket() + wraps("l", .14, .24) + wraps("r", .14, .24)
    c = np.array((-.21, .83, .07))
    lamp = lantern(c)
    w = lambda v: np.eye(len(BONES))[IDX["pelvis"]] + np.zeros((len(v), 1))
    ps += [{**p, "v": c + (p["v"] - c) * .55, "w": w(p["v"])} for p in lamp]
    ps.append(K.tube([c + (0, .10, 0), (-.165, 1.0, .08)], .008, "iron", 3, w="pelvis"))
    return ps


# --- the zombie ---------------------------------------------------------------------------------------------------------------
def u01b():
    """A townsman risen: torn shirt and breeches, ribs through the side, stitched skin, the same dead head as the abomination's."""
    ps = M.torso("corpse", 0, rows=[(.95, .002), (1.12, -.004), (1.30, .012), (1.44, .012), (1.51, .002)])
    for s, q in SIDES:
        ps += M.sleeve(s, "corpse", -.04, .71, .002) + M.hands(s, "corpse")
        ps += M.legging(s, "corpse", .06, .99, .002) + M.foot_shell(s, "corpse", .004, .01)
        ps += M.legging(s, "leather", .46 if q > 0 else .34, 1.0, .016)
    head_c = np.array((0, 1.81, .13))
    head_ = zombie_head()
    ps += [{**p, "v": HEAD + (0, -.004, .004) + (p["v"] - head_c) * .66} for p in head_]
    # the shirt: what is left of it
    ps += M.torso("rag", 0, rows=[(1.24, .014), (1.33, .028), (1.45, .028), (1.515, .014)])
    ps += M.sleeve("l", "rag", -.04, .34, .022)
    ps += M.belt(.99, .032, "leather", .05, "iron") + P.rags(.62, "cloth_t", 161, (.17, .14), (.21, .19), ((-.5, .5), (2.4, 3.9)))
    if K.lod < 2:
        for k, y in enumerate((1.16, 1.21, 1.26)):  # ribs showing through the side
            path = [(np.sin(a) * (P_side(a, y) + .020), y - .03 * (a - .3), np.cos(a) * (P_side(a, y) + .020) - .022) for a in np.linspace(.25, 1.15, 6)]
            ps.append(K.tube(path, [.006, .012, .013, .012, .010, .004], "bone", 5, w="spine_01"))
        for spots, bone in ((((-.07, 1.30), (.0, 1.22), (.04, 1.12)), "spine_01"), (((.02, 1.42), (.09, 1.38), (.14, 1.31)), "spine_03")):
            path = np.array([(x, y, P_front(x, y) + .040) for x, y in spots])
            ps += stitched(path, bone, np.array((0, path[:, 1].mean(), -.02)), .045, .022)
        for s, q in SIDES:
            x = .112 * q
            ps += stitched([(x, .44, .055), (x * 1.02, .33, .06), (x, .22, .04)], "calf_" + s, np.array((x, .33, -.05)), .045, .022)
        ps += chain([(np.sin(a) * .10, 1.52 - .07 * max(np.cos(a), 0), np.cos(a) * .12 - .01) for a in np.linspace(0, 2 * np.pi, K.n(17, 11))], .020, "spine_03", "silver")
    return ps


def P_side(a, y):
    return K.radius(M.trunk, np.array((0, y, -.022)), np.array([(np.sin(a), 0, np.cos(a))]))[0]


def u11():
    """The great spider (kit/necropolis_beast.py); entry() gives it its own maker, this only names it for drive.py."""


UNITS_ = (("N-U01", "Skeleton", u01), ("N-U02", "Bone Spearman", u02), ("N-U03", "Skeleton Archer", u03), ("N-U04", "Bone Crossbowman", u04),
          ("N-U05", "Grave Knight", u05), ("N-U06", "Dread Guard", u06), ("N-U07", "Abomination", u07),
          ("N-U08", "Black Knight", u08_rider), ("N-U12", "Dracula", u12), ("N-U13", "Captain of the Dead", u13), ("N-U13r", "Captain of the Dead on his horse", u13_rider), ("N-U17", "Bone Pikeman", u17),
          ("N-U09", "Lich", u09), ("N-U10", "Ghost", u10), ("N-U14", "Vampire", vampire_man), ("N-U15", "Skeleton", u15), ("N-U16", "Ghost of the Town", u16), ("N-U01b", "Zombie", u01b), ("N-U11", "Black Widow", u11))
GHOSTS = ("N-U10", "N-U16")  # drawn see-through by their own shader, which knows the race atlas only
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
            ps = [p for p in ps if isinstance(p, tuple) or "keep" in p or "part" in p or np.ptp(p["v"], axis=0).max() > .24]
        return [(clean(p[0]), p[1]) if isinstance(p, tuple) else clean(p) for p in ps]
    return make


def straighten(rig):
    """The count stands with his legs straight under him: the borrowed stance of his clips crosses them."""
    FORMS["N-U12"].hover = None  # nor does he hang above the ground: both feet on it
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
        if uid in GHOSTS:
            u["extra"] = {"ghost": True}
            if uid == "N-U16":
                u["work"] = {"walk": "ghost_run", "sit": "ghost_idle"}
        if uid == "N-U11":  # the great beast: skeleton, gait, clips and deck of the old one (giants.py), only the look is new
            beast = necropolis2.GIANT_
            make = lambda lod: [clean(x) for x in necropolis_beast.spider(beast, lod, lambda l: necropolis2.n_u01(l)[:-1])]
            return u | dict(beast=beast, make=make, states=giants.GIANT, extra=beast.extra() | {"kit": True}, pack=beast_pack.pack, budget=(14000, 4000, 1200))
        if uid == "N-U14":
            def fly(lod):
                K.lod, K.count = lod, 0
                return [clean(p) for p in u14_flying()]
            del u["extra"]["kit"]
            return u | dict(beast=AIR, make=fly, states=FLYER, extra={"kit": True}, budget=(8500, 2400, 700))
        if uid == "N-U15":
            u["work"] = WORK
        if uid in HORSES:
            make, arms = rider(fn)
            u |= dict(beast=necropolis2.HORSE, make=make, arms=arms, states=necropolis2.HORSE_STATES)
            return u | ({"budget": BUDGETS[uid]} if uid in BUDGETS else {})
        return u | dict(make=maker(fn), states=states, budget=BUDGETS.get(uid, (9000, 2000, 500)))
    build.run("Necropolis", necropolis2.RIG, *stubs.add("N", [i for i, *_ in UNITS_ if i != "N-U11"], entry, maker, UNITS_))  # the spider has no cell on kit_shade.png
