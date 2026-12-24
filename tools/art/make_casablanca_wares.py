"""Cuts the goods of Casablanca out of the owner's reference picture, and paints the glass towers.

python make_casablanca_wares.py <reference picture> <project folder>
Only goods are cut out, never people. Writes wares_casa.png, glass_tower.png and wares_casa.json.
"""
import json
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

SOURCE, ROOT = Image.open(sys.argv[1]).convert("RGB"), pathlib.Path(sys.argv[2])
OUT = ROOT / "maps/casablanca/textures"
CUTS = {"fish": (806, 426, 936, 478), "fish_b": (862, 462, 916, 490), "fish_c": (960, 448, 1032, 470), "shrimps": (928, 479, 988, 500),
        "tools": (1160, 272, 1222, 392), "straps": (1436, 378, 1526, 500), "clothes": (20, 318, 62, 412), "carpet": (312, 318, 345, 404)}
W, H, GAP = 1024, 1024, 6
sheet, cells, x, y, tallest = Image.new("RGB", (W, H), (60, 60, 64)), {}, GAP, GAP, 0
for name, box in CUTS.items():
    cut = SOURCE.crop(box)
    scale = 4 if name.startswith(("fish", "shrimps")) else 3
    cut = cut.resize((cut.width * scale, cut.height * scale), Image.LANCZOS).filter(ImageFilter.UnsharpMask(3, 80, 2))
    cut = ImageEnhance.Brightness(cut).enhance(1.12)
    if x + cut.width + GAP > W:
        x, y, tallest = GAP, y + tallest + 2 * GAP, 0
    sheet.paste(cut.resize((cut.width + 2 * GAP, cut.height + 2 * GAP)), (x - GAP, y - GAP))
    sheet.paste(cut, (x, y))
    cells[name] = [round(x / W, 5), round(1 - (y + cut.height) / H, 5), round(cut.width / W, 5), round(cut.height / H, 5), round(cut.width / cut.height, 3)]
    tallest, x = max(tallest, cut.height), x + cut.width + 2 * GAP
sheet.save(OUT / "wares_casa.png")
(ROOT / "tools/art/wares_casa.json").write_text(json.dumps(cells, indent=1), encoding="utf-8")

# Glass towers: 8 x 8 panes that repeat, each reflecting a slightly different piece of sky.
rng, n, size = np.random.default_rng(8), 8, 512
glass = Image.new("RGB", (size, size))
d, step = ImageDraw.Draw(glass), size // n
for i in range(n):
    for j in range(n):
        light = 0.75 + 0.5 * rng.random() + (0.35 if rng.random() < 0.12 else 0)
        top, low = np.array((86, 132, 168)) * light, np.array((44, 82, 116)) * light
        for k in range(step):
            d.line((i * step, j * step + k, (i + 1) * step, j * step + k), fill=tuple(int(min(255, v)) for v in top + (low - top) * k / step))
        d.rectangle((i * step, j * step, (i + 1) * step, j * step + 9), fill=(38, 58, 76))
        d.line((i * step, j * step, i * step, (j + 1) * step), fill=(188, 200, 208), width=4)
        d.line((i * step, j * step + 10, (i + 1) * step, j * step + 10), fill=(150, 166, 178), width=2)
glass.save(OUT / "glass_tower.png")
print(cells.keys(), y + tallest)
