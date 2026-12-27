"""What is on the picture of elves."""
from .layout import Layout

CELLS = ["leaf", "autumn", "teal", "gold", "bronze", "bronze_d", "leather", "wood", "cloth_b", "cloth_g", "fur", "muzzle", "eaglehead", "bone", "hair",
         "moss", "scale", "leafshield", "tree_b", "leaf_e", "bearhead", "owlhead", "steel", "black", "glow", "white", "crown", "skin", "iron", "trunk", "eaglebody", "crown_d", "crown_g", "leaf_au",
         "coat", "coat_d", "leaf_red", "robe_red", "birch", "greygreen"]
STRIPS = ["band_leaf", "band_root", "band_knot"]
BLOCKS = ["hero"]  # the hero's sheet (face, hair, crown), copied from beasts.png
LAYOUT = Layout(CELLS, STRIPS, BLOCKS)
# the great beast's own cells stand beside the hero's sheet, so that no cell of the men moves
for _i, _n in enumerate(("bearhead_w", "pelt", "pelt_d")):
    LAYOUT.rect[_n] = (1024 + _i % 2 * 512, LAYOUT.rect["hero"][1] + _i // 2 * 512, 512, 512)
# the dryad's deer skull and the woman's owl share the place left over
for _i, _n in enumerate(("deerskull", "woodowl")):
    LAYOUT.rect[_n] = (1536 + _i * 256, LAYOUT.rect["hero"][1] + 512, 256, 256)
