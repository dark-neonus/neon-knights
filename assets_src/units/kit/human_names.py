"""What is on the picture of men."""
from .layout import Layout

CELLS = ["steel", "dark", "mail", "gold", "leather", "linen", "wool", "fur", "quilt", "lionfur", "feather", "skin",
         "face", "black", "wax", "fire", "lion_w", "ramp_w", "sun_w", "ramp_g", "star_s", "rosette", "lily_w", "seal_l", "quilt_w", "sun_s", "white"]
STRIPS = ["band_sun", "band_vine", "band_zig"]
LAYOUT = Layout(CELLS, STRIPS)
