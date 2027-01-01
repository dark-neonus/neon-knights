"""First-person weapons and shields taken from the kit: the very parts the unit carries, with bevelled edges and a bound grip.
scripts/first_person.sh runs it, one people at a time: blender -b -P first_person_kit.py -- human|elf|necropolis [W01 ...]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bmesh, bpy
from mathutils import Matrix
import common, pikemen, first_person as F  # first_person does nothing on import here: no model is called like a people
from common import U
from places import place
from gltf import GlbWriter

RACE, *ONLY = sys.argv[sys.argv.index("--") + 1:]
K = __import__("kit_" + RACE)
BEVEL = .0022  # metres, width of the bevel on hard edges
# Weapon number: the unit that carries it and the bone the parts hang on (lowerarm_l: a shield).
GEAR = {"W01": ("U01", "hand_r"), "W02": ("U02", "hand_r"), "W03": ("U03", "hand_l"), "W04": ("U04", "hand_r"), "W05": ("U05", "hand_r"),
        "W06": ("U02", "lowerarm_l"), "W07": ("U05", "lowerarm_l"), "W08": ("U06", "hand_r"), "W09": ("U07", "hand_r"), "W10": ("U08", "hand_r"),
        "W15": ("U17", "hand_r"), "W16": ("U17", "lowerarm_l"),
        "W11": ("U09", "hand_r"), "W12": ("U10", "hand_r"), "W17": ("U19", "hand_r"), "W18": ("U12", "hand_r")}  # staffs of the mages and the summoner, the blade of the king
NEW = ("W11", "W12", "W17", "W18")
GRIPS = {"W01": (.085, 9), "W02": (.14, 14), "W05": (.095, 12), "W08": (.15, 18), "W09": (.13, 14), "W10": (.09, 10), "W15": (.16, 16), "W03": (.075, 8)}


class Pikes(Exception):
    """The pikemen's pike and shield, caught before they are posed (posing needs a whole unit build)."""


def caught(rig, uid, arms, spear):
    raise Pikes({"hand_r": [{**p, "raw": True} for p in spear], "lowerarm_l": [{**p, "raw": True} for p, _ in arms]})


if RACE == "human":
    K.human2.RIG.made = K.human2.RIG.all_clips()  # the fire mage holds his staff as in the pose
if RACE == "necropolis":
    K.necropolis2.RIG.made = {"pike_idle": ([], True)} | K.necropolis2.RIG.all_clips()  # Dracula holds his blade as in the pose
pikemen.gear = caught
pikemen.clips = lambda rig: None
# The pikemen's shield is posed through `held`: hand it back as it is, in the frame of its plate.
common.held = pikemen.held = lambda rig, uid, parts, bone, *a: [{**p, "raw": True, "free": True, "bone": bone} for p in parts]
if hasattr(K, "held"):
    K.held = common.held  # taken over by name when the kit was read
if hasattr(K, "low_cross"):
    K.low_cross = lambda ps, *a, **k: ps  # turns the weapon for the man's own stance: not wanted in the hand


def carried(uid):
    """The parts of a unit held or strapped on: {bone: parts}."""
    if uid == "U19":  # the summoner is made in another file
        me = RACE[0].upper() + "-U19"
        sys.argv[sys.argv.index("--") + 1:] = ["", "", me]
        import summons
        return sorted_(summons.maker(summons.MEN[me][1])(0))
    fn = next(f for i, _, f in K.UNITS_ if i[2:] == uid)
    try:
        made = K.maker(fn)(0)
        if callable(made):  # a rider: the maker of a mounted man
            made = fn(0)
    except Pikes as e:
        return e.args[0]
    except TypeError:
        made = fn()
    while callable(made):
        made = made(0)
    return sorted_(made)


def sorted_(made):
    """By the bone that holds them."""
    out = {}
    for p in made:
        if isinstance(p, dict) and p.get("raw"):
            out.setdefault(p["bone"], []).append(p)
        elif isinstance(p, dict) and p.get("free"):
            total = p["w"].sum(0)
            for bone in ("hand_r", "hand_l", "lowerarm_l"):
                if total[common.IDX[bone]] > .99 * total.sum():
                    out.setdefault(bone, []).append(p)
    return out


def local(p, bone):
    """Back from the man's bind pose into the frame of the grip (a shield: of its plate, facing +z)."""
    if p.get("raw"):
        m = np.eye(4)
    elif bone == "lowerarm_l":
        m = np.eye(4)
        m[:3, 0], m[:3, 1], m[:3, 2] = (-1, 0, 0), (0, 0, 1), (0, 1, 0)
    else:
        m = np.array(U.GR if bone == "hand_r" else U.GL)
    r = m[:3, :3]
    f, uv = p["f"], p["uv"]
    if np.linalg.det(r) < 0:
        f, uv = f[:, ::-1], uv[:, ::-1]
    uv = uv if uv.ndim == 3 else uv[f]
    tint = np.asarray(p.get("tint", 1.0), float)
    tint = np.full(len(f), tint) if tint.ndim == 0 else tint if len(tint) == len(f) else tint[f].reshape(len(f), -1).mean(1) if len(tint) == len(p["v"]) else np.full(len(f), 1.0)
    tint = tint.reshape(len(f), -1)[:, 0]
    return {"v": (p["v"] - m[:3, 3]) @ np.linalg.inv(r).T, "f": f, "uv": uv, "tint": tint, "tile": "kit", "fire": False}


def split(p):
    """What shines apart from the rest: tint above 1.5 means light, as in common.write, not the side's colour."""
    k = np.clip((p["tint"] - 1.5) * 2, 0, 1)
    out = []
    for g in np.unique(k.round(2)):
        on = k.round(2) == g
        out.append({**p, "f": p["f"][on], "uv": p["uv"][on], "tint": np.zeros(on.sum()) if g else p["tint"][on], "glow": float(g) * 2.0})
    return out


def bevel(me):
    """A narrow bevel on the hard edges, so that they catch the light."""
    bm = bmesh.new()
    bm.from_mesh(me)
    hard = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > .7 and e.calc_length() > .012]
    if hard:
        bmesh.ops.bevel(bm, geom=hard, offset=BEVEL, segments=1, affect="EDGES", clamp_overlap=True)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    return me


for wid, (uid, bone) in GEAR.items():
    out_id = "%s-%s" % (RACE[0].upper(), wid)
    if ONLY and wid not in ONLY or wid not in NEW and not os.path.exists("%s/%s/units/%s.glb" % (F.ASSETS, RACE, out_id)):
        continue
    try:
        have = carried(uid)
        if bone not in have and wid in NEW:
            continue
        have = have if bone in have else carried("U05")  # elven riders: the swordsman's blade
        parts = [local(p, bone) for p in have[bone]]
    except Exception as e:  # the old model stays
        import traceback; traceback.print_exc()
        print(out_id, "kept as it was:", type(e).__name__, e, flush=True)
        continue
    w, extra = GlbWriter(), []
    if bone == "lowerarm_l":  # centred, as the old shields
        v = np.concatenate([p["v"] for p in parts])
        mid = (v.max(0) + v.min(0)) / 2
        parts = [{**p, "v": p["v"] - mid} for p in parts]
    if wid == "W03":  # the game draws the string, because it bends
        thin = lambda p: np.ptp(p["v"][:, 1]) > .8 and np.ptp(p["v"][:, 0]) < .02 and np.ptp(p["v"][:, 2]) < .02
        cord = [p for p in parts if thin(p)]
        v = np.concatenate([p["v"] for p in (cord or parts)])
        for n, i in (("string_top", v[:, 1].argmax()), ("string_bottom", v[:, 1].argmin())):
            w.j["scenes"][0]["nodes"].append(w.node(name=n, translation=[float(q) for q in v[i]]))
        parts = [p for p in parts if not thin(p)]
    if wid in GRIPS:  # leather cord round the grip, as thick as what it binds, with a collar at both ends
        half, turns = GRIPS[wid]
        v = np.concatenate([p["v"][p["f"]].reshape(-1, 3) for p in parts])
        near = v[(np.abs(v[:, 1]) < half + .06) & (np.hypot(v[:, 0], v[:, 2]) < .05)]
        r = float(np.clip(np.percentile(np.hypot(near[:, 0], near[:, 2]), 30) if len(near) else .018, .016, .030)) + .0025
        extra = [F.wrap(-half, half, r, turns=turns, oval=1.0 if wid == "W03" else .9)]
        extra += [F.turned([(r, y - .006), (r + .004, y - .003), (r + .004, y + .003), (r, y + .006)], "darksteel") for y in (-half, half)]
    if bone == "lowerarm_l":  # planks, battens and a leather grip on the side the player sees
        parts, back = F.shield_back(parts)
        extra = back
    parts = [q for p in parts for q in split(p)]
    soft = wid in ("W11", "W12", "W17")  # round staffs: a bevel would pull their surface across the picture
    meshes = [F.mesh(p) if soft else bevel(F.mesh(p)) for p in parts] + [F.smooth(p, 0, fix=True) for p in extra]
    for me, p in zip(meshes, parts):
        me["tile"], me["fire"], me["glow"] = "kit", False, p.get("glow", 0.0)
    tris = F.node(w, "weapon", (0, 0, 0), meshes, .10)
    w.save(place(out_id, "glb", kind="arms"))
    v = np.concatenate([p["v"] for p in parts])
    print(out_id, tris, " ".join("%.2f:%.2f" % x for x in zip(v.min(0), v.max(0))), flush=True)
