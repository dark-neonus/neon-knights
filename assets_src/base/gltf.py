"""Small glTF reader and GLB writer built on numpy."""
import json, os, struct, urllib.parse
import numpy as np

TYPES = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


class Gltf:
    def __init__(self, path):
        raw = open(path, "rb").read()
        if raw[:4] == b"glTF":
            n = struct.unpack("<I", raw[12:16])[0]
            self.j = json.loads(raw[20:20 + n])
            self.buf = [raw[28 + n:]]
        else:
            self.j = json.loads(raw)
            d = os.path.dirname(path)
            self.buf = [open(os.path.join(d, urllib.parse.unquote(b["uri"])), "rb").read() for b in self.j["buffers"]]
        self.names = [n.get("name", "") for n in self.j["nodes"]]
        self.parent = {c: i for i, n in enumerate(self.j["nodes"]) for c in n.get("children", [])}

    def acc(self, i):
        a = self.j["accessors"][i]
        bv = self.j["bufferViews"][a["bufferView"]]
        t, w = np.dtype(TYPES[a["componentType"]]), WIDTH[a["type"]]
        off = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        stride = bv.get("byteStride", t.itemsize * w)
        raw = np.frombuffer(self.buf[bv["buffer"]], "u1", stride * (a["count"] - 1) + t.itemsize * w, off)
        rows = np.lib.stride_tricks.as_strided(raw, (a["count"], t.itemsize * w), (stride, 1))
        v = np.ascontiguousarray(rows).view(t).reshape(a["count"], w)
        if a.get("normalized"):
            v = v / np.iinfo(t).max
        return v

    def bind(self):
        """Bone name -> bind matrix (model space)."""
        s = self.j["skins"][0]
        m = self.acc(s["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1).astype(float)
        return {self.names[n]: np.linalg.inv(m[i]) for i, n in enumerate(s["joints"])}

    def prims(self):
        joints = [self.names[n] for n in self.j["skins"][0]["joints"]] if self.j.get("skins") else []
        for node in self.j["nodes"]:
            if "mesh" not in node:
                continue
            m = self.j["meshes"][node["mesh"]]
            for p in m["primitives"]:
                a = p["attributes"]
                out = {"name": m["name"], "v": self.acc(a["POSITION"]).astype(float), "uv": self.acc(a["TEXCOORD_0"]).astype(float),
                       "f": self.acc(p["indices"]).reshape(-1, 3).astype(int), "mat": self.j["materials"][p["material"]].get("name", "")}
                if "JOINTS_0" in a:
                    out["j"], out["w"], out["joints"] = self.acc(a["JOINTS_0"]), self.acc(a["WEIGHTS_0"]).astype(float), joints
                yield out

    def rest_trs(self, i):
        n = self.j["nodes"][i]
        return (np.array(n.get("translation", [0, 0, 0]), float), np.array(n.get("rotation", [0, 0, 0, 1]), float), np.array(n.get("scale", [1, 1, 1]), float))

    def sample(self, name, fps=30):
        """Returns {bone name: (T[f,3], R[f,4])} and the frame count."""
        an = next(a for a in self.j["animations"] if a["name"] == name)
        end = max(self.acc(s["input"])[-1, 0] for s in an["samplers"])
        n = max(int(round(end * fps)) + 1, 2)
        ts = np.arange(n) / fps
        out = {}
        for i, nm in enumerate(self.names):
            t, r, _ = self.rest_trs(i)
            out[nm] = [np.repeat(t[None], n, 0), np.repeat(r[None], n, 0)]
        for c in an["channels"]:
            path = c["target"]["path"]
            if path not in ("translation", "rotation"):
                continue
            s = an["samplers"][c["sampler"]]
            x, y = self.acc(s["input"])[:, 0].astype(float), self.acc(s["output"]).astype(float)
            if s.get("interpolation") == "CUBICSPLINE":
                y = y[1::3]
            if path == "rotation":
                for k in range(1, len(y)):
                    if y[k] @ y[k - 1] < 0:
                        y[k] = -y[k]
            v = np.stack([np.interp(ts, x, y[:, k]) for k in range(y.shape[1])], 1)
            if path == "rotation":
                v /= np.linalg.norm(v, axis=1, keepdims=True)
            out[self.names[c["target"]["node"]]][0 if path == "translation" else 1] = v
        return out, n


def quat_mat(q):
    x, y, z, w = np.moveaxis(np.asarray(q, float), -1, 0)
    m = np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z),
                  2 * (y * z - x * w), 2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1)
    return m.reshape(*m.shape[:-1], 3, 3)


def mat_quat(m):
    out = []
    for a in np.asarray(m).reshape(-1, 3, 3):
        k = np.array([[a[0, 0] - a[1, 1] - a[2, 2], 0, 0, 0], [a[0, 1] + a[1, 0], a[1, 1] - a[0, 0] - a[2, 2], 0, 0],
                      [a[0, 2] + a[2, 0], a[1, 2] + a[2, 1], a[2, 2] - a[0, 0] - a[1, 1], 0],
                      [a[2, 1] - a[1, 2], a[0, 2] - a[2, 0], a[1, 0] - a[0, 1], np.trace(a)]]) / 3
        q = np.linalg.eigh(k)[1][:, -1]
        out.append(q if q[3] >= 0 else -q)
    return np.array(out)


class GlbWriter:
    def __init__(self):
        self.bin = bytearray()
        self.j = {"asset": {"version": "2.0", "generator": "neon-knights"}, "scene": 0, "scenes": [{"nodes": []}], "nodes": [],
                  "bufferViews": [], "accessors": [], "buffers": [{}]}

    def acc(self, v, kind, dtype="<f4", minmax=False, target=None):
        v = np.ascontiguousarray(np.asarray(v), dtype=dtype)
        while len(self.bin) % 4:
            self.bin.append(0)
        bv = {"buffer": 0, "byteOffset": len(self.bin), "byteLength": v.nbytes}
        if target:
            bv["target"] = target
        self.bin += v.tobytes()
        self.j["bufferViews"].append(bv)
        a = {"bufferView": len(self.j["bufferViews"]) - 1, "componentType": {"<f4": 5126, "u1": 5121, "<u2": 5123, "<u4": 5125}[dtype],
             "count": len(v), "type": kind}
        if minmax:
            r = v.reshape(len(v), -1)
            a["min"], a["max"] = r.min(0).tolist(), r.max(0).tolist()
        self.j["accessors"].append(a)
        return len(self.j["accessors"]) - 1

    def node(self, **k):
        self.j["nodes"].append(k)
        return len(self.j["nodes"]) - 1

    def add(self, key, v):
        self.j.setdefault(key, []).append(v)
        return len(self.j[key]) - 1

    def save(self, path):
        while len(self.bin) % 4:
            self.bin.append(0)
        self.j["buffers"][0]["byteLength"] = len(self.bin)
        js = json.dumps(self.j, separators=(",", ":")).encode()
        js += b" " * (-len(js) % 4)
        with open(path, "wb") as f:
            f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(js) + len(self.bin)) + struct.pack("<I4s", len(js), b"JSON") + js
                    + struct.pack("<I4s", len(self.bin), b"BIN\0") + self.bin)
