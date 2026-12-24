"""Joins the drawn creatures into maps/derb/textures/stickers.png, with their coloured grounds and
the three gum wrappers of the backs, and paints the cement of the derb.

python make_sticker_sheet.py <project folder> <folder of make_stickers.py> [sheet] [cement]
"""
import math
import pathlib
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter

ROOT, WORK = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
WHAT = sys.argv[3:] or ["sheet", "cement"]
OUT = ROOT / "maps/derb/textures"
OUT.mkdir(parents=True, exist_ok=True)
N = 512
GROUNDS = [((250, 200, 90), (214, 84, 40)), ((190, 236, 130), (40, 130, 70)), ((130, 220, 246), (20, 95, 170)), ((252, 178, 140), (190, 50, 95)), ((140, 232, 206), (10, 115, 120)), ((160, 206, 255), (45, 85, 190)),
           ((255, 220, 110), (225, 105, 20)), ((252, 160, 186), (170, 30, 85)), ((196, 160, 252), (85, 45, 175)), ((184, 242, 150), (30, 135, 70)), ((252, 160, 110), (185, 45, 35)), ((255, 206, 100), (200, 85, 150))]


def soft(size, box, radius, scale=4):
    m = Image.new("L", (size * scale, size * scale), 0)
    ImageDraw.Draw(m).rounded_rectangle([v * scale for v in box], radius * scale, fill=255)
    return m.resize((size, size), Image.LANCZOS)


def rays(light, dark, count=14):
    y, x = np.mgrid[0:N, 0:N].astype(np.float32)
    x, y = (x - N / 2) / (N / 2), (y - N * 0.54) / (N / 2)
    r, a = np.hypot(x, y), np.arctan2(y, x)
    beam = np.clip(np.sin(a * count) * 6, -1, 1) * 0.5 + 0.5
    t = np.clip(r * 0.85, 0, 1)[..., None]
    base = np.array(light) * (1 - t) + np.array(dark) * t
    base += (beam * np.clip(r * 1.2, 0, 1) * 20)[..., None]
    # Printed dots in the corners, like the stickers of the chewing gum.
    dots = (np.hypot((x * 13) % 1 - 0.5, (y * 13) % 1 - 0.5) < np.clip(r - 0.75, 0, 0.6) * 0.8)
    base += (dots * 26)[..., None]
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))


def star(d, x, y, r, fill, line=None):
    p = [(x + math.sin(i * math.pi / 5) * (r if i % 2 == 0 else r * 0.45), y - math.cos(i * math.pi / 5) * (r if i % 2 == 0 else r * 0.45)) for i in range(10)]
    d.polygon(p, fill=fill, outline=line, width=3)


def creature(i):
    card = Image.new("RGB", (N, N), (250, 248, 242))
    card.paste(rays(*GROUNDS[i]), (0, 0), soft(N, (22, 22, N - 22, N - 22), 34))
    a = Image.open(WORK / f"beast_{i:02d}.png").convert("RGBA")
    a = a.crop(a.getbbox())
    k = min(404 / a.width, 410 / a.height)
    a = a.resize((round(a.width * k), round(a.height * k)), Image.LANCZOS)
    mask = a.getchannel("A")
    rgb = Image.fromarray(np.clip((np.asarray(a.convert("RGB")).astype(np.float32) / 255) ** 0.92 * 255 * 1.22, 0, 255).astype(np.uint8))
    rgb = ImageEnhance.Color(rgb).enhance(1.35)
    at = ((N - a.width) // 2, N - 46 - a.height)
    # White cut line around it, then its shadow.
    full = Image.new("L", (N, N), 0)
    full.paste(mask, at)
    fat = full.filter(ImageFilter.MaxFilter(13)).filter(ImageFilter.GaussianBlur(1.2))
    shade = ImageChops.offset(fat, 6, 9).filter(ImageFilter.GaussianBlur(6))
    card.paste((30, 15, 30), (0, 0), shade.point(lambda v: int(v * 0.35)))
    card.paste((255, 255, 255), (0, 0), fat)
    card.paste(rgb, at, mask)
    # Never over the paper edge.
    edge = Image.new("RGB", (N, N), (250, 248, 242))
    return Image.composite(card, edge, soft(N, (22, 22, N - 22, N - 22), 34))


def wrapper(kind):
    """The cover of the gum, an invented one: waves, a bubble and stars, no word."""
    a, b, c = [((236, 70, 120), (250, 210, 70), (70, 190, 230)), ((196, 204, 216), (110, 124, 146), (240, 246, 252)), ((250, 200, 70), (196, 120, 16), (255, 240, 170))][kind]
    y, x = np.mgrid[0:N, 0:N].astype(np.float32) / N
    wave = np.sin((x + y * 0.55 + 0.05 * np.sin(y * 9)) * math.pi * 7)
    base = np.where(wave[..., None] > 0, np.array(a, np.float32), np.array(a, np.float32) * 0.86)
    if kind:
        # Foil: light running over the paper.
        gleam = np.exp(-((x - y * 0.8 - 0.12) * 5.5) ** 2) + 0.7 * np.exp(-((x - y * 0.8 - 0.55) * 11) ** 2)
        base = base * 0.86 + (gleam * 80)[..., None]
    im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).resize((N * 2, N * 2), Image.BICUBIC)
    d = ImageDraw.Draw(im)
    M = N * 2
    d.ellipse([M * .20, M * .20, M * .80, M * .80], fill=c, outline=(255, 255, 255), width=16)
    d.ellipse([M * .25, M * .25, M * .75, M * .75], outline=b, width=10)
    d.ellipse([M * .30, M * .29, M * .45, M * .40], fill=(255, 255, 255))
    for i in range(kind + 1):
        star(d, M * (0.5 + (i - kind / 2) * 0.17), M * 0.54, M * (0.15 if kind == 0 else 0.10), (b if kind != 1 else (90, 100, 125)), (255, 255, 255))
    for px, py in ((.1, .1), (.9, .1), (.1, .9), (.9, .9)):
        star(d, M * px, M * py, M * 0.05, (255, 255, 255))
    im = im.resize((N, N), Image.LANCZOS)
    card = Image.new("RGB", (N, N), (250, 248, 242))
    card.paste(im, (0, 0), soft(N, (14, 14, N - 14, N - 14), 34))
    return card


def noise(size, cells, seed):
    """Soft noise that repeats at the edges."""
    g = np.random.default_rng(seed).random((cells, cells))
    g = np.pad(g, ((2, 2), (2, 2)), mode="wrap")
    k = size / cells
    big = np.asarray(Image.fromarray(g.astype(np.float32)).resize((round((cells + 4) * k),) * 2, Image.BICUBIC))
    o = round(2 * k)
    return big[o:o + size, o:o + size]


def cement():
    """2.4 m of worn cement poured by hand: trowel marks, sand, stains, hair cracks."""
    n = 2048
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) / n
    big, mid = noise(n, 4, 1) * 0.6 + noise(n, 9, 2) * 0.4, noise(n, 34, 3)
    fine, grain = noise(n, 260, 4), np.random.default_rng(5).random((n, n)).astype(np.float32)
    trowel = np.sin((x * 3 + big * 1.6) * 2 * math.pi * 6 + mid * 5) * 0.5 + 0.5
    high = big * 0.5 + mid * 0.22 + fine * 0.10 + grain * 0.10 + trowel * 0.08
    tone = 0.60 + (big - 0.5) * 0.20 + (mid - 0.5) * 0.12 + (fine - 0.5) * 0.10 + (grain - 0.5) * 0.10 + (trowel - 0.5) * 0.025
    # Where the skin is worn the sand shows, warmer and rougher.
    worn = np.clip((noise(n, 7, 6) * 0.62 + noise(n, 40, 7) * 0.38 - 0.56) * 4, 0, 1) * 0.55
    stones = np.clip((noise(n, 500, 8) - 0.70) * 5, 0, 1) * worn
    high = high - worn * 0.10 + stones * 0.18
    colour = tone[..., None] * np.array([1.0, 0.975, 0.93]) * (1 - worn[..., None] * 0.10) + worn[..., None] * np.array([0.03, 0.015, -0.01]) + stones[..., None] * 0.07
    # Hair cracks that wander, closed over the edges.
    rng = np.random.default_rng(11)
    im = Image.new("L", (n, n), 0)
    d = ImageDraw.Draw(im)
    for _ in range(3):
        px, py, a = rng.random() * n, rng.random() * n, rng.random() * 6.28
        start = a
        for _ in range(150):
            qx, qy = px + math.cos(a) * 9, py + math.sin(a) * 9
            for ox in (-n, 0, n):
                for oy in (-n, 0, n):
                    d.line([px + ox, py + oy, qx + ox, qy + oy], fill=255, width=2)
            px, py, a = qx % n, qy % n, start + (a - start) * 0.96 + rng.normal() * 0.16
    crack = np.asarray(im.filter(ImageFilter.GaussianBlur(0.9))).astype(np.float32) / 255
    halo = np.asarray(im.filter(ImageFilter.GaussianBlur(7))).astype(np.float32) / 255
    colour = colour * (1 - crack[..., None] * 0.42) * (1 - halo[..., None] * 0.22)
    high = high - crack * 0.5
    Image.fromarray((np.clip(colour, 0, 1) * 255).astype(np.uint8)).save(OUT / "cement.png")
    gx, gy = (np.roll(high, -1, 1) - np.roll(high, 1, 1)) * 5.5, (np.roll(high, -1, 0) - np.roll(high, 1, 0)) * 5.5
    v = np.dstack([-gx, gy, np.ones_like(gx)])
    v /= np.linalg.norm(v, axis=2, keepdims=True)
    Image.fromarray(((v * 0.5 + 0.5) * 255).astype(np.uint8)).save(OUT / "cement_normal.png")


if "sheet" in WHAT:
    sheet = Image.new("RGB", (N * 4, N * 4), (250, 248, 242))
    for i in range(15):
        sheet.paste(creature(i) if i < 12 else wrapper(i - 12), (i % 4 * N, i // 4 * N))
    sheet.save(OUT / "stickers.png")
if "cement" in WHAT:
    cement()
