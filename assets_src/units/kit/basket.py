"""Baskets hung low on both sides of a giant: floor, a knee high rim, ropes to a boom from the deck. b.basket (giants.py): x of
their middles (mirrored), z, height of the floor, half width; model units."""
import numpy as np

from .lookout import slab


def baskets(K, b, w, floor, bar, rope, rich=2):
    x, z, y, r = b.basket
    deck_x, deck_y, deck_z = b.deck[0], b.deck[1], b.deck[3] + b.deck[2]
    top, rim, n, ps = y + .80, y + .058, 4 if K.lod < rich else 3, []
    for s in (-1, 1):
        at = lambda px, py, pz: np.array((s * px, py, pz))
        root, bend, end = at(deck_x, deck_y, deck_z), at(deck_x + .07, deck_y + .16, z), at(x, top, z)
        tube = lambda a, c, t, m: K.tube([a, c], t, m, n, w=w, caps=(False, False))
        if K.lod == 2 and rich == 1:  # far away: one box on one rope
            ps += [tube(root, end, .020, bar), tube(end, at(x, rim, z), .008, rope), slab(K, w, *sorted((s * (x - r), s * (x + r))), y - .016, rim, z - r, z + r, floor)]
            continue
        # the boom: forward along the shell, then out between the second and third leg
        ps += [tube(root, bend, .022, bar), tube(bend, end, .016, bar)]
        corners = [(x + i * r, z + j * r) for i in (-1, 1) for j in (-1, 1)]
        ps += [tube(end, at(px, rim, pz), .005, rope) for px, pz in corners]
        ps.append(slab(K, w, *sorted((s * (x - r), s * (x + r))), y - .016, y, z - r, z + r, floor))
        for px, pz in corners:
            ps.append(tube(at(px, y - .016, pz), at(px, rim, pz), .008, bar))
        if K.lod < rich:
            ps.append(tube(at(deck_x, deck_y - .02, deck_z), end, .006, rope))  # the stay that holds the boom's end
            ring = [at(x + i * r, rim, z + j * r) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            ps += [tube(ring[k], ring[(k + 1) % 4], .008, bar) for k in range(4)]
    return ps
