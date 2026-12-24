"""Makes the sounds of the wooden tops of the second round, from nothing: whirr, knocks, string, fall.

python make_top_sounds.py <project folder>      (needs numpy)
"""
import pathlib
import sys
import wave

import numpy as np

OUT, RATE = pathlib.Path(sys.argv[1]) / "audio", 44100
rng = np.random.default_rng(8)


def save(name, x, peak=0.85):
    x = x / abs(x).max() * peak
    with wave.open(str(OUT / f"{name}.wav"), "wb") as f:
        f.setnchannels(1), f.setsampwidth(2), f.setframerate(RATE)
        f.writeframes((x * 32767).astype("<i2").tobytes())


def noise(seconds, low, high, tilt=0.0):
    """Noise between two frequencies. It repeats without a seam."""
    n = int(seconds * RATE)
    f = np.fft.rfftfreq(n, 1 / RATE)
    keep = 1 / (1 + (low / np.maximum(f, 1)) ** 8) / (1 + (f / high) ** 8) * np.maximum(f, 20.0) ** tilt
    return np.fft.irfft(np.fft.rfft(rng.normal(0, 1, n)) * keep, n)


def clock(seconds):
    return np.arange(int(seconds * RATE)) / RATE


def wood(hz, seconds=0.35, click=0.35, dull=1.0):
    """Hard wood against hard wood: a few short, uneven tones and a click."""
    t = clock(seconds)
    x = sum(a * np.sin(2 * np.pi * hz * k * t + i) * np.exp(-t * d * dull) for i, (k, a, d) in
            enumerate(((1.0, 1.0, 34), (1.62, 0.7, 48), (2.41, 0.5, 70), (3.37, 0.35, 95), (4.9, 0.2, 140))))
    return x + click * noise(seconds, 1500, 9000) / 0.35 * np.exp(-t * 260)


def put(length, *parts):
    x = np.zeros(int(length * RATE))
    for s, at, v in parts:
        i = int(at * RATE)
        s = s[:len(x) - i]
        x[i:i + len(s)] += s * v
    return x


def whirr():
    """Two seconds that loop: the air, the tip on the tile, and the uneven weight of the wood."""
    t, turns = clock(2.0), 13.0
    beat = 1 + 0.30 * np.sin(2 * np.pi * turns * t) + 0.12 * np.sin(2 * np.pi * turns * 2 * t + 0.7)
    hum = sum(a * np.sin(2 * np.pi * f * t + p) for f, a, p in ((104, 1.0, 0), (208, 0.45, 1), (312, 0.22, 2), (416, 0.10, 0.5), (143, 0.28, 1.4)))
    air, tip = noise(2.0, 250, 1100), noise(2.0, 2400, 6500)
    return beat * (0.42 * hum + 0.9 * air / air.std() * 0.30 + tip / tip.std() * 0.07)


def string_pulled():
    """The string leaves the wood: a rising rush, then the crack of its end."""
    t = clock(0.42)
    rush = noise(0.42, 500, 5200) / 0.1
    rush = rush / rush.std() * 0.25 * np.clip(t / 0.20, 0, 1) ** 2 * np.exp(-np.maximum(t - 0.22, 0) * 38)
    ticks = sum(put(0.42, (np.exp(-clock(0.012) * 500) * np.sin(2 * np.pi * 1700 * clock(0.012)), 0.20 * (1 - (1 - k / 11) ** 1.6), 0.35)) for k in range(11))
    crack = noise(0.42, 1800, 11000)
    return rush + ticks + put(0.42, (crack / crack.std() * np.exp(-t * 170), 0.23, 0.55))


def smash():
    """The iron tip splits the wood: a deep blow, a tearing crack, and pieces that rain on the tiles."""
    t = clock(1.9)
    blow = np.sin(2 * np.pi * (95 * t - 40 * t * t)) * np.exp(-t * 16)
    tear = noise(1.9, 700, 7000)
    tear = tear / tear.std() * np.exp(-t * 22) * (0.55 + 0.45 * np.sign(np.sin(2 * np.pi * 70 * t + 3 * np.sin(2 * np.pi * 23 * t))))
    cracks = [(wood(hz, 0.25, 0.8, 1.6), at, v) for hz, at, v in ((310, 0.0, 1.0), (470, 0.018, 0.8), (690, 0.041, 0.7), (880, 0.075, 0.5))]
    rain = [(wood(float(rng.uniform(620, 1500)), 0.16, 0.5, 2.0), 0.28 + 1.3 * (k / 16) ** 1.3 + float(rng.uniform(0, 0.05)), 0.42 * 0.88 ** k) for k in range(16)]
    return 1.1 * blow + 0.34 * tear + put(1.9, *cracks, *rain)


def fall():
    """Knocks on its side, rolls and rests."""
    hits, at, gap = [], 0.0, 0.16
    for i in range(9):
        hits.append((wood(520 + 45 * (i % 3), 0.3, 0.5, 1.2), at, 0.9 * 0.74 ** i))
        at, gap = at + gap, gap * 0.80
    t = clock(1.5)
    roll = noise(1.5, 180, 900)
    return put(1.5, *hits) + roll / roll.std() * 0.10 * np.exp(-t * 2.6) * (1 + 0.7 * np.sin(2 * np.pi * (9 * t - 2.4 * t * t)))


def turn_of_string():
    """One turn of the string pulled tight."""
    t = clock(0.13)
    x = noise(0.13, 700, 3600)
    return x / x.std() * np.sin(np.pi * np.clip(t / 0.13, 0, 1)) ** 2 * (0.6 + 0.4 * np.sin(2 * np.pi * 62 * t))


save("top_whirr", whirr(), 0.7)
save("top_knock_a", wood(760))
save("top_knock_b", wood(905, 0.3))
save("top_knock_c", wood(640, 0.4, 0.5))
save("top_string", string_pulled())
save("top_fall", fall())
save("top_wind", turn_of_string(), 0.6)
save("top_smash", smash(), 0.95)
print("BUILT 8 sounds")
