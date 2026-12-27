"""Later Human units: crossbowman, heavy knight, paladin, horseman, mages, war elephant. Run: scripts/more_units.sh [ids] (after the first ones, scripts/units.sh)"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from giants import *
from folk import *
import heroes
from rig import BASE as PACKS
from gltf import Gltf
from more_clips import More

FIRE, ICE = "glow", "leaf"


class HumanRig(More, Rig):
    pass


limb, torso, on = U.limb, U.torso, lambda p, b: S.rigid(strip(p), b)
FIT = U.fit
soft = lambda ps: [(p, abs(t) or 60) for p, t in ps]


def man():
    """Clothed man without head and weapon."""
    return soft([(U.peasant_legs, 400), (U.peasant_arms, 240), (U.hands, 380)] + U.boots())


def faces(lod, n=520):
    return soft(U.head_set(n)) if lod < 2 else [(U.heads, 60)]


def plume(c, lod, high=.30, back=.24, mat="cloth", tint=1):
    n = pick(lod, 6, 5, 3)
    rows = [[(np.sin(q) * .034 * k, .13 + high * np.sin(t * 2.0), -.01 - back * t * 1.1 + .034 * k * np.cos(q)) for q in np.arange(n) * 2 * np.pi / n] for t, k in ((0, .5), (.25, 1.1), (.55, 1.5), (.85, 1.1), (1, .2))[::pick(lod, 1, 1, 2)]]
    return S.rigid(S.grid(np.array(rows) + c, mat, cap=(True, True), tint=tint, smooth=60), "Head")


def cap_e(lod, y0=.18, w0=.40, seed=4, mat="cloth", tint=1.0, **k):
    return cape(y0, 1.47, w0, .20, -.36, -.185, pick(lod, 8, 6, 3), pick(lod, 6, 4, 2), mat, tint=tint, seed=seed, **k)


def h_u04(lod):
    n = pick(lod, 14, 9, 6)
    ps = faces(lod) + man() + [(U.peasant_body, 480)]
    ps += [torso([(-.06, .030), (.25, .032), (.6, .034), (.92, .026)], n, "quarter", smooth=70, vr=(0, .5)), U.skirt(.58, 1.0, .07, "quarter", segs=n, vr=(.5, 1)), torso([(.06, .044), (.15, .044)], n, "leather")]
    c = HEAD + [0, .018, -.004]  # mail hood and a wide iron hat
    ps += [on(S.lathe([(.180, -.235), (.110, -.165), (.104, -.06), (.108, .05)], n, "mail", rz=1.14, center=c + [0, 0, -.014], arc=(.60, 2 * np.pi - .60), double=lod < 2, smooth=70), "Head"),
           on(S.lathe([(.110, .02), (.116, .05), (.100, .11), (.055, .150), (0, .165)], n, "steel", rz=1.2, center=c), "Head"), on(S.lathe([(.108, .030), (.215, -.022), (.217, -.014), (.112, .050)], n, "steel", rz=1.12, center=c, smooth=30), "Head"),
           on(S.lathe([(.118, .046), (.118, .066)], n, "cloth", rz=1.2, center=c, tint=1), "Head")]
    m = aim((0, 1.12, -.215), (0, 1, -.04), (0, 0, -1))  # tall shield on the back
    a = np.linspace(-.62, .62, pick(lod, 7, 5, 3))
    pav = [S.grid([[(.40 * np.sin(q), y, .40 * np.cos(q) - .40) for q in a] for y in (-.52, 0, .42)], "cloth", closed=False, double=True, tint=1, smooth=60), S.box((.05, .92, .03), "wood", (0, -.05, .012)), S.box((.42, .05, .03), "wood", (0, .16, -.02))]
    ps += [S.place(strip(p), m, "spine_03") for p in pav]
    q = aim((-.19, .93, .02), (-.12, 1, -.12), (0, 0, 1))
    ps += [S.place(S.lathe([(.040, -.15), (.050, .12), (.044, .12)], pick(lod, 7, 5, 4), "leather", cap=(True, True)), q, "pelvis")] + ([S.place(S.box((.05, .07, .05), "white", (0, .15, 0)), q, "pelvis")] if lod < 2 else [])
    ps += [limb("lowerarm", "hand", ["lowerarm"], [(.25, .022), (.9, .016)], pick(lod, 9, 6, 4), "leather", s) for s in "lr"]
    return ps + [keep(S.place(crossbow(lod), GR, "hand_r"))]


def plates():
    """The knight without helmet, sword and shield."""
    return soft(U.knight()[:-3])


def h_u06(lod):
    n, k = pick(lod, 16, 10, 6), pick(lod, 9, 6, 4)
    ps = plates() + guard("l", lod, .150) + guard("r", lod, .150)
    ps += [torso([(.16, .064), (.34, .078), (.64, .088), (.88, .064)], n, "darksteel", smooth=45), torso([(.30, .084), (.36, .086)], n, "gold"), U.skirt(.52, 1.02, .10, "mail", segs=n), U.skirt(.58, 1.04, .140, "cloth", segs=n, tint=1)]
    c = HEAD + [0, .012, .006]
    ps += [on(S.lathe([(.150, -.20), (.128, -.12), (.136, -.02), (.128, .06), (.085, .135), (0, .165)], n, "darksteel", rz=1.22, center=c, smooth=35), "Head"),
           on(S.lathe([(.1375, -.004), (.1375, .018)], k, "black", rz=1.225, center=c, arc=(-.95, .95)), "Head"), on(S.box((.03, .30, .03), "gold", c + [0, -.03, .158]), "Head")]
    if lod < 2:
        ps += [on(S.lathe([(.1385, a), (.1385, b)], n, "gold", rz=1.225, center=c), "Head") for a, b in ((.022, .040), (-.026, -.010))]
    ps += [plume(c + [0, .01, 0], lod, .34, .34)]
    for s in "lr":
        ps += [limb("calf", "foot", ["calf"], [(.02, .060), (.35, .062), (.9, .054)], k, "darksteel", s, smooth=40), limb("thigh", "calf", ["thigh"], [(.08, .034), (.5, .040), (.95, .034)], k, "darksteel", s, smooth=40),
               limb("lowerarm", "hand", ["lowerarm"], [(-.05, .046), (.15, .048), (.65, .034), (1.0, .050)], k, "darksteel", s, smooth=40)]
    return ps + [keep(S.place(GREATSWORD, GR, "hand_r"))]


def wings(lod, c, mat="gold", k=1.0):
    out = []
    for sx in (-1, 1):
        for i in range(pick(lod, 5, 3, 2)):
            o = c + V(sx * .128, .02 + .018 * i, -.02 - .018 * i)
            out.append(S.rigid(S.place(leaf((.30 - .035 * i) * k, .075 * pick(lod, 1, 1.4, 1.9), mat, bend=.25, n=pick(lod, 3, 2, 2)), aim(o, (sx * (.35 + .16 * i), 1 - .13 * i, -.45 - .12 * i), (sx, -.2, .4))), "Head"))
    return out


def h_u07(lod):
    n = pick(lod, 16, 10, 6)
    ps = plates() + guard("l", lod, .165, "white") + guard("r", lod, .165, "white")
    ps += [torso([(.16, .060), (.34, .074), (.64, .082), (.88, .060)], n, "white", smooth=45), torso([(.80, .076), (.90, .062)], n, "gold"), torso([(.05, .074), (.16, .076)], n, "gold")]
    m = aim((0, 1.27, .245), (0, 1, .06), (0, 0, 1))
    ps += [S.place(strip(p), m, "spine_03") for p in (S.box((.045, .26, .02), "gold"), S.box((.17, .045, .02), "gold", (0, .045, 0)))]
    for sign in (1, -1):  # long tabard in front and behind
        rows = [[(sign * a * (.15 + .05 * t), 1.0 - .80 * t, sign * (.165 + .07 * t - .056 * a * a) - .03) for a in np.linspace(-1, 1, pick(lod, 5, 4, 2))] for t in pick(lod, (0, .35, .7, 1), (0, .5, 1), (0, 1))]
        p = cloth(np.array(rows)[::-1], "cloth", tint=1, smooth=60)
        ps.append({**p, "w": legs_follow(p["v"], .2, 1.0, .85)})
    c = HEAD + [0, .012, .004]
    ps += [on(S.lathe([(.108, -.17), (.128, -.11), (.133, .02), (.122, .095), (.075, .150), (0, .168)], n, "white", rz=1.2, center=c, smooth=40), "Head"), on(S.lathe([(.135, .0), (.135, .024)], pick(lod, 9, 6, 4), "black", rz=1.205, center=c, arc=(-.95, .95)), "Head"),
           on(S.box((.026, .27, .02), "gold", c + [0, -.02, .158]), "Head"), on(S.lathe([(.136, .030), (.138, .056)], n, "gold", rz=1.205, center=c), "Head")] + wings(lod, c)
    o, k = c + V(0, .06, -.20), pick(lod, 12, 8, 6)  # sun behind the head
    ps.append(keep(lit(S.place(S.lathe([(.205, -.008), (.235, 0), (.205, .008)], pick(lod, 20, 12, 7), "gold"), aim(o, (0, 0, 1), (0, 1, 0)), "spine_03"))))
    if lod < 2:
        for i in range(k):
            a = 2 * np.pi * i / k
            d = V(np.sin(a), np.cos(a), 0)
            ps.append(keep(lit(spike(o + d * .225, o + d * (.29 if i % 2 else .36), .022, "gold", "spine_03", 4))))
    ps.append(cap_e(lod, .12, .46))
    return ps + [keep(S.place(maul(lod, "wood", "steel", "gold"), GR, "hand_r"))]


def robed(lod, trim, mat="cloth", tint=1.0):
    n = pick(lod, 16, 10, 6)
    ps = faces(lod) + soft([(U.hands, 340)] + (U.boots() if lod == 0 else []))
    ps += [torso([(-.08, .030), (.2, .034), (.55, .040), (.85, .034), (1.0, .018)], n, mat, tint=tint, smooth=70), robe(lod, mat, tint, .06, .15)]
    rows = [[(a * (.045 + .015 * t), 1.40 - 1.30 * t, .137 + .155 * t ** .8 + .02 * (t < .3)) for a in (-1, 1)] for t in pick(lod, (0, .15, .32, .6, 1), (0, .3, 1), (0, 1))]
    p = cloth(np.array(rows)[::-1], trim, smooth=60)
    ps += [{**p, "w": legs_follow(p["v"], .06, 1.03, .62)}, S.rigid(S.lathe([(.172, -.035), (.180, 0), (.172, .035)], n, "leather", rz=.86, center=(0, 1.02, -.03)), "pelvis")]
    for s in "lr":
        ps += sleeve(FIT, s, lod, mat, tint)
    return ps


def h_u09(lod):
    """Fire mage: wide pointed hat, beard, orange trim."""
    n = pick(lod, 16, 10, 6)
    c = HEAD + [0, .030, -.012]
    ps = robed(lod, "gold") + long_beard(lod, "hair", .26)
    ps += [on(S.lathe([(.100, .030), (.255, .004), (.262, .012), (.112, .060)], n, "cloth", rz=1.06, center=c, tint=1, smooth=40), "Head"), on(S.lathe([(.116, .040), (.116, .072)], n, FIRE, rz=1.12, center=c), "Head"),
           sweep([c + V(0, .05, 0), c + V(0, .14, -.005), c + V(.005, .25, -.03), c + V(.012, .34, -.09), c + V(.018, .37, -.17)], [.112, .088, .055, .030, .003], pick(lod, 11, 7, 4), "cloth", "Head", tint=1), mantle(lod, "cloth", 1.0, .245, .16)]
    if lod < 2: ps += [mantle(lod, "gold", 0, .250, .175), torso([(.90, .058), (1.0, .040)], n, "gold")]
    return ps + [keep(S.place(fire_staff(lod), GR, "hand_r"))]


def h_u10(lod):
    """Ice mage: white furs, white beard, a crown of ice."""
    n, k = pick(lod, 16, 10, 6), pick(lod, 7, 5, 3)
    c = HEAD + [0, .0, -.012]
    ps = robed(lod, ICE) + long_beard(lod, "white", .34) + [mantle(lod, "white", 0, .262, .15, .03), (lambda p: {**p, "w": legs_follow(p["v"], .06, 1.03, .62)})(S.lathe([(.310, -.022), (.330, 0), (.310, .022)], n, "white", rz=.95, center=(0, .085, -.055)))]
    ps += [on(S.lathe([(.100, -.17), (.112, -.05), (.114, .05), (.092, .110), (.045, .146), (0, .155)], n, "cloth", rz=1.16, center=c, arc=(.80, 2 * np.pi - .80), double=lod < 2, tint=1, smooth=60), "Head"),
           on(S.lathe([(.116, .040), (.112, .070), (.104, .118)], n, "white", rz=1.17, center=c, smooth=50), "Head")]
    for i in range(k):
        a = (i - (k - 1) / 2) * .42 * pick(lod, 1, 1.4, 2.2)
        o = c + V(np.sin(a) * .112, .075, np.cos(a) * .131)
        ps.append(keep(lit(spike(o, o + V(np.sin(a) * .03, .17 - .05 * abs(a), np.cos(a) * .03), .020, ICE, "Head", 4, smooth=10))))
    ps += [limb("lowerarm", "hand", ["lowerarm"], [(.86, .082), (.96, .090), (1.0, .075)], pick(lod, 9, 6, 4), "white", s, smooth=60) for s in "lr"]
    return ps + [keep(S.place(ice_staff(lod), GR, "hand_r"))]


GREATSWORD, RIDERSWORD = S.sword(1.28, .072, .34, .38, True), S.sword(1.05, .058, .24, .19, True)
fire_staff = lambda lod: staff(lod, "wood", "gold", cage(lod, .60, .080, .20) + [flame(lod, (0, .70, 0), .34, .075, FIRE, "white")])
ice_staff = lambda lod: staff(lod, "white", "steel", cage(lod, .60, .055, .16, "steel") + [crystal(lod, (0, .66, 0), .34, .050, ICE)])


def rider(lod):
    """Knight with a high plume, cape and heater shield."""
    c, n = HEAD + [0, .012, .0], pick(lod, 14, 9, 6)
    ps = plates() + [on(S.lathe([(.104, -.16), (.124, -.10), (.127, .03), (.114, .10), (.068, .148), (0, .160)], n, "steel", rz=1.2, center=c, smooth=35), "Head"), on(S.lathe([(.129, .006), (.129, .030)], pick(lod, 9, 6, 4), "black", rz=1.205, center=c, arc=(-.95, .95)), "Head"), plume(c, lod, .36, .40)]
    ps += guard("l", lod, .115, layers=2) + guard("r", lod, .115, layers=2)
    return ps + [cap_e(lod, .72, .34), (U.on_forearm(S.shield("heater"), .04), 60 if lod == 2 else 400), keep(S.place(RIDERSWORD, GR, "hand_r"))]


def h_u08(lod):
    return HORSE.flesh(lod) + HORSE.tack(lod) + HORSE.mount(rider(lod))


# --- general, angel, townspeople --------------------------------------------------------------------------------------------------
def captain(lod, horse=False):
    """Captain: gilded plate, open helmet with a crest from ear to ear, fur, long cloak and a banner."""
    n, k = pick(lod, 16, 10, 6), pick(lod, 9, 6, 4)
    ps = plates() + faces(lod, 460) + guard("l", lod, .158) + guard("r", lod, .158)
    ps += [torso([(.16, .062), (.34, .074), (.64, .083), (.88, .060)], n, "steel", smooth=45), torso([(.80, .078), (.90, .063)], n, "gold"), torso([(.30, .078), (.36, .080)], n, "gold"), torso([(.03, .072), (.14, .074)], n, "gold"),
           U.skirt(.62, 1.03, .12, "cloth", segs=n, tint=1)]
    c = HEAD + [0, .012, -.002]
    ps += [on(S.lathe([(.112, .028), (.118, .055), (.104, .110), (.060, .152), (0, .166)], n, "steel", rz=1.2, center=c, smooth=40), "Head"), on(S.lathe([(.112, -.150), (.126, -.10), (.122, .02), (.118, .05)], n, "steel", rz=1.18, center=c, arc=(1.05, 2 * np.pi - 1.05), double=lod < 2, smooth=40), "Head"),
           on(S.lathe([(.120, .030), (.122, .058)], n, "gold", rz=1.2, center=c), "Head")]
    rows = []
    for a in np.linspace(-1.45, 1.45, pick(lod, 13, 8, 5)):  # crest across the helmet
        d, o = V(math.sin(a), math.cos(a), 0), c + V(0, .040, -.012)
        rows.append([o + d * q + V(0, 0, z) for q, z in ((.105, -.026), (.105, .026), (.250, .036), (.268, 0), (.250, -.036))])
    ps.append(on(S.grid(np.array(rows), "cloth", cap=(True, True), tint=1, smooth=35), "Head"))
    ps += [mantle(lod, "white", 0, .262, .10, .03), cap_e(lod, .74 if horse else .10, .36 if horse else .46)]
    for s in "lr" if lod < 2 else "":
        ps += [limb("calf", "foot", ["calf"], [(.02, .056), (.35, .058), (.9, .050)], k, "steel", s, smooth=40), limb("lowerarm", "hand", ["lowerarm"], [(-.05, .042), (.15, .044), (.65, .030), (1.0, .046)], k, "steel", s, smooth=40)]
        if lod < 2:
            ps += [limb("lowerarm", "hand", ["lowerarm"], [(.86, .044), (1.0, .050)], k, "gold", s), limb("calf", "foot", ["calf"], [(.0, .060), (.07, .062)], k, "gold", s)]
    bow = S.bow() if lod == 0 else strip(sweep([(0, y, -.20 * (1 - (abs(y) / .78) ** 2)) for y in np.linspace(-.78, .78, pick(lod, 9, 7, 4))], .014, 3, "wood", "Head"))
    return ps + standard(lod) + [keep(S.place(bow, ON_BACK, "spine_03")), keep(S.place(RIDERSWORD if horse else S.sword(1.02, .062, .28, .20, True), GR, "hand_r"))]


def captain_rides(lod):
    return HORSE.flesh(lod) + HORSE.tack(lod, y0=.62, length=.92) + HORSE.mount(captain(lod, True))


def h_u14(lod):
    """Angel knight: white and gold plate, a ring of light, great wings of feathers."""
    n, k = pick(lod, 14, 8, 5), pick(lod, 9, 6, 4)
    ps = faces(lod, 420) + soft([(U.hands, 300)]) + tresses(lod, "hair", .30, 1.795, 3.9, (2, 1, 1), 1.1)
    ps += [torso([(-.06, .024), (.6, .028), (.97, .012)], n, "white", smooth=70), torso([(.18, .052), (.34, .066), (.64, .074), (.88, .050)], n, "white", smooth=45), torso([(.80, .070), (.89, .055)], n, "gold"), torso([(.02, .040), (.17, .058)], n, "gold"),
           U.skirt(.50, 1.02, .10, "white", segs=pick(lod, 14, 9, 6))]
    for sign in (1, -1):  # tabard of his side in front and behind
        rows = [[(sign * a * (.10 + .05 * t), 1.0 - .66 * t, sign * (.175 + .11 * t - .05 * a * a) - .03) for a in np.linspace(-1, 1, pick(lod, 5, 3, 2))] for t in pick(lod, (0, .35, .7, 1), (0, .5, 1), (0, 1))]
        p = cloth(np.array(rows)[::-1], "cloth", tint=1, smooth=60)
        ps.append({**p, "w": legs_follow(p["v"], .3, 1.0, .9)})
    ps += guard("l", lod, .128, "white", layers=2) + guard("r", lod, .128, "white", layers=2)
    for s in "lr":
        ps += [limb("upperarm", "lowerarm", ["upperarm", "clavicle"], [(-.1, .022), (.5, .024), (1.03, .020)], k, "white", s, smooth=65), limb("lowerarm", "hand", ["lowerarm"], [(-.06, .034), (.15, .036), (.65, .022), (1.0, .040)], k, "gold", s, smooth=40),
               limb("thigh", "calf", ["thigh"], [(.0, .018), (.5, .022), (1.02, .018)], k, "white", s, smooth=60), limb("calf", "foot", ["calf"], [(-.05, .046), (.10, .048), (.35, .046), (.95, .034)], k, "gold", s, smooth=45)]
    ps += U.boots("leather") if lod == 0 else [(p, 40 if lod == 1 else 12) for p, _ in U.boots("leather")]
    if lod < 2:
        ps.append(on(S.lathe([(.099, 0), (.104, .012), (.100, .030)], n, "gold", rz=1.18, center=HEAD + [0, .055, -.004], double=True), "Head"))
    ps.append(keep(lit(on(S.place(S.lathe([(.150, -.010), (.172, 0), (.150, .010), (.140, 0), (.150, -.010)], pick(lod, 18, 10, 6), "gold"), aim(HEAD + [0, .285, -.05], (0, 1, -.25), (0, 0, 1))), "Head"))))
    return ANGEL.mount(ps + [keep(lit(S.place(S.sword(1.18, .066, .30, .22, True), GR, "hand_r"), .22))]) + ANGEL.wing.make(ANGEL, lod)


def h_u15(lod):
    """Peasant: straw hat, neckerchief, leather apron."""
    n = pick(lod, 14, 9, 6)
    ps = faces(lod, 560) + man() + [(U.peasant_body, 560), apron(lod, .50, .16, "leather"), torso([(.02, .040), (.09, .040)], n, "leather")] + [limb("lowerarm", "hand", ["lowerarm"], [(-.08, .026), (.5, .020), (.97, .012)], pick(lod, 9, 6, 4), "white", s, smooth=65) for s in "lr"] + straw_hat(HEAD + [0, .030, -.004], n)
    return ps + ([torso([(.80, .030), (1.02, .012)], n, "cloth", tint=1)] if lod < 2 else [])


WOMAN = {}


def women():
    """Head, hands and clothes of the woman, from the same packs. Her skin has a picture of its own in beasts.png."""
    if not WOMAN:
        g = Gltf(PACKS + "Base Characters/Godot - UE/Superhero_Female_FullBody.gltf")
        bind = g.bind()
        for p in g.prims():
            v, w = U.rig.reduce(p, bind)
            big = len(v) > 3000
            WOMAN.setdefault("skin" if big else "face", []).append({"v": v, "f": p["f"], "uv": atlas.remap(p["uv"], "own3" if big else "eye" if "Eyes" in p["mat"] else "hair")[p["f"]], "w": w, "tint": np.zeros(len(p["f"])), "smooth": 60})
        she = WOMAN["skin"][0]
        WOMAN["fit"] = S.Body(she["v"], she["w"])
        WOMAN["head"] = U.cut(she, (she["w"][:, IDX["Head"]] + she["w"][:, IDX["neck_01"]] > .6) & (she["v"][:, 1] > 1.47))
        WOMAN["hands"] = U.cut(she, she["w"][:, IDX["hand_l"]] + she["w"][:, IDX["hand_r"]] > .3)
        for n, tint in (("Body", 1.0), ("Arms", 0.0)):
            WOMAN[n] = U.part("Female_Peasant_" + n, "peasant", tint)
    return WOMAN


def h_u16(lod):
    """Peasant woman: headscarf, bodice, long skirt and a white apron."""
    q, n = women(), pick(lod, 14, 9, 6)
    ps = [(q["head"], pick(lod, 560, 200, 50)), (q["hands"], pick(lod, 340, 90, 24)), (q["Body"], 420), (q["Arms"], 260)] + ([(p, 60) for p in q["face"]] if lod < 2 else [])
    ps += [q["fit"].tube((0, .98, -.02), (0, 1.47, -.02), U.TORSO, [(.06, .020), (.30, .017), (.58, .022)], n, "leather", smooth=60), wide_skirt(lod, .10, "quarter"), wide_skirt(lod, .30, "cloth", 1.0, .15), apron(lod, .34, .17, "white", 1.12)]
    c = HEAD + [0, -.005, -.018]
    ps += [on(S.lathe([(.088, -.135), (.104, -.06), (.108, .03), (.092, .092), (.050, .130), (0, .140)], n, "white", rz=1.14, center=c, arc=(.92, 2 * np.pi - .92), double=lod < 2, smooth=70), "Head"), on(S.lathe([(.109, .035), (.098, .085), (.052, .131), (0, .142)], n, "white", rz=1.15, center=c, smooth=70), "Head")]
    if lod < 2:
        ps += [sweep([c + V(0, -.02, -.115), c + V(.01, -.12, -.150), c + V(.02, -.25, -.150)], [.035, .050, .006], 5, "white", "Head", flat=.5), sweep([c + V(-.075, -.115, .055), c + V(0, -.150, .080), c + V(.075, -.115, .055)], .018, 5, "white", "Head", flat=.6)]
    return ps + [(p, pick(lod, 90, 40, 10)) for p, _ in U.boots("leather")]


RIG = HumanRig()
HORSE, GIANT_, ANGEL = Horse(RIG), Elephant(RIG), Angel(RIG)
PICTURES = lambda: [animals.picture("horse"), animals.picture("elephant"), feather_picture((.93, .91, .86), (.74, .69, .60), (1.0, .93, .74)), atlas.load(PACKS + "Base Characters/Textures/T_Superhero_Female_Light_BaseColor.png", 1024)]
RIG.beast_clips = {**HORSE.baked(), **GIANT_.baked(), **ANGEL.baked()}
SRC_ = "Quaternius (CC0) body, clothes and animations; armour, robes and weapons generated"
kind = lambda *a, source=SRC_: soldier(*a, source)
UNITS = {"H-U04": kind("Crossbowman", h_u04, XBOW), "H-U06": kind("Heavy Knight", h_u06, GREAT), "H-U07": kind("Paladin", h_u07, MAUL),
         "H-U08": dict(name="Horseman", beast=HORSE, make=h_u08, arms=rider, states=HORSE_STATES, source="Generated horse and armour; rider's body Quaternius (CC0)"),
         "H-U09": kind("Fire Mage", h_u09, CAST), "H-U10": kind("Ice Mage", h_u10, CAST)}
UNITS["H-U11"] = giant("War Elephant", GIANT_, elephant, lambda lod: soft(U.swordsman()[:-1]), "Generated; driver's body Quaternius (CC0)")
SWORDS = ["sword_idle", "run", "attack_slash", "attack_backhand", "attack_overhead", "attack_lunge"]
PACK = "Quaternius (CC0) body, clothes and animations; "
UNITS |= {"H-G01": spirit_unit(HORSE, "Spirit horse"), "H-U13": kind("Captain", captain, SWORDS), "H-U13r": dict(name="Captain on his horse", beast=HORSE, make=captain_rides, states=HORSE_STATES, source=SRC_),
          "H-U14": dict(name="Angel Knight", beast=ANGEL, make=h_u14, states=FLYER, source="Generated wings and armour; body Quaternius (CC0)"),
          "H-U15": dict(name="Peasant", make=h_u15, states=BRAWL, work=WORK, source=PACK + "hat and apron generated"), "H-U16": dict(name="Peasant Woman", make=h_u16, states=BRAWL, work=WORK, source=PACK + "skirt and scarf generated")}
UNITS["H-U12"] = kind("King", heroes.human_king, SWORDS) | {"states": ["count_idle", *SWORDS[1:]], "budget": heroes.HERO}
UNITS["H-U13"]["budget"], UNITS["H-U13r"]["budget"] = GENERAL, GENERAL_RIDES
WEAPONS = {"H-W13": ("Hoe", hoe()), "H-W14": ("Mallet", mallet()), "H-W04": ("Crossbow", crossbow(0)), "H-W08": ("Greatsword", GREATSWORD), "H-W09": ("Great maul", maul(0, "wood", "steel", "gold")), "H-W10": ("Rider's sword", RIDERSWORD), "H-W11": ("Staff of fire", fire_staff(0)), "H-W12": ("Staff of ice", ice_staff(0))}
import pikemen
UNITS["H-U17"] = pikemen.unit("Pikeman", pikemen.h_u17, RIG, "Quaternius (CC0) body, clothes and animations; armour, shield and pike generated")
WEAPONS |= {"H-W15": ("Pike", pikemen.weapon(pikemen.pike_of_men())), "H-W16": ("Pikeman's shield", pikemen.shield_piece(pikemen.arms_of_men()))}
if __name__ == "__main__":
    U.atlas.build(U.OUT + "/atlas.png")
    write(U.OUT, "Human", RIG, None, None, UNITS, WEAPONS, PICTURES)
