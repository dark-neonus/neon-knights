"""Turns normals that point into a model out again: mend_normals.py <unit.glb>. Only the normals of vertices whose triangles are lit from
the wrong side are written, in place: the vertices, their order and the baked maps stay. Needed for the head of N-U12 after a rebuild."""
import json, struct, sys
import numpy as np

path = sys.argv[1]
raw = bytearray(open(path, "rb").read())
n = struct.unpack("<I", raw[12:16])[0]
doc = json.loads(raw[20:20 + n])
base = 28 + n
KIND = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}
WIDE = {"SCALAR": 1, "VEC3": 3}


def view(i):
    a = doc["accessors"][i]
    v = doc["bufferViews"][a["bufferView"]]
    t, w = np.dtype(KIND[a["componentType"]]), WIDE[a["type"]]
    at = base + v.get("byteOffset", 0) + a.get("byteOffset", 0)
    return np.ndarray((a["count"], w), t, raw, at, (v.get("byteStride", t.itemsize * w), t.itemsize))


for mesh in doc["meshes"]:
    for part in mesh["primitives"]:
        pos, nor = view(part["attributes"]["POSITION"]).astype(float), view(part["attributes"]["NORMAL"])
        flat = view(part["indices"])
        index = np.ndarray((len(flat) // 3, 3), flat.dtype, raw, flat.__array_interface__["data"][0] - np.frombuffer(raw, np.uint8).__array_interface__["data"][0])
        tri = index.astype(int)
        t = pos[tri]
        face = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])  # its length is the area, so large triangles count more
        unit = face / (np.linalg.norm(face, axis=1, keepdims=True) + 1e-12)
        wrong = (unit[:, None] * nor[tri]).sum(-1) < 0  # each corner of each triangle
        bad = np.unique(tri[wrong])
        if not len(bad):
            continue
        _, spot = np.unique(pos.round(5), axis=0, return_inverse=True)
        spot = spot.ravel()
        own = np.zeros_like(pos)
        for k in range(3):
            np.add.at(own, tri[:, k], face)
        near = [[] for _ in range(spot.max() + 1)]
        for f, c in enumerate(spot[tri]):
            for s in set(c):
                near[s].append(f)
        for v in bad:
            o = own[v] / (np.linalg.norm(own[v]) + 1e-12)
            fs = [f for f in near[spot[v]] if unit[f] @ o > .5]  # smooth with its neighbours, but not round a sharp edge
            s = face[fs].sum(0) if fs else o
            nor[v] = s / (np.linalg.norm(s) + 1e-12)
        # a triangle turned over as a whole among right ones: turn it back, with the light of those round it
        mid, turned = t.mean(1), 0
        for f in np.unique(np.nonzero(np.isin(tri, bad))[0]):
            d = np.linalg.norm(mid - mid[f], axis=1)
            by = (d < .022) & (d > 0)
            if by.sum() < 6:
                continue
            m = face[by].sum(0)
            if np.linalg.norm(m) < .75 * np.linalg.norm(face[by], axis=1).sum():
                continue  # hair, thorns, edges: no common side
            m /= np.linalg.norm(m)
            if unit[f] @ m < 0:
                index[f] = index[f][::-1].copy()
                unit[f] *= -1
                nor[tri[f]] = m
                turned += 1
        tri = index.astype(int)
        print(mesh["name"], turned, "triangles turned,", len(bad), "normals mended;", int(((unit[:, None] * nor[tri]).sum(-1) < 0).sum()), "corners still against")
open(path, "wb").write(raw)
