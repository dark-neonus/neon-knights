"""The open lookout on a giant's back: a low-walled platform and the ladder to it. b.tower (giants.py): foot of the ladder
x, z on the deck, middle of the platform x, z, height of its floor, half its width; model units."""
import numpy as np


def slab(K, w, x0, x1, y0, y1, z0, z1, mat):
    v = np.array([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], float)
    quads = ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))
    return K.piece(v, [t for a, b, c, d in quads for t in ((a, b, c), (a, c, d))], mat, w=w, smooth=8)


def lookout(K, b, w, floor, wall, ladder):
    """Floor, parapet as high as the hip (open where the ladder arrives) and the ladder from the deck."""
    fx, fz, x, z, y, r = b.tower
    low, e = .053, .012
    ps = [slab(K, w, x - r - e, x + r + e, y - .03, y, z - r - e, z + r + e, floor),
          slab(K, w, x - r - e, x + r + e, y, y + low, z - r - e, z - r + e, wall)]
    for s in (-1, 1):
        ps.append(slab(K, w, x + s * r - e, x + s * r + e, y, y + low, z - r + e, z + r + e, wall))
        ps.append(slab(K, w, x + s * .045 if s > 0 else x - r + e, x + r - e if s > 0 else x - .045, y, y + low, z + r - e, z + r + e, wall))
    deck = b.deck[1]
    foot, top = np.array((fx, deck, fz)), np.array((x, y, z + r + e * 2))
    for s in (-1, 1):
        side = np.array((s * .033, 0, 0))
        ps.append(K.tube([foot + side, top + side], .008, ladder, 4, w=w, caps=(False, False)))
    for t in np.linspace(.08, .97, K.n(11, 6, 3)):
        q = foot + (top - foot) * t
        ps.append(K.tube([q - (.033, 0, 0), q + (.033, 0, 0)], .0055, ladder, 3, w=w, caps=(False, False)))
    return ps
