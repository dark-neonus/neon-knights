"""What is on the picture of elves."""
from .layout import Layout

CELLS = ["leaf", "autumn", "bark", "gold", "bronze", "bronze_d", "leather", "wood", "cloth_b", "cloth_g", "fur", "muzzle", "feather", "bone", "hair",
         "moss", "scale", "leafshield", "tree_b", "leaf_e", "bearhead", "owlhead", "steel", "black", "glow", "white", "crown", "skin", "iron", "trunk", "jerkin", "crown_d", "crown_g", "leaf_au",
         "coat", "coat_d"]
STRIPS = ["band_leaf", "band_root", "band_knot"]
BLOCKS = ["hero"]  # the hero's sheet (face, hair, crown), copied from beasts.png
LAYOUT = Layout(CELLS, STRIPS, BLOCKS)
LAYOUT.rect["bearhead_w"] = (1024, LAYOUT.rect["hero"][1], 512, 512)  # beside the hero's sheet: the bear head without war paint
