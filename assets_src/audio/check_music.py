"""Measures finished pieces, as nobody can listen here: python3 assets_src/audio/check_music.py game/assets picture.png H-T10 H-T11 ...
LUFS, true peak, range (loudest minus quietest 10 s), seam (jump at the loop against the usual jump, and level before against after), share of energy by band, attacks a second, brightness, width."""
import os, re, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..", "base")]
from places import place
import sound
from sound import SR
from orchestra import stereo, peak
BANDS = [(20, 80), (80, 250), (250, 800), (800, 2500), (2500, 6000), (6000, 16000)]


def spec(x, n=4096, hop=1024):
    m = x.mean(1); w = np.hanning(n); k = (len(m) - n) // hop; return np.stack([np.abs(np.fft.rfft(m[i * hop:i * hop + n] * w)) for i in range(k)]) ** 2


def measure(i, x):
    s = spec(x); f = np.fft.rfftfreq(4096, 1 / SR); tot = s.sum(); share = [10 * np.log10(s[:, (f >= a) & (f < b)].sum() / tot) for a, b in BANDS]
    st = np.array([10 * np.log10((x[a:a + SR * 3] ** 2).mean() + 1e-9) for a in range(0, len(x) - SR * 3, SR)]); lo, hi = st.min(), st.max(); L = np.log10(s + 1e-3); flux = np.maximum(L[1:] - L[:-1], 0)[:, 4:900].mean(1); flux = flux - np.convolve(flux, np.ones(43) / 43, "same"); pk = (flux[1:-1] > flux[:-2]) & (flux[1:-1] > flux[2:]) & (flux[1:-1] > .035)
    d = np.abs(np.diff(x, axis=0)).max(1); jump = np.abs(x[0] - x[-1]).max() / np.percentile(d, 99.9); a, b = (10 * np.log10((y ** 2).mean() + 1e-9) for y in (x[-SR // 2:], x[:SR // 2])); l, r = x.T; side = 10 * np.log10(((l - r) ** 2).sum() / ((l + r) ** 2).sum())
    print(f"{i:6} {len(x) / SR:5.0f}s {sound.lufs(x):6.1f} LUFS peak {20 * np.log10(peak(x)):5.2f} range {hi - lo:4.1f} seam jump {jump:4.2f} level {b - a:+5.1f} dB bands {' '.join('%4.0f' % v for v in share)} attacks {pk.sum() / (len(x) / SR):4.1f}/s bright {np.sqrt((s.sum(0) * f ** 2).sum() / tot):5.0f} Hz side {side:5.1f}", flush=True); return s, st


def picture(rows, path):
    """One strip a piece: spectrogram from 40 Hz to 14 kHz (logarithmic) with loudness over time as a line."""
    from PIL import Image, ImageDraw
    W, H = 1500, 130; cols = 1 if len(rows) < 9 else 2; W = W if cols == 1 else 780; n = -(-len(rows) // cols); im = Image.new("RGB", (cols * (W + 10), n * (H + 22)), (16, 16, 22)); dr = ImageDraw.Draw(im); f = np.geomspace(40, 14000, H)
    ramp = np.array([(8, 8, 20), (50, 18, 90), (150, 40, 100), (230, 110, 50), (255, 235, 160)], float)
    for q, (name, s, st) in enumerate(rows):
        x0, y0 = q % cols * (W + 10), q // cols * (H + 22); edge = np.linspace(0, len(s), W + 1).astype(int); t = np.stack([s[a:max(b, a + 1)].mean(0) for a, b in zip(edge, edge[1:])]); v = 10 * np.log10(t + 1e-6); g = np.stack([np.interp(f, np.fft.rfftfreq(4096, 1 / SR), r) for r in v]).T[::-1]; g = g + 3.5 * np.log2(f[::-1] / 1000)[:, None]; g = np.clip((g - np.percentile(g, 99.7) + 62) / 62, 0, 1)
        im.paste(Image.fromarray(np.stack([np.interp(g, np.linspace(0, 1, 5), ramp[:, c]) for c in range(3)], 2).astype("u1")), (x0, y0 + 20)); dr.text((x0 + 4, y0 + 4), name, fill=(235, 235, 235)); p = [(x0 + i * W / len(st), y0 + 20 + H * np.clip((-6 - l) / 40, 0, 1)) for i, l in enumerate(st)]; dr.line(p, fill=(120, 255, 200), width=2)
    im.save(path)


if __name__ == "__main__":
    rows = []
    for i in sys.argv[3:]: x = stereo(place(i, "ogg", sys.argv[1]) if not os.path.exists(i) else i).astype(float); rows.append((os.path.basename(i),) + measure(os.path.basename(i)[:6], x))
    if sys.argv[2] != "-": picture(rows, sys.argv[2])
