"""Draws the faces of the 1, 5 and 10 dirham coins, as our own design.

python make_coin_textures.py <project folder>        (needs pillow, numpy, scipy, arabic-reshaper, python-bidi)

Metals, sizes, figures and words follow the real value sides (Bank Al-Maghrib, 2011 and 2023
series): 1 DH in silver with zellige, 5 DH with a golden heart in a silver ring, 10 DH with a
silver heart in a golden ring and a kasbah. The King's portrait, the coat of arms and the
mosque are left out on purpose. For each coin: colour, normal map and roughness.
"""
import math
import pathlib
import sys

import arabic_reshaper
import numpy as np
from bidi.algorithm import get_display
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

ROOT = pathlib.Path(sys.argv[1])
OUT = ROOT / "props/coins"
N, OUTPUT = 2048, 1024
C = N / 2
RESHAPE = arabic_reshaper.ArabicReshaper({"use_unshaped_instead_of_isolated": True})
ARABIC = FIGURES = ROOT / "ui/fonts/Lalezar-Regular.ttf"
SILVER, GOLD = np.array([0.80, 0.80, 0.79]), np.array([0.95, 0.70, 0.30])


def layer():
    im = Image.new("L", (N, N), 0)
    return im, ImageDraw.Draw(im)


def words(text, size, font=ARABIC, arabic=True):
    f = ImageFont.truetype(str(font), size)
    t = get_display(RESHAPE.reshape(text)) if arabic else text
    box = f.getbbox(t)
    im = Image.new("L", (box[2] - box[0] + 20, box[3] - box[1] + 20), 0)
    ImageDraw.Draw(im).text((10 - box[0], 10 - box[1]), t, font=f, fill=255)
    return np.asarray(im, dtype=np.float32) / 255


def bent(text, size, radius, middle, font=ARABIC, arabic=True, below=True):
    """Text along a circle. `middle` in degrees, 0 on the right, 90 at the bottom."""
    t = words(text, size, font, arabic)
    h, w = t.shape
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    r, a = np.hypot(xx - C, yy - C), np.degrees(np.arctan2(yy - C, xx - C))
    d = (a - middle + 180) % 360 - 180
    along = np.radians(d) * radius
    if below:
        u, v = w / 2 - along, r - radius + h / 2
    else:
        u, v = w / 2 + along, radius - r + h / 2
    return ndimage.map_coordinates(t, [v, u], order=1, cval=0.0)


def zellige(d, x, y, r, points, turn=0.0):
    """A star of zellige with its ring of petals and small tiles, each cut separately."""
    p = lambda a, k: (x + math.cos(a) * r * k, y + math.sin(a) * r * k)
    d.polygon([p(turn + i * math.pi / points, 0.30 if i % 2 == 0 else 0.18) for i in range(2 * points)], fill=255)
    for i in range(points):
        a, s = turn + 2 * math.pi * i / points, math.pi / points
        d.polygon([p(a, 0.36), p(a + s * 0.62, 0.50), p(a + s * 0.62, 0.70), p(a, 0.86), p(a - s * 0.62, 0.70), p(a - s * 0.62, 0.50)], fill=255)
        d.polygon([p(a, 0.46), p(a + s * 0.36, 0.55), p(a + s * 0.36, 0.67), p(a, 0.76), p(a - s * 0.36, 0.67), p(a - s * 0.36, 0.55)], fill=90)
        b = a + s
        d.polygon([p(b, 0.62), p(b + s * 0.30, 0.80), p(b, 0.98), p(b - s * 0.30, 0.80)], fill=255)


def star(d, x, y, r):
    """The five-pointed star, drawn as a ribbon."""
    p = [(x + r * math.sin(2 * math.pi * i * 2 / 5), y - r * math.cos(2 * math.pi * i * 2 / 5)) for i in range(5)]
    d.line(p + [p[0], p[1]], fill=255, width=max(3, round(r * 0.16)), joint="curve")


def palm(d, x, y, h, lean):
    top = (x + lean * h * 0.25, y - h)
    d.ellipse([top[0] - h * 0.36, top[1] - h * 0.32, top[0] + h * 0.36, top[1] + h * 0.26], fill=20)
    d.line([(x, y), (x + lean * h * 0.08, y - h * 0.5), top], fill=20, width=round(h * 0.13), joint="curve")
    d.line([(x, y), (x + lean * h * 0.08, y - h * 0.5), top], fill=255, width=round(h * 0.06), joint="curve")
    for i in range(11):
        a = math.pi * (0.02 + 0.096 * i)
        pts = [(top[0] - math.cos(a) * h * 0.46 * t, top[1] - math.sin(a) * h * 0.36 * t + 0.42 * h * t * t) for t in (0, 0.3, 0.6, 0.85, 1)]
        d.line(pts, fill=255, width=round(h * 0.035), joint="curve")


def kasbah(d, x, y, k):
    """Towers of rammed earth with crenels, as at Kalaat M'Gouna."""
    for tx, w, h in ((-1.0, 0.42, 1.5), (-0.55, 0.7, 1.05), (0.15, 0.46, 1.75), (0.62, 0.62, 1.2)):
        x0, x1, top = x + tx * k, x + (tx + w) * k, y - h * k
        d.polygon([(x0 - 0.03 * k, y), (x1 + 0.03 * k, y), (x1, top), (x0, top)], fill=205)
        n = 4 if w > 0.5 else 3
        for i in range(n):
            a = x0 + (x1 - x0) * i / n
            b = a + (x1 - x0) / n * 0.62
            d.polygon([(a, top), (b, top), (b, top - 0.10 * k), ((a + b) / 2, top - 0.17 * k), (a, top - 0.10 * k)], fill=205)
        for row in range(2 if h < 1.3 else 3):
            for i in range(2):
                wx, wy = x0 + (x1 - x0) * (0.27 + 0.36 * i), top + (0.2 + 0.3 * row) * k
                d.rectangle([wx, wy, wx + 0.07 * k, wy + 0.13 * k], fill=40)
        d.line([(x0, top + 0.09 * k), (x1, top + 0.09 * k)], fill=70, width=5)


def gate(d, x, y, k):
    """A monumental gate of the medina: horseshoe arch, crenels, two small doors."""
    d.rectangle([x - 1.05 * k, y - 1.35 * k, x + 1.05 * k, y], fill=205)
    for i in range(9):
        a = x - 1.05 * k + i * 0.238 * k
        d.polygon([(a, y - 1.35 * k), (a + 0.16 * k, y - 1.35 * k), (a + 0.16 * k, y - 1.45 * k), (a + 0.08 * k, y - 1.53 * k), (a, y - 1.45 * k)], fill=205)
    for cx, r, base in ((0, 0.40, 0.55), (-0.76, 0.17, 0.42), (0.76, 0.17, 0.42)):
        q = [x + cx * k, y - base * k]
        d.ellipse([q[0] - r * 1.28 * k, q[1] - r * 1.28 * k, q[0] + r * 1.28 * k, q[1] + r * 1.28 * k], fill=255)
        d.ellipse([q[0] - r * k, q[1] - r * k, q[0] + r * k, q[1] + r * k], fill=25)
        d.rectangle([q[0] - r * 0.86 * k, q[1], q[0] + r * 0.86 * k, y], fill=25)
    d.rectangle([x - 1.05 * k, y - 1.24 * k, x + 1.05 * k, y - 1.19 * k], fill=255)


def coin(value, core, ring, split, draw):
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    r = np.hypot(xx - C, yy - C) / C
    im, d = layer()
    relief = draw(d)
    relief = np.maximum(np.asarray(im, dtype=np.float32) / 255 * 0.9, relief)
    # Beads inside the raised rim, as struck coins have.
    height = relief * 9.0 * (r < 0.90)
    rim = np.clip((r - 0.915) / 0.02, 0, 1)
    height += rim * 14.0
    height = ndimage.gaussian_filter(height, 2.2)
    rng = np.random.default_rng(value)
    scratches = ndimage.gaussian_filter(rng.normal(0, 1, (N, N)), (0.6, 7)) + ndimage.gaussian_filter(rng.normal(0, 1, (N, N)), (9, 0.6))
    height += scratches * 0.9
    gy, gx = np.gradient(height)
    normal = np.dstack([-gx, gy, np.ones_like(gx) * 1.35])
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    metal = np.where((r < split)[..., None], core, ring) if split else np.broadcast_to(ring, (N, N, 3))
    # Dirt stays in the hollows; the raised parts are polished by fingers.
    hollow = np.clip(ndimage.gaussian_filter(height, 14) - height, 0, 9) / 9
    shade = 0.86 + 0.16 * relief - 0.42 * hollow + 0.03 * scratches
    if split:
        shade *= 1 - 0.45 * np.exp(-((r - split) / 0.004) ** 2)
    colour = np.clip(metal * shade[..., None], 0, 1)
    rough = np.clip(0.30 - 0.13 * relief + 0.25 * hollow + 0.05 * scratches, 0.1, 0.8)
    save = lambda a, name: Image.fromarray((a * 255 + 0.5).astype(np.uint8)).resize((OUTPUT, OUTPUT), Image.LANCZOS).save(OUT / f"coin_{value}{name}.png")
    save(colour, "")
    save(normal * 0.5 + 0.5, "_normal")
    save(rough, "_rough")


def add(*layers):
    out = np.zeros((N, N), np.float32)
    for a in layers:
        out = np.maximum(out, a)
    return out


def at(text, size, x, y, font=FIGURES, arabic=False):
    t = words(text, size, font, arabic)
    out = np.zeros((N, N), np.float32)
    x0, y0 = int(x - t.shape[1] / 2), int(y - t.shape[0] / 2)
    out[y0:y0 + t.shape[0], x0:x0 + t.shape[1]] = t
    return out


def one(d):
    zellige(d, C - 600, C - 330, 320, 10)
    zellige(d, C - 650, C + 150, 270, 10, 0.1)
    zellige(d, C + 650, C + 100, 270, 10)
    zellige(d, C + 40, C - 210, 470, 12)
    star(d, C + 470, C - 330, 90)
    return add(at("1", 760, C, C + 520), bent("درهم", 250, 750, 47), bent("واحد", 250, 750, 133),
               bent("2023-1445", 120, 800, -108, FIGURES, False, False))


def five(d):
    for i in range(-6, 26):
        y = C - 860 + i * 56
        pts = [(x, y + 40 * math.sin(x / 120)) for x in range(int(C - 900), int(C + 60), 12)]
        pts = [p for p in pts if math.hypot(p[0] - C, p[1] - C) < C * 0.88]
        if len(pts) > 1:
            d.line(pts, fill=70, width=9)
    gate(d, C - 170, C + 330, 400)
    return add(at("5", 1150, C + 440, C - 20), bent("خمسة دراهم", 230, 790, 90), bent("2011-1432", 100, 800, 22, FIGURES, False))


def ten(d):
    kasbah(d, C - 300, C + 300, 420)
    palm(d, C - 640, C + 360, 520, -0.4)
    palm(d, C - 470, C + 400, 380, 0.5)
    d.line([(C - 760, C + 330), (C + 150, C + 330)], fill=200, width=14)
    return add(at("10", 900, C + 420, C - 90), bent("عشرة دراهم", 230, 790, 90), bent("2011-1432", 100, 800, 28, FIGURES, False))


coin(1, None, SILVER, 0, one)
coin(5, GOLD, SILVER, 0.70, five)
coin(10, SILVER, GOLD, 0.70, ten)
sheet = Image.new("RGB", (3 * 512, 1024))
for i, v in enumerate((1, 5, 10)):
    for j, k in enumerate(("", "_normal")):
        sheet.paste(Image.open(OUT / f"coin_{v}{k}.png").convert("RGB").resize((512, 512)), (512 * i, 512 * j))
if len(sys.argv) > 2:
    sheet.save(sys.argv[2])
