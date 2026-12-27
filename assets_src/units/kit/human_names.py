"""What is on the picture of men."""
from .layout import Layout

CELLS = ["steel", "dark", "mail", "gold", "leather", "linen", "wool", "fur", "quilt", "lionfur", "feather", "skin",
         "face", "black", "wax", "fire", "lion_w", "ramp_w", "sun_w", "ramp_g", "star_s", "rosette", "lily_w", "seal_l", "quilt_w", "sun_s", "white", "khead"]
STRIPS = ["band_sun", "band_vine", "band_zig"]
# The painted pictures of beasts.png that kit units use: the horse, and the king's face with his hair and skin below it.
BLOCKS = ["horse"]
KHEAD = {"face": (0, 0, 512, 384), "locks": (0, 384, 384, 128), "flesh": (384, 384, 128, 128)}  # places in the cell "khead"
LAYOUT = Layout(CELLS, STRIPS, BLOCKS)
