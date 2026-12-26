"""Shared sound helpers: reading, trimming and equal loudness."""
import re, subprocess
import numpy as np

SR = 44100
MUSIC_LUFS, SHORT_DB = -16.0, -15.0  # one loudness for all music, one for all short sounds; the game mixes from there


def read(path, sr=SR):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, "<f4").astype(float)


def band(x, lo=None, hi=None, sr=SR):
    f = np.fft.rfftfreq(2 * len(x), 1 / sr) + 1e-6
    g = np.ones_like(f)
    if lo: g /= np.sqrt(1 + (lo / f) ** 4)
    if hi: g /= np.sqrt(1 + (f / hi) ** 4)
    return np.fft.irfft(np.fft.rfft(x, 2 * len(x)) * g)[:len(x)]


def loudest(x, sr=SR, window=.1):
    """Level in dB of the loudest 0.1 s as the ear weighs it: little bass, more presence (close to the K curve)."""
    y = band(x, 90, None, sr)
    y = y + .58 * band(x, 1500, None, sr)
    n = min(int(window * sr), len(y))
    c = np.cumsum(np.concatenate([[0], y ** 2]))
    return 10 * np.log10((c[n:] - c[:-n]).max() / n + 1e-12)


def limit(x, top=.89, sr=SR):
    """Look-ahead peak limiter: turns peaks down smoothly instead of clipping them."""
    need = np.minimum(1, top / np.maximum(np.abs(x), 1e-9))
    n = int(.004 * sr)
    pad = np.pad(need, (n, n), mode="edge")
    low = np.lib.stride_tricks.sliding_window_view(pad, 2 * n + 1).min(1)
    k = np.hanning(n + 2)[1:-1]
    return x * np.minimum(np.convolve(np.pad(low, (n // 2, n - 1 - n // 2), mode="edge"), k / k.sum(), "valid"), need)


def level(x, sr=SR, target=SHORT_DB):
    """Equal loudness for short sounds."""
    for _ in range(3):
        x = limit(x * 10 ** ((target - loudest(x, sr)) / 20), sr=sr)
    return x


def lufs(x, sr=SR):
    """Integrated loudness (EBU R128) of a mono or stereo array."""
    x = np.asarray(x)
    e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-f", "f32le", "-ar", str(sr), "-ac", str(1 if x.ndim == 1 else x.shape[1]), "-i", "-", "-af", "ebur128", "-f", "null", "-"],
                       input=x.astype("<f4").tobytes(), capture_output=True).stderr.decode()
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", e)[-1])


def write(x, path, sr=SR, quality=5):
    x = np.asarray(x)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(sr), "-ac", str(1 if x.ndim == 1 else x.shape[1]), "-i", "-", "-ar", str(SR), "-c:a", "libvorbis", "-q:a", str(quality), path],
                   input=x.astype("<f4").tobytes(), check=True)
