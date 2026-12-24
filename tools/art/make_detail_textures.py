"""Draws the textures that no free pack had: weather on walls, carved plaster, tower
fronts, flats seen through their windows, billboards and leaves. Everything is original.

python make_detail_textures.py <project folder> <folder with BebasNeue-Regular.ttf and Lobster-Regular.ttf> [folder with shop0.png to shop7.png]
The shop pictures come from render_shops.py.
"""
import math
import pathlib
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT, FONTS = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
SHOPS = pathlib.Path(sys.argv[3]) if len(sys.argv) > 3 else None
MEDINA, CASA = ROOT / "maps/medina/textures", ROOT / "maps/casablanca/textures"
rng, nrng = random.Random(3), np.random.default_rng(3)


def save(a, path):
    Image.fromarray((np.clip(a, 0, 1) * 255).astype("uint8")).save(path)


def blur(a, rx, ry=None):
    """Gaussian blur that wraps around, so the picture still tiles."""
    ry = rx if ry is None else ry
    fy, fx = np.fft.fftfreq(a.shape[0])[:, None], np.fft.fftfreq(a.shape[1])[None, :]
    return np.fft.ifft2(np.fft.fft2(a) * np.exp(-2 * (math.pi ** 2) * ((fx * rx) ** 2 + (fy * ry) ** 2))).real


def noise(size, rx, ry=None):
    a = blur(nrng.random((size, size)), rx, ry)
    return (a - a.min()) / (a.max() - a.min())


def step(a, low, high):
    t = np.clip((a - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def normal_map(height, strength):
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength
    n = np.dstack((-dx, dy, np.ones_like(height)))
    return n / np.linalg.norm(n, axis=2, keepdims=True) * 0.5 + 0.5


def weather(size=1024, peeled=True):
    """Multiplied over the plaster: rain streaks, damp clouds and, in the medina, lost plaster."""
    streak = step(noise(size, 5, 150), 0.52, 0.86) * step(noise(size, 60, 110), 0.3, 0.75)
    fine = step(noise(size, 1.6, 70), 0.55, 0.9)
    cloud = noise(size, 85)
    out = np.ones((size, size, 3))
    out *= 1 - 0.20 * (cloud[..., None] - 0.4)
    out *= 1 - streak[..., None] * np.array([0.15, 0.18, 0.23])
    out *= 1 - fine[..., None] * 0.05
    if peeled:
        # Small ragged places where the top coat has gone, only a little darker than the wall.
        rough = noise(size, 24) * 0.55 + noise(size, 8) * 0.28 + noise(size, 2.5) * 0.17
        level = np.quantile(rough, 0.965)
        hole = step(rough, level, level + 0.012)
        rim = step(rough, level - 0.03, level) * (1 - hole)
        grain = 0.88 + 0.24 * noise(size, 2.2)
        inside = np.array([0.74, 0.69, 0.62]) * grain[..., None]
        out = out * (1 + 0.05 * rim[..., None])
        out = out * (1 - hole[..., None]) + inside * hole[..., None]
    return out


def carved(size=1024, cells=4):
    """Carved plaster: an eight-pointed star lattice cut in two depths, with small leaves."""
    s = 2
    n = size * s
    top, low = Image.new("L", (n, n), 0), Image.new("L", (n, n), 0)
    d, e = ImageDraw.Draw(top), ImageDraw.Draw(low)
    c = n / cells
    for i in range(-1, cells + 1):
        for j in range(-1, cells + 1):
            x, y = (i + 0.5) * c, (j + 0.5) * c
            for k in range(8):
                a = k * math.pi / 4 + math.pi / 8
                # Bands that link each star to its neighbours.
                for off in (-1, 1):
                    b = a + off * math.pi / 4
                    p, q = (x + math.cos(a) * c * 0.40, y + math.sin(a) * c * 0.40), (x + math.cos(b) * c * 0.17, y + math.sin(b) * c * 0.17)
                    d.line([p, q], fill=255, width=int(c * 0.032))
                m = k * math.pi / 4
                far = c * 0.5 / max(abs(math.cos(m)), abs(math.sin(m)))
                for b in (m - math.pi / 8, m + math.pi / 8):
                    d.line([(x + math.cos(b) * c * 0.40, y + math.sin(b) * c * 0.40), (x + math.cos(m) * far, y + math.sin(m) * far)], fill=255, width=int(c * 0.032))
                for r, w in ((0.285, 0.052), (0.43, 0.036)):
                    px, py = x + math.cos(m) * c * r, y + math.sin(m) * c * r
                    e.ellipse((px - c * w, py - c * w, px + c * w, py + c * w), fill=150)
                    e.ellipse((px - c * w * 0.4, py - c * w * 0.4, px + c * w * 0.4, py + c * w * 0.4), fill=30)
            d.ellipse((x - c * 0.075, y - c * 0.075, x + c * 0.075, y + c * 0.075), fill=255)
            e.ellipse((x - c * 0.13, y - c * 0.13, x + c * 0.13, y + c * 0.13), fill=130)
    shrink = lambda im: np.asarray(im.resize((size, size), Image.LANCZOS)).astype(float) / 255
    h = np.maximum(shrink(top), shrink(low) * 0.75)
    h = blur(h, 1.1)
    light = 0.40 + 0.52 * step(h, 0.05, 0.75)
    light *= 0.93 + 0.12 * noise(size, 20)
    return np.dstack([light, light * 0.985, light * 0.95]), normal_map(h, 2.6)


def tower_fronts(size=1024):
    """Two tiling fronts: a pierced white screen, and rows of recessed office windows."""
    glass = lambda: np.array([0.10, 0.15, 0.20]) * rng.uniform(0.7, 1.7)
    screen, deep = np.ones((size, size, 3)) * np.array([0.90, 0.89, 0.85]), np.ones((size, size))
    n = 16
    c = size // n
    for i in range(n):
        for j in range(n):
            k = rng.choice([0.0, 0.28, 0.42, 0.56, 0.7, 0.7])
            w = int(c * k / 2)
            if w:
                y, x = i * c + c // 2, j * c + c // 2
                screen[y - w:y + w, x - w:x + w] = glass()
                screen[y - w:y - w + max(2, w // 3), x - w:x + w] *= 0.45
                deep[y - w:y + w, x - w:x + w] = 0
    office, dent = np.ones((size, size, 3)) * np.array([0.88, 0.87, 0.84]), np.ones((size, size))
    for i in range(4):
        for j in range(8):
            y, x = i * 256 + 52, j * 128 + 26
            office[y:y + 168, x:x + 84] = glass() * 1.2
            if rng.random() < 0.5:
                drop = rng.randrange(30, 120)
                office[y:y + drop, x + 3:x + 81] = np.array([0.62, 0.61, 0.57]) * rng.uniform(0.7, 1.05)
            office[y:y + 22, x:x + 84] *= 0.45
            office[y + 168:y + 176, x - 4:x + 88] = 0.97
            office[y:y + 168, x + 40:x + 44] = 0.5
            dent[y:y + 168, x:x + 84] = 0
        office[i * 256 + 244:i * 256 + 256] *= 0.72
    for name, a, h in (("perforated", screen, deep), ("office", office, dent)):
        a = a * (0.94 + 0.1 * noise(size, 60)[..., None]) * (1 - 0.12 * step(noise(size, 5, 120), 0.55, 0.9)[..., None])
        save(a, CASA / f"{name}.png")
        save(normal_map(blur(h, 1.2), 2.5), CASA / f"{name}_normal.png")


def flats():
    """Windows with curtains, blinds and dark rooms: 8 x 4 cells, under 4 x 2 shop interiors."""
    sheet = Image.new("RGB", (2048, 2048), (40, 48, 56))
    for i in range(8):
        path = SHOPS / f"shop{i}.png" if SHOPS else None
        if path and path.exists():
            sheet.paste(Image.open(path).convert("RGB").resize((512, 512), Image.LANCZOS), (i % 4 * 512, i // 4 * 512))
    for i in range(32):
        g = np.linspace(0, 1, 256)[:, None, None]
        room = np.ones((256, 256, 3)) * np.array([0.17, 0.19, 0.21]) * rng.uniform(0.6, 1.3)
        room = room * (1.25 - 0.7 * g)
        kind = i % 4
        if kind in (0, 1):
            tint = np.array(rng.choice([(0.86, 0.83, 0.76), (0.78, 0.72, 0.6), (0.62, 0.35, 0.30), (0.45, 0.55, 0.62), (0.9, 0.88, 0.84)]))
            x = np.arange(256)
            fold = 0.78 + 0.22 * np.sin(x * rng.uniform(0.22, 0.34) + 2 * np.sin(x * 0.05 + i))
            cover = (x < rng.randrange(60, 150)) | (x > 256 - rng.randrange(40, 120))
            room = np.where(cover[None, :, None], tint * fold[None, :, None] * (0.72 - 0.2 * g), room)
        elif kind == 2:
            low = rng.randrange(90, 235)
            line = 0.8 + 0.2 * (np.arange(256) % 14 > 2)
            room[:low] = (np.array([0.72, 0.70, 0.64]) * line[:, None, None] * 0.8)[:low]
        else:
            y, x = np.mgrid[0:256, 0:256]
            cx, cy = rng.randrange(60, 200), rng.randrange(40, 80)
            room += (np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / 1500.0) * 0.55)[..., None] * np.array([1.0, 0.78, 0.45])
        # The house across the street, reflected.
        edge = 90 + 40 * ((np.arange(256) // rng.randrange(40, 90)) % 2)
        sky = (np.arange(256)[:, None] < edge[None, :])[..., None]
        room = room * 0.86 + np.where(sky, np.array([0.12, 0.155, 0.19]), 0.02)
        cell = Image.fromarray((room.clip(0, 1) * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(0.8))
        sheet.paste(cell, (i % 8 * 256, 1024 + i // 8 * 256))
    sheet.save(CASA / "window.png")


def billboards():
    """Four invented advertisements."""
    s = 2
    w, h = 512 * s, 320 * s
    bold = lambda n: ImageFont.truetype(str(FONTS / "BebasNeue-Regular.ttf"), n * s)
    hand = lambda n: ImageFont.truetype(str(FONTS / "Lobster-Regular.ttf"), n * s)
    sheet = Image.new("RGB", (1024, 640))

    def back(top, bottom):
        g = np.linspace(0, 1, h)[:, None, None]
        return Image.fromarray(np.broadcast_to(np.array(top) * (1 - g) + np.array(bottom) * g, (h, w, 3)).astype("uint8"))

    def slipper(d, x, y, k, tint):
        d.polygon([(x + k * a, y + k * b) for a, b in ((0, 40), (18, 14), (70, 8), (120, 16), (168, 34), (186, 26), (176, 48), (140, 62), (30, 62), (4, 56))], fill=tint)
        d.ellipse((x + k * 8, y + k * 14, x + k * 84, y + k * 42), fill=(70, 34, 16))
        d.line([(x + k * 6, y + k * 60), (x + k * 150, y + k * 62)], fill=(90, 48, 22), width=int(5 * k))

    a = back((255, 205, 60), (240, 130, 30)); d = ImageDraw.Draw(a)
    for k in range(9):
        x, y = rng.randrange(560, 980), rng.randrange(40, 600)
        d.ellipse((x - 44, y - 44, x + 44, y + 44), fill=(255, 236, 130)); d.ellipse((x - 34, y - 34, x + 34, y + 34), fill=(250, 215, 70))
    d.rounded_rectangle((760, 190, 900, 620), 46, fill=(236, 250, 236)); d.rectangle((800, 90, 860, 210), fill=(236, 250, 236)); d.rectangle((792, 64, 868, 100), fill=(200, 40, 40))
    d.rectangle((760, 330, 900, 500), fill=(30, 120, 70)); d.text((830, 415), "Zina", (255, 240, 180), hand(30), "mm")
    d.text((370, 210), "Limonade Zina", (130, 30, 20), hand(58), "mm"); d.text((370, 340), "BIEN FRAÎCHE, MÊME EN AOÛT", (110, 40, 20), bold(30), "mm")
    b = back((30, 90, 120), (18, 44, 74)); d = ImageDraw.Draw(b)
    slipper(d, 470, 270, 2.6, (238, 190, 60)); slipper(d, 380, 400, 2.6, (246, 206, 84))
    d.text((512, 110), "BABOUCHES MIMOUN", (255, 226, 130), bold(66), "mm"); d.text((215, 330), "Confort\ngaranti", (255, 255, 255), hand(44), "mm")
    c = back((250, 250, 246), (222, 228, 232)); d = ImageDraw.Draw(c)
    d.rectangle((0, 470, w, h), fill=(255, 212, 40)); d.text((512, 550), "AUTO-ÉCOLE PATIENCE", (24, 24, 26), bold(58), "mm")
    d.text((400, 160), "LE CLIGNOTANT", (24, 24, 26), bold(72), "mm"); d.text((400, 330), "c'est gratuit !", (200, 40, 34), hand(66), "mm")
    d.polygon([(780, 235), (900, 130), (900, 190), (980, 190), (980, 280), (900, 280), (900, 340)][::-1], fill=(245, 140, 20))
    e = back((96, 28, 70), (170, 50, 90)); d = ImageDraw.Draw(e)
    for k in range(26):
        x, y, r = rng.randrange(w), rng.randrange(h), rng.randrange(14, 60)
        d.ellipse((x - r, y - r, x + r, y + r), outline=(255, 226, 240), width=4)
    d.rounded_rectangle((690, 250, 960, 420), 40, fill=(250, 226, 150)); d.text((825, 335), "MINA", (120, 30, 70), bold(56), "mm")
    d.text((350, 200), "Savon Hajja Mina", (255, 238, 200), hand(44), "mm"); d.text((350, 400), "TOUT BRILLE,\nSAUF LE VOISIN", (255, 255, 255), bold(44), "mm", align="center")
    for i, im in enumerate((a, b, c, e)):
        sheet.paste(im.resize((512, 320), Image.LANCZOS), (i % 2 * 512, i // 2 * 320))
    sheet.save(CASA / "billboards.png")


def leaves(size=512):
    """A branch of ficus leaves on a transparent card."""
    s = 2
    n = size * s
    im = Image.new("RGBA", (n, n), (46, 78, 34, 0))
    for k in range(230):
        a, r = rng.uniform(0, 2 * math.pi), n * 0.43 * math.sqrt(rng.random())
        x, y = n / 2 + r * math.cos(a), n / 2 + r * math.sin(a)
        turn, long, wide = a + rng.uniform(-1.0, 1.0), rng.uniform(44, 70), rng.uniform(13, 20)
        depth = 0.45 + 0.55 * k / 230
        tint = [int(v * depth * rng.uniform(0.85, 1.15)) for v in rng.choice([(86, 128, 52), (74, 116, 50), (104, 142, 62), (62, 102, 48)])]
        leaf = Image.new("RGBA", (180, 180), (0, 0, 0, 0))
        d = ImageDraw.Draw(leaf)
        shape = lambda k: [(90 + long * math.cos(t) * k, 90 + wide * math.sin(t) * (1 - 0.35 * math.cos(t)) * k) for t in np.linspace(0, 2 * math.pi, 24)]
        d.polygon(shape(1.0), fill=(*tint, 255))
        d.polygon([p for p in shape(0.92) if p[1] <= 91], fill=(*[min(255, int(v * 1.22)) for v in tint], 255))
        d.line([(90 - long, 90), (90 + long, 90)], fill=(*[min(255, int(v * 1.45)) for v in tint], 255), width=3)
        leaf = leaf.rotate(-math.degrees(turn), Image.BICUBIC)
        im.alpha_composite(leaf, (max(0, min(n - 180, int(x - 90))), max(0, min(n - 180, int(y - 90)))))
    im.resize((size, size), Image.LANCZOS).save(CASA / "leaves.png")


save(weather(), MEDINA / "weather.png")
save(weather(peeled=False), CASA / "weather.png")
stucco, relief = carved()
save(stucco, MEDINA / "carved.png")
save(relief, MEDINA / "carved_normal.png")
tower_fronts()
flats()
billboards()
leaves()
