"""Joins the per-race lists into shared/buildings.json and machines.json and writes the castle layouts. Usage: finish.py <game/assets dir>"""
import glob, json, os, sys

OUT = sys.argv[1]
for sub in ("buildings", "machines"):
    path = f"{OUT}/shared/{sub}.json"
    meta = json.load(open(path)) if os.path.exists(path) else {}
    for f in sorted(glob.glob(f"{OUT}/*/{sub}/.meta_*.json")):
        meta.update(json.load(open(f)))
        os.remove(f)
    json.dump(dict(sorted(meta.items(), key=lambda k: ("HNEX".index(k[0][0]), k[0]))), open(path, "w"), indent=1)


# --- castle layouts ---------------------------------------------------------------------------------------------------
LEN = {"B01": 4, "B02": 4, "B04": 8, "B05": 12, "B08": 8, "B10": 4}
ROT = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}  # cos, sin


class Layout:
    def __init__(self, name, race, size, **k):
        self.d = {"name": name, "race": race, "size": size, **k, "pieces": []}

    def put(self, pid, x, z, yaw=0, side=0, at=(0, 0)):
        """Adds a piece; side turns the whole position around the middle of the ring at `at`."""
        c, s = ROT[side]
        self.d["pieces"].append({"id": f"{self.d['race']}-{pid}", "pos": [round(at[0] + x * c + z * s, 2), 0, round(at[1] - x * s + z * c, 2)], "yaw": (yaw + side) % 360})

    def ring(self, half, sides, corner, at=(0, 0)):
        """Closed square of walls. Sides in order: front (+Z), right (+X), back, left."""
        for i, row in enumerate(sides):
            row = row.split()
            x = -sum(LEN[p] for p in row) / 2
            assert -x == half - (4 if corner == "B07" else 2), (row, x, half)
            for p in row:
                self.put(p, x + LEN[p] / 2, half, 0, 90 * i, at)
                if p == "B05":
                    self.put("B06", x + 6, half + 1.2, 0, 90 * i, at)
                x += LEN[p]
            self.put(corner, half, half, 0, 90 * i, at)

    def save(self):
        with open(f"{OUT}/shared/layouts/{self.d['id']}.json", "w") as f:
            head = json.dumps({k: v for k, v in self.d.items() if k != "pieces"})[1:-1]
            f.write("{" + head + ',\n"pieces": [\n' + ",\n".join(json.dumps(p) for p in self.d["pieces"]) + "\n]}\n")


W, B, S, T, G = "B01", "B02", "B04", "B08", "B05"
b = Layout("Border Castle", "H", 93, id="border", flag=[0, 12], keep=[0, -20], gates=[[0, 42]], spawn=[0, 26])
b.ring(42, [f"{W} {B} {W} {S} {W} {B} {W} {G} {W} {B} {W} {S} {W} {B} {W}",
            f"{W} {B} {W} {W} {B} {W} {W} {B} {T} {W} {S} {W} {B} {W} {W} {B} {W}",
            f"{W} {B} {W} {W} {B} {W} {S} {W} {T} {W} {B} {W} {W} {B} {W} {B} {W}",
            f"{W} {B} {W} {W} {B} {W} {S} {B} {T} {W} {W} {B} {W} {W} {B} {W} {W}"], "B07")
b.put("B09", 0, -20)
for p, x, z, y in (("B12", -25, -4, 90), ("B11", -25, 8, 90), ("B13", 25, -8, 270), ("B11", 25, 7, 270), ("B12", -24, -26, 90), ("B14", 22, 22, 200), ("B14", 27, 28, 240), ("B14", -22, 24, 160), ("B15", -30, 30, 45), ("B11", 24, -26, 270)):
    b.put(p, x, z, y)
for i, x in enumerate((-26, -22, -18, 18, 22, 26)):  # stockade in front of the gate
    b.put("B10", x, 62)
b.save()

c = Layout("Capital", "H", 175, id="capital", flag=[0, 0], keep=[0, -38], gates=[[0, 82], [0, 12]], spawn=[0, 50])
half = f"{W} {B} {W} {S} {W} {B} {W} {T} {W} {B} {W} {W} {B} {W} {B} {W}"
rear = " ".join(half.split()[::-1])
side = f"{W} {B} {W} {S} {W} {B} {W} {B} {W} {T} {W} {B} {W} {W} {B} {W} {T} {W} {B} {W} {W} {B} {W} {T} {W} {B} {W} {B} {W} {S} {W} {B} {W} {B}"
c.ring(82, [f"{half} {G} {rear}"] + [side] * 3, "B07")
row = f"{W} {B} {W} {S} {B} {W} {W} {B} {W} {S} {W} {B} {W} {B} {W}"
c.ring(36, [f"{W} {B} {S} {W} {B} {W} {G} {W} {B} {W} {S} {B} {W}"] + [row] * 3, "B03", (0, -24))
c.put("B09", 0, -38)
for x in (-1, 1):
    for p, dx, z, y in (("B12", 15, 66, 0), ("B11", 15, 55, 0), ("B12", 15, 43, 0), ("B13", 17, 30, 90), ("B11", 32, 62, 180), ("B12", 32, 50, 0), ("B11", 33, 38, 180), ("B13", 50, 56, 0), ("B12", 50, 40, 90), ("B11", 52, 22, 90),
                        ("B13", 58, 2, 0), ("B11", 54, -18, 90), ("B12", 56, -34, 90), ("B14", 62, -52, 30), ("B14", 54, -58, 70), ("B15", 66, 66, 45), ("B12", 22, -10, 90), ("B11", 24, -46, 90)):
        c.put(p, x * dx, z, y if p in ("B15",) or y in (0, 180) else (-x * y) % 360)
c.save()

# Godot must compress these textures and make mipmaps; its defaults do neither.
for f in glob.glob(f"{OUT}/*/buildings/*.png"):
    p = f + ".import"
    if os.path.exists(p):
        s = open(p).read()
        normal = "/normal_" in f
        t = s.replace("compress/mode=0", "compress/mode=2").replace("mipmaps/generate=false", "mipmaps/generate=true").replace("compress/normal_map=0", f"compress/normal_map={int(normal)}")
        if t != s:
            open(p, "w").write(t)
