"""Reading, cutting, mixing and writing sounds. Run by Blender, which reads mp3 and writes ogg."""
import pathlib
import sys
import wave

import aud
import numpy as np

SOURCE, ROOT = (pathlib.Path(a) for a in sys.argv[sys.argv.index("--") + 1:][:2])
OUT, RATE = ROOT / "audio", 44100
rng = np.random.default_rng(4)


def take(number, start, end, fade_in=0.004, fade_out=0.08, peak=0.9):
    x = aud.Sound.file(str(SOURCE / f"{number}.mp3")).limit(start, end).resample(RATE, 1).data().mean(1)
    return shape(x, fade_in, fade_out, peak)


def shape(x, fade_in, fade_out, peak):
    x = x - x.mean()
    a, b = int(fade_in * RATE), int(fade_out * RATE)
    x[:a] *= np.linspace(0, 1, a)
    x[-b:] *= np.linspace(1, 0, b) ** 1.5
    return x / max(1e-6, abs(x).max()) * peak


def mix(*parts):
    """(sound, seconds from the start, volume)"""
    x = np.zeros(max(int(t * RATE) + len(s) for s, t, _ in parts))
    for s, t, v in parts:
        x[int(t * RATE):int(t * RATE) + len(s)] += s * v
    return np.tanh(x * 1.1) / np.tanh(1.1) if abs(x).max() > 0.98 else x


def low_pass(x, hz):
    size = 2 ** int(np.ceil(np.log2(len(x) + 1)))      # powers of two are much faster
    f = np.fft.rfftfreq(size, 1 / RATE)
    return np.fft.irfft(np.fft.rfft(x, size) / np.sqrt(1 + (f / hz) ** 6), size)[:len(x)]


def high_pass(x, hz):
    return x - low_pass(x, hz)


def pluck(hz, seconds, soft=0.5):
    """A plucked string (Karplus-Strong), close to an oud."""
    n, count = int(RATE / hz), int(seconds * RATE)
    line, out = low_pass(rng.uniform(-1, 1, max(n, 8)), 3200), np.zeros(count)
    for i in range(count):
        out[i] = line[i % n]
        line[i % n] = 0.997 * (soft * line[i % n] + (1 - soft) * line[(i + 1) % n])
    return shape(out, 0.002, 0.1, 0.8)


def phrase(notes, step):
    return mix(*[(pluck(147 * 2 ** (k / 12), 0.9 if i < len(notes) - 1 else 1.7), i * step, 0.7) for i, k in enumerate(notes)])


def ringing(partials, seconds, decay):
    t = np.arange(int(seconds * RATE)) / RATE
    return sum(np.sin(2 * np.pi * f * t) * a * np.exp(-t * decay * (1 + 0.4 * i)) for i, (f, a) in enumerate(partials))


def save(name, x):
    data = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(str(OUT / f"{name}.wav"), "wb") as f:
        f.setnchannels(1), f.setsampwidth(2), f.setframerate(RATE)
        f.writeframes(data.tobytes())


def loop(name, x, cross=3.0, level=0.09):
    """Ends where it starts, so the repeat is not heard, with an even loudness."""
    block = RATE // 2
    total = np.cumsum(np.pad(x ** 2, (block * 2, block * 2), "reflect"))
    loud = np.sqrt((total[block * 4 - 1:] - np.pad(total[:-block * 4], (1, 0)))[:len(x)] / (block * 4) + 1e-7)
    x = x * np.clip(level / loud, 0.25, 4.0)
    n = int(cross * RATE)
    t = np.linspace(0, np.pi / 2, n)
    x[:n] = x[:n] * np.sin(t) + x[-n:] * np.cos(t)
    x = np.tanh(x[:-n] * 1.4) / 1.4
    temporary = OUT / f"{name}_tmp.wav"
    save(f"{name}_tmp", x)
    aud.Sound.file(str(temporary)).write(str(OUT / f"{name}.ogg"), RATE, 1, aud.FORMAT_S16, aud.CONTAINER_OGG, aud.CODEC_VORBIS, 112000)
    temporary.unlink()
