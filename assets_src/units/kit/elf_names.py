"""What is on the picture of elves."""
from .layout import Layout

CELLS = ["leaf", "autumn", "teal", "gold", "bronze", "bronze_d", "leather", "wood", "cloth_b", "cloth_g", "fur", "muzzle", "eaglehead", "bone", "hair",
         "moss", "scale", "leafshield", "tree_b", "leaf_e", "bearhead", "owlhead", "steel", "black", "glow", "white", "crown", "skin", "iron", "trunk", "eaglebody", "crown_d", "crown_g", "leaf_au",
         "coat", "coat_d", "leaf_red", "robe_red", "birch", "greygreen"]
STRIPS = ["band_leaf", "band_root", "band_knot"]
BLOCKS = ["hero"]  # the hero's sheet (face, hair, crown), copied from beasts.png
LAYOUT = Layout(CELLS, STRIPS, BLOCKS)
