"""Eyes for a bare face on a kit, of any people: the eyeballs of the base body are a mesh of their own, which no
budget survives, so white, iris, pupil, lid line and brow are laid on the face itself. Readable from a few metres.
    pieces += eyes(k, v, f)                      v, f: the head mesh the eyes lie on, in the rest pose
    pieces += eyes(k, v, f, at=FEMALE, iris="moss")
"""
import numpy as np

# Middle of an eye (x to one side, height, front of the eyeball) on the two base bodies.
MALE, FEMALE = (.0325, 1.699, .079), (.0325, 1.657, .073)


def surface(v, f):
    """z of the front of the mesh at (x, y), or None where it has a hole."""
    t = v[f]
    t = t[t[:, :, 2].mean(1) > 0]
    a, b, c = t[:, 0], t[:, 1], t[:, 2]
    det = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])
    ok = np.abs(det) > 1e-10
    a, b, c, det = a[ok], b[ok], c[ok], det[ok]

    def z(x, y):
        l0 = ((b[:, 1] - c[:, 1]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (y - c[:, 1])) / det
        l1 = ((c[:, 1] - a[:, 1]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (y - c[:, 1])) / det
        l2 = 1 - l0 - l1
        hit = (l0 >= 0) & (l1 >= 0) & (l2 >= 0)
        return float((l0 * a[:, 2] + l1 * b[:, 2] + l2 * c[:, 2])[hit].max()) if hit.any() else None
    return z


def eyes(k, v, f, at=MALE, iris="leather", brow="leather", white="wax", black="black", sides=(-1, 1)):
    """Both eyes and brows at the level of detail of the kit; nothing far away."""
    if k.lod > 1:
        return []
    ex, ey, ez = at
    front = surface(np.asarray(v, float), np.asarray(f, int))

    def on(x, y, lift):
        z = front(x, y)
        return np.array((x, y, (ez - .002 if z is None or z < ez - .012 else z) + lift))
    out = []

    def add(p, lift=.9):  # no baked shade: a shaded socket would swallow the eye
        out.append({**p, "part": "head", "free": True, "keep": True, "lift": lift})
    for q in sides:
        cx = q * ex
        outline = [(-.0110, -.0002), (-.0055, .0034), (.0032, .0038), (.0110, .0010), (.0042, -.0034), (-.0048, -.0032)]
        # One flat plane for the whole eye: a coarse face rises and falls inside it and would swallow the pupil.
        z = max(on(cx + q * x, ey + y, 0)[2] for x, y in outline[::2] + [(0, 0)])
        z = min(max(z, ez - .002), ez + .007)
        rim = [np.array((cx + q * x, ey + y, z + .0018)) for x, y in outline]
        mid = np.array((cx, ey, z + .0026))

        def fan(pts, centre, mat):
            vs = np.array(pts + [centre])
            faces = np.array([(i, (i + 1) % len(pts), len(pts)) for i in range(len(pts))])
            n = np.cross(vs[faces[:, 1]] - vs[faces[:, 0]], vs[faces[:, 2]] - vs[faces[:, 0]])[:, 2].sum()
            return k.piece(vs, faces if n > 0 else faces[:, ::-1], mat, w="Head")

        def disc(r, lift, n, mat):
            c = mid + (0, .0006, lift)
            return fan([c + (np.cos(a) * r, np.clip(np.sin(a) * r, -.0032, .0034), -.0001) for a in np.linspace(0, 2 * np.pi, n, endpoint=False)], c, mat)
        add(fan(rim, mid, white), .72)
        if k.lod == 0:
            add(disc(.0050, .0006, 8, iris))
        add(disc(.0026 if k.lod == 0 else .0042, .0012, 6, black))
        lid = [p + (0, .0000, .0014) for p in (rim[0], rim[1], rim[2], rim[3])]
        add(k.tube(lid, [.0009, .0020, .0020, .0008], black, 4 if k.lod == 0 else 3, w="Head", caps=(False, False)))
        line = [on(cx - q * .0135, ey + .0118, .0028), on(cx + q * .002, ey + .0160, .0032), on(cx + q * .0185, ey + .0120, .0026)]
        add(k.tube(line, [.0026, .0029, .0010], brow, 4 if k.lod == 0 else 3, w="Head", flat=.55, up=(0, 0, 1), caps=(False, False)))
    return out
