"""Synthesises the horn and the bump, so no recording is needed.

python make_sounds.py <project folder>      (needs numpy)
"""
import pathlib
import sys
import wave

import numpy as np

OUT = pathlib.Path(sys.argv[1]) / "audio"
OUT.mkdir(exist_ok=True)
RATE = 44100


def save(name, a):
    a = (a / np.abs(a).max() * 0.85 * 32767).astype("<i2")
    with wave.open(str(OUT / name), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(a.tobytes())


def horn():
    """Two short beeps of a small car: two reeds a third apart, rich in harmonics."""
    t = np.arange(int(RATE * 0.62)) / RATE
    tone = sum(np.sin(2 * np.pi * f * k * t + k) / k ** 1.1 for f in (415, 520) for k in range(1, 9))
    gate = lambda a, b: np.clip((t - a) / 0.012, 0, 1) * np.clip((b - t) / 0.03, 0, 1)
    return np.tanh(tone * 0.8) * (gate(0.0, 0.17) + gate(0.25, 0.6))


def bump():
    """A soft thud with a rattle, comic rather than violent."""
    t = np.arange(int(RATE * 0.35)) / RATE
    noise = np.random.default_rng(3).normal(size=len(t))
    noise = np.convolve(noise, np.ones(18) / 18, "same")
    return np.sin(2 * np.pi * (70 * t + 40 * (1 - np.exp(-t * 18)) / 18)) * np.exp(-t * 14) + noise * 1.4 * np.exp(-t * 26)


save("horn.wav", horn())
save("bump.wav", bump())
