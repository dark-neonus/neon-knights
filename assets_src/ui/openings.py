"""Openings are emptied and get one soft shadow from the frame's upper left edge."""
import sys, numpy as np
from PIL import Image
from scipy import ndimage as nd
HOLES = {"top": [(20,50,224,61),(816,50,1020,61),(262,16,778,52)], "vitals": [(108,46,392,80)], "map": [(14,14,274,274)]}
for f in sys.argv[1:]:
    name = f.split("/")[-1][:-4]
    if name not in HOLES: continue
    a = np.asarray(Image.open(f).convert("RGBA"), float)/255; h, w = a.shape[:2]
    for x0,y0,x1,y1 in HOLES[name]:
        s = np.s_[y0*2-2:y1*2+2, x0*2-2:x1*2+2]
        c = a[s]; hole = c[...,:3].max(-1) < .045
        hole = nd.binary_opening(hole, iterations=1) | (c[...,3] < .5)
        solid = np.pad(~hole, 14, constant_values=True).astype(float)
        sh = nd.shift(nd.gaussian_filter(solid, 5), (6,4), order=1, cval=1)[14:-14,14:-14]
        c[hole, :3] = 0
        c[hole, 3] = np.clip(sh*1.1, 0, .8)[hole]
    Image.fromarray((a*255).round().astype(np.uint8)).save(f)
