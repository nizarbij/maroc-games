"""Builds the Casablanca road, pavement and shop sign textures.

python make_casablanca_textures.py <project folder> <folder with BebasNeue-Regular.ttf and Lobster-Regular.ttf>
Every shop name is invented. The words on the signs are plain French trade names.
"""
import pathlib
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.argv, FONTS = sys.argv[:2], pathlib.Path(sys.argv[2])
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import make_medina_textures as medina

OUT = medina.ROOT / "maps/casablanca/textures"
OUT.mkdir(parents=True, exist_ok=True)
medina.OUT = OUT
medina.surface("asphalt", "asphalt_02", 0.27, 0.15, 0.55)
medina.surface("sidewalk", "pavement_04", 0.72, 0.35, 1.0)
medina.surface("shutter", "painted_metal_shutter", 0.72, 0.1, 1.0)

BOLD, HAND = FONTS / "BebasNeue-Regular.ttf", FONTS / "Lobster-Regular.ttf"
# 2 columns of 8 signs, 512 x 128 each: words, small line, background, ink, font.
SIGNS = [
    ("PETIT TAXI", "", "f7f4ea", "b3161b", BOLD), ("GRAND TAXI", "", "f7f4ea", "1d1d1f", BOLD),
    ("Café Lalla Fatna", "thé à la menthe", "17493c", "f4e3b2", HAND), ("BOULANGERIE CHERGUI", "pain chaud toute la journée", "f0c14b", "5a2413", BOLD),
    ("PHARMACIE DU PORT", "", "f5f7f4", "13804a", BOLD), ("Pâtisserie Nejma", "gâteaux de mariage", "f3d3da", "8e2350", HAND),
    ("TÉLÉPHONES MIMOUN", "réparation en 5 minutes", "1c4fa0", "ffffff", BOLD), ("COIFFEUR SI BRAHIM", "", "ffffff", "c4202a", BOLD),
    ("QUINCAILLERIE L'ATLAS", "clés, peinture, outils", "2b2f36", "f2b632", BOLD), ("Snack La Corniche", "sandwichs et jus", "c4391f", "fff3d6", HAND),
    ("PRESSING ZINEB", "prêt demain, promis", "2f8fae", "ffffff", BOLD), ("FRUITS ET LÉGUMES", "", "3d7d34", "fdf6d2", BOLD),
    ("AUTO-ÉCOLE PATIENCE", "", "ffd62e", "1c1c1c", BOLD), ("HÔTEL TRAMONTANE", "", "20284a", "f5e9c9", BOLD),
    ("OPTIQUE BLED VISION", "", "f7f7f7", "1a5fa8", BOLD), ("TISSUS HAJJA MINA", "", "6f2148", "f6d99a", BOLD),
]


def rgb(code):
    return tuple(int(code[i:i + 2], 16) for i in (0, 2, 4))


sheet = Image.new("RGB", (1024, 1024))
rng = random.Random(4)
for i, (words, small, back, ink, font) in enumerate(SIGNS):
    cell = Image.new("RGB", (512, 128), rgb(back))
    d = ImageDraw.Draw(cell)
    d.rectangle((5, 5, 506, 122), outline=rgb(ink), width=2)
    size = 100
    while ImageFont.truetype(str(font), size).getlength(words) > 460 or size > (66 if small else 88):
        size -= 2
    d.text((256, 50 if small else 64), words, rgb(ink), ImageFont.truetype(str(font), size), "mm")
    if small:
        d.text((256, 100), small, rgb(ink), ImageFont.truetype(str(BOLD), 25), "mm")
    # Sun, rain and sea air.
    a = np.asarray(cell).astype(float)
    dirt = np.asarray(Image.fromarray((np.random.default_rng(i).random((16, 40)) * 255).astype("uint8")).resize((512, 128), Image.BICUBIC)).astype(float) / 255
    a = a * (0.86 + 0.14 * dirt[..., None]) + 9
    streaks = np.zeros(512)
    for _ in range(5):
        streaks[rng.randrange(512)] = 1
    streaks = np.asarray(Image.fromarray((np.tile(streaks, (128, 1)) * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(3))).astype(float) / 255
    if i > 1:
        a *= 1 - 1.6 * streaks[..., None] * np.linspace(0, 1, 128)[:, None, None]
    sheet.paste(Image.fromarray(a.clip(0, 255).astype("uint8")), (i % 2 * 512, i // 2 * 128))
sheet.save(medina.ROOT / "props/materials/signs.png")
