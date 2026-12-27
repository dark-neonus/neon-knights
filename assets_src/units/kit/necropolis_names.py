"""What is on the picture of the dead."""
from .layout import Layout

CELLS = ["bone", "bone_d", "iron", "plate", "bronze", "corpse", "wood", "leather", "stone", "cloth_t", "rag", "feather",
         "mail", "black", "wax", "silver", "coffin_w", "glass", "skull_i", "cross_st", "bat_t", "cross_t", "feather2", "seam", "cloth_d", "face_h", "hair_h", "blood", "velvet", "skull_t", "shield_sk", "banner_sk", "pale", "gore", "linen", "straw", "ash", "membrane", "membrane_d", "pale_d", "straw_d"]
STRIPS = ["band_goth", "band_thorn", "band_bone"]
LAYOUT = Layout(CELLS, STRIPS)
