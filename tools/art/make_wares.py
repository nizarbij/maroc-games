"""One sheet with the goods of the medina shops: some cut out of the owner's reference picture,
others drawn (ceramics of Fes, copper trays) or rendered by render_produce.py, which stay sharp close up.

python make_wares.py <reference picture> <project folder>
Only goods are cut out, never people. Writes maps/medina/textures/wares.png and tools/art/wares.json.
"""
import json
import math
import pathlib
import sys

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

SOURCE, ROOT = Image.open(sys.argv[1]).convert("RGB"), pathlib.Path(sys.argv[2])
CUTS = {
    "brass": (217, 282, 311, 383), "brass_low": (0, 404, 38, 508),
    "leather": (320, 282, 432, 398), "leather_b": (542, 282, 611, 428),
    "jars": (912, 282, 1036, 394), "plates": (1238, 282, 1338, 374), "plates_b": (1402, 282, 1534, 350),
    "cloths": (1159, 2, 1216, 154), "cloths_b": (1462, 2, 1535, 134),
    "plate_a": (1455, 346, 1536, 449), "plate_b": (1366, 280, 1402, 322), "plate_c": (1406, 325, 1440, 376),
    "bag_a": (382, 304, 443, 361), "bag_b": (340, 339, 389, 396),
    "tomatoes": (672, 916, 790, 960), "greens": (634, 893, 698, 924), "oranges": (690, 976, 742, 1006),
    "drum": (982, 489, 1038, 506),
}
FINE = 2            # the sheet is made at twice the size of the cells below
BLUE, WHITE, GREEN, YELLOW = (np.array(c) / 255 for c in ((24, 52, 128), (236, 231, 214), (30, 104, 78), (214, 156, 40)))


def ceramic(size, seed, rim=BLUE):
    """A plate of Fes, painted ring by ring. Returns colour and coverage."""
    rng = np.random.default_rng(seed)
    n = size * 2
    y, x = np.mgrid[0:n, 0:n] / (n / 2) - 1 + 1 / n
    r, a = np.hypot(x, y), np.arctan2(y, x)
    out = np.broadcast_to(WHITE, (n, n, 3)).copy()
    edges = [0.0, 0.17, 0.24, 0.47, 0.53, 0.76, 0.81, 0.965]
    for k, (r0, r1) in enumerate(zip(edges, edges[1:])):
        t, inside = (r - r0) / (r1 - r0), (r >= r0) & (r < r1)
        count = int(rng.choice([8, 12, 16])) * (1 if k < 3 else 2)
        wave = np.cos(a * count + rng.choice([0, math.pi]))
        ink = {0: np.cos(a * 8) * 0.5 + 0.55 > t, 1: np.cos(a * count * 2) > 0.1}.get(k)
        if ink is None:
            if k % 2:
                ink = (np.cos(a * count * 3) > 0.2) | (t < 0.16) | (t > 0.84)
            else:
                petal = np.abs(t - 0.5) < 0.42 * np.abs(wave) ** 0.6
                line = np.abs(np.abs(t - 0.5) - 0.42 * np.abs(wave) ** 0.6) < 0.07
                dot = (np.hypot((t - 0.5) * (r1 - r0), np.abs(np.arctan2(np.sin(a * count), np.cos(a * count))) / count * r) < 0.022)
                ink = (line | dot | (petal & (np.cos(a * count * 4) > 0.55))) if rng.random() < 0.55 else (petal & ~dot) | line
        colour = BLUE if k not in (3,) else (BLUE if rng.random() < 0.6 else (GREEN if rng.random() < 0.6 else YELLOW))
        out[inside & ink] = colour
        out[inside & (np.abs(t) < 0.035)] = BLUE
    out[r > 0.955] = rim
    # Glaze: the hollow of the plate, and the window of the shop in it.
    shade = 1.0 - 0.16 * np.exp(-((r - 0.80) / 0.07) ** 2) + 0.10 * (x * -0.6 - y * 0.8) * (r > 0.80)
    shine = 0.32 * np.exp(-(((x + 0.36) / 0.20) ** 2 + ((y + 0.44) / 0.11) ** 2))
    out = np.clip(out * shade[..., None] + shine[..., None], 0, 1)
    alpha = np.clip((1 - r) * n / 4, 0, 1)
    return [Image.fromarray((v * 255).astype(np.uint8)).resize((size, size), Image.LANCZOS) for v in (out, alpha)]


def tray(size, seed):
    """A copper tray of Seffarine, chased with rosettes."""
    rng = np.random.default_rng(seed)
    n = size * 2
    y, x = np.mgrid[0:n, 0:n] / (n / 2) - 1 + 1 / n
    r, a = np.hypot(x, y), np.arctan2(y, x)
    relief = np.zeros((n, n))
    for r0, r1, count in ((0.05, 0.28, 8), (0.32, 0.60, 16), (0.64, 0.84, 32)):
        t = (r - r0) / (r1 - r0)
        relief += np.where((t > 0) & (t < 1), np.sin(np.clip(t, 0, 1) * math.pi) * np.abs(np.cos(a * count / 2)) * 1.0 + 0.25 * np.cos(a * count * 2) * np.cos(t * 9), 0)
    relief += 1.2 * np.exp(-((r - 0.93) / 0.035) ** 2) + 0.5 * np.exp(-((r - 0.62) / 0.012) ** 2) + 0.5 * np.exp(-((r - 0.30) / 0.012) ** 2)
    gy, gx = np.gradient(relief * n / 90)
    light = np.clip(0.66 + 0.30 * np.cos(a * 2 + 0.7 + rng.random()) * r + (-gx * 0.7 - gy) * 0.55, 0.12, 1.5)
    tone = np.array((0.80, 0.47, 0.20)) if seed % 2 else np.array((0.84, 0.62, 0.24))
    out = np.clip(tone * light[..., None] + np.clip(light - 1.1, 0, 1)[..., None] * 0.8, 0, 1)
    return [Image.fromarray((v * 255).astype(np.uint8)).resize((size, size), Image.LANCZOS) for v in (out, np.clip((1 - r) * n / 4, 0, 1))]


def wall(w, h, across, make, seed):
    """Round things hung close together on dark boards."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:h, 0:w]
    boards = 0.16 + 0.05 * np.sin(x * 0.9 + 3 * np.sin(y * 0.02)) * 0.4 - 0.10 * ((x % (w // 5)) < 5)
    im = Image.fromarray((np.clip(boards[..., None] * np.array((1.0, 0.68, 0.45)), 0, 1) * 255).astype(np.uint8))
    size = w / across
    row = 0
    while row * size * 0.90 < h + size * 0.3:
        for i in range(-1, across + 1):
            s = int(size * rng.uniform(0.84, 1.0))
            at = (int((i + 0.5 * (row % 2)) * size + (size - s) / 2), int(row * size * 0.90 - size * 0.12))
            plate, cover = make(s, int(rng.integers(1000)))
            shadow = Image.new("L", im.size, 0)
            shadow.paste(cover, (at[0] + s // 26, at[1] + s // 14))
            im = Image.composite(Image.new("RGB", im.size, (12, 8, 6)), im, shadow.filter(ImageFilter.GaussianBlur(s / 28)).point(lambda v: int(v * 0.7)))
            im.paste(plate, at, cover)
        row += 1
    return im


def single(w, h, seed):
    """One plate that fills the picture, for the plates that hang alone."""
    size = max(w, h)
    plate, cover = ceramic(size, seed)
    im = Image.new("RGB", (size, size), (20, 44, 110))
    im.paste(plate, (0, 0), cover)
    return im.resize((w, h), Image.LANCZOS)


def band(w, h):
    """The painted belt of a big pot, repeating to the left and right."""
    y, x = np.mgrid[0:h, 0:w]
    v, u = y / h, x / w * 10 % 1
    out = np.broadcast_to(WHITE, (h, w, 3)).copy()
    d = np.abs(u - 0.5) * 2 + np.abs(v - 0.5) / 0.30
    star = np.maximum(np.abs(u - 0.5) * 2, np.abs(v - 0.5) / 0.30)
    for ink, c in ((d < 1.0, BLUE), (d < 0.82, WHITE), (d < 0.66, BLUE), (d < 0.40, YELLOW), (d < 0.20, BLUE), ((d > 1.12) & (d < 1.24) & (star < 1), GREEN), ((d > 1.45) & (star < 0.98), BLUE), ((d > 1.62) & (star < 0.98), WHITE)):
        out[ink] = c
    edge = np.minimum(v, 1 - v)
    teeth = np.abs((x / w * 40) % 1 - 0.5) * 2
    out[edge < 0.19] = WHITE
    out[(edge < 0.165) & (edge > 0.075 + 0.075 * teeth)] = BLUE
    out[(edge < 0.055)] = BLUE
    out[(edge < 0.022)] = np.array((0.62, 0.36, 0.24))
    crackle = 0.96 + 0.04 * np.sin(x * 0.31 + 2 * np.sin(y * 0.17)) * np.sin(y * 0.23)
    return Image.fromarray((np.clip(out * crackle[..., None], 0, 1) * 255).astype(np.uint8))


HERE = pathlib.Path(__file__).parent
DRAWN = {
    "plates": lambda w, h: wall(w, h, 3, ceramic, 1), "plates_b": lambda w, h: wall(w, h, 5, ceramic, 2),
    "plate_a": lambda w, h: single(w, h, 5), "plate_b": lambda w, h: single(w, h, 6), "plate_c": lambda w, h: single(w, h, 9),
    "brass": lambda w, h: wall(w, h, 2, tray, 3), "drum": band,
} | {n: (lambda w, h, n=n: Image.open(HERE / f"produce/{n}.png").convert("RGB").resize((w, h), Image.LANCZOS)) for n in ("tomatoes", "greens", "oranges")}
HEIGHT, WIDTH, GAP = 336, 2048, 6
sheet, cells, x, y = Image.new("RGB", (WIDTH * FINE, 1024 * FINE), (60, 45, 35)), {}, GAP, GAP
for name, box in CUTS.items():
    cut = SOURCE.crop(box)
    tall = 160 if name in ("tomatoes", "greens", "oranges", "drum", "bag_a", "bag_b", "plate_b", "plate_c") else HEIGHT - 2 * GAP
    wide = round(cut.width * tall / cut.height)
    if name in DRAWN:
        cut = DRAWN[name](wide * FINE, tall * FINE)
    else:
        cut = cut.resize((wide * FINE, tall * FINE), Image.BICUBIC).filter(ImageFilter.UnsharpMask(4, 70, 2))
        cut = ImageEnhance.Brightness(cut).enhance(1.12)
    if x + wide + GAP > WIDTH:
        x, y = GAP, y + HEIGHT
    # The border repeats the edge, so that small mipmaps do not bleed.
    sheet.paste(cut.resize(((wide + 2 * GAP) * FINE, (tall + 2 * GAP) * FINE)), ((x - GAP) * FINE, (y - GAP) * FINE))
    sheet.paste(cut, (x * FINE, y * FINE))
    cells[name] = [round(x / WIDTH, 5), round(1 - (y + tall) / 1024, 5), round(wide / WIDTH, 5), round(tall / 1024, 5), round(wide / tall, 3)]
    x += wide + 2 * GAP
sheet.save(ROOT / "maps/medina/textures/wares.png")
(ROOT / "tools/art/wares.json").write_text(json.dumps(cells, indent=1), encoding="utf-8")
