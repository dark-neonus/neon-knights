"""Shared rig: 23 bones, finger grip pose, clip baking and procedural weapon clips."""
import os
import numpy as np
from gltf import Gltf, GlbWriter, mat_quat, quat_mat

HERE = os.path.dirname(os.path.abspath(__file__))
P = HERE + "/packs/"
BASE = P + "universal-base-characters/x/Universal Base Characters[Standard]/"
OUTFIT = P + "modular-character-outfits-fantasy/x/Modular Character Outfits - Fantasy[Standard]/"
UAL1 = P + "universal-animation-library/x/Universal Animation Library[Standard]/Unreal-Godot/UAL1_Standard.glb"
UAL2 = P + "universal-animation-library-2/x/Universal Animation Library 2[Standard]/Unreal-Godot/UAL2_Standard.glb"

BONES = ["root", "pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "Head", "clavicle_l", "upperarm_l", "lowerarm_l", "hand_l",
         "clavicle_r", "upperarm_r", "lowerarm_r", "hand_r", "thigh_l", "calf_l", "foot_l", "ball_l", "thigh_r", "calf_r", "foot_r", "ball_r"]
PARENT = [-1, 0, 1, 2, 3, 4, 5, 4, 7, 8, 9, 4, 11, 12, 13, 1, 15, 16, 17, 1, 19, 20, 21]
IDX = {b: i for i, b in enumerate(BONES)}

# game clip: (library, source clip, looped)
SOURCE = {
    "idle": (1, "Idle_Loop", 1), "walk": (1, "Walk_Loop", 1), "run": (1, "Jog_Fwd_Loop", 1), "sprint": (1, "Sprint_Loop", 1),
    "crouch_idle": (1, "Crouch_Idle_Loop", 1), "crouch_walk": (1, "Crouch_Fwd_Loop", 1), "sword_idle": (1, "Sword_Idle", 1),
    "melee1": (2, "Sword_Regular_A", 0), "melee2": (2, "Sword_Regular_B", 0), "heavy": (2, "Sword_Regular_C", 0),
    "block": (2, "Idle_Shield_Loop", 1), "hit": (1, "Hit_Chest", 0), "death": (1, "Death01", 0), "cast": (1, "Spell_Simple_Shoot", 0),
    "throw": (2, "OverhandThrow", 0), "jump": (1, "Jump_Loop", 1), "zombie_idle": (2, "Zombie_Idle_Loop", 1),
    "zombie_walk": (2, "Zombie_Walk_Fwd_Loop", 1), "zombie_attack": (2, "Zombie_Scratch", 0),
}


def norm(v):
    return v / max(np.linalg.norm(v), 1e-9)


def swing(a, b):
    """Smallest rotation taking direction a to direction b."""
    a, b = norm(a), norm(b)
    v, c = np.cross(a, b), a @ b
    if c < -0.9999:
        return -np.eye(3)
    k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + k + k @ k / (1 + c)


def rot(axis, a):
    x, y, z = norm(np.array(axis, float))
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + np.sin(a) * k + (1 - np.cos(a)) * k @ k


class Rig:
    def __init__(self):
        self.lib = {1: Gltf(UAL1), 2: Gltf(UAL2)}
        self.base = Gltf(BASE + "Base Characters/Godot - UE/Superhero_Male_FullBody.gltf")
        self.bind = self.base.bind()
        self.inv = {k: np.linalg.inv(v) for k, v in self.bind.items()}
        self.fingers = self._grip()

    def globals(self, lib, clip):
        g = self.lib[lib]
        s, n = g.sample(clip)
        out = {}

        def solve(i):
            nm = g.names[i]
            if nm in out:
                return out[nm]
            m = np.zeros((n, 4, 4))
            m[:, 3, 3] = 1
            m[:, :3, :3], m[:, :3, 3] = quat_mat(s[nm][1]), s[nm][0]
            m[:, :3, :3] *= g.rest_trs(i)[2]
            out[nm] = solve(g.parent[i]) @ m if i in g.parent else m
            return out[nm]
        for i in g.j["skins"][0]["joints"]:
            solve(i)
        return out, n

    def _grip(self):
        """Finger bone -> matrix that moves bind-pose vertices into a closed fist, in hand space of the bind pose."""
        g, _ = self.globals(1, "Sword_Idle")
        out = {}
        for b in self.bind:
            if b not in IDX:
                side = b[-1] if b[-2] == "_" else ("l" if "_l" in b else "r")
                # Only the right hand closes in the library clip, so the left fist is its mirror image.
                src = b[:-1] + "r" if b.endswith("_l") else b
                m = np.linalg.inv(g["hand_r"][0]) @ g[src][0] if src in g else None
                if m is None:
                    continue
                r = self.bind["hand_r"] @ m @ self.inv[src]
                if b.endswith("_l"):
                    f = np.diag([-1.0, 1, 1, 1])
                    r = f @ r @ f
                out[b] = r
        return out

    def reduce(self, prim, part_bind):
        """Normalises a skinned primitive to the shared bind pose with 2 weights on the 23 bones."""
        names = prim["joints"]
        fix = []
        for b in names:
            m = self.bind[b] @ np.linalg.inv(part_bind[b]) if b in self.bind else np.eye(4)
            fix.append(self.fingers[b] @ m if b in self.fingers else m)
        fix = np.array(fix)
        v = np.c_[prim["v"], np.ones(len(prim["v"]))]
        pos = np.einsum("vk,vkij,vj->vi", prim["w"], fix[prim["j"]], v)[:, :3]
        full = np.zeros((len(v), len(BONES)))
        for k in range(prim["j"].shape[1]):
            b = np.array([IDX.get(x, IDX["hand_l" if x.endswith("_l") else "hand_r"]) for x in names])[prim["j"][:, k]]
            np.add.at(full, (np.arange(len(v)), b), prim["w"][:, k])
        return pos, full

    def grip_matrix(self, side):
        """Frame inside the fist: +Y towards the thumb (blade up), +Z towards the knuckles."""
        p = lambda b: (self.fingers[b] @ self.bind[b])[:3, 3]
        s = "_" + side
        y = norm(p("index_01" + s) - p("pinky_01" + s))
        z = p("middle_01" + s) - self.bind["hand" + s][:3, 3]
        z = norm(z - y * (z @ y))
        m = np.eye(4)
        m[:3, 0], m[:3, 1], m[:3, 2] = np.cross(y, z), y, z
        m[:3, 3] = np.mean([p(f"{f}_0{k}{s}") for f in ("index", "middle", "ring", "pinky") for k in (1, 2, 3)], 0)
        return m

    # --- clips -------------------------------------------------------------------------------------------------
    def clip(self, name):
        lib, src, loop = SOURCE[name]
        g, n = self.globals(lib, src)
        m = np.stack([g[b] for b in BONES], 1)
        return (m[:-1] if loop else m), bool(loop)

    def reach(self, g, side, target, hand_rot, pole):
        """Two-bone IK for one arm on a single frame of globals (modified in place)."""
        u, l, h = (IDX[b + side] for b in ("upperarm_", "lowerarm_", "hand_"))
        a, e, w = g[u, :3, 3].copy(), g[l, :3, 3].copy(), g[h, :3, 3].copy()
        l1, l2 = np.linalg.norm(e - a), np.linalg.norm(w - e)
        d = target - a
        dist = min(np.linalg.norm(d), (l1 + l2) * 0.995)
        d = norm(d)
        x = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
        y = np.sqrt(max(l1 * l1 - x * x, 0))
        pv = norm(pole - d * (pole @ d))
        e2, w2 = a + d * x + pv * y, a + d * dist
        g[u, :3, :3] = swing(e - a, e2 - a) @ g[u, :3, :3]
        g[l, :3, :3] = swing(w - e, w2 - e2) @ g[l, :3, :3]
        g[l, :3, 3], g[h, :3, 3] = e2, w2
        g[h, :3, :3] = hand_rot

    def hand_for(self, side, y, z):
        """Hand rotation that puts the grip frame's +Y and +Z along the given world directions."""
        y = norm(np.array(y, float))
        z = np.array(z, float)
        z = norm(z - y * (z @ y))
        w = np.stack([np.cross(y, z), y, z], 1)
        local = self.bind["hand_" + side][:3, :3].T @ self.grip_matrix(side)[:3, :3]
        return w @ local.T

    def grip_to_wrist(self, side, grip, hand_rot):
        off = (self.inv["hand_" + side] @ self.grip_matrix(side))[:3, 3]
        return np.array(grip, float) - hand_rot @ off

    def hold(self, g, side, grip, y, z, pole):
        r = self.hand_for(side, y, z)
        self.reach(g, side, self.grip_to_wrist(side, grip, r), r, np.array(pole, float))

    def twist(self, g, bone, r):
        """Rotates a bone and everything below it around its own joint."""
        i = IDX[bone]
        o = g[i, :3, 3].copy()
        kids = [i]
        for k in range(i + 1, len(BONES)):
            if PARENT[k] in kids:
                kids.append(k)
        for k in kids:
            g[k, :3, :3] = r @ g[k, :3, :3]
            g[k, :3, 3] = o + r @ (g[k, :3, 3] - o)

    def procedural(self):
        """Bow, crossbow, spear and riding clips built with IK on top of library clips."""
        ease = lambda t, a, b: (lambda x: x * x * (3 - 2 * x))(np.clip((t - a) / (b - a), 0, 1))
        idle, _ = self.clip("idle")
        stance, _ = self.clip("block")
        out = {}
        up, fwd = np.array([0, 1, 0.0]), np.array([0, 0, 1.0])

        def make(src, n, fn):
            fr = []
            for i in range(n):
                g = src[i % len(src)].copy()
                fn(g, i / max(n - 1, 1))
                fr.append(g)
            return np.array(fr)

        def bow(g, draw):
            self.twist(g, "spine_01", rot(up, -0.75))
            self.twist(g, "neck_01", rot(up, 0.65))
            c = g[IDX["spine_03"], :3, 3]
            self.hold(g, "l", [0.05, c[1] + 0.12, 0.62], up, fwd, [1, -0.6, 0])
            self.hold(g, "r", [-0.02 - 0.06 * draw, c[1] + 0.12, 0.48 - 0.42 * draw], [0.1, 0.4, 0.9], [0.9, 0, -0.3], [-1, 0.1, -0.2])

        def xbow(g, kick, reload):
            self.twist(g, "spine_01", rot(up, -0.35))
            self.twist(g, "neck_01", rot(up, 0.3))
            c = g[IDX["spine_03"], :3, 3]
            y = c[1] + 0.12 - 0.35 * reload + 0.04 * kick
            aim = norm(np.array([0, -0.7 * reload + 0.12 * kick, 1]))
            o = np.array([-0.08, y, 0.16 - 0.05 * kick])
            self.hold(g, "r", o, [0, 1, 0.25], aim, [-1, -0.8, 0])
            self.hold(g, "l", o + aim * (0.34 - 0.2 * reload) + [0.0, -0.02 + 0.1 * reload, 0], [-0.9, 0.2, 0.2], [0.1, 1, 0.1], [1, -1, 0])

        def spear(g, push):
            self.twist(g, "spine_01", rot(up, 0.35 - 0.75 * push))
            self.twist(g, "neck_01", rot(up, -0.3 + 0.7 * push))
            self.hold(g, "r", [-0.32 + 0.02 * push, 1.10 + 0.18 * push, -0.08 + 0.58 * push], [0.05 * push, 0.08, 1], [0, -1, 0.1], [-0.7, -0.2, -1])

        wide, _ = self.clip("block")
        out["bow_idle"] = (make(idle, len(idle), lambda g, t: bow(g, 0.0)), True)
        out["bow_shoot"] = (make(idle, 36, lambda g, t: bow(g, ease(t, 0.05, 0.42) * (1 - ease(t, 0.44, 0.5)))), False)
        out["xbow_idle"] = (make(idle, len(idle), lambda g, t: xbow(g, 0, 0)), True)
        out["xbow_shoot"] = (make(idle, 60, lambda g, t: xbow(g, ease(t, 0.18, 0.2) * (1 - ease(t, 0.22, 0.4)), ease(t, 0.42, 0.55) * (1 - ease(t, 0.85, 1)))), False)
        out["spear_idle"] = (make(wide, len(wide), lambda g, t: spear(g, 0.0)), True)
        out["spear_attack"] = (make(wide, 30, lambda g, t: spear(g, -0.35 * ease(t, 0, 0.3) + 1.35 * ease(t, 0.3, 0.44) - ease(t, 0.55, 1))), False)

        # A run where the free arm keeps the spear level or the bow low instead of swinging it.
        run, _ = self.clip("run")
        out["spear_run"] = (make(run, len(run), lambda g, t: self.hold(g, "r", g[IDX["pelvis"], :3, 3] + [-0.3, 0.2, 0.08], [0.05, 0.35, 1], [0, -1, 0.3], [-0.7, -0.2, -1])), True)
        out["bow_run"] = (make(run, len(run), lambda g, t: self.hold(g, "l", g[IDX["pelvis"], :3, 3] + [0.33, 0.12, 0.2], [0, 0.5, 1], [0.1, -1, 0.4], [0.7, -0.2, -1])), True)
        def shield_run(g, t):
            c = g[IDX["spine_03"], :3, 3]
            self.hold(g, "l", c + np.array([0.0, -0.12, 0.42]), [0, 1, 0.1], [-1, 0, 0.35], [1, -0.7, -0.2])
        out["shield_run"] = (make(run, len(run), shield_run), True)
        return out

    def all_clips(self):
        c = {n: self.clip(n) for n in SOURCE}
        c.update(self.procedural())
        return c


def locals_of(m):
    out = np.empty_like(m)
    for i, p in enumerate(PARENT):
        out[:, i] = m[:, i] if p < 0 else np.linalg.inv(m[:, p]) @ m[:, i]
    return out


def add_skeleton(w, rig):
    """Adds bone nodes in bind pose. Returns (node ids, skin id)."""
    ids = []
    for i, b in enumerate(BONES):
        m = rig.bind[b] if PARENT[i] < 0 else rig.inv[BONES[PARENT[i]]] @ rig.bind[b]
        ids.append(w.node(name=b, translation=m[:3, 3].tolist(), rotation=mat_quat(m[:3, :3])[0].tolist()))
    for i, p in enumerate(PARENT):
        if p >= 0:
            w.j["nodes"][ids[p]].setdefault("children", []).append(ids[i])
    w.j["scenes"][0]["nodes"].append(ids[0])
    inv = np.array([rig.inv[b].T for b in BONES])
    return ids, w.add("skins", {"joints": ids, "skeleton": ids[0], "inverseBindMatrices": w.acc(inv.reshape(-1, 16), "MAT4")})


def write_clips(rig, path):
    w = GlbWriter()
    ids, _ = add_skeleton(w, rig)
    info, rows, row = {}, [], 0
    inv = np.array([rig.inv[b] for b in BONES])
    for name, (m, loop) in rig.all_clips().items():
        # The crowd shader reads skin matrices (3 rows of 4) from a texture: one line per frame.
        rows.append((m @ inv)[:, :, :3, :].reshape(len(m), -1).astype("<f4"))
        info[name] = {"start": row, "frames": len(m), "loop": loop}
        row += len(m)
        if loop:  # close the loop so players interpolate back to the first frame
            m = np.concatenate([m, m[:1]])
        loc = locals_of(m)
        t = w.acc(np.arange(len(m)) / 30.0, "SCALAR", minmax=True)
        an = {"name": name, "samplers": [], "channels": []}
        for i, n in enumerate(ids):
            q = mat_quat(loc[:, i, :3, :3])
            for k in range(1, len(q)):
                if q[k] @ q[k - 1] < 0:
                    q[k] = -q[k]
            tracks = [("rotation", q, "VEC4")]
            if i <= 1 or np.ptp(loc[:, i, :3, 3], axis=0).max() > 1e-4 or np.abs(loc[0, i, :3, 3] - np.array(w.j["nodes"][n]["translation"])).max() > 1e-4:
                tracks.append(("translation", loc[:, i, :3, 3], "VEC3"))
            for path_, v, kind in tracks:
                an["samplers"].append({"input": t, "output": w.acc(v, kind)})
                an["channels"].append({"sampler": len(an["samplers"]) - 1, "target": {"node": n, "path": path_}})
        w.add("animations", an)
    np.concatenate(rows).tofile(os.path.splitext(path)[0] + ".bin")
    w.save(path)
    return info
