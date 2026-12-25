"""Draws the tiles of the riad of the sixth round: maps/riad/textures.

python make_riad_textures.py <project folder>

Everything is drawn from nothing with Pillow: a mosaic of lozenges in five colours, its border, the
carved plaster frieze, the inlaid draughts board and the woven seat of a stool. After the owner's
picture, which was only looked at.
"""
import pathlib
import random
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

OUT = pathlib.Path(sys.argv[1]) / "maps/riad/textures"
OUT.mkdir(parents=True, exist_ok=True)
BLUE, GREEN, OCHRE, BLACK, WHITE = (32, 62, 128), (30, 104, 78), (196, 132, 48), (38, 36, 42), (232, 224, 204)
GROUT = (188, 174, 150)
rng = random.Random(6)


def shade(colour, much=0.10):
    k = 1 + rng.uniform(-much, much)
    return tuple(max(0, min(255, round(c * k + rng.uniform(-4, 4)))) for c in colour)


def finish(image, height, name, deep=2.2, soft=0.8):
    """Saves the picture and the normal map of its relief."""
    image.save(OUT / f"{name}.png")
    h = np.asarray(height.convert("L").filter(ImageFilter.GaussianBlur(soft)), dtype=float) / 255 * deep
    dx, dy = np.roll(h, 1, 1) - np.roll(h, -1, 1), np.roll(h, -1, 0) - np.roll(h, 1, 0)
    n = np.dstack([dx, dy, np.ones_like(h)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    Image.fromarray(((n * 0.5 + 0.5) * 255).round().astype("uint8")).save(OUT / f"{name}_normal.png")


def mosaic():
    """Lozenges: every second one is white, the others change colour along the diagonals."""
    s, n = 2048, 16
    step = s / n
    image, relief = Image.new("RGB", (s, s), GROUT), Image.new("L", (s, s), 0)
    d, r = ImageDraw.Draw(image), ImageDraw.Draw(relief)
    # A whole number of repeats of the colours, so that the picture has no seam.
    wheel = [BLUE, OCHRE, GREEN, BLACK]
    for j in range(-1, 2 * n + 1):
        for i in range(-1, n + 1):
            cx, cy = (i + (0.5 if j % 2 else 0)) * step, j * step / 2
            if j % 2:
                colour = WHITE
            else:
                colour = wheel[(i + j // 2) % 4]
            grow = step * 0.5 - 3.4
            colour = colour if not (j % 2) else WHITE
            key = (i % n) * 100 + j % (2 * n)
            local = random.Random(key)
            k = 1 + local.uniform(-0.13, 0.13)
            tint = tuple(max(0, min(255, round(c * k + local.uniform(-5, 5)))) for c in colour)
            wob = [local.uniform(-1.6, 1.6) for _ in range(8)]
            pts = [(cx + wob[0], cy - grow + wob[1]), (cx + grow + wob[2], cy + wob[3]), (cx + wob[4], cy + grow + wob[5]), (cx - grow + wob[6], cy + wob[7])]
            d.polygon(pts, fill=tint)
            r.polygon(pts, fill=round(205 + local.uniform(-40, 40)))
            if j % 2:
                # A small coloured lozenge inside the white one.
                g = grow * 0.36
                d.polygon([(cx, cy - g), (cx + g, cy), (cx, cy + g), (cx - g, cy)], fill=wheel[(i + j // 2 + 1) % 4])
    grain = Image.effect_noise((s, s), 14).convert("L")
    image = Image.blend(image, ImageChops.multiply(image, Image.merge("RGB", [grain.point(lambda v: min(255, v + 118))] * 3)), 0.5)
    finish(image.resize((1024, 1024), Image.LANCZOS), relief.resize((1024, 1024), Image.LANCZOS), "zellige")


def border():
    """The strip over the mosaic: stepped battlements in turn green, blue and ochre between blue lines."""
    w, h = 2048, 512
    image, relief = Image.new("RGB", (w, h), shade(WHITE, 0)), Image.new("L", (w, h), 150)
    d, r = ImageDraw.Draw(image), ImageDraw.Draw(relief)
    n = 16
    step = w / n
    for i in range(n):
        cx = (i + 0.5) * step
        colour = [GREEN, BLUE, OCHRE, BLACK][i % 4]
        shape = [(-0.10, 90), (0.10, 90), (0.10, 140), (0.24, 140), (0.24, 200), (0.38, 200), (0.38, 290), (0.24, 290), (0.24, 350), (0.10, 350), (0.10, 410), (-0.10, 410), (-0.10, 350), (-0.24, 350), (-0.24, 290), (-0.38, 290), (-0.38, 200), (-0.24, 200), (-0.24, 140), (-0.10, 140)]
        pts = [(cx + x * step, y) for x, y in shape]
        d.polygon(pts, fill=shade(colour))
        r.polygon(pts, fill=220)
        d.polygon([(cx, 210), (cx + 18, 245), (cx, 280), (cx - 18, 245)], fill=WHITE)
    for y0, y1, colour in ((0, 54, BLUE), (62, 72, OCHRE), (430, 440, OCHRE), (456, 512, BLUE)):
        d.rectangle((0, y0, w, y1), fill=colour)
        r.rectangle((0, y0, w, y1), fill=225)
        if y1 - y0 > 20:
            for k in range(64):
                x = k * w / 64
                d.line((x, y0, x, y1), fill=GROUT, width=3)
                r.line((x, y0, x, y1), fill=40, width=3)
    finish(image.resize((1024, 256), Image.LANCZOS), relief.resize((1024, 256), Image.LANCZOS), "zellige_border")


def frieze():
    """Carved plaster: small round arches with leaves in them, between two mouldings."""
    w, h = 2048, 512
    relief = Image.new("L", (w, h), 60)
    d = ImageDraw.Draw(relief)
    n = 8
    step = w / n
    for i in range(-1, n + 1):
        cx = (i + 0.5) * step
        for k, value in ((1.0, 215), (0.84, 90), (0.74, 190), (0.62, 70)):
            rx, top = step * 0.48 * k, 96 + (1 - k) * 170
            d.pieslice((cx - rx, top, cx + rx, top + 2.2 * rx), 180, 360, fill=value)
            d.rectangle((cx - rx, top + 1.1 * rx, cx + rx, 420), fill=value)
        for a in range(-3, 4):
            x, y = cx + a * 20, 390 - (3 - abs(a)) * 46
            d.ellipse((x - 11, y - 26, x + 11, y + 26), fill=230)
            d.line((cx, 414, x, y), fill=200, width=8)
        for side in (-1, 1):
            d.ellipse((cx + side * step * 0.5 - 16, 90, cx + side * step * 0.5 + 16, 122), fill=235)
    for y0, y1, value in ((0, 34, 235), (34, 48, 40), (48, 76, 200), (424, 440, 40), (440, 512, 235)):
        d.rectangle((0, y0, w, y1), fill=value)
    for k in range(128):
        x = k * 16
        d.ellipse((x + 2, 54, x + 14, 70), fill=120)
    small = relief.filter(ImageFilter.GaussianBlur(3)).resize((1024, 256), Image.LANCZOS)
    v = np.asarray(small, dtype=float)[..., None] / 255
    colour = np.array([178, 142, 104]) * (1 - v) + np.array([243, 230, 206]) * v
    finish(Image.fromarray(colour.round().astype("uint8")), small, "frieze", 5.0)


def board():
    """The top of the board: a frame with an inlaid line, a hundred squares, dark at the left hand."""
    s, edge = 1024, 72
    grain = Image.effect_noise((s, 24), 46).resize((s, s), Image.BICUBIC).filter(ImageFilter.GaussianBlur(1.2))
    g = np.asarray(grain.transpose(Image.ROTATE_90), dtype=float)[..., None] / 255 - 0.5
    base = np.zeros((s, s, 3)) + np.array([104, 56, 30])
    cell = (s - 2 * edge) / 10
    yy, xx = np.mgrid[0:s, 0:s]
    inside = (xx >= edge) & (xx < s - edge) & (yy >= edge) & (yy < s - edge)
    column, row = ((xx - edge) // cell).astype(int), ((yy - edge) // cell).astype(int)
    dark = (column + (9 - row)) % 2 == 0
    base[inside & dark] = (112, 62, 34)
    base[inside & ~dark] = (222, 184, 128)
    k = (column * 7 + row * 13) % 5
    base[inside] *= (0.94 + 0.03 * k[inside])[:, None]
    base *= 1 + g * 0.55
    image = Image.fromarray(base.clip(0, 255).astype("uint8"))
    d = ImageDraw.Draw(image)
    for a, colour, w in ((edge - 6, (38, 20, 12), 5), (edge - 24, (226, 190, 132), 5), (14, (226, 190, 132), 3)):
        d.rectangle((a, a, s - a, s - a), outline=colour, width=w)
    image.save(OUT / "board.png")


def straw():
    """The seat of a stool: cords wound around the four sides, meeting on the diagonals."""
    s = 512
    yy, xx = np.mgrid[0:s, 0:s]
    a, b = np.abs(xx - s / 2 + 0.5), np.abs(yy - s / 2 + 0.5)
    along = np.where(a > b, a, b)
    wave = 0.5 + 0.5 * np.cos(along / 256 * np.pi * 2 * 15)
    twist = 0.5 + 0.5 * np.sin((np.where(a > b, yy, xx) + along * 1.2) / 5.0)
    v = (wave ** 0.6 * (0.80 + 0.20 * twist))
    colour = np.array([92, 62, 30]) * (1 - v[..., None]) + np.array([206, 168, 104]) * v[..., None]
    noise = np.random.default_rng(3).normal(1, 0.06, (s, s))[..., None]
    finish(Image.fromarray((colour * noise).clip(0, 255).astype("uint8")), Image.fromarray((v * 255).astype("uint8")), "straw", 3.0, 0.6)


for draw in (mosaic, border, frieze, board, straw):
    draw()
print("DRAWN", sorted(p.name for p in OUT.glob("*.png")))
