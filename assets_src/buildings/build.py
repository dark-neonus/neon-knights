"""Builds castle pieces and siege engines. Run in Blender: -P assets_src/buildings/build.py -- <game/assets dir> <race H|N|E|X> [ids...]"""
import json, os, sys, time, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from kit import *
import pieces, texture

OUT, RACE, ONLY = sys.argv[sys.argv.index("--") + 1], sys.argv[sys.argv.index("--") + 2], sys.argv[sys.argv.index("--") + 3:]
TITLE = {"H": "Human", "N": "Necropolis", "E": "Elf", "X": "Shared"}


def debris(kind, lo, hi, rng, n, size, keep_out=0, low=False, floor=0):
    """Loose stones, timber or cloth on the ground, highest in the middle."""
    ps, mid, half = [], (lo + hi) / 2, (hi - lo) / 2
    while len(ps) < n:
        t = rng.normal(0, .55, 2)
        x, z = mid[0] + t[0] * half[0], mid[2] + t[1] * (half[2] + .5)
        if abs(x) < keep_out + .4 or abs(t[0]) > 1.0 or abs(t[1]) > 1.4:
            continue
        s = size * rng.uniform(.45, 1.25)
        y = floor + (0 if low else size * .7 * max(0, 1 - np.hypot(*t)))
        if kind == "wood" or kind == "mix" and rng.random() < .55:
            a, d = rng.uniform(0, np.pi), rng.uniform(.8, 2.0) * size
            v, c = np.array([np.cos(a) * d, rng.uniform(-.05, .35) * size, np.sin(a) * d]), np.array([x, y + .12, z])
            ps.append(beam(c - v, c + v, rng.uniform(.14, .26)))
        elif kind == "cloth":
            ps.append(sheet([[(x + (i - 1) * .7, .06 + rng.uniform(0, .35), z + (j - 1) * .7) for j in range(3)] for i in range(3)]))
        else:
            ps.append(rock((x, y + s * .18, z), (s * rng.uniform(.8, 1.5), s * .75, s), rng.choice(["core", "big", "stone"]), rng))
    return ps


def states(d, rng):
    """Damaged parts, rubble parts and chunk groups of a piece."""
    ps, kind, base, s, f = d["parts"], d.get("debris", "stone"), d.get("floor", 0), d["stump"], np.array(d["size"]) / 2
    lo, hi = np.min([p.lo for p in ps], 0), np.max([p.hi for p in ps], 0)
    a, b = np.array([-f[0], 0, -f[2]]), np.array([f[0], 0, f[2]])
    broken = grounded(carve(ps, [bite(np.array(c, float), r, rng) for c, r in d["bites"]]), base)
    for c, r in d["bites"][:2] if d["kind"] != "bridge" else []:
        k = np.array([np.clip(c[0], a[0], b[0]), 0, np.sign(c[2] or 1) * (f[2] + .2)])
        broken += debris(kind, k - (r * .8, 0, .3), k + (r * .8, 0, .3), rng, 4, min(.7, .3 + r * .16), d.get("keep_out", 0), True)
    top = above(lo, hi, lambda x, z: s * (.75 + .45 * np.sin(x * 1.3 + z * .7) + .3 * np.cos(z * 1.9 - x * .6)), rng, max(1.0, (hi - lo).max() / 9))
    if d["kind"] == "bridge":  # the span falls, the banks stay
        n = len(top.v) // 2
        top.v[:n, 1] = np.where(np.abs(top.v[:n, 0]) > 5.2, s + rng.uniform(-.1, .5, n), -2.5 + rng.uniform(-.2, .4, n))
    rubble = grounded(carve(ps, [top]), base) + debris(kind, a, b, rng, int(np.clip(4 * f[0] * f[2] * .9, 12, 60)), float(np.clip(.45 + s * .16, .5, 1.0)), d.get("keep_out", 0), floor=base)
    return broken, rubble, shatter(ps, d["piece"], rng)


def build(pid, title, d, folder, tex, race):
    rng = np.random.default_rng(zlib.crc32(pid.encode()))
    broken, rubble, groups = states(d, rng)
    g, t, bvh, extra = Glb(race, tex), {}, scene(d["parts"]), {}

    def put(name, ps):
        m = bake(ps, scene(ps), race)
        g.node(name, m, top=True)
        t[name] = len(m["i"]) // 3
    if "nodes" in d:  # moving parts keep their own pivots under the state node
        nodes = d["nodes"]

        def add(name, cuts, state):
            """Adds a part after its children, so nested parts stay nested."""
            ps, pivot, *up = nodes[name]
            kids = [add(n, cuts, state) for n, q in nodes.items() if len(q) > 2 and q[2] == name]
            m = bake(carve(ps, cuts), bvh, race, pivot, .4)
            t[state] = t.get(state, 0) + len(m["i"]) // 3
            return g.node(name, m, np.array(pivot, float) - (nodes[up[0]][1] if up else 0), kids)
        for state, cuts in (("intact", []), ("damaged", [bite(np.array(c, float), r, rng) for c, r in d["bites"]])):
            g.node(state, children=[add(n, cuts, state) for n, q in nodes.items() if len(q) < 3], top=True)
        extra["parts"] = {n: {"pivot": [round(float(x), 3) for x in q[1]], **({"parent": q[2]} if len(q) > 2 else {}), **d.get("motion", {}).get(n, {})} for n, q in nodes.items()}
    else:
        put("intact", d["parts"])
        put("damaged", broken)
    put("rubble", rubble)
    kids = []
    for i, c in enumerate(groups):
        mid = (np.min([p.lo for p in c], 0) + np.max([p.hi for p in c], 0)) / 2
        m = bake(c, bvh, race, mid, .55)
        kids.append(g.node(f"chunk_{i:02d}", m, mid))
        t["chunks"] = t.get("chunks", 0) + len(m["i"]) // 3
    g.node("chunks", children=kids, top=True)
    g.w.save(f"{folder}/{pid}.glb")
    print(pid, title, t, os.path.getsize(f"{folder}/{pid}.glb") // 1024, "KB", flush=True)
    return {"name": title, "race": TITLE[pid[0]], "kind": d["kind"], "hp": d["hp"], "size": [float(x) for x in d["size"]], "tris": [t["intact"]], "tris_by_state": t, "walk": d["walk"],
            **{k: d[k] for k in ("ramp", "ladder", "opening", "crew", "notes") if k in d}, **extra, "source": "Generated by assets_src/buildings"}


t0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
folder, meta = OUT + ("/siege" if RACE == "X" else "/buildings"), {}
os.makedirs(folder, exist_ok=True)
if RACE == "X":
    import siege
    todo = [(f"X-{k}", title, fn, "../buildings/") for k, (title, fn) in siege.ENGINES.items()]
else:
    todo = [(f"{RACE}-{k}", q["HNE".index(RACE)], q[3], "") for k, q in pieces.PIECES.items()]
    if not ONLY:
        texture.build(RACE, folder)
for pid, title, fn, tex in todo:
    if not ONLY or pid[2:] in ONLY:
        race = "H" if RACE == "X" else RACE
        pieces.setup(race, zlib.crc32(pid.encode()))
        meta[pid] = build(pid, title, fn(), folder, tex, race)
json.dump(meta, open(f"{folder}/.meta_{RACE}.json", "w"))
print("done in", round(time.time() - t0), "s")
