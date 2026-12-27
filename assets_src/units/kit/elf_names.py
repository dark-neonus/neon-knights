"""What is on the picture of elves."""
from .layout import Layout

CELLS = ["leaf", "autumn", "bark", "gold", "bronze", "bronze_d", "leather", "wood", "cloth_b", "cloth_g", "fur", "muzzle", "feather", "bone", "hair",
         "moss", "scale", "leafshield", "tree_b", "leaf_e", "flower_l", "moon_b", "steel", "black", "glow", "white", "crown", "skin", "iron", "trunk", "jerkin", "crown_d", "crown_g", "leaf_au",
         "hero_face", "hero_bits"]  # the last two: parts of the hero's sheet, copied from beasts.png
STRIPS = ["band_leaf", "band_root", "band_knot"]
LAYOUT = Layout(CELLS, STRIPS)
