"""The right hands that throw fire, able to open: <L>-U09-palm.glb and <L>-U12-palm.glb in arms/, made from the finished fists of first_person.py.
Two shapes besides the fist, half open and open; the claws of Dracula are set anew on his finger tips. Run: python3 assets_src/units/open_hand.py (last step of scripts/first_person.sh)."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "base"))
import atlas
from gltf import GlbWriter, Gltf, mat_quat, quat_mat
from places import place
from rig import Rig, norm, rot

RIG = Rig()
FINGERS = ("thumb", "index", "middle", "ring", "pinky")
G = RIG.grip_matrix("r")
GI = np.linalg.inv(G)
JOINTS = [f"{f}_0{k}_r" for f in FINGERS for k in (1, 2, 3)]
apply = lambda m, v: np.einsum("vij,vj->vi", m, np.c_[v, np.ones(len(v))])[:, :3]


def part_way(m, k):
    """A share of the way from the fist (k 0) to the flat hand (k 1), turning about the joints."""
    q = mat_quat(m[None, :3, :3])[0] if m[:3, :3].ndim == 2 else m
    q = q if q[3] >= 0 else -q
    a = 2 * np.arccos(np.clip(q[3], -1, 1))
    return (rot(q[:3], a * (1 - k)) if a > 1e-5 else np.eye(3)), a


def hand_at(k):
    """Joint -> matrix from the flat hand to the pose. Built from the knuckles outwards, so no finger changes its length."""
    out = {}
    for f in FINGERS:
        up_old, up_new = np.eye(4), np.eye(4)
        for j in (1, 2, 3):
            b = f"{f}_0{j}_r"
            home = RIG.bind[b][:3, 3]
            own = np.linalg.inv(up_old) @ RIG.fingers[b]
            r, _ = part_way(own, k)
            m = np.eye(4)
            m[:3, :3] = r
            m[:3, 3] = home - r @ home
            up_old, up_new = RIG.fingers[b], up_new @ m
            out[b] = up_new
    return out


# Skin of the bare body: fist and flat, with the joints each point follows.
flat, share, faces, count = [], [], [], 0
for p in RIG.base.prims():
    w = np.zeros((len(p["v"]), len(JOINTS) + 1))
    for c in range(p["j"].shape[1]):
        b = np.array([JOINTS.index(n) if n in JOINTS else len(JOINTS) if n == "hand_r" else -1 for n in p["joints"]])[p["j"][:, c]]
        ok = b >= 0
        w[np.arange(len(b))[ok], b[ok]] += p["w"][ok, c]
    ok = w.sum(1) > .9
    flat.append(p["v"][ok]); share.append(w[ok] / w[ok].sum(1, keepdims=True))
    faces.append((np.cumsum(ok) - 1)[p["f"][ok[p["f"]].all(1)]] + count)
    count += ok.sum()
flat, share, faces = np.concatenate(flat), np.concatenate(share), np.concatenate(faces)
pose = lambda h: np.stack([h[b] for b in JOINTS] + [np.eye(4)])
SHUT, HALF, OPEN = pose(RIG.fingers), pose(hand_at(.5)), pose(hand_at(.86))
group = np.c_[share.reshape(len(share), -1)[:, :15].reshape(-1, 5, 3).sum(2), share[:, 15]].argmax(1)


def skin(h):
    """Places and turns of the skin in a pose."""
    m = np.einsum("vk,kij->vij", share, h)
    u, _, t = np.linalg.svd(m[:, :3, :3])
    u[:, :, 2] *= np.linalg.det(u @ t)[:, None]
    return apply(m, flat), u @ t


fist, turned = skin(SHUT)


def spike(a, b, r, sides=6):
    """A claw with a little bend, as corners and faces."""
    z = norm(b - a)
    x = norm(np.cross(z, [0, 0, 1.]))
    y = np.cross(z, x)
    v = [a + (b - a) * h + (np.cos(t) * x + np.sin(t) * y) * r * s + np.array([0, -.006 * h * h, 0]) for h, s in ((0, .8), (.25, 1), (.6, .68), (1, .03)) for t in np.arange(sides) * 2 * np.pi / sides]
    f = [q for k in range(3) for i in range(sides) for a_, b_ in [(k * sides + i, k * sides + (i + 1) % sides)] for q in ((a_, b_, b_ + sides), (a_, b_ + sides, a_ + sides))]
    return np.array(v), np.array(f)


def normals(v, f):
    """Smooth ones; corners in the same place share theirs."""
    _, inv = np.unique(np.round(v, 5), axis=0, return_inverse=True)
    n = np.zeros((inv.max() + 1, 3))
    face = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for k in range(3):
        np.add.at(n, inv.ravel()[f[:, k]], face)
    n = n[inv.ravel()]
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


around = normals(fist, faces)


def make(uid):
    g = Gltf(place(uid + "-arms", "glb", kind="arms"))
    node = next(n for n in g.j["nodes"] if n["name"] == "hand_r")
    pr = g.j["meshes"][node["mesh"]]["primitives"][0]
    a = {k: g.acc(i).astype(float) for k, i in pr["attributes"].items()}
    f = g.acc(pr["indices"]).reshape(-1, 3).astype(int)
    x, y, s = atlas.RECT["black"]
    px = a["TEXCOORD_0"][f].mean(1) * atlas.SIZE
    claw = ((px >= [x, y]) & (px < [x + s, y + s])).all(1) if uid == "N-U12" else np.zeros(len(f), bool)
    f = f[~claw]
    keep, f = np.unique(f, return_inverse=True)
    f = f.reshape(-1, 3)
    a = {k: v[keep] for k, v in a.items()}
    v = apply(np.repeat(G[None], len(keep), 0), a["POSITION"])
    # The nearest points of the bare skin that look the same way, of one finger only, carry this one along.
    out_ = a["NORMAL"] @ G[:3, :3].T
    near, q = np.zeros((len(v), 4), int), np.zeros((len(v), 4))
    far = lambda i: np.linalg.norm(v[i:i + 512, None] - fist[None], axis=2) + .02 * (1 - out_[i:i + 512] @ around.T)
    mine = group[np.concatenate([far(i).argmin(1) for i in range(0, len(v), 512)])]
    # Where fingers touch, some points take the neighbour's: they follow the majority around them on the skin.
    _, one = np.unique(np.round(v, 5), axis=0, return_inverse=True)
    one = one.ravel()
    edges = np.concatenate([one[f[:, [0, 1]]], one[f[:, [1, 2]]], one[f[:, [2, 0]]]])
    label = np.zeros(one.max() + 1, int)
    label[one] = mine
    for _ in range(14):
        n = np.eye(6)[label] * 1.5
        np.add.at(n, edges[:, 0], np.eye(6)[label[edges[:, 1]]])
        np.add.at(n, edges[:, 1], np.eye(6)[label[edges[:, 0]]])
        label = n.argmax(1)
    mine = label[one]
    for i in range(0, len(v), 512):
        d = np.where(group[None] == mine[i:i + 512, None], far(i), 9)
        near[i:i + 512] = np.argsort(d, 1)[:, :4]
        q[i:i + 512] = 1 / (np.take_along_axis(d, near[i:i + 512], 1) + 1e-3)
    q /= q.sum(1, keepdims=True)
    local = np.einsum("vnji,vnj->vni", turned[near], v[:, None] - fist[near])

    def place_in(h):
        p, r = skin(h)
        return np.einsum("vn,vni->vi", q, p[near] + np.einsum("vnij,vnj->vni", r[near], local))

    extra = []
    flat_now = place_in(OPEN)
    long = lambda p: np.linalg.norm(p[f] - p[np.roll(f, 1, 1)], axis=2).max(1)
    f = f[~((long(flat_now) > .012) & (long(flat_now) > 2.5 * long(v)))]  # skin that spans two fingers
    if claw.any():
        for n, name in enumerate(FINGERS):
            k = n * 3 + 2
            d = norm(RIG.bind[f"{name}_03_r"][:3, 3] - RIG.bind[f"{name}_02_r"][:3, 3])
            at = RIG.bind[f"{name}_03_r"][:3, 3]
            own = share[:, k] > .7
            tip = at + d * ((flat[own] - at) @ d).max()
            c, t = spike(tip - d * .013 + [0, .002, 0], tip + d * .034, .0068)
            o, m = len(v) + sum(len(e[0]) for e in extra), len(c)
            extra.append((c, k))
            f = np.r_[f, t + o]
            a["TEXCOORD_0"] = np.r_[a["TEXCOORD_0"], np.tile((np.array([x, y]) + s * .5) / atlas.SIZE, (m, 1))]
            a["TEXCOORD_1"] = np.r_[a["TEXCOORD_1"], np.zeros((m, 2))]
            a["COLOR_0"] = np.r_[a["COLOR_0"], np.tile([1, .3, 0, 1], (m, 1))]
    shapes = []
    for h in (SHUT, HALF, OPEN):
        p = np.concatenate([place_in(h)] + [apply(np.repeat(h[k][None], len(c), 0), c) for c, k in extra])
        p = apply(np.repeat(GI[None], len(p), 0), p)
        shapes.append((p, normals(p, f)))
    if not extra:
        shapes[0] = (a["POSITION"], a["NORMAL"])
    out = GlbWriter()
    vec = lambda q, **k: out.acc(q, "VEC3", target=34962, **k)
    at = {"POSITION": vec(shapes[0][0], minmax=True), "NORMAL": vec(shapes[0][1]), "TEXCOORD_0": out.acc(a["TEXCOORD_0"], "VEC2", target=34962), "TEXCOORD_1": out.acc(a["TEXCOORD_1"], "VEC2", target=34962), "COLOR_0": out.acc(a["COLOR_0"], "VEC4", target=34962)}
    more = [{"POSITION": vec(q - shapes[0][0], minmax=True), "NORMAL": vec(n - shapes[0][1])} for q, n in shapes[1:]]
    m = out.add("meshes", {"name": "hand_r", "extras": {"targetNames": ["half", "open"]}, "weights": [0, 0], "primitives": [{"attributes": at, "targets": more, "indices": out.acc(f.reshape(-1), "SCALAR", "<u4", target=34963), "material": out.add("materials", {"name": "atlas"})}]})
    out.j["scenes"][0]["nodes"].append(out.node(name="hand_r", mesh=m))
    out.save(place(uid + "-palm", "glb", kind="arms"))
    print(uid, len(f), "triangles;", "open hand", shapes[2][0].min(0).round(3), shapes[2][0].max(0).round(3))


for l in "HEN":
    for u in ("U09", "U12"):
        make(f"{l}-{u}")
