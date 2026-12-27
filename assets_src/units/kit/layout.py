"""Where everything lies on the picture of a people (kit.png). Pure Python: the sheet maker and the unit builder share it."""
W, CELL = 2048, 512
DENSITY = 400.0  # pixels a metre: one for every surface, so a cell is 1.28 m
STRIP_W, STRIP_H = 1024, 64


class Layout:
    def __init__(self, cells, strips=(), blocks=()):
        """cells: names, four to a row. blocks: 1024 pictures, two to a row, under them. strips: ornament bands, under all."""
        self.rect = {n: (i % 4 * CELL, i // 4 * CELL, CELL, CELL) for i, n in enumerate(cells)}
        y = (len(cells) + 3) // 4 * CELL
        for i, n in enumerate(blocks):
            self.rect[n] = (i % 2 * 2 * CELL, y + i // 2 * 2 * CELL, 2 * CELL, 2 * CELL)
        y += (len(blocks) + 1) // 2 * 2 * CELL
        for n in strips:
            self.rect[n] = (0, y, STRIP_W, STRIP_H)
            y += STRIP_H
        self.strips = set(strips)
        self.size = (W, (y + 3) // 4 * 4)


def head_faces(prim):
    """Faces of the base body's skin that are the head and neck: their UVs keep the painted face."""
    c = prim["v"][prim["f"]].mean(1)
    return (c[:, 1] > 1.53) & (abs(c[:, 0]) < .13)
