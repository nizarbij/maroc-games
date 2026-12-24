"""The instruments of the game: guembri, qraqeb, bendir, ululations, and the clink of dirhams.

blender -b --factory-startup -P make_moroccan_sounds.py -- <folder of downloaded recordings> <project folder>
Recordings are public domain (CC0), listed in CREDITS.md.
"""
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from sound_tools import RATE, high_pass, loop, low_pass, mix, ringing, save, shape, take

GUEMBRI, QRAQEB, BENDIR, YOUYOU, BAG, SHAKE, COIN, SLAP = 403969, 553750, 140291, 213539, 565699, 565700, 396193, 444407


def onsets(x, count, apart=0.12):
    """The clearest strokes: loud just after, quiet just before."""
    step = RATE // 200
    e = np.sqrt(np.add.reduceat(x[:len(x) // step * step] ** 2, np.arange(0, len(x) // step * step, step)))
    rise = e[6:-6] - 2.0 * np.array([e[i:i + 5].max() for i in range(len(e) - 12)])
    found = []
    for i in np.argsort(-rise):
        if all(abs(i - f) > apart * 200 for f in found):
            found.append(int(i))
        if len(found) == count:
            break
    return [max(0, (i + 5) * step) for i in found]


# --- Music: 64 beats of guembri that come back to the same place, at 100 beats a minute.
guembri = take(GUEMBRI, 89.5, 89.5 + 38.4 + 0.25, fade_in=0.0001, fade_out=0.0001)
loop("guembri", high_pass(guembri, 45), cross=0.25, level=0.12)
castanets = take(QRAQEB, 34.25, 34.25 + 60 / 127 * 32 + 0.06, fade_in=0.0001, fade_out=0.0001)
loop("qraqeb", castanets, cross=0.06, level=0.10)

# --- Single strokes.
whole = take(QRAQEB, 0.0, 30.0)
strokes = [shape(high_pass(whole[i:i + int(0.16 * RATE)].copy(), 500), 0.001, 0.09, 0.8) for i in onsets(whole, 4)]
bendir = take(BENDIR, 0.0, 3.2)
first, second = (int(t * RATE) for t in (0.165, 1.985))
dum = shape(bendir[first:first + int(0.65 * RATE)].copy(), 0.001, 0.3, 0.95)
tek = shape(bendir[second:second + int(0.30 * RATE)].copy(), 0.001, 0.15, 0.75)

# --- Dirhams: real coins, with the ring of a small nickel disc, then of heavier ones.
clink = take(COIN, 0.0, 0.2, fade_out=0.05, peak=0.7)
bag = take(BAG, 0.72, 0.95, fade_out=0.08, peak=0.7)
shake = take(SHAKE, 0.20, 1.10, fade_out=0.15, peak=0.7)


def ring(hz, seconds, decay):
    """A free disc: its modes are not in a musical series, that is what sounds like a coin."""
    return shape(ringing([(hz, 1.0), (hz * 1.006, 0.6), (hz * 1.73, 0.5), (hz * 2.33, 0.35), (hz * 3.91, 0.2)], seconds, decay), 0.001, 0.05, 0.5)


save("dirham_1", mix((clink, 0, 0.8), (ring(6300, 0.32, 13), 0.002, 0.55)))
save("dirham_5", mix((clink, 0, 0.7), (ring(5200, 0.45, 9), 0.002, 0.6), (clink, 0.085, 0.5), (ring(5900, 0.35, 11), 0.087, 0.45), (bag, 0.02, 0.35)))
save("dirham_10", mix((shake, 0, 0.6), (ring(4300, 0.75, 6), 0.002, 0.6), (clink, 0.0, 0.6), (ring(5350, 0.55, 8), 0.11, 0.5), (clink, 0.11, 0.5), (ring(6450, 0.5, 9), 0.22, 0.45)))
for i, stroke in enumerate(strokes[:3]):
    save(f"qraqeb_{'abc'[i]}", stroke * (1.0, 0.75, 0.6)[i])

# --- The ululation of the women at a wedding: only for good news.
youyou = lambda start, end, out=0.35: high_pass(take(YOUYOU, start, end, fade_in=0.05, fade_out=out), 250)
beat = 0.29
groove = [(dum, 0, 0.9), (tek, 1, 0.6), (tek, 1.5, 0.5), (dum, 2, 0.8), (tek, 3, 0.7)]
pattern = lambda bars, at=0.0: [(s, at + (bar * 4 + t) * beat, v) for bar in range(bars) for s, t, v in groove]
hands = lambda bars, at=0.0: [(strokes[k % 3], at + k * beat / 2, 0.40 if k % 4 else 0.6) for k in range(bars * 8)]
save("served", mix((youyou(0.62, 2.7), 0.0, 0.6), *pattern(1), (dum, 4 * beat, 0.95), *hands(1)))
save("won", mix((youyou(14.3, 19.4, 0.8), 0.25, 0.65), (youyou(8.0, 13.4, 0.8), 0.7, 0.35), *pattern(4), (dum, 16 * beat, 1.0), *hands(4)))
save("baraka", mix((youyou(26.75, 28.4), 0.05, 0.45), *[(strokes[k % 3], k * 0.075, 0.25 + 0.05 * k) for k in range(12)], (dum, 0.9, 1.0), (dum, 0.0, 0.7)))
save("start", mix((dum, 0, 0.9), (tek, beat, 0.7), (tek, beat * 1.5, 0.6), (dum, beat * 2, 0.9), (dum, beat * 3, 1.0), *hands(1)))
low = [shape(low_pass(dum, 900 - 170 * i), 0.001, 0.3, 0.9) for i in range(3)]
last = take(GUEMBRI, 103.0, 105.2, fade_out=0.9)
save("lost", mix((low[0], 0, 0.9), (low[1], 0.34, 0.9), (low[2], 0.74, 1.0), (low_pass(last, 700), 0.74, 0.7)))
save("found", mix((take(SLAP, 0.0, 0.35, fade_out=0.15, peak=0.5), 0, 0.5), (tek, 0.0, 0.7), (tek, 0.11, 0.8), (strokes[0], 0.11, 0.4)))
print("BUILT Moroccan sounds")
