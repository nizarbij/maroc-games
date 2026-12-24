"""Builds the Medina textures from CC0 sources.

Needs Python with Pillow and numpy. Usage: python make_medina_textures.py <project folder>
Poly Haven files are downloaded once into <project>/references/polyhaven.
"""
import json, pathlib, sys, urllib.request
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = pathlib.Path(sys.argv[1])
OUT = ROOT / "maps/medina/textures"
CACHE = ROOT / "references/polyhaven"
PHOTO = Image.open(ROOT / "references/medina/01_bab_boujloud/01.jpg").convert("RGB")
CACHE.mkdir(parents=True, exist_ok=True)

# name in game -> (Poly Haven id, average brightness, share of original colour kept, contrast)
SURFACES = {
    "plaster": ("grey_plaster_03", 0.80, 0.25, 0.8),
    "wood": ("brown_planks_03", 0.70, 0.35, 1.0),
    "paving": ("concrete_pavement", 0.72, 0.35, 1.2),
    "brick": ("brick_wall_003", 0.80, 0.20, 0.8),
}


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "GameReferenceTool/1.0"})
    return urllib.request.urlopen(request, timeout=40).read()


# Holes that would repeat visibly on every wall, covered with a clean piece: x, y, radius, in 1024ths.
HOLES = {"plaster": [(147, 238, 70), (843, 240, 52), (895, 42, 34), (338, 978, 44), (72, 170, 52), (944, 738, 26), (690, 695, 50)]}


def heal(a, spots):
    size = a.shape[0]
    y, x = np.mgrid[0:size, 0:size]
    out = a.copy()
    for i, (cx, cy, radius) in enumerate(spots):
        # Distances wrap around, so the texture still tiles.
        dx, dy = ((x - cx + size // 2) % size) - size // 2, ((y - cy + size // 2) % size) - size // 2
        mask = np.clip((radius - np.hypot(dx * 0.7, dy)) / (radius * 0.45), 0, 1)[..., None]
        clean = np.roll(a, (cy - 540, cx - (330 + 45 * (i % 4))), axis=(0, 1))
        near = np.abs(np.hypot(dx * 0.7, dy) - radius) < 6
        clean = clean + a[near].mean(axis=0) - clean[near].mean(axis=0)
        out = out * (1 - mask) + clean * mask
    return out


def surface(name: str, asset: str, brightness: float, keep: float, contrast: float) -> None:
    """Makes an almost grey texture, so vertex colours can tint it per building."""
    paths = {m: CACHE / f"{asset}_{m}.jpg" for m in ("Diffuse", "nor_gl")}
    if not all(p.exists() for p in paths.values()):
        files = json.loads(fetch(f"https://api.polyhaven.com/files/{asset}"))
        for m, p in paths.items():
            p.write_bytes(fetch(files[m]["1k"]["jpg"]["url"]))
    rgb = heal(np.asarray(Image.open(paths["Diffuse"]).convert("RGB")).astype(float), HOLES.get(name, [])) / 255
    grey = rgb.mean(axis=2, keepdims=True)
    hue = rgb.mean(axis=(0, 1)) / rgb.mean()
    detail = 1 + (grey / grey.mean() - 1) * contrast
    out = brightness * detail * (1 + (hue - 1) * keep)
    Image.fromarray((out.clip(0, 1) * 255).astype("uint8")).save(OUT / f"{name}.png")
    normal = heal(np.asarray(Image.open(paths["nor_gl"]).convert("RGB")).astype(float), HOLES.get(name, []))
    Image.fromarray(normal.clip(0, 255).astype("uint8")).save(OUT / f"{name}_normal.png")


def crop(x0, y0, x1, y1, size):
    """Crop in the photo's own pixels, then resize."""
    return PHOTO.crop((x0, y0, x1, y1)).resize(size, Image.LANCZOS)


def grade(image, gain=1.12, saturation=1.2):
    """The photo is exposed for the sky, so the tiles need lifting."""
    a = np.asarray(image).astype(float) / 255
    grey = a.mean(axis=2, keepdims=True)
    a = (grey + (a - grey) * saturation) * gain
    return Image.fromarray((a.clip(0, 1) * 255).astype("uint8"))


def level(image):
    """Removes slow left-right brightness changes, so a strip repeats cleanly."""
    a = np.asarray(image).astype(float)
    column = a.mean(axis=(0, 2))
    pad = len(column) // 3
    smooth = np.convolve(np.pad(column, pad, mode="wrap"), np.ones(2 * pad + 1) / (2 * pad + 1), "valid")
    return Image.fromarray((a * (column.mean() / smooth)[None, :, None]).clip(0, 255).astype("uint8"))


def period(strip, low, high):
    """Repeat length of a pattern along x, in pixels, by autocorrelation."""
    a = np.asarray(strip.convert("L")).astype(float)
    a -= a.mean()
    scores = [(a[:, :-k] * a[:, k:]).mean() for k in range(low, high)]
    return low + int(np.argmax(scores))


def repeat_strip(box, low, high, count, height, rotate=False, shear=0.0):
    x0, y0, x1, y1 = box
    slope = int(abs(shear) * (x1 - x0)) + 1 if shear else 0
    strip = PHOTO.crop((x0, y0, x1, y1 + slope))
    if rotate:
        strip = strip.rotate(-90, expand=True)
    if shear:
        strip = strip.transform(strip.size, Image.AFFINE, (1, 0, 0, shear, 1, 0), Image.BICUBIC)
        strip = strip.crop((0, 0, strip.width, y1 - y0))
    p = period(strip, low, high)
    print(f"strip {box}: repeats every {p} px")
    return level(grade(strip.crop((0, 0, p * count, strip.height)).resize((1024, height), Image.LANCZOS)))


def arabesque():
    # Mirrored in both directions, so it repeats without a seam.
    x, y = 538, 562
    part = grade(PHOTO.crop((x + 548, y + 212, x + 840, y + 425)).resize((512, 512), Image.LANCZOS))
    tile = Image.new("RGB", (1024, 1024))
    flip = part.transpose(Image.FLIP_LEFT_RIGHT)
    for i, im in enumerate((part, flip)):
        tile.paste(im, (512 * i, 0))
        tile.paste(im.transpose(Image.FLIP_TOP_BOTTOM), (512 * i, 512))
    tile.save(OUT / "zellige_arabesque.png")


BLUE, CREAM = (28, 44, 120), (236, 220, 186)


def scallops(width, height, count):
    """Concentric cream and blue scallops, as around the gate's arches."""
    s = 4
    im = Image.new("RGB", (width * s, height * s), BLUE)
    d = ImageDraw.Draw(im)
    step = width * s / count
    for i in range(-1, count + 1):
        cx, cy = (i + 0.5) * step, height * s * 1.0
        for k, r in enumerate((0.92, 0.76, 0.66, 0.50, 0.40)):
            radius = r * height * s
            d.ellipse((cx - radius * 0.8, cy - radius, cx + radius * 0.8, cy + radius), fill=(CREAM, BLUE)[k % 2])
    return im.resize((width, height), Image.LANCZOS)


def star_lattice(size, cells, base, line):
    """Eight-pointed stars (two overlapping squares), a common Fassi pattern."""
    s = 4
    n = size * s
    im = Image.new("RGB", (n, n), base)
    d = ImageDraw.Draw(im)
    c = n / cells
    for i in range(-1, cells + 1):
        for j in range(-1, cells + 1):
            x, y = (i + 0.5) * c, (j + 0.5) * c
            r = c * 0.36
            q = r * 1.414
            for pts in ([(-r, -r), (r, -r), (r, r), (-r, r)], [(0, -q), (q, 0), (0, q), (-q, 0)]):
                d.polygon([(x + a, y + b) for a, b in pts], fill=line)
            d.ellipse((x - r * 0.45, y - r * 0.45, x + r * 0.45, y + r * 0.45), fill=base)
            for a, b in ((c / 2, 0), (0, c / 2)):
                d.line([(x + a * 0.72, y + b * 0.72), (x + a * 1.28, y + b * 1.28)], fill=line, width=int(c * 0.09))
    return im.resize((size, size), Image.LANCZOS)


def trim_sheet():
    """Strips repeat along U. build_medina.py holds the same layout in TRIM."""
    sheet = Image.new("RGB", (1024, 1024), (200, 176, 140))
    rows = [
        (0, 160, repeat_strip((730, 594, 1660, 678), 85 // 2 - 6, 85 // 2 + 6, 16, 160, shear=0.0115)),
        (168, 160, repeat_strip((606, 760, 706, 1340), 45, 70, 8, 160, rotate=True)),
        (336, 160, repeat_strip((640, 408, 1380, 560), 34, 50, 14, 160)),
        (504, 64, repeat_strip((640, 338, 1380, 372), 18, 50, 12, 64)),
        (576, 96, scallops(1024, 96, 8)),
    ]
    for y, h, im in rows:
        sheet.paste(im, (0, y))
        sheet.paste(im.crop((0, h - 1, 1024, h)).resize((1024, 8)), (0, y + h))
    x, y = 538, 562
    sheet.paste(grade(crop(x + 337, y + 278, x + 536, y + 642, (208, 336))), (0, 684))
    sheet.paste(star_lattice(320, 4, (214, 196, 158), (38, 104, 82)), (224, 684))
    sheet.paste(star_lattice(320, 10, (226, 230, 232), (34, 52, 120)), (560, 684))
    s = 4
    rosette = Image.new("RGB", (128 * s, 128 * s), CREAM)
    d = ImageDraw.Draw(rosette)
    for k, r in enumerate((62, 54, 46, 38, 30, 14)):
        d.ellipse([v * s for v in (64 - r, 64 - r, 64 + r, 64 + r)], fill=(BLUE, CREAM)[k % 2])
    sheet.paste(rosette.resize((128, 128), Image.LANCZOS), (888, 684))
    sheet.save(OUT / "zellige_trim.png")


if __name__ == "__main__":
    for key, args in SURFACES.items():
        surface(key, *args)
    arabesque()
    trim_sheet()
