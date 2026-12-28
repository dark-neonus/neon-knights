"""Baked surface of the soldiers on the kit ("worked material", the player's choice): woven cloth, hammered metal, grain, pores.
A step after the units are built; run again for every unit that was rebuilt (until then it shows plain):
scripts/unit_maps.sh [race] [ids]
For <X>-<id>.glb it adds a further UV to LOD0 and LOD1 (TEXCOORD_3, CUSTOM1.zw in the game) and writes <X>-<id>-maps.png:
R how open, G relief, B colour factor / 2, A roughness (soldier.gdshader). Ghosts and the great beasts have none."""
import importlib, os, subprocess, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
import beast_maps as bm
from beast_maps import noise, crease

SIZE, RELIEF = 512, .024  # pixels; metres that the whole range of G stands for (soldier.gdshader `relief`)
bm.SIZE, bm.THREADS = SIZE, 2
FAR = .5  # LOD1 takes this share of LOD0's picture density
KINDS = (("patch", ("sun_s", "star_s")),  # emblems on a square of steel that lies on a plate
         ("skin", ("skin", "face", "corpse", "pale", "gore")), ("fur", ("fur", "pelt", "bearhead", "lionhead", "hair", "feather", "straw", "horse")),
         ("bone", ("bone", "ivory", "skull", "deer")), ("leather", ("leather", "hide")), ("mail", ("mail",)),
         ("wood", ("wood", "timber", "trunk", "birch", "muzzle", "leafshield", "shield", "coffin", "greygreen")),
         ("metal", ("gold", "steel", "iron", "silver", "bronze", "plate", "dark", "scale")), ("leaf", ("moss", "crown", "leaf", "autumn", "tree")),
         ("stone", ("stone", "cross_st")))  # anything else is cloth: dyes, bands and emblems
ROUGH = {"skin": .85, "fur": .93, "bone": .80, "leather": .76, "mail": .70, "wood": .84, "metal": .68, "patch": .68, "leaf": .90, "stone": .92, "cloth": .94}


def kind_of(cell):
    return next((k for k, keys in KINDS if any(q in cell for q in keys)), "cloth")


def s(p, f, seed=0):
    return noise(p * f, seed) - .5


def spots(p, f, share, seed, sharp=7):
    """Round patches, 0..1, over about `share` of the surface."""
    return np.clip((noise(p * f, seed) - (1 - share)) * sharp, 0, 1)


def surface(kind, p, dv, dc):
    """Height (m) and colour factor at places p; dv, dc: metres to the nearest outer edge and inner fold."""
    if kind == "patch":  # no light rim and a little darker, so that the square does not stand out
        h, c = surface("metal", p, dv + 9, dc)
        return h, c * .84
    c = (1 + .10 * np.exp(-(dv / .012) ** 2) - .18 * np.exp(-(dc / .022) ** 2)) * (1 + .16 * s(p, 4.5, 19))
    p = p * .62  # threads, facets and grain large enough to be seen from a few steps
    x, y, z = p.T
    if kind == "cloth":
        # No regular threads: at this picture size a weave breaks into stripes on slanting cloth (seen by the player). Soft uneven wool instead.
        nap, slub = s(p, 75, 2), s(p, 26, 1)
        h, c = .0012 * nap + .0010 * slub, c * (1 + .09 * nap + .11 * slub + .10 * s(p, 7, 14))
    elif kind == "metal":  # hammered: shallow round facets
        d = np.abs(s(p, 27, 3))
        h, c = .0085 * np.minimum(d, .25), c * (1 + .55 * (np.minimum(d, .25) - .1) + .08 * s(p, 9, 4))
    elif kind == "mail":
        row = y / .030
        a = (x + z) / .030 + .5 * np.floor(row)
        ring = np.clip(1 - 2.2 * np.hypot(a - np.round(a), row - np.round(row)), 0, 1)
        h, c = .006 * ring, c * (.78 + .55 * ring)
    elif kind == "leather":
        g = crease(s(p, 40, 5), .10)
        h, c = -.0035 * g + .002 * s(p, 22, 6), c * (1 - .22 * g + .18 * s(p, 18, 7))
    elif kind == "wood":
        q = p * (48, 5, 48)
        g = crease(noise(q, 8) - .5, .09)
        h, c = -.0045 * g, c * (1 - .28 * g + .22 * (noise(q * .5, 9) - .5))
    elif kind == "bone":
        pore = spots(p, 70, .24, 10)
        h, c = -.0035 * pore + .002 * s(p, 20, 11), c * (1 - .28 * pore + .12 * s(p, 14, 12))
    elif kind == "fur":
        q = p * (60, 16, 60)
        h, c = .008 * (noise(q, 13) - .5), c * (1 + .45 * (noise(q, 13) - .5))
    else:  # skin, leaf, stone
        h, c = .004 * s(p, 30, 14), c * (1 + .14 * s(p, 35, 15))
    return h * 2.0, 1 + (c - 1) * 2.0


def edges(v, f):
    """Which of each face's three sides (opposite corner 0, 1, 2) is an outer edge, an inner fold, an open border."""
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    side = {}
    for i, t in enumerate(f):
        for k in range(3):
            a, b = t[(k + 1) % 3], t[(k + 2) % 3]
            side.setdefault((min(a, b), max(a, b)), []).append((i, k))
    out, fold = (np.zeros((len(f), 3), bool) for _ in range(2))
    for at in side.values():
        i, k = at[0]
        if len(at) == 1:
            out[i, k] = True
            continue
        j = at[1][0]
        if n[i] @ n[j] < .86:  # more than 30 degrees
            (fold if n[i] @ (v[f[j, at[1][1]]] - v[f[i, 0]]) > 0 else out)[[i, j], [k, at[1][1]]] = True
    return out, fold


def to_sides(tri, w, mask):
    """Metres from the spots with weights w to the nearest marked side of the triangle."""
    d = np.full(len(w), 9.0)
    area = np.linalg.norm(np.cross(tri[1] - tri[0], tri[2] - tri[0]))
    for k in range(3):
        if mask[k]:
            d = np.minimum(d, np.clip(w[:, k], 0, 1) * area / max(np.linalg.norm(tri[(k + 1) % 3] - tri[(k + 2) % 3]), 1e-9))
    return d


def main(race, uid):
    import bpy  # noqa: F401
    t0 = time.time()
    letter = race[0].upper()
    path = f"{ROOT}/game/assets/{race}/units/{letter}-{uid}"
    j, get = bm.read_glb(path + ".glb")
    arrays = [get(i) for i in range(len(j["accessors"]))]
    prims = [next(m for m in j["meshes"] if m["name"] == f"LOD{k}")["primitives"][0] for k in (0, 1)]
    parts = []
    for prim in prims:
        at = prim["attributes"]
        idx = arrays[prim["indices"]].reshape(-1, 3).astype(int)
        at.pop("TEXCOORD_3", None)  # run again over its own work
        parts.append((idx, {k: arrays[i] for k, i in at.items()}))

    # both levels as one set of faces; LOD1 stands aside so that neither shades the other
    pos = np.concatenate([vert["POSITION"].astype(float)[idx] + (k * 20, 0, 0) for k, (idx, vert) in enumerate(parts)])  # (faces, 3, 3)
    n0 = len(parts[0][0])
    flat = pos.reshape(-1, 3)
    _, first, weld = np.unique(np.round(flat, 4), axis=0, return_index=True, return_inverse=True)
    v, f = flat[first], weld.ravel().reshape(-1, 3)
    good = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])
    _, one, twin = np.unique(np.sort(f, 1), axis=0, return_index=True, return_inverse=True)
    twin = one[twin.ravel()]  # the face that stands for this one (back sides lie on their fronts)
    good &= twin == np.arange(len(f))
    small = v.copy()
    far = small[:, 0] > 10
    small[far] = (small[far] - (20, 0, 0)) * FAR + (20, 0, 0)
    uv = np.full((len(f), 3, 2), .002)
    uv[good] = bm.unwrap(small, f[good])
    for i in np.flatnonzero(~good):  # a back side takes its front's place in the picture
        t = twin[i]
        if good[t] and set(f[i]) == set(f[t]):
            uv[i] = uv[t][[list(f[t]).index(c) for c in f[i]]]
    nor = np.concatenate([vert["NORMAL"][idx] for idx, vert in parts])
    wide, fine = bm.occlusion(v, f[good], uv[good], nor[good], (.30, .05))

    layout = importlib.import_module(f"kit.{race}_names").LAYOUT
    c0 = np.concatenate([vert["TEXCOORD_0"][idx].mean(1) for idx, vert in parts])
    px, py = c0[:, 0] * layout.size[0], (c0[:, 1] - 1) / 2 * layout.size[1]
    cells = np.full(len(f), "cloth", object)
    for name, (rx, ry, rw, rh) in layout.rect.items():
        cells[(c0[:, 1] > 1) & (px >= rx) & (px < rx + rw) & (py >= ry) & (py < ry + rh)] = name
    kinds = np.array([kind_of(c) for c in cells], object)
    beast = {"elfU20": "fur", "necropolisU20": "leather"}.get(race + uid[:3])  # the wolf and the small spider wear no cloth
    if beast:
        kinds[kinds == "cloth"] = beast
    print("cells", race, {c: kind_of(c) for c in sorted(set(cells[:n0]))}, flush=True)

    outer, fold = edges(v, f)
    where = {}
    for i, spot, w in bm.raster(uv):
        if good[i]:
            tri = v[f[i]]
            p = w @ tri - (20 if i >= n0 else 0, 0, 0)
            where.setdefault(kinds[i], []).append((spot, p, to_sides(tri, w, outer[i]), to_sides(tri, w, fold[i])))
    where = {k: [np.concatenate(q) for q in zip(*l)] for k, l in where.items()}
    high, tone, rough = np.zeros(SIZE * SIZE), np.ones(SIZE * SIZE), np.full(SIZE * SIZE, .85)
    done = np.zeros(SIZE * SIZE, bool)
    for kind, (spot, p, dv, dc) in where.items():
        h, c = surface(kind, p, dv, dc)
        high[spot], tone[spot], rough[spot], done[spot] = h, c, ROUGH[kind], True
    a_o = ((.42 + .58 * np.clip(wide, 0, 1) ** 1.2) * (.55 + .45 * np.clip(fine, 0, 1))).ravel()
    for _ in range(4):  # grow the islands so that no seam shows
        for shift, axis in ((1, 0), (-1, 0), (1, 1), (-1, 1)):
            d2 = done.reshape(SIZE, SIZE)
            take = (~d2 & np.roll(d2, shift, axis)).ravel()
            for a in (high, tone, rough, a_o):
                a[take] = np.roll(a.reshape(SIZE, SIZE), shift, axis).ravel()[take]
            done |= take
    img = np.stack([a_o, np.clip(.5 + high / RELIEF, 0, 1), np.clip(tone / 2, 0, 1), rough], -1).reshape(SIZE, SIZE, 4)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{SIZE}x{SIZE}", "-i", "-", path + "-maps.png"],
                   input=(img * 255 + .5).astype("u1").tobytes(), check=True)
    if not os.path.exists(path + "-maps.png.import"):  # small on the card (BC7), alpha is roughness and stays as it is
        open(path + "-maps.png.import", "w").write('[remap]\n\nimporter="texture"\ntype="CompressedTexture2D"\n\n[params]\n\ncompress/mode=2\ncompress/high_quality=true\nmipmaps/generate=true\nprocess/fix_alpha_border=false\ndetect_3d/compress_to=0\n')

    # both meshes again with their corners split where the new UV has a seam: TEXCOORD_2 stays the place on kit_shade, TEXCOORD_3 is ours
    gl = np.c_[uv.reshape(-1, 2)[:, 0], 1 - uv.reshape(-1, 2)[:, 1]].reshape(-1, 3, 2)
    start = 0
    for prim, (idx, vert) in zip(prims, parts):
        at = prim["attributes"]
        mine = gl[start:start + len(idx)].reshape(-1, 2)
        start += len(idx)
        key = [vert[k][idx.ravel()].reshape(len(mine), -1).astype("f8") for k in sorted(vert)]
        _, first, inv = np.unique(np.c_[tuple(key) + (np.round(mine, 5),)], axis=0, return_index=True, return_inverse=True)

        def add(a):
            arrays.append(a)
            j["accessors"].append({"componentType": 5126, "type": "VEC2"})
            return len(arrays) - 1
        for k, i in list(at.items()):
            j["accessors"].append(dict(j["accessors"][i]))
            arrays.append(vert[k][idx.ravel()[first]])
            at[k] = len(arrays) - 1
        if "TEXCOORD_2" not in at:
            at["TEXCOORD_2"] = add(np.zeros((len(first), 2), "f4"))
        at["TEXCOORD_3"] = add(mine[first].astype("f4"))
        low, top = arrays[at["POSITION"]].min(0), arrays[at["POSITION"]].max(0)
        j["accessors"][at["POSITION"]].update(min=low.tolist(), max=top.tolist())
        j["accessors"].append({"componentType": 5125, "type": "SCALAR"})
        arrays.append(inv.reshape(-1, 1))
        prim["indices"] = len(arrays) - 1
    moves = [x for an in j.get("animations", []) for x in an["samplers"]]
    used = sorted({i for m in j["meshes"] for p in m["primitives"] for i in [*p["attributes"].values(), p["indices"]]} | {sk["inverseBindMatrices"] for sk in j.get("skins", [])}
                  | {x[k] for x in moves for k in ("input", "output")})
    new = {old: n for n, old in enumerate(used)}
    j["accessors"] = [j["accessors"][i] for i in used]
    for m in j["meshes"]:
        for p in m["primitives"]:
            p["attributes"] = {k: new[i] for k, i in p["attributes"].items()}
            p["indices"] = new[p["indices"]]
    for sk in j.get("skins", []):
        sk["inverseBindMatrices"] = new[sk["inverseBindMatrices"]]
    for x in moves:
        x.update(input=new[x["input"]], output=new[x["output"]])
    bm.write_glb(path + ".glb", j, [arrays[i] for i in used])
    print("total", race, uid, f"{time.time() - t0:.1f} s", flush=True)


main(*sys.argv[sys.argv.index("--") + 1:])
