"""Puts the recorded orchestra into one SoundFont, so that the LMMS projects sound inside LMMS too: python3 assets_src/audio/soundfont.py (writes tools/vsco/.ready/vsco.sf2)
Plainer than orchestra.py: one player a section, two strengths, no turns between recordings."""
import struct, sys
import numpy as np
from orchestra import KIT, DRUM, Player, Drums, SR, shift
from score_file import SF2


def loop(x):
    """A sample whose end runs back into its middle without a seam."""
    n = len(x); a, b, f = int(n * .35), int(n * .85), int(.12 * SR)
    if b - a < 3 * f: return x, 0, 0
    x = x[:b].copy(); up = np.sqrt(np.linspace(0, 1, f)); x[b - f:b] = x[b - f:b] * up[::-1] + x[a - f:a] * up; return np.r_[x, x[a:a + 64]], a, b


def main():
    data, at, sh, insts = [], 0, [], []
    for name in list(KIT) + list(DRUM):
        zones = []; drum = name in DRUM; p = (Drums if drum else Player)(name)
        if drum:
            sets = p.sets if len(p.sets) < 3 else [p.sets[0], p.sets[len(p.sets) // 2], p.sets[-1]]
            for i, s in enumerate(sets): p.play(1, 1); x = Drums(name); x.sets = [s]; y = x.play(1, 0)[0][1].mean(1) / x.level; zones.append((0, 127, 128 * i // len(sets), 128 * (i + 1) // len(sets) - 1, 69, 0, y[:6 * SR], False))
        else:
            keys = sorted(p.notes)
            for i, k in enumerate(keys):
                lo = 0 if i == 0 else (keys[i - 1] + k) // 2 + 1; hi = 127 if i == len(keys) - 1 else (k + keys[i + 1]) // 2; lay = sorted(p.notes[k]); lay = lay if len(lay) < 3 else [lay[0], lay[-1]]
                for j, l in enumerate(lay): x, off, late = p._load(p.notes[k][l][0], k); y = x.mean(1)[int(max(late - .03, 0) * SR * (p.kind == "sus")):]; zones.append((lo, hi, 128 * j // len(lay), 128 * (j + 1) // len(lay) - 1, k, -round(off * 100), y[:int((4 if p.kind == "sus" else 5) * SR)], p.kind == "sus"))
        out = []
        for lo, hi, v0, v1, key, cents, y, sus in zones:
            a = b = 0
            if sus: y, a, b = loop(y)
            y = np.clip(y * 1.1, -1, 1); start = at; data += [(y * 32767).astype("<i2"), np.zeros(46, "<i2")]; at += len(y) + 46; key2, c2 = (key, cents) if cents >= 0 else (key - 1, cents + 100)
            sh.append((f"{name}{key}"[:19], start, start + len(y), start + (a if b else 0), start + (b if b else len(y)), key)); out.append((lo, hi, v0, v1, key, cents, len(sh) - 1, bool(b), p.kind))
        insts.append((name, out)); print(name, end=" ", flush=True)
    nm = lambda s: s.encode()[:19].ljust(20, b"\0"); ck = lambda i, d: i + struct.pack("<I", len(d)) + d + (b"\0" if len(d) % 2 else b""); u = lambda *a: struct.pack("<" + "H" * len(a), *a); g = lambda op, v: struct.pack("<Hh", op, v); rg = lambda op, a, b: struct.pack("<HBB", op, a, b)
    phdr = pbag = pgen = inst = ibag = igen = b""; pn = gn = bn = 0
    for i, (name, zones) in enumerate(insts):
        phdr += nm(name) + u(i, 0, i) + struct.pack("<III", 0, 0, 0); pbag += u(i, 0); pgen += g(41, i); inst += nm(name) + u(bn)
        for lo, hi, v0, v1, key, cents, s, looped, kind in zones:
            gens = [rg(43, lo, hi), rg(44, v0, v1), g(38, {"sus": -1700, "hit": 1500, "cut": -1500, "drum": 1500}[kind]), g(52, cents), g(54, 1 if looped else 0), g(58, key), g(53, s)] if True else 0
            if kind == "drum": gens.insert(3, g(56, 100))
            ibag += u(gn, 0); igen += b"".join(gens); gn += len(gens); bn += 1
    n = len(insts); phdr += nm("EOP") + u(0, 0, n) + struct.pack("<III", 0, 0, 0); pbag += u(n, 0); pgen += g(0, 0); inst += nm("EOI") + u(bn); ibag += u(gn, 0); igen += g(0, 0)
    shdr = b"".join(nm(a) + struct.pack("<IIIIIBbHH", s, e, l0, l1, SR, k, 0, 0, 1) for a, s, e, l0, l1, k in sh) + nm("EOS") + struct.pack("<IIIIIBbHH", 0, 0, 0, 0, 0, 0, 0, 0, 0)
    info = b"INFO" + ck(b"ifil", u(2, 1)) + ck(b"isng", b"EMU8000\0") + ck(b"INAM", b"VSCO 2 CE (CC0)\0"); smpl = ck(b"smpl", np.concatenate(data).tobytes())
    pdta = b"pdta" + ck(b"phdr", phdr) + ck(b"pbag", pbag) + ck(b"pmod", b"\0" * 10) + ck(b"pgen", pgen) + ck(b"inst", inst) + ck(b"ibag", ibag) + ck(b"imod", b"\0" * 10) + ck(b"igen", igen) + ck(b"shdr", shdr)
    riff = b"sfbk" + ck(b"LIST", info) + ck(b"LIST", b"sdta" + smpl) + ck(b"LIST", pdta); open(SF2, "wb").write(ck(b"RIFF", riff)); print("\n", len(riff) // 1000000, "MB")


if __name__ == "__main__": main()
