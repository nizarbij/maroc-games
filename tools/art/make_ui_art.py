"""Draws the frame of the title screen, the button, the panels and the star behind the clock.

python make_ui_art.py <project folder>        (needs pillow, numpy, scipy)

Shapes of the medina: a horseshoe arch with zellige and carved plaster, a copper plaque, the
eight-pointed star. Everything is drawn here or taken from the textures of our own street.
"""
import math
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

ROOT = pathlib.Path(sys.argv[1])
OUT = ROOT / "ui/art"
TEX = ROOT / "maps/medina/textures"
GOLD, DEEP = np.array([0.93, 0.68, 0.27]), np.array([0.12, 0.07, 0.05])


def save(rgb, alpha, name, size=None):
    a = np.dstack([np.clip(rgb, 0, 1), np.clip(alpha, 0, 1)])
    im = Image.fromarray((a * 255 + 0.5).astype(np.uint8), "RGBA")
    (im.resize(size, Image.LANCZOS) if size else im).save(OUT / name)


def lit(height, strength=1.0):
    """Light from the top left on a relief."""
    gy, gx = np.gradient(height)
    return np.clip(1 + (-gx * 0.6 - gy) * strength, 0.35, 1.9)


def tile(name, w, h, scale):
    im = Image.open(TEX / name).convert("RGB")
    im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    a = np.asarray(im, np.float32) / 255
    return np.tile(a, (h // a.shape[0] + 1, w // a.shape[1] + 1, 1))[:h, :w]


def metal(d, wide):
    """A rounded golden moulding for distances 0 to `wide`."""
    t = np.clip(d / wide, 0, 1)
    return np.sin(t * math.pi)


def arch():
    w, h = 1920, 1200
    k = 2
    im = Image.new("L", (w * k, h * k), 0)
    d = ImageDraw.Draw(im)
    cx, jamb, low = w / 2, 800, h - 96
    # A wide arch: straight sides, a horseshoe that swells a little, lobes all along the curve.
    spring, rx, ry = 560, 846, 520
    pts = []
    n = 17
    for i in range(n * 24 + 1):
        a = math.pi * i / (n * 24)
        lobe = 1 - 0.030 * (1 - abs(math.sin(a * n))) ** 1.5
        point = 1 + 0.05 * math.sin(a) ** 14
        pts.append(((cx - math.cos(a) * rx * lobe) * k, (spring - math.sin(a) * ry * lobe * point) * k))
    d.polygon(pts, fill=255)
    d.rectangle([(cx - jamb) * k, (spring - 10) * k, (cx + jamb) * k, low * k], fill=255)
    hole = np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255
    out = ndimage.distance_transform_edt(hole < 0.5).astype(np.float32)
    inside = ndimage.distance_transform_edt(hole >= 0.5).astype(np.float32)
    rgb = tile("zellige_arabesque.png", w, h, 0.42) * 0.92
    grout = ndimage.gaussian_filter(rgb.mean(2), 1.2)
    rgb *= lit(grout * 2.4, 0.5)[..., None]
    carved = tile("carved.png", w, h, 0.36)
    band = (out > 14) & (out < 62)
    round_band = np.sin(np.clip((out - 14) / 48, 0, 1) * math.pi) * 9
    rgb = np.where(band[..., None], carved * np.array([1.0, 0.90, 0.74]) * lit(round_band, 0.22)[..., None], rgb)
    for a, b in ((0, 14), (62, 72)):
        m = (out > a) & (out <= b)
        bump = metal(out - a, b - a) * 6
        rgb = np.where(m[..., None], GOLD * lit(bump, 0.55)[..., None] * 0.95, rgb)
    # The dado at the bottom is cedar, darker, so that the help can be read on it.
    yy = np.mgrid[0:h, 0:w][0]
    wood = tile("wood.png", w, h, 0.6) * np.array([0.42, 0.27, 0.19])
    base = yy > low + 14
    rgb = np.where(base[..., None], wood, rgb)
    edge = (yy > low + 8) & (yy <= low + 18)
    rgb = np.where(edge[..., None], GOLD * 0.9, rgb)
    # Darker towards the corners, as in a room that looks out on a bright street.
    xx = np.mgrid[0:h, 0:w][1]
    far = np.hypot((xx - cx) / cx, (yy - h * 0.5) / (h * 0.62))
    rgb *= np.clip(1.12 - 0.42 * far ** 2, 0.42, 1)[..., None]
    alpha = 1 - hole
    # The thickness of the wall throws a shadow on the view.
    shadow = 0.55 * np.exp(-inside / 26) * hole
    whole = alpha + shadow * (1 - alpha)
    rgb = rgb * (alpha / np.maximum(whole, 1e-4))[..., None]
    save(rgb, whole, "title_arch.png")


def plaque():
    """The button: enamelled red with a golden rim, its ends cut as in a painted cedar panel."""
    w, h, k = 360, 132, 3
    im = Image.new("L", (w * k, h * k), 0)
    d = ImageDraw.Draw(im)
    r, x0, x1, y0, y1 = 26, 22, w - 22, 6, h - 12
    d.rectangle([x0 * k, (y0 + r) * k, x1 * k, (y1 - r) * k], fill=255)
    d.rectangle([(x0 + r) * k, y0 * k, (x1 - r) * k, y1 * k], fill=255)
    for cx in (x0 + r, x1 - r):
        for cy in (y0 + r, y1 - r):
            d.ellipse([(cx - r) * k, (cy - r) * k, (cx + r) * k, (cy + r) * k], fill=255)
    for cx in (x0 + 4, x1 - 4):
        m = (y0 + y1) / 2
        d.ellipse([(cx - 20) * k, (m - 20) * k, (cx + 20) * k, (m + 20) * k], fill=255)
    a = np.asarray(im, np.float32) / 255
    dist = ndimage.distance_transform_edt(a > 0.5).astype(np.float32) / k
    yy = np.mgrid[0:h * k, 0:w * k][0] / (h * k)
    red = np.array([0.70, 0.13, 0.08])[None, None] * (1.25 - 0.75 * yy)[..., None]
    rgb = red * lit(np.minimum(dist, 16) * 0.5, 0.5)[..., None]
    rgb = np.where((dist < 7)[..., None], GOLD * lit(metal(dist, 7) * 9, 0.5)[..., None], rgb)
    line = (dist > 11) & (dist < 13)
    rgb = np.where(line[..., None], GOLD * 0.85, rgb)
    soft = ndimage.gaussian_filter(np.roll(a, 8 * k, 0), 5 * k) * 0.55
    alpha = a + soft * (1 - a)
    save(rgb * (a / np.maximum(alpha, 1e-4))[..., None], alpha, "plaque.png", (w, h))


def panel():
    """Dark glass with a golden thread and small stepped corners."""
    n, k = 96, 4
    im = Image.new("L", (n * k, n * k), 0)
    d = ImageDraw.Draw(im)
    s = 9
    d.rectangle([s * k, 2 * k, (n - s) * k, (n - 2) * k], fill=255)
    d.rectangle([2 * k, s * k, (n - 2) * k, (n - s) * k], fill=255)
    a = np.asarray(im, np.float32) / 255
    dist = ndimage.distance_transform_edt(a > 0.5) / k
    rgb = np.broadcast_to(np.array([0.10, 0.055, 0.045]), (n * k, n * k, 3)).copy()
    gold = ((dist < 2.4) | ((dist > 5) & (dist < 6)))
    rgb[gold] = GOLD
    alpha = np.where(gold, 0.95, 0.66) * a
    save(rgb, alpha, "panel.png", (n, n))


def star():
    """The khatam: two squares, one turned, in green enamel and gold."""
    n, k = 256, 3
    s = n * k
    yy, xx = np.mgrid[0:s, 0:s] / (s / 2) - 1
    r = 0.80 / math.sqrt(2)
    one = np.maximum(abs(xx), abs(yy)) - r
    two = np.maximum(abs(xx + yy), abs(xx - yy)) / math.sqrt(2) - r
    d = -np.minimum(one, two)
    inner = np.hypot(xx, yy)
    rgb = np.array([0.05, 0.33, 0.27])[None, None] * (1.15 - 0.35 * yy)[..., None]
    rgb = rgb * lit(np.minimum(d, 0.2) * 60, 0.35)[..., None]
    rgb = np.where((d < 0.055)[..., None], GOLD * lit(metal(d, 0.055) * 9, 0.5)[..., None], rgb)
    ring = (inner > 0.52) & (inner < 0.545)
    rgb = np.where(ring[..., None], GOLD * 0.9, rgb)
    rgb = np.where((inner < 0.52)[..., None], np.array([0.10, 0.06, 0.05]), rgb)
    a = np.clip(d * s / 4, 0, 1)
    soft = ndimage.gaussian_filter(np.roll(a, 5 * k, 0), 5 * k) * 0.5
    alpha = a + soft * (1 - a)
    save(rgb * (a / np.maximum(alpha, 1e-4))[..., None], alpha, "star.png", (n, n))


for make in (arch, plaque, panel, star):
    make()
print("BUILT ui art")
