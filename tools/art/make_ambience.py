"""Turn the two street recordings supplied by the owner into calm loops without a seam.

python make_ambience.py <folder with casa.wav and jemaa.wav> <output folder>
"""
import pathlib
import sys

import numpy as np
from scipy.io import wavfile
from scipy.ndimage import uniform_filter1d
from scipy.signal import butter, sosfiltfilt

RATE = 44100
SOURCE, OUT = map(pathlib.Path, sys.argv[1:3])


def read(name):
    sound = wavfile.read(SOURCE / f"{name}.wav")[1].astype(np.float64)
    return sosfiltfilt(butter(2, 90, "high", fs=RATE, output="sos"), sound, axis=0)


def even(sound, seconds, most, share):
    """Bring loud and quiet moments closer together: `share` 1 makes them equal."""
    level = np.sqrt(uniform_filter1d((sound ** 2).mean(1), int(seconds * RATE)) + 1e-9)
    gain = np.clip((np.sqrt((sound ** 2).mean()) / level) ** share, 1 / most, most)
    for _ in range(3):
        gain = uniform_filter1d(gain, int(seconds * RATE / 2))
    return sound * gain[:, None]


def chain(sound, parts, cross):
    """Play parts of the recording one after the other, each melting into the next, in a ring."""
    n = int(cross * RATE)
    up = np.sin(np.linspace(0, np.pi / 2, n))[:, None]
    total = sum(int((b - a) * RATE) - n for a, b in parts)
    out, at = np.zeros((total, 2)), 0
    for a, b in parts:
        piece = sound[int(a * RATE):int(a * RATE) + int((b - a) * RATE)].copy()
        piece[:n] *= up
        piece[-n:] *= up[::-1]
        where = (at + np.arange(len(piece))) % total
        out[where] += piece
        at += len(piece) - n
    return out


def save(name, sound, db):
    sound = sound * 10 ** (db / 20) / np.sqrt((sound ** 2).mean())
    sound = np.tanh(sound / 0.7) * 0.7
    wavfile.write(OUT / f"{name}.wav", RATE, (sound * 32767).astype(np.int16))
    print(name, len(sound) / RATE, "s, peak", np.abs(sound).max())


casa = even(read("casa"), 0.6, 2.5, 0.5)
save("casa_street", chain(casa, [(0.2, 26), (6, 17), (1, 13), (18.5, 26), (3, 16)], 2.0), -24)
jemaa = even(read("jemaa"), 0.5, 8.0, 0.8)
save("jemaa_el_fna", chain(jemaa, [(1, 204)], 5.0), -24)
