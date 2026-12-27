"""Where everything lies on the picture of a people (kit.png). Pure Python: the sheet maker and the unit builder share it."""
W, CELL = 2048, 512
DENSITY = 400.0  # pixels a metre: one for every surface, so a cell is 1.28 m
STRIP_W, STRIP_H = 1024, 64


class Layout:
    def __init__(self, cells, strips=()):
        """cells: names, four to a row. strips: ornament bands, stacked under the cells."""
        self.rect = {n: (i % 4 * CELL, i // 4 * CELL, CELL, CELL) for i, n in enumerate(cells)}
        y = (len(cells) + 3) // 4 * CELL
        for n in strips:
            self.rect[n] = (0, y, STRIP_W, STRIP_H)
            y += STRIP_H
        self.strips = set(strips)
        self.size = (W, (y + 3) // 4 * 4)


def head_faces(prim):
    """Faces of the base body's skin that are the head and neck: their UVs keep the painted face."""
    c = prim["v"][prim["f"]].mean(1)
    return (c[:, 1] > 1.53) & (abs(c[:, 0]) < .13)
