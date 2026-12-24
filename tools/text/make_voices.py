"""Turns spoken Darija lines into voices of the street.

python make_voices.py <project> <folder of spoken lines> [id ...]      (needs praat-parselmouth, numpy, scipy)

speak_darija.py speaks the lines first. Praat then moves the pitch and the length of the throat a little, so
that the same speaker gives a youth, a child or an old man, and the narrow street answers from both walls.
A recording of your own named audio/darija/own/<id>.wav is always used instead of the machine's.
"""
import json
import pathlib
import sys

import numpy as np
import parselmouth
from parselmouth.praat import call
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

ROOT, SPOKEN, ONLY = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), sys.argv[3:]
OUT = ROOT / "audio/darija"
OUT.mkdir(parents=True, exist_ok=True)
#            throat, pitch times, range times, pace
WHO = {"man": (1.0, 1.06, 1.25, 1.0), "simo": (1.0, 1.06, 1.25, 1.05), "young": (1.05, 1.12, 1.25, 1.06), "old": (0.96, 0.95, 1.15, 0.93),
       "woman": (1.0, 1.05, 1.2, 1.02), "kid": (1.17, 1.28, 1.25, 1.06)}
# Seconds after which each wall answers, and how loud.
WALLS = ((0.019, 0.13), (0.033, 0.10), (0.057, 0.07), (0.088, 0.045), (0.131, 0.03))
LOUDNESS = 0.14


def band(x, rate, kind, hz):
    return sosfilt(butter(2, hz, kind, fs=rate, output="sos"), x)


def even_out(x, rate, strength=0.45):
    """Brings soft syllables closer to loud ones, as in a shout, without distorting them."""
    level = np.sqrt(np.maximum(band(x * x, rate, "lowpass", 9), 1e-7))
    loud = np.percentile(level, 90)
    return x * np.minimum((loud / np.maximum(level, loud * 0.08)) ** strength, 3.0)


lines = json.loads((ROOT / "tools/text/darija.json").read_text(encoding="utf-8"))
made = 0
for path in sorted(SPOKEN.glob("*.wav")):
    name, take = path.stem.split("#")
    if name not in lines or ONLY and name not in ONLY:
        continue
    rate, x = wavfile.read(path)
    x = x.astype(np.float64) / (32768 if x.dtype == np.int16 else 1)
    throat, higher, spread, pace = WHO[lines[name][2]]
    sound = parselmouth.Sound(x, rate)
    middle = call(sound.to_pitch(), "Get quantile", 0, 0, 0.5, "Hertz")
    x = call(sound, "Change gender", 75, 500, throat, middle * higher if middle == middle else 0, spread, 1.0 / pace).values[0]
    loud = np.flatnonzero(np.abs(x) > 0.03 * np.abs(x).max())
    x = x[max(0, loud[0] - 500):loud[-1] + 1600]
    x = even_out(band(x, rate, "highpass", 110), rate)
    x = x + 0.35 * band(x, rate, "highpass", 2500)
    tail = np.zeros(len(x) + int(0.22 * rate))
    tail[:len(x)] = x
    dull = band(x, rate, "lowpass", 4200)
    for seconds, share in WALLS:
        k = int(seconds * rate)
        tail[k:k + len(x)] += dull * share
    tail[:200] *= np.linspace(0, 1, 200)
    tail[-1500:] *= np.linspace(1, 0, 1500)
    tail *= LOUDNESS / np.sqrt(np.mean(tail[:len(x)] ** 2))
    # Only the rare peaks are rounded.
    top = np.abs(tail) > 0.7
    tail[top] = np.sign(tail[top]) * (0.7 + 0.28 * np.tanh((np.abs(tail[top]) - 0.7) / 0.28))
    out = OUT / (f"{name}.wav" if take == "1" else f"{name}_{take}.wav")
    wavfile.write(out, rate, (tail * 32000).astype(np.int16))
    made += 1
print("BUILT", made, "voices")
