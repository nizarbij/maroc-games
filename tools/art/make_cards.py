"""The 40 cards of ronda and their back, drawn from nothing: maps/jemaa/textures/cards.png.

python make_cards.py <project folder>

A sheet of 10 columns (1 to 7, 10, 11, 12) and 5 rows: coins, cups, swords, clubs, and the back.
The style of the old Spanish cards that Moroccans play with, with a page in a tarbouche, a rider
and a king in a djellaba.
"""
import math
import pathlib
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = pathlib.Path(sys.argv[1])
W, H, K = 256, 400, 3                    # one card, and how much larger it is drawn
INK, PAPER = (38, 30, 28), (247, 240, 222)
GOLD, DEEP, RED, BLUE, GREEN, SKIN = (232, 176, 46), (178, 112, 24), (190, 38, 34), (38, 84, 150), (40, 118, 72), (222, 172, 128)
FACES = [1, 2, 3, 4, 5, 6, 7, 10, 11, 12]
FONT = ImageFont.truetype(str(ROOT / "ui/fonts/Cairo.ttf"), 40 * K)
FONT.set_variation_by_axes([800]) if hasattr(FONT, "set_variation_by_axes") else None


class Pen:
    """Draws in units of the card, moved, scaled and turned."""
    def __init__(self, image, x, y, size, turn=0.0):
        self.d, self.x, self.y, self.s, self.c, self.n = ImageDraw.Draw(image), x, y, size, math.cos(turn), math.sin(turn)

    def at(self, p):
        x, y = p[0] * self.s, p[1] * self.s
        return ((self.x + x * self.c - y * self.n) * K, (self.y + x * self.n + y * self.c) * K)

    def shape(self, points, fill, line=2.0, ink=INK):
        q = [self.at(p) for p in points]
        self.d.polygon(q, fill=fill)
        if line:
            self.d.line(q + [q[0], q[1]], fill=ink, width=round(line * K), joint="curve")

    def line(self, points, ink=INK, line=2.0):
        self.d.line([self.at(p) for p in points], fill=ink, width=round(line * K), joint="curve")

    def oval(self, x, y, a, b, fill, line=2.0, ink=INK, turn=0.0):
        self.shape([(x + a * math.cos(t) * math.cos(turn) - b * math.sin(t) * math.sin(turn), y + a * math.cos(t) * math.sin(turn) + b * math.sin(t) * math.cos(turn)) for t in (2 * math.pi * i / 48 for i in range(48))], fill, line, ink)


def curve(*points, n=14):
    """A smooth line through points (Catmull-Rom)."""
    p = [points[0], *points, points[-1]]
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1:i + 3]
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in (0, 1)))
    return out + [points[-1]]


def both(half):
    """A shape and its mirror image."""
    return half + [(-x, y) for x, y in reversed(half)]


def star(r0, r1, n=8, turn=0.0):
    return [((r0 if i % 2 == 0 else r1) * math.sin(math.pi * i / n + turn), -(r0 if i % 2 == 0 else r1) * math.cos(math.pi * i / n + turn)) for i in range(2 * n)]


def coin(im, x, y, s, turn=0.0):
    p = Pen(im, x, y, s, turn)
    p.oval(0, 0, 0.5, 0.5, GOLD, 2.2)
    p.oval(0, 0, 0.42, 0.42, DEEP, 0)
    p.oval(0, 0, 0.39, 0.39, (246, 204, 92), 0)
    p.shape(star(0.36, 0.25), RED, 1.3)
    p.shape(star(0.23, 0.15, turn=math.pi / 8), (246, 204, 92), 1.1)
    p.oval(0, 0, 0.07, 0.07, GREEN, 1.0)
    for i in range(24):
        a = 2 * math.pi * i / 24
        p.line([(0.44 * math.cos(a), 0.44 * math.sin(a)), (0.48 * math.cos(a), 0.48 * math.sin(a))], INK, 1.0)


def cup(im, x, y, s, turn=0.0):
    p = Pen(im, x, y, s, turn)
    p.shape(both(curve((0.0, 0.50), (0.27, 0.50), (0.25, 0.42), (0.08, 0.34), (0.05, 0.20), (0.10, 0.12), (0.0, 0.10))), GOLD, 2.0)
    p.shape(both(curve((0.0, 0.15), (0.20, 0.10), (0.34, -0.10), (0.36, -0.36), (0.0, -0.36))), GOLD, 2.2)
    p.shape(both(curve((0.0, 0.10), (0.16, 0.06), (0.28, -0.08), (0.31, -0.20), (0.0, -0.20))), RED, 1.3)
    p.oval(0, -0.36, 0.36, 0.09, (246, 214, 120), 2.0)
    p.oval(0, -0.36, 0.27, 0.05, (120, 24, 30), 1.0)
    p.shape([(a * 0.42, b * 0.42 - 0.07) for a, b in star(0.24, 0.13)], (246, 214, 120), 1.0)
    p.line([(-0.33, -0.26), (0.33, -0.26)], DEEP, 1.4)


def sword(im, x, y, s, turn=0.0):
    p = Pen(im, x, y, s, turn)
    # A curved blade, like a koummiya of the mountains.
    p.shape(curve((-0.055, 0.20), (-0.065, -0.10), (-0.05, -0.34), (0.05, -0.52), (0.055, -0.30), (0.06, -0.05), (0.055, 0.20)), (196, 212, 226), 2.0)
    p.line(curve((0.0, 0.18), (-0.005, -0.10), (0.02, -0.40)), BLUE, 1.6)
    p.shape(both([(0.0, 0.18), (0.19, 0.15), (0.22, 0.20), (0.18, 0.25), (0.0, 0.25)]), GOLD, 1.8)
    p.shape(both([(0.0, 0.25), (0.045, 0.25), (0.055, 0.42), (0.0, 0.42)]), BLUE, 1.6)
    p.line([(-0.05, 0.31), (0.05, 0.31)], GOLD, 1.6)
    p.line([(-0.05, 0.37), (0.05, 0.37)], GOLD, 1.6)
    p.shape(both(curve((0.0, 0.40), (0.10, 0.42), (0.09, 0.50), (0.0, 0.52))), GOLD, 1.8)


def club(im, x, y, s, turn=0.0):
    p = Pen(im, x, y, s, turn)
    p.shape(both(curve((0.0, 0.52), (0.07, 0.50), (0.075, 0.25), (0.12, 0.02), (0.17, -0.25), (0.13, -0.46), (0.0, -0.52))), (150, 98, 52), 2.0)
    p.line(curve((-0.02, 0.44), (-0.03, 0.1), (-0.06, -0.34)), (104, 64, 34), 1.6)
    for kx, ky, a in ((0.13, -0.28, 0.5), (-0.13, -0.10, math.pi - 0.4), (0.10, 0.06, 0.3), (-0.07, 0.24, math.pi - 0.2)):
        q = Pen(im, *[v / K for v in p.at((kx, ky))], s, turn + a)
        q.shape(curve((0, -0.035), (0.09, -0.085), (0.20, 0.0), (0.09, 0.075), (0, 0.035)), GREEN, 1.5)
        q.line([(0.0, 0.0), (0.15, 0.0)], (22, 76, 44), 1.0)
    p.oval(0.02, -0.40, 0.045, 0.03, (104, 64, 34), 1.0)


SUITS = [(coin, GOLD, (150, 92, 20)), (cup, RED, (160, 26, 28)), (sword, BLUE, (28, 66, 128)), (club, GREEN, (26, 92, 54))]
PLACES = {1: [(0, 0)], 2: [(0, -1), (0, 1)], 3: [(0, -1), (0, 0), (0, 1)], 4: [(-1, -1), (1, -1), (-1, 1), (1, 1)], 5: [(-1, -1), (1, -1), (0, 0), (-1, 1), (1, 1)],
          6: [(-1, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (1, 1)], 7: [(-1, -1), (1, -1), (0, -0.44), (-1, 0.12), (1, 0.12), (-1, 1), (1, 1)]}


def robe(p, main, trim, wide=1.0):
    """A djellaba with its stripes and its embroidered front."""
    p.shape(both([(0.0, -0.20), (0.13 * wide, -0.18), (0.21 * wide, 0.05), (0.27 * wide, 0.50), (0.0, 0.50)]), main, 2.2)
    for x in (0.10, 0.17):
        for side in (-1, 1):
            p.line([(side * x * 0.7 * wide, -0.12), (side * x * 1.35 * wide, 0.48)], trim, 1.6)
    p.shape(both([(0.0, -0.20), (0.035, -0.20), (0.045, 0.50), (0.0, 0.50)]), trim, 1.0)
    for i in range(8):
        p.oval(0, -0.13 + i * 0.08, 0.014, 0.014, INK, 0)


def head(p, y, beard=None, r=0.088):
    p.shape(both([(0.0, y + 0.05), (0.035, y + 0.05), (0.045, y + 0.13), (0.0, y + 0.13)]), SKIN, 0)
    p.oval(0, y, r, r * 1.18, SKIN, 1.8)
    if beard:
        p.shape(both(curve((0.0, y + 0.03), (0.05, y + 0.035), (r, y - 0.005), (r * 0.9, y + 0.09), (0.0, y + 0.19))), beard, 1.4)
        p.line(curve((-0.03, y + 0.052), (0, y + 0.062), (0.03, y + 0.052)), RED, 1.5)
    else:
        p.line(curve((-0.026, y + 0.05), (0, y + 0.062), (0.026, y + 0.05)), RED, 1.5)
    for side in (-1, 1):
        p.oval(side * 0.034, y - 0.012, 0.011, 0.008, INK, 0)
        p.line([(side * 0.018, y - 0.036), (side * 0.052, y - 0.038)], INK, 1.4)
    p.line([(0.0, y - 0.01), (0.008, y + 0.022), (-0.004, y + 0.026)], INK, 1.0)


def page(im, k):
    """10: a young man in a tarbouche."""
    p = Pen(im, W * 0.52, H * 0.53, 270)
    draw, colour, dark = SUITS[k]
    main = [(248, 226, 170), (206, 60, 50), (70, 116, 180), (86, 158, 104)][k]
    for side in (-1, 1):
        p.shape([(side * 0.05, 0.46), (side * 0.15, 0.46), (side * 0.19, 0.54), (side * 0.04, 0.54)], GOLD, 1.8)
    robe(p, main, dark)
    p.shape(curve((0.12, -0.17), (0.22, -0.08), (0.26, 0.06), (0.18, 0.10), (0.13, -0.02)), main, 2.0)
    p.shape(curve((-0.12, -0.17), (-0.22, -0.12), (-0.25, -0.20), (-0.30, -0.18), (-0.24, -0.02), (-0.12, -0.03)), main, 2.0)
    p.oval(-0.275, -0.215, 0.032, 0.032, SKIN, 1.6)
    p.oval(0.20, 0.10, 0.032, 0.032, SKIN, 1.6)
    head(p, -0.30)
    p.shape(both([(0.0, -0.36), (0.085, -0.355), (0.066, -0.47), (0.0, -0.475)]), RED, 2.0)
    p.line([(0.0, -0.47), (0.06, -0.455), (0.10, -0.38)], INK, 1.8)
    draw(im, W * 0.52 - 0.29 * 270, H * 0.53 - 0.33 * 270, 66)


def rider(im, k):
    """11: a rider of the fantasia."""
    p = Pen(im, W * 0.50, H * 0.55, 272)
    draw, colour, dark = SUITS[k]
    coat = [(236, 226, 208), (110, 66, 44), (196, 200, 206), (70, 52, 46)][k]
    hair = tuple(int(c * 0.45) for c in coat)
    # Tail, legs, body, neck and head of the horse, looking left.
    p.shape(curve((0.27, 0.10), (0.36, 0.14), (0.37, 0.34), (0.32, 0.42), (0.31, 0.26), (0.24, 0.17)), hair, 1.6)
    for x, lean in ((-0.13, -0.06), (0.21, 0.05), (-0.20, 0.03), (0.15, -0.02)):
        p.shape([(x - 0.035, 0.20), (x + 0.045, 0.20), (x + 0.022 + lean, 0.36), (x + 0.026 + lean, 0.49), (x - 0.026 + lean, 0.49), (x - 0.02 + lean, 0.36)], coat, 1.8)
        p.shape([(x + 0.03 + lean, 0.475), (x + 0.036 + lean, 0.52), (x - 0.036 + lean, 0.52), (x - 0.03 + lean, 0.475)], INK, 0)
    p.shape(curve((-0.22, 0.02), (-0.05, 0.06), (0.15, 0.02), (0.27, 0.07), (0.28, 0.20), (0.16, 0.27), (-0.06, 0.28), (-0.22, 0.22), (-0.26, 0.10)), coat, 2.2)
    p.shape(curve((-0.12, 0.05), (-0.20, -0.10), (-0.22, -0.20), (-0.29, -0.17), (-0.385, -0.05), (-0.36, 0.0), (-0.30, -0.01), (-0.27, -0.04), (-0.27, 0.10), (-0.22, 0.20)), coat, 2.2)
    p.shape([(-0.225, -0.185), (-0.215, -0.265), (-0.185, -0.19)], coat, 1.6)
    p.shape(curve((-0.20, -0.21), (-0.13, -0.14), (-0.09, 0.03), (-0.15, 0.03), (-0.19, -0.10)), hair, 1.4)
    p.oval(-0.285, -0.10, 0.013, 0.013, INK, 0)
    p.line(curve((-0.36, -0.02), (-0.22, 0.03), (-0.04, 0.0)), RED, 2.4)
    p.line([(-0.32, -0.13), (-0.30, -0.02)], RED, 2.4)
    # Saddle cloth, then the rider in white.
    p.shape([(-0.08, 0.02), (0.15, 0.02), (0.17, 0.22), (-0.09, 0.22)], colour if k else RED, 2.0)
    for i in range(6):
        p.line([(-0.075 + 0.045 * i, 0.22), (-0.075 + 0.045 * i, 0.26)], GOLD, 2.2)
    p.line([(-0.085, 0.19), (0.165, 0.19)], GOLD, 2.0)
    q = Pen(im, W * 0.51, H * 0.55, 235)
    q.shape(both(curve((0.0, -0.34), (0.10, -0.31), (0.15, -0.12), (0.12, 0.08), (0.0, 0.10))), (250, 246, 236), 2.2)
    q.shape([(-0.01, 0.04), (0.12, 0.04), (0.10, 0.26), (0.03, 0.26)], (250, 246, 236), 2.0)
    q.shape([(0.02, 0.25), (0.11, 0.25), (0.10, 0.31), (-0.03, 0.31)], GOLD, 1.8)
    q.line(curve((-0.10, -0.26), (0.0, -0.10), (0.12, 0.02)), dark, 3.0)
    q.shape(curve((0.10, -0.29), (0.23, -0.30), (0.30, -0.40), (0.35, -0.36), (0.26, -0.20), (0.12, -0.17)), (250, 246, 236), 2.0)
    q.oval(0.335, -0.40, 0.035, 0.035, SKIN, 1.6)
    head(q, -0.42, (60, 44, 36))
    q.shape(both(curve((0.0, -0.455), (0.10, -0.46), (0.115, -0.53), (0.0, -0.575))), (250, 246, 236), 2.0)
    q.line(curve((-0.105, -0.50), (0.0, -0.49), (0.105, -0.53)), dark, 1.8)
    draw(im, W * 0.51 + 0.335 * 235, H * 0.55 - 0.54 * 235, 62)


def king(im, k):
    """12: a bearded king, with his crown and his burnous."""
    p = Pen(im, W * 0.52, H * 0.54, 278)
    draw, colour, dark = SUITS[k]
    cloak = [(196, 44, 40), (44, 92, 160), (150, 40, 60), (178, 60, 40)][k]
    p.shape(both(curve((0.0, -0.22), (0.17, -0.19), (0.27, 0.05), (0.34, 0.50), (0.0, 0.50))), cloak, 2.2)
    robe(p, (250, 238, 206), dark, 0.72)
    for side in (-1, 1):
        p.line(curve((side * 0.11, -0.18), (side * 0.15, 0.10), (side * 0.20, 0.49)), GOLD, 3.4)
    for i in range(7):
        p.oval(-0.30 + 0.10 * i, 0.485, 0.028, 0.022, (250, 246, 236), 1.0)
    p.shape(curve((0.14, -0.14), (0.25, -0.04), (0.23, 0.10), (0.15, 0.10), (0.15, 0.0)), cloak, 2.0)
    p.oval(0.165, 0.085, 0.034, 0.034, SKIN, 1.6)
    p.line([(0.165, -0.06), (0.165, 0.42)], DEEP, 4.0)
    p.oval(0.165, -0.075, 0.03, 0.03, GOLD, 1.6)
    p.shape(curve((-0.13, -0.15), (-0.24, -0.10), (-0.26, -0.19), (-0.315, -0.17), (-0.26, 0.0), (-0.14, 0.0)), cloak, 2.0)
    p.oval(-0.29, -0.205, 0.034, 0.034, SKIN, 1.6)
    head(p, -0.315, (238, 234, 226) if k % 2 == 0 else (52, 40, 36))
    p.shape([(-0.10, -0.37), (-0.12, -0.49), (-0.06, -0.43), (0.0, -0.515), (0.06, -0.43), (0.12, -0.49), (0.10, -0.37)], GOLD, 2.2)
    for x, y in ((-0.12, -0.495), (0.0, -0.52), (0.12, -0.495)):
        p.oval(x, y, 0.018, 0.018, RED, 1.2)
    p.line([(-0.10, -0.39), (0.10, -0.39)], RED, 2.6)
    draw(im, W * 0.52 - 0.29 * 278, H * 0.54 - 0.32 * 278, 68)


def card(k, face):
    im = Image.new("RGB", (W * K, H * K), PAPER)
    d = ImageDraw.Draw(im)
    draw, colour, dark = SUITS[k]
    d.rounded_rectangle([12 * K, 12 * K, (W - 12) * K, (H - 12) * K], 14 * K, outline=dark, width=round(2.2 * K))
    d.rounded_rectangle([17 * K, 17 * K, (W - 17) * K, (H - 17) * K], 10 * K, outline=dark, width=round(1.0 * K))
    for x, y in ((9, 9), (W - 69, H - 65)):
        d.rounded_rectangle([x * K, y * K, (x + 60) * K, (y + 56) * K], 9 * K, fill=PAPER)
    if face <= 7:
        spots = PLACES[face]
        size = {1: 178, 2: 128, 3: 98}.get(face, 86 if face < 6 else 80 if face == 6 else 72)
        for x, y in spots:
            draw(im, W / 2 + x * 54, H / 2 + y * (116 if face == 3 else 100 if face > 5 else 94), size * (1.16 if k in (2, 3) and face in (1, 2, 4, 5) else 1.0))
        if face == 1:
            p = Pen(im, W / 2, H / 2, 300)
            for side in (-1, 1):
                p.line(curve((-0.24, side * 0.42), (-0.10, side * 0.375), (0.0, side * 0.42), (0.10, side * 0.375), (0.24, side * 0.42)), dark, 2.4)
    else:
        {10: page, 11: rider, 12: king}[face](im, k)
    # The number again, upside down in the other corner. It has a paper edge where a robe is under it.
    late = Image.new("RGBA", (62 * K, 58 * K), (0, 0, 0, 0))
    ImageDraw.Draw(late).text((31 * K, 27 * K), str(face), font=FONT, fill=dark + (255,), anchor="mm", stroke_width=5 * K, stroke_fill=PAPER + (255,))
    for flip in (False, True):
        tag = late.rotate(180) if flip else late
        im.paste(tag, ((W - 62 - 7) * K, (H - 58 - 7) * K) if flip else (7 * K, 7 * K), tag)
    return im


def back():
    im = Image.new("RGB", (W * K, H * K), PAPER)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([12 * K, 12 * K, (W - 12) * K, (H - 12) * K], 14 * K, fill=(150, 26, 30), outline=INK, width=2 * K)
    inside = Image.new("RGB", im.size, (150, 26, 30))
    step = 48
    for j in range(-1, 10):
        for i in range(-1, 7):
            x, y = 128 + (i - 2.5) * step, 200 + (j - 4) * step
            p = Pen(inside, x, y, step)
            p.shape(star(0.50, 0.36), (238, 214, 160), 1.2)
            p.shape(star(0.36, 0.24, turn=math.pi / 8), (24, 92, 74), 1.0)
            p.shape(star(0.17, 0.10), (232, 176, 46), 0.8)
            Pen(inside, x + step / 2, y + step / 2, step).shape([(0, -0.16), (0.16, 0), (0, 0.16), (-0.16, 0)], (232, 176, 46), 0.8)
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([20 * K, 20 * K, (W - 20) * K, (H - 20) * K], 8 * K, fill=255)
    im.paste(inside, (0, 0), mask)
    ImageDraw.Draw(im).rounded_rectangle([20 * K, 20 * K, (W - 20) * K, (H - 20) * K], 8 * K, outline=(232, 176, 46), width=2 * K)
    return im


sheet = Image.new("RGB", (W * 10, H * 5), PAPER)
for k in range(4):
    for i, face in enumerate(FACES):
        sheet.paste(card(k, face).resize((W, H), Image.LANCZOS), (i * W, k * H))
sheet.paste(back().resize((W, H), Image.LANCZOS), (0, 4 * H))
sheet.save(ROOT / "maps/jemaa/textures/cards.png")
