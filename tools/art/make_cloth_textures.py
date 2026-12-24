"""Paints woven rugs and awning canvas into one sheet: cloth.png and cloth_normal.png.

python make_cloth_textures.py <project folder>
Top 1024 rows: four rugs, 512 x 1024 each. Bottom 512 rows: four striped canvases.
Patterns are original, inspired by common Moroccan flat-weave motifs.
"""
import pathlib
import sys

import numpy as np
from PIL import Image, ImageFilter

OUT = pathlib.Path(sys.argv[1]) / "maps/medina/textures"
rng = np.random.default_rng(7)


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=float) / 255


def rug(ground, border, light, dark, accent, kind):
    # Drawn at one pixel per knot, then enlarged: this gives the stepped edges of weaving.
    w, h = 128, 256
    y, x = np.mgrid[0:h, 0:w]
    cx = np.abs(x - (w - 1) / 2)
    im = np.zeros((h, w, 3)) + rgb(ground)

    def put(mask, colour):
        im[mask] = rgb(colour)
    if kind == "lozenge":
        p = 40
        d = np.abs((x - w / 2 + p / 2) % p - p / 2) + np.abs(y % (p * 1.0) - p / 2)
        put((d > 17) & (d < 20), light)
        put(d < 11, border)
        put(d < 7, light)
        put(d < 4, accent)
    elif kind == "medallion":
        for c, (a, b) in enumerate(((h * 0.28, 1), (h * 0.72, 1))):
            d = cx + np.abs(y - a) * 0.8
            for r, colour in ((44, light), (41, border), (33, accent), (27, light), (24, ground), (15, light), (12, border), (5, light)):
                put(d < r, colour)
        put(((x // 4 + y // 4) % 9 == 0) & (np.minimum(np.abs(y - h * 0.28), np.abs(y - h * 0.72)) * 0.8 + cx > 48) & (x % 4 < 2) & (y % 4 < 2), light)
    elif kind == "bands":
        band = y // 16
        for i in range(h // 16):
            m = band == i
            put(m, (ground, border, accent, ground, dark)[i % 5])
            z = np.abs((x + 6) % 12 - 6)
            put(m & (np.abs((y % 16) - 4 - z) < 1.5), light)
            put(m & (i % 5 == 2) & (np.abs(x % 16 - 8) + np.abs(y % 16 - 8) < 5), light)
    else:
        z = (np.abs(x % 32 - 16) + y) % 32
        put(z < 5, dark)
        put((z >= 16) & (z < 19), accent)
        put((np.abs(x % 32 - 16) < 3) & (y % 32 > 22) & (y % 32 < 28), border)
    edge = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y))
    put(edge < 14, border)
    put((edge == 13) | (edge == 2), light)
    along = np.where(np.minimum(x, w - 1 - x) < np.minimum(y, h - 1 - y), y, x)
    put((edge > 3) & (edge < 12) & (np.abs(along % 10 - 5) + np.abs(edge - 7.5) < 4), accent)
    put((edge > 3) & (edge < 12) & (np.abs(along % 10 - 5) + np.abs(edge - 7.5) < 1.6), light)
    # Uneven dye from row to row, and worn wool.
    im *= (1 + rng.normal(0, 0.035, (h, 1, 1)) + rng.normal(0, 0.05, (h, w, 1)))
    im = im.repeat(4, 0).repeat(4, 1)
    fringe = (np.arange(512) % 10 < 6)
    im[:14] = np.where(fringe[None, :, None], rgb("e9dfc6"), rgb("8d8269"))
    im[-14:] = im[:14]
    return im


def canvas(colours, widths):
    h, w = 512, 512
    x = np.arange(w)
    total, im, at = sum(widths), np.zeros((h, w, 3)), 0
    repeats = 4
    unit = (x * repeats * total / w) % total
    for c, n in zip(colours, widths):
        im[:, (unit >= at) & (unit < at + n)] = rgb(c)
        at += n
    # Sun-bleached towards the top, dusty and stained towards the lower edge.
    t = np.linspace(0, 1, h)[:, None, None]
    blot = np.asarray(Image.fromarray((rng.random((9, 9)) * 255).astype("uint8")).resize((w, h), Image.BICUBIC), dtype=float)[..., None] / 255
    im = im * (1.0 - 0.16 * t * blot) + 0.05 * (1 - t)
    return im * (0.9 + 0.14 * blot)


rugs = [rug("8e1f24", "23304f", "e6d6ae", "3a1518", "c98a2c", "lozenge"), rug("a5562a", "6d1f22", "ecdcb8", "3b2417", "2f5a5e", "medallion"),
        rug("7a2230", "2c4a6e", "e9d9b0", "2a1a1c", "b9722a", "bands"), rug("d9c9a2", "7d2a24", "f3ead2", "4a3526", "a3482c", "zigzag")]
awnings = [canvas(["a8382e", "e9dcc0"], [3, 3]), canvas(["d8c59c", "cbb588"], [5, 1]), canvas(["2f6650", "e6dcc0"], [3, 3]), canvas(["b9782a", "e9dcc0", "7a3a20", "e9dcc0"], [4, 1, 1, 1])]
sheet = np.concatenate([np.concatenate(rugs, 1), np.concatenate(awnings, 1)], 0)
H, W = sheet.shape[:2]
y, x = np.mgrid[0:H, 0:W]
thread = np.where(y < 1024, np.sin(x * np.pi / 2) * 0.35 + np.sin(y * np.pi / 2) * 0.65, np.sin(x * np.pi / 1.5) * 0.3 + np.sin(y * np.pi / 1.5) * 0.3)
sheet = np.clip(sheet * (1 + 0.05 * thread[..., None]) * (1 + rng.normal(0, 0.02, (H, W, 1))), 0, 1)
Image.fromarray((sheet * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(0.6)).save(OUT / "cloth.png")

lum = np.asarray(Image.fromarray((sheet.mean(2) * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(1.0)), dtype=float) / 255
height = thread * 0.5 + lum * 1.2 + rng.normal(0, 0.2, (H, W))
gx, gy = np.gradient(height, axis=1), np.gradient(height, axis=0)
n = np.stack([-gx * 0.55, gy * 0.55, np.ones_like(gx)], -1)
n /= np.linalg.norm(n, axis=-1, keepdims=True)
Image.fromarray(((n * 0.5 + 0.5) * 255).astype("uint8")).save(OUT / "cloth_normal.png")
print("cloth", W, H)
