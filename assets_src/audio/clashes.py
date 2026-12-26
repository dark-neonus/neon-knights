"""Finds rubs in the written notes: two held notes a half step (or a ninth) apart for a beat or more, by bar; python3 assets_src/audio/clashes.py [id prefixes]"""
import glob, os, sys
import numpy as np
import score_file
from orchestra import DRUM
HERE = os.path.dirname(os.path.abspath(__file__))
for f in sorted(glob.glob(HERE + "/lmms/*.mmpz")):
    i = os.path.basename(f)[:-5]
    if not i.startswith(tuple((sys.argv[1] if len(sys.argv) > 1 else "").split(","))): continue
    s = score_file.load(f); notes = sorted((a, a + d, m, t.who + ("*" if t.front else "")) for t in s.tracks if t.who not in DRUM and t.who not in ("bells", "harp", "glock", "xylo", "piano", "timp") for a, m, d, v in t.notes if d >= .9); bad = {}
    for k, (a, b, m, w) in enumerate(notes):
        for c, d, n, x in notes[k + 1:]:
            if c >= b: break
            if min(b, d) - c >= .9 and abs(m - n) in (1, 13): bad.setdefault(int(c // s.bar) + 1, set()).add(f"{w}{m}/{x}{n}")
    print(i, f"{len(bad)} of {round(s.beats / s.bar)} bars", "; ".join(f"{b}: " + " ".join(sorted(v)[:3]) for b, v in sorted(bad.items(), key=lambda q: -len(q[1]))[:5]))
