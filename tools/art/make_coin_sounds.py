"""The soft "cash in" sound of the dirhams, one for each coin: a light clink of metal, then a
small warm bell that fades away. The notes belong together, so that a line of coins sounds
like a tune over the music. Everything is computed: no recording is used.

python make_coin_sounds.py <project folder>
"""
import pathlib
import sys
import wave

import numpy as np

RATE = 44100
OUT = pathlib.Path(sys.argv[1]) / "audio"
# The music (nawba al-Istihlal) turns around G and D, 19 cents under the modern tuning: measured on
# the recording. The coins use the same two notes.
TUNING = 2 ** (-19 / 1200)
D, G, D2 = 587.33 * TUNING, 783.99 * TUNING, 1174.66 * TUNING


def bell(note, seconds, loud):
    """A round tone: few overtones, a soft start, a long fade."""
    t = np.arange(int(RATE * seconds)) / RATE
    tone = sum(part * np.sin(2 * np.pi * note * ratio * t) * np.exp(-t * fade)
               for ratio, part, fade in ((1.0, 1.0, 5.0), (2.0, 0.28, 8.0), (3.01, 0.10, 14.0), (4.2, 0.04, 22.0)))
    return loud * tone * (1 - np.exp(-t / 0.004))


def clink(loud):
    """Two coins that touch."""
    t = np.arange(int(RATE * 0.12)) / RATE
    tone = sum(np.sin(2 * np.pi * f * t + f) * np.exp(-t * k) for f, k in ((3150, 55), (4870, 70), (6420, 90)))
    return loud * tone / 3 * (1 - np.exp(-t / 0.0015))


def save(name, *parts):
    end = max(int(at * RATE) + len(sound) for at, sound in parts)
    out = np.zeros(end)
    for at, sound in parts:
        i = int(at * RATE)
        out[i:i + len(sound)] += sound
    fade = int(RATE * 0.25)
    out[-fade:] *= np.linspace(1, 0, fade) ** 2
    out *= 0.5 / np.abs(out).max()
    with wave.open(str(OUT / f"{name}.wav"), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes((out * 32767).astype("<i2").tobytes())


save("cash_1", (0, clink(0.35)), (0.012, bell(G, 0.7, 0.8)))
save("cash_5", (0, clink(0.4)), (0.012, bell(G, 0.8, 0.7)), (0.09, bell(D2, 1.0, 0.8)))
save("cash_10", (0, clink(0.45)), (0.012, bell(D, 1.0, 0.7)), (0.08, bell(G, 1.0, 0.7)), (0.07, clink(0.3)), (0.16, bell(D2, 1.4, 0.8)))
