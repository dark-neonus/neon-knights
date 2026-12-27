"""Shared rig: 23 bones, finger grip pose, clip baking and procedural weapon clips."""
import os
import numpy as np
from gltf import Gltf, GlbWriter, mat_quat, quat_mat

HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.dirname(HERE) + "/packs/"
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
    "attack_combo": (2, "Sword_Regular_Combo", 0), "block": (2, "Idle_Shield_Loop", 1), "cast": (1, "Spell_Simple_Shoot", 0),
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

    def reach(self, g, side, target, hand_rot, pole, limb=("upperarm_", "lowerarm_", "hand_")):
        """Two-bone IK for one arm or leg on a single frame of globals (modified in place)."""
        u, l, h = (IDX[b + side] for b in limb)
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
            # side-on, so that the drawing hand stays in front of the chest and its elbow points out and back
            self.twist(g, "spine_01", rot(up, -1.05))
            self.twist(g, "neck_01", rot(up, 0.95))
            c = g[IDX["spine_03"], :3, 3]
            self.hold(g, "l", [0.05, c[1] + 0.16, 0.66], up, fwd, [1, -0.6, 0])
            self.hold(g, "r", [-0.05 - 0.09 * draw, c[1] + 0.16 + 0.03 * draw, 0.50 - 0.27 * draw], [0.1, 0.4, 0.9], [0.9, 0, -0.3], [-1, 0.35, -0.7])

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

    # --- combat set ----------------------------------------------------------------------------------------------
    def raw(self, lib, src, a=0, b=None):
        g, _ = self.globals(lib, src)
        return np.stack([g[x] for x in BONES], 1)[a:b]

    def mirror(self, m):
        """Left-right mirror image. Works on skin matrices because the bind pose is symmetrical."""
        f = np.diag([-1.0, 1, 1, 1])
        swap = [IDX[b[:-2] + {"_l": "_r", "_r": "_l"}[b[-2:]]] if b[-2:] in ("_l", "_r") else i for i, b in enumerate(BONES)]
        bind, inv = np.array([self.bind[b] for b in BONES]), np.array([self.inv[b] for b in BONES])
        return f @ (m @ inv)[:, swap] @ f @ bind

    def yaw(self, m, angles):
        """Turns the whole body; one angle per frame."""
        out = m.copy()
        for i, a in enumerate(np.broadcast_to(angles, len(m))):
            t = np.eye(4)
            t[:3, :3] = rot([0, 1, 0], a)
            out[i] = t @ m[i]
        return out

    def recoil(self, m, twist, lean, nod):
        """Adds a damped jolt to the upper body: twist around Y, lean sideways, nod backwards."""
        out = m.copy()
        for i in range(len(m)):
            t = i / 30
            k = np.exp(-6 * t) * np.sin(min(t / .09, 1) * np.pi / 2) * np.cos(7 * t)
            for b, w in (("spine_01", .35), ("spine_02", .35), ("spine_03", .3), ("Head", .5)):
                self.twist(out[i], b, rot([0, 1, 0], twist * k * w) @ rot([0, 0, 1], lean * k * w) @ rot([1, 0, 0], -nod * k * w))
        return out

    def stagger(self, m, way, first="r", n=24, far=.8):
        """Makes the legs catch the body while it is driven far metres towards way (x, z).
        The simulation moves the body itself (SHOVE_DRAG), so planted feet travel the other way here and do not slide on the ground."""
        way = np.array([way[0], 0, way[1]], float)
        out = np.concatenate([m, np.repeat(m[-1:], max(n - len(m), 0), 0)])
        ease = lambda x: (lambda c: c * c * (3 - 2 * c))(np.clip(x, 0, 1))
        other = "l" if first == "r" else "r"
        # foot: (start s, end s, share of the way reached, lift)
        steps = {first: [(0, .17, .62, .13), (.36, .56, 1, .08)], other: [(.15, .37, .98, .12)]}
        for i in range(len(out)):
            t, g = i / 30, out[i]
            body = far * (1 - np.exp(-5 * t))
            feet = {}
            for side, plan in steps.items():
                at, up = 0.0, 0.0
                for a, b, goal, lift in plan:
                    k = ease((t - a) / (b - a))
                    at += (goal * far - at) * k
                    up += lift * np.sin(np.pi * k)
                feet[side] = g[IDX["foot_" + side], :3, 3] + way * (at - body) + [0, up, 0]
            # Knees give way under the blow, and the trunk trails behind the driven hips.
            sink = .13 * np.sin(np.pi * np.clip(t / .55, 0, 1))
            hips = [k for k in range(1, len(BONES))]
            g[hips, 1, 3] -= sink
            for side, foot in feet.items():
                self.reach(g, side, foot, g[IDX["foot_" + side], :3, :3].copy(), np.array([.12 if side == "l" else -.12, 0, 1.0]), ("thigh_", "calf_", "foot_"))
                ball = IDX["ball_" + side]
                g[ball] = g[IDX["foot_" + side]] @ np.linalg.inv(m[min(i, len(m) - 1), IDX["foot_" + side]]) @ m[min(i, len(m) - 1), ball]
        return out

    def combat(self, proc):
        idle, shield = self.raw(1, "Sword_Idle", 0, 1), self.raw(2, "Idle_Shield_Loop", 0, 1)
        up = np.array([0, 1, 0.0])
        out = {}

        def attack(name, m, contact, total=33, start=None):
            """Blends in from a stance and moves the impact to frame CONTACT, where the simulation applies damage."""
            m = join(np.repeat(idle if start is None else start, 5, 0), m, 5)
            out[name] = (retime(m, [(0, 0), (contact, CONTACT), (len(m) - 1, total - 1)], total), False)

        A, B = self.raw(2, "Sword_Regular_A"), self.raw(2, "Sword_Regular_B")
        attack("attack_slash", np.concatenate([A, self.raw(2, "Sword_Regular_A_Rec", 1)]), 7)
        attack("attack_backhand", np.concatenate([B, self.raw(2, "Sword_Regular_B_Rec", 1)]), 7)
        attack("attack_overhead", self.raw(2, "Sword_Regular_C"), 19, 38)
        attack("attack_chop", self.raw(1, "Sword_Attack"), 13)
        attack("attack_lunge", self.raw(2, "Sword_Dash"), 9, 36)
        attack("attack_finisher", self.raw(2, "Sword_Heavy_Combo", 62), 16, 42)
        attack("attack_bash", self.raw(2, "Shield_OneShot"), 8, 28, shield)
        attack("attack_punch", np.concatenate([self.raw(2, "Melee_Hook"), self.raw(2, "Melee_Hook_Rec", 1)]), 7, 28)

        wide, _ = self.clip("block")
        ease = lambda t, a, b: (lambda x: x * x * (3 - 2 * x))(np.clip((t - a) / (b - a), 0, 1))

        def spear(fn, n=33):
            fr = []
            for i in range(n):
                g = wide[i % len(wide)].copy()
                k = -0.35 * ease(i, 0, 7) + 1.35 * ease(i, 7, CONTACT) - ease(i, CONTACT + 4, n - 1)
                fn(g, k)
                fr.append(g)
            return np.array(fr), False

        def high(g, k):  # over the shield, down into the neck
            self.twist(g, "spine_01", rot(up, .3 - .7 * k))
            self.twist(g, "neck_01", rot(up, -.25 + .65 * k))
            self.hold(g, "r", [-.30 + .06 * k, 1.66 + .06 * (1 - k), -.12 + .60 * k], [.05 * k, .10 - .30 * k, 1], [0, -1, .1], [-1, -.1, -.6])

        def low(g, k):  # under the shield, into the legs
            self.twist(g, "spine_01", rot(up, .35 - .8 * k) @ rot([1, 0, 0], .15 + .25 * max(k, 0)))
            self.twist(g, "neck_01", rot(up, -.3 + .7 * k))
            self.hold(g, "r", [-.32 + .04 * k, .98 - .1 * k, -.05 + .6 * k], [.05 * k, -.05 - .22 * k, 1], [0, -1, .1], [-.7, -.2, -1])
        out["spear_high"], out["spear_low"] = spear(high), spear(low)
        thrust, _ = proc["spear_attack"]
        out["spear_attack"] = (retime(thrust, [(0, 0), (13, CONTACT), (29, 32)], 33), False)

        # Bow: a quick snap shot and a high arc, made by tilting the normal shot.
        shot, _ = proc["bow_shoot"]
        out["bow_shoot"] = (retime(shot, [(0, 0), (16, CONTACT), (35, 32)], 33), False)

        def tilt(m, a, side):
            n = m.copy()
            for i in range(len(n)):
                k = ease(i, 0, 8) * (1 - ease(i, len(n) - 9, len(n) - 1))
                self.twist(n[i], "spine_01", rot([1, 0, 0], -a * k) @ rot([0, 0, 1], side * k))
            return n
        out["bow_high"] = (tilt(out["bow_shoot"][0], .42, 0), False)
        out["bow_snap"] = (tilt(retime(shot, [(0, 6), (16, CONTACT), (35, 24)], 33), .02, .28), False)

        # Being hit, by direction. The jolt sits on top of the library flinch, so no two sides look alike.
        flinch = lambda src: join(self.raw(1, src), np.repeat(idle, 9, 0), 8)
        chest, head = flinch("Hit_Chest"), flinch("Hit_Head")
        out["hit_front"] = (self.stagger(self.recoil(chest, .3, 0, 1.1), (0, -1)), False)
        out["hit_head"] = (self.stagger(self.recoil(head, -.8, .35, 1.25), (.25, -.97), "l"), False)
        out["hit_left"] = (self.stagger(self.recoil(chest, -1.5, .8, .2), (-1, 0), "r"), False)
        out["hit_right"] = (self.stagger(self.recoil(self.mirror(chest), 1.5, -.8, .2), (1, 0), "l"), False)
        out["hit_back"] = (self.stagger(self.recoil(np.repeat(idle, 24, 0), .4, 0, -1.2), (0, 1)), False)
        fall, rise = self.raw(2, "Hit_Knockback"), self.raw(2, "LayToIdle")
        lying = np.repeat(rise[:1], 10, 0)
        out["knockdown"] = (join(join(fall, lying, 7), rise, 4), False)

        # Deaths.
        d = self.raw(1, "Death01")
        out["death_forward"] = (d[::1], False)
        out["death_twist"] = (self.yaw(self.mirror(d), 2.2 * ease(np.arange(len(d)), 2, 34)), False)
        out["death_thrown"] = (join(fall, np.repeat(rise[:1], 16, 0), 9), False)
        sink = retime(rise[::-1], [(0, 0), (len(rise) - 1, 27)], 28)
        out["death_crumple"] = (self.recoil(join(chest[:7], sink, 5), .5, .2, -.5), False)
        return out

    def all_clips(self):
        c = {n: self.clip(n) for n in SOURCE}
        c.update(self.procedural())
        c.update(self.combat(c))
        return c


CONTACT = 12  # frame on which attacks land; native/src/sim/mod.rs waits the same 0.4 s


def globals_of(loc):
    out = np.empty_like(loc)
    for i, p in enumerate(PARENT):
        out[:, i] = loc[:, i] if p < 0 else out[:, p] @ loc[:, i]
    return out


def mix(a, b, k):
    """Blends two equally long clips; k is one weight per frame."""
    la, lb = locals_of(a), locals_of(b)
    out = np.empty_like(la)
    k = np.asarray(k, float)[:, None]
    for i in range(len(BONES)):
        qa, qb = mat_quat(la[:, i, :3, :3]), mat_quat(lb[:, i, :3, :3])
        qb = np.where((qa * qb).sum(1, keepdims=True) < 0, -qb, qb)
        q = qa * (1 - k) + qb * k
        out[:, i] = np.eye(4)
        out[:, i, :3, :3] = quat_mat(q / np.linalg.norm(q, axis=1, keepdims=True))
        out[:, i, :3, 3] = la[:, i, :3, 3] * (1 - k) + lb[:, i, :3, 3] * k
    return globals_of(out)


def join(a, b, n):
    """Plays a then b, cross-fading over n frames."""
    k = np.arange(1, n + 1) / (n + 1)
    return np.concatenate([a[:-n], mix(a[-n:], b[:n], k * k * (3 - 2 * k)), b[n:]])


def retime(m, keys, total):
    """Resamples a clip so that source frame s plays at output frame d for each (s, d) in keys."""
    s = np.interp(np.arange(total), [d for _, d in keys], [q for q, _ in keys])
    i = np.clip(np.floor(s).astype(int), 0, len(m) - 1)
    return mix(m[i], m[np.minimum(i + 1, len(m) - 1)], s - i)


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


def animate(w, ids, name, m):
    """One clip as glTF animation of the bone nodes."""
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


def write_clips(rig, path, own=None):
    """own: clips of single units (name -> (skin matrices, looped)); their models carry the animation."""
    w = GlbWriter()
    ids, _ = add_skeleton(w, rig)
    info, rows, row = {}, [], 0
    inv = np.array([rig.inv[b] for b in BONES])
    for name, (m, loop) in (rig.made if hasattr(rig, "made") else rig.all_clips()).items():
        # The crowd shader reads skin matrices (3 rows of 4) from a texture: one line per frame.
        rows.append((m @ inv)[:, :, :3, :].reshape(len(m), -1).astype("<f4"))
        info[name] = {"start": row, "frames": len(m), "loop": loop}
        row += len(m)
        if loop:  # close the loop so players interpolate back to the first frame
            m = np.concatenate([m, m[:1]])
        animate(w, ids, name, m)
    for name, (m, loop) in {**getattr(rig, "beast_clips", {}), **(own or {})}.items():  # skin matrices of beasts with a skeleton of their own; their models carry the animation
        rows.append(m[:, :, :3, :].reshape(len(m), -1).astype("<f4"))
        info[name] = {"start": row, "frames": len(m), "loop": loop}
        row += len(m)
    np.concatenate(rows).tofile(os.path.splitext(path)[0] + ".bin")
    w.save(path)
    return info
