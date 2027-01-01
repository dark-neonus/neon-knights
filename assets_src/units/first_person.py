"""Close-up versions of the arms, weapons and shields for the first-person view, made from the finished unit models:
rounder shapes, closed wrists, new human swords, shield backs, baked shade (COLOR.r) and worn edges (COLOR.g).
Run: scripts/first_person.sh [ids]"""
import glob, json, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "base"))
import bmesh, bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import atlas, shapes as S
from gltf import GlbWriter, Gltf
from places import ASSETS, place
from rig import norm

# Weapons and shields that first_person_kit.py makes from the parts of the kit units.
FROM_KIT = {"W01", "W02", "W03", "W04", "W05", "W06", "W07", "W08", "W09", "W10", "W15", "W16"}
ONLY = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
METAL = {"steel", "darksteel", "gold", "black", "glow"}
RNG = np.random.default_rng(5)
RAYS = [Vector(norm(q)) for q in RNG.normal(size=(22, 3))]


def tile_of(uv):
    p = uv.mean(1) * atlas.SIZE
    out = np.full(len(uv), "skin", object)
    for name, (x, y, s) in atlas.RECT.items():
        out[((p >= [x, y]) & (p < [x + s, y + s])).all(1)] = name
    return out


def read(path):
    """Mesh nodes of a model: name, offset and one piece per material tile."""
    g = Gltf(path)
    for n in g.j["nodes"]:
        if "mesh" in n:
            pr = g.j["meshes"][n["mesh"]]["primitives"][0]
            a = pr["attributes"]
            f = g.acc(pr["indices"]).reshape(-1, 3).astype(int)
            uv, tint = g.acc(a["TEXCOORD_0"]).astype(float)[f], g.acc(a["TEXCOORD_1"])[:, 0].astype(float)[f].mean(1)
            t = tile_of(uv)
            if "COLOR_0" in a:  # flames keep their glow and the height that makes them dance
                t = np.where((g.acc(a["COLOR_0"])[:, 2][f] > .02).any(1), t.astype(str) + "*", t.astype(str)).astype(object)
            yield n["name"], n.get("translation", [0, 0, 0]), [{"v": g.acc(a["POSITION"]).astype(float), "f": f[t == k], "uv": uv[t == k], "tint": tint[t == k], "tile": k.partition("*")[0], "fire": "*" in k} for k in dict.fromkeys(t)]


def mesh(p):
    """Piece to a Blender mesh with shared corners."""
    uniq, inv = np.unique(np.round(p["v"], 4), axis=0, return_inverse=True)
    f = inv.ravel()[p["f"]]
    ok = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])
    me = bpy.data.meshes.new("t")
    me.from_pydata(uniq.tolist(), [], f[ok].tolist())
    me.uv_layers.new(name="uv").data.foreach_set("uv", p["uv"][ok].reshape(-1))
    me.uv_layers.new(name="tint").data.foreach_set("uv", np.repeat(p["tint"][ok], 6))
    me.validate()
    return me


def smooth(p, level, shell=False, hard=None, fix=False, grow=.8):
    """Rounds a piece. shell: gives open armour a thick edge. grow: how much of the shrinking is made good."""
    me = mesh(p)
    bm = bmesh.new()
    bm.from_mesh(me)
    if fix:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if p["tile"] == "bone":
        bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=8)
    bmesh.ops.join_triangles(bm, faces=bm.faces, angle_face_threshold=.6, angle_shape_threshold=.7, cmp_uvs=True)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    if hard is not None:
        cr = bm.edges.layers.float.new("crease_edge")
        for e in bm.edges:
            if len(e.link_faces) == 2 and e.calc_face_angle(0) > hard:
                e[cr] = .8
    bm.to_mesh(me)
    was = [v.co.copy() for v in bm.verts]
    bm.free()
    ob = bpy.data.objects.new("t", me)
    bpy.context.collection.objects.link(ob)
    if shell:
        m = ob.modifiers.new("s", "SOLIDIFY")
        m.thickness, m.offset = .005, -1
    if level:
        m = ob.modifiers.new("d", "SUBSURF")
        m.levels = level
    bpy.context.view_layer.update()
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    out = bpy.data.meshes.new_from_object(ev)
    if level and grow:
        tree = BVHTree.FromPolygons([v.co for v in out.vertices], [list(x.vertices) for x in out.polygons])
        lost = [(a - b[0]).length for a in was for b in [tree.find_nearest(a)] if b[0]]
        d = min(float(np.mean(lost)), .004) * grow
        for v, n in zip(out.vertices, [Vector(x.vector) for x in out.vertex_normals]):
            v.co += n * d
    bpy.data.objects.remove(ob)
    out["tile"], out["fire"] = p["tile"], int(p.get("fire", False))
    return out


def raw(p, tile):
    return {**p, "tile": tile}


def close_wrist(p, at, tile):
    """Cuts a hand at the wrist and closes it with a ball, on which the forearm turns."""
    at = np.array(at)
    n = norm(at)
    me = mesh(p)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=at, plane_no=n, clear_outer=True)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.verts.index_update()
    uvl, tl = bm.loops.layers.uv["uv"], bm.loops.layers.uv["tint"]
    v = np.array([x.co for x in bm.verts])
    f = np.array([[q.index for q in x.verts] for x in bm.faces])
    uv = np.array([[tuple(q[uvl].uv) for q in x.loops] for x in bm.faces])
    ti = np.array([x.loops[0][tl].uv[0] for x in bm.faces])
    bm.free()
    return {"v": v, "f": f, "uv": uv, "tint": ti, "tile": tile}


def ball(at, r, uv, tile):
    p = S.lathe([(r * np.sin(a), -r * np.cos(a)) for a in np.linspace(0.02, np.pi - .02, 9)], 14, "steel", center=at)
    return {**p, "uv": np.broadcast_to(uv, p["uv"].shape).copy(), "tile": tile}


# --- new pieces ------------------------------------------------------------------------------------------------------
def turned(prof, mat, segs=14, axis=None, at=(0, 0, 0)):
    p = S.lathe(prof, segs, mat, smooth=50, cap=(True, True))
    if axis is not None:
        p = {**p, "v": p["v"][:, [0, 2, 1]] * [1, 1, 1], "f": p["f"][:, ::-1], "uv": p["uv"][:, ::-1]}
    return raw({**p, "v": p["v"] + at}, mat)


def wrap(y0, y1, r, mat="leather", turns=9, oval=.82):
    """Grip bound with a leather cord."""
    n = turns * 6
    a = np.linspace(0, 2 * np.pi, 14, endpoint=False)
    rows = []
    for i in range(n + 1):
        y = y0 + (y1 - y0) * i / n
        q = (i / 6 - a / (2 * np.pi)) % 1
        k = r * (1 + .06 * np.sin(np.pi * i / n)) * (.93 + .12 * np.sqrt(np.sin(np.pi * q)))
        rows.append(np.stack([k * oval * np.sin(a), np.full(14, y), k * np.cos(a)], 1))
    return raw(S.grid(rows, mat, cap=(True, True), smooth=70), mat)


def sword(length, width, guard, handle, big):
    h = handle / 2 + (.03 if big else 0)
    y0, trim = h + .02, "gold" if big else "darksteel"
    rows = []
    for t in np.r_[np.linspace(0, .86, 12), .91, .95, .98, 1.0]:
        w = width * (1 - .24 * t) * (1 if t <= .86 else (1 - ((t - .86) / .14) ** 1.35) + .004)
        k = min(w / width * 1.3, 1)
        g = .0036 * np.clip((.68 - t) / .06, 0, 1) - .0008
        half = [(0, w), (.0032 * k, .74 * w), (.0056 * k, .62 * w), (.0060 * k, .30 * w), ((.0060 - g) * k, .17 * w), ((.0060 - g) * k, -.17 * w), (.0060 * k, -.30 * w), (.0056 * k, -.62 * w), (.0032 * k, -.74 * w)]
        ring = half + [(-x, -z) for x, z in half]
        rows.append([(x, y0 + t * length, z) for x, z in ring])
    blade = raw(S.grid(rows, "steel", cap=(True, True), smooth=18), "steel")
    g = guard / 2
    # Guard: a bar that narrows and then flares, bent a little towards the blade.
    prof = [(-1, .010), (-.97, .017), (-.88, .0165), (-.75, .0115), (-.3, .013), (-.12, .018), (.12, .018), (.3, .013), (.75, .0115), (.88, .0165), (.97, .017), (1, .010)]
    a = np.linspace(0, 2 * np.pi, 12, endpoint=False)
    bar = raw(S.grid([[(r * .95 * np.sin(q), h + .010 + .018 * z * z + r * .8 * np.cos(q), z * g) for q in a] for z, r in prof], trim, cap=(True, True), smooth=50), trim)
    n = -h - .024
    ps = [blade, bar, wrap(-h + .004, h - .010, .0165, turns=8 if not big else 12),
          turned([(.0165, h - .013), (.0195, h - .010), (.0195, h - .004), (.0165, h)], trim), turned([(.0165, -h - .002), (.0195, -h + .001), (.0195, -h + .005), (.0165, -h + .008)], trim)]
    if big:  # wheel pommel
        ps += [turned([(.006, -.017), (.024, -.015), (.031, -.009), (.031, .009), (.024, .015), (.006, .017)], trim, 20, 1, (0, 0, 0))]
        ps[-1]["v"] = ps[-1]["v"][:, [2, 1, 0]] + [0, n - .006, 0]
        ps[-1]["f"], ps[-1]["uv"] = ps[-1]["f"][:, ::-1], ps[-1]["uv"][:, ::-1]
    else:
        ps += [turned([(.010, n + .022), (.014, n + .017), (.026, n + .006), (.029, n - .004), (.024, n - .015), (.012, n - .022), (.004, n - .024)][::-1], trim)]
    return ps


def shield_back(ps):
    """Planks, two battens with rivets and a leather grip on the side the player sees. Also flattens what pokes through from the front."""
    v = np.concatenate([p["v"][np.unique(p["f"])] for p in ps])
    allf, o, vs = [], 0, []
    for p in ps:
        vs.append(p["v"]); allf.append(p["f"] + o); o += len(p["v"])
    tree = BVHTree.FromPolygons(np.concatenate(vs).tolist(), np.concatenate(allf).tolist())
    x0, x1, y0, y1 = v[:, 0].min(), v[:, 0].max(), v[:, 1].min(), v[:, 1].max()
    X, Y = np.linspace(x0, x1, 61), np.linspace(y0, y1, 121)
    Z = np.array([[(lambda q: q[0].z if q[0] else np.nan)(tree.ray_cast(Vector((x, y, -1)), Vector((0, 0, 1)))) for x in X] for y in Y])
    gy, gx = np.meshgrid(Y, X, indexing="ij")
    use = ~np.isnan(Z)
    for _ in range(6):  # curved surface that ignores bosses and thorns
        A = np.stack([np.ones(use.sum()), gx[use] ** 2, gy[use] ** 2, gy[use]], 1)
        c = np.linalg.lstsq(A, Z[use], rcond=None)[0]
        res = Z - (c[0] + c[1] * gx ** 2 + c[2] * gy ** 2 + c[3] * gy)
        use = ~np.isnan(Z) & (np.abs(res) < max(.006, 1.3 * np.nanmedian(np.abs(res[use]))))
    surf = lambda x, y: c[0] + c[1] * x ** 2 + c[2] * y ** 2 + c[3] * y
    solid = ~np.isnan(Z) & (np.abs(Z - surf(gx, gy)) < .05)
    lo, hi = np.full(61, np.nan), np.full(61, np.nan)
    for i in range(61):
        k = np.flatnonzero(solid[:, i])
        if len(k) > 6:
            lo[i], hi[i] = Y[k[0]], Y[k[-1]]
    good = np.flatnonzero(~np.isnan(lo))
    lo, hi = (np.convolve(np.pad(np.interp(X, X[good], q[good]), 1, "edge"), [.25, .5, .25], "valid") for q in (lo, hi))
    a, b = X[good[0]], X[good[-1]]
    mid, half = (a + b) / 2, (b - a) / 2
    edge = lambda x: (np.interp(x, X, lo), np.interp(x, X, hi))
    k = .93
    out = []
    n = max(5, round(2 * half * k / .085))
    cuts = mid + np.linspace(-half * k, half * k, n + 1) + np.r_[0, RNG.uniform(-.008, .008, n - 1), 0]
    for i in range(n):  # planks
        xs = np.linspace(cuts[i] + .0002, cuts[i + 1] - .0002, 4)
        rows = []
        for t in np.linspace(0, 1, 9):
            front, back = [], []
            for j, x in enumerate(xs):
                e0, e1 = edge(mid + (x - mid) / k * .985)
                m = (e0 + e1) / 2
                y = m + (e0 - m) * k * (1 - 2 * t)
                z = min(surf(x, y), .02) - .012 + (.003 if j in (0, 3) else 0)
                back.append((x, y, z)); front.append((x, y, z + .010))
            rows.append(back + front[::-1])
        p = S.grid(rows, "wood", cap=(True, True), smooth=30)
        u0, _, w = atlas.RECT["wood"]
        s = RNG.uniform(0, .68)
        p["uv"][..., 0] = ((((p["uv"][..., 0] * atlas.SIZE - u0) / w) % .25) * 1.2 + s) * (w - 8) / atlas.SIZE + (u0 + 4) / atlas.SIZE
        out.append(raw(p, "wood"))
    strap = lambda pts, wide, thick, mat: raw(S.grid([[(x - s * wide * dx, y - s * wide * dy, z + d * thick) for s, d in ((-1, 0), (-.8, -1), (.8, -1), (1, 0), (.8, .4), (-.8, .4))] for (x, y, z), (dx, dy) in pts], mat, cap=(True, True), smooth=50), mat)
    for y in (-.20, .17):  # battens
        r = k * min(half - abs(mid), np.interp(y, [y0, 0, y1], [half * .55, half, half * .8])) * .93
        w = [q for q in np.linspace(-half, half, 41) if edge(q)[0] * .93 < y - .02 and y + .02 < edge(q)[1] * .93]
        r = min(.93 * max(abs(np.array(w))), half * k * .95)
        xs = np.linspace(-r, r, 9)
        out.append(strap([((x, y, surf(x, y) - .013), (0, 1)) for x in xs], .017, .006, "darksteel"))
        for x in np.linspace(-r * .9, r * .9, 5):
            p = S.lathe([(.0085, 0), (.0075, .003), (.004, .0055), (.0005, .0062)], 8, "steel", smooth=60)
            out.append(raw({**p, "v": p["v"][:, [0, 2, 1]] * [1, 1, -1] + [x, y, surf(x, y) - .019]}, "steel"))
    # Grip through the fist, which sits 9 cm behind the shield and 4 cm below its middle.
    ys = np.linspace(-.17, .09, 15)
    out.append(strap([((0, y, surf(0, y) - .014 - (.09 + surf(0, y) - .014) * np.sin(np.pi * (y + .17) / .26) ** .55), (1, 0)) for y in ys], .015, .006, "leather"))
    for p in ps:  # nothing from the front may show between the planks
        q = p["v"]
        r = np.abs(q[:, 0] - mid) < half * .86
        e0, e1 = edge(q[:, 0])
        r &= (q[:, 1] > e0 * .86) & (q[:, 1] < e1 * .86)
        p["v"] = np.c_[q[:, :2], np.where(r, np.maximum(q[:, 2], surf(q[:, 0], q[:, 1]) - .001), q[:, 2])]
    return ps, out


# --- output ----------------------------------------------------------------------------------------------------------
def bake(meshes, reach, flat=False):
    """Vertex buffers of one node, with shade and worn edges."""
    V, F, o = [], [], 0
    for me in meshes:
        V += [v.co.copy() for v in me.vertices]
        F += [[i + o for i in x.vertices] for x in me.polygons]
        o += len(me.vertices)
    tree = BVHTree.FromPolygons(V, F)
    rows = []
    for me in meshes:
        me.set_sharp_from_angle(angle=np.radians((20 if flat else 38) if me["tile"] in METAL else 55))
        n = [Vector(x.vector) for x in me.vertex_normals]
        conv, cnt = np.zeros(len(n)), np.zeros(len(n))
        for e in me.edges:
            a, b = e.vertices
            d = me.vertices[a].co - me.vertices[b].co
            if d.length > 1e-7:
                d.normalize()
                conv[a] += n[a].dot(d); conv[b] -= n[b].dot(d); cnt[a] += 1; cnt[b] += 1
        conv /= np.maximum(cnt, 1)
        ao = np.zeros(len(n))
        for i, v in enumerate(me.vertices):
            free = tot = 0.0
            for r in RAYS:
                c = r.dot(n[i])
                if c < 0:
                    r, c = -r, -c
                h = tree.ray_cast(v.co + n[i] * .0012 + r * .0008, r, reach)
                tot += c
                free += c * (1 if h[0] is None else min(h[3] / reach, 1) ** 1.0 * .8)
            ao[i] = max(free / max(tot, 1e-9), .8 if flat and me["tile"] in METAL else 0)
        me.calc_loop_triangles()
        uv, ti, cn = me.uv_layers["uv"].data, me.uv_layers["tint"].data, me.corner_normals
        fire = bool(me.get("fire", 0))
        glow = max(float(me["tile"] == "glow" or fire), float(me.get("glow", 0.0)))
        for t in me.loop_triangles:
            for l in t.loops:
                i = me.loops[l].vertex_index
                rows.append((*me.vertices[i].co, *cn[l].vector, *uv[l].uv, ti[l].uv[0], glow, 1 if fire else ao[i], 0 if fire else np.clip(conv[i] * 2.2, 0, 1), np.clip(1 - (uv[l].uv[1] * atlas.SIZE % 256 - 4) / 248, 0, 1) if fire else 0, 1))
    a = np.array(rows)
    _, first, inv = np.unique(np.round(a, 4), axis=0, return_index=True, return_inverse=True)
    return a[first], inv.ravel()


def node(w, name, at, meshes, reach, flat=False):
    a, idx = bake(meshes, reach, flat)
    at_ = {"POSITION": w.acc(a[:, :3], "VEC3", minmax=True, target=34962), "NORMAL": w.acc(a[:, 3:6], "VEC3", target=34962), "TEXCOORD_0": w.acc(a[:, 6:8], "VEC2", target=34962),
           "TEXCOORD_1": w.acc(a[:, 8:10], "VEC2", target=34962), "COLOR_0": w.acc(a[:, 10:14], "VEC4", target=34962)}
    mat = 0 if w.j.get("materials") else w.add("materials", {"name": "atlas"})
    m = w.add("meshes", {"name": name, "primitives": [{"attributes": at_, "indices": w.acc(idx, "SCALAR", "<u4", target=34963), "material": mat}]})
    w.j["scenes"][0]["nodes"].append(w.node(name=name, translation=[float(q) for q in at], mesh=m))
    return len(idx) // 3


SWORDS = {"H-W01": (.85, .055, .2, .17, False), "H-W05": (.95, .06, .24, .19, True)}


def closed(path, out, sides=12):
    """A model with the open ends of its forearms closed: a dark disc at the wrist and at the far end of every "arm_" mesh."""
    g, w = Gltf(path), GlbWriter()
    for n in g.j["nodes"]:
        if "mesh" not in n:
            continue
        pr = g.j["meshes"][n["mesh"]]["primitives"][0]
        a = {k: g.acc(i).astype(float) for k, i in pr["attributes"].items()}
        f = g.acc(pr["indices"]).ravel().astype(int)
        if n["name"].startswith("arm"):
            v = a["POSITION"]
            for z, facing in ((v[:, 2].min(), -1), (v[:, 2].max(), 1)):
                end = np.flatnonzero(np.abs(v[:, 2] - z) < .045)
                c = (v[end].max(0) + v[end].min(0)) / 2
                r = np.percentile(np.linalg.norm(v[end, :2] - c[:2], axis=1), 70)
                q = np.arange(sides) * 2 * np.pi / sides
                ring = np.c_[c[0] + np.cos(q) * r, c[1] + np.sin(q) * r, np.full(sides, z - facing * .012)]
                new = {k: np.repeat(x[end[:1]], sides + 1, 0) for k, x in a.items()}
                new["POSITION"] = np.vstack([ring, [c[0], c[1], z - facing * .012]])
                new["NORMAL"] = np.tile((0.0, 0, facing), (sides + 1, 1))
                new["COLOR_0"][:, 0] = .25
                base = len(a["POSITION"])
                tri = [(base + sides, base + i, base + (i + 1) % sides)[::facing] for i in range(sides)]
                a = {k: np.concatenate([x, new[k]]) for k, x in a.items()}
                f = np.concatenate([f, np.ravel(tri), np.ravel(tri)[::-1]])  # seen from either side
        at = {k: w.acc(x, "VEC%d" % x.shape[1], minmax=k == "POSITION", target=34962) for k, x in a.items()}
        mat = 0 if w.j.get("materials") else w.add("materials", {"name": "atlas"})
        m = w.add("meshes", {"name": n["name"], "primitives": [{"attributes": at, "indices": w.acc(f, "SCALAR", "<u4", target=34963), "material": mat}]})
        w.j["scenes"][0]["nodes"].append(w.node(name=n["name"], translation=[float(x) for x in n.get("translation", [0, 0, 0])], mesh=m))
    w.save(out)


def make(path):
    uid = os.path.basename(path)[:-4]
    meta = json.load(open(os.path.dirname(path) + "/meta.json"))["units"]
    if uid.endswith("arms") and meta.get(uid[:-5], {}).get("kit"):  # made from the kit: smooth already, and rounding would slide its picture
        closed(path, place(uid, "glb", kind="arms"))
        return print(uid, "copied, ends closed", flush=True)
    w, tris = GlbWriter(), []
    nodes = list(read(path))
    size = lambda ps: sum(len(p["f"]) for p in ps)
    if uid.endswith("arms"):
        wrist = {n[-1]: at for n, at, _ in nodes if n.startswith("arm")}
        for name, at, ps in nodes:
            level = 2 if size(ps) < 260 else 1
            if name.startswith("hand"):
                bones = all(p["tile"] == "bone" for p in ps)
                q = [close_wrist(p, wrist[name[-1]], p["tile"]) for p in ps]
                q = [p for p in q if len(p["f"])]
                main = max(q, key=lambda p: len(p["f"]))
                d = np.linalg.norm(main["v"][main["f"]].mean(1) - wrist[name[-1]], axis=1)
                q = [smooth(p, level) for p in q]
                q.append(smooth(ball(np.array(wrist[name[-1]]) * .97, .020 if bones else .031, main["uv"][d.argmin()].mean(0), main["tile"]), 0))
            else:
                q = [smooth(p, 2 if len(p["f"]) < 260 else 1, shell=p["tile"] not in ("skin", "bone")) for p in ps]
            tris.append(node(w, name, at, q, .05))
    else:
        name, at, ps = nodes[0]
        extra = []
        if uid in SWORDS:
            extra, ps = sword(*SWORDS[uid]), []
        elif uid[-1] in "67":
            ps, extra = shield_back(ps)
        elif uid[-1] in "15" and uid[0] != "X":
            extra = [wrap(-.085, .085, .0195, turns=9)]
        elif uid[-1] == "2":
            extra = [wrap(-.13, .13, .021, turns=14, oval=1.0)]
        elif uid.endswith("03"):  # the string is drawn by the game, because it bends
            s = [p for p in ps if p["tile"] == "white"][0]
            v = s["v"][np.unique(s["f"])]
            ps = [p for p in ps if p is not s and p["tile"] != "leather"]
            extra = [wrap(-.075, .075, .025 if uid[0] == "H" else .031, turns=8, oval=1.0)]
            for n, i in (("string_top", v[:, 1].argmax()), ("string_bottom", v[:, 1].argmin())):
                w.j["scenes"][0]["nodes"].append(w.node(name=n, translation=[float(q) for q in v[i]]))
        level = 0 if uid == "X-W01" else 1 if size(ps) > 400 else 2
        q = [smooth(p, 0 if p["tile"] == "glow" or p["fire"] else level, hard=.45 if p["tile"] in METAL | {"white", "cloth", "quarter"} else .95, grow=.8) for p in ps]
        q += [smooth(p, 0, fix=True) for p in extra]
        tris.append(node(w, name, at, q, .10, uid[-1] in "1235"))
    w.save(place(uid, "glb", kind="arms"))
    print(uid, tris, flush=True)


for f in sorted(glob.glob(ASSETS + "/*/units/*.glb")):
    i = os.path.basename(f)[:-4]
    if (i.endswith("-arms") or i[1:3] == "-W" and i[3:] not in FROM_KIT) and i != "N-U01b-arms" and (not ONLY or i in ONLY):
        make(f)
