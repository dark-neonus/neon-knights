"""What is on the picture of men."""
from .layout import Layout

CELLS = ["steel", "dark", "mail", "gold", "leather", "linen", "wool", "fur", "quilt", "lionfur", "feather", "skin",
         "face", "black", "wax", "fire", "lion_w", "ramp_w", "sun_w", "ramp_g", "star_s", "rosette", "lily_w", "seal_l", "quilt_w", "sun_s", "white", "khead", "lionhead", "ravenhood", "lionwhite", "snowfur"]
STRIPS = ["band_sun", "band_vine", "band_zig"]
# The painted pictures of beasts.png that kit units use: the horse, and the king's face with his hair and skin below it.
BLOCKS = ["horse"]
KHEAD = {"face": (0, 0, 512, 384), "locks": (0, 384, 384, 128), "flesh": (384, 384, 128, 128)}  # places in the cell "khead"
LAYOUT = Layout(CELLS, STRIPS, BLOCKS)
# The king's own cloth, dark red and not dyed by the side: in the free half beside the horse.
_x, _y = 1024, LAYOUT.rect["horse"][1]
LAYOUT.rect.update({"red": (_x, _y, 256, 256), "flame": (_x, _y + 256, 256, 128), "hide": (_x, _y + 384, 64, 128), "ivory": (_x + 64, _y + 384, 64, 128), "stone": (_x + 128, _y + 384, 64, 128), "timber": (_x + 192, _y + 384, 64, 128), "red_cape": (_x + 512, _y + 512, 512, 512), "wing": (_x, _y + 512, 512, 512),
                    "red_lion": (_x + 512, _y, 256, 256), "red_sun": (_x + 768, _y, 256, 256), "ice": (_x + 512, _y + 256, 256, 256), "icerobe": (_x + 768, _y + 256, 256, 256),
                    "wface": (_x + 256, _y + 256, 256, 256), "grey": (_x + 256, _y, 256, 256)})
# "wface" lies in a corner of the plain red cloth, which only needs the rest of its cell.
